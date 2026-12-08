import time

from .audio import record_while_pressed
from .config import HOTKEY, PROVIDER
from .stt import load, transcribe
from .tts import say

YES = ("응", "네", "예", "그래", "좋아", "해줘", "해 줘", "맞아", "어")


def confirm(question):
    say(question)
    heard = transcribe(record_while_pressed())
    print(f"(확인 답변: {heard})")
    return any(w in heard for w in YES)


def main():
    if PROVIDER == "gemini":
        from .brain_gemini import GeminiBrain as Brain
    else:
        from .brain import Brain
    print(f"두뇌: {PROVIDER}")
    brain = Brain(confirm)
    load()
    say(f"준비됐어요. {HOTKEY.upper()} 키를 누른 채로 말씀하세요.")
    while True:
        audio = record_while_pressed()
        t0 = time.perf_counter()
        text = transcribe(audio)
        if not text:
            continue
        t1 = time.perf_counter()
        print(f"나: {text}  (인식 {t1 - t0:.1f}초)")
        try:
            answer = brain.ask(text)
            print(f"(생각 {time.perf_counter() - t1:.1f}초)")
            say(answer)
        except Exception as e:  # API 오류로 프로그램이 죽지 않게
            print(f"오류: {e}")
            say("죄송해요, 오류가 났어요.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
