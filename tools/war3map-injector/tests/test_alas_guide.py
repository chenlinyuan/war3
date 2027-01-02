from __future__ import annotations

import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[3]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_item_skill_campaign as ITEM  # noqa: E402


class AlasGuideTests(unittest.TestCase):
    def _guide_function(self, source: str) -> str:
        start = source.index("function ALAS_InitGuide takes nothing returns nothing")
        end = source.index("\nendfunction", start) + len("\nendfunction")
        return source[start:end]

    def test_guide_is_compact_and_covers_installed_commands(self) -> None:
        source = (
            ROOT / "scripts" / "alas-startup" / "f.j"
        ).read_text(encoding="utf-8")
        guide = self._guide_function(source)

        self.assertIn("ALAS 修改指南", guide)
        expected = (
            "修改与浏览",
            "search 关键词",
            "additem 名称或ID [数量]",
            "listskill 关键词",
            "addskill 名称或ID [等级]",
            "控制与地图",
            "qt",
            "wgl config",
            "神器、四翼与工程",
            "对应主动技能",
            "宝库部署核心",
            "Alpha 工程终端",
            "卓越工程终端",
        )
        positions = []
        for token in expected:
            self.assertIn(token, guide)
            positions.append(guide.index(token))
        self.assertEqual(positions, sorted(positions))

        self.assertEqual(guide.count("set guide = CreateQuest()"), 1)
        self.assertIn(
            'call QuestSetTitle(guide, "ALAS 修改指南")',
            guide,
        )
        self.assertIn("call QuestSetDescription(guide, description)", guide)
        self.assertIn("call QuestSetRequired(guide, false)", guide)
        self.assertIn("call QuestSetDiscovered(guide, true)", guide)
        self.assertIn("call QuestSetCompleted(guide, false)", guide)
        self.assertNotIn("local questitem guideEntry", guide)
        self.assertNotIn("QuestCreateItem(guide)", guide)
        self.assertNotIn("CreateQuestItemBJ", guide)
        self.assertEqual(guide.count("|cff"), guide.count("|r"))
        self.assertNotIn("wgl terrain", guide)
        self.assertNotIn("四翼合成公式", guide)
        self.assertNotIn("宝物工坊", guide)
        self.assertNotIn("神器工坊", guide)

        description = "".join(
            re.findall(
                r'set description = (?:description \+ )?"'
                r'((?:\\.|[^"\\])*)"',
                guide,
            )
        )
        self.assertLess(len(description.encode("utf-8")), 1024)
        for literal in re.findall(r'"(.*?)"', guide):
            self.assertNotIn("\r", literal)
            self.assertNotIn("\n", literal)
            self.assertNotIn("\\n", literal)

    def test_prepared_startup_skips_guide_by_default(self) -> None:
        with (
            mock.patch.dict(
                os.environ,
                {"ALAS_INCLUDE_GUIDE": "0"},
            ),
            tempfile.TemporaryDirectory() as temp_name,
        ):
            startup = ITEM.prepare_alas_startup(Path(temp_name))
            globals_text = (startup / "g.j").read_text(encoding="utf-8")
            functions_text = (startup / "f.j").read_text(
                encoding="utf-8"
            )
            main = (startup / "m.j").read_text(encoding="utf-8")

        self.assertNotIn(
            "function ALAS_InitGuide takes nothing returns nothing",
            functions_text,
        )
        self.assertNotIn("CreateQuest()", functions_text)
        self.assertNotIn("call ALAS_InitGuide()", main)
        self.assertEqual(main.count("call ALAS_InitQtCommand()"), 1)
        self.assertIn(
            "boolean ALAS_LOSTTEMPLE_TEST_KIT = false",
            globals_text,
        )
        self.assertEqual(
            main.count("call ALAS_ScheduleLostTempleTestHero()"),
            1,
        )

    def test_prepared_startup_can_opt_in_to_guide(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            startup = ITEM.prepare_alas_startup(
                Path(temp_name),
                include_alas_guide=True,
            )
            main = (startup / "m.j").read_text(encoding="utf-8")

        self.assertEqual(main.count("call ALAS_InitGuide()"), 1)
        self.assertLess(
            main.index("call ALAS_InitGuide()"),
            main.index("call ALAS_InitQtCommand()"),
        )

    def test_lost_temple_test_kit_spawns_strength_hero_and_two_fates(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            startup = ITEM.prepare_alas_startup(
                Path(temp_name),
                losttemple_test_kit=True,
            )
            globals_text = (startup / "g.j").read_text(encoding="utf-8")
            functions = (startup / "f.j").read_text(encoding="utf-8")

        self.assertIn(
            "boolean ALAS_LOSTTEMPLE_TEST_KIT = true",
            globals_text,
        )
        self.assertIn(
            "set hero = CreateUnit(owner, 'Hmkg', x, y, 270.0)",
            functions,
        )
        self.assertIn("call SetHeroLevel(hero, 10, false)", functions)
        self.assertIn("call SetHeroAgi(hero, 100, true)", functions)
        self.assertIn("call SetHeroInt(hero, 100, true)", functions)
        self.assertEqual(functions.count("call CreateItem('ecof'"), 2)
        mapper = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "losttemple_test_kit=SYNTHESIS.is_lost_temple_source(source)",
            mapper,
        )

    def test_lua_module_skips_guide_by_default(self) -> None:
        with (
            mock.patch.dict(
                os.environ,
                {"ALAS_INCLUDE_GUIDE": "0"},
            ),
            tempfile.TemporaryDirectory() as temp_name,
        ):
            work = Path(temp_name)
            browser = work / "browser"
            browser.mkdir()
            (browser / "g.j").write_text("", encoding="utf-8")
            (browser / "f.j").write_text("", encoding="utf-8")
            module = ITEM.build_lua_module(
                work,
                browser,
                False,
            ).decode("utf-8", "replace")

        self.assertNotIn("function ALAS_InitGuide", module)
        self.assertNotIn(
            '__alasRunInit("GUIDE", ALAS_InitGuide)',
            module,
        )
        self.assertNotIn("CreateQuest()", module)

    def test_lua_module_can_opt_in_to_guide(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            browser = work / "browser"
            browser.mkdir()
            (browser / "g.j").write_text("", encoding="utf-8")
            (browser / "f.j").write_text("", encoding="utf-8")
            module = ITEM.build_lua_module(
                work,
                browser,
                False,
                include_alas_guide=True,
            ).decode("utf-8", "replace")

        self.assertIn(
            '__alasRunInit("GUIDE", ALAS_InitGuide)',
            module,
        )
        self.assertIn('QuestSetTitle(guide, "ALAS 修改指南")', module)
        self.assertIn("QuestSetDescription(guide, description)", module)
        self.assertIn("CreateQuest()", module)
        self.assertNotIn("QuestCreateItem(guide)", module)
        self.assertNotIn("QuestItemSetDescription", module)
        self.assertNotIn("CreateQuestBJ", module)


if __name__ == "__main__":
    unittest.main()
