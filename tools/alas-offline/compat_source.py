from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
sys.path.insert(0, str(INJECTOR))

import mpq_patch as MPQ  # noqa: E402
import war3mpq as W  # noqa: E402
import campaign_paths as CAMP  # noqa: E402
import chapter_file_recovery as CHAPTER_FILES  # noqa: E402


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


def prepare(source: Path, work: Path, output: Path, report_path: Path) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    source_kind = (
        "campaign" if source.suffix.lower() == ".w3n" else "map"
    )
    if source_kind == "map":
        archive = W.MPQArchive(str(source))
        try:
            recovered = CHAPTER_FILES.recover_standard_files(archive)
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
