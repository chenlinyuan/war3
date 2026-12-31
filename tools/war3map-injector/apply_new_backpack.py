#!/usr/bin/env python3
"""Add the configurable Reforged new-backpack UI to a map or campaign."""

from __future__ import annotations

import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main")]
for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        _stream.reconfigure(errors="replace")

import merge_w3obj as M  # noqa: E402
import objparse as O  # noqa: E402
import war3mpq as W  # noqa: E402
import campaign_paths as CAMP  # noqa: E402
from doctor.data import objects as OBJ  # noqa: E402
from doctor.data import w3i as W3I  # noqa: E402
from port_item_skill_campaign import set_object_mod_value  # noqa: E402


BACKPACK_ID = "B30B"
AGILITY_BACKPACK_ID_BASE = "Y000"
AGILITY_BACKPACK_ID_END = "Y063"
CURRENT_AGILITY_BACKPACK_BASE = AGILITY_BACKPACK_ID_BASE
JASS_SCRIPT_NAMES = (
    "war3map.j",
    r"scripts\war3map.j",
    r"Scripts\war3map.j",
)
LUA_SCRIPT_NAMES = (
    "war3map.lua",
    r"scripts\war3map.lua",
    r"Scripts\war3map.lua",
)
PANEL_ABILITIES = {
    "inventory": "AIni",
    "equipment": "AEqu",
    "stats": "ASde",
    "talents": "ATal",
}
PANEL_LABELS = {
    "inventory": "30 格背包",
    "equipment": "装备栏",
    "stats": "属性面板",
    "talents": "天赋栏",
}
DEFAULT_PANELS = ("inventory", "stats")
BACKPACK_NAME = "背包"
BACKPACK_TOOLTIP = "点击打开背包，可存放额外物品。"
BACKPACK_DESCRIPTION = "背包"

def agility_backpack_end_id(base_id: str) -> str:
    if len(base_id) != 4 or not base_id[1:].isdigit():
        raise ValueError(
            "agility backpack base must be a letter plus three digits"
        )
    return base_id[0] + "%03d" % (int(base_id[1:]) + 63)


def jass_runtime(agility_backpack_base_id: str | None = None) -> str:
    base_id = (
        agility_backpack_base_id
        if agility_backpack_base_id is not None
        else CURRENT_AGILITY_BACKPACK_BASE
    )
    if base_id == AGILITY_BACKPACK_ID_BASE:
        return JASS_FUNCTIONS
    return JASS_FUNCTIONS.replace(
        AGILITY_BACKPACK_ID_BASE,
        base_id,
    ).replace(
        AGILITY_BACKPACK_ID_END,
        agility_backpack_end_id(base_id),
    )


JASS_GLOBALS = """group ALAS_B30B_SCAN_GROUP = null
region ALAS_B30B_REGION = null
rect ALAS_B30B_RECT = null
trigger ALAS_B30B_ENTER_TRIGGER = null
trigger ALAS_B30B_ORDER_TRIGGER = null
boolean ALAS_B30B_INITED = false
hashtable ALAS_B30B_STATE_TABLE = null
timer ALAS_B30B_LOG_CLOCK = null
integer ALAS_B30B_LOG_SEQ = 0
integer ALAS_B30B_LOG_NEXT = 0
integer ALAS_B30B_LOG_COUNT = 0
integer ALAS_B30B_LOG_SIZE = 80
string array ALAS_B30B_LOG_LINES
boolean ALAS_B30B_GRANT_GENERIC = true
boolean ALAS_B30B_TALENT_FALLBACK = false
"""

JASS_FUNCTIONS = """function ALAS_B30B_NoOp takes nothing returns nothing
endfunction

function ALAS_B30B_LogAppend takes string line returns nothing
    local integer slot = 0
    set ALAS_B30B_LOG_SEQ = ALAS_B30B_LOG_SEQ + 1
    set slot = ModuloInteger(ALAS_B30B_LOG_NEXT, ALAS_B30B_LOG_SIZE)
    set ALAS_B30B_LOG_LINES[slot] = "[BACKPACK " + I2S(ALAS_B30B_LOG_SEQ) + "] t=" + R2S(TimerGetElapsed(ALAS_B30B_LOG_CLOCK)) + " " + line
    set ALAS_B30B_LOG_NEXT = ModuloInteger(ALAS_B30B_LOG_NEXT + 1, ALAS_B30B_LOG_SIZE)
    if ALAS_B30B_LOG_COUNT < ALAS_B30B_LOG_SIZE then
        set ALAS_B30B_LOG_COUNT = ALAS_B30B_LOG_COUNT + 1
    endif
endfunction

function ALAS_B30B_LogFlush takes nothing returns nothing
    local integer i = 0
    local integer start = 0
    if ALAS_B30B_LOG_COUNT <= 0 then
        return
    endif
    set start = ALAS_B30B_LOG_NEXT - ALAS_B30B_LOG_COUNT
    if start < 0 then
        set start = start + ALAS_B30B_LOG_SIZE
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    loop
        exitwhen i >= ALAS_B30B_LOG_COUNT
        call Preload(ALAS_B30B_LOG_LINES[ModuloInteger(start + i, ALAS_B30B_LOG_SIZE)])
        set i = i + 1
    endloop
    call PreloadGenEnd("ALAS-BackpackLog.txt")
endfunction

function ALAS_B30B_FreeInventorySlots takes unit u returns integer
    local integer i = 0
    local integer count = 0
    loop
        exitwhen i > 5
        if UnitItemInSlot(u, i) == null then
            set count = count + 1
        endif
        set i = i + 1
    endloop
    return count
endfunction

function ALAS_B30B_HasBackpack takes unit u returns boolean
    local integer i = 0
    local integer itemId
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null then
            set itemId = GetItemTypeId(it)
            if itemId == 'B30B' or (itemId >= 'Z000' and itemId <= 'Z063') or (itemId >= 'Y000' and itemId <= 'Y063') then
                set it = null
                return true
            endif
        endif
        set i = i + 1
    endloop
    set it = null
    return false
endfunction

function ALAS_B30B_EnsureHero takes unit u, string reason returns nothing
    local integer unitId
    local real now
    local real lastAttempt
    local item bag
    local player p
    if not ALAS_B30B_GRANT_GENERIC then
        return
    endif
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if not IsUnitType(u, UNIT_TYPE_HERO) then
        return
    endif
    set p = GetOwningPlayer(u)
    if p == null or GetPlayerController(p) != MAP_CONTROL_USER or GetPlayerSlotState(p) != PLAYER_SLOT_STATE_PLAYING then
        return
    endif
    if ALAS_B30B_HasBackpack(u) then
        return
    endif
    set unitId = GetHandleId(u)
    set now = TimerGetElapsed(ALAS_B30B_LOG_CLOCK)
    if ALAS_B30B_TALENT_FALLBACK and now < 3.0 then
        return
    endif
    set lastAttempt = LoadReal(ALAS_B30B_STATE_TABLE, unitId, 0)
    if lastAttempt > 0.0 and now - lastAttempt < 1.0 then
        return
    endif
    call SaveReal(ALAS_B30B_STATE_TABLE, unitId, 0, now)
    if ALAS_B30B_FreeInventorySlots(u) <= 0 then
        call ALAS_B30B_LogAppend("event=BACKPACK_WAIT_FULL hero=" + GetUnitName(u) + " owner=" + GetPlayerName(GetOwningPlayer(u)) + " reason=" + reason)
        call ALAS_B30B_LogFlush()
        return
    endif
    set bag = UnitAddItemByIdSwapped('B30B', u)
    if bag != null and ALAS_B30B_HasBackpack(u) then
        call ALAS_B30B_LogAppend("event=BACKPACK_ADD_OK hero=" + GetUnitName(u) + " owner=" + GetPlayerName(GetOwningPlayer(u)) + " reason=" + reason + " free=" + I2S(ALAS_B30B_FreeInventorySlots(u)))
    else
        if bag != null then
            call RemoveItem(bag)
        endif
        call ALAS_B30B_LogAppend("event=BACKPACK_ADD_FAIL hero=" + GetUnitName(u) + " owner=" + GetPlayerName(GetOwningPlayer(u)) + " reason=" + reason + " free=" + I2S(ALAS_B30B_FreeInventorySlots(u)))
    endif
    call ALAS_B30B_LogFlush()
    set bag = null
endfunction

function ALAS_B30B_ScanInitial takes nothing returns nothing
    local unit u
    call GroupEnumUnitsInRect(ALAS_B30B_SCAN_GROUP, bj_mapInitialPlayableArea, null)
    loop
        set u = FirstOfGroup(ALAS_B30B_SCAN_GROUP)
        exitwhen u == null
        call GroupRemoveUnit(ALAS_B30B_SCAN_GROUP, u)
        call ALAS_B30B_EnsureHero(u, "scan")
    endloop
    set u = null
endfunction

function ALAS_B30B_OnEnter takes nothing returns nothing
    local unit u = GetTriggerUnit()
    call ALAS_B30B_EnsureHero(u, "enter")
    set u = null
endfunction

function ALAS_B30B_OnOrder takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local player p
    if u == null or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
        set u = null
        return
    endif
    set p = GetOwningPlayer(u)
    if p == null or GetPlayerController(p) != MAP_CONTROL_USER or GetPlayerSlotState(p) != PLAYER_SLOT_STATE_PLAYING then
        set p = null
        set u = null
        return
    endif
    call TriggerSleepAction(0.50)
    call ALAS_B30B_EnsureHero(u, "order")
    set p = null
    set u = null
endfunction

function ALAS_B30B_Init takes nothing returns nothing
    if ALAS_B30B_INITED then
        return
    endif
    set ALAS_B30B_INITED = true
    set ALAS_B30B_STATE_TABLE = InitHashtable()
    set ALAS_B30B_LOG_CLOCK = CreateTimer()
    call TimerStart(ALAS_B30B_LOG_CLOCK, 8640000.0, false, function ALAS_B30B_NoOp)
    set ALAS_B30B_SCAN_GROUP = CreateGroup()
    set ALAS_B30B_RECT = Rect(GetRectMinX(bj_mapInitialPlayableArea), GetRectMinY(bj_mapInitialPlayableArea), GetRectMaxX(bj_mapInitialPlayableArea), GetRectMaxY(bj_mapInitialPlayableArea))
    set ALAS_B30B_REGION = CreateRegion()
    call RegionAddRect(ALAS_B30B_REGION, ALAS_B30B_RECT)
    set ALAS_B30B_ENTER_TRIGGER = CreateTrigger()
    call TriggerRegisterEnterRegion(ALAS_B30B_ENTER_TRIGGER, ALAS_B30B_REGION, null)
    call TriggerAddAction(ALAS_B30B_ENTER_TRIGGER, function ALAS_B30B_OnEnter)
    set ALAS_B30B_ORDER_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(ALAS_B30B_ORDER_TRIGGER, EVENT_PLAYER_UNIT_ISSUED_ORDER)
    call TriggerAddAction(ALAS_B30B_ORDER_TRIGGER, function ALAS_B30B_OnOrder)
    call ALAS_B30B_LogAppend("event=INIT runtime=jass")
    call ALAS_B30B_LogFlush()
    call TimerStart(CreateTimer(), 0.75, false, function ALAS_B30B_ScanInitial)
endfunction
"""

JASS_ENTRY = "call ALAS_B30B_Init()\n"

LUA_RUNTIME = """
do
    local grantGeneric = true
    local talentFallback = false
    local logLines = {}
    local logSeq = 0
    local function logFlush()
        PreloadGenClear()
        PreloadGenStart()
        for _, line in ipairs(logLines) do
            Preload(line)
        end
        PreloadGenEnd("ALAS-BackpackLog.txt")
    end
    local function logEvent(line)
        logSeq = logSeq + 1
        table.insert(logLines, "[BACKPACK " .. logSeq .. "] " .. line)
        if #logLines > 80 then
            table.remove(logLines, 1)
        end
        logFlush()
    end
    local scanGroup = CreateGroup()
    local runtimeClock = CreateTimer()
    TimerStart(runtimeClock, 8640000.0, false, function()
    end)
    local areaRect = Rect(GetRectMinX(bj_mapInitialPlayableArea), GetRectMinY(bj_mapInitialPlayableArea), GetRectMaxX(bj_mapInitialPlayableArea), GetRectMaxY(bj_mapInitialPlayableArea))
    local enterRegion = CreateRegion()
    RegionAddRect(enterRegion, areaRect)
    local function hasBackpack(u)
        local i = 0
        while i <= 5 do
            local it = UnitItemInSlot(u, i)
            if it ~= nil then
                local itemId = GetItemTypeId(it)
                if itemId == FourCC("B30B") or (itemId >= FourCC("Z000") and itemId <= FourCC("Z063")) or (itemId >= FourCC("Y000") and itemId <= FourCC("Y063")) then
                    return true
                end
            end
            i = i + 1
        end
        return false
    end
    local function freeSlots(u)
        local count = 0
        local i = 0
        while i <= 5 do
            if UnitItemInSlot(u, i) == nil then
                count = count + 1
            end
            i = i + 1
        end
        return count
    end
    local function ensureHero(u, reason)
        if not grantGeneric then
            return
        end
        if u == nil or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
            return
        end
        local p = GetOwningPlayer(u)
        if p == nil or GetPlayerController(p) ~= MAP_CONTROL_USER or GetPlayerSlotState(p) ~= PLAYER_SLOT_STATE_PLAYING then
            return
        end
        if hasBackpack(u) then
            return
        end
        if talentFallback and TimerGetElapsed(runtimeClock) < 3.0 then
            return
        end
        if freeSlots(u) <= 0 then
            logEvent("event=BACKPACK_WAIT_FULL hero=" .. GetUnitName(u) .. " owner=" .. GetPlayerName(GetOwningPlayer(u)) .. " reason=" .. reason)
            return
        end
        local bag = UnitAddItemByIdSwapped(FourCC("B30B"), u)
        if bag ~= nil and hasBackpack(u) then
            logEvent("event=BACKPACK_ADD_OK hero=" .. GetUnitName(u) .. " owner=" .. GetPlayerName(GetOwningPlayer(u)) .. " reason=" .. reason .. " free=" .. freeSlots(u))
        else
            if bag ~= nil then
                RemoveItem(bag)
            end
            logEvent("event=BACKPACK_ADD_FAIL hero=" .. GetUnitName(u) .. " owner=" .. GetPlayerName(GetOwningPlayer(u)) .. " reason=" .. reason .. " free=" .. freeSlots(u))
        end
    end
    local function scanInitial()
        GroupEnumUnitsInRect(scanGroup, bj_mapInitialPlayableArea, nil)
        while true do
            local u = FirstOfGroup(scanGroup)
            if u == nil then
                break
            end
            GroupRemoveUnit(scanGroup, u)
            ensureHero(u, "scan")
        end
    end
    local enterTrigger = CreateTrigger()
    TriggerRegisterEnterRegion(enterTrigger, enterRegion, nil)
    TriggerAddAction(enterTrigger, function()
        ensureHero(GetTriggerUnit(), "enter")
    end)
    local orderTrigger = CreateTrigger()
    TriggerRegisterAnyUnitEventBJ(orderTrigger, EVENT_PLAYER_UNIT_ISSUED_ORDER)
    TriggerAddAction(orderTrigger, function()
        local u = GetTriggerUnit()
        local p
        local t
        if u == nil or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
            return
        end
        p = GetOwningPlayer(u)
        if p == nil or GetPlayerController(p) ~= MAP_CONTROL_USER or GetPlayerSlotState(p) ~= PLAYER_SLOT_STATE_PLAYING then
            return
        end
        t = CreateTimer()
        TimerStart(t, 0.50, false, function()
            ensureHero(u, "order")
            DestroyTimer(t)
        end)
    end)
    logEvent("event=INIT runtime=lua")
    TimerStart(CreateTimer(), 0.75, false, scanInitial)
end
"""


def run(args: list[str]) -> None:
    print(">>>", " ".join(args), flush=True)
    result = subprocess.run(
        args,
        cwd=str(HERE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={
            **os.environ,
            "PYTHONUTF8": "1",
            "PYTHONIOENCODING": "utf-8",
        },
    )
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, end="" if result.stderr.endswith("\n") else "\n")
    if result.returncode:
        raise SystemExit(
            "command failed (%d): %s" % (result.returncode, " ".join(args))
        )


def parse_panels(value: str) -> tuple[str, ...]:
    panels = tuple(
        item.strip().lower()
        for item in value.split(",")
        if item.strip()
    )
    unknown = [item for item in panels if item not in PANEL_ABILITIES]
    if unknown:
        raise SystemExit("unknown backpack panels: " + ", ".join(unknown))
    if len(set(panels)) != len(panels):
        raise SystemExit("duplicate backpack panel")
    if not panels:
        raise SystemExit("at least one backpack panel must be selected")
    return panels


def backpack_entry(panels: tuple[str, ...]) -> bytes:
    source = HERE / "_b30b_item.w3t"
    temp = Path(tempfile.gettempdir()) / "alas_b30b_template.w3t"
    temp.write_bytes(source.read_bytes())
    version, _original, custom = O.read_file(str(temp))
    entry = next(
        (item for item in custom if item["new"] == BACKPACK_ID),
        None,
    )
    temp.unlink(missing_ok=True)
    if version != 2 or entry is None:
        raise SystemExit("missing B30B template")
    abilities = ",".join(PANEL_ABILITIES[item] for item in panels)
    for mod in entry["mods"]:
        if mod[0] == "iabi":
            mod[4] = abilities
        elif mod[0] == "icid":
            mod[4] = "AIni" if "inventory" in panels else ""
        elif mod[0] == "unam":
            mod[4] = BACKPACK_NAME
        elif mod[0] == "utub":
            mod[4] = BACKPACK_TOOLTIP
        elif mod[0] == "ides":
            mod[4] = BACKPACK_DESCRIPTION
    single = Path(tempfile.gettempdir()) / "alas_b30b_single.w3t"
    single.write_bytes(O.build_bytes(2, [], [entry], "w3t"))
    data = single.read_bytes()
    single.unlink(missing_ok=True)
    return data


def merge_item_data(source: Path | None, work: Path) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    output = work / "war3map.w3t"
    single = work / "B30B.w3t"
    single.write_bytes(backpack_entry(CURRENT_PANELS))
    if source and source.is_file():
        M.merge_files(
            str(output),
            [str(source), str(single)],
            override_ids={BACKPACK_ID},
        )
    else:
        shutil.copy2(single, output)
    return output


def patch_map_info(source: Path, work: Path) -> Path:
    output = work / "war3map.w3i"
    if not source or not source.is_file():
        raise SystemExit("map is missing war3map.w3i")
    data = source.read_bytes()
    info = W3I.parse_or_tolerant(data)
    if int(info.get("version", 0)) < 31:
        raise SystemExit(
            "new backpack requires Reforged map-info v31 or newer"
        )
    info["game_data_set"] = 2
    info["game_data_version"] = 2
    output.write_bytes(W3I.write(info))
    return output


def prepare_jass_module(
    work: Path,
    universal_talents: bool | None = None,
    agility_backpack_base_id: str | None = None,
) -> Path:
    module = work / "jass-module"
    module.mkdir(parents=True, exist_ok=True)
    talent_fallback = (
        CURRENT_UNIVERSAL_TALENTS
        if universal_talents is None
        else bool(universal_talents)
    )
    fallback_value = "true" if talent_fallback else "false"
    globals_text = JASS_GLOBALS.replace(
        "boolean ALAS_B30B_GRANT_GENERIC = true",
        "boolean ALAS_B30B_GRANT_GENERIC = true",
    ).replace(
        "boolean ALAS_B30B_TALENT_FALLBACK = false",
        "boolean ALAS_B30B_TALENT_FALLBACK = " + fallback_value,
    )
    (module / "g.j").write_text(globals_text, encoding="utf-8")
    (module / "f.j").write_text(
        jass_runtime(agility_backpack_base_id),
        encoding="utf-8",
    )
    (module / "m.j").write_text(JASS_ENTRY, encoding="utf-8")
    return module


def lua_runtime(
    universal_talents: bool | None = None,
    agility_backpack_base_id: str | None = None,
) -> str:
    talent_fallback = (
        CURRENT_UNIVERSAL_TALENTS
        if universal_talents is None
        else bool(universal_talents)
    )
    fallback_value = "true" if talent_fallback else "false"
    runtime = LUA_RUNTIME.replace(
        "local grantGeneric = true",
        "local grantGeneric = true",
        1,
    ).replace(
        "local talentFallback = false",
        "local talentFallback = " + fallback_value,
        1,
    )
    base_id = (
        agility_backpack_base_id
        if agility_backpack_base_id is not None
        else CURRENT_AGILITY_BACKPACK_BASE
    )
    if base_id != AGILITY_BACKPACK_ID_BASE:
        end_id = agility_backpack_end_id(base_id)
        runtime = (
            runtime.replace(
                'FourCC("' + AGILITY_BACKPACK_ID_BASE + '")',
                'FourCC("' + base_id + '")',
            )
            .replace(
                'FourCC("' + AGILITY_BACKPACK_ID_END + '")',
                'FourCC("' + end_id + '")',
            )
            .replace(
                str(fourcc_literal_id(AGILITY_BACKPACK_ID_BASE)),
                str(fourcc_literal_id(base_id)),
            )
            .replace(
                str(fourcc_literal_id(AGILITY_BACKPACK_ID_END)),
                str(fourcc_literal_id(end_id)),
            )
        )
    return runtime


def talent_fallback_markers(universal_talents: bool) -> tuple[str, str]:
    value = "true" if universal_talents else "false"
    return (
        "local talentFallback = " + value,
        "ALAS_B30B_TALENT_FALLBACK = " + value,
    )


def fourcc_literal_id(token: str) -> int:
    if len(token) != 4:
        raise ValueError("FourCC tokens must contain exactly four characters")
    return sum(
        ord(character) << ((3 - index) * 8)
        for index, character in enumerate(token)
    )


def read_first_archive_file(archive, names: tuple[str, ...]) -> bytes:
    for name in names:
        data = archive.read_file(name)
        if data is not None:
            return data
    return b""


def extract_map_data(map_path: Path, work: Path) -> tuple[Path | None, Path | None, str, bytes]:
    work.mkdir(parents=True, exist_ok=True)
    archive = W.MPQArchive(str(map_path))
    try:
        item = archive.read_file("war3map.w3t")
        info = archive.read_file("war3map.w3i")
        jass = read_first_archive_file(archive, JASS_SCRIPT_NAMES)
        lua = read_first_archive_file(archive, LUA_SCRIPT_NAMES)
        if lua:
            script_kind = "lua"
            script = lua
        elif jass:
            script_kind = "jass"
            script = jass
        else:
            raise SystemExit("map has no readable script: " + str(map_path))
    finally:
        archive.close()
    item_path = work / "source.w3t"
    info_path = work / "source.w3i"
    if item is not None:
        item_path.write_bytes(item)
    else:
        item_path = None
    if info is None:
        info_path = None
    else:
        info_path.write_bytes(info)
    return item_path, info_path, script_kind, script


def patch_map_in_place(
    map_path: Path,
    work: Path,
    panels: tuple[str, ...],
) -> None:
    global CURRENT_PANELS
    CURRENT_PANELS = panels
    if work.exists() and any(work.iterdir()):
        raise SystemExit("new-backpack work directory is not empty: " + str(work))
    work.mkdir(parents=True, exist_ok=True)
    item_source, info_source, script_kind, script = extract_map_data(map_path, work)
    item = merge_item_data(item_source, work)
    info = patch_map_info(info_source, work)
    files = [item, info]
    if script_kind == "jass":
        module = prepare_jass_module(work)
        run(
            [
                sys.executable,
                str(HERE / "inject_native.py"),
                str(map_path),
                "--script",
                str(module),
                "--file",
                str(item) + "=war3map.w3t",
                "--file",
                str(info) + "=war3map.w3i",
                "--no-backup",
            ]
        )
    else:
        lua = work / "war3map.lua"
        runtime = lua_runtime()
        lua.write_bytes(script + runtime.encode("utf-8"))
        files.append(lua)
        run(
            [
                sys.executable,
                str(HERE / "inject_native.py"),
                str(map_path),
                "--file",
                str(item) + "=war3map.w3t",
                "--file",
                str(info) + "=war3map.w3i",
                "--file",
                str(lua) + "=war3map.lua",
                "--no-backup",
            ]
        )


def campaign_work(source: Path, work: Path) -> Path:
    if work.exists() and any(work.iterdir()):
        raise SystemExit("campaign work directory is not empty: " + str(work))
    work.mkdir(parents=True, exist_ok=True)
    run(
        [
            sys.executable,
            str(HERE / "port_wings_campaign.py"),
            "extract",
            str(source),
            "--work",
            str(work),
        ]
    )
    return work / "base"


def process_campaign(source: Path, output: Path, work: Path, panels: tuple[str, ...]) -> None:
    base = campaign_work(source, work / "extract")
    global CURRENT_PANELS
    CURRENT_PANELS = panels
    campaign_dir = work / "campaign"
    campaign_dir.mkdir(parents=True, exist_ok=True)
    campaign_item = base / "war3campaign.w3t"
    merge_item_data(
        campaign_item if campaign_item.is_file() else None,
        campaign_dir,
    )
    generated_campaign_item = campaign_dir / "war3map.w3t"
    campaign_item.write_bytes(generated_campaign_item.read_bytes())
    chapters = CAMP.chapter_paths(base)
    if not chapters:
        raise SystemExit(
            "campaign has no readable chapter maps: " + str(source)
        )
    for chapter in chapters:
        print("new backpack:", chapter.name)
        patch_map_in_place(
            chapter,
            work / "chapters" / chapter.stem,
            panels,
        )
    run(
        [
            sys.executable,
            str(HERE / "port_wings_campaign.py"),
            "pack",
            str(source),
            "--work",
            str(work / "extract"),
            "--out",
            str(output),
            "--chapters-only",
        ]
    )


def verify_map(
    map_path: Path,
    panels: tuple[str, ...],
    universal_talents: bool = False,
    agility_backpack_base_id: str | None = None,
) -> None:
    archive = W.MPQArchive(str(map_path))
    try:
        item_data = archive.read_file("war3map.w3t") or b""
        info_data = archive.read_file("war3map.w3i") or b""
        jass = read_first_archive_file(
            archive,
            JASS_SCRIPT_NAMES,
        ).decode("utf-8", "replace")
        lua = read_first_archive_file(
            archive,
            LUA_SCRIPT_NAMES,
        ).decode("utf-8", "replace")
    finally:
        archive.close()
    _version, entries, _consumed = OBJ.read_objects_bytes(
        item_data, False, "w3t", with_end=True
    )
    entry = next(
        (mods for _table, _old, new, mods in entries if new.replace("\0", "") == BACKPACK_ID),
        None,
    )
    if entry is None:
        raise SystemExit("B30B missing from " + str(map_path))
    fields = {
        mod[0]: (
            mod[4].decode("utf-8", "replace")
            if isinstance(mod[4], bytes)
            else mod[4]
        )
        for mod in entry
    }
    expected = ",".join(PANEL_ABILITIES[item] for item in panels)
    if fields.get("iabi") != expected:
        raise SystemExit("B30B.iabi mismatch: %r != %r" % (fields.get("iabi"), expected))
    info = W3I.parse_or_tolerant(info_data)
    if (info.get("game_data_set"), info.get("game_data_version")) != (2, 2):
        raise SystemExit("map-info is not Reforged 2/2")
    script = jass or lua
    script_is_lua = bool(lua) and not bool(jass)
    fallback_markers = talent_fallback_markers(universal_talents)
    if not any(marker in script for marker in fallback_markers):
        raise SystemExit(
            "new-backpack universal-talents grant mode mismatch: "
            + " or ".join(fallback_markers)
        )
    if "ALAS_B30B_EnsureHero" not in script and "local function ensureHero" not in script:
        raise SystemExit("new-backpack hero runtime missing")
    player_target_markers = (
        (
            "local p = GetOwningPlayer(u)",
            "GetPlayerController(p) ~= MAP_CONTROL_USER",
            "GetPlayerSlotState(p) ~= PLAYER_SLOT_STATE_PLAYING",
        )
        if script_is_lua
        else (
            "set p = GetOwningPlayer(u)",
            "GetPlayerController(p) != MAP_CONTROL_USER",
            "GetPlayerSlotState(p) != PLAYER_SLOT_STATE_PLAYING",
        )
    )
    for marker in player_target_markers:
        if marker not in script:
            raise SystemExit(
                "new-backpack player-owned hero filter missing: "
                + marker
            )
    agility_base = (
        agility_backpack_base_id
        if agility_backpack_base_id is not None
        else CURRENT_AGILITY_BACKPACK_BASE
    )
    agility_end = agility_backpack_end_id(agility_base)
    if script_is_lua:
        ownership_options = (
            (
                'FourCC("Z000")',
                'FourCC("Z063")',
                'FourCC("' + agility_base + '")',
                'FourCC("' + agility_end + '")',
            ),
            (
                str(fourcc_literal_id("Z000")),
                str(fourcc_literal_id("Z063")),
                str(fourcc_literal_id(agility_base)),
                str(fourcc_literal_id(agility_end)),
            ),
        )
        late_hero_options = (
            ("orderTrigger", "EVENT_PLAYER_UNIT_ISSUED_ORDER"),
            ("ALAS_B30B_OnOrder", "ALAS_B30B_ORDER_TRIGGER"),
        )
    else:
        ownership_options = (
            (
                "'Z000'",
                "'Z063'",
                "'" + agility_base + "'",
                "'" + agility_end + "'",
            ),
        )
        late_hero_options = (
            ("ALAS_B30B_OnOrder", "ALAS_B30B_ORDER_TRIGGER"),
        )
    if not any(
        all(marker in script for marker in option)
        for option in ownership_options
    ):
        raise SystemExit(
            "new-backpack talent-backpack ownership check missing"
        )
    if not any(
        all(marker in script for marker in option)
        for option in late_hero_options
    ):
        raise SystemExit("new-backpack late-hero order hook missing")
    for marker in (
        "ALAS-BackpackLog.txt",
        "BACKPACK_ADD_OK",
        "BACKPACK_ADD_FAIL",
        "BACKPACK_WAIT_FULL",
    ):
        if marker not in script:
            raise SystemExit(
                "new-backpack runtime log marker missing: " + marker
            )


CURRENT_PANELS: tuple[str, ...] = DEFAULT_PANELS
CURRENT_UNIVERSAL_TALENTS = False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("--output", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument(
        "--panels",
        default=",".join(DEFAULT_PANELS),
        help="inventory,equipment,stats,talents",
    )
    parser.add_argument(
        "--universal-talents",
        action="store_true",
        help="disable generic B30B grants and let Zxxx talent bags own grants",
    )
    parser.add_argument(
        "--agility-backpack-base",
        default=AGILITY_BACKPACK_ID_BASE,
        help="first Yxxx-style agility talent backpack item ID",
    )
    args = parser.parse_args()
    global CURRENT_UNIVERSAL_TALENTS, CURRENT_AGILITY_BACKPACK_BASE
    CURRENT_UNIVERSAL_TALENTS = bool(args.universal_talents)
    CURRENT_AGILITY_BACKPACK_BASE = args.agility_backpack_base
    agility_backpack_end_id(CURRENT_AGILITY_BACKPACK_BASE)
    source = Path(args.source).resolve()
    output = Path(args.output).resolve()
    work = Path(args.work).resolve()
    panels = parse_panels(args.panels)
    if not source.is_file():
        raise SystemExit("source not found: " + str(source))
    if output.exists():
        raise SystemExit("output already exists: " + str(output))
    if source.suffix.lower() == ".w3n":
        process_campaign(source, output, work, panels)
        outer = W.MPQArchive(str(output))
        try:
            chapters = [
                name for name in outer.listfile
                if name.lower().endswith((".w3x", ".w3m"))
            ]
        finally:
            outer.close()
        if not chapters:
            raise SystemExit("campaign has no chapters")
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            extract_work = temp_root / "check"
            base = campaign_work(output, extract_work)
            for chapter in CAMP.chapter_paths(base):
                verify_map(chapter, panels, CURRENT_UNIVERSAL_TALENTS)
    else:
        shutil.copy2(source, output)
        patch_map_in_place(output, work / "map", panels)
        verify_map(output, panels, CURRENT_UNIVERSAL_TALENTS)
    print("panels:", ",".join(panels))
    print("output:", output)
    print("bytes:", output.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
