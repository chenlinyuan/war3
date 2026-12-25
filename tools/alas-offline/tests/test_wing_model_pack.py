from __future__ import annotations

import importlib
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
ASSET_DIR = ROOT / "maps" / "_wing_src"
PACK_DIR = ROOT / "resources" / "models" / "Wing Attachments Pack Rip"

sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import objparse  # noqa: E402
import port_wings  # noqa: E402
from doctor.models.mdxtex import mdx_textures  # noqa: E402


SERAPH_FILES = (
    "Wings (6).mdx",
    "Wings (6)_1.blp",
    "Wings (6)_2.blp",
    "Wings (6)_3.blp",
    "Wings (6)_4.blp",
    "Wings (6)_5.blp",
    "Wings (6)_6.blp",
    "Wings (6)_7.blp",
)
DEMON_FILES = (
    "Wings (12).mdx",
    "Wings (12).blp",
)


def _mdx_version(data: bytes) -> int | None:
    if data[:4] != b"MDLX":
        return None
    position = 4
    while position + 8 <= len(data):
        tag = data[position:position + 4]
        size = struct.unpack_from("<I", data, position + 4)[0]
        body = position + 8
        if tag == b"VERS" and size >= 4:
            return struct.unpack_from("<I", data, body)[0]
        position = body + size
    return None


class WingModelPackTests(unittest.TestCase):
    def test_full_pack_is_stored_under_workspace_resources(self) -> None:
        self.assertTrue((PACK_DIR / "readme.html").is_file())
        self.assertTrue((PACK_DIR / "Wing 15" / "Wings (15).mdx").is_file())
        self.assertTrue((PACK_DIR / "Wing 12" / "Wings (12).mdx").is_file())
        self.assertEqual(
            len([path for path in PACK_DIR.rglob("*") if path.is_file()]),
            65,
        )

    def test_default_and_offline_config_use_requested_wings(self) -> None:
        for config_name in (
            "wings_config",
            "wings_config_offline_template",
        ):
            config = importlib.import_module(config_name)
            wings = {wing["key"]: wing for wing in config.WINGS}
            self.assertEqual(wings["seraph"]["model"], "Wings (6).mdx")
            self.assertEqual(wings["demon"]["model"], "Wings (12).mdx")

    def test_selected_model_dependencies_are_build_assets(self) -> None:
        expected = SERAPH_FILES + DEMON_FILES
        for filename in expected:
            self.assertTrue(
                (ASSET_DIR / filename).is_file(),
                f"missing wing build asset: {filename}",
            )
            self.assertIn(
                (filename, filename),
                port_wings.WING_MODELS,
            )
        self.assertNotIn(
            ("Wings (15).mdx", "Wings (15).mdx"),
            port_wings.WING_MODELS,
        )

    def test_selected_models_are_classic_v800_with_all_textures(self) -> None:
        for filename in ("Wings (6).mdx", "Wings (12).mdx"):
            data = (ASSET_DIR / filename).read_bytes()
            self.assertEqual(_mdx_version(data), 800)
            textures = mdx_textures(data)
            self.assertTrue(textures)
            for texture in textures:
                self.assertTrue(
                    (ASSET_DIR / texture.replace("\\", "/")).is_file(),
                    f"{filename}: missing texture {texture}",
                )

    def test_wing_generator_emits_requested_model_paths(self) -> None:
        config_name = "wings_config_offline_template"
        config = importlib.import_module(config_name)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "wing.w3a"
            env = os.environ.copy()
            env["WINGS_CONFIG"] = config_name
            subprocess.run(
                [
                    sys.executable,
                    str(INJECTOR / "gen_wing.py"),
                    str(output),
                ],
                check=True,
                capture_output=True,
                env=env,
            )
            _version, _original, entries = objparse.read_file(str(output))
        abilities = {
            entry["new"]: {
                mod[0]: mod[4]
                for mod in entry["mods"]
            }
            for entry in entries
        }
        for key, expected in (
            ("seraph", "Wings (6).mdx"),
            ("demon", "Wings (12).mdx"),
        ):
            ability_id = config.wing_by_key(key)["model_abil"]
            self.assertEqual(abilities[ability_id]["atat"], expected)


if __name__ == "__main__":
    unittest.main()
