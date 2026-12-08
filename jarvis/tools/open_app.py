from . import _common

DESCRIPTION = "프로그램을 실행한다"
PROPERTIES = {"name": {"type": "string", "description": "프로그램 이름(예: 메모장, 크롬)"}}
REQUIRED = ["name"]
DANGEROUS = False


def run(name):
    _common.launch(["cmd", "/c", "start", "", _common.app_name(name)])
    return f"{name} 실행함"
