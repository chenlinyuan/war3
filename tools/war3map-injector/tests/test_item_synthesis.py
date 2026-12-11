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

import build_losttemple_talent_tree as TALENT  # noqa: E402
import synthesis as SYNTHESIS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


def fields(entry: dict[str, object]) -> dict[object, object]:
    result: dict[object, object] = {}
    for mod in entry["mods"]:  # type: ignore[index]
        result[mod[0]] = mod[4]
        result[(mod[0], mod[2])] = mod[4]
    return result


class LostTempleItemSynthesisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.recipes = SYNTHESIS.load_recipes()
        cls.abilities = {
            str(entry["new"]): entry
            for entry in TALENT.build_entries(
                artifact_contract=True,
                item_synthesis=True,
            )
        }
        cls.items = {
            str(entry["new"]): entry
            for entry in TALENT.build_item_entries(
                artifact_contract=True,
                item_synthesis=True,
            )
        }
        cls.runtime = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")

    def test_recipe_book_covers_requested_families(self) -> None:
        self.assertEqual(len(self.recipes), 23)
        pairs = {
            tuple(
                (ingredient.item_id, ingredient.count)
                for ingredient in recipe.inputs
            ): recipe.output_id
            for recipe in self.recipes
        }
        self.assertEqual(pairs[(("rnsp", 2),)], "cnob")
        self.assertEqual(pairs[(("cnob", 2),)], "ram3")
        self.assertEqual(pairs[(("ram3", 2),)], "ckng")
        self.assertEqual(pairs[(("rat6", 2),)], "rat9")
        self.assertEqual(pairs[(("rde0", 2),)], "rde1")
        self.assertEqual(
            pairs[(("bgst", 1), ("belv", 1))],
            "hval",
        )
        self.assertEqual(
            pairs[
                (
                    ("ckng", 1),
                    ("clfm", 1),
                    ("bspd", 1),
                    ("lgdh", 1),
                    ("lhst", 1),
                )
            ],
            "I104",
        )
        unique = {
            recipe.output_id
            for recipe in self.recipes
            if recipe.unique_output
        }
        self.assertEqual(unique, {"I100", "I101", "I102", "I104"})
        for recipe in self.recipes:
            self.assertLessEqual(recipe.input_total, 5)
            self.assertEqual(recipe.output_count, 1)

    def test_recipes_are_all_real_passive_base_items(self) -> None:
        SYNTHESIS.validate_against_game(self.recipes)

    def test_synthesis_objects_are_complete_and_unique(self) -> None:
        stone = fields(self.items[SYNTHESIS.STONE_ITEM_ID])
        ability = fields(
            self.abilities[SYNTHESIS.STONE_ABILITY_ID]
        )
        self.assertEqual(
            self.items[SYNTHESIS.STONE_ITEM_ID]["old"],
            "engs",
        )
        self.assertEqual(stone["iabi"], SYNTHESIS.STONE_ABILITY_ID)
        self.assertEqual(stone["icid"], SYNTHESIS.STONE_ABILITY_ID)
        self.assertEqual(stone["iusa"], 1)
        self.assertEqual(stone["idro"], 0)
        self.assertEqual(stone["ipaw"], 0)
        self.assertEqual(
            stone["iico"],
            TALENT.ICON_SYNTHESIS,
        )
        self.assertEqual(
            ability["aart"],
            TALENT.ICON_SYNTHESIS,
        )
        self.assertEqual(stone["unam"], "|cff6295E3秘石|r")
        self.assertEqual(stone["utip"], "秘石")
        self.assertIn("赫拉迪克方块", stone["utub"])
        self.assertNotIn("扩展背包", stone["utub"])
        self.assertEqual(ability["aite"], 1)
        self.assertEqual(ability[("Ncl2", 1)], 0)
        self.assertEqual(ability[("Ncl5", 1)], 0)
        self.assertEqual(ability["acdn"], 0.5)
        self.assertIn(SYNTHESIS.UNLOCK_MARKER_ID, self.abilities)

        entries = list(self.abilities.values()) + list(
            self.items.values()
        )
        ids = [str(entry["new"]) for entry in entries]
        self.assertEqual(len(ids), len(set(ids)))

    def test_patch_compiles_recipes_and_localized_messages(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "script"
            target.mkdir()
            for name in ("f.j", "g.j", "m.j"):
                (target / name).write_bytes(
                    (ROOT / "scripts" / "talent-test" / name).read_bytes()
                )
            SYNTHESIS.patch_talent_script(
                target,
                enabled=True,
                recipes=self.recipes,
            )
            globals_text = (target / "g.j").read_text(encoding="utf-8")
            runtime_text = (target / "f.j").read_text(encoding="utf-8")

        self.assertIn(
            "boolean TT_ITEM_SYNTHESIS = true",
            globals_text,
        )
        self.assertIn(
            'string SYN_MSG_NO_MATCH = "|cffffcc00[',
            globals_text,
        )
        self.assertIn("SYN_MSG_NO_MATCH", globals_text)
        self.assertNotIn('"SYN_MSG_NO_MATCH"', globals_text)
        self.assertIn("set SYN_RECIPE_COUNT = 23", runtime_text)
        self.assertIn("= 'rat9'", runtime_text)
        self.assertIn("set SYN_RECIPE_UNIQUE[", runtime_text)
        self.assertIn("SYN_LoadRecipeData", runtime_text)

    def test_runtime_scans_only_six_slots_and_uses_item_event(self) -> None:
        start = self.runtime.index(
            "function SYN_RecipeCanCraft takes unit u"
        )
        end = self.runtime.index(
            "function SYN_CollectConsumeItems takes unit u"
        )
        matcher = self.runtime[start:end]
        self.assertIn("exitwhen slot > 5", matcher)
        self.assertIn("UnitItemInSlot(u, slot)", matcher)
        self.assertNotIn("UnitItemInBagSlot", matcher)
        self.assertNotIn("BlzUnitItemInEquipmentSlot", matcher)
        self.assertIn(
            "EVENT_PLAYER_UNIT_USE_ITEM",
            self.runtime,
        )
        self.assertIn(
            "call SYN_EnsureHero(u)",
            self.runtime,
        )
        self.assertIn(
            "call UnitMakeAbilityPermanent"
            "(u, true, SYN_UNLOCK_MARKER_ID)",
            self.runtime,
        )
        self.assertIn(
            "call BlzUnitHideAbility"
            "(u, SYN_UNLOCK_MARKER_ID, true)",
            self.runtime,
        )
        self.assertNotIn(
            "TimerStart(CreateTimer(), 0.25, true, function SYN_",
            self.runtime,
        )
        self.assertIn(
            "SYN_RECIPE_UNIQUE[recipeIndex] == 1",
            self.runtime,
        )
        self.assertNotIn("SYN_MSG_UNLOCK", self.runtime)
        self.assertNotIn("SYN_MSG_FULL", self.runtime)

    def test_synthesis_initializes_inside_talent_init(self) -> None:
        start = self.runtime.index(
            "function TT_Init takes nothing returns nothing"
        )
        end = self.runtime.index("\nendfunction", start)
        init_body = self.runtime[start:end]
        self.assertIn("call SYN_Init()", init_body)
        main = (
            ROOT / "scripts" / "talent-test" / "m.j"
        ).read_text(encoding="utf-8")
        self.assertNotIn("SYN_Init", main)

    def test_synthesis_uses_artifact_sync_loop(self) -> None:
        start = self.runtime.index(
            "function TT_SyncArtifactForUnit takes unit u returns nothing"
        )
        end = self.runtime.index("\nendfunction", start)
        sync_body = self.runtime[start:end]
        self.assertIn("call SYN_EnsureHero(u)", sync_body)

    def test_detection_is_limited_to_lost_temple(self) -> None:
        self.assertTrue(
            SYNTHESIS.is_lost_temple_source(
                Path("(4)LostTemple_LV.w3x")
            )
        )
        self.assertFalse(
            SYNTHESIS.is_lost_temple_source(Path("TwistedMeadows.w3x"))
        )
        self.assertFalse(
            SYNTHESIS.is_lost_temple_source(Path("LostTemple.w3n"))
        )

    def test_generated_ids_are_free_in_current_lost_temple_sources(
        self,
    ) -> None:
        sources = (
            ROOT
            / "maps"
            / "port"
            / "losttemple_engineering_terminal"
            / "(4)LostTemple_LV.w3x",
            ROOT / "maps" / "alas LostTempleLV_ConstructionTotem_v361.w3x",
        )
        generated = {
            SYNTHESIS.STONE_ABILITY_ID,
            SYNTHESIS.STONE_ITEM_ID,
            SYNTHESIS.UNLOCK_MARKER_ID,
        }
        for source in sources:
            if not source.is_file():
                self.skipTest("Lost Temple source fixture is missing")
            archive = W.MPQArchive(str(source))
            try:
                ability_data = archive.read_file("war3map.w3a") or b""
                item_data = archive.read_file("war3map.w3t") or b""
            finally:
                archive.close()
            _, ability_entries, _ = DOBJ.read_objects_bytes(
                ability_data,
                True,
                fname="war3map.w3a",
                with_end=True,
            )
            _, item_entries, _ = DOBJ.read_objects_bytes(
                item_data,
                False,
                fname="war3map.w3t",
                with_end=True,
            )
            used = {
                entry[2].replace("\0", "")
                for entry in ability_entries + item_entries
            }
            self.assertFalse(
                generated & used,
                "%s already uses synthesis IDs %s"
                % (source.name, sorted(generated & used)),
            )

    def test_recipe_validation_rejects_more_than_five_materials(self) -> None:
        data = json.loads(
            SYNTHESIS.DEFAULT_RECIPE_FILE.read_text(encoding="utf-8")
        )
        data["recipes"][0]["inputs"][0]["count"] = 6
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "recipes.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(
                ValueError,
                "must consume 2-5 items",
            ):
                SYNTHESIS.load_recipes(path)


if __name__ == "__main__":
    unittest.main()
