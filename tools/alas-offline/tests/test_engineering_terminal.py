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
    def test_map_title_resolver_uses_authored_title_with_alas_prefix(self) -> None:
        wts = b"STRING 10\n{\nLost Temple LV\n}\n"
        self.assertEqual(
            EET.alas_prefixed_title(
                EET.resolve_map_title({"name": b"TRIGSTR_010"}, wts),
                "",
            ),
            "alas Lost Temple LV",
        )
        self.assertEqual(
            EET.alas_prefixed_title("alas Existing", "fallback"),
            "alas Existing",
        )
        self.assertEqual(
            EET.alas_prefixed_title(
                EET.resolve_map_title(
                    {"name": b"TRIGSTR_001"},
                    b"",
                    "Round Village",
                ),
                "fallback",
            ),
            "alas Round Village",
        )

    def test_official_protected_wts_resolves_map_title(self) -> None:
        fixture = Path(
            r"H:\Games\War3\Maps\FrozenThrone\(9)RoundVillage.w3x"
        )
        if not fixture.is_file():
            self.skipTest("protected official map fixture is missing")
        wts = EET.read_map_wts(fixture)
        self.assertIn(b"Round Village", wts)
        self.assertEqual(
            EET.resolve_map_title(
                {"name": b"TRIGSTR_001"},
                wts,
                "fallback",
            ),
            "Round Village",
        )

    def test_map_title_resolver_prefers_zhcn_localized_wts(self) -> None:
        base_wts = (
            "STRING 10\n"
            "{\n"
            "Twilight Ruins LV\n"
            "}\n"
        ).encode("utf-8-sig")
        localized_wts = (
            "STRING 10\n"
            "{\n"
            "暮光废墟 - 天梯版\n"
            "}\n"
        ).encode("utf-8")
        self.assertEqual(
            EET.resolve_map_title(
                {"name": b"TRIGSTR_010"},
                (localized_wts, base_wts),
                "fallback",
            ),
            "暮光废墟 - 天梯版",
        )
        missing_title_wts = b"STRING 99\n{\nOther title\n}\n"
        self.assertEqual(
            EET.resolve_map_title(
                {"name": b"TRIGSTR_010"},
                (missing_title_wts, base_wts),
                "fallback",
            ),
            "Twilight Ruins LV",
        )

    def test_reforged_map_reads_zhcn_localized_title(self) -> None:
        fixture = Path(
            r"C:\Users\Administrator\Documents\Warcraft III\Maps"
            r"\Download\Season9\(8)TwilightRuins_S2.w3x"
        )
        if not fixture.is_file():
            self.skipTest("localized Reforged map fixture is missing")
        layers = EET.read_map_wts_layers(fixture)
        self.assertGreaterEqual(len(layers), 2)
        self.assertEqual(
            EET.resolve_map_title(
                {"name": b"TRIGSTR_010"},
                layers,
                "fallback",
            ),
            "暮光废墟 - 天梯版",
        )

    def test_build_map_applies_display_title_to_hm3w(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        build_map_body = source[source.index("def build_map("):]
        self.assertIn(
            "NAMES.patch_hm3w(\n            output,\n            display_title,",
            build_map_body,
        )

    def test_map_script_detection_supports_lua_and_jass(self) -> None:
        class FakeArchive:
            def __init__(self, files: dict[str, bytes]) -> None:
                self.files = files

            def read_file(self, internal: str) -> bytes | None:
                return self.files.get(internal)

        jass_internal, jass, jass_type = EET.read_map_script(
            FakeArchive({"war3map.j": b"jass"})
        )
        self.assertEqual((jass_internal, jass, jass_type), (
            "war3map.j",
            b"jass",
            "jass",
        ))

        lua_internal, lua, lua_type = EET.read_map_script(
            FakeArchive({"war3map.lua": b"lua"})
        )
        self.assertEqual((lua_internal, lua, lua_type), (
            "war3map.lua",
            b"lua",
            "lua",
        ))

        with self.assertRaisesRegex(RuntimeError, "同时包含"):
            EET.read_map_script(
                FakeArchive({
                    "war3map.j": b"jass",
                    "war3map.lua": b"lua",
                })
            )

    def test_lua_script_patch_injects_runtime_once(self) -> None:
        source = (
            "function main()\n"
            "end\n"
        ).encode("utf-8")
        patched = EET.patch_lua_script(source)
        text = patched.decode("utf-8")

        EET.validate_lua_script(patched)
        self.assertEqual(text.count(EET.LUA_MODULE_START), 1)
        self.assertEqual(text.count(EET.LUA_MODULE_END), 1)
        self.assertEqual(text.count("function EEB_RobotInit()"), 1)
        self.assertEqual(text.count("function EET_FireLogInit()"), 1)
        self.assertEqual(text.count("    EEB_RobotInit()"), 1)
        self.assertEqual(text.count("    EET_FireLogInit()"), 1)

    def test_runtime_debug_logs_are_opt_in(self) -> None:
        source = (
            "globals\nendglobals\n"
            "function main takes nothing returns nothing\n"
            "    call RunInitializationTriggers()\n"
            "endfunction\n"
        ).encode("utf-8")
        clean = EET.patch_script(source)
        logged = EET.patch_script(source, debug_logging=True)

        EET.validate_script(clean)
        EET.validate_script(logged, debug_logging=True)
        clean_text = clean.decode("utf-8")
        logged_text = logged.decode("utf-8")
        for marker in (
            "EEB_OvertimeClock",
            "EEB_OvertimeLog",
            "EEB_OvertimeTrace",
            "EEB_OvertimeCheckpoint",
            "PreloadGenEnd",
            "ALAS-OvertimeLog.txt",
            "ALAS-EngineeringSummonLog.txt",
        ):
            self.assertNotIn(marker, clean_text)
        for marker in (
            "function EEB_OvertimeLogFlush",
            "function EEB_OvertimeCheckpoint",
            'PreloadGenEnd("ALAS-OvertimeLog.txt")',
            'PreloadGenEnd("ALAS-EngineeringSummonLog.txt")',
        ):
            self.assertIn(marker, logged_text)
        self.assertIn(
            "function EEB_ProcessRobotSummon",
            clean_text,
        )
        self.assertIn(
            "call EEB_OvertimeApply(u)",
            clean_text,
        )
        self.assertIn(
            "TimerStart(EEB_RobotSummonTimer, 0.05, false, "
            "function EEB_FinishRobotSummon)",
            clean_text,
        )

        lua_source = b"function main()\nend\n"
        clean_lua = EET.patch_lua_script(lua_source)
        logged_lua = EET.patch_lua_script(
            lua_source,
            debug_logging=True,
        )
        EET.validate_lua_script(clean_lua)
        EET.validate_lua_script(
            logged_lua,
            debug_logging=True,
        )
        self.assertNotIn(
            b"ALAS-EngineeringSummonLog",
            clean_lua,
        )
        self.assertIn(
            b"ALAS-EngineeringSummonLog",
            logged_lua,
        )

    def test_lua_script_patch_replaces_existing_module(self) -> None:
        source = b"function main()\nend\n"
        patched_once = EET.patch_lua_script(source)
        patched_twice = EET.patch_lua_script(patched_once)

        self.assertEqual(patched_once, patched_twice)
        EET.validate_lua_script(patched_twice)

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
        self.assertEqual(patched.count(b"function EEB_RobotInit"), 1)
        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)
        self.assertEqual(patched.count(b"function EET_FireLogInit"), 1)
        self.assertEqual(patched.count(b"call EET_FireLogInit()"), 1)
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

        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)
        self.assertEqual(patched.count(b"call EET_FireLogInit()"), 1)
        self.assertIn(
            "\tcall RunInitializationTriggers()\r\n"
            "\tcall EEB_RobotInit()\r\n",
            text,
        )
        self.assertIn(
            "\tcall EEB_RobotInit()\r\n"
            "\tcall EET_FireLogInit()\r\n",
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

        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)
        self.assertEqual(patched.count(b"call EET_FireLogInit()"), 1)
        self.assertIn(
            "    call ConditionalTriggerExecute(gg_trg_Initialization) "
            "// INLINED!!\r\n"
            "    call EEB_RobotInit()\r\n",
            text,
        )
        self.assertIn(
            "    call EEB_RobotInit()\r\n"
            "    call EET_FireLogInit()\r\n",
            text,
        )

    def test_script_patch_accepts_generated_inlined_initialization_call(
        self,
    ) -> None:
        source = (
            "globals\r\nendglobals\r\n"
            "function main takes nothing returns nothing\r\n"
            "    call InitGlobals()\r\n"
            "    call InitCustomTriggers()\r\n"
            "    call ConditionalTriggerExecute("
            "gg_trg________________u) // INLINED!!\r\n"
            "endfunction\r\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)
        text = patched.decode("utf-8")

        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)
        self.assertEqual(patched.count(b"call EET_FireLogInit()"), 1)
        self.assertIn(
            "    call ConditionalTriggerExecute("
            "gg_trg________________u) // INLINED!!\r\n"
            "    call EEB_RobotInit()\r\n",
            text,
        )
        self.assertIn(
            "    call EEB_RobotInit()\r\n"
            "    call EET_FireLogInit()\r\n",
            text,
        )

    def test_script_patch_accepts_init_custom_triggers_only(
        self,
    ) -> None:
        source = (
            "globals\r\nendglobals\r\n"
            "function main takes nothing returns nothing\r\n"
            "    call InitGlobals()\r\n"
            "    call InitCustomTriggers()\r\n"
            "endfunction\r\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)
        text = patched.decode("utf-8")

        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)
        self.assertEqual(patched.count(b"call EET_FireLogInit()"), 1)
        self.assertIn(
            "    call InitCustomTriggers()\r\n"
            "    call EEB_RobotInit()\r\n"
            "    call EET_FireLogInit()\r\n",
            text,
        )

    def test_script_patch_accepts_terminal_custom_start_call(
        self,
    ) -> None:
        source = (
            "globals\r\nendglobals\r\n"
            "function main takes nothing returns nothing\r\n"
            "    call InitBlizzard()\r\n"
            "    call JF_SubStart()\r\n"
            "endfunction\r\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)
        text = patched.decode("utf-8")

        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)
        self.assertEqual(patched.count(b"call EET_FireLogInit()"), 1)
        self.assertIn(
            "    call JF_SubStart()\r\n"
            "    call EEB_RobotInit()\r\n"
            "    call EET_FireLogInit()\r\n",
            text,
        )

    def test_script_patch_rejects_unrecognized_terminal_call(self) -> None:
        source = (
            "globals\nendglobals\n"
            "function main takes nothing returns nothing\n"
            "    call InitBlizzard()\n"
            "    call ShowInterface(false, 0.0)\n"
            "endfunction\n"
        ).encode("utf-8")

        with self.assertRaisesRegex(
            RuntimeError,
            "初始化锚点数量异常",
        ):
            EET.patch_script(source)

    def test_script_patch_preserves_unrelated_preload_generation(
        self,
    ) -> None:
        source = (
            "globals\nendglobals\n"
            "function SaveChapterLog takes nothing returns nothing\n"
            '    call PreloadGenEnd("Logs\\\\JFch1.txt")\n'
            "endfunction\n"
            "function main takes nothing returns nothing\n"
            "    call RunInitializationTriggers()\n"
            "endfunction\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)

        EET.validate_script(patched)
        self.assertEqual(
            patched.count(
                b'call PreloadGenEnd("Logs\\\\JFch1.txt")'
            ),
            1,
        )

    def test_script_patch_rejects_multiple_generated_initialization_calls(
        self,
    ) -> None:
        source = (
            "globals\nendglobals\n"
            "function main takes nothing returns nothing\n"
            "    call ConditionalTriggerExecute(gg_trg________________u)\n"
            "    call ConditionalTriggerExecute(gg_trg____________________003)\n"
            "endfunction\n"
        ).encode("utf-8")

        with self.assertRaisesRegex(RuntimeError, "初始化锚点数量异常"):
            EET.patch_script(source)

    def test_script_patch_preserves_cr_only_legacy_line_endings(self) -> None:
        source = (
            "globals\rendglobals\r"
            "function main takes nothing returns nothing\r"
            "    call InitCustomTriggers()\r"
            "    call ConditionalTriggerExecute("
            "gg_trg________________u) // INLINED!!\r"
            "endfunction\r"
        ).encode("utf-8")
        patched = EET.patch_script(source)

        self.assertNotIn(b"\n", patched)
        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)
        self.assertEqual(patched.count(b"call EET_FireLogInit()"), 1)
        self.assertIn(
            b"    call ConditionalTriggerExecute("
            b"gg_trg________________u) // INLINED!!\r"
            b"    call EEB_RobotInit()\r",
            patched,
        )

    def test_script_patch_rejects_duplicate_initialization_calls(self) -> None:
        source = (
            "globals\nendglobals\n"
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

    def test_legacy_equipment_globals_are_removed(self) -> None:
        source = (
            "globals\r\n"
            "    group EET_EQUIP_GROUP = null\r\n"
            "    timer EET_EQUIP_TIMER = null\r\n"
            "    boolean udg_Test = false\r\n"
            "endglobals\r\n"
            "function main takes nothing returns nothing\r\n"
            "    call RunInitializationTriggers()\r\n"
            "endfunction\r\n"
        ).encode("utf-8")
        patched = EET.patch_script(source).decode("utf-8")

        self.assertNotIn("EET_EQUIP_GROUP", patched)
        self.assertNotIn("EET_EQUIP_TIMER", patched)
        self.assertIn("boolean udg_Test = false", patched)

    def test_script_patch_replaces_robot_module_once(self) -> None:
        source = (
            "globals\nendglobals\n"
            "// ==== ENGINEERING ROBOT SINGLETON START ====\n"
            "function EEB_RobotInit takes nothing returns nothing\n"
            "endfunction\n"
            "// ==== ENGINEERING ROBOT SINGLETON END ====\n"
            "function main takes nothing returns nothing\n"
            "    call RunInitializationTriggers()\n"
            "    call EEB_RobotInit()\n"
            "endfunction\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)

        self.assertEqual(
            patched.count(b"// ==== ENGINEERING ROBOT SINGLETON START ===="),
            1,
        )
        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)

    def test_buildable_list_contains_engineering_and_strategic_buildings(
        self,
    ) -> None:
        expected = ",".join(
            (EET.HUB_ID,)
            + tuple(row[0] for row in EET.TOWER_DEFINITIONS)
            + (EET.GOLD_MINE_SITE_ID, EET.POWER_FOUNTAIN_SITE_ID)
        )
        self.assertEqual(EET.BUILDABLE_IDS, expected)

    def test_test_build_ability_uses_native_build_command(self) -> None:
        ability = EET.entry(
            "ANbu",
            EET.TEST_BUILD_ABILITY_ID,
            [
                EET.mod("aite", 0, kind=0),
                EET.mod("aord", "build"),
            ],
        )
        fields = EET._fields(ability)

        self.assertEqual(ability["old"], "ANbu")
        self.assertEqual(fields["aite"], 0)
        self.assertEqual(fields["aord"], "build")

    def test_test_build_exposes_only_the_five_selected_towers(self) -> None:
        expected = [
            ("hB0A", "negm", "天怒塔"),
            ("hB0B", "negf", "地怒塔"),
            ("hB07", "ndt1", "冰霜塔"),
            ("hB08", "nft1", "火焰塔"),
            ("hB09", "ntt1", "死亡塔"),
        ]
        actual = [
            (row[0], row[1], row[2])
            for row in EET.TOWER_DEFINITIONS
        ]

        self.assertEqual(actual, expected)
        self.assertEqual(len({row[0] for row in expected}), 5)
        self.assertEqual(len({row[1] for row in expected}), 5)
        self.assertEqual(len({row[4] for row in EET.TOWER_DEFINITIONS}), 5)
        self.assertEqual(len({row[5] for row in EET.TOWER_DEFINITIONS}), 5)
        self.assertTrue(all(len(row[0]) == 4 for row in expected))
        self.assertEqual(
            {
                row[0]: (row[4], row[5])
                for row in EET.TOWER_DEFINITIONS
            },
            {
                "hB0A": ("A", (1, 0)),
                "hB0B": ("G", (2, 0)),
                "hB07": ("F", (0, 1)),
                "hB08": ("R", (1, 1)),
                "hB09": ("D", (2, 1)),
            },
        )

    def test_towers_only_keep_standard_blocked_placement_check(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        start = source.index("        tower_mods = [")
        end = source.index("    range_gold_base", start)
        tower_block = source[start:end]

        self.assertIn('mod("upar", "")', tower_block)
        self.assertIn(
            'mod("upap", TOWER_PREVENT_PLACEMENT)',
            tower_block,
        )
        self.assertIn('mod("uupt", next_id)', tower_block)

    def test_frost_and_fire_towers_use_native_attack_effects(self) -> None:
        self.assertEqual(
            EET.TOWER_EXTRA_ABILITIES[EET.FROST_TOWER_ID],
            ("Afra",),
        )
        self.assertEqual(
            EET.TOWER_EXTRA_ABILITIES[EET.FIRE_TOWER_ID],
            (EET.INCINERATE_MARKER_ABILITY_ID,),
        )
        self.assertEqual(
            EET.TOWER_EXTRA_ABILITIES[EET.DEATH_TOWER_ID],
            (
                EET.DEATH_TOWER_DETECTION_ABILITY_ID,
                EET.FIRE_BURN_ABILITY_ID,
            ),
        )
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'entry(\n        FIRE_BURN_BASE_ID,\n        FIRE_BURN_ABILITY_ID,',
            source,
        )
        self.assertIn(
            'mod("amcs", 0, kind=O.T_INT, level=1)',
            source,
        )
        self.assertIn('mod("anam", "火焰攻击")', source)
        self.assertIn('mod("atp1", "火焰攻击", level=1)', source)
        self.assertIn('mod("aord", FIRE_BURN_ORDER)', source)
        self.assertIn('mod("aart", FIRE_BURN_ICON)', source)
        self.assertIn(
            'mod("Nba1", 2.0, kind=O.T_UNREAL, level=1, column=1)',
            source,
        )
        self.assertIn(
            'mod("Nba2", 1, kind=O.T_INT, level=1, column=2)',
            source,
        )
        self.assertIn(
            'mod("Nba3", 80.0, kind=O.T_UNREAL, level=1, column=3)',
            source,
        )
        self.assertIn(
            'mod("Osf2", 1, kind=O.T_INT, level=1, column=2)',
            source,
        )

    def test_sky_and_earth_use_hidden_native_weapon_splash(self) -> None:
        self.assertNotIn("hB0A", EET.TOWER_EXTRA_ABILITIES)
        self.assertNotIn("hB0B", EET.TOWER_EXTRA_ABILITIES)
        self.assertEqual(
            EET.SKY_TOWER_SPLASH_WEAPON_TYPE,
            "msplash",
        )
        self.assertEqual(
            EET.SKY_TOWER_SPLASH_TARGETS,
            "air,enemy,neutral",
        )
        self.assertEqual(
            EET.EARTH_TOWER_SPLASH_WEAPON_TYPE,
            "msplash",
        )
        self.assertEqual(
            EET.EARTH_TOWER_SPLASH_TARGETS,
            "ground,structure,debris,tree,wall,enemy,neutral,ward",
        )
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'mod("ua1w", SKY_TOWER_SPLASH_WEAPON_TYPE)',
            source,
        )
        self.assertIn(
            'mod("ua1w", EARTH_TOWER_SPLASH_WEAPON_TYPE)',
            source,
        )

    def test_earth_tower_can_attack_trees(self) -> None:
        self.assertEqual(
            EET.EARTH_TOWER_WEAPON_TARGETS,
            "ground,tree,structure,item,ward",
        )
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'mod("ua1g", EARTH_TOWER_WEAPON_TARGETS)',
            source,
        )
        self.assertIn(
            'raise RuntimeError("earth tower cannot target trees")',
            source,
        )
        self.assertIn(
            'raise RuntimeError(level_id + " should not target trees")',
            source,
        )

    def test_hub_selection_and_research_buttons_are_fixed(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")

        self.assertEqual(EET.HUB_ID, "hB0E")
        self.assertEqual(EET.HUB_BASE_ID, "hars")
        self.assertIn('mod("usca", 1.0, kind=O.T_REAL)', source)
        self.assertIn('mod("ussc", 3.75, kind=O.T_REAL)', source)
        self.assertIn('mod("uslz", 0.0, kind=O.T_REAL)', source)
        self.assertIn('mod("uimz", 160.0, kind=O.T_UNREAL)', source)
        self.assertIn('mod("ushb", "ShadowArcaneSanctum")', source)
        self.assertIn('mod("ubpy", 0, kind=O.T_INT)', source)
        self.assertIn('"R",\n        (1, 1),', source)
        self.assertIn('"F",\n        (2, 1),', source)

    def test_robot_owns_native_build_and_frenzy_abilities(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")

        self.assertIn('ROBOT_UNIT_ID = "hB0D"', source)
        self.assertIn('ROBOT_BASE_ID = "ncg1"', source)
        self.assertIn(
            'f"{ROBOT_HARVEST_ABILITY_ID},"\n'
            '                f"{TEST_BUILD_ABILITY_ID},'
            '{ROBOT_FRENZY_ABILITY_ID},"',
            source,
        )
        self.assertIn(f'f"{{ROBOT_REPAIR_ABILITY_ID}}"', source)
        self.assertIn('ROBOT_HARVEST_ABILITY_ID = "A1B8"', source)
        self.assertIn(
            'EXCELLENT_ROBOT_HARVEST_ABILITY_ID = "A1CC"',
            source,
        )
        self.assertIn('ROBOT_HARVEST_BASE_ID = "Ahar"', source)
        self.assertIn('mod("ucol", 16.0, kind=O.T_UNREAL)', source)
        self.assertIn('mod("ubui", BUILDABLE_IDS)', source)
        self.assertIn('ROBOT_REPAIR_ABILITY_ID = "A1B5"', source)
        self.assertIn('ROBOT_REPAIR_BASE_ID = "Ahrp"', source)
        self.assertIn('ROBOT_SUMMON_BUFF_ID = "B64F"', source)
        self.assertIn('mod("areq", "")', source)
        self.assertIn("mod(\"arqa\", 0, kind=O.T_INT)", source)
        self.assertIn("EEB_IsExcellentRobotType", source)
        self.assertIn("if abilityId == 'A1BA' then", source)
        self.assertIn('mod("abuf", ROBOT_SUMMON_BUFF_ID, level=1)', source)
        self.assertIn('mod("fnam", "工程机器人")', source)
        self.assertIn('mod("aart", ROBOT_ICON)', source)
        self.assertIn('mod("arar", ROBOT_ICON)', source)
        self.assertNotIn("for unit_id in heroes:", source)
        self.assertNotIn("for unit_id in ranged:", source)
        self.assertNotIn("for unit_id in workers:", source)

    def test_strategic_build_buttons_use_free_command_card_slots(self) -> None:
        self.assertEqual(
            EET.STRATEGIC_BUILD_BUTTONS,
            (
                ("hB0H", (0, 2), "J"),
                ("hB0I", (1, 2), "W"),
            ),
        )
        self.assertEqual(EET.GOLD_MINE_SITE_ID, "hB0H")
        self.assertEqual(EET.POWER_FOUNTAIN_UNIT_ID, "nfnp")
        self.assertEqual(EET.POWER_FOUNTAIN_SITE_ID, "hB0I")
        self.assertEqual(
            EET.POWER_FOUNTAIN_COMPLETION_ABILITY_IDS,
            ("ACnr", "ANre"),
        )
        self.assertEqual(EET.GOLD_MINE_BUILD_TIME, 60)
        self.assertEqual(EET.STRATEGIC_BUILD_GOLD, 600)
        self.assertEqual(EET.STRATEGIC_BUILD_LUMBER, 300)
        self.assertEqual(EET.POWER_FOUNTAIN_BUILD_TIME, 45)
        self.assertEqual(
            EET.GOLD_MINE_MODEL,
            r"buildings\other\GoldMine\GoldMine",
        )
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            '"机器人可以建造工程枢纽、五座工程防御塔、金矿与威能之泉，"',
            source,
        )
        self.assertIn(
            '"可建造工程枢纽、五座工程防御塔、金矿与威能之泉，"',
            source,
        )
        self.assertEqual(
            EET.STRATEGIC_BUILD_TEXT,
            {
                "hB0H": (
                    ("unam", "金矿"),
                    ("utip", "建造金矿"),
                    ("utub", ""),
                ),
                "hB0I": (
                    ("unam", "威能之泉"),
                    ("utip", "建造威能之泉"),
                    ("utub", ""),
                ),
            },
        )
        self.assertIn(
            "function EEB_OnStrategicConstructFinish",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertIn(
            "call UnitAddAbility(mine, 'Agld')",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertIn(
            "call UnitAddAbility(mine, 'Avul')",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertIn(
            "call SetResourceAmount(mine, 12500)",
            EET.ROBOT_SCRIPT_MODULE,
        )
        for ability_id in ("ACnr", "ANre"):
            self.assertIn(
                "call UnitAddAbility(mine, '%s')" % ability_id,
                EET.ROBOT_SCRIPT_MODULE,
            )
            self.assertIn(
                "call UnitMakeAbilityPermanent(mine, true, '%s')"
                % ability_id,
                EET.ROBOT_SCRIPT_MODULE,
            )
        self.assertNotIn(
            "CreateUnit(owner, 'ngol'",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertNotIn(
            "UnitSetConstructionProgress",
            EET.ROBOT_SCRIPT_MODULE,
        )

    def test_ui_copy_layout_guard_rejects_known_regressions(self) -> None:
        for unit_id, copy_fields in EET.STRATEGIC_BUILD_TEXT.items():
            self.assertEqual(
                dict(copy_fields).get("utub"),
                "",
                unit_id,
            )
            for field_id, value in copy_fields:
                EET.validate_ui_copy_layout(
                    value,
                    unit_id + "." + field_id,
                    allow_line_breaks=False,
                    allow_empty=(field_id == "utub"),
                )
        invalid = (
            "工程机器人的金矿工地。|n施工时间为60秒。",
            "施工时间为 60 秒。",
            "攻击速度 +100%。",
            "第一行\n第二行",
            "第一行\\n第二行",
            "第一行|n|n|n第二行",
            "|cff00ff00未闭合",
        )
        for text in invalid:
            with self.subTest(text=text):
                with self.assertRaises(RuntimeError):
                    EET.validate_ui_copy_layout(
                        text,
                        "test",
                        allow_line_breaks=False,
                    )
        with self.assertRaises(RuntimeError):
            EET.validate_ui_copy_layout(
                "先说明，|n然后继续。",
                "test",
                allow_line_breaks=True,
            )
        with self.assertRaises(RuntimeError):
            EET.validate_ui_copy_layout("", "test.utub")
        EET.validate_ui_copy_layout(
            "",
            "test.utub",
            allow_line_breaks=False,
            allow_empty=True,
        )

    def test_robot_repair_avoids_reforged_only_target_art(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        start = source.index("    robot_repair_ability = entry(")
        end = source.index("    sky_splash_ability = entry(", start)
        repair_block = source[start:end]

        self.assertEqual(EET.REPAIR_WRENCH_MODEL, "")
        self.assertIn('mod("aani", "attack")', repair_block)
        self.assertIn('mod("atat", REPAIR_WRENCH_MODEL)', repair_block)
        self.assertNotIn(
            'r"Abilities\\Spells\\Other\\Repair\\RepairWrench.mdx"',
            source,
        )
        self.assertIn('mod("atac", 1, kind=O.T_INT)', repair_block)
        self.assertIn('mod("ata0", "origin")', repair_block)
        self.assertIn('mod("aefl", "Repair")', repair_block)
        self.assertIn(
            '"mechanical,friend,ground,air,structure,bridge,"',
            repair_block,
        )
        self.assertNotIn("nonancient", repair_block)
        self.assertIn("EEB_OnRobotOrder", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn("SetUnitTimeScale(u, 1.5)", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn("SetUnitTimeScale(u, 1.0)", EET.ROBOT_SCRIPT_MODULE)
        self.assertNotIn("SetUnitAnimation", EET.ROBOT_SCRIPT_MODULE)

    def test_robot_can_harvest_gold_and_lumber_faster(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        start = source.index("    robot_harvest_ability = entry(")
        end = source.index("    sky_splash_ability = entry(", start)
        harvest_block = source[start:end]

        self.assertIn('mod("anam", "工程采集")', harvest_block)
        self.assertIn('mod("anam", "奋斗采集")', harvest_block)
        self.assertIn('mod("anam", "奋斗采集木材")', harvest_block)
        self.assertIn('mod("anam", "工程奋斗采集")', harvest_block)
        self.assertIn('mod("anam", "卓越工程奋斗采集")', harvest_block)
        self.assertIn("在奋斗状态下采集", harvest_block)
        self.assertIn('mod("aani", "attack")', harvest_block)
        self.assertIn(
            'mod("adur", 0.75, kind=O.T_UNREAL, level=1)',
            harvest_block,
        )
        for column, value in enumerate((2, 20, 20), 1):
            self.assertIn(
                f'mod("Har{column}", {value}, kind=O.T_INT, '
                f"level=1, column={column})",
                harvest_block,
            )
        self.assertIn(
            'mod("aran", 116.0, kind=O.T_UNREAL, level=1)',
            harvest_block,
        )
        self.assertIn(
            'mod("atar", "tree,alive,dead", level=1)',
            harvest_block,
        )

    def test_hub_footprint_matches_arcane_sanctum_model(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        start = source.index("    hub = entry(")
        end = source.index("    robot_unit = entry(", start)
        hub_block = source[start:end]

        self.assertIn(
            'mod("upat", HUB_PATHING_TEXTURE)',
            hub_block,
        )
        self.assertIn(
            'mod("ucol", HUB_COLLISION_SIZE, kind=O.T_UNREAL)',
            hub_block,
        )
        self.assertIn('mod("upar", "")', hub_block)
        self.assertIn('mod("upap", "")', hub_block)
        self.assertEqual(
            EET.HUB_PATHING_TEXTURE,
            r"PathTextures\12x12Simple.tga",
        )
        self.assertEqual(EET.HUB_COLLISION_SIZE, 144.0)

    def test_engineering_towers_use_approved_resource_costs(self) -> None:
        self.assertEqual(
            EET.TOWER_BUILD_COSTS,
            {
                "hB0A": (145, 55),
                "hB0B": (165, 65),
                "hB07": (175, 70),
                "hB08": (195, 80),
                "hB09": (220, 95),
            },
        )
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        start = source.index(
            "    for tower_id, base_id, tower_name, tower_tip, "
            "hotkey, position in ("
        )
        end = source.index("    range_gold_base", start)
        tower_block = source[start:end]
        self.assertIn(
            "gold_cost, lumber_cost = _tower_level_object_cost(",
            tower_block,
        )
        self.assertIn('mod("ugol", gold_cost, kind=O.T_INT)', tower_block)
        self.assertIn('mod("ulum", lumber_cost, kind=O.T_INT)', tower_block)

    def test_resource_modes_convert_lumber_to_gold(self) -> None:
        self.assertTrue(
            EET.detect_lumber_economy(
                b"call MeleeStartingResources(  )"
            )
        )
        self.assertTrue(
            EET.detect_lumber_economy(
                b"call SetPlayerState(p, PLAYER_STATE_RESOURCE_LUMBER, 100)"
            )
        )
        self.assertFalse(
            EET.detect_lumber_economy(
                b"call CreateUnit(Player(0), 'hfoo', 0, 0, 0)"
            )
        )
        self.assertEqual(
            EET.resolve_resource_mode("auto", b"call MeleeStartingResources()"),
            EET.RESOURCE_MODE_GOLD_LUMBER,
        )
        self.assertEqual(
            EET.resolve_resource_mode("auto", b"call CreateUnit()"),
            EET.RESOURCE_MODE_GOLD_ONLY,
        )
        self.assertEqual(
            EET.resource_cost(145, 55, EET.RESOURCE_MODE_GOLD_ONLY),
            (255, 0),
        )
        self.assertEqual(
            EET.resource_cost(145, 55, EET.RESOURCE_MODE_GOLD_LUMBER),
            (145, 55),
        )
        self.assertEqual(
            EET.resource_cost(
                EET.STRATEGIC_BUILD_GOLD,
                EET.STRATEGIC_BUILD_LUMBER,
                EET.RESOURCE_MODE_GOLD_ONLY,
            ),
            (1200, 0),
        )
        with self.assertRaises(RuntimeError):
            EET.resource_cost(145, 55, EET.RESOURCE_MODE_AUTO)

    def test_obsolete_one_shot_terminal_is_not_emitted(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            '"war3map.w3t": O.build_bytes(2, [], [], "w3t")',
            source,
        )
        self.assertIn('"war3map.w3t": ("I0EJ",)', source)
        patched = EET.patch_script(
            b"globals\nendglobals\n"
            b"function main takes nothing returns nothing\n"
            b"    call RunInitializationTriggers()\n"
            b"endfunction\n"
        ).decode("utf-8")
        self.assertNotIn("function EET_OnTerminalUse", patched)

    def test_script_upgrade_replaces_legacy_module_with_singleton(self) -> None:
        source = (
            "globals\nendglobals\n"
            "// ==== ENGINEERING TERMINAL START ====\n"
            "function EET_Init takes nothing returns nothing\n"
            "endfunction\n"
            "// ==== ENGINEERING TERMINAL END ====\n"
            "function main takes nothing returns nothing\n"
            "    call RunInitializationTriggers(  )\n"
            "    call EET_Init()\nendfunction\n"
        ).encode("utf-8")
        patched = EET.patch_script(source)

        self.assertEqual(patched.count(b"function EEB_RobotInit"), 1)
        self.assertEqual(patched.count(b"call EEB_RobotInit()"), 1)
        self.assertNotIn(b"SetUnitAcquireRange", patched)
        self.assertNotIn(b"A0HA", patched)
        self.assertNotIn(b"R0EO", patched)
        self.assertNotIn(b"ABILITY_ILF_DAMAGE_TO_TREE", patched)
        self.assertIn(b"ABILITY_ILF_GOLD_CAPACITY", patched)
        self.assertIn(b"ABILITY_ILF_LUMBER_CAPACITY", patched)
        self.assertNotIn(b"UnitSetConstructionProgress", patched)
        self.assertIn(
            b"call UnitAddAbility(mine, 'Agld')",
            patched,
        )
        self.assertIn(
            b"call UnitAddAbility(mine, 'ACnr')",
            patched,
        )
        self.assertIn(
            b"call UnitAddAbility(mine, 'ANre')",
            patched,
        )
        self.assertNotIn(b"CreateUnit(owner, 'ngol'", patched)
        self.assertNotIn(b"EET_ApplyUnitAcquireRange", patched)
        self.assertNotIn(b"EET_ApplyBuildingAcquireRange", patched)
        self.assertNotIn(b"EVENT_PLAYER_UNIT_RESEARCH_FINISH", patched)
        self.assertNotIn(b"EEB_SyncRangeOverdrive", patched)
        self.assertNotIn(b"R0EY", patched)
        self.assertIn(b"TriggerRegisterPlayerStateEvent", patched)
        self.assertNotIn(b"EVENT_PLAYER_UNIT_TRAIN_FINISH", patched)
        self.assertIn(b"EEB_OnRobotSummon", patched)
        self.assertIn(b"EEB_OnRobotOrder", patched)
        self.assertIn(b'OrderId("repair")', patched)
        self.assertIn(b"SetUnitTimeScale(u, 1.5)", patched)
        self.assertIn(b"SetUnitTimeScale(u, 1.0)", patched)
        self.assertNotIn(b"SetUnitAnimation", patched)
        self.assertIn(b"EVENT_PLAYER_UNIT_SPELL_EFFECT", patched)
        self.assertIn(b"GroupEnumUnitsOfPlayer", patched)
        self.assertNotIn(b"UnitAddAbility(u, 'A0EJ')", patched)

    def test_robot_overtime_runtime_uses_resource_return_bonus(
        self,
    ) -> None:
        module = EET.ROBOT_SCRIPT_MODULE

        for ability_id in (
            "A1B8",
            "A1CC",
            "Ahar",
            "Ahrl",
            "A1CD",
            "A1CE",
            "A1CF",
            "A1D0",
        ):
            self.assertIn(f"GetUnitAbilityLevel(u, '{ability_id}')", module)
        self.assertNotIn(
            "call EEB_OvertimeSwappedHarvestAbilityId",
            module,
        )
        self.assertIn("GetUnitAbilityLevel(u, 'B653')", module)
        self.assertIn("function EEB_OvertimeIsRobot", module)
        self.assertIn("function EEB_OvertimeIsHarvestUnit", module)
        self.assertIn("function EEB_OvertimeTryAutoCast", module)
        self.assertIn("function EEB_OvertimeIsWorkingHarvester", module)
        self.assertIn("function EEB_OvertimeIsReturningResources", module)
        self.assertIn("function EEB_OvertimeRecordOrder", module)
        self.assertIn("function EEB_OvertimeIsHarvestOrder", module)
        self.assertIn(
            "function EEB_OvertimeCaptureTrackedHarvestOrder",
            module,
        )
        self.assertIn("function EEB_OvertimeWorkTargetDistance", module)
        self.assertIn("function EEB_OvertimeUnitDistance", module)
        self.assertIn(
            "function EEB_OvertimeCurrentTargetMatchesWorkTarget",
            module,
        )
        self.assertIn("function EEB_OvertimeIsAtWorkTarget", module)
        self.assertIn("function EEB_OvertimeCanAutoTarget", module)
        self.assertIn(
            "if caster == null or candidate == null or "
            "candidate == caster then",
            module,
        )
        self.assertIn("function EEB_OvertimeIsTargetReserved", module)
        self.assertIn("function EEB_OvertimeReserveTarget", module)
        self.assertIn("function EEB_OvertimeLogFlush", module)
        self.assertIn("function EEB_OvertimeLogToFile", module)
        self.assertIn("function EEB_OvertimeTrace", module)
        self.assertIn("function EEB_OvertimeQueueOwner", module)
        self.assertIn("PreloadGenEnd(\"ALAS-OvertimeLog.txt\")", module)
        self.assertIn("CustomMapData\\\\ALAS-OvertimeLog.txt", module)
        self.assertIn("自动扫描：机器人=", module)
        self.assertIn("剩余冷却=", module)
        self.assertIn("distance >= 0.0 and distance <= 300.0", module)
        self.assertNotIn(
            "if EEB_OvertimeIsReturningResources(candidate) then",
            module,
        )
        self.assertIn(
            "if EEB_OvertimeIsReturnOrder(orderId) then\n"
            '        return "ELIGIBLE"',
            module.replace("\r\n", "\n"),
        )
        self.assertIn(
            "EEB_OvertimeIsWorkOrder(orderId) and not "
            "EEB_OvertimeCurrentTargetMatchesWorkTarget(u)",
            module,
        )
        self.assertNotIn('return "TASK_TARGET_MISMATCH"', module)
        self.assertIn(
            'return orderId == OrderId("harvest") or '
            'orderId == OrderId("resumeharvesting")',
            module,
        )
        self.assertIn(
            'return orderId != 0 and orderId == OrderId("returnresources")',
            module,
        )
        self.assertNotIn("returnresourcesgold", module)
        self.assertNotIn("returnresourceslumber", module)
        self.assertIn("return EEB_OvertimeIsWorkOrder(orderId)", module)
        self.assertIn("function EEB_OvertimeCaptureWorkOrder", module)
        self.assertIn("function EEB_OvertimeResumeWork", module)
        self.assertIn("SaveDestructableHandle", module)
        self.assertIn("IssueTargetOrderById(u, orderId, tree)", module)
        self.assertIn("IssuePointOrderById(u, orderId", module)
        self.assertIn("call EEB_OvertimeResumeWork(u)", module)
        self.assertIn("set workingTarget = candidate", module)
        self.assertIn("set bestDistance = candidateDistance", module)
        self.assertIn("candidateDistance < bestDistance", module)
        self.assertNotIn("idleTarget", module)
        self.assertIn(
            "set lastOrderId = LoadInteger(EEB_OvertimeOrderTable",
            module,
        )
        self.assertIn("状态=\" + EEB_OvertimeCandidateStatus(candidate)", module)
        self.assertIn("call EEB_OvertimeRecordOrder(u, orderId)", module)
        self.assertIn("call EEB_OvertimeReserveTarget(target)", module)
        self.assertIn("已由另一台机器人预留", module)
        self.assertIn("机器人句柄=", module)
        self.assertIn(
            "call EEB_OvertimeQueueOwner(GetOwningPlayer(u))",
            module,
        )
        self.assertIn("if EEB_OvertimeUrgent[i] then", module)
        self.assertIn("快速扫描完成：", module)
        self.assertIn(
            "elseif orderId == OrderId(\"resumeharvesting\") then\n"
            "        call SaveBoolean(EEB_OvertimeOrderTable, key, 7, false)",
            module.replace("\r\n", "\n"),
        )
        self.assertIn(
            "call EEB_OvertimeCaptureTrackedHarvestOrder(u)",
            module,
        )
        self.assertIn("句柄=", module)
        self.assertIn(
            "candidate == null or candidate == caster",
            module,
        )
        self.assertNotIn(
            'EEB_OvertimeCandidateStatus(candidate) != "ELIGIBLE"',
            module,
        )
        self.assertNotIn("EEB_OvertimeIsSafeToSwap", module)
        self.assertNotIn(
            "UnitRemoveAbility(target, 'B653')",
            module,
        )
        self.assertIn("call EEB_OvertimeApply(target)", module)
        self.assertIn(
            "GroupEnumUnitsInRange(candidates, GetUnitX(caster), "
            "GetUnitY(caster), 800.0, null)",
            module,
        )
        self.assertIn("IssueTargetOrderById(caster, OrderId(\"bloodlust\"), target)", module)
        self.assertIn("IssueImmediateOrderById(keep0, OrderId(\"bloodlustoff\"))", module)
        self.assertIn("call UnitRemoveAbility(keep0, 'A1B4')", module)
        self.assertIn("call UnitAddAbility(keep0, 'A1B4')", module)
        self.assertIn("call UnitMakeAbilityPermanent(keep0, true, 'A1B4')", module)
        self.assertIn(
            "if keep0 == newRobot and newRobot != null then",
            module,
        )
        self.assertIn(
            'call EEB_OvertimeLog("保留机器人：" + GetUnitName(keep1)',
            module,
        )
        self.assertNotIn(
            "call SaveBoolean(EEB_OvertimeAutoTable, "
            "GetHandleId(keep1), 0, false)",
            module,
        )
        self.assertIn(
            "call GroupAddUnit(EEB_OvertimeGroup, keep0)",
            module,
        )
        self.assertIn(
            "call GroupAddUnit(EEB_OvertimeGroup, keep1)",
            module,
        )
        self.assertIn(
            "call EEB_OvertimeApply(u)",
            module,
        )
        self.assertIn(
            "call EEB_OvertimeRemove(u)",
            module,
        )
        self.assertIn(
            "set remaining = BlzGroupGetSize(EEB_OvertimeGroup)",
            module,
        )
        self.assertIn(
            "exitwhen remaining <= 0",
            module,
        )
        self.assertIn(
            "set remaining = remaining - 1",
            module,
        )
        self.assertIn(
            "BlzGetUnitAbilityCooldownRemaining(caster, 'A1B4')",
            module,
        )
        self.assertNotIn("EEB_OvertimeTick - lastAttempt < 40", module)
        self.assertIn("casterDistance > 600.0", module)
        self.assertIn(
            "SaveInteger(EEB_OvertimeAutoTable, key, 2, EEB_OvertimeTick)",
            module,
        )
        self.assertIn("function EEB_OvertimeAutoScan", module)
        self.assertIn("ModuloInteger(EEB_OvertimeTick, 8) == 0", module)
        self.assertNotIn("ModuloInteger(EEB_OvertimeTick, 12) == 0", module)
        self.assertIn("ModuloInteger(EEB_OvertimeTick, 4) == 0", module)
        self.assertIn("call EEB_OvertimeLogFlush()", module)
        self.assertIn("function EEB_OvertimeClockNoOp", module)
        self.assertNotIn("TriggerSleepAction", module)
        self.assertIn("function EEB_OvertimeLog", module)
        self.assertNotIn("BJDebugMsg", module)
        self.assertIn("自动施法开关：ON", module)
        self.assertIn("自动施法命令：目标=", module)
        self.assertIn("施法事件：", module)
        self.assertIn("资源变化：玩家=", module)
        self.assertIn("返还关联：", module)
        self.assertIn("资源补发：", module)
        self.assertIn("OVERTIME_DIAG_START", module)
        self.assertIn("OVERTIME_DIAG_END", module)
        self.assertIn(
            "if LoadBoolean(EEB_OvertimeTable, key, 0) then",
            module,
        )

        self.assertIn("function EEB_OvertimeTryResourceBonus", module)
        self.assertIn("function EEB_OvertimeResourceMonitor", module)
        self.assertIn("function EEB_OvertimeGrantResourceBonus", module)
        self.assertIn("TriggerRegisterPlayerStateEvent", module)
        self.assertIn("PLAYER_STATE_RESOURCE_GOLD", module)
        self.assertIn("PLAYER_STATE_RESOURCE_LUMBER", module)
        self.assertIn(
            "set EEB_ResourceGoldLevel[playerId] = newValue",
            module,
        )
        self.assertIn(
            "set EEB_ResourceLumberLevel[playerId] = newValue",
            module,
        )
        self.assertIn("ABILITY_ILF_GOLD_CAPACITY", module)
        self.assertIn("ABILITY_ILF_LUMBER_CAPACITY", module)
        self.assertIn("set bonusAmount = amount / 2", module)
        self.assertIn(
            "if bonusAmount > 0 and GetUnitAbilityLevel(u, 'B653') > 0 "
            "and EEB_OvertimeIsNearDeliveryStructure(u) then",
            module,
        )
        self.assertIn(
            "call EEB_OvertimeGrantResourceBonus(u, bonusAmount, resourceType)",
            module,
        )
        self.assertIn("实收=", module)
        self.assertIn("加成=", module)
        self.assertIn(
            'call SetTextTagText(tt, "+" + I2S(amount), 0.020)',
            module,
        )
        self.assertIn(
            "call SetTextTagPos(tt, GetUnitX(u) + 40.0, "
            "GetUnitY(u), 64.0)",
            module,
        )
        self.assertIn("call SetTextTagVelocity(tt, 0.0, 0.02)", module)
        self.assertIn(
            "call SetTextTagVisibility(tt, GetLocalPlayer() == p)",
            module,
        )
        self.assertIn(
            "call EEB_OvertimeTryResourceBonus(u, orderId)",
            module,
        )
        self.assertIn(
            "set EEB_ResourcePendingExpire[playerId] = "
            "EEB_OvertimeTick + 8",
            module,
        )
        self.assertIn("call EEB_OvertimeClearPendingResources()", module)
        self.assertNotIn("EEB_ResourcePendingTimer", module)
        self.assertIn("function EEB_OvertimeIsNearDeliveryStructure", module)
        self.assertIn("GetUnitAbilityLevel(candidate, 'Argl') > 0", module)
        self.assertIn("GetUnitAbilityLevel(candidate, 'Arlm') > 0", module)

        self.assertIn(
            "TimerStart(EEB_OvertimeTimer, 0.25, true, "
            "function EEB_OvertimePeriodic)",
            module,
        )
        self.assertIn(
            "call FlushChildHashtable(EEB_OvertimeTable, key)",
            module,
        )
        self.assertNotIn("BlzSetAbilityIntegerLevelField", module)
        self.assertNotIn("EEB_OvertimeRefreshHarvestAbility", module)
        self.assertNotIn("EEB_OvertimeRecalculate", module)
        self.assertNotIn("EVENT_PLAYER_UNIT_RESEARCH_FINISH", module)
        self.assertNotIn("R0EY", module)
        self.assertNotIn("call UnitRemoveAbility(u, abilityId)", module)
        self.assertNotIn("call UnitAddAbility(u, abilityId)", module)
        self.assertNotIn("EEB_OvertimeIsSafeToSwap", module)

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

    def test_only_robot_singleton_runtime_is_injected(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        build_map_body = source[source.index("def build_map("):]

        self.assertIn("patch_script(", build_map_body)
        self.assertIn("patch_lua_script(", build_map_body)
        self.assertIn("validate_script(", build_map_body)
        self.assertIn("validate_lua_script(", build_map_body)
        self.assertGreaterEqual(
            build_map_body.count("debug_logging=debug_logging"),
            4,
        )
        self.assertIn("(script_internal, patched_script)", build_map_body)
        self.assertIn("EEB_OnRobotSummon", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn("GroupEnumUnitsOfPlayer", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn("EEB_OnRobotOrder", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn("function EEB_ProcessRobotSummon", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn("function EEB_FinishRobotSummon", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn("function EEB_OvertimeCheckpoint", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn(
            'PreloadGenEnd("ALAS-EngineeringSummonLog.txt")',
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertIn(
            "event-scheduled player=",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertIn(
            "first-enum-done newRobot=",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertIn(
            "TimerStart(EEB_RobotSummonTimer, 0.05, false, "
            "function EEB_FinishRobotSummon)",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertNotIn("TriggerSleepAction", EET.ROBOT_SCRIPT_MODULE)
        self.assertNotIn("TriggerSleepAction", EET.FIRE_LOG_SCRIPT_MODULE)
        self.assertNotIn("SetUnitAnimation", EET.ROBOT_SCRIPT_MODULE)
        self.assertIn('OrderId("repair")', EET.ROBOT_SCRIPT_MODULE)
        self.assertIn(
            "SetUnitTimeScale(u, 1.5)",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertNotIn(
            "UnitSetConstructionProgress",
            EET.ROBOT_SCRIPT_MODULE,
        )
        self.assertNotIn("SetUnitAcquireRange", EET.ROBOT_SCRIPT_MODULE)

    def test_preset_acquire_ranges_follow_requested_policy(self) -> None:
        self.assertEqual(
            EET.preset_building_acquire_range(
                {
                    "weapson": "1",
                    "rangen1": "700",
                    "rangen2": "-",
                    "acquire": "2000",
                }
            ),
            1200.0,
        )
        self.assertEqual(
            EET.preset_building_acquire_range(
                {
                    "weapson": "3",
                    "rangen1": "128",
                    "rangen2": "700",
                    "acquire": "900",
                }
            ),
            1200.0,
        )
        self.assertEqual(
            EET.preset_building_acquire_range(
                {
                    "weapson": "1",
                    "rangen1": "700",
                    "rangen2": "-",
                    "acquire": "2000",
                },
                5,
            ),
            1500.0,
        )
    def test_object_data_no_longer_writes_global_acquire_ranges(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        build_map_body = source[source.index("def build_map("):]

        self.assertNotIn("preset_unit_acquire_range(", build_map_body)
        self.assertNotIn("preset_building_acquire_range(", build_map_body)
        self.assertNotIn("for unit_id in ranged:", source)

    def test_removed_global_technologies_are_not_applied(self) -> None:
        source = (APP_DIR / "build_engineering_terminal.py").read_text(
            encoding="utf-8"
        )
        for helper in (
            "for unit_id in ranged:",
            "for unit_id in attack_buildings:",
            "for unit_id in workers:",
        ):
            self.assertNotIn(helper, source)
        self.assertEqual(
            set(EET.MANAGED_TECH_IDS),
            {
                "R0EQ",
                "R0ER",
                "R0ES",
                "R0ET",
                "R0EU",
                "R0EW",
                "R0EX",
            },
        )
        self.assertTrue(
            {"R0EK", "R0EM", "R0EN", "R0EP", "R0EY"}.issubset(
                set(EET.OBSOLETE_TECH_IDS)
            )
        )
        self.assertNotIn("LEGACY_GLOBAL_TECH_IDS", source)

    def test_engineering_tower_build_and_upgrade_times(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        start = source.index(
            "    for tower_id, base_id, tower_name, tower_tip, "
            "hotkey, position in ("
        )
        end = source.index("    range_gold_base", start)
        tower_block = source[start:end]
        self.assertIn(
            "TOWER_LEVEL_BUILD_TIMES[level_index]",
            tower_block,
        )
        self.assertEqual(
            EET.TOWER_LEVEL_BUILD_TIMES,
            (22, 7, 11, 16, 22, 30),
        )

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


class EngineeringObjectDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        casc = EET.CascWC3(r"H:\Games\Warcraft III")
        try:
            game = EET.GameBase(
                casc=casc,
                balance=None,
                locale="zhcn",
            )
            cls.files, cls.summary = EET.build_object_files(
                game,
                None,
                EET.RESOURCE_MODE_GOLD_LUMBER,
            )
        finally:
            casc.on_close()
        EET.verify_object_files(
            cls.files,
            EET.RESOURCE_MODE_GOLD_LUMBER,
        )

    def test_power_fountain_does_not_activate_auras_during_construction(
        self,
    ) -> None:
        _, unit_orig, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        self.assertNotIn(
            EET.POWER_FOUNTAIN_UNIT_ID,
            {str(row["new"]) for row in unit_orig},
        )
        by_id = {
            str(row["new"]): EET._fields(row)
            for row in units
        }
        site = by_id[EET.POWER_FOUNTAIN_SITE_ID]
        self.assertEqual(
            site["uabi"],
            "Avul",
        )
        self.assertNotIn("ACnr", site["uabi"].split(","))
        self.assertNotIn("ANre", site["uabi"].split(","))

    def test_each_tower_has_six_named_levels(self) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}
        for tower_id, _base_id, tower_name, *_rest in (
            EET.TOWER_DEFINITIONS
        ):
            level_ids = EET.TOWER_LEVEL_IDS[tower_id]
            self.assertEqual(len(level_ids), 6)
            self.assertEqual(by_id[level_ids[0]]["unam"], tower_name)
            self.assertEqual(
                [
                    by_id[level_id]["unam"]
                    for level_id in level_ids[1:]
                ],
                [
                    _tower_suffix
                    for _tower_suffix in (
                        f"Delta {tower_name}",
                        f"Alpha {tower_name}",
                        f"Sigma {tower_name}",
                        f"卓越{tower_name}",
                        f"Omega {tower_name}",
                    )
                ],
            )
            for current_id, next_id in zip(level_ids, level_ids[1:] + ("",)):
                self.assertEqual(by_id[current_id]["uupt"], next_id)
                index = level_ids.index(current_id)
                expected_hotkey = (
                    next(
                        row[4]
                        for row in EET.TOWER_DEFINITIONS
                        if row[0] == tower_id
                    )
                    if index == 0
                    else "U"
                )
                self.assertEqual(by_id[current_id]["uhot"], expected_hotkey)
                if index > 0:
                    self.assertEqual(by_id[current_id]["ubpx"], 0)
                    self.assertEqual(by_id[current_id]["ubpy"], 1)

    def test_tier_research_unlocks_and_combat_research_is_separate(
        self,
    ) -> None:
        _, _, upgrades = EET.parse_object_data(
            self.files["war3map.w3q"],
            "w3q",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in upgrades}
        self.assertEqual(
            set(by_id),
            set(EET.MANAGED_TECH_IDS) | {EET.TOWER_AUTH_TECH_ID},
        )
        for tech_id in EET.TOWER_TECH_IDS:
            fields = by_id[tech_id]
            self.assertEqual(fields["gef1"], "-")
            self.assertNotIn("gef2", fields)
            self.assertAlmostEqual(fields["gba1"], 0.0)
        self.assertEqual(by_id["R0ES"]["greq"], "R0ER")
        self.assertEqual(by_id["R0ES"]["grqc"], 1)
        self.assertEqual(
            by_id["R0ES"]["gub1"].count("R0"),
            0,
        )
        self.assertIn("Alpha 防御科技", by_id["R0ES"]["gub1"])
        range_fields = by_id[EET.TOWER_RANGE_TECH_ID]
        self.assertEqual(range_fields["glvl"], 5)
        self.assertEqual(range_fields["gef1"], "ratr")
        expected_range_names = [
            "Delta 工程射程校准",
            "Alpha 工程射程校准",
            "Sigma 工程射程校准",
            "卓越工程射程校准",
            "Omega 工程射程校准",
        ]
        self.assertEqual(
            [
                range_fields[("gnam", level)]
                for level in range(1, 6)
            ],
            expected_range_names,
        )
        self.assertEqual(
            [
                range_fields[("gtp1", level)]
                for level in range(1, 6)
            ],
            expected_range_names,
        )
        self.assertAlmostEqual(range_fields["gba1"], 100.0)
        self.assertAlmostEqual(range_fields["gmo1"], 100.0)
        self.assertEqual(
            [
                range_fields[("greq", level)]
                for level in range(1, 6)
            ],
            [""] * 5,
        )
        self.assertIn("攻击距离 +500", range_fields[("gub1", 5)])
        rate_fields = by_id[EET.TOWER_RATE_TECH_ID]
        self.assertEqual(rate_fields["glvl"], 5)
        self.assertEqual(rate_fields["gef1"], "rats")
        expected_rate_names = [
            "Delta 工程射速校准",
            "Alpha 工程射速校准",
            "Sigma 工程射速校准",
            "卓越工程射速校准",
            "Omega 工程射速校准",
        ]
        self.assertEqual(
            [
                rate_fields[("gnam", level)]
                for level in range(1, 6)
            ],
            expected_rate_names,
        )
        self.assertEqual(
            [
                rate_fields[("gtp1", level)]
                for level in range(1, 6)
            ],
            expected_rate_names,
        )
        self.assertAlmostEqual(rate_fields["gba1"], 0.20)
        self.assertAlmostEqual(rate_fields["gmo1"], 0.20)
        self.assertEqual(
            [
                rate_fields[("greq", level)]
                for level in range(1, 6)
            ],
            [""] * 5,
        )
        self.assertIn("攻击速度 +100%", rate_fields[("gub1", 5)])
        self.assertNotIn("R0EY", by_id)
        self.assertEqual(by_id["R0EV"]["ginh"], 1)

    def test_engineering_research_tooltips_only_describe_actions(self) -> None:
        _, _, upgrades = EET.parse_object_data(
            self.files["war3map.w3q"],
            "w3q",
        )
        forbidden = (
            "不再直接提供",
            "不再提供",
            "不会提供",
            "不增加",
            "不提升",
        )
        for row in upgrades:
            fields = EET._fields(row)
            for level in range(1, int(fields.get("glvl", 0)) + 1):
                tooltip = str(fields.get(("gub1", level), ""))
                for phrase in forbidden:
                    self.assertNotIn(phrase, tooltip)

    def test_verification_preserves_unrelated_research_objects(self) -> None:
        files = dict(self.files)
        version, original, custom = EET.parse_object_data(
            files["war3map.w3q"],
            "w3q",
        )
        custom = [
            *custom,
            EET.entry(
                "Rhme",
                "R60A",
                [
                    EET.mod("gnam", "unrelated", level=1),
                    EET.mod("gtp1", "unrelated", level=1),
                ],
            ),
        ]
        files["war3map.w3q"] = EET.encode_object_data(
            version,
            original,
            custom,
            "w3q",
        )

        EET.verify_object_files(files, EET.RESOURCE_MODE_GOLD_LUMBER)

    def test_existing_map_gold_mine_override_is_preserved_and_allowed(
        self,
    ) -> None:
        existing = {
            "w3u": EET.O.build_bytes(
                2,
                [
                    EET.entry(
                        "ngol",
                        "ngol",
                        [
                            EET.mod(
                                "uhpm",
                                9000,
                                kind=EET.O.T_INT,
                            )
                        ],
                    )
                ],
                [],
                "w3u",
            )
        }
        merged = EET.merge_or_replace_object_files(existing, self.files)
        EET.verify_object_files(
            merged,
            EET.RESOURCE_MODE_GOLD_LUMBER,
        )
        _, original, _ = EET.parse_object_data(
            merged["war3map.w3u"],
            "w3u",
        )
        gold_mine = next(
            row for row in original if str(row["old"]) == "ngol"
        )
        self.assertEqual(EET._fields(gold_mine).get("uhpm"), 9000)

    def test_tower_levels_have_independent_costs_and_requirements(self) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}
        for tower_id, _base_id, _name, *_rest in EET.TOWER_DEFINITIONS:
            level_ids = EET.TOWER_LEVEL_IDS[tower_id]
            for index, level_id in enumerate(level_ids):
                fields = by_id[level_id]
                base_gold, base_lumber = EET.TOWER_BUILD_COSTS[tower_id]
                rate = EET.TOWER_LEVEL_COST_RATES[index]
                expected = EET.resource_cost(
                    int(base_gold * rate + 0.5),
                    int(base_lumber * rate + 0.5),
                    EET.RESOURCE_MODE_GOLD_LUMBER,
                )
                self.assertEqual(
                    (fields["ugol"], fields["ulum"]),
                    EET._tower_level_object_cost(
                        tower_id,
                        index,
                        EET.RESOURCE_MODE_GOLD_LUMBER,
                    ),
                )
                displayed = EET._tower_level_upgrade_displayed_cost(
                    tower_id,
                    index,
                    EET.RESOURCE_MODE_GOLD_LUMBER,
                )
                self.assertGreaterEqual(displayed[0], 0)
                self.assertGreaterEqual(displayed[1], 0)
                self.assertLessEqual(
                    abs(displayed[0] - expected[0]),
                    1,
                )
                self.assertLessEqual(
                    abs(displayed[1] - expected[1]),
                    1,
                )
                self.assertEqual(
                    fields["ureq"],
                    ",".join(EET.TOWER_LEVEL_TECH_REQUIREMENTS[index]),
                )
                self.assertEqual(
                    fields["urqc"],
                    len(EET.TOWER_LEVEL_TECH_REQUIREMENTS[index]),
                )

    def test_each_tower_level_has_increasing_item_slots(self) -> None:
        _, _, abilities = EET.parse_object_data(
            self.files["war3map.w3a"],
            "w3a",
        )
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        ability_fields = {
            str(row["new"]): EET._fields(row) for row in abilities
        }
        unit_fields = {
            str(row["new"]): EET._fields(row) for row in units
        }
        for index, (ability_id, slot_count) in enumerate(zip(
            EET.TOWER_INVENTORY_ABILITY_IDS,
            EET.TOWER_ITEM_SLOT_COUNTS,
        )):
            self.assertEqual(
                ability_fields[ability_id]["inv1"],
                slot_count,
            )
            for tower_id, *_rest in EET.TOWER_DEFINITIONS:
                level_id = EET.TOWER_LEVEL_IDS[tower_id][index]
                self.assertIn(
                    ability_id,
                    unit_fields[level_id]["uabi"].split(","),
                )

    def test_tower_growth_matches_approved_balance(self) -> None:
        expected_rates = (1.0, 1.25, 1.5, 1.75, 2.0, 3.0)
        self.assertEqual(EET.TOWER_LEVEL_DAMAGE_RATES, expected_rates)
        self.assertEqual(EET.TOWER_LEVEL_ATTACK_RATES, expected_rates)
        self.assertEqual(EET.TOWER_LEVEL_HP_RATES, expected_rates)
        self.assertEqual(
            EET.TOWER_LEVEL_RANGE_BONUS,
            (0.0, 25.0, 50.0, 100.0, 150.0, 300.0),
        )
        self.assertEqual(EET.TOWER_LEVEL_ARMOR, (0, 1, 2, 3, 4, 5))

        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}
        for tower_id, _base_id, _name, *_rest in EET.TOWER_DEFINITIONS:
            base_hp = EET.TOWER_BASE_HP[tower_id]
            base_cool = EET.TOWER_BASE_COOLDOWN[tower_id]
            base_armor = EET.TOWER_BASE_ARMOR[tower_id]
            base_range = EET.TOWER_BASE_RANGE[tower_id]
            for index, level_id in enumerate(EET.TOWER_LEVEL_IDS[tower_id]):
                fields = by_id[level_id]
                self.assertEqual(
                    fields["uhpm"],
                    int(base_hp * EET.TOWER_LEVEL_HP_RATES[index] + 0.5),
                )
                self.assertEqual(
                    fields["udef"],
                    base_armor + EET.TOWER_LEVEL_ARMOR[index],
                )
                self.assertAlmostEqual(
                    fields["ua1r"],
                    base_range + EET.TOWER_LEVEL_RANGE_BONUS[index],
                )
                self.assertAlmostEqual(
                    fields["ua1c"],
                    base_cool / EET.TOWER_LEVEL_ATTACK_RATES[index],
                )
                self.assertAlmostEqual(
                    fields["uacq"],
                    (
                        base_range
                        + EET.TOWER_LEVEL_RANGE_BONUS[index]
                        + EET.TOWER_RANGE_TECH_MAX_BONUS
                    ),
                )

    def test_every_tower_level_tracks_both_combat_technologies(self) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}
        expected = ",".join(
            (
                EET.TOWER_RATE_TECH_ID,
                EET.TOWER_RANGE_TECH_ID,
            )
        )
        for tower_id, *_rest in EET.TOWER_DEFINITIONS:
            for level_id in EET.TOWER_LEVEL_IDS[tower_id]:
                self.assertEqual(by_id[level_id]["upgr"], expected)

    def test_engineering_robots_have_tier_specific_names(self) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}
        self.assertEqual(
            by_id[EET.ROBOT_UNIT_ID]["unam"],
            "Alpha 工程机器人",
        )
        self.assertEqual(
            by_id[EET.EXCELLENT_ROBOT_UNIT_ID]["unam"],
            "卓越工程机器人",
        )

    def test_engineering_robot_tiers_scale_harvest_and_speed(self) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        _, _, abilities = EET.parse_object_data(
            self.files["war3map.w3a"],
            "w3a",
        )
        units_by_id = {
            str(row["new"]): EET._fields(row) for row in units
        }
        abilities_by_id = {
            str(row["new"]): EET._fields(row) for row in abilities
        }

        self.assertEqual(
            units_by_id[EET.ROBOT_UNIT_ID]["umvs"],
            EET.ROBOT_MOVE_SPEED,
        )
        self.assertEqual(
            units_by_id[EET.EXCELLENT_ROBOT_UNIT_ID]["umvs"],
            EET.EXCELLENT_ROBOT_MOVE_SPEED,
        )
        for robot_id in (
            EET.ROBOT_UNIT_ID,
            EET.EXCELLENT_ROBOT_UNIT_ID,
        ):
            self.assertEqual(
                units_by_id[robot_id]["utyp"],
                "Peon,Mechanical",
            )
            self.assertEqual(units_by_id[robot_id]["uacq"], 0.0)
        self.assertIn(
            EET.ROBOT_HARVEST_ABILITY_ID,
            units_by_id[EET.ROBOT_UNIT_ID]["uabi"].split(","),
        )
        self.assertIn(
            EET.EXCELLENT_ROBOT_HARVEST_ABILITY_ID,
            units_by_id[EET.EXCELLENT_ROBOT_UNIT_ID]["uabi"].split(","),
        )

        alpha_harvest = abilities_by_id[EET.ROBOT_HARVEST_ABILITY_ID]
        excellent_harvest = abilities_by_id[
            EET.EXCELLENT_ROBOT_HARVEST_ABILITY_ID
        ]
        self.assertEqual(
            (
                alpha_harvest["adur"],
                alpha_harvest["Har1"],
                alpha_harvest["Har2"],
                alpha_harvest["Har3"],
            ),
            (0.75, 2, 20, 20),
        )
        self.assertEqual(
            (
                excellent_harvest["adur"],
                excellent_harvest["Har1"],
                excellent_harvest["Har2"],
                excellent_harvest["Har3"],
            ),
            (0.5, 3, 30, 30),
        )

    def test_engineering_robots_replace_frenzy_with_overtime(self) -> None:
        _, _, abilities = EET.parse_object_data(
            self.files["war3map.w3a"],
            "w3a",
        )
        _, _, buffs = EET.parse_object_data(
            self.files["war3map.w3h"],
            "w3h",
        )
        abilities_by_id = {
            str(row["new"]): row for row in abilities
        }
        buffs_by_id = {str(row["new"]): row for row in buffs}

        overtime = abilities_by_id[EET.ROBOT_FRENZY_ABILITY_ID]
        self.assertEqual(
            overtime["old"],
            EET.ROBOT_OVERTIME_ABILITY_BASE_ID,
        )
        self.assertEqual(overtime["old"], "Ablo")
        fields = EET._fields(overtime)
        self.assertEqual(
            {
                key: fields.get(key)
                for key in (
                    "anam",
                    "atp1",
                    "abuf",
                    "areq",
                    "arqa",
                    "atar",
                    "aran",
                    "adur",
                    "acdn",
                    "amcs",
                    "aite",
                    "ahky",
                    "aart",
                    "arar",
                    "auar",
                    "auhk",
                )
            },
            {
                "anam": "奋斗",
                "atp1": "奋斗",
                "abuf": EET.ROBOT_OVERTIME_BUFF_ID,
                "areq": "",
                "arqa": 0,
                "atar": (
                    "air,ground,friend,organic,mechanical,"
                    "self,neutral,vuln,invu"
                ),
                "aran": EET.OVERTIME_CAST_RANGE,
                "adur": 60.0,
                "acdn": 10.0,
                "amcs": 0,
                "aite": 0,
                "ahky": "G",
                "aart": (
                    r"ReplaceableTextures\CommandButtons"
                    r"\BTNBloodLustOn.blp"
                ),
                "arar": (
                    r"ReplaceableTextures\CommandButtons"
                    r"\BTNBloodLustOn.blp"
                ),
                "auar": (
                    r"ReplaceableTextures\CommandButtons"
                    r"\BTNBloodLustOff.blp"
                ),
                "auhk": "G",
            },
        )
        self.assertAlmostEqual(fields["Blo1"], 0.50, delta=1e-6)
        self.assertAlmostEqual(fields["Blo2"], 0.2, delta=1e-6)

        overtime_buff = buffs_by_id[EET.ROBOT_OVERTIME_BUFF_ID]
        self.assertEqual(overtime_buff["old"], "Bfzy")
        buff_fields = EET._fields(overtime_buff)
        self.assertEqual(buff_fields["fnam"], "奋斗")
        self.assertEqual(buff_fields["ftip"], "奋斗")
        self.assertIn("正在奋斗", buff_fields["fube"])
        self.assertIn("攻击速度+50%", buff_fields["fube"])
        self.assertIn("移动速度+20%", buff_fields["fube"])
        self.assertIn("额外获得50%资源", buff_fields["fube"])
        self.assertNotIn("机器人", buff_fields["fube"])
        self.assertEqual(
            buff_fields["fart"],
            r"ReplaceableTextures\CommandButtons\BTNBloodLust.blp",
        )
        self.assertEqual(
            buff_fields["ftat"],
            r"Abilities\Spells\Orc\Bloodlust\BloodlustTarget.mdl,"
            r"Abilities\Spells\Orc\Bloodlust\BloodlustSpecial.mdl",
        )
        self.assertEqual(buff_fields["ftac"], 2)
        self.assertEqual(buff_fields["fta0"], "hand,left")
        self.assertEqual(buff_fields["fta1"], "hand,right")
        self.assertEqual(fields["aub1"], EET.OVERTIME_ABILITY_DESCRIPTION)
        self.assertIn("攻击速度+50%", fields["aub1"])
        self.assertIn("移动速度+20%", fields["aub1"])
        self.assertIn("额外获得50%金币或木材", fields["aub1"])
        self.assertNotIn("aut1", fields)
        self.assertNotIn("auu1", fields)
        self.assertIn("self", fields["atar"].split(","))

    def test_tower_skill_variants_scale_with_level(self) -> None:
        _, _, abilities = EET.parse_object_data(
            self.files["war3map.w3a"],
            "w3a",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in abilities}
        for ability_ids, field_id in (
            (EET.FIRE_BURN_ABILITY_IDS, "Nba1"),
        ):
            first = float(by_id[ability_ids[0]][field_id])
            last = float(by_id[ability_ids[-1]][field_id])
            self.assertGreater(last, first)
        frost_durations = [
            float(by_id[ability_id]["adur"])
            for ability_id in EET.FROST_ATTACK_ABILITY_IDS
        ]
        self.assertEqual(frost_durations, sorted(frost_durations))
        self.assertGreater(frost_durations[-1], frost_durations[0])

    def test_sky_tower_native_splash_scales_with_level(self) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}

        for level_index, unit_id in enumerate(
            EET.TOWER_LEVEL_IDS[EET.SKY_TOWER_ID]
        ):
            fields = by_id[unit_id]
            self.assertEqual(fields["ua1g"], "air")
            self.assertEqual(fields["ua1w"], "msplash")
            self.assertEqual(
                fields["ua1p"],
                EET.SKY_TOWER_SPLASH_TARGETS,
            )
            self.assertEqual(
                fields["ua1f"],
                EET.SKY_TOWER_FULL_DAMAGE_RADII[level_index],
            )
            self.assertEqual(
                fields["ua1h"],
                EET.SKY_TOWER_MEDIUM_DAMAGE_RADII[level_index],
            )
            self.assertEqual(
                fields["ua1q"],
                EET.SKY_TOWER_SMALL_DAMAGE_RADII[level_index],
            )
            self.assertEqual(
                fields["uhd1"],
                EET.SKY_TOWER_MEDIUM_DAMAGE_FACTOR,
            )
            self.assertEqual(
                fields["uqd1"],
                EET.SKY_TOWER_SMALL_DAMAGE_FACTOR,
            )
            self.assertEqual(fields["udl1"], 0.0)
            self.assertEqual(fields["usd1"], 0.0)
            self.assertEqual(fields["usr1"], 0.0)
            self.assertNotIn(
                EET.SKY_SPLASH_ABILITY_ID,
                fields["uabi"].split(","),
            )

    def test_earth_tower_native_splash_scales_with_level(self) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}

        for level_index, unit_id in enumerate(
            EET.TOWER_LEVEL_IDS[EET.EARTH_TOWER_ID]
        ):
            fields = by_id[unit_id]
            self.assertEqual(fields["ua1w"], "msplash")
            self.assertEqual(
                fields["ua1p"],
                EET.EARTH_TOWER_SPLASH_TARGETS,
            )
            self.assertEqual(
                fields["ua1f"],
                EET.EARTH_TOWER_FULL_DAMAGE_RADII[level_index],
            )
            self.assertEqual(
                fields["ua1h"],
                EET.EARTH_TOWER_MEDIUM_DAMAGE_RADII[level_index],
            )
            self.assertEqual(
                fields["ua1q"],
                EET.EARTH_TOWER_SMALL_DAMAGE_RADII[level_index],
            )
            self.assertEqual(
                fields["uhd1"],
                EET.EARTH_TOWER_MEDIUM_DAMAGE_FACTOR,
            )
            self.assertEqual(
                fields["uqd1"],
                EET.EARTH_TOWER_SMALL_DAMAGE_FACTOR,
            )
            self.assertEqual(fields["udl1"], 0.0)
            self.assertEqual(fields["usd1"], 0.0)
            self.assertEqual(fields["usr1"], 0.0)
            self.assertNotIn(
                EET.EARTH_SPLASH_ABILITY_ID,
                fields["uabi"].split(","),
            )

    def test_black_arrow_bonus_increases_by_one_per_level(self) -> None:
        _, _, abilities = EET.parse_object_data(
            self.files["war3map.w3a"],
            "w3a",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in abilities}
        bonuses = [
            by_id[ability_id]["Nba1"]
            for ability_id in EET.FIRE_BURN_ABILITY_IDS
        ]

        self.assertEqual(bonuses, [2.0, 3.0, 4.0, 5.0, 6.0, 7.0])
        for ability_id in EET.FIRE_BURN_ABILITY_IDS:
            self.assertEqual(by_id[ability_id]["anam"], "黑暗箭")
            self.assertEqual(
                by_id[ability_id]["atar"],
                "air,ground,enemy,organic,neutral",
            )
            self.assertEqual(by_id[ability_id]["aite"], 0)
            self.assertEqual(by_id[ability_id]["aher"], 1)
            self.assertEqual(
                by_id[ability_id]["aord"],
                "blackarrow",
            )
            self.assertEqual(by_id[ability_id]["Nba2"], 1)
            self.assertEqual(by_id[ability_id]["Nba3"], 80.0)

    def test_incinerate_marker_is_inert(self) -> None:
        _, _, abilities = EET.parse_object_data(
            self.files["war3map.w3a"],
            "w3a",
        )
        rows_by_id = {str(row["new"]): row for row in abilities}
        by_id = {str(row["new"]): EET._fields(row) for row in abilities}
        for ability_id in EET.INCINERATE_MARKER_ABILITY_IDS:
            fields = by_id[ability_id]
            self.assertEqual(rows_by_id[ability_id]["old"], "Afsh")
            self.assertEqual(fields["aare"], 0.0)
            for index in range(1, 6):
                self.assertEqual(fields[f"flk{index}"], 0.0)
            self.assertNotIn("Idet", fields)
            self.assertEqual(fields["aite"], 0)
            self.assertEqual(fields["aher"], 0)
            self.assertEqual(fields["amcs"], 0)
            self.assertEqual(fields["aord"], "")
            self.assertEqual((fields["abpx"], fields["abpy"]), (0, 2))

    def test_incinerate_tooltips_describe_each_level(self) -> None:
        _, _, abilities = EET.parse_object_data(
            self.files["war3map.w3a"],
            "w3a",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in abilities}

        for level_index, ability_id in enumerate(
            EET.INCINERATE_MARKER_ABILITY_IDS
        ):
            fields = by_id[ability_id]
            tooltip = fields["aub1"]
            self.assertEqual(fields["anam"], "燃灰")
            self.assertNotIn("被动技能", tooltip)
            self.assertIn(
                f"{EET._format_incinerate_number(EET.INCINERATE_DAMAGE_PER_STACK[level_index])} × 当前层数",
                tooltip,
            )
            self.assertIn(
                f"{EET._format_incinerate_number(EET.INCINERATE_FULL_EXPLOSION_RADIUS[level_index])} 范围造成 "
                f"{EET._format_incinerate_number(EET.INCINERATE_FULL_EXPLOSION_DAMAGE[level_index])} 伤害",
                tooltip,
            )
            self.assertIn(
                f"{EET._format_incinerate_number(EET.INCINERATE_HALF_EXPLOSION_RADIUS[level_index])} 范围造成 "
                f"{EET._format_incinerate_number(EET.INCINERATE_HALF_EXPLOSION_DAMAGE[level_index])} 伤害",
                tooltip,
            )

    def test_fire_tower_runtime_has_no_preload_logging(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")

        self.assertIn("// ==== FIRE TOWER DEBUG START ====", source)
        self.assertIn(
            "TriggerRegisterAnyUnitEventBJ(damageTrigger, "
            "EVENT_PLAYER_UNIT_DAMAGED)",
            source,
        )
        self.assertNotIn("function EET_FireLogAppend", source)
        self.assertNotIn("call EET_FireLogAppend", source)
        self.assertNotIn(
            'PreloadGenEnd("ALAS-FireTowerLog.txt")',
            source,
        )
        self.assertNotIn("PreloadGenEnd", EET.FIRE_LOG_SCRIPT_MODULE)
        self.assertIn("function EET_FireApply", source)
        self.assertIn("function EET_FireExplodeFinish", source)
        self.assertIn("FireLordDeathExplode.mdx", source)

    def test_death_tower_has_night_vision_and_detection(self) -> None:
        _, _, abilities = EET.parse_object_data(
            self.files["war3map.w3a"],
            "w3a",
        )
        ability_fields = {
            str(row["new"]): EET._fields(row) for row in abilities
        }
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}
        for level_id in EET.TOWER_LEVEL_IDS[EET.DEATH_TOWER_ID]:
            fields = by_id[level_id]
            self.assertEqual(fields["usin"], EET.DEATH_TOWER_NIGHT_SIGHT)
            self.assertIn(
                EET.DEATH_TOWER_DETECTION_ABILITY_ID,
                fields["uabi"].split(","),
            )
        detection = ability_fields[EET.DEATH_TOWER_DETECTION_ABILITY_ID]
        self.assertEqual(detection["anam"], "死亡侦测")
        self.assertIn("1800", detection["aub1"])
        self.assertIn("900", detection["aub1"])
        self.assertEqual((detection["abpx"], detection["abpy"]), (0, 2))

    def test_hub_upgrades_from_alpha_to_excellent_after_alpha_research(
        self,
    ) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}
        alpha = by_id[EET.HUB_ID]
        excellent = by_id[EET.EXCELLENT_HUB_ID]
        self.assertEqual(alpha["upgr"], "")
        self.assertEqual(excellent["upgr"], "")
        self.assertEqual(alpha["uupt"], EET.EXCELLENT_HUB_ID)
        self.assertEqual(
            alpha["ures"].split(","),
            list(EET.ALPHA_HUB_TECH_IDS),
        )
        self.assertEqual(excellent["uupt"], "")
        self.assertEqual(
            excellent["ures"].split(","),
            list(EET.VISIBLE_TOWER_TECH_IDS),
        )
        self.assertEqual(excellent["ureq"], "R0ER,R0EV")
        self.assertEqual(excellent["urqc"], 2)
        self.assertEqual(excellent["uhot"], "U")
        self.assertEqual((excellent["ubpx"], excellent["ubpy"]), (0, 1))

    def test_hubs_have_nonzero_build_costs_and_times(self) -> None:
        _, _, units = EET.parse_object_data(
            self.files["war3map.w3u"],
            "w3u",
        )
        by_id = {str(row["new"]): EET._fields(row) for row in units}

        alpha = by_id[EET.HUB_ID]
        self.assertEqual(alpha["ugol"], 200)
        self.assertEqual(alpha["ulum"], 100)
        self.assertEqual(alpha["ubld"], 4)

        excellent = by_id[EET.EXCELLENT_HUB_ID]
        self.assertEqual(excellent["ugol"], 300)
        self.assertEqual(excellent["ulum"], 150)
        self.assertEqual(excellent["ubld"], 6)

    def test_managed_refresh_preserves_preexisting_backpack(self) -> None:
        source = (
            APP_DIR / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")

        self.assertIn("refresh_managed: bool = False", source)
        self.assertIn(
            'if tower_id_collisions and not refresh_managed:',
            source,
        )
        self.assertIn(
            'raise RuntimeError("B30B backpack object was lost during build")',
            source,
        )
        self.assertIn(
            'raise RuntimeError("B30B backpack runtime was lost during build")',
            source,
        )


if __name__ == "__main__":
    unittest.main()
