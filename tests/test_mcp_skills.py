import json
import sys
import types

import pytest

from jarvis import tools
from jarvis.tools import _skills, install_skill

yes = lambda q: True  # noqa: E731


def test_skill_save_index_use_and_no_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(_skills, "DIR", tmp_path)
    assert tools.run("save_skill", {"name": "주간 보고", "description": "금요일 보고서 쓸 때", "steps": "1. 노트 읽기"}, lambda q: False) == "사용자가 취소함"
    assert "저장함" in tools.run("save_skill", {"name": "주간 보고", "description": "금요일 보고서 쓸 때", "steps": "1. 노트 읽기"}, yes)
    assert "주간-보고: 금요일 보고서 쓸 때" in _skills.index()
    assert tools.run("use_skill", {"name": "주간-보고"}, yes) == "1. 노트 읽기"
    assert "덮어쓰지" in tools.run("save_skill", {"name": "주간-보고", "description": "x", "steps": "y"}, yes)
    assert tools.run("use_skill", {"name": "../etc"}, yes).startswith("실패")


def test_install_skill_url_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(_skills, "DIR", tmp_path)
    assert install_skill.raw_url("https://github.com/o/r/blob/main/a/SKILL.md") == \
        "https://raw.githubusercontent.com/o/r/main/a/SKILL.md"
    assert install_skill.raw_url("https://github.com/o/r/tree/main/skills/x/") == \
        "https://raw.githubusercontent.com/o/r/main/skills/x/SKILL.md"
    assert tools.run("install_skill", {"url": "https://evil.example/SKILL.md"}, yes).startswith("실패")
    assert _skills.parse("그냥 글") is None


SERVER = '''
from mcp.server.fastmcp import FastMCP
app = FastMCP("t")

@app.tool()
def add(a: int, b: int) -> str:
    """두 수를 더한다"""
    return str(a + b)

app.run()
'''


def test_mcp_server_tools_register_and_run(tmp_path, monkeypatch):
    pytest.importorskip("mcp.server.fastmcp")
    from jarvis import mcp_tools
    script = tmp_path / "srv.py"
    script.write_text(SERVER)
    cfg = tmp_path / "mcp.json"
    cfg.write_text(json.dumps({"mcpServers": {"t": {"command": "python", "args": [str(script)]},
                                              "bad": {"command": "no-such-program-xyz"}}}))
    monkeypatch.setattr(mcp_tools, "CONFIG", cfg)
    monkeypatch.setattr(mcp_tools, "CONNECT_SECONDS", 20)
    fake = types.SimpleNamespace(TOOLS={}, SCHEMAS=[])
    mcp_tools.load(fake)  # 안 되는 서버('bad')가 있어도 나머지는 등록된다
    assert list(fake.TOOLS) == ["mcp_t_add"]
    assert fake.TOOLS["mcp_t_add"].DANGEROUS  # 읽기 전용 표시가 없으면 허락을 묻는다
    assert fake.SCHEMAS[0]["input_schema"]["required"] == ["a", "b"]
    assert fake.TOOLS["mcp_t_add"].run(a=2, b=3) == "5"
