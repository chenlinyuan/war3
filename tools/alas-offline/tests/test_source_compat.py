from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import compat_source as COMPAT  # noqa: E402


class FakeArchive:
    def __init__(self, files: dict[str, bytes]) -> None:
        self._files = files

    def files(self) -> list[str]:
        return list(self._files)

    def read_file(self, name: str) -> bytes | None:
        return self._files.get(name)


class SourceCompatibilityTests(unittest.TestCase):
    def test_overdeclared_w3a_object_count_is_repaired(self) -> None:
        valid = (
            struct.pack("<I", 2)
            + struct.pack("<I", 2)
            + b"A000Z000"
            + struct.pack("<I", 1)
            + b"atar"
            + struct.pack("<I", 3)
            + struct.pack("<II", 0, 0)
            + b"ground,neutral\0"
            + b"\0\0\0\0"
            + b"\0\0\0\0"
        )
        repaired, counts = COMPAT.repair_w3a_object_count(valid)

        self.assertEqual(counts, (2, 1))
        self.assertEqual(struct.unpack_from("<I", repaired, 4)[0], 1)
        self.assertEqual(len(repaired), len(valid))

    def test_slk_file_column_moves_model_to_skin_table(self) -> None:
        slk = (
            b'C;X1;Y1;K"unitUIID"\r\n'
            b'C;X2;Y1;K"file"\r\n'
            b'C;X1;Y2;K"hfoo"\r\n'
            b'C;X2;Y2;K"foo.mdx"\r\n'
        )
        files = {"Units\\UnitUI.slk": slk}
        changed, report = COMPAT.prepare_slk_file_column_patch(
            FakeArchive(files),
            {},
        )

        self.assertEqual(report, {"Units\\UnitUI.slk": 1})
        self.assertNotIn(b'K"file"', changed["Units\\UnitUI.slk"])
        self.assertIn(
            b"[hfoo]",
            changed["Units\\UnitSkin.txt"],
        )
        self.assertIn(
            b"file=foo.mdx",
            changed["Units\\UnitSkin.txt"],
        )


if __name__ == "__main__":
    unittest.main()
