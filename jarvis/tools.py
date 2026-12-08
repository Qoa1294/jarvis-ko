"""Claude가 호출하는 PC 제어 도구. dangerous=True 인 도구는 실행 전 음성 확인을 받는다."""
import re
import subprocess
import sys
import webbrowser
from urllib.parse import quote_plus

# 자주 쓰는 한국어 이름 -> 실행 파일 (없으면 말한 이름 그대로 시도)
ALIASES = {
    "메모장": "notepad", "계산기": "calc", "그림판": "mspaint", "탐색기": "explorer",
    "크롬": "chrome", "엣지": "msedge", "작업 관리자": "taskmgr", "터미널": "wt",
}
_SAFE_NAME = re.compile(r"^[\w .\-]+$")  # 셸 특수문자 차단


def _launch(cmd):
    if sys.platform != "win32":
        raise RuntimeError("Windows에서만 동작합니다")
    subprocess.Popen(cmd)


def _app(name):
    name = ALIASES.get(name.strip(), name.strip())
    if not _SAFE_NAME.match(name):
        raise ValueError(f"허용되지 않는 이름: {name}")
    return name


def open_app(name):
    _launch(["cmd", "/c", "start", "", _app(name)])
    return f"{name} 실행함"


def close_app(name):
    exe = _app(name)
    _launch(["taskkill", "/IM", exe if exe.endswith(".exe") else exe + ".exe", "/F"])
    return f"{name} 종료함"


def web_search(query):
    webbrowser.open("https://www.google.com/search?q=" + quote_plus(query))
    return f"'{query}' 검색함"


def open_url(url):
    if not url.startswith(("http://", "https://")):
        raise ValueError("http(s) 주소만 열 수 있습니다")
    webbrowser.open(url)
    return "열었음"


def _schema(name, desc, param, pdesc):
    return {
        "name": name,
        "description": desc,
        "input_schema": {
            "type": "object",
            "properties": {param: {"type": "string", "description": pdesc}},
            "required": [param],
        },
    }


# name -> (함수, 인자 이름, 스키마, dangerous)
TOOLS = {
    "open_app": (open_app, "name", _schema("open_app", "프로그램을 실행한다", "name", "프로그램 이름(예: 메모장, 크롬)"), False),
    "close_app": (close_app, "name", _schema("close_app", "실행 중인 프로그램을 강제 종료한다", "name", "프로그램 이름"), True),
    "web_search": (web_search, "query", _schema("web_search", "브라우저에서 구글 검색을 연다", "query", "검색어"), False),
    "open_url": (open_url, "url", _schema("open_url", "브라우저에서 웹 주소를 연다", "url", "http(s) 주소"), False),
}
SCHEMAS = [t[2] for t in TOOLS.values()]


def run(name, args, confirm):
    """도구를 실행해 결과 문자열을 돌려준다. 예외는 모델이 읽을 수 있게 문자열로 바꾼다."""
    if name not in TOOLS:
        return f"알 수 없는 도구: {name}"
    fn, param, _, dangerous = TOOLS[name]
    try:
        value = args[param]
        if dangerous and not confirm(f"{value}에 대해 {name}을 실행할까요?"):
            return "사용자가 취소함"
        return fn(value)
    except Exception as e:
        return f"실패: {e}"
