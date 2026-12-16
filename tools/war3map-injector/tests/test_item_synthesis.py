from __future__ import annotations

import importlib
import json
import re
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
import port_item_skill_campaign as ITEM_BROWSER  # noqa: E402
import port_wings as WINGS_PORT  # noqa: E402
import synthesis as SYNTHESIS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


def fields(entry: dict[str, object]) -> dict[object, object]:
    result: dict[object, object] = {}
    for mod in entry["mods"]:  # type: ignore[index]
        result[mod[0]] = mod[4]
        result[(mod[0], mod[2])] = mod[4]
    return result


def display_id_for(output_id: str) -> str:
    if output_id in SYNTHESIS.FORMULA_DISPLAY_SPECS:
        return SYNTHESIS.FORMULA_DISPLAY_SPECS[output_id][0]
    wing_ids = {
        ident: display_id
        for (ident, _name, _icon), display_id in zip(
            SYNTHESIS.WING_OUTPUT_SPECS,
            SYNTHESIS.WORKSHOP_GALLERY_ITEM_IDS,
        )
    }
    return wing_ids[output_id]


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
        cls.units = {
            str(entry["new"]): entry
            for entry in TALENT.build_unit_entries(
                item_synthesis=True,
            )
        }
        cls.runtime = (
            ROOT / "scripts" / "talent-test" / "f.j"
        ).read_text(encoding="utf-8")

    def test_recipe_book_covers_requested_families(self) -> None:
        self.assertEqual(len(self.recipes), 20)
        recipe_ids = {recipe.recipe_id for recipe in self.recipes}
        for removed in (
            "attack_3_to_4",
            "armor_1_to_2",
            "armor_2_to_3",
        ):
            self.assertNotIn(removed, recipe_ids)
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
        self.assertEqual(pairs[(("rde2", 2),)], "rde3")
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
        active_outputs = {
            recipe.output_id
            for recipe in self.recipes
        }
        self.assertEqual(len(active_outputs), 20)
        self.assertEqual(
            active_outputs,
            {
                *SYNTHESIS.PROGRESSION_FORMULA_OUTPUTS,
                *SYNTHESIS.ARTIFACT_FORMULA_OUTPUTS,
                *(ident for ident, _name, _icon in SYNTHESIS.WING_OUTPUT_SPECS),
            },
        )
        sold = {
            ident
            for spec in SYNTHESIS.WORKSHOP_SHOP_SPECS
            for ident in spec.purchase_items
        }
        self.assertFalse(active_outputs & sold)

    def test_recipes_and_shop_items_exist_in_game_catalog(self) -> None:
        SYNTHESIS.validate_against_game(self.recipes)

    def test_synthesis_and_menu_objects_are_complete(self) -> None:
        stone = fields(self.items[SYNTHESIS.STONE_ITEM_ID])
        stone_ability = fields(
            self.abilities[SYNTHESIS.STONE_ABILITY_ID]
        )
        core = fields(self.items[SYNTHESIS.WORKSHOP_CORE_ITEM_ID])
        menu_open = fields(
            self.abilities[SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID]
        )
        planner = fields(
            self.units[SYNTHESIS.WORKSHOP_PLANNER_UNIT_ID]
        )

        self.assertEqual(
            self.items[SYNTHESIS.STONE_ITEM_ID]["old"],
            "engs",
        )
        self.assertEqual(stone["iabi"], SYNTHESIS.STONE_ABILITY_ID)
        self.assertEqual(stone["iusa"], 1)
        self.assertEqual(stone["iuse"], 0)
        self.assertEqual(stone["iper"], 0)
        self.assertEqual(stone["idro"], 1)
        self.assertEqual(stone["idrp"], 0)
        self.assertEqual(stone["ihtp"], 75)
        self.assertEqual(stone["iico"], TALENT.ICON_SECRET_STONE)
        self.assertEqual(stone_ability["acdn"], 0.5)
        expected_lore = (
            "天赋觉醒时骤然出现的奇异石头。|n"
            "敲击石面，隐约可见“赫拉迪克方块”的古纹。"
        )
        self.assertEqual(stone["utub"], expected_lore)
        self.assertEqual(stone["ides"], expected_lore)
        self.assertEqual(stone_ability["aub1"], expected_lore)

        self.assertEqual(
            self.items[SYNTHESIS.WORKSHOP_CORE_ITEM_ID]["old"],
            "engs",
        )
        self.assertEqual(
            core["iabi"],
            SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID,
        )
        self.assertEqual(core["iusa"], 1)
        self.assertEqual(core["iuse"], 0)
        self.assertEqual(core["icla"], "Miscellaneous")
        self.assertEqual(core["idro"], 1)
        self.assertEqual(core["idrp"], 0)
        self.assertEqual(core["iper"], 0)
        self.assertEqual(core["ihtp"], 75)
        self.assertEqual(core["iico"], TALENT.ICON_WORKSHOP_CORE)
        self.assertEqual(core["ipow"], 0)
        self.assertEqual(
            menu_open[("Ncl6", 1)],
            "workshopmenuopen",
        )
        self.assertEqual(menu_open["aite"], 1)
        self.assertEqual(menu_open["aart"], TALENT.ICON_WORKSHOP_CORE)
        self.assertEqual(
            planner["ubui"],
            ",".join(SYNTHESIS.WORKSHOP_UNIT_IDS),
        )
        self.assertEqual(
            planner["uico"],
            TALENT.ICON_WORKSHOP_PLANNER,
        )
        self.assertIn("Peon", str(planner["utyp"]).split(","))
        self.assertIn("Avul", str(planner["uabi"]).split(","))

        retrain = fields(self.items[SYNTHESIS.TALENT_RETRAIN_ITEM_ID])
        retrain_ability = fields(
            self.abilities[SYNTHESIS.TALENT_RETRAIN_ABILITY_ID]
        )
        self.assertEqual(
            self.items[SYNTHESIS.TALENT_RETRAIN_ITEM_ID]["old"],
            "tret",
        )
        retrain_mods = self.items[
            SYNTHESIS.TALENT_RETRAIN_ITEM_ID
        ]["mods"]
        self.assertEqual(
            [m[0] for m in retrain_mods if m[0] in ("iabi", "icid")],
            ["iabi", "icid"],
        )
        self.assertNotIn("Aret", [str(m[4]) for m in retrain_mods])
        self.assertEqual(
            retrain["iabi"],
            SYNTHESIS.TALENT_RETRAIN_ABILITY_ID,
        )
        self.assertEqual(
            retrain["icid"],
            SYNTHESIS.TALENT_RETRAIN_ABILITY_ID,
        )
        self.assertEqual(retrain["iusa"], 1)
        self.assertEqual(retrain["iuse"], 0)
        self.assertEqual(retrain["iper"], 0)
        self.assertEqual(retrain["idro"], 1)
        self.assertEqual(retrain["idrp"], 0)
        self.assertEqual(retrain["iico"], TALENT.ICON_TALENT_RETRAIN)
        expected_retrain = (
            "使用后重置当前英雄的通用天赋，并按当前等级恢复天赋点。"
        )
        self.assertEqual(retrain["unam"], "|cffffcc00天赋重修之书|r")
        self.assertEqual(retrain["utip"], "天赋重修之书")
        self.assertEqual(retrain["utub"], expected_retrain)
        self.assertEqual(retrain["ides"], expected_retrain)
        self.assertEqual(
            self.abilities[
                SYNTHESIS.TALENT_RETRAIN_ABILITY_ID
            ]["old"],
            "ANcl",
        )
        self.assertEqual(
            retrain_ability[("Ncl6", 1)],
            "talentretrain",
        )

        entries = list(self.abilities.values()) + list(
            self.items.values()
        ) + list(self.units.values())
        ids = [str(entry["new"]) for entry in entries]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertNotIn("T4C1", ids)
        for display_id in SYNTHESIS.WORKSHOP_DISPLAY_ITEM_IDS:
            display = fields(self.items[display_id])
            self.assertEqual(display["iabi"], "")
            self.assertEqual(display["iusa"], 0)
            self.assertEqual(display["iuse"], 0)
            self.assertEqual(display["idro"], 0)
            self.assertEqual(display["icla"], "Miscellaneous")
            self.assertEqual(display["isto"], 0)
            self.assertEqual(display["isit"], 0)
            self.assertEqual(display["istr"], 0)
            self.assertEqual(display["isst"], 0)
            self.assertNotIn("展示", display["unam"])
            self.assertNotIn("仅供展示", display["utub"])
            self.assertNotIn("合成方式", display["utub"])
            self.assertEqual(
                display["utub"],
                SYNTHESIS.render_display_item_tooltip(
                    self.recipes,
                    next(
                        output_id
                        for output_id in (
                            *SYNTHESIS.PROGRESSION_FORMULA_OUTPUTS,
                            *SYNTHESIS.ARTIFACT_FORMULA_OUTPUTS,
                            *(
                                ident
                                for ident, _name, _icon
                                in SYNTHESIS.WING_OUTPUT_SPECS
                            ),
                        )
                        if display_id_for(output_id) == display_id
                    ),
                ),
            )

    def test_patch_compiles_recipes_and_localized_messages(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "script"
            target.mkdir()
            for name in ("f.j", "g.j", "m.j"):
                (target / name).write_bytes(
                    (
                        ROOT / "scripts" / "talent-test" / name
                    ).read_bytes()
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
        self.assertIn("SYN_MSG_NO_MATCH", globals_text)
        self.assertNotIn('"SYN_MSG_NO_MATCH"', globals_text)
        self.assertIn(
            'string SYN_MSG_MENU_OPENED = "|',
            globals_text,
        )
        self.assertIn(
            'string SYN_FORMULA_TITLE = "四翼合成公式"',
            globals_text,
        )
        self.assertIn("合成公式", globals_text)
        self.assertIn("灵巧头巾+天灾骨风铃", globals_text)
        self.assertIn("set SYN_RECIPE_COUNT = 20", runtime_text)
        self.assertIn("= 'rat9'", runtime_text)
        self.assertIn("SYN_LoadRecipeData", runtime_text)
        self.assertNotIn("SYN_LoadWorkshopData", runtime_text)
        self.assertNotIn("SYN_WORKSHOP_PAGE_COUNT", runtime_text)

    def test_runtime_uses_static_shops_and_planner_unit(self) -> None:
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
        self.assertIn("EVENT_PLAYER_UNIT_USE_ITEM", self.runtime)
        self.assertIn("SYN_OnWorkshopMenu", self.runtime)
        self.assertIn(
            "CreateUnit(owner, SYN_WORKSHOP_PLANNER_UNIT_ID",
            self.runtime,
        )
        self.assertIn(
            "call SelectUnitForPlayerSingle(planner, owner)",
            self.runtime,
        )
        self.assertIn(
            "call SYN_CreateFormulaQuest()",
            self.runtime,
        )
        self.assertIn(
            "call CreateQuestBJ(bj_QUESTTYPE_OPT_DISCOVERED, "
            "SYN_FORMULA_TITLE, SYN_FORMULA_DESCRIPTION, SYN_FORMULA_ICON)",
            self.runtime,
        )
        self.assertIn(
            "function SYN_OnShopItemSold",
            self.runtime,
        )
        self.assertIn(
            "function SYN_TryCraft takes unit u returns boolean",
            self.runtime,
        )
        self.assertIn("if SYN_TryCraft(u) then", self.runtime)
        self.assertIn("UnitRemoveItem(u, used)", self.runtime)
        self.assertIn("RemoveItem(used)", self.runtime)
        self.assertIn("event=SYNTHESIS_CONSUME", self.runtime)
        seller_start = self.runtime.index(
            "function SYN_IsWorkshopShop takes"
        )
        seller_end = self.runtime.index(
            "\nendfunction",
            seller_start,
        )
        seller_check = self.runtime[seller_start:seller_end]
        for unit_id in SYNTHESIS.WORKSHOP_UNIT_IDS:
            self.assertIn("'" + unit_id + "'", seller_check)
        self.assertNotIn("'hBFC'", seller_check)
        self.assertIn("EVENT_PLAYER_UNIT_SELL_ITEM", self.runtime)
        self.assertIn("set slot = 5", self.runtime)
        self.assertIn(
            "UnitAddItemToSlotById(buyer, itemId, slot)",
            self.runtime,
        )
        for forbidden in (
            "AddItemToStock",
            "SYN_OnWorkshopConstructFinish",
            "EVENT_PLAYER_UNIT_CONSTRUCT_FINISH",
            "UnitAddAbility(built, 'Avul')",
            "RemoveItemFromStock",
            "SYN_OnWorkshopSpell",
            "SYN_OnWorkshopItemSold",
            "SYN_EnsureHero",
            "SYN_GrantStone",
            "SYN_UNLOCK_MARKER_ID",
        ):
            self.assertNotIn(forbidden, self.runtime)

    def test_talent_retraining_book_uses_talent_reset_handler(self) -> None:
        self.assertIn(
            "integer TT_TALENT_RETRAIN_ITEM_ID = 'I210'",
            (
                ROOT / "scripts" / "talent-test" / "g.j"
            ).read_text(encoding="utf-8"),
        )
        start = self.runtime.index(
            "function TT_OnTalentRetrainUse takes nothing returns nothing"
        )
        end = self.runtime.index("\nendfunction", start)
        handler = self.runtime[start:end]
        self.assertIn(
            "GetItemTypeId(used) != TT_TALENT_RETRAIN_ITEM_ID",
            handler,
        )
        self.assertIn("if not TT_IsLiveHero(u) then", handler)
        self.assertIn("call TT_ResetTalents(u)", handler)
        self.assertIn("call UnitRemoveItem(u, used)", handler)
        self.assertIn("call RemoveItem(used)", handler)
        self.assertNotIn("DisplayTextToPlayer", handler)
        self.assertIn(
            "call TriggerAddAction("
            "TT_ARTIFACT_USE_TRIGGER, function TT_OnTalentRetrainUse)",
            self.runtime,
        )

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

    def test_synthesis_uses_artifact_sync_loop_only_for_cleanup(self) -> None:
        start = self.runtime.index(
            "function TT_SyncArtifactForUnit takes unit u returns nothing"
        )
        end = self.runtime.index("\nendfunction", start)
        sync_body = self.runtime[start:end]
        self.assertNotIn("SYN_EnsureHero", sync_body)

    def test_static_shop_catalog_matches_integrated_design(self) -> None:
        specs = SYNTHESIS.WORKSHOP_SHOP_SPECS
        self.assertEqual(len(specs), 6)
        self.assertEqual(
            [spec.name for spec in specs],
            [
                "初级物品工坊",
                "中级物品工坊",
                "高级物品工坊",
                "终极物品工坊",
                "装备进阶配方店",
                "神器合成商店",
            ],
        )
        self.assertEqual(SYNTHESIS.MAX_SHOP_ITEMS, 11)
        self.assertEqual(
            len({spec.model for spec in specs}),
            len(specs),
        )
        self.assertEqual(
            len({spec.icon for spec in specs}),
            len(specs),
        )
        self.assertEqual(
            [spec.unit_id for spec in specs],
            list(SYNTHESIS.WORKSHOP_UNIT_IDS),
        )
        expected_visuals = (
            (
                r"Buildings\Human\ArcaneVault\ArcaneVault.mdx",
                r"ReplaceableTextures\CommandButtons\BTNArcaneVault.blp",
            ),
            (
                r"Buildings\Orc\VoodooLounge\VoodooLounge.mdx",
                r"ReplaceableTextures\CommandButtons\BTNVoodooLounge.blp",
            ),
            (
                r"Buildings\NightElf\AncientOfWonder\AncientOfWonder.mdx",
                (
                    r"ReplaceableTextures\CommandButtons"
                    r"\BTNAncientOfWonders.blp"
                ),
            ),
            (
                r"Buildings\Other\Frostmourne\Frostmourne.mdx",
                r"ReplaceableTextures\CommandButtons\BTNFrostmourne.blp",
            ),
            (
                r"Buildings\Other\Merchant\Merchant.mdx",
                r"ReplaceableTextures\CommandButtons\BTNMerchant.blp",
            ),
            (
                r"Buildings\Other\HornOfCenarius\HornOfCenarius.mdx",
                (
                    r"ReplaceableTextures\CommandButtons"
                    r"\BTNHornOfCenarius.blp"
                ),
            ),
        )
        self.assertEqual(
            [(spec.model, spec.icon) for spec in specs],
            list(expected_visuals),
        )
        self.assertEqual(
            [spec.collision_size for spec in specs],
            [50.0, 50.0, 144.0, 50.0, 50.0, 50.0],
        )
        self.assertEqual(
            [spec.model_scale for spec in specs],
            [1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
        )
        self.assertEqual(
            [spec.max_hp for spec in specs],
            [485, 500, 450, 150000, 150000, 150000],
        )
        self.assertEqual(
            [spec.pathing_texture for spec in specs],
            [
                r"PathTextures\12x12Simple.tga",
                r"PathTextures\12x12Simple.tga",
                r"PathTextures\12x12Simple.tga",
                r"PathTextures\4x4SimpleSolid.tga",
                r"PathTextures\12x12Simple.tga",
                r"PathTextures\4x4SimpleSolid.tga",
            ],
        )
        self.assertEqual(
            [spec.description for spec in specs],
            [
                "出售一、二级基础物品。",
                "出售三级物品与六种宝珠。",
                "出售四、五级物品。",
                "出售六至八级物品与各类书籍。",
                "出售秘石并展示进阶配方。",
                "出售秘石并展示神器配方。",
            ],
        )
        expected_purchase_items = (
            (
                "clsd", "rag1", "rin1", "rnsp", "rst1",
                "gcel", "gemt", "rat6", "rde2", "stel",
            ),
            (
                "bspd", "evtl", "penr", "prvt", "rlif",
                "ocor", "ofir", "oli2", "ofro", "oven", "odef",
            ),
            (
                "afac", "brac", "dsum", "lhst", "rwiz",
                "sbch", "ajen", "clfm", "kpin", "lgdh", "war2",
            ),
            (
                "spsh", "ssil", "desc", "infs", "modt",
                "tstr", "tdex", "tint",
                SYNTHESIS.TALENT_RETRAIN_ITEM_ID,
                "tkno", "tret",
            ),
        )
        for spec, expected in zip(specs[:4], expected_purchase_items):
            self.assertEqual(spec.purchase_items, expected)
            self.assertEqual(spec.display_items, ())
            self.assertLessEqual(
                len(spec.items),
                SYNTHESIS.MAX_SHOP_ITEMS,
            )
            self.assertNotIn(
                SYNTHESIS.STONE_ITEM_ID,
                spec.purchase_items,
            )
        self.assertEqual(
            specs[1].purchase_items[-6:],
            ("ocor", "ofir", "oli2", "ofro", "oven", "odef"),
        )
        self.assertEqual(
            specs[3].purchase_items[-6:],
            (
                "tstr",
                "tdex",
                "tint",
                SYNTHESIS.TALENT_RETRAIN_ITEM_ID,
                "tkno",
                "tret",
            ),
        )
        progression, artifact = specs[4], specs[5]
        self.assertEqual(
            progression.purchase_items,
            (SYNTHESIS.STONE_ITEM_ID,),
        )
        self.assertEqual(
            progression.display_items,
            SYNTHESIS.WORKSHOP_PROGRESSION_DISPLAY_IDS,
        )
        self.assertEqual(
            artifact.purchase_items,
            (SYNTHESIS.STONE_ITEM_ID,),
        )
        self.assertEqual(
            artifact.display_items,
            SYNTHESIS.WORKSHOP_ARTIFACT_DISPLAY_IDS,
        )
        for spec in (progression, artifact):
            self.assertTrue(spec.is_formula_store)
            self.assertEqual(
                len(spec.items),
                SYNTHESIS.MAX_SHOP_ITEMS,
            )
        self.assertIn(
            display_id_for("ratf"),
            progression.display_items,
        )
        self.assertNotIn(
            display_id_for("ratf"),
            artifact.display_items,
        )
        self.assertIn(
            display_id_for("I104"),
            artifact.display_items,
        )
        self.assertEqual(
            {
                ident
                for spec in specs
                for ident in spec.display_items
            },
            set(SYNTHESIS.WORKSHOP_DISPLAY_ITEM_IDS),
        )

    def test_static_shop_units_use_expected_build_and_stock_layout(
        self,
    ) -> None:
        self.assertTrue(
            set(SYNTHESIS.WORKSHOP_UNIT_IDS).issubset(self.units)
        )
        for spec in SYNTHESIS.WORKSHOP_SHOP_SPECS:
            entry = self.units[spec.unit_id]
            fields_map = fields(entry)
            self.assertEqual(entry["old"], "nfrm")
            self.assertEqual(fields_map["unam"], spec.name)
            self.assertEqual(fields_map["utip"], spec.name)
            self.assertEqual(fields_map["utub"], spec.description)
            self.assertNotIn("库存", fields_map["utub"])
            self.assertNotIn("静态配置", fields_map["utub"])
            self.assertEqual(
                fields_map["usei"],
                ",".join(spec.items),
            )
            self.assertEqual(fields_map["uabi"], "Aneu,Apit")
            self.assertNotIn(
                "Avul",
                str(fields_map["uabi"]).split(","),
            )
            self.assertIn(
                "Mechanical",
                str(fields_map["utyp"]).split(","),
            )
            self.assertEqual(fields_map["umdl"], spec.model)
            self.assertEqual(fields_map["uico"], spec.icon)
            self.assertEqual(
                fields_map["usca"],
                spec.model_scale,
            )
            self.assertEqual(
                fields_map["uhpm"],
                spec.max_hp,
            )
            self.assertEqual(
                fields_map["upat"],
                spec.pathing_texture,
            )
            self.assertEqual(
                fields_map["ucol"],
                spec.collision_size,
            )
            self.assertEqual(fields_map["upar"], "")
            self.assertEqual(
                fields_map["upap"],
                SYNTHESIS.WORKSHOP_PREVENT_PLACEMENT,
            )
            for unit_stock in ("usit", "usma", "usrg", "usst"):
                self.assertNotIn(unit_stock, fields_map)
            self.assertNotIn("ussc", fields_map)

    def test_planner_uses_native_peon_build_list(self) -> None:
        planner = self.units[SYNTHESIS.WORKSHOP_PLANNER_UNIT_ID]
        self.assertEqual(planner["old"], "hpea")
        fields_map = fields(planner)
        self.assertEqual(
            fields_map["ubui"],
            ",".join(SYNTHESIS.WORKSHOP_UNIT_IDS),
        )
        self.assertIn("Peon", str(fields_map["utyp"]).split(","))
        self.assertIn("Avul", str(fields_map["uabi"]).split(","))
        self.assertEqual(fields_map["umvs"], 522)

    def test_formula_quest_description_contains_all_wings(self) -> None:
        description = SYNTHESIS.render_formula_quest_description(
            self.recipes
        )
        self.assertIn("四翼合成公式", description)
        for output_id, name, _icon in SYNTHESIS.WING_OUTPUT_SPECS:
            self.assertIn(name, description)
        for recipe in SYNTHESIS.artifact_recipes(self.recipes):
            for ingredient in recipe.inputs:
                self.assertIn(
                    SYNTHESIS.MATERIAL_NAMES[ingredient.item_id],
                    description,
                )
        self.assertNotIn("×1", description)

    def test_display_tooltips_only_show_name_and_materials(self) -> None:
        for recipe in self.recipes:
            display_fields = fields(
                self.items[display_id_for(recipe.output_id)]
            )
            if recipe.output_id in SYNTHESIS.FORMULA_DISPLAY_SPECS:
                display_name = SYNTHESIS.FORMULA_DISPLAY_SPECS[
                    recipe.output_id
                ][1]
            else:
                display_name = next(
                    name
                    for ident, name, _icon
                    in SYNTHESIS.WING_OUTPUT_SPECS
                    if ident == recipe.output_id
                )
            materials = "+".join(
                SYNTHESIS.MATERIAL_NAMES[ingredient.item_id]
                + ("" if ingredient.count == 1 else "×%d" % ingredient.count)
                for ingredient in recipe.inputs
            )
            if recipe.output_id in {"rat9", "ratc", "ratf"}:
                expected = materials + "→" + display_name
            else:
                expected = display_name + "|n|n" + materials
            self.assertEqual(display_fields["unam"], display_name)
            self.assertEqual(display_fields["utip"], display_name)
            self.assertEqual(display_fields["utub"], expected)
            self.assertEqual(display_fields["ides"], expected)
            self.assertNotIn(" + ", expected)
            self.assertNotIn("×1", expected)
            self.assertNotIn("仅供展示", expected)
            self.assertNotIn("合成方式", expected)

        claw_expected = {
            "rat9": "攻击之爪+4×2→攻击之爪+8",
            "ratc": "攻击之爪+8×2→攻击之爪+12",
            "ratf": "攻击之爪+12×2→攻击之爪+15",
        }
        for output_id, expected in claw_expected.items():
            display_fields = fields(
                self.items[display_id_for(output_id)]
            )
            self.assertEqual(display_fields["utub"], expected)
            self.assertEqual(display_fields["ides"], expected)

    def test_equipment_names_drop_redundant_stat_suffixes(self) -> None:
        expected_names = {
            "bgst": "巨人力量腰带",
            "belv": "奎尔萨拉斯之靴",
            "ciri": "法师长袍",
            "ckng": "列王之冠",
        }
        for item_id, expected_name in expected_names.items():
            self.assertEqual(
                SYNTHESIS.FORMULA_DISPLAY_SPECS[item_id][1],
                expected_name,
            )
            self.assertEqual(
                SYNTHESIS.MATERIAL_NAMES[item_id],
                expected_name,
            )
        self.assertEqual(
            SYNTHESIS.MATERIAL_NAMES["ratf"],
            "攻击之爪+15",
        )
        self.assertEqual(
            SYNTHESIS.MATERIAL_NAMES["rde4"],
            "防护之戒+5",
        )

    def test_formula_names_follow_target_client_catalog(self) -> None:
        reforged = SYNTHESIS.load_standard_item_names("reforged")
        classic = SYNTHESIS.load_standard_item_names("classic")
        self.assertEqual(reforged["rde2"], "防护之戒+3")
        self.assertEqual(classic["rde2"], "守护指环 +3")
        classic_items = {
            str(entry["new"]): entry
            for entry in TALENT.build_item_entries(
                artifact_contract=True,
                item_synthesis=True,
                standard_item_names=classic,
            )
        }
        ring_plus_four = fields(classic_items["I207"])
        self.assertEqual(ring_plus_four["unam"], "守护指环 +4")
        self.assertEqual(
            ring_plus_four["utub"],
            "守护指环 +4|n|n守护指环 +3×2",
        )
        self.assertEqual(
            fields(classic_items["I202"])["unam"],
            "巨人力量腰带",
        )

    def test_shop_item_stock_fields_override_engine_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            item_path = root / "talent.w3t"
            unit_path = root / "talent.w3u"
            TALENT.write_talent_objects(
                root / "talent.w3a",
                item_path,
                root / "talent.w3h",
                item_synthesis=True,
                unit_path=unit_path,
            )
            SYNTHESIS.patch_shop_item_stock(item_path)
            data = item_path.read_bytes()
        _version, entries, _consumed = DOBJ.read_objects_bytes(
            data,
            False,
            fname="talent.w3t",
            with_end=True,
        )

        def find(ident: str) -> dict[object, object]:
            for _table, old, new, mods in entries:
                if (
                    new.replace("\0", "") == ident
                    or (
                        not new.replace("\0", "")
                        and old.replace("\0", "") == ident
                    )
                ):
                    return {
                        mod[0]: mod[4]
                        for mod in mods
                    }
            self.fail("missing item stock override: " + ident)

        purchased_items = {
            ident
            for spec in SYNTHESIS.WORKSHOP_SHOP_SPECS
            for ident in spec.purchase_items
        }
        self.assertIn(SYNTHESIS.STONE_ITEM_ID, purchased_items)
        for ident in sorted(purchased_items):
            stock = find(ident)
            self.assertEqual(stock.get("isto"), 1)
            self.assertEqual(stock.get("isit"), 1)
            self.assertEqual(stock.get("istr"), 1)
            self.assertEqual(stock.get("isst"), 0)
        for ident in SYNTHESIS.WORKSHOP_DISPLAY_ITEM_IDS:
            stock = find(ident)
            self.assertEqual(stock.get("isto"), 0)
            self.assertEqual(stock.get("isit"), 0)
            self.assertEqual(stock.get("istr"), 0)
            self.assertEqual(stock.get("isst"), 0)

    def test_workshop_core_is_discoverable_by_additem_name(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ability_path = root / "talent.w3a"
            item_path = root / "talent.w3t"
            buff_path = root / "talent.w3h"
            unit_path = root / "talent.w3u"
            TALENT.write_talent_objects(
                ability_path,
                item_path,
                buff_path,
                item_synthesis=True,
                unit_path=unit_path,
            )
            item_names = ITEM_BROWSER.object_names(item_path, "w3t")
            ability_names = ITEM_BROWSER.object_names(
                ability_path,
                "w3a",
            )
            unit_names = ITEM_BROWSER.object_names(unit_path, "w3u")
        self.assertIn("神器工坊部署核心", item_names.values())
        self.assertIn("天赋重修之书", item_names.values())
        self.assertIn("选择工坊规划师", ability_names.values())
        self.assertIn("初级物品工坊", unit_names.values())
        self.assertIn("工坊规划师", unit_names.values())
        map_script = (
            INJECTOR / "port_alas_jass_map.py"
        ).read_text(encoding="utf-8")
        self.assertIn("extra_object_items=extra_object_items", map_script)
        self.assertIn('("w3a", "w3t", "w3h", "w3u")', map_script)
        offline_core = (
            ROOT / "tools" / "alas-offline" / "offline_core.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            '"w3u=" + str(talent_bundle.unit_object)',
            offline_core,
        )

    def test_jass_map_browser_keeps_extra_workshop_items(self) -> None:
        source = (
            ROOT / "maps" / "port" / "lost_temple_30"
            / "LostTempleLV_BladeMaster30.w3x"
        )
        self.assertTrue(source.is_file())
        config_name = "wings_config_forsaken_301"
        config = importlib.import_module(config_name)
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            TALENT.write_talent_objects(
                work / "talent.w3a",
                work / "talent.w3t",
                work / "talent.w3h",
                item_synthesis=True,
            )
            extra_items = list(
                ITEM_BROWSER.object_names(
                    work / "talent.w3t",
                    "w3t",
                ).items()
            )
            browser = WINGS_PORT.prepare_item_browser(
                str(work),
                config_name,
                config,
                str(source),
                extra_object_items=extra_items,
            )
            browser_bytes = (
                Path(browser) / "f.j"
            ).read_bytes()
        match = re.search(
            rb"set ib_itemList\[(\d+)\] = 'I1FA'",
            browser_bytes,
        )
        self.assertIsNotNone(match)
        assert match is not None
        index = match.group(1).decode("ascii")
        self.assertIn(
            (
                'set ib_itemName[%s] = "神器工坊部署核心"'
                % index
            ).encode("utf-8"),
            browser_bytes,
        )
        self.assertIn(
            "神器工坊部署核心".encode("gbk"),
            browser_bytes,
        )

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

    def test_generated_ids_are_free_in_local_lost_temple_source(self) -> None:
        source = (
            ROOT / "maps" / "port" / "lost_temple_30"
            / "LostTempleLV_BladeMaster30.w3x"
        )
        self.assertTrue(source.is_file())
        generated = {
            SYNTHESIS.STONE_ABILITY_ID,
            SYNTHESIS.STONE_ITEM_ID,
            SYNTHESIS.TALENT_RETRAIN_ABILITY_ID,
            SYNTHESIS.TALENT_RETRAIN_ITEM_ID,
            SYNTHESIS.WORKSHOP_CORE_ITEM_ID,
            SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID,
            SYNTHESIS.WORKSHOP_PLANNER_UNIT_ID,
            *SYNTHESIS.WORKSHOP_UNIT_IDS,
            *SYNTHESIS.WORKSHOP_DISPLAY_ITEM_IDS,
        }
        archive = W.MPQArchive(str(source))
        try:
            ability_data = archive.read_file("war3map.w3a") or b""
            item_data = archive.read_file("war3map.w3t") or b""
            unit_data = archive.read_file("war3map.w3u") or b""
        finally:
            archive.close()
        used: set[str] = set()
        for data, is_ability, ext in (
            (ability_data, True, "war3map.w3a"),
            (item_data, False, "war3map.w3t"),
            (unit_data, False, "war3map.w3u"),
        ):
            if not data:
                continue
            _, entries, _ = DOBJ.read_objects_bytes(
                data,
                is_ability,
                fname=ext,
                with_end=True,
            )
            used.update(
                entry[2].replace("\0", "")
                for entry in entries
            )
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
