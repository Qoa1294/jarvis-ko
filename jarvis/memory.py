"""세컨드 브레인: 노트 폴더가 비서의 기억이다. 매 대화 시작 때 AGENTS.md를 읽어 지침으로 쓴다."""
from . import config


def note_path(name):
    """노트 폴더 안의 .md 파일 경로. 폴더 밖으로 나가는 이름은 거부한다."""
    root = config.NOTES_DIR.resolve()
    path = (root / (name if name.endswith(".md") else name + ".md")).resolve()
    if root not in path.parents:
        raise ValueError("노트 폴더 밖은 접근할 수 없습니다")
    return path


def load_context():
    agents = config.NOTES_DIR / "AGENTS.md"
    if not agents.is_file():
        return ""
    return "\n\n사용자의 노트 지침(AGENTS.md):\n" + agents.read_text(encoding="utf-8")
