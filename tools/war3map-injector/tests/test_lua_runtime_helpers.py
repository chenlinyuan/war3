from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
ROOT = INJECTOR.parents[1]
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import port_lua_campaign_systems as LUA_PORT  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402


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

    def test_artifact_scripts_stay_lua_safe_without_diagnostic_logs(
        self,
    ) -> None:
        frostmourne = LUA_PORT.transpile(
            (
                ROOT / "scripts" / "frostmourne" / "_combined.j"
            ).read_text(encoding="utf-8"),
            "frostmourne-lua-contract",
        )
        warglaive_dir = ROOT / "scripts" / "warglaive"
        warglaive_source = (
            "globals\n"
            + (warglaive_dir / "g.j").read_text(encoding="utf-8")
            + "\nendglobals\n"
            + (warglaive_dir / "f.j").read_text(encoding="utf-8")
        )
        warglaive = LUA_PORT.transpile(
            warglaive_source,
            "warglaive-lua-contract",
        )

        self.assertIn("function FR_OnNovaAttackDamage()", frostmourne)
        self.assertIn("function FR_ResolvePassiveNova()", frostmourne)
        self.assertIn("EVENT_PLAYER_UNIT_DAMAGED", frostmourne)
        self.assertNotIn("function FR_OnPassiveNovaProc()", frostmourne)
        self.assertNotIn("FR_DiagLog", frostmourne)
        self.assertNotIn("PreloadGenEnd", frostmourne)
        self.assertNotIn("ALAS-FrostmourneLog.txt", frostmourne)
        self.assertIn("FR_NATIVE_PASSIVE_ONLY = false", frostmourne)
        self.assertNotIn("WGL_DiagLog", warglaive)
        self.assertNotIn("ALAS-WarglaiveLog.txt", warglaive)
        self.assertIn(
            'WGL_DAMAGE_LOG_FILE = "ALAS-WarglaiveDamageLog.txt"',
            warglaive,
        )
        self.assertIn("WGL_ROUTE_DEBUG = false", warglaive)
        self.assertIn('WGL_ROUTE_LOG_FILE = "ALAS-WarglaiveRouteLog.txt"', warglaive)
        self.assertIn("PreloadGenEnd(WGL_ROUTE_LOG_FILE)", warglaive)
        self.assertIn("PreloadGenEnd(WGL_DAMAGE_LOG_FILE)", warglaive)

    def test_lua_module_disables_scripted_frostmourne_passive(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            module = ITEM.build_lua_module(
                Path(temp_name),
                ROOT / "scripts" / "item-browser",
                False,
            )

        text = module.decode("utf-8")
        self.assertIn("FR_NATIVE_PASSIVE_ONLY = true", text)
        self.assertIn("function FR_OnNovaAttackDamage()", text)
        self.assertNotIn("function FR_OnPassiveNovaProc()", text)
        self.assertNotIn("FR_DiagLog", text)
        self.assertNotIn("ALAS-FrostmourneLog.txt", text)
        core_source = (
            ROOT / "tools" / "alas-offline" / "offline_core.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'lua_native_frost_nova=(info.script_type == "lua")',
            core_source,
        )


if __name__ == "__main__":
    unittest.main()
