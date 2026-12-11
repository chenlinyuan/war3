from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import drop_art_assets as ART  # noqa: E402
import wild_equipment_drops as WED  # noqa: E402


def mdx_with_textures(*textures: str) -> bytes:
    records = bytearray()
    for texture in textures:
        encoded = texture.encode("utf-8")[:259]
        record = bytearray(268)
        struct.pack_into("<I", record, 0, len(encoded) + 1)
        record[4:4 + len(encoded)] = encoded
        records.extend(record)
    return (
        b"MDLX"
        + b"TEXS"
        + struct.pack("<I", len(records))
        + bytes(records)
    )


class FakeCasc:
    version_num = "test-casc"

    def __init__(self, files: dict[str, bytes]) -> None:
        self.data = {key.casefold(): value for key, value in files.items()}
        self.file_set = {
            key: (key, ())
            for key in self.data
        }

    def read_data(self, path: str) -> bytes:
        return self.data[path.casefold()]


class FakeGame:
    def __init__(
        self,
        files: dict[str, bytes],
        items: dict[str, dict[str, str]],
    ) -> None:
        self.casc = FakeCasc(files)
        self.items = items

    def table(self, kind: str):
        if kind != "item":
            raise AssertionError(kind)
        return self.items


class DropArtAssetTests(unittest.TestCase):
    def test_bundles_de_models_and_de_only_textures(self) -> None:
        model = r"Objects\InventoryItems\ItemGloves\ItemGloves1.mdx"
        local_texture = (
            r"Objects\InventoryItems\ItemGloves\Gloves_Diffuse.dds"
        )
        shared_texture = r"Textures\Black32.dds"
        game = FakeGame(
            {
                ART.DE_ROOT + model.lower(): mdx_with_textures(
                    r"Objects\InventoryItems\ItemGloves\Gloves_Diffuse.tif",
                    r"Textures\Black32.blp",
                ),
                ART.DE_ROOT + local_texture.lower(): b"DDS-gloves",
                ART.GENERIC_ROOT + shared_texture.lower(): b"DDS-black",
            },
            {
                "A001": {
                    "ifil": (
                        r"Objects\InventoryItems\ItemGloves\ItemGloves1.mdl"
                    )
                },
                "A002": {
                    "ifil": (
                        r"Objects\InventoryItems\ItemGloves\ItemGloves1.mdl"
                    )
                },
            },
        )
        with tempfile.TemporaryDirectory() as temp_name:
            bundle = ART.prepare_drop_art_bundle(
                ["A001", "A002"],
                Path(temp_name),
                game=game,
            )
            self.assertEqual(
                [internal for _local, internal in bundle.assets],
                [local_texture.lower(), model.lower()],
            )
            self.assertEqual(bundle.model_paths, (model.lower(),))
            self.assertEqual(
                bundle.dependency_paths,
                (local_texture.lower(),),
            )
            self.assertEqual(
                bundle.raw_bytes,
                sum(len(local.read_bytes()) for local, _ in bundle.assets),
            )
            self.assertGreater(bundle.packed_bytes_estimate, 0)
            for local, internal in bundle.assets:
                self.assertTrue(local.is_file(), internal)

    def test_skips_models_already_available_in_hd(self) -> None:
        model = r"Objects\InventoryItems\ItemRing\ItemRing0.mdx"
        game = FakeGame(
            {
                ART.HD_ROOT + model.lower(): mdx_with_textures(),
                ART.DE_ROOT + model.lower(): mdx_with_textures(),
            },
            {
                "A001": {
                    "ifil": (
                        r"Objects\InventoryItems\ItemRing\ItemRing0.mdl"
                    )
                }
            },
        )
        with tempfile.TemporaryDirectory() as temp_name:
            bundle = ART.prepare_drop_art_bundle(
                ["A001"],
                Path(temp_name),
                game=game,
            )
        self.assertEqual(bundle.assets, ())
        self.assertEqual(bundle.raw_bytes, 0)

    def test_reports_missing_item_or_de_model(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            with self.assertRaisesRegex(ValueError, "absent from CASC"):
                ART.prepare_drop_art_bundle(
                    ["A999"],
                    Path(temp_name),
                    game=FakeGame({}, {}),
                )
            game = FakeGame(
                {},
                {
                    "A001": {
                        "ifil": (
                            r"Objects\InventoryItems\ItemWeapon\Weapon0.mdl"
                        )
                    }
                },
            )
            with self.assertRaisesRegex(
                ValueError,
                "Definitive Edition model is missing",
            ):
                ART.prepare_drop_art_bundle(
                    ["A001"],
                    Path(temp_name),
                    game=game,
                )

    def test_custom_item_absent_from_casc_uses_map_local_art(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            bundle = ART.prepare_drop_art_bundle(
                ["I008"],
                Path(temp_name),
                game=FakeGame({}, {}),
                source_item_ids={"I008"},
            )
        self.assertEqual(bundle.assets, ())
        self.assertEqual(
            bundle.warnings,
            ("custom item uses map-local art: I008",),
        )

    def test_merged_assets_keep_one_copy_per_internal_name(self) -> None:
        first = (Path("first.mdx"), r"Objects\Item.mdx")
        second = (Path("second.dds"), r"Objects\Texture.dds")
        replacement = (Path("replacement.mdx"), r"objects\item.mdx")
        self.assertEqual(
            ART.merged_assets((first, second), (replacement,)),
            (first, second),
        )

    def test_manifest_records_size_and_dependencies(self) -> None:
        bundle = ART.DropArtBundle(
            assets=((Path("x.mdx"), r"Objects\X.mdx"),),
            model_paths=(r"Objects\X.mdx",),
            dependency_paths=(r"Objects\X.dds",),
            raw_bytes=123,
            packed_bytes_estimate=45,
            casc_version="3.0.1.24371",
            warnings=(),
        )
        manifest = bundle.manifest()
        self.assertEqual(manifest["files"], 1)
        self.assertEqual(manifest["raw_bytes"], 123)
        self.assertEqual(
            manifest["casc_version"],
            "3.0.1.24371",
        )

    def test_import_art_can_be_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            bundle = WED._prepare_art(
                {"A001"},
                Path(temp_name) / "art-assets",
                False,
            )
        self.assertEqual(bundle.assets, ())
        self.assertEqual(bundle.model_paths, ())
        self.assertEqual(bundle.raw_bytes, 0)

    def test_drop_bundle_preparers_import_art_by_default(self) -> None:
        self.assertTrue(
            WED.prepare_bundle.__kwdefaults__["import_art"]
        )
        self.assertTrue(
            WED.prepare_campaign_bundle.__kwdefaults__["import_art"]
        )


if __name__ == "__main__":
    unittest.main()
