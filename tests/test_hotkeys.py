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
