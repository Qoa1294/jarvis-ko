"""마우스 옆에 뜨는 한 줄 입력창. Enter 보내기, Esc 또는 다른 곳 클릭하면 닫힘.

답은 자비스가 말로 하고 구체 아래 자막으로도 보여 준다.
"""
import ctypes
import sys

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QColor, QCursor
from PySide6.QtWidgets import (QApplication, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
                               QLineEdit, QVBoxLayout, QWidget)

STYLE = """
#bar { background: rgba(8, 14, 30, 240); border: 2px solid #22d3ee; border-radius: 6px; }
QLabel { color: #22d3ee; font-size: 11px; }
QLineEdit { background: transparent; color: #7dd3fc; border: none; font-size: 13px;
            font-family: Consolas, 'Malgun Gothic', monospace; selection-background-color: #0e7490; }
"""
WIDTH = 300
OFFSET = 16  # 커서와 겹치지 않게 살짝 띄움


class ChatWindow(QWidget):
    submitted = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(WIDTH)
        self.active = False  # 단축키 스레드가 읽는다: 입력 중엔 음성 키를 가로채지 않음

        bar = QFrame(objectName="bar")
        bar.setStyleSheet(STYLE)
        glow = QGraphicsDropShadowEffect(blurRadius=12, xOffset=0, yOffset=0, color=QColor("#22d3ee"))
        bar.setGraphicsEffect(glow)
        self.input = QLineEdit()  # 안내 문구 없음: 깜빡이는 커서만
        self.input.returnPressed.connect(self._send)
        row = QHBoxLayout(bar)
        row.setContentsMargins(10, 3, 10, 3)
        row.addWidget(QLabel("◉"))
        row.addWidget(self.input)
        col = QVBoxLayout(self)
        col.setContentsMargins(10, 10, 10, 10)  # 빛 번짐이 잘리지 않게 여백
        col.addWidget(bar)

    def _send(self):
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        self.hide()
        self.submitted.emit(text)

    def open_at_cursor(self):
        pos = QCursor.pos()
        area = QApplication.screenAt(pos).availableGeometry()
        self.adjustSize()
        x = min(pos.x() + OFFSET, area.right() - self.width())
        y = max(pos.y() - self.height() - OFFSET, area.top())  # 커서 오른쪽 위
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
            if not self.active:  # 다른 곳을 누르면 닫는다
                self.hide()
        super().changeEvent(event)
