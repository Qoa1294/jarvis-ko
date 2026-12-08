from faster_whisper import WhisperModel

from .config import SAMPLE_RATE, WHISPER_DEVICE, WHISPER_MODEL

_model = None


def transcribe(audio):
    global _model
    if len(audio) < SAMPLE_RATE * 0.3:  # 너무 짧은 녹음은 무시
        return ""
    if _model is None:
        _model = WhisperModel(WHISPER_MODEL, device=WHISPER_DEVICE, compute_type="int8")
    segments, _ = _model.transcribe(audio, language="ko", vad_filter=True, beam_size=5)
    return " ".join(s.text.strip() for s in segments).strip()
