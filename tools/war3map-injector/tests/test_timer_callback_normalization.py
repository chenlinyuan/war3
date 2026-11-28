from __future__ import annotations

import sys
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import inject_script_manual as INJECT  # noqa: E402


class TimerCallbackNormalizationTests(unittest.TestCase):
    def test_ydwe_polled_wait_gets_a_named_noop_callback(self) -> None:
        source = "call TimerStart(t, duration, false, null)"

        result = INJECT.normalize_timer_callbacks(source)

        self.assertEqual(
            result,
            "call TimerStart(t, duration, false, function DoNothing)",
        )

    def test_non_null_timer_callbacks_are_unchanged(self) -> None:
        source = "call TimerStart(t, 1.0, false, function Example)"

        self.assertEqual(INJECT.normalize_timer_callbacks(source), source)

    def test_legacy_bj_inventory_loops_are_clamped_to_six_slots(
        self,
    ) -> None:
        source = "exitwhen index >= bj_MAX_INVENTORY"

        result = INJECT.normalize_inventory_limits(source)

        self.assertEqual(result, "exitwhen index >= 6")

    def test_literal_ten_slot_inventory_loops_are_clamped(self) -> None:
        source = (
            "function ItemLoop takes nothing returns nothing\n"
            "    set bj_forLoopBIndex=1\n"
            "    set bj_forLoopBIndexEnd=10\n"
            "    call UnitItemInSlotBJ(udg_hero,bj_forLoopBIndex)\n"
            "endfunction\n"
        )

        result = INJECT.normalize_inventory_limits(source)

        self.assertIn("set bj_forLoopBIndexEnd=6", result)

    def test_unrelated_ten_iteration_loop_is_preserved(self) -> None:
        source = (
            "function WaveLoop takes nothing returns nothing\n"
            "    set bj_forLoopBIndexEnd=10\n"
            "endfunction\n"
        )

        self.assertEqual(INJECT.normalize_inventory_limits(source), source)


if __name__ == "__main__":
    unittest.main()
