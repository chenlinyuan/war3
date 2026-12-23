# -*- coding: utf-8 -*-
"""Chapter-safe Renault and Sally character-art replacement."""
from __future__ import annotations

import re
import sys
from collections.abc import Mapping
from pathlib import Path

from .chapter_rules import chapter_key


ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
if str(DOCTOR) not in sys.path:
    sys.path.insert(0, str(DOCTOR))
INJECTOR = ROOT / "tools" / "war3map-injector"
if str(INJECTOR) not in sys.path:
    sys.path.insert(0, str(INJECTOR))

from doctor.data import objects as OBJ  # noqa: E402
import campaign_object_catalog as CATALOG  # noqa: E402


ZERO_END = b"\0\0\0\0"
MODEL_FIELD = "umdl"
PORTRAIT_FIELD = "upor"
ICON_FIELD = "uico"
SCORE_ICON_FIELD = "ussi"
SOUND_FIELD = "usnd"
RENAULT_UNIT = "H603"
SALLY_UNIT = "H61R"
CURTAIN_UNIT = "H000"
CURTAIN_CHAPTER = "Curtain.w3x"

RENAULT_MODEL = (
    r"units\human\HeroRenaultMograine\HeroRenaultMograine.mdx"
).encode("utf-8")
SALLY_MODEL = (
    r"units\human\HeroSallyWhitemane\HeroSallyWhitemane.mdx"
).encode("utf-8")
RENAULT_PORTRAIT = (
    r"units\human\HeroRenaultMograine\HeroRenaultMograine_Portrait.mdx"
).encode("utf-8")
SALLY_PORTRAIT = (
    r"units\human\HeroSallyWhitemane\HeroSallyWhitemane_Portrait.mdx"
).encode("utf-8")
RENAULT_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNRenaultMograine.blp"
).encode("utf-8")
SALLY_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNWhitemane.blp"
).encode("utf-8")
RENAULT_SCORE_ICON = (
    r"UI\Glues\ScoreScreen\scorescreen-hero-renaultmograine.blp"
).encode("utf-8")
SALLY_SCORE_ICON = (
    r"UI\Glues\ScoreScreen\scorescreen-hero-Whitemane.blp"
).encode("utf-8")
RENAULT_SOUND = b"Mograine"
SALLY_SOUND = b"Whitemane"

RENAULT_FIELDS = {
    MODEL_FIELD: RENAULT_MODEL,
    PORTRAIT_FIELD: RENAULT_PORTRAIT,
    ICON_FIELD: RENAULT_ICON,
    SCORE_ICON_FIELD: RENAULT_SCORE_ICON,
    SOUND_FIELD: RENAULT_SOUND,
}
SALLY_FIELDS = {
    MODEL_FIELD: SALLY_MODEL,
    PORTRAIT_FIELD: SALLY_PORTRAIT,
    ICON_FIELD: SALLY_ICON,
    SCORE_ICON_FIELD: SALLY_SCORE_ICON,
    SOUND_FIELD: SALLY_SOUND,
}

RENAULT_CAMPAIGN_CHAPTERS = frozenset(
    {
        "ScarletCrusader01.w3x",
        "ScarletCrusader02.w3x",
        "ScarletCrusader03.w3x",
        "ScarletCrusader04.w3x",
        "ScarletCrusader05.w3x",
        "ScarletCrusader06.w3x",
    }
)
SALLY_CHAPTERS = frozenset(
    {
        "Curtain.w3x",
        "ScarletCrusader05Interlude.w3x",
    }
)
TRIGSTR = re.compile(r"(?i)\ATRIGSTR_0*(\d+)\Z")


def _identity(original: str, new: str) -> str:
    return new.replace("\0", "") or original.replace("\0", "")


def _field_value(mods: object, field: str) -> bytes | None:
    values = [mod[4] for mod in mods if mod[0] == field]
    return values[-1] if values else None


def _set_fields(
    mods: object,
    fields: Mapping[str, bytes],
) -> tuple[object, list[str]]:
    output = OBJ.Mods()
    seen: set[str] = set()
    changed: list[str] = []
    for mod in mods:
        updated = tuple(mod)
        field = updated[0]
        if field in fields:
            if field in seen:
                raise ValueError("duplicate %s field" % field)
            seen.add(field)
            value = fields[field]
            if updated[4] != value:
                updated = updated[:4] + (value,) + updated[5:]
                changed.append(field)
        output.append(updated)
    for field, value in fields.items():
        if field in seen:
            continue
        output.append((field, 3, 0, 0, value, ZERO_END))
        changed.append(field)
    return OBJ.with_item_sets(output, mods), changed


def _character_fields(
    ident: str,
    chapter: str,
) -> tuple[str, Mapping[str, bytes]] | None:
    if ident == RENAULT_UNIT:
        return "renault", RENAULT_FIELDS
    if ident == SALLY_UNIT:
        return "sally", SALLY_FIELDS
    if (
        ident == CURTAIN_UNIT
        and chapter_key(chapter).casefold()
        == CURTAIN_CHAPTER.casefold()
    ):
        return "renault", RENAULT_FIELDS
    return None


def _change_record(
    chapter: str,
    character: str,
    ident: str,
    fields: Mapping[str, bytes],
) -> dict[str, object]:
    return {
        "rule": "scarlet-frenzy-300-character-art",
        "chapter": chapter,
        "character": character,
        "unit": ident,
        "fields": {
            field: value.decode("utf-8")
            for field, value in sorted(fields.items())
        },
    }


def _materialize_strings(
    mods: object,
    strings: Mapping[int, str],
) -> object:
    output = OBJ.Mods()
    for mod in mods:
        updated = tuple(mod)
        if updated[1] == 3 and isinstance(updated[4], bytes):
            match = TRIGSTR.fullmatch(updated[4].decode("ascii", "ignore"))
            if match is not None:
                value = strings.get(int(match.group(1)))
                if value is not None:
                    updated = (
                        updated[:4]
                        + (value.encode("utf-8"),)
                        + updated[5:]
                    )
        output.append(updated)
    return OBJ.with_item_sets(output, mods)


def _apply_existing_entries(
    entries: list[tuple],
    chapter: str,
) -> tuple[list[tuple], list[dict[str, object]]]:
    name = chapter_key(chapter)
    records: list[dict[str, object]] = []
    objects = []
    for table, original, new, mods in entries:
        ident = _identity(original, new)
        profile = _character_fields(ident, name)
        if profile is None:
            objects.append((table, original, new, mods))
            continue
        character, fields = profile
        updated, changed = _set_fields(mods, fields)
        objects.append((table, original, new, updated))
        if changed:
            records.append(
                _change_record(
                    name,
                    character,
                    ident,
                    {
                        field: fields[field]
                        for field in changed
                    },
                )
            )
    return objects, records


def _read_objects(
    data: bytes,
    label: str,
) -> tuple[int, list[tuple], int]:
    version, entries, consumed = OBJ.read_objects_bytes(
        data,
        False,
        fname=label,
        with_end=True,
    )
    return version, entries, consumed


def _write_objects(
    version: int,
    entries: list[tuple],
    consumed: int,
    source: bytes,
) -> bytes:
    output = OBJ.write_objects_bytes(version, entries, False)
    if consumed != len(source) and source[consumed:].strip(b"\0"):
        output += source[consumed:]
    return output


def patch_objects(
    data: bytes,
    extension: str,
    chapter: str,
) -> tuple[bytes, list[dict[str, object]]]:
    if extension.lower().lstrip(".") != "w3u" or not data:
        return data, []
    version, entries, consumed = _read_objects(data, "war3map.w3u")
    patched, records = _apply_existing_entries(entries, chapter)
    if not records:
        return data, []
    return _write_objects(version, patched, consumed, data), records


def verify_objects(
    data: bytes,
    extension: str,
    chapter: str,
    stats: list[dict[str, object]],
) -> list[str]:
    del stats
    if extension.lower().lstrip(".") != "w3u" or not data:
        return []
    _version, entries, _consumed = _read_objects(data, "war3map.w3u")
    name = chapter_key(chapter)
    problems: list[str] = []
    for _table, original, new, mods in entries:
        ident = _identity(original, new)
        profile = _character_fields(ident, name)
        if profile is None:
            continue
        _character, expected_fields = profile
        for field, expected in expected_fields.items():
            actual = _field_value(mods, field)
            if actual != expected:
                problems.append(
                    "%s:%s=%r" % (ident, field, actual)
                )
    return problems


def _campaign_entry(
    base: Path,
    ident: str,
    fields: Mapping[str, bytes],
) -> tuple[int, tuple]:
    campaign_units = base / "war3campaign.w3u"
    campaign_wts = base / "war3campaign.wts"
    if not campaign_units.is_file() or not campaign_wts.is_file():
        raise ValueError("campaign object data is missing from " + str(base))
    data = campaign_units.read_bytes()
    version, entries, _consumed = _read_objects(
        data,
        "war3campaign.w3u",
    )
    matches = [
        entry for entry in entries if _identity(entry[1], entry[2]) == ident
    ]
    if len(matches) != 1:
        raise ValueError(
            "expected one campaign object %s, found %d"
            % (ident, len(matches))
        )
    strings = CATALOG.parse_wts(campaign_wts.read_bytes())
    table, original, new, mods = matches[0]
    resolved = _materialize_strings(mods, strings)
    updated, _changed = _set_fields(resolved, fields)
    return version, (table, original, new, updated)


def _upsert(entries: list[tuple], ident: str, entry: tuple) -> list[tuple]:
    output = [
        item
        for item in entries
        if _identity(item[1], item[2]) != ident
    ]
    output.append(entry)
    return output


def prepare_chapter_objects(
    base: Path,
    chapter: str,
    extension: str,
    data: bytes,
) -> tuple[bytes, list[dict[str, object]]]:
    """Materialize campaign hero rows into a chapter before its one-pass write."""
    if extension.lower().lstrip(".") != "w3u":
        return data, []
    name = chapter_key(chapter)
    if data:
        version, entries, consumed = _read_objects(data, "war3map.w3u")
    else:
        version = _campaign_entry(
            base,
            RENAULT_UNIT,
            RENAULT_FIELDS,
        )[0]
        entries, consumed = [], 0

    additions: list[tuple[str, Mapping[str, bytes], str]] = []
    if name in RENAULT_CAMPAIGN_CHAPTERS:
        additions.append((RENAULT_UNIT, RENAULT_FIELDS, "renault"))
    if name in SALLY_CHAPTERS:
        additions.append((SALLY_UNIT, SALLY_FIELDS, "sally"))
    records: list[dict[str, object]] = []
    for ident, fields, character in additions:
        _campaign_version, entry = _campaign_entry(base, ident, fields)
        entries = _upsert(entries, ident, entry)
        records.append(
            _change_record(
                name,
                character,
                ident,
                fields,
            )
        )

    entries, existing_records = _apply_existing_entries(entries, chapter)
    records.extend(existing_records)
    problems = _expected_problems(entries, chapter)
    if problems:
        raise ValueError(
            "%s model override verification failed: %s"
            % (name, ", ".join(problems))
        )
    output = _write_objects(version, entries, consumed, data)
    return output, records


def _expected_problems(entries: list[tuple], chapter: str) -> list[str]:
    by_id = {
        _identity(original, new): mods
        for _table, original, new, mods in entries
    }
    name = chapter_key(chapter)
    expected: list[tuple[str, Mapping[str, bytes]]] = []
    if name in RENAULT_CAMPAIGN_CHAPTERS:
        expected.append((RENAULT_UNIT, RENAULT_FIELDS))
    if name in SALLY_CHAPTERS:
        expected.append((SALLY_UNIT, SALLY_FIELDS))
    if name.casefold() == CURTAIN_CHAPTER.casefold():
        expected.append((CURTAIN_UNIT, RENAULT_FIELDS))
    problems: list[str] = []
    for ident, fields in expected:
        mods = by_id.get(ident, ())
        for field, expected_value in fields.items():
            actual = _field_value(mods, field)
            if actual != expected_value:
                problems.append(
                    "%s:%s=%r" % (ident, field, actual)
                )
    return problems


def verify_chapter_objects(
    archive: object,
    chapter: str,
) -> list[str]:
    data = archive.read_file("war3map.w3u") or b""
    if not data:
        return ["war3map.w3u:missing"]
    _version, entries, _consumed = _read_objects(data, "war3map.w3u")
    return _expected_problems(entries, chapter)


def model_only_chapters(skipped_chapters: Mapping[str, object]) -> tuple[str, ...]:
    """Return skipped chapters that still require the model-only object write."""
    model_chapters = (
        RENAULT_CAMPAIGN_CHAPTERS
        | SALLY_CHAPTERS
        | {CURTAIN_CHAPTER}
    )
    return tuple(
        sorted(
            {
                chapter_key(str(name))
                for name in skipped_chapters
                if chapter_key(str(name)).casefold()
                in {item.casefold() for item in model_chapters}
            },
            key=str.casefold,
        )
    )
