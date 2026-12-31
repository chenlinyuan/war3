from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_item_skill_campaign as ITEM  # noqa: E402
import port_weapon_campaign as WPN  # noqa: E402
import port_wings as P  # noqa: E402


class ItemBrowserRuntimeTests(unittest.TestCase):
    def test_embedded_item_table_drives_the_search_catalog(self) -> None:
        slk = (
            "ID;PWXL;N;E\r\n"
            "B;X2;Y2;D0\r\n"
            'C;X1;Y1;K"itemID"\r\n'
            'C;X2;K"comment"\r\n'
            'C;Y2;X1;K"I000"\r\n'
            'C;X2;K"fallback"\r\n'
            "E\r\n"
        ).encode("utf-8")
        strings = (
            "[I000]\r\n"
            "Name=|cffff0000测试物品|r|n第二行\r\n"
        ).encode("utf-8-sig")

        class FakeArchive:
            def read_file(self, name: str) -> bytes | None:
                return {
                    r"units\itemdata.slk": slk,
                    r"units\itemstrings.txt": strings,
                }.get(name)

        rows = ITEM.embedded_item_rows(FakeArchive())
        source = (
            INJECTOR / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertEqual(rows, [("I000", "测试物品 第二行")])
        self.assertIn(
            "source_item_tables.append(embedded_item_rows(archive))",
            source,
        )
        self.assertIn(
            "items = select_base_item_rows(",
            source,
        )

    def test_embedded_item_table_excludes_noncreatable_casc_items(
        self,
    ) -> None:
        casc = [("S", "ckng", "列王之冠")]
        legacy = [("S", "ratc", "攻击之爪+12")]

        embedded = ITEM.select_base_item_rows(
            casc,
            legacy,
            [[("I000", "Dota 物品")]],
        )
        fallback = ITEM.select_base_item_rows(casc, legacy, [None])
        mixed = ITEM.select_base_item_rows(
            casc,
            legacy,
            [[("I000", "Dota 物品")], None],
        )
        migrated = ITEM.select_base_item_rows(
            casc,
            legacy,
            [[("I000", "Dota 物品")]],
            include_casc_for_embedded=True,
        )

        self.assertEqual(embedded, [("C", "I000", "Dota 物品")])
        self.assertEqual(
            {row[1] for row in fallback},
            {"ckng", "ratc"},
        )
        self.assertEqual(
            {row[1] for row in mixed},
            {"ckng", "ratc", "I000"},
        )
        self.assertEqual(
            {row[1] for row in migrated},
            {"ckng", "ratc", "I000"},
        )

    def test_additem_reports_ground_drop_and_creation_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            (work / "_itemids.txt").write_text(
                "C\tI000\tTest Item\n",
                encoding="utf-8",
            )
            (work / "_skillids.txt").write_text(
                "A000\tTest Skill\n",
                encoding="utf-8",
            )
            (work / "_unitids.txt").write_text("", encoding="utf-8")
            browser = ITEM.prepare_browser(work, set())
            script = (browser / "f.j").read_bytes().decode(
                "utf-8",
                "replace",
            )

        start = script.index("function IB_AddGive takes")
        body = script[start:script.index("\nendfunction", start)]
        self.assertIn("local integer dropped = 0", body)
        self.assertIn("local integer failed = 0", body)
        self.assertIn("GetItemName(it)", body)
        self.assertIn("背包已满：", body)
        self.assertIn("掉在脚下", body)
        self.assertIn("无法创建物品：", body)

    def test_build_fj_falls_back_to_bundled_unit_table(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            work = root / "work"
            out = root / "out"
            work.mkdir()
            out.mkdir()
            (work / "_itemids.txt").write_text(
                "C\tI100\tTest Item\n",
                encoding="utf-8",
            )
            (work / "_skillids.txt").write_text(
                "A000\tTest Skill\n",
                encoding="utf-8",
            )
            (work / "_unitids.txt").write_text("", encoding="utf-8")
            template = INJECTOR.parents[1] / "scripts" / "item-browser"
            for name in ("f.j", "g.j"):
                shutil.copy2(template / name, out / name)
            env = dict(os.environ)
            env.update({
                "IB_BASE_DIR": str(work),
                "IB_OUT_DIR": str(out),
            })
            env.pop("IB_ITEMS_ONLY", None)
            result = subprocess.run(
                [sys.executable, str(INJECTOR / "build_fj.py")],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            script = (out / "f.j").read_text(
                encoding="utf-8",
                errors="surrogateescape",
            )
            self.assertIn("embedded 1 items", result.stdout)
            self.assertIn("set ib_unitCount = 836", script)

    def test_empty_unit_table_is_replaced_by_bundled_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            work = root / "work"
            bundled = root / "bundled"
            work.mkdir()
            bundled.mkdir()
            empty = work / "_unitids.txt"
            empty.write_text("", encoding="utf-8")
            (bundled / "_unitids.txt").write_text(
                "hfoo\tfootman\theavy\n",
                encoding="utf-8",
            )
            old = os.environ.get("ALAS_UNITIDS_DIR")
            os.environ["ALAS_UNITIDS_DIR"] = str(bundled)
            try:
                P.ensure_standard_unit_table(str(work), {})
            finally:
                if old is None:
                    os.environ.pop("ALAS_UNITIDS_DIR", None)
                else:
                    os.environ["ALAS_UNITIDS_DIR"] = old
            self.assertEqual(
                empty.read_text(encoding="utf-8"),
                "hfoo\tfootman\theavy\n",
            )

    def test_paged_search_browser_can_be_prepared(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            (work / "_itemids.txt").write_text(
                "C\tI100\tTest Item\n",
                encoding="utf-8",
            )
            (work / "_skillids.txt").write_text(
                "A000\tTest Skill\n",
                encoding="utf-8",
            )
            (work / "_unitids.txt").write_text("", encoding="utf-8")

            browser = ITEM.prepare_browser(work, set())
            script = (browser / "f.j").read_text(
                encoding="utf-8",
                errors="surrogateescape",
            )
            globals_script = (browser / "g.j").read_text(
                encoding="utf-8",
                errors="surrogateescape",
            )

        self.assertIn("function IB_SearchStep takes", script)
        self.assertIn(
            'call DisplayTextToPlayer(ib_searchPlayer, 0, 0, '
            '"|cff00ff00自定义|r " + name)',
            script,
        )
        self.assertIn(
            'call DisplayTextToPlayer(ib_searchPlayer, 0, 0, '
            '"|cffaaaaaa原版|r " + name)',
            script,
        )
        self.assertIn(
            "set lowIndex = (ib_searchPage - 1) * ib_searchPageSize",
            script,
        )
        self.assertIn("local string itemId", script)
        self.assertIn(
            "set itemId = IB_IdStr(ib_itemList[ib_searchIdx])",
            script,
        )
        self.assertIn(
            "IB_StrEqCI(itemId, ib_searchKey)",
            script,
        )
        self.assertIn(
            "boolean ALAS_SHOW_STATIC_MESSAGES = false",
            globals_script,
        )
        self.assertIn("function ALAS_StaticMessage takes", script)
        self.assertIn(
            'call Preload("[ALAS-STATIC] " + msg)',
            script,
        )
        self.assertIn(
            "if ALAS_SHOW_STATIC_MESSAGES then",
            script,
        )

    def test_fixed_startup_notices_are_log_only(self) -> None:
        source = (
            INJECTOR / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")
        startup = (
            INJECTOR.parents[1] / "scripts" / "alas-startup" / "f.j"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'ALAS_StaticMessage(Player(0), "输入 qt 开全图")',
            source,
        )
        self.assertIn('call Preload("[ALAS-STATIC]', startup)
        self.assertNotIn("DisplayTimedTextToPlayer", startup)

    def test_removeskill_dialog_prioritizes_command_card_and_can_cancel(
        self,
    ) -> None:
        root = INJECTOR.parents[1]
        script = (
            root / "scripts" / "item-browser" / "f.j"
        ).read_bytes().decode("utf-8", "replace")
        globals_script = (
            root / "scripts" / "item-browser" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "function IB_SkillHasCommandButton takes",
            script,
        )
        self.assertIn(
            "ConvertAbilityIntegerField('abpx')",
            script,
        )
        self.assertIn("BlzGetAbilityIcon(abilId)", script)
        command_button = script[
            script.index("function IB_SkillHasCommandButton takes"):
            script.index(
                "function IB_SkillCommandButtonSlot takes"
            )
        ]
        self.assertIn("ConvertAbilityBooleanField('aite')", command_button)
        self.assertNotIn('set iconArt = ""', command_button)
        self.assertIn(
            "function IB_SkillCommandButtonSlot takes",
            script,
        )
        self.assertIn(
            "function IB_AddRemoveSkillCandidate takes",
            script,
        )
        self.assertIn(
            "function IB_CommandButtonSlotVisible takes",
            script,
        )
        self.assertIn("ORIGIN_FRAME_COMMAND_BUTTON", script)
        self.assertIn("BlzFrameIsVisible(frame)", script)
        self.assertIn("BlzFrameGetChildrenCount(frame)", script)
        self.assertIn("BlzFrameGetChild(frame, i)", script)
        self.assertIn("BlzGetUnitAbilityByIndex(u, i)", script)
        self.assertIn("BlzGetAbilityId(runtimeAbility)", script)
        self.assertNotIn("exitwhen runtimeAbility == null", script)
        self.assertIn(
            'DialogAddButton(ib_remDialog, "取消", 0)',
            script,
        )
        self.assertLess(
            script.index(
                'DialogAddButton(ib_remDialog, "取消", 0)'
            ),
            script.index(
                "DialogAddButton(ib_remDialog, nm + "
            ),
        )
        self.assertIn(
            "button ib_remDlgCancel = null",
            globals_script,
        )
        self.assertIn(
            "exitwhen i >= ib_skillCount or n >= 11",
            script,
        )
        self.assertIn("[ALAS-REMOVE] button id=", script)
        self.assertIn("[ALAS-REMOVE] end candidates=", script)
        self.assertIn("[ALAS-ADD] result id=", script)
        self.assertIn("function IB_DiagFlush takes", script)
        self.assertIn(
            'PreloadGenEnd("ALAS-RemoveSkillLog.txt")',
            script,
        )
        self.assertIn("integer ib_diagCount = 0", globals_script)

    def test_interactive_remove_allows_visible_command_card_skills(
        self,
    ) -> None:
        root = INJECTOR.parents[1]
        script = (
            root / "scripts" / "item-browser" / "f.j"
        ).read_bytes().decode("utf-8", "replace")

        def function_body(name: str) -> str:
            signature = f"function {name} takes"
            start = script.index(signature)
            end = script.index("\nendfunction", start)
            return script[start:end]

        interactive = function_body("IB_SkillCanRemoveInteractive")
        protected = function_body("IB_SkillIsProtected")
        named_remove = function_body("IB_SkillRemStep")
        dialog = function_body("IB_ShowRemoveSkillDialog")
        remove_all = function_body("IB_RemoveAllSkillStep")
        candidate = function_body("IB_AddRemoveSkillCandidate")

        self.assertIn("IB_IsItemAbility(abilId)", interactive)
        self.assertIn(
            'SubString(id, 0, 1) == "B" or '
            'SubString(id, 0, 1) == "T"',
            interactive,
        )
        self.assertNotIn('== "AH"', interactive)
        self.assertIn("if IB_IsItemAbility(abilId) then", protected)
        self.assertIn(
            'if SubString(id, 0, 2) == "AH" then',
            protected,
        )
        self.assertIn("IB_SkillCanRemoveInteractive", named_remove)
        self.assertIn("IB_AddRemoveSkillCandidate", dialog)
        self.assertIn("IB_SkillCanRemoveInteractive", candidate)
        self.assertIn("IB_SkillHasCommandButton", candidate)
        self.assertNotIn("not IB_SkillIsProtected(aid)", dialog)
        self.assertIn("not IB_SkillIsProtected(aid)", remove_all)

    def test_artifact_active_skills_are_not_item_ability_protected(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            (work / "_itemids.txt").write_text(
                "C\tI100\tTest Item\n",
                encoding="utf-8",
            )
            (work / "_skillids.txt").write_text(
                "A100\tDeath Finger\n"
                "A105\tFrost Stomp\n"
                "A113\tThunder Charge\n"
                "A170\tOther Skill\n",
                encoding="utf-8",
            )
            (work / "_unitids.txt").write_text("", encoding="utf-8")
            browser = ITEM.prepare_browser(
                work,
                {"A100", "A105", "A113", "A170"},
            )
            generated = (browser / "f.j").read_bytes().decode(
                "utf-8",
                "replace",
            )
            body = generated[
                generated.index("function IB_IsItemAbility takes"):
                generated.index(
                    "function IB_SkillCanRemoveInteractive takes"
                )
            ]

        for ident in ("A100", "A105", "A113"):
            self.assertNotIn("abilId == '%s'" % ident, body)
        self.assertIn("abilId == 'A170'", body)

        with tempfile.TemporaryDirectory() as temp_name:
            browser = Path(temp_name) / "f.j"
            shutil.copy2(
                INJECTOR.parents[1]
                / "scripts"
                / "item-browser"
                / "f.j",
                browser,
            )
            WPN.patch_browser(browser)
            WPN.patch_browser(browser)
            generated = browser.read_bytes()
            text = generated.decode("utf-8", "replace")
            body = text[
                text.index("function IB_IsItemAbility takes"):
                text.index(
                    "function IB_SkillCanRemoveInteractive takes"
                )
            ]

        self.assertEqual(
            generated.count(b"// ALAS_WEAPON_ITEM_ABILITIES"),
            1,
        )
        for ident in ("A100", "A105", "A113"):
            self.assertNotIn("abilId == '%s'" % ident, body)
        self.assertIn("abilId == 'A106'", body)
        self.assertIn("abilId == 'A170'", body)

    def test_removeskill_command_card_filter_transpiles_to_lua(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            (work / "_itemids.txt").write_text(
                "C\tI100\tTest Item\n",
                encoding="utf-8",
            )
            (work / "_skillids.txt").write_text(
                "A100\tTest Skill\n",
                encoding="utf-8",
            )
            (work / "_unitids.txt").write_text("", encoding="utf-8")
            browser = ITEM.prepare_browser(work, set())
            generated = (browser / "f.j").read_bytes().decode(
                "utf-8",
                "replace",
            )
            lua = ITEM.build_lua_module(
                work,
                browser,
                False,
            ).decode("utf-8", "replace")

        self.assertIn("function IB_SkillHasCommandButton", lua)
        self.assertIn("BlzGetAbilityIntegerField", lua)
        self.assertIn("BlzGetAbilityBooleanField", lua)
        self.assertIn("ConvertAbilityIntegerField(1633841272)", lua)
        self.assertIn("function IB_CloseRemoveSkillDialog", lua)
        self.assertIn("BlzGetUnitAbilityByIndex", lua)
        self.assertIn("BlzGetAbilityId", lua)
        self.assertIn("BlzGetAbilityIcon", lua)
        self.assertIn("BlzGetOriginFrame", lua)
        self.assertIn("BlzFrameIsVisible", lua)
        self.assertIn("[ALAS-REMOVE]", lua)
        self.assertIn("ALAS-RemoveSkillLog", lua)
        self.assertLess(
            generated.index("function IB_IsItemAbility takes"),
            generated.index(
                "function IB_SkillCanRemoveInteractive takes"
            ),
        )


if __name__ == "__main__":
    unittest.main()
