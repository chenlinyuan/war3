# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(INJECTOR))

import campaign_plugins  # noqa: E402
from campaign_plugins.lordaeron_bandits.patch import patch, verify  # noqa: E402


SOURCE_SHA = (
    "b1f9338e3d24d7c68d7e0da9260f86f887"
    "d6ce614b2f935da877c805650cda4a"
)
PROFILE = "lordaeron-bandits"
CHAPTER = "Part 8.w3x"
CHAPTERS = (
    "Part 1.w3x",
    "Part 2.w3x",
    "Part 3.w3x",
    "Part 4.w3x",
    "Part 5.w3x",
    "Part 6.w3x",
    "Part 7.w3x",
    "Part 8.w3x",
    "Part 9.w3x",
    "Part 10.w3x",
    "Part 11.w3x",
    "Part 12.w3x",
    "Test.w3x",
)


def _source_script() -> str:
    return (
        "function InitTrig_Initialization_Quest takes nothing returns nothing\n"
        "    set gg_trg_Initialization_Quest = CreateTrigger(  )\n"
        "    call TriggerAddAction( gg_trg_Initialization_Quest,"
        " function Trig_Initialization_Quest_Actions )\n"
        "endfunction\n"
        "\n"
        "function Trig_Act_2_Start_Actions takes nothing returns nothing\n"
        "    call TriggerSleepAction( 1.00 )\n"
        "    call DoNothing()\n"
        "endfunction\n"
    )


class LordaeronBanditsPluginTest(unittest.TestCase):
    def test_manifest_is_discovered_by_sha_and_identity(self) -> None:
        by_source = campaign_plugins.for_source(SOURCE_SHA)
        self.assertIsNotNone(by_source)
        assert by_source is not None
        self.assertEqual(by_source.name, PROFILE)
        self.assertEqual(by_source.title, "洛丹伦之匪")
        self.assertEqual(by_source.chapters, CHAPTERS)
        by_identity = campaign_plugins.for_identity("洛丹伦之匪", CHAPTERS)
        self.assertIs(by_identity, by_source)

    def test_patch_stops_old_order_and_registers_recovery(self) -> None:
        output, stats = patch(_source_script(), CHAPTER)
        self.assertEqual(stats["campaign_patch_count"], 2)
        self.assertIn(
            "call DisableTrigger(gg_trg_Darley_Def_3) "
            "// LDB: stop the early Darley order before the Act 2 transition",
            output,
        )
        self.assertIn(
            'call TriggerRegisterPlayerChatEvent(t, Player(0), "skip8", true)',
            output,
        )
        self.assertIn(
            "call LDB_RegisterSkipGardenGap()\nendfunction",
            output,
        )
        self.assertEqual(verify(output, stats), [])

    def test_patch_is_noop_for_other_chapters(self) -> None:
        source = _source_script()
        output, stats = patch(source, "Part 7.w3x")
        self.assertEqual(output, source)
        self.assertEqual(stats["campaign_patch_count"], 0)
        self.assertEqual(verify(output, stats), [])

    def test_verifier_detects_missing_fix(self) -> None:
        stats = {
            "campaign_patch_chapter": "part 8.w3x",
        }
        problems = verify(_source_script(), stats)
        self.assertIn("stale-darley-order-not-disabled", problems)
        self.assertTrue(
            any("skip8" in problem for problem in problems)
        )


if __name__ == "__main__":
    unittest.main()
