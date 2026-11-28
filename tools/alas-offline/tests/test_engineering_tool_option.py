from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(
    0,
    str(ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"),
)

import alas_offline  # noqa: E402
import build_engineering_terminal  # noqa: E402
from offline_core import OfflineBuilder  # noqa: E402


class EngineeringToolOptionTests(unittest.TestCase):
    def test_builder_defaults_to_disabled(self) -> None:
        builder = OfflineBuilder(lambda _text: None)

        self.assertFalse(builder.engineering_terminal)

    def test_builder_accepts_enabled_option(self) -> None:
        builder = OfflineBuilder(
            lambda _text: None,
            engineering_terminal=True,
        )

        self.assertTrue(builder.engineering_terminal)

    def test_cli_passes_engineering_switch(self) -> None:
        captured = {}

        class FakeBuilder:
            def __init__(self, _log, **kwargs) -> None:
                captured.update(kwargs)

            def build(self, _source, _output, **_kwargs) -> None:
                return None

        with tempfile.TemporaryDirectory() as temp_name:
            source = Path(temp_name) / "source.w3x"
            output = Path(temp_name) / "output.w3x"
            source.write_bytes(b"")
            with patch.object(
                alas_offline,
                "OfflineBuilder",
                FakeBuilder,
            ):
                result = alas_offline.run_cli(
                    [
                        "--cli",
                        "--source",
                        str(source),
                        "--output",
                        str(output),
                        "--engineering-terminal",
                    ]
                )

        self.assertEqual(result, 0)
        self.assertTrue(captured["engineering_terminal"])

    def test_gui_checkbox_defaults_off(self) -> None:
        source = (APP_DIR / "alas_offline.py").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "self.engineering_terminal_var = tk.BooleanVar(value=False)",
            source,
        )
        self.assertIn(
            "text=\"工程科技升级（JASS 地图/战役，默认关闭）\"",
            source,
        )
        self.assertGreater(
            source.index(
                "engineering_row = ttk.Frame(options)"
            ),
            source.index(
                "self.campaign_equipment_drops_hint_label.pack"
            ),
        )

    def test_builder_routes_campaign_chapters_through_engineering(self) -> None:
        core_source = (APP_DIR / "offline_core.py").read_text(
            encoding="utf-8"
        )

        self.assertTrue(
            hasattr(
                build_engineering_terminal,
                "build_campaign",
            )
        )
        self.assertIn(
            "ENGINEERING_TERMINAL.build_campaign(",
            core_source,
        )
        self.assertIn("injected_chapters,", core_source)
        self.assertIn(
            'info.source_kind == "campaign"',
            core_source,
        )


if __name__ == "__main__":
    unittest.main()
