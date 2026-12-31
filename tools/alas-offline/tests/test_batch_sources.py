from __future__ import annotations

import inspect
import queue
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(0, str(ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"))

import alas_offline  # noqa: E402


class _Var:
    def __init__(self, value=None) -> None:
        self.value = value

    def get(self):
        return self.value

    def set(self, value) -> None:
        self.value = value


class BatchSourceDiscoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _make(self, relative: str, payload: bytes = b"x") -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        return path

    def test_top_level_selection_ignores_other_files_and_folders(self) -> None:
        upper = self._make("B.W3X")
        lower = self._make("a.w3m")
        self._make("notes.txt")
        self._make("nested/c.w3n")

        found = alas_offline.discover_batch_sources(self.root)

        self.assertEqual(found, [lower.resolve(), upper.resolve()])

    def test_recursive_selection_excludes_output_folder(self) -> None:
        root_map = self._make("root.w3x")
        nested = self._make("chapters/nested.w3m")
        generated = self._make("ALAS-output/alas old.w3x")
        output = self.root / "ALAS-output"

        found = alas_offline.discover_batch_sources(
            self.root,
            recursive=True,
            exclude_folder=output,
        )

        self.assertEqual(found, [nested.resolve(), root_map.resolve()])
        self.assertNotIn(generated.resolve(), found)

    def test_plan_preserves_relative_folders_and_names_outputs(self) -> None:
        self._make("root.w3x")
        self._make("chapters/nested.w3m")
        output = self.root / "result"

        jobs = alas_offline.plan_batch_jobs(
            self.root,
            output,
            recursive=True,
        )

        by_name = {job.source.name: job for job in jobs}
        self.assertEqual(
            by_name["root.w3x"].output,
            output.resolve() / "alas root.w3x",
        )
        self.assertEqual(
            by_name["nested.w3m"].output,
            output.resolve() / "chapters" / "alas nested.w3m",
        )
        self.assertEqual(by_name["nested.w3m"].relative_parent, Path("chapters"))

    def test_default_batch_output_is_a_child_folder(self) -> None:
        self.assertEqual(
            alas_offline.default_batch_output_dir(self.root),
            self.root.resolve() / "ALAS-output",
        )

    def test_same_folder_output_skips_existing_generated_source(self) -> None:
        clean = self._make("map.w3x")
        generated = self._make("alas map.w3x")

        jobs = alas_offline.plan_batch_jobs(self.root, self.root)

        self.assertEqual([job.source for job in jobs], [clean.resolve()])
        self.assertEqual(jobs[0].output.resolve(), generated.resolve())


class BatchPreflightTests(unittest.TestCase):
    @staticmethod
    def _info(
        *,
        source_kind: str = "map",
        script_type: str = "jass",
        direct: bool = True,
        migration_required: bool = False,
        migration_supported: bool = False,
        talents: bool = True,
    ) -> SimpleNamespace:
        return SimpleNamespace(
            source_kind=source_kind,
            script_type=script_type,
            chapters=["chapter"],
            source_bytes=10,
            source_backpack_switch_ids=[],
            new_backpack_supported=direct,
            new_backpack_reason="test",
            reforged_migration_required=migration_required,
            reforged_migration_supported=migration_supported,
            reforged_migration_reason="test",
            universal_talents_supported=talents,
            universal_talents_reason="test",
        )

    def test_migration_capability_is_separate_from_direct_capability(self) -> None:
        info = self._info(
            direct=False,
            migration_required=True,
            migration_supported=True,
        )

        result = alas_offline.aggregate_batch_preflight(
            Path("C:/maps"),
            [info],
            [],
        )

        self.assertFalse(result.new_backpack_direct_supported)
        self.assertTrue(result.new_backpack_supported)
        self.assertTrue(result.reforged_migration_required)
        self.assertTrue(result.reforged_migration_supported)

    def test_mixed_file_types_disable_feature_specific_capabilities(self) -> None:
        result = alas_offline.aggregate_batch_preflight(
            Path("C:/maps"),
            [
                self._info(source_kind="map"),
                self._info(source_kind="campaign", script_type="lua"),
            ],
            [],
        )

        self.assertEqual(result.source_kind, "folder")
        self.assertEqual(result.script_type, "mixed")
        self.assertTrue(result.new_backpack_supported)

    def test_map_batch_accepts_mixed_jass_and_lua_scripts(self) -> None:
        result = alas_offline.aggregate_batch_preflight(
            Path("C:/maps"),
            [
                self._info(script_type="jass"),
                self._info(script_type="lua"),
            ],
            [],
        )

        self.assertEqual(result.source_kind, "map")
        self.assertEqual(result.script_type, "mixed")
        self.assertTrue(
            alas_offline.OfflineApp.source_group_supports(
                result,
                "map",
            )
        )
        self.assertFalse(
            alas_offline.OfflineApp.source_group_supports(
                result,
                "campaign",
            )
        )

    def test_preflight_failure_disables_advanced_batch_capabilities(self) -> None:
        failure = alas_offline.BatchFailure(Path("bad.w3x"), "broken")
        result = alas_offline.aggregate_batch_preflight(
            Path("C:/maps"),
            [self._info()],
            [failure],
        )

        self.assertFalse(result.new_backpack_supported)
        self.assertFalse(result.new_backpack_direct_supported)
        self.assertFalse(result.universal_talents_supported)
        self.assertEqual(result.failures, [failure])


class BatchGuiFlowTests(unittest.TestCase):
    def test_gui_option_label_resolves_to_builder_value(self) -> None:
        self.assertEqual(
            alas_offline.OfflineApp.option_choice_value(
                "reforged（重制版 3.0：完整功能）"
            ),
            "reforged",
        )
        self.assertEqual(
            alas_offline.OfflineApp.option_choice_value(
                "item（装备栏物品，默认）"
            ),
            "item",
        )

    def test_choose_folder_sets_batch_output_directory(self) -> None:
        app = SimpleNamespace(
            source_var=_Var(""),
            recursive_var=_Var(True),
            output_var=_Var(""),
            filedialog=SimpleNamespace(
                askdirectory=mock.Mock(return_value=r"C:\maps")
            ),
            start_preflight=mock.Mock(),
        )

        alas_offline.OfflineApp.choose_source_folder(app)

        self.assertEqual(app.source_var.get(), r"C:\maps")
        self.assertEqual(
            app.output_var.get(),
            str(Path(r"C:\maps").resolve() / "ALAS-output"),
        )
        self.assertFalse(app.recursive_var.get())
        app.start_preflight.assert_called_once_with()

    def test_batch_build_continues_after_one_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_folder = root / "maps"
            source_folder.mkdir()
            for name in ("a.w3x", "b.w3x", "c.w3x"):
                (source_folder / name).write_bytes(b"x")
            output_folder = root / "out"
            events: queue.Queue[tuple[str, object]] = queue.Queue()
            app = SimpleNamespace(
                source_var=_Var(str(source_folder)),
                output_var=_Var(str(output_folder)),
                recursive_var=_Var(False),
                overwrite_var=_Var(False),
                doctor_var=_Var(False),
                new_backpack_var=_Var(False),
                wild_equipment_drops_var=_Var(False),
                campaign_equipment_drops_var=_Var(False),
                import_drop_art_var=_Var(True),
                game_dir_var=_Var(""),
                new_backpack_equipment_var=_Var(False),
                new_backpack_inventory_var=_Var(True),
                new_backpack_stats_var=_Var(True),
                new_backpack_talents_var=_Var(False),
                compact_var=_Var(True),
                deep_compact_var=_Var(False),
                reforged_migrate_var=_Var(False),
                equipment_mode_var=_Var("item（装备栏物品，默认）"),
                remove_source_backpack_switch_var=_Var(False),
                universal_talents_var=_Var(False),
                talent_tree_var=_Var("classic"),
                melee_hero_talents_var=_Var(False),
                follow_graphics_var=_Var(False),
                include_cinematic_chapters_var=_Var(False),
                repair_saves_var=_Var(False),
                target_client_var=_Var(
                    "reforged（重制版 3.0：完整功能）"
                ),
                messagebox=SimpleNamespace(
                    showerror=mock.Mock(),
                    askyesno=mock.Mock(return_value=True),
                ),
                events=events,
                builder=None,
                worker=None,
                last_output=None,
                last_output_dir=None,
                cancel_event=__import__("threading").Event(),
                set_busy=mock.Mock(),
                status_var=_Var(""),
                append_log=mock.Mock(),
                put_log=mock.Mock(),
            )
            built: list[str] = []
            builder_options_seen: list[dict[str, object]] = []

            class FakeBuilder:
                def __init__(self, _log, **_options) -> None:
                    builder_options_seen.append(dict(_options))

                def build(self, source: Path, output: Path, **_kwargs):
                    built.append(source.name)
                    if source.name == "b.w3x":
                        raise RuntimeError("expected failure")
                    return SimpleNamespace(
                        source=str(source),
                        output=str(output),
                    )

            class ImmediateThread:
                def __init__(self, target, **_kwargs) -> None:
                    self.target = target

                def start(self) -> None:
                    self.target()

            with (
                mock.patch.object(alas_offline, "OfflineBuilder", FakeBuilder),
                mock.patch.object(
                    alas_offline.threading,
                    "Thread",
                    ImmediateThread,
                ),
            ):
                alas_offline.OfflineApp.start_batch_build(app, source_folder)

            kinds = []
            summary = None
            while not events.empty():
                kind, payload = events.get_nowait()
                kinds.append(kind)
                if kind == "batch-done":
                    summary = payload

            self.assertEqual(built, ["a.w3x", "b.w3x", "c.w3x"])
            self.assertIsNotNone(summary)
            self.assertEqual(len(summary.results), 2)
            self.assertEqual(len(summary.failures), 1)
            self.assertFalse(summary.cancelled)
            self.assertIn("batch-progress", kinds)
            self.assertEqual(
                builder_options_seen[0]["target_client"],
                "reforged",
            )
            self.assertEqual(
                builder_options_seen[0]["equipment_mode"],
                "item",
            )
            app.messagebox.showerror.assert_not_called()

    def test_batch_builder_initialization_failure_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_folder = root / "maps"
            source_folder.mkdir()
            (source_folder / "a.w3x").write_bytes(b"x")
            events: queue.Queue[tuple[str, object]] = queue.Queue()
            app = SimpleNamespace(
                source_var=_Var(str(source_folder)),
                output_var=_Var(str(root / "out")),
                recursive_var=_Var(False),
                overwrite_var=_Var(False),
                doctor_var=_Var(False),
                new_backpack_var=_Var(False),
                wild_equipment_drops_var=_Var(False),
                campaign_equipment_drops_var=_Var(False),
                import_drop_art_var=_Var(True),
                game_dir_var=_Var(""),
                new_backpack_equipment_var=_Var(False),
                new_backpack_inventory_var=_Var(True),
                new_backpack_stats_var=_Var(True),
                new_backpack_talents_var=_Var(False),
                compact_var=_Var(True),
                deep_compact_var=_Var(False),
                reforged_migrate_var=_Var(False),
                equipment_mode_var=_Var("item（装备栏物品，默认）"),
                remove_source_backpack_switch_var=_Var(False),
                universal_talents_var=_Var(False),
                talent_tree_var=_Var("classic"),
                melee_hero_talents_var=_Var(False),
                follow_graphics_var=_Var(False),
                include_cinematic_chapters_var=_Var(False),
                repair_saves_var=_Var(False),
                target_client_var=_Var(
                    "reforged（重制版 3.0：完整功能）"
                ),
                messagebox=SimpleNamespace(
                    showerror=mock.Mock(),
                    askyesno=mock.Mock(return_value=True),
                ),
                events=events,
                builder=None,
                worker=None,
                last_output=None,
                last_output_dir=None,
                cancel_event=__import__("threading").Event(),
                set_busy=mock.Mock(),
                status_var=_Var(""),
                append_log=mock.Mock(),
                put_log=mock.Mock(),
            )

            class ExplodingBuilder:
                def __init__(self, _log, **_options) -> None:
                    raise RuntimeError("bad builder options")

            class ImmediateThread:
                def __init__(self, target, **_kwargs) -> None:
                    self.target = target

                def start(self) -> None:
                    self.target()

            with (
                mock.patch.object(
                    alas_offline,
                    "OfflineBuilder",
                    ExplodingBuilder,
                ),
                mock.patch.object(
                    alas_offline.threading,
                    "Thread",
                    ImmediateThread,
                ),
            ):
                alas_offline.OfflineApp.start_batch_build(app, source_folder)

            summary = None
            while not events.empty():
                kind, payload = events.get_nowait()
                if kind == "batch-done":
                    summary = payload

            self.assertIsNotNone(summary)
            self.assertEqual(len(summary.results), 0)
            self.assertEqual(len(summary.failures), 1)
            self.assertIn("bad builder options", summary.failures[0].message)

    def test_same_name_output_replacement_is_always_enabled(self) -> None:
        source = (APP_DIR / "alas_offline.py").read_text(encoding="utf-8")
        self.assertIn(
            "self.overwrite_var = tk.BooleanVar(value=True)",
            source,
        )
        self.assertNotIn("允许归档替换同名成品", source)
        parser_start = source.index(
            'parser.add_argument(\n        "--overwrite"'
        )
        parser_block = source[parser_start:parser_start + 220]
        self.assertIn("default=True", parser_block)
        self.assertTrue(
            inspect.signature(
                alas_offline.OfflineBuilder.build
            ).parameters["overwrite"].default
        )


if __name__ == "__main__":
    unittest.main()
