from __future__ import annotations

import os
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
for _path in (HERE, DOCTOR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import war3mpq as W  # noqa: E402


INTERNAL_NAME = r"units\abilitydata.slk"

# Rows required by the ALAS Reforged backpack, talent, and item-browser
# integration. Older W3x2lni-style maps replace the entire base SLK, so
# missing rows make the engine ignore AIni/AEqu/ASde/ATal or an item's
# Atkj/Afoa cooldown definitions.
REQUIRED_ABILITY_IDS = (
    "AIni",
    "AInx",
    "AEqu",
    "ASde",
    "ATal",
    "Atkj",
    "Afoa",
)

_BASE_CACHE: dict[str, bytes] = {}


class AbilitySlkError(ValueError):
    pass


@dataclass(frozen=True)
class SylkRow:
    ident: str | None
    id_raw: str | None
    # Keys are case-folded column names; values keep their original SYLK
    # token so quoted strings and numeric cells round-trip unchanged.
    cells: dict[str, str]


@dataclass(frozen=True)
class SylkTable:
    columns: tuple[str, ...]
    rows: tuple[SylkRow, ...]


@dataclass(frozen=True)
class AbilitySlkPatch:
    local_path: Path
    internal_name: str
    stats: dict[str, object]


def _split_sylk_fields(line: str) -> list[str]:
    fields: list[str] = []
    current: list[str] = []
    quoted = False
    index = 0
    while index < len(line):
        char = line[index]
        if char == '"':
            current.append(char)
            if (
                quoted
                and index + 1 < len(line)
                and line[index + 1] == '"'
            ):
                current.append(line[index + 1])
                index += 2
                continue
            quoted = not quoted
        elif char == ";" and not quoted:
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
        index += 1
    fields.append("".join(current))
    return fields


def _unquote(token: str) -> str:
    if (
        len(token) >= 2
        and token[0] == '"'
        and token[-1] == '"'
    ):
        return token[1:-1].replace('""', '"')
    return token


def _quote(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def parse_sylk(data: bytes) -> SylkTable:
    text = data.decode("utf-8", "surrogateescape")
    current_x: int | None = None
    current_y: int | None = None
    header_cells: dict[int, str] = {}
    row_cells: dict[int, dict[int, str]] = {}

    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not raw_line.startswith("C;"):
            continue
        fields = _split_sylk_fields(raw_line)
        if fields and fields[0] == "C":
            fields = fields[1:]
        x = current_x
        y = current_y
        value: str | None = None
        for field in fields:
            if field.startswith("X") and field[1:].isdigit():
                x = int(field[1:])
            elif field.startswith("Y") and field[1:].isdigit():
                y = int(field[1:])
            elif field.startswith("K"):
                value = field[1:]
        if x is not None:
            current_x = x
        if y is not None:
            current_y = y
        if value is None or x is None or y is None:
            continue
        if y == 1:
            header_cells[x] = value
        elif y >= 2:
            row_cells.setdefault(y, {})[x] = value

    if not header_cells:
        raise AbilitySlkError("abilitydata.slk has no header row")

    x_to_column: dict[int, str] = {}
    columns: list[str] = []
    seen_columns: set[str] = set()
    for x in sorted(header_cells):
        name = _unquote(header_cells[x])
        if not name:
            continue
        folded = name.casefold()
        if folded in seen_columns:
            raise AbilitySlkError(
                "abilitydata.slk has duplicate column: " + name
            )
        seen_columns.add(folded)
        x_to_column[x] = name
        columns.append(name)

    if not columns:
        raise AbilitySlkError("abilitydata.slk has no named columns")

    id_x = sorted(x_to_column)[0]
    rows: list[SylkRow] = []
    for y in sorted(row_cells):
        values = row_cells[y]
        id_raw = values.get(id_x)
        ident = _unquote(id_raw) if id_raw else None
        if ident == "":
            ident = None
        cells = {}
        for x, raw in values.items():
            column = x_to_column.get(x)
            if column is None or x == id_x or raw == "":
                continue
            cells[column.casefold()] = raw
        if ident is None and not cells:
            continue
        rows.append(
            SylkRow(
                ident=ident,
                id_raw=id_raw if ident is not None else None,
                cells=cells,
            )
        )
    return SylkTable(columns=tuple(columns), rows=tuple(rows))


def write_sylk(table: SylkTable) -> bytes:
    columns = list(table.columns)
    if not columns:
        raise AbilitySlkError("cannot write an empty abilitydata.slk")
    lines = [
        "ID;PWXL;N;E",
        "B;X%d;Y1;D0" % len(columns),
    ]
    for x, column in enumerate(columns, 1):
        if x == 1:
            lines.append("C;X1;Y1;K%s" % _quote(column))
        else:
            lines.append("C;X%d;K%s" % (x, _quote(column)))

    next_y = 2
    for row in table.rows:
        written = False
        if row.ident is not None:
            raw_id = row.id_raw or _quote(row.ident)
            lines.append("C;Y%d;X1;K%s" % (next_y, raw_id))
            written = True
        for x, column in enumerate(columns, 1):
            if x == 1:
                continue
            raw = row.cells.get(column.casefold())
            if raw in (None, ""):
                continue
            if written:
                lines.append("C;X%d;K%s" % (x, raw))
            else:
                lines.append("C;Y%d;X%d;K%s" % (next_y, x, raw))
                written = True
        if written:
            next_y += 1

    lines[1] = "B;X%d;Y%d;D0" % (len(columns), next_y - 1)
    lines.append("E")
    text = "\r\n".join(lines) + "\r\n"
    return text.encode("utf-8", "surrogateescape")


def merge_required_ability_rows(
    map_slk: bytes,
    base_slk: bytes,
    required_ids: Iterable[str] = REQUIRED_ABILITY_IDS,
) -> tuple[bytes, dict[str, object]]:
    requested = tuple(dict.fromkeys(required_ids))
    map_table = parse_sylk(map_slk)
    map_ids = {
        row.ident.casefold(): row
        for row in map_table.rows
        if row.ident is not None
    }
    missing = [
        ident for ident in requested
        if ident.casefold() not in map_ids
    ]
    stats: dict[str, object] = {
        "missing_before": tuple(missing),
        "added_rows": (),
        "columns_before": len(map_table.columns),
        "columns_after": len(map_table.columns),
        "rows_before": sum(
            row.ident is not None for row in map_table.rows
        ),
        "rows_after": sum(
            row.ident is not None for row in map_table.rows
        ),
        "blank_rows": sum(
            row.ident is None for row in map_table.rows
        ),
        "bytes_before": len(map_slk),
        "bytes_after": len(map_slk),
    }
    if not missing:
        return map_slk, stats

    base_table = parse_sylk(base_slk)
    base_ids = {
        row.ident.casefold(): row
        for row in base_table.rows
        if row.ident is not None
    }
    unavailable = [
        ident for ident in missing
        if ident.casefold() not in base_ids
    ]
    if unavailable:
        raise AbilitySlkError(
            "base abilitydata.slk is missing required rows: "
            + ", ".join(unavailable)
        )

    # A modern 3.0 ability table needs its complete column set on every row.
    # Start from the current base table, preserve the map's old columns as
    # explicit overrides, and fill only columns that did not exist in the
    # legacy schema from the corresponding current base row.
    base_columns = list(base_table.columns)
    base_column_set = {column.casefold() for column in base_columns}
    map_column_set = {column.casefold() for column in map_table.columns}
    map_only_columns = [
        column
        for column in map_table.columns
        if column.casefold() not in base_column_set
    ]
    if map_only_columns:
        raise AbilitySlkError(
            "unsupported custom abilitydata columns: "
            + ", ".join(map_only_columns[:8])
        )

    base_by_code: dict[str, SylkRow] = {}
    for row in base_table.rows:
        if row.ident is None:
            continue
        code_raw = row.cells.get("code")
        if code_raw:
            base_by_code.setdefault(
                _unquote(code_raw).casefold(),
                row,
            )

    base_id_rows = [
        row for row in base_table.rows
        if row.ident is not None
    ]
    fallback_cells: dict[str, str] = {}
    for column in base_columns:
        key = column.casefold()
        values = [
            row.cells[key]
            for row in base_id_rows
            if key in row.cells
        ]
        if values and len(values) == len(base_id_rows):
            fallback_cells[key] = Counter(values).most_common(1)[0][0]

    def overlay(
        map_row: SylkRow,
        template_cells: dict[str, str],
    ) -> SylkRow:
        cells = {
            column: raw
            for column, raw in template_cells.items()
            if column not in map_column_set
        }
        for column, raw in map_row.cells.items():
            if column in map_column_set:
                cells[column] = raw
        return SylkRow(
            ident=map_row.ident,
            id_raw=map_row.id_raw,
            cells=cells,
        )

    rows: list[SylkRow] = []
    overridden = 0
    for base_row in base_table.rows:
        if base_row.ident is None:
            rows.append(base_row)
            continue
        map_row = map_ids.get(base_row.ident.casefold())
        if map_row is None:
            rows.append(base_row)
            continue
        rows.append(overlay(map_row, base_row.cells))
        overridden += 1

    map_only_rows: list[SylkRow] = []
    for map_row in map_table.rows:
        if map_row.ident is None:
            continue
        if map_row.ident.casefold() in base_ids:
            continue
        code_raw = map_row.cells.get("code")
        code = _unquote(code_raw).casefold() if code_raw else ""
        template = (
            base_ids.get(code)
            or base_by_code.get(code)
        )
        template_cells = (
            template.cells
            if template is not None
            else fallback_cells
        )
        projected = overlay(map_row, template_cells)
        rows.append(projected)
        map_only_rows.append(projected)

    merged = write_sylk(SylkTable(
        columns=tuple(base_columns),
        rows=tuple(rows),
    ))
    map_only = (
        {ident for ident in map_ids}
        - {ident for ident in base_ids}
    )
    stats.update({
        "added_rows": tuple(missing),
        "columns_after": len(base_columns),
        "rows_after": sum(
            row.ident is not None for row in rows
        ),
        "base_rows_added": len(base_ids) - overridden,
        "overridden_rows": overridden,
        "map_only_rows": len(map_only),
        "blank_rows": sum(
            row.ident is None for row in rows
        ),
        "bytes_after": len(merged),
    })
    return merged, stats


def _valid_game_root(path: Path) -> bool:
    return (
        (path / ".build.info").is_file()
        and (path / "Data" / "data").is_dir()
    )


def _resolve_game_root(game_root: Path | str | None = None) -> Path:
    candidates: list[Path] = []
    if game_root is not None:
        candidates.append(Path(game_root))
    for variable in ("WC3_GAME", "WC3_GAME_ROOT"):
        value = os.environ.get(variable, "").strip()
        if value:
            candidates.append(Path(value))
    candidates.extend((
        Path(r"H:\Games\Warcraft III"),
        Path(r"H:\Games\Warcraft III Reforged"),
        Path(r"C:\Program Files (x86)\Warcraft III"),
        Path(r"C:\Program Files\Warcraft III"),
    ))
    for candidate in candidates:
        try:
            resolved = candidate.expanduser().resolve()
        except OSError:
            continue
        if _valid_game_root(resolved):
            return resolved
    raise AbilitySlkError(
        "cannot locate Warcraft III CASC data to merge abilitydata.slk; "
        "set WC3_GAME"
    )


def load_base_abilitydata_slk(
    game_root: Path | str | None = None,
) -> bytes:
    root = _resolve_game_root(game_root)
    key = os.path.normcase(str(root))
    cached = _BASE_CACHE.get(key)
    if cached is not None:
        return cached
    from doctor.data.casc_wc3 import CascWC3

    casc = CascWC3(str(root))
    try:
        data = casc.read_wc3(INTERNAL_NAME)
    finally:
        casc.on_close()
    if not data:
        raise AbilitySlkError(
            "base Warcraft III CASC has no " + INTERNAL_NAME
        )
    _BASE_CACHE[key] = bytes(data)
    return _BASE_CACHE[key]


def read_archive_slk(archive_path: Path) -> bytes | None:
    archive = W.MPQArchive(str(archive_path))
    try:
        return archive.read_file(INTERNAL_NAME)
    finally:
        archive.close()


def prepare_archive_patch(
    archive_path: Path,
    staging_root: Path,
    *,
    required_ids: Iterable[str] = REQUIRED_ABILITY_IDS,
    base_slk: bytes | None = None,
) -> AbilitySlkPatch | None:
    current = read_archive_slk(archive_path)
    if current is None:
        return None
    source = base_slk
    if source is None:
        source = load_base_abilitydata_slk()
    merged, stats = merge_required_ability_rows(
        current,
        source,
        required_ids,
    )
    if not stats["added_rows"]:
        return None
    staging_root.mkdir(parents=True, exist_ok=True)
    local = staging_root / (archive_path.name + ".abilitydata.slk")
    local.write_bytes(merged)
    return AbilitySlkPatch(
        local_path=local,
        internal_name=INTERNAL_NAME,
        stats=stats,
    )


def verify_archive(
    archive_path: Path,
    required_ids: Iterable[str] = REQUIRED_ABILITY_IDS,
) -> None:
    data = read_archive_slk(archive_path)
    if data is None:
        raise AbilitySlkError(
            str(archive_path) + " lost " + INTERNAL_NAME
        )
    table = parse_sylk(data)
    present = {
        row.ident.casefold()
        for row in table.rows
        if row.ident is not None
    }
    missing = [
        ident for ident in required_ids
        if ident.casefold() not in present
    ]
    if missing:
        raise AbilitySlkError(
            str(archive_path)
            + " is still missing ability rows: "
            + ", ".join(missing)
        )
