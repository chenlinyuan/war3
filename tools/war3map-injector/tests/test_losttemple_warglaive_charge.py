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

    def test_terrain_mode_command_defaults_to_route2(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("integer WGL_TERRAIN_MODE_STOP = 0", runtime_globals)
        self.assertIn("integer WGL_TERRAIN_MODE_ROUTE1 = 1", runtime_globals)
        self.assertIn("integer WGL_TERRAIN_MODE_THROUGH = 2", runtime_globals)
        self.assertIn("integer WGL_TERRAIN_MODE_ROUTE2 = 3", runtime_globals)
        self.assertIn("integer array WGL_TERRAIN_MODES", runtime_globals)
        self.assertIn(
            "set WGL_TERRAIN_MODES[i] = WGL_TERRAIN_MODE_ROUTE2",
            runtime,
        )
        self.assertIn(
            'TriggerRegisterPlayerChatEvent(t, Player(i), '
            '"wgl terrain", false)',
            runtime,
        )
        self.assertIn('if arg == "stop" then', runtime)
        self.assertIn('elseif arg == "route1" then', runtime)
        self.assertIn("elseif arg == \"route2\" or arg == \"route\" then", runtime)
        self.assertIn('elseif arg == "through" then', runtime)
        self.assertIn(
            "用法：wgl terrain [stop|route1|route2|through]",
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
            "and IsTerrainPathable",
            runtime,
        )

    def test_route_mode_uses_bounded_grid_astar(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "function WGL_PathPlan takes real startX, real startY, "
            "real targetX, real targetY returns integer",
            runtime,
        )
        self.assertIn(
            "function WGL_PathFrontierPlan takes real startX, "
            "real startY, real dirX, real dirY, real budget "
            "returns integer",
            runtime,
        )
        self.assertIn(
            "function WGL_RoutePointClear takes real x, real y "
            "returns boolean",
            runtime,
        )
        self.assertIn("WGL_PATH_CELL_SIZE = 32", runtime_globals)
        self.assertIn("WGL_PATH_BOUND_MARGIN = 8", runtime_globals)
        self.assertIn("WGL_PATH_RETRY_BOUND_MARGIN = 16", runtime_globals)
        self.assertIn("WGL_PATH_MAX_NODES = 512", runtime_globals)
        self.assertIn("WGL_PATH_RETRY_MAX_NODES = 512", runtime_globals)
        self.assertIn("WGL_LOCAL_DIRECTION_COUNT = 11", runtime_globals)
        self.assertIn("WGL_LOCAL_MAX_LEGS = 3", runtime_globals)
        self.assertIn("WGL_LOCAL_STEP = 16.0", runtime_globals)
        self.assertIn("WGL_PATH_HEAP_CAP = 4096", runtime_globals)
        self.assertIn("WGL_PATH_MAX_CELLS = 8000", runtime_globals)
        self.assertNotIn("WGL_ROUTE_CLEARANCE", runtime_globals)
        self.assertIn(
            "return not IsTerrainPathable(x, y, "
            "PATHING_TYPE_WALKABILITY)",
            runtime,
        )
        self.assertNotIn("x + r", runtime)
        self.assertNotIn("x - r", runtime)
        self.assertNotIn("y + r", runtime)
        self.assertNotIn("y - r", runtime)
        self.assertIn(
            "function WGL_PathSimplifyWaypoints takes integer count "
            "returns integer",
            runtime,
        )
        self.assertIn(
            "if WGL_RouteSegmentClear(anchorX, anchorY, "
            "candidateX, candidateY) then",
            runtime,
        )
        path_plan_core = runtime[
            runtime.index("function WGL_PathPlanCore takes"):
            runtime.index("function WGL_PathPlan takes")
        ]
        self.assertIn(
            "if WGL_RouteSegmentClear(startX, startY, "
            "targetX, targetY) then",
            path_plan_core,
        )
        self.assertIn("return 2", path_plan_core)
        self.assertIn("explored >= maxNodes", path_plan_core)
        self.assertIn("count >= maxNodes", path_plan_core)
        self.assertIn("set WGL_PATH_FAILURE = 9", path_plan_core)
        self.assertIn(
            "set passEast = WGL_PathCellPassable(currentX + 1, "
            "currentY)",
            path_plan_core,
        )
        self.assertIn("set passWest = WGL_PathCellPassable(currentX - 1, currentY)", path_plan_core)
        self.assertIn("set passNorth = WGL_PathCellPassable(currentX, currentY + 1)", path_plan_core)
        self.assertIn("set passSouth = WGL_PathCellPassable(currentX, currentY - 1)", path_plan_core)
        self.assertNotIn(
            "WGL_PathCellPassable(currentX + dirX, currentY)",
            path_plan_core,
        )
        self.assertIn(
            "set waypointCount = WGL_PathSimplifyWaypoints("
            "waypointCount)",
            path_plan_core,
        )
        path_plan = runtime[
            runtime.index("function WGL_PathPlan takes"):
            runtime.index("function WGL_PathFrontierPlan takes")
        ]
        self.assertIn(
            "function WGL_PathPlanCore takes real startX, real startY, "
            "real targetX, real targetY, integer boundMargin, "
            "integer maxNodes returns integer",
            runtime,
        )
        self.assertIn(
            "set result = WGL_PathPlanCore(startX, startY, targetX, "
            "targetY, WGL_PATH_BOUND_MARGIN, WGL_PATH_MAX_NODES)",
            path_plan,
        )
        self.assertIn(
            "if result <= 0 and WGL_PATH_FAILURE == 5 then",
            path_plan,
        )
        self.assertIn("event=STAGE1_RETRY margin=", path_plan)
        self.assertIn(
            "set result = WGL_PathPlanCore(startX, startY, targetX, "
            "targetY, WGL_PATH_RETRY_BOUND_MARGIN, "
            "WGL_PATH_RETRY_MAX_NODES)",
            path_plan,
        )
        frontier_plan = runtime[
            runtime.index("function WGL_PathFrontierPlan takes"):
            runtime.index("function WGL_GetTerrainMode takes")
        ]
        self.assertIn(
            "set waypointCount = WGL_PathSimplifyWaypoints("
            "waypointCount)",
            frontier_plan,
        )
        self.assertIn("function WGL_PathHeapPush takes", runtime)
        self.assertIn("function WGL_PathHeapPop takes", runtime)
        self.assertIn(
            "set cornerBlocked = not passEast or not passNorth",
            path_plan_core,
        )
        self.assertIn("if dirCost == 14 then", runtime)
        self.assertNotIn("WGL_FindRouteAngle", runtime)
        self.assertNotIn("WGL_RouteAngleClear", runtime)
        self.assertNotIn("WGL_RouteSide", runtime)
        self.assertIn(
            "set pathWaypointCount = WGL_PathPlan("
            "startX, startY, targetX, targetY)",
            runtime,
        )
        self.assertIn(
            "call WGL_RouteAppendPlan()",
            runtime,
        )
        self.assertIn(
            "function WGL_RouteSegmentClear takes real x1, real y1, "
            "real x2, real y2 returns boolean",
            runtime,
        )
        self.assertIn(
            "set frontierCount = WGL_PathFrontierPlan("
            "continuationX, continuationY, continuationDirX, "
            "continuationDirY, "
            "remainingRouteDistance)",
            runtime,
        )
        self.assertIn(
            "function WGL_PathLocalPlan takes real startX, real startY, "
            "real dirX, real dirY, real budget returns integer",
            runtime,
        )
        self.assertIn(
            "set frontierCount = WGL_PathLocalPlan(startX, startY, "
            "directionX, directionY, localBudget)",
            runtime,
        )
        self.assertNotIn(
            "set frontierCount = WGL_PathFrontierPlan(startX, startY, "
            "directionX, directionY, chargeDistance)",
            runtime,
        )
        self.assertIn("set continuationMode = 6", runtime)
        self.assertIn(
            "set continuationMode = 2",
            runtime,
        )
        self.assertIn(
            "if pathWaypointCount > 0 then",
            runtime,
        )
        self.assertIn("set pathToTarget = true", runtime)
        self.assertIn("elseif pathToTarget then", runtime)
        self.assertIn("set continuationMode = 5", runtime)
        self.assertIn(
            "if clickDistance >= 1.0 and clickDistance <= "
            "chargeDistance + 0.5 then",
            runtime,
        )
        self.assertIn(
            "set remainingRouteDistance = RMaxBJ(0.0, "
            "chargeDistance - routeUsedDistance)",
            runtime,
        )
        self.assertIn(
            "if WGL_RouteSegmentClear(continuationX, continuationY, "
            "straightEndX, straightEndY) then",
            runtime,
        )
        self.assertIn(
            "set WGL_ROUTE_PASSED_TARGET = passedTarget",
            runtime,
        )
        self.assertNotIn("pathTargetX", runtime)
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 18, "
            "pathWaypointCount)",
            runtime,
        )
        simplify = runtime[
            runtime.index("function WGL_PathSimplifyWaypoints takes"):
            runtime.index("function WGL_PathFloor takes")
        ]
        self.assertIn("set candidate = count", simplify)
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnCharge takes")
        ]
        self.assertIn(
            "event=CAST_REJECTED reason=ACTIVE_TIMER",
            on_charge,
        )
        plan_log = on_charge.index("event=PLAN sealed=")
        path_plan = on_charge.index(
            "if clickDistance >= 1.0 and clickDistance <= "
            "chargeDistance + 0.5 then"
        )
        save_timer = on_charge.index(
            "call SaveTimerHandle(WGL_CASTER_HT, unitId, 0, t)"
        )
        timer_start = on_charge.index("if leadIn > 0.0 then")
        self.assertLess(plan_log, path_plan)
        self.assertLess(path_plan, save_timer)
        self.assertLess(save_timer, timer_start)

    def test_route2_uses_stable_path_lookback_after_target(self) -> None:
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
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnCharge takes")
        ]
        self.assertIn("set continuationDirX = directionX", on_charge)
        self.assertIn("set continuationDirY = directionY", on_charge)
        self.assertIn(
            "if terrainMode == WGL_TERRAIN_MODE_ROUTE2 then",
            on_charge,
        )
        self.assertIn(
            "if not WGL_RouteSegmentClear(startX, startY, "
            "targetX, targetY) then",
            on_charge,
        )
        self.assertIn(
            "set continuationAngle = WGL_RouteContinuationAngle("
            "targetX, targetY, angle)",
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
            "set straightEndX = continuationX + continuationDirX * "
            "remainingRouteDistance",
            on_charge,
        )
        self.assertIn(
            "set straightEndY = continuationY + continuationDirY * "
            "remainingRouteDistance",
            on_charge,
        )
        self.assertIn("exitAngle=", on_charge)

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
        self.assertIn(
            "if not WGL_ROUTE_DEBUG then",
            runtime,
        )
        self.assertIn("call PreloadGenStart()", runtime)
        self.assertIn("call Preload(WGL_ROUTE_LOG_LINES[index])", runtime)
        self.assertIn("call PreloadGenEnd(WGL_ROUTE_LOG_FILE)", runtime)
        self.assertIn("event=PLAN sealed=", runtime)
        self.assertIn("event=STAGE1 sealed=", runtime)
        self.assertIn("event=STAGE1_RETRY margin=", runtime)
        self.assertIn("event=STAGE2 sealed=", runtime)
        self.assertIn("event=ROUTE sealed=", runtime)
        self.assertIn("clickBlocked=", runtime)
        self.assertIn("passesB=", runtime)
        self.assertIn("remainingAfterB=", runtime)
        self.assertIn("explored=", runtime)
        self.assertIn("maxNodes=", runtime)
        self.assertIn("waypoints=", runtime)
        self.assertIn("failure=", runtime)
        self.assertIn("planSeconds=", runtime)
        self.assertIn("event=STOP reason=", runtime)
        self.assertIn("margin=", runtime)
        self.assertIn("retry=", runtime)
        self.assertIn("length=", runtime)
        self.assertIn("BEFORE_MOVE_STUNNED", runtime)
        self.assertIn("INTERRUPTED_BEFORE_MOVE", runtime)
        self.assertIn("ITEM_LOST_BEFORE_MOVE", runtime)
        for failure_code in range(1, 8):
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

    def test_stage1_failure_uses_local_fan_plan(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        local_plan = runtime[
            runtime.index("function WGL_LocalAngleOffset takes"):
            runtime.index("function WGL_PathSimplifyWaypoints takes")
        ]
        self.assertIn("0.2617993878", local_plan)
        self.assertIn("-0.2617993878", local_plan)
        self.assertIn("1.5707963268", local_plan)
        self.assertIn("-1.5707963268", local_plan)
        self.assertIn(
            "if WGL_RoutePointClear(sampleX, sampleY) then",
            local_plan,
        )
        self.assertIn(
            "set score = forward * 4.0 + (usedDistance + traveled) * "
            "6.0 - lateral * 2.0",
            local_plan,
        )
        self.assertIn(
            "exitwhen leg >= WGL_LOCAL_MAX_LEGS or "
            "usedDistance >= budget - 0.001",
            local_plan,
        )
        self.assertIn("set WGL_PATH_FAILURE = 7", local_plan)

        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnCharge takes")
        ]
        self.assertIn(
            "set frontierCount = WGL_PathLocalPlan(startX, startY, "
            "directionX, directionY, localBudget)",
            on_charge,
        )
        self.assertIn("set continuationMode = 6", on_charge)
        self.assertIn(
            "set localBudget = RMinBJ(chargeDistance, "
            "clickDistance + 16.0)",
            on_charge,
        )

    def test_unreachable_target_uses_nearby_b2(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertIn("integer WGL_B2_MAX_RINGS = 4", runtime_globals)
        self.assertIn("integer WGL_B2_MAX_ATTEMPTS = 2", runtime_globals)
        self.assertIn(
            "function WGL_PathPlanNearbyTarget takes real startX, "
            "real startY, real targetX, real targetY, real dirX, "
            "real dirY returns integer",
            runtime,
        )
        b2_plan = runtime[
            runtime.index("function WGL_PathPlanNearbyTarget takes"):
            runtime.index("function WGL_PathFrontierPlan takes")
        ]
        self.assertIn(
            "set radius = I2R(WGL_PATH_CELL_SIZE * "
            "(ringIndex + 1))",
            b2_plan,
        )
        self.assertIn(
            "set candidateAngle = baseAngle + "
            "WGL_LocalAngleOffset(angleIndex)",
            b2_plan,
        )
        self.assertIn(
            "if WGL_RoutePointClear(candidateX, candidateY) then",
            b2_plan,
        )
        self.assertIn(
            "set result = WGL_PathPlanCore(startX, startY, "
            "candidateX, candidateY, WGL_PATH_BOUND_MARGIN, "
            "WGL_PATH_MAX_NODES)",
            b2_plan,
        )
        self.assertIn("set WGL_B2_X = candidateX", b2_plan)
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_OnCharge takes")
        ]
        self.assertIn(
            "if pathWaypointCount <= 0 and (WGL_PATH_FAILURE == 1 "
            "or WGL_PATH_FAILURE == 5) then",
            on_charge,
        )
        self.assertIn(
            "set pathWaypointCount = WGL_PathPlanNearbyTarget("
            "startX, startY, targetX, targetY, directionX, directionY)",
            on_charge,
        )
        self.assertIn("set usedB2 = true", on_charge)
        self.assertIn("set targetX = WGL_B2_X", on_charge)
        self.assertIn("b2=", on_charge)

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
            "if WGL_IsRouteMode(terrainMode) then",
            charge_tick,
        )
        self.assertIn(
            "call SetUnitFacing(caster, movementAngle * bj_RADTODEG)",
            charge_tick,
        )
        self.assertIn(
            "elseif traveled >= chargeDistance then",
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
