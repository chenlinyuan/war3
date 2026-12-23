from __future__ import annotations

import importlib
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
OFFLINE = ROOT / "tools" / "alas-offline"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))
sys.path.insert(0, str(OFFLINE))

import add_warglaive_lt30 as WGL  # noqa: E402
import build_engineering_terminal as ENGINEERING  # noqa: E402
import build_losttemple_talent_tree as TALENT  # noqa: E402
import gen_frostmourne_lt as FROST_OBJECT  # noqa: E402
import hand_data  # noqa: E402
import objparse  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402


COLOR_OPEN = re.compile(r"\|c[0-9a-fA-F]{8}")
DESCRIPTION_FIELDS = {"aub1", "utub", "ides", "fube"}
NUMERIC_SPACE_BEFORE = re.compile(
    r"(?<=[\u3400-\u9fff%）)])[ \t]+(?=[+\-×]?\d)"
)
NUMERIC_SPACE_AFTER = re.compile(
    r"(?<=\d)[ \t]+(?=[\u3400-\u9fff])"
    r"|(?<=%)[ \t]+(?=[\u3400-\u9fff])"
)
NUMERIC_OPERATOR_SPACE = re.compile(
    r"(?<=\d)[ \t]+(?=[+\-×])|(?<=[+\-×])[ \t]+(?=\d)"
)


def entry_fields(entry: dict) -> dict[str, object]:
    return {mod_data[0]: mod_data[4] for mod_data in entry["mods"]}


def visible_text(text: str) -> str:
    return COLOR_OPEN.sub("", text).replace("|r", "")


class ObjectCopyLayoutTests(unittest.TestCase):
    def assert_no_numeric_wrap_spaces(self, label: str, text: str) -> None:
        self.assertNotRegex(
            text,
            NUMERIC_SPACE_BEFORE,
            f"{label}: space before a number can wrap the number",
        )
        self.assertNotRegex(
            text,
            NUMERIC_SPACE_AFTER,
            f"{label}: space after a number can wrap the unit text",
        )
        self.assertNotRegex(
            text,
            NUMERIC_OPERATOR_SPACE,
            f"{label}: space around a numeric operator can wrap the number",
        )

    def assert_copy_layout(self, label: str, text: str) -> None:
        self.assertNotIn("\r", text, label)
        self.assertNotIn("\n", text, label)
        self.assertNotIn("|n|n|n", text, label)
        self.assertEqual(
            len(COLOR_OPEN.findall(text)),
            text.count("|r"),
            f"{label}: unbalanced colour tags",
        )

    def assert_entry_layouts(self, label: str, entries: list[dict]) -> None:
        for entry in entries:
            ident = str(entry.get("new", ""))
            for mod_data in entry.get("mods", []):
                field_id, value = mod_data[0], mod_data[4]
                if (
                    field_id in DESCRIPTION_FIELDS
                    and isinstance(value, str)
                ):
                    self.assert_copy_layout(
                        f"{label}.{ident}.{field_id}",
                        value,
                    )

    def test_talent_and_contract_copy_has_valid_war3_layout(self) -> None:
        for label, entries in (
            ("classic abilities", TALENT.build_entries()),
            (
                "contract abilities",
                TALENT.build_entries(artifact_contract=True),
            ),
            ("classic items", TALENT.build_item_entries()),
            (
                "contract items",
                TALENT.build_item_entries(artifact_contract=True),
            ),
        ):
            self.assert_entry_layouts(label, entries)

    def test_generated_wings_and_buffs_have_valid_war3_layout(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            ability_path = work / "wing.w3a"
            item_path = work / "wing.w3t"
            buff_path = work / "wing.w3h"
            env = os.environ.copy()
            env["WINGS_CONFIG"] = "wings_config_offline_template"

            for script, output in (
                ("gen_wing.py", ability_path),
                ("gen_wing_item.py", item_path),
            ):
                subprocess.run(
                    [
                        sys.executable,
                        str(INJECTOR / script),
                        str(output),
                    ],
                    check=True,
                    capture_output=True,
                    env=env,
                )
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    (
                        "import sys; "
                        f"sys.path.insert(0, {str(INJECTOR)!r}); "
                        "import gen_w3h; "
                        "gen_w3h.build_project_buffs(sys.argv[1])"
                    ),
                    str(buff_path),
                ],
                check=True,
                capture_output=True,
                env=env,
            )

            for label, path in (
                ("wing ability", ability_path),
                ("wing item", item_path),
                ("wing buff", buff_path),
            ):
                _version, _original, entries = objparse.read_file(
                    str(path)
                )
                self.assert_entry_layouts(label, entries)
                if label == "wing buff":
                    for entry in entries:
                        for mod_data in entry["mods"]:
                            if mod_data[0] == "fube":
                                self.assert_no_numeric_wrap_spaces(
                                    f"{label}.{entry['new']}.fube",
                                    mod_data[4],
                                )

    def test_four_wing_copy_has_one_continuous_effect_per_paragraph(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            ability_path = work / "wing.w3a"
            item_path = work / "wing.w3t"
            env = os.environ.copy()
            env["WINGS_CONFIG"] = "wings_config_forsaken_301"
            for script, output in (
                ("gen_wing.py", ability_path),
                ("gen_wing_item.py", item_path),
            ):
                subprocess.run(
                    [sys.executable, str(INJECTOR / script), str(output)],
                    check=True,
                    capture_output=True,
                    env=env,
                )
            _version, _original, item_entries = objparse.read_file(
                str(item_path)
            )
            _version, _original, ability_entries = objparse.read_file(
                str(ability_path)
            )

        items = {entry["new"]: entry_fields(entry) for entry in item_entries}
        abilities = {
            entry["new"]: entry_fields(entry)
            for entry in ability_entries
        }
        for ident in ("I100", "I101", "I102", "I104"):
            self.assertEqual(items[ident]["utub"], items[ident]["ides"])
            self.assert_copy_layout(ident, str(items[ident]["utub"]))
            self.assert_no_numeric_wrap_spaces(
                ident, str(items[ident]["utub"])
            )
            self.assertNotIn("，|n", str(items[ident]["utub"]))
            self.assertNotIn("；|n", str(items[ident]["utub"]))

        self.assertEqual(
            visible_text(str(items["I101"]["unam"])),
            "炽天使之翼",
        )
        self.assertIn(
            "主动·暗影庇护：6秒内免疫所有伤害。",
            items["I100"]["utub"],
        )
        self.assertIn(
            "主动·群体传送：自身与700范围内最多24个友军"
            "传送到目标友军或建筑旁。",
            items["I101"]["utub"],
        )
        self.assertIn(
            "主动·天神下凡：献祭20%当前生命，"
            "30秒内进入天神下凡形态：魔法免疫、神圣护甲、混乱攻击，"
            "攻击速度+100%，移动速度+100%。",
            items["I102"]["utub"],
        )
        self.assertIn(
            "主动·灰烬雷暴：对500范围内敌人造成200+最高属性×4"
            "魔法伤害，并减速8秒；自身回复200+最高属性×4生命；"
            "1秒后追加3段落雷，每段200+最高属性。",
            items["I104"]["utub"],
        )
        for ident in ("I100", "I102", "I104"):
            self.assertNotIn("冷却", str(items[ident]["utub"]))
            self.assertNotIn("耗魔", str(items[ident]["utub"]))
        for ident in ("W022", "W023", "W024", "W089"):
            tip = str(abilities[ident]["aub1"])
            self.assertNotIn("|n", tip, ident)
            self.assert_no_numeric_wrap_spaces(ident, tip)
            for token in ("冷却", "耗魔", "魔法消耗", "不消耗魔法"):
                self.assertNotIn(token, tip, ident)

    def test_hand_copy_matches_config_mechanics_and_uses_one_description(self) -> None:
        config_names = (
            "wings_config_offline_template",
            "wings_config_arthas_lich",
            "wings_config_alas_durotar_rpg",
            "wings_config_D",
            "wings_config_fate2",
            "wings_config_ortiz_old_days",
        )
        for config_name in config_names:
            config = importlib.import_module(config_name)
            with tempfile.TemporaryDirectory() as temp:
                work = Path(temp)
                item_path = work / "hand.w3t"
                ability_path = work / "hand.w3a"
                hand_data.build(
                    str(item_path),
                    str(ability_path),
                    config,
                )
                _version, _original, entries = hand_data.read_entries(
                    str(item_path)
                )
                _version, _original, ability_entries = hand_data.read_entries(
                    str(ability_path)
                )

            item = next(
                entry
                for entry in entries
                if entry[1].replace("\0", "") == config.HAND["item"]
            )
            fields = {
                field_id: value
                for field_id, _kind, _level, _column, value in item[2]
            }
            self.assertEqual(fields["utub"], fields["ides"])
            for field_id in ("utub", "ides"):
                text = fields[field_id]
                self.assert_copy_layout(
                    f"{config_name}.{field_id}",
                    text,
                )
                self.assert_no_numeric_wrap_spaces(
                    f"{config_name}.{field_id}",
                    text,
                )
                self.assertIn("最大生命值不低于300", text)
                self.assertNotRegex(
                    text,
                    r"(?<!最大)生命≥",
                    f"{config_name}.{field_id}",
                )
                self.assertNotIn(
                    "击杀生命值不低于",
                    text,
                    f"{config_name}.{field_id}",
                )
                self.assertNotIn("，|n", text)
            if config_name == "wings_config_offline_template":
                self.assertIn("30点智力", fields["utub"])
                self.assertIn(
                    "重击：攻击时20%概率造成600点额外伤害并眩晕。",
                    fields["utub"],
                )
            else:
                self.assertIn("100%攻击速度", fields["utub"])
                self.assertIn(
                    "重击：攻击时8%概率造成600点额外伤害并眩晕。",
                    fields["utub"],
                )
            speed_entry = next(
                entry
                for entry in ability_entries
                if entry[1] == config.HAND["speed"]
            )
            expected_speed_base = (
                "AIi1"
                if config_name == "wings_config_offline_template"
                else "AIsx"
            )
            self.assertEqual(speed_entry[0], expected_speed_base)

    def test_artifact_contract_and_workshop_copy_is_concise(self) -> None:
        abilities = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries(
                artifact_contract=True,
                item_synthesis=True,
            )
        }
        items = {
            str(entry["new"]): entry_fields(entry)
            for entry in TALENT.build_item_entries(
                artifact_contract=True,
                item_synthesis=True,
            )
        }
        lua_abilities = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries(
                artifact_contract=True,
                item_synthesis=True,
                native_frost_nova=True,
            )
        }
        lua_items = {
            str(entry["new"]): entry_fields(entry)
            for entry in TALENT.build_item_entries(
                artifact_contract=True,
                item_synthesis=True,
                native_frost_nova=True,
            )
        }

        for ident in TALENT.SEALED_ARTIFACT_IDS:
            self.assertEqual(items[ident]["utub"], items[ident]["ides"])
            text = str(items[ident]["utub"])
            self.assert_no_numeric_wrap_spaces(ident, text)
            self.assertNotIn("弱化", text)
            self.assertNotIn("不提供", text)
            self.assertNotIn("封印神器|r|n|n", text)
            self.assertNotIn("，|n", text)
            self.assertNotIn("；|n", text)

        self.assertNotIn("死亡之指：", items["I107"]["utub"])
        self.assertIn(
            "裂波：普通攻击有15%概率触发，攻击英雄时为30%，"
            "暴击时为30%；对路径上的敌人造成50点基础伤害，"
            "并额外造成敏捷×50%的伤害。",
            items["I108"]["utub"],
        )
        self.assertNotIn("雷霆冲锋：", items["I108"]["utub"])
        self.assertNotIn("不会触发命中叠层", items["I108"]["utub"])
        self.assertNotIn("霜冻新星：向敌方单位", items["I109"]["utub"])
        self.assertIn(
            "霜寒余波：普通攻击有15%概率触发，"
            "攻击英雄时为30%，暴击时为30%；"
            "对250范围内敌人造成50+力量×2伤害，并减速4秒。",
            items["I109"]["utub"],
        )
        self.assertEqual(
            lua_items["I109"]["utub"],
            lua_items["I109"]["ides"],
        )
        self.assertIn(
            "对250范围内敌人造成50点伤害并减速4秒。",
            lua_items["I109"]["utub"],
        )
        self.assertNotIn("力量×2", lua_items["I109"]["utub"])
        self.assertEqual(
            entry_fields(lua_abilities["A18A"])["aub1"],
            "普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%；"
            "对250范围内敌人造成50点伤害并减速4秒。",
        )
        for ident in (
            "A18C", "A180", "A18A", "A185",
            "A190", "A191", "A194",
            TALENT.CONTRACT_SEALED_LIFE_ID,
            TALENT.CONTRACT_SEALED_MANA_ID,
            TALENT.CONTRACT_SEALED_ALL_STATS_ID,
            TALENT.CONTRACT_SEALED_PENALTY_BOOK_ID,
        ):
            fields = entry_fields(abilities[ident])
            for field_id in ("atp1", "aub1"):
                if field_id in fields:
                    self.assert_no_numeric_wrap_spaces(
                        f"{ident}.{field_id}",
                        str(fields[field_id]),
                    )

        unseal = items["I10A"]
        self.assertEqual(unseal["unam"], "|cffffcc00符文石|r")
        self.assertEqual(unseal["utip"], "符文石")
        self.assertEqual(unseal["iico"], TALENT.ICON_RUNE)
        self.assertEqual(
            unseal["utub"],
            "点击后将一件封印神器原位替换为完整神器；",
        )
        self.assertEqual(unseal["utub"], unseal["ides"])
        unseal_ability = entry_fields(abilities["A18B"])
        self.assertEqual(unseal_ability["atp1"], "使用符文石")
        self.assertEqual(unseal_ability["aart"], TALENT.ICON_RUNE)
        self.assertEqual(
            unseal_ability["aub1"],
            "点击后将一件封印神器原位替换为完整神器；",
        )
        self.assertIn(
            "获得一次性符文石",
            entry_fields(abilities["T503"])["aub1"],
        )
        self.assertNotIn(
            "解封符",
            entry_fields(abilities["T503"])["aub1"],
        )

        alpha = items[TALENT.INCITING_TOTEM_ITEM_ID]
        excellent = items[TALENT.EXCELLENT_INCITING_TOTEM_ITEM_ID]
        for fields in (alpha, excellent):
            self.assertEqual(fields["utub"], fields["ides"])
            self.assert_no_numeric_wrap_spaces(
                TALENT.INCITING_TOTEM_ITEM_ID,
                str(fields["utub"]),
            )
            self.assertIn("自动施放“奋斗”", str(fields["utub"]))
            self.assertNotIn("自动施放奋斗", str(fields["utub"]))
            self.assertNotIn("，|n", str(fields["utub"]))
        self.assertIn(
            "部署工程机器人：召唤工程机器人，持续120秒。"
            "机器人可以建造 Alpha 工程枢纽与工程防御塔，"
            "并自动施放“奋斗”。",
            alpha["utub"],
        )
        self.assertIn(
            "部署工程机器人：召唤卓越工程机器人，持续180秒，"
            "冷却20秒。机器人可以建造、修理、采集黄金与木材，"
            "并自动施放“奋斗”。",
            excellent["utub"],
        )
        summon = entry_fields(
            abilities[TALENT.EXCELLENT_INCITING_SUMMON_ABILITY_ID]
        )
        self.assertNotIn("|n", str(summon["aub1"]))
        self.assert_no_numeric_wrap_spaces("A1BA", str(summon["aub1"]))

        core = items[TALENT.SYNTHESIS.WORKSHOP_CORE_ITEM_ID]
        self.assertEqual(core["utub"], core["ides"])
        self.assertEqual(
            core["utub"],
            "使用后选中本玩家的宝库规划师，没有时会在英雄身边创建一名。",
        )
        for token in ("永久物品", "一次性物品", "使用后不会消耗"):
            self.assertNotIn(token, str(core["utub"]))
        self.assertEqual(
            entry_fields(
                abilities[TALENT.SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID]
            )["aub1"],
            core["utub"],
        )

    def test_artifact_and_weapon_copy_has_valid_war3_layout(self) -> None:
        for label, text in (
            ("warglaive judgment", WGL.JUDGMENT_DESCRIPTION),
            ("warglaive tooltip", WGL.ITEM_TOOLTIP),
            ("warglaive description", WGL.ITEM_DESCRIPTION),
            ("warglaive charge", WGL.CHARGE_DESCRIPTION),
            ("campaign warglaive tooltip", ITEM.WARGLAIVE_ITEM_TOOLTIP),
            (
                "campaign warglaive description",
                ITEM.WARGLAIVE_ITEM_DESCRIPTION,
            ),
            (
                "campaign warglaive charge",
                ITEM.WARGLAIVE_CHARGE_DESCRIPTION,
            ),
            (
                "campaign frostmourne tooltip",
                ITEM.FROSTMOURNE_ITEM_TOOLTIP,
            ),
            (
                "campaign frostmourne description",
                ITEM.FROSTMOURNE_ITEM_DESCRIPTION,
            ),
            (
                "campaign frostmourne active",
                ITEM.FROSTMOURNE_ACTIVE_TOOLTIP,
            ),
        ):
            self.assert_copy_layout(label, text)
            self.assert_no_numeric_wrap_spaces(label, text)

        for label, entry in (
            ("lt frostmourne item", FROST_OBJECT.item_entry()),
            ("lt frostmourne spell", FROST_OBJECT.spell_entry()),
        ):
            for mod_data in entry["mods"]:
                if mod_data[0] in DESCRIPTION_FIELDS:
                    self.assert_copy_layout(
                        f"{label}.{mod_data[0]}",
                        mod_data[4],
                    )
                    self.assert_no_numeric_wrap_spaces(
                        f"{label}.{mod_data[0]}",
                        mod_data[4],
                    )

        self.assertEqual(WGL.ITEM_TOOLTIP, WGL.ITEM_DESCRIPTION)
        self.assertEqual(
            ITEM.WARGLAIVE_ITEM_TOOLTIP,
            ITEM.WARGLAIVE_ITEM_DESCRIPTION,
        )
        self.assertIn(
            "普通攻击有30%概率触发，攻击英雄时为45%，暴击时为45%；"
            "释放一道邪焰裂波，对路径上的所有敌人造成100点基础伤害，"
            "并额外造成等同于敏捷100%的伤害。",
            WGL.ITEM_TOOLTIP,
        )
        self.assertNotIn("|n", WGL.JUDGMENT_DESCRIPTION)
        self.assertNotIn("|n", WGL.CHARGE_DESCRIPTION)
        self.assertNotIn("|n", ITEM.WARGLAIVE_CHARGE_DESCRIPTION)
        expected_charge = (
            "向目标方向雷霆冲锋，对沿途命中的敌人造成3×敏捷的伤害并眩晕5秒。"
            "冲锋距离为200+敏捷×10，最低600。"
            "每命中1个不同敌人，攻击力+15，最多20层，持续7秒。"
        )
        self.assertEqual(WGL.CHARGE_DESCRIPTION, expected_charge)
        self.assertEqual(
            ITEM.WARGLAIVE_CHARGE_DESCRIPTION,
            expected_charge,
        )
        self.assertNotIn("3000", WGL.CHARGE_DESCRIPTION)
        self.assertNotIn("最高1200", WGL.CHARGE_DESCRIPTION)

        self.assertEqual(
            ITEM.FROSTMOURNE_ITEM_TOOLTIP,
            ITEM.FROSTMOURNE_ITEM_DESCRIPTION,
        )
        self.assertIn(
            "霜冻新星：普通攻击有30%概率触发，"
            "攻击英雄时为45%，暴击时为45%；"
            "对主目标造成150+力量×4点伤害，"
            "对250范围内其他敌人造成100+力量×4点伤害，并减速4秒。",
            ITEM.FROSTMOURNE_ITEM_TOOLTIP,
        )
        self.assertNotIn("力量×2", ITEM.FROSTMOURNE_ITEM_TOOLTIP)
        self.assertIn(
            "对主目标造成150点伤害，"
            "对250范围内其他敌人造成100点伤害，并减速4秒。",
            ITEM.FROSTMOURNE_NATIVE_ITEM_TOOLTIP,
        )
        self.assertNotIn(
            "力量×4",
            ITEM.FROSTMOURNE_NATIVE_ITEM_TOOLTIP,
        )
        self.assertNotIn("攻击速度", ITEM.FROSTMOURNE_ITEM_TOOLTIP)
        self.assertNotIn("攻速", ITEM.FROSTMOURNE_ITEM_TOOLTIP)
        self.assertNotIn("装备后获得技能", ITEM.FROSTMOURNE_ITEM_TOOLTIP)
        self.assertNotIn(
            "装备后获得技能", ITEM.WARGLAIVE_ITEM_TOOLTIP
        )
        self.assertNotIn("|n", ITEM.FROSTMOURNE_ACTIVE_TOOLTIP)
        for token in ("冷却", "耗魔", "魔法消耗"):
            self.assertNotIn(token, ITEM.FROSTMOURNE_ACTIVE_TOOLTIP)
        frost_item = {
            mod_data[0]: mod_data[4]
            for mod_data in FROST_OBJECT.item_entry()["mods"]
        }
        self.assertEqual(frost_item["utub"], frost_item["ides"])

    def test_engineering_copy_has_valid_war3_layout_and_current_terms(self) -> None:
        for label, text in (
            (
                "engineering overtime ability",
                ENGINEERING.OVERTIME_ABILITY_DESCRIPTION,
            ),
            (
                "engineering overtime buff",
                ENGINEERING.OVERTIME_BUFF_DESCRIPTION,
            ),
        ):
            self.assert_copy_layout(label, text)
            self.assert_no_numeric_wrap_spaces(label, text)

        source = (
            OFFLINE / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("自动施放狂乱", source)
        self.assertNotIn("自动施放加班", source)


if __name__ == "__main__":
    unittest.main()
