from __future__ import annotations

import sys
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
ROOT = INJECTOR.parents[1]
SCRIPT = ROOT / "scripts" / "talent-test" / "f.j"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import build_losttemple_talent_tree as TALENT  # noqa: E402


class TierThreeTalentBalanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.entries = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries()
        }
        cls.contract_entries = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries(
                artifact_contract=True
            )
        }

    @staticmethod
    def field(ident: str, field_id: str, level: int = 1) -> object:
        entry = TierThreeTalentBalanceTests.entries[ident]
        return next(
            mod[4]
            for mod in entry["mods"]
            if mod[0] == field_id and mod[2] == level
        )

    def test_tier_three_values(self) -> None:
        self.assertEqual(self.field("T103", "Isx1"), 0.35)
        self.assertEqual(self.entries["T104"]["old"], "AIst")
        self.assertEqual(self.field("T216", "Iatt"), 30)
        self.assertEqual(self.field("T217", "Ilif"), 600)
        self.assertEqual(self.field("T208", "Isx1"), 0.20)
        self.assertEqual(self.field("T209", "Imvb"), 40)

    def test_hybrid_uses_the_current_fixed_values(self) -> None:
        self.assertEqual(
            self.field("T208", "Isx1") * 2,
            0.40,
        )
        self.assertEqual(
            self.field("T209", "Imvb") * 2,
            80,
        )

    def test_tooltips_match_the_object_values(self) -> None:
        self.assertEqual(
            self.field("T103", "aub1"),
            "攻击速度 +35%。",
        )
        self.assertEqual(
            self.field("T104", "aub1"),
            "召唤物获得最大生命 +600、攻击力 +30。",
        )
        self.assertEqual(
            self.field("T105", "aub1"),
            "攻击速度 +20%，移动速度 +40。",
        )

    def test_tier_one_values(self) -> None:
        self.assertEqual(self.field("T201", "Ihpr"), 8)
        self.assertEqual(self.field("T203", "Imrp"), 3.0)
        self.assertEqual(self.field("T206", "Ihpr"), 4)
        self.assertEqual(self.field("T207", "Imrp"), 1.5)

    def test_second_tier_is_fixed(self) -> None:
        self.assertEqual(self.field("T106", "alev", 0), 1)
        self.assertEqual(self.field("T107", "alev", 0), 1)
        self.assertEqual(self.field("T108", "alev", 0), 1)
        self.assertIn("350", self.field("T106", "aub1"))
        self.assertIn("90", self.field("T107", "aub1"))
        self.assertIn("层数×6", self.field("T108", "aub1"))

    def test_double_lifesteal_uses_native_passives(self) -> None:
        self.assertEqual(self.entries["T112"]["old"], "AIst")
        self.assertEqual(self.entries["T113"]["old"], "AIst")
        self.assertEqual(self.entries["T114"]["old"], "AIst")
        self.assertEqual(self.entries["T212"]["old"], "AOcr")
        self.assertEqual(self.entries["T213"]["old"], "AIsr")
        self.assertEqual(self.entries["T214"]["old"], "AIlv")
        self.assertEqual(self.entries["T215"]["old"], "AIsc")
        self.assertEqual(self.entries["T210"]["old"], "AIvx")
        self.assertEqual(self.entries["T211"]["old"], "AIsv")
        self.assertEqual(self.field("T212", "Ocr1"), 25.0)
        self.assertEqual(self.field("T212", "Ocr2"), 2.0)
        self.assertEqual(self.field("T213", "isr2"), 0.15)
        self.assertEqual(self.field("T214", "Ilv1"), 0.15)
        self.assertEqual(self.field("T215", "Ocr1"), 20.0)
        self.assertEqual(self.field("T215", "Ixr2"), 50.0)
        self.assertEqual(self.field("T210", "Ivam"), 0.20)
        self.assertEqual(self.field("T211", "Isv1"), 0.15)
        self.assertEqual(self.field("T114", "atp1"), "血契回响")
        self.assertEqual(self.field("T112", "aub1"), "斗志 +15%，魔法抗性 +15%。")

    def test_summon_seal_objects_and_artifacts_use_distinct_icons(self) -> None:
        t104 = {
            mod[0]: mod[4]
            for mod in self.entries["T104"]["mods"]
        }
        t117 = {
            mod[0]: mod[4]
            for mod in self.entries["T117"]["mods"]
        }
        t216 = {
            mod[0]: mod[4]
            for mod in self.entries["T216"]["mods"]
        }
        t217 = {
            mod[0]: mod[4]
            for mod in self.entries["T217"]["mods"]
        }
        self.assertEqual(t104["aart"], TALENT.ICON_SUMMON_SEAL)
        self.assertEqual(t216["aite"], 0)
        self.assertEqual(t217["aite"], 0)
        self.assertEqual(self.entries["T216"]["old"], "AItx")
        self.assertEqual(self.entries["T217"]["old"], "AIl2")
        contract_t500 = {
            mod[0]: mod[4]
            for mod in self.contract_entries["T500"]["mods"]
        }
        self.assertEqual(contract_t500["aart"], TALENT.ICON_FROST)
        self.assertEqual(t117["aart"], TALENT.ICON_ICE_CROWN)

    def test_runtime_uses_fixed_values(self) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("attackDamage * 0.20", script)
        self.assertIn("return 350.0", script)
        self.assertIn("return 90", script)
        self.assertIn("I2R(stacks * 6)", script)
        self.assertIn("set damage = 120.0", script)
        self.assertIn("stun=1.0", script)
        self.assertIn("call TT_SyncTalentPassive(u, 'T210', vampiric)", script)
        self.assertIn("call TT_SyncTalentPassive(u, 'T211', vampiric)", script)
        self.assertIn("call TT_SyncTalentPassive(u, 'T212', critical)", script)
        self.assertIn("call TT_SyncTalentPassive(u, 'T213', immortal)", script)
        self.assertIn("call TT_SyncTalentPassive(u, 'T214', immortal)", script)
        self.assertIn("call TT_SyncTalentPassive(u, 'T215', spellCritical)", script)
        self.assertIn(
            "function TT_OnSummonSealEnter takes nothing returns nothing",
            script,
        )
        self.assertIn(
            "TriggerRegisterEnterRectSimple(TT_SUMMON_SEAL_TRIGGER, GetPlayableMapRect())",
            script,
        )
        self.assertIn("call UnitAddAbility(u, 'T216')", script)
        self.assertIn("call UnitAddAbility(u, 'T217')", script)
        self.assertNotIn("damage * 0.85", script)
        self.assertNotIn("TALENT_SPELL_CRIT", script)
        self.assertNotIn("GetEventDamage() * 1.50", script)
        self.assertNotIn(
            "call TT_SyncAttributeTalent(u, 'T106'",
            script,
        )

    def test_selected_talent_nodes_never_leak_to_hero_card(self) -> None:
        script = SCRIPT.read_text(encoding="utf-8")

        self.assertIn(
            "function TT_HideSelectedTalentAbilities takes unit u returns nothing",
            script,
        )
        self.assertIn(
            "function TT_HideFifthTierAbilities takes unit u returns nothing",
            script,
        )
        self.assertNotIn(
            "function TT_RevealSelectedTalentAbilities",
            script,
        )
        self.assertNotIn(
            "call BlzUnitHideAbility(u, abilityId, false)",
            script,
        )
        for ability_id in (
            "T112",
            "T113",
            "T114",
            "T210",
            "T211",
            "T212",
            "T213",
            "T214",
            "T215",
        ):
            self.assertIn(
                "call BlzUnitHideAbility(u, '%s', true)" % ability_id,
                script,
            )
        child_start = script.index(
            "function TT_EnsureTalentChild takes unit u"
        )
        child_end = script.index("endfunction", child_start)
        child_body = script[child_start:child_end]
        self.assertIn(
            "call BlzUnitHideAbility(u, abilityId, true)",
            child_body,
        )


if __name__ == "__main__":
    unittest.main()
