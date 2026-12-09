from __future__ import annotations

import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))

import alas_offline  # noqa: E402
import offline_core  # noqa: E402


class DropArtOptionTests(unittest.TestCase):
    def test_core_imports_drop_art_by_default(self) -> None:
        builder = offline_core.OfflineBuilder()

        self.assertTrue(builder.import_drop_art)
        self.assertEqual(builder._env()["ALAS_IMPORT_DROP_ART"], "1")

    def test_core_can_disable_drop_art(self) -> None:
        builder = offline_core.OfflineBuilder(
            import_drop_art=False,
        )

        self.assertFalse(builder.import_drop_art)
        self.assertEqual(builder._env()["ALAS_IMPORT_DROP_ART"], "0")

    def test_gui_and_cli_expose_drop_art_choice(self) -> None:
        source = (
            ROOT / "tools" / "alas-offline" / "alas_offline.py"
        ).read_text(encoding="utf-8")

        self.assertIn("--no-drop-art", source)
        self.assertIn(
            "self.import_drop_art_var = tk.BooleanVar(value=True)",
            source,
        )
        self.assertIn(
            "导入决定版掉落模型（默认，增大体积）",
            source,
        )
        self.assertEqual(
            source.count(
                "import_drop_art=self.import_drop_art_var.get()"
            ),
            2,
        )
        builder_source = (
            ROOT / "tools" / "alas-offline" / "offline_core.py"
        ).read_text(encoding="utf-8")
        self.assertEqual(
            builder_source.count(
                "import_art=self.import_drop_art"
            ),
            2,
        )


if __name__ == "__main__":
    unittest.main()
