from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import generated_ids as GENERATED  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


class GeneratedIdTests(unittest.TestCase):
    def test_allocator_uses_a_free_same_type_prefix(self) -> None:
        mapping = GENERATED.allocate_ids(
            {"A105", "I103"},
            {"A105", "I103", "AFFF", "IFFE"},
        )

        self.assertEqual(len(mapping), 2)
        self.assertTrue(mapping["A105"].startswith("A"))
        self.assertTrue(mapping["I103"].startswith("I"))
        self.assertEqual(len(mapping["A105"]), 4)
        self.assertEqual(len(mapping["I103"]), 4)
        self.assertNotIn(mapping["A105"], {"A105", "AFFF"})
        self.assertNotIn(mapping["I103"], {"I103", "IFFE"})

    def test_script_remap_preserves_embedded_names(self) -> None:
        text = (
            "set id = 'A105'\n"
            'set lua = FourCC("A105")\n'
            'set name = "X-A105-Y"\n'
        )

        updated = GENERATED.remap_script_text(
            text,
            {"A105": "AFFE"},
        )

        self.assertIn("'AFFE'", updated)
        self.assertIn('FourCC("AFFE")', updated)
        self.assertIn('"X-A105-Y"', updated)

    def test_prepare_mapping_combines_occupied_ids_and_generator_map(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            generated = root / "generated.w3a"
            generated.write_bytes(
                DOBJ.write_objects_bytes(
                    2,
                    [
                        (
                            0,
                            "ANcl",
                            ident,
                            [],
                        )
                        for ident in ("A105", "A113", "A182")
                    ],
                    True,
                )
            )

            mapping = GENERATED.prepare_mapping(
                {"A105", "A113", "AFFF"},
                [generated],
                {"A182": "AF00"},
            )

        self.assertEqual(mapping["A182"], "AF00")
        self.assertNotIn(mapping["A105"], {"A105", "A113", "AF00", "AFFF"})
        self.assertNotIn(mapping["A113"], {"A105", "A113", "AF00", "AFFF"})
        self.assertTrue(
            all(value.startswith("A") and len(value) == 4
                for value in mapping.values())
        )

    def test_script_bytes_remap_preserves_non_text_bytes(self) -> None:
        data = b"\xff set id = 'A105'\x00"

        updated = GENERATED.remap_script_bytes(data, {"A105": "AF00"})

        self.assertEqual(updated, b"\xff set id = 'AF00'\x00")

    def test_object_remap_updates_id_and_ability_lists(self) -> None:
        data = DOBJ.write_objects_bytes(
            2,
            [
                (
                    0,
                    "ANcl",
                    "A105",
                    [
                        (
                            "opp1",
                            3,
                            0,
                            0,
                            b"A114",
                            b"\0\0\0\0",
                        ),
                    ],
                )
            ],
            True,
        )

        updated, changed = GENERATED.remap_object_bytes(
            data,
            "w3a",
            {"A105": "AFFE", "A114": "AFFD"},
        )

        self.assertTrue(changed)
        _version, entries, _consumed = DOBJ.read_objects_bytes(
            updated,
            True,
            fname="remapped.w3a",
            with_end=True,
        )
        self.assertEqual(entries[0][2], "AFFE")
        self.assertEqual(entries[0][3][0][4], b"AFFD")


if __name__ == "__main__":
    unittest.main()
