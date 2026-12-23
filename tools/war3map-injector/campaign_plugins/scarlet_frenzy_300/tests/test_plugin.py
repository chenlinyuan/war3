# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(INJECTOR))

import _campaign_patch_registry as REGISTRY  # noqa: E402
import campaign_plugins  # noqa: E402
from campaign_plugins.scarlet_frenzy_300 import model_overrides as MODELS  # noqa: E402
from campaign_plugins.scarlet_frenzy_300.chapter_rules import CHAPTERS  # noqa: E402
from campaign_plugins.scarlet_frenzy_300.patch import patch, verify  # noqa: E402


SOURCE_SHA = (
    "dce7b3752299d17f5a0bc5956ecaa5e4141b6"
    "da8faa8fd15d401dfd6230d7972"
)
TITLE = "猩红狂热 v1.7 · 3.0 跨章修复 V9"
PROFILE = "scarlet-frenzy-300"


def _entry(
    original: str,
    new: str,
    *,
    name: bytes,
    model: bytes | None = None,
    extra_fields: dict[str, bytes] | None = None,
) -> tuple:
    mods = [("unam", 3, 0, 0, name, MODELS.ZERO_END)]
    if model is not None:
        mods.append(
            ("umdl", 3, 0, 0, model, MODELS.ZERO_END)
        )
    for field, value in (extra_fields or {}).items():
        mods.append((field, 3, 0, 0, value, MODELS.ZERO_END))
    return (1, original, new, mods)


def _write_w3u(entries: list[tuple], version: int = 2) -> bytes:
    return MODELS.OBJ.write_objects_bytes(version, entries, False)


def _fields(data: bytes) -> dict[str, dict[str, bytes]]:
    _version, entries, _consumed = MODELS.OBJ.read_objects_bytes(
        data,
        False,
        with_end=True,
    )
    result: dict[str, dict[str, bytes]] = {}
    for _table, original, new, mods in entries:
        ident = MODELS._identity(original, new)
        result[ident] = {
            mod[0]: mod[4]
            for mod in mods
            if mod[1] == 3
        }
    return result


class ScarletFrenzyManifestTest(unittest.TestCase):
    def test_manifest_is_discovered_by_source_sha(self) -> None:
        plugin = campaign_plugins.for_source(SOURCE_SHA)
        self.assertIsNotNone(plugin)
        assert plugin is not None
        self.assertEqual(plugin.name, PROFILE)
        self.assertEqual(plugin.title, TITLE)
        self.assertEqual(plugin.chapters, tuple(sorted(CHAPTERS, key=str.casefold)))

    def test_manifest_is_discovered_by_repacked_identity(self) -> None:
        plugin = campaign_plugins.for_identity(TITLE, CHAPTERS)
        self.assertIsNotNone(plugin)
        assert plugin is not None
        self.assertEqual(plugin.name, PROFILE)

    def test_manifest_names_only_the_three_verified_units(self) -> None:
        plugin = campaign_plugins.for_name(PROFILE)
        assert plugin is not None
        rules = plugin.manifest["model_replacements"]
        self.assertEqual(rules["renault"]["campaign_unit"], "H603")
        self.assertEqual(rules["renault"]["chapter_units"]["Curtain.w3x"], "H000")
        self.assertEqual(rules["sally"]["campaign_unit"], "H61R")
        for character, expected in (
            ("renault", MODELS.RENAULT_FIELDS),
            ("sally", MODELS.SALLY_FIELDS),
        ):
            self.assertEqual(
                rules[character]["fields"],
                {
                    field: value.decode("utf-8")
                    for field, value in expected.items()
                },
            )


class ScarletFrenzyModelTest(unittest.TestCase):
    def test_script_hook_is_a_noop(self) -> None:
        text = "function main takes nothing returns nothing\nendfunction\n"
        output, stats = patch(text, "ScarletCrusader05Interlude.w3x")
        self.assertEqual(output, text)
        self.assertEqual(stats["campaign_patch_count"], 0)
        self.assertEqual(verify(output, stats), [])

    def test_patch_objects_changes_only_verified_character_ids(self) -> None:
        data = _write_w3u(
            [
                _entry(
                    "Hart",
                    "H603",
                    name=b"Renault",
                    model=b"war3campImported\\Arthas.mdl",
                    extra_fields={
                        "upro": b"Renault",
                        "uico": b"BTNArthas.blp",
                        "usnd": b"HeroFarSeer",
                    },
                ),
                _entry(
                    "Hjai",
                    "H61R",
                    name=b"Inquisitor",
                    extra_fields={
                        "uico": b"BTN_CW_Archmage.blp",
                    },
                ),
                _entry(
                    "Hart",
                    "H000",
                    name=b"Renault",
                    model=b"war3campImported\\Mograine.mdl",
                ),
                _entry(
                    "hfoo",
                    "h002",
                    name=b"Scarlet Footman",
                    model=b"war3campImported\\ScarletCrusader_v2.mdl",
                ),
            ]
        )
        output, records = REGISTRY.patch_objects(
            PROFILE,
            data,
            "w3u",
            "Curtain.w3x",
        )
        fields = _fields(output)
        for ident, expected in (
            ("H603", MODELS.RENAULT_FIELDS),
            ("H61R", MODELS.SALLY_FIELDS),
            ("H000", MODELS.RENAULT_FIELDS),
        ):
            for field, value in expected.items():
                self.assertEqual(fields[ident][field], value)
            self.assertNotIn("usca", fields[ident])
            self.assertNotIn("ussc", fields[ident])
        self.assertEqual(
            fields["h002"]["umdl"],
            b"war3campImported\\ScarletCrusader_v2.mdl",
        )
        self.assertEqual(fields["H603"]["unam"], b"Renault")
        self.assertEqual(fields["H603"]["upro"], b"Renault")
        self.assertEqual(
            {record["unit"] for record in records},
            {"H603", "H61R", "H000"},
        )
        self.assertEqual(
            REGISTRY.verify_objects(
                PROFILE,
                output,
                "w3u",
                "Curtain.w3x",
                records,
            ),
            [],
        )

        second, second_records = REGISTRY.patch_objects(
            PROFILE,
            output,
            "w3u",
            "Curtain.w3x",
        )
        self.assertEqual(second, output)
        self.assertEqual(second_records, [])

    def test_h000_scope_is_limited_to_curtain(self) -> None:
        data = _write_w3u(
            [
                _entry(
                    "Hart",
                    "H000",
                    name=b"Unrelated",
                    model=b"war3campImported\\Other.mdl",
                )
            ]
        )
        output, records = MODELS.patch_objects(
            data,
            "w3u",
            "ScarletCrusader03.w3x",
        )
        self.assertEqual(output, data)
        self.assertEqual(records, [])

    def test_prepare_materializes_complete_campaign_hero_rows(self) -> None:
        campaign_units = _write_w3u(
            [
                _entry(
                    "Hart",
                    "H603",
                    name=b"TRIGSTR_102",
                    model=b"war3campImported\\Arthas.mdl",
                ),
                _entry(
                    "Hjai",
                    "H61R",
                    name=b"TRIGSTR_2423",
                ),
            ]
        )
        campaign_wts = (
            "STRING 102\n{\n血色十字军指挥官\n}\n"
            "STRING 2423\n{\n大检察官\n}\n"
        ).encode("utf-8")
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "war3campaign.w3u").write_bytes(campaign_units)
            (base / "war3campaign.wts").write_bytes(campaign_wts)

            main_local = _write_w3u(
                [_entry("hfoo", "h002", name=b"Footman")]
            )
            main, records = REGISTRY.prepare_chapter_objects(
                PROFILE,
                base,
                "ScarletCrusader01.w3x",
                "w3u",
                main_local,
            )
            main_fields = _fields(main)
            self.assertIn("H603", main_fields)
            self.assertNotIn("H61R", main_fields)
            for field, value in MODELS.RENAULT_FIELDS.items():
                self.assertEqual(main_fields["H603"][field], value)
            self.assertEqual(
                main_fields["H603"]["unam"],
                "血色十字军指挥官".encode("utf-8"),
            )
            self.assertEqual(
                main_fields["h002"]["umdl"]
                if "umdl" in main_fields["h002"]
                else b"",
                b"",
            )
            self.assertTrue(records)

            interlude_local = _write_w3u([])
            interlude, _records = REGISTRY.prepare_chapter_objects(
                PROFILE,
                base,
                "ScarletCrusader05Interlude.w3x",
                "w3u",
                interlude_local,
            )
            interlude_fields = _fields(interlude)
            self.assertNotIn("H603", interlude_fields)
            self.assertIn("H61R", interlude_fields)
            for field, value in MODELS.SALLY_FIELDS.items():
                self.assertEqual(interlude_fields["H61R"][field], value)
            self.assertEqual(
                interlude_fields["H61R"]["unam"],
                "大检察官".encode("utf-8"),
            )

    def test_curtain_keeps_local_renault_and_changes_both_models(self) -> None:
        campaign_units = _write_w3u(
            [
                _entry(
                    "Hart",
                    "H603",
                    name=b"TRIGSTR_102",
                    model=b"war3campImported\\Arthas.mdl",
                ),
                _entry(
                    "Hjai",
                    "H61R",
                    name=b"TRIGSTR_2423",
                ),
            ]
        )
        campaign_wts = (
            "STRING 102\n{\n血色十字军指挥官\n}\n"
            "STRING 2423\n{\n大检察官\n}\n"
        ).encode("utf-8")
        local = _write_w3u(
            [
                _entry(
                    "Hart",
                    "H000",
                    name=b"Renault",
                    model=b"war3campImported\\Mograine.mdl",
                )
            ]
        )
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "war3campaign.w3u").write_bytes(campaign_units)
            (base / "war3campaign.wts").write_bytes(campaign_wts)
            output, records = MODELS.prepare_chapter_objects(
                base,
                "Curtain.w3x",
                "w3u",
                local,
            )
        fields = _fields(output)
        self.assertNotIn("H603", fields)
        for field, value in MODELS.RENAULT_FIELDS.items():
            self.assertEqual(fields["H000"][field], value)
        for field, value in MODELS.SALLY_FIELDS.items():
            self.assertEqual(fields["H61R"][field], value)
        self.assertEqual(fields["H000"]["unam"], b"Renault")
        self.assertEqual(
            {record["unit"] for record in records},
            {"H000", "H61R"},
        )

    def test_finale_adds_no_character_model_overrides(self) -> None:
        campaign_units = _write_w3u(
            [
                _entry(
                    "Hart",
                    "H603",
                    name=b"TRIGSTR_102",
                    model=b"war3campImported\\Arthas.mdl",
                ),
                _entry(
                    "Hjai",
                    "H61R",
                    name=b"TRIGSTR_2423",
                ),
            ]
        )
        campaign_wts = (
            "STRING 102\n{\n血色十字军指挥官\n}\n"
            "STRING 2423\n{\n大检察官\n}\n"
        ).encode("utf-8")
        local = _write_w3u(
            [_entry("hfoo", "h002", name=b"Footman")]
        )
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "war3campaign.w3u").write_bytes(campaign_units)
            (base / "war3campaign.wts").write_bytes(campaign_wts)
            output, records = MODELS.prepare_chapter_objects(
                base,
                "ScarletCrusaderFinale.w3x",
                "w3u",
                local,
            )
        self.assertEqual(records, [])
        self.assertEqual(output, local)

    def test_skipped_sally_interlude_gets_model_only_patch(self) -> None:
        self.assertEqual(
            REGISTRY.model_only_chapters(
                PROFILE,
                {
                    "ScarletCrusader05Interlude.w3x": "interlude",
                    "ScarletCrusaderFinale.w3x": "finale",
                },
            ),
            ("ScarletCrusader05Interlude.w3x",),
        )

    def test_final_archive_verifier_reads_chapter_objects(self) -> None:
        data = _write_w3u(
            [
                _entry(
                    "Hart",
                    "H603",
                    name=b"Renault",
                    model=MODELS.RENAULT_MODEL,
                    extra_fields={
                        field: value
                        for field, value in MODELS.RENAULT_FIELDS.items()
                        if field != MODELS.MODEL_FIELD
                    },
                )
            ]
        )

        class Archive:
            def read_file(self, name: str) -> bytes | None:
                return data if name == "war3map.w3u" else None

        self.assertEqual(
            MODELS.verify_chapter_objects(
                Archive(),
                "ScarletCrusader02.w3x",
            ),
            [],
        )
        self.assertTrue(
            MODELS.verify_chapter_objects(
                Archive(),
                "ScarletCrusader05Interlude.w3x",
            )
        )

        model_only = _write_w3u(
            [
                _entry(
                    "Hart",
                    "H603",
                    name=b"Renault",
                    model=MODELS.RENAULT_MODEL,
                )
            ]
        )

        class ModelOnlyArchive:
            def read_file(self, name: str) -> bytes | None:
                return model_only if name == "war3map.w3u" else None

        self.assertTrue(
            MODELS.verify_chapter_objects(
                ModelOnlyArchive(),
                "ScarletCrusader02.w3x",
            )
        )


if __name__ == "__main__":
    unittest.main()
