from . import _common

DESCRIPTION = "예약된 컴퓨터 끄기/다시 시작을 취소한다"
PROPERTIES = {}
REQUIRED = []
DANGEROUS = False


def run():
    _common.launch(["shutdown", "/a"])
    return "취소함"
