from .. import memory

DESCRIPTION = "사용자의 노트(.md)를 읽는다"
PROPERTIES = {"name": {"type": "string", "description": "노트 이름 (예: projects/index)"}}
REQUIRED = ["name"]
DANGEROUS = False


def run(name):
    return memory.note_path(name).read_text(encoding="utf-8")
