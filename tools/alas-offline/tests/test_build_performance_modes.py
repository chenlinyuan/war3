from __future__ import annotations

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(0, str(ROOT / "tools" / "recover"))

import alas_offline  # noqa: E402
import compact_campaign  # noqa: E402
import offline_core  # noqa: E402
import port_alas_jass_campaign as campaign  # noqa: E402


class BuildPerformanceModeTests(unittest.TestCase):
    def test_deep_compaction_is_disabled_by_default(self) -> None:
        builder = offline_core.OfflineBuilder()

        self.assertTrue(builder.compact_archive)
        self.assertFalse(builder.deep_compact)

    def test_basic_compaction_cannot_be_bypassed_for_deep_compaction(
        self,
    ) -> None:
        builder = offline_core.OfflineBuilder(
            compact_archive=False,
            deep_compact=True,
        )

        self.assertFalse(builder.compact_archive)
        self.assertFalse(builder.deep_compact)

    def test_cli_enables_deep_compaction_only_when_requested(self) -> None:
        with mock.patch.object(alas_offline, "OfflineBuilder") as builder:
            builder.return_value.build.return_value = object()

            result = alas_offline.run_cli(
                [
                    "--source",
                    "input.w3n",
                    "--output",
                    "output.w3n",
                ]
            )

        self.assertEqual(result, 0)
        self.assertFalse(builder.call_args.kwargs["deep_compact"])

        with mock.patch.object(alas_offline, "OfflineBuilder") as builder:
            builder.return_value.build.return_value = object()

            result = alas_offline.run_cli(
                [
                    "--source",
                    "input.w3n",
                    "--output",
                    "output.w3n",
                    "--deep-compact",
                ]
            )

        self.assertEqual(result, 0)
        self.assertTrue(builder.call_args.kwargs["deep_compact"])

    def test_timing_events_are_recorded(self) -> None:
        builder = offline_core.OfflineBuilder()
        started = time.perf_counter()

        builder._reset_timings()
        builder._record_timing("sample", started, detail="ok")

        self.assertEqual(len(builder._timings), 1)
        self.assertEqual(builder._timings[0]["name"], "sample")
        self.assertEqual(builder._timings[0]["detail"], "ok")
        self.assertGreaterEqual(
            float(builder._timings[0]["seconds"]),
            0.0,
        )

    def test_prepared_stage_cache_hit_skips_subprocess(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source = temp / "source.w3n"
            source.write_bytes(b"source")
            output = temp / "work" / "prepared.w3n"
            output.parent.mkdir()
            dependency = temp / "stage.py"
            dependency.write_text("stage = 1\n", encoding="utf-8")
            builder = offline_core.OfflineBuilder()

            def produce(*_args, **_kwargs) -> int:
                output.write_bytes(b"prepared")
                return 0

            with (
                mock.patch.object(
                    offline_core,
                    "default_cache_dir",
                    return_value=temp / "cache",
                ),
                mock.patch.object(
                    builder,
                    "run",
                    side_effect=produce,
                ) as run,
            ):
                cached, code = builder._run_cached_stage(
                    "test-stage",
                    source,
                    output,
                    ["worker"],
                    {"mode": "test"},
                    [dependency],
                )
                self.assertEqual(code, 0)
                self.assertEqual(cached.read_bytes(), b"prepared")
                self.assertEqual(run.call_count, 1)

                cached_again, code = builder._run_cached_stage(
                    "test-stage",
                    source,
                    output,
                    ["worker"],
                    {"mode": "test"},
                    [dependency],
                )
                dependency.write_text("stage = 2\n", encoding="utf-8")
                rebuilt, code = builder._run_cached_stage(
                    "test-stage",
                    source,
                    output,
                    ["worker"],
                    {"mode": "test"},
                    [dependency],
                )

        self.assertEqual(code, 0)
        self.assertEqual(cached_again, cached)
        self.assertNotEqual(rebuilt, cached)
        self.assertEqual(run.call_count, 2)

    def test_fastest_cache_candidate_is_remembered(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            slow = temp / "slow"
            fast = temp / "fast"
            selection = temp / "cache-root.json"
            with (
                mock.patch.object(
                    offline_core,
                    "_CACHE_DIR_SELECTION",
                    None,
                ),
                mock.patch.object(
                    offline_core,
                    "_cache_candidates",
                    return_value=[slow, fast],
                ),
                mock.patch.object(
                    offline_core,
                    "_probe_cache_speed",
                    side_effect=[0.20, 0.01],
                ),
                mock.patch.object(
                    offline_core,
                    "_cache_selection_file",
                    return_value=selection,
                ),
            ):
                selected = offline_core._select_default_cache_dir()

            self.assertEqual(selected, fast)
            self.assertEqual(
                json.loads(selection.read_text(encoding="utf-8"))[
                    "cache_root"
                ],
                str(fast),
            )

    def test_title_is_prepared_for_batched_root_patch(self) -> None:
        archive = mock.MagicMock()
        archive.read_file.return_value = b"source-w3f"
        with (
            mock.patch.object(
                campaign.W,
                "MPQArchive",
                return_value=archive,
            ),
            mock.patch.object(
                campaign.NAMES,
                "desired_title",
                return_value="alas target",
            ),
            mock.patch.object(
                campaign.NAMES,
                "make_w3f",
                return_value=b"base-w3f",
            ),
            mock.patch.object(
                campaign.OFFICIAL,
                "patch_w3f_bytes",
                return_value=b"final-w3f",
            ),
        ):
            title, patch = campaign.prepare_title_patch(Path("target.w3n"))

        self.assertEqual(title, "alas target")
        self.assertEqual(
            patch,
            ("war3campaign.w3f", b"final-w3f"),
        )
        archive.close.assert_called_once_with()

    def test_matching_compacted_title_skips_archive_rewrite(self) -> None:
        with mock.patch.object(
            compact_campaign.CAMPAIGN_NAMES,
            "patch_with_mpq",
        ) as patch_with_mpq:
            changed = compact_campaign.patch_title_if_needed(
                Path("output.w3n"),
                "alas target",
                b"old",
                "alas target",
                Path("title-backup"),
            )

        self.assertFalse(changed)
        patch_with_mpq.assert_not_called()


if __name__ == "__main__":
    unittest.main()
