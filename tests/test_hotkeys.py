from jarvis.hotkeys import ChordToggle


def press(chord, *events):
    return [chord.feed(name, down) for name, down in events]


def test_ctrl_alt_alone_toggles_once():
    c = ChordToggle()
    out = press(c, ("ctrl", True), ("alt", True), ("alt", True), ("alt", False), ("ctrl", False))
    assert out.count(True) == 1


def test_right_keys_and_either_release_order():
    c = ChordToggle()
    assert press(c, ("right alt", True), ("right ctrl", True), ("right ctrl", False), ("right alt", False)).count(True) == 1


def test_other_key_in_chord_is_ignored():
    c = ChordToggle()
    out = press(c, ("ctrl", True), ("alt", True), ("delete", True), ("delete", False),
                ("ctrl", True), ("alt", False), ("ctrl", False))  # 자동반복 ctrl down 포함
    assert True not in out


def test_resets_after_full_release():
    c = ChordToggle()
    press(c, ("ctrl", True), ("c", True), ("c", False), ("ctrl", False))
    assert press(c, ("ctrl", True), ("alt", True), ("ctrl", False), ("alt", False)).count(True) == 1


def test_mic_chord_held_only_with_ctrl_shift():
    c = ChordToggle(("ctrl", "shift"))
    c.feed("left ctrl", True)
    assert not c.held
    c.feed("shift", True)
    assert c.held
    c.feed("t", True)  # Ctrl+Shift+T 같은 단축키는 녹음이 아니다
    assert not c.held
    c.feed("t", False); c.feed("shift", False); c.feed("left ctrl", False)
    c.feed("shift", True); c.feed("ctrl", True)
    assert c.held  # 다 떼면 다시 시작
    c.feed("shift", False)
    assert not c.held
