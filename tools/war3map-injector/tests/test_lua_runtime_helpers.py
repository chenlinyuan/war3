from __future__ import annotations

import sys
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
ROOT = INJECTOR.parents[1]
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_lua_campaign_systems as LUA_PORT  # noqa: E402


class LuaRuntimeHelpersTest(unittest.TestCase):
    def test_real_division_helper_is_available_to_transpiled_jass(self) -> None:
        unit_info = ROOT / "scripts" / "unit-info"
        source = (
            "globals\n"
            + (unit_info / "g.j").read_text(encoding="utf-8")
            + "\nendglobals\n"
            + (unit_info / "f.j").read_text(encoding="utf-8")
        )

        lua = LUA_PORT.transpile(source, "unit-info-test")

        self.assertIn("scale = __div(attackRange, ALUI_RingRadius)", lua)
        self.assertIn("local function __div(a, b)", LUA_PORT.RUNTIME_HEAD)
        self.assertIn("return a / b", LUA_PORT.RUNTIME_HEAD)


if __name__ == "__main__":
    unittest.main()
