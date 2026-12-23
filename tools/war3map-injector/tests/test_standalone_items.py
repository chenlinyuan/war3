from __future__ import annotations

import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
PJASS = ROOT / "tools" / "alas-offline" / "assets" / "pjass.exe"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_item_skill_campaign as ITEM  # noqa: E402
import port_lua_campaign_systems as LUA_PORT  # noqa: E402
import standalone_items  # noqa: E402


class StandaloneItemsTests(unittest.TestCase):
    def test_campaign_object_scope_excludes_skipped_chapters(self) -> None:
        with (
            mock.patch.object(
                standalone_items,
                "_campaign_chapter_keys",
                return_value=[
                    "Playable.w3x",
                    "ScarletCrusader05Interlude.w3x",
                ],
            ),
        ):
            selected = standalone_items._selected_campaign_chapters(
                Path("campaign.w3n"),
                ["Playable.w3x"],
            )
            with self.assertRaisesRegex(
                RuntimeError,
                "not found: missing.w3x",
            ):
                standalone_items._selected_campaign_chapters(
                    Path("campaign.w3n"),
                    ["Missing.w3x"],
                )

        self.assertEqual(selected, ["Playable.w3x"])

    def test_campaign_chapter_keys_fall_back_to_archive_listfile(self) -> None:
        class FakeArchive:
            listfile = [
                "Forsaken01.w3x",
                "Forsaken08.w3x",
                "ForsakenEnd.w3x",
                "(listfile)",
            ]

            def close(self) -> None:
                return None

        with (
            mock.patch.object(
                standalone_items.CAMP,
                "campaign_chapter_order",
                return_value=[],
            ),
            mock.patch.object(
                standalone_items.W,
                "MPQArchive",
                return_value=FakeArchive(),
            ),
        ):
            keys = standalone_items._campaign_chapter_keys(
                Path("campaign.w3n")
            )
            selected = standalone_items._selected_campaign_chapters(
                Path("campaign.w3n"),
                ["Forsaken08.w3x", "ForsakenEnd.w3x"],
            )

        self.assertEqual(
            keys,
            ["Forsaken01.w3x", "Forsaken08.w3x", "ForsakenEnd.w3x"],
        )
        self.assertEqual(
            selected,
            ["Forsaken08.w3x", "ForsakenEnd.w3x"],
        )

    def _bundle(
        self,
        work: Path,
        *,
        include_workshop: bool = True,
        include_terminal_auth: bool | None = None,
    ):
        source = (
            ROOT
            / "maps"
            / "port"
            / "lost_temple_30"
            / "LostTempleLV_BladeMaster30.w3x"
        )
        self.assertTrue(source.is_file())
        return standalone_items.prepare_bundle(
            source,
            work,
            resource_mode="gold_lumber",
            include_workshop=include_workshop,
            include_terminal_auth=include_terminal_auth,
            debug_logging=False,
        )

    def test_core_and_terminals_are_ordinary_catalog_items(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle = self._bundle(Path(temp))
            self.assertEqual(
                bundle["resource_mode"],
                "gold_lumber",
            )
            items: dict[str, str] = {}
            abilities: dict[str, str] = {}
            units: dict[str, str] = {}
            for extension, paths in bundle["object_files"].items():
                for path in paths:
                    if extension == "w3t":
                        items.update(ITEM.object_names(path, "w3t"))
                    elif extension == "w3a":
                        abilities.update(ITEM.object_names(path, "w3a"))
                    elif extension == "w3u":
                        units.update(ITEM.object_names(path, "w3u"))

        self.assertEqual(items["I1FA"], "宝库部署核心")
        self.assertEqual(items["I10B"], "Alpha 工程终端")
        self.assertEqual(items["I10D"], "卓越工程终端")
        self.assertNotIn("I210", items)
        self.assertIn("A1FA", abilities)
        self.assertIn("A1B0", abilities)
        self.assertIn("A1B9", abilities)
        self.assertIn("A1BA", abilities)
        self.assertIn("hBF0", units)
        for shop_id in (
            "hBFA",
            "hBFB",
            "hBFD",
            "hBFE",
            "hBF9",
            "hBFF",
        ):
            self.assertIn(shop_id, units)

    def test_independent_runtime_does_not_need_talents_or_backpack(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle = self._bundle(Path(temp))
            functions = "\n".join(
                (Path(script_dir) / "f.j").read_text(encoding="utf-8")
                for script_dir in bundle["script_dirs"]
            )
            globals_text = "\n".join(
                (Path(script_dir) / "g.j").read_text(encoding="utf-8")
                for script_dir in bundle["script_dirs"]
            )
            init_text = (
                Path(bundle["script_dirs"][0]) / "m.j"
            ).read_text(encoding="utf-8")

        self.assertIn("function ACS_Init takes", functions)
        self.assertIn("function EEB_RobotInit takes", functions)
        self.assertIn("function EEB_RobotPrepare takes", functions)
        self.assertIn("function EEB_ActivatePlayer takes", functions)
        self.assertIn(
            "function EET_InitTerminalAuthorization takes",
            functions,
        )
        self.assertIn(
            "function EET_InitStandaloneRuntime takes",
            functions,
        )
        self.assertIn("EET_UnitHasItem(u, 'I10D')", functions)
        self.assertIn("call EEB_ActivatePlayer(owner)", functions)
        self.assertEqual(
            init_text,
            "call EET_InitTerminalAuthorization()\n",
        )
        self.assertNotIn("call EEB_RobotInit()", init_text)
        self.assertNotIn("call EET_FireLogInit()", init_text)
        self.assertNotIn("function TT_Init takes", functions)
        self.assertNotIn("TT_", globals_text)
        self.assertNotIn("B30B", functions)
        self.assertNotIn("Z000", globals_text)

    def test_terminals_remain_available_without_workshops(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle = self._bundle(
                Path(temp),
                include_workshop=False,
                include_terminal_auth=False,
            )
            items: dict[str, str] = {}
            functions = ""
            for extension, paths in bundle["object_files"].items():
                if extension != "w3t":
                    continue
                for path in paths:
                    items.update(ITEM.object_names(path, "w3t"))
            for script_dir in bundle["script_dirs"]:
                functions += (Path(script_dir) / "f.j").read_text(
                    encoding="utf-8"
                )
            init_text = (
                Path(bundle["script_dirs"][0]) / "m.j"
            ).read_text(encoding="utf-8")

        self.assertIn("I10B", items)
        self.assertIn("I10D", items)
        self.assertNotIn("I1FA", items)
        self.assertIn("function EEB_RobotInit takes", functions)
        self.assertIn("function EET_InitStandaloneRuntime takes", functions)
        self.assertNotIn("function ACS_Init takes", functions)
        self.assertNotIn(
            "function EET_InitTerminalAuthorization takes",
            functions,
        )
        self.assertEqual(
            init_text,
            "call EET_InitStandaloneRuntime()\n",
        )

    def test_terminals_keep_independent_auth_with_talents(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle = self._bundle(
                Path(temp),
                include_workshop=False,
                include_terminal_auth=True,
            )
            functions = ""
            for script_dir in bundle["script_dirs"]:
                functions += (Path(script_dir) / "f.j").read_text(
                    encoding="utf-8"
                )

        self.assertIn(
            "function EET_InitTerminalAuthorization takes",
            functions,
        )
        self.assertNotIn("function ACS_Init takes", functions)

    def test_standalone_runtime_transpiles_for_lua_maps(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            bundle = self._bundle(work, include_workshop=True)
            combined = standalone_items.combine_script_dirs(
                work / "combined",
                bundle["script_dirs"],
            )
            source = (
                "globals\n"
                + (combined / "g.j").read_text(encoding="utf-8")
                + "\nendglobals\n"
                + (combined / "f.j").read_text(encoding="utf-8")
                + "\nfunction main takes nothing returns nothing\n"
                + "endfunction\n"
            )
            lua = LUA_PORT.transpile(source, "standalone-items-test")

        self.assertIn("ACS_Init", lua)
        self.assertIn("EEB_RobotInit", lua)
        self.assertIn("EET_InitTerminalAuthorization", lua)

    def test_engineering_runtime_activates_heavy_events_on_demand(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle = self._bundle(Path(temp))
            engineering = Path(bundle["script_dirs"][0])
            functions = (engineering / "f.j").read_text(encoding="utf-8")
            init_text = (engineering / "m.j").read_text(encoding="utf-8")
            globals_text = (engineering / "g.j").read_text(encoding="utf-8")

        prepare_start = functions.index("function EEB_RobotPrepare takes")
        prepare_end = functions.index("endfunction", prepare_start)
        prepare = functions[prepare_start:prepare_end]
        activate_start = functions.index("function EEB_ActivatePlayer takes")
        activate_end = functions.index("endfunction", activate_start)
        activate = functions[activate_start:activate_end]

        self.assertNotIn("TriggerRegisterPlayerUnitEvent(", prepare)
        self.assertNotIn("TriggerRegisterPlayerStateEvent(", prepare)
        self.assertNotIn("TimerStart(EEB_OvertimeTimer", prepare)
        self.assertIn("call EEB_RobotPrepare()", activate)
        self.assertIn(
            "EVENT_PLAYER_UNIT_ISSUED_TARGET_ORDER",
            activate,
        )
        self.assertIn("TriggerRegisterPlayerStateEvent(", activate)
        self.assertIn("TimerStart(EEB_OvertimeTimer", activate)
        self.assertIn("boolean EEB_CoreReady = false", globals_text)
        self.assertIn("boolean array EEB_PlayerEventReady", globals_text)
        self.assertIn(
            "boolean EET_ENGINEERING_RUNTIME_STARTED = false",
            globals_text,
        )
        self.assertIn(
            "function EET_SyncPreplacedEngineeringUnits takes",
            functions,
        )
        self.assertIn("EEB_IsRobotType(unitType)", functions)
        self.assertIn("EET_IsFireTowerType(unitType)", functions)
        self.assertIn(
            "call EET_SyncPreplacedEngineeringUnits()",
            functions,
        )
        self.assertNotIn("call EEB_RobotInit()", init_text)
        self.assertNotIn("call EET_FireLogInit()", init_text)

    def test_standalone_runtime_compiles_in_both_activation_modes(self) -> None:
        common = DOCTOR / "doctor" / "ref" / "3.0" / "common.j"
        blizzard = DOCTOR / "doctor" / "ref" / "3.0" / "blizzard.j"
        for include_terminal_auth in (True, False):
            with (
                self.subTest(include_terminal_auth=include_terminal_auth),
                tempfile.TemporaryDirectory() as temp,
            ):
                work = Path(temp)
                bundle = self._bundle(
                    work / "bundle",
                    include_workshop=False,
                    include_terminal_auth=include_terminal_auth,
                )
                engineering = Path(bundle["script_dirs"][0])
                source = (
                    "globals\n"
                    + (engineering / "g.j").read_text(encoding="utf-8")
                    + "\nendglobals\n"
                    + (engineering / "f.j").read_text(encoding="utf-8")
                    + "\nfunction main takes nothing returns nothing\n"
                    + (engineering / "m.j").read_text(encoding="utf-8")
                    + "endfunction\n"
                )
                script = work / "standalone.j"
                script.write_text(source, encoding="utf-8")
                result = subprocess.run(
                    [
                        str(PJASS),
                        str(common),
                        str(blizzard),
                        str(script),
                    ],
                    capture_output=True,
                    check=False,
                )
                output = (
                    result.stdout + result.stderr
                ).decode("utf-8", "replace")
                self.assertEqual(result.returncode, 0, output)


class IndependentEquipmentContractTests(unittest.TestCase):
    def test_tool_injects_independent_objects_in_every_build_path(self) -> None:
        offline = (
            ROOT
            / "tools"
            / "alas-offline"
            / "offline_core.py"
        ).read_text(encoding="utf-8")
        campaign = (
            INJECTOR / "port_alas_jass_campaign.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "standalone_bundle = STANDALONE_ITEMS.prepare_bundle(",
            offline,
        )
        self.assertIn(
            'include_workshop=not self.universal_talents',
            offline,
        )
        self.assertIn(
            "include_terminal_auth=not self.talent_engineering",
            offline,
        )
        self.assertIn(
            "chapters=(\n                injected_chapters",
            offline,
        )
        self.assertIn(
            'work / "standalone-items" / "campaign-scripts"',
            offline,
        )
        self.assertNotIn(
            'build_work / "standalone-items" / "campaign-scripts"',
            offline,
        )
        self.assertIn('"--browser-object"', campaign)
        self.assertIn('for extension in ("w3a", "w3t"):', campaign)
        self.assertIn(
            '"w3a", "w3t", "w3h", "w3u", "w3q"',
            campaign,
        )
        self.assertIn(
            'for extension in ("w3a", "w3t", "w3u", "w3h", "w3q"):',
            campaign,
        )

    def test_jass_map_catalog_has_runtime_entry_points(self) -> None:
        map_source = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")
        browser_source = (
            INJECTOR / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")
        compat = (
            INJECTOR / "reforged_compat.j"
        ).read_text(encoding="utf-8")
        self.assertIn("ITEM.prepare_jass_load_sync(work)", map_source)
        self.assertIn('BROWSER_DIR / "m.j"', browser_source)
        self.assertIn("ABILITY_ILF_GOLD_CAPACITY", compat)
        self.assertIn("ABILITY_ILF_LUMBER_CAPACITY", compat)

    def test_warglaive_charge_runtime_has_no_full_item_gate(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        self.assertNotIn(
            "if not sealedCharge and not WGL_HasFullWarglaive(caster)",
            runtime,
        )
        self.assertNotIn(
            "if fullOrder and not WGL_HasFullWarglaive(caster)",
            runtime,
        )
        self.assertIn("LoadBoolean(WGL_SKILL_GRANT_HT, unitId, 0)", runtime)
        self.assertIn(
            "RemoveSavedBoolean(WGL_SKILL_GRANT_HT, unitId, 0)",
            runtime,
        )

    def test_death_finger_is_independent_without_hand_item(self) -> None:
        runtime = (
            ROOT / "scripts" / "wings" / "f.j"
        ).read_text(encoding="utf-8")
        start = runtime.index("function WG_OnFinger takes")
        end = runtime.index("endfunction", start)
        handler = runtime[start:end]
        self.assertNotIn("if not WG_HasHandItem(caster) then", handler)
        self.assertIn(
            "if abilityId == WG_SEALED_FINGER_ABILITY and "
            "not WG_HasSealedHandItem(caster) then",
            handler,
        )
        self.assertIn(
            "call SaveBoolean(wg_handSkillGrantTable, key, 0, true)",
            runtime,
        )
        self.assertIn(
            "call RemoveSavedBoolean(wg_handSkillGrantTable, key, 0)",
            runtime,
        )
        self.assertNotIn(
            "BlzUnitDisableAbility(u, WG_FINGER_ABILITY",
            runtime,
        )

    def test_frost_stomp_is_independent_without_frostmourne(self) -> None:
        runtime = (
            ROOT / "scripts" / "frostmourne" / "f.j"
        ).read_text(encoding="utf-8")
        for marker in (
            "function FR_CastStomp takes",
            "function FR_OnStompCast takes",
        ):
            start = runtime.index(marker)
            end = runtime.index("endfunction", start)
            block = runtime[start:end]
            self.assertNotIn("FR_HasItem(caster)", block)
        self.assertIn(
            "call SaveBoolean(fr_skill_grant_table, key, 0, true)",
            runtime,
        )
        self.assertIn(
            "call RemoveSavedBoolean(fr_skill_grant_table, key, 0)",
            runtime,
        )

    def test_full_artifacts_no_longer_drop_each_other(self) -> None:
        browser_builder = (
            INJECTOR / "build_fj.py"
        ).read_text(encoding="utf-8")
        wings = (
            ROOT / "scripts" / "wings" / "f.j"
        ).read_text(encoding="utf-8")
        talents = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        expected = (
            "return itemId == 'I107' or itemId == 'I108' "
            "or itemId == 'I109'"
        )
        self.assertIn(expected, browser_builder)
        self.assertIn(expected, wings)
        self.assertIn(
            "function TT_HasExclusiveArtifact takes unit u returns boolean\n"
            "    return TT_InventoryCountAll(u, 'I107') > 0 or "
            "TT_InventoryCountAll(u, 'I108') > 0 or "
            "TT_InventoryCountAll(u, 'I109') > 0",
            talents,
        )
        self.assertIn(
            "GetUnitAbilityLevel(h, 'T503') > 0 or "
            "TT_InventoryCountAll(h, 'I10D') > 0",
            talents,
        )
        self.assertIn(
            "GetUnitAbilityLevel(u, 'T503') > 0 or "
            "TT_InventoryCountAll(u, 'I10D') > 0",
            talents,
        )

    def test_fallen_wing_runtime_uses_holder_cache(self) -> None:
        runtime = (
            ROOT / "scripts" / "wings" / "f.j"
        ).read_text(encoding="utf-8")
        globals_text = (
            ROOT / "scripts" / "wings" / "g.j"
        ).read_text(encoding="utf-8")
        aura_start = runtime.index(
            "function WG_HasFallenAuraNear takes"
        )
        aura_end = runtime.index("endfunction", aura_start)
        aura = runtime[aura_start:aura_end]
        vamp_start = runtime.index("function WG_OnRangedVamp takes")
        vamp_end = runtime.index("endfunction", vamp_start)
        vamp = runtime[vamp_start:vamp_end]

        self.assertIn("group wg_fallenGroup = null", globals_text)
        self.assertIn("function WG_SyncFallenHolder takes", runtime)
        self.assertIn("function WG_FallenAuraCandidate takes", runtime)
        self.assertIn("ForGroup(wg_fallenGroup", aura)
        self.assertNotIn("GroupEnumUnitsInRange(", aura)
        self.assertNotIn("CreateGroup()", aura)
        self.assertIn(
            "if wg_fallenGroup == null or "
            "BlzGroupGetSize(wg_fallenGroup) <= 0 then",
            vamp,
        )
        self.assertLess(
            vamp.index("BlzGroupGetSize(wg_fallenGroup)"),
            vamp.index("GetEventDamageSource()"),
        )
        self.assertIn("call WG_SyncFallenHolder(u)", runtime)


if __name__ == "__main__":
    unittest.main()
