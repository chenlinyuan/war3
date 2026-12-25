#!/usr/bin/env python3
"""Static audit for an ALAS Reforged Lua campaign release."""

from __future__ import annotations

import argparse
import importlib
import os
import re
import struct
import sys
import tempfile
from pathlib import Path


def configure_console_output() -> None:
    """Keep Unicode diagnostics printable in frozen GBK consoles."""
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        if stream is None or not hasattr(stream, "reconfigure"):
            continue
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass


configure_console_output()

WORKSPACE = Path(
    os.environ.get(
        "ALAS_WORKSPACE",
        r"C:\Users\Administrator\Desktop\工作项目\Work\war3",
    )
)
INJECTOR = WORKSPACE / "tools" / "war3map-injector"
DOCTOR = (
    WORKSPACE / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
)
sys.path[:0] = [str(INJECTOR), str(DOCTOR)]

import war3mpq as W  # noqa: E402
import alas_item_rules as ITEM_RULES  # noqa: E402
import artifact_hotkeys as ARTIFACT_HOTKEYS  # noqa: E402
from doctor.data import campaign_info  # noqa: E402
from doctor.data import objects as OBJ  # noqa: E402
from wing_copy_contract import (  # noqa: E402
    DEFAULT_WING_IDS,
    wing_copy_failures,
)

ITEMS = {"I100", "I101", "I102", "I103", "I104", "I105", "I106"}
ABILITIES = {
    "A100", "A101", "A102", "A105", "A108", "A109",
    "A110", "A111", "A112", "A113", "A114", "A116", "A117", "A118",
    "A170", "A171", "W091",
}
ASSETS = (
    "war3campImported\\Frostmourne.mdx",
    "war3campImported\\FrostmourneAuraBuiltInBlue.mdx",
    "war3campImported\\DemonBoltImpactSilent.mdx",
    "war3campImported\\IceStompRaised.mdx",
    "WingOfTheLucifer.MDX",
    "FWIND.MDX",
    "DoomgGuardWings.mdx",
    "Wings (6).mdx",
    "Wings (6)_1.blp",
    "Wings (6)_2.blp",
    "Wings (6)_3.blp",
    "Wings (6)_4.blp",
    "Wings (6)_5.blp",
    "Wings (6)_6.blp",
    "Wings (6)_7.blp",
    "Wings (12).mdx",
    "Wings (12).blp",
    "anchibang0100.mdx",
    "Chest_Legendary.mdx",
    "ReplaceableTextures\\CommandButtons\\BTNDemonicWarglaives.blp",
    "ReplaceableTextures\\CommandButtonsDisabled\\DISBTNDemonicWarglaives.blp",
    "ReplaceableTextures\\CommandButtons\\BTNGarrekCharge.blp",
    "ReplaceableTextures\\CommandButtonsDisabled\\DISBTNGarrekCharge.blp",
)
WARGLAIVE_ICON = (
    "ReplaceableTextures\\CommandButtons\\BTNDemonicWarglaives.blp"
)
CHARGE_ICON = "ReplaceableTextures\\CommandButtons\\BTNGarrekCharge.blp"
PASSIVE_COLOR = "|cff5ddf26"
ACTIVE_COLOR = "|cff66ccff"
LORE_COLOR = "|cffffcc00"
SKILL_ENTRY = "装备后获得技能"


def artifact_copy_failures(
    text: str,
    passives: tuple[str, ...],
    lore_marker: str,
    label: str,
) -> list[str]:
    failures = []
    skill_entry_count = text.count(SKILL_ENTRY)
    if skill_entry_count > 1:
        failures.append(f"{label}: equip-skill entry is duplicated")
    positions = []
    for passive in passives:
        position = text.find(PASSIVE_COLOR + passive)
        if position < 0:
            failures.append(f"{label}: passive colour/order missing {passive}")
        positions.append(position)
    if positions != sorted(positions):
        failures.append(f"{label}: passive order is inconsistent")
    active = text.find(ACTIVE_COLOR + SKILL_ENTRY)
    if active >= 0 and positions and active < positions[-1]:
        failures.append(f"{label}: equip-skill entry is before passives")
    lore_position = text.find(LORE_COLOR + lore_marker)
    anchor = (
        active
        if active >= 0
        else (positions[-1] if positions else 0)
    )
    if lore_position < anchor:
        failures.append(f"{label}: lore colour/order is inconsistent")
    return failures


def decode_archive_name(data: bytes) -> str:
    """Decode legacy campaign names without losing display compatibility."""
    for encoding in ("utf-8", "gbk", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def campaign_import_entries(
    data: bytes | None,
) -> list[tuple[str, bytes]]:
    if not data or len(data) < 8:
        return []
    version, count = struct.unpack_from("<II", data, 0)
    if version not in (1, 2) or count > 100000:
        return []
    entries = []
    offset = 8
    for _ in range(count):
        if offset >= len(data):
            break
        marker = data[offset]
        offset += 1
        end = data.find(b"\0", offset)
        if end < 0:
            break
        raw_path = data[offset:end]
        offset = end + 1
        if (
            marker == 0x08
            and not raw_path.lower().startswith(b"war3campimported\\")
        ):
            raw_path = b"war3campImported\\" + raw_path
        entries.append(
            (
                decode_archive_name(raw_path).replace("/", "\\"),
                raw_path.replace(b"/", b"\\"),
            )
        )
    return entries


def campaign_import_names(data: bytes | None) -> list[str]:
    return [display for display, _raw in campaign_import_entries(data)]


def layered_asset(
    campaign: W.MPQArchive,
    chapter: W.MPQArchive,
    internal: str,
) -> bytes | None:
    """Read a normal map asset, falling back to the campaign root."""
    data = chapter.read_file(internal)
    if data is None:
        data = campaign.read_file(internal)
    return data


def archive_title(archive: W.MPQArchive) -> str:
    data = archive.read_file("war3campaign.w3f") or b""
    if len(data) < 12:
        return "<missing>"
    end = data.find(b"\0", 12)
    return data[12:end].decode("utf-8", "replace") if end >= 0 else "<invalid>"


def object_ids(data: bytes, with_levels: bool, label: str) -> set[str]:
    _version, entries, consumed = OBJ.read_objects_bytes(
        data, with_levels, fname=label, with_end=True
    )
    if consumed != len(data):
        raise RuntimeError(f"{label}: trailing bytes")
    return {
        new.replace("\0", "")
        for _table, _old, new, _mods in entries
        if new.replace("\0", "")
    }


def object_fields(
    data: bytes, with_levels: bool, label: str
) -> dict[str, dict[str, str]]:
    _version, entries, consumed = OBJ.read_objects_bytes(
        data, with_levels, fname=label, with_end=True
    )
    if consumed != len(data):
        raise RuntimeError(f"{label}: trailing bytes")
    result = {}
    for _table, _old, new, mods in entries:
        ident = new.replace("\0", "")
        if not ident:
            continue
        result[ident] = {
            mod[0]: (
                mod[4].decode("utf-8", "replace")
                if isinstance(mod[4], bytes)
                else str(mod[4])
            )
            for mod in mods
        }
    return result


def object_entries(data: bytes, with_levels: bool, label: str):
    _version, entries, consumed = OBJ.read_objects_bytes(
        data, with_levels, fname=label, with_end=True
    )
    if consumed != len(data):
        raise RuntimeError(f"{label}: trailing bytes")
    return entries


def level_values(
    entries, ident: str, field_id: str
) -> dict[int, object]:
    for _table, _old, new, mods in entries:
        if new.replace("\0", "") != ident:
            continue
        return {
            mod[2]: mod[4]
            for mod in mods
            if mod[0] == field_id
        }
    return {}


def function_source(
    script: str, name: str, lua_data: bool
) -> str:
    """Return one top-level function body for Lua or JASS."""
    if lua_data:
        start_match = re.search(
            rf"(?m)^function {re.escape(name)}\(", script
        )
        if not start_match:
            return ""
        end_match = re.search(
            r"(?m)^end[ \t]*(?:\r?\n|$)",
            script[start_match.start():],
        )
        if not end_match:
            return ""
        return script[
            start_match.start():start_match.start() + end_match.end()
        ]

    start = script.find(f"function {name} takes")
    end = script.find("endfunction", start)
    return script[start:end] if start >= 0 and end >= 0 else ""


def lua_runtime_failures(
    name: str,
    script: str,
    item_active: bool = False,
) -> list[str]:
    failures = []
    required = (
        "function WG_OnRangedVamp()",
        "function FR_OnSoulDeath()",
        "function FR_CreateFreezeFx(",
        "function FR_DestroyFreezeFx(",
        "function FR_OnStompCast()",
        "function FR_OnHeroRevive()",
        "function WGL_ShowTimedEffect(",
        "function WGL_OnCharge(",
        "function WGL_OnChargeOrder()",
        "function WGL_ChargeTick()",
        "function WGL_FinishCharge(",
        "function WGL_AddChargeStack(",
        "function WGL_StackTick()",
        "function WGL_OnGrowthAttack()",
        "function WGL_SyncUnit(",
        "function ALAS_GrantArtifact(",
        "function WG_IsFingerSoulEligible(",
        "function WG_FingerSoulChance(",
        "function WG_IsExclusiveArtifact(",
        "function WG_HasOtherExclusiveArtifact(",
        "function WG_UnitCarriesItem(",
        "function WG_EnforceArtifactExclusivity(",
        "function WG_OnArtifactPickup()",
        "function IB_IsExclusiveArtifact(",
        "function IB_HasExclusiveArtifact(",
    )
    for token in required:
        if token not in script:
            failures.append(f"{name}: missing Lua runtime {token!r}")

    required_text = (
        "FR_SOUL_NORMAL_CHANCE = 0.05",
        "FR_SOUL_HERO_CHANCE = 0.50",
        "WGL_CHARGE_BASE_DISTANCE = 200.0",
        "WGL_CHARGE_AGI_MULT = 10.0",
        "WGL_CHARGE_MAX_DISTANCE = 3000.0",
        "WGL_CHARGE_STEP = 50.0",
        "WGL_CHARGE_INTERVAL = 0.05",
        "WGL_CHARGE_RADIUS = 150.0",
        "WGL_GROWTH_CHANCE_PERCENT = 2",
        "WG_PLUNDER_ENABLE = 1",
        "FreezingBreathTargetArt.mdl",
        "war3campImported\\\\IceStompRaised.mdx",
        "StormfallRed.mdx",
        "war3campImported\\\\DemonBoltImpactSilent.mdx",
        "Abilities\\\\Spells\\\\Human\\\\ThunderClap\\\\ThunderClapCaster.wav",
        "EVENT_PLAYER_UNIT_SPELL_EFFECT",
        "EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER",
        "EVENT_PLAYER_HERO_LEVEL",
        "EVENT_PLAYER_UNIT_DAMAGED",
        "BlzGetEventIsAttack()",
        "GetIssuedOrderId() == OrderId(\"channel\")",
        "IssueImmediateOrder(caster, \"stop\")",
        "SetUnitAnimation(caster, \"attack slam\")",
        "SetUnitAnimation(caster, \"stand\")",
        "SetUnitPathing(caster, false)",
        "SetUnitPathing(caster, true)",
        "PauseUnit(caster, true)",
        "PauseUnit(caster, false)",
        "SetHeroAgi(attacker",
        "SetHeroStr(source",
        "SetHeroInt(caster",
        "BlzGetUnitAbilityCooldownRemaining(u, FR_SPELL_ID)",
        "UnitAddAbility(u, FR_SPELL_ID)",
        "UnitRemoveAbility(u, FR_SPELL_ID)",
        "BlzGetUnitAbilityCooldownRemaining(u, 1093742899)",
        "UnitAddAbility(u, 1093742899)",
        "UnitRemoveAbility(u, 1093742899)",
        "BlzUnitHideAbility(u, 1093742903, true)",
        "BlzUnitHideAbility(u, 1093742904, true)",
        "IB_IsExclusiveArtifact(itemId) and IB_HasExclusiveArtifact(u)",
        "IB_IsExclusiveArtifact(itemId) and IB_HasExclusiveArtifact(u)) then",
        "__alasInitTimer",
        '__alasRunInit("WGL", WGL_Init)',
        "DisplayTextToPlayer(Player(0), 0, 0,",
        "FR_Init()",
        "WGL_Init()",
    )
    for token in required_text:
        if token not in script:
            failures.append(f"{name}: missing Lua runtime text {token!r}")

    obsolete = (
        "function WGL_OnChargeStart",
        "function WGL_ChargeTrailTick",
        "WGL_TRAIL_INTERVAL",
        "BatteringRam.mdl",
        "BlzUnitDisableAbility(caster, FR_SPELL_ID, true, false)",
        "TriggerAddCondition(WGL_ORDER_TRIGGER, Condition(",
        "宸插姞杞?(wing/mount)",
        "m.j 宸叉墽琛?",
        "[闇滀箣鍝€浼|r 宸插姞杞?",
    )
    for token in obsolete:
        if token in script:
            failures.append(f"{name}: obsolete Lua token {token!r}")
    add_path = function_source(script, "IB_AddGive", True)
    if not add_path:
        failures.append(f"{name}: item browser add path is missing")
    elif "ALAS_GrantArtifact(u, GetItemTypeId(it))" not in add_path:
        failures.append(
            f"{name}: item browser add path does not grant the artifact skill"
        )
    if "TriggerSleepAction(" in add_path:
        failures.append(
            f"{name}: item browser add path still uses a blocking delay"
        )
    if script.count("function ALAS_GrantArtifact(") != 1:
        failures.append(
            f"{name}: artifact grant helper is not unique"
        )
    pickup = function_source(script, "WG_OnArtifactPickup", True)
    if not pickup or "WG_EnforceArtifactExclusivity(u, it)" not in pickup:
        failures.append(
            f"{name}: artifact pickup exclusivity handler is missing"
        )
    if not item_active:
        item_event = function_source(script, "WGL_OnItemEvent", True)
        sync = function_source(script, "WGL_SyncUnit", True)
        if (
            "TriggerRegisterAnyUnitEventBJ(itemTrigger, "
            "EVENT_PLAYER_UNIT_PICKUP_ITEM)" not in script
            or "TriggerAddAction(itemTrigger, WGL_OnItemEvent)" not in script
            or "WGL_SyncUnit(u)" not in item_event
            or "WGL_ScheduleSync(u)" not in item_event
            or "WGL_HasFullWarglaive(u)" not in sync
            or "UnitAddAbility(u, 1093742899)" not in sync
            or "UnitMakeAbilityPermanent(u, true, 1093742899)"
            not in sync
        ):
            failures.append(
                f"{name}: command-mode artifact pickup does not sync the "
                "Warglaive ability"
            )
    return failures


def audit(
    path: Path,
    config_name: str | None = None,
    skipped_chapters: set[str] | None = None,
) -> int:
    skipped_chapters = skipped_chapters or set()
    item_active = os.environ.get(
        "ALAS_EQUIPMENT_MODE", "command"
    ).strip().lower() == "item"
    expected_items = set(ITEMS)
    expected_abilities = set(ABILITIES)
    hand_item = "I103"
    hand_finger = "A100"
    hand_bash = "W091"
    frostmourne_item = "I105"
    warglaive_item = "I106"
    invul_id = "W022"
    teleport_id = "W023"
    avatar_id = "W024"
    demon_wing_item = "I102"
    avatar_duration = 45.0
    avatar_cooldown = 150.0
    avatar_mana = 100
    avatar_buff = "BHav"
    avatar_defense_bonus = 0.0
    avatar_hp_bonus = 0.0
    avatar_damage_bonus = 0.0
    avatar_magic_reduction = 0.0
    demon_wing = {"item": "I102", "iabi": ("W024", "W002", "W021")}
    wing_ids = dict(DEFAULT_WING_IDS)
    hand_aura = "A101"
    wing_aura_ids = {
        "W070": "B646",
        "W071": "B647",
        "W098": "B648",
        "W074": "B643",
        "W076": "B649",
        "W077": "B64A",
        "W079": "B644",
    }
    wing_aura_ability_ids = {
        "aura_unholy": "W070",
        "aura_vamp": "W071",
        "aura_brill": "W073",
        "aura_brill_visual": "W098",
        "aura_heal": "W074",
        "aura_command": "W076",
        "aura_endur": "W077",
        "aura_show": "W079",
    }
    charge_buff = "B64B"
    hand_buff = "B641"
    brilliance_buff = "B648"
    if config_name:
        config = importlib.import_module(config_name)
        weapons = getattr(
            config, "WEAPONS",
            {"frostmourne": "I105", "warglaive": "I106"},
        )
        hand_item = config.HAND["item"]
        hand_finger = config.HAND["finger"]
        hand_bash = config.HAND.get("bash", hand_bash)
        frostmourne_item = weapons["frostmourne"]
        warglaive_item = weapons["warglaive"]
        expected_items = {
            wing["item"] for wing in config.WINGS
        } | {hand_item, frostmourne_item, warglaive_item}
        expected_abilities = {
            "A113", "A117", "A118", "A171",
            *(config.HAND[key] for key in
              ("finger", "aura", "speed", "bash")
              if config.HAND.get(key)),
        }
        for wing in config.WINGS:
            for key in ("book", "book2", "model_abil", "active"):
                if wing.get(key):
                    expected_abilities.add(wing[key])
            expected_abilities.update(wing.get("book_abils", ()))
            expected_abilities.update(wing.get("book2_abils", ()))
        invul_id = config.ABIL["act_invul"]
        teleport_id = config.ABIL["act_tele"]
        avatar_id = config.ABIL["act_blink"]
        avatar_duration = float(
            config.COMMON["act_avatar_duration"]
        )
        avatar_cooldown = float(config.COMMON["act_avatar_cd"])
        avatar_mana = int(config.COMMON["act_avatar_mana"])
        # AHav hard-codes native BHav and ignores custom buffs.
        avatar_buff = "BHav"
        avatar_defense_bonus = float(
            config.COMMON.get("act_avatar_defense_bonus", 0.0)
        )
        avatar_hp_bonus = float(
            config.COMMON.get("act_avatar_hp_bonus", 0.0)
        )
        avatar_damage_bonus = float(
            config.COMMON.get("act_avatar_damage_bonus", 0.0)
        )
        avatar_magic_reduction = float(
            config.COMMON.get("act_avatar_magic_reduction", 0.0)
        )
        demon_wing = next(
            wing for wing in config.WINGS if wing.get("key") == "demon"
        )
        demon_wing_item = demon_wing["item"]
        wing_ids = {
            wing["key"]: wing["item"] for wing in config.WINGS
        }
        hand_aura = config.HAND["aura"]
        wing_aura_ids = {
            config.ABIL[key]: config.BUFFS[buff_key]
            for key, buff_key in (
                ("aura_unholy", "aura_unholy"),
                ("aura_vamp", "aura_vamp"),
                ("aura_heal", "heal_native"),
                ("aura_command", "aura_command"),
                ("aura_endur", "aura_endur"),
                ("aura_show", "heal_show"),
            )
        }
        brilliance_visual = config.ABIL.get("aura_brill_visual")
        if brilliance_visual:
            wing_aura_ids[brilliance_visual] = config.BUFFS["aura_brill"]
        wing_aura_ability_ids = {
            key: config.ABIL[key]
            for key in wing_aura_ability_ids
            if key in config.ABIL
        }
        charge_buff = config.BUFFS["warglaive_charge"]
        hand_buff = config.BUFFS["akmond"]
        brilliance_buff = config.BUFFS["aura_brill"]

    outer = W.MPQArchive(str(path))
    failures = []
    try:
        title = archive_title(outer)
        campaign_imports = campaign_import_entries(
            outer.read_file("war3campaign.imp")
        )
        print("campaign imports:", len(campaign_imports))
        for internal, archive_name in campaign_imports:
            if outer.read_file(archive_name) is None:
                failures.append(
                    f"campaign root is missing imported asset {internal}"
                )
        chapters = sorted(
            name for name in outer.listfile
            if name.lower().endswith((".w3x", ".w3m"))
        )
        print("title:", title)
        print("chapters:", len(chapters))
        if not re.match(r"^\s*alas(?:\s|$)", title or "", re.I):
            failures.append(f"title {title!r} is missing the alas prefix")
        outer_attributes = outer.read_file("(attributes)")
        if outer_attributes and len(outer_attributes) >= 8:
            _version, flags = struct.unpack_from("<II", outer_attributes)
            if flags:
                failures.append(
                    "campaign (attributes) still contains stale checksums"
                )
        resolved = campaign_info.read(str(path))
        if not isinstance(resolved, dict) or resolved.get("error"):
            failures.append(f"campaign strings unresolved: {resolved!r}")
        else:
            menu_maps = resolved.get("maps") or []
            menu_files = sorted(
                str(entry.get("file", "")) for entry in menu_maps
            )
            if not menu_files:
                failures.append("campaign menu has no chapter files")
            missing_menu_files = sorted(set(menu_files) - set(chapters))
            if missing_menu_files:
                failures.append(
                    "campaign menu references missing chapters: "
                    f"{missing_menu_files}"
                )
            for entry in menu_maps:
                for field in ("chapter", "title"):
                    value = str(entry.get(field, "")).strip()
                    if value.upper().startswith("TRIGSTR_"):
                        failures.append(
                            f"{entry.get('file', '?')}: unresolved {field}"
                        )
                chapter = str(entry.get("chapter", "")).strip()
                title = str(entry.get("title", "")).strip()
                if not chapter and not title:
                    failures.append(
                        f"{entry.get('file', '?')}: empty chapter and title"
                    )

        for name in chapters:
            data = outer.read_file(name)
            if not data:
                failures.append(f"{name}: unreadable")
                continue
            fd, temp_name = tempfile.mkstemp(suffix=".w3x")
            os.close(fd)
            temp = Path(temp_name)
            try:
                temp.write_bytes(data)
                chapter = W.MPQArchive(str(temp))
                try:
                    lua_data = chapter.read_file("war3map.lua") or b""
                    jass_data = chapter.read_file("war3map.j") or b""
                    script = (lua_data or jass_data).decode(
                        "utf-8", "replace"
                    )
                    if name in skipped_chapters:
                        for marker in (
                            "function WG_Init",
                            "function IB_Init",
                            "function FR_Init",
                            "function WGL_Init",
                            "__alasRunInit",
                        ):
                            if marker in script:
                                failures.append(
                                    f"{name}: skipped cinematic chapter "
                                    f"contains {marker}"
                                )
                        continue
                    attributes = chapter.read_file("(attributes)")
                    if attributes and len(attributes) >= 8:
                        _version, flags = struct.unpack_from("<II", attributes)
                        if flags:
                            failures.append(
                                f"{name}: (attributes) still contains stale checksums"
                            )
                    if lua_data:
                        for token in (
                            "function WG_Init()",
                            "function IB_Init()",
                            "function FR_Init()",
                            "function WGL_Init()",
                            "__alasInitTimer",
                            "local function __cat(...)",
                            'name = __cat(IB_ItemName(ib_searchIdx), "[", '
                            "IB_IdStr(ib_itemList[ib_searchIdx]), \"]\")",
                        ):
                            if token not in script:
                                failures.append(f"{name}: missing {token}")
                        if "local function __cat(a, b)" in script:
                            failures.append(f"{name}: __cat drops arguments")
                    else:
                        for token in (
                            "function WG_Init takes nothing returns nothing",
                            "function IB_Init takes nothing returns nothing",
                            "function FR_Init takes nothing returns nothing",
                            "function WGL_Init takes nothing returns nothing",
                        ):
                            if token not in script:
                                failures.append(f"{name}: missing {token}")
                    for mode_name, mode_active in (
                        ("WG_ITEM_ACTIVE", item_active),
                        ("FR_ITEM_ACTIVE", item_active),
                        ("WGL_ITEM_ACTIVE", item_active),
                    ):
                        mode_value = "true" if mode_active else "false"
                        if lua_data:
                            expected_mode = f"{mode_name} = {mode_value}"
                        else:
                            expected_mode = (
                                f"boolean {mode_name} = {mode_value}"
                            )
                        if script.count(expected_mode) != 1:
                            failures.append(
                                f"{name}: wrong {mode_name} ownership mode"
                            )
                    for (
                        function_name,
                        lua_ability_id,
                        jass_ability_id,
                        check_event,
                    ) in (
                        (
                            "WG_OnHandItemEvent",
                            "WG_FINGER_ABILITY",
                            "WG_FINGER_ABILITY",
                            True,
                        ),
                        (
                            "FR_OnItemDrop",
                            "FR_SPELL_ID",
                            "FR_SPELL_ID",
                            False,
                        ),
                        (
                            "WGL_OnItemEvent",
                            "1093742899",
                            "'A113'",
                            True,
                        ),
                    ):
                        body = function_source(
                            script, function_name, bool(lua_data)
                        )
                        ability_id = (
                            lua_ability_id
                            if lua_data
                            else jass_ability_id
                        )
                        if (
                            "GetManipulatedItem()" not in body
                            or (
                                check_event
                                and "EVENT_PLAYER_UNIT_DROP_ITEM"
                                not in body
                            )
                            or (
                                f"UnitRemoveAbility(u, {ability_id})"
                                not in body
                                and "UnitRemoveAbility(u, abilityId)"
                                not in body
                            )
                        ):
                            failures.append(
                                f"{name}: {function_name} lacks direct "
                                "drop removal"
                            )
                        if "TriggerSleepAction" in body:
                            failures.append(
                                f"{name}: {function_name} still delays "
                                "drop removal"
                            )
                    if lua_data:
                        for token in (
                            "__alasOnQtCommand",
                            "TriggerRegisterPlayerChatEvent",
                            '"qt"',
                            "FogEnable(false)",
                            "FogMaskEnable(false)",
                        ):
                            if token not in script:
                                failures.append(
                                    f"{name}: missing qt command token {token}"
                                )
                    else:
                        for token in (
                            "function ALAS_InitQtCommand takes",
                            "function ALAS_OnQtCommand takes",
                            "TriggerRegisterPlayerChatEvent",
                            '"qt"',
                            "FogEnable(false)",
                            "FogMaskEnable(false)",
                        ):
                            if token not in script:
                                failures.append(
                                    f"{name}: missing qt command token {token}"
                                )
                        if script.count("call ALAS_EnableFullMap()") != 1:
                            failures.append(
                                f"{name}: qt must not enable full map "
                                "during startup"
                            )
                    item_ids = object_ids(
                        chapter.read_file("war3map.w3t"), False, name + ".w3t"
                    )
                    ability_ids = object_ids(
                        chapter.read_file("war3map.w3a"), True, name + ".w3a"
                    )
                    missing_items = expected_items - item_ids
                    missing_abilities = expected_abilities - ability_ids
                    if missing_items:
                        failures.append(
                            f"{name}: missing items {sorted(missing_items)}"
                        )
                    if missing_abilities:
                        failures.append(
                            f"{name}: missing abilities {sorted(missing_abilities)}"
                        )
                    all_item_fields = object_fields(
                        chapter.read_file("war3map.w3t"),
                        False,
                        name + ".w3t.fields",
                    )
                    item_fields = all_item_fields.get(warglaive_item, {})
                    demon_item_fields = all_item_fields.get(
                        demon_wing_item, {}
                    )
                    ability_data = chapter.read_file("war3map.w3a")
                    ability_entries = object_entries(
                        ability_data, True, name + ".w3a.fields"
                    )
                    all_ability_fields = object_fields(
                        ability_data, True, name + ".w3a.fields"
                    )
                    ability_origins = {
                        new.replace("\0", ""): old.replace("\0", "")
                        for _table, old, new, _mods in ability_entries
                        if new.replace("\0", "")
                    }
                    ability_fields = all_ability_fields.get("A113", {})
                    expected_charge_base = "ANcl"
                    if ability_origins.get("A113") != expected_charge_base:
                        failures.append(
                            f"{name}: A113 base is "
                            f"{ability_origins.get('A113')!r}, "
                            f"expected {expected_charge_base}"
                        )
                    expected_charge_strings = {
                        "alev": "1",
                        "aite": "1" if item_active else "0",
                        "ahky": ARTIFACT_HOTKEYS.configured_hotkeys()[
                            "A113"
                        ],
                        "aord": "wglcharge",
                        "abuf": "",
                        "amcs": "70",
                    }
                    for field, expected in expected_charge_strings.items():
                        actual = ability_fields.get(field)
                        if actual != expected:
                            failures.append(
                                f"{name}: A113.{field}={actual!r}, "
                                f"expected {expected!r}"
                            )
                    expected_charge_numbers = {
                        "aran": (
                            ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE
                        ),
                        "aare": 150.0,
                        "acdn": 16.0,
                    }
                    for field, expected in expected_charge_numbers.items():
                        try:
                            actual = float(ability_fields.get(field, "nan"))
                        except ValueError:
                            actual = float("nan")
                        if abs(actual - expected) > 0.0001:
                            failures.append(
                                f"{name}: A113.{field}={actual!r}, "
                                f"expected {expected!r}"
                            )
                    for field, expected in {
                        "Ncl1": 1.16,
                        "Ncl2": 2.0,
                        "Ncl3": 1.0,
                        "Ncl4": 1.16,
                        "Ncl5": 0.0,
                    }.items():
                        try:
                            actual = float(
                                ability_fields.get(field, "nan")
                            )
                        except ValueError:
                            actual = float("nan")
                        if abs(actual - expected) > 0.0001:
                            failures.append(
                                f"{name}: A113.{field}="
                                f"{actual!r}, "
                                f"expected {expected!r}"
                            )
                    if ability_fields.get("Ncl6") != "wglcharge":
                        failures.append(
                            f"{name}: A113.Ncl6="
                            f"{ability_fields.get('Ncl6')!r}, "
                            "expected 'wglcharge'"
                        )
                    if (
                        ability_fields.get("abpx") != "2"
                        or ability_fields.get("abpy") != "1"
                    ):
                        failures.append(
                            f"{name}: A113 command-card position is not 2,1"
                        )
                    if ability_fields.get("aite") != (
                        "1" if item_active else "0"
                    ):
                        failures.append(
                            f"{name}: A113 item ownership flag is wrong"
                        )
                    for obsolete in ("chr1", "chr2", "ubr1", "ubr2", "ubr3"):
                        if obsolete in ability_fields:
                            failures.append(
                                f"{name}: A113 retains native AUbr field "
                                f"{obsolete}"
                            )
                    expected_wgl_iabi = (
                        "A113,A110,A111,A112"
                        if item_active
                        else "A110,A111,A112"
                    )
                    expected_wgl_icid = "A113" if item_active else ""
                    if item_fields.get("iabi") != expected_wgl_iabi:
                        failures.append(
                            f"{name}: {warglaive_item}.iabi="
                            f"{item_fields.get('iabi')!r}"
                        )
                    if item_fields.get("icid") != expected_wgl_icid:
                        failures.append(
                            f"{name}: {warglaive_item}.icid="
                            f"{item_fields.get('icid')!r}"
                        )
                    if item_fields.get("iico") != WARGLAIVE_ICON:
                        failures.append(
                            f"{name}: {warglaive_item}.iico="
                            f"{item_fields.get('iico')!r}"
                        )
                    if item_fields.get("ifil") != "Chest_Legendary.mdx":
                        failures.append(
                            f"{name}: {warglaive_item}.ifil="
                            f"{item_fields.get('ifil')!r}"
                        )
                    invul_fields = all_ability_fields.get(invul_id, {})
                    teleport_fields = all_ability_fields.get(teleport_id, {})
                    if abs(float(invul_fields.get("adur", 0))) < 9.999:
                        failures.append(
                            f"{name}: {invul_id} invulnerability is not 10 seconds"
                        )
                    if abs(float(teleport_fields.get("acas", 1))) > 0.0001:
                        failures.append(
                            f"{name}: {teleport_id} cast time is not zero"
                        )
                    if ability_origins.get(teleport_id) != "AHmt":
                        failures.append(
                            f"{name}: {teleport_id} base is "
                            f"{ability_origins.get(teleport_id)!r}, "
                            "expected AHmt"
                        )
                    if abs(float(teleport_fields.get("acdn", 0)) - 15.0) > 0.0001:
                        failures.append(
                            f"{name}: {teleport_id} cooldown is not 15 seconds"
                        )
                    if int(float(teleport_fields.get("amcs", 1))) != 0:
                        failures.append(
                            f"{name}: {teleport_id} still costs mana"
                        )
                    if teleport_fields.get("atar") != (
                        "friend,vulnerable,ground,structure,"
                        "invulnerable,nonsapper"
                    ):
                        failures.append(
                            f"{name}: {teleport_id} target list does not match Chenghai"
                        )
                    if int(float(teleport_fields.get("Hmt1", 0))) != 24:
                        failures.append(
                            f"{name}: {teleport_id} unit cap is not 24"
                        )
                    if abs(float(teleport_fields.get("Hmt2", 0)) - 0.2) > 0.0001:
                        failures.append(
                            f"{name}: {teleport_id} delay is not 0.2"
                        )
                    if int(float(teleport_fields.get("Hmt3", 0))) != 1:
                        failures.append(
                            f"{name}: {teleport_id} grouping flag is not enabled"
                        )
                    avatar_fields = all_ability_fields.get(avatar_id, {})
                    if ability_origins.get(avatar_id) != "AHav":
                        failures.append(
                            f"{name}: {avatar_id} base is "
                            f"{ability_origins.get(avatar_id)!r}, "
                            "expected AHav"
                        )
                    expected_avatar_strings = {
                        "aite": "1",
                        "anam": "天神下凡",
                        "abuf": avatar_buff,
                        "acat": "",
                        "aeat": "",
                        "atat": "",
                        "aefs": "",
                        "aefl": "",
                        "aart": (
                            "ReplaceableTextures\\CommandButtons"
                            "\\BTNMetamorphosis.blp"
                        ),
                        "arar": (
                            "ReplaceableTextures\\CommandButtons"
                            "\\BTNMetamorphosis.blp"
                        ),
                    }
                    for field, expected in expected_avatar_strings.items():
                        if avatar_fields.get(field) != expected:
                            failures.append(
                                f"{name}: {avatar_id}.{field}="
                                f"{avatar_fields.get(field)!r}, "
                                f"expected {expected!r}"
                            )
                    expected_avatar_numbers = {
                        "adur": avatar_duration,
                        "ahdu": avatar_duration,
                        "acdn": avatar_cooldown,
                        "amcs": avatar_mana,
                        "Hav1": avatar_defense_bonus,
                        "Hav2": avatar_hp_bonus,
                        "Hav3": avatar_damage_bonus,
                        "Hav4": avatar_magic_reduction,
                    }
                    for field, expected in expected_avatar_numbers.items():
                        try:
                            actual = float(
                                avatar_fields.get(field, "nan")
                            )
                        except (TypeError, ValueError):
                            actual = float("nan")
                        if abs(actual - float(expected)) > 0.0001:
                            failures.append(
                                f"{name}: {avatar_id}.{field}="
                                f"{avatar_fields.get(field)!r}, "
                                f"expected {expected!r}"
                            )
                    expected_demon_abilities = ",".join(
                        demon_wing["iabi"]
                    )
                    if demon_item_fields.get("iabi") != (
                        expected_demon_abilities
                    ):
                        failures.append(
                            f"{name}: {demon_wing_item}.iabi="
                            f"{demon_item_fields.get('iabi')!r}, "
                            f"expected {expected_demon_abilities!r}"
                        )
                    if str(demon_item_fields.get("idrp")) != "0":
                        failures.append(
                            f"{name}: {demon_wing_item}.idrp="
                            f"{demon_item_fields.get('idrp')!r}, "
                            "expected 0"
                        )
                    common_avatar_tokens = (
                        "BlzGetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE)",
                        "BlzSetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE, "
                        "WG_AVATAR_DIVINE_DEFENSE)",
                        "WG_AVATAR_BUFF",
                        "GetUnitAbilityLevel(u, WG_AVATAR_BUFF)",
                        "call WG_AvatarApplySimple(u, key)",
                        "AvatarActive=",
                        "SaveItemHandle(wg_avatarTable, key, 10, it)",
                        "SetItemDroppable(it, false)",
                        "SetItemDroppable(it, true)",
                        "UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN",
                        "LoadReal(wg_avatarTable, key, 51)",
                    )
                    if lua_data:
                        avatar_tokens = (
                            "function WG_OnAvatarSimple()",
                            "function WG_AvatarSimpleExpires()",
                            "function WG_OnAvatarDropItem()",
                            "TimerStart(t, 0.10, false, "
                            "WG_AvatarSimpleExpires)",
                            "TimerStart(t, 0.25, false, "
                            "WG_AvatarSimpleExpires)",
                            "TriggerAddAction(t, WG_OnAvatarSimple)",
                            "WG_AVATAR_ATTACK_SPEED_PCT",
                            "WG_AVATAR_MOVE_SPEED_PCT",
                            "SetUnitMoveSpeed(u, (originalSpeed * "
                            "(1.0 + WG_AVATAR_MOVE_SPEED_PCT)))",
                        ) + common_avatar_tokens
                    else:
                        avatar_tokens = (
                            "function WG_OnAvatarSimple takes",
                            "function WG_AvatarSimpleExpires takes",
                            "function WG_OnAvatarDropItem takes",
                            "TimerStart(t, 0.10, false, "
                            "function WG_AvatarSimpleExpires)",
                            "TimerStart(t, 0.25, false, "
                            "function WG_AvatarSimpleExpires)",
                            "TriggerAddAction(t, function WG_OnAvatarSimple)",
                            "WG_AVATAR_ATTACK_SPEED_PCT",
                            "WG_AVATAR_MOVE_SPEED_PCT",
                            "SetUnitMoveSpeed(u, originalSpeed * "
                            "(1.0 + WG_AVATAR_MOVE_SPEED_PCT))",
                        ) + common_avatar_tokens
                    for marker in avatar_tokens:
                        if marker not in script:
                            failures.append(
                                f"{name}: missing Avatar runtime token "
                                f"{marker}"
                            )
                    for marker in (
                        "WG_AVATAR_MAGIC_IMMUNITY",
                        "WG_AVATAR_MODEL_SCALE_MULT",
                        "WG_AVATAR_WING_MODEL_ABILITY",
                        "SetUnitScale(u, targetScale, targetScale, targetScale)",
                    ):
                        if marker in script:
                            failures.append(
                                f"{name}: Avatar still contains forbidden "
                                f"runtime token {marker}"
                            )
                    if (
                        not lua_data
                        and "function WG_OnRangedVamp takes" not in script
                    ):
                        failures.append(f"{name}: missing ranged lifesteal runtime")
                    if lua_data:
                        failures.extend(
                            lua_runtime_failures(
                                name,
                                script,
                                item_active,
                            )
                        )
                    wgl_start = script.find(
                        "WARGLAIVE OF AZZINOTH - SCRIPTED BARBARIC CHARGE"
                    )
                    wgl_end = script.find(
                        "function main takes nothing returns nothing",
                        max(wgl_start, 0),
                    )
                    # Modules are inserted before the map's own helper
                    # functions. Bound the obsolete-token scan to the actual
                    # Warglaive module instead of unrelated map code between
                    # its marker and main.
                    wgl_init = script.find(
                        "function WGL_Init takes nothing returns nothing",
                        max(wgl_start, 0),
                    )
                    if wgl_init >= 0:
                        wgl_init_end = script.find(
                            "endfunction", wgl_init
                        )
                        if wgl_init_end >= 0:
                            wgl_end = wgl_init_end + len("endfunction")
                    if not lua_data and (wgl_start < 0 or wgl_end < 0):
                        failures.append(
                            f"{name}: Warglaive runtime section not found"
                        )
                        wgl_script = ""
                    else:
                        wgl_script = script[wgl_start:wgl_end]
                    if not lua_data:
                        sync_start = wgl_script.find(
                            "function WGL_SyncUnit takes"
                        )
                        sync_end = wgl_script.find(
                            "endfunction",
                            max(sync_start, 0),
                        )
                        if sync_start < 0 or sync_end < 0:
                            failures.append(
                                f"{name}: WGL_SyncUnit not found"
                            )
                        else:
                            sync_body = wgl_script[
                                sync_start:sync_end
                            ]
                            item_start = sync_body.find(
                                "if WGL_ITEM_ACTIVE then"
                            )
                            item_end = sync_body.find(
                                "return",
                                item_start + 1,
                            )
                            item_branch = (
                                sync_body[item_start:item_end]
                                if item_start >= 0 and item_end >= 0
                                else ""
                            )
                            if not item_branch or "'A113'" in item_branch:
                                failures.append(
                                    f"{name}: item-mode Warglaive sync "
                                    "must keep A113 item ownership"
                                )
                        drop_guard = (
                            "if not WGL_ITEM_ACTIVE and "
                            "GetTriggerEventId() == "
                            "EVENT_PLAYER_UNIT_DROP_ITEM"
                        )
                        if drop_guard not in wgl_script:
                            failures.append(
                                f"{name}: Warglaive drop cleanup "
                                "bypasses item ownership"
                            )
                    for token in (() if lua_data else (
                        "function WGL_ShowTimedEffect takes",
                        "StormfallRed.mdx",
                        'AddSpecialEffectTarget("Abilities\\\\Spells\\\\Human\\\\ValiantCharge\\\\ValiantCharge.mdl", caster, "origin")',
                        "SaveEffectHandle(WGL_CHARGE_HT, timerId, 9, chargeEffect)",
                        "DestroyEffect(chargeEffect)",
                        "DemonBoltImpactSilent.mdx",
                        "real WGL_CHARGE_BASE_DISTANCE = 200.0",
                        "real WGL_CHARGE_AGI_MULT = 10.0",
                        "real WGL_CHARGE_MAX_DISTANCE = 3000.0",
                        "set chargeDistance = RMinBJ("
                        "WGL_CHARGE_MAX_DISTANCE, RMaxBJ("
                        "WGL_CHARGE_MIN_DISTANCE, "
                        "WGL_CHARGE_BASE_DISTANCE + "
                        "I2R(GetHeroAgi(caster, true)) * WGL_CHARGE_AGI_MULT))",
                        "real WGL_CHARGE_STEP = 50.0",
                        "real WGL_CHARGE_INTERVAL = 0.05",
                        "real WGL_CHARGE_RADIUS = 150.0",
                        "real WGL_STACK_DURATION = 7.0",
                        "function WGL_OnCharge takes",
                        "function WGL_ChargeTick takes",
                        "function WGL_FinishCharge takes",
                        "function WGL_AddChargeStack takes",
                        "function WGL_StackTick takes",
                        "function WGL_OnGrowthAttack takes",
                        "call WGL_ScheduleSync(u)",
                        "call TimerStart(t, 0.05, false, function WGL_DeferredSync)",
                        "set stat = GetHeroInt(caster, true)",
                        "integer WG_PLUNDER_ENABLE = 1",
                        "BlzGetEventIsAttack()",
                        "EVENT_PLAYER_UNIT_DAMAGED",
                        "SetHeroAgi(attacker, GetHeroAgi(attacker, false) + 1, true)",
                        "integer WGL_GROWTH_CHANCE_PERCENT = 2",
                        "埃辛诺斯战刃·邪魂淬炼：敏捷 +1",
                        "BlzUnitHideAbility(u, 'A117', true)",
                        "BlzUnitHideAbility(u, 'A118', true)",
                        "UnitAddAbility(u, 'A113')",
                        "UnitRemoveAbility(u, 'A113')",
                        "BlzGetUnitAbilityCooldownRemaining(u, 'A113')",
                        "SaveReal(WGL_COOLDOWN_HT, unitId, 0, "
                        "TimerGetElapsed(WGL_COOLDOWN_CLOCK) + "
                        "cooldownRemaining)",
                        "BlzStartUnitAbilityCooldown(u, 'A113', "
                        "cooldownRemaining)",
                        "set u = GetTriggerUnit()",
                        "function WGL_CreateAfterimage takes",
                        "function WGL_BreakTreesOnPath takes",
                        "TriggerRegisterAnyUnitEventBJ(WGL_CAST_TRIGGER, "
                        "EVENT_PLAYER_UNIT_SPELL_EFFECT)",
                        "set traveled = I2R(step) * WGL_CHARGE_STEP",
                        "not IsUnitInGroup(victim, hitGroup)",
                        "call WGL_AddChargeStack(caster)",
                        "I2R(GetHeroAgi(caster, true)) * 3.0",
                        "call SetUnitPathing(caster, false)",
                        "call SetUnitPathing(caster, true)",
                        "call PauseUnit(caster, true)",
                        "call PauseUnit(caster, false)",
                        "ATTACK_TYPE_HERO, DAMAGE_TYPE_NORMAL",
                    )):
                        if token not in script:
                            failures.append(
                                f"{name}: missing Warglaive charge visual {token!r}"
                            )
                    for token in (() if lua_data else (
                        "WGL_CAST_START_TRIGGER",
                        "WGL_OnChargeStart",
                        "WGL_ChargeTrailTick",
                        "WGL_TRAIL_INTERVAL",
                        "AUbr",
                        "BUbr",
                        "chr2",
                        "BatteringRam.mdl",
                        "SetPlayerAbilityAvailable(GetOwningPlayer(u), "
                        "'A117'",
                        "SetPlayerAbilityAvailable(GetOwningPlayer(u), "
                        "'A118'",
                        "GetManipulatingUnit()",
                        "BlzUnitDisableAbility(u, 'A113'",
                        "BlzUnitHideAbility(u, 'A113'",
                    )):
                        if token in wgl_script:
                            failures.append(
                                f"{name}: obsolete native charge token {token!r}"
                            )
                    if not lua_data:
                        for token in (
                            "LoadBoolean(WGL_SKILL_GRANT_HT, unitId, 0)",
                            "RemoveSavedBoolean(WGL_SKILL_GRANT_HT, "
                            "unitId, 0)",
                        ):
                            if token not in wgl_script:
                                failures.append(
                                    f"{name}: Warglaive manual/equipment "
                                    f"ownership token is missing {token!r}"
                                )
                        for token in (
                            "if not sealedCharge and not "
                            "WGL_HasFullWarglaive(caster)",
                            "if fullOrder and not "
                            "WGL_HasFullWarglaive(caster)",
                        ):
                            if token in wgl_script:
                                failures.append(
                                    f"{name}: manual A113 still requires "
                                    f"I106 ownership ({token!r})"
                                )
                    for token in (() if lua_data else (
                        "function FR_OnSoulDeath takes",
                        "GetKillingUnit()",
                        "real FR_SOUL_NORMAL_CHANCE = 0.05",
                        "real FR_SOUL_HERO_CHANCE = 0.50",
                        "SetHeroStr(source",
                        "霜之哀伤·噬魂：力量 +1",
                        "function WG_IsFingerSoulEligible takes",
                        "function WG_FingerSoulChance takes",
                        "WG_HAND_SOUL_GAIN > 0",
                        "WG_HAND_SOUL_MIN_LEVEL",
                        "WG_HAND_SOUL_MIN_HP",
                        "GetWidgetLife(target) > 0.405",
                        "UnitDamageTarget(caster, target, dmg, true, false, "
                        "ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL",
                        "SetHeroInt(caster",
                        "魔神之握·夺魂：智力 +1",
                        "UnitAddAbility(u, FR_SPELL_ID)",
                        "UnitRemoveAbility(u, FR_SPELL_ID)",
                        "BlzGetUnitAbilityCooldownRemaining(u, FR_SPELL_ID)",
                        "FreezingBreathTargetArt.mdl",
                        "function FR_CreateFreezeFx takes",
                        "SaveEffectHandle(fr_freeze_table, unitKey, 1, fx)",
                        "function FR_DestroyFreezeFx takes",
                        "DestroyEffect(fx)",
                        "call FR_FreezeUnit(target, freeze_duration)",
                        "if FR_IsInvulnerable(target) then",
                        "BlzIsUnitInvulnerable(u)",
                        "EVENT_PLAYER_UNIT_SPELL_EFFECT",
                        'SetUnitAnimation(caster, "stand")',
                        "function FR_OnStompCast takes",
                        'FR_ShowTimedEffect("war3campImported\\\\IceStompRaised.mdx"',
                        "call TriggerSleepAction(0.05)",
                        "set bonus = 100.0 + ",
                        "function FR_OnHeroRevive takes",
                        "BlzUnitDisableAbility(u, FR_SPELL_ID, false, false)",
                        "function WG_IsExclusiveArtifact takes",
                        "function WG_HasOtherExclusiveArtifact takes",
                        "function WG_UnitCarriesItem takes",
                        "function WG_EnforceArtifactExclusivity takes",
                        "function WG_OnArtifactPickup takes",
                        "TriggerAddAction(t, function WG_OnArtifactPickup)",
                        "function IB_IsExclusiveArtifact takes",
                        "function IB_HasExclusiveArtifact takes",
                        "if IB_IsExclusiveArtifact(itemId) and IB_HasExclusiveArtifact(u) then",
                    )):
                        if token not in script:
                            failures.append(
                                f"{name}: missing soul-steal token {token!r}"
                            )
                    legacy_finger_lifecycle = (
                        "UnitAddAbility(u, WG_FINGER_ABILITY)" in script
                        and "BlzGetUnitAbilityCooldownRemaining"
                        "(u, WG_FINGER_ABILITY)" in script
                    )
                    sealed_finger_lifecycle = all(
                        token in script
                        for token in (
                            "set abilityId = WG_FingerAbilityFor(u)",
                            "call UnitAddAbility(u, abilityId)",
                            "call UnitRemoveAbility(u, abilityId)",
                            "BlzGetUnitAbilityCooldownRemaining(u, abilityId)",
                        )
                    )
                    if not (
                        legacy_finger_lifecycle
                        or sealed_finger_lifecycle
                    ):
                        failures.append(
                            f"{name}: missing variable-backed Death Finger "
                            "ability ownership/cooldown lifecycle"
                        )
                    if (
                        not lua_data
                        and "function ALAS_StartupMessage takes" not in script
                    ):
                        failures.append(f"{name}: missing unified startup message")
                    if (
                        not lua_data
                        and "BlzUnitDisableAbility(caster, FR_SPELL_ID, true, false)"
                        in script
                    ):
                        failures.append(
                            f"{name}: Frost Stomp can disable its own cast path"
                        )
                    for obsolete in (
                        "已加载 (wing/mount)",
                        "m.j 已执行",
                        "[霜之哀伤]|r 已加载",
                    ):
                        if obsolete in script:
                            failures.append(
                                f"{name}: obsolete startup message {obsolete!r}"
                            )
                    all_item_fields = object_fields(
                        chapter.read_file("war3map.w3t"),
                        False,
                        name + ".w3t.all-fields",
                    )
                    failures.extend(
                        wing_copy_failures(all_item_fields, wing_ids)
                    )
                    if item_active:
                        if "BlzUnitItemInEquipmentSlot" not in script:
                            failures.append(
                                f"{name}: missing loadout ownership checks"
                            )
                        for item_id in (
                            hand_item,
                            frostmourne_item,
                            warglaive_item,
                        ):
                            fields = all_item_fields.get(item_id, {})
                            if (
                                fields.get("icla") != "Equipment"
                                or fields.get("iequ") != "Trinket"
                                or fields.get("iusa") != "0"
                            ):
                                failures.append(
                                    f"{name}: {item_id} is not an "
                                    "Equipment/Trinket item"
                                )
                    if "|cffff8c00神器|r" not in (
                        all_item_fields.get(hand_item, {}).get("utub", "")
                    ):
                        failures.append(
                            f"{name}: {hand_item} tooltip lacks unified header"
                        )
                    if not all_item_fields.get(hand_item, {}).get(
                        "unam", ""
                    ).startswith("|cffff8c00"):
                        failures.append(
                            f"{name}: {hand_item} name is not orange"
                        )
                    hand_tooltip = all_item_fields.get(hand_item, {}).get(
                        "utub", ""
                    )
                    failures.extend(artifact_copy_failures(
                        hand_tooltip,
                        ("重击", "掠夺", "夺魂"),
                        "魔神留下",
                        f"{name}: {hand_item}",
                    ))
                    if "智力×25" in hand_tooltip or "冷却" in hand_tooltip:
                        failures.append(
                            f"{name}: {hand_item} still duplicates active details"
                        )
                    if not all(
                        token in hand_tooltip
                        for token in (
                            "夺魂", "永久+1智力", "掠夺", "重击",
                        )
                    ):
                        failures.append(
                            f"{name}: {hand_item} soul text is missing"
                        )
                    if "W091" not in all_item_fields.get(
                        hand_item, {}
                    ).get("iabi", ""):
                        failures.append(
                            f"{name}: {hand_item} universal Bash is not attached"
                        )
                    hand_iabi = all_item_fields.get(
                        hand_item, {}
                    ).get("iabi", "")
                    if item_active:
                        if hand_finger not in hand_iabi:
                            failures.append(
                                f"{name}: {hand_item} does not own "
                                f"active {hand_finger}"
                            )
                    elif hand_finger in hand_iabi:
                        failures.append(
                            f"{name}: {hand_item} still owns active "
                            f"{hand_finger}"
                        )
                    if all_item_fields.get(hand_item, {}).get("iusa") != "0":
                        failures.append(
                            f"{name}: {hand_item} is still marked usable"
                        )
                    hand_icid = all_item_fields.get(
                        hand_item, {}
                    ).get("icid", "")
                    if item_active and hand_icid != hand_finger:
                        failures.append(
                            f"{name}: {hand_item}.icid is not "
                            f"{hand_finger}"
                        )
                    elif not item_active and hand_icid:
                        failures.append(
                            f"{name}: {hand_item} still owns an item cooldown"
                        )
                    hand_finger_fields = all_ability_fields.get(
                        hand_finger, {}
                    )
                    if hand_finger_fields.get("aite") != (
                        "1" if item_active else "0"
                    ):
                        failures.append(
                            f"{name}: {hand_finger} is not a hero ability"
                        )
                    expected_finger_hotkey = (
                        ARTIFACT_HOTKEYS.configured_hotkeys()["A100"]
                    )
                    if (
                        hand_finger_fields.get("ahky")
                        != expected_finger_hotkey
                    ):
                        failures.append(
                            f"{name}: {hand_finger} hotkey is "
                            f"{hand_finger_fields.get('ahky')!r}, "
                            f"expected {expected_finger_hotkey!r}"
                        )
                    for icon_field in ("aart", "arar"):
                        if hand_finger_fields.get(icon_field) != (
                            r"ReplaceableTextures\CommandButtons\BTNCorpseExplode.blp"
                        ):
                            failures.append(
                                f"{name}: {hand_finger}.{icon_field} "
                                "is not the original Death Finger icon"
                            )
                    hand_skill_tooltip = hand_finger_fields.get("aub1", "")
                    if "智力×25" not in hand_skill_tooltip:
                        failures.append(
                            f"{name}: {hand_finger} skill text is not updated"
                        )
                    if any(
                        token in hand_skill_tooltip
                        for token in ("冷却", "耗魔", "魔法消耗")
                    ):
                        failures.append(
                            f"{name}: {hand_finger} skill text repeats UI costs"
                        )
                    bash_fields = all_ability_fields.get("W091", {})
                    try:
                        if abs(float(bash_fields.get("Hbh1", "nan")) - 20.0) > 0.0001:
                            failures.append(f"{name}: W091 chance is not 20%")
                        if abs(float(bash_fields.get("Hbh3", "nan")) - 600.0) > 0.0001:
                            failures.append(f"{name}: W091 damage is not 600")
                    except (TypeError, ValueError):
                        failures.append(f"{name}: W091 numeric fields are invalid")
                    if "|cffff8c00神器|r" not in (
                        all_item_fields.get(
                            frostmourne_item, {}
                        ).get("utub", "")
                    ):
                        failures.append(
                            f"{name}: {frostmourne_item} tooltip lacks "
                            "unified header"
                        )
                    frost_tooltip = all_item_fields.get(
                        frostmourne_item, {}
                    ).get("utub", "")
                    failures.extend(artifact_copy_failures(
                        frost_tooltip,
                        ("霜冻新星", "噬魂"),
                        "巫妖王的低语",
                        f"{name}: {frostmourne_item}",
                    ))
                    if any(
                        token in frost_tooltip
                        for token in (
                            "100+4×力量", "消耗 100 魔法",
                            "耗魔 100", "冷却 10 秒",
                        )
                    ):
                        failures.append(
                            f"{name}: {frostmourne_item} still duplicates "
                            "active details"
                        )
                    frost_iabi = all_item_fields.get(
                        frostmourne_item, {}
                    ).get("iabi", "")
                    if item_active:
                        if "A105" not in frost_iabi:
                            failures.append(
                                f"{name}: {frostmourne_item} does not own A105"
                            )
                    elif "A105" in frost_iabi:
                        failures.append(
                            f"{name}: {frostmourne_item} still owns A105"
                        )
                    if all_item_fields.get(
                        frostmourne_item, {}
                    ).get("iusa") != "0":
                        failures.append(
                            f"{name}: {frostmourne_item} is still marked usable"
                        )
                    frost_icid = all_item_fields.get(
                        frostmourne_item, {}
                    ).get("icid", "")
                    if item_active and frost_icid != "A105":
                        failures.append(
                            f"{name}: {frostmourne_item}.icid is not A105"
                        )
                    elif not item_active and frost_icid:
                        failures.append(
                            f"{name}: {frostmourne_item} still owns an item cooldown"
                        )
                    frost_active_fields = all_ability_fields.get("A105", {})
                    if ability_origins.get("A105") != "AOws":
                        failures.append(
                            f"{name}: A105 must use the non-Channel War Stomp base"
                        )
                    if frost_active_fields.get("aite") != (
                        "1" if item_active else "0"
                    ):
                        failures.append(f"{name}: A105 is not a hero ability")
                    expected_frost_hotkey = (
                        ARTIFACT_HOTKEYS.configured_hotkeys()["A105"]
                    )
                    if (
                        frost_active_fields.get("ahky")
                        != expected_frost_hotkey
                    ):
                        failures.append(
                            f"{name}: A105 hotkey is "
                            f"{frost_active_fields.get('ahky')!r}, "
                            f"expected {expected_frost_hotkey!r}"
                        )
                    if frost_active_fields.get("aord") != "froststomp":
                        failures.append(
                            f"{name}: A105 Profile order is not froststomp"
                        )
                    for channel_field in (
                        "Ncl1",
                        "Ncl2",
                        "Ncl3",
                        "Ncl4",
                        "Ncl5",
                        "Ncl6",
                    ):
                        if channel_field in frost_active_fields:
                            failures.append(
                                f"{name}: A105 still contains "
                                f"{channel_field}"
                            )
                    for native_field, expected in (
                        ("Wrs1", "0"),
                        ("adur", "0"),
                        ("ahdu", "0"),
                        ("abuf", ""),
                    ):
                        actual = frost_active_fields.get(native_field)
                        if (
                            expected == "0"
                            and actual not in ("0", "0.0")
                        ) or (
                            expected == "" and actual != ""
                        ):
                            failures.append(
                                f"{name}: A105 {native_field}="
                                f"{actual!r}, expected {expected!r}"
                            )
                    if frost_active_fields.get("acat") != "":
                        failures.append(
                            f"{name}: A105 still has a native cast effect"
                        )
                    frost_skill_tooltip = frost_active_fields.get("aub1", "")
                    for required in (
                        "消耗当前生命20%", "100+4×力量",
                        "核心0～300", "中环300～550", "外环550～750",
                        "同时附加冰缓60%，共持续9秒",
                        "空中单位不冰冻，但仍受伤害和减速",
                    ):
                        if required not in frost_skill_tooltip:
                            failures.append(
                                f"{name}: A105 skill text lacks {required!r}"
                            )
                    if "地面与空中" in frost_skill_tooltip:
                        failures.append(
                            f"{name}: A105 skill text still targets air units"
                        )
                    if (
                        "if IsUnitType(target, UNIT_TYPE_FLYING) then"
                        not in script
                    ):
                        failures.append(
                            f"{name}: Frost Stomp does not separate air slows"
                        )
                    common_frost_tokens = (
                        "GetWidgetLife(u) <= 0.405",
                        "not IsUnitType(u, UNIT_TYPE_DEAD)",
                    )
                    if lua_data:
                        frost_control_tokens = (
                            "function FR_IsAliveTarget(u)",
                            "function FR_ApplySlow(owner, target, level)",
                            "FR_ApplySlow(GetOwningPlayer(caster), target, "
                            "slowLevel)",
                            "FR_FreezeUnit(target, freeze_duration)",
                            "function FR_OnFrozenDeath()",
                            "PauseUnit(u, false)",
                            "SetUnitTimeScale(u, 1.0)",
                            "FR_RING_CORE_RADIUS = 300.0",
                            "FR_RING_MID_RADIUS = 550.0",
                            "FR_FREEZE_CORE = 6.0",
                            "FR_FREEZE_MID = 4.0",
                            "FR_FREEZE_OUTER = 2.0",
                        ) + common_frost_tokens
                    else:
                        frost_control_tokens = (
                            "function FR_IsAliveTarget takes",
                            "function FR_ApplySlow takes",
                            "call FR_ApplySlow(GetOwningPlayer(caster), "
                            "target, slowLevel)",
                            "call FR_FreezeUnit(target, freeze_duration)",
                            "function FR_OnFrozenDeath takes",
                            "call PauseUnit(u, false)",
                            "call SetUnitTimeScale(u, 1.0)",
                            "real FR_RING_CORE_RADIUS = 300.0",
                            "real FR_RING_MID_RADIUS = 550.0",
                            "real FR_FREEZE_CORE = 6.0",
                            "real FR_FREEZE_MID = 4.0",
                            "real FR_FREEZE_OUTER = 2.0",
                        ) + common_frost_tokens
                    for token in frost_control_tokens:
                        if token not in script:
                            failures.append(
                                f"{name}: missing Frost control token {token}"
                            )
                    if ability_origins.get("A171") != "Aslo":
                        failures.append(
                            f"{name}: A171 must use the native Slow base"
                        )
                    slow_buffs = level_values(
                        ability_entries,
                        "A171",
                        "abuf",
                    )
                    slow_core_buff = slow_buffs.get(3, "")
                    if isinstance(slow_core_buff, bytes):
                        slow_core_buff = slow_core_buff.decode(
                            "utf-8",
                            "replace",
                        )
                    if slow_core_buff != "Bfro":
                        failures.append(
                            f"{name}: A171 must use the Frost Nova buff"
                        )
                    try:
                        slow_core_values = level_values(
                            ability_entries,
                            "A171",
                            "Slo1",
                        )
                        slow_core_durations = level_values(
                            ability_entries,
                            "A171",
                            "adur",
                        )
                        if abs(
                            float(slow_core_values.get(3, "nan")) - 0.4
                        ) > 0.0001:
                            failures.append(
                                f"{name}: A171 core slow is not 60%"
                            )
                        if abs(
                            float(
                                slow_core_durations.get(3, "nan")
                            ) - 9.0
                        ) > 0.0001:
                            failures.append(
                                f"{name}: A171 core slow is not 9 seconds"
                            )
                    except (TypeError, ValueError):
                        failures.append(
                            f"{name}: A171 slow fields are invalid"
                        )
                    if any(
                        token in frost_skill_tooltip
                        for token in (
                            "冰封践踏。", "消耗 100 魔法",
                            "耗魔 100", "冷却 10 秒",
                        )
                    ):
                        failures.append(
                            f"{name}: A105 skill text repeats title or UI costs"
                        )
                    if not all(
                        token in frost_tooltip
                        for token in ("噬魂", "5%", "50%")
                    ):
                        failures.append(
                            f"{name}: {frostmourne_item} soul text is missing"
                        )
                    buff_fields = object_fields(
                        chapter.read_file("war3map.w3h"),
                        False,
                        name + ".w3h.fields",
                    )
                    expected_buffs = {
                        hand_buff,
                        *wing_aura_ids.values(),
                        brilliance_buff,
                        charge_buff,
                    }
                    for buff_id in expected_buffs:
                        if buff_id not in buff_fields:
                            failures.append(
                                f"{name}: missing status buff {buff_id}"
                            )
                    buff_pairs = [
                        (hand_aura, hand_buff),
                        *wing_aura_ids.items(),
                        ("A118", charge_buff),
                    ]
                    for ability_id, buff_id in buff_pairs:
                        actual = all_ability_fields.get(
                            ability_id, {}
                        ).get("abuf")
                        if actual != buff_id:
                            failures.append(
                                f"{name}: {ability_id}.abuf={actual!r}"
                            )
                    if ability_origins.get("A117") != "AIat":
                        failures.append(
                            f"{name}: A117 base is "
                            f"{ability_origins.get('A117')!r}, expected AIat"
                        )
                    if all_ability_fields.get("A117", {}).get("ahky"):
                        failures.append(
                            f"{name}: A117 exposes a duplicate command-card hotkey"
                        )
                    if all_ability_fields.get("A117", {}).get("aite") != "1":
                        failures.append(
                            f"{name}: A117 is not a green attack bonus"
                        )
                    attack_levels = level_values(
                        ability_entries, "A117", "Iatt"
                    )
                    for level in range(1, 21):
                        actual = attack_levels.get(level)
                        try:
                            value = int(float(actual))
                        except (TypeError, ValueError):
                            value = -1
                        if value != level * 15:
                            failures.append(
                                f"{name}: A117 level {level} attack bonus "
                                f"is {actual!r}, expected {level * 15}"
                            )
                    if ability_origins.get("A118") != "AOae":
                        failures.append(
                            f"{name}: A118 base is "
                            f"{ability_origins.get('A118')!r}, expected AOae"
                        )
                    if all_ability_fields.get("A118", {}).get("ahky"):
                        failures.append(
                            f"{name}: A118 exposes a duplicate command-card hotkey"
                        )
                    status_fields = all_ability_fields.get("A118", {})
                    for field, expected in (
                        ("Oae1", 0.0),
                        ("Oae2", 0.0),
                    ):
                        try:
                            actual = float(status_fields.get(field, "nan"))
                        except ValueError:
                            actual = float("nan")
                        if abs(actual - expected) > 0.0001:
                            failures.append(
                                f"{name}: A118.{field} adds an unwanted "
                                f"aura effect ({actual!r})"
                            )
                    expected_buff_icons = {
                        wing_aura_ids[wing_aura_ability_ids["aura_unholy"]]:
                        "CommandButtons\\BTNUnholyAura.blp",
                        wing_aura_ids[wing_aura_ability_ids["aura_vamp"]]:
                        "CommandButtons\\BTNVampiricAura.blp",
                        wing_aura_ids[wing_aura_ability_ids["aura_command"]]:
                        "CommandButtons\\BTNGnollCommandAura.blp",
                        wing_aura_ids[wing_aura_ability_ids["aura_endur"]]:
                        "CommandButtons\\BTNCommand.blp",
                        charge_buff:
                        "CommandButtons\\BTNGarrekCharge.blp",
                    }
                    brilliance_visual_key = wing_aura_ability_ids.get(
                        "aura_brill_visual"
                    )
                    if brilliance_visual_key:
                        expected_buff_icons[
                            wing_aura_ids[brilliance_visual_key]
                        ] = "CommandButtons\\BTNBrilliance.blp"
                    for buff_id, suffix in expected_buff_icons.items():
                        actual = buff_fields.get(buff_id, {}).get("fart", "")
                        if not actual.endswith(suffix):
                            failures.append(
                                f"{name}: {buff_id}.fart={actual!r}"
                            )
                    buff_origins = {
                        new.replace("\0", ""): old.replace("\0", "")
                        for _table, old, new, _mods in object_entries(
                            chapter.read_file("war3map.w3h"),
                            False,
                            name + ".w3h.origins",
                        )
                        if new.replace("\0", "")
                    }
                    if buff_origins.get(charge_buff) != "BHab":
                        failures.append(
                            f"{name}: {charge_buff} base is "
                            f"{buff_origins.get(charge_buff)!r}, "
                            "expected BHab"
                        )
                    for buff_id in ("BUbr",):
                        if buff_id in buff_origins:
                            failures.append(
                                f"{name}: forbidden custom native buff "
                                f"override {buff_id}"
                            )
                    if buff_fields.get(charge_buff, {}).get("fnam") != "雷霆冲锋":
                        failures.append(
                            f"{name}: {charge_buff} name is not 雷霆冲锋"
                        )
                    for required in ("埃辛诺斯战刃", "+15", "20", "7"):
                        if required not in buff_fields.get(charge_buff, {}).get(
                            "fube", ""
                        ):
                            failures.append(
                                f"{name}: B64B description lacks {required}"
                            )
                    if item_fields.get("unam") != (
                        "|cffff8c00埃辛诺斯战刃|r"
                    ):
                        failures.append(
                            f"{name}: I106 name is not orange"
                        )
                    tooltip = item_fields.get("utub", "")
                    description = item_fields.get("ides", "")
                    if (
                        "攻击速度+100%" not in description
                        or "邪刃裁决" not in description
                        or "邪焰裂波" not in description
                    ):
                        failures.append(
                            f"{name}: I106 description is not the managed tooltip"
                        )
                    if any(
                        token in description
                        for token in ("顺劈", "圣光", "圣殿", "神圣", "高阶圣殿")
                    ):
                        failures.append(
                            f"{name}: I106 description retains old cleave/temple text"
                        )
                    failures.extend(artifact_copy_failures(
                        tooltip,
                        ("邪刃裁决", "邪魂淬炼"),
                        "这是卡多雷",
                        f"{name}: I106",
                    ))
                    if not all(
                        token in tooltip
                        for token in (
                            "\u795e\u5668",
                            "\u90aa\u5203\u88c1\u51b3",
                            "邪焰裂波",
                            "30%",
                            "45%",
                            "敏捷100%",
                            "100\u70b9\u57fa\u7840\u4f24\u5bb3",
                        )
                    ):
                        failures.append(
                            f"{name}: I106 tooltip lacks the judgment effect"
                        )
                    if any(
                        token in tooltip
                        for token in ("顺劈", "圣光", "圣殿", "神圣", "高阶圣殿")
                    ):
                        failures.append(
                            f"{name}: I106 tooltip still uses old cleave/temple text"
                        )
                    if "|cffff8c00神器|r" not in tooltip:
                        pass
                    if any(
                        token in tooltip
                        for token in (
                            "消耗 70 魔法", "耗魔 70", "冷却 16 秒",
                        )
                    ):
                        failures.append(
                            f"{name}: I106 still duplicates active costs"
                        )
                    if "主手武器" in tooltip:
                        failures.append(f"{name}: I106 still claims main-hand weapon")
                    if "+15敏捷" not in tooltip:
                        failures.append(f"{name}: I106 agility is not 15")
                    if "攻击速度+100%" not in tooltip:
                        failures.append(
                            f"{name}: I106 attack speed is not +100%"
                        )
                    for required in (
                        "2%概率永久提升1点敏捷",
                    ):
                        if required not in tooltip:
                            failures.append(
                                f"{name}: I106 growth lacks {required!r}"
                            )
                    if "不设上限" in tooltip:
                        failures.append(
                            f"{name}: I106 growth still says no upper limit"
                        )
                    if ability_origins.get("A112") != "AHTj":
                        failures.append(
                            f"{name}: A112 must use the native Aoas base"
                        )
                    a112_fields = all_ability_fields.get("A112", {})
                    expected_a112 = {
                        "opp1": "A114",
                        "oap1": "30",
                        "oap2": "45",
                        "oap3": "30",
                        "oap4": "45",
                        "aite": "1",
                    }
                    for field, expected in expected_a112.items():
                        actual = a112_fields.get(field)
                        if actual != expected:
                            failures.append(
                                f"{name}: A112.{field}={actual!r}, "
                                f"expected {expected!r}"
                            )
                    if ability_origins.get("A114") != "AHTs":
                        failures.append(
                            f"{name}: A114 must be an exact AHTs clone"
                        )
                    a114_fields = all_ability_fields.get("A114", {})
                    try:
                        a114_damage = float(a114_fields.get("Osh1", -1.0))
                    except (TypeError, ValueError):
                        a114_damage = -1.0
                    if abs(a114_damage) > 0.0001:
                        failures.append(
                            f"{name}: A114.Osh1={a114_damage!r}, "
                            "expected 0; base damage is scripted"
                        )
                    a114_gameplay_overrides = {
                        field
                        for field in a114_fields
                        if field in {
                            "Osh2", "Osh3", "Osh4",
                            "aare", "aran", "acdn", "amcs",
                            "aani", "atar", "aite", "aher",
                        }
                    }
                    if a114_gameplay_overrides:
                        failures.append(
                            f"{name}: A114 overrides gameplay fields "
                            f"{sorted(a114_gameplay_overrides)}"
                        )
                    if "AHTj" in ability_origins:
                        failures.append(
                            f"{name}: native AHTj must not be overridden"
                        )
                    if "AHTs" in ability_origins:
                        failures.append(
                            f"{name}: native AHTs must not be overridden"
                        )
                    judgment_fields = all_ability_fields.get("AHTj", {})
                    if judgment_fields and judgment_fields.get("opp1") != "AHTs":
                        failures.append(
                            f"{name}: AHTj does not trigger AHTs"
                        )
                    judgment_mods = next(
                        (
                            entry[3] for entry in ability_entries
                            if entry[2].replace("\0", "") == "AHTj"
                        ),
                        (),
                    )
                    chance_columns = {
                        mod[0]: mod[3]
                        for mod in judgment_mods
                        if mod[0] in (
                            "oap1", "oap2", "oap3", "oap4"
                        )
                    }
                    if judgment_mods and chance_columns != {
                        "oap1": 4,
                        "oap2": 5,
                        "oap3": 6,
                        "oap4": 7,
                    }:
                        failures.append(
                            f"{name}: AHTj trigger-chance columns mismatch"
                        )
                    if judgment_fields and judgment_fields.get("alev") != "1":
                        failures.append(
                            f"{name}: AHTj level count is not 1"
                        )
                    if (
                        all_ability_fields.get("AHTs", {})
                        and all_ability_fields.get("AHTs", {}).get("alev") != "1"
                    ):
                        failures.append(
                            f"{name}: AHTs level count is not 1"
                        )
                    if "AHTj" in ability_origins and "AHTs" in ability_origins:
                        try:
                            chance_fields = {
                                field: level_values(
                                    ability_entries, "AHTj", field
                                )
                                for field in (
                                    "oap1", "oap2", "oap3", "oap4"
                                )
                            }
                            damage_levels = level_values(
                                ability_entries, "AHTs", "Osh1"
                            )
                            if (
                                any(
                                    set(values) != {1}
                                    or float(values[1]) != 100.0
                                    for values in chance_fields.values()
                                )
                                or judgment_fields.get("opp3") != "1"
                                or float(damage_levels[1]) != 100.0
                            ):
                                failures.append(
                                    f"{name}: judgment one-level "
                                    "contract mismatch"
                                )
                        except (KeyError, TypeError, ValueError):
                            failures.append(
                                f"{name}: judgment level tables are incomplete"
                            )
                    for ident in ("AHTj", "AHTs"):
                        fields = all_ability_fields.get(ident, {})
                        for field in ("anam", "atp1", "aub1"):
                            value = fields.get(field, "")
                            if any(
                                token in value
                                for token in (
                                    "圣光", "圣殿", "神圣", "高阶圣殿"
                                )
                            ):
                                failures.append(
                                    f"{name}: {ident}.{field} still mentions temple text"
                                )
                    if "A119" in ability_origins:
                        failures.append(
                            f"{name}: obsolete native growth ability A119 remains"
                        )
                    for field in ("aart", "arar"):
                        if ability_fields.get(field) != CHARGE_ICON:
                            failures.append(
                                f"{name}: A113.{field}="
                                f"{ability_fields.get(field)!r}"
                            )
                    if "3×敏捷" not in ability_fields.get("aub1", ""):
                        failures.append(f"{name}: A113 is not 3x agility")
                    if any(
                        token in ability_fields.get("aub1", "")
                        for token in (
                            "消耗 70 魔法", "耗魔 70", "冷却 16 秒",
                        )
                    ):
                        failures.append(
                            f"{name}: A113 skill text repeats UI costs"
                        )
                    try:
                        agility = int(
                            float(all_ability_fields["A110"]["Iagi"])
                        )
                        if agility != 15:
                            failures.append(f"{name}: A110 agility={agility}")
                        speed_levels = level_values(
                            ability_entries, "A111", "Isx1"
                        )
                        if len(speed_levels) != 1:
                            failures.append(
                                f"{name}: A111 has {len(speed_levels)} "
                                "attack-speed levels"
                            )
                        elif abs(float(speed_levels[1]) - 1.0) > 0.0001:
                            failures.append(
                                f"{name}: A111 attack speed is "
                                f"{speed_levels[1]}, expected 1.0"
                            )
                        if all_ability_fields["A111"].get("alev") != "1":
                            failures.append(
                                f"{name}: A111.alev is not 1"
                            )
                        if "攻击速度+100%" not in all_ability_fields["A111"].get(
                            "aub1", ""
                        ):
                            failures.append(
                                f"{name}: A111 lacks +100% attack speed text"
                            )
                    except (KeyError, TypeError, ValueError) as exc:
                        failures.append(
                            f"{name}: numeric Warglaive stats invalid: {exc}"
                        )
                    stormfall = layered_asset(
                        outer,
                        chapter,
                        "StormfallRed.mdx",
                    ) or b""
                    if b"EVTS" in stormfall:
                        failures.append(
                            f"{name}: StormfallRed.mdx still has sound events"
                        )
                    silent_impact = layered_asset(
                        outer,
                        chapter,
                        "war3campImported\\DemonBoltImpactSilent.mdx",
                    ) or b""
                    if b"EVTS" in silent_impact:
                        failures.append(
                            f"{name}: DemonBoltImpactSilent still has sound events"
                        )
                    if (
                        not silent_impact.startswith(b"MDLX")
                        or int.from_bytes(
                            silent_impact[12:16], "little"
                        ) != 800
                    ):
                        failures.append(
                            f"{name}: DemonBoltImpactSilent must use "
                            "classic MDX v800"
                        )
                    for asset in ASSETS:
                        if layered_asset(outer, chapter, asset) is None:
                            failures.append(f"{name}: missing asset {asset}")
                finally:
                    chapter.close()
            finally:
                temp.unlink(missing_ok=True)
    finally:
        outer.close()

    if failures:
        print("\nFAIL")
        for failure in failures:
            print(" -", failure)
        return 1
    print("\nPASS: title, chapters, runtime entry points, objects and assets")
    print(
        "Runtime smoke test still required: itembrowser, additem, wings, "
        "wing, wginfo, Warglaive A113, Frostmourne drop/pickup."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--config")
    parser.add_argument(
        "--equipment-mode",
        choices=("command", "item"),
    )
    parser.add_argument(
        "--skip-chapter",
        action="append",
        default=[],
        help="explicit cinematic chapter that must not contain ALAS",
    )
    args = parser.parse_args()
    if args.equipment_mode:
        os.environ["ALAS_EQUIPMENT_MODE"] = args.equipment_mode
    path = args.campaign.resolve()
    if not path.is_file():
        raise SystemExit("campaign not found: " + str(path))
    return audit(
        path,
        args.config,
        {
            item.replace("\\", "/").strip("/")
            for item in args.skip_chapter
        },
    )


if __name__ == "__main__":
    raise SystemExit(main())
