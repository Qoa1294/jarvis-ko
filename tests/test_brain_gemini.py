import pytest
from google.genai import types

from jarvis import brain_gemini


def _resp(*parts):
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=list(parts)))]
    )


class FakeModels:
    def __init__(self):
        self.replies = [
            _resp(types.Part.from_function_call(name="web_search", args={"query": "날씨"})),
            _resp(types.Part(text="검색했어요.")),
        ]

    def generate_content(self, **kw):
        return self.replies.pop(0)


def test_tool_loop(monkeypatch):
    ran = []
    monkeypatch.setattr(brain_gemini.tools, "run", lambda n, a, c: ran.append((n, a)) or "ok")
    monkeypatch.setattr(brain_gemini.genai, "Client", lambda: type("C", (), {"models": FakeModels()})())
    b = brain_gemini.GeminiBrain(lambda q: True)
    assert b.ask("날씨 검색해줘") == "검색했어요."
    assert ran == [("web_search", {"query": "날씨"})]
    assert len(b.contents) == 4


def test_claude_keeps_user_message_with_image():
    pytest.importorskip("anthropic")
    from jarvis.brain import _is_user_text
    img = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": ""}}
    assert _is_user_text({"role": "user", "content": [{"type": "text", "text": "이거 뭐야"}, img]})
    assert _is_user_text({"role": "user", "content": "안녕"})
    assert not _is_user_text({"role": "user", "content": [{"type": "tool_result", "tool_use_id": "x", "content": ""}]})
