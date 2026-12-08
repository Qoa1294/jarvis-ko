import sys
import time

DESCRIPTION = "열려 있는 창 안의 글자를 읽는다 (창 제목의 일부로 찾는다). 화면 캡처보다 정확하다"
PROPERTIES = {"title": {"type": "string", "description": "창 제목에 들어간 글자 (예: 메모장, Chrome)"}}
REQUIRED = ["title"]
DANGEROUS = False
MAX, SECONDS = 8000, 6


def join_text(parts, limit=MAX):
    """겹치는 줄을 빼고 이어 붙여 limit 글자까지만 돌려준다."""
    seen, out = set(), []
    for p in parts:
        p = (p or "").strip()
        if p and p not in seen:
            seen.add(p)
            out.append(p)
    text = "\n".join(out)
    return text[:limit] + ("\n…(이하 생략)" if len(text) > limit else "")


def run(title):
    if sys.platform != "win32":
        raise RuntimeError("Windows에서만 동작합니다")
    import uiautomation as auto

    with auto.UIAutomationInitializerInThread():
        win = auto.WindowControl(searchDepth=1, SubName=title)
        if not win.Exists(1, 0.2):
            return f"'{title}' 창을 찾지 못함 (list_windows로 제목을 확인)"
        parts, end = [], time.monotonic() + SECONDS
        for c, _ in auto.WalkControl(win, maxDepth=12):
            if time.monotonic() > end:
                break
            if c.ControlTypeName in ("TextControl", "EditControl", "DocumentControl", "ListItemControl", "ButtonControl"):
                if c.ControlTypeName == "EditControl":
                    if c.IsPassword:  # 비밀번호 칸은 읽지 않는다
                        continue
                    try:
                        parts.append(c.GetValuePattern().Value)
                    except Exception:
                        pass
                parts.append(c.Name)
        return join_text(parts)
