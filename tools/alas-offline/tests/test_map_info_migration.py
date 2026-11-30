from __future__ import annotations

import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path[:0] = [str(APP_DIR), str(INJECTOR), str(DOCTOR)]

import apply_reforged_migration as MIGRATION  # noqa: E402
from doctor.data import w3i  # noqa: E402


def _minimal_map_info() -> dict[str, object]:
    return {
        "version": 25,
        "saves": 0,
        "editor_version": 6059,
        "name": b"TRIGSTR_001",
        "author": b"TRIGSTR_002",
        "description": b"TRIGSTR_003",
        "players_recommended": b"TRIGSTR_004",
        "camera_bounds": [-1.0] * 8,
        "camera_complements": [0, 0, 0, 0],
        "width": 64,
        "height": 64,
        "flags": 0,
        "tileset": b"Z",
        "loading_bg": 0,
        "loading_model": b"",
        "loading_text": b"",
        "loading_title": b"",
        "loading_subtitle": b"",
        "game_data_set": 0,
        "prologue_model": b"",
        "prologue_text": b"",
        "prologue_title": b"",
        "prologue_subtitle": b"",
        "fog_type": 0,
        "fog_start": 0.0,
        "fog_end": 0.0,
        "fog_density": 0.0,
        "fog_color": b"\0\0\0\0",
        "weather": b"\0\0\0\0",
        "sound_env": b"",
        "light_env": b"\0",
        "water_tint": b"\xff\xff\xff\xff",
        "player_hud": False,
        "players": [
            {
                "number": 0,
                "type": 1,
                "race": 2,
                "fixed_start": 0,
                "name": b"TRIGSTR_005",
                "x": 0.0,
                "y": 0.0,
                "ally_low": 0,
                "ally_high": 0,
            }
        ],
        "forces": [
            {
                "flags": 0,
                "mask": 1,
                "name": b"TRIGSTR_006",
            }
        ],
        "upgrades": [],
        "techs": [],
        "random_unit_groups": [],
        "random_item_tables": [],
    }


class DamagedMapInfoMigrationTest(unittest.TestCase):
    def test_repairs_tail_ff_and_migrates_to_reforged_data(self) -> None:
        valid = w3i.write(_minimal_map_info())
        damaged = valid[:-16] + b"\xff"
        parsed, deviations = w3i.parse_tolerant(damaged)
        self.assertIn("tail_ff", deviations)
        self.assertEqual(len(parsed["players"]), 1)
        self.assertEqual(len(parsed["forces"]), 1)

        updated, status = MIGRATION.migrated_map_info(
            damaged,
            "Sunken City v1.8.5.w3x",
        )
        checked = w3i.parse(updated)

        self.assertEqual(checked["version"], 31)
        self.assertEqual(checked["game_data_set"], 2)
        self.assertEqual(checked["game_data_version"], 2)
        self.assertEqual(len(checked["players"]), 1)
        self.assertEqual(len(checked["forces"]), 1)
        self.assertEqual(
            checked["upgrades"],
            [],
        )
        self.assertIn("repaired tail_ff", status)


if __name__ == "__main__":
    unittest.main()
