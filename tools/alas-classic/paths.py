from __future__ import annotations

import sys
from pathlib import Path


def workspace_root() -> Path:
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        return Path(bundled)
    return Path(__file__).resolve().parents[2]


ROOT = workspace_root()
INJECTOR = ROOT / "tools" / "war3map-injector"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
SCRIPTS = ROOT / "scripts"
HEROES = ROOT / "heroes"
STATIC_DIR = Path(__file__).resolve().parent
