"""화면의 한 지점을 가리키는 표시: 퍼지는 파란 고리 + 설명 글. 클릭은 그대로 통과하고 몇 초 뒤 사라진다."""
import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget

W, H, TOP = 320, 130, 50  # 창 크기, 고리 중심이 창 위에서 떨어진 거리
SHOW_SECONDS = 5
BLUE = QColor("#3b82f6")


class Pointer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(W, H)
        self._label, self._t0, self._c = "", 0.0, QPointF(W / 2, TOP)
        self._tick = QTimer(self, interval=16)
        self._tick.timeout.connect(self.update)
        self._off = QTimer(self, singleShot=True, interval=SHOW_SECONDS * 1000)
        self._off.timeout.connect(self.hide)

    def point(self, x, y, label=""):
        """x, y: 실제 화면 픽셀(스크린샷 기준). Qt 좌표(배율 적용)로 바꿔 그 자리를 가리킨다."""
        screen = QApplication.primaryScreen()  # shortcut: 스크린샷이 주 모니터뿐이라 주 모니터 기준. 다중 모니터 캡처를 지원하면 같이 바꾼다
        geo, dpr = screen.geometry(), screen.devicePixelRatio()
        gx, gy = geo.x() + x / dpr, geo.y() + y / dpr
        wx = min(max(gx - W / 2, geo.left()), geo.right() - W)  # 가장자리에서 글이 잘리지 않게
        wy = min(max(gy - TOP, geo.top()), geo.bottom() - H)
        self._c = QPointF(gx - wx, gy - wy)
        self._label, self._t0 = label, time.monotonic()
        self.move(round(wx), round(wy))
        self.show()
        self.raise_()
        self._tick.start()
        self._off.start()

    def hideEvent(self, event):
        self._tick.stop()
        super().hideEvent(event)

    def paintEvent(self, _):
        t = time.monotonic() - self._t0
        fade = min(max((SHOW_SECONDS - t) / 0.6, 0), 1)  # 끝에서 부드럽게 사라짐
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self._c
        for k in range(2):  # 안에서 바깥으로 퍼지는 고리 두 개
            ph = (t * 0.9 + k * 0.5) % 1
            col = QColor(BLUE)
            col.setAlphaF((1 - ph) * 0.9 * fade)
            p.setPen(QPen(col, 3))
            p.drawEllipse(c, 12 + 30 * ph, 12 + 30 * ph)
        core = QColor(BLUE)
        core.setAlphaF(fade)
        p.setPen(Qt.NoPen)
        p.setBrush(core)
        p.drawEllipse(c, 5 + math.sin(t * 8), 5 + math.sin(t * 8))
        if self._label:
            fm = QFontMetrics(p.font())
            w = min(fm.horizontalAdvance(self._label) + 24, W - 8)
            box = QRectF(min(max(c.x() - w / 2, 4), W - w - 4), c.y() + 34, w, 30)
            bg = QColor(10, 18, 42, int(235 * fade))
            p.setBrush(bg)
            edge = QColor(BLUE)
            edge.setAlphaF(fade)
            p.setPen(QPen(edge, 2))
            p.drawRoundedRect(box, 8, 8)
            txt = QColor("#bfdbfe")
            txt.setAlphaF(fade)
            p.setPen(txt)
            p.drawText(box, Qt.AlignCenter, fm.elidedText(self._label, Qt.ElideRight, int(w - 16)))
