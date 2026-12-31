"""Recover standard map files whose MPQ names are hidden by protection."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

import war3mpq as W


HERE = Path(__file__).resolve().parent
DOCTOR = HERE.parent / "_devos-map-doctor" / "devos-map-doctor-main"
if str(DOCTOR) not in sys.path:
    sys.path.insert(0, str(DOCTOR))

from doctor.data import objects as OBJ  # noqa: E402
from doctor.data import w3i as W3I  # noqa: E402


SCRIPT_SEARCH_NAMES = (
    "war3map.lua",
    "scripts\\war3map.lua",
    "Scripts\\war3map.lua",
    "war3map.j",
    "scripts\\war3map.j",
    "Scripts\\war3map.j",
)

ABILITY_FIELDS = {
    "alev",
    "anam",
    "aart",
    "atp1",
    "aub1",
    "ahky",
    "acdn",
    "amcs",
}
UNIT_FIELDS = {
    "uabi",
    "ubui",
    "uico",
    "umdl",
    "umvs",
    "utyp",
    "urac",
    "ubdg",
}
ITEM_FIELDS = {
    "iabi",
    "iico",
    "icla",
    "ilev",
    "igol",
    "ihtp",
}
BUFF_FIELDS = {"fnam", "ftip", "fube"}
UPGRADE_FIELDS = {"gnam", "gub1", "gar1", "glvl"}
DESTRUCTABLE_FIELDS = {"bnam", "bsuf", "bfil"}


def _sector_payload(
    archive: W.MPQArchive,
    block_index: int,
) -> bytes | None:
    offset, csize, fsize, flags = archive.block_table[block_index]
    if not (flags & W.MPQ_FILE_EXISTS) or fsize == 0:
        return None
    archive.file.seek(archive.header_offset + offset)
    raw = archive.file.read(csize)
    if flags & W.MPQ_FILE_SINGLE_UNIT:
        if flags & W.COMPRESSION_MASK and len(raw) < fsize:
            raw = W._decompress(raw, fsize)
        return raw[:fsize]
    if not (flags & W.COMPRESSION_MASK):
        return raw[:fsize]
    sector_size = 512 << archive.block_size
    sectors = (fsize + sector_size - 1) // sector_size
    table_size = (sectors + 1) * 4
    if len(raw) < table_size:
        return None
    offsets = list(
        struct.unpack_from("<%dI" % (sectors + 1), raw, 0)
    )
    if offsets[0] != table_size:
        return None
    parts: list[bytes] = []
    for sector_index in range(sectors):
        start = offsets[sector_index]
        end = (
            offsets[sector_index + 1]
            if sector_index + 1 < sectors
            else csize
        )
        if end <= start or end > len(raw):
            return None
        sector = raw[start:end]
        wanted = min(
            sector_size,
            fsize - sector_index * sector_size,
        )
        if len(sector) < wanted:
            sector = W._decompress(sector, wanted)
        parts.append(sector)
    return b"".join(parts)[:fsize]


def _named_block_indexes(archive: W.MPQArchive) -> set[int]:
    result: set[int] = set()
    for name in archive.files():
        info = archive._find_file(name)
        if info is None:
            continue
        for index, block in enumerate(archive.block_table):
            if (
                block[0] == info.offset
                and block[1] == info.csize
                and block[2] == info.fsize
                and block[3] == info.flags
            ):
                result.add(index)
                break
    return result


def _looks_like_jass(payload: bytes) -> bool:
    head = payload[:4096].lstrip()
    return (
        head.startswith(b"globals")
        or (
            b"function main takes nothing returns nothing" in payload
            and b"endglobals" in payload
        )
    )


def _looks_like_lua(payload: bytes) -> bool:
    head = payload[:4096].lstrip()
    if head.startswith(b"--"):
        return b"function main" in payload
    return re.match(rb"function\s+main\s*\(", head) is not None


def _looks_like_w3i(payload: bytes) -> bool:
    if len(payload) < 16:
        return False
    version = struct.unpack_from("<I", payload, 0)[0]
    if not 18 <= version <= 40:
        return False
    if b"TRIGSTR_" not in payload[:8192]:
        return False
    try:
        model = W3I.parse_or_tolerant(payload)
    except Exception:
        return False
    return int(model.get("version", 0)) == version


def _object_name(payload: bytes) -> str | None:
    for with_levels, extension in (
        (True, "w3a"),
        (True, "w3q"),
        (True, "w3d"),
        (False, "w3u"),
        (False, "w3t"),
        (False, "w3h"),
        (False, "w3b"),
    ):
        try:
            _version, entries, consumed = OBJ.read_objects_bytes(
                payload,
                with_levels,
                fname="probe." + extension,
                with_end=True,
            )
        except Exception:
            continue
        if consumed != len(payload) or not entries:
            continue
        fields = {
            str(mod[0])
            for _table, _old, _new, mods in entries
            for mod in mods
        }
        if extension == "w3a" and fields & ABILITY_FIELDS:
            return "war3map.w3a"
        if extension == "w3q" and fields & UPGRADE_FIELDS:
            return "war3map.w3q"
        if extension == "w3d" and fields & DESTRUCTABLE_FIELDS:
            return "war3map.w3d"
        if extension == "w3u" and fields & UNIT_FIELDS:
            return "war3map.w3u"
        if extension == "w3t" and fields & ITEM_FIELDS:
            return "war3map.w3t"
        if extension == "w3h" and fields & BUFF_FIELDS:
            return "war3map.w3h"
        if extension == "w3b" and fields & DESTRUCTABLE_FIELDS:
            return "war3map.w3b"
    return None


def recover_standard_files(
    archive: W.MPQArchive,
) -> dict[str, bytes]:
    """Return standard file names and payloads hidden behind anonymous blocks."""

    existing = {name.casefold() for name in archive.files()}
    named_blocks = _named_block_indexes(archive)
    recovered: dict[str, bytes] = {}
    for index, block in enumerate(archive.block_table):
        if index in named_blocks:
            continue
        if not (block[3] & W.MPQ_FILE_EXISTS):
            continue
        payload = _sector_payload(archive, index)
        if not payload:
            continue
        name = None
        if payload.startswith(b"W3E!"):
            name = "war3map.w3e"
        elif _looks_like_jass(payload):
            name = "war3map.j"
        elif _looks_like_lua(payload):
            name = "war3map.lua"
        elif _looks_like_w3i(payload):
            name = "war3map.w3i"
        else:
            name = _object_name(payload)
        if not name or name.casefold() in existing:
            continue
        recovered[name] = payload
        existing.add(name.casefold())
    return recovered


def read_script(
    archive: W.MPQArchive,
    recovered: dict[str, bytes] | None = None,
) -> tuple[str, bytes, str]:
    for internal in SCRIPT_SEARCH_NAMES:
        data = archive.read_file(internal) or b""
        if not data:
            continue
        script_type = (
            "lua" if internal.casefold().endswith(".lua") else "jass"
        )
        return internal, data, script_type
    recovered = recovered or recover_standard_files(archive)
    for internal in ("war3map.lua", "war3map.j"):
        data = recovered.get(internal)
        if data:
            script_type = (
                "lua" if internal.endswith(".lua") else "jass"
            )
            return internal, data, script_type
    raise ValueError("map has no readable JASS/Lua script")
