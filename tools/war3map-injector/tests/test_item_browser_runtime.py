from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_item_skill_campaign as ITEM  # noqa: E402


class ItemBrowserRuntimeTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
