from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_DIR))

import launcher  # noqa: E402


class SilentProcessTests(unittest.TestCase):
    def test_windowed_launcher_replaces_missing_console_streams(self) -> None:
        created = []
        try:
            with (
                mock.patch.object(sys, "stdout", None),
                mock.patch.object(sys, "stderr", None),
            ):
                created = launcher.ensure_console_streams()
                self.assertIsNotNone(sys.stdout)
                self.assertIsNotNone(sys.stderr)
                self.assertTrue(hasattr(sys.stdout, "reconfigure"))
                self.assertTrue(hasattr(sys.stderr, "reconfigure"))
        finally:
            for stream in created:
                stream.close()

    def test_windows_child_process_options_hide_console(self) -> None:
        options = launcher.hidden_process_options()
        if sys.platform != "win32":
            self.assertEqual(options, {})
            return
        self.assertTrue(
            int(options["creationflags"])
            & subprocess.CREATE_NO_WINDOW
        )
        startupinfo = options["startupinfo"]
        self.assertTrue(
            startupinfo.dwFlags & subprocess.STARTF_USESHOWWINDOW
        )
        self.assertEqual(startupinfo.wShowWindow, subprocess.SW_HIDE)

    def test_launcher_installs_hidden_subprocess_defaults(self) -> None:
        source = (APP_DIR / "launcher.py").read_text(encoding="utf-8")
        self.assertIn(
            "install_hidden_subprocess_defaults()",
            source,
        )
        self.assertIn("subprocess.Popen = hidden_popen", source)
        self.assertIn(
            'kwargs["creationflags"] = creationflags',
            source,
        )
        self.assertIn(
            "startupinfo.wShowWindow = subprocess.SW_HIDE",
            source,
        )


if __name__ == "__main__":
    unittest.main()
