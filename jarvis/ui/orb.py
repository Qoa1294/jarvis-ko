"""파란 네트워크 구체: 점(노드)과 선으로 이어진 3D 구가 돈다. 상태마다 색과 움직임이 다르다."""
import math
import time

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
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


FX_TIME = 0.9  # 나타남/사라짐 연출 시간(초)


def _rand(a, b):
    return abs(math.sin(a * 12.9898 + b * 78.233)) % 1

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
        self._v = 0.0  # 부드럽게 다듬은 목소리 크기
        self._angle = 0.0
        self._fx = None  # (종류, 시작시각, 끝났을 때 부를 함수)
        self._gone = False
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
        """나타남("in"): 흩어진 점이 모이며 선이 이어진다. 사라짐("out"): 선이 끊기며 점이 흩어진다."""
        self._fx = (kind, time.monotonic(), done)
        self._gone = False

    def _fx_progress(self, now):
        """연출 진행도 0~1. 연출이 없으면 None."""
        if not self._fx:
            return None
        kind, t0, done = self._fx
        t = (now - t0) / FX_TIME
        if t < 1:
            return t
        self._fx = None
        self._gone = kind == "out"  # 사라진 뒤 창이 숨겨지기 전까지 빈 화면 유지
        if done:
            QTimer.singleShot(0, done)
        return None

    def _project(self, now, scatter=0.0):
        """각 점을 회전·변형해 화면 좌표와 깊이(z)로 바꾼다."""
        ca, sa = math.cos(self._angle), math.sin(self._angle)
        ct, st = math.cos(TILT), math.sin(TILT)
        out = []
        for i, (x, y, z) in enumerate(POINTS):
            w = 1 + 0.04 * math.sin(now * 1.2 + i)  # 살짝 일렁임
            if self.state == "speaking":
                w += 0.10 * math.sin(now * 7 + y * 5)  # 위아래로 물결
            w += 0.22 * self._v * math.sin(now * 11 + y * 6 + i)  # 내 목소리에 맞춰 출렁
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
        loud = min(meter.level * 14, 1.0) if listening else 0.0  # 마이크 소리 0~1
        self._v += (loud - self._v) * min(dt * (18 if loud > self._v else 6), 1)  # 커질 땐 빨리, 줄 땐 천천히
        self._angle += (SPEED[self.state] + self._v * 3) * dt
        target = 1 + 0.3 * self._v
        self._scale += (target - self._scale) * min(dt * 10, 1)

        color = QColor(COLORS[self.state])
        rgb = (color.red(), color.green(), color.blue())
        if self.bg:
            rgb = pick(rgb, self.bg)
        self._rgb = rgb if self._rgb is None else tuple(c + (t - c) * min(dt * 6, 1) for c, t in zip(self._rgb, rgb))
        rgb = tuple(int(c) for c in self._rgb)
        fx = self._fx_progress(now)
        kind = self._fx[0] if self._fx else None
        scatter, fade = 0.0, 1.0
        if fx is not None:
            q = fx if kind == "out" else 1 - fx  # in은 흩어진 곳에서 모인다
            scatter, fade = q * q * 1.2, 1 - q * 0.8
            self._angle += q * 14 * dt  # 빠르게 돌다 느려진다
        pts = self._project(now, scatter)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)

        center = QPointF(SIZE / 2, SIZE / 2)
        if self._gone:
            return
        glow = QRadialGradient(center, RADIUS * self._scale * 1.6)
        glow.setColorAt(0, QColor(*rgb, int(70 + 150 * self._v)))
        glow.setColorAt(1, QColor(*rgb, 0))
        p.setBrush(glow)
        p.drawEllipse(center, RADIUS * self._scale * 1.6, RADIUS * self._scale * 1.6)
        for a, b in EDGES:
            (x1, y1, z1), (x2, y2, z2) = pts[a], pts[b]
            depth = min(max((z1 + z2) / 4 + 0.5, 0), 1)  # 뒤쪽 선은 흐리게
            keep = 1.0  # 선이 제각각 이어지거나 끊긴다
            if fx is not None:
                t = fx - 0.5 * _rand(a, b)
                keep = min(max(t * 3 - 0.3, 0), 1) if kind == "in" else min(max(1 - t * 3, 0), 1)
            if keep <= 0:
                continue
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            p.setPen(QPen(QColor(*rgb, int((90 + 130 * depth) * fade * keep)), 1.4))
            p.drawLine(QPointF(mx + (x1 - mx) * keep, my + (y1 - my) * keep),
                       QPointF(mx + (x2 - mx) * keep, my + (y2 - my) * keep))

        p.setPen(Qt.NoPen)
        for i, (x, y, z) in enumerate(pts):
            depth = min(max((z + 1) / 2, 0), 1)  # 일렁임으로 범위를 넘을 수 있어 제한
            size = (1.6 + 2.4 * depth) * (1 + 0.6 * self._v)
            if self.state == "thinking":
                size *= 1 + 0.5 * math.sin(now * 5 + i)
            p.setBrush(QColor(*rgb, int((90 + 165 * depth) * fade)))
            p.drawEllipse(QPointF(x, y), size, size)
