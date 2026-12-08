from . import _common

DESCRIPTION = "컴퓨터를 끄거나 다시 시작한다 (30초 뒤 실행, 그 전에 cancel_shutdown으로 취소 가능)"
PROPERTIES = {"restart": {"type": "boolean", "description": "true면 다시 시작, 아니면 전원 끄기"}}
REQUIRED = []
DANGEROUS = True


def run(restart=False):
    _common.launch(["shutdown", "/r" if restart else "/s", "/t", "30"])
    return "30초 뒤 " + ("다시 시작" if restart else "꺼짐") + ". 취소하려면 알려 달라고 안내할 것"
