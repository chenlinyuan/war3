from __future__ import annotations

import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))

import offline_core  # noqa: E402


class RuntimeDebugLogsOptionTests(unittest.TestCase):
    def test_builder_defaults_runtime_debug_logs_to_false(self) -> None:
        builder = offline_core.OfflineBuilder()

        self.assertFalse(builder.runtime_debug_logs)
        self.assertEqual(
            builder._env()["ALAS_RUNTIME_DEBUG_LOGS"],
            "0",
        )

    def test_builder_can_enable_runtime_debug_logs(self) -> None:
        builder = offline_core.OfflineBuilder(
            runtime_debug_logs=True,
        )

        self.assertTrue(builder.runtime_debug_logs)
        self.assertEqual(
            builder._env()["ALAS_RUNTIME_DEBUG_LOGS"],
            "1",
        )

    def test_gui_and_cli_expose_one_shared_runtime_logging_switch(
        self,
    ) -> None:
        source = (
            APP_DIR / "alas_offline.py"
        ).read_text(encoding="utf-8")

        self.assertIn("--runtime-debug-logs", source)
        self.assertIn(
            "self.runtime_debug_logs_var = tk.BooleanVar(value=False)",
            source,
        )
        self.assertIn(
            "启用运行期排障日志（战役掉落与工程终端，默认关闭）",
            source,
        )
        self.assertGreaterEqual(
            source.count("runtime_debug_logs=args.runtime_debug_logs"),
            1,
        )
        self.assertEqual(
            source.count("runtime_debug_logs=("),
            2,
        )

    def test_shared_switch_reaches_drops_and_engineering(self) -> None:
        core_source = (
            APP_DIR / "offline_core.py"
        ).read_text(encoding="utf-8")
        drop_source = (
            ROOT
            / "tools"
            / "war3map-injector"
            / "wild_equipment_drops.py"
        ).read_text(encoding="utf-8")

        self.assertEqual(
            core_source.count(
                "debug_logging=self.runtime_debug_logs"
            ),
            4,
        )
        self.assertIn(
            "debug_logging: bool = False",
            drop_source,
        )


if __name__ == "__main__":
    unittest.main()
