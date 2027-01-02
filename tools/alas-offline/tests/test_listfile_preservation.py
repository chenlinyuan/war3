from __future__ import annotations

import sys
import subprocess
import struct
import tempfile
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import mpq_listfile as LISTFILE  # noqa: E402
import offline_core as CORE  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.mpq import mpq_rebuild  # noqa: E402
from doctor.mpq import mpqadd  # noqa: E402


def _campaign_w3f(chapter: str) -> bytes:
    return b"header\0" + chapter.encode("utf-8") + b"\0"


def _campaign_imp(import_name: str) -> bytes:
    return (
        b"\x01\x00\x00\x00"
        b"\x01\x00\x00\x00"
        b"\x08"
        + import_name.encode("utf-8")
        + b"\0"
    )


def _write_archive(
    path: Path,
    *,
    chapter: str,
    imported: str,
    listfile: bool,
) -> None:
    mpq_rebuild.write_mpq(
        str(path),
        {
            "war3campaign.w3f": _campaign_w3f(chapter),
            "war3campaign.imp": _campaign_imp(imported),
            chapter: b"chapter",
            imported: b"asset",
        },
        listfile=listfile,
    )


def _write_map_archive(path: Path, listfile: bool) -> None:
    mpq_rebuild.write_mpq(
        str(path),
        {
            "war3map.w3i": b"map-info",
            "war3map.imp": _campaign_imp(r"custom\asset.mdx"),
            "war3map.w3t": b"old-items",
            r"custom\asset.mdx": b"asset",
        },
        listfile=listfile,
    )


def _write_archive_with_unlisted_block(
    path: Path,
    *,
    include_junk: bool,
    compression_level: int = 6,
) -> None:
    files = {
        "war3map.w3i": b"map-info",
        "war3map.w3t": b"items",
    }
    if include_junk:
        files[r"unlisted\protected_blob.bin"] = (
            b"unknown-block-" * 4096
        )
    mpq_rebuild.write_mpq(
        str(path),
        files,
        listfile=False,
        level=compression_level,
    )


def _listed_names(path: Path) -> list[str]:
    archive = W.MPQArchive(str(path))
    try:
        return LISTFILE.names_from_payload(
            archive.read_file(LISTFILE.LISTFILE_NAME)
        )
    finally:
        archive.close()


def _add_listfile_with_duplicate_entry(
    path: Path,
) -> None:
    archive = W.MPQArchive(str(path))
    try:
        junk_block = LISTFILE._archive_block_index(
            archive,
            r"unlisted\protected_blob.bin",
        )
    finally:
        archive.close()
    if junk_block is None:
        raise AssertionError("test archive has no unlisted block")

    mpqadd.add_files(
        str(path),
        [
            (
                LISTFILE.LISTFILE_NAME,
                b"war3map.w3i\r\nwar3map.w3t\r\n",
            )
        ],
        hero_attributes=False,
        log=lambda _message: None,
    )

    archive = W.MPQArchive(str(path))
    try:
        rows = list(archive.hash_table)
        hash_a = W._hash_string(
            LISTFILE.LISTFILE_NAME,
            W.MPQ_HASH_NAME_A,
        )
        hash_b = W._hash_string(
            LISTFILE.LISTFILE_NAME,
            W.MPQ_HASH_NAME_B,
        )
        junk_hash_a = W._hash_string(
            r"unlisted\protected_blob.bin",
            W.MPQ_HASH_NAME_A,
        )
        junk_hash_b = W._hash_string(
            r"unlisted\protected_blob.bin",
            W.MPQ_HASH_NAME_B,
        )
        junk_slot = next(
            index
            for index, row in enumerate(rows)
            if row[0] == junk_hash_a
            and row[1] == junk_hash_b
            and (row[3] & 0x0FFFFFFF) == junk_block
        )
        rows[junk_slot] = (
            W.MPQ_HASH_ENTRY_EMPTY,
            W.MPQ_HASH_ENTRY_EMPTY,
            0xFFFFFFFF,
            W.MPQ_HASH_ENTRY_DELETED,
        )
        base_slot = next(
            index
            for index, row in enumerate(rows)
            if row[0] == hash_a
            and row[1] == hash_b
        )
        duplicate_slot = next(
            index
            for index in range(base_slot + 1, len(rows))
            if rows[index][0] == W.MPQ_HASH_ENTRY_EMPTY
        )
        rows[duplicate_slot] = (
            hash_a,
            hash_b,
            0,
            junk_block,
        )
        payload = W._encrypt(
            b"".join(struct.pack("<IIII", *row) for row in rows),
            W._hash_string(
                "(hash table)",
                W.MPQ_HASH_FILE_KEY,
            ),
        )
        offset = archive.header_offset + archive.hash_table_pos
    finally:
        archive.close()

    with open(path, "r+b") as handle:
        handle.seek(offset)
        handle.write(payload)


class ListfilePreservationTests(unittest.TestCase):
    def test_mpq_name_hash_preserves_non_utf8_bytes(self) -> None:
        raw_name = b"units\\legacy\xa3file.blp"
        decoded = raw_name.decode("utf-8", "surrogateescape")

        for hash_type in (
            W.MPQ_HASH_TABLE_OFFSET,
            W.MPQ_HASH_NAME_A,
            W.MPQ_HASH_NAME_B,
        ):
            self.assertEqual(
                W._hash_string(decoded, hash_type),
                W._hash_string(raw_name, hash_type),
            )

    def test_listfile_names_preserve_significant_spaces(self) -> None:
        payload = (
            b"\xef\xbb\xbf leading-space.blp\r\n"
            b"normal.blp\r\n"
            b"trailing-space.blp \r\n"
            b"   \r\n"
        )

        expected = [
            " leading-space.blp",
            "normal.blp",
            "trailing-space.blp ",
        ]
        self.assertEqual(LISTFILE.names_from_payload(payload), expected)
        self.assertEqual(CORE._listfile_names_from_payload(payload), expected)

    def test_sync_preserves_names_with_leading_space(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source = temp / "source.w3n"
            output = temp / "output.w3n"
            _write_archive(
                source,
                chapter="c1.w3x",
                imported=" leading-space.blp",
                listfile=True,
            )
            _write_archive(
                output,
                chapter="c1.w3x",
                imported=" leading-space.blp",
                listfile=False,
            )

            report = LISTFILE.preserve_or_sync_listfile(
                source,
                output,
            )

            self.assertTrue(report["readable"])
            self.assertIn(
                " leading-space.blp",
                _listed_names(output),
            )

    def test_unchanged_names_preserve_source_listfile(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source = temp / "source.w3n"
            output = temp / "output.w3n"
            _write_archive(
                source,
                chapter="c1.w3x",
                imported=r"custom\asset.mdx",
                listfile=True,
            )
            _write_archive(
                output,
                chapter="c1.w3x",
                imported=r"custom\asset.mdx",
                listfile=False,
            )
            source_raw = W.MPQArchive(str(source))
            try:
                original_payload = source_raw.read_file("(listfile)")
            finally:
                source_raw.close()

            report = LISTFILE.preserve_or_sync_listfile(
                source,
                output,
            )
            written = W.MPQArchive(str(output))
            try:
                written_payload = written.read_file("(listfile)")
            finally:
                written.close()

            self.assertEqual(report["mode"], "preserved")
            self.assertEqual(written_payload, original_payload)
            self.assertFalse(report["chapter_paths_changed"])
            self.assertTrue(report["readable"])
            self.assertFalse(report["encrypted"])

    def test_changed_files_are_synchronized_from_final_archive(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source = temp / "source.w3n"
            output = temp / "output.w3n"
            _write_archive(
                source,
                chapter="c1.w3x",
                imported=r"custom\old.mdx",
                listfile=True,
            )
            _write_archive(
                output,
                chapter="c2.w3x",
                imported=r"custom\new.mdx",
                listfile=False,
            )

            report = LISTFILE.preserve_or_sync_listfile(
                source,
                output,
            )
            listed = _listed_names(output)

            self.assertEqual(report["mode"], "synchronized")
            self.assertEqual(
                set(report["added"]),
                {"c2.w3x", r"custom\new.mdx"},
            )
            self.assertEqual(
                set(report["removed"]),
                {"c1.w3x", r"custom\old.mdx"},
            )
            self.assertEqual(
                set(listed),
                {
                    "war3campaign.w3f",
                    "war3campaign.imp",
                    "c2.w3x",
                    r"custom\new.mdx",
                },
            )
            self.assertTrue(report["chapter_paths_changed"])

    def test_native_injection_repairs_inner_map_listfile(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            chapter = temp / "chapter.w3x"
            patch = temp / "new.w3t"
            _write_map_archive(chapter, listfile=False)
            patch.write_bytes(b"new-items")

            completed = subprocess.run(
                [
                    sys.executable,
                    str(INJECTOR / "inject_native.py"),
                    str(chapter),
                    "--file",
                    str(patch) + "=war3map.w3t",
                    "--no-backup",
                ],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(
                completed.returncode,
                0,
                completed.stdout + completed.stderr,
            )

            archive = W.MPQArchive(str(chapter))
            try:
                self.assertEqual(
                    archive.read_file("war3map.w3t"),
                    b"new-items",
                )
                written = archive.read_file("(listfile)")
                self.assertIsNotNone(written)
                self.assertEqual(
                    set(LISTFILE.names_from_payload(written)),
                    {
                        "war3map.w3i",
                        "war3map.imp",
                        "war3map.w3t",
                        r"custom\asset.mdx",
                    },
                )
                block = LISTFILE._archive_block_index(
                    archive,
                    "(listfile)",
                )
                self.assertIsNotNone(block)
                self.assertFalse(
                    archive.block_table[block][3]
                    & W.MPQ_FILE_ENCRYPTED
                )
            finally:
                archive.close()
            self.assertFalse((temp / "chapter.w3x.verifybase").exists())

    def test_native_injection_lists_new_payload_names(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            chapter = temp / "chapter.w3x"
            asset = temp / "new.mdx"
            _write_map_archive(chapter, listfile=True)
            asset.write_bytes(b"new-model")

            completed = subprocess.run(
                [
                    sys.executable,
                    str(INJECTOR / "inject_native.py"),
                    str(chapter),
                    "--file",
                    str(asset) + r"=custom\new.mdx",
                    "--store",
                    r"custom\new.mdx",
                    "--no-backup",
                ],
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(
                completed.returncode,
                0,
                completed.stdout + completed.stderr,
            )
            self.assertIn(r"custom\new.mdx", _listed_names(chapter))

    def test_inherited_unlisted_blocks_do_not_block_listfile(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source = temp / "source.w3x"
            output = temp / "output.w3x"
            _write_archive_with_unlisted_block(
                source,
                include_junk=True,
            )
            _write_archive_with_unlisted_block(
                output,
                include_junk=True,
            )

            report = LISTFILE.preserve_or_sync_listfile(
                source,
                output,
            )

            self.assertTrue(report["readable"])
            self.assertFalse(report["complete"])
            self.assertEqual(len(report["inherited_unresolved_blocks"]), 1)
            self.assertEqual(
                set(_listed_names(output)),
                {"war3map.w3i", "war3map.w3t"},
            )

    def test_duplicate_listfile_hash_entries_are_synchronized(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source = temp / "source.w3x"
            output = temp / "output.w3x"
            for path in (source, output):
                _write_archive_with_unlisted_block(
                    path,
                    include_junk=True,
                )
                _add_listfile_with_duplicate_entry(path)

            report = LISTFILE.preserve_or_sync_listfile(
                source,
                output,
            )

            self.assertTrue(report["readable"])
            self.assertTrue(report["complete"])
            self.assertEqual(report["unresolved_blocks"], [])
            self.assertEqual(
                set(_listed_names(output)),
                {"war3map.w3i", "war3map.w3t"},
            )
            archive = W.MPQArchive(str(output))
            try:
                self.assertEqual(
                    len(
                        LISTFILE._archive_block_indices(
                            archive,
                            LISTFILE.LISTFILE_NAME,
                        )
                    ),
                    2,
                )
            finally:
                archive.close()

    def test_recompressed_inherited_block_is_matched_by_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source = temp / "source.w3x"
            output = temp / "output.w3x"
            _write_archive_with_unlisted_block(
                source,
                include_junk=True,
                compression_level=1,
            )
            _write_archive_with_unlisted_block(
                output,
                include_junk=True,
                compression_level=9,
            )

            source_archive = W.MPQArchive(str(source))
            output_archive = W.MPQArchive(str(output))
            try:
                source_missing = LISTFILE._missing_named_blocks(
                    source_archive,
                    LISTFILE._archive_file_names(source)[0],
                )
                output_missing = LISTFILE._missing_named_blocks(
                    output_archive,
                    LISTFILE._archive_file_names(output)[0],
                )
                source_fingerprints = LISTFILE._block_fingerprints(
                    source_archive,
                    source_missing,
                )
                output_fingerprints = LISTFILE._block_fingerprints(
                    output_archive,
                    output_missing,
                )
                source_csize = source_archive.block_table[
                    source_missing[0]
                ][1]
                output_csize = output_archive.block_table[
                    output_missing[0]
                ][1]
            finally:
                source_archive.close()
                output_archive.close()

            self.assertNotEqual(source_csize, output_csize)
            self.assertEqual(len(source_fingerprints), 1)
            self.assertTrue(
                source_fingerprints[0][3].startswith("payload:")
            )
            self.assertEqual(
                source_fingerprints,
                output_fingerprints,
            )

            report = LISTFILE.preserve_or_sync_listfile(
                source,
                output,
            )
            self.assertTrue(report["readable"])
            self.assertFalse(report["complete"])
            self.assertEqual(
                len(report["inherited_unresolved_blocks"]),
                1,
            )

    def test_new_unlisted_block_still_blocks_listfile(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source = temp / "source.w3x"
            output = temp / "output.w3x"
            _write_archive_with_unlisted_block(
                source,
                include_junk=False,
            )
            _write_archive_with_unlisted_block(
                output,
                include_junk=True,
            )

            with self.assertRaisesRegex(
                LISTFILE.ListfileError,
                "没有可验证的文件名",
            ):
                LISTFILE.preserve_or_sync_listfile(
                    source,
                    output,
                )


if __name__ == "__main__":
    unittest.main()
