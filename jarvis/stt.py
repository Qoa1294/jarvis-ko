import threading

from faster_whisper import WhisperModel

from .config import SAMPLE_RATE, WHISPER_DEVICE, WHISPER_MODEL

_model = None
_lock = threading.Lock()  # 호출어 듣기와 본 인식이 동시에 모델을 쓰지 않게


def load():
    """시작할 때 미리 불러와 첫 인식이 느려지지 않게 한다."""
    global _model
    if _model is None:
        _model = WhisperModel(WHISPER_MODEL, device=WHISPER_DEVICE, compute_type="int8")


def transcribe(audio, beam=1):
    if len(audio) < SAMPLE_RATE * 0.3:  # 너무 짧은 녹음은 무시
        return ""
    load()
    with _lock:
        segments, _ = _model.transcribe(audio, language="ko", vad_filter=True, beam_size=beam)
        return " ".join(s.text.strip() for s in segments).strip()
