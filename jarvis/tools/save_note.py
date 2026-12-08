from .. import memory

DESCRIPTION = "노트(.md)를 저장한다. 같은 이름이 있으면 덮어쓴다"
PROPERTIES = {
    "name": {"type": "string", "description": "노트 이름"},
    "content": {"type": "string", "description": "마크다운 내용"},
}
REQUIRED = ["name", "content"]
DANGEROUS = True


def run(name, content):
    path = memory.note_path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"{path.name} 저장함"
