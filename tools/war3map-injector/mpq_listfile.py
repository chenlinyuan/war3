"""Preserve or rebuild readable MPQ listfiles after archive writes."""

from __future__ import annotations

from collections import Counter
import hashlib
import struct
import sys
from pathlib import Path
from typing import Iterable

import war3mpq as W


INJECTOR_DIR = Path(__file__).resolve().parent
DOCTOR_DIR = (
    INJECTOR_DIR.parents[1]
    / "tools"
    / "_devos-map-doctor"
    / "devos-map-doctor-main"
)
if DOCTOR_DIR.is_dir() and str(DOCTOR_DIR) not in sys.path:
    sys.path.insert(0, str(DOCTOR_DIR))


LISTFILE_NAME = "(listfile)"
ARCHIVE_SPECIAL_NAMES = (
    LISTFILE_NAME,
    "(attributes)",
    "(signature)",
    "(user data)",
)


class ListfileError(RuntimeError):
    pass


def names_from_payload(payload: bytes | None) -> list[str]:
    if not payload:
        return []
    text = payload.decode("utf-8", "surrogateescape")
    if text.startswith("\ufeff"):
        text = text[1:]
    # MPQ entry names may legitimately begin or end with spaces. Only discard
    # blank lines; trimming the name itself makes the written listfile disagree
    # with the exact names stored in the archive.
    return [line for line in text.splitlines() if line.strip()]


def _archive_has_live_file(
    archive: W.MPQArchive,
    name: str,
) -> bool:
    try:
        info = archive._find_file(name)
    except UnicodeError:
        return False
    return bool(
        info is not None
        and info.flags & W.MPQ_FILE_EXISTS
    )


def _archive_file_names(path: Path) -> tuple[list[str], bytes | None]:
    archive = W.MPQArchive(str(path))
    try:
        payload = archive.read_file(LISTFILE_NAME)
        candidates = names_from_payload(payload)
        candidates.extend(archive.listfile)
        names: list[str] = []
        seen: set[str] = set()
        special = {name.casefold() for name in ARCHIVE_SPECIAL_NAMES}
        for name in candidates:
            key = name.casefold()
            if (
                not name
                or key in special
                or key in seen
                or not _archive_has_live_file(archive, name)
            ):
                continue
            seen.add(key)
            names.append(name)
        return names, payload
    finally:
        archive.close()


def _archive_block_index(
    archive: W.MPQArchive,
    name: str,
) -> int | None:
    hash_a = W._hash_string(name, W.MPQ_HASH_NAME_A)
    hash_b = W._hash_string(name, W.MPQ_HASH_NAME_B)
    index = (
        W._hash_string(name, W.MPQ_HASH_TABLE_OFFSET)
        % archive.hash_table_size
    )
    for _ in range(archive.hash_table_size):
        entry = archive.hash_table[index]
        if entry[0] == W.MPQ_HASH_ENTRY_EMPTY:
            return None
        if entry[0] == hash_a and entry[1] == hash_b:
            return entry[3] & 0x0FFFFFFF
        index = (index + 1) % archive.hash_table_size
    return None


def _archive_block_indices(
    archive: W.MPQArchive,
    name: str,
) -> set[int]:
    """Return every block referenced by a name's hash pair.

    Protected archives can contain duplicate hash entries for the same name,
    including multiple ``(listfile)`` blocks.  Looking up only the first
    matching entry makes the remaining named blocks look unlisted.
    """
    hash_a = W._hash_string(name, W.MPQ_HASH_NAME_A)
    hash_b = W._hash_string(name, W.MPQ_HASH_NAME_B)
    indices: set[int] = set()
    for entry in archive.hash_table:
        if entry[0] != hash_a or entry[1] != hash_b:
            continue
        block_index = entry[3] & 0x0FFFFFFF
        if block_index >= len(archive.block_table):
            continue
        if archive.block_table[block_index][3] & W.MPQ_FILE_EXISTS:
            indices.add(block_index)
    return indices


def _missing_named_blocks(
    archive: W.MPQArchive,
    names: list[str],
) -> list[int]:
    live_blocks = {
        entry[3] & 0x0FFFFFFF
        for entry in archive.hash_table
        if (entry[3] & 0x0FFFFFFF) < len(archive.block_table)
        and (
            archive.block_table[entry[3] & 0x0FFFFFFF][3]
            & W.MPQ_FILE_EXISTS
        )
    }
    named_blocks: set[int] = set()
    for name in names:
        named_blocks.update(
            _archive_block_indices(archive, name)
        )
    for name in ARCHIVE_SPECIAL_NAMES:
        if _archive_has_live_file(archive, name):
            named_blocks.update(
                _archive_block_indices(archive, name)
            )
    return sorted(live_blocks - named_blocks)


def _block_fingerprints(
    archive: W.MPQArchive,
    indices: list[int],
) -> list[tuple[int, int, int, str]]:
    result = []
    for index in indices:
        offset, compressed_size, file_size, flags = (
            archive.block_table[index]
        )
        archive.file.seek(archive.header_offset + offset)
        raw = archive.file.read(compressed_size)
        payload_digest = _block_payload_digest(
            archive,
            raw,
            file_size,
            flags,
        )
        if payload_digest is not None:
            result.append(
                (
                    flags,
                    file_size,
                    file_size,
                    "payload:" + payload_digest,
                )
            )
            continue
        result.append(
            (
                flags,
                file_size,
                compressed_size,
                "packed:" + hashlib.sha256(raw).hexdigest(),
            )
        )
    return sorted(result)


def _block_payload_digest(
    archive: W.MPQArchive,
    raw: bytes,
    file_size: int,
    flags: int,
) -> str | None:
    """Hash an unnamed block by content, not by its compression bytes.

    Protected maps may contain a legitimate block that is absent from the
    listfile. Deep compaction can recompress that block, changing csize and
    the compressed-byte hash while leaving the payload identical. Encrypted
    blocks cannot be decoded without a name/key and retain the strict packed
    fingerprint.
    """
    if file_size == 0:
        return hashlib.sha256(b"").hexdigest()
    if flags & W.MPQ_FILE_ENCRYPTED:
        return None

    payload = raw
    if flags & W.MPQ_FILE_SINGLE_UNIT:
        if (
            flags & W.COMPRESSION_MASK
            and len(payload) < file_size
        ):
            payload = W._decompress(payload, file_size)
    elif flags & W.COMPRESSION_MASK:
        sector_size = 512 << archive.block_size
        sector_count = (
            file_size + sector_size - 1
        ) // sector_size
        table_size = (sector_count + 1) * 4
        if len(raw) < table_size:
            return None
        offsets = list(
            struct.unpack_from(
                "<%dI" % (sector_count + 1),
                raw,
                0,
            )
        )
        if (
            offsets[0] != table_size
            or any(
                offsets[i] > offsets[i + 1]
                for i in range(len(offsets) - 1)
            )
            or offsets[-1] > len(raw)
        ):
            return None
        parts: list[bytes] = []
        for sector_index in range(sector_count):
            start = offsets[sector_index]
            end = offsets[sector_index + 1]
            if end <= start:
                return None
            sector = raw[start:end]
            expected = min(
                sector_size,
                file_size - sector_index * sector_size,
            )
            if len(sector) < expected:
                sector = W._decompress(sector, expected)
            parts.append(sector)
        payload = b"".join(parts)

    if len(payload) < file_size:
        return None
    return hashlib.sha256(payload[:file_size]).hexdigest()


def _unresolved_blocks(
    path: Path,
    names: list[str],
) -> tuple[list[int], list[tuple[int, int, int, str]]]:
    archive = W.MPQArchive(str(path))
    try:
        missing = _missing_named_blocks(archive, names)
        return missing, _block_fingerprints(archive, missing)
    finally:
        archive.close()


def _recover_missing_names(
    path: Path,
    names: list[str],
) -> list[str]:
    archive = W.MPQArchive(str(path))
    try:
        missing = _missing_named_blocks(archive, names)
    finally:
        archive.close()
    if not missing:
        return names

    try:
        from doctor.fix import unprotect
        from doctor.mpq import mpqread

        recovered = unprotect.map_names(
            mpqread.Archive(str(path))
        )
    except Exception:
        return names

    keys = {name.casefold() for name in names}
    special = {name.casefold() for name in ARCHIVE_SPECIAL_NAMES}
    archive = W.MPQArchive(str(path))
    try:
        for name in recovered:
            key = name.casefold()
            if (
                name
                and key not in keys
                and key not in special
                and _archive_has_live_file(archive, name)
            ):
                keys.add(key)
                names.append(name)
    finally:
        archive.close()
    return names


def preserve_or_sync_listfile(
    source: Path,
    output: Path,
    additional_names: Iterable[str] = (),
) -> dict[str, object]:
    """Keep a readable listfile and synchronize it to the final archive."""
    source_names, source_payload = _archive_file_names(source)
    output_names, _output_payload = _archive_file_names(output)
    source_names = _recover_missing_names(source, source_names)
    output_names = _recover_missing_names(output, output_names)

    archive = W.MPQArchive(str(output))
    try:
        output_keys = {name.casefold() for name in output_names}
        special = {name.casefold() for name in ARCHIVE_SPECIAL_NAMES}
        for name in source_names:
            key = name.casefold()
            if (
                key not in output_keys
                and key not in special
                and _archive_has_live_file(archive, name)
            ):
                output_keys.add(key)
                output_names.append(name)
        for raw_name in additional_names:
            name = str(raw_name).replace("/", "\\").strip()
            key = name.casefold()
            if (
                name
                and key not in output_keys
                and key not in special
                and _archive_has_live_file(archive, name)
            ):
                output_keys.add(key)
                output_names.append(name)
        output_names = _recover_missing_names(
            output,
            output_names,
        )
        missing_blocks = _missing_named_blocks(
            archive,
            output_names,
        )
        missing_fingerprints = _block_fingerprints(
            archive,
            missing_blocks,
        )
    finally:
        archive.close()

    inherited_unresolved: list[int] = []
    if missing_blocks:
        source_missing, source_fingerprints = _unresolved_blocks(
            source,
            source_names,
        )
        if Counter(missing_fingerprints) <= Counter(
            source_fingerprints
        ):
            inherited_unresolved = missing_blocks
        else:
            raise ListfileError(
                "无法为最终归档生成完整 listfile：仍有 %d 个文件块"
                "没有可验证的文件名（块号：%s）。"
                % (
                    len(missing_blocks),
                    ", ".join(
                        str(index) for index in missing_blocks[:12]
                    ),
                )
            )

    source_set = set(source_names)
    output_set = set(output_names)
    added = sorted(output_set - source_set, key=str.casefold)
    removed = sorted(source_set - output_set, key=str.casefold)
    source_payload_names = names_from_payload(source_payload)
    preserve_payload = bool(
        source_payload
        and source_set == output_set
        and set(source_payload_names) == output_set
    )
    payload = (
        source_payload
        if preserve_payload
        else (
            "\r\n".join(
                sorted(
                    output_names,
                    key=lambda name: (
                        name.casefold(),
                        name,
                    ),
                )
            )
            + "\r\n"
        ).encode("utf-8", "surrogateescape")
    )

    from doctor.mpq import mpqadd

    mpqadd.add_files(
        str(output),
        [(LISTFILE_NAME, payload)],
        all_entries=True,
        hero_attributes=False,
        log=lambda _message: None,
    )

    check = W.MPQArchive(str(output))
    try:
        written = check.read_file(LISTFILE_NAME)
        if written != payload:
            raise ListfileError(
                "listfile 写入后无法按原字节读回。"
            )
        listed = names_from_payload(written)
        if set(listed) != output_set:
            listed_set = set(listed)
            unexpected = sorted(
                listed_set - output_set,
                key=str.casefold,
            )
            missing = sorted(
                output_set - listed_set,
                key=str.casefold,
            )
            raise ListfileError(
                "listfile 写入后的文件名与最终归档不一致。"
                " unexpected=%r missing=%r"
                % (unexpected[:12], missing[:12])
            )
        missing_after = _missing_named_blocks(check, listed)
        if missing_after:
            remaining_fingerprints = _block_fingerprints(
                check,
                missing_after,
            )
            if not (
                inherited_unresolved
                and Counter(remaining_fingerprints)
                <= Counter(missing_fingerprints)
            ):
                raise ListfileError(
                    "listfile 写入后仍有未覆盖的文件块。"
                )
        listfile_block = _archive_block_index(check, LISTFILE_NAME)
        if listfile_block is None:
            raise ListfileError(
                "最终归档无法定位 listfile 条目。"
            )
        listfile_flags = check.block_table[listfile_block][3]
        if listfile_flags & (
            W.MPQ_FILE_ENCRYPTED
            | W.MPQ_FILE_SINGLE_UNIT
        ):
            raise ListfileError(
                "最终归档的 listfile 仍为加密/单块格式。"
            )
        for name in output_names:
            if not _archive_has_live_file(check, name):
                raise ListfileError(
                    "listfile 中的文件在最终归档中不可读："
                    + name
                )
    finally:
        check.close()

    source_chapters = sorted(
        name for name in source_names
        if name.lower().endswith((".w3x", ".w3m"))
    )
    output_chapters = sorted(
        name for name in output_names
        if name.lower().endswith((".w3x", ".w3m"))
    )
    return {
        "mode": "preserved" if preserve_payload else "synchronized",
        "source_files": len(source_names),
        "output_files": len(output_names),
        "added": added,
        "removed": removed,
        "source_chapters": source_chapters,
        "output_chapters": output_chapters,
        "chapter_paths_changed": source_chapters != output_chapters,
        "readable": True,
        "encrypted": False,
        "complete": not missing_blocks,
        "unresolved_blocks": missing_blocks,
        "inherited_unresolved_blocks": inherited_unresolved,
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
