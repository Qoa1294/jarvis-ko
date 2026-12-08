"""음성 비서 본체. 화면 표시는 ui(Overlay)에 맡긴다.

입력은 두 갈래가 한 줄(inbox)로 모인다: ("voice", 녹음) 또는 ("text", 채팅 글).
음성으로 물으면 음성+자막으로, 채팅으로 물으면 자막 글로만 답한다.
"""
import queue
import threading
import time

from . import tools
from .audio import record_while_pressed
from .config import HOTKEY, PROVIDER
from .hotkeys import talk
from .stt import load, transcribe
from .tts import say

YES = ("응", "네", "예", "그래", "좋아", "해줘", "해 줘", "맞아", "어")


def _say(ui, text):
    ui.state("speaking")
    ui.text(text)
    say(text)
    ui.state("idle")


def _listen(ui, inbox):
    while True:
        audio = record_while_pressed(talk, on_press=lambda: ui.state("listening"))
        inbox.put(("voice", audio))


def confirm(ui, question, inbox, by_voice):
    """위험한 명령 확인. 버튼, 음성, 채팅 중 먼저 온 답을 쓴다. 60초 안에 답이 없으면 취소."""
    result = {}
    done = threading.Event()

    def answer(value):
        result.setdefault("v", value)
        done.set()

    ui.ask(question, answer)
    if by_voice:  # 채팅으로 물었으면 글자(버튼 위 자막)로만 묻는다
        ui.state("speaking")
        say(question)
    ui.state("idle")
    deadline = time.monotonic() + 60
    while not done.is_set() and time.monotonic() < deadline:
        try:
            kind, payload = inbox.get(timeout=0.1)
        except queue.Empty:
            continue
        heard = transcribe(payload) if kind == "voice" else payload
        print(f"(확인 답변: {heard})")
        answer(any(w in heard for w in YES))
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
    inbox = queue.Queue()
    mode = {"voice": True}
    brain = Brain(lambda q: confirm(ui, q, inbox, mode["voice"]))
    load()
    tools.on_run = lambda name: ui.state("acting")
    ui.on_chat = lambda text: inbox.put(("text", text))
    threading.Thread(target=_listen, args=(ui, inbox), daemon=True).start()
    if ui.is_shown:
        _say(ui, "연결되었습니다. 안녕하세요.")
    else:  # 숨긴 채 시작(컴퓨터 켤 때)이면 조용히 기다린다
        print("준비됨 (숨김). Ctrl+Alt로 꺼내세요.")
        ui.state("idle")
    while True:
        kind, payload = inbox.get()
        ui.state("thinking")
        if kind == "voice":
            t0 = time.perf_counter()
            text = transcribe(payload)
            if not text:
                ui.state("idle")
                continue
            print(f"나: {text}  (인식 {time.perf_counter() - t0:.1f}초)")
            ui.text(f"나: {text}")
        else:
            text = payload
            print(f"나(채팅): {text}")
        mode["voice"] = kind == "voice"
        t1 = time.perf_counter()
        try:
            answer = brain.ask(text)
            print(f"(생각 {time.perf_counter() - t1:.1f}초)")
        except Exception as e:  # API 오류로 프로그램이 죽지 않게
            print(f"오류: {e}")
            answer = "죄송해요, 오류가 났어요."
        if kind == "voice":
            _say(ui, answer)
        else:  # 채팅으로 물으면 글자로만 답하고 말하지 않는다
            print(f"자비스: {answer}")
            ui.chat_reply(answer)
            ui.state("idle")
