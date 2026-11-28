from __future__ import annotations

import os
import struct
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(
    0,
    str(ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"),
)

import offline_core  # noqa: E402
from assets import audit_alas_campaign as campaign_audit  # noqa: E402


class AuditContinuationTests(unittest.TestCase):
    def test_audit_exception_becomes_a_warning(self) -> None:
        builder = offline_core.OfflineBuilder()
        warnings: list[str] = []

        builder._run_audit_step(
            "sample",
            mock.Mock(side_effect=RuntimeError("audit failed")),
            warnings,
        )

        self.assertEqual(warnings, ["sample: audit failed"])

    def test_audit_nonzero_exit_becomes_a_warning(self) -> None:
        builder = offline_core.OfflineBuilder()
        warnings: list[str] = []

        builder._run_audit_step("sample", lambda: 7, warnings)

        self.assertEqual(warnings, ["sample: exit code 7"])

    def test_all_campaign_audits_continue_after_failures(self) -> None:
        builder = offline_core.OfflineBuilder()
        audit_names = (
            "_audit_engineering_terminal",
            "_audit_universal_talents",
            "_audit_wild_equipment_drops",
            "_audit_new_backpack",
            "_audit_item_rules",
            "_audit_ft_data",
            "_audit_graphics_mode",
        )
        patches = [
            mock.patch.object(
                builder,
                name,
                side_effect=RuntimeError(name),
            )
            for name in audit_names
        ]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        with mock.patch.object(builder, "run", return_value=9):
            warnings = builder._run_audits(
                Path("source.w3n"),
                Path("work"),
                Path("output.w3n"),
                "jass",
                ["kuaitu01.w3x"],
                {},
                "campaign",
                "",
            )

        self.assertEqual(len(warnings), 9)
        self.assertTrue(
            all(message.strip() for message in warnings),
        )

    def test_legacy_gbk_import_name_keeps_raw_archive_bytes(self) -> None:
        raw_name = bytes.fromhex("d1a9d0dc2e6d6478")
        data = (
            struct.pack("<II", 1, 1)
            + b"\x08"
            + raw_name
            + b"\x00"
        )

        entries = campaign_audit.campaign_import_entries(data)

        self.assertEqual(len(entries), 1)
        display, archive_name = entries[0]
        self.assertEqual(display, "war3campImported\\雪熊.mdx")
        self.assertEqual(
            archive_name,
            b"war3campImported\\" + raw_name,
        )

    def test_audit_help_is_safe_in_a_gbk_console(self) -> None:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "gbk"
        env["PYTHONUTF8"] = "0"
        result = subprocess.run(
            [
                sys.executable,
                str(APP_DIR / "assets" / "audit_alas_campaign.py"),
                "--help",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("UnicodeEncodeError", result.stderr)


if __name__ == "__main__":
    unittest.main()
