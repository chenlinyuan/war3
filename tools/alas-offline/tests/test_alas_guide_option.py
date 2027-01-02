from __future__ import annotations

import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))

import offline_core  # noqa: E402


class AlasGuideOptionTests(unittest.TestCase):
    def test_builder_defaults_guide_to_off(self) -> None:
        builder = offline_core.OfflineBuilder()

        self.assertFalse(builder.include_alas_guide)
        self.assertEqual(
            builder._env()["ALAS_INCLUDE_GUIDE"],
            "0",
        )

    def test_builder_can_enable_guide(self) -> None:
        builder = offline_core.OfflineBuilder(
            include_alas_guide=True,
        )

        self.assertTrue(builder.include_alas_guide)
        self.assertEqual(
            builder._env()["ALAS_INCLUDE_GUIDE"],
            "1",
        )

    def test_classic_target_rejects_reforged_guide_option(self) -> None:
        with self.assertRaisesRegex(
            offline_core.OfflineToolError,
            "ALAS guide",
        ):
            offline_core.OfflineBuilder(
                target_client="classic",
                include_alas_guide=True,
            )

    def test_gui_cli_and_builders_share_opt_in_switch(self) -> None:
        source = (
            APP_DIR / "alas_offline.py"
        ).read_text(encoding="utf-8")

        self.assertIn("--include-alas-guide", source)
        self.assertIn(
            "self.include_alas_guide_var = tk.BooleanVar(value=False)",
            source,
        )
        self.assertIn(
            "添加 ALAS 修改指南任务",
            source,
        )
        self.assertGreaterEqual(
            source.count(
                "include_alas_guide=args.include_alas_guide"
            ),
            1,
        )
        self.assertGreaterEqual(
            source.count("include_alas_guide=("),
            2,
        )

    def test_injectors_default_to_no_guide(self) -> None:
        source = (
            ROOT
            / "tools"
            / "war3map-injector"
            / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'os.environ.get(\n        "ALAS_INCLUDE_GUIDE",',
            source,
        )
        self.assertIn(
            "def prepare_alas_startup(",
            source,
        )
        self.assertIn(
            "include_alas_guide: bool | None = None",
            source,
        )


if __name__ == "__main__":
    unittest.main()
