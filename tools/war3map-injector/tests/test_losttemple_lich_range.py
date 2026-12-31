from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_alas_jass_map as MAP  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
from doctor.data import objects as OBJ  # noqa: E402


class LostTempleLichRangeTests(unittest.TestCase):
    def test_agility_charge_copy_replaces_warglaive_description(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            object_dir = Path(temp)
            path = object_dir / "merged.w3a"
            path.write_bytes(OBJ.write_objects_bytes(
                3,
                [(
                    1,
                    "ANcl",
                    "A113",
                    (
                        ITEM.ability_mod(
                            "aub1",
                            3,
                            ITEM.WARGLAIVE_CHARGE_DESCRIPTION,
                            level=1,
                        ),
                        ITEM.ability_mod("acdn", 2, 16.0),
                    ),
                )],
                True,
            ))

            ITEM.patch_losttemple_agility_charge_description(object_dir)

            _version, entries = ITEM.read_objects_from_path(path, "w3a")
        fields = {
            (mod[0], mod[2]): mod[4]
            for mod in entries[0][3]
        }
        self.assertEqual(
            fields[("aub1", 1)],
            ITEM.LOST_TEMPLE_AGILITY_CHARGE_DESCRIPTION.encode("utf-8"),
        )
        self.assertEqual(fields[("acdn", 0)], 16.0)
        self.assertNotIn(
            "攻击力+15",
            ITEM.LOST_TEMPLE_AGILITY_CHARGE_DESCRIPTION,
        )
        self.assertNotIn(
            "完整战刃",
            ITEM.LOST_TEMPLE_AGILITY_CHARGE_DESCRIPTION,
        )
        self.assertNotIn(
            "天赋版",
            ITEM.LOST_TEMPLE_AGILITY_CHARGE_DESCRIPTION,
        )

    def test_patch_adds_original_ulic_attack_range_override(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            object_dir = Path(temp)
            path = object_dir / "merged.w3u"
            path.write_bytes(OBJ.write_objects_bytes(3, [], False))

            ITEM.patch_losttemple_lich_attack_range(object_dir)

            version, entries = ITEM.read_objects_from_path(path, "w3u")
        self.assertEqual(version, 3)
        self.assertEqual(len(entries), 1)
        table, old, new, mods = entries[0]
        self.assertEqual(table, 0)
        self.assertEqual(old, "Ulic")
        self.assertEqual(new, "\0\0\0\0")
        attack_range = [mod for mod in mods if mod[0] == "ua1r"]
        self.assertEqual(len(attack_range), 1)
        self.assertEqual(attack_range[0][1], 0)
        self.assertEqual(attack_range[0][4], 1200)

    def test_patch_preserves_existing_ulic_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            object_dir = Path(temp)
            path = object_dir / "merged.w3u"
            path.write_bytes(OBJ.write_objects_bytes(
                3,
                [(
                    1,
                    "Ulic",
                    "Ulic",
                    (
                        ITEM.ability_mod("unam", 3, "Lich"),
                        ITEM.ability_mod("ua1r", 2, 900.0),
                        ITEM.ability_mod("ua1c", 2, 1.7),
                    ),
                )],
                False,
            ))

            ITEM.patch_losttemple_lich_attack_range(object_dir)

            _version, entries = ITEM.read_objects_from_path(path, "w3u")
        fields = {
            (mod[0], mod[1]): mod[4]
            for mod in entries[0][3]
        }
        self.assertEqual(fields[("unam", 3)], b"Lich")
        self.assertAlmostEqual(fields[("ua1c", 2)], 1.7)
        self.assertEqual(fields[("ua1r", 0)], 1200)
        self.assertEqual(
            len([mod for mod in entries[0][3] if mod[0] == "ua1r"]),
            1,
        )

    def test_lua_patch_is_losttemple_only(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            object_dir = Path(temp)
            merged = {}
            with mock.patch.object(
                MAP.SYNTHESIS,
                "is_lost_temple_source",
                return_value=False,
            ), mock.patch.object(
                MAP.ITEM,
                "patch_losttemple_lich_attack_range",
            ) as patch_range:
                MAP.patch_lua_lich_range(
                    Path("AnotherMap.w3x"),
                    object_dir,
                    merged,
                )

        patch_range.assert_not_called()
        self.assertEqual(merged, {})

    def test_lua_patch_updates_merged_unit_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            object_dir = Path(temp)
            merged_w3u = object_dir / "merged.w3u"
            merged_w3u.write_bytes(b"before")
            merged = {"war3map.w3u": b"before"}

            def fake_patch(path: Path) -> None:
                self.assertEqual(path, object_dir)
                merged_w3u.write_bytes(b"after")

            with mock.patch.object(
                MAP.SYNTHESIS,
                "is_lost_temple_source",
                return_value=True,
            ), mock.patch.object(
                MAP.ITEM,
                "patch_losttemple_lich_attack_range",
                side_effect=fake_patch,
            ):
                MAP.patch_lua_lich_range(
                    Path("(4)LostTemple_LV.w3x"),
                    object_dir,
                    merged,
                )

        self.assertEqual(merged, {"war3map.w3u": b"after"})


if __name__ == "__main__":
    unittest.main()
