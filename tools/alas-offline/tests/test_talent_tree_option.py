from __future__ import annotations

import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

from offline_core import (  # noqa: E402
    OfflineBuilder,
    TALENT_TREE_DEFAULT,
)


class TalentTreeOptionTests(unittest.TestCase):
    def test_default_is_sealed_artifact_contract(self) -> None:
        self.assertEqual(
            TALENT_TREE_DEFAULT,
            "sealed-artifact-contract",
        )
        builder = OfflineBuilder(
            lambda _line: None,
            universal_talents=True,
            new_backpack=True,
            new_backpack_panels=(
                "inventory",
                "equipment",
                "stats",
                "talents",
            ),
        )
        self.assertEqual(
            builder.talent_tree,
            "sealed-artifact-contract",
        )

    def test_talent_tree_is_dormant_without_universal_talents(
        self,
    ) -> None:
        builder = OfflineBuilder(
            lambda _line: None,
            talent_tree="sealed-artifact-contract",
        )
        self.assertFalse(builder.universal_talents)
        self.assertEqual(
            builder.talent_tree,
            "sealed-artifact-contract",
        )

    def test_classic_tree_is_retained_when_explicitly_selected(self) -> None:
        builder = OfflineBuilder(
            lambda _line: None,
            universal_talents=True,
            new_backpack=True,
            new_backpack_panels=(
                "inventory",
                "equipment",
                "stats",
                "talents",
            ),
            talent_tree="classic",
        )
        self.assertEqual(builder.talent_tree, "classic")


if __name__ == "__main__":
    unittest.main()
