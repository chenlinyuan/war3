from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
sys.path.insert(0, str(INJECTOR))

import objparse  # noqa: E402


def function_body(path: Path, name: str) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.search(
        rf"(?ms)^function\s+{re.escape(name)}\s+takes.*?^endfunction\s*$",
        text,
    )
    if match is None:
        raise AssertionError(f"{name} not found in {path}")
    return match.group(0)


def entry_fields(entry: dict[str, object]) -> dict[str, object]:
    return {mod[0]: mod[4] for mod in entry["mods"]}  # type: ignore[index]


class DemonWingNativeAvatarTests(unittest.TestCase):
    def test_w024_uses_native_avatar_and_bhav_buff(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            ability_path = work / "wing.w3a"
            item_path = work / "wing.w3t"
            buff_path = work / "wing.w3h"
            env = os.environ.copy()
            env["WINGS_CONFIG"] = "wings_config_offline_template"

            subprocess.run(
                [
                    sys.executable,
                    str(INJECTOR / "gen_wing.py"),
                    str(ability_path),
                ],
                check=True,
                capture_output=True,
                env=env,
            )
            subprocess.run(
                [
                    sys.executable,
                    str(INJECTOR / "gen_wing_item.py"),
                    str(item_path),
                ],
                check=True,
                capture_output=True,
                env=env,
            )
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    (
                        "import sys; "
                        f"sys.path.insert(0, {str(INJECTOR)!r}); "
                        "import gen_w3h; "
                        "gen_w3h.build_project_buffs(sys.argv[1])"
                    ),
                    str(buff_path),
                ],
                check=True,
                capture_output=True,
                env=env,
            )

            _version, _orig, abilities = objparse.read_file(
                str(ability_path)
            )
            avatar = next(
                entry for entry in abilities if entry["new"] == "W024"
            )
            self.assertEqual(avatar["old"], "AHav")
            fields = entry_fields(avatar)
            self.assertEqual(fields["abuf"], "BHav")
            self.assertEqual(fields["adur"], 45.0)
            self.assertEqual(fields["ahdu"], 45.0)
            self.assertEqual(fields["acdn"], 150.0)
            self.assertEqual(fields["amcs"], 100)
            for field in ("Hav1", "Hav2", "Hav3", "Hav4"):
                self.assertEqual(fields[field], 0.0)
            for field in ("Ncl1", "Ncl2", "Ncl6", "aord", "aani"):
                self.assertNotIn(field, fields)

            _version, _orig, items = objparse.read_file(str(item_path))
            demon = next(
                entry for entry in items if entry["new"] == "I102"
            )
            self.assertIn(
                "W021",
                str(entry_fields(demon)["iabi"]),
            )

            _version, _orig, buffs = objparse.read_file(str(buff_path))
            self.assertFalse(
                any(entry["new"] == "B64C" for entry in buffs)
            )

    def test_avatar_runtime_uses_native_buff_without_manual_scale_or_amim(
        self,
    ) -> None:
        script_path = ROOT / "scripts" / "wings" / "f.j"
        globals_text = (
            ROOT / "scripts" / "wings" / "g.j"
        ).read_text(encoding="utf-8")
        cast = function_body(script_path, "WG_OnAvatarSimple")
        expiry = function_body(
            script_path,
            "WG_AvatarSimpleExpires",
        )
        apply_simple = function_body(
            script_path,
            "WG_AvatarApplySimple",
        )
        restore = function_body(script_path, "WG_AvatarRestore")
        native_expiry = function_body(
            script_path,
            "WG_AvatarNativeExpires",
        )

        self.assertIn("GetUnitAbilityLevel(u, WG_AVATAR_BUFF)", expiry)
        self.assertIn("call WG_AvatarApplySimple(u, key)", expiry)
        self.assertIn(
            "TimerStart(t, 0.25, false, "
            "function WG_AvatarSimpleExpires)",
            expiry,
        )
        self.assertIn(
            "TimerStart(t, 0.10, false, "
            "function WG_AvatarSimpleExpires)",
            cast,
        )
        self.assertIn("call WG_AvatarApplySimple(u, key)", cast)
        for body in (cast, expiry):
            self.assertNotIn("SetUnitScale", body)
            self.assertNotIn("WG_AVATAR_MODEL_SCALE_MULT", body)
            self.assertNotIn("WG_AVATAR_MAGIC_IMMUNITY", body)
            self.assertNotIn("Amim", body)
        for body in (
            cast,
            expiry,
            apply_simple,
            restore,
            native_expiry,
        ):
            self.assertNotIn(
                "WG_AVATAR_WING_MODEL_ABILITY",
                body,
            )

        self.assertIn("integer WG_AVATAR_BUFF = 'BHav'", globals_text)
        self.assertNotIn("WG_AVATAR_MAGIC_IMMUNITY", globals_text)
        self.assertNotIn("WG_AVATAR_MODEL_SCALE_MULT", globals_text)
        self.assertNotIn(
            "WG_AVATAR_WING_MODEL_ABILITY",
            globals_text,
        )
        script_text = script_path.read_text(encoding="utf-8")
        self.assertNotIn(
            "WG_AVATAR_WING_MODEL_ABILITY",
            script_text,
        )
        for marker in (
            "GetUnitAbilityLevel(u, WG_AVATAR_BUFF)",
        ):
            self.assertIn(marker, script_text)
        for marker in (
            "WG_AVATAR_LOG",
            "WG_AvatarLog",
            "ALAS-AvatarLog",
            "天神下凡：原生体型",
        ):
            self.assertNotIn(marker, globals_text)
            self.assertNotIn(marker, script_text)


if __name__ == "__main__":
    unittest.main()
