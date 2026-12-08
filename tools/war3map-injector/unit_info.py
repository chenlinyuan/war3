"""Static contract for the Reforged unit-information UI module."""

from __future__ import annotations

from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT_DIR = ROOT / "scripts" / "unit-info"
MARKER = "// ALAS_UNIT_INFO_V1"


def validate_script_dir(path: Path = SCRIPT_DIR) -> None:
    path = path.resolve()
    files = {}
    for name in ("g.j", "f.j", "m.j"):
        target = path / name
        if not target.is_file():
            raise RuntimeError("unit-info script is missing: " + str(target))
        files[name] = target.read_text(encoding="utf-8")
    for name, text in files.items():
        if MARKER not in text:
            raise RuntimeError(
                "unit-info marker is missing from %s/%s" % (path, name)
            )

    globals_text = files["g.j"]
    functions_text = files["f.j"]
    main_text = files["m.j"]
    required_functions = (
        "function ALUI_Init takes nothing returns nothing",
        "function ALUI_OnSelected takes nothing returns nothing",
        "function ALUI_OnDeselected takes nothing returns nothing",
        "function ALUI_OnChat takes nothing returns nothing",
        "function ALUI_Tick takes nothing returns nothing",
        "function ALUI_GetAttackRange takes unit u returns real",
    )
    for token in required_functions:
        if token not in functions_text:
            raise RuntimeError("unit-info runtime is missing: " + token)
    for token in (
        "call TriggerRegisterPlayerChatEvent(t, p, \"movespeed\", false)",
        "call TriggerRegisterPlayerChatEvent(t, p, \"attackrange\", false)",
        "call TriggerRegisterPlayerUnitEvent(t, Player(i), EVENT_PLAYER_UNIT_SELECTED, null)",
        "call TriggerRegisterPlayerUnitEvent(t, Player(i), EVENT_PLAYER_UNIT_DESELECTED, null)",
        "call TimerStart(ALUI_Timer, 0.05, true, function ALUI_Tick)",
        "GetUnitMoveSpeed(u)",
        "BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 0)",
        "BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 1)",
        "BlzSetSpecialEffectScale(fx, scale)",
        "BlzSetSpecialEffectAlpha(fx, 100)",
        "AddSpecialEffect(\"UI\\\\Feedback\\\\SelectionCircle\\\\SelectionCircle.mdx\", 0.0, 0.0)",
    ):
        if token not in functions_text:
            raise RuntimeError("unit-info runtime is missing: " + token)
    if "call ALUI_Init()" not in main_text:
        raise RuntimeError("unit-info entry point is missing")
    if "GroupEnumUnitsInRect" in functions_text:
        raise RuntimeError("unit-info runtime must not scan all map units")
    if "CreateUnit(" in functions_text:
        raise RuntimeError("unit-info runtime must not create units")
    if "boolean array ALUI_MoveOn" not in globals_text:
        raise RuntimeError("movespeed state must be per-player")
    if "boolean array ALUI_RangeOn" not in globals_text:
        raise RuntimeError("attackrange state must be per-player")
    if "set ALUI_MoveOn[i] = false" not in functions_text:
        raise RuntimeError("movespeed must default to off")
    if "set ALUI_RangeOn[i] = false" not in functions_text:
        raise RuntimeError("attackrange must default to off")


if __name__ == "__main__":
    validate_script_dir()
    print("unit-info script contract: PASS")
