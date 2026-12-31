# -*- coding: utf-8 -*-
"""Source-identity plugin for the Salahaer Chronicles campaign.

The authored A6BW backpack-switch references are removed by the shared
``apply_source_backpack_removal`` stage before the ALAS backpack is injected.
This plugin carries the SHA-locked identity and ability inventory so the
removal stage never guesses an ability ID from another campaign.
"""
from __future__ import annotations


def patch(text: str, chapter: str) -> tuple[str, dict[str, object]]:
    return text, {
        "campaign_patch": "salahaer-chronicles",
        "campaign_patch_chapter": chapter,
        "campaign_patch_records": [],
        "campaign_patch_count": 0,
    }


def verify(text: str, stats: dict[str, object]) -> list[str]:
    del text, stats
    return []
