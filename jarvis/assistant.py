"""음성 비서 본체. 화면 표시는 ui 객체에 맡긴다 (콘솔 또는 구체 UI).

ui가 가져야 할 메서드: state(s), text(s), ask(question, callback), close_ask()
state: idle | listening | thinking | speaking | acting
"""
import threading
import time

from . import tools
from .audio import record_while_pressed
from .config import HOTKEY, PROVIDER
from .stt import load, transcribe
from .tts import say

YES = ("응", "네", "예", "그래", "좋아", "해줘", "해 줘", "맞아", "어")


def _say(ui, text):
    ui.state("speaking")
    ui.text(text)
    say(text)
    ui.state("idle")


def confirm(ui, question):
    """위험한 명령 확인. 음성(예/응/그래...) 또는 화면 버튼 중 먼저 온 답을 쓴다."""
    result = {}
    done = threading.Event()

    def answer(value):
        result.setdefault("v", value)
        done.set()

    def by_voice():
        audio = record_while_pressed(on_press=lambda: ui.state("listening"), cancel=done.is_set)
        if audio is None:
            return
        heard = transcribe(audio)
        print(f"(확인 답변: {heard})")
        answer(any(w in heard for w in YES))

    ui.ask(question, answer)
    threading.Thread(target=by_voice, daemon=True).start()
    ui.state("speaking")
    say(question)
    ui.state("idle")
    done.wait(60)
    done.set()  # 시간 초과 시 음성 대기 스레드도 정리
    ui.close_ask()
    return result.get("v", False)


def run(ui):
    ui.state("thinking")
    ui.text("불러오는 중…")
    if PROVIDER == "gemini":
        from .brain_gemini import GeminiBrain as Brain
    else:
        from .brain import Brain
    print(f"두뇌: {PROVIDER}")
    brain = Brain(lambda q: confirm(ui, q))
    load()
    tools.on_run = lambda name: ui.state("acting")
    _say(ui, f"준비됐어요. {HOTKEY.upper()} 키를 누른 채로 말씀하세요.")
    while True:
        audio = record_while_pressed(on_press=lambda: ui.state("listening"))
        ui.state("thinking")
        t0 = time.perf_counter()
        text = transcribe(audio)
        if not text:
            ui.state("idle")
            continue
        t1 = time.perf_counter()
        print(f"나: {text}  (인식 {t1 - t0:.1f}초)")
        ui.text(f"나: {text}")
        try:
            answer = brain.ask(text)
            print(f"(생각 {time.perf_counter() - t1:.1f}초)")
        except Exception as e:  # API 오류로 프로그램이 죽지 않게
            print(f"오류: {e}")
            answer = "죄송해요, 오류가 났어요."
        _say(ui, answer)
