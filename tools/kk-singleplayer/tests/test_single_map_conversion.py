# -*- coding: utf-8 -*-
from __future__ import annotations

import io
import json
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path[:0] = [str(INJECTOR), str(DOCTOR)]

import campaign_singleplayer as CONVERTER  # noqa: E402
from doctor.data import campaign_info, w3i  # noqa: E402
from doctor.mpq import mpq_rebuild  # noqa: E402


def _minimal_map_info(
    *,
    name: bytes = b"Melee Test",
    author: bytes = b"Blizzard",
) -> bytes:
    return w3i.write(
        {
            "version": 25,
            "saves": 0,
            "editor_version": 6059,
            "name": name,
            "author": author,
            "description": b"",
            "players_recommended": b"",
            "camera_bounds": [-1.0] * 8,
            "camera_complements": [0, 0, 0, 0],
            "width": 64,
            "height": 64,
            "flags": 0,
            "tileset": b"Z",
            "loading_bg": 0,
            "loading_model": b"",
            "loading_text": b"",
            "loading_title": b"",
            "loading_subtitle": b"",
            "game_data_set": 0,
            "prologue_model": b"",
            "prologue_text": b"",
            "prologue_title": b"",
            "prologue_subtitle": b"",
            "fog_type": 0,
            "fog_start": 0.0,
            "fog_end": 0.0,
            "fog_density": 0.0,
            "fog_color": b"\0\0\0\0",
            "weather": b"\0\0\0\0",
            "sound_env": b"",
            "light_env": b"\0",
            "water_tint": b"\xff\xff\xff\xff",
            "player_hud": False,
            "players": [],
            "forces": [],
            "upgrades": [],
            "techs": [],
            "random_unit_groups": [],
            "random_item_tables": [],
        }
    )


def _write_minimal_map(path: Path) -> None:
    script = (
        b"function main takes nothing returns nothing\n"
        b"endfunction\n// "
        + b"x" * 2400
    )
    mpq_rebuild.write_mpq(
        str(path),
        {
            "war3map.w3i": _minimal_map_info(),
            "war3map.j": script,
        },
        listfile=True,
    )


def _write_minimal_campaign(path: Path, chapter_path: Path) -> None:
    campaign = {
        "version": 3,
        "campaign_version": 1,
        "editor_version": 6059,
        "name": b"Mini Campaign",
        "difficulty": b"",
        "author": b"Tester",
        "description": b"",
        "flags": 0,
        "background_number": 0,
        "background_path": b"",
        "minimap_path": b"",
        "ambient_sound_number": 0,
        "ambient_sound_path": b"",
        "fog": [0, 0.0, 0.0, 0.0, b"\0" * 4],
        "race": 0,
        "fog_v3": [0.0] * 5 + [0],
        "background_version": 0,
        "buttons": [
            {
                "visible": 1,
                "chapter": b"One",
                "title": b"One",
                "map": b"One.w3m",
            }
        ],
        "maps": [],
    }
    mpq_path = path.with_suffix(".mpq")
    mpq_rebuild.write_mpq(
        str(mpq_path),
        {
            "war3campaign.w3f": campaign_info.write(campaign),
            "One.w3m": chapter_path.read_bytes(),
        },
        listfile=True,
    )
    header = b"HM3W" + struct.pack("<I", 0) + b"Mini Campaign\0"
    path.write_bytes(
        header
        + b"\0" * (512 - len(header))
        + mpq_path.read_bytes()
    )
    mpq_path.unlink()


class SingleMapConversionTest(unittest.TestCase):
    def test_map_identity_reads_w3i_title_and_author(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kk-map-identity-") as directory:
            path = Path(directory) / "Melee.w3m"
            mpq_rebuild.write_mpq(
                str(path),
                {
                    "war3map.w3i": _minimal_map_info(
                        name=b"TRIGSTR_001",
                        author=b"TRIGSTR_002",
                    ),
                    "war3map.wts": (
                        b"STRING 1\r\n{\r\nLost Temple LV\r\n}\r\n"
                        b"STRING 2\r\n{\r\nBlizzard\r\n}\r\n"
                    ),
                },
                listfile=True,
            )

            identity = CONVERTER.map_identity(path)

        self.assertEqual(identity.kind, "map")
        self.assertEqual(identity.title, "Lost Temple LV")
        self.assertEqual(identity.author, "Blizzard")
        self.assertEqual(identity.chapters, ["Melee.w3m"])

    def test_map_output_preserves_source_extension(self) -> None:
        self.assertEqual(
            CONVERTER.map_output_name(
                "Lost Temple",
                CONVERTER.TARGET_SOURCE,
                False,
                Path("LostTemple.W3M"),
            ),
            "alas Lost Temple.w3m",
        )
        self.assertEqual(
            CONVERTER.map_output_name(
                "Custom Map",
                CONVERTER.TARGET_SOURCE,
                False,
                Path("custom.w3x"),
            ),
            "alas Custom Map.w3x",
        )

    def test_unknown_standalone_map_keeps_mall_keys_closed(self) -> None:
        _repair, mall, default_true = CONVERTER.select_map_profiles(
            "0" * 64,
            clean_rederive=False,
        )

        self.assertIsNone(mall)
        self.assertFalse(default_true)

    def test_inspect_json_dispatches_standalone_map(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kk-map-inspect-") as directory:
            source = Path(directory) / "Melee.w3x"
            _write_minimal_map(source)
            output = io.StringIO()
            with redirect_stdout(output):
                code = CONVERTER.main(
                    [
                        str(source),
                        "--inspect-json",
                        "--no-hash",
                    ]
                )

        self.assertEqual(code, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["kind"], "map")
        self.assertEqual(payload["title"], "Melee Test")
        self.assertEqual(payload["chapter_count"], 1)

    def test_build_map_publishes_repaired_standalone_map(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kk-map-build-") as directory:
            root = Path(directory)
            source = root / "Melee.w3m"
            _write_minimal_map(source)

            result = CONVERTER.build_map(
                source,
                root / "work",
                root / "out",
                extract_only=False,
                overwrite=False,
                doctor_checks=False,
                storm_checks=False,
                add_disabled_icons=False,
                target=CONVERTER.TARGET_SOURCE,
                clean_rederive=False,
                add_widescreen_loading_art=False,
                fix_reforged_portraits=False,
            )

            self.assertTrue(result.ok, result.error)
            assert result.output is not None
            self.assertEqual(result.output.name, "alas Melee Test.w3m")
            archive = CONVERTER.W.MPQArchive(str(result.output))
            try:
                info = CONVERTER.W3I.parse(
                    archive.read_file("war3map.w3i") or b""
                )
                self.assertEqual(info["name"], b"alas Melee Test")
                self.assertIsNone(archive.read_file("war3campaign.w3f"))
            finally:
                archive.close()

    def test_shared_pipeline_keeps_campaign_output_working(self) -> None:
        with tempfile.TemporaryDirectory(prefix="kk-campaign-build-") as directory:
            root = Path(directory)
            chapter = root / "One.w3m"
            _write_minimal_map(chapter)
            source = root / "Campaign.w3n"
            _write_minimal_campaign(source, chapter)

            result = CONVERTER.build_campaign(
                source,
                root / "work",
                root / "out",
                extract_only=False,
                overwrite=False,
                doctor_checks=False,
                storm_checks=False,
                add_disabled_icons=False,
                chapter_filter=None,
                limit=0,
                target=CONVERTER.TARGET_SOURCE,
                clean_rederive=False,
                add_widescreen_loading_art=False,
                fix_reforged_portraits=False,
            )

            self.assertTrue(result.ok, result.error)
            assert result.output is not None
            self.assertEqual(result.output.name, "alas Mini Campaign.w3n")
            self.assertEqual(result.chapters[0]["chapter"], "One.w3m")


if __name__ == "__main__":
    unittest.main()
