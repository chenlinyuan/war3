"""Build the Lost Temple LV engineering-terminal test map.

The generated equipment follows the Knight's Javelin pattern:

    item iabi -> A0EJ (Build, Neutral) -> hero command card

The item grants "Engineering Deployment" while equipped.  That command card
ability reads the hero's Builds list and can place the four races' native
defensive towers plus the research hub.  The hub researches six native upgrades:

    R0EJ: all attack buildings' attack range +100 per level (5 levels)
    R0EK: all standard ranged units' attack range +100 per level (5 levels)
    R0EL: all attack buildings' attack speed +20% per level (20 levels)
    R0EM: all standard ranged units' attack speed +20% per level (20 levels)
    R0EN: human/orc workers' gold harvest +10 per level (9 levels)
    R0EP: all construction starts at +10% progress per level (9 levels)

Usage:
    python tools/alas-offline/build_engineering_terminal.py \
        --source "path/to/(4)LostTemple_LV.w3x" \
        --output "maps/port/losttemple_engineering_terminal/(4)LostTemple_LV.w3x"
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
PJASS = APP_DIR / "assets" / "pjass.exe"

sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import mpq_patch as MPQ  # noqa: E402
import objparse as O  # noqa: E402
import war3mpq as W  # noqa: E402
import campaign_paths as CAMP  # noqa: E402

from doctor.data.casc_wc3 import CascWC3  # noqa: E402
from doctor.data import objbin  # noqa: E402
from doctor.data.objects import GameBase  # noqa: E402


ITEM_ID = "I0EJ"
BUILD_ABILITY_ID = "A0EJ"
HUB_ID = "nbt1"
BUILD_HUB_ABILITY_ID = "A0E5"
BUILD_ITEM_ABILITY_IDS = (BUILD_ABILITY_ID,)
BUILD_TOWER_ABILITY_IDS = ("A0E6", "A0E7", "A0E8", "A0E9")
BUILDING_TECH_ID = "R0EJ"
UNIT_TECH_ID = "R0EK"
BUILDING_SPEED_TECH_ID = "R0EL"
UNIT_SPEED_TECH_ID = "R0EM"
MINING_TECH_ID = "R0EN"
CONSTRUCTION_SPEED_TECH_ID = "R0EP"
NATIVE_TOWER_IDS = ("hgtw", "owtw", "uzg1", "etrp")
BUILD_UNIT_IDS = (HUB_ID,) + NATIVE_TOWER_IDS
OBSOLETE_TOWER_IDS = ("B0EJ", "B0E2", "B0E3", "B0E4")
MANAGED_TECH_IDS = (
    BUILDING_TECH_ID,
    UNIT_TECH_ID,
    BUILDING_SPEED_TECH_ID,
    UNIT_SPEED_TECH_ID,
    MINING_TECH_ID,
    CONSTRUCTION_SPEED_TECH_ID,
)
ATTACK_SPEED_TECH_MAX_LEVEL = 20
OBSOLETE_TECH_IDS = ("R0EO",)
OBSOLETE_TREE_IDS = {
    "war3map.w3q": OBSOLETE_TECH_IDS,
}

TOWER_DEFINITIONS = (
    ("B0E2", "hgtw", "卓越警戒塔", "建造卓越警戒塔", "G", (0, 0)),
    ("B0E3", "hatw", "卓越奥术塔", "建造卓越奥术塔", "N", (1, 0)),
    ("B0E4", "hctw", "卓越火炮塔", "建造卓越火炮塔", "C", (2, 0)),
)
BUILDABLE_IDS = ",".join((HUB_ID,) + NATIVE_TOWER_IDS)

BUILD_ICON = r"ReplaceableTextures\CommandButtons\BTNBasicStruct.blp"
ITEM_ICON = BUILD_ICON
HUB_ICON = r"ReplaceableTextures\CommandButtons\BTNArcaneSanctum.blp"
HUB_PATHING_TEXTURE = r"PathTextures\12x12Simple.tga"
HUB_COLLISION_SIZE = 144.0
BUILDING_TECH_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNHumanWatchTower.blp"
)
UNIT_TECH_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNRifleman.blp"
)
ITEM_MODEL = r"Objects\InventoryItems\ItemTrinket\ItemTrinket2.mdl"

PLAYER_RACES = {"human", "orc", "undead", "nightelf"}
RANGED_WEAPON_TYPES = {
    "missile",
    "instant",
    "artillery",
    "msplash",
    "mline",
}
MARKER = "EET_Init"
GLOBAL_DECLARATIONS = (
    "\n    group EET_EQUIP_GROUP = null"
    "\n    timer EET_EQUIP_TIMER = null\n"
)
LEVEL_EXTENSIONS = {"w3a", "w3q", "w3d"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def mod(
    field_id: str,
    value: object,
    *,
    kind: int = 3,
    level: int = 0,
    column: int = 0,
) -> list[object]:
    return [field_id, kind, level, column, value]


def entry(old: str, new: str, mods: list[list[object]]) -> dict[str, object]:
    return {"old": old, "new": new, "mods": mods}


def _number(value: object) -> float:
    try:
        return float(str(value).strip())
    except ValueError:
        return 0.0


def _valid_player_row(row: dict[str, object]) -> bool:
    return (
        str(row.get("valid", "0")).strip() == "1"
        and str(row.get("hiddenineditor", "0")).strip() == "0"
    )


def select_target_units(
    units: dict[str, dict[str, object]],
) -> tuple[list[str], list[str], list[str]]:
    """Return heroes, ranged units and attack buildings from active weapons."""

    heroes: list[str] = []
    ranged: list[str] = []
    buildings: list[str] = []
    for unit_id, row in units.items():
        if not _valid_player_row(row):
            continue
        if str(row.get("race", "")).strip() not in PLAYER_RACES:
            continue
        if str(row.get("name", "")).startswith("物品"):
            continue
        is_building = str(row.get("isbldg", "0")).strip() == "1"
        enabled_weapons = int(_number(row.get("weapson", "0")))
        active_weapons = [
            (
                _number(row.get("rangen1", "0")),
                str(row.get("weaptp1", "")).strip().lower(),
            ),
            (
                _number(row.get("rangen2", "0")),
                str(row.get("weaptp2", "")).strip().lower(),
            ),
        ]
        active_weapons = [
            weapon
            for index, weapon in enumerate(active_weapons)
            if enabled_weapons & (1 << index)
        ]
        is_hero = str(row.get("heroabillist", "")).strip() not in {
            "",
            "-",
            "_",
        }
        if is_hero and not is_building:
            heroes.append(unit_id)
        if not is_building and any(
            attack_range >= 300 and weapon_type in RANGED_WEAPON_TYPES
            for attack_range, weapon_type in active_weapons
        ):
            ranged.append(unit_id)
        if is_building and any(
            attack_range > 0
            for attack_range, _weapon_type in active_weapons
        ):
            buildings.append(unit_id)
    return sorted(heroes), sorted(ranged), sorted(buildings)


def build_map_unit_table(
    game: GameBase,
    unit_data: bytes | None,
) -> dict[str, dict[str, object]]:
    """Merge a map's unit overrides into the installed-game unit table."""

    merged = {
        str(unit_id): dict(row)
        for unit_id, row in game.table("unit").items()
    }
    if not unit_data:
        return merged
    _, original, custom = parse_object_data(unit_data, "w3u")
    field_map = {
        "uabi": "abillist",
        "ubdg": "isbldg",
        "urac": "race",
        "uaen": "weapson",
        "ua1r": "rangen1",
        "ua1w": "weaptp1",
        "ua1g": "targs1",
        "ua2r": "rangen2",
        "ua2w": "weaptp2",
        "ua2g": "targs2",
        "upgr": "upgrades",
        "unam": "name",
    }
    for record in [*original, *custom]:
        old_id = str(record["old"])
        new_id = str(record["new"])
        base_row = merged.get(old_id)
        if base_row is None:
            continue
        row = dict(base_row)
        fields = _fields(record)
        for object_field, table_field in field_map.items():
            if object_field in fields:
                row[table_field] = fields[object_field]
        row["_base_id"] = old_id
        row["_is_custom"] = new_id != old_id
        merged[new_id] = row
    return merged


def select_worker_units(
    units: dict[str, dict[str, object]],
) -> list[str]:
    """Return human/orc workers that can actively harvest resources."""

    workers: list[str] = []
    for unit_id, row in units.items():
        if str(row.get("race", "")).strip() not in {"human", "orc"}:
            continue
        if str(row.get("isbldg", "0")).strip() == "1":
            continue
        abilities = {
            item.strip()
            for item in str(row.get("abillist", "")).split(",")
            if item.strip()
        }
        if "Ahar" in abilities:
            workers.append(unit_id)
    return sorted(workers)


def _clean_list(value: object) -> list[str]:
    text = str(value or "").strip()
    if text in {"", "-", "_"}:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def append_ids(value: object, additions: tuple[str, ...]) -> str:
    result = _clean_list(value)
    for ident in additions:
        if ident not in result:
            result.append(ident)
    return ",".join(result)


def remove_ids(value: object, removals: tuple[str, ...]) -> str:
    return ",".join(
        ident
        for ident in _clean_list(value)
        if ident not in removals
    )


def _custom_tower_entry(
    new_id: str,
    base_id: str,
    name: str,
    tip: str,
    hotkey: str,
    button_pos: tuple[int, int],
    base_row: dict[str, object],
) -> dict[str, object]:
    upgrades = append_ids(base_row.get("upgrades"), (BUILDING_TECH_ID,))
    return entry(
        base_id,
        new_id,
        [
            mod("unam", name),
            mod("utip", tip),
            mod(
                "utub",
                "卓越集团标准防御设施。可研究超视距防御协议强化射程。",
            ),
            mod("uhot", hotkey),
            mod("ubpx", button_pos[0], kind=O.T_INT),
            mod("ubpy", button_pos[1], kind=O.T_INT),
            mod("ugol", 0, kind=O.T_INT),
            mod("ulum", 0, kind=O.T_INT),
            mod("ubld", 5, kind=O.T_INT),
            mod("urqc", 0, kind=O.T_INT),
            mod("ureq", ""),
            mod("urac", "other"),
            mod("ubdg", 1, kind=0),
            mod("utyp", "Mechanical"),
            mod("uhhb", 1, kind=0),
            mod("upgr", upgrades),
        ],
    )


def _research_upgrade_entry(
    upgrade_id: str,
    name: str,
    tip: str,
    description: str,
    amount: float,
    icon: str,
    hotkey: str,
    button_pos: tuple[int, int],
    effect_code: str = "ratr",
    upgrade_class: str = "ranged",
    max_level: int = 1,
    modifier: float = 0.0,
    gold_base: int = 0,
    gold_mod: int = 0,
    lumber_base: int = 0,
    lumber_mod: int = 0,
    time_base: int = 1,
    time_mod: int = 0,
) -> dict[str, object]:
    mods = [
            mod("gbpx", button_pos[0], kind=O.T_INT),
            mod("gbpy", button_pos[1], kind=0),
            mod("gcls", upgrade_class),
            mod("glvl", max_level, kind=0),
            mod("gglb", gold_base, kind=0),
            mod("gglm", gold_mod, kind=0),
            mod("glmb", lumber_base, kind=0),
            mod("glmm", lumber_mod, kind=0),
            mod("gtib", time_base, kind=0),
            mod("gtim", time_mod, kind=0),
            mod("gef1", effect_code),
            mod("gba1", amount, kind=2),
            mod("gmo1", modifier, kind=2),
            mod("gco1", "-"),
            mod("ginh", 0, kind=0),
            mod("glob", 0, kind=0),
            mod("grac", "other"),
    ]
    for level in range(1, max_level + 1):
        mods.extend(
            [
                mod("greq", "", level=level),
                mod("grqc", 0, kind=0, level=level),
                mod("gnam", name, level=level),
                mod("gtp1", tip, level=level),
                mod("gub1", description, level=level),
                mod("gar1", icon, level=level),
                mod("ghk1", hotkey, level=level),
            ]
        )
    return entry("Rhra", upgrade_id, mods)


def _item_build_entry(
    ability_id: str,
    unit_ids: str | tuple[str, ...],
    name: str,
    tip: str,
    icon: str,
    hotkey: str,
    button_pos: tuple[int, int],
) -> dict[str, object]:
    if isinstance(unit_ids, str):
        unit_ids = (unit_ids,) * 4
    elif len(unit_ids) == 1:
        unit_ids = unit_ids * 4
    return entry(
        "AIbl",
        ability_id,
        [
            mod("anam", name),
            mod("atp1", name, level=1),
            mod("aub1", tip, level=1),
            mod("aart", icon),
            mod("arar", icon),
            mod("ahky", hotkey),
            mod("abpx", button_pos[0], kind=O.T_INT),
            mod("abpy", button_pos[1], kind=O.T_INT),
            mod("adur", 1.0, kind=O.T_UNREAL, level=1),
            mod("Ibl1", ",".join(unit_ids), level=1),
            mod("aite", 1, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("alev", 1, kind=O.T_INT),
        ],
    )


def build_object_files(
    game: GameBase,
    unit_table: dict[str, dict[str, object]] | None = None,
) -> tuple[dict[str, bytes], dict[str, object]]:
    units = unit_table or game.table("unit")
    heroes, ranged, attack_buildings = select_target_units(units)
    workers = select_worker_units(units)
    missing = [
        ident
        for ident, table in (
            ("etkj", game.table("item")),
            ("Aspb", game.table("ability")),
            ("AIbl", game.table("ability")),
        )
        if ident not in table
    ]
    for base_id in (HUB_ID,) + NATIVE_TOWER_IDS:
        if base_id not in units:
            missing.append(base_id)
    if missing:
        raise RuntimeError("缺少基础对象: " + ", ".join(sorted(set(missing))))

    ability = entry(
        "Aspb",
        BUILD_ABILITY_ID,
        [
            mod("anam", "工程部署"),
            mod("atp1", "工程部署", level=1),
            mod(
                "aub1",
                "部署卓越工程终端授权的防御设施与前沿工程枢纽。",
                level=1,
            ),
            mod("aart", BUILD_ICON),
            mod("ahky", "B"),
            mod("abpx", 3, kind=O.T_INT),
            mod("abpy", 2, kind=O.T_INT),
            mod("aite", 1, kind=O.T_INT),
            mod("achd", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("aord", ""),
            mod("alev", 1, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("spb1", ",".join((BUILD_HUB_ABILITY_ID,) + BUILD_TOWER_ABILITY_IDS), level=1),
            mod("spb3", 5, kind=O.T_INT, level=1),
            mod("spb4", 5, kind=O.T_INT, level=1),
            mod("spb5", "spellbook", level=1),
        ],
    )
    build_abilities = [
        _item_build_entry(
            BUILD_HUB_ABILITY_ID,
            HUB_ID,
            "建造前沿工程枢纽",
            "在目标位置建造前沿工程枢纽。",
            HUB_ICON,
            "E",
            (0, 0),
        ),
        _item_build_entry(
            BUILD_TOWER_ABILITY_IDS[0],
            NATIVE_TOWER_IDS[0],
            "建造人族警戒塔",
            "在目标位置建造人族警戒塔，1 秒完成。",
            BUILDING_TECH_ICON,
            "H",
            (1, 0),
        ),
        _item_build_entry(
            BUILD_TOWER_ABILITY_IDS[1],
            NATIVE_TOWER_IDS[1],
            "建造兽族瞭望塔",
            "在目标位置建造兽族瞭望塔，1 秒完成。",
            BUILDING_TECH_ICON,
            "O",
            (2, 0),
        ),
        _item_build_entry(
            BUILD_TOWER_ABILITY_IDS[2],
            NATIVE_TOWER_IDS[2],
            "建造亡灵幽魂之塔",
            "在目标位置建造亡灵幽魂之塔，1 秒完成。",
            BUILDING_TECH_ICON,
            "U",
            (0, 1),
        ),
        _item_build_entry(
            BUILD_TOWER_ABILITY_IDS[3],
            NATIVE_TOWER_IDS[3],
            "建造暗夜精灵守护古树",
            "在目标位置建造暗夜精灵守护古树，1 秒完成。",
            BUILDING_TECH_ICON,
            "N",
            (1, 1),
        ),
    ]
    ability = _item_build_entry(
        BUILD_ABILITY_ID,
        NATIVE_TOWER_IDS,
        "工程部署·四族防御塔",
        "选择并建造人族警戒塔、兽族瞭望塔、亡灵幽魂之塔"
        "或暗夜精灵守护古树。建造时间均为 1 秒。",
        BUILD_ICON,
        "B",
        (3, 2),
    )
    build_abilities = [
        _item_build_entry(
            BUILD_HUB_ABILITY_ID,
            (HUB_ID, HUB_ID, HUB_ID, HUB_ID),
            "工程部署·前沿工程枢纽",
            "在目标位置建造前沿工程枢纽，1 秒完成。",
            HUB_ICON,
            "E",
            (2, 2),
        ),
    ]
    ability = _item_build_entry(
        BUILD_ABILITY_ID,
        NATIVE_TOWER_IDS,
        "工程部署·四族防御塔",
        "选择并建造人族警戒塔、兽族瞭望塔、亡灵幽魂之塔"
        "或暗夜精灵守护古树。英雄建造时间均为 1 秒。",
        BUILD_ICON,
        "B",
        (2, 2),
    )
    build_abilities = [
        _item_build_entry(
            BUILD_HUB_ABILITY_ID,
            (HUB_ID, HUB_ID, HUB_ID, HUB_ID),
            "工程部署·前沿工程枢纽",
            "在目标位置建造工程枢纽，1 秒完成。",
            HUB_ICON,
            "E",
            (1, 2),
        ),
    ]
    ability = entry(
        "Aspb",
        BUILD_ABILITY_ID,
        [
            mod("anam", "工程部署"),
            mod("atp1", "工程部署", level=1),
            mod("aub1", "打开工程建造菜单。", level=1),
            mod("aart", BUILD_ICON),
            mod("arar", BUILD_ICON),
            mod("ahky", "B"),
            mod("abpx", 2, kind=O.T_INT),
            mod("abpy", 2, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("aord", ""),
            mod("alev", 1, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod(
                "spb1",
                ",".join(
                    (BUILD_HUB_ABILITY_ID,)
                    + tuple(BUILD_TOWER_ABILITY_IDS)
                ),
                level=1,
            ),
            mod("spb3", 5, kind=O.T_INT, level=1),
            mod("spb4", 5, kind=O.T_INT, level=1),
            mod("spb5", "spellbook", level=1),
        ],
    )
    build_abilities = [
        _item_build_entry(
            BUILD_HUB_ABILITY_ID,
            (HUB_ID, HUB_ID, HUB_ID, HUB_ID),
            "建造前沿工程枢纽",
            "建造前沿工程枢纽，英雄建造时间 1 秒。",
            HUB_ICON,
            "E",
            (0, 0),
        ),
        *[
            _item_build_entry(
                building_ability_id,
                unit_id,
                "建造" + unit_name,
                "建造" + unit_name + "，英雄建造时间 1 秒。",
                BUILDING_TECH_ICON,
                hotkey,
                position,
            )
            for building_ability_id, unit_id, unit_name, hotkey, position in (
                (
                    BUILD_TOWER_ABILITY_IDS[0],
                    NATIVE_TOWER_IDS[0],
                    "人族警戒塔",
                    "H",
                    (1, 0),
                ),
                (
                    BUILD_TOWER_ABILITY_IDS[1],
                    NATIVE_TOWER_IDS[1],
                    "兽族瞭望塔",
                    "O",
                    (2, 0),
                ),
                (
                    BUILD_TOWER_ABILITY_IDS[2],
                    NATIVE_TOWER_IDS[2],
                    "亡灵幽魂之塔",
                    "U",
                    (0, 1),
                ),
                (
                    BUILD_TOWER_ABILITY_IDS[3],
                    NATIVE_TOWER_IDS[3],
                    "暗夜精灵守护古树",
                    "N",
                    (1, 1),
                ),
            )
        ],
    ]
    ability = _item_build_entry(
        BUILD_ABILITY_ID,
        (HUB_ID, HUB_ID, HUB_ID, HUB_ID),
        "工程部署·前沿工程枢纽",
        "在目标位置建造前沿工程枢纽，英雄建造时间 1 秒。",
        HUB_ICON,
        "B",
        (2, 2),
    )
    build_abilities = []

    item = entry(
        "etkj",
        ITEM_ID,
        [
            mod("unam", "|cff6295E3卓越工程终端|r"),
            mod("utip", "卓越工程终端"),
            mod(
                "utub",
                "|cff6295E3卓越集团制式工程设备|r"
                "|n装备后获得技能：|cff00ccff工程部署|r。"
                "|n可建造前沿工程枢纽。",
            ),
            mod("ides", "卓越集团签发的标准拓殖工程终端。"),
            mod("iabi", BUILD_ABILITY_ID),
            mod("icid", BUILD_ABILITY_ID),
            mod("iico", ITEM_ICON),
            mod("ifil", ITEM_MODEL),
            mod("icla", "Equipment"),
            mod("iequ", "Trinket"),
            mod("ilev", 1, kind=O.T_INT),
            mod("igol", 0, kind=O.T_INT),
            mod("ilum", 0, kind=O.T_INT),
            mod("ihtp", 75, kind=O.T_INT),
            mod("iusa", 0, kind=O.T_INT),
            mod("iper", 0, kind=O.T_INT),
            mod("idro", 1, kind=O.T_INT),
            mod("ipaw", 0, kind=O.T_INT),
            mod("isel", 0, kind=O.T_INT),
        ],
    )

    hub = entry(
        HUB_ID,
        HUB_ID,
        [
            mod("unam", "|cff6295E3卓越集团·前沿工程枢纽|r"),
            mod("utip", "建造前沿工程枢纽"),
            mod(
                "utub",
                "卓越集团的前线工程与火控节点。"
                "|n可研究超视距防御协议与分布式火控协议。",
            ),
            mod("uico", HUB_ICON),
            mod(
                "umdl",
                r"buildings\human\ArcaneSanctum\ArcaneSanctum.mdx",
            ),
            mod("upat", HUB_PATHING_TEXTURE),
            mod("ucol", HUB_COLLISION_SIZE, kind=O.T_UNREAL),
            mod("uaen", 0, kind=O.T_INT),
            mod("uabi", ""),
            mod("urac", "other"),
            mod("ubdg", 1, kind=0),
            mod("utyp", "Mechanical"),
            mod("ulev", 1, kind=O.T_INT),
            mod("ustr", 0, kind=O.T_INT),
            mod("uagi", 0, kind=O.T_INT),
            mod("uint", 0, kind=O.T_INT),
            mod("uhot", "E"),
            mod("ubpx", 0, kind=O.T_INT),
            mod("ubpy", 1, kind=O.T_INT),
            mod("ugol", 0, kind=O.T_INT),
            mod("ulum", 0, kind=O.T_INT),
            mod("ubld", 1, kind=O.T_INT),
            mod("urqc", 0, kind=O.T_INT),
            mod("ureq", ""),
            mod("uupt", ""),
            mod(
                "ures",
                remove_ids(
                    append_ids(
                        units[HUB_ID].get("researches"),
                        MANAGED_TECH_IDS,
                    ),
                    OBSOLETE_TECH_IDS,
                ),
            ),
            mod("utra", ""),
        ],
    )

    custom_units = []

    building_tech = _research_upgrade_entry(
        BUILDING_TECH_ID,
        "超视距防御协议",
        "超视距防御协议",
        "将集团观瞄阵列与超远程火控解算接入全部防御设施。"
        "|n每级攻击距离 +100，最高 5 级。",
        100.0,
        BUILDING_TECH_ICON,
        "D",
        (0, 0),
        max_level=5,
        modifier=100.0,
        gold_base=100,
        gold_mod=50,
        lumber_base=75,
        lumber_mod=25,
        time_base=30,
        time_mod=10,
    )
    unit_tech = _research_upgrade_entry(
        UNIT_TECH_ID,
        "分布式火控协议",
        "分布式火控协议",
        "通过共享目标解算与协同瞄准网络重新校准远程作战单位。"
        "|n每级攻击距离 +100，最高 5 级。",
        100.0,
        UNIT_TECH_ICON,
        "F",
        (1, 0),
        max_level=5,
        modifier=100.0,
        gold_base=100,
        gold_mod=50,
        lumber_base=75,
        lumber_mod=25,
        time_base=30,
        time_mod=10,
    )
    building_speed_tech = _research_upgrade_entry(
        BUILDING_SPEED_TECH_ID,
        "建筑强化火控",
        "建筑强化火控",
        "全部攻击建筑接入高循环火控机构。"
        "|n每级攻击速度 +20%，最高 20 级。",
        0.20,
        BUILDING_TECH_ICON,
        "S",
        (2, 0),
        effect_code="rats",
        max_level=ATTACK_SPEED_TECH_MAX_LEVEL,
        modifier=0.20,
        gold_base=125,
        gold_mod=75,
        lumber_base=100,
        lumber_mod=50,
        time_base=45,
        time_mod=15,
    )
    unit_speed_tech = _research_upgrade_entry(
        UNIT_SPEED_TECH_ID,
        "分布式射速协议",
        "分布式射速协议",
        "全部远程作战单位接入协同射击网络。"
        "|n每级攻击速度 +20%，最高 20 级。",
        0.20,
        UNIT_TECH_ICON,
        "A",
        (0, 1),
        effect_code="rats",
        max_level=ATTACK_SPEED_TECH_MAX_LEVEL,
        modifier=0.20,
        gold_base=125,
        gold_mod=75,
        lumber_base=100,
        lumber_mod=50,
        time_base=45,
        time_mod=15,
    )
    mining_tech = _research_upgrade_entry(
        MINING_TECH_ID,
        "强化采金工艺",
        "强化采金工艺",
        "人族与兽族工人每级每趟额外携带 10 黄金。"
        "|n最高 9 级；无法采金的种族不受影响。",
        10.0,
        BUILDING_TECH_ICON,
        "M",
        (1, 1),
        effect_code="rmin",
        upgrade_class="_",
        max_level=9,
        modifier=10.0,
        gold_base=50,
        gold_mod=25,
        lumber_base=0,
        lumber_mod=0,
        time_base=20,
        time_mod=5,
    )
    construction_speed_tech = _research_upgrade_entry(
        CONSTRUCTION_SPEED_TECH_ID,
        "快速施工协议",
        "快速施工协议",
        "所有种族开始建造建筑时，每级直接获得 10% 初始完成度。"
        "|n最高 9 级。",
        0.0,
        BUILD_ICON,
        "C",
        (0, 2),
        effect_code="rats",
        upgrade_class="_",
        max_level=9,
        modifier=0.0,
        gold_base=125,
        gold_mod=50,
        lumber_base=100,
        lumber_mod=30,
        time_base=45,
        time_mod=10,
    )

    overrides: dict[str, list[list[object]]] = {
        HUB_ID: [list(mod_data) for mod_data in hub["mods"]]
    }

    def add_override(unit_id: str, field: str, value: object) -> None:
        overrides.setdefault(unit_id, []).append(mod(field, value))

    for unit_id in ranged:
        current = units[unit_id].get("upgrades")
        add_override(
            unit_id,
            "upgr",
            append_ids(current, (UNIT_TECH_ID, UNIT_SPEED_TECH_ID)),
        )
    for unit_id in attack_buildings:
        current = units[unit_id].get("upgrades")
        add_override(
            unit_id,
            "upgr",
            append_ids(
                current,
                (BUILDING_TECH_ID, BUILDING_SPEED_TECH_ID),
            ),
        )
    for unit_id in workers:
        current = units[unit_id].get("upgrades")
        add_override(
            unit_id,
            "upgr",
            remove_ids(
                append_ids(current, (MINING_TECH_ID,)),
                OBSOLETE_TECH_IDS,
            ),
        )
    unit_orig = [
        entry(
            str(units[unit_id].get("_base_id", unit_id)),
            unit_id,
            overrides[unit_id],
        )
        for unit_id in sorted(overrides)
    ]
    unit_custom = [
        row
        for row in unit_orig
        if bool(units[str(row["new"])].get("_is_custom", False))
    ]
    unit_orig = [
        row
        for row in unit_orig
        if not bool(units[str(row["new"])].get("_is_custom", False))
    ]

    files = {
        "war3map.w3a": O.build_bytes(
            2,
            [],
            [ability, *build_abilities],
            "w3a",
        ),
        "war3map.w3t": O.build_bytes(2, [], [item], "w3t"),
        "war3map.w3u": O.build_bytes(
            2,
            unit_orig,
            [*custom_units, *unit_custom],
            "w3u",
        ),
        "war3map.w3q": O.build_bytes(
            2,
            [],
            [
                building_tech,
                unit_tech,
                building_speed_tech,
                unit_speed_tech,
                mining_tech,
                construction_speed_tech,
            ],
            "w3q",
        ),
    }
    summary = {
        "heroes": len(heroes),
        "ranged_units": len(ranged),
        "attack_buildings": len(attack_buildings),
        "workers": len(workers),
        "unit_overrides": len(unit_orig),
        "custom_units": len(custom_units) + len(unit_custom),
        "buildable": BUILDABLE_IDS,
    }
    return files, summary


def parse_object_data(
    data: bytes,
    extension: str,
) -> tuple[int, list[dict[str, object]], list[dict[str, object]]]:
    """Parse v1-v3 object data, including Reforged item sets."""

    extension = extension.lower().lstrip(".")
    has_levels = extension in LEVEL_EXTENSIONS
    version, groups_raw, consumed = objbin.read_data(data, has_levels)
    if consumed != len(data):
        raise RuntimeError(
            "对象数据存在 %d 字节尾随内容" % (len(data) - consumed)
        )
    groups: list[list[dict[str, object]]] = []
    for group_raw in groups_raw:
        records: list[dict[str, object]] = []
        for old, new, raw_mods in group_raw:
            mods: list[list[object]] = []
            for field_id, value_type, level, column, raw_value in raw_mods:
                if value_type == 3:
                    value = raw_value.decode("utf-8", "replace")
                elif value_type == 0:
                    value = struct.unpack("<i", raw_value)[0]
                elif value_type in (1, 2):
                    value = struct.unpack("<f", raw_value)[0]
                else:
                    raise RuntimeError(
                        "未知对象字段类型 %d (%s)" % (
                            value_type,
                            field_id,
                        )
                    )
                mods.append(
                    [field_id, value_type, level, column, value]
                )
            records.append({"old": old, "new": new, "mods": mods})
        groups.append(records)
    return version, groups[0], groups[1]


def encode_object_record(
    record: dict[str, object],
    version: int,
    extension: str,
) -> bytes:
    extension = extension.lower().lstrip(".")
    has_levels = extension in LEVEL_EXTENSIONS
    out = bytearray()
    out += str(record["old"]).encode("latin-1")
    out += str(record["new"]).encode("latin-1")
    if version >= 3:
        out += struct.pack("<II", 1, 0)
    mods = record["mods"]
    out += struct.pack("<I", len(mods))
    for field_id, value_type, level, column, value in mods:
        out += str(field_id).encode("latin-1")
        out += struct.pack("<I", int(value_type))
        if has_levels:
            out += struct.pack("<II", int(level or 0), int(column or 0))
        if value_type == 3:
            out += str(value).encode("utf-8") + b"\0"
        elif value_type == 0:
            out += struct.pack("<i", int(value))
        elif value_type in (1, 2):
            out += struct.pack("<f", float(value))
        else:
            raise RuntimeError("未知对象字段类型 %d" % value_type)
        out += struct.pack("<I", 0)
    return bytes(out)


def encode_object_data(
    version: int,
    original: list[dict[str, object]],
    custom: list[dict[str, object]],
    extension: str,
) -> bytes:
    """Encode v1-v3 object data, including one v3 item set per record."""

    out = bytearray(struct.pack("<II", version, len(original)))
    out += b"".join(
        encode_object_record(record, version, extension)
        for record in original
    )
    out += struct.pack("<I", len(custom))
    out += b"".join(
        encode_object_record(record, version, extension)
        for record in custom
    )
    return bytes(out)


def _object_ids(
    parsed: tuple[
        int,
        list[dict[str, object]],
        list[dict[str, object]],
    ],
) -> set[str]:
    return {
        str(record["new"])
        for group in parsed[1:]
        for record in group
    }


def merge_object_files(
    existing: dict[str, bytes],
    fresh: dict[str, bytes],
) -> dict[str, bytes]:
    """Append this feature to existing Reforged object data."""

    all_existing_ids: set[str] = set()
    existing_parsed: dict[
        str,
        tuple[int, list[dict[str, object]], list[dict[str, object]]],
    ] = {}
    for extension, data in existing.items():
        parsed = parse_object_data(data, extension)
        existing_parsed[extension] = parsed
        all_existing_ids.update(_object_ids(parsed))

    all_fresh_ids: set[str] = set()
    fresh_parsed: dict[
        str,
        tuple[int, list[dict[str, object]], list[dict[str, object]]],
    ] = {}
    for extension, data in fresh.items():
        parsed = parse_object_data(
            data,
            extension.rsplit(".", 1)[-1],
        )
        fresh_parsed[extension] = parsed
        ids = _object_ids(parsed)
        duplicate = all_fresh_ids.intersection(ids)
        if duplicate:
            raise RuntimeError("生成对象 ID 重复: " + ", ".join(sorted(duplicate)))
        all_fresh_ids.update(ids)
    collisions = all_existing_ids.intersection(all_fresh_ids)
    if collisions:
        raise RuntimeError("生成对象 ID 与现有地图冲突: " + ", ".join(sorted(collisions)))

    merged: dict[str, bytes] = {}
    for extension, fresh_data in fresh.items():
        object_extension = extension.rsplit(".", 1)[-1]
        current = existing.get(object_extension)
        if not current:
            merged[extension] = fresh_data
            continue

        source_version, source_orig, _source_custom = existing_parsed[
            object_extension
        ]
        _fresh_version, fresh_orig, fresh_custom = fresh_parsed[extension]
        if source_version < 1 or source_version > 3:
            raise RuntimeError(
                "不支持合并 %s v%d 对象数据" % (extension, source_version)
            )
        if source_orig:
            raise RuntimeError(
                "%s 已含原始对象修改，当前构建器拒绝隐式覆盖" % extension
            )
        if struct.unpack_from("<I", current, 4)[0] != 0:
            raise RuntimeError("%s 原始对象计数不是 0" % extension)

        orig_bytes = b"".join(
            encode_object_record(record, source_version, object_extension)
            for record in fresh_orig
        )
        custom_bytes = b"".join(
            encode_object_record(record, source_version, object_extension)
            for record in fresh_custom
        )

        if object_extension == "w3u":
            combined = bytearray(
                struct.pack("<II", source_version, len(fresh_orig))
                + orig_bytes
                + current[8:]
            )
            custom_count_offset = 8 + len(orig_bytes)
        else:
            combined = bytearray(current)
            custom_count_offset = 8

        old_custom_count = struct.unpack_from(
            "<I",
            current,
            8,
        )[0]
        struct.pack_into(
            "<I",
            combined,
            custom_count_offset,
            old_custom_count + len(fresh_custom),
        )
        combined += custom_bytes
        merged[extension] = bytes(combined)
    return merged


def _record_field_key(mod_data: list[object]) -> tuple[str, int, int]:
    return str(mod_data[0]), int(mod_data[2] or 0), int(mod_data[3] or 0)


def _merge_record_sets(
    source: list[dict[str, object]],
    fresh: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Collapse duplicate IDs and overlay fresh modified fields."""

    def record_identity(record: dict[str, object]) -> str:
        new_id = str(record["new"]).replace("\0", "")
        if new_id:
            return "custom:" + new_id
        return "original:" + str(record["old"])

    merged: dict[str, dict[str, object]] = {}
    for record in [*source, *fresh]:
        ident = record_identity(record)
        if ident not in merged:
            merged[ident] = {
                "old": record["old"],
                "new": record["new"],
                "mods": [list(mod_data) for mod_data in record["mods"]],
            }
            continue
        existing = merged[ident]
        existing["old"] = record["old"]
        fields = {
            _record_field_key(mod_data): mod_data
            for mod_data in existing["mods"]
        }
        for mod_data in record["mods"]:
            fields[_record_field_key(mod_data)] = list(mod_data)
        existing["mods"] = list(fields.values())
    return list(merged.values())


def _clean_managed_upgrades(
    record: dict[str, object],
) -> dict[str, object]:
    """Remove stale engineering techs before fresh assignments are applied."""

    cleaned: dict[str, object] = {
        "old": record["old"],
        "new": record["new"],
        "mods": [],
    }
    for mod_data in record["mods"]:
        field_id = str(mod_data[0])
        if field_id not in {"upgr", "ubui"}:
            cleaned["mods"].append(list(mod_data))
            continue
        update = _clean_list(mod_data[4])
        removed_ids = (
            MANAGED_TECH_IDS + OBSOLETE_TECH_IDS
            if field_id == "upgr"
            else BUILD_UNIT_IDS + OBSOLETE_TOWER_IDS
        )
        update = [
            ident for ident in update if ident not in removed_ids
        ]
        replacement = list(mod_data)
        replacement[4] = ",".join(update)
        cleaned["mods"].append(replacement)
    return cleaned


def merge_or_replace_object_files(
    existing: dict[str, bytes],
    fresh: dict[str, bytes],
) -> dict[str, bytes]:
    """Upgrade this feature in place while preserving unrelated records."""

    merged: dict[str, bytes] = {}
    for extension, fresh_data in fresh.items():
        object_extension = extension.rsplit(".", 1)[-1]
        current = existing.get(object_extension)
        if not current:
            merged[extension] = fresh_data
            continue

        source_version, source_orig, source_custom = parse_object_data(
            current,
            object_extension,
        )
        fresh_version, fresh_orig, fresh_custom = parse_object_data(
            fresh_data,
            object_extension,
        )
        if fresh_version not in {2, 3}:
            raise RuntimeError(
                "unsupported fresh %s object version %d"
                % (extension, fresh_version)
            )
        if source_version not in {1, 2, 3}:
            raise RuntimeError(
                "unsupported %s object version %d"
                % (extension, source_version)
            )

        if object_extension == "w3u":
            source_orig = [
                _clean_managed_upgrades(row) for row in source_orig
            ]
            fresh_custom_ids = {
                str(row["new"]) for row in fresh_custom
            }
            custom = [
                row for row in source_custom
                if str(row["new"]) not in OBSOLETE_TOWER_IDS
                and str(row["new"]) not in fresh_custom_ids
            ]
            custom = _merge_record_sets(custom, fresh_custom)
        else:
            fresh_custom_ids = {
                str(row["new"]) for row in fresh_custom
            }
            obsolete_ids = OBSOLETE_TREE_IDS.get(extension, ())
            custom = [
                row for row in source_custom
                if str(row["new"]) not in fresh_custom_ids
                and str(row["new"]) not in obsolete_ids
            ]
            custom = _merge_record_sets(custom, fresh_custom)
        original = _merge_record_sets(source_orig, fresh_orig)
        merged[extension] = encode_object_data(
            source_version,
            original,
            custom,
            object_extension,
        )
    return merged


SCRIPT_MODULE = r"""
// ==== ENGINEERING TERMINAL START ====
function EET_StrEqCI takes string a, string b returns boolean
    return StringCase(a, false) == StringCase(b, false)
endfunction

function EET_GetSelectedHero takes player p returns unit
    local group g = CreateGroup()
    local unit u = null
    local unit candidate = null
    call GroupEnumUnitsSelected(g, p, null)
    loop
        set candidate = FirstOfGroup(g)
        exitwhen candidate == null
        if IsUnitType(candidate, UNIT_TYPE_HERO) then
            set u = candidate
            set candidate = null
            exitwhen true
        endif
        call GroupRemoveUnit(g, candidate)
    endloop
    call DestroyGroup(g)
    set g = null
    return u
endfunction

function EET_IsTerminalEquipped takes unit u returns boolean
    local integer slot = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    loop
        exitwhen slot >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(slot))
        if it != null and GetItemTypeId(it) == 'I0EJ' then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set it = null
    return false
endfunction

function EET_HasTerminalCarried takes unit u returns boolean
    local integer slot = 0
    local integer bagSize
    local item it
    if EET_IsTerminalEquipped(u) then
        return true
    endif
    loop
        exitwhen slot > 5
        set it = UnitItemInSlot(u, slot)
        if it != null and GetItemTypeId(it) == 'I0EJ' then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set slot = 0
    set bagSize = UnitExtendedInventorySize(u)
    loop
        exitwhen slot >= bagSize or slot >= 30
        set it = UnitItemInBagSlot(u, slot)
        if it != null and GetItemTypeId(it) == 'I0EJ' then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set it = null
    return false
endfunction

function EET_SyncEquippedAbility takes unit u returns nothing
    if u == null or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
        return
    endif
    if EET_IsTerminalEquipped(u) then
        if GetUnitAbilityLevel(u, 'A0EJ') == 0 then
            call UnitAddAbility(u, 'A0EJ')
            call UnitMakeAbilityPermanent(u, true, 'A0EJ')
        endif
    elseif GetUnitAbilityLevel(u, 'A0EJ') > 0 then
        call UnitRemoveAbility(u, 'A0EJ')
    endif
endfunction

function EET_TrackEquippedHero takes unit u returns nothing
    if u == null or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
        return
    endif
    if EET_EQUIP_GROUP == null then
        set EET_EQUIP_GROUP = CreateGroup()
    endif
    if EET_HasTerminalCarried(u) then
        if not IsUnitInGroup(u, EET_EQUIP_GROUP) then
            call GroupAddUnit(EET_EQUIP_GROUP, u)
        endif
        if EET_EQUIP_TIMER != null then
            call ResumeTimer(EET_EQUIP_TIMER)
        endif
    elseif IsUnitInGroup(u, EET_EQUIP_GROUP) then
        call GroupRemoveUnit(EET_EQUIP_GROUP, u)
    endif
endfunction

function EET_SyncEquippedHeroes takes nothing returns nothing
    local unit u
    loop
        set u = FirstOfGroup(EET_EQUIP_GROUP)
        exitwhen u == null
        call GroupRemoveUnit(EET_EQUIP_GROUP, u)
        if GetUnitTypeId(u) != 0 then
            call EET_SyncEquippedAbility(u)
        endif
        if EET_HasTerminalCarried(u) then
            call GroupAddUnit(EET_EQUIP_GROUP, u)
        endif
    endloop
    if FirstOfGroup(EET_EQUIP_GROUP) == null then
        call PauseTimer(GetExpiredTimer())
    endif
    set u = null
endfunction

function EET_OnEquipmentItemEvent takes nothing returns nothing
    local unit u = GetTriggerUnit()
    call EET_TrackEquippedHero(u)
    call EET_SyncEquippedAbility(u)
    set u = null
endfunction

function EET_ScanEquippedHeroes takes nothing returns nothing
    local group scan = CreateGroup()
    local unit u
    call GroupEnumUnitsInRect(scan, bj_mapInitialPlayableArea, null)
    loop
        set u = FirstOfGroup(scan)
        exitwhen u == null
        call GroupRemoveUnit(scan, u)
        if IsUnitType(u, UNIT_TYPE_HERO) then
            call EET_TrackEquippedHero(u)
            call EET_SyncEquippedAbility(u)
        endif
    endloop
    call DestroyGroup(scan)
    set scan = null
    set u = null
endfunction

function EET_GiveTerminal takes player p returns nothing
    local unit u = EET_GetSelectedHero(p)
    local item it = null
    local real x
    local real y
    if u == null then
        call DisplayTextToPlayer(p, 0, 0, "|cffffcc00[卓越工程]|r 请先选中一个英雄。")
        return
    endif
    set x = GetUnitX(u)
    set y = GetUnitY(u)
    set it = CreateItem('I0EJ', x, y)
    if it == null then
        call DisplayTextToPlayer(p, 0, 0, "|cffff0000[卓越工程]|r 物品创建失败。")
        set u = null
        return
    endif
    if not UnitAddItem(u, it) then
        call SetItemPosition(it, x, y)
        call DisplayTextToPlayer(p, 0, 0, "|cffffcc00[卓越工程]|r 背包已满，物品已放在英雄脚下。")
    else
        call DisplayTextToPlayer(p, 0, 0, "|cff00ff00[卓越工程]|r 已添加卓越工程终端，请装备后使用工程部署。")
    endif
    set it = null
    set u = null
endfunction

function EET_HasEnabledRangedWeapon takes unit u returns boolean
    if BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 0) and BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 0) >= 300.0 then
        return true
    endif
    if BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 1) and BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 1) >= 300.0 then
        return true
    endif
    return false
endfunction

function EET_ApplyUnitAcquireRange takes unit u returns nothing
    local player p
    local integer techLevel
    local real desiredRange
    if u == null or GetUnitTypeId(u) == 0 or IsUnitType(u, UNIT_TYPE_STRUCTURE) then
        return
    endif
    set p = GetOwningPlayer(u)
    if p == null or GetPlayerController(p) != MAP_CONTROL_USER or GetPlayerSlotState(p) != PLAYER_SLOT_STATE_PLAYING then
        set p = null
        return
    endif
    if not EET_HasEnabledRangedWeapon(u) then
        set p = null
        return
    endif
    set techLevel = GetPlayerTechCount(p, 'R0EK', true)
    if techLevel > 0 then
        set desiredRange = GetUnitDefaultAcquireRange(u) + techLevel * 100.0
        if GetUnitAcquireRange(u) < desiredRange then
            call SetUnitAcquireRange(u, desiredRange)
        endif
    endif
    set p = null
endfunction

function EET_ApplyBuildingAcquireRange takes unit u returns nothing
    local player p
    local integer techLevel
    local real acquireRange
    if u == null or not IsUnitType(u, UNIT_TYPE_STRUCTURE) then
        return
    endif
    if GetUnitDefaultAcquireRange(u) <= 0.0 then
        return
    endif
    set p = GetOwningPlayer(u)
    if p == null or GetPlayerController(p) != MAP_CONTROL_USER or GetPlayerSlotState(p) != PLAYER_SLOT_STATE_PLAYING then
        set p = null
        return
    endif
    set techLevel = GetPlayerTechCount(p, 'R0EJ', true)
    if techLevel > 0 then
        set acquireRange = GetUnitDefaultAcquireRange(u) + techLevel * 100.0
        if GetUnitAcquireRange(u) < acquireRange then
            call SetUnitAcquireRange(u, acquireRange)
        endif
    endif
    set p = null
endfunction

function EET_RefreshPlayerBuildings takes player p returns nothing
    local group g = CreateGroup()
    local unit candidate
    call GroupEnumUnitsOfPlayer(g, p, null)
    loop
        set candidate = FirstOfGroup(g)
        exitwhen candidate == null
        call GroupRemoveUnit(g, candidate)
        call EET_ApplyBuildingAcquireRange(candidate)
    endloop
    call DestroyGroup(g)
    set g = null
endfunction

function EET_RefreshPlayerRangedUnits takes player p returns nothing
    local group g = CreateGroup()
    local unit candidate
    call GroupEnumUnitsOfPlayer(g, p, null)
    loop
        set candidate = FirstOfGroup(g)
        exitwhen candidate == null
        call GroupRemoveUnit(g, candidate)
        call EET_ApplyUnitAcquireRange(candidate)
    endloop
    call DestroyGroup(g)
    set g = null
endfunction

function EET_RefreshAllBuildings takes nothing returns nothing
    local integer i = 0
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call EET_RefreshPlayerBuildings(Player(i))
        set i = i + 1
    endloop
endfunction

function EET_RefreshAllRangedUnits takes nothing returns nothing
    local integer i = 0
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call EET_RefreshPlayerRangedUnits(Player(i))
        set i = i + 1
    endloop
endfunction

function EET_OnStructureConstruct takes nothing returns nothing
    call EET_ApplyBuildingAcquireRange(GetConstructedStructure())
endfunction

function EET_OnConstructionStart takes nothing returns nothing
    local unit u = GetConstructingStructure()
    local player p
    local integer techLevel
    if u == null or GetUnitTypeId(u) == 0 then
        set u = null
        return
    endif
    set p = GetOwningPlayer(u)
    set techLevel = GetPlayerTechCount(p, 'R0EP', true)
    if techLevel > 0 then
        call TriggerSleepAction(0.10)
        if GetUnitTypeId(u) != 0 then
            call UnitSetConstructionProgress(u, IMinBJ(90, techLevel * 10))
        endif
    endif
    set p = null
    set u = null
endfunction

function EET_OnUnitTrainFinish takes nothing returns nothing
    local unit u = GetTrainedUnit()
    call EET_ApplyUnitAcquireRange(u)
    set u = null
endfunction

function EET_OnUnitSummon takes nothing returns nothing
    local unit u = GetSummonedUnit()
    call EET_ApplyUnitAcquireRange(u)
    set u = null
endfunction

function EET_OnEngineeringResearch takes nothing returns nothing
    if GetResearched() != 'R0EJ' and GetResearched() != 'R0EK' then
        return
    endif
    call EET_RefreshPlayerBuildings(GetOwningPlayer(GetResearchingUnit()))
    call EET_RefreshPlayerRangedUnits(GetOwningPlayer(GetResearchingUnit()))
endfunction

function EET_ShowReady takes nothing returns nothing
    call EET_RefreshAllBuildings()
    call EET_RefreshAllRangedUnits()
    call DestroyTimer(GetExpiredTimer())
endfunction

function EET_Init takes nothing returns nothing
    local integer i = 0
    local trigger constructTrigger = CreateTrigger()
    local trigger constructionStartTrigger = CreateTrigger()
    local trigger researchTrigger = CreateTrigger()
    local trigger trainTrigger = CreateTrigger()
    local trigger summonTrigger = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call TriggerRegisterPlayerUnitEvent(constructTrigger, Player(i), EVENT_PLAYER_UNIT_CONSTRUCT_FINISH, null)
        call TriggerRegisterPlayerUnitEvent(constructionStartTrigger, Player(i), EVENT_PLAYER_UNIT_CONSTRUCT_START, null)
        call TriggerRegisterPlayerUnitEvent(researchTrigger, Player(i), EVENT_PLAYER_UNIT_RESEARCH_FINISH, null)
        call TriggerRegisterPlayerUnitEvent(trainTrigger, Player(i), EVENT_PLAYER_UNIT_TRAIN_FINISH, null)
        call TriggerRegisterPlayerUnitEvent(summonTrigger, Player(i), EVENT_PLAYER_UNIT_SUMMON, null)
        set i = i + 1
    endloop
    call TriggerAddAction(constructTrigger, function EET_OnStructureConstruct)
    call TriggerAddAction(constructionStartTrigger, function EET_OnConstructionStart)
    call TriggerAddAction(researchTrigger, function EET_OnEngineeringResearch)
    call TriggerAddAction(trainTrigger, function EET_OnUnitTrainFinish)
    call TriggerAddAction(summonTrigger, function EET_OnUnitSummon)
    call TimerStart(CreateTimer(), 0.75, false, function EET_ShowReady)
    set constructTrigger = null
    set constructionStartTrigger = null
    set researchTrigger = null
    set trainTrigger = null
    set summonTrigger = null
endfunction
// ==== ENGINEERING TERMINAL END ====
""".strip("\n")


def _inject_global_declarations(text: str) -> str:
    if "group EET_EQUIP_GROUP = null" in text:
        return text
    first_function = text.find("function ")
    if first_function < 0:
        raise RuntimeError("war3map.j globals boundary is missing")
    global_start_match = re.search(
        r"(?m)^[ \t]*globals[ \t]*(?://[^\r\n]*)?(?=\r?$)",
        text[:first_function],
    )
    if global_start_match is None:
        raise RuntimeError("war3map.j globals boundary is missing")
    global_end_match = re.search(
        r"(?m)^[ \t]*endglobals[ \t]*(?://[^\r\n]*)?(?=\r?$)",
        text[global_start_match.end():first_function],
    )
    if global_end_match is None:
        raise RuntimeError("war3map.j globals boundary is missing")
    global_end = global_start_match.end() + global_end_match.start()
    newline = "\r\n" if "\r\n" in text else "\n"
    declarations = GLOBAL_DECLARATIONS.replace("\n", newline)
    return text[:global_end] + declarations + text[global_end:]


def patch_talent_visibility(text: str) -> str:
    """Keep selected talent nodes out of the hero command card."""

    text = text.replace(
        "TT_RevealSelectedTalentAbilities",
        "TT_HideSelectedTalentAbilities",
    )
    old_branch = (
        "                if abilityId == 'T114' then\n"
        "                    call BlzUnitHideAbility(u, abilityId, true)\n"
        "                    call TT_SyncTalentChildren(u)\n"
        "                else\n"
        "                    call BlzUnitHideAbility(u, abilityId, false)\n"
        "                endif\n"
    )
    new_branch = (
        "                call BlzUnitHideAbility(u, abilityId, true)\n"
    )
    newline = "\r\n" if "\r\n" in text else "\n"
    text = text.replace(
        old_branch.replace("\n", newline),
        new_branch.replace("\n", newline),
    )
    text = text.replace(
        "call BlzUnitHideAbility(u, abilityId, false)",
        "call BlzUnitHideAbility(u, abilityId, true)",
    )
    text = text.replace(
        "TALENT_SELECTED_ABILITY_VISIBLE",
        "TALENT_SELECTED_ABILITY_HIDDEN",
    )
    return text


def patch_script(data: bytes) -> bytes:
    text = data.decode("utf-8", "surrogateescape")
    start_marker = "// ==== ENGINEERING TERMINAL START ===="
    end_marker = "// ==== ENGINEERING TERMINAL END ===="
    if start_marker in text and end_marker in text:
        start = text.index(start_marker)
        end = text.index(end_marker, start) + len(end_marker)
        newline = "\r\n" if "\r\n" in text else "\n"
        module = SCRIPT_MODULE.replace("\n", newline)
        text = text[:start] + module + text[end:]
        text = _inject_global_declarations(text)
        text = patch_talent_visibility(text)
        if text.count("call EET_Init()") != 1:
            raise RuntimeError("EET_Init call count is not 1")
        return text.encode("utf-8", "surrogateescape")
    if MARKER in text:
        raise RuntimeError("地图脚本已经包含卓越工程终端模块")
    newline = "\r\n" if "\r\n" in text else "\n"
    module = SCRIPT_MODULE.replace("\n", newline)
    main_anchor = "function main takes nothing returns nothing"
    if text.count(main_anchor) != 1:
        raise RuntimeError("war3map.j 中 main 锚点数量异常")
    main_start = text.index(main_anchor)
    main_end = text.find("endfunction", main_start)
    if main_end < 0:
        raise RuntimeError("war3map.j 中 main 函数缺少 endfunction")
    main_body = text[main_start:main_end]
    init_patterns = (
        re.compile(
            r"(?m)^[ \t]*call[ \t]+RunInitializationTriggers"
            r"[ \t]*\([ \t]*\)[ \t]*(?://[^\r\n]*)?(?=\r?$)"
        ),
        re.compile(
            r"(?m)^[ \t]*call[ \t]+ConditionalTriggerExecute"
            r"[ \t]*\([ \t]*gg_trg_Initialization[ \t]*\)"
            r"[ \t]*(?://[^\r\n]*)?(?=\r?$)"
        ),
    )
    init_matches = [
        match
        for pattern in init_patterns
        for match in pattern.finditer(main_body)
    ]
    init_matches.sort(key=lambda match: match.start())
    if len(init_matches) != 1:
        raise RuntimeError("war3map.j 中初始化锚点数量异常")
    init_match = init_matches[0]
    init_line = init_match.group(0)
    indent_match = re.match(r"[ \t]*", init_line)
    indent = indent_match.group(0) if indent_match else ""
    init_replacement = (
        init_line
        + newline
        + indent
        + "call EET_Init()"
    )
    init_start = main_start + init_match.start()
    init_end = main_start + init_match.end()
    text = (
        text[:init_start]
        + init_replacement
        + text[init_end:]
    )
    text = text.replace(
        main_anchor,
        module + newline + newline + main_anchor,
        1,
    )
    text = _inject_global_declarations(text)
    text = patch_talent_visibility(text)
    return text.encode("utf-8", "surrogateescape")


def validate_script(data: bytes) -> None:
    if data.count(b"group EET_EQUIP_GROUP = null") != 1:
        raise RuntimeError("equipment group declaration is not unique")
    if data.count(b"timer EET_EQUIP_TIMER = null") != 1:
        raise RuntimeError("equipment timer declaration is not unique")
    if b"call SetUnitAcquireRange(u, acquireRange)" not in data:
        raise RuntimeError("building acquire-range sync is missing")
    if b"function EET_ApplyUnitAcquireRange" not in data:
        raise RuntimeError("ranged unit acquire-range sync is missing")
    if b"GetPlayerController(p) != MAP_CONTROL_USER" not in data:
        raise RuntimeError("ranged acquire sync lacks player-only guard")
    if b"UNIT_WEAPON_BF_ATTACKS_ENABLED" not in data:
        raise RuntimeError("ranged acquire sync lacks active-weapon guard")
    if b"EVENT_PLAYER_UNIT_RESEARCH_FINISH" not in data:
        raise RuntimeError("building range research refresh is missing")
    if b"A0HA" in data or b"R0EO" in data:
        raise RuntimeError("removed lumber tech still exists in script")
    if b"UnitSetConstructionProgress" not in data:
        raise RuntimeError("construction speed upgrade is missing")
    if b"BlzUnitItemInEquipmentSlot" not in data:
        raise RuntimeError("equipment ownership check is missing")
    if b"call UnitAddAbility(u, 'A0EJ')" not in data:
        raise RuntimeError("equipped spellbook is not added")
    if b"call UnitRemoveAbility(u, 'A0EJ')" not in data:
        raise RuntimeError("unequipped spellbook is not removed")
    if b"EVENT_PLAYER_UNIT_TRAIN_FINISH" not in data:
        raise RuntimeError("worker train refresh is missing")
    if b"TT_RevealSelectedTalentAbilities" in data:
        raise RuntimeError("talent reveal regression remains")
    if b"BlzUnitHideAbility(u, abilityId, false)" in data:
        raise RuntimeError("selected talent abilities can leak to hero card")
    if data.count(b"function EET_Init") != 1:
        raise RuntimeError("EET_Init 定义数量不是 1")
    if data.count(b"call EET_Init()") != 1:
        raise RuntimeError("EET_Init 调用数量不是 1")
    if "卓越工程终端测试版".encode("utf-8") in data:
        raise RuntimeError("工程终端启动提示仍然存在")
    if b"function EET_OnChat" in data:
        raise RuntimeError("工程终端重复注册了 additem 聊天命令")
    start_marker = b"// ==== ENGINEERING TERMINAL START ===="
    end_marker = b"// ==== ENGINEERING TERMINAL END ===="
    if data.count(start_marker) != 1 or data.count(end_marker) != 1:
        raise RuntimeError("engineering terminal markers are not unique")
    module_start = data.index(start_marker)
    module_end = data.index(end_marker, module_start) + len(end_marker)
    module = data[module_start:module_end]
    harness = (
        b"globals\n"
        b"    group EET_EQUIP_GROUP = null\n"
        b"    timer EET_EQUIP_TIMER = null\n"
        b"endglobals\n\n"
        + module
    )
    with tempfile.TemporaryDirectory(prefix="eet-pjass-") as temp_name:
        script = Path(temp_name) / "war3map.j"
        script.write_bytes(harness)
        common = DOCTOR / "doctor" / "ref" / "3.0" / "common.j"
        blizzard = DOCTOR / "doctor" / "ref" / "3.0" / "blizzard.j"
        result = subprocess.run(
            [str(PJASS), str(common), str(blizzard), str(script)],
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            output = (result.stdout + result.stderr).decode(
                "utf-8",
                "replace",
            )
            raise RuntimeError("pjass 失败:\n" + output)


def _fields(record: dict[str, object]) -> dict[str, object]:
    fields: dict[object, object] = {}
    for mod_data in record["mods"]:
        fields[mod_data[0]] = mod_data[4]
        if mod_data[2] is not None:
            fields[(mod_data[0], mod_data[2])] = mod_data[4]
    return fields


def verify_object_files(files: dict[str, bytes]) -> None:
    _, _, abilities = parse_object_data(files["war3map.w3a"], "w3a")
    _, _, items = parse_object_data(files["war3map.w3t"], "w3t")
    _, unit_orig, units = parse_object_data(files["war3map.w3u"], "w3u")
    _, _, upgrades = parse_object_data(files["war3map.w3q"], "w3q")

    ability = next((row for row in abilities if row["new"] == BUILD_ABILITY_ID), None)
    item = next((row for row in items if row["new"] == ITEM_ID), None)
    hub = next((row for row in unit_orig if row["new"] == HUB_ID), None)
    building_tech = next(
        (row for row in upgrades if row["new"] == BUILDING_TECH_ID),
        None,
    )
    unit_tech = next(
        (row for row in upgrades if row["new"] == UNIT_TECH_ID),
        None,
    )
    building_speed_tech = next(
        (row for row in upgrades if row["new"] == BUILDING_SPEED_TECH_ID),
        None,
    )
    unit_speed_tech = next(
        (row for row in upgrades if row["new"] == UNIT_SPEED_TECH_ID),
        None,
    )
    mining_tech = next(
        (row for row in upgrades if row["new"] == MINING_TECH_ID),
        None,
    )
    construction_speed_tech = next(
        (row for row in upgrades if row["new"] == CONSTRUCTION_SPEED_TECH_ID),
        None,
    )
    build_abilities_by_id = {
        str(row["new"]): row
        for row in abilities
        if str(row["new"]) in {
            BUILD_HUB_ABILITY_ID,
            *BUILD_TOWER_ABILITY_IDS,
        }
    }
    required = {
        "ability": ability,
        "item": item,
        "hub": hub,
        "building_tech": building_tech,
        "unit_tech": unit_tech,
        "building_speed_tech": building_speed_tech,
        "unit_speed_tech": unit_speed_tech,
        "mining_tech": mining_tech,
        "construction_speed_tech": construction_speed_tech,
    }
    missing = [name for name, value in required.items() if value is None]
    if missing:
        raise RuntimeError("缺少生成对象: " + ", ".join(missing))

    ability_fields = _fields(ability)
    item_fields = _fields(item)
    hub_fields = _fields(hub)
    building_fields = _fields(building_tech)
    unit_fields = _fields(unit_tech)
    building_speed_fields = _fields(building_speed_tech)
    unit_speed_fields = _fields(unit_speed_tech)
    mining_fields = _fields(mining_tech)
    construction_speed_fields = _fields(construction_speed_tech)

    expected = {
        "ability.base": (ability.get("old"), "AIbl"),
        "ability.aite": (ability_fields.get("aite"), 1),
        "item.iabi": (
            item_fields.get("iabi"),
            BUILD_ABILITY_ID,
        ),
        "item.icid": (item_fields.get("icid"), BUILD_ABILITY_ID),
        "item.icla": (item_fields.get("icla"), "Equipment"),
        "item.iequ": (item_fields.get("iequ"), "Trinket"),
        "hub.ures": (
            hub_fields.get("ures"),
            ",".join(MANAGED_TECH_IDS),
        ),
        "hub.base": (hub.get("old"), "nbt1"),
        "hub.model": (
            hub_fields.get("umdl"),
            r"buildings\human\ArcaneSanctum\ArcaneSanctum.mdx",
        ),
        "hub.pathing_texture": (
            hub_fields.get("upat"),
            HUB_PATHING_TEXTURE,
        ),
        "hub.collision": (
            hub_fields.get("ucol"),
            HUB_COLLISION_SIZE,
        ),
        "hub.attack_enabled": (hub_fields.get("uaen"), 0),
        "hub.abilities": (hub_fields.get("uabi"), ""),
        "hub.building": (hub_fields.get("ubdg"), 1),
        "hub.type": (hub_fields.get("utyp"), "Mechanical"),
        "hub.trains": (hub_fields.get("utra"), ""),
        "hub.upgrade_chain": (hub_fields.get("uupt"), ""),
        "building_tech.effect": (building_fields.get("gef1"), "ratr"),
        "building_tech.base": (building_fields.get("gba1"), 100.0),
        "building_tech.modifier": (building_fields.get("gmo1"), 100.0),
        "building_tech.max_level": (building_fields.get("glvl"), 5),
        "unit_tech.effect": (unit_fields.get("gef1"), "ratr"),
        "unit_tech.base": (unit_fields.get("gba1"), 100.0),
        "unit_tech.modifier": (unit_fields.get("gmo1"), 100.0),
        "unit_tech.max_level": (unit_fields.get("glvl"), 5),
        "unit_tech.icon": (
            unit_fields.get("gar1"),
            r"ReplaceableTextures\CommandButtons\BTNRifleman.blp",
        ),
        "building_speed_tech.effect": (
            building_speed_fields.get("gef1"),
            "rats",
        ),
        "building_speed_tech.base": (
            building_speed_fields.get("gba1"),
            0.20000000298023224,
        ),
        "building_speed_tech.modifier": (
            building_speed_fields.get("gmo1"),
            0.20000000298023224,
        ),
        "building_speed_tech.max_level": (
            building_speed_fields.get("glvl"),
            ATTACK_SPEED_TECH_MAX_LEVEL,
        ),
        "unit_speed_tech.effect": (
            unit_speed_fields.get("gef1"),
            "rats",
        ),
        "unit_speed_tech.base": (
            unit_speed_fields.get("gba1"),
            0.20000000298023224,
        ),
        "unit_speed_tech.modifier": (
            unit_speed_fields.get("gmo1"),
            0.20000000298023224,
        ),
        "unit_speed_tech.max_level": (
            unit_speed_fields.get("glvl"),
            ATTACK_SPEED_TECH_MAX_LEVEL,
        ),
        "mining_tech.effect": (mining_fields.get("gef1"), "rmin"),
        "mining_tech.base": (mining_fields.get("gba1"), 10.0),
        "mining_tech.modifier": (mining_fields.get("gmo1"), 10.0),
        "mining_tech.max_level": (mining_fields.get("glvl"), 9),
        "construction_speed_tech.effect": (
            construction_speed_fields.get("gef1"),
            "rats",
        ),
        "construction_speed_tech.base": (
            construction_speed_fields.get("gba1"),
            0.0,
        ),
        "construction_speed_tech.max_level": (
            construction_speed_fields.get("glvl"),
            9,
        ),
        "ability.build_list": (
            ability_fields.get("Ibl1"),
            ",".join((HUB_ID,) * 4),
        ),
        "ability.build_time": (ability_fields.get("adur"), 1.0),
    }
    for label, fields, costs in (
        (
            "building_tech",
            building_fields,
            (100, 50, 75, 25, 30, 10),
        ),
        ("unit_tech", unit_fields, (100, 50, 75, 25, 30, 10)),
        (
            "building_speed_tech",
            building_speed_fields,
            (125, 75, 100, 50, 45, 15),
        ),
        (
            "unit_speed_tech",
            unit_speed_fields,
            (125, 75, 100, 50, 45, 15),
        ),
        ("mining_tech", mining_fields, (50, 25, 0, 0, 20, 5)),
        (
            "construction_speed_tech",
            construction_speed_fields,
            (125, 50, 100, 30, 45, 10),
        ),
    ):
        expected[label + ".base"] = (
            {
                "building_tech": building_tech,
                "unit_tech": unit_tech,
                "building_speed_tech": building_speed_tech,
                "unit_speed_tech": unit_speed_tech,
                "mining_tech": mining_tech,
                "construction_speed_tech": construction_speed_tech,
            }[label]["old"],
            "Rhra",
        )
        for field_id, value in zip(
            ("gglb", "gglm", "glmb", "glmm", "gtib", "gtim"),
            costs,
        ):
            expected[label + "." + field_id] = (fields.get(field_id), value)
        for level in range(1, int(fields.get("glvl", 0)) + 1):
            expected[label + ".requires." + str(level)] = (
                fields.get(("greq", level)),
                "",
            )
            expected[label + ".requires_count." + str(level)] = (
                fields.get(("grqc", level)),
                0,
            )
    mismatches = [
        "%s=%r (expected %r)" % (name, actual, wanted)
        for name, (actual, wanted) in expected.items()
        if actual != wanted
    ]
    if mismatches:
        raise RuntimeError("对象字段校验失败: " + "; ".join(mismatches))

    hars_row = next(
        (row for row in unit_orig if str(row["new"]) == "hars"),
        None,
    )
    if hars_row is not None:
        hars_fields = _fields(hars_row)
        hars_refs = set(
            str(hars_fields.get("ures", "")).split(",")
        ).union(str(hars_fields.get("upgr", "")).split(","))
        if hars_refs.intersection(MANAGED_TECH_IDS):
            raise RuntimeError("native Arcane Sanctum hars was modified")

    all_unit_rows = [*unit_orig, *units]
    native_build_leaks = [
        row
        for row in all_unit_rows
        if set(str(_fields(row).get("ubui", "")).split(",")).intersection(
            BUILD_UNIT_IDS
        )
    ]
    ranged_overrides = [
        row
        for row in all_unit_rows
        if UNIT_TECH_ID in str(_fields(row).get("upgr", "")).split(",")
    ]
    building_overrides = [
        row
        for row in all_unit_rows
        if BUILDING_TECH_ID in str(_fields(row).get("upgr", "")).split(",")
    ]
    if native_build_leaks:
        raise RuntimeError("没有英雄获得建造列表")
    if not ranged_overrides:
        raise RuntimeError("没有远程单位获得单位射程科技")
    if not building_overrides:
        raise RuntimeError("没有攻击建筑获得建筑射程科技")
    if any(str(row["new"]) == "R0EO" for row in upgrades):
        raise RuntimeError("obsolete lumber technology remains")
    overrides = {
        str(row["new"]): _fields(row)
        for row in all_unit_rows
    }
    for unit_id in ("Otch", "Obla"):
        update = set(
            str(overrides.get(unit_id, {}).get("upgr", "")).split(",")
        )
        if update.intersection({UNIT_TECH_ID, UNIT_SPEED_TECH_ID}):
            raise RuntimeError(unit_id + " is still marked as ranged")
    for unit_id in ("hrif", "ohun"):
        update = set(
            str(overrides.get(unit_id, {}).get("upgr", "")).split(",")
        )
        if not {UNIT_TECH_ID, UNIT_SPEED_TECH_ID}.issubset(update):
            raise RuntimeError(unit_id + " is missing ranged techs")
    for unit_id in NATIVE_TOWER_IDS:
        if "ubld" in overrides.get(unit_id, {}):
            raise RuntimeError(unit_id + " native build time was modified")
        update = set(
            str(overrides.get(unit_id, {}).get("upgr", "")).split(",")
        )
        if not {
            BUILDING_TECH_ID,
            BUILDING_SPEED_TECH_ID,
        }.issubset(update):
            raise RuntimeError(unit_id + " is missing building techs")
    for unit_id in ("hpea", "opeo"):
        fields = overrides.get(unit_id, {})
        update = set(str(fields.get("upgr", "")).split(","))
        if MINING_TECH_ID not in update:
            raise RuntimeError(unit_id + " is missing the mining tech")
        if "R0EO" in update:
            raise RuntimeError(unit_id + " still contains lumber tech state")
    custom_ids = {str(row["new"]) for row in units}
    stale = custom_ids.intersection(OBSOLETE_TOWER_IDS)
    if stale:
        raise RuntimeError(
            "stale custom towers remain: " + ", ".join(sorted(stale))
        )
    if custom_ids.intersection(NATIVE_TOWER_IDS):
        raise RuntimeError("native towers were incorrectly redefined")
    for unit_id, fields in overrides.items():
        build_list = set(str(fields.get("ubui", "")).split(","))
        if build_list.intersection(OBSOLETE_TOWER_IDS):
            raise RuntimeError(
                unit_id + " still references an obsolete custom tower"
            )


def build_map(source: Path, output: Path, game_root: Path) -> dict[str, object]:
    source = source.resolve()
    output = output.resolve()
    if source == output:
        raise RuntimeError("输出不能覆盖源地图")

    archive = W.MPQArchive(str(source))
    try:
        source_script = archive.read_file("war3map.j")
        source_objects = {
            extension: archive.read_file("war3map." + extension)
            for extension in ("w3a", "w3t", "w3u", "w3q")
        }
    finally:
        archive.close()
    if not source_script:
        raise RuntimeError("无法读取 war3map.j")

    casc = CascWC3(str(game_root))
    try:
        game = GameBase(casc=casc, balance=None, locale="zhcn")
        unit_table = build_map_unit_table(
            game,
            source_objects.get("w3u"),
        )
        fresh_files, summary = build_object_files(game, unit_table)
    finally:
        casc.on_close()

    existing_objects = {
        extension: data
        for extension, data in source_objects.items()
        if data
    }
    files = merge_or_replace_object_files(existing_objects, fresh_files)
    patched_script = patch_script(source_script)
    validate_script(patched_script)
    verify_object_files(files)

    output.parent.mkdir(parents=True, exist_ok=True)
    patches = [("war3map.j", patched_script)]
    patches.extend(sorted(files.items()))
    MPQ.patch(
        source,
        patches,
        out_path=output,
        backup=False,
        compact=False,
    )

    archive = W.MPQArchive(str(output))
    try:
        for name, expected_data in patches:
            actual = archive.read_file(name)
            if actual != expected_data:
                raise RuntimeError("归档回读不一致: " + name)
    finally:
        archive.close()
    return {
        "source": str(source),
        "source_sha256": sha256_file(source),
        "output": str(output),
        "output_sha256": sha256_file(output),
        "output_bytes": output.stat().st_size,
        "script_bytes": len(patched_script),
        "objects": summary,
        "preserved_object_files": ",".join(sorted(existing_objects)),
    }


def _campaign_chapter_keys(
    campaign: Path,
    chapters: list[str] | tuple[str, ...] | None,
) -> list[str]:
    if chapters:
        return list(
            dict.fromkeys(
                CAMP.normalize_chapter_name(chapter)
                for chapter in chapters
                if CAMP.normalize_chapter_name(chapter)
            )
        )
    keys = [
        CAMP.normalize_chapter_name(chapter)
        for chapter in CAMP.campaign_chapter_order(campaign)
    ]
    archive = W.MPQArchive(str(campaign))
    try:
        listfile = archive.read_file("(listfile)") or b""
    finally:
        archive.close()
    for raw in listfile.decode("utf-8", "replace").splitlines():
        key = CAMP.normalize_chapter_name(raw)
        if Path(key).suffix.lower() in CAMP.CHAPTER_SUFFIXES:
            keys.append(key)
    return list(
        dict.fromkeys(
            key for key in keys
            if Path(key).suffix.lower() in CAMP.CHAPTER_SUFFIXES
        )
    )


def build_campaign(
    source: Path,
    output: Path,
    game_root: Path,
    chapters: list[str] | tuple[str, ...] | None = None,
) -> dict[str, object]:
    source = Path(source).resolve()
    output = Path(output).resolve()
    if source == output:
        raise RuntimeError("输出不能覆盖源战役")
    if source.suffix.lower() != ".w3n":
        raise RuntimeError("工程科技战役输入必须是 .w3n")
    keys = _campaign_chapter_keys(source, chapters)
    if not keys:
        raise RuntimeError("战役中没有可处理的章节")

    chapter_reports: list[dict[str, object]] = []
    patches: list[tuple[str, bytes]] = []
    outer = W.MPQArchive(str(source))
    try:
        with tempfile.TemporaryDirectory(
            prefix="eet-campaign-"
        ) as temp_name:
            temp = Path(temp_name)
            for index, key in enumerate(keys, 1):
                chapter_data = outer.read_file(key)
                if not chapter_data:
                    raise RuntimeError(
                        "无法读取战役章节: " + key
                    )
                suffix = Path(key).suffix.lower()
                chapter_source = temp / (
                    "%03d-source%s" % (index, suffix)
                )
                chapter_output = temp / (
                    "%03d-engineered%s" % (index, suffix)
                )
                chapter_source.write_bytes(chapter_data)
                try:
                    report = build_map(
                        chapter_source,
                        chapter_output,
                        game_root,
                    )
                except Exception as exc:
                    raise RuntimeError(
                        "章节 %s 工程科技注入失败: %s"
                        % (key, exc)
                    ) from exc
                engineered = chapter_output.read_bytes()
                patches.append((key, engineered))
                chapter_reports.append(
                    {
                        "chapter": key,
                        "output_sha256": report["output_sha256"],
                        "objects": report["objects"],
                    }
                )
    finally:
        outer.close()

    output.parent.mkdir(parents=True, exist_ok=True)
    MPQ.patch(
        source,
        patches,
        out_path=output,
        backup=False,
        compact=False,
    )
    deployed = W.MPQArchive(str(output))
    try:
        for key, expected in patches:
            actual = deployed.read_file(key)
            if actual != expected:
                raise RuntimeError(
                    "战役章节归档回读不一致: " + key
                )
    finally:
        deployed.close()
    return {
        "source": str(source),
        "source_sha256": sha256_file(source),
        "output": str(output),
        "output_sha256": sha256_file(output),
        "output_bytes": output.stat().st_size,
        "chapters": chapter_reports,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the Lost Temple LV engineering-terminal test map",
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--game-root",
        type=Path,
        default=Path(r"H:\Games\Warcraft III"),
    )
    args = parser.parse_args()
    try:
        if args.source.suffix.lower() == ".w3n":
            report = build_campaign(
                args.source,
                args.output,
                args.game_root,
            )
        else:
            report = build_map(
                args.source,
                args.output,
                args.game_root,
            )
    except Exception as exc:
        print("BUILD FAILED: " + str(exc), file=sys.stderr)
        return 1
    for key, value in report.items():
        print("%s=%s" % (key, value))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
