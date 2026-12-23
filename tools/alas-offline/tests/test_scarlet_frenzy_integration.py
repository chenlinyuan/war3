from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(0, str(ROOT / "tools" / "recover"))

import offline_core  # noqa: E402


class ScarletFrenzyFinalVerificationTests(unittest.TestCase):
    def test_final_verification_receives_model_only_interlude(self) -> None:
        skipped = {
            "ScarletCrusader05Interlude.w3x": "interlude",
            "UnrelatedInterlude.w3x": "interlude",
        }
        with mock.patch.object(
            offline_core.CAMP,
            "verify_campaign_chapters",
        ) as verify:
            offline_core.verify_compressed_campaign_chapters(
                Path("source.w3n"),
                Path("output.w3n"),
                skipped,
                "scarlet-frenzy-300",
            )

        verify.assert_called_once_with(
            Path("source.w3n"),
            Path("output.w3n"),
            set(skipped),
            {"ScarletCrusader05Interlude.w3x"},
        )

    def test_other_campaigns_keep_all_skipped_chapters_strict(self) -> None:
        skipped = {
            "ScarletCrusader05Interlude.w3x": "interlude",
        }
        with mock.patch.object(
            offline_core.CAMP,
            "verify_campaign_chapters",
        ) as verify:
            offline_core.verify_compressed_campaign_chapters(
                Path("source.w3n"),
                Path("output.w3n"),
                skipped,
                None,
            )

        verify.assert_called_once_with(
            Path("source.w3n"),
            Path("output.w3n"),
            set(skipped),
            set(),
        )


if __name__ == "__main__":
    unittest.main()
