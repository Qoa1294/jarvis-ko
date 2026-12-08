import os
import time

from ._files import HOME, is_secret, safe

DESCRIPTION = "컴퓨터에서 파일을 이름으로 찾는다 (홈 폴더 안). 결과는 경로 목록"
PROPERTIES = {
    "query": {"type": "string", "description": "파일 이름에 들어간 글자 (예: 보고서, .pdf)"},
    "folder": {"type": "string", "description": "찾을 폴더 (기본: 홈 폴더. 예: Desktop, Documents)"},
}
REQUIRED = ["query"]
DANGEROUS = False
LIMIT, SECONDS = 20, 8


def run(query, folder="."):
    root, q, found, end = safe(folder), query.lower(), [], time.monotonic() + SECONDS
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not is_secret(d) and not d.startswith("$")]
        for name in files + dirs:
            if q in name.lower() and not is_secret(name):
                found.append(os.path.join(dirpath, name))
        if len(found) >= LIMIT or time.monotonic() > end:
            break
    return "\n".join(found[:LIMIT]) or "찾지 못함"
