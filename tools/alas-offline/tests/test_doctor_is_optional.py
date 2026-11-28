from __future__ import annotations

import sys
import tempfile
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

import alas_offline  # noqa: E402


class DoctorOptionalTests(unittest.TestCase):
    def _run_cli(self, extra: list[str]) -> dict[str, object]:
        captured: dict[str, object] = {}

        class FakeBuilder:
            def __init__(self, _log, **_kwargs) -> None:
                return

            def build(self, _source, _output, **kwargs) -> None:
                captured.update(kwargs)

        with tempfile.TemporaryDirectory() as temp_name:
            source = Path(temp_name) / "source.w3x"
            output = Path(temp_name) / "output.w3x"
            source.write_bytes(b"")
            with mock.patch.object(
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
                        *extra,
                    ]
                )
        self.assertEqual(result, 0)
        return captured

    def test_cli_skips_doctor_by_default(self) -> None:
        self.assertFalse(self._run_cli([])["doctor"])

    def test_cli_can_opt_into_doctor(self) -> None:
        self.assertTrue(self._run_cli(["--doctor"])["doctor"])

    def test_gui_doctor_checkbox_defaults_off(self) -> None:
        source = (APP_DIR / "alas_offline.py").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "self.doctor_var = tk.BooleanVar(value=False)",
            source,
        )
        self.assertIn(
            "执行 Map Doctor 深度检查（可选）",
            source,
        )


if __name__ == "__main__":
    unittest.main()
