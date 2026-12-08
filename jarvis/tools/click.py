from . import _screen

DESCRIPTION = "화면의 한 지점을 클릭한다. 좌표는 screenshot 이미지 기준"
PROPERTIES = {
    "x": {"type": "integer", "description": "가로 좌표"},
    "y": {"type": "integer", "description": "세로 좌표"},
}
REQUIRED = ["x", "y"]
DANGEROUS = True


def run(x, y):
    import pyautogui

    sx, sy = _screen.to_screen(x, y)
    pyautogui.click(sx, sy)
    return f"({x}, {y}) 클릭함"
