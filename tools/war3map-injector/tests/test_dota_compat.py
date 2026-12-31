from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import dota_compat as DOTA_COMPAT  # noqa: E402
import port_alas_jass_map as JASS_MAP  # noqa: E402
import universal_talents as UNIVERSAL  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


class DotaCompatTests(unittest.TestCase):
    def test_static_map_avoids_known_dota_ability_conflicts(self) -> None:
        mapping = DOTA_COMPAT.ability_id_map()

        self.assertEqual(len(mapping), 64)
        self.assertEqual(mapping["A105"], "AF00")
        self.assertEqual(mapping["A112"], "AF06")
        self.assertEqual(mapping["A113"], "AF07")
        self.assertEqual(mapping["A193"], "AF14")
        self.assertEqual(mapping["Afra"], "AF3F")
        self.assertNotIn("A294", mapping)
        self.assertEqual(len(set(mapping.values())), len(mapping))
        self.assertFalse(set(mapping) & set(mapping.values()))

    def test_known_dota_source_is_selected_by_sha256_only(self) -> None:
        self.assertEqual(len(DOTA_COMPAT.DOTA_SOURCE_SHA256), 64)
        self.assertTrue(
            DOTA_COMPAT.disables_dynamic_ids(
                Path("copied-dota.w3x"),
                DOTA_COMPAT.DOTA_SOURCE_SHA256,
            )
        )
        self.assertFalse(
            DOTA_COMPAT.disables_dynamic_ids(
                Path("another-map.w3x"),
                "0" * 64,
            )
        )

    def test_dynamic_id_disabled_uses_explicit_fixed_map(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            mapping = JASS_MAP.prepare_generated_id_map(
                work / "missing.w3x",
                work,
                [],
                {"A105": "AF06"},
                dynamic_ids=False,
            )
            self.assertEqual(mapping, {"A105": "AF06"})
            self.assertEqual(
                json.loads(
                    (work / "generated-id-map.json").read_text(
                        encoding="utf-8"
                    )
                ),
                {"A105": "AF06"},
            )

    def test_talent_generated_ids_are_not_allocated_when_disabled(self) -> None:
        blocked = {"A105", "AFFF"}
        self.assertEqual(
            UNIVERSAL._generated_id_mapping(
                {"A105"},
                blocked,
                False,
            ),
            {},
        )
        mapping = UNIVERSAL._generated_id_mapping(
            {"A105"},
            blocked,
            True,
        )
        self.assertIn("A105", mapping)
        self.assertNotIn(mapping["A105"], blocked)

    def test_dota_actives_become_visible_command_card_skills(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            objects = Path(temp_name)
            data = DOBJ.write_objects_bytes(
                2,
                [
                    (
                        0,
                        old,
                        ident,
                        [
                            (
                                "aite",
                                0,
                                0,
                                0,
                                1,
                                b"\0\0\0\0",
                            )
                        ],
                    )
                    for old, ident in (
                        ("ANfd", "A294"),
                        ("AOws", "AF00"),
                        ("ANcl", "AF07"),
                    )
                ],
                True,
            )
            (objects / "merged.w3a").write_bytes(data)

            DOTA_COMPAT.patch_command_card_actives(
                objects,
                {"finger": "A294"},
            )

            _version, entries, _consumed = DOBJ.read_objects_bytes(
                (objects / "merged.w3a").read_bytes(),
                True,
                fname="merged.w3a",
                with_end=True,
            )
            fields = {
                entry[2].replace("\0", ""): {
                    mod[0]: mod[4] for mod in entry[3]
                }
                for entry in entries
            }
            for ident in ("A294", "AF00", "AF07"):
                self.assertEqual(fields[ident]["aite"], 0)

    def test_dota_runtime_hides_item_passives_event_driven(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            runtime = DOTA_COMPAT.prepare_runtime(Path(temp_name))
            debug_runtime = DOTA_COMPAT.prepare_runtime(
                Path(temp_name) / "debug",
                debug_logging=True,
            )
            script = (runtime / "f.j").read_text(encoding="utf-8")
            entry = (runtime / "m.j").read_text(encoding="utf-8")
            globals_text = (runtime / "g.j").read_text(encoding="utf-8")
            debug_globals = (
                debug_runtime / "g.j"
            ).read_text(encoding="utf-8")

        self.assertEqual(entry, "call DC_Init()\n")
        self.assertIn("boolean DC_DEBUG_LOG = false", globals_text)
        self.assertIn("boolean DC_DEBUG_LOG = true", debug_globals)
        for token in (
            "call BlzUnitHideAbility(u, 'AF04', true)",
            "call BlzUnitHideAbility(u, 'AF05', true)",
            "call BlzUnitHideAbility(u, 'AF06', true)",
            "call BlzUnitHideAbility(u, 'AF02', true)",
            "call BlzUnitHideAbility(u, 'AF03', true)",
            "call BlzUnitHideAbility(u, 'AF14', true)",
            "EVENT_PLAYER_UNIT_PICKUP_ITEM",
            "EVENT_PLAYER_UNIT_DROP_ITEM",
            "EVENT_PLAYER_HERO_REVIVE_FINISH",
            "EVENT_PLAYER_UNIT_SELECTED",
            "EVENT_PLAYER_HERO_LEVEL",
            "set DC_SYNC_DELAYS[0] = 0.05",
            "set DC_SYNC_DELAYS[1] = 0.25",
            "set DC_SYNC_DELAYS[2] = 0.50",
            "set DC_SYNC_DELAYS[3] = 1.00",
            "set DC_SYNC_DELAYS[4] = 2.00",
            "call TimerStart(t, DC_SYNC_DELAYS[nextDelay], false, function DC_DeferredHide)",
            "ALAS-DotaCompatLog.txt",
        ):
            self.assertIn(token, script)
        self.assertNotIn("TimerStart(CreateTimer(), 0.05, true", script)

    def test_offline_map_build_forwards_dota_disable_switch(self) -> None:
        offline = (
            ROOT / "tools" / "alas-offline" / "offline_core.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "disable_dynamic_ids = DOTA_COMPAT.disables_dynamic_ids(",
            offline,
        )
        self.assertIn(
            "dynamic_ids=not disable_dynamic_ids",
            offline,
        )
        self.assertIn(
            'port_args.append("--disable-dynamic-ids")',
            offline,
        )
        self.assertIn(
            'port_args.append("--dota-compat-profile")',
            offline,
        )
        self.assertIn(
            'audit_args.append("--dota-compat")',
            offline,
        )
        map_builder = (INJECTOR / "port_alas_jass_map.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('"--disable-dynamic-ids"', map_builder)
        self.assertIn(
            "Dota compatibility: dynamic object IDs disabled",
            map_builder,
        )
        self.assertIn(
            "DOTA_COMPAT.patch_command_card_actives(",
            map_builder,
        )
        self.assertIn(
            "DOTA_COMPAT.prepare_runtime(",
            map_builder,
        )
        self.assertIn(
            "prepare_mapped_script_dirs(",
            map_builder,
        )
        self.assertIn(
            "skip_paths=(Path(browser),),",
            map_builder,
        )
        self.assertIn(
            "mapped_browser_sources = remap_generated_sources(",
            map_builder,
        )
        self.assertNotIn(
            '"--id-map",\n            str(work / "generated-id-map.json"),',
            map_builder,
        )


if __name__ == "__main__":
    unittest.main()
