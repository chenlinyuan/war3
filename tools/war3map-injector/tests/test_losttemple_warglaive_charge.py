from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import jass_gate  # noqa: E402
import port_weapon_campaign as WPN  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


def _mods(entry) -> dict[object, object]:
    result: dict[object, object] = {}
    for field, kind, level, column, value, _end in entry[3]:
        decoded = (
            value.decode("utf-8", "replace")
            if kind == 3 and isinstance(value, bytes)
            else value
        )
        result[field] = decoded
        result[(field, level, column)] = decoded
    return result


class LostTempleWarglaiveChargeTests(unittest.TestCase):
    def test_canonical_warglaive_module_uses_accepted_charge(self) -> None:
        module = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        globals_text = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")

        self.assertIn("WGL_CHARGE_MAX_DISTANCE = 1200.0", globals_text)
        self.assertIn(
            "function WGL_WindupTick takes nothing returns nothing",
            module,
        )
        self.assertIn(
            "call WGL_BreakTreesOnPath(previousX, previousY, x, y)",
            module,
        )
        self.assertIn(
            'AddSpecialEffectTarget("Abilities\\\\Spells\\\\Human\\\\'
            'ValiantCharge\\\\ValiantCharge.mdl", caster, "origin")',
            module,
        )
        self.assertIn(
            "call SaveEffectHandle(WGL_CHARGE_HT, timerId, 9, "
            "chargeEffect)",
            module,
        )
        self.assertIn("call DestroyEffect(chargeEffect)", module)
        self.assertIn(
            'CreateSound("Abilities\\\\Spells\\\\Orc\\\\MirrorImage\\\\'
            'MirrorImage.ogg"',
            module,
        )
        self.assertIn("WGL_CreateAfterimage", module)
        self.assertIn(
            "function WGL_OnChargePoint takes unit caster, real targetX, "
            "real targetY returns nothing",
            module,
        )
        self.assertNotIn("BlzSetAbilityRealLevelField", module)
        self.assertNotIn("WGL_GetItemOfType", module)
        self.assertNotIn("WGL_Trace", module)
        self.assertNotIn("ALAS-ChargeLog", module)
        self.assertNotIn("PreloadGenEnd", module)
        self.assertNotIn("WGL_ORDER_TRIGGER", module)
        self.assertNotIn("EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER", module)
        self.assertNotIn("WGL_OnChargeOrder", module)
        self.assertNotIn("ThunderClapCaster.wav", module)
        self.assertNotIn("SetUnitFacing(caster", module)

        sync = module[
            module.index("function WGL_SyncUnit takes"):
            module.index("function WGL_DeferredSync takes")
        ]
        self.assertIn(
            "if WGL_ITEM_ACTIVE then\n        return",
            sync,
        )

    def test_canonical_warglaive_module_passes_pjass(self) -> None:
        globals_text = (
            ROOT / "scripts" / "warglaive" / "g.j"
        ).read_text(encoding="utf-8")
        functions = (
            ROOT / "scripts" / "warglaive" / "f.j"
        ).read_text(encoding="utf-8")
        main = (
            ROOT / "scripts" / "warglaive" / "m.j"
        ).read_text(encoding="utf-8")
        assembled = (
            "globals\n"
            + globals_text
            + "\nendglobals\n"
            + functions
            + "\nfunction main takes nothing returns nothing\n"
            + main
            + "\nendfunction\n"
        )

        tool = jass_gate._tool()
        self.assertIsNotNone(tool, "pjass.exe was not found")
        reference = jass_gate._ref(tool, assembled.encode("utf-8"))
        with tempfile.TemporaryDirectory() as temp_name:
            path = Path(temp_name) / "warglaive.j"
            path.write_text(assembled, encoding="utf-8")
            rc, kinds, samples = jass_gate._diagnostics(
                str(path), tool, reference
            )
        self.assertEqual(
            rc,
            0,
            f"pjass failed: {kinds}\n" + "\n".join(samples.values()),
        )

    def test_generic_tool_pipeline_emits_charge_and_trail_table(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            sources = WPN.build_sources(
                work,
                WPN.DEFAULT_OBJECT_SOURCE,
                {"frostmourne": "I105", "warglaive": "I106"},
                "B64B",
            )
            self.assertIn("w3u", sources)

            _version, abilities, _consumed = DOBJ.read_objects_bytes(
                sources["w3a"].read_bytes(),
                True,
                fname="w3a",
                with_end=True,
            )
            a113 = next(
                entry for entry in abilities if entry[2] == "A113"
            )
            self.assertEqual(a113[1], "ANcl")
            fields = _mods(a113)
            self.assertEqual(fields["aord"], "channel")
            self.assertEqual(fields[("aran", 1, 0)], 100000.0)

            module_dir = WPN.build_warglaive_module(work, "I106")
            module = (module_dir / "f.j").read_text(encoding="utf-8")
            self.assertIn("call SaveInteger(WGL_DUMMY_HT, '", module)
            self.assertNotIn(
                "function WGL_InitDummyTable takes nothing returns nothing\n"
                "endfunction",
                module,
            )

            _unit_version, units, _unit_consumed = (
                DOBJ.read_objects_bytes(
                    sources["w3u"].read_bytes(),
                    False,
                    fname="w3u",
                    with_end=True,
                )
            )
            trail_units = [
                entry
                for entry in units
                if entry[0] == 1
                and b"charge trail "
                in str(_mods(entry).get("unam", "")).encode("utf-8")
            ]
            self.assertGreaterEqual(len(trail_units), 10)
            for entry in trail_units:
                fields = _mods(entry)
                self.assertEqual(fields.get("ufoo"), 0)
                self.assertEqual(fields.get("ushu"), "")
                self.assertEqual(fields.get("ushw"), 0.0)
                self.assertEqual(fields.get("ushh"), 0.0)
                self.assertEqual(fields.get("uabi"), "Aloc,Avul")
                self.assertEqual(fields.get("usei"), "")


if __name__ == "__main__":
    unittest.main()
