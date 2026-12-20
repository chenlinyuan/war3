from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def _script(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _function(text: str, name: str) -> str:
    start = text.index("function " + name + " takes")
    end = text.index("endfunction", start) + len("endfunction")
    return text[start:end]


class ItemModeArtifactOwnershipTests(unittest.TestCase):
    def test_warglaive_item_mode_requires_equipment_slot(self) -> None:
        script = _script("scripts/warglaive/f.j")
        has_item = _function(script, "WGL_UnitHasItem")
        sync = _function(script, "WGL_SyncUnit")

        self.assertIn(
            "if WGL_ITEM_ACTIVE then\n"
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
        self.assertNotIn("'A113'", item_branch)
        self.assertIn(
            "if WGL_ITEM_ACTIVE then\n"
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

    def test_frostmourne_item_mode_requires_equipment_slot(self) -> None:
        script = _script("scripts/frostmourne/f.j")
        get_item = _function(script, "FR_GetItemOfType")
        equipped = _function(script, "FR_GetEquippedItemOfType")

        self.assertIn(
            "if FR_ITEM_ACTIVE then\n"
            "        return FR_GetEquippedItemOfType(u, itemId)",
            get_item,
        )
        self.assertIn("BlzUnitItemInEquipmentSlot", equipped)

    def test_archimonde_hand_item_mode_requires_equipment_slot(self) -> None:
        script = _script("scripts/wings/f.j")
        get_hand = _function(script, "WG_GetHandItem")
        has_sealed = _function(script, "WG_HasSealedHandItem")

        self.assertIn(
            "if WG_ITEM_ACTIVE then\n"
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

    def test_hand_passives_follow_equipment_slot_immediately(self) -> None:
        script = _script("scripts/wings/f.j")
        sync = _function(script, "WG_SyncHandItemAbilities")
        event = _function(script, "WG_OnEquipmentItemEvent")

        self.assertIn("set enabled = WG_HasHandItem(u)", sync)
        for ability in (
            "WG_FINGER_ABILITY",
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
            "FR_FULL_REGEN_ABILITY",
            "FR_SEALED_ATTACK_ABILITY",
            "FR_SEALED_REGEN_ABILITY",
        ):
            self.assertIn(ability, sync)
        self.assertIn("call UnitAddAbility(u, abilityId)", passive)
        self.assertIn("call UnitRemoveAbility(u, abilityId)", passive)
        self.assertIn(
            "call BlzUnitHideAbility(u, abilityId, true)",
            passive,
        )
        self.assertIn(
            "call FR_SyncItemStats(u, fullActive, sealedActive)",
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
