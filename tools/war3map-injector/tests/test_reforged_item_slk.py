from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INJECTOR))

import mpq_patch as MP  # noqa: E402
import reforged_ability_slk as SYLK  # noqa: E402
import reforged_item_slk as ITEM_SLK  # noqa: E402
import war3mpq as W  # noqa: E402


def sylk_bytes(
    columns: tuple[str, ...],
    rows: list[tuple[str | None, dict[str, str]]],
) -> bytes:
    parsed_rows = []
    for ident, cells in rows:
        parsed_rows.append(
            SYLK.SylkRow(
                ident=ident,
                id_raw=('"' + ident + '"') if ident else None,
                cells={
                    column.casefold(): value
                    for column, value in cells.items()
                },
            )
        )
    return SYLK.write_sylk(
        SYLK.SylkTable(
            columns=columns,
            rows=tuple(parsed_rows),
        )
    )


def build_archive(path: Path, internal: str, payload: bytes) -> None:
    header_size = 32
    archive = bytearray(header_size)
    archive.extend(b"\0" * ((-len(archive)) % 512))
    offset = len(archive)
    archive.extend(payload)
    archive.extend(b"\0" * ((-len(archive)) % 512))
    block_pos = len(archive)
    archive.extend(
        W._encrypt(
            struct.pack(
                "<IIII",
                offset,
                len(payload),
                len(payload),
                W.MPQ_FILE_EXISTS,
            ),
            W._hash_string("(block table)", W.MPQ_HASH_FILE_KEY),
        )
    )
    archive.extend(b"\0" * ((-len(archive)) % 512))
    hash_pos = len(archive)
    hash_table = [(W.MPQ_HASH_ENTRY_EMPTY,) * 4] * 2
    hash_index = (
        W._hash_string(internal, W.MPQ_HASH_TABLE_OFFSET) % 2
    )
    hash_table[hash_index] = (
        W._hash_string(internal, W.MPQ_HASH_NAME_A),
        W._hash_string(internal, W.MPQ_HASH_NAME_B),
        0,
        0,
    )
    archive.extend(
        W._encrypt(
            b"".join(
                struct.pack("<IIII", *entry)
                for entry in hash_table
            ),
            W._hash_string("(hash table)", W.MPQ_HASH_FILE_KEY),
        )
    )
    archive[:header_size] = struct.pack(
        "<4sIIHHIIII",
        b"MPQ\x1a",
        header_size,
        len(archive),
        0,
        3,
        hash_pos,
        block_pos,
        2,
        1,
    )
    path.write_bytes(archive)


class ReforgedItemSlkTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base_slk = sylk_bytes(
            (
                "itemID",
                "class",
                "abilList",
                "equipment",
                "invulnerable",
            ),
            [
                (
                    "gcel",
                    {
                        "class": '"Permanent"',
                        "abilList": '"AIsx"',
                        "equipment": '"None"',
                        "invulnerable": "0",
                    },
                ),
                (
                    "ebac",
                    {
                        "class": '"Campaign"',
                        "abilList": '"AIni"',
                        "equipment": '"None"',
                        "invulnerable": "0",
                    },
                ),
                (
                    "ttal",
                    {
                        "class": '"PowerUp"',
                        "abilList": '"ATap"',
                        "equipment": '"None"',
                        "invulnerable": "1",
                    },
                ),
            ],
        )
        self.map_slk = sylk_bytes(
            ("itemID", "class", "abilList", "file"),
            [
                (
                    "I000",
                    {
                        "class": '"Permanent"',
                        "abilList": '"A0TK"',
                        "file": '"Objects\\item.mdl"',
                    },
                )
            ],
        )

    def test_merge_restores_native_rows_and_preserves_map_only_rows(
        self,
    ) -> None:
        merged, stats = ITEM_SLK.merge_required_item_rows(
            self.map_slk,
            self.base_slk,
        )
        table = SYLK.parse_sylk(merged)
        rows = {
            row.ident: row
            for row in table.rows
            if row.ident is not None
        }

        self.assertEqual(
            set(stats["added_rows"]),
            set(ITEM_SLK.REQUIRED_ITEM_IDS),
        )
        self.assertEqual(stats["map_only_rows"], 1)
        self.assertEqual(stats["base_rows_added"], 3)
        self.assertTrue(
            set(ITEM_SLK.REQUIRED_ITEM_IDS).issubset(rows)
        )
        self.assertIn("I000", rows)
        self.assertEqual(
            rows["I000"].cells["file"],
            '"Objects\\item.mdl"',
        )
        self.assertEqual(
            rows["I000"].cells["equipment"],
            '"None"',
        )
        self.assertIn("equipment", table.columns)
        self.assertIn("file", table.columns)

    def test_merge_is_noop_once_required_rows_are_present(self) -> None:
        merged, _stats = ITEM_SLK.merge_required_item_rows(
            self.map_slk,
            self.base_slk,
        )
        second, stats = ITEM_SLK.merge_required_item_rows(
            merged,
            self.base_slk,
        )

        self.assertIs(second, merged)
        self.assertEqual(stats["missing_before"], ())
        self.assertEqual(stats["added_rows"], ())

    def test_archive_patch_round_trips_into_full_hash_layout(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.w3x"
            output = root / "output.w3x"
            build_archive(
                source,
                ITEM_SLK.INTERNAL_NAME,
                self.map_slk,
            )
            patch = ITEM_SLK.prepare_archive_patch(
                source,
                root / "staging",
                base_slk=self.base_slk,
            )

            self.assertIsNotNone(patch)
            assert patch is not None
            MP.patch(
                str(source),
                [(
                    patch.internal_name,
                    patch.local_path.read_bytes(),
                )],
                str(output),
                backup=False,
                compact=False,
            )
            ITEM_SLK.verify_archive(output)

            table = SYLK.parse_sylk(
                ITEM_SLK.read_archive_slk(output) or b""
            )
            ids = {
                row.ident
                for row in table.rows
                if row.ident is not None
            }
            self.assertTrue(
                set(ITEM_SLK.REQUIRED_ITEM_IDS).issubset(ids)
            )
            self.assertIn("I000", ids)

    def test_single_map_builder_applies_and_verifies_item_patch(
        self,
    ) -> None:
        source = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")

        self.assertGreaterEqual(
            source.count("prepare_item_slk_patch(source, work)"),
            2,
        )
        self.assertIn(
            "extra_files[item_slk_patch.internal_name]",
            source,
        )
        self.assertIn(
            "include_casc_for_embedded=item_slk_patch is not None",
            source,
        )
        self.assertIn(
            "ITEM_SLK.verify_archive(output)",
            source,
        )


if __name__ == "__main__":
    unittest.main()
