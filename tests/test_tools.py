import pytest

from jarvis import config, tools
from jarvis.tools import _common


@pytest.fixture
def launched(monkeypatch):
    calls = []
    monkeypatch.setattr(_common, "launch", calls.append)
    return calls


def test_registry_has_every_tool_file():
    assert {"open_app", "close_app", "screenshot", "click", "read_note", "save_note"} <= set(tools.TOOLS)
    assert all(s["input_schema"]["type"] == "object" for s in tools.SCHEMAS)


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


def test_notes_roundtrip_and_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "NOTES_DIR", tmp_path)
    tools.run("save_note", {"name": "projects/a", "content": "안녕"}, lambda q: True)
    assert tools.run("read_note", {"name": "projects/a"}, lambda q: True) == "안녕"
    assert tools.run("read_note", {"name": "../../etc/passwd"}, lambda q: True).startswith("실패")


def test_youtube_first_video_id():
    from jarvis.tools.play_youtube import first_video_id
    assert first_video_id('..."videoId":"dQw4w9WgXcQ","x"..."videoId":"aaaaaaaaaaa"') == "dQw4w9WgXcQ"
    assert not first_video_id("<html></html>")


def test_confirm_buttons_only():
    import threading
    pytest.importorskip("sounddevice")  # 마이크 라이브러리가 없는 환경에서는 건너뜀
    from jarvis import assistant

    class UI:
        def ask(self, q, cb):
            self.cb = cb
            threading.Timer(0.05, lambda: cb(False)).start()  # 거절 버튼

        def state(self, s): pass

        def close_ask(self): pass

    assert assistant.confirm(UI(), "지울까요?", False, []) is False


def test_file_tools(tmp_path, monkeypatch):
    from jarvis.tools import _files
    monkeypatch.setattr(_files, "HOME", tmp_path.resolve())
    yes = lambda q: True
    assert tools.run("write_file", {"path": "Docs/a.txt", "content": "안녕"}, lambda q: False) == "사용자가 취소함"
    assert "만들었음" in tools.run("write_file", {"path": "Docs/a.txt", "content": "안녕"}, yes)
    assert tools.run("read_file", {"path": "Docs/a.txt"}, yes) == "안녕"
    assert "a.txt" in tools.run("find_files", {"query": "A.TX"}, yes)
    assert "덮어쓰지" in tools.run("write_file", {"path": "Docs/a.txt", "content": "x"}, yes)
    for bad in ("../x.txt", "/etc/passwd", ".env", ".ssh/id_rsa", "AppData/x"):
        assert tools.run("read_file", {"path": bad}, yes).startswith("실패"), bad


def test_window_tools_registered_and_join_text():
    from jarvis.tools import read_window
    assert {"list_windows", "read_window"} <= set(tools.TOOLS)
    assert read_window.join_text(["a", " a ", None, "b"]) == "a\nb"
    assert read_window.join_text(["x" * 50], limit=10).startswith("x" * 10 + "\n…")
    if __import__("sys").platform != "win32":
        assert tools.run("list_windows", {}, lambda q: True).startswith("실패")


def test_watch_video_runs_script_and_guards_paths(monkeypatch, tmp_path):
    import subprocess
    from jarvis.tools import _files, watch_video
    seen = []

    def fake(cmd, **kw):
        seen.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="요약: 고양이 영상", stderr="")

    monkeypatch.setattr(subprocess, "run", fake)
    assert "고양이" in tools.run("watch_video", {"source": "https://youtu.be/abcdefghijk", "question": "뭐가 나와?"}, lambda q: True)
    assert seen[0][-4:] == ["--engine", "gemini", "--question", "뭐가 나와?"]
    assert tools.run("watch_video", {"source": "/etc/passwd"}, lambda q: True).startswith("실패")  # 홈 밖 파일은 올리지 않는다
    assert watch_video.SCRIPT.exists()


def _wake():
    import sys
    from unittest import mock
    for m in ("sounddevice", "faster_whisper"):  # 서버엔 없는 마이크/음성인식 라이브러리: 껍데기로 대신한다
        sys.modules.setdefault(m, mock.MagicMock())
    from jarvis import wake
    return wake


def test_wake_find_command():
    find_command = _wake().find_command
    assert find_command("노바") == ""
    assert find_command("노바, 유튜브 열어줘") == "유튜브 열어줘"
    assert find_command("로바 지금 몇 시야?") == "지금 몇 시야"
    assert find_command("노래 틀어줘") is None
    assert find_command("오늘 날씨 어때") is None


def test_wake_segmenter():
    import numpy as np
    BLOCK, Segmenter = _wake().BLOCK, _wake().Segmenter
    s = Segmenter()
    quiet, loud = np.zeros(BLOCK, "float32"), np.full(BLOCK, 0.1, "float32")
    assert all(s.feed(quiet) is None for _ in range(20))
    assert all(s.feed(loud) is None for _ in range(30))
    out = [a for a in (s.feed(quiet) for _ in range(40)) if a is not None]
    assert len(out) == 1 and len(out[0]) > 30 * BLOCK


def test_preapproved_skips_confirm():
    from jarvis import tools
    asked = []
    from unittest import mock
    with mock.patch("jarvis.tools._common.launch") as launch:
        tools.run("shutdown_pc", {}, lambda q: asked.append(q) or False)
        assert asked and not launch.called  # 허락 없으면 묻고, 거절하면 실행 안 함
        tools.preapproved.add("shutdown_pc")
        out = tools.run("shutdown_pc", {}, lambda q: asked.append("x") or False)
        tools.preapproved.clear()
    assert "/f" in launch.call_args[0][0] and len(asked) == 1 and "강제" in out
