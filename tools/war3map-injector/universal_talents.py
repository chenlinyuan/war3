"""Prepare, render, and verify the reusable universal talent bundle."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DOCTOR))

import build_losttemple_talent_tree as TALENT  # noqa: E402
import generated_ids as GENERATED  # noqa: E402
import synthesis as SYNTHESIS  # noqa: E402
import war3mpq as W  # noqa: E402
import wild_equipment_drops as WILD_DROPS  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402
from doctor.data import w3i as W3I  # noqa: E402


HERO_REPLACEMENT_BEGIN_MARKER = (
    b"ALAS_TALENT_HERO_REPLACEMENT_BEGIN"
)
HERO_REPLACEMENT_END_MARKER = (
    b"ALAS_TALENT_HERO_REPLACEMENT_END"
)
HERO_YDWE_REPLACEMENT_MARKER = (
    b"ALAS_TALENT_YDWE_HERO_REPLACEMENT"
)
TALENT_TREE_CLASSIC = "classic"
TALENT_TREE_SEALED_ARTIFACT_CONTRACT = "sealed-artifact-contract"
TALENT_TREE_CHOICES = (
    TALENT_TREE_CLASSIC,
    TALENT_TREE_SEALED_ARTIFACT_CONTRACT,
)


@dataclass(frozen=True)
class TalentBundle:
    ability_object: Path
    item_object: Path
    buff_object: Path
    breakthrough_buff_id: str
    melee_hero_talents: bool
    talent_tree: str
    tree_switch_commands: bool
    agility_talent_tree: bool
    warglaive_talent_sync: bool
    item_synthesis: bool
    source_script_dir: Path
    chapter_levels: dict[str, int]
    scripts: dict[int, Path]
    chapter_scripts: dict[str, Path]
    unit_object: Path | None = None
    workshop_id_map: dict[str, str] | None = None
    generated_id_map: dict[str, str] | None = None
    backpack_base_id: str = TALENT.BACKPACK_ID_BASE
    agility_backpack_base_id: str = TALENT.AGILITY_BACKPACK_ID_BASE

    def level_for(self, chapter: str | None = None) -> int:
        if chapter is None:
            return next(iter(self.chapter_levels.values()))
        return self.chapter_levels[chapter]

    def script_for(self, chapter: str | None = None) -> Path:
        if chapter is not None and chapter in self.chapter_scripts:
            return self.chapter_scripts[chapter]
        return self.scripts[self.level_for(chapter)]


def _is_lost_temple_map(source: Path) -> bool:
    name = source.name.casefold()
    return source.suffix.casefold() == ".w3x" and "losttemple" in name


def _object_ids(
    archive: W.MPQArchive,
    *,
    campaign_prefix: bool = False,
    include_ability_buff_refs: bool = False,
) -> set[str]:
    prefix = "war3campaign" if campaign_prefix else "war3map"
    found: set[str] = set()
    for file_prefix in (
        prefix + ".",
        prefix + "Skin.",
    ):
        for ext in ("w3a", "w3t", "w3u", "w3h", "w3q", "w3b", "w3d"):
            name = file_prefix + ext
            data = archive.read_file(name) or b""
            if not data:
                continue
            _version, entries, _consumed = DOBJ.read_objects_bytes(
                data,
                DOBJ.uses_levels_for_data(data, name),
                fname=name,
                with_end=True,
            )
            for _table, old, new, mods in entries:
                for ident in (old, new):
                    ident = ident.replace("\0", "")
                    if ident:
                        found.add(ident)
                if ext != "w3a" or not include_ability_buff_refs:
                    continue
                found.update(
                    mod[4].decode("latin-1").replace("\0", "")
                    for mod in mods
                    if mod[0] == "abuf"
                    and mod[1] == 3
                    and isinstance(mod[4], (bytes, bytearray))
                    and mod[4]
                )
    return found


def _chapter_script_order(chapters: list[str]) -> list[str]:
    """Keep a playable epilogue/outro after the main campaign chapters."""
    def key(name: str) -> tuple[int, str]:
        stem = Path(name).stem.casefold()
        ending = "epilogue" in stem or "outro" in stem
        return (1 if ending else 0, name.casefold())

    return sorted(chapters, key=key)


def _campaign_chapters(source: Path) -> list[str]:
    archive = W.MPQArchive(str(source))
    try:
        chapters = _chapter_script_order(
            [
                name
                for name in archive.listfile
                if name.lower().endswith((".w3x", ".w3m"))
            ]
        )
    finally:
        archive.close()
    if not chapters:
        raise ValueError("campaign has no listed chapters")
    return chapters


def _read_chapter(path: Path) -> tuple[set[str], int]:
    archive = W.MPQArchive(str(path))
    try:
        return (
            _object_ids(
                archive,
                include_ability_buff_refs=True,
            ),
            WILD_DROPS.hero_level_cap(path),
        )
    finally:
        archive.close()


def _scan_campaign(source: Path) -> tuple[set[str], dict[str, int]]:
    outer = W.MPQArchive(str(source))
    existing = _object_ids(
        outer,
        campaign_prefix=True,
        include_ability_buff_refs=True,
    )
    chapters = sorted(
        name
        for name in outer.listfile
        if name.lower().endswith((".w3x", ".w3m"))
    )
    if not chapters:
        outer.close()
        raise ValueError("campaign has no listed chapters")
    levels: dict[str, int] = {}
    try:
        for name in chapters:
            data = outer.read_file(name)
            if not data:
                raise ValueError("campaign chapter cannot be read: " + name)
            fd, temp_name = tempfile.mkstemp(suffix=Path(name).suffix)
            os.close(fd)
            temp = Path(temp_name)
            try:
                temp.write_bytes(data)
                chapter_ids, level_cap = _read_chapter(temp)
                existing.update(chapter_ids)
                levels[name] = level_cap
            finally:
                temp.unlink(missing_ok=True)
    finally:
        outer.close()
    return existing, levels


def _choose_breakthrough_buff_id(existing: set[str]) -> str:
    preferred = TALENT.BREAKTHROUGH_BUFF_ID_BASE
    if preferred not in existing:
        return preferred
    first_value = int(preferred[1:], 16)
    for start, stop in (
        (first_value + 1, 0x1000),
        (0x400, first_value),
    ):
        for value in range(start, stop):
            candidate = "B%03X" % value
            if candidate not in existing:
                return candidate
    raise ValueError(
        "universal talents could not find a free breakthrough buff ID"
    )


def _choose_free_buff_id(
    existing: set[str],
    preferred: str,
    reserved: set[str] | None = None,
) -> str:
    reserved = reserved or set()
    if preferred not in existing and preferred not in reserved:
        return preferred
    first_value = int(preferred[1:], 16)
    for start, stop in (
        (first_value + 1, 0x1000),
        (0x400, first_value),
    ):
        for value in range(start, stop):
            candidate = "B%03X" % value
            if candidate not in existing and candidate not in reserved:
                return candidate
    raise ValueError(
        "universal talents could not find a free generated buff ID"
    )


def _workshop_signature(mapping: dict[str, str] | None) -> str:
    changed = [
        old + ">" + new
        for old, new in sorted((mapping or {}).items())
        if old != new
    ]
    if not changed:
        return "ids-default"
    digest = hashlib.sha1(
        "|".join(changed).encode("ascii")
    ).hexdigest()[:10]
    return "ids-" + digest


def _patch_workshop_script_ids(
    target: Path,
    mapping: dict[str, str] | None,
) -> None:
    changed = {
        old: new
        for old, new in (mapping or {}).items()
        if old != new
    }
    if not changed:
        return
    for path in sorted(target.glob("*.j")):
        text = path.read_text(encoding="utf-8")
        updated = text
        for old, new in changed.items():
            updated = updated.replace(
                "'" + old + "'",
                "'" + new + "'",
            )
        if updated != text:
            path.write_text(
                updated,
                encoding="utf-8",
                newline="\n",
            )
        remaining = [
            old
            for old in changed
            if ("'" + old + "'") in updated
        ]
        if remaining:
            raise ValueError(
                "workshop script still references occupied IDs: "
                + ", ".join(sorted(remaining))
            )


def _generated_ids(
    breakthrough_buff_id: str = TALENT.BREAKTHROUGH_BUFF_ID_BASE,
    melee_hero_talents: bool = False,
    artifact_contract: bool = False,
    inciting_aura_buff_id: str = TALENT.INCITING_AURA_BUFF_ID,
    excellent_inciting_aura_buff_id: str = (
        TALENT.EXCELLENT_INCITING_AURA_BUFF_ID
    ),
    item_synthesis: bool = False,
    backpack_base_id: str = TALENT.BACKPACK_ID_BASE,
    agility_talent_tree: bool = False,
    agility_backpack_base_id: str = TALENT.AGILITY_BACKPACK_ID_BASE,
) -> tuple[set[str], set[str], set[str]]:
    abilities = {
        str(entry["new"])
        for entry in TALENT.build_entries(
            breakthrough_buff_id,
            melee_hero_talents,
            artifact_contract,
            inciting_aura_buff_id,
            excellent_inciting_aura_buff_id,
            item_synthesis,
            False,
            agility_talent_tree,
        )
    }
    items = {
        str(entry["new"])
        for entry in TALENT.build_item_entries(
            artifact_contract,
            item_synthesis,
            backpack_base_id=backpack_base_id,
            agility_backpack_base_id=agility_backpack_base_id,
            agility_talent_tree=agility_talent_tree,
        )
    }
    items.update(
        str(entry["new"])
        for entry in TALENT.build_unit_entries(item_synthesis)
    )
    buffs = {
        str(entry["new"])
        for entry in TALENT.breakthrough_buff_entries(
            breakthrough_buff_id
        )
    }
    if artifact_contract:
        buffs.update(
            str(entry["new"])
            for entry in TALENT.inciting_aura_buff_entries(
                inciting_aura_buff_id,
                excellent_inciting_aura_buff_id,
            )
        )
    if agility_talent_tree:
        buffs.update(
            str(entry["new"])
            for entry in TALENT.agility_finish_buff_entries()
        )
    return abilities, items, buffs


def _backpack_end_id(backpack_base_id: str) -> str:
    return backpack_base_id[0] + "%03d" % (
        int(backpack_base_id[1:]) + TALENT.HERO_POOL_SIZE - 1
    )


def _choose_backpack_base_id(existing: set[str]) -> str:
    span = TALENT.HERO_POOL_SIZE
    for start in range(0, 1000 - span + 1):
        if all(
            "Z%03d" % index not in existing
            for index in range(start, start + span)
        ):
            return "Z%03d" % start
    raise ValueError(
        "universal talents require 64 free contiguous Zxxx backpack IDs"
    )


def _choose_agility_backpack_base_id(existing: set[str]) -> str:
    span = TALENT.HERO_POOL_SIZE
    for prefix in "YXWVUTSRQPONMLKJIHGFEDCBA":
        for start in range(0, 1000 - span + 1):
            if all(
                prefix + "%03d" % index not in existing
                for index in range(start, start + span)
            ):
                return prefix + "%03d" % start
    raise ValueError(
        "universal talents require 64 free agile backpack IDs"
    )


def _generated_id_mapping(
    collisions: set[str] | list[str],
    blocked: set[str],
    dynamic_ids: bool,
) -> dict[str, str]:
    if not dynamic_ids:
        return {}
    return GENERATED.allocate_ids(collisions, blocked)


def choose_agility_backpack_base_id(source: Path) -> str:
    if source.suffix.lower() == ".w3n":
        existing, _levels = _scan_campaign(source)
    else:
        existing, _level_cap = _read_chapter(source)
    return _choose_agility_backpack_base_id(existing)


def _patch_talent_script_id(target: Path, breakthrough_buff_id: str) -> None:
    old_literal = "'" + TALENT.BREAKTHROUGH_BUFF_ID_BASE + "'"
    new_literal = "'" + breakthrough_buff_id + "'"
    patched = 0
    for path in sorted(target.glob("*.j")):
        text = path.read_text(encoding="utf-8")
        count = text.count(old_literal)
        if not count:
            continue
        path.write_text(
            text.replace(old_literal, new_literal),
            encoding="utf-8",
            newline="\n",
        )
        patched += count
    if not patched:
        raise ValueError(
            "talent script has no breakthrough buff ID anchor"
        )
    runtime = (target / "f.j").read_text(encoding="utf-8")
    if runtime.count(new_literal) != 1:
        raise ValueError(
            "talent runtime must reference the breakthrough buff once"
        )
    if breakthrough_buff_id != TALENT.BREAKTHROUGH_BUFF_ID_BASE:
        if old_literal in runtime:
            raise ValueError(
                "talent runtime still references the occupied buff ID"
            )


def _patch_backpack_script_base(
    target: Path,
    backpack_base_id: str,
    agility_backpack_base_id: str = TALENT.AGILITY_BACKPACK_ID_BASE,
) -> None:
    replacements = []
    if backpack_base_id != TALENT.BACKPACK_ID_BASE:
        replacements.extend([
            (
                "'" + TALENT.BACKPACK_ID_END + "'",
                "'" + _backpack_end_id(backpack_base_id) + "'",
            ),
            (
                "'" + TALENT.BACKPACK_ID_BASE + "'",
                "'" + backpack_base_id + "'",
            ),
        ])
    if (
        agility_backpack_base_id
        != TALENT.AGILITY_BACKPACK_ID_BASE
    ):
        replacements.extend([
            (
                "'" + TALENT.AGILITY_BACKPACK_ID_END + "'",
                "'" + _backpack_end_id(agility_backpack_base_id) + "'",
            ),
            (
                "'" + TALENT.AGILITY_BACKPACK_ID_BASE + "'",
                "'" + agility_backpack_base_id + "'",
            ),
        ])
    if not replacements:
        return
    patched = 0
    for path in sorted(target.glob("*.j")):
        text = path.read_text(encoding="utf-8")
        if not any(old in text for old, _new in replacements):
            continue
        updated = text
        for old, new in replacements:
            patched += updated.count(old)
            updated = updated.replace(old, new)
        path.write_text(updated, encoding="utf-8", newline="\n")
    if not patched:
        raise ValueError("talent script has no backpack ID anchor")
    runtime = (target / "f.j").read_text(encoding="utf-8")
    for old, new in replacements:
        if new not in runtime or old in runtime:
            raise ValueError(
                "talent runtime backpack ID patch is incomplete"
            )


def patch_hero_replacements(
    script: bytes,
) -> tuple[bytes, dict[str, int]]:
    """Bridge author hero-replacement triggers into talent state.

    Xiao Jia campaigns commonly save three attributes and the hero level,
    create a replacement skin unit, copy six inventory slots, remove the old
    unit, then reassign a global hero handle. Talent state is keyed by the
    registered hero slot, so the replacement must capture before removal and
    adopt the same slot after the new unit becomes player-controlled.
    """
    begin_call = b"call TT_BeginHeroReplacement("
    end_call = b"call TT_EndHeroReplacement("
    if (
        HERO_REPLACEMENT_BEGIN_MARKER in script
        or HERO_YDWE_REPLACEMENT_MARKER in script
    ):
        return script, {
            "begin": script.count(begin_call),
            "end": script.count(end_call),
            "ydwe": script.count(
                b"call TT_YDWEReplaceHeroBJNull("
            ),
        }

    begin_pattern = re.compile(
        rb"call\s+SaveInteger\([^\r\n]*?"
        rb"GetHeroStr\((udg_[A-Za-z0-9_]+),\s*false\)"
    )
    assign_pattern = re.compile(
        rb"^\s*set\s+(udg_[A-Za-z0-9_]+)\s*="
        rb"\s*LoadUnitHandle\("
    )
    created_assign_pattern = re.compile(
        rb"^\s*set\s+(udg_[A-Za-z0-9_]+)\s*="
        rb"\s*bj_lastCreatedUnit\s*$"
    )
    created_skin_assign_pattern = re.compile(
        rb"^\s*set\s+(udg_[A-Za-z0-9_]+)\s*=\s*"
        rb"GetLastCreatedUnit\(\)\s*$"
    )
    owner_pattern = re.compile(
        rb"call\s+SetUnitOwner\("
        rb"(udg_[A-Za-z0-9_]+),\s*Player\(0\),\s*true\)"
    )
    manual_copy_pattern = re.compile(
        rb"UnitAddItemByIdSwapped\(\s*GetItemTypeId\(\s*"
        rb"UnitItemInSlot\(\s*(udg_[A-Za-z0-9_]+)\s*,\s*\d+\s*\)"
        rb"\s*\)\s*,\s*(udg_[A-Za-z0-9_]+)\s*\)",
        re.IGNORECASE,
    )
    show_hidden_pattern = re.compile(
        rb"call\s+ShowUnit\(\s*(udg_[A-Za-z0-9_]+)\s*,"
        rb"\s*false\s*\)",
        re.IGNORECASE,
    )
    ydwe_replace_pattern = re.compile(
        rb"^([ \t]*)call\s+YDWEReplaceUnitBJNull\("
        rb"\s*(udg_[A-Za-z0-9_]*hero[A-Za-z0-9_]*)\s*,",
        re.IGNORECASE,
    )
    lines = script.splitlines(keepends=True)
    ydwe_lines: list[bytes] = []
    ydwe_count = 0
    for line in lines:
        match = ydwe_replace_pattern.search(line)
        if match is None:
            ydwe_lines.append(line)
            continue
        body = line.rstrip(b"\r\n")
        ending = line[len(body):]
        body = body.replace(
            b"YDWEReplaceUnitBJNull(",
            b"TT_YDWEReplaceHeroBJNull(",
            1,
        )
        if HERO_YDWE_REPLACEMENT_MARKER not in body:
            body += b" // " + HERO_YDWE_REPLACEMENT_MARKER
        ydwe_lines.append(body + ending)
        ydwe_count += 1
    lines = ydwe_lines

    output: list[bytes] = []
    begin_count = 0
    end_count = 0
    index = 0

    while index < len(lines):
        if not lines[index].startswith(b"function "):
            output.append(lines[index])
            index += 1
            continue
        end = index + 1
        while end < len(lines) and not lines[end].startswith(
            b"endfunction"
        ):
            end += 1
        if end >= len(lines):
            raise ValueError("unterminated JASS function")
        chunk = lines[index : end + 1]
        joined = b"".join(chunk)
        replacement_shape = (
            b"CreateNUnitsAtLoc(" in joined
            and b"UnitAddItemSwapped(" in joined
            and b"SetHeroLevelBJ(" in joined
            and b"RemoveUnit(udg_" in joined
        )
        manual_matches = list(manual_copy_pattern.finditer(joined))
        manual_sources = {
            match.group(1) for match in manual_matches
        }
        manual_targets = {
            match.group(2) for match in manual_matches
        }
        manual_copy_shape = (
            len(manual_matches) >= 2
            and len(manual_sources) == 1
            and len(manual_targets) == 1
        )
        mall_skin_shape = (
            b"DzAPI_Map_HasMallItem(" in joined
            and b"CreateNUnitsAtLoc(" in joined
            and b"ModifyHeroStat(bj_HEROSTAT_STR" in joined
            and b"UnitAddItemSwapped(" in joined
        )
        hidden_created_skin_shape = (
            b"CreateNUnitsAtLoc(" in joined
            and any(
                show_hidden_pattern.search(line) is not None
                for line in chunk
            )
            and any(
                created_skin_assign_pattern.search(
                    line.rstrip(b"\r\n")
                ) is not None
                for line in chunk
            )
        )
        if (
            not replacement_shape
            and not manual_copy_shape
            and not mall_skin_shape
            and not hidden_created_skin_shape
        ):
            output.extend(chunk)
            index = end + 1
            continue

        if hidden_created_skin_shape and not mall_skin_shape:
            show_positions = [
                position
                for position, line in enumerate(chunk)
                if show_hidden_pattern.search(line) is not None
            ]
            assignment_positions = [
                position
                for position, line in enumerate(chunk)
                if created_skin_assign_pattern.search(
                    line.rstrip(b"\r\n")
                ) is not None
            ]
            matched = None
            for show_position in show_positions:
                source = show_hidden_pattern.search(
                    chunk[show_position]
                ).group(1)
                assignment_position = next(
                    (
                        position
                        for position in assignment_positions
                        if position > show_position
                    ),
                    -1,
                )
                if assignment_position < 0:
                    continue
                target = created_skin_assign_pattern.search(
                    chunk[assignment_position].rstrip(b"\r\n")
                ).group(1)
                if any(
                    b"CreateNUnitsAtLoc(" in chunk[position]
                    for position in range(
                        show_position + 1,
                        assignment_position,
                    )
                ):
                    matched = (
                        show_position,
                        assignment_position,
                        source,
                        target,
                    )
                    break
            if matched is not None:
                show_position, assignment_position, source, target = matched
                for position, line in enumerate(chunk):
                    if position == show_position:
                        output.append(
                            b"    call TT_BeginHeroReplacement("
                            + source
                            + b") // "
                            + HERO_REPLACEMENT_BEGIN_MARKER
                            + b"\n"
                        )
                        begin_count += 1
                    output.append(line)
                    if position == assignment_position:
                        output.append(
                            b"    call TT_EndHeroReplacement("
                            + target
                            + b") // "
                            + HERO_REPLACEMENT_END_MARKER
                            + b"\n"
                        )
                        end_count += 1
                index = end + 1
                continue

        if mall_skin_shape:
            show_positions = [
                position
                for position, line in enumerate(chunk)
                if show_hidden_pattern.search(line) is not None
            ]
            assignment_positions = [
                position
                for position, line in enumerate(chunk)
                if created_assign_pattern.search(
                    line.rstrip(b"\r\n")
                ) is not None
            ]
            matched = None
            for show_position in show_positions:
                source = show_hidden_pattern.search(
                    chunk[show_position]
                ).group(1)
                assignment_position = next(
                    (
                        position
                        for position in assignment_positions
                        if position > show_position
                        and created_assign_pattern.search(
                            chunk[position].rstrip(b"\r\n")
                        ).group(1) == source
                    ),
                    -1,
                )
                if assignment_position >= 0:
                    matched = (show_position, assignment_position, source)
                    break
            if matched is not None:
                show_position, assignment_position, source = matched
                copy_positions = [
                    position
                    for position, line in enumerate(chunk)
                    if position > assignment_position
                    and b"UnitAddItemSwapped(" in line
                ]
                end_position = assignment_position
                if copy_positions:
                    end_position = next(
                        (
                            position
                            for position in range(
                                copy_positions[-1] + 1,
                                len(chunk),
                            )
                            if b"endloop" in chunk[position]
                        ),
                        copy_positions[-1],
                    )
                for position, line in enumerate(chunk):
                    if position == show_position:
                        output.append(
                            b"    call TT_BeginHeroReplacement("
                            + source
                            + b") // "
                            + HERO_REPLACEMENT_BEGIN_MARKER
                            + b"\n"
                        )
                        begin_count += 1
                    output.append(line)
                    if position == end_position:
                        output.append(
                            b"    call TT_EndHeroReplacement("
                            + source
                            + b") // "
                            + HERO_REPLACEMENT_END_MARKER
                            + b"\n"
                        )
                        end_count += 1
                index = end + 1
                continue

        if manual_copy_shape:
            source = next(iter(manual_sources))
            target = next(iter(manual_targets))
            copy_positions = [
                position
                for position, line in enumerate(chunk)
                if manual_copy_pattern.search(line) is not None
            ]
            first_copy = copy_positions[0]
            last_copy = copy_positions[-1]
            for position, line in enumerate(chunk):
                if position == first_copy:
                    output.append(
                        b"    call TT_BeginHeroReplacement("
                        + source
                        + b") // "
                        + HERO_REPLACEMENT_BEGIN_MARKER
                        + b"\n"
                    )
                    begin_count += 1
                output.append(line)
                if position == last_copy:
                    output.append(
                        b"    call TT_EndHeroReplacement("
                        + target
                        + b") // "
                        + HERO_REPLACEMENT_END_MARKER
                        + b"\n"
                    )
                    end_count += 1
            index = end + 1
            continue

        begin_positions = [
            position
            for position, line in enumerate(chunk)
            if begin_pattern.search(line) is not None
        ]
        replacements: dict[int, tuple[bytes, int]] = {}
        for position in begin_positions:
            active_hero = begin_pattern.search(
                chunk[position]
            ).group(1)
            next_begin = next(
                (
                    candidate
                    for candidate in begin_positions
                    if candidate > position
                ),
                len(chunk),
            )
            assigned = False
            owner_position = -1
            for candidate in range(position + 1, next_begin):
                line = chunk[candidate]
                assignment = assign_pattern.search(line)
                if (
                    assignment is not None
                    and assignment.group(1) == active_hero
                ):
                    assigned = True
                owner = owner_pattern.search(line)
                if (
                    assigned
                    and owner is not None
                    and owner.group(1) == active_hero
                ):
                    owner_position = candidate
                    break
            if owner_position >= 0:
                replacements[position] = (
                    active_hero,
                    owner_position,
                )

        end_positions = {
            owner_position: hero
            for hero, owner_position in replacements.values()
        }
        for position, line in enumerate(chunk):
            if position in replacements:
                active_hero = replacements[position][0]
                output.append(
                    b"    call TT_BeginHeroReplacement("
                    + active_hero
                    + b") // "
                    + HERO_REPLACEMENT_BEGIN_MARKER
                    + b"\n"
                )
                begin_count += 1
            output.append(line)
            if position in end_positions:
                active_hero = end_positions[position]
                output.append(
                    b"    call TT_EndHeroReplacement("
                    + active_hero
                    + b") // "
                    + HERO_REPLACEMENT_END_MARKER
                    + b"\n"
                )
                end_count += 1
        index = end + 1

    if begin_count != end_count:
        raise ValueError(
            "hero replacement patch mismatch: %d begin, %d end"
            % (begin_count, end_count)
        )
    return b"".join(output), {
        "begin": begin_count,
        "end": end_count,
        "ydwe": ydwe_count,
    }


def _render_script(
    work: Path,
    level_cap: int,
    breakthrough_buff_id: str,
    melee_hero_talents: bool,
    talent_tree: str,
    item_synthesis: bool = False,
    standard_item_names: dict[str, str] | None = None,
    workshop_id_map: dict[str, str] | None = None,
    backpack_base_id: str = TALENT.BACKPACK_ID_BASE,
    agility_backpack_base_id: str = TALENT.AGILITY_BACKPACK_ID_BASE,
    tree_switch_commands: bool = False,
    agility_talent_tree: bool | None = None,
    warglaive_talent_sync: bool | None = None,
) -> Path:
    if agility_talent_tree is None:
        agility_talent_tree = tree_switch_commands
    agility_talent_tree = bool(agility_talent_tree)
    tree_switch_commands = bool(tree_switch_commands or agility_talent_tree)
    if warglaive_talent_sync is None:
        warglaive_talent_sync = agility_talent_tree
    warglaive_talent_sync = bool(warglaive_talent_sync)
    backpack_suffix = (
        ""
        if backpack_base_id == TALENT.BACKPACK_ID_BASE
        else "-bag" + backpack_base_id
    )
    agility_backpack_suffix = (
        ""
        if agility_backpack_base_id
        == TALENT.AGILITY_BACKPACK_ID_BASE
        else "-agbag" + agility_backpack_base_id
    )
    switch_suffix = "-tree-switch" if tree_switch_commands else ""
    sync_suffix = "-wgl-sync" if warglaive_talent_sync else ""
    agility_version_suffix = "-agility-v2"
    target = work / "scripts" / (
        "level-%d-%s-syn%d-%s%s%s%s%s%s"
        % (
            level_cap,
            talent_tree,
            1 if item_synthesis else 0,
            _workshop_signature(workshop_id_map),
            backpack_suffix,
            agility_backpack_suffix,
            switch_suffix,
            sync_suffix,
            agility_version_suffix,
        )
    )
    if target.is_dir():
        return target
    shutil.copytree(TALENT.TALENT_SCRIPT, target)
    _patch_talent_script_id(target, breakthrough_buff_id)
    _patch_backpack_script_base(
        target,
        backpack_base_id,
        agility_backpack_base_id,
    )
    functions_path = target / "f.j"
    functions_text = functions_path.read_text(encoding="utf-8")
    sync_stub = (
        "function TT_NotifyWarglaiveTreeChanged takes unit u returns nothing\n"
        "endfunction"
    )
    if functions_text.count(sync_stub) != 1:
        raise ValueError(
            "talent Warglaive sync hook anchor is not unique"
        )
    if warglaive_talent_sync:
        functions_text = functions_text.replace(
            sync_stub,
            "function TT_NotifyWarglaiveTreeChanged takes unit u returns nothing\n"
            "    call WGL_ScheduleSync(u)\n"
            "endfunction",
            1,
        )
    functions_path.write_text(
        functions_text,
        encoding="utf-8",
        newline="\n",
    )
    globals_path = target / "g.j"
    text = globals_path.read_text(encoding="utf-8")
    updated, count = re.subn(
        r"(?m)^integer TT_MAX_LEVEL = \d+$",
        "integer TT_MAX_LEVEL = %d" % level_cap,
        text,
    )
    if count != 1:
        raise ValueError("talent global TT_MAX_LEVEL anchor is not unique")
    updated, count = re.subn(
        r"(?m)^boolean TT_MELEE_HERO_TALENTS = (?:true|false)$",
        "boolean TT_MELEE_HERO_TALENTS = "
        + ("true" if melee_hero_talents else "false"),
        updated,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_MELEE_HERO_TALENTS anchor is not unique"
        )
    artifact_contract = (
        talent_tree == TALENT_TREE_SEALED_ARTIFACT_CONTRACT
    )
    updated, count = re.subn(
        r"(?m)^boolean TT_ARTIFACT_CONTRACT = (?:true|false)$",
        "boolean TT_ARTIFACT_CONTRACT = "
        + ("true" if artifact_contract else "false"),
        updated,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_ARTIFACT_CONTRACT anchor is not unique"
        )
    updated, count = re.subn(
        r"(?m)^boolean TT_TREE_SWITCH_COMMANDS = (?:true|false)$",
        "boolean TT_TREE_SWITCH_COMMANDS = "
        + ("true" if tree_switch_commands else "false"),
        updated,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_TREE_SWITCH_COMMANDS anchor is not unique"
        )
    updated, count = re.subn(
        r"(?m)^boolean TT_AGILITY_TALENT_TREE = (?:true|false)$",
        "boolean TT_AGILITY_TALENT_TREE = "
        + ("true" if agility_talent_tree else "false"),
        updated,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_AGILITY_TALENT_TREE anchor is not unique"
        )
    updated, count = re.subn(
        r"(?m)^boolean TT_AGILITY_TALENT_DEFAULT = (?:true|false)$",
        "boolean TT_AGILITY_TALENT_DEFAULT = "
        + ("true" if agility_talent_tree else "false"),
        updated,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_AGILITY_TALENT_DEFAULT anchor is not unique"
        )
    globals_path.write_text(updated, encoding="utf-8", newline="\n")
    SYNTHESIS.patch_talent_script(
        target,
        enabled=item_synthesis,
        recipes=SYNTHESIS.load_recipes() if item_synthesis else None,
    )
    _patch_workshop_script_ids(
        target,
        workshop_id_map if item_synthesis else None,
    )
    return target


def _render_chapter_script(
    work: Path,
    level_cap: int,
    chapter_index: int,
    breakthrough_buff_id: str,
    melee_hero_talents: bool,
    talent_tree: str,
    item_synthesis: bool = False,
    standard_item_names: dict[str, str] | None = None,
    workshop_id_map: dict[str, str] | None = None,
    backpack_base_id: str = TALENT.BACKPACK_ID_BASE,
    agility_backpack_base_id: str = TALENT.AGILITY_BACKPACK_ID_BASE,
    tree_switch_commands: bool = False,
    agility_talent_tree: bool | None = None,
    warglaive_talent_sync: bool | None = None,
) -> Path:
    if agility_talent_tree is None:
        agility_talent_tree = tree_switch_commands
    agility_talent_tree = bool(agility_talent_tree)
    tree_switch_commands = bool(tree_switch_commands or agility_talent_tree)
    if warglaive_talent_sync is None:
        warglaive_talent_sync = agility_talent_tree
    warglaive_talent_sync = bool(warglaive_talent_sync)
    backpack_suffix = (
        ""
        if backpack_base_id == TALENT.BACKPACK_ID_BASE
        else "-bag" + backpack_base_id
    )
    agility_backpack_suffix = (
        ""
        if agility_backpack_base_id
        == TALENT.AGILITY_BACKPACK_ID_BASE
        else "-agbag" + agility_backpack_base_id
    )
    switch_suffix = "-tree-switch" if tree_switch_commands else ""
    sync_suffix = "-wgl-sync" if warglaive_talent_sync else ""
    agility_version_suffix = "-agility-v2"
    target = work / "scripts" / (
        "chapter-%02d-%s-syn%d-%s%s%s%s%s%s"
        % (
            chapter_index,
            talent_tree,
            1 if item_synthesis else 0,
            _workshop_signature(workshop_id_map),
            backpack_suffix,
            agility_backpack_suffix,
            switch_suffix,
            sync_suffix,
            agility_version_suffix,
        )
    )
    if target.is_dir():
        return target
    shutil.copytree(
        _render_script(
            work,
            level_cap,
            breakthrough_buff_id,
            melee_hero_talents,
            talent_tree,
            item_synthesis,
            standard_item_names,
            workshop_id_map,
            backpack_base_id,
            agility_backpack_base_id,
            tree_switch_commands,
            agility_talent_tree,
            warglaive_talent_sync,
        ),
        target,
    )
    globals_path = target / "g.j"
    text = globals_path.read_text(encoding="utf-8")
    updated, count = re.subn(
        r"(?m)^integer TT_CAMPAIGN_CHAPTER = \d+$",
        "integer TT_CAMPAIGN_CHAPTER = %d" % chapter_index,
        text,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_CAMPAIGN_CHAPTER anchor is not unique"
        )
    globals_path.write_text(updated, encoding="utf-8", newline="\n")
    return target


def prepare_bundle(
    source: Path,
    work: Path,
    chapters: list[str] | None = None,
    melee_hero_talents: bool = False,
    talent_tree: str = TALENT_TREE_CLASSIC,
    item_synthesis: bool | None = None,
    target_client: str = "reforged",
    workshop_id_preferences: dict[str, str] | None = None,
    lua_native_frost_nova: bool = False,
    agility_talent_tree: bool | None = None,
    warglaive_talent_sync: bool | None = None,
    agility_backpack_base_id: str | None = None,
    dynamic_ids: bool = True,
) -> TalentBundle:
    if talent_tree not in TALENT_TREE_CHOICES:
        raise ValueError(
            "unknown talent tree: " + str(talent_tree)
        )
    artifact_contract = (
        talent_tree == TALENT_TREE_SEALED_ARTIFACT_CONTRACT
    )
    if agility_talent_tree is None:
        agility_talent_tree = _is_lost_temple_map(source)
    agility_talent_tree = bool(agility_talent_tree)
    tree_switch_commands = agility_talent_tree
    if warglaive_talent_sync is None:
        warglaive_talent_sync = (
            agility_talent_tree and _is_lost_temple_map(source)
        )
    warglaive_talent_sync = bool(warglaive_talent_sync)
    if item_synthesis is None:
        item_synthesis = True
    standard_item_names = (
        SYNTHESIS.load_standard_item_names(target_client)
        if item_synthesis
        else None
    )
    work.mkdir(parents=True, exist_ok=True)
    if source.suffix.lower() == ".w3n":
        expected_chapters = (
            _chapter_script_order(list(chapters))
            if chapters is not None
            else _campaign_chapters(source)
        )
        existing, levels = _scan_campaign(source)
        missing = set(expected_chapters) - set(levels)
        if missing:
            raise ValueError(
                "talent chapter scan is missing: "
                + ", ".join(sorted(missing))
            )
        levels = {
            name: levels[name]
            for name in expected_chapters
        }
        campaign_level_cap = max(levels.values())
        levels = {
            name: campaign_level_cap
            for name in expected_chapters
        }
    else:
        chapter_name = source.name
        existing, level_cap = _read_chapter(source)
        levels = {chapter_name: level_cap}

    backpack_base_id = _choose_backpack_base_id(existing)
    agility_occupied = set(existing) | {
        TALENT.backpack_pool_id(index, backpack_base_id)
        for index in range(TALENT.HERO_POOL_SIZE)
    }
    if agility_talent_tree:
        if agility_backpack_base_id is None:
            agility_backpack_base_id = (
                _choose_agility_backpack_base_id(agility_occupied)
            )
        elif any(
            TALENT.agility_backpack_pool_id(index, agility_backpack_base_id)
            in agility_occupied
            for index in range(TALENT.HERO_POOL_SIZE)
        ):
            raise ValueError(
                "agility backpack ID range is already occupied: "
                + agility_backpack_base_id
            )
    else:
        agility_backpack_base_id = TALENT.AGILITY_BACKPACK_ID_BASE
    breakthrough_buff_id = _choose_breakthrough_buff_id(existing)
    inciting_aura_buff_id = TALENT.INCITING_AURA_BUFF_ID
    excellent_inciting_aura_buff_id = (
        TALENT.EXCELLENT_INCITING_AURA_BUFF_ID
    )
    if artifact_contract:
        inciting_aura_buff_id = _choose_free_buff_id(
            existing,
            TALENT.INCITING_AURA_BUFF_ID,
            {
                breakthrough_buff_id,
                TALENT.INCITING_SUMMON_BUFF_ID,
            },
        )
        excellent_inciting_aura_buff_id = _choose_free_buff_id(
            existing,
            TALENT.EXCELLENT_INCITING_AURA_BUFF_ID,
            {
                breakthrough_buff_id,
                inciting_aura_buff_id,
                TALENT.INCITING_SUMMON_BUFF_ID,
            },
        )
    generated_abilities, generated_items, generated_buffs = (
        _generated_ids(
            breakthrough_buff_id,
            melee_hero_talents,
            artifact_contract,
            inciting_aura_buff_id,
            excellent_inciting_aura_buff_id,
            item_synthesis,
            backpack_base_id,
            agility_talent_tree,
            agility_backpack_base_id,
        )
    )
    generated = (
        generated_abilities | generated_items | generated_buffs
    )
    workshop_defaults = (
        SYNTHESIS.workshop_default_ids()
        if item_synthesis
        else set()
    )
    non_workshop_ids = generated - workshop_defaults
    workshop_id_map = (
        SYNTHESIS.resolve_workshop_id_map(
            workshop_id_preferences,
            set(existing) | non_workshop_ids,
        )
        if item_synthesis
        else {}
    )
    mapped_generated = {
        workshop_id_map.get(ident, ident)
        for ident in generated
    }
    collisions = sorted(
        mapped_generated & existing
    )
    generated_id_map = _generated_id_mapping(
        collisions,
        set(existing) | mapped_generated | set(workshop_id_map.values()),
        dynamic_ids,
    )

    ability_object = work / "talent.w3a"
    item_object = work / "talent.w3t"
    buff_object = work / "talent.w3h"
    unit_object = (
        work / "talent.w3u"
        if item_synthesis
        else None
    )
    TALENT.write_talent_objects(
        ability_object,
        item_object,
        buff_object,
        breakthrough_buff_id,
        melee_hero_talents,
        artifact_contract,
        inciting_aura_buff_id,
        excellent_inciting_aura_buff_id,
        item_synthesis,
        unit_path=unit_object,
        standard_item_names=standard_item_names,
        backpack_base_id=backpack_base_id,
        agility_backpack_base_id=agility_backpack_base_id,
        native_frost_nova=lua_native_frost_nova,
        agility_talent_tree=agility_talent_tree,
    )
    if item_synthesis:
        for path, ext in (
            (ability_object, "w3a"),
            (item_object, "w3t"),
            (buff_object, "w3h"),
            (unit_object, "w3u"),
        ):
            SYNTHESIS.remap_object_file(
                path,
                ext,
                workshop_id_map,
            )
            GENERATED.remap_object_file(
                path,
                ext,
                generated_id_map,
            )
    unique_levels = sorted(set(levels.values()))
    scripts = {
        level_cap: _render_script(
            work,
            level_cap,
            breakthrough_buff_id,
            melee_hero_talents,
            talent_tree,
            item_synthesis,
            standard_item_names,
            workshop_id_map,
            backpack_base_id,
            agility_backpack_base_id,
            tree_switch_commands,
            agility_talent_tree,
            warglaive_talent_sync,
        )
        for level_cap in unique_levels
    }
    chapter_scripts: dict[str, Path] = {}
    if source.suffix.lower() == ".w3n":
        chapter_scripts = {
            chapter: _render_chapter_script(
                work,
                levels[chapter],
                index,
                breakthrough_buff_id,
                melee_hero_talents,
                talent_tree,
                item_synthesis,
                standard_item_names,
                workshop_id_map,
                backpack_base_id,
                agility_backpack_base_id,
                tree_switch_commands,
                agility_talent_tree,
                warglaive_talent_sync,
            )
            for index, chapter in enumerate(expected_chapters, 1)
        }
    if generated_id_map:
        for script_dir in {
            *scripts.values(),
            *chapter_scripts.values(),
        }:
            GENERATED.remap_script_tree(
                script_dir,
                generated_id_map,
            )
    return TalentBundle(
        ability_object=ability_object,
        item_object=item_object,
        buff_object=buff_object,
        breakthrough_buff_id=breakthrough_buff_id,
        melee_hero_talents=melee_hero_talents,
        talent_tree=talent_tree,
        tree_switch_commands=tree_switch_commands,
        agility_talent_tree=agility_talent_tree,
        warglaive_talent_sync=warglaive_talent_sync,
        item_synthesis=item_synthesis,
        source_script_dir=TALENT.TALENT_SCRIPT,
        chapter_levels=levels,
        scripts=scripts,
        chapter_scripts=chapter_scripts,
        unit_object=unit_object,
        workshop_id_map=workshop_id_map,
        generated_id_map=generated_id_map,
        backpack_base_id=backpack_base_id,
        agility_backpack_base_id=agility_backpack_base_id,
    )


def _entries(data: bytes, with_levels: bool) -> dict[str, tuple[str, object]]:
    _version, entries, consumed = DOBJ.read_objects_bytes(
        data,
        with_levels,
        fname="talent objects",
        with_end=True,
    )
    if consumed != len(data):
        raise ValueError("talent object data has trailing bytes")
    return {
        new.replace("\0", ""): (old.replace("\0", ""), mods)
        for _table, old, new, mods in entries
        if new.replace("\0", "")
    }


def _duplicate_object_ids(data: bytes, with_levels: bool) -> dict[str, int]:
    _version, entries, consumed = DOBJ.read_objects_bytes(
        data,
        with_levels,
        fname="talent objects",
        with_end=True,
    )
    if consumed != len(data):
        raise ValueError("talent object data has trailing bytes")
    counts: dict[str, int] = {}
    for _table, _old, new, _mods in entries:
        ident = new.replace("\0", "")
        if ident:
            counts[ident] = counts.get(ident, 0) + 1
    return {
        ident: count
        for ident, count in counts.items()
        if count > 1
    }


def _field_map(mods: object) -> dict[object, object]:
    fields: dict[object, object] = {}
    for mod in mods:
        value = (
            mod[4].decode("utf-8", "replace")
            if isinstance(mod[4], bytes)
            else mod[4]
        )
        fields[mod[0]] = value
        fields[(mod[0], mod[2])] = value
    return fields


def _verify_script(
    script: bytes,
    level_cap: int,
    label: str,
    script_type: str,
    melee_hero_talents: bool,
    talent_tree: str = TALENT_TREE_CLASSIC,
    item_synthesis: bool = False,
    backpack_base_id: str = TALENT.BACKPACK_ID_BASE,
    tree_switch_commands: bool = False,
    agility_talent_tree: bool | None = None,
    warglaive_talent_sync: bool = False,
    agility_backpack_base_id: str = TALENT.AGILITY_BACKPACK_ID_BASE,
) -> None:
    if agility_talent_tree is None:
        agility_talent_tree = tree_switch_commands
    agility_talent_tree = bool(agility_talent_tree)
    tree_switch_commands = bool(tree_switch_commands or agility_talent_tree)
    text = script.decode("utf-8", "replace")
    backpack_end_id = _backpack_end_id(backpack_base_id)
    if script_type == "lua":
        backpack_base_token = str(
            int.from_bytes(backpack_base_id.encode("ascii"), "big")
        )
        backpack_end_token = str(
            int.from_bytes(backpack_end_id.encode("ascii"), "big")
        )
    else:
        backpack_base_token = "'" + backpack_base_id + "'"
        backpack_end_token = "'" + backpack_end_id + "'"
    if (
        backpack_base_token not in text
        or backpack_end_token not in text
    ):
        raise ValueError(
            "%s has the wrong universal talent backpack IDs (%s..%s)"
            % (label, backpack_base_id, backpack_end_id)
        )
    if agility_talent_tree:
        agility_backpack_end_id = _backpack_end_id(
            agility_backpack_base_id
        )
        for ident in (
            agility_backpack_base_id,
            agility_backpack_end_id,
        ):
            token = (
                str(int.from_bytes(ident.encode("ascii"), "big"))
                if script_type == "lua"
                else "'" + ident + "'"
            )
            if token not in text:
                raise ValueError(
                    "%s has the wrong agility talent backpack IDs"
                    % label
                )
    if not re.search(
        r"\bTT_MAX_LEVEL\s*=\s*%d\b" % level_cap,
        text,
    ):
        raise ValueError(
            "%s has the wrong universal talent level cap" % label
        )
    for marker in (
        "TT_SavedBackpackIndex",
        "TT_HasInventoryAbility",
        "TT_IsTalentHero",
        "TT_EnsureBackpack",
        "BACKPACK_FALLBACK",
        "TT_GrantEarnedPoints",
        "TT_ClearTalentMilestones",
        "TT_ResetTalents",
        "TT_OnTalentRetrainUse",
        "TT_TALENT_RETRAIN_ITEM_ID",
        "event=TALENT_RETRAIN_USE",
        "TT_RegisterHeroCore",
        "TT_EnsureHeroNow",
        "TT_ScanSelectedHeroes",
        "TT_OnSelected",
        "EVENT_PLAYER_UNIT_SELECTED",
        "TT_EligiblePointCount",
        "TT_TrimMilestonesToCount",
        "TT_ValidateTalentPoints",
        "TT_NotifyTalentDeficit",
        "TT_NotifyTalentExcess",
        "TT_HeroDisplayName",
        " 获得 ",
        "TT_CaptureTalentState",
        "TT_ActualSelectionText",
        "TT_RestoreTalentState",
        "TT_PreserveTalentNodes",
        "TT_TierSlot",
        "TT_TierNodeCode",
        "TT_AttributeTalentLevel",
        "TT_ApplyTalentSelectionImmediate",
        "TT_IsTalentNodeAbilityId",
        "TT_SyncArtifactForUnit",
        "TT_SyncAttributeTalents",
        "TT_SyncTalentChildren",
        "TT_SyncTalentPassive",
        "TT_PlayerHasSummonSeal",
        "TT_ApplySummonSeal",
        "TT_OnSummonSealEnter",
        "TriggerRegisterEnterRectSimple",
        "T216",
        "T217",
        "TT_PrimaryAttributeCode",
        "TT_SyncContractAttributeTalents",
        "TT_SealedArtifactForPrimary",
        "TT_GrantIncitingTotem",
        "I10B",
        "T482",
        "T210",
        "T211",
        "T212",
        "T213",
        "T214",
        "T215",
        "T250",
        "T253",
        "T254",
        "T259",
        "TT_SyncTalentPassive(u, 'T213', immortal)",
        "TT_SyncTalentPassive(u, 'T214', immortal)",
        "TT_SyncTalentPassive(u, 'T215', spellCritical)",
        "TT_ApplyCleaveTalent",
        "TT_ApplyBreakthroughTalent",
        "TT_ApplyIncinerateTalent",
        "TT_ExplodeIncinerateTalent",
        "TT_OnAnyUnitDeath",
        "InitHashtable",
        '"talentstats"',
        "event=TALENT_ATTACK",
        "event=BREAKTHROUGH_STOMP",
        "event=INCINERATE_HIT",
        "event=INCINERATE_EXPLODE",
        "event=INCINERATE_EXPLODE_HIT",
        "event=TALENT_STATS",
        "event=TALENT_DAMAGE_EVENT",
        "TT_EarnedTalentPoints",
        "TT_TALENT_MASTER_LEVEL",
        "TT_AWARDED_MASK",
        "TT_UNSPENT_POINTS",
        "TT_SELECTED_TIER_COUNT",
        "TT_HideFifthTierAbilities",
        "TT_HideSelectedTalentAbilities",
        "TT_IsAwarded",
        "TT_CampaignNormalizeUnitForStore",
        "TT_CampaignCaptureTalentForStore",
        "TT_CampaignStoreTalentSnapshot",
        "TT_CampaignRestoreTalentSnapshot",
        "TT_OnTalentUiRebuildTimer",
        "TT_ScheduleTalentUiRebuild",
        "TT_BeginHeroReplacement",
        "TT_EndHeroReplacement",
        "TT_REPLACEMENT_WAS_SELECTED",
        "TT_CaptureReplacementItems",
        "TT_RestoreReplacementItems",
        "TT_RestoreReplacementEquipment",
        "TT_RestoreReplacementBag",
        "TT_RemoveForeignTalentBackpacks",
        "TT_YDWEReplaceHeroBJNull",
        "TT_FlushDeferredHeroReplacement",
        "TT_CampaignAuditStore",
        "TT_CampaignAuditAbilities",
        "TT_CampaignAuditRestoreProbe",
        "TT_CampaignAuditSave",
        "TT_CAMPAIGN_STORE_RESULT",
        "TT_CAMPAIGN_SAVE_RESULT",
        "CAMPAIGN_STORE_AUDIT",
        "CAMPAIGN_STORE_ABILITY",
        "CAMPAIGN_RESTORE_PROBE",
        "CAMPAIGN_CACHE_SAVE",
        "CAMPAIGN_SAVE_RECHECK",
        "CAMPAIGN_EXPECTED_CHECK",
        "CAMPAIGN_STORE_ITEM",
        "CAMPAIGN_NATIVE_NORMALIZE",
        "CAMPAIGN_PRESTORE_TALENT_CAPTURED",
        "CAMPAIGN_TALENT_SNAPSHOT_STORE",
        "CAMPAIGN_TALENT_SNAPSHOT_RESTORE",
        "CAMPAIGN_TALENT_SNAPSHOT_MISSING",
        "TALENT_UI_REFRESH",
        "HERO_REPLACEMENT_BEGIN",
        "HERO_REPLACEMENT_DEFER_INIT",
        "HERO_REPLACEMENT_END",
        "HERO_REPLACEMENT_EXT_CAPTURE",
        "HERO_REPLACEMENT_EXT_RESTORE",
        "HERO_REPLACEMENT_EXT_FAIL",
        "HERO_REPLACEMENT_SKIP_SAME_TYPE",
        "HERO_REPLACEMENT_WAIT_BACKPACK",
        "TT_RegisteredHeroIndex",
        "TT_MarkStartReady",
        "TT_OnPointTimer",
        "TT_CAMPAIGN_CHAPTER",
        "START_READY",
        "POINT_ITEM_ISSUED",
        "POINT_GRANT_COMMITTED",
        "POINT_LEVEL_WAIT",
        "TALENT_POINTS_BALANCE",
        "TALENT_SELECTED_ABILITY_HIDDEN",
        "POINT_GRANT_BLOCKED",
        "UnitUseItem(u, it)",
        "HERO_WAIT_BACKPACK",
        "POINT_RECONCILE_EXCESS",
        "POINT_RECONCILE_DEFICIT",
        "POINT_RECONCILE_OK",
        "TALENT_INFER_AWARDED",
        "PANEL_ABILITY",
        "TT_LogFlush",
        "PreloadGenEnd",
        "TT_LOG_FILE",
        "talentlog",
        "TT_Init",
        "BlzResetUnitTalents",
        "talentreset",
        "EVENT_PLAYER_HERO_REVIVE_FINISH",
        "EVENT_PLAYER_HERO_SKILL",
        "TriggerRegisterPlayerChatEvent",
    ):
        if marker not in text:
            raise ValueError(
                "%s is missing universal talent marker %s"
                % (label, marker)
            )
    if "TT_ARTIFACT_CONTRACT" in text:
        for marker in (
            "TT_OnArtifactUnsealUse",
            "TT_SealedArtifactFor",
            "TT_FullArtifactFor",
            "TT_IsArtifactItem",
            "TT_IsUnsealItem",
            "TT_FindSingleSealedArtifact",
        ):
            if marker not in text:
                raise ValueError(
                    "%s is missing universal talent marker %s"
                    % (label, marker)
                )
    for forbidden in (
        "set highest = master",
        "set target = master",
        "TT_TalentAbilityId(100 + tier * 3 +",
        "call TT_CampaignStore(",
        "call TT_CampaignRestore(",
        "function TT_CampaignStore takes",
        "function TT_CampaignRestore takes",
        "TT_CAMPAIGN_STATE_PENDING",
        "TT_CAMPAIGN_RESTORE_UNITS",
        "TT_RESTORE_TABLE",
        '"ALAS_TALENT",',
        "CAMPAIGN_FALLBACK_RESTORE",
        "TT_RevealSelectedTalentAbilities",
        "TALENT_SELECTED_ABILITY_VISIBLE",
    ):
        if forbidden in text:
            raise ValueError(
                "%s still contains forbidden legacy marker %s"
                % (label, forbidden)
            )
    if melee_hero_talents:
        for marker in (
            "TT_IsDemonHunter",
            "TT_DemonHunterNodeCode",
            "TT_UnitTalentId",
            "TT_DemonHunterOnManaBurnCast",
            "TT_DemonHunterOnManaBurnEffect",
            "DH_IMMOLATION_SYNC",
            "GetUnitAbilityLevel(u, 'BEim')",
            "TT_DemonHunterSync",
            "TT_DemonHunterOnOrder",
            "TT_PreserveTalentNodes",
            "TALENT_MASTER_RAISE",
        ):
            if marker not in text:
                raise ValueError(
                    "%s is missing demon hunter marker %s"
                    % (label, marker)
                )
    flag_true = (
        "TT_MELEE_HERO_TALENTS = true"
        if script_type == "lua"
        else "boolean TT_MELEE_HERO_TALENTS = true"
    )
    flag_false = (
        "TT_MELEE_HERO_TALENTS = false"
        if script_type == "lua"
        else "boolean TT_MELEE_HERO_TALENTS = false"
    )
    if melee_hero_talents and flag_true not in text:
        raise ValueError(
            "%s did not enable melee hero talents" % label
        )
    if not melee_hero_talents and flag_false not in text:
        raise ValueError(
            "%s did not disable melee hero talents" % label
        )
    switch_flag_true = (
        "TT_TREE_SWITCH_COMMANDS = true"
        if script_type == "lua"
        else "boolean TT_TREE_SWITCH_COMMANDS = true"
    )
    switch_flag_false = (
        "TT_TREE_SWITCH_COMMANDS = false"
        if script_type == "lua"
        else "boolean TT_TREE_SWITCH_COMMANDS = false"
    )
    if tree_switch_commands:
        if switch_flag_true not in text:
            raise ValueError(
                "%s did not enable tree switch commands" % label
            )
        for marker in (
            '"-talent use common"',
            '"-talent use illidan"',
            '"-talent use agility"',
            '"-talent config"',
            "function TT_SwitchTalentTree",
            "function TT_SwitchSelectedTalentTree",
            "function TT_ShowTalentSwitchDialog",
            "function TT_OnTalentSwitchDialog",
            "TT_AgilityTalentId",
            "TT_UnitUsesDemonHunterTree",
            "event=TALENT_TREE_SWITCH_START",
            "event=TALENT_TREE_SWITCH_FINISH",
        ):
            if marker not in text:
                raise ValueError(
                    "%s is missing tree switch marker %s"
                    % (label, marker)
                )
    elif switch_flag_false not in text:
        raise ValueError(
            "%s did not disable tree switch commands" % label
        )
    agility_flag_true = (
        "TT_AGILITY_TALENT_TREE = true"
        if script_type == "lua"
        else "boolean TT_AGILITY_TALENT_TREE = true"
    )
    agility_flag_false = (
        "TT_AGILITY_TALENT_TREE = false"
        if script_type == "lua"
        else "boolean TT_AGILITY_TALENT_TREE = false"
    )
    if agility_talent_tree:
        if agility_flag_true not in text:
            raise ValueError(
                "%s did not enable the agility talent tree" % label
            )
        agility_default_true = "TT_AGILITY_TALENT_DEFAULT = true"
        if agility_default_true not in text:
            raise ValueError(
                "%s did not make agility the default talent tree" % label
            )
        if warglaive_talent_sync and "call WGL_ScheduleSync(u)" not in text:
            raise ValueError(
                "%s did not wire Warglaive talent synchronization"
                % label
            )
        for marker in (
            "TT_TREE_KIND_AGILITY",
            "TT_CAMPAIGN_SNAPSHOT_SECTION",
            ":tree",
        ):
            if marker not in text:
                raise ValueError(
                    "%s is missing agility tree state marker %s"
                    % (label, marker)
                )
    elif agility_flag_false not in text:
        raise ValueError(
            "%s did not disable the agility talent tree" % label
        )
    elif "TT_AGILITY_TALENT_DEFAULT = false" not in text:
        raise ValueError(
            "%s did not disable the default agility talent tree" % label
        )
    artifact_flag_true = (
        "TT_ARTIFACT_CONTRACT = true"
        if script_type == "lua"
        else "boolean TT_ARTIFACT_CONTRACT = true"
    )
    artifact_flag_false = (
        "TT_ARTIFACT_CONTRACT = false"
        if script_type == "lua"
        else "boolean TT_ARTIFACT_CONTRACT = false"
    )
    artifact_contract = (
        talent_tree == TALENT_TREE_SEALED_ARTIFACT_CONTRACT
    )
    if artifact_contract and artifact_flag_true not in text:
        raise ValueError(
            "%s did not enable the sealed artifact contract" % label
        )
    if (
        not artifact_contract
        and "TT_ARTIFACT_CONTRACT" in text
        and artifact_flag_false not in text
    ):
        raise ValueError(
            "%s did not keep the classic talent tree" % label
        )
    for forbidden in (
        "damage * 0.85",
        "damage * 0.60",
        "TALENT_SPELL_CRIT",
        "GetEventDamage() * 1.50",
    ):
        if forbidden in text:
            raise ValueError(
                "%s still contains obsolete scripted talent effect %s"
                % (label, forbidden)
            )
    if script_type == "jass":
        for marker in (
            "attackDamage * 0.20",
            "return 350.0",
            "return 90",
            "I2R(stacks * 6)",
            "set damage = 120.0",
        ):
            if marker not in text:
                raise ValueError(
                    "%s is missing fixed talent marker %s"
                    % (label, marker)
                )
    if script_type == "lua":
        markers = (
            "TT_RegisterHeroCore(u, false)",
            "TT_RegisterHeroCore(u, true)",
            "if (not TT_EnsureBackpack(u, heroIndex)) then",
            "GetPlayerController(p) == MAP_CONTROL_USER",
            "TT_EnsureHeroNow(u)",
            "TT_StartPointTimer()",
            "UnitRemoveAbility(u, talentId)",
            "GroupEnumUnitsSelected(g, p, nil)",
        )
    else:
        markers = (
            "return TT_RegisterHeroCore(u, false)",
            "TT_RegisterHeroCore(u, true)",
            "if not TT_EnsureBackpack(u, heroIndex) then",
            "GetPlayerController(p) == MAP_CONTROL_USER",
            "call TT_EnsureHeroNow(u)",
            "call TT_StartPointTimer()",
            "call UnitRemoveAbility(u, talentId)",
            "call GroupEnumUnitsSelected(g, p, null)",
        )
    for marker in markers:
        if marker not in text:
            raise ValueError(
                "%s is missing %s talent marker %s"
                % (label, script_type.upper(), marker)
            )
    if item_synthesis:
        for marker in (
            "boolean TT_ITEM_SYNTHESIS = true",
            "function SYN_LoadRecipeData",
            "function SYN_TryCraft",
            "EVENT_PLAYER_UNIT_USE_ITEM",
            "set SYN_RECIPE_COUNT =",
            "SYN_MSG_NO_MATCH",
        ):
            if marker not in text:
                raise ValueError(
                    "%s is missing synthesis marker %s"
                    % (label, marker)
                )
    elif "boolean TT_ITEM_SYNTHESIS = false" not in text:
        raise ValueError(
            "%s unexpectedly enables item synthesis" % label
        )


def _verify_archive(
    path: Path,
    level_cap: int,
    display_name: str,
    breakthrough_buff_id: str,
    melee_hero_talents: bool,
    talent_tree: str,
    item_synthesis: bool = False,
    workshop_id_map: dict[str, str] | None = None,
    generated_id_map: dict[str, str] | None = None,
    backpack_base_id: str = TALENT.BACKPACK_ID_BASE,
    tree_switch_commands: bool = False,
    agility_talent_tree: bool | None = None,
    warglaive_talent_sync: bool = False,
    agility_backpack_base_id: str = TALENT.AGILITY_BACKPACK_ID_BASE,
) -> None:
    if agility_talent_tree is None:
        agility_talent_tree = tree_switch_commands
    agility_talent_tree = bool(agility_talent_tree)
    tree_switch_commands = bool(tree_switch_commands or agility_talent_tree)
    artifact_contract = (
        talent_tree == TALENT_TREE_SEALED_ARTIFACT_CONTRACT
    )
    archive = W.MPQArchive(str(path))
    try:
        ability_data = archive.read_file("war3map.w3a") or b""
        item_data = archive.read_file("war3map.w3t") or b""
        buff_data = archive.read_file("war3map.w3h") or b""
        unit_data = archive.read_file("war3map.w3u") or b""
        info_data = archive.read_file("war3map.w3i") or b""
        lua_script = archive.read_file("war3map.lua") or b""
        jass_script = (
            archive.read_file("war3map.j")
            or archive.read_file(r"scripts\war3map.j")
            or archive.read_file(r"Scripts\war3map.j")
            or b""
        )
        script = lua_script or jass_script
        script_type = "lua" if lua_script else "jass"
    finally:
        archive.close()
    if not ability_data or not item_data or not buff_data or not script:
        raise ValueError(
            display_name + " is missing talent objects or script"
        )
    info = W3I.parse_or_tolerant(info_data)
    if (
        info.get("game_data_set"),
        info.get("game_data_version"),
    ) != (2, 2):
        raise ValueError(
            display_name + " is not using Reforged 2/2 game data"
        )
    abilities = _entries(ability_data, True)
    items = _entries(item_data, False)
    buffs = _entries(buff_data, False)
    workshop_map = workshop_id_map or {}
    generated_map = generated_id_map or {}
    for old, new in generated_map.items():
        for table in (abilities, items, buffs):
            # Keep verification on the generated object's remapped entry.
            # Source maps such as DotA can already own the original ID.
            if new in table:
                table[old] = table[new]

    def workshop_id(ident: str) -> str:
        return workshop_map.get(ident, ident)

    if item_synthesis:
        script_text = script.decode("utf-8", "replace")
        script_ids = {
            "SYN_STONE_ITEM_ID": workshop_id(
                SYNTHESIS.STONE_ITEM_ID
            ),
            "SYN_WORKSHOP_CORE_ITEM_ID": workshop_id(
                SYNTHESIS.WORKSHOP_CORE_ITEM_ID
            ),
            "SYN_WORKSHOP_MENU_OPEN_ABILITY_ID": workshop_id(
                SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID
            ),
            "SYN_WORKSHOP_PLANNER_UNIT_ID": workshop_id(
                SYNTHESIS.WORKSHOP_PLANNER_UNIT_ID
            ),
            "TT_TALENT_RETRAIN_ITEM_ID": workshop_id(
                SYNTHESIS.TALENT_RETRAIN_ITEM_ID
            ),
        }
        for name, ident in script_ids.items():
            if script_type == "jass":
                expected = name + " = '" + ident + "'"
            else:
                expected = (
                    name
                    + " = "
                    + str(
                        int.from_bytes(
                            ident.encode("latin-1"),
                            "little",
                        )
                    )
                )
            if expected not in script_text:
                raise ValueError(
                    display_name
                    + ": script is missing mapped workshop ID "
                    + name + "=" + ident
                )

    for ident, base in (
        (TALENT.BREAKTHROUGH_SPEED_ID, "AIsx"),
        (TALENT.BREAKTHROUGH_STUN_ID, "AOws"),
        (TALENT.BREAKTHROUGH_STATUS_ID, "AOae"),
    ):
        if ident not in abilities or abilities[ident][0] != base:
            raise ValueError(
                display_name + ": " + ident
                + " is missing or is not based on " + base
            )
    if item_synthesis:
        stone_ability_id = workshop_id(
            SYNTHESIS.STONE_ABILITY_ID
        )
        retrain_ability_id = workshop_id(
            SYNTHESIS.TALENT_RETRAIN_ABILITY_ID
        )
        menu_ability_id = workshop_id(
            SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID
        )
        stone_item_id = workshop_id(
            SYNTHESIS.STONE_ITEM_ID
        )
        retrain_item_id = workshop_id(
            SYNTHESIS.TALENT_RETRAIN_ITEM_ID
        )
        core_item_id = workshop_id(
            SYNTHESIS.WORKSHOP_CORE_ITEM_ID
        )
        if (
            stone_ability_id not in abilities
            or retrain_ability_id not in abilities
            or menu_ability_id not in abilities
            or stone_item_id not in items
            or retrain_item_id not in items
            or core_item_id not in items
            or any(
                workshop_id(item_id) not in items
                for item_id in SYNTHESIS.WORKSHOP_DISPLAY_ITEM_IDS
            )
        ):
            raise ValueError(
                display_name + " is missing item synthesis objects"
            )
        synthesis_fields = _field_map(
            items[stone_item_id][1]
        )
        if (
            synthesis_fields.get("iabi")
            != stone_ability_id
            or synthesis_fields.get("icid")
            != stone_ability_id
            or synthesis_fields.get("iusa") != 1
            or synthesis_fields.get("iuse") != 0
            or synthesis_fields.get("iper") != 0
            or synthesis_fields.get("idro") != 1
            or synthesis_fields.get("ihtp") != 75
        ):
            raise ValueError(
                display_name + " has an invalid synthesis stone"
            )
        talent_retrain_fields = _field_map(
            items[retrain_item_id][1]
        )
        if (
            talent_retrain_fields.get("iabi")
            != retrain_ability_id
            or talent_retrain_fields.get("icid")
            != retrain_ability_id
            or talent_retrain_fields.get("iusa") != 1
            or talent_retrain_fields.get("iuse") != 0
            or talent_retrain_fields.get("idro") != 1
            or talent_retrain_fields.get("idrp") != 0
            or abilities[retrain_ability_id][0] != "ANcl"
        ):
            raise ValueError(
                display_name + " has an invalid talent retraining book"
            )
        core_fields = _field_map(
            items[core_item_id][1]
        )
        if (
            core_fields.get("iabi") != menu_ability_id
            or core_fields.get("icid") != menu_ability_id
            or core_fields.get("iuse") != 0
            or core_fields.get("idro") != 1
            or core_fields.get("ihtp") != 75
        ):
            raise ValueError(
                display_name + " has an invalid workshop core"
            )
        shop_unit_ids = [
            workshop_id(unit_id)
            for unit_id in (
                SYNTHESIS.WORKSHOP_PLANNER_UNIT_ID,
                *SYNTHESIS.WORKSHOP_UNIT_IDS,
            )
        ]
        _unit_version, unit_entries, _unit_consumed = (
            DOBJ.read_objects_bytes(
                unit_data,
                False,
                fname="war3map.w3u",
                with_end=True,
            )
        )
        units = {
            new.replace("\0", ""): {
                "old": old.replace("\0", ""),
                "mods": mods,
            }
            for _table, old, new, mods in unit_entries
            if new.replace("\0", "")
        }
        if any(unit_id not in units for unit_id in shop_unit_ids):
            raise ValueError(
                display_name + " is missing workshop units"
            )
        planner_fields = _field_map(
            units[shop_unit_ids[0]]["mods"]
        )
        expected_builds = ",".join(shop_unit_ids[1:])
        if (
            planner_fields.get("ubui") != expected_builds
            or planner_fields.get("uabi") != "Ahar,Ahrp,Avul"
        ):
            raise ValueError(
                display_name + " has an invalid workshop planner"
            )
        for unit_id, shop in zip(
            shop_unit_ids[1:],
            SYNTHESIS.WORKSHOP_SHOP_SPECS,
        ):
            shop_fields = _field_map(units[unit_id]["mods"])
            expected_items = ",".join(
                workshop_id(item_id)
                for item_id in shop.items
            )
            if (
                units[unit_id]["old"]
                != SYNTHESIS.WORKSHOP_BASE_UNIT_ID
                or shop_fields.get("usei") != expected_items
                or shop_fields.get("uabi") != "Aneu,Apit"
            ):
                raise ValueError(
                    display_name
                    + " has an invalid workshop unit: "
                    + unit_id
                )
        for display_id in SYNTHESIS.WORKSHOP_DISPLAY_ITEM_IDS:
            mapped_display_id = workshop_id(display_id)
            display_fields = _field_map(
                items[mapped_display_id][1]
            )
            if (
                display_fields.get("iabi") != ""
                or display_fields.get("iusa") != 0
                or display_fields.get("iuse") != 0
                or display_fields.get("idro") != 0
                or display_fields.get("icla") != "Miscellaneous"
                or display_fields.get("isto") != 0
                or display_fields.get("isit") != 0
                or display_fields.get("istr") != 0
                or display_fields.get("isst") != 0
            ):
                raise ValueError(
                    display_name
                    + " has an invalid formula display item: "
                    + display_id
                )
    if melee_hero_talents:
        for index in range(TALENT.HERO_POOL_SIZE):
            talent = TALENT.demon_hunter_talent_id(index)
            if talent not in abilities:
                raise ValueError(
                    display_name
                    + " is missing demon hunter talent "
                    + talent
                )
            master = _field_map(abilities[talent][1])
            if master.get("alev") != TALENT.TIER_COUNT:
                raise ValueError(
                    display_name + ": " + talent
                    + " has the wrong tier count"
                )
            for tier in range(TALENT.TIER_COUNT):
                if tier < TALENT.DEMON_HUNTER_TIER_COUNT:
                    expected = ",".join(
                        TALENT.demon_hunter_node_id(tier, choice)
                        for choice in range(
                            TALENT.CHOICES_PER_TIER
                        )
                    )
                else:
                    expected = ",".join(
                        TALENT.tier_node_id(
                            tier,
                            choice,
                            artifact_contract,
                        )
                        for choice in range(
                            TALENT.CHOICES_PER_TIER
                        )
                    )
                if master.get(("aabi", tier + 1)) != expected:
                    raise ValueError(
                        display_name + ": " + talent
                        + " has an invalid tier mapping"
                    )
        for index in range(
            TALENT.DEMON_HUNTER_TIER_COUNT
            * TALENT.CHOICES_PER_TIER
        ):
            ident = "DH%02X" % index
            if ident not in abilities or abilities[ident][0] != "AIst":
                raise ValueError(
                    display_name
                    + " is missing demon hunter node "
                    + ident
                )
        if (
            TALENT.DEMON_HUNTER_SPEED_ID not in abilities
            or abilities[TALENT.DEMON_HUNTER_SPEED_ID][0] != "AIsx"
        ):
            raise ValueError(
                display_name + " is missing demon hunter attack speed"
            )
    if agility_talent_tree:
        if TALENT.AGILITY_FINISH_BUFF_ID not in buffs:
            raise ValueError(
                display_name
                + " is missing agility finish buff "
                + TALENT.AGILITY_FINISH_BUFF_ID
            )
        for index in range(TALENT.HERO_POOL_SIZE):
            talent = TALENT.agility_talent_id(index)
            if talent not in abilities:
                raise ValueError(
                    display_name
                    + " is missing agility talent "
                    + talent
                )
            master = _field_map(abilities[talent][1])
            if master.get("alev") != TALENT.TIER_COUNT:
                raise ValueError(
                    display_name + ": " + talent
                    + " has the wrong tier count"
                )
            for tier in range(TALENT.TIER_COUNT):
                expected = ",".join(
                    TALENT.agility_tier_node_id(tier, choice)
                    for choice in range(
                        TALENT.CHOICES_PER_TIER
                    )
                )
                if master.get(("aabi", tier + 1)) != expected:
                    raise ValueError(
                        display_name + ": " + talent
                        + " has an invalid agility tier mapping"
                    )
        for tier in range(TALENT.TIER_COUNT):
            for choice in range(TALENT.CHOICES_PER_TIER):
                ident = TALENT.agility_node_id(tier, choice)
                if ident not in abilities:
                    raise ValueError(
                        display_name
                        + " is missing agility node "
                        + ident
                    )
        for ident in (
            TALENT.AGILITY_TREE_MARKER_ID,
            TALENT.AGILITY_FINISH_SPEED_ID,
            TALENT.AGILITY_FINISH_MAGIC_IMMUNITY_ID,
            "T621",
            "T622",
            "T623",
            "T624",
            "T627",
            "T628",
            "T629",
            "T630",
            "T631",
            "T632",
            "T633",
            "T634",
            "T635",
            "T636",
            "T637",
        ):
            if ident not in abilities:
                raise ValueError(
                    display_name
                    + " is missing agility helper "
                    + ident
                )
    breakthrough_buff = breakthrough_buff_id
    if (
        breakthrough_buff not in buffs
        or buffs[breakthrough_buff][0] != "BOae"
    ):
        raise ValueError(
            display_name + ": " + breakthrough_buff
            + " is missing or is not based on BOae"
        )
    duplicate_buffs = _duplicate_object_ids(buff_data, False)
    if duplicate_buffs:
        raise ValueError(
            display_name + " contains duplicate status buff "
            + ", ".join(
                "%s x%d" % item
                for item in sorted(duplicate_buffs.items())
            )
        )
    speed_fields = _field_map(
        abilities[TALENT.BREAKTHROUGH_SPEED_ID][1]
    )
    for level in range(1, 7):
        actual = speed_fields.get(("Isx1", level))
        expected = (level - 1) * 0.07
        if actual is None or abs(float(actual) - expected) > 0.000001:
            raise ValueError(
                display_name + ": breakthrough speed level "
                + str(level) + " is incorrect"
            )
    stun_fields = _field_map(
        abilities[TALENT.BREAKTHROUGH_STUN_ID][1]
    )
    for field, expected in (
        ("aare", 250.0),
        ("Wrs1", 0.0),
        ("adur", 1.0),
        ("ahdu", 1.0),
    ):
        actual = stun_fields.get((field, 1))
        if actual is None or abs(float(actual) - expected) > 0.000001:
            raise ValueError(
                display_name + ": breakthrough stomp "
                + field + " is incorrect"
            )
    status_fields = _field_map(
        abilities[TALENT.BREAKTHROUGH_STATUS_ID][1]
    )
    for level in range(1, 6):
        if status_fields.get(("abuf", level)) != breakthrough_buff:
            raise ValueError(
                display_name + ": breakthrough status level "
                + str(level) + " uses the wrong buff"
            )
    buff_fields = _field_map(buffs[breakthrough_buff][1])
    if (
        buff_fields.get("fnam") != "破势"
        or buff_fields.get("ftip") != "破势"
        or not buff_fields.get("fube")
        or not buff_fields.get("fart")
    ):
        raise ValueError(
            display_name + ": " + breakthrough_buff
            + " has incomplete status text or icon"
        )
    tier5_contracts = {
        "T112": (
            "AIst",
            {},
            "\u91d1\u521a\u4e0d\u574f",
            "\u6597\u5fd7 +15%\uff0c\u9b54\u6cd5\u6297\u6027 +15%\u3002",
        ),
        "T113": (
            "AIst",
            {},
            "\u81f4\u547d\u950b\u8292",
            "\u666e\u901a\u653b\u51fb\u6709 25% \u6982\u7387"
            "\u9020\u6210 2 \u500d\u4f24\u5bb3\u3002",
        ),
        "T114": (
            "AIst",
            {},
            "\u8840\u5951\u56de\u54cd",
            "\u653b\u51fb\u5438\u8840 +20%\uff0c"
            "\u6cd5\u672f\u5438\u8840 +15%\u3002",
        ),
    }
    for ident, (base, numbers, name, description) in (
        tier5_contracts.items()
    ):
        if ident not in abilities or abilities[ident][0] != base:
            raise ValueError(
                display_name + ": " + ident
                + " is missing or is not based on " + base
            )
        fields = _field_map(abilities[ident][1])
        for field, expected in numbers.items():
            actual = fields.get((field, 1))
            if (
                actual is None
                or abs(float(actual) - expected) > 0.000001
            ):
                raise ValueError(
                    display_name + ": " + ident + "." + field
                    + " is not " + str(expected)
                )
        if fields.get("atp1") != name:
            raise ValueError(
                display_name + ": " + ident
                + " has the wrong talent name"
            )
        if fields.get("aub1") != description:
            raise ValueError(
                display_name + ": " + ident
                + " has a mismatched description"
            )
    for ident, base, field, expected in (
        ("T212", "AOcr", "Ocr1", 25.0),
        ("T212", "AOcr", "Ocr2", 2.0),
        ("T213", "AIsr", "isr2", 0.15),
        ("T214", "AIlv", "Ilv1", 0.15),
        ("T215", "AIsc", "Ocr1", 20.0),
        ("T215", "AIsc", "Ixr2", 50.0),
        ("T210", "AIvx", "Ivam", 0.20),
        ("T211", "AIsv", "Isv1", 0.15),
    ):
        if ident not in abilities or abilities[ident][0] != base:
            raise ValueError(
                display_name + ": " + ident
                + " is missing or is not based on " + base
            )
        fields = _field_map(abilities[ident][1])
        actual = fields.get((field, 1))
        if actual is None or abs(float(actual) - expected) > 0.000001:
            raise ValueError(
                display_name + ": " + ident + "." + field
                + " is not " + str(expected)
            )
    required_artifacts = ("I103", "I105", "I106")
    if artifact_contract:
        required_artifacts = TALENT.ARTIFACT_IDS
    for ident in required_artifacts:
        if ident not in items:
            raise ValueError(
                display_name + " is missing artifact " + ident
            )
    if artifact_contract:
        if TALENT.ARTIFACT_UNSEAL_ITEM_ID not in items:
            raise ValueError(
                display_name + " is missing the artifact unseal item"
            )
        for ident, base in (
            (TALENT.SEALED_HAND_BASH_ID, "AHbh"),
            (TALENT.SEALED_HAND_INT_ID, "AIi1"),
            (TALENT.SEALED_FINGER_ABILITY_ID, "ANfd"),
            (TALENT.SEALED_GLAIVE_CHARGE_ID, "ANcl"),
            (TALENT.SEALED_GLAIVE_STUN_ID, "AOws"),
            (TALENT.SEALED_GLAIVE_AGILITY_ID, "AIa1"),
            (TALENT.SEALED_GLAIVE_SPEED_ID, "AIsx"),
            (TALENT.SEALED_GLAIVE_JUDGMENT_ID, "AHTj"),
            (TALENT.SEALED_GLAIVE_WAVE_ID, "AHTs"),
            (TALENT.SEALED_FROST_ACTIVE_NOVA_ID, "AUfn"),
            (TALENT.SEALED_FROST_TRIGGER_ID, "AHTj"),
            (TALENT.SEALED_FROST_ATTACK_ID, "AIat"),
            (TALENT.SEALED_FROST_SPEED_ID, "AIsx"),
            (TALENT.SEALED_FROST_REGEN_ID, "AIrm"),
            (TALENT.SEALED_FROST_NOVA_ID, "Acrz"),
            (TALENT.ARTIFACT_UNSEAL_ABILITY_ID, "ANcl"),
        ):
            if ident not in abilities or abilities[ident][0] != base:
                raise ValueError(
                    display_name + ": " + ident
                    + " is missing or is not based on " + base
                )
        unseal_fields = _field_map(
            items[TALENT.ARTIFACT_UNSEAL_ITEM_ID][1]
        )
        if (
            unseal_fields.get("iabi")
            != TALENT.ARTIFACT_UNSEAL_ABILITY_ID
            or unseal_fields.get("icid")
            != TALENT.ARTIFACT_UNSEAL_ABILITY_ID
            or unseal_fields.get("iusa") != 1
        ):
            raise ValueError(
                display_name + " has an invalid artifact unseal item"
            )
        for ident, base, field, expected in (
            (TALENT.CONTRACT_PRIMARY_STR_ID, "AIst", "Istr", 15),
            (TALENT.CONTRACT_PRIMARY_AGI_ID, "AIst", "Iagi", 15),
            (TALENT.CONTRACT_PRIMARY_INT_ID, "AIst", "Iint", 15),
            (TALENT.CONTRACT_BALANCE_ID, "AIst", "Istr", 8),
            (TALENT.CONTRACT_DOUBLE_STR_ID, "AIst", "Istr", 15),
            (TALENT.CONTRACT_DOUBLE_AGI_ID, "AIst", "Iagi", 15),
            (TALENT.CONTRACT_DOUBLE_INT_ID, "AIst", "Iint", 15),
            (TALENT.CONTRACT_BALANCE_DOUBLE_ID, "AIst", "Istr", 8),
            (TALENT.CONTRACT_SEALED_LIFE_ID, "AIl3", "Ilif", -400),
            (TALENT.CONTRACT_SEALED_MANA_ID, "AMMq", "Iman", -200),
            (TALENT.CONTRACT_SEALED_ALL_STATS_ID, "AIst", "Istr", -5),
        ):
            if ident not in abilities or abilities[ident][0] != base:
                raise ValueError(
                    display_name + ": " + ident
                    + " is missing or is not based on " + base
                )
            fields = _field_map(abilities[ident][1])
            level = 1
            actual = fields.get((field, level))
            if actual is None or float(actual) != float(expected):
                raise ValueError(
                    display_name + ": " + ident + "." + field
                    + " is not " + str(expected)
                )
    for index in range(TALENT.HERO_POOL_SIZE):
        for _mode in (False,):
            talent = TALENT.talent_pool_id(index)
            backpack = TALENT.backpack_pool_id(index, backpack_base_id)
            if talent not in abilities or backpack not in items:
                raise ValueError(
                    display_name + " is missing talent pair " + talent
                )
            master = _field_map(abilities[talent][1])
            if master.get("alev") != TALENT.TIER_COUNT:
                raise ValueError(
                    display_name + ": " + talent
                    + " has the wrong tier count"
                )
            for tier in range(TALENT.TIER_COUNT):
                expected = ",".join(
                    TALENT.tier_node_id(
                        tier,
                        choice,
                        artifact_contract,
                    )
                    for choice in range(TALENT.CHOICES_PER_TIER)
                )
                if master.get(("aabi", tier + 1)) != expected:
                    raise ValueError(
                        display_name + ": " + talent
                        + " has an invalid tier mapping"
                    )
            bag = _field_map(items[backpack][1])
            expected_bag_abilities = "AIni,AEqu,ASde," + talent
            if bag.get("iabi") != expected_bag_abilities:
                raise ValueError(
                    display_name + ": " + backpack
                    + " is linked to the wrong talent tree"
                )
            if agility_talent_tree:
                agility_talent = TALENT.agility_talent_id(index)
                agility_backpack = TALENT.agility_backpack_pool_id(
                    index,
                    agility_backpack_base_id,
                )
                if (
                    agility_talent not in abilities
                    or agility_backpack not in items
                ):
                    raise ValueError(
                        display_name
                        + " is missing agility talent pair "
                        + agility_talent
                    )
                agility_master = _field_map(
                    abilities[agility_talent][1]
                )
                if agility_master.get("alev") != TALENT.TIER_COUNT:
                    raise ValueError(
                        display_name + ": " + agility_talent
                        + " has the wrong tier count"
                    )
                for tier in range(TALENT.TIER_COUNT):
                    expected = ",".join(
                        TALENT.agility_tier_node_id(tier, choice)
                        for choice in range(TALENT.CHOICES_PER_TIER)
                    )
                    if agility_master.get(("aabi", tier + 1)) != expected:
                        raise ValueError(
                            display_name + ": " + agility_talent
                            + " has an invalid tier mapping"
                        )
                agility_bag = _field_map(
                    items[agility_backpack][1]
                )
                expected_agility_iabi = (
                    "AIni,AEqu,ASde," + agility_talent
                )
                if agility_bag.get("iabi") != expected_agility_iabi:
                    raise ValueError(
                        display_name + ": " + agility_backpack
                        + " is linked to the wrong agility talent tree"
                    )
    _verify_script(
        script,
        level_cap,
        display_name,
        script_type,
        melee_hero_talents,
        talent_tree,
        item_synthesis,
        backpack_base_id,
        tree_switch_commands,
        agility_talent_tree,
        warglaive_talent_sync,
        agility_backpack_base_id,
    )


def verify_bundle(
    output: Path,
    bundle: TalentBundle,
    additional_id_map: dict[str, str] | None = None,
) -> None:
    verification_map = dict(bundle.generated_id_map or {})
    verification_map.update(additional_id_map or {})
    if output.suffix.lower() == ".w3n":
        outer = W.MPQArchive(str(output))
        try:
            present = {
                name
                for name in outer.listfile
                if name.lower().endswith((".w3x", ".w3m"))
            }
            missing = set(bundle.chapter_levels) - present
            if missing:
                raise ValueError(
                    "talent campaign is missing chapters: "
                    + ", ".join(sorted(missing))
                )
            for name, level_cap in bundle.chapter_levels.items():
                data = outer.read_file(name)
                if not data:
                    raise ValueError(
                        "talent campaign chapter cannot be read: " + name
                    )
                fd, temp_name = tempfile.mkstemp(suffix=Path(name).suffix)
                os.close(fd)
                temp = Path(temp_name)
                try:
                    temp.write_bytes(data)
                    _verify_archive(
                        temp,
                        level_cap,
                        name,
                        bundle.breakthrough_buff_id,
                        bundle.melee_hero_talents,
                        bundle.talent_tree,
                        bundle.item_synthesis,
                        bundle.workshop_id_map,
                        verification_map,
                        bundle.backpack_base_id,
                        bundle.tree_switch_commands,
                        bundle.agility_talent_tree,
                        bundle.warglaive_talent_sync,
                        bundle.agility_backpack_base_id,
                    )
                finally:
                    temp.unlink(missing_ok=True)
        finally:
            outer.close()
        return
    level_cap = next(iter(bundle.chapter_levels.values()))
    _verify_archive(
        output,
        level_cap,
        output.name,
        bundle.breakthrough_buff_id,
        bundle.melee_hero_talents,
        bundle.talent_tree,
        bundle.item_synthesis,
        bundle.workshop_id_map,
        verification_map,
        bundle.backpack_base_id,
        bundle.tree_switch_commands,
        bundle.agility_talent_tree,
        bundle.warglaive_talent_sync,
        bundle.agility_backpack_base_id,
    )
