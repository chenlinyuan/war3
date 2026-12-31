from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(
    0,
    str(ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"),
)

import alas_offline  # noqa: E402
import offline_core  # noqa: E402


class EquipmentModeDefaultTests(unittest.TestCase):
    def test_core_defaults_to_equipment_panel_skill(self) -> None:
        builder = offline_core.OfflineBuilder()

        self.assertEqual(builder.equipment_mode, "item")

    def test_gui_defaults_to_equipment_panel_skill(self) -> None:
        self.assertEqual(
            alas_offline.EQUIPMENT_MODE_LABELS[
                alas_offline.EQUIPMENT_MODE_DEFAULT
            ],
            "item（装备栏技能，默认）",
        )

    def test_equipment_panel_skill_is_first_gui_choice(self) -> None:
        self.assertEqual(
            alas_offline.EQUIPMENT_MODE_CHOICES[0],
            "item",
        )
        self.assertEqual(
            alas_offline.EQUIPMENT_MODE_DEFAULT,
            alas_offline.EQUIPMENT_MODE_CHOICES[0],
        )

    def test_command_mode_remains_available(self) -> None:
        self.assertIn("command", alas_offline.EQUIPMENT_MODE_CHOICES)
        self.assertIn(
            "command",
            alas_offline.EQUIPMENT_MODE_LABELS,
        )
        self.assertEqual(
            alas_offline.EQUIPMENT_MODE_LABELS["command"],
            "command（普通背包 + 英雄技能）",
        )

    def test_cli_passes_equipment_panel_skill_by_default(self) -> None:
        with mock.patch.object(alas_offline, "OfflineBuilder") as builder:
            builder.return_value.build.return_value = object()

            result = alas_offline.run_cli(
                [
                    "--source",
                    "input.w3n",
                    "--output",
                    "output.w3n",
                ]
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            builder.call_args.kwargs["equipment_mode"],
            "item",
        )
        self.assertEqual(
            builder.call_args.kwargs["resource_mode"],
            "auto",
        )

    def test_resource_mode_defaults_and_cli_override(self) -> None:
        builder = offline_core.OfflineBuilder()
        self.assertEqual(builder.resource_mode, "auto")
        self.assertEqual(
            alas_offline.RESOURCE_MODE_LABELS["auto"],
            "自动检测（推荐）",
        )
        with mock.patch.object(alas_offline, "OfflineBuilder") as mocked:
            mocked.return_value.build.return_value = object()
            result = alas_offline.run_cli(
                [
                    "--source",
                    "input.w3x",
                    "--output",
                    "output.w3x",
                    "--resource-mode",
                    "gold_only",
                ]
            )
        self.assertEqual(result, 0)
        self.assertEqual(
            mocked.call_args.kwargs["resource_mode"],
            "gold_only",
        )

    def test_equipment_validator_tracks_selected_ownership_mode(self) -> None:
        for path in (
            ROOT / "tools" / "war3map-injector"
            / "port_item_skill_campaign.py",
            APP_DIR / "offline_core.py",
        ):
            source = path.read_text(encoding="utf-8")
            self.assertIn(
                "expected_aite = 1 if item_active else 0",
                source,
                str(path),
            )
            self.assertIn(
                'expected_charge_order = "wglcharge"',
                source,
                str(path),
            )
            self.assertIn(
                'expected_charge_base = "ANcl"',
                source,
                str(path),
            )

        audit_source = (
            APP_DIR / "assets" / "audit_alas_campaign.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            '"aite": "1" if item_active else "0"',
            audit_source,
        )
        self.assertIn(
            'expected_charge_base = "ANcl"',
            audit_source,
        )
        self.assertIn(
            '"aord": "wglcharge"',
            audit_source,
        )
        self.assertTrue(
            "100点基础伤害" in audit_source
            or r"100\u70b9\u57fa\u7840\u4f24\u5bb3" in audit_source
        )
        self.assertIn("sealed_finger_lifecycle", audit_source)
        self.assertIn(
            "set abilityId = WG_FingerAbilityFor(u)",
            audit_source,
        )
        self.assertIn(
            "call UnitAddAbility(u, abilityId)",
            audit_source,
        )
        self.assertIn(
            "BlzGetUnitAbilityCooldownRemaining(u, abilityId)",
            audit_source,
        )

    def test_command_mode_keeps_verified_manual_skill_binding(self) -> None:
        port_source = (
            ROOT / "tools" / "war3map-injector"
            / "port_item_skill_campaign.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            '"I103": (aura_id + "," + speed_id + ",W091", ""),',
            port_source,
        )
        self.assertIn("ability_id_map=ability_id_map", port_source)
        self.assertIn(
            "call UnitAddAbility(u, 'A100')",
            port_source,
        )


if __name__ == "__main__":
    unittest.main()
