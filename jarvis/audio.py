import time

import numpy as np
import sounddevice as sd

from . import meter
from .config import SAMPLE_RATE


def record_while_pressed(pressed, on_press=None):
    """pressed(threading.Event)가 켜져 있는 동안 녹음해 float32 모노 배열을 돌려준다."""
    pressed.wait()
    if on_press:
        on_press()
    frames = []

    def callback(data, *_):
        frames.append(data.copy())
        meter.level = float(np.sqrt(np.mean(data**2)))

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=callback):
        while pressed.is_set():
            time.sleep(0.02)
    meter.level = 0.0
    return np.concatenate(frames)[:, 0] if frames else np.zeros(0, dtype="float32")
