from __future__ import annotations

import tempfile
import unittest
import sys
import struct
from pathlib import Path

INJECTOR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INJECTOR))

import chapter_file_recovery as RECOVERY
import war3mpq as W


def build_hidden_file_map(name: str, payload: bytes) -> bytes:
    header_size = 32
    archive = bytearray(b"\0" * header_size)
    archive.extend(b"\0" * ((-len(archive)) % 512))
    offset = len(archive)
    archive.extend(payload)
    archive.extend(b"\0" * ((-len(archive)) % 512))
    block_pos = len(archive)
    block = struct.pack(
        "<IIII",
        offset,
        len(payload),
        len(payload),
        W.MPQ_FILE_EXISTS,
    )
    archive.extend(
        W._encrypt(
            block,
            W._hash_string(
                "(block table)",
                W.MPQ_HASH_FILE_KEY,
            ),
        )
    )
    hash_pos = len(archive)
    hash_table = [
        (
            W._hash_string(name, W.MPQ_HASH_NAME_A),
            W._hash_string(name, W.MPQ_HASH_NAME_B),
            0,
            0,
        ),
        (0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF),
    ]
    archive.extend(
        W._encrypt(
            b"".join(
                struct.pack("<IIII", *entry)
                for entry in hash_table
            ),
            W._hash_string(
                "(hash table)",
                W.MPQ_HASH_FILE_KEY,
            ),
        )
    )
    archive[:header_size] = struct.pack(
        "<4sIIHHIIII",
        b"MPQ\x1a",
        header_size,
        len(archive),
        0,
        3,
        hash_pos,
        block_pos,
        2,
        1,
    )
    title = b"Recovery Test\0"
    hm3w = (
        b"HM3W\0\0\0\0"
        + title
        + struct.pack("<ii", 1, 1)
    )
    return hm3w + bytes(archive)


class ChapterFileRecoveryTests(unittest.TestCase):
    def test_jass_main_stub_is_not_recovered_as_lua(self) -> None:
        stub = (
            b"function main takes nothing returns nothing\r\n"
            b"    call SleepForever()\r\n"
            b"endfunction"
        )

        self.assertFalse(RECOVERY._looks_like_lua(stub))
        self.assertTrue(
            RECOVERY._looks_like_lua(
                b"function main()\r\nend\r\n"
            )
        )
        archive_bytes = build_hidden_file_map(
            "hidden-stub.bin",
            stub,
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "chapter.w3m"
            path.write_bytes(archive_bytes)
            archive = W.MPQArchive(str(path))
            try:
                recovered = RECOVERY.recover_standard_files(archive)
            finally:
                archive.close()
        self.assertEqual(recovered, {})

    def test_hidden_jass_block_is_recovered(self) -> None:
        script = (
            b"globals\r\n"
            b"    integer testValue = 1\r\n"
            b"endglobals\r\n"
            b"function main takes nothing returns nothing\r\n"
            b"endfunction\r\n"
        )
        archive_bytes = build_hidden_file_map(
            "hidden-script.bin",
            script,
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "chapter.w3m"
            path.write_bytes(archive_bytes)
            archive = W.MPQArchive(str(path))
            try:
                recovered = RECOVERY.recover_standard_files(archive)
                self.assertEqual(recovered["war3map.j"], script)
                name, payload, script_type = RECOVERY.read_script(
                    archive,
                    recovered,
                )
            finally:
                archive.close()
        self.assertEqual(name, "war3map.j")
        self.assertEqual(payload, script)
        self.assertEqual(script_type, "jass")


if __name__ == "__main__":
    unittest.main()
