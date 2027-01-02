from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_alas_jass_campaign as CAMPAIGN  # noqa: E402
import port_alas_jass_map as MAP  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import port_wings_campaign as PACK  # noqa: E402
import inject_native as NATIVE  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


class AlasJassCampaignPackTests(unittest.TestCase):
    def test_campaign_id_map_scans_root_and_chapters(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            base = root / "base"
            base.mkdir()
            chapter_data = DOBJ.write_objects_bytes(
                2,
                [(0, "ANcl", "A113", [])],
                True,
            )
            (base / "war3campaign.w3a").write_bytes(
                DOBJ.write_objects_bytes(
                    2,
                    [(0, "ANcl", "A105", [])],
                    True,
                )
            )
            (base / "chapter.w3x").write_bytes(b"fake chapter")

            class FakeArchive:
                def __init__(self, _path: str) -> None:
                    pass

                def read_file(self, internal: str) -> bytes | None:
                    if internal == "war3map.w3a":
                        return chapter_data
                    return None

                def close(self) -> None:
                    pass

            with mock.patch.object(
                CAMPAIGN.W,
                "MPQArchive",
                FakeArchive,
            ):
                occupied = CAMPAIGN.campaign_source_ability_ids(base)

        self.assertEqual(occupied, {"ANcl", "A105", "A113"})

    def test_campaign_generated_id_map_preserves_original_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            base = root / "base"
            work = root / "work"
            base.mkdir()
            work.mkdir()
            generated = root / "generated.w3a"
            generated.write_bytes(
                DOBJ.write_objects_bytes(
                    2,
                    [
                        (0, "ANcl", ident, [])
                        for ident in ("A105", "A113", "A182")
                    ],
                    True,
                )
            )

            with mock.patch.object(
                CAMPAIGN,
                "campaign_source_ability_ids",
                return_value={"A105", "A113", "AFFF"},
            ):
                mapping = CAMPAIGN.prepare_campaign_generated_id_map(
                    base,
                    work,
                    [generated],
                    {"A182": "AF00"},
                )

            mapped = CAMPAIGN.remap_generated_object_sources(
                work,
                "test",
                {"w3a": [generated]},
                mapping,
            )["w3a"][0]
            _version, entries, _consumed = DOBJ.read_objects_bytes(
                mapped.read_bytes(),
                True,
                fname=mapped.name,
                with_end=True,
            )
            map_file_exists = (
                work / "generated-id-map.json"
            ).is_file()

        ids = {entry[2] for entry in entries}
        self.assertEqual(mapping["A182"], "AF00")
        self.assertNotIn("A105", ids)
        self.assertNotIn("A113", ids)
        self.assertIn(mapping["A105"], ids)
        self.assertIn(mapping["A113"], ids)
        self.assertTrue(map_file_exists)

    def test_ydwe_formula_full_pickup_fix_preserves_ground_item(self) -> None:
        script = (
            b"function YDWEStringFormula___CraftItem takes nothing returns nothing\r\n"
            b"    local item article = GetManipulatedItem()\r\n"
            b"    loop\r\n"
            b"        exitwhen i == 6\r\n"
            b"        if it == article then\r\n"
            b"            set b = true\r\n"
            b"        endif\r\n"
            b"    endloop\r\n"
            b"    if b == false then\r\n"
            b"        set items[sum] = article\r\n"
            b"    endif\r\n"
            b"    if b == false then\r\n"
            b"        call RemoveItem(items[0])\r\n"
            b"    endif\r\n"
            b"    if b == false then\r\n"
            b"        call RemoveItem(article)\r\n"
            b"    endif\r\n"
            b"endfunction\r\n"
        )

        patched, count = ITEM.patch_ydwe_formula_full_pickup(script)

        self.assertEqual(count, 1)
        self.assertIn(ITEM.YDWE_FORMULA_FULL_PICKUP_FIX, patched)
        self.assertNotIn(b"call RemoveItem(article)", patched)
        self.assertIn(b"call RemoveItem(items[0])", patched)
        self.assertEqual(
            ITEM.patch_ydwe_formula_full_pickup(patched),
            (patched, 0),
        )

    def test_ydwe_formula_fix_leaves_unrelated_function_untouched(
        self,
    ) -> None:
        script = (
            b"function Unrelated takes nothing returns nothing\n"
            b"    if b == false then\n"
            b"        call RemoveItem(article)\n"
            b"    endif\n"
            b"endfunction\n"
        )

        self.assertEqual(
            ITEM.patch_ydwe_formula_full_pickup(script),
            (script, 0),
        )

    def test_jass_builders_apply_ydwe_full_pickup_fix(self) -> None:
        campaign = (
            INJECTOR / "port_alas_jass_campaign.py"
        ).read_text(encoding="utf-8")
        single_map = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")

        self.assertRegex(
            campaign,
            r"ITEM\.patch_ydwe_formula_full_pickup\(\s*base_script\s*\)",
        )
        self.assertRegex(
            single_map,
            r"ITEM\.patch_ydwe_formula_full_pickup\(\s*jass\s*\)",
        )

    def test_jass_map_lua_builder_accepts_engineering_upgrade_objects(
        self,
    ) -> None:
        source = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")
        lua_builder = source[
            source.index("def build_lua_map("):
            source.index("\ndef build(", source.index("def build_lua_map("))
        ]

        self.assertIn(
            '            "w3u",\n'
            '            "w3q",\n',
            lua_builder,
        )
        self.assertIn('        "w3q": [],\n', lua_builder)

    def test_campaign_builder_attaches_extended_cache_only_to_scope(
        self,
    ) -> None:
        campaign = (
            INJECTOR / "port_alas_jass_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "EXTENDED_CACHE.prepare_module(",
            campaign,
        )
        self.assertIn(
            "chapter_scripts.append(extended_cache_module)",
            campaign,
        )
        self.assertIn(
            "EXTENDED_CACHE.patch_script(base_script)",
            campaign,
        )
        self.assertIn(
            "EXTENDED_CACHE.enabled_for(\n"
            "        campaign_profile,\n"
            "        args.new_backpack,\n"
            "    )",
            campaign,
        )

    def test_campaign_store_preserves_native_talent_tree_first(
        self,
    ) -> None:
        script = (
            b"function TestStore takes nothing returns nothing\n"
            b'    call StoreUnitBJ(udg_hero, "hero", "mission", '
            b"bj_campaignGameCache)\n"
            b"endfunction\n"
        )
        patched, counts = CAMPAIGN.patch_campaign_talent_cache(script)
        text = patched.decode("utf-8")

        self.assertEqual(counts["normalize"], 0)
        self.assertEqual(counts["snapshot_store"], 1)
        self.assertNotIn(
            "call TT_CampaignNormalizeUnitForStore(",
            text,
        )
        self.assertLess(
            text.index("StoreUnitBJ("),
            text.index('call TT_CampaignStoreTalentSnapshot(udg_hero, '),
        )

    def test_human02_name_alone_does_not_enable_garithos_skip_repair(
        self,
    ) -> None:
        script = (
            b"function Trig_Unrelated_Human02 takes nothing returns nothing\n"
            b"endfunction\n"
        )

        patched = CAMPAIGN.patch_known_source_script(
            "human02.w3m",
            script,
        )

        self.assertEqual(patched, script)
        self.assertFalse(
            CAMPAIGN.has_garithos_dwarf_skip_trigger(script)
        )

    def test_garithos_skip_repair_rejects_changed_known_trigger(self) -> None:
        script = (
            b"set gg_trg_Dwarf_Sacrifice_Cinematic_Cancel = CreateTrigger()\n"
        )

        with self.assertRaisesRegex(
            SystemExit,
            "0 Garithos dwarf-skip reset anchors",
        ):
            CAMPAIGN.patch_known_source_script("human02.w3m", script)
        self.assertTrue(
            CAMPAIGN.has_garithos_dwarf_skip_trigger(script)
        )

    def test_garithos_skip_repair_replaces_exact_anchor(self) -> None:
        anchor = (
            b"    call ForGroupBJ( GetUnitsInRectAll(GetPlayableMapRect()), "
            b"function Trig_Dwarf_Sacrifice_Cinematic_Cancel_Func014002 )"
        )
        script = (
            b"set gg_trg_Dwarf_Sacrifice_Cinematic_Cancel = CreateTrigger()\n"
            + anchor
            + b"\n"
        )

        patched = CAMPAIGN.patch_known_source_script(
            "human02.w3m",
            script,
        )

        self.assertIn(CAMPAIGN.KNOWN_GARITHOS_SKIP_FIX, patched)
        self.assertNotIn(anchor, patched)

    def test_campaign_audit_tracks_current_soul_steal_function(self) -> None:
        audit = (
            INJECTOR.parent / "alas-offline" / "assets"
            / "audit_alas_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn("function WG_IsFingerSoulEligible(", audit)
        self.assertNotIn("WG_IsFingerSoulTarget", audit)

    def test_campaign_pipeline_applies_source_plugin_updates(self) -> None:
        script = (
            b'call SetNextLevelBJ("campaign//custom9//c2.w3x")\n'
        )

        patched, stats = CAMPAIGN.patch_source_plugin(
            "blood-mission-qh-207",
            script,
            "c1.w3x",
        )

        self.assertIn(b'call SetNextLevelBJ("c2.w3x")', patched)
        self.assertNotIn(b"campaign//custom9//", patched)
        self.assertEqual(stats["campaign_patch_count"], 1)

    def test_final_pack_preserves_protected_campaign_root(self) -> None:
        args = CAMPAIGN.final_pack_args(
            Path("source.w3n"),
            Path("work"),
            Path("output.w3n"),
        )

        self.assertEqual(str(args[-1]), "--chapters-only")
        self.assertIn("pack", [str(value) for value in args])
        self.assertIn("source.w3n", [str(value) for value in args])
        self.assertIn("output.w3n", [str(value) for value in args])

    def test_final_pack_can_include_root_files_in_same_write(self) -> None:
        args = CAMPAIGN.final_pack_args(
            Path("source.w3n"),
            Path("work"),
            Path("output.w3n"),
            [
                (Path("root.w3t"), "war3campaign.w3t"),
                (Path("root.w3f"), "war3campaign.w3f"),
            ],
        )

        values = [str(value) for value in args]
        self.assertEqual(values.count("--file"), 2)
        self.assertIn("root.w3t=war3campaign.w3t", values)
        self.assertIn("root.w3f=war3campaign.w3f", values)

    def test_final_pack_can_select_only_changed_chapters(self) -> None:
        args = CAMPAIGN.final_pack_args(
            Path("source.w3n"),
            Path("work"),
            Path("output.w3n"),
            [],
            ["chapter1.w3x", "chapter2.w3x"],
        )
        values = [str(value) for value in args]

        self.assertEqual(values.count("--chapter"), 2)
        self.assertIn("chapter1.w3x", values)
        self.assertIn("chapter2.w3x", values)

    def test_final_pack_manifest_replaces_expanded_arguments(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            manifest = CAMPAIGN.write_final_pack_manifest(
                root / "final-pack-manifest.json",
                [
                    (root / "root one.blp", r"Objects\One.blp"),
                    (root / "root two.blp", r"Objects\Two.blp"),
                ],
                ["chapter1.w3x", "chapter2.w3x"],
            )
            data = json.loads(manifest.read_text(encoding="utf-8"))
            args = CAMPAIGN.final_pack_args(
                Path("source.w3n"),
                root,
                Path("output.w3n"),
                manifest=manifest,
            )

        values = [str(value) for value in args]
        self.assertEqual(data["version"], 1)
        self.assertEqual(len(data["files"]), 2)
        self.assertEqual(data["chapters"], ["chapter1.w3x", "chapter2.w3x"])
        self.assertEqual(values.count("--file"), 0)
        self.assertEqual(values.count("--chapter"), 0)
        self.assertEqual(values.count("--manifest"), 1)
        self.assertIn(str(manifest), values)

    def test_campaign_pipeline_passes_final_pack_manifest(self) -> None:
        source = (
            INJECTOR / "port_alas_jass_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "pack_manifest = write_final_pack_manifest(",
            source,
        )
        self.assertIn('"final-pack-manifest.json"', source)
        self.assertIn("manifest=pack_manifest", source)

    def test_extra_script_without_talent_marker_skips_talent_check(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            script_dir = Path(temp_name)
            (script_dir / "f.j").write_text(
                "function EEB_RobotInit takes nothing returns nothing\n"
                "endfunction\n",
                encoding="utf-8",
            )
            with mock.patch.object(
                CAMPAIGN,
                "chapter_script",
                return_value=("war3map.j", b"function main takes nothing returns nothing\n"),
            ):
                CAMPAIGN.validate_extra_script(
                    Path("chapter.w3x"),
                    script_dir,
                )

    def test_talent_extra_script_still_requires_talent_entry(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            script_dir = Path(temp_name)
            (script_dir / "f.j").write_text(
                "function TT_CampaignNormalizeUnitForStore takes unit u returns nothing\n"
                "endfunction\n",
                encoding="utf-8",
            )
            with (
                mock.patch.object(
                    CAMPAIGN,
                    "chapter_script",
                    return_value=("war3map.j", b"function main takes nothing returns nothing\n"),
                ),
                self.assertRaisesRegex(
                    SystemExit,
                    "missing the universal talent entry",
                ),
            ):
                CAMPAIGN.validate_extra_script(
                    Path("chapter.w3x"),
                    script_dir,
                )

    def test_pack_chapter_selection_rejects_unknown_names(self) -> None:
        chapters = {
            "one.w3x": Path("one.w3x"),
            "sub/two.w3m": Path("two.w3m"),
        }
        selected = PACK.select_pack_chapters(
            chapters,
            ["ONE.W3X"],
        )

        self.assertEqual(selected, {"one.w3x": Path("one.w3x")})
        with self.assertRaisesRegex(SystemExit, "not found"):
            PACK.select_pack_chapters(chapters, ["missing.w3x"])

    def test_final_pack_parser_stores_extra_files(self) -> None:
        source = (
            INJECTOR / "port_wings_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            's.add_argument("--file", dest="extra_file", action="append"',
            source,
        )
        self.assertIn(
            'for spec in getattr(a, "extra_file", []):',
            source,
        )
        self.assertIn(
            'manifest_files, manifest_chapters = load_pack_manifest(',
            source,
        )

    def test_pack_manifest_loads_files_and_chapters(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            manifest = root / "manifest.json"
            manifest.write_text(
                json.dumps({
                    "version": 1,
                    "files": [{
                        "source": str(root / "asset.blp"),
                        "internal": r"Objects\Asset.blp",
                    }],
                    "chapters": ["chapter1.w3x"],
                }),
                encoding="utf-8",
            )

            files, chapters = PACK.load_pack_manifest(manifest)

        self.assertEqual(
            files,
            [(str((root / "asset.blp").resolve()), r"Objects\Asset.blp")],
        )
        self.assertEqual(chapters, ["chapter1.w3x"])

    def test_pack_and_native_manifests_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            source = root / "asset one.blp"
            source.write_bytes(b"asset")
            manifest = PACK.write_inject_native_manifest(
                root / "inject-manifest.json",
                [(str(source), r"Objects\Asset One.blp")],
                ["chapter1.w3x"],
            )

            files, store = NATIVE.load_inject_manifest(manifest)

        self.assertEqual(
            files,
            [(str(source.resolve()), r"Objects\Asset One.blp")],
        )
        self.assertEqual(store, ["chapter1.w3x"])

    def test_campaign_import_patch_preserves_existing_and_adds_once(self) -> None:
        original = (
            b"\x01\x00\x00\x00"
            b"\x01\x00\x00\x00"
            b"\x08Preview.blp\x00"
        )
        patched = CAMPAIGN.patch_campaign_imports(
            original,
            [
                r"objects\inventoryitems\itemring\itemring0.mdx",
                r"objects\inventoryitems\itemring\itemring0.mdx",
            ],
        )

        self.assertEqual(struct.unpack_from("<ii", patched, 0), (1, 2))
        self.assertIn(b"\x08Preview.blp\x00", patched)
        self.assertEqual(
            patched.count(
                b"\x0dobjects\\inventoryitems\\itemring\\itemring0.mdx\x00"
            ),
            1,
        )

    def test_shared_asset_merge_deduplicates_case_insensitively(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = Path(temp_name)
            first = root / "first.mdx"
            second = root / "second.mdx"
            first.write_bytes(b"same")
            second.write_bytes(b"same")
            merged = CAMPAIGN.merge_shared_assets(
                [(first, r"Objects\Item.mdx")],
                [(second, r"objects\item.MDX")],
            )

        self.assertEqual(
            merged,
            [(first, r"Objects\Item.mdx")],
        )

    def test_campaign_drop_assets_are_root_shared(self) -> None:
        source = (
            INJECTOR / "port_alas_jass_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "campaign_shared_assets = merge_shared_assets(",
            source,
        )
        self.assertIn("equipment_assets,", source)
        self.assertIn("loot_assets,", source)
        self.assertNotIn("assets.extend(campaign_loot.assets)", source)
        self.assertIn(
            "root_patches = prepare_campaign_shared_assets(",
            source,
        )
        self.assertIn(
            "validate_campaign_shared_assets(output, campaign_shared_assets)",
            source,
        )
        self.assertIn(
            "for _path, internal in chapter_assets:",
            source,
        )
        self.assertIn(
            "already stores campaign-shared assets:",
            source,
        )

    def test_campaign_pipeline_applies_loading_art_fixes(self) -> None:
        source = (
            INJECTOR / "port_alas_jass_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn("LOADING_ART.chapter_loading_patches(chapter)", source)
        self.assertIn(
            "LOADING_ART.campaign_background_patches(source)",
            source,
        )
        self.assertIn("run(final_pack_args(", source)
        self.assertIn("[chapter.name for chapter in chapters]", source)
        self.assertNotIn(
            "patch_campaign_root_files(output, root_patches",
            source,
        )
        self.assertIn('"--skip-loading-art"', source)
        self.assertIn('"loading/score backgrounds:"', source)

    def test_campaign_build_extracts_and_packs_once(self) -> None:
        source = (
            INJECTOR / "port_alas_jass_campaign.py"
        ).read_text(encoding="utf-8")
        core = (
            INJECTOR.parent / "alas-offline" / "offline_core.py"
        ).read_text(encoding="utf-8")

        self.assertEqual(
            source.count(
                'HERE / "port_wings_campaign.py", "extract"'
            ),
            1,
        )
        self.assertEqual(
            source.count("run(final_pack_args("),
            1,
        )
        self.assertIn("integrated_main", core)
        self.assertIn(
            "self._requires_generic_backpack()\n"
            "            and not integrated_main",
            core,
        )

    def test_jass_map_backpack_is_part_of_single_injection(self) -> None:
        source = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")

        self.assertIn("prepare_backpack_bundle(", source)
        self.assertIn("prepare_reforged_info(", source)
        self.assertIn('"--new-backpack"', source)
        self.assertIn('"%s=war3map.w3i" % info_path', source)
        self.assertEqual(source.count("run(inject, env)"), 1)
        self.assertNotIn('"pack"', source)

    def test_single_map_assets_use_normal_mpq_compression(self) -> None:
        map_builder = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")
        item_builder = (
            INJECTOR / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")
        jass_assets = map_builder[
            map_builder.index("    for local, internal in assets:"):
            map_builder.index(
                "    if info_path is not None:",
                map_builder.index("    for local, internal in assets:"),
            )
        ]

        self.assertIn("store_assets=False", map_builder)
        self.assertNotIn("--store", jass_assets)
        self.assertIn("store_assets: bool = True", item_builder)
        self.assertIn("if store_assets:", item_builder)

    def test_single_map_hm3w_uses_resolved_display_title(self) -> None:
        self.assertEqual(
            MAP.prefixed_map_title("暮光废墟 - 天梯版", "fallback"),
            "alas 暮光废墟 - 天梯版",
        )
        self.assertEqual(
            MAP.prefixed_map_title("alas Existing", "fallback"),
            "alas Existing",
        )
        self.assertEqual(
            MAP.prefixed_map_title(b"TRIGSTR_010", "TwilightRuins_S2"),
            "alas TwilightRuins_S2",
        )
        source = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")
        self.assertEqual(
            source.count("title = output_display_title(output)"),
            2,
        )

    def test_lua_campaign_uses_single_final_pack(self) -> None:
        source = (
            INJECTOR / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn("prepare_integrated_backpack(", source)
        self.assertIn("prepare_integrated_info(", source)
        self.assertIn("compact_staged_chapter(", source)
        self.assertEqual(source.count("def pack_campaign("), 1)
        self.assertEqual(source.count("pack_campaign("), 2)
        self.assertNotIn("patch_with_mpq", source)

    def test_campaign_root_patch_uses_output_volume_temp_file(self) -> None:
        expected = {b"zhutitupian33333.blp": b"background"}
        observed_out_path: Path | None = None

        class FakeArchive:
            def __init__(self, _path: str) -> None:
                pass

            def read_file(self, internal: str) -> bytes | None:
                return expected.get(internal.encode("utf-8"))

            def close(self) -> None:
                pass

        def fake_patch(
            _map_path: str,
            _patches: list[tuple[str, bytes]],
            *,
            out_path: str,
            backup: bool,
        ) -> str:
            nonlocal observed_out_path
            self.assertFalse(backup)
            observed_out_path = Path(out_path)
            observed_out_path.write_bytes(b"patched campaign")
            return out_path

        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "alas test.w3n"
            output.write_bytes(b"original campaign")
            with (
                mock.patch.object(CAMPAIGN.MP, "patch", side_effect=fake_patch),
                mock.patch.object(CAMPAIGN.W, "MPQArchive", FakeArchive),
            ):
                CAMPAIGN.patch_campaign_root_files(
                    output,
                    [("zhutitupian33333.blp", b"background")],
                    Path("different-volume-work"),
                )

            self.assertIsNotNone(observed_out_path)
            assert observed_out_path is not None
            self.assertEqual(observed_out_path.parent, output.parent)
            self.assertEqual(output.read_bytes(), b"patched campaign")
            self.assertFalse(observed_out_path.exists())

    def test_campaign_audit_accepts_root_shared_assets(self) -> None:
        source = (
            INJECTOR.parent / "alas-offline" / "assets"
            / "audit_alas_campaign.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "data = campaign.read_file(internal)",
            source,
        )
        self.assertIn(
            "layered_asset(outer, chapter, asset)",
            source,
        )

    def test_compact_mode_stops_for_untouched_fixed_blocks(self) -> None:
        source = (
            INJECTOR / "mpq_patch.py"
        ).read_text(encoding="utf-8")

        self.assertIn("incoming_names = {", source)
        self.assertIn("index not in block_names", source)
        self.assertIn(
            "block_names[index].lower() not in incoming_names",
            source,
        )


if __name__ == "__main__":
    unittest.main()
