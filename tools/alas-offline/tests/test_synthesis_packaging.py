from __future__ import annotations

import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]


class SynthesisPackagingTests(unittest.TestCase):
    def test_portable_spec_collects_synthesis_data(self) -> None:
        spec = (APP_DIR / "ALAS-Offline.spec").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            '(str(root / "synthesis"), "synthesis")',
            spec,
        )
        self.assertTrue(
            (ROOT / "synthesis" / "lost_temple_recipes.json").is_file()
        )

    def test_runtime_synthesis_module_is_discovered(self) -> None:
        self.assertTrue(
            (
                ROOT
                / "tools"
                / "war3map-injector"
                / "synthesis.py"
            ).is_file()
        )
        script = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")
        self.assertIn("function SYN_TryCraft", script)
        self.assertIn("// SYN_RECIPE_DATA_BEGIN", script)


if __name__ == "__main__":
    unittest.main()
