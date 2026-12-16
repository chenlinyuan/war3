from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


INJECTOR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INJECTOR))

import pick_ids  # noqa: E402


class PickIdsPathTests(unittest.TestCase):
    def test_cross_drive_path_falls_back_to_absolute(self) -> None:
        config = r"H:\ALAS-Offline-Cache\config\wings.py"
        with mock.patch.object(
            pick_ids.os.path,
            "relpath",
            side_effect=ValueError(
                "path is on mount 'H:', start on mount 'G:'"
            ),
        ):
            shown = pick_ids.display_path(config, r"G:\war3\tools")

        self.assertEqual(shown, os.path.abspath(config))

    def test_same_drive_path_stays_relative(self) -> None:
        shown = pick_ids.display_path(
            r"G:\war3\tools\config\wings.py",
            r"G:\war3\tools",
        )

        self.assertEqual(
            shown.replace("/", "\\"),
            "config\\wings.py",
        )

    def test_shop_ids_join_collision_scanning(self) -> None:
        fake_config = SimpleNamespace(
            ABIL={},
            ITEMS={},
            UNITS={},
            BUFFS={},
            HAND={"item": "I103"},
            WEAPONS={},
            SHOP_ITEMS={"stone": "I10F"},
            SHOP_ABIL={"stone": "A1D1"},
            SHOP_UNITS={"planner": "hBF0"},
        )
        with mock.patch.object(pick_ids, "CFG", fake_config):
            groups = pick_ids.our_groups()
        self.assertIn(("SHOP_ITEMS", "stone", "I10F"), groups)
        self.assertIn(("SHOP_ABIL", "stone", "A1D1"), groups)
        self.assertIn(("SHOP_UNITS", "planner", "hBF0"), groups)

    def test_shop_collision_is_rewritten_in_generated_config(
        self,
    ) -> None:
        fake_config = SimpleNamespace(
            ABIL={},
            ITEMS={},
            UNITS={},
            BUFFS={},
            HAND={"item": "I103"},
            WEAPONS={},
            SHOP_ITEMS={"stone": "I10F"},
            SHOP_ABIL={"stone": "A1D1"},
            SHOP_UNITS={"planner": "hBF0"},
        )
        with mock.patch.object(
            pick_ids, "CFG", fake_config
        ), mock.patch.object(
            pick_ids,
            "map_used_ids",
            return_value={"I10F"},
        ), mock.patch.object(
            pick_ids, "write_config"
        ) as write_config, mock.patch.object(
            pick_ids.sys,
            "argv",
            ["pick_ids.py", "example.w3x", "--write"],
        ):
            self.assertEqual(pick_ids.main(), 0)
        mapping = write_config.call_args.args[0]
        self.assertEqual(len(mapping), 1)
        group, key, new_id = mapping[0]
        self.assertEqual((group, key), ("SHOP_ITEMS", "stone"))
        self.assertNotEqual(new_id, "I10F")
        self.assertNotIn(new_id, {"I1FA", "I210", "A1D1", "hBF0"})


if __name__ == "__main__":
    unittest.main()
