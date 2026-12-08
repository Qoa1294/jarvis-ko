from .audio import record_while_pressed
from .config import HOTKEY, PROVIDER
from .stt import transcribe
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
    say(f"준비됐어요. {HOTKEY.upper()} 키를 누른 채로 말씀하세요.")
    while True:
        text = transcribe(record_while_pressed())
        if not text:
            continue
        print(f"나: {text}")
        say(brain.ask(text))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
