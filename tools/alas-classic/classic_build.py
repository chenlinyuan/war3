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
    FROST_ITEM,
    HAND_ITEM,
    OVERLOAD_ITEM,
    RUNTIME_MARKER,
    TERMINAL_ITEM,
    WING_ITEMS,
    ClassicBundle,
    build_bundle,
    validate_generated_bundle,
)
from paths import DOCTOR, INJECTOR, ROOT, SCRIPTS
from classic_version import APP_VERSION, BUILD_DATE

if str(INJECTOR) not in sys.path:
    sys.path.insert(0, str(INJECTOR))

import merge_w3obj  # noqa: E402
import port_classic_item_browser_map as CLASSIC  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import port_wings as WINGS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as OBJECTS  # noqa: E402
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
        TERMINAL_ITEM,
        OVERLOAD_ITEM,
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
            "A105", "A106", "A108", "A109", "A170",
            "A1B0", "A1B3", "A1B9", "A1BA",
        }
    ]
    (work / "_skillids_extra.txt").write_text(
        "\n".join(skill_rows) + ("\n" if skill_rows else ""),
        encoding="utf-8",
    )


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
    for token in (
        "function IB_Init takes",
        "function IB_RegisterItemChat takes",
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


def _validate_script(output: Path, work: Path) -> int:
    _name, script = _script_bytes(output)
    if RUNTIME_MARKER not in script:
        raise RuntimeError("classic artifact runtime marker missing")
    if b"function AC_Init takes nothing returns nothing" not in script:
        raise RuntimeError("classic artifact initializer missing")
    if b"AC_Init" not in script:
        raise RuntimeError("classic artifact initializer is not called")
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


def _validate_objects(output: Path) -> None:
    for ident in (*WING_ITEMS, HAND_ITEM, FROST_ITEM, TERMINAL_ITEM, OVERLOAD_ITEM):
        _entry(output, "w3t", ident)
    hand = _entry(output, "w3t", HAND_ITEM)
    hand_fields = _field_map(hand[3])
    if hand_fields.get("iabi") != b"A100,A101,A102,W091":
        raise RuntimeError("I103.iabi is not the classic item-owned chain")
    if hand_fields.get("icid") != b"A100":
        raise RuntimeError("I103.icid is not A100")
    if hand_fields.get("iusa") != 1:
        raise RuntimeError("I103 is not usable from the item panel")
    finger = _entry(output, "w3a", "A100")
    if _field_map(finger[3]).get("aite") != 1:
        raise RuntimeError("A100 is not marked as an item ability")

    frost = _entry(output, "w3t", FROST_ITEM)
    frost_fields = _field_map(frost[3])
    if frost_fields.get("iabi") != b"A105,A106,A108,A109":
        raise RuntimeError("I105.iabi is not the classic item-owned chain")
    if frost_fields.get("icid") != b"A105":
        raise RuntimeError("I105.icid is not A105")
    frost_spell = _entry(output, "w3a", "A105")
    if frost_spell[1] != "AOws":
        raise RuntimeError("A105 must use the classic AOws shell")
    if _field_map(frost_spell[3]).get("aite") != 1:
        raise RuntimeError("A105 is not marked as an item ability")

    for ident in (TERMINAL_ITEM, OVERLOAD_ITEM):
        terminal = _entry(output, "w3t", ident)
        if terminal[1] != "gcel":
            raise RuntimeError(ident + " must use the classic gcel base")
        fields = _field_map(terminal[3])
        if fields.get("iusa") != 1:
            raise RuntimeError(ident + " is not usable")
    for ident in ("A1B0", "A1B3", "A1B9", "A1BA"):
        _entry(output, "w3a", ident)
    frenzy = _entry(output, "w3a", "A1B4")
    if frenzy[1].strip("\0") != "Ablo":
        raise RuntimeError("A1B4 must use the classic Bloodlust base")
    for ident in ("B64E", "B650"):
        _entry(output, "w3h", ident)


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
    include_terminals: bool = True,
    run_doctor: bool = True,
) -> BuildReport:
    source = source.resolve()
    output = output.resolve()
    work = work.resolve()
    if source == output:
        raise RuntimeError("output must not overwrite the clean source")
    if output.suffix.lower() != source.suffix.lower():
        raise RuntimeError("output extension must match the source map")
    if output.exists():
        raise RuntimeError("output already exists: " + str(output))
    if work.exists() and any(work.iterdir()):
        raise RuntimeError("work directory must be empty: " + str(work))
    work.mkdir(parents=True, exist_ok=True)
    inspect_source(source)
    bundle = build_bundle(
        source,
        work / "artifacts",
        include_wings=include_wings,
        include_hand=include_hand,
        include_frostmourne=include_frostmourne,
        include_terminals=include_terminals,
    )
    validate_generated_bundle(bundle)
    _validate_classic_heritage(bundle)
    objects = merge_object_data(source, work, bundle)
    browser = prepare_browser(source, work, bundle)
    _validate_assets(bundle)
    _inject(source, output, work, browser, bundle, objects)
    script_bytes = _validate_script(output, work)
    _validate_objects(output)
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
