import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("JARVIS_MODEL", "claude-sonnet-5-5")
GEMINI_MODEL = os.getenv("JARVIS_GEMINI_MODEL", "gemini-3.5-flash-lite")
# 구글 키만 있으면 gemini, 아니면 claude. JARVIS_PROVIDER로 직접 지정 가능
PROVIDER = os.getenv(
    "JARVIS_PROVIDER",
    "gemini" if (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")) and not os.getenv("ANTHROPIC_API_KEY") else "claude",
)
THINKING = os.getenv("JARVIS_THINKING", "minimal")  # 생각 깊이: minimal|low|medium|high (낮을수록 빠름)
WHISPER_MODEL = os.getenv("JARVIS_WHISPER", "small")
WHISPER_DEVICE = os.getenv("JARVIS_DEVICE", "cpu")  # GTX 960은 cpu가 안전, 시도하려면 cuda
VOICE = os.getenv("JARVIS_VOICE", "ko-KR-InJoonNeural")
NOTES_DIR = Path(os.getenv("JARVIS_NOTES", Path.home() / "Jarvis" / "notes"))
VOICE_RATE = os.getenv("JARVIS_RATE", "+15%")  # 말하는 속도
SAMPLE_RATE = 16000
WAKE = os.getenv("JARVIS_WAKE", "1") != "0"  # "헤이 자비스" 호출. 끄려면 .env에 JARVIS_WAKE=0
