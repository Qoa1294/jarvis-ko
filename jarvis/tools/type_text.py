DESCRIPTION = "현재 포커스된 곳에 글자를 입력한다(한글 포함)"
PROPERTIES = {"text": {"type": "string", "description": "입력할 내용"}}
REQUIRED = ["text"]
DANGEROUS = True


def run(text):
    import pyautogui
    import pyperclip

    # 한글은 키 입력으로 못 치므로 클립보드에 넣고 붙여넣는다
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    return "입력함"
