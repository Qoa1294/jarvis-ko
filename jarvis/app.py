"""구체 UI 실행: python -m jarvis.app"""
import sys
import threading

from PySide6.QtWidgets import QApplication

from . import assistant
from .ui.window import Overlay

if __name__ == "__main__":
    qt = QApplication(sys.argv)
    overlay = Overlay()
    overlay.show()
    threading.Thread(target=assistant.run, args=(overlay,), daemon=True).start()
    sys.exit(qt.exec())
