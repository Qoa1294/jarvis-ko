"""Gemini 두뇌 (무료 구글 API 키로 사용 가능). Brain과 같은 ask() 인터페이스."""
import base64
import time

from google import genai
from google.genai import types

from . import tools
from .config import GEMINI_MODEL, THINKING
from .prompt import MAX_MESSAGES, MAX_STEPS, system

DECLARATIONS = [
    types.FunctionDeclaration(
        name=s["name"], description=s["description"], parameters_json_schema=s["input_schema"]
    )
    for s in tools.SCHEMAS
]


def _split(result):
    """도구 결과(문자열 또는 content 블록 목록)를 (글자, 이미지 파트 목록)으로 나눈다."""
    if isinstance(result, str):
        return result, []
    text = " ".join(b["text"] for b in result if b["type"] == "text")
    images = [
        types.Part.from_bytes(data=base64.b64decode(b["source"]["data"]), mime_type=b["source"]["media_type"])
        for b in result if b["type"] == "image"
    ]
    return text, images


class GeminiBrain:
    def __init__(self, confirm):
        self.client = genai.Client()  # GEMINI_API_KEY 또는 GOOGLE_API_KEY를 읽는다
        self.confirm = confirm
        self.contents = []

    def _trim(self):
        # 함수 호출/응답 짝이 깨지지 않게 사용자 글자 메시지에서 자른다
        def is_user_text(c):
            return c.role == "user" and c.parts and c.parts[0].text is not None

        while len(self.contents) > MAX_MESSAGES or (self.contents and not is_user_text(self.contents[0])):
            self.contents.pop(0)

    def ask(self, text, images=()):
        """images: 도구 결과와 같은 모양의 이미지 블록들 (동그라미 친 화면 등)."""
        parts = [types.Part(text=text)] + _split(list(images))[1]
        self.contents.append(types.Content(role="user", parts=parts))
        self._trim()
        config = types.GenerateContentConfig(
            system_instruction=system(),
            tools=[types.Tool(function_declarations=DECLARATIONS)],
            thinking_config=types.ThinkingConfig(thinking_level=THINKING.upper()),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        for _ in range(MAX_STEPS):
            t = time.perf_counter()
            resp = self.client.models.generate_content(
                model=GEMINI_MODEL, contents=self.contents, config=config
            )
            print(f"  (모델 호출 {time.perf_counter() - t:.1f}초)")
            reply = resp.candidates[0].content
            self.contents.append(reply)
            calls = [p.function_call for p in reply.parts or [] if p.function_call]
            if not calls:
                return (resp.text or "").strip()
            parts, images = [], []
            for c in calls:
                out, imgs = _split(tools.run(c.name, dict(c.args or {}), self.confirm))
                parts.append(types.Part.from_function_response(name=c.name, response={"result": out}))
                images += imgs
            self.contents.append(types.Content(role="user", parts=parts + images))
        return "작업이 길어져서 중단했어요."
