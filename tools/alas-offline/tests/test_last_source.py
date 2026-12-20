from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

import alas_offline  # noqa: E402


class _Var:
    def __init__(self, value=None) -> None:
        self.value = value

    def get(self):
        return self.value

    def set(self, value) -> None:
        self.value = value


class LastSourcePersistenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.settings = self.root / "settings" / "settings.json"
        self.map = self.root / "test.w3x"
        self.map.write_bytes(b"map")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_round_trip_remembers_last_map(self) -> None:
        self.assertTrue(
            alas_offline.save_last_source(self.map, self.settings)
        )

        self.assertEqual(
            alas_offline.load_last_source(self.settings),
            self.map.resolve(),
        )

    def test_round_trip_remembers_source_folder(self) -> None:
        folder = self.root / "maps"
        folder.mkdir()
        (folder / "chapter.w3m").write_bytes(b"map")

        self.assertTrue(
            alas_offline.save_last_source(folder, self.settings)
        )
        self.assertEqual(
            alas_offline.load_last_source(self.settings),
            folder.resolve(),
        )

        (folder / "chapter.w3m").unlink()
        self.assertIsNone(alas_offline.load_last_source(self.settings))

    def test_missing_or_unsupported_source_is_not_saved(self) -> None:
        missing = self.root / "missing.w3x"
        other = self.root / "notes.txt"
        other.write_text("x", encoding="utf-8")

        self.assertFalse(
            alas_offline.save_last_source(missing, self.settings)
        )
        self.assertFalse(
            alas_offline.save_last_source(other, self.settings)
        )
        self.assertFalse(self.settings.exists())

    def test_malformed_or_unknown_settings_are_ignored(self) -> None:
        self.settings.parent.mkdir(parents=True)
        for payload in (
            "{broken",
            "[]",
            '{"last_source": 123}',
            '{"last_source": ""}',
        ):
            self.settings.write_text(payload, encoding="utf-8")
            self.assertIsNone(
                alas_offline.load_last_source(self.settings)
            )

    def test_save_preserves_other_settings(self) -> None:
        self.settings.parent.mkdir(parents=True)
        self.settings.write_text(
            json.dumps({"other": "keep"}),
            encoding="utf-8",
        )

        self.assertTrue(
            alas_offline.save_last_source(self.map, self.settings)
        )

        data = json.loads(self.settings.read_text(encoding="utf-8"))
        self.assertEqual(data["other"], "keep")
        self.assertEqual(data["last_source"], str(self.map.resolve()))

    def test_default_settings_file_uses_local_app_data(self) -> None:
        local = self.root / "local"
        with mock.patch.dict(
            os.environ,
            {"LOCALAPPDATA": str(local)},
            clear=False,
        ):
            self.assertEqual(
                alas_offline.default_ui_settings_file(),
                local / "ALASOffline" / "settings.json",
            )


class LastSourceGuiFlowTests(unittest.TestCase):
    def test_choose_source_remembers_selected_map(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "test.w3x"
            source.write_bytes(b"map")
            app = SimpleNamespace(
                filedialog=SimpleNamespace(
                    askopenfilename=mock.Mock(
                        return_value=str(source)
                    )
                ),
                recursive_var=_Var(True),
                source_var=_Var(""),
                output_var=_Var(""),
                start_preflight=mock.Mock(),
            )
            with mock.patch.object(
                alas_offline,
                "save_last_source",
            ) as save:
                alas_offline.OfflineApp.choose_source(app)

            save.assert_called_once_with(source)
            self.assertEqual(app.source_var.get(), str(source))
            self.assertFalse(app.recursive_var.get())
            self.assertEqual(
                app.output_var.get(),
                str(alas_offline.default_output_for_source(source)),
            )
            app.start_preflight.assert_called_once_with()

    def test_restore_populates_source_output_and_starts_preflight(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "test.w3x"
            source.write_bytes(b"map")
            app = object.__new__(alas_offline.OfflineApp)
            app.recursive_var = _Var(True)
            app.source_var = _Var("")
            app.output_var = _Var("")
            app.info_var = _Var("")
            app.append_log = mock.Mock()
            app.start_preflight = mock.Mock()
            app.root = SimpleNamespace(after=mock.Mock())

            with mock.patch.object(
                alas_offline,
                "load_last_source",
                return_value=source.resolve(),
            ):
                restored = alas_offline.OfflineApp.restore_last_source(
                    app
                )

            self.assertTrue(restored)
            self.assertEqual(app.source_var.get(), str(source.resolve()))
            self.assertFalse(app.recursive_var.get())
            self.assertEqual(
                app.output_var.get(),
                str(alas_offline.default_output_for_source(source)),
            )
            app.root.after.assert_called_once_with(
                100,
                app.start_preflight,
            )
            self.assertIn("test.w3x", app.info_var.get())
            app.append_log.assert_called_once()

    def test_restore_without_last_source_keeps_workspace_empty(
        self,
    ) -> None:
        app = object.__new__(alas_offline.OfflineApp)
        app.source_var = _Var("")
        app.output_var = _Var("")
        app.root = SimpleNamespace(after=mock.Mock())

        with mock.patch.object(
            alas_offline,
            "load_last_source",
            return_value=None,
        ):
            restored = alas_offline.OfflineApp.restore_last_source(app)

        self.assertFalse(restored)
        self.assertEqual(app.source_var.get(), "")
        self.assertEqual(app.output_var.get(), "")
        app.root.after.assert_not_called()

    def test_manual_source_is_remembered_when_preflight_starts(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "manual.w3x"
            source.write_bytes(b"map")
            app = object.__new__(alas_offline.OfflineApp)
            app.worker = None
            app.source_var = _Var(str(source))
            app.cancel_event = mock.Mock()
            app.update_new_backpack_capability = mock.Mock()
            app.set_busy = mock.Mock()
            app.status_var = _Var("")
            app.events = mock.Mock()

            with mock.patch.object(
                alas_offline,
                "save_last_source",
            ) as save, mock.patch.object(
                alas_offline.threading,
                "Thread",
            ) as thread:
                alas_offline.OfflineApp.start_preflight(app)

            save.assert_called_once_with(source)
            thread.return_value.start.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
