from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import campaign_tech_compat as TECH  # noqa: E402


class CampaignTechCompatTests(unittest.TestCase):
    def test_detects_robs_and_aobs_signals(self) -> None:
        self.assertTrue(TECH.data_needs_robs_compat(b"'Robs'"))
        self.assertTrue(TECH.data_needs_robs_compat(b"Aobs"))
        self.assertFalse(TECH.data_needs_robs_compat(b"Rhme"))

    def test_generated_runtime_grants_robs_to_user_players(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            script_dir = TECH.prepare_bundle(Path(temp_name))
            script = (script_dir / "f.j").read_text(encoding="utf-8")
            entry = (script_dir / "m.j").read_text(encoding="utf-8")

        self.assertIn(
            "GetPlayerController(p) == MAP_CONTROL_USER",
            script,
        )
        self.assertIn(
            "GetPlayerSlotState(p) == PLAYER_SLOT_STATE_PLAYING",
            script,
        )
        self.assertIn(
            "SetPlayerTechResearched(p, 'Robs', 1)",
            script,
        )
        self.assertIn(
            "TimerStart(CreateTimer(), 0.10, false, "
            "function ALAS_LegacyTechGrantRobs)",
            script,
        )
        self.assertEqual(entry, "call ALAS_LegacyTechInit()\n")


if __name__ == "__main__":
    unittest.main()
