"""Bake Warcraft III building pathing textures into the Warglaive runtime.

The JASS API exposes a unit collision radius but not the building pathing
texture used by normal movement.  This generator reads the standard Warcraft
III object tables and pathing textures and writes a deterministic JASS lookup
table between the managed markers in ``scripts/warglaive/f.j``.

The generated table uses the red channel of each pathing texture, which is
Warcraft III's ground-walkability mask.  The blue channel marks buildability
instead and must not be used for unit movement.  One texture pixel maps to one
32-unit pathing cell.
"""

from __future__ import annotations

import argparse
import io
import os
import re
from pathlib import Path

from PIL import Image

from collect_game_units import parse_slk_col
from war3mpq import MPQArchive


ROOT = Path(__file__).resolve().parents[2]
RUNTIME_PATH = ROOT / "scripts" / "warglaive" / "f.j"
BEGIN_MARKER = "// BEGIN GENERATED BUILDING FOOTPRINTS"
END_MARKER = "// END GENERATED BUILDING FOOTPRINTS"
UNIT_DATA_COLUMN = 21
MAX_FOOTPRINT_SIZE = 20
DEFAULT_GAME_DIR = Path(r"H:\Games\War3")


def find_game_dir(explicit: str | None) -> Path:
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    for variable in ("WC3_GAME", "WC3_GAME_ROOT", "WC3_CLASSIC_DIR"):
        value = os.environ.get(variable)
        if value:
            candidates.append(Path(value))
    candidates.extend(
        (
            DEFAULT_GAME_DIR,
            Path(r"C:\Program Files (x86)\Warcraft III"),
            Path(r"C:\Program Files\Warcraft III"),
        )
    )
    for candidate in candidates:
        if (candidate / "WAR3.MPQ").is_file() and (
            candidate / "War3x.mpq"
        ).is_file():
            return candidate
    raise SystemExit(
        "Warcraft III MPQ data was not found; pass --game <directory>."
    )


def read_merged_unit_data(game_dir: Path) -> dict[str, str]:
    merged: dict[str, str] = {}
    for filename in ("WAR3.MPQ", "War3x.mpq"):
        archive = MPQArchive(str(game_dir / filename))
        try:
            data = archive.read_file(r"units\unitdata.slk")
        finally:
            archive.close()
        if data is None:
            raise SystemExit(f"{filename}: missing units\\unitdata.slk")
        merged.update(parse_slk_col(data, UNIT_DATA_COLUMN))
    return merged


def read_pathing_textures(
    game_dir: Path, unit_textures: dict[str, str]
) -> dict[str, bytes]:
    wanted = {
        texture
        for texture in unit_textures.values()
        if texture and texture != "_"
    }
    textures: dict[str, bytes] = {}
    for filename in ("WAR3.MPQ", "War3x.mpq"):
        archive = MPQArchive(str(game_dir / filename))
        try:
            for texture in sorted(wanted - textures.keys()):
                data = archive.read_file(texture)
                if data:
                    textures[texture] = data
        finally:
            archive.close()
    return textures


def decode_footprint(data: bytes) -> tuple[int, int, list[int]]:
    image = Image.open(io.BytesIO(data)).convert("RGB")
    if image.width > MAX_FOOTPRINT_SIZE or image.height > MAX_FOOTPRINT_SIZE:
        raise ValueError(
            f"pathing texture is {image.width}x{image.height}, "
            f"maximum supported is {MAX_FOOTPRINT_SIZE}"
        )
    rows: list[int] = []
    for y in range(image.height):
        bits = 0
        for x in range(image.width):
            red, _green, _blue = image.getpixel((x, y))
            if red >= 128:
                bits |= 1 << x
        rows.append(bits)
    return image.width, image.height, rows


def valid_jass_id(unit_id: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_]{4}", unit_id))


def build_runtime_jass(game_dir: Path) -> str:
    unit_textures = read_merged_unit_data(game_dir)
    textures = read_pathing_textures(game_dir, unit_textures)
    missing = sorted(
        {
            texture
            for texture in unit_textures.values()
            if texture and texture != "_" and texture not in textures
        }
    )
    if missing:
        raise SystemExit(
            "missing pathing textures: " + ", ".join(missing[:8])
        )

    pattern_names = sorted(
        texture for texture in textures if texture in set(unit_textures.values())
    )
    pattern_by_name = {
        name: index for index, name in enumerate(pattern_names, start=1)
    }
    decoded = {
        name: decode_footprint(textures[name]) for name in pattern_names
    }

    lines = [
        BEGIN_MARKER,
        "function WGL_InitBuildingFootprints takes nothing returns nothing",
        f"    set WGL_BUILDING_FOOTPRINT_PATTERN_COUNT = {len(pattern_names)}",
    ]
    for bit in range(MAX_FOOTPRINT_SIZE):
        lines.append(
            f"    set WGL_BUILDING_BIT_VALUES[{bit}] = {1 << bit}"
        )
    for name in pattern_names:
        pattern = pattern_by_name[name]
        width, height, rows = decoded[name]
        lines.append(
            f"    set WGL_BUILDING_FOOTPRINT_WIDTH[{pattern}] = {width}"
        )
        lines.append(
            f"    set WGL_BUILDING_FOOTPRINT_HEIGHT[{pattern}] = {height}"
        )
        for row, bits in enumerate(rows):
            index = pattern * MAX_FOOTPRINT_SIZE + row
            lines.append(
                "    set WGL_BUILDING_FOOTPRINT_ROWS"
                f"[{index}] = {bits}"
            )

    mappings = []
    for unit_id, texture in unit_textures.items():
        if not valid_jass_id(unit_id) or texture not in pattern_by_name:
            continue
        mappings.append((unit_id, pattern_by_name[texture]))
    for unit_id, pattern in sorted(mappings):
        lines.append(
            "    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, "
            f"'{unit_id}', 0, {pattern})"
        )
    lines.append("endfunction")
    lines.append(END_MARKER)
    return "\n".join(lines)


def update_runtime(path: Path, generated: str) -> None:
    source = path.read_text(encoding="utf-8")
    block = "\n".join(
        [BEGIN_MARKER, *generated.splitlines()[1:-1], END_MARKER]
    )
    if BEGIN_MARKER in source or END_MARKER in source:
        start = source.index(BEGIN_MARKER)
        end = source.index(END_MARKER, start) + len(END_MARKER)
        source = (
            source[:start].rstrip()
            + "\n\n"
            + source[end:].lstrip("\r\n")
        )
    anchor = "function WGL_Init takes nothing returns nothing"
    if source.count(anchor) != 1:
        raise SystemExit(f"unexpected WGL_Init anchor in {path}")
    updated = source.replace(anchor, block + "\n\n" + anchor, 1)
    path.write_text(updated, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--game")
    parser.add_argument("--runtime", type=Path, default=RUNTIME_PATH)
    args = parser.parse_args()
    game_dir = find_game_dir(args.game)
    generated = build_runtime_jass(game_dir)
    update_runtime(args.runtime.resolve(), generated)
    print(
        f"updated {args.runtime}: "
        f"{generated.count('WGL_BUILDING_FOOTPRINT_WIDTH')} patterns"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
