"""도구들이 함께 쓰는 보조 코드 (프로그램 실행, 이름 검증)."""
import re
import subprocess
import sys
import threading
import time
import webbrowser

# 자주 쓰는 한국어 이름 -> 실행 파일 (없으면 말한 이름 그대로 시도)
ALIASES = {
    "메모장": "notepad", "계산기": "calc", "그림판": "mspaint", "탐색기": "explorer",
    "크롬": "chrome", "엣지": "msedge", "작업 관리자": "taskmgr", "터미널": "wt",
}
_SAFE_NAME = re.compile(r"^[\w .\-]+$")  # 셸 특수문자 차단


def launch(cmd):
    if sys.platform != "win32":
        raise RuntimeError("Windows에서만 동작합니다")
    before = _windows()
    subprocess.Popen(cmd)
    _focus_new(before)


def open_web(url):
    before = _windows() if sys.platform == "win32" else {}
    webbrowser.open(url)
    _focus_new(before)


def _windows():
    """보이는 창 {핸들: 제목}."""
    import ctypes
    user32 = ctypes.windll.user32
    found = {}

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def each(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        if n and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            found[hwnd] = buf.value
        return True

    user32.EnumWindows(each, 0)
    return found


def _focus_new(before):
    """새로 뜨거나 제목이 바뀐 창(브라우저는 새 탭)을 최대 8초 기다렸다가 맨 앞으로 가져온다."""
    if sys.platform != "win32":
        return

    def work():
        import ctypes
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        for _ in range(32):
            time.sleep(0.25)
            now = _windows()
            new = [h for h, t in now.items() if before.get(h) != t]
            if new:
                hwnd = new[0]
                fg = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
                me = kernel32.GetCurrentThreadId()
                user32.AttachThreadInput(fg, me, True)  # 다른 앱이 쥔 포커스를 뺏을 수 있게 입력 큐에 잠깐 붙는다
                user32.ShowWindow(hwnd, 9)  # 최소화돼 있으면 복원
                user32.BringWindowToTop(hwnd)
                user32.SetForegroundWindow(hwnd)
                user32.AttachThreadInput(fg, me, False)
                return

    threading.Thread(target=work, daemon=True).start()


def app_name(name):
    name = ALIASES.get(name.strip(), name.strip())
    if not _SAFE_NAME.match(name):
        raise ValueError(f"허용되지 않는 이름: {name}")
    return name
