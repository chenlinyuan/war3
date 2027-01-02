from __future__ import annotations

import sys
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import apply_new_backpack as BACKPACK  # noqa: E402
import objparse as OBJECTS  # noqa: E402


class BackpackRuntimeTests(unittest.TestCase):
    def test_talent_fallback_audit_accepts_native_and_translated_lua(self) -> None:
        self.assertEqual(
            BACKPACK.talent_fallback_markers(True),
            (
                "local talentFallback = true",
                "ALAS_B30B_TALENT_FALLBACK = true",
            ),
        )
        self.assertEqual(
            BACKPACK.talent_fallback_markers(False),
            (
                "local talentFallback = false",
                "ALAS_B30B_TALENT_FALLBACK = false",
            ),
        )

    def test_translated_lua_fourcc_audit_uses_numeric_item_ids(self) -> None:
        self.assertEqual(
            BACKPACK.fourcc_literal_id("Z000"),
            1513107504,
        )
        self.assertEqual(
            BACKPACK.fourcc_literal_id("Z063"),
            1513109043,
        )

    def test_script_lookup_accepts_nested_standard_path(self) -> None:
        class Archive:
            @staticmethod
            def read_file(name: str) -> bytes | None:
                files = {
                    r"scripts\war3map.j": b"nested-jass",
                    r"Scripts\war3map.lua": b"nested-lua",
                }
                return files.get(name)

        archive = Archive()
        self.assertEqual(
            BACKPACK.read_first_archive_file(
                archive,
                BACKPACK.JASS_SCRIPT_NAMES,
            ),
            b"nested-jass",
        )
        self.assertEqual(
            BACKPACK.read_first_archive_file(
                archive,
                BACKPACK.LUA_SCRIPT_NAMES,
            ),
            b"nested-lua",
        )

    def test_windowed_import_tolerates_missing_console_streams(self) -> None:
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONPATH"] = (
            str(INJECTOR)
            + os.pathsep
            + str(DOCTOR)
        )
        completed = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys;"
                    "sys.stdout=None;"
                    "sys.stderr=None;"
                    "import apply_new_backpack;"
                    "import apply_reforged_migration"
                ),
            ],
            cwd=INJECTOR.parents[1],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_merge_item_data_creates_nested_campaign_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work = Path(temp_dir) / "new-backpack" / "campaign"
            output = BACKPACK.merge_item_data(None, work)

            self.assertTrue(output.is_file())
            self.assertEqual(output.parent, work)

    def test_jass_runtime_recognizes_talent_backpacks(self) -> None:
        self.assertIn(
            "itemId >= 'Z000' and itemId <= 'Z063'",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertIn(
            "itemId >= 'Y000' and itemId <= 'Y063'",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertNotIn("ALAS_B30B_RETRY_TIMER", BACKPACK.JASS_FUNCTIONS)

    def test_backpack_uses_native_3_0_equipment_backpack_base(self) -> None:
        version, _original, custom = OBJECTS.read_bytes(
            (INJECTOR / "_b30b_item.w3t").read_bytes(),
            "w3t",
        )
        entry = next(
            item
            for item in custom
            if item["new"].replace("\0", "") == "B30B"
        )

        self.assertEqual(version, 2)
        self.assertEqual(entry["old"].replace("\0", ""), "ebac")
        fields = {
            mod[0]: mod[4]
            for mod in entry["mods"]
        }
        self.assertIn("ides", fields)
        self.assertNotIn("\u653b\u51fb\u4e4b\u722a", str(fields["ides"]))
        self.assertIn(
            '"old": "ebac"',
            (
                INJECTOR / "build_losttemple_talent_tree.py"
            ).read_text(encoding="utf-8"),
        )
        self.assertIn(
            'mod("ides", BACKPACK_DESCRIPTION)',
            (
                INJECTOR / "build_losttemple_talent_tree.py"
            ).read_text(encoding="utf-8"),
        )

    def test_backpack_copy_matches_original_garrek_item(self) -> None:
        version, _original, custom = OBJECTS.read_bytes(
            BACKPACK.backpack_entry(
                ("inventory", "equipment", "stats", "talents")
            ),
            "w3t",
        )
        entry = next(
            item
            for item in custom
            if item["new"].replace("\0", "") == "B30B"
        )
        fields = {
            mod[0]: mod[4]
            for mod in entry["mods"]
        }

        self.assertEqual(version, 2)
        self.assertEqual(fields["unam"], "背包")
        self.assertEqual(fields["utub"], "点击打开背包，可存放额外物品。")
        self.assertEqual(fields["ides"], "背包")

    def test_lua_runtime_recognizes_talent_backpacks(self) -> None:
        self.assertIn(
            'itemId >= FourCC("Z000") and itemId <= FourCC("Z063")',
            BACKPACK.LUA_RUNTIME,
        )
        self.assertIn(
            'itemId >= FourCC("Y000") and itemId <= FourCC("Y063")',
            BACKPACK.LUA_RUNTIME,
        )
        self.assertNotIn("retryScan", BACKPACK.LUA_RUNTIME)

    def test_talent_backpack_ranges_can_move_to_free_ids(self) -> None:
        with mock.patch.object(
            BACKPACK,
            "CURRENT_AGILITY_BACKPACK_BASE",
            "Y002",
        ):
            jass = BACKPACK.jass_runtime()
            lua = BACKPACK.lua_runtime()
        self.assertIn("\'Y002\'", jass)
        self.assertIn("\'Y065\'", jass)
        self.assertNotIn("\'Y000\'", jass)
        self.assertIn('FourCC("Y002")', lua)
        self.assertIn('FourCC("Y065")', lua)
        self.assertNotIn('FourCC("Y000")', lua)

    def test_generic_backpack_only_targets_active_user_heroes(self) -> None:
        for marker in (
            "set p = GetOwningPlayer(u)",
            "GetPlayerController(p) != MAP_CONTROL_USER",
            "GetPlayerSlotState(p) != PLAYER_SLOT_STATE_PLAYING",
        ):
            self.assertIn(marker, BACKPACK.JASS_FUNCTIONS)
        for marker in (
            "local p = GetOwningPlayer(u)",
            "GetPlayerController(p) ~= MAP_CONTROL_USER",
            "GetPlayerSlotState(p) ~= PLAYER_SLOT_STATE_PLAYING",
        ):
            self.assertIn(marker, BACKPACK.LUA_RUNTIME)
        self.assertLess(
            BACKPACK.JASS_FUNCTIONS.index(
                "GetPlayerController(p) != MAP_CONTROL_USER"
            ),
            BACKPACK.JASS_FUNCTIONS.index(
                "UnitAddItemByIdSwapped('B30B', u)"
            ),
        )
        self.assertLess(
            BACKPACK.LUA_RUNTIME.index(
                "GetPlayerController(p) ~= MAP_CONTROL_USER"
            ),
            BACKPACK.LUA_RUNTIME.index(
                'UnitAddItemByIdSwapped(FourCC("B30B"), u)'
            ),
        )

    def test_generic_backpack_restores_standard_hero_filter(self) -> None:
        self.assertIn(
            "not IsUnitType(u, UNIT_TYPE_HERO)",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertIn(
            "not IsUnitType(u, UNIT_TYPE_HERO)",
            BACKPACK.LUA_RUNTIME,
        )
        self.assertNotIn(
            "GetUnitAbilityLevel(u, 'AInv') == 0",
            BACKPACK.JASS_FUNCTIONS,
        )

    def test_generic_backpack_skips_full_inventory_without_swap(self) -> None:
        for runtime in (BACKPACK.JASS_FUNCTIONS, BACKPACK.LUA_RUNTIME):
            self.assertIn("BACKPACK_WAIT_FULL", runtime)
            self.assertNotIn("DetachSwapItem", runtime)
            self.assertNotIn("detachSwapItem", runtime)
            self.assertNotIn("BACKPACK_SWAP_ROLLBACK", runtime)
        self.assertLess(
            BACKPACK.JASS_FUNCTIONS.index(
                "ALAS_B30B_FreeInventorySlots(u) <= 0"
            ),
            BACKPACK.JASS_FUNCTIONS.index(
                "UnitAddItemByIdSwapped('B30B', u)"
            ),
        )
        self.assertLess(
            BACKPACK.LUA_RUNTIME.index("freeSlots(u) <= 0"),
            BACKPACK.LUA_RUNTIME.index(
                'UnitAddItemByIdSwapped(FourCC("B30B"), u)'
            ),
        )

    def test_talent_backpack_skips_full_inventory_without_swap(self) -> None:
        talent_script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        start = talent_script.index(
            "function TT_EnsureBackpack takes unit u, integer heroIndex "
            "returns boolean"
        )
        end = talent_script.index("endfunction", start)
        ensure_backpack = talent_script[start:end]

        self.assertIn(
            "if oldBag == null and TT_FreeInventorySlots(u) <= 0 then",
            ensure_backpack,
        )
        self.assertIn("event=BACKPACK_WAIT_FULL", ensure_backpack)
        self.assertLess(
            ensure_backpack.index("TT_FreeInventorySlots(u) <= 0"),
            ensure_backpack.index("UnitAddItemByIdSwapped(desiredId, u)"),
        )
        self.assertNotIn("TT_DetachBackpackSwapItem", ensure_backpack)
        self.assertNotIn("TT_ScheduleBackpackRestore", ensure_backpack)
        self.assertNotIn(
            "function TT_DetachBackpackSwapItem",
            talent_script,
        )

    def test_generic_grant_is_a_delayed_talent_fallback(self) -> None:
        self.assertIn(
            "boolean ALAS_B30B_GRANT_GENERIC = true",
            BACKPACK.JASS_GLOBALS,
        )
        self.assertIn(
            "boolean ALAS_B30B_TALENT_FALLBACK = false",
            BACKPACK.JASS_GLOBALS,
        )
        self.assertIn(
            "if not ALAS_B30B_GRANT_GENERIC then",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertIn(
            "ALAS_B30B_TALENT_FALLBACK and now < 3.0",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertIn("local grantGeneric = true", BACKPACK.LUA_RUNTIME)
        self.assertIn(
            "local talentFallback = false",
            BACKPACK.LUA_RUNTIME,
        )
        self.assertIn("if not grantGeneric then", BACKPACK.LUA_RUNTIME)
        self.assertIn(
            "talentFallback and TimerGetElapsed(runtimeClock) < 3.0",
            BACKPACK.LUA_RUNTIME,
        )
        self.assertLess(
            BACKPACK.JASS_FUNCTIONS.index(
                "if not ALAS_B30B_GRANT_GENERIC then"
            ),
            BACKPACK.JASS_FUNCTIONS.index(
                "UnitAddItemByIdSwapped('B30B', u)"
            ),
        )
        self.assertLess(
            BACKPACK.LUA_RUNTIME.index("if not grantGeneric then"),
            BACKPACK.LUA_RUNTIME.index(
                'UnitAddItemByIdSwapped(FourCC("B30B"), u)'
            ),
        )
        previous = BACKPACK.CURRENT_UNIVERSAL_TALENTS
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                BACKPACK.CURRENT_UNIVERSAL_TALENTS = True
                module = BACKPACK.prepare_jass_module(Path(temp_dir))
                globals_text = (module / "g.j").read_text(
                    encoding="utf-8"
                )
                self.assertIn(
                    "boolean ALAS_B30B_TALENT_FALLBACK = true",
                    globals_text,
                )
        finally:
            BACKPACK.CURRENT_UNIVERSAL_TALENTS = previous

    def test_runtime_uses_orders_to_rescue_late_heroes(self) -> None:
        self.assertIn(
            "ALAS_B30B_ORDER_TRIGGER",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertIn(
            "EVENT_PLAYER_UNIT_ISSUED_ORDER",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertIn(
            "orderTrigger",
            BACKPACK.LUA_RUNTIME,
        )
        self.assertIn(
            "EVENT_PLAYER_UNIT_ISSUED_ORDER",
            BACKPACK.LUA_RUNTIME,
        )
        self.assertIn(
            "call TriggerSleepAction(0.50)",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertIn(
            "t = CreateTimer()",
            BACKPACK.LUA_RUNTIME,
        )
        self.assertIn(
            "DestroyTimer(t)",
            BACKPACK.LUA_RUNTIME,
        )
        jass_order = BACKPACK.JASS_FUNCTIONS[
            BACKPACK.JASS_FUNCTIONS.index(
                "function ALAS_B30B_OnOrder takes"
            ):
            BACKPACK.JASS_FUNCTIONS.index(
                "function ALAS_B30B_Init takes"
            )
        ]
        self.assertLess(
            jass_order.index("IsUnitType(u, UNIT_TYPE_HERO)"),
            jass_order.index("call TriggerSleepAction(0.50)"),
        )
        self.assertLess(
            jass_order.index(
                "GetPlayerController(p) != MAP_CONTROL_USER"
            ),
            jass_order.index("call TriggerSleepAction(0.50)"),
        )
        self.assertLess(
            BACKPACK.LUA_RUNTIME.index(
                "IsUnitType(u, UNIT_TYPE_HERO)"
            ),
            BACKPACK.LUA_RUNTIME.index(
                "TimerStart(t, 0.50, false"
            ),
        )

    def test_runtime_waits_for_campaign_restore_before_initial_scan(
        self,
    ) -> None:
        self.assertIn(
            "TimerStart(CreateTimer(), 0.75, false, "
            "function ALAS_B30B_ScanInitial)",
            BACKPACK.JASS_FUNCTIONS,
        )
        self.assertIn(
            "TimerStart(CreateTimer(), 0.75, false, scanInitial)",
            BACKPACK.LUA_RUNTIME,
        )

    def test_runtime_writes_dedicated_backpack_log(self) -> None:
        for runtime in (BACKPACK.JASS_FUNCTIONS, BACKPACK.LUA_RUNTIME):
            self.assertIn("ALAS-BackpackLog.txt", runtime)
            self.assertIn("BACKPACK_ADD_OK", runtime)
            self.assertIn("BACKPACK_ADD_FAIL", runtime)
            self.assertIn('"order"', runtime)

    def test_talent_runtime_keeps_b30b_fallback_without_item_swap(
        self,
    ) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")

        self.assertIn("event=BACKPACK_WAIT_FULL", script)
        self.assertNotIn("TT_DetachBackpackSwapItem", script)
        self.assertNotIn("TT_ScheduleBackpackRestore", script)
        self.assertIn(
            "set added = UnitAddItemToSlotById(u, desiredId, oldSlot)",
            script,
        )
        self.assertIn("event=BACKPACK_FALLBACK", script)
        self.assertIn("restored=B30B", script)

    def test_talent_sync_does_not_retry_backpack_for_initialized_heroes(
        self,
    ) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        sync_start = script.index(
            "function TT_SyncPlayers takes nothing returns nothing"
        )
        sync_end = script.index("function TT_OnDamage takes", sync_start)
        sync_body = script[sync_start:sync_end]

        self.assertNotIn("TT_EnsureBackpack", sync_body)
        self.assertNotIn("HERO_WAIT_BACKPACK_SYNC", sync_body)

    def test_talent_backpack_retries_once_after_game_load(self) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        globals_text = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "g.j"
        ).read_text(encoding="utf-8")
        start = script.index(
            "function TT_HandleGameLoaded takes nothing returns nothing"
        )
        end = script.index("function TT_OnEnter takes", start)
        loaded = script[start:end]
        init_start = script.index(
            "function TT_Init takes nothing returns nothing"
        )
        init = script[init_start:]

        self.assertIn("trigger TT_LOAD_TRIGGER = null", globals_text)
        self.assertIn(
            "set TT_LOAD_RECOVERY_PENDING = true",
            loaded,
        )
        self.assertNotIn("call TT_ScanInitial()", loaded)
        self.assertNotIn("call TT_Rebuild", loaded)
        sync_start = script.index(
            "function TT_SyncPlayers takes nothing returns nothing"
        )
        sync = script[
            sync_start:script.index("function TT_OnDamage takes", sync_start)
        ]
        self.assertIn("if TT_LOAD_RECOVERY_PENDING then", sync)
        self.assertIn('call ExecuteFunc("TT_ScanInitial")', sync)
        self.assertIn("call TT_RebuildTalentTreeSwitchButtonAfterLoad()", sync)
        self.assertIn("event=GAME_LOAD_BACKPACK_SYNC", sync)
        self.assertIn(
            "call TriggerRegisterGameLoadedEventBJ(TT_LOAD_TRIGGER)",
            init,
        )
        self.assertIn(
            "call TriggerAddAction(TT_LOAD_TRIGGER, "
            "function TT_HandleGameLoaded)",
            init,
        )

    def test_talent_sync_does_not_rewrite_ability_ui_every_second(
        self,
    ) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        sync_start = script.index(
            "function TT_SyncPlayers takes nothing returns nothing"
        )
        sync_end = script.index("function TT_OnDamage takes", sync_start)
        sync_body = script[sync_start:sync_end]

        self.assertNotIn(
            "call TT_PreserveTalentNodes(u)",
            sync_body,
        )
        self.assertIn(
            "TT_SelectedTierCount(u) != "
            "TT_SELECTED_TIER_COUNT[heroIndex]",
            sync_body,
        )
        self.assertIn(
            "call TT_CaptureTalentState(u)",
            sync_body,
        )

    def test_talent_sync_does_not_write_crash_phase_trace(self) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        sync_start = script.index(
            "function TT_SyncPlayers takes nothing returns nothing"
        )
        sync_end = script.index("function TT_OnDamage takes", sync_start)
        sync_body = script[sync_start:sync_end]

        self.assertNotIn("function TT_CrashTrace takes", script)
        self.assertNotIn("TT_CRASH_TRACE_FILE", script)
        self.assertNotIn("ALAS-CrashTrail", script)
        self.assertNotIn("TT_CrashTrace", sync_body)
        self.assertNotIn("PreloadGenEnd", sync_body)

    def test_talent_runtime_restores_standard_hero_filter(
        self,
    ) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        start = script.index(
            "function TT_IsLiveHero takes unit u returns boolean"
        )
        end = script.index("function TT_HasInventoryAbility takes", start)
        live_hero = script[start:end]

        self.assertIn(
            "return IsUnitType(u, UNIT_TYPE_HERO) and "
            "GetHeroLevel(u) > 0",
            live_hero,
        )

    def test_late_selected_pet_heroes_are_registered_without_custom_orders(
        self,
    ) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")

        selected = script[
            script.index("function TT_OnSelected takes"):
            script.index("function TT_OnChat takes")
        ]
        synced = script[
            script.index("function TT_SyncPlayers takes"):
            script.index("function TT_OnDamage takes")
        ]

        self.assertIn("trigger TT_SELECT_TRIGGER = null", (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "g.j"
        ).read_text(encoding="utf-8"))
        self.assertIn(
            "TriggerRegisterAnyUnitEventBJ(TT_SELECT_TRIGGER, "
            "EVENT_PLAYER_UNIT_SELECTED)",
            script,
        )
        self.assertIn("call TT_EnsureHero(u)", selected)
        self.assertIn("event=HERO_SELECTED_CANDIDATE", selected)
        self.assertIn("event=HERO_SELECTED_SKIP", selected)
        self.assertIn("call TT_ScanSelectedHeroes()", synced)
        self.assertIn(
            "if TT_RegisteredHeroIndex(u) < 0 then\n"
            "                    call TT_EnsureHero(u)",
            script,
        )
        self.assertNotIn("TT_ORDER_TRIGGER", script)
        self.assertNotIn("function TT_OnLateOrder takes", script)

    def test_backpack_decisions_have_a_dedicated_log(self) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")

        self.assertIn("function TT_BackpackLog takes", script)
        self.assertIn(
            '"ALAS-BackpackDecision-" + I2S(TT_CAMPAIGN_CHAPTER)',
            script,
        )
        self.assertIn("event=WAIT_FULL", script)
        self.assertNotIn("event=SWAP_OK", script)
        self.assertNotIn("event=RESTORE_ROLLBACK", script)

    def test_displaced_backpack_item_restore_logic_is_reverted(
        self,
    ) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")

        self.assertNotIn("TT_ScheduleBackpackRestore", script)
        self.assertNotIn("TT_FinishBackpackRestore", script)
        self.assertNotIn("event=RESTORE_DEFERRED", script)
        self.assertNotIn("event=RESTORE_OK", script)
        self.assertNotIn("event=RESTORE_ROLLBACK", script)

    def test_universal_talents_require_inventory_ability(self) -> None:
        script = (
            INJECTOR.parents[1] / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "function TT_HasInventoryAbility takes unit u returns boolean",
            script,
        )
        self.assertIn(
            "not TT_IsLiveHero(u) or not TT_HasInventoryAbility(u)",
            script,
        )
        self.assertIn(
            "TT_HasInventoryAbility",
            (
                INJECTOR / "universal_talents.py"
            ).read_text(encoding="utf-8"),
        )


if __name__ == "__main__":
    unittest.main()
