from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import wild_equipment_drops as WED  # noqa: E402


class HeroDropTuningTests(unittest.TestCase):
    def test_raw_bundle_fingerprint_ignores_wts_resolution(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            source = Path(temp_name) / "objects.w3a"
            data = WED.DOBJ.write_objects_bytes(
                1,
                [(
                    1,
                    "AId1",
                    "A60U",
                    ((
                        "anam",
                        3,
                        0,
                        0,
                        b"TRIGSTR_1184",
                        b"\0\0\0\0",
                    ),),
                )],
                True,
            )
            source.write_bytes(data)
            _version, entries, _consumed = WED.DOBJ.read_objects_bytes(
                data,
                True,
                source.name,
                with_end=True,
            )
            raw = WED._raw_object_source_fingerprints({
                "w3a": source,
            })

        table, old, new, mods = entries[0]
        expected = WED.CAMP_OBJECTS.fingerprint_record(
            table,
            old,
            new,
            mods,
            {},
        )
        resolved = WED.CAMP_OBJECTS.fingerprint_record(
            table,
            old,
            new,
            mods,
            {1184: "Resolved talent"},
        )
        self.assertEqual(raw["w3a"]["A60U"], {expected})
        self.assertNotEqual(expected, resolved)

    def test_talent_engineering_terminal_is_not_a_random_pool_item(
        self,
    ) -> None:
        row = {
            "class": "Equipment",
            "level": "1",
            "droppable": "1",
            "abilities": "A0EJ",
        }

        self.assertFalse(WED._is_pool_candidate("I10B", row))
        self.assertTrue(WED._is_pool_candidate("A001", row))

    def test_campaign_root_assets_satisfy_chapter_drop_audit(self) -> None:
        class FakeArchive:
            def __init__(self, files: dict[str, bytes]) -> None:
                self.files = files

            def read_file(self, internal: str) -> bytes | None:
                return self.files.get(internal)

        with tempfile.TemporaryDirectory() as temp_name:
            asset = Path(temp_name) / "item.mdx"
            asset.write_bytes(b"shared model")
            assets = ((asset, r"objects\items\item.mdx"),)
            chapter = FakeArchive({})
            campaign = FakeArchive(
                {r"objects\items\item.mdx": b"shared model"}
            )
            WED._verify_asset_files(
                chapter,
                assets,
                "chapter",
                campaign,
            )
            campaign.files[r"objects\items\item.mdx"] = b"wrong model"
            with self.assertRaisesRegex(ValueError, "mismatched"):
                WED._verify_asset_files(
                    chapter,
                    assets,
                    "chapter",
                    campaign,
                )

    def test_stage_boundaries(self) -> None:
        self.assertEqual(WED.hero_drop_stage(0), 0)
        self.assertEqual(WED.hero_drop_stage(31), 0)
        self.assertEqual(WED.hero_drop_stage(32), 1)
        self.assertEqual(WED.hero_drop_stage(57), 1)
        self.assertEqual(WED.hero_drop_stage(58), 2)
        self.assertEqual(WED.hero_drop_stage(84), 2)
        self.assertEqual(WED.hero_drop_stage(85), 3)
        self.assertEqual(WED.hero_drop_stage(100), 3)

    def test_every_stage_exposes_all_qualities(self) -> None:
        for weights in WED.HERO_DROP_WEIGHTS:
            self.assertEqual(len(weights), 5)
            self.assertTrue(all(weight > 0 for weight in weights))
            self.assertEqual(sum(weights), 100)

    def test_boss_uses_next_stage_weights(self) -> None:
        first = WED.hero_drop_tuning(0)
        self.assertEqual(first.stage, 0)
        self.assertEqual(first.weights, WED.HERO_DROP_WEIGHTS[0])
        self.assertEqual(
            first.boss_weights,
            WED.HERO_DROP_WEIGHTS[1],
        )

        final = WED.hero_drop_tuning(100)
        self.assertEqual(final.stage, 3)
        self.assertEqual(final.boss_weights, final.weights)

    def test_boss_level_uses_upper_quarter(self) -> None:
        self.assertEqual(WED.hero_boss_level(20), 15)
        self.assertEqual(WED.hero_boss_level(10), 8)
        self.assertEqual(WED.hero_boss_level(1), 1)

    def test_neutral_quality_ladder_uses_approved_thresholds(self) -> None:
        self.assertEqual(
            WED.NEUTRAL_QUALITY_THRESHOLDS,
            (
                (0, 0, 1, 3, 5),
                (0, 1, 3, 7, 12),
                (0, 2, 6, 13, 22),
                (1, 5, 12, 23, 35),
                (4, 12, 20, 30, 40),
            ),
        )
        script = WED._neutral_quality_ladder_functions()
        self.assertIn("function WED_NeutralQuality", script)
        self.assertIn("if roll <= 4 then", script)
        self.assertIn("elseif roll <= 40 then", script)
        self.assertIn("return 0", script)

    def test_weighted_script_uses_one_roll_ladder(self) -> None:
        tuning = WED.hero_drop_tuning(0)
        script = WED._weighted_roll_function(
            "WED_HeroTier",
            tuning.weights,
        )
        self.assertEqual(
            WED._script_weight_thresholds(script),
            (35, 79, 94, 99),
        )
        self.assertEqual(script.count("GetRandomInt"), 1)

    def test_generated_campaign_enemy_hero_first_kill_is_guaranteed(
        self,
    ) -> None:
        tuning = WED.hero_drop_tuning(0)
        profile = WED.CampaignDropProfile(
            chapter="chapter.w3x",
            chapter_index=1,
            chapter_count=16,
            level_cap=20,
            hero_level_cap=20,
            chapter_level_cap=10,
            chapter_hero_level_cap=20,
            chapter_progress=0,
            drop_stage=tuning.stage,
            hero_boss_level=15,
            hero_weights=tuning.weights,
            hero_boss_weights=tuning.boss_weights,
            counts={},
            script_dir=Path("."),
        )
        pools = {
            name: ["A001"]
            for name in WED.POOL_NAMES
        }
        script = WED._campaign_script_functions(
            pools,
            profile,
            debug_logging=True,
        )
        self.assertNotIn("WED_HeroOrangeChance", script)
        self.assertIn("reason=hero_first_kill", script)
        self.assertIn("chance=100 roll=0 result=drop", script)
        self.assertNotIn("WED_HERO_DROP_CHANCE", script)
        self.assertNotIn("WED_HERO_DROP_LIMIT", script)
        self.assertNotIn("WED_HERO_DROP_COUNT", script)
        self.assertNotIn("reason=hero_chance", script)
        self.assertNotIn("reason=chapter_limit", script)
        self.assertIn(
            "GetUnitLevel(victim) >= WED_HERO_BOSS_LEVEL",
            script,
        )

    def test_campaign_neutral_death_is_registered_once(self) -> None:
        tuning = WED.hero_drop_tuning(0)
        profile = WED.CampaignDropProfile(
            chapter="chapter.w3x",
            chapter_index=1,
            chapter_count=16,
            level_cap=20,
            hero_level_cap=20,
            chapter_level_cap=10,
            chapter_hero_level_cap=20,
            chapter_progress=0,
            drop_stage=tuning.stage,
            hero_boss_level=15,
            hero_weights=tuning.weights,
            hero_boss_weights=tuning.boss_weights,
            counts={},
            script_dir=Path("."),
        )
        pools = {
            name: ["A001"]
            for name in WED.POOL_NAMES
        }
        script = WED._campaign_script_functions(pools, profile)
        loop_start = script.index("function WED_Init takes")
        loop_end = script.index("endfunction", loop_start)
        init = script[loop_start:loop_end]
        registration = (
            "call TriggerRegisterPlayerUnitEvent(WED_DROP_TRIGGER, "
            "Player(PLAYER_NEUTRAL_AGGRESSIVE), "
            "EVENT_PLAYER_UNIT_DEATH, null)"
        )
        self.assertEqual(script.count(registration), 1)
        self.assertIn(
            "if index != PLAYER_NEUTRAL_AGGRESSIVE then",
            init,
        )

    def test_campaign_drop_log_records_reason_and_item(self) -> None:
        tuning = WED.hero_drop_tuning(0)
        profile = WED.CampaignDropProfile(
            chapter="chapter.w3x",
            chapter_index=6,
            chapter_count=11,
            level_cap=10,
            hero_level_cap=10,
            chapter_level_cap=11,
            chapter_hero_level_cap=9,
            chapter_progress=50,
            drop_stage=tuning.stage,
            hero_boss_level=8,
            hero_weights=tuning.weights,
            hero_boss_weights=tuning.boss_weights,
            counts={},
            script_dir=Path("."),
        )
        pools = {
            name: ["A001"]
            for name in WED.POOL_NAMES
        }
        script = WED._campaign_script_functions(
            pools,
            profile,
            debug_logging=True,
        )
        counts = {name: 1 for name in WED.POOL_NAMES}
        globals_script = WED._pool_globals(
            counts,
            10,
            profile,
            debug_logging=True,
        )

        self.assertIn('WED_LOG_FILE = "ALAS-DropLog-6.txt"', globals_script)
        self.assertIn("integer WED_LOG_SIZE = 2048", globals_script)
        self.assertIn("event=ROLL source=neutral", script)
        self.assertIn("event=ROLL source=enemy_hero", script)
        self.assertIn("event=SKIP source=enemy_hero", script)
        self.assertIn("reason=quality_ladder", script)
        self.assertIn("reason=hero_first_kill", script)
        self.assertIn("reason=duplicate_type", script)
        self.assertIn("quality=none", script)
        self.assertIn("event=DROP source=", script)
        self.assertIn("itemId=", script)
        self.assertIn("created=", script)
        self.assertIn("PreloadGenEnd(WED_LOG_FILE)", script)
        self.assertIn("originalMapDrops=not_attributed", script)
        self.assertIn("oneItemPerKill=true", script)
        self.assertIn("heroFirstKill=true", script)
        self.assertNotIn("event=ROLL source=neutral_orange", script)
        self.assertNotIn("reason=elite_guaranteed", script)

        neutral_start = script.index(
            "elseif victimOwner == Player(PLAYER_NEUTRAL_AGGRESSIVE)"
        )
        neutral_end = script.index(
            "set victim = null",
            neutral_start,
        )
        neutral = script[neutral_start:neutral_end]
        self.assertEqual(neutral.count("set roll = GetRandomInt(1, 100)"), 1)
        self.assertEqual(
            neutral.count(
                'call WED_CreateCampaignDrop(dropTier, x, y, '
                '"neutral", "quality_ladder"'
            ),
            1,
        )

    def test_campaign_drop_logging_is_disabled_by_default(self) -> None:
        tuning = WED.hero_drop_tuning(0)
        profile = WED.CampaignDropProfile(
            chapter="chapter.w3x",
            chapter_index=1,
            chapter_count=16,
            level_cap=20,
            hero_level_cap=20,
            chapter_level_cap=10,
            chapter_hero_level_cap=20,
            chapter_progress=0,
            drop_stage=tuning.stage,
            hero_boss_level=15,
            hero_weights=tuning.weights,
            hero_boss_weights=tuning.boss_weights,
            counts={},
            script_dir=Path("."),
        )
        pools = {
            name: ["A001"]
            for name in WED.POOL_NAMES
        }
        script = WED._campaign_script_functions(pools, profile)
        globals_script = WED._pool_globals(
            {name: 1 for name in WED.POOL_NAMES},
            20,
            profile,
        )

        for marker in (
            "WED_Log",
            "WED_LOG_",
            "WED_STAT_",
            "PreloadGenEnd",
            "ALAS-DropLog",
        ):
            self.assertNotIn(marker, script)
            self.assertNotIn(marker, globals_script)
        self.assertIn("function WED_CreateCampaignDrop", script)
        self.assertIn("call WED_CreateCampaignDrop", script)
        self.assertIn("set it = CreateItem(ident, x, y)", script)
        self.assertNotIn("reason=hero_first_kill", script)
        self.assertNotIn(
            "WED_LOG_TIMER",
            globals_script,
        )

    def test_generated_drops_use_the_item_native_ground_model(self) -> None:
        pools = {
            name: ["A001"]
            for name in WED.POOL_NAMES
        }
        script = WED._script_functions(pools)

        self.assertIn("call CreateItem(ident, x, y)", script)
        self.assertNotIn("AddSpecialEffect", script)
        self.assertNotIn("ItemRarityTG5.pkfx", script)
        self.assertNotIn("WED_LOOT_BEAM_TIMER", script)
        self.assertNotIn("PreloadGenEnd", script)
        self.assertNotIn("WED_LOG_FILE", script)

    def test_drop_enablement_notice_is_log_only(self) -> None:
        source = (
            INJECTOR / "wild_equipment_drops.py"
        ).read_text(encoding="utf-8")

        self.assertNotIn(
            "DisplayTextToPlayer(GetLocalPlayer(), 0, 0, "
            '"|cff32cd32[野怪掉落]',
            source,
        )
        self.assertNotIn(
            "DisplayTextToPlayer(GetLocalPlayer(), 0, 0, "
            '"|cff32cd32[战役掉落]',
            source,
        )
        self.assertIn("event=INIT version=drop-log-v3", source)


if __name__ == "__main__":
    unittest.main()
