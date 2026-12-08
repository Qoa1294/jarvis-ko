"""화면 캡처와 좌표 변환. 모델이 보는 이미지는 축소본이라 클릭 좌표를 실제 화면 좌표로 환산한다."""
import base64
import ctypes
import io
import sys

MAX_WIDTH = 1280
_scale = 1.0  # 실제 화면 / 모델이 본 이미지
pointer = None  # 앱이 화면에 표시를 띄우는 함수(x, y, 글)를 넣는다


def _dpi_aware():
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass


def capture():
    """(PNG base64, 이미지 폭, 이미지 높이)"""
    global _scale
    _dpi_aware()
    import pyautogui

    img = pyautogui.screenshot()
    _scale = max(1.0, img.width / MAX_WIDTH)
    if _scale > 1.0:
        img = img.resize((round(img.width / _scale), round(img.height / _scale)))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return base64.standard_b64encode(buf.getvalue()).decode(), img.width, img.height


def capture_area(x, y, w, h):
    """화면의 한 부분(실제 픽셀)을 PNG base64로."""
    _dpi_aware()
    import pyautogui

    img = pyautogui.screenshot(region=(x, y, w, h))
    if img.width > MAX_WIDTH:
        img = img.resize((MAX_WIDTH, round(img.height * MAX_WIDTH / img.width)))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return base64.standard_b64encode(buf.getvalue()).decode()


def to_screen(x, y):
    """모델이 본 이미지 좌표 -> 실제 화면 좌표"""
    return round(x * _scale), round(y * _scale)
