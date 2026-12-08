from . import _skills

DESCRIPTION = "새로 알게 된 방법을 스킬로 저장한다 (다음에도 쓰도록)"
PROPERTIES = {
    "name": {"type": "string", "description": "스킬 이름 (짧게, 예: 주간-보고)"},
    "description": {"type": "string", "description": "언제 쓰는 스킬인지 한 줄"},
    "steps": {"type": "string", "description": "따라 할 순서"},
}
REQUIRED = ["name", "description", "steps"]
DANGEROUS = True  # 저장된 내용은 앞으로 자비스가 따르는 지침이 된다


def run(name, description, steps):
    return f"저장함: {_skills.write(name, description, steps)}"
