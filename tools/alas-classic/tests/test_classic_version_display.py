from __future__ import annotations

import contextlib
import io
import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

import alas_classic  # noqa: E402
from classic_version import APP_VERSION, BUILD_DATE, BUILD_TIME  # noqa: E402


class ClassicVersionDisplayTests(unittest.TestCase):
    def test_build_time_is_recorded_to_the_minute(self) -> None:
        self.assertRegex(
            BUILD_TIME,
            r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$",
        )
        self.assertEqual(BUILD_DATE, BUILD_TIME[:10])

    def test_cli_version_contains_version_and_build_time(self) -> None:
        output = io.StringIO()
        with (
            contextlib.redirect_stdout(output),
            self.assertRaises(SystemExit) as raised,
        ):
            alas_classic.main(["--version"])

        self.assertEqual(raised.exception.code, 0)
        self.assertEqual(
            output.getvalue().strip(),
            f"ALAS Classic {APP_VERSION}｜打包时间 {BUILD_TIME}",
        )

    def test_gui_exposes_version_and_build_time(self) -> None:
        source = (APP_DIR / "alas_classic.py").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            'root.title(\n'
            '        f"ALAS Classic {APP_VERSION}"\n'
            '        f"｜打包时间 {BUILD_TIME}"\n'
            '    )',
            source,
        )
        self.assertIn(
            'f"版本 {APP_VERSION}"\n'
            '            f"｜打包时间 {BUILD_TIME}"',
            source,
        )

    def test_packaging_refreshes_build_time_and_shortcut_description(
        self,
    ) -> None:
        source = (APP_DIR / "build_portable.ps1").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            'Get-Date -Format "yyyy-MM-dd HH:mm"',
            source,
        )
        self.assertIn('"BUILD_TIME = `"$buildTime`""', source)
        self.assertIn('[string][char]0xFF5C', source)
        self.assertIn(
            '"ALAS Classic " + $versionLabel + $packedLabel + " " '
            '+ $buildTime',
            source,
        )
        self.assertLess(
            source.index("[IO.File]::WriteAllText("),
            source.index("& $python -m PyInstaller"),
        )


if __name__ == "__main__":
    unittest.main()
