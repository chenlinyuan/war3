from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import campaign_object_catalog as CATALOG  # noqa: E402


def record(
    *,
    source: str,
    skin: bool,
    fingerprint: str,
) -> CATALOG.ObjectRecord:
    return CATALOG.ObjectRecord(
        source=source,
        source_kind="chapter",
        chapter="RiseOfTheHorde.w3x",
        extension="w3t",
        skin=skin,
        version=3,
        table=1,
        old="bspd",
        new="I008",
        mods=(),
        item_sets=(),
        name="",
        fingerprint=fingerprint,
    )


class CampaignObjectCatalogTests(unittest.TestCase):
    def test_keeps_source_skin_variant_when_normal_is_injected(self) -> None:
        normal = record(
            source="RiseOfTheHorde.w3x",
            skin=False,
            fingerprint="normal",
        )
        skin = record(
            source="RiseOfTheHorde.w3x:skin",
            skin=True,
            fingerprint="skin",
        )
        catalog = CATALOG.CampaignObjectCatalog(
            source=Path("campaign.w3n"),
            records=(normal, skin),
            chapter_names=("RiseOfTheHorde.w3x",),
            warnings=(),
        )

        selected, warnings = CATALOG._select_records(catalog, ["I008"])

        self.assertIs(selected[("w3t", "I008")], normal)
        self.assertTrue(
            any("source skin data is retained" in item for item in warnings)
        )
        self.assertEqual(CATALOG._chapter_conflicts(catalog, selected), [])

    def test_still_rejects_conflicting_normal_custom_objects(self) -> None:
        first = record(
            source="chapter-a.w3x",
            skin=False,
            fingerprint="normal-a",
        )
        second = record(
            source="chapter-b.w3x",
            skin=False,
            fingerprint="normal-b",
        )
        catalog = CATALOG.CampaignObjectCatalog(
            source=Path("campaign.w3n"),
            records=(first, second),
            chapter_names=("chapter-a.w3x", "chapter-b.w3x"),
            warnings=(),
        )

        with self.assertRaisesRegex(ValueError, "conflicting definitions"):
            CATALOG._select_records(catalog, ["I008"])

    def test_archive_audit_can_ignore_skin_variant(self) -> None:
        normal = record(
            source="chapter",
            skin=False,
            fingerprint="normal",
        )

        class EmptyArchive:
            def read_file(self, _internal: str) -> bytes | None:
                return None

            def close(self) -> None:
                return None

        with (
            mock.patch.object(
                CATALOG.W,
                "MPQArchive",
                return_value=EmptyArchive(),
            ),
            mock.patch.object(
                CATALOG,
                "_parse_source",
                return_value=[normal],
            ) as parse_source,
        ):
            found = CATALOG.archive_object_fingerprints(
                Path("chapter.w3x"),
                include_skin=False,
            )

        self.assertEqual(
            found[("w3t", "I008")],
            {"normal"},
        )
        self.assertFalse(parse_source.call_args.kwargs["skin"])

    def test_archive_audit_can_compare_raw_wts_references(self) -> None:
        normal = record(
            source="chapter",
            skin=False,
            fingerprint="normal",
        )

        class EmptyArchive:
            def read_file(self, _internal: str) -> bytes | None:
                return None

            def close(self) -> None:
                return None

        with (
            mock.patch.object(
                CATALOG.W,
                "MPQArchive",
                return_value=EmptyArchive(),
            ),
            mock.patch.object(
                CATALOG,
                "_parse_source",
                return_value=[normal],
            ) as parse_source,
        ):
            CATALOG.archive_object_fingerprints(
                Path("chapter.w3x"),
                include_skin=False,
                resolve_strings=False,
            )

        self.assertIs(
            parse_source.call_args.kwargs["resolve_strings"],
            False,
        )


if __name__ == "__main__":
    unittest.main()
