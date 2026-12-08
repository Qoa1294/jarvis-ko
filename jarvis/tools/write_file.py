from ._files import safe

DESCRIPTION = "새 텍스트 파일을 만든다 (홈 폴더 안)"
PROPERTIES = {
    "path": {"type": "string", "description": "만들 파일 경로 (예: Documents/할일.txt)"},
    "content": {"type": "string", "description": "파일에 쓸 내용"},
}
REQUIRED = ["path", "content"]
DANGEROUS = True


def run(path, content):
    p = safe(path)
    # shortcut: 이미 있는 파일은 덮어쓰지 않는다(데이터 보호). 수정이 필요해지면 그때 추가
    if p.exists():
        raise FileExistsError("이미 있는 파일이라 덮어쓰지 않았습니다")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"만들었음: {p}"
