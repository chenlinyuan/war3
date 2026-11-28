from __future__ import annotations

import importlib
import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
ROOT = INJECTOR.parents[1]
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import build_losttemple_talent_tree as TALENT  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import universal_talents as UNIVERSAL  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


def fields(entry: dict[str, object]) -> dict[object, object]:
    result: dict[object, object] = {}
    for mod in entry["mods"]:  # type: ignore[index]
        result[mod[0]] = mod[4]
        result[(mod[0], mod[2])] = mod[4]
    return result


class ArtifactContractTalentTreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.classic_entries = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries()
        }
        cls.contract_entries = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries(
                artifact_contract=True
            )
        }
        cls.items = {
            str(entry["new"]): entry
            for entry in TALENT.build_item_entries(
                artifact_contract=True
            )
        }
        cls.runtime = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        cls.hand_runtime = (
            ROOT / "scripts" / "wings" / "f.j"
        ).read_text(encoding="utf-8")

    def test_classic_mapping_is_unchanged(self) -> None:
        classic = fields(self.classic_entries["Q000"])
        self.assertEqual(classic[("aabi", 2)], "T106,T107,T108")
        self.assertEqual(classic[("aabi", 6)], "T115,T116,T117")

    def test_contract_mapping_replaces_tier_two_and_six(self) -> None:
        contract = fields(self.contract_entries["Q000"])
        self.assertEqual(contract[("aabi", 2)], "T500,T501,T502")
        self.assertEqual(contract[("aabi", 6)], "T503,T504,T505")
        for ident in TALENT.ARTIFACT_CONTRACT_NODE_IDS:
            self.assertIn(ident, self.contract_entries)

    def test_generated_object_ids_are_unique(self) -> None:
        entries = list(self.contract_entries.values()) + list(
            self.items.values()
        )
        ids = [str(entry["new"]) for entry in entries]
        self.assertEqual(len(ids), len(set(ids)))
        classic_items = {
            str(entry["new"])
            for entry in TALENT.build_item_entries()
        }
        self.assertNotIn(
            TALENT.SEALED_ARTIFACT_HAND_ID,
            classic_items,
        )

    def test_contract_tier_two_uses_three_exclusive_routes(self) -> None:
        artifact = fields(self.contract_entries["T500"])
        focused = fields(self.contract_entries["T501"])
        balanced = fields(self.contract_entries["T502"])
        self.assertEqual(artifact["atp1"], "本命神器")
        self.assertIn("按主属性发放对应封印神器", artifact["aub1"])
        self.assertIn("力量：封印·霜之哀伤", artifact["aub1"])
        self.assertIn("敏捷：封印·埃辛诺斯战刃", artifact["aub1"])
        self.assertIn("智力：封印·魔神之握", artifact["aub1"])
        self.assertNotIn("真正", artifact["aub1"])
        self.assertNotIn("最高属性", artifact["aub1"])
        self.assertEqual(focused["atp1"], "本源专精")
        self.assertEqual(focused["aub1"], "主属性 +15。")
        self.assertNotIn("真正", focused["aub1"])
        self.assertNotIn("最高属性", focused["aub1"])
        self.assertEqual(balanced["atp1"], "均衡契约")
        self.assertIn("各 +8", balanced["aub1"])
        for ident in (
            "T250",
            "T251",
            "T252",
            "T253",
            "T254",
            "T255",
            "T256",
            "T259",
            "T25A",
            "T257",
            "T258",
        ):
            self.assertIn(ident, self.contract_entries)

    def test_selectable_talent_icons_are_unique(self) -> None:
        selectable = [
            TALENT.node_id(tier, choice)
            for tier in range(TALENT.TIER_COUNT)
            for choice in range(TALENT.CHOICES_PER_TIER)
        ]
        selectable.extend(TALENT.ARTIFACT_CONTRACT_NODE_IDS)
        icon_owners: dict[str, str] = {}
        for ident in selectable:
            icon = fields(self.contract_entries[ident]).get("aart")
            if not icon:
                continue
            self.assertNotIn(
                icon,
                icon_owners,
                "%s duplicates %s icon %s"
                % (ident, icon_owners.get(icon), icon),
            )
            icon_owners[icon] = ident

    def test_contract_child_attributes_and_penalties(self) -> None:
        self.assertEqual(
            fields(self.contract_entries["T250"])[("Istr", 1)],
            15,
        )
        self.assertEqual(
            fields(self.contract_entries["T251"])[("Iagi", 1)],
            15,
        )
        self.assertEqual(
            fields(self.contract_entries["T252"])[("Iint", 1)],
            15,
        )
        balanced = fields(self.contract_entries["T253"])
        self.assertEqual(balanced[("Istr", 1)], 8)
        self.assertEqual(balanced[("Iagi", 1)], 8)
        self.assertEqual(balanced[("Iint", 1)], 8)
        self.assertEqual(
            fields(self.contract_entries["T254"])[("Istr", 1)],
            15,
        )
        self.assertEqual(
            fields(self.contract_entries["T259"])[("Istr", 1)],
            8,
        )
        self.assertEqual(
            fields(self.contract_entries["T259"])[("Iagi", 1)],
            8,
        )
        self.assertEqual(
            fields(self.contract_entries["T259"])[("Iint", 1)],
            8,
        )
        self.assertEqual(
            fields(self.contract_entries["T257"])[("Ilif", 1)],
            -400,
        )
        self.assertEqual(
            fields(self.contract_entries["T258"])[("Iman", 1)],
            -200,
        )
        all_stats = fields(self.contract_entries["T25A"])
        self.assertEqual(all_stats[("Istr", 1)], -5)
        self.assertEqual(all_stats[("Iagi", 1)], -5)
        self.assertEqual(all_stats[("Iint", 1)], -5)

    def test_contract_runtime_uses_true_primary_and_doubles_attributes(
        self,
    ) -> None:
        self.assertIn(
            "return BlzGetUnitIntegerField"
            "(u, ConvertUnitIntegerField('upra'))",
            self.runtime,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T250', "
            "focused and primary == 1)",
            self.runtime,
        )
        self.assertIn(
            "call TT_GrantArtifact"
            "(u, TT_SealedArtifactForPrimary(u))",
            self.runtime,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T254', "
            "focused and doubled and primary == 1)",
            self.runtime,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T259', "
            "balanced and doubled)",
            self.runtime,
        )
        self.assertIn("call TT_GrantUnsealItem(u)", self.runtime)
        self.assertIn(
            "if GetUnitAbilityLevel(u, 'T500') > 0 and "
            "GetUnitAbilityLevel(u, 'T503') > 0 then",
            self.runtime,
        )
        self.assertNotIn("TT_SyncAttributeDouble", self.runtime)
        self.assertNotIn(
            "call TT_SyncTalentPassive(u, 'T257', sealed)",
            self.runtime,
        )
        self.assertNotIn(
            "GetHeroStr(u, true) > GetHeroAgi(u, true)",
            self.runtime,
        )

    def test_sealed_items_use_expected_native_ability_chains(self) -> None:
        hand = fields(self.items[TALENT.SEALED_ARTIFACT_HAND_ID])
        glaive = fields(self.items[TALENT.SEALED_ARTIFACT_WARGLAIVE_ID])
        frost = fields(self.items[TALENT.SEALED_ARTIFACT_FROSTMOURNE_ID])
        self.assertEqual(hand["iabi"], "A18C,A180,A182,A18F")
        self.assertEqual(glaive["iabi"], "A183,A184,A185,A18F")
        self.assertEqual(frost["iabi"], "A187,A188,A189,A18F")
        penalty_book = fields(
            self.contract_entries[TALENT.CONTRACT_SEALED_PENALTY_BOOK_ID]
        )
        self.assertEqual(
            penalty_book["spb1"],
            "T257,T258,T25A",
        )
        self.assertNotIn("A113", glaive["iabi"])
        self.assertNotIn("A105", frost["iabi"])

    def test_equipment_merge_preserves_sealed_penalty_book(self) -> None:
        source = (
            INJECTOR / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")
        for chain in (
            "A18C,A180,A182,A18F",
            "A183,A184,A185,A18F",
            "A187,A188,A189,A18F",
            "A180,A182,A18F",
        ):
            self.assertIn(chain, source)

    def test_sealed_artifact_values_match_the_contract(self) -> None:
        finger = fields(self.contract_entries["A18C"])
        self.assertEqual(self.contract_entries["A18C"]["old"], "ANfd")
        self.assertEqual(finger["alev"], 7)
        wing_config = importlib.import_module(TALENT.WING_CONFIG)
        expected_range = float(
            wing_config.COMMON.get("finger_range", 800.0)
        )
        finger_levels = wing_config.finger_level_table(
            wing_config.COMMON
        )
        for level, (cooldown, mana) in enumerate(
            finger_levels,
            start=1,
        ):
            self.assertEqual(finger[("aran", level)], expected_range)
            self.assertEqual(finger[("acdn", level)], cooldown)
            self.assertEqual(finger[("amcs", level)], mana)
            self.assertEqual(finger[("Nfd3", level)], 0.0)
        self.assertEqual(
            fields(self.contract_entries["A183"])[("Iagi", 1)],
            10,
        )
        judgment = fields(self.contract_entries["A185"])
        self.assertEqual(judgment[("oap1", 1)], 15)
        self.assertEqual(judgment[("oap2", 1)], 30)
        self.assertEqual(judgment[("oap4", 1)], 30)
        nova = fields(self.contract_entries["A18A"])
        self.assertEqual(nova[("Ufn1", 1)], 0.0)
        self.assertEqual(nova[("Ufn2", 1)], 0.0)
        cooldown = fields(self.contract_entries["T504"])
        spell_crit = fields(self.contract_entries["T505"])
        self.assertIn("5 秒", cooldown["aub1"])
        self.assertIn("20%", spell_crit["aub1"])
        self.assertIn("50%", spell_crit["aub1"])

    def test_sealed_hand_keeps_one_fifth_death_finger(self) -> None:
        self.assertIn(
            "set dmg = I2R(stat) * 5.0",
            self.hand_runtime,
        )
        self.assertIn(
            "set dmg = I2R(stat) * 10.0",
            self.hand_runtime,
        )
        self.assertIn(
            "local integer abilityId = GetSpellAbilityId()",
            self.hand_runtime,
        )
        self.assertIn(
            "abilityId != WG_SEALED_FINGER_ABILITY",
            self.hand_runtime,
        )
        self.assertIn(
            "set heroChance = 25",
            self.hand_runtime,
        )
        self.assertIn(
            "set eliteChance = 5",
            self.hand_runtime,
        )

    def test_sealed_finger_item_sync_only_writes_changed_fields(
        self,
    ) -> None:
        self.assertIn(
            "BlzGetAbilityRealLevelField(itemAbility",
            self.hand_runtime,
        )
        self.assertIn(
            "BlzGetAbilityIntegerLevelField(itemAbility",
            self.hand_runtime,
        )
        self.assertIn(
            "if R2I(currentCooldown * 100.0) "
            "!= R2I(cooldownValue * 100.0) then",
            self.hand_runtime,
        )
        self.assertIn(
            "if currentMana != WG_FingerMana(u) then",
            self.hand_runtime,
        )

    def test_sealed_finger_serializes_full_level_data(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            ability_path = work / "war3map.w3a"
            item_path = work / "war3map.w3t"
            buff_path = work / "war3map.w3h"
            TALENT.write_talent_objects(
                ability_path,
                item_path,
                buff_path,
                artifact_contract=True,
            )
            _version, objects, _end = DOBJ.read_objects(
                str(ability_path)
            )
        entries = [entry for entry in objects if entry[2] == "A18C"]
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry[1], "ANfd")
        values = {
            (modification[0], modification[2]): modification[4]
            for modification in entry[3]
        }
        self.assertEqual(values[("alev", 0)], 7)
        wing_config = importlib.import_module(TALENT.WING_CONFIG)
        expected_range = float(
            wing_config.COMMON.get("finger_range", 800.0)
        )
        for level, (cooldown, mana) in enumerate(
            wing_config.finger_level_table(wing_config.COMMON),
            start=1,
        ):
            self.assertEqual(values[("aran", level)], expected_range)
            self.assertEqual(values[("acdn", level)], cooldown)
            self.assertEqual(values[("amcs", level)], mana)
            self.assertEqual(values[("Nfd3", level)], 0.0)

    def test_unseal_searches_all_supported_containers(self) -> None:
        self.assertIn(
            "set it = UnitItemInBagSlot(u, i)",
            self.runtime,
        )
        self.assertIn(
            "set it = BlzUnitItemInEquipmentSlot"
            "(u, ConvertLoadoutSlot(i))",
            self.runtime,
        )
        self.assertIn(
            "function TT_OnArtifactUnsealUse takes nothing returns nothing",
            self.runtime,
        )
        self.assertIn(
            "call TT_RestoreDetachedArtifact"
            "(u, sealed, container, slot)",
            self.runtime,
        )
        self.assertNotIn(
            "function TT_RevealSelectedTalentAbilities",
            self.runtime,
        )

    def test_talent_reset_unconditionally_clears_artifacts(self) -> None:
        start = self.runtime.index(
            "function TT_ResetTalents takes unit u returns nothing"
        )
        end = self.runtime.index("\nendfunction", start)
        reset_body = self.runtime[start:end]
        self.assertIn("call TT_ClearTalentArtifact(u)", reset_body)
        self.assertIn("call UnitRemoveAbility(u, 'T480')", reset_body)
        self.assertIn("call UnitRemoveAbility(u, 'T481')", reset_body)
        self.assertNotIn(
            "if GetUnitAbilityLevel(u, 'T480') > 0",
            reset_body,
        )

    def test_contract_tier_six_uses_native_markers_and_runtime(self) -> None:
        self.assertEqual(self.contract_entries["T503"]["old"], "AIst")
        self.assertEqual(
            fields(self.contract_entries["T503"])["atp1"],
            "契约觉醒",
        )
        self.assertIn(
            "若有本命神器，获得一次性解封符",
            fields(self.contract_entries["T503"])["aub1"],
        )
        self.assertIn(
            "若有本源专精，主属性额外 +15",
            fields(self.contract_entries["T503"])["aub1"],
        )
        self.assertIn(
            "若有均衡契约，三属性额外各 +8",
            fields(self.contract_entries["T503"])["aub1"],
        )
        self.assertEqual(self.contract_entries["T504"]["old"], "AIst")
        self.assertEqual(self.contract_entries["T505"]["old"], "AIst")
        self.assertIn(
            "set remaining = remaining - 5.0",
            self.runtime,
        )
        self.assertEqual(self.contract_entries["T215"]["old"], "AIsc")
        self.assertEqual(
            fields(self.contract_entries["T215"])[("Ocr1", 1)],
            20.0,
        )
        self.assertEqual(
            fields(self.contract_entries["T215"])[("Ixr2", 1)],
            50.0,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T215', spellCritical)",
            self.runtime,
        )
        self.assertNotIn("TALENT_SPELL_CRIT", self.runtime)
        self.assertNotIn("GetEventDamage() * 1.50", self.runtime)
        self.assertNotIn("damage * 0.85", self.runtime)

    def test_fifth_tier_uses_hidden_children_instead_of_visible_nodes(self) -> None:
        self.assertEqual(self.contract_entries["T112"]["old"], "AIst")
        self.assertEqual(self.contract_entries["T113"]["old"], "AIst")
        self.assertEqual(self.contract_entries["T212"]["old"], "AOcr")
        self.assertEqual(self.contract_entries["T213"]["old"], "AIsr")
        self.assertEqual(self.contract_entries["T214"]["old"], "AIlv")
        self.assertEqual(
            fields(self.contract_entries["T112"])["aub1"],
            "斗志 +15%，魔法抗性 +15%。",
        )
        self.assertEqual(
            fields(self.contract_entries["T213"])[("isr2", 1)],
            0.15,
        )
        self.assertEqual(
            fields(self.contract_entries["T214"])[("Ilv1", 1)],
            0.15,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T212', critical)",
            self.runtime,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T213', immortal)",
            self.runtime,
        )
        self.assertIn(
            "call TT_SyncTalentPassive(u, 'T214', immortal)",
            self.runtime,
        )
        self.assertIn(
            "call BlzUnitHideAbility(u, 'T212', true)",
            self.runtime,
        )
        self.assertIn(
            "call BlzUnitHideAbility(u, 'T213', true)",
            self.runtime,
        )
        self.assertIn(
            "call BlzUnitHideAbility(u, 'T214', true)",
            self.runtime,
        )
        self.assertIn(
            "call BlzUnitHideAbility(u, 'T215', true)",
            self.runtime,
        )

    def test_sealed_tooltips_use_artifact_colour_hierarchy(self) -> None:
        for ident in TALENT.SEALED_ARTIFACT_IDS:
            item = fields(self.items[ident])
            self.assertTrue(item["utub"].startswith("|cffff8c00封印神器|r|n|n"))
            self.assertEqual(item["utub"], item["ides"])
            self.assertIn(
                "封印反噬：最大生命 -400，最大魔法 -200，全属性 -5。",
                item["utub"],
            )

        hand = fields(self.items[TALENT.SEALED_ARTIFACT_HAND_ID])["utub"]
        self.assertIn("智力 +5|n", hand)
        self.assertIn("|cff5ddf26弱化死亡之指", hand)
        self.assertIn("|cff5ddf26弱化重击", hand)
        self.assertIn("|cff66ccff装备后获得技能：死亡之指（F）。|r", hand)

        glaive = fields(self.items[TALENT.SEALED_ARTIFACT_WARGLAIVE_ID])["utub"]
        self.assertIn("敏捷 +10|n", glaive)
        self.assertIn("|cff5ddf26攻击速度 +30%。|r|n", glaive)

        frost = fields(
            self.items[TALENT.SEALED_ARTIFACT_FROSTMOURNE_ID]
        )["utub"]
        self.assertIn("攻击力 +15|n", frost)
        self.assertIn("攻击速度 +25%|n", frost)
        self.assertIn("魔法回复 +50%|n", frost)
        self.assertIn("|cff5ddf26封印霜冻新星", frost)

    def test_render_script_selects_the_requested_tree(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            classic = UNIVERSAL._render_script(
                work,
                10,
                TALENT.BREAKTHROUGH_BUFF_ID_BASE,
                False,
                UNIVERSAL.TALENT_TREE_CLASSIC,
            )
            classic_globals = (classic / "g.j").read_text(
                encoding="utf-8"
            )
            self.assertIn(
                "boolean TT_ARTIFACT_CONTRACT = false",
                classic_globals,
            )
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            contract = UNIVERSAL._render_script(
                work,
                10,
                TALENT.BREAKTHROUGH_BUFF_ID_BASE,
                False,
                UNIVERSAL.TALENT_TREE_SEALED_ARTIFACT_CONTRACT,
            )
            contract_globals = (contract / "g.j").read_text(
                encoding="utf-8"
            )
            self.assertIn(
                "boolean TT_ARTIFACT_CONTRACT = true",
                contract_globals,
            )

    def test_command_mode_keeps_sealed_artifact_checks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            wings, frost, warglaive = (
                ITEM.prepare_jass_command_scripts(
                    Path(temp),
                    ROOT / "scripts" / "wings",
                    ROOT / "scripts" / "frostmourne",
                    ROOT / "scripts" / "warglaive",
                )
            )
            for path in (
                wings / "f.j",
                frost / "f.j",
                warglaive / "f.j",
            ):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn(
                    "BlzUnitItemInEquipmentSlot",
                    text,
                )
                self.assertNotIn("ConvertLoadoutSlot", text)
            self.assertIn(
                "WG_GetItemOfType(u, 'I107')",
                (wings / "f.j").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "WGL_HasSealedWarglaive",
                (warglaive / "f.j").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "FR_HasSealedItem",
                (frost / "f.j").read_text(encoding="utf-8"),
            )


if __name__ == "__main__":
    unittest.main()
