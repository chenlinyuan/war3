#!/usr/bin/env python3
"""Add Frostmourne and the Warglaive to a JASS campaign.

This is the JASS counterpart of the Lua item/skill pipeline.  It merges
``I105`` and ``I106`` plus their abilities into the campaign and every chapter,
injects their runtime modules, and patches the item browser with stable ASCII
aliases.  Use it before the campaign's normal item-browser build and chapter
injection steps.

This module provides the weapon object/script/asset helpers used by
``port_alas_jass_campaign.py``. Its CLI only patches an already built browser:

    python port_weapon_campaign.py browser --work maps/port/<campaign>
"""

from __future__ import annotations

import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(DOCTOR))

import merge_w3obj as M  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402

PY = sys.executable
FROST_DIR = ROOT / "scripts" / "frostmourne"
WGL_DIR = ROOT / "scripts" / "warglaive"
WARGLAIVE_PERF_MODES = {
    "auto": b"WGL_PERF_MODE_AUTO",
    "low": b"WGL_PERF_MODE_LOW",
    "default": b"WGL_PERF_MODE_DEFAULT",
    "high": b"WGL_PERF_MODE_HIGH",
    "ultra": b"WGL_PERF_MODE_ULTRA",
}
DEFAULT_OBJECT_SOURCE = (
    ROOT / "maps" / "port" / "lost_temple_30"
    / "LostTempleLV_BladeMaster30.w3x"
)

WEAPON_ABILITIES = (
    "A105", "A106", "A107", "A108", "A109", "A110",
    "A111", "A113", "A116", "A117", "A118", "A11A", "A170", "A171",
)
WEAPON_ASSETS = (
    ITEM.DEMON_WARGLAIVE_ICON,
    ITEM.DEMON_WARGLAIVE_DISABLED,
    ITEM.GARREK_CHARGE_ICON,
    ITEM.GARREK_CHARGE_DISABLED,
)

# UnitData Profile fields that select the alternate model geosets, bones, and
# attachment links used by metamorphosis forms. The gameplay-only custom trail
# dummy must carry these fields or alternate forms sharing the base MDX path
# render in their normal form.
TRAIL_VISUAL_FIELD_SOURCES = {
    "uani": "animprops",
    "ubpr": "boneprops",
    "uaap": "attachmentanimprops",
    "ualp": "attachmentlinkprops",
}


def _read_unit_entries(path: Path) -> list[tuple]:
    suffix = path.suffix.lower()
    if suffix == ".w3u":
        data = path.read_bytes()
    elif suffix in {".w3x", ".w3m", ".w3n"}:
        archive = W.MPQArchive(str(path))
        try:
            data = archive.read_file("war3map.w3u") or b""
        finally:
            archive.close()
    else:
        raise SystemExit("unsupported unit object source: " + str(path))
    if not data:
        return []
    _version, entries, consumed = DOBJ.read_objects_bytes(
        data, False, fname=path.name, with_end=True
    )
    if data[consumed:].strip(b"\0"):
        raise SystemExit(
            "%s: parser left trailing bytes" % path.name
        )
    return entries


def _decode_unit_text(value: object) -> str:
    if isinstance(value, bytes):
        return value.rstrip(b"\0").decode("utf-8", "replace")
    return str(value)


def _normalise_model_path(model: str) -> str:
    value = model.strip()
    if not value or value.casefold() in {"none", "-", "_"}:
        return ""
    if not value.lower().endswith((".mdx", ".mdl")):
        value += ".mdx"
    return value


def _is_hero_row(row: dict | None) -> bool:
    return bool(
        row
        and str(row.get("primary", "")).upper() in {"STR", "AGI", "INT"}
    )


def _hero_model_stats(
    row: dict | None,
) -> tuple[str, float, tuple[tuple[str, str], ...]] | None:
    if not _is_hero_row(row):
        return None
    model = _normalise_model_path(str(row.get("file", "")))
    if not model:
        return None
    try:
        scale = float(row.get("modelscale", "1"))
    except (TypeError, ValueError):
        scale = 1.0
    visual = []
    for field, source_key in TRAIL_VISUAL_FIELD_SOURCES.items():
        value = str(row.get(source_key, "")).strip()
        if value:
            visual.append((field, value))
    return model, scale if scale > 0.0 else 1.0, tuple(sorted(visual))


def _uses_alternate_animation(
    visual_fields: tuple[tuple[str, str], ...],
) -> bool:
    for field, value in visual_fields:
        if field != "uani":
            continue
        tokens = value.casefold().replace(",", " ").split()
        return any(token.startswith("alternate") for token in tokens)
    return False


def trail_hero_models(
    trail_sources: list[Path] | None = None,
    game: object | None = None,
) -> dict[str, tuple[str, float, tuple[tuple[str, str], ...]]]:
    if game is None:
        game = DOBJ.GameBase(locale="zhcn", balance=None)
    rows = game.table("unit")
    lower_rows = {
        unit_id.casefold(): row for unit_id, row in rows.items()
    }
    result: dict[str, tuple[str, float, tuple[tuple[str, str], ...]]] = {}
    for unit_id, row in rows.items():
        stats = _hero_model_stats(row)
        if stats is not None:
            result[unit_id] = stats

    for source in trail_sources or []:
        for _table, old, new, mods in _read_unit_entries(source):
            old_id = str(old).replace("\0", "")
            ident = str(new).replace("\0", "") or old_id
            base_row = lower_rows.get(old_id.casefold())
            builtin_row = rows.get(ident) or lower_rows.get(
                ident.casefold()
            )
            if not (_is_hero_row(base_row) or _is_hero_row(builtin_row)):
                continue
            reference = (
                builtin_row if _is_hero_row(builtin_row) else base_row
            )
            stats = _hero_model_stats(reference)
            model, scale, visual_items = (
                stats if stats is not None else ("", 1.0, ())
            )
            visual = dict(visual_items)
            for field, _kind, _level, _column, value, _end in mods:
                if field == "umdl":
                    candidate = _normalise_model_path(
                        _decode_unit_text(value)
                    )
                    if candidate:
                        model = candidate
                elif field == "usca":
                    try:
                        candidate_scale = float(value)
                    except (TypeError, ValueError):
                        continue
                    if candidate_scale > 0.0:
                        scale = candidate_scale
                elif field in TRAIL_VISUAL_FIELD_SOURCES:
                    candidate = _decode_unit_text(value).strip()
                    if candidate:
                        visual[field] = candidate
                    else:
                        visual.pop(field, None)
            if model:
                result[ident] = (
                    model,
                    scale,
                    tuple(sorted(visual.items())),
                )

    if not result:
        raise SystemExit("unexpected empty trail hero roster")
    return result


def text_mod(field: str, value: str):
    return (field, 3, 0, 0, value.encode("utf-8"), b"\0\0\0\0")


def int_mod(field: str, value: int):
    return (field, 0, 0, 0, value, b"\0\0\0\0")


def real_mod(field: str, value: float):
    return (field, 1, 0, 0, value, b"\0\0\0\0")


def _model_lookup_key(model: str) -> str:
    return model.strip().replace("/", "\\").casefold()


def _model_path_candidates(model: str) -> tuple[str, ...]:
    value = model.strip().replace("/", "\\")
    candidates = []
    if value:
        candidates.append(value)
    stripped = value.lstrip("\\")
    if stripped and stripped != value:
        candidates.append(stripped)
    return tuple(candidates)


CHARGE_ANIMATION_PRIORITY = (
    "walk",
    "spell",
    "attack slam",
    "stand ready",
    "stand",
    "attack",
)


def _mdx_sequence_records(
    data: bytes | None,
) -> list[tuple[str, bool]]:
    if not data or data[:4] != b"MDLX":
        return []
    records = []
    pos = 4
    while pos + 8 <= len(data):
        tag = data[pos:pos + 4]
        size = struct.unpack_from("<I", data, pos + 4)[0]
        if pos + 8 + size > len(data):
            break
        body = data[pos + 8:pos + 8 + size]
        pos += 8 + size
        if tag != b"SEQS":
            continue
        for offset in range(0, len(body) - 131, 132):
            name = (
                body[offset:offset + 80]
                .split(b"\0", 1)[0]
                .decode("latin1", "replace")
                .strip()
                .lower()
            )
            if not name:
                continue
            non_looping = (
                struct.unpack_from("<I", body, offset + 92)[0] != 0
            )
            records.append((name, non_looping))
        break
    return records


def _is_alternate_sequence(name: str) -> bool:
    return name.endswith(" alternate")


def _sequence_base_name(name: str) -> str:
    if _is_alternate_sequence(name):
        return name[: -len(" alternate")]
    return name


def _matches_sequence_category(base_name: str, category: str) -> bool:
    return (
        base_name == category
        or base_name.startswith(category + " ")
        or base_name.startswith(category + " -")
    )


def _select_charge_record(
    records: list[tuple[str, bool]],
) -> tuple[str, bool] | None:
    for category in CHARGE_ANIMATION_PRIORITY:
        candidates = [
            record
            for record in records
            if _matches_sequence_category(
                _sequence_base_name(record[0]), category
            )
        ]
        if not candidates:
            continue
        non_looping = [record for record in candidates if record[1]]
        looping = [record for record in candidates if not record[1]]
        for group in (non_looping, looping):
            exact = [
                record
                for record in group
                if _sequence_base_name(record[0]) == category
            ]
            if exact:
                return exact[0]
            if group:
                return group[0]
    return None


def _charge_animation_from_mdx(
    data: bytes | None,
    use_alternate: bool = False,
) -> str:
    records = _mdx_sequence_records(data)
    if not records:
        return "attack"
    alternate_records = [
        record for record in records if _is_alternate_sequence(record[0])
    ]
    base_records = [
        record for record in records
        if not _is_alternate_sequence(record[0])
    ]
    pool = (
        alternate_records
        if use_alternate and alternate_records
        else base_records
    )
    charge = _select_charge_record(pool)
    if charge is None and use_alternate:
        charge = _select_charge_record(records)
    if charge is None:
        return "attack"
    return charge[0]


def _model_charge_animation(
    model: str,
    game: object,
    packaged_data: bytes | None = None,
    use_alternate: bool = False,
) -> str:
    data = packaged_data
    if not data:
        try:
            data = game.casc.read_wc3(model)
        except Exception:
            return "attack"
    return _charge_animation_from_mdx(data, use_alternate)


def _read_packaged_models(
    models: list[str] | tuple[str, ...] | set[str],
    sources: list[Path] | tuple[Path, ...],
) -> dict[str, bytes]:
    """Read imported map/chapter MDX overrides before falling back to CASC."""
    pending = {
        _model_lookup_key(model): model
        for model in models
        if model
    }
    result: dict[str, bytes] = {}
    if not pending:
        return result
    for source in sources:
        if source.suffix.lower() not in {".w3x", ".w3m", ".w3n"}:
            continue
        if not pending:
            break
        archive = W.MPQArchive(str(source))
        try:
            for key, model in list(pending.items()):
                for candidate in _model_path_candidates(model):
                    try:
                        data = archive.read_file(candidate)
                    except Exception:
                        data = None
                    if data and data[:4] == b"MDLX":
                        result[key] = data
                        pending.pop(key, None)
                        break
        finally:
            archive.close()
    return result


def prepare_trail_dummies(
    work: Path,
    object_source: Path,
    trail_sources: list[Path] | None = None,
) -> tuple[Path, dict[str, str]]:
    out_dir = work / "_weapon_objects"
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = []
    seen_sources: set[str] = set()
    for source in [object_source, *(trail_sources or [])]:
        key = str(source.resolve()).casefold()
        if key in seen_sources:
            continue
        seen_sources.add(key)
        sources.append(source)

    game = DOBJ.GameBase(locale="zhcn", balance=None)
    used = {
        unit_id.casefold()
        for unit_id in game.table("unit")
    }
    for source in sources:
        used.update(
            str(entry[2]).replace("\0", "").casefold()
            for entry in _read_unit_entries(source)
        )

    hero_models = trail_hero_models(sources, game)
    packaged_models = _read_packaged_models(
        [entry[0] for entry in hero_models.values()],
        [
            *(trail_sources or []),
            object_source,
        ],
    )
    allocated = []
    for number in range(1000):
        candidate = f"x{number:03d}"
        if candidate.casefold() not in used:
            allocated.append(candidate)
            if len(allocated) == len(hero_models):
                break
    if len(allocated) != len(hero_models):
        raise SystemExit("cannot allocate generic charge trail dummy IDs")

    mapping = {}
    alternate_animations = {}
    charge_animations = {}
    animation_cache = {}
    entries = []
    for hero_id, dummy_id in zip(sorted(hero_models), allocated):
        model, scale, visual_fields = hero_models[hero_id]
        mods = [
            text_mod("unam", f"charge trail {hero_id}"),
            text_mod("umdl", model),
            real_mod("usca", scale),
        ]
        for field, value in visual_fields:
            mods.append(text_mod(field, value))
        # Hero models carry FPT footprint events that walk animations trigger.
        # Keep trail dummies hovering in a stand pose without any ground splat
        # or unit shadow so afterimages cannot leave extra footprints.
        mods.extend([
            text_mod("umvt", "hover"),
            int_mod("umvs", 0),
            real_mod("umvh", 0.0),
            int_mod("ufoo", 0),
            text_mod("utyp", ""),
            text_mod("uabi", "Aloc,Avul"),
            real_mod("ucol", 0.0),
            text_mod("uubs", ""),
            text_mod("ushu", ""),
            real_mod("ushw", 0.0),
            real_mod("ushh", 0.0),
            text_mod("usei", ""),
        ])
        entries.append((1, "ewsp", dummy_id, tuple(mods)))
        mapping[hero_id] = dummy_id
        uses_alternate = _uses_alternate_animation(visual_fields)
        alternate_animations[hero_id] = 1 if uses_alternate else 0
        model_key = _model_lookup_key(model)
        cache_key = (model_key, uses_alternate)
        if cache_key not in animation_cache:
            animation_cache[cache_key] = _model_charge_animation(
                model,
                game,
                packaged_models.get(model_key),
                uses_alternate,
            )
        charge_animations[hero_id] = animation_cache[cache_key]
    w3u_path = out_dir / "trail_dummy_units.w3u"
    w3u_path.write_bytes(DOBJ.write_objects_bytes(2, entries, False))
    table_path = out_dir / "warglaive_dummy_table.j"
    lines = ["function WGL_InitDummyTable takes nothing returns nothing"]
    for hero_id, dummy_id in sorted(mapping.items()):
        lines.append(
            f"    call SaveInteger(WGL_DUMMY_HT, '{hero_id}', 0, '{dummy_id}')"
        )
        lines.append(
            f"    call SaveInteger(WGL_DUMMY_HT, '{hero_id}', 1, "
            f"{alternate_animations[hero_id]})"
        )
        animation = charge_animations[hero_id]
        animation = animation.replace("\\", "\\\\").replace('"', '\\"')
        lines.append(
            f"    call SaveStr(WGL_DUMMY_HT, '{hero_id}', 2, "
            f'"{animation}")'
        )
    lines.append("endfunction")
    table_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return w3u_path, mapping


def run(args: list[object], env: dict[str, str] | None = None) -> None:
    text = [str(value) for value in args]
    print(">>>", " ".join(text), flush=True)
    if subprocess.run(text, env=env).returncode:
        raise SystemExit("command failed: " + " ".join(text))


def replace_rawcode(text: str, old_id: str, new_id: str) -> str:
    return text.replace("'%s'" % old_id, "'%s'" % new_id)


def build_warglaive_module(
    work: Path,
    item_id: str,
    *,
    debug_logging: bool = False,
    perf_mode: str | None = None,
) -> Path:
    output = work / "warglaive"
    output.mkdir(parents=True, exist_ok=True)
    old = b"'I106'"
    new = ("'%s'" % item_id).encode("ascii")
    selected_perf_mode = (
        os.environ.get("ALAS_WARGLAIVE_PERF_MODE", "")
        if perf_mode is None
        else str(perf_mode)
    ).strip().lower()
    if selected_perf_mode and selected_perf_mode not in WARGLAIVE_PERF_MODES:
        raise SystemExit(
            "unknown warglaive performance mode: " + selected_perf_mode
        )
    for filename in ("f.j", "g.j", "m.j"):
        data = (WGL_DIR / filename).read_bytes()
        if filename == "g.j" and selected_perf_mode:
            markers = [
                b"integer WGL_DEFAULT_PERF_MODE = " + constant
                for constant in WARGLAIVE_PERF_MODES.values()
            ]
            matched = [
                marker for marker in markers if data.count(marker) == 1
            ]
            replacement = (
                b"integer WGL_DEFAULT_PERF_MODE = "
                + WARGLAIVE_PERF_MODES[selected_perf_mode]
            )
            if len(matched) != 1:
                raise SystemExit(
                    "warglaive default performance mode marker is missing "
                    "or duplicated"
                )
            data = data.replace(matched[0], replacement, 1)
        if filename == "g.j" and debug_logging:
            disabled = b"boolean WGL_ROUTE_DEBUG = false"
            enabled = b"boolean WGL_ROUTE_DEBUG = true"
            if data.count(disabled) != 1:
                raise SystemExit(
                    "warglaive route debug flag is missing or duplicated"
                )
            data = data.replace(disabled, enabled, 1)
        if filename == "f.j":
            data = data.replace(b"\r\n", b"\n")
            table_path = work / "_weapon_objects" / "warglaive_dummy_table.j"
            if table_path.is_file():
                empty = (
                    b"function WGL_InitDummyTable takes nothing returns nothing\n"
                    b"endfunction"
                )
                table = table_path.read_bytes().rstrip()
                if data.count(empty) != 1:
                    raise SystemExit("warglaive f.j dummy-table stub count is not one")
                data = data.replace(empty, table, 1)
        (output / filename).write_bytes(data.replace(old, new))
    return output


def build_frostmourne_module(work: Path, item_id: str) -> Path:
    output = work / "frostmourne"
    output.mkdir(parents=True, exist_ok=True)
    old = b"'I105'"
    new = ("'%s'" % item_id).encode("ascii")
    for filename in ("f.j", "g.j", "m.j"):
        data = (FROST_DIR / filename).read_bytes()
        (output / filename).write_bytes(data.replace(old, new))
    return output


def rename_object_id(
    path: Path,
    extension: str,
    old_id: str,
    new_id: str,
) -> None:
    if old_id == new_id:
        return
    with_levels = extension == "w3a"
    version, entries = ITEM.read_objects_from_path(path, extension)
    if any(entry[2].replace("\0", "") == new_id for entry in entries):
        raise SystemExit(
            "%s already contains object ID %s" % (path.name, new_id)
        )
    output = []
    found = False
    for table, old_base, ident, mods in entries:
        if ident.replace("\0", "") == old_id:
            ident = new_id
            found = True
        output.append((table, old_base, ident, mods))
    if not found:
        raise SystemExit("%s object not found: %s" % (path.name, old_id))
    path.write_bytes(
        ITEM.OBJ.write_objects_bytes(version, output, with_levels)
    )


def merge_object(target: Path, source: Path, extension: str) -> None:
    if not target.is_file():
        raise SystemExit("missing campaign object file: " + str(target))
    fd, temp_name = tempfile.mkstemp(
        suffix="." + extension, dir=str(target.parent)
    )
    os.close(fd)
    temp = Path(temp_name)
    try:
        M.merge_files(str(temp), [str(target), str(source)])
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def build_sources(
    work: Path,
    object_source: Path,
    item_ids: dict[str, str] | None = None,
    charge_buff_id: str = "B64B",
    trail_sources: list[Path] | None = None,
) -> dict[str, Path]:
    if not object_source.is_file():
        raise SystemExit("weapon object source not found: " + str(object_source))
    ITEM.DEFAULT_OBJECT_SOURCE = object_source.resolve()
    source_dir = work / "_weapon_objects"
    source_dir.mkdir(parents=True, exist_ok=True)
    sources = ITEM.extract_object_sources(source_dir)
    ITEM.patch_warglaive_sources(sources)
    ITEM.set_object_mod_value(
        sources["w3a"], "w3a", "A118", "abuf",
        level=1, column=0, value=charge_buff_id,
    )
    ITEM.patch_frostmourne_source(sources)
    trail_w3u, _trail_mapping = prepare_trail_dummies(
        work, object_source, trail_sources
    )
    sources["w3u"] = trail_w3u
    item_ids = item_ids or {
        "frostmourne": "I105",
        "warglaive": "I106",
    }
    rename_object_id(
        sources["w3t"], "w3t", "I105", item_ids["frostmourne"]
    )
    rename_object_id(
        sources["w3t"], "w3t", "I106", item_ids["warglaive"]
    )
    return sources


def inject_chapter(
    chapter: Path,
    work: Path,
    sources: dict[str, Path],
    assets: list[tuple[Path, str]],
) -> None:
    archive = W.MPQArchive(str(chapter))
    try:
        script = archive.read_file("war3map.j") or b""
        present = {
            internal.lower()
            for _path, internal in assets
            if archive.read_file(internal)
        }
    finally:
        archive.close()
    if not script:
        raise SystemExit("missing war3map.j: " + str(chapter))
    if b"function FR_Init" in script and b"function WGL_Init" in script:
        print("skip weapon runtime already present:", chapter.name)
        return

    object_dir = work / "_obj_weapon" / chapter.stem
    object_dir.mkdir(parents=True, exist_ok=True)
    args = [PY, HERE / "inject_native.py", chapter, "--no-backup"]
    args += ["--script", FROST_DIR, "--script", WGL_DIR]
    for extension in ("w3a", "w3t"):
        target = object_dir / ("merged." + extension)
        shutil.copy2(chapter, target)
        # Replace the copied map with its requested internal object data.
        copied = W.MPQArchive(str(target))
        try:
            data = copied.read_file("war3map." + extension)
        finally:
            copied.close()
        if not data:
            raise SystemExit("%s has no war3map.%s" % (chapter.name, extension))
        target.write_bytes(data)
        M.merge_files(str(target), [str(target), str(sources[extension])])
        args += ["--file", "%s=war3map.%s" % (target, extension)]
    for path, internal in assets:
        if internal.lower() not in present:
            args += ["--file", "%s=%s" % (path, internal), "--store", internal]
    run(args)


def patch_browser(
    path: Path,
    hand_id: str = "I103",
    frostmourne_id: str = "I105",
    warglaive_id: str = "I106",
) -> None:
    for label, ident in (
        ("Archimonde Hand", hand_id),
        ("Frostmourne", frostmourne_id),
        ("Warglaive", warglaive_id),
    ):
        if len(ident) != 4 or not ident.isascii():
            raise SystemExit("invalid %s item ID: %r" % (label, ident))
    data = path.read_bytes()
    newline = b"\r\n" if b"\r\n" in data[:4096] else b"\n"
    if b'ib_addName == "frostmourne"' not in data:
        marker = (
            b"        if name == ib_addName or IB_StrEqCI("
            b"IB_IdStr(ib_itemList[ib_addIdx]), ib_addName) then"
        )
        if data.count(marker) != 1:
            raise SystemExit("item browser add alias anchor not found")
        indent = b"        "
        block = newline.join([
            indent + b'if ib_addName == "hand" or ib_addName == "akhand" then',
            indent + b"    set ib_addFoundId = '" + hand_id.encode("ascii") + b"'",
            indent + b"    set ib_addFoundIdx = -1",
            indent + b"    set ib_addIdx = ib_itemCount",
            indent + b'elseif ib_addName == "frost" or ib_addName == "frostmourne" then',
            indent + b"    set ib_addFoundId = '"
            + frostmourne_id.encode("ascii") + b"'",
            indent + b"    set ib_addFoundIdx = -1",
            indent + b"    set ib_addIdx = ib_itemCount",
            indent + b'elseif ib_addName == "warglaive" or ib_addName == "glaive" or ib_addName == "eggblade" or ib_addName == "azzinoth" then',
            indent + b"    set ib_addFoundId = '"
            + warglaive_id.encode("ascii") + b"'",
            indent + b"    set ib_addFoundIdx = -1",
            indent + b"    set ib_addIdx = ib_itemCount",
            indent + b"elseif name == ib_addName or IB_StrEqCI("
            b"IB_IdStr(ib_itemList[ib_addIdx]), ib_addName) then",
        ])
        data = data.replace(marker, block, 1)

    weapon_marker = b"    // ALAS_WEAPON_ITEM_ABILITIES"
    if weapon_marker not in data:
        marker = (
            b"function IB_IsItemAbility takes integer abilId returns boolean"
            + newline
        )
        if data.count(marker) != 1:
            raise SystemExit("item browser ability anchor not found")
        conditions = " or ".join(
            "abilId == '%s'" % ident
            for ident in WEAPON_ABILITIES
            if ident not in ITEM.REMOVABLE_ARTIFACT_ACTIVE_IDS
        )
        block = (
            marker
            + weapon_marker
            + newline
            + b"    if " + conditions.encode("ascii") + b" then" + newline
            + b"        return true" + newline
            + b"    endif" + newline
        )
        data = data.replace(marker, block, 1)
    path.write_bytes(data)
    print("patched weapon aliases:", path)


def command_browser(args: argparse.Namespace) -> int:
    path = args.work.resolve() / "item-browser" / "f.j"
    if not path.is_file():
        raise SystemExit("item browser not built: " + str(path))
    patch_browser(
        path,
        args.hand_id,
        args.frostmourne_id,
        args.warglaive_id,
    )
    text = path.read_bytes()
    for marker in (
        ("'%s'" % args.frostmourne_id).encode("ascii"),
        ("'%s'" % args.warglaive_id).encode("ascii"),
        b"frostmourne",
        b"warglaive",
    ):
        if marker not in text:
            raise SystemExit("item browser missing marker: " + str(marker))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    browser_parser = sub.add_parser("browser")
    browser_parser.add_argument("--work", type=Path, required=True)
    browser_parser.add_argument("--hand-id", default="I103")
    browser_parser.add_argument("--frostmourne-id", default="I105")
    browser_parser.add_argument("--warglaive-id", default="I106")
    args = parser.parse_args()
    return command_browser(args)


if __name__ == "__main__":
    raise SystemExit(main())
