from __future__ import annotations

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def function_body(path: Path, name: str) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.search(
        rf"(?ms)^function\s+{re.escape(name)}\s+takes.*?^endfunction\s*$",
        text,
    )
    if match is None:
        raise AssertionError(f"{name} not found in {path}")
    return match.group(0)


class RuntimeTimerBudgetTest(unittest.TestCase):
    def test_mount_sync_pauses_when_idle(self) -> None:
        path = ROOT / "scripts" / "wings" / "f.j"
        text = path.read_text(encoding="utf-8")
        mount_sync = function_body(path, "WG_MountSync")
        register = function_body(path, "WG_RegisterTriggers")

        self.assertIn("call TimerStart(wg_mountTimer, 0.03, true", register)
        self.assertIn("call PauseTimer(wg_mountTimer)", register)
        self.assertIn("call PauseTimer(wg_mountTimer)", mount_sync)
        self.assertIn("call ResumeTimer(wg_mountTimer)", function_body(path, "WG_RideMount"))
        self.assertNotIn("TimerStart(CreateTimer(), 0.03, true", text)

    def test_wings_and_immolation_only_scan_tracked_heroes(self) -> None:
        path = ROOT / "scripts" / "wings" / "f.j"
        wing_sync = function_body(path, "WG_WingSync")
        immolation = function_body(path, "WG_OnImmolation")

        self.assertIn("FirstOfGroup(wg_equipGroup)", wing_sync)
        self.assertIn("WG_HasManagedEquipment(u)", wing_sync)
        self.assertNotIn("GroupEnumUnitsOfPlayer", wing_sync)
        self.assertIn("ForGroup(wg_equipGroup", immolation)
        self.assertNotIn("GroupEnumUnitsOfPlayer", immolation)

    def test_wing_sync_rebuilds_group_without_self_readd_loop(self) -> None:
        path = ROOT / "scripts" / "wings" / "f.j"
        wing_sync = function_body(path, "WG_WingSync")

        self.assertIn("local group nextGroup = CreateGroup()", wing_sync)
        self.assertIn("call GroupAddUnit(nextGroup, u)", wing_sync)
        self.assertIn(
            "call GroupAddGroup(nextGroup, wg_equipGroup)",
            wing_sync,
        )
        self.assertIn("call DestroyGroup(nextGroup)", wing_sync)
        self.assertNotIn("call GroupAddUnit(wg_equipGroup, u)", wing_sync)

    def test_seraph_aura_reuses_tracked_equipment_sync(self) -> None:
        path = ROOT / "scripts" / "wings" / "f.j"
        wing_sync = function_body(path, "WG_WingSync")
        aura_sync = function_body(path, "WG_SyncSeraphAura")
        collect = function_body(path, "WG_CollectSeraphAura")

        self.assertIn("call WG_SyncSeraphAura()", wing_sync)
        self.assertIn("ForGroup(wg_equipGroup", aura_sync)
        self.assertIn(
            "WG_HasItemOfType(holder, WG_SERAPH_ITEM)",
            collect,
        )
        self.assertIn(
            "GroupEnumUnitsInRange(wg_seraphAuraRangeGroup",
            collect,
        )
        self.assertNotIn("GroupEnumUnitsInRect", aura_sync)
        self.assertNotIn("GroupEnumUnitsInRect", collect)
        self.assertNotIn("TimerStart(CreateTimer()", aura_sync)

    def test_seraph_aura_syncs_visual_and_mana_regen_for_allies(self) -> None:
        path = ROOT / "scripts" / "wings" / "f.j"
        helper = function_body(path, "WG_SetSeraphAuraAbility")
        apply = function_body(path, "WG_ApplySeraphAuraAbility")
        globals_text = (
            ROOT / "scripts" / "wings" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "call BlzUnitHideAbility(u, abilityId, true)",
            helper,
        )
        self.assertIn(
            "call WG_SetSeraphAuraAbility(u, "
            "WG_SERAPH_AURA_ABILITY, enabled)",
            apply,
        )
        self.assertIn(
            "call WG_SetSeraphAuraAbility(u, "
            "WG_SERAPH_VISUAL_ABILITY, enabled)",
            apply,
        )
        self.assertIn(
            "integer WG_SERAPH_VISUAL_ABILITY = 'W098'",
            globals_text,
        )

    def test_equipment_event_rechecks_after_inventory_settles(self) -> None:
        path = ROOT / "scripts" / "wings" / "f.j"
        event_handler = function_body(path, "WG_OnEquipmentItemEvent")

        self.assertIn("call TriggerSleepAction(0.05)", event_handler)
        self.assertGreaterEqual(
            event_handler.count("call WG_TrackEquipmentUnit(u)"),
            2,
        )
        self.assertGreaterEqual(event_handler.count("call WG_SyncUnit(u)"), 2)
        self.assertGreaterEqual(
            event_handler.count("call WG_SyncSeraphAura()"),
            2,
        )

    def test_star_soul_immolation_radius_and_cast_sound(self) -> None:
        path = ROOT / "scripts" / "wings" / "f.j"
        globals_path = ROOT / "scripts" / "wings" / "g.j"
        immolation = function_body(path, "WG_OnImmolationUnit")
        starfall = function_body(path, "WG_OnAshFall")
        globals_text = globals_path.read_text(encoding="utf-8")

        self.assertIn("real WG_IMMOLATION_RADIUS = 500.0", globals_text)
        self.assertIn(
            "GroupEnumUnitsInRange(g, GetUnitX(u), GetUnitY(u), "
            "WG_IMMOLATION_RADIUS, null)",
            immolation,
        )
        self.assertEqual(
            starfall.count(
                'call PlaySound("Abilities\\\\Spells\\\\Human\\\\'
                'ThunderClap\\\\ThunderClapCaster.wav")'
            ),
            1,
        )
        for relative in (
            "tools/war3map-injector/gen_wing.py",
            "tools/war3map-injector/gen_wing_item.py",
        ):
            generated_text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("ash_radius", generated_text)
            self.assertNotIn("献祭：300", generated_text)
            self.assertNotIn("300 码内", generated_text)

    def test_dummy_units_use_a_valid_base_model(self) -> None:
        path = ROOT / "tools" / "war3map-injector" / "gen_w3u.py"
        text = path.read_text(encoding="utf-8")

        self.assertNotIn('("umdl", 3, ".mdl")', text)

    def test_frostmourne_chest_halo_is_model_bound(self) -> None:
        path = ROOT / "scripts" / "frostmourne" / "f.j"
        text = path.read_text(encoding="utf-8")

        self.assertNotIn("Rune-Blue-Aura_Raised20.mdx", text)
        self.assertNotIn("FR_AddGroundAura", text)
        self.assertNotIn("FR_OnGroundItemDrop", text)
        self.assertNotIn("fr_ground_aura_timer", text)
        self.assertNotIn("FR_AddBeam", text)
        self.assertNotIn("ItemRarityTG5.pkfx", text)

    def test_frostmourne_chest_halo_is_packaged(self) -> None:
        for relative in (
            "tools/war3map-injector/port_item_skill_campaign.py",
            "tools/war3map-injector/port_lua_campaign_systems.py",
            "tools/war3map-injector/port_frostmourne_campaign.py",
        ):
            text = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn(
                "FrostmourneAuraBuiltInBlue.mdx",
                text,
                relative,
            )

    def test_talent_sync_uses_registered_heroes(self) -> None:
        path = ROOT / "scripts" / "talent-test" / "f.j"
        sync = function_body(path, "TT_SyncPlayers")
        init = function_body(path, "TT_Init")

        self.assertIn("TT_HEROES[heroIndex]", sync)
        self.assertNotIn("GroupEnumUnitsOfPlayer", sync)
        self.assertIn("TimerStart(CreateTimer(), 1.00, true, function TT_SyncPlayers)", init)

    def test_talent_log_flush_is_rate_limited(self) -> None:
        path = ROOT / "scripts" / "talent-test" / "f.j"
        globals_text = (
            ROOT / "scripts" / "talent-test" / "g.j"
        ).read_text(encoding="utf-8")
        append = function_body(path, "TT_LogAppend")
        flush = function_body(path, "TT_LogFlush")

        self.assertIn("set TT_LOG_DIRTY = true", append)
        self.assertIn(
            "now - TT_LOG_LAST_WRITE < 5.0",
            flush,
        )
        self.assertIn("call TT_LogFlushNow()", flush)
        self.assertIn("boolean TT_LOG_DIRTY = false", globals_text)
        self.assertIn("real TT_LOG_LAST_WRITE = 0.0", globals_text)

    def test_healthy_talent_reconcile_is_not_logged_every_second(
        self,
    ) -> None:
        path = ROOT / "scripts" / "talent-test" / "f.j"
        globals_text = (
            ROOT / "scripts" / "talent-test" / "g.j"
        ).read_text(encoding="utf-8")
        validate = function_body(path, "TT_ValidateTalentPoints")
        sync = function_body(path, "TT_SyncPlayers")

        self.assertIn(
            "boolean array TT_RECONCILE_HEALTHY",
            globals_text,
        )
        self.assertIn(
            "elseif not TT_RECONCILE_HEALTHY[heroIndex] then",
            validate,
        )
        self.assertNotIn(
            "call TT_LogFlush()\nendfunction",
            validate,
        )
        self.assertIn("call TT_LogFlush()", sync)

    def test_static_backpack_and_talent_notice_is_log_only(self) -> None:
        path = ROOT / "scripts" / "talent-test" / "f.j"
        ensure_backpack = function_body(path, "TT_EnsureBackpack")
        init = function_body(path, "TT_Init")

        self.assertNotIn("DisplayTextToPlayer", ensure_backpack)
        self.assertIn("BACKPACK_OK", ensure_backpack)
        self.assertNotIn("通用天赋已启用", init)
        self.assertIn("event=INIT", init)

    def test_talent_selection_applies_artifact_immediately(self) -> None:
        path = ROOT / "scripts" / "talent-test" / "f.j"
        panel = function_body(path, "TT_OnPanelAbility")
        hero_skill = function_body(path, "TT_OnHeroSkill")
        immediate = function_body(
            path,
            "TT_ApplyTalentSelectionImmediate",
        )
        sync_one = function_body(path, "TT_SyncArtifactForUnit")
        sync_all = function_body(path, "TT_SyncArtifacts")

        self.assertIn("TT_IsTalentNodeAbilityId(abilityId)", panel)
        self.assertIn(
            'TT_ApplyTalentSelectionImmediate(u, "TALENT_NODE")',
            panel,
        )
        self.assertIn(
            'TT_ApplyTalentSelectionImmediate(u, "HERO_SKILL")',
            hero_skill,
        )
        self.assertIn(
            'ExecuteFunc("TT_SyncArtifacts")',
            immediate,
        )
        self.assertIn("TT_SyncAttributeTalents(u)", immediate)
        self.assertIn("TT_HideSelectedTalentAbilities(u)", immediate)
        self.assertIn("TT_GrantArtifact", sync_one)
        self.assertIn("call TT_SyncArtifactForUnit(u)", sync_all)


if __name__ == "__main__":
    unittest.main()
