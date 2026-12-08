from . import _skills

DESCRIPTION = "저장된 스킬(방법 메모)의 내용을 읽는다"
PROPERTIES = {"name": {"type": "string", "description": "스킬 이름 (목록에 있는 것)"}}
REQUIRED = ["name"]
DANGEROUS = False


def run(name):
    path = _skills.DIR / _skills.slug(name) / "SKILL.md"
    parsed = _skills.parse(path.read_text(encoding="utf-8"))
    return parsed[2][:12000] if parsed else path.read_text(encoding="utf-8")[:12000]
