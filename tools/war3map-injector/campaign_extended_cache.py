# -*- coding: utf-8 -*-
"""Persist Reforged extended inventory and equipment across JASS chapters."""
from __future__ import annotations

import re
from pathlib import Path


SECTION = "ALASEXT"
CAPTURE_MARKER = b"ALAS_CAMPAIGN_EXTENDED_CAPTURE_V1"
RESTORE_MARKER = b"ALAS_CAMPAIGN_EXTENDED_RESTORE_V1"
MODULE_MARKER = b"ALAS_CAMPAIGN_EXTENDED_CACHE_V1"
SUPPORTED_PROFILES = frozenset(("salahaer-chronicles",))


def enabled_for(profile_name: str | None, new_backpack: bool) -> bool:
    """Apply cross-chapter extended-state capture only to the campaign that needs it."""
    return bool(new_backpack and profile_name in SUPPORTED_PROFILES)

JASS_GLOBALS = """integer ALAS_CC_QUEUE_COUNT = 0
unit array ALAS_CC_QUEUE_UNIT
gamecache array ALAS_CC_QUEUE_CACHE
string array ALAS_CC_QUEUE_MISSION
string array ALAS_CC_QUEUE_KEY
integer array ALAS_CC_QUEUE_TRIES
timer ALAS_CC_QUEUE_TIMER = null
"""

JASS_FUNCTIONS = """// ALAS_CAMPAIGN_EXTENDED_CACHE_V1
function ALAS_CC_Prefix takes string missionKey, string key returns string
    return missionKey + ":" + key + ":"
endfunction

function ALAS_CC_HasBackpack takes unit u, integer backpackId returns boolean
    local integer slot = 0
    if u == null or backpackId == 0 or GetUnitTypeId(u) == 0 then
        return false
    endif
    loop
        exitwhen slot > 5
        if UnitItemInSlot(u, slot) != null and GetItemTypeId(UnitItemInSlot(u, slot)) == backpackId then
            return true
        endif
        set slot = slot + 1
    endloop
    return false
endfunction

function ALAS_CC_CaptureExtendedInventory takes unit u, gamecache cache, string missionKey, string key returns nothing
    local integer slot = 0
    local integer itemId = 0
    local integer charges = 0
    local integer backpackId = 0
    local integer backpackSlot = -1
    local integer bagSize = 0
    local string prefix
    local item it
    if u == null or cache == null or GetUnitTypeId(u) == 0 then
        return
    endif
@@CAPTURE_TALENTS@@
    set prefix = ALAS_CC_Prefix(missionKey, key)
    loop
        exitwhen slot > 5
        set it = UnitItemInSlot(u, slot)
        if it != null then
            set itemId = GetItemTypeId(it)
            if backpackId == 0 and (itemId == 'B30B' or (itemId >= 'Z000' and itemId <= 'Z063') or (itemId >= 'Y000' and itemId <= 'Y063')) then
                set backpackId = itemId
                set backpackSlot = slot
            endif
        endif
        set slot = slot + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    if bagSize < 0 then
        set bagSize = 0
    elseif bagSize > 30 then
        set bagSize = 30
    endif
    call StoreInteger(cache, "ALASEXT", prefix + "v", 1)
    call StoreInteger(cache, "ALASEXT", prefix + "bag-size", bagSize)
    call StoreInteger(cache, "ALASEXT", prefix + "backpack-id", backpackId)
    call StoreInteger(cache, "ALASEXT", prefix + "backpack-slot", backpackSlot)
    set slot = 0
    loop
        exitwhen slot >= 30
        set it = null
        if slot < bagSize then
            set it = UnitItemInBagSlot(u, slot)
        endif
        if it == null then
            set itemId = 0
            set charges = 0
        else
            set itemId = GetItemTypeId(it)
            set charges = GetItemCharges(it)
        endif
        call StoreInteger(cache, "ALASEXT", prefix + "bag:" + I2S(slot) + ":id", itemId)
        call StoreInteger(cache, "ALASEXT", prefix + "bag:" + I2S(slot) + ":charges", charges)
        set slot = slot + 1
    endloop
    set slot = 0
    loop
        exitwhen slot >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(slot))
        if it == null then
            set itemId = 0
            set charges = 0
        else
            set itemId = GetItemTypeId(it)
            set charges = GetItemCharges(it)
        endif
        call StoreInteger(cache, "ALASEXT", prefix + "equip:" + I2S(slot) + ":id", itemId)
        call StoreInteger(cache, "ALASEXT", prefix + "equip:" + I2S(slot) + ":charges", charges)
        set slot = slot + 1
    endloop
    set it = null
endfunction

function ALAS_CC_EnsureBackpack takes unit u, integer backpackId, integer backpackSlot returns nothing
    local integer slot = 0
    local item it
    local item displaced = null
    if backpackId == 0 or ALAS_CC_HasBackpack(u, backpackId) then
        return
    endif
    if backpackSlot >= 0 and backpackSlot <= 5 then
        set displaced = UnitItemInSlot(u, backpackSlot)
        if displaced != null then
            set displaced = UnitRemoveItemFromSlot(u, backpackSlot)
        endif
        if UnitAddItemToSlotById(u, backpackId, backpackSlot) then
            if displaced != null and not UnitAddItem(u, displaced) then
                call SetItemPosition(displaced, GetUnitX(u), GetUnitY(u))
            endif
            set displaced = null
            return
        endif
        if displaced != null and not UnitAddItem(u, displaced) then
            call SetItemPosition(displaced, GetUnitX(u), GetUnitY(u))
        endif
        set displaced = null
    endif
    loop
        exitwhen slot > 5
        if UnitItemInSlot(u, slot) == null and UnitAddItemToSlotById(u, backpackId, slot) then
            return
        endif
        set slot = slot + 1
    endloop
    set displaced = UnitRemoveItemFromSlot(u, 0)
    if UnitAddItemToSlotById(u, backpackId, 0) then
        if displaced != null and not UnitAddItem(u, displaced) then
            call SetItemPosition(displaced, GetUnitX(u), GetUnitY(u))
        endif
        set displaced = null
        return
    endif
    if displaced != null and not UnitAddItem(u, displaced) then
        call SetItemPosition(displaced, GetUnitX(u), GetUnitY(u))
    endif
    set it = UnitAddItemByIdSwapped(backpackId, u)
    set displaced = null
    set it = null
endfunction

function ALAS_CC_CreateSavedItem takes unit u, integer itemId, integer charges returns item
    local real x = GetUnitX(u)
    local real y = GetUnitY(u)
    local item it
    if itemId == 0 then
        return null
    endif
    set it = CreateItem(itemId, x, y)
    if it != null and charges > 0 then
        call SetItemCharges(it, charges)
    endif
    return it
endfunction

function ALAS_CC_RestoreOne takes unit u, gamecache cache, string missionKey, string key returns boolean
    local integer slot = 0
    local integer itemId = 0
    local integer charges = 0
    local integer bagSize = 0
    local integer savedBagSize = 0
    local integer backpackId = 0
    local integer backpackSlot = -1
    local real x
    local real y
    local string prefix
    local item it
    if u == null or cache == null or GetUnitTypeId(u) == 0 then
        return true
    endif
    set prefix = ALAS_CC_Prefix(missionKey, key)
    if not HaveStoredInteger(cache, "ALASEXT", prefix + "v") then
        return true
    endif
    set savedBagSize = GetStoredInteger(cache, "ALASEXT", prefix + "bag-size")
    set bagSize = UnitExtendedInventorySize(u)
    if savedBagSize > 0 and bagSize <= 0 then
        return false
    endif
    set backpackId = GetStoredInteger(cache, "ALASEXT", prefix + "backpack-id")
    set backpackSlot = GetStoredInteger(cache, "ALASEXT", prefix + "backpack-slot")
    call ALAS_CC_EnsureBackpack(u, backpackId, backpackSlot)
    set x = GetUnitX(u)
    set y = GetUnitY(u)
    set slot = 0
    loop
        exitwhen slot >= 9
        set itemId = GetStoredInteger(cache, "ALASEXT", prefix + "equip:" + I2S(slot) + ":id")
        set charges = GetStoredInteger(cache, "ALASEXT", prefix + "equip:" + I2S(slot) + ":charges")
        if itemId != 0 then
            set it = ALAS_CC_CreateSavedItem(u, itemId, charges)
            if it != null and not UnitEquipItem(u, it) then
                if not UnitAddItem(u, it) then
                    call SetItemPosition(it, x, y)
                endif
            endif
        endif
        set slot = slot + 1
    endloop
    set slot = 0
    loop
        exitwhen slot >= 30
        set itemId = GetStoredInteger(cache, "ALASEXT", prefix + "bag:" + I2S(slot) + ":id")
        set charges = GetStoredInteger(cache, "ALASEXT", prefix + "bag:" + I2S(slot) + ":charges")
        if itemId != 0 then
            set it = ALAS_CC_CreateSavedItem(u, itemId, charges)
            if it != null and not UnitAddItem(u, it) then
                call SetItemPosition(it, x, y)
            endif
        endif
        set slot = slot + 1
    endloop
    set it = null
@@RESTORE_TALENTS@@
    return true
endfunction

function ALAS_CC_ProcessQueue takes nothing returns nothing
    local integer readIndex = 0
    local integer writeIndex = 0
    local integer oldCount = ALAS_CC_QUEUE_COUNT
    local integer tries = 0
    local gamecache cache
    local string missionKey
    local string key
    local unit u
    local timer expired = GetExpiredTimer()
    loop
        exitwhen readIndex >= ALAS_CC_QUEUE_COUNT
        set cache = ALAS_CC_QUEUE_CACHE[readIndex]
        set missionKey = ALAS_CC_QUEUE_MISSION[readIndex]
        set key = ALAS_CC_QUEUE_KEY[readIndex]
        set tries = ALAS_CC_QUEUE_TRIES[readIndex]
        set u = ALAS_CC_QUEUE_UNIT[readIndex]
        if u == null or GetUnitTypeId(u) == 0 then
            set ALAS_CC_QUEUE_UNIT[readIndex] = null
            set ALAS_CC_QUEUE_CACHE[readIndex] = null
        elseif ALAS_CC_RestoreOne(u, cache, missionKey, key) then
            set ALAS_CC_QUEUE_UNIT[readIndex] = null
            set ALAS_CC_QUEUE_CACHE[readIndex] = null
        elseif tries < 25 then
            set ALAS_CC_QUEUE_UNIT[writeIndex] = u
            set ALAS_CC_QUEUE_CACHE[writeIndex] = cache
            set ALAS_CC_QUEUE_MISSION[writeIndex] = missionKey
            set ALAS_CC_QUEUE_KEY[writeIndex] = key
            set ALAS_CC_QUEUE_TRIES[writeIndex] = tries + 1
            set writeIndex = writeIndex + 1
        else
            set ALAS_CC_QUEUE_UNIT[readIndex] = null
            set ALAS_CC_QUEUE_CACHE[readIndex] = null
        endif
        set readIndex = readIndex + 1
    endloop
    set readIndex = writeIndex
    loop
        exitwhen readIndex >= oldCount
        set ALAS_CC_QUEUE_UNIT[readIndex] = null
        set ALAS_CC_QUEUE_CACHE[readIndex] = null
        set ALAS_CC_QUEUE_MISSION[readIndex] = ""
        set ALAS_CC_QUEUE_KEY[readIndex] = ""
        set ALAS_CC_QUEUE_TRIES[readIndex] = 0
        set readIndex = readIndex + 1
    endloop
    set ALAS_CC_QUEUE_COUNT = writeIndex
    set ALAS_CC_QUEUE_TIMER = null
    if writeIndex > 0 then
        set ALAS_CC_QUEUE_TIMER = CreateTimer()
        call TimerStart(ALAS_CC_QUEUE_TIMER, 0.20, false, function ALAS_CC_ProcessQueue)
    endif
    call DestroyTimer(expired)
    set expired = null
    set u = null
endfunction

function ALAS_CC_QueueRestore takes gamecache cache, string missionKey, string key returns nothing
    local integer index
    local unit u = GetLastRestoredUnitBJ()
    if u == null or GetUnitTypeId(u) == 0 or cache == null then
        set u = null
        return
    endif
    if ALAS_CC_QUEUE_COUNT >= 64 then
        set u = null
        return
    endif
    set index = ALAS_CC_QUEUE_COUNT
    set ALAS_CC_QUEUE_UNIT[index] = u
    set ALAS_CC_QUEUE_CACHE[index] = cache
    set ALAS_CC_QUEUE_MISSION[index] = missionKey
    set ALAS_CC_QUEUE_KEY[index] = key
    set ALAS_CC_QUEUE_TRIES[index] = 0
    set ALAS_CC_QUEUE_COUNT = index + 1
    if ALAS_CC_QUEUE_TIMER == null then
        set ALAS_CC_QUEUE_TIMER = CreateTimer()
        call TimerStart(ALAS_CC_QUEUE_TIMER, 0.20, false, function ALAS_CC_ProcessQueue)
    endif
    set u = null
endfunction
"""


def jass_runtime(restore_talents: bool) -> str:
    if restore_talents:
        capture = "    call TT_CampaignCaptureTalentForStore(u)"
        restore = """    call TT_CampaignAuditInventory(u)
    call TT_CampaignRestoreTalentSnapshot(u, cache, missionKey, key)
    call TT_LogAppend("event=CAMPAIGN_EXTENDED_RESTORE mission=" + missionKey + " key=" + key + " unit=" + GetUnitName(u))
    call TT_LogFlush()"""
    else:
        capture = "    // No talent snapshot module in this campaign."
        restore = "    // No talent snapshot module in this campaign."
    return JASS_FUNCTIONS.replace(
        "@@CAPTURE_TALENTS@@",
        capture,
    ).replace("@@RESTORE_TALENTS@@", restore)


def prepare_module(work: Path, restore_talents: bool) -> Path:
    root = work / "campaign-extended-cache"
    root.mkdir(parents=True, exist_ok=True)
    (root / "g.j").write_text(JASS_GLOBALS, encoding="utf-8")
    (root / "f.j").write_text(jass_runtime(restore_talents), encoding="utf-8")
    (root / "m.j").write_text("", encoding="utf-8")
    return root


def _split_args(text: str) -> list[str]:
    args: list[str] = []
    depth = 0
    quoted = False
    escaped = False
    start = 0
    for index, char in enumerate(text):
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
            continue
        if char == '"':
            quoted = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            args.append(text[start:index].strip())
            start = index + 1
    args.append(text[start:].strip())
    return args


def _call_args(line: str, function_name: bytes) -> list[str] | None:
    name = function_name.decode("ascii")
    match = re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"\s*\(", line)
    if match is None:
        return None
    opening = line.find("(", match.start())
    depth = 1
    quoted = False
    escaped = False
    index = opening + 1
    while index < len(line):
        char = line[index]
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return _split_args(line[opening + 1:index])
        index += 1
    return None


def _unquote(value: str) -> str | None:
    value = value.strip()
    if len(value) < 2 or value[0] != '"' or value[-1] != '"':
        return None
    return value[1:-1]


def _line_ending(line: str) -> str:
    if line.endswith("\r\n"):
        return "\r\n"
    if line.endswith(("\n", "\r")):
        return line[-1:]
    return "\n"


def _indent(line: str) -> str:
    return re.match(r"[ \t]*", line).group(0)


def _insertion(
    line: str,
    call: str,
    marker: bytes,
) -> str:
    return (
        _indent(line)
        + call
        + " // "
        + marker.decode("ascii")
        + _line_ending(line)
    )


def patch_script(
    script: bytes,
) -> tuple[bytes, dict[str, int]]:
    """Capture before ForGroup mutation and queue restore after chapter load."""
    if not script:
        return script, {"captures": 0, "restores": 0}
    text = script.decode("utf-8", "surrogateescape")
    lines = text.splitlines(keepends=True)
    after: dict[int, list[str]] = {}
    before: dict[int, list[str]] = {}
    captures = 0
    restores = 0
    index = 0
    while index < len(lines):
        if not lines[index].lstrip().startswith("function "):
            index += 1
            continue
        end = index + 1
        while end < len(lines) and lines[end].strip() != "endfunction":
            end += 1
        block = lines[index:end + 1]
        stores: list[tuple[int, str, str, str, str]] = []
        restore_lines: list[tuple[int, str, str, str]] = []
        init_lines: list[int] = []
        for relative, line in enumerate(block):
            absolute = index + relative
            if b"InitGameCacheBJ" in line.encode("utf-8", "surrogateescape"):
                init_lines.append(absolute)
            args = _call_args(line, b"StoreUnitBJ")
            if args is not None and len(args) == 4:
                key = _unquote(args[1])
                mission = _unquote(args[2])
                if key is not None and mission is not None:
                    stores.append((absolute, args[0], args[3], mission, key))
            restore_match = re.search(
                r"(?<![A-Za-z0-9_])(RestoreUnit[A-Za-z0-9_]*BJ)\s*\(",
                line,
            )
            if restore_match is not None:
                args = _call_args(line, restore_match.group(1).encode("ascii"))
                if args is not None and len(args) >= 3:
                    key = _unquote(args[0])
                    mission = _unquote(args[1])
                    if key is not None and mission is not None:
                        restore_lines.append((absolute, args[2], mission, key))

        capture_calls = []
        for _absolute, unit, cache, mission, key in stores:
            capture_calls.append(
                "call ALAS_CC_CaptureExtendedInventory("
                + unit
                + ", "
                + cache
                + ', "'
                + mission
                + '", "'
                + key
                + '")'
            )
        if capture_calls and CAPTURE_MARKER.decode("ascii") not in text:
            first_store = stores[0][0]
            eligible_inits = [value for value in init_lines if value < first_store]
            insert_at = eligible_inits[-1] if eligible_inits else None
            if insert_at is not None:
                line = lines[insert_at]
                after.setdefault(insert_at, []).extend(
                    _insertion(line, call, CAPTURE_MARKER)
                    for call in capture_calls
                )
            else:
                # No cache initialization in this function: capture immediately
                # before the native unit store instead of guessing a target.
                for (absolute, _unit, _cache, _mission, _key), call in zip(
                    stores,
                    capture_calls,
                ):
                    before.setdefault(absolute, []).append(
                        _insertion(lines[absolute], call, CAPTURE_MARKER)
                    )
            captures += len(capture_calls)

        if restore_lines and RESTORE_MARKER.decode("ascii") not in text:
            for absolute, cache, mission, key in restore_lines:
                line = lines[absolute]
                call = (
                    "call ALAS_CC_QueueRestore("
                    + cache
                    + ', "'
                    + mission
                    + '", "'
                    + key
                    + '")'
                )
                after.setdefault(absolute, []).append(
                    _insertion(line, call, RESTORE_MARKER)
                )
            restores += len(restore_lines)
        index = end + 1

    output: list[str] = []
    for line_index, line in enumerate(lines):
        output.extend(before.get(line_index, ()))
        output.append(line)
        output.extend(after.get(line_index, ()))
    return "".join(output).encode("utf-8", "surrogateescape"), {
        "captures": captures,
        "restores": restores,
    }


def verify_script(script: bytes) -> list[str]:
    problems: list[str] = []
    for token in (
        MODULE_MARKER,
        b"function ALAS_CC_CaptureExtendedInventory takes",
        b"function ALAS_CC_QueueRestore takes",
        b"function ALAS_CC_ProcessQueue takes",
        b"function ALAS_CC_RestoreOne takes",
    ):
        if token not in script:
            problems.append("missing:" + token.decode("ascii", "replace"))
    return problems
