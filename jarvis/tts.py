import asyncio
import os
import tempfile

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import edge_tts
import pygame

from .config import VOICE


def say(text):
    print(f"자비스: {text}")
    if not text:
        return
    fd, path = tempfile.mkstemp(suffix=".mp3")
    os.close(fd)
    try:
        asyncio.run(edge_tts.Communicate(text, VOICE).save(path))
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.wait(50)
        pygame.mixer.music.unload()
    except Exception as e:  # 음성 출력이 실패해도 텍스트는 이미 출력됨
        print(f"(TTS 실패: {e})")
    finally:
        os.remove(path)
