from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
sys.path.insert(0, str(INJECTOR))

import build_losttemple_talent_tree as BUILDER  # noqa: E402
import universal_talents as TALENT  # noqa: E402


class UniversalAgilityTalentTests(unittest.TestCase):
    def test_agility_tree_can_be_generated_for_a_campaign(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name) / "talent"
            with mock.patch.object(
                TALENT,
                "_campaign_chapters",
                return_value=["chapter1.w3x", "chapter2.w3x"],
            ), mock.patch.object(
                TALENT,
                "_scan_campaign",
                return_value=(
                    set(),
                    {"chapter1.w3x": 8, "chapter2.w3x": 8},
                ),
            ):
                bundle = TALENT.prepare_bundle(
                    Path("example-campaign.w3n"),
                    work,
                    target_client="reforged",
                    agility_talent_tree=True,
                    warglaive_talent_sync=True,
                )

            self.assertTrue(bundle.tree_switch_commands)
            self.assertTrue(bundle.agility_talent_tree)
            self.assertTrue(bundle.warglaive_talent_sync)
            self.assertEqual(
                set(bundle.chapter_scripts),
                {"chapter1.w3x", "chapter2.w3x"},
            )
            for script_dir in bundle.chapter_scripts.values():
                globals_text = (script_dir / "g.j").read_text(
                    encoding="utf-8"
                )
                runtime = (script_dir / "f.j").read_text(
                    encoding="utf-8"
                )
                self.assertIn(
                    "boolean TT_TREE_SWITCH_COMMANDS = true",
                    globals_text,
                )
                self.assertIn(
                    "boolean TT_AGILITY_TALENT_TREE = true",
                    globals_text,
                )
                self.assertIn(
                    "boolean TT_AGILITY_TALENT_DEFAULT = true",
                    globals_text,
                )
                self.assertIn(
                    "if TT_AGILITY_TALENT_TREE and "
                    "TT_AGILITY_TALENT_DEFAULT and "
                    "TT_IsAgilityPrimaryAttribute(u) then",
                    runtime,
                )
                self.assertIn(
                    "call WGL_ScheduleSync(u)",
                    runtime,
                )

            abilities = {
                str(entry["new"])
                for entry in BUILDER.build_entries(
                    agility_talent_tree=True,
                )
            }
            self.assertIn("QX00", abilities)
            self.assertIn("T618", abilities)
            self.assertIn("T637", abilities)

    def test_default_agility_tree_uses_the_hero_primary_attribute(
        self,
    ) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        helper_start = runtime.index(
            "function TT_IsAgilityPrimaryAttribute takes unit u "
            "returns boolean"
        )
        helper_end = runtime.index("endfunction", helper_start)
        helper = runtime[helper_start:helper_end]
        self.assertIn(
            "BlzGetUnitIntegerField(u, "
            "ConvertUnitIntegerField('upra')) == 3",
            helper,
        )
        common = (
            ROOT
            / "tools"
            / "_devos-map-doctor"
            / "devos-map-doctor-main"
            / "doctor"
            / "ref"
            / "3.0"
            / "common.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "HERO_ATTRIBUTE_STR              = "
            "ConvertHeroAttribute(1)",
            common,
        )
        self.assertIn(
            "HERO_ATTRIBUTE_INT              = "
            "ConvertHeroAttribute(2)",
            common,
        )
        self.assertIn(
            "HERO_ATTRIBUTE_AGI              = "
            "ConvertHeroAttribute(3)",
            common,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T251', "
            "focused and primary == 3)",
            runtime,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T252', "
            "focused and primary == 2)",
            runtime,
        )
        self.assertIn(
            "elseif primary == 3 then\n"
            "        return 'I108'\n"
            "    elseif primary == 2 then\n"
            "        return 'I107'",
            runtime,
        )
        tree_start = runtime.index(
            "function TT_UnitTalentTree takes"
        )
        tree_end = runtime.index("endfunction", tree_start)
        tree = runtime[tree_start:tree_end]
        self.assertIn(
            "TT_AGILITY_TALENT_TREE and "
            "TT_AGILITY_TALENT_DEFAULT and "
            "TT_IsAgilityPrimaryAttribute(u)",
            tree,
        )

    def test_agility_bags_provide_native_tree_variants(self) -> None:
        entries = {
            str(entry["new"]): entry
            for entry in BUILDER.build_item_entries(
                agility_talent_tree=True,
            )
        }
        for index in range(BUILDER.HERO_POOL_SIZE):
            bag = entries[BUILDER.backpack_pool_id(index)]
            agility_bag = entries[
                BUILDER.agility_backpack_pool_id(index)
            ]
            fields = {
                mod[0]: mod[4]
                for mod in bag["mods"]
            }
            agility_fields = {
                mod[0]: mod[4]
                for mod in agility_bag["mods"]
            }
            self.assertEqual(
                fields["iabi"],
                "AIni,AEqu,ASde," + BUILDER.talent_pool_id(index),
            )
            self.assertEqual(
                agility_fields["iabi"],
                "AIni,AEqu,ASde," + BUILDER.agility_talent_id(index),
            )
        verifier = (
            INJECTOR / "universal_talents.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'expected_bag_abilities = "AIni,AEqu,ASde," + talent',
            verifier,
        )
        self.assertNotIn(
            'expected_bag_abilities = (\n'
            '                "AIni,AEqu,ASde"\n'
            '                if agility_talent_tree',
            verifier,
        )

    def test_tree_switch_swaps_the_native_backpack_variant(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "function TT_AgilityBackpackId takes integer heroIndex "
            "returns integer",
            runtime,
        )
        self.assertIn(
            "function TT_TalentBackpackId takes unit u, "
            "integer heroIndex returns integer",
            runtime,
        )
        switch_start = runtime.index(
            "function TT_SwitchTalentTree takes"
        )
        switch_end = runtime.index("endfunction", switch_start)
        switch_body = runtime[switch_start:switch_end]
        self.assertLess(
            switch_body.index(
                "set TT_TREE_KIND[heroIndex] = treeKind"
            ),
            switch_body.index(
                "if not TT_EnsureBackpack(u, heroIndex) then"
            ),
        )
        self.assertLess(
            switch_body.index(
                "if not TT_EnsureBackpack(u, heroIndex) then"
            ),
            switch_body.index(
                "call TT_ResetTalentsForTarget"
            ),
        )
        ensure_start = runtime.index(
            "function TT_EnsureBackpack takes unit u, integer heroIndex "
            "returns boolean"
        )
        ensure_end = runtime.index("endfunction", ensure_start)
        ensure_body = runtime[ensure_start:ensure_end]
        self.assertIn(
            "local integer desiredId = TT_TalentBackpackId(u, heroIndex)",
            ensure_body,
        )
        self.assertIn(
            "set added = UnitAddItemToSlotById(u, desiredId, oldSlot)",
            ensure_body,
        )
        saved_start = runtime.index(
            "function TT_SavedBackpackIndex takes unit u returns integer"
        )
        saved_end = runtime.index("endfunction", saved_start)
        saved_body = runtime[saved_start:saved_end]
        self.assertIn(
            "itemId == TT_BackpackId(heroIndex) "
            "or itemId == TT_AgilityBackpackId(heroIndex)",
            saved_body,
        )

    def test_agility_backpack_ids_avoid_source_collisions(self) -> None:
        base = TALENT._choose_agility_backpack_base_id(
            {"Y000", "Y001"}
        )
        self.assertEqual(base, "Y002")
        self.assertEqual(
            BUILDER.agility_backpack_pool_id(0, base),
            "Y002",
        )
        self.assertEqual(
            BUILDER.agility_backpack_pool_id(63, base),
            "Y065",
        )
        _abilities, items, _buffs = TALENT._generated_ids(
            artifact_contract=True,
            item_synthesis=False,
            backpack_base_id="Z001",
            agility_talent_tree=True,
            agility_backpack_base_id=base,
        )
        self.assertIn("Y002", items)
        self.assertIn("Y065", items)
        self.assertNotIn("Y000", items)
        with tempfile.TemporaryDirectory() as temp_name:
            target = TALENT._render_script(
                Path(temp_name),
                10,
                "B64D",
                False,
                TALENT.TALENT_TREE_CLASSIC,
                item_synthesis=False,
                agility_backpack_base_id=base,
                tree_switch_commands=True,
                agility_talent_tree=True,
                warglaive_talent_sync=False,
            )
            runtime = (target / "f.j").read_text(encoding="utf-8")
        self.assertIn("'Y002'", runtime)
        self.assertIn("'Y065'", runtime)
        self.assertNotIn("'Y000'", runtime)
        self.assertNotIn("'Y063'", runtime)

    def test_campaign_restore_reads_native_nodes_before_master_changes(
        self,
    ) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "function TT_ReadTalentMask takes unit u returns integer",
            runtime,
        )
        start = runtime.index(
            "function TT_CampaignRestoreTalentSnapshot takes"
        )
        end = runtime.index("endfunction", start)
        body = runtime[start:end]
        self.assertLess(
            body.index(
                "set TT_TREE_KIND[heroIndex] = treeKind"
            ),
            body.index(
                "set nativeMask = TT_ReadTalentMask(u)"
            ),
        )
        self.assertLess(
            body.index(
                "set nativeMask = TT_ReadTalentMask(u)"
            ),
            body.index(
                "call TT_EnsureTalentMaster(u, heroIndex)"
            ),
        )
        self.assertIn(
            "if nativeMask == mask and nativeSelected > 0 "
            "and nativeQ >= master then",
            body,
        )

    def test_non_lost_temple_map_requires_the_explicit_switch(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name) / "talent"
            with mock.patch.object(
                TALENT,
                "_read_chapter",
                return_value=(set(), 10),
            ):
                default_bundle = TALENT.prepare_bundle(
                    Path("(4)TwistedMeadows.w3x"),
                    work / "default",
                    target_client="reforged",
                )
                enabled_bundle = TALENT.prepare_bundle(
                    Path("(4)TwistedMeadows.w3x"),
                    work / "enabled",
                    target_client="reforged",
                    agility_talent_tree=True,
                    warglaive_talent_sync=True,
                )

            self.assertFalse(default_bundle.agility_talent_tree)
            self.assertTrue(enabled_bundle.agility_talent_tree)
            self.assertTrue(enabled_bundle.tree_switch_commands)

    def test_runtime_keeps_an_optional_warglaive_hook(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("call WGL_ScheduleSync(u)", runtime)
        self.assertIn(
            "call TT_NotifyWarglaiveTreeChanged(u)",
            runtime,
        )
        self.assertIn(
            "function TT_NotifyWarglaiveTreeChanged takes unit u "
            "returns nothing\nendfunction",
            runtime,
        )

    def test_rendered_talent_module_without_warglaive_stays_standalone(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            target = TALENT._render_script(
                Path(temp_name),
                10,
                "B64D",
                False,
                TALENT.TALENT_TREE_CLASSIC,
                item_synthesis=False,
                tree_switch_commands=True,
                agility_talent_tree=True,
                warglaive_talent_sync=False,
            )
            runtime = (target / "f.j").read_text(encoding="utf-8")
            self.assertNotIn("call WGL_ScheduleSync(u)", runtime)
            self.assertIn(
                "function TT_NotifyWarglaiveTreeChanged takes unit u "
                "returns nothing\nendfunction",
                runtime,
            )

    def test_campaign_snapshot_persists_the_tree_kind(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        globals_text = (ROOT / "scripts" / "talent-test" / "g.j").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            'TT_CAMPAIGN_SNAPSHOT_SECTION = "ALAS_TALENT_SNAPSHOT_V2"',
            globals_text,
        )
        self.assertIn(
            'snapshotKey + ":tree", treeKind',
            runtime,
        )
        self.assertIn(
            'snapshotKey + ":tree")',
            runtime,
        )
        self.assertIn(
            "set TT_TREE_KIND[heroIndex] = treeKind",
            runtime,
        )
        restore_start = runtime.index(
            "function TT_CampaignRestoreTalentSnapshot takes"
        )
        restore_end = runtime.index("endfunction", restore_start)
        restore_body = runtime[restore_start:restore_end]
        self.assertLess(
            restore_body.index(
                "set TT_TREE_KIND[heroIndex] = treeKind"
            ),
            restore_body.index(
                "call TT_EnsureTalentMaster(u, heroIndex)"
            ),
        )
        self.assertIn(
            "set TT_TREE_KIND[heroIndex] = TT_REPLACEMENT_TREE_KIND",
            runtime,
        )
        self.assertIn(
            "set TT_REPLACEMENT_TREE_KIND = TT_UnitTalentTree",
            runtime,
        )
        self.assertIn(
            "GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, "
            'snapshotKey + ":v") != 2',
            runtime,
        )

    def test_tree_switch_updates_state_before_reset(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        start = runtime.index("function TT_SwitchTalentTree takes")
        end = runtime.index("endfunction", start)
        body = runtime[start:end]
        self.assertIn(
            "set TT_TREE_KIND[heroIndex] = treeKind",
            body,
        )
        self.assertLess(
            body.index("set TT_TREE_KIND[heroIndex] = treeKind"),
            body.index("call TT_ResetTalentsForTarget"),
        )
        self.assertIn(
            "if not TT_AGILITY_TALENT_TREE then",
            body,
        )

    def test_master_sync_removes_other_tree_markers(self) -> None:
        runtime = (ROOT / "scripts" / "talent-test" / "f.j").read_text(
            encoding="utf-8"
        )
        start = runtime.index("function TT_EnsureTalentMaster takes")
        end = runtime.index("endfunction", start)
        body = runtime[start:end]
        self.assertIn("if talentId != genericId then", body)
        self.assertIn("if talentId != hunterId then", body)
        self.assertIn("if talentId != agilityId then", body)
        self.assertIn(
            "call UnitMakeAbilityPermanent(u, false, genericId)",
            body,
        )
        self.assertIn(
            "call UnitMakeAbilityPermanent(u, false, hunterId)",
            body,
        )
        self.assertIn(
            "call UnitMakeAbilityPermanent(u, false, agilityId)",
            body,
        )


if __name__ == "__main__":
    unittest.main()
