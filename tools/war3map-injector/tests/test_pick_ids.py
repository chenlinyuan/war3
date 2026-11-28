from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock


INJECTOR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INJECTOR))

import pick_ids  # noqa: E402


class PickIdsPathTests(unittest.TestCase):
    def test_cross_drive_path_falls_back_to_absolute(self) -> None:
        config = r"H:\ALAS-Offline-Cache\config\wings.py"
        with mock.patch.object(
            pick_ids.os.path,
            "relpath",
            side_effect=ValueError(
                "path is on mount 'H:', start on mount 'G:'"
            ),
        ):
            shown = pick_ids.display_path(config, r"G:\war3\tools")

        self.assertEqual(shown, os.path.abspath(config))

    def test_same_drive_path_stays_relative(self) -> None:
        shown = pick_ids.display_path(
            r"G:\war3\tools\config\wings.py",
            r"G:\war3\tools",
        )

        self.assertEqual(
            shown.replace("/", "\\"),
            "config\\wings.py",
        )


if __name__ == "__main__":
    unittest.main()
