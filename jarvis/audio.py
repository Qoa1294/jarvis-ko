import time

import keyboard
import numpy as np
import sounddevice as sd

from .config import HOTKEY, SAMPLE_RATE


def record_while_pressed():
    """단축키를 누르고 있는 동안 녹음해 float32 모노 배열을 돌려준다."""
    keyboard.wait(HOTKEY)
    frames = []
    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32",
        callback=lambda data, *_: frames.append(data.copy()),
    ):
        while keyboard.is_pressed(HOTKEY):
            time.sleep(0.02)
    return np.concatenate(frames)[:, 0] if frames else np.zeros(0, dtype="float32")
