# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(INJECTOR))

import _campaign_patch_registry as REGISTRY  # noqa: E402
import _patch_backpack_switch as SWITCH  # noqa: E402
import campaign_plugins  # noqa: E402


SOURCE_SHA = (
    "a15dc7fd3efb4caea7deb4fb67ad7e0c"
    "b39dab3803cf03e8a7b33a8c88e088b7"
)


class SalahaerChroniclesManifestTest(unittest.TestCase):
    def test_manifest_is_independently_discovered(self) -> None:
        plugin = campaign_plugins.for_source(SOURCE_SHA)

        self.assertIsNotNone(plugin)
        assert plugin is not None
        self.assertEqual(plugin.name, "salahaer-chronicles")
        self.assertEqual(plugin.title, "alas 萨拉海尔编年史第一卷")
        self.assertEqual(len(plugin.chapters), 25)
        self.assertIs(
            campaign_plugins.for_identity(
                plugin.title,
                plugin.chapters,
            ),
            plugin,
        )
        self.assertEqual(
            REGISTRY.backpack_switch_ids("salahaer-chronicles"),
            {"A6BW"},
        )
        self.assertEqual(plugin.backpack_switch["source"], "切换背包")

    def test_authored_switch_script_and_calls_are_removed(self) -> None:
        text = (
            "function SwitchConditions takes nothing returns boolean\n"
            "    return GetSpellAbilityId() == 'A6BW'\n"
            "endfunction\n"
            "function RemoveSwitch takes nothing returns nothing\n"
            "    call UnitRemoveAbility(udg_hero, 'A6BW')\n"
            "    call SetPlayerAbilityAvailable(Player(5), 'A6BW', false)\n"
            "endfunction\n"
        )

        patched, records = SWITCH.patch_script(text, {"A6BW"})

        self.assertNotIn("GetSpellAbilityId() == 'A6BW'", patched)
        self.assertNotIn("UnitRemoveAbility(udg_hero, 'A6BW')", patched)
        self.assertNotIn(
            "SetPlayerAbilityAvailable(Player(5), 'A6BW', false)",
            patched,
        )
        self.assertEqual(SWITCH.verify_script(patched, {"A6BW"}), [])
        self.assertTrue(
            any(
                record["rule"] == "backpack-switch-trigger-condition"
                for record in records
            )
        )


if __name__ == "__main__":
    unittest.main()
