import os

from dotenv import load_dotenv

load_dotenv()

HOTKEY = os.getenv("JARVIS_HOTKEY", "f9")  # 누르고 있는 동안 녹음
MODEL = os.getenv("JARVIS_MODEL", "claude-sonnet-5-5")
WHISPER_MODEL = os.getenv("JARVIS_WHISPER", "small")
WHISPER_DEVICE = os.getenv("JARVIS_DEVICE", "cpu")  # GTX 960은 cpu가 안전, 시도하려면 cuda
VOICE = os.getenv("JARVIS_VOICE", "ko-KR-SunHiNeural")
SAMPLE_RATE = 16000
