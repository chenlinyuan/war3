#!/usr/bin/env python3
"""Scale the shared Frostmourne ground model to 1.5x without changing behavior."""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(DOCTOR))

from doctor.models import mdxgroups  # noqa: E402
from doctor.models import mdxnodes  # noqa: E402


DEFAULT_MODEL = ROOT / "heroes" / "frostmourne" / "assets" / "Frostmourne.mdx"
SCALE = 1.5
ORIGINAL_Z_SPAN = 126.56701278686523
SCALE_TOLERANCE = 0.01


def _read_chunks(data: bytes) -> list[list[object]]:
    if not data.startswith(b"MDLX"):
        raise ValueError("not an MDX model")
    chunks: list[list[object]] = []
    position = 4
    while position < len(data):
        if position + 8 > len(data):
            raise ValueError("truncated MDX chunk header")
        tag = data[position:position + 4]
        size = struct.unpack_from("<I", data, position + 4)[0]
        start = position + 8
        end = start + size
        if end > len(data):
            raise ValueError("truncated MDX chunk " + tag.decode("latin-1"))
        chunks.append([tag, bytearray(data[start:end])])
        position = end
    return chunks


def _write_chunks(chunks: list[list[object]]) -> bytes:
    return b"MDLX" + b"".join(
        bytes(tag) + struct.pack("<I", len(body)) + bytes(body)
        for tag, body in chunks
    )


def _unique_chunk(chunks: list[list[object]], tag: bytes) -> int:
    matches = [
        index
        for index, (name, _body) in enumerate(chunks)
        if name == tag
    ]
    if len(matches) != 1:
        raise ValueError(
            f"expected one {tag.decode('latin-1')} chunk, found {len(matches)}"
        )
    return matches[0]


def _model_z_span(data: bytes) -> float:
    chunks = _read_chunks(data)
    geos_index = _unique_chunk(chunks, b"GEOS")
    z_values: list[float] = []
    for raw in mdxnodes.split_geosets(chunks[geos_index][1]):
        vertices = mdxgroups.geoset_full(raw)["vrtx"]
        z_values.extend(vertices[2::3])
    if not z_values:
        raise ValueError("model has no geoset vertices")
    return max(z_values) - min(z_values)


def _scale_geosets(body: bytes, scale: float) -> bytes:
    output = bytearray()
    for raw in mdxnodes.split_geosets(body):
        geoset = mdxgroups.geoset_full(raw)
        scaled_vertices = [
            value * scale for value in geoset["vrtx"]
        ]
        geoset["vrtx"] = scaled_vertices
        geoset["ext"] = mdxgroups.extents_of(scaled_vertices)
        sequence_extents = geoset["seqext"]
        if len(sequence_extents) % 28:
            raise ValueError("geoset sequence extents are misaligned")
        for offset in range(0, len(sequence_extents), 28):
            values = struct.unpack_from("<7f", sequence_extents, offset)
            struct.pack_into(
                "<7f",
                sequence_extents,
                offset,
                *[value * scale for value in values],
            )
        geoset["seqext"] = bytes(sequence_extents)
        output += mdxgroups.build_geoset(geoset)
    return bytes(output)


def _scale_pre2(body: bytes, scale: float) -> bytes:
    output = bytearray(body)
    position = 0
    while position < len(output):
        total = struct.unpack_from("<I", output, position)[0]
        if total < 271 or position + total > len(output):
            raise ValueError("invalid PRE2 entry")
        generic_size = struct.unpack_from("<I", output, position + 4)[0]
        fixed = position + 4 + generic_size
        speed, variation, latitude, gravity, life, rate, width, length = (
            struct.unpack_from("<8f", output, fixed)
        )
        struct.pack_into(
            "<8f",
            output,
            fixed,
            speed * scale,
            variation,
            latitude,
            gravity * scale,
            life,
            rate,
            width * scale,
            length * scale,
        )
        scaling = struct.unpack_from("<3f", output, fixed + 95)
        struct.pack_into(
            "<3f",
            output,
            fixed + 95,
            *[value * scale for value in scaling],
        )
        position += total
    return bytes(output)


def scale_model(data: bytes, scale: float = SCALE) -> bytes:
    chunks = _read_chunks(data)
    version = next(
        (
            struct.unpack_from("<I", body, 0)[0]
            for tag, body in chunks
            if tag == b"VERS"
        ),
        None,
    )
    if version != 800:
        raise ValueError(f"expected v800 ground model, got {version!r}")
    if b"KGTR" in data or b"KGSC" in data:
        raise ValueError("ground model contains translation/scale tracks")

    geos_index = _unique_chunk(chunks, b"GEOS")
    pivots_index = _unique_chunk(chunks, b"PIVT")
    modl_index = _unique_chunk(chunks, b"MODL")
    sequences_index = _unique_chunk(chunks, b"SEQS")
    pre2_index = _unique_chunk(chunks, b"PRE2")

    chunks[geos_index][1] = _scale_geosets(
        chunks[geos_index][1],
        scale,
    )

    pivots = bytearray(chunks[pivots_index][1])
    if len(pivots) % 12:
        raise ValueError("PIVT is not a three-float table")
    for offset in range(0, len(pivots), 12):
        values = struct.unpack_from("<3f", pivots, offset)
        struct.pack_into(
            "<3f",
            pivots,
            offset,
            *[value * scale for value in values],
        )
    chunks[pivots_index][1] = pivots

    modl = bytearray(chunks[modl_index][1])
    if len(modl) < 368:
        raise ValueError("MODL is too short for model extents")
    modl_extents = struct.unpack_from("<7f", modl, 340)
    struct.pack_into(
        "<7f",
        modl,
        340,
        *[value * scale for value in modl_extents],
    )
    chunks[modl_index][1] = modl

    sequences = bytearray(chunks[sequences_index][1])
    if len(sequences) % 132:
        raise ValueError("SEQS is not a fixed-size MDX sequence table")
    for offset in range(0, len(sequences), 132):
        extents = struct.unpack_from("<7f", sequences, offset + 104)
        struct.pack_into(
            "<7f",
            sequences,
            offset + 104,
            *[value * scale for value in extents],
        )
    chunks[sequences_index][1] = sequences

    chunks[pre2_index][1] = _scale_pre2(chunks[pre2_index][1], scale)
    return _write_chunks(chunks)


def patch_model(data: bytes) -> bytes:
    span = _model_z_span(data)
    if abs(span - ORIGINAL_Z_SPAN * SCALE) <= SCALE_TOLERANCE:
        return data
    if abs(span - ORIGINAL_Z_SPAN) <= SCALE_TOLERANCE:
        return scale_model(data, SCALE)
    raise ValueError(
        "unexpected Frostmourne model height: "
        f"{span:.5f} (expected {ORIGINAL_Z_SPAN:.5f} or "
        f"{ORIGINAL_Z_SPAN * SCALE:.5f})"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("model", nargs="?", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()
    source = args.model.resolve()
    original = source.read_bytes()
    patched = patch_model(original)
    source.write_bytes(patched)
    print(
        f"{source}: {_model_z_span(original):.3f} -> "
        f"{_model_z_span(patched):.3f} height"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
