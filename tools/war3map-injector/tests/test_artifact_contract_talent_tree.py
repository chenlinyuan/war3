from __future__ import annotations

import importlib
import os
import subprocess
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
        cls.lua_contract_entries = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries(
                artifact_contract=True,
                native_frost_nova=True,
            )
        }
        cls.agility_entries = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries(
                melee_hero_talents=True,
                artifact_contract=True,
                agility_talent_tree=True,
            )
        }
        cls.lua_items = {
            str(entry["new"]): entry
            for entry in TALENT.build_item_entries(
                artifact_contract=True,
                native_frost_nova=True,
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

    def test_lua_sealed_frostmourne_uses_native_nova_copy(self) -> None:
        item = fields(
            self.lua_items[TALENT.SEALED_ARTIFACT_FROSTMOURNE_ID]
        )
        self.assertEqual(item["utub"], item["ides"])
        self.assertIn(
            "对250范围内敌人造成50点伤害并减速4秒。",
            item["utub"],
        )
        self.assertNotIn("50+力量×2", item["utub"])
        nova = fields(
            self.lua_contract_entries[TALENT.SEALED_FROST_NOVA_ID]
        )
        self.assertEqual(
            nova["aub1"],
            "普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%；"
            "对250范围内敌人造成50点伤害并减速4秒。",
        )
        active = fields(
            self.lua_contract_entries[
                TALENT.SEALED_FROST_ACTIVE_NOVA_ID
            ]
        )
        self.assertIn("50+力量×2", active["aub1"])

    def test_terminal_tooltips_describe_robot_tiers(self) -> None:
        alpha = fields(TALENT.inciting_totem_item_entry())
        excellent = fields(TALENT.excellent_inciting_totem_item_entry())
        summon = fields(
            self.contract_entries[
                TALENT.EXCELLENT_INCITING_SUMMON_ABILITY_ID
            ]
        )

        self.assertIn("最多1台", alpha["utub"])
        self.assertIn("采金耗时0.75秒", alpha["utub"])
        self.assertIn("最多2台", excellent["utub"])
        self.assertIn("首次召唤会清除已有 Alpha 机器人", excellent["utub"])
        self.assertIn("每次携带30黄金或木材", excellent["utub"])
        self.assertIn("采金耗时0.5秒", excellent["utub"])
        self.assertIn("伐木伤害3", excellent["utub"])
        self.assertIn("移动速度320", excellent["utub"])
        self.assertIn("最多2台", summon["aub1"])
        self.assertIn("采金耗时0.5秒", summon["aub1"])

    def test_inciting_aura_buff_ids_can_be_remapped(self) -> None:
        inciting_buff_id = "BF01"
        excellent_buff_id = "BF02"
        entries = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries(
                artifact_contract=True,
                inciting_aura_buff_id=inciting_buff_id,
                excellent_inciting_aura_buff_id=excellent_buff_id,
            )
        }

        self.assertEqual(
            fields(entries[TALENT.INCITING_AURA_ID])["abuf"],
            inciting_buff_id,
        )
        self.assertEqual(
            fields(entries[TALENT.EXCELLENT_INCITING_AURA_ID])["abuf"],
            excellent_buff_id,
        )
        self.assertEqual(
            {
                str(entry["new"])
                for entry in TALENT.inciting_aura_buff_entries(
                    inciting_buff_id,
                    excellent_buff_id,
                )
            },
            {inciting_buff_id, excellent_buff_id},
        )

    def test_occupied_inciting_buff_ids_are_skipped(self) -> None:
        existing = {
            TALENT.INCITING_AURA_BUFF_ID,
            TALENT.EXCELLENT_INCITING_AURA_BUFF_ID,
            TALENT.INCITING_SUMMON_BUFF_ID,
        }
        inciting_buff_id = UNIVERSAL._choose_free_buff_id(
            existing,
            TALENT.INCITING_AURA_BUFF_ID,
            {TALENT.BREAKTHROUGH_BUFF_ID_BASE},
        )
        excellent_buff_id = UNIVERSAL._choose_free_buff_id(
            existing,
            TALENT.EXCELLENT_INCITING_AURA_BUFF_ID,
            {
                TALENT.BREAKTHROUGH_BUFF_ID_BASE,
                TALENT.INCITING_SUMMON_BUFF_ID,
                inciting_buff_id,
            },
        )

        self.assertEqual(inciting_buff_id, "B651")
        self.assertEqual(excellent_buff_id, "B652")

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
        self.assertEqual(balanced["atp1"], "Alpha 工程终端")
        self.assertEqual(
            balanced["aart"],
            r"ReplaceableTextures\CommandButtons\BTNClockwerkGoblin.blp",
        )
        self.assertIn("获得物品", balanced["aub1"])
        self.assertEqual(
            balanced["aart"],
            TALENT.ICON_INCITING_TOTEM,
        )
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
            "T482",
            TALENT.INCITING_AURA_ID,
        ):
            self.assertIn(ident, self.contract_entries)

    def test_alpha_engineering_terminal_aura_is_fifty_percent(self) -> None:
        aura = fields(self.contract_entries[TALENT.INCITING_AURA_ID])
        self.assertEqual(aura[("Oae2", 1)], 0.5)
        self.assertEqual(aura[("Oae1", 1)], 0.0)
        self.assertIn("+50%", aura[("aub1", 1)])
        self.assertNotIn("+500%", aura[("aub1", 1)])

    def test_contract_awakening_upgrades_to_excellent_terminal(self) -> None:
        aura = fields(
            self.contract_entries[TALENT.EXCELLENT_INCITING_AURA_ID]
        )
        summon = fields(
            self.contract_entries[TALENT.EXCELLENT_INCITING_SUMMON_ABILITY_ID]
        )
        item = fields(
            self.items[TALENT.EXCELLENT_INCITING_TOTEM_ITEM_ID]
        )
        buff = fields(
            next(
                entry
                for entry in TALENT.inciting_aura_buff_entries()
                if entry["new"] == TALENT.EXCELLENT_INCITING_AURA_BUFF_ID
            )
        )

        self.assertEqual(aura[("Oae2", 1)], 1.0)
        self.assertEqual(aura[("Oae1", 1)], 0.0)
        self.assertEqual(aura[("aare", 1)], 900.0)
        self.assertEqual(
            aura[("abuf", 1)],
            TALENT.EXCELLENT_INCITING_AURA_BUFF_ID,
        )
        self.assertEqual(buff["fube"], "友方建筑攻击速度+100%。")
        self.assertEqual(summon[("adur", 1)], 180.0)
        self.assertEqual(summon[("acdn", 1)], 20.0)
        self.assertEqual(summon[("Osf1", 1)], "hB0F")
        self.assertEqual(summon[("Osf2", 1)], 1)
        self.assertEqual(
            item["iabi"],
            TALENT.EXCELLENT_INCITING_SUMMON_ABILITY_ID
            + ","
            + TALENT.EXCELLENT_INCITING_AURA_ID,
        )
        self.assertEqual(
            item["icid"],
            TALENT.EXCELLENT_INCITING_SUMMON_ABILITY_ID,
        )
        self.assertEqual(item["unam"], "|cffff8c00卓越工程终端|r")
        self.assertEqual(item["utip"], "卓越工程终端")
        self.assertIn("+100%", item["utub"])
        self.assertIn("传说品质", item["utub"])
        self.assertEqual(item["icla"], "Artifact")
        self.assertEqual(item["ilev"], 8)
        self.assertEqual(item["ifil"], "Chest_Legendary.mdx")
        self.assertNotIn("I10C", self.items)
        self.assertIn(
            "function TT_SyncEngineeringAuthorization takes unit u returns nothing",
            self.runtime,
        )
        self.assertIn(
            "call SetPlayerTechResearched(p, 'R0EV', 1)",
            self.runtime,
        )
        self.assertIn(
            "SetPlayerTechMaxAllowed(p, 'R0ES', allowed)",
            self.runtime,
        )
        t503 = fields(self.contract_entries["T503"])
        self.assertIn("卓越工程终端", t503[("aub1", 1)])
        self.assertIn(
            "TT_SyncIncitingTotemTier",
            self.runtime,
        )
        self.assertIn(
            "call TT_SyncIncitingTotemTier(u)",
            self.runtime,
        )

    def test_terminal_tier_replacement_keeps_equipment_slot(self) -> None:
        start = self.runtime.index(
            "function TT_ReplaceIncitingTotemItem takes unit u, "
            "item oldItem, integer newId, integer container, "
            "integer slot returns nothing"
        )
        end = self.runtime.index("\nendfunction", start)
        replace_body = self.runtime[start:end]
        self.assertIn(
            "if container == 3 and UnitEquipItem(u, newItem) then",
            replace_body,
        )
        self.assertIn(
            "TT_ReplaceIncitingTotemItem(u, it, desired, 3, i)",
            self.runtime,
        )

    def test_selectable_talent_icons_are_unique(self) -> None:
        selectable = [
            TALENT.node_id(tier, choice)
            for tier in range(TALENT.TIER_COUNT)
            for choice in range(TALENT.CHOICES_PER_TIER)
        ]
        selectable.extend(TALENT.ARTIFACT_CONTRACT_NODE_IDS)
        selectable.extend(
            TALENT.agility_node_id(tier, choice)
            for tier in range(TALENT.TIER_COUNT)
            for choice in range(TALENT.CHOICES_PER_TIER)
        )
        icon_owners: dict[str, str] = {}
        for ident in selectable:
            entries = (
                self.agility_entries
                if ident.startswith("T6")
                else self.contract_entries
            )
            icon = fields(entries[ident]).get("aart")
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
            "call TT_SyncTalentPassive(u, 'T259', false)",
            self.runtime,
        )
        self.assertIn("call TT_GrantIncitingTotem(u)", self.runtime)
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

    def test_tier_two_inciting_totem_item_and_aura(self) -> None:
        item = fields(self.items[TALENT.INCITING_TOTEM_ITEM_ID])
        aura = fields(self.contract_entries[TALENT.INCITING_AURA_ID])
        buff = fields(TALENT.inciting_aura_buff_entries()[0])

        self.assertEqual(
            self.items[TALENT.INCITING_TOTEM_ITEM_ID]["old"],
            "eagt",
        )
        self.assertEqual(
            item["iabi"],
            TALENT.INCITING_SUMMON_ABILITY_ID
            + ","
            + TALENT.INCITING_AURA_ID,
        )
        self.assertEqual(
            item["icid"],
            TALENT.INCITING_SUMMON_ABILITY_ID,
        )
        self.assertEqual(item["unam"], "|cff6295E3Alpha 工程终端|r")
        self.assertEqual(item["utip"], "Alpha 工程终端")
        self.assertEqual(
            item["iico"],
            r"ReplaceableTextures\CommandButtons\BTNClockwerkGoblin.blp",
        )
        self.assertNotEqual(item["utip"], "煽动图腾")
        self.assertEqual(
            self.contract_entries[TALENT.INCITING_AURA_ID]["old"],
            "AIae",
        )
        self.assertIn("structure", aura["atar"])
        self.assertEqual(aura[("Oae1", 1)], 0.0)
        self.assertEqual(aura[("Oae2", 1)], 0.5)
        self.assertEqual(aura[("aare", 1)], 900.0)
        self.assertEqual(
            aura[("abuf", 1)],
            TALENT.INCITING_AURA_BUFF_ID,
        )
        self.assertEqual(buff["fnam"], "煽动光环")
        self.assertEqual(buff["fube"], "友方建筑攻击速度+50%。")
        clear_start = self.runtime.index(
            "function TT_ClearTalentArtifact takes unit u returns nothing"
        )
        clear_end = self.runtime.index("\nendfunction", clear_start)
        self.assertIn(
            "TT_IsIncitingTotemItem(GetItemTypeId(it))",
            self.runtime[clear_start:clear_end],
        )

    def test_build_entrypoint_enables_artifact_contract_objects(self) -> None:
        source = (
            TALENT.__file__
        )
        text = Path(source).read_text(encoding="utf-8")
        main_start = text.index("def main() -> int:")
        main_body = text[main_start:]

        self.assertIn(
            "artifact_contract=True",
            main_body,
        )
        self.assertIn(
            "agility_talent_tree=True",
            main_body,
        )
        self.assertIn('"--new-backpack"', text)
        self.assertIn(
            '"inventory,equipment,stats,talents"',
            text,
        )

    def test_build_prepares_contract_enabled_script_copy(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            work = Path(temp_dir)
            script = TALENT.prepare_artifact_contract_script(work)
            globals_text = (script / "g.j").read_text(encoding="utf-8")

        self.assertIn(
            "boolean TT_ARTIFACT_CONTRACT = true",
            globals_text,
        )
        self.assertNotIn(
            "boolean TT_ARTIFACT_CONTRACT = false",
            globals_text,
        )
        self.assertIn(
            "boolean TT_MELEE_HERO_TALENTS = true",
            globals_text,
        )
        self.assertIn(
            "boolean TT_TREE_SWITCH_COMMANDS = true",
            globals_text,
        )

    def test_sealed_items_use_expected_native_ability_chains(self) -> None:
        hand = fields(self.items[TALENT.SEALED_ARTIFACT_HAND_ID])
        glaive = fields(self.items[TALENT.SEALED_ARTIFACT_WARGLAIVE_ID])
        frost = fields(self.items[TALENT.SEALED_ARTIFACT_FROSTMOURNE_ID])
        self.assertEqual(hand["iabi"], "A18C,A180,A182,A18F")
        self.assertEqual(glaive["iabi"], "A190,A184,A185,A18F")
        self.assertEqual(glaive["icid"], "A190")
        self.assertEqual(frost["iabi"], "A191,A194,A188,A18F")
        self.assertEqual(frost["icid"], "A191")
        penalty_book = fields(
            self.contract_entries[TALENT.CONTRACT_SEALED_PENALTY_BOOK_ID]
        )
        self.assertEqual(
            penalty_book["spb1"],
            "T257,T258,T25A",
        )
        self.assertNotIn("A113", glaive["iabi"])
        self.assertNotIn("A105", frost["iabi"])
        self.assertNotIn("A18A", frost["iabi"])
        self.assertEqual(glaive["iabi"].split(",")[0], "A190")
        self.assertEqual(frost["iabi"].split(",")[0], "A191")

    def test_equipment_merge_preserves_sealed_penalty_book(self) -> None:
        source = (
            INJECTOR / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")
        for chain in (
            "A18C,A180,A182,A18F",
            "A190,A184,A185,A18F",
            "A191,A194,A188,A18F",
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
        fixed_mana = int(
            wing_config.COMMON.get("finger_mana_base", 100)
        )
        expected_tip = (
            "对英雄造成智力×5伤害；对非英雄造成智力×10伤害。"
        )
        for level in range(1, 8):
            self.assertEqual(finger[("aran", level)], expected_range)
            self.assertEqual(finger[("acdn", level)], 15.0)
            self.assertEqual(finger[("amcs", level)], fixed_mana)
            self.assertEqual(finger[("Nfd3", level)], 0.0)
            self.assertEqual(finger[("aub1", level)], expected_tip)
            self.assertNotIn("随智力降低", finger[("aub1", level)])
        self.assertEqual(
            fields(self.contract_entries["A183"])[("Iagi", 1)],
            10,
        )
        judgment = fields(self.contract_entries["A185"])
        self.assertEqual(judgment[("oap1", 1)], 15)
        self.assertEqual(judgment[("oap2", 1)], 30)
        self.assertEqual(judgment[("oap4", 1)], 30)
        self.assertEqual(
            self.contract_entries["A190"]["old"],
            "ANcl",
        )
        sealed_charge = fields(self.contract_entries["A190"])
        self.assertEqual(sealed_charge["aord"], "wglsealedcharge")
        self.assertEqual(sealed_charge["Ncl5"], 0)
        self.assertEqual(sealed_charge["Ncl6"], "wglsealedcharge")
        self.assertEqual(sealed_charge["aran"], 800.0)
        self.assertEqual(sealed_charge["aare"], 150.0)
        self.assertEqual(sealed_charge["acdn"], 20.0)
        self.assertEqual(sealed_charge["amcs"], 60)
        self.assertIn(
            "冲锋距离为400+敏捷×5，最高800。",
            sealed_charge["aub1"],
        )
        self.assertNotIn("敏捷×4", sealed_charge["aub1"])
        self.assertEqual(
            self.contract_entries["A192"]["old"],
            "AOws",
        )
        sealed_stun = fields(self.contract_entries["A192"])
        self.assertEqual(sealed_stun["adur"], 2.0)
        self.assertEqual(sealed_stun["ahdu"], 2.0)
        self.assertEqual(sealed_stun["Wrs1"], 0.0)
        self.assertEqual(
            self.contract_entries["A191"]["old"],
            "AUfn",
        )
        sealed_active_nova = fields(
            self.contract_entries["A191"]
        )
        self.assertEqual(sealed_active_nova["aran"], 800.0)
        self.assertEqual(sealed_active_nova["aare"], 300.0)
        self.assertEqual(sealed_active_nova["acdn"], 18.0)
        self.assertEqual(sealed_active_nova["amcs"], 80)
        self.assertEqual(sealed_active_nova["Ufn1"], 0.0)
        self.assertEqual(sealed_active_nova["Ufn2"], 0.0)
        self.assertIn(
            "向敌方单位释放一波冰霜冲击",
            sealed_active_nova["aub1"],
        )
        self.assertIn(
            "降低敌人的移动速度和攻击速度",
            sealed_active_nova["aub1"],
        )
        self.assertNotIn("aart", sealed_active_nova)
        self.assertNotIn("arar", sealed_active_nova)
        self.assertEqual(
            self.contract_entries["A194"]["old"],
            "AHTj",
        )
        self.assertNotEqual(
            self.contract_entries["A194"]["old"],
            "Aoas",
        )
        sealed_trigger = fields(self.contract_entries["A194"])
        self.assertEqual(sealed_trigger["opp1"], "A18A")
        self.assertEqual(sealed_trigger["oap1"], 15)
        self.assertEqual(sealed_trigger["oap2"], 30)
        self.assertEqual(sealed_trigger["oap3"], 15)
        self.assertEqual(sealed_trigger["oap4"], 30)
        self.assertEqual(sealed_trigger["aite"], 1)
        self.assertEqual(
            self.contract_entries["A18A"]["old"],
            "Acrz",
        )
        nova = fields(self.contract_entries["A18A"])
        self.assertEqual(nova["atp1"], "霜寒余波")
        self.assertEqual(nova["aite"], 1)
        self.assertEqual(nova["acdn"], 0.01)
        self.assertEqual(nova[("Ufn1", 1)], 50.0)
        self.assertEqual(nova[("Ufn2", 1)], 50.0)
        cooldown = fields(self.contract_entries["T504"])
        spell_crit = fields(self.contract_entries["T505"])
        self.assertEqual(self.contract_entries["T504"]["old"], "AIcr")
        self.assertEqual(cooldown["Icr1"], 5.0)
        self.assertEqual(cooldown["Icr2"], 1)
        self.assertEqual(
            cooldown["aub1"],
            "所有技能的冷却时间缩短5秒。",
        )
        self.assertNotIn("|n", cooldown["aub1"])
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

    def test_sealed_warglaive_adds_weakened_item_charge(self) -> None:
        globals_text = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        runtime = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "integer WGL_SEALED_CHARGE_ABILITY = 'A190'",
            globals_text,
        )
        self.assertIn(
            "integer WGL_SEALED_STUN_ABILITY = 'A192'",
            globals_text,
        )
        self.assertIn(
            "real WGL_SEALED_CHARGE_COOLDOWN = 20.0",
            globals_text,
        )
        self.assertIn(
            "function WGL_OnChargePoint takes unit caster, "
            "real targetX, real targetY, boolean sealedCharge",
            runtime,
        )
        self.assertIn(
            "set chargeDamage = I2R(GetHeroAgi(caster, true)) "
            "* WGL_SEALED_CHARGE_DAMAGE_MULT",
            runtime,
        )
        self.assertIn(
            "set chargeDistance = RMinBJ("
            "WGL_SEALED_CHARGE_MAX_DISTANCE, "
            "WGL_SEALED_CHARGE_BASE_DISTANCE + ",
            runtime,
        )
        self.assertIn(
            "if not sealedCharge then",
            runtime,
        )
        self.assertIn("call WGL_AddChargeStack(caster)", runtime)
        self.assertIn(
            "if sealedCharge and not WGL_HasSealedWarglaive(caster) then",
            runtime,
        )
        self.assertIn(
            "GetItemTypeId(it) == 'I108' then\n"
            "        call WGL_CancelChargeForUnit(u)",
            runtime,
        )
        self.assertIn(
            "call WGL_OnChargePoint(caster, targetX, targetY, sealedCharge)",
            runtime,
        )
        self.assertIn(
            "call UnitAddAbility(u, WGL_SEALED_AGILITY_ABILITY)",
            runtime,
        )
        self.assertIn(
            "function WGL_RegisterJudgmentTargets takes unit u, "
            "unit spellTarget, real targetX, real targetY, "
            "boolean sealedWave returns integer",
            runtime,
        )
        judgment = runtime[
            runtime.index(
                "function WGL_RegisterJudgmentTargets takes"
            ):
            runtime.index("function WGL_SyncUnit takes")
        ]
        self.assertIn(
            "set WGL_APPLYING_JUDGMENT_DAMAGE = true",
            judgment,
        )
        self.assertIn(
            "call UnitDamageTarget(u, target, sealedDamage, "
            "false, false, ATTACK_TYPE_MAGIC, "
            "DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)",
            judgment,
        )
        self.assertNotIn("WGL_DiagLog", runtime)
        self.assertNotIn("WGL_DIAG_LOG_FILE", globals_text)
        self.assertNotIn("ALAS-WarglaiveLog.txt", runtime)
        self.assertIn("boolean WGL_ROUTE_DEBUG = false", globals_text)
        self.assertIn(
            'string WGL_ROUTE_LOG_FILE = "ALAS-WarglaiveRouteLog.txt"',
            globals_text,
        )
        self.assertIn("PreloadGenEnd(WGL_ROUTE_LOG_FILE)", runtime)

    def test_sealed_frostmourne_adds_active_nova_and_keeps_renamed_proc(
        self,
    ) -> None:
        globals_text = (
            ROOT / "scripts" / "frostmourne" / "g.j"
        ).read_text(encoding="utf-8")
        runtime = (
            ROOT / "scripts" / "frostmourne" / "f.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "integer FR_SEALED_SPELL_ID = 'A191'",
            globals_text,
        )
        self.assertIn(
            "real FR_SEALED_NOVA_RADIUS = 300.0",
            globals_text,
        )
        self.assertIn(
            "function FR_OnSealedNovaCast takes nothing returns nothing",
            runtime,
        )
        self.assertIn(
            "set damage = 50.0 + I2R(GetHeroStr(caster, true)) "
            "* FR_SEALED_NOVA_DAMAGE_MULT",
            runtime,
        )
        self.assertIn(
            "not FR_HasSealedItem(caster)",
            runtime,
        )
        self.assertIn(
            "call TriggerAddAction(fr_spell_trigger, "
            "function FR_OnSealedNovaCast)",
            runtime,
        )
        self.assertIn(
            "integer FR_SEALED_ATTACK_ABILITY = 'A187'",
            globals_text,
        )
        self.assertIn(
            "function FR_SyncItemStats takes unit u, "
            "boolean sealedActive",
            runtime,
        )
        self.assertIn("FR_SyncHiddenItemPassive", runtime)
        self.assertNotIn("FR_FULL_REGEN_ABILITY", globals_text)
        self.assertIn("integer FR_SEALED_NOVA_ABILITY = 'A18A'", globals_text)
        self.assertIn(
            "boolean FR_NATIVE_PASSIVE_ONLY = false",
            globals_text,
        )
        self.assertNotIn("FR_DiagLog", runtime)
        self.assertNotIn("FR_DIAG_LOG_FILE", globals_text)
        self.assertNotIn("ALAS-FrostmourneLog.txt", runtime)
        self.assertNotIn("PreloadGenEnd", runtime)
        self.assertNotIn("PASSIVE_EVENT", runtime)
        self.assertNotIn("PASSIVE_STAT", runtime)
        self.assertNotIn("PASSIVE_AFTER", runtime)
        self.assertNotIn("UnitAddAbility(u, 'A18A')", runtime)
        self.assertNotIn('IssueTargetOrder(dummy, "frostnova"', runtime)
        self.assertNotIn("function FR_OnAttack takes", runtime)
        self.assertIn(
            "real FR_FULL_NOVA_RADIUS = 250.0",
            globals_text,
        )
        self.assertIn(
            "real FR_FULL_NOVA_STAT_MULT = 4.0",
            globals_text,
        )
        self.assertIn(
            "function FR_ApplyPassiveNova takes unit caster, "
            "boolean fullNova, real x, real y returns nothing",
            runtime,
        )
        self.assertIn(
            "function FR_ResolvePassiveNova takes nothing returns nothing",
            runtime,
        )
        self.assertIn(
            "function FR_OnNovaAttackDamage takes nothing returns nothing",
            runtime,
        )
        self.assertIn(
            "set statDamage = I2R(GetHeroStr(caster, true)) "
            "* FR_FULL_NOVA_STAT_MULT",
            runtime,
        )
        self.assertIn(
            "call SaveBoolean(fr_passive_nova_table, "
            "GetHandleId(t), 2, FR_HasFullItem(source))",
            runtime,
        )
        self.assertIn(
            "set statDamage = I2R(GetHeroStr(caster, true)) "
            "* FR_SEALED_NOVA_DAMAGE_MULT",
            runtime,
        )
        self.assertIn(
            "call UnitDamageTarget(caster, victim, statDamage, false, false, "
            "ATTACK_TYPE_MAGIC, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)",
            runtime,
        )
        self.assertNotIn("call UnitRemoveAbility(victim, 'Bfro')", runtime)
        self.assertNotIn("FR_ApplyPassiveSlow4", runtime)
        self.assertIn("if not FR_NATIVE_PASSIVE_ONLY then", runtime)
        self.assertIn(
            "call TriggerRegisterAnyUnitEventBJ(fr_nova_probe_trigger, "
            "EVENT_PLAYER_UNIT_DAMAGED)",
            runtime,
        )
        self.assertIn(
            "call TriggerAddAction(fr_nova_probe_trigger, "
            "function FR_OnNovaAttackDamage)",
            runtime,
        )
        self.assertNotIn("FR_OnPassiveNovaProc", runtime)
        self.assertNotIn("fr_passive_nova_trigger", runtime)
        self.assertIn(
            "set eliteChance = 5",
            self.hand_runtime,
        )

    def test_death_finger_runtime_has_no_dynamic_cooldown_or_mana(
        self,
    ) -> None:
        self.assertNotIn("WG_FingerCooldown", self.hand_runtime)
        self.assertNotIn("WG_FingerSync", self.hand_runtime)
        self.assertNotIn("WG_FingerLevel", self.hand_runtime)
        self.assertNotIn(
            "ConvertAbilityRealLevelField('acdn')",
            self.hand_runtime,
        )
        self.assertNotIn(
            "ConvertAbilityIntegerLevelField('amcs')",
            self.hand_runtime,
        )
        self.assertIn(
            "set refund = I2R(WG_FINGER_MANA)",
            self.hand_runtime,
        )

    def test_time_echo_uses_native_flat_cooldown_reduction(
        self,
    ) -> None:
        cooldown = fields(self.contract_entries["T504"])
        self.assertEqual(self.contract_entries["T504"]["old"], "AIcr")
        self.assertEqual(cooldown["Icr1"], 5.0)
        self.assertEqual(cooldown["Icr2"], 1)
        self.assertEqual(
            cooldown["aub1"],
            "所有技能的冷却时间缩短5秒。",
        )
        for removed in (
            "TT_ApplyActiveCooldownTalent",
            "TT_CooldownEchoTick",
            "TT_ScheduleActiveCooldownTalent",
            "TT_COOLDOWN_ECHO_HT",
            "BlzAdjustUnitAbilityCooldownRemaining",
            "BlzSetUnitAbilityCooldownRemaining",
        ):
            self.assertNotIn(removed, self.runtime)
        on_panel = self.runtime[
            self.runtime.index("function TT_OnPanelAbility takes"):
            self.runtime.index("function TT_OnHeroDeath takes")
        ]
        self.assertNotIn("CooldownTalent", on_panel)
        talent_globals = (
            ROOT / "scripts" / "talent-test" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertNotIn("TT_COOLDOWN_ECHO_HT", talent_globals)
        warglaive = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        finish = warglaive[
            warglaive.index("function WGL_FinishCharge takes"):
            warglaive.index("function WGL_CancelChargeForUnit takes")
        ]
        self.assertNotIn("T504", finish)
        self.assertNotIn("16.0", finish)
        self.assertNotIn("cooldownRemaining - 5.0", finish)
        self.assertNotIn("BlzAdjustUnitAbilityCooldownRemaining", finish)
        self.assertNotIn("BlzSetUnitAbilityCooldownRemaining", finish)
        self.assertNotIn("T504", warglaive)
        self.assertIn("function WGL_GetChargeCooldown takes", warglaive)
        self.assertNotIn("WGL_AgilityNode(caster, 'T504')", warglaive)
        self.assertNotIn("WGL_EnsureChargeCooldown", warglaive)
        self.assertNotIn("BlzGetAbilityCooldown", warglaive)
        self.assertEqual(
            warglaive.count(
                "call BlzStartUnitAbilityCooldown("
                "caster, abilityId, cooldownDuration)"
            ),
            2,
        )
        self.assertNotIn("BlzAdjustUnitAbilityCooldownRemaining", warglaive)
        self.assertNotIn("BlzSetUnitAbilityCooldownRemaining", warglaive)
        order_handler = warglaive[
            warglaive.index("function WGL_OnChargeOrder takes"):
            warglaive.index("function WGL_OnCharge takes")
        ]
        self.assertIn(
            "call WGL_IssueChargeInternalStop(caster)",
            order_handler,
        )
        self.assertIn(
            "if WGL_IsRouteMode(terrainMode) then",
            warglaive,
        )
        self.assertIn(
            "elseif traveled >= chargeDistance or "
            "blockedByPathing or blockedByTree then",
            warglaive,
        )
        warglaive_globals = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "WGL_CHARGE_COOLDOWN = 16.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_SEALED_CHARGE_COOLDOWN = 20.0",
            warglaive_globals,
        )
        self.assertIn(
            "WGL_SEALED_CHARGE_DAMAGE_MULT = 1.5",
            warglaive_globals,
        )
        self.assertNotIn("WGL_CHARGE_RELEASE_MARGIN", warglaive_globals)
        compat = (
            ROOT / "tools" / "war3map-injector" / "reforged_compat.j"
        ).read_text(encoding="utf-8")
        self.assertNotIn(
            "BlzAdjustUnitAbilityCooldownRemaining",
            compat,
        )
        self.assertNotIn(
            "BlzSetUnitAbilityCooldownRemaining",
            compat,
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
        expected_range = 800.0
        fixed_mana = 100
        for level in range(1, 8):
            self.assertEqual(values[("aran", level)], expected_range)
            self.assertEqual(values[("acdn", level)], 15.0)
            self.assertEqual(values[("amcs", level)], fixed_mana)
            self.assertEqual(values[("Nfd3", level)], 0.0)

    def test_regular_death_finger_uses_fixed_cooldown_and_mana(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp:
            ability_path = Path(temp) / "wing.w3a"
            env = os.environ.copy()
            env["WINGS_CONFIG"] = TALENT.WING_CONFIG
            subprocess.run(
                [
                    sys.executable,
                    str(INJECTOR / "gen_wing.py"),
                    str(ability_path),
                ],
                check=True,
                capture_output=True,
                env=env,
            )
            _version, objects, _end = DOBJ.read_objects(
                str(ability_path)
            )
        entries = [
            entry for entry in objects if entry[2] == "A100"
        ]
        self.assertEqual(len(entries), 1)
        values = {
            (modification[0], modification[2]): modification[4]
            for modification in entries[0][3]
        }
        self.assertEqual(values[("alev", 0)], 7)
        for level in range(1, 8):
            self.assertEqual(values[("acdn", level)], 15.0)
            self.assertEqual(values[("amcs", level)], 100)

    def test_seraph_mana_regen_uses_proven_item_fraction_field(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            ability_path = Path(temp) / "wing.w3a"
            env = os.environ.copy()
            env["WINGS_CONFIG"] = TALENT.WING_CONFIG
            subprocess.run(
                [
                    sys.executable,
                    str(INJECTOR / "gen_wing.py"),
                    str(ability_path),
                ],
                check=True,
                capture_output=True,
                env=env,
            )
            _version, objects, _end = DOBJ.read_objects(
                str(ability_path)
            )
        config = importlib.import_module(TALENT.WING_CONFIG)
        brilliance_id = config.ABIL["aura_brill"]
        entry = next(
            row for row in objects if row[2] == brilliance_id
        )
        self.assertEqual(entry[1], "AIrm")
        values = {
            (modification[0], modification[2], modification[3]):
                modification[4]
            for modification in entry[3]
        }
        self.assertAlmostEqual(values[("Imrp", 1, 1)], 3.0)
        self.assertNotIn(("Hab1", 1, 1), values)
        self.assertNotIn(("Hab2", 1, 2), values)

    def test_seraph_visual_aura_is_zero_value_and_booked(self) -> None:
        config_name = "wings_config_offline_template"
        with tempfile.TemporaryDirectory() as temp:
            ability_path = Path(temp) / "wing.w3a"
            env = os.environ.copy()
            env["WINGS_CONFIG"] = config_name
            subprocess.run(
                [
                    sys.executable,
                    str(INJECTOR / "gen_wing.py"),
                    str(ability_path),
                ],
                check=True,
                capture_output=True,
                env=env,
            )
            _version, objects, _end = DOBJ.read_objects(
                str(ability_path)
            )
        config = importlib.import_module(config_name)
        regen_id = config.ABIL["aura_brill"]
        visual_id = config.ABIL["aura_brill_visual"]
        regen = next(row for row in objects if row[2] == regen_id)
        visual = next(row for row in objects if row[2] == visual_id)
        book = next(
            row for row in objects
            if row[2] == config.ABIL["book_seraph"]
        )

        self.assertEqual(regen[1], "AIrm")
        regen_fields = {
            (modification[0], modification[2], modification[3]):
                modification[4]
            for modification in regen[3]
        }
        self.assertAlmostEqual(regen_fields[("Imrp", 1, 1)], 3.0)
        self.assertNotIn(("abuf", 1, 0), regen_fields)

        self.assertEqual(visual[1], "AHab")
        visual_fields = {
            (modification[0], modification[2], modification[3]):
                modification[4]
            for modification in visual[3]
        }
        self.assertEqual(visual_fields[("Hab1", 1, 1)], 0.0)
        self.assertEqual(visual_fields[("Hab2", 1, 2)], 0)
        self.assertAlmostEqual(
            visual_fields[("aare", 1, 0)],
            config.COMMON["aura_radius"],
        )
        self.assertEqual(
            visual_fields[("abuf", 1, 0)].decode("utf-8"),
            config.BUFFS["aura_brill"],
        )
        self.assertEqual(visual_fields[("aite", 0, 0)], 0)

        book_fields = {
            (modification[0], modification[2], modification[3]):
                modification[4]
            for modification in book[3]
        }
        book_abilities = book_fields[("spb1", 1, 1)].decode(
            "utf-8"
        ).split(",")
        self.assertIn(regen_id, book_abilities)
        self.assertIn(visual_id, book_abilities)

    def test_losttemple_forsaken_config_keeps_seraph_visual_separate(
        self,
    ) -> None:
        config = importlib.import_module("wings_config_forsaken_301")
        self.assertEqual(config.ABIL["aura_brill"], "W073")
        self.assertEqual(config.ABIL["aura_brill_visual"], "W098")
        self.assertEqual(config.BUFFS["aura_brill"], "BHab")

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
            "function TT_ResetTalentsForTarget takes "
            "unit u, integer targetTalentId returns nothing"
        )
        end = self.runtime.index("\nendfunction", start)
        reset_body = self.runtime[start:end]
        self.assertIn("call TT_ClearTalentArtifact(u)", reset_body)
        self.assertIn("call UnitRemoveAbility(u, 'T480')", reset_body)
        self.assertIn("call UnitRemoveAbility(u, 'T481')", reset_body)
        self.assertIn("call UnitRemoveAbility(u, 'T482')", reset_body)
        self.assertNotIn(
            "if GetUnitAbilityLevel(u, 'T480') > 0",
            reset_body,
        )

    def test_contract_tier_six_uses_native_markers_and_attributes(self) -> None:
        self.assertEqual(self.contract_entries["T503"]["old"], "AIst")
        self.assertEqual(
            fields(self.contract_entries["T503"])["atp1"],
            "契约觉醒",
        )
        self.assertIn(
            "若有本命神器，获得一次性符文石",
            fields(self.contract_entries["T503"])["aub1"],
        )
        self.assertIn(
            "若有本源专精，主属性额外 +15",
            fields(self.contract_entries["T503"])["aub1"],
        )
        self.assertIn(
            "持有 Alpha 工程终端时，升级为卓越工程终端。",
            fields(self.contract_entries["T503"])["aub1"],
        )
        self.assertNotIn(
            "建筑攻速光环 +100%",
            fields(self.contract_entries["T503"])["aub1"],
        )
        self.assertNotIn(
            "均衡契约",
            fields(self.contract_entries["T503"])["aub1"],
        )
        self.assertEqual(self.contract_entries["T504"]["old"], "AIcr")
        self.assertEqual(self.contract_entries["T505"]["old"], "AIst")
        self.assertNotIn(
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
            self.assertEqual(item["utub"], item["ides"])
            self.assertTrue(
                item["utub"].startswith("|cffff4444封印反噬：")
            )
            self.assertNotIn("封印神器|r|n|n", item["utub"])
            self.assertNotIn("弱化", item["utub"])
            self.assertNotIn("不提供", item["utub"])

        hand = fields(self.items[TALENT.SEALED_ARTIFACT_HAND_ID])["utub"]
        self.assertIn("智力+5。|n", hand)
        self.assertNotIn("死亡之指：对英雄造成", hand)
        self.assertIn(
            "|cff5ddf26重击：攻击时有4%概率造成"
            "300点额外伤害并眩晕。|r",
            hand,
        )
        self.assertNotIn("装备后获得技能", hand)

        glaive = fields(self.items[TALENT.SEALED_ARTIFACT_WARGLAIVE_ID])["utub"]
        self.assertIn("敏捷+10。|n", glaive)
        self.assertIn("|cff5ddf26攻击速度+30%。|r|n", glaive)
        self.assertNotIn("雷霆冲锋：", glaive)
        self.assertNotIn("不会触发命中叠层", glaive)
        self.assertIn(
            "|cff5ddf26裂波：普通攻击有15%概率触发，"
            "攻击英雄时为30%，暴击时为30%；",
            glaive,
        )
        self.assertNotIn("装备后获得技能", glaive)
        self.assertNotIn("封印裂波", glaive)
        self.assertNotIn("不提供雷霆冲锋", glaive)

        frost = fields(
            self.items[TALENT.SEALED_ARTIFACT_FROSTMOURNE_ID]
        )["utub"]
        self.assertIn("攻击力+15。|n", frost)
        self.assertIn("攻击速度+25%。|n", frost)
        self.assertIn("魔法回复+50%。|n", frost)
        self.assertNotIn("霜冻新星：向敌方单位", frost)
        self.assertIn(
            "|cff5ddf26霜寒余波：普通攻击有15%概率触发，"
            "攻击英雄时为30%，暴击时为30%；"
            "对250范围内敌人造成50+力量×2伤害，并减速4秒。",
            frost,
        )
        self.assertNotIn("装备后获得技能", frost)
        self.assertNotIn("封印霜冻新星", frost)
        self.assertNotIn("不提供冰封践踏", frost)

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
            warglaive_command = (
                warglaive / "f.j"
            ).read_text(encoding="utf-8")
            self.assertIn(
                "call UnitAddAbility(u, WGL_SEALED_CHARGE_ABILITY)",
                warglaive_command,
            )
            self.assertIn(
                "call UnitRemoveAbility(u, WGL_SEALED_CHARGE_ABILITY)",
                warglaive_command,
            )
            self.assertIn(
                "FR_HasSealedItem",
                (frost / "f.j").read_text(encoding="utf-8"),
            )
            frost_command = (
                frost / "f.j"
            ).read_text(encoding="utf-8")
            self.assertIn(
                "call UnitAddAbility(u, FR_SEALED_SPELL_ID)",
                frost_command,
            )
            self.assertIn(
                "call UnitRemoveAbility(u, FR_SEALED_SPELL_ID)",
                frost_command,
            )


if __name__ == "__main__":
    unittest.main()
