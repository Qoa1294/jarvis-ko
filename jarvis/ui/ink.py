"""Ctrl+Shift를 누른 채 마우스를 움직이면 화면에 선이 그려진다. 동그라미 친 곳을 자비스가 함께 본다.

클릭은 그대로 통과한다(마우스는 누르지 않고 움직이기만 한다).
"""
import time

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget

MIN_SIZE = 40  # 이보다 작게 움직였으면 그림이 아니라 그냥 손이 떨린 것
PAD = 12  # 동그라미 바깥도 조금 같이 본다
FADE = 0.6
LINE = QColor("#60a5fa")


class Ink(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.points = []  # 이 창 기준 좌표
        self._drawing = False
        self._fade_from = None
        self._tick = QTimer(self, interval=16)
        self._tick.timeout.connect(self._step)

    def begin(self):
        """선 그리기 시작 (말하기 키를 누름)."""
        # shortcut: 주 모니터 위에서만 그린다(스크린샷도 주 모니터뿐). 다중 모니터가 필요하면 같이 바꾼다
        self.setGeometry(QApplication.primaryScreen().geometry())
        self.points, self._drawing, self._fade_from = [], True, None
        self.show()
        self._tick.start()

    def end(self):
        """선 그리기 멈춤 (키를 뗌). 그린 선은 답이 끝날 때까지 남긴다."""
        self._drawing = False

    def clear(self):
        if self.isVisible() and self._fade_from is None:
            self._fade_from = time.monotonic()

    def area(self):
        """동그라미 친 영역을 실제 화면 픽셀 (x, y, 폭, 높이)로. 그린 게 없으면 None."""
        pts = list(self.points)
        if len(pts) < 5:
            return None
        xs, ys = [p.x() for p in pts], [p.y() for p in pts]
        if max(xs) - min(xs) < MIN_SIZE or max(ys) - min(ys) < MIN_SIZE:
            return None
        dpr = self.screen().devicePixelRatio() if self.screen() else 1.0
        x0, y0 = max(min(xs) - PAD, 0), max(min(ys) - PAD, 0)
        x1, y1 = min(max(xs) + PAD, self.width()), min(max(ys) + PAD, self.height())
        return round(x0 * dpr), round(y0 * dpr), round((x1 - x0) * dpr), round((y1 - y0) * dpr)

    def _step(self):
        if self._drawing:
            p = QPointF(self.mapFromGlobal(QCursor.pos()))
            if not self.points or (p - self.points[-1]).manhattanLength() > 2:
                self.points.append(p)
        if self._fade_from is not None and time.monotonic() - self._fade_from > FADE:
            self._tick.stop()
            self.points, self._fade_from = [], None
            self.hide()
            return
        self.update()

    def paintEvent(self, _):
        if len(self.points) < 2:
            return
        alpha = 1.0 if self._fade_from is None else max(0.0, 1 - (time.monotonic() - self._fade_from) / FADE)
        path = QPainterPath(self.points[0])
        for p in self.points[1:]:
            path.lineTo(p)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for width, a in ((12, 0.18), (6, 0.35), (3, 1.0)):  # 바깥 빛 번짐 → 가운데 선
            c = QColor(LINE)
            c.setAlphaF(a * alpha)
            p.setPen(QPen(c, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)
