"""음성 비서 본체. 화면 표시는 ui(Overlay)에 맡긴다.

입력은 두 갈래가 한 줄(inbox)로 모인다: ("voice", 녹음) 또는 ("text", 채팅 글).
음성으로 물으면 음성+자막으로, 채팅으로 물으면 자막 글로만 답한다.
"""
import queue
import threading
import time

from . import mcp_tools, tools
from .audio import record_while_pressed
from .config import PROVIDER, WAKE
from .hotkeys import talk
from .stt import load, transcribe
from .tools import shutdown_pc
from .tts import say, stop as stop_speaking

PHRASES = {
    "screenshot": "화면 보는 중", "click": "클릭하는 중", "type_text": "입력하는 중", "press_keys": "키 누르는 중",
    "open_app": "앱 여는 중", "open_url": "페이지 여는 중", "close_app": "앱 닫는 중", "shutdown_pc": "전원 준비 중", "web_search": "검색하는 중",
    "play_youtube": "영상 찾는 중", "watch_video": "영상 보는 중", "find_files": "파일 찾는 중",
    "read_file": "파일 읽는 중", "write_file": "파일 만드는 중", "list_windows": "창 확인하는 중",
    "read_window": "창 읽는 중", "point_at": "가리키는 중", "read_note": "노트 읽는 중", "save_note": "노트 쓰는 중",
}
GREETING = "연결되었습니다. 안녕하세요."


def _say(ui, text):
    ui.state("speaking")
    ui.text(text)
    say(text)
    ui.state("idle")


def _listen(ui, inbox):
    while True:
        audio = record_while_pressed(talk, on_press=lambda: ui.state("listening"))
        inbox.put(("voice", audio))


def confirm(ui, question, by_voice, pending):
    """위험한 명령 확인. 허락/거절 버튼만 받는다(말로 한 대답은 오해할 수 있어 쓰지 않음). 60초 안에 안 누르면 취소."""
    result = {}
    done = threading.Event()

    def answer(value):
        result.setdefault("v", value)
        done.set()

    pending.append(answer)  # 자비스를 끄면 대기 중인 확인은 거절로 처리된다
    ui.ask(question, answer)
    if by_voice:  # 채팅으로 물었으면 글자(버튼 위 자막)로만 묻는다
        ui.state("speaking")
        say(question)
    ui.state("idle")
    done.wait(60)
    pending.remove(answer)
    ui.close_ask()
    return result.get("v", False)


def run(ui):
    ui.state("thinking")
    ui.text("불러오는 중…")
    mcp_tools.load(tools)  # 두뇌가 도구 목록을 읽기 전에 MCP 도구를 등록한다
    if PROVIDER == "gemini":
        from .brain_gemini import GeminiBrain as Brain
    else:
        from .brain import Brain
    print(f"두뇌: {PROVIDER}")
    inbox = queue.Queue()
    mode = {"voice": True}
    epoch = [0]  # 끌 때마다 올라간다: 그 전에 시작한 일의 결과는 버린다
    pending = []

    def switch_off():
        """Ctrl+Alt로 자비스를 끌 때: 말·생각·확인창을 모두 멈추고 쌓인 입력을 비운다."""
        epoch[0] += 1
        stop_speaking()
        for answer in list(pending):
            answer(False)
        while not inbox.empty():
            inbox.get_nowait()
        ui.close_ask()
        ui.state("idle")

    def switch_on():
        threading.Thread(target=_say, args=(ui, GREETING), daemon=True).start()

    brain = Brain(lambda q: confirm(ui, q, mode["voice"], pending))
    load()
    def on_run(name):
        ui.activity = PHRASES.get(name, "작업하는 중")
        ui.state("acting")

    tools.on_run = on_run
    tools._screen.pointer = ui.point
    ui.on_chat = lambda text: inbox.put(("text", text))
    ui.on_stop, ui.on_start = switch_off, switch_on
    threading.Thread(target=_listen, args=(ui, inbox), daemon=True).start()
    if WAKE:
        from .wake import watch
        threading.Thread(target=watch, args=(ui, inbox), daemon=True).start()
    if ui.is_shown:
        _say(ui, GREETING)
    else:  # 숨긴 채 시작(컴퓨터 켤 때)이면 조용히 기다린다
        print("준비됨 (숨김). Ctrl+Alt로 꺼내세요.")
        ui.state("idle")
    while True:
        kind, payload = inbox.get()
        mine = epoch[0]
        ui.activity = "생각하는 중"
        ui.state("thinking")
        if kind == "voice":
            t0 = time.perf_counter()
            text = payload if isinstance(payload, str) else transcribe(payload)  # 호출어와 함께 한 말은 이미 글자다
            if not text or epoch[0] != mine:
                ui.state("idle")
                continue
            print(f"나: {text}  (인식 {time.perf_counter() - t0:.1f}초)")
            ui.said_by_me(text)
        else:
            text = payload
            print(f"나(채팅): {text}")
            ui.said_by_me(text)
        mode["voice"] = kind == "voice"
        images = []
        area = ui.circled_area() if kind == "voice" else None
        if area:  # 말하며 동그라미 친 곳이 있으면 그 부분을 같이 보여 준다
            try:
                data = tools._screen.capture_area(*area)
                images = [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}}]
                text = f"(내가 화면에서 동그라미 친 부분을 첨부함. 이 부분에 대해 묻는 것) {text}"
            except Exception as e:
                print(f"(동그라미 영역 캡처 실패: {e})")
        t1 = time.perf_counter()
        if shutdown_pc.AUTH.replace(" ", "") in text.replace(" ", ""):  # 내가 직접 한 말에서만. 웹페이지 등 다른 글로는 켜지지 않는다
            tools.preapproved.add("shutdown_pc")
        try:
            answer = brain.ask(text, images)
            print(f"(생각 {time.perf_counter() - t1:.1f}초)")
        except Exception as e:  # API 오류로 프로그램이 죽지 않게
            print(f"오류: {e}")
            answer = "죄송해요, 오류가 났어요."
        finally:
            tools.preapproved.clear()
        if epoch[0] != mine:  # 생각하는 사이 껐다면 답을 버린다
            continue
        if kind == "voice":
            _say(ui, answer)
        else:  # 채팅으로 물으면 글자로만 답하고 말하지 않는다
            print(f"자비스: {answer}")
            ui.chat_reply(answer)
            ui.state("idle")
