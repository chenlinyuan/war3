from __future__ import annotations

import io
import re
import struct
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import jass_gate  # noqa: E402
import add_warglaive_lt30 as WGL  # noqa: E402
import alas_item_rules as ITEM_RULES  # noqa: E402
import generate_warglaive_building_footprints as BUILDING_FOOTPRINTS  # noqa: E402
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


def _real_constant(source: str, name: str) -> float:
    match = re.search(
        rf"\breal\s+{re.escape(name)}\s*=\s*(-?\d+(?:\.\d+)?)",
        source,
    )
    if match is None:
        raise AssertionError(f"missing real constant {name}")
    return float(match.group(1))


def _mdx_with_sequences(*entries: object) -> bytes:
    records = []
    for entry in entries:
        if isinstance(entry, str):
            name = entry
            duration_ms = 1000
            non_looping = True
        else:
            name, duration_ms, non_looping = entry
        encoded = name.encode("latin1")
        record = bytearray(encoded + b"\0" * (80 - len(encoded)) + b"\0" * 52)
        struct.pack_into("<II", record, 80, 0, int(duration_ms))
        struct.pack_into("<I", record, 92, 1 if non_looping else 0)
        records.append(bytes(record))
    body = b"".join(records)
    return b"MDLXSEQS" + struct.pack("<I", len(body)) + body


def _full_charge_budget(source: str, agility: int) -> float:
    base = _real_constant(source, "WGL_CHARGE_BASE_DISTANCE")
    mult = _real_constant(source, "WGL_CHARGE_AGI_MULT")
    minimum = _real_constant(source, "WGL_CHARGE_MIN_DISTANCE")
    maximum = _real_constant(source, "WGL_CHARGE_MAX_DISTANCE")
    return min(maximum, max(minimum, base + agility * mult))


def _sealed_charge_budget(source: str, agility: int) -> float:
    base = _real_constant(source, "WGL_SEALED_CHARGE_BASE_DISTANCE")
    mult = _real_constant(source, "WGL_SEALED_CHARGE_AGI_MULT")
    maximum = _real_constant(source, "WGL_SEALED_CHARGE_MAX_DISTANCE")
    return min(maximum, base + agility * mult)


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

    def test_charge_distance_budget_preserves_route_planning_scope(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "real WGL_CHARGE_MAX_DISTANCE = 3000.0",
            runtime_globals,
        )
        self.assertIn(
            "real WGL_SEALED_CHARGE_AGI_MULT = 5.0",
            runtime_globals,
        )
        self.assertEqual(
            _full_charge_budget(runtime_globals, 100),
            1200.0,
        )
        self.assertEqual(
            _full_charge_budget(runtime_globals, 200),
            2200.0,
        )
        self.assertEqual(
            _full_charge_budget(runtime_globals, 280),
            3000.0,
        )
        self.assertEqual(
            _full_charge_budget(runtime_globals, 500),
            3000.0,
        )
        self.assertEqual(
            _sealed_charge_budget(runtime_globals, 50),
            650.0,
        )
        self.assertEqual(
            _sealed_charge_budget(runtime_globals, 80),
            800.0,
        )
        self.assertEqual(
            _sealed_charge_budget(runtime_globals, 150),
            800.0,
        )
        self.assertEqual(
            ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE,
            1200.0,
        )

        on_charge_point = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnChargeOrder takes")
        ]
        self.assertIn(
            "if WGL_IsRouteMode(terrainMode) then\n"
            "        set planningDistance = "
            "WGL_CHARGE_PLANNING_DISTANCE\n"
            "    else\n"
            "        set planningDistance = chargeDistance\n"
            "    endif",
            on_charge_point,
        )
        self.assertNotIn(
            "set planningDistance = RMaxBJ",
            on_charge_point,
        )

        route_length = 1800.0
        self.assertFalse(
            route_length <= _full_charge_budget(runtime_globals, 100),
        )
        self.assertTrue(
            route_length <= _full_charge_budget(runtime_globals, 200),
        )
        stage1 = runtime[
            runtime.index("function WGL_RouteStage1Done takes"):
            runtime.index("function WGL_RouteStage2Start takes")
        ]
        self.assertIn(
            "if WGL_PLAN_PATH_LENGTH <= "
            "WGL_PLAN_CHARGE_DISTANCE + 0.5 then",
            stage1,
        )
        self.assertIn(
            "call WGL_RouteTruncatePath(WGL_PLAN_CHARGE_DISTANCE)",
            stage1,
        )

    def test_status_control_checks_keep_existing_charge_behavior(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        for constant in (
            "integer WGL_CHARGE_STATE_NONE = 0",
            "integer WGL_CHARGE_STATE_CASTING = 1",
            "integer WGL_CHARGE_STATE_CHARGING = 2",
        ):
            self.assertIn(constant, runtime_globals)
        self.assertNotIn("WGL_BeginChargeTick", runtime)

        charge_tick = runtime[
            runtime.index("function WGL_ChargeTick takes"):
            runtime.index("function WGL_BeginChargeMove takes")
        ]
        self.assertIn(
            "IsUnitType(caster, UNIT_TYPE_STUNNED) or "
            "IsUnitPaused(caster)",
            charge_tick,
        )
        self.assertIn('"INTERRUPTED"', charge_tick)
        for unsupported_control in (
            "WGL_IsChargeCastInterrupted",
            "UNIT_TYPE_SNARED",
            "BNsi",
            "BNdo",
            "BNdi",
        ):
            self.assertNotIn(unsupported_control, runtime)
        self.assertNotIn("ResetUnitAnimation", charge_tick)

        complete = runtime[
            runtime.index("function WGL_CompleteChargePlan takes"):
            runtime.index("function WGL_RouteJobDiscard takes")
        ]
        self.assertIn(
            "call BlzStartUnitAbilityCooldown("
            "caster, abilityId, cooldownDuration)",
            complete,
        )
        finish = runtime[
            runtime.index("function WGL_FinishCharge takes"):
            runtime.index("function WGL_CancelChargeForUnit takes")
        ]
        self.assertIn("if cooldownRemaining < 1.0 then", finish)
        self.assertIn(
            "call BlzStartUnitAbilityCooldown("
            "caster, abilityId, cooldownDuration)",
            finish,
        )
        self.assertIn(
            "if WGL_AgilityNode(caster, 'T609') and hitGroup != null then",
            finish,
        )
        self.assertIn(
            "SetUnitState(caster, UNIT_STATE_MANA",
            finish,
        )
        self.assertIn("BlzEndUnitAbilityCooldown", finish)
        self.assertNotIn("BlzSetUnitAbilityCooldownRemaining", finish)
        self.assertNotIn("BlzAdjustUnitAbilityCooldownRemaining", finish)

    def test_movement_phase_unpauses_for_orders_without_control_changes(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        begin = runtime[
            runtime.index("function WGL_CompleteChargePlan takes"):
            runtime.index("function WGL_RouteJobDiscard takes")
        ]
        release = runtime[
            runtime.index("function WGL_ReleaseChargeUnit takes"):
            runtime.index("function WGL_IsRouteMode takes")
        ]

        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 42, "
            "WGL_CHARGE_STATE_CHARGING)",
            begin,
        )
        self.assertIn(
            "call WGL_SetChargeState(caster, "
            "WGL_CHARGE_STATE_CHARGING)",
            begin,
        )
        self.assertIn("call PauseUnit(caster, false)", begin)
        self.assertIn("call WGL_IssueChargeInternalStop(caster)", begin)
        self.assertLess(
            begin.index("WGL_CHARGE_STATE_CHARGING"),
            begin.index("call PauseUnit(caster, false)"),
        )
        self.assertIn(
            "if LoadInteger(WGL_CHARGE_HT, timerId, 44) != 0 then",
            release,
        )
        self.assertIn("call PauseUnit(caster, false)", release)
        self.assertNotIn("UnitRemoveBuffs", runtime)
        self.assertNotIn("UnitAddAbility(caster, 'Avul')", runtime)
        self.assertNotIn("SetUnitInvulnerable(caster,", runtime)
        self.assertNotIn("BlzTriggerRegisterPlayerKeyEvent", runtime)

    def test_player_stop_and_hold_cancel_only_in_movement_stage(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        immediate = runtime[
            runtime.index("function WGL_OnChargeImmediateOrder takes"):
            runtime.index("function WGL_OnCharge takes")
        ]
        point_and_target = runtime[
            runtime.index("function WGL_OnChargeOrder takes"):
            runtime.index("function WGL_OnChargeImmediateOrder takes")
        ]
        guard = runtime[
            runtime.index("function WGL_IssueChargeInternalStop takes"):
            runtime.index("function WGL_CancelChargePlanWatchdog takes")
        ]

        self.assertIn('OrderId("stop")', immediate)
        self.assertIn('OrderId("holdposition")', immediate)
        self.assertIn(
            "chargeState == WGL_CHARGE_STATE_CHARGING and "
            "(orderId == stopOrderId or orderId == holdOrderId)",
            immediate,
        )
        self.assertIn("call WGL_FinishCharge(t)", immediate)
        self.assertIn(
            "call WGL_IssueChargeInternalStop(caster)",
            immediate,
        )
        for control_gate in (
            "WGL_IsChargeCastInterrupted",
            "UNIT_TYPE_STUNNED",
            "UNIT_TYPE_SNARED",
            "BNsi",
        ):
            self.assertNotIn(control_gate, immediate)

        self.assertIn("chargeState != WGL_CHARGE_STATE_NONE", point_and_target)
        self.assertIn(
            "call WGL_IssueChargeInternalStop(caster)",
            point_and_target,
        )
        self.assertNotIn("call WGL_FinishCharge(t)", point_and_target)
        self.assertNotIn("WGL_IsChargeCastInterrupted", point_and_target)

        self.assertIn(
            "call SaveReal(WGL_ORDER_GUARD_HT, GetHandleId(caster), 0, guardUntil)",
            guard,
        )
        self.assertIn(
            'call IssueImmediateOrder(caster, "stop")',
            guard,
        )
        self.assertIn(
            "call RemoveSavedReal(WGL_ORDER_GUARD_HT, unitId, 0)",
            immediate,
        )
        self.assertIn(
            "if TimerGetElapsed(WGL_COOLDOWN_CLOCK) <= guardUntil then",
            immediate,
        )
        self.assertNotIn("previousGuard", guard)
        for token in (
            "call TriggerRegisterAnyUnitEventBJ("
            "WGL_IMMEDIATE_ORDER_TRIGGER, "
            "EVENT_PLAYER_UNIT_ISSUED_ORDER)",
            "call TriggerRegisterAnyUnitEventBJ(WGL_ORDER_TRIGGER, "
            "EVENT_PLAYER_UNIT_ISSUED_TARGET_ORDER)",
        ):
            self.assertIn(token, runtime)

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
        self.assertNotIn("MirrorImage.ogg", module)
        self.assertNotIn("local sound rushSound", module)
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
            script.index("function WGL_ChargeAnimationName takes")
        ]
        animation = script[
            script.index("function WGL_ChargeAnimationName takes"):
            script.index("function WGL_EnumFilter takes")
        ]
        cast_animation = script[
            script.index("function WGL_PlayChargeCastAnimation takes"):
            script.index("function WGL_EnumFilter takes")
        ]
        on_charge = script[
            script.index("function WGL_CompleteChargePlan takes"):
            script.index("function WGL_RouteJobDiscard takes")
        ]

        self.assertIn(
            "if LoadInteger(WGL_DUMMY_HT, dummyKey, 1) != 0 then",
            afterimage,
        )
        self.assertIn(
            'call SetUnitAnimation(trailUnit, "stand alternate")',
            afterimage,
        )
        self.assertIn(
            'call SetUnitAnimation(trailUnit, "stand")',
            afterimage,
        )
        self.assertNotIn('SetUnitAnimation(trailUnit, "walk', afterimage)
        self.assertIn(
            "HaveSavedInteger(WGL_DUMMY_HT, skinType, 1)",
            helper,
        )
        self.assertIn(
            "HaveSavedInteger(WGL_DUMMY_HT, unitType, 1)",
            helper,
        )
        self.assertIn(
            "if skinType != 0 and HaveSavedString("
            "WGL_DUMMY_HT, skinType, 2) then",
            animation,
        )
        self.assertIn(
            "elseif HaveSavedString(WGL_DUMMY_HT, unitType, 2) then",
            animation,
        )
        self.assertIn("return animation", animation)
        self.assertIn('return "attack"', animation)
        self.assertNotIn("WGL_ITEM_ACTIVE", cast_animation)
        self.assertNotIn("WGL_HasFullWarglaive", cast_animation)
        self.assertNotIn("WGL_SEALED_CHARGE_ABILITY", cast_animation)
        self.assertIn(
            "call SetUnitAnimation(caster, chargeAnimation)",
            cast_animation,
        )
        self.assertIn(
            'set followAnimation = "stand alternate"',
            cast_animation,
        )
        self.assertIn(
            "call QueueUnitAnimation(caster, followAnimation)",
            cast_animation,
        )
        self.assertIn(
            'if SubString(chargeAnimation, 0, 4) == "walk" then',
            cast_animation,
        )
        self.assertIn(
            "call SetUnitTimeScale("
            "caster, WGL_CHARGE_WALK_TIME_SCALE)",
            cast_animation,
        )
        self.assertIn(
            "call WGL_PlayChargeCastAnimation(caster)",
            on_charge,
        )
        self.assertNotIn("WGL_ShouldQueueChargeWalk", script)
        self.assertNotIn("WGL_ChargeWalkAnimationName", script)
        finish = script[
            script.index("function WGL_FinishCharge takes"):
            script.index("function WGL_CancelChargeForUnit takes")
        ]
        self.assertIn(
            "call WGL_RestoreChargeStandAnimation(caster)",
            finish,
        )
        restore_animation = script[
            script.index(
                "function WGL_RestoreChargeStandAnimation takes"
            ):
            script.index("function WGL_EnumFilter takes")
        ]
        self.assertIn(
            "call SetUnitTimeScale(caster, 1.0)",
            restore_animation,
        )
        activate = script[
            script.index("function WGL_RouteJobActivate takes"):
            script.index("function WGL_RouteJobSetup takes")
        ]
        self.assertNotIn(
            "WGL_PlayChargeCastAnimation",
            activate,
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

    def test_charge_animation_prefers_requested_order(
        self,
    ) -> None:
        self.assertEqual(
            WPN._charge_animation_from_mdx(
                _mdx_with_sequences(
                    ("attack slam", 1133, True),
                    ("spell", 1500, True),
                    ("walk", 800, False),
                )
            ),
            "walk",
        )
        self.assertEqual(
            WPN._charge_animation_from_mdx(
                _mdx_with_sequences(
                    ("stand ready", 1000, False),
                    ("attack slam", 1133, True),
                )
            ),
            "attack slam",
        )
        self.assertEqual(
            WPN._charge_animation_from_mdx(
                _mdx_with_sequences(
                    ("attack slam", 1133, True),
                    ("spell", 1500, True),
                )
            ),
            "spell",
        )
        self.assertEqual(
            WPN._charge_animation_from_mdx(
                _mdx_with_sequences("attack", "stand ready", "stand")
            ),
            "stand ready",
        )
        self.assertEqual(
            WPN._charge_animation_from_mdx(
                _mdx_with_sequences("attack", "stand")
            ),
            "stand",
        )
        self.assertEqual(
            WPN._charge_animation_from_mdx(b"not a model"),
            "attack",
        )
        self.assertEqual(
            WPN._charge_animation_from_mdx(
                _mdx_with_sequences(
                    ("spell", 1500, True),
                    ("spell alternate", 1200, True),
                    ("walk", 800, False),
                    ("walk alternate", 700, False),
                ),
                True,
            ),
            "walk alternate",
        )

    def test_charge_animation_reads_map_imported_models(
        self,
    ) -> None:
        model = r"war3mapImported\CustomChargeHero.mdx"
        data = _mdx_with_sequences(
            ("spell", 1600, True),
            ("attack slam", 1133, True),
            ("walk", 750, False),
        )

        class FakeArchive:
            def __init__(self, _path: str) -> None:
                pass

            def read_file(self, name: str) -> bytes | None:
                expected = model.replace("/", "\\").casefold()
                if name.replace("/", "\\").casefold() == expected:
                    return data
                return None

            def close(self) -> None:
                pass

        with mock.patch.object(
            WPN.W, "MPQArchive", FakeArchive
        ):
            loaded = WPN._read_packaged_models(
                [model],
                [Path("source.w3x")],
            )

        self.assertEqual(
            loaded[WPN._model_lookup_key(model)],
            data,
        )
        self.assertEqual(
            WPN._charge_animation_from_mdx(
                loaded[WPN._model_lookup_key(model)]
            ),
            "walk",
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
            "WGL_CHARGE_WALK_TIME_SCALE = 2.0",
            runtime_globals,
        )
        self.assertNotIn("WGL_CHARGE_MIN_WALK_TIME", runtime_globals)
        self.assertNotIn("WGL_CHARGE_CAST_WINDOW", runtime_globals)
        self.assertNotIn("WGL_CHARGE_MIN_CAST_TIME", runtime_globals)
        self.assertIn(
            "call SetUnitAnimation(caster, chargeAnimation)",
            runtime,
        )
        self.assertIn(
            "set chargeAnimation = WGL_ChargeAnimationName(caster)",
            runtime,
        )
        self.assertIn(" anim=", runtime)
        self.assertIn("call QueueUnitAnimation(caster, followAnimation)", runtime)
        self.assertIn(
            'if SubString(chargeAnimation, 0, 4) == "walk" then',
            runtime,
        )
        self.assertIn(
            "call SetUnitTimeScale("
            "caster, WGL_CHARGE_WALK_TIME_SCALE)",
            runtime,
        )
        cast_animation = runtime[
            runtime.index("function WGL_PlayChargeCastAnimation takes"):
            runtime.index("function WGL_EnumFilter takes")
        ]
        self.assertNotIn("WGL_ITEM_ACTIVE", cast_animation)
        self.assertNotIn("WGL_ShouldQueueChargeWalk", runtime)
        self.assertNotIn("WGL_ChargeWalkAnimationName", runtime)
        self.assertNotIn("WGL_BeginChargeTick", runtime)
        self.assertNotIn("ResetUnitAnimation(caster)", runtime)

    def test_charge_uses_shared_segment_geometry_before_moving(self) -> None:
        script = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        charge_tick = script[
            script.index("function WGL_ChargeTick takes"):
            script.index("function WGL_BeginChargeMove takes")
        ]
        route_check = charge_tick.index(
            "if terrainMode != WGL_TERRAIN_MODE_THROUGH and not "
            "WGL_RouteSegmentClear(previousX, previousY, x, y) then"
        )
        direct_check = charge_tick.index(
            "if not WGL_PathingSegmentClear("
            "previousX, previousY, x, y) then"
        )
        set_x = charge_tick.index("call SetUnitX(caster, x)")
        self.assertLess(
            charge_tick.index(
                "call WGL_BreakTreesOnPath("
                "previousX, previousY, x, y)"
            ),
            route_check,
        )
        self.assertLess(route_check, set_x)
        self.assertLess(direct_check, set_x)
        self.assertNotIn(
            "IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY)",
            charge_tick,
        )

    def test_charge_uses_baked_building_footprint_grid(self) -> None:
        script = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        charge_tick = script[
            script.index("function WGL_ChargeTick takes"):
            script.index("function WGL_BeginChargeMove takes")
        ]
        self.assertIn(
            "real WGL_BUILDING_SCAN_RADIUS = 384.0",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_BUILDING_GRID_MAX_CELLS = 60000",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_BUILDING_FOOTPRINT_MAX_HEIGHT = 20",
            runtime_globals,
        )
        self.assertIn(
            "integer array WGL_BUILDING_BLOCK_GRID",
            runtime_globals,
        )
        self.assertIn(
            "function WGL_BuildingFootprintBlocked takes integer pattern, "
            "integer column, integer row returns boolean",
            script,
        )
        self.assertIn(
            "function WGL_LoadBuildingBlocks takes real startX, "
            "real startY, real travelRadius returns nothing",
            script,
        )
        self.assertIn(
            "function WGL_BuildingPointBlocked takes real x, "
            "real y returns boolean",
            script,
        )
        self.assertIn(
            "call GroupEnumUnitsInRect(structures, area, condition)",
            script,
        )
        self.assertIn(
            "set WGL_BUILDING_BLOCK_GRID[index] = "
            "WGL_BUILDING_GRID_STAMP",
            script,
        )
        self.assertIn(
            "not WGL_BuildingPointBlocked(worldX, worldY)",
            script,
        )
        self.assertIn(
            "not WGL_RouteSegmentClear(previousX, previousY, x, y)",
            charge_tick,
        )
        self.assertIn(
            "elseif blockedByPathing then",
            charge_tick,
        )
        self.assertIn(
            'call WGL_LogRouteStop(t, "STEP_BLOCKED", x, y)',
            charge_tick,
        )
        self.assertIn(
            "elseif traveled >= chargeDistance or "
            "blockedByPathing or blockedByTree then",
            charge_tick,
        )
        self.assertNotIn("WGL_STRUCTURE_", runtime_globals)
        self.assertNotIn("WGL_StructureMoveRatio", script)
        self.assertNotIn("WGL_StructureBlocksPoint", script)
        self.assertNotIn("WGL_PathMarkStructures", script)
        self.assertIn("// BEGIN GENERATED BUILDING FOOTPRINTS", script)
        self.assertIn("// END GENERATED BUILDING FOOTPRINTS", script)
        self.assertIn(
            "set WGL_BUILDING_FOOTPRINT_PATTERN_COUNT = 29",
            script,
        )
        self.assertIn("set WGL_BUILDING_FOOTPRINT_WIDTH[1] = 10", script)
        self.assertIn("set WGL_BUILDING_FOOTPRINT_HEIGHT[1] = 10", script)
        self.assertIn("set WGL_BUILDING_FOOTPRINT_ROWS[20] = 0", script)
        self.assertIn("set WGL_BUILDING_FOOTPRINT_ROWS[22] = 252", script)
        self.assertIn("set WGL_BUILDING_FOOTPRINT_ROWS[29] = 0", script)
        self.assertIn(
            "SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'uaod', 0, 1)",
            script,
        )
        footprint = script[
            script.index("function WGL_MarkBuildingFootprint takes"):
            script.index("function WGL_BuildingBlockCallback takes")
        ]
        self.assertIn(
            "set localX = relativeX * cosFacing + "
            "relativeY * sinFacing",
            footprint,
        )
        self.assertIn(
            "set localY = -relativeX * sinFacing + "
            "relativeY * cosFacing",
            footprint,
        )

    def test_building_footprint_decoder_uses_ground_red_channel(self) -> None:
        from PIL import Image

        image = Image.new("RGB", (2, 1))
        image.putpixel((0, 0), (255, 0, 255))
        image.putpixel((1, 0), (0, 0, 255))
        encoded = io.BytesIO()
        image.save(encoded, format="PNG")

        width, height, rows = BUILDING_FOOTPRINTS.decode_footprint(
            encoded.getvalue()
        )

        self.assertEqual((width, height), (2, 1))
        self.assertEqual(rows, [1])

    def test_pathing_segment_allows_outward_escape_from_blocked_start(self) -> None:
        script = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        pathing = script[
            script.index("function WGL_PathingSegmentClear takes"):
            script.index("function WGL_RouteSegmentClear takes")
        ]
        self.assertIn(
            "if not WGL_PathingPointClear(x2, y2) then",
            pathing,
        )
        self.assertIn(
            "if not WGL_PathingGridCellClear(gridX, gridY) then",
            pathing,
        )
        self.assertNotIn(
            "if not WGL_PathingPointClear(x1, y1) then",
            pathing,
        )

        fallback = script[
            script.index("function WGL_PathFallbackStartNode takes"):
            script.index("function WGL_AStarBeginExact takes")
        ]
        self.assertIn(
            "set nextDistanceSq = (nextCenterX - startX) * "
            "(nextCenterX - startX) + (nextCenterY - startY) * "
            "(nextCenterY - startY)",
            fallback,
        )
        self.assertIn(
            "if nextDistanceSq < fallbackDistanceSq then",
            fallback,
        )
        self.assertIn(
            "if not WGL_BuildingPointBlocked(nextCenterX, "
            "nextCenterY) and nextDistanceSq < "
            "preferredDistanceSq then",
            fallback,
        )
        self.assertIn("return preferredNode", fallback)
        self.assertIn("return fallbackNode", fallback)

        planner = script[
            script.index("function WGL_AStarFinishInitialization takes"):
            script.index("function WGL_AStarStepExact takes")
        ]
        self.assertIn(
            "set startNode = WGL_PathFallbackStartNode("
            "startGridX, startGridY, WGL_ASTAR_START_X, "
            "WGL_ASTAR_START_Y)",
            planner,
        )
        self.assertNotIn("set bestHeuristic = 999999", planner)
        self.assertNotIn("WGL_PathMarkStructures", planner)

    def test_route_planner_and_runtime_share_building_footprints(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "integer WGL_BUILDING_GRID_MAX_CELLS = 60000",
            runtime_globals,
        )
        self.assertNotIn("WGL_STRUCTURE_MAX_COUNT", runtime_globals)
        self.assertNotIn("WGL_PathMarkStructures", runtime)
        passable = runtime[
            runtime.index("function WGL_PathCellPassable takes"):
            runtime.index("function WGL_PathHeuristic takes")
        ]
        self.assertIn("WGL_TerrainPointClear(worldX, worldY)", passable)
        self.assertIn("WGL_BuildingPointBlocked(worldX, worldY)", passable)
        route_point = runtime[
            runtime.index("function WGL_RoutePointClear takes"):
            runtime.index("function WGL_RouteGridCellClear takes")
        ]
        self.assertIn("WGL_PathingPointClear(x, y)", route_point)
        self.assertIn("not WGL_TreeBlocksPoint(x, y)", route_point)
        on_charge = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        self.assertIn(
            "call WGL_LoadBuildingBlocks(startX, startY, chargeDistance)",
            on_charge,
        )
        can_begin = runtime[
            runtime.index("function WGL_CanBeginCharge takes"):
            runtime.index("function WGL_OnChargeOrder takes")
        ]
        self.assertIn(
            "call WGL_LoadBuildingBlocks(startX, startY, "
            "RMinBJ(distance, WGL_CHARGE_MAX_DISTANCE + 300.0))",
            can_begin,
        )
        segment = runtime[
            runtime.index("function WGL_PathingSegmentClear takes"):
            runtime.index("function WGL_RouteSegmentClear takes")
        ]
        self.assertIn("WGL_PathingGridCellClear(gridX, gridY)", segment)
        route_runtime = runtime[
            runtime.index("function WGL_ChargeTick takes"):
            runtime.index("function WGL_BeginChargeMove takes")
        ]
        self.assertIn(
            "not WGL_RouteSegmentClear(previousX, previousY, x, y)",
            route_runtime,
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

    def test_terrain_mode_command_defaults_to_route(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("integer WGL_TERRAIN_MODE_STOP = 0", runtime_globals)
        self.assertIn("integer WGL_TERRAIN_MODE_THROUGH = 1", runtime_globals)
        self.assertIn("integer WGL_TERRAIN_MODE_ROUTE = 2", runtime_globals)
        self.assertNotIn("WGL_TERRAIN_MODE_ROUTE1", runtime_globals)
        self.assertNotIn("WGL_TERRAIN_MODE_ROUTE2", runtime_globals)
        self.assertIn("integer array WGL_TERRAIN_MODES", runtime_globals)
        self.assertIn(
            "set WGL_TERRAIN_MODES[i] = WGL_TERRAIN_MODE_ROUTE",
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
        self.assertNotIn('arg == "route1"', runtime)
        self.assertNotIn('arg == "route2"', runtime)
        self.assertIn(
            "用法：wgl terrain [stop|route|through]",
            runtime,
        )
        self.assertIn("function WGL_IsRouteMode takes integer mode returns boolean", runtime)
        self.assertIn(
            "set terrainMode = WGL_GetTerrainMode(caster)",
            runtime,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 13, terrainMode)",
            runtime,
        )
        self.assertIn(
            "terrainMode != WGL_TERRAIN_MODE_THROUGH "
            "and not WGL_RouteSegmentClear",
            runtime,
        )

    def test_tree_breaking_command_controls_tree_obstacles(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("boolean array WGL_TREE_BREAKING", runtime_globals)
        self.assertIn("integer array WGL_TREE_BLOCK_GRID", runtime_globals)
        self.assertIn("integer WGL_TREE_GRID_MAX_CELLS = 8000", runtime_globals)
        self.assertIn("real WGL_TREE_PATH_RADIUS = 64.0", runtime_globals)
        self.assertIn("set WGL_TREE_BREAKING[i] = false", runtime)
        self.assertIn(
            "function WGL_OnTreeCommand takes nothing returns nothing",
            runtime,
        )
        self.assertIn('if arg != "on" and arg != "off" then', runtime)
        self.assertIn("用法：wgl trees [on|off]", runtime)
        self.assertIn(
            'TriggerRegisterPlayerChatEvent(t, Player(i), '
            '"wgl trees", false)',
            runtime,
        )
        self.assertIn(
            "call TriggerAddAction(t, function WGL_OnTreeCommand)",
            runtime,
        )
        self.assertIn(
            "function WGL_UsesTreeBreaking takes unit u "
            "returns boolean",
            runtime,
        )
        self.assertIn(
            "return WGL_TREE_BREAKING[playerId]",
            runtime,
        )
        self.assertIn(
            "if WGL_AgilityNode(u, 'T616') then",
            runtime,
        )
        self.assertIn(
            "function WGL_LoadTreeBlocks takes unit caster, "
            "real startX, real startY, real travelRadius "
            "returns nothing",
            runtime,
        )
        self.assertIn(
            "set WGL_TREE_BLOCK_GRID[idx] = WGL_TREE_GRID_STAMP",
            runtime,
        )
        self.assertIn(
            "return WGL_TREE_BLOCK_GRID[idx] == WGL_TREE_GRID_STAMP",
            runtime,
        )
        tree_segment = runtime[
            runtime.index("function WGL_TreeSegmentClear takes"):
            runtime.index("function WGL_TreeMoveRatio takes")
        ]
        self.assertIn("set tMaxX = (I2R((gridX + 1) * WGL_PATH_CELL_SIZE) - x1) / dx", tree_segment)
        self.assertIn("set tDeltaY = -cellSize / dy", tree_segment)
        self.assertIn(
            "if stepX != 0 and WGL_TreeCellBlocked("
            "gridX + stepX, gridY) then",
            tree_segment,
        )
        self.assertIn(
            "if WGL_TreeCellBlocked(gridX, gridY) then",
            tree_segment,
        )
        route_segment = runtime[
            runtime.index("function WGL_RouteSegmentClear takes"):
            runtime.index("function WGL_RouteSafeLength takes")
        ]
        self.assertIn(
            "function WGL_RouteGridCellClear takes integer gridX, "
            "integer gridY returns boolean",
            runtime,
        )
        self.assertIn(
            "return WGL_TreeSegmentClear(x1, y1, x2, y2)",
            route_segment,
        )
        pathing_segment = runtime[
            runtime.index("function WGL_PathingSegmentClear takes"):
            runtime.index("function WGL_RouteSegmentClear takes")
        ]
        self.assertIn("if tMaxX + 0.0001 < tMaxY then", pathing_segment)
        self.assertIn(
            "if not WGL_PathingGridCellClear(gridX, gridY) then",
            pathing_segment,
        )
        self.assertNotIn("distance / 16.0", pathing_segment)
        tree_callback = runtime[
            runtime.index("function WGL_TreeBlockCallback takes"):
            runtime.index("function WGL_LoadTreeBlocks takes")
        ]
        self.assertIn(
            "set cellX = I2R(gridX * WGL_PATH_CELL_SIZE) + "
            "I2R(WGL_PATH_CELL_SIZE) * 0.5",
            tree_callback,
        )
        self.assertIn("set dx = cellX - x", tree_callback)
        self.assertLess(
            tree_callback.index(
                "if dx * dx + dy * dy <= clearanceSquared then"
            ),
            tree_callback.index(
                "if WGL_TREE_BLOCK_GRID[idx] != "
                "WGL_TREE_GRID_STAMP then"
            ),
        )
        tree_load = runtime[
            runtime.index("function WGL_LoadTreeBlocks takes"):
            runtime.index("function WGL_TreeBlocksPoint takes")
        ]
        self.assertIn(
            "local real clearance = WGL_TREE_PATH_RADIUS",
            tree_load,
        )
        self.assertIn(
            "set clearance = clearance + "
            "BlzGetUnitCollisionSize(caster)",
            tree_load,
        )
        self.assertIn("real WGL_TREE_SCAN_TILE = 1024.0", runtime_globals)
        self.assertIn("integer WGL_TREE_GRID_STAMP = 0", runtime_globals)
        self.assertIn(
            "set cellCount = WGL_TREE_GRID_WIDTH * "
            "WGL_TREE_GRID_HEIGHT",
            runtime,
        )
        self.assertNotIn("WGL_TREE_BLOCK_HT", runtime)
        self.assertIn(
            "function WGL_TreeBlocksPoint takes real x, "
            "real y returns boolean",
            runtime,
        )
        route_clear = runtime[
            runtime.index("function WGL_RoutePointClear takes"):
            runtime.index("function WGL_RouteSegmentClear takes")
        ]
        self.assertIn("return not WGL_TreeBlocksPoint(x, y)", route_clear)
        passable = runtime[
            runtime.index("function WGL_PathCellPassable takes"):
            runtime.index("function WGL_PathHeuristic takes")
        ]
        self.assertIn("WGL_TreeBlocksPoint(worldX, worldY)", passable)
        on_charge = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        self.assertIn(
            "set treeBreaking = WGL_UsesTreeBreaking(caster)",
            runtime,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 14, 0)",
            runtime,
        )
        self.assertIn(
            "call WGL_LoadTreeBlocks(caster, startX, startY, "
            "planningDistance)",
            on_charge,
        )
        charge_tick = runtime[
            runtime.index("function WGL_ChargeTick takes"):
            runtime.index("function WGL_BeginChargeMove takes")
        ]
        self.assertIn(
            "local boolean treeBreaking = LoadInteger("
            "WGL_CHARGE_HT, timerId, 14) != 0",
            charge_tick,
        )
        self.assertIn(
            "if treeBreaking then\n"
            "            call WGL_BreakTreesOnPath("
            "previousX, previousY, x, y)\n"
            "        endif",
            charge_tick,
        )
        self.assertIn(
            "set treeRatio = WGL_TreeMoveRatio("
            "caster, previousX, previousY, x, y)",
            charge_tick,
        )
        self.assertIn(
            'call WGL_LogRouteStop(t, "TREE_BLOCKED", x, y)',
            charge_tick,
        )
        self.assertIn(
            "call WGL_RegisterTreeCommands()",
            runtime,
        )

    def test_no_path_uses_straight_fallback_without_refund(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("integer WGL_CHARGE_MANA_COST = 70", runtime_globals)
        self.assertIn(
            "integer WGL_SEALED_CHARGE_MANA_COST = 60",
            runtime_globals,
        )
        on_charge = runtime[
            runtime.index("function WGL_CompleteChargePlan takes"):
            runtime.index("function WGL_RouteJobDiscard takes")
        ]
        fallback = runtime[
            runtime.index("function WGL_RoutePrepareStraightFallback takes"):
            runtime.index("function WGL_CompleteChargePlan takes")
        ]
        self.assertIn(
            "if WGL_IsRouteMode(terrainMode) and "
            "pathWaypointCount <= 0 then\n"
            '        call WGL_RoutePrepareStraightFallback(t, '
            '"NO_PATH")\n'
            "        set pathWaypointCount = WGL_ROUTE_PATH_COUNT\n"
            "    endif",
            on_charge,
        )
        self.assertIn(
            "if LoadInteger(WGL_CHARGE_HT, timerId, 40) != 0 "
            "and clickDistance > 0.5 then",
            fallback,
        )
        self.assertIn(
            "set fallbackDistance = RMinBJ("
            "clickDistance, chargeDistance)",
            fallback,
        )
        self.assertIn(
            "set fallbackDistance = RMaxBJ("
            "chargeDistance, WGL_CHARGE_STEP)",
            fallback,
        )
        self.assertIn(
            "if clickDistance >= 1.0 then\n"
            "        set angle = Atan2(dy, dx)\n"
            "    endif",
            fallback,
        )
        self.assertIn(
            "set WGL_ROUTE_PATH_COUNT = 1",
            fallback,
        )
        self.assertIn("set WGL_ROUTE_PATH_X[0] = endX", fallback)
        self.assertIn("set WGL_ROUTE_PATH_Y[0] = endY", fallback)
        self.assertIn(
            "set WGL_ROUTE_PATH_LENGTH = fallbackDistance",
            fallback,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 33, angle)",
            fallback,
        )
        self.assertIn('"event=FALLBACK reason=" + reason', fallback)
        self.assertNotIn(
            "SetUnitState(caster, UNIT_STATE_MANA, restoredMana)",
            on_charge,
        )
        self.assertNotIn(
            'call IssueImmediateOrder(caster, "stop")',
            on_charge,
        )
        self.assertNotIn(
            "call TimerStart(cleanupTimer, 0.02, false, "
            "function WGL_EndFailedChargeCooldown)",
            on_charge,
        )

    def test_tree_tick_collision_uses_cached_bitmap(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        tree_move = runtime[
            runtime.index("function WGL_TreeMoveRatio takes"):
            runtime.index("function WGL_BreakTreeCallback takes")
        ]
        self.assertIn("if not WGL_TREE_BLOCK_ACTIVE then", tree_move)
        self.assertIn(
            "if WGL_TreeBlocksPoint(x1 + dx * ratio, "
            "y1 + dy * ratio) then",
            tree_move,
        )
        self.assertIn(
            "return I2R(index - 1) / I2R(steps)",
            tree_move,
        )
        self.assertNotIn("EnumDestructablesInRect", tree_move)
        self.assertNotIn("CreateRect", tree_move)
        self.assertNotIn("WGL_TreeMoveCallback", runtime)

    def test_tree_charge_escapes_blocked_start_cell(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        on_charge = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        load = on_charge.index(
            "call WGL_LoadTreeBlocks(caster, startX, startY, "
            "planningDistance)"
        )
        save_escape = on_charge.index(
            "if WGL_TREE_BLOCK_ACTIVE and "
            "WGL_TreeBlocksPoint(startX, startY) then"
        )
        route_start = on_charge.index(
            "set WGL_ROUTE_PLAN_NODES_LEFT = "
            "WGL_ROUTE_PLAN_NODE_BUDGET"
        )
        self.assertLess(load, route_start)
        self.assertLess(load, save_escape)
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 16, 1)",
            on_charge[save_escape:route_start],
        )
        charge_tick = runtime[
            runtime.index("function WGL_ChargeTick takes"):
            runtime.index("function WGL_BeginChargeMove takes")
        ]
        self.assertIn(
            "local boolean treeEscape = LoadInteger("
            "WGL_CHARGE_HT, timerId, 16) != 0",
            charge_tick,
        )
        self.assertIn(
            "if treeEscape and not WGL_TreeBlocksPoint("
            "previousX, previousY) then",
            charge_tick,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 16, 0)",
            charge_tick,
        )
        self.assertIn("if not treeEscape then", charge_tick)

    def test_phantom_command_defaults_on_and_gates_afterimages(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("boolean array WGL_PHANTOM_ENABLED", runtime_globals)
        self.assertIn("set WGL_PHANTOM_ENABLED[i] = true", runtime)
        self.assertIn(
            "function WGL_UsesPhantom takes unit u returns boolean",
            runtime,
        )
        self.assertIn(
            "return WGL_PHANTOM_ENABLED[playerId]",
            runtime,
        )
        self.assertIn(
            "function WGL_OnPhantomCommand takes nothing returns nothing",
            runtime,
        )
        self.assertIn('if arg != "on" and arg != "off" then', runtime)
        self.assertIn("用法：wgl phantom [on|off]", runtime)
        self.assertIn(
            'TriggerRegisterPlayerChatEvent(t, Player(i), '
            '"wgl phantom", false)',
            runtime,
        )
        self.assertIn(
            "call TriggerAddAction(t, function WGL_OnPhantomCommand)",
            runtime,
        )
        self.assertIn("call WGL_RegisterPhantomCommands()", runtime)
        afterimage = runtime[
            runtime.index("function WGL_CreateAfterimage takes"):
            runtime.index("function WGL_UsesAlternateAnimations takes")
        ]
        self.assertIn(
            "if not WGL_UsesPhantom(u) then\n"
            "        return\n"
            "    endif",
            afterimage,
        )

    def test_config_dialog_edits_draft_and_confirms(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("dialog array WGL_CONFIG_DIALOG", runtime_globals)
        self.assertIn("button array WGL_CONFIG_BTN_MODE", runtime_globals)
        self.assertIn("button array WGL_CONFIG_BTN_CONFIRM", runtime_globals)
        self.assertIn("integer array WGL_CONFIG_MODE_TEMP", runtime_globals)
        self.assertIn("boolean array WGL_STOP_AT_TARGET", runtime_globals)
        self.assertIn(
            "button array WGL_CONFIG_BTN_STOP_TARGET",
            runtime_globals,
        )
        self.assertIn(
            "boolean array WGL_CONFIG_STOP_TARGET_TEMP",
            runtime_globals,
        )
        self.assertIn("integer array WGL_PERF_MODES", runtime_globals)
        self.assertIn("button array WGL_CONFIG_BTN_PERF", runtime_globals)
        self.assertIn(
            "integer array WGL_CONFIG_PERF_TEMP",
            runtime_globals,
        )
        self.assertIn("integer array WGL_HUNTING_RANGES", runtime_globals)
        self.assertIn(
            "button array WGL_CONFIG_BTN_HUNTING_RANGE",
            runtime_globals,
        )
        self.assertIn(
            "integer array WGL_CONFIG_HUNTING_RANGE_TEMP",
            runtime_globals,
        )
        self.assertIn(
            'TriggerRegisterPlayerChatEvent(t, Player(i), '
            '"wgl config", false)',
            runtime,
        )
        self.assertIn(
            "call TriggerAddAction(t, function WGL_OnConfigCommand)",
            runtime,
        )
        self.assertIn("call WGL_RegisterConfigCommand()", runtime)
        self.assertIn("DialogCreate()", runtime)
        self.assertIn("call DialogClear(dlg)", runtime)
        self.assertIn('DialogAddButton(dlg, "地形模式："', runtime)
        self.assertIn('DialogAddButton(dlg, "撞断树木："', runtime)
        self.assertIn('DialogAddButton(dlg, "冲锋幻影："', runtime)
        self.assertIn('DialogAddButton(dlg, "到达目标点停止："', runtime)
        self.assertIn('DialogAddButton(dlg, "寻路性能："', runtime)
        self.assertIn('DialogAddButton(dlg, "确认并关闭", 0)', runtime)
        self.assertIn("狩猎范围：", runtime)
        self.assertIn(
            "call TriggerRegisterDialogEvent(WGL_CONFIG_TRIGGER, dlg)",
            runtime,
        )
        dialog = runtime[
            runtime.index("function WGL_OnConfigDialog takes"):
            runtime.index("function WGL_ShowConfigDialog takes")
        ]
        self.assertIn(
            "set WGL_CONFIG_MODE_TEMP[playerId] = "
            "WGL_ConfigNextMode(WGL_CONFIG_MODE_TEMP[playerId])",
            dialog,
        )
        self.assertIn(
            "set WGL_CONFIG_TREE_TEMP[playerId] = "
            "not WGL_CONFIG_TREE_TEMP[playerId]",
            dialog,
        )
        self.assertIn(
            "set WGL_CONFIG_PHANTOM_TEMP[playerId] = "
            "not WGL_CONFIG_PHANTOM_TEMP[playerId]",
            dialog,
        )
        self.assertIn(
            "set WGL_CONFIG_STOP_TARGET_TEMP[playerId] = "
            "not WGL_CONFIG_STOP_TARGET_TEMP[playerId]",
            dialog,
        )
        self.assertIn(
            "set WGL_CONFIG_PERF_TEMP[playerId] = "
            "WGL_ConfigNextPerfMode(WGL_CONFIG_PERF_TEMP[playerId])",
            dialog,
        )
        self.assertIn(
            "set WGL_CONFIG_HUNTING_RANGE_TEMP[playerId] = "
            "WGL_ConfigNextHuntingRange("
            "WGL_CONFIG_HUNTING_RANGE_TEMP[playerId])",
            dialog,
        )
        self.assertIn(
            "set WGL_TERRAIN_MODES[playerId] = "
            "WGL_CONFIG_MODE_TEMP[playerId]",
            dialog,
        )
        self.assertIn(
            "set WGL_TREE_BREAKING[playerId] = "
            "WGL_CONFIG_TREE_TEMP[playerId]",
            dialog,
        )
        self.assertIn(
            "set WGL_PHANTOM_ENABLED[playerId] = "
            "WGL_CONFIG_PHANTOM_TEMP[playerId]",
            dialog,
        )
        self.assertIn(
            "set WGL_STOP_AT_TARGET[playerId] = "
            "WGL_CONFIG_STOP_TARGET_TEMP[playerId]",
            dialog,
        )
        self.assertIn(
            "set WGL_PERF_MODES[playerId] = "
            "WGL_CONFIG_PERF_TEMP[playerId]",
            dialog,
        )
        self.assertIn(
            "set WGL_HUNTING_RANGES[playerId] = "
            "WGL_CONFIG_HUNTING_RANGE_TEMP[playerId]",
            dialog,
        )
        self.assertIn("call DialogDisplay(p, dlg, false)", dialog)
        show = runtime[
            runtime.index("function WGL_ShowConfigDialog takes"):
            runtime.index("function WGL_OnConfigCommand takes")
        ]
        self.assertIn(
            "set WGL_CONFIG_MODE_TEMP[playerId] = "
            "WGL_TERRAIN_MODES[playerId]",
            show,
        )
        self.assertIn(
            "set WGL_CONFIG_TREE_TEMP[playerId] = "
            "WGL_TREE_BREAKING[playerId]",
            show,
        )
        self.assertIn(
            "set WGL_CONFIG_PHANTOM_TEMP[playerId] = "
            "WGL_PHANTOM_ENABLED[playerId]",
            show,
        )
        self.assertIn(
            "set WGL_CONFIG_STOP_TARGET_TEMP[playerId] = "
            "WGL_STOP_AT_TARGET[playerId]",
            show,
        )
        self.assertIn(
            "set WGL_CONFIG_PERF_TEMP[playerId] = "
            "WGL_PERF_MODES[playerId]",
            show,
        )
        self.assertIn(
            "set WGL_CONFIG_HUNTING_RANGE_TEMP[playerId] = "
            "WGL_HUNTING_RANGES[playerId]",
            show,
        )
        init_modes = runtime[
            runtime.index("function WGL_InitTerrainModes takes"):
            runtime.index("function WGL_RegisterTerrainCommands takes")
        ]
        self.assertIn(
            "set WGL_HUNTING_RANGES[i] = WGL_HUNTING_RANGE_LOW",
            init_modes,
        )
        range_name = runtime[
            runtime.index("function WGL_HuntingRangeName takes"):
            runtime.index("function WGL_RenderConfigDialog takes")
        ]
        self.assertIn('return "低（500）"', range_name)
        self.assertIn('return "中（600）"', range_name)
        self.assertIn('return "高（700）"', range_name)
        self.assertIn(
            "return WGL_HUNTING_NEARBY_TARGET_RADIUS + 100.0",
            runtime,
        )
        self.assertIn(
            "return WGL_HUNTING_NEARBY_TARGET_RADIUS + 200.0",
            runtime,
        )

    def test_perf_modes_use_runtime_auto_adaptation(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("WGL_PERF_LOW_SLICE_NODES = 32", runtime_globals)
        self.assertIn("WGL_PERF_LOW_INIT_CELLS = 128", runtime_globals)
        self.assertIn(
            "WGL_PERF_DEFAULT_SLICE_NODES = 48",
            runtime_globals,
        )
        self.assertIn(
            "WGL_PERF_DEFAULT_INIT_CELLS = 256",
            runtime_globals,
        )
        self.assertIn("WGL_PERF_HIGH_SLICE_NODES = 54", runtime_globals)
        self.assertIn("WGL_PERF_HIGH_INIT_CELLS = 256", runtime_globals)
        self.assertIn("WGL_PERF_ULTRA_SLICE_NODES = 72", runtime_globals)
        self.assertIn("WGL_PERF_MODE_ULTRA = 4", runtime_globals)
        self.assertIn(
            "WGL_DEFAULT_PERF_MODE = WGL_PERF_MODE_HIGH",
            runtime_globals,
        )
        self.assertIn(
            "real WGL_CHARGE_PLAN_WATCHDOG_DELAY = 1.00",
            runtime_globals,
        )

        init_modes = runtime[
            runtime.index("function WGL_InitTerrainModes takes"):
            runtime.index("function WGL_RegisterTerrainCommands takes")
        ]
        self.assertIn(
            "set WGL_PERF_MODES[i] = WGL_DEFAULT_PERF_MODE",
            init_modes,
        )
        self.assertIn(
            "set WGL_PERF_EFFECTIVE_LEVEL = WGL_PERF_LEVEL_LOW",
            init_modes,
        )
        self.assertIn(
            "integer WGL_PERF_JOB_LEVEL = WGL_PERF_LEVEL_LOW",
            runtime_globals,
        )

        next_mode = runtime[
            runtime.index("function WGL_ConfigNextPerfMode takes"):
            runtime.index("function WGL_RenderConfigDialog takes")
        ]
        auto_to_low = next_mode.index(
            "return WGL_PERF_MODE_LOW"
        )
        low_to_default = next_mode.index(
            "return WGL_PERF_MODE_DEFAULT"
        )
        default_to_high = next_mode.index(
            "return WGL_PERF_MODE_HIGH"
        )
        high_to_ultra = next_mode.index(
            "return WGL_PERF_MODE_ULTRA"
        )
        self.assertLess(auto_to_low, low_to_default)
        self.assertLess(low_to_default, default_to_high)
        self.assertLess(default_to_high, high_to_ultra)
        self.assertIn("return WGL_PERF_MODE_AUTO", next_mode)

        self.assertIn(
            'TriggerRegisterPlayerChatEvent(t, Player(i), '
            '"wgl perf", false)',
            runtime,
        )
        self.assertIn(
            "call TriggerAddAction(t, function WGL_OnPerfCommand)",
            runtime,
        )
        self.assertIn("call WGL_RegisterPerfCommand()", runtime)
        perf_command = runtime[
            runtime.index("function WGL_OnPerfCommand takes"):
            runtime.index("function WGL_RegisterPerfCommand takes")
        ]
        self.assertIn("StringLength(s) > 8", perf_command)
        self.assertIn('arg == "auto"', perf_command)
        self.assertIn('arg == "low"', perf_command)
        self.assertIn('arg == "default"', perf_command)
        self.assertIn('arg == "high"', perf_command)
        self.assertIn('arg == "ultra"', perf_command)
        self.assertIn(
            "set WGL_PERF_MODES[playerId] = mode",
            perf_command,
        )

        apply_level = runtime[
            runtime.index("function WGL_PerfApplyJobLevel takes"):
            runtime.index("function WGL_PerfApplyAutoLevel takes")
        ]
        self.assertIn("set WGL_PERF_JOB_LEVEL = level", apply_level)
        self.assertIn(
            "set WGL_PERF_ACTIVE_SLICE_NODES = "
            "WGL_PERF_ULTRA_SLICE_NODES",
            apply_level,
        )
        self.assertIn(
            "set WGL_PERF_ACTIVE_SLICE_NODES = "
            "WGL_PERF_HIGH_SLICE_NODES",
            apply_level,
        )
        self.assertIn(
            "set WGL_PERF_ACTIVE_INIT_CELLS = "
            "WGL_PERF_DEFAULT_INIT_CELLS",
            apply_level,
        )
        self.assertIn(
            "set WGL_PERF_ACTIVE_SLICE_NODES = "
            "WGL_PERF_LOW_SLICE_NODES",
            apply_level,
        )
        self.assertIn(
            "set WGL_PATH_SLICE_NODES = "
            "WGL_PERF_ACTIVE_SLICE_NODES",
            apply_level,
        )
        self.assertIn(
            "set WGL_PATH_INIT_SLICE_CELLS = "
            "WGL_PERF_ACTIVE_INIT_CELLS",
            apply_level,
        )

        level_code = runtime[
            runtime.index("function WGL_PerfLevelCode takes"):
            runtime.index("function WGL_PerfApplyJobLevel takes")
        ]
        self.assertIn('return "ultra"', level_code)
        self.assertIn('return "high"', level_code)
        self.assertIn('return "default"', level_code)
        self.assertIn('return "low"', level_code)

        prepare = runtime[
            runtime.index("function WGL_PerfPrepareJob takes"):
            runtime.index("function WGL_PerfBeginTick takes")
        ]
        self.assertIn(
            "set WGL_PERF_JOB_AUTO = "
            "mode == WGL_PERF_MODE_AUTO",
            prepare,
        )
        self.assertIn(
            "set level = WGL_PERF_EFFECTIVE_LEVEL",
            prepare,
        )
        self.assertIn("elseif mode == WGL_PERF_MODE_HIGH then", prepare)
        self.assertIn("set level = WGL_PERF_LEVEL_HIGH", prepare)
        self.assertIn(
            "elseif mode == WGL_PERF_MODE_ULTRA then",
            prepare,
        )
        self.assertIn("set level = WGL_PERF_LEVEL_ULTRA", prepare)
        self.assertIn(
            "elseif mode == WGL_PERF_MODE_DEFAULT then",
            prepare,
        )
        self.assertIn("call WGL_PerfApplyJobLevel(level)", prepare)
        self.assertIn("set WGL_PERF_JOB_SLOW_TICKS = 0", prepare)
        self.assertIn("set WGL_PERF_JOB_SAMPLES = 0", prepare)

        begin_tick = runtime[
            runtime.index("function WGL_PerfBeginTick takes"):
            runtime.index("function WGL_PerfFinishJob takes")
        ]
        self.assertIn(
            "elapsed > WGL_PERF_SLOW_TICK_THRESHOLD",
            begin_tick,
        )
        self.assertIn(
            "WGL_PERF_JOB_SLOW_TICKS = "
            "WGL_PERF_JOB_SLOW_TICKS + 1",
            begin_tick,
        )
        self.assertIn(
            "WGL_PERF_JOB_SAMPLES = "
            "WGL_PERF_JOB_SAMPLES + 1",
            begin_tick,
        )

        finish = runtime[
            runtime.index("function WGL_PerfFinishJob takes"):
            runtime.index("function WGL_RouteJobFindQueued takes")
        ]
        self.assertIn("if WGL_PERF_JOB_SLOW_TICKS >= 3 then", finish)
        self.assertIn("set level = level - 1", finish)
        self.assertIn("WGL_PERF_STABLE_JOBS >= 4", finish)
        self.assertIn("WGL_PERF_STABLE_JOBS >= 8", finish)
        self.assertIn("WGL_PERF_CHANGE_COOLDOWN", finish)
        self.assertIn("set level = WGL_PERF_LEVEL_DEFAULT", finish)
        self.assertIn("set level = WGL_PERF_LEVEL_HIGH", finish)

        activate = runtime[
            runtime.index("function WGL_RouteJobActivate takes"):
            runtime.index("function WGL_RouteJobSetup takes")
        ]
        self.assertIn("call WGL_PerfPrepareJob(caster)", activate)
        finalize = runtime[
            runtime.index("function WGL_RouteFinalizeJob takes"):
            runtime.index("function WGL_RouteJobProcessPhase takes")
        ]
        self.assertIn(
            "call WGL_PerfFinishJob(pathWaypointCount > 0)",
            finalize,
        )
        worker = runtime[
            runtime.index("function WGL_RouteJobTick takes"):
            runtime.index("function WGL_RouteJobSchedule takes")
        ]
        self.assertIn("call WGL_PerfBeginTick()", worker)
        self.assertIn("set WGL_PERF_PREVIOUS_TICK_WORKED = true", worker)
        self.assertIn("call WGL_PerfFinishJob(false)", worker)
        watchdog = runtime[
            runtime.index("function WGL_ChargePlanWatchdog takes"):
            runtime.index("function WGL_RouteJobActivate takes")
        ]
        self.assertIn("local boolean activePlan = false", watchdog)
        self.assertIn(
            "set activePlan = WGL_ROUTE_ACTIVE_JOB == chargeTimer",
            watchdog,
        )
        self.assertIn("call WGL_PerfFinishJob(false)", watchdog)

    def test_stop_at_target_defaults_on_and_preserves_charge_distance_budget(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("boolean array WGL_STOP_AT_TARGET", runtime_globals)
        self.assertIn("set WGL_STOP_AT_TARGET[i] = true", runtime)
        self.assertIn(
            "function WGL_StopsAtTarget takes unit u returns boolean",
            runtime,
        )
        self.assertIn(
            "return WGL_STOP_AT_TARGET[playerId]",
            runtime,
        )
        self.assertIn(
            "function WGL_OnStopTargetCommand takes nothing returns nothing",
            runtime,
        )
        self.assertIn("用法：wgl stopb [on|off]", runtime)
        self.assertIn(
            'TriggerRegisterPlayerChatEvent(t, Player(i), '
            '"wgl stopb", false)',
            runtime,
        )
        self.assertIn("call WGL_RegisterStopTargetCommand()", runtime)

        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnChargeOrder takes")
        ]
        self.assertIn(
            "set stopAtTarget = (WGL_StopsAtTarget(caster) or "
            "WGL_AgilityNode(caster, 'T610')) and "
            "clickDistance > 0.5 and clickDistance <= "
            "chargeDistance + 0.5",
            on_charge,
        )
        self.assertIn(
            "if stopAtTarget and not WGL_IsRouteMode(terrainMode) then\n"
            "        set chargeDistance = clickDistance\n"
            "    endif",
            on_charge,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 40, 1)",
            on_charge,
        )

        stage1_done = runtime[
            runtime.index("function WGL_RouteStage1Done takes"):
            runtime.index("function WGL_RouteStage2Start takes")
        ]
        self.assertIn(
            "if WGL_PLAN_PATH_LENGTH <= "
            "WGL_PLAN_CHARGE_DISTANCE + 0.5 then",
            stage1_done,
        )
        self.assertIn(
            "call WGL_RouteTruncatePath(WGL_PLAN_CHARGE_DISTANCE)",
            stage1_done,
        )
        self.assertNotIn(
            "GetHandleId(WGL_ROUTE_ACTIVE_JOB), 40",
            stage1_done,
        )
        stage2 = runtime[
            runtime.index("function WGL_RouteStage2Start takes"):
            runtime.index("function WGL_RouteFinalizeJob takes")
        ]
        self.assertIn(
            "if LoadInteger(WGL_CHARGE_HT, timerId, 40) != 0 then\n"
            "            set WGL_ROUTE_REMAINING_AFTER_B = 0.0\n"
            "            set WGL_ROUTE_CONTINUATION_MODE = 7",
            stage2,
        )
        self.assertLess(
            stage2.index("set WGL_ROUTE_CONTINUATION_MODE = 7"),
            stage2.index("set frontierCount = WGL_PathFrontierPlan("),
        )
        finalize = runtime[
            runtime.index("function WGL_RouteFinalizeJob takes"):
            runtime.index("function WGL_RouteJobProcessPhase takes")
        ]
        self.assertNotIn(
            "WGL_ROUTE_PATH_LENGTH > LoadReal(WGL_CHARGE_HT, timerId, 7)",
            finalize,
        )
        self.assertNotIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 7, "
            "WGL_ROUTE_PATH_LENGTH)",
            finalize,
        )

    def test_charge_allows_neutral_passive_targets_but_not_structures(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        target_filter = runtime[
            runtime.index("function WGL_IsChargeTarget takes"):
            runtime.index("function WGL_IsBlockingStructure takes")
        ]
        self.assertIn(
            "if not IsUnitEnemy(target, GetOwningPlayer(caster)) and "
            "GetPlayerId(GetOwningPlayer(target)) != "
            "PLAYER_NEUTRAL_PASSIVE then",
            target_filter,
        )
        self.assertIn(
            "if IsUnitType(target, UNIT_TYPE_STRUCTURE) then\n"
            "        return false",
            target_filter,
        )
        self.assertLess(
            target_filter.index("PLAYER_NEUTRAL_PASSIVE"),
            target_filter.index("UNIT_TYPE_STRUCTURE"),
        )
        hunting_filter = runtime[
            runtime.index("function WGL_IsHuntingTarget takes"):
            runtime.index("function WGL_StunChargeVictim takes")
        ]
        self.assertIn(
            "if not WGL_IsChargeTarget(caster, target) then",
            hunting_filter,
        )
        self.assertIn(
            "if GetPlayerId(GetOwningPlayer(target)) == "
            "PLAYER_NEUTRAL_PASSIVE then\n"
            "        return false",
            hunting_filter,
        )

    def test_route_mode_uses_bounded_grid_astar(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("WGL_PATH_CELL_SIZE = 32", runtime_globals)
        self.assertIn("WGL_PATH_BOUND_MARGIN = 8", runtime_globals)
        self.assertIn("WGL_PATH_RETRY_BOUND_MARGIN = 16", runtime_globals)
        self.assertIn("WGL_PATH_RETRY2_BOUND_MARGIN = 32", runtime_globals)
        self.assertIn("WGL_PATH_GOAL_SNAP_CELLS = 8", runtime_globals)
        self.assertIn("WGL_PATH_RETRY_GOAL_SNAP_CELLS = 16", runtime_globals)
        self.assertIn("WGL_PATH_FALLBACK_GOAL_CELLS = 16", runtime_globals)
        self.assertIn("WGL_PATH_MAX_NODES = 1024", runtime_globals)
        self.assertIn("WGL_PATH_RETRY_MAX_NODES = 2048", runtime_globals)
        self.assertIn("WGL_PATH_RETRY2_MAX_NODES = 4096", runtime_globals)
        self.assertIn("WGL_PATH_HEAP_CAP = 8192", runtime_globals)
        self.assertIn("integer WGL_ASTAR_FALLBACK_NODE = -1", runtime_globals)
        self.assertIn("integer WGL_ASTAR_CLICK_LAYER = 0", runtime_globals)
        self.assertIn(
            "integer WGL_PATH_FRONTIER_MAX_NODES = 256",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_ROUTE_FRONTIER_MAX_PASSES = 4",
            runtime_globals,
        )
        self.assertIn(
            "real WGL_ROUTE_DIRECTION_LATERAL_RATIO = 2.0",
            runtime_globals,
        )
        self.assertIn(
            "real WGL_ROUTE_FRONTIER_MIN_PROGRESS = 8.0",
            runtime_globals,
        )
        self.assertNotIn("WGL_B2_", runtime_globals)
        self.assertNotIn("WGL_PathPlanCore", runtime)
        self.assertNotIn("WGL_PathPlanNearbyTarget", runtime)
        self.assertIn("function WGL_PathFrontierPlan takes", runtime)
        self.assertIn("function WGL_RouteContinueFrontier takes", runtime)
        self.assertNotIn("WGL_AStarBeginFrontier", runtime)

        astar = runtime[
            runtime.index("function WGL_AStarFinishInitialization takes"):
            runtime.index("function WGL_AStarStepExact takes")
        ]
        self.assertIn(
            "function WGL_AStarBeginExact takes real startX, real startY, "
            "real targetX, real targetY, integer boundMargin, "
            "integer snapRadius, integer maxNodes returns nothing",
            astar,
        )
        self.assertIn("local boolean targetTerrainBlocked", runtime)
        self.assertIn(
            "if not targetTerrainBlocked and WGL_RouteSegmentClear("
            "startX, startY, targetX, targetY) then",
            runtime,
        )
        self.assertIn(
            "if WGL_ASTAR_TARGET_BLOCKED or not WGL_PathCellPassable("
            "goalGridX, goalGridY) then",
            astar,
        )
        self.assertIn(
            "if not WGL_AStarSelectSnappedGoal("
            "WGL_ASTAR_CLICK_X, WGL_ASTAR_CLICK_Y, snapRadius) then",
            astar,
        )
        self.assertIn("set WGL_ASTAR_SNAP_RADIUS = snapRadius", astar)
        self.assertIn(
            "call WGL_PathHeapPush(startNode, "
            "WGL_AStarHeuristic(startGridX, startGridY))",
            astar,
        )

        step = runtime[
            runtime.index("function WGL_AStarStepExact takes"):
            runtime.index("function WGL_AStarFinalizeExact takes")
        ]
        self.assertIn(
            "if current == WGL_ASTAR_GOAL_NODE then",
            step,
        )
        self.assertNotIn("WGL_AStarGridInGoalRegion", runtime)
        self.assertIn("call WGL_AStarTrackFallback(currentX, currentY)", step)
        self.assertIn("call WGL_AStarRelaxNeighbors(", step)
        self.assertIn("WGL_AStarExpandBounds()", step)
        self.assertIn("explored >= WGL_ASTAR_MAX_NODES", step)
        self.assertIn("set WGL_PATH_FAILURE = 9", step)
        relax = runtime[
            runtime.index("function WGL_AStarRelaxNeighbors takes"):
            runtime.index("function WGL_AStarExpandBounds takes")
        ]
        self.assertIn("WGL_AStarHeuristic(nextX, nextY)", relax)
        self.assertIn("if dirCost == 14 then", relax)
        self.assertIn("set cornerBlocked = not passEast or not passNorth", relax)

        simplify = runtime[
            runtime.index("function WGL_PathSimplifyWaypoints takes"):
            runtime.index("function WGL_PathAbs takes")
        ]
        self.assertIn("WGL_RouteSegmentClear(anchorX, anchorY, candidateX, candidateY)", simplify)
        finalize = runtime[
            runtime.index("function WGL_AStarFinalizeExact takes"):
            runtime.index("function WGL_GetTerrainMode takes")
        ]
        self.assertIn(
            "set waypointCount = WGL_PathSimplifyWaypoints(waypointCount)",
            finalize,
        )

        planner = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        self.assertIn(
            "call WGL_AStarBeginExact(startX, startY, planTargetX, "
            "planTargetY, "
            "WGL_PATH_BOUND_MARGIN, WGL_PATH_RETRY_GOAL_SNAP_CELLS, "
            "nodeLimit)",
            planner,
        )
        stage1 = runtime[
            runtime.index("function WGL_RouteHandleStage1Search takes"):
            runtime.index("function WGL_RouteStage1Done takes")
        ]
        self.assertNotIn("WGL_AStarBeginExact(", stage1)
        self.assertIn(
            "set WGL_ROUTE_STAGE1_EXPANSIONS = "
            "WGL_ASTAR_EXPANSION_COUNT",
            stage1,
        )
        self.assertIn("set WGL_ROUTE_JOB_PHASE = 6", stage1)
        self.assertNotIn("WGL_ROUTE_JOB_PHASE = 4", stage1)

        stage1_done = runtime[
            runtime.index("function WGL_RouteStage1Done takes"):
            runtime.index("function WGL_RouteStage2Start takes")
        ]
        self.assertIn(
            "call WGL_RouteTruncatePath(WGL_PLAN_CHARGE_DISTANCE)",
            stage1_done,
        )
        truncate = runtime[
            runtime.index("function WGL_RouteTruncatePath takes"):
            runtime.index("function WGL_RouteContinuationAngle takes")
        ]
        self.assertIn("set WGL_ROUTE_PATH_COUNT = index + 1", truncate)
        self.assertIn("set WGL_ROUTE_PATH_LENGTH = maxDistance", truncate)

        stage2 = runtime[
            runtime.index("function WGL_RouteStage2Start takes"):
            runtime.index("function WGL_RouteFinalizeJob takes")
        ]
        self.assertIn("set WGL_ROUTE_CONTINUATION_MODE = 5", stage2)
        self.assertIn("set WGL_ROUTE_CONTINUATION_MODE = 3", stage2)
        self.assertIn("WGL_RouteSegmentClear(continuationX, continuationY, straightEndX, straightEndY)", stage2)
        self.assertNotIn("WGL_AStarBeginFrontier", stage2)
        self.assertNotIn("WGL_ROUTE_CONTINUATION_MODE = 6", stage2)
        self.assertNotIn("WGL_PLAN_FRONTIER", stage2)

        process = runtime[
            runtime.index("function WGL_RouteJobProcessPhase takes"):
            runtime.index("function WGL_RouteJobTick takes")
        ]
        self.assertIn(
            "set WGL_ASTAR_STATUS = WGL_AStarStepExact("
            "WGL_PATH_SLICE_NODES)",
            process,
        )
        self.assertNotIn("WGL_AStarStepFrontier", process)
        self.assertNotIn("WGL_RouteScanB2", process)
    def test_route_planner_shards_jobs_and_resumes_astar(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("WGL_ROUTE_PLAN_NODE_BUDGET = 8192", runtime_globals)
        self.assertIn("WGL_PATH_SLICE_NODES = 48", runtime_globals)
        self.assertIn("WGL_PATH_INIT_SLICE_CELLS = 256", runtime_globals)
        self.assertIn("WGL_ROUTE_JOB_INTERVAL = 0.01", runtime_globals)
        self.assertIn("WGL_ROUTE_JOB_QUEUE_MAX = 64", runtime_globals)
        self.assertIn("timer WGL_ROUTE_ACTIVE_JOB = null", runtime_globals)

        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnChargeOrder takes")
        ]
        self.assertIn("call WGL_RouteJobEnqueue(t)", on_charge)
        self.assertNotIn("WGL_PathPlan(", on_charge)
        self.assertNotIn("WGL_PathPlanNearbyTarget(", on_charge)
        self.assertNotIn("WGL_RouteContinueFrontier(", on_charge)

        worker = runtime[
            runtime.index("function WGL_RouteJobTick takes"):
            runtime.index("function WGL_RouteJobSchedule takes")
        ]
        self.assertIn("exitwhen WGL_ROUTE_ACTIVE_JOB == null or phases >= 8", worker)
        self.assertIn(
            "call TimerStart(worker, WGL_ROUTE_JOB_INTERVAL, false, "
            "function WGL_RouteJobTick)",
            worker,
        )

        process = runtime[
            runtime.index("function WGL_RouteJobProcessPhase takes"):
            runtime.index("function WGL_RouteJobTick takes")
        ]
        self.assertIn(
            "set WGL_ASTAR_STATUS = WGL_AStarStepExact("
            "WGL_PATH_SLICE_NODES)",
            process,
        )
        exact = runtime[
            runtime.index("function WGL_AStarStepExact takes"):
            runtime.index("function WGL_AStarFinalizeExact takes")
        ]
        self.assertIn("steps >= sliceNodes", exact)
        self.assertIn(
            "exitwhen steps >= sliceNodes or "
            "WGL_PATH_HEAP_SIZE <= 0 or explored >= "
            "WGL_ASTAR_MAX_NODES or found",
            exact,
        )

        watchdog = runtime[
            runtime.index("function WGL_ChargePlanWatchdog takes"):
            runtime.index("function WGL_RouteJobActivate takes")
        ]
        self.assertIn("call WGL_RouteJobCancel(chargeTimer)", watchdog)
        order = runtime[
            runtime.index("function WGL_OnChargeOrder takes"):
            runtime.index("function WGL_OnCharge takes")
        ]
        self.assertIn(
            "if WGL_ROUTE_ACTIVE_JOB != null or "
            "WGL_ROUTE_JOB_QUEUE_COUNT > 0 then",
            order,
        )
        self.assertIn(
            "set allowed = true",
            order,
        )

    def test_route_uses_stable_path_lookback_after_target(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "real WGL_ROUTE_TANGENT_LOOKBACK = 96.0",
            runtime_globals,
        )
        self.assertNotIn("WGL_ROUTE_TANGENT_MIN_SEGMENT", runtime_globals)
        self.assertIn(
            "function WGL_RouteContinuationAngle takes real targetX, "
            "real targetY, real fallbackAngle returns real",
            runtime,
        )
        tangent = runtime[
            runtime.index(
                "function WGL_RouteContinuationAngle takes"
            ):
            runtime.index("function WGL_RoutePointClear takes")
        ]
        self.assertIn(
            "local integer lastIndex = WGL_PATH_WAYPOINT_COUNT - 1",
            tangent,
        )
        self.assertNotIn("WGL_ROUTE_PATH", tangent)
        self.assertIn(
            "if RAbsBJ(WGL_PATH_WAYPOINT_X[lastIndex] - targetX) <= 1.0 "
            "and RAbsBJ(WGL_PATH_WAYPOINT_Y[lastIndex] - targetY) <= 1.0 then",
            tangent,
        )
        self.assertIn("set dx = anchorX - candidateX", tangent)
        self.assertIn("set dy = anchorY - candidateY", tangent)
        self.assertIn(
            "if segmentDistance > 0.5 and accumulated + segmentDistance "
            ">= WGL_ROUTE_TANGENT_LOOKBACK then",
            tangent,
        )
        self.assertIn(
            "set ratio = (WGL_ROUTE_TANGENT_LOOKBACK - accumulated) / "
            "segmentDistance",
            tangent,
        )
        self.assertIn(
            "set lookbackX = anchorX + (candidateX - anchorX) * ratio",
            tangent,
        )
        self.assertIn(
            "set lookbackY = anchorY + (candidateY - anchorY) * ratio",
            tangent,
        )
        self.assertIn(
            "return Atan2(targetY - lookbackY, targetX - lookbackX)",
            tangent,
        )
        self.assertIn("return fallbackAngle", tangent)

        on_charge = runtime[
            runtime.index("function WGL_RouteStage2Start takes"):
            runtime.index("function WGL_RouteFinalizeJob takes")
        ]
        self.assertIn(
            "set continuationDirX = WGL_PLAN_DIRECTION_X",
            on_charge,
        )
        self.assertIn(
            "set continuationDirY = WGL_PLAN_DIRECTION_Y",
            on_charge,
        )
        self.assertNotIn("WGL_AStarBeginFrontier", on_charge)
        self.assertIn(
            "set continuationAngle = WGL_RouteContinuationAngle("
            "WGL_PLAN_TARGET_X, WGL_PLAN_TARGET_Y, "
            "WGL_PLAN_ANGLE)",
            on_charge,
        )
        self.assertIn(
            "set continuationDirX = Cos(continuationAngle)",
            on_charge,
        )
        self.assertIn(
            "set continuationDirY = Sin(continuationAngle)",
            on_charge,
        )
        self.assertIn(
            "set straightEndX = continuationX + "
            "continuationDirX * remainingRouteDistance",
            on_charge,
        )
        self.assertIn(
            "set straightEndY = continuationY + continuationDirY * "
            "remainingRouteDistance",
            on_charge,
        )
        self.assertIn("exitAngle=", runtime)

    def test_route_debug_logging_is_gated_and_diagnostic(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertIn("boolean WGL_ROUTE_DEBUG = false", runtime_globals)
        self.assertIn(
            'string WGL_ROUTE_LOG_FILE = '
            '"ALAS-WarglaiveRouteLog.txt"',
            runtime_globals,
        )
        self.assertIn("WGL_ROUTE_LOG_SIZE = 256", runtime_globals)
        self.assertIn("timer WGL_ROUTE_LOG_TIMER = null", runtime_globals)
        self.assertIn("WGL_ROUTE_LOG_FLUSH_DELAY = 0.75", runtime_globals)
        self.assertIn(
            "if not WGL_ROUTE_DEBUG then",
            runtime,
        )
        self.assertIn("call PreloadGenStart()", runtime)
        self.assertIn("call Preload(WGL_ROUTE_LOG_LINES[index])", runtime)
        self.assertIn("call PreloadGenEnd(WGL_ROUTE_LOG_FILE)", runtime)
        write_log = runtime[
            runtime.index("function WGL_WriteRouteLog takes"):
            runtime.index("function WGL_FlushRouteLogTick takes")
        ]
        self.assertIn("call PreloadGenClear()", write_log)
        self.assertLess(
            write_log.index("call PreloadGenClear()"),
            write_log.index("call PreloadGenStart()"),
        )
        self.assertIn(
            'event=PLAN perf=" + WGL_PerfLevelCode(WGL_PERF_JOB_LEVEL) '
            '+ " sliceNodes=" + I2S(WGL_PERF_ACTIVE_SLICE_NODES) '
            '+ " sealed=',
            runtime,
        )
        self.assertIn("event=STAGE1_BASE result=", runtime)
        self.assertIn("event=STAGE1 sealed=", runtime)
        self.assertIn("event=BOUND_EXPAND margin=", runtime)
        self.assertIn("event=STAGE2 sealed=", runtime)
        self.assertIn("event=ROUTE sealed=", runtime)
        self.assertIn("event=PARTIAL reason=", runtime)
        self.assertIn("event=DEADLINE stage=", runtime)
        self.assertIn("clickBlocked=", runtime)
        self.assertIn("passesB=", runtime)
        self.assertIn("remainingAfterB=", runtime)
        self.assertIn("explored=", runtime)
        self.assertIn("maxNodes=", runtime)
        self.assertIn("waypoints=", runtime)
        self.assertIn("failure=", runtime)
        self.assertIn("planSeconds=", runtime)
        self.assertIn("event=STOP reason=", runtime)
        self.assertIn("planning=", runtime)
        self.assertIn("unitFacing=", runtime)
        self.assertIn("initialFacing=", runtime)
        self.assertIn("facing=", runtime)
        self.assertIn("margin=", runtime)
        self.assertIn("expansions=", runtime)
        self.assertIn("length=", runtime)
        self.assertNotIn("BEFORE_MOVE_STUNNED", runtime)
        self.assertNotIn("INTERRUPTED_BEFORE_MOVE", runtime)
        self.assertNotIn("ITEM_LOST_BEFORE_MOVE", runtime)
        self.assertIn("PLAYER_STOP", runtime)
        self.assertIn("PLAYER_HOLD_POSITION", runtime)
        log_route = runtime[
            runtime.index("function WGL_LogRoute takes"):
            runtime.index("function WGL_LogRouteStop takes")
        ]
        self.assertIn(
            "set WGL_ROUTE_LOG_TIMER = CreateTimer()",
            log_route,
        )
        self.assertIn(
            "TimerStart(WGL_ROUTE_LOG_TIMER, "
            "WGL_ROUTE_LOG_FLUSH_DELAY, false, "
            "function WGL_FlushRouteLogTick)",
            log_route,
        )
        self.assertNotIn("call PreloadGenStart()", log_route)
        self.assertIn(
            "function WGL_WriteRouteLog takes nothing returns nothing",
            runtime,
        )
        self.assertIn(
            "function WGL_FlushRouteLogTick takes nothing returns nothing",
            runtime,
        )
        stop_log = runtime[
            runtime.index("function WGL_LogRouteStop takes"):
            runtime.index("function WGL_RouteResetPath takes")
        ]
        self.assertIn("call WGL_FlushRouteLog()", stop_log)
        for failure_code in (2, 3, 4, 5, 6):
            self.assertIn(
                f"set WGL_PATH_FAILURE = {failure_code}",
                runtime,
            )
        self.assertIn("set WGL_PATH_FAILURE = 9", runtime)
        self.assertIn("set WGL_ROUTE_STAGE1_FAILURE = 8", runtime)

        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            normal = WPN.build_warglaive_module(work / "normal", "I106")
            debug = WPN.build_warglaive_module(
                work / "debug",
                "I106",
                debug_logging=True,
            )
            self.assertIn(
                "boolean WGL_ROUTE_DEBUG = false",
                (normal / "g.j").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "boolean WGL_ROUTE_DEBUG = true",
                (debug / "g.j").read_text(encoding="utf-8"),
            )

    def test_engine_accepted_excess_range_is_logged_and_routed(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        setup = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        excess = setup[
            setup.index(
                "if clickDistance > planningDistance + 0.5 then"
            ):
            setup.index("set WGL_TREE_BLOCK_ACTIVE = false")
        ]
        exception_log = runtime[
            runtime.index("function WGL_WriteExceptionLog takes"):
            runtime.index("function WGL_DefenseTypeName takes")
        ]

        self.assertIn(
            'string WGL_EXCEPTION_LOG_FILE = '
            '"ALAS-WarglaiveExceptionLog.txt"',
            runtime_globals,
        )
        self.assertIn("WGL_EXCEPTION_LOG_SIZE = 64", runtime_globals)
        self.assertIn(
            "set planTargetX = startX + directionX * planningDistance",
            excess,
        )
        self.assertIn(
            "set planTargetY = startY + directionY * planningDistance",
            excess,
        )
        self.assertIn(
            "call WGL_LogException("
            '"event=CAST_RANGE_EXCESS engineAccepted=1 '
            'action=CLAMP_PLAN_TARGET sealed="',
            excess,
        )
        self.assertNotIn("WGL_ROUTE_DEBUG", excess)
        self.assertIn("if clickDistance >= 1.0 then", setup)
        self.assertNotIn(
            "if clickDistance >= 1.0 and clickDistance <= "
            "planningDistance + 0.5 then",
            setup,
        )
        self.assertIn(
            "call WGL_AStarBeginExact(startX, startY, planTargetX, "
            "planTargetY,",
            setup,
        )
        self.assertNotIn("WGL_ROUTE_DEBUG", exception_log)
        self.assertIn("call PreloadGenClear()", exception_log)
        self.assertIn("call PreloadGenStart()", exception_log)
        self.assertIn(
            "call Preload(WGL_EXCEPTION_LOG_LINES[index])",
            exception_log,
        )
        self.assertIn(
            "call PreloadGenEnd(WGL_EXCEPTION_LOG_FILE)",
            exception_log,
        )

    def test_charge_plan_watchdog_falls_back_to_straight_charge(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertIn("hashtable WGL_PLAN_HT = null", runtime_globals)
        self.assertIn(
            "WGL_CHARGE_PLAN_WATCHDOG_DELAY = 1.00",
            runtime_globals,
        )
        self.assertIn(
            "WGL_CHARGE_PLAN_SOFT_DEADLINE = 0.45",
            runtime_globals,
        )
        self.assertIn(
            "WGL_CHARGE_PLAN_MID_DEADLINE = 0.70",
            runtime_globals,
        )
        self.assertIn(
            "boolean WGL_PLAN_CLICK_BLOCKED = false",
            runtime_globals,
        )
        self.assertIn(
            "WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN = 1.0",
            runtime_globals,
        )
        self.assertIn(
            "function WGL_ChargePlanWatchdog takes nothing "
            "returns nothing",
            runtime,
        )
        watchdog = runtime[
            runtime.index("function WGL_ChargePlanWatchdog takes"):
            runtime.index("function WGL_RouteJobActivate takes")
        ]
        self.assertIn("local boolean activePlan = false", watchdog)
        self.assertIn(
            "set activePlan = WGL_ROUTE_ACTIVE_JOB == chargeTimer",
            watchdog,
        )
        self.assertIn(
            "call WGL_RouteJobCancel(chargeTimer)",
            watchdog,
        )
        self.assertIn(
            "call WGL_PerfFinishJob(false)",
            watchdog,
        )
        self.assertIn(
            "WGL_RoutePrepareBestPartialFallback("
            "chargeTimer, reason)",
            watchdog,
        )
        self.assertIn(
            "call WGL_RoutePrepareStraightFallback("
            "chargeTimer, reason)",
            watchdog,
        )
        self.assertIn(
            "call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 28)",
            watchdog,
        )
        self.assertIn(
            "call FlushChildHashtable(WGL_PLAN_HT, watchdogId)",
            watchdog,
        )
        self.assertIn(
            "call WGL_CompleteChargePlan(chargeTimer)",
            watchdog,
        )
        self.assertIn("call DestroyTimer(watchdog)", watchdog)
        self.assertNotIn("restoredMana", watchdog)
        self.assertNotIn("IssueImmediateOrder", watchdog)
        self.assertNotIn('"附近没有可冲锋路径"', watchdog)
        self.assertNotIn("DestroyTimer(chargeTimer)", watchdog)
        self.assertNotIn("路径规划超时", runtime)
        self.assertIn(
            "function WGL_CancelChargePlanWatchdog takes "
            "integer timerId returns nothing",
            runtime,
        )
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnChargeOrder takes")
        ]
        create_watchdog = on_charge.index(
            "set planWatchdog = CreateTimer()"
        )
        self.assertNotIn("正在计算冲锋路径", runtime)
        activate = runtime[
            runtime.index("function WGL_RouteJobActivate takes"):
            runtime.index("function WGL_RouteJobSetup takes")
        ]
        self.assertIn(
            "call TimerStart(watchdog, "
            "WGL_CHARGE_PLAN_SOFT_DEADLINE, false, "
            "function WGL_ChargePlanWatchdog)",
            activate,
        )
        planner = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        self.assertIn("call WGL_LoadTreeBlocks(", planner)
        self.assertLess(create_watchdog, len(on_charge))
        complete = runtime[
            runtime.index("function WGL_CompleteChargePlan takes"):
            runtime.index("function WGL_RouteJobDiscard takes")
        ]
        no_path = complete.index(
            'call WGL_RoutePrepareStraightFallback(t, "NO_PATH")'
        )
        success_cancel = complete.index(
            "call WGL_CancelChargePlanWatchdog(timerId)",
            no_path,
        )
        charge_started = complete.index(
            "call WGL_BeginChargeMove(caster, timerId)",
            no_path,
        )
        self.assertLess(
            complete.index(
                "call TimerStart(runtimeWatchdog, movementDuration + "
                "WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN, false, "
                "function WGL_ChargeRuntimeWatchdog)",
                no_path,
            ),
            success_cancel,
        )
        self.assertLess(success_cancel, charge_started)

    def test_route_plan_uses_soft_deadline_and_progress_gates(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        watchdog = runtime[
            runtime.index("function WGL_ChargePlanWatchdog takes"):
            runtime.index("function WGL_RouteJobActivate takes")
        ]
        activate = runtime[
            runtime.index("function WGL_RouteJobActivate takes"):
            runtime.index("function WGL_RouteJobSetup takes")
        ]
        should_extend = runtime[
            runtime.index("function WGL_RoutePlanShouldExtend takes"):
            runtime.index("function WGL_PathFrontierPlan takes")
        ]

        for constant in (
            "real WGL_CHARGE_PLAN_SOFT_DEADLINE = 0.45",
            "real WGL_CHARGE_PLAN_MID_DEADLINE = 0.70",
            "real WGL_CHARGE_PLAN_WATCHDOG_DELAY = 1.00",
            "real WGL_PATH_PARTIAL_EXTEND_MIN_GAIN = 96.0",
            "real WGL_PATH_PARTIAL_EXTEND_RATIO = 0.70",
            "real WGL_PATH_PARTIAL_EXTEND_NEXT_GAIN = 64.0",
        ):
            self.assertIn(constant, runtime_globals)
        self.assertIn(
            "call TimerStart(watchdog, "
            "WGL_CHARGE_PLAN_SOFT_DEADLINE, false, "
            "function WGL_ChargePlanWatchdog)",
            activate,
        )
        self.assertIn(
            "WGL_RoutePlanShouldExtend(timerId, deadlineStage)",
            watchdog,
        )
        self.assertIn(
            "deadlineStage + 1",
            watchdog,
        )
        self.assertIn(
            "WGL_CHARGE_PLAN_MID_DEADLINE - "
            "WGL_CHARGE_PLAN_SOFT_DEADLINE",
            watchdog,
        )
        self.assertIn(
            "WGL_CHARGE_PLAN_WATCHDOG_DELAY - "
            "WGL_CHARGE_PLAN_MID_DEADLINE",
            watchdog,
        )
        self.assertIn(
            "event=DEADLINE stage=",
            watchdog,
        )
        for token in (
            "WGL_ASTAR_STATUS == 1",
            "WGL_ASTAR_STATUS == 3",
            "WGL_ASTAR_STATUS == 4",
            "WGL_PATH_PARTIAL_EXTEND_MIN_GAIN",
            "WGL_PATH_PARTIAL_EXTEND_RATIO",
            "WGL_PATH_PARTIAL_EXTEND_NEXT_GAIN",
        ):
            self.assertIn(token, should_extend)
        self.assertIn(
            "WGL_PATH_PARTIAL_EXTEND_NEXT_GAIN",
            should_extend,
        )

    def test_route_reuses_search_state_and_tracks_reachable_partial(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        handle = runtime[
            runtime.index("function WGL_RouteHandleStage1Search takes"):
            runtime.index("function WGL_RouteStage1Done takes")
        ]
        begin = runtime[
            runtime.index("function WGL_AStarBeginExact takes"):
            runtime.index("function WGL_AStarNeighborPassable takes")
        ]
        finish = runtime[
            runtime.index("function WGL_AStarFinishInitialization takes"):
            runtime.index("function WGL_AStarBeginExact takes")
        ]
        expand = runtime[
            runtime.index("function WGL_AStarExpandBounds takes"):
            runtime.index("function WGL_AStarStepExact takes")
        ]
        track = runtime[
            runtime.index("function WGL_AStarTrackFallback takes"):
            runtime.index("function WGL_AStarFallbackReady takes")
        ]
        persist = runtime[
            runtime.index("function WGL_RoutePersistCurrentPartial takes"):
            runtime.index("function WGL_RoutePlanBestPartialGain takes")
        ]

        self.assertNotIn("call WGL_AStarBeginExact(", handle)
        self.assertIn("call WGL_PathNextSearchStamp()", begin)
        self.assertNotIn("WGL_PATH_G[index] = 999999", begin)
        self.assertIn("WGL_ASTAR_OUTER_MARGIN = outerMargin", begin)
        self.assertIn("WGL_AStarExpandBounds", runtime)
        self.assertIn("call WGL_AStarRelaxNeighbors(", expand)
        self.assertNotIn("WGL_AStarBeginExact(", expand)
        self.assertNotIn("WGL_PathNextSearchStamp()", expand)
        self.assertNotIn("set WGL_ASTAR_GOAL_NODE", expand)
        self.assertIn(
            "WGL_ASTAR_PARTIAL_NODE = -1",
            begin,
        )
        self.assertIn(
            "WGL_ASTAR_START_CLICK_DISTANCE = SquareRoot(",
            begin,
        )
        self.assertIn(
            "distanceSq < WGL_ASTAR_PARTIAL_DISTANCE_SQ",
            track,
        )
        self.assertIn(
            "set WGL_ASTAR_PARTIAL_NODE = WGL_PathIndex(gridX, gridY)",
            track,
        )
        self.assertLess(
            track.index("distanceSq < WGL_ASTAR_PARTIAL_DISTANCE_SQ"),
            track.index("GetTerrainCliffLevel(worldX, worldY)"),
        )
        self.assertIn(
            "gain <= WGL_PLAN_BEST_PARTIAL_GAIN + 0.5",
            persist,
        )
        self.assertIn(
            "set WGL_PLAN_BEST_PARTIAL_GAIN = gain",
            persist,
        )
        self.assertIn(
            "call WGL_RouteResetPath()",
            persist,
        )

    def test_route_plan_clears_previous_astar_state_before_search(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        setup = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        partial = runtime[
            runtime.index(
                "function WGL_RoutePrepareBestPartialFallback takes",
            ):
            runtime.index("function WGL_RoutePlanShouldExtend takes")
        ]
        search_branch = setup.index(
            "if clickDistance >= 1.0 then"
        )
        for reset in (
            "set WGL_ASTAR_STATUS = 0",
            "set WGL_ASTAR_FALLBACK_DISTANCE = 999999999.0",
            "set WGL_ASTAR_FALLBACK_NODE = -1",
            "set WGL_ASTAR_PARTIAL_DISTANCE_SQ = 999999999.0",
            "set WGL_ASTAR_PARTIAL_NODE = -1",
            "set WGL_ASTAR_START_CLICK_DISTANCE = 0.0",
        ):
            self.assertIn(reset, setup)
            self.assertLess(setup.index(reset), search_branch)
        guard = partial.index("if WGL_ASTAR_STATUS == 0 then")
        self.assertLess(
            guard,
            partial.index("call WGL_RoutePersistCurrentPartial()"),
        )
        self.assertIn(
            "if WGL_ASTAR_STATUS == 0 then\n"
            "        return false\n"
            "    endif",
            partial,
        )

    def test_route_boundary_grows_without_restarting_or_reinitializing(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        choose = runtime[
            runtime.index("function WGL_AStarChooseOuterMargin takes"):
            runtime.index("function WGL_AStarMinGrid takes")
        ]
        begin = runtime[
            runtime.index("function WGL_AStarBeginExact takes"):
            runtime.index("function WGL_AStarNeighborPassable takes")
        ]
        finish = runtime[
            runtime.index("function WGL_AStarFinishInitialization takes"):
            runtime.index("function WGL_AStarBeginExact takes")
        ]
        step = runtime[
            runtime.index("function WGL_AStarStepExact takes"):
            runtime.index("function WGL_AStarFinalizeExact takes")
        ]
        expand = runtime[
            runtime.index("function WGL_AStarExpandBounds takes"):
            runtime.index("function WGL_AStarStepExact takes")
        ]

        self.assertIn(
            "if width * height <= WGL_PATH_MAX_CELLS then",
            choose,
        )
        self.assertIn("set margin = margin - 1", choose)
        self.assertIn("set WGL_ASTAR_OUTER_MARGIN = outerMargin", begin)
        self.assertIn("set WGL_ASTAR_REQUEST_SNAP_RADIUS = snapRadius", begin)
        self.assertIn("call WGL_AStarFinishInitialization()", begin)
        self.assertIn("call WGL_PathNextSearchStamp()", begin)
        self.assertIn("set WGL_PATH_HEAP_SIZE = 0", finish)
        self.assertIn("call WGL_PathHeapPush(", finish)
        self.assertNotIn("WGL_ASTAR_STATUS = 5", begin)
        self.assertNotIn("WGL_AStarInitializeStep", runtime)
        self.assertIn(
            "if WGL_PATH_HEAP_SIZE <= 0 and "
            "explored < WGL_ASTAR_MAX_NODES and "
            "WGL_AStarExpandBounds() then",
            step,
        )
        for token in (
            "set WGL_ASTAR_BOUND_MIN_X = newMinX",
            "set WGL_ASTAR_BOUND_MAX_X = newMaxX",
            "set WGL_ASTAR_BOUND_MIN_Y = newMinY",
            "set WGL_ASTAR_BOUND_MAX_Y = newMaxY",
            "set WGL_ASTAR_EXPANSION_COUNT = "
            "WGL_ASTAR_EXPANSION_COUNT + 1",
            "call WGL_AStarRelaxNeighbors(",
            "event=BOUND_EXPAND margin=",
        ):
            self.assertIn(token, expand)
        for forbidden in (
            "WGL_AStarBeginExact(",
            "WGL_AStarFinishInitialization(",
            "WGL_PathNextSearchStamp()",
            "WGL_PATH_G[index] = 999999",
            "set WGL_ASTAR_GOAL_NODE",
            "set WGL_ASTAR_TARGET_X",
            "WGL_AStarSelectSnappedGoal(",
        ):
            self.assertNotIn(forbidden, expand)
        self.assertNotIn("WGL_ASTAR_INIT_COUNT", begin)
        self.assertNotIn("WGL_ASTAR_INIT_INDEX", begin)
        self.assertNotIn("WGL_ASTAR_STATUS = 5", runtime)

    def test_route_partial_fallback_precedes_straight_fallback(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        watchdog = runtime[
            runtime.index("function WGL_ChargePlanWatchdog takes"):
            runtime.index("function WGL_RouteJobActivate takes")
        ]
        partial = runtime[
            runtime.index(
                "function WGL_RoutePrepareBestPartialFallback takes",
            ):
            runtime.index("function WGL_RoutePlanShouldExtend takes")
        ]
        stage1_done = runtime[
            runtime.index("function WGL_RouteStage1Done takes"):
            runtime.index("function WGL_RouteStage2Start takes")
        ]

        partial_position = watchdog.index(
            "WGL_RoutePrepareBestPartialFallback(chargeTimer, reason)",
        )
        straight_position = watchdog.index(
            "call WGL_RoutePrepareStraightFallback("
            "chargeTimer, reason)",
        )
        self.assertLess(partial_position, straight_position)
        self.assertIn(
            "if not WGL_RoutePrepareBestPartialFallback("
            "chargeTimer, reason) then",
            watchdog,
        )
        for token in (
            "call WGL_RoutePersistCurrentPartial()",
            "WGL_PLAN_BEST_PARTIAL_GAIN < "
            "WGL_PATH_PARTIAL_MIN_GAIN",
            "call WGL_RouteTruncatePath(chargeDistance)",
            "WGL_RouteSegmentClear(lastX, lastY, clickX, clickY)",
            "call WGL_RouteAppendPoint(clickX, clickY)",
            "set WGL_PATH_WAYPOINT_COUNT = WGL_ROUTE_PATH_COUNT",
            "set WGL_PLAN_PATH_TO_TARGET = pathToTarget",
            "set WGL_ROUTE_CONTINUATION_MODE = "
            "WGL_ROUTE_CONTINUATION_PARTIAL",
            "event=PARTIAL reason=",
        ):
            self.assertIn(token, partial)
        self.assertIn(
            "WGL_RoutePrepareBestPartialFallback("
            "WGL_ROUTE_ACTIVE_JOB, \"SEARCH_EXHAUSTED\")",
            stage1_done,
        )
        success = stage1_done[
            stage1_done.index("if WGL_PLAN_PATH_COUNT > 0 then"):
            stage1_done.index("else")
        ]
        self.assertLess(
            success.index("call WGL_RouteResetPath()"),
            success.index("call WGL_RouteAppendPlan()"),
        )

    def test_charge_runtime_watchdog_uses_unified_finish_cleanup(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "function WGL_CancelChargeRuntimeWatchdog takes "
            "integer timerId returns nothing",
            runtime,
        )
        self.assertIn(
            "function WGL_ChargeRuntimeWatchdog takes nothing "
            "returns nothing",
            runtime,
        )
        watchdog = runtime[
            runtime.index("function WGL_ChargeRuntimeWatchdog takes"):
            runtime.index("function WGL_RouteResetPath takes")
        ]
        self.assertIn('"RUNTIME_TIMEOUT"', watchdog)
        self.assertIn(
            "call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 29)",
            watchdog,
        )
        self.assertIn(
            "call FlushChildHashtable(WGL_PLAN_HT, watchdogId)",
            watchdog,
        )
        self.assertIn("call WGL_FinishCharge(chargeTimer)", watchdog)
        self.assertIn("call DestroyTimer(watchdog)", watchdog)
        finish = runtime[
            runtime.index("function WGL_FinishCharge takes"):
            runtime.index("function WGL_CancelChargeForUnit takes")
        ]
        cancel_watchdog = finish.index(
            "call WGL_CancelChargeRuntimeWatchdog(timerId)"
        )
        flush_charge = finish.index(
            "call FlushChildHashtable(WGL_CHARGE_HT, timerId)"
        )
        self.assertLess(cancel_watchdog, flush_charge)
        on_charge = runtime[
            runtime.index("function WGL_CompleteChargePlan takes"):
            runtime.index("function WGL_RouteJobDiscard takes")
        ]
        no_path = on_charge.index(
            'call WGL_RoutePrepareStraightFallback(t, "NO_PATH")'
        )
        runtime_create = on_charge.index(
            "set runtimeWatchdog = CreateTimer()",
            no_path,
        )
        self.assertIn(
            "call SaveTimerHandle(WGL_CHARGE_HT, timerId, 29, "
            "runtimeWatchdog)",
            on_charge,
        )
        self.assertIn(
            "call TimerStart(runtimeWatchdog, movementDuration + "
            "WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN, false, "
            "function WGL_ChargeRuntimeWatchdog)",
            on_charge,
        )
        charge_started = on_charge.index(
            "call WGL_BeginChargeMove(caster, timerId)",
            runtime_create,
        )
        self.assertLess(runtime_create, charge_started)
        self.assertNotIn("leadIn", on_charge)

    def test_route_goal_snap_uses_fixed_same_layer_goal(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("integer WGL_PATH_GOAL_SNAP_CELLS = 8", runtime_globals)
        self.assertIn(
            "integer WGL_PATH_RETRY_GOAL_SNAP_CELLS = 16",
            runtime_globals,
        )
        self.assertIn("integer WGL_ASTAR_SNAP_RADIUS = 0", runtime_globals)
        self.assertNotIn("WGL_ASTAR_GOAL_RADIUS", runtime_globals)
        self.assertNotIn("WGL_AStarGridInGoalRegion", runtime)
        self.assertNotIn("local integer slack = WGL_ASTAR_GOAL_RADIUS", runtime)

        selector = runtime[
            runtime.index("function WGL_AStarSelectSnappedGoal takes"):
            runtime.index("function WGL_AStarBeginExact takes")
        ]
        self.assertIn(
            "local integer targetLayer = GetTerrainCliffLevel("
            "targetX, targetY)",
            selector,
        )
        self.assertIn(
            "set layer = GetTerrainCliffLevel(worldX, worldY)",
            selector,
        )
        self.assertIn("if WGL_PathCellPassable(gridX, gridY) then", selector)
        self.assertIn("if layer == targetLayer then", selector)
        self.assertIn("set distanceSq = dx * dx + dy * dy", selector)
        self.assertIn("if distanceSq < bestDistanceSq then", selector)
        self.assertIn("set WGL_ASTAR_GOAL_GRID_X = bestGridX", selector)
        self.assertIn("set WGL_ASTAR_GOAL_GRID_Y = bestGridY", selector)
        self.assertIn("set WGL_ASTAR_TARGET_X = I2R(", selector)
        self.assertIn("set WGL_ASTAR_TARGET_Y = I2R(", selector)
        self.assertIn(
            "function WGL_AStarHeuristic takes integer gridX, "
            "integer gridY returns integer\n"
            "    return WGL_PathHeuristic(gridX, gridY)\n"
            "endfunction",
            runtime,
        )

        step = runtime[
            runtime.index("function WGL_AStarStepExact takes"):
            runtime.index("function WGL_AStarFinalizeExact takes")
        ]
        self.assertIn("if current == WGL_ASTAR_GOAL_NODE then", step)
        self.assertNotIn("WGL_ASTAR_GOAL_RADIUS", step)
        planner = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        self.assertIn(
            "WGL_PATH_BOUND_MARGIN, WGL_PATH_RETRY_GOAL_SNAP_CELLS, "
            "nodeLimit",
            planner,
        )
        stage1 = runtime[
            runtime.index("function WGL_RouteHandleStage1Search takes"):
            runtime.index("function WGL_RouteStage1Done takes")
        ]
        self.assertNotIn("WGL_AStarBeginExact(", stage1)
        self.assertNotIn("WGL_AStarSelectSnappedGoal(", stage1)
        self.assertIn("set WGL_ROUTE_JOB_PHASE = 6", stage1)
        self.assertNotIn("WGL_ROUTE_JOB_PHASE = 4", stage1)
        expand = runtime[
            runtime.index("function WGL_AStarExpandBounds takes"):
            runtime.index("function WGL_AStarStepExact takes")
        ]
        self.assertNotIn("WGL_AStarSelectSnappedGoal(", expand)
        self.assertNotIn("set WGL_ASTAR_GOAL_NODE", expand)
        self.assertNotIn("set WGL_ASTAR_TARGET_X", expand)

        stage2 = runtime[
            runtime.index("function WGL_RouteStage2Start takes"):
            runtime.index("function WGL_RouteFinalizeJob takes")
        ]
        self.assertIn("set WGL_ROUTE_CONTINUATION_MODE = 0", stage2)
        self.assertNotIn("WGL_ROUTE_CONTINUATION_MODE = 6", stage2)
        self.assertNotIn("WGL_AStarBeginFrontier", stage2)
        self.assertNotIn("WGL_PathPlanNearbyTarget", runtime)
        self.assertIn("WGL_PathFrontierPlan", stage2)
        self.assertIn("WGL_RouteContinueFrontier", stage2)
        self.assertNotIn("WGL_PathLocalPlan", runtime)

    def test_failed_target_falls_back_to_nearest_reachable_same_layer_node(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")

        track = runtime[
            runtime.index("function WGL_AStarTrackFallback takes"):
            runtime.index("function WGL_AStarSelectSnappedGoal takes")
        ]
        self.assertIn(
            "if dx * dx + dy * dy > "
            "WGL_PATH_FALLBACK_GOAL_CELLS * "
            "WGL_PATH_FALLBACK_GOAL_CELLS then",
            track,
        )
        self.assertIn(
            "if GetTerrainCliffLevel(worldX, worldY) != "
            "WGL_ASTAR_CLICK_LAYER then",
            track,
        )
        self.assertIn(
            "set clickDx = worldX - WGL_ASTAR_CLICK_X",
            track,
        )
        self.assertIn(
            "set clickDy = worldY - WGL_ASTAR_CLICK_Y",
            track,
        )
        self.assertIn(
            "if distanceSq < WGL_ASTAR_FALLBACK_DISTANCE then",
            track,
        )
        self.assertIn(
            "set WGL_ASTAR_FALLBACK_NODE = "
            "WGL_PathIndex(gridX, gridY)",
            track,
        )

        fallback = runtime[
            runtime.index("function WGL_AStarUseReachableFallback takes"):
            runtime.index("function WGL_GetTerrainMode takes")
        ]
        self.assertIn("local integer fallbackNode = WGL_ASTAR_FALLBACK_NODE", fallback)
        self.assertIn("if fallbackNode < 0 then", fallback)
        self.assertIn("set WGL_ASTAR_GOAL_NODE = fallbackNode", fallback)
        self.assertIn("set WGL_ASTAR_STATUS = 3", fallback)
        self.assertIn("return WGL_AStarFinalizeExact()", fallback)

        stage1 = runtime[
            runtime.index("function WGL_RouteHandleStage1Search takes"):
            runtime.index("function WGL_RouteStage1Done takes")
        ]
        self.assertIn(
            "if result <= 0 and "
            "(failure == 5 or failure == 9) then",
            stage1,
        )
        self.assertIn(
            "set result = WGL_AStarUseReachableFallback()",
            stage1,
        )

    def test_route_planner_limits_frame_work_and_continues_with_frontier(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("WGL_PATH_SLICE_NODES = 48", runtime_globals)
        self.assertIn("WGL_PATH_INIT_SLICE_CELLS = 256", runtime_globals)
        self.assertIn("WGL_PATH_FALLBACK_EARLY_NODES = 384", runtime_globals)
        self.assertIn(
            "WGL_PATH_RETRY_FALLBACK_EARLY_NODES = 768",
            runtime_globals,
        )
        self.assertIn(
            "WGL_CHARGE_PLAN_WATCHDOG_DELAY = 1.00",
            runtime_globals,
        )
        self.assertIn(
            "function WGL_AStarFallbackReady takes integer explored "
            "returns boolean",
            runtime,
        )
        self.assertIn("set WGL_ASTAR_STATUS = 4", runtime)
        self.assertIn(
            "elseif status == 4 then\n"
            "        set WGL_PLAN_PATH_EXACT = false\n"
            "        set result = WGL_AStarUseReachableFallback()",
            runtime,
        )

        ensure = runtime[
            runtime.index("function WGL_PathEnsureCell takes"):
            runtime.index("function WGL_PathNextSearchStamp takes")
        ]
        self.assertIn(
            "if WGL_PATH_STAMP[index] != WGL_PATH_SEARCH_STAMP then",
            ensure,
        )
        self.assertIn(
            "set WGL_PATH_STAMP[index] = WGL_PATH_SEARCH_STAMP",
            ensure,
        )
        begin = runtime[
            runtime.index("function WGL_AStarBeginExact takes"):
            runtime.index("function WGL_AStarNeighborPassable takes")
        ]
        self.assertIn("call WGL_PathNextSearchStamp()", begin)
        self.assertNotIn("WGL_PATH_G[index] = 999999", begin)
        expand = runtime[
            runtime.index("function WGL_AStarExpandBounds takes"):
            runtime.index("function WGL_AStarStepExact takes")
        ]
        self.assertIn("call WGL_AStarRelaxNeighbors(", expand)
        self.assertIn("event=BOUND_EXPAND margin=", expand)
        process = runtime[
            runtime.index("function WGL_RouteJobProcessPhase takes"):
            runtime.index("function WGL_RouteJobTick takes")
        ]
        self.assertIn(
            "set WGL_ASTAR_STATUS = WGL_AStarStepExact("
            "WGL_PATH_SLICE_NODES)",
            process,
        )
        self.assertNotIn("WGL_AStarInitializeStep", process)

        frontier = runtime[
            runtime.index("function WGL_PathFrontierPlan takes"):
            runtime.index("function WGL_RouteContinueFrontier takes")
        ]
        self.assertIn(
            "WGL_ROUTE_FRONTIER_MIN_PROGRESS and lateral <= forward * "
            "WGL_ROUTE_DIRECTION_LATERAL_RATIO and lateral <= budget * 0.85",
            frontier,
        )
        self.assertIn(
            "score = R2I(forward * 10.0 - lateral * 3.0) - "
            "WGL_PATH_G[current] * 2",
            frontier,
        )
        self.assertIn(
            "if not WGL_PathCellPassable(currentX + dirXInt, currentY) "
            "or not WGL_PathCellPassable(currentX, currentY + dirYInt) then",
            frontier,
        )
        self.assertIn("count >= WGL_PATH_HEAP_CAP", frontier)

        frontier_continue = runtime[
            runtime.index("function WGL_RouteContinueFrontier takes"):
            runtime.index("function WGL_GetTerrainMode takes")
        ]
        self.assertIn("local integer passes = 1", frontier_continue)
        self.assertIn(
            "exitwhen passes >= WGL_ROUTE_FRONTIER_MAX_PASSES or "
            "remaining <= 1.0 or WGL_ROUTE_PLAN_NODES_LEFT < 64",
            frontier_continue,
        )
        self.assertIn(
            "set progress = (nextX - currentX) * dirX + "
            "(nextY - currentY) * dirY",
            frontier_continue,
        )
        self.assertIn(
            "if progress < WGL_ROUTE_FRONTIER_MIN_PROGRESS then",
            frontier_continue,
        )
        self.assertIn("call WGL_RouteAppendPlan()", frontier_continue)

        edge = runtime[
            runtime.index("function WGL_RouteSafeLength takes"):
            runtime.index("function WGL_PathSimplifyWaypoints takes")
        ]
        self.assertIn(
            "function WGL_RouteAppendEdgeContinuation takes",
            edge,
        )
        self.assertIn("set safeLength = WGL_RouteSafeLength(", edge)
        self.assertNotIn("desiredAngle", edge)
        self.assertNotIn("WGL_PLAN_CLICK_BLOCKED", edge)
        self.assertNotIn("Cos(candidateAngle - desiredAngle)", edge)
        self.assertIn("local real baseAngle = startAngle", edge)
        self.assertIn("local real headingOffset = 0.0", edge)
        self.assertIn("local integer lockedSide = 0", edge)
        self.assertIn(
            "if lockedSide == 0 or RAbsBJ(offset - headingOffset) <= "
            "0.0001 or (offset > 0.0 and lockedSide > 0 and "
            "offset > headingOffset) or (offset < 0.0 and "
            "lockedSide < 0 and offset < headingOffset) then",
            edge,
        )
        self.assertIn(
            "set score = usableLength * 100.0 - turnDelta * 100.0",
            edge,
        )
        self.assertIn("set score = score + 100000.0", edge)
        self.assertIn(
            "if lockedSide == 0 and bestSide != 0 then\n"
            "            set lockedSide = bestSide",
            edge,
        )
        self.assertIn(
            "set WGL_PLAN_EXIT_ANGLE = baseAngle + headingOffset",
            edge,
        )
        stage2 = runtime[
            runtime.index("function WGL_RouteStage2Start takes"):
            runtime.index("function WGL_RouteFinalizeJob takes")
        ]
        self.assertIn(
            "set frontierCount = WGL_PathFrontierPlan("
            "continuationX, continuationY, continuationDirX, "
            "continuationDirY, remainingRouteDistance, nodeLimit)",
            stage2,
        )
        self.assertIn(
            "set WGL_ROUTE_CONTINUATION_MODE = 2",
            stage2,
        )
        self.assertIn(
            "call WGL_RouteContinueFrontier(",
            stage2,
        )
        self.assertIn(
            "set edgeLegs = WGL_RouteAppendEdgeContinuation("
            "continuationX, continuationY, continuationAngle, "
            "remainingRouteDistance)",
            stage2,
        )
        self.assertNotIn("if WGL_PLAN_CLICK_BLOCKED then", stage2)
        self.assertIn("set WGL_ROUTE_CONTINUATION_MODE = 4", stage2)

        break_tree = runtime[
            runtime.index("function WGL_BreakTreesOnPath takes"):
            runtime.index("function WGL_CancelChargeRuntimeWatchdog takes")
        ]
        self.assertIn("call SetRect(WGL_BREAK_TREE_AREA,", break_tree)
        self.assertNotIn("call DestroyBoolExpr(condition)", break_tree)
        self.assertIn(
            "call GroupEnumUnitsInRange("
            "WGL_CHARGE_CANDIDATE_GROUP, x, y, "
            "LoadReal(WGL_CHARGE_HT, timerId, 49), null)",
            runtime,
        )
        self.assertNotIn(
            "set candidates = CreateGroup()",
            runtime[
                runtime.index("function WGL_ChargeTick takes"):
                runtime.index("function WGL_BeginChargeMove takes")
            ],
        )

    def test_route_facing_uses_first_segment_and_logs_actual_facing(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        finalize = runtime[
            runtime.index("function WGL_RouteFinalizeJob takes"):
            runtime.index("function WGL_RouteJobProcessPhase takes")
        ]
        self.assertIn(
            "local real initialFacingAngle = WGL_PLAN_INITIAL_FACING",
            finalize,
        )
        self.assertIn(
            "set firstWaypointX = WGL_ROUTE_PATH_X[1]",
            finalize,
        )
        self.assertIn(
            "set initialFacingAngle = Atan2(dy, dx)",
            finalize,
        )
        on_charge = runtime[
            runtime.index("function WGL_CompleteChargePlan takes"):
            runtime.index("function WGL_RouteJobDiscard takes")
        ]
        self.assertIn(
            "call BlzSetUnitFacingEx(caster, initialFacingAngle * "
            "bj_RADTODEG)",
            on_charge,
        )
        self.assertNotIn("facingStepCount", on_charge)
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 25, "
            "initialFacingAngle)",
            on_charge,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 26, "
            "initialFacingAngle)",
            on_charge,
        )
        charge_tick = runtime[
            runtime.index("function WGL_ChargeTick takes"):
            runtime.index("function WGL_BeginChargeMove takes")
        ]
        self.assertIn(
            "call BlzSetUnitFacingEx(caster, movementAngle * "
            "bj_RADTODEG)",
            charge_tick,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 25, "
            "afterFacing)",
            charge_tick,
        )
        self.assertIn(
            "event=TURN waypoint=",
            charge_tick,
        )
        self.assertIn(
            "if WGL_ROUTE_DEBUG then\n"
            "            if RAbsBJ(turnDelta) > 0.2617993878 then",
            charge_tick,
        )
        self.assertIn(
            "waypointIndex != LoadInteger(WGL_CHARGE_HT, "
            "timerId, 27)",
            charge_tick,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 27, -1)",
            on_charge,
        )
        self.assertIn(
            '" move=" + R2S(movementAngle)',
            charge_tick,
        )
        self.assertIn(
            '" before=" + R2S(beforeFacing)',
            charge_tick,
        )
        self.assertIn(
            '" after=" + R2S(afterFacing)',
            charge_tick,
        )
        self.assertIn(
            '" turn=" + R2S(turnDelta)',
            charge_tick,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 26, "
            "movementAngle)",
            charge_tick,
        )
        afterimage = runtime[
            runtime.index("function WGL_CreateAfterimage takes"):
            runtime.index("function WGL_UsesAlternateAnimations takes")
        ]
        self.assertIn(
            "call BlzSetUnitFacingEx(trailUnit, facing * "
            "bj_RADTODEG)",
            afterimage,
        )
        stop_log = runtime[
            runtime.index("function WGL_LogRouteStop takes"):
            runtime.index("function WGL_RouteResetPath takes")
        ]
        self.assertIn(
            '" facing=" + R2S(LoadReal(WGL_CHARGE_HT, timerId, 25))',
            stop_log,
        )

    def test_route_charge_freezes_native_turn_and_commits_facing_immediately(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")

        on_charge_point = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnChargeOrder takes")
        ]
        cast_setup = (
            "call SaveTimerHandle(WGL_CASTER_HT, unitId, 0, t)",
            "call PauseUnit(caster, true)",
            "call SaveInteger(WGL_CHARGE_HT, timerId, 44, 1)",
            "call SetUnitPathing(caster, false)",
            "call SetUnitAcquireRange(caster, 0.0)",
            "call WGL_RouteJobEnqueue(t)",
        )
        positions = [
            on_charge_point.index(token)
            for token in cast_setup
        ]
        self.assertEqual(positions, sorted(positions))

        release = runtime[
            runtime.index("function WGL_ReleaseChargeUnit takes"):
            runtime.index("function WGL_FinishCharge takes")
        ]
        self.assertIn("call PauseUnit(caster, false)", release)
        self.assertIn("call SetUnitPathing(caster, true)", release)
        self.assertIn("call SetUnitAcquireRange(caster, originalAcquireRange)", release)
        discard = runtime[
            runtime.index("function WGL_RouteJobDiscard takes"):
            runtime.index("function WGL_RouteJobActivate takes")
        ]
        self.assertIn("call WGL_ReleaseChargeUnit(job)", discard)
        watchdog = runtime[
            runtime.index("function WGL_ChargePlanWatchdog takes"):
            runtime.index("function WGL_RouteJobActivate takes")
        ]
        self.assertIn(
            "call WGL_CompleteChargePlan(chargeTimer)",
            watchdog,
        )
        complete = runtime[
            runtime.index("function WGL_CompleteChargePlan takes"):
            runtime.index("function WGL_RouteJobDiscard takes")
        ]

        self.assertIn(
            "call BlzSetUnitFacingEx(caster, initialFacingAngle * "
            "bj_RADTODEG)",
            complete,
        )
        self.assertNotIn("WGL_ChargeFacingDelta", runtime)
        self.assertNotIn("WGL_BeginChargeTick", runtime)
        for token in (
            "leadIn",
            "facingStepCount",
            "facingStepInterval",
            "WGL_CHARGE_HT, timerId, 35",
            "WGL_CHARGE_HT, timerId, 36",
            "WGL_CHARGE_HT, timerId, 37",
            "WGL_CHARGE_HT, timerId, 38",
            "WGL_CHARGE_HT, timerId, 39",
        ):
            self.assertNotIn(token, complete)
        self.assertLess(
            complete.index(
                "call WGL_IssueChargeInternalStop(caster)"
            ),
            complete.index(
                "call WGL_BeginChargeMove(caster, timerId)"
            ),
        )

    def test_blocked_target_uses_fixed_same_layer_goal(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertNotIn("WGL_B2_", runtime_globals)
        self.assertNotIn("WGL_PathPlanNearbyTarget", runtime)
        self.assertNotIn("WGL_AStarBeginFrontier", runtime)
        self.assertIn(
            "if WGL_ASTAR_TARGET_BLOCKED or not WGL_PathCellPassable("
            "goalGridX, goalGridY) then",
            runtime,
        )
        self.assertIn(
            "if not WGL_AStarSelectSnappedGoal("
            "WGL_ASTAR_CLICK_X, WGL_ASTAR_CLICK_Y, snapRadius) then",
            runtime,
        )
        self.assertIn("set WGL_ASTAR_SNAP_RADIUS = snapRadius", runtime)
        step = runtime[
            runtime.index("function WGL_AStarStepExact takes"):
            runtime.index("function WGL_AStarFinalizeExact takes")
        ]
        self.assertIn("if current == WGL_ASTAR_GOAL_NODE then", step)
        self.assertNotIn("set WGL_ASTAR_GOAL_NODE = current", step)
        self.assertNotIn("set WGL_ASTAR_TARGET_X = I2R(", step)
        stage1 = runtime[
            runtime.index("function WGL_RouteHandleStage1Search takes"):
            runtime.index("function WGL_RouteStage1Done takes")
        ]
        self.assertIn(
            "if result <= 0 and "
            "(failure == 5 or failure == 9) then",
            stage1,
        )
        self.assertNotIn("WGL_AStarBeginExact(", stage1)
        stage2 = runtime[
            runtime.index("function WGL_RouteStage2Start takes"):
            runtime.index("function WGL_RouteFinalizeJob takes")
        ]
        self.assertIn("set WGL_ROUTE_CONTINUATION_MODE = 0", stage2)
        self.assertIn("set WGL_ROUTE_JOB_PHASE = 11", stage2)
        self.assertNotIn("WGL_ROUTE_CONTINUATION_MODE = 6", stage2)
    def test_charge_order_preflights_before_native_cast(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "function WGL_CanBeginCharge takes unit caster, "
            "real targetX, real targetY returns boolean",
            runtime,
        )
        self.assertIn(
            "function WGL_OnChargeOrder takes nothing returns nothing",
            runtime,
        )
        preflight = runtime[
            runtime.index("function WGL_CanBeginCharge takes"):
            runtime.index("function WGL_OnCharge takes")
        ]
        self.assertIn(
            "if terrainMode == WGL_TERRAIN_MODE_THROUGH then",
            preflight,
        )
        self.assertIn(
            "return WGL_RouteSegmentClear(startX, startY, "
            "startX + directionX * WGL_CHARGE_PREFLIGHT_STEP, "
            "startY + directionY * WGL_CHARGE_PREFLIGHT_STEP)",
            preflight,
        )
        self.assertIn(
            "if terrainMode == WGL_TERRAIN_MODE_ROUTE then\n"
            "        return true\n"
            "    endif",
            preflight,
        )
        self.assertNotIn("WGL_PathLocalPlan", preflight)
        self.assertIn('OrderId("wglcharge")', preflight)
        self.assertIn('OrderId("wglsealedcharge")', preflight)
        self.assertNotIn(
            "if fullOrder and not WGL_HasFullWarglaive(caster)",
            preflight,
        )
        self.assertIn("WGL_HasSealedWarglaive(caster)", preflight)
        self.assertIn(
            "set allowed = WGL_CanBeginCharge(caster, targetX, targetY)",
            preflight,
        )
        self.assertIn("if not allowed then", preflight)
        self.assertIn(
            '"附近没有可冲锋路径"',
            preflight,
        )
        self.assertIn(
            "call WGL_IssueChargeInternalStop(caster)",
            preflight,
        )
        self.assertIn(
            "call TriggerRegisterAnyUnitEventBJ(WGL_ORDER_TRIGGER, "
            "EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER)",
            runtime,
        )
        self.assertIn(
            "call TriggerAddAction(WGL_ORDER_TRIGGER, "
            "function WGL_OnChargeOrder)",
            runtime,
        )
        self.assertIn(
            "call TriggerRegisterAnyUnitEventBJ(WGL_ORDER_TRIGGER, "
            "EVENT_PLAYER_UNIT_ISSUED_TARGET_ORDER)",
            runtime,
        )
        self.assertIn(
            "call TriggerRegisterAnyUnitEventBJ("
            "WGL_IMMEDIATE_ORDER_TRIGGER, "
            "EVENT_PLAYER_UNIT_ISSUED_ORDER)",
            runtime,
        )
        self.assertIn(
            "call TriggerAddAction(WGL_IMMEDIATE_ORDER_TRIGGER, "
            "function WGL_OnChargeImmediateOrder)",
            runtime,
        )
        self.assertIn(
            "call TriggerRegisterAnyUnitEventBJ(WGL_CAST_TRIGGER, "
            "EVENT_PLAYER_UNIT_SPELL_EFFECT)",
            runtime,
        )

    def test_canonical_warglaive_module_uses_accepted_charge(self) -> None:
        module = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        globals_text = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("WGL_CHARGE_MAX_DISTANCE = 3000.0", globals_text)
        self.assertIn("WGL_CHARGE_PLANNING_DISTANCE = 1200.0", globals_text)
        self.assertIn("WGL_CHARGE_MIN_DISTANCE = 600.0", globals_text)
        self.assertIn("WGL_CHARGE_BASE_DISTANCE = 200.0", globals_text)
        self.assertIn("WGL_CHARGE_STEP = 20.0", globals_text)
        self.assertIn("WGL_CHARGE_INTERVAL = 0.02", globals_text)
        self.assertIn("WGL_CHARGE_PREFLIGHT_STEP = 50.0", globals_text)
        self.assertIn(
            "WGL_CHARGE_EFFECT_TICK_INTERVAL = 3",
            globals_text,
        )
        self.assertIn("WGL_CHARGE_WALK_TIME_SCALE = 2.0", globals_text)
        self.assertIn("WGL_HUNTING_STEP = 20.0", globals_text)
        self.assertIn("WGL_HUNTING_INTERVAL = 0.02", globals_text)
        self.assertIn(
            "WGL_HUNTING_MIN_TURN_RADIUS = 120.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_MAX_TURN_RADIUS = 160.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_MAX_PATH_LENGTH = 1000.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_PASSTHROUGH_DISTANCE = 20.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_CONTACT_RELEASE_MARGIN = 16.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_FALLBACK_TARGET_RADIUS = 700.0",
            globals_text,
        )
        self.assertIn(
            "real WGL_HUNTING_ROUND_TARGET_RADIUS = 0.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_LANDING_CLEARANCE = 32.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_LANDING_BACKOFF_STEP = 32.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_LANDING_MAX_OFFSET = 96.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_ASTAR_MAX_NODES = 768",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_ASTAR_MAX_ATTEMPTS = 2",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_FALLBACK_MAX_LOCAL_CANDIDATES = 1",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_PIVOT_TICKS = 9",
            globals_text,
        )
        self.assertIn(
            "integer WGL_HUNTING_ROUND_OUTER_CANDIDATES = 0",
            globals_text,
        )
        self.assertIn(
            "boolean WGL_HUNTING_ROUND_OUTER_ONLY = false",
            globals_text,
        )
        self.assertIn(
            "boolean WGL_HUNTING_PATH_NEEDS_PIVOT = false",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_REJECTED_PARENT = -1",
            globals_text,
        )
        self.assertIn(
            "integer WGL_HUNTING_ROUND_CANDIDATES = 0",
            globals_text,
        )
        self.assertIn(
            "integer WGL_HUNTING_ROUND_ASTAR_ATTEMPTS = 0",
            globals_text,
        )
        self.assertIn(
            "real WGL_HUNTING_ROUND_START_TIME = 0.0",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_FOLLOW_TICKS = 25",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_LIFESPAN = 1.80",
            globals_text,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_FADE_POINT = 1.20",
            globals_text,
        )
        self.assertNotIn("WGL_CHARGE_MIN_WALK_TIME", globals_text)
        self.assertNotIn("WGL_CHARGE_CAST_WINDOW", globals_text)
        self.assertNotIn("WGL_CHARGE_MIN_CAST_TIME", globals_text)
        self.assertIn("WGL_TREE_CLEAR_RADIUS = 128.0", globals_text)
        self.assertIn("WGL_STUN_DUMMY_TYPE = 'n100'", globals_text)
        self.assertIn("WGL_CHARGE_STUN_ABILITY = 'A11A'", globals_text)
        self.assertNotIn("WGL_CHARGE_WINDUP", globals_text)
        self.assertNotIn("WGL_CHARGE_RELEASE_WINDOW", globals_text)
        self.assertNotIn("WGL_CHARGE_RELEASE_MARGIN", globals_text)
        self.assertNotIn("WGL_CHARGE_CHANNEL_FALLBACK", globals_text)
        self.assertIn("WGL_CHARGE_COOLDOWN = 16.0", globals_text)
        self.assertIn("WGL_CHARGE_COOLDOWN", module)
        self.assertIn("boolean WGL_PLAN_PATH_EXACT = false", globals_text)
        self.assertIn(
            "set WGL_PLAN_PATH_EXACT = true",
            module,
        )
        self.assertIn(
            "event=BUDGET_EXTEND old=",
            module,
        )
        self.assertIn(
            "WGL_PLAN_PATH_LENGTH <= WGL_CHARGE_MAX_DISTANCE + 0.5",
            module,
        )
        self.assertIn(
            "WGL_PLAN_CLICK_DISTANCE <= WGL_PLAN_CHARGE_DISTANCE + 0.5",
            module,
        )
        self.assertNotIn("WGL_CHARGE_DISPATCH", globals_text)
        self.assertNotIn("WGL_WindupTick", module)
        self.assertNotIn("WGL_CHARGE_WINDUP", module)
        self.assertNotIn("WGL_BeginChargeTick", module)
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
            "function WGL_ShowChargeMoveEffect takes",
            module,
        )
        self.assertIn(
            "function WGL_RemoveChargeMoveEffect takes",
            module,
        )
        self.assertIn(
            "call WGL_ShowChargeMoveEffect(caster, timerId)",
            module,
        )
        self.assertIn(
            "call WGL_RemoveChargeMoveEffect(timerId)",
            module,
        )
        begin_hunting = module[
            module.index("function WGL_BeginHuntingPursuit takes"):
            module.index("function WGL_FinishKnockback takes")
        ]
        self.assertIn(
            "call WGL_RemoveChargeMoveEffect(timerId)",
            begin_hunting,
        )
        finalize = module[
            module.index("function WGL_HuntingBeamFinalize takes"):
            module.index("function WGL_HuntingBeamBegin takes")
        ]
        self.assertIn(
            "call WGL_ShowChargeMoveEffect(caster, timerId)",
            finalize,
        )
        finish_charge = module[
            module.index("function WGL_FinishCharge takes"):
            module.index("function WGL_CancelChargeForUnit takes")
        ]
        self.assertIn(
            "call WGL_RemoveChargeMoveEffect(timerId)",
            finish_charge,
        )
        complete_segment = module[
            module.index("function WGL_HuntingBeamCompleteSegment takes"):
            module.index("function WGL_HuntingBeamExecuteTick takes")
        ]
        self.assertIn(
            "call WGL_RemoveChargeMoveEffect(timerId)",
            complete_segment,
        )
        self.assertIn(
            "call TimerStart(t, WGL_HUNTING_INTERVAL, true, "
            "function WGL_HuntingTick)",
            module,
        )
        self.assertNotIn("CreateSound(", module)
        self.assertIn("WGL_CreateAfterimage", module)
        self.assertNotIn("ImpaleTargetDust.mdl", module)
        self.assertNotIn("WarStompCaster.mdl", module)
        self.assertNotIn("WGL_GetItemOfType", module)
        self.assertNotIn("WGL_TRACE", module)
        self.assertNotIn("WGL_Trace", module)
        self.assertIn("WGL_ORDER_TRIGGER", module)
        self.assertIn("EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER", module)
        on_charge = module[
            module.index("function WGL_CompleteChargePlan takes"):
            module.index("function WGL_RouteJobDiscard takes")
        ]
        expected_order = (
            "call BlzSetUnitFacingEx(caster, initialFacingAngle * "
            "bj_RADTODEG)",
            "call BlzStartUnitAbilityCooldown("
            "caster, abilityId, cooldownDuration)",
            "call SaveInteger(WGL_CHARGE_HT, timerId, 42, "
            "WGL_CHARGE_STATE_CHARGING)",
            "call PauseUnit(caster, false)",
            "call WGL_IssueChargeInternalStop(caster)",
            "call WGL_BeginChargeMove(caster, timerId)",
            "call WGL_PlayChargeCastAnimation(caster)",
            "call TimerStart(t, WGL_CHARGE_INTERVAL, true, "
            "function WGL_ChargeTick)",
        )
        positions = [on_charge.index(token) for token in expected_order]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("leadIn", on_charge)
        self.assertNotIn("WGL_BeginChargeTick", on_charge)
        self.assertNotIn("WGL_ShouldQueueChargeWalk", on_charge)
        self.assertIn(
            'call WGL_RoutePrepareStraightFallback(t, "NO_PATH")',
            on_charge,
        )
        self.assertNotIn(
            'call IssueImmediateOrder(caster, "stop")',
            on_charge,
        )
        self.assertNotIn("call PauseUnit(caster, true)", on_charge)
        self.assertNotIn("call SetUnitPathing(caster, false)", on_charge)
        self.assertNotIn("call SetUnitAcquireRange(caster, 0.0)", on_charge)
        begin = module[
            module.index("function WGL_BeginChargeMove takes"):
            module.index("function WGL_CanBeginCharge takes")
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
            "if WGL_IsRouteMode(terrainMode) then",
            charge_tick,
        )
        self.assertIn(
            "call BlzSetUnitFacingEx(caster, movementAngle * "
            "bj_RADTODEG)",
            charge_tick,
        )
        self.assertIn(
            "if ModuloInteger(step, "
            "WGL_CHARGE_EFFECT_TICK_INTERVAL) == 0 then",
            charge_tick,
        )
        self.assertIn(
            "set scanTargets = ModuloInteger(step - 1, "
            "WGL_CHARGE_EFFECT_TICK_INTERVAL) == 0 or finalStep",
            charge_tick,
        )
        self.assertIn(
            "elseif traveled >= chargeDistance or "
            "blockedByPathing or blockedByTree then",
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
            module.index("function WGL_CancelChargeForUnit takes")
        ]
        release = module[
            module.index("function WGL_ReleaseChargeUnit takes"):
            module.index("function WGL_IsRouteMode takes")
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
            "call WGL_ReleaseChargeUnit(t)",
            finish,
        )
        self.assertIn(
            "call WGL_RestoreChargeStandAnimation(caster)",
            finish,
        )
        self.assertIn("call PauseUnit(caster, false)", release)
        self.assertIn("call SetUnitPathing(caster, true)", release)
        self.assertIn(
            "call SetUnitPosition(caster, GetUnitX(caster), "
            "GetUnitY(caster))",
            release,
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
        order_handler = module[
            module.index("function WGL_OnChargeOrder takes"):
            module.index("function WGL_OnCharge takes")
        ]
        self.assertIn(
            "function WGL_OnChargeImmediateOrder takes nothing "
            "returns nothing",
            order_handler,
        )
        self.assertIn('OrderId("stop")', order_handler)
        self.assertIn('OrderId("holdposition")', order_handler)
        self.assertIn(
            "chargeState == WGL_CHARGE_STATE_CHARGING",
            order_handler,
        )
        self.assertIn(
            "call WGL_IssueChargeInternalStop(caster)",
            order_handler,
        )
        self.assertNotIn("WGL_EnsureChargeCooldown", module)
        self.assertIn("function WGL_GetChargeCooldown takes", module)
        self.assertIn("function WGL_ApplyAgilityFinish takes", module)
        self.assertIn(
            "set chargeDistance = RMinBJ(WGL_CHARGE_MAX_DISTANCE, "
            "RMaxBJ(WGL_CHARGE_MIN_DISTANCE, "
            "WGL_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) "
            "* WGL_CHARGE_AGI_MULT))",
            module,
        )
        self.assertNotIn("local real leadIn ", module)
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
        self.assertNotIn("ThunderClapCaster.wav", module)
        on_charge_point = module[
            module.index("function WGL_OnChargePoint takes"):
            module.index("function WGL_OnChargeOrder takes")
        ]
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 42, "
            "WGL_CHARGE_STATE_CASTING)",
            on_charge_point,
        )
        self.assertNotIn(
            "call BlzStartUnitAbilityCooldown(",
            on_charge_point,
        )
        self.assertIn(
            "call BlzSetUnitFacingEx(caster, initialFacingAngle * "
            "bj_RADTODEG)",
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

    def test_hunting_round_rejects_failed_targets_and_caps_astar(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        choose = runtime[
            runtime.index("function WGL_HuntingChooseTarget takes"):
            runtime.index("function WGL_HuntingSelectTarget takes")
        ]
        begin = runtime[
            runtime.index("function WGL_HuntingBeginPlanningRound takes"):
            runtime.index("function WGL_HuntingSelectTarget takes")
        ]
        select = runtime[
            runtime.index("function WGL_HuntingSelectTarget takes"):
            runtime.index("function WGL_HuntingInstallPath takes")
        ]
        planner = runtime[
            runtime.index("function WGL_HuntingPlanNext takes"):
            runtime.index("function WGL_HuntingCompleteSegment takes")
        ]
        fallback = runtime[
            runtime.index("function WGL_HuntingTryAStarFallback takes"):
            runtime.index("function WGL_HuntingFindPath takes")
        ]
        connection = runtime[
            runtime.index("function WGL_HuntingTryConnectionPath takes"):
            runtime.index("function WGL_HuntingRoundElapsed takes")
        ]

        self.assertIn("WGL_HUNTING_ASTAR_MAX_ATTEMPTS = 2", runtime_globals)
        self.assertIn("WGL_HUNTING_REJECTED_PARENT = -1", runtime_globals)
        self.assertIn("WGL_HUNTING_ROUND_CANDIDATES = 0", runtime_globals)
        self.assertIn("WGL_HUNTING_ROUND_ASTAR_ATTEMPTS = 0", runtime_globals)
        self.assertIn("WGL_HUNTING_FALLBACK_TARGET_RADIUS = 700.0", runtime_globals)
        self.assertIn("WGL_HUNTING_ROUND_TARGET_RADIUS = 0.0", runtime_globals)
        self.assertIn(
            "function WGL_HuntingChooseTarget takes unit caster, "
            "group markedTargets, unit previousTarget, real searchRadius, "
            "boolean preferFarthest returns unit",
            runtime,
        )
        self.assertIn(
            "if WGL_IsHuntingTarget(caster, victim) and not "
            "HaveSavedInteger(WGL_CHARGE_HT, "
            "WGL_HUNTING_REJECTED_PARENT, GetHandleId(victim)) then",
            choose,
        )
        self.assertNotIn("rejectedTargets", choose)
        self.assertNotIn("CreateGroup()", select)
        self.assertNotIn("DestroyGroup(rejected)", select)
        self.assertIn(
            "call FlushChildHashtable("
            "WGL_CHARGE_HT, WGL_HUNTING_REJECTED_PARENT)",
            begin,
        )
        self.assertIn("set WGL_HUNTING_ROUND_CANDIDATES = 0", begin)
        self.assertIn("set WGL_HUNTING_ROUND_ASTAR_ATTEMPTS = 0", begin)
        self.assertIn(
            "set WGL_HUNTING_ROUND_TARGET_RADIUS = "
            "huntingRadius",
            select,
        )
        self.assertIn(
            "WGL_HuntingChooseTarget(caster, markedTargets, previousTarget, "
            "huntingRadius, true)",
            select,
        )
        self.assertIn(
            "set WGL_HUNTING_ROUND_TARGET_RADIUS = "
            "fallbackRadius",
            select,
        )
        self.assertIn(
            "WGL_HuntingChooseTarget(caster, markedTargets, previousTarget, "
            "fallbackRadius, false)",
            select,
        )
        self.assertIn(
            "local real huntingRadius = WGL_HuntingRangeForUnit(caster)",
            select,
        )
        self.assertIn(
            "local real fallbackRadius = "
            "WGL_HuntingFallbackRangeForUnit(caster)",
            select,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, "
            "WGL_HUNTING_REJECTED_PARENT, GetHandleId(target), 1)",
            select,
        )
        self.assertIn(
            "event=HUNTING_TARGET_SKIP reason=NO_PATH candidate=",
            select,
        )
        self.assertIn("attempts=", select)
        self.assertIn("elapsed=", select)
        self.assertIn("radius=", select)
        self.assertIn(
            "if WGL_HUNTING_ROUND_ASTAR_ATTEMPTS >= "
            "WGL_HUNTING_ASTAR_MAX_ATTEMPTS then",
            select,
        )
        self.assertNotIn("exitwhen true", select)
        self.assertIn("return attemptedTarget", select)
        self.assertIn(
            "WGL_HUNTING_ROUND_ROUTE_CANDIDATES >= "
            "WGL_HUNTING_MAX_ROUTE_CANDIDATES",
            planner,
        )
        self.assertIn(
            "WGL_HuntingPlanTick",
            runtime,
        )
        self.assertEqual(
            planner.count("WGL_HuntingSelectTarget("),
            1,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 100, "
            "WGL_HUNTING_STATE_WAITING)",
            planner,
        )
        self.assertIn(
            "call WGL_HuntingBeginPlanningRound(timerId, caster)",
            planner,
        )
        budget_gate = fallback.index(
            "if WGL_HUNTING_ROUND_ASTAR_ATTEMPTS >= "
            "WGL_HUNTING_ASTAR_MAX_ATTEMPTS then"
        )
        astar_begin = fallback.index("call WGL_AStarBeginExact(")
        self.assertLess(budget_gate, astar_begin)
        self.assertIn(
            "set WGL_HUNTING_ROUND_ASTAR_ATTEMPTS = "
            "WGL_HUNTING_ROUND_ASTAR_ATTEMPTS + 1",
            fallback,
        )
        self.assertIn(
            "event=HUNTING_ASTAR_SKIP reason=ROUND_BUDGET candidate=",
            fallback,
        )
        self.assertIn("explored=", fallback)
        self.assertIn("elapsed=", fallback)
        self.assertIn("partial=", fallback)
        self.assertIn("remaining=", fallback)
        self.assertIn(
            "remaining=\" + R2S(RMaxBJ(0.0, "
            "WGL_HUNTING_MAX_PATH_LENGTH - WGL_ROUTE_PATH_LENGTH))",
            fallback,
        )
        self.assertIn("local integer radiusIndex = 0", connection)
        self.assertIn("exitwhen radiusIndex >= 3", connection)
        self.assertIn("set turnRadius = 120.0", connection)
        self.assertIn("set turnRadius = 60.0", connection)
        self.assertIn("set turnRadius = 30.0", connection)
        self.assertNotIn("set turnRadius = turnRadius - 20.0", connection)

    def test_hunting_selects_safe_route_by_coverage_then_length_turns(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        endpoint_clear = runtime[
            runtime.index("function WGL_HuntingEndpointPointClear takes"):
            runtime.index("function WGL_RouteSegmentClear takes")
        ]
        append = runtime[
            runtime.index("function WGL_HuntingAppendPassThrough takes"):
            runtime.index("function WGL_HuntingEvaluateRouteHits takes")
        ]
        evaluate = runtime[
            runtime.index("function WGL_HuntingEvaluateRouteHits takes"):
            runtime.index("function WGL_HuntingPathTurnCount takes")
        ]
        better = runtime[
            runtime.index("function WGL_HuntingRouteIsBetter takes"):
            runtime.index("function WGL_HuntingStoreBestRoute takes")
        ]
        store = runtime[
            runtime.index("function WGL_HuntingStoreBestRoute takes"):
            runtime.index("function WGL_HuntingChooseTarget takes")
        ]
        select = runtime[
            runtime.index("function WGL_HuntingSelectTarget takes"):
            runtime.index("function WGL_HuntingInstallPath takes")
        ]
        planner = runtime[
            runtime.index("function WGL_HuntingPlanNext takes"):
            runtime.index("function WGL_HuntingCompleteSegment takes")
        ]
        tick = runtime[
            runtime.index("function WGL_HuntingTick takes"):
            runtime.index("function WGL_BeginHuntingPursuit takes")
        ]

        self.assertIn("WGL_HUNTING_MAX_ROUTE_CANDIDATES = 3", runtime_globals)
        self.assertIn("WGL_HUNTING_ENDPOINT_CLEARANCE = 96.0", runtime_globals)
        self.assertIn("WGL_HUNTING_ENDPOINT_DIRECTIONS = 8", runtime_globals)
        self.assertIn(
            "WGL_HUNTING_ENDPOINT_SEARCH_DIRECTIONS = 5",
            runtime_globals,
        )
        self.assertIn("WGL_HUNTING_MAX_PATH_LENGTH = 1000.0", runtime_globals)
        self.assertIn("WGL_HUNTING_NEARBY_TARGET_RADIUS = 500.0", runtime_globals)
        self.assertIn("WGL_HUNTING_FALLBACK_TARGET_RADIUS = 700.0", runtime_globals)
        self.assertIn("WGL_HUNTING_BEST_ROUTE_NEW_HITS = 0", runtime_globals)
        self.assertIn("WGL_HUNTING_BEST_ROUTE_TOTAL_HITS = 0", runtime_globals)
        self.assertIn("WGL_HUNTING_BEST_ROUTE_TURN_COUNT = 0", runtime_globals)
        self.assertIn("real array WGL_HUNTING_BEST_PATH_X", runtime_globals)
        self.assertIn("real array WGL_HUNTING_BEST_PATH_Y", runtime_globals)

        self.assertIn(
            "clearance = clearance + WGL_HUNTING_ENDPOINT_CLEARANCE",
            endpoint_clear,
        )
        self.assertIn(
            "exitwhen index >= WGL_HUNTING_ENDPOINT_DIRECTIONS",
            endpoint_clear,
        )
        self.assertIn("WGL_PathingPointClear(sampleX, sampleY)", endpoint_clear)
        self.assertIn("WGL_TreeBlocksPoint(sampleX, sampleY)", endpoint_clear)
        self.assertIn(
            "set candidateDistance = WGL_HUNTING_PASSTHROUGH_DISTANCE + "
            "I2R(distanceIndex) * WGL_HUNTING_ENDPOINT_DISTANCE_STEP",
            append,
        )
        self.assertIn("set candidateAngle = approachAngle + bj_PI * 0.25", append)
        self.assertIn("set candidateAngle = approachAngle - bj_PI * 0.25", append)
        self.assertIn("set candidateAngle = approachAngle + bj_PI * 0.5", append)
        self.assertIn("set candidateAngle = approachAngle - bj_PI * 0.5", append)
        self.assertIn(
            "WGL_HuntingEndpointPointClear(caster, candidateX, candidateY, "
            "treeBreaking)",
            append,
        )
        self.assertIn(
            "WGL_HuntingAppendStraight(targetX, targetY, candidateX, "
            "candidateY, treeBreaking)",
            append,
        )
        self.assertIn(
            "WGL_HUNTING_PATH_LENGTH <= WGL_HUNTING_MAX_PATH_LENGTH + 0.5",
            append,
        )
        self.assertIn("return false", append)

        self.assertIn("WGL_PointSegmentDistanceSquared(", evaluate)
        self.assertIn("WGL_IsHuntingTarget(caster, victim)", evaluate)
        self.assertIn(
            "WGL_HuntingContactRadius(caster, victim, damageRadius)",
            evaluate,
        )
        self.assertIn(
            "alreadyHit == null or not IsUnitInGroup(victim, alreadyHit)",
            evaluate,
        )
        self.assertIn("set totalHits = totalHits + 1", evaluate)
        self.assertIn("set newHits = newHits + 1", evaluate)
        self.assertLess(
            evaluate.index("set totalHits = totalHits + 1"),
            evaluate.index("set newHits = newHits + 1"),
        )
        self.assertNotIn("markedTargets", evaluate)

        self.assertLess(
            better.index("return newHits > WGL_HUNTING_BEST_ROUTE_NEW_HITS"),
            better.index(
                "return totalHits > WGL_HUNTING_BEST_ROUTE_TOTAL_HITS"
            ),
        )
        self.assertLess(
            better.index(
                "return totalHits > WGL_HUNTING_BEST_ROUTE_TOTAL_HITS"
            ),
            better.index("return pathLength < WGL_HUNTING_BEST_PATH_LENGTH"),
        )
        self.assertLess(
            better.index("return pathLength < WGL_HUNTING_BEST_PATH_LENGTH"),
            better.index(
                "return turnCount < WGL_HUNTING_BEST_ROUTE_TURN_COUNT"
            ),
        )
        self.assertIn(
            "WGL_HUNTING_BEST_PATH_COUNT = WGL_HUNTING_PATH_COUNT",
            store,
        )
        self.assertIn(
            "WGL_HUNTING_BEST_PATH_X[index] = WGL_HUNTING_PATH_X[index]",
            store,
        )
        self.assertIn(
            "WGL_HUNTING_MAX_ROUTE_CANDIDATES",
            select,
        )
        self.assertIn(
            "set WGL_HUNTING_ROUND_ROUTE_CANDIDATES = "
            "WGL_HUNTING_ROUND_ROUTE_CANDIDATES + 1",
            select,
        )
        self.assertNotIn("loop", select)
        self.assertLess(
            select.index(
                "WGL_HuntingAppendPassThrough(caster, startX, startY, "
                "targetX, targetY, treeBreaking)"
            ),
            select.index("call WGL_HuntingEvaluateRouteHits("),
        )
        self.assertIn("WGL_HuntingRouteIsBetter(", select)
        self.assertIn("call WGL_HuntingStoreBestRoute(", select)
        self.assertIn(
            "set WGL_HUNTING_PATH_X[index] = "
            "WGL_HUNTING_BEST_PATH_X[index]",
            planner,
        )
        self.assertIn(
            "event=HUNTING_ROUTE_EVALUATE candidate=",
            select,
        )
        self.assertIn("event=HUNTING_ROUTE_SELECT routes=", planner)
        self.assertIn("call WGL_HuntingPlanTick(t)", tick)
        self.assertIn("local group routeEnemies = WGL_HUNTING_ROUND_ENEMIES", evaluate)
        self.assertIn("call GroupAddGroup(routeEnemies, scan)", evaluate)

        self.assertNotIn("WGL_HuntingFindPath", tick)
        self.assertNotIn("WGL_HuntingEvaluateRouteHits", tick)
        self.assertNotIn("WGL_AStar", tick)

    def test_hunting_landing_preselection_uses_unit_clearance(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        point_clear = runtime[
            runtime.index("function WGL_HuntingLandingPointClear takes"):
            runtime.index("function WGL_HuntingLandingCandidateValid takes")
        ]
        candidate = runtime[
            runtime.index("function WGL_HuntingLandingCandidateValid takes"):
            runtime.index("function WGL_TryOptimizeHuntingLanding takes")
        ]
        optimize = runtime[
            runtime.index("function WGL_TryOptimizeHuntingLanding takes"):
            runtime.index("function WGL_RouteSegmentClear takes")
        ]
        setup = runtime[
            runtime.index("function WGL_RouteJobSetup takes"):
            runtime.index("function WGL_RouteFinishSearch takes")
        ]
        charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnChargeOrder takes")
        ]

        self.assertIn("WGL_HUNTING_LANDING_CLEARANCE = 32.0", runtime_globals)
        self.assertIn("WGL_HUNTING_LANDING_BACKOFF_STEP = 32.0", runtime_globals)
        self.assertIn("WGL_HUNTING_LANDING_MAX_OFFSET = 96.0", runtime_globals)
        self.assertIn(
            "function WGL_HuntingLandingPointClear takes unit caster, "
            "real x, real y, boolean ignoreTrees returns boolean",
            runtime,
        )
        self.assertIn("RectContainsCoords(bj_mapInitialPlayableArea, x, y)", point_clear)
        self.assertIn("WGL_PathingPointClear(x, y)", point_clear)
        self.assertIn("WGL_TreeBlocksPoint(x, y)", point_clear)
        self.assertIn("BlzGetUnitCollisionSize(caster)", point_clear)
        self.assertIn(
            "set clearance = clearance + WGL_HUNTING_LANDING_CLEARANCE",
            point_clear,
        )
        self.assertIn("exitwhen index >= 8", point_clear)
        self.assertIn("set angle = I2R(index) * bj_PI * 0.25", point_clear)
        self.assertIn(
            "dx * dx + dy * dy > (maxDistance + 0.5) * "
            "(maxDistance + 0.5)",
            candidate,
        )
        self.assertIn(
            "Atan2(startY - targetY, startX - targetX)",
            optimize,
        )
        self.assertIn(
            "set candidateRadius = candidateRadius + "
            "WGL_HUNTING_LANDING_BACKOFF_STEP",
            optimize,
        )
        self.assertIn(
            "set candidateAngle = backAngle + bj_PI * 0.25",
            optimize,
        )
        self.assertIn(
            "set candidateAngle = backAngle - bj_PI * 0.25",
            optimize,
        )
        self.assertIn(
            "set candidateAngle = backAngle + bj_PI * 0.5",
            optimize,
        )
        self.assertIn(
            "set candidateAngle = backAngle - bj_PI * 0.5",
            optimize,
        )
        self.assertIn(
            "if WGL_AgilityNode(caster, 'T610') and not sealedCharge then",
            charge,
        )
        self.assertNotIn(
            "clickDistance <= originalChargeDistance + 0.5 then",
            charge,
        )
        self.assertIn(
            "if LoadInteger(WGL_CHARGE_HT, timerId, 51) == 1 and "
            "WGL_TryOptimizeHuntingLanding(caster, startX, startY, "
            "planTargetX, planTargetY, planningDistance, treeBreaking or "
            "terrainMode == WGL_TERRAIN_MODE_THROUGH) then",
            setup,
        )
        building_load = setup.index(
            "call WGL_LoadBuildingBlocks(startX, startY, chargeDistance)"
        )
        optimize_call = setup.index("WGL_TryOptimizeHuntingLanding(")
        astar_begin = setup.index("call WGL_AStarBeginExact(")
        self.assertLess(building_load, optimize_call)
        self.assertLess(optimize_call, astar_begin)
        self.assertIn("event=LANDING_OPTIMIZE reason=INSUFFICIENT_CLEARANCE", setup)
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 30, planTargetX)",
            setup,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 31, planTargetY)",
            setup,
        )

    def test_hunting_outer_local_fallback_and_gradual_start_pivot(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        select = runtime[
            runtime.index("function WGL_HuntingSelectTarget takes"):
            runtime.index("function WGL_HuntingInstallPath takes")
        ]
        begin = runtime[
            runtime.index("function WGL_HuntingBeginPlanningRound takes"):
            runtime.index("function WGL_HuntingSelectTarget takes")
        ]
        planner = runtime[
            runtime.index("function WGL_HuntingPlanNext takes"):
            runtime.index("function WGL_HuntingCompleteSegment takes")
        ]
        find_path = runtime[
            runtime.index("function WGL_HuntingFindPath takes"):
            runtime.index("function WGL_PointSegmentDistanceSquared takes")
        ]
        fallback = runtime[
            runtime.index("function WGL_HuntingTryAStarFallback takes"):
            runtime.index("function WGL_HuntingFindPath takes")
        ]
        install = runtime[
            runtime.index("function WGL_HuntingInstallPath takes"):
            runtime.index("function WGL_HuntingShowSegmentMarker takes")
        ]
        pivot = runtime[
            runtime.index("function WGL_HuntingPivotTick takes"):
            runtime.index("function WGL_HuntingTick takes")
        ]
        tick = runtime[
            runtime.index("function WGL_HuntingTick takes"):
            runtime.index("function WGL_BeginHuntingPursuit takes")
        ]

        self.assertIn(
            "WGL_HUNTING_FALLBACK_MAX_LOCAL_CANDIDATES = 1",
            runtime_globals,
        )
        self.assertIn("WGL_HUNTING_PIVOT_TICKS = 9", runtime_globals)
        self.assertIn(
            "integer WGL_HUNTING_ROUND_OUTER_CANDIDATES = 0",
            runtime_globals,
        )
        self.assertIn(
            "boolean WGL_HUNTING_ROUND_OUTER_ONLY = false",
            runtime_globals,
        )
        self.assertIn(
            "boolean WGL_HUNTING_PATH_NEEDS_PIVOT = false",
            runtime_globals,
        )
        self.assertIn(
            "set WGL_HUNTING_ROUND_OUTER_CANDIDATES = 0",
            begin,
        )
        self.assertIn("set WGL_HUNTING_ROUND_OUTER_ONLY = false", begin)
        self.assertIn(
            "if WGL_HUNTING_ROUND_OUTER_ONLY or "
            "WGL_HUNTING_ROUND_ASTAR_ATTEMPTS >= "
            "WGL_HUNTING_ASTAR_MAX_ATTEMPTS then",
            select,
        )
        self.assertIn(
            "WGL_HuntingFindPath(caster, startX, startY, startAngle, "
            "targetX, targetY, treeBreaking, releaseDistance, "
            "not WGL_HUNTING_ROUND_OUTER_ONLY)",
            select,
        )
        self.assertIn(
            "set WGL_HUNTING_ROUND_OUTER_ONLY = true",
            select,
        )
        self.assertIn(
            "WGL_HUNTING_ROUND_OUTER_ONLY and "
            "WGL_HUNTING_ROUND_OUTER_CANDIDATES >= "
            "WGL_HUNTING_FALLBACK_MAX_LOCAL_CANDIDATES) then",
            planner,
        )
        self.assertIn(
            "function WGL_HuntingFindPath takes unit caster, real startX, "
            "real startY, real startAngle, real targetX, real targetY, "
            "boolean treeBreaking, real releaseDistance, "
            "boolean allowAStar returns boolean",
            runtime,
        )
        self.assertIn(
            "if allowAStar and releaseDistance <= 0.0 then",
            find_path,
        )
        self.assertIn(
            "if currentWaypoint == 0 and WGL_ROUTE_PATH_LENGTH <= 0.5 "
            "and waypointCount >= 2 then",
            fallback,
        )
        self.assertIn("set pivotAngle = Atan2(pivotY, pivotX)", fallback)
        self.assertIn(
            "WGL_HuntingTryConnectionPath(currentX, currentY, "
            "pivotAngle,",
            fallback,
        )
        self.assertIn(
            "set WGL_HUNTING_PATH_NEEDS_PIVOT = true",
            fallback,
        )
        self.assertIn(
            "event=HUNTING_ASTAR_PIVOT candidate=",
            fallback,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 90, 1)",
            install,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 91, "
            "LoadReal(WGL_CHARGE_HT, timerId, 26))",
            install,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 92, "
            "WGL_HUNTING_PATH_PIVOT_ANGLE)",
            install,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 94, "
            "WGL_HUNTING_PIVOT_TICKS)",
            install,
        )
        self.assertIn("event=HUNTING_PIVOT angle=", install)
        self.assertIn(
            "set facingAngle = startAngle + delta * I2R(tick) / "
            "I2R(total)",
            pivot,
        )
        self.assertIn(
            "call BlzSetUnitFacingEx(caster, facingAngle * bj_RADTODEG)",
            pivot,
        )
        self.assertNotIn("call SetUnitFacing(caster", pivot)
        self.assertIn(
            "if LoadInteger(WGL_CHARGE_HT, timerId, 90) != 0 then",
            tick,
        )
        self.assertIn(
            "call WGL_HuntingPivotTick(timerId, caster)",
            tick,
        )
        self.assertIn("pivot=\" + WGL_DebugBool(", runtime)

    def test_hunting_sidesteps_before_in_place_pivot(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        starter = runtime[
            runtime.index("function WGL_HuntingTryStartSideStep takes"):
            runtime.index("function WGL_HuntingSideStepTick takes")
        ]
        side_tick = runtime[
            runtime.index("function WGL_HuntingSideStepTick takes"):
            runtime.index("function WGL_HuntingTick takes")
        ]
        tick = runtime[
            runtime.index("function WGL_HuntingTick takes"):
            runtime.index("function WGL_BeginHuntingPursuit takes")
        ]

        self.assertIn("WGL_HUNTING_SIDESTEP_DISTANCE = 64.0", runtime_globals)
        self.assertIn(
            "WGL_HUNTING_SIDESTEP_LONG_DISTANCE = 96.0",
            runtime_globals,
        )
        self.assertIn("WGL_HUNTING_SIDESTEP_TICKS = 6", runtime_globals)
        self.assertIn(
            "set sideAngle = currentAngle + I2R(side) * bj_PI * 0.5",
            starter,
        )
        self.assertIn("set side = preferredSide", starter)
        self.assertIn("set side = -preferredSide", starter)
        self.assertIn("WGL_HuntingSegmentClear(", starter)
        self.assertIn(
            "event=HUNTING_SIDESTEP_START angle=",
            starter,
        )
        self.assertIn(
            "call WGL_HuntingPlanNext(t)",
            side_tick,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 113, 1)",
            side_tick,
        )
        self.assertIn(
            "call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 90)",
            side_tick,
        )
        self.assertNotIn("WGL_DealChargeDamage", side_tick)
        self.assertNotIn("currentAngle + bj_PI", starter)
        self.assertLess(
            tick.index("LoadInteger(WGL_CHARGE_HT, timerId, 105)"),
            tick.index("LoadInteger(WGL_CHARGE_HT, timerId, 90)"),
        )
        self.assertLess(
            tick.index("WGL_HuntingTryStartSideStep(timerId, caster)"),
            tick.index("call WGL_HuntingPivotTick(timerId, caster)"),
        )

    def test_hunting_terminal_relaxation_and_preplanned_continuation(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        relaxed = runtime[
            runtime.index("function WGL_HuntingAppendRelaxedEndpoint takes"):
            runtime.index("function WGL_HuntingEvaluateRouteHits takes")
        ]
        select = runtime[
            runtime.index("function WGL_HuntingSelectTarget takes"):
            runtime.index("function WGL_HuntingInstallPath takes")
        ]
        preplan = runtime[
            runtime.index("function WGL_HuntingSchedulePreplan takes"):
            runtime.index("function WGL_HuntingPlanNext takes")
        ]
        plan_next = runtime[
            runtime.index("function WGL_HuntingPlanNext takes"):
            runtime.index("function WGL_HuntingCompleteSegment takes")
        ]
        complete = runtime[
            runtime.index("function WGL_HuntingCompleteSegment takes"):
            runtime.index("function WGL_HuntingPursuitCollisions takes")
        ]
        charge = runtime[
            runtime.index("function WGL_ChargeTick takes"):
            runtime.index("function WGL_BeginChargeMove takes")
        ]

        self.assertIn(
            "WGL_HUNTING_ENDPOINT_MAX_DISTANCE = 210.0",
            runtime_globals,
        )
        self.assertIn(
            "WGL_HUNTING_PREPLAN_PATH_MARGIN = 10",
            runtime_globals,
        )
        self.assertIn("WGL_HUNTING_STATE_PRECALC = 3", runtime_globals)
        self.assertIn("WGL_HuntingPointClear(candidateX, candidateY, treeBreaking)", relaxed)
        self.assertNotIn("WGL_HuntingEndpointPointClear", relaxed)
        self.assertIn(
            "if WGL_HuntingPointClear(targetX, targetY, treeBreaking) then",
            relaxed,
        )
        self.assertIn(
            "local boolean finalPursuit = LoadInteger("
            "WGL_CHARGE_HT, timerId, 133) >= "
            "WGL_HuntingRequiredPursuits(caster)",
            select,
        )
        self.assertIn(
            "WGL_HuntingAppendRelaxedEndpoint(caster, startX, startY, "
            "targetX, targetY, treeBreaking)",
            select,
        )
        self.assertIn("set stopAfterRoute = true", select)
        self.assertIn("WGL_HuntingStoreFallbackRoute(", select)
        self.assertIn(
            "if target == null and WGL_HUNTING_FALLBACK_TARGET != null then",
            plan_next,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 114, 1)",
            plan_next,
        )
        self.assertIn(
            "call WGL_HuntingSchedulePreplan(t)",
            runtime,
        )
        self.assertIn(
            "SaveReal(WGL_CHARGE_HT, timerId, 5000 + index",
            preplan,
        )
        self.assertIn("event=HUNTING_PREPLAN_SCHEDULE", preplan)
        self.assertIn("event=HUNTING_PREPLAN_READY", preplan)
        self.assertIn("preplanned=1", preplan)
        self.assertIn(
            "stopAfterSegment = LoadInteger(WGL_CHARGE_HT, timerId, 114) != 0",
            complete,
        )
        self.assertIn(
            "if WGL_HuntingActivatePrepared(t) then",
            complete,
        )
        self.assertIn(
            "not blockedByTree and not blockedByPathing and "
            "(waypointIndex >= waypointCount or movedDistance >= "
            "chargeDistance - 0.001) and WGL_BeginHuntingPursuit(t)",
            charge,
        )
        self.assertIn(
            "not blockedByPathing and not blockedByTree and "
            "traveled >= chargeDistance and WGL_BeginHuntingPursuit(t)",
            charge,
        )

    def test_hunting_beam_plans_each_pursuit_in_local_circle(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        begin_pursuit = runtime[
            runtime.index("function WGL_BeginHuntingPursuit takes"):
            runtime.index("function WGL_FinishKnockback takes")
        ]
        tick = runtime[
            runtime.index("function WGL_HuntingTick takes"):
            runtime.index("function WGL_BeginHuntingPursuit takes")
        ]
        begin_beam = runtime[
            runtime.index("function WGL_HuntingBeamBegin takes"):
            runtime.index("function WGL_HuntingBeamCompleteSegment takes")
        ]
        generate = runtime[
            runtime.index("function WGL_HuntingBeamGenerateChildren takes"):
            runtime.index("function WGL_HuntingBeamPrepare takes")
        ]
        commit = runtime[
            runtime.index("function WGL_HuntingBeamCommitChildren takes"):
            runtime.index("function WGL_HuntingBeamGenerateChildren takes")
        ]
        finalize = runtime[
            runtime.index("function WGL_HuntingBeamFinalize takes"):
            runtime.index("function WGL_HuntingBeamBegin takes")
        ]
        execute = runtime[
            runtime.index("function WGL_HuntingBeamExecuteTick takes"):
            runtime.index("function WGL_HuntingBeamPlanTick takes")
        ]
        scan_pending = runtime[
            runtime.index("function WGL_HuntingBeamScanPendingCollisions takes"):
            runtime.index("function WGL_HuntingBeamNodeHasHit takes")
        ]
        complete = runtime[
            runtime.index("function WGL_HuntingBeamCompleteSegment takes"):
            runtime.index("function WGL_HuntingBeamExecuteTick takes")
        ]
        plan_tick = runtime[
            runtime.index("function WGL_HuntingBeamPlanTick takes"):
            runtime.index("function WGL_HuntingBeamTick takes")
        ]
        prepare = runtime[
            runtime.index("function WGL_HuntingBeamPrepare takes"):
            runtime.index("function WGL_HuntingBeamPrepareTick takes")
        ]
        prepare_tick = runtime[
            runtime.index("function WGL_HuntingBeamPrepareTick takes"):
            runtime.index("function WGL_HuntingBeamShowPlanMarkers takes")
        ]
        building_scan = runtime[
            runtime.index("function WGL_HuntingBeamBeginBuildingScan takes"):
            runtime.index("function WGL_HuntingBeamBeginTreeScan takes")
        ]
        tree_scan = runtime[
            runtime.index("function WGL_HuntingBeamBeginTreeScan takes"):
            runtime.index("function WGL_HuntingBeamBeginGrid takes")
        ]
        grid_load = runtime[
            runtime.index("function WGL_HuntingBeamLoadGridSlice takes"):
            runtime.index("function WGL_HuntingBeamSegmentClear takes")
        ]
        segment_clear = runtime[
            runtime.index("function WGL_HuntingBeamSegmentClear takes"):
            runtime.index("function WGL_HuntingBeamAddEnemy takes")
        ]
        parent_hits = runtime[
            runtime.index("function WGL_HuntingBeamLoadParentHits takes"):
            runtime.index("function WGL_HuntingBeamGridPointClear takes")
        ]
        commit_queue = runtime[
            runtime.index("function WGL_HuntingBeamCommitHeapSiftDown takes"):
            runtime.index("function WGL_HuntingBeamRemoveChild takes")
        ]
        tree_callback = runtime[
            runtime.index("function WGL_TreeBlockCallback takes"):
            runtime.index("function WGL_LoadTreeBlocks takes")
        ]

        self.assertIn(
            "real WGL_HUNTING_BEAM_PATH_BUDGET = 1500.0",
            runtime_globals,
        )
        self.assertIn(
            "real WGL_HUNTING_BEAM_STEP = 128.0",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_WIDTH = 32",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_NODE_HIT_SLOTS = 16",
            runtime_globals,
        )
        self.assertIn(
            "boolean array WGL_HUNTING_BEAM_NODE_HIT",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_DIRECTIONS = 5",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_INITIAL_DIRECTIONS = 32",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_GUIDE_DIRECTIONS = 1",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_CHILD_CAPACITY = 192",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_PARENTS_PER_TICK = 20",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_DIRECTIONS_PER_TICK = 96",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_COMMITS_PER_TICK = 32",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_BUILDINGS_PER_TICK = 2",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_GRID_CELLS_PER_TICK = 96",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_GRID_CACHE_READS_PER_TICK = 512",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_TERRAIN_CACHE_MAX_ENTRIES = 32768",
            runtime_globals,
        )
        self.assertIn(
            "hashtable WGL_HUNTING_TERRAIN_CACHE_HT = null",
            runtime_globals,
        )
        self.assertIn(
            "set WGL_HUNTING_TERRAIN_CACHE_HT = InitHashtable()",
            runtime,
        )
        self.assertIn(
            "real WGL_HUNTING_BEAM_TREE_TILE_SIZE = 1024.0",
            runtime_globals,
        )
        self.assertIn(
            "real WGL_HUNTING_BEAM_CLEARANCE = 0.0",
            runtime_globals,
        )
        self.assertIn(
            "integer array WGL_HUNTING_BEAM_CHILD_NEW_HIT_COUNT",
            runtime_globals,
        )
        self.assertIn(
            "integer array WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX",
            runtime_globals,
        )
        self.assertIn(
            "boolean array WGL_HUNTING_BEAM_PARENT_HIT",
            runtime_globals,
        )
        self.assertIn(
            "integer array WGL_HUNTING_BEAM_COMMIT_QUEUE",
            runtime_globals,
        )
        self.assertIn("set WGL_HUNTING_BEAM_CLEARANCE = "
                      "clearance + WGL_HUNTING_CONTACT_PADDING", prepare)
        self.assertNotIn("WGL_LoadBuildingBlocks(", prepare)
        self.assertNotIn("WGL_LoadTreeBlocks(", prepare)
        self.assertNotIn("WGL_HuntingBeamCollectEnemies(", prepare)
        self.assertIn("set WGL_HUNTING_BEAM_PREPARE_STAGE = 1", prepare)
        self.assertIn(
            "WGL_HuntingBeamBeginBuildingScan(",
            prepare_tick,
        )
        self.assertIn("WGL_HuntingBeamLoadBuildingSlice()", prepare_tick)
        self.assertIn("WGL_HuntingBeamBeginTreeScan(", prepare_tick)
        self.assertIn("WGL_HuntingBeamLoadTreeSlice()", prepare_tick)
        self.assertIn("call WGL_HuntingBeamCollectEnemies(", prepare_tick)
        self.assertIn("call WGL_HuntingBeamBeginGrid(", prepare_tick)
        self.assertIn(
            "if WGL_HUNTING_BEAM_ENEMY_COUNT <= 0 then",
            prepare_tick,
        )
        self.assertIn(
            "call WGL_HuntingBeamFinishPrepare(timerId, radius)",
            prepare_tick,
        )
        self.assertIn(
            "call GroupEnumUnitsInRect("
            "WGL_HUNTING_BEAM_BUILDING_GROUP, area, condition)",
            building_scan,
        )
        self.assertNotIn("ForGroup(", building_scan)
        self.assertIn(
            "set structure = FirstOfGroup("
            "WGL_HUNTING_BEAM_BUILDING_GROUP)",
            building_scan,
        )
        self.assertIn(
            "processed >= WGL_HUNTING_BEAM_BUILDINGS_PER_TICK",
            building_scan,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_TREE_CURSOR_X + "
            "WGL_HUNTING_BEAM_TREE_TILE_SIZE",
            tree_scan,
        )
        self.assertIn(
            "EnumDestructablesInRect(area, "
            "WGL_HUNTING_BEAM_TREE_FILTER, "
            "function WGL_TreeBlockCallback)",
            tree_scan,
        )
        self.assertIn(
            "visited >= "
            "WGL_HUNTING_BEAM_GRID_CACHE_READS_PER_TICK",
            grid_load,
        )
        self.assertIn(
            "cacheMisses >= "
            "WGL_HUNTING_BEAM_GRID_CELLS_PER_TICK",
            grid_load,
        )
        self.assertIn(
            "HaveSavedInteger(WGL_HUNTING_TERRAIN_CACHE_HT, "
            "0, cacheKey)",
            grid_load,
        )
        self.assertIn(
            "LoadInteger(WGL_HUNTING_TERRAIN_CACHE_HT, "
            "0, cacheKey)",
            grid_load,
        )
        self.assertIn(
            "set terrainClear = WGL_TerrainPointClear(x, y)",
            grid_load,
        )
        self.assertIn(
            "SaveInteger(WGL_HUNTING_TERRAIN_CACHE_HT, "
            "0, cacheKey, 1)",
            grid_load,
        )
        self.assertIn(
            "SaveInteger(WGL_HUNTING_TERRAIN_CACHE_HT, "
            "0, cacheKey, 0)",
            grid_load,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_GRID_PASSABLE[index] = "
            "terrainClear and not WGL_BuildingPointBlocked(x, y) "
            "and not WGL_TreeBlocksPoint(x, y)",
            grid_load,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_GRID_PASSABLE[beamIndex] = false",
            tree_callback,
        )
        self.assertIn(
            "set clearance = WGL_HUNTING_BEAM_CLEARANCE",
            segment_clear,
        )
        self.assertNotIn("BlzGetUnitCollisionSize(", segment_clear)
        self.assertNotIn("WGL_TreeSegmentClear(", segment_clear)
        self.assertNotIn("WGL_PathingPointClear(", grid_load)
        self.assertNotIn("TimerGetElapsed(", grid_load)
        self.assertIn(
            "set gridReady = false",
            prepare_tick,
        )
        self.assertIn(
            "if buildingReady then",
            prepare_tick,
        )
        self.assertLess(
            prepare_tick.index(
                "set buildingReady = "
                "WGL_HuntingBeamLoadBuildingSlice()"
            ),
            prepare_tick.index(
                "set gridReady = "
                "WGL_HuntingBeamLoadGridSlice()"
            ),
        )
        self.assertIn(
            '" gridHits=" + I2S(WGL_HUNTING_BEAM_GRID_CACHE_HITS)',
            runtime,
        )
        self.assertIn(
            '" gridMisses=" + '
            'I2S(WGL_HUNTING_BEAM_GRID_CACHE_MISSES)',
            runtime,
        )
        self.assertIn(
            '" prepTicks=" + I2S(WGL_HUNTING_BEAM_PREPARE_TICKS)',
            runtime,
        )
        self.assertIn(
            '" maxTreeCb=" + '
            'I2S(WGL_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK)',
            runtime,
        )
        self.assertIn(
            "function WGL_HuntingBeamLogWork takes",
            runtime,
        )
        self.assertIn(
            "event=HUNTING_BEAM_SEARCH_WORK nodes=",
            runtime,
        )
        self.assertIn(
            '" maxDda=" + I2S(WGL_HUNTING_BEAM_MAX_TICK_DDA)',
            runtime,
        )
        self.assertIn(
            '" hops=" + I2S(WGL_HUNTING_BEAM_PARENT_HOPS)',
            runtime,
        )
        self.assertIn(
            "event=HUNTING_BEAM_FINISH_WORK dedup=",
            runtime,
        )
        self.assertIn(
            '" maxHeap=" + '
            'I2S(WGL_HUNTING_BEAM_MAX_TICK_HEAP)',
            runtime,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_GRID_DDA_CHECKS = "
            "WGL_HUNTING_BEAM_GRID_DDA_CHECKS + 1",
            runtime,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_HEAP_COMPARISONS = "
            "WGL_HUNTING_BEAM_HEAP_COMPARISONS + 1",
            runtime,
        )
        self.assertIn(
            "WGL_HuntingBeamEndTickCounters()",
            plan_tick,
        )
        self.assertIn(
            "if WGL_HUNTING_BEAM_FINALIZE_PENDING then",
            plan_tick,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_FINALIZE_PENDING = true",
            plan_tick,
        )
        self.assertIn(
            "function WGL_HuntingBeamGridSegmentClear takes",
            runtime,
        )
        self.assertIn(
            "function WGL_HuntingBeamGridPointClear takes",
            runtime,
        )
        self.assertIn(
            "real WGL_HUNTING_BEAM_TURN_STEP = 0.34906585",
            runtime_globals,
        )
        self.assertIn("if not WGL_HuntingBeamBegin(t) then", begin_pursuit)
        self.assertNotIn("call WGL_HuntingPlanNext(t)", begin_pursuit)
        self.assertIn(
            "local boolean beamPlanner = LoadInteger("
            "WGL_CHARGE_HT, timerId, 150) != 0",
            tick,
        )
        self.assertIn("call WGL_HuntingBeamTick(t)", tick)

        self.assertIn("set centerX = GetUnitX(caster)", begin_beam)
        self.assertIn("set centerY = GetUnitY(caster)", begin_beam)
        self.assertIn(
            "set radius = WGL_HuntingRangeForUnit(caster)",
            begin_beam,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 140, centerX)",
            begin_beam,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 141, centerY)",
            begin_beam,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 142, radius)",
            begin_beam,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 143, "
            "WGL_HUNTING_BEAM_PATH_BUDGET)",
            begin_beam,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 144, 1)",
            begin_beam,
        )
        self.assertNotIn("WGL_HuntingSchedulePreplan", begin_beam)
        self.assertNotIn("WGL_HuntingSelectTarget", begin_beam)

        self.assertIn(
            "if WGL_HUNTING_BEAM_NODE_DEPTH[parent] == 0 then",
            generate,
        )
        self.assertIn(
            "set directionCount = WGL_HUNTING_BEAM_INITIAL_DIRECTIONS",
            generate,
        )
        self.assertIn(
            "set directionCount = directionCount + "
            "WGL_HUNTING_BEAM_GUIDE_DIRECTIONS",
            generate,
        )
        self.assertIn(
            "set guideAngle = Atan2("
            "WGL_HUNTING_BEAM_ENEMY_Y[guideEnemy] - "
            "WGL_HUNTING_BEAM_NODE_Y[parent], "
            "WGL_HUNTING_BEAM_ENEMY_X[guideEnemy] - "
            "WGL_HUNTING_BEAM_NODE_X[parent])",
            generate,
        )
        self.assertIn(
            "call WGL_HuntingBeamLoadParentHits(parent)",
            generate,
        )
        self.assertIn(
            "if not WGL_HUNTING_BEAM_PARENT_HIT[guideCandidate] then",
            generate,
        )
        self.assertIn(
            "if distanceSquared <= contactRadiusSquared and not "
            "WGL_HUNTING_BEAM_PARENT_HIT[enemyIndex] then",
            generate,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_TEMP_HIT_INDEX[newHits] = "
            "enemyIndex",
            generate,
        )
        self.assertIn(
            "enemyX + enemyRadius >= segmentMinX and "
            "enemyX - enemyRadius <= segmentMaxX",
            generate,
        )
        self.assertIn(
            "call WGL_HuntingBeamSetChildNewHits(child, newHits)",
            generate,
        )
        self.assertIn(
            "call WGL_HuntingBeamCopyChildNewHits(existing, child)",
            generate,
        )
        self.assertIn(
            "set nextAngle = 2.0 * bj_PI * I2R(directionIndex) / "
            "I2R(directionCount)",
            generate,
        )
        self.assertIn("exitwhen directionIndex >= directionCount", generate)
        self.assertIn(
            "set directionIndex = "
            "WGL_HUNTING_BEAM_DIRECTION_CURSOR",
            generate,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_DIRECTION_CURSOR = directionIndex",
            generate,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_COMMIT_ACTIVE = true",
            generate,
        )
        self.assertIn(
            "call WGL_HuntingBeamBuildCommitQueue()",
            generate,
        )
        self.assertIn(
            "if not WGL_HUNTING_BEAM_COMMIT_QUEUE_READY then",
            generate,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_COMMIT_ACTIVE = true",
            generate,
        )
        self.assertIn(
            "if WGL_HUNTING_BEAM_COMMIT_ACTIVE then",
            generate,
        )
        self.assertIn(
            "set parentEnd = parentIndex + "
            "WGL_HUNTING_BEAM_PARENTS_PER_TICK",
            generate,
        )
        self.assertIn(
            "if WGL_HUNTING_BEAM_PARENT_CURSOR < "
            "WGL_HUNTING_BEAM_COUNT then",
            generate,
        )
        self.assertIn(
            "processedDirections >= "
            "WGL_HUNTING_BEAM_DIRECTIONS_PER_TICK",
            generate,
        )
        self.assertIn(
            "set directionDelta = I2R(directionIndex - 2) * "
            "WGL_HUNTING_BEAM_TURN_STEP",
            generate,
        )
        self.assertIn(
            "set nextLength = WGL_HUNTING_BEAM_NODE_LENGTH[parent] + "
            "moveLength",
            generate,
        )
        self.assertIn(
            "set moveLength = RMinBJ(WGL_HUNTING_BEAM_STEP, "
            "budget - WGL_HUNTING_BEAM_NODE_LENGTH[parent])",
            generate,
        )
        self.assertIn(
            "set circleDistance = -rayProjection + "
            "SquareRoot(discriminant)",
            generate,
        )
        self.assertIn(
            "if circleDistance < moveLength then",
            generate,
        )
        self.assertIn("set moveLength = circleDistance", generate)
        self.assertIn(
            "nextLength <= budget + 0.001 and "
            "dx * dx + dy * dy <= radiusSquared + 0.01",
            generate,
        )
        self.assertIn("WGL_HuntingBeamSegmentClear(", generate)
        self.assertIn("WGL_PointSegmentDistanceSquared(", generate)
        self.assertIn(
            "not WGL_HUNTING_BEAM_PARENT_HIT[enemyIndex]",
            generate,
        )
        self.assertNotIn("WGL_HuntingBeamSelectBestChild(0)", commit)
        self.assertNotIn("WGL_HuntingBeamNodeHasHit(", commit)
        self.assertNotIn("WGL_PointSegmentDistanceSquared(", commit)
        self.assertIn(
            "set child = WGL_HUNTING_BEAM_COMMIT_QUEUE[kept]",
            commit,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[child]",
            commit,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[newHitOffset + "
            "newHitIndex]",
            commit,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_NODE_HIT[nodeHitBase + hitSlot] = "
            "WGL_HUNTING_BEAM_NODE_HIT[parentHitBase + hitSlot]",
            commit,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_NODE_HIT[nodeHitBase + enemyIndex] = true",
            commit,
        )
        self.assertEqual(
            commit.count("set kept = kept + 1"),
            1,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_PARENT_HIT[enemyIndex] = hit",
            parent_hits,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_NODE_HIT[nodeBase + enemyIndex]",
            parent_hits,
        )
        self.assertIn(
            "return WGL_HUNTING_BEAM_NODE_HIT[node * "
            "WGL_HUNTING_BEAM_NODE_HIT_SLOTS + enemyIndex]",
            runtime,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_PARENT_HIT_NODE == node",
            parent_hits,
        )
        self.assertIn(
            "WGL_HuntingBeamCommitHeapSiftDown(",
            commit_queue,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_COMMIT_QUEUE[remaining - 1] = "
            "WGL_HUNTING_BEAM_COMMIT_HEAP[0]",
            commit_queue,
        )
        self.assertIn(
            "processed >= WGL_HUNTING_BEAM_COMMITS_PER_TICK",
            commit,
        )
        self.assertNotIn("TimerGetElapsed(", commit)
        self.assertIn("WGL_HuntingBeamChildIsBetter(", generate)
        self.assertIn(
            "WGL_HuntingBeamRouteIsBetter("
            "WGL_HUNTING_BEAM_NODE_HITS[node], "
            "WGL_HUNTING_BEAM_NODE_LENGTH[node], "
            "WGL_HUNTING_BEAM_NODE_TURN[node], "
            "WGL_HUNTING_BEAM_NODE_ACUTE[node])",
            commit,
        )
        self.assertNotIn("WGL_HuntingSchedulePreplan", execute)
        self.assertNotIn("WGL_AStar", execute)

        self.assertIn(
            "if node < 0 or WGL_HUNTING_BEAM_BEST_HITS <= 0 then",
            finalize,
        )
        self.assertIn(
            "set node = WGL_HUNTING_BEAM_NODE_PARENT[node]",
            finalize,
        )
        self.assertIn(
            "local group segmentHits = LoadGroupHandle("
            "WGL_CHARGE_HT, timerId, 78)",
            finalize,
        )
        self.assertIn(
            "set segmentHits = CreateGroup()",
            finalize,
        )
        self.assertIn(
            "call SaveGroupHandle(WGL_CHARGE_HT, timerId, 78, "
            "segmentHits)",
            finalize,
        )
        self.assertIn(
            "call WGL_HuntingBeamShowPlanMarkers("
            "caster, completed + 1, pathCount)",
            finalize,
        )
        self.assertIn("call WGL_HuntingInstallPath(timerId)", finalize)
        self.assertIn(
            "set smoothedLength = WGL_HuntingBeamShortcutPath("
            "caster, WGL_AgilityNode(caster, 'T616'))",
            finalize,
        )
        self.assertIn(
            "call BlzSetUnitFacingEx(caster, firstAngle * bj_RADTODEG)",
            finalize,
        )
        self.assertIn("call WGL_PlayChargeCastAnimation(caster)", finalize)
        self.assertIn("call WGL_HuntingBeamRelease(timerId)", finalize)
        self.assertIn(
            "call WGL_HuntingBeamScanPendingCollisions(timerId, caster, "
            "nextX, nextY, damage, damageRadius, hitGroup, segmentHits)",
            execute,
        )
        self.assertIn(
            "if WGL_HUNTING_BEAM_PREPARE_STAGE < 8 then",
            plan_tick,
        )
        self.assertIn(
            "call WGL_HuntingBeamPrepareTick(timerId, caster)",
            plan_tick,
        )
        self.assertIn(
            "call WGL_HuntingPursuitCollisions(timerId, caster, "
            "startX, startY, endX, endY, damage, damageRadius, "
            "uniqueHits, segmentHits, null, true)",
            scan_pending,
        )
        self.assertIn(
            "call WGL_HuntingUpdateSegmentMarkers(timerId, caster)",
            execute,
        )
        self.assertIn(
            "call WGL_HuntingUpdateFacing(caster, movementAngle)",
            execute,
        )
        self.assertIn(
            "if not WGL_HuntingBeamCompleteSegment(t) then",
            execute,
        )
        self.assertIn(
            "dx * dx + dy * dy > radius * radius + 4.0",
            execute,
        )
        self.assertIn(
            "event=HUNTING_BEAM_STOP reason=CIRCLE_EDGE pursuit=",
            execute,
        )
        self.assertIn(
            "event=HUNTING_BEAM_RESYNC reason=ROOT_START pursuit=",
            execute,
        )
        self.assertIn("call SetUnitX(caster, rootX)", execute)
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 63, 1)",
            execute,
        )
        self.assertIn(
            "event=HUNTING_BEAM_STOP reason=PATH_BLOCKED pursuit=",
            execute,
        )
        self.assertIn(
            "if WGL_HuntingBeamGenerateChildren("
            "timerId, caster, WGL_AgilityNode(caster, 'T616')) then",
            plan_tick,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_STEP_INDEX = "
            "WGL_HUNTING_BEAM_STEP_INDEX + 1",
            plan_tick,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_ENEMY_COUNT <= 0",
            plan_tick,
        )
        self.assertIn(
            "WGL_HUNTING_BEAM_BEST_HITS >= "
            "WGL_HUNTING_BEAM_ENEMY_COUNT",
            plan_tick,
        )
        self.assertIn("call GroupClear(segmentHits)", complete)
        self.assertIn(
            'event=HUNTING_BEAM_COMPLETE pursuit=" + '
            'I2S(completed) + " hits=" + I2S(actualHits) + '
            '" planned=" + I2S(plannedHits)',
            complete,
        )
        self.assertIn("return WGL_HuntingBeamBegin(t)", complete)

    def test_hunting_beam_scores_hits_then_length_turns_and_acute_turns(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")

        has_hit = runtime[
            runtime.index("function WGL_HuntingBeamNodeHasHit takes"):
            runtime.index("function WGL_HuntingBeamSegmentClear takes")
        ]
        child_better = runtime[
            runtime.index("function WGL_HuntingBeamChildIsBetter takes"):
            runtime.index("function WGL_HuntingBeamRouteIsBetter takes")
        ]
        route_better = runtime[
            runtime.index("function WGL_HuntingBeamRouteIsBetter takes"):
            runtime.index("function WGL_HuntingBeamAppendChild takes")
        ]
        execute = runtime[
            runtime.index("function WGL_HuntingBeamExecuteTick takes"):
            runtime.index("function WGL_HuntingBeamPlanTick takes")
        ]
        scan_pending = runtime[
            runtime.index("function WGL_HuntingBeamScanPendingCollisions takes"):
            runtime.index("function WGL_HuntingBeamNodeHasHit takes")
        ]

        self.assertIn(
            "HaveSavedInteger(WGL_CHARGE_HT, "
            "WGL_HUNTING_BEAM_HIT_PARENT_BASE - enemyIndex, current)",
            has_hit,
        )
        self.assertIn(
            "set current = WGL_HUNTING_BEAM_NODE_PARENT[current]",
            has_hit,
        )
        self.assertLess(
            child_better.index(
                "return WGL_HUNTING_BEAM_CHILD_HITS[candidate] > "
                "WGL_HUNTING_BEAM_CHILD_HITS[existing]"
            ),
            child_better.index(
                "return WGL_HUNTING_BEAM_CHILD_LENGTH[candidate] < "
                "WGL_HUNTING_BEAM_CHILD_LENGTH[existing]"
            ),
        )
        self.assertLess(
            child_better.index(
                "return WGL_HUNTING_BEAM_CHILD_LENGTH[candidate] < "
                "WGL_HUNTING_BEAM_CHILD_LENGTH[existing]"
            ),
            child_better.index(
                "return WGL_HUNTING_BEAM_CHILD_TURN[candidate] < "
                "WGL_HUNTING_BEAM_CHILD_TURN[existing]"
            ),
        )
        self.assertLess(
            child_better.index(
                "return WGL_HUNTING_BEAM_CHILD_TURN[candidate] < "
                "WGL_HUNTING_BEAM_CHILD_TURN[existing]"
            ),
            child_better.index(
                "return WGL_HUNTING_BEAM_CHILD_ACUTE[candidate] < "
                "WGL_HUNTING_BEAM_CHILD_ACUTE[existing]"
            ),
        )
        self.assertLess(
            route_better.index(
                "return hits > WGL_HUNTING_BEAM_BEST_HITS"
            ),
            route_better.index(
                "return length < WGL_HUNTING_BEAM_BEST_LENGTH"
            ),
        )
        self.assertLess(
            route_better.index(
                "return length < WGL_HUNTING_BEAM_BEST_LENGTH"
            ),
            route_better.index(
                "return turnTotal < WGL_HUNTING_BEAM_BEST_TURN"
            ),
        )
        self.assertLess(
            route_better.index(
                "return turnTotal < WGL_HUNTING_BEAM_BEST_TURN"
            ),
            route_better.index(
                "return acuteTurns < WGL_HUNTING_BEAM_BEST_ACUTE"
            ),
        )
        self.assertIn(
            "WGL_HuntingPursuitCollisions("
            "timerId, caster, startX, startY, endX, endY, "
            "damage, damageRadius, uniqueHits, segmentHits, null, true)",
            scan_pending,
        )
        self.assertIn("dx = nextX - centerX", execute)
        self.assertIn("dy = nextY - centerY", execute)
        self.assertIn(
            "dx * dx + dy * dy > radius * radius + 4.0",
            execute,
        )

    def test_hunting_hit_set_is_scoped_to_one_pursuit(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        finish = runtime[
            runtime.index("function WGL_FinishCharge takes"):
            runtime.index("function WGL_CancelChargeForUnit takes")
        ]
        begin = runtime[
            runtime.index("function WGL_BeginHuntingPursuit takes"):
            runtime.index("function WGL_FinishKnockback takes")
        ]
        collisions = runtime[
            runtime.index("function WGL_HuntingPursuitCollisions takes"):
            runtime.index("function WGL_HuntingBeamNodeHasHit takes")
        ]
        collect = runtime[
            runtime.index("function WGL_HuntingBeamCollectEnemies takes"):
            runtime.index("function WGL_HuntingBeamChildIsBetter takes")
        ]
        prepare = runtime[
            runtime.index("function WGL_HuntingBeamPrepare takes"):
            runtime.index("function WGL_HuntingBeamFinalize takes")
        ]
        prepare_initializer = runtime[
            runtime.index("function WGL_HuntingBeamPrepare takes"):
            runtime.index("function WGL_HuntingBeamPrepareTick takes")
        ]
        release = runtime[
            runtime.index("function WGL_HuntingBeamRelease takes"):
            runtime.index("function WGL_FinishCharge takes")
        ]
        complete = runtime[
            runtime.index("function WGL_HuntingBeamCompleteSegment takes"):
            runtime.index("function WGL_HuntingBeamExecuteTick takes")
        ]

        self.assertIn("integer WGL_HUNTING_HIT_SET_KEY = 151", runtime_globals)
        self.assertIn(
            "local group huntingUniqueHits = LoadGroupHandle("
            "WGL_CHARGE_HT, timerId, WGL_HUNTING_HIT_SET_KEY)",
            finish,
        )
        self.assertIn("call DestroyGroup(huntingUniqueHits)", finish)
        self.assertIn(
            "call SaveGroupHandle(WGL_CHARGE_HT, timerId, "
            "WGL_HUNTING_HIT_SET_KEY, huntingUniqueHits)",
            begin,
        )
        self.assertIn(
            "and (huntingUniqueHits == null or not IsUnitInGroup("
            "victim, huntingUniqueHits))",
            collisions,
        )
        self.assertIn(
            "call GroupAddUnit(huntingUniqueHits, victim)",
            collisions,
        )
        self.assertIn(
            "local group huntingUniqueHits = LoadGroupHandle("
            "WGL_CHARGE_HT, timerId, WGL_HUNTING_HIT_SET_KEY)",
            complete,
        )
        self.assertIn("call GroupClear(huntingUniqueHits)", complete)
        self.assertIn(
            "if huntingUniqueHits != null and IsUnitInGroup("
            "victim, huntingUniqueHits) then",
            collect,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_EXCLUDED_ENEMIES = "
            "WGL_HUNTING_BEAM_EXCLUDED_ENEMIES + 1",
            collect,
        )
        self.assertIn(
            "exitwhen index >= WGL_HUNTING_BEAM_ENEMY_COUNT",
            release,
        )
        self.assertIn(
            "call FlushChildHashtable(WGL_CHARGE_HT, "
            "WGL_HUNTING_BEAM_HIT_PARENT_BASE - index)",
            release,
        )
        self.assertNotIn(
            "WGL_HUNTING_BEAM_MAX_ENEMIES",
            prepare_initializer,
        )
        self.assertIn(
            'excluded=" + I2S(WGL_HUNTING_BEAM_EXCLUDED_ENEMIES)',
            prepare,
        )

    def test_hunting_beam_smooths_path_and_marks_plan_targets(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        shortcut = runtime[
            runtime.index("function WGL_HuntingBeamShortcutPath takes"):
            runtime.index("function WGL_HuntingBeamFinalize takes")
        ]
        shortcut_hits = runtime[
            runtime.index("function WGL_HuntingBeamShortcutPreservesHits takes"):
            runtime.index("function WGL_HuntingBeamShortcutPath takes")
        ]
        complete = runtime[
            runtime.index("function WGL_HuntingBeamCompleteSegment takes"):
            runtime.index("function WGL_HuntingBeamExecuteTick takes")
        ]
        begin_beam = runtime[
            runtime.index("function WGL_HuntingBeamBegin takes"):
            runtime.index("function WGL_HuntingBeamCompleteSegment takes")
        ]
        facing = runtime[
            runtime.index("function WGL_HuntingUpdateFacing takes"):
            runtime.index("function WGL_EnumFilter takes")
        ]
        plan_markers = runtime[
            runtime.index("function WGL_HuntingBeamShowPlanMarkers takes"):
            runtime.index("function WGL_HuntingBeamShortcutPreservesHits takes")
        ]
        smooth_hits = runtime[
            runtime.index("function WGL_HuntingBeamSmoothKeepsHits takes"):
            runtime.index("function WGL_HuntingBeamSmoothPath takes")
        ]
        smooth_path = runtime[
            runtime.index("function WGL_HuntingBeamSmoothPath takes"):
            runtime.index("function WGL_HuntingBeamLogWork takes")
        ]
        finalize = runtime[
            runtime.index("function WGL_HuntingBeamFinalize takes"):
            runtime.index("function WGL_HuntingBeamBegin takes")
        ]

        self.assertIn(
            "real WGL_HUNTING_PLAN_MARKER_LIFESPAN = 3.0",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_PLANNED_HIT_COUNT_KEY = 153",
            runtime_globals,
        )
        self.assertIn(
            "boolean array WGL_HUNTING_PLAN_MARKER_SEEN",
            runtime_globals,
        )
        self.assertIn(
            "real WGL_HUNTING_BEAM_CORNER_SMOOTH_RADIUS = 48.0",
            runtime_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_BEAM_CORNER_SMOOTH_SAMPLES = 4",
            runtime_globals,
        )
        self.assertIn(
            "WGL_HuntingBeamSegmentClear(caster, "
            "WGL_HUNTING_PATH_X[anchor], WGL_HUNTING_PATH_Y[anchor], "
            "WGL_HUNTING_PATH_X[candidate], WGL_HUNTING_PATH_Y[candidate], "
            "treeBreaking)",
            shortcut,
        )
        self.assertIn(
            "WGL_HuntingBeamShortcutPreservesHits("
            "WGL_HUNTING_BEAM_PATH_NODES[anchor], "
            "WGL_HUNTING_BEAM_PATH_NODES[candidate],",
            shortcut,
        )
        self.assertIn(
            "WGL_HuntingBeamNodeHasHit(endNode, enemyIndex) and "
            "not WGL_HuntingBeamNodeHasHit(startNode, enemyIndex)",
            shortcut_hits,
        )
        self.assertIn(
            "if WGL_HuntingBeamNodeHasHit(lastNode, enemyIndex) then",
            smooth_hits,
        )
        self.assertIn(
            "set distanceSquared = WGL_PointSegmentDistanceSquared(",
            smooth_hits,
        )
        self.assertIn(
            "if not WGL_HuntingBeamSegmentClear(caster, lastX, lastY, "
            "qx, qy, treeBreaking) or outputCount >= capacity then",
            smooth_path,
        )
        self.assertIn(
            "if not WGL_HuntingBeamSmoothKeepsHits(lastNode, "
            "outputCount) then",
            smooth_path,
        )
        self.assertIn(
            "set WGL_HUNTING_BEAM_SMOOTH_FALLBACKS = "
            "WGL_HUNTING_BEAM_SMOOTH_FALLBACKS + 1",
            smooth_path,
        )
        self.assertLess(
            finalize.index(
                "set smoothedLength = WGL_HuntingBeamShortcutPath("
            ),
            finalize.index(
                "set smoothedLength = WGL_HuntingBeamSmoothPath("
            ),
        )
        self.assertLess(
            finalize.index(
                "set smoothedLength = WGL_HuntingBeamSmoothPath("
            ),
            finalize.index("call WGL_HuntingInstallPath(timerId)"),
        )
        self.assertIn(
            "local integer plannedHits = LoadInteger("
            "WGL_CHARGE_HT, timerId, "
            "WGL_HUNTING_PLANNED_HIT_COUNT_KEY)",
            complete,
        )
        self.assertNotIn("retry=", complete)
        self.assertNotIn("WGL_HUNTING_PLAN_TARGET_SET_KEY", runtime)
        self.assertNotIn("WGL_HUNTING_PLAN_ELIGIBLE_COUNT_KEY", runtime)
        self.assertNotIn("WGL_HUNTING_BEAM_MAX_EMPTY_RETRIES", runtime)
        self.assertIn(
            "return WGL_HuntingBeamBegin(t)",
            complete,
        )
        self.assertIn(
            "call WGL_RestoreChargeStandAnimation(caster)",
            begin_beam,
        )
        self.assertIn(
            "if RAbsBJ(facingDelta) <= 0.02 then",
            facing,
        )
        self.assertIn(
            "call BlzSetUnitFacingEx(caster, facingAngle * bj_RADTODEG)",
            facing,
        )
        self.assertIn(
            'call SetTextTagText(marker, I2S(pursuit) + "-" + '
            "I2S(markerOrder), WGL_HUNTING_PLAN_MARKER_SIZE)",
            plan_markers,
        )
        self.assertIn(
            "call SetTextTagColor(marker, 180, 64, 255, 255)",
            plan_markers,
        )
        self.assertIn(
            "call SetTextTagLifespan(marker, "
            "WGL_HUNTING_PLAN_MARKER_LIFESPAN)",
            plan_markers,
        )
        self.assertIn(
            "call SetTextTagVisibility(marker, GetLocalPlayer() == "
            "GetOwningPlayer(caster))",
            plan_markers,
        )
        self.assertIn(
            "set bestProjection = 999999999.0",
            plan_markers,
        )
        self.assertIn(
            "if projection < bestProjection then",
            plan_markers,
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
            self.assertEqual(fields["aord"], "wglcharge")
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
            self.assertIn(
                'call SaveStr(WGL_DUMMY_HT, \'Obla\', 2, '
                '"walk")',
                module,
            )
            self.assertIn(
                'call SaveStr(WGL_DUMMY_HT, \'Hpal\', 2, '
                '"walk")',
                module,
            )
            self.assertIn(
                'call SaveStr(WGL_DUMMY_HT, \'H999\', 2, '
                '"attack")',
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
                self.assertEqual(fields.get("umvt"), "hover")
                self.assertEqual(fields.get("utyp"), "")
                self.assertEqual(fields.get("uubs"), "")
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
