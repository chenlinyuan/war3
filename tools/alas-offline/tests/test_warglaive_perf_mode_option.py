from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(INJECTOR))

import offline_core  # noqa: E402
import port_weapon_campaign as WPN  # noqa: E402


class WarglaivePerformanceModeOptionTests(unittest.TestCase):
    def test_builder_defaults_to_default_and_exposes_environment(self) -> None:
        builder = offline_core.OfflineBuilder()

        self.assertEqual(builder.warglaive_perf_mode, "default")
        self.assertEqual(
            builder._env()["ALAS_WARGLAIVE_PERF_MODE"],
            "default",
        )

    def test_builder_accepts_ultra_and_rejects_unknown_modes(self) -> None:
        builder = offline_core.OfflineBuilder(
            warglaive_perf_mode="ultra",
        )
        self.assertEqual(builder.warglaive_perf_mode, "ultra")
        self.assertEqual(
            builder._env()["ALAS_WARGLAIVE_PERF_MODE"],
            "ultra",
        )
        with self.assertRaises(offline_core.OfflineToolError):
            offline_core.OfflineBuilder(
                warglaive_perf_mode="impossible",
            )

    def test_gui_and_cli_share_default_warglaive_perf_selector(self) -> None:
        source = (APP_DIR / "alas_offline.py").read_text(
            encoding="utf-8"
        )

        self.assertIn("--warglaive-perf-mode", source)
        self.assertIn(
            "WARGLAIVE_PERF_MODE_LABELS[\n"
            "                WARGLAIVE_PERF_MODE_DEFAULT\n"
            "            ]",
            source,
        )
        self.assertIn("self.warglaive_perf_mode_combo", source)
        self.assertIn("蛋刀寻路默认性能档：", source)
        self.assertIn(
            "warglaive_perf_mode=args.warglaive_perf_mode",
            source,
        )
        self.assertGreaterEqual(
            source.count("warglaive_perf_mode=("),
            2,
        )

    def test_warglaive_module_builder_patches_selected_default(
        self,
    ) -> None:
        expected = {
            "auto": "WGL_PERF_MODE_AUTO",
            "low": "WGL_PERF_MODE_LOW",
            "default": "WGL_PERF_MODE_DEFAULT",
            "high": "WGL_PERF_MODE_HIGH",
            "ultra": "WGL_PERF_MODE_ULTRA",
        }
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            for mode, constant in expected.items():
                module = WPN.build_warglaive_module(
                    work / mode,
                    "I106",
                    perf_mode=mode,
                )
                globals_text = (module / "g.j").read_text(
                    encoding="utf-8"
                )
                self.assertIn(
                    "integer WGL_DEFAULT_PERF_MODE = " + constant,
                    globals_text,
                )

    def test_warglaive_module_builder_honors_environment(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            with mock.patch.dict(
                os.environ,
                {"ALAS_WARGLAIVE_PERF_MODE": "ultra"},
            ):
                module = WPN.build_warglaive_module(
                    Path(temp_name),
                    "I106",
                )
            globals_text = (module / "g.j").read_text(
                encoding="utf-8"
            )
        self.assertIn(
            "integer WGL_DEFAULT_PERF_MODE = "
            "WGL_PERF_MODE_ULTRA",
            globals_text,
        )


if __name__ == "__main__":
    unittest.main()
