from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from classic_artifacts import (
    EXCELLENT_TERMINAL_ITEM,
    FROST_ITEM,
    HAND_ITEM,
    RUNTIME_MARKER,
    TERMINAL_ITEM,
    WARGLAIVE_ITEM,
    WING_ITEMS,
    ClassicBundle,
    build_bundle,
    validate_generated_bundle,
)
import classic_shops as SHOPS
import build_engineering_terminal as ENGINEERING
from paths import DOCTOR, INJECTOR, ROOT, SCRIPTS
from classic_version import APP_VERSION, BUILD_DATE

if str(INJECTOR) not in sys.path:
    sys.path.insert(0, str(INJECTOR))

import merge_w3obj  # noqa: E402
import port_classic_item_browser_map as CLASSIC  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import port_weapon_campaign as WPN  # noqa: E402
import port_wings as WINGS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as OBJECTS  # noqa: E402
from doctor.data import slk as SLK  # noqa: E402
from doctor.data.casc_wc3 import CascWC3  # noqa: E402
from doctor.data.objects import GameBase  # noqa: E402


CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
OBJECT_EXTENSIONS = ("w3a", "w3t", "w3u", "w3h", "w3q")
FORBIDDEN_RUNTIME = (
    "Blz",
    "ConvertLoadoutSlot",
    "UnitExtendedInventorySize",
    "UnitItemInBagSlot",
    "EVENT_PLAYER_UNIT_DAMAGED",
)


@dataclass
class BuildReport:
    source: str
    output: str
    output_bytes: int = 0
    output_sha256: str = ""
    script_bytes: int = 0
    object_files: list[str] = field(default_factory=list)
    assets: list[str] = field(default_factory=list)
    item_count: int = 0
    warnings: list[str] = field(default_factory=list)
    doctor_verdict: str = ""
    doctor_blockers: int = 0


def _no_window() -> int:
    return CREATE_NO_WINDOW


def _adapt_python_command(args: list[object]) -> list[object]:
    if (
        getattr(sys, "frozen", False)
        and len(args) >= 2
        and Path(str(args[0])).name.lower().startswith("alas-classic")
        and str(args[1]).lower().endswith(".py")
    ):
        return [
            args[0],
            "--worker-script",
            args[1],
            *args[2:],
        ]
    return args


def _run(
    args: list[object],
    *,
    env: dict[str, str] | None = None,
    cwd: Path = ROOT,
    allow_failure: bool = False,
) -> subprocess.CompletedProcess[str]:
    merged = os.environ.copy()
    merged["PYTHONUTF8"] = "1"
    merged["PYTHONIOENCODING"] = "utf-8"
    if env:
        merged.update(env)
    command = _adapt_python_command(list(args))
    result = subprocess.run(
        [str(arg) for arg in command],
        cwd=str(cwd),
        env=merged,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=_no_window(),
    )
    if result.returncode and not allow_failure:
        raise RuntimeError(
            "command failed (%d): %s\n%s\n%s"
            % (
                result.returncode,
                " ".join(str(arg) for arg in command),
                result.stdout[-4000:],
                result.stderr[-4000:],
            )
        )
    return result


def _safe_wing_run(
    args,
    env=None,
    allow_fail=False,
) -> int:
    result = _run(
        list(args),
        env=env,
        allow_failure=allow_fail,
    )
    return result.returncode


def _script_internal(archive: W.MPQArchive) -> tuple[str, bytes]:
    for name in (
        "war3map.j",
        r"scripts\war3map.j",
        r"Scripts\war3map.j",
    ):
        data = archive.read_file(name) or b""
        if data:
            return name, data
    raise RuntimeError("source map has no war3map.j")


def inspect_source(source: Path) -> tuple[str, bytes]:
    if not source.is_file():
        raise RuntimeError("source map not found: " + str(source))
    if source.suffix.lower() not in (".w3x", ".w3m"):
        raise RuntimeError("classic tool supports one .w3x or .w3m map")
    archive = W.MPQArchive(str(source))
    try:
        script_name, script = _script_internal(archive)
        if len(script) < 4096:
            raise RuntimeError(
                "source script is too small; map may still be protected"
            )
        if RUNTIME_MARKER in script or b"function AC_Init takes" in script:
            raise RuntimeError("source already contains the classic artifact runtime")
        if b"function WG_Init takes" in script or b"function IB_Init takes" in script:
            raise RuntimeError(
                "source already contains another ALAS runtime; use a clean source"
            )
    finally:
        archive.close()
    return script_name, script


def _decode_object_value(value: object) -> str:
    if isinstance(value, bytes):
        return value.decode("ascii", "ignore")
    return str(value)


def _is_tree_target(value: object) -> bool:
    targets = {
        token.strip().lower()
        for token in _decode_object_value(value).split(",")
        if token.strip()
    }
    return "tree" in targets


def _standard_tree_types() -> set[str]:
    casc = CascWC3()
    raw = casc.read_wc3(r"units\destructabledata.slk")
    _header, rows = SLK.parse_slk_bytes(raw)
    return {
        ident
        for ident, row in rows.items()
        if _is_tree_target(row.get("targType", ""))
    }


def _apply_tree_object_data(
    tree_types: set[str],
    data: bytes,
    extension: str = "w3b",
) -> set[str]:
    result = set(tree_types)
    if not data or not data.strip(b"\0"):
        return result
    _version, entries, _end = OBJECTS.read_objects_bytes(
        data,
        False,
        with_end=True,
    )
    for table, old, new, mods in entries:
        old_id = old.replace("\0", "")
        new_id = new.replace("\0", "")
        ident = new_id or old_id
        is_tree = (
            old_id in result
            if table == 1
            else ident in result
        )
        for mod in mods:
            if mod[0] == "btar":
                is_tree = _is_tree_target(mod[4])
        if is_tree:
            result.add(ident)
        else:
            result.discard(ident)
    return result


def detect_tree_types(source: Path) -> tuple[str, ...]:
    archive = W.MPQArchive(str(source))
    try:
        data = archive.read_file("war3map.w3b") or b""
    finally:
        archive.close()
    result = _apply_tree_object_data(
        _standard_tree_types(),
        data,
    )
    return tuple(sorted(result))


def _pathing_size(value: object) -> tuple[int, int] | None:
    match = re.search(
        r"(\d+)x(\d+)",
        _decode_object_value(value),
        re.IGNORECASE,
    )
    if match is None:
        return None
    width = int(match.group(1))
    height = int(match.group(2))
    if not (1 <= width <= 64 and 1 <= height <= 64):
        return None
    return width, height


def _standard_building_sizes() -> dict[str, tuple[int, int]]:
    game = GameBase(balance="custom_v1", locale="zhcn")
    result = {}
    for ident, row in game.table("unit").items():
        size = _pathing_size(row.get("pathtex", ""))
        if size is not None:
            result[ident] = size
    return result


def _apply_building_object_data(
    standard: dict[str, tuple[int, int]],
    data: bytes,
) -> dict[str, tuple[int, int]]:
    result = dict(standard)
    if not data or not data.strip(b"\0"):
        return result
    _version, entries, _end = OBJECTS.read_objects_bytes(
        data,
        False,
        with_end=True,
    )
    for table, old, new, mods in entries:
        old_id = old.replace("\0", "")
        new_id = new.replace("\0", "")
        ident = new_id or old_id
        size = (
            result.get(old_id)
            if table == 1
            else result.get(ident)
        )
        for mod in mods:
            if mod[0] == "upat":
                size = _pathing_size(mod[4])
        if size is None:
            result.pop(ident, None)
        else:
            result[ident] = size
    return result


def detect_building_sizes(
    source: Path,
) -> dict[str, tuple[int, int]]:
    archive = W.MPQArchive(str(source))
    try:
        data = archive.read_file("war3map.w3u") or b""
    finally:
        archive.close()
    return _apply_building_object_data(
        _standard_building_sizes(),
        data,
    )


def _rawcode_integer(ident: str) -> int:
    encoded = ident.encode("ascii")
    if len(encoded) != 4:
        raise RuntimeError("invalid tree rawcode: %r" % ident)
    value = int.from_bytes(encoded, "big")
    return value - 0x100000000 if value >= 0x80000000 else value


def _replace_jass_initializer(
    script_path: Path,
    name: str,
    lines: list[str],
) -> None:
    text = script_path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"function " + re.escape(name)
        + r" takes nothing returns nothing"
        + r".*?\nendfunction",
        re.DOTALL,
    )
    updated, count = pattern.subn(
        "\n".join(lines),
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError(
            "classic Warglaive initializer anchor is not unique: " + name
        )
    script_path.write_text(updated, encoding="utf-8")


CLASSIC_CHARGE_ANIMATION_PRIORITY = (
    "spell",
    "attack slam",
    "attack splash",
)


def _select_classic_charge_record(
    records: list[tuple[str, bool]],
) -> tuple[str, bool] | None:
    for category in CLASSIC_CHARGE_ANIMATION_PRIORITY:
        candidates = [
            record
            for record in records
            if WPN._matches_sequence_category(
                WPN._sequence_base_name(record[0]),
                category,
            )
        ]
        if not candidates:
            continue
        selected = WPN._select_charge_record(candidates)
        if selected is not None:
            return selected
    return None


def _classic_charge_animation_from_mdx(
    data: bytes | None,
    use_alternate: bool = False,
) -> str:
    records = WPN._mdx_sequence_records(data)
    if not records:
        return "attack slam"
    alternate_records = [
        record
        for record in records
        if WPN._is_alternate_sequence(record[0])
    ]
    base_records = [
        record
        for record in records
        if not WPN._is_alternate_sequence(record[0])
    ]
    pool = (
        alternate_records
        if use_alternate and alternate_records
        else base_records
    )
    selected = _select_classic_charge_record(pool)
    if selected is None and use_alternate:
        selected = _select_classic_charge_record(records)
    if selected is None:
        return "attack slam"
    return selected[0]


def _classic_model_charge_animation(
    model: str,
    game: GameBase,
    packaged_data: bytes | None,
    use_alternate: bool,
) -> str:
    data = packaged_data
    if not data:
        try:
            data = game.casc.read_wc3(model)
        except Exception:
            return "attack slam"
    return _classic_charge_animation_from_mdx(
        data,
        use_alternate,
    )


def _prepare_warglaive_trail_dummies(
    source: Path,
    bundle: ClassicBundle,
) -> None:
    trail_dir = bundle.script_dir.parent / "warglaive_trail"
    trail_dir.mkdir(parents=True, exist_ok=True)
    game = GameBase(locale="zhcn", balance="custom_v1")
    try:
        hero_models = WPN.trail_hero_models([source], game)
        if not hero_models:
            raise RuntimeError(
                "classic Warglaive trail dummy roster is empty"
            )
        packaged_models = WPN._read_packaged_models(
            [entry[0] for entry in hero_models.values()],
            [source],
        )
        used = {
            unit_id.casefold()
            for unit_id in game.table("unit")
        }
        for entry in WPN._read_unit_entries(source):
            used.add(str(entry[2]).replace("\0", "").casefold())
        existing_units = bundle.object_files.get("w3u")
        if existing_units is not None:
            _version, existing_entries = ITEM.read_objects_from_path(
                existing_units,
                "w3u",
            )
            used.update(
                entry[2].replace("\0", "").casefold()
                for entry in existing_entries
            )

        allocated = []
        for number in range(1000):
            candidate = "x%03d" % number
            if candidate.casefold() in used:
                continue
            allocated.append(candidate)
            if len(allocated) == len(hero_models):
                break
        if len(allocated) != len(hero_models):
            raise RuntimeError(
                "cannot allocate classic charge trail dummy IDs"
            )

        entries = []
        mapping = {}
        alternate_animations = {}
        charge_animations = {}
        animation_cache = {}
        for hero_id, dummy_id in zip(sorted(hero_models), allocated):
            model, scale, visual_fields = hero_models[hero_id]
            mods = [
                WPN.text_mod("unam", "charge trail " + hero_id),
                WPN.text_mod("umdl", model),
                WPN.real_mod("usca", scale),
            ]
            for field, value in visual_fields:
                mods.append(WPN.text_mod(field, value))
            mods.extend([
                WPN.text_mod("umvt", "hover"),
                WPN.int_mod("umvs", 0),
                WPN.real_mod("umvh", 0.0),
                WPN.int_mod("ufoo", 0),
                WPN.text_mod("utyp", ""),
                WPN.text_mod("uabi", "Aloc,Avul"),
                WPN.real_mod("ucol", 0.0),
                WPN.text_mod("uubs", ""),
                WPN.text_mod("ushu", ""),
                WPN.real_mod("ushw", 0.0),
                WPN.real_mod("ushh", 0.0),
                WPN.text_mod("usei", ""),
            ])
            entries.append((1, "ewsp", dummy_id, tuple(mods)))
            mapping[hero_id] = dummy_id
            uses_alternate = WPN._uses_alternate_animation(
                visual_fields,
            )
            alternate_animations[hero_id] = (
                1 if uses_alternate else 0
            )
            model_key = WPN._model_lookup_key(model)
            cache_key = (model_key, uses_alternate)
            if cache_key not in animation_cache:
                animation_cache[cache_key] = (
                    _classic_model_charge_animation(
                        model,
                        game,
                        packaged_models.get(model_key),
                        uses_alternate,
                    )
                )
            charge_animations[hero_id] = animation_cache[cache_key]

        dummy_path = trail_dir / "trail_dummy_units.w3u"
        dummy_path.write_bytes(
            OBJECTS.write_objects_bytes(2, entries, False)
        )
        if existing_units is not None:
            merged_path = trail_dir / "artifacts-with-trails.w3u"
            merge_w3obj.merge_files(
                str(merged_path),
                [str(existing_units), str(dummy_path)],
            )
            bundle.object_files["w3u"] = merged_path
        else:
            bundle.object_files["w3u"] = dummy_path

        _version, merged_entries = ITEM.read_objects_from_path(
            bundle.object_files["w3u"],
            "w3u",
        )
        merged_ids = [
            entry[2].replace("\0", "")
            for entry in merged_entries
            if entry[2].replace("\0", "")
        ]
        if len(merged_ids) != len(set(merged_ids)):
            raise RuntimeError(
                "classic charge trail dummy IDs collide"
            )

        table_lines = [
            "function AC_RT_InitDummyTable takes nothing returns nothing",
        ]
        for hero_id, dummy_id in sorted(mapping.items()):
            table_lines.append(
                "    call SaveInteger(AC_RT_DUMMY_HT, '%s', 0, '%s')"
                % (hero_id, dummy_id)
            )
            table_lines.append(
                "    call SaveInteger(AC_RT_DUMMY_HT, '%s', 1, %d)"
                % (hero_id, alternate_animations[hero_id])
            )
            animation = charge_animations[hero_id]
            animation = animation.replace("\\", "\\\\").replace(
                '"',
                '\\"',
            )
            table_lines.append(
                '    call SaveStr(AC_RT_DUMMY_HT, \'%s\', 2, "%s")'
                % (hero_id, animation)
            )
        table_lines.append("endfunction")
        _replace_jass_initializer(
            bundle.script_dir / "f.j",
            "AC_RT_InitDummyTable",
            table_lines,
        )
    finally:
        game.casc.on_close()


def prepare_warglaive_map_data(
    source: Path,
    bundle: ClassicBundle,
) -> tuple[tuple[str, ...], dict[str, tuple[int, int]]]:
    tree_types = detect_tree_types(source)
    if len(tree_types) > 8192:
        raise RuntimeError(
            "tree type table exceeds the JASS array limit: %d"
            % len(tree_types)
        )
    tree_lines = [
        "function AC_WGL_InitTreeTypes takes nothing returns nothing",
        "    set AC_WGL_TREE_TYPE_COUNT = %d" % len(tree_types),
    ]
    for index, ident in enumerate(tree_types):
        tree_lines.append(
            "    set AC_WGL_TREE_TYPES[%d] = %d"
            % (index, _rawcode_integer(ident))
        )
    tree_lines.append("endfunction")
    script_path = bundle.script_dir / "f.j"
    _replace_jass_initializer(
        script_path,
        "AC_WGL_InitTreeTypes",
        tree_lines,
    )
    building_sizes = detect_building_sizes(source)
    building_lines = [
        "function AC_WGL_InitBuildingTypes takes nothing returns nothing",
        "    set AC_WGL_BUILDING_TYPE_COUNT = %d"
        % len(building_sizes),
    ]
    for index, (ident, size) in enumerate(sorted(building_sizes.items())):
        building_lines.append(
            "    set AC_WGL_BUILDING_TYPES[%d] = %d"
            % (index, _rawcode_integer(ident))
        )
        building_lines.append(
            "    set AC_WGL_BUILDING_WIDTHS[%d] = %d"
            % (index, size[0])
        )
        building_lines.append(
            "    set AC_WGL_BUILDING_HEIGHTS[%d] = %d"
            % (index, size[1])
        )
    building_lines.append("endfunction")
    _replace_jass_initializer(
        script_path,
        "AC_WGL_InitBuildingTypes",
        building_lines,
    )
    _prepare_warglaive_trail_dummies(source, bundle)
    return tree_types, building_sizes


def _read_object(archive: W.MPQArchive, extension: str) -> bytes:
    return archive.read_file("war3map." + extension) or b""


def _empty_object(extension: str) -> bytes:
    return OBJECTS.write_objects_bytes(
        2,
        [],
        extension in ("w3a", "w3q"),
    )


def _object_ids(data: bytes, extension: str) -> set[str]:
    if not data:
        return set()
    _version, entries, _end = OBJECTS.read_objects_bytes(
        data,
        extension in ("w3a", "w3q"),
        with_end=True,
    )
    return {
        entry[2].replace("\0", "")
        for entry in entries
        if entry[2].replace("\0", "")
    }


def _ensure_no_source_conflicts(
    source: Path,
    bundle: ClassicBundle,
) -> None:
    archive = W.MPQArchive(str(source))
    try:
        for extension, generated in bundle.object_files.items():
            target = _read_object(archive, extension)
            collisions = sorted(
                _object_ids(target, extension)
                & _object_ids(generated.read_bytes(), extension)
            )
            if collisions:
                raise RuntimeError(
                    "object ID conflict in war3map.%s: %s"
                    % (extension, ", ".join(collisions))
                )
    finally:
        archive.close()


def _validate_classic_heritage(bundle: ClassicBundle) -> None:
    game = GameBase(balance="custom_v1", locale="zhcn")
    kind_by_extension = {
        "w3a": "ability",
        "w3t": "item",
        "w3u": "unit",
    }
    failures = []
    for extension, kind in kind_by_extension.items():
        path = bundle.object_files.get(extension)
        if path is None:
            continue
        _version, entries = ITEM.read_objects_from_path(path, extension)
        table = game.table(kind)
        missing = sorted({
            entry[1].strip("\0")
            for entry in entries
            if (
                entry[1].strip("\0")
                and entry[1].strip("\0") not in table
            )
        })
        failures.extend(
            "%s base %s is absent from classic_v1"
            % (extension, ident)
            for ident in missing
        )
    if failures:
        raise RuntimeError(
            "classic object inheritance is invalid:\n"
            + "\n".join(failures)
        )


def merge_object_data(
    source: Path,
    work: Path,
    bundle: ClassicBundle,
) -> list[tuple[Path, str]]:
    _ensure_no_source_conflicts(source, bundle)
    output_dir = work / "merged"
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = W.MPQArchive(str(source))
    merged = []
    try:
        for extension in OBJECT_EXTENSIONS:
            generated = bundle.object_files.get(extension)
            if generated is None:
                continue
            target = output_dir / ("war3map." + extension)
            base = output_dir / ("source." + extension)
            source_bytes = _read_object(archive, extension)
            base.write_bytes(source_bytes or _empty_object(extension))
            merge_w3obj.merge_files(
                str(target),
                [str(base), str(generated)],
            )
            merged.append((target, "war3map." + extension))
    finally:
        archive.close()
    return merged


def _write_browser_extras(work: Path, bundle: ClassicBundle) -> None:
    item_rows = []
    for ident in (
        *WING_ITEMS,
        HAND_ITEM,
        FROST_ITEM,
        WARGLAIVE_ITEM,
        TERMINAL_ITEM,
        EXCELLENT_TERMINAL_ITEM,
        *SHOPS.SHOP_BROWSER_ITEM_IDS,
    ):
        for name in bundle.item_names.get(ident, ()):
            item_rows.append("C\t%s\t%s" % (ident, name))
    (work / "_itemids_extra.txt").write_text(
        "\n".join(item_rows) + ("\n" if item_rows else ""),
        encoding="utf-8",
    )
    skill_rows = [
        "%s\t%s" % (ident, name)
        for ident, name in sorted(bundle.skill_names.items())
        if ident in {
            "A100", "A101", "A102", "W091",
            "A105", "A108", "A109", "A170",
            "A110", "A111", "A113", "A116", "A117",
            "A1B0", "A1B3", "A1B9", "A1BA",
            *SHOPS.SHOP_ABILITY_IDS,
        }
    ]
    (work / "_skillids_extra.txt").write_text(
        "\n".join(skill_rows) + ("\n" if skill_rows else ""),
        encoding="utf-8",
    )


def _replace_jass_function(
    text: str,
    name: str,
    replacement: str,
) -> str:
    pattern = re.compile(
        r"function " + re.escape(name) + r"\b.*?\nendfunction",
        re.DOTALL,
    )
    updated, count = pattern.subn(
        lambda _match: replacement.rstrip(),
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError(
            "classic browser function anchor is not unique: " + name
        )
    return updated


def _sanitize_classic_browser(text: str) -> str:
    """Keep the shared browser source but remove Reforged-only command bodies."""
    replacements = {
        "IB_SkillGive": """function IB_SkillGive takes player p, integer abilId, integer level returns nothing
    local unit u = IB_GetSelectedUnit(p)
    if u == null then
        call IB_SkillMessage(p, "请先选中一个英雄/单位")
        set u = null
        return
    endif
    call UnitAddAbility(u, abilId)
    call SetUnitAbilityLevel(u, abilId, level)
    call IB_SkillMessage(p, "已添加技能 [" + IB_IdStr(abilId) + "] 等级" + I2S(level))
    set u = null
endfunction""",
        "IB_CommandButtonSlotVisible": """function IB_CommandButtonSlotVisible takes integer slot returns boolean
    return slot >= 0 and slot <= 11
endfunction""",
        "IB_SkillHasCommandButton": """function IB_SkillHasCommandButton takes unit u, integer aid returns boolean
    return u != null and aid != 0 and GetUnitAbilityLevel(u, aid) > 0
endfunction""",
        "IB_SkillCommandButtonSlot": """function IB_SkillCommandButtonSlot takes unit u, integer aid returns integer
    return -1
endfunction""",
        "IB_ShowRemoveSkillDialog": """function IB_ShowRemoveSkillDialog takes player p returns nothing
    call IB_SkillMessage(p, "经典版物品浏览器不提供移除技能命令。")
endfunction""",
    }
    for name, replacement in replacements.items():
        text = _replace_jass_function(text, name, replacement)
    return text


def prepare_browser(
    source: Path,
    work: Path,
    bundle: ClassicBundle,
) -> Path:
    from classic_artifacts import CFG, WING_CONFIG_NAME

    _write_browser_extras(work, bundle)
    original_wing_run = WINGS.run

    try:
        WINGS.run = _safe_wing_run
        browser = Path(
            (
                WINGS.prepare_item_browser(
                    str(work),
                    WING_CONFIG_NAME,
                    CFG,
                    str(source),
                    item_catalog=str(CLASSIC.CLASSIC_CATALOG),
                    include_alas_extras=False,
                    include_skills=False,
                    include_game_units=False,
                )
            )
        )
    finally:
        WINGS.run = original_wing_run
    text = (browser / "f.j").read_text(
        encoding="utf-8",
        errors="surrogateescape",
    )
    text = _sanitize_classic_browser(text)
    (browser / "f.j").write_text(
        text,
        encoding="utf-8",
        errors="surrogateescape",
    )
    for token in (
        "function IB_Init takes",
        "function IB_RegisterItemChat takes",
        "function IB_ParseAddSkill takes",
        '"addskill", false',
        "set ib_itemCount",
    ):
        if token not in text:
            raise RuntimeError("classic item browser missing: " + token)
    for forbidden in FORBIDDEN_RUNTIME:
        if forbidden in text:
            raise RuntimeError(
                "classic browser contains forbidden API: " + forbidden
            )
    return browser


def _asset_version(path: Path) -> int | None:
    data = path.read_bytes()
    if data[:4] != b"MDLX" or len(data) < 16:
        return None
    return struct.unpack_from("<I", data, 12)[0]


def _validate_assets(bundle: ClassicBundle) -> None:
    for path, internal in bundle.assets:
        if not path.is_file():
            raise RuntimeError("asset missing: " + str(path))
        if path.suffix.lower() == ".mdx":
            version = _asset_version(path)
            if version != 800:
                raise RuntimeError(
                    "classic asset must be MDX v800: %s (v%s)"
                    % (internal, version)
                )
        if path.suffix.lower() == ".blp" and not path.read_bytes().startswith(b"BLP"):
            raise RuntimeError("invalid BLP asset: " + str(path))


def _inject(
    source: Path,
    output: Path,
    work: Path,
    browser: Path,
    bundle: ClassicBundle,
    objects: list[tuple[Path, str]],
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, output)
    if output == source:
        raise RuntimeError("output must not overwrite source")
    args: list[object] = [
        sys.executable,
        INJECTOR / "inject_native.py",
        output,
        "--no-backup",
        "--script",
        browser,
        "--script",
        bundle.script_dir,
    ]
    if bundle.shop_script_dir is not None:
        args.extend([
            "--script",
            bundle.shop_script_dir,
        ])
    for local, internal in objects:
        args.extend(["--file", "%s=%s" % (local, internal)])
    for local, internal in bundle.assets:
        args.extend([
            "--file",
            "%s=%s" % (local, internal),
            "--store",
            internal,
        ])
    _run(args)


def _script_bytes(output: Path) -> tuple[str, bytes]:
    archive = W.MPQArchive(str(output))
    try:
        return _script_internal(archive)
    finally:
        archive.close()


def _validate_script(
    output: Path,
    work: Path,
    *,
    include_shops: bool = False,
) -> int:
    _name, script = _script_bytes(output)
    if RUNTIME_MARKER not in script:
        raise RuntimeError("classic artifact runtime marker missing")
    if b"function AC_Init takes nothing returns nothing" not in script:
        raise RuntimeError("classic artifact initializer missing")
    if b"AC_Init" not in script:
        raise RuntimeError("classic artifact initializer is not called")
    for token in (
        b"function AC_SyncEngineeringAuthorization takes",
        b"function AC_OnWarglaiveAttack takes",
        b"function AC_OnWarglaiveCharge takes",
        b"function AC_WarglaiveBreakTreesOnPath takes",
        b"function AC_WarglaiveStunVictim takes",
        b"function AC_WarglaiveApplyTrueMan takes",
        b"function AC_WGL_InitTreeTypes takes",
        b"function AC_WGL_InitBuildingTypes takes",
        b"function AC_WGL_PlanChargePath takes",
        b"function AC_WGL_StoreChargePath takes",
        b"function AC_WGL_OnConfigCommand takes",
        b"function AC_WarglaiveTreeSegmentBlocked takes",
        b"function AC_RT_InitBuildingFootprints takes",
        b"function AC_RT_InitDummyTable takes",
        b"call AC_RT_InitDummyTable()",
        b"call SetUnitFacingTimed(caster, "
        b"facingAngle * bj_RADTODEG, 0.0)",
        b"function AC_RT_CreateAfterimage takes",
        b"call SetUnitVertexColor(trailUnit, 255, 255, 255, 180)",
        b"call SetUnitFacingTimed(trailUnit, "
        b"facing * bj_RADTODEG, 0.0)",
        b"call TimerStart(AC_RT_FADE_TIMER, 0.04, true, "
        b"function AC_RT_FadeTick)",
        b"call SetUnitAnimation(caster, "
        b"AC_RT_ChargeAnimationName(caster))",
        b"function AC_RT_OnChargePoint takes",
        b"call AC_RT_UpdateChargeFacing(caster, movementAngle)",
        b"call SetUnitFacingTimed(caster, "
        b"initialFacingAngle * bj_RADTODEG, 0.0)",
        b"set AC_RT_PERF_ACTIVE_SLICE_NODES = "
        b"AC_RT_PERF_HIGH_SLICE_NODES",
        b"real AC_RT_CHARGE_MAX_DISTANCE = 1200.0",
        b"set AC_RT_BUILDING_BLOCK_GRID_7[slot] = "
        b"AC_RT_BUILDING_GRID_STAMP",
        b"function AC_RT_SafeStraightFallbackDistance takes",
        b"set fallbackDistance = AC_RT_SafeStraightFallbackDistance(",
        b"if releaseDistance > 0.0 and "
        b"AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES < 2 then",
        b"call AC_RT_Init()",
        b"return AC_WGL_IsTreeType(typeId)",
        b'"addskill", false',
        b"EVENT_PLAYER_UNIT_ATTACKED",
    ):
        if token not in script:
            raise RuntimeError(
                "classic artifact helper missing: "
                + token.decode("ascii")
            )
    if include_shops:
        for token in (
            b"// ALAS_CLASSIC_SHOPS_V1",
            b"function ACS_Init takes nothing returns nothing",
            b"function ACS_TryCraft takes unit u returns boolean",
        ):
            if token not in script:
                raise RuntimeError(
                    "classic shop runtime missing: "
                    + token.decode("ascii")
                )
    cast_start = script.index(
        b"function AC_RT_PlayChargeCastAnimation takes"
    )
    cast_end = script.index(
        b"function AC_RT_UpdateChargeFacing takes",
        cast_start,
    )
    cast_animation = script[cast_start:cast_end]
    if b'SetUnitAnimation(caster, "walk")' in cast_animation:
        raise RuntimeError("classic charge animation still uses walk")
    if cast_animation.count(b"SetUnitAnimation(caster,") != 1:
        raise RuntimeError(
            "classic charge animation must play exactly once"
        )
    facing_start = script.index(
        b"function AC_RT_UpdateChargeFacing takes"
    )
    facing_end = script.index(
        b"function AC_RT_RestoreChargeStandAnimation takes",
        facing_start,
    )
    if b"AC_RT_PlayChargeCastAnimation" in script[
        facing_start:facing_end
    ]:
        raise RuntimeError(
            "classic charge facing update replays cast animation"
        )
    facing_update = script[facing_start:facing_end]
    if b"call SetUnitFacing(caster," in facing_update:
        raise RuntimeError(
            "classic charge facing update still uses slow facing"
        )
    if (
        b"call SetUnitFacingTimed(caster, "
        b"facingAngle * bj_RADTODEG, 0.0)"
        not in facing_update
    ):
        raise RuntimeError(
            "classic charge facing update is not instant"
        )
    if b"GetUnitFacing(caster)" in facing_update:
        raise RuntimeError(
            "classic charge facing update skips tick refresh after "
            "the logical angle changes"
        )
    complete_start = script.index(
        b"function AC_RT_CompleteChargePlan takes"
    )
    complete_end = script.index(
        b"function AC_RT_RouteJobDiscard takes",
        complete_start,
    )
    complete_plan = script[complete_start:complete_end]
    if b"call SetUnitFacing(caster, initialFacingAngle" in complete_plan:
        raise RuntimeError(
            "classic charge still sets initial facing with slow native"
        )
    pause_index = complete_plan.index(
        b"call PauseUnit(caster, false)"
    )
    stop_index = complete_plan.index(
        b"call AC_RT_IssueChargeInternalStop(caster)"
    )
    facing_index = complete_plan.index(
        b"call SetUnitFacingTimed(caster, "
        b"initialFacingAngle * bj_RADTODEG, 0.0)"
    )
    if not (pause_index < stop_index < facing_index):
        raise RuntimeError(
            "classic charge initial facing is not after unpause/stop"
        )
    if script.count(
        b"call AC_RT_PlayChargeCastAnimation(caster)"
    ) != 2:
        raise RuntimeError(
            "classic charge must start animation for main and hunting"
        )
    for forbidden in FORBIDDEN_RUNTIME:
        if forbidden.encode("ascii") in script:
            raise RuntimeError(
                "output contains forbidden API: " + forbidden
            )
    assembled = work / "assembled-war3map.j"
    assembled.write_bytes(script)
    pjass = ROOT / "tools" / "alas-offline" / "assets" / "pjass.exe"
    common = DOCTOR / "doctor" / "ref" / "1.24" / "common.j"
    blizzard = DOCTOR / "doctor" / "ref" / "1.24" / "blizzard.j"
    if not pjass.is_file() or not common.is_file() or not blizzard.is_file():
        raise RuntimeError("classic pjass references are incomplete")
    result = _run(
        [pjass, common, blizzard, assembled],
        allow_failure=True,
    )
    if result.returncode:
        tail = "\n".join(
            ((result.stdout or "") + (result.stderr or "")).splitlines()[-30:]
        )
        raise RuntimeError("classic pjass failed:\n" + tail)
    return len(script)


def _field_map(mods) -> dict:
    return {mod[0]: mod[4] for mod in mods}


def _entry(output: Path, extension: str, ident: str):
    archive = W.MPQArchive(str(output))
    try:
        data = archive.read_file("war3map." + extension) or b""
    finally:
        archive.close()
    _version, entries, _end = OBJECTS.read_objects_bytes(
        data,
        extension in ("w3a", "w3q"),
        with_end=True,
    )
    for entry in entries:
        if entry[2].replace("\0", "") == ident:
            return entry
    raise RuntimeError("%s missing %s" % (extension, ident))


def _item_entry_for_stock(output: Path, ident: str):
    archive = W.MPQArchive(str(output))
    try:
        data = archive.read_file("war3map.w3t") or b""
    finally:
        archive.close()
    _version, entries, _end = OBJECTS.read_objects_bytes(
        data,
        False,
        with_end=True,
    )
    base = None
    for entry in entries:
        old_id = entry[1].replace("\0", "")
        new_id = entry[2].replace("\0", "")
        if new_id == ident:
            return entry
        if not new_id and old_id == ident:
            base = entry
    if base is not None:
        return base
    raise RuntimeError("w3t missing stock entry " + ident)


def _validate_objects(
    output: Path,
    *,
    include_wings: bool = True,
    include_hand: bool = True,
    include_frostmourne: bool = True,
    include_warglaive: bool = True,
    include_terminals: bool = True,
    include_shops: bool = False,
    standalone_warglaive_skill: bool = False,
) -> None:
    if include_wings:
        for ident in WING_ITEMS:
            _entry(output, "w3t", ident)
    if include_hand:
        _entry(output, "w3t", HAND_ITEM)
    if include_frostmourne:
        _entry(output, "w3t", FROST_ITEM)
    if include_terminals:
        for ident in (
            TERMINAL_ITEM,
            EXCELLENT_TERMINAL_ITEM,
        ):
            _entry(output, "w3t", ident)

    if not include_hand:
        pass
    else:
        hand = _entry(output, "w3t", HAND_ITEM)
        hand_fields = _field_map(hand[3])
        if hand_fields.get("iabi") != b"A100,A101,A102,W091":
            raise RuntimeError(
                "I103.iabi is not the classic item-owned chain"
            )
        if hand_fields.get("icid") != b"A100":
            raise RuntimeError("I103.icid is not A100")
        if hand_fields.get("iusa") != 1:
            raise RuntimeError(
                "I103 is not usable from the item panel"
            )
        finger = _entry(output, "w3a", "A100")
        if _field_map(finger[3]).get("aite") != 1:
            raise RuntimeError("A100 is not marked as an item ability")

    if not include_frostmourne:
        pass
    else:
        frost = _entry(output, "w3t", FROST_ITEM)
        frost_fields = _field_map(frost[3])
        if frost_fields.get("iabi") != b"A105,A108,A109":
            raise RuntimeError(
                "I105.iabi is not the classic item-owned chain"
            )
        if frost_fields.get("icid") != b"A105":
            raise RuntimeError("I105.icid is not A105")
        frost_spell = _entry(output, "w3a", "A105")
        if frost_spell[1] != "AOws":
            raise RuntimeError("A105 must use the classic AOws shell")
        if _field_map(frost_spell[3]).get("aite") != 1:
            raise RuntimeError(
                "A105 is not marked as an item ability"
            )

    if not include_warglaive:
        pass
    elif standalone_warglaive_skill:
        charge = _entry(output, "w3a", "A113")
        charge_fields = _field_map(charge[3])
        if charge[1] != "ANcl":
            raise RuntimeError("A113 must use the classic ANcl shell")
        if charge_fields.get("Ncl2") != 2:
            raise RuntimeError("A113 is not a point-target ability")
        if charge_fields.get("Ncl3") != 1:
            raise RuntimeError("A113 target cursor is not visible")
        if charge_fields.get("Ncl6") != b"warglaivecharge":
            raise RuntimeError("A113 order ID is incorrect")
        if charge_fields.get("aite") != 0:
            raise RuntimeError(
                "standalone A113 is still marked as an item ability"
            )
        for ident in (
            "A116",
            "A117",
            "A11A",
            "A1C0",
            "A1C1",
            "A1C2",
        ):
            _entry(output, "w3a", ident)
        _entry(output, "w3h", "B660")
    else:
        warglaive = _entry(output, "w3t", WARGLAIVE_ITEM)
        warglaive_fields = _field_map(warglaive[3])
        if warglaive_fields.get("iabi") != b"A113,A110,A111":
            raise RuntimeError(
                "I106.iabi is not the classic item-owned chain"
            )
        if warglaive_fields.get("icid") != b"A113":
            raise RuntimeError("I106.icid is not A113")
        if warglaive_fields.get("iusa") != 1:
            raise RuntimeError(
                "I106 is not usable from the item panel"
            )
        charge = _entry(output, "w3a", "A113")
        charge_fields = _field_map(charge[3])
        if charge[1] != "ANcl":
            raise RuntimeError("A113 must use the classic ANcl shell")
        if charge_fields.get("Ncl2") != 2:
            raise RuntimeError("A113 is not a point-target ability")
        if charge_fields.get("Ncl3") != 1:
            raise RuntimeError("A113 target cursor is not visible")
        if charge_fields.get("Ncl6") != b"warglaivecharge":
            raise RuntimeError("A113 order ID is incorrect")
        if charge_fields.get("aite") != 1:
            raise RuntimeError(
                "A113 is not marked as an item ability"
            )
        for ident in ("A110", "A111"):
            _entry(output, "w3a", ident)
        for ident in (
            "A116",
            "A117",
            "A11A",
            "A1C0",
            "A1C1",
            "A1C2",
        ):
            _entry(output, "w3a", ident)
        _entry(output, "w3h", "B660")

    if not include_terminals:
        pass
    else:
        for ident in (
            TERMINAL_ITEM,
            EXCELLENT_TERMINAL_ITEM,
        ):
            terminal = _entry(output, "w3t", ident)
            if terminal[1] != "gcel":
                raise RuntimeError(
                    ident + " must use the classic gcel base"
                )
            fields = _field_map(terminal[3])
            if fields.get("iusa") != 1:
                raise RuntimeError(ident + " is not usable")
        for ident in ("A1B0", "A1B3", "A1B9", "A1BA"):
            _entry(output, "w3a", ident)
        frenzy = _entry(output, "w3a", "A1B4")
        if frenzy[1].strip("\0") != "Ablo":
            raise RuntimeError(
                "A1B4 must use the classic Bloodlust base"
            )
        black_arrow = _entry(output, "w3a", "A1B2")
        if black_arrow[1].strip("\0") != "ANba":
            raise RuntimeError(
                "A1B2 must use the classic Black Arrow base"
            )
        for ident in ("B64E", "B650"):
            _entry(output, "w3h", ident)
        expected_units = {
            ENGINEERING.HUB_ID,
            ENGINEERING.EXCELLENT_HUB_ID,
            ENGINEERING.ROBOT_UNIT_ID,
            ENGINEERING.EXCELLENT_ROBOT_UNIT_ID,
            ENGINEERING.POWER_FOUNTAIN_SITE_ID,
            *(
                level_id
                for level_ids in ENGINEERING.TOWER_LEVEL_IDS.values()
                for level_id in level_ids
            ),
        }
        for ident in sorted(expected_units):
            _entry(output, "w3u", ident)
        fountain_site = _entry(
            output,
            "w3u",
            ENGINEERING.POWER_FOUNTAIN_SITE_ID,
        )
        fountain_site_fields = _field_map(fountain_site[3])
        if fountain_site_fields.get("uabi") != b"Avul":
            raise RuntimeError(
                "power fountain construction site must not have auras"
            )
        for ident in (
            *ENGINEERING.VISIBLE_TOWER_TECH_IDS,
            ENGINEERING.TOWER_AUTH_TECH_ID,
        ):
            _entry(output, "w3q", ident)

    if include_shops:
        stone = _entry(output, "w3t", SHOPS.STONE_ITEM_ID)
        stone_fields = _field_map(stone[3])
        if stone_fields.get("iabi") != b"A1D1":
            raise RuntimeError("I10F.iabi is not A1D1")
        if stone_fields.get("icid") != b"A1D1":
            raise RuntimeError("I10F.icid is not A1D1")
        if stone_fields.get("iusa") != 1:
            raise RuntimeError("I10F is not usable")
        core = _entry(output, "w3t", SHOPS.WORKSHOP_CORE_ITEM_ID)
        core_fields = _field_map(core[3])
        if core_fields.get("iabi") != b"A1FA":
            raise RuntimeError("I1FA.iabi is not A1FA")
        if core_fields.get("icid") != b"A1FA":
            raise RuntimeError("I1FA.icid is not A1FA")
        if core_fields.get("iusa") != 1:
            raise RuntimeError("I1FA is not usable")
        for ident in (
            SHOPS.STONE_ABILITY_ID,
            SHOPS.WORKSHOP_MENU_OPEN_ABILITY_ID,
        ):
            ability = _entry(output, "w3a", ident)
            if ability[1].strip("\0") != "ANcl":
                raise RuntimeError(ident + " must use the ANcl base")
            if _field_map(ability[3]).get("aite") != 1:
                raise RuntimeError(
                    ident + " is not marked as an item ability"
                )

        specs = SHOPS.classic_shop_specs()
        for spec in specs:
            shop = _entry(output, "w3u", spec.unit_id)
            fields = _field_map(shop[3])
            expected_base = SHOPS.CLASSIC_SHOP_BASES[spec.unit_id]
            if shop[1].strip("\0") != expected_base:
                raise RuntimeError(
                    spec.unit_id + " does not use native shop base "
                    + expected_base
                )
            if "umdl" in fields:
                raise RuntimeError(
                    spec.unit_id
                    + " must inherit its native model instead of overriding umdl"
                )
            if fields.get("uabi") != b"Aneu,Apit":
                raise RuntimeError(
                    spec.unit_id + " does not use Aneu,Apit"
                )
            for field_id in (
                "uaen",
                "uwu1",
                "uwu2",
                "ua1b",
                "ua2b",
            ):
                if fields.get(field_id) != 0:
                    raise RuntimeError(
                        spec.unit_id + "." + field_id + " is not 0"
                    )
            if fields.get("uacq") != 0.0:
                raise RuntimeError(
                    spec.unit_id + " still has an acquisition range"
                )
            if fields.get("usei") != ",".join(spec.items).encode("utf-8"):
                raise RuntimeError(
                    spec.unit_id + " has an incorrect `usei` list"
                )
            if fields.get("umki") != ",".join(spec.items).encode("utf-8"):
                raise RuntimeError(
                    spec.unit_id + " has an incorrect `umki` list"
                )
            if fields.get("umvt") != b"none":
                raise RuntimeError(
                    spec.unit_id + " has an incorrect movement type"
                )
            for field_id in ("umvs", "umas", "umis"):
                if fields.get(field_id) != 0:
                    raise RuntimeError(
                        spec.unit_id + "." + field_id + " is not 0"
                    )
            if fields.get("umvr") != 0.0:
                raise RuntimeError(
                    spec.unit_id + " still has a turn rate"
                )
            if fields.get("upap") != b"unbuildable":
                raise RuntimeError(
                    spec.unit_id + " does not use unbuildable placement"
                )
        planner = _entry(
            output,
            "w3u",
            SHOPS.WORKSHOP_PLANNER_UNIT_ID,
        )
        planner_fields = _field_map(planner[3])
        expected_build = ",".join(
            spec.unit_id for spec in specs
        ).encode("utf-8")
        if planner_fields.get("ubui") != expected_build:
            raise RuntimeError(
                "hBF0 does not list every classic workshop"
            )

        normal_ids = tuple(
            dict.fromkeys(
                ident
                for spec in specs
                for ident in spec.purchase_items
            )
        )
        for ident in normal_ids:
            fields = _field_map(
                _item_entry_for_stock(output, ident)[3]
            )
            for field_id in ("isto", "isit", "istr"):
                if fields.get(field_id) != 1:
                    raise RuntimeError(
                        "%s.%s is not 1" % (ident, field_id)
                    )
            if fields.get("isst") != 0:
                raise RuntimeError(
                    ident + ".isst is not 0"
                )
            if fields.get("ureq") != b"":
                raise RuntimeError(
                    ident + ".ureq still has a technology prerequisite"
                )
        for ident in SHOPS.WORKSHOP_DISPLAY_ITEM_IDS:
            fields = _field_map(
                _item_entry_for_stock(output, ident)[3]
            )
            for field_id in ("isto", "isit", "istr", "isst"):
                if fields.get(field_id) != 0:
                    raise RuntimeError(
                        "%s.%s is not 0" % (ident, field_id)
                    )


def _validate_assets_deployed(output: Path, bundle: ClassicBundle) -> None:
    archive = W.MPQArchive(str(output))
    try:
        missing = [
            internal
            for _local, internal in bundle.assets
            if not archive.read_file(internal)
        ]
    finally:
        archive.close()
    if missing:
        raise RuntimeError(
            "output is missing assets: " + ", ".join(missing[:10])
        )


def _run_doctor(output: Path, work: Path) -> tuple[str, int]:
    doctor = DOCTOR / "DevosMapDoctor.py"
    if not doctor.is_file():
        return "unavailable", 0
    result = _run(
        [
            sys.executable,
            doctor,
            "check",
            output,
            "--quiet",
            "--json",
            "--game=1.27",
        ],
        cwd=ROOT,
        env={
            "PJASS": str(
                ROOT / "tools" / "alas-offline" / "assets" / "pjass.exe"
            )
        },
        allow_failure=True,
    )
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError:
        (work / "doctor-output.txt").write_text(
            (result.stdout or "") + "\n" + (result.stderr or ""),
            encoding="utf-8",
        )
        return "unparsed", 0
    verdict = str(report.get("verdict", "unknown"))
    blockers = sum(
        1
        for item in report.get("items", [])
        if item.get("severity") == "blocker"
    )
    (work / "doctor-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return verdict, blockers


def build(
    source: Path,
    output: Path,
    work: Path,
    *,
    include_wings: bool = True,
    include_hand: bool = True,
    include_frostmourne: bool = True,
    include_warglaive: bool = True,
    include_terminals: bool = True,
    include_shops: bool = True,
    standalone_warglaive_skill: bool = False,
    run_doctor: bool = True,
) -> BuildReport:
    source = source.resolve()
    output = output.resolve()
    work = work.resolve()
    if source == output:
        raise RuntimeError("output must not overwrite the clean source")
    if output.suffix.lower() != source.suffix.lower():
        raise RuntimeError("output extension must match the source map")
    if work.exists() and any(work.iterdir()):
        raise RuntimeError("work directory must be empty: " + str(work))
    if standalone_warglaive_skill:
        include_wings = False
        include_hand = False
        include_frostmourne = False
        include_warglaive = True
        include_terminals = False
        include_shops = False
    work.mkdir(parents=True, exist_ok=True)
    inspect_source(source)
    bundle = build_bundle(
        source,
        work / "artifacts",
        include_wings=include_wings,
        include_hand=include_hand,
        include_frostmourne=include_frostmourne,
        include_warglaive=include_warglaive,
        include_terminals=include_terminals,
        include_shops=include_shops,
        standalone_warglaive_skill=standalone_warglaive_skill,
    )
    if include_warglaive:
        prepare_warglaive_map_data(source, bundle)
    validate_generated_bundle(bundle)
    _validate_classic_heritage(bundle)
    objects = merge_object_data(source, work, bundle)
    if include_shops:
        for local, internal in objects:
            if internal == "war3map.w3t":
                SHOPS.patch_shop_item_stock(local)
    browser = prepare_browser(source, work, bundle)
    _validate_assets(bundle)
    _inject(source, output, work, browser, bundle, objects)
    script_bytes = _validate_script(
        output,
        work,
        include_shops=include_shops,
    )
    _validate_objects(
        output,
        include_wings=include_wings,
        include_hand=include_hand,
        include_frostmourne=include_frostmourne,
        include_warglaive=include_warglaive,
        include_terminals=include_terminals,
        include_shops=include_shops,
        standalone_warglaive_skill=standalone_warglaive_skill,
    )
    _validate_assets_deployed(output, bundle)
    verdict, blockers = (
        _run_doctor(output, work) if run_doctor else ("disabled", 0)
    )
    report = BuildReport(
        source=str(source),
        output=str(output),
        output_bytes=output.stat().st_size,
        output_sha256=hashlib.sha256(output.read_bytes()).hexdigest().upper(),
        script_bytes=script_bytes,
        object_files=[
            internal for _path, internal in objects
        ],
        assets=[internal for _path, internal in bundle.assets],
        item_count=len(bundle.item_names),
        doctor_verdict=verdict,
        doctor_blockers=blockers,
    )
    (work / "build-report.json").write_text(
        json.dumps(report.__dict__, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if blockers:
        raise RuntimeError(
            "Map Doctor 1.27 reported %d blocker(s)" % blockers
        )
    return report
