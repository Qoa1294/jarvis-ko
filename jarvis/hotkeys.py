"""전역 단축키.

- Ctrl+Alt (둘만 눌렀다 떼기): 자비스 보이기/숨기기
- Ctrl+E 또는 Alt+E: 채팅창 열기
- Ctrl+Shift (둘만 누르고 있기): 음성 입력. 자비스가 나와 있고 채팅 입력 중이 아닐 때만. 키를 가로채지 않는다
"""
import threading

talk = threading.Event()  # 음성 키를 누르고 있는 동안 켜진다


class ChordToggle:
    """modifier 두 개(기본 Ctrl+Alt)만 눌렀다 뗐을 때 한 번 True. 다른 키가 섞인 단축키(Ctrl+Alt+Del 등)는 무시."""

    def __init__(self, full=("ctrl", "alt")):
        self.FULL = set(full)
        self.down = set()
        self.full = False
        self.dirty = False

    def feed(self, name, is_down):
        name = (name or "").lower()
        mod = next((m for m in self.FULL if m in name), None)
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

    @property
    def held(self):
        """두 키를 (다른 키 없이) 누르고 있는 동안 True."""
        return self.down == self.FULL and not self.dirty


def start(overlay):
    import keyboard

    chord = ChordToggle()
    mic = ChordToggle(("ctrl", "shift"))

    def on_any(e):
        down = e.event_type == "down"
        if chord.feed(e.name, down):
            overlay.toggle()
        mic.feed(e.name, down)
        # 숨긴 상태에서도, 채팅 입력 중에도 녹음하지 않는다. 떼면 녹음이 멈춘다
        if mic.held and overlay.is_shown and not overlay.chat.active:
            talk.set()
        else:
            talk.clear()

    def on_e(e):
        if e.event_type == "down" and (keyboard.is_pressed("ctrl") or keyboard.is_pressed("alt")):
            print("Ctrl+E 감지")
            overlay.open_chat()
            return False  # e가 원래 앱에 입력되지 않게
        return True

    keyboard.hook(on_any)
    keyboard.hook_key("e", on_e, suppress=True)
