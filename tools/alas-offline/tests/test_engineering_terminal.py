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
        text = patched.decode("utf-8")
        self.assertNotIn("卓越工程终端测试版", text)
        self.assertNotIn("function EET_OnChat", text)
        self.assertNotIn(
            'TriggerRegisterPlayerChatEvent(t, Player(i), "additem"',
            text,
        )

    def test_script_patch_accepts_compact_initialization_call(self) -> None:
        source = (
            "globals\r\nendglobals\r\n"
            "function main takes nothing returns nothing\r\n"
            "\tcall RunInitializationTriggers()\r\n"
            "endfunction\r\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)
        text = patched.decode("utf-8")

        self.assertEqual(patched.count(b"call EET_Init()"), 1)
        self.assertIn(
            "\tcall RunInitializationTriggers()\r\n\tcall EET_Init()\r\n",
            text,
        )

    def test_script_patch_accepts_inlined_initialization_call(self) -> None:
        source = (
            "globals\r\nendglobals\r\n"
            "function main takes nothing returns nothing\r\n"
            "    call InitCustomTriggers()\r\n"
            "    call ConditionalTriggerExecute(gg_trg_Initialization) // INLINED!!\r\n"
            "endfunction\r\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)
        text = patched.decode("utf-8")

        self.assertEqual(patched.count(b"call EET_Init()"), 1)
        self.assertIn(
            "    call ConditionalTriggerExecute(gg_trg_Initialization) "
            "// INLINED!!\r\n"
            "    call EET_Init()\r\n",
            text,
        )

    def test_script_patch_rejects_duplicate_initialization_calls(self) -> None:
        source = (
            "function main takes nothing returns nothing\n"
            "    call RunInitializationTriggers()\n"
            "    call RunInitializationTriggers(  )\n"
            "endfunction\n"
        ).encode("utf-8")

        with self.assertRaisesRegex(RuntimeError, "初始化锚点数量异常"):
            EET.patch_script(source)

    def test_validation_ignores_legacy_map_script_syntax(self) -> None:
        source = (
            "globals\n"
            "    group yd_NullTempGroup\n"
            "endglobals\n"
            "function broken_legacy_source takes nothing returns nothing\n"
            "    set value =\n"
            "endfunction\n"
            "function main takes nothing returns nothing\n"
            "    call RunInitializationTriggers()\n"
            "endfunction\n"
        ).encode("utf-8")

        EET.validate_script(EET.patch_script(source))

    def test_global_declarations_ignore_commented_endglobals(self) -> None:
        source = (
            "globals\r\n"
            "//globals from YDWEExample:\r\n"
            "constant boolean LIBRARY_YDWEExample=true\r\n"
            "//\r\n"
            "//endglobals from YDWEExample\r\n"
            "//globals from AnotherLibrary:\r\n"
            "constant boolean LIBRARY_AnotherLibrary=true\r\n"
            "//endglobals from AnotherLibrary\r\n"
            "    boolean udg_Test= false\r\n"
            "endglobals\r\n"
            "function main takes nothing returns nothing\r\n"
            "    call RunInitializationTriggers()\r\n"
            "endfunction\r\n"
        ).encode("utf-8")
        patched = EET.patch_script(source).decode("utf-8")

        self.assertIn("//endglobals from YDWEExample\r\n", patched)
        self.assertNotIn("endglobals from YDWEExample\r\n    group", patched)
        group_pos = patched.index("    group EET_EQUIP_GROUP = null")
        timer_pos = patched.index("    timer EET_EQUIP_TIMER = null")
        real_end_pos = patched.index("\r\nendglobals\r\n", timer_pos)
        self.assertLess(group_pos, timer_pos)
        self.assertLess(timer_pos, real_end_pos)

    def test_script_patch_rejects_duplicate_module(self) -> None:
        source = b"function EET_Init takes nothing returns nothing\nendfunction\n"
        with self.assertRaisesRegex(RuntimeError, "已经包含"):
            EET.patch_script(source)

    def test_buildable_list_contains_hub_and_all_towers(self) -> None:
        expected = EET.HUB_ID + "," + ",".join(
            EET.NATIVE_TOWER_IDS
        )
        self.assertEqual(EET.BUILDABLE_IDS, expected)

    def test_hub_footprint_matches_arcane_sanctum_model(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        start = source.index("    hub = entry(")
        end = source.index("    custom_units = []", start)
        hub_block = source[start:end]

        self.assertIn(
            'mod("upat", HUB_PATHING_TEXTURE)',
            hub_block,
        )
        self.assertIn(
            'mod("ucol", HUB_COLLISION_SIZE, kind=O.T_UNREAL)',
            hub_block,
        )
        self.assertNotIn('mod("upar",', hub_block)
        self.assertNotIn('mod("upap",', hub_block)
        self.assertEqual(
            EET.HUB_PATHING_TEXTURE,
            r"PathTextures\12x12Simple.tga",
        )
        self.assertEqual(EET.HUB_COLLISION_SIZE, 144.0)

    def test_attack_speed_technologies_support_twenty_levels(self) -> None:
        self.assertEqual(EET.ATTACK_SPEED_TECH_MAX_LEVEL, 20)
        entry = EET._research_upgrade_entry(
            "R0ZZ",
            "测试攻速",
            "测试攻速",
            "测试攻速",
            0.20,
            EET.UNIT_TECH_ICON,
            "T",
            (0, 0),
            effect_code="rats",
            max_level=EET.ATTACK_SPEED_TECH_MAX_LEVEL,
            modifier=0.20,
        )
        fields = EET._fields(entry)

        self.assertEqual(fields["glvl"], 20)
        self.assertEqual(fields[("gnam", 20)], "测试攻速")
        self.assertEqual(fields[("gtp1", 20)], "测试攻速")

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

    def test_w3t_v1_is_preserved_when_merging_fresh_objects(self) -> None:
        source = EET.encode_object_data(
            1,
            [],
            [
                EET.entry(
                    "ratc",
                    "A001",
                    [EET.mod("unam", "旧物品")],
                )
            ],
            "w3t",
        )
        fresh = EET.encode_object_data(
            2,
            [],
            [EET.entry("ratc", "A002", [EET.mod("unam", "新物品")])],
            "w3t",
        )

        merged = EET.merge_or_replace_object_files(
            {"w3t": source},
            {"war3map.w3t": fresh},
        )["war3map.w3t"]
        version, _original, custom = EET.parse_object_data(merged, "w3t")

        self.assertEqual(version, 1)
        self.assertEqual(
            {str(row["new"]) for row in custom},
            {"A001", "A002"},
        )

    def test_original_records_with_null_new_ids_are_not_collapsed(
        self,
    ) -> None:
        source = [
            {
                "old": "uslh",
                "new": "\0\0\0\0",
                "mods": [["upoi", 0, 0, 0, 1]],
            },
            {
                "old": "usep",
                "new": "\0\0\0\0",
                "mods": [["upoi", 0, 0, 0, 1]],
            },
        ]
        fresh = [
            {
                "old": "hpea",
                "new": "\0\0\0\0",
                "mods": [["upgr", 3, 0, 0, "R0EK,R0EM"]],
            }
        ]

        merged = EET._merge_record_sets(source, fresh)
        by_old = {str(row["old"]): row for row in merged}

        self.assertEqual(set(by_old), {"uslh", "usep", "hpea"})
        self.assertEqual(by_old["uslh"]["mods"][0][4], 1)
        self.assertEqual(by_old["usep"]["mods"][0][4], 1)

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
