"""파일 도구들이 함께 쓰는 안전 검사: 홈 폴더 안만, 비밀이 든 곳은 제외."""
import re
from pathlib import Path

HOME = Path.home()
_SECRET_DIRS = {".ssh", ".aws", ".gnupg", ".azure", ".kube", "appdata", ".git"}  # 키, 비밀번호, 브라우저 저장 정보
_SECRET_FILE = re.compile(r"(^\.env|^id_(rsa|ed25519)|\.pem$|\.key$|\.pfx$|password|credential)", re.I)


def is_secret(path):
    p = Path(path)
    return any(part.lower() in _SECRET_DIRS for part in p.parts) or bool(_SECRET_FILE.search(p.name))


def safe(path):
    """말한 경로를 홈 폴더 기준 절대경로로 바꾼다. 홈 밖이거나 비밀 파일이면 예외."""
    p = (HOME / Path(path).expanduser()).resolve()  # 절대경로면 그대로 쓰인다
    if HOME.resolve() not in p.parents and p != HOME.resolve():
        raise ValueError("홈 폴더 밖은 다루지 않습니다")
    if is_secret(p.relative_to(HOME.resolve())):
        raise ValueError("비밀이 들어 있을 수 있는 파일이라 막았습니다")
    return p
