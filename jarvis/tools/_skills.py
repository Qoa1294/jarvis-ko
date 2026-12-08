"""스킬: 방법을 적어 둔 메모. ~/Jarvis/skills/<이름>/SKILL.md (맨 위에 name, description)."""
import re

from ..config import NOTES_DIR

DIR = NOTES_DIR.parent / "skills"
_SLUG = re.compile(r"^[\w-]{1,40}$")


def slug(name):
    name = name.strip().lower().replace(" ", "-")
    if not _SLUG.match(name):
        raise ValueError("스킬 이름은 글자, 숫자, -, _ 만 쓸 수 있습니다 (40자까지)")
    return name


def parse(text):
    """SKILL.md 맨 위 --- name / description --- 를 읽는다. 없으면 None."""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text.strip(), re.S)
    if not m:
        return None
    meta = dict(re.findall(r"^(name|description):\s*(.+?)\s*$", m.group(1), re.M))
    return (meta["name"], meta["description"], m.group(2)) if len(meta) == 2 else None


def index():
    """프롬프트에 넣을 한 줄 목록. 내용은 use_skill로 필요할 때 읽는다."""
    lines = []
    for f in sorted(DIR.glob("*/SKILL.md"))[:30]:
        parsed = parse(f.read_text(encoding="utf-8", errors="replace"))
        if parsed:
            lines.append(f"- {f.parent.name}: {parsed[1]}")
    return "\n\n저장된 스킬(해당하면 use_skill로 내용을 읽고 따르세요):\n" + "\n".join(lines) if lines else ""


def write(name, description, body):
    path = DIR / slug(name) / "SKILL.md"
    if path.exists():
        raise FileExistsError("이미 있는 스킬이라 덮어쓰지 않았습니다")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nname: {slug(name)}\ndescription: {description.strip()}\n---\n{body.strip()}\n", encoding="utf-8")
    return path
