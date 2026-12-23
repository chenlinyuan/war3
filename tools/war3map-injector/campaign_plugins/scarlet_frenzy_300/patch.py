# -*- coding: utf-8 -*-
"""Source-specific script entry for Scarlet Frenzy 3.0.

The campaign model change is object data, not script state.  This entry keeps
the shared plugin dispatch contract and records the chapter ownership.
"""
from __future__ import annotations

from .chapter_rules import CHAPTERS, chapter_key


def patch(text: str, chapter: str) -> tuple[str, dict[str, object]]:
    key = chapter_key(chapter)
    return text, {
        "campaign_patch": "scarlet-frenzy-300",
        "campaign_patch_chapter": key,
        "campaign_patch_unknown_chapter": key not in CHAPTERS,
        "campaign_patch_records": [],
        "campaign_patch_count": 0,
    }


def verify(text: str, stats: dict[str, object]) -> list[str]:
    del text
    return ["unknown-chapter"] if stats.get("campaign_patch_unknown_chapter") else []
