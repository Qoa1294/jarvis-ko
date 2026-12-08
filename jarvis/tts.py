import asyncio
import os
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import edge_tts
import pygame

from .config import VOICE, VOICE_RATE


def _synth(text):
    fd, path = tempfile.mkstemp(suffix=".mp3")
    os.close(fd)
    asyncio.run(edge_tts.Communicate(text, VOICE, rate=VOICE_RATE).save(path))
    return path


def _play(path):
    if not pygame.mixer.get_init():
        pygame.mixer.init()
    pygame.mixer.music.load(path)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        pygame.time.wait(30)
    pygame.mixer.music.unload()


def say(text):
    """문장별로 동시에 음성 합성하고, 첫 문장이 끝나는 대로 먼저 재생한다."""
    print(f"자비스: {text}")
    sentences = [s for s in re.split(r"(?<=[.!?。])\s+", text) if s.strip()]
    with ThreadPoolExecutor(4) as pool:
        for future in [pool.submit(_synth, s) for s in sentences]:
            try:
                path = future.result()
                try:
                    _play(path)
                finally:
                    os.remove(path)
            except Exception as e:  # 음성 출력이 실패해도 텍스트는 이미 출력됨
                print(f"(TTS 실패: {e})")
