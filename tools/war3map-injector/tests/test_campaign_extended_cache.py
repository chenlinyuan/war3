# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import campaign_extended_cache as CACHE  # noqa: E402


class CampaignExtendedCacheTests(unittest.TestCase):
    def test_extended_cache_is_scoped_to_salahaer(self) -> None:
        self.assertTrue(
            CACHE.enabled_for("salahaer-chronicles", True)
        )
        self.assertFalse(
            CACHE.enabled_for("salahaer-chronicles", False)
        )
        self.assertFalse(
            CACHE.enabled_for("garithos-human", True)
        )
        self.assertFalse(CACHE.enabled_for(None, True))

    def test_capture_runs_before_inventory_mutation_and_restore_is_queued(
        self,
    ) -> None:
        script = (
            b"function Trig_winActions takes nothing returns nothing\n"
            b"    call InitGameCacheBJ(\"SLHE.w3v\")\n"
            b"    call ForGroupBJ(ydl_group, function Trig_Capture)\n"
            b"    set TT_STORE = StoreUnitBJ(udg_Noita, \"Noita\", \"C1\", GetLastCreatedGameCacheBJ())\n"
            b"    call SaveGameCache(GetLastCreatedGameCacheBJ())\n"
            b"endfunction\n"
            b"function Trig_loadActions takes nothing returns nothing\n"
            b"    call InitGameCacheBJ(\"SLHE.w3v\")\n"
            b"    call RestoreUnitLocFacingAngleBJ(\"Noita\", \"C1\", GetLastCreatedGameCacheBJ(), Player(4), null, 0.0)\n"
            b"endfunction\n"
        )

        patched, records = CACHE.patch_script(script)
        text = patched.decode("utf-8")

        self.assertEqual(records, {"captures": 1, "restores": 1})
        self.assertIn(CACHE.CAPTURE_MARKER.decode(), text)
        self.assertIn(CACHE.RESTORE_MARKER.decode(), text)
        self.assertLess(
            text.index("InitGameCacheBJ"),
            text.index("ALAS_CC_CaptureExtendedInventory"),
        )
        self.assertLess(
            text.index("ALAS_CC_CaptureExtendedInventory"),
            text.index("ForGroupBJ"),
        )
        self.assertLess(
            text.index("RestoreUnitLocFacingAngleBJ"),
            text.index("ALAS_CC_QueueRestore"),
        )
        self.assertEqual(
            CACHE.patch_script(patched),
            (patched, {"captures": 0, "restores": 0}),
        )

    def test_runtime_restores_bag_equipment_and_talent_snapshot(
        self,
    ) -> None:
        runtime = CACHE.jass_runtime(True)

        self.assertIn(
            "function ALAS_CC_CaptureExtendedInventory takes",
            runtime,
        )
        self.assertIn("UnitExtendedInventorySize(u)", runtime)
        self.assertIn("UnitItemInBagSlot(u, slot)", runtime)
        self.assertIn("BlzUnitItemInEquipmentSlot", runtime)
        self.assertIn("UnitEquipItem(u, it)", runtime)
        self.assertIn(
            "call TT_CampaignCaptureTalentForStore(u)",
            runtime,
        )
        self.assertIn("TT_CampaignRestoreTalentSnapshot", runtime)
        self.assertIn("CAMPAIGN_EXTENDED_RESTORE", runtime)
        capture_body = runtime[
            runtime.index("function ALAS_CC_CaptureExtendedInventory takes"):
            runtime.index("function ALAS_CC_EnsureBackpack takes")
        ]
        self.assertLess(
            capture_body.index(
                "call TT_CampaignCaptureTalentForStore(u)"
            ),
            capture_body.index(
                'call StoreInteger(cache, "ALASEXT"'
            ),
        )

    def test_runtime_without_talents_does_not_reference_talent_module(
        self,
    ) -> None:
        runtime = CACHE.jass_runtime(False)

        self.assertNotIn("TT_CampaignCaptureTalentForStore", runtime)
        self.assertNotIn("TT_CampaignRestoreTalentSnapshot", runtime)
        self.assertIn("No talent snapshot module", runtime)

    def test_module_is_created_with_all_injection_parts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            root = CACHE.prepare_module(
                Path(temp_name),
                restore_talents=True,
            )

            self.assertTrue((root / "g.j").is_file())
            self.assertTrue((root / "f.j").is_file())
            self.assertTrue((root / "m.j").is_file())
            self.assertIn(
                "unit array ALAS_CC_QUEUE_UNIT",
                (root / "g.j").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "CAMPAIGN_EXTENDED_RESTORE",
                (root / "f.j").read_text(encoding="utf-8"),
            )

    def test_verify_rejects_missing_runtime(self) -> None:
        self.assertTrue(CACHE.verify_script(b"function main takes nothing returns nothing\nendfunction"))
        self.assertEqual(
            CACHE.verify_script(
                b"// ALAS_CAMPAIGN_EXTENDED_CACHE_V1\n"
                b"function ALAS_CC_CaptureExtendedInventory takes unit u returns nothing\n"
                b"endfunction\n"
                b"function ALAS_CC_QueueRestore takes gamecache c returns nothing\n"
                b"endfunction\n"
                b"function ALAS_CC_ProcessQueue takes nothing returns nothing\n"
                b"endfunction\n"
                b"function ALAS_CC_RestoreOne takes unit u returns boolean\n"
                b"endfunction\n"
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
