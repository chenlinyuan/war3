"""Dynamic object-ID allocation and remapping for generated map content."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
DOCTOR = HERE.parent / "_devos-map-doctor" / "devos-map-doctor-main"
if str(DOCTOR) not in sys.path:
    sys.path.insert(0, str(DOCTOR))

from doctor.data import objects as DOBJ  # noqa: E402


ID_RE = re.compile(r"^[0-9A-Za-z]{4}$")
LEVEL_EXTENSIONS = frozenset(("w3a", "w3q"))
OBJECT_EXTENSIONS = frozenset(("w3a", "w3t", "w3u", "w3h", "w3q"))


def _object_data_bytes(
    raw: bytes,
    extension: str,
    label: str = "(bytes)",
):
    ext = extension.lower().lstrip(".")
    with_levels = DOBJ.uses_levels_for_data(raw, "data." + ext)
    version, entries, consumed = DOBJ.read_objects_bytes(
        raw,
        with_levels,
        fname=label,
        with_end=True,
    )
    if consumed != len(raw):
        raise ValueError(
            "%s: trailing object bytes after ID scan" % label
        )
    return raw, version, entries, with_levels


def _object_data(path: Path, extension: str):
    return _object_data_bytes(
        path.read_bytes(),
        extension,
        path.name,
    )


def used_ids_in_bytes(data: bytes, extension: str) -> set[str]:
    _raw, _version, entries, _with_levels = _object_data_bytes(
        data,
        extension,
    )
    found: set[str] = set()
    for _table, old, new, _mods in entries:
        for ident in (old, new):
            ident = ident.replace("\0", "")
            if ID_RE.fullmatch(ident):
                found.add(ident)
    return found


def used_ids_in_file(path: Path, extension: str) -> set[str]:
    return used_ids_in_bytes(path.read_bytes(), extension)


def object_ids_in_file(path: Path, extension: str) -> set[str]:
    _raw, _version, entries, _with_levels = _object_data(
        path,
        extension,
    )
    return {
        new.replace("\0", "")
        for _table, _old, new, _mods in entries
        if ID_RE.fullmatch(new.replace("\0", ""))
    }


def _candidate_ids(prefix: str):
    for value in (
        *range(0xF00, 0x1000),
        *range(0x800, 0xF00),
        *range(0x000, 0x800),
    ):
        yield prefix + "%03X" % value


def allocate_ids(
    collisions: set[str] | list[str],
    unavailable: set[str] | list[str],
) -> dict[str, str]:
    blocked = set(unavailable)
    mapping: dict[str, str] = {}
    for old in sorted(collisions):
        if not ID_RE.fullmatch(old):
            raise ValueError("cannot allocate invalid object ID %r" % old)
        replacement = next(
            (
                candidate
                for candidate in _candidate_ids(old[0])
                if candidate not in blocked
            ),
            None,
        )
        if replacement is None:
            raise ValueError(
                "could not allocate a free %s object ID" % old[0]
            )
        mapping[old] = replacement
        blocked.add(replacement)
    return mapping


def generated_object_ids(paths) -> set[str]:
    """Return all custom/override object IDs from generated object files."""
    found: set[str] = set()
    for raw_path in paths:
        path = Path(raw_path)
        extension = path.suffix.lower().lstrip(".")
        if extension not in OBJECT_EXTENSIONS:
            raise ValueError(
                "unsupported generated object extension: " + path.name
            )
        found.update(object_ids_in_file(path, extension))
    return found


def prepare_mapping(
    occupied: set[str] | list[str],
    generated_paths,
    provided: dict[str, str] | None = None,
) -> dict[str, str]:
    """Allocate dynamic remaps for every generated ID occupied by the source.

    ``provided`` contains mappings that a generator already applied to its
    objects and scripts.  Its targets remain preferred, but are moved again
    when another generated object maps onto an occupied source ID.
    """
    source_ids = set(occupied)
    generated_ids = generated_object_ids(generated_paths)
    result = dict(provided or {})
    final_generated = {
        result.get(ident, ident)
        for ident in generated_ids
    }
    blocked = (
        source_ids
        | generated_ids
        | final_generated
        | set(result.values())
    )
    allocated = allocate_ids(
        final_generated & source_ids,
        blocked,
    )
    for old, target in list(result.items()):
        if target in allocated:
            result[old] = allocated[target]
    for old, new in allocated.items():
        if old in result and result[old] != new:
            raise ValueError(
                "conflicting generated ID mapping for " + old
            )
        result[old] = new
    return result


def _remap_value(value: object, mapping: dict[str, str]) -> object:
    if not isinstance(value, (bytes, bytearray)):
        return value
    text = bytes(value).decode("latin-1")
    parts = text.split(",")
    updated = ",".join(mapping.get(part, part) for part in parts)
    if updated == text:
        return value
    return updated.encode("latin-1")


def remap_object_bytes(
    data: bytes,
    extension: str,
    mapping: dict[str, str],
) -> tuple[bytes, bool]:
    changed_mapping = {
        old: new
        for old, new in mapping.items()
        if old != new
    }
    if not changed_mapping:
        return data, False
    raw, version, entries, with_levels = _object_data_bytes(
        data,
        extension,
    )
    output = []
    changed = False
    for table, old, new, mods in entries:
        ident = new.replace("\0", "")
        mapped_ident = changed_mapping.get(ident, ident)
        if mapped_ident != ident:
            new = mapped_ident.ljust(4, "\0")
            changed = True
        updated_mods = []
        for mod in mods:
            updated_value = _remap_value(mod[4], changed_mapping)
            if updated_value != mod[4]:
                changed = True
                mod = (
                    mod[0],
                    mod[1],
                    mod[2],
                    mod[3],
                    updated_value,
                    *mod[5:],
                )
            updated_mods.append(mod)
        output.append((table, old, new, updated_mods))
    if not changed:
        return data, False
    return (
        DOBJ.write_objects_bytes(version, output, with_levels),
        True,
    )


def remap_object_file(
    path: Path,
    extension: str,
    mapping: dict[str, str],
) -> bool:
    data, changed = remap_object_bytes(
        path.read_bytes(),
        extension,
        mapping,
    )
    if changed:
        path.write_bytes(data)
    return changed


def remap_script_text(text: str, mapping: dict[str, str]) -> str:
    updated = text
    for old, new in sorted(
        mapping.items(),
        key=lambda item: item[0],
    ):
        if old == new:
            continue
        updated = re.sub(
            r"(?<![0-9A-Za-z_-])" + re.escape(old)
            + r"(?![0-9A-Za-z_-])",
            new,
            updated,
        )
    return updated


def remap_script_bytes(
    data: bytes,
    mapping: dict[str, str],
) -> bytes:
    if not mapping:
        return data
    text = data.decode("latin-1")
    return remap_script_text(text, mapping).encode("latin-1")


def remap_script_tree(
    root: Path,
    mapping: dict[str, str],
) -> int:
    changed = 0
    for path in sorted(root.glob("*.j")):
        text = path.read_text(encoding="utf-8")
        updated = remap_script_text(text, mapping)
        if updated == text:
            continue
        path.write_text(updated, encoding="utf-8", newline="\n")
        changed += 1
    return changed


def write_id_map(
    path: Path,
    mapping: dict[str, str],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            dict(sorted(mapping.items())),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
