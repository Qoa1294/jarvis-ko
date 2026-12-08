from . import _common

DESCRIPTION = "실행 중인 프로그램을 강제 종료한다"
PROPERTIES = {"name": {"type": "string", "description": "프로그램 이름"}}
REQUIRED = ["name"]
DANGEROUS = True


def run(name):
    exe = _common.app_name(name)
    _common.launch(["taskkill", "/IM", exe if exe.endswith(".exe") else exe + ".exe", "/F"])
    return f"{name} 종료함"
