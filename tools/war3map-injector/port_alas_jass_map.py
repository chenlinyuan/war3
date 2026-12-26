"""Build the complete ALAS equipment set into one Reforged JASS map."""

from __future__ import annotations

import argparse
import importlib
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DOCTOR))

import alas_item_rules as ITEM_RULES  # noqa: E402
import apply_new_backpack as BACKPACK  # noqa: E402
import apply_reforged_migration as MIGRATION  # noqa: E402
import campaign_tech_compat as TECH_COMPAT  # noqa: E402
import merge_w3obj as M  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import port_weapon_campaign as WPN  # noqa: E402
import port_wings as P  # noqa: E402
import synthesis as SYNTHESIS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import w3i as W3I  # noqa: E402


PY = sys.executable
DEFAULT_OBJECT_SOURCE = (
    ROOT / "maps" / "port" / "lost_temple_30"
    / "LostTempleLV_BladeMaster30.w3x"
)


def force_writable(path: Path) -> None:
    try:
        path.chmod(path.stat().st_mode | stat.S_IWRITE)
    except OSError:
        pass


def read_script(archive) -> tuple[str, bytes, bytes]:
    for internal in (
        "war3map.j",
        "scripts\\war3map.j",
        "Scripts\\war3map.j",
    ):
        data = archive.read_file(internal) or b""
        if data:
            lua = (
                archive.read_file("war3map.lua")
                or archive.read_file("scripts\\war3map.lua")
                or archive.read_file("Scripts\\war3map.lua")
                or b""
            )
            return internal, data, lua
    lua = (
        archive.read_file("war3map.lua")
        or archive.read_file("scripts\\war3map.lua")
        or archive.read_file("Scripts\\war3map.lua")
        or b""
    )
    return "war3map.j", b"", lua


def prefixed_map_title(raw_name: object, fallback: str) -> str:
    value = (
        raw_name.decode("utf-8", "replace")
        if isinstance(raw_name, bytes)
        else str(raw_name or "")
    ).strip()
    if not value or re.fullmatch(r"\s*TRIGSTR_0*\d+\s*", value, re.I):
        value = fallback.strip()
    if re.match(r"(?i)^alas(?:\s|$)", value):
        return value
    return "alas " + value if value else "alas"


def output_display_title(output: Path) -> str:
    raw_name: object = b""
    try:
        archive = W.MPQArchive(str(output))
        try:
            info_data = archive.read_file("war3map.w3i") or b""
        finally:
            archive.close()
        if info_data:
            raw_name = W3I.parse_or_tolerant(info_data).get("name", b"")
    except Exception:
        pass
    fallback = (
        output.stem[4:].lstrip()
        if output.stem.lower().startswith("alas")
        else output.stem
    )
    return prefixed_map_title(raw_name, fallback)


def run(args: list[object], env: dict[str, str] | None = None) -> None:
    text = [str(value) for value in args]
    print(">>>", " ".join(text), flush=True)
    if subprocess.run(text, env=env).returncode:
        raise SystemExit("command failed: " + " ".join(text))


def target_object_files(source: Path) -> dict[str, bytes]:
    archive = W.MPQArchive(str(source))
    try:
        return {
            extension: archive.read_file("war3map." + extension) or b""
            for extension in ("w3a", "w3t", "w3u", "w3h", "w3q")
        }
    finally:
        archive.close()


def prepare_backpack_bundle(
    work: Path,
    panels: tuple[str, ...],
    universal_talents: bool,
    agility_backpack_base_id: str | None = None,
) -> tuple[Path, Path]:
    root = work / "new-backpack"
    root.mkdir(parents=True, exist_ok=True)
    item_path = root / "B30B.w3t"
    item_path.write_bytes(BACKPACK.backpack_entry(panels))
    module = BACKPACK.prepare_jass_module(
        root,
        universal_talents,
        agility_backpack_base_id,
    )
    return item_path, module


def prepare_reforged_info(
    source: Path,
    work: Path,
    enabled: bool,
) -> Path | None:
    if not enabled:
        return None
    archive = W.MPQArchive(str(source))
    try:
        original = archive.read_file("war3map.w3i")
    finally:
        archive.close()
    if not original:
        raise SystemExit("map is missing war3map.w3i")
    updated, status = MIGRATION.migrated_map_info(
        original,
        source.name,
    )
    print("reforged map-info: " + status, flush=True)
    if updated == original:
        return None
    path = work / "new-backpack" / "war3map.w3i"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(updated)
    return path


def parse_extra_assets(
    specs: list[str],
) -> list[tuple[Path, str]]:
    assets: list[tuple[Path, str]] = []
    for spec in specs:
        local_text, separator, internal = spec.partition("=")
        if not separator or not internal:
            raise SystemExit("--extra-asset must be LOCAL=INTERNAL")
        local = Path(local_text).resolve()
        if not local.is_file():
            raise SystemExit("extra asset file missing: " + str(local))
        assets.append((local, internal.replace("/", "\\")))
    return assets


def missing_extra_assets(
    source: Path,
    assets: list[tuple[Path, str]],
) -> list[tuple[Path, str]]:
    archive = W.MPQArchive(str(source))
    selected: list[tuple[Path, str]] = []
    try:
        for local, internal in assets:
            existing = archive.read_file(internal)
            if not existing:
                selected.append((local, internal))
            elif existing != local.read_bytes():
                print(
                    "preserves map-local asset variant: " + internal,
                    flush=True,
                )
    finally:
        archive.close()
    return selected


def merge_objects(
    source: Path,
    work: Path,
    wing_sources: dict[str, Path],
    weapon_sources: dict[str, Path],
    extra_sources: dict[str, list[Path]] | None = None,
) -> list[tuple[Path, str]]:
    originals = target_object_files(source)
    object_sources = {
        "w3a": [
            wing_sources["hand_w3a"],
            weapon_sources["w3a"],
            wing_sources["w3a"],
        ],
        "w3t": [
            wing_sources["hand_w3t"],
            weapon_sources["w3t"],
            wing_sources["w3t"],
        ],
        "w3u": [
            wing_sources["w3u"],
            *([weapon_sources["w3u"]] if "w3u" in weapon_sources else []),
        ],
        "w3h": [wing_sources["w3h"]],
    }
    for extension, sources in (extra_sources or {}).items():
        object_sources.setdefault(extension, []).extend(sources)
    output_dir = work / "_obj_final"
    output_dir.mkdir(parents=True, exist_ok=True)
    merged_files = []
    for extension, sources in object_sources.items():
        target = output_dir / ("base." + extension)
        with_levels = extension in ("w3a", "w3q")
        original = originals.get(extension) or b""
        target.write_bytes(
            original
            if original
            else ITEM.OBJ.write_objects_bytes(3, [], with_levels)
        )
        merged = output_dir / ("merged." + extension)
        M.merge_files(
            str(merged),
            [str(target)] + [str(path) for path in sources],
        )
        if extension in ("w3a", "w3t"):
            ITEM_RULES.patch_file(merged, extension)
        merged_files.append((merged, "war3map." + extension))
    return merged_files


def combine_extra_script(work: Path, script_dirs: list[str]) -> Path | None:
    if not script_dirs:
        return None
    target = work / "_extra_lua_script"
    target.mkdir(parents=True, exist_ok=True)
    globals_text = []
    functions_text = []
    for raw_dir in script_dirs:
        script_dir = Path(raw_dir).resolve()
        for name in ("g.j", "f.j"):
            if not (script_dir / name).is_file():
                raise SystemExit(
                    "extra Lua script directory is incomplete: "
                    + str(script_dir)
                )
        globals_text.append(
            (script_dir / "g.j").read_text(encoding="utf-8")
        )
        functions_text.append(
            (script_dir / "f.j").read_text(encoding="utf-8")
        )
    (target / "g.j").write_text(
        "\n\n".join(globals_text),
        encoding="utf-8",
    )
    (target / "f.j").write_text(
        "\n\n".join(functions_text),
        encoding="utf-8",
    )
    return target


def patch_lua_shop_stock(
    source: Path,
    object_dir: Path,
    merged: dict[str, bytes],
) -> None:
    if not SYNTHESIS.is_lost_temple_source(source):
        return
    merged_w3t = object_dir / "merged.w3t"
    SYNTHESIS.patch_shop_item_stock(merged_w3t)
    merged["war3map.w3t"] = merged_w3t.read_bytes()


def patch_lua_lich_range(
    source: Path,
    object_dir: Path,
    merged: dict[str, bytes],
) -> None:
    if not SYNTHESIS.is_lost_temple_source(source):
        return
    ITEM.patch_losttemple_lich_attack_range(object_dir)
    merged["war3map.w3u"] = (object_dir / "merged.w3u").read_bytes()


def build_lua_map(
    source: Path,
    output: Path,
    work: Path,
    config_name: str,
    object_source: Path,
    extra_scripts: list[str],
    extra_objects: list[str],
    extra_assets: list[tuple[Path, str]],
    new_backpack: bool,
    backpack_panels: tuple[str, ...],
    universal_talents: bool,
    reforged_data: bool,
    agility_backpack_base_id: str | None = None,
) -> int:
    if output.suffix.lower() != source.suffix.lower():
        raise SystemExit("output extension must match the source map")
    config = importlib.import_module(config_name)
    weapon_ids = getattr(
        config,
        "WEAPONS",
        {"frostmourne": "I105", "warglaive": "I106"},
    )
    env = dict(__import__("os").environ)
    env["WINGS_CONFIG"] = config_name
    env["ALAS_REPORT_DIR"] = str(work / "inject-report")
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    backpack_module: Path | None = None
    extra_files: dict[str, bytes] = {}
    if new_backpack:
        backpack_item, backpack_module = prepare_backpack_bundle(
            work,
            backpack_panels,
            universal_talents,
            agility_backpack_base_id,
        )
        extra_objects = list(extra_objects) + [
            "w3t=" + str(backpack_item)
        ]
        extra_scripts = list(extra_scripts) + [str(backpack_module)]
    info_path = prepare_reforged_info(
        source,
        work,
        bool(new_backpack or reforged_data),
    )

    wing_sources = ITEM.prepare_wings(work, config_name)
    trail_sources = [source]
    if wing_sources.get("w3u"):
        trail_sources.append(wing_sources["w3u"])
    for spec in extra_objects:
        extension, separator, source_text = spec.partition("=")
        if separator and extension == "w3u":
            trail_sources.append(Path(source_text).resolve())
    weapon_sources = WPN.build_sources(
        work,
        object_source,
        weapon_ids,
        config.BUFFS["warglaive_charge"],
        trail_sources=trail_sources,
    )
    warglaive_module = WPN.build_warglaive_module(
        work,
        weapon_ids["warglaive"],
        debug_logging=os.environ.get("ALAS_RUNTIME_DEBUG_LOGS") == "1",
    )
    ITEM.patch_frostmourne_source(
        weapon_sources,
        strength_nova=False,
    )
    ITEM.patch_warglaive_sources(weapon_sources)
    sources: dict[str, list[Path]] = {
        "w3a": [
            wing_sources["hand_w3a"],
            weapon_sources["w3a"],
            wing_sources["w3a"],
        ],
        "w3t": [
            wing_sources["hand_w3t"],
            weapon_sources["w3t"],
            wing_sources["w3t"],
        ],
        "w3u": [
            wing_sources["w3u"],
            *([weapon_sources["w3u"]] if "w3u" in weapon_sources else []),
        ],
        "w3h": [wing_sources["w3h"]],
    }
    for spec in extra_objects:
        extension, separator, source_text = spec.partition("=")
        if not separator or extension not in (
            "w3a",
            "w3t",
            "w3h",
            "w3u",
            "w3q",
        ):
            raise SystemExit(
                "--extra-object must be w3a=, w3t=, w3h=, "
                "w3u=, or w3q=PATH"
            )
        path = Path(source_text).resolve()
        if not path.is_file():
            raise SystemExit("extra object file missing: " + str(path))
        sources[extension].append(path)
    expected_objects = {
        ext: set().union(
            *(ITEM.object_ids(path, ext) for path in paths)
        )
        for ext, paths in sources.items()
    }
    item_count, skill_count = ITEM.build_tables(
        work,
        source,
        wing_sources,
        sources,
    )
    print("tables: %d items, %d skills" % (item_count, skill_count))
    browser_dir = ITEM.prepare_browser(
        work,
        expected_objects["w3a"],
        config.HAND["item"],
        weapon_ids["frostmourne"],
        weapon_ids["warglaive"],
    )
    assets = ITEM.make_assets(work)
    assets.extend(missing_extra_assets(source, extra_assets))
    asset_names = [internal for _path, internal in assets]
    item_active = ITEM.selected_equipment_mode() == "item"
    object_dir = work / "_obj_item_skill_map"
    merged = ITEM.merge_chapter_objects(
        source,
        object_dir,
        sources,
        asset_names,
        item_active,
    )
    patch_lua_lich_range(source, object_dir, merged)
    patch_lua_shop_stock(source, object_dir, merged)
    extra_script = combine_extra_script(work, extra_scripts)
    module = ITEM.build_lua_module(
        work,
        browser_dir,
        item_active,
        output_suffix=source.stem,
        extra_script=extra_script,
        warglaive_dir=warglaive_module,
    )
    if extra_script is not None:
        extra_functions = (
            extra_script / "f.j"
        ).read_text(encoding="utf-8")
        if "function TT_Init takes" in extra_functions:
            if b"function TT_Init()" not in module:
                raise SystemExit("universal talent Lua init is missing")
            if b'__alasRunInit("TALENT", TT_Init)' not in module:
                raise SystemExit(
                    "universal talent Lua init is not guarded"
                )
        if "function WED_Init takes" in extra_functions:
            if b"function WED_Init()" not in module:
                raise SystemExit("wild drop Lua init is missing")
            if b'__alasRunInit("WED", WED_Init)' not in module:
                raise SystemExit("wild drop Lua init is not guarded")
        if "function ALUI_Init takes" in extra_functions:
            if b"function ALUI_Init()" not in module:
                raise SystemExit("unit-info Lua init is missing")
            if b'__alasRunInit("UNITINFO", ALUI_Init)' not in module:
                raise SystemExit("unit-info Lua init is not guarded")
    if info_path is not None:
        extra_files["war3map.w3i"] = info_path.read_bytes()
    ITEM.inject_chapter(
        source,
        output,
        module,
        merged,
        assets,
        extra_files,
    )
    ITEM.validate_chapter(
        output,
        expected_objects,
        item_active,
    )
    if new_backpack:
        BACKPACK.verify_map(
            output,
            backpack_panels,
            universal_talents,
            agility_backpack_base_id,
        )
    title = output_display_title(output)
    run([PY, HERE / "_patch_hm3w_name.py", output, title])
    print("chapters: 1")
    print("display title:", title)
    print("output:", output)
    print("bytes:", output.stat().st_size)
    print(
        "sha256:",
        __import__("hashlib").sha256(output.read_bytes()).hexdigest().upper(),
    )
    return 0


def build(args: argparse.Namespace) -> int:
    source = args.map.resolve()
    work = args.work.resolve()
    output = args.output.resolve()
    object_source = args.object_source.resolve()
    if source.suffix.lower() not in (".w3x", ".w3m"):
        raise SystemExit("single-map mode requires .w3x or .w3m")
    if output.suffix.lower() != source.suffix.lower():
        raise SystemExit("output extension must match the source map")
    if output == source:
        raise SystemExit("output must not overwrite the clean source map")
    if work.exists() and any(work.iterdir()):
        raise SystemExit("work directory must be empty")
    if not source.is_file() or not object_source.is_file():
        raise SystemExit("source map or weapon object source missing")
    backpack_panels = BACKPACK.parse_panels(
        args.new_backpack_panels
    )

    archive = W.MPQArchive(str(source))
    try:
        script_internal, jass, lua = read_script(archive)
    finally:
        archive.close()
    if lua:
        if b"WG_Init" in lua or b"IB_Init" in lua:
            raise SystemExit(
                "source map already contains the ALAS runtime"
            )
        return build_lua_map(
            source,
            output,
            work,
            args.config,
            object_source,
            args.extra_script,
            args.extra_object,
            parse_extra_assets(args.extra_asset),
            args.new_backpack,
            backpack_panels,
            args.universal_talents,
            args.reforged_data,
            args.agility_backpack_base,
        )
    if not jass:
        raise SystemExit("map has no war3map.j")
    if b"WG_Init" in jass or b"IB_Init" in jass:
        raise SystemExit("source map already contains the ALAS runtime")

    work.mkdir(parents=True, exist_ok=True)
    backpack_module: Path | None = None
    backpack_item: Path | None = None
    if args.new_backpack:
        backpack_item, backpack_module = prepare_backpack_bundle(
            work,
            backpack_panels,
            args.universal_talents,
            args.agility_backpack_base,
        )
    info_path = prepare_reforged_info(
        source,
        work,
        bool(args.new_backpack or args.reforged_data),
    )
    base_script: Path | None = None
    if args.suppress_source_backpack_auto:
        source_call = b"call UnitAddItemByIdSwapped('B30B', u)"
        source_count = jass.count(source_call)
        if source_count > 1:
            raise SystemExit(
                "expected at most one source B30B autogrant call, found %d"
                % source_count
            )
        if source_count == 1:
            base_script = work / "_base_no_source_backpack.j"
            base_script.write_bytes(jass.replace(source_call, b""))
    config_name = args.config
    config_dir = Path(
        __import__("os").environ.get("ALAS_UNITIDS_DIR", str(HERE))
    )
    config_path = config_dir / (config_name + ".py")
    if not config_path.is_file():
        raise SystemExit("map wing config not found: " + str(config_path))
    config = importlib.import_module(config_name)
    weapon_ids = getattr(
        config, "WEAPONS",
        {"frostmourne": "I105", "warglaive": "I106"},
    )
    env = dict(__import__("os").environ)
    env["WINGS_CONFIG"] = config_name
    env["ALAS_REPORT_DIR"] = str(work / "inject-report")
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    extra_sources: dict[str, list[Path]] = {}
    for spec in args.extra_object:
        extension, separator, source_text = spec.partition("=")
        if not separator or extension not in (
            "w3a",
            "w3t",
            "w3h",
            "w3u",
            "w3q",
        ):
            raise SystemExit(
                "--extra-object must be w3a=, w3t=, w3h=, "
                "w3u=, or w3q=PATH"
            )
        path = Path(source_text).resolve()
        if not path.is_file():
            raise SystemExit("extra object file missing: " + str(path))
        extra_sources.setdefault(extension, []).append(path)
    if backpack_item is not None:
        extra_sources.setdefault("w3t", []).append(backpack_item)

    wing_sources = ITEM.prepare_wings(work, config_name)
    trail_sources = [source]
    if wing_sources.get("w3u"):
        trail_sources.append(wing_sources["w3u"])
    trail_sources.extend(extra_sources.get("w3u", []))
    weapon_sources = WPN.build_sources(
        work,
        object_source,
        weapon_ids,
        config.BUFFS["warglaive_charge"],
        trail_sources=trail_sources,
    )
    browser_sources: dict[str, list[Path]] = {
        "w3a": [
            wing_sources["hand_w3a"],
            weapon_sources["w3a"],
            wing_sources["w3a"],
        ],
        "w3t": [
            wing_sources["hand_w3t"],
            weapon_sources["w3t"],
            wing_sources["w3t"],
        ],
        "w3u": [
            wing_sources["w3u"],
            *(
                [weapon_sources["w3u"]]
                if "w3u" in weapon_sources
                else []
            ),
        ],
        "w3h": [wing_sources["w3h"]],
    }
    for extension, paths in extra_sources.items():
        browser_sources.setdefault(extension, []).extend(paths)
    browser_object_ids = {
        extension: set().union(
            *(ITEM.object_ids(path, extension) for path in paths)
        )
        for extension, paths in browser_sources.items()
    }
    item_count, skill_count = ITEM.build_tables(
        work,
        source,
        wing_sources,
        browser_sources,
    )
    print(
        "browser tables: %d items, %d skills"
        % (item_count, skill_count),
        flush=True,
    )
    browser = ITEM.prepare_browser(
        work,
        browser_object_ids["w3a"],
        config.HAND["item"],
        weapon_ids["frostmourne"],
        weapon_ids["warglaive"],
    )
    frostmourne = WPN.build_frostmourne_module(
        work, weapon_ids["frostmourne"]
    )
    warglaive = WPN.build_warglaive_module(
        work,
        weapon_ids["warglaive"],
        debug_logging=os.environ.get("ALAS_RUNTIME_DEBUG_LOGS") == "1",
    )
    item_active = ITEM.selected_equipment_mode() == "item"
    prepare_scripts = (
        ITEM.prepare_jass_item_scripts
        if item_active
        else ITEM.prepare_jass_command_scripts
    )
    equipment_wings, equipment_frostmourne, equipment_warglaive = (
        prepare_scripts(
            work,
            ROOT / "scripts" / "wings",
            frostmourne,
            warglaive,
        )
    )
    startup = ITEM.prepare_alas_startup(
        work,
        losttemple_test_kit=SYNTHESIS.is_lost_temple_source(source),
    )
    load_sync = ITEM.prepare_jass_load_sync(work)
    tech_compat = TECH_COMPAT.prepare_bundle(work)
    if TECH_COMPAT.needs_robs_compat(source):
        print("legacy Robs dependency detected", flush=True)
    else:
        print("legacy Robs compatibility grant enabled", flush=True)
    assets = ITEM.make_assets(work)
    assets.extend(
        missing_extra_assets(
            source,
            parse_extra_assets(args.extra_asset),
        )
    )
    objects = merge_objects(
        source, work, wing_sources, weapon_sources, extra_sources
    )
    ITEM.configure_equipment_ownership(
        work / "_obj_final", item_active
    )
    if SYNTHESIS.is_lost_temple_source(source):
        ITEM.patch_losttemple_lich_attack_range(work / "_obj_final")
        if args.universal_talents:
            ITEM.patch_losttemple_agility_charge_description(
                work / "_obj_final"
            )
        SYNTHESIS.patch_shop_item_stock(
            work / "_obj_final" / "merged.w3t"
        )
    if args.backpack_talent:
        ITEM.set_object_mod_value(
            work / "_obj_final" / "merged.w3t",
            "w3t",
            "B30B",
            "iabi",
            0,
            0,
            "AIni,AEqu,ASde," + args.backpack_talent_id,
        )

    script_dirs = [
        equipment_wings,
        equipment_frostmourne,
        equipment_warglaive,
        load_sync,
        Path(browser),
        startup,
        tech_compat,
    ]
    if backpack_module is not None:
        script_dirs.append(backpack_module)
    script_dirs.extend(Path(path).resolve() for path in args.extra_script)
    P.check_script_clash(str(source), [str(path) for path in script_dirs])
    output.parent.mkdir(parents=True, exist_ok=True)
    force_writable(output)
    shutil.copy2(source, output)
    force_writable(output)
    inject = [
        PY, HERE / "inject_native.py", output, "--no-backup",
        "--script-internal", script_internal,
    ]
    if base_script is not None:
        inject += ["--base-script", str(base_script)]
    for script_dir in script_dirs:
        inject += ["--script", script_dir]
    for local, internal in objects:
        inject += ["--file", "%s=%s" % (local, internal)]
    for local, internal in assets:
        inject += [
            "--file", "%s=%s" % (local, internal),
            "--store", internal,
        ]
    if info_path is not None:
        inject += ["--file", "%s=war3map.w3i" % info_path]
    run(inject, env)
    if args.new_backpack:
        BACKPACK.verify_map(
            output,
            backpack_panels,
            args.universal_talents,
            args.agility_backpack_base,
        )

    title = output_display_title(output)
    run([PY, HERE / "_patch_hm3w_name.py", output, title])
    print("chapters: 1")
    print("display title:", title)
    print("output:", output)
    print("bytes:", output.stat().st_size)
    print(
        "sha256:",
        __import__("hashlib").sha256(output.read_bytes()).hexdigest().upper(),
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--object-source", type=Path, default=DEFAULT_OBJECT_SOURCE
    )
    parser.add_argument("--extra-script", action="append", default=[])
    parser.add_argument("--extra-object", action="append", default=[])
    parser.add_argument("--extra-asset", action="append", default=[])
    parser.add_argument("--reforged-data", action="store_true")
    parser.add_argument("--new-backpack", action="store_true")
    parser.add_argument(
        "--new-backpack-panels",
        default="inventory,equipment,stats,talents",
    )
    parser.add_argument(
        "--agility-backpack-base",
        default=None,
    )
    parser.add_argument("--universal-talents", action="store_true")
    parser.add_argument("--backpack-talent", action="store_true")
    parser.add_argument("--backpack-talent-id", default="ATal")
    parser.add_argument("--suppress-source-backpack-auto", action="store_true")
    return build(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
