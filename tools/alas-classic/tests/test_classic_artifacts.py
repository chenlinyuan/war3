from __future__ import annotations

import re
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


SOURCE = ROOT / "maps" / "TwistedMeadows" / "(4)TwistedMeadows.w3x"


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

    def test_bundle_uses_item_owned_abilities(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            bundle_work = work / "artifacts"
            bundle = ARTIFACTS.build_bundle(SOURCE, bundle_work)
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
            self.assertEqual(frost["iabi"], b"A105,A106,A108,A109")
            self.assertEqual(frost["icid"], b"A105")

            warglaive_w3t = bundle_work / "warglaive.w3t"
            warglaive = fields(warglaive_w3t, "w3t", "I106")
            self.assertEqual(
                warglaive["iabi"],
                b"A113,A110,A111",
            )
            self.assertIn(
                ITEM.WARGLAIVE_CHARGE_DESCRIPTION,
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
                ITEM.WARGLAIVE_CHARGE_DESCRIPTION,
            )
            self.assertEqual(charge["Ncl2"], 2)
            self.assertEqual(charge["Ncl3"], 3)
            self.assertEqual(charge["Ncl6"], b"warglaivecharge")
            self.assertEqual(charge["acdn"], 16.0)
            self.assertEqual(charge["amcs"], 70)
            self.assertEqual(
                fields(warglaive_w3a, "w3a", "A116")["spb1"],
                b"A117",
            )
            self.assertEqual(
                fields(warglaive_w3a, "w3a", "A117")["alev"],
                21,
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
