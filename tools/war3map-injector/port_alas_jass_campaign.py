#!/usr/bin/env python3
"""Build a complete ALAS item/wing/weapon release for a JASS campaign.

The release includes the complete per-chapter item and skill browser,
Archimonde Hand (``I103``), four wings (``I100/I101/I102/I104``),
Frostmourne (``I105``), and the Warglaive of Azzinoth (``I106``).

Objects, scripts, and all assets are injected into each chapter in one MPQ
write.  This avoids a second hash-table expansion after chapter-local assets
have made protected archive entries unaddressable.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "recover"))

import fix_alas_campaign_names as NAMES  # noqa: E402
import fix_campaign_loading_art as LOADING_ART  # noqa: E402
import alas_item_rules as ITEM_RULES  # noqa: E402
import apply_new_backpack as BACKPACK  # noqa: E402
import apply_reforged_migration as MIGRATION  # noqa: E402
import _campaign_patch_registry as CAMPAIGN_PATCHES  # noqa: E402
import campaign_plugins as CAMPAIGN_PLUGINS  # noqa: E402
import campaign_tech_compat as TECH_COMPAT  # noqa: E402
import campaign_paths as CAMP  # noqa: E402
import campaign_extended_cache as EXTENDED_CACHE  # noqa: E402
import generated_ids as GENERATED  # noqa: E402
import merge_w3obj as M  # noqa: E402
import mpq_patch as MP  # noqa: E402
import official_campaign_metadata as OFFICIAL  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import port_weapon_campaign as WPN  # noqa: E402
import port_wings as WING_PORT  # noqa: E402
import universal_talents as TALENT_BUNDLE  # noqa: E402
import wild_equipment_drops as WILD_DROPS  # noqa: E402
import war3mpq as W  # noqa: E402
import compact_campaign as COMPACT  # noqa: E402
import reforged_ability_slk as ABILITY_SLK  # noqa: E402

PY = sys.executable
WING_DIR = ROOT / "scripts" / "wings"
KNOWN_GARITHOS_SKIP_FIX = b"ALAS_GARITHOS_DWARF_SKIP_FIX"
TALENT_CACHE_MARKER = b"ALAS_TALENT_CACHE_V2"
OLD_TALENT_CACHE_MARKER = b"ALAS_TALENT_CACHE_V1"
CAMPAIGN_CACHE_AUDIT_MARKER = b"ALAS_CAMPAIGN_CACHE_AUDIT_V2"
PREVIOUS_NATIVE_CAMPAIGN_STATE_MARKER = b"ALAS_NATIVE_CAMPAIGN_STATE_V1"
NATIVE_CAMPAIGN_STATE_MARKER = b"ALAS_NATIVE_TALENT_SNAPSHOT_V1"


def run(args: list[object], env: dict[str, str] | None = None) -> None:
    text = [str(value) for value in args]
    print(">>>", " ".join(text), flush=True)
    if subprocess.run(text, env=env).returncode:
        raise SystemExit("command failed: " + " ".join(text))


def final_pack_args(
    source: Path,
    work: Path,
    output: Path,
    extra_files: list[tuple[Path, str]] | None = None,
    chapters: list[str] | None = None,
    manifest: Path | None = None,
) -> list[object]:
    """Pack only the chapter maps already injected by the one-pass build.

    Campaign-level object data and assets are merged into every target
    chapter before this step. Replacing campaign-root entries would require
    expanding protected MPQ hash tables and can make unlisted resources
    unnameable, so the final pack must preserve that root byte-for-byte.
    """
    args: list[object] = [
        PY,
        HERE / "port_wings_campaign.py",
        "pack",
        source,
        "--work",
        work,
        "--out",
        output,
        "--chapters-only",
    ]
    if manifest is not None:
        args.extend(["--manifest", manifest])
        return args
    for local, internal in extra_files or []:
        args.extend([
            "--file",
            "%s=%s" % (local, internal),
        ])
    for chapter in chapters or []:
        args.extend(["--chapter", chapter])
    return args


def write_final_pack_manifest(
    path: Path,
    extra_files: list[tuple[Path, str]] | None,
    chapters: list[str] | None,
) -> Path:
    """Write final-pack arguments to JSON to avoid Windows command limits."""
    data = {
        "version": 1,
        "files": [
            {
                "source": str(Path(local).resolve()),
                "internal": internal,
            }
            for local, internal in (extra_files or [])
        ],
        "chapters": list(chapters or []),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def patch_campaign_imports(
    data: bytes | None,
    internal_names: list[str],
) -> bytes:
    """Add campaign-root assets without discarding existing imports."""
    version = 1
    records: list[tuple[int, bytes]] = []
    trailing = b""
    if data:
        if len(data) < 8:
            raise SystemExit("war3campaign.imp is shorter than its header")
        version, count = struct.unpack_from("<ii", data, 0)
        if version not in (1, 2) or not 0 <= count <= 100000:
            raise SystemExit(
                "unsupported war3campaign.imp version/count: %d/%d"
                % (version, count)
            )
        offset = 8
        for _ in range(count):
            if offset >= len(data):
                raise SystemExit("war3campaign.imp entry is truncated")
            marker = data[offset]
            offset += 1
            end = data.find(b"\0", offset)
            if end < 0:
                raise SystemExit("war3campaign.imp path is unterminated")
            records.append((marker, data[offset:end]))
            offset = end + 1
        trailing = data[offset:]

    existing = set()
    for marker, path in records:
        effective = path
        if (
            marker == 0x08
            and not path.lower().startswith(b"war3campimported\\")
        ):
            effective = b"war3campImported\\" + path
        existing.add(effective.replace(b"/", b"\\").lower())

    for internal in internal_names:
        path = internal.replace("/", "\\").encode("utf-8")
        if not path or len(path) > 255:
            raise SystemExit(
                "war3campaign.imp path length is invalid: " + internal
            )
        key = path.lower()
        if key in existing:
            continue
        records.append((0x0D, path))
        existing.add(key)

    rebuilt = bytearray(struct.pack("<ii", version, len(records)))
    for marker, path in records:
        rebuilt.append(marker)
        rebuilt.extend(path)
        rebuilt.append(0)
    rebuilt.extend(trailing)
    return bytes(rebuilt)


def prepare_campaign_shared_assets(
    source: Path,
    work: Path,
    assets: list[tuple[Path, str]],
) -> list[tuple[Path, str]]:
    """Stage campaign-level assets for the one final outer archive write."""
    if not assets:
        return []
    archive = W.MPQArchive(str(source))
    try:
        original_imports = archive.read_file("war3campaign.imp")
    finally:
        archive.close()
    root = work / "campaign-root"
    root.mkdir(parents=True, exist_ok=True)
    imports_path = root / "war3campaign.imp"
    imports_path.write_bytes(
        patch_campaign_imports(
            original_imports,
            [internal for _local, internal in assets],
        )
    )
    patches = list(assets)
    patches.append((imports_path, "war3campaign.imp"))
    return patches


def merge_shared_assets(
    *groups: list[tuple[Path, str]],
) -> list[tuple[Path, str]]:
    merged: list[tuple[Path, str]] = []
    by_name: dict[str, tuple[Path, str]] = {}
    for group in groups:
        for local, internal in group:
            key = internal.replace("/", "\\").casefold()
            existing = by_name.get(key)
            if existing is not None:
                if local.read_bytes() != existing[0].read_bytes():
                    raise SystemExit(
                        "campaign shared asset has conflicting bytes: "
                        + internal
                    )
                continue
            by_name[key] = (local, internal)
            merged.append((local, internal))
    return merged


def validate_campaign_shared_assets(
    path: Path,
    assets: list[tuple[Path, str]],
) -> None:
    """Verify campaign-root shared assets after the final archive write."""
    if not assets:
        return
    archive = W.MPQArchive(str(path))
    try:
        missing = []
        mismatched = []
        for local, internal in assets:
            actual = archive.read_file(internal)
            if actual is None:
                missing.append(internal)
            elif actual != local.read_bytes():
                mismatched.append(internal)
        imports = archive.read_file("war3campaign.imp") or b""
    finally:
        archive.close()
    if missing:
        raise SystemExit(
            "campaign root is missing shared assets: "
            + ", ".join(missing[:8])
        )
    if mismatched:
        raise SystemExit(
            "campaign root has mismatched shared assets: "
            + ", ".join(mismatched[:8])
        )
    expected = patch_campaign_imports(
        imports,
        [internal for _local, internal in assets],
    )
    if expected != imports:
        raise SystemExit(
            "war3campaign.imp is missing shared asset registrations"
        )


def patch_campaign_root_files(
    path: Path,
    patches: list[tuple[str, bytes]],
    work: Path,
) -> None:
    if not patches:
        return
    fd, temp_name = tempfile.mkstemp(
        suffix=".w3n",
        dir=str(path.parent),
    )
    os.close(fd)
    temporary = Path(temp_name)
    try:
        MP.patch(
            str(path),
            patches,
            out_path=str(temporary),
            backup=False,
        )
        check = W.MPQArchive(str(temporary))
        try:
            for internal, expected in patches:
                if check.read_file(internal) != expected:
                    raise SystemExit(
                        "%s campaign loading-art read-back failed: %s"
                        % (path.name, internal)
                    )
        finally:
            check.close()
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def campaign_object_ids(path: Path) -> set[str]:
    archive = W.MPQArchive(str(path))
    try:
        found = set()
        for extension in ("w3a", "w3t", "w3u", "w3h", "w3q"):
            if not archive.read_file("war3map." + extension):
                continue
            _version, entries = ITEM.read_objects(
                archive, "war3map." + extension,
                extension in ("w3a", "w3q"),
            )
            for _table, _old, new, _mods in entries:
                ident = new.replace("\0", "")
                if ident:
                    found.add(ident)
        return found
    finally:
        archive.close()


WING_GENERATED_OBJECTS = {
    "w3a": "_wing.w3a",
    "w3t": "_wing_item.w3t",
    "w3u": "_wing_unit.w3u",
    "w3h": "_wing_buff.w3h",
}


def collect_campaign_generated_sources(
    weapon_sources: dict[str, Path],
    extra_objects: dict[str, list[Path]],
    campaign_loot,
) -> dict[str, list[Path]]:
    """Collect every generated object file merged into target chapters."""
    result: dict[str, list[Path]] = {}
    for extension in ("w3a", "w3t", "w3u", "w3h", "w3q"):
        inputs: list[Path] = []
        if extension in ("w3a", "w3t") or (
            extension == "w3u" and extension in weapon_sources
        ):
            inputs.append(weapon_sources[extension])
        wing_name = WING_GENERATED_OBJECTS.get(extension)
        if wing_name is not None:
            wing = HERE / wing_name
            if wing.is_file():
                inputs.append(wing)
        if extension in extra_objects:
            inputs.extend(extra_objects[extension])
        if (
            campaign_loot is not None
            and extension in campaign_loot.object_sources
        ):
            inputs.append(campaign_loot.object_sources[extension])
        if inputs:
            result[extension] = inputs
    return result


def campaign_root_object_sources(
    weapon_sources: dict[str, Path],
) -> dict[str, list[Path]]:
    """Return the wing/weapon subset traditionally merged at campaign root."""
    result: dict[str, list[Path]] = {}
    for extension, wing_name in WING_GENERATED_OBJECTS.items():
        inputs: list[Path] = []
        wing = HERE / wing_name
        if wing.is_file():
            inputs.append(wing)
        if extension in ("w3a", "w3t") and extension in weapon_sources:
            inputs.append(weapon_sources[extension])
        if inputs:
            result[extension] = inputs
    return result


def campaign_source_ability_ids(base: Path) -> set[str]:
    """Scan the campaign root and every extracted chapter for ability IDs."""
    found: set[str] = set()
    root = base / "war3campaign.w3a"
    if root.is_file():
        found.update(
            GENERATED.used_ids_in_file(root, "w3a")
        )
    chapters = sorted(
        path
        for pattern in ("*.w3x", "*.w3m")
        for path in base.rglob(pattern)
        if path.is_file()
    )
    for chapter in chapters:
        archive = W.MPQArchive(str(chapter))
        try:
            data = archive.read_file("war3map.w3a") or b""
        finally:
            archive.close()
        if data:
            found.update(
                GENERATED.used_ids_in_bytes(data, "w3a")
            )
    return found


def prepare_campaign_generated_id_map(
    base: Path,
    work: Path,
    generated_objects: list[Path],
    provided: dict[str, str] | None = None,
) -> dict[str, str]:
    """Allocate one campaign-wide map against root and chapter IDs."""
    try:
        result = GENERATED.prepare_mapping(
            campaign_source_ability_ids(base),
            generated_objects,
            provided,
        )
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    GENERATED.write_id_map(
        work / "generated-id-map.json",
        result,
    )
    return result


def remap_generated_object_sources(
    work: Path,
    label: str,
    sources: dict[str, list[Path]],
    id_map: dict[str, str],
) -> dict[str, list[Path]]:
    """Copy generated object data and apply the campaign-wide ID map."""
    stage = work / "_generated_objects" / label
    stage.mkdir(parents=True, exist_ok=True)
    prepared: dict[str, list[Path]] = {}
    for extension, paths in sources.items():
        copies: list[Path] = []
        for index, path in enumerate(paths):
            digest = hashlib.sha1(
                str(path).encode("utf-8")
            ).hexdigest()[:8]
            copy = stage / (
                "%s-%02d-%s.%s"
                % (path.stem, index, digest, extension)
            )
            copy.write_bytes(path.read_bytes())
            GENERATED.remap_object_file(copy, extension, id_map)
            copies.append(copy)
        prepared[extension] = copies
    return prepared


def merge_campaign_generated_root(
    base: Path,
    work: Path,
    sources: dict[str, list[Path]],
    id_map: dict[str, str],
) -> None:
    """Merge mapped wing/weapon objects into the campaign root."""
    prepared = remap_generated_object_sources(
        work,
        "campaign-root",
        sources,
        id_map,
    )
    for extension, paths in prepared.items():
        if not paths:
            continue
        target = base / ("war3campaign." + extension)
        if not target.is_file():
            if extension not in ("w3a", "w3t"):
                continue
            target.write_bytes(
                ITEM.OBJ.write_objects_bytes(
                    3,
                    [],
                    extension == "w3a",
                )
            )
            print(
                "created empty campaign object file:",
                target,
                flush=True,
            )
        for path in paths:
            WPN.merge_object(target, path, extension)


def chapter_script(path: Path) -> tuple[str, bytes]:
    archive = W.MPQArchive(str(path))
    try:
        for internal in (
            "war3map.j",
            r"scripts\war3map.j",
            r"Scripts\war3map.j",
        ):
            data = archive.read_file(internal) or b""
            if data:
                return internal, data
    finally:
        archive.close()
    raise SystemExit(str(path) + " has no JASS script")


def prepare_new_backpack_bundle(
    base: Path,
    work: Path,
    panels: tuple[str, ...],
    universal_talents: bool,
    agility_backpack_base_id: str | None = None,
) -> tuple[Path, Path, Path]:
    root = work / "new-backpack"
    root.mkdir(parents=True, exist_ok=True)
    item_path = root / "B30B.w3t"
    item_path.write_bytes(BACKPACK.backpack_entry(panels))
    module = BACKPACK.prepare_jass_module(
        root,
        universal_talents,
        agility_backpack_base_id,
    )
    campaign_source = base / "war3campaign.w3t"
    merged = BACKPACK.merge_item_data(
        campaign_source if campaign_source.is_file() else None,
        root / "campaign",
    )
    return item_path, module, merged


def prepare_chapter_info(
    chapter: Path,
    work: Path,
    enabled: bool,
) -> Path | None:
    if not enabled:
        return None
    archive = W.MPQArchive(str(chapter))
    try:
        original = archive.read_file("war3map.w3i")
    finally:
        archive.close()
    if not original:
        raise SystemExit(chapter.name + ": missing war3map.w3i")
    updated, status = MIGRATION.migrated_map_info(
        original,
        chapter.name,
    )
    print(
        "reforged map-info %s: %s" % (chapter.name, status),
        flush=True,
    )
    if updated == original:
        return None
    target = work / "new-backpack" / "w3i" / (
        chapter.stem + ".w3i"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(updated)
    return target


def _find_jass_call(
    line: bytes,
    function_name: bytes,
) -> tuple[list[bytes], bytes] | None:
    pattern = re.compile(
        rb"(?<![A-Za-z0-9_])" + re.escape(function_name) + rb"\s*\("
    )
    for match in pattern.finditer(line):
        prefix = line[: match.start()]
        quoted = False
        comment = False
        index = 0
        while index < len(prefix):
            char = prefix[index]
            if char == 0x22:
                quoted = not quoted
            elif (
                not quoted
                and char == 0x2F
                and index + 1 < len(prefix)
                and prefix[index + 1] == 0x2F
            ):
                comment = True
                break
            index += 1
        if quoted or comment:
            continue
        opening = line.find(b"(", match.start())
        depth = 1
        quoted = False
        escaped = False
        index = opening + 1
        while index < len(line):
            char = line[index]
            if quoted:
                if escaped:
                    escaped = False
                elif char == 0x5C:
                    escaped = True
                elif char == 0x22:
                    quoted = False
            elif char == 0x22:
                quoted = True
            elif char == 0x28:
                depth += 1
            elif char == 0x29:
                depth -= 1
                if depth == 0:
                    args = _split_jass_args(line[opening + 1:index])
                    return args, line[index + 1:]
            index += 1
        return None
    return None


def _split_jass_args(data: bytes) -> list[bytes]:
    args = []
    start = 0
    depth = 0
    quoted = False
    escaped = False
    for index, char in enumerate(data):
        if quoted:
            if escaped:
                escaped = False
            elif char == 0x5C:
                escaped = True
            elif char == 0x22:
                quoted = False
            continue
        if char == 0x22:
            quoted = True
        elif char == 0x28:
            depth += 1
        elif char == 0x29:
            depth -= 1
        elif char == 0x2C and depth == 0:
            args.append(data[start:index].strip())
            start = index + 1
    args.append(data[start:].strip())
    return args


def _with_calls_around(
    line: bytes,
    before_calls: tuple[bytes, ...],
    after_calls: tuple[bytes, ...],
) -> bytes:
    if line.endswith(b"\r\n"):
        body, ending = line[:-2], b"\r\n"
    elif line.endswith((b"\n", b"\r")):
        body, ending = line[:-1], line[-1:]
    else:
        body, ending = line, b"\r\n"
    indent = re.match(rb"[ \t]*", body).group(0)
    output = bytearray()
    for call in before_calls:
        output.extend(indent + call + ending)
    output.extend(body + ending)
    for call in after_calls:
        output.extend(indent + call + ending)
    return bytes(output)


def _append_talent_cache_call(line: bytes, call: bytes) -> bytes:
    return _with_calls_around(line, (), (call,))


def _replace_call_result(
    line: bytes,
    function_name: bytes,
    result_global: bytes,
) -> bytes:
    pattern = re.compile(
        rb"(?<![A-Za-z0-9_])call(\s+)"
        + re.escape(function_name)
        + rb"\s*\("
    )
    replacement = (
        b"set "
        + result_global
        + b" =\\1"
        + function_name
        + b"("
    )
    replaced, count = pattern.subn(replacement, line, count=1)
    if count != 1:
        raise ValueError(
            "cannot capture result of "
            + function_name.decode("ascii", "replace")
        )
    return replaced


def _is_call_suffix(suffix: bytes) -> bool:
    remainder = suffix.strip()
    return not remainder or remainder.startswith(b"//")


def patch_campaign_talent_cache(
    script: bytes,
) -> tuple[bytes, dict[str, int]]:
    """Normalize talent abilities before native campaign unit storage."""
    if NATIVE_CAMPAIGN_STATE_MARKER in script:
        return script, {
            "normalize": script.count(
                b"call TT_CampaignNormalizeUnitForStore("
            ),
            "snapshot_store": script.count(
                b"call TT_CampaignStoreTalentSnapshot("
            ),
            "snapshot_restore": script.count(
                b"call TT_CampaignRestoreTalentSnapshot("
            ),
            "audit_store": script.count(b"call TT_CampaignAuditStore("),
            "restore_probe": script.count(
                b"call TT_CampaignAuditRestoreProbe("
            ),
            "save": script.count(b"call TT_CampaignAuditSave("),
        }
    if (
        OLD_TALENT_CACHE_MARKER in script
        or CAMPAIGN_CACHE_AUDIT_MARKER in script
        or PREVIOUS_NATIVE_CAMPAIGN_STATE_MARKER in script
    ):
        raise ValueError(
            "campaign already uses an older campaign-state injection; "
            "rebuild from a clean source"
        )
    output = []
    counts = {
        "normalize": 0,
        "snapshot_store": 0,
        "snapshot_restore": 0,
        "audit_store": 0,
        "restore_probe": 0,
        "save": 0,
    }
    restore_names = (
        b"RestoreUnitLocFacingAngleBJ",
        b"RestoreUnitLocFacingPointBJ",
        b"RestoreUnitBJ",
    )
    for line in script.splitlines(keepends=True):
        output.append(line)
        store = _find_jass_call(line, b"StoreUnitBJ")
        if store is not None:
            args, suffix = store
            if args and len(args) >= 4 and _is_call_suffix(suffix):
                unit = args[0]
                key = args[1]
                mission = args[2]
                cache = args[3]
                result_line = _replace_call_result(
                    line,
                    b"StoreUnitBJ",
                    b"TT_CAMPAIGN_STORE_RESULT",
                )
                output[-1:] = [
                    _with_calls_around(
                        result_line,
                        (),
                        (
                            b"call TT_CampaignStoreTalentSnapshot("
                            + unit
                            + b", "
                            + cache
                            + b", "
                            + mission
                            + b", "
                            + key
                            + b") // "
                            + NATIVE_CAMPAIGN_STATE_MARKER,
                            b"call TT_CampaignAuditStore("
                            + unit
                            + b", "
                            + cache
                            + b", "
                            + key
                            + b", "
                            + mission
                            + b", TT_CAMPAIGN_STORE_RESULT) // "
                            + CAMPAIGN_CACHE_AUDIT_MARKER,
                        ),
                    )
                ]
                counts["snapshot_store"] += 1
                counts["audit_store"] += 1
                continue
        for name in restore_names:
            restore = _find_jass_call(line, name)
            if restore is None:
                continue
            args, suffix = restore
            if args and len(args) >= 3 and _is_call_suffix(suffix):
                key = args[0]
                mission = args[1]
                cache = args[2]
                output[-1:] = [
                    _with_calls_around(
                        line,
                        (
                            b"call TT_CampaignAuditRestoreProbe("
                            + cache
                            + b", "
                            + mission
                            + b", "
                            + key
                            + b") // "
                            + CAMPAIGN_CACHE_AUDIT_MARKER,
                        ),
                        (
                            b"call TT_CampaignRestoreTalentSnapshot("
                            b"GetLastRestoredUnitBJ(), "
                            + cache
                            + b", "
                            + mission
                            + b", "
                            + key
                            + b") // "
                            + NATIVE_CAMPAIGN_STATE_MARKER,
                        ),
                    )
                ]
                counts["restore_probe"] += 1
                counts["snapshot_restore"] += 1
            break
        save = _find_jass_call(line, b"SaveGameCacheBJ")
        if save is not None:
            args, suffix = save
            if args and len(args) == 1 and _is_call_suffix(suffix):
                cache = args[0]
                result_line = _replace_call_result(
                    line,
                    b"SaveGameCacheBJ",
                    b"TT_CAMPAIGN_SAVE_RESULT",
                )
                output[-1:] = [
                    _append_talent_cache_call(
                        result_line,
                        b"call TT_CampaignAuditSave("
                        + cache
                        + b", TT_CAMPAIGN_SAVE_RESULT) // "
                        + CAMPAIGN_CACHE_AUDIT_MARKER,
                    )
                ]
                counts["save"] += 1
    return b"".join(output), counts


def has_campaign_talent_cache(script_dir: Path) -> bool:
    for name in ("f.j", "g.j"):
        path = script_dir / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "function TT_CampaignNormalizeUnitForStore takes unit u" in text:
            return True
    return False


def patch_known_source_script(name: str, script: bytes) -> bytes:
    """Repair source-map bugs that are safe to identify by exact script text."""
    if name.lower() != "human02.w3m":
        return script
    if KNOWN_GARITHOS_SKIP_FIX in script:
        return script
    anchor = (
        b"    call ForGroupBJ( GetUnitsInRectAll(GetPlayableMapRect()), "
        b"function Trig_Dwarf_Sacrifice_Cinematic_Cancel_Func014002 )"
    )
    count = script.count(anchor)
    if count == 0 and not has_garithos_dwarf_skip_trigger(script):
        # Other campaigns can also name a chapter human02.w3m. Only the
        # Garithos dwarf-skip trigger carries this repair contract.
        return script
    if count != 1:
        raise SystemExit(
            "human02.w3m has %d Garithos dwarf-skip reset anchors"
            % count
        )
    replacement = (
        b"    // " + KNOWN_GARITHOS_SKIP_FIX + b": skipping this cinematic "
        b"must leave units vulnerable."
    )
    return script.replace(anchor, replacement, 1)


def has_garithos_dwarf_skip_trigger(script: bytes) -> bool:
    return any(
        marker in script
        for marker in (
            b"gg_trg_Dwarf_Sacrifice_Cinematic_Cancel",
            b"Trig_Dwarf_Sacrifice_Cinematic_Cancel_Func014002",
        )
    )


def campaign_profile_for_source(source: Path) -> str | None:
    title, _hm3w = NAMES.read_campaign_title(source)
    archive = W.MPQArchive(str(source))
    try:
        chapters = [
            name
            for name in archive.listfile
            if name.lower().endswith((".w3x", ".w3m"))
        ]
    finally:
        archive.close()
    plugin = CAMPAIGN_PLUGINS.for_identity(title or "", chapters)
    return plugin.name if plugin is not None else None


def patch_source_plugin(
    profile: str | None,
    script: bytes,
    chapter: str,
) -> tuple[bytes, dict[str, object]]:
    if profile is None:
        return script, {
            "campaign_patch": None,
            "campaign_patch_count": 0,
            "campaign_patch_records": [],
        }
    text = script.decode("utf-8", "surrogateescape")
    patched, stats = CAMPAIGN_PATCHES.apply(profile, text, chapter)
    problems = CAMPAIGN_PATCHES.verify(profile, patched, stats)
    if problems:
        raise SystemExit(
            "%s campaign plugin verification failed: %s"
            % (chapter, ", ".join(problems))
        )
    return patched.encode("utf-8", "surrogateescape"), stats


def validate_extra_script(path: Path, script_dir: Path | None) -> None:
    if script_dir is None or not has_campaign_talent_cache(script_dir):
        return
    _internal, script = chapter_script(path)
    if b"function TT_Init takes nothing returns nothing" not in script:
        raise SystemExit(
            "%s is missing the universal talent entry" % path.name
        )
    if b"function TT_SavedBackpackIndex takes unit u returns integer" not in script:
        raise SystemExit(
            "%s is missing campaign-safe talent registration" % path.name
        )


def validate_unit_info_script(path: Path) -> None:
    _internal, script = chapter_script(path)
    for token in (
        b"// ALAS_UNIT_INFO_V1",
        b"function ALUI_Init takes nothing returns nothing",
        b'call TriggerRegisterPlayerChatEvent(t, p, "movespeed", false)',
        b'call TriggerRegisterPlayerChatEvent(t, p, "attackrange", false)',
        b"call TimerStart(ALUI_Timer, 0.05, true, function ALUI_Tick)",
    ):
        if token not in script:
            raise SystemExit(
                "%s is missing unit-info runtime token %r"
                % (path.name, token.decode("ascii"))
            )


def merge_chapter_objects(
    chapter: Path,
    work: Path,
    sources: dict[str, Path],
    profile_name: str | None = None,
    base: Path | None = None,
) -> list[tuple[Path, str]]:
    output = []
    archive = W.MPQArchive(str(chapter))
    try:
        for extension in ("w3a", "w3t", "w3u", "w3h", "w3q"):
            internal = "war3map." + extension
            target = archive.read_file(internal)
            source = sources.get(extension)
            if not target and not source:
                continue
            directory = work / "_obj_final" / chapter.stem
            directory.mkdir(parents=True, exist_ok=True)
            local = directory / ("merged." + extension)
            if target and source:
                raw_target = directory / ("target." + extension)
                raw_target.write_bytes(target)
                M.merge_files(str(local), [str(raw_target), str(source)])
            elif target:
                local.write_bytes(target)
            else:
                local.write_bytes(source.read_bytes())
            if extension in ("w3a", "w3t"):
                ITEM_RULES.patch_file(local, extension)
            if (
                extension == "w3u"
                and profile_name is not None
                and base is not None
            ):
                data, records = CAMPAIGN_PATCHES.prepare_chapter_objects(
                    profile_name,
                    base,
                    chapter.name,
                    extension,
                    local.read_bytes(),
                )
                local.write_bytes(data)
                if records:
                    print(
                        "   campaign character overrides %s: %d"
                        % (chapter.name, len(records))
                    )
            output.append((local, internal))
    finally:
        archive.close()
    return output


def patch_model_only_chapter(
    chapter: Path,
    work: Path,
    profile_name: str | None,
    base: Path,
) -> None:
    """Write one model field into a skipped cinematic without injecting scripts."""
    if profile_name is None:
        return
    archive = W.MPQArchive(str(chapter))
    try:
        source = archive.read_file("war3map.w3u") or b""
    finally:
        archive.close()
    data, records = CAMPAIGN_PATCHES.prepare_chapter_objects(
        profile_name,
        base,
        chapter.name,
        "w3u",
        source,
    )
    local = work / "_obj_final" / chapter.stem / "model-only.w3u"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_bytes(data)
    run([
        PY,
        HERE / "inject_native.py",
        chapter,
        "--no-backup",
        "--file",
        "%s=war3map.w3u" % local,
    ])
    archive = W.MPQArchive(str(chapter))
    try:
        problems = CAMPAIGN_PATCHES.verify_chapter_objects(
            profile_name,
            archive,
            chapter.name,
        )
    finally:
        archive.close()
    if problems:
        raise SystemExit(
            "%s model-only object verification failed: %s"
            % (chapter.name, ", ".join(problems[:8]))
        )
    print(
        "campaign model-only chapter %s: %d"
        % (chapter.name, len(records)),
        flush=True,
    )


def required_item_ids(config) -> set[str]:
    weapon_ids = getattr(
        config, "WEAPONS", {"frostmourne": "I105", "warglaive": "I106"}
    )
    ids = set(weapon_ids.values())
    ids.add(config.HAND["item"])
    ids.update(wing["item"] for wing in config.WINGS)
    ids.update(("I1FA", "I10B", "I10D"))
    return ids


def required_ability_ids(config) -> set[str]:
    ids = {"A113", "A117", "A118", "A171"}
    ids.update(
        config.HAND[key]
        for key in ("finger", "aura", "speed", "bash")
        if config.HAND.get(key)
    )
    for wing in config.WINGS:
        for key in ("book", "book2", "model_abil", "active"):
            if wing.get(key):
                ids.add(wing[key])
        ids.update(wing.get("book_abils", ()))
        ids.update(wing.get("book2_abils", ()))
    return ids


def validate_chapter(
    path: Path,
    assets: list[tuple[Path, str]],
    config,
    ability_id_map: dict[str, str] | None = None,
    campaign_loot: bool = False,
    talent_cache_counts: dict[str, int] | None = None,
    campaign_profile: str | None = None,
) -> None:
    archive = W.MPQArchive(str(path))
    try:
        script = archive.read_file("war3map.j") or b""
        if campaign_profile is not None:
            campaign_object_problems = (
                CAMPAIGN_PATCHES.verify_chapter_objects(
                    campaign_profile,
                    archive,
                    path.name,
                )
            )
            if campaign_object_problems:
                raise SystemExit(
                    "%s campaign object verification failed: %s"
                    % (
                        path.name,
                        ", ".join(campaign_object_problems[:8]),
                    )
                )
        if (
            path.name.lower() == "human02.w3m"
            and KNOWN_GARITHOS_SKIP_FIX not in script
            and has_garithos_dwarf_skip_trigger(script)
        ):
            raise SystemExit(
                "%s is missing the Garithos cinematic-skip fix"
                % path.name
            )
        for marker in (
            b"function IB_Init takes",
            b"function WG_Init takes",
            b"function FR_Init takes",
            b"function WGL_Init takes",
            b"function EEB_RobotInit takes",
        ):
            if marker not in script:
                raise SystemExit(
                    "%s missing runtime marker %r" % (path.name, marker)
                )
        if (
            b"function ACS_Init takes" not in script
            and b"function SYN_Init takes" not in script
        ):
            raise SystemExit(
                "%s missing standalone workshop runtime" % path.name
            )
        if b"call TimerStart(t, duration, false, null)" in script:
            raise SystemExit(
                "%s still starts a timer with a null callback"
                % path.name
            )
        if b"exitwhen index >= bj_MAX_INVENTORY" in script:
            raise SystemExit(
                "%s still scans standard inventory past slot 6"
                % path.name
            )
        for function_chunk in script.split(b"function ")[1:]:
            if (
                b"UnitItemInSlot" in function_chunk
                and re.search(
                    rb"set\s+bj_forLoop[AB]IndexEnd\s*=\s*10",
                    function_chunk,
                )
            ):
                raise SystemExit(
                    "%s still uses a ten-slot UnitItemInSlot loop"
                    % path.name
                )
        if campaign_loot and b"function WED_Init takes" not in script:
            raise SystemExit(
                "%s missing campaign equipment drops" % path.name
            )
        if talent_cache_counts is not None:
            for marker in (
                b"function TT_CampaignCaptureTalentForStore takes unit u",
                b"function TT_CampaignNormalizeUnitForStore takes unit u",
                b"function TT_CampaignStoreTalentSnapshot takes unit u, gamecache cache,",
                b"function TT_CampaignRestoreTalentSnapshot takes unit u, gamecache cache,",
                b"function TT_CampaignAuditAbilities takes unit u, string phase",
                b"function TT_CampaignAuditStore takes unit u,",
                b"function TT_CampaignAuditRestoreProbe takes gamecache cache,",
                b"function TT_CampaignAuditSave takes gamecache cache,",
                b"function TT_BeginHeroReplacement takes unit u",
                b"function TT_EndHeroReplacement takes unit u",
                b"function TT_YDWEReplaceHeroBJNull takes unit u",
                b"function TT_FlushDeferredHeroReplacement takes nothing returns nothing",
                b"function TT_CaptureReplacementItems takes unit u",
                b"function TT_RestoreReplacementItems takes unit u",
                b"event=CAMPAIGN_NATIVE_NORMALIZE",
                b"event=CAMPAIGN_PRESTORE_TALENT_CAPTURED",
                b"event=CAMPAIGN_TALENT_SNAPSHOT_STORE",
                b"event=CAMPAIGN_TALENT_SNAPSHOT_RESTORE",
                b"event=CAMPAIGN_TALENT_SNAPSHOT_MISSING",
                b"event=CAMPAIGN_STORE_AUDIT",
                b"event=CAMPAIGN_STORE_ABILITY",
                b"event=CAMPAIGN_RESTORE_PROBE",
                b"event=CAMPAIGN_CACHE_SAVE",
                b"event=HERO_REPLACEMENT_BEGIN",
                b"event=HERO_REPLACEMENT_END",
                b"event=HERO_REPLACEMENT_DEFER_INIT",
                b"event=HERO_REPLACEMENT_EXT_CAPTURE",
                b"event=HERO_REPLACEMENT_EXT_RESTORE",
                b"event=HERO_REPLACEMENT_EXT_FAIL",
                b"event=HERO_REPLACEMENT_SKIP_SAME_TYPE",
            ):
                if marker not in script:
                    raise SystemExit(
                        "%s missing campaign talent state marker %r"
                        % (path.name, marker)
                    )
            for marker, expected in (
                (
                    b"call TT_CampaignNormalizeUnitForStore(",
                    talent_cache_counts["normalize"],
                ),
                (
                    b"call TT_CampaignStoreTalentSnapshot(",
                    talent_cache_counts["snapshot_store"],
                ),
                (
                    b"call TT_CampaignRestoreTalentSnapshot(",
                    talent_cache_counts["snapshot_restore"],
                ),
                (
                    b"call TT_CampaignAuditStore(",
                    talent_cache_counts["audit_store"],
                ),
                (
                    b"call TT_CampaignAuditRestoreProbe(",
                    talent_cache_counts["restore_probe"],
                ),
                (
                    b"call TT_CampaignAuditSave(",
                    talent_cache_counts["save"],
                ),
                (
                    b"call TT_BeginHeroReplacement(",
                    talent_cache_counts["hero_replacements_begin"],
                ),
                (
                    b"call TT_EndHeroReplacement(",
                    talent_cache_counts["hero_replacements_end"],
                ),
                (
                    b"call TT_YDWEReplaceHeroBJNull(",
                    talent_cache_counts["hero_replacements_ydwe"],
                ),
            ):
                actual = script.count(marker)
                if actual < expected:
                    raise SystemExit(
                        "%s has %d native campaign state calls; expected %d"
                        % (path.name, actual, expected)
                    )
            if b"call TT_CampaignStore(" in script:
                raise SystemExit(
                    "%s still calls the legacy TT_CampaignStore" % path.name
                )
            if b"call TT_CampaignRestore(" in script:
                raise SystemExit(
                    "%s still calls the legacy TT_CampaignRestore" % path.name
                )
        item_active = ITEM.selected_equipment_mode() == "item"
        for mode_name, mode_active in (
            (b"WG_ITEM_ACTIVE", item_active),
            (b"FR_ITEM_ACTIVE", item_active),
            (b"WGL_ITEM_ACTIVE", item_active),
        ):
            mode_value = b"true" if mode_active else b"false"
            expected = mode_name + b" = " + mode_value
            if script.count(expected) != 1:
                raise SystemExit(
                    "%s has the wrong %s ownership mode"
                    % (path.name, mode_name.decode("ascii"))
                )
        if item_active and b"BlzUnitItemInEquipmentSlot" not in script:
            raise SystemExit(
                "%s is missing loadout ownership checks" % path.name
            )
        ids = campaign_object_ids(path)
        missing_items = required_item_ids(config) - ids
        mapped_required_abilities = {
            (ability_id_map or {}).get(ident, ident)
            for ident in required_ability_ids(config)
        }
        missing_abilities = mapped_required_abilities - ids
        if missing_items or missing_abilities:
            raise SystemExit(
                "%s missing item IDs: %s; missing ability IDs: %s"
                % (
                    path.name,
                    ", ".join(sorted(missing_items)) or "-",
                    ", ".join(sorted(missing_abilities)) or "-",
                )
            )
        missing_assets = [
            internal for _source, internal in assets
            if not archive.read_file(internal)
        ]
        if missing_assets:
            raise SystemExit(
                "%s missing imported assets: %s"
                % (path.name, ", ".join(missing_assets[:8]))
            )
    finally:
        archive.close()


def prepare_title_patch(
    path: Path,
    output: Path | None = None,
) -> tuple[str, tuple[str, bytes]]:
    archive = W.MPQArchive(str(path))
    try:
        old_w3f = archive.read_file("war3campaign.w3f") or b""
    finally:
        archive.close()
    title = NAMES.desired_title(output or path)
    metadata = OFFICIAL.patch_w3f_bytes(
        NAMES.make_w3f(old_w3f, title)
    )
    return title, ("war3campaign.w3f", metadata)


def apply_title_header_and_verify(path: Path, title: str) -> None:
    NAMES.patch_hm3w(path, title)
    actual_w3f, actual_hm3w = NAMES.read_campaign_title(path)
    if actual_w3f != title or (
        actual_hm3w is not None and actual_hm3w != title
    ):
        raise SystemExit("campaign title verification failed")
    archive = W.MPQArchive(str(path))
    try:
        OFFICIAL.verify_w3f_bytes(
            archive.read_file("war3campaign.w3f") or b""
        )
    finally:
        archive.close()


def patch_title(path: Path, recover: Path) -> str:
    title, title_patch = prepare_title_patch(path)
    patch_campaign_root_files(path, [title_patch], recover)
    apply_title_header_and_verify(path, title)
    return title


def build(args: argparse.Namespace) -> int:
    source = args.campaign.resolve()
    preserve_source = (args.preserve_source or source).resolve()
    work = args.work.resolve()
    output = args.output.resolve()
    config = args.config
    config_module = importlib.import_module(config)
    weapon_ids = getattr(
        config_module,
        "WEAPONS",
        {"frostmourne": "I105", "warglaive": "I106"},
    )
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["WINGS_CONFIG"] = config
    backpack_panels = BACKPACK.parse_panels(
        args.new_backpack_panels
    )
    extra_objects: dict[str, list[Path]] = {}
    for spec in args.extra_object:
        extension, separator, source_text = spec.partition("=")
        if not separator or extension not in (
            "w3a", "w3t", "w3h", "w3u", "w3q"
        ):
            raise SystemExit(
                "--extra-object must be w3a=PATH, w3t=PATH, w3h=PATH, "
                "w3u=PATH, or w3q=PATH"
            )
        path = Path(source_text).resolve()
        if not path.is_file():
            raise SystemExit("extra object file missing: " + str(path))
        extra_objects.setdefault(extension, []).append(path)
    extra_scripts: dict[str, Path] = {}
    if args.extra_script_manifest:
        raw_manifest = json.loads(
            args.extra_script_manifest.resolve().read_text(
                encoding="utf-8"
            )
        )
        if not isinstance(raw_manifest, dict):
            raise SystemExit("extra JASS script manifest must be an object")
        for key, value in raw_manifest.items():
            script_dir = Path(str(value)).resolve()
            if not all(
                (script_dir / name).is_file()
                for name in ("g.j", "f.j", "m.j")
            ):
                raise SystemExit(
                    "extra JASS script directory is incomplete: "
                    + str(script_dir)
                )
            extra_scripts[CAMP.normalize_chapter_name(str(key))] = script_dir
    unit_info_script: Path | None = None
    if args.unit_info_script:
        unit_info_script = args.unit_info_script.resolve()
        if not all(
            (unit_info_script / name).is_file()
            for name in ("g.j", "f.j", "m.j")
        ):
            raise SystemExit(
                "unit-info JASS script directory is incomplete: "
                + str(unit_info_script)
            )

    if not source.is_file():
        raise SystemExit("campaign not found: " + str(source))
    if not preserve_source.is_file():
        raise SystemExit(
            "preserve source not found: " + str(preserve_source)
        )
    config_dir = Path(
        __import__("os").environ.get("ALAS_UNITIDS_DIR", str(HERE))
    )
    config_path = config_dir / (config + ".py")
    if not config_path.is_file():
        raise SystemExit("campaign wing config not found: " + str(config_path))
    if work.exists() and any(work.iterdir()):
        raise SystemExit("work directory must be empty: " + str(work))
    campaign_profile = campaign_profile_for_source(source)
    if campaign_profile:
        print("campaign plugin:", campaign_profile, flush=True)
    provided_id_map = (
        json.loads(args.id_map.read_text(encoding="utf-8"))
        if args.id_map is not None
        else {}
    )

    run([PY, HERE / "port_wings_campaign.py", "extract", source,
         "--work", work])
    if os.environ.get("ALAS_FT_DATA", "0").strip() == "1":
        run([
            PY, HERE / "apply_ft_data.py",
            "--input", work / "base",
        ])

    base = work / "base"
    run([PY, HERE / "build_wings.py"], env)
    for source_name, internal in WING_PORT.WING_MODELS:
        model_source = WING_PORT.model_src(source_name)
        if not os.path.isfile(model_source):
            print("  ! 缺少模型:", model_source, flush=True)
            continue
        target = base / internal.replace("\\", os.sep).replace("/", os.sep)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(Path(model_source).read_bytes())

    trail_sources = [source]
    campaign_units = base / "war3campaign.w3u"
    if campaign_units.is_file():
        trail_sources.append(campaign_units)
    trail_sources.extend(sorted(base.glob("*.w3x")))
    trail_sources.extend(sorted(base.glob("*.w3m")))
    trail_sources.extend(extra_objects.get("w3u", []))
    weapon_sources = WPN.build_sources(
        work,
        args.object_source,
        weapon_ids,
        config_module.BUFFS["warglaive_charge"],
        trail_sources=trail_sources,
    )
    backpack_item: Path | None = None
    backpack_module: Path | None = None
    campaign_backpack_object: Path | None = None
    if args.new_backpack:
        (
            backpack_item,
            backpack_module,
            campaign_backpack_object,
        ) = prepare_new_backpack_bundle(
            base,
            work,
            backpack_panels,
            args.universal_talents,
            args.agility_backpack_base,
        )
        extra_objects.setdefault("w3t", []).append(backpack_item)

    chapters, skipped_cinematics = CAMP.select_campaign_chapters(
        base,
        preserve_source,
        include_cinematic=args.include_cinematic_chapters,
    )
    chapter_keys = {
        CAMP.chapter_key(base, chapter): chapter
        for chapter in chapters
    }
    if not chapters:
        raise SystemExit(
            "no ALAS target chapters remain after cinematic filtering"
        )
    if skipped_cinematics:
        print("skipped cinematic chapters:", flush=True)
        for key, reason in skipped_cinematics.items():
            print("  %s (%s)" % (key, reason), flush=True)
    model_only_names = CAMPAIGN_PATCHES.model_only_chapters(
        campaign_profile,
        skipped_cinematics,
    )
    if model_only_names:
        print(
            "model-only cinematic chapters: "
            + ", ".join(model_only_names),
            flush=True,
        )
    if extra_scripts:
        missing_scripts = (
            set(chapter_keys)
            - set(extra_scripts)
        )
        if "*" in extra_scripts:
            missing_scripts = set()
        if missing_scripts:
            raise SystemExit(
                "extra JASS script manifest is missing chapters: "
                + ", ".join(sorted(missing_scripts))
            )
    campaign_talent_cache = any(
        has_campaign_talent_cache(script_dir)
        for script_dir in extra_scripts.values()
    )
    extended_cache_module = None
    if EXTENDED_CACHE.enabled_for(
        campaign_profile,
        args.new_backpack,
    ):
        extended_cache_module = EXTENDED_CACHE.prepare_module(
            work,
            campaign_talent_cache,
        )
    campaign_loot = None
    loot_assets: list[tuple[Path, str]] = []
    if args.campaign_loot_manifest:
        campaign_loot = WILD_DROPS.load_campaign_manifest(
            args.campaign_loot_manifest.resolve()
        )
        missing_profiles = (
            set(chapter_keys)
            - {
                CAMP.normalize_chapter_name(profile.chapter)
                for profile in campaign_loot.profiles
            }
        )
        if missing_profiles:
            raise SystemExit(
                "campaign loot profiles missing chapters: "
                + ", ".join(sorted(missing_profiles))
            )
        loot_assets = list(campaign_loot.assets)

    generated_sources = collect_campaign_generated_sources(
        weapon_sources,
        extra_objects,
        campaign_loot,
    )
    id_map = prepare_campaign_generated_id_map(
        base,
        work,
        generated_sources.get("w3a", []),
        provided_id_map,
    )
    root_sources = campaign_root_object_sources(weapon_sources)
    merge_campaign_generated_root(
        base,
        work,
        root_sources,
        id_map,
    )
    ITEM_RULES.patch_object_tree(base)
    if (
        backpack_item is not None
        and campaign_backpack_object is not None
    ):
        campaign_backpack_object = BACKPACK.merge_item_data(
            base / "war3campaign.w3t",
            work / "new-backpack" / "campaign",
        )
    mapped_extra_objects = remap_generated_object_sources(
        work,
        "browser-extra",
        extra_objects,
        id_map,
    )

    ib_command = [
        PY,
        HERE / "port_wings_campaign.py",
        "ib",
        "--work",
        work,
        "--config",
        config,
        "--mounts",
        "none",
    ]
    for extension in ("w3a", "w3t"):
        for path in mapped_extra_objects.get(extension, []):
            ib_command.extend([
                "--browser-object",
                extension + "=" + str(path),
            ])
    run(ib_command, env)
    warglaive_dir = WPN.build_warglaive_module(
        work,
        weapon_ids["warglaive"],
        debug_logging=os.environ.get("ALAS_RUNTIME_DEBUG_LOGS") == "1",
    )
    frostmourne_dir = WPN.build_frostmourne_module(
        work, weapon_ids["frostmourne"]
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
            WING_DIR,
            frostmourne_dir,
            warglaive_dir,
        )
    )
    startup_dir = ITEM.prepare_alas_startup(work)
    tech_compat_dir = TECH_COMPAT.prepare_bundle(work)
    if TECH_COMPAT.needs_robs_compat(source):
        print("legacy Robs dependency detected", flush=True)
    else:
        print("legacy Robs compatibility grant enabled", flush=True)
    browser = work / "item-browser" / "f.j"
    WPN.patch_browser(
        browser,
        config_module.HAND["item"],
        weapon_ids["frostmourne"],
        weapon_ids["warglaive"],
    )

    equipment_assets = ITEM.make_assets(work)
    for local, internal in equipment_assets:
        if internal.lower() not in {
            "stormfallred.mdx",
            "war3campimported\\demonboltimpactsilent.mdx",
        }:
            continue
        target = base / internal.replace("\\", os.sep).replace("/", os.sep)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(local.read_bytes())
    script_dirs = [
        work / "item-browser",
        equipment_wings,
        equipment_frostmourne,
        equipment_warglaive,
        startup_dir,
        tech_compat_dir,
    ]
    campaign_shared_assets = merge_shared_assets(
        equipment_assets,
        loot_assets,
    )
    chapter_assets: list[tuple[Path, str]] = []
    if campaign_shared_assets:
        print(
            "campaign shared assets: %d files (one campaign-root copy)"
            % len(campaign_shared_assets),
            flush=True,
        )
    combined_dir = work / "_combined_objects"
    combined_dir.mkdir(parents=True, exist_ok=True)
    combined_sources = {}
    mapped_generated_sources = remap_generated_object_sources(
        work,
        "combined",
        generated_sources,
        id_map,
    )
    for extension, inputs in mapped_generated_sources.items():
        combined = combined_dir / ("combined." + extension)
        M.merge_files(
            str(combined), [str(path) for path in inputs]
        )
        combined_sources[extension] = combined
    loading_art_records: list[dict[str, object]] = []
    for index, chapter in enumerate(chapters, 1):
        chapter_key = CAMP.chapter_key(base, chapter)
        print("\n[%d/%d] one-pass ALAS injection: %s"
              % (index, len(chapters), chapter_key), flush=True)
        object_payloads = merge_chapter_objects(
            chapter,
            work,
            combined_sources,
            campaign_profile,
            base,
        )
        slk_patch = None
        if args.new_backpack:
            slk_patch = ABILITY_SLK.prepare_archive_patch(
                chapter,
                work / "_abilitydata_slk",
            )
            if slk_patch is not None:
                object_payloads.append((
                    slk_patch.local_path,
                    slk_patch.internal_name,
                ))
                stats = slk_patch.stats
                print(
                    "   abilitydata.slk: %d -> %d 列，"
                    "%d -> %d 行（基础补全 %d，保留自定义 %d）"
                    % (
                        stats["columns_before"],
                        stats["columns_after"],
                        stats["rows_before"],
                        stats["rows_after"],
                        stats["base_rows_added"],
                        stats["map_only_rows"],
                    ),
                    flush=True,
                )
        loading_patches: list[tuple[Path, str]] = []
        chapter_loading_record = None
        if not args.skip_loading_art:
            raw_loading_patches, chapter_loading_record = (
                LOADING_ART.chapter_loading_patches(chapter)
            )
            loading_dir = work / "_loading_art" / chapter.stem
            for patch_index, (internal, data) in enumerate(
                raw_loading_patches
            ):
                loading_dir.mkdir(parents=True, exist_ok=True)
                suffix = Path(internal.replace("\\", "/")).suffix or ".bin"
                local = loading_dir / (
                    "%02d%s" % (patch_index, suffix)
                )
                local.write_bytes(data)
                loading_patches.append((local, internal))
            if chapter_loading_record is not None:
                loading_art_records.append({
                    "chapter": chapter.name,
                    **chapter_loading_record,
                })
        ITEM.configure_equipment_ownership(
            work / "_obj_final" / chapter.stem,
            item_active,
            hand_ids=config_module.HAND,
            ability_id_map=id_map,
        )
        archive = W.MPQArchive(str(chapter))
        try:
            local_shared_assets = [
                internal
                for _local, internal in campaign_shared_assets
                if archive.read_file(internal) is not None
            ]
            if local_shared_assets:
                raise SystemExit(
                    "%s already stores campaign-shared assets: %s"
                    % (
                        chapter.name,
                        ", ".join(local_shared_assets[:8]),
                    )
                )
            present = {}
            for _path, internal in chapter_assets:
                data = archive.read_file(internal)
                if data:
                    present[internal.casefold()] = data
        finally:
            archive.close()

        chapter_loot = (
            campaign_loot.profile_for(chapter_key)
            if campaign_loot is not None
            else None
        )
        inject = [PY, HERE / "inject_native.py", chapter, "--no-backup"]
        if id_map:
            inject += [
                "--id-map",
                str(work / "generated-id-map.json"),
            ]
        chapter_scripts = list(script_dirs)
        if backpack_module is not None:
            chapter_scripts.append(backpack_module)
        if chapter_loot is not None:
            chapter_scripts.append(chapter_loot.script_dir)
        extra_script = extra_scripts.get(
            chapter_key,
            extra_scripts.get("*"),
        )
        chapter_info = prepare_chapter_info(
            chapter,
            work,
            bool(args.reforged_data or args.new_backpack),
        )
        if extra_script is not None:
            chapter_scripts.append(extra_script)
        if unit_info_script is not None:
            chapter_scripts.append(unit_info_script)
        if extended_cache_module is not None:
            chapter_scripts.append(extended_cache_module)
        for script_dir in chapter_scripts:
            inject += ["--script", script_dir]
        script_internal, source_script = chapter_script(chapter)
        base_script = patch_known_source_script(
            chapter.name, source_script
        )
        base_script, campaign_patch_stats = patch_source_plugin(
            campaign_profile,
            base_script,
            chapter.name,
        )
        if campaign_patch_stats.get("campaign_patch_count"):
            print(
                "campaign plugin %s: %d rule(s)"
                % (
                    chapter.name,
                    int(campaign_patch_stats["campaign_patch_count"]),
                ),
                flush=True,
            )
        base_script, ydwe_pickup_fixes = ITEM.patch_ydwe_formula_full_pickup(
            base_script
        )
        if ydwe_pickup_fixes:
            print(
                "YDWE full-inventory pickup fixes %s: %d"
                % (chapter.name, ydwe_pickup_fixes),
                flush=True,
            )
        base_script, quest_icon_fixes = ITEM.patch_legacy_quest_icons(
            base_script
        )
        if quest_icon_fixes:
            print(
                "legacy quest icon fixes %s: %d"
                % (
                    chapter.name,
                    sum(quest_icon_fixes.values()),
                ),
                flush=True,
            )
        if extended_cache_module is not None:
            base_script, extended_cache_records = (
                EXTENDED_CACHE.patch_script(base_script)
            )
            if (
                extended_cache_records["captures"]
                or extended_cache_records["restores"]
            ):
                print(
                    "campaign extended cache %s: captures=%d restores=%d"
                    % (
                        chapter.name,
                        extended_cache_records["captures"],
                        extended_cache_records["restores"],
                    ),
                    flush=True,
                )
        talent_cache_counts = None
        if campaign_talent_cache:
            base_script, talent_cache_counts = (
                patch_campaign_talent_cache(base_script)
            )
            base_script, replacement_counts = (
                TALENT_BUNDLE.patch_hero_replacements(base_script)
            )
            talent_cache_counts["hero_replacements_begin"] = (
                replacement_counts["begin"]
            )
            talent_cache_counts["hero_replacements_end"] = (
                replacement_counts["end"]
            )
            talent_cache_counts["hero_replacements_ydwe"] = (
                replacement_counts["ydwe"]
            )
            expected_store = source_script.count(b"StoreUnitBJ")
            expected_restore = sum(
                source_script.count(name)
                for name in (
                    b"RestoreUnitLocFacingAngleBJ",
                    b"RestoreUnitLocFacingPointBJ",
                    b"RestoreUnitBJ",
                )
            )
            expected_save = source_script.count(b"SaveGameCacheBJ")
            if (
                expected_store != talent_cache_counts["snapshot_store"]
                or expected_store != talent_cache_counts["audit_store"]
                or expected_restore
                != talent_cache_counts["restore_probe"]
                or expected_save != talent_cache_counts["save"]
            ):
                raise SystemExit(
                    "%s campaign talent cache calls were not patched "
                    "exactly: expected snapshot/store-probe/save %d/%d/%d, "
                    "got %d/%d/%d; audit store/probe %d/%d"
                    % (
                        chapter.name,
                        expected_store,
                        expected_restore,
                        expected_save,
                        talent_cache_counts["snapshot_store"],
                        talent_cache_counts["restore_probe"],
                        talent_cache_counts["save"],
                        talent_cache_counts["audit_store"],
                        talent_cache_counts["restore_probe"],
                    )
                )
            if expected_store or expected_restore:
                print(
                    "native campaign state %s: snapshot-store=%d restore-probe=%d"
                    % (
                        chapter.name,
                        talent_cache_counts["snapshot_store"],
                        talent_cache_counts["restore_probe"],
                    ),
                    flush=True,
                )
            if replacement_counts["begin"] or replacement_counts["ydwe"]:
                print(
                    "talent hero replacements %s: begin=%d end=%d ydwe=%d"
                    % (
                        chapter.name,
                        replacement_counts["begin"],
                        replacement_counts["end"],
                        replacement_counts["ydwe"],
                    ),
                    flush=True,
                )
        if args.suppress_source_backpack_auto:
            source_call = (
                b"call UnitAddItemByIdSwapped('B30B', u)"
            )
            call_count = base_script.count(source_call)
            if call_count > 1:
                raise SystemExit(
                    "%s has %d source B30B autogrant calls"
                    % (chapter.name, call_count)
                )
            if call_count == 1:
                base_script = base_script.replace(source_call, b"", 1)
        if base_script != source_script:
            base_script_path = (
                work / "_base_patched" / (chapter.stem + ".j")
            )
            base_script_path.parent.mkdir(parents=True, exist_ok=True)
            base_script_path.write_bytes(base_script)
            inject += [
                "--base-script",
                str(base_script_path),
                "--script-internal",
                script_internal,
            ]
        for local, internal in object_payloads:
            inject += ["--file", "%s=%s" % (local, internal)]
        if chapter_info is not None:
            inject += [
                "--file",
                "%s=war3map.w3i" % chapter_info,
            ]
        for local, internal in loading_patches:
            inject += [
                "--file", "%s=%s" % (local, internal),
                "--store", internal,
            ]
        for local, internal in chapter_assets:
            if internal.lower() in present:
                continue
            inject += [
                "--file", "%s=%s" % (local, internal),
                "--store", internal,
            ]
        run(inject)
        validate_chapter(
            chapter,
            chapter_assets,
            config_module,
            ability_id_map=id_map,
            campaign_loot=chapter_loot is not None,
            talent_cache_counts=talent_cache_counts,
            campaign_profile=campaign_profile,
        )
        if slk_patch is not None:
            ABILITY_SLK.verify_archive(chapter)
        validate_extra_script(chapter, extra_script)
        if unit_info_script is not None:
            validate_unit_info_script(chapter)
        if extended_cache_module is not None:
            _internal, cached_script = chapter_script(chapter)
            cache_problems = EXTENDED_CACHE.verify_script(cached_script)
            if cache_problems:
                raise SystemExit(
                    "%s extended cache verification failed: %s"
                    % (chapter.name, ", ".join(cache_problems))
                )
        if args.new_backpack:
            BACKPACK.verify_map(
                chapter,
                backpack_panels,
                args.universal_talents,
                args.agility_backpack_base,
            )
        if args.deep_compact:
            compacted = work / "release-compaction" / (
                chapter.stem + chapter.suffix
            )
            compacted.parent.mkdir(parents=True, exist_ok=True)
            report = COMPACT.compact_chapter(chapter, compacted)
            if report["state"] == "failed":
                raise SystemExit(
                    "%s: pre-pack compaction failed: %s"
                    % (chapter.name, report.get("error", "unknown"))
                )
            os.replace(compacted, chapter)

    CAMP.restore_campaign_chapters(
        preserve_source,
        base,
        set(skipped_cinematics),
    )
    for name in model_only_names:
        chapter = base / name
        if not chapter.is_file():
            raise SystemExit(
                "model-only chapter is missing: " + str(chapter)
            )
        patch_model_only_chapter(
            chapter,
            work,
            campaign_profile,
            base,
        )
    background_record = None
    root_patches = prepare_campaign_shared_assets(
        source,
        work,
        campaign_shared_assets,
    )
    if not args.skip_loading_art:
        background_patches, background_record = (
            LOADING_ART.campaign_background_patches(source)
        )
        for internal, data in background_patches:
            local = work / "campaign-root" / (
                hashlib.sha1(internal.encode("utf-8")).hexdigest()
                + (Path(internal).suffix or ".bin")
            )
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(data)
            root_patches.append((local, internal))
        if background_record is not None:
            loading_art_records.append({
                "chapter": "campaign-background",
                **background_record,
            })
    if campaign_backpack_object is not None:
        root_patches.append(
            (campaign_backpack_object, "war3campaign.w3t")
        )
    title, title_patch = prepare_title_patch(source, output)
    title_path = work / "campaign-root" / "war3campaign.w3f"
    title_path.parent.mkdir(parents=True, exist_ok=True)
    title_path.write_bytes(title_patch[1])
    root_patches.append((title_path, title_patch[0]))
    pack_manifest = write_final_pack_manifest(
        work / "final-pack-manifest.json",
        root_patches,
        [chapter.name for chapter in chapters] + list(model_only_names),
    )
    run(final_pack_args(
        source,
        work,
        output,
        manifest=pack_manifest,
    ))
    apply_title_header_and_verify(output, title)
    validate_campaign_shared_assets(output, campaign_shared_assets)
    CAMP.verify_campaign_chapters(
        preserve_source,
        output,
        set(skipped_cinematics),
        set(model_only_names),
    )
    digest = hashlib.sha256(output.read_bytes()).hexdigest().upper()
    print("injected chapters:", len(chapters))
    print("skipped cinematic chapters:", len(skipped_cinematics))
    print("display title:", title)
    print("output:", output)
    print("bytes:", output.stat().st_size)
    print("sha256:", digest)
    if not args.skip_loading_art:
        preserved = sum(
            1 for record in loading_art_records
            if record.get("skipped")
        )
        print(
            "loading/score backgrounds:",
            "widescreen-ready (%d), source artwork preserved (%d)"
            % (len(loading_art_records) - preserved, preserved),
        )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--object-source", type=Path, default=WPN.DEFAULT_OBJECT_SOURCE
    )
    parser.add_argument(
        "--campaign-loot-manifest",
        type=Path,
    )
    parser.add_argument("--id-map", type=Path)
    parser.add_argument("--extra-object", action="append", default=[])
    parser.add_argument("--extra-script-manifest", type=Path)
    parser.add_argument("--unit-info-script", type=Path)
    parser.add_argument("--preserve-source", type=Path)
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
    parser.add_argument("--deep-compact", action="store_true")
    parser.add_argument(
        "--include-cinematic-chapters",
        action="store_true",
    )
    parser.add_argument(
        "--suppress-source-backpack-auto",
        action="store_true",
    )
    parser.add_argument(
        "--skip-loading-art",
        action="store_true",
        help="keep source loading-screen and score-screen artwork",
    )
    return build(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
