from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import universal_talents as UNIVERSAL_TALENTS  # noqa: E402


SCRIPT = ROOT / "scripts" / "talent-test" / "f.j"
GLOBALS = ROOT / "scripts" / "talent-test" / "g.j"
COMBINED = ROOT / "scripts" / "talent-test" / "_combined.j"


class CampaignTalentBalanceTests(unittest.TestCase):
    def test_audit_requires_hidden_talent_marker(self) -> None:
        script = COMBINED.read_bytes()
        text = script.decode("utf-8")
        match = re.search(r"\bTT_MAX_LEVEL\s*=\s*(\d+)\b", text)
        self.assertIsNotNone(match)
        level_cap = int(match.group(1))
        melee = "boolean TT_MELEE_HERO_TALENTS = true" in text

        UNIVERSAL_TALENTS._verify_script(
            script,
            level_cap,
            "talent fixture",
            "jass",
            melee,
        )

        with self.assertRaisesRegex(
            ValueError,
            "TT_HideSelectedTalentAbilities",
        ):
            UNIVERSAL_TALENTS._verify_script(
                script.replace(
                    b"TT_HideSelectedTalentAbilities",
                    b"TT_HiddenTalentAbilities",
                ),
                level_cap,
                "talent fixture",
                "jass",
                melee,
            )

        with self.assertRaisesRegex(
            ValueError,
            "TT_RevealSelectedTalentAbilities",
        ):
            UNIVERSAL_TALENTS._verify_script(
                script
                + b"\n// TT_RevealSelectedTalentAbilities\n",
                level_cap,
                "talent fixture",
                "jass",
                melee,
            )

    def test_missing_snapshot_uses_conservative_legacy_migration(
        self,
    ) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        globals_text = GLOBALS.read_text(encoding="utf-8")
        restore_start = script.index(
            "function TT_CampaignRestoreTalentSnapshot takes unit u"
        )
        missing_start = script.index(
            "if not HaveStoredInteger(",
            restore_start,
        )
        missing_end = script.index("return", missing_start)
        missing_branch = script[missing_start:missing_end]

        self.assertIn(
            "boolean array TT_CAMPAIGN_NATIVE_POINTS_PENDING",
            globals_text,
        )
        self.assertIn(
            "TT_CAMPAIGN_NATIVE_POINTS_PENDING[heroIndex] = true",
            missing_branch,
        )
        self.assertIn(
            "TT_CAMPAIGN_RESTORED_POINTS_UNKNOWN[heroIndex] = true",
            missing_branch,
        )

    def test_snapshot_persists_talent_balance_separately(
        self,
    ) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        store_start = script.index(
            "function TT_CampaignStoreTalentSnapshot takes unit u"
        )
        store_end = script.index("endfunction", store_start)
        store_body = script[store_start:store_end]
        self.assertIn("TT_RegisteredHeroIndex(u)", store_body)
        self.assertIn('snapshotKey + ":unspent"', store_body)
        self.assertIn(
            "set available = TT_UNSPENT_POINTS[heroIndex]",
            store_body,
        )

        restore_start = script.index(
            "function TT_CampaignRestoreTalentSnapshot takes unit u"
        )
        restore_end = script.index("endfunction", restore_start)
        restore_body = script[restore_start:restore_end]
        self.assertIn('snapshotKey + ":unspent"', restore_body)
        self.assertIn(
            "set TT_UNSPENT_POINTS[heroIndex] = unspent",
            restore_body,
        )

    def test_prestore_capture_refreshes_balance_without_mutating_unit(
        self,
    ) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        start = script.index(
            "function TT_CampaignCaptureTalentForStore takes"
        )
        end = script.index("endfunction", start)
        body = script[start:end]

        self.assertIn("TT_RegisterHeroCore(u, true)", body)
        self.assertIn("TT_ReadTierChoice(u, tier)", body)
        self.assertIn("TT_SyncAwardedFromMarkers(u)", body)
        self.assertIn("TT_SelectedTierCount(u)", body)
        self.assertIn("set TT_UNSPENT_POINTS[heroIndex] = unspent", body)
        self.assertIn(
            "event=CAMPAIGN_PRESTORE_TALENT_CAPTURED",
            body,
        )
        for forbidden in (
            "UnitAddAbility(",
            "UnitRemoveAbility(",
            "BlzUnitHideAbility(",
            "TT_PreserveTalentNodes(",
            "TT_HideSelectedTalentAbilities(",
        ):
            self.assertNotIn(forbidden, body)

    def test_talent_runtime_never_modifies_skill_points(self) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("UnitModifySkillPoints", script)
        self.assertNotIn("SelectHeroSkill", script)
        self.assertNotIn("TT_TrimNativePointsToUnspent", script)
        self.assertNotIn("CAMPAIGN_PANEL_POINTS_TRIM", script)
        self.assertNotIn("CAMPAIGN_ACTIVITY_RECONCILE", script)
        self.assertNotIn("CAMPAIGN_SYNC_RECONCILE", script)

    def test_ui_refresh_keeps_selected_talent_nodes_hidden(self) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        globals_text = GLOBALS.read_text(encoding="utf-8")
        self.assertIn(
            "boolean array TT_TALENT_UI_PRIMING",
            globals_text,
        )
        refresh_start = script.index(
            "function TT_OnTalentUiRebuildTimer takes nothing returns nothing"
        )
        refresh_end = script.index("endfunction", refresh_start)
        refresh_body = script[refresh_start:refresh_end]

        self.assertNotIn("UnitRemoveAbility", refresh_body)
        self.assertNotIn("UnitAddAbility", refresh_body)
        self.assertNotIn("SetUnitAbilityLevel", refresh_body)
        self.assertNotIn("UnitModifySkillPoints", refresh_body)
        self.assertNotIn("SelectHeroSkill", refresh_body)
        self.assertNotIn("TT_TalentAbilityId(100 + i)", refresh_body)
        self.assertIn(
            "call TT_HideSelectedTalentAbilities(u)",
            refresh_body,
        )
        self.assertLess(
            refresh_body.index(
                "set TT_TALENT_UI_PRIMING[heroIndex] = false"
            ),
            refresh_body.index(
                "call TT_HideSelectedTalentAbilities(u)"
            ),
        )
        self.assertNotIn(
            "call BlzUnitHideAbility(u, abilityId, false)",
            refresh_body,
        )
        self.assertIn("event=TALENT_UI_REFRESH", refresh_body)

    def test_campaign_restore_primes_the_native_talent_ui_then_hides(
        self,
    ) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        restore_start = script.index(
            "function TT_CampaignRestoreTalentSnapshot takes unit u"
        )
        restore_end = script.index("endfunction", restore_start)
        restore_body = script[restore_start:restore_end]
        self.assertIn(
            "set TT_TALENT_UI_PRIMING[heroIndex] = true",
            restore_body,
        )
        self.assertLess(
            restore_body.index(
                "set TT_TALENT_UI_PRIMING[heroIndex] = true"
            ),
            restore_body.index(
                "call TT_RestoreTalentState(u)"
            ),
        )
        self.assertLess(
            restore_body.index(
                "call TT_HideSelectedTalentAbilities(u)"
            ),
            restore_body.index(
                "call TT_ScheduleTalentUiRebuild(u, heroIndex)"
            ),
        )
        self.assertIn(
            "if TT_START_READY then",
            restore_body,
        )

        ready_start = script.index(
            "function TT_MarkStartReady takes nothing returns nothing"
        )
        ready_end = script.index("endfunction", ready_start)
        ready_body = script[ready_start:ready_end]
        self.assertIn(
            "call TT_SchedulePrimedTalentUis()",
            ready_body,
        )

        primed_start = script.index(
            "function TT_SchedulePrimedTalentUis takes nothing returns nothing"
        )
        primed_end = script.index("endfunction", primed_start)
        primed_body = script[primed_start:primed_end]
        self.assertIn(
            "if TT_TALENT_UI_PRIMING[i] then",
            primed_body,
        )
        self.assertIn(
            "call TT_ScheduleTalentUiRebuild(u, i)",
            primed_body,
        )

        hide_start = script.index(
            "function TT_HideSelectedTalentAbilities takes unit u"
        )
        hide_end = script.index("endfunction", hide_start)
        hide_body = script[hide_start:hide_end]
        self.assertIn(
            "if heroIndex >= 0 and TT_TALENT_UI_PRIMING[heroIndex] then",
            hide_body,
        )

    def test_selected_talent_nodes_stay_hidden_after_restore(
        self,
    ) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        hide_start = script.index(
            "function TT_HideSelectedTalentAbilities takes unit u"
        )
        hide_end = script.index("endfunction", hide_start)
        hide_body = script[hide_start:hide_end]
        self.assertIn(
            "call BlzUnitHideAbility(u, abilityId, true)",
            hide_body,
        )
        self.assertNotIn(
            "call BlzUnitHideAbility(u, abilityId, false)",
            hide_body,
        )
        self.assertNotIn("TT_RevealSelectedTalentAbilities", script)

        restore_start = script.index(
            "function TT_RestoreTalentState takes unit u"
        )
        restore_end = script.index("endfunction", restore_start)
        restore_body = script[restore_start:restore_end]
        self.assertIn(
            "call TT_HideSelectedTalentAbilities(u)",
            restore_body,
        )
        capture_start = script.index(
            "function TT_CaptureTalentState takes unit u"
        )
        capture_end = script.index("endfunction", capture_start)
        capture_body = script[capture_start:capture_end]
        self.assertIn(
            "call TT_HideSelectedTalentAbilities(u)",
            capture_body,
        )
        hero_skill_start = script.index(
            "function TT_OnHeroSkill takes nothing returns nothing"
        )
        hero_skill_end = script.index("endfunction", hero_skill_start)
        hero_skill_body = script[hero_skill_start:hero_skill_end]
        self.assertIn(
            'call TT_ApplyTalentSelectionImmediate(u, "HERO_SKILL")',
            hero_skill_body,
        )
        immediate_start = script.index(
            "function TT_ApplyTalentSelectionImmediate takes"
        )
        immediate_end = script.index(
            "endfunction",
            immediate_start,
        )
        self.assertIn(
            "call TT_HideSelectedTalentAbilities(u)",
            script[immediate_start:immediate_end],
        )

    def test_talent_balance_tracks_awards_and_selected_tiers(
        self,
    ) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        globals_text = GLOBALS.read_text(encoding="utf-8")
        self.assertIn("integer array TT_UNSPENT_POINTS", globals_text)
        self.assertIn("integer array TT_SELECTED_TIER_COUNT", globals_text)
        self.assertIn(
            "set TT_UNSPENT_POINTS[i] = "
            "TT_AwardedCount(i) - TT_SELECTED_TIER_COUNT[i]",
            script,
        )
        self.assertIn("event=TALENT_POINTS_BALANCE", script)

    def test_level_changes_wait_before_issuing_points(self) -> None:
        script = SCRIPT.read_text(encoding="utf-8")
        globals_text = GLOBALS.read_text(encoding="utf-8")
        self.assertIn("integer array TT_POINT_LEVEL_SEEN", globals_text)
        self.assertIn("real array TT_POINT_LEVEL_SINCE", globals_text)
        self.assertIn(
            "if TT_POINT_LEVEL_SEEN[heroIndex] != level then",
            script,
        )
        self.assertIn(
            "now - TT_POINT_LEVEL_SINCE[heroIndex] < 0.75",
            script,
        )
        self.assertIn("event=POINT_LEVEL_WAIT", script)


if __name__ == "__main__":
    unittest.main()
