from . import _common

DESCRIPTION = "브라우저에서 웹 주소를 연다 (예: 유튜브 열어줘 → https://www.youtube.com)"
PROPERTIES = {"url": {"type": "string", "description": "http(s) 주소"}}
REQUIRED = ["url"]
DANGEROUS = False


def run(url):
    if not url.startswith(("http://", "https://")):
        raise ValueError("http(s) 주소만 열 수 있습니다")
    _common.open_web(url)
    return "열었음"
