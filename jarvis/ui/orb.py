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

# 배경과 색이 비슷해 안 보일 때 대신 쓰는 색 (밝은 것부터)
FALLBACKS = [(224, 242, 254), (103, 232, 249), (251, 191, 36), (30, 58, 138)]
MIN_CONTRAST = 130  # RGB 거리. 이보다 가까우면 색을 바꾼다


def pick(rgb, bg):
    """배경(bg)에서 잘 보이는 색을 고른다. 이미 잘 보이면 rgb 그대로."""
    def dist(c):
        return math.dist(c, bg)

    return rgb if dist(rgb) >= MIN_CONTRAST else max(FALLBACKS, key=dist)


SHUTTER_TIME = 0.65  # 나타남/사라짐 연출 시간(초)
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
# 가까운 점끼리 모두 잇는다: 점 사이가 비지 않는 촘촘한 그물
LINK = 0.6
EDGES = [(i, j) for i in range(N) for j in range(i + 1, N) if math.dist(POINTS[i], POINTS[j]) < LINK]


class Orb(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(SIZE, SIZE)
        self.state = "idle"
        self._angle = 0.0
        self._shutter = None  # (종류, 시작시각, 끝났을 때 부를 함수)
        self._scale = 1.0
        self.bg = None  # 구 주변 화면의 평균색(r, g, b). 창이 넣어 준다
        self._rgb = None  # 지금 보이는 색. 목표색으로 서서히 바뀐다
        self._last = time.monotonic()
        timer = QTimer(self, interval=33)
        timer.timeout.connect(self.update)
        timer.start()

    def set_state(self, state):
        self.state = state

    def play(self, kind, done=None):
        """셔터 연출: "out"은 위아래로 납작해져 하얀 선이 되었다가 점으로 사라지고, "in"은 그 반대."""
        self._shutter = (kind, time.monotonic(), done)

    def _shutter_shape(self, now):
        """(가로배율, 세로배율, 선밝기). 연출이 없으면 (1, 1, 0)."""
        if not self._shutter:
            return 1.0, 1.0, 0.0
        kind, t0, done = self._shutter
        t = (now - t0) / SHUTTER_TIME
        if t >= 1:
            self._shutter = None
            if done:
                QTimer.singleShot(0, done)
            return (0.0, 0.0, 0.0) if kind == "out" else (1.0, 1.0, 0.0)
        if kind == "in":
            t = 1 - t
        if t < 0.55:  # 납작해진다
            u = t / 0.55
            return 1 + 0.5 * u, max((1 - u) ** 3, 0.0), u  # 옆으로 늘어나며 납작해진다
        u = (t - 0.55) / 0.45  # 선이 양쪽에서 점으로 모였다 꺼진다
        return 1.5 * (1 - u) ** 2, 0.0, 1 - u * u

    def _project(self, now):
        """각 점을 회전·변형해 화면 좌표와 깊이(z)로 바꾼다."""
        ca, sa = math.cos(self._angle), math.sin(self._angle)
        ct, st = math.cos(TILT), math.sin(TILT)
        out = []
        for i, (x, y, z) in enumerate(POINTS):
            w = 1 + 0.04 * math.sin(now * 1.2 + i)  # 살짝 일렁임
            if self.state == "speaking":
                w += 0.10 * math.sin(now * 7 + y * 5)  # 위아래로 물결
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
        if self.bg:
            rgb = pick(rgb, self.bg)
        self._rgb = rgb if self._rgb is None else tuple(c + (t - c) * min(dt * 6, 1) for c, t in zip(self._rgb, rgb))
        rgb = tuple(int(c) for c in self._rgb)
        pts = self._project(now)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)

        center = QPointF(SIZE / 2, SIZE / 2)
        sx, sy, line = self._shutter_shape(now)
        p.translate(center)
        p.scale(max(sx, 0.001), max(sy, 0.001))
        p.translate(-center)
        glow = QRadialGradient(center, RADIUS * self._scale * 1.6)
        glow.setColorAt(0, QColor(*rgb, 70))
        glow.setColorAt(1, QColor(*rgb, 0))
        p.setBrush(glow)
        p.drawEllipse(center, RADIUS * self._scale * 1.6, RADIUS * self._scale * 1.6)
        for a, b in EDGES:
            (x1, y1, z1), (x2, y2, z2) = pts[a], pts[b]
            depth = min(max((z1 + z2) / 4 + 0.5, 0), 1)  # 뒤쪽 선은 흐리게
            p.setPen(QPen(QColor(*rgb, int(90 + 130 * depth)), 1.4))  # 뒤쪽 선도 끊겨 보이지 않게 진하게
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        p.setPen(Qt.NoPen)
        for i, (x, y, z) in enumerate(pts):
            depth = min(max((z + 1) / 2, 0), 1)  # 일렁임으로 범위를 넘을 수 있어 제한
            size = 1.6 + 2.4 * depth
            if self.state == "thinking":
                size *= 1 + 0.5 * math.sin(now * 5 + i)
            p.setBrush(QColor(*rgb, int(90 + 165 * depth)))
            p.drawEllipse(QPointF(x, y), size, size)

        if line > 0 and sx > 0.001:  # 납작해진 구 자리에 번쩍이는 하얀 선
            p.resetTransform()
            half = RADIUS * 1.1 * sx
            p.translate(center)
            p.scale(1, 0.18)  # 납작한 타원 모양의 빛 번짐
            halo = QRadialGradient(QPointF(0, 0), half * 1.3 + 1)
            halo.setColorAt(0, QColor(255, 255, 255, int(200 * line)))
            halo.setColorAt(0.4, QColor(*rgb, int(120 * line)))
            halo.setColorAt(1, QColor(*rgb, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(0, 0), half * 1.3 + 1, half * 1.3 + 1)
            p.resetTransform()
            beam = QLinearGradient(SIZE / 2 - half, 0, SIZE / 2 + half, 0)
            beam.setColorAt(0, QColor(255, 255, 255, 0))
            beam.setColorAt(0.5, QColor(255, 255, 255, int(255 * line)))
            beam.setColorAt(1, QColor(255, 255, 255, 0))
            p.setPen(QPen(QBrush(beam), 2 + 3 * line))
            p.drawLine(QPointF(SIZE / 2 - half, SIZE / 2), QPointF(SIZE / 2 + half, SIZE / 2))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, int(255 * line)))  # 선 한가운데 반짝이는 점
            r = 3 + 5 * line * (1 - min(sx / 1.5, 1))
            p.drawEllipse(center, r, r)
