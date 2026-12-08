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
