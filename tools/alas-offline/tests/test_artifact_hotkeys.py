from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path[:0] = [str(APP_DIR), str(INJECTOR), str(DOCTOR)]

import alas_offline  # noqa: E402
import artifact_hotkeys as HOTKEYS  # noqa: E402
import offline_core  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
from doctor.data import objects as OBJ  # noqa: E402


END = b"\0\0\0\0"


class _Value:
    def __init__(self, value: str) -> None:
        self.value = value

    def get(self) -> str:
        return self.value

    def set(self, value: str) -> None:
        self.value = value


class _MessageBox:
    def __init__(self) -> None:
        self.errors: list[tuple[str, str]] = []

    def showerror(self, title: str, message: str) -> None:
        self.errors.append((title, message))


def _ability(ident: str, base: str, fields: tuple = ()) -> tuple:
    return (0, base, ident, fields)


def _item(ident: str) -> tuple:
    return (0, ident, ident, ())


class ArtifactHotkeyTests(unittest.TestCase):
    def test_defaults_are_preserved(self) -> None:
        self.assertEqual(
            HOTKEYS.normalize_hotkeys(),
            {"A100": "F", "A105": "D", "A113": "C"},
        )

    def test_values_are_trimmed_uppercased_and_may_be_empty(self) -> None:
        self.assertEqual(
            HOTKEYS.normalize_hotkeys(
                {"A100": " q ", "A105": "", "A113": "7"}
            ),
            {"A100": "Q", "A105": "", "A113": "7"},
        )

    def test_invalid_hotkeys_are_rejected(self) -> None:
        for value in ("QQ", "F1", "é", "!"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    HOTKEYS.normalize_hotkeys({"A100": value})

    def test_builder_exports_selected_hotkeys_to_child_environment(self) -> None:
        builder = offline_core.OfflineBuilder(
            artifact_hotkeys={
                "A100": "q",
                "A105": "",
                "A113": "7",
            }
        )
        with tempfile.TemporaryDirectory() as temp_name:
            with mock.patch.object(
                offline_core,
                "generated_config_dir",
                return_value=Path(temp_name),
            ):
                env = builder._env()
        self.assertEqual(env["ALAS_ARTIFACT_HOTKEY_FINGER"], "Q")
        self.assertEqual(env["ALAS_ARTIFACT_HOTKEY_FROST"], "")
        self.assertEqual(env["ALAS_ARTIFACT_HOTKEY_WARGLAIVE"], "7")

    def test_cli_accepts_all_three_hotkey_overrides(self) -> None:
        with mock.patch.object(alas_offline, "OfflineBuilder") as builder:
            builder.return_value.build.return_value = object()
            result = alas_offline.run_cli(
                [
                    "--source",
                    "input.w3n",
                    "--output",
                    "output.w3n",
                    "--artifact-hotkey-finger",
                    "q",
                    "--artifact-hotkey-frost",
                    "",
                    "--artifact-hotkey-warglaive",
                    "7",
                ]
            )
        self.assertEqual(result, 0)
        self.assertEqual(
            builder.call_args.kwargs["artifact_hotkeys"],
            {"A100": "q", "A105": "", "A113": "7"},
        )

    def test_gui_values_are_normalized_before_the_build_starts(self) -> None:
        app = SimpleNamespace(
            finger_hotkey_var=_Value(" q "),
            frost_hotkey_var=_Value(""),
            warglaive_hotkey_var=_Value("7"),
        )
        self.assertEqual(
            alas_offline.selected_artifact_hotkeys_from_gui(app),
            {"A100": "Q", "A105": "", "A113": "7"},
        )
        self.assertEqual(app.finger_hotkey_var.get(), "Q")

    def test_gui_reports_invalid_hotkey_before_building(self) -> None:
        messagebox = _MessageBox()
        app = SimpleNamespace(
            finger_hotkey_var=_Value("QQ"),
            frost_hotkey_var=_Value("D"),
            warglaive_hotkey_var=_Value("C"),
            messagebox=messagebox,
        )
        self.assertIsNone(
            alas_offline.validated_artifact_hotkeys_from_gui(app)
        )
        self.assertEqual(messagebox.errors[0][0], "神器快捷键")

    def test_finalizer_writes_configured_ability_hotkeys(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            item_entries = [
                _item("I103"),
                _item("I105"),
                _item("I106"),
            ]
            ability_entries = [
                _ability(
                    "A100",
                    "ANfd",
                    (("ahky", 3, 0, 0, b"F", END),),
                ),
                _ability(
                    "A105",
                    "AOws",
                    (
                        ("ahky", 3, 0, 0, b"D", END),
                        ("arhk", 3, 0, 0, b"D", END),
                    ),
                ),
                _ability(
                    "A113",
                    "ANcl",
                    (("ahky", 3, 0, 0, b"C", END),),
                ),
            ]
            (work / "merged.w3t").write_bytes(
                OBJ.write_objects_bytes(3, item_entries, False)
            )
            (work / "merged.w3a").write_bytes(
                OBJ.write_objects_bytes(3, ability_entries, True)
            )
            with mock.patch.dict(
                os.environ,
                {
                    "ALAS_ARTIFACT_HOTKEY_FINGER": "q",
                    "ALAS_ARTIFACT_HOTKEY_FROST": "r",
                    "ALAS_ARTIFACT_HOTKEY_WARGLAIVE": "",
                },
                clear=False,
            ):
                ITEM.configure_equipment_ownership(
                    work,
                    item_active=False,
                )
            _version, entries = ITEM.read_objects_from_path(
                work / "merged.w3a",
                "w3a",
            )

        by_id = {
            new.replace("\0", ""): {
                mod[0]: ITEM.decode_value(mod[4])
                for mod in mods
            }
            for _table, _old, new, mods in entries
        }
        self.assertEqual(by_id["A100"]["ahky"], "Q")
        self.assertEqual(by_id["A105"]["ahky"], "R")
        self.assertEqual(by_id["A105"]["arhk"], "R")
        self.assertEqual(by_id["A113"]["ahky"], "")


if __name__ == "__main__":
    unittest.main()
