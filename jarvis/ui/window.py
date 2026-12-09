"""화면 오른쪽 위에 떠 있는 투명 창: 구체 + 자막 + 허락/거절 버튼 (채팅 입력창은 마우스 옆).

assistant와 단축키는 다른 스레드에서 부르므로, 공개 메서드는 시그널로 GUI 스레드에 넘긴다.
"""
from PySide6.QtCore import QPoint, QPropertyAnimation, QSettings, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QMenu, QPushButton, QVBoxLayout, QWidget

from .chat import ChatWindow
from .ink import Ink
from .orb import Orb
from .pointer import Pointer

FONT = "font-family: 'Malgun Gothic', Consolas, sans-serif; font-size: 13px;"
LABEL_STYLE = (  # 채팅창과 같은 남색 바탕 + 파란 테두리
    "background: rgba(10, 18, 42, 238); color: #bfdbfe; border: 1.5px solid #3b82f6;"
    f"border-radius: 6px; padding: 7px 13px; {FONT}"
)
BUTTON_STYLE = (
    "QPushButton { background: rgba(10, 18, 42, 238); color: #93c5fd; border: 1.5px solid #3b82f6;"
    f"border-radius: 6px; padding: 5px 20px; {FONT} }}"
    "QPushButton:hover { background: #1d4ed8; color: white; }"
)
YES_STYLE = BUTTON_STYLE + "QPushButton { background: #2563eb; color: white; }QPushButton:hover { background: #3b82f6; }"
SAID_STYLE = LABEL_STYLE.replace("#bfdbfe", "#93c5fd").replace("#3b82f6", "#1e40af")  # 내가 한 말: 조금 더 차분하게
SAID_SECONDS = 4.5
MARGIN = 20
MAX_LABEL_WIDTH = 320


class Overlay(QWidget):
    state_changed = Signal(str)
    text_changed = Signal(str)
    ask_shown = Signal(str)
    ask_hidden = Signal()
    toggled = Signal()
    chat_requested = Signal()
    chat_replied = Signal(str)
    point_requested = Signal(int, int, str)
    said_shown = Signal(str)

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
        self.on_start = self.on_stop = None  # 나타남/사라짐 시작 때 부른다(자비스 켜기/끄기)

        self.orb = Orb()
        self.label = QLabel(wordWrap=True)
        self.label.setStyleSheet(LABEL_STYLE)
        self.label.hide()
        self.said = QLabel(wordWrap=True)  # 내가 한 말: 잠깐 보였다가 스르륵 사라지고 아래 글이 올라온다
        self.said.setStyleSheet(SAID_STYLE)
        self.said.hide()
        self._said_fx = QGraphicsOpacityEffect(self.said)
        self.said.setGraphicsEffect(self._said_fx)
        self._said_anim = QPropertyAnimation(self._said_fx, b"opacity", self, duration=700, startValue=1.0, endValue=0.0)
        self._said_anim.finished.connect(self._hide_said)
        self._said_timer = QTimer(self, singleShot=True, interval=int(SAID_SECONDS * 1000))
        self._said_timer.timeout.connect(self._said_anim.start)
        self.buttons = QWidget()
        row = QHBoxLayout(self.buttons)
        row.setContentsMargins(0, 0, 0, 0)
        for text, value in (("허락", True), ("거절", False)):
            b = QPushButton(text)
            b.setStyleSheet(YES_STYLE if value else BUTTON_STYLE)
            b.clicked.connect(lambda _=False, v=value: self._answer(v))
            row.addWidget(b)
        self.buttons.hide()

        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.addWidget(self.orb, alignment=Qt.AlignRight)
        col.addWidget(self.said, alignment=Qt.AlignRight)
        col.addWidget(self.label, alignment=Qt.AlignRight)
        col.addWidget(self.buttons, alignment=Qt.AlignRight)

        self.pointer = Pointer()
        self.ink = Ink()
        self.chat = ChatWindow()
        self.chat.submitted.connect(lambda t: self.on_chat and self.on_chat(t))

        self._bg_timer = QTimer(self, interval=500)
        self._bg_timer.timeout.connect(self._sample_bg)
        self._bg_timer.start()
        self._hide_timer = QTimer(self, singleShot=True)
        self._hide_timer.timeout.connect(self._hide_label)
        self._callback = None
        self.activity = "생각하는 중"  # 지금 하는 일(assistant가 도구마다 바꾼다)
        self._busy_n, self._busy_shown = 0, False
        self._busy = QTimer(self, interval=450)
        self._busy.timeout.connect(self._busy_tick)
        self.state_changed.connect(self.orb.set_state)
        self.state_changed.connect(self._busy_follow)  # orb 상태가 바뀐 뒤에 읽어야 한다
        self.state_changed.connect(self._ink_follow)
        self.text_changed.connect(self._show_text)
        self.ask_shown.connect(self._show_ask)
        self.ask_hidden.connect(self._hide_ask)
        self.toggled.connect(self._toggle)
        self.chat_requested.connect(self._open_chat)
        self.point_requested.connect(self.pointer.point)
        self.said_shown.connect(self._show_said)
        self.chat_replied.connect(self._show_text)  # 채팅 답은 말 없이 자막으로
        self._anchor = self._load_anchor()  # 창의 오른쪽 위 모서리. 끌어서 옮기면 바뀐다
        self._drag = None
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

    def said_by_me(self, text):
        self.said_shown.emit(text)

    def chat_reply(self, text):
        self.chat_replied.emit(text)

    def _ink_follow(self, state):
        """듣는 동안 선을 그리고, 다 들으면 멈추고, 답이 끝나면 지운다."""
        if state == "listening":
            self.ink.begin()
        elif state == "idle":
            self.ink.clear()
        else:
            self.ink.end()

    def circled_area(self):
        """방금 동그라미 친 곳(실제 화면 픽셀) 또는 None. 다른 스레드에서 읽어도 된다."""
        return self.ink.area()

    def point(self, x, y, label=""):
        self.point_requested.emit(x, y, label)

    def open_chat(self):
        self.chat_requested.emit()

    # --- GUI 스레드 ---
    def showEvent(self, event):
        self.is_shown = True
        super().showEvent(event)

    def hideEvent(self, event):
        self.is_shown = False
        super().hideEvent(event)

    def _appear(self):
        self.orb.play("in")
        self.show()
        if self.on_start:
            self.on_start()

    def _disappear(self):
        def done():
            self.hide()
            self._leaving = False

        self._leaving = True
        if self.on_stop:
            self.on_stop()
        self.chat.hide()
        self._hide_said()
        self.orb.play("out", done)

    def _toggle(self):
        if self._leaving:
            return
        self._disappear() if self.isVisible() else self._appear()

    def _open_chat(self):
        if not self.isVisible() and not self._leaving:
            self._appear()
        self.chat.open_at_cursor()

    def _sample_bg(self):
        """창 왼쪽 옆 띠의 평균색을 읽는다. 구 바로 뒤를 읽으면 자기 빛을 읽게 되므로 비켜서 읽는다."""
        if not self.isVisible():
            return
        screen = self.screen()
        g = self.geometry()
        left = max(g.left() - 60, screen.geometry().left())
        pix = screen.grabWindow(0, left, g.top(), max(g.left() - left, 1), self.orb.height())
        if pix.isNull():
            return
        c = pix.toImage().scaled(1, 1, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).pixelColor(0, 0)
        self.orb.bg = (c.red(), c.green(), c.blue())

    def _default_anchor(self):
        area = QApplication.primaryScreen().availableGeometry()
        return QPoint(area.right() - MARGIN, area.top() + MARGIN)

    def _load_anchor(self):
        """저장된 위치. 모니터가 바뀌어 화면 밖이면 오른쪽 위로 되돌린다."""
        pos = QSettings("jarvis-ko", "jarvis").value("anchor")
        screen = QApplication.screenAt(pos) if isinstance(pos, QPoint) else None
        return pos if screen else self._default_anchor()

    def _dock(self):
        """저장된 위치(기본: 오른쪽 위)에 붙인다. 오른쪽 위를 고정해 자막이 생겨도 구체는 안 움직인다."""
        self.adjustSize()
        self.move(self._anchor.x() - self.width(), self._anchor.y())

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.pos()

    def mouseDoubleClickEvent(self, event):  # 단축키가 안 먹는 창(클로드 앱 등) 위에서도 채팅창을 여는 방법
        if event.button() == Qt.LeftButton:
            self._open_chat()

    def mouseMoveEvent(self, event):
        if self._drag is not None:
            self.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, event):
        if self._drag is not None:
            self._drag = None
            self._anchor = QPoint(self.x() + self.width(), self.y())
            QSettings("jarvis-ko", "jarvis").setValue("anchor", self._anchor)

    def _show_said(self, text):
        self._said_anim.stop()
        self._said_fx.setOpacity(1.0)
        self._set_label(text, label=self.said)
        self._dock()
        self._said_timer.start()

    def _hide_said(self):
        self._said_timer.stop()
        self._said_anim.stop()
        self.said.hide()
        self._dock()

    def _set_label(self, text, rich=None, label=None):
        label = label or self.label
        # 줄바꿈되는 라벨은 너비를 정해 줘야 높이가 맞게 계산된다. rich: 색 입힌 글(우리가 만든 것만, AI 글은 항상 일반 글)
        label.setTextFormat(Qt.RichText if rich else Qt.PlainText)
        label.setText(rich or text)
        width = min(MAX_LABEL_WIDTH, label.fontMetrics().horizontalAdvance(text) + 44)
        label.setFixedWidth(width)
        label.setFixedHeight(label.heightForWidth(width))
        label.show()

    def _busy_follow(self, s):
        """생각하거나 일하는 동안 '생각하는 중 ●○○'처럼 움직이는 글을 보여 지루하지 않게 한다."""
        if s in ("thinking", "acting"):
            if not self._busy.isActive():
                self._busy_n = 0
                self._busy.start()
                self._busy_tick()
        else:
            self._busy.stop()
            if self._busy_shown and not self.buttons.isVisible():
                self.label.hide()
                self._dock()
            self._busy_shown = False

    def _busy_tick(self):
        if self.buttons.isVisible() or self.orb.state not in ("thinking", "acting"):
            return
        n = self._busy_n = self._busy_n % 3 + 1
        self._hide_timer.stop()
        dots = f'<span style="color:#60a5fa">{"●" * n}</span><span style="color:#1e3a8a">{"●" * (3 - n)}</span>'
        self._set_label(f"{self.activity}  ●●●", f"{self.activity} &nbsp;{dots}")  # 폭은 점 셋 기준으로 고정
        self._busy_shown = True
        self._dock()

    def _show_text(self, text):
        self._busy_shown = False  # 진짜 자막이 busy 글을 대신한다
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
        menu.addAction("채팅", self._open_chat)
        menu.addAction("종료", self._toggle)  # 프로그램은 살려 둔다: Ctrl+Alt로 다시 부를 수 있게
        menu.exec(event.globalPos())
