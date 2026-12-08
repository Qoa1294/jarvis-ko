"""빛나는 구체. 상태마다 색과 움직임이 다르다."""
import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from .. import meter

COLORS = {
    "idle": "#4aa3ff",       # 은은하게 숨쉬기
    "listening": "#3b82f6",  # 목소리 크기에 따라 출렁
    "thinking": "#a78bfa",   # 고리가 돈다
    "speaking": "#34d399",   # 물결이 퍼진다
    "acting": "#f59e0b",     # 화면 조작 중
}
SIZE = 200
BASE = 30


class Orb(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(SIZE, SIZE)
        self.state = "idle"
        timer = QTimer(self, interval=33)
        timer.timeout.connect(self.update)
        timer.start()

    def set_state(self, state):
        self.state = state

    def _radius(self, t):
        s = self.state
        if s == "listening":
            return BASE + 4 + min(meter.level * 300, 22)
        amp, speed = {"idle": (2, 1.5), "thinking": (1, 3), "speaking": (5, 8), "acting": (2, 5)}[s]
        return BASE + amp * math.sin(t * speed)

    def paintEvent(self, _):
        t = time.monotonic()
        r = self._radius(t)
        color = QColor(COLORS[self.state])
        c = QPointF(SIZE / 2, SIZE / 2)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)

        glow = QRadialGradient(c, r * 1.7)
        for pos, alpha in ((0, 190), (0.5, 80), (1, 0)):
            glow.setColorAt(pos, QColor(color.red(), color.green(), color.blue(), alpha))
        p.setBrush(glow)
        p.drawEllipse(c, r * 1.7, r * 1.7)

        core = QRadialGradient(c - QPointF(r * 0.3, r * 0.3), r * 1.3)
        core.setColorAt(0, color.lighter(170))
        core.setColorAt(1, color)
        p.setBrush(core)
        p.drawEllipse(c, r, r)

        p.setBrush(Qt.NoBrush)
        if self.state == "thinking":
            p.setPen(QPen(color.lighter(150), 3, Qt.SolidLine, Qt.RoundCap))
            ring = r + 10
            p.drawArc(QRectF(c.x() - ring, c.y() - ring, 2 * ring, 2 * ring), int(-t * 220 * 16), 100 * 16)
        elif self.state == "speaking":
            for k in range(2):
                phase = (t * 0.9 + k * 0.5) % 1
                ring = r + phase * 28
                p.setPen(QPen(QColor(color.red(), color.green(), color.blue(), int((1 - phase) * 150)), 2))
                p.drawEllipse(c, ring, ring)
