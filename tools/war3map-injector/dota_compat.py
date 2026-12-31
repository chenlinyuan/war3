"""Compatibility profile for the maintained DotA 6.86f AI map."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Mapping


DOTA_SOURCE_SHA256 = (
    "691a481ec9815c11ce1fe9101a7dacc08acc9aa8ce2347ddeee0522337db9287"
)

# DotA 6.86f defines or references these generated-looking ability IDs in
# war3map.w3a or war3map.j.  Keeping the generic algorithm disabled for this
# map is only safe when every generated ability that DotA already uses is
# moved out of the way.  The targets are verified free in DotA's object data,
# script, and the installed 3.0 ability table.
DOTA_ABILITY_ID_MAP = {
    "A105": "AF00",
    "A107": "AF01",
    "A108": "AF02",
    "A109": "AF03",
    "A110": "AF04",
    "A111": "AF05",
    "A112": "AF06",
    "A113": "AF07",
    "A114": "AF08",
    "A116": "AF09",
    "A117": "AF0A",
    "A118": "AF0B",
    "A11A": "AF0C",
    "A180": "AF0D",
    "A182": "AF0E",
    "A188": "AF0F",
    "A18C": "AF10",
    "A18F": "AF11",
    "A190": "AF12",
    "A191": "AF13",
    "A193": "AF14",
    "A194": "AF15",
    "A1B0": "AF16",
    "A1B1": "AF17",
    "A1B2": "AF18",
    "A1B3": "AF19",
    "A1B4": "AF1A",
    "A1B5": "AF1B",
    "A1B6": "AF1C",
    "A1B7": "AF1D",
    "A1B9": "AF1E",
    "A1BA": "AF1F",
    "A1BB": "AF20",
    "A1BC": "AF21",
    "A1BD": "AF22",
    "A1BE": "AF23",
    "A1BF": "AF24",
    "A1BG": "AF25",
    "A1BI": "AF26",
    "A1BJ": "AF27",
    "A1BK": "AF28",
    "A1BL": "AF29",
    "A1BN": "AF2A",
    "A1BO": "AF2B",
    "A1BP": "AF2C",
    "A1BQ": "AF2D",
    "A1BR": "AF2E",
    "A1BT": "AF2F",
    "A1BU": "AF30",
    "A1BV": "AF31",
    "A1BW": "AF32",
    "A1BX": "AF33",
    "A1C0": "AF34",
    "A1C3": "AF35",
    "A1C5": "AF36",
    "A1C9": "AF37",
    "A1CA": "AF38",
    "A1CB": "AF39",
    "A1CC": "AF3A",
    "A1CD": "AF3B",
    "A1CE": "AF3C",
    "A1CF": "AF3D",
    "A1D0": "AF3E",
    "Afra": "AF3F",
}


def ability_id_map() -> dict[str, str]:
    """Return the deterministic DotA-only generated-ability remap."""
    return dict(DOTA_ABILITY_ID_MAP)


def resolve_ability_id(
    ident: str,
    ability_map: Mapping[str, object] | None = None,
) -> str:
    mapping = ability_map if ability_map is not None else DOTA_ABILITY_ID_MAP
    return str(mapping.get(ident, ident))


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def is_dota_source(
    source: Path | str,
    source_sha256: str | None = None,
) -> bool:
    """Return whether the source is the maintained DotA 6.86f AI map."""
    if source_sha256 is not None:
        return source_sha256.strip().casefold() == DOTA_SOURCE_SHA256
    path = Path(source)
    if not path.is_file():
        return False
    return _sha256_file(path) == DOTA_SOURCE_SHA256


def disables_dynamic_ids(
    source: Path | str,
    source_sha256: str | None = None,
) -> bool:
    return is_dota_source(source, source_sha256)


def patch_command_card_actives(
    object_dir: Path,
    hand_ids: Mapping[str, object] | None = None,
    ability_map: Mapping[str, object] | None = None,
) -> None:
    """Expose the three artifact actives as real hero command-card skills."""
    from port_item_skill_campaign import set_object_mod_value

    hand = dict(hand_ids or {})
    finger_id = str(hand.get("finger", "A100"))
    ability_path = object_dir / "merged.w3a"
    for source_id in (finger_id, "A105", "A113"):
        ident = resolve_ability_id(source_id, ability_map)
        set_object_mod_value(
            ability_path,
            "w3a",
            ident,
            "aite",
            0,
            0,
            0,
        )


def runtime_dir(work: Path) -> Path:
    return work / "dota-compat-runtime"


def prepare_runtime(
    work: Path,
    ability_map: Mapping[str, object] | None = None,
    debug_logging: bool = False,
) -> Path:
    """Build the Dota-only event-driven passive-button hiding module."""
    target = runtime_dir(work)
    target.mkdir(parents=True, exist_ok=True)
    mapping = (
        dict(ability_map)
        if ability_map is not None
        else ability_id_map()
    )
    runtime_functions = DOTA_RUNTIME_FUNCTIONS
    for ident in (
        "A108",
        "A109",
        "A110",
        "A111",
        "A112",
        "A193",
    ):
        resolved = resolve_ability_id(ident, mapping)
        runtime_functions = runtime_functions.replace(
            "'" + ident + "'",
            "'" + resolved + "'",
        )
    globals_text = DOTA_RUNTIME_GLOBALS.replace(
        "boolean DC_DEBUG_LOG = false",
        "boolean DC_DEBUG_LOG = "
        + ("true" if debug_logging else "false"),
    )
    (target / "g.j").write_text(
        globals_text,
        encoding="utf-8",
        newline="\n",
    )
    (target / "f.j").write_text(
        runtime_functions,
        encoding="utf-8",
        newline="\n",
    )
    (target / "m.j").write_text(
        "call DC_Init()\n",
        encoding="utf-8",
        newline="\n",
    )
    return target


DOTA_RUNTIME_GLOBALS = """trigger DC_PICKUP_TRIGGER = null
trigger DC_DROP_TRIGGER = null
trigger DC_REVIVE_TRIGGER = null
trigger DC_SELECT_TRIGGER = null
trigger DC_LEVEL_TRIGGER = null
group DC_SCAN_GROUP = null
hashtable DC_SYNC_HT = null
boolean DC_INITED = false
boolean DC_DEBUG_LOG = false
real array DC_SYNC_DELAYS
integer DC_SYNC_DELAY_COUNT = 5
"""


DOTA_RUNTIME_FUNCTIONS = r"""function DC_BoolText takes boolean value returns string
    if value then
        return "1"
    endif
    return "0"
endfunction

function DC_Log takes string line returns nothing
    if not DC_DEBUG_LOG then
        return
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    call Preload("[DOTA-COMPAT] " + line)
    call PreloadGenEnd("ALAS-DotaCompatLog.txt")
endfunction

function DC_HasItem takes unit u, integer itemId returns boolean
    local integer slot = 0
    local integer bagSize
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    loop
        exitwhen slot > 5
        set it = UnitItemInSlot(u, slot)
        if it != null and GetItemTypeId(it) == itemId then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set slot = 0
    loop
        exitwhen slot >= bagSize or slot >= 30
        set it = UnitItemInBagSlot(u, slot)
        if it != null and GetItemTypeId(it) == itemId then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set slot = 0
    loop
        exitwhen slot >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(slot))
        if it != null and GetItemTypeId(it) == itemId then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set it = null
    return false
endfunction

function DC_HidePassives takes unit u returns nothing
    local boolean has106
    local boolean has105
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set has106 = DC_HasItem(u, 'I106')
    set has105 = DC_HasItem(u, 'I105')
    if has106 then
        call BlzUnitHideAbility(u, 'A110', true)
        call BlzUnitHideAbility(u, 'A111', true)
        call BlzUnitHideAbility(u, 'A112', true)
    endif
    if has105 then
        call BlzUnitHideAbility(u, 'A108', true)
        call BlzUnitHideAbility(u, 'A109', true)
        call BlzUnitHideAbility(u, 'A193', true)
    endif
    call DC_Log("hide hero=" + GetUnitName(u) + " i106=" + DC_BoolText(has106) + " i105=" + DC_BoolText(has105) + " p106=" + I2S(GetUnitAbilityLevel(u, 'A110')) + "/" + I2S(GetUnitAbilityLevel(u, 'A111')) + "/" + I2S(GetUnitAbilityLevel(u, 'A112')) + " p105=" + I2S(GetUnitAbilityLevel(u, 'A108')) + "/" + I2S(GetUnitAbilityLevel(u, 'A109')) + "/" + I2S(GetUnitAbilityLevel(u, 'A193')))
endfunction

function DC_DeferredHide takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit u = LoadUnitHandle(DC_SYNC_HT, timerId, 0)
    local integer nextDelay = LoadInteger(DC_SYNC_HT, timerId, 1)
    if u != null and GetUnitTypeId(u) != 0 then
        call DC_HidePassives(u)
        if nextDelay < DC_SYNC_DELAY_COUNT then
            call SaveInteger(DC_SYNC_HT, timerId, 1, nextDelay + 1)
            call TimerStart(t, DC_SYNC_DELAYS[nextDelay], false, function DC_DeferredHide)
            set u = null
            set t = null
            return
        endif
    endif
    call FlushChildHashtable(DC_SYNC_HT, timerId)
    call DestroyTimer(t)
    set u = null
    set t = null
endfunction

function DC_Sync takes unit u returns nothing
    local integer timerId
    local timer t
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    call DC_HidePassives(u)
    set t = CreateTimer()
    set timerId = GetHandleId(t)
    call SaveUnitHandle(DC_SYNC_HT, timerId, 0, u)
    call SaveInteger(DC_SYNC_HT, timerId, 1, 1)
    call TimerStart(t, DC_SYNC_DELAYS[0], false, function DC_DeferredHide)
    set t = null
endfunction

function DC_SyncIfCarried takes unit u returns nothing
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if DC_HasItem(u, 'I106') or DC_HasItem(u, 'I105') then
        call DC_Sync(u)
    endif
endfunction

function DC_OnItemEvent takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item it = GetManipulatedItem()
    local integer itemId = GetItemTypeId(it)
    call DC_Log("item_event hero=" + GetUnitName(u) + " item=" + I2S(itemId))
    if itemId == 'I106' or itemId == 'I105' then
        call DC_Sync(u)
    endif
    set it = null
    set u = null
endfunction

function DC_OnRevive takes nothing returns nothing
    call DC_SyncIfCarried(GetRevivingUnit())
endfunction

function DC_OnSelected takes nothing returns nothing
    call DC_SyncIfCarried(GetTriggerUnit())
endfunction

function DC_OnLevel takes nothing returns nothing
    call DC_SyncIfCarried(GetLevelingUnit())
endfunction

function DC_ScanInitial takes nothing returns nothing
    local unit u
    call GroupEnumUnitsInRect(DC_SCAN_GROUP, bj_mapInitialPlayableArea, null)
    loop
        set u = FirstOfGroup(DC_SCAN_GROUP)
        exitwhen u == null
        call GroupRemoveUnit(DC_SCAN_GROUP, u)
        call DC_SyncIfCarried(u)
    endloop
    set u = null
endfunction

function DC_Init takes nothing returns nothing
    local integer i = 0
    if DC_INITED then
        return
    endif
    set DC_INITED = true
    set DC_SYNC_HT = InitHashtable()
    set DC_SCAN_GROUP = CreateGroup()
    set DC_SYNC_DELAYS[0] = 0.05
    set DC_SYNC_DELAYS[1] = 0.25
    set DC_SYNC_DELAYS[2] = 0.50
    set DC_SYNC_DELAYS[3] = 1.00
    set DC_SYNC_DELAYS[4] = 2.00
    set DC_PICKUP_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(DC_PICKUP_TRIGGER, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerAddAction(DC_PICKUP_TRIGGER, function DC_OnItemEvent)
    set DC_DROP_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(DC_DROP_TRIGGER, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(DC_DROP_TRIGGER, function DC_OnItemEvent)
    set DC_REVIVE_TRIGGER = CreateTrigger()
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerUnitEvent(DC_REVIVE_TRIGGER, Player(i), EVENT_PLAYER_HERO_REVIVE_FINISH, null)
        set i = i + 1
    endloop
    call TriggerAddAction(DC_REVIVE_TRIGGER, function DC_OnRevive)
    set DC_SELECT_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(DC_SELECT_TRIGGER, EVENT_PLAYER_UNIT_SELECTED)
    call TriggerAddAction(DC_SELECT_TRIGGER, function DC_OnSelected)
    set DC_LEVEL_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(DC_LEVEL_TRIGGER, EVENT_PLAYER_HERO_LEVEL)
    call TriggerAddAction(DC_LEVEL_TRIGGER, function DC_OnLevel)
    call DC_Log("init")
    call TimerStart(CreateTimer(), 0.75, false, function DC_ScanInitial)
endfunction
"""
