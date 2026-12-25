from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
FAST = ROOT / "scripts" / "frostmourne" / "f.j"


def function_body(path: Path, name: str) -> str:
    text = path.read_text(encoding="utf-8")
    marker = "function " + name + " takes "
    start = text.index(marker)
    end = text.index("\nendfunction", start)
    return text[start:end + len("\nendfunction")]


class FrostmourneFreezeBehaviorTests(unittest.TestCase):
    def test_ice_stomp_accepts_neutral_passive_targets(self) -> None:
        body = function_body(FAST, "FR_CanAffect")
        self.assertLess(
            body.index("GetPlayerId(GetOwningPlayer(target))"),
            body.index("IsUnitEnemy"),
        )
        self.assertIn("ownerId == PLAYER_NEUTRAL_PASSIVE", body)
        self.assertIn("ownerId == PLAYER_NEUTRAL_AGGRESSIVE", body)
        self.assertNotIn("if not IsUnitType(target, UNIT_TYPE_STRUCTURE)", body)

    def test_freeze_death_behavior_is_not_deferred(self) -> None:
        text = FAST.read_text(encoding="utf-8")
        self.assertNotIn("FR_OnFrozenPreDamage", text)
        self.assertNotIn("fr_freeze_damage_trigger", text)
        self.assertNotIn("BlzSetEventDamage", text)


if __name__ == "__main__":
    unittest.main()
