#!/usr/bin/env python3
"""Port only the item/skill browser and three custom weapons to Forsaken 3.0.1.

The target is a Reforged Lua campaign with per-chapter object data.  This tool
does not copy wings, mounts, task fixes, save repair, pet fixes, or other
iteration artifacts from the older campaign build.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Mapping

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
RECOVER = ROOT / "tools" / "recover"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DOCTOR))
sys.path.insert(0, str(RECOVER))

import add_warglaive_lt30 as WGL  # noqa: E402
import alas_item_rules as ITEM_RULES  # noqa: E402
import artifact_hotkeys as ARTIFACT_HOTKEYS  # noqa: E402
import campaign_paths as CAMP  # noqa: E402
import generated_ids as GENERATED  # noqa: E402
import merge_w3obj as M  # noqa: E402
import mpq_listfile as LISTFILE  # noqa: E402
import official_campaign_metadata as OFFICIAL  # noqa: E402
import port_wings as P  # noqa: E402
import port_lua_campaign_systems as LUA_PORT  # noqa: E402
import reforged_ability_slk as ABILITY_SLK  # noqa: E402
import wild_equipment_drops as WILD_DROPS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as OBJ  # noqa: E402
from doctor.data import w3i as W3I  # noqa: E402
from doctor.models import blpwrite  # noqa: E402
from doctor.script import lua_ast  # noqa: E402

MARKER = b"-- ALAS_FORSaken_301_ITEM_SKILL_V1\n"
YDWE_FORMULA_FULL_PICKUP_FIX = b"ALAS_YDWE_FORMULA_FULL_PICKUP_FIX"
LEGACY_QUEST_ICON_FIXES = (
    (
        b"ReplaceableTextures\\\\CommandButtons\\\\"
        b"BTNTichondrius.tga",
        b"ReplaceableTextures\\\\CommandButtons\\\\"
        b"BTNTichondrius.blp",
    ),
    (
        b"ReplaceableTextures\\\\CommandButtons\\\\"
        b"BTNgryphon.tga",
        b"ReplaceableTextures\\\\CommandButtons\\\\"
        b"BTNGryphonRider.blp",
    ),
)
YDWE_FORMULA_CRAFT_FUNCTION_RE = re.compile(
    rb"(?ms)^(?P<indent>[ \t]*)function[ \t]+"
    rb"YDWEStringFormula_+CraftItem[ \t]+takes nothing returns nothing"
    rb"(?P<eol>\r\n|\n|\r)"
    rb"(?P<body>.*?)"
    rb"^(?P=indent)endfunction[ \t]*(?P<end_eol>\r\n|\n|\r|$)"
)
YDWE_FORMULA_FULL_PICKUP_REMOVE_RE = re.compile(
    rb"(?m)^(?P<indent>[ \t]*)if[ \t]+b[ \t]*==[ \t]*false[ \t]+then"
    rb"[ \t]*(?P<eol>\r\n|\n|\r)"
    rb"(?P=indent)[ \t]+call[ \t]+RemoveItem[ \t]*\([ \t]*article[ \t]*\)"
    rb"[ \t]*(?://[^\r\n]*)?(?:\r\n|\n|\r)"
    rb"(?P=indent)endif[ \t]*(?:\r\n|\n|\r|$)"
)


def patch_legacy_quest_icons(
    script: bytes,
) -> tuple[bytes, dict[str, int]]:
    """Replace legacy quest icons missing from Reforged 3.0 data."""
    output = script
    records: dict[str, int] = {}
    for old, new in LEGACY_QUEST_ICON_FIXES:
        count = output.count(old)
        if not count:
            continue
        output = output.replace(old, new)
        records[new.decode("ascii")] = count
    return output, records
DEFAULT_SOURCE = Path(
    r"C:\Users\Administrator\Documents\Warcraft III\Campaigns"
    r"\被遗忘的王国-3.0.1.24371-缓存修复.w3n"
)
DEFAULT_WORK = ROOT / "maps" / "port" / "forsaken_undead_301"
DEFAULT_OUTPUT = Path(
    r"C:\Users\Administrator\Documents\Warcraft III\Campaigns"
    r"\alas被遗忘的王国-3.0.1-物品技能版.w3n"
)
DEFAULT_OBJECT_SOURCE = (
    ROOT / "maps" / "port" / "lost_temple_30"
    / "LostTempleLV_BladeMaster30.w3x"
)
# Legacy 1.27 MPQ dump. Reforged's CASC catalog is the primary source; this
# table remains as a compatibility fallback/union for old-only IDs.
STANDARD_ITEM_TABLE = ROOT / "maps" / "port" / "forsaken_undead" / "_itemids.txt"
STANDARD_SKILL_TABLE = ROOT / "maps" / "port" / "forsaken_undead" / "_skillids.txt"
OFFLINE_ITEM_CATALOG = (
    ROOT / "tools" / "alas-offline" / "assets" / "game_item_catalog.tsv"
)
OFFLINE_ICON_DIR = ROOT / "tools" / "alas-offline" / "assets" / "generated"
BROWSER_DIR = ROOT / "scripts" / "item-browser"
WING_DIR = ROOT / "scripts" / "wings"
FR_DIR = ROOT / "scripts" / "frostmourne"
WGL_DIR = ROOT / "scripts" / "warglaive"
WING_CONFIG = "wings_config_forsaken_301"


def patch_ydwe_formula_full_pickup(
    script: bytes,
) -> tuple[bytes, int]:
    """Keep a formula item on the ground when a full unit cannot acquire it.

    The YDWE StringFormula pickup action appends an off-inventory item to its
    temporary ingredient list, but then removes that item even when no recipe
    matched. Only patch a verified CraftItem function, leaving normal recipe
    cleanup and unrelated RemoveItem calls untouched.
    """
    if not script or YDWE_FORMULA_FULL_PICKUP_FIX in script:
        return script, 0

    pieces: list[bytes] = []
    position = 0
    patched = 0
    for match in YDWE_FORMULA_CRAFT_FUNCTION_RE.finditer(script):
        body = match.group("body")
        if YDWE_FORMULA_FULL_PICKUP_FIX in body:
            continue
        if not (
            re.search(rb"\bexitwhen[ \t]+i[ \t]*==[ \t]*6\b", body)
            and re.search(
                rb"\bif[ \t]+it[ \t]*==[ \t]*article[ \t]+then\b",
                body,
            )
            and re.search(
                rb"\bset[ \t]+items\[sum\][ \t]*=[ \t]*article\b",
                body,
            )
        ):
            continue

        def replace(match_remove: re.Match[bytes]) -> bytes:
            return (
                match_remove.group("indent")
                + b"// "
                + YDWE_FORMULA_FULL_PICKUP_FIX
                + b": preserve a formula item that never entered a full inventory"
                + match_remove.group("eol")
            )

        updated_body, count = YDWE_FORMULA_FULL_PICKUP_REMOVE_RE.subn(
            replace,
            body,
            count=1,
        )
        if not count:
            continue
        pieces.append(script[position:match.start("body")])
        pieces.append(updated_body)
        position = match.end("body")
        patched += count

    if not patched:
        return script, 0
    pieces.append(script[position:])
    return b"".join(pieces), patched

WEAPON_ITEM_IDS = {"I105", "I106"}
WARGLAIVE_ITEM_ABILITIES = "A110,A111,A112"
SOURCE_WEAPON_ABILITY_IDS = {
    "A105", "A107", "A108", "A109",
    "A110", "A111", "A113", "A116", "A170",
}
WEAPON_ABILITY_IDS = SOURCE_WEAPON_ABILITY_IDS | {
    "A112", "A114", "A117", "A118", "A171", "A193",
}
# These artifact actives are granted as visible command-card skills.  They
# must stay removable through addskill/removeskill, while item-carried copies
# are still rejected at runtime by the ability's ``aite`` field.
REMOVABLE_ARTIFACT_ACTIVE_IDS = frozenset(("A100", "A105", "A113"))
ITEM_NAMES = {
    "I103": "魔神之握",
    "I105": "霜之哀伤",
    "I106": "埃辛诺斯战刃",
}
FR_ASSETS = (
    ("Frostmourne.mdx", r"war3campImported\Frostmourne.mdx"),
    ("Frostmourne10.blp", "Frostmourne10.blp"),
    ("Frostmourne100.blp", "Frostmourne100.blp"),
    (
        "FrostmourneAuraBuiltInBlue.mdx",
        r"war3campImported\FrostmourneAuraBuiltInBlue.mdx",
    ),
    ("IceStompRaised.mdx", r"war3campImported\IceStompRaised.mdx"),
    (
        "DemonBoltImpactSilent.mdx",
        r"war3campImported\DemonBoltImpactSilent.mdx",
    ),
)
ICON_ASSETS = (
    (
        ROOT / "heroes" / "item_icons" / "BTNArchimondeHand_30HD.blp",
        r"ReplaceableTextures\CommandButtons\BTNArchimondeHand_30HD.blp",
    ),
    (
        ROOT / "heroes" / "item_icons" / "DISBTNArchimondeHand_30HD.blp",
        r"ReplaceableTextures\CommandButtonsDisabled\DISBTNArchimondeHand_30HD.blp",
    ),
    (
        ROOT / "heroes" / "item_icons" / "BTNFrostmourne_30HD.blp",
        r"ReplaceableTextures\CommandButtons\BTNFrostmourne_30HD.blp",
    ),
    (
        ROOT / "heroes" / "item_icons" / "DISBTNFrostmourne_30HD.blp",
        r"ReplaceableTextures\CommandButtonsDisabled\DISBTNFrostmourne_30HD.blp",
    ),
)
DEMON_WARGLAIVE_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNDemonicWarglaives.blp"
)
DEMON_WARGLAIVE_DISABLED = (
    r"ReplaceableTextures\CommandButtonsDisabled"
    r"\DISBTNDemonicWarglaives.blp"
)
GARREK_CHARGE_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNGarrekCharge.blp"
)
GARREK_CHARGE_DISABLED = (
    r"ReplaceableTextures\CommandButtonsDisabled"
    r"\DISBTNGarrekCharge.blp"
)
GARREK_CHARGE_SOURCE = (
    r"war3.w3mod:_de.w3mod:replaceabletextures\commandbuttons"
    r"\btnbatteringram.dds"
)
WARGLAIVE_ITEM_TOOLTIP = WGL.ITEM_TOOLTIP
WARGLAIVE_ITEM_DESCRIPTION = WGL.ITEM_DESCRIPTION
WARGLAIVE_CHARGE_DESCRIPTION = WGL.CHARGE_DESCRIPTION
LOST_TEMPLE_AGILITY_CHARGE_DESCRIPTION = (
    "向目标方向冲锋，对沿途命中的敌人造成伤害并眩晕。|n"
    "基础伤害为40+1.5×敏捷，距离为200+6×敏捷，"
    "最低450、最高1800，冷却20秒、眩晕1.5秒。"
)

FROSTMOURNE_ACTIVE_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNBreathOfFrost.blp"
)
FROSTMOURNE_GROUND_MODEL = (
    r"war3campImported\FrostmourneAuraBuiltInBlue.mdx"
)
FROSTMOURNE_SLOW_ABILITY = "A171"
FROSTMOURNE_NOVA_TRIGGER_ID = "A193"
FROSTMOURNE_ITEM_TOOLTIP = (
    "|cffff8c00神器|r|n|n"
    "攻击力+30，魔法恢复+100%。|n"
    "|cff5ddf26霜冻新星：普通攻击有30%概率触发，"
    "攻击英雄时为45%，暴击时为45%；"
    "对主目标造成150+力量×4点伤害，"
    "对250范围内其他敌人造成100+力量×4点伤害，并减速4秒。|r|n"
    "|cff5ddf26噬魂：击杀普通敌人有5%概率永久+1力量；"
    "击杀英雄时为50%。|r|n"
    "|n"
    "|cffffcc00巫妖王的低语凝成寒霜。"
    "凡被剑锋吞噬的灵魂，都将在永恒的冰狱中继续哀嚎。|r"
)
FROSTMOURNE_ITEM_DESCRIPTION = FROSTMOURNE_ITEM_TOOLTIP
FROSTMOURNE_NATIVE_ITEM_TOOLTIP = (
    "|cffff8c00神器|r|n|n"
    "攻击力+30，魔法恢复+100%。|n"
    "|cff5ddf26霜冻新星：普通攻击有30%概率触发，"
    "攻击英雄时为45%，暴击时为45%；"
    "对主目标造成150点伤害，"
    "对250范围内其他敌人造成100点伤害，并减速4秒。|r|n"
    "|cff5ddf26噬魂：击杀普通敌人有5%概率永久+1力量；"
    "击杀英雄时为50%。|r|n"
    "|n"
    "|cffffcc00巫妖王的低语凝成寒霜。"
    "凡被剑锋吞噬的灵魂，都将在永恒的冰狱中继续哀嚎。|r"
)
FROSTMOURNE_NATIVE_ITEM_DESCRIPTION = FROSTMOURNE_NATIVE_ITEM_TOOLTIP
FROSTMOURNE_ACTIVE_TOOLTIP = (
    "消耗当前生命20%（不会致死）。"
    "对750范围内敌人造成100+4×力量的伤害，越靠近中心效果越强。"
    "核心0～300：冰冻6秒，同时附加冰缓60%，共持续9秒，伤害100%。"
    "中环300～550：冰冻4秒，同时附加冰缓40%，共持续6秒，伤害70%。"
    "外环550～750：冰冻2秒，同时附加冰缓20%，共持续3秒，伤害40%。"
    "建筑只承受冰冻。空中单位不冰冻，但仍受伤害和减速。"
    "魔法免疫单位会被冻结，但不会受到伤害。"
)


def run(args: list[object], env: dict[str, str] | None = None) -> None:
    text = [str(x) for x in args]
    print(">>>", " ".join(text), flush=True)
    result = subprocess.run(text, env=env)
    if result.returncode:
        raise SystemExit("command failed (%d): %s" % (result.returncode, text))


def parse_wts(data: bytes | None) -> dict[str, str]:
    if not data:
        return {}
    text = data.decode("utf-8-sig", "replace")
    pattern = re.compile(
        r"STRING\s+(\d+)\s*\r?\n(?:[^\r\n{}]*\r?\n)*"
        r"\{(?:\r?\n)?(.*?)\r?\n\}",
        re.S,
    )
    return {"TRIGSTR_" + m.group(1): m.group(2).strip()
            for m in pattern.finditer(text)}


def decode_value(value: object) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace").replace("\0", "")
    return str(value).replace("\0", "")


def field_values(mods: list[tuple], field_id: str) -> list[str]:
    return [decode_value(m[4]) for m in mods if m[0] == field_id]


def resolve_string(value: str, strings: dict[str, str]) -> str:
    if not value.startswith("TRIGSTR_"):
        return value
    if value in strings:
        return strings[value]
    match = re.fullmatch(r"TRIGSTR_0*(\d+)", value)
    if match:
        return strings.get("TRIGSTR_" + match.group(1), value)
    return value


def read_objects(archive: W.MPQArchive, name: str, with_levels: bool):
    data = archive.read_file(name)
    if not data:
        return 3, []
    version, entries, consumed = OBJ.read_objects_bytes(
        data, with_levels, fname=name, with_end=True
    )
    trailing = data[consumed:]
    if trailing.strip(b"\0"):
        raise SystemExit(
            "%s: object parser found %d non-zero trailing bytes after "
            "consuming %d of %d bytes"
            % (name, len(trailing), consumed, len(data))
        )
    return version, entries


def target_custom_names(archive: W.MPQArchive, ext: str) -> dict[str, str]:
    with_levels = ext == "w3a"
    _version, normal = read_objects(archive, "war3map." + ext, with_levels)
    _version, skin = read_objects(archive, "war3mapSkin." + ext, with_levels)
    strings = parse_wts(
        archive.read_file(r"_Locales\zhCN.w3mod\war3map.wts")
        or archive.read_file("war3map.wts")
    )
    by_key = {}
    for _table, old, new, mods in normal + skin:
        name_field = "unam" if ext == "w3t" else "anam"
        values = field_values(mods, name_field)
        name = resolve_string(values[-1], strings) if values else ""
        if name:
            by_key[(old, new)] = name
    result = {}
    for _table, old, new, mods in normal + skin:
        # Reforged stores many campaign-specific renames as original-table
        # overrides (newId == 0). They still replace the displayed name of the
        # standard object and must be included in the browser.
        ident = (new or old).replace("\0", "")
        if len(ident) != 4:
            continue
        name_field = "unam" if ext == "w3t" else "anam"
        values = field_values(mods, name_field)
        name = by_key.get((old, new), "")
        if not name and values:
            name = resolve_string(values[-1], strings)
        result[ident] = name or ident
    return result


def clean_name(value: str) -> str:
    value = re.sub(r"\|c[0-9a-fA-F]{8}", "", value)
    value = (
        value.replace("|r", "")
        .replace("|n", " ")
        .replace("\r", " ")
        .replace("\n", " ")
    )
    return " ".join(value.split())


def read_table(path: Path) -> list[tuple[str, str, str]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and len(parts[1]) == 4:
            rows.append((parts[0].strip(), parts[1].strip(), clean_name(parts[2])))
        elif len(parts) >= 2 and len(parts[0]) == 4:
            rows.append(("S", parts[0].strip(), clean_name(parts[1])))
    return rows


def casc_item_rows() -> list[tuple[str, str, str]]:
    """Read every Reforged item, including localized campaign item names.

    The old classic MPQ table stopped at 273 entries and omitted most
    campaign-only equipment. The custom-balance item table is intentionally
    bypassed because it is another reduced subset.
    """
    try:
        game = OBJ.GameBase(locale="zhcn", balance=None)
        table = game.table("item")
        rows = []
        for ident, fields in table.items():
            name = fields.get("name") or fields.get("comment") or ident
            rows.append(("S", ident, clean_name(name)))
        return rows
    except Exception as exc:
        if not OFFLINE_ITEM_CATALOG.is_file():
            raise
        print(
            "CASC unavailable; using bundled item catalog:",
            exc,
            flush=True,
        )
        rows = []
        for line in OFFLINE_ITEM_CATALOG.read_text(
            encoding="utf-8"
        ).splitlines():
            parts = line.split("\t", 2)
            if len(parts) == 3:
                rows.append((parts[0], parts[1], parts[2]))
        return rows


def _decode_text_file(data: bytes) -> str:
    for encoding in ("utf-8-sig", "gbk"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def parse_item_name_file(data: bytes) -> dict[str, str]:
    """Read localized item names from itemstrings/itemfunc style text."""
    names: dict[str, str] = {}
    current: str | None = None
    for raw_line in _decode_text_file(data).splitlines():
        line = raw_line.strip()
        match = re.fullmatch(r"\[([0-9A-Za-z]{4})\]", line)
        if match:
            current = match.group(1)
            continue
        if current and line.casefold().startswith("name="):
            value = clean_name(line.split("=", 1)[1])
            if value:
                names[current] = value
            current = None
    return names


def _slk_cell_text(raw: str | None) -> str:
    if not raw:
        return ""
    value = raw
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        value = value[1:-1].replace('""', '"')
    return clean_name(value)


def embedded_item_rows(archive) -> list[tuple[str, str]] | None:
    """Return the authoritative item rows installed by a map, if present.

    A map-local ``units\\itemdata.slk`` replaces the base item table. Rows
    absent from it are not creatable in game, even when they still exist in
    the installed Reforged CASC catalog.
    """
    data = archive.read_file(r"units\itemdata.slk")
    if not data:
        return None
    table = ABILITY_SLK.parse_sylk(data)
    names: dict[str, str] = {}
    for internal in (
        r"_Locales\zhCN.w3mod\units\itemstrings.txt",
        r"units\itemstrings.txt",
        r"_Locales\zhCN.w3mod\units\itemfunc.txt",
        r"units\itemfunc.txt",
    ):
        payload = archive.read_file(internal)
        if payload:
            for ident, name in parse_item_name_file(payload).items():
                names.setdefault(ident, name)

    rows: list[tuple[str, str]] = []
    seen: set[str] = set()
    for row in table.rows:
        ident = (row.ident or "").strip()
        if not re.fullmatch(r"[0-9A-Za-z]{4}", ident) or ident in seen:
            continue
        seen.add(ident)
        name = (
            names.get(ident)
            or _slk_cell_text(row.cells.get("comment"))
            or ident
        )
        rows.append((ident, name))
    return rows


def select_base_item_rows(
    casc_rows: list[tuple[str, str, str]],
    legacy_rows: list[tuple[str, str, str]],
    source_tables: list[list[tuple[str, str]] | None],
    include_casc_for_embedded: bool = False,
) -> list[tuple[str, str, str]]:
    """Build the creatable base catalog from all selected source maps."""
    known_standard_ids = {
        ident
        for _flag, ident, _name in (*casc_rows, *legacy_rows)
    }
    rows_by_id: dict[str, tuple[str, str, str]] = {}
    if (
        not source_tables
        or include_casc_for_embedded
        or any(table is None for table in source_tables)
    ):
        for flag, ident, name in (*casc_rows, *legacy_rows):
            rows_by_id.setdefault(
                ident,
                (flag, ident, clean_name(name) or ident),
            )
    for table in source_tables:
        if table is None:
            continue
        for ident, name in table:
            flag = "S" if ident in known_standard_ids else "C"
            rows_by_id.setdefault(
                ident,
                (flag, ident, clean_name(name) or ident),
            )
    return list(rows_by_id.values())


def prepare_wings(work: Path, config: str = WING_CONFIG) -> dict[str, Path]:
    wing_dir = work / "wing"
    wing_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["WINGS_CONFIG"] = config
    run([sys.executable, HERE / "gen_jass_tables.py"], env=env)
    run(
        [sys.executable, HERE / "gen_wing.py", wing_dir / "wing.w3a"],
        env=env,
    )
    run(
        [sys.executable, HERE / "gen_wing_item.py", wing_dir / "wing.w3t"],
        env=env,
    )
    run(
        [sys.executable, HERE / "gen_w3u.py", wing_dir / "wing.w3u"],
        env=env,
    )
    run(
        [
            sys.executable,
            "-c",
            (
                "import sys;"
                "sys.path.insert(0, r'%s');"
                "import gen_w3h;"
                "gen_w3h.build_project_buffs(sys.argv[1])"
            ) % str(HERE),
            wing_dir / "wing.w3h",
        ],
        env=env,
    )
    run(
        [
            sys.executable,
            "-c",
            (
                "import sys;"
                "sys.path.insert(0, r'%s');"
                "import hand_data;"
                "hand_data.build(sys.argv[1], sys.argv[2])"
            ) % str(HERE),
            wing_dir / "hand.w3t",
            wing_dir / "hand.w3a",
        ],
        env=env,
    )
    result = {
        "w3a": wing_dir / "wing.w3a",
        "w3t": wing_dir / "wing.w3t",
        "w3u": wing_dir / "wing.w3u",
        "w3h": wing_dir / "wing.w3h",
        "hand_w3t": wing_dir / "hand.w3t",
        "hand_w3a": wing_dir / "hand.w3a",
    }
    for path in result.values():
        if not path.is_file() or path.stat().st_size < 12:
            raise SystemExit("wing object generation failed: " + str(path))
    return result


def object_names(path: Path, ext: str) -> dict[str, str]:
    version, entries = read_objects_from_path(path, ext)
    result = {}
    for _table, old, new, mods in entries:
        ident = new.replace("\0", "")
        if not ident:
            continue
        fields = ("unam",) if ext == "w3t" else ("anam", "unam")
        name = ""
        for field_id in fields:
            values = field_values(mods, field_id)
            if values and values[-1]:
                name = values[-1]
        result[ident] = clean_name(name or ident)
    return result


def read_objects_from_path(path: Path, ext: str):
    with path.open("rb") as stream:
        data = stream.read()
    version, entries, consumed = OBJ.read_objects_bytes(
        data, ext in ("w3a", "w3q"), fname=path.name, with_end=True
    )
    if data[consumed:].strip(b"\0"):
        raise SystemExit("%s: trailing object bytes" % path)
    return version, entries


def object_ids(path: Path, ext: str) -> set[str]:
    _version, entries = read_objects_from_path(path, ext)
    return {
        new.replace("\0", "")
        for _table, _old, new, _mods in entries
        if new.replace("\0", "")
    }


def selected_equipment_mode() -> str:
    mode = os.environ.get(
        "ALAS_EQUIPMENT_MODE", "command"
    ).strip().lower()
    if mode not in ("item", "command"):
        raise SystemExit(
            "ALAS_EQUIPMENT_MODE must be item or command"
        )
    return mode


def selected_new_backpack() -> bool:
    value = os.environ.get("ALAS_NEW_BACKPACK")
    if value is None:
        return True
    return value.strip().lower() not in ("", "0", "false", "off", "no")


def chapter_uses_item_actives(chapter: Path) -> bool:
    """Return the user-selected artifact skill ownership."""
    return selected_equipment_mode() == "item"


def configure_equipment_ownership(
    object_dir: Path,
    item_active: bool,
    hand_ids: Mapping[str, object] | None = None,
    ability_id_map: Mapping[str, str] | None = None,
) -> None:
    """Select one skill owner per item, never both."""
    item_path = object_dir / "merged.w3t"
    ability_path = object_dir / "merged.w3a"
    _item_version, item_entries = read_objects_from_path(
        item_path, "w3t"
    )
    existing_items = {
        entry[2].replace("\0", "")
        for entry in item_entries
    }
    hand = dict(hand_ids or {})
    finger_id = str(hand.get("finger", "A100"))
    aura_id = str(hand.get("aura", "A101"))
    speed_id = str(hand.get("speed", "A102"))
    id_map = dict(ability_id_map or {})

    def resolve_id(ident: str) -> str:
        return id_map.get(ident, ident)

    if item_active:
        item_fields = {
            "I103": (
                finger_id + "," + aura_id + "," + speed_id + ",W091",
                finger_id,
            ),
            "I105": ("A105,A193,A108,A109", "A105"),
            "I106": (
                "A113," + WARGLAIVE_ITEM_ABILITIES,
                "A113",
            ),
        }
        if "I107" in existing_items:
            item_fields.update({
                "I107": ("A18C,A180,A182,A18F", "A18C"),
                "I108": ("A190,A184,A185,A18F", "A190"),
                "I109": ("A191,A194,A188,A18F", "A191"),
            })
    else:
        item_fields = {
            "I103": (aura_id + "," + speed_id + ",W091", ""),
            "I105": ("A108,A109,A193", ""),
            "I106": (WARGLAIVE_ITEM_ABILITIES, ""),
        }
        if "I107" in existing_items:
            item_fields.update({
                "I107": ("A180,A182,A18F", ""),
                "I108": ("A183,A184,A185,A18F", ""),
                "I109": ("A194,A187,A188,A18F", ""),
            })
    for ident, (abilities, cooldown) in list(item_fields.items()):
        item_fields[ident] = (
            ",".join(
                resolve_id(value)
                for value in abilities.split(",")
                if value
            ),
            resolve_id(cooldown) if cooldown else "",
        )
    for ident, (abilities, cooldown) in item_fields.items():
        set_object_mod_value(
            item_path, "w3t", ident, "iabi", 0, 0, abilities
        )
        set_object_mod_value(
            item_path, "w3t", ident, "icid", 0, 0, cooldown
        )
        if item_active:
            set_object_mod_value(
                item_path, "w3t", ident, "icla", 0, 0, "Equipment"
            )
            set_object_mod_value(
                item_path, "w3t", ident, "iequ", 0, 0, "Trinket"
            )
        set_object_mod_value(
            item_path, "w3t", ident, "iusa", 0, 0, 0
        )
    _ability_version, ability_entries = read_objects_from_path(
        ability_path, "w3a"
    )
    existing_abilities = {
        entry[2].replace("\0", "")
        for entry in ability_entries
    }
    ability_mods = {
        entry[2].replace("\0", ""): entry[3]
        for entry in ability_entries
    }
    for ident in (
        finger_id, "A105", "A113", "A18C", "A190", "A191",
    ):
        ident = resolve_id(ident)
        if ident not in existing_abilities:
            continue
        set_object_mod_value(
            ability_path,
            "w3a",
            ident,
            "aite",
            0,
            0,
            1 if item_active else 0,
        )
        set_object_mod_value(
            ability_path, "w3a", ident, "abpx", 0, 0, 2
        )
        set_object_mod_value(
            ability_path, "w3a", ident, "abpy", 0, 0, 1
        )
    selected_hotkeys = ARTIFACT_HOTKEYS.configured_hotkeys()
    for ident, hotkey in selected_hotkeys.items():
        target_id = resolve_id(
            finger_id if ident == "A100" else ident
        )
        if target_id not in existing_abilities:
            continue
        set_object_mod_value(
            ability_path, "w3a", target_id, "ahky", 0, 0, hotkey
        )
        if ident == "A105" or any(
            mod[0] == "arhk"
            for mod in ability_mods.get(target_id, ())
        ):
            set_object_mod_value(
                ability_path, "w3a", target_id, "arhk", 0, 0, hotkey
            )
    for ident in (
        "A101", "A102", "W091",
        "A108", "A109",
        "A110", "A111", "A112",
        "A180", "A182", "A183", "A184", "A185",
        "A187", "A188", "A189",
        "A193", "A194",
    ):
        ident = resolve_id(ident)
        if ident not in existing_abilities:
            continue
        set_object_mod_value(
            ability_path, "w3a", ident, "aite", 0, 0, 1
        )


def selected_include_alas_guide() -> bool:
    return os.environ.get(
        "ALAS_INCLUDE_GUIDE",
        "",
    ).strip().lower() in ("1", "true", "yes", "on")


def strip_alas_guide_function(text: str) -> str:
    pattern = re.compile(
        r"(?ms)^function ALAS_InitGuide takes nothing returns nothing"
        r"\r?\n.*?^endfunction[ \t]*(?:\r?\n)?"
    )
    output, count = pattern.subn("", text, count=1)
    if count != 1:
        raise ValueError("ALAS guide function was not found")
    return output


def prepare_alas_startup(
    work: Path,
    *,
    losttemple_test_kit: bool = False,
    include_alas_guide: bool | None = None,
) -> Path:
    """Copy startup scripts and install the manual qt full-map command."""
    if include_alas_guide is None:
        include_alas_guide = selected_include_alas_guide()
    source = ROOT / "scripts" / "alas-startup"
    target = work / "_startup"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    globals_path = target / "g.j"
    globals_path.write_text(
        "boolean ALAS_QT_ACTIVE = false\n"
        "boolean ALAS_LOSTTEMPLE_TEST_KIT = %s\n"
        % ("true" if losttemple_test_kit else "false"),
        encoding="utf-8",
    )
    functions = target / "f.j"
    text = functions.read_text(encoding="utf-8")
    changed = False
    if not include_alas_guide:
        text = strip_alas_guide_function(text)
        changed = True
    if "function ALAS_InitQtCommand takes" not in text:
        text += (
            "\nfunction ALAS_KeepFullMap takes nothing returns nothing\n"
            "    call FogEnable(false)\n"
            "    call FogMaskEnable(false)\n"
            "endfunction\n"
            "\n"
            "\nfunction ALAS_EnableFullMap takes nothing returns nothing\n"
            "    if ALAS_QT_ACTIVE then\n"
            "        return\n"
            "    endif\n"
            "    set ALAS_QT_ACTIVE = true\n"
            "    call FogEnableOff()\n"
            "    call FogMaskEnableOff()\n"
            "    call TimerStart(CreateTimer(), 0.50, true, "
            "function ALAS_KeepFullMap)\n"
            "endfunction\n"
            "\n"
            "function ALAS_OnQtCommand takes nothing returns nothing\n"
            "    call ALAS_EnableFullMap()\n"
            "endfunction\n"
            "\n"
            "function ALAS_InitQtCommand takes nothing returns nothing\n"
            "    local trigger t = CreateTrigger()\n"
            "    local integer i = 0\n"
            "    loop\n"
            "        exitwhen i >= 12\n"
            "        call TriggerRegisterPlayerChatEvent(t, Player(i), "
            "\"qt\", true)\n"
            "        call TriggerRegisterPlayerChatEvent(t, Player(i), "
            "\"QT\", true)\n"
            "        set i = i + 1\n"
            "    endloop\n"
            "    call TriggerAddAction(t, function ALAS_OnQtCommand)\n"
            "    set t = null\n"
            "endfunction\n"
        )
        changed = True
    if changed:
        functions.write_text(text, encoding="utf-8")
    main = "call ALAS_StartupMessage()\n"
    if include_alas_guide:
        main += "call ALAS_InitGuide()\n"
    main += (
        "call ALAS_InitQtCommand()\n"
        "call ALAS_ScheduleLostTempleTestHero()\n"
    )
    (target / "m.j").write_text(main, encoding="utf-8")
    return target


def prepare_jass_command_scripts(
    work: Path,
    wing_dir: Path,
    frostmourne_dir: Path,
    warglaive_dir: Path,
) -> tuple[Path, Path, Path]:
    """Return JASS sources that contain no Reforged loadout natives.

    JASS resolves every called function even when it is behind a false boolean.
    Legacy maps therefore fail pjass on BlzUnitItemInEquipmentSlot and
    ConvertLoadoutSlot unless those branches are removed from their generated
    source copy.  The command-card fallback checks only the normal backpack.
    """
    target_root = work / "_jass_command_scripts"
    if target_root.exists():
        shutil.rmtree(target_root)
    wing_target = target_root / "wings"
    frost_target = target_root / "frostmourne"
    warglaive_target = target_root / "warglaive"
    shutil.copytree(wing_dir, wing_target)
    shutil.copytree(frostmourne_dir, frost_target)
    shutil.copytree(warglaive_dir, warglaive_target)

    def strip_equipment_loop(
        path: Path,
        counter: str,
        item_var: str,
    ) -> None:
        text = path.read_text(encoding="utf-8")
        pattern = re.compile(
            r"(?ms)^    set %s = 0\n"
            r"    loop\n"
            r"        exitwhen %s >= 9\n"
            r"        set %s = BlzUnitItemInEquipmentSlot"
            r"\(u, ConvertLoadoutSlot\(%s\)\)\n"
            r".*?^    endloop\n"
            % (counter, counter, item_var, counter)
        )
        total = 0
        while True:
            text, count = pattern.subn("", text)
            total += count
            if count == 0:
                break
        if total < 1:
            raise SystemExit(
                "%s: equipment-slot scan was not found" % path
            )
        path.write_text(text, encoding="utf-8")

    strip_equipment_loop(wing_target / "f.j", "slot", "it")
    strip_equipment_loop(wing_target / "f.j", "i", "current")
    strip_equipment_loop(frost_target / "f.j", "slot", "it")
    strip_equipment_loop(warglaive_target / "f.j", "slot", "it")
    wing_path = wing_target / "f.j"
    wing_script = wing_path.read_text(encoding="utf-8")
    direct_pattern = re.compile(
        r"(?ms)^    set i = 0\n"
        r"    loop\n"
        r"        exitwhen i >= 9\n"
        r"        if BlzUnitItemInEquipmentSlot"
        r"\(u, ConvertLoadoutSlot\(i\)\) == it then\n"
        r".*?^    endloop\n"
    )
    wing_script, count = direct_pattern.subn("", wing_script)
    if count != 1:
        raise SystemExit(
            "%s: direct equipment-slot scan was not found" % wing_path
        )
    wing_path.write_text(wing_script, encoding="utf-8")

    wing_script = (wing_target / "f.j").read_text(encoding="utf-8")
    if "BlzGetItemAbility" in wing_script:
        raise SystemExit(
            "wings/f.j: item ability API remains in command mode"
        )
    (wing_target / "f.j").write_text(wing_script, encoding="utf-8")

    warglaive_script = (warglaive_target / "f.j").read_text(
        encoding="utf-8"
    )
    if (
        "BlzUnitItemInEquipmentSlot" in warglaive_script
        or "ConvertLoadoutSlot" in warglaive_script
    ):
        raise SystemExit(
            "warglaive/f.j: loadout API remains in command mode"
        )
    (warglaive_target / "f.j").write_text(
        warglaive_script, encoding="utf-8"
    )
    return wing_target, frost_target, warglaive_target


def prepare_jass_item_scripts(
    work: Path,
    wing_dir: Path,
    frostmourne_dir: Path,
    warglaive_dir: Path,
) -> tuple[Path, Path, Path]:
    """Return JASS sources that use item/loadout skill ownership."""
    target_root = work / "_jass_item_scripts"
    if target_root.exists():
        shutil.rmtree(target_root)
    wing_target = target_root / "wings"
    frost_target = target_root / "frostmourne"
    warglaive_target = target_root / "warglaive"
    shutil.copytree(wing_dir, wing_target)
    shutil.copytree(frostmourne_dir, frost_target)
    shutil.copytree(warglaive_dir, warglaive_target)

    flags = (
        (wing_target / "g.j", "WG_ITEM_ACTIVE"),
        (frost_target / "g.j", "FR_ITEM_ACTIVE"),
        (warglaive_target / "g.j", "WGL_ITEM_ACTIVE"),
    )
    for path, flag in flags:
        text = path.read_text(encoding="utf-8")
        old = "boolean %s = false" % flag
        if text.count(old) != 1:
            raise SystemExit(
                "%s: %s flag is not unique" % (path, flag)
            )
        path.write_text(
            text.replace(
                old,
                "boolean %s = true" % flag,
                1,
            ),
            encoding="utf-8",
        )

    equipment_slot_value = (
        "true" if selected_new_backpack() else "false"
    )
    for path, flag in (
        (wing_target / "g.j", "WG_USE_EQUIPMENT_SLOTS"),
        (frost_target / "g.j", "FR_USE_EQUIPMENT_SLOTS"),
        (warglaive_target / "g.j", "WGL_USE_EQUIPMENT_SLOTS"),
    ):
        text = path.read_text(encoding="utf-8")
        old = "boolean %s = true" % flag
        if text.count(old) != 1:
            raise SystemExit(
                "%s: %s flag is not unique" % (path, flag)
            )
        path.write_text(
            text.replace(
                old,
                "boolean %s = %s" % (flag, equipment_slot_value),
                1,
            ),
            encoding="utf-8",
        )

    for path in (
        wing_target / "f.j",
        frost_target / "f.j",
        warglaive_target / "f.j",
    ):
        text = path.read_text(encoding="utf-8")
        if (
            "BlzUnitItemInEquipmentSlot" not in text
            or "ConvertLoadoutSlot" not in text
        ):
            raise SystemExit(
                "%s: loadout ownership branch is missing" % path
            )
    return wing_target, frost_target, warglaive_target


def build_tables(
    work: Path,
    campaign: Path,
    wing_sources: dict[str, Path],
    extra_object_sources: dict[str, list[Path]] | None = None,
    include_casc_for_embedded: bool = False,
) -> tuple[int, int]:
    legacy_item_rows = (
        read_table(STANDARD_ITEM_TABLE)
        if STANDARD_ITEM_TABLE.is_file()
        else []
    )
    try:
        casc_rows = casc_item_rows()
    except Exception as exc:
        print("CASC item catalog unavailable; using legacy table: %s" % exc,
              file=sys.stderr)
        casc_rows = []
    skills = [
        (ident, name)
        for _flag, ident, name in (
            read_table(STANDARD_SKILL_TABLE)
            if STANDARD_SKILL_TABLE.is_file()
            else []
        )
    ]
    standard_skills = {ident for ident, _name in skills}
    custom_items: dict[str, str] = {}
    custom_item_aliases: set[tuple[str, str]] = set()
    custom_skills: dict[str, str] = {}
    source_item_tables: list[list[tuple[str, str]] | None] = []

    archive = W.MPQArchive(str(campaign))
    try:
        if campaign.suffix.lower() in (".w3x", ".w3m"):
            source_item_tables.append(embedded_item_rows(archive))
            chapter_items = target_custom_names(archive, "w3t")
            custom_items.update(chapter_items)
            custom_item_aliases.update(
                (ident, clean_name(name))
                for ident, name in chapter_items.items()
                if name
            )
            custom_skills.update(target_custom_names(archive, "w3a"))
        else:
            chapter_names = sorted(
                name for name in archive.listfile
                if name.lower().endswith((".w3x", ".w3m"))
            )
            for chapter_name in chapter_names:
                data = archive.read_file(chapter_name)
                if not data:
                    raise SystemExit(
                        "cannot read campaign chapter " + chapter_name
                    )
                fd, temp_name = tempfile.mkstemp(
                    suffix=Path(chapter_name).suffix
                )
                os.close(fd)
                temp = Path(temp_name)
                try:
                    temp.write_bytes(data)
                    chapter = W.MPQArchive(str(temp))
                    try:
                        source_item_tables.append(
                            embedded_item_rows(chapter)
                        )
                        chapter_items = target_custom_names(chapter, "w3t")
                        custom_items.update(chapter_items)
                        custom_item_aliases.update(
                            (ident, clean_name(name))
                            for ident, name in chapter_items.items()
                            if name
                        )
                        custom_skills.update(
                            target_custom_names(chapter, "w3a")
                        )
                    finally:
                        chapter.close()
                finally:
                    temp.unlink(missing_ok=True)
    finally:
        archive.close()
    if source_item_tables:
        print(
            "source item tables: %d embedded, %d CASC-backed"
            % (
                sum(table is not None for table in source_item_tables),
                sum(table is None for table in source_item_tables),
            ),
            flush=True,
        )
    items = select_base_item_rows(
        casc_rows,
        legacy_item_rows,
        source_item_tables,
        include_casc_for_embedded=include_casc_for_embedded,
    )

    custom_items.update(ITEM_NAMES)
    custom_item_aliases.update(
        (ident, clean_name(name)) for ident, name in ITEM_NAMES.items()
    )

    # Extra single-map object files (talent/synthesis/workshop objects) are
    # merged after the browser table is normally built. Scan them here so
    # names such as "宝库部署核心" are addressable by the existing
    # additem command in the resulting map.
    for extension, paths in (extra_object_sources or {}).items():
        if extension not in ("w3a", "w3t"):
            continue
        for path in paths:
            for ident, name in object_names(path, extension).items():
                if not name:
                    continue
                cleaned = clean_name(name)
                if extension == "w3t":
                    custom_items[ident] = cleaned
                else:
                    custom_skills[ident] = cleaned

    item_by_id = {ident: (flag, ident, name) for flag, ident, name in items}
    for ident, name in sorted(custom_items.items()):
        if ident in item_by_id:
            flag, _, _ = item_by_id[ident]
            if name and name != ident:
                item_by_id[ident] = (flag, ident, clean_name(name))
        else:
            item_by_id[ident] = ("C", ident, clean_name(name or ident))
    items = list(item_by_id.values())
    existing_item_names = {(flag, ident, name) for flag, ident, name in items}
    for ident, name in sorted(custom_item_aliases):
        flag = item_by_id.get(ident, ("C", ident, ""))[0]
        alias = (flag, ident, name)
        if alias not in existing_item_names:
            items.append(alias)
            existing_item_names.add(alias)

    skill_by_id = {ident: (ident, name) for ident, name in skills}
    for ident, name in sorted(custom_skills.items()):
        if name:
            skill_by_id[ident] = (ident, clean_name(name))
    skills = list(skill_by_id.values())

    # Add generated wing items/abilities and the three weapon objects.
    src = W.MPQArchive(str(DEFAULT_OBJECT_SOURCE))
    try:
        _version, entries = read_objects(src, "war3map.w3a", True)
        for _table, _old, new, mods in entries:
            ident = new.replace("\0", "")
            if ident not in WEAPON_ABILITY_IDS:
                continue
            values = field_values(mods, "anam")
            if values and values[-1]:
                skills.append((ident, clean_name(values[-1])))
    finally:
        src.close()
    for ext, extra_key in (("w3t", None), ("w3a", "hand_w3a")):
        generated_sources = [wing_sources[ext]]
        if extra_key:
            generated_sources.append(wing_sources[extra_key])
        for source in generated_sources:
            for ident, name in object_names(source, ext).items():
                if ext == "w3t":
                    if ident not in item_by_id:
                        items.append(("C", ident, name))
                        item_by_id[ident] = ("C", ident, name)
                elif ident not in standard_skills:
                    skills.append((ident, name))

    item_dedup = {}
    for flag, ident, name in items:
        item_dedup.setdefault(
            (flag, ident, name or ident), (flag, ident, name or ident)
        )
    item_rows = list(item_dedup.values())
    skill_dedup = {}
    for ident, name in skills:
        skill_dedup.setdefault(ident, (ident, name or ident))
    skill_rows = list(skill_dedup.values())

    (work / "_itemids.txt").write_text(
        "".join("%s\t%s\t%s\n" % row for row in item_rows),
        encoding="utf-8",
    )
    (work / "_skillids.txt").write_text(
        "".join("%s\t%s\n" % row for row in skill_rows),
        encoding="utf-8",
    )
    (work / "_unitids.txt").write_text("", encoding="utf-8")
    return len(item_rows), len(skill_rows)


def prepare_browser(
    work: Path,
    protect_ids: set[str],
    hand_id: str = "I103",
    frostmourne_id: str = "I105",
    warglaive_id: str = "I106",
) -> Path:
    for ident in (hand_id, frostmourne_id, warglaive_id):
        if len(ident) != 4 or not ident.isascii():
            raise SystemExit("invalid ALAS equipment ID: %r" % ident)
    out_dir = work / "item-browser"
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BROWSER_DIR / "g.j", out_dir / "g.j")
    shutil.copy2(BROWSER_DIR / "f.j", out_dir / "f.j")
    shutil.copy2(BROWSER_DIR / "m.j", out_dir / "m.j")
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["IB_BASE_DIR"] = str(work.resolve())
    env["IB_OUT_DIR"] = str(out_dir.resolve())
    env["IB_EXTRA_DIR"] = str(work.resolve())
    env["IB_FINGER_ABILITY"] = "A100"
    run([sys.executable, HERE / "build_fj.py"], env=env)

    globals_path = out_dir / "g.j"
    globals_text = globals_path.read_text(
        encoding="utf-8",
        errors="surrogateescape",
    )
    static_global = "boolean ALAS_SHOW_STATIC_MESSAGES = false"
    if static_global not in globals_text:
        globals_text += "\n" + static_global + "\n"
        globals_path.write_text(
            globals_text,
            encoding="utf-8",
            errors="surrogateescape",
        )

    text = (out_dir / "f.j").read_text(encoding="utf-8", errors="surrogateescape")
    static_message = (
        "\nfunction ALAS_StaticMessage takes player p, string msg "
        "returns nothing\n"
        '    call Preload("[ALAS-STATIC] " + msg)\n'
        "    if ALAS_SHOW_STATIC_MESSAGES then\n"
        "        call DisplayTimedTextToPlayer(p, 0, 0, 15.0, msg)\n"
        "    endif\n"
        "endfunction\n"
    )
    if "function ALAS_StaticMessage takes" not in text:
        text += static_message
    alias_pattern = re.compile(
        r"(?m)^([ \t]*)if name == ib_addName or IB_StrEqCI\("
        r"IB_IdStr\(ib_itemList\[ib_addIdx\]\), ib_addName\) then$"
    )
    match = alias_pattern.search(text)
    if not match:
        raise SystemExit("item browser additem alias anchor not found")
    indent = match.group(1)
    alias = (
        indent + "if name == ib_addName or IB_StrEqCI("
        "IB_IdStr(ib_itemList[ib_addIdx]), ib_addName) "
        "or (ib_itemList[ib_addIdx] == '" + hand_id + "' and "
        "(IB_StrEqCI(ib_addName, \"hand\") or "
        "IB_StrEqCI(ib_addName, \"akhand\"))) "
        "or (ib_itemList[ib_addIdx] == '" + frostmourne_id + "' and "
        "(IB_StrEqCI(ib_addName, \"frost\") or "
        "IB_StrEqCI(ib_addName, \"frostmourne\"))) "
        "or (ib_itemList[ib_addIdx] == '" + warglaive_id + "' and "
        "(IB_StrEqCI(ib_addName, \"warglaive\") or "
        "IB_StrEqCI(ib_addName, \"glaive\") or "
        "IB_StrEqCI(ib_addName, \"eggblade\") or "
        "IB_StrEqCI(ib_addName, \"azzinoth\"))) then"
    )
    text = text[:match.start()] + alias + text[match.end():]

    protect_ids = set(protect_ids) - REMOVABLE_ARTIFACT_ACTIVE_IDS
    protect_marker = "function IB_IsItemAbility takes integer abilId returns boolean\n"
    if text.count(protect_marker) != 1:
        raise SystemExit("item ability protection anchor not found")
    protect_lines = [protect_marker]
    ordered = sorted(protect_ids)
    for offset in range(0, len(ordered), 8):
        chunk = ordered[offset:offset + 8]
        keyword = "if" if offset == 0 else "elseif"
        condition = " or ".join("abilId == '%s'" % ident for ident in chunk)
        protect_lines.append("    %s %s then\n" % (keyword, condition))
        protect_lines.append("        return true\n")
    if ordered:
        protect_lines.append("    endif\n")
    protect = "".join(protect_lines)
    text = text.replace(protect_marker, protect, 1)

    add_give_start = (
        "function IB_AddGive takes player p, integer itemId, integer count returns nothing\n"
        "    local unit u = IB_GetSelectedUnit(p)\n"
        "    local item it\n"
        "    local real x\n"
        "    local real y\n"
        "    local integer added = 0\n"
    )
    if "function IB_IsExclusiveArtifact takes integer itemId returns boolean" in text:
        current_add_give = re.search(
            r"function IB_AddGive takes player p, integer itemId, integer count returns nothing"
            r"\n(?:    local [^\n]+\n)+",
            text,
        )
        if current_add_give:
            add_give_start = current_add_give.group(0)
    if text.count(add_give_start) != 1:
        raise SystemExit("item browser add-give message anchor not found")
    add_give_new = add_give_start
    missing_locals = ""
    if "local integer inBag = 0" not in text:
        missing_locals += "    local integer inBag = 0\n"
    if "local integer onGround = 0" not in text:
        missing_locals += "    local integer onGround = 0\n"
    if 'local string itemName = ""' not in text:
        missing_locals += '    local string itemName = ""\n'
    if missing_locals:
        local_anchor = "    local integer added = 0\n"
        add_give_new = add_give_new.replace(
            local_anchor,
            local_anchor + missing_locals,
            1,
        )
    text = text.replace(add_give_start, add_give_new, 1)

    add_body_anchor = (
        "        set it = CreateItem(itemId, x, y)\n"
        "        if it != null then\n"
        "            if not UnitAddItem(u, it) then\n"
        "                call SetItemPosition(it, x, y)\n"
        "            endif\n"
        "            set added = added + 1\n"
        "        endif\n"
        "        set it = null\n"
        "    endloop\n"
        '    call IB_Message(p, "已添加 " + I2S(added) + " 个 \\"" + IB_ItemName(ib_addFoundIdx) + "\\"")\n'
    )
    if "function IB_IsExclusiveArtifact takes integer itemId returns boolean" in text:
        add_body_anchor = (
            "        if IB_IsExclusiveArtifact(itemId) and IB_HasExclusiveArtifact(u) then\n"
        )
    if text.count(add_body_anchor) != 1:
        raise SystemExit("item browser add-give body anchor not found")
    add_body = (
        "        set it = CreateItem(itemId, x, y)\n"
        "        if it != null then\n"
        '            if itemName == "" then\n'
        "                set itemName = GetItemName(it)\n"
        "            endif\n"
        "            if UnitAddItem(u, it) then\n"
        "                set inBag = inBag + 1\n"
        "            else\n"
        "                call SetItemPosition(it, x, y)\n"
        "                set onGround = onGround + 1\n"
        "            endif\n"
        "            if inBag > 0 and (GetItemTypeId(it) == 'I103' or GetItemTypeId(it) == 'I105' or GetItemTypeId(it) == 'I106') then\n"
        "                call ALAS_GrantArtifact(u, GetItemTypeId(it))\n"
        "            endif\n"
        "            set added = added + 1\n"
        "        endif\n"
        "        set it = null\n"
        "    endloop\n"
        "    if added == 0 then\n"
        '        call IB_Message(p, "物品创建失败：" + itemName)\n'
        "    elseif onGround > 0 and inBag == 0 then\n"
        '        call IB_Message(p, "背包已满：" + itemName + " ×" + I2S(onGround) + " 掉在脚下")\n'
        "    elseif onGround > 0 then\n"
        '        call IB_Message(p, "放入背包：" + itemName + " ×" + I2S(inBag) + "；掉在脚下 ×" + I2S(onGround))\n'
        "    else\n"
        '        call IB_Message(p, "已添加：" + itemName + " ×" + I2S(inBag))\n'
        "    endif\n"
    )
    if "function IB_IsExclusiveArtifact takes integer itemId returns boolean" in text:
        add_body = add_body_anchor
    text = text.replace(add_body_anchor, add_body, 1)
    bag_sync_anchor = (
        "            elseif UnitAddItem(u, it) then\n"
        "                set added = added + 1\n"
    )
    if text.count(bag_sync_anchor) == 1:
        text = text.replace(
            bag_sync_anchor,
            bag_sync_anchor
            + "                if GetItemTypeId(it) == 'I103' or GetItemTypeId(it) == 'I105' or GetItemTypeId(it) == 'I106' then\n"
            + "                    call ALAS_GrantArtifact(u, GetItemTypeId(it))\n"
            + "                endif\n",
            1,
        )
    elif "ALAS_GrantArtifact(u, GetItemTypeId(it))" not in text:
        raise SystemExit("item browser artifact grant anchor not found")
    item_match_anchor = (
        "            if ib_itemCustom[ib_searchIdx] == 1 then\n"
        "                set ib_searchCusN = ib_searchCusN + 1\n"
        "                if ib_searchCusN <= 15 then\n"
        '                    set ib_searchCus = ib_searchCus + name + "  "\n'
        "                endif\n"
        "            else\n"
        "                set ib_searchStdN = ib_searchStdN + 1\n"
        "                if ib_searchStdN <= 15 then\n"
        '                    set ib_searchStd = ib_searchStd + name + "  "\n'
        "                endif\n"
        "            endif\n"
    )
    item_match = (
        "            if ib_itemCustom[ib_searchIdx] == 1 then\n"
        "                set ib_searchCusN = ib_searchCusN + 1\n"
        "                if ib_searchCusN <= 30 then\n"
        '                    call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cff00ff00自定义|r " + name)\n'
        "                endif\n"
        "            else\n"
        "                set ib_searchStdN = ib_searchStdN + 1\n"
        "                if ib_searchStdN <= 30 then\n"
        '                    call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cffaaaaaa原版|r " + name)\n'
        "                endif\n"
        "            endif\n"
    )
    paged_result_marker = (
        'call DisplayTextToPlayer(ib_searchPlayer, 0, 0, '
        '"|cff00ff00自定义|r " + name)'
    )
    if text.count(item_match_anchor) == 1:
        text = text.replace(item_match_anchor, item_match, 1)
    elif paged_result_marker not in text:
        raise SystemExit("item browser search-result anchor not found")

    search_found_anchor = (
        '        if ib_searchFound == 0 then\n'
        '            call IB_Message(ib_searchPlayer, "未找到包含 \\"" + ib_searchKey + "\\" 的装备")\n'
        "        else\n"
        '            call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cff00ff00[装备]|r 共找到 " + I2S(ib_searchFound) + " 件")\n'
        "            if ib_searchStdN > 0 then\n"
        '                call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cffaaaaaa原版(" + I2S(ib_searchStdN) + "):|r " + ib_searchStd)\n'
        "            endif\n"
        "            if ib_searchCusN > 0 then\n"
        '                call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cff00ff00自定义(" + I2S(ib_searchCusN) + "):|r " + ib_searchCus)\n'
        "            endif\n"
        "        endif\n"
    )
    search_found = (
        '        if ib_searchFound == 0 then\n'
        '            call IB_Message(ib_searchPlayer, "未找到：" + ib_searchKey)\n'
        "        else\n"
        '            call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cff00ff00[装备]|r 找到 " + I2S(ib_searchFound) + " 件（原版" + I2S(ib_searchStdN) + " / 自定义" + I2S(ib_searchCusN) + "）")\n'
        "        endif\n"
    )
    if text.count(search_found_anchor) == 1:
        text = text.replace(search_found_anchor, search_found, 1)
    elif "set stdPages = (ib_searchStdN + ib_searchPageSize - 1) / ib_searchPageSize" not in text:
        raise SystemExit("item browser search-summary anchor not found")

    search_start_anchor = (
        '    call IB_Message(p, "搜索 \\"" + keyword + "\\" ...")\n'
    )
    if text.count(search_start_anchor) != 1 and "set stdPages = (ib_searchStdN + ib_searchPageSize - 1) / ib_searchPageSize" in text:
        search_start_anchor = (
            '    call IB_Message(p, "\u641c\u7d22 \\"" + keyword + "\\" '
            '\u7b2c " + I2S(page) + " \u9875...")\n'
        )
    if text.count(search_start_anchor) != 1:
        raise SystemExit("item browser search-start anchor not found")
    text = text.replace(
        search_start_anchor,
        '    call IB_Message(p, "搜索：" + keyword)\n',
        1,
    )
    add_not_found_anchor = (
        '            call IB_Message(ib_addPlayer, "未找到装备 \\"" + ib_addName + "\\"")\n'
    )
    if text.count(add_not_found_anchor) != 1:
        raise SystemExit("item browser add-not-found anchor not found")
    text = text.replace(
        add_not_found_anchor,
        '            call IB_Message(ib_addPlayer, "未找到：" + ib_addName)\n',
        1,
    )

    (out_dir / "f.j").write_text(
        text,
        encoding="utf-8",
        errors="surrogateescape",
    )
    return out_dir


def prepare_jass_load_sync(work: Path) -> Path:
    """Expose browser-triggered equipment sync to one-pass JASS maps."""
    target = work / "_jass_load_sync"
    target.mkdir(parents=True, exist_ok=True)
    (target / "g.j").write_text(
        "// ALAS item-browser grant hooks\n",
        encoding="utf-8",
        newline="\n",
    )
    (target / "f.j").write_text(
        ALAS_LOAD_SYNC,
        encoding="utf-8",
        newline="\n",
    )
    (target / "m.j").write_text(
        "call ALAS_InitLoadSync()\n",
        encoding="utf-8",
        newline="\n",
    )
    return target


def extract_object_sources(work: Path) -> dict[str, Path]:
    selected = {
        "w3t": WEAPON_ITEM_IDS,
        "w3a": SOURCE_WEAPON_ABILITY_IDS,
    }
    source = W.MPQArchive(str(DEFAULT_OBJECT_SOURCE))
    result = {}
    try:
        for ext, wanted in selected.items():
            with_levels = ext in ("w3a", "w3q")
            _version, entries = read_objects(
                source, "war3map." + ext, with_levels
            )
            chosen = []
            for entry in entries:
                ident = entry[2].replace("\0", "")
                if ident in wanted:
                    chosen.append(entry)
            missing = wanted - {entry[2].replace("\0", "") for entry in chosen}
            if missing:
                raise SystemExit("%s source objects missing: %s" %
                                 (ext, ", ".join(sorted(missing))))
            path = work / ("objects." + ext)
            path.write_bytes(OBJ.write_objects_bytes(2, chosen, with_levels))
            result[ext] = path
    finally:
        source.close()
    return result


def replace_string_mods(
    path: Path, ext: str, ident: str, updates: dict[str, str]
) -> None:
    with_levels = ext == "w3a"
    version, entries = read_objects_from_path(path, ext)
    output = []
    found = False
    for table, old, new, mods in entries:
        if new.replace("\0", "") != ident:
            output.append((table, old, new, mods))
            continue
        found = True
        mods = list(mods)
        for field_id, value in updates.items():
            replacement = (
                field_id, 3, 0, 0, value.encode("utf-8"), b"\0\0\0\0"
            )
            for index, mod in enumerate(mods):
                if mod[0] == field_id and mod[2] == 0:
                    mods[index] = replacement
                    break
            else:
                mods.append(replacement)
        output.append((table, old, new, tuple(mods)))
    if not found:
        raise SystemExit("%s object not found: %s" % (ext, ident))
    path.write_bytes(OBJ.write_objects_bytes(version, output, with_levels))


def replace_object_mod_values(
    path: Path,
    ext: str,
    ident: str,
    replacements: list[tuple[str, int, int, str | int | float]],
) -> None:
    with_levels = ext == "w3a"
    version, entries = read_objects_from_path(path, ext)
    output = []
    found = False
    for table, old, new, mods in entries:
        if new.replace("\0", "") != ident:
            output.append((table, old, new, mods))
            continue
        found = True
        mods = list(mods)
        for field_id, level, column, value in replacements:
            for index, mod in enumerate(mods):
                if (mod[0], mod[2], mod[3]) != (field_id, level, column):
                    continue
                encoded = value.encode("utf-8") if isinstance(value, str) else value
                mods[index] = (
                    mod[0], mod[1], mod[2], mod[3], encoded, mod[5]
                )
                break
            else:
                raise SystemExit(
                    "%s.%s level %d column %d not found" %
                    (ident, field_id, level, column)
                )
        output.append((table, old, new, tuple(mods)))
    if not found:
        raise SystemExit("%s object not found: %s" % (ext, ident))
    path.write_bytes(OBJ.write_objects_bytes(version, output, with_levels))


def set_object_mod_value(
    path: Path,
    ext: str,
    ident: str,
    field_id: str,
    level: int,
    column: int,
    value: str | int | float,
    replace_levels: bool = False,
) -> None:
    with_levels = ext in ("w3a", "w3q")
    version, entries = read_objects_from_path(path, ext)
    output = []
    found = False
    for table, old, new, mods in entries:
        if new.replace("\0", "") != ident:
            output.append((table, old, new, mods))
            continue
        found = True
        updated = [
            mod for mod in mods
            if not (replace_levels and mod[0] == field_id)
        ]
        value_type = 3 if isinstance(value, str) else (
            2 if isinstance(value, float) else 0
        )
        encoded = value.encode("utf-8") if isinstance(value, str) else value
        replacement = (
            field_id, value_type, level, column, encoded, b"\0\0\0\0"
        )
        for index, mod in enumerate(updated):
            if (mod[0], mod[2], mod[3]) == (field_id, level, column):
                updated[index] = replacement
                break
        else:
            updated.append(replacement)
        output.append((table, old, new, tuple(updated)))
    if not found:
        raise SystemExit("%s object not found: %s" % (ext, ident))
    path.write_bytes(OBJ.write_objects_bytes(version, output, with_levels))


def patch_losttemple_lich_attack_range(object_dir: Path) -> None:
    """Set the standard LostTemple Lich attack range in the merged unit data."""
    path = object_dir / "merged.w3u"
    version, entries = read_objects_from_path(path, "w3u")
    replacement = ability_mod("ua1r", 0, 1200, 0, 0)
    output = []
    patched = False
    for table, old, new, mods in entries:
        custom_id = new.replace("\0", "")
        targets_ulic = (
            (table == 0 and old == "Ulic" and not custom_id)
            or (table == 1 and custom_id == "Ulic")
        )
        if not targets_ulic:
            output.append((table, old, new, mods))
            continue
        updated = [mod for mod in mods if mod[0] != "ua1r"]
        updated.append(replacement)
        output.append((table, old, new, tuple(updated)))
        patched = True
    if not patched:
        output.append((0, "Ulic", "\0\0\0\0", (replacement,)))
    path.write_bytes(OBJ.write_objects_bytes(version, output, False))


def patch_losttemple_agility_charge_description(object_dir: Path) -> None:
    """Use the talent-aware shared charge description on Lost Temple."""
    set_object_mod_value(
        object_dir / "merged.w3a",
        "w3a",
        "A113",
        "aub1",
        1,
        0,
        LOST_TEMPLE_AGILITY_CHARGE_DESCRIPTION,
    )
    set_object_mod_value(
        object_dir / "merged.w3a",
        "w3a",
        "A113",
        "atp1",
        1,
        0,
        "冲锋",
    )


def ability_mod(
    field_id: str,
    value_type: int,
    value: str | int | float,
    level: int = 0,
    column: int = 0,
) -> tuple:
    encoded = value.encode("utf-8") if isinstance(value, str) else value
    return (field_id, value_type, level, column, encoded, b"\0\0\0\0")


def add_custom_ability(
    path: Path,
    ident: str,
    base_id: str,
    mods: list[tuple],
) -> None:
    version, entries = read_objects_from_path(path, "w3a")
    output = [
        entry for entry in entries
        if entry[2].replace("\0", "") != ident
    ]
    output.append((1, base_id, ident, tuple(mods)))
    path.write_bytes(OBJ.write_objects_bytes(version, output, True))


def replace_original_ability(
    path: Path,
    ident: str,
    mods: list[tuple],
) -> None:
    version, entries = read_objects_from_path(path, "w3a")
    output = [
        entry for entry in entries
        if entry[2].replace("\0", "") != ident
    ]
    output.insert(0, (0, ident, ident, tuple(mods)))
    path.write_bytes(OBJ.write_objects_bytes(version, output, True))


def remove_custom_ability(path: Path, ident: str) -> None:
    version, entries = read_objects_from_path(path, "w3a")
    output = [
        entry for entry in entries
        if entry[2].replace("\0", "") != ident
    ]
    path.write_bytes(OBJ.write_objects_bytes(version, output, True))


def patch_warglaive_sources(sources: dict[str, Path]) -> None:
    replace_string_mods(
        sources["w3t"],
        "w3t",
        "I106",
        {
            "unam": "|cffff8c00埃辛诺斯战刃|r",
            "utip": "埃辛诺斯战刃",
            "utub": WARGLAIVE_ITEM_TOOLTIP,
            "ides": WARGLAIVE_ITEM_DESCRIPTION,
            "iabi": WARGLAIVE_ITEM_ABILITIES,
            "icid": "",
            "iico": DEMON_WARGLAIVE_ICON,
            "ifil": "Chest_Legendary.mdx",
        },
    )
    for base_id, ident, raw_mods in WGL.warglaive_ability_specs():
        converted = []
        for field, value_type, level, column, value in raw_mods:
            if (
                field in ("aart", "arar")
                and value == WGL.ICON_PATH
            ):
                value = DEMON_WARGLAIVE_ICON
            converted.append(
                ability_mod(field, value_type, value, level, column)
            )
        if base_id == ident:
            continue
        else:
            add_custom_ability(
                sources["w3a"], ident, base_id, converted
            )
    replace_object_mod_values(
        sources["w3a"],
        "w3a",
        "A110",
        [
            ("aub1", 0, 0, "永久提高 15 点敏捷。"),
            ("Iagi", 1, 1, 15),
        ],
    )
    add_custom_ability(
        sources["w3a"],
        "A111",
        "AIsx",
        [
            ability_mod(field, value_type, value, level, column)
            for field, value_type, level, column, value
            in WGL.warglaive_attack_speed_mods()
        ],
    )
    replace_object_mod_values(
        sources["w3a"],
        "w3a",
        "A113",
        [
            ("aart", 0, 0, GARREK_CHARGE_ICON),
            ("arar", 0, 0, GARREK_CHARGE_ICON),
            ("atp1", 1, 0, "冲锋"),
            ("aub1", 1, 0, WARGLAIVE_CHARGE_DESCRIPTION),
        ],
    )
    for ident in ("A110", "A111", "A112", "A114", "A116"):
        for field_id in ("aart", "arar"):
            set_object_mod_value(
                sources["w3a"],
                "w3a",
                ident,
                field_id,
                0,
                0,
                DEMON_WARGLAIVE_ICON,
            )
    _version, item_entries = read_objects_from_path(sources["w3t"], "w3t")
    item = next(
        entry for entry in item_entries
        if entry[2].replace("\0", "") == "I106"
    )
    item_fields = {mod[0]: mod[4] for mod in item[3]}
    expected_item = {
        "iabi": WARGLAIVE_ITEM_ABILITIES,
        "icid": "",
        "iico": DEMON_WARGLAIVE_ICON,
        "ifil": "Chest_Legendary.mdx",
        "ides": WARGLAIVE_ITEM_DESCRIPTION,
    }
    for field_id, expected in expected_item.items():
        actual = decode_value(item_fields.get(field_id, b""))
        if actual != expected:
            raise SystemExit(
                "I106.%s mismatch: %r" %
                (field_id, actual)
            )
    for forbidden in ("顺劈", "圣光", "圣殿", "神圣", "高阶圣殿"):
        for field_id, value in (
            ("utub", WARGLAIVE_ITEM_TOOLTIP),
            ("ides", WARGLAIVE_ITEM_DESCRIPTION),
        ):
            if forbidden in value:
                raise SystemExit(
                    "I106.%s still contains %s" % (field_id, forbidden)
                )
    _version, ability_entries = read_objects_from_path(sources["w3a"], "w3a")
    judgment = next(
        (
            entry for entry in ability_entries
            if entry[2].replace("\0", "") == "A112"
        ),
        None,
    )
    if judgment is None or judgment[1].replace("\0", "") != "AHTj":
        raise SystemExit("A112 must use the native Aoas trigger as its base")
    judgment_fields = {mod[0]: mod[4] for mod in judgment[3]}
    for field_id, expected in {
        "opp1": b"A114",
        "oap1": WGL.JUDGMENT_NORMAL_CHANCE,
        "oap2": WGL.JUDGMENT_HERO_CHANCE,
        "oap3": WGL.JUDGMENT_BACKUP_CHANCE,
        "oap4": WGL.JUDGMENT_CRITICAL_CHANCE,
        "aite": 1,
    }.items():
        if judgment_fields.get(field_id) != expected:
            raise SystemExit(
                "A112.%s is %r, expected %r"
                % (field_id, judgment_fields.get(field_id), expected)
            )
    judgment_wave = next(
        (
            entry for entry in ability_entries
            if entry[2].replace("\0", "") == "A114"
        ),
        None,
    )
    if judgment_wave is None or judgment_wave[1].replace("\0", "") != "AHTs":
        raise SystemExit("A114 must be an exact AHTs clone")
    judgment_wave_fields = {
        mod[0]: mod[4] for mod in judgment_wave[3]
    }
    if (
        abs(
            float(judgment_wave_fields.get("Osh1", -1.0))
            - WGL.JUDGMENT_WAVE_DAMAGE
        )
        > 0.0001
    ):
        raise SystemExit(
            "A114.Osh1 is %r, expected %r"
            % (
                judgment_wave_fields.get("Osh1"),
                WGL.JUDGMENT_WAVE_DAMAGE,
            )
        )
    forbidden_wave_fields = set(judgment_wave_fields) & {
        "Osh2", "Osh3", "Osh4", "aare", "aran",
        "acdn", "amcs", "aani", "atar", "aite", "aher",
    }
    if forbidden_wave_fields:
        raise SystemExit(
            "A114 overrides gameplay fields: "
            + ", ".join(sorted(forbidden_wave_fields))
        )
    charge = next(
        entry for entry in ability_entries
        if entry[2].replace("\0", "") == "A113"
    )
    charge_fields = {mod[0]: mod[4] for mod in charge[3]}
    for field_id in ("aart", "arar"):
        actual = decode_value(charge_fields.get(field_id, b""))
        if actual != GARREK_CHARGE_ICON:
            raise SystemExit(
                "A113.%s mismatch: %r" %
                (field_id, actual)
            )
    if charge[1] != "ANcl":
        raise SystemExit("A113 base must be ANcl, got %r" % charge[1])
    if decode_value(charge_fields.get("aord", b"")) != "wglcharge":
        raise SystemExit("A113 must use the wglcharge order")
    if decode_value(charge_fields.get("abuf", b"")) != "":
        raise SystemExit("A113 must not reference native charge buffs")
    for ident in ("A110", "A111", "A112", "A114", "A116"):
        entry = next(
            ability
            for ability in ability_entries
            if ability[2].replace("\0", "") == ident
        )
        fields = {
            mod[0]: decode_value(mod[4])
            for mod in entry[3]
        }
        for field_id in ("aart", "arar"):
            actual = fields.get(field_id, "")
            if actual != DEMON_WARGLAIVE_ICON:
                raise SystemExit(
                    "%s.%s mismatch: %r" %
                    (ident, field_id, actual)
                )
            if actual == WGL.ICON_PATH:
                raise SystemExit(
                    "%s.%s still uses the missing client icon" %
                    (ident, field_id)
                )


def patch_frostmourne_source(
    sources: dict[str, Path],
    *,
    strength_nova: bool = True,
) -> None:
    item_tooltip = (
        FROSTMOURNE_ITEM_TOOLTIP
        if strength_nova
        else FROSTMOURNE_NATIVE_ITEM_TOOLTIP
    )
    item_description = (
        FROSTMOURNE_ITEM_DESCRIPTION
        if strength_nova
        else FROSTMOURNE_NATIVE_ITEM_DESCRIPTION
    )
    replace_string_mods(
        sources["w3t"],
        "w3t",
        "I105",
        {
            "unam": "|cffff8c00霜之哀伤|r",
            "utip": "霜之哀伤",
            "utub": item_tooltip,
            "ides": item_description,
        },
    )
    set_object_mod_value(
        sources["w3t"], "w3t", "I105", "iabi",
        level=0, column=0, value="A108,A109," + FROSTMOURNE_NOVA_TRIGGER_ID,
    )
    set_object_mod_value(
        sources["w3t"], "w3t", "I105", "iusa",
        level=0, column=0, value=0,
    )
    set_object_mod_value(
        sources["w3t"], "w3t", "I105", "icid",
        level=0, column=0, value="",
    )
    set_object_mod_value(
        sources["w3t"], "w3t", "I105", "ihot",
        level=0, column=0, value="",
    )
    set_object_mod_value(
        sources["w3t"], "w3t", "I105", "ifil",
        level=0, column=0, value=FROSTMOURNE_GROUND_MODEL,
    )
    add_custom_ability(
        sources["w3a"],
        "A105",
        "AOws",
        [
            ability_mod("anam", 3, "冰封践踏"),
            ability_mod("aart", 3, FROSTMOURNE_ACTIVE_ICON),
            ability_mod("arar", 3, FROSTMOURNE_ACTIVE_ICON),
            ability_mod("aret", 3, "冰封践踏"),
            ability_mod("arhk", 3, "D"),
            ability_mod("ahky", 3, "D"),
            ability_mod("aani", 3, "stand"),
            ability_mod("aord", 3, "froststomp"),
            ability_mod("atp1", 3, "冰封践踏", level=1),
            ability_mod("aub1", 3, FROSTMOURNE_ACTIVE_TOOLTIP, level=1),
            ability_mod("alev", 0, 1),
            ability_mod("aite", 0, 0),
            ability_mod("aher", 0, 0),
            ability_mod("atar", 3, "air,ground,enemy,neutral,vulnerable", level=1),
            ability_mod("aare", 2, 250.0, level=1),
            ability_mod("Wrs1", 2, 0.0, level=1, column=1),
            ability_mod("adur", 2, 0.0, level=1),
            ability_mod("ahdu", 2, 0.0, level=1),
            ability_mod("abuf", 3, "", level=1),
            ability_mod("acdn", 2, 10.0, level=1),
            ability_mod("amcs", 0, 100, level=1),
            ability_mod("acat", 3, ""),
            ability_mod("arpx", 0, 2),
            ability_mod("aubx", 0, 1),
            ability_mod("abpx", 0, 2),
            ability_mod("abpy", 0, 1),
        ],
    )
    add_custom_ability(
        sources["w3a"],
        FROSTMOURNE_NOVA_TRIGGER_ID,
        "AHTj",
        [
            ability_mod("anam", 3, "霜之哀伤·霜冻新星触发"),
            ability_mod("aart", 3, ""),
            ability_mod("arar", 3, ""),
            ability_mod("atp1", 3, "霜冻新星", level=1),
            ability_mod("aub1", 3, "普通攻击有30%概率触发，攻击英雄时为45%，暴击时为45%。", level=1),
            ability_mod("alev", 0, 1),
            ability_mod("aite", 0, 1),
            ability_mod("aher", 0, 0),
            ability_mod("ahky", 3, ""),
            ability_mod("arhk", 3, ""),
            ability_mod("opp1", 3, "A170", level=1, column=1),
            ability_mod("opp2", 0, 100, level=1, column=2),
            ability_mod("opp3", 0, 1, level=1, column=3),
            ability_mod("oap1", 0, 30, level=1, column=4),
            ability_mod("oap2", 0, 45, level=1, column=5),
            ability_mod("oap3", 0, 30, level=1, column=6),
            ability_mod("oap4", 0, 45, level=1, column=7),
        ],
    )
    add_custom_ability(
        sources["w3a"],
        FROSTMOURNE_SLOW_ABILITY,
        "Aslo",
        [
            ability_mod("anam", 3, "霜之哀伤·冰缓"),
            ability_mod("aart", 3, ""),
            ability_mod("arar", 3, ""),
            ability_mod("atp1", 3, "冰缓", level=1),
            ability_mod("aub1", 3, "移动速度降低。", level=1),
            ability_mod("alev", 0, 4),
            ability_mod("aite", 0, 0),
            ability_mod("aher", 0, 0),
            ability_mod("abuf", 3, "Bfro", level=1),
            ability_mod("abuf", 3, "Bfro", level=2),
            ability_mod("abuf", 3, "Bfro", level=3),
            ability_mod("abuf", 3, "Bslo", level=4),
            ability_mod("atar", 3, "air,ground,enemy,neutral", level=1),
            ability_mod("atar", 3, "air,ground,enemy,neutral", level=2),
            ability_mod("atar", 3, "air,ground,enemy,neutral", level=3),
            ability_mod("atar", 3, "air,ground,enemy,neutral", level=4),
            ability_mod("aare", 2, 0.0, level=1),
            ability_mod("aare", 2, 0.0, level=2),
            ability_mod("aare", 2, 0.0, level=3),
            ability_mod("aare", 2, 0.0, level=4),
            ability_mod("acdn", 2, 0.0, level=1),
            ability_mod("acdn", 2, 0.0, level=2),
            ability_mod("acdn", 2, 0.0, level=3),
            ability_mod("acdn", 2, 0.0, level=4),
            ability_mod("amcs", 0, 0, level=1),
            ability_mod("amcs", 0, 0, level=2),
            ability_mod("amcs", 0, 0, level=3),
            ability_mod("amcs", 0, 0, level=4),
            ability_mod("acas", 2, 0.0, level=1),
            ability_mod("acas", 2, 0.0, level=2),
            ability_mod("acas", 2, 0.0, level=3),
            ability_mod("acas", 2, 0.0, level=4),
            ability_mod("aani", 3, "stand"),
            ability_mod("acat", 3, ""),
            ability_mod("Slo1", 2, 0.8, level=1, column=1),
            ability_mod("Slo1", 2, 0.6, level=2, column=1),
            ability_mod("Slo1", 2, 0.4, level=3, column=1),
            ability_mod("Slo1", 2, 0.5, level=4, column=1),
            ability_mod("Slo2", 2, 0.0, level=1, column=2),
            ability_mod("Slo2", 2, 0.0, level=2, column=2),
            ability_mod("Slo2", 2, 0.0, level=3, column=2),
            ability_mod("Slo2", 2, 0.5, level=4, column=2),
            ability_mod("adur", 2, 3.0, level=1),
            ability_mod("adur", 2, 6.0, level=2),
            ability_mod("adur", 2, 9.0, level=3),
            ability_mod("adur", 2, 4.0, level=4),
            ability_mod("ahdu", 2, 3.0, level=1),
            ability_mod("ahdu", 2, 6.0, level=2),
            ability_mod("ahdu", 2, 9.0, level=3),
            ability_mod("ahdu", 2, 4.0, level=4),
        ],
    )
    add_custom_ability(
        sources["w3a"],
        "A170",
        "Acrz",
        [
            ability_mod("anam", 3, "霜之哀伤·霜冻新星"),
            ability_mod("aart", 3, FROSTMOURNE_ACTIVE_ICON),
            ability_mod("arar", 3, FROSTMOURNE_ACTIVE_ICON),
            ability_mod("atp1", 3, "霜冻新星", level=1),
            ability_mod(
                "aub1",
                3,
                "对主目标造成150点伤害，"
                "对250范围内其他敌人造成100点伤害，并减速4秒。",
                level=1,
            ),
            ability_mod("alev", 0, 1),
            ability_mod("aite", 0, 1),
            ability_mod("aher", 0, 0),
            ability_mod("acdn", 2, 0.01, level=1),
            ability_mod("amcs", 0, 0, level=1),
            ability_mod("aare", 2, 250.0, level=1),
            ability_mod("Ufn1", 2, 100.0, level=1, column=1),
            ability_mod("Ufn2", 2, 150.0, level=1, column=2),
            ability_mod(
                "atar",
                3,
                "ground,air,organic,enemy,neutral",
                level=1,
            ),
            ability_mod("adur", 2, 4.0, level=1),
            ability_mod("ahdu", 2, 4.0, level=1),
        ],
    )
    _version, ability_entries = read_objects_from_path(
        sources["w3a"], "w3a"
    )
    for ident in ("A105", "A170"):
        entry = next(
            (
                ability
                for ability in ability_entries
                if ability[2].replace("\0", "") == ident
            ),
            None,
        )
        if entry is None:
            continue
        fields = {
            mod[0]: decode_value(mod[4])
            for mod in entry[3]
        }
        if ident == "A105":
            for field_id in ("aart", "arar"):
                if fields.get(field_id, "") != FROSTMOURNE_ACTIVE_ICON:
                    raise SystemExit(
                        "%s.%s must use %s, got %r" %
                        (
                            ident,
                            field_id,
                            FROSTMOURNE_ACTIVE_ICON,
                            fields.get(field_id, ""),
                        )
                    )
        if ident == "A170":
            if entry[1].replace("\0", "") != "Acrz":
                raise SystemExit(
                    "A170 must clone the native item Frost Nova Acrz"
                )
            for field_id, expected in {
                "Ufn1": 100.0,
                "Ufn2": 150.0,
            }.items():
                if abs(float(fields.get(field_id, -1.0)) - expected) > 0.0001:
                    raise SystemExit(
                        "A170.%s must provide the native base damage %r"
                        % (field_id, expected)
                    )
            if fields.get("aite") != "1":
                raise SystemExit("A170 must remain an item-triggered nova")
            if abs(float(fields.get("acdn", -1.0)) - 0.01) > 0.0001:
                raise SystemExit(
                    "A170.acdn must match native Acrz at 0.01"
                )
            for field_id, expected in {
                "atp1": "霜冻新星",
                "aub1": (
                    "对主目标造成150点伤害，"
                    "对250范围内其他敌人造成100点伤害，并减速4秒。"
                ),
            }.items():
                if fields.get(field_id) != expected:
                    raise SystemExit(
                        "A170.%s does not match native frost nova copy"
                        % field_id
                    )
    _version, ability_entries = read_objects_from_path(
        sources["w3a"], "w3a"
    )
    a193 = next(
        (
            entry for entry in ability_entries
            if entry[2].replace("\0", "") == FROSTMOURNE_NOVA_TRIGGER_ID
        ),
        None,
    )
    if a193 is None or a193[1] != "AHTj":
        raise SystemExit(
            "A193 must clone the native Aoas trigger AHTj"
        )
    a193_fields = {
        mod[0]: decode_value(mod[4]) for mod in a193[3]
    }
    for field_id, expected in {
        "opp1": "A170",
        "oap1": "30",
        "oap2": "45",
        "oap3": "30",
        "oap4": "45",
        "aite": "1",
    }.items():
        if a193_fields.get(field_id) != expected:
            raise SystemExit(
                "A193.%s=%r, expected %r"
                % (field_id, a193_fields.get(field_id), expected)
            )


def strip_mdx_chunks(data: bytes, removed_tags: set[bytes]) -> bytes:
    if not data.startswith(b"MDLX"):
        raise SystemExit("not an MDX file")
    output = bytearray(data[:4])
    position = 4
    while position + 8 <= len(data):
        tag = data[position:position + 4]
        size = int.from_bytes(data[position + 4:position + 8], "little")
        end = position + 8 + size
        if size < 0 or end > len(data):
            raise SystemExit("truncated MDX chunk " + tag.decode("latin-1"))
        if tag not in removed_tags:
            output.extend(data[position:end])
        position = end
    if position != len(data):
        raise SystemExit("trailing bytes in MDX")
    return bytes(output)


def mdx_version(data: bytes) -> int | None:
    if not data.startswith(b"MDLX"):
        return None
    position = 4
    while position + 8 <= len(data):
        tag = data[position:position + 4]
        size = int.from_bytes(
            data[position + 4:position + 8], "little"
        )
        body = position + 8
        end = body + size
        if end > len(data):
            return None
        if tag == b"VERS" and size >= 4:
            return int.from_bytes(data[body:body + 4], "little")
        position = end
    return None


def make_assets(work: Path) -> list[tuple[Path, str]]:
    assets_dir = work / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    assets: list[tuple[Path, str]] = []
    for filename, internal in FR_ASSETS:
        source = ROOT / "heroes" / "frostmourne" / "assets" / filename
        assets.append((source, internal))
    assets.extend(ICON_ASSETS)
    for filename, internal in P.WING_MODELS:
        source = Path(P.model_src(filename))
        if filename.lower() == "stormfallred.mdx":
            cleaned = assets_dir / filename
            cleaned.write_bytes(
                strip_mdx_chunks(source.read_bytes(), {b"EVTS"})
            )
            if b"EVTS" in cleaned.read_bytes():
                raise SystemExit("StormfallRed.mdx sound events remain")
            source = cleaned
        assets.append((source, internal))

    game = OBJ.GameBase(locale="zhcn", balance=None)
    for internal in (DEMON_WARGLAIVE_ICON, DEMON_WARGLAIVE_DISABLED):
        cached = OFFLINE_ICON_DIR / Path(internal).name
        if cached.is_file():
            assets.append((cached, internal))
            continue
        if game is None:
            game = OBJ.GameBase(locale="zhcn", balance=None)
        data = game.casc.read_data("war3.w3mod:" + internal.lower())
        if not data or not data.startswith(b"BLP"):
            raise SystemExit("CASC icon missing: " + internal)
        local = assets_dir / Path(internal).name
        local.write_bytes(data)
        assets.append((local, internal))

    cached_charge = OFFLINE_ICON_DIR / "BTNGarrekCharge.blp"
    cached_disabled = OFFLINE_ICON_DIR / "DISBTNGarrekCharge.blp"
    if cached_charge.is_file() and cached_disabled.is_file():
        assets.append((cached_charge, GARREK_CHARGE_ICON))
        assets.append((cached_disabled, GARREK_CHARGE_DISABLED))
    else:
        if game is None:
            game = OBJ.GameBase(locale="zhcn", balance=None)
        charge_data = game.casc.read_data(GARREK_CHARGE_SOURCE)
        charge_icon = Image.open(io.BytesIO(charge_data)).convert("RGBA")
        charge_icon = charge_icon.resize((64, 64), Image.Resampling.LANCZOS)
        charge_local = assets_dir / "BTNGarrekCharge.blp"
        blpwrite.save_blp(charge_icon, str(charge_local), mipmaps=False)
        disabled_icon = ImageOps.grayscale(charge_icon)
        disabled_icon = disabled_icon.point(lambda px: int(px * 0.35))
        disabled_icon = disabled_icon.convert("RGBA")
        disabled_icon.putalpha(charge_icon.getchannel("A"))
        disabled_local = assets_dir / "DISBTNGarrekCharge.blp"
        blpwrite.save_blp(disabled_icon, str(disabled_local), mipmaps=False)
        assets.append((charge_local, GARREK_CHARGE_ICON))
        assets.append((disabled_local, GARREK_CHARGE_DISABLED))
    deduped: dict[str, tuple[Path, str]] = {}
    for path, internal in assets:
        deduped.setdefault(internal.lower(), (path, internal))
    assets = list(deduped.values())
    for path, _internal in assets:
        if not path.is_file():
            raise SystemExit("missing asset: " + str(path))
        if path.suffix.lower() == ".mdx":
            data = path.read_bytes()
            if not data.startswith(b"MDLX"):
                raise SystemExit("not an MDX asset: " + str(path))
            if mdx_version(data) != 800:
                raise SystemExit(
                    "MDX asset must be classic v800 for SD/HD "
                    "graphics compatibility: " + str(path)
                )
            if (
                path.name.casefold()
                == "demonboltimpactsilent.mdx"
                and b"EVTS" in data
            ):
                raise SystemExit(
                    "DemonBoltImpactSilent.mdx sound events remain"
                )
        if path.suffix.lower() == ".blp" and not path.read_bytes().startswith(b"BLP"):
            raise SystemExit("not a BLP asset: " + str(path))
    return assets


ALAS_LOAD_SYNC = r"""
function ALAS_GrantArtifact takes unit u, integer itemId returns nothing
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if itemId == 'I103' then
        if not WG_ITEM_ACTIVE then
            if GetUnitAbilityLevel(u, 'A100') == 0 then
                call UnitAddAbility(u, 'A100')
                call UnitMakeAbilityPermanent(u, true, 'A100')
            endif
        else
            call WG_HandSyncUnit(u)
        endif
    elseif itemId == 'I105' then
        if not FR_ITEM_ACTIVE then
            if GetUnitAbilityLevel(u, 'A105') == 0 then
                call UnitAddAbility(u, 'A105')
                call UnitMakeAbilityPermanent(u, true, 'A105')
            endif
            call FR_SyncAbility(u)
        endif
    elseif itemId == 'I106' then
        if not WGL_ITEM_ACTIVE then
            call WGL_SyncUnit(u)
        endif
    endif
endfunction

function ALAS_SyncLoadedEquipment takes nothing returns nothing
    local group g = CreateGroup()
    local unit u
    call GroupEnumUnitsInRect(g, bj_mapInitialPlayableArea, null)
    loop
        set u = FirstOfGroup(g)
        exitwhen u == null
        call GroupRemoveUnit(g, u)
        if IsUnitType(u, UNIT_TYPE_HERO) then
            call WG_HandSyncUnit(u)
            call FR_SyncAbility(u)
            call WGL_SyncUnit(u)
        endif
    endloop
    call DestroyGroup(g)
    set g = null
    set u = null
endfunction

function ALAS_InitLoadSync takes nothing returns nothing
    local trigger t = CreateTrigger()
    call TriggerRegisterGameLoadedEventBJ(t)
    call TriggerAddAction(t, function ALAS_SyncLoadedEquipment)
    call TimerStart(CreateTimer(), 0.45, false, function ALAS_SyncLoadedEquipment)
    call TimerStart(CreateTimer(), 1.25, false, function ALAS_SyncLoadedEquipment)
    call TimerStart(CreateTimer(), 2.50, false, function ALAS_SyncLoadedEquipment)
    set t = null
endfunction
"""


def build_lua_module(
    work: Path,
    browser_dir: Path,
    item_active: bool,
    campaign_loot: WILD_DROPS.CampaignDropProfile | None = None,
    output_suffix: str = "",
    extra_script: Path | None = None,
    unit_info_script: Path | None = None,
    warglaive_dir: Path | None = None,
    include_alas_guide: bool | None = None,
) -> bytes:
    if include_alas_guide is None:
        include_alas_guide = selected_include_alas_guide()
    wing_globals = (WING_DIR / "g.j").read_text(encoding="utf-8")
    wing_functions = (WING_DIR / "f.j").read_text(encoding="utf-8")
    fr_globals = (FR_DIR / "g.j").read_text(encoding="utf-8")
    fr_functions = (FR_DIR / "f.j").read_text(encoding="utf-8")
    browser_globals = (browser_dir / "g.j").read_text(
        encoding="utf-8", errors="surrogateescape"
    )
    browser_functions = (browser_dir / "f.j").read_text(
        encoding="utf-8", errors="surrogateescape"
    )
    loot_globals = ""
    loot_functions = ""
    if campaign_loot is not None:
        loot_globals = (
            campaign_loot.script_dir / "g.j"
        ).read_text(encoding="utf-8")
        loot_functions = (
            campaign_loot.script_dir / "f.j"
        ).read_text(encoding="utf-8")
    extra_globals = ""
    extra_functions = ""
    if extra_script is not None:
        extra_globals = (extra_script / "g.j").read_text(
            encoding="utf-8"
        )
        extra_functions = (extra_script / "f.j").read_text(
            encoding="utf-8"
        )
    if unit_info_script is not None:
        unit_info_script = unit_info_script.resolve()
        extra_globals += "\n\n" + (
            unit_info_script / "g.j"
        ).read_text(encoding="utf-8")
        extra_functions += "\n\n" + (
            unit_info_script / "f.j"
        ).read_text(encoding="utf-8")
    wing_globals = wing_globals.replace(
        "boolean WG_ITEM_ACTIVE = false",
        "boolean WG_ITEM_ACTIVE = " + ("true" if item_active else "false"),
        1,
    )
    wing_globals = wing_globals.replace(
        "boolean WG_USE_EQUIPMENT_SLOTS = true",
        "boolean WG_USE_EQUIPMENT_SLOTS = "
        + ("true" if selected_new_backpack() else "false"),
        1,
    )
    fr_globals = fr_globals.replace(
        "boolean FR_ITEM_ACTIVE = false",
        "boolean FR_ITEM_ACTIVE = " + ("true" if item_active else "false"),
        1,
    )
    fr_globals = fr_globals.replace(
        "boolean FR_USE_EQUIPMENT_SLOTS = true",
        "boolean FR_USE_EQUIPMENT_SLOTS = "
        + ("true" if selected_new_backpack() else "false"),
        1,
    )
    fr_globals = fr_globals.replace(
        "boolean FR_NATIVE_PASSIVE_ONLY = false",
        "boolean FR_NATIVE_PASSIVE_ONLY = true",
        1,
    )
    if warglaive_dir is not None:
        wgl_globals = (warglaive_dir / "g.j").read_text(encoding="utf-8")
        wgl_functions = (warglaive_dir / "f.j").read_text(encoding="utf-8")
    else:
        wgl_globals = (WGL_DIR / "g.j").read_text(encoding="utf-8")
        wgl_functions = (WGL_DIR / "f.j").read_text(encoding="utf-8")
    wgl_globals = wgl_globals.replace(
        "boolean WGL_ITEM_ACTIVE = false",
        "boolean WGL_ITEM_ACTIVE = " + ("true" if item_active else "false"),
        1,
    )
    wgl_globals = wgl_globals.replace(
        "boolean WGL_USE_EQUIPMENT_SLOTS = true",
        "boolean WGL_USE_EQUIPMENT_SLOTS = "
        + ("true" if selected_new_backpack() else "false"),
        1,
    )
    startup_functions = (
        ROOT / "scripts" / "alas-startup" / "f.j"
    ).read_text(encoding="utf-8")
    if not include_alas_guide:
        startup_functions = strip_alas_guide_function(
            startup_functions
        )

    source = (
        "globals\n"
        + wing_globals + "\n"
        + fr_globals + "\n"
        + wgl_globals + "\n"
        + browser_globals + "\n"
        + loot_globals + "\n"
        + extra_globals + "\n"
        + "endglobals\n"
        + wing_functions + "\n"
        + fr_functions + "\n"
        + wgl_functions + "\n"
        + browser_functions + "\n"
        + loot_functions + "\n"
        + extra_functions + "\n"
        + startup_functions + "\n"
        + ALAS_LOAD_SYNC + "\n"
    )
    lua = LUA_PORT.transpile(source, "forsaken-301-item-skill")
    lua = re.sub(
        r"\bib_(itemNameGbk|unitNameGbk)\[(\d+)\] = \"[^\"]*\"",
        lambda m: "ib_%s[%s] = ib_%s[%s]" % (
            m.group(1),
            m.group(2),
            "itemName" if m.group(1) == "itemNameGbk" else "unitName",
            m.group(2),
        ),
        lua,
    )
    tail = r"""
local __alasQtActive = false
local function __alasKeepFullMap()
  FogEnable(false)
  FogMaskEnable(false)
end
local function __alasEnableFullMap()
  if __alasQtActive then
    return
  end
  __alasQtActive = true
  __alasKeepFullMap()
  TimerStart(CreateTimer(), 0.50, true, __alasKeepFullMap)
end
local function __alasOnQtCommand()
  __alasEnableFullMap()
end
local __alasInitTimer = CreateTimer()
TimerStart(__alasInitTimer, 0.20, false, function()
  local function __alasRunInit(name, init)
    local ok = pcall(init)
    if not ok then
      DisplayTextToPlayer(Player(0), 0, 0, "|cffff0000[ALAS] " .. name .. "初始化失败|r")
    end
  end
  __alasRunInit("WG", WG_Init)
  __alasRunInit("IB", IB_Init)
  __alasRunInit("FR", FR_Init)
  __alasRunInit("WGL", WGL_Init)
  __alasRunInit("GUIDE", ALAS_InitGuide)
  __alasRunInit("LOAD", ALAS_InitLoadSync)
  __alasRunInit("TALENT", TT_Init)
  local __alasQtTrigger = CreateTrigger()
  for __alasQtPlayer = 0, 11 do
    TriggerRegisterPlayerChatEvent(__alasQtTrigger, Player(__alasQtPlayer), "qt", true)
    TriggerRegisterPlayerChatEvent(__alasQtTrigger, Player(__alasQtPlayer), "QT", true)
  end
  TriggerAddAction(__alasQtTrigger, __alasOnQtCommand)
  ALAS_StaticMessage(Player(0), "输入 qt 开全图")
  ALAS_StaticMessage(Player(0), "|cff00ff00[物品/技能/翅膀]|r 已加载")
end)
end
"""
    if not include_alas_guide:
        tail = tail.replace(
            '  __alasRunInit("GUIDE", ALAS_InitGuide)\n',
            "",
            1,
        )
    init_calls = ""
    if (
        campaign_loot is not None
        or (
            extra_script is not None
            and "function WED_Init takes" in extra_functions
        )
    ):
        init_calls += '  __alasRunInit("WED", WED_Init)\n'
    if (
        extra_script is not None
        and "function TT_Init takes" in extra_functions
    ):
        init_calls += '  __alasRunInit("TALENT", TT_Init)\n'
    has_terminal_auth = (
        "function EET_InitTerminalAuthorization takes" in extra_functions
    )
    has_standalone_runtime = (
        "function EET_InitStandaloneRuntime takes" in extra_functions
    )
    if "function ACS_Init takes" in extra_functions:
        init_calls += '  __alasRunInit("SHOPS", ACS_Init)\n'
    if has_terminal_auth:
        init_calls += (
            '  __alasRunInit("TERMINAL_AUTH", '
            "EET_InitTerminalAuthorization)\n"
        )
    elif has_standalone_runtime:
        init_calls += (
            '  __alasRunInit("STANDALONE_RUNTIME", '
            "EET_InitStandaloneRuntime)\n"
        )
    else:
        if "function EEB_RobotInit takes" in extra_functions:
            init_calls += (
                '  __alasRunInit("ENGINEERING", EEB_RobotInit)\n'
            )
        if "function EET_FireLogInit takes" in extra_functions:
            init_calls += '  __alasRunInit("FIRE", EET_FireLogInit)\n'
    if "function ALUI_Init takes" in extra_functions:
        init_calls += '  __alasRunInit("UNITINFO", ALUI_Init)\n'
    tail = tail.replace(
        '  __alasRunInit("TALENT", TT_Init)\n',
        init_calls,
        1,
    )
    runtime = LUA_PORT.RUNTIME_HEAD.replace(
        "if bj_lastCreatedGroup == nil then bj_lastCreatedGroup = CreateGroup() end\n",
        "",
        1,
    )
    if "local function __cat(a, b)" in runtime:
        raise SystemExit("runtime __cat still drops arguments after the second")
    module = (runtime + "\n" + lua + "\n" + tail).encode("utf-8")
    lua_ast.parse(module.decode("utf-8"))
    suffix = "item" if item_active else "command"
    if output_suffix:
        suffix += "-" + output_suffix
    (work / ("item-skill-wings-301-" + suffix + ".lua")).write_bytes(module)
    return MARKER + module


def patch_imports(data: bytes | None, internal_names: list[str]) -> bytes:
    if data:
        version, count = __import__("struct").unpack_from("<ii", data, 0)
        if version not in (1, 2):
            raise SystemExit("unsupported war3map.imp version %d" % version)
        out = bytearray(data)
    else:
        version = 2
        count = 0
        out = bytearray(__import__("struct").pack("<ii", version, 0))
    added = []
    for internal in internal_names:
        encoded = internal.replace("/", "\\").encode("ascii")
        if encoded + b"\0" not in out:
            added.append(encoded)
    if added:
        __import__("struct").pack_into(
            "<i", out, 4, count + len(added)
        )
        for encoded in added:
            out += b"\x0d" + encoded + b"\0"
    return bytes(out)


def merge_chapter_objects(
    chapter: Path,
    object_dir: Path,
    sources: dict[str, list[Path]],
    asset_names: list[str],
    item_active: bool,
    hand_ids: Mapping[str, object] | None = None,
    ability_id_map: Mapping[str, str] | None = None,
) -> dict[str, bytes]:
    object_dir.mkdir(parents=True, exist_ok=True)
    archive = W.MPQArchive(str(chapter))
    try:
        original = {
            ext: archive.read_file("war3map." + ext)
            for ext in ("w3a", "w3t", "w3u", "w3h", "w3q")
        }
        imp = archive.read_file("war3map.imp")
    finally:
        archive.close()
    output = {}
    for ext, source_paths in sources.items():
        with_levels = ext in ("w3a", "w3q")
        target = object_dir / ("base." + ext)
        if original.get(ext):
            target.write_bytes(original[ext])
        else:
            target.write_bytes(OBJ.write_objects_bytes(3, [], with_levels))
        merged = object_dir / ("merged." + ext)
        M.merge_files(
            str(merged),
            [str(target)] + [str(path) for path in source_paths],
            override_ids=set().union(
                *(object_ids(path, ext) for path in source_paths)
            ),
        )
        if ext in ("w3a", "w3t"):
            ITEM_RULES.patch_file(merged, ext)
        output["war3map." + ext] = merged.read_bytes()
    configure_equipment_ownership(
        object_dir,
        item_active,
        hand_ids=hand_ids,
        ability_id_map=ability_id_map,
    )
    for ext in ("w3a", "w3t"):
        output["war3map." + ext] = (
            object_dir / ("merged." + ext)
        ).read_bytes()
    validate_managed_chapter_objects(
        object_dir,
        item_active,
        hand_ids=hand_ids,
        ability_id_map=ability_id_map,
    )
    output["war3map.imp"] = patch_imports(imp, asset_names)
    return output


def validate_charge_cast_range(
    charge_fields: dict[object, object],
) -> None:
    expected = ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE
    try:
        actual = float(charge_fields.get("aran", -1))
    except (TypeError, ValueError):
        actual = -1.0
    if abs(actual - expected) > 0.0001:
        raise SystemExit(
            "A113 must use %s cast range" % expected
        )


def validate_managed_chapter_objects(
    object_dir: Path,
    item_active: bool,
    hand_ids: Mapping[str, object] | None = None,
    ability_id_map: Mapping[str, str] | None = None,
) -> None:
    reverse_map = {
        new: old
        for old, new in (ability_id_map or {}).items()
        if old != new
    }

    def validation_entries(path: Path, extension: str):
        data = path.read_bytes()
        if reverse_map:
            data, _changed = GENERATED.remap_object_bytes(
                data,
                extension,
                reverse_map,
            )
        version, entries, consumed = OBJ.read_objects_bytes(
            data,
            extension in ("w3a", "w3q"),
            fname=path.name,
            with_end=True,
        )
        if consumed != len(data):
            raise SystemExit(
                "%s: trailing object bytes during managed validation"
                % path.name
            )
        return version, entries

    _, item_entries = validation_entries(
        object_dir / "merged.w3t",
        "w3t",
    )
    _, ability_entries = validation_entries(
        object_dir / "merged.w3a",
        "w3a",
    )
    hand = dict(hand_ids or {})
    finger_id = str(hand.get("finger", "A100"))
    aura_id = str(hand.get("aura", "A101"))
    speed_id = str(hand.get("speed", "A102"))

    def mapped(entries):
        result = {}
        for _table, old, new, mods in entries:
            ident = new.replace("\0", "")
            if ident:
                if ident in result:
                    raise SystemExit("duplicate managed object " + ident)
                result[ident] = (old.replace("\0", ""), mods)
        return result

    items = mapped(item_entries)
    abilities = mapped(ability_entries)
    if item_active:
        expected_items = {
            "I103": (
                finger_id + "," + aura_id + "," + speed_id + ",W091",
                finger_id,
            ),
            "I105": ("A105,A193,A108,A109", "A105"),
            "I106": (
                "A113," + WARGLAIVE_ITEM_ABILITIES,
                "A113",
            ),
        }
        if "I107" in items:
            expected_items.update({
                "I107": ("A18C,A180,A182,A18F", "A18C"),
                "I108": ("A190,A184,A185,A18F", "A190"),
                "I109": ("A191,A194,A188,A18F", "A191"),
            })
    else:
        expected_items = {
            "I103": (aura_id + "," + speed_id + ",W091", ""),
            "I105": ("A108,A109,A193", ""),
            "I106": (WARGLAIVE_ITEM_ABILITIES, ""),
        }
        if "I107" in items:
            expected_items.update({
                "I107": ("A180,A182,A18F", ""),
                "I108": ("A183,A184,A185,A18F", ""),
                "I109": ("A194,A187,A188,A18F", ""),
            })
    for ident, (ability_list, cooldown_id) in expected_items.items():
        if ident not in items:
            raise SystemExit("missing managed item " + ident)
        mods = items[ident][1]
        if field_values(mods, "iabi")[-1] != ability_list:
            raise SystemExit(ident + " has stale item abilities")
        if field_values(mods, "icid")[-1] != cooldown_id:
            raise SystemExit(ident + " has stale cooldown ownership")
        if item_active:
            if field_values(mods, "icla")[-1] != "Equipment":
                raise SystemExit(ident + " is not classed as Equipment")
            if field_values(mods, "iequ")[-1] != "Trinket":
                raise SystemExit(ident + " does not use the Trinket slot")
            if field_values(mods, "iusa")[-1] != "0":
                raise SystemExit(ident + " must not be right-click usable")
    required_active_abilities = [
        "A105", "A113", "A193", "A170",
    ]
    if "I107" in items:
        required_active_abilities.append("A18C")
    if "I108" in items:
        required_active_abilities.extend(("A190", "A192"))
    if "I109" in items:
        required_active_abilities.extend(("A191", "A194", "A18A"))
    for ident in required_active_abilities:
        if ident not in abilities:
            raise SystemExit("missing managed ability " + ident)
    if abilities["A105"][0] != "AOws":
        raise SystemExit("A105 must use the non-Channel War Stomp shell")
    expected_charge_base = "ANcl"
    if abilities["A113"][0] != expected_charge_base:
        raise SystemExit(
            "A113 base=%r, expected %s"
            % (abilities["A113"][0], expected_charge_base)
        )
    a105_fields = {
        mod[0]: mod[4] for mod in abilities["A105"][1]
    }
    if (
        field_values(abilities["A105"][1], "aord")[-1]
        != "froststomp"
    ):
        raise SystemExit("A105 must use its independent froststomp order")
    for field_id in ("Ncl1", "Ncl2", "Ncl3", "Ncl4", "Ncl5", "Ncl6"):
        if field_id in a105_fields:
            raise SystemExit(
                "A105 must not retain Channel field " + field_id
            )
    if abs(float(a105_fields.get("Wrs1", -1))) > 0.0001:
        raise SystemExit("A105 native War Stomp damage must remain zero")
    if (
        abs(float(a105_fields.get("adur", -1))) > 0.0001
        or abs(float(a105_fields.get("ahdu", -1))) > 0.0001
    ):
        raise SystemExit("A105 native War Stomp stun must remain zero")
    if a105_fields.get("abuf") != b"":
        raise SystemExit("A105 must clear the native War Stomp buff")
    expected_nova_triggers = {
        "A193": ("A170", "30", "45", "30", "45"),
    }
    if "A194" in abilities:
        expected_nova_triggers["A194"] = (
            "A18A", "15", "30", "15", "30",
        )
    for trigger_id, expected in expected_nova_triggers.items():
        trigger = abilities.get(trigger_id)
        if trigger is None or trigger[0] != "AHTj":
            raise SystemExit(
                trigger_id + " must clone the native Aoas trigger AHTj"
            )
        trigger_fields = {
            mod[0]: mod[4] for mod in trigger[1]
        }
        actual = (
            trigger_fields.get("opp1"),
            trigger_fields.get("oap1"),
            trigger_fields.get("oap2"),
            trigger_fields.get("oap3"),
            trigger_fields.get("oap4"),
        )
        normalized = (
            decode_value(trigger_fields.get("opp1", "")),
            str(trigger_fields.get("oap1")),
            str(trigger_fields.get("oap2")),
            str(trigger_fields.get("oap3")),
            str(trigger_fields.get("oap4")),
        )
        if normalized != expected:
            raise SystemExit(
                "%s nova trigger mismatch: %r"
                % (trigger_id, actual)
            )
        if int(trigger_fields.get("aite", -1)) != 1:
            raise SystemExit(
                trigger_id + " must be an item-triggered passive"
            )
    expected_nova_damage = {
        "A170": {"Ufn1": 100.0, "Ufn2": 150.0},
        "A18A": {"Ufn1": 50.0, "Ufn2": 50.0},
    }
    for nova_id in ("A170", "A18A"):
        if nova_id not in abilities:
            continue
        nova_entry = abilities[nova_id]
        if nova_entry[0] != "Acrz":
            raise SystemExit(
                nova_id + " must clone the native item Frost Nova Acrz"
            )
        nova_fields = {
            mod[0]: mod[4] for mod in nova_entry[1]
        }
        for field_id, expected in expected_nova_damage[nova_id].items():
            if (
                abs(float(nova_fields.get(field_id, -1.0)) - expected)
                > 0.0001
            ):
                raise SystemExit(
                    "%s.%s must provide native base damage %r"
                    % (nova_id, field_id, expected)
                )
        if abs(float(nova_fields.get("acdn", -1.0)) - 0.01) > 0.0001:
            raise SystemExit(nova_id + ".acdn must match native Acrz")
    expected_aite = 1 if item_active else 0
    active_ability_ids = [finger_id, "A105", "A113"]
    active_ability_ids.extend(
        ident for ident in ("A18C", "A190", "A191")
        if ident in abilities
    )
    for ident in active_ability_ids:
        fields = {
            mod[0]: mod[4] for mod in abilities[ident][1]
        }
        if int(fields.get("aite", -1)) != expected_aite:
            raise SystemExit(
                "%s.aite=%r, expected %d"
                % (ident, fields.get("aite"), expected_aite)
            )
    charge_order = field_values(abilities["A113"][1], "aord")[-1]
    expected_charge_order = "wglcharge"
    if charge_order != expected_charge_order:
        raise SystemExit(
            "A113.aord=%r, expected %s"
            % (charge_order, expected_charge_order)
        )
    charge_fields = {
        mod[0]: mod[4] for mod in abilities["A113"][1]
    }
    for field_id, expected in {
        "Ncl1": 1.16,
        "Ncl2": 2,
        "Ncl3": 1,
        "Ncl4": 1.16,
        "Ncl5": 0,
    }.items():
        if abs(float(charge_fields.get(field_id, -1)) - expected) > 0.0001:
            raise SystemExit(
                "A113.%s=%r, expected %r"
                % (field_id, charge_fields.get(field_id), expected)
            )
    if field_values(abilities["A113"][1], "Ncl6")[-1] != "wglcharge":
        raise SystemExit("A113.Ncl6 must use wglcharge")
    validate_charge_cast_range(charge_fields)
    if "A190" in abilities:
        sealed_charge = abilities["A190"]
        if sealed_charge[0] != "ANcl":
            raise SystemExit("A190 must use the Channel shell")
        sealed_charge_fields = {
            mod[0]: mod[4] for mod in sealed_charge[1]
        }
        if (
            field_values(sealed_charge[1], "aord")[-1]
            != "wglsealedcharge"
            or field_values(sealed_charge[1], "Ncl6")[-1]
            != "wglsealedcharge"
        ):
            raise SystemExit("A190 must use its independent charge order")
        for field_id, expected in {
            "aran": 800.0,
            "acdn": 20.0,
            "amcs": 60,
            "aare": 150.0,
        }.items():
            actual = sealed_charge_fields.get(field_id)
            if actual is None or abs(float(actual) - expected) > 0.0001:
                raise SystemExit(
                    "A190.%s=%r, expected %r"
                    % (field_id, actual, expected)
                )
        for field_id, expected in {
            "Ncl1": 1.16,
            "Ncl2": 2,
            "Ncl3": 1,
            "Ncl4": 1.16,
            "Ncl5": 0,
        }.items():
            actual = sealed_charge_fields.get(field_id)
            if actual is None or abs(float(actual) - expected) > 0.0001:
                raise SystemExit(
                    "A190.%s=%r, expected %r"
                    % (field_id, actual, expected)
                )
        if "A192" not in abilities or abilities["A192"][0] != "AOws":
            raise SystemExit("A192 must be the sealed charge stun")
        stun_fields = {
            mod[0]: mod[4] for mod in abilities["A192"][1]
        }
        for field_id, expected in {
            "adur": 2.0,
            "ahdu": 2.0,
            "Wrs1": 0.0,
            "acdn": 0.0,
            "amcs": 0,
        }.items():
            actual = stun_fields.get(field_id)
            if actual is None or abs(float(actual) - expected) > 0.0001:
                raise SystemExit(
                    "A192.%s=%r, expected %r"
                    % (field_id, actual, expected)
                )
    if "A191" in abilities:
        sealed_nova = abilities["A191"]
        if sealed_nova[0] != "AUfn":
            raise SystemExit("A191 must use the native Frost Nova shell")
        sealed_nova_fields = {
            mod[0]: mod[4] for mod in sealed_nova[1]
        }
        for field_id, expected in {
            "aran": 800.0,
            "aare": 300.0,
            "acdn": 18.0,
            "amcs": 80,
            "Ufn1": 0.0,
            "Ufn2": 0.0,
            "adur": 4.0,
            "ahdu": 4.0,
        }.items():
            actual = sealed_nova_fields.get(field_id)
            if actual is None or abs(float(actual) - expected) > 0.0001:
                raise SystemExit(
                    "A191.%s=%r, expected %r"
                    % (field_id, actual, expected)
                )
        for field_id in ("aart", "arar"):
            if field_id in sealed_nova_fields:
                raise SystemExit(
                    "A191.%s must inherit the native Lich icon"
                    % field_id
                )
        if "A18A" in abilities:
            sealed_nova = {
                mod[0]: mod[4] for mod in abilities["A18A"][1]
            }
            if int(sealed_nova.get("aite", -1)) != 1:
                raise SystemExit(
                    "A18A must remain an item-triggered Frost Nova"
                )
    for ident in (
        "A101", "A102", "W091",
        "A108", "A109",
        "A110",
    ):
        fields = {
            mod[0]: mod[4] for mod in abilities[ident][1]
        }
        if int(fields.get("aite", -1)) != 1:
            raise SystemExit(ident + " must remain an item passive")
    a111_fields = {
        mod[0]: mod[4] for mod in abilities["A111"][1]
    }
    if int(a111_fields.get("aite", -1)) != 1:
        raise SystemExit("A111 must be an item passive")
    if int(a111_fields.get("alev", -1)) != 1:
        raise SystemExit("A111 must contain one attack-speed level")
    a111_levels = [
        mod for mod in abilities["A111"][1] if mod[0] == "Isx1"
    ]
    if len(a111_levels) != 1 or any(
        mod[1] != 2 for mod in a111_levels
    ):
        raise SystemExit("A111.Isx1 must use one unreal level")
    if abs(float(a111_levels[0][4]) - 1.0) > 0.0001:
        raise SystemExit("A111.Isx1 must be +100%")
    i106_text = {
        field_id: field_values(items["I106"][1], field_id)
        for field_id in ("utub", "ides")
    }
    for field_id, values in i106_text.items():
        text = values[-1] if values else ""
        if "攻击速度+100%" not in text:
            raise SystemExit(
                "I106." + field_id + " lost the fixed +100% attack speed"
            )
        if "邪刃裁决" not in text or "邪焰裂波" not in text:
            raise SystemExit(
                "I106." + field_id + " lost the judgment effect"
            )
        if any(
            token in text
            for token in ("顺劈", "圣光", "圣殿", "神圣", "高阶圣殿")
        ):
            raise SystemExit(
                "I106." + field_id + " still uses old cleave/temple text"
            )
        if "不设上限" in text:
            raise SystemExit("I106." + field_id + " still says 不设上限")
    for ident, base_id, expected in (
        (
            "A112",
            "AHTj",
            {
                "opp1": "A114",
                "oap1": str(WGL.JUDGMENT_NORMAL_CHANCE),
                "oap2": str(WGL.JUDGMENT_HERO_CHANCE),
                "oap3": str(WGL.JUDGMENT_BACKUP_CHANCE),
                "oap4": str(WGL.JUDGMENT_CRITICAL_CHANCE),
                "aite": "1",
            },
        ),
        (
            "A114",
            "AHTs",
            {},
        ),
    ):
        if ident not in abilities:
            raise SystemExit("missing managed ability " + ident)
        if abilities[ident][0] != base_id:
            raise SystemExit(
                "%s base is %s, expected %s"
                % (ident, abilities[ident][0], base_id)
            )
        fields = {
            mod[0]: decode_value(mod[4]) for mod in abilities[ident][1]
        }
        for field_id, wanted in expected.items():
            actual = fields.get(field_id)
            if actual != wanted:
                try:
                    matches = abs(float(actual) - float(wanted)) < 0.0001
                except (TypeError, ValueError):
                    matches = False
                if not matches:
                    raise SystemExit(
                        "%s.%s is %r, expected %r"
                        % (ident, field_id, actual, wanted)
                    )
    a114_fields = {
        mod[0]: mod[4] for mod in abilities["A114"][1]
    }
    try:
        a114_damage = float(decode_value(a114_fields.get("Osh1", b"")))
    except (TypeError, ValueError):
        a114_damage = -1.0
    if abs(a114_damage - WGL.JUDGMENT_WAVE_DAMAGE) > 0.0001:
        raise SystemExit(
            "A114.Osh1 is %r, expected %r"
            % (a114_damage, WGL.JUDGMENT_WAVE_DAMAGE)
        )
    a114_gameplay_overrides = set(a114_fields) & {
        "Osh2", "Osh3", "Osh4", "aare", "aran",
        "acdn", "amcs", "aani", "atar", "aite", "aher",
    }
    if a114_gameplay_overrides:
        raise SystemExit(
            "A114 overrides gameplay fields: "
            + ", ".join(sorted(a114_gameplay_overrides))
        )
    for native_id in ("AHTj", "AHTs"):
        if native_id in abilities:
            raise SystemExit(
                "native %s must remain inherited from game data" % native_id
            )
    for ident in (finger_id, "A105", "A113"):
        fields = {mod[0]: mod[4] for mod in abilities[ident][1]}
        if fields.get("abpx") != 2 or fields.get("abpy") != 1:
            raise SystemExit(ident + " command-card position is not 2,1")


def inject_chapter(
    source: Path,
    output: Path,
    module: bytes,
    object_files: dict[str, bytes],
    assets: list[tuple[Path, str]],
    extra_files: dict[str, bytes] | None = None,
    store_assets: bool = True,
) -> None:
    archive = W.MPQArchive(str(source))
    try:
        old_lua = archive.read_file("war3map.lua")
    finally:
        archive.close()
    if not old_lua:
        raise SystemExit(str(source) + " has no war3map.lua")
    if MARKER in old_lua:
        raise SystemExit(str(source) + " already contains this item/skill module")
    old_lua, quest_icon_fixes = patch_legacy_quest_icons(old_lua)
    if quest_icon_fixes:
        print(
            "legacy quest icon fixes %s: %d"
            % (
                source.name,
                sum(quest_icon_fixes.values()),
            ),
            flush=True,
        )
    with tempfile.TemporaryDirectory() as temp_name:
        temp = Path(temp_name)
        lua_path = temp / "war3map.lua"
        lua_path.write_bytes(old_lua + b"\n" + module)
        args: list[object] = [
            sys.executable, HERE / "inject_native.py", source,
            "--no-backup",
            "--file", str(lua_path) + "=war3map.lua",
            "--out", output,
        ]
        for internal, data in object_files.items():
            path = temp / internal
            path.write_bytes(data)
            args += ["--file", str(path) + "=" + internal]
        for internal, data in (extra_files or {}).items():
            path = temp / ("extra-" + internal.replace("\\", "_"))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            args += ["--file", str(path) + "=" + internal]
        for source_path, internal in assets:
            args += ["--file", str(source_path) + "=" + internal]
            if store_assets:
                args += ["--store", internal]
        run(args)

    check = W.MPQArchive(str(output))
    try:
        if MARKER not in (check.read_file("war3map.lua") or b""):
            raise SystemExit("Lua marker read-back failed for " + output.name)
        for internal, expected in object_files.items():
            if check.read_file(internal) != expected:
                raise SystemExit("object read-back mismatch: %s:%s" %
                                 (output.name, internal))
        for internal, expected in (extra_files or {}).items():
            if check.read_file(internal) != expected:
                raise SystemExit("extra file read-back mismatch: %s:%s" %
                                 (output.name, internal))
        for source_path, internal in assets:
            if check.read_file(internal) != source_path.read_bytes():
                raise SystemExit("asset read-back mismatch: %s:%s" %
                                 (output.name, internal))
    finally:
        check.close()


def validate_chapter(
    chapter: Path,
    expected_objects: dict[str, set[str]],
    item_active: bool,
    campaign_loot: bool = False,
) -> None:
    archive = W.MPQArchive(str(chapter))
    try:
        for ext, expected_ids in expected_objects.items():
            data = archive.read_file("war3map." + ext)
            if not data:
                raise SystemExit("%s: missing war3map.%s" %
                                 (chapter.name, ext))
            _version, entries = read_objects(
                archive,
                "war3map." + ext,
                ext in ("w3a", "w3q"),
            )
            ids = {
                new.replace("\0", "")
                for _table, _old, new, _mods in entries
                if new.replace("\0", "")
            }
            missing = expected_ids - ids
            if missing:
                raise SystemExit("%s: missing %s objects %s" %
                                 (chapter.name, ext, ", ".join(sorted(missing))))
        script = (archive.read_file("war3map.lua") or b"")
        if script.count(MARKER) != 1:
            raise SystemExit("%s: module marker count is not one" %
                             chapter.name)
        for token in (
            b"function WG_Init()",
            b"function FR_Init()",
            b"function WGL_Init()",
            b"function IB_Init()",
        ):
            if script.count(token) != 1:
                raise SystemExit("%s: expected one %r" %
                                 (chapter.name, token))
        if script.count(b"__alasInitTimer") != 2:
            raise SystemExit("%s: init timer marker count is not two" %
                             chapter.name)
        if b'__alasRunInit("WGL", WGL_Init)' not in script:
            raise SystemExit("%s: Warglaive init is not isolated" %
                             chapter.name)
        guarded_init_calls = [
            (
                b"function ACS_Init()",
                b'__alasRunInit("SHOPS", ACS_Init)',
            ),
        ]
        if b"function EET_InitTerminalAuthorization()" in script:
            guarded_init_calls.append(
                (
                    b"function EET_InitTerminalAuthorization()",
                    b'__alasRunInit("TERMINAL_AUTH", '
                    b"EET_InitTerminalAuthorization)",
                )
            )
        elif b"function EET_InitStandaloneRuntime()" in script:
            guarded_init_calls.append(
                (
                    b"function EET_InitStandaloneRuntime()",
                    b'__alasRunInit("STANDALONE_RUNTIME", '
                    b"EET_InitStandaloneRuntime)",
                )
            )
        for function_token, init_token in guarded_init_calls:
            if function_token in script and init_token not in script:
                raise SystemExit(
                    "%s: standalone init is not guarded: %s"
                    % (
                        chapter.name,
                        function_token.decode("ascii"),
                    )
                )
        if (
            b"function EET_InitTerminalAuthorization()" in script
            or b"function EET_InitStandaloneRuntime()" in script
        ):
            for forbidden in (
                b'__alasRunInit("ENGINEERING", EEB_RobotInit)',
                b'__alasRunInit("FIRE", EET_FireLogInit)',
            ):
                if forbidden in script:
                    raise SystemExit(
                        "%s: eager engineering init remains: %s"
                        % (
                            path.name,
                            forbidden.decode("ascii"),
                        )
                    )
        if b'__alasRunInit("LOAD", ALAS_InitLoadSync)' not in script:
            raise SystemExit("%s: equipment load recovery is missing" %
                             chapter.name)
        if campaign_loot:
            for token in (
                b"function WED_Init()",
                b'__alasRunInit("WED", WED_Init)',
                b"WED_CAMPAIGN_MODE = true",
                b"function WED_IsEnemyHeroTarget",
            ):
                if token not in script:
                    raise SystemExit(
                        "%s: campaign loot marker missing %r"
                        % (chapter.name, token)
                    )
        mode_value = b"true" if item_active else b"false"
        for mode_name in (
            b"WG_ITEM_ACTIVE", b"FR_ITEM_ACTIVE", b"WGL_ITEM_ACTIVE"
        ):
            expected_mode = mode_name + b" = " + mode_value
            if script.count(expected_mode) != 1:
                raise SystemExit(
                    "%s: %s ownership mode is not unique"
                    % (chapter.name, mode_name.decode("ascii"))
                )
        if item_active and b"BlzUnitItemInEquipmentSlot" not in script:
            raise SystemExit(
                "%s: equipped-item ownership checks are missing"
                % chapter.name
            )
        if b"TriggerAddCondition(WGL_ORDER_TRIGGER, Condition(" in script:
            raise SystemExit("%s: Warglaive order trigger depends on Condition" %
                             chapter.name)
        add_start = script.find(b"function IB_AddGive")
        add_end = script.find(b"function IB_AddStep", add_start)
        if add_start < 0 or add_end < 0:
            raise SystemExit("%s: item browser add path is missing" %
                             chapter.name)
        add_path = script[add_start:add_end]
        if b"ALAS_GrantArtifact(u, GetItemTypeId(it))" not in add_path:
            raise SystemExit(
                "%s: item browser add path does not grant the artifact skill"
                % chapter.name
            )
        if b"TriggerSleepAction(0.05)" in add_path:
            raise SystemExit(
                "%s: item browser add path still uses the ineffective delay"
                % chapter.name
            )
        pickup = _lua_function_bytes(script, "WG_OnArtifactPickup")
        if not pickup:
            raise SystemExit(
                "%s: artifact pickup handler is missing"
                % chapter.name
            )
        if b"WG_EnforceArtifactExclusivity(u, it)" not in pickup:
            raise SystemExit(
                "%s: artifact pickup exclusivity handler is missing"
                % chapter.name
            )
        if not item_active and not _command_pickup_syncs_warglaive(script):
            raise SystemExit(
                "%s: command-mode artifact pickup does not sync the "
                "Warglaive ability" % chapter.name
            )
        for stale in (
            b"fr_cast_guard_table",
            b"FR_CAST_GUARD_SECONDS",
            b"TriggerRegisterAnyUnitEventBJ(fr_spell_trigger, EVENT_PLAYER_UNIT_SPELL_CAST)",
        ):
            if stale in script:
                raise SystemExit(
                    "%s: obsolete Frostmourne restriction remains: %s"
                    % (chapter.name, stale.decode("ascii"))
                )
        for required in (
            b"TriggerRegisterAnyUnitEventBJ(fr_spell_trigger, EVENT_PLAYER_UNIT_SPELL_EFFECT)",
            b"TimerStart(t, 0.05, false, WGL_DeferredSync)",
        ):
            if required not in script:
                raise SystemExit(
                    "%s: equipment runtime token is missing: %s"
                    % (chapter.name, required.decode("ascii"))
                )
        if script.count(b"WGL_ScheduleSync(u)") < 2:
            raise SystemExit(
                "%s: equipment deferred sync call is missing"
                % chapter.name
            )
    finally:
        archive.close()


def _lua_function_bytes(script: bytes, name: str) -> bytes:
    marker = re.search(
        rb"(?m)^function " + re.escape(name.encode("ascii")) + rb"\(",
        script,
    )
    if marker is None:
        return b""
    end = re.search(
        rb"(?m)^end[ \t]*(?:\r?\n|$)",
        script[marker.start():],
    )
    if end is None:
        return b""
    return script[marker.start():marker.start() + end.end()]


def _command_pickup_syncs_warglaive(script: bytes) -> bool:
    item_event = _lua_function_bytes(script, "WGL_OnItemEvent")
    sync = _lua_function_bytes(script, "WGL_SyncUnit")
    return (
        b"TriggerRegisterAnyUnitEventBJ(itemTrigger, "
        b"EVENT_PLAYER_UNIT_PICKUP_ITEM)" in script
        and b"TriggerAddAction(itemTrigger, WGL_OnItemEvent)" in script
        and b"WGL_SyncUnit(u)" in item_event
        and b"WGL_ScheduleSync(u)" in item_event
        and b"WGL_HasFullWarglaive(u)" in sync
        and b"UnitAddAbility(u, 1093742899)" in sync
        and b"UnitMakeAbilityPermanent(u, true, 1093742899)" in sync
    )


def prepare_integrated_backpack(
    base: Path,
    work: Path,
    panels: tuple[str, ...],
    universal_talents: bool,
    agility_backpack_base_id: str | None = None,
) -> tuple[Path, bytes, Path]:
    import apply_new_backpack as BACKPACK

    root = work / "new-backpack"
    root.mkdir(parents=True, exist_ok=True)
    item_path = root / "B30B.w3t"
    item_path.write_bytes(BACKPACK.backpack_entry(panels))
    runtime = BACKPACK.lua_runtime(
        universal_talents,
        agility_backpack_base_id,
    )
    campaign_item = base / "war3campaign.w3t"
    campaign_output = BACKPACK.merge_item_data(
        campaign_item if campaign_item.is_file() else None,
        root / "campaign",
    )
    return item_path, runtime.encode("utf-8"), campaign_output


def prepare_integrated_info(
    chapter: Path,
    work: Path,
    enabled: bool,
) -> Path | None:
    if not enabled:
        return None
    import apply_reforged_migration as MIGRATION

    archive = W.MPQArchive(str(chapter))
    try:
        original = archive.read_file("war3map.w3i")
    finally:
        archive.close()
    if not original:
        raise SystemExit(chapter.name + ": missing war3map.w3i")
    updated, status = MIGRATION.migrated_map_info(
        original,
        chapter.name,
    )
    print(
        "reforged map-info %s: %s" % (chapter.name, status),
        flush=True,
    )
    if updated == original:
        return None
    target = work / "new-backpack" / "w3i" / (
        chapter.stem + ".w3i"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(updated)
    return target


def compact_staged_chapter(chapter: Path, work: Path) -> None:
    import compact_campaign as COMPACT

    target = work / "release-compaction" / (
        chapter.stem + chapter.suffix
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    report = COMPACT.compact_chapter(chapter, target)
    if report["state"] == "failed":
        raise SystemExit(
            "%s: pre-pack compaction failed: %s"
            % (chapter.name, report.get("error", "unknown"))
        )
    os.replace(target, chapter)


def pack_campaign(
    source: Path,
    output: Path,
    staged: list[tuple[str, Path]],
    preserved: dict[str, bytes],
    extra_files: list[tuple[Path, str]] | None = None,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, output)
    with tempfile.TemporaryDirectory() as temp_name:
        temp = Path(temp_name)
        original_archive = W.MPQArchive(str(source))
        try:
            listfile_outputs = list(staged)
            listfile_outputs.extend(
                (name, None)
                for name in preserved
            )
            for index, (name, local_path) in enumerate(listfile_outputs):
                original = original_archive.read_file(name)
                if original is None:
                    raise SystemExit(
                        "cannot read source chapter: " + name
                    )
                source_map = temp / (
                    "%03d-source%s"
                    % (index, Path(name).suffix or ".w3x")
                )
                source_map.write_bytes(original)
                target_map = (
                    Path(local_path)
                    if local_path is not None
                    else temp / (
                        "%03d-target%s"
                        % (index, Path(name).suffix or ".w3x")
                    )
                )
                if local_path is None:
                    target_map.write_bytes(preserved[name])
                try:
                    LISTFILE.preserve_or_sync_listfile(
                        source_map,
                        target_map,
                    )
                except LISTFILE.ListfileError as exc:
                    raise SystemExit(
                        "%s listfile: %s" % (name, exc)
                    ) from exc
                if local_path is None:
                    preserved[name] = target_map.read_bytes()
        finally:
            original_archive.close()
        args: list[object] = [
            sys.executable, HERE / "inject_native.py", output,
            "--no-backup",
        ]
        for name, path in staged:
            args += ["--file", str(path) + "=" + name, "--store", name]
        for index, (name, data) in enumerate(preserved.items()):
            path = temp / ("%03d-%s" % (index, Path(name).name))
            path.write_bytes(data)
            args += ["--file", str(path) + "=" + name, "--store", name]
        for path, internal in extra_files or []:
            args += ["--file", str(path) + "=" + internal]
        run(args)

    original_archive = W.MPQArchive(str(source))
    output_archive = W.MPQArchive(str(output))
    replaced = {name for name, _path in staged}
    extra_expected = {
        internal: path.read_bytes()
        for path, internal in (extra_files or [])
    }
    preserved_expected = {
        name: data for name, data in preserved.items()
    }
    try:
        source_names = sorted(original_archive.listfile)
        output_names = sorted(output_archive.listfile)
        expected_names = set(source_names) | set(extra_expected)
        if set(output_names) != expected_names:
            raise SystemExit("campaign entry list changed")
        for name in sorted(expected_names):
            source_data = original_archive.read_file(name)
            output_data = output_archive.read_file(name)
            if name in replaced:
                expected = dict(staged)[name].read_bytes()
                if output_data != expected:
                    raise SystemExit("campaign read-back mismatch: " + name)
            elif name in extra_expected:
                if output_data != extra_expected[name]:
                    raise SystemExit(
                        "campaign root read-back mismatch: " + name
                    )
            elif name in preserved_expected:
                if output_data != preserved_expected[name]:
                    raise SystemExit(
                        "preserved cinematic chapter changed: " + name
                    )
            elif output_data != source_data:
                raise SystemExit("untouched campaign entry changed: " + name)
    finally:
        original_archive.close()
        output_archive.close()


def main() -> int:
    global DEFAULT_OBJECT_SOURCE
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--work", type=Path, default=DEFAULT_WORK)
    parser.add_argument("--object-source", type=Path,
                        default=DEFAULT_OBJECT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--config", default=WING_CONFIG)
    parser.add_argument("--campaign-loot-manifest", type=Path)
    parser.add_argument("--extra-object", action="append", default=[])
    parser.add_argument("--extra-lua-script-manifest", type=Path)
    parser.add_argument("--unit-info-script", type=Path)
    parser.add_argument("--preserve-source", type=Path)
    parser.add_argument("--reforged-data", action="store_true")
    parser.add_argument("--new-backpack", action="store_true")
    parser.add_argument(
        "--new-backpack-panels",
        default="inventory,equipment,stats,talents",
    )
    parser.add_argument(
        "--agility-backpack-base",
        default=None,
    )
    parser.add_argument("--universal-talents", action="store_true")
    parser.add_argument("--deep-compact", action="store_true")
    parser.add_argument(
        "--include-cinematic-chapters",
        action="store_true",
    )
    parser.add_argument("--no-deploy", action="store_true")
    args = parser.parse_args()

    DEFAULT_OBJECT_SOURCE = args.object_source.resolve()
    source = args.campaign.resolve()
    preserve_source = (args.preserve_source or source).resolve()
    work = args.work.resolve()
    output = args.output.resolve()
    base = work / "base"
    if not source.is_file():
        raise SystemExit("campaign not found: " + str(source))
    if not preserve_source.is_file():
        raise SystemExit(
            "preserve source not found: " + str(preserve_source)
        )
    if not DEFAULT_OBJECT_SOURCE.is_file():
        raise SystemExit("object source not found: " + str(DEFAULT_OBJECT_SOURCE))
    if not base.is_dir():
        raise SystemExit("extract the campaign first with port_wings_campaign.py extract")
    work.mkdir(parents=True, exist_ok=True)
    chapters, skipped_cinematics = CAMP.select_campaign_chapters(
        base,
        preserve_source,
        include_cinematic=args.include_cinematic_chapters,
    )
    if not chapters:
        raise SystemExit("no chapters found in " + str(base))
    import apply_new_backpack as BACKPACK

    backpack_panels = BACKPACK.parse_panels(
        args.new_backpack_panels
    )

    wing_sources = prepare_wings(work, args.config)
    weapon_sources = extract_object_sources(work)
    patch_frostmourne_source(
        weapon_sources,
        strength_nova=False,
    )
    patch_warglaive_sources(weapon_sources)
    extra_objects: dict[str, list[Path]] = {}
    for spec in args.extra_object:
        extension, separator, source_text = spec.partition("=")
        if not separator or extension not in (
            "w3a",
            "w3t",
            "w3h",
            "w3u",
            "w3q",
        ):
            raise SystemExit(
                "--extra-object must be w3a=PATH, w3t=PATH, w3h=PATH, "
                "w3u=PATH, or w3q=PATH"
            )
        path = Path(source_text).resolve()
        if not path.is_file():
            raise SystemExit("extra object file missing: " + str(path))
        extra_objects.setdefault(extension, []).append(path)
    campaign_loot = None
    if args.campaign_loot_manifest:
        campaign_loot = WILD_DROPS.load_campaign_manifest(
            args.campaign_loot_manifest.resolve()
        )
    import port_weapon_campaign as WPN

    trail_sources = list(chapters)
    if wing_sources.get("w3u"):
        trail_sources.append(wing_sources["w3u"])
    trail_sources.extend(extra_objects.get("w3u", []))
    trail_w3u, _trail_mapping = WPN.prepare_trail_dummies(
        work,
        DEFAULT_OBJECT_SOURCE,
        trail_sources,
    )
    warglaive_module = WPN.build_warglaive_module(work, "I106")
    backpack_item: Path | None = None
    backpack_runtime = b""
    campaign_backpack_object: Path | None = None
    if args.new_backpack:
        (
            backpack_item,
            backpack_runtime,
            campaign_backpack_object,
        ) = prepare_integrated_backpack(
            base,
            work,
            backpack_panels,
            args.universal_talents,
            args.agility_backpack_base,
        )
    sources = {
        "w3a": [
            wing_sources["hand_w3a"],
            weapon_sources["w3a"],
            wing_sources["w3a"],
        ],
        "w3t": [
            wing_sources["hand_w3t"],
            weapon_sources["w3t"],
            wing_sources["w3t"],
        ],
        "w3u": [wing_sources["w3u"], trail_w3u],
        "w3h": [wing_sources["w3h"]],
        "w3q": [],
    }
    for extension, paths in extra_objects.items():
        sources[extension].extend(paths)
    if backpack_item is not None:
        sources["w3t"].append(backpack_item)
    if campaign_loot is not None:
        for extension, path in campaign_loot.object_sources.items():
            sources[extension].append(path)
    expected_objects = {
        ext: set().union(*(object_ids(path, ext) for path in paths))
        for ext, paths in sources.items()
    }
    item_count, skill_count = build_tables(
        work,
        source,
        wing_sources,
        sources,
    )
    print("tables: %d items, %d skills" % (item_count, skill_count))
    browser_dir = prepare_browser(work, expected_objects["w3a"])
    assets = make_assets(work)
    if campaign_loot is not None:
        assets.extend(campaign_loot.assets)
    extra_scripts: dict[str, Path] = {}
    if args.extra_lua_script_manifest:
        manifest_path = args.extra_lua_script_manifest.resolve()
        raw_manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )
        if not isinstance(raw_manifest, dict):
            raise SystemExit("extra Lua script manifest must be an object")
        for key, value in raw_manifest.items():
            script_dir = Path(str(value)).resolve()
            if not (script_dir / "g.j").is_file() or not (
                script_dir / "f.j"
            ).is_file():
                raise SystemExit(
                    "extra Lua script directory is incomplete: "
                    + str(script_dir)
                )
            extra_scripts[CAMP.normalize_chapter_name(str(key))] = script_dir
    unit_info_script: Path | None = None
    if args.unit_info_script:
        unit_info_script = args.unit_info_script.resolve()
        if not all(
            (unit_info_script / name).is_file()
            for name in ("g.j", "f.j")
        ):
            raise SystemExit(
                "unit-info Lua script directory is incomplete: "
                + str(unit_info_script)
            )
    module_command = (
        None
        if campaign_loot is not None
        else build_lua_module(
            work,
            browser_dir,
            False,
            warglaive_dir=warglaive_module,
        )
    )
    module_item = (
        None
        if campaign_loot is not None
        else build_lua_module(
            work,
            browser_dir,
            True,
            warglaive_dir=warglaive_module,
        )
    )
    asset_names = [internal for _path, internal in assets]
    chapter_keys = {
        CAMP.chapter_key(base, chapter): chapter
        for chapter in chapters
    }
    if skipped_cinematics:
        print("skipped cinematic chapters:", flush=True)
        for key, reason in skipped_cinematics.items():
            print("  %s (%s)" % (key, reason), flush=True)
    if campaign_loot is not None:
        missing_profiles = (
            set(chapter_keys)
            - {
                CAMP.normalize_chapter_name(profile.chapter)
                for profile in campaign_loot.profiles
            }
        )
        if missing_profiles:
            raise SystemExit(
                "campaign loot profiles missing chapters: "
                + ", ".join(sorted(missing_profiles))
            )
    if extra_scripts:
        missing_scripts = (
            set(chapter_keys)
            - set(extra_scripts)
        )
        if "*" in extra_scripts:
            missing_scripts = set()
        if missing_scripts:
            raise SystemExit(
                "extra Lua script manifest is missing chapters: "
                + ", ".join(sorted(missing_scripts))
            )

    staged_dir = work / "_staged_item_skill_301"
    if staged_dir.exists():
        for path in staged_dir.iterdir():
            if path.is_file():
                path.unlink()
    staged_dir.mkdir(parents=True, exist_ok=True)
    staged = []
    item_active_chapters = 0
    for chapter in chapters:
        chapter_key = CAMP.chapter_key(base, chapter)
        item_active = chapter_uses_item_actives(chapter)
        chapter_assets = list(assets)
        if campaign_loot is not None and campaign_loot.assets:
            source_archive = W.MPQArchive(str(chapter))
            try:
                for local, internal in campaign_loot.assets:
                    existing = source_archive.read_file(internal)
                    if existing and existing != local.read_bytes():
                        chapter_assets = [
                            item
                            for item in chapter_assets
                            if item[1].casefold() != internal.casefold()
                        ]
                        print(
                            "%s preserves chapter-local asset variant: %s"
                            % (chapter_key, internal),
                            flush=True,
                        )
            finally:
                source_archive.close()
        if item_active:
            item_active_chapters += 1
        print(
            "chapter: %s (%s skills)"
            % (chapter_key, "item-owned" if item_active else "command-card"),
            flush=True,
        )
        chapter_info = prepare_integrated_info(
            chapter,
            work,
            bool(args.reforged_data or args.new_backpack),
        )
        object_dir = work / "_obj_item_skill_301" / chapter.stem
        merged = merge_chapter_objects(
            chapter,
            object_dir,
            sources,
            asset_names,
            item_active,
        )
        target = staged_dir.joinpath(*chapter_key.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        loot_profile = (
            campaign_loot.profile_for(chapter_key)
            if campaign_loot is not None
            else None
        )
        if loot_profile is None and campaign_loot is not None:
            raise SystemExit(
                "campaign loot profile missing: " + chapter_key
            )
        extra_script = extra_scripts.get(
            chapter_key,
            extra_scripts.get("*"),
        )
        module = (
            build_lua_module(
                work,
                browser_dir,
                item_active,
                campaign_loot=loot_profile,
                output_suffix=chapter.stem,
                extra_script=extra_script,
                unit_info_script=unit_info_script,
                warglaive_dir=warglaive_module,
            )
            if (
                campaign_loot is not None
                or extra_script is not None
                or unit_info_script is not None
            )
            else (module_item if item_active else module_command)
        )
        if extra_script is not None:
            extra_functions = (
                extra_script / "f.j"
            ).read_text(encoding="utf-8")
            if "function TT_Init takes" in extra_functions:
                if b"function TT_Init()" not in module:
                    raise SystemExit(
                        "%s: universal talent Lua init is missing"
                        % chapter.name
                    )
                if b'__alasRunInit("TALENT", TT_Init)' not in module:
                    raise SystemExit(
                        "%s: universal talent Lua init is not guarded"
                        % chapter.name
                    )
        if unit_info_script is not None:
            if b"function ALUI_Init()" not in module:
                raise SystemExit(
                    "%s: unit-info Lua init is missing" % chapter.name
                )
            if b'__alasRunInit("UNITINFO", ALUI_Init)' not in module:
                raise SystemExit(
                    "%s: unit-info Lua init is not guarded"
                    % chapter.name
                )
        if backpack_runtime:
            module += b"\n" + backpack_runtime
        extra_files: dict[str, bytes] = {}
        if chapter_info is not None:
            extra_files["war3map.w3i"] = chapter_info.read_bytes()
        inject_chapter(
            chapter,
            target,
            module,
            merged,
            chapter_assets,
            extra_files,
        )
        validate_chapter(
            target,
            expected_objects,
            item_active,
            campaign_loot=loot_profile is not None,
        )
        if args.new_backpack:
            BACKPACK.verify_map(
                target,
                backpack_panels,
                args.universal_talents,
                args.agility_backpack_base,
            )
        if args.deep_compact:
            compact_staged_chapter(target, work)
        staged.append((chapter_key, target))

    preserved: dict[str, bytes] = {}
    if skipped_cinematics:
        preserve_archive = W.MPQArchive(str(preserve_source))
        try:
            for key in sorted(skipped_cinematics):
                data = preserve_archive.read_file(key)
                if not data:
                    raise SystemExit(
                        "preserved campaign chapter cannot be read: " + key
                    )
                preserved[key] = data
        finally:
            preserve_archive.close()
    import fix_alas_campaign_names as NAMES

    archive = W.MPQArchive(str(source))
    try:
        old_w3f = archive.read_file("war3campaign.w3f") or b""
    finally:
        archive.close()
    display_name = NAMES.desired_title(output)
    metadata = OFFICIAL.patch_w3f_bytes(
        NAMES.make_w3f(old_w3f, display_name)
    )
    title_path = work / "campaign-root" / "war3campaign.w3f"
    title_path.parent.mkdir(parents=True, exist_ok=True)
    title_path.write_bytes(metadata)
    root_files: list[tuple[Path, str]] = [
        (title_path, "war3campaign.w3f"),
    ]
    if campaign_backpack_object is not None:
        root_files.append(
            (campaign_backpack_object, "war3campaign.w3t")
        )
    pack_campaign(
        source,
        output,
        staged,
        preserved,
        root_files,
    )
    NAMES.patch_hm3w(output, display_name)
    CAMP.verify_campaign_chapters(
        preserve_source,
        output,
        set(skipped_cinematics),
    )
    archive = W.MPQArchive(str(output))
    try:
        OFFICIAL.verify_w3f_bytes(
            archive.read_file("war3campaign.w3f") or b""
        )
    finally:
        archive.close()
    print("verified chapters:", len(staged))
    print("skipped cinematic chapters:", len(skipped_cinematics))
    print(
        "equipment ownership: %d item-owned, %d command-card"
        % (item_active_chapters, len(staged) - item_active_chapters)
    )
    print("display name:", display_name)
    print("output:", output)
    print("bytes:", output.stat().st_size)
    print("sha256:", __import__("hashlib").sha256(
        output.read_bytes()
    ).hexdigest().upper())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
