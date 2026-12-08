from . import _common

AUTH = "권한 허락"  # 사용자가 이 말을 하면 assistant가 허락 확인 없이 실행하게 한다

DESCRIPTION = "컴퓨터를 끄거나 다시 시작한다 (30초 뒤 실행, 그 전에 cancel_shutdown으로 취소 가능). 사용자가 '권한 허락'이라고 했다면 허락 없이 모든 창을 강제로 닫고 바로 끈다"
PROPERTIES = {"restart": {"type": "boolean", "description": "true면 다시 시작, 아니면 전원 끄기"}}
REQUIRED = []
DANGEROUS = True


def run(restart=False):
    from . import preapproved
    if "shutdown_pc" in preapproved:  # 모든 프로그램을 저장 없이 강제로 닫고 곧바로 끈다
        _common.launch(["shutdown", "/r" if restart else "/s", "/f", "/t", "3"])
        return "강제로 모든 창을 닫고 3초 뒤 " + ("다시 시작" if restart else "꺼짐")
    _common.launch(["shutdown", "/r" if restart else "/s", "/t", "30"])
    return "30초 뒤 " + ("다시 시작" if restart else "꺼짐") + ". 취소하려면 알려 달라고 안내할 것"
