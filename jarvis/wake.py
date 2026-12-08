"""호출어("자비스"): 켜져 있고 한가할 때 마이크를 듣다가 부르면 음성 입력을 시작한다.

"헤이 자비스 유튜브 열어"처럼 이어서 말하면 그 말을 바로 명령으로 쓰고, 이름만 부르면 다음 말을 받는다.
"""
import queue
import re
import time

import numpy as np
import sounddevice as sd

from . import meter
from .config import SAMPLE_RATE, WAKE
from .hotkeys import talk
from .stt import transcribe

BLOCK = SAMPLE_RATE // 33  # 약 30ms
SILENCE = 1.0  # 이만큼 조용하면 한 마디가 끝난 것(초)
MIN, MAX = 0.4, 8.0  # 너무 짧거나 긴 소리는 버린다(초)
ARMED_WAIT = 6.0  # 이름만 부른 뒤 말을 기다리는 시간(초)
COOLDOWN = 0.7  # 자비스가 말을 끝낸 뒤 울림이 가라앉길 기다리는 시간(초)
# 이름이 조금 다르게 들려도 받는다(자비스/저비스/자비서 …). 앞의 "헤이/해이/hey"는 있어도 없어도 됨
NAME = re.compile(r"[자재저]\s*비\s*[스수서쓰씨]")


def find_command(text):
    """부름이 없으면 None, 있으면 이름 뒤에 이어 한 말(없으면 "")."""
    m = NAME.search(text)
    return text[m.end():].strip(" ,.!?~") if m else None


class Segmenter:
    """30ms 블록을 먹다가 한 마디(말소리 + 뒤의 조용함)가 끝나면 그 소리를 돌려준다."""

    def __init__(self):
        self.floor = 0.005  # 주변 소음 크기. 조용할 때만 갱신한다
        self.pre = []
        self.buf = None
        self.quiet = 0

    def speaking(self):
        return self.buf is not None

    def feed(self, block):
        rms = float(np.sqrt(np.mean(block**2)))
        loud = rms > max(0.01, self.floor * 2.5)
        if self.buf is None:
            if not loud:
                self.floor += (rms - self.floor) * 0.05
                self.pre = (self.pre + [block])[-18:]  # 말머리가 잘리지 않게 0.5초 앞부터 담는다
                return None
            self.buf, self.quiet = list(self.pre), 0
        self.buf.append(block)
        self.quiet = 0 if loud else self.quiet + 1
        n = len(self.buf) * BLOCK / SAMPLE_RATE
        if self.quiet * BLOCK / SAMPLE_RATE >= SILENCE or n >= MAX:
            audio, self.buf, self.pre = np.concatenate(self.buf), None, []
            return audio if MIN <= n <= MAX else None
        return None


def watch(ui, inbox):
    segs, armed_until = Segmenter(), 0.0
    cool = 0.0
    blocks = queue.Queue()

    def callback(data, *_):
        meter.level = float(np.sqrt(np.mean(data**2)))
        blocks.put(data[:, 0].copy())

    def active():
        return ui.is_shown and not talk.is_set() and (ui.orb.state == "idle" or armed_until > time.monotonic())

    while True:
        if not active():
            cool = time.monotonic() + COOLDOWN
            time.sleep(0.2)
            continue
        if time.monotonic() < cool:
            time.sleep(0.05)
            continue
        segs, armed_until = Segmenter(), 0.0
        blocks.queue.clear()
        try:
            with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", blocksize=BLOCK, callback=callback):
                while active():
                    try:
                        audio = segs.feed(blocks.get(timeout=0.2))
                    except queue.Empty:
                        audio = None
                    now = time.monotonic()
                    if armed_until and now > armed_until and not segs.speaking():
                        armed_until = 0.0
                        ui.state("idle")
                    if audio is None:
                        continue
                    if armed_until:  # 이름만 부른 뒤 이어진 말
                        armed_until = 0.0
                        inbox.put(("voice", audio))
                        break
                    cmd = find_command(transcribe(audio, beam=5))  # 떨어져서 말해 소리가 작으니 더 꼼꼼히 듣는다
                    if cmd is None:
                        continue
                    if len(cmd) >= 2:
                        inbox.put(("voice", cmd))
                        break
                    armed_until = time.monotonic() + ARMED_WAIT
                    ui.state("listening")
        except Exception as e:  # 마이크 문제로 자비스가 죽지 않게
            print(f"호출어 듣기 오류: {e}")
            time.sleep(3)
