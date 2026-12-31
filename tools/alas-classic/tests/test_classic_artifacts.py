from __future__ import annotations

import re
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
import port_item_skill_campaign as ITEM  # noqa: E402
import port_wings as WINGS  # noqa: E402


SOURCE = ROOT / "maps" / "TwistedMeadows" / "(4)TwistedMeadows.w3x"


def mdx_with_sequences(*entries: object) -> bytes:
    records = []
    for entry in entries:
        if isinstance(entry, str):
            name = entry
            duration_ms = 1000
            non_looping = True
        else:
            name, duration_ms, non_looping = entry
        encoded = name.encode("latin1")
        record = bytearray(
            encoded + b"\0" * (80 - len(encoded)) + b"\0" * 52
        )
        struct.pack_into("<II", record, 80, 0, int(duration_ms))
        struct.pack_into(
            "<I",
            record,
            92,
            1 if non_looping else 0,
        )
        records.append(bytes(record))
    body = b"".join(records)
    return b"MDLXSEQS" + struct.pack("<I", len(body)) + body


def fields(path: Path, extension: str, ident: str) -> dict:
    _version, entries = ITEM.read_objects_from_path(path, extension)
    for _table, _old, new, mods in entries:
        if new.replace("\0", "") == ident:
            return {mod[0]: mod[4] for mod in mods}
    raise AssertionError("%s missing from %s" % (ident, path))


class ClassicArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not SOURCE.is_file():
            raise unittest.SkipTest("TwistedMeadows fixture is missing")

    def test_runtime_has_no_reforged_apis_and_compiles(self) -> None:
        payload = APP / "payload" / "artifacts"
        text = (payload / "f.j").read_text(encoding="utf-8")
        self.assertIn(
            'war3campImported\\\\IceStompRaised.mdx',
            text,
        )
        for forbidden in BUILD.FORBIDDEN_RUNTIME:
            self.assertNotIn(forbidden, text)
        result = BUILD._run(
            [
                sys.executable,
                ROOT / "tools" / "war3map-injector" / "validate_dir.py",
                payload,
            ],
            allow_failure=True,
        )
        (payload / "_combined.j").unlink(missing_ok=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_classic_wing_copy_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            bundle = ARTIFACTS.build_bundle(
                SOURCE,
                Path(temp_name),
                include_wings=True,
                include_hand=False,
                include_frostmourne=False,
                include_terminals=False,
                include_shops=False,
            )
            _version, entries = ITEM.read_objects_from_path(
                bundle.object_files["w3t"],
                "w3t",
            )
            by_id = {
                entry[2].replace("\0", ""): {
                    mod[0]: mod[4] for mod in entry[3]
                }
                for entry in entries
            }
            active_names = {
                "I100": "主动·暗影庇护",
                "I101": "主动·群体传送",
                "I102": "主动·闪烁",
                "I104": "主动·灰烬雷暴",
            }
            for ident in ("I100", "I101", "I102", "I104"):
                fields = by_id[ident]
                tooltip = fields["utub"].decode("utf-8")
                description = fields["ides"].decode("utf-8")
                self.assertEqual(tooltip, description)
                self.assertEqual(fields["icla"], b"Artifact")
                self.assertTrue(tooltip.startswith("|cffff8c00神器|r|n|n"))
                self.assertEqual(tooltip.count("|cffff8c00神器|r"), 1)
                self.assertNotIn("\r", tooltip)
                self.assertNotIn("\n", tooltip)
                self.assertNotIn("\\n", tooltip)
                self.assertNotIn("|n|n|n", tooltip)
                self.assertEqual(
                    len(re.findall(r"\|c[0-9a-fA-F]{8}", tooltip)),
                    tooltip.count("|r"),
                )
                self.assertIn("|cff66ccff" + active_names[ident], tooltip)
                blue = re.search(
                    r"\|cff66ccff(.*?)\|r",
                    tooltip,
                    re.DOTALL,
                )
                self.assertIsNotNone(blue)
                assert blue is not None
                self.assertNotIn("|n", blue.group(1))
                self.assertNotIn("冷却", blue.group(1))
                self.assertNotIn("耗魔", blue.group(1))
                for passive in re.findall(
                    r"\|cff5ddf26(.*?)\|r",
                    tooltip,
                    re.DOTALL,
                ):
                    self.assertNotIn("|n", passive)
                self.assertIn("|n|n|cffffcc00", tooltip)
                self.assertTrue(tooltip.endswith("|r"))
                self.assertNotRegex(
                    tooltip,
                    r"[\u4e00-\u9fff%)）] +[+\-×0-9]",
                )
                self.assertNotRegex(
                    tooltip,
                    r"[+\-×0-9] +[\u4e00-\u9fff]",
                )

            demon = by_id["I102"]["utub"].decode("utf-8")
            self.assertIn("主动·闪烁：瞬间移动到最远1300的位置。", demon)
            self.assertIn(
                "恶魔以阴影为翼，瞬息之间越过战场。",
                demon,
            )
            self.assertNotIn("天神下凡", demon)

            _version, abilities = ITEM.read_objects_from_path(
                bundle.object_files["w3a"],
                "w3a",
            )
            blink = next(
                entry for entry in abilities
                if entry[2].replace("\0", "") == "W024"
            )
            blink_fields = {
                mod[0]: mod[4] for mod in blink[3]
            }
            self.assertEqual(blink_fields["anam"], "闪烁".encode())
            self.assertEqual(blink_fields["acdn"], 12.0)
            self.assertNotIn("冷却", blink_fields["aub1"].decode("utf-8"))

    def test_helper_runner_survives_windowed_stdout_none(self) -> None:
        with mock.patch.object(sys, "stdout", None):
            code = BUILD._safe_wing_run(
                [sys.executable, "-c", "print('windowed-ok')"]
            )
        self.assertEqual(code, 0)

    def test_warglaive_tree_registry_uses_map_object_inheritance(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            object_path = Path(temp_name) / "war3map.w3b"
            ARTIFACTS._write_entries(
                object_path,
                "w3b",
                [
                    (
                        1,
                        "LTlt",
                        "X001",
                        (),
                    ),
                    (
                        1,
                        "LTlt",
                        "X002",
                        (
                            ARTIFACTS._string(
                                "btar",
                                "ground",
                            ),
                        ),
                    ),
                ],
            )
            inherited = BUILD._apply_tree_object_data(
                {"LTlt"},
                object_path.read_bytes(),
            )
            self.assertIn("X001", inherited)
            self.assertNotIn("X002", inherited)

            building_path = Path(temp_name) / "war3map.w3u"
            ARTIFACTS._write_entries(
                building_path,
                "w3u",
                [
                    (
                        1,
                        "hhou",
                        "X101",
                        (
                            ARTIFACTS._string(
                                "upat",
                                r"PathTextures\8x8SimpleSolid.tga",
                            ),
                        ),
                    ),
                ],
            )
            buildings = BUILD._apply_building_object_data(
                {"hhou": (4, 4)},
                building_path.read_bytes(),
            )
            self.assertEqual(buildings["X101"], (8, 8))

        tree_types = BUILD.detect_tree_types(SOURCE)
        self.assertIn("ATtr", tree_types)
        self.assertIn("LTlt", tree_types)
        building_sizes = BUILD.detect_building_sizes(SOURCE)
        self.assertEqual(building_sizes.get("hhou"), (4, 4))
        self.assertEqual(building_sizes.get("htow"), (16, 16))

        with tempfile.TemporaryDirectory() as temp_name:
            bundle = ARTIFACTS.build_bundle(
                SOURCE,
                Path(temp_name),
            )
            generated, generated_buildings = (
                BUILD.prepare_warglaive_map_data(
                    SOURCE,
                    bundle,
                )
            )
            script = (bundle.script_dir / "f.j").read_text(
                encoding="utf-8",
            )
            self.assertIn(
                "set AC_WGL_TREE_TYPE_COUNT = %d" % len(generated),
                script,
            )
            self.assertIn(
                "set AC_WGL_TREE_TYPES[0] = %d"
                % BUILD._rawcode_integer(generated[0]),
                script,
            )
            self.assertIn(
                "set AC_WGL_BUILDING_TYPE_COUNT = %d"
                % len(generated_buildings),
                script,
            )
            first_building = sorted(generated_buildings)[0]
            self.assertIn(
                "set AC_WGL_BUILDING_TYPES[0] = %d"
                % BUILD._rawcode_integer(first_building),
                script,
            )
            hhou_index = sorted(generated_buildings).index("hhou")
            self.assertIn(
                "set AC_WGL_BUILDING_WIDTHS[%d] = 4" % hhou_index,
                script,
            )
            self.assertIn(
                "set AC_WGL_BUILDING_HEIGHTS[%d] = 4" % hhou_index,
                script,
            )
            dummy_map = dict(
                re.findall(
                    r"call SaveInteger\(AC_RT_DUMMY_HT, "
                    r"'([^']+)', 0, '([^']+)'\)",
                    script,
                )
            )
            self.assertGreaterEqual(len(dummy_map), 80)
            self.assertIn("Hmkg", dummy_map)
            animations = dict(
                re.findall(
                    r'call SaveStr\(AC_RT_DUMMY_HT, '
                    r'\'([^\']+)\', 2, "([^"]+)"\)',
                    script,
                )
            )
            for hero_id, dummy_id in dummy_map.items():
                unit_fields = fields(
                    bundle.object_files["w3u"],
                    "w3u",
                    dummy_id,
                )
                self.assertIn(b"Aloc", unit_fields["uabi"])
                self.assertIn(b"Avul", unit_fields["uabi"])
                self.assertEqual(unit_fields.get("umvt"), b"hover")
                animation = animations[hero_id]
                self.assertNotEqual(animation, "walk")
                self.assertTrue(
                    animation.startswith("spell")
                    or animation.startswith("attack slam")
                    or animation.startswith("attack splash"),
                    animation,
                )
            self.assertIn("n100", {
                entry[2].replace("\0", "")
                for entry in ITEM.read_objects_from_path(
                    bundle.object_files["w3u"],
                    "w3u",
                )[1]
            })

    def test_classic_charge_animation_prefers_spell_then_attack(
        self,
    ) -> None:
        self.assertEqual(
            BUILD._classic_charge_animation_from_mdx(
                mdx_with_sequences(
                    ("walk", 800, False),
                    ("spell", 1200, True),
                    ("attack slam", 1000, True),
                )
            ),
            "spell",
        )
        self.assertEqual(
            BUILD._classic_charge_animation_from_mdx(
                mdx_with_sequences(
                    ("walk", 800, False),
                    ("attack splash", 1000, True),
                )
            ),
            "attack splash",
        )
        self.assertEqual(
            BUILD._classic_charge_animation_from_mdx(
                mdx_with_sequences(("walk", 800, False))
            ),
            "attack slam",
        )
        self.assertEqual(
            BUILD._classic_charge_animation_from_mdx(
                mdx_with_sequences(
                    ("spell", 1200, True),
                    ("spell alternate", 900, True),
                    ("attack slam", 1000, True),
                ),
                True,
            ),
            "spell alternate",
        )

    def test_warglaive_only_bundle_keeps_stun_dummy(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            bundle = ARTIFACTS.build_bundle(
                SOURCE,
                Path(temp_name),
                include_wings=False,
                include_hand=False,
                include_frostmourne=False,
                include_warglaive=True,
                include_terminals=False,
                include_shops=False,
            )
            unit_file = bundle.object_files["w3u"]
            dummy = fields(
                unit_file,
                "w3u",
                "n100",
            )
            self.assertIn(b"Aloc", dummy["uabi"])
            self.assertIn(b"Avul", dummy["uabi"])

    def test_warglaive_skill_only_bundle_supports_addskill(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            bundle = ARTIFACTS.build_bundle(
                SOURCE,
                Path(temp_name),
                standalone_warglaive_skill=True,
            )
            self.assertTrue(bundle.standalone_warglaive_skill)
            self.assertNotIn("w3t", bundle.object_files)
            self.assertEqual(
                bundle.skill_names.get("A113"),
                "\u96f7\u9706\u51b2\u950b",
            )
            _version, entries = ITEM.read_objects_from_path(
                bundle.object_files["w3a"],
                "w3a",
            )
            by_id = {
                entry[2].replace("\0", ""): entry
                for entry in entries
            }
            for ident in ("A110", "A111"):
                self.assertNotIn(ident, by_id)
            for ident in (
                "A113",
                "A116",
                "A117",
                "A11A",
                "A1C0",
                "A1C1",
                "A1C2",
            ):
                self.assertIn(ident, by_id)
            charge = {
                mod[0]: mod[4]
                for mod in by_id["A113"][3]
            }
            self.assertEqual(charge["aite"], 0)
            self.assertEqual(charge["aani"], b"attack")
            self.assertEqual(charge["acdn"], 5.0)
            self.assertEqual(
                charge["anam"],
                "\u96f7\u9706\u51b2\u950b".encode("utf-8"),
            )
            dummy = fields(
                bundle.object_files["w3u"],
                "w3u",
                "n100",
            )
            self.assertIn(b"Aloc", dummy["uabi"])
            self.assertIn(b"Avul", dummy["uabi"])

    def test_warglaive_skill_only_map_registers_addskill(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            output = temp / "skill_only.w3x"
            work = temp / "work"
            report = BUILD.build(
                SOURCE,
                output,
                work,
                standalone_warglaive_skill=True,
                run_doctor=False,
            )
            self.assertEqual(report.item_count, 0)
            self.assertNotIn("war3map.w3t", report.object_files)
            browser = (
                work / "item-browser" / "f.j"
            ).read_bytes()
            self.assertIn(b"IB_ParseAddSkill", browser)
            self.assertIn(b'"addskill", false', browser)
            self.assertIn(b"A113", browser)
            extras = (work / "_skillids_extra.txt").read_text(
                encoding="utf-8",
            )
            self.assertIn(
                "A113\t\u96f7\u9706\u51b2\u950b",
                extras,
            )
            _name, script = BUILD._script_bytes(output)
            self.assertIn(
                b"call IB_ParseAddSkill(p, arg)",
                script,
            )
            self.assertNotIn(b"Blz", script)

    def test_portable_spec_contains_every_wing_model_source(self) -> None:
        spec = (APP / "ALAS-Classic.spec").read_text(encoding="utf-8")
        missing = [
            source
            for source, _internal in WINGS.WING_MODELS
            if ('"%s"' % source) not in spec
        ]
        self.assertEqual(missing, [])
        generated = ROOT / "tools" / "alas-offline" / "assets" / "generated"
        missing_generated = [
            source.name
            for source in sorted(generated.glob("*"))
            if source.is_file()
            and ('"%s"' % source.name) not in spec
        ]
        self.assertEqual(missing_generated, [])

    def test_bundle_uses_item_owned_abilities(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            bundle_work = work / "artifacts"
            bundle = ARTIFACTS.build_bundle(SOURCE, bundle_work)
            assets_by_internal = {
                internal: path for path, internal in bundle.assets
            }
            self.assertEqual(
                ARTIFACTS.WARGLAIVE_CHARGE_EFFECT,
                r"war3campImported\ChargerWindCasterArt.mdx",
            )
            charge_asset = assets_by_internal[
                ARTIFACTS.WARGLAIVE_CHARGE_EFFECT
            ]
            self.assertEqual(BUILD._asset_version(charge_asset), 800)
            self.assertGreater(
                charge_asset.stat().st_size,
                0,
            )
            hand_w3t = bundle_work / "wings" / "hand.w3t"
            hand = fields(hand_w3t, "w3t", "I103")
            self.assertEqual(hand["iabi"], b"A100,A101,A102,W091")
            self.assertEqual(hand["icid"], b"A100")
            self.assertEqual(hand["iusa"], 1)

            wing_w3a = bundle_work / "wings" / "wing.w3a"
            finger = fields(wing_w3a, "w3a", "A100")
            self.assertEqual(finger["aite"], 1)
            blink = fields(wing_w3a, "w3a", "W024")
            self.assertEqual(blink["aite"], 1)

            frost_w3t = bundle_work / "frostmourne.w3t"
            frost = fields(frost_w3t, "w3t", "I105")
            self.assertEqual(frost["iabi"], b"A105,A108,A109")
            self.assertEqual(frost["icid"], b"A105")

            warglaive_w3t = bundle_work / "warglaive.w3t"
            warglaive = fields(warglaive_w3t, "w3t", "I106")
            self.assertEqual(
                warglaive["iabi"],
                b"A113,A110,A111",
            )
            self.assertIn(
                ARTIFACTS.WARGLAIVE_CHARGE_DESCRIPTION,
                warglaive["utub"].decode("utf-8"),
            )
            self.assertEqual(warglaive["icid"], b"A113")
            self.assertEqual(warglaive["iusa"], 1)
            self.assertEqual(warglaive["icla"], b"Artifact")

            warglaive_w3a = bundle_work / "warglaive.w3a"
            self.assertEqual(
                fields(warglaive_w3a, "w3a", "A110")["Iagi"],
                15,
            )
            self.assertEqual(
                fields(warglaive_w3a, "w3a", "A111")["Isx1"],
                1.0,
            )
            charge = fields(warglaive_w3a, "w3a", "A113")
            self.assertEqual(
                charge["aub1"].decode("utf-8"),
                ARTIFACTS.WARGLAIVE_CHARGE_DESCRIPTION,
            )
            self.assertEqual(charge["Ncl2"], 2)
            self.assertEqual(charge["Ncl3"], 1)
            self.assertEqual(charge["Ncl6"], b"warglaivecharge")
            self.assertEqual(charge["aani"], b"attack")
            self.assertEqual(charge["acdn"], 5.0)
            self.assertEqual(charge["amcs"], 70)
            self.assertEqual(
                fields(warglaive_w3a, "w3a", "A116")["spb1"],
                b"A117",
            )
            self.assertEqual(
                fields(warglaive_w3a, "w3a", "A117")["alev"],
                21,
            )
            stun = fields(
                warglaive_w3a,
                "w3a",
                ARTIFACTS.WARGLAIVE_STUN_ABILITY,
            )
            self.assertEqual(stun["adur"], 5.0)
            self.assertEqual(stun["ahdu"], 5.0)
            self.assertEqual(stun["Wrs1"], 0.0)
            self.assertEqual(stun["aite"], 0)
            self.assertEqual(stun["aare"], 10.0)
            true_man_speed = fields(
                warglaive_w3a,
                "w3a",
                ARTIFACTS.WARGLAIVE_TRUE_MAN_SPEED,
            )
            self.assertEqual(true_man_speed["Oae1"], 0.0)
            self.assertEqual(true_man_speed["Oae2"], 2.0)
            self.assertEqual(
                true_man_speed["aart"],
                r"ReplaceableTextures\CommandButtons\BTNAvatarOn.blp"
                .encode("utf-8"),
            )
            self.assertEqual(
                true_man_speed["arar"],
                r"ReplaceableTextures\CommandButtons\BTNAvatarOn.blp"
                .encode("utf-8"),
            )
            self.assertEqual(
                true_man_speed["abuf"],
                ARTIFACTS.WARGLAIVE_TRUE_MAN_BUFF.encode("ascii"),
            )
            true_man_book = fields(
                warglaive_w3a,
                "w3a",
                ARTIFACTS.WARGLAIVE_TRUE_MAN_BOOK,
            )
            self.assertEqual(true_man_book["spb1"], b"A1C1,A1C2")
            self.assertEqual(true_man_book["spb3"], 2)
            self.assertEqual(true_man_book["spb4"], 2)
            true_man_buff = fields(
                bundle.object_files["w3h"],
                "w3h",
                ARTIFACTS.WARGLAIVE_TRUE_MAN_BUFF,
            )
            self.assertEqual(
                true_man_buff["fube"].decode("utf-8"),
                "攻击速度+200%，法术免疫。",
            )
            self.assertEqual(
                true_man_buff["fart"],
                r"ReplaceableTextures\CommandButtons\BTNAvatarOn.blp"
                .encode("utf-8"),
            )
            _version, warglaive_abilities = (
                ITEM.read_objects_from_path(warglaive_w3a, "w3a")
            )
            self.assertFalse(
                {
                    "A112",
                    "A114",
                    "AHTj",
                    "AHTs",
                    "AOas",
                }
                & {
                    entry[2].replace("\0", "")
                    for entry in warglaive_abilities
                }
            )
            self.assertIn(
                r"ReplaceableTextures\CommandButtons"
                r"\BTNDemonicWarglaives.blp",
                {internal for _path, internal in bundle.assets},
            )
            self.assertIn(
                r"war3campImported\DemonBoltImpactSilent.mdx",
                {internal for _path, internal in bundle.assets},
            )

            terminal_w3a = (
                bundle_work / "terminal" / "engineering.w3a"
            )
            _version, terminal_entries = (
                ITEM.read_objects_from_path(terminal_w3a, "w3a")
            )
            frenzy_entry = next(
                entry for entry in terminal_entries
                if entry[2].replace("\0", "") == "A1B4"
            )
            frenzy = {
                mod[0]: mod[4] for mod in frenzy_entry[3]
            }
            self.assertEqual(frenzy_entry[1].strip("\0"), "Ablo")
            self.assertEqual(frenzy["amcs"], 0)
            fire_entry = next(
                entry for entry in terminal_entries
                if entry[2].replace("\0", "") == "A1B2"
            )
            self.assertEqual(fire_entry[1].strip("\0"), "ANba")

            terminal_w3t = bundle_work / "terminal" / "engineering.w3t"
            fields(terminal_w3t, "w3t", "I10B")
            fields(terminal_w3t, "w3t", "I10D")
            _version, _entries = ITEM.read_objects_from_path(
                terminal_w3t,
                "w3t",
            )
            self.assertNotIn(
                "I10C",
                {
                    entry[2].replace("\0", "")
                    for entry in _entries
                },
            )
            terminal_w3u = bundle.object_files["w3u"]
            for ident in (
                "hB0E",
                "hB0G",
                "hB0D",
                "hB0F",
                "hB0I",
                *(
                    level_id
                    for level_id in (
                        "hB0A", "hB10", "hB11", "hB12", "hB13", "hB14",
                        "hB0B", "hB15", "hB16", "hB17", "hB18", "hB19",
                        "hB07", "hB20", "hB21", "hB22", "hB23", "hB24",
                        "hB08", "hB25", "hB26", "hB27", "hB28", "hB29",
                        "hB09", "hB30", "hB31", "hB32", "hB33", "hB34",
                    )
                ),
            ):
                fields(terminal_w3u, "w3u", ident)
            fountain_site = fields(terminal_w3u, "w3u", "hB0I")
            self.assertEqual(fountain_site["uabi"], b"Avul")
            terminal_w3q = bundle.object_files["w3q"]
            for ident in (
                "R0EQ", "R0ER", "R0ES", "R0ET", "R0EU",
                "R0EW", "R0EX", "R0EV",
            ):
                fields(terminal_w3q, "w3q", ident)

    def test_classic_attack_and_engineering_runtime_contract(self) -> None:
        payload = APP / "payload" / "artifacts"
        runtime = (payload / "f.j").read_text(encoding="utf-8")
        globals_text = (payload / "g.j").read_text(encoding="utf-8")

        def section(start: str, end: str) -> str:
            start_index = runtime.index(start)
            end_index = runtime.index(end, start_index)
            return runtime[start_index:end_index]

        self.assertIn(
            "TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_ATTACKED)",
            runtime,
        )
        self.assertIn(
            "TriggerAddAction(t, function AC_OnWarglaiveAttack)",
            runtime,
        )
        self.assertIn("function AC_WarglaiveJudgment takes", runtime)
        self.assertIn("function AC_WarglaiveStartCharge takes", runtime)
        self.assertIn("function AC_OnWarglaiveCharge takes", runtime)
        self.assertIn(
            "function AC_WarglaiveBreakTreesOnPath takes",
            runtime,
        )
        self.assertIn(
            "function AC_WarglaiveStunVictim takes",
            runtime,
        )
        self.assertIn(
            "function AC_WarglaiveApplyTrueMan takes",
            runtime,
        )
        for required in (
            "function AC_RT_Init takes",
            "function AC_RT_InitBuildingFootprints takes",
            "function AC_RT_OnChargePoint takes",
            "function AC_RT_RouteJobEnqueue takes",
            "function AC_RT_RouteJobTick takes",
            "function AC_RT_RouteFinalizeJob takes",
            "function AC_RT_RouteStage2Start takes",
            "function AC_RT_ChargePlanWatchdog takes",
            "function AC_RT_PathFrontierPlan takes",
            "function AC_RT_AStarUseReachableFallback takes",
            "function AC_RT_RoutePrepareBestPartialFallback takes",
        ):
            self.assertIn(required, runtime)
        self.assertIn("call AC_InitData()", runtime)
        self.assertIn("call AC_RT_Init()", runtime)
        route_init = section(
            "function AC_RT_Init takes",
            "function AC_RT_HasEquippedItem takes",
        )
        self.assertIn(
            "set AC_RT_BUILDING_FOOTPRINT_HT = InitHashtable()",
            route_init,
        )
        self.assertIn("call AC_RT_InitBuildingFootprints()", route_init)
        self.assertIn(
            "set AC_RT_PERF_EFFECTIVE_LEVEL = AC_RT_PERF_LEVEL_HIGH",
            route_init,
        )
        self.assertIn(
            "set AC_RT_PERF_ACTIVE_SLICE_NODES = "
            "AC_RT_PERF_HIGH_SLICE_NODES",
            route_init,
        )
        self.assertIn(
            "set AC_RT_PERF_MODES[i] = AC_RT_PERF_MODE_HIGH",
            route_init,
        )
        for footprint_token in (
            "set AC_RT_BUILDING_FOOTPRINT_PATTERN_COUNT = 29",
            "set AC_RT_BUILDING_FOOTPRINT_ROWS[22] = 252",
            "call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncbd', 0, 22)",
            "call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hhou', 0, 8)",
            "call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'htow', 0, 6)",
        ):
            self.assertIn(footprint_token, runtime)
        ported_start = runtime.index(
            "// BEGIN PORTED REFORGED ROUTE TASKS"
        )
        ported_end = runtime.index(
            "// END PORTED REFORGED ROUTE TASKS"
        )
        ported_runtime = runtime[ported_start:ported_end]
        self.assertIsNone(
            re.search(r"(?<![A-Za-z0-9_])WGL_", ported_runtime)
        )
        self.assertNotIn("Blz", ported_runtime)
        on_charge = section(
            "function AC_OnWarglaiveCharge takes",
            "function AC_WarglaiveJudgment takes",
        )
        self.assertIn(
            "call AC_RT_OnChargePoint("
            "GetTriggerUnit(), GetSpellTargetX(), GetSpellTargetY(), false)",
            on_charge,
        )
        self.assertNotIn("call AC_WarglaiveStartCharge(", on_charge)
        route_charge = section(
            "function AC_RT_OnChargePoint takes",
            "// END PORTED REFORGED ROUTE TASKS",
        )
        self.assertIn(
            "set treeBreaking = AC_RT_UsesTreeBreaking(caster)",
            route_charge,
        )
        self.assertIn("call AC_RT_RouteJobEnqueue(t)", route_charge)
        self.assertIn("call PauseUnit(caster, true)", route_charge)
        self.assertIn("call SetUnitAcquireRange(caster, 0.0)", route_charge)
        route_setup = section(
            "function AC_RT_RouteJobSetup takes",
            "function AC_RT_RouteFinishSearch takes",
        )
        self.assertIn(
            "local boolean treeBreaking = "
            "LoadInteger(AC_RT_CHARGE_HT, timerId, 14) != 0",
            route_setup,
        )
        self.assertIn(
            "if not treeBreaking and terrainMode != "
            "AC_RT_TERRAIN_MODE_THROUGH then\n"
            "        call AC_RT_LoadTreeBlocks(",
            route_setup,
        )
        self.assertIn(
            "call AC_RT_LoadBuildingBlocks("
            "startX, startY, chargeDistance)",
            route_setup,
        )
        self.assertIn(
            "integer array AC_RT_BUILDING_BLOCK_GRID_0",
            globals_text,
        )
        self.assertIn(
            "integer array AC_RT_BUILDING_BLOCK_GRID_7",
            globals_text,
        )
        self.assertNotIn("AC_RT_BUILDING_BLOCK_HT", globals_text)
        self.assertNotIn("AC_RT_BUILDING_BLOCK_HT", runtime)
        self.assertIn(
            "real AC_RT_CHARGE_PLAN_SOFT_DEADLINE = 0.70",
            globals_text,
        )
        self.assertIn(
            "real AC_RT_CHARGE_PLAN_MID_DEADLINE = 1.00",
            globals_text,
        )
        self.assertIn(
            "real AC_RT_CHARGE_PLAN_WATCHDOG_DELAY = 1.30",
            globals_text,
        )
        building_mark = section(
            "function AC_RT_MarkBuildingGridCell takes",
            "function AC_RT_MarkBuildingFootprint takes",
        )
        self.assertIn(
            "set chunk = index / 8192",
            building_mark,
        )
        self.assertIn(
            "set slot = index - chunk * 8192",
            building_mark,
        )
        self.assertIn(
            "set AC_RT_BUILDING_BLOCK_GRID_0[slot] = "
            "AC_RT_BUILDING_GRID_STAMP",
            building_mark,
        )
        self.assertIn(
            "set AC_RT_BUILDING_BLOCK_GRID_7[slot] = "
            "AC_RT_BUILDING_GRID_STAMP",
            building_mark,
        )
        building_read = section(
            "function AC_RT_BuildingCellBlocked takes",
            "function AC_RT_BuildingPointBlocked takes",
        )
        self.assertIn(
            "return AC_RT_BUILDING_BLOCK_GRID_0[slot] == "
            "AC_RT_BUILDING_GRID_STAMP",
            building_read,
        )
        self.assertIn(
            "return AC_RT_BUILDING_BLOCK_GRID_7[slot] == "
            "AC_RT_BUILDING_GRID_STAMP",
            building_read,
        )
        safe_fallback = section(
            "function AC_RT_SafeStraightFallbackDistance takes",
            "function AC_RT_RoutePrepareStraightFallback takes",
        )
        self.assertIn(
            "if IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY) "
            "or AC_RT_BuildingPointBlocked(x, y) then",
            safe_fallback,
        )
        straight_fallback = section(
            "function AC_RT_RoutePrepareStraightFallback takes",
            "function AC_RT_ChargeRuntimeWatchdog takes",
        )
        self.assertIn(
            "set fallbackDistance = AC_RT_SafeStraightFallbackDistance("
            "startX, startY, angle, fallbackDistance)",
            straight_fallback,
        )
        extend_policy = section(
            "function AC_RT_RoutePlanShouldExtend takes",
            "function AC_RT_PathFrontierPlan takes",
        )
        self.assertIn(
            "if AC_RT_ASTAR_STATUS == 0 and "
            "AC_RT_ASTAR_EXPLORED > 0 and stage < 2 then",
            extend_policy,
        )
        tree_adapter = section(
            "function AC_RT_UsesTreeBreaking takes",
            "function AC_RT_StopsAtTarget takes",
        )
        self.assertIn("return AC_WGL_UsesTreeBreaking(u)", tree_adapter)
        tree_type = section(
            "function AC_RT_IsTreeType takes",
            "function AC_RT_IsTreeDestructable takes",
        )
        self.assertIn("return AC_WGL_IsTreeType(typeId)", tree_type)
        self.assertIn(
            "if treeBreaking then\n"
            "            call AC_RT_BreakTreesOnPath("
            "previousX, previousY, x, y)",
            runtime,
        )
        self.assertIn(
            "call AC_WarglaiveStunVictim(caster, victim)",
            runtime,
        )
        self.assertIn(
            "function AC_RT_StunChargeVictim takes",
            runtime,
        )
        self.assertIn(
            "call AC_WarglaiveAddStack(u)",
            runtime,
        )
        self.assertIn(
            "real AC_RT_CHARGE_COOLDOWN = 5.0",
            globals_text,
        )
        cooldown = section(
            "function AC_RT_GetChargeCooldown takes",
            "function AC_RT_ExpireAgilityFinish takes",
        )
        self.assertIn("return AC_RT_CHARGE_COOLDOWN", cooldown)
        self.assertIn(
            "call AC_WarglaiveApplyTrueMan(caster)",
            section(
                "function AC_RT_FinishCharge takes",
                "function AC_RT_CancelChargeForUnit takes",
            ),
        )
        self.assertNotIn(
            "AC_HasItem(caster, AC_WARGLAIVE_ITEM)",
            section(
                "function AC_RT_FinishCharge takes",
                "function AC_RT_CancelChargeForUnit takes",
            ),
        )
        self.assertIn(
            "set standaloneSkill = "
            "GetUnitAbilityLevel(u, AC_WARGLAIVE_CHARGE) > 0",
            runtime,
        )
        charge_move = section(
            "function AC_RT_BeginChargeMove takes",
            "function AC_RT_CompleteChargePlan takes",
        )
        self.assertIn(
            'set chargeEffect = AddSpecialEffectTarget('
            'AC_WARGLAIVE_CHARGE_EFFECT, caster, "origin")',
            charge_move,
        )
        self.assertIn(
            "call SaveEffectHandle(AC_RT_CHARGE_HT, timerId, 9, chargeEffect)",
            charge_move,
        )
        charge_finish = section(
            "function AC_RT_FinishCharge takes",
            "function AC_RT_CancelChargeForUnit takes",
        )
        self.assertIn(
            "local effect chargeEffect = LoadEffectHandle("
            "AC_RT_CHARGE_HT, timerId, 9)",
            charge_finish,
        )
        self.assertIn("call DestroyEffect(chargeEffect)", charge_finish)
        self.assertNotIn("Blz", charge_finish)
        cast_animation = section(
            "function AC_RT_PlayChargeCastAnimation takes",
            "function AC_RT_RestoreChargeStandAnimation takes",
        )
        self.assertIn(
            "call SetUnitTimeScale(caster, 1.0)",
            cast_animation,
        )
        self.assertIn(
            "call SetUnitAnimation(caster, "
            "AC_RT_ChargeAnimationName(caster))",
            cast_animation,
        )
        self.assertNotIn('"walk"', cast_animation)
        self.assertNotIn("QueueUnitAnimation", cast_animation)
        facing_update = section(
            "function AC_RT_UpdateChargeFacing takes",
            "function AC_RT_RestoreChargeStandAnimation takes",
        )
        self.assertIn(
            "if RAbsBJ(facingDelta) <= 0.05 then",
            facing_update,
        )
        self.assertIn(
            "call SetUnitFacingTimed(caster, "
            "facingAngle * bj_RADTODEG, 0.0)",
            facing_update,
        )
        self.assertNotIn(
            "call SetUnitFacing(caster, facingAngle * bj_RADTODEG)",
            facing_update,
        )
        self.assertNotIn("PlayChargeCastAnimation", facing_update)
        phantom = section(
            "function AC_RT_UsesPhantom takes",
            "function AC_RT_FadeTick takes",
        )
        self.assertIn(
            "return AC_RT_PHANTOM_ENABLED[playerId]",
            phantom,
        )
        afterimage = section(
            "function AC_RT_CreateAfterimage takes",
            "function AC_RT_UsesAlternateAnimations takes",
        )
        self.assertIn(
            "set trailUnit = CreateUnit(GetOwningPlayer(u), dummyType, "
            "spawnX, spawnY, facing * bj_RADTODEG)",
            afterimage,
        )
        self.assertIn(
            "call SetUnitVertexColor(trailUnit, 255, 255, 255, 180)",
            afterimage,
        )
        self.assertIn(
            "call SetUnitFacingTimed(trailUnit, "
            "facing * bj_RADTODEG, 0.0)",
            afterimage,
        )
        self.assertIn(
            "call TimerStart(AC_RT_FADE_TIMER, 0.04, true, "
            "function AC_RT_FadeTick)",
            afterimage,
        )
        self.assertNotIn("Blz", afterimage)
        self.assertIn(
            "function AC_RT_InitDummyTable takes nothing returns nothing",
            runtime,
        )
        self.assertIn("call AC_RT_InitDummyTable()", runtime)
        self.assertEqual(
            runtime.count(
                "call AC_RT_PlayChargeCastAnimation(caster)"
            ),
            1,
        )
        self.assertNotIn(
            "AC_RT_CHARGE_WALK_TIME_SCALE",
            globals_text,
        )
        agility = section(
            "function AC_RT_ApplyAgilityFinish takes",
            "function AC_RT_DealChargeDamage takes",
        )
        self.assertIn("return", agility)
        self.assertNotIn(
            'call AC_ShowTimedEffect("StormfallRed.mdx", x, y, 0.55)',
            runtime,
        )
        self.assertIn(
            "string AC_WARGLAIVE_CHARGE_EFFECT = "
            '"war3campImported\\\\ChargerWindCasterArt.mdx"',
            globals_text,
        )
        self.assertIn(
            'call TriggerRegisterPlayerChatEvent(t, Player(i), '
            '"wgl config", true)',
            runtime,
        )
        self.assertIn(
            "call TriggerRegisterDialogEvent(t, "
            "AC_WGL_CONFIG_DIALOG[i])",
            runtime,
        )
        self.assertIn(
            "set AC_WGL_TREE_BREAKING[i] = true",
            runtime,
        )
        self.assertIn("AC_WGL_TREE_BREAKING[i] = true", runtime)
        self.assertIn('"wgl config", true', runtime)
        for legacy in ("A112", "A114", "AHTj", "AHTs", "AOas"):
            self.assertNotIn(legacy, runtime)
        self.assertNotIn("WGL_GROWTH_TRIGGER", runtime)
        self.assertIn(
            "function AC_SyncEngineeringAuthorization takes",
            runtime,
        )
        self.assertIn("SetPlayerTechResearched", runtime)
        self.assertIn("SetPlayerTechMaxAllowed", runtime)
        self.assertIn(
            "elseif not AC_ENGINEERING_AUTH_ACTIVE[playerId] then",
            runtime,
        )
        self.assertIn(
            "function AC_OnStrategicConstructFinish takes",
            runtime,
        )
        self.assertIn(
            "EVENT_PLAYER_UNIT_CONSTRUCT_FINISH",
            runtime,
        )
        for ability_id in ("ACnr", "ANre"):
            self.assertIn(
                "call UnitAddAbility(built, '%s')" % ability_id,
                runtime,
            )
        self.assertIn("integer AC_EXCELLENT_TERMINAL_ITEM = 'I10D'", globals_text)
        self.assertIn(
            "real AC_RT_CHARGE_MAX_DISTANCE = 1200.0",
            globals_text,
        )
        self.assertIn(
            "real AC_RT_CHARGE_PLANNING_DISTANCE = 1200.0",
            globals_text,
        )
        self.assertIn(
            "real AC_WGL_CHARGE_MAX_DISTANCE = 1200.0",
            globals_text,
        )

    def test_wgl_config_switches_tree_breaking_per_player(self) -> None:
        runtime = (
            APP / "payload" / "artifacts" / "f.j"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "function AC_WGL_OnConfigCommand takes nothing returns nothing",
            runtime,
        )
        config = runtime[
            runtime.index("function AC_WGL_ConfigBoolName takes"):
            runtime.index("function AC_InitData takes")
        ]
        self.assertIn(
            "set AC_WGL_TREE_BREAKING[playerId] = "
            "AC_WGL_TREE_CONFIG_TEMP[playerId]",
            config,
        )
        self.assertIn(
            '|r 蛋刀破树：" + AC_WGL_ConfigBoolName('
            "AC_WGL_TREE_BREAKING[playerId])",
            config,
        )
        self.assertIn("确认并关闭", config)
        self.assertIn(
            "set AC_WGL_TREE_BREAKING[i] = true",
            config,
        )
        self.assertIn("狩猎范围：", config)
        self.assertIn('return "低（500）"', config)
        self.assertIn('return "中（600）"', config)
        self.assertIn('return "高（700）"', config)
        self.assertIn(
            "set AC_WGL_HUNTING_RANGE_TEMP[playerId] = "
            "AC_WGL_ConfigNextHuntingRange("
            "AC_WGL_HUNTING_RANGE_TEMP[playerId])",
            config,
        )
        self.assertIn(
            "set AC_RT_HUNTING_RANGES[playerId] = "
            "AC_WGL_HUNTING_RANGE_TEMP[playerId]",
            config,
        )
        self.assertIn(
            "set AC_WGL_HUNTING_RANGE_TEMP[playerId] = "
            "AC_RT_HUNTING_RANGES[playerId]",
            config,
        )
        self.assertIn(
            "set AC_RT_HUNTING_RANGES[i] = 0",
            config,
        )
        tree_adapter = runtime[
            runtime.index("function AC_RT_UsesTreeBreaking takes"):
            runtime.index("function AC_RT_StopsAtTarget takes")
        ]
        self.assertIn(
            "return AC_WGL_UsesTreeBreaking(u)",
            tree_adapter,
        )
        route_charge = runtime[
            runtime.index("function AC_RT_OnChargePoint takes"):
            runtime.index("// END PORTED REFORGED ROUTE TASKS")
        ]
        self.assertIn(
            "set treeBreaking = AC_RT_UsesTreeBreaking(caster)",
            route_charge,
        )
        route_setup = runtime[
            runtime.index("function AC_RT_RouteJobSetup takes"):
            runtime.index("function AC_RT_RouteFinishSearch takes")
        ]
        self.assertIn(
            "if not treeBreaking and terrainMode != "
            "AC_RT_TERRAIN_MODE_THROUGH then\n"
            "        call AC_RT_LoadTreeBlocks(",
            route_setup,
        )
        charge_tick = runtime[
            runtime.index("function AC_RT_ChargeTick takes"):
            runtime.index("function AC_RT_BeginChargeMove takes")
        ]
        self.assertIn(
            "call AC_RT_UpdateChargeFacing(caster, movementAngle)",
            charge_tick,
        )
        self.assertNotIn(
            "call SetUnitFacing(caster, movementAngle * bj_RADTODEG)",
            charge_tick,
        )
        self.assertNotIn(
            "call SetUnitFacingTimed(caster, "
            "movementAngle * bj_RADTODEG, 0.0)",
            charge_tick,
        )
        complete_plan = runtime[
            runtime.index("function AC_RT_CompleteChargePlan takes"):
            runtime.index("function AC_RT_RouteJobDiscard takes")
        ]
        self.assertNotIn(
            "call SetUnitFacing(caster, "
            "initialFacingAngle * bj_RADTODEG)",
            complete_plan,
        )
        self.assertIn(
            "call SetUnitFacingTimed(caster, "
            "initialFacingAngle * bj_RADTODEG, 0.0)",
            complete_plan,
        )
        pause_index = complete_plan.index(
            "call PauseUnit(caster, false)"
        )
        stop_index = complete_plan.index(
            "call AC_RT_IssueChargeInternalStop(caster)"
        )
        facing_index = complete_plan.index(
            "call SetUnitFacingTimed(caster, "
            "initialFacingAngle * bj_RADTODEG, 0.0)"
        )
        self.assertLess(pause_index, stop_index)
        self.assertLess(stop_index, facing_index)
        self.assertIn(
            "if treeBreaking then\n"
            "            call AC_RT_BreakTreesOnPath("
            "previousX, previousY, x, y)",
            charge_tick,
        )

    def test_full_classic_build_and_release_gates(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            output = temp / "TwistedMeadows_classic.w3x"
            report = BUILD.build(
                SOURCE,
                output,
                temp / "work",
                run_doctor=False,
            )
            self.assertTrue(output.is_file())
            self.assertEqual(report.output_bytes, output.stat().st_size)
            self.assertEqual(
                report.output_sha256,
                BUILD.hashlib.sha256(output.read_bytes()).hexdigest().upper(),
            )
            self.assertEqual(report.doctor_verdict, "disabled")
            BUILD._validate_objects(output)
            BUILD._validate_script(output, temp / "work")


if __name__ == "__main__":
    unittest.main()
