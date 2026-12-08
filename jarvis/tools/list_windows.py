import sys

DESCRIPTION = "지금 열려 있는 창들의 제목을 보여 준다"
PROPERTIES = {}
REQUIRED = []
DANGEROUS = False


def run():
    if sys.platform != "win32":
        raise RuntimeError("Windows에서만 동작합니다")
    import ctypes
    from ctypes import wintypes

    user32, titles = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        if n and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            titles.append(buf.value)
        return True

    user32.EnumWindows(each, 0)
    return "\n".join(titles) or "열린 창이 없음"
