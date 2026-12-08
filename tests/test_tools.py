import pytest

from jarvis import tools


@pytest.fixture
def launched(monkeypatch):
    calls = []
    monkeypatch.setattr(tools, "_launch", calls.append)
    return calls


def test_alias_and_launch(launched):
    assert "실행함" in tools.run("open_app", {"name": "메모장"}, lambda q: True)
    assert launched == [["cmd", "/c", "start", "", "notepad"]]


def test_shell_metachars_rejected(launched):
    out = tools.run("open_app", {"name": "calc & del *"}, lambda q: True)
    assert out.startswith("실패") and not launched


def test_dangerous_needs_confirm(launched):
    assert tools.run("close_app", {"name": "메모장"}, lambda q: False) == "사용자가 취소함"
    assert not launched
    tools.run("close_app", {"name": "메모장"}, lambda q: True)
    assert launched == [["taskkill", "/IM", "notepad.exe", "/F"]]


def test_unknown_tool_and_bad_url():
    assert "알 수 없는" in tools.run("rm_rf", {}, lambda q: True)
    assert tools.run("open_url", {"url": "file:///etc/passwd"}, lambda q: True).startswith("실패")
