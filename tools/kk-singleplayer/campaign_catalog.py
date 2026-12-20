# -*- coding: utf-8 -*-
"""Filesystem and cache helpers for the map/campaign picker."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Mapping


CAMPAIGN_SUFFIX = ".w3n"
MAP_SUFFIXES = (".w3x", ".w3m")
SOURCE_SUFFIXES = (CAMPAIGN_SUFFIX, *MAP_SUFFIXES)
COLOR_TAG = re.compile(r"\|c[0-9a-fA-F]{8}|\|r", re.I)


@dataclass(frozen=True)
class CampaignFile:
    path: Path
    size: int
    mtime_ns: int

    @property
    def filename(self) -> str:
        return self.path.name

    @property
    def modified_text(self) -> str:
        return datetime.fromtimestamp(self.mtime_ns / 1_000_000_000).strftime(
            "%Y-%m-%d %H:%M"
        )

    @property
    def kind(self) -> str:
        return "campaign" if self.is_campaign else "map"

    @property
    def is_campaign(self) -> bool:
        return self.path.suffix.casefold() == CAMPAIGN_SUFFIX

    @property
    def is_map(self) -> bool:
        return self.path.suffix.casefold() in MAP_SUFFIXES


def _discover_files(
    source: Path,
    *,
    suffixes: tuple[str, ...],
    recursive: bool,
    excluded_directories: set[str] | frozenset[str],
) -> list[CampaignFile]:
    allowed = {suffix.casefold() for suffix in suffixes}
    source = Path(source).resolve()
    if source.is_file():
        candidates = [source] if source.suffix.casefold() in allowed else []
    elif source.is_dir():
        candidates = []
        if recursive:
            excluded = {name.casefold() for name in excluded_directories}
            for root, directories, filenames in os.walk(source):
                directories[:] = [
                    name
                    for name in directories
                    if name.casefold() not in excluded and not name.startswith(".")
                ]
                for filename in filenames:
                    path = Path(root) / filename
                    if path.suffix.casefold() in allowed:
                        candidates.append(path)
        else:
            candidates = [
                path
                for path in source.iterdir()
                if path.is_file() and path.suffix.casefold() in allowed
            ]
    else:
        return []

    result: list[CampaignFile] = []
    for path in sorted(candidates, key=lambda value: str(value).casefold()):
        try:
            stat = path.stat()
        except OSError:
            continue
        result.append(
            CampaignFile(
                path=path.resolve(),
                size=stat.st_size,
                mtime_ns=stat.st_mtime_ns,
            )
        )
    return result


def discover_source_files(
    source: Path,
    *,
    recursive: bool = True,
    excluded_directories: set[str] | frozenset[str] = frozenset(),
) -> list[CampaignFile]:
    """Discover map and campaign archives supported by the converter."""
    return _discover_files(
        source,
        suffixes=SOURCE_SUFFIXES,
        recursive=recursive,
        excluded_directories=excluded_directories,
    )


def discover_campaign_files(
    source: Path,
    *,
    recursive: bool = True,
    excluded_directories: set[str] | frozenset[str] = frozenset(),
) -> list[CampaignFile]:
    return _discover_files(
        source,
        suffixes=(CAMPAIGN_SUFFIX,),
        recursive=recursive,
        excluded_directories=excluded_directories,
    )


def cache_record(
    info: CampaignFile,
    payload: Mapping[str, object],
) -> dict[str, object]:
    return {
        "mtime_ns": info.mtime_ns,
        "size": info.size,
        "payload": dict(payload),
    }


def cached_payload(
    cache: Mapping[str, object],
    info: CampaignFile,
) -> dict[str, object] | None:
    entry = cache.get(str(info.path))
    if not isinstance(entry, dict):
        return None
    if entry.get("mtime_ns") != info.mtime_ns or entry.get("size") != info.size:
        return None
    payload = entry.get("payload")
    return dict(payload) if isinstance(payload, dict) else None


def campaign_title(
    payload: Mapping[str, object] | None,
    fallback: str,
) -> str:
    title = str((payload or {}).get("title") or "").strip()
    title = COLOR_TAG.sub("", title).strip()
    return title or fallback


def row_values(
    info: CampaignFile,
    payload: Mapping[str, object] | None,
    status: str,
    source_root: Path,
) -> tuple[str, str, str, str, str, str]:
    try:
        display_path = str(info.path.relative_to(source_root))
    except ValueError:
        display_path = info.path.name
    if payload and payload.get("kind") == "map":
        chapter_text = "单图"
    else:
        chapters = payload.get("chapter_count", "") if payload else ""
        chapter_text = str(chapters) if chapters != "" else "—"
    return (
        campaign_title(payload, info.path.stem),
        chapter_text,
        format_size(info.size),
        info.modified_text,
        status,
        display_path,
    )


def format_size(value: int) -> str:
    size = float(max(0, value))
    if size >= 1024 ** 3:
        return "%.2f GiB" % (size / 1024 ** 3)
    if size >= 1024 ** 2:
        return "%.1f MiB" % (size / 1024 ** 2)
    if size >= 1024:
        return "%.1f KiB" % (size / 1024)
    return "%d B" % int(size)
