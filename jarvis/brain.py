"""Claude 두뇌."""
from anthropic import Anthropic

from . import tools
from .config import MODEL
from .prompt import MAX_MESSAGES, MAX_STEPS, system


def _is_user_text(m):
    c = m["content"]
    return m["role"] == "user" and (isinstance(c, str) or c[0].get("type") == "text")


class Brain:
    def __init__(self, confirm):
        self.client = Anthropic()
        self.confirm = confirm
        self.messages = []

    def _trim(self):
        # tool_use/tool_result 짝이 깨지지 않게 사용자 텍스트 메시지에서 자른다
        while len(self.messages) > MAX_MESSAGES or (
            self.messages and not _is_user_text(self.messages[0])
        ):
            self.messages.pop(0)

    def ask(self, text, images=()):
        content = [{"type": "text", "text": text}, *images] if images else text
        self.messages.append({"role": "user", "content": content})
        self._trim()
        for _ in range(MAX_STEPS):
            resp = self.client.messages.create(
                model=MODEL, max_tokens=1024, system=system(),
                tools=tools.SCHEMAS, messages=self.messages,
            )
            self.messages.append({"role": "assistant", "content": resp.content})
            uses = [b for b in resp.content if b.type == "tool_use"]
            if not uses:
                return "".join(b.text for b in resp.content if b.type == "text").strip()
            results = [
                {"type": "tool_result", "tool_use_id": u.id,
                 "content": tools.run(u.name, u.input, self.confirm)}
                for u in uses
            ]
            self.messages.append({"role": "user", "content": results})
        return "작업이 길어져서 중단했어요."
