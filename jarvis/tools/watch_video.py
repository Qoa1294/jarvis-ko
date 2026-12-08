import subprocess
import sys
from pathlib import Path

from . import _files

DESCRIPTION = "영상(유튜브 주소 또는 내 컴퓨터의 영상 파일)을 보고 질문에 답한다. 요약, 장면 설명, 말한 내용 등. 오래 걸릴 수 있음"
PROPERTIES = {
    "source": {"type": "string", "description": "유튜브 등 영상 주소, 또는 홈 폴더 안의 영상 파일 경로"},
    "question": {"type": "string", "description": "영상에 대해 알고 싶은 것 (없으면 전체 요약)"},
}
REQUIRED = ["source"]
DANGEROUS = False
SCRIPT = Path(__file__).resolve().parents[1] / "vendor" / "watch" / "watch.py"  # bradautomates/claude-video (MIT)
TIMEOUT = 300


def run(source, question=""):
    if not source.lower().startswith(("http://", "https://")):
        source = str(_files.safe(source))  # 파일은 홈 폴더 안만 (구글에 올라가므로)
    # GEMINI_API_KEY는 .env에서 이미 환경변수로 들어와 있다
    cmd = [sys.executable, str(SCRIPT), source, "--engine", "gemini"] + (["--question", question] if question else [])
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)
    out = (r.stdout or "").strip()
    if r.returncode != 0 or not out:
        raise RuntimeError((r.stderr or out or "영상을 보지 못함").strip()[-600:])
    return out[:12000]
