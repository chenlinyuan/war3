#!/usr/bin/env python3
"""Bind a static AuraRune8 ground array to Frostmourne's sword model."""

from __future__ import annotations

import argparse
import math
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(DOCTOR))

from doctor.models import mdxnodes as MN  # noqa: E402


ASSET_DIR = ROOT / "heroes" / "frostmourne" / "assets"
DEFAULT_BASE = ASSET_DIR / "Frostmourne.mdx"
DEFAULT_HALO = ROOT / "maps" / "_wing_src" / "Chest_Legendary.mdx"
DEFAULT_OUTPUT = ASSET_DIR / "FrostmourneAuraBuiltInBlue.mdx"

HALO_SCALE = 0.45
TEXTURE_SIZE = 268
HALO_GEOSET_IDS = (8,)
HALO_MATERIAL_IDS = (5,)
HALO_TEXTURE_IDS = (6,)
HALO_BONE_MAP = {
    10: 0,
}
HALO_TEXTURE_NAMES = {
    6: "Textures\\AuraRune8.blp",
}
HALO_COLORS = {
    8: (0.38, 0.70, 1.00),
}


def _split_entries(body: bytes) -> list[bytes]:
    entries: list[bytes] = []
    pos = 0
    while pos + 4 <= len(body):
        size = struct.unpack_from("<I", body, pos)[0]
        if size < 4 or pos + size > len(body):
            raise ValueError("invalid MDX entry table")
        entries.append(bytes(body[pos:pos + size]))
        pos += size
    if pos != len(body):
        raise ValueError("truncated MDX entry table")
    return entries


def _select_entries(body: bytes, ids: tuple[int, ...]) -> list[bytes]:
    entries = _split_entries(body)
    if any(index < 0 or index >= len(entries) for index in ids):
        raise ValueError("MDX entry index is out of range")
    return [entries[index] for index in ids]


def _scale_geosets(body: bytes, scale: float) -> bytes:
    output = bytearray()
    for raw in MN.split_geosets(body):
        cursor = 0
        for tag in (
            b"VRTX",
            b"NRMS",
            b"PTYP",
            b"PCNT",
            b"PVTX",
            b"GNDX",
            b"MTGC",
            b"MATS",
        ):
            current = bytes(raw[cursor:cursor + 4])
            if current != tag or cursor + 8 > len(raw):
                raise ValueError("unexpected MDX geoset section")
            count = struct.unpack_from("<I", raw, cursor + 4)[0]
            width = 4
            if tag in (b"VRTX", b"NRMS"):
                width = 12
            elif tag == b"PVTX":
                width = 2
            elif tag == b"GNDX":
                width = 1
            section_size = count * width
            if tag == b"VRTX":
                values = list(
                    struct.unpack_from(
                        f"<{count * 3}f",
                        raw,
                        cursor + 8,
                    )
                )
                values = [value * scale for value in values]
                raw[cursor + 8:cursor + 8 + section_size] = struct.pack(
                    f"<{count * 3}f",
                    *values,
                )
            cursor += 8 + section_size
            if tag == b"MATS":
                break

        after = cursor
        minimum = tuple(
            struct.unpack_from("<f", raw, after + 12 + index * 4)[0]
            for index in range(3)
        )
        maximum = tuple(
            struct.unpack_from("<f", raw, after + 24 + index * 4)[0]
            for index in range(3)
        )
        new_minimum = tuple(value * scale for value in minimum)
        new_maximum = tuple(value * scale for value in maximum)
        struct.pack_into(
            "<7f",
            raw,
            after + 12,
            0.5
            * math.sqrt(
                sum(
                    (
                        new_maximum[index]
                        - new_minimum[index]
                    ) ** 2
                    for index in range(3)
                )
            ),
            *new_minimum,
            *new_maximum,
        )

        sequence_count = struct.unpack_from("<I", raw, after + 40)[0]
        sequence_start = after + 44
        for index in range(sequence_count):
            offset = sequence_start + index * 28
            extents = struct.unpack_from("<7f", raw, offset)
            minimum = tuple(
                value * scale
                for value in extents[1:4]
            )
            maximum = tuple(
                value * scale
                for value in extents[4:7]
            )
            struct.pack_into(
                "<7f",
                raw,
                offset,
                0.5
                * math.sqrt(
                    sum(
                        (maximum[axis] - minimum[axis]) ** 2
                        for axis in range(3)
                    )
                ),
                *minimum,
                *maximum,
            )
        output += struct.pack("<I", len(raw) + 4) + bytes(raw)
    return bytes(output)


def _remap_materials(
    entries: list[bytes],
    texture_map: dict[int, int],
) -> bytes:
    output = bytearray()
    for raw in entries:
        entry = bytearray(raw)
        layer_count = struct.unpack_from("<I", entry, 16)[0]
        layer_pos = 20
        for _ in range(layer_count):
            layer_size = struct.unpack_from("<I", entry, layer_pos)[0]
            texture_id = struct.unpack_from(
                "<I",
                entry,
                layer_pos + 12,
            )[0]
            if texture_id not in texture_map:
                raise ValueError("halo material uses an unselected texture")
            struct.pack_into(
                "<I",
                entry,
                layer_pos + 12,
                texture_map[texture_id],
            )
            layer_pos += layer_size
        output += entry
    return bytes(output)


def _remap_geosets(
    entries: list[bytes],
    material_map: dict[int, int],
    bone_map: dict[int, int],
) -> bytes:
    output = bytearray()
    for raw in entries:
        geoset = bytearray(raw)
        parts, after = MN.geoset_parts(geoset)
        material_id = struct.unpack_from("<I", geoset, after)[0]
        if material_id not in material_map:
            raise ValueError("halo geoset uses an unselected material")
        struct.pack_into(
            "<I",
            geoset,
            after,
            material_map[material_id],
        )
        _start, count, pos, _size = parts[b"MATS"]
        for index in range(count):
            bone = struct.unpack_from("<I", geoset, pos + index * 4)[0]
            if bone not in bone_map:
                raise ValueError("halo geoset uses an unselected bone")
            struct.pack_into(
                "<I",
                geoset,
                pos + index * 4,
                bone_map[bone],
            )
        output += struct.pack("<I", len(geoset) + 4) + bytes(geoset)
    return bytes(output)


def _remap_geoset_animations(
    body: bytes,
    geoset_map: dict[int, int],
) -> bytes:
    selected: dict[int, bytearray] = {}
    for raw in _split_entries(body):
        geoset_id = struct.unpack_from("<I", raw, 24)[0]
        if geoset_id not in geoset_map:
            continue
        color = HALO_COLORS[geoset_id]
        entry = bytearray(struct.pack("<I", 28))
        entry += struct.pack("<f", 1.0)
        entry += struct.pack("<I", 2)
        entry += struct.pack("<3f", *color)
        entry += struct.pack("<I", geoset_map[geoset_id])
        selected[geoset_id] = entry
    if sorted(selected) != sorted(geoset_map):
        raise ValueError("halo geoset animation is missing")
    output = bytearray()
    for geoset_id in HALO_GEOSET_IDS:
        output += selected[geoset_id]
    return bytes(output)


def _select_textures(body: bytes) -> bytes:
    if len(body) % TEXTURE_SIZE:
        raise ValueError("invalid MDX texture table")
    entries = [
        body[offset:offset + TEXTURE_SIZE]
        for offset in range(0, len(body), TEXTURE_SIZE)
    ]
    output = bytearray()
    for texture_id in HALO_TEXTURE_IDS:
        entry = bytearray(entries[texture_id])
        new_name = HALO_TEXTURE_NAMES.get(texture_id)
        if new_name is not None:
            entry[4:264] = new_name.encode("ascii").ljust(260, b"\0")
        output += entry
    return bytes(output)


def _geometry_extents(
    body: bytes,
) -> tuple[float, float, float, float, float, float, float]:
    points: list[tuple[float, float, float]] = []
    for raw in MN.split_geosets(body):
        parts, _after = MN.geoset_parts(raw)
        _start, count, pos, _size = parts[b"VRTX"]
        values = struct.unpack_from(f"<{count * 3}f", raw, pos)
        points.extend(
            zip(
                values[0::3],
                values[1::3],
                values[2::3],
            )
        )
    minimum = tuple(
        min(point[index] for point in points)
        for index in range(3)
    )
    maximum = tuple(
        max(point[index] for point in points)
        for index in range(3)
    )
    return (
        0.5
        * math.sqrt(
            sum(
                (maximum[index] - minimum[index]) ** 2
                for index in range(3)
            )
        ),
        *minimum,
        *maximum,
    )


def build_model(base_data: bytes, halo_data: bytes) -> bytes:
    base = MN.parse_chunks(base_data)
    halo = MN.parse_chunks(halo_data)
    chunks = {
        bytes(tag): body
        for tag, body in base
    }
    halo_chunks = {
        bytes(tag): body
        for tag, body in halo
    }
    for tag in (
        b"VERS",
        b"MODL",
        b"SEQS",
        b"MTLS",
        b"TEXS",
        b"GEOS",
        b"GEOA",
        b"BONE",
        b"PIVT",
    ):
        if tag not in halo_chunks:
            raise ValueError(
                "required halo chunk is missing: "
                + tag.decode("latin-1")
            )
        if tag not in chunks and tag != b"GLBS":
            raise ValueError(
                "required base chunk is missing: "
                + tag.decode("latin-1")
            )

    base_material_count = len(_split_entries(chunks[b"MTLS"]))
    base_texture_count = len(chunks[b"TEXS"]) // TEXTURE_SIZE

    selected_geosets = _select_entries(
        halo_chunks[b"GEOS"],
        HALO_GEOSET_IDS,
    )
    selected_geosets = list(
        MN.split_geosets(
            _scale_geosets(
                b"".join(selected_geosets),
                HALO_SCALE,
            )
        )
    )

    material_map = {
        source_id: base_material_count + index
        for index, source_id in enumerate(HALO_MATERIAL_IDS)
    }
    texture_map = {
        source_id: base_texture_count + index
        for index, source_id in enumerate(HALO_TEXTURE_IDS)
    }
    bone_map = dict(HALO_BONE_MAP)
    geoset_map = {
        source_id: len(MN.split_geosets(chunks[b"GEOS"])) + index
        for index, source_id in enumerate(HALO_GEOSET_IDS)
    }

    chunks[b"TEXS"] += _select_textures(halo_chunks[b"TEXS"])
    chunks[b"MTLS"] += _remap_materials(
        _select_entries(
            halo_chunks[b"MTLS"],
            HALO_MATERIAL_IDS,
        ),
        texture_map,
    )
    chunks[b"GEOS"] += _remap_geosets(
        selected_geosets,
        material_map,
        bone_map,
    )
    chunks[b"GEOA"] += _remap_geoset_animations(
        halo_chunks[b"GEOA"],
        geoset_map,
    )

    if b"GLBS" in chunks:
        raise ValueError("base model unexpectedly has global sequences")

    model_extents = _geometry_extents(chunks[b"GEOS"])
    struct.pack_into("<7f", chunks[b"MODL"], 340, *model_extents)
    sequence = bytearray(chunks[b"SEQS"][:132])
    struct.pack_into("<7f", sequence, 104, *model_extents)
    chunks[b"SEQS"] = bytes(sequence)

    ordered_tags = (
        b"VERS",
        b"MODL",
        b"SEQS",
        b"GLBS",
        b"MTLS",
        b"TEXS",
        b"TXAN",
        b"GEOS",
        b"GEOA",
        b"BONE",
        b"HELP",
        b"PIVT",
        b"PREM",
        b"PRE2",
    )
    return b"MDLX" + b"".join(
        tag + struct.pack("<I", len(chunks[tag])) + bytes(chunks[tag])
        for tag in ordered_tags
        if tag in chunks
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--halo", type=Path, default=DEFAULT_HALO)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    output = build_model(
        args.base.read_bytes(),
        args.halo.read_bytes(),
    )
    args.output.write_bytes(output)
    print("wrote %s: %d bytes" % (args.output, len(output)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
