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
        on_charge = script[
            script.index("function WGL_OnChargePoint takes"):
            script.index("function WGL_CanBeginCharge takes")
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
        self.assertIn('return animation + " alternate"', animation)
        self.assertIn(
            "if WGL_ITEM_ACTIVE then",
            on_charge,
        )
        self.assertIn(
            "call SetUnitAnimation(caster, chargeAnimation)",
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
        self.assertIn(
            "call SetUnitAnimation(caster, chargeAnimation)",
            runtime,
        )
        self.assertIn(
            "set chargeAnimation = WGL_ChargeAnimationName(caster)",
            runtime,
        )
        self.assertIn(" anim=", runtime)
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

    def test_charge_restores_structure_collision_only(self) -> None:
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
            "real WGL_STRUCTURE_SCAN_RADIUS = 256.0",
            runtime_globals,
        )
        self.assertIn(
            "function WGL_IsBlockingStructure takes unit structure "
            "returns boolean",
            script,
        )
        self.assertIn(
            "not IsUnitType(structure, UNIT_TYPE_STRUCTURE)",
            script,
        )
        self.assertIn(
            "GetWidgetLife(structure) <= 0.405 "
            "or IsUnitHidden(structure)",
            script,
        )
        self.assertIn("BlzGetUnitCollisionSize(caster)", script)
        self.assertIn(
            "BlzGetUnitCollisionSize(structure)",
            script,
        )
        self.assertIn(
            "function WGL_StructureMoveRatio takes unit caster, "
            "real x1, real y1, real x2, real y2 returns real",
            script,
        )
        self.assertIn("unit array WGL_STRUCTURE_UNITS", runtime_globals)
        self.assertIn(
            "set WGL_STRUCTURE_UNITS[WGL_STRUCTURE_COUNT] = structure",
            script,
        )
        self.assertIn(
            "set structure = WGL_STRUCTURE_UNITS[index]",
            script,
        )
        self.assertIn(
            "set candidateRatio = WGL_StructureHitRatio("
            "index, x1, y1, x2, y2)",
            script,
        )
        structure_move = script[
            script.index("function WGL_StructureMoveRatio takes"):
            script.index("function WGL_StructureFilter takes")
        ]
        self.assertNotIn("CreateGroup()", structure_move)
        self.assertNotIn("GroupEnumUnitsInRange", structure_move)
        self.assertNotIn("DestroyGroup", structure_move)
        self.assertIn(
            "set structureRatio = WGL_StructureMoveRatio("
            "caster, previousX, previousY, x, y)",
            charge_tick,
        )
        structure_check = charge_tick.index(
            "set structureRatio = WGL_StructureMoveRatio("
            "caster, previousX, previousY, x, y)"
        )
        structure_set_x = charge_tick.index(
            "set x = previousX + (x - previousX) * structureRatio",
            structure_check,
        )
        set_x = charge_tick.index("call SetUnitX(caster, x)", structure_check)
        self.assertLess(structure_set_x, set_x)
        self.assertIn(
            'call WGL_LogRouteStop(t, "STRUCTURE_BLOCKED", x, y)',
            charge_tick,
        )
        self.assertIn(
            "elseif traveled >= chargeDistance or "
            "blockedByStructure or blockedByTree then",
            charge_tick,
        )

    def test_structure_overlap_allows_outward_escape_step(self) -> None:
        script = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        hit_ratio = script[
            script.index("function WGL_StructureHitRatio takes"):
            script.index("function WGL_StructureMoveRatio takes")
        ]
        self.assertIn(
            "if c <= 0.0 then\n"
            "        if offsetX * dx + offsetY * dy > 0.0 then\n"
            "            return 1.0\n"
            "        endif\n"
            "        return 0.0\n"
            "    endif",
            hit_ratio,
        )
        self.assertIn(
            "set discriminant = b * b - "
            "4.0 * lengthSquared * c",
            hit_ratio,
        )

        fallback = script[
            script.index("function WGL_PathFallbackStartNode takes"):
            script.index("function WGL_PathPlanCore takes")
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
            "if WGL_StructureMoveRatio(null, startX, startY, "
            "nextCenterX, nextCenterY) >= 1.0 and "
            "nextDistanceSq < preferredDistanceSq then",
            fallback,
        )
        self.assertIn("return preferredNode", fallback)
        self.assertIn("return fallbackNode", fallback)

        plan_core = script[
            script.index("function WGL_PathPlanCore takes"):
            script.index("function WGL_PathPlan takes")
        ]
        frontier = script[
            script.index("function WGL_PathFrontierPlan takes"):
            script.index("function WGL_RouteContinueFrontier takes")
        ]
        for planner in (plan_core, frontier):
            self.assertIn(
                "set startNode = WGL_PathFallbackStartNode("
                "startGridX, startGridY, startX, startY)",
                planner,
            )
            self.assertNotIn(
                "set bestHeuristic = 999999",
                planner,
            )

    def test_route_planner_treats_structures_as_obstacles(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "integer WGL_STRUCTURE_MAX_COUNT = 256",
            runtime_globals,
        )
        self.assertIn("real array WGL_STRUCTURE_X", runtime_globals)
        self.assertIn("real array WGL_STRUCTURE_Y", runtime_globals)
        self.assertIn("real array WGL_STRUCTURE_RADIUS", runtime_globals)
        self.assertIn(
            "function WGL_LoadStructures takes unit caster, "
            "real startX, real startY, real searchRadius "
            "returns nothing",
            runtime,
        )
        self.assertIn(
            "set structureRadius = BlzGetUnitCollisionSize("
            "structure) + casterRadius",
            runtime,
        )
        self.assertIn(
            "function WGL_StructureBlocksPoint takes real x, "
            "real y returns boolean",
            runtime,
        )
        self.assertIn(
            "return not WGL_StructureBlocksPoint(x, y)",
            runtime,
        )
        self.assertIn(
            "function WGL_PathMarkStructures takes nothing "
            "returns nothing",
            runtime,
        )
        self.assertEqual(
            runtime.count("call WGL_PathMarkStructures()"),
            2,
        )
        passable = runtime[
            runtime.index("function WGL_PathCellPassable takes"):
            runtime.index("function WGL_PathHeuristic takes")
        ]
        self.assertIn("WGL_TerrainPointClear(worldX, worldY)", passable)
        self.assertNotIn("WGL_RoutePointClear(worldX, worldY)", passable)
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        self.assertIn(
            "call WGL_LoadStructures(caster, startX, startY, "
            "planningDistance + WGL_STRUCTURE_SCAN_RADIUS)",
            on_charge,
        )
        can_begin = runtime[
            runtime.index("function WGL_CanBeginCharge takes"):
            runtime.index("function WGL_OnChargeOrder takes")
        ]
        self.assertIn(
            "call WGL_LoadStructures(caster, startX, startY, "
            "WGL_CHARGE_STEP + WGL_STRUCTURE_SCAN_RADIUS)",
            can_begin,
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
            "and IsTerrainPathable",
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
        self.assertIn("set WGL_TREE_BREAKING[i] = true", runtime)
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
            runtime.index("function WGL_LocalAngleOffset takes")
        ]
        self.assertIn(
            "if not WGL_TreeSegmentClear(x1, y1, x2, y2) then",
            route_segment,
        )
        local_plan = runtime[
            runtime.index("function WGL_PathLocalPlan takes"):
            runtime.index("function WGL_PathSimplifyWaypoints takes")
        ]
        self.assertIn(
            "if WGL_TreeSegmentClear(lastSampleX, lastSampleY, "
            "sampleX, sampleY) and WGL_RoutePointClear("
            "sampleX, sampleY) then",
            local_plan,
        )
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
        self.assertIn("if WGL_TreeBlocksPoint(x, y) then", route_clear)
        passable = runtime[
            runtime.index("function WGL_PathCellPassable takes"):
            runtime.index("function WGL_PathHeuristic takes")
        ]
        self.assertIn("WGL_TreeBlocksPoint(worldX, worldY)", passable)
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        self.assertIn(
            "set treeBreaking = WGL_UsesTreeBreaking(caster)",
            on_charge,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 14, 0)",
            on_charge,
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

    def test_no_path_refunds_mana_and_clears_cooldown(self) -> None:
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
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        no_path = on_charge.index(
            "if WGL_IsRouteMode(terrainMode) and "
            "WGL_ROUTE_PATH_COUNT <= 0 then"
        )
        pathing = on_charge.index(
            "call SetUnitPathing(caster, false)",
            no_path,
        )
        self.assertLess(no_path, pathing)
        branch = on_charge[no_path:pathing]
        self.assertIn(
            'call WGL_LogRouteStop(t, "NO_PATH", startX, startY)',
            branch,
        )
        self.assertIn("附近没有可冲锋路径", branch)
        self.assertIn(
            "set manaCost = WGL_SEALED_CHARGE_MANA_COST",
            branch,
        )
        self.assertIn(
            "set manaCost = WGL_CHARGE_MANA_COST",
            branch,
        )
        self.assertIn(
            "call SetUnitState(caster, UNIT_STATE_MANA, restoredMana)",
            branch,
        )
        self.assertIn(
            'call IssueImmediateOrder(caster, "stop")',
            branch,
        )
        self.assertNotIn(
            "call BlzStartUnitAbilityCooldown(caster, abilityId, 0.0)",
            branch,
        )
        self.assertNotIn(
            "call PauseUnit(caster, false)",
            branch,
        )
        self.assertNotIn(
            "call SetUnitPathing(caster, true)",
            branch,
        )
        self.assertIn(
            "call FlushChildHashtable(WGL_CHARGE_HT, timerId)",
            branch,
        )
        self.assertIn("call DestroyTimer(t)", branch)
        self.assertIn(
            "call TimerStart(t, 0.02, false, "
            "function WGL_EndFailedChargeCooldown)",
            branch,
        )
        self.assertIn("return", branch)
        callback = runtime[
            runtime.index("function WGL_EndFailedChargeCooldown takes"):
            runtime.index("function WGL_ScheduleSync takes")
        ]
        self.assertIn(
            "call BlzEndUnitAbilityCooldown(caster, abilityId)",
            callback,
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
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        load = on_charge.index(
            "call WGL_LoadTreeBlocks(caster, startX, startY, "
            "planningDistance)"
        )
        save_escape = on_charge.index(
            "if WGL_TREE_BLOCK_ACTIVE and "
            "WGL_TreeBlocksPoint(startX, startY) then"
        )
        route_start = on_charge.index("if WGL_IsRouteMode(terrainMode) then")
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
        self.assertIn('DialogAddButton(dlg, "确认并关闭", 0)', runtime)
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
            "real startY, real dirX, real dirY, real budget, "
            "integer maxNodes returns integer",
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
        self.assertIn("WGL_PATH_RETRY_MAX_NODES = 768", runtime_globals)
        self.assertIn(
            "WGL_PATH_FRONTIER_MAX_NODES = 256",
            runtime_globals,
        )
        self.assertIn(
            "WGL_ROUTE_PLAN_NODE_BUDGET = 896",
            runtime_globals,
        )
        self.assertIn(
            "WGL_ROUTE_FRONTIER_MAX_PASSES = 4",
            runtime_globals,
        )
        self.assertIn(
            "WGL_ROUTE_DIRECTION_LATERAL_RATIO = 2.0",
            runtime_globals,
        )
        self.assertIn("WGL_ROUTE_LOG_SIZE = 256", runtime_globals)
        self.assertIn("WGL_LOCAL_DIRECTION_COUNT = 11", runtime_globals)
        self.assertIn("WGL_LOCAL_MAX_LEGS = 3", runtime_globals)
        self.assertIn("WGL_LOCAL_STEP = 16.0", runtime_globals)
        self.assertIn("WGL_PATH_HEAP_CAP = 4096", runtime_globals)
        self.assertIn("WGL_PATH_MAX_CELLS = 8000", runtime_globals)
        self.assertIn(
            "real WGL_CHARGE_PLANNING_DISTANCE = 1200.0",
            runtime_globals,
        )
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
        self.assertIn(
            "function WGL_PathBudgetedLimit takes integer requested "
            "returns integer",
            runtime,
        )
        self.assertIn(
            "function WGL_PathConsumeNodes takes integer explored "
            "returns nothing",
            runtime,
        )
        path_plan = runtime[
            runtime.index("function WGL_PathPlan takes"):
            runtime.index("function WGL_B2AngleOffset takes")
        ]
        self.assertIn(
            "function WGL_PathPlanCore takes real startX, real startY, "
            "real targetX, real targetY, integer boundMargin, "
            "integer maxNodes returns integer",
            runtime,
        )
        self.assertIn(
            "set result = WGL_PathPlanCore(startX, startY, targetX, "
            "targetY, WGL_PATH_BOUND_MARGIN, nodeLimit)",
            path_plan,
        )
        self.assertIn(
            "if result <= 0 and (WGL_PATH_FAILURE == 5 or "
            "WGL_PATH_FAILURE == 9) and "
            "WGL_ROUTE_PLAN_NODES_LEFT >= 64 then",
            path_plan,
        )
        self.assertIn("event=STAGE1_RETRY tier=1 margin=", path_plan)
        self.assertIn(
            "set result = WGL_PathPlanCore(startX, startY, targetX, "
            "targetY, WGL_PATH_RETRY_BOUND_MARGIN, nodeLimit)",
            path_plan,
        )
        self.assertIn("call WGL_PathConsumeNodes(WGL_PATH_EXPLORED)", path_plan)
        self.assertNotIn("STAGE1_RETRY tier=2", path_plan)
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
            "remainingRouteDistance, nodeLimit)",
            runtime,
        )
        self.assertIn(
            "if forward > 0.0 and lateral <= forward * "
            "WGL_ROUTE_DIRECTION_LATERAL_RATIO and lateral <= "
            "budget * 0.85 then",
            runtime,
        )
        self.assertIn(
            "function WGL_PathLocalPlan takes real startX, real startY, "
            "real dirX, real dirY, real budget returns integer",
            runtime,
        )
        self.assertIn(
            "set straightEndX = startX + directionX * chargeDistance",
            runtime,
        )
        self.assertIn(
            "set frontierCount = WGL_PathFrontierPlan(startX, startY, "
            "directionX, directionY, chargeDistance, nodeLimit)",
            runtime,
        )
        self.assertIn(
            "set nodeLimit = WGL_PathBudgetedLimit("
            "WGL_PATH_FRONTIER_MAX_NODES)",
            runtime,
        )
        self.assertIn(
            "call WGL_PathConsumeNodes(WGL_PATH_EXPLORED)",
            runtime,
        )
        self.assertNotIn("localBudget", runtime)
        self.assertIn("set continuationMode = 6", runtime)
        self.assertIn(
            "set continuationMode = 2",
            runtime,
        )
        self.assertIn(
            "set remainingFrontierDistance = remainingRouteDistance - "
            "WGL_PATH_LENGTH",
            runtime,
        )
        self.assertIn(
            "if remainingFrontierDistance > 1.0 then",
            runtime,
        )
        self.assertNotIn(
            "WGL_PATH_EXPLORED >= WGL_PATH_MAX_NODES",
            runtime,
        )
        self.assertIn(
            "call WGL_RouteContinueFrontier("
            "WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1], "
            "WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1], "
            "continuationDirX, continuationDirY, "
            "remainingFrontierDistance)",
            runtime,
        )
        frontier_continue = runtime[
            runtime.index("function WGL_RouteContinueFrontier takes"):
            runtime.index("function WGL_GetTerrainMode takes")
        ]
        self.assertIn("local integer passes = 1", frontier_continue)
        self.assertIn(
            "exitwhen passes >= WGL_ROUTE_FRONTIER_MAX_PASSES "
            "or remaining <= 1.0 or WGL_ROUTE_PLAN_NODES_LEFT < 64",
            frontier_continue,
        )
        self.assertIn(
            "if WGL_RouteSegmentClear(currentX, currentY, "
            "straightX, straightY) then",
            frontier_continue,
        )
        self.assertIn(
            "call WGL_RouteAppendPoint(straightX, straightY)",
            frontier_continue,
        )
        self.assertIn(
            "set frontierCount = WGL_PathFrontierPlan(currentX, "
            "currentY, dirX, dirY, remaining, nodeLimit)",
            frontier_continue,
        )
        self.assertIn(
            "set segmentLength = WGL_PATH_LENGTH",
            frontier_continue,
        )
        self.assertIn(
            "if segmentLength <= 1.0 then",
            frontier_continue,
        )
        self.assertIn(
            "set previousCount = WGL_ROUTE_PATH_COUNT",
            frontier_continue,
        )
        self.assertIn(
            "if WGL_ROUTE_PATH_COUNT <= previousCount then",
            frontier_continue,
        )
        self.assertIn(
            "set remaining = RMaxBJ(0.0, remaining - segmentLength)",
            frontier_continue,
        )
        self.assertNotIn(
            "WGL_PATH_EXPLORED < WGL_PATH_MAX_NODES",
            frontier_continue,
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
            "planningDistance + 0.5 then",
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
            runtime.index("function WGL_PathAbs takes")
        ]
        self.assertIn("set candidate = count", simplify)
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        self.assertIn(
            "event=CAST_REJECTED reason=ACTIVE_TIMER",
            on_charge,
        )
        plan_log = on_charge.index("event=PLAN sealed=")
        path_plan = on_charge.index(
            "if clickDistance >= 1.0 and clickDistance <= "
            "planningDistance + 0.5 then"
        )
        save_timer = on_charge.index(
            "call SaveTimerHandle(WGL_CASTER_HT, unitId, 0, t)"
        )
        timer_start = on_charge.index("if leadIn > 0.0 then")
        self.assertLess(plan_log, path_plan)
        self.assertLess(path_plan, save_timer)
        self.assertLess(save_timer, timer_start)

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
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        self.assertIn("set continuationDirX = directionX", on_charge)
        self.assertIn("set continuationDirY = directionY", on_charge)
        self.assertIn(
            "if terrainMode == WGL_TERRAIN_MODE_ROUTE then",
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
        self.assertIn("event=PLAN sealed=", runtime)
        self.assertIn("event=STAGE1_BASE result=", runtime)
        self.assertIn("event=STAGE1 sealed=", runtime)
        self.assertIn("event=STAGE1_RETRY tier=1 margin=", runtime)
        self.assertNotIn("event=STAGE1_RETRY tier=2 margin=", runtime)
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
        self.assertIn("planning=", runtime)
        self.assertIn("unitFacing=", runtime)
        self.assertIn("initialFacing=", runtime)
        self.assertIn("facing=", runtime)
        self.assertIn("margin=", runtime)
        self.assertIn("retry=", runtime)
        self.assertIn("length=", runtime)
        self.assertIn("BEFORE_MOVE_STUNNED", runtime)
        self.assertIn("INTERRUPTED_BEFORE_MOVE", runtime)
        self.assertIn("ITEM_LOST_BEFORE_MOVE", runtime)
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

    def test_charge_plan_watchdog_prompts_and_refunds(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertIn("hashtable WGL_PLAN_HT = null", runtime_globals)
        self.assertIn(
            "WGL_CHARGE_PLAN_WATCHDOG_DELAY = 0.50",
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
            runtime.index("function WGL_CancelChargePlanWatchdog takes")
        ]
        self.assertIn('"PLAN_TIMEOUT"', watchdog)
        self.assertIn("call IssueImmediateOrder(caster, \"stop\")", watchdog)
        self.assertIn(
            "call SetUnitState(caster, UNIT_STATE_MANA, "
            "restoredMana)",
            watchdog,
        )
        self.assertIn(
            "TimerStart(cleanupTimer, 0.02, false, "
            "function WGL_EndFailedChargeCooldown)",
            watchdog,
        )
        self.assertIn(
            '"附近没有可冲锋路径"',
            watchdog,
        )
        self.assertNotIn("路径规划超时", runtime)
        self.assertIn("call DestroyTimer(chargeTimer)", watchdog)
        self.assertIn(
            "function WGL_CancelChargePlanWatchdog takes "
            "integer timerId returns nothing",
            runtime,
        )
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        create_watchdog = on_charge.index(
            "set planWatchdog = CreateTimer()"
        )
        self.assertNotIn("正在计算冲锋路径", runtime)
        self.assertLess(
            create_watchdog,
            on_charge.index("call WGL_LoadTreeBlocks("),
        )
        no_path = on_charge.index(
            'call WGL_LogRouteStop(t, "NO_PATH", startX, startY)'
        )
        self.assertLess(
            on_charge.index(
                "call WGL_CancelChargePlanWatchdog(timerId)"
            ),
            no_path,
        )
        success_cancel = on_charge.index(
            "call WGL_CancelChargePlanWatchdog(timerId)",
            no_path,
        )
        charge_started = on_charge.index(
            "call TimerStart(t, leadIn, false, "
            "function WGL_BeginChargeTick)",
            no_path,
        )
        self.assertLess(
            on_charge.index("set planWatchdog = CreateTimer()"),
            no_path,
        )
        self.assertLess(
            on_charge.index(
                "call TimerStart(runtimeWatchdog, leadIn + "
                "movementDuration + "
                "WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN, false, "
                "function WGL_ChargeRuntimeWatchdog)",
                no_path,
            ),
            success_cancel,
        )
        self.assertLess(success_cancel, charge_started)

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
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        no_path = on_charge.index(
            'call WGL_LogRouteStop(t, "NO_PATH", startX, startY)'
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
            "call TimerStart(runtimeWatchdog, leadIn + "
            "movementDuration + "
            "WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN, false, "
            "function WGL_ChargeRuntimeWatchdog)",
            on_charge,
        )
        charge_started = on_charge.index(
            "call TimerStart(t, leadIn, false, "
            "function WGL_BeginChargeTick)",
            runtime_create,
        )
        self.assertLess(runtime_create, charge_started)

    def test_stage1_failure_uses_direction_constrained_frontier_plan(
        self,
    ) -> None:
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
            "if WGL_TreeSegmentClear(lastSampleX, lastSampleY, "
            "sampleX, sampleY) and WGL_RoutePointClear("
            "sampleX, sampleY) then",
            local_plan,
        )
        self.assertIn("if leg == 0 or legDot >= 0.0 then", local_plan)
        self.assertIn(
            "if forward > 0.0 and lateral <= forward * "
            "WGL_ROUTE_DIRECTION_LATERAL_RATIO then",
            local_plan,
        )
        self.assertIn(
            "set score = forward * 12.0 - lateral * 3.0",
            local_plan,
        )
        self.assertNotIn(
            "(usedDistance + traveled) * 6.0",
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
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        self.assertIn(
            "set straightEndX = startX + directionX * chargeDistance",
            on_charge,
        )
        self.assertIn(
            "set frontierCount = WGL_PathFrontierPlan(startX, startY, "
            "directionX, directionY, chargeDistance, nodeLimit)",
            on_charge,
        )
        self.assertIn(
            "set WGL_ROUTE_PLAN_NODES_LEFT = "
            "WGL_ROUTE_PLAN_NODE_BUDGET",
            on_charge,
        )
        self.assertIn(
            "call WGL_RouteContinueFrontier("
            "WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1], "
            "WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1], "
            "directionX, directionY, remainingFrontierDistance)",
            on_charge,
        )
        self.assertIn("set continuationMode = 6", on_charge)
        self.assertNotIn("WGL_PathLocalPlan", on_charge)
        self.assertNotIn("localBudget", on_charge)
        self.assertIn(
            "if WGL_IsRouteMode(terrainMode) and clickDistance > "
            "chargeDistance + 0.5 then",
            on_charge,
        )
        self.assertIn(
            "set planningDistance = RMaxBJ(chargeDistance, "
            "WGL_CHARGE_PLANNING_DISTANCE)",
            on_charge,
        )
        self.assertIn(
            "set stepCount = R2I(chargeDistance / WGL_CHARGE_STEP "
            "+ 0.999)",
            on_charge,
        )

    def test_route_facing_uses_first_segment_and_logs_actual_facing(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        self.assertIn("set initialFacingAngle = angle", on_charge)
        self.assertIn(
            "set firstWaypointX = WGL_ROUTE_PATH_X[1]",
            on_charge,
        )
        self.assertIn(
            "set initialFacingAngle = Atan2(dy, dx)",
            on_charge,
        )
        self.assertIn(
            "call PauseUnit(caster, true)\n"
            "    call BlzSetUnitFacingEx(caster, initialFacingAngle * "
            "bj_RADTODEG)",
            on_charge,
        )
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

    def test_unreachable_target_uses_nearby_b2(self) -> None:
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        runtime_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertIn("integer WGL_B2_MAX_RINGS = 4", runtime_globals)
        self.assertIn(
            "integer WGL_B2_HARD_MAX_RINGS = 16",
            runtime_globals,
        )
        self.assertIn("integer WGL_B2_MAX_ATTEMPTS = 2", runtime_globals)
        self.assertIn("integer WGL_B2_BEST_COUNT = 0", runtime_globals)
        self.assertIn("real array WGL_B2_PATH_X", runtime_globals)
        self.assertIn("real array WGL_B2_PATH_Y", runtime_globals)
        self.assertIn(
            "function WGL_PathPlanNearbyTarget takes real startX, "
            "real startY, real targetX, real targetY, real dirX, "
            "real dirY, real maxDistance returns integer",
            runtime,
        )
        self.assertIn(
            "function WGL_B2AngleOffset takes integer index "
            "returns real",
            runtime,
        )
        b2_angles = runtime[
            runtime.index("function WGL_B2AngleOffset takes"):
            runtime.index("function WGL_PathPlanNearbyTarget takes")
        ]
        self.assertIn("return -1.5707963268", b2_angles)
        self.assertIn("return 1.5707963268", b2_angles)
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
            "WGL_B2AngleOffset(angleIndex)",
            b2_plan,
        )
        self.assertIn(
            "local integer maxRings = WGL_B2_MAX_RINGS",
            b2_plan,
        )
        self.assertIn(
            "set requiredRadius = WGL_STRUCTURE_RADIUS["
            "structureIndex] - structureDistance",
            b2_plan,
        )
        self.assertIn(
            "set requiredRings = R2I(requiredRadius / "
            "I2R(WGL_PATH_CELL_SIZE)) + 2",
            b2_plan,
        )
        self.assertIn(
            "exitwhen ringIndex >= maxRings or "
            "attempts >= WGL_B2_MAX_ATTEMPTS or "
            "WGL_ROUTE_PLAN_NODES_LEFT < 64",
            b2_plan,
        )
        self.assertIn(
            "if WGL_RoutePointClear(candidateX, candidateY) then",
            b2_plan,
        )
        self.assertIn(
            "set result = WGL_PathPlanCore(startX, startY, "
            "candidateX, candidateY, WGL_PATH_BOUND_MARGIN, "
            "nodeLimit)",
            b2_plan,
        )
        self.assertIn(
            "set nodeLimit = WGL_PathBudgetedLimit("
            "WGL_PATH_MAX_NODES)",
            b2_plan,
        )
        self.assertIn(
            "call WGL_PathConsumeNodes(WGL_PATH_EXPLORED)",
            b2_plan,
        )
        self.assertIn(
            "set candidateFits = WGL_PATH_LENGTH <= maxDistance + 0.5",
            b2_plan,
        )
        self.assertIn(
            "elseif candidateFits and not bestFits then",
            b2_plan,
        )
        self.assertIn(
            "set WGL_B2_BEST_COUNT = result",
            b2_plan,
        )
        self.assertIn(
            "set WGL_B2_PATH_X[index] = WGL_PATH_WAYPOINT_X[index]",
            b2_plan,
        )
        self.assertIn(
            "set WGL_PATH_WAYPOINT_X[index] = WGL_B2_PATH_X[index]",
            b2_plan,
        )
        self.assertIn("set WGL_B2_X = candidateX", b2_plan)
        self.assertNotIn("WGL_ROUTE_STAGE1_RETRY", b2_plan)
        self.assertNotIn("WGL_ROUTE_STAGE1_FAILURE", b2_plan)
        self.assertNotIn("WGL_ROUTE_STAGE1_MARGIN", b2_plan)
        on_charge = runtime[
            runtime.index("function WGL_OnChargePoint takes"):
            runtime.index("function WGL_CanBeginCharge takes")
        ]
        self.assertIn(
            "if pathWaypointCount <= 0 and (WGL_PATH_FAILURE == 1 "
            "or WGL_PATH_FAILURE == 3 or "
            "WGL_PATH_FAILURE == 5 or WGL_PATH_FAILURE == 9 or "
            "WGL_ROUTE_STAGE1_RETRY != 0) then",
            on_charge,
        )
        base_log = on_charge.index("event=STAGE1_BASE result=")
        b2_fallback = on_charge.index(
            "if pathWaypointCount <= 0 and (WGL_PATH_FAILURE == 1 "
        )
        self.assertLess(base_log, b2_fallback)
        self.assertIn(
            "set pathWaypointCount = WGL_PathPlanNearbyTarget("
            "startX, startY, targetX, targetY, directionX, directionY, "
            "chargeDistance)",
            on_charge,
        )
        self.assertIn("set usedB2 = true", on_charge)
        self.assertIn("set targetX = WGL_B2_X", on_charge)
        self.assertIn("b2=", on_charge)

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
            "startX + directionX * WGL_CHARGE_STEP, "
            "startY + directionY * WGL_CHARGE_STEP)",
            preflight,
        )
        self.assertIn(
            "set localCount = WGL_PathLocalPlan(startX, startY, "
            "directionX, directionY, 32.0)",
            preflight,
        )
        self.assertIn('OrderId("wglcharge")', preflight)
        self.assertIn('OrderId("wglsealedcharge")', preflight)
        self.assertIn("WGL_HasFullWarglaive(caster)", preflight)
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
            'call IssueImmediateOrder(caster, "stop")',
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

        self.assertIn("WGL_CHARGE_MAX_DISTANCE = 1200.0", globals_text)
        self.assertIn("WGL_CHARGE_MIN_DISTANCE = 600.0", globals_text)
        self.assertIn("WGL_CHARGE_BASE_DISTANCE = 200.0", globals_text)
        self.assertIn("WGL_CHARGE_CAST_WINDOW = 1.17", globals_text)
        self.assertIn("WGL_CHARGE_MIN_CAST_TIME = 0.30", globals_text)
        self.assertIn("WGL_TREE_CLEAR_RADIUS = 128.0", globals_text)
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
            module.index("function WGL_OnChargePoint takes"):
            module.index("function WGL_CanBeginCharge takes")
        ]
        expected_order = (
            "call SetUnitPathing(caster, false)",
            "call PauseUnit(caster, true)",
            "call BlzSetUnitFacingEx(caster, initialFacingAngle * "
            "bj_RADTODEG)",
            "call SetUnitAcquireRange(caster, 0.0)",
            "if WGL_ITEM_ACTIVE then",
            '        call SetUnitAnimation(caster, chargeAnimation)\n'
            '        if WGL_UsesAlternateAnimations(caster) then\n'
            '            call QueueUnitAnimation(caster, "stand alternate")\n'
            "        else\n"
            '            call QueueUnitAnimation(caster, "stand")\n'
            "        endif",
            "call BlzStartUnitAbilityCooldown("
            "caster, abilityId, cooldownDuration)",
            "if leadIn > 0.0 then",
            "call TimerStart(t, leadIn, false, "
            "function WGL_BeginChargeTick)",
            "call WGL_BeginChargeMove(caster, timerId)",
            "call TimerStart(t, WGL_CHARGE_INTERVAL, true, "
            "function WGL_ChargeTick)",
        )
        positions = [on_charge.index(token) for token in expected_order]
        self.assertEqual(positions, sorted(positions))
        no_path_start = on_charge.index(
            "if WGL_IsRouteMode(terrainMode) and "
            "WGL_ROUTE_PATH_COUNT <= 0 then"
        )
        self.assertNotIn(
            'call IssueImmediateOrder(caster, "stop")',
            on_charge[:no_path_start],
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
            "call BlzSetUnitFacingEx(caster, movementAngle * "
            "bj_RADTODEG)",
            charge_tick,
        )
        self.assertIn(
            "elseif traveled >= chargeDistance or "
            "blockedByStructure or blockedByTree then",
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
        self.assertNotIn(
            'call IssueImmediateOrder(caster, "stop")',
            finish,
        )
        self.assertIn(
            "if cooldownRemaining < 1.0 then",
            finish,
        )
        self.assertIn(
            "call PauseUnit(caster, false)\n"
            "        call SetUnitPathing(caster, true)\n"
            "        call SetUnitPosition(caster, GetUnitX(caster), "
            "GetUnitY(caster))",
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
        order_handler = module[
            module.index("function WGL_OnChargeOrder takes"):
            module.index("function WGL_OnCharge takes")
        ]
        self.assertIn(
            'IssueImmediateOrder(caster, "stop")',
            order_handler,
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
            "set leadIn = RMaxBJ(WGL_CHARGE_MIN_CAST_TIME, "
            "WGL_CHARGE_CAST_WINDOW - movementDuration)",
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
        self.assertNotIn("ThunderClapCaster.wav", module)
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
                '"attack slam")',
                module,
            )
            self.assertIn(
                'call SaveStr(WGL_DUMMY_HT, \'Hpal\', 2, '
                '"spell")',
                module,
            )
            self.assertIn(
                'call SaveStr(WGL_DUMMY_HT, \'H999\', 2, '
                '"spell")',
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
