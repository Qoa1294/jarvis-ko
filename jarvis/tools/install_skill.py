import re
import urllib.request

from . import _skills

DESCRIPTION = "인터넷의 SKILL.md 주소에서 스킬을 내려받아 설치한다 (GitHub 주소만)"
PROPERTIES = {"url": {"type": "string", "description": "SKILL.md 또는 그 폴더의 GitHub 주소"}}
REQUIRED = ["url"]
DANGEROUS = True  # 남이 쓴 지침을 자비스가 따르게 되므로 반드시 허락을 받는다
MAX = 20000


def raw_url(url):
    """GitHub 화면 주소를 원본(raw) 주소로 바꾼다. GitHub 밖이면 예외."""
    m = re.match(r"^https://github\.com/([^/]+)/([^/]+)/(blob|tree)/([^/]+)/(.+)$", url)
    if m:
        owner, repo, kind, branch, path = m.groups()
        path = path if kind == "blob" else path.rstrip("/") + "/SKILL.md"
        return f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
    if url.startswith("https://raw.githubusercontent.com/"):
        return url
    raise ValueError("GitHub 주소(github.com/…/blob 또는 tree)만 설치할 수 있습니다")


def run(url):
    with urllib.request.urlopen(raw_url(url), timeout=15) as r:
        text = r.read(MAX + 1).decode("utf-8", "replace")
    if len(text) > MAX:
        raise ValueError("스킬 파일이 너무 큽니다")
    parsed = _skills.parse(text)
    if not parsed:
        raise ValueError("SKILL.md 형식이 아닙니다 (맨 위에 name, description 필요)")
    name, description, body = parsed
    return f"설치함: {_skills.write(name, description, body)}"
