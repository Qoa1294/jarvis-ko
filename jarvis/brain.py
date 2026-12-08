from anthropic import Anthropic

from . import memory, tools
from .config import MODEL

SYSTEM = (
    "당신은 Windows PC를 음성으로 제어하는 한국어 비서 '자비스'입니다. "
    "답변은 소리로 읽히므로 한두 문장, 마크다운 없이 짧게 말하세요. "
    "컴퓨터 조작이 필요하면 도구를 쓰고, 못 하는 일은 솔직히 말하세요. "
    "화면 조작(클릭·입력)은 먼저 screenshot으로 화면을 본 뒤 하세요."
)
MAX_MESSAGES = 40
MAX_STEPS = 6


class Brain:
    def __init__(self, confirm):
        self.client = Anthropic()
        self.confirm = confirm
        self.messages = []

    def _trim(self):
        # tool_use/tool_result 짝이 깨지지 않게 사용자 텍스트 메시지에서 자른다
        while len(self.messages) > MAX_MESSAGES or (
            self.messages and not isinstance(self.messages[0]["content"], str)
        ):
            self.messages.pop(0)

    def ask(self, text):
        self.messages.append({"role": "user", "content": text})
        self._trim()
        for _ in range(MAX_STEPS):
            resp = self.client.messages.create(
                model=MODEL, max_tokens=1024, system=SYSTEM + memory.load_context(),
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
