from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_item_skill_campaign as ITEM  # noqa: E402


class QuestLogCompatibilityTests(unittest.TestCase):
    def test_replaces_missing_legacy_quest_icon_paths(self) -> None:
        script = (
            b'call CreateQuestBJ(0, "title", "description", '
            b'"ReplaceableTextures\\\\CommandButtons\\\\'
            b'BTNTichondrius.tga")\n'
            b'call CreateQuestBJ(0, "title", "description", '
            b'"ReplaceableTextures\\\\CommandButtons\\\\'
            b'BTNgryphon.tga")\n'
        )

        patched, records = ITEM.patch_legacy_quest_icons(script)

        self.assertEqual(records, {
            r"ReplaceableTextures\\CommandButtons\\BTNTichondrius.blp": 1,
            r"ReplaceableTextures\\CommandButtons\\BTNGryphonRider.blp": 1,
        })
        self.assertIn(b"BTNTichondrius.blp", patched)
        self.assertIn(b"BTNGryphonRider.blp", patched)
        self.assertNotIn(b".tga", patched)

    def test_replacement_is_noop_for_safe_quest_icons(self) -> None:
        script = (
            b'call CreateQuestBJ(0, "title", "description", '
            b'"ReplaceableTextures\\\\CommandButtons\\\\BTNManual2.blp")\n'
        )

        patched, records = ITEM.patch_legacy_quest_icons(script)

        self.assertEqual(patched, script)
        self.assertEqual(records, {})

    def test_single_map_campaign_and_lua_paths_use_the_patch(self) -> None:
        for name in (
            "port_alas_jass_map.py",
            "port_alas_jass_campaign.py",
        ):
            source = (
                INJECTOR / name
            ).read_text(encoding="utf-8")
            self.assertIn(
                "ITEM.patch_legacy_quest_icons(",
                source,
            )
        item_source = (
            INJECTOR / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")
        inject = item_source[
            item_source.index("def inject_chapter("):
            item_source.index("def validate_chapter(")
        ]
        self.assertIn(
            "old_lua, quest_icon_fixes = "
            "patch_legacy_quest_icons(old_lua)",
            inject,
        )


if __name__ == "__main__":
    unittest.main()
