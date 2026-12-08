from . import _screen

DESCRIPTION = "현재 화면을 캡처해 본다. 클릭하거나 화면의 무언가를 가리키기(point_at) 전에 먼저 호출해 좌표를 확인한다"
PROPERTIES = {}
REQUIRED = []
DANGEROUS = False


def run():
    data, w, h = _screen.capture()
    return [
        {"type": "text", "text": f"화면 이미지 {w}x{h}. click 좌표는 이 이미지 기준이다."},
        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}},
    ]
