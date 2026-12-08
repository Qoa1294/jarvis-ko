import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402

from jarvis.ui.window import Overlay  # noqa: E402


def test_overlay_states_and_buttons():
    app = QApplication.instance() or QApplication([])
    o = Overlay()
    o.show()
    for s in ("idle", "listening", "thinking", "speaking", "acting"):
        o.orb.set_state(s)
        o.grab()  # 상태마다 그리기에서 예외가 없어야 한다
    got = []
    o.ask("진행할까요?", got.append)
    app.processEvents()
    assert o.buttons.isVisible() is True
    o.buttons.findChildren(QPushButton)[1].click()  # 아니오
    assert got == [False]
