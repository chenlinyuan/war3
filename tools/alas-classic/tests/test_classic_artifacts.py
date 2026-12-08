from __future__ import annotations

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
            self.assertEqual(fire_entry[1].strip("\0"), "ANia")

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
