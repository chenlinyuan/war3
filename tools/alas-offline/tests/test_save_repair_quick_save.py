from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
PATCHER = ROOT / "tools" / "recover" / "patch_w3z_map_identity.js"


class SaveRepairQuickSaveTests(unittest.TestCase):
    def test_patcher_accepts_one_or_two_plain_sha1_references(
        self,
    ) -> None:
        source = PATCHER.read_text(encoding="utf-8")
        self.assertIn(
            "sha1Hits.length < 1 || sha1Hits.length > 2",
            source,
        )
        self.assertIn(
            "expectedPlainSha1References",
            source,
        )
        self.assertIn(
            "prefixChecksumReferences !== 1",
            source,
        )
        self.assertIn(
            "verifiedPlainSha1References.length",
            source,
        )


if __name__ == "__main__":
    unittest.main()
