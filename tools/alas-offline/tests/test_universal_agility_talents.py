from __future__ import annotations

import sys
import unittest
from pathlib import Path


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import offline_core as CORE  # noqa: E402


class UniversalAgilityToolOptionTests(unittest.TestCase):
    def test_agility_tree_requires_universal_talents(self) -> None:
        with self.assertRaisesRegex(
            CORE.OfflineToolError,
            "敏捷天赋树",
        ):
            CORE.OfflineBuilder(
                universal_talents=False,
                agility_talent_tree=True,
                new_backpack=True,
                new_backpack_panels=("inventory", "stats", "talents"),
            )

    def test_agility_tree_is_kept_by_the_builder(self) -> None:
        builder = CORE.OfflineBuilder(
            universal_talents=True,
            melee_hero_talents=False,
            talent_tree=CORE.TALENT_TREE_DEFAULT,
            agility_talent_tree=True,
            new_backpack=True,
            new_backpack_panels=("inventory", "stats", "talents"),
        )
        self.assertTrue(builder.agility_talent_tree)

    def test_cli_and_gui_expose_the_agility_option(self) -> None:
        source = (APP / "alas_offline.py").read_text(encoding="utf-8")
        self.assertIn('"--agility-talents"', source)
        self.assertIn("agility_talent_tree_var", source)
        self.assertIn("agility_talent_tree=args.agility_talents", source)

    def test_gui_agility_option_defaults_to_checked(self) -> None:
        source = (APP / "alas_offline.py").read_text(encoding="utf-8")
        self.assertIn(
            "self.agility_talent_tree_var = "
            "tk.BooleanVar(value=True)",
            source,
        )
        toggle_start = source.index("def on_talent_toggle(self)")
        toggle_end = source.index(
            "def on_talent_panel_toggle(self)",
            toggle_start,
        )
        toggle = source[toggle_start:toggle_end]
        self.assertIn("agility_var.set(True)", toggle)


if __name__ == "__main__":
    unittest.main()
