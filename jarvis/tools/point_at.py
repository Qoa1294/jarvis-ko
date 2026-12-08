from . import _screen

DESCRIPTION = "화면의 한 곳을 파란 고리와 설명 글로 가리켜 보여 준다 (예: 눌러야 할 버튼 알려 주기). 좌표는 screenshot 이미지 기준"
PROPERTIES = {
    "x": {"type": "integer", "description": "가로 좌표"},
    "y": {"type": "integer", "description": "세로 좌표"},
    "label": {"type": "string", "description": "가리킨 곳에 붙일 짧은 설명 (예: 여기를 누르세요)"},
}
REQUIRED = ["x", "y"]
DANGEROUS = False


def run(x, y, label=""):
    if _screen.pointer is None:
        raise RuntimeError("화면 표시를 쓸 수 없음")
    _screen.pointer(*_screen.to_screen(x, y), label)
    return f"({x}, {y})를 가리킴. 5초 뒤 사라짐"
