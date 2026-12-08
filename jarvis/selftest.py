"""점검: python -m jarvis.selftest  — 키/사람 손 없이 되는 부분을 한 번에 확인하고 결과를 보여 준다."""
import os
import sys
import time
import traceback

os.environ.setdefault("QT_QPA_PLATFORM", "windows" if sys.platform == "win32" else "offscreen")
results = []


def check(name):
    def deco(fn):
        try:
            detail = fn()
            results.append((True, name, detail or ""))
        except Exception as e:
            results.append((False, name, f"{type(e).__name__}: {e}"))
            traceback.print_exc(limit=2)
        return fn
    return deco


@check("모든 모듈 불러오기")
def _():
    import importlib
    from pathlib import Path
    root = Path(__file__).parent
    for f in sorted(root.glob("*.py")) + sorted((root / "ui").glob("*.py")):
        if f.stem not in ("selftest", "app", "__init__"):
            importlib.import_module(f"jarvis.{'ui.' if f.parent.name == 'ui' else ''}{f.stem}")


@check("도구 등록")
def _():
    from jarvis import tools
    return f"{len(tools.TOOLS)}개"


@check(".env 키")
def _():
    from jarvis import config
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
    assert key, "API 키가 없음(.env)"
    return config.PROVIDER


@check("마이크 장치")
def _():
    import sounddevice as sd
    return sd.query_devices(kind="input")["name"]


@check("음성 합성(edge-tts, 인터넷)")
def _():
    import asyncio
    import edge_tts
    from jarvis import config

    async def go():
        n = 0
        async for c in edge_tts.Communicate("점검", config.VOICE).stream():
            n += c["type"] == "audio"
        return n
    assert asyncio.run(go()) > 0, "소리를 못 받음"


@check("화면 캡처")
def _():
    import pyautogui
    return str(pyautogui.screenshot().size)


@check("전역 키 감지")
def _():
    import keyboard
    keyboard.hook(lambda e: None)
    keyboard.unhook_all()


@check("창 목록 읽기")
def _():
    from jarvis.tools import list_windows
    return f"{len(list_windows.run().splitlines())}개"


@check("구·채팅창·자막 만들기와 모든 상태 그리기")
def _():
    from PySide6.QtWidgets import QApplication
    from jarvis.ui.window import Overlay
    from jarvis.ui.chat import ChatWindow
    app = QApplication.instance() or QApplication([])
    o = Overlay()
    o.show()
    ChatWindow()
    for st in ("idle", "listening", "thinking", "speaking", "acting"):
        o.state(st)
        o.said_by_me("점검")
        app.processEvents()
        o.orb.grab()
        time.sleep(0.05)
    o.hide()
    return f"화면 배율 {app.primaryScreen().devicePixelRatio()}"


@check("Windows 화면 배율")
def _():
    if sys.platform != "win32":
        return "건너뜀"
    import ctypes
    return f"{ctypes.windll.shcore.GetScaleFactorForDevice(0)}%"


if __name__ == "__main__":
    for ok, name, detail in results:
        print(("통과  " if ok else "실패  ") + name + (f" — {detail}" if detail else ""))
    sys.exit(0 if all(r[0] for r in results) else 1)
