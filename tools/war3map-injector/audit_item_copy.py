"""Static checks for the three artifact item/skill descriptions and freeze FX."""

from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import hand_data  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import artifact_hotkeys as ARTIFACT_HOTKEYS  # noqa: E402
import war3mpq  # noqa: E402


SKILL_ENTRY = "装备后获得技能"
PASSIVE_COLOR = "|cff5ddf26"
ACTIVE_COLOR = "|cff66ccff"
LORE_COLOR = "|cffffcc00"
MANA_AND_COOLDOWN = (
    "耗魔", "魔法消耗", "消耗 70 魔法", "消耗 100 魔法",
    "冷却 16 秒", "冷却 10 秒",
)
SCRIPT_PATHS = (
    "war3map.j",
    r"scripts\war3map.j",
    r"Scripts\war3map.j",
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def read_map_script(archive) -> bytes:
    """Read JASS from either the legacy root path or Reforged Scripts path."""
    for name in SCRIPT_PATHS:
        script = archive.read_file(name)
        if script:
            return script
    for name in archive.files():
        normalized = name.replace("/", "\\").casefold()
        if normalized == "war3map.j" or normalized.endswith("\\war3map.j"):
            script = archive.read_file(name)
            if script:
                return script
    return b""


def named_function_blocks(script: bytes, prefix: bytes) -> bytes:
    """Return complete top-level JASS functions whose names use a prefix."""
    blocks = []
    current = []
    function_start = b"function " + prefix
    for line in script.replace(b"\r\n", b"\n").splitlines(keepends=True):
        stripped = line.lstrip()
        if not current and stripped.startswith(function_start):
            current.append(line)
            continue
        if not current:
            continue
        current.append(line)
        if stripped.startswith(b"endfunction"):
            blocks.append(b"".join(current))
            current = []
    return b"".join(blocks)


def check_lore_last(text: str, lore_marker: str, name: str) -> None:
    require(SKILL_ENTRY not in text, name + ": item still describes an active skill")
    require(text.rfind(LORE_COLOR + lore_marker) > 0,
            name + ": lore is missing its colour")


def check_effect_layout(
    text: str,
    passives: tuple[str, ...],
    name: str,
    lore_marker: str | None = None,
) -> None:
    require("|n|n|n" not in text, name + ": excessive blank lines")
    positions = []
    for label in passives:
        position = text.find(PASSIVE_COLOR + label)
        require(position >= 0, name + ": passive is missing colour: " + label)
        positions.append(position)
    require(positions == sorted(positions), name + ": passives are out of order")
    active = text.find(ACTIVE_COLOR + SKILL_ENTRY)
    require(active < 0, name + ": item still describes an active skill")
    if lore_marker:
        check_lore_last(text, lore_marker, name)


def audit_archive(
    path: Path,
    hand_id: str = "I103",
    frostmourne_id: str = "I105",
    warglaive_id: str = "I106",
    bash_id: str = "W091",
    slow_id: str = "A171",
    ability_map: dict[str, str] | None = None,
    dota_compat: bool = False,
) -> None:
    archive = war3mpq.MPQArchive(str(path))
    try:
        _version, item_entries = ITEM.read_objects(archive, "war3map.w3t", False)
        _version, ability_entries = ITEM.read_objects(
            archive, "war3map.w3a", True
        )
        script = read_map_script(archive)
    finally:
        archive.close()

    items = {
        entry[2].replace("\0", ""): entry
        for entry in item_entries
    }
    abilities = {
        entry[2].replace("\0", ""): entry
        for entry in ability_entries
    }
    generated_map = dict(ability_map or {})

    def resolve_generated_id(ident: str) -> str:
        return generated_map.get(ident, ident)

    def generated_ability(ident: str):
        return abilities.get(resolve_generated_id(ident))

    frost_id = resolve_generated_id("A105")
    charge_id = resolve_generated_id("A113")
    judgment_id = resolve_generated_id("A112")
    judgment_wave_id = resolve_generated_id("A114")
    resolved_slow_id = resolve_generated_id(slow_id)
    resolved_bash_id = resolve_generated_id(bash_id)
    for old, new in generated_map.items():
        if new in abilities and old not in abilities:
            abilities[old] = abilities[new]
    warglaive_iabi = ITEM.field_values(
        items[warglaive_id][3], "iabi"
    )[-1]
    resolved_warglaive_iabi = {
        resolve_generated_id(ident)
        for ident in warglaive_iabi.split(",")
    }
    warglaive_item_active = charge_id in resolved_warglaive_iabi
    for ident, lore_marker, passives in (
        (hand_id, "魔神留下的", ("重击", "掠夺", "夺魂")),
        (frostmourne_id, "巫妖王的低语", ("霜冻新星", "噬魂")),
        (warglaive_id, "这是卡多雷", (
            "邪刃裁决", "邪魂淬炼",
        )),
    ):
        require(ident in items, "deployed map is missing " + ident)
        fields = {
            field_id: values
            for field_id, values in (
                (field[0], ITEM.field_values(items[ident][3], field[0]))
                for field in items[ident][3]
            )
        }
        tooltip = fields["utub"][-1]
        check_effect_layout(
            tooltip, passives, "deployed " + ident + ".utub", lore_marker
        )
        if ident == warglaive_id:
            require(
                "攻击速度+100%" in tooltip,
                "deployed I106 lacks fixed +100% attack speed",
            )
            for text in (
                "普通攻击有30%概率触发",
                "攻击英雄时为45%",
                "暴击时为45%",
                "100点基础伤害",
                "敏捷100%",
            ):
                require(
                    text in tooltip,
                    "deployed I106 judgment text lacks " + text,
                )
        require(
            any(token in tooltip for token in MANA_AND_COOLDOWN) is False,
            "deployed " + ident + " tooltip repeats mana or cooldown",
        )

    finger_ability_id = "A100"
    hand_iabi = ITEM.field_values(items[hand_id][3], "iabi")[-1]
    for candidate in hand_iabi.split(","):
        candidate_entry = abilities.get(candidate)
        if (
            candidate_entry is not None
            and candidate_entry[1].replace("\0", "") == "ANfd"
        ):
            finger_ability_id = candidate
            break
    for ident, description_ident in (
        (finger_ability_id, "Death Finger"),
        (frost_id, "Frost Stomp"),
        (charge_id, "Thunder Charge"),
    ):
        require(ident in abilities, "deployed map is missing " + ident)
        fields = {
            field[0]: ITEM.field_values(abilities[ident][3], field[0])
            for field in abilities[ident][3]
        }
        tooltip = fields["aub1"][-1]
        require(
            any(token in tooltip for token in MANA_AND_COOLDOWN) is False,
            description_ident + " tooltip repeats mana or cooldown",
        )
    frost = abilities[frost_id]
    frost_base = frost[1].replace("\0", "")
    require(frost_base == "AOws",
            "A105 must use the non-Channel War Stomp shell")
    frost_fields = {
        field[0]: ITEM.field_values(frost[3], field[0])
        for field in frost[3]
    }
    require(
        "消耗当前生命20%" in frost_fields["aub1"][-1],
        "deployed Frost Stomp tooltip lost the current-life cost",
    )
    judgment = generated_ability("A112")
    require(judgment is not None, "deployed map is missing A112")
    require(
        judgment[1].replace("\0", "") == "AHTj",
        "deployed A112 lost the native Aoas base",
    )
    judgment_fields = {
        field_id: ITEM.field_values(judgment[3], field_id)[-1]
        for field_id in ("opp1", "oap1", "oap2", "oap3", "oap4")
    }
    require(
        judgment_fields
        == {
            "opp1": judgment_wave_id,
            "oap1": "30",
            "oap2": "45",
            "oap3": "30",
            "oap4": "45",
        },
        "deployed A112 probability contract is not 30/45/30/45",
    )
    judgment_wave = generated_ability("A114")
    require(judgment_wave is not None, "deployed map is missing A114")
    require(
        judgment_wave[1].replace("\0", "") == "AHTs",
        "deployed A114 lost the native AOsh wave base",
    )
    wave_damage = ITEM.field_values(judgment_wave[3], "Osh1")[-1]
    require(
        abs(float(wave_damage)) < 0.0001,
        "deployed A114 native wave damage is not zero",
    )
    for token in (
        b"UnitDamageTarget(attacker, victim, judgmentDamage",
        b"WGL_JUDGMENT_BASE_DAMAGE",
        b"WGL_JUDGMENT_AGI_MULT",
        b"WGL_CAST_REGISTER_HT",
        b"WGL_JUDGMENT_DAMAGE_WINDOW = 1.0",
    ):
        require(token in script, "deployed warglaive script lacks " + token.decode())
    require(
        b"WGL_LogAppend" not in script
        and b"ALAS-WarglaiveDamageLog.txt" in script
        and b"function WGL_DealChargeDamage takes" in script,
        "deployed warglaive script lacks the gated damage logger",
    )
    require(
        "空中单位不冰冻，但仍受伤害和减速"
        in frost_fields["aub1"][-1]
        and "地面与空中" not in frost_fields["aub1"][-1],
        "deployed Frost Stomp tooltip lost the air slow rule",
    )
    for token in ("核心0～300", "中环300～550", "外环550～750"):
        require(
            token in frost_fields["aub1"][-1],
            "deployed Frost Stomp tooltip lacks " + token,
        )
    require(
        "同时附加冰缓60%，共持续9秒"
        in frost_fields["aub1"][-1],
        "deployed Frost Stomp tooltip lost the simultaneous slow",
    )
    require(frost_fields.get("aord") == ["froststomp"],
            "A105 must use froststomp for its Profile order")
    for field_id in ("Ncl1", "Ncl2", "Ncl3", "Ncl4", "Ncl5", "Ncl6"):
        require(field_id not in frost_fields,
                "A105 must not retain Channel field " + field_id)
    require(frost_fields.get("Wrs1") == ["0.0"]
            or frost_fields.get("Wrs1") == ["0"],
            "A105 native War Stomp damage must remain zero")
    require(frost_fields.get("adur") == ["0.0"]
            or frost_fields.get("adur") == ["0"],
            "A105 native normal stun must remain zero")
    require(frost_fields.get("ahdu") == ["0.0"]
            or frost_fields.get("ahdu") == ["0"],
            "A105 native hero stun must remain zero")
    require(frost_fields.get("abuf", [""]) == [""],
            "A105 must clear the native War Stomp buff")
    require(frost_fields.get("aani") == ["stand"],
            "A105 must suppress the Channel cast animation")
    require(frost_fields.get("acat") == [""],
            "A105 must not create a second native cast effect")
    charge = abilities[charge_id]
    charge_fields = {
        field[0]: ITEM.field_values(charge[3], field[0])
        for field in charge[3]
    }
    expected_charge_base = "ANcl"
    require(
        charge[1].replace("\0", "") == expected_charge_base,
        "A113 base does not match its ownership mode",
    )
    require(charge_fields.get("aord") == ["wglcharge"],
            "A113 must use the wglcharge cast order")
    expected_charge_aite = (
        "0"
        if dota_compat or not warglaive_item_active
        else "1"
    )
    require(charge_fields.get("aite") == [expected_charge_aite],
            "A113 item ownership flag does not match I106")
    require(
        abs(
            float(charge_fields.get("aran", ["nan"])[-1])
            - ITEM.ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE
        ) < 0.0001,
        "A113 cast range must be "
        + str(ITEM.ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE),
    )
    require(
        abs(float(charge_fields.get("aare", ["nan"])[-1]) - 150.0)
        < 0.0001,
        "A113 area must be 150",
    )
    for field_id, expected in {
        "Ncl1": 1.16,
        "Ncl4": 1.16,
    }.items():
        require(
            abs(float(charge_fields.get(field_id, ["nan"])[-1]) - expected)
            < 0.0001,
            "A113." + field_id + " is wrong",
        )
    for field_id, expected in {
        "Ncl2": ["2"],
        "Ncl3": ["1"],
        "Ncl5": ["0"],
        "Ncl6": ["wglcharge"],
    }.items():
        require(
            charge_fields.get(field_id) == expected,
            "A113." + field_id + " is wrong",
        )
    finger_fields = {
        field[0]: ITEM.field_values(abilities[finger_ability_id][3], field[0])
        for field in abilities[finger_ability_id][3]
    }
    require(
        finger_fields.get("aart") == [
            r"ReplaceableTextures\CommandButtons\BTNCorpseExplode.blp"
        ],
        "A100 must use the original Death Finger icon",
    )
    require(
        finger_fields.get("arar") == [
            r"ReplaceableTextures\CommandButtons\BTNCorpseExplode.blp"
        ],
        "A100 must use the original Death Finger disabled icon",
    )
    if dota_compat:
        for ident, fields in (
            (finger_ability_id, finger_fields),
            (frost_id, frost_fields),
            (charge_id, charge_fields),
        ):
            require(
                fields.get("aite") == ["0"],
                ident + " must be a visible hero command-card skill",
            )
        dota_tokens = [
            b"function DC_HidePassives takes",
            (
                "call BlzUnitHideAbility(u, '"
                + resolve_generated_id("A112")
                + "', true)"
            ).encode("ascii"),
            (
                "call BlzUnitHideAbility(u, '"
                + resolve_generated_id("A193")
                + "', true)"
            ).encode("ascii"),
            b"EVENT_PLAYER_UNIT_PICKUP_ITEM",
            b"EVENT_PLAYER_UNIT_DROP_ITEM",
            b"EVENT_PLAYER_HERO_REVIVE_FINISH",
            b"EVENT_PLAYER_UNIT_SELECTED",
            b"EVENT_PLAYER_HERO_LEVEL",
            b"set DC_SYNC_DELAYS[4] = 2.00",
        ]
        for token in dota_tokens:
            require(
                token in script,
                "Dota compatibility runtime is missing: "
                + token.decode("ascii"),
            )
    configured_hotkeys = ARTIFACT_HOTKEYS.configured_hotkeys()
    for ident, hotkey_id, fields in (
        (finger_ability_id, "A100", finger_fields),
        (frost_id, "A105", frost_fields),
        (charge_id, "A113", charge_fields),
    ):
        actual = fields.get("ahky", [""])[-1]
        require(
            actual == configured_hotkeys[hotkey_id],
            "%s hotkey is %r, expected %r"
            % (ident, actual, configured_hotkeys[hotkey_id]),
        )
    if "arhk" in frost_fields:
        require(
            frost_fields["arhk"][-1] == configured_hotkeys["A105"],
            "A105 research hotkey does not match the selected hotkey",
        )
    require(
        resolved_bash_id in abilities,
        "deployed map is missing " + resolved_bash_id,
    )
    bash_fields = {
        field[0]: ITEM.field_values(
            abilities[resolved_bash_id][3], field[0]
        )
        for field in abilities[resolved_bash_id][3]
    }
    require(
        abs(float(bash_fields.get("Hbh1", ["nan"])[-1]) - 20.0) < 0.0001,
        "deployed Archimonde Hand Bash chance is not 20%",
    )
    require(
        resolved_slow_id in abilities,
        "deployed map is missing " + resolved_slow_id,
    )
    slow_fields = {
        field[0]: ITEM.field_values(
            abilities[resolved_slow_id][3], field[0]
        )
        for field in abilities[resolved_slow_id][3]
    }
    require(
        abilities[resolved_slow_id][1].replace("\0", "") == "Aslo",
        slow_id + " must use the Slow base",
    )
    require(
        slow_fields.get("abuf", [])[:3] == ["Bfro", "Bfro", "Bfro"],
        slow_id + " must use the Frost Nova buff",
    )
    for field_id, values in (
        ("Slo1", (0.8, 0.6, 0.4)),
        ("adur", (3.0, 6.0, 9.0)),
    ):
        actual = [
            float(value)
            for value in slow_fields.get(field_id, [])[:len(values)]
        ]
        require(
            len(actual) == len(values)
            and all(abs(a - b) < 0.0001 for a, b in zip(actual, values)),
            resolved_slow_id + "." + field_id + " levels are incorrect",
        )
    require(b"FreezingBreathTargetArt.mdl" in script,
            "deployed map is missing the legacy freeze FX")
    require(b"function FR_CreateFreezeFx takes" in script,
            "deployed freeze FX creation is missing")
    require(b'AddSpecialEffectTarget("Abilities\\\\Spells\\\\Undead\\\\FreezingBreath\\\\FreezingBreathTargetArt.mdl", u, "origin")' in script,
            "deployed unit freeze FX is missing")
    freeze_fx = re.search(
        rb"local effect ([A-Za-z_][A-Za-z0-9_]*) = "
        rb"AddSpecialEffectTarget\(",
        script,
    )
    keyed_fx = re.search(
        rb"SaveEffectHandle\(fr_freeze_table, unitKey, 1, "
        rb"([A-Za-z_][A-Za-z0-9_]*)\)",
        script,
    )
    require(
        freeze_fx is not None
        and keyed_fx is not None
        and freeze_fx.group(1) == keyed_fx.group(1),
        "deployed freeze FX is not keyed",
    )
    require(b"function FR_DestroyFreezeFx takes" in script,
            "deployed freeze FX cleanup is missing")
    require(
        re.search(
            rb"DestroyEffect\([A-Za-z_][A-Za-z0-9_]*\)",
            script,
        )
        is not None,
        "deployed freeze FX is not destroyed",
    )
    require(
        b"call FR_FreezeUnit(target, freeze_duration)" in script,
        "deployed spell does not freeze ground units",
    )
    require(
        b"call FR_ApplySlow(GetOwningPlayer(caster), target, slowLevel)"
        in script,
        "deployed spell does not apply the Frost Nova slow immediately",
    )
    require(
        b"if IsUnitType(target, UNIT_TYPE_FLYING) then" in script,
        "deployed Frost Stomp does not exclude flying units",
    )
    require(b"call TriggerSleepAction(0.05)" in script,
            "deployed spell lost the requested script delay")
    require(b"set bonus = 100.0 + " in script,
            "deployed spell lost the fixed 100 damage")
    require(b"if FR_IsInvulnerable(target) then" in script,
            "deployed spell does not exclude invulnerable targets")
    frostmourne_functions = named_function_blocks(script, b"FR_")
    require(bool(frostmourne_functions),
            "deployed Frostmourne functions are missing")
    require(b"EVENT_PLAYER_UNIT_ISSUED_ORDER" not in frostmourne_functions,
            "deployed Frostmourne spell still double-processes its issued order")
    require(b"EVENT_PLAYER_UNIT_SPELL_EFFECT" in script,
            "deployed spell is missing its effect event")
    require(b'SetUnitAnimation(caster, "stand")' in script,
            "deployed spell still plays a cast animation")
    require(b"function FR_OnStompCast takes" in script,
            "deployed spell is missing its cast-event fallback")
    require(b"fr_cast_guard_table" not in script,
            "deployed spell still contains the cooldown-blocking cast guard")
    require(b"FR_CAST_GUARD_SECONDS" not in script,
            "deployed spell still contains the 9.5-second cast restriction")
    require(b'FR_ShowTimedEffect("war3campImported\\\\IceStompRaised.mdx"' in script,
            "deployed spell is missing its single scripted cast effect")
    require(b"function FR_OnHeroRevive takes" in script,
            "Frostmourne command-card resync is missing after revive")
    require(b"BlzUnitDisableAbility(u, FR_SPELL_ID, false, false)" in script,
            "Frostmourne ability is not explicitly re-enabled on equip")
    for token in (
        b"function WG_EnforceArtifactExclusivity takes",
        b"function WG_OnArtifactPickup takes",
        b"call UnitRemoveItem(u, it)",
        b"TriggerAddAction(t, function WG_OnArtifactPickup)",
        b"function IB_IsExclusiveArtifact takes",
        b"function IB_HasExclusiveArtifact takes",
        b"if IB_IsExclusiveArtifact(itemId) and IB_HasExclusiveArtifact(u) then",
    ):
        require(token in script,
                "deployed map is missing artifact exclusivity token "
                + token.decode("ascii"))
    drop_position = re.search(
        rb"call SetItemPosition\(([A-Za-z_][A-Za-z0-9_]*), "
        rb"[A-Za-z_][A-Za-z0-9_]*, [A-Za-z_][A-Za-z0-9_]*\)",
        script,
    )
    require(
        drop_position is not None and drop_position.group(1) == b"it",
        "deployed map is missing artifact exclusivity token "
        "call SetItemPosition(it, ...)",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--map",
        type=Path,
        help="Also audit the final map/campaign object data and script.",
    )
    parser.add_argument("--hand-id", default="I103")
    parser.add_argument("--frostmourne-id", default="I105")
    parser.add_argument("--warglaive-id", default="I106")
    parser.add_argument("--bash-id", default="W091")
    parser.add_argument("--slow-id", default="A171")
    parser.add_argument("--ability-map", type=Path)
    parser.add_argument("--dota-compat", action="store_true")
    args = parser.parse_args()
    ability_map = (
        json.loads(args.ability_map.read_text(encoding="utf-8"))
        if args.ability_map is not None
        else {}
    )
    config = importlib.import_module("wings_config_offline_template")
    config_names = (
        "wings_config_arthas_lich",
        "wings_config_alas_durotar_rpg",
        "wings_config_D",
        "wings_config_fate2",
        "wings_config_ortiz_old_days",
    )
    soul = PASSIVE_COLOR + "夺魂：测试。|r"
    soul_marker = PASSIVE_COLOR + "夺魂："
    skill = ACTIVE_COLOR + "装备后获得技能：死亡之指（F）。|r"
    hand_tooltip = hand_data._canonical_hand_text(
        config.HAND_ITEM_TOOLTIP, skill, soul, True
    )
    hand_description = hand_data._canonical_hand_text(
        config.HAND_ITEM_DESCRIPTION, skill, soul, False
    )
    for text, name in (
        (hand_tooltip, "Archimonde Hand.utub"),
        (hand_description, "Archimonde Hand.ides"),
    ):
        require(SKILL_ENTRY not in text, name + ": active skill remains")
        require(text.count(soul_marker) == 1,
                name + ": soul passive count is not 1")
        require("冷却和耗魔" not in text, name + ": active cost remains")
        require("对英雄造成" not in text, name + ": active damage remains")
    check_effect_layout(
        hand_tooltip, ("重击", "掠夺", "夺魂"),
        "Archimonde Hand.utub", "魔神留下的",
    )
    with tempfile.TemporaryDirectory() as temp_dir:
        item_path = Path(temp_dir) / "hand.w3t"
        ability_path = Path(temp_dir) / "hand.w3a"
        hand_data.build(str(item_path), str(ability_path), config)
        _version, _orig, custom = hand_data.read_entries(str(item_path))
        entry = next(
            item for item in custom if item[1].replace("\0", "") == config.HAND["item"]
        )
        fields = {
            field_id: value
            for field_id, _value_type, _level, _column, value in entry[2]
        }
        generated = fields["utub"]
        require(SKILL_ENTRY not in generated,
                "generated I103 tooltip still describes the active skill")
        require(generated.count(soul_marker) == 1,
                "generated I103 tooltip soul passive count is not 1")
        check_effect_layout(
            generated, ("重击", "掠夺", "夺魂"),
            "generated I103.utub", "魔神留下的",
        )
    for config_name in config_names:
        candidate = importlib.import_module(config_name)
        tooltip = hand_data._canonical_hand_text(
            candidate.HAND_ITEM_TOOLTIP, skill, soul, True
        )
        require(SKILL_ENTRY not in tooltip,
                config_name + ": item still describes an active skill")
        require(tooltip.count(soul_marker) == 1,
                config_name + ": soul passive count is not 1")
        lore_marker = (
            "魔神" if "魔神" in candidate.HAND_ITEM_TOOLTIP else "阿克蒙德"
        )
        check_effect_layout(
            tooltip, ("重击", "掠夺", "夺魂"),
            config_name, lore_marker,
        )

    check_effect_layout(
        ITEM.WARGLAIVE_ITEM_TOOLTIP,
        ("邪刃裁决", "邪魂淬炼"),
        "Warglaive.utub", "这是卡多雷",
    )
    require(
        "攻击速度+100%" in ITEM.WARGLAIVE_ITEM_TOOLTIP,
        "I106 tooltip lacks fixed +100% attack speed",
    )
    require(
        "不设上限" not in ITEM.WARGLAIVE_ITEM_TOOLTIP,
        "I106 tooltip still says the removed stat bonus has no upper limit",
    )
    require(
        any(
            token in ITEM.WARGLAIVE_ITEM_TOOLTIP
            for token in ("顺劈", "圣光", "圣殿", "神圣", "高阶圣殿")
        ) is False,
        "I106 tooltip still contains old cleave or temple text",
    )
    require(
        any(token in ITEM.WARGLAIVE_ITEM_TOOLTIP
            for token in MANA_AND_COOLDOWN) is False,
        "I106 tooltip still repeats active mana or cooldown",
    )
    check_effect_layout(
        ITEM.FROSTMOURNE_ITEM_TOOLTIP,
        ("霜冻新星", "噬魂"),
        "Frostmourne.utub", "巫妖王的低语",
    )
    require(
        any(token in ITEM.FROSTMOURNE_ITEM_TOOLTIP
            for token in MANA_AND_COOLDOWN) is False,
        "I105 tooltip still repeats active mana or cooldown",
    )
    require(
        any(token in ITEM.WARGLAIVE_CHARGE_DESCRIPTION
            for token in MANA_AND_COOLDOWN) is False,
        "A113 tooltip still repeats mana or cooldown",
    )
    require(
        any(token in ITEM.FROSTMOURNE_ACTIVE_TOOLTIP
            for token in MANA_AND_COOLDOWN) is False,
        "A105 tooltip still repeats mana or cooldown",
    )
    require(
        "消耗当前生命20%" in ITEM.FROSTMOURNE_ACTIVE_TOOLTIP,
        "A105 tooltip lost the current-life cost",
    )
    require(
        "空中单位不冰冻，但仍受伤害和减速"
        in ITEM.FROSTMOURNE_ACTIVE_TOOLTIP
        and "同时附加冰缓60%，共持续9秒"
        in ITEM.FROSTMOURNE_ACTIVE_TOOLTIP
        and "地面与空中" not in ITEM.FROSTMOURNE_ACTIVE_TOOLTIP,
        "A105 tooltip lost the air slow rule",
    )
    require(
        int(config.COMMON.get("hand_bash_chance", 0)) == 20,
        "Archimonde Hand Bash chance is not 20%",
    )

    frost_script = (
        (ROOT / "scripts" / "frostmourne" / "g.j").read_text(
            encoding="utf-8"
        )
        + "\n"
        + (ROOT / "scripts" / "frostmourne" / "f.j").read_text(
            encoding="utf-8"
        )
    )
    wings_script = (ROOT / "scripts" / "wings" / "f.j").read_text(
        encoding="utf-8"
    )
    browser_builder = (
        ROOT / "tools" / "war3map-injector" / "build_fj.py"
    ).read_text(encoding="utf-8")
    require("FreezingBreathTargetArt.mdl" in frost_script,
            "legacy freeze FX is missing")
    require(
        'AddSpecialEffectTarget("Abilities\\\\Spells\\\\Undead\\\\FreezingBreath\\\\FreezingBreathTargetArt.mdl", u, "origin")'
        in frost_script,
        "unit freeze FX is missing",
    )
    require("SaveEffectHandle(fr_freeze_table, unitKey, 1, fx)"
            in frost_script,
            "freeze FX is not keyed by the freeze owner")
    require("function FR_DestroyFreezeFx takes" in frost_script
            and "DestroyEffect(fx)" in frost_script,
            "freeze FX is not cleaned up")
    require(
        "call FR_FreezeUnit(target, freeze_duration)" in frost_script,
            "spell does not freeze ground units")
    require(
        "call FR_ApplySlow(GetOwningPlayer(caster), target, slowLevel)"
        in frost_script,
        "spell does not apply the Frost Nova slow immediately",
    )
    require("if IsUnitType(target, UNIT_TYPE_FLYING) then"
            in frost_script,
            "spell does not exclude flying units")
    for token in (
        "function FR_IsAliveTarget takes",
        "GetWidgetLife(u) <= 0.405",
        "not IsUnitType(u, UNIT_TYPE_DEAD)",
        "function FR_ApplySlow takes",
        "SetUnitAbilityLevel(dummy, FR_SLOW_ABILITY, level)",
        'IssueTargetOrder(dummy, "slow", target)',
        "function FR_OnFrozenDeath takes",
        "call PauseUnit(u, false)",
        "call SetUnitTimeScale(u, 1.0)",
        "call DestroyTimer(t)",
        "real FR_RING_CORE_RADIUS = 300.0",
        "real FR_RING_MID_RADIUS = 550.0",
        "real FR_FREEZE_CORE = 6.0",
        "real FR_FREEZE_MID = 4.0",
        "real FR_FREEZE_OUTER = 2.0",
        "real FR_SLOW_CORE = 3.0",
        "real FR_SLOW_MID = 2.0",
        "real FR_SLOW_OUTER = 1.0",
        "real FR_DAMAGE_CORE_MULT = 1.0",
        "real FR_DAMAGE_MID_MULT = 0.7",
        "real FR_DAMAGE_OUTER_MULT = 0.4",
    ):
        require(token in frost_script, "freeze runtime token is missing: " + token)
    require("if FR_IsInvulnerable(target) then" in frost_script
            and "BlzIsUnitInvulnerable(u)" in frost_script,
            "invulnerable targets are not excluded")
    require("EVENT_PLAYER_UNIT_ISSUED_ORDER" not in frost_script,
            "spell still double-processes its issued order")
    require("EVENT_PLAYER_UNIT_SPELL_EFFECT" in frost_script,
            "spell is missing its effect event")
    require('SetUnitAnimation(caster, "stand")' in frost_script,
            "spell still plays a cast animation")
    require("function FR_OnStompCast takes" in frost_script,
            "spell is missing its cast-event fallback")
    require("fr_cast_guard_table" not in frost_script,
            "spell still contains the cooldown-blocking cast guard")
    require("FR_CAST_GUARD_SECONDS" not in frost_script,
            "spell still contains the 9.5-second cast restriction")
    require(
        'FR_ShowTimedEffect("war3campImported\\\\IceStompRaised.mdx"'
        in frost_script,
        "spell is missing its single scripted cast effect",
    )
    require("call TriggerSleepAction(0.05)" in frost_script,
            "spell lost the requested script delay")
    require("set bonus = 100.0 + " in frost_script,
            "spell lost the fixed 100 damage")
    require("function FR_OnHeroRevive takes" in frost_script,
            "Frostmourne revive resync is missing")
    require("BlzUnitDisableAbility(u, FR_SPELL_ID, false, false)" in frost_script,
            "Frostmourne ability is not explicitly re-enabled on equip")
    for token in (
        "function WG_IsExclusiveArtifact takes",
        "function WG_HasOtherExclusiveArtifact takes",
        "function WG_UnitCarriesItem takes",
        "function WG_EnforceArtifactExclusivity takes",
        "function WG_OnArtifactPickup takes",
        "call UnitRemoveItem(u, it)",
        "call SetItemPosition(it, x, y)",
        "TriggerAddAction(t, function WG_OnArtifactPickup)",
    ):
        require(token in wings_script,
                "artifact exclusivity is missing source token " + token)
    for token in (
        "function IB_IsExclusiveArtifact takes",
        "function IB_HasExclusiveArtifact takes",
        "if IB_IsExclusiveArtifact(itemId) and IB_HasExclusiveArtifact(u) then",
    ):
        require(token in browser_builder,
                "additem precheck is missing build token " + token)
    require("BlzUnitDisableAbility(caster, FR_SPELL_ID, true, false)"
            not in frost_script,
            "Frostmourne cast path must not disable its own command-card ability")
    if args.map:
        audit_archive(
            args.map.resolve(),
            args.hand_id,
            args.frostmourne_id,
            args.warglaive_id,
            args.bash_id,
            args.slow_id,
            ability_map,
            args.dota_compat,
        )
        print("deployed map item/skill copy and freeze FX checks passed")
    print("item/skill copy and freeze FX checks passed")


if __name__ == "__main__":
    main()
