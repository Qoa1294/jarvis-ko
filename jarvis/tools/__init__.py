"""도구 레지스트리. 이 폴더의 `_`로 시작하지 않는 파일 하나가 도구 하나다.

도구 파일 규칙: DESCRIPTION, PROPERTIES, REQUIRED, DANGEROUS, run(**args) 를 정의한다.
새 기능은 파일 하나만 추가하면 자동으로 등록된다.
"""
import importlib
import pkgutil

TOOLS = {
    m.name: importlib.import_module(f"{__name__}.{m.name}")
    for m in pkgutil.iter_modules(__path__)
    if not m.name.startswith("_")
}
SCHEMAS = [
    {
        "name": name,
        "description": mod.DESCRIPTION,
        "input_schema": {"type": "object", "properties": mod.PROPERTIES, "required": mod.REQUIRED},
    }
    for name, mod in TOOLS.items()
]


preapproved = set()  # 사용자가 말로 미리 허락한 위험 도구(이번 요청 동안만). assistant가 채우고 비운다
on_run = None  # 도구를 실행하기 직전에 부르는 콜백(UI 상태 표시용)


def run(name, args, confirm):
    """도구를 실행해 결과(문자열 또는 content 블록 목록)를 돌려준다. 예외는 문자열로 바꾼다."""
    mod = TOOLS.get(name)
    if mod is None:
        return f"알 수 없는 도구: {name}"
    try:
        if mod.DANGEROUS and name not in preapproved and not confirm(f"{mod.DESCRIPTION}. {', '.join(str(v)[:60] for v in args.values())}. 진행할까요?"):
            return "사용자가 취소함"
        if on_run:
            on_run(name)
        return mod.run(**args)
    except Exception as e:
        return f"실패: {e}"
