from __future__ import annotations

import contextlib
import io
import re
import sys
import unittest
from pathlib import Path
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

import alas_offline  # noqa: E402
from version import APP_VERSION, BUILD_DATE, BUILD_TIME  # noqa: E402


class VersionDisplayTests(unittest.TestCase):
    def test_build_time_is_recorded_to_the_minute(self) -> None:
        self.assertRegex(
            BUILD_TIME,
            r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$",
        )
        self.assertEqual(BUILD_DATE, BUILD_TIME[:10])

    def test_version_output_contains_version_and_build_time(self) -> None:
        output = io.StringIO()
        with (
            mock.patch.object(
                sys,
                "argv",
                ["alas_offline.py", "--version"],
            ),
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(alas_offline.main(), 0)

        self.assertEqual(
            output.getvalue().strip(),
            f"ALAS 离线改图工具 {APP_VERSION}｜打包时间 {BUILD_TIME}",
        )

    def test_gui_title_and_header_show_version_and_build_time(self) -> None:
        source = (APP_DIR / "alas_offline.py").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            'root.title(\n'
            '            f"ALAS 离线改图工具 {APP_VERSION}"\n'
            '            f"｜打包时间 {BUILD_TIME}"\n'
            '        )',
            source,
        )
        self.assertIn(
            'f"版本 {APP_VERSION}"\n'
            '                f"｜打包时间 {BUILD_TIME}"',
            source,
        )

    def test_packaging_refreshes_build_time_before_pyinstaller(self) -> None:
        source = (APP_DIR / "build_portable.ps1").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            'Get-Date -Format "yyyy-MM-dd HH:mm"',
            source,
        )
        self.assertIn('"BUILD_TIME = `"$BuildTime`""', source)
        self.assertLess(
            source.index("[IO.File]::WriteAllText("),
            source.index("& $Python @PyArgs"),
        )


if __name__ == "__main__":
    unittest.main()
