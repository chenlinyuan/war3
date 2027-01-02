from __future__ import annotations

import struct
import sys
import tempfile
import types
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INJECTOR))

import mpq_patch as MP  # noqa: E402
import war3mpq as W  # noqa: E402


def build_synthetic_archive(
    path: Path,
    encrypted_hash_table: bool,
    encrypted_block_table: bool = True,
) -> None:
    header_size = 32
    block_size = 3
    hash_size = 4
    payloads = [
        ("(listfile)", b"old.bin\n"),
        ("old.bin", b"old-data"),
        ("hidden.bin", b"hidden-data"),
    ]
    archive = bytearray(header_size)
    blocks = []
    for _name, payload in payloads:
        if len(archive) % 512:
            archive.extend(b"\x00" * (512 - len(archive) % 512))
        blocks.append(
            (
                len(archive),
                len(payload),
                len(payload),
                W.MPQ_FILE_EXISTS,
            )
        )
        archive.extend(payload)
    if len(archive) % 512:
        archive.extend(b"\x00" * (512 - len(archive) % 512))

    block_table_pos = len(archive)
    raw_blocks = b"".join(
        struct.pack("<IIII", *block)
        for block in blocks
    )
    if encrypted_block_table:
        raw_blocks = W._encrypt(
            raw_blocks,
            W._hash_string(
                "(block table)",
                W.MPQ_HASH_FILE_KEY,
            ),
        )
    archive.extend(raw_blocks)
    if len(archive) % 512:
        archive.extend(b"\x00" * (512 - len(archive) % 512))

    hash_table_pos = len(archive)
    hash_table = [
        (W.MPQ_HASH_ENTRY_EMPTY,) * 4
        for _ in range(hash_size)
    ]
    for block_index, (name, _payload) in enumerate(payloads):
        index = (
            W._hash_string(name, W.MPQ_HASH_TABLE_OFFSET)
            % hash_size
        )
        while hash_table[index][0] != W.MPQ_HASH_ENTRY_EMPTY:
            index = (index + 1) % hash_size
        hash_table[index] = (
            W._hash_string(name, W.MPQ_HASH_NAME_A),
            W._hash_string(name, W.MPQ_HASH_NAME_B),
            0,
            block_index,
        )
    raw_hashes = b"".join(
        struct.pack("<IIII", *entry)
        for entry in hash_table
    )
    if encrypted_hash_table:
        raw_hashes = W._encrypt(
            raw_hashes,
            W._hash_string(
                "(hash table)",
                W.MPQ_HASH_FILE_KEY,
            ),
        )
    archive.extend(raw_hashes)
    archive[:header_size] = struct.pack(
        "<4sIIHHIIII",
        b"MPQ\x1a",
        header_size,
        len(archive),
        0,
        block_size,
        hash_table_pos,
        block_table_pos,
        hash_size,
        len(blocks),
    )
    path.write_bytes(archive)


def pair_for(name: str) -> tuple[int, int]:
    return (
        W._hash_string(name, W.MPQ_HASH_NAME_A),
        W._hash_string(name, W.MPQ_HASH_NAME_B),
    )


def build_fixed_key_archive(path: Path) -> tuple[int, bytes]:
    header_size = 32
    block_size = 3
    hash_size = 4
    archive = bytearray(header_size)
    while len(archive) % 512:
        archive.append(0)
    fixed_offset = len(archive)
    fixed_plain = b"wts-secret!!"
    fixed_key = (
        (
            W._hash_string(
                "war3map.wts",
                W.MPQ_HASH_FILE_KEY,
            )
            + fixed_offset
        )
        ^ len(fixed_plain)
    ) & 0xFFFFFFFF
    fixed_raw = W._encrypt(
        fixed_plain,
        (fixed_key - 1) & 0xFFFFFFFF,
    )
    archive.extend(fixed_raw)
    blocks = [
        (
            fixed_offset,
            len(fixed_raw),
            len(fixed_plain),
            W.MPQ_FILE_EXISTS
            | W.MPQ_FILE_ENCRYPTED
            | W.MPQ_FILE_FIX_KEY
            | W.MPQ_FILE_SINGLE_UNIT,
        )
    ]
    names = [("war3map.wts", 0)]
    while len(archive) % 512:
        archive.append(0)
    normal_offset = len(archive)
    normal_data = b"normal-data"
    archive.extend(normal_data)
    blocks.append(
        (
            normal_offset,
            len(normal_data),
            len(normal_data),
            W.MPQ_FILE_EXISTS,
        )
    )
    names.append(("old.bin", 1))
    while len(archive) % 512:
        archive.append(0)
    block_table_pos = len(archive)
    archive.extend(
        b"".join(
            struct.pack("<IIII", *block)
            for block in blocks
        )
    )
    while len(archive) % 512:
        archive.append(0)
    hash_table_pos = len(archive)
    hash_table = [
        (W.MPQ_HASH_ENTRY_EMPTY,) * 4
        for _ in range(hash_size)
    ]
    for name, block_index in names:
        index = (
            W._hash_string(name, W.MPQ_HASH_TABLE_OFFSET)
            % hash_size
        )
        while hash_table[index][0] != W.MPQ_HASH_ENTRY_EMPTY:
            index = (index + 1) % hash_size
        hash_table[index] = (
            W._hash_string(name, W.MPQ_HASH_NAME_A),
            W._hash_string(name, W.MPQ_HASH_NAME_B),
            0,
            block_index,
        )
    archive.extend(
        b"".join(
            struct.pack("<IIII", *entry)
            for entry in hash_table
        )
    )
    archive[:header_size] = struct.pack(
        "<4sIIHHIIII",
        b"MPQ\x1a",
        header_size,
        len(archive),
        0,
        block_size,
        hash_table_pos,
        block_table_pos,
        hash_size,
        len(blocks),
    )
    path.write_bytes(archive)
    return fixed_offset, fixed_raw


class MpqFullHashExpansionTests(unittest.TestCase):
    def test_compaction_preserves_untouched_fixed_key_block_layout(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.w3x"
            output = Path(temp) / "output.w3x"
            original_offset, original_raw = build_fixed_key_archive(
                source
            )

            MP.patch(
                str(source),
                [("new.bin", b"new-data")],
                str(output),
                backup=False,
                compact=True,
            )

            archive = W.MPQArchive(str(output))
            try:
                index = MP.block_index_for_name(
                    archive,
                    "war3map.wts",
                )
                self.assertIsNotNone(index)
                offset, _csize, _fsize, _flags = (
                    archive.block_table[index]
                )
                self.assertEqual(offset, original_offset)
                self.assertEqual(
                    MP.read_block_raw(archive, index),
                    original_raw,
                )
                self.assertEqual(
                    archive.read_file("war3map.wts"),
                    b"wts-secret!!",
                )
                self.assertEqual(
                    archive.read_file("new.bin"),
                    b"new-data",
                )
            finally:
                archive.close()

    def test_compaction_ignores_invalid_declared_header_size(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.w3x"
            output = Path(temp) / "output.w3x"
            build_synthetic_archive(source, False, False)
            data = bytearray(source.read_bytes())
            struct.pack_into("<I", data, 4, 0xFFFFFE20)
            source.write_bytes(data)

            MP.patch(
                str(source),
                [("new.bin", b"new-data")],
                str(output),
                backup=False,
                compact=True,
            )

            self.assertLess(
                output.stat().st_size,
                source.stat().st_size + 1024,
            )
            archive = W.MPQArchive(str(output))
            try:
                self.assertEqual(archive.header_size, 32)
                self.assertEqual(archive.read_file("old.bin"), b"old-data")
                self.assertEqual(
                    archive.read_file("hidden.bin"),
                    b"hidden-data",
                )
                self.assertEqual(
                    archive.read_file("new.bin"),
                    b"new-data",
                )
                live_offsets = [
                    offset
                    for offset, _csize, _fsize, flags
                    in archive.block_table
                    if flags & W.MPQ_FILE_EXISTS
                ]
                self.assertLess(min(live_offsets), 1024)
            finally:
                archive.close()

    def test_expansion_preserves_unknown_entries_and_reserves_new_slots(
        self,
    ) -> None:
        unknown_pair = pair_for("unknown-secret.bin")
        original_entries = [
            (*unknown_pair, 0, 7),
            (*pair_for("known.bin"), 0, 8),
        ]
        incoming_names = ["new-one.bin", "new-two.bin"]

        expanded, new_size = MP.expand_hash_table(
            types.SimpleNamespace(
                files=lambda: ["known.bin"],
                read_file=lambda _name: None,
            ),
            original_entries,
            incoming_names,
        )

        self.assertEqual(new_size, 256)
        self.assertEqual(len(expanded), new_size)
        self.assertTrue(
            all(
                entry[0] not in (
                    W.MPQ_HASH_ENTRY_EMPTY,
                    W.MPQ_HASH_ENTRY_DELETED,
                )
                for entry in expanded
            )
        )
        self.assertEqual(
            expanded[:len(original_entries)],
            original_entries,
        )
        pending = [
            entry for entry in expanded
            if entry[3] == MP.PENDING_BLOCK_INDEX
        ]
        self.assertEqual(
            {
                (entry[0], entry[1])
                for entry in pending
            },
            {pair_for(name) for name in incoming_names},
        )
        self.assertEqual(
            len({(entry[0], entry[1]) for entry in expanded}),
            new_size,
        )

    def test_full_hash_table_pack_keeps_hidden_blocks_and_new_files(
        self,
    ) -> None:
        for encrypted_hash_table in (False, True):
            for encrypted_block_table in (False, True):
                label = {
                    "encrypted_hash_table": encrypted_hash_table,
                    "encrypted_block_table": encrypted_block_table,
                }
                with self.subTest(**label), tempfile.TemporaryDirectory() as temp:
                    source = Path(temp) / "source.w3x"
                    output = Path(temp) / "output.w3x"
                    build_synthetic_archive(
                        source,
                        encrypted_hash_table,
                        encrypted_block_table,
                    )

                    MP.patch(
                        str(source),
                        [
                            ("new-one.bin", b"new-one"),
                            ("new-two.bin", b"new-two"),
                        ],
                        str(output),
                        backup=False,
                        compact=False,
                    )

                    archive = W.MPQArchive(str(output))
                    try:
                        self.assertEqual(archive.hash_table_size, 256)
                        self.assertFalse(
                            any(
                                entry[0] == W.MPQ_HASH_ENTRY_EMPTY
                                for entry in archive.hash_table
                            )
                        )
                        self.assertEqual(
                            archive.read_file("old.bin"),
                            b"old-data",
                        )
                        self.assertEqual(
                            archive.read_file("hidden.bin"),
                            b"hidden-data",
                        )
                        self.assertEqual(
                            archive.read_file("new-one.bin"),
                            b"new-one",
                        )
                        self.assertEqual(
                            archive.read_file("new-two.bin"),
                            b"new-two",
                        )
                        self.assertIsNone(
                            archive.read_file("missing.bin")
                        )
                    finally:
                        archive.close()


if __name__ == "__main__":
    unittest.main()
