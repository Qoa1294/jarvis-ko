"""도구들이 함께 쓰는 보조 코드 (프로그램 실행, 이름 검증)."""
import re
import subprocess
import sys

# 자주 쓰는 한국어 이름 -> 실행 파일 (없으면 말한 이름 그대로 시도)
ALIASES = {
    "메모장": "notepad", "계산기": "calc", "그림판": "mspaint", "탐색기": "explorer",
    "크롬": "chrome", "엣지": "msedge", "작업 관리자": "taskmgr", "터미널": "wt",
}
_SAFE_NAME = re.compile(r"^[\w .\-]+$")  # 셸 특수문자 차단


def launch(cmd):
    if sys.platform != "win32":
        raise RuntimeError("Windows에서만 동작합니다")
    subprocess.Popen(cmd)


def app_name(name):
    name = ALIASES.get(name.strip(), name.strip())
    if not _SAFE_NAME.match(name):
        raise ValueError(f"허용되지 않는 이름: {name}")
    return name
