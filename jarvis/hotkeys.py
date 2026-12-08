"""전역 단축키.

- Ctrl+Alt (둘만 눌렀다 떼기): 자비스 보이기/숨기기
- Ctrl+E 또는 Alt+E: 채팅창 열기
- 2 (누르고 있기): 음성 입력. 자비스가 나와 있고 채팅 입력 중이 아닐 때만 가로챈다
"""
import threading

from .config import HOTKEY

talk = threading.Event()  # 음성 키를 누르고 있는 동안 켜진다


class ChordToggle:
    """Ctrl+Alt만 눌렀다 뗐을 때 한 번 True. 다른 키가 섞인 단축키(Ctrl+Alt+Del 등)는 무시."""

    FULL = {"ctrl", "alt"}

    def __init__(self):
        self.down = set()
        self.full = False
        self.dirty = False

    def feed(self, name, is_down):
        name = (name or "").lower()
        mod = "ctrl" if "ctrl" in name else "alt" if "alt" in name else None
        if mod is None:
            if is_down and self.down:
                self.dirty = True
            return False
        if is_down:
            self.down.add(mod)
            self.full |= self.down == self.FULL
            return False
        fire = self.full and not self.dirty and self.down == self.FULL  # 둘 중 먼저 뗄 때 한 번
        self.down.discard(mod)
        if not self.down:
            self.full = self.dirty = False
        return fire


def start(overlay):
    import keyboard

    chord = ChordToggle()

    def on_any(e):
        if chord.feed(e.name, e.event_type == "down"):
            overlay.toggle()

    def on_e(e):
        if e.event_type == "down" and (keyboard.is_pressed("ctrl") or keyboard.is_pressed("alt")):
            overlay.open_chat()
            return False  # e가 원래 앱에 입력되지 않게
        return True

    def on_talk(e):
        if e.event_type == "up":
            ours = talk.is_set()
            talk.clear()  # 숨긴 상태에서 떼더라도 녹음이 멈추게 항상 끈다
            return not ours
        if overlay.is_shown and not overlay.chat.active:
            talk.set()
            return False
        return True

    keyboard.hook(on_any)
    keyboard.hook_key("e", on_e, suppress=True)
    keyboard.hook_key(HOTKEY, on_talk, suppress=True)
