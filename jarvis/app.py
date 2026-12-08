"""실행: python -m jarvis.app  (--hidden: 숨긴 채 시작, Ctrl+Alt로 꺼낸다. 윈도우 시작 시 자동 실행용)"""
import signal
import sys
import threading

from PySide6.QtWidgets import QApplication

from . import assistant, hotkeys
from .ui.window import Overlay


def _single_instance():
    """이미 켜져 있으면 False. 시작프로그램과 직접 실행이 겹쳐 단축키가 두 번 먹는 걸 막는다."""
    if sys.platform != "win32":
        return True
    import ctypes
    global _mutex  # 프로그램이 끝날 때까지 쥐고 있어야 한다
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _mutex = kernel32.CreateMutexW(None, False, "jarvis-ko-single-instance")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def _log_to_file():
    """pythonw(창 없는 실행)에는 출력할 곳이 없어 라이브러리가 쓰다 죽을 수 있다: 파일로 돌린다."""
    if sys.stdout is None or sys.stderr is None:
        from .config import NOTES_DIR
        log = NOTES_DIR.parent / "jarvis.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = open(log, "a", encoding="utf-8", buffering=1)


def main():
    _log_to_file()
    if not _single_instance():
        print("자비스가 이미 실행 중입니다.")
        return
    # Qt 루프가 Ctrl+C를 삼키므로 기본 동작(즉시 종료)으로 되돌린다
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    qt = QApplication(sys.argv)
    qt.setQuitOnLastWindowClosed(False)  # 숨겨도 꺼지지 않게. 완전 종료는 taskkill
    overlay = Overlay()
    if "--hidden" not in sys.argv:
        overlay.show()
    hotkeys.start(overlay)
    threading.Thread(target=assistant.run, args=(overlay,), daemon=True).start()
    sys.exit(qt.exec())


if __name__ == "__main__":
    main()
