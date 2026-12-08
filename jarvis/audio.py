import time

import keyboard
import numpy as np
import sounddevice as sd

from . import meter
from .config import HOTKEY, SAMPLE_RATE


def record_while_pressed(on_press=None, cancel=None):
    """단축키를 누르고 있는 동안 녹음해 float32 모노 배열을 돌려준다.

    cancel()이 True가 되면 누르기를 기다리다 None을 돌려준다(버튼으로 먼저 답했을 때).
    """
    while not keyboard.is_pressed(HOTKEY):
        if cancel and cancel():
            return None
        time.sleep(0.02)
    if on_press:
        on_press()
    frames = []

    def callback(data, *_):
        frames.append(data.copy())
        meter.level = float(np.sqrt(np.mean(data**2)))

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=callback):
        while keyboard.is_pressed(HOTKEY):
            time.sleep(0.02)
    meter.level = 0.0
    return np.concatenate(frames)[:, 0] if frames else np.zeros(0, dtype="float32")
