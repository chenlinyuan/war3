from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path


APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import mpq_patch as MPQ  # noqa: E402
import war3mpq as W  # noqa: E402
import campaign_paths as CAMP  # noqa: E402
import chapter_file_recovery as CHAPTER_FILES  # noqa: E402
from doctor.data import slk_patch as SLK_PATCH  # noqa: E402
from doctor.data import objects as OBJECTS  # noqa: E402


LEGACY_DECLARATIONS = (
    b"GetHandleId",
    b"GetSpellTargetX",
    b"GetSpellTargetY",
)


def remove_unused_legacy_functions(script: bytes) -> tuple[bytes, list[str], list[str]]:
    removed: list[str] = []
    skipped: list[str] = []
    for name in LEGACY_DECLARATIONS:
        count = len(re.findall(rb"\b" + re.escape(name) + rb"\b", script))
        if count == 0:
            continue
        if count != 1:
            skipped.append(name.decode("ascii") + " (referenced)")
            continue
        pattern = re.compile(
            rb"(?ims)^function\s+" + re.escape(name)
            + rb"\s+takes.*?^endfunction[ \t]*(?=\r?\n|\Z)"
        )
        script, replacements = pattern.subn(b"", script)
        if replacements == 1:
            removed.append(name.decode("ascii"))
        else:
            skipped.append(name.decode("ascii") + " (declaration not matched)")
    return script, removed, skipped


def prepare_slk_file_column_patch(
    archive: W.MPQArchive,
    recovered: dict[str, bytes],
) -> tuple[dict[str, bytes], dict[str, int]]:
    names = list(archive.files()) + list(recovered)
    if not SLK_PATCH.is_slk_map(names):
        return {}, {}

    def read(name: str) -> bytes:
        if name in recovered:
            return recovered[name]
        return archive.read_file(name) or b""

    files = SLK_PATCH.table_files(names, read)
    changed, report = SLK_PATCH.patch(
        files,
        only=("file_column",),
    )
    return changed, dict(report.get("file_column") or {})


def repair_w3a_object_count(
    data: bytes,
) -> tuple[bytes, tuple[int, int] | None]:
    try:
        OBJECTS.read_objects_bytes(
            data,
            True,
            fname="war3map.w3a",
            with_end=False,
        )
        return data, None
    except OBJECTS.ObjectError:
        pass
    if len(data) < 8:
        return data, None
    declared = struct.unpack_from("<I", data, 4)[0]
    minimum = max(0, declared - 64)
    for actual in range(declared - 1, minimum - 1, -1):
        candidate = bytearray(data)
        struct.pack_into("<I", candidate, 4, actual)
        candidate_bytes = bytes(candidate)
        try:
            _version, _objects, consumed = OBJECTS.read_objects_bytes(
                candidate_bytes,
                True,
                fname="war3map.w3a",
                with_end=False,
            )
        except OBJECTS.ObjectError:
            continue
        if consumed == len(candidate_bytes):
            return candidate_bytes, (declared, actual)
    return data, None


def prepare_object_count_patch(
    archive: W.MPQArchive,
    recovered: dict[str, bytes],
) -> tuple[dict[str, bytes], tuple[int, int] | None]:
    name = next(
        (
            item
            for item in list(archive.files()) + list(recovered)
            if item.casefold() == "war3map.w3a"
        ),
        None,
    )
    if name is None:
        return {}, None
    data = recovered.get(name)
    if data is None:
        data = archive.read_file(name) or b""
    repaired, counts = repair_w3a_object_count(data)
    if counts is None:
        return {}, None
    return {name: repaired}, counts


def prepare(source: Path, work: Path, output: Path, report_path: Path) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    source_kind = (
        "campaign" if source.suffix.lower() == ".w3n" else "map"
    )
    if source_kind == "map":
        archive = W.MPQArchive(str(source))
        try:
            recovered = CHAPTER_FILES.recover_standard_files(archive)
            slk_changes, slk_report = prepare_slk_file_column_patch(
                archive,
                recovered,
            )
            object_changes, object_count = prepare_object_count_patch(
                archive,
                recovered,
            )
            script_internal, script, script_type = (
                CHAPTER_FILES.read_script(archive, recovered)
            )
        finally:
            archive.close()
        if script_type == "lua":
            updated, removed, skipped = script, [], []
        else:
            updated, removed, skipped = remove_unused_legacy_functions(
                script
            )
        chosen = source
        patches = dict(recovered)
        patches.update(slk_changes)
        patches.update(object_changes)
        if removed:
            patches[script_internal] = updated
        if patches:
            MPQ.patch(
                str(source),
                list(patches.items()),
                out_path=str(output),
                backup=False,
            )
            verify = W.MPQArchive(str(output))
            try:
                for name, payload in patches.items():
                    if verify.read_file(name) != payload:
                        raise RuntimeError(
                            "compat map read-back mismatch: " + name
                        )
            finally:
                verify.close()
            chosen = output
        report = {
            "source": str(source),
            "source_kind": source_kind,
            "output": str(chosen),
            "changed": bool(patches),
            "details": [{
                "map": source.name,
                "script_internal": script_internal,
                "recovered": sorted(recovered),
                "slk_file_column": slk_report,
                "w3a_object_count": object_count,
                "removed": removed,
                "skipped": skipped,
            }],
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return chosen

    outer = W.MPQArchive(str(source))
    chapters = sorted(
        name for name in outer.listfile
        if name.lower().endswith((".w3x", ".w3m"))
    )
    chapter_data = {name: outer.read_file(name) for name in chapters}
    outer.close()

    chapter_patches: list[tuple[str, bytes]] = []
    details: list[dict[str, object]] = []
    for name, data in chapter_data.items():
        if not data:
            continue
        safe_name = CAMP.normalize_chapter_name(name).replace("/", "__")
        chapter_source = work / "chapters" / safe_name
        chapter_source.parent.mkdir(parents=True, exist_ok=True)
        chapter_source.write_bytes(data)
        chapter = W.MPQArchive(str(chapter_source))
        try:
            recovered = CHAPTER_FILES.recover_standard_files(chapter)
            slk_changes, slk_report = prepare_slk_file_column_patch(
                chapter,
                recovered,
            )
            object_changes, object_count = prepare_object_count_patch(
                chapter,
                recovered,
            )
            script_internal, script, script_type = (
                CHAPTER_FILES.read_script(chapter, recovered)
            )
        finally:
            chapter.close()
        if script_type == "lua":
            updated, removed, skipped = script, [], []
        else:
            updated, removed, skipped = remove_unused_legacy_functions(
                script
            )
        patches = dict(recovered)
        patches.update(slk_changes)
        patches.update(object_changes)
        if removed:
            patches[script_internal] = updated
        if not patches:
            continue
        chapter_output = work / "chapters" / (
            "compat-" + safe_name
        )
        MPQ.patch(
            str(chapter_source),
            list(patches.items()),
            out_path=str(chapter_output),
            backup=False,
        )
        verify = W.MPQArchive(str(chapter_output))
        try:
            for patched_name, payload in patches.items():
                if verify.read_file(patched_name) != payload:
                    raise RuntimeError(
                        "compat chapter read-back mismatch: "
                        + name + ":" + patched_name
                    )
            chapter_patches.append(
                (name, chapter_output.read_bytes())
            )
        finally:
            verify.close()
        details.append({
            "chapter": name,
            "script_internal": script_internal,
            "recovered": sorted(recovered),
            "slk_file_column": slk_report,
            "w3a_object_count": object_count,
            "removed": removed,
            "skipped": skipped,
        })

    chosen = source
    if chapter_patches:
        MPQ.patch(
            str(source),
            chapter_patches,
            out_path=str(output),
            backup=False,
            store=[name for name, _data in chapter_patches],
        )
        verify = W.MPQArchive(str(output))
        try:
            for name, data in chapter_patches:
                if verify.read_file(name) != data:
                    raise RuntimeError("compat campaign read-back mismatch: " + name)
        finally:
            verify.close()
        chosen = output

    report = {
        "source": str(source),
        "source_kind": source_kind,
        "output": str(chosen),
        "changed": bool(chapter_patches),
        "chapters": details,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return chosen


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    prepare(
        args.source.resolve(),
        args.work.resolve(),
        args.output.resolve(),
        args.report.resolve(),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
