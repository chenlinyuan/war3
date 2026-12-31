"""Merge legacy map-local ItemData.slk with the complete Reforged table."""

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

import reforged_ability_slk as SYLK  # noqa: E402
import war3mpq as W  # noqa: E402


INTERNAL_NAME = r"units\itemdata.slk"

# Generated equipment, backpacks, and talent point transactions use these
# native rows. A map-local ItemData.slk replaces the entire base table, so all
# three disappear when the map ships only custom Ixxx rows.
REQUIRED_ITEM_IDS = (
    "gcel",
    "ebac",
    "ttal",
)

_BASE_CACHE: dict[str, bytes] = {}


class ItemSlkError(ValueError):
    pass


@dataclass(frozen=True)
class ItemSlkPatch:
    local_path: Path
    internal_name: str
    stats: dict[str, object]


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return value[1:-1].replace('""', '"')
    return value


def merge_required_item_rows(
    map_slk: bytes,
    base_slk: bytes,
    required_ids: Iterable[str] = REQUIRED_ITEM_IDS,
) -> tuple[bytes, dict[str, object]]:
    requested = tuple(dict.fromkeys(required_ids))
    map_table = SYLK.parse_sylk(map_slk)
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
        "bytes_before": len(map_slk),
        "bytes_after": len(map_slk),
    }
    if not missing:
        return map_slk, stats

    base_table = SYLK.parse_sylk(base_slk)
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
        raise ItemSlkError(
            "base itemdata.slk is missing required rows: "
            + ", ".join(unavailable)
        )

    base_columns = list(base_table.columns)
    base_column_set = {column.casefold() for column in base_columns}
    map_columns = list(map_table.columns)
    map_column_set = {column.casefold() for column in map_columns}
    columns = base_columns + [
        column
        for column in map_columns
        if column.casefold() not in base_column_set
    ]

    base_by_class: dict[str, SYLK.SylkRow] = {}
    base_id_rows = [
        row for row in base_table.rows
        if row.ident is not None
    ]
    for row in base_id_rows:
        class_raw = row.cells.get("class")
        if class_raw:
            base_by_class.setdefault(
                _unquote(class_raw).casefold(),
                row,
            )
    fallback_cells: dict[str, str] = {}
    for column in base_columns:
        key = column.casefold()
        values = [
            row.cells[key]
            for row in base_id_rows
            if key in row.cells
        ]
        if len(values) == len(base_id_rows) and values:
            fallback_cells[key] = Counter(values).most_common(1)[0][0]

    def overlay(
        map_row: SYLK.SylkRow,
        template_cells: dict[str, str],
    ) -> SYLK.SylkRow:
        cells = {
            column.casefold(): raw
            for column, raw in template_cells.items()
            if column.casefold() not in map_column_set
        }
        for column, raw in map_row.cells.items():
            if column in map_column_set or column in base_column_set:
                cells[column] = raw
        return SYLK.SylkRow(
            ident=map_row.ident,
            id_raw=map_row.id_raw,
            cells=cells,
        )

    rows: list[SYLK.SylkRow] = []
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

    map_only = 0
    for map_row in map_table.rows:
        if map_row.ident is None:
            continue
        if map_row.ident.casefold() in base_ids:
            continue
        class_raw = map_row.cells.get("class")
        class_key = _unquote(class_raw).casefold() if class_raw else ""
        template = base_by_class.get(class_key)
        template_cells = template.cells if template is not None else fallback_cells
        rows.append(overlay(map_row, template_cells))
        map_only += 1

    merged = SYLK.write_sylk(
        SYLK.SylkTable(
            columns=tuple(columns),
            rows=tuple(rows),
        )
    )
    stats.update({
        "added_rows": tuple(missing),
        "columns_after": len(columns),
        "rows_after": sum(
            row.ident is not None for row in rows
        ),
        "base_rows_added": len(base_ids) - overridden,
        "overridden_rows": overridden,
        "map_only_rows": map_only,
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
    raise ItemSlkError(
        "cannot locate Warcraft III CASC data to merge itemdata.slk; "
        "set WC3_GAME"
    )


def load_base_itemdata_slk(
    game_root: Path | str | None = None,
) -> bytes:
    root = _resolve_game_root(game_root)
    key = os.path.normcase(str(root))
    cached = _BASE_CACHE.get(key)
    if cached is not None:
        return cached
    from doctor.data.casc_wc3 import CascWC3

    casc = CascWC3(str(root))
    data = casc.read_wc3(INTERNAL_NAME)
    if not data:
        raise ItemSlkError(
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
    required_ids: Iterable[str] = REQUIRED_ITEM_IDS,
    base_slk: bytes | None = None,
) -> ItemSlkPatch | None:
    current = read_archive_slk(archive_path)
    if current is None:
        return None
    source = base_slk
    if source is None:
        source = load_base_itemdata_slk()
    merged, stats = merge_required_item_rows(
        current,
        source,
        required_ids,
    )
    if not stats["added_rows"]:
        return None
    staging_root.mkdir(parents=True, exist_ok=True)
    local = staging_root / (archive_path.name + ".itemdata.slk")
    local.write_bytes(merged)
    return ItemSlkPatch(
        local_path=local,
        internal_name=INTERNAL_NAME,
        stats=stats,
    )


def verify_archive(
    archive_path: Path,
    required_ids: Iterable[str] = REQUIRED_ITEM_IDS,
) -> None:
    data = read_archive_slk(archive_path)
    if data is None:
        raise ItemSlkError(
            str(archive_path) + " lost " + INTERNAL_NAME
        )
    table = SYLK.parse_sylk(data)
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
        raise ItemSlkError(
            str(archive_path)
            + " is still missing item rows: "
            + ", ".join(missing)
        )
