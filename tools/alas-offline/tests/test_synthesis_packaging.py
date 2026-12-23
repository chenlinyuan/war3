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
        self.assertIn(
            'classic_shop_payload = (',
            spec,
        )
        self.assertIn(
            'root / "tools" / "alas-classic" / "payload" / "shops"',
            spec,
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

    def test_portable_build_inputs_are_repository_resources(self) -> None:
        spec = (APP_DIR / "ALAS-Offline.spec").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            'wing_source = root / "maps" / "_wing_src"',
            spec,
        )
        self.assertNotIn(".w3x.orig", spec)

        requirements = (APP_DIR / "requirements.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("pyinstaller==", requirements.lower())
        self.assertIn("pillow==", requirements.lower())
        self.assertIn("numpy==", requirements.lower())

        self.assertTrue(
            (ROOT / "maps" / "_wing_src" / "StormfallRed.mdx").is_file()
        )
        self.assertTrue(
            (
                ROOT
                / "maps"
                / "port"
                / "lost_temple_30"
                / "LostTempleLV_BladeMaster30.w3x"
            ).is_file()
        )


if __name__ == "__main__":
    unittest.main()
