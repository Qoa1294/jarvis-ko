import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402

from jarvis.ui.window import Overlay  # noqa: E402


@pytest.fixture
def overlay():
    app = QApplication.instance() or QApplication([])
    o = Overlay()
    o.show()
    app.processEvents()
    yield o
    o.chat.hide()
    o.hide()


def test_states_and_buttons(overlay):
    for s in ("idle", "listening", "thinking", "speaking", "acting"):
        overlay.orb.set_state(s)
        overlay.grab()  # 상태마다 그리기에서 예외가 없어야 한다
    got = []
    overlay.ask("진행할까요?", got.append)
    QApplication.processEvents()
    assert overlay.buttons.isVisible()
    overlay.buttons.findChildren(QPushButton)[1].click()  # 거절
    assert got == [False]


def test_docked_top_right(overlay):
    area = QApplication.primaryScreen().availableGeometry()
    assert overlay.y() == area.top() + 20
    assert overlay.x() + overlay.width() == area.right() - 20


def test_toggle_and_chat(overlay):
    sent = []
    overlay.on_chat = sent.append
    overlay.toggle()
    QTest.qWait(1000)  # 사라지는 연출이 끝나야 숨는다
    assert not overlay.is_shown
    overlay.open_chat()  # 숨긴 상태에서도 채팅을 열면 다시 나온다
    QTest.qWait(1000)
    assert overlay.is_shown and overlay.chat.isVisible()
    overlay.chat.input.setText("메모장 열어줘")
    overlay.chat.input.returnPressed.emit()
    assert sent == ["메모장 열어줘"]
    assert not overlay.chat.isVisible()  # Enter를 누르면 채팅창은 사라진다
    overlay.chat_reply("열었어요")  # 답은 자막 글자로
    QApplication.processEvents()
    assert overlay.label.isVisible() and overlay.label.text() == "열었어요"


def test_orb_color_adapts_to_background():
    from jarvis.ui.orb import pick
    blue = (59, 130, 246)
    assert pick(blue, (40, 90, 220)) != blue  # 파란 창 위에서는 다른 색
    assert pick(blue, (255, 255, 255)) == blue  # 흰 배경
    assert pick(blue, (30, 30, 30)) == blue  # 어두운 배경


def test_drag_moves_and_sticks(overlay, tmp_path):
    from PySide6.QtCore import QPoint, QSettings, Qt
    from PySide6.QtTest import QTest
    QSettings.setPath(QSettings.NativeFormat, QSettings.UserScope, str(tmp_path))
    start = overlay.pos()
    QTest.mousePress(overlay, Qt.LeftButton, pos=QPoint(100, 100))
    QTest.mouseMove(overlay, QPoint(60, 140))
    QTest.mouseRelease(overlay, Qt.LeftButton, pos=QPoint(60, 140))
    moved = overlay.pos()
    assert moved != start
    right = overlay.x() + overlay.width()
    overlay.text("자막이 생겨도 구체는 끈 자리에 그대로")
    QApplication.processEvents()
    assert overlay.y() == moved.y() and overlay.x() + overlay.width() == right


def test_toggle_calls_start_stop(overlay):
    calls = []
    overlay.on_start = lambda: calls.append("start")
    overlay.on_stop = lambda: calls.append("stop")
    overlay.toggle()
    QTest.qWait(1000)
    overlay.toggle()
    QTest.qWait(300)
    assert calls == ["stop", "start"]


def test_pointer_shows_and_tool_calls_it(overlay):
    from jarvis import tools
    from jarvis.tools import _screen
    _screen.pointer = overlay.point
    assert "가리킴" in tools.run("point_at", {"x": 100, "y": 80, "label": "여기를 누르세요"}, lambda q: True)
    QTest.qWait(50)
    assert overlay.pointer.isVisible()
    overlay.pointer.grab()  # 그리기에서 예외가 없어야 한다
    g = overlay.pointer.geometry()
    assert g.contains(100, 80)  # 가리킨 점이 표시 창 안에 있다 (배율 1 가정)
    overlay.pointer.hide()


def test_ink_circle_gives_area_and_follows_state(overlay):
    from PySide6.QtCore import QPointF
    overlay.state("listening")
    QTest.qWait(30)
    assert overlay.ink.isVisible()
    overlay.ink.points = [QPointF(100 + 60 * dx, 100 + 40 * dy) for dx, dy in
                          ((0, 0), (1, 0), (1, 1), (0, 1), (0, 0), (0.5, 0.5))]
    overlay.ink.grab()  # 그리기에서 예외가 없어야 한다
    assert overlay.circled_area() == (88, 88, 84, 64)  # 배율 1: 선 둘레 + 여백 12
    overlay.state("thinking")
    QTest.qWait(30)
    assert overlay.circled_area()  # 답하는 동안 남는다
    overlay.state("idle")
    QTest.qWait(800)
    assert not overlay.ink.isVisible() and overlay.circled_area() is None


def test_small_wiggle_is_not_a_circle(overlay):
    from PySide6.QtCore import QPointF
    overlay.ink.points = [QPointF(100 + i, 100) for i in range(10)]
    assert overlay.circled_area() is None


def test_ink_closes_and_locks_when_loop_meets_start(overlay, monkeypatch):
    import math
    from PySide6.QtCore import QPoint
    from jarvis.ui import ink as ink_mod
    overlay.state("listening")
    QTest.qWait(20)
    ink = overlay.ink
    loop = [QPoint(300 + round(120 * math.cos(t / 30 * 2 * math.pi)), 300 + round(60 * math.sin(t / 30 * 2 * math.pi)))
            for t in range(31)] + [QPoint(600, 600)]
    for pos in loop:
        monkeypatch.setattr(ink_mod.QCursor, "pos", staticmethod(lambda pos=pos: ink.mapToGlobal(pos)))
        ink._step()
    assert ink._closed_at is not None and not ink._drawing
    assert ink.points[-1] == ink.points[0]  # 닫혔고, 그 뒤 (600, 600)은 안 그려졌다
    ink.grab()
    overlay.state("idle")


def test_click_elsewhere_clears_ink(overlay, monkeypatch):
    from PySide6.QtCore import QPointF
    overlay.state("listening")
    QTest.qWait(20)
    overlay.state("thinking")  # 선 그리기 끝
    overlay.ink.points = [QPointF(10 * i, 10 * i) for i in range(10)]
    monkeypatch.setattr(overlay.ink, "_clicked", lambda: True)
    QTest.qWait(800)
    assert not overlay.ink.isVisible()


def test_busy_caption_animates_then_gives_way_to_reply(overlay):
    overlay.activity = "파일 찾는 중"
    overlay.state("acting")
    QTest.qWait(30)
    first = overlay.label.text()
    assert overlay.label.isVisible() and "파일 찾는 중" in first and "●" in first
    QTest.qWait(500)
    assert overlay.label.text() != first  # 점이 움직인다
    overlay.state("speaking")
    QTest.qWait(30)
    assert not overlay.label.isVisible()  # 생각이 끝나면 사라진다
    overlay.text("안녕하세요")
    overlay.state("idle")
    QTest.qWait(30)
    assert overlay.label.isVisible() and overlay.label.text() == "안녕하세요"  # 진짜 자막은 남는다


def test_said_shows_then_fades_and_busy_line_moves_up(overlay, monkeypatch):
    from jarvis.ui import window
    monkeypatch.setattr(overlay._said_timer, "setInterval", overlay._said_timer.setInterval)
    overlay._said_timer.setInterval(100)
    overlay.said_by_me("유튜브에 연결해줘")
    overlay.activity = "생각하는 중"
    overlay.state("thinking")
    QTest.qWait(50)
    assert overlay.said.isVisible() and overlay.said.text() == "유튜브에 연결해줘"
    assert overlay.label.isVisible() and overlay.said.y() < overlay.label.y()  # 내 말이 위, 로딩이 아래
    y0 = overlay.label.y()
    QTest.qWait(1000)  # 100ms 뒤 700ms 사라짐
    assert not overlay.said.isVisible()
    assert overlay.label.isVisible() and overlay.label.y() < y0  # 아래 글이 올라온다


def test_double_click_orb_opens_chat(overlay):
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    ov = overlay
    ov.show()
    p = QPointF(10, 10)
    ov.mouseDoubleClickEvent(QMouseEvent(QEvent.MouseButtonDblClick, p, p, Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))
    assert ov.chat.isVisible()
