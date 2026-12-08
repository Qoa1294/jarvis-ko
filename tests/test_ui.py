import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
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
    overlay.buttons.findChildren(QPushButton)[1].click()  # 아니오
    assert got == [False]


def test_docked_top_right(overlay):
    area = QApplication.primaryScreen().availableGeometry()
    assert overlay.y() == area.top() + 20
    assert overlay.x() + overlay.width() == area.right() - 20


def test_toggle_and_chat(overlay):
    sent = []
    overlay.on_chat = sent.append
    overlay.toggle()
    QApplication.processEvents()
    assert not overlay.is_shown
    overlay.open_chat()  # 숨긴 상태에서도 채팅을 열면 다시 나온다
    QApplication.processEvents()
    assert overlay.is_shown and overlay.chat.isVisible()
    overlay.chat.input.setText("메모장 열어줘")
    overlay.chat.input.returnPressed.emit()
    assert sent == ["메모장 열어줘"]
    overlay.chat_reply("열었어요 <b>")
    QApplication.processEvents()
    assert "열었어요 &lt;b&gt;" in overlay.chat.log.toHtml()
