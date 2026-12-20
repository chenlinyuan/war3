from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

import sys


APP = Path(__file__).resolve().parents[1]
ROOT = APP.parents[1]
sys.path.insert(0, str(APP))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(
    0,
    str(ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"),
)

import classic_artifacts as ARTIFACTS  # noqa: E402
import classic_build as BUILD  # noqa: E402
import classic_shops as SHOPS  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import synthesis as SYNTHESIS  # noqa: E402
import war3mpq as W  # noqa: E402


SOURCE = ROOT / "maps" / "TwistedMeadows" / "(4)TwistedMeadows.w3x"


def item_entry(path: Path, ident: str):
    _version, entries = ITEM.read_objects_from_path(path, "w3t")
    for entry in entries:
        new_id = entry[2].replace("\0", "")
        old_id = entry[1].replace("\0", "")
        if new_id == ident or (not new_id and old_id == ident):
            return entry
    raise AssertionError("%s missing from %s" % (ident, path))


class ClassicShopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not SOURCE.is_file():
            raise unittest.SkipTest("TwistedMeadows fixture is missing")

    def test_recipes_use_only_classic_catalog_items(self) -> None:
        recipes = SHOPS.classic_recipes()
        specs = SHOPS.classic_shop_specs()
        names = SHOPS.classic_item_names()
        SHOPS.validate_classic_catalog(recipes, specs, names)

        self.assertEqual(len(recipes), 20)
        self.assertEqual(len(specs), 6)
        self.assertEqual(
            [spec.name for spec in specs],
            [
                "初级宝库",
                "中级宝库",
                "高级宝库",
                "终极宝库",
                "进阶配方宝库",
                "神器合成宝库",
            ],
        )
        self.assertEqual(
            [spec.description for spec in specs],
            [
                "出售初级物品。",
                "出售中级物品与六种宝珠。",
                "出售高级物品。",
                "出售终极物品与各类书籍。",
                "出售秘石并展示进阶配方。",
                "出售秘石并展示神器配方。",
            ],
        )
        input_ids = {
            ingredient.item_id
            for recipe in recipes
            for ingredient in recipe.inputs
        }
        self.assertNotIn("war2", input_ids)
        self.assertIn("ward", input_ids)
        self.assertEqual(
            set(SYNTHESIS.CUSTOM_OUTPUT_IDS),
            {recipe.output_id for recipe in recipes if recipe.unique_output},
        )
        purchased = {
            ident
            for spec in specs
            for ident in spec.purchase_items
        }
        self.assertNotIn("war2", purchased)
        self.assertIn("ward", purchased)
        self.assertNotIn(SYNTHESIS.TALENT_RETRAIN_ITEM_ID, purchased)
        self.assertEqual(names["rat6"], "攻击之爪+6")
        self.assertEqual(names["rat9"], "攻击之爪+9")
        rat9 = next(
            recipe for recipe in recipes
            if recipe.output_id == "rat9"
        )
        self.assertEqual(
            SYNTHESIS.render_display_item_tooltip(
                recipes,
                "rat9",
                names,
            ),
            "攻击之爪+6×2→攻击之爪+9",
        )
        self.assertEqual(
            rat9.label,
            "攻击之爪+6×2→攻击之爪+9",
        )
        self.assertEqual(
            SYNTHESIS.render_display_item_tooltip(
                recipes,
                "I104",
                names,
            ),
            "列王之冠+火焰风衣+速度之靴+毁灭之角+风暴狮角",
        )

    def test_shop_script_has_no_reforged_or_talent_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            script_dir = SHOPS.prepare_shop_script(Path(temp_name))
            self.assertEqual(
                SHOPS.shop_script_failures(script_dir),
                [],
            )
            combined = "".join(
                (script_dir / name).read_text(encoding="utf-8")
                for name in ("g.j", "f.j", "m.j")
            )
            for forbidden in (
                "Blz",
                "ConvertLoadoutSlot",
                "UnitItemInBagSlot",
                "TT_",
                "I210",
                "A1D2",
                "ACS_OnShopItemSold",
                "EVENT_PLAYER_UNIT_SELL_ITEM",
            ):
                self.assertNotIn(forbidden, combined)
            self.assertIn("set ACS_RECIPE_COUNT = 20", combined)
            self.assertIn(
                "|cffffcc00additem 宝库部署核心|r",
                combined,
            )
            self.assertIn(
                "使用宝库部署核心选中宝库规划师。",
                combined,
            )
            self.assertIn(
                "在规划师的建造栏选择所需宝库并放置到空地。",
                combined,
            )
            self.assertIn("'ward'", combined)
            self.assertNotIn("'war2'", combined)

    def test_shop_payload_uses_packaged_layout(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            frozen_root = Path(temp_name) / "_internal"
            expected = (
                frozen_root
                / "tools"
                / "alas-classic"
                / "payload"
                / "shops"
            )
            expected.mkdir(parents=True)
            self.assertEqual(
                SHOPS.shop_payload_dir(frozen_root),
                expected,
            )

    def test_formula_quest_explains_how_to_build_workshops(self) -> None:
        description = SHOPS.render_formula_quest_description(
            SHOPS.classic_recipes(),
            SHOPS.classic_item_names(),
        )
        self.assertIn(
            "背包中没有宝库部署核心时，选中英雄后输入 "
            "|cffffcc00additem 宝库部署核心|r。",
            description,
        )
        self.assertIn(
            "使用宝库部署核心选中宝库规划师。",
            description,
        )
        self.assertIn(
            "在规划师的建造栏选择所需宝库并放置到空地。",
            description,
        )
        self.assertLess(
            description.index("additem 宝库部署核心"),
            description.index("使用宝库部署核心"),
        )
        self.assertNotIn("\r", description)
        self.assertNotIn("\n", description)

    def test_bundle_object_contracts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            bundle = ARTIFACTS.build_bundle(
                SOURCE,
                Path(temp_name),
                include_wings=True,
                include_hand=False,
                include_frostmourne=False,
                include_terminals=False,
                include_shops=True,
            )
            self.assertIsNotNone(bundle.shop_script_dir)
            self.assertEqual(
                SHOPS.shop_script_failures(bundle.shop_script_dir),
                [],
            )
            item_path = bundle.object_files["w3t"]
            stone = {
                mod[0]: mod[4]
                for mod in item_entry(item_path, "I10F")[3]
            }
            self.assertEqual(stone["iabi"], b"A1D1")
            self.assertEqual(stone["icid"], b"A1D1")
            self.assertEqual(stone["isto"], 1)
            core = {
                mod[0]: mod[4]
                for mod in item_entry(item_path, "I1FA")[3]
            }
            self.assertEqual(core["iabi"], b"A1FA")
            self.assertEqual(core["icid"], b"A1FA")
            self.assertEqual(
                core["unam"],
                "|cffff8c00宝库部署核心|r".encode("utf-8"),
            )
            self.assertEqual(
                core["utip"],
                "宝库部署核心".encode("utf-8"),
            )
            self.assertEqual(
                core["utub"],
                "使用后选中本玩家的宝库规划师，没有时会在英雄身边创建一名。".encode("utf-8"),
            )
            self.assertEqual(
                core["iico"],
                r"ReplaceableTextures\CommandButtons\BTNPeasant.blp".encode("utf-8"),
            )
            for ident in SHOPS.WORKSHOP_DISPLAY_ITEM_IDS:
                fields = {
                    mod[0]: mod[4]
                    for mod in item_entry(item_path, ident)[3]
                }
                self.assertEqual(fields["iabi"], b"")
                self.assertEqual(fields["isto"], 0)
                text = fields["utub"].decode("utf-8")
                self.assertNotIn("war2", text)
                self.assertNotRegex(text, r"\S +[+\-×]\d")
                self.assertNotRegex(text, r"[+\-×] +\d")

            _version, units = ITEM.read_objects_from_path(
                bundle.object_files["w3u"],
                "w3u",
            )
            by_id = {
                entry[2].replace("\0", ""): {
                    mod[0]: mod[4] for mod in entry[3]
                }
                for entry in units
            }
            self.assertEqual(by_id["hBF0"]["ubui"], b"hBFA,hBFB,hBFD,hBFE,hBF9,hBFF")
            self.assertEqual(
                by_id["hBF0"]["unam"],
                "宝库规划师".encode("utf-8"),
            )
            self.assertEqual(
                by_id["hBF0"]["utub"],
                "选择原版建造命令放置宝库。".encode("utf-8"),
            )
            self.assertEqual(
                by_id["hBF0"]["uico"],
                r"ReplaceableTextures\CommandButtons\BTNPeasant.blp".encode("utf-8"),
            )
            for spec in SHOPS.classic_shop_specs():
                fields = by_id[spec.unit_id]
                self.assertNotIn("umdl", fields)
                self.assertNotIn("ussc", fields)
                self.assertNotIn("usnd", fields)
                self.assertNotIn("ushb", fields)
                self.assertEqual(fields["uabi"], b"Aneu,Apit")
                for field_id in (
                    "uaen",
                    "uwu1",
                    "uwu2",
                    "ua1b",
                    "ua2b",
                    "uacq",
                ):
                    self.assertEqual(
                        fields[field_id],
                        0,
                        (spec.unit_id, field_id),
                    )
                self.assertEqual(fields["upap"], b"unbuildable")
                self.assertEqual(
                    fields["usei"],
                    ",".join(spec.items).encode("utf-8"),
                )
                self.assertEqual(
                    fields["umki"],
                    fields["usei"],
                )
                self.assertEqual(fields["umvt"], b"none")
                for field_id in ("umvs", "umas", "umis", "umvr"):
                    self.assertEqual(
                        fields[field_id],
                        0,
                        (spec.unit_id, field_id),
                    )

    def test_full_classic_shop_build(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            output = temp / "TwistedMeadows_classic.w3x"
            report = BUILD.build(
                SOURCE,
                output,
                temp / "work",
                include_wings=True,
                include_hand=False,
                include_frostmourne=False,
                include_terminals=False,
                include_shops=True,
                run_doctor=False,
            )
            self.assertTrue(output.is_file())
            self.assertEqual(
                report.script_bytes,
                len(BUILD._script_bytes(output)[1]),
            )
            BUILD._validate_objects(
                output,
                include_wings=True,
                include_hand=False,
                include_frostmourne=False,
                include_terminals=False,
                include_shops=True,
            )
            BUILD._validate_script(
                output,
                temp / "work",
                include_shops=True,
            )

            archive = W.MPQArchive(str(output))
            try:
                script = archive.read_file("war3map.j") or b""
                w3t = archive.read_file("war3map.w3t") or b""
            finally:
                archive.close()
            self.assertIn(b"function ACS_Init takes nothing returns nothing", script)
            self.assertNotIn(b"ACS_MSG_MENU_OPENED", script)
            self.assertNotIn("宝库建造".encode("utf-8"), script)
            self.assertNotIn(b"TT_", script)
            self.assertNotIn(b"Blz", script)

            merged_item = temp / "merged.w3t"
            merged_item.write_bytes(w3t)
            _version, entries = ITEM.read_objects_from_path(
                merged_item,
                "w3t",
            )
            self.assertFalse(
                any(
                    "war2" in (
                        entry[1].replace("\0", ""),
                        entry[2].replace("\0", ""),
                    )
                    for entry in entries
                )
            )
            ward = {
                mod[0]: mod[4]
                for mod in item_entry(merged_item, "ward")[3]
            }
            self.assertEqual(
                (ward["isto"], ward["isit"], ward["istr"], ward["isst"]),
                (1, 1, 1, 0),
            )
            self.assertEqual(ward["ureq"], b"")
            orb = {
                mod[0]: mod[4]
                for mod in item_entry(
                    merged_item,
                    "ofir",
                )[3]
            }
            self.assertEqual(orb["ureq"], b"")
            display = {
                mod[0]: mod[4]
                for mod in item_entry(merged_item, "I1FB")[3]
            }
            self.assertEqual(
                (
                    display["isto"],
                    display["isit"],
                    display["istr"],
                    display["isst"],
                ),
                (0, 0, 0, 0),
            )

    def test_shops_require_wings(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            with self.assertRaisesRegex(RuntimeError, "require"):
                ARTIFACTS.build_bundle(
                    SOURCE,
                    Path(temp_name),
                    include_wings=False,
                    include_hand=False,
                    include_frostmourne=False,
                    include_terminals=False,
                    include_shops=True,
                )


if __name__ == "__main__":
    unittest.main()
