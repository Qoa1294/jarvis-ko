"""파란 네트워크 구체: 점(노드)과 선으로 이어진 3D 구가 돈다. 상태마다 색과 움직임이 다르다."""
import math
import time

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from .. import meter

COLORS = {
    "idle": "#3b82f6",       # 천천히 돈다
    "listening": "#60a5fa",  # 목소리 크기에 따라 부풀고 빨라진다
    "thinking": "#a78bfa",   # 빠르게 돌며 노드가 깜빡인다
    "speaking": "#22d3ee",   # 표면이 물결친다
    "acting": "#f59e0b",     # 화면 조작 중
}

def _rand(a, b):
    return abs(math.sin(a * 12.9898 + b * 78.233)) % 1


FX_TIME = 1.1  # 나타남/사라짐 연출 시간(초)
SPEED = {"idle": 0.35, "listening": 0.6, "thinking": 1.8, "speaking": 0.8, "acting": 1.2}
SIZE = 200
RADIUS = 58
N = 72
TILT = 0.35


def _fibonacci_sphere(n):
    golden = math.pi * (3 - math.sqrt(5))
    pts = []
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - y * y)
        pts.append((math.cos(i * golden) * r, y, math.sin(i * golden) * r))
    return pts


POINTS = _fibonacci_sphere(N)
# 각 점을 가장 가까운 3개 이웃과 잇는다
EDGES = sorted({
    tuple(sorted((i, j)))
    for i, p in enumerate(POINTS)
    for j in sorted(range(N), key=lambda j: math.dist(p, POINTS[j]))[1:4]
})


class Orb(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(SIZE, SIZE)
        self.state = "idle"
        self._angle = 0.0
        self._fx = None
        self._scale = 1.0
        self._last = time.monotonic()
        timer = QTimer(self, interval=33)
        timer.timeout.connect(self.update)
        timer.start()

    def set_state(self, state):
        self.state = state

    def burst(self, kind):
        """나타남("in") / 사라짐("out") 연출 시작: 점이 모이거나 흩어지고 고리가 퍼진다."""
        self._fx = (kind, time.monotonic())

    def _fx_progress(self, now):
        if not self._fx:
            return None
        p = (now - self._fx[1]) / FX_TIME
        if p >= 1:
            self._fx = None
            return None
        return p

    def _project(self, now, scatter=0.0):
        """각 점을 회전·변형해 화면 좌표와 깊이(z)로 바꾼다."""
        ca, sa = math.cos(self._angle), math.sin(self._angle)
        ct, st = math.cos(TILT), math.sin(TILT)
        out = []
        for i, (x, y, z) in enumerate(POINTS):
            w = 1 + 0.04 * math.sin(now * 1.2 + i)  # 살짝 일렁임
            if self.state == "speaking":
                w += 0.10 * math.sin(now * 7 + y * 5)  # 위아래로 물결
            w += scatter * (0.8 + 0.7 * math.sin(i * 12.9898))  # 연출 중 점이 흩어진 정도
            x, y, z = x * w, y * w, z * w
            x, z = x * ca + z * sa, -x * sa + z * ca
            y, z = y * ct - z * st, y * st + z * ct
            k = RADIUS * self._scale * (1 + 0.15 * z)  # 가까운 쪽이 조금 더 크게
            out.append((SIZE / 2 + x * k, SIZE / 2 + y * k, z))
        return out

    def paintEvent(self, _):
        now = time.monotonic()
        dt = min(now - self._last, 0.1)
        self._last = now
        listening = self.state == "listening"
        self._angle += (SPEED[self.state] + (meter.level * 8 if listening else 0)) * dt
        target = 1 + (min(meter.level * 4, 0.35) if listening else 0)
        self._scale += (target - self._scale) * min(dt * 10, 1)

        color = QColor(COLORS[self.state])
        rgb = (color.red(), color.green(), color.blue())
        fx = self._fx_progress(now)
        scatter, fade = 0.0, 1.0
        if fx is not None:
            kind = self._fx[0]
            q = fx if kind == "out" else 1 - fx  # in은 흩어진 상태에서 모인다
            scatter, fade = q * q * 1.2, 1 - q * (0.5 if kind == "out" else 0.9)
            self._angle += (1 - fx) * 14 * dt if kind == "in" else fx * 14 * dt  # 빠르게 돌며 등장/퇴장
        pts = self._project(now, scatter)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)

        center = QPointF(SIZE / 2, SIZE / 2)
        glow = QRadialGradient(center, RADIUS * self._scale * 1.6)
        glow.setColorAt(0, QColor(*rgb, 70 + (int(140 * math.sin(math.pi * fx)) if fx is not None else 0)))  # 연출 중간에 핵이 번쩍
        glow.setColorAt(1, QColor(*rgb, 0))
        p.setBrush(glow)
        p.drawEllipse(center, RADIUS * self._scale * 1.6, RADIUS * self._scale * 1.6)
        sweep_y = None
        if fx is not None:  # 빛줄기가 위→아래(등장) / 아래→위(퇴장)로 훑고 지나간다
            r = RADIUS * 1.15
            sweep_y = SIZE / 2 + (-r + 2 * r * fx if self._fx[0] == "in" else r - 2 * r * fx)
            half = math.sqrt(max(r * r - (sweep_y - SIZE / 2) ** 2, 0))
            beam = QLinearGradient(SIZE / 2 - half, 0, SIZE / 2 + half, 0)
            beam.setColorAt(0, QColor(191, 219, 254, 0))
            beam.setColorAt(0.5, QColor(224, 242, 254, 230))
            beam.setColorAt(1, QColor(191, 219, 254, 0))
            p.setPen(QPen(QBrush(beam), 2))
            p.drawLine(QPointF(SIZE / 2 - half, sweep_y), QPointF(SIZE / 2 + half, sweep_y))
            p.setPen(Qt.NoPen)

        for a, b in EDGES:
            (x1, y1, z1), (x2, y2, z2) = pts[a], pts[b]
            depth = min(max((z1 + z2) / 4 + 0.5, 0), 1)  # 뒤쪽 선은 흐리게
            keep = 1.0  # 사라질 때 선마다 제각각 끊어져 가운데로 오그라들며 흩어진다
            if fx is not None:
                t = fx - 0.5 * _rand(a, b)
                keep = min(max(1 - t * 3, 0), 1) if self._fx[0] == "out" else min(max(t * 3 - 0.3, 0), 1)
            if keep <= 0:
                continue
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            p.setPen(QPen(QColor(*rgb, int((25 + 95 * depth) * fade * keep)), 1))
            p.drawLine(QPointF(mx + (x1 - mx) * keep, my + (y1 - my) * keep),
                       QPointF(mx + (x2 - mx) * keep, my + (y2 - my) * keep))

        p.setPen(Qt.NoPen)
        for i, (x, y, z) in enumerate(pts):
            depth = min(max((z + 1) / 2, 0), 1)  # 일렁임으로 범위를 넘을 수 있어 제한
            size = 1.6 + 2.4 * depth
            if self.state == "thinking":
                size *= 1 + 0.5 * math.sin(now * 5 + i)
            c = QColor(*rgb, int((90 + 165 * depth) * fade))
            if sweep_y is not None and abs(y - sweep_y) < 16:  # 빛줄기가 지나는 점은 하얗게 번쩍
                hit = 1 - abs(y - sweep_y) / 16
                c = QColor(int(rgb[0] + (235 - rgb[0]) * hit), int(rgb[1] + (245 - rgb[1]) * hit), 255, 255)
                size *= 1 + 1.2 * hit
            p.setBrush(c)
            p.drawEllipse(QPointF(x, y), size, size)
