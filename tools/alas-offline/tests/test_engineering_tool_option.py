from __future__ import annotations

import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(
    0,
    str(ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"),
)

import alas_offline  # noqa: E402
import offline_core  # noqa: E402


class EngineeringToolOptionTests(unittest.TestCase):
    def test_public_engineering_upgrade_option_is_removed(self) -> None:
        cli_source = (APP_DIR / "alas_offline.py").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("--engineering-terminal", cli_source)
        self.assertNotIn("engineering_terminal_var", cli_source)
        self.assertNotIn("工程科技升级", cli_source)

    def test_artifact_contract_enables_engineering_automatically(self) -> None:
        builder = offline_core.OfflineBuilder(
            universal_talents=True,
            new_backpack=True,
            new_backpack_panels=("inventory", "stats", "talents"),
            talent_tree="sealed-artifact-contract",
        )

        self.assertTrue(builder.talent_engineering)

    def test_classic_talent_tree_does_not_enable_engineering(self) -> None:
        builder = offline_core.OfflineBuilder(
            universal_talents=True,
            new_backpack=True,
            new_backpack_panels=("inventory", "stats", "talents"),
            talent_tree="classic",
        )

        self.assertFalse(builder.talent_engineering)

    def test_builder_has_no_public_engineering_flag(self) -> None:
        source = (APP_DIR / "offline_core.py").read_text(
            encoding="utf-8"
        )

        self.assertNotIn("engineering_terminal: bool", source)
        self.assertIn("self.talent_engineering", source)
        self.assertIn("STANDALONE_ITEMS.prepare_bundle(", source)
        self.assertNotIn("ENGINEERING_TERMINAL.build_map(", source)
        self.assertNotIn(
            "卓越工程终端天赋当前只支持 JASS 地图或战役",
            source,
        )
        self.assertIn(
            "ENGINEERING_TERMINAL.validate_lua_script(",
            source,
        )


if __name__ == "__main__":
    unittest.main()
