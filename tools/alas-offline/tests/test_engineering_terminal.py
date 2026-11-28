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

import build_engineering_terminal as EET  # noqa: E402


class EngineeringTerminalScriptTests(unittest.TestCase):
    def test_script_patch_preserves_crlf_and_inserts_once(self) -> None:
        source = (
            "globals\r\nendglobals\r\n"
            "function main takes nothing returns nothing\r\n"
            "    call InitGlobals(  )\r\n"
            "    call RunInitializationTriggers(  )\r\n"
            "endfunction\r\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)

        self.assertIn(b"\r\n", patched)
        self.assertEqual(patched.count(b"function EET_Init"), 1)
        self.assertEqual(patched.count(b"call EET_Init()"), 1)
        self.assertIn("additem 卓越工程终端", patched.decode("utf-8"))

    def test_script_patch_rejects_duplicate_module(self) -> None:
        source = b"function EET_Init takes nothing returns nothing\nendfunction\n"
        with self.assertRaisesRegex(RuntimeError, "已经包含"):
            EET.patch_script(source)

    def test_buildable_list_contains_hub_and_all_towers(self) -> None:
        expected = EET.HUB_ID + "," + ",".join(
            EET.NATIVE_TOWER_IDS
        )
        self.assertEqual(EET.BUILDABLE_IDS, expected)

    def test_script_upgrade_replaces_existing_module(self) -> None:
        source = (
            "globals\nendglobals\n"
            + EET.SCRIPT_MODULE
            + "\nfunction main takes nothing returns nothing\n"
            "    call RunInitializationTriggers(  )\n"
            "    call EET_Init()\nendfunction\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)

        self.assertEqual(patched.count(b"function EET_Init"), 1)
        self.assertEqual(patched.count(b"call EET_Init()"), 1)
        self.assertIn(b"SetUnitAcquireRange", patched)
        self.assertNotIn(b"A0HA", patched)
        self.assertNotIn(b"R0EO", patched)
        self.assertNotIn(b"ABILITY_ILF_DAMAGE_TO_TREE", patched)
        self.assertIn(b"UnitSetConstructionProgress", patched)
        self.assertIn(b"EET_ApplyUnitAcquireRange", patched)
        self.assertIn(b"MAP_CONTROL_USER", patched)
        self.assertIn(b"UNIT_WEAPON_BF_ATTACKS_ENABLED", patched)
        self.assertIn(b"EVENT_PLAYER_UNIT_TRAIN_FINISH", patched)
        self.assertIn(b"BlzUnitItemInEquipmentSlot", patched)
        self.assertIn(b"UnitAddAbility(u, 'A0EJ')", patched)
        self.assertEqual(
            patched.count(b"group EET_EQUIP_GROUP = null"),
            1,
        )

    def test_ranged_detection_ignores_unused_hero_secondary_weapon(self) -> None:
        class FakeGame:
            @staticmethod
            def table(_kind: str) -> dict[str, dict[str, object]]:
                return {
                    "Otch": {
                        "valid": "1",
                        "hiddenineditor": "0",
                        "race": "orc",
                        "isbldg": "0",
                        "weapson": "1",
                        "rangen1": "128",
                        "weaptp1": "normal",
                        "rangen2": "500",
                        "weaptp2": "missile",
                        "heroabillist": "AOsh,AOae,AOre,AOws",
                    },
                    "Ofar": {
                        "valid": "1",
                        "hiddenineditor": "0",
                        "race": "orc",
                        "isbldg": "0",
                        "weapson": "1",
                        "rangen1": "600",
                        "weaptp1": "missile",
                        "rangen2": "500",
                        "weaptp2": "missile",
                        "heroabillist": "AOfs,AOsf,AOcl,AOeq",
                    },
                }

        _heroes, ranged, _buildings = EET.select_target_units(
            FakeGame.table("unit")
        )
        self.assertNotIn("Otch", ranged)
        self.assertIn("Ofar", ranged)

    def test_map_unit_table_merges_custom_unit_overrides(self) -> None:
        class FakeGame:
            @staticmethod
            def table(_kind: str) -> dict[str, dict[str, object]]:
                return {
                    "hrif": {
                        "valid": "1",
                        "hiddenineditor": "0",
                        "race": "human",
                        "isbldg": "0",
                        "weapson": "1",
                        "rangen1": "400",
                        "weaptp1": "missile",
                    },
                }

        data = EET.O.build_bytes(
            2,
            [],
            [
                EET.entry(
                    "hrif",
                    "n100",
                    [
                        EET.mod("urac", "human"),
                        EET.mod("uaen", 1, kind=0),
                        EET.mod("ua1r", 550, kind=0),
                        EET.mod("ua1w", "missile"),
                    ],
                )
            ],
            "w3u",
        )
        table = EET.build_map_unit_table(FakeGame(), data)

        self.assertEqual(table["n100"]["_base_id"], "hrif")
        self.assertTrue(table["n100"]["_is_custom"])
        self.assertEqual(table["n100"]["rangen1"], 550)
        self.assertEqual(table["n100"]["weaptp1"], "missile")

    def test_range_refresh_is_limited_to_the_researching_player(self) -> None:
        script = EET.SCRIPT_MODULE
        start = script.index(
            "function EET_OnEngineeringResearch takes nothing returns nothing"
        )
        end = script.index("endfunction", start)
        body = script[start:end]

        self.assertIn(
            "GetOwningPlayer(GetResearchingUnit())",
            body,
        )
        self.assertNotIn("EET_RefreshAllBuildings()", body)
        self.assertNotIn("EET_RefreshAllRangedUnits()", body)
        self.assertIn(
            "GetPlayerController(p) != MAP_CONTROL_USER",
            script,
        )

    def test_worker_overrides_only_change_technology_lists(self) -> None:
        source = (APP_DIR / "build_engineering_terminal.py").read_text(
            encoding="utf-8"
        )
        start = source.index("    for unit_id in workers:")
        end = source.index("    unit_orig = [", start)
        worker_block = source[start:end]

        self.assertIn('"upgr"', worker_block)
        self.assertNotIn('"uabi"', worker_block)
        self.assertNotIn("Ahar", worker_block)
        self.assertNotIn("Ahlh", worker_block)

    def test_worker_detection_requires_active_harvest(self) -> None:
        workers = EET.select_worker_units(
            {
                "hpea": {
                    "race": "human",
                    "isbldg": "0",
                    "abillist": "Ahar,Amil",
                },
                "uaco": {
                    "race": "undead",
                    "isbldg": "0",
                    "abillist": "Aaha,Arst",
                },
                "opeo": {
                    "race": "orc",
                    "isbldg": "0",
                    "abillist": "Ahar,Arep",
                },
            }
        )
        self.assertEqual(workers, ["hpea", "opeo"])

    def test_research_cost_fields_support_native_scaling(self) -> None:
        entry = EET._research_upgrade_entry(
            "R0ZZ",
            "测试科技",
            "测试科技",
            "测试科技",
            10.0,
            EET.BUILDING_TECH_ICON,
            "T",
            (0, 0),
            max_level=9,
            modifier=10.0,
            gold_base=50,
            gold_mod=25,
            lumber_base=30,
            lumber_mod=15,
            time_base=25,
            time_mod=5,
        )
        fields = EET._fields(entry)
        self.assertEqual(fields["gglb"], 50)
        self.assertEqual(fields["gglm"], 25)
        self.assertEqual(fields["glmb"], 30)
        self.assertEqual(fields["glmm"], 15)
        self.assertEqual(fields["gtib"], 25)
        self.assertEqual(fields["gtim"], 5)
        for level in range(1, 10):
            self.assertEqual(
                fields[("gnam", level)],
                "测试科技",
            )
            self.assertEqual(
                fields[("gtp1", level)],
                "测试科技",
            )
            self.assertEqual(fields[("greq", level)], "")
            self.assertEqual(fields[("grqc", level)], 0)

    def test_talent_visibility_patch_hides_selected_nodes(self) -> None:
        source = (
            "function TT_RevealSelectedTalentAbilities takes unit u returns nothing\n"
            "                if abilityId == 'T114' then\n"
            "                    call BlzUnitHideAbility(u, abilityId, true)\n"
            "                    call TT_SyncTalentChildren(u)\n"
            "                else\n"
            "                    call BlzUnitHideAbility(u, abilityId, false)\n"
            "                endif\n"
            "endfunction\n"
        )
        patched = EET.patch_talent_visibility(source)

        self.assertIn("function TT_HideSelectedTalentAbilities", patched)
        self.assertNotIn("TT_RevealSelectedTalentAbilities", patched)
        self.assertNotIn(
            "call BlzUnitHideAbility(u, abilityId, false)",
            patched,
        )
        self.assertIn(
            "call BlzUnitHideAbility(u, abilityId, true)",
            patched,
        )

    def test_stale_custom_towers_are_removed_from_build_list(self) -> None:
        cleaned = EET._clean_managed_upgrades(
            {
                "old": "Otch",
                "new": "Otch",
                "mods": [
                    ["ubui", 3, 0, 0, "B0EJ,B0E2,B0E3,B0E4"],
                    ["upgr", 3, 0, 0, "R0EK,R0EM,Reuv"],
                ],
            }
        )
        fields = EET._fields(cleaned)
        self.assertEqual(fields["ubui"], "")
        self.assertEqual(fields["upgr"], "Reuv")


if __name__ == "__main__":
    unittest.main()
