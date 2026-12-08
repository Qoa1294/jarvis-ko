from . import _common
from urllib.parse import quote_plus

DESCRIPTION = "브라우저에서 구글 검색을 연다"
PROPERTIES = {"query": {"type": "string", "description": "검색어"}}
REQUIRED = ["query"]
DANGEROUS = False


def run(query):
    _common.open_web("https://www.google.com/search?q=" + quote_plus(query))
    return f"'{query}' 검색함"
