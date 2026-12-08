"""화면 오른쪽 위에 떠 있는 투명 창: 구체 + 자막 + 예/아니오 버튼 (채팅 입력창은 마우스 옆).

assistant와 단축키는 다른 스레드에서 부르므로, 공개 메서드는 시그널로 GUI 스레드에 넘긴다.
"""
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMenu, QPushButton, QVBoxLayout, QWidget

from .chat import ChatWindow
from .orb import Orb

LABEL_STYLE = (
    "background: rgba(20, 24, 36, 215); color: white; border-radius: 12px;"
    "padding: 8px 12px; font-size: 14px;"
)
BUTTON_STYLE = (
    "QPushButton { background: rgba(20, 24, 36, 215); color: white; border-radius: 10px;"
    "padding: 6px 18px; font-size: 14px; }"
    "QPushButton:hover { background: #3b82f6; }"
)
MARGIN = 20
MAX_LABEL_WIDTH = 320


class Overlay(QWidget):
    state_changed = Signal(str)
    text_changed = Signal(str)
    ask_shown = Signal(str)
    ask_hidden = Signal()
    toggled = Signal()
    chat_requested = Signal()

    def __init__(self):
        super().__init__()
        # 포커스를 가져가지 않아야 클릭·입력 도구가 원래 창에 동작한다
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._leaving = False
        self.is_shown = False  # 단축키 스레드가 읽는다
        self.on_chat = None  # assistant가 채팅 입력을 받을 콜백을 넣는다

        self.orb = Orb()
        self.label = QLabel(wordWrap=True)
        self.label.setStyleSheet(LABEL_STYLE)
        self.label.hide()
        self.buttons = QWidget()
        row = QHBoxLayout(self.buttons)
        row.setContentsMargins(0, 0, 0, 0)
        for text, value in (("예", True), ("아니오", False)):
            b = QPushButton(text)
            b.setStyleSheet(BUTTON_STYLE)
            b.clicked.connect(lambda _=False, v=value: self._answer(v))
            row.addWidget(b)
        self.buttons.hide()

        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.addWidget(self.orb, alignment=Qt.AlignRight)
        col.addWidget(self.label, alignment=Qt.AlignRight)
        col.addWidget(self.buttons, alignment=Qt.AlignRight)

        self.chat = ChatWindow()
        self.chat.submitted.connect(lambda t: self.on_chat and self.on_chat(t))

        self._hide_timer = QTimer(self, singleShot=True)
        self._hide_timer.timeout.connect(self._hide_label)
        self._callback = None
        self.state_changed.connect(self.orb.set_state)
        self.text_changed.connect(self._show_text)
        self.ask_shown.connect(self._show_ask)
        self.ask_hidden.connect(self._hide_ask)
        self.toggled.connect(self._toggle)
        self.chat_requested.connect(self._open_chat)
        self._dock()

    # --- 다른 스레드에서 부르는 인터페이스 ---
    def state(self, s):
        self.state_changed.emit(s)

    def text(self, s):
        self.text_changed.emit(s)

    def ask(self, question, callback):
        self._callback = callback
        self.ask_shown.emit(question)

    def close_ask(self):
        self.ask_hidden.emit()

    def toggle(self):
        self.toggled.emit()

    def open_chat(self):
        self.chat_requested.emit()

    # --- GUI 스레드 ---
    def showEvent(self, event):
        self.is_shown = True
        super().showEvent(event)

    def hideEvent(self, event):
        self.is_shown = False
        super().hideEvent(event)

    def _fade(self, start, end, ms, done=None, curve=QEasingCurve.OutCubic):
        self._anim = QPropertyAnimation(self, b"windowOpacity", self, duration=ms)
        self._anim.setStartValue(start)
        self._anim.setEndValue(end)
        self._anim.setEasingCurve(curve)
        if done:
            self._anim.finished.connect(done)
        self._anim.start()

    def _appear(self):
        self.setWindowOpacity(0)
        self.show()
        self.orb.burst("in")
        self._fade(0.0, 1.0, 700)

    def _disappear(self):
        def done():
            self.hide()
            self.setWindowOpacity(1)
            self._leaving = False

        self._leaving = True
        self.chat.hide()
        self.orb.burst("out")
        self._fade(1.0, 0.0, 1100, done, QEasingCurve.InCubic)  # 끝에 가서야 사라져 선이 흩어지는 게 보인다

    def _toggle(self):
        if self._leaving:
            return
        self._disappear() if self.isVisible() else self._appear()

    def _open_chat(self):
        if not self.isVisible() and not self._leaving:
            self._appear()
        self.chat.open_at_cursor()

    def _dock(self):
        """오른쪽 위 구석에 붙인다. 내용 크기가 바뀔 때마다 다시 호출."""
        self.adjustSize()
        area = QApplication.primaryScreen().availableGeometry()
        self.move(area.right() - self.width() - MARGIN, area.top() + MARGIN)

    def _set_label(self, text):
        # 줄바꿈되는 라벨은 너비를 정해 줘야 높이가 맞게 계산된다
        self.label.setText(text)
        width = min(MAX_LABEL_WIDTH, self.label.fontMetrics().horizontalAdvance(text) + 40)
        self.label.setFixedWidth(width)
        self.label.setFixedHeight(self.label.heightForWidth(width))
        self.label.show()

    def _show_text(self, text):
        self._set_label(text)
        self._dock()
        if not self.buttons.isVisible():  # 확인 중에는 자막을 유지
            self._hide_timer.start(min(3000 + 80 * len(text), 12000))

    def _hide_label(self):
        if not self.buttons.isVisible():
            self.label.hide()
            self._dock()

    def _show_ask(self, question):
        self._hide_timer.stop()
        self._set_label(question)
        self.buttons.show()
        self._dock()

    def _hide_ask(self):
        self.buttons.hide()
        self.label.hide()
        self._dock()

    def _answer(self, value):
        if self._callback:
            self._callback(value)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.addAction("종료", QApplication.quit)
        menu.exec(event.globalPos())
