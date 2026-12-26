import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
sys.path.insert(0, str(INJECTOR))

import build_losttemple_talent_tree as BUILDER  # noqa: E402
import universal_talents as TALENT  # noqa: E402


class LostTempleTalentTreeSwitchTests(unittest.TestCase):
    def test_tree_switch_is_enabled_only_for_lost_temple_maps(self) -> None:
        self.assertTrue(
            TALENT._is_lost_temple_map(Path("(4)LostTemple_LV.w3x"))
        )
        self.assertTrue(
            TALENT._is_lost_temple_map(
                Path("alas LostTempleLV_ItemSynthesis_v369.w3x")
            )
        )
        self.assertFalse(
            TALENT._is_lost_temple_map(Path("LostTempleCampaign.w3n"))
        )
        self.assertFalse(
            TALENT._is_lost_temple_map(Path("TwistedMeadows.w3x"))
        )

    def test_lost_temple_render_enables_only_the_two_requested_commands(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = TALENT._render_script(
                Path(temp),
                10,
                "B64D",
                True,
                TALENT.TALENT_TREE_SEALED_ARTIFACT_CONTRACT,
                item_synthesis=False,
                tree_switch_commands=True,
            )
            globals_text = (target / "g.j").read_text(encoding="utf-8")
            runtime = (target / "f.j").read_text(encoding="utf-8")

        self.assertIn(
            "boolean TT_TREE_SWITCH_COMMANDS = true",
            globals_text,
        )
        self.assertIn(
            "boolean TT_AGILITY_TALENT_TREE = true",
            globals_text,
        )
        self.assertIn("call WGL_ScheduleSync(u)", runtime)
        self.assertIn('command == "-talent use common"', runtime)
        self.assertIn('command == "-talent use illidan"', runtime)
        self.assertIn('command == "-talent use agility"', runtime)
        self.assertIn('command == "-talent config"', runtime)
        self.assertIn("function TT_ShowTalentSwitchDialog", runtime)
        self.assertIn("function TT_OnTalentSwitchDialog", runtime)
        self.assertIn("call TriggerRegisterDialogEvent", runtime)
        self.assertNotIn("-talent use strength", runtime)

    def test_non_lost_temple_render_keeps_tree_switching_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = TALENT._render_script(
                Path(temp),
                10,
                "B64D",
                False,
                TALENT.TALENT_TREE_CLASSIC,
                item_synthesis=False,
                tree_switch_commands=False,
            )
            globals_text = (target / "g.j").read_text(encoding="utf-8")

        self.assertIn(
            "boolean TT_TREE_SWITCH_COMMANDS = false",
            globals_text,
        )

    def test_active_tree_is_inferred_from_the_single_master_ability(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        helper_start = runtime.index("function TT_UnitTalentTree takes")
        helper_end = runtime.index("endfunction", helper_start)
        helper = runtime[helper_start:helper_end]

        self.assertIn(
            "GetUnitAbilityLevel(u, TT_AgilityTalentId(heroIndex)) > 0",
            helper,
        )
        self.assertIn(
            "GetUnitAbilityLevel(u, TT_DemonHunterTalentId(heroIndex)) > 0",
            helper,
        )
        self.assertIn(
            "GetUnitAbilityLevel(u, TT_TalentId(heroIndex)) > 0",
            helper,
        )
        self.assertIn("if TT_MELEE_HERO_TALENTS and TT_IsDemonHunter(u) then", helper)

    def test_talent_switch_dialog_has_one_entry_and_explicit_confirm(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        dialog = runtime[
            runtime.index("function TT_RenderTalentSwitchDialog takes"):
            runtime.index("function TT_EligiblePointCount takes")
        ]

        self.assertIn("TT_SWITCH_BTN_COMMON", dialog)
        self.assertIn("TT_SWITCH_BTN_ILLIDAN", dialog)
        self.assertIn("TT_SWITCH_BTN_AGILITY", dialog)
        self.assertIn('"确认切换"', dialog)
        self.assertIn("call TT_SwitchSelectedTalentTree(p, treeKind)", dialog)

    def test_switch_resets_to_the_requested_master_before_reissuing_points(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        reset_start = runtime.index(
            "function TT_ResetTalentsForTarget takes"
        )
        reset_end = runtime.index("endfunction", reset_start)
        reset_body = runtime[reset_start:reset_end]
        switch_start = runtime.index("function TT_SwitchTalentTree takes")
        switch_end = runtime.index("endfunction", switch_start)
        switch_body = runtime[switch_start:switch_end]

        self.assertIn("call UnitRemoveAbility(u, talentId)", reset_body)
        self.assertIn(
            "call UnitAddAbility(u, targetTalentId)",
            reset_body,
        )
        self.assertLess(
            reset_body.index("call UnitAddAbility(u, targetTalentId)"),
            reset_body.index("set TT_PENDING_POINTS[heroIndex] = restorePoints"),
        )
        self.assertIn(
            "call TT_ResetTalentsForTarget(u, targetTalentId)",
            switch_body,
        )
        self.assertIn(
            "call TT_NotifyWarglaiveTreeChanged(u)",
            reset_body,
        )
        self.assertLess(
            reset_body.index("call TT_SyncTalentChildren(u)"),
            reset_body.index("call TT_NotifyWarglaiveTreeChanged(u)"),
        )
        self.assertIn("if treeKind == 1 then", switch_body)
        self.assertIn("elseif treeKind == 2 then", switch_body)
        self.assertIn("set targetTalentId = TT_AgilityTalentId(heroIndex)", switch_body)

    def test_tier_mapping_follows_the_installed_master(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        start = runtime.index("function TT_UnitTierNodeCode takes")
        end = runtime.index("endfunction", start)
        body = runtime[start:end]

        self.assertIn(
            "TT_UnitUsesDemonHunterTree(u, heroIndex)",
            body,
        )
        self.assertNotIn(
            "TT_MELEE_HERO_TALENTS and TT_IsDemonHunter(u) and tier < 4",
            body,
        )

    def test_agility_tree_objects_and_charge_contract_are_generated(self) -> None:
        entries = {
            str(entry["new"]): entry
            for entry in BUILDER.build_entries(
                melee_hero_talents=True,
                artifact_contract=True,
                item_synthesis=True,
                agility_talent_tree=True,
            )
        }

        for ident in (
            "QX00",
            "QX63",
            "T600",
            "T617",
            "T618",
            "T619",
            "T621",
            "T622",
            "T623",
            "T624",
            "T625",
            "T627",
            "T628",
            "T629",
            "T630",
            "T631",
            "T632",
            "T633",
            "T634",
            "T635",
            "T636",
            "T637",
        ):
            self.assertIn(ident, entries)

        for tier in range(BUILDER.TIER_COUNT):
            master = entries[BUILDER.agility_talent_id(0)]
            expected = ",".join(
                BUILDER.agility_node_id(tier, choice)
                for choice in range(BUILDER.CHOICES_PER_TIER)
            )
            self.assertIn(
                ("aabi", tier + 1, expected),
                [
                    (item[0], item[2], item[4])
                    for item in master["mods"]
                ],
            )

        self.assertEqual(entries["T627"]["old"], "AOws")
        self.assertEqual(entries["T628"]["old"], "AOws")
        self.assertEqual(entries["T629"]["old"], "AOws")
        self.assertEqual(entries["T630"]["old"], "AOws")
        self.assertEqual(entries["T633"]["old"], "AOws")

        def value(ident: str, field: str):
            return next(
                mod[4]
                for mod in entries[ident]["mods"]
                if mod[0] == field
            )

        self.assertIn(
            "距离基础值+200",
            value("T603", "aub1"),
        )
        self.assertEqual(
            value("T607", "atp1"),
            "雷影闪身",
        )
        self.assertIn(
            "眩晕时间+1秒",
            value("T606", "aub1"),
        )
        self.assertIn(
            "返还10点魔法",
            value("T609", "aub1"),
        )
        self.assertEqual(value("T628", "adur"), 2.5)
        self.assertEqual(value("T629", "adur"), 6.0)
        self.assertEqual(value("T630", "aare"), 150.0)
        self.assertEqual(value("T633", "aare"), 150.0)
        self.assertEqual(value("T634", "aare"), 10.0)
        self.assertEqual(value("T637", "aare"), 10.0)
        self.assertEqual(
            value("T610", "aart"),
            r"ReplaceableTextures\CommandButtons\BTNSylvanusWindRunner.blp",
        )
        self.assertEqual(
            value("T616", "aart"),
            r"ReplaceableTextures\CommandButtons\BTNUnbroken.blp",
        )
        self.assertEqual(value("T610", "atp1"), "狩猎")
        self.assertEqual(value("T616", "atp1"), "锐不可当")
        self.assertIn("距离上限提升至3000", value("T616", "aub1"))
        self.assertIn("额外增加2圈", value("T616", "aub1"))
        self.assertNotIn("距离上限提升至3000", value("T610", "aub1"))
        self.assertIn("攻击速度+200%", value("T615", "aub1"))
        self.assertIn("法术免疫", value("T615", "aub1"))
        self.assertEqual(
            BUILDER.ICON_TRUE_MAN,
            r"ReplaceableTextures\CommandButtons\BTNAvatarOn.blp",
        )
        self.assertEqual(
            value(BUILDER.agility_node_id(5, 0), "aart"),
            BUILDER.ICON_TRUE_MAN,
        )
        self.assertEqual(entries["T619"]["old"], "AOae")
        self.assertEqual(value("T619", "Oae2"), 2.0)
        self.assertEqual(value("T619", "aart"), BUILDER.ICON_TRUE_MAN)
        self.assertEqual(value("T619", "arar"), BUILDER.ICON_TRUE_MAN)
        self.assertEqual(
            value("T619", "abuf"),
            BUILDER.AGILITY_FINISH_BUFF_ID,
        )
        self.assertEqual(value("T619", "aare"), 1.0)
        self.assertEqual(value("T619", "atar"), "self")
        self.assertEqual(entries["T625"]["old"], "Amim")
        finish_buffs = {
            str(entry["new"]): entry
            for entry in BUILDER.agility_finish_buff_entries()
        }
        self.assertIn(BUILDER.AGILITY_FINISH_BUFF_ID, finish_buffs)
        finish_buff_mods = {
            mod[0]: mod[4]
            for mod in finish_buffs[BUILDER.AGILITY_FINISH_BUFF_ID]["mods"]
        }
        self.assertEqual(
            finish_buff_mods["fart"],
            BUILDER.ICON_TRUE_MAN,
        )
        self.assertEqual(finish_buff_mods["fnam"], "真男人")
        self.assertEqual(finish_buff_mods["ftip"], "真男人")
        self.assertEqual(
            finish_buff_mods["fube"],
            "攻击速度+200%，法术免疫。",
        )
        self.assertNotIn("不能", value("T610", "aub1"))
        self.assertNotIn("不能", value("T616", "aub1"))
        self.assertNotIn("不增加", value("T616", "aub1"))
        self.assertEqual(value("T613", "aart"), BUILDER.ICON_CRIT)
        self.assertEqual(value("T617", "aart"), BUILDER.ICON_GLAIVE)
        self.assertEqual(
            value("T113", "aart"),
            BUILDER.ICON_CRIT_ALTERNATE,
        )
        self.assertEqual(
            value("T116", "aart"),
            BUILDER.ICON_GLAIVE_ALTERNATE,
        )

    def test_agility_charge_modifiers_are_runtime_gated(self) -> None:
        warglaive = (ROOT / "scripts" / "warglaive" / "f.j").read_text(
            encoding="utf-8"
        )
        warglaive_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        for node in (
            "T600",
            "T603",
            "T605",
            "T606",
            "T609",
            "T610",
            "T612",
            "T615",
            "T616",
        ):
            self.assertIn("'%s'" % node, warglaive)
        self.assertIn(
            "set chargeDamage = 40.0 + I2R(GetHeroAgi(caster, true)) * 1.5",
            warglaive,
        )
        self.assertIn(
            "set chargeDamage = chargeDamage + I2R(GetHeroAgi(caster, true)) * 2.0",
            warglaive,
        )
        self.assertIn(
            "GetUnitState(caster, UNIT_STATE_MANA) + I2R(hitCount) * 10.0",
            warglaive,
        )
        self.assertIn(
            "cooldownRemaining - I2R(hitCount)",
            warglaive,
        )
        self.assertNotIn("if hitCount > 4 then", warglaive)
        self.assertIn(
            "WGL_CHARGE_BASE_DISTANCE + 200.0",
            warglaive,
        )
        self.assertIn(
            "RMaxBJ(450.0, 400.0 + I2R(GetHeroAgi(caster, true)) * 8.0)",
            warglaive,
        )
        self.assertIn("set stunAbility = 'T628'", warglaive)
        self.assertIn("set stunAbility = 'T629'", warglaive)
        self.assertIn("set WGL_TREE_BREAKING[i] = false", warglaive)
        self.assertIn("if WGL_AgilityNode(u, 'T616') then", warglaive)
        self.assertIn(
            "function WGL_HuntingRequiredLaps takes unit caster returns integer",
            warglaive,
        )
        self.assertIn("function WGL_BeginHuntingOrbit takes", warglaive)
        self.assertIn("function WGL_HuntingTick takes", warglaive)
        self.assertIn("WGL_HUNTING_MAX_RADIUS = 160.0", warglaive_globals)
        self.assertIn("WGL_HUNTING_MIN_RADIUS = 80.0", warglaive_globals)
        self.assertIn(
            "WGL_HUNTING_CONTACT_SCAN_RADIUS = 320.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_CONTACT_PADDING = 8.0",
            warglaive_globals,
        )
        self.assertIn(
            'WGL_DAMAGE_LOG_FILE = "ALAS-WarglaiveDamageLog.txt"',
            warglaive_globals,
        )
        self.assertIn("WGL_DAMAGE_LOG_SIZE = 512", warglaive_globals)
        self.assertIn(
            "WGL_DAMAGE_LOG_FLUSH_DELAY = 0.75",
            warglaive_globals,
        )
        damage_log = warglaive[
            warglaive.index("function WGL_WriteDamageLog takes"):
            warglaive.index("function WGL_LogRoute takes")
        ]
        self.assertIn("if not WGL_ROUTE_DEBUG then", damage_log)
        self.assertIn("call PreloadGenClear()", damage_log)
        self.assertIn("call PreloadGenStart()", damage_log)
        self.assertIn("call Preload(WGL_DAMAGE_LOG_LINES[index])", damage_log)
        self.assertIn("call PreloadGenEnd(WGL_DAMAGE_LOG_FILE)", damage_log)
        self.assertIn("WGL_DAMAGE_LOG_FLUSH_DELAY", damage_log)
        self.assertIn(
            "BlzGetUnitIntegerField(victim, UNIT_IF_DEFENSE_TYPE)",
            damage_log,
        )
        self.assertIn("BlzGetUnitArmor(victim)", damage_log)
        self.assertIn("before=", damage_log)
        self.assertIn("after=", damage_log)
        self.assertIn("delta=", damage_log)
        self.assertIn("attack=HERO damage=NORMAL", damage_log)
        self.assertIn("event=DAMAGE phase=", damage_log)
        self.assertIn(
            "call WGL_FlushDamageLog()",
            warglaive[
                warglaive.index("function WGL_FinishCharge takes"):
                warglaive.index("function WGL_CancelChargeForUnit takes")
            ],
        )
        self.assertIn("function WGL_ChooseHuntingRadius takes", warglaive)
        self.assertIn("event=HUNTING_START radius=", warglaive)
        self.assertIn("event=HUNTING_SKIP reason=NO_CLEAR_RADIUS", warglaive)
        self.assertIn(
            "call WGL_RefreshHuntingStun(caster, victim)",
            warglaive,
        )

        orbit = warglaive[
            warglaive.index("function WGL_PointSegmentDistanceSquared takes"):
            warglaive.index("function WGL_BeginHuntingOrbit takes")
        ]
        self.assertNotIn("WGL_AddChargeStack", orbit)
        self.assertIn("local boolean treeBreaking = WGL_AgilityNode(caster, 'T616')", orbit)
        self.assertIn("call WGL_BreakTreesOnPath(previousX, previousY, nextX, nextY)", orbit)
        self.assertIn("WGL_RouteSegmentClear(previousX, previousY, nextX, nextY)", orbit)
        self.assertNotIn("hitCount", orbit)
        self.assertNotIn("damageTick", orbit)
        self.assertIn(
            "call WGL_HuntingOrbitCollisions(timerId, caster, previousX, previousY, nextX, nextY, damage, damageRadius, hitGroup, lapHits)",
            orbit,
        )
        self.assertIn(
            'call WGL_DealChargeDamage("HUNTING", timerId, caster, victim, damage)',
            orbit,
        )
        self.assertIn(
            'call WGL_DealChargeDamage("CHARGE", timerId, caster, victim, damage)',
            warglaive,
        )
        self.assertIn(
            "set applied = UnitDamageTarget(caster, victim, damage, true, false, ATTACK_TYPE_HERO, DAMAGE_TYPE_NORMAL, WEAPON_TYPE_WHOKNOWS)",
            warglaive,
        )
        self.assertEqual(
            warglaive.count(
                "set applied = UnitDamageTarget(caster, victim, damage, true, false, "
                "ATTACK_TYPE_HERO, DAMAGE_TYPE_NORMAL, "
                "WEAPON_TYPE_WHOKNOWS)"
            ),
            1,
        )
        self.assertNotIn(
            "call UnitDamageTarget(caster, victim, damage, true, false, "
            "ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, "
            "WEAPON_TYPE_WHOKNOWS)",
            warglaive,
        )
        self.assertIn(
            "call GroupEnumUnitsInRange(WGL_CHARGE_CANDIDATE_GROUP, midpointX, midpointY, scanRadius, null)",
            orbit,
        )
        self.assertIn(
            "return casterCollision + victimCollision + "
            "WGL_HUNTING_CONTACT_PADDING + contactBonus",
            warglaive,
        )
        self.assertIn(
            "set distanceSquared = WGL_PointSegmentDistanceSquared(GetUnitX(victim), GetUnitY(victim), previousX, previousY, nextX, nextY)",
            orbit,
        )
        self.assertIn(
            "if distanceSquared <= contactRadius * contactRadius then",
            orbit,
        )
        self.assertIn(
            "if WGL_IsChargeTarget(caster, victim) and not IsUnitInGroup(victim, lapHits) then",
            orbit,
        )
        self.assertIn("set lapDistance = lapDistance + actualStep", orbit)
        self.assertIn("set lap = lap + 1", orbit)
        self.assertIn("call GroupClear(lapHits)", orbit)
        self.assertIn(
            "function WGL_FindHuntingInnerTarget takes unit caster, "
            "real centerX, real centerY, real orbitRadius, "
            "real damageRadius returns unit",
            warglaive,
        )
        self.assertIn(
            "function WGL_HuntingInnerTargetValid takes unit caster, "
            "unit victim, real centerX, real centerY, "
            "real orbitRadius, real damageRadius returns boolean",
            warglaive,
        )
        self.assertIn(
            "function WGL_HuntingSetReturnState takes integer timerId, "
            "unit caster, real centerX, real centerY returns nothing",
            warglaive,
        )
        self.assertIn(
            'call WGL_LogRoute("event=HUNTING_DIVE lap="',
            orbit,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 77, 1)",
            orbit,
        )
        self.assertIn(
            "if diveState == 0 then\n"
            "        set remaining = RMaxBJ(0.0, remaining - actualStep)",
            orbit,
        )
        self.assertIn(
            "set actualStep = radialStep",
            orbit,
        )
        self.assertIn(
            "set radialStep = RMinBJ(moveStep, desiredRadius - radius)",
            orbit,
        )
        self.assertIn(
            "set radius = radius + radialStep",
            orbit,
        )
        self.assertIn(
            "set nextX = centerX + radius * Cos(radialAngle)",
            orbit,
        )
        self.assertIn(
            "set nextY = centerY + radius * Sin(radialAngle)",
            orbit,
        )
        self.assertIn(
            "set orbitAngle = radialAngle",
            orbit,
        )
        self.assertNotIn(
            "set orbitAngle = radialAngle + 1.5707963268",
            orbit,
        )
        self.assertIn(
            "set movementAngle = orbitAngle + bj_PI * 0.5",
            orbit,
        )
        self.assertNotIn("set radius = desiredRadius", orbit)
        self.assertIn(
            "set minimumDistance = orbitRadius + "
            "2.0 * bj_PI * orbitRadius",
            warglaive,
        )
        self.assertIn(
            "set circumference = 2.0 * bj_PI * desiredRadius",
            orbit,
        )
        self.assertIn(
            "if lap < WGL_HuntingRequiredLaps(caster) then",
            orbit,
        )
        self.assertIn("event=HUNTING_EXTEND lap=", orbit)
        self.assertIn(
            "2.0 * bj_PI * desiredRadius - lapDistance + 0.001",
            orbit,
        )
        hunting_runtime = warglaive[
            warglaive.index("function WGL_HuntingRadiusClear takes"):
            warglaive.index("function WGL_ChargeTick takes")
        ]
        self.assertNotIn("6.2831853072", hunting_runtime)
        required_laps = warglaive[
            warglaive.index("function WGL_HuntingRequiredLaps takes"):
            warglaive.index("function WGL_RefreshHuntingStun takes")
        ]
        self.assertIn(
            "if WGL_AgilityNode(caster, 'T616') then",
            required_laps,
        )
        self.assertIn("return 3", required_laps)
        self.assertIn("return 1", required_laps)
        begin = warglaive[
            warglaive.index("function WGL_BeginHuntingOrbit takes"):
            warglaive.index("function WGL_ChargeTick takes")
        ]
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 71, 0)",
            begin,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 72, 0.0)",
            begin,
        )
        self.assertIn(
            "call SaveReal(WGL_CHARGE_HT, timerId, 64, 0.0)",
            begin,
        )
        self.assertNotIn("call SetUnitX(", begin)
        self.assertNotIn("call SetUnitY(", begin)
        self.assertIn(
            "call SaveGroupHandle(WGL_CHARGE_HT, timerId, 75, CreateGroup())",
            begin,
        )
        self.assertIn(
            "call WGL_CancelChargeRuntimeWatchdog(timerId)",
            begin,
        )
        charge = warglaive[
            warglaive.index("function WGL_OnChargePoint takes"):
            warglaive.index("function WGL_OnChargeOrder takes")
        ]
        self.assertIn(
            "if WGL_AgilityNode(caster, 'T616') then",
            charge,
        )
        self.assertIn(
            "set chargeDistanceCap = WGL_CHARGE_MAX_DISTANCE",
            charge,
        )
        self.assertNotIn(
            "if WGL_AgilityNode(caster, 'T610') then\n"
            "                set chargeDistance",
            charge,
        )
        self.assertIn(
            "call WGL_ApplyAgilityFinish(caster)",
            warglaive,
        )
        finish_window = warglaive[
            warglaive.index("function WGL_ExpireAgilityFinish takes"):
            warglaive.index("function WGL_CooldownClockTick takes")
        ]
        self.assertIn("call UnitAddAbility(u, 'T619')", finish_window)
        self.assertIn("call BlzUnitHideAbility(u, 'T619', true)", finish_window)
        self.assertIn("call UnitAddAbility(u, 'T625')", finish_window)
        self.assertIn("call BlzUnitHideAbility(u, 'T625', true)", finish_window)
        self.assertIn("call UnitRemoveAbility(u, 'T619')", finish_window)
        self.assertIn("call UnitRemoveAbility(u, 'B660')", finish_window)
        self.assertIn("call UnitRemoveAbility(u, 'T625')", finish_window)
        self.assertIn("call TimerStart(t, 3.0, false", finish_window)


if __name__ == "__main__":
    unittest.main()
