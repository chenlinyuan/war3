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
    def test_injected_locals_avoid_incompatible_map_globals(self) -> None:
        original = (
            b"globals\n"
            b"    string array x\n"
            b"    location y\n"
            b"    integer e\n"
            b"endglobals\n"
            b"function main takes nothing returns nothing\n"
            b'    set x[0] = "x y e"\n'
            b"    set e = 1\n"
            b"endfunction\n"
        )
        injected = (
            b"function Injected takes real y returns nothing\n"
            b"    local real x\n"
            b"    local effect e = null\n"
            b'    call BJDebugMsg("x y e")\n'
            b"    set x = y\n"
            b"    set e = null\n"
            b"endfunction\n"
        )

        renamed = INJECT.rename_injected_global_shadows(
            original,
            b"",
            injected,
        ).decode("latin-1")

        self.assertIn("takes real ALASLocal1_y", renamed)
        self.assertIn("local real ALASLocal2_x", renamed)
        self.assertIn("local effect ALASLocal3_e", renamed)
        self.assertIn("set ALASLocal2_x = ALASLocal1_y", renamed)
        self.assertIn("set ALASLocal3_e = null", renamed)
        self.assertIn('call BJDebugMsg("x y e")', renamed)
        self.assertNotIn("set x[0]", renamed)

    def test_global_shadow_check_keeps_case_sensitive_jass_names(
        self,
    ) -> None:
        original = (
            b"globals\n"
            b"    boolean P = false\n"
            b"endglobals\n"
            b"function main takes nothing returns nothing\n"
            b"endfunction\n"
        )
        injected = (
            b"function Injected takes unit u returns nothing\n"
            b"    local player p = GetOwningPlayer(u)\n"
            b"    set p = null\n"
            b"endfunction\n"
        )

        unchanged = INJECT.rename_injected_global_shadows(
            original,
            b"",
            injected,
        )

        self.assertEqual(unchanged, injected)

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
