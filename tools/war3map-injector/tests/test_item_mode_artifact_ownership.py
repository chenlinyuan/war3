from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[3]
INJECTOR = ROOT / "tools" / "war3map-injector"
sys.path.insert(0, str(INJECTOR))

import port_item_skill_campaign as ITEM  # noqa: E402


def _script(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _function(text: str, name: str) -> str:
    start = text.index("function " + name + " takes")
    end = text.index("endfunction", start) + len("endfunction")
    return text[start:end]


class ItemModeArtifactOwnershipTests(unittest.TestCase):
    def test_equipment_ownership_uses_dynamic_ability_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            sources = ITEM.extract_object_sources(work)
            shutil.copy2(sources["w3t"], work / "merged.w3t")
            shutil.copy2(sources["w3a"], work / "merged.w3a")
            real_set = ITEM.set_object_mod_value

            def set_supported_item(
                path, ext, ident, field, level, column, value
            ):
                if ext == "w3t" and ident in {"I105", "I106"}:
                    return real_set(
                        path, ext, ident, field, level, column, value
                    )
                return None

            mapping = {
                "A100": "AF10",
                "A101": "AF11",
                "A102": "AF12",
                "A105": "AF13",
                "A113": "AF14",
            }
            with mock.patch.object(
                ITEM,
                "set_object_mod_value",
                side_effect=set_supported_item,
            ):
                ITEM.configure_equipment_ownership(
                    work,
                    item_active=True,
                    ability_id_map=mapping,
                )
            _version, item_entries = ITEM.read_objects_from_path(
                work / "merged.w3t",
                "w3t",
            )

        items = {
            entry[2].replace("\0", ""): entry
            for entry in item_entries
        }
        fields = {
            ident: {
                mod[0]: ITEM.decode_value(mod[4])
                for mod in entry[3]
            }
            for ident, entry in items.items()
        }
        self.assertTrue(fields["I105"]["iabi"].startswith("AF13,"))
        self.assertEqual(fields["I105"]["icid"], "AF13")
        self.assertTrue(fields["I106"]["iabi"].startswith("AF14,"))
        self.assertEqual(fields["I106"]["icid"], "AF14")

    def test_frostmourne_item_mode_uses_native_regen_and_no_attack_speed(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            work = Path(temp_name)
            sources = ITEM.extract_object_sources(work)
            ITEM.patch_frostmourne_source(sources)
            shutil.copy2(sources["w3t"], work / "merged.w3t")
            shutil.copy2(sources["w3a"], work / "merged.w3a")
            real_set = ITEM.set_object_mod_value

            def set_supported_object(
                path, ext, ident, field, level, column, value
            ):
                if (ext, ident) in (
                    ("w3t", "I105"),
                    ("w3a", "A105"),
                ):
                    return real_set(
                        path, ext, ident, field, level, column, value
                    )
                return None

            with mock.patch.object(
                ITEM,
                "set_object_mod_value",
                side_effect=set_supported_object,
            ):
                ITEM.configure_equipment_ownership(
                    work, item_active=True
                )
            _version, item_entries = ITEM.read_objects_from_path(
                work / "merged.w3t", "w3t"
            )
            _version, ability_entries = ITEM.read_objects_from_path(
                work / "merged.w3a", "w3a"
            )

        items = {
            entry[2].replace("\0", ""): entry
            for entry in item_entries
        }
        abilities = {
            entry[2].replace("\0", ""): entry
            for entry in ability_entries
        }
        fields = {
            mod[0]: ITEM.decode_value(mod[4])
            for mod in items["I105"][3]
        }
        self.assertEqual(fields["iabi"], "A105,A193,A108,A109")
        self.assertEqual(fields["icid"], "A105")
        self.assertNotIn("A106", fields["iabi"])
        self.assertNotIn("A106", abilities)
        self.assertNotIn("攻击速度", fields["utub"])
        self.assertIn("150+力量×4", fields["utub"])

    def test_warglaive_item_mode_requires_equipment_slot(self) -> None:
        script = _script("scripts/warglaive/f.j")
        has_item = _function(script, "WGL_UnitHasItem")
        sync = _function(script, "WGL_SyncUnit")

        self.assertIn(
            "if WGL_ITEM_ACTIVE and WGL_USE_EQUIPMENT_SLOTS then\n"
            "        return WGL_HasEquippedItem(u, itemId)",
            has_item,
        )
        self.assertIn(
            "BlzUnitItemInEquipmentSlot",
            _function(script, "WGL_HasEquippedItem"),
        )
        item_branch = sync[
            sync.index("if WGL_ITEM_ACTIVE then") :
            sync.index("return\n    endif", sync.index("WGL_ITEM_ACTIVE"))
        ]
        self.assertIn(
            "call UnitAddAbility(u, WGL_SEALED_AGILITY_ABILITY)",
            item_branch,
        )
        self.assertIn(
            "call UnitRemoveAbility(u, WGL_SEALED_AGILITY_ABILITY)",
            item_branch,
        )
        self.assertNotIn("WGL_SEALED_CHARGE_ABILITY", item_branch)
        self.assertIn(
            "if WGL_HasAgilityTalent(u) and not hasFull then",
            item_branch,
        )
        self.assertIn(
            "if WGL_ITEM_ACTIVE then\n"
            "        if hasFull then\n"
            "            call WGL_HideItemPassives(u)\n"
            "        endif\n"
            "        if sealedActive then",
            sync,
        )
        self.assertLess(
            sync.index("set hasFull = WGL_HasFullWarglaive(u)"),
            sync.index("if WGL_ITEM_ACTIVE then"),
        )
        self.assertNotIn(
            "call UnitAddAbility(u, 'A113')",
            sync[: sync.index("if WGL_ITEM_ACTIVE then")],
        )

        item_event = _function(script, "WGL_OnItemEvent")
        self.assertIn(
            "if not WGL_ITEM_ACTIVE and GetTriggerEventId() == "
            "EVENT_PLAYER_UNIT_DROP_ITEM",
            item_event,
        )

    def test_wings_pickup_does_not_bypass_warglaive_equipment_slot(
        self,
    ) -> None:
        script = _script("scripts/wings/f.j")
        pickup = _function(script, "WG_OnArtifactPickup")

        self.assertIn("WG_EnforceArtifactExclusivity(u, it)", pickup)
        self.assertNotIn("UnitAddAbility(u, 'A113')", pickup)
        self.assertNotIn("UnitMakeAbilityPermanent(u, true, 'A113')", pickup)

    def test_frostmourne_item_mode_script_effects_require_equipment_slot(
        self,
    ) -> None:
        script = _script("scripts/frostmourne/f.j")
        get_item = _function(script, "FR_GetItemOfType")
        equipped = _function(script, "FR_GetEquippedItemOfType")

        self.assertIn(
            "if FR_ITEM_ACTIVE and FR_USE_EQUIPMENT_SLOTS then\n"
            "        return FR_GetEquippedItemOfType(u, itemId)",
            get_item,
        )
        self.assertIn("BlzUnitItemInEquipmentSlot", equipped)

    def test_archimonde_hand_item_mode_requires_equipment_slot(self) -> None:
        script = _script("scripts/wings/f.j")
        get_hand = _function(script, "WG_GetHandItem")
        has_sealed = _function(script, "WG_HasSealedHandItem")

        self.assertIn(
            "if WG_ITEM_ACTIVE and WG_USE_EQUIPMENT_SLOTS then\n"
            "        set it = WG_GetEquippedItemOfType(u, WG_HAND_ITEM)",
            get_hand,
        )
        self.assertIn(
            "return WG_GetEquippedItemOfType(u, 'I107')",
            get_hand,
        )
        self.assertIn(
            "set it = WG_GetEquippedItemOfType(u, 'I107')",
            has_sealed,
        )

    def test_no_new_backpack_item_mode_uses_normal_inventory(self) -> None:
        with (
            mock.patch.dict(
                os.environ,
                {"ALAS_NEW_BACKPACK": "0"},
                clear=False,
            ),
            tempfile.TemporaryDirectory() as temp,
        ):
            wing, frost, warglaive = ITEM.prepare_jass_item_scripts(
                Path(temp),
                ROOT / "scripts" / "wings",
                ROOT / "scripts" / "frostmourne",
                ROOT / "scripts" / "warglaive",
            )
            texts = {
                "wing": (wing / "g.j").read_text(encoding="utf-8"),
                "frost": (frost / "g.j").read_text(encoding="utf-8"),
                "warglaive": (
                    warglaive / "g.j"
                ).read_text(encoding="utf-8"),
            }

        for key, flag in (
            ("wing", "WG_USE_EQUIPMENT_SLOTS = false"),
            ("frost", "FR_USE_EQUIPMENT_SLOTS = false"),
            ("warglaive", "WGL_USE_EQUIPMENT_SLOTS = false"),
        ):
            self.assertIn(flag, texts[key])

        with mock.patch.dict(
            os.environ,
            {"ALAS_NEW_BACKPACK": "1"},
            clear=False,
        ):
            self.assertTrue(ITEM.selected_new_backpack())
        with mock.patch.dict(
            os.environ,
            {"ALAS_NEW_BACKPACK": "0"},
            clear=False,
        ):
            self.assertFalse(ITEM.selected_new_backpack())

    def test_hand_passives_follow_equipment_slot_immediately(self) -> None:
        script = _script("scripts/wings/f.j")
        sync = _function(script, "WG_SyncHandItemAbilities")
        event = _function(script, "WG_OnEquipmentItemEvent")

        self.assertIn("set enabled = WG_HasHandItem(u)", sync)
        self.assertNotIn(
            "BlzUnitDisableAbility(u, WG_FINGER_ABILITY",
            sync,
        )
        for ability in (
            "WG_HAND_AURA",
            "WG_HAND_SPEED",
            "WG_HAND_BASH",
        ):
            self.assertIn(
                "call BlzUnitDisableAbility(u, %s, not enabled, not enabled)"
                % ability,
                sync,
            )
        self.assertGreaterEqual(
            event.count("call WG_SyncHandItemAbilities(u)"),
            2,
        )

    def test_sealed_warglaive_runtime_stats_follow_equipped_item(
        self,
    ) -> None:
        script = _script("scripts/warglaive/f.j")
        sync = _function(script, "WGL_SyncUnit")

        self.assertIn("if WGL_ITEM_ACTIVE then", sync)
        self.assertIn(
            "call UnitAddAbility(u, WGL_SEALED_AGILITY_ABILITY)",
            sync,
        )
        self.assertIn(
            "call UnitRemoveAbility(u, WGL_SEALED_AGILITY_ABILITY)",
            sync,
        )
        self.assertIn(
            "call BlzUnitHideAbility(u, WGL_SEALED_AGILITY_ABILITY, true)",
            sync,
        )
        self.assertNotIn(
            "return true",
            sync[sync.index("if WGL_ITEM_ACTIVE then"):
                 sync.index("if hasFull then")],
        )

    def test_sealed_frostmourne_runtime_stats_follow_equipped_item(
        self,
    ) -> None:
        script = _script("scripts/frostmourne/f.j")
        sync = _function(script, "FR_SyncItemStats")
        passive = _function(script, "FR_SyncHiddenItemPassive")
        ability_sync = _function(script, "FR_SyncAbility")

        for ability in (
            "FR_SEALED_ATTACK_ABILITY",
            "FR_SEALED_REGEN_ABILITY",
        ):
            self.assertIn(ability, sync)
        self.assertNotIn("FR_FULL_REGEN_ABILITY", sync)
        self.assertIn("call UnitAddAbility(u, abilityId)", passive)
        self.assertIn("call UnitRemoveAbility(u, abilityId)", passive)
        self.assertIn(
            "call BlzUnitHideAbility(u, abilityId, true)",
            passive,
        )
        self.assertIn(
            "call FR_SyncItemStats(u, sealedActive)",
            ability_sync,
        )

    def test_finger_kills_leave_no_corpse_and_preserve_soul_gain(self) -> None:
        script = _script("scripts/wings/f.j")
        finger = _function(script, "WG_OnFinger")

        eligible = finger.index("WG_IsFingerSoulEligible(caster, target)")
        explode = finger.index("call SetUnitExploded(target, true)")
        damage = finger.index("call UnitDamageTarget(")
        restore = finger.index("call SetUnitExploded(target, false)")

        self.assertLess(eligible, explode)
        self.assertLess(explode, damage)
        self.assertLess(damage, restore)
        self.assertIn("local boolean awardSoul = false", finger)
        self.assertIn("local boolean targetKilled = false", finger)
        self.assertIn("if awardSoul and targetKilled then", finger)


if __name__ == "__main__":
    unittest.main()
