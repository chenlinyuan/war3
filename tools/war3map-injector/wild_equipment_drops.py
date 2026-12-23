"""Prepare and verify neutral-hostile wild equipment drops."""

from __future__ import annotations

import json
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
CATALOG = ROOT / "tools" / "alas-offline" / "assets" / "game_item_equipment.tsv"
UNIT_CATALOG = ROOT / "tools" / "alas-offline" / "assets" / "game_unit_stats.tsv"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DOCTOR))

import war3mpq as W  # noqa: E402
import campaign_paths as CAMP  # noqa: E402
import campaign_object_catalog as CAMP_OBJECTS  # noqa: E402
import drop_art_assets as DROP_ART  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402
from doctor.fix import inflated_counts as INFLATED  # noqa: E402


POOL_NAMES = {
    "white": ("WED_POOL_WHITE", 1, 2),
    "green": ("WED_POOL_GREEN", 3, 4),
    "blue": ("WED_POOL_BLUE", 5, 6),
    "purple": ("WED_POOL_PURPLE", 7, 7),
    "orange": ("WED_POOL_ORANGE", 8, 8),
}

HERO_DROP_WEIGHTS = (
    (35, 44, 15, 5, 1),
    (20, 40, 28, 10, 2),
    (10, 32, 39, 16, 3),
    (5, 24, 45, 22, 4),
)

# One roll determines both drop success and quality. Columns are cumulative
# thresholds in high-to-low order: orange, purple, blue, green, white.
NEUTRAL_QUALITY_THRESHOLDS = (
    (0, 0, 1, 3, 5),
    (0, 1, 3, 7, 12),
    (0, 2, 6, 13, 22),
    (1, 5, 12, 23, 35),
    (4, 12, 20, 30, 40),
)

# The candle is an orange-coloured joke item with no gameplay ability.
# ALAS artifacts, wings and the talent-granted engineering terminal are
# rewards rather than random equipment-pool entries.
EXCLUDED_IDS = {
    "I100", "I101", "I102", "I103", "I104", "I105", "I106",
    "I107", "I108", "I109", "I10A", "I10B",
}


@dataclass(frozen=True)
class WildDropBundle:
    root: Path
    manifest: Path
    script_dir: Path
    counts: dict[str, int]
    level_cap: int
    art: DROP_ART.DropArtBundle

    @property
    def assets(self) -> tuple[tuple[Path, str], ...]:
        return self.art.assets


@dataclass(frozen=True)
class HeroDropTuning:
    stage: int
    weights: tuple[int, int, int, int, int]
    boss_weights: tuple[int, int, int, int, int]


@dataclass(frozen=True)
class CampaignDropProfile:
    chapter: str
    chapter_index: int
    chapter_count: int
    level_cap: int
    hero_level_cap: int
    chapter_level_cap: int
    chapter_hero_level_cap: int
    chapter_progress: int
    drop_stage: int
    hero_boss_level: int
    hero_weights: tuple[int, int, int, int, int]
    hero_boss_weights: tuple[int, int, int, int, int]
    counts: dict[str, int]
    script_dir: Path


@dataclass(frozen=True)
class CampaignDropBundle:
    root: Path
    manifest: Path
    debug_logging: bool
    campaign_level_cap: int
    profiles: tuple[CampaignDropProfile, ...]
    object_sources: dict[str, Path]
    assets: tuple[tuple[Path, str], ...]
    object_ids: dict[str, tuple[str, ...]]
    object_fingerprints: dict[str, dict[str, str]]
    object_catalog: Path
    object_warnings: tuple[str, ...]
    object_chapter_count: int
    object_definition_count: int
    object_duplicate_variant_count: int
    art: DROP_ART.DropArtBundle

    def profile_for(self, chapter: str) -> CampaignDropProfile | None:
        requested = CAMP.normalize_chapter_name(chapter)
        return next(
            (
                profile
                for profile in self.profiles
                if CAMP.normalize_chapter_name(profile.chapter)
                == requested
            ),
            None,
        )


def hero_drop_stage(progress: int) -> int:
    """Return one of four campaign phases from zero-to-one-hundred progress."""
    if progress < 32:
        return 0
    if progress < 58:
        return 1
    if progress < 85:
        return 2
    return 3


def hero_drop_tuning(progress: int) -> HeroDropTuning:
    """Return normal and boss weight tables for one campaign chapter."""
    stage = hero_drop_stage(progress)
    boss_stage = min(stage + 1, len(HERO_DROP_WEIGHTS) - 1)
    weights = HERO_DROP_WEIGHTS[stage]
    boss_weights = HERO_DROP_WEIGHTS[boss_stage]
    if sum(weights) != 100 or sum(boss_weights) != 100:
        raise ValueError("campaign drops: hero weights must total 100")
    return HeroDropTuning(
        stage=stage,
        weights=weights,
        boss_weights=boss_weights,
    )


def hero_boss_level(level_cap: int) -> int:
    """Use the upper quartile of the campaign hero-level range as elite."""
    return max(1, (max(1, level_cap) * 3 + 3) // 4)


def _weighted_thresholds(
    weights: tuple[int, int, int, int, int],
) -> tuple[int, int, int, int]:
    if len(weights) != 5 or any(weight <= 0 for weight in weights):
        raise ValueError("campaign drops: all five hero weights are required")
    if sum(weights) != 100:
        raise ValueError("campaign drops: hero weights must total 100")
    return tuple(
        sum(weights[:index])
        for index in range(1, len(weights))
    )


def _weighted_roll_function(
    name: str,
    weights: tuple[int, int, int, int, int],
) -> str:
    thresholds = _weighted_thresholds(weights)
    lines = [
        "function %s takes nothing returns integer" % name,
        "    local integer roll = GetRandomInt(1, 100)",
        "    if roll <= %d then" % thresholds[0],
        "        return 1",
    ]
    for tier, threshold in enumerate(thresholds[1:], 2):
        lines.extend([
            "    elseif roll <= %d then" % threshold,
            "        return %d" % tier,
        ])
    lines.extend([
        "    endif",
        "    return 5",
        "endfunction",
        "",
    ])
    return "\n".join(lines)


def _neutral_quality_ladder_functions() -> str:
    return r"""function WED_NeutralDropChance takes integer monsterTier returns integer
    if monsterTier == 1 then
        return 5
    elseif monsterTier == 2 then
        return 12
    elseif monsterTier == 3 then
        return 22
    elseif monsterTier == 4 then
        return 35
    endif
    return 40
endfunction

function WED_NeutralQuality takes integer monsterTier, integer roll returns integer
    if monsterTier == 1 then
        if roll <= 1 then
            return 3
        elseif roll <= 3 then
            return 2
        elseif roll <= 5 then
            return 1
        endif
    elseif monsterTier == 2 then
        if roll <= 1 then
            return 4
        elseif roll <= 3 then
            return 3
        elseif roll <= 7 then
            return 2
        elseif roll <= 12 then
            return 1
        endif
    elseif monsterTier == 3 then
        if roll <= 2 then
            return 4
        elseif roll <= 6 then
            return 3
        elseif roll <= 13 then
            return 2
        elseif roll <= 22 then
            return 1
        endif
    elseif monsterTier == 4 then
        if roll <= 1 then
            return 5
        elseif roll <= 5 then
            return 4
        elseif roll <= 12 then
            return 3
        elseif roll <= 23 then
            return 2
        elseif roll <= 35 then
            return 1
        endif
    else
        if roll <= 4 then
            return 5
        elseif roll <= 12 then
            return 4
        elseif roll <= 20 then
            return 3
        elseif roll <= 30 then
            return 2
        elseif roll <= 40 then
            return 1
        endif
    endif
    return 0
endfunction
"""


def _campaign_logging_functions() -> str:
    return r"""function WED_LogBool takes boolean value returns string
    if value then
        return "true"
    endif
    return "false"
endfunction

function WED_LogNoOp takes nothing returns nothing
endfunction

function WED_LogAppend takes string line returns nothing
    local integer slot = ModuloInteger(WED_LOG_NEXT, WED_LOG_SIZE)
    set WED_LOG_SEQ = WED_LOG_SEQ + 1
    set WED_LOG_LINES[slot] = "[DROP " + I2S(WED_LOG_SEQ) + "] t=" + R2S(TimerGetElapsed(WED_LOG_CLOCK)) + " " + line
    set WED_LOG_NEXT = ModuloInteger(WED_LOG_NEXT + 1, WED_LOG_SIZE)
    if WED_LOG_COUNT < WED_LOG_SIZE then
        set WED_LOG_COUNT = WED_LOG_COUNT + 1
    endif
    set WED_LOG_DIRTY = true
endfunction

function WED_LogFlushNow takes nothing returns nothing
    local integer i = 0
    local integer start = 0
    if WED_LOG_COUNT <= 0 then
        set WED_LOG_DIRTY = false
        return
    endif
    set start = WED_LOG_NEXT - WED_LOG_COUNT
    if start < 0 then
        set start = start + WED_LOG_SIZE
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    loop
        exitwhen i >= WED_LOG_COUNT
        call Preload(WED_LOG_LINES[ModuloInteger(start + i, WED_LOG_SIZE)])
        set i = i + 1
    endloop
    call PreloadGenEnd(WED_LOG_FILE)
    set WED_LOG_DIRTY = false
endfunction

function WED_LogFlush takes nothing returns nothing
    if WED_LOG_DIRTY then
        call WED_LogFlushNow()
    endif
endfunction

function WED_QualityName takes integer tier returns string
    if tier == 1 then
        return "white"
    elseif tier == 2 then
        return "green"
    elseif tier == 3 then
        return "blue"
    elseif tier == 4 then
        return "purple"
    endif
    return "orange"
endfunction
"""


def _campaign_create_drop_function(*, debug_logging: bool) -> str:
    if not debug_logging:
        return r"""function WED_CreateCampaignDrop takes integer tier, real x, real y, string source, string reason, unit victim, integer chance, integer roll returns nothing
    local integer ident = 0
    local item it = null
    if tier == 1 then
        set ident = WED_POOL_WHITE[GetRandomInt(0, WED_POOL_WHITE_COUNT - 1)]
    elseif tier == 2 then
        set ident = WED_POOL_GREEN[GetRandomInt(0, WED_POOL_GREEN_COUNT - 1)]
    elseif tier == 3 then
        set ident = WED_POOL_BLUE[GetRandomInt(0, WED_POOL_BLUE_COUNT - 1)]
    elseif tier == 4 then
        set ident = WED_POOL_PURPLE[GetRandomInt(0, WED_POOL_PURPLE_COUNT - 1)]
    else
        set ident = WED_POOL_ORANGE[GetRandomInt(0, WED_POOL_ORANGE_COUNT - 1)]
    endif
    if ident != 0 then
        set it = CreateItem(ident, x, y)
    endif
    set it = null
endfunction
"""
    return r"""function WED_CreateCampaignDrop takes integer tier, real x, real y, string source, string reason, unit victim, integer chance, integer roll returns nothing
    local integer ident = 0
    local integer victimId = 0
    local integer victimLevel = 0
    local integer victimTier = 0
    local integer itemId = 0
    local string victimName = "none"
    local string itemName = "none"
    local item it = null
    if victim != null then
        set victimId = GetUnitTypeId(victim)
        set victimLevel = GetUnitLevel(victim)
        set victimName = GetUnitName(victim)
        set victimTier = WED_Tier(victim)
    endif
    if tier == 1 then
        set ident = WED_POOL_WHITE[GetRandomInt(0, WED_POOL_WHITE_COUNT - 1)]
    elseif tier == 2 then
        set ident = WED_POOL_GREEN[GetRandomInt(0, WED_POOL_GREEN_COUNT - 1)]
    elseif tier == 3 then
        set ident = WED_POOL_BLUE[GetRandomInt(0, WED_POOL_BLUE_COUNT - 1)]
    elseif tier == 4 then
        set ident = WED_POOL_PURPLE[GetRandomInt(0, WED_POOL_PURPLE_COUNT - 1)]
    else
        set ident = WED_POOL_ORANGE[GetRandomInt(0, WED_POOL_ORANGE_COUNT - 1)]
    endif
    if ident != 0 then
        set it = CreateItem(ident, x, y)
    endif
    if it != null then
        set itemId = GetItemTypeId(it)
        set itemName = GetItemName(it)
        set WED_STAT_DROPS_TOTAL = WED_STAT_DROPS_TOTAL + 1
        if source == "enemy_hero" then
            set WED_STAT_HERO_DROPS = WED_STAT_HERO_DROPS + 1
        else
            set WED_STAT_NEUTRAL_DROPS = WED_STAT_NEUTRAL_DROPS + 1
        endif
    else
        set WED_STAT_CREATE_FAIL = WED_STAT_CREATE_FAIL + 1
    endif
    call WED_LogAppend("event=DROP source=" + source + " reason=" + reason + " victim=" + victimName + " victimId=" + I2S(victimId) + " victimLevel=" + I2S(victimLevel) + " victimTier=" + I2S(victimTier) + " tier=" + I2S(tier) + " quality=" + WED_QualityName(tier) + " chance=" + I2S(chance) + " roll=" + I2S(roll) + " item=" + itemName + " itemId=" + I2S(itemId) + " created=" + WED_LogBool(it != null) + " neutralKills=" + I2S(WED_STAT_NEUTRAL_KILLS) + " neutralDrops=" + I2S(WED_STAT_NEUTRAL_DROPS) + " heroKills=" + I2S(WED_STAT_HERO_KILLS) + " heroDrops=" + I2S(WED_STAT_HERO_DROPS) + " totalItems=" + I2S(WED_STAT_DROPS_TOTAL) + " createFailures=" + I2S(WED_STAT_CREATE_FAIL))
    call WED_LogFlushNow()
    set it = null
endfunction
"""


def _remove_lines_containing(text: str, markers: tuple[str, ...]) -> str:
    return "\n".join(
        line
        for line in text.splitlines()
        if not any(marker in line for marker in markers)
    ) + "\n"


def _strip_campaign_logging(script: str) -> str:
    """Remove file-log code without touching campaign drop gameplay."""
    script = _remove_lines_containing(
        script,
        (
            "call WED_LogAppend(",
            "call WED_LogFlushNow()",
            "WED_LOG_",
            "WED_STAT_",
        ),
    )
    for forbidden in (
        "WED_Log",
        "WED_LOG_",
        "WED_STAT_",
        "PreloadGenEnd",
        "ALAS-DropLog",
    ):
        if forbidden in script:
            raise ValueError(
                "campaign drops: disabled logging remains: " + forbidden
            )
    return script.rstrip() + "\n"


def _text(value: object) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)


def _read_catalog() -> dict[str, dict[str, object]]:
    if not CATALOG.is_file():
        raise ValueError("wild drops: game equipment catalog is missing")
    rows: dict[str, dict[str, object]] = {}
    for line in CATALOG.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 5:
            raise ValueError("wild drops: malformed game equipment catalog")
        ident, item_class, level, droppable, abilities = parts
        rows[ident] = {
            "class": item_class,
            "level": level,
            "droppable": droppable,
            "abilities": abilities,
        }
    if not rows:
        raise ValueError("wild drops: game equipment catalog is empty")
    return rows


def _is_pool_candidate(
    ident: str,
    row: dict[str, object],
) -> bool:
    if not re.fullmatch(r"[0-9A-Za-z]{4}", ident):
        return False
    if ident in EXCLUDED_IDS:
        return False
    if _text(row.get("class", "")) != "Equipment":
        return False
    if _text(row.get("droppable", "1")) == "0":
        return False
    abilities = _text(row.get("abilities", "")).strip()
    return bool(abilities and abilities != "_")


def _overlay_item_data(
    rows: dict[str, dict[str, object]],
    item_data: bytes,
) -> None:
    if not item_data:
        return
    _version, entries, _consumed = DOBJ.read_objects_bytes(
        item_data,
        False,
        fname="war3map.w3t",
        with_end=True,
    )
    for _table, old, new, mods in entries:
        old_id = old.replace("\0", "")
        new_id = new.replace("\0", "") or old_id
        base = rows.get(old_id) or rows.get(new_id)
        if base is None:
            continue
        row = dict(base)
        for mod in mods:
            field = mod[0]
            value = _text(mod[4])
            if field == "icla":
                row["class"] = value
            elif field == "ilev":
                row["level"] = str(mod[4])
            elif field == "idro":
                row["droppable"] = str(mod[4])
            elif field == "iabi":
                row["abilities"] = value
        rows[new_id] = row


def _overlay_map_items(
    rows: dict[str, dict[str, object]],
    source: Path,
) -> None:
    archive = W.MPQArchive(str(source))
    try:
        item_data = [
            archive.read_file("war3map.w3t") or b"",
            archive.read_file("war3mapSkin.w3t") or b"",
        ]
    finally:
        archive.close()
    for data in item_data:
        _overlay_item_data(rows, data)


def _read_unit_catalog() -> dict[str, dict[str, object]]:
    if not UNIT_CATALOG.is_file():
        raise ValueError("wild drops: game unit catalog is missing")
    rows: dict[str, dict[str, object]] = {}
    for line in UNIT_CATALOG.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 5:
            raise ValueError("wild drops: malformed game unit catalog")
        ident, level, race, is_building, unit_type = parts
        rows[ident] = {
            "level": level,
            "race": race,
            "building": is_building,
            "type": unit_type,
        }
    if not rows:
        raise ValueError("wild drops: game unit catalog is empty")
    return rows


def _overlay_map_units(
    rows: dict[str, dict[str, object]],
    source: Path,
) -> set[str]:
    archive = W.MPQArchive(str(source))
    try:
        unit_data = archive.read_file("war3map.w3u") or b""
    finally:
        archive.close()
    if not unit_data:
        return set()
    _version, entries, _consumed = DOBJ.read_objects_bytes(
        unit_data,
        False,
        fname="war3map.w3u",
        with_end=True,
    )
    changed: set[str] = set()
    for _table, old, new, mods in entries:
        old_id = old.replace("\0", "")
        new_id = new.replace("\0", "") or old_id
        base = rows.get(old_id) or rows.get(new_id)
        if base is None:
            continue
        row = dict(base)
        for mod in mods:
            field = mod[0]
            value = _text(mod[4])
            if field == "ulev":
                row["level"] = value
            elif field == "urac":
                row["race"] = value
            elif field == "ubdg":
                row["building"] = value
        rows[new_id] = row
        changed.add(new_id)
    return changed


def _misc_level_cap(source: Path) -> int:
    archive = W.MPQArchive(str(source))
    try:
        data = archive.read_file("war3mapMisc.txt") or b""
    finally:
        archive.close()
    if not data:
        return 10
    text = None
    for encoding in ("utf-8-sig", "gbk", "latin-1"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        return 10
    section = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1].strip().lower()
            continue
        if section == "misc" and "=" in stripped:
            key, value = stripped.split("=", 1)
            if key.strip().lower() == "maxherolevel":
                try:
                    return max(1, int(float(value.strip())))
                except ValueError:
                    return 10
    return 10


def _neutral_level_cap(source: Path) -> int:
    units = _read_unit_catalog()
    custom_ids = _overlay_map_units(units, source)
    archive = W.MPQArchive(str(source))
    try:
        placed_data = archive.read_file("war3mapUnits.doo") or b""
    finally:
        archive.close()
    placed_levels: list[int] = []
    if placed_data:
        parsed = INFLATED.read_units_doo(placed_data)
        if parsed.get("on_close"):
            records = parsed["regs"]
            owners = {int(record.get("owner", -1)) for record in records}
            hostile_owner = 24 if any(owner >= 24 for owner in owners) else 12
            for record in records:
                if int(record.get("owner", -1)) != hostile_owner:
                    continue
                ident = bytes(record.get("ident", b"")).decode(
                    "latin-1",
                    "replace",
                )
                if len(ident) != 4 or ident[0].isupper():
                    continue
                row = units.get(ident)
                if row is None or _text(row.get("building", "0")) == "1":
                    continue
                try:
                    level = int(_text(row.get("level", "0")))
                except ValueError:
                    continue
                if level > 0:
                    placed_levels.append(level)
    custom_levels: list[int] = []
    for ident in custom_ids:
        row = units.get(ident, {})
        if _text(row.get("race", "")) != "creeps":
            continue
        if _text(row.get("building", "0")) == "1":
            continue
        try:
            level = int(_text(row.get("level", "0")))
        except ValueError:
            continue
        if level > 0:
            custom_levels.append(level)
    candidates = placed_levels + custom_levels
    if candidates:
        return max(candidates)
    return _misc_level_cap(source)


def _hero_level_cap(source: Path) -> int:
    units = _read_unit_catalog()
    _overlay_map_units(units, source)
    archive = W.MPQArchive(str(source))
    try:
        placed_data = archive.read_file("war3mapUnits.doo") or b""
    finally:
        archive.close()
    levels = [_misc_level_cap(source)]
    if placed_data:
        parsed = INFLATED.read_units_doo(placed_data)
        if parsed.get("on_close"):
            for record in parsed["regs"]:
                ident = bytes(record.get("ident", b"")).decode(
                    "latin-1",
                    "replace",
                )
                if len(ident) != 4 or not ident[0].isupper():
                    continue
                row = units.get(ident)
                if row is None or _text(row.get("building", "0")) == "1":
                    continue
                try:
                    level = int(_text(row.get("level", "0")))
                except ValueError:
                    continue
                if level > 0:
                    levels.append(level)
    return max(levels)


def hero_level_cap(source: Path) -> int:
    """Return the effective map hero-level ceiling used by optional systems."""
    return _hero_level_cap(source)


def collect_pools(
    source: Path,
    inherited_item_data: tuple[bytes, ...] = (),
) -> dict[str, list[str]]:
    rows = _read_catalog()
    for data in inherited_item_data:
        _overlay_item_data(rows, data)
    _overlay_map_items(rows, source)
    pools = {name: [] for name in POOL_NAMES}
    for ident, row in rows.items():
        if not _is_pool_candidate(ident, row):
            continue
        try:
            level = int(_text(row.get("level", "0")))
        except ValueError:
            continue
        for name, (_array_name, minimum, maximum) in POOL_NAMES.items():
            if minimum <= level <= maximum:
                pools[name].append(ident)
                break
    for pool in pools.values():
        pool.sort()
    expected = {
        "white": 53,
        "green": 102,
        "blue": 98,
        "purple": 64,
        "orange": 7,
    }
    for name, pool in pools.items():
        if pool != sorted(pool):
            raise ValueError(
                "wild drops: %s pool is not deterministically sorted" % name
            )
    for name, minimum in expected.items():
        if len(pools[name]) < minimum:
            raise ValueError(
                "wild drops: %s pool has %d items, expected at least %d"
                % (name, len(pools[name]), minimum)
            )
    if "eauc" in {ident for pool in pools.values() for ident in pool}:
        raise ValueError("wild drops: joke candle must not enter a pool")
    return pools


def _pool_globals(
    counts: dict[str, int],
    level_cap: int,
    campaign: CampaignDropProfile | None = None,
    *,
    debug_logging: bool = False,
) -> str:
    lines = [
        "integer array WED_POOL_WHITE",
        "integer array WED_POOL_GREEN",
        "integer array WED_POOL_BLUE",
        "integer array WED_POOL_PURPLE",
        "integer array WED_POOL_ORANGE",
    ]
    for name, (array_name, _minimum, _maximum) in POOL_NAMES.items():
        lines.append("integer %s_COUNT = %d" % (array_name, counts[name]))
    lines.extend([
        "integer WED_LEVEL_CAP = %d" % level_cap,
        "boolean WED_CAMPAIGN_MODE = %s"
        % ("true" if campaign is not None else "false"),
        "boolean WED_INITED = false",
        "trigger WED_DROP_TRIGGER = null",
    ])
    if campaign is not None:
        lines.extend([
            "integer WED_HERO_LEVEL_CAP = %d" % campaign.hero_level_cap,
            "integer WED_CHAPTER_PROGRESS = %d"
            % campaign.chapter_progress,
            "integer WED_HERO_DROP_STAGE = %d" % campaign.drop_stage,
            "integer WED_HERO_BOSS_LEVEL = %d"
            % campaign.hero_boss_level,
            'string WED_HERO_WEIGHTS = "%s"'
            % "/".join(str(value) for value in campaign.hero_weights),
            'string WED_HERO_BOSS_WEIGHTS = "%s"'
            % "/".join(
                str(value) for value in campaign.hero_boss_weights
            ),
            "hashtable WED_HERO_DROPS = null",
        ])
        if debug_logging:
            lines.extend([
                'string WED_LOG_FILE = "ALAS-DropLog-%d.txt"'
                % campaign.chapter_index,
                "integer WED_LOG_SIZE = 2048",
                "integer WED_LOG_SEQ = 0",
                "integer WED_LOG_NEXT = 0",
                "integer WED_LOG_COUNT = 0",
                "boolean WED_LOG_DIRTY = false",
                "string array WED_LOG_LINES",
                "timer WED_LOG_CLOCK = null",
                "timer WED_LOG_TIMER = null",
                "integer WED_LOG_CHAPTER = %d" % campaign.chapter_index,
                "integer WED_LOG_CHAPTER_COUNT = %d"
                % campaign.chapter_count,
                "integer WED_STAT_NEUTRAL_KILLS = 0",
                "integer WED_STAT_NEUTRAL_DROPS = 0",
                "integer WED_STAT_HERO_KILLS = 0",
                "integer WED_STAT_HERO_DROPS = 0",
                "integer WED_STAT_DROPS_TOTAL = 0",
                "integer WED_STAT_CREATE_FAIL = 0",
            ])
    return "\n".join(lines) + "\n"


def _pool_assignments(text: str, pools: dict[str, list[str]]) -> str:
    for name, (array_name, _minimum, _maximum) in POOL_NAMES.items():
        for index, ident in enumerate(pools[name]):
            text += "    set %s[%d] = '%s'\n" % (
                array_name,
                index,
                ident,
            )
    return text


def _script_functions(pools: dict[str, list[str]]) -> str:
    assignments = ""
    for name, (array_name, _minimum, _maximum) in POOL_NAMES.items():
        assignments += "    set %s_COUNT = %d\n" % (
            array_name,
            len(pools[name]),
        )
    assignments = _pool_assignments(assignments, pools)
    return r"""function WED_InitPools takes nothing returns nothing
%s
endfunction

function WED_Tier takes unit victim returns integer
    local integer level = IMaxBJ(GetUnitLevel(victim), 1)
    local integer band
    if WED_LEVEL_CAP <= 1 then
        return 5
    endif
    set band = ((level - 1) * 5) / WED_LEVEL_CAP
    if band < 0 then
        set band = 0
    elseif band > 4 then
        set band = 4
    endif
    return band + 1
endfunction

function WED_OrangeChance takes integer level returns integer
    local real progress
    local integer chance
    if WED_LEVEL_CAP <= 1 then
        return 20
    endif
    set progress = I2R(level - 1) / I2R(WED_LEVEL_CAP - 1)
    set chance = R2I((progress - 0.8) * 100.0 + 0.5)
    if chance < 5 then
        return 5
    endif
    if chance > 20 then
        return 20
    endif
    return chance
endfunction

function WED_ValidKiller takes unit killer returns boolean
    local player owner
    if killer == null then
        return false
    endif
    set owner = GetOwningPlayer(killer)
    return GetPlayerController(owner) == MAP_CONTROL_USER
endfunction

function WED_CreateDrop takes integer tier, real x, real y returns nothing
    local integer ident = 0
    if tier == 1 then
        set ident = WED_POOL_WHITE[GetRandomInt(0, WED_POOL_WHITE_COUNT - 1)]
    elseif tier == 2 then
        set ident = WED_POOL_GREEN[GetRandomInt(0, WED_POOL_GREEN_COUNT - 1)]
    elseif tier == 3 then
        set ident = WED_POOL_BLUE[GetRandomInt(0, WED_POOL_BLUE_COUNT - 1)]
    elseif tier == 4 then
        set ident = WED_POOL_PURPLE[GetRandomInt(0, WED_POOL_PURPLE_COUNT - 1)]
    else
        set ident = WED_POOL_ORANGE[GetRandomInt(0, WED_POOL_ORANGE_COUNT - 1)]
    endif
    if ident != 0 then
        call CreateItem(ident, x, y)
    endif
endfunction

function WED_OnDeath takes nothing returns nothing
    local unit victim = GetTriggerUnit()
    local unit killer = GetKillingUnit()
    local integer tier
    local integer chance
    local real x
    local real y
    if victim != null and GetUnitTypeId(victim) != 0 and GetOwningPlayer(victim) == Player(PLAYER_NEUTRAL_AGGRESSIVE) then
        if not IsUnitType(victim, UNIT_TYPE_HERO) and not IsUnitType(victim, UNIT_TYPE_STRUCTURE) and not IsUnitType(victim, UNIT_TYPE_SUMMONED) and not IsUnitIllusion(victim) and WED_ValidKiller(killer) then
            set tier = WED_Tier(victim)
            set x = GetUnitX(victim) + GetRandomReal(32.0, 64.0) * Cos(GetRandomReal(0.0, 360.0) * bj_DEGTORAD)
            set y = GetUnitY(victim) + GetRandomReal(32.0, 64.0) * Sin(GetRandomReal(0.0, 360.0) * bj_DEGTORAD)
            if tier == 5 then
                call WED_CreateDrop(4, x, y)
                if GetRandomInt(1, 100) <= WED_OrangeChance(GetUnitLevel(victim)) then
                    call WED_CreateDrop(5, x + 48.0, y)
                endif
            else
                if tier == 1 then
                    set chance = 5
                elseif tier == 2 then
                    set chance = 12
                elseif tier == 3 then
                    set chance = 35
                else
                    set chance = 65
                endif
                if GetRandomInt(1, 100) <= chance then
                    call WED_CreateDrop(tier, x, y)
                endif
            endif
        endif
    endif
    set victim = null
    set killer = null
endfunction

function WED_Init takes nothing returns nothing
    if WED_INITED then
        return
    endif
    set WED_INITED = true
    call WED_InitPools()
    set WED_DROP_TRIGGER = CreateTrigger()
    call TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, Player(PLAYER_NEUTRAL_AGGRESSIVE), EVENT_PLAYER_UNIT_DEATH, null)
    call TriggerAddAction(WED_DROP_TRIGGER, function WED_OnDeath)
    set WED_DROP_TRIGGER = null
endfunction
""" % assignments


def _campaign_script_functions(
    pools: dict[str, list[str]],
    profile: CampaignDropProfile,
    *,
    debug_logging: bool = False,
) -> str:
    common = _script_functions(pools).split(
        "function WED_OnDeath",
        1,
    )[0]
    script = (
        common
        + _neutral_quality_ladder_functions()
        + (
            _campaign_logging_functions()
            if debug_logging
            else ""
        )
        + _campaign_create_drop_function(debug_logging=debug_logging)
        + _weighted_roll_function("WED_HeroTier", profile.hero_weights)
        + _weighted_roll_function(
            "WED_HeroBossTier",
            profile.hero_boss_weights,
        )
        + r"""function WED_IsEnemyHeroTarget takes unit victim, unit killer returns boolean
    local player victimOwner
    local player killerOwner
    if victim == null or killer == null then
        return false
    endif
    if not IsUnitType(victim, UNIT_TYPE_HERO) or IsUnitType(victim, UNIT_TYPE_STRUCTURE) or IsUnitType(victim, UNIT_TYPE_SUMMONED) or IsUnitIllusion(victim) then
        return false
    endif
    if not WED_ValidKiller(killer) then
        return false
    endif
    set victimOwner = GetOwningPlayer(victim)
    set killerOwner = GetOwningPlayer(killer)
    if GetPlayerId(victimOwner) == GetPlayerId(killerOwner) then
        return false
    endif
    if not IsUnitEnemy(victim, killerOwner) then
        return false
    endif
    if GetPlayerId(victimOwner) == PLAYER_NEUTRAL_AGGRESSIVE then
        return true
    endif
    return GetPlayerController(victimOwner) == MAP_CONTROL_COMPUTER
endfunction

function WED_OnDeath takes nothing returns nothing
    local unit victim = GetTriggerUnit()
    local unit killer = GetKillingUnit()
    local player victimOwner
    local integer heroId
    local integer tier
    local integer chance
    local integer roll
    local integer dropTier
    local boolean boss
    local real x
    local real y
    if victim == null or GetUnitTypeId(victim) == 0 then
        set victim = null
        set killer = null
        return
    endif
    set victimOwner = GetOwningPlayer(victim)
    if IsUnitType(victim, UNIT_TYPE_HERO) then
        if WED_IsEnemyHeroTarget(victim, killer) then
            set heroId = GetUnitTypeId(victim)
            if not HaveSavedInteger(WED_HERO_DROPS, 0, heroId) then
                call SaveInteger(WED_HERO_DROPS, 0, heroId, 1)
                set WED_STAT_HERO_KILLS = WED_STAT_HERO_KILLS + 1
                set boss = GetUnitLevel(victim) >= WED_HERO_BOSS_LEVEL
                if boss then
                    set tier = WED_HeroBossTier()
                else
                    set tier = WED_HeroTier()
                endif
                set x = GetUnitX(victim) + GetRandomReal(32.0, 64.0) * Cos(GetRandomReal(0.0, 360.0) * bj_DEGTORAD)
                set y = GetUnitY(victim) + GetRandomReal(32.0, 64.0) * Sin(GetRandomReal(0.0, 360.0) * bj_DEGTORAD)
                call WED_LogAppend("event=ROLL source=enemy_hero reason=hero_first_kill victim=" + GetUnitName(victim) + " victimId=" + I2S(heroId) + " victimLevel=" + I2S(GetUnitLevel(victim)) + " boss=" + WED_LogBool(boss) + " tier=" + I2S(tier) + " quality=" + WED_QualityName(tier) + " chance=100 roll=0 result=drop heroKills=" + I2S(WED_STAT_HERO_KILLS) + " heroDrops=" + I2S(WED_STAT_HERO_DROPS))
                call WED_CreateCampaignDrop(tier, x, y, "enemy_hero", "hero_first_kill", victim, 100, 0)
            else
                call WED_LogAppend("event=SKIP source=enemy_hero reason=duplicate_type victim=" + GetUnitName(victim) + " victimId=" + I2S(heroId) + " victimLevel=" + I2S(GetUnitLevel(victim)))
            endif
        endif
    elseif victimOwner == Player(PLAYER_NEUTRAL_AGGRESSIVE) then
        if not IsUnitType(victim, UNIT_TYPE_STRUCTURE) and not IsUnitType(victim, UNIT_TYPE_SUMMONED) and not IsUnitIllusion(victim) and WED_ValidKiller(killer) then
            set tier = WED_Tier(victim)
            set WED_STAT_NEUTRAL_KILLS = WED_STAT_NEUTRAL_KILLS + 1
            set x = GetUnitX(victim) + GetRandomReal(32.0, 64.0) * Cos(GetRandomReal(0.0, 360.0) * bj_DEGTORAD)
            set y = GetUnitY(victim) + GetRandomReal(32.0, 64.0) * Sin(GetRandomReal(0.0, 360.0) * bj_DEGTORAD)
            set chance = WED_NeutralDropChance(tier)
            set roll = GetRandomInt(1, 100)
            set dropTier = WED_NeutralQuality(tier, roll)
            if dropTier > 0 then
                call WED_LogAppend("event=ROLL source=neutral reason=quality_ladder victim=" + GetUnitName(victim) + " victimId=" + I2S(GetUnitTypeId(victim)) + " victimLevel=" + I2S(GetUnitLevel(victim)) + " victimTier=" + I2S(tier) + " tier=" + I2S(dropTier) + " quality=" + WED_QualityName(dropTier) + " chance=" + I2S(chance) + " roll=" + I2S(roll) + " result=drop neutralKills=" + I2S(WED_STAT_NEUTRAL_KILLS) + " neutralDrops=" + I2S(WED_STAT_NEUTRAL_DROPS))
                call WED_CreateCampaignDrop(dropTier, x, y, "neutral", "quality_ladder", victim, chance, roll)
            else
                call WED_LogAppend("event=ROLL source=neutral reason=quality_ladder victim=" + GetUnitName(victim) + " victimId=" + I2S(GetUnitTypeId(victim)) + " victimLevel=" + I2S(GetUnitLevel(victim)) + " victimTier=" + I2S(tier) + " tier=0 quality=none chance=" + I2S(chance) + " roll=" + I2S(roll) + " result=skip neutralKills=" + I2S(WED_STAT_NEUTRAL_KILLS) + " neutralDrops=" + I2S(WED_STAT_NEUTRAL_DROPS))
            endif
        endif
    endif
    set victim = null
    set killer = null
endfunction

function WED_Init takes nothing returns nothing
    local integer index = 0
    if WED_INITED then
        return
    endif
    set WED_INITED = true
    call WED_InitPools()
    set WED_HERO_DROPS = InitHashtable()
    set WED_LOG_CLOCK = CreateTimer()
    call TimerStart(WED_LOG_CLOCK, 8640000.0, false, function WED_LogNoOp)
    set WED_LOG_TIMER = CreateTimer()
    call TimerStart(WED_LOG_TIMER, 5.0, true, function WED_LogFlush)
    call WED_LogAppend("event=INIT version=drop-log-v3 scope=alas_generated_only logFile=" + WED_LOG_FILE + " chapter=" + I2S(WED_LOG_CHAPTER) + "/" + I2S(WED_LOG_CHAPTER_COUNT) + " progress=" + I2S(WED_CHAPTER_PROGRESS) + " levelCap=" + I2S(WED_LEVEL_CAP) + " neutralChances=5/12/22/35/40 neutralOrder=orange,purple,blue,green,white oneItemPerKill=true heroFirstKill=true heroBossLevel=" + I2S(WED_HERO_BOSS_LEVEL) + " heroWeights=" + WED_HERO_WEIGHTS + " heroBossWeights=" + WED_HERO_BOSS_WEIGHTS + " originalMapDrops=not_attributed")
    call WED_LogFlushNow()
    set WED_DROP_TRIGGER = CreateTrigger()
    loop
        if index != PLAYER_NEUTRAL_AGGRESSIVE then
            call TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, Player(index), EVENT_PLAYER_UNIT_DEATH, null)
        endif
        set index = index + 1
        exitwhen index == 16
    endloop
    call TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, Player(PLAYER_NEUTRAL_AGGRESSIVE), EVENT_PLAYER_UNIT_DEATH, null)
    call TriggerAddAction(WED_DROP_TRIGGER, function WED_OnDeath)
    set WED_DROP_TRIGGER = null
endfunction
"""
    )
    if not debug_logging:
        script = _strip_campaign_logging(script)
    return script


def _prepare_art(
    item_ids: set[str],
    work: Path,
    import_art: bool,
    game_root: Path | None = None,
    source_item_ids: set[str] | None = None,
) -> DROP_ART.DropArtBundle:
    if not import_art:
        return DROP_ART.empty_drop_art_bundle()
    return DROP_ART.prepare_drop_art_bundle(
        item_ids,
        work,
        game_root=game_root,
        source_item_ids=source_item_ids or (),
    )


def prepare_bundle(
    source: Path,
    work: Path,
    *,
    import_art: bool = True,
    game_root: Path | None = None,
) -> WildDropBundle:
    pools = collect_pools(source)
    level_cap = _neutral_level_cap(source)
    counts = {name: len(pool) for name, pool in pools.items()}
    art = _prepare_art(
        {
            ident
            for pool in pools.values()
            for ident in pool
        },
        work / "art-assets",
        import_art,
        game_root,
    )
    script_dir = work / "script"
    script_dir.mkdir(parents=True, exist_ok=True)
    (script_dir / "g.j").write_text(
        _pool_globals(counts, level_cap),
        encoding="utf-8",
    )
    (script_dir / "f.j").write_text(
        _script_functions(pools),
        encoding="utf-8",
    )
    (script_dir / "m.j").write_text(
        "call WED_Init()\n",
        encoding="utf-8",
    )
    manifest = work / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "source": str(source),
                "level_cap": level_cap,
                "counts": counts,
                "script_dir": str(script_dir),
                "art_import_enabled": bool(import_art),
                "art": art.manifest(),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return WildDropBundle(
        root=work,
        manifest=manifest,
        script_dir=script_dir,
        counts=counts,
        level_cap=level_cap,
        art=art,
    )


def prepare_campaign_bundle(
    source: Path,
    work: Path,
    chapters: list[str],
    *,
    import_art: bool = True,
    game_root: Path | None = None,
    debug_logging: bool = False,
) -> CampaignDropBundle:
    if not chapters:
        raise ValueError("campaign drops: campaign has no chapters")
    chapters = CAMP.order_chapter_names(
        chapters,
        CAMP.campaign_chapter_order(source),
    )
    root = work
    root.mkdir(parents=True, exist_ok=True)
    archive = W.MPQArchive(str(source))
    profiles: list[CampaignDropProfile] = []
    object_bundle = None
    art_bundle = None
    try:
        campaign_item_data = (
            archive.read_file("war3campaign.w3t") or b"",
            archive.read_file("war3campaignSkin.w3t") or b"",
        )
        with tempfile.TemporaryDirectory() as temp_name:
            temp_root = Path(temp_name)
            chapter_inputs: list[
                tuple[int, str, dict[str, list[str]], int, int]
            ] = []
            chapter_files: dict[str, Path] = {}
            pools_by_chapter: dict[str, dict[str, list[str]]] = {}
            for index, chapter in enumerate(chapters):
                data = archive.read_file(chapter)
                if not data:
                    raise ValueError(
                        "campaign drops: cannot read chapter " + chapter
                    )
                chapter_path = temp_root / (
                    "%02d-%s" % (index + 1, Path(chapter).name)
                )
                chapter_path.write_bytes(data)
                chapter_files[chapter] = chapter_path
                pools = collect_pools(
                    chapter_path,
                    inherited_item_data=campaign_item_data,
                )
                pools_by_chapter[chapter] = pools
                native_level_cap = _neutral_level_cap(chapter_path)
                native_hero_level_cap = _hero_level_cap(chapter_path)
                chapter_inputs.append(
                    (
                        index,
                        chapter,
                        pools,
                        native_level_cap,
                        native_hero_level_cap,
                    )
                )
            pool_ids = {
                ident
                for _index, _chapter, pools, _level, _hero in chapter_inputs
                for pool in pools.values()
                for ident in pool
            }
            catalog = CAMP_OBJECTS.scan_campaign_objects(
                source,
                chapter_files,
            )
            source_item_ids = {
                record.ident
                for record in catalog.records
                if (
                    record.extension == "w3t"
                    and record.table == 1
                    and record.ident in pool_ids
                )
            }
            art_bundle = _prepare_art(
                pool_ids,
                root / "art-assets",
                import_art,
                game_root,
                source_item_ids=source_item_ids,
            )
            object_bundle = CAMP_OBJECTS.prepare_drop_object_bundle(
                source,
                chapter_files,
                pools_by_chapter,
                root / "drop-object-bundle",
                catalog=catalog,
            )
            campaign_level_cap = max(
                item[4] for item in chapter_inputs
            )
            for (
                index,
                chapter,
                pools,
                native_level_cap,
                native_hero_level_cap,
            ) in chapter_inputs:
                progress = (
                    0
                    if len(chapters) == 1
                    else round(index * 100 / (len(chapters) - 1))
                )
                tuning = hero_drop_tuning(progress)
                counts = {
                    name: len(pool)
                    for name, pool in pools.items()
                }
                safe_name = re.sub(
                    r"[^0-9A-Za-z._-]+",
                    "_",
                    Path(chapter).stem,
                )
                script_dir = root / ("%02d-%s" % (index + 1, safe_name))
                script_dir.mkdir(parents=True, exist_ok=True)
                profile = CampaignDropProfile(
                    chapter=chapter,
                    chapter_index=index + 1,
                    chapter_count=len(chapters),
                    level_cap=campaign_level_cap,
                    hero_level_cap=campaign_level_cap,
                    chapter_level_cap=native_level_cap,
                    chapter_hero_level_cap=native_hero_level_cap,
                    chapter_progress=progress,
                    drop_stage=tuning.stage,
                    hero_boss_level=hero_boss_level(campaign_level_cap),
                    hero_weights=tuning.weights,
                    hero_boss_weights=tuning.boss_weights,
                    counts=counts,
                    script_dir=script_dir,
                )
                (script_dir / "g.j").write_text(
                    _pool_globals(
                        counts,
                        campaign_level_cap,
                        profile,
                        debug_logging=debug_logging,
                    ),
                    encoding="utf-8",
                )
                (script_dir / "f.j").write_text(
                    _campaign_script_functions(
                        pools,
                        profile,
                        debug_logging=debug_logging,
                    ),
                    encoding="utf-8",
                )
                (script_dir / "m.j").write_text(
                    "call WED_Init()\n",
                    encoding="utf-8",
                )
                profiles.append(profile)
    finally:
        archive.close()
    if object_bundle is None:
        raise ValueError("campaign drops: object bundle was not prepared")
    if art_bundle is None:
        raise ValueError("campaign drops: item art bundle was not prepared")
    assets = DROP_ART.merged_assets(
        object_bundle.assets,
        art_bundle.assets,
    )
    manifest = root / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "source": str(source),
                "debug_logging": debug_logging,
                "campaign_level_cap": campaign_level_cap,
                "object_bundle": {
                    "catalog": str(object_bundle.catalog_path),
                    "objects": {
                        extension: str(path)
                        for extension, path in sorted(
                            object_bundle.object_sources.items()
                        )
                    },
                    "assets": [
                        {
                            "local": str(local),
                            "internal": internal,
                        }
                        for local, internal in assets
                    ],
                    "object_ids": {
                        extension: list(ids)
                        for extension, ids in sorted(
                            object_bundle.object_ids.items()
                        )
                    },
                    "fingerprints": object_bundle.fingerprints,
                    "warnings": list(object_bundle.warnings),
                    "chapter_count": object_bundle.chapter_count,
                    "definition_count": object_bundle.definition_count,
                    "duplicate_variant_count": (
                        object_bundle.duplicate_variant_count
                    ),
                },
                "art_bundle": art_bundle.manifest(),
                "art_import_enabled": bool(import_art),
                "chapters": [
                    {
                        "chapter": profile.chapter,
                        "chapter_index": profile.chapter_index,
                        "chapter_count": profile.chapter_count,
                        "level_cap": profile.level_cap,
                        "hero_level_cap": profile.hero_level_cap,
                        "chapter_level_cap": profile.chapter_level_cap,
                        "chapter_hero_level_cap": (
                            profile.chapter_hero_level_cap
                        ),
                        "chapter_progress": profile.chapter_progress,
                        "drop_stage": profile.drop_stage,
                        "hero_first_kill": True,
                        "hero_boss_level": profile.hero_boss_level,
                        "hero_weights": list(profile.hero_weights),
                        "hero_boss_weights": list(
                            profile.hero_boss_weights
                        ),
                        "counts": profile.counts,
                        "script_dir": str(profile.script_dir),
                    }
                    for profile in profiles
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return CampaignDropBundle(
        root=root,
        manifest=manifest,
        debug_logging=debug_logging,
        campaign_level_cap=campaign_level_cap,
        profiles=tuple(profiles),
        object_sources=object_bundle.object_sources,
        assets=assets,
        object_ids=object_bundle.object_ids,
        object_fingerprints=object_bundle.fingerprints,
        object_catalog=object_bundle.catalog_path,
        object_warnings=object_bundle.warnings,
        object_chapter_count=object_bundle.chapter_count,
        object_definition_count=object_bundle.definition_count,
        object_duplicate_variant_count=(
            object_bundle.duplicate_variant_count
        ),
        art=art_bundle,
    )


def _campaign_profile_from_manifest(
    item: dict[str, object],
) -> CampaignDropProfile:
    level_cap = int(item["level_cap"])
    progress = int(item["chapter_progress"])
    tuning = hero_drop_tuning(progress)
    weights = tuple(
        int(value)
        for value in item.get("hero_weights", tuning.weights)
    )
    boss_weights = tuple(
        int(value)
        for value in item.get(
            "hero_boss_weights",
            tuning.boss_weights,
        )
    )
    return CampaignDropProfile(
        chapter=str(item["chapter"]),
        chapter_index=int(item["chapter_index"]),
        chapter_count=int(item["chapter_count"]),
        level_cap=level_cap,
        hero_level_cap=int(item["hero_level_cap"]),
        chapter_level_cap=int(
            item.get("chapter_level_cap", level_cap)
        ),
        chapter_hero_level_cap=int(
            item.get("chapter_hero_level_cap", item["hero_level_cap"])
        ),
        chapter_progress=progress,
        drop_stage=int(item.get("drop_stage", tuning.stage)),
        hero_boss_level=int(
            item.get(
                "hero_boss_level",
                hero_boss_level(level_cap),
            )
        ),
        hero_weights=weights,
        hero_boss_weights=boss_weights,
        counts={
            str(name): int(count)
            for name, count in dict(item["counts"]).items()
        },
        script_dir=Path(str(item["script_dir"])).resolve(),
    )


def load_campaign_manifest(manifest: Path) -> CampaignDropBundle:
    data = json.loads(manifest.read_text(encoding="utf-8"))
    root = manifest.resolve().parent
    profiles = tuple(
        _campaign_profile_from_manifest(item)
        for item in data.get("chapters", ())
    )
    if not profiles:
        raise ValueError("campaign drops: loot manifest is empty")
    object_data = data.get("object_bundle", {})
    object_sources = {
        str(extension): Path(path).resolve()
        for extension, path in object_data.get("objects", {}).items()
    }
    assets = tuple(
        (Path(item["local"]).resolve(), str(item["internal"]))
        for item in object_data.get("assets", ())
    )
    object_ids = {
        str(extension): tuple(str(ident) for ident in ids)
        for extension, ids in object_data.get("object_ids", {}).items()
    }
    object_fingerprints = {
        str(extension): {
            str(ident): str(fingerprint)
            for ident, fingerprint in values.items()
        }
        for extension, values in object_data.get(
            "fingerprints", {}
        ).items()
    }
    object_catalog = Path(
        object_data.get("catalog", root / "object-catalog.json")
    ).resolve()
    art_data = data.get("art_bundle", {})
    art = DROP_ART.DropArtBundle(
        assets=tuple(
            (Path(item["local"]).resolve(), str(item["internal"]))
            for item in art_data.get("assets", ())
        ),
        model_paths=tuple(
            str(path) for path in art_data.get("models", ())
        ),
        dependency_paths=tuple(
            str(path) for path in art_data.get("dependencies", ())
        ),
        raw_bytes=int(art_data.get("raw_bytes", 0)),
        packed_bytes_estimate=int(
            art_data.get("packed_bytes_estimate", 0)
        ),
        casc_version=str(art_data.get("casc_version", "")),
        warnings=tuple(
            str(item) for item in art_data.get("warnings", ())
        ),
    )
    return CampaignDropBundle(
        root=root,
        manifest=manifest.resolve(),
        debug_logging=bool(data.get("debug_logging", True)),
        campaign_level_cap=int(
            data.get(
                "campaign_level_cap",
                max(profile.level_cap for profile in profiles),
            )
        ),
        profiles=profiles,
        object_sources=object_sources,
        assets=assets,
        object_ids=object_ids,
        object_fingerprints=object_fingerprints,
        object_catalog=object_catalog,
        object_warnings=tuple(
            str(item) for item in object_data.get("warnings", ())
        ),
        object_chapter_count=int(object_data.get("chapter_count", 0)),
        object_definition_count=int(
            object_data.get("definition_count", 0)
        ),
        object_duplicate_variant_count=int(
            object_data.get("duplicate_variant_count", 0)
        ),
        art=art,
    )


def _script_from_output(output: Path, script_type: str) -> str:
    archive = W.MPQArchive(str(output))
    try:
        if script_type == "lua":
            data = (
                archive.read_file("war3map.lua")
                or archive.read_file(r"scripts\war3map.lua")
                or archive.read_file(r"Scripts\war3map.lua")
                or b""
            )
        else:
            data = (
                archive.read_file("war3map.j")
                or archive.read_file(r"scripts\war3map.j")
                or archive.read_file(r"Scripts\war3map.j")
                or b""
            )
    finally:
        archive.close()
    if not data:
        raise ValueError(
            "wild drops: output map has no %s script" % script_type
        )
    return data.decode("utf-8", "replace")


def _verify_asset_files(
    archive: W.MPQArchive,
    assets: tuple[tuple[Path, str], ...],
    label: str,
    fallback_archive: W.MPQArchive | None = None,
) -> None:
    missing: list[str] = []
    mismatched: list[str] = []
    for local, internal in assets:
        actual = archive.read_file(internal)
        if actual is None and fallback_archive is not None:
            actual = fallback_archive.read_file(internal)
        if actual is None:
            missing.append(internal)
        elif actual != local.read_bytes():
            mismatched.append(internal)
    if missing:
        raise ValueError(
            "%s is missing imported assets: %s"
            % (label, ", ".join(missing[:8]))
        )
    if mismatched:
        raise ValueError(
            "%s has mismatched imported assets: %s"
            % (label, ", ".join(mismatched[:8]))
        )


def verify_bundle(
    output: Path,
    script_type: str,
    bundle: WildDropBundle | None = None,
) -> None:
    script = _script_from_output(output, script_type)
    if script_type == "lua":
        required = (
            "function WED_Init()",
            "TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, "
            "Player(PLAYER_NEUTRAL_AGGRESSIVE), "
            "EVENT_PLAYER_UNIT_DEATH, nil)",
            '__alasRunInit("WED", WED_Init)',
            "GetOwningPlayer(victim) == "
            "Player(PLAYER_NEUTRAL_AGGRESSIVE)",
            "GetPlayerController(owner) == MAP_CONTROL_USER",
            "IsUnitType(victim, UNIT_TYPE_STRUCTURE)",
            "IsUnitType(victim, UNIT_TYPE_SUMMONED)",
            "IsUnitIllusion(victim)",
            "WED_LEVEL_CAP",
            "function WED_OrangeChance(level)",
        )
    else:
        required = (
            "function WED_Init takes",
            "call TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, "
            "Player(PLAYER_NEUTRAL_AGGRESSIVE), "
            "EVENT_PLAYER_UNIT_DEATH, null)",
            "GetOwningPlayer(victim) == "
            "Player(PLAYER_NEUTRAL_AGGRESSIVE)",
            "GetPlayerController(owner) == MAP_CONTROL_USER",
            "IsUnitType(victim, UNIT_TYPE_STRUCTURE)",
            "IsUnitType(victim, UNIT_TYPE_SUMMONED)",
            "IsUnitIllusion(victim)",
            "set band = ((level - 1) * 5) / WED_LEVEL_CAP",
            "function WED_OrangeChance takes integer level returns integer",
        )
    for marker in required:
        if marker not in script:
            raise ValueError("wild drops: missing runtime marker " + marker)
    if script_type == "lua":
        if '__alasRunInit("WED", WED_Init)' not in script:
            raise ValueError("wild drops: WED_Init is not entered")
        neutral_registration = (
            "TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, "
            "Player(PLAYER_NEUTRAL_AGGRESSIVE), "
            "EVENT_PLAYER_UNIT_DEATH, nil)"
        )
    else:
        if (
            "call WED_Init()" not in script
            and "function WED_Init)" not in script
        ):
            raise ValueError("wild drops: WED_Init is not entered")
        neutral_registration = (
            "TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, "
            "Player(PLAYER_NEUTRAL_AGGRESSIVE), "
            "EVENT_PLAYER_UNIT_DEATH, null)"
        )
    if script.count(neutral_registration) != 1:
        raise ValueError(
            "wild drops: neutral death trigger must be registered exactly once"
        )
    tier_start = script.find(
        "function WED_Tier(victim)"
        if script_type == "lua"
        else "function WED_Tier takes"
    )
    tier_end = script.find(
        "\nend" if script_type == "lua" else "endfunction",
        tier_start,
    )
    tier_body = (
        script[tier_start:tier_end]
        if tier_start >= 0 and tier_end >= 0
        else ""
    )
    if (
        "UNIT_STATE_MAX_LIFE" in tier_body
        or "GetUnitState(" in tier_body
    ):
        raise ValueError(
            "wild drops: tier selection still uses non-level state"
        )
    cap_match = re.search(
        r"(?:integer )?WED_LEVEL_CAP = (\d+)",
        script,
    )
    if cap_match is None or int(cap_match.group(1)) < 1:
        raise ValueError("wild drops: neutral level cap is missing or invalid")
    if script_type == "lua":
        arrays = {
            name: re.findall(
                r"%s\[\d+\] = (\d+)"
                % re.escape(array_name),
                script,
            )
            for name, (array_name, _minimum, _maximum) in POOL_NAMES.items()
        }
    else:
        arrays = {
            name: re.findall(
                r"set %s\[\d+\] = '([0-9A-Za-z]{4})'"
                % re.escape(array_name),
                script,
            )
            for name, (array_name, _minimum, _maximum) in POOL_NAMES.items()
        }
    for name, values in arrays.items():
        if not values:
            raise ValueError("wild drops: empty " + name + " pool")
        array_name = POOL_NAMES[name][0]
        count_match = re.search(
            r"(?:integer )?%s_COUNT = (\d+)"
            % re.escape(array_name),
            script,
        )
        if count_match is None or int(count_match.group(1)) != len(values):
            raise ValueError(
                "wild drops: %s count does not match its item array" % name
            )
    if len(arrays["orange"]) != 7:
        raise ValueError(
            "wild drops: expected exactly seven gameplay orange items"
        )
    if script_type == "lua":
        all_ids = {
            int(value).to_bytes(4, "big").decode("latin-1")
            for values in arrays.values()
            for value in values
        }
    else:
        all_ids = {ident for values in arrays.values() for ident in values}
    if all_ids & EXCLUDED_IDS or "eauc" in all_ids:
        raise ValueError(
            "wild drops: exclusive artifact or candle leaked"
        )
    if bundle is not None:
        archive = W.MPQArchive(str(output))
        try:
            _verify_asset_files(archive, bundle.assets, output.name)
        finally:
            archive.close()


def _campaign_script_from_chapter(
    chapter_data: bytes,
    script_type: str,
) -> str:
    with tempfile.TemporaryDirectory() as temp_name:
        chapter_path = Path(temp_name) / "chapter.w3x"
        chapter_path.write_bytes(chapter_data)
        archive = W.MPQArchive(str(chapter_path))
        try:
            if script_type == "lua":
                data = (
                    archive.read_file("war3map.lua")
                    or archive.read_file(r"scripts\war3map.lua")
                    or archive.read_file(r"Scripts\war3map.lua")
                    or b""
                )
            else:
                data = (
                    archive.read_file("war3map.j")
                    or archive.read_file(r"scripts\war3map.j")
                    or archive.read_file(r"Scripts\war3map.j")
                    or b""
                )
        finally:
            archive.close()
    if not data:
        raise ValueError(
            "campaign drops: chapter has no %s script" % script_type
        )
    return data.decode("utf-8", "replace")


def _script_function_segment(
    script: str,
    name: str,
    next_name: str,
) -> str:
    start = script.find("function " + name)
    if start < 0:
        return ""
    end = script.find("function " + next_name, start + 1)
    return script[start:end] if end >= 0 else script[start:]


def _script_weight_thresholds(segment: str) -> tuple[int, ...]:
    return tuple(
        int(value)
        for value in re.findall(
            r"roll\s*<=\s*(\d+)",
            segment,
        )
    )


def _raw_object_source_fingerprints(
    object_sources: dict[str, Path],
) -> dict[str, dict[str, set[str]]]:
    """Fingerprint bundle object files without resolving chapter WTS."""
    result: dict[str, dict[str, set[str]]] = {}
    for extension, source in object_sources.items():
        data = source.read_bytes()
        _version, entries, consumed = DOBJ.read_objects_bytes(
            data,
            extension in CAMP_OBJECTS.WITH_LEVELS,
            fname=source.name,
            with_end=True,
        )
        if consumed != len(data):
            raise ValueError(
                "campaign drops: object bundle has trailing bytes: "
                + str(source)
            )
        by_id = result.setdefault(extension, {})
        for table, old, new, mods in entries:
            ident = new.replace("\0", "") or old.replace("\0", "")
            if not ident:
                continue
            by_id.setdefault(ident, set()).add(
                CAMP_OBJECTS.fingerprint_record(
                    table,
                    old,
                    new,
                    mods,
                    {},
                )
            )
    return result


def _verify_chapter_drop_objects(
    chapter_data: bytes,
    chapter: str,
    bundle: CampaignDropBundle,
    campaign_archive: W.MPQArchive | None = None,
) -> None:
    if not bundle.object_ids and not bundle.assets:
        return
    with tempfile.TemporaryDirectory() as temp_name:
        chapter_path = Path(temp_name) / "chapter.w3x"
        chapter_path.write_bytes(chapter_data)
        found = CAMP_OBJECTS.archive_object_fingerprints(
            chapter_path,
            include_skin=False,
            resolve_strings=False,
        )
        expected_sources = _raw_object_source_fingerprints(
            bundle.object_sources
        )
        for extension, ids in bundle.object_ids.items():
            expected_by_id = expected_sources.get(
                extension, {}
            )
            for ident in ids:
                expected = expected_by_id.get(ident, set())
                actual = found.get((extension, ident), set())
                if not expected or not expected.issubset(actual):
                    raise ValueError(
                        "campaign drops: %s lacks %s.%s from object bundle"
                        % (chapter, extension, ident)
                    )
                unexpected = actual - expected
                if unexpected:
                    raise ValueError(
                        "campaign drops: %s has conflicting %s.%s "
                        "definition: %s"
                        % (
                            chapter,
                            extension,
                            ident,
                            ", ".join(sorted(unexpected)),
                        )
                    )
        archive = W.MPQArchive(str(chapter_path))
        try:
            _verify_asset_files(
                archive,
                bundle.assets,
                "campaign drops " + chapter,
                campaign_archive,
            )
        finally:
            archive.close()


def verify_campaign_bundle(
    output: Path,
    bundle: CampaignDropBundle,
    script_type: str,
) -> None:
    archive = W.MPQArchive(str(output))
    try:
        for profile in bundle.profiles:
            data = archive.read_file(profile.chapter)
            if not data:
                raise ValueError(
                    "campaign drops: output chapter missing: "
                    + profile.chapter
                )
            _verify_chapter_drop_objects(
                data,
                profile.chapter,
                bundle,
                archive,
            )
            script = _campaign_script_from_chapter(data, script_type)
            required = (
                "function WED_Init",
                "WED_CAMPAIGN_MODE = true",
                "function WED_IsEnemyHeroTarget",
                "function WED_HeroTier",
                "function WED_HeroBossTier",
                "exitwhen index == 16",
                "if index != PLAYER_NEUTRAL_AGGRESSIVE then",
                "TriggerRegisterPlayerUnitEvent",
                "WED_HERO_DROPS",
                "HaveSavedInteger",
                "SaveInteger",
                "WED_HERO_BOSS_LEVEL",
                "WED_HERO_WEIGHTS",
                "WED_HERO_BOSS_WEIGHTS",
                "GetUnitLevel(victim) >= WED_HERO_BOSS_LEVEL",
                "function WED_CreateCampaignDrop",
                "function WED_NeutralQuality",
            )
            for marker in required:
                if marker not in script:
                    raise ValueError(
                        "campaign drops: %s missing %s"
                        % (profile.chapter, marker)
                    )
            if bundle.debug_logging:
                for marker in (
                    "function WED_LogAppend",
                    "event=INIT version=drop-log-v3",
                    "event=ROLL source=neutral",
                    "event=ROLL source=enemy_hero",
                    "event=DROP source=",
                    "PreloadGenEnd(WED_LOG_FILE)",
                    "originalMapDrops=not_attributed",
                    "oneItemPerKill=true",
                    "heroFirstKill=true",
                    "reason=hero_first_kill",
                ):
                    if marker not in script:
                        raise ValueError(
                            "campaign drops: %s missing debug log marker %s"
                            % (profile.chapter, marker)
                        )
            else:
                for marker in (
                    "WED_Log",
                    "WED_LOG_",
                    "WED_STAT_",
                    "ALAS-DropLog",
                ):
                    if marker in script:
                        raise ValueError(
                            "campaign drops: %s debug logging remains: %s"
                            % (profile.chapter, marker)
                        )
            if "WED_HeroOrangeChance" in script:
                raise ValueError(
                    "campaign drops: %s still uses a second orange roll"
                    % profile.chapter
                )
            for forbidden in (
                "event=ROLL source=neutral_orange",
                "reason=elite_guaranteed",
                "reason=hero_chance",
                "reason=chapter_limit",
                "WED_HERO_DROP_CHANCE",
                "WED_HERO_DROP_LIMIT",
                "WED_HERO_DROP_COUNT",
            ):
                if forbidden in script:
                    raise ValueError(
                        "campaign drops: %s still uses a retired drop rule"
                        % profile.chapter
                    )
            neutral_registration = (
                "TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, "
                "Player(PLAYER_NEUTRAL_AGGRESSIVE), "
                "EVENT_PLAYER_UNIT_DEATH, nil)"
                if script_type == "lua"
                else "call TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, "
                "Player(PLAYER_NEUTRAL_AGGRESSIVE), "
                "EVENT_PLAYER_UNIT_DEATH, null)"
            )
            if script.count(neutral_registration) != 1:
                raise ValueError(
                    "campaign drops: %s must register "
                    "the neutral-hostile death event exactly once"
                    % profile.chapter
                )
            if script_type == "lua":
                level_cap = re.search(
                    r"WED_LEVEL_CAP = %d\b" % profile.level_cap,
                    script,
                )
                hero_cap = re.search(
                    r"WED_HERO_LEVEL_CAP = %d\b"
                    % profile.hero_level_cap,
                    script,
                )
                progress = re.search(
                    r"WED_CHAPTER_PROGRESS = %d\b"
                    % profile.chapter_progress,
                    script,
                )
                drop_stage = re.search(
                    r"WED_HERO_DROP_STAGE = %d\b"
                    % profile.drop_stage,
                    script,
                )
                boss_level = re.search(
                    r"WED_HERO_BOSS_LEVEL = %d\b"
                    % profile.hero_boss_level,
                    script,
                )
            else:
                level_cap = re.search(
                    r"integer WED_LEVEL_CAP = %d\b"
                    % profile.level_cap,
                    script,
                )
                hero_cap = re.search(
                    r"integer WED_HERO_LEVEL_CAP = %d\b"
                    % profile.hero_level_cap,
                    script,
                )
                progress = re.search(
                    r"integer WED_CHAPTER_PROGRESS = %d\b"
                    % profile.chapter_progress,
                    script,
                )
                drop_stage = re.search(
                    r"integer WED_HERO_DROP_STAGE = %d\b"
                    % profile.drop_stage,
                    script,
                )
                boss_level = re.search(
                    r"integer WED_HERO_BOSS_LEVEL = %d\b"
                    % profile.hero_boss_level,
                    script,
                )
            if (
                level_cap is None
                or hero_cap is None
                or progress is None
                or drop_stage is None
                or boss_level is None
            ):
                raise ValueError(
                    "campaign drops: %s profile constants mismatch"
                    % profile.chapter
                )
            expected_weights = "/".join(
                str(value) for value in profile.hero_weights
            )
            expected_boss_weights = "/".join(
                str(value) for value in profile.hero_boss_weights
            )
            if (
                'WED_HERO_WEIGHTS = "%s"' % expected_weights
                not in script
                or 'WED_HERO_BOSS_WEIGHTS = "%s"'
                % expected_boss_weights
                not in script
            ):
                raise ValueError(
                    "campaign drops: %s hero weight constants mismatch"
                    % profile.chapter
                )
            normal_roll = _script_function_segment(
                script,
                "WED_HeroTier",
                "WED_HeroBossTier",
            )
            boss_roll = _script_function_segment(
                script,
                "WED_HeroBossTier",
                "WED_IsEnemyHeroTarget",
            )
            if _script_weight_thresholds(
                normal_roll
            ) != _weighted_thresholds(profile.hero_weights):
                raise ValueError(
                    "campaign drops: %s normal hero weights mismatch"
                    % profile.chapter
                )
            if _script_weight_thresholds(
                boss_roll
            ) != _weighted_thresholds(profile.hero_boss_weights):
                raise ValueError(
                    "campaign drops: %s boss weights mismatch"
                    % profile.chapter
                )
    finally:
        archive.close()
