"""터미널 전용 실행: python -m jarvis.main (UI 없이 문제를 찾을 때 쓴다)"""
from . import assistant


class ConsoleUI:
    def state(self, s):
        pass

    def text(self, s):
        pass

    def ask(self, question, callback):
        pass

    def close_ask(self):
        pass


if __name__ == "__main__":
    try:
        assistant.run(ConsoleUI())
    except KeyboardInterrupt:
        pass
