"""마우스 옆에 뜨는 한 줄 입력창. Enter 보내기, Esc 또는 다른 곳 클릭하면 닫힘.

답은 자비스가 말로 하고 구체 아래 자막으로도 보여 준다.
"""
import ctypes
import sys
import time

from PySide6.QtCore import QEvent, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor
from PySide6.QtWidgets import (QApplication, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
                               QLineEdit, QVBoxLayout, QWidget)

STYLE = """
#bar { background: rgba(10, 18, 42, 240); border: 2px solid #3b82f6; border-radius: 6px; }
QLineEdit { background: transparent; color: #bfdbfe; border: none; font-size: 13px;
            font-family: Consolas, 'Malgun Gothic', monospace; selection-background-color: #1d4ed8; }
"""
WIDTH = 230
MARGIN = 10  # 창 가장자리의 투명 여백(빛 번짐용). 막대 모서리를 커서에 맞추려고 뺀다
OFFSET = 2  # 커서에 거의 붙인다


def _force_foreground(hwnd):
    """다른 앱(클로드 창 등)이 포커스를 쥐고 있어도 채팅창이 키보드 입력을 받게 한다."""
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    user32.SystemParametersInfoW(0x2001, 0, 0, 2)  # 포커스 뺏기 방지 시간을 0으로 (SPI_SETFOREGROUNDLOCKTIMEOUT)
    fg_thread = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
    me = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(fg_thread, me, True)  # 그 앱의 입력 큐에 잠깐 붙었다 뗀다
    user32.ShowWindow(hwnd, 5)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.AttachThreadInput(fg_thread, me, False)
    if user32.GetForegroundWindow() != hwnd:
        user32.SwitchToThisWindow(hwnd, True)
    print("채팅창 포커스", "성공" if user32.GetForegroundWindow() == hwnd else "실패(다른 창이 막음)")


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
        glow = QGraphicsDropShadowEffect(blurRadius=12, xOffset=0, yOffset=0, color=QColor("#3b82f6"))
        bar.setGraphicsEffect(glow)
        self.input = QLineEdit()  # 안내 문구 없음: 깜빡이는 커서만
        self.input.returnPressed.connect(self._send)
        row = QHBoxLayout(bar)
        row.setContentsMargins(10, 3, 10, 3)
        row.addWidget(self.input)
        col = QVBoxLayout(self)
        col.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)  # 빛 번짐이 잘리지 않게 여백
        col.addWidget(bar)

        # 다른 곳을 누르면 바로 닫는다. 창 활성 변화 이벤트를 놓치는 경우를 대비해 주기적으로도 확인
        self._watch = QTimer(self, interval=50)
        self._watch.timeout.connect(self._close_if_unfocused)
        self._shown_at = 0.0

    def _close_if_unfocused(self):
        if not self.isVisible() or time.monotonic() - self._shown_at < 1.0:
            return
        outside = not self.isActiveWindow()
        if sys.platform == "win32":  # Qt의 활성 판정을 못 믿을 때를 위해: 실제 포그라운드 창, 바깥 마우스 클릭도 본다
            user32 = ctypes.windll.user32
            outside = outside or user32.GetForegroundWindow() != int(self.winId())
            clicked = user32.GetAsyncKeyState(0x01) & 0x8000 or user32.GetAsyncKeyState(0x02) & 0x8000
            outside = outside or (clicked and not self.frameGeometry().contains(QCursor.pos()))
        if outside:
            self.hide()

    def hideEvent(self, event):
        self._watch.stop()
        super().hideEvent(event)

    def _send(self):
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        self.hide()  # 답은 구체 아래 자막에 글자로 나온다
        self.submitted.emit(text)

    def open_at_cursor(self):
        pos = QCursor.pos()
        area = QApplication.screenAt(pos).availableGeometry()
        self.adjustSize()
        x = min(pos.x() - MARGIN + OFFSET, area.right() - self.width())
        y = max(pos.y() - self.height() + MARGIN - OFFSET, area.top())  # 커서 오른쪽 위
        self.move(x, y)
        self._shown_at = time.monotonic()
        self._watch.start()
        self.show()
        self.raise_()
        self.activateWindow()
        if sys.platform == "win32":
            for ms in (0, 60, 200, 500):  # 한 번에 안 잡히는 앱 위에서도 몇 번 다시 시도한다
                QTimer.singleShot(ms, self._grab_focus)
        self.input.setFocus()

    def _grab_focus(self):
        if self.isVisible():
            _force_foreground(int(self.winId()))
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
