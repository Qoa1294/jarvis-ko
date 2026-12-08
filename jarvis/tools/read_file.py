from ._files import safe

DESCRIPTION = "텍스트 파일 내용을 읽는다 (홈 폴더 안)"
PROPERTIES = {"path": {"type": "string", "description": "파일 경로 (예: Documents/메모.txt)"}}
REQUIRED = ["path"]
DANGEROUS = False
MAX = 20000


def run(path):
    p = safe(path)
    if p.is_dir():
        return "\n".join(sorted(x.name for x in p.iterdir())[:100])  # 폴더면 안에 든 이름들
    text = p.read_bytes()[: MAX * 4].decode("utf-8", "replace")
    return text[:MAX] + ("\n…(이하 생략)" if len(text) > MAX else "")
