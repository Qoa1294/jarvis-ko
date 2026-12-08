"""실행: python -m jarvis.app"""
import signal
import sys
import threading

from PySide6.QtWidgets import QApplication

from . import assistant, hotkeys
from .ui.window import Overlay


def main():
    # Qt 루프가 Ctrl+C를 삼키므로 기본 동작(즉시 종료)으로 되돌린다
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    qt = QApplication(sys.argv)
    qt.setQuitOnLastWindowClosed(False)  # 숨겨도 꺼지지 않게. 종료는 구체 오른쪽 클릭
    overlay = Overlay()
    overlay.show()
    hotkeys.start(overlay)
    threading.Thread(target=assistant.run, args=(overlay,), daemon=True).start()
    sys.exit(qt.exec())


if __name__ == "__main__":
    main()
