import re
import urllib.request
from . import _common
from urllib.parse import quote_plus

DESCRIPTION = "유튜브에서 검색해 첫 번째 영상을 바로 재생한다. 노래나 영상을 틀어 달라고 했을 때만 쓴다 ('유튜브 열어/연결해'는 open_url로 youtube.com만 연다)"
PROPERTIES = {"query": {"type": "string", "description": "검색어 (예: 아이유 좋은날)"}}
REQUIRED = ["query"]
DANGEROUS = False


def first_video_id(html):
    m = re.search(r'"videoId":"([\w-]{11})"', html)
    return m and m.group(1)


def run(query):
    search = "https://www.youtube.com/results?search_query=" + quote_plus(query)
    # shortcut: 검색 결과 HTML에서 첫 영상 id를 뽑는다. 유튜브가 구조를 바꾸면 검색 페이지만 연다
    req = urllib.request.Request(search, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "ko"})
    try:
        vid = first_video_id(urllib.request.urlopen(req, timeout=5).read().decode("utf-8", "ignore"))
    except OSError:
        vid = None
    if not vid:
        _common.open_web(search)
        return f"'{query}' 검색 결과를 열었음 (바로 재생은 못 함)"
    _common.open_web(f"https://www.youtube.com/watch?v={vid}")
    return f"'{query}' 재생함"
