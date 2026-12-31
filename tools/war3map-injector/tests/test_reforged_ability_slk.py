from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INJECTOR))

import mpq_patch as MP  # noqa: E402
import reforged_ability_slk as ABILITY_SLK  # noqa: E402
import war3mpq as W  # noqa: E402


def raw_sylk(columns: tuple[str, ...], rows: list[tuple[str | None, ...]]) -> bytes:
    lines = [
        "ID;PWXL;N;E",
        "B;X%d;Y1;D0" % len(columns),
    ]
    for x, column in enumerate(columns, 1):
        if x == 1:
            lines.append('C;X1;Y1;K"%s"' % column)
        else:
            lines.append('C;X%d;K"%s"' % (x, column))
    next_y = 2
    for row in rows:
        written = False
        for x, raw in enumerate(row, 1):
            if raw is None:
                continue
            if written:
                lines.append("C;X%d;K%s" % (x, raw))
            else:
                lines.append("C;Y%d;X%d;K%s" % (next_y, x, raw))
                written = True
        if written:
            next_y += 1
    lines[1] = "B;X%d;Y%d;D0" % (len(columns), next_y - 1)
    lines.append("E")
    return ("\r\n".join(lines) + "\r\n").encode("utf-8")


def build_archive(path: Path, internal: str, payload: bytes) -> None:
    header_size = 32
    archive = bytearray(b"\0" * header_size)
    archive.extend(b"\0" * ((-len(archive)) % 512))
    offset = len(archive)
    archive.extend(payload)
    archive.extend(b"\0" * ((-len(archive)) % 512))
    block_pos = len(archive)
    block = struct.pack(
        "<IIII",
        offset,
        len(payload),
        len(payload),
        W.MPQ_FILE_EXISTS,
    )
    archive.extend(
        W._encrypt(
            block,
            W._hash_string(
                "(block table)",
                W.MPQ_HASH_FILE_KEY,
            ),
        )
    )
    if len(archive) % 512:
        archive.extend(b"\0" * (512 - len(archive) % 512))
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
            W._hash_string(
                "(hash table)",
                W.MPQ_HASH_FILE_KEY,
            ),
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
    title = b"Ability SLK Test\0"
    hm3w = (
        b"HM3W\0\0\0\0"
        + title
        + struct.pack("<ii", 1, 1)
    )
    path.write_bytes(hm3w + bytes(archive))


class ReforgedAbilitySlkTests(unittest.TestCase):
    def setUp(self) -> None:
        self.map_columns = (
            "alias",
            "code",
            "comments",
            "levels",
            "DataA1",
        )
        self.map_slk = raw_sylk(
            self.map_columns,
            [
                (
                    '"AInv"',
                    '"AInv"',
                    '"map-inventory"',
                    "1",
                    "7",
                ),
                (
                    '"YDb0"',
                    '"AInx"',
                    '"map-only"',
                    "1",
                    "5",
                ),
            ],
        )
        self.base_columns = (
            "alias",
            "code",
            "comments",
            "levels",
            "DataA1",
            "UseNewDefaultLevelCap",
        )

        def base_row(ident: str, code: str, data: str = "0") -> tuple[str, ...]:
            return (
                '"' + ident + '"',
                '"' + code + '"',
                '"base-' + ident + '"',
                "1",
                data,
                "1",
            )

        self.base_slk = raw_sylk(
            self.base_columns,
            [
                (
                    '"AInv"',
                    '"AInv"',
                    '"base-inventory"',
                    "1",
                    "0",
                    "0",
                ),
                base_row("AInx", "AInx"),
                base_row("ATal", "ATal"),
                base_row("AIni", "AInx", "30"),
                base_row("AEqu", "AEqu", "9"),
                base_row("ASde", "ASde"),
                base_row("Atkj", "AHtb", "270"),
                base_row("Afoa", "AHfs"),
                base_row("ZZZZ", "ZZZZ"),
                (None, None, None, '"-"', None, None),
            ],
        )

    def test_merge_adds_only_required_rows_and_preserves_overrides(
        self,
    ) -> None:
        merged, stats = ABILITY_SLK.merge_required_ability_rows(
            self.map_slk,
            self.base_slk,
        )

        self.assertEqual(
            set(stats["missing_before"]),
            set(ABILITY_SLK.REQUIRED_ABILITY_IDS),
        )
        self.assertEqual(
            set(stats["added_rows"]),
            set(ABILITY_SLK.REQUIRED_ABILITY_IDS),
        )
        self.assertEqual(stats["columns_before"], 5)
        self.assertEqual(stats["columns_after"], 6)
        self.assertEqual(stats["rows_before"], 2)
        self.assertEqual(stats["rows_after"], 10)
        self.assertEqual(stats["base_rows_added"], 8)
        self.assertEqual(stats["overridden_rows"], 1)
        self.assertEqual(stats["blank_rows"], 1)
        self.assertEqual(stats["map_only_rows"], 1)

        table = ABILITY_SLK.parse_sylk(merged)
        self.assertEqual(
            table.columns,
            self.base_columns,
        )
        rows = {
            row.ident: row
            for row in table.rows
            if row.ident is not None
        }
        self.assertEqual(
            set(ABILITY_SLK.REQUIRED_ABILITY_IDS),
            set(ABILITY_SLK.REQUIRED_ABILITY_IDS) & set(rows),
        )
        self.assertIn("YDb0", rows)
        self.assertIn("ZZZZ", rows)
        self.assertEqual(
            rows["AInv"].cells["comments"],
            '"map-inventory"',
        )
        self.assertEqual(
            rows["AInv"].cells["dataa1"],
            "7",
        )
        self.assertEqual(
            rows["AInv"].cells["usenewdefaultlevelcap"],
            "0",
        )
        self.assertEqual(
            rows["YDb0"].cells["comments"],
            '"map-only"',
        )
        self.assertEqual(
            rows["YDb0"].cells["dataa1"],
            "5",
        )
        self.assertEqual(
            rows["YDb0"].cells["usenewdefaultlevelcap"],
            "1",
        )
        self.assertEqual(
            rows["AIni"].cells["dataa1"],
            "30",
        )
        self.assertTrue(
            all(
                set(
                    column.casefold()
                    for column in table.columns[1:]
                )
                <= set(row.cells)
                for row in rows.values()
            )
        )
        self.assertEqual(
            sum(row.ident is None for row in table.rows),
            1,
        )

    def test_merge_is_noop_when_required_rows_are_present(self) -> None:
        merged, _stats = ABILITY_SLK.merge_required_ability_rows(
            self.map_slk,
            self.base_slk,
        )
        second, stats = ABILITY_SLK.merge_required_ability_rows(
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
                ABILITY_SLK.INTERNAL_NAME,
                self.map_slk,
            )
            patch = ABILITY_SLK.prepare_archive_patch(
                source,
                root / "staging",
                base_slk=self.base_slk,
            )

            self.assertIsNotNone(patch)
            assert patch is not None
            self.assertEqual(patch.internal_name, ABILITY_SLK.INTERNAL_NAME)
            self.assertTrue(patch.local_path.is_file())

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
            ABILITY_SLK.verify_archive(output)

            table = ABILITY_SLK.parse_sylk(
                ABILITY_SLK.read_archive_slk(output) or b""
            )
            ids = {
                row.ident
                for row in table.rows
                if row.ident is not None
            }
            self.assertTrue(
                set(ABILITY_SLK.REQUIRED_ABILITY_IDS).issubset(ids)
            )
            self.assertIn("YDb0", ids)

    def test_missing_ability_slk_is_left_to_the_game_base(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source.w3x"
            build_archive(source, "war3map.j", b"function main takes nothing returns nothing\nendfunction\n")

            self.assertIsNone(
                ABILITY_SLK.prepare_archive_patch(
                    source,
                    root / "staging",
                    base_slk=self.base_slk,
                )
            )

    def test_campaign_builder_applies_and_verifies_the_slk_patch(
        self,
    ) -> None:
        source = (
            INJECTOR / "port_alas_jass_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "slk_patch = ABILITY_SLK.prepare_archive_patch(",
            source,
        )
        self.assertIn(
            "ABILITY_SLK.verify_archive(chapter)",
            source,
        )

    def test_single_map_builder_applies_the_slk_patch_in_final_pack(
        self,
    ) -> None:
        source = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")

        self.assertGreaterEqual(
            source.count("prepare_ability_slk_patch(source, work)"),
            2,
        )
        self.assertIn(
            "extra_files[ability_slk_patch.internal_name]",
            source,
        )
        self.assertIn(
            "ability_slk_patch.internal_name",
            source,
        )
        self.assertIn(
            "ABILITY_SLK.verify_archive(output)",
            source,
        )


if __name__ == "__main__":
    unittest.main()
