"""키 진단: python -m jarvis.keytest  — 아무 창에서나 키를 눌러 보면, 자비스가 그 키를 받는지와 그 창이 관리자 권한인지 보여 준다. Esc 두 번이면 끝."""
import ctypes
import threading
import time
from ctypes import wintypes

import keyboard

user32, kernel32, advapi32 = ctypes.windll.user32, ctypes.windll.kernel32, ctypes.windll.advapi32
kernel32.OpenProcess.restype = wintypes.HANDLE
advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]


def describe_foreground():
    hwnd = user32.GetForegroundWindow()
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    proc = kernel32.OpenProcess(0x1000, False, pid.value)
    if not proc:
        return f"'{buf.value}' pid={pid.value} 권한: 열 수 없음(관리자/보호된 프로그램일 가능성 큼)"
    token = wintypes.HANDLE()
    elevated = "알 수 없음"
    if advapi32.OpenProcessToken(proc, 8, ctypes.byref(token)):
        flag, size = wintypes.DWORD(), wintypes.DWORD()
        if advapi32.GetTokenInformation(token, 20, ctypes.byref(flag), 4, ctypes.byref(size)):
            elevated = "관리자(높음)" if flag.value else "일반"
    return f"'{buf.value}' pid={pid.value} 권한: {elevated}"


last_esc = [0.0]


def on_key(e):
    if e.event_type == "down":
        print(f"{e.name:>8} 받음 ← {describe_foreground()}")
        if e.name == "esc":
            if time.monotonic() - last_esc[0] < 1:
                raise SystemExit
            last_esc[0] = time.monotonic()


def poll():
    """훅과 다른 방법(키 상태를 직접 물어보기)으로도 Ctrl+E가 보이는지 확인한다."""
    was = False
    while True:
        now = bool(user32.GetAsyncKeyState(0x11) & 0x8000 and user32.GetAsyncKeyState(0x45) & 0x8000)
        if now and not was:
            print(f"  [직접 확인] Ctrl+E 눌림 ← {describe_foreground()}")
        was = now
        time.sleep(0.01)


threading.Thread(target=poll, daemon=True).start()
keyboard.hook(on_key)
print("키를 눌러 보세요. 클로드 창으로 가서도 눌러 보세요. (Esc 두 번이면 끝)")
keyboard.wait()
