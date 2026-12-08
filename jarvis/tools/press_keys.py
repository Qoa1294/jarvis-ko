DESCRIPTION = "키 또는 단축키를 누른다(예: enter, ctrl+s, alt+tab)"
PROPERTIES = {"keys": {"type": "string", "description": "'+'로 이은 키 이름"}}
REQUIRED = ["keys"]
DANGEROUS = True


def run(keys):
    import pyautogui

    pyautogui.hotkey(*[k.strip().lower() for k in keys.split("+")])
    return f"{keys} 누름"
