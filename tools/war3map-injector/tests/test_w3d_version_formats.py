from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path[:0] = [str(INJECTOR), str(DOCTOR)]

import campaign_singleplayer as CAMPAIGN  # noqa: E402
import merge_w3obj as MERGE  # noqa: E402
import universal_talents as TALENTS  # noqa: E402
from doctor.data import objects as OBJECTS  # noqa: E402


def _entry(new_id: str, field: str, value: int) -> tuple:
    return (
        1,
        "APct",
        new_id,
        [
            [field, 0, 0, 0, value],
            ["dmis", 2, 0, 0, 1.0],
        ],
    )


class W3DVersionFormatTests(unittest.TestCase):
    def test_version_one_w3d_is_read_without_level_columns(self) -> None:
        data = OBJECTS.write_objects_bytes(
            1,
            [_entry("APct", "LPrs", 1)],
            False,
        )
        version, entries, consumed = OBJECTS.read_objects_bytes(
            data,
            True,
            fname="war3map.w3d",
            with_end=True,
        )
        self.assertEqual(version, 1)
        self.assertEqual(consumed, len(data))
        self.assertEqual(entries[0][2], "APct")
        self.assertEqual(entries[0][3][0][0], "LPrs")

    def test_version_two_w3d_is_read_with_level_columns(self) -> None:
        data = OBJECTS.write_objects_bytes(
            2,
            [_entry("APct", "LPrs", 1)],
            True,
        )
        version, entries, consumed = OBJECTS.read_objects_bytes(
            data,
            False,
            fname="war3map.w3d",
            with_end=True,
        )
        self.assertEqual(version, 2)
        self.assertEqual(consumed, len(data))
        self.assertEqual(entries[0][3][0][0], "LPrs")
        self.assertEqual(entries[0][3][0][2], 0)

    def test_campaign_object_id_scan_accepts_v1_doodad_data(self) -> None:
        data = OBJECTS.write_objects_bytes(
            1,
            [_entry("APct", "LPrs", 1)],
            False,
        )

        class Archive:
            def read_file(self, name: str) -> bytes:
                if name == "war3campaign.w3d":
                    return data
                return b""

        found = TALENTS._object_ids(
            Archive(),
            campaign_prefix=True,
            include_ability_buff_refs=True,
        )
        self.assertIn("APct", found)

    def test_merge_upgrades_mixed_w3d_entries_to_level_format(self) -> None:
        old_data = OBJECTS.write_objects_bytes(
            1,
            [_entry("APct", "LPrs", 1)],
            False,
        )
        new_entry = (
            1,
            "APct",
            "D001",
            [["dmas", 2, 0, 0, 12.5]],
        )
        new_data = OBJECTS.write_objects_bytes(
            2,
            [new_entry],
            True,
        )
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            old_path = temp / "old.w3d"
            new_path = temp / "new.w3d"
            out_path = temp / "merged.w3d"
            old_path.write_bytes(old_data)
            new_path.write_bytes(new_data)
            MERGE.merge_files(
                str(out_path),
                [str(old_path), str(new_path)],
            )
            merged = out_path.read_bytes()
        version, entries, consumed = OBJECTS.read_objects_bytes(
            merged,
            None,
            fname="merged.w3d",
            with_end=True,
        )
        self.assertEqual(version, 2)
        self.assertEqual(consumed, len(merged))
        self.assertEqual(
            {entry[2] for entry in entries},
            {"APct", "D001"},
        )

    def test_merge_keeps_v1_w3d_in_v1_format(self) -> None:
        first = OBJECTS.write_objects_bytes(
            1,
            [_entry("APct", "LPrs", 1)],
            False,
        )
        second = OBJECTS.write_objects_bytes(
            1,
            [(
                1,
                "APct",
                "D001",
                [["dmas", 2, 0, 0, 7.0]],
            )],
            False,
        )
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            first_path = temp / "first.w3d"
            second_path = temp / "second.w3d"
            out_path = temp / "merged.w3d"
            first_path.write_bytes(first)
            second_path.write_bytes(second)
            MERGE.merge_files(
                str(out_path),
                [str(first_path), str(second_path)],
            )
            merged = out_path.read_bytes()
        version, entries, consumed = OBJECTS.read_objects_bytes(
            merged,
            None,
            fname="merged.w3d",
            with_end=True,
        )
        self.assertEqual(version, 1)
        self.assertEqual(consumed, len(merged))
        self.assertEqual(
            {entry[2] for entry in entries},
            {"APct", "D001"},
        )

    def test_scoped_campaign_merge_accepts_v1_and_v2_w3d(self) -> None:
        campaign_data = OBJECTS.write_objects_bytes(
            1,
            [_entry("APct", "LPrs", 1)],
            False,
        )
        chapter_data = OBJECTS.write_objects_bytes(
            2,
            [(
                1,
                "APct",
                "D001",
                [["dmas", 2, 0, 0, 7.0]],
            )],
            True,
        )
        output, original_count, custom_count = (
            CAMPAIGN.combine_scoped_campaign_objects(
                chapter_data,
                campaign_data,
                "w3d",
            )
        )
        self.assertEqual(original_count, 0)
        self.assertEqual(custom_count, 2)
        version, entries, consumed = OBJECTS.read_objects_bytes(
            output,
            None,
            fname="combined.w3d",
            with_end=True,
        )
        self.assertEqual(version, 2)
        self.assertEqual(consumed, len(output))
        self.assertEqual(
            {entry[2] for entry in entries},
            {"APct", "D001"},
        )


if __name__ == "__main__":
    unittest.main()
