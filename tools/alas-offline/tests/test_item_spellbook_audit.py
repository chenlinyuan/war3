from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
sys.path.insert(
    0,
    str(ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"),
)

import offline_core  # noqa: E402


class ItemSpellbookAuditTests(unittest.TestCase):
    def test_release_audit_does_not_block_on_a116_spellbook_flag(self) -> None:
        source = inspect.getsource(
            offline_core.OfflineBuilder._audit_lua_release
        )
        self.assertNotIn("A116", source)
        self.assertNotIn("internal item spellbook", source)


if __name__ == "__main__":
    unittest.main()
