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

    def test_tree_switch_button_is_enabled_by_any_multiple_tree_setup(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        create = runtime[
            runtime.index("function TT_CreateTalentTreeSwitchButton takes"):
            runtime.index("function TT_EligiblePointCount takes")
        ]
        self.assertIn(
            "if not TT_MELEE_HERO_TALENTS and not TT_AGILITY_TALENT_TREE then",
            create,
        )
        with tempfile.TemporaryDirectory() as temp:
            target = TALENT._render_script(
                Path(temp),
                10,
                "B64D",
                True,
                TALENT.TALENT_TREE_CLASSIC,
                tree_switch_commands=False,
                agility_talent_tree=False,
            )
            globals_text = (target / "g.j").read_text(encoding="utf-8")
        self.assertIn(
            "boolean TT_MELEE_HERO_TALENTS = true",
            globals_text,
        )
        self.assertIn(
            "boolean TT_AGILITY_TALENT_TREE = false",
            globals_text,
        )

    def test_tree_switch_button_uses_simplebutton_to_avoid_cursor_jump(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        create = runtime[
            runtime.index("function TT_CreateTalentTreeSwitchButton takes"):
            runtime.index("function TT_EligiblePointCount takes")
        ]
        self.assertIn(
            '"SIMPLEBUTTON", "ALASTalentTreeSwitchFrame"',
            create,
        )
        self.assertIn(
            "BlzGetOriginFrame(ORIGIN_FRAME_GAME_UI, 0)",
            create,
        )
        self.assertIn(
            'BlzCreateFrameByType("SIMPLEBUTTON", '
            '"ALASTalentTreeSwitchFrame", gameUi, '
            '"CommandButtonTemplate", 0)',
            create,
        )
        self.assertIn(
            'BlzCreateFrameByType("TEXT", '
            '"ALASTalentTreeSwitchLabel", gameUi, "", 0)',
            create,
        )
        self.assertIn(
            'BlzCreateFrameByType("BACKDROP", '
            '"ALASTalentTreeSwitchIcon", gameUi, "", 0)',
            create,
        )
        self.assertIn("BlzFrameSetAllPoints(iconFrame, buttonFrame)", create)
        self.assertNotIn(
            'BlzCreateFrameByType("GLUEBUTTON"',
            create,
        )
        self.assertNotIn("ScoreScreenTabButtonTemplate", create)
        self.assertIn(
            "BlzFrameSetAbsPoint(buttonFrame, FRAMEPOINT_CENTER, 0.135, 0.189)",
            create,
        )
        self.assertIn(
            "BlzTriggerRegisterFrameEvent(TT_TREE_SWITCH_FRAME_TRIGGER, "
            "buttonFrame, FRAMEEVENT_CONTROL_CLICK)",
            create,
        )
        self.assertIn("BlzFrameSetAlpha(iconFrame, 80)", create)
        self.assertNotIn(
            "BlzFrameSetTexture(buttonFrame,",
            create,
        )
        self.assertIn("BlzFrameSetEnable(buttonFrame, false)", create)

    def test_tree_switch_frame_api_has_pjass_compat_stubs(self) -> None:
        compat = (
            INJECTOR / "reforged_compat.j"
        ).read_text(encoding="utf-8")

        for declaration in (
            "type framepointtype extends handle",
            "type frameeventtype extends handle",
            "constant native ConvertFramePointType takes integer i returns framepointtype",
            "constant native ConvertFrameEventType takes integer i returns frameeventtype",
            "constant originframetype ORIGIN_FRAME_GAME_UI = ConvertOriginFrameType(0)",
            "constant framepointtype FRAMEPOINT_TOPLEFT = ConvertFramePointType(0)",
            "constant framepointtype FRAMEPOINT_CENTER = ConvertFramePointType(4)",
            "constant frameeventtype FRAMEEVENT_CONTROL_CLICK = ConvertFrameEventType(1)",
            "function BlzCreateFrameByType takes string typeName, string name, framehandle owner, string inherits, integer createContext returns framehandle",
            "function BlzFrameSetPoint takes framehandle frame, framepointtype point, framehandle relative, framepointtype relativePoint, real x, real y returns nothing",
            "function BlzFrameSetAbsPoint takes framehandle frame, framepointtype point, real x, real y returns nothing",
            "function BlzFrameSetAllPoints takes framehandle frame, framehandle relative returns nothing",
            "function BlzFrameSetEnable takes framehandle frame, boolean enabled returns nothing",
            "function BlzFrameSetAlpha takes framehandle frame, integer alpha returns nothing",
            "function BlzFrameSetTexture takes framehandle frame, string texFile, integer flag, boolean blend returns nothing",
            "function BlzFrameSetScale takes framehandle frame, real scale returns nothing",
            "function BlzFrameSetSize takes framehandle frame, real width, real height returns nothing",
            "function BlzFrameSetText takes framehandle frame, string text returns nothing",
            "function BlzTriggerRegisterFrameEvent takes trigger whichTrigger, framehandle frame, frameeventtype eventId returns event",
        ):
            self.assertIn(declaration, compat)

    def test_tree_switch_button_refreshes_from_selection_and_backpacks(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        selected = runtime[
            runtime.index(
                "function TT_SingleSwitchableSelectedHero takes"
            ):
            runtime.index("function TT_TreeKindShortName takes")
        ]
        refresh = runtime[
            runtime.index(
                "function TT_RefreshTalentTreeSwitchButtonForPlayer takes"
            ):
            runtime.index("function TT_RefreshTalentTreeSwitchButton takes")
        ]
        self.assertIn("call GroupEnumUnitsSelected(selected, p, null)", selected)
        self.assertIn(
            "if TT_IsTalentHero(u) then",
            selected,
        )
        self.assertIn("if TT_CanSwitchTalentTree(u) then", selected)
        self.assertIn("if heroes != 1 or eligible != 1 then", selected)
        self.assertIn("set found = null", selected)
        self.assertIn(
            "call BlzFrameSetEnable(TT_TREE_SWITCH_FRAME, true)",
            refresh,
        )
        self.assertIn(
            "call BlzFrameSetEnable(TT_TREE_SWITCH_FRAME, false)",
            refresh,
        )
        self.assertIn(
            "call BlzFrameSetAlpha(TT_TREE_SWITCH_ICON, 80)",
            refresh,
        )
        self.assertIn(
            "call BlzFrameSetAlpha(TT_TREE_SWITCH_ICON, 255)",
            refresh,
        )
        init_start = runtime.index(
            "function TT_Init takes nothing returns nothing"
        )
        init = runtime[
            init_start:runtime.index("endfunction", init_start)
        ]
        self.assertIn(
            "EVENT_PLAYER_UNIT_SELECTED)",
            init,
        )
        self.assertIn(
            "EVENT_PLAYER_UNIT_DESELECTED)",
            init,
        )

    def test_tree_switch_button_dialog_filters_targets_and_rechecks_hero(
        self,
    ) -> None:
        runtime = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        render = runtime[
            runtime.index("function TT_RenderTalentSwitchDialog takes"):
            runtime.index("function TT_ClearTalentSwitchDialogState takes")
        ]
        self.assertIn("if TT_SWITCH_SINGLE_ONLY[playerId] then", render)
        self.assertIn("if currentKind != 0", render)
        self.assertIn("if currentKind != 1", render)
        self.assertIn("if currentKind != 2", render)
        self.assertIn(
            "TT_TreeKindAvailableForUnit(target, 1) then",
            render,
        )
        self.assertIn(
            "TT_TreeKindAvailableForUnit(target, 2) then",
            render,
        )
        dialog = runtime[
            runtime.index("function TT_OnTalentSwitchDialog takes"):
            runtime.index("function TT_ShowTalentSwitchDialog takes")
        ]
        self.assertIn(
            "set selectedHero = TT_SingleSwitchableSelectedHero(p)",
            dialog,
        )
        self.assertIn(
            "if target == null or selectedHero != target then",
            dialog,
        )
        self.assertIn("call TT_ClearTalentSwitchDialogState(playerId)", dialog)
        self.assertIn(
            "call TT_RefreshTalentTreeSwitchButtonForPlayer(p)",
            dialog,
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
        self.assertNotIn("3000", value("T616", "aub1"))
        self.assertIn("沿冲锋方向被撞飞", value("T616", "aub1"))
        self.assertIn("撞上树木、建筑或不可通行地形时", value("T616", "aub1"))
        self.assertIn("树木会被撞断", value("T616", "aub1"))
        self.assertIn("本次冲锋伤害50%", value("T616", "aub1"))
        self.assertIn("直接撞死的敌人有30%概率尸体爆炸", value("T616", "aub1"))
        self.assertIn(
            "对周围200范围内的敌人造成本次冲锋伤害50%的伤害",
            value("T616", "aub1"),
        )
        self.assertIn("额外增加2次追击", value("T616", "aub1"))
        self.assertNotIn("环绕", value("T610", "aub1"))
        self.assertNotIn("环绕", value("T616", "aub1"))
        self.assertIn("500范围内评估可到达的追击路线", value("T610", "aub1"))
        self.assertIn("主冲锋正常结束后", value("T610", "aub1"))
        self.assertIn("自动追加1次追击冲锋", value("T610", "aub1"))
        self.assertIn(
            "优先穿过更多本次尚未命中的敌人",
            value("T610", "aub1"),
        )
        self.assertIn(
            "会选择具备转向空间的开阔位置",
            value("T610", "aub1"),
        )
        self.assertNotIn("优先选择本次尚未追击过的敌人", value("T610", "aub1"))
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
            "function WGL_HuntingRequiredPursuits takes unit caster "
            "returns integer",
            warglaive,
        )
        self.assertIn("function WGL_BeginHuntingPursuit takes", warglaive)
        self.assertIn("function WGL_HuntingTick takes", warglaive)
        self.assertIn("WGL_HUNTING_STEP = 20.0", warglaive_globals)
        self.assertIn("WGL_HUNTING_INTERVAL = 0.02", warglaive_globals)
        self.assertIn(
            "WGL_HUNTING_MIN_TURN_RADIUS = 120.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_MAX_TURN_RADIUS = 160.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_PATH_SAMPLE_DISTANCE = 20.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_MAX_PATH_LENGTH = 1000.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_PASSTHROUGH_DISTANCE = 20.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_ASTAR_MAX_NODES = 768",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_ASTAR_SLICE_NODES = 96",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_ASTAR_MAX_ATTEMPTS = 2",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_FALLBACK_MAX_LOCAL_CANDIDATES = 1",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_PIVOT_TICKS = 9",
            warglaive_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_ROUND_OUTER_CANDIDATES = 0",
            warglaive_globals,
        )
        self.assertIn(
            "boolean WGL_HUNTING_ROUND_OUTER_ONLY = false",
            warglaive_globals,
        )
        self.assertIn(
            "boolean WGL_HUNTING_PATH_NEEDS_PIVOT = false",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_REJECTED_PARENT = -1",
            warglaive_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_ROUND_CANDIDATES = 0",
            warglaive_globals,
        )
        self.assertIn(
            "integer WGL_HUNTING_ROUND_ASTAR_ATTEMPTS = 0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_CONTACT_SCAN_RADIUS = 320.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_NEARBY_TARGET_RADIUS = 500.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_FALLBACK_TARGET_RADIUS = 700.0",
            warglaive_globals,
        )
        self.assertIn(
            "real WGL_HUNTING_ROUND_TARGET_RADIUS = 0.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_LANDING_CLEARANCE = 32.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_LANDING_BACKOFF_STEP = 32.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_LANDING_MAX_OFFSET = 96.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_CONTACT_RELEASE_MARGIN = 16.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_HEIGHT = 120.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_HEIGHT_STEP = 24.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_FOLLOW_TICKS = 25",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_LIFESPAN = 1.80",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_FADE_POINT = 1.20",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_HUNTING_MARKER_RISE_SPEED = 0.02",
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
        hunting_runtime = warglaive[
            warglaive.index("function WGL_HuntingAngleDelta takes"):
            warglaive.index("function WGL_ChargeTick takes")
        ]
        self.assertNotIn("ChooseHuntingRadius", hunting_runtime)
        self.assertNotIn("HuntingOrbitCollisions", hunting_runtime)
        self.assertNotIn("FindHuntingInnerTarget", hunting_runtime)
        self.assertNotIn("HUNTING_DIVE", hunting_runtime)
        self.assertNotIn("HUNTING_EXTEND", hunting_runtime)
        self.assertNotIn("WGL_HasHuntingTargetNearby", hunting_runtime)
        self.assertIn(
            "if target == caster or GetWidgetLife(target) <= 0.405 then",
            warglaive,
        )
        self.assertIn(
            "GroupEnumUnitsInRange(scan, WGL_HUNTING_PLAN_START_X, "
            "WGL_HUNTING_PLAN_START_Y, searchRadius, null)",
            hunting_runtime,
        )
        self.assertIn(
            "set dx = GetUnitX(victim) - WGL_HUNTING_PLAN_START_X",
            hunting_runtime,
        )
        self.assertIn("not IsUnitInGroup(victim, markedTargets)", hunting_runtime)
        self.assertIn("victim == previousTarget", hunting_runtime)
        self.assertIn(
            "local real bestDistanceSquared = -1.0",
            hunting_runtime,
        )
        self.assertIn(
            "set betterDistance = preferFarthest and "
            "distanceSquared > bestDistanceSquared",
            hunting_runtime,
        )
        self.assertIn(
            "if not preferFarthest and (best == null or "
            "distanceSquared < bestDistanceSquared) then",
            hunting_runtime,
        )
        self.assertIn(
            "priority == bestPriority and betterDistance",
            hunting_runtime,
        )
        self.assertIn(
            "WGL_HuntingChooseTarget(caster, markedTargets, previousTarget, "
            "huntingRadius, true)",
            hunting_runtime,
        )
        self.assertIn(
            "WGL_HuntingChooseTarget(caster, markedTargets, previousTarget, "
            "fallbackRadius, false)",
            hunting_runtime,
        )
        self.assertIn(
            "if WGL_IsHuntingTarget(caster, victim) and not "
            "HaveSavedInteger(WGL_CHARGE_HT, "
            "WGL_HUNTING_REJECTED_PARENT, GetHandleId(victim)) then",
            hunting_runtime,
        )
        self.assertIn(
            "function WGL_IsHuntingTarget takes unit caster, unit target "
            "returns boolean",
            warglaive,
        )
        self.assertIn(
            "if GetPlayerId(GetOwningPlayer(target)) == "
            "PLAYER_NEUTRAL_PASSIVE then",
            warglaive,
        )
        self.assertIn(
            "if not WGL_IsHuntingTarget(caster, victim) then",
            hunting_runtime,
        )
        self.assertIn(
            "if WGL_HuntingFindPath(caster, startX, startY, startAngle, "
            "targetX, targetY, treeBreaking, releaseDistance, "
            "not WGL_HUNTING_ROUND_OUTER_ONLY) then",
            hunting_runtime,
        )
        self.assertIn("if releaseDistance > 0.0 then", hunting_runtime)
        self.assertIn(
            "WGL_HuntingFindPath(caster, startX, startY, startAngle, "
            "targetX, targetY, treeBreaking, 0.0, "
            "not WGL_HUNTING_ROUND_OUTER_ONLY)",
            hunting_runtime,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 81, 1)",
            hunting_runtime,
        )
        self.assertIn(
            "event=HUNTING_TARGET_SKIP reason=NO_PATH candidate=",
            hunting_runtime,
        )
        self.assertIn("releaseDistance=", hunting_runtime)
        self.assertIn(
            "function WGL_HuntingTargetWithinReleaseDistance takes",
            hunting_runtime,
        )
        self.assertIn(
            "WGL_HuntingContactRadius(caster, victim, damageRadius) + "
            "WGL_HUNTING_CONTACT_RELEASE_MARGIN",
            hunting_runtime,
        )
        self.assertIn(
            "if WGL_HuntingTargetWithinReleaseDistance(caster, target, "
            "damageRadius, startX, startY) then",
            hunting_runtime,
        )
        self.assertIn(
            "function WGL_HuntingPathReleasesTarget takes",
            hunting_runtime,
        )
        self.assertIn(
            "if candidateLength > 0.0 and (releaseDistance <= 0.0 or "
            "WGL_HuntingPathReleasesTarget(targetX, targetY, releaseDistance)) then",
            hunting_runtime,
        )
        self.assertIn("event=HUNTING_SKIP reason=NO_TARGET radius=", hunting_runtime)
        self.assertIn("event=HUNTING_START pursuit=", hunting_runtime)
        self.assertIn("contactReleased=", hunting_runtime)
        self.assertIn("releaseFallback=", hunting_runtime)
        self.assertIn("event=HUNTING_RELEASE pursuit=", hunting_runtime)
        self.assertIn("event=HUNTING_STOP reason=PATH_BLOCKED", hunting_runtime)
        self.assertIn(
            "function WGL_HuntingShowSegmentMarker takes",
            hunting_runtime,
        )
        self.assertIn(
            'call SetTextTagText(marker, "追击" + I2S(pursuit) + "/" + '
            'I2S(totalPursuits) + suffix, size)',
            hunting_runtime,
        )
        self.assertIn("set suffix = \"!\"", hunting_runtime)
        self.assertIn(
            "call SetTextTagColor(marker, 255, green, blue, 255)",
            hunting_runtime,
        )
        self.assertIn(
            "call SetTextTagLifespan(marker, "
            "WGL_HUNTING_MARKER_LIFESPAN)",
            hunting_runtime,
        )
        self.assertIn(
            "call SetTextTagFadepoint(marker, "
            "WGL_HUNTING_MARKER_FADE_POINT)",
            hunting_runtime,
        )
        self.assertIn(
            "call SetTextTagVisibility(marker, "
            "GetLocalPlayer() == GetOwningPlayer(caster))",
            hunting_runtime,
        )
        self.assertIn(
            "call SaveTextTagHandle(WGL_CHARGE_HT, timerId, "
            "82 + pursuit - 1, marker)",
            hunting_runtime,
        )
        self.assertIn(
            "call WGL_HuntingShowSegmentMarker(timerId, caster, "
            "completed + 1, WGL_HuntingRequiredPursuits(caster))",
            hunting_runtime,
        )
        self.assertIn(
            "local boolean releaseFallback",
            hunting_runtime,
        )
        self.assertIn(
            "set releaseFallback = "
            "WGL_HUNTING_BEST_RELEASE_FALLBACK",
            hunting_runtime,
        )
        self.assertIn(
            "if WGL_HUNTING_BEST_RELEASE_FALLBACK then",
            hunting_runtime,
        )
        plan_next = warglaive[
            warglaive.index("function WGL_HuntingPlanNext takes"):
            warglaive.index("function WGL_HuntingCompleteSegment takes")
        ]
        self.assertLess(
            plan_next.index("event=HUNTING_SKIP reason=NO_TARGET radius="),
            plan_next.index("call WGL_HuntingShowSegmentMarker("),
        )
        self.assertIn(
            "function WGL_HuntingAppendPassThrough takes",
            hunting_runtime,
        )
        self.assertLess(
            hunting_runtime.index(
                "WGL_HuntingAppendPassThrough(caster, startX, startY, "
                "targetX, targetY, treeBreaking)"
            ),
            hunting_runtime.index(
                "call WGL_HuntingEvaluateRouteHits("
            ),
        )
        self.assertNotIn("call WGL_HuntingAppendPassThrough(", plan_next)
        self.assertIn(
            "WGL_HUNTING_PATH_X[index] - targetX",
            hunting_runtime,
        )
        self.assertIn(
            "WGL_HUNTING_PASSTHROUGH_DISTANCE",
            hunting_runtime,
        )
        self.assertIn(
            "function WGL_HuntingUpdateSegmentMarkers takes",
            hunting_runtime,
        )
        self.assertIn(
            "call SetTextTagVelocity(marker, 0.0, "
            "WGL_HUNTING_MARKER_RISE_SPEED)",
            hunting_runtime,
        )
        self.assertIn(
            "if totalLength > WGL_HUNTING_MAX_PATH_LENGTH + 0.5 then",
            hunting_runtime,
        )
        self.assertIn(
            "function WGL_HuntingTryConnectionPath takes",
            hunting_runtime,
        )
        self.assertIn(
            "function WGL_HuntingBuildDirectGuides takes",
            hunting_runtime,
        )
        self.assertIn(
            "function WGL_HuntingBuildAStarGuides takes",
            hunting_runtime,
        )
        self.assertIn(
            "set WGL_PATH_RESULT_X[count] = ModuloInteger("
            "current, WGL_PATH_WIDTH) + WGL_PATH_MIN_X",
            hunting_runtime,
        )
        self.assertIn(
            "set appendGuide = index == 0 or "
            "guideDistanceSquared >= 4096.0",
            hunting_runtime,
        )
        self.assertIn(
            "if stepX != nextX or stepY != nextY then",
            hunting_runtime,
        )
        self.assertIn("local integer radiusIndex = 0", hunting_runtime)
        self.assertIn("exitwhen radiusIndex >= 3", hunting_runtime)
        self.assertIn("set turnRadius = 120.0", hunting_runtime)
        self.assertIn("set turnRadius = 60.0", hunting_runtime)
        self.assertIn("set turnRadius = 30.0", hunting_runtime)
        self.assertIn(
            "set radiusIndex = radiusIndex + 1",
            hunting_runtime,
        )
        self.assertIn(
            "function WGL_HuntingTryAStarFallback takes",
            hunting_runtime,
        )
        self.assertIn(
            "WGL_HUNTING_ROUND_ASTAR_ATTEMPTS >= "
            "WGL_HUNTING_ASTAR_MAX_ATTEMPTS",
            hunting_runtime,
        )
        self.assertIn(
            "set WGL_HUNTING_ROUND_ASTAR_ATTEMPTS = "
            "WGL_HUNTING_ROUND_ASTAR_ATTEMPTS + 1",
            hunting_runtime,
        )
        self.assertIn(
            "event=HUNTING_ASTAR_SKIP reason=ROUND_BUDGET candidate=",
            hunting_runtime,
        )
        self.assertIn(
            "WGL_AStarBeginExact(startX, startY, targetX, targetY, "
            "WGL_PATH_BOUND_MARGIN, 0, WGL_HUNTING_ASTAR_MAX_NODES)",
            hunting_runtime,
        )
        self.assertIn(
            "WGL_AStarStepExact(WGL_HUNTING_ASTAR_SLICE_NODES)",
            hunting_runtime,
        )
        self.assertIn(
            "set waypointCount = WGL_HuntingBuildAStarGuides("
            "startX, startY, targetX, targetY)",
            hunting_runtime,
        )
        self.assertIn(
            "set waypointCount = WGL_HuntingBuildDirectGuides("
            "startX, startY, targetX, targetY)",
            hunting_runtime,
        )
        self.assertIn(
            "if WGL_ROUTE_ACTIVE_JOB != null or "
            "WGL_ROUTE_JOB_QUEUE_COUNT > 0 then",
            hunting_runtime,
        )
        self.assertIn(
            "WGL_ROUTE_PATH_LENGTH + WGL_HUNTING_PATH_LENGTH <= "
            "WGL_HUNTING_MAX_PATH_LENGTH + 0.5",
            hunting_runtime,
        )
        self.assertIn(
            "event=HUNTING_ASTAR_ROUTE radius=",
            hunting_runtime,
        )
        self.assertIn(
            "event=HUNTING_ASTAR_SKIP reason=NO_GRID_PATH",
            hunting_runtime,
        )
        self.assertIn(
            "event=HUNTING_ASTAR_SKIP reason=NO_SMOOTH_ROUTE",
            hunting_runtime,
        )
        self.assertIn("partial=\" + R2S(WGL_ROUTE_PATH_LENGTH)", hunting_runtime)
        self.assertIn(
            "remaining=\" + R2S(RMaxBJ(0.0, "
            "WGL_HUNTING_MAX_PATH_LENGTH - WGL_ROUTE_PATH_LENGTH))",
            hunting_runtime,
        )
        self.assertIn(
            "elapsed=\" + R2S(WGL_HuntingRoundElapsed())",
            hunting_runtime,
        )
        self.assertIn(
            "if allowAStar and releaseDistance <= 0.0 then",
            hunting_runtime,
        )
        self.assertIn("set delta = Acos(turnRadius / centerDistance)", hunting_runtime)
        self.assertIn(
            "function WGL_HuntingTryDoubleArcPath takes",
            hunting_runtime,
        )
        self.assertIn(
            "set along = (3.0 * turnRadius * turnRadius + "
            "centerDistance * centerDistance) / (2.0 * centerDistance)",
            hunting_runtime,
        )
        self.assertIn("local integer secondSide = -firstSide", hunting_runtime)
        self.assertIn(
            "set angle = startRadial + I2R(side) * sweep * "
            "I2R(index) / I2R(arcSteps)",
            hunting_runtime,
        )
        self.assertIn(
            "set candidateLength = WGL_HuntingTryDoubleArcPath("
            "startX, startY, startAngle, targetX, targetY, leadDistance, "
            "turnRadius, side, treeBreaking, false)",
            hunting_runtime,
        )
        self.assertIn(
            "if WGL_HUNTING_CANDIDATE_LENGTH[candidateIndex] < "
            "WGL_HUNTING_CANDIDATE_LENGTH[bestIndex] then",
            hunting_runtime,
        )
        self.assertIn("set bestIndex = candidateIndex", hunting_runtime)
        self.assertIn(
            "if not WGL_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then",
            hunting_runtime,
        )
        self.assertIn("call WGL_HuntingInstallPath(timerId)", hunting_runtime)
        hunting_tick = warglaive[
            warglaive.index("function WGL_HuntingTick takes"):
            warglaive.index("function WGL_BeginHuntingPursuit takes")
        ]
        self.assertNotIn("WGL_HuntingFindPath", hunting_tick)
        self.assertNotIn("WGL_AStar", hunting_tick)
        self.assertNotIn("WGL_PathFrontierPlan", hunting_tick)
        self.assertIn(
            "set targetX = LoadReal(WGL_CHARGE_HT, timerId, 3000 + pathIndex)",
            hunting_tick,
        )
        self.assertIn(
            "set targetY = LoadReal(WGL_CHARGE_HT, timerId, 4000 + pathIndex)",
            hunting_tick,
        )
        self.assertIn(
            "call BlzSetUnitFacingEx(caster, movementAngle * bj_RADTODEG)",
            hunting_tick,
        )
        self.assertIn(
            "local boolean contactReleased = "
            "LoadInteger(WGL_CHARGE_HT, timerId, 79) != 0",
            hunting_tick,
        )
        self.assertIn(
            "local boolean targetContacted = "
            "LoadInteger(WGL_CHARGE_HT, timerId, 80) != 0",
            hunting_tick,
        )
        self.assertIn(
            "call WGL_HuntingUpdateSegmentMarkers(timerId, caster)",
            hunting_tick,
        )
        self.assertIn(
            "if not contactReleased and not "
            "WGL_HuntingTargetWithinReleaseDistance(caster, currentTarget, "
            "damageRadius, nextX, nextY) then",
            hunting_tick,
        )
        self.assertIn(
            "if not targetContacted and not "
            "WGL_IsHuntingTarget(caster, currentTarget) then",
            hunting_tick,
        )
        self.assertIn(
            "call WGL_BreakTreesOnPath(previousX, previousY, nextX, nextY)",
            hunting_tick,
        )
        self.assertIn(
            "WGL_HuntingPursuitCollisions(timerId, caster, previousX, previousY, "
            "nextX, nextY, damage, damageRadius, hitGroup, segmentHits, "
            "currentTarget, contactReleased)",
            hunting_tick,
        )
        self.assertIn(
            "if victim != currentTarget or contactReleased then",
            hunting_runtime,
        )
        pursuit_collisions = warglaive[
            warglaive.index("function WGL_HuntingPursuitCollisions takes"):
            warglaive.index("function WGL_HuntingTick takes")
        ]
        self.assertIn(
            "WGL_IsChargeTarget(caster, victim)",
            pursuit_collisions,
        )
        self.assertIn(
            "if hitTarget and not targetContacted then",
            hunting_tick,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 80, 1)",
            hunting_tick,
        )
        self.assertIn(
            "event=HUNTING_HIT pursuit=",
            hunting_tick,
        )
        self.assertNotIn(
            "if hitTarget or pathIndex >= pathCount then",
            hunting_tick,
        )
        self.assertIn(
            "if pathIndex >= pathCount then",
            hunting_tick,
        )
        self.assertNotIn("WGL_AddChargeStack", hunting_tick)
        self.assertNotIn("SetUnitFacing(", hunting_tick)
        self.assertIn(
            "call WGL_DealChargeDamage(\"HUNTING\", timerId, caster, victim, damage)",
            hunting_runtime,
        )
        self.assertIn(
            "call WGL_RefreshHuntingStun(caster, victim)",
            hunting_runtime,
        )
        self.assertIn(
            "call WGL_DealChargeDamage(\"CHARGE\", timerId, caster, victim, damage)",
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
        required_pursuits = warglaive[
            warglaive.index("function WGL_HuntingRequiredPursuits takes"):
            warglaive.index("function WGL_RefreshHuntingStun takes")
        ]
        self.assertIn(
            "if WGL_AgilityNode(caster, 'T616') then",
            required_pursuits,
        )
        self.assertIn("return 3", required_pursuits)
        self.assertIn("return 1", required_pursuits)
        self.assertIn(
            "WGL_KNOCKBACK_DISTANCE = 240.0",
            warglaive_globals,
        )
        self.assertIn("WGL_KNOCKBACK_TICKS = 15", warglaive_globals)
        self.assertIn(
            "WGL_KNOCKBACK_DAMAGE_RATIO = 0.5",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_KNOCKBACK_POSE_TIME_SCALE = 1.35",
            warglaive_globals,
        )
        knockback = warglaive[
            warglaive.index("function WGL_FinishKnockback takes"):
            warglaive.index("function WGL_ChargeTick takes")
        ]
        self.assertIn(
            "function WGL_KnockbackTick takes nothing returns nothing",
            knockback,
        )
        self.assertIn(
            "function WGL_BeginKnockback takes",
            knockback,
        )
        self.assertIn(
            "WGL_PathingSafeLength(startX, startY, angle, "
            "WGL_KNOCKBACK_DISTANCE)",
            knockback,
        )
        self.assertIn(
            "WGL_FindKnockbackTree(victim, startX, startY, angle, "
            "WGL_KNOCKBACK_DISTANCE)",
            knockback,
        )
        self.assertIn("WGL_BreakKnockbackTree(hitTree)", knockback)
        self.assertIn("call KillDestructable(tree)", knockback)
        self.assertNotIn("call WGL_BreakTreesOnPath(", knockback)
        self.assertIn(
            "WGL_PathingSegmentClear(currentX, currentY, nextX, nextY)",
            knockback,
        )
        self.assertIn(
            'WGL_DealChargeDamage("KNOCKBACK", '
            "chargeTimerId, caster, victim, damage)",
            knockback,
        )
        self.assertIn('reason == "TREE"', knockback)
        self.assertIn(
            'call WGL_ApplyKnockbackImpact(chargeTimerId, caster, '
            'victim, impactDamage, "TERRAIN", null)',
            knockback,
        )
        self.assertIn(
            "set reason = WGL_KnockbackWorldReason(",
            knockback,
        )
        self.assertIn('"BUILDING"', knockback)
        self.assertIn("event=KNOCKBACK_BEGIN", knockback)
        self.assertIn("event=KNOCKBACK_STOP", knockback)
        self.assertIn('call SetUnitAnimation(victim, "walk")', knockback)
        self.assertNotIn('call SetUnitAnimation(victim, "death")', knockback)
        self.assertIn(
            "call SetUnitTimeScale(victim, "
            "WGL_KNOCKBACK_POSE_TIME_SCALE)",
            knockback,
        )
        self.assertIn("call ResetUnitAnimation(victim)", knockback)
        self.assertNotIn("SetUnitPathing(victim", knockback)
        self.assertNotIn("IssuePointOrder", knockback)
        self.assertIn(
            "WGL_EXPLODE_CHARGE_KILL_CHANCE = 30",
            warglaive_globals,
        )
        self.assertIn("WGL_EXPLOSION_RADIUS = 200.0", warglaive_globals)
        self.assertIn(
            "WGL_EXPLOSION_DAMAGE_RATIO = 0.5",
            warglaive_globals,
        )
        self.assertIn(
            "GetRandomInt(1, 100) <= WGL_EXPLODE_CHARGE_KILL_CHANCE",
            warglaive,
        )
        self.assertIn("call SetUnitExploded(victim, true)", warglaive)
        self.assertIn("call SetUnitExploded(victim, false)", warglaive)
        self.assertIn("event=CHARGE_EXPLODE", warglaive)
        explosion = warglaive[
            warglaive.index("function WGL_ExplodeChargeKill takes"):
            warglaive.index("function WGL_ChargeTick takes")
        ]
        self.assertIn(
            "GroupEnumUnitsInRange(WGL_EXPLOSION_GROUP, x, y, "
            "WGL_EXPLOSION_RADIUS, null)",
            explosion,
        )
        self.assertIn(
            'call WGL_DealChargeDamage("EXPLOSION", '
            "chargeTimerId, caster, target, explosionDamage)",
            explosion,
        )
        self.assertNotIn("ThunderClapCaster.mdl", explosion)
        self.assertEqual(explosion.count("WGL_ExplodeChargeKill"), 1)
        self.assertIn(
            "function WGL_KnockbackTreeCallback takes nothing returns nothing",
            warglaive,
        )
        self.assertIn(
            "if not sealedCharge and WGL_AgilityNode(caster, 'T616') then",
            warglaive,
        )
        self.assertIn(
            "call WGL_BeginKnockback(timerId, caster, victim, "
            "movementAngle, damage)",
            warglaive,
        )
        begin = warglaive[
            warglaive.index("function WGL_BeginHuntingPursuit takes"):
            warglaive.index("function WGL_FinishKnockback takes")
        ]
        self.assertIn(
            "if caster == null or LoadInteger(WGL_CHARGE_HT, timerId, 51) != 1 then",
            begin,
        )
        self.assertIn(
            "if not WGL_HuntingPlanNext(t) then",
            begin,
        )
        self.assertIn(
            "call SaveInteger(WGL_CHARGE_HT, timerId, 71, 0)",
            begin,
        )
        self.assertNotIn("call SetUnitX(", begin)
        self.assertNotIn("call SetUnitY(", begin)
        self.assertNotIn("WGL_HuntingFindPath", begin)
        self.assertNotIn("WGL_AddChargeStack", begin)
        self.assertNotIn("BlzStartUnitAbilityCooldown", begin)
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
        self.assertNotIn(
            "if WGL_AgilityNode(caster, 'T616') then",
            charge,
        )
        self.assertNotIn(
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
