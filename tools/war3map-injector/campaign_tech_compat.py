"""Grant legacy upgrades required by inherited campaign abilities."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import war3mpq as W


ROBS_SIGNALS = (b"Robs", b"Aobs")


def data_needs_robs_compat(data: bytes) -> bool:
    return any(signal in data for signal in ROBS_SIGNALS)


def _archive_needs_robs_compat(archive: W.MPQArchive) -> bool:
    for internal in (
        "war3campaign.w3a",
        "war3campaign.w3u",
        "war3map.w3a",
        "war3map.w3u",
        "war3map.j",
        "war3map.lua",
        "scripts\\war3map.j",
        "scripts\\war3map.lua",
    ):
        if data_needs_robs_compat(archive.read_file(internal) or b""):
            return True
    return False


def needs_robs_compat(source: Path) -> bool:
    archive = W.MPQArchive(str(source))
    try:
        if _archive_needs_robs_compat(archive):
            return True
        chapters = [
            name
            for name in archive.listfile
            if name.lower().endswith((".w3x", ".w3m"))
        ]
        for name in chapters:
            data = archive.read_file(name)
            if not data:
                continue
            fd, temp_name = tempfile.mkstemp(
                suffix=Path(name).suffix,
            )
            os.close(fd)
            try:
                Path(temp_name).write_bytes(data)
                chapter = W.MPQArchive(temp_name)
                try:
                    if _archive_needs_robs_compat(chapter):
                        return True
                finally:
                    chapter.close()
            finally:
                Path(temp_name).unlink(missing_ok=True)
        return False
    finally:
        archive.close()


def prepare_bundle(work: Path) -> Path:
    script_dir = work / "legacy-tech-compat"
    script_dir.mkdir(parents=True, exist_ok=True)
    (script_dir / "g.j").write_text(
        "boolean ALAS_LEGACY_TECH_INITED = false\n",
        encoding="utf-8",
    )
    (script_dir / "f.j").write_text(
        """function ALAS_LegacyTechGrantRobs takes nothing returns nothing
    local integer i = 0
    local player p
    loop
        exitwhen i >= bj_MAX_PLAYERS
        set p = Player(i)
        if GetPlayerController(p) == MAP_CONTROL_USER and GetPlayerSlotState(p) == PLAYER_SLOT_STATE_PLAYING then
            if GetPlayerTechCount(p, 'Robs', true) < 1 then
                call SetPlayerTechResearched(p, 'Robs', 1)
            endif
        endif
        set p = null
        set i = i + 1
    endloop
endfunction

function ALAS_LegacyTechInit takes nothing returns nothing
    if ALAS_LEGACY_TECH_INITED then
        return
    endif
    set ALAS_LEGACY_TECH_INITED = true
    call ALAS_LegacyTechGrantRobs()
    call TimerStart(CreateTimer(), 0.10, false, function ALAS_LegacyTechGrantRobs)
endfunction
""",
        encoding="utf-8",
    )
    (script_dir / "m.j").write_text(
        "call ALAS_LegacyTechInit()\n",
        encoding="utf-8",
    )
    return script_dir
