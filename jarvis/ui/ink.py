"""Ctrl+Shift를 누른 채 마우스를 움직이면 화면에 선이 그려진다. 동그라미 친 곳을 자비스가 함께 본다.

클릭은 그대로 통과한다(마우스는 누르지 않고 움직이기만 한다).
"""
import sys
import time

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget

if sys.platform == "win32":
    import ctypes

MIN_SIZE = 40  # 이보다 작게 움직였으면 그림이 아니라 그냥 손이 떨린 것
PAD = 12  # 동그라미 바깥도 조금 같이 본다
FADE = 0.6
LINE = QColor("#22e5e5")  # 형광 청록
CLOSE_DIST = 28  # 선 끝이 시작점에 이만큼 가까워지면 동그라미가 닫힌 것
FLASH = 0.5


class Ink(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.points = []  # 이 창 기준 좌표
        self._drawing = False
        self._closed_at = None  # 동그라미가 닫힌 시각: 그 뒤로 선은 고정되고 밝아진다
        self._fade_from = None
        self._tick = QTimer(self, interval=16)
        self._tick.timeout.connect(self._step)

    def begin(self):
        """선 그리기 시작 (말하기 키를 누름)."""
        # shortcut: 주 모니터 위에서만 그린다(스크린샷도 주 모니터뿐). 다중 모니터가 필요하면 같이 바꾼다
        self.setGeometry(QApplication.primaryScreen().geometry())
        self.points, self._drawing, self._fade_from, self._closed_at = [], True, None, None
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

    def _loops(self):
        """한 바퀴 돌아 시작점 근처로 돌아왔나."""
        pts = self.points
        if len(pts) < 12:
            return False
        xs, ys = [q.x() for q in pts], [q.y() for q in pts]
        big = max(xs) - min(xs) >= MIN_SIZE and max(ys) - min(ys) >= MIN_SIZE
        return big and (pts[-1] - pts[0]).manhattanLength() < CLOSE_DIST

    @staticmethod
    def _clicked():
        """마우스 버튼이 눌려 있나 (이 창은 클릭이 통과하므로 직접 본다)."""
        if sys.platform != "win32":
            return bool(QApplication.mouseButtons())
        get = ctypes.windll.user32.GetAsyncKeyState
        return any(get(vk) & 0x8000 for vk in (0x01, 0x02, 0x04))

    def _step(self):
        if not self._drawing and self._fade_from is None and self.points and self._clicked():
            self.clear()  # 다른 곳을 누르면 선을 지운다 (채팅창처럼)
        if self._drawing:
            p = QPointF(self.mapFromGlobal(QCursor.pos()))
            if not self.points or (p - self.points[-1]).manhattanLength() > 2:
                self.points.append(p)
                if self._loops():
                    self.points.append(self.points[0])  # 끝을 시작점에 붙여 닫는다
                    self._drawing, self._closed_at = False, time.monotonic()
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
        glow, wide = 0.6, 1.0  # 그리는 중엔 조금 흐리게
        if self._closed_at is not None:  # 닫히면 번쩍 밝아졌다가 밝은 채로 고정
            flash = max(0.0, 1 - (time.monotonic() - self._closed_at) / FLASH)
            glow, wide = 1.4 + 0.6 * flash, 1.2 + 0.8 * flash
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for width, a in ((14, 0.15), (7, 0.35), (3.5, 0.9)):  # 바깥 빛 번짐 → 가운데 선 (흰색 없이 한 색)
            c = QColor(LINE)
            c.setAlphaF(min(a * glow, 1.0) * alpha)
            p.setPen(QPen(c, width * wide, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)
