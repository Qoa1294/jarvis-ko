"""채팅창: 글자로 자비스와 대화한다. Enter 보내기, Esc 닫기."""
import ctypes
import html
import sys

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import QFrame, QLineEdit, QTextBrowser, QVBoxLayout, QWidget

STYLE = """
#panel { background: rgba(20, 24, 36, 225); border-radius: 14px; }
QTextBrowser { background: transparent; color: white; border: none; font-size: 14px; }
QLineEdit { background: rgba(255, 255, 255, 25); color: white; border: 1px solid #3b82f6;
            border-radius: 8px; padding: 6px 10px; font-size: 14px; }
"""
WIDTH = 340


class ChatWindow(QWidget):
    submitted = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(WIDTH)
        self.active = False  # 단축키 스레드가 읽는다: 입력 중엔 음성 키를 가로채지 않음

        panel = QFrame(self, objectName="panel")
        panel.setStyleSheet(STYLE)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(panel)
        col = QVBoxLayout(panel)
        self.log = QTextBrowser()
        self.log.setFixedHeight(260)
        self.input = QLineEdit(placeholderText="메시지 입력 (Enter 보내기, Esc 닫기)")
        self.input.returnPressed.connect(self._send)
        col.addWidget(self.log)
        col.addWidget(self.input)

    def _send(self):
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        self._append("나", text)
        self.submitted.emit(text)

    def reply(self, text):
        self._append("자비스", text)

    def _append(self, who, text):
        self.log.append(f"<b>{who}</b>: {html.escape(text)}")

    def open_at(self, x, y):
        self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()
        if sys.platform == "win32":  # 다른 앱이 포커스를 쥐고 있어도 앞으로 가져온다
            ctypes.windll.user32.SetForegroundWindow(int(self.winId()))
        self.input.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)

    def changeEvent(self, event):
        if event.type() == QEvent.ActivationChange:
            self.active = self.isActiveWindow()
        super().changeEvent(event)
