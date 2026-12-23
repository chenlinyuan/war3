# -*- coding: utf-8 -*-
"""Chapter inventory for Scarlet Frenzy 3.0."""
from __future__ import annotations

from pathlib import PureWindowsPath


CHAPTERS = frozenset(
    {
        "Curtain.w3x",
        "ScarletCrusader01.w3x",
        "ScarletCrusader02.w3x",
        "ScarletCrusader03.w3x",
        "ScarletCrusader04.w3x",
        "ScarletCrusader05.w3x",
        "ScarletCrusader05Interlude.w3x",
        "ScarletCrusader06.w3x",
        "ScarletCrusaderFinale.w3x",
    }
)


def chapter_key(chapter: str) -> str:
    return PureWindowsPath(str(chapter).replace("/", "\\")).name
