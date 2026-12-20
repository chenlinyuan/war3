from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import jass_gate  # noqa: E402
import add_warglaive_lt30 as WGL  # noqa: E402
import alas_item_rules as ITEM_RULES  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import port_weapon_campaign as WPN  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


def _mods(entry) -> dict[object, object]:
    result: dict[object, object] = {}
    for field, kind, level, column, value, _end in entry[3]:
        decoded = (
            value.decode("utf-8", "replace")
            if kind == 3 and isinstance(value, bytes)
            else value
        )
        result[field] = decoded
        result[(field, level, column)] = decoded
    return result


def _mod_types(entry) -> dict[tuple[str, int, int], int]:
    return {
        (field, level, column): kind
        for field, kind, level, column, _value, _end in entry[3]
    }


class LostTempleWarglaiveChargeTests(unittest.TestCase):
    def test_charge_range_contract_uses_shared_1200_value(
        self,
    ) -> None:
        self.assertEqual(
            ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE,
            1200.0,
        )
        specs = {
            ident: mods
            for _base, ident, mods in WGL.warglaive_ability_specs()
        }
        charge_fields = {
            field: value
            for field, _kind, _level, _column, value in specs["A113"]
        }
        self.assertEqual(
            charge_fields["aran"],
            ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE,
        )
        ITEM.validate_charge_cast_range({"aran": 1200.0})
        with self.assertRaises(SystemExit):
            ITEM.validate_charge_cast_range({"aran": 100000.0})

    def test_lua_module_uses_prepared_warglaive_script(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            browser = work / "browser"
            browser.mkdir()
            (browser / "g.j").write_text("", encoding="utf-8")
            (browser / "f.j").write_text("", encoding="utf-8")
            WPN.build_sources(
                work,
                WPN.DEFAULT_OBJECT_SOURCE,
                {"frostmourne": "I105", "warglaive": "I106"},
                "B64B",
                trail_sources=[WPN.DEFAULT_OBJECT_SOURCE],
            )
            warglaive_dir = WPN.build_warglaive_module(work, "I106")

            module = ITEM.build_lua_module(
                work,
                browser,
                True,
                output_suffix="test",
                warglaive_dir=warglaive_dir,
            ).decode("utf-8", "replace")

        self.assertIn("function WGL_CreateAfterimage", module)
        self.assertIn("MirrorImage.ogg", module)
        self.assertIn("ValiantCharge.mdl", module)
        self.assertIn("SaveInteger(WGL_DUMMY_HT", module)
        self.assertIn("WGL_ITEM_ACTIVE = true", module)
        self.assertNotIn("consumeMana", module)

    def test_afterimage_prefers_skin_dummy_and_falls_back_to_unit_type(
        self,
    ) -> None:
        script = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        body = script[
            script.index("function WGL_CreateAfterimage takes"):
            script.index("function WGL_EnumFilter takes")
        ]

        self.assertIn("set unitType = GetUnitTypeId(u)", body)
        self.assertIn("set skinType = BlzGetUnitSkin(u)", body)
        self.assertIn(
            "set dummyType = LoadInteger(WGL_DUMMY_HT, skinType, 0)",
            body,
        )
        self.assertIn(
            "if dummyType == 0 then\n"
            "        set dummyType = LoadInteger("
            "WGL_DUMMY_HT, unitType, 0)\n"
            "        set dummyKey = unitType\n"
            "    endif",
            body,
        )

    def test_transform_forms_use_alternate_charge_animations(
        self,
    ) -> None:
        script = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        afterimage = script[
            script.index("function WGL_CreateAfterimage takes"):
            script.index("function WGL_UsesAlternateAnimations takes")
        ]
        helper = script[
            script.index("function WGL_UsesAlternateAnimations takes"):
            script.index("function WGL_EnumFilter takes")
        ]
        on_charge = script[
            script.index("function WGL_OnChargePoint takes"):
            script.index("function WGL_OnCharge takes")
        ]

        self.assertIn(
            "if LoadInteger(WGL_DUMMY_HT, dummyKey, 1) != 0 then",
            afterimage,
        )
        self.assertIn(
            'call SetUnitAnimation(trailUnit, "walk alternate")',
            afterimage,
        )
        self.assertIn(
            'call SetUnitAnimation(trailUnit, "walk")',
            afterimage,
        )
        self.assertIn(
            "HaveSavedInteger(WGL_DUMMY_HT, skinType, 1)",
            helper,
        )
        self.assertIn(
            "HaveSavedInteger(WGL_DUMMY_HT, unitType, 1)",
            helper,
        )
        self.assertIn(
            "if WGL_UsesAlternateAnimations(caster) then",
            on_charge,
        )
        self.assertIn(
            'call SetUnitAnimation(caster, "spell alternate")',
            on_charge,
        )
        self.assertIn(
            'call QueueUnitAnimation(caster, "stand alternate")',
            on_charge,
        )

    def test_command_pickup_contract_requires_wgl_sync_chain(self) -> None:
        script = b"""function WGL_OnItemEvent()
  WGL_SyncUnit(u)
  WGL_ScheduleSync(u)
end
function WGL_SyncUnit(u)
  if WGL_HasFullWarglaive(u) then
    UnitAddAbility(u, 1093742899)
    UnitMakeAbilityPermanent(u, true, 1093742899)
  end
end
TriggerRegisterAnyUnitEventBJ(itemTrigger, EVENT_PLAYER_UNIT_PICKUP_ITEM)
TriggerAddAction(itemTrigger, WGL_OnItemEvent)
"""

        self.assertTrue(ITEM._command_pickup_syncs_warglaive(script))
        for token in (
            b"WGL_ScheduleSync(u)\n",
            b"    UnitAddAbility(u, 1093742899)\n",
            b"TriggerAddAction(itemTrigger, WGL_OnItemEvent)\n",
        ):
            self.assertFalse(
                ITEM._command_pickup_syncs_warglaive(
                    script.replace(token, b"")
                ),
                token,
            )

    def test_trail_models_inherit_metamorphosis_visual_fields(
        self,
    ) -> None:
        class FakeGame:
            def table(self, kind: str) -> dict[str, dict[str, str]]:
                self.kind = kind
                return {
                    "H998": {
                        "primary": "STR",
                        "file": r"units\test\Morph.mdx",
                        "modelscale": "1.25",
                        "animprops": "alternateex",
                        "boneprops": "alternate",
                        "attachmentanimprops": "medium",
                        "attachmentlinkprops": "alternate",
                    }
                }

        models = WPN.trail_hero_models([], FakeGame())

        self.assertEqual(
            models["H998"],
            (
                r"units\test\Morph.mdx",
                1.25,
                (
                    ("uaap", "medium"),
                    ("ualp", "alternate"),
                    ("uani", "alternateex"),
                    ("ubpr", "alternate"),
                ),
            ),
        )

    def test_trail_table_uses_original_id_for_base_hero_override(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            base_override = work / "base_hero.w3u"
            base_override.write_bytes(
                DOBJ.write_objects_bytes(
                    2,
                    [
                        (
                            1,
                            "Hpal",
                            "\0\0\0\0",
                            (
                                WPN.text_mod(
                                    "umdl",
                                    r"units\custom\BaseHeroOverride.mdx",
                                ),
                            ),
                        )
                    ],
                    False,
                )
            )
            sources = WPN.build_sources(
                work,
                WPN.DEFAULT_OBJECT_SOURCE,
                {"frostmourne": "I105", "warglaive": "I106"},
                "B64B",
                trail_sources=[base_override],
            )
            module = (
                WPN.build_warglaive_module(work, "I106") / "f.j"
            ).read_text(encoding="utf-8")

            self.assertNotIn("SaveInteger(WGL_DUMMY_HT, ''", module)
            base_line = next(
                line
                for line in module.splitlines()
                if "SaveInteger(WGL_DUMMY_HT, 'Hpal'" in line
            )
            base_dummy = base_line.split(", 0, '")[1].split("'")[0]

            _unit_version, units, _unit_consumed = (
                DOBJ.read_objects_bytes(
                    sources["w3u"].read_bytes(),
                    False,
                    fname="w3u",
                    with_end=True,
                )
            )
            base_dummy_entry = next(
                entry
                for entry in units
                if entry[2].replace("\0", "") == base_dummy
            )
            self.assertEqual(
                _mods(base_dummy_entry).get("umdl"),
                r"units\custom\BaseHeroOverride.mdx",
            )

    def test_canonical_runtime_supports_five_second_charge_stun(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "function WGL_StunChargeVictim takes unit caster, "
            "unit victim, boolean sealedCharge returns nothing",
            runtime,
        )
        self.assertIn(
            "call WGL_StunChargeVictim(caster, victim, sealedCharge)",
            runtime,
        )
        self.assertIn(
            "call UnitAddAbility(dummy, stunAbility)",
            runtime,
        )
        self.assertIn("call ShowUnit(dummy, false)", runtime)
        self.assertIn(
            'call IssueImmediateOrder(dummy, "stomp")',
            runtime,
        )
        self.assertIn(
            "call UnitApplyTimedLife(dummy, 'BTLF', 0.50)",
            runtime,
        )
        self.assertIn(
            "call BlzStartUnitAbilityCooldown("
            "caster, abilityId, cooldownDuration)",
            runtime,
        )
        self.assertIn(
            "WGL_CHARGE_MIN_DISTANCE = 600.0",
            runtime_globals,
        )
        self.assertIn(
            "WGL_CHARGE_CAST_WINDOW = 1.17",
            runtime_globals,
        )
        self.assertIn(
            "if WGL_ITEM_ACTIVE then",
            runtime,
        )
        self.assertIn('call SetUnitAnimation(caster, "spell")', runtime)
        self.assertIn('call QueueUnitAnimation(caster, "stand")', runtime)
        self.assertIn(
            "function WGL_BeginChargeTick takes nothing returns nothing",
            runtime,
        )
        self.assertNotIn("ResetUnitAnimation(caster)", runtime)

    def test_charge_stops_before_unwalkable_step(self) -> None:
        script = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        charge_tick = script[
            script.index("function WGL_ChargeTick takes"):
            script.index("function WGL_BeginChargeMove takes")
        ]
        path_check = charge_tick.index(
            "if terrainMode != WGL_TERRAIN_MODE_THROUGH "
            "and IsTerrainPathable("
            "x, y, PATHING_TYPE_WALKABILITY) then"
        )
        finish = charge_tick.index("call WGL_FinishCharge(t)", path_check)
        stop_return = charge_tick.index("return", finish)
        set_x = charge_tick.index("call SetUnitX(caster, x)", path_check)

        self.assertLess(path_check, finish)
        self.assertLess(finish, stop_return)
        self.assertLess(stop_return, set_x)
        self.assertLess(
            charge_tick.index(
                "call WGL_BreakTreesOnPath("
                "previousX, previousY, x, y)"
            ),
            path_check,
        )

    def test_warglaive_runtime_has_one_canonical_source(self) -> None:
        runtime_globals, runtime_functions = WGL.load_warglaive_runtime()
        self.assertEqual(
            runtime_globals,
            (
                ROOT / "scripts" / "warglaive" / "g.j"
            ).read_text(encoding="utf-8"),
        )
        self.assertEqual(
            runtime_functions,
            (
                ROOT / "scripts" / "warglaive" / "f.j"
            ).read_text(encoding="utf-8"),
        )
        self.assertFalse(hasattr(WGL, "WGL_V3_GLOBALS"))
        self.assertFalse(hasattr(WGL, "WGL_V3_FUNCTIONS"))
        self.assertFalse(
            (ROOT / "scripts" / "warglaive" / "_combined.j").exists()
        )

    def test_terrain_mode_command_defaults_to_stop(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("integer WGL_TERRAIN_MODE_STOP = 0", runtime_globals)
        self.assertIn("integer WGL_TERRAIN_MODE_ROUTE = 1", runtime_globals)
        self.assertIn("integer WGL_TERRAIN_MODE_THROUGH = 2", runtime_globals)
        self.assertIn("integer array WGL_TERRAIN_MODES", runtime_globals)
        self.assertIn(
            "set WGL_TERRAIN_MODES[i] = WGL_TERRAIN_MODE_STOP",
            runtime,
        )
        self.assertIn(
            'TriggerRegisterPlayerChatEvent(t, Player(i), '
            '"wgl terrain", false)',
            runtime,
        )
        self.assertIn('if arg == "stop" then', runtime)
        self.assertIn('elseif arg == "route" then', runtime)
        self.assertIn('elseif arg == "through" then', runtime)
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 13, "
            "WGL_GetTerrainMode(caster))",
            runtime,
        )
        self.assertIn(
            "terrainMode != WGL_TERRAIN_MODE_THROUGH "
            "and IsTerrainPathable",
            runtime,
        )

    def test_route_mode_uses_local_clearance_checks(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "function WGL_FindRouteAngle takes real x, real y, "
            "real preferred, integer side, real step returns real",
            runtime,
        )
        self.assertIn(
            "function WGL_RoutePointClear takes real x, real y "
            "returns boolean",
            runtime,
        )
        self.assertIn("x + r", runtime)
        self.assertIn("x - r", runtime)
        self.assertIn("y + r", runtime)
        self.assertIn("y - r", runtime)
        for token in (
            "preferred + WGL_ROUTE_TURN_45",
            "preferred - WGL_ROUTE_TURN_45",
            "preferred + WGL_ROUTE_TURN_90",
            "preferred - WGL_ROUTE_TURN_90",
        ):
            self.assertIn(token, runtime)
        self.assertIn(
            "set routeSide = WGL_RouteSide(preferredAngle, chosenAngle)",
            runtime,
        )

    def test_canonical_warglaive_module_uses_accepted_charge(self) -> None:
        module = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        globals_text = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("WGL_CHARGE_MAX_DISTANCE = 1200.0", globals_text)
        self.assertIn("WGL_CHARGE_MIN_DISTANCE = 600.0", globals_text)
        self.assertIn("WGL_CHARGE_BASE_DISTANCE = 200.0", globals_text)
        self.assertIn("WGL_CHARGE_CAST_WINDOW = 1.17", globals_text)
        self.assertIn("WGL_STUN_DUMMY_TYPE = 'n100'", globals_text)
        self.assertIn("WGL_CHARGE_STUN_ABILITY = 'A11A'", globals_text)
        self.assertNotIn("WGL_CHARGE_WINDUP", globals_text)
        self.assertNotIn("WGL_CHARGE_RELEASE_WINDOW", globals_text)
        self.assertNotIn("WGL_CHARGE_RELEASE_MARGIN", globals_text)
        self.assertNotIn("WGL_CHARGE_CHANNEL_FALLBACK", globals_text)
        self.assertIn("WGL_CHARGE_COOLDOWN = 16.0", globals_text)
        self.assertIn("WGL_CHARGE_COOLDOWN", module)
        self.assertNotIn("WGL_CHARGE_DISPATCH", globals_text)
        self.assertNotIn("WGL_WindupTick", module)
        self.assertNotIn("WGL_CHARGE_WINDUP", module)
        self.assertIn(
            "function WGL_BeginChargeTick takes nothing returns nothing",
            module,
        )
        self.assertIn(
            "call WGL_BreakTreesOnPath(previousX, previousY, x, y)",
            module,
        )
        self.assertIn(
            'AddSpecialEffectTarget("Abilities\\\\Spells\\\\Human\\\\'
            'ValiantCharge\\\\ValiantCharge.mdl", caster, "origin")',
            module,
        )
        self.assertIn(
            "call SaveEffectHandle(WGL_CHARGE_HT, timerId, 9, "
            "chargeEffect)",
            module,
        )
        self.assertIn("call DestroyEffect(chargeEffect)", module)
        self.assertIn(
            'CreateSound("Abilities\\\\Spells\\\\Orc\\\\MirrorImage\\\\'
            'MirrorImage.ogg"',
            module,
        )
        self.assertIn("WGL_CreateAfterimage", module)
        self.assertNotIn("ImpaleTargetDust.mdl", module)
        self.assertNotIn("WarStompCaster.mdl", module)
        self.assertNotIn("WGL_GetItemOfType", module)
        self.assertNotIn("WGL_TRACE", module)
        self.assertNotIn("WGL_Trace", module)
        self.assertNotIn("WGL_ORDER_TRIGGER", module)
        self.assertNotIn("EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER", module)
        on_charge = module[
            module.index("function WGL_OnChargePoint takes"):
            module.index("function WGL_OnCharge takes")
        ]
        expected_order = (
            "call SetUnitPathing(caster, false)",
            "call SetUnitFacingTimed(caster, angle * bj_RADTODEG, 0.0)",
            "if WGL_ITEM_ACTIVE then",
            '        if WGL_UsesAlternateAnimations(caster) then\n'
            '            call SetUnitAnimation(caster, "spell alternate")\n'
            '            call QueueUnitAnimation(caster, "stand alternate")\n'
            "        else\n"
            '            call SetUnitAnimation(caster, "spell")\n'
            '            call QueueUnitAnimation(caster, "stand")\n'
            "        endif",
            "call PauseUnit(caster, true)",
            "call BlzStartUnitAbilityCooldown("
            "caster, abilityId, cooldownDuration)",
            "call SetUnitAcquireRange(caster, 0.0)",
            "if leadIn > 0.0 then",
            "call TimerStart(t, leadIn, false, "
            "function WGL_BeginChargeTick)",
            "call WGL_BeginChargeMove(caster, timerId)",
            "call TimerStart(t, WGL_CHARGE_INTERVAL, true, "
            "function WGL_ChargeTick)",
        )
        positions = [on_charge.index(token) for token in expected_order]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn(
            'call IssueImmediateOrder(caster, "stop")',
            on_charge,
        )
        begin = module[
            module.index("function WGL_BeginChargeMove takes"):
            module.index("function WGL_OnChargePoint takes")
        ]
        self.assertNotIn('IssueImmediateOrder(caster, "stop")', begin)
        self.assertIn(
            "call PauseUnit(caster, false)",
            module,
        )
        charge_tick = module[
            module.index("function WGL_ChargeTick takes"):
            module.index("function WGL_BeginChargeMove takes")
        ]
        self.assertIn(
            "if traveled >= chargeDistance or routeFinished then",
            charge_tick,
        )
        self.assertIn("call WGL_FinishCharge(t)", charge_tick)
        self.assertEqual(
            charge_tick.count(
                "call WGL_StunChargeVictim("
                "caster, victim, sealedCharge)"
            ),
            1,
        )
        stun = module[
            module.index("function WGL_StunChargeVictim takes"):
            module.index("function WGL_RemoveStackAbilities takes")
        ]
        self.assertIn(
            "CreateUnit(GetOwningPlayer(caster), WGL_STUN_DUMMY_TYPE, "
            "GetUnitX(victim), GetUnitY(victim), 0.0)",
            stun,
        )
        self.assertIn(
            "call UnitAddAbility(dummy, stunAbility)",
            stun,
        )
        self.assertIn("call ShowUnit(dummy, false)", stun)
        self.assertIn('call IssueImmediateOrder(dummy, "stomp")', stun)
        self.assertIn(
            "call UnitApplyTimedLife(dummy, 'BTLF', 0.50)",
            stun,
        )
        finish = module[
            module.index("function WGL_FinishCharge takes"):
            module.index("function WGL_ChargeTick takes")
        ]
        self.assertNotIn(
            'call IssueImmediateOrder(caster, "stop")',
            finish,
        )
        self.assertIn(
            "if cooldownRemaining < 1.0 then",
            finish,
        )
        self.assertIn(
            "call BlzStartUnitAbilityCooldown("
            "caster, abilityId, cooldownDuration)",
            finish,
        )
        self.assertNotIn("ResetUnitAnimation(caster)", finish)
        self.assertIn(
            "local integer unitId = LoadInteger(WGL_CHARGE_HT, "
            "timerId, 10)",
            finish,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 10, unitId)",
            module,
        )
        self.assertNotIn(
            'IssueImmediateOrder(caster, "stop")',
            module,
        )
        self.assertNotIn("WGL_EnsureChargeCooldown", module)
        self.assertNotIn("WGL_GetChargeCooldown", module)
        self.assertIn(
            "set chargeDistance = RMinBJ(WGL_CHARGE_MAX_DISTANCE, "
            "RMaxBJ(WGL_CHARGE_MIN_DISTANCE, "
            "WGL_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) "
            "* WGL_CHARGE_AGI_MULT))",
            module,
        )
        self.assertIn(
            "set leadIn = RMaxBJ(0.0, WGL_CHARGE_CAST_WINDOW - "
            "movementDuration)",
            module,
        )
        self.assertNotIn("ResetUnitAnimation(caster)", module)
        self.assertNotIn("LoadReal(WGL_COOLDOWN_HT, unitId, 9)", module)
        self.assertNotIn("BlzSetUnitAbilityCooldownRemaining", module)
        self.assertNotIn("BlzAdjustUnitAbilityCooldownRemaining", module)
        self.assertIn(
            "function WGL_OnChargePoint takes unit caster, real targetX, "
            "real targetY, boolean sealedCharge returns nothing",
            module,
        )
        self.assertNotIn("consumeMana", module)
        self.assertNotIn("BlzSetAbilityRealLevelField", module)
        self.assertNotIn("WGL_OnChargeOrder", module)
        self.assertNotIn("ThunderClapCaster.wav", module)
        self.assertIn(
            "call SetUnitFacingTimed(caster, angle * bj_RADTODEG, 0.0)",
            module,
        )

        sync = module[
            module.index("function WGL_SyncUnit takes"):
            module.index("function WGL_DeferredSync takes")
        ]
        self.assertIn(
            "if WGL_ITEM_ACTIVE then\n"
            "        if sealedActive then",
            sync,
        )
        self.assertIn(
            "call UnitAddAbility(u, WGL_SEALED_AGILITY_ABILITY)",
            sync,
        )

    def test_canonical_warglaive_module_passes_pjass(self) -> None:
        globals_text = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        functions = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        main = (
            ROOT / "scripts" / "warglaive" / "m.j"
        ).read_text(encoding="utf-8")
        assembled = (
            "globals\n"
            + globals_text
            + "\nendglobals\n"
            + functions
            + "\nfunction main takes nothing returns nothing\n"
            + main
            + "\nendfunction\n"
        )

        tool = jass_gate._tool()
        self.assertIsNotNone(tool, "pjass.exe was not found")
        reference = jass_gate._ref(tool, assembled.encode("utf-8"))
        with tempfile.TemporaryDirectory() as temp_name:
            path = Path(temp_name) / "warglaive.j"
            path.write_text(assembled, encoding="utf-8")
            rc, kinds, samples = jass_gate._diagnostics(
                str(path), tool, reference
            )
        self.assertEqual(
            rc,
            0,
            f"pjass failed: {kinds}\n" + "\n".join(samples.values()),
        )

    def test_generic_tool_pipeline_emits_charge_and_trail_table(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            custom_units = work / "custom_hero.w3u"
            custom_units.write_bytes(
                DOBJ.write_objects_bytes(
                    2,
                    [
                        (
                            1,
                            "hpal",
                            "H999",
                            (
                                WPN.text_mod(
                                    "umdl",
                                    r"units\custom\ArbitraryHero.mdx",
                                ),
                                WPN.real_mod("usca", 1.75),
                                WPN.text_mod("uani", "alternateex"),
                                WPN.text_mod("ubpr", "alternate"),
                                WPN.text_mod("uaap", "medium"),
                                WPN.text_mod("ualp", "alternate"),
                            ),
                        )
                    ],
                    False,
                )
            )
            sources = WPN.build_sources(
                work,
                WPN.DEFAULT_OBJECT_SOURCE,
                {"frostmourne": "I105", "warglaive": "I106"},
                "B64B",
                trail_sources=[custom_units],
            )
            self.assertIn("w3u", sources)

            _version, abilities, _consumed = DOBJ.read_objects_bytes(
                sources["w3a"].read_bytes(),
                True,
                fname="w3a",
                with_end=True,
            )
            a113 = next(
                entry for entry in abilities if entry[2] == "A113"
            )
            self.assertEqual(a113[1], "ANcl")
            fields = _mods(a113)
            self.assertEqual(fields["aord"], "channel")
            self.assertEqual(fields[("Ncl2", 1, 2)], 2)
            self.assertEqual(fields[("aran", 1, 0)], 1200.0)
            field_types = _mod_types(a113)
            for field in (
                ("aran", 1, 0),
                ("aare", 1, 0),
                ("Ncl1", 1, 1),
                ("Ncl4", 1, 4),
            ):
                self.assertEqual(
                    field_types.get(field),
                    2,
                    f"{field[0]} must be stored as Unreal",
                )
            self.assertEqual(fields[("acdn", 1, 0)], 16.0)
            self.assertEqual(field_types.get(("acdn", 1, 0)), 1)
            self.assertNotIn("aani", fields)

            stun = next(
                entry for entry in abilities if entry[2] == "A11A"
            )
            self.assertEqual(stun[1], "AOws")
            stun_fields = _mods(stun)
            for field, expected in (
                ("aart", ""),
                ("arar", ""),
                ("aite", 0),
                ("aher", 0),
                ("ahky", ""),
                ("arhk", ""),
                ("acat", ""),
                ("aeat", ""),
                ("amat", ""),
                (
                    "atar",
                    "ground,air,enemy,neutral,vulnerable",
                ),
                ("aare", 10.0),
                ("Wrs1", 0.0),
                ("adur", 5.0),
                ("ahdu", 5.0),
                ("acdn", 0.0),
                ("amcs", 0),
                ("alev", 1),
            ):
                self.assertEqual(stun_fields.get(field), expected)
            stun_field_types = _mod_types(stun)
            for field in (
                ("aare", 1, 0),
                ("Wrs1", 1, 1),
                ("adur", 1, 0),
                ("ahdu", 1, 0),
                ("acdn", 1, 0),
            ):
                self.assertEqual(stun_field_types.get(field), 2)

            module_dir = WPN.build_warglaive_module(work, "I106")
            module = (module_dir / "f.j").read_text(encoding="utf-8")
            self.assertIn("call SaveInteger(WGL_DUMMY_HT, '", module)
            self.assertIn(
                "call SaveInteger(WGL_DUMMY_HT, 'H999', 1, 1)",
                module,
            )
            self.assertIn(
                "call SaveInteger(WGL_DUMMY_HT, 'Hpal', 1, 0)",
                module,
            )
            custom_map_line = next(
                line
                for line in module.splitlines()
                if "'H999'" in line and "SaveInteger" in line
            )
            custom_dummy = custom_map_line.split(", 0, '")[1].split("'")[0]
            self.assertRegex(custom_dummy, r"^x\d{3}$")
            self.assertNotIn(
                "function WGL_InitDummyTable takes nothing returns nothing\n"
                "endfunction",
                module,
            )

            _unit_version, units, _unit_consumed = (
                DOBJ.read_objects_bytes(
                    sources["w3u"].read_bytes(),
                    False,
                    fname="w3u",
                    with_end=True,
                )
            )
            trail_units = [
                entry
                for entry in units
                if entry[0] == 1
                and b"charge trail "
                in str(_mods(entry).get("unam", "")).encode("utf-8")
            ]
            self.assertGreaterEqual(len(trail_units), 100)
            for entry in trail_units:
                fields = _mods(entry)
                self.assertEqual(fields.get("ufoo"), 0)
                self.assertEqual(fields.get("utyp"), "")
                self.assertEqual(fields.get("ushu"), "")
                self.assertEqual(fields.get("ushw"), 0.0)
                self.assertEqual(fields.get("ushh"), 0.0)
                self.assertEqual(fields.get("uabi"), "Aloc,Avul")
                self.assertEqual(fields.get("usei"), "")

            custom_entry = next(
                entry
                for entry in trail_units
                if entry[2].replace("\0", "") == custom_dummy
            )
            custom_fields = _mods(custom_entry)
            self.assertEqual(
                custom_fields.get("umdl"),
                r"units\custom\ArbitraryHero.mdx",
            )
            self.assertAlmostEqual(
                float(custom_fields.get("usca")), 1.75
            )
            self.assertEqual(custom_fields.get("uani"), "alternateex")
            self.assertEqual(custom_fields.get("ubpr"), "alternate")
            self.assertEqual(custom_fields.get("uaap"), "medium")
            self.assertEqual(custom_fields.get("ualp"), "alternate")


if __name__ == "__main__":
    unittest.main()
