"""Build the Lost Temple LV engineering builder objects.

The summoned engineering robot owns the native build command and a five-entry
``ubui`` list. Each tower has an independent six-level upgrade chain. Era
researches only unlock tower levels; dedicated range and attack-speed
researches provide their combat growth.

The runtime is injected as JASS into ``war3map.j`` or transpiled to Lua and
appended to ``war3map.lua``.

Usage:
    python tools/alas-offline/build_engineering_terminal.py \
        --source "path/to/(4)LostTemple_LV.w3x" \
        --output "maps/port/losttemple_engineering_terminal/(4)LostTemple_LV.w3x"
"""

from __future__ import annotations

import argparse
import functools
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
import fix_alas_campaign_names as NAMES  # noqa: E402
import port_lua_campaign_systems as LUA_PORT  # noqa: E402

from doctor.data.casc_wc3 import CascWC3  # noqa: E402
from doctor.data import objbin  # noqa: E402
from doctor.data.objects import GameBase  # noqa: E402
from doctor.data import w3i as W3I  # noqa: E402
from doctor.script import lua_ast  # noqa: E402


TEST_BUILD_ABILITY_ID = "A1B1"
FIRE_BURN_ABILITY_ID = "A1B2"
FIRE_BURN_BASE_ID = "ANba"
FIRE_BURN_ORDER = "blackarrow"
INCINERATE_MARKER_ABILITY_ID = "A1C6"
INCINERATE_MARKER_BASE_ID = "Afsh"
INCINERATE_MARKER_ABILITY_IDS = (
    INCINERATE_MARKER_ABILITY_ID,
    "A1C7",
    "A1C8",
    "A1C9",
    "A1CA",
    "A1CB",
)
INCINERATE_MARKER_ICON = (
    r"ReplaceableTextures\PassiveButtons\PASBTNIncinerate.blp"
)
ROBOT_SUMMON_ABILITY_ID = "A1B3"
ROBOT_FRENZY_ABILITY_ID = "A1B4"
ROBOT_OVERTIME_ABILITY_BASE_ID = "Ablo"
OVERTIME_CAST_RANGE = 600.0
OVERTIME_ABILITY_DESCRIPTION = (
    "鼓舞友方采集单位：攻击速度+50%，移动速度+20%；"
    "目标在60秒内返还资源时，额外获得50%金币或木材。"
)
OVERTIME_BUFF_DESCRIPTION = (
    "正在奋斗：攻击速度+50%，移动速度+20%；"
    "返还金币或木材时额外获得50%资源。"
)
ROBOT_REPAIR_ABILITY_ID = "A1B5"
ROBOT_REPAIR_BASE_ID = "Ahrp"
ROBOT_HARVEST_ABILITY_ID = "A1B8"
EXCELLENT_ROBOT_HARVEST_ABILITY_ID = "A1CC"
OVERTIME_WORKER_HARVEST_ABILITY_ID = "A1CD"
OVERTIME_GHOUL_HARVEST_ABILITY_ID = "A1CE"
OVERTIME_ALPHA_HARVEST_ABILITY_ID = "A1CF"
OVERTIME_EXCELLENT_HARVEST_ABILITY_ID = "A1D0"
ROBOT_HARVEST_BASE_ID = "Ahar"
SKY_SPLASH_ABILITY_ID = "A1B6"
EARTH_SPLASH_ABILITY_ID = "A1B7"
FROST_ATTACK_ABILITY_ID = "Afra"
SKY_SPLASH_ABILITY_IDS = (
    SKY_SPLASH_ABILITY_ID,
    "A1BH",
    "A1BI",
    "A1BJ",
    "A1BK",
    "A1BL",
)
EARTH_SPLASH_ABILITY_IDS = (
    EARTH_SPLASH_ABILITY_ID,
    "A1BN",
    "A1BO",
    "A1BP",
    "A1BQ",
    "A1BR",
)
FIRE_BURN_ABILITY_IDS = (
    FIRE_BURN_ABILITY_ID,
    "A1BT",
    "A1BU",
    "A1BV",
    "A1BW",
    "A1BX",
)
FROST_ATTACK_ABILITY_IDS = (
    FROST_ATTACK_ABILITY_ID,
    "A1BZ",
    "A1C0",
    "A1C1",
    "A1C2",
    "A1C3",
)
TOWER_SKILL_RATES = (1.0, 1.10, 1.22, 1.36, 1.52, 1.70)
FIRE_BURN_DAMAGE_BONUSES = (2.0, 3.0, 4.0, 5.0, 6.0, 7.0)
FIRE_BURN_TARGETS_ALLOWED = "air,ground,enemy,organic,neutral"
INCINERATE_DAMAGE_PER_STACK = (2.0, 3.0, 4.0, 5.0, 6.0, 7.0)
INCINERATE_FULL_EXPLOSION_DAMAGE = (30.0, 33.0, 36.6, 40.8, 45.6, 51.0)
INCINERATE_FULL_EXPLOSION_RADIUS = (
    120.0,
    132.0,
    146.4,
    163.2,
    182.4,
    204.0,
)
INCINERATE_HALF_EXPLOSION_DAMAGE = (
    15.0,
    16.5,
    18.3,
    20.4,
    22.8,
    25.5,
)
INCINERATE_HALF_EXPLOSION_RADIUS = (
    240.0,
    264.0,
    292.8,
    326.4,
    364.8,
    408.0,
)
INCINERATE_EXPLOSION_DELAY = (
    0.20,
    0.22,
    0.244,
    0.272,
    0.304,
    0.34,
)
TOWER_INVENTORY_ABILITY_IDS = (
    "A1BB",
    "A1BC",
    "A1BD",
    "A1BE",
    "A1BF",
    "A1BG",
)
TOWER_ITEM_SLOT_COUNTS = (1, 2, 3, 4, 5, 6)
ROBOT_SUMMON_BUFF_ID = "B64F"
ROBOT_OVERTIME_BUFF_ID = "B653"
HUB_ID = "hB0E"
EXCELLENT_HUB_ID = "hB0G"
HUB_BASE_ID = "hars"
HUB_BUILD_GOLD = 200
HUB_BUILD_LUMBER = 100
HUB_BUILD_TIME = 8
EXCELLENT_HUB_UPGRADE_GOLD = 300
EXCELLENT_HUB_UPGRADE_LUMBER = 150
EXCELLENT_HUB_UPGRADE_TIME = 12
ROBOT_UNIT_ID = "hB0D"
EXCELLENT_ROBOT_UNIT_ID = "hB0F"
ROBOT_BASE_ID = "ncg1"
ROBOT_MOVE_SPEED = 270
EXCELLENT_ROBOT_MOVE_SPEED = 320
TOWER_TECH_IDS = ("R0EQ", "R0ER", "R0ES", "R0ET", "R0EU")
TOWER_RANGE_TECH_ID = "R0EW"
TOWER_RATE_TECH_ID = "R0EX"
TOWER_AUTH_TECH_ID = "R0EV"
NATIVE_TOWER_IDS = ("hgtw", "owtw", "uzg1", "etrp")
BUILD_UNIT_IDS = (HUB_ID,) + NATIVE_TOWER_IDS
OBSOLETE_TOWER_IDS = ("B0EJ", "B0E2", "B0E3", "B0E4")
LEGACY_BUILD_LIST_IDS = ("B0EJ", "B0E2", "B0E3", "B0E4")
VISIBLE_TOWER_TECH_IDS = TOWER_TECH_IDS + (
    TOWER_RANGE_TECH_ID,
    TOWER_RATE_TECH_ID,
)
MANAGED_TECH_IDS = VISIBLE_TOWER_TECH_IDS
OBSOLETE_TECH_IDS = (
    "R0EJ",
    "R0EL",
    "R0EO",
    "R0EY",
    "R0EK",
    "R0EM",
    "R0EN",
    "R0EP",
)
OBSOLETE_TREE_IDS = {
    "war3map.w3q": OBSOLETE_TECH_IDS,
    "war3map.w3a": (
        "A0EJ",
        "A0E5",
        "A0E6",
        "A0E7",
        "A0E8",
        "A0E9",
    ),
    "war3map.w3t": ("I0EJ",),
}

TOWER_DEFINITIONS = (
    ("hB0A", "negm", "天怒塔", "建造天怒塔", "A", (1, 0)),
    ("hB0B", "negf", "地怒塔", "建造地怒塔", "G", (2, 0)),
    ("hB07", "ndt1", "冰霜塔", "建造冰霜塔", "F", (0, 1)),
    ("hB08", "nft1", "火焰塔", "建造火焰塔", "R", (1, 1)),
    ("hB09", "ntt1", "死亡塔", "建造死亡塔", "D", (2, 1)),
)
TOWER_LEVEL_IDS = {
    "hB0A": ("hB0A", "hB10", "hB11", "hB12", "hB13", "hB14"),
    "hB0B": ("hB0B", "hB15", "hB16", "hB17", "hB18", "hB19"),
    "hB07": ("hB07", "hB20", "hB21", "hB22", "hB23", "hB24"),
    "hB08": ("hB08", "hB25", "hB26", "hB27", "hB28", "hB29"),
    "hB09": ("hB09", "hB30", "hB31", "hB32", "hB33", "hB34"),
}
TOWER_LEVEL_PREFIXES = ("", "Delta ", "Alpha ", "Sigma ", "卓越", "Omega ")
TOWER_LEVEL_BUILD_TIMES = (45, 15, 22, 32, 45, 60)
TOWER_LEVEL_COST_RATES = (1.0, 0.5, 0.8, 1.2, 1.8, 2.7)
TOWER_LEVEL_DAMAGE_RATES = (1.0, 1.25, 1.50, 1.75, 2.00, 3.00)
TOWER_LEVEL_ATTACK_RATES = TOWER_LEVEL_DAMAGE_RATES
TOWER_LEVEL_HP_RATES = TOWER_LEVEL_DAMAGE_RATES
TOWER_LEVEL_RANGE_BONUS = (0.0, 25.0, 50.0, 100.0, 150.0, 300.0)
TOWER_LEVEL_ARMOR = (0, 1, 2, 3, 4, 5)
TOWER_RANGE_TECH_VALUES = (50.0, 100.0, 150.0, 200.0, 250.0)
TOWER_RANGE_TECH_MAX_BONUS = TOWER_RANGE_TECH_VALUES[-1]
TOWER_RATE_TECH_VALUES = (0.10, 0.20, 0.30, 0.40, 0.50)
COMBAT_TECH_LEVEL_PREFIXES = (
    "Delta ",
    "Alpha ",
    "Sigma ",
    "卓越",
    "Omega ",
)
TOWER_LEVEL_TECH_REQUIREMENTS = (
    (),
    ("R0EQ",),
    ("R0ER",),
    ("R0ES",),
    ("R0ET",),
    ("R0EU",),
)
TOWER_BASE_AVERAGE_DAMAGE = {
    "hB0A": 30.0,
    "hB0B": 34.0,
    "hB07": 25.0,
    "hB08": 25.0,
    "hB09": 25.0,
}
TOWER_BASE_HP = {
    "hB0A": 450.0,
    "hB0B": 550.0,
    "hB07": 500.0,
    "hB08": 500.0,
    "hB09": 500.0,
}
TOWER_BASE_COOLDOWN = {
    "hB0A": 1.2,
    "hB0B": 1.0,
    "hB07": 1.0,
    "hB08": 1.0,
    "hB09": 1.0,
}
TOWER_BASE_ARMOR = {
    "hB0A": 5,
    "hB0B": 5,
    "hB07": 5,
    "hB08": 5,
    "hB09": 5,
}
TOWER_BASE_RANGE = {
    "hB0A": 700.0,
    "hB0B": 600.0,
    "hB07": 600.0,
    "hB08": 600.0,
    "hB09": 600.0,
}
TOWER_TECH_DEFINITIONS = (
    ("R0EQ", "Delta 防御科技", "D", (0, 0), 200, 80, 60, ()),
    ("R0ER", "Alpha 防御科技", "A", (1, 0), 450, 180, 90, ("R0EQ",)),
    ("R0ES", "Sigma 防御科技", "S", (2, 0), 900, 360, 150, ("R0ER",)),
    ("R0ET", "卓越防御科技", "E", (3, 0), 1800, 720, 240, ("R0ES",)),
    ("R0EU", "Omega 防御科技", "O", (0, 1), 3600, 1440, 360, ("R0ET",)),
)
ALPHA_HUB_TECH_IDS = (
    "R0EQ",
    "R0ER",
    TOWER_RANGE_TECH_ID,
    TOWER_RATE_TECH_ID,
)
TOWER_TECH_NAMES = {
    upgrade_id: name
    for upgrade_id, name, *_rest in TOWER_TECH_DEFINITIONS
}
FROST_TOWER_ID = "hB07"
FIRE_TOWER_ID = "hB08"
EARTH_TOWER_ID = "hB0B"
SKY_TOWER_ID = "hB0A"
DEATH_TOWER_ID = "hB09"
DEATH_TOWER_DETECTION_ABILITY_ID = "A1C5"
DEATH_TOWER_NIGHT_SIGHT = 1800
EARTH_TOWER_WEAPON_TARGETS = "ground,tree,structure,item,ward"
EARTH_TOWER_SPLASH_WEAPON_TYPE = "msplash"
EARTH_TOWER_SPLASH_TARGETS = (
    "ground,structure,debris,tree,wall,enemy,neutral,ward"
)
EARTH_TOWER_FULL_DAMAGE_RADII = (100, 110, 122, 136, 152, 170)
EARTH_TOWER_MEDIUM_DAMAGE_RADII = (200, 220, 244, 272, 304, 340)
EARTH_TOWER_SMALL_DAMAGE_RADII = (300, 330, 366, 408, 456, 510)
EARTH_TOWER_MEDIUM_DAMAGE_FACTOR = 0.50
EARTH_TOWER_SMALL_DAMAGE_FACTOR = 0.25
SKY_TOWER_WEAPON_TARGETS = "air"
SKY_TOWER_SPLASH_WEAPON_TYPE = "msplash"
SKY_TOWER_SPLASH_TARGETS = "air,enemy,neutral"
SKY_TOWER_FULL_DAMAGE_RADII = (75, 83, 92, 102, 114, 128)
SKY_TOWER_MEDIUM_DAMAGE_RADII = (150, 165, 183, 204, 228, 255)
SKY_TOWER_SMALL_DAMAGE_RADII = (225, 248, 275, 306, 342, 383)
SKY_TOWER_MEDIUM_DAMAGE_FACTOR = 0.50
SKY_TOWER_SMALL_DAMAGE_FACTOR = 0.25
TOWER_EXTRA_ABILITIES = {
    FROST_TOWER_ID: (FROST_ATTACK_ABILITY_ID,),
    FIRE_TOWER_ID: (INCINERATE_MARKER_ABILITY_ID,),
    "hB09": (
        DEATH_TOWER_DETECTION_ABILITY_ID,
        FIRE_BURN_ABILITY_ID,
    ),
}
TOWER_BUILD_COSTS = {
    "hB0A": (145, 55),
    "hB0B": (165, 65),
    "hB07": (175, 70),
    "hB08": (195, 80),
    "hB09": (220, 95),
}
RESOURCE_MODE_AUTO = "auto"
RESOURCE_MODE_GOLD_LUMBER = "gold_lumber"
RESOURCE_MODE_GOLD_ONLY = "gold_only"
RESOURCE_MODE_CHOICES = (
    RESOURCE_MODE_AUTO,
    RESOURCE_MODE_GOLD_LUMBER,
    RESOURCE_MODE_GOLD_ONLY,
)
LUMBER_TO_GOLD_RATE = 2
FIRE_BURN_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNTheBlackArrowOnOff.blp"
)
TOWER_PREVENT_PLACEMENT = "unbuildable"
GOLD_MINE_UNIT_ID = "ngol"
GOLD_MINE_SITE_ID = "hB0H"
GOLD_MINE_BUILD_TIME = 60
GOLD_MINE_MODEL = r"buildings\other\GoldMine\GoldMine"
POWER_FOUNTAIN_UNIT_ID = "nfnp"
POWER_FOUNTAIN_SITE_ID = "hB0I"
POWER_FOUNTAIN_COMPLETION_ABILITY_IDS = ("ACnr", "ANre")
STRATEGIC_BUILD_GOLD = 600
STRATEGIC_BUILD_LUMBER = 300
POWER_FOUNTAIN_BUILD_TIME = 45
STRATEGIC_BUILD_BUTTONS = (
    (GOLD_MINE_SITE_ID, (0, 2), "J"),
    (POWER_FOUNTAIN_SITE_ID, (1, 2), "W"),
)
STRATEGIC_BUILD_TEXT = {
    GOLD_MINE_SITE_ID: (
        ("unam", "金矿"),
        ("utip", "建造金矿"),
        ("utub", ""),
    ),
    POWER_FOUNTAIN_SITE_ID: (
        ("unam", "威能之泉"),
        ("utip", "建造威能之泉"),
        ("utub", ""),
    ),
}


def validate_ui_copy_layout(
    text: str,
    label: str,
    *,
    allow_line_breaks: bool = True,
    allow_empty: bool = False,
) -> None:
    """Reject UI text that violates the maintained tooltip layout rules."""
    if not text or not text.strip():
        if allow_empty:
            return
        raise RuntimeError(label + " UI copy is empty")
    if "\r" in text or "\n" in text or "\\n" in text:
        raise RuntimeError(label + " contains a raw line break")
    if "|n|n|n" in text:
        raise RuntimeError(label + " contains excessive blank lines")
    if not allow_line_breaks and "|n" in text:
        raise RuntimeError(label + " must not contain forced line breaks")
    if re.search(
        r"[\u3400-\u9fff]\s+(?=[0-9()+\-×%])|"
        r"(?<=[0-9()+\-×%])\s+[\u3400-\u9fff]",
        text,
    ):
        raise RuntimeError(
            label + " has whitespace before or after a numeric expression"
        )
    if allow_line_breaks:
        parts = text.split("|n")
        for left, right in zip(parts, parts[1:]):
            if left.rstrip().endswith((",", "，", ";", "；", "、")):
                raise RuntimeError(
                    label + " splits a sentence after punctuation"
                )
            if right.lstrip().startswith((",", "，", ";", "；", "、")):
                raise RuntimeError(
                    label + " splits a sentence before punctuation"
                )
    if len(re.findall(r"\|c[0-9A-Fa-f]{8}", text)) != text.count("|r"):
        raise RuntimeError(label + " has unbalanced color tags")


STRATEGIC_BUILDABLE_IDS = tuple(
    unit_id for unit_id, _position, _hotkey in STRATEGIC_BUILD_BUTTONS
)
BUILDABLE_IDS = ",".join(
    (HUB_ID,)
    + tuple(row[0] for row in TOWER_DEFINITIONS)
    + STRATEGIC_BUILDABLE_IDS
)

BUILD_ICON = r"ReplaceableTextures\CommandButtons\BTNBasicStruct.blp"
HUB_ICON = r"ReplaceableTextures\CommandButtons\BTNArcaneSanctum.blp"
HUB_PATHING_TEXTURE = r"PathTextures\12x12Simple.tga"
HUB_COLLISION_SIZE = 144.0
BUILDING_TECH_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNHumanWatchTower.blp"
)
ROBOT_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNClockwerkGoblin.blp"
)
# RepairWrench.mdx only exists in the Reforged HD/DE layers. Keeping it here
# makes classic graphics fail while loading the map, so repair keeps its
# animation and Repair sound but uses no target-art model.
REPAIR_WRENCH_MODEL = ""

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


def _copy_entry_fields(
    template: dict[str, object],
    new_id: str,
    overrides: dict[str, object],
) -> dict[str, object]:
    mods = [list(mod_data) for mod_data in template["mods"]]
    replaced: set[str] = set()
    for mod_data in mods:
        field_id = str(mod_data[0])
        if field_id in overrides and field_id not in replaced:
            mod_data[4] = overrides[field_id]
            replaced.add(field_id)
    for field_id, value in overrides.items():
        if field_id not in replaced:
            mods.append(mod(field_id, value))
    return {
        "old": template["old"],
        "new": new_id,
        "mods": mods,
    }


def _number(value: object) -> float:
    try:
        return float(str(value).strip())
    except ValueError:
        return 0.0


def normalize_resource_mode(value: str) -> str:
    mode = str(value or RESOURCE_MODE_AUTO).strip().lower()
    if mode not in RESOURCE_MODE_CHOICES:
        raise RuntimeError("unknown resource mode: " + mode)
    return mode


def detect_lumber_economy(source_script: bytes) -> bool:
    """Return true only for maps with positive standard-lumber evidence."""

    text = source_script.decode("latin-1", "replace").lower()
    if "meleestartingresources" in text:
        return True
    if "player_state_resource_lumber" not in text:
        return False
    return any(
        marker in text
        for marker in (
            "setplayerstate",
            "adjustplayerstate",
            "setplayerstatebj",
            "adjustplayerstatebj",
        )
    )


def resolve_resource_mode(
    requested_mode: str,
    source_script: bytes,
) -> str:
    mode = normalize_resource_mode(requested_mode)
    if mode == RESOURCE_MODE_AUTO:
        return (
            RESOURCE_MODE_GOLD_LUMBER
            if detect_lumber_economy(source_script)
            else RESOURCE_MODE_GOLD_ONLY
        )
    return mode


def resource_cost(
    gold: int,
    lumber: int,
    mode: str,
) -> tuple[int, int]:
    normalized = normalize_resource_mode(mode)
    if normalized == RESOURCE_MODE_GOLD_ONLY:
        return gold + lumber * LUMBER_TO_GOLD_RATE, 0
    if normalized == RESOURCE_MODE_AUTO:
        raise RuntimeError("auto resource mode must be resolved first")
    return gold, lumber


def _active_weapon_ranges(row: dict[str, object]) -> list[float]:
    enabled_weapons = int(_number(row.get("weapson", "0")))
    ranges: list[float] = []
    for index, field in enumerate(("rangen1", "rangen2")):
        if not enabled_weapons & (1 << index):
            continue
        attack_range = _number(row.get(field, "0"))
        if attack_range > 0:
            ranges.append(attack_range)
    return ranges


def preset_building_acquire_range(
    row: dict[str, object],
    level_index: int = 0,
) -> float:
    """Preset acquisition for a tower level after maximum range research."""

    return (
        max(_active_weapon_ranges(row), default=0.0)
        + TOWER_LEVEL_RANGE_BONUS[level_index]
        + TOWER_RANGE_TECH_MAX_BONUS
    )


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


def _combat_research_upgrade_entry(
    upgrade_id: str,
    name: str,
    description: str,
    effect_code: str,
    object_values: tuple[float, ...],
    display_values: tuple[float, ...],
    requirements_by_level: tuple[tuple[str, ...], ...],
    icon: str,
    hotkey: str,
    button_pos: tuple[int, int],
    gold_base: int,
    gold_mod: int,
    lumber_base: int,
    lumber_mod: int,
    time_base: int,
    time_mod: int,
) -> dict[str, object]:
    if not (
        len(object_values)
        == len(display_values)
        == len(requirements_by_level)
    ):
        raise ValueError("combat research level tables must have equal length")
    if len(object_values) < 2:
        raise ValueError("combat research must have at least two levels")
    if len(object_values) != len(COMBAT_TECH_LEVEL_PREFIXES):
        raise ValueError("combat research level names must have equal length")
    step = object_values[1] - object_values[0]
    if any(
        abs((right - left) - step) > 1e-9
        for left, right in zip(object_values, object_values[1:])
    ):
        raise ValueError("combat research object values must be linear")

    def display_number(value: float) -> str:
        if float(value).is_integer():
            return str(int(value))
        return ("%.2f" % value).rstrip("0").rstrip(".")

    mods = [
        mod("gbpx", button_pos[0], kind=O.T_INT),
        mod("gbpy", button_pos[1], kind=O.T_INT),
        mod("gcls", "ranged"),
        mod("glvl", len(object_values), kind=O.T_INT),
        mod("gglb", gold_base, kind=O.T_INT),
        mod("gglm", gold_mod, kind=O.T_INT),
        mod("glmb", lumber_base, kind=O.T_INT),
        mod("glmm", lumber_mod, kind=O.T_INT),
        mod("gtib", time_base, kind=O.T_INT),
        mod("gtim", time_mod, kind=O.T_INT),
        mod("gef1", effect_code),
        mod("gba1", object_values[0], kind=O.T_UNREAL),
        mod("gmo1", step, kind=O.T_UNREAL),
        mod("gco1", "-"),
        mod("ginh", 0, kind=O.T_INT),
        mod("glob", 0, kind=O.T_INT),
        mod("grac", "other"),
    ]
    for level, (display_value, requirements) in enumerate(
        zip(display_values, requirements_by_level),
        start=1,
    ):
        if effect_code == "ratr":
            effect_text = "攻击距离 +" + display_number(display_value)
        elif effect_code == "rats":
            effect_text = (
                "攻击速度 +"
                + display_number(display_value * 100.0)
                + "%"
            )
        else:
            raise ValueError("unsupported combat effect: " + effect_code)
        requirement_text = ",".join(requirements)
        level_name = COMBAT_TECH_LEVEL_PREFIXES[level - 1] + name
        level_description = (
            description
            + f"|n当前研发：第 {level}/{len(object_values)} 级。"
            + f"|n本级总效果：{effect_text}。"
            + f"|n研发费用：{gold_base + gold_mod * (level - 1)} 金 / "
            f"{lumber_base + lumber_mod * (level - 1)} 木。"
            + f"|n研发时间：{time_base + time_mod * (level - 1)} 秒。"
        )
        if requirements:
            level_description += "|n额外前置：" + "、".join(
                TOWER_TECH_NAMES.get(ident, ident)
                for ident in requirements
            )
        mods.extend(
            [
                mod("greq", requirement_text, level=level),
                mod(
                    "grqc",
                    len(requirements),
                    kind=O.T_INT,
                    level=level,
                ),
                mod("gnam", level_name, level=level),
                mod("gtp1", level_name, level=level),
                mod("gub1", level_description, level=level),
                mod("gar1", icon, level=level),
                mod("ghk1", hotkey, level=level),
            ]
        )
    return entry("Rhra", upgrade_id, mods)


def _tier_research_upgrade_entry(
    upgrade_id: str,
    name: str,
    hotkey: str,
    button_pos: tuple[int, int],
    gold_cost: int,
    lumber_cost: int,
    research_time: int,
    requirements: tuple[str, ...],
    resource_mode: str,
) -> dict[str, object]:
    gold_cost, lumber_cost = resource_cost(
        gold_cost,
        lumber_cost,
        resource_mode,
    )
    requirement_text = ",".join(requirements)
    requirement_count = len(requirements)
    target_name = name.removesuffix("防御科技").strip()
    description = (
        f"解锁将工程防御塔升级至 {target_name} 等级。"
        f"|n研发费用：{gold_cost} 金 / {lumber_cost} 木。"
        f"|n研发时间：{research_time} 秒。"
    )
    if requirements:
        description += "|n前置科技：" + "、".join(
            TOWER_TECH_NAMES.get(ident, ident)
            for ident in requirements
        )
    return entry(
        "Rhra",
        upgrade_id,
        [
            mod("gbpx", button_pos[0], kind=O.T_INT),
            mod("gbpy", button_pos[1], kind=O.T_INT),
            mod("gcls", "ranged"),
            mod("glvl", 1, kind=O.T_INT),
            mod("gglb", gold_cost, kind=O.T_INT),
            mod("gglm", 0, kind=O.T_INT),
            mod("glmb", lumber_cost, kind=O.T_INT),
            mod("glmm", 0, kind=O.T_INT),
            mod("gtib", research_time, kind=O.T_INT),
            mod("gtim", 0, kind=O.T_INT),
            mod("gef1", "-"),
            mod("gba1", 0.0, kind=O.T_UNREAL),
            mod("gmo1", 0.0, kind=O.T_UNREAL),
            mod("gco1", "-"),
            mod("ginh", 0, kind=O.T_INT),
            mod("glob", 0, kind=O.T_INT),
            mod("grac", "other"),
            mod("greq", requirement_text, level=1),
            mod("grqc", requirement_count, kind=O.T_INT, level=1),
            mod("gnam", name, level=1),
            mod("gtp1", name, level=1),
            mod("gub1", description, level=1),
            mod("gar1", BUILDING_TECH_ICON, level=1),
            mod("ghk1", hotkey, level=1),
        ],
    )


def _tower_auth_upgrade_entry() -> dict[str, object]:
    return entry(
        "Rhra",
        TOWER_AUTH_TECH_ID,
        [
            mod("gbpx", 0, kind=O.T_INT),
            mod("gbpy", 0, kind=O.T_INT),
            mod("gcls", "other"),
            mod("glvl", 1, kind=O.T_INT),
            mod("gglb", 0, kind=O.T_INT),
            mod("gglm", 0, kind=O.T_INT),
            mod("glmb", 0, kind=O.T_INT),
            mod("glmm", 0, kind=O.T_INT),
            mod("gtib", 1, kind=O.T_INT),
            mod("gtim", 0, kind=O.T_INT),
            mod("gef1", "-"),
            mod("gba1", 0.0, kind=O.T_UNREAL),
            mod("gmo1", 0.0, kind=O.T_UNREAL),
            mod("gco1", "-"),
            mod("ginh", 1, kind=O.T_INT),
            mod("glob", 0, kind=O.T_INT),
            mod("grac", "other"),
            mod("greq", "", level=1),
            mod("grqc", 0, kind=O.T_INT, level=1),
            mod("gnam", "卓越工程授权", level=1),
            mod("gtp1", "卓越工程授权", level=1),
            mod("gub1", "持有卓越工程终端后自动获得。", level=1),
            mod("gar1", BUILDING_TECH_ICON, level=1),
            mod("ghk1", "", level=1),
        ],
    )


def _tower_level_name(tower_name: str, level_index: int) -> str:
    prefix = TOWER_LEVEL_PREFIXES[level_index]
    return prefix + tower_name if prefix else tower_name


def _format_incinerate_number(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _incinerate_tooltip(level_index: int) -> str:
    return (
        "每次攻击额外造成 "
        f"{_format_incinerate_number(INCINERATE_DAMAGE_PER_STACK[level_index])}"
        " × 当前层数的火焰伤害。"
        "|n4 秒内连续命中同一目标可以叠层，最多 100 层。"
        "|n效果期间目标死亡时爆炸，延迟 "
        f"{_format_incinerate_number(INCINERATE_EXPLOSION_DELAY[level_index])}"
        " 秒："
        "|n内圈 "
        f"{_format_incinerate_number(INCINERATE_FULL_EXPLOSION_RADIUS[level_index])}"
        " 范围造成 "
        f"{_format_incinerate_number(INCINERATE_FULL_EXPLOSION_DAMAGE[level_index])}"
        " 伤害；"
        "|n外圈 "
        f"{_format_incinerate_number(INCINERATE_HALF_EXPLOSION_RADIUS[level_index])}"
        " 范围造成 "
        f"{_format_incinerate_number(INCINERATE_HALF_EXPLOSION_DAMAGE[level_index])}"
        " 伤害。"
        "|n伤害受目标火焰/魔法抗性影响。"
    )


def _tower_level_object_cost(
    tower_id: str,
    level_index: int,
    resource_mode: str,
) -> tuple[int, int]:
    """Return the cumulative target-building cost used by building upgrades."""

    gold, lumber = TOWER_BUILD_COSTS[tower_id]
    total_gold = float(gold)
    total_lumber = float(lumber)
    for index in range(1, level_index + 1):
        rate = TOWER_LEVEL_COST_RATES[index]
        total_gold += gold * rate
        total_lumber += lumber * rate
    return resource_cost(
        int(total_gold + 0.5),
        int(total_lumber + 0.5),
        resource_mode,
    )


def _tower_level_upgrade_displayed_cost(
    tower_id: str,
    level_index: int,
    resource_mode: str,
) -> tuple[int, int]:
    if level_index == 0:
        return _tower_level_object_cost(tower_id, 0, resource_mode)
    current = _tower_level_object_cost(
        tower_id,
        level_index - 1,
        resource_mode,
    )
    target = _tower_level_object_cost(
        tower_id,
        level_index,
        resource_mode,
    )
    return target[0] - current[0], target[1] - current[1]


def _tower_level_damage_plus(tower_id: str, level_index: int) -> int:
    target_average = (
        TOWER_BASE_AVERAGE_DAMAGE[tower_id]
        * TOWER_LEVEL_DAMAGE_RATES[level_index]
    )
    return max(0, int(target_average - 6.0 + 0.5))


def _tower_level_requirements(level_index: int) -> str:
    return ",".join(TOWER_LEVEL_TECH_REQUIREMENTS[level_index])


def _tower_level_upgrade_list(level_index: int) -> str:
    """Apply the visible engineering combat upgrades."""

    del level_index
    return ",".join(
        (
            TOWER_RATE_TECH_ID,
            TOWER_RANGE_TECH_ID,
        )
    )


def _tower_level_extra_abilities(
    tower_id: str,
    level_index: int,
) -> tuple[str, ...]:
    if tower_id == FROST_TOWER_ID:
        return (FROST_ATTACK_ABILITY_IDS[level_index],)
    if tower_id == FIRE_TOWER_ID:
        return (INCINERATE_MARKER_ABILITY_IDS[level_index],)
    if tower_id == DEATH_TOWER_ID:
        return (
            DEATH_TOWER_DETECTION_ABILITY_ID,
            FIRE_BURN_ABILITY_IDS[level_index],
        )
    return ()


def _clone_scaled_ability(
    template: dict[str, object],
    new_id: str,
    name: str,
    rate: float,
    scale_fields: tuple[str, ...],
) -> dict[str, object]:
    mods = []
    for mod_data in template["mods"]:
        copied = list(mod_data)
        field_id = str(copied[0])
        if field_id in {"anam", "atp1"}:
            copied[4] = name
        elif field_id in scale_fields:
            if field_id == "Nic1":
                copied[4] = FIRE_BURN_DAMAGE_BONUSES[
                    TOWER_SKILL_RATES.index(rate)
                ]
            elif field_id == "Nba1":
                copied[4] = FIRE_BURN_DAMAGE_BONUSES[
                    TOWER_SKILL_RATES.index(rate)
                ]
            else:
                copied[4] = round(float(copied[4]) * rate, 4)
        mods.append(copied)
    return {
        "old": template["old"],
        "new": new_id,
        "mods": mods,
    }


def build_object_files(
    game: GameBase,
    unit_table: dict[str, dict[str, object]] | None = None,
    resource_mode: str = RESOURCE_MODE_GOLD_LUMBER,
    refresh_managed: bool = False,
) -> tuple[dict[str, bytes], dict[str, object]]:
    resource_mode = normalize_resource_mode(resource_mode)
    if resource_mode == RESOURCE_MODE_AUTO:
        raise RuntimeError("resource mode must be resolved before object build")
    units = unit_table or game.table("unit")
    abilities_table = game.table("ability")
    missing = [
        ident
        for ident in (
            "ANbu",
            FIRE_BURN_BASE_ID,
            INCINERATE_MARKER_BASE_ID,
            "AIsh",
            ROBOT_OVERTIME_ABILITY_BASE_ID,
            "Ahrp",
            "Ahar",
            "Aflk",
            "Afsh",
            "AInv",
        )
        if ident not in abilities_table
    ]
    tower_ids = tuple(row[0] for row in TOWER_DEFINITIONS)
    all_tower_level_ids = tuple(
        level_id
        for tower_id in tower_ids
        for level_id in TOWER_LEVEL_IDS[tower_id]
    )
    custom_unit_ids = all_tower_level_ids + (
        HUB_ID,
        EXCELLENT_HUB_ID,
        GOLD_MINE_SITE_ID,
        POWER_FOUNTAIN_SITE_ID,
        ROBOT_UNIT_ID,
        EXCELLENT_ROBOT_UNIT_ID,
    )
    tower_base_ids = tuple(row[1] for row in TOWER_DEFINITIONS)
    if len(set(all_tower_level_ids)) != len(all_tower_level_ids):
        raise RuntimeError("工程防御塔等级对象 ID 重复")
    if len(set(tower_base_ids)) != len(tower_base_ids):
        raise RuntimeError("卓越防御塔的原版基础 ID 重复")
    tower_id_collisions = [
        unit_id for unit_id in custom_unit_ids if unit_id in units
    ]
    if tower_id_collisions and not refresh_managed:
        raise RuntimeError(
            "卓越防御塔自定义 ID 与原版或地图单位冲突: "
            + ", ".join(tower_id_collisions)
        )
    for base_id in (
        HUB_BASE_ID,
        ROBOT_BASE_ID,
        POWER_FOUNTAIN_UNIT_ID,
    ) + tower_base_ids:
        if base_id not in units:
            missing.append(base_id)
    if missing:
        raise RuntimeError("缺少基础对象: " + ", ".join(sorted(set(missing))))
    for unit_id, copy_fields in STRATEGIC_BUILD_TEXT.items():
        for field_id, value in copy_fields:
            validate_ui_copy_layout(
                value,
                unit_id + "." + field_id,
                allow_line_breaks=False,
                allow_empty=(field_id == "utub"),
            )

    test_build_ability = entry(
        "ANbu",
        TEST_BUILD_ABILITY_ID,
        [
            mod("anam", "工程部署"),
            mod("atp1", "工程部署", level=1),
            mod(
                "aub1",
                "打开原生建造菜单。|n"
                "可建造："
                + "、".join(row[2] for row in TOWER_DEFINITIONS)
                + "、金矿、威能之泉"
                + "。",
                level=1,
            ),
            mod("aart", BUILD_ICON),
            mod("arar", BUILD_ICON),
            mod("ahky", "B"),
            mod("abpx", 3, kind=O.T_INT),
            mod("abpy", 2, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("achd", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("aord", "build"),
            mod("alev", 1, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
        ],
    )
    build_abilities = []

    hub_gold, hub_lumber = resource_cost(
        HUB_BUILD_GOLD,
        HUB_BUILD_LUMBER,
        resource_mode,
    )
    excellent_hub_gold, excellent_hub_lumber = resource_cost(
        EXCELLENT_HUB_UPGRADE_GOLD,
        EXCELLENT_HUB_UPGRADE_LUMBER,
        resource_mode,
    )
    strategic_gold, strategic_lumber = resource_cost(
        STRATEGIC_BUILD_GOLD,
        STRATEGIC_BUILD_LUMBER,
        resource_mode,
    )

    hub = entry(
        HUB_BASE_ID,
        HUB_ID,
        [
            mod("unam", "|cff6295E3Alpha 工程枢纽|r"),
            mod("utip", "建造 Alpha 工程枢纽"),
            mod(
                "utub",
                "Alpha 工程终端部署的初始工程节点。|n"
                "可研究 Delta 与 Alpha 防御科技，|n"
                "以及射程和射速科技。|n"
                "完成 Alpha 科技并获得卓越终端授权后，|n"
                "可升级为卓越工程枢纽。",
            ),
            mod("uico", HUB_ICON),
            mod(
                "umdl",
                r"buildings\human\ArcaneSanctum\ArcaneSanctum",
            ),
            mod(
                "umd1",
                r"buildings\human\ArcaneSanctum\ArcaneSanctum",
            ),
            mod(
                "umd2",
                r"buildings\human\ArcaneSanctum\ArcaneSanctum",
            ),
            mod(
                "upor",
                r"buildings\human\ArcaneSanctum\ArcaneSanctum",
            ),
            mod("usca", 1.0, kind=O.T_REAL),
            mod("uscb", 1, kind=O.T_INT),
            mod("ussc", 3.75, kind=O.T_REAL),
            mod("uslz", 0.0, kind=O.T_REAL),
            mod("usew", 0, kind=O.T_INT),
            mod("ushb", "ShadowArcaneSanctum"),
            mod("ushr", 1, kind=O.T_INT),
            mod("upat", HUB_PATHING_TEXTURE),
            mod("ucol", HUB_COLLISION_SIZE, kind=O.T_UNREAL),
            mod("uhpm", 500, kind=0),
            mod("uimz", 160.0, kind=O.T_UNREAL),
            mod("uisz", 0.0, kind=O.T_UNREAL),
            mod("ulpz", 60.0, kind=O.T_UNREAL),
            mod("ulpx", 0.0, kind=O.T_UNREAL),
            mod("ulpy", 0.0, kind=O.T_UNREAL),
            mod("ulsz", 0.0, kind=O.T_UNREAL),
            mod("uocc", 0.0, kind=O.T_UNREAL),
            mod("uoct", "Auto"),
            mod("uubs", "HMED"),
            mod("uaen", 0, kind=O.T_INT),
            mod("uabi", ""),
            mod("urac", "human"),
            mod("ubdg", 1, kind=0),
            mod("utyp", "Mechanical"),
            mod("ulev", 1, kind=O.T_INT),
            mod("ustr", 0, kind=O.T_INT),
            mod("uagi", 0, kind=O.T_INT),
            mod("uint", 0, kind=O.T_INT),
            mod("uhot", "E"),
            mod("ubpx", 0, kind=O.T_INT),
            mod("ubpy", 0, kind=O.T_INT),
            mod("ugol", hub_gold, kind=O.T_INT),
            mod("ulum", hub_lumber, kind=O.T_INT),
            mod("ubld", HUB_BUILD_TIME, kind=O.T_INT),
            mod("urqc", 0, kind=O.T_INT),
            mod("ureq", ""),
            mod("upar", ""),
            mod("upap", ""),
            mod("uupt", EXCELLENT_HUB_ID),
            mod("upgr", ""),
            mod("ures", ",".join(ALPHA_HUB_TECH_IDS)),
            mod("utra", ""),
        ],
    )
    excellent_hub = _copy_entry_fields(
        hub,
        EXCELLENT_HUB_ID,
        {
            "unam": "|cff6295E3卓越工程枢纽|r",
            "utip": "卓越工程枢纽",
            "utub": (
                "卓越集团的前线工程与火控节点。"
                "|n可研究全部塔等级解锁及射程、射速科技，"
                "并通过各防御塔自身的升级链强化属性。"
            ),
            "uhot": "U",
            "ubpx": 0,
            "ubpy": 1,
            "ugol": excellent_hub_gold,
            "ulum": excellent_hub_lumber,
            "ubld": EXCELLENT_HUB_UPGRADE_TIME,
            "ureq": "R0ER,R0EV",
            "urqc": 2,
            "uupt": "",
            "ures": ",".join(VISIBLE_TOWER_TECH_IDS),
        },
    )
    gold_mine_site = entry(
        HUB_BASE_ID,
        GOLD_MINE_SITE_ID,
        [
            mod("unam", "金矿"),
            mod("utip", "建造金矿"),
            mod("utub", ""),
            mod(
                "uico",
                r"ReplaceableTextures\CommandButtons\BTNGoldMine.blp",
            ),
            mod("umdl", GOLD_MINE_MODEL),
            mod("umd1", GOLD_MINE_MODEL),
            mod("umd2", GOLD_MINE_MODEL),
            mod("upor", GOLD_MINE_MODEL),
            mod("usca", 1.0, kind=O.T_REAL),
            mod("uscb", 1, kind=O.T_INT),
            mod("ussc", 5.0, kind=O.T_REAL),
            mod("uslz", 0.0, kind=O.T_REAL),
            mod("usew", 0, kind=O.T_INT),
            mod("ushb", "BuildingShadowLarge"),
            mod("ushr", 1, kind=O.T_INT),
            mod("upat", r"PathTextures\16x16Goldmine.tga"),
            mod("ucol", 50.0, kind=O.T_UNREAL),
            mod("uhpm", 150000, kind=O.T_INT),
            mod("uarm", "Wood"),
            mod("udty", "fort"),
            mod("uimz", 160.0, kind=O.T_UNREAL),
            mod("uisz", 0.0, kind=O.T_UNREAL),
            mod("ulpz", 60.0, kind=O.T_UNREAL),
            mod("ulpx", 0.0, kind=O.T_UNREAL),
            mod("ulpy", 0.0, kind=O.T_UNREAL),
            mod("ulsz", 0.0, kind=O.T_UNREAL),
            mod("uocc", 0.0, kind=O.T_UNREAL),
            mod("uoct", "Auto"),
            mod("uubs", "HMED"),
            mod("uaen", 0, kind=O.T_INT),
            mod("uabi", ""),
            mod("urac", "human"),
            mod("ubdg", 1, kind=O.T_INT),
            mod("utyp", "Mechanical"),
            mod("ulev", 1, kind=O.T_INT),
            mod("ustr", 0, kind=O.T_INT),
            mod("uagi", 0, kind=O.T_INT),
            mod("uint", 0, kind=O.T_INT),
            mod("uhot", "J"),
            mod("ubpx", 0, kind=O.T_INT),
            mod("ubpy", 2, kind=O.T_INT),
            mod("ugol", strategic_gold, kind=O.T_INT),
            mod("ulum", strategic_lumber, kind=O.T_INT),
            mod("ubld", GOLD_MINE_BUILD_TIME, kind=O.T_INT),
            mod("urqc", 0, kind=O.T_INT),
            mod("ureq", ""),
            mod("upar", ""),
            mod("upap", TOWER_PREVENT_PLACEMENT),
            mod("uupt", ""),
            mod("upgr", ""),
            mod("ures", ""),
            mod("utra", ""),
        ],
    )
    power_fountain_site = entry(
        POWER_FOUNTAIN_UNIT_ID,
        POWER_FOUNTAIN_SITE_ID,
        [
            mod("unam", "威能之泉"),
            mod("utip", "建造威能之泉"),
            mod("utub", ""),
            mod("uabi", "Avul"),
            mod("uhot", "W"),
            mod("ubpx", 1, kind=O.T_INT),
            mod("ubpy", 2, kind=O.T_INT),
            mod("ugol", strategic_gold, kind=O.T_INT),
            mod("ulum", strategic_lumber, kind=O.T_INT),
            mod("ubld", POWER_FOUNTAIN_BUILD_TIME, kind=O.T_INT),
            mod("ubui", ""),
            mod("uupt", ""),
            mod("upgr", ""),
            mod("ures", ""),
            mod("utra", ""),
        ],
    )

    tower_inventory_abilities = [
        entry(
            "AInv",
            ability_id,
            [
                mod("anam", "工程物品栏"),
                mod("atp1", "工程物品栏", level=1),
                mod(
                    "aub1",
                    f"该防御塔可以携带 {slot_count} 件物品。",
                    level=1,
                ),
                mod(
                    "inv1",
                    slot_count,
                    kind=O.T_INT,
                    level=1,
                    column=1,
                ),
                mod("aite", 0, kind=O.T_INT),
                mod("aher", 0, kind=O.T_INT),
                mod("arac", "other"),
                mod("alev", 1, kind=O.T_INT),
            ],
        )
        for ability_id, slot_count in zip(
            TOWER_INVENTORY_ABILITY_IDS,
            TOWER_ITEM_SLOT_COUNTS,
        )
    ]
    death_detection_ability = entry(
        "AIta",
        DEATH_TOWER_DETECTION_ABILITY_ID,
        [
            mod("anam", "死亡侦测"),
            mod("atp1", "死亡侦测", level=1),
            mod(
                "aub1",
                "获得 1800 夜间视野，|n"
                "并侦测 900 范围内的隐形单位。",
                level=1,
            ),
            mod("aare", 900.0, kind=O.T_UNREAL, level=1),
            mod("Idet", 3, kind=O.T_INT, level=1),
            mod(
                "aart",
                r"ReplaceableTextures\PassiveButtons"
                r"\PASBTNShadeTrueSight.blp",
            ),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("abpx", 0, kind=O.T_INT),
            mod("abpy", 2, kind=O.T_INT),
            mod("alev", 1, kind=O.T_INT),
        ],
    )

    fire_burn_ability = entry(
        FIRE_BURN_BASE_ID,
        FIRE_BURN_ABILITY_ID,
        [
            mod("anam", "火焰攻击"),
            mod("atp1", "火焰攻击", level=1),
            mod(
                "aub1",
                "攻击会以活体烈焰焚烧目标，|n"
                "连续命中会叠加额外伤害，|n"
                "目标死亡时还会引燃周围敌人。",
                level=1,
            ),
            mod("Nba1", 2.0, kind=O.T_UNREAL, level=1, column=1),
            mod("Nba2", 1, kind=O.T_INT, level=1, column=2),
            mod("Nba3", 80.0, kind=O.T_UNREAL, level=1, column=3),
            mod(
                "atar",
                FIRE_BURN_TARGETS_ALLOWED,
                level=1,
            ),
            mod("amcs", 0, kind=O.T_INT, level=1),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 1, kind=O.T_INT),
            mod("arac", "other"),
            mod("aord", FIRE_BURN_ORDER),
            mod("aart", FIRE_BURN_ICON),
            mod("arar", FIRE_BURN_ICON),
            mod("abpx", 0, kind=O.T_INT),
            mod("abpy", 2, kind=O.T_INT),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    for mod_data in fire_burn_ability["mods"]:
        if str(mod_data[0]) in {"anam", "atp1"}:
            mod_data[4] = "黑暗箭"
        elif str(mod_data[0]) == "aub1":
            mod_data[4] = (
                "攻击附加黑暗箭伤害。|n"
                "被命中的非英雄有机单位死亡后会变成骷髅。"
            )
    fire_burn_level_abilities = [fire_burn_ability]
    for level_index in range(1, 6):
        fire_burn_level_abilities.append(
            _clone_scaled_ability(
                fire_burn_ability,
                FIRE_BURN_ABILITY_IDS[level_index],
                "火焰攻击",
                TOWER_SKILL_RATES[level_index],
                ("Nba1",),
            )
        )

    for ability_record in fire_burn_level_abilities:
        for mod_data in ability_record["mods"]:
            if str(mod_data[0]) in {"anam", "atp1"}:
                mod_data[4] = "黑暗箭"
            elif str(mod_data[0]) == "aub1":
                mod_data[4] = (
                    "攻击附加黑暗箭伤害。|n"
                    "被命中的非英雄有机单位死亡后会变成骷髅。"
                )

    liquid_fire_ability = entry(
        INCINERATE_MARKER_BASE_ID,
        INCINERATE_MARKER_ABILITY_ID,
        [
            mod("anam", "液态火焰"),
            mod("atp1", "液态火焰", level=1),
            mod(
                "aub1",
                "攻击会附加持续燃烧，并降低目标攻击速度。",
                level=1,
            ),
            mod("aare", 0.0, kind=O.T_UNREAL, level=1),
            mod("flk1", 0.0, kind=O.T_UNREAL, level=1, column=1),
            mod("flk2", 0.0, kind=O.T_UNREAL, level=1, column=2),
            mod("flk3", 0.0, kind=O.T_UNREAL, level=1, column=3),
            mod("flk4", 0.0, kind=O.T_UNREAL, level=1, column=4),
            mod("flk5", 0.0, kind=O.T_UNREAL, level=1, column=5),
            mod("amcs", 0, kind=O.T_INT, level=1),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("areq", ""),
            mod("arqa", 0, kind=O.T_INT),
            mod("aord", ""),
            mod("ahky", ""),
            mod("aart", INCINERATE_MARKER_ICON),
            mod("arar", INCINERATE_MARKER_ICON),
            mod("abpx", 0, kind=O.T_INT),
            mod("abpy", 2, kind=O.T_INT),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    liquid_fire_level_abilities = [liquid_fire_ability]
    for level_index in range(1, 6):
        cloned = _clone_scaled_ability(
            liquid_fire_ability,
            INCINERATE_MARKER_ABILITY_IDS[level_index],
            "液态火焰",
            TOWER_SKILL_RATES[level_index],
            (),
        )
        liquid_fire_level_abilities.append(cloned)

    for ability_record in liquid_fire_level_abilities:
        for mod_data in ability_record["mods"]:
            if str(mod_data[0]) in {"anam", "atp1"}:
                mod_data[4] = "燃灰"
            elif str(mod_data[0]) == "aub1":
                mod_data[4] = (
                    "连续攻击同一目标会叠加燃灰伤害；"
                    "目标死亡时对周围敌人造成范围伤害。"
                )

    for level_index, ability_record in enumerate(
        liquid_fire_level_abilities
    ):
        for mod_data in ability_record["mods"]:
            if str(mod_data[0]) in {"anam", "atp1"}:
                mod_data[4] = "燃灰"
            elif str(mod_data[0]) == "aub1":
                mod_data[4] = _incinerate_tooltip(level_index)

    robot_summon_buff = entry(
        "BIsh",
        ROBOT_SUMMON_BUFF_ID,
        [
            mod("fnam", "工程机器人"),
            mod("ftip", "工程机器人"),
            mod("fube", "工程机器人的存在时间。"),
            mod("fart", ROBOT_ICON),
        ],
    )
    robot_summon_ability = entry(
        "AIsh",
        ROBOT_SUMMON_ABILITY_ID,
        [
            mod("anam", "部署 Alpha 工程机器人"),
            mod("atp1", "部署 Alpha 工程机器人", level=1),
            mod(
                "aub1",
                "召唤一台 Alpha 工程机器人，持续120秒。"
                "机器人可以建造工程枢纽、五座工程防御塔、金矿与威能之泉，"
                "可修理、采集黄金与木材，并自动施放“奋斗”。",
                level=1,
            ),
            mod("Osf1", ROBOT_UNIT_ID, level=1),
            mod("Osf2", 1, kind=O.T_INT, level=1, column=2),
            mod("abuf", ROBOT_SUMMON_BUFF_ID, level=1),
            mod("adur", 120.0, kind=O.T_UNREAL, level=1),
            mod("acdn", 30.0, kind=O.T_UNREAL, level=1),
            mod("amcs", 0, kind=O.T_INT, level=1),
            mod("aite", 1, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("ahky", "E"),
            mod("abpx", 0, kind=O.T_INT),
            mod("abpy", 0, kind=O.T_INT),
            mod("aart", ROBOT_ICON),
            mod("arar", ROBOT_ICON),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    for mod_data in robot_summon_ability["mods"]:
        if str(mod_data[0]) == "aub1":
            mod_data[4] = (
                "召唤 Alpha 工程机器人，持续120秒。"
                "每名玩家最多1台；每次携带20黄金或木材，"
                "采金耗时0.75秒，伐木伤害2。"
                "可建造工程枢纽、五座工程防御塔、金矿与威能之泉，"
                "也可修理、采集并自动施放“奋斗”。"
            )
    robot_overtime_buff = entry(
        "Bfzy",
        ROBOT_OVERTIME_BUFF_ID,
        [
            mod("fnam", "奋斗"),
            mod("ftip", "奋斗"),
            mod(
                "fube",
                OVERTIME_BUFF_DESCRIPTION,
            ),
            mod("fart", r"ReplaceableTextures\CommandButtons\BTNBloodLust.blp"),
            mod(
                "ftat",
                r"Abilities\Spells\Orc\Bloodlust\BloodlustTarget.mdl,"
                r"Abilities\Spells\Orc\Bloodlust\BloodlustSpecial.mdl",
            ),
            mod("ftac", 2, kind=O.T_INT),
            mod("fta0", "hand,left"),
            mod("fta1", "hand,right"),
        ],
    )
    robot_frenzy_ability = entry(
        ROBOT_OVERTIME_ABILITY_BASE_ID,
        ROBOT_FRENZY_ABILITY_ID,
        [
            mod("anam", "奋斗"),
            mod("atp1", "奋斗", level=1),
            mod(
                "aub1",
                OVERTIME_ABILITY_DESCRIPTION,
                level=1,
            ),
            mod("aart", r"ReplaceableTextures\CommandButtons\BTNBloodLustOn.blp"),
            mod("arar", r"ReplaceableTextures\CommandButtons\BTNBloodLustOn.blp"),
            mod("auar", r"ReplaceableTextures\CommandButtons\BTNBloodLustOff.blp"),
            mod("ahky", "G"),
            mod("auhk", "G"),
            mod(
                "atar",
                "air,ground,friend,organic,mechanical,self,neutral,vuln,invu",
                level=1,
            ),
            mod("abuf", ROBOT_OVERTIME_BUFF_ID, level=1),
            mod("areq", ""),
            mod("arqa", 0, kind=O.T_INT),
            mod("Blo1", 0.50, kind=O.T_UNREAL, level=1, column=1),
            mod("Blo2", 0.20, kind=O.T_UNREAL, level=1, column=2),
            mod("aran", OVERTIME_CAST_RANGE, kind=O.T_UNREAL, level=1),
            mod("adur", 60.0, kind=O.T_UNREAL, level=1),
            mod("acdn", 10.0, kind=O.T_UNREAL, level=1),
            mod("amcs", 0, kind=O.T_INT, level=1),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    robot_repair_ability = entry(
        ROBOT_REPAIR_BASE_ID,
        ROBOT_REPAIR_ABILITY_ID,
        [
            mod("anam", "修理"),
            mod("atp1", "修理", level=1),
            mod(
                "aub1",
                "维修友方机械单位和建筑；建造时会自动维修地基。",
                level=1,
            ),
            mod("aart", r"ReplaceableTextures\CommandButtons\BTNRepairOn.blp"),
            mod("arar", r"ReplaceableTextures\CommandButtons\BTNRepairOn.blp"),
            mod("aani", "attack"),
            mod("atat", REPAIR_WRENCH_MODEL),
            mod("atac", 1, kind=O.T_INT),
            mod("ata0", "origin"),
            mod("aefl", "Repair"),
            mod(
                "atar",
                "mechanical,friend,ground,air,structure,bridge,"
                "alive,dead,invu,vuln",
                level=1,
            ),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    robot_harvest_ability = entry(
        ROBOT_HARVEST_BASE_ID,
        ROBOT_HARVEST_ABILITY_ID,
        [
            mod("anam", "工程采集"),
            mod("atp1", "工程采集", level=1),
            mod(
                "aub1",
                "采集黄金或木材，每次携带 20 资源；|n"
                "采金耗时 0.75 秒，伐木效率提高。",
                level=1,
            ),
            mod(
                "aart",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod(
                "arar",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod("aani", "attack"),
            mod("adur", 0.75, kind=O.T_UNREAL, level=1),
            mod("Har1", 2, kind=O.T_INT, level=1, column=1),
            mod("Har2", 20, kind=O.T_INT, level=1, column=2),
            mod("Har3", 20, kind=O.T_INT, level=1, column=3),
            mod("aran", 116.0, kind=O.T_UNREAL, level=1),
            mod("atar", "tree,alive,dead", level=1),
            mod("ahky", "G"),
            mod("abpx", 3, kind=O.T_INT),
            mod("abpy", 1, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    excellent_robot_harvest_ability = _copy_entry_fields(
        robot_harvest_ability,
        EXCELLENT_ROBOT_HARVEST_ABILITY_ID,
        {
            "anam": "卓越工程采集",
            "atp1": "卓越工程采集",
            "aub1": (
                "采集黄金或木材，每次携带 30 资源；|n"
                "采金耗时 0.5 秒，伐木伤害为 3。"
            ),
            "adur": 0.5,
            "Har1": 3,
            "Har2": 30,
            "Har3": 30,
        },
    )
    overtime_worker_harvest_ability = entry(
        "Ahar",
        OVERTIME_WORKER_HARVEST_ABILITY_ID,
        [
            mod("anam", "奋斗采集"),
            mod("atp1", "奋斗采集", level=1),
            mod(
                "aub1",
                "在奋斗状态下采集黄金或木材。|n"
                "伐木伤害、木材携带量和黄金携带量提高 100%。",
                level=1,
            ),
            mod(
                "aart",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod(
                "arar",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod("aani", "attack"),
            mod("adur", 1.1, kind=O.T_UNREAL, level=1),
            mod("Har1", 2, kind=O.T_INT, level=1, column=1),
            mod("Har2", 20, kind=O.T_INT, level=1, column=2),
            mod("Har3", 20, kind=O.T_INT, level=1, column=3),
            mod("aran", 116.0, kind=O.T_UNREAL, level=1),
            mod("atar", "tree,alive,dead", level=1),
            mod("ahky", "G"),
            mod("abpx", 3, kind=O.T_INT),
            mod("abpy", 1, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    overtime_ghoul_harvest_ability = entry(
        "Ahrl",
        OVERTIME_GHOUL_HARVEST_ABILITY_ID,
        [
            mod("anam", "奋斗采集木材"),
            mod("atp1", "奋斗采集木材", level=1),
            mod(
                "aub1",
                "在奋斗状态下采集木材。|n"
                "伐木伤害和木材携带量提高 100%。",
                level=1,
            ),
            mod(
                "aart",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod(
                "arar",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod("aani", "attack"),
            mod("adur", 1.35, kind=O.T_UNREAL, level=1),
            mod("Har1", 4, kind=O.T_INT, level=1, column=1),
            mod("Har2", 40, kind=O.T_INT, level=1, column=2),
            mod("aran", 116.0, kind=O.T_UNREAL, level=1),
            mod("atar", "tree,alive,dead", level=1),
            mod("ahky", "G"),
            mod("abpx", 3, kind=O.T_INT),
            mod("abpy", 1, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    overtime_alpha_harvest_ability = entry(
        "Ahar",
        OVERTIME_ALPHA_HARVEST_ABILITY_ID,
        [
            mod("anam", "工程奋斗采集"),
            mod("atp1", "工程奋斗采集", level=1),
            mod(
                "aub1",
                "Alpha 工程机器人在奋斗状态下采集。|n"
                "伐木伤害、木材携带量和黄金携带量提高 100%。",
                level=1,
            ),
            mod(
                "aart",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod(
                "arar",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod("aani", "attack"),
            mod("adur", 0.75, kind=O.T_UNREAL, level=1),
            mod("Har1", 4, kind=O.T_INT, level=1, column=1),
            mod("Har2", 40, kind=O.T_INT, level=1, column=2),
            mod("Har3", 40, kind=O.T_INT, level=1, column=3),
            mod("aran", 116.0, kind=O.T_UNREAL, level=1),
            mod("atar", "tree,alive,dead", level=1),
            mod("ahky", "G"),
            mod("abpx", 3, kind=O.T_INT),
            mod("abpy", 1, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    overtime_excellent_harvest_ability = entry(
        "Ahar",
        OVERTIME_EXCELLENT_HARVEST_ABILITY_ID,
        [
            mod("anam", "卓越工程奋斗采集"),
            mod("atp1", "卓越工程奋斗采集", level=1),
            mod(
                "aub1",
                "卓越工程机器人在奋斗状态下采集。|n"
                "伐木伤害、木材携带量和黄金携带量提高 100%。",
                level=1,
            ),
            mod(
                "aart",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod(
                "arar",
                r"ReplaceableTextures\CommandButtons\BTNGatherGold.blp",
            ),
            mod("aani", "attack"),
            mod("adur", 0.5, kind=O.T_UNREAL, level=1),
            mod("Har1", 6, kind=O.T_INT, level=1, column=1),
            mod("Har2", 60, kind=O.T_INT, level=1, column=2),
            mod("Har3", 60, kind=O.T_INT, level=1, column=3),
            mod("aran", 116.0, kind=O.T_UNREAL, level=1),
            mod("atar", "tree,alive,dead", level=1),
            mod("ahky", "G"),
            mod("abpx", 3, kind=O.T_INT),
            mod("abpy", 1, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "other"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    sky_splash_ability = entry(
        "Aflk",
        SKY_SPLASH_ABILITY_ID,
        [
            mod("anam", "天怒弹幕"),
            mod("atp1", "天怒弹幕", level=1),
            mod(
                "aub1",
                "攻击空中目标时造成范围伤害。|n"
                "主目标承受全额伤害；|n"
                "近距离空中单位额外承受约 50% 伤害。",
                level=1,
            ),
            mod("aare", 75.0, kind=O.T_UNREAL, level=1),
            mod("flk1", 150.0, kind=O.T_UNREAL, level=1, column=1),
            mod("flk2", 325.0, kind=O.T_UNREAL, level=1, column=2),
            mod("flk3", 7.0, kind=O.T_UNREAL, level=1, column=3),
            mod("flk4", 6.0, kind=O.T_UNREAL, level=1, column=4),
            mod("flk5", 5.0, kind=O.T_UNREAL, level=1, column=5),
            mod("areq", ""),
            mod("arqa", 0, kind=O.T_INT),
            mod("abpx", 0, kind=O.T_INT),
            mod("abpy", 2, kind=O.T_INT),
            mod("aubx", 0, kind=O.T_INT),
            mod("auby", 0, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "human"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    earth_splash_ability = entry(
        "Afsh",
        EARTH_SPLASH_ABILITY_ID,
        [
            mod("anam", "地怒破片"),
            mod("atp1", "地怒破片", level=1),
            mod(
                "aub1",
                "可攻击地面单位、建筑与树木。|n"
                "攻击地面单位和建筑时造成范围伤害。|n"
                "主目标承受全额伤害；|n"
                "近距离地面单位额外承受约 50% 伤害。",
                level=1,
            ),
            mod("aare", 100.0, kind=O.T_UNREAL, level=1),
            mod("flk1", 225.0, kind=O.T_UNREAL, level=1, column=1),
            mod("flk2", 275.0, kind=O.T_UNREAL, level=1, column=2),
            mod("flk3", 25.0, kind=O.T_UNREAL, level=1, column=3),
            mod("flk4", 15.0, kind=O.T_UNREAL, level=1, column=4),
            mod("flk5", 10.0, kind=O.T_UNREAL, level=1, column=5),
            mod("areq", ""),
            mod("arqa", 0, kind=O.T_INT),
            mod("abpx", 0, kind=O.T_INT),
            mod("abpy", 2, kind=O.T_INT),
            mod("aubx", 0, kind=O.T_INT),
            mod("auby", 0, kind=O.T_INT),
            mod("aite", 0, kind=O.T_INT),
            mod("aher", 0, kind=O.T_INT),
            mod("arac", "human"),
            mod("alev", 1, kind=O.T_INT),
        ],
    )
    sky_splash_level_abilities = [sky_splash_ability]
    earth_splash_level_abilities = [earth_splash_ability]
    for level_index in range(1, 6):
        sky_splash_level_abilities.append(
            _clone_scaled_ability(
                sky_splash_ability,
                SKY_SPLASH_ABILITY_IDS[level_index],
                "天怒齐射",
                TOWER_SKILL_RATES[level_index],
                ("aare", "flk1", "flk2", "flk3", "flk4", "flk5"),
            )
        )
        earth_splash_level_abilities.append(
            _clone_scaled_ability(
                earth_splash_ability,
                EARTH_SPLASH_ABILITY_IDS[level_index],
                "地怒裂片",
                TOWER_SKILL_RATES[level_index],
                ("aare", "flk1", "flk2", "flk3", "flk4", "flk5"),
            )
        )
    frost_attack_level_abilities = []
    frost_duration = (3.0, 3.5, 4.0, 4.5, 5.0, 6.0)
    frost_hero_duration = (3.0, 3.0, 3.5, 4.0, 4.5, 5.0)
    for level_index, ability_id in enumerate(FROST_ATTACK_ABILITY_IDS):
        frost_attack_level_abilities.append(
            entry(
                FROST_ATTACK_ABILITY_ID,
                ability_id,
                [
                    mod("anam", "冰霜攻击", level=1),
                    mod("atp1", "冰霜攻击", level=1),
                    mod(
                        "aub1",
                        "攻击降低目标移动速度，"
                        f"持续 {frost_duration[level_index]:g} 秒。",
                        level=1,
                    ),
                    mod(
                        "adur",
                        frost_duration[level_index],
                        kind=O.T_UNREAL,
                        level=1,
                    ),
                    mod(
                        "ahdu",
                        frost_hero_duration[level_index],
                        kind=O.T_UNREAL,
                        level=1,
                    ),
                    mod("alev", 1, kind=O.T_INT),
                ],
            )
        )
    robot_unit = entry(
        ROBOT_BASE_ID,
        ROBOT_UNIT_ID,
        [
            mod("unam", "Alpha 工程机器人"),
            mod("utip", "Alpha 工程机器人"),
            mod("uico", ROBOT_ICON),
            mod("urac", "human"),
            mod("ubdg", 0, kind=O.T_INT),
            mod("utyp", "Peon,Mechanical"),
            mod("ulev", 1, kind=O.T_INT),
            mod(
                "uabi",
                f"{ROBOT_HARVEST_ABILITY_ID},"
                f"{TEST_BUILD_ABILITY_ID},{ROBOT_FRENZY_ABILITY_ID},"
                f"{ROBOT_REPAIR_ABILITY_ID}",
            ),
            mod("umvs", ROBOT_MOVE_SPEED, kind=O.T_INT),
            mod("uacq", 0.0, kind=O.T_UNREAL),
            mod("ucol", 16.0, kind=O.T_UNREAL),
            mod("ubui", BUILDABLE_IDS),
            mod("uupt", ""),
            mod("upgr", ""),
        ],
    )
    excellent_robot_unit = entry(
        ROBOT_BASE_ID,
        EXCELLENT_ROBOT_UNIT_ID,
        [
            mod("unam", "卓越工程机器人"),
            mod("utip", "卓越工程机器人"),
            mod("uico", ROBOT_ICON),
            mod("urac", "human"),
            mod("ubdg", 0, kind=O.T_INT),
            mod("utyp", "Peon,Mechanical"),
            mod("ulev", 1, kind=O.T_INT),
            mod(
                "uabi",
                f"{EXCELLENT_ROBOT_HARVEST_ABILITY_ID},"
                f"{TEST_BUILD_ABILITY_ID},{ROBOT_FRENZY_ABILITY_ID},"
                f"{ROBOT_REPAIR_ABILITY_ID}",
            ),
            mod("umvs", EXCELLENT_ROBOT_MOVE_SPEED, kind=O.T_INT),
            mod("uacq", 0.0, kind=O.T_UNREAL),
            mod("ucol", 16.0, kind=O.T_UNREAL),
            mod("ubui", BUILDABLE_IDS),
            mod("uupt", ""),
            mod("upgr", ""),
        ],
    )

    custom_units = [
        robot_unit,
        excellent_robot_unit,
        hub,
        excellent_hub,
        gold_mine_site,
        power_fountain_site,
    ]
    unit_overrides = []
    for tower_id, base_id, tower_name, tower_tip, hotkey, position in (
        TOWER_DEFINITIONS
    ):
        level_ids = TOWER_LEVEL_IDS[tower_id]
        base_row = units[base_id]
        for level_index, level_id in enumerate(level_ids):
            level_name = _tower_level_name(tower_name, level_index)
            level_tip = (
                tower_tip
                if level_index == 0
                else "升级到" + level_name
            )
            gold_cost, lumber_cost = _tower_level_object_cost(
                tower_id,
                level_index,
                resource_mode,
            )
            requirements = _tower_level_requirements(level_index)
            next_id = (
                level_ids[level_index + 1]
                if level_index + 1 < len(level_ids)
                else ""
            )
            base_hp = _number(base_row.get("hp", "0"))
            base_cool = _number(base_row.get("cool1", "1"))
            base_armor = _number(base_row.get("def", "0"))
            level_tooltip = (
                "工程终端授权的防御设施。"
                "|n可研究防御科技并单独升级。"
                f"|n可携带 {TOWER_ITEM_SLOT_COUNTS[level_index]} 件物品。"
            )
            if tower_id == DEATH_TOWER_ID:
                level_tooltip += (
                    f"|n夜间视野 {DEATH_TOWER_NIGHT_SIGHT}，"
                    "并在 900 范围侦测隐形。"
                )
            level_tech_list = _tower_level_upgrade_list(level_index)
            level_cooldown = (
                base_cool / TOWER_LEVEL_ATTACK_RATES[level_index]
            )
            tower_mods = [
                mod("unam", level_name),
                mod("utip", level_tip),
                mod("utub", level_tooltip),
                mod(
                    "uhot",
                    hotkey if level_index == 0 else "U",
                ),
                mod(
                    "ubpx",
                    position[0] if level_index == 0 else 0,
                    kind=O.T_INT,
                ),
                mod(
                    "ubpy",
                    position[1] if level_index == 0 else 1,
                    kind=O.T_INT,
                ),
                mod("urac", "human"),
                mod("ubdg", 1, kind=O.T_INT),
                mod("utyp", "Mechanical"),
                mod(
                    "ubld",
                    TOWER_LEVEL_BUILD_TIMES[level_index],
                    kind=O.T_INT,
                ),
                mod("ugol", gold_cost, kind=O.T_INT),
                mod("ulum", lumber_cost, kind=O.T_INT),
                mod("ureq", requirements),
                mod(
                    "urqc",
                    len(TOWER_LEVEL_TECH_REQUIREMENTS[level_index]),
                    kind=O.T_INT,
                ),
                mod("uhab", ""),
                mod("uhas", ""),
                mod("uupt", next_id),
                mod("upar", ""),
                mod("upap", TOWER_PREVENT_PLACEMENT),
                mod(
                    "uacq",
                    preset_building_acquire_range(base_row, level_index),
                    kind=O.T_UNREAL,
                ),
                mod("upgr", level_tech_list),
                mod(
                    "ua1r",
                    TOWER_BASE_RANGE[tower_id]
                    + TOWER_LEVEL_RANGE_BONUS[level_index],
                    kind=O.T_UNREAL,
                ),
                mod(
                    "uhpm",
                    int(
                        base_hp
                        * TOWER_LEVEL_HP_RATES[level_index]
                        + 0.5
                    ),
                    kind=O.T_INT,
                ),
                mod(
                    "udef",
                    int(base_armor)
                    + TOWER_LEVEL_ARMOR[level_index],
                    kind=O.T_INT,
                ),
                mod(
                    "ua1b",
                    _tower_level_damage_plus(tower_id, level_index),
                    kind=O.T_INT,
                ),
                mod(
                    "ua1c",
                    level_cooldown,
                    kind=O.T_UNREAL,
                ),
            ]
            if tower_id == SKY_TOWER_ID:
                tower_mods.extend(
                    [
                        mod("ua1g", SKY_TOWER_WEAPON_TARGETS),
                        mod("ua1w", SKY_TOWER_SPLASH_WEAPON_TYPE),
                        mod(
                            "ua1f",
                            SKY_TOWER_FULL_DAMAGE_RADII[level_index],
                            kind=O.T_INT,
                        ),
                        mod(
                            "ua1h",
                            SKY_TOWER_MEDIUM_DAMAGE_RADII[level_index],
                            kind=O.T_INT,
                        ),
                        mod(
                            "ua1q",
                            SKY_TOWER_SMALL_DAMAGE_RADII[level_index],
                            kind=O.T_INT,
                        ),
                        mod(
                            "uhd1",
                            SKY_TOWER_MEDIUM_DAMAGE_FACTOR,
                            kind=O.T_UNREAL,
                        ),
                        mod(
                            "uqd1",
                            SKY_TOWER_SMALL_DAMAGE_FACTOR,
                            kind=O.T_UNREAL,
                        ),
                        mod("ua1p", SKY_TOWER_SPLASH_TARGETS),
                        mod("udl1", 0.0, kind=O.T_UNREAL),
                        mod("usd1", 0.0, kind=O.T_UNREAL),
                        mod("usr1", 0.0, kind=O.T_UNREAL),
                    ]
                )
            elif tower_id == EARTH_TOWER_ID:
                tower_mods.extend(
                    [
                        mod("ua1g", EARTH_TOWER_WEAPON_TARGETS),
                        mod("ua1w", EARTH_TOWER_SPLASH_WEAPON_TYPE),
                        mod(
                            "ua1f",
                            EARTH_TOWER_FULL_DAMAGE_RADII[level_index],
                            kind=O.T_INT,
                        ),
                        mod(
                            "ua1h",
                            EARTH_TOWER_MEDIUM_DAMAGE_RADII[level_index],
                            kind=O.T_INT,
                        ),
                        mod(
                            "ua1q",
                            EARTH_TOWER_SMALL_DAMAGE_RADII[level_index],
                            kind=O.T_INT,
                        ),
                        mod(
                            "uhd1",
                            EARTH_TOWER_MEDIUM_DAMAGE_FACTOR,
                            kind=O.T_UNREAL,
                        ),
                        mod(
                            "uqd1",
                            EARTH_TOWER_SMALL_DAMAGE_FACTOR,
                            kind=O.T_UNREAL,
                        ),
                        mod("ua1p", EARTH_TOWER_SPLASH_TARGETS),
                        mod("udl1", 0.0, kind=O.T_UNREAL),
                        mod("usd1", 0.0, kind=O.T_UNREAL),
                        mod("usr1", 0.0, kind=O.T_UNREAL),
                    ]
                )
            if tower_id == DEATH_TOWER_ID:
                tower_mods.append(
                    mod(
                        "usin",
                        DEATH_TOWER_NIGHT_SIGHT,
                        kind=O.T_INT,
                    )
                )
            extra_abilities = _tower_level_extra_abilities(
                tower_id,
                level_index,
            )
            level_abilities = (
                TOWER_INVENTORY_ABILITY_IDS[level_index],
            ) + tuple(extra_abilities or ())
            tower_mods.append(
                mod(
                    "uabi",
                    append_ids(
                        base_row.get("abillist"),
                        level_abilities,
                    ),
                )
            )
            custom_units.append(
                entry(
                    base_id,
                    level_id,
                    tower_mods,
                )
            )

    range_gold_base, range_lumber_base = resource_cost(
        100,
        75,
        resource_mode,
    )
    range_gold_mod, range_lumber_mod = resource_cost(
        100,
        25,
        resource_mode,
    )
    speed_gold_base, speed_lumber_base = resource_cost(
        125,
        100,
        resource_mode,
    )
    speed_gold_mod, speed_lumber_mod = resource_cost(
        40,
        25,
        resource_mode,
    )
    tower_tier_upgrades = [
        _tier_research_upgrade_entry(
            upgrade_id,
            name,
            hotkey,
            button_pos,
            gold_cost,
            lumber_cost,
            research_time,
            requirements,
            resource_mode,
        )
        for (
            upgrade_id,
            name,
            hotkey,
            button_pos,
            gold_cost,
            lumber_cost,
            research_time,
            requirements,
        ) in TOWER_TECH_DEFINITIONS
    ]
    range_tech = _combat_research_upgrade_entry(
        TOWER_RANGE_TECH_ID,
        "工程射程校准",
        "逐级扩展全部工程防御塔的武器射程。",
        "ratr",
        TOWER_RANGE_TECH_VALUES,
        TOWER_RANGE_TECH_VALUES,
        ((),) * len(TOWER_RANGE_TECH_VALUES),
        BUILDING_TECH_ICON,
        "R",
        (1, 1),
        range_gold_base,
        range_gold_mod,
        range_lumber_base,
        range_lumber_mod,
        30,
        10,
    )
    rate_tech = _combat_research_upgrade_entry(
        TOWER_RATE_TECH_ID,
        "工程射速校准",
        "逐级提升全部工程防御塔的攻击速度，无额外前置。",
        "rats",
        TOWER_RATE_TECH_VALUES,
        TOWER_RATE_TECH_VALUES,
        ((),) * len(TOWER_RATE_TECH_VALUES),
        BUILDING_TECH_ICON,
        "F",
        (2, 1),
        speed_gold_base,
        speed_gold_mod,
        speed_lumber_base,
        speed_lumber_mod,
        45,
        10,
    )
    tower_auth_upgrade = _tower_auth_upgrade_entry()

    files = {
        "war3map.w3a": O.build_bytes(
            2,
            [],
            [
                test_build_ability,
                fire_burn_ability,
                liquid_fire_ability,
                robot_summon_ability,
                robot_frenzy_ability,
                robot_repair_ability,
                robot_harvest_ability,
                excellent_robot_harvest_ability,
                overtime_worker_harvest_ability,
                overtime_ghoul_harvest_ability,
                overtime_alpha_harvest_ability,
                overtime_excellent_harvest_ability,
                sky_splash_ability,
                earth_splash_ability,
                *sky_splash_level_abilities[1:],
                *earth_splash_level_abilities[1:],
                *fire_burn_level_abilities[1:],
                *liquid_fire_level_abilities[1:],
                *frost_attack_level_abilities,
                *tower_inventory_abilities,
                death_detection_ability,
            ],
            "w3a",
        ),
        "war3map.w3t": O.build_bytes(2, [], [], "w3t"),
        "war3map.w3h": O.build_bytes(
            2,
            [],
            [robot_summon_buff, robot_overtime_buff],
            "w3h",
        ),
        "war3map.w3u": O.build_bytes(
            2,
            unit_overrides,
            custom_units,
            "w3u",
        ),
        "war3map.w3q": O.build_bytes(
            2,
            [],
            [
                *tower_tier_upgrades,
                range_tech,
                rate_tech,
                tower_auth_upgrade,
            ],
            "w3q",
        ),
    }
    summary = {
        "robot": ROBOT_UNIT_ID,
        "unit_overrides": len(unit_overrides),
        "custom_units": len(custom_units),
        "tower_levels": {
            tower_id: list(TOWER_LEVEL_IDS[tower_id])
            for tower_id, *_rest in TOWER_DEFINITIONS
        },
        "buildable": BUILDABLE_IDS,
        "resource_mode": resource_mode,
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
            else BUILD_UNIT_IDS + LEGACY_BUILD_LIST_IDS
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


ROBOT_SCRIPT_MODULE = r"""
// ==== ENGINEERING ROBOT SINGLETON START ====
function EEB_IsAlphaRobotType takes integer unitType returns boolean
    return unitType == 'hB0D'
endfunction

function EEB_IsExcellentRobotType takes integer unitType returns boolean
    return unitType == 'hB0F'
endfunction

function EEB_IsRobotType takes integer unitType returns boolean
    return EEB_IsAlphaRobotType(unitType) or EEB_IsExcellentRobotType(unitType)
endfunction

function EEB_OvertimeCurrentHarvestAbilityId takes unit u returns integer
    if u == null then
        return 0
    elseif GetUnitAbilityLevel(u, 'A1B8') > 0 then
        return 'A1B8'
    elseif GetUnitAbilityLevel(u, 'A1CC') > 0 then
        return 'A1CC'
    elseif GetUnitAbilityLevel(u, 'Ahar') > 0 then
        return 'Ahar'
    elseif GetUnitAbilityLevel(u, 'Ahrl') > 0 then
        return 'Ahrl'
    elseif GetUnitAbilityLevel(u, 'A1CD') > 0 then
        return 'A1CD'
    elseif GetUnitAbilityLevel(u, 'A1CE') > 0 then
        return 'A1CE'
    elseif GetUnitAbilityLevel(u, 'A1CF') > 0 then
        return 'A1CF'
    elseif GetUnitAbilityLevel(u, 'A1D0') > 0 then
        return 'A1D0'
    endif
    return 0
endfunction

function EEB_OvertimeHasHarvestAbility takes unit u returns boolean
    return EEB_OvertimeCurrentHarvestAbilityId(u) != 0
endfunction

function EEB_OvertimeGetHarvestAbilityForId takes unit u, integer abilityId returns ability
    if u == null or abilityId == 0 then
        return null
    endif
    return BlzGetUnitAbility(u, abilityId)
endfunction

function EEB_OvertimeGetHarvestAbility takes unit u returns ability
    return EEB_OvertimeGetHarvestAbilityForId(u, EEB_OvertimeCurrentHarvestAbilityId(u))
endfunction

function EEB_OvertimeIsRobot takes unit u returns boolean
    local integer unitType
    if u == null then
        return false
    endif
    set unitType = GetUnitTypeId(u)
    if unitType == 0 or not EEB_IsRobotType(unitType) then
        return false
    endif
    if GetWidgetLife(u) <= 0.405 then
        return false
    endif
    return true
endfunction

function EEB_OvertimeIsHarvestUnit takes unit u returns boolean
    if u == null or GetWidgetLife(u) <= 0.405 then
        return false
    endif
    return EEB_OvertimeHasHarvestAbility(u)
endfunction

function EEB_OvertimeClockNoOp takes nothing returns nothing
endfunction

// OVERTIME_DIAG_START
function EEB_OvertimeIsWorkOrder takes integer orderId returns boolean
    return orderId == OrderId("harvest") or orderId == OrderId("resumeharvesting")
endfunction

function EEB_OvertimeIsHarvestOrder takes integer orderId returns boolean
    return orderId == OrderId("harvest")
endfunction

function EEB_OvertimeIsReturnOrder takes integer orderId returns boolean
    return orderId != 0 and orderId == OrderId("returnresources")
endfunction

function EEB_OvertimeOrderText takes integer orderId returns string
    local string orderText = OrderId2String(orderId)
    if orderText == "" then
        return "未知(" + I2S(orderId) + ")"
    endif
    return orderText + "(" + I2S(orderId) + ")"
endfunction

function EEB_OvertimeBoolText takes boolean value returns string
    if value then
        return "true"
    endif
    return "false"
endfunction

function EEB_OvertimeLogFlush takes nothing returns nothing
    local integer i = 0
    local integer start = 0
    if EEB_OvertimeLogCount <= 0 then
        set EEB_OvertimeLogDirty = false
        return
    endif
    set start = EEB_OvertimeLogNext - EEB_OvertimeLogCount
    if start < 0 then
        set start = start + 160
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    loop
        exitwhen i >= EEB_OvertimeLogCount
        call Preload(EEB_OvertimeLogLines[ModuloInteger(start + i, 160)])
        set i = i + 1
    endloop
    call PreloadGenEnd("ALAS-OvertimeLog.txt")
    set EEB_OvertimeLogDirty = false
    set EEB_OvertimeLogLastWrite = TimerGetElapsed(EEB_OvertimeClock)
endfunction

function EEB_OvertimeLogToFile takes string message returns nothing
    local integer slot = 0
    set EEB_OvertimeLogSeq = EEB_OvertimeLogSeq + 1
    set slot = ModuloInteger(EEB_OvertimeLogNext, 160)
    set EEB_OvertimeLogLines[slot] = "[OVERTIME " + I2S(EEB_OvertimeLogSeq) + "] t=" + R2S(TimerGetElapsed(EEB_OvertimeClock)) + " " + message
    set EEB_OvertimeLogNext = ModuloInteger(EEB_OvertimeLogNext + 1, 160)
    if EEB_OvertimeLogCount < 160 then
        set EEB_OvertimeLogCount = EEB_OvertimeLogCount + 1
    endif
    set EEB_OvertimeLogDirty = true
endfunction

function EEB_OvertimeTrace takes string message returns nothing // OVERTIME_DIAG
    call EEB_OvertimeLogToFile(message)
endfunction // OVERTIME_DIAG

function EEB_OvertimeQueueOwner takes player owner returns nothing
    local unit robot
    if owner == null then
        return
    endif
    set robot = LoadUnitHandle(EEB_RobotTable, GetHandleId(owner), 0)
    if robot == null then
        set robot = LoadUnitHandle(EEB_RobotTable, GetHandleId(owner), 1)
    endif
    if robot == null then
        return
    endif
    set EEB_OvertimeUrgent[GetPlayerId(owner)] = true
    set robot = null
endfunction

function EEB_OvertimeLog takes string message returns nothing // OVERTIME_DIAG
    call EEB_OvertimeLogToFile(message)
endfunction // OVERTIME_DIAG

function EEB_OvertimeCheckpoint takes string message returns nothing
    call PreloadGenClear()
    call PreloadGenStart()
    call Preload("[EET-SUMMON] " + message)
    call PreloadGenEnd("ALAS-EngineeringSummonLog.txt")
endfunction
// OVERTIME_DIAG_END

function EEB_OvertimeCaptureWorkOrder takes unit u, integer orderId returns nothing
    local integer key
    local destructable tree
    local unit targetUnit
    local real pointX
    local real pointY
    if u == null then
        return
    endif
    set key = GetHandleId(u)
    set tree = GetOrderTargetDestructable()
    set targetUnit = GetOrderTargetUnit()
    set pointX = GetOrderPointX()
    set pointY = GetOrderPointY()
    call SaveInteger(EEB_OvertimeResumeTable, key, 0, orderId)
    call SaveDestructableHandle(EEB_OvertimeResumeTable, key, 1, tree)
    call SaveUnitHandle(EEB_OvertimeResumeTable, key, 2, targetUnit)
    call SaveReal(EEB_OvertimeResumeTable, key, 3, pointX)
    call SaveReal(EEB_OvertimeResumeTable, key, 4, pointY)
    call SaveBoolean(EEB_OvertimeResumeTable, key, 5, tree == null and targetUnit == null)
    set tree = null
    set targetUnit = null
endfunction

function EEB_OvertimeCaptureTrackedHarvestOrder takes unit u returns nothing
    local integer key
    local destructable tree
    local unit targetUnit
    if u == null then
        return
    endif
    set key = GetHandleId(u)
    set tree = LoadDestructableHandle(EEB_OvertimeOrderTable, key, 5)
    set targetUnit = LoadUnitHandle(EEB_OvertimeOrderTable, key, 6)
    if tree != null and GetDestructableTypeId(tree) != 0 then
        call FlushChildHashtable(EEB_OvertimeResumeTable, key)
        call SaveInteger(EEB_OvertimeResumeTable, key, 0, OrderId("harvest"))
        call SaveDestructableHandle(EEB_OvertimeResumeTable, key, 1, tree)
        call EEB_OvertimeTrace("恢复目标更新 " + GetUnitName(u) + " 目标=树木") // OVERTIME_DIAG
    elseif targetUnit != null and GetUnitTypeId(targetUnit) != 0 then
        call FlushChildHashtable(EEB_OvertimeResumeTable, key)
        call SaveInteger(EEB_OvertimeResumeTable, key, 0, OrderId("harvest"))
        call SaveUnitHandle(EEB_OvertimeResumeTable, key, 2, targetUnit)
        call EEB_OvertimeTrace("恢复目标更新 " + GetUnitName(u) + " 目标=" + GetUnitName(targetUnit)) // OVERTIME_DIAG
    endif
    set tree = null
    set targetUnit = null
endfunction

function EEB_OvertimeResumeWork takes unit u returns nothing
    local integer key
    local integer orderId
    local destructable tree
    local unit targetUnit
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set key = GetHandleId(u)
    set orderId = LoadInteger(EEB_OvertimeResumeTable, key, 0)
    if orderId == 0 then
        return
    endif
    set tree = LoadDestructableHandle(EEB_OvertimeResumeTable, key, 1)
    set targetUnit = LoadUnitHandle(EEB_OvertimeResumeTable, key, 2)
    if tree != null and GetDestructableTypeId(tree) != 0 then
        call IssueTargetOrderById(u, orderId, tree)
        call EEB_OvertimeLog("恢复工作：" + GetUnitName(u) + " 目标=树木") // OVERTIME_DIAG
    elseif targetUnit != null and GetUnitTypeId(targetUnit) != 0 then
        call IssueTargetOrderById(u, orderId, targetUnit)
        call EEB_OvertimeLog("恢复工作：" + GetUnitName(u) + " 目标=" + GetUnitName(targetUnit)) // OVERTIME_DIAG
    elseif LoadBoolean(EEB_OvertimeResumeTable, key, 5) then
        call IssuePointOrderById(u, orderId, LoadReal(EEB_OvertimeResumeTable, key, 3), LoadReal(EEB_OvertimeResumeTable, key, 4))
        call EEB_OvertimeLog("恢复工作：" + GetUnitName(u) + " 目标=坐标") // OVERTIME_DIAG
    else
        call IssueImmediateOrderById(u, orderId)
        call EEB_OvertimeLog("恢复工作：" + GetUnitName(u) + " 目标=立即命令") // OVERTIME_DIAG
    endif
    set tree = null
    set targetUnit = null
endfunction

function EEB_OvertimeRemove takes unit u returns nothing
    local integer key
    if u == null then
        return
    endif
    set key = GetHandleId(u)
    if not LoadBoolean(EEB_OvertimeTable, key, 0) then
        return
    endif
    call GroupRemoveUnit(EEB_OvertimeGroup, u)
    call FlushChildHashtable(EEB_OvertimeTable, key)
endfunction

function EEB_OvertimeClearPendingResources takes nothing returns nothing
    local integer i = 0
    loop
        exitwhen i >= bj_MAX_PLAYER_SLOTS
        if EEB_ResourcePendingExpire[i] > 0 and EEB_ResourcePendingExpire[i] <= EEB_OvertimeTick then
            if EEB_ResourceGoldPending[i] > 0 then
                call EEB_OvertimeLog("资源事件超时：玩家=" + GetPlayerName(Player(i)) + " 金币=" + I2S(EEB_ResourceGoldPending[i])) // OVERTIME_DIAG
            endif
            if EEB_ResourceLumberPending[i] > 0 then
                call EEB_OvertimeLog("资源事件超时：玩家=" + GetPlayerName(Player(i)) + " 木材=" + I2S(EEB_ResourceLumberPending[i])) // OVERTIME_DIAG
            endif
            set EEB_ResourceGoldPending[i] = 0
            set EEB_ResourceLumberPending[i] = 0
            set EEB_ResourcePendingExpire[i] = 0
        endif
        set i = i + 1
    endloop
endfunction

function EEB_OvertimeResourceMonitor takes nothing returns boolean
    local player p = GetTriggerPlayer()
    local integer playerId
    local integer currentGold
    local integer currentLumber
    local integer delta
    if p == null then
        set p = null
        return false
    endif
    set playerId = GetPlayerId(p)
    set currentGold = GetPlayerState(p, PLAYER_STATE_RESOURCE_GOLD)
    set currentLumber = GetPlayerState(p, PLAYER_STATE_RESOURCE_LUMBER)
    if currentGold != EEB_ResourceGoldLevel[playerId] then
        set delta = currentGold - EEB_ResourceGoldLevel[playerId]
        set EEB_ResourceGoldLevel[playerId] = currentGold
        if delta > 0 then
            set EEB_ResourceGoldPending[playerId] = EEB_ResourceGoldPending[playerId] + delta
            set EEB_ResourceLastType[playerId] = 1
            set EEB_ResourcePendingExpire[playerId] = EEB_OvertimeTick + 8
            call EEB_OvertimeLog("资源变化：玩家=" + GetPlayerName(p) + " 金币=+" + I2S(delta)) // OVERTIME_DIAG
        endif
    endif
    if currentLumber != EEB_ResourceLumberLevel[playerId] then
        set delta = currentLumber - EEB_ResourceLumberLevel[playerId]
        set EEB_ResourceLumberLevel[playerId] = currentLumber
        if delta > 0 then
            set EEB_ResourceLumberPending[playerId] = EEB_ResourceLumberPending[playerId] + delta
            set EEB_ResourceLastType[playerId] = 2
            set EEB_ResourcePendingExpire[playerId] = EEB_OvertimeTick + 8
            call EEB_OvertimeLog("资源变化：玩家=" + GetPlayerName(p) + " 木材=+" + I2S(delta)) // OVERTIME_DIAG
        endif
    endif
    set p = null
    return false
endfunction

function EEB_OvertimeIsDeliveryFollowupOrder takes integer orderId returns boolean
    return orderId == OrderId("harvest") or orderId == OrderId("resumeharvesting") or orderId == OrderId("smart")
endfunction

function EEB_OvertimeIsNearDeliveryStructure takes unit u returns boolean
    local group nearby = CreateGroup()
    local unit candidate
    local boolean found = false
    call GroupEnumUnitsInRange(nearby, GetUnitX(u), GetUnitY(u), 450.0, null)
    loop
        set candidate = FirstOfGroup(nearby)
        exitwhen candidate == null
        call GroupRemoveUnit(nearby, candidate)
        if GetOwningPlayer(candidate) == GetOwningPlayer(u) and GetWidgetLife(candidate) > 0.405 and IsUnitType(candidate, UNIT_TYPE_STRUCTURE) then
            if GetUnitAbilityLevel(candidate, 'Argl') > 0 or GetUnitAbilityLevel(candidate, 'Arlm') > 0 then
                set found = true
            endif
        endif
    endloop
    call DestroyGroup(nearby)
    set nearby = null
    set candidate = null
    return found
endfunction

function EEB_OvertimeHarvestCapacity takes unit u, integer resourceType returns integer
    local integer abilityId = EEB_OvertimeCurrentHarvestAbilityId(u)
    local ability harvest = EEB_OvertimeGetHarvestAbilityForId(u, abilityId)
    local integer value = 0
    if harvest == null then
        set harvest = null
        return 0
    endif
    if resourceType == 1 then
        set value = BlzGetAbilityIntegerLevelField(harvest, ABILITY_ILF_GOLD_CAPACITY, 0)
    else
        set value = BlzGetAbilityIntegerLevelField(harvest, ABILITY_ILF_LUMBER_CAPACITY, 0)
    endif
    set harvest = null
    return value
endfunction

function EEB_OvertimeGrantResourceBonus takes unit u, integer amount, integer resourceType returns nothing
    local player p = GetOwningPlayer(u)
    local integer playerId = GetPlayerId(p)
    local integer newValue
    local texttag tt
    local string resourceText
    if amount <= 0 then
        set p = null
        return
    endif
    if resourceType == 1 then
        set newValue = GetPlayerState(p, PLAYER_STATE_RESOURCE_GOLD) + amount
        set EEB_ResourceGoldLevel[playerId] = newValue
        call SetPlayerState(p, PLAYER_STATE_RESOURCE_GOLD, newValue)
        set resourceText = "金币"
    else
        set newValue = GetPlayerState(p, PLAYER_STATE_RESOURCE_LUMBER) + amount
        set EEB_ResourceLumberLevel[playerId] = newValue
        call SetPlayerState(p, PLAYER_STATE_RESOURCE_LUMBER, newValue)
        set resourceText = "木材"
    endif
    set tt = CreateTextTag()
    call SetTextTagPos(tt, GetUnitX(u) + 40.0, GetUnitY(u), 64.0)
    call SetTextTagText(tt, "+" + I2S(amount), 0.020)
    if resourceType == 1 then
        call SetTextTagColor(tt, 255, 215, 80, 255)
    else
        call SetTextTagColor(tt, 80, 220, 120, 255)
    endif
    call SetTextTagVelocity(tt, 0.0, 0.02)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.2)
    call SetTextTagFadepoint(tt, 0.8)
    call SetTextTagVisibility(tt, GetLocalPlayer() == p)
    call EEB_OvertimeLog("资源补发：" + GetUnitName(u) + " " + resourceText + "=+" + I2S(amount)) // OVERTIME_DIAG
    set tt = null
    set p = null
endfunction

function EEB_OvertimeTryResourceBonus takes unit u, integer orderId returns nothing
    local integer playerId
    local integer resourceType = 0
    local integer pendingAmount
    local integer capacity
    local integer amount
    local integer bonusAmount
    local destructable orderTree = GetOrderTargetDestructable()
    local unit orderTargetUnit = GetOrderTargetUnit()
    if u == null or not EEB_OvertimeIsDeliveryFollowupOrder(orderId) then
        set orderTree = null
        set orderTargetUnit = null
        return
    endif
    if not EEB_OvertimeIsHarvestUnit(u) then
        set orderTree = null
        set orderTargetUnit = null
        return
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if EEB_ResourceGoldPending[playerId] <= 0 and EEB_ResourceLumberPending[playerId] <= 0 then
        set orderTree = null
        set orderTargetUnit = null
        return
    endif
    if orderTree != null and EEB_ResourceLumberPending[playerId] > 0 then
        set resourceType = 2
    elseif orderTargetUnit != null and EEB_ResourceGoldPending[playerId] > 0 then
        set resourceType = 1
    elseif EEB_ResourceLastType[playerId] == 1 and EEB_ResourceGoldPending[playerId] > 0 then
        set resourceType = 1
    elseif EEB_ResourceLastType[playerId] == 2 and EEB_ResourceLumberPending[playerId] > 0 then
        set resourceType = 2
    elseif EEB_ResourceGoldPending[playerId] > 0 then
        set resourceType = 1
    else
        set resourceType = 2
    endif
    if resourceType == 1 then
        set pendingAmount = EEB_ResourceGoldPending[playerId]
    else
        set pendingAmount = EEB_ResourceLumberPending[playerId]
    endif
    set capacity = EEB_OvertimeHarvestCapacity(u, resourceType)
    if capacity <= 0 then
        set orderTree = null
        set orderTargetUnit = null
        return
    endif
    set amount = IMinBJ(capacity, pendingAmount)
    if amount <= 0 then
        set orderTree = null
        set orderTargetUnit = null
        return
    endif
    if resourceType == 1 then
        set EEB_ResourceGoldPending[playerId] = EEB_ResourceGoldPending[playerId] - amount
    else
        set EEB_ResourceLumberPending[playerId] = EEB_ResourceLumberPending[playerId] - amount
    endif
    if EEB_ResourceGoldPending[playerId] <= 0 and EEB_ResourceLumberPending[playerId] <= 0 then
        set EEB_ResourcePendingExpire[playerId] = 0
    endif
    set bonusAmount = amount / 2
    call EEB_OvertimeLog("返还关联：" + GetUnitName(u) + " 类型=" + I2S(resourceType) + " 实收=" + I2S(amount) + " 加成=" + I2S(bonusAmount) + " 奋斗目标=" + EEB_OvertimeBoolText(GetUnitAbilityLevel(u, 'B653') > 0)) // OVERTIME_DIAG
    if bonusAmount > 0 and GetUnitAbilityLevel(u, 'B653') > 0 and EEB_OvertimeIsNearDeliveryStructure(u) then
        call EEB_OvertimeGrantResourceBonus(u, bonusAmount, resourceType)
    endif
    set orderTree = null
    set orderTargetUnit = null
endfunction

function EEB_OvertimeOrderTargetText takes unit u returns string
    local integer key
    local destructable tree
    local unit targetUnit
    if u == null then
        return "无"
    endif
    set key = GetHandleId(u)
    set tree = LoadDestructableHandle(EEB_OvertimeOrderTable, key, 3)
    set targetUnit = LoadUnitHandle(EEB_OvertimeOrderTable, key, 4)
    if tree != null and GetDestructableTypeId(tree) != 0 then
        set targetUnit = null
        return "树木:" + GetDestructableName(tree) + "(" + I2S(GetDestructableTypeId(tree)) + ")"
    elseif targetUnit != null and GetUnitTypeId(targetUnit) != 0 then
        set tree = null
        return "单位:" + GetUnitName(targetUnit) + "(" + I2S(GetUnitTypeId(targetUnit)) + ")"
    endif
    set tree = null
    set targetUnit = null
    return "无"
endfunction

function EEB_OvertimeWorkTargetText takes unit u returns string
    local integer key
    local destructable tree
    local unit targetUnit
    if u == null then
        return "无"
    endif
    set key = GetHandleId(u)
    set tree = LoadDestructableHandle(EEB_OvertimeOrderTable, key, 5)
    set targetUnit = LoadUnitHandle(EEB_OvertimeOrderTable, key, 6)
    if tree != null and GetDestructableTypeId(tree) != 0 then
        set targetUnit = null
        return "树木:" + GetDestructableName(tree) + "(" + I2S(GetDestructableTypeId(tree)) + ")"
    elseif targetUnit != null and GetUnitTypeId(targetUnit) != 0 then
        set tree = null
        return "单位:" + GetUnitName(targetUnit) + "(" + I2S(GetUnitTypeId(targetUnit)) + ")"
    endif
    set tree = null
    set targetUnit = null
    return "无"
endfunction

function EEB_OvertimeWorkTargetDistance takes unit u returns real
    local integer key
    local destructable tree
    local unit targetUnit
    local real deltaX
    local real deltaY
    if u == null then
        return -1.0
    endif
    set key = GetHandleId(u)
    set tree = LoadDestructableHandle(EEB_OvertimeOrderTable, key, 5)
    set targetUnit = LoadUnitHandle(EEB_OvertimeOrderTable, key, 6)
    if tree != null and GetDestructableTypeId(tree) != 0 then
        set deltaX = GetUnitX(u) - GetDestructableX(tree)
        set deltaY = GetUnitY(u) - GetDestructableY(tree)
        set targetUnit = null
        return SquareRoot(deltaX * deltaX + deltaY * deltaY)
    elseif targetUnit != null and GetUnitTypeId(targetUnit) != 0 then
        set deltaX = GetUnitX(u) - GetUnitX(targetUnit)
        set deltaY = GetUnitY(u) - GetUnitY(targetUnit)
        set tree = null
        return SquareRoot(deltaX * deltaX + deltaY * deltaY)
    endif
    set tree = null
    set targetUnit = null
    return -1.0
endfunction

function EEB_OvertimeUnitDistance takes unit first, unit second returns real
    local real deltaX
    local real deltaY
    if first == null or second == null then
        return -1.0
    endif
    if GetUnitTypeId(first) == 0 or GetUnitTypeId(second) == 0 then
        return -1.0
    endif
    set deltaX = GetUnitX(first) - GetUnitX(second)
    set deltaY = GetUnitY(first) - GetUnitY(second)
    return SquareRoot(deltaX * deltaX + deltaY * deltaY)
endfunction

function EEB_OvertimeCurrentTargetMatchesWorkTarget takes unit u returns boolean
    local integer key
    local destructable currentTree
    local unit currentUnit
    local destructable workTree
    local unit workUnit
    local boolean matches
    if u == null then
        return false
    endif
    set key = GetHandleId(u)
    set currentTree = LoadDestructableHandle(EEB_OvertimeOrderTable, key, 3)
    set currentUnit = LoadUnitHandle(EEB_OvertimeOrderTable, key, 4)
    set workTree = LoadDestructableHandle(EEB_OvertimeOrderTable, key, 5)
    set workUnit = LoadUnitHandle(EEB_OvertimeOrderTable, key, 6)
    if currentTree != null and GetDestructableTypeId(currentTree) != 0 then
        set matches = workTree != null and currentTree == workTree
        set currentUnit = null
        set workUnit = null
        set workTree = null
        set currentTree = null
        return matches
    elseif currentUnit != null and GetUnitTypeId(currentUnit) != 0 then
        set matches = workUnit != null and currentUnit == workUnit
        set currentTree = null
        set workTree = null
        set workUnit = null
        set currentUnit = null
        return matches
    endif
    set currentTree = null
    set currentUnit = null
    set workTree = null
    set workUnit = null
    return true
endfunction

function EEB_OvertimeIsAtWorkTarget takes unit u returns boolean
    local real distance = EEB_OvertimeWorkTargetDistance(u)
    return distance >= 0.0 and distance <= 300.0
endfunction

function EEB_OvertimeRecordOrder takes unit u, integer orderId returns nothing
    local integer key
    local destructable tree
    local unit targetUnit
    if u == null or not EEB_OvertimeHasHarvestAbility(u) then
        return
    endif
    set key = GetHandleId(u)
    set tree = GetOrderTargetDestructable()
    set targetUnit = GetOrderTargetUnit()
    call SaveInteger(EEB_OvertimeOrderTable, key, 0, orderId)
    call SaveReal(EEB_OvertimeOrderTable, key, 1, GetOrderPointX())
    call SaveReal(EEB_OvertimeOrderTable, key, 2, GetOrderPointY())
    call RemoveSavedHandle(EEB_OvertimeOrderTable, key, 3)
    call RemoveSavedHandle(EEB_OvertimeOrderTable, key, 4)
    call SaveDestructableHandle(EEB_OvertimeOrderTable, key, 3, tree)
    call SaveUnitHandle(EEB_OvertimeOrderTable, key, 4, targetUnit)
    if EEB_OvertimeIsHarvestOrder(orderId) then
        call SaveBoolean(EEB_OvertimeOrderTable, key, 7, false)
        if tree != null and GetDestructableTypeId(tree) != 0 then
            call RemoveSavedHandle(EEB_OvertimeOrderTable, key, 5)
            call RemoveSavedHandle(EEB_OvertimeOrderTable, key, 6)
            call SaveDestructableHandle(EEB_OvertimeOrderTable, key, 5, tree)
        elseif targetUnit != null and GetUnitTypeId(targetUnit) != 0 then
            call RemoveSavedHandle(EEB_OvertimeOrderTable, key, 5)
            call RemoveSavedHandle(EEB_OvertimeOrderTable, key, 6)
            call SaveUnitHandle(EEB_OvertimeOrderTable, key, 6, targetUnit)
        endif
        call EEB_OvertimeTrace("订单 " + GetUnitName(u) + " 当前=" + EEB_OvertimeOrderText(orderId) + " 工作目标=" + EEB_OvertimeWorkTargetText(u)) // OVERTIME_DIAG
    elseif orderId == OrderId("resumeharvesting") then
        call SaveBoolean(EEB_OvertimeOrderTable, key, 7, false)
        call EEB_OvertimeTrace("订单 " + GetUnitName(u) + " 当前=" + EEB_OvertimeOrderText(orderId) + " 保留工作目标=" + EEB_OvertimeWorkTargetText(u)) // OVERTIME_DIAG
    elseif EEB_OvertimeIsReturnOrder(orderId) then
        call SaveBoolean(EEB_OvertimeOrderTable, key, 7, true)
        call EEB_OvertimeTrace("订单 " + GetUnitName(u) + " 当前=" + EEB_OvertimeOrderText(orderId) + " 返还目标=" + EEB_OvertimeOrderTargetText(u)) // OVERTIME_DIAG
    else
        call SaveBoolean(EEB_OvertimeOrderTable, key, 7, false)
    endif
    set tree = null
    set targetUnit = null
endfunction

function EEB_OvertimeIsReturningResources takes unit u returns boolean
    local integer orderId = GetUnitCurrentOrder(u)
    if EEB_OvertimeIsReturnOrder(orderId) then
        return true
    endif
    if EEB_OvertimeIsWorkOrder(orderId) and not EEB_OvertimeCurrentTargetMatchesWorkTarget(u) then
        return true
    endif
    return LoadBoolean(EEB_OvertimeOrderTable, GetHandleId(u), 7) and not EEB_OvertimeIsAtWorkTarget(u)
endfunction

function EEB_OvertimeIsWorkingHarvester takes unit u returns boolean
    local integer orderId = GetUnitCurrentOrder(u)
    return EEB_OvertimeIsWorkOrder(orderId)
endfunction

function EEB_OvertimeCandidateStatus takes unit u returns string
    local integer orderId = GetUnitCurrentOrder(u)
    if EEB_OvertimeIsReturnOrder(orderId) then
        return "ELIGIBLE"
    endif
    if not EEB_OvertimeIsWorkOrder(orderId) then
        return "NOT_WORK"
    endif
    return "ELIGIBLE"
endfunction

function EEB_OvertimeIsTargetReserved takes unit target returns boolean
    if target == null then
        return true
    endif
    return LoadInteger(EEB_OvertimeReserveTable, GetHandleId(target), 0) > EEB_OvertimeTick
endfunction

function EEB_OvertimeReserveTarget takes unit target returns nothing
    if target == null then
        return
    endif
    call SaveInteger(EEB_OvertimeReserveTable, GetHandleId(target), 0, EEB_OvertimeTick + 8)
endfunction

function EEB_OvertimeCanAutoTarget takes unit caster, unit candidate returns boolean
    local real casterDistance
    if caster == null or candidate == null or candidate == caster then
        return false
    endif
    if GetWidgetLife(candidate) <= 0.405 or GetUnitAbilityLevel(candidate, 'B653') > 0 then
        return false
    endif
    if not IsUnitAlly(candidate, GetOwningPlayer(caster)) then
        return false
    endif
    set casterDistance = EEB_OvertimeUnitDistance(caster, candidate)
    if casterDistance < 0.0 or casterDistance > 600.0 then
        return false
    endif
    return true
endfunction

function EEB_OvertimeApply takes unit u returns nothing
    local integer key
    if not EEB_OvertimeIsHarvestUnit(u) then
        return
    endif
    set key = GetHandleId(u)
    if LoadBoolean(EEB_OvertimeTable, key, 0) then
        return
    endif
    call SaveBoolean(EEB_OvertimeTable, key, 0, true)
    call GroupAddUnit(EEB_OvertimeGroup, u)
    call EEB_OvertimeLog("奋斗登记：" + GetUnitName(u)) // OVERTIME_DIAG
    call EEB_OvertimeResumeWork(u)
endfunction

function EEB_OvertimeTryAutoCast takes unit caster returns nothing
    local integer key
    local integer currentOrderId
    local integer lastOrderId
    local player owner
    local group candidates
    local unit target
    local unit candidate
    local unit workingTarget = null
    local real cooldownRemaining
    local real candidateDistance
    local real bestDistance = 1000000.0
    local real workDistance
    if not EEB_OvertimeIsRobot(caster) or GetUnitAbilityLevel(caster, 'A1B4') <= 0 then
        return
    endif
    set key = GetHandleId(caster)
    if not LoadBoolean(EEB_OvertimeAutoTable, key, 0) then
        return
    endif
    set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(caster, 'A1B4')
    call EEB_OvertimeTrace("自动扫描：机器人=" + GetUnitName(caster) + " 句柄=" + I2S(GetHandleId(caster)) + " 类型=" + I2S(GetUnitTypeId(caster)) + " 当前=" + EEB_OvertimeOrderText(GetUnitCurrentOrder(caster)) + " 剩余冷却=" + R2S(cooldownRemaining)) // OVERTIME_DIAG
    if cooldownRemaining > 0.0 then
        return
    endif
    set owner = GetOwningPlayer(caster)
    set candidates = CreateGroup()
    call GroupEnumUnitsInRange(candidates, GetUnitX(caster), GetUnitY(caster), 800.0, null)
    loop
        set candidate = FirstOfGroup(candidates)
        exitwhen candidate == null
        call GroupRemoveUnit(candidates, candidate)
        if EEB_OvertimeIsHarvestUnit(candidate) and IsUnitAlly(candidate, owner) and GetUnitAbilityLevel(candidate, 'B653') <= 0 then
            set currentOrderId = GetUnitCurrentOrder(candidate)
            set lastOrderId = LoadInteger(EEB_OvertimeOrderTable, GetHandleId(candidate), 0)
            set workDistance = EEB_OvertimeWorkTargetDistance(candidate)
            set candidateDistance = EEB_OvertimeUnitDistance(caster, candidate)
            call EEB_OvertimeTrace("候选 " + GetUnitName(candidate) + " 句柄=" + I2S(GetHandleId(candidate)) + " 类型=" + I2S(GetUnitTypeId(candidate)) + " 当前=" + EEB_OvertimeOrderText(currentOrderId) + " 上次=" + EEB_OvertimeOrderText(lastOrderId) + " 状态=" + EEB_OvertimeCandidateStatus(candidate)) // OVERTIME_DIAG
            call EEB_OvertimeTrace("候选详情 句柄=" + I2S(GetHandleId(candidate)) + " 工作目标=" + EEB_OvertimeWorkTargetText(candidate) + " 最近目标=" + EEB_OvertimeOrderTargetText(candidate) + " 采集点距离=" + R2S(workDistance) + " 施法者距离=" + R2S(candidateDistance)) // OVERTIME_DIAG
            if EEB_OvertimeIsTargetReserved(candidate) then
                call EEB_OvertimeTrace("排除候选 句柄=" + I2S(GetHandleId(candidate)) + "：已由另一台机器人预留") // OVERTIME_DIAG
            elseif EEB_OvertimeCanAutoTarget(caster, candidate) then
                if candidateDistance < bestDistance then
                    set workingTarget = candidate
                    set bestDistance = candidateDistance
                endif
            endif
        endif
        set candidate = null
    endloop
    set target = workingTarget
    if target != null then
        call SaveInteger(EEB_OvertimeAutoTable, key, 2, EEB_OvertimeTick)
        call SaveBoolean(EEB_OvertimeAutoTable, key, 1, false)
        call EEB_OvertimeReserveTarget(target)
        call EEB_OvertimeTrace("自动施法命令：机器人句柄=" + I2S(GetHandleId(caster)) + " 目标=" + GetUnitName(target) + " 目标句柄=" + I2S(GetHandleId(target)) + " 当前=" + EEB_OvertimeOrderText(GetUnitCurrentOrder(target)) + " 工作目标=" + EEB_OvertimeWorkTargetText(target) + " 采集点距离=" + R2S(EEB_OvertimeWorkTargetDistance(target)) + " 施法者距离=" + R2S(EEB_OvertimeUnitDistance(caster, target))) // OVERTIME_DIAG
        call IssueTargetOrderById(caster, OrderId("bloodlust"), target)
    elseif not LoadBoolean(EEB_OvertimeAutoTable, key, 1) then
        call SaveInteger(EEB_OvertimeAutoTable, key, 2, EEB_OvertimeTick - 36)
        call SaveBoolean(EEB_OvertimeAutoTable, key, 1, true)
        call EEB_OvertimeTrace("自动施法：范围内没有符合条件且未奋斗的单位") // OVERTIME_DIAG
    endif
    call DestroyGroup(candidates)
    set candidates = null
    set candidate = null
    set workingTarget = null
    set target = null
    set owner = null
endfunction

function EEB_OvertimeAutoScan takes nothing returns nothing
    local integer i = 0
    local player owner
    local unit robot
    loop
        exitwhen i >= bj_MAX_PLAYERS
        set owner = Player(i)
        set robot = LoadUnitHandle(EEB_RobotTable, GetHandleId(owner), 0)
        if robot != null then
            call EEB_OvertimeTryAutoCast(robot)
        endif
        set robot = LoadUnitHandle(EEB_RobotTable, GetHandleId(owner), 1)
        if robot != null then
            call EEB_OvertimeTryAutoCast(robot)
        endif
        set i = i + 1
    endloop
    set owner = null
    set robot = null
endfunction

function EEB_OvertimePeriodic takes nothing returns nothing
    local integer i = 0
    local integer remaining
    local player owner
    local unit robot
    local unit u
    local boolean handled
    set EEB_OvertimeTick = EEB_OvertimeTick + 1
    call EEB_OvertimeClearPendingResources()
    if ModuloInteger(EEB_OvertimeTick, 4) == 0 then
        if EEB_OvertimeLogDirty then
            if EEB_OvertimeLogLastWrite <= 0.0 or TimerGetElapsed(EEB_OvertimeClock) - EEB_OvertimeLogLastWrite >= 1.0 then
                call EEB_OvertimeLogFlush()
            endif
        endif
    endif
    if ModuloInteger(EEB_OvertimeTick, 8) == 0 then
        call EEB_OvertimeAutoScan()
    endif
    loop
        exitwhen i >= bj_MAX_PLAYERS
        if EEB_OvertimeUrgent[i] then
            set owner = Player(i)
            set handled = false
            set robot = LoadUnitHandle(EEB_RobotTable, GetHandleId(owner), 0)
            if robot != null and BlzGetUnitAbilityCooldownRemaining(robot, 'A1B4') <= 0.0 then
                call EEB_OvertimeTryAutoCast(robot)
                set handled = true
            endif
            set robot = LoadUnitHandle(EEB_RobotTable, GetHandleId(owner), 1)
            if robot != null and BlzGetUnitAbilityCooldownRemaining(robot, 'A1B4') <= 0.0 then
                call EEB_OvertimeTryAutoCast(robot)
                set handled = true
            endif
            if handled then
                call EEB_OvertimeTrace("快速扫描完成：" + GetPlayerName(owner)) // OVERTIME_DIAG
                set EEB_OvertimeUrgent[i] = false
            endif
        endif
        set i = i + 1
    endloop
    set remaining = BlzGroupGetSize(EEB_OvertimeGroup)
    loop
        exitwhen remaining <= 0
        set u = FirstOfGroup(EEB_OvertimeGroup)
        exitwhen u == null
        call GroupRemoveUnit(EEB_OvertimeGroup, u)
        set remaining = remaining - 1
        if EEB_OvertimeIsHarvestUnit(u) then
            if GetUnitAbilityLevel(u, 'B653') > 0 then
                call EEB_OvertimeApply(u)
            else
                call EEB_OvertimeRemove(u)
            endif
            if EEB_OvertimeIsRobot(u) then
                call GroupAddUnit(EEB_OvertimeGroup, u)
            elseif GetUnitAbilityLevel(u, 'B653') > 0 then
                call GroupAddUnit(EEB_OvertimeGroup, u)
            endif
        else
            call EEB_OvertimeRemove(u)
        endif
    endloop
    set owner = null
    set robot = null
    set u = null
endfunction

function EEB_OvertimeOnCast takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local unit target = GetSpellTargetUnit()
    if u == null or GetSpellAbilityId() != 'A1B4' then
        set u = null
        set target = null
        return
    endif
    if target == null then
        call EEB_OvertimeLog("施法事件：机器人句柄=" + I2S(GetHandleId(u)) + " 目标=无") // OVERTIME_DIAG
    else
        call EEB_OvertimeLog("施法事件：机器人句柄=" + I2S(GetHandleId(u)) + " 目标=" + GetUnitName(target) + " 目标句柄=" + I2S(GetHandleId(target))) // OVERTIME_DIAG
    endif
    call EEB_OvertimeApply(u)
    if target != null and GetUnitTypeId(target) != 0 then
        call EEB_OvertimeTrace("施法后记录 " + GetUnitName(target) + " 当前=" + EEB_OvertimeOrderText(GetUnitCurrentOrder(target)) + " 工作目标=" + EEB_OvertimeWorkTargetText(target) + " 距离=" + R2S(EEB_OvertimeWorkTargetDistance(target)) + " 状态=" + EEB_OvertimeCandidateStatus(target)) // OVERTIME_DIAG
        call EEB_OvertimeApply(target)
    endif
    if EEB_OvertimeIsRobot(u) then
        call SaveInteger(EEB_OvertimeAutoTable, GetHandleId(u), 2, EEB_OvertimeTick)
    endif
    set u = null
    set target = null
endfunction

function EEB_ProcessRobotSummon takes player owner, integer abilityId returns nothing
    local group robots = CreateGroup()
    local unit u
    local unit tracked0
    local unit tracked1
    local unit newRobot = null
    local unit keep0 = null
    local unit keep1 = null
    call EEB_OvertimeCheckpoint("process-start player=" + I2S(GetPlayerId(owner)) + " ability=" + I2S(abilityId))
    set tracked0 = LoadUnitHandle(EEB_RobotTable, GetHandleId(owner), 0)
    set tracked1 = LoadUnitHandle(EEB_RobotTable, GetHandleId(owner), 1)
    call EEB_OvertimeCheckpoint("tracked-loaded tracked0=" + I2S(GetHandleId(tracked0)) + " tracked1=" + I2S(GetHandleId(tracked1)))
    call EEB_OvertimeCheckpoint("first-enum-start")
    call GroupEnumUnitsOfPlayer(robots, owner, null)
    loop
        set u = FirstOfGroup(robots)
        exitwhen u == null
        call GroupRemoveUnit(robots, u)
        if EEB_IsRobotType(GetUnitTypeId(u)) then
            if u != tracked0 and u != tracked1 and newRobot == null then
                set newRobot = u
            endif
        endif
    endloop
    call EEB_OvertimeCheckpoint("first-enum-done newRobot=" + I2S(GetHandleId(newRobot)))

    if newRobot != null and GetUnitTypeId(newRobot) != 0 then
        set keep0 = newRobot
        if abilityId == 'A1BA' then
            if tracked0 != null and GetUnitTypeId(tracked0) != 0 and EEB_IsExcellentRobotType(GetUnitTypeId(tracked0)) then
                set keep1 = tracked0
            elseif tracked1 != null and GetUnitTypeId(tracked1) != 0 and EEB_IsExcellentRobotType(GetUnitTypeId(tracked1)) then
                set keep1 = tracked1
            endif
        endif
    else
        set keep0 = tracked0
        if abilityId == 'A1BA' and tracked1 != null and GetUnitTypeId(tracked1) != 0 and EEB_IsExcellentRobotType(GetUnitTypeId(tracked1)) then
            set keep1 = tracked1
        endif
    endif
    call EEB_OvertimeCheckpoint("keep-selected keep0=" + I2S(GetHandleId(keep0)) + " keep1=" + I2S(GetHandleId(keep1)))

    call EEB_OvertimeCheckpoint("second-enum-start")
    call GroupEnumUnitsOfPlayer(robots, owner, null)
    loop
        set u = FirstOfGroup(robots)
        exitwhen u == null
        call GroupRemoveUnit(robots, u)
        if EEB_IsRobotType(GetUnitTypeId(u)) and u != keep0 and u != keep1 then
            call EEB_OvertimeCheckpoint("remove-old-robot handle=" + I2S(GetHandleId(u)))
            call RemoveUnit(u)
        endif
    endloop
    call EEB_OvertimeCheckpoint("second-enum-done")

    call FlushChildHashtable(EEB_RobotTable, GetHandleId(owner))
    if keep0 != null and GetUnitTypeId(keep0) != 0 then
        call SaveUnitHandle(EEB_RobotTable, GetHandleId(owner), 0, keep0)
    endif
    if keep1 != null and keep1 != keep0 and GetUnitTypeId(keep1) != 0 then
        call SaveUnitHandle(EEB_RobotTable, GetHandleId(owner), 1, keep1)
    endif
    call EEB_OvertimeCheckpoint("tracked-saved keep0=" + I2S(GetHandleId(keep0)) + " keep1=" + I2S(GetHandleId(keep1)))
    if keep0 != null and EEB_IsRobotType(GetUnitTypeId(keep0)) then
        call GroupAddUnit(EEB_OvertimeGroup, keep0)
        if keep0 == newRobot and newRobot != null then
            call EEB_OvertimeCheckpoint("ability-reset-start handle=" + I2S(GetHandleId(keep0)))
            call UnitMakeAbilityPermanent(keep0, false, 'A1B4')
            call UnitRemoveAbility(keep0, 'A1B4')
            call UnitAddAbility(keep0, 'A1B4')
            call UnitMakeAbilityPermanent(keep0, true, 'A1B4')
            call SetUnitAbilityLevel(keep0, 'A1B4', 1)
            call EEB_OvertimeCheckpoint("ability-reset-done handle=" + I2S(GetHandleId(keep0)))
            call SaveBoolean(EEB_OvertimeAutoTable, GetHandleId(keep0), 0, false)
            call SaveInteger(EEB_OvertimeAutoTable, GetHandleId(keep0), 2, EEB_OvertimeTick - 40)
            call EEB_OvertimeCheckpoint("bloodlustoff-start handle=" + I2S(GetHandleId(keep0)))
            call IssueImmediateOrderById(keep0, OrderId("bloodlustoff"))
            call EEB_OvertimeCheckpoint("bloodlustoff-done handle=" + I2S(GetHandleId(keep0)))
            call EEB_OvertimeLog("新机器人：" + GetUnitName(keep0) + " 自动施法=OFF") // OVERTIME_DIAG
        else
            call EEB_OvertimeLog("保留机器人：" + GetUnitName(keep0) + " 自动施法=" + EEB_OvertimeBoolText(LoadBoolean(EEB_OvertimeAutoTable, GetHandleId(keep0), 0))) // OVERTIME_DIAG
        endif
    endif
    if keep1 != null and EEB_IsRobotType(GetUnitTypeId(keep1)) then
        call GroupAddUnit(EEB_OvertimeGroup, keep1)
        if GetUnitAbilityLevel(keep1, 'A1B4') <= 0 then
            call UnitAddAbility(keep1, 'A1B4')
            call UnitMakeAbilityPermanent(keep1, true, 'A1B4')
            call SetUnitAbilityLevel(keep1, 'A1B4', 1)
            if LoadBoolean(EEB_OvertimeAutoTable, GetHandleId(keep1), 0) then
                call IssueImmediateOrderById(keep1, OrderId("bloodluston"))
            endif
        endif
        call EEB_OvertimeLog("保留机器人：" + GetUnitName(keep1) + " 自动施法=" + EEB_OvertimeBoolText(LoadBoolean(EEB_OvertimeAutoTable, GetHandleId(keep1), 0))) // OVERTIME_DIAG
    endif
    if keep0 == null then
        call FlushChildHashtable(EEB_RobotTable, GetHandleId(owner))
    endif
    call EEB_OvertimeCheckpoint("process-end")
    call DestroyGroup(robots)
    set robots = null
    set u = null
    set tracked0 = null
    set tracked1 = null
    set newRobot = null
    set keep0 = null
    set keep1 = null
    set owner = null
endfunction

function EEB_FinishRobotSummon takes nothing returns nothing
    local integer i = 0
    local integer abilityId
    local player owner
    call EEB_OvertimeCheckpoint("timer-fired")
    loop
        exitwhen i >= bj_MAX_PLAYERS
        if EEB_RobotSummonQueued[i] then
            set abilityId = EEB_RobotSummonAbility[i]
            set EEB_RobotSummonQueued[i] = false
            set EEB_RobotSummonAbility[i] = 0
            set owner = Player(i)
            call EEB_OvertimeCheckpoint("timer-process player=" + I2S(i) + " ability=" + I2S(abilityId))
            call EEB_ProcessRobotSummon(owner, abilityId)
            set owner = null
        endif
        set i = i + 1
    endloop
endfunction

function EEB_OnRobotSummon takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local player owner
    local integer playerId
    if caster == null or GetUnitTypeId(caster) == 0 or (GetSpellAbilityId() != 'A1B3' and GetSpellAbilityId() != 'A1BA') then
        set caster = null
        return
    endif
    set owner = GetOwningPlayer(caster)
    if owner == null then
        set caster = null
        return
    endif
    set playerId = GetPlayerId(owner)
    set EEB_RobotSummonAbility[playerId] = GetSpellAbilityId()
    set EEB_RobotSummonQueued[playerId] = true
    call EEB_OvertimeCheckpoint("event-schedule player=" + I2S(playerId) + " ability=" + I2S(GetSpellAbilityId()))
    call TimerStart(EEB_RobotSummonTimer, 0.05, false, function EEB_FinishRobotSummon)
    call EEB_OvertimeCheckpoint("event-scheduled player=" + I2S(playerId))
    set caster = null
    set owner = null
endfunction

function EEB_OnRobotOrder takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local unit target = GetOrderTargetUnit()
    local integer orderId = GetIssuedOrderId()
    call EEB_OvertimeTryResourceBonus(u, orderId)
    call EEB_OvertimeRecordOrder(u, orderId)
    if EEB_OvertimeIsWorkOrder(orderId) and EEB_OvertimeIsHarvestUnit(u) and not EEB_IsRobotType(GetUnitTypeId(u)) then
        call EEB_OvertimeQueueOwner(GetOwningPlayer(u))
    endif
    if orderId == OrderId("harvest") or EEB_OvertimeIsReturnOrder(orderId) then
        call EEB_OvertimeCaptureWorkOrder(u, orderId)
    elseif orderId == OrderId("resumeharvesting") then
        call EEB_OvertimeCaptureTrackedHarvestOrder(u)
    elseif orderId != OrderId("bloodlust") and orderId != OrderId("bloodluston") and orderId != OrderId("bloodlustoff") then
        call FlushChildHashtable(EEB_OvertimeResumeTable, GetHandleId(u))
    endif
    if GetUnitTypeId(u) == 'hB0D' or GetUnitTypeId(u) == 'hB0F' then
        if orderId == OrderId("bloodluston") then
            call SaveBoolean(EEB_OvertimeAutoTable, GetHandleId(u), 0, true)
            call SaveInteger(EEB_OvertimeAutoTable, GetHandleId(u), 2, EEB_OvertimeTick - 40)
            call EEB_OvertimeQueueOwner(GetOwningPlayer(u))
            call EEB_OvertimeLog("自动施法开关：ON " + GetUnitName(u)) // OVERTIME_DIAG
        elseif orderId == OrderId("bloodlustoff") then
            call SaveBoolean(EEB_OvertimeAutoTable, GetHandleId(u), 0, false)
            call EEB_OvertimeLog("自动施法开关：OFF " + GetUnitName(u)) // OVERTIME_DIAG
        elseif orderId == OrderId("bloodlust") then
            if target == null then
                call EEB_OvertimeLog("自动施法命令：目标=无") // OVERTIME_DIAG
            else
                call EEB_OvertimeLog("自动施法命令：目标=" + GetUnitName(target)) // OVERTIME_DIAG
            endif
        endif
        if orderId == OrderId("repair") then
            call SetUnitTimeScale(u, 1.5)
        else
            call SetUnitTimeScale(u, 1.0)
        endif
    endif
    set u = null
    set target = null
endfunction

function EEB_OnStrategicConstructFinish takes nothing returns nothing
    local unit mine = GetTriggerUnit()
    if GetUnitTypeId(mine) == 'hB0H' then
        call UnitAddAbility(mine, 'Agld')
        call UnitMakeAbilityPermanent(mine, true, 'Agld')
        call UnitAddAbility(mine, 'Avul')
        call UnitMakeAbilityPermanent(mine, true, 'Avul')
        call SetResourceAmount(mine, 12500)
    elseif GetUnitTypeId(mine) == 'hB0I' then
        if GetUnitAbilityLevel(mine, 'ACnr') == 0 then
            call UnitAddAbility(mine, 'ACnr')
            call UnitMakeAbilityPermanent(mine, true, 'ACnr')
        endif
        if GetUnitAbilityLevel(mine, 'ANre') == 0 then
            call UnitAddAbility(mine, 'ANre')
            call UnitMakeAbilityPermanent(mine, true, 'ANre')
        endif
    endif
    set mine = null
endfunction

function EEB_RobotPrepare takes nothing returns nothing
    if EEB_CoreReady then
        return
    endif
    set EEB_CoreReady = true
    set EEB_RobotTable = InitHashtable()
    set EEB_RobotSummonTimer = CreateTimer()
    set EEB_OvertimeTable = InitHashtable()
    set EEB_OvertimeAutoTable = InitHashtable()
    set EEB_OvertimeResumeTable = InitHashtable()
    set EEB_OvertimeOrderTable = InitHashtable()
    set EEB_OvertimeReserveTable = InitHashtable()
    set EEB_OvertimeGroup = CreateGroup()
    set EEB_OvertimeTimer = CreateTimer()
    set EEB_OvertimeClock = CreateTimer()
    call TimerStart(EEB_OvertimeClock, 8640000.0, false, function EEB_OvertimeClockNoOp)
    call EEB_OvertimeLog("调试已启用：日志=CustomMapData\\ALAS-OvertimeLog.txt") // OVERTIME_DIAG
    call EEB_OvertimeLogFlush()
endfunction

function EEB_ActivatePlayer takes player owner returns nothing
    local integer playerId
    local trigger summonTrigger
    local trigger orderTrigger
    local trigger overtimeCastTrigger
    local trigger resourceStateTrigger
    local trigger strategicConstructTrigger
    if owner == null then
        return
    endif
    set playerId = GetPlayerId(owner)
    if playerId < 0 or playerId >= bj_MAX_PLAYERS then
        return
    endif
    if EEB_PlayerEventReady[playerId] then
        return
    endif
    call EEB_RobotPrepare()
    set EEB_PlayerEventReady[playerId] = true
    set summonTrigger = CreateTrigger()
    call TriggerRegisterPlayerUnitEvent(summonTrigger, owner, EVENT_PLAYER_UNIT_SPELL_EFFECT, null)
    call TriggerAddAction(summonTrigger, function EEB_OnRobotSummon)
    set orderTrigger = CreateTrigger()
    call TriggerRegisterPlayerUnitEvent(orderTrigger, owner, EVENT_PLAYER_UNIT_ISSUED_TARGET_ORDER, null)
    call TriggerRegisterPlayerUnitEvent(orderTrigger, owner, EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER, null)
    call TriggerRegisterPlayerUnitEvent(orderTrigger, owner, EVENT_PLAYER_UNIT_ISSUED_ORDER, null)
    call TriggerAddAction(orderTrigger, function EEB_OnRobotOrder)
    set overtimeCastTrigger = CreateTrigger()
    call TriggerRegisterPlayerUnitEvent(overtimeCastTrigger, owner, EVENT_PLAYER_UNIT_SPELL_EFFECT, null)
    call TriggerAddAction(overtimeCastTrigger, function EEB_OvertimeOnCast)
    set strategicConstructTrigger = CreateTrigger()
    call TriggerRegisterPlayerUnitEvent(strategicConstructTrigger, owner, EVENT_PLAYER_UNIT_CONSTRUCT_FINISH, null)
    call TriggerAddAction(strategicConstructTrigger, function EEB_OnStrategicConstructFinish)
    if playerId < bj_MAX_PLAYER_SLOTS then
        set EEB_ResourceGoldLevel[playerId] = GetPlayerState(owner, PLAYER_STATE_RESOURCE_GOLD)
        set EEB_ResourceLumberLevel[playerId] = GetPlayerState(owner, PLAYER_STATE_RESOURCE_LUMBER)
        set resourceStateTrigger = CreateTrigger()
        call TriggerRegisterPlayerStateEvent(resourceStateTrigger, owner, PLAYER_STATE_RESOURCE_GOLD, NOT_EQUAL, 0.0)
        call TriggerRegisterPlayerStateEvent(resourceStateTrigger, owner, PLAYER_STATE_RESOURCE_GOLD, EQUAL, 0.0)
        call TriggerRegisterPlayerStateEvent(resourceStateTrigger, owner, PLAYER_STATE_RESOURCE_LUMBER, NOT_EQUAL, 0.0)
        call TriggerRegisterPlayerStateEvent(resourceStateTrigger, owner, PLAYER_STATE_RESOURCE_LUMBER, EQUAL, 0.0)
        call TriggerAddCondition(resourceStateTrigger, Condition(function EEB_OvertimeResourceMonitor))
    endif
    if not EEB_OvertimeStarted then
        set EEB_OvertimeStarted = true
        call TimerStart(EEB_OvertimeTimer, 0.25, true, function EEB_OvertimePeriodic)
    endif
    set summonTrigger = null
    set orderTrigger = null
    set overtimeCastTrigger = null
    set resourceStateTrigger = null
    set strategicConstructTrigger = null
endfunction

function EEB_RobotInit takes nothing returns nothing
    local integer i = 0
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call EEB_ActivatePlayer(Player(i))
        set i = i + 1
    endloop
endfunction
// ==== ENGINEERING ROBOT SINGLETON END ====
""".strip("\n")


def _remove_jass_function(text: str, name: str) -> str:
    updated, count = re.subn(
        rf"(?ms)^function {re.escape(name)} takes.*?"
        rf"^endfunction[ \t]*\n*",
        "",
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError(
            "engineering diagnostic function was not unique: " + name
        )
    return updated


@functools.lru_cache(maxsize=2)
def robot_script_module(*, debug_logging: bool = False) -> str:
    """Return the engineering runtime with optional file diagnostics."""
    if debug_logging:
        return ROBOT_SCRIPT_MODULE
    module = ROBOT_SCRIPT_MODULE
    for name in (
        "EEB_OvertimeClockNoOp",
        "EEB_OvertimeOrderText",
        "EEB_OvertimeBoolText",
        "EEB_OvertimeOrderTargetText",
        "EEB_OvertimeWorkTargetText",
        "EEB_OvertimeLogFlush",
        "EEB_OvertimeLogToFile",
        "EEB_OvertimeTrace",
        "EEB_OvertimeLog",
        "EEB_OvertimeCheckpoint",
    ):
        module = _remove_jass_function(module, name)
    periodic_log_block = (
        "    if ModuloInteger(EEB_OvertimeTick, 4) == 0 then\n"
        "        if EEB_OvertimeLogDirty then\n"
        "            if EEB_OvertimeLogLastWrite <= 0.0 or "
        "TimerGetElapsed(EEB_OvertimeClock) - "
        "EEB_OvertimeLogLastWrite >= 1.0 then\n"
        "                call EEB_OvertimeLogFlush()\n"
        "            endif\n"
        "        endif\n"
        "    endif\n"
    )
    if module.count(periodic_log_block) != 1:
        raise RuntimeError(
            "engineering periodic diagnostic flush block is not unique"
        )
    module = module.replace(periodic_log_block, "", 1)
    clock_init = (
        "    set EEB_OvertimeClock = CreateTimer()\n"
        "    call TimerStart(EEB_OvertimeClock, 8640000.0, false, "
        "function EEB_OvertimeClockNoOp)\n"
    )
    if module.count(clock_init) != 1:
        raise RuntimeError(
            "engineering diagnostic clock initialization is not unique"
        )
    module = module.replace(clock_init, "", 1)
    module = "\n".join(
        line
        for line in module.splitlines()
        if "OVERTIME_DIAG" not in line
        and "call EEB_OvertimeCheckpoint(" not in line
        and "call EEB_OvertimeLog(" not in line
        and "call EEB_OvertimeTrace(" not in line
        and "call EEB_OvertimeLogFlush()" not in line
    ) + "\n"
    diagnostic_only_lines = {
        "    local string resourceText",
        '        set resourceText = "金币"',
        '        set resourceText = "木材"',
        "    local integer currentOrderId",
        "    local integer lastOrderId",
        "    local real workDistance",
        "            set currentOrderId = GetUnitCurrentOrder(candidate)",
        "            set lastOrderId = LoadInteger(EEB_OvertimeOrderTable, GetHandleId(candidate), 0)",
        "            set workDistance = EEB_OvertimeWorkTargetDistance(candidate)",
    }
    module = "\n".join(
        line
        for line in module.splitlines()
        if line not in diagnostic_only_lines
    ) + "\n"
    for old, new in (
        (
            "    if target == null then\n"
            "    else\n"
            "    endif\n"
            "    call EEB_OvertimeApply(u)\n",
            "    call EEB_OvertimeApply(u)\n",
        ),
        (
            '            call IssueImmediateOrderById(keep0, '
            'OrderId("bloodlustoff"))\n'
            "        else\n"
            "        endif\n",
            '            call IssueImmediateOrderById(keep0, '
            'OrderId("bloodlustoff"))\n'
            "        endif\n",
        ),
        (
            '        elseif orderId == OrderId("bloodlust") then\n'
            "            if target == null then\n"
            "            else\n"
            "            endif\n"
            "        endif\n",
            "        endif\n",
        ),
        (
            "            if EEB_OvertimeIsTargetReserved(candidate) then\n"
            "            elseif EEB_OvertimeCanAutoTarget(caster, candidate) then\n",
            "            if not EEB_OvertimeIsTargetReserved(candidate) and "
            "EEB_OvertimeCanAutoTarget(caster, candidate) then\n",
        ),
        (
            "            if EEB_ResourceGoldPending[i] > 0 then\n"
            "            endif\n",
            "",
        ),
        (
            "            if EEB_ResourceLumberPending[i] > 0 then\n"
            "            endif\n",
            "",
        ),
        (
            "    local unit target = GetOrderTargetUnit()\n",
            "",
        ),
        (
            "    set u = null\n"
            "    set target = null\n"
            "endfunction\n\n"
            "function EEB_OnStrategicConstructFinish takes",
            "    set u = null\n"
            "endfunction\n\n"
            "function EEB_OnStrategicConstructFinish takes",
        ),
    ):
        if module.count(old) != 1:
            raise RuntimeError(
                "engineering diagnostic branch removal is not unique"
            )
        module = module.replace(old, new, 1)
    for forbidden in (
        "EEB_OvertimeClock",
        "EEB_OvertimeLog",
        "EEB_OvertimeTrace",
        "EEB_OvertimeCheckpoint",
        "PreloadGenEnd",
        "ALAS-OvertimeLog.txt",
        "ALAS-EngineeringSummonLog.txt",
    ):
        if forbidden in module:
            raise RuntimeError(
                "engineering diagnostic code remains: " + forbidden
            )
    return module


FIRE_LOG_SCRIPT_MODULE = r"""
// ==== FIRE TOWER DEBUG START ====
function EET_FireNoOp takes nothing returns nothing
endfunction

function EET_IsFireTowerType takes integer unitType returns boolean
    return unitType == 'hB08' or unitType == 'hB25' or unitType == 'hB26' or unitType == 'hB27' or unitType == 'hB28' or unitType == 'hB29'
endfunction

function EET_FireLevel takes integer unitType returns integer
    if unitType == 'hB08' then
        return 1
    elseif unitType == 'hB25' then
        return 2
    elseif unitType == 'hB26' then
        return 3
    elseif unitType == 'hB27' then
        return 4
    elseif unitType == 'hB28' then
        return 5
    endif
    return 6
endfunction

function EET_FireFloat takes unit target, string text, integer red, integer green, integer blue returns nothing
    local texttag tag = CreateTextTag()
    call SetTextTagPosUnit(tag, target, 80.0)
    call SetTextTagText(tag, text, 0.023)
    call SetTextTagColor(tag, red, green, blue, 255)
    call SetTextTagVelocity(tag, 0.0, 0.03)
    call SetTextTagPermanent(tag, false)
    call SetTextTagLifespan(tag, 1.0)
    call SetTextTagFadepoint(tag, 0.75)
    set tag = null
endfunction

function EET_FireApply takes unit attacker, unit victim returns nothing
    local integer victimKey = GetHandleId(victim)
    local integer level = EET_FireLevel(GetUnitTypeId(attacker))
    local integer stacks = LoadInteger(EET_FireVictims, victimKey, 0)
    local real now = TimerGetElapsed(EET_FireClock)
    local real expire = LoadReal(EET_FireVictims, victimKey, 1)
    local real bonus
    if victim == null or GetUnitTypeId(victim) == 0 then
        return
    endif
    if IsUnitType(victim, UNIT_TYPE_STRUCTURE) or IsUnitType(victim, UNIT_TYPE_ANCIENT) then
        return
    endif
    if now > expire then
        set stacks = 0
    endif
    set stacks = stacks + 1
    if stacks > 100 then
        set stacks = 100
    endif
    set bonus = EET_FireBonus[level] * stacks
    call SaveInteger(EET_FireVictims, victimKey, 0, stacks)
    call SaveReal(EET_FireVictims, victimKey, 1, now + 4.0)
    call SaveUnitHandle(EET_FireVictims, victimKey, 2, attacker)
    call SaveInteger(EET_FireVictims, victimKey, 3, level)
    call UnitDamageTarget(attacker, victim, bonus, false, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_FIRE, WEAPON_TYPE_WHOKNOWS)
    call EET_FireFloat(victim, "+" + I2S(R2I(bonus)), 255, 128, 0)
endfunction

function EET_OnFireTowerDamage takes nothing returns nothing
    local unit victim = BlzGetEventDamageTarget()
    local unit attacker = GetEventDamageSource()
    local real amount = GetEventDamage()
    local integer sourceType = 0
    local boolean isAttack = BlzGetEventIsAttack()
    if victim == null or attacker == null or amount <= 0.0 then
        set victim = null
        set attacker = null
        return
    endif
    set sourceType = GetUnitTypeId(attacker)
    if not EET_IsFireTowerType(sourceType) then
        set victim = null
        set attacker = null
        return
    endif
    if isAttack and IsUnitEnemy(victim, GetOwningPlayer(attacker)) then
        call EET_FireApply(attacker, victim)
    endif
    set victim = null
    set attacker = null
endfunction

function EET_FireExplodeCleanup takes nothing returns nothing
    local timer sourceTimer = GetExpiredTimer()
    local integer timerKey
    local effect explosion
    if sourceTimer == null then
        return
    endif
    set timerKey = GetHandleId(sourceTimer)
    set explosion = LoadEffectHandle(EET_FireExplosions, timerKey, 8)
    if explosion != null then
        call DestroyEffect(explosion)
    endif
    call FlushChildHashtable(EET_FireExplosions, timerKey)
    call DestroyTimer(sourceTimer)
    set explosion = null
    set sourceTimer = null
endfunction

function EET_FireExplodeFinish takes nothing returns nothing
    local timer sourceTimer = GetExpiredTimer()
    local integer timerKey = GetHandleId(sourceTimer)
    local unit caster = LoadUnitHandle(EET_FireExplosions, timerKey, 0)
    local real x = LoadReal(EET_FireExplosions, timerKey, 1)
    local real y = LoadReal(EET_FireExplosions, timerKey, 2)
    local real fullDamage = LoadReal(EET_FireExplosions, timerKey, 3)
    local real fullRadius = LoadReal(EET_FireExplosions, timerKey, 4)
    local real halfDamage = LoadReal(EET_FireExplosions, timerKey, 5)
    local real halfRadius = LoadReal(EET_FireExplosions, timerKey, 6)
    local group targets
    local unit target
    local effect explosion
    local real distance
    local real damage
    if caster == null or GetUnitTypeId(caster) == 0 then
        call FlushChildHashtable(EET_FireExplosions, timerKey)
        call DestroyTimer(sourceTimer)
        set sourceTimer = null
        set caster = null
        return
    endif
    set targets = CreateGroup()
    set explosion = AddSpecialEffect("Abilities\\Spells\\Other\\Incinerate\\FireLordDeathExplode.mdx", x, y)
    call GroupEnumUnitsInRange(targets, x, y, halfRadius, null)
    loop
        set target = FirstOfGroup(targets)
        exitwhen target == null
        call GroupRemoveUnit(targets, target)
        if target != caster and GetWidgetLife(target) > 0.405 and IsUnitEnemy(target, GetOwningPlayer(caster)) and not IsUnitType(target, UNIT_TYPE_STRUCTURE) and not IsUnitType(target, UNIT_TYPE_ANCIENT) then
            set distance = SquareRoot((GetUnitX(target) - x) * (GetUnitX(target) - x) + (GetUnitY(target) - y) * (GetUnitY(target) - y))
            if distance <= fullRadius then
                set damage = fullDamage
            else
                set damage = halfDamage
            endif
            call UnitDamageTarget(caster, target, damage, false, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_FIRE, WEAPON_TYPE_WHOKNOWS)
            call EET_FireFloat(target, "-" + I2S(R2I(damage)), 255, 64, 0)
        endif
    endloop
    call DestroyGroup(targets)
    call SaveEffectHandle(EET_FireExplosions, timerKey, 8, explosion)
    call TimerStart(sourceTimer, 0.60, false, function EET_FireExplodeCleanup)
    set targets = null
    set target = null
    set explosion = null
    set sourceTimer = null
    set caster = null
endfunction

function EET_OnFireTowerDeath takes nothing returns nothing
    local unit victim = GetTriggerUnit()
    local integer victimKey
    local integer stacks
    local integer level
    local unit caster
    local real expire = 0.0
    local real now
    local timer explosionTimer
    local integer timerKey
    if victim == null or GetUnitTypeId(victim) == 0 then
        set victim = null
        return
    endif
    set victimKey = GetHandleId(victim)
    set stacks = LoadInteger(EET_FireVictims, victimKey, 0)
    set expire = LoadReal(EET_FireVictims, victimKey, 1)
    set level = LoadInteger(EET_FireVictims, victimKey, 3)
    set caster = LoadUnitHandle(EET_FireVictims, victimKey, 2)
    set now = TimerGetElapsed(EET_FireClock)
    if stacks > 0 and expire > 0.0 and now <= expire and caster != null and GetUnitTypeId(caster) != 0 then
        if level < 1 or level > 6 then
            set level = 1
        endif
        set explosionTimer = CreateTimer()
        set timerKey = GetHandleId(explosionTimer)
        call SaveUnitHandle(EET_FireExplosions, timerKey, 0, caster)
        call SaveReal(EET_FireExplosions, timerKey, 1, GetUnitX(victim))
        call SaveReal(EET_FireExplosions, timerKey, 2, GetUnitY(victim))
        call SaveReal(EET_FireExplosions, timerKey, 3, EET_FireFullDamage[level])
        call SaveReal(EET_FireExplosions, timerKey, 4, EET_FireFullRadius[level])
        call SaveReal(EET_FireExplosions, timerKey, 5, EET_FireHalfDamage[level])
        call SaveReal(EET_FireExplosions, timerKey, 6, EET_FireHalfRadius[level])
        call SaveInteger(EET_FireExplosions, timerKey, 7, level)
        call TimerStart(explosionTimer, EET_FireDelay[level], false, function EET_FireExplodeFinish)
        set explosionTimer = null
    endif
    call FlushChildHashtable(EET_FireVictims, victimKey)
    set caster = null
    set victim = null
endfunction

function EET_DeathArrowAbility takes integer unitType returns integer
    if unitType == 'hB09' then
        return 'A1B2'
    elseif unitType == 'hB30' then
        return 'A1BT'
    elseif unitType == 'hB31' then
        return 'A1BU'
    elseif unitType == 'hB32' then
        return 'A1BV'
    elseif unitType == 'hB33' then
        return 'A1BW'
    elseif unitType == 'hB34' then
        return 'A1BX'
    endif
    return 0
endfunction

function EET_OnDeathArrowSetup takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local integer abilityId = 0
    if u == null or GetUnitTypeId(u) == 0 then
        set u = null
        return
    endif
    set abilityId = EET_DeathArrowAbility(GetUnitTypeId(u))
    if abilityId != 0 and GetUnitAbilityLevel(u, abilityId) > 0 then
        call IssueImmediateOrderById(u, OrderId("blackarrowon"))
        call BlzUnitHideAbility(u, abilityId, true)
    endif
    set u = null
endfunction

function EET_FireLogInit takes nothing returns nothing
    local trigger damageTrigger
    local trigger deathTrigger
    local trigger deathArrowTrigger
    if EET_FireInited then
        return
    endif
    set EET_FireInited = true
    set damageTrigger = CreateTrigger()
    set deathTrigger = CreateTrigger()
    set deathArrowTrigger = CreateTrigger()
    set EET_FireVictims = InitHashtable()
    set EET_FireExplosions = InitHashtable()
    set EET_FireClock = CreateTimer()
    set EET_FireBonus[1] = 2.0
    set EET_FireBonus[2] = 3.0
    set EET_FireBonus[3] = 4.0
    set EET_FireBonus[4] = 5.0
    set EET_FireBonus[5] = 6.0
    set EET_FireBonus[6] = 7.0
    set EET_FireFullDamage[1] = 30.0
    set EET_FireFullDamage[2] = 33.0
    set EET_FireFullDamage[3] = 36.6
    set EET_FireFullDamage[4] = 40.8
    set EET_FireFullDamage[5] = 45.6
    set EET_FireFullDamage[6] = 51.0
    set EET_FireFullRadius[1] = 120.0
    set EET_FireFullRadius[2] = 132.0
    set EET_FireFullRadius[3] = 146.4
    set EET_FireFullRadius[4] = 163.2
    set EET_FireFullRadius[5] = 182.4
    set EET_FireFullRadius[6] = 204.0
    set EET_FireHalfDamage[1] = 15.0
    set EET_FireHalfDamage[2] = 16.5
    set EET_FireHalfDamage[3] = 18.3
    set EET_FireHalfDamage[4] = 20.4
    set EET_FireHalfDamage[5] = 22.8
    set EET_FireHalfDamage[6] = 25.5
    set EET_FireHalfRadius[1] = 240.0
    set EET_FireHalfRadius[2] = 264.0
    set EET_FireHalfRadius[3] = 292.8
    set EET_FireHalfRadius[4] = 326.4
    set EET_FireHalfRadius[5] = 364.8
    set EET_FireHalfRadius[6] = 408.0
    set EET_FireDelay[1] = 0.20
    set EET_FireDelay[2] = 0.22
    set EET_FireDelay[3] = 0.244
    set EET_FireDelay[4] = 0.272
    set EET_FireDelay[5] = 0.304
    set EET_FireDelay[6] = 0.34
    call TimerStart(EET_FireClock, 8640000.0, false, function EET_FireNoOp)
    call TriggerRegisterAnyUnitEventBJ(damageTrigger, EVENT_PLAYER_UNIT_DAMAGED)
    call TriggerAddAction(damageTrigger, function EET_OnFireTowerDamage)
    call TriggerRegisterAnyUnitEventBJ(deathTrigger, EVENT_PLAYER_UNIT_DEATH)
    call TriggerAddAction(deathTrigger, function EET_OnFireTowerDeath)
    call TriggerRegisterAnyUnitEventBJ(deathArrowTrigger, EVENT_PLAYER_UNIT_CONSTRUCT_FINISH)
    call TriggerRegisterAnyUnitEventBJ(deathArrowTrigger, EVENT_PLAYER_UNIT_UPGRADE_FINISH)
    call TriggerAddAction(deathArrowTrigger, function EET_OnDeathArrowSetup)
    set damageTrigger = null
    set deathTrigger = null
    set deathArrowTrigger = null
endfunction
// ==== FIRE TOWER DEBUG END ====
""".strip("\n")


def _remove_legacy_global_declarations(text: str) -> str:
    return re.sub(
        r"(?m)^[ \t]*(?:"
        r"group EET_EQUIP_GROUP = null|"
        r"timer EET_EQUIP_TIMER = null"
        r")[ \t]*(?://[^\r\n]*)?\r?\n?",
        "",
        text,
    )


def _find_initialization_call(main_body: str) -> re.Match[str]:
    standard_patterns = (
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
    standard_matches = [
        match
        for pattern in standard_patterns
        for match in pattern.finditer(main_body)
    ]
    standard_matches.sort(key=lambda match: match.start())
    if len(standard_matches) == 1:
        return standard_matches[0]
    if standard_matches:
        raise RuntimeError("war3map.j 中初始化锚点数量异常")

    # Compatibility cleanup can inline RunInitializationTriggers into a
    # ConditionalTriggerExecute call whose gg_trg_* name is generated.
    compat_pattern = re.compile(
        r"(?m)^[ \t]*call[ \t]+ConditionalTriggerExecute"
        r"[ \t]*\([ \t]*gg_trg_[A-Za-z0-9_]+[ \t]*\)"
        r"[ \t]*(?://[^\r\n]*)?(?=\r?$)"
    )
    compat_matches = list(compat_pattern.finditer(main_body))
    if len(compat_matches) == 1:
        return compat_matches[0]
    if compat_matches:
        raise RuntimeError("war3map.j 中初始化锚点数量异常")

    # Campaign maps commonly end main() with InitCustomTriggers() or a
    # campaign-specific zero-argument start routine (for example
    # JF_SubStart() in JF_t71) instead of RunInitializationTriggers().
    init_custom_pattern = re.compile(
        r"(?m)^[ \t]*call[ \t]+InitCustomTriggers"
        r"[ \t]*\([ \t]*\)[ \t]*(?://[^\r\n]*)?(?=\r?$)"
    )
    init_custom_matches = list(init_custom_pattern.finditer(main_body))
    if len(init_custom_matches) == 1:
        return init_custom_matches[0]
    if init_custom_matches:
        raise RuntimeError("war3map.j 中初始化锚点数量异常")

    call_pattern = re.compile(
        r"(?m)^[ \t]*call[ \t]+([A-Za-z_][A-Za-z0-9_]*)"
        r"[ \t]*\([ \t]*\)[ \t]*(?://[^\r\n]*)?(?=\r?$)"
    )
    last_call = None
    for candidate in call_pattern.finditer(main_body):
        remainder = main_body[candidate.end():]
        executable_after = [
            line.strip()
            for line in remainder.splitlines()
            if line.strip() and not line.strip().startswith("//")
        ]
        if not executable_after:
            last_call = candidate
            break
    if (
        last_call is not None
        and re.search(
            r"(?:Start|Setup|Init)$",
            last_call.group(1),
        )
    ):
        return last_call
    raise RuntimeError("war3map.j 中初始化锚点数量异常")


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


def script_global_declarations(
    *,
    debug_logging: bool = False,
) -> list[str]:
    """Return the engineering runtime globals for JASS injection."""
    declarations = [
        "    hashtable EEB_RobotTable = null",
        "    timer EEB_RobotSummonTimer = null",
        "    boolean EEB_CoreReady = false",
        "    boolean EEB_OvertimeStarted = false",
        "    boolean array EEB_PlayerEventReady",
        "    integer array EEB_RobotSummonAbility",
        "    boolean array EEB_RobotSummonQueued",
        "    hashtable EEB_OvertimeTable = null",
        "    hashtable EEB_OvertimeAutoTable = null",
        "    hashtable EEB_OvertimeResumeTable = null",
        "    hashtable EEB_OvertimeOrderTable = null",
        "    hashtable EEB_OvertimeReserveTable = null",
        "    group EEB_OvertimeGroup = null",
        "    timer EEB_OvertimeTimer = null",
        "    integer EEB_OvertimeTick = 0",
        "    integer array EEB_ResourceGoldPending",
        "    integer array EEB_ResourceLumberPending",
        "    integer array EEB_ResourceGoldLevel",
        "    integer array EEB_ResourceLumberLevel",
        "    integer array EEB_ResourceLastType",
        "    integer array EEB_ResourcePendingExpire",
        "    boolean array EEB_OvertimeUrgent",
    ]
    if debug_logging:
        declarations.extend([
            "    timer EEB_OvertimeClock = null",
            "    string array EEB_OvertimeLogLines",
            "    integer EEB_OvertimeLogSeq = 0",
            "    integer EEB_OvertimeLogNext = 0",
            "    integer EEB_OvertimeLogCount = 0",
            "    boolean EEB_OvertimeLogDirty = false",
            "    real EEB_OvertimeLogLastWrite = 0.0",
        ])
    declarations.extend([
        "    hashtable EET_FireVictims = null",
        "    hashtable EET_FireExplosions = null",
        "    timer EET_FireClock = null",
        "    real array EET_FireBonus",
        "    real array EET_FireFullDamage",
        "    real array EET_FireFullRadius",
        "    real array EET_FireHalfDamage",
        "    real array EET_FireHalfRadius",
        "    real array EET_FireDelay",
        "    boolean EET_FireInited = false",
    ])
    return declarations


def patch_script(
    data: bytes,
    *,
    debug_logging: bool = False,
) -> bytes:
    text = data.decode("utf-8", "surrogateescape")
    output_newline = (
        "\r\n"
        if "\r\n" in text
        else "\r"
        if "\r" in text
        else "\n"
    )
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    newline = "\n"
    text = _remove_legacy_global_declarations(text)

    for start_marker, end_marker, init_call in (
        (
            "// ==== ENGINEERING TERMINAL START ====",
            "// ==== ENGINEERING TERMINAL END ====",
            "call EET_Init()",
        ),
        (
            "// ==== ENGINEERING ROBOT SINGLETON START ====",
            "// ==== ENGINEERING ROBOT SINGLETON END ====",
            "call EEB_RobotInit()",
        ),
        (
            "// ==== FIRE TOWER DEBUG START ====",
            "// ==== FIRE TOWER DEBUG END ====",
            "call EET_FireLogInit()",
        ),
    ):
        if start_marker in text and end_marker in text:
            start = text.index(start_marker)
            end = text.index(end_marker, start) + len(end_marker)
            text = text[:start] + text[end:]
        text = re.sub(
            r"(?m)^[ \t]*" + re.escape(init_call)
            + r"[ \t]*(?://[^\r\n]*)?\r?\n?",
            "",
            text,
        )

    text = re.sub(
        r"(?m)^[ \t]*(?:"
        r"hashtable EEB_RobotTable = null|"
        r"timer EEB_RobotSummonTimer = null|"
        r"boolean EEB_CoreReady = false|"
        r"boolean EEB_OvertimeStarted = false|"
        r"boolean array EEB_PlayerEventReady|"
        r"integer array EEB_RobotSummonAbility|"
        r"boolean array EEB_RobotSummonQueued|"
        r"hashtable EEB_OvertimeTable = null|"
        r"hashtable EEB_OvertimeAutoTable = null|"
        r"hashtable EEB_OvertimeResumeTable = null|"
        r"hashtable EEB_OvertimeOrderTable = null|"
        r"hashtable EEB_OvertimeReserveTable = null|"
        r"group EEB_OvertimeGroup = null|"
        r"timer EEB_OvertimeTimer = null|"
        r"timer EEB_OvertimeClock = null|"
        r"integer EEB_OvertimeTick = 0|"
        r"integer array EEB_ResourceGoldPending|"
        r"integer array EEB_ResourceLumberPending|"
        r"integer array EEB_ResourceGoldLevel|"
        r"integer array EEB_ResourceLumberLevel|"
        r"integer array EEB_ResourceLastType|"
        r"integer array EEB_ResourcePendingExpire|"
        r"string array EEB_OvertimeLogLines|"
        r"integer EEB_OvertimeLogSeq = 0|"
        r"integer EEB_OvertimeLogNext = 0|"
        r"integer EEB_OvertimeLogCount = 0|"
        r"boolean EEB_OvertimeLogDirty = false|"
        r"real EEB_OvertimeLogLastWrite = 0.0|"
        r"boolean array EEB_OvertimeUrgent"
        r")[ \t]*(?://[^\r\n]*)?\r?\n?",
        "",
        text,
    )
    text = re.sub(
        r"(?m)^[ \t]*(?:"
        r"hashtable EET_FireVictims = null|"
        r"hashtable EET_FireExplosions = null|"
        r"timer EET_FireClock = null|"
        r"real array EET_FireBonus|"
        r"real array EET_FireFullDamage|"
        r"real array EET_FireFullRadius|"
        r"real array EET_FireHalfDamage|"
        r"real array EET_FireHalfRadius|"
        r"real array EET_FireDelay|"
        r"boolean EET_FireInited = false|"
        r"timer EET_FireLogTimer = null|"
        r"string array EET_FireLogLines|"
        r"integer EET_FireLogSeq = 0|"
        r"integer EET_FireLogNext = 0|"
        r"integer EET_FireLogCount = 0|"
        r"boolean EET_FireLogDirty = false"
        r")[ \t]*(?://[^\r\n]*)?\r?\n?",
        "",
        text,
    )
    endglobals = re.search(
        r"(?m)^endglobals[ \t]*(?://[^\r\n]*)?\r?$",
        text,
    )
    if endglobals is None:
        raise RuntimeError("war3map.j 中缺少 endglobals")
    declaration_lines = script_global_declarations(
        debug_logging=debug_logging,
    )
    declaration = "\n".join(declaration_lines).replace("\n", newline)
    text = (
        text[:endglobals.start()]
        + declaration
        + newline
        + text[endglobals.start():]
    )

    main_anchor = "function main takes nothing returns nothing"
    if text.count(main_anchor) != 1:
        raise RuntimeError("war3map.j 中 main 锚点数量异常")
    main_start = text.index(main_anchor)
    main_end = text.find("endfunction", main_start)
    if main_end < 0:
        raise RuntimeError("war3map.j 中 main 函数缺少 endfunction")
    main_body = text[main_start:main_end]
    init_match = _find_initialization_call(main_body)
    init_line = init_match.group(0)
    indent = re.match(r"[ \t]*", init_line).group(0)
    init_replacement = (
        init_line
        + newline
        + indent
        + "call EEB_RobotInit()"
        + newline
        + indent
        + "call EET_FireLogInit()"
    )
    init_start = main_start + init_match.start()
    init_end = main_start + init_match.end()
    text = text[:init_start] + init_replacement + text[init_end:]

    module = (
        robot_script_module(debug_logging=debug_logging)
        + "\n\n"
        + FIRE_LOG_SCRIPT_MODULE
    ).replace("\n", newline)
    text = text.replace(
        main_anchor,
        module + newline + newline + main_anchor,
        1,
    )
    if output_newline != "\n":
        text = text.replace("\n", output_newline)
    return text.encode("utf-8", "surrogateescape")


def validate_script(
    data: bytes,
    *,
    debug_logging: bool = False,
) -> None:
    start_marker = b"// ==== ENGINEERING ROBOT SINGLETON START ===="
    end_marker = b"// ==== ENGINEERING ROBOT SINGLETON END ===="
    fire_start_marker = b"// ==== FIRE TOWER DEBUG START ===="
    fire_end_marker = b"// ==== FIRE TOWER DEBUG END ===="
    if data.count(start_marker) != 1 or data.count(end_marker) != 1:
        raise RuntimeError("robot singleton markers are not unique")
    if (
        data.count(fire_start_marker) != 1
        or data.count(fire_end_marker) != 1
    ):
        raise RuntimeError("fire tower debug markers are not unique")
    for legacy_log in (
        b"EET_FireLogAppend",
        b"EET_FireLogTimer",
        b"EET_FireLogLines",
        b"ALAS-FireTowerLog.txt",
    ):
        if legacy_log in data:
            raise RuntimeError(
                "legacy fire tower logging remains: "
                + legacy_log.decode("ascii")
            )
    if data.count(b"hashtable EEB_RobotTable = null") != 1:
        raise RuntimeError("robot singleton table declaration is not unique")
    declarations = [
        b"timer EEB_RobotSummonTimer = null",
        b"integer array EEB_RobotSummonAbility",
        b"boolean array EEB_RobotSummonQueued",
        b"hashtable EEB_OvertimeTable = null",
        b"hashtable EEB_OvertimeAutoTable = null",
        b"hashtable EEB_OvertimeResumeTable = null",
        b"hashtable EEB_OvertimeOrderTable = null",
        b"hashtable EEB_OvertimeReserveTable = null",
        b"group EEB_OvertimeGroup = null",
        b"timer EEB_OvertimeTimer = null",
        b"integer EEB_OvertimeTick = 0",
        b"integer array EEB_ResourceGoldPending",
        b"integer array EEB_ResourceLumberPending",
        b"integer array EEB_ResourceGoldLevel",
        b"integer array EEB_ResourceLumberLevel",
        b"integer array EEB_ResourceLastType",
        b"integer array EEB_ResourcePendingExpire",
        b"boolean array EEB_OvertimeUrgent",
    ]
    if debug_logging:
        declarations.extend([
            b"timer EEB_OvertimeClock = null",
            b"string array EEB_OvertimeLogLines",
            b"integer EEB_OvertimeLogSeq = 0",
            b"integer EEB_OvertimeLogNext = 0",
            b"integer EEB_OvertimeLogCount = 0",
            b"boolean EEB_OvertimeLogDirty = false",
            b"real EEB_OvertimeLogLastWrite = 0.0",
        ])
    for declaration in declarations:
        if data.count(declaration) != 1:
            raise RuntimeError(
                "robot overtime declaration is not unique: "
                + declaration.decode("ascii")
            )
    if not debug_logging:
        for forbidden in (
            b"timer EEB_OvertimeClock = null",
            b"string array EEB_OvertimeLogLines",
            b"integer EEB_OvertimeLogSeq = 0",
            b"integer EEB_OvertimeLogNext = 0",
            b"integer EEB_OvertimeLogCount = 0",
            b"boolean EEB_OvertimeLogDirty = false",
            b"real EEB_OvertimeLogLastWrite = 0.0",
        ):
            if forbidden in data:
                raise RuntimeError(
                    "disabled robot log declaration remains: "
                    + forbidden.decode("ascii")
                )
    for declaration in (
        b"hashtable EET_FireVictims = null",
        b"hashtable EET_FireExplosions = null",
        b"timer EET_FireClock = null",
        b"real array EET_FireBonus",
        b"real array EET_FireFullDamage",
        b"real array EET_FireFullRadius",
        b"real array EET_FireHalfDamage",
        b"real array EET_FireHalfRadius",
        b"real array EET_FireDelay",
    ):
        if data.count(declaration) != 1:
            raise RuntimeError(
                "fire tower debug declaration is not unique: "
                + declaration.decode("ascii")
            )
    if data.count(b"function EEB_RobotInit") != 1:
        raise RuntimeError("robot singleton initializer is not unique")
    if data.count(b"call EEB_RobotInit()") != 1:
        raise RuntimeError("robot singleton call is not unique")
    if data.count(
        b"function EEB_OnStrategicConstructFinish takes nothing"
    ) != 1:
        raise RuntimeError(
            "strategic building completion handler is not unique"
        )
    if data.count(b"call UnitAddAbility(mine, 'Agld')") != 1:
        raise RuntimeError(
            "gold mine resource ability activation is not unique"
        )
    if data.count(b"call UnitAddAbility(mine, 'Avul')") != 1:
        raise RuntimeError(
            "gold mine invulnerability activation is not unique"
        )
    if data.count(b"call SetResourceAmount(mine, 12500)") != 1:
        raise RuntimeError(
            "gold mine resource initialization is not unique"
        )
    for ability_id in POWER_FOUNTAIN_COMPLETION_ABILITY_IDS:
        add_ability = (
            "call UnitAddAbility(mine, '%s')" % ability_id
        ).encode("ascii")
        permanent = (
            "call UnitMakeAbilityPermanent(mine, true, '%s')" % ability_id
        ).encode("ascii")
        if data.count(add_ability) != 1 or data.count(permanent) != 1:
            raise RuntimeError(
                "power fountain completion ability is not unique: "
                + ability_id
            )
    for legacy in (
        b"EEB_FinishGoldMineSite",
        b"EEB_GoldMineReplaceTable",
        b"RemoveUnit(shell)",
        b"SetUnitPosition(completed",
    ):
        if legacy in data:
            raise RuntimeError(
                "legacy gold mine replacement remains: "
                + legacy.decode("ascii")
            )
    for contract in (
        b"function EEB_OvertimeApply",
        b"function EEB_OvertimeRemove",
        b"function EEB_OvertimeResourceMonitor",
        b"function EEB_OvertimeTryResourceBonus",
        b"function EEB_OvertimeGrantResourceBonus",
        b"function EEB_OvertimeRecordOrder",
        b"function EEB_OvertimeCaptureTrackedHarvestOrder",
        b"function EEB_OvertimeWorkTargetDistance",
        b"function EEB_OvertimeCurrentTargetMatchesWorkTarget",
        b"function EEB_OvertimePeriodic",
        b'OrderId("bloodlust")',
        b'OrderId("bloodluston")',
        b'OrderId("bloodlustoff")',
        b"ABILITY_ILF_LUMBER_CAPACITY",
        b"ABILITY_ILF_GOLD_CAPACITY",
        b"BlzGetAbilityIntegerLevelField",
        b"TriggerRegisterPlayerStateEvent",
        b"PLAYER_STATE_RESOURCE_GOLD",
        b"PLAYER_STATE_RESOURCE_LUMBER",
        b"SetTextTagPos(tt, GetUnitX(u) + 40.0, GetUnitY(u), 64.0)",
        b"SetTextTagText(tt, \"+\" + I2S(amount), 0.020)",
    ):
        if contract not in data:
            raise RuntimeError(
                "robot overtime runtime contract is missing: "
                + contract.decode("ascii")
            )
    if debug_logging:
        for marker in (
            b"function EEB_OvertimeLogFlush",
            b"PreloadGenEnd(\"ALAS-OvertimeLog.txt\")",
        ):
            if marker not in data:
                raise RuntimeError(
                    "robot overtime debug log contract is missing: "
                    + marker.decode("ascii")
                )
    else:
        for forbidden in (
            b"EEB_OvertimeClock",
            b"EEB_OvertimeLog",
            b"EEB_OvertimeTrace",
            b"EEB_OvertimeCheckpoint",
            b'PreloadGenEnd("ALAS-OvertimeLog.txt")',
            b'PreloadGenEnd("ALAS-EngineeringSummonLog.txt")',
            b"ALAS-OvertimeLog.txt",
            b"ALAS-EngineeringSummonLog.txt",
        ):
            if forbidden in data:
                raise RuntimeError(
                    "disabled robot diagnostic logging remains: "
                    + forbidden.decode("ascii")
                )
    if data.count(b"function EET_FireLogInit") != 1:
        raise RuntimeError("fire tower debug initializer is not unique")
    if data.count(b"call EET_FireLogInit()") != 1:
        raise RuntimeError("fire tower debug call is not unique")
    if debug_logging:
        if data.count(b"ALAS-EngineeringSummonLog.txt") != 1:
            raise RuntimeError(
                "engineering summon checkpoint log is not unique"
            )
    for legacy in (
        b"ENGINEERING TERMINAL START",
        b"EET_Init",
        b"UnitSetConstructionProgress",
    ):
        if legacy in data:
            raise RuntimeError("legacy engineering runtime remains")

    module_start = data.index(start_marker)
    module_end = data.index(end_marker, module_start) + len(end_marker)
    module = data[module_start:module_end].decode(
        "utf-8",
        "surrogateescape",
    )
    fire_module_start = data.index(fire_start_marker)
    fire_module_end = data.index(
        fire_end_marker,
        fire_module_start,
    ) + len(fire_end_marker)
    fire_module = data[fire_module_start:fire_module_end].decode(
        "utf-8",
        "surrogateescape",
    )
    if (
        "TriggerSleepAction" in module
        or "TriggerSleepAction" in fire_module
    ):
        raise RuntimeError("engineering runtime must not block in event callbacks")
    for legacy in (
        "SetUnitAcquireRange",
        "EET_ApplyUnitAcquireRange",
        "EET_ApplyBuildingAcquireRange",
        "call UnitRemoveAbility(u, originalId)",
        "call UnitAddAbility(u, swappedId)",
        "BlzSetAbilityIntegerLevelField",
        "function EEB_OvertimeRecalculate",
        "R0EY",
        "超远程火控补正",
    ):
        if legacy in module:
            raise RuntimeError("legacy engineering runtime remains")
    declarations = "\n".join(
        script_global_declarations(debug_logging=debug_logging)
    )
    harness = (
        "globals\n"
        + declarations
        + "\nendglobals\n"
        + module
        + "\n"
        + fire_module
    ).encode("utf-8")
    with tempfile.TemporaryDirectory(prefix="eeb-pjass-") as temp_name:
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
            raise RuntimeError("pjass failed:\n" + output)


LUA_MODULE_START = "-- ==== ENGINEERING TERMINAL LUA START ===="
LUA_MODULE_END = "-- ==== ENGINEERING TERMINAL LUA END ===="
LUA_BUILD_WRAPPER = (
    "globals\n"
    "endglobals\n"
    "function main takes nothing returns nothing\n"
    "    call RunInitializationTriggers()\n"
    "endfunction\n"
)


@functools.lru_cache(maxsize=2)
def engineering_lua_module(
    *,
    debug_logging: bool = False,
) -> str:
    patched = patch_script(
        LUA_BUILD_WRAPPER.encode("utf-8"),
        debug_logging=debug_logging,
    ).decode(
        "utf-8",
        "surrogateescape",
    )
    functions = LUA_PORT.transpile(
        patched,
        "engineering-terminal-lua",
    )
    runtime = LUA_PORT.RUNTIME_HEAD.replace(
        "if bj_lastCreatedGroup == nil then "
        "bj_lastCreatedGroup = CreateGroup() end\n",
        "",
        1,
    )
    tail = (
        "local __alasEngineeringInitTimer = CreateTimer()\n"
        "TimerStart(__alasEngineeringInitTimer, 0.20, false, function()\n"
        "  local ok, err = pcall(function()\n"
        "    EEB_RobotInit()\n"
        "    EET_FireLogInit()\n"
        "  end)\n"
        "  if not ok then\n"
        "    DisplayTextToPlayer(Player(0), 0, 0, "
        "\"|cffff0000[ALAS] Engineering terminal init failed: \" "
        ".. tostring(err) .. \"|r\")\n"
        "  end\n"
        "end)\n"
    )
    module = (
        LUA_MODULE_START
        + "\n"
        + runtime
        + "\n"
        + functions
        + "\n"
        + tail
        + "end\n"
        + LUA_MODULE_END
    )
    lua_ast.parse(module)
    return module


def patch_lua_script(
    data: bytes,
    *,
    debug_logging: bool = False,
) -> bytes:
    text = data.decode("utf-8", "surrogateescape")
    output_newline = (
        "\r\n"
        if "\r\n" in text
        else "\r"
        if "\r" in text
        else "\n"
    )
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    module = engineering_lua_module(debug_logging=debug_logging)
    start_count = text.count(LUA_MODULE_START)
    end_count = text.count(LUA_MODULE_END)
    if start_count == 1 and end_count == 1:
        start = text.index(LUA_MODULE_START)
        end = text.index(LUA_MODULE_END, start) + len(LUA_MODULE_END)
        text = text[:start] + module + text[end:]
    elif start_count or end_count:
        raise RuntimeError("war3map.lua 中工程终端模块标记不完整")
    else:
        text = text.rstrip() + "\n\n" + module + "\n"
    if output_newline != "\n":
        text = text.replace("\n", output_newline)
    return text.encode("utf-8", "surrogateescape")


def validate_lua_script(
    data: bytes,
    *,
    debug_logging: bool = False,
) -> None:
    text = data.decode("utf-8", "surrogateescape")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if (
        text.count(LUA_MODULE_START) != 1
        or text.count(LUA_MODULE_END) != 1
    ):
        raise RuntimeError("engineering Lua module markers are not unique")
    start = text.index(LUA_MODULE_START)
    end = text.index(LUA_MODULE_END, start) + len(LUA_MODULE_END)
    module = text[start:end]
    lua_ast.parse(module)
    tokens = [
        "function EEB_RobotInit()",
        "function EEB_OvertimeTryAutoCast(",
        "function EET_FireLogInit()",
    ]
    if debug_logging:
        tokens.append("function EEB_OvertimeCheckpoint(")
    for token in tokens:
        if module.count(token) != 1:
            raise RuntimeError(
                "engineering Lua runtime entry is not unique: " + token
            )
    for init_name in ("EEB_RobotInit", "EET_FireLogInit"):
        calls = re.findall(
            r"(?m)^[ \t]*" + init_name + r"\(\)[ \t]*$",
            module,
        )
        if len(calls) != 1:
            raise RuntimeError(
                "engineering Lua initializer call is not unique: "
                + init_name
            )
    if "TriggerSleepAction" in module:
        raise RuntimeError("engineering Lua runtime must not block in event callbacks")
    if debug_logging:
        if module.count("ALAS-EngineeringSummonLog.txt") != 1:
            raise RuntimeError(
                "engineering summon checkpoint log is not unique"
            )
    else:
        for forbidden in (
            "EEB_OvertimeClock",
            "EEB_OvertimeLog",
            "EEB_OvertimeTrace",
            "EEB_OvertimeCheckpoint",
            "PreloadGenEnd",
            "ALAS-OvertimeLog.txt",
            "ALAS-EngineeringSummonLog.txt",
        ):
            if forbidden in module:
                raise RuntimeError(
                    "disabled engineering Lua logging remains: "
                    + forbidden
                )


def _fields(record: dict[str, object]) -> dict[str, object]:
    fields: dict[object, object] = {}
    for mod_data in record["mods"]:
        fields[mod_data[0]] = mod_data[4]
        if mod_data[2] is not None:
            fields[(mod_data[0], mod_data[2])] = mod_data[4]
    return fields


def _verify_overtime_harvest_abilities(
    abilities_by_id: dict[str, dict[str, object]],
) -> None:
    expected = {
        OVERTIME_WORKER_HARVEST_ABILITY_ID: (2, 20, 20),
        OVERTIME_GHOUL_HARVEST_ABILITY_ID: (4, 40, None),
        OVERTIME_ALPHA_HARVEST_ABILITY_ID: (4, 40, 40),
        OVERTIME_EXCELLENT_HARVEST_ABILITY_ID: (6, 60, 60),
    }
    for ability_id, values in expected.items():
        fields = _fields(abilities_by_id[ability_id])
        if fields.get("alev") != 1:
            raise RuntimeError(ability_id + " overtime harvest must be one level")
        actual = tuple(
            None if value is None else fields.get(field_id)
            for field_id, value in zip(("Har1", "Har2", "Har3"), values)
        )
        if actual != values:
            raise RuntimeError(
                f"{ability_id} overtime harvest fields are {actual}"
            )


def verify_object_files(
    files: dict[str, bytes],
    resource_mode: str = RESOURCE_MODE_GOLD_LUMBER,
) -> None:
    """Verify the six-level tower chains and tiered engineering research."""

    resource_mode = normalize_resource_mode(resource_mode)
    if resource_mode == RESOURCE_MODE_AUTO:
        raise RuntimeError("resource mode must be resolved before verification")
    strategic_gold, strategic_lumber = resource_cost(
        STRATEGIC_BUILD_GOLD,
        STRATEGIC_BUILD_LUMBER,
        resource_mode,
    )

    _, _, abilities = parse_object_data(files["war3map.w3a"], "w3a")
    _, _, items = parse_object_data(files["war3map.w3t"], "w3t")
    _, _, buffs = parse_object_data(files["war3map.w3h"], "w3h")
    _, unit_orig, units = parse_object_data(files["war3map.w3u"], "w3u")
    _, _, upgrades = parse_object_data(files["war3map.w3q"], "w3q")

    abilities_by_id = {str(row["new"]): row for row in abilities}
    units_by_id = {
        str(row["new"]): row for row in [*unit_orig, *units]
    }
    upgrades_by_id = {str(row["new"]): row for row in upgrades}
    buffs_by_id = {str(row["new"]): row for row in buffs}
    _verify_overtime_harvest_abilities(abilities_by_id)

    if any(str(row["new"]) == "I0EJ" for row in items):
        raise RuntimeError("obsolete engineering terminal item remains")

    expected_ability_bases = {
        TEST_BUILD_ABILITY_ID: "ANbu",
        FIRE_BURN_ABILITY_ID: FIRE_BURN_BASE_ID,
        ROBOT_SUMMON_ABILITY_ID: "AIsh",
        ROBOT_FRENZY_ABILITY_ID: ROBOT_OVERTIME_ABILITY_BASE_ID,
        ROBOT_REPAIR_ABILITY_ID: "Ahrp",
        ROBOT_HARVEST_ABILITY_ID: "Ahar",
        EXCELLENT_ROBOT_HARVEST_ABILITY_ID: "Ahar",
        OVERTIME_WORKER_HARVEST_ABILITY_ID: "Ahar",
        OVERTIME_GHOUL_HARVEST_ABILITY_ID: "Ahrl",
        OVERTIME_ALPHA_HARVEST_ABILITY_ID: "Ahar",
        OVERTIME_EXCELLENT_HARVEST_ABILITY_ID: "Ahar",
        SKY_SPLASH_ABILITY_ID: "Aflk",
        EARTH_SPLASH_ABILITY_ID: "Afsh",
    }
    for ability_id, base_id in expected_ability_bases.items():
        row = abilities_by_id.get(ability_id)
        if row is None or row.get("old") != base_id:
            raise RuntimeError(
                ability_id + " ability is missing or has wrong base"
            )
    overtime_buff = buffs_by_id.get(ROBOT_OVERTIME_BUFF_ID)
    if overtime_buff is None or overtime_buff.get("old") != "Bfzy":
        raise RuntimeError("robot overtime buff is missing or has wrong base")
    overtime_buff_fields = _fields(overtime_buff)
    if overtime_buff_fields.get("fnam") != "奋斗":
        raise RuntimeError("robot overtime buff has the wrong name")
    if overtime_buff_fields.get("fart") != (
        r"ReplaceableTextures\CommandButtons\BTNBloodLust.blp"
    ):
        raise RuntimeError("robot overtime buff has the wrong icon")
    if "BloodlustTarget.mdl" not in str(
        overtime_buff_fields.get("ftat", "")
    ):
        raise RuntimeError(
            "robot overtime buff is missing the red target effect"
        )
    overtime_fields = _fields(
        abilities_by_id[ROBOT_FRENZY_ABILITY_ID]
    )
    expected_overtime_fields = {
        "anam": "奋斗",
        "atp1": "奋斗",
        "abuf": ROBOT_OVERTIME_BUFF_ID,
        "areq": "",
        "arqa": 0,
        "aart": r"ReplaceableTextures\CommandButtons\BTNBloodLustOn.blp",
        "arar": r"ReplaceableTextures\CommandButtons\BTNBloodLustOn.blp",
        "auar": r"ReplaceableTextures\CommandButtons\BTNBloodLustOff.blp",
        "ahky": "G",
        "auhk": "G",
        "atar": (
            "air,ground,friend,organic,mechanical,self,neutral,vuln,invu"
        ),
        "Blo1": 0.50,
        "Blo2": 0.20,
        "aran": OVERTIME_CAST_RANGE,
        "adur": 60.0,
        "acdn": 10.0,
        "amcs": 0,
        "aite": 0,
    }
    def field_mismatch(key: str, expected: object) -> bool:
        actual = overtime_fields.get(key)
        if isinstance(actual, (int, float)) and isinstance(
            expected, (int, float)
        ):
            return abs(float(actual) - float(expected)) > 0.0001
        return actual != expected

    mismatches = [
        f"{key}={overtime_fields.get(key)!r} (expected {value!r})"
        for key, value in expected_overtime_fields.items()
        if field_mismatch(key, value)
    ]
    if mismatches:
        raise RuntimeError(
            "robot overtime ability fields are incorrect: "
            + "; ".join(mismatches)
        )
    for ability_ids, base_id in (
        (SKY_SPLASH_ABILITY_IDS[1:], "Aflk"),
        (EARTH_SPLASH_ABILITY_IDS[1:], "Afsh"),
        (FIRE_BURN_ABILITY_IDS[1:], FIRE_BURN_BASE_ID),
        (FROST_ATTACK_ABILITY_IDS, FROST_ATTACK_ABILITY_ID),
    ):
        for ability_id in ability_ids:
            row = abilities_by_id.get(ability_id)
            if row is None or row.get("old") != base_id:
                raise RuntimeError(
                    ability_id + " leveled tower ability is missing"
                )
    for ability_id, slot_count in zip(
        TOWER_INVENTORY_ABILITY_IDS,
        TOWER_ITEM_SLOT_COUNTS,
    ):
        row = abilities_by_id.get(ability_id)
        if row is None or row.get("old") != "AInv":
            raise RuntimeError(
                ability_id + " inventory ability is missing"
            )
        if _fields(row).get("inv1") != slot_count:
            raise RuntimeError(
                ability_id + " has the wrong inventory slot count"
            )
    detection = abilities_by_id.get(DEATH_TOWER_DETECTION_ABILITY_ID)
    if detection is None or detection.get("old") != "AIta":
        raise RuntimeError("death tower detection ability is missing")
    detection_fields = _fields(detection)
    if (
        detection_fields.get("anam") != "死亡侦测"
        or detection_fields.get("abpx") != 0
        or detection_fields.get("abpy") != 2
    ):
        raise RuntimeError("death tower detection display is incorrect")

    for unit_id, position, hotkey in STRATEGIC_BUILD_BUTTONS:
        strategic = units_by_id.get(unit_id)
        expected_old = (
            HUB_BASE_ID
            if unit_id == GOLD_MINE_SITE_ID
            else POWER_FOUNTAIN_UNIT_ID
        )
        if strategic is None or strategic.get("old") != expected_old:
            raise RuntimeError(
                unit_id + " strategic building button is missing"
            )
        strategic_fields = _fields(strategic)
        if (
            strategic_fields.get("ubpx") != position[0]
            or strategic_fields.get("ubpy") != position[1]
            or strategic_fields.get("uhot") != hotkey
        ):
            raise RuntimeError(
                unit_id + " strategic building button is incorrect"
            )
        for field_id, expected_value in STRATEGIC_BUILD_TEXT.get(
            unit_id, ()
        ):
            if strategic_fields.get(field_id) != expected_value:
                raise RuntimeError(
                    unit_id + " strategic building display is incorrect"
                )
            validate_ui_copy_layout(
                str(expected_value),
                unit_id + "." + field_id,
                allow_line_breaks=False,
                allow_empty=(field_id == "utub"),
            )
        if unit_id == POWER_FOUNTAIN_SITE_ID and (
            strategic_fields.get("ugol") != strategic_gold
            or strategic_fields.get("ulum") != strategic_lumber
            or strategic_fields.get("ubld")
            != POWER_FOUNTAIN_BUILD_TIME
            or strategic_fields.get("uabi") != "Avul"
        ):
            raise RuntimeError(
                "power fountain construction site fields are incorrect"
            )
    gold_mine_site = units_by_id.get(GOLD_MINE_SITE_ID)
    if (
        gold_mine_site is None
        or gold_mine_site.get("old") != HUB_BASE_ID
    ):
        raise RuntimeError("gold mine construction site is missing")
    gold_mine_site_fields = _fields(gold_mine_site)
    if (
        gold_mine_site_fields.get("uabi") != ""
        or gold_mine_site_fields.get("umdl") != GOLD_MINE_MODEL
        or gold_mine_site_fields.get("ubld") != GOLD_MINE_BUILD_TIME
        or gold_mine_site_fields.get("ugol") != strategic_gold
        or gold_mine_site_fields.get("ulum") != strategic_lumber
        or gold_mine_site_fields.get("uarm") != "Wood"
        or gold_mine_site_fields.get("udty") != "fort"
        or gold_mine_site_fields.get("upat")
        != r"PathTextures\16x16Goldmine.tga"
    ):
        raise RuntimeError(
            "gold mine construction site fields are incorrect"
        )

    for robot_id, robot_name in (
        (ROBOT_UNIT_ID, "Alpha 工程机器人"),
        (EXCELLENT_ROBOT_UNIT_ID, "卓越工程机器人"),
    ):
        robot = units_by_id.get(robot_id)
        if robot is None or robot.get("old") != ROBOT_BASE_ID:
            raise RuntimeError(robot_id + " is missing or has wrong base")
        robot_fields = _fields(robot)
        robot_abilities = {
            part
            for part in str(robot_fields.get("uabi", "")).split(",")
            if part
        }
        expected_harvest_id = (
            ROBOT_HARVEST_ABILITY_ID
            if robot_id == ROBOT_UNIT_ID
            else EXCELLENT_ROBOT_HARVEST_ABILITY_ID
        )
        if robot_abilities != {
            TEST_BUILD_ABILITY_ID,
            ROBOT_FRENZY_ABILITY_ID,
            ROBOT_REPAIR_ABILITY_ID,
            expected_harvest_id,
        }:
            raise RuntimeError(robot_id + " ability list is incorrect")
        if str(robot_fields.get("ubui", "")) != BUILDABLE_IDS:
            raise RuntimeError(robot_id + " build list is incorrect")
        if robot_fields.get("unam") != robot_name:
            raise RuntimeError(robot_id + " has the wrong name")
        if robot_fields.get("ubdg") != 0:
            raise RuntimeError(robot_id + " was marked as a building")
        if robot_fields.get("utyp") != "Peon,Mechanical":
            raise RuntimeError(robot_id + " is not a mechanical worker")
        if robot_fields.get("uacq") != 0.0:
            raise RuntimeError(robot_id + " can auto-acquire enemies")
        if robot_fields.get("ucol") != 16.0:
            raise RuntimeError(robot_id + " collision is incorrect")
        expected_move_speed = (
            ROBOT_MOVE_SPEED
            if robot_id == ROBOT_UNIT_ID
            else EXCELLENT_ROBOT_MOVE_SPEED
        )
        if robot_fields.get("umvs") != expected_move_speed:
            raise RuntimeError(robot_id + " movement speed is incorrect")

    hub = units_by_id.get(HUB_ID)
    if hub is None or hub.get("old") != HUB_BASE_ID:
        raise RuntimeError("engineering hub custom base is incorrect")
    hub_fields = _fields(hub)
    if str(hub_fields.get("ures", "")) != ",".join(ALPHA_HUB_TECH_IDS):
        raise RuntimeError("alpha engineering hub research list is incorrect")
    if TOWER_AUTH_TECH_ID in str(hub_fields.get("ures", "")).split(","):
        raise RuntimeError("engineering authorization leaked into hub menu")
    if hub_fields.get("uupt") != EXCELLENT_HUB_ID:
        raise RuntimeError("alpha engineering hub upgrade target is incorrect")
    if hub_fields.get("upgr") != "":
        raise RuntimeError("alpha engineering hub still inherits masonry")
    if hub_fields.get("unam") != "|cff6295E3Alpha 工程枢纽|r":
        raise RuntimeError("alpha engineering hub name is incorrect")
    if hub_fields.get("ussc") != 3.75 or hub_fields.get("uslz") != 0.0:
        raise RuntimeError("engineering hub selection scale is incorrect")
    excellent_hub = units_by_id.get(EXCELLENT_HUB_ID)
    if excellent_hub is None or excellent_hub.get("old") != HUB_BASE_ID:
        raise RuntimeError("excellent engineering hub is missing")
    excellent_fields = _fields(excellent_hub)
    if str(excellent_fields.get("ures", "")) != ",".join(
        VISIBLE_TOWER_TECH_IDS
    ):
        raise RuntimeError("excellent hub research list is incorrect")
    if excellent_fields.get("uupt") != "":
        raise RuntimeError("excellent hub still has an upgrade target")
    if excellent_fields.get("upgr") != "":
        raise RuntimeError("excellent hub still inherits masonry")
    if excellent_fields.get("ureq") != "R0ER,R0EV":
        raise RuntimeError("excellent hub requirements are incorrect")
    expected_excellent_gold, expected_excellent_lumber = resource_cost(
        EXCELLENT_HUB_UPGRADE_GOLD,
        EXCELLENT_HUB_UPGRADE_LUMBER,
        resource_mode,
    )
    if (
        excellent_fields.get("ugol") != expected_excellent_gold
        or excellent_fields.get("ulum") != expected_excellent_lumber
        or excellent_fields.get("ubld") != EXCELLENT_HUB_UPGRADE_TIME
    ):
        raise RuntimeError("excellent hub upgrade cost is incorrect")
    if excellent_fields.get("urqc") != 2:
        raise RuntimeError("excellent hub requirement count is incorrect")
    if (
        excellent_fields.get("uhot") != "U"
        or excellent_fields.get("ubpx") != 0
        or excellent_fields.get("ubpy") != 1
    ):
        raise RuntimeError("excellent hub upgrade button is incorrect")

    expected_level_ids = {
        level_id
        for tower_id, *_rest in TOWER_DEFINITIONS
        for level_id in TOWER_LEVEL_IDS[tower_id]
    }
    tower_level_ids = set(units_by_id).intersection(expected_level_ids)
    if tower_level_ids != expected_level_ids:
        missing = sorted(expected_level_ids - tower_level_ids)
        raise RuntimeError(
            "engineering tower levels are incomplete: " + ", ".join(missing)
        )

    for tower_id, base_id, tower_name, _tip, hotkey, position in (
        TOWER_DEFINITIONS
    ):
        level_ids = TOWER_LEVEL_IDS[tower_id]
        base_hp = TOWER_BASE_HP[tower_id]
        base_cool = TOWER_BASE_COOLDOWN[tower_id]
        base_armor = TOWER_BASE_ARMOR[tower_id]
        for level_index, level_id in enumerate(level_ids):
            row = units_by_id[level_id]
            fields = _fields(row)
            if row.get("old") != base_id:
                raise RuntimeError(level_id + " has the wrong base object")
            if fields.get("unam") != _tower_level_name(
                tower_name,
                level_index,
            ):
                raise RuntimeError(level_id + " has the wrong name")
            if fields.get("ubld") != TOWER_LEVEL_BUILD_TIMES[level_index]:
                raise RuntimeError(level_id + " has the wrong build time")
            next_id = (
                level_ids[level_index + 1]
                if level_index + 1 < len(level_ids)
                else ""
            )
            if fields.get("uupt") != next_id:
                raise RuntimeError(level_id + " has the wrong upgrade target")
            requirements = _tower_level_requirements(level_index)
            if fields.get("ureq") != requirements:
                raise RuntimeError(level_id + " has the wrong requirements")
            if fields.get("urqc") != len(
                TOWER_LEVEL_TECH_REQUIREMENTS[level_index]
            ):
                raise RuntimeError(level_id + " has the wrong requirement count")
            if fields.get("upap") != TOWER_PREVENT_PLACEMENT:
                raise RuntimeError(level_id + " has invalid placement blocking")
            if fields.get("upar") != "":
                raise RuntimeError(level_id + " has terrain placement limits")
            expected_tech_list = _tower_level_upgrade_list(level_index)
            if fields.get("upgr") != expected_tech_list:
                raise RuntimeError(level_id + " has the wrong tower technologies")
            expected_cost = _tower_level_object_cost(
                tower_id,
                level_index,
                resource_mode,
            )
            if (
                fields.get("ugol") != expected_cost[0]
                or fields.get("ulum") != expected_cost[1]
            ):
                raise RuntimeError(level_id + " has incorrect resource cost")
            displayed_cost = _tower_level_upgrade_displayed_cost(
                tower_id,
                level_index,
                resource_mode,
            )
            if displayed_cost[0] < 0 or displayed_cost[1] < 0:
                raise RuntimeError(level_id + " has a negative upgrade cost")
            expected_hp = int(
                base_hp * TOWER_LEVEL_HP_RATES[level_index] + 0.5
            )
            if fields.get("uhpm") != expected_hp:
                raise RuntimeError(level_id + " has incorrect health")
            expected_armor = base_armor + TOWER_LEVEL_ARMOR[level_index]
            if fields.get("udef") != expected_armor:
                raise RuntimeError(level_id + " has incorrect armor")
            expected_damage = _tower_level_damage_plus(
                tower_id,
                level_index,
            )
            if fields.get("ua1b") != expected_damage:
                raise RuntimeError(level_id + " has incorrect damage")
            expected_cool = base_cool / TOWER_LEVEL_ATTACK_RATES[level_index]
            if abs(float(fields.get("ua1c", -1.0)) - expected_cool) > 0.0001:
                raise RuntimeError(level_id + " has incorrect attack cooldown")
            expected_weapon_range = (
                TOWER_BASE_RANGE[tower_id]
                + TOWER_LEVEL_RANGE_BONUS[level_index]
            )
            if abs(
                float(fields.get("ua1r", -1.0))
                - expected_weapon_range
            ) > 0.0001:
                raise RuntimeError(
                    level_id + " has incorrect base attack range"
                )
            expected_acquire = (
                TOWER_BASE_RANGE[tower_id]
                + TOWER_LEVEL_RANGE_BONUS[level_index]
                + TOWER_RANGE_TECH_MAX_BONUS
            )
            if abs(
                float(fields.get("uacq", -1.0)) - expected_acquire
            ) > 0.0001:
                raise RuntimeError(level_id + " has incorrect acquire range")
            for ability_id in _tower_level_extra_abilities(
                tower_id,
                level_index,
            ):
                if ability_id not in str(fields.get("uabi", "")).split(","):
                    raise RuntimeError(
                        level_id + " is missing ability " + ability_id
                    )
            inventory_ability = TOWER_INVENTORY_ABILITY_IDS[level_index]
            if inventory_ability not in str(fields.get("uabi", "")).split(","):
                raise RuntimeError(
                    level_id + " is missing inventory ability "
                    + inventory_ability
                )
            if tower_id == SKY_TOWER_ID:
                if fields.get("ua1g") != SKY_TOWER_WEAPON_TARGETS:
                    raise RuntimeError("sky tower has incorrect targets")
                expected_splash = {
                    "ua1w": SKY_TOWER_SPLASH_WEAPON_TYPE,
                    "ua1f": SKY_TOWER_FULL_DAMAGE_RADII[level_index],
                    "ua1h": SKY_TOWER_MEDIUM_DAMAGE_RADII[level_index],
                    "ua1q": SKY_TOWER_SMALL_DAMAGE_RADII[level_index],
                    "uhd1": SKY_TOWER_MEDIUM_DAMAGE_FACTOR,
                    "uqd1": SKY_TOWER_SMALL_DAMAGE_FACTOR,
                    "ua1p": SKY_TOWER_SPLASH_TARGETS,
                    "udl1": 0.0,
                    "usd1": 0.0,
                    "usr1": 0.0,
                }
                mismatches = [
                    key + "=" + repr(fields.get(key))
                    for key, value in expected_splash.items()
                    if fields.get(key) != value
                ]
                if mismatches:
                    raise RuntimeError(
                        level_id
                        + " has incorrect native splash fields: "
                        + "; ".join(mismatches)
                    )
                if SKY_SPLASH_ABILITY_ID in str(
                    fields.get("uabi", "")
                ).split(","):
                    raise RuntimeError(
                        level_id + " still has the obsolete splash ability"
                    )
            elif tower_id == EARTH_TOWER_ID:
                if fields.get("ua1g") != EARTH_TOWER_WEAPON_TARGETS:
                    raise RuntimeError("earth tower cannot target trees")
                expected_splash = {
                    "ua1w": EARTH_TOWER_SPLASH_WEAPON_TYPE,
                    "ua1f": EARTH_TOWER_FULL_DAMAGE_RADII[level_index],
                    "ua1h": EARTH_TOWER_MEDIUM_DAMAGE_RADII[level_index],
                    "ua1q": EARTH_TOWER_SMALL_DAMAGE_RADII[level_index],
                    "uhd1": EARTH_TOWER_MEDIUM_DAMAGE_FACTOR,
                    "uqd1": EARTH_TOWER_SMALL_DAMAGE_FACTOR,
                    "ua1p": EARTH_TOWER_SPLASH_TARGETS,
                    "udl1": 0.0,
                    "usd1": 0.0,
                    "usr1": 0.0,
                }
                mismatches = [
                    key + "=" + repr(fields.get(key))
                    for key, value in expected_splash.items()
                    if fields.get(key) != value
                ]
                if mismatches:
                    raise RuntimeError(
                        level_id
                        + " has incorrect native splash fields: "
                        + "; ".join(mismatches)
                    )
                if EARTH_SPLASH_ABILITY_ID in str(
                    fields.get("uabi", "")
                ).split(","):
                    raise RuntimeError(
                        level_id + " still has the obsolete splash ability"
                    )
            elif "tree" in str(fields.get("ua1g", "")).split(","):
                raise RuntimeError(level_id + " should not target trees")
            if tower_id == DEATH_TOWER_ID:
                if fields.get("usin") != DEATH_TOWER_NIGHT_SIGHT:
                    raise RuntimeError(
                        level_id + " has the wrong night vision"
                    )
            expected_hotkey = hotkey if level_index == 0 else "U"
            expected_x = position[0] if level_index == 0 else 0
            expected_y = position[1] if level_index == 0 else 1
            if (
                fields.get("uhot") != expected_hotkey
                or fields.get("ubpx") != expected_x
                or fields.get("ubpy") != expected_y
            ):
                raise RuntimeError(level_id + " has the wrong build button")

    expected_upgrade_ids = set(MANAGED_TECH_IDS) | {TOWER_AUTH_TECH_ID}
    missing_upgrade_ids = expected_upgrade_ids - set(upgrades_by_id)
    if missing_upgrade_ids:
        raise RuntimeError(
            "engineering research object list is incomplete: missing "
            + ", ".join(sorted(missing_upgrade_ids))
        )
    obsolete_upgrade_ids = set(upgrades_by_id).intersection(
        set(OBSOLETE_TECH_IDS)
    )
    if obsolete_upgrade_ids:
        raise RuntimeError(
            "obsolete engineering research objects remain: "
            + ", ".join(sorted(obsolete_upgrade_ids))
        )
    for (
        upgrade_id,
        name,
        _hotkey,
        _button_pos,
        gold_cost,
        lumber_cost,
        research_time,
        requirements,
    ) in TOWER_TECH_DEFINITIONS:
        fields = _fields(upgrades_by_id[upgrade_id])
        expected_gold, expected_lumber = resource_cost(
            gold_cost,
            lumber_cost,
            resource_mode,
        )
        expected = {
            "glvl": 1,
            "gglb": expected_gold,
            "glmb": expected_lumber,
            "gtib": research_time,
            "gef1": "-",
            "greq": ",".join(requirements),
            "grqc": len(requirements),
            "gnam": name,
        }
        mismatches = [
            key + "=" + repr(fields.get(key)) + " expected " + repr(value)
            for key, value in expected.items()
            if fields.get(key) != value
        ]
        if abs(float(fields.get("gba1", -1.0))) > 0.0001:
            mismatches.append("gba1")
        if mismatches:
            raise RuntimeError(
                upgrade_id + " fields are incorrect: " + "; ".join(mismatches)
            )
    range_fields = _fields(upgrades_by_id[TOWER_RANGE_TECH_ID])
    expected_range = {
        "glvl": len(TOWER_RANGE_TECH_VALUES),
        "gef1": "ratr",
    }
    for level, display_value in enumerate(
        TOWER_RANGE_TECH_VALUES,
        start=1,
    ):
        expected_range[("gnam", level)] = (
            COMBAT_TECH_LEVEL_PREFIXES[level - 1]
            + "工程射程校准"
        )
        expected_range[("gtp1", level)] = (
            COMBAT_TECH_LEVEL_PREFIXES[level - 1]
            + "工程射程校准"
        )
        expected_range[("greq", level)] = ""
        expected_range[("grqc", level)] = 0
        expected_range[("gub1", level)] = range_fields.get(
            ("gub1", level),
            "",
        )
        if f"攻击距离 +{display_value:g}" not in expected_range[
            ("gub1", level)
        ]:
            raise RuntimeError(
                f"range technology level {level} tooltip is incorrect"
            )
    range_mismatches = [
        f"{key}={range_fields.get(key)!r} expected {value!r}"
        for key, value in expected_range.items()
        if range_fields.get(key) != value
    ]
    if abs(
        float(range_fields.get("gba1", -1.0))
        - TOWER_RANGE_TECH_VALUES[0]
    ) > 0.0001:
        range_mismatches.append("gba1")
    if abs(
        float(range_fields.get("gmo1", -1.0))
        - (
            TOWER_RANGE_TECH_VALUES[1]
            - TOWER_RANGE_TECH_VALUES[0]
        )
    ) > 0.0001:
        range_mismatches.append("gmo1")
    if range_mismatches:
        raise RuntimeError(
            "range technology fields are incorrect: "
            + "; ".join(range_mismatches)
        )

    rate_fields = _fields(upgrades_by_id[TOWER_RATE_TECH_ID])
    expected_rate = {
        "glvl": len(TOWER_RATE_TECH_VALUES),
        "gef1": "rats",
    }
    for level in range(1, len(TOWER_RATE_TECH_VALUES) + 1):
        expected_rate[("gnam", level)] = (
            COMBAT_TECH_LEVEL_PREFIXES[level - 1]
            + "工程射速校准"
        )
        expected_rate[("gtp1", level)] = (
            COMBAT_TECH_LEVEL_PREFIXES[level - 1]
            + "工程射速校准"
        )
        expected_rate[("greq", level)] = ""
        expected_rate[("grqc", level)] = 0
    rate_mismatches = [
        f"{key}={rate_fields.get(key)!r} expected {value!r}"
        for key, value in expected_rate.items()
        if rate_fields.get(key) != value
    ]
    if abs(
        float(rate_fields.get("gba1", -1.0)) - TOWER_RATE_TECH_VALUES[0]
    ) > 0.0001:
        rate_mismatches.append("gba1")
    if abs(
        float(rate_fields.get("gmo1", -1.0))
        - (TOWER_RATE_TECH_VALUES[1] - TOWER_RATE_TECH_VALUES[0])
    ) > 0.0001:
        rate_mismatches.append("gmo1")
    if rate_mismatches:
        raise RuntimeError(
            "rate technology fields are incorrect: "
            + "; ".join(rate_mismatches)
        )

    auth_fields = _fields(upgrades_by_id[TOWER_AUTH_TECH_ID])
    if auth_fields.get("ginh") != 1 or auth_fields.get("glvl") != 1:
        raise RuntimeError("engineering authorization upgrade is invalid")

    obsolete = set(OBSOLETE_TECH_IDS)
    for row in [*unit_orig, *units]:
        applied = set(str(_fields(row).get("upgr", "")).split(","))
        if applied.intersection(obsolete):
            raise RuntimeError(
                str(row["new"]) + " still has obsolete tower technologies"
            )


def read_map_script(archive: W.MPQArchive) -> tuple[str, bytes, str]:
    jass = None
    for internal in (
        "war3map.j",
        "scripts\\war3map.j",
        "Scripts\\war3map.j",
    ):
        data = archive.read_file(internal) or b""
        if data:
            jass = (internal, data)
            break
    lua = None
    for internal in (
        "war3map.lua",
        "scripts\\war3map.lua",
        "Scripts\\war3map.lua",
    ):
        data = archive.read_file(internal) or b""
        if data:
            lua = (internal, data)
            break
    if jass and lua:
        raise RuntimeError("地图同时包含 JASS 和 Lua 脚本")
    if lua:
        return lua[0], lua[1], "lua"
    if jass:
        return jass[0], jass[1], "jass"
    raise RuntimeError("无法读取 war3map.j 或 war3map.lua")


def alas_prefixed_title(title: str, fallback: str) -> str:
    value = title.strip()
    if not value:
        value = fallback.strip()
    if re.match(r"(?i)^alas(?:\s|$)", value):
        return value
    return "alas " + value if value else "alas"


MAP_TITLE_WTS_LAYERS = (
    r"_Locales\zhCN.w3mod\war3map.wts",
    "war3map.wts",
)


def _is_wts_data(data: bytes) -> bool:
    return bool(data) and b"STRING" in data.upper()


def read_map_wts_layers(
    path: Path,
    fallback: bytes | tuple[bytes, ...] = b"",
) -> tuple[bytes, ...]:
    layers: list[bytes] = []

    def add(data: bytes) -> None:
        value = bytes(data)
        if _is_wts_data(value) and value not in layers:
            layers.append(value)

    try:
        from doctor.mpq import mpqread

        archive = mpqread.Archive(str(path))
        for internal in MAP_TITLE_WTS_LAYERS:
            add(archive.read(internal) or b"")
    except (Exception, SystemExit):
        pass
    try:
        archive = W.MPQArchive(str(path))
        try:
            for internal in MAP_TITLE_WTS_LAYERS:
                add(archive.read_file(internal) or b"")
        finally:
            archive.close()
    except Exception:
        pass
    fallbacks = (
        (bytes(fallback),)
        if isinstance(fallback, (bytes, bytearray, memoryview))
        else tuple(fallback)
    )
    for data in fallbacks:
        add(data)
    return tuple(layers)


def read_map_wts(path: Path, fallback: bytes = b"") -> bytes:
    layers = read_map_wts_layers(path, fallback)
    return layers[0] if layers else bytes(fallback)


def resolve_map_title(
    map_info: dict[str, object],
    wts_data: bytes | tuple[bytes, ...] | list[bytes],
    fallback: str = "",
) -> str:
    raw = map_info.get("name", b"")
    value = (
        raw.decode("utf-8", "replace")
        if isinstance(raw, bytes)
        else str(raw)
    ).strip()
    match = re.fullmatch(r"\s*TRIGSTR_0*(\d+)\s*", value, re.I)
    if match:
        key = int(match.group(1))
        layers = (
            (bytes(wts_data),)
            if isinstance(wts_data, (bytes, bytearray, memoryview))
            else tuple(wts_data)
        )
        for layer in layers:
            resolved = NAMES.wts_strings(bytes(layer)).get(key, "").strip()
            if resolved and not re.fullmatch(
                r"\s*TRIGSTR_0*\d+\s*",
                resolved,
                re.I,
            ):
                value = resolved
                break
    if not value or re.fullmatch(
        r"\s*TRIGSTR_0*\d+\s*",
        value,
        re.I,
    ):
        value = fallback.strip()
    return value


def build_map(
    source: Path,
    output: Path,
    game_root: Path,
    resource_mode: str = RESOURCE_MODE_AUTO,
    refresh_managed: bool = False,
    require_backpack: bool = False,
    debug_logging: bool = False,
) -> dict[str, object]:
    source = source.resolve()
    output = output.resolve()
    if source == output:
        raise RuntimeError("输出不能覆盖源地图")

    archive = W.MPQArchive(str(source))
    try:
        script_internal, source_script, script_type = read_map_script(
            archive
        )
        source_objects = {
            extension: archive.read_file("war3map." + extension)
            for extension in ("w3a", "w3t", "w3h", "w3u", "w3q")
        }
        source_map_info = archive.read_file("war3map.w3i") or b""
        source_wts = archive.read_file("war3map.wts") or b""
    finally:
        archive.close()
    source_wts_layers = read_map_wts_layers(source, source_wts)
    source_hm3w_title = NAMES.read_hm3w(source)
    source_has_backpack = False
    if source_objects.get("w3t"):
        _, _, source_items = parse_object_data(
            source_objects["w3t"],
            "w3t",
        )
        source_has_backpack = any(
            str(row["new"]) == "B30B" for row in source_items
        )
    if require_backpack and not source_has_backpack:
        raise RuntimeError(
            "source map does not contain the B30B backpack object"
        )
    resolved_resource_mode = resolve_resource_mode(
        resource_mode,
        source_script,
    )

    casc = CascWC3(str(game_root))
    try:
        game = GameBase(casc=casc, balance=None, locale="zhcn")
        unit_table = build_map_unit_table(
            game,
            source_objects.get("w3u"),
        )
        fresh_files, summary = build_object_files(
            game,
            unit_table,
            resolved_resource_mode,
            refresh_managed,
        )
    finally:
        casc.on_close()

    existing_objects = {
        extension: data
        for extension, data in source_objects.items()
        if data
    }
    files = merge_or_replace_object_files(existing_objects, fresh_files)
    if script_type == "lua":
        patched_script = patch_lua_script(
            source_script,
            debug_logging=debug_logging,
        )
    else:
        patched_script = patch_script(
            source_script,
            debug_logging=debug_logging,
        )
    if source_has_backpack:
        _, _, output_items = parse_object_data(
            files["war3map.w3t"],
            "w3t",
        )
        if not any(str(row["new"]) == "B30B" for row in output_items):
            raise RuntimeError("B30B backpack object was lost during build")
        if b"B30B" not in patched_script:
            raise RuntimeError("B30B backpack runtime was lost during build")
    if script_type == "lua":
        validate_lua_script(
            patched_script,
            debug_logging=debug_logging,
        )
    else:
        validate_script(
            patched_script,
            debug_logging=debug_logging,
        )
    verify_object_files(files, resolved_resource_mode)

    output.parent.mkdir(parents=True, exist_ok=True)
    if not source_map_info:
        raise RuntimeError("source map does not contain war3map.w3i")
    map_info = W3I.parse_or_tolerant(source_map_info)
    display_title = alas_prefixed_title(
        resolve_map_title(
            map_info,
            source_wts_layers,
            source_hm3w_title or source.stem,
        ),
        source.stem,
    )
    map_info["name"] = display_title.encode("utf-8")
    patches = [(script_internal, patched_script)]
    patches.extend(sorted(files.items()))
    patches.append(("war3map.w3i", W3I.write(map_info)))
    MPQ.patch(
        source,
        patches,
        out_path=output,
        backup=False,
        compact=False,
    )
    if source_hm3w_title is not None:
        NAMES.patch_hm3w(
            output,
            display_title,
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
        "script_type": script_type,
        "script_internal": script_internal,
        "script_bytes": len(patched_script),
        "objects": summary,
        "resource_mode": resolved_resource_mode,
        "refresh_managed": refresh_managed,
        "source_has_backpack": source_has_backpack,
        "debug_logging": debug_logging,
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
    resource_mode: str = RESOURCE_MODE_AUTO,
    refresh_managed: bool = False,
    require_backpack: bool = False,
    debug_logging: bool = False,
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
                        resource_mode,
                        refresh_managed,
                        require_backpack,
                        debug_logging=debug_logging,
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
                        "resource_mode": report["resource_mode"],
                        "debug_logging": report["debug_logging"],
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
        "resource_mode": resource_mode,
        "debug_logging": debug_logging,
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
    parser.add_argument(
        "--resource-mode",
        choices=RESOURCE_MODE_CHOICES,
        default=RESOURCE_MODE_AUTO,
    )
    parser.add_argument(
        "--refresh-managed",
        action="store_true",
        help="replace existing managed engineering objects and runtime modules",
    )
    parser.add_argument(
        "--require-backpack",
        action="store_true",
        help="fail unless the B30B backpack object and runtime are preserved",
    )
    args = parser.parse_args()
    try:
        if args.source.suffix.lower() == ".w3n":
            report = build_campaign(
                args.source,
                args.output,
                args.game_root,
                resource_mode=args.resource_mode,
                refresh_managed=args.refresh_managed,
                require_backpack=args.require_backpack,
            )
        else:
            report = build_map(
                args.source,
                args.output,
                args.game_root,
                resource_mode=args.resource_mode,
                refresh_managed=args.refresh_managed,
                require_backpack=args.require_backpack,
            )
    except Exception as exc:
        print("BUILD FAILED: " + str(exc), file=sys.stderr)
        return 1
    for key, value in report.items():
        print("%s=%s" % (key, value))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
