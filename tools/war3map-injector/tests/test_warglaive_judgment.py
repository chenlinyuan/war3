from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import add_warglaive_lt30 as WGL  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


def _objects_by_id(entries: list[tuple]) -> dict[str, tuple]:
    return {
        entry[2].replace("\0", ""): entry
        for entry in entries
    }


class WarglaiveJudgmentTests(unittest.TestCase):
    def test_frostmourne_descriptions_match_jass_and_lua_damage_modes(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            sources = ITEM.extract_object_sources(work)
            ITEM.patch_frostmourne_source(sources)
            _version, item_entries = ITEM.read_objects_from_path(
                sources["w3t"], "w3t"
            )
            _version, ability_entries = ITEM.read_objects_from_path(
                sources["w3a"], "w3a"
            )
            jass_item = _objects_by_id(item_entries)["I105"]
            jass_fields = {
                mod[0]: ITEM.decode_value(mod[4])
                for mod in jass_item[3]
            }

            ITEM.patch_frostmourne_source(
                sources,
                strength_nova=False,
            )
            _version, item_entries = ITEM.read_objects_from_path(
                sources["w3t"], "w3t"
            )
            lua_item = _objects_by_id(item_entries)["I105"]
            lua_fields = {
                mod[0]: ITEM.decode_value(mod[4])
                for mod in lua_item[3]
            }

        abilities = _objects_by_id(ability_entries)
        self.assertNotIn("A106", abilities)
        self.assertEqual(jass_fields["utub"], ITEM.FROSTMOURNE_ITEM_TOOLTIP)
        self.assertEqual(jass_fields["ides"], jass_fields["utub"])
        self.assertIn("150+力量×4", jass_fields["utub"])
        self.assertIn("100+力量×4", jass_fields["utub"])
        self.assertNotIn("攻击速度", jass_fields["utub"])
        self.assertEqual(
            lua_fields["utub"],
            ITEM.FROSTMOURNE_NATIVE_ITEM_TOOLTIP,
        )
        self.assertEqual(lua_fields["ides"], lua_fields["utub"])
        self.assertNotIn("力量×4", lua_fields["utub"])

    def test_judgment_uses_exact_ahts_clone_for_the_native_wave(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            sources = ITEM.extract_object_sources(work)
            ITEM.patch_warglaive_sources(sources)
            _version, item_entries = ITEM.read_objects_from_path(
                sources["w3t"], "w3t"
            )
            _version, ability_entries = ITEM.read_objects_from_path(
                sources["w3a"], "w3a"
            )

        items = _objects_by_id(item_entries)
        abilities = _objects_by_id(ability_entries)
        item_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in items["I106"][3]
        }

        self.assertEqual(item_fields["iabi"], "A110,A111,A112")
        self.assertEqual(item_fields["icid"], "")
        self.assertNotIn("Aclq", item_fields["iabi"])
        self.assertIn(WGL.JUDGMENT_NAME, item_fields["utub"])
        self.assertIn(WGL.JUDGMENT_WAVE_NAME, item_fields["ides"])
        self.assertIn("30%", item_fields["utub"])
        self.assertIn("45%", item_fields["utub"])
        self.assertIn("100点基础伤害", item_fields["utub"])
        self.assertIn("敏捷100%", item_fields["utub"])
        self.assertNotIn("顺劈", item_fields["utub"])
        self.assertNotIn("圣光", item_fields["utub"])
        self.assertEqual(abilities["A112"][1].replace("\0", ""), "AHTj")
        judgment_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in abilities["A112"][3]
        }
        for ident in ("A110", "A111", "A112", "A114", "A116"):
            icon_fields = {
                mod[0]: ITEM.decode_value(mod[4])
                for mod in abilities[ident][3]
                if mod[0] in ("aart", "arar")
            }
            self.assertEqual(
                icon_fields,
                {
                    "aart": ITEM.DEMON_WARGLAIVE_ICON,
                    "arar": ITEM.DEMON_WARGLAIVE_ICON,
                },
            )
            self.assertNotIn(WGL.ICON_PATH, icon_fields.values())
        self.assertEqual(judgment_fields["opp1"], "A114")
        self.assertEqual(
            judgment_fields["oap1"],
            str(WGL.JUDGMENT_NORMAL_CHANCE),
        )
        self.assertEqual(
            judgment_fields["oap2"],
            str(WGL.JUDGMENT_HERO_CHANCE),
        )
        self.assertEqual(
            judgment_fields["oap3"],
            str(WGL.JUDGMENT_BACKUP_CHANCE),
        )
        self.assertEqual(
            judgment_fields["oap4"],
            str(WGL.JUDGMENT_CRITICAL_CHANCE),
        )
        self.assertEqual(judgment_fields["aite"], "1")
        self.assertEqual(abilities["A114"][1].replace("\0", ""), "AHTs")
        a114_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in abilities["A114"][3]
        }
        self.assertAlmostEqual(
            float(a114_fields.get("Osh1", "-1")),
            WGL.JUDGMENT_WAVE_DAMAGE,
        )
        for field in (
            "Osh2", "Osh3", "Osh4",
            "aare", "aran", "acdn", "amcs",
            "aani", "atar", "aite", "aher",
        ):
            self.assertNotIn(field, a114_fields)
        self.assertNotIn("AHTj", abilities)
        self.assertNotIn("AHTs", abilities)

        script = (
            INJECTOR.parent.parent
            / "scripts"
            / "warglaive"
            / "f.j"
        ).read_text(encoding="utf-8")
        for runtime in (script,):
            judgment_runtime = runtime
            if runtime is script:
                judgment_runtime = script[
                    script.index("function WGL_OnGrowthAttack"):
                    script.index("function WGL_IsTreeType")
                ]
            self.assertNotIn("WGL_TryJudgment", runtime)
            self.assertNotIn("WGL_SyncJudgmentLevel", runtime)
            self.assertNotIn('OrderId("shockwave")', runtime)
            self.assertNotIn("BlzSetAbilityRealLevelField", judgment_runtime)
            self.assertNotIn("WGL_SyncJudgmentDamage", runtime)
            self.assertNotIn("UnitAddAbility(u, 'AHTj')", runtime)
            self.assertNotIn("UnitRemoveAbility(u, 'AHTj')", runtime)
            self.assertNotIn("call BlzUnitHideAbility(u, 'AHTj', true)", runtime)
            self.assertIn("UnitAddAbility(u, 'A114')", runtime)
            self.assertIn("UnitRemoveAbility(u, 'A114')", runtime)
            self.assertIn("call BlzUnitHideAbility(u, 'A114', true)", runtime)
            self.assertIn("EVENT_PLAYER_HERO_LEVEL", runtime)
            self.assertNotIn("ConvertAbilityRealLevelField('Osh1')", runtime)
            self.assertNotIn("BlzGetAbilityRealLevelField", judgment_runtime)
            self.assertNotIn("WGL_LogAppend", runtime)
            self.assertIn("GetEventDamage()", runtime)
            self.assertIn("EVENT_PLAYER_UNIT_SPELL_CAST", runtime)
            self.assertIn("WGL_JUDGMENT_HT", runtime)
            self.assertIn("WGL_JUDGMENT_CAST_HT", runtime)
            self.assertIn("WGL_CAST_REGISTER_HT", runtime)
            self.assertIn(
                "GetTriggerEventId() == EVENT_PLAYER_UNIT_SPELL_CAST",
                runtime,
            )
            self.assertNotIn("BlzSetEventDamage(judgmentBonus)", runtime)
            self.assertIn(
                "UnitDamageTarget(attacker, victim, judgmentDamage",
                runtime,
            )
            self.assertIn(
                "judgmentDamage, false, false",
                runtime,
            )
            self.assertIn(
                "WGL_JUDGMENT_BASE_DAMAGE + I2R(agility)",
                runtime,
            )
            self.assertIn("WGL_APPLYING_JUDGMENT_DAMAGE", runtime)
            self.assertIn(
                "eventDamage >= 0.0 and judgmentHits > 0",
                runtime,
            )
            self.assertIn("WGL_RegisterJudgmentTargets", runtime)
            self.assertIn("WGL_JudgmentExpire", runtime)
            self.assertIn("WGL_JUDGMENT_DAMAGE_WINDOW", runtime)

        globals_text = (
            INJECTOR.parent.parent
            / "scripts"
            / "warglaive"
            / "g.j"
        ).read_text(encoding="utf-8")
        for runtime in (globals_text,):
            self.assertNotIn("WGL_LOG_FILE", runtime)
            self.assertNotIn("WGL_LOG_TIMER", runtime)
            self.assertNotIn("WGL_LOG_SAMPLE_HT", runtime)
            self.assertNotIn("WGL_LogAppend", script)
            self.assertIn("WGL_JUDGMENT_DAMAGE_WINDOW = 1.0", runtime)
            self.assertIn("WGL_JUDGMENT_BASE_DAMAGE = 100.0", runtime)
            self.assertIn("WGL_JUDGMENT_PATH_LENGTH = 900.0", runtime)

        legacy = script
        self.assertNotIn(
            "call UnitRemoveAbility(u, 'A116')",
            legacy,
        )
        self.assertIn(
            "if WGL_ITEM_ACTIVE and WGL_USE_EQUIPMENT_SLOTS then\n"
            "        return",
            legacy,
        )
        self.assertIn(
            "if not WGL_ITEM_ACTIVE and GetTriggerEventId() == "
            "EVENT_PLAYER_UNIT_DROP_ITEM",
            legacy,
        )

    def test_frostmourne_icons_use_existing_client_art(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            sources = ITEM.extract_object_sources(work)
            ITEM.patch_frostmourne_source(sources)
            _version, ability_entries = ITEM.read_objects_from_path(
                sources["w3a"], "w3a"
            )
        abilities = _objects_by_id(ability_entries)
        icon_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in abilities["A105"][3]
            if mod[0] in ("aart", "arar")
        }
        self.assertEqual(
            icon_fields,
            {
                "aart": ITEM.FROSTMOURNE_ACTIVE_ICON,
                "arar": ITEM.FROSTMOURNE_ACTIVE_ICON,
            },
        )
        self.assertNotIn(
            r"ReplaceableTextures\CommandButtons\BTNFrostNova.blp",
            icon_fields.values(),
        )
        a170_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in abilities["A170"][3]
            if mod[0] in ("Ufn1", "Ufn2")
        }
        self.assertEqual(
            a170_fields,
            {"Ufn1": "100.0", "Ufn2": "150.0"},
        )
        a170_copy = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in abilities["A170"][3]
            if mod[0] in ("atp1", "aub1")
        }
        self.assertEqual(
            a170_copy,
            {
                "atp1": "霜冻新星",
                "aub1": (
                    "对主目标造成150点伤害，"
                    "对250范围内其他敌人造成100点伤害，并减速4秒。"
                ),
            },
        )
        self.assertEqual(abilities["A170"][1], "Acrz")
        self.assertAlmostEqual(
            float(
                next(
                    ITEM.decode_value(mod[4])
                    for mod in abilities["A170"][3]
                    if mod[0] == "acdn"
                )
            ),
            0.01,
            places=4,
        )
        slow_fields = {
            (mod[0], mod[2], mod[3]): ITEM.decode_value(mod[4])
            for mod in abilities["A171"][3]
        }
        self.assertEqual(slow_fields[("Slo1", 4, 1)], "0.5")
        self.assertEqual(slow_fields[("Slo2", 4, 2)], "0.5")
        self.assertEqual(slow_fields[("adur", 4, 0)], "4.0")
        self.assertEqual(slow_fields[("abuf", 4, 0)], "Bslo")
        trigger = abilities[ITEM.FROSTMOURNE_NOVA_TRIGGER_ID]
        self.assertEqual(trigger[1], "AHTj")
        self.assertNotEqual(trigger[1], "Aoas")
        trigger_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in trigger[3]
        }
        self.assertEqual(trigger_fields["opp1"], "A170")
        self.assertEqual(trigger_fields["oap1"], "30")
        self.assertEqual(trigger_fields["oap2"], "45")
        self.assertEqual(trigger_fields["oap3"], "30")
        self.assertEqual(trigger_fields["oap4"], "45")
        self.assertEqual(trigger_fields["aite"], "1")

    def test_injected_models_are_classic_v800_for_sd_graphics(self) -> None:
        assets_dir = (
            INJECTOR.parent.parent
            / "heroes"
            / "frostmourne"
            / "assets"
        )
        for filename, _internal in ITEM.FR_ASSETS:
            path = assets_dir / filename
            data = path.read_bytes()
            if path.suffix.lower() != ".mdx":
                continue
            self.assertEqual(
                ITEM.mdx_version(data),
                800,
                filename + " must remain loadable in classic graphics",
            )
        silent = (
            assets_dir / "DemonBoltImpactSilent.mdx"
        ).read_bytes()
        self.assertNotIn(b"EVTS", silent)

    def test_native_deepsea_bag_item_active_contract(self) -> None:
        game = DOBJ.GameBase(locale="zhcn", balance=None)
        deepsea_bag = game.table("item")["edbw"]
        shockwave = game.table("ability")["Adbw"]
        self.assertEqual(deepsea_bag.get("abillist"), "Adbw")
        self.assertEqual(shockwave.get("code"), "AUcs")
        self.assertEqual(shockwave.get("order"), "channel")
        self.assertEqual(shockwave.get("item"), "0")
        self.assertEqual(shockwave.get("hero"), "0")

    def test_item_mode_carries_deepsea_style_active_in_iabi(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            sources = ITEM.extract_object_sources(work)
            ITEM.patch_warglaive_sources(sources)
            shutil.copy2(sources["w3t"], work / "merged.w3t")
            shutil.copy2(sources["w3a"], work / "merged.w3a")
            real_set = ITEM.set_object_mod_value

            def set_supported_object(
                path, ext, ident, field, level, column, value
            ):
                if (ext, ident) in (("w3t", "I106"), ("w3a", "A113")):
                    return real_set(
                        path, ext, ident, field, level, column, value
                    )
                return None

            with mock.patch.object(
                ITEM, "set_object_mod_value", side_effect=set_supported_object
            ):
                ITEM.configure_equipment_ownership(work, item_active=True)
            _version, item_entries = ITEM.read_objects_from_path(
                work / "merged.w3t", "w3t"
            )
            _version, ability_entries = ITEM.read_objects_from_path(
                work / "merged.w3a", "w3a"
            )

        items = _objects_by_id(item_entries)
        abilities = _objects_by_id(ability_entries)
        item_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in items["I106"][3]
        }
        charge_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in abilities["A113"][3]
        }
        self.assertEqual(item_fields["iabi"], "A113,A110,A111,A112")
        self.assertEqual(item_fields["icid"], "A113")
        self.assertEqual(item_fields["icla"], "Equipment")
        self.assertEqual(item_fields["iequ"], "Trinket")
        self.assertEqual(item_fields["iusa"], "0")
        self.assertEqual(charge_fields["aite"], "1")
        self.assertEqual(charge_fields["aher"], "0")
        self.assertEqual(abilities["A113"][1], "ANcl")
        self.assertEqual(charge_fields["aord"], "wglcharge")
        self.assertEqual(charge_fields["Ncl2"], "2")
        self.assertEqual(charge_fields["Ncl5"], "0")
        self.assertEqual(charge_fields["Ncl6"], "wglcharge")
        self.assertEqual(charge_fields["aran"], "1200.0")

    def test_item_mode_hides_passive_command_buttons(self) -> None:
        script = (
            INJECTOR.parent.parent
            / "scripts"
            / "warglaive"
            / "f.j"
        ).read_text(encoding="utf-8")
        hide_passives = script[
            script.index("function WGL_HideItemPassives takes"):
            script.index("function WGL_SyncUnit takes")
        ]
        sync_unit = script[
            script.index("function WGL_SyncUnit takes"):
            script.index("function WGL_DeferredSync takes")
        ]

        for ident in ("A110", "A111", "A112"):
            self.assertIn(
                "call BlzUnitHideAbility(u, '%s', true)" % ident,
                hide_passives,
            )
        self.assertIn("if hasFull then", sync_unit)
        self.assertIn("call WGL_HideItemPassives(u)", sync_unit)

    def test_command_mode_keeps_active_on_hero_ability(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            sources = ITEM.extract_object_sources(work)
            ITEM.patch_warglaive_sources(sources)
            shutil.copy2(sources["w3t"], work / "merged.w3t")
            shutil.copy2(sources["w3a"], work / "merged.w3a")
            real_set = ITEM.set_object_mod_value

            def set_supported_object(
                path, ext, ident, field, level, column, value
            ):
                if (ext, ident) in (("w3t", "I106"), ("w3a", "A113")):
                    return real_set(
                        path, ext, ident, field, level, column, value
                    )
                return None

            with mock.patch.object(
                ITEM, "set_object_mod_value", side_effect=set_supported_object
            ):
                ITEM.configure_equipment_ownership(
                    work, item_active=False
                )
            _version, item_entries = ITEM.read_objects_from_path(
                work / "merged.w3t", "w3t"
            )
            _version, ability_entries = ITEM.read_objects_from_path(
                work / "merged.w3a", "w3a"
            )

        items = _objects_by_id(item_entries)
        abilities = _objects_by_id(ability_entries)
        item_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in items["I106"][3]
        }
        charge_fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in abilities["A113"][3]
        }
        self.assertEqual(item_fields["iabi"], "A110,A111,A112")
        self.assertEqual(item_fields["icid"], "")
        self.assertEqual(item_fields["iusa"], "0")
        self.assertEqual(charge_fields["aite"], "0")
        self.assertEqual(abilities["A113"][1], "ANcl")
        self.assertEqual(charge_fields["aord"], "wglcharge")
        self.assertEqual(charge_fields["Ncl2"], "2")
        self.assertEqual(charge_fields["Ncl5"], "0")
        self.assertEqual(charge_fields["Ncl6"], "wglcharge")
        self.assertEqual(charge_fields["aran"], "1200.0")


if __name__ == "__main__":
    unittest.main()
