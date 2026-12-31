"""Port the maintained Reforged Warglaive route task system into ALAS Classic.

This generator copies the proven route and A* task functions, renames their
namespace to ``AC_RT_``, replaces the Reforged-only adapters, and bakes the
standard building pathing textures into the classic artifact runtime.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


APP = Path(__file__).resolve().parent
ROOT = APP.parents[1]
INJECTOR = ROOT / "tools" / "war3map-injector"
CLASSIC = APP / "payload" / "artifacts"
REFERENCE_F = ROOT / "scripts" / "warglaive" / "f.j"
REFERENCE_G = ROOT / "scripts" / "warglaive" / "g.j"
CLASSIC_F = CLASSIC / "f.j"
CLASSIC_G = CLASSIC / "g.j"
BEGIN_FUNCTIONS = "// BEGIN PORTED REFORGED ROUTE TASKS"
END_FUNCTIONS = "// END PORTED REFORGED ROUTE TASKS"
BEGIN_GLOBALS = "// BEGIN PORTED REFORGED ROUTE GLOBALS"
END_GLOBALS = "// END PORTED REFORGED ROUTE GLOBALS"
CHARGE_FACING_HELPER = """function AC_RT_UpdateChargeFacing takes unit caster, real facingAngle returns nothing
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    call SetUnitFacingTimed(caster, facingAngle * bj_RADTODEG, 0.0)
endfunction"""
CHARGE_SAFE_FALLBACK_HELPER = """function AC_RT_SafeStraightFallbackDistance takes real startX, real startY, real angle, real maxDistance returns real
    local integer steps = R2I(maxDistance / AC_RT_CHARGE_STEP + 0.999)
    local integer stepIndex = 1
    local real x
    local real y
    if maxDistance <= 0.5 then
        return 0.0
    endif
    loop
        exitwhen stepIndex > steps
        set x = startX + Cos(angle) * I2R(stepIndex) * AC_RT_CHARGE_STEP
        set y = startY + Sin(angle) * I2R(stepIndex) * AC_RT_CHARGE_STEP
        if IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY) or AC_RT_BuildingPointBlocked(x, y) then
            return RMaxBJ(0.0, I2R(stepIndex - 1) * AC_RT_CHARGE_STEP)
        endif
        set stepIndex = stepIndex + 1
    endloop
    return maxDistance
endfunction"""
sys.path.insert(0, str(INJECTOR))

import generate_warglaive_building_footprints as FOOTPRINTS  # noqa: E402


FUNCTION_RE = re.compile(
    r"(?ms)^function\s+([A-Za-z_][A-Za-z0-9_]*)\s+takes[^\n]*\n"
    r".*?^endfunction"
)
CALL_RE = re.compile(r"\b(WGL_[A-Za-z0-9_]+)\s*\(")
FUNCTION_REF_RE = re.compile(r"\bfunction\s+(WGL_[A-Za-z0-9_]+)")

ROOTS = (
    "WGL_OnChargePoint",
    "WGL_CancelChargeForUnit",
    "WGL_RouteJobTick",
    "WGL_RouteJobActivate",
    "WGL_RouteFinalizeJob",
    "WGL_ChargePlanWatchdog",
    "WGL_RouteJobDiscard",
    "WGL_CompleteChargePlan",
    "WGL_FinishCharge",
    "WGL_ChargeTick",
)


def _extract_functions(text: str) -> list[tuple[str, str]]:
    return [
        (match.group(1), match.group(0))
        for match in FUNCTION_RE.finditer(text)
    ]


def _closure(
    functions: dict[str, str],
    roots: tuple[str, ...],
) -> set[str]:
    selected: set[str] = set()
    pending = list(roots)
    while pending:
        name = pending.pop()
        if name in selected or name not in functions:
            continue
        selected.add(name)
        body = functions[name]
        for called in CALL_RE.findall(body):
            if called in functions and called not in selected:
                pending.append(called)
        for callback in FUNCTION_REF_RE.findall(body):
            if callback in functions and callback not in selected:
                pending.append(callback)
    return selected


def _replace_or_append(
    functions: list[tuple[str, str]],
    name: str,
    replacement: str,
) -> list[tuple[str, str]]:
    output = []
    found = False
    for current_name, body in functions:
        if current_name == name:
            output.append((name, replacement.strip()))
            found = True
        else:
            output.append((current_name, body))
    if not found:
        output.append((name, replacement.strip()))
    return output


def _adapters() -> dict[str, str]:
    return {
        "AC_RT_UnitHasItem": """function AC_RT_UnitHasItem takes unit u, integer itemId returns boolean
    return AC_HasItem(u, itemId)
endfunction""",
        "AC_RT_MarkBuildingGridCell": """function AC_RT_MarkBuildingGridCell takes integer gridX, integer gridY returns nothing
    local integer index
    local integer chunk
    local integer slot
    if not AC_RT_BUILDING_BLOCK_ACTIVE then
        return
    endif
    if gridX < AC_RT_BUILDING_GRID_MIN_X or gridX >= AC_RT_BUILDING_GRID_MIN_X + AC_RT_BUILDING_GRID_WIDTH then
        return
    endif
    if gridY < AC_RT_BUILDING_GRID_MIN_Y or gridY >= AC_RT_BUILDING_GRID_MIN_Y + AC_RT_BUILDING_GRID_HEIGHT then
        return
    endif
    set index = (gridY - AC_RT_BUILDING_GRID_MIN_Y) * AC_RT_BUILDING_GRID_WIDTH + (gridX - AC_RT_BUILDING_GRID_MIN_X)
    set chunk = index / 8192
    set slot = index - chunk * 8192
    if chunk == 0 then
        set AC_RT_BUILDING_BLOCK_GRID_0[slot] = AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 1 then
        set AC_RT_BUILDING_BLOCK_GRID_1[slot] = AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 2 then
        set AC_RT_BUILDING_BLOCK_GRID_2[slot] = AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 3 then
        set AC_RT_BUILDING_BLOCK_GRID_3[slot] = AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 4 then
        set AC_RT_BUILDING_BLOCK_GRID_4[slot] = AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 5 then
        set AC_RT_BUILDING_BLOCK_GRID_5[slot] = AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 6 then
        set AC_RT_BUILDING_BLOCK_GRID_6[slot] = AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 7 then
        set AC_RT_BUILDING_BLOCK_GRID_7[slot] = AC_RT_BUILDING_GRID_STAMP
    endif
endfunction""",
        "AC_RT_BuildingCellBlocked": """function AC_RT_BuildingCellBlocked takes integer gridX, integer gridY returns boolean
    local integer index
    local integer chunk
    local integer slot
    if not AC_RT_BUILDING_BLOCK_ACTIVE then
        return false
    endif
    if gridX < AC_RT_BUILDING_GRID_MIN_X or gridX >= AC_RT_BUILDING_GRID_MIN_X + AC_RT_BUILDING_GRID_WIDTH then
        return false
    endif
    if gridY < AC_RT_BUILDING_GRID_MIN_Y or gridY >= AC_RT_BUILDING_GRID_MIN_Y + AC_RT_BUILDING_GRID_HEIGHT then
        return false
    endif
    set index = (gridY - AC_RT_BUILDING_GRID_MIN_Y) * AC_RT_BUILDING_GRID_WIDTH + (gridX - AC_RT_BUILDING_GRID_MIN_X)
    set chunk = index / 8192
    set slot = index - chunk * 8192
    if chunk == 0 then
        return AC_RT_BUILDING_BLOCK_GRID_0[slot] == AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 1 then
        return AC_RT_BUILDING_BLOCK_GRID_1[slot] == AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 2 then
        return AC_RT_BUILDING_BLOCK_GRID_2[slot] == AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 3 then
        return AC_RT_BUILDING_BLOCK_GRID_3[slot] == AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 4 then
        return AC_RT_BUILDING_BLOCK_GRID_4[slot] == AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 5 then
        return AC_RT_BUILDING_BLOCK_GRID_5[slot] == AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 6 then
        return AC_RT_BUILDING_BLOCK_GRID_6[slot] == AC_RT_BUILDING_GRID_STAMP
    elseif chunk == 7 then
        return AC_RT_BUILDING_BLOCK_GRID_7[slot] == AC_RT_BUILDING_GRID_STAMP
    endif
    return false
endfunction""",
        "AC_RT_HasFullWarglaive": """function AC_RT_HasFullWarglaive takes unit u returns boolean
    return u != null and AC_HasItem(u, AC_WARGLAIVE_ITEM)
endfunction""",
        "AC_RT_HasSealedWarglaive": """function AC_RT_HasSealedWarglaive takes unit u returns boolean
    return false
endfunction""",
        "AC_RT_HasEquippedItem": """function AC_RT_HasEquippedItem takes unit u, integer itemId returns boolean
    return false
endfunction""",
        "AC_RT_HasAgilityTalent": """function AC_RT_HasAgilityTalent takes unit u returns boolean
    return u != null and GetUnitTypeId(u) != 0 and GetUnitAbilityLevel(u, 'T618') > 0
endfunction""",
        "AC_RT_AgilityNode": """function AC_RT_AgilityNode takes unit u, integer abilityId returns boolean
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    if abilityId == 'T610' or abilityId == 'T616' then
        return true
    endif
    return AC_RT_HasAgilityTalent(u) and GetUnitAbilityLevel(u, abilityId) > 0
endfunction""",
        "AC_RT_GetChargeCooldown": """function AC_RT_GetChargeCooldown takes unit caster, integer abilityId, boolean sealedCharge returns real
    return AC_RT_CHARGE_COOLDOWN
endfunction""",
        "AC_RT_IsTreeType": """function AC_RT_IsTreeType takes integer typeId returns boolean
    return AC_WGL_IsTreeType(typeId)
endfunction""",
        "AC_RT_GetTerrainMode": """function AC_RT_GetTerrainMode takes unit u returns integer
    return AC_RT_TERRAIN_MODE_ROUTE
endfunction""",
        "AC_RT_UsesTreeBreaking": """function AC_RT_UsesTreeBreaking takes unit u returns boolean
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    return AC_WGL_UsesTreeBreaking(u)
endfunction""",
        "AC_RT_StopsAtTarget": """function AC_RT_StopsAtTarget takes unit u returns boolean
    return true
endfunction""",
        "AC_RT_InitDummyTable": """function AC_RT_InitDummyTable takes nothing returns nothing
endfunction""",
        "AC_RT_UsesAlternateAnimations": """function AC_RT_UsesAlternateAnimations takes unit u returns boolean
    local integer unitType
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    set unitType = GetUnitTypeId(u)
    if HaveSavedInteger(AC_RT_DUMMY_HT, unitType, 1) then
        return LoadInteger(AC_RT_DUMMY_HT, unitType, 1) != 0
    endif
    return false
endfunction""",
        "AC_RT_ChargeAnimationName": """function AC_RT_ChargeAnimationName takes unit u returns string
    local integer unitType
    local string animation
    if u == null or GetUnitTypeId(u) == 0 then
        return "attack slam"
    endif
    set unitType = GetUnitTypeId(u)
    if not HaveSavedString(AC_RT_DUMMY_HT, unitType, 2) then
        return "attack slam"
    endif
    set animation = LoadStr(AC_RT_DUMMY_HT, unitType, 2)
    if animation == "" or SubString(animation, 0, 4) == "walk" then
        return "attack slam"
    endif
    return animation
endfunction""",
        "AC_RT_PlayChargeCastAnimation": """function AC_RT_PlayChargeCastAnimation takes unit caster returns nothing
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    call SetUnitTimeScale(caster, 1.0)
    call SetUnitAnimation(caster, AC_RT_ChargeAnimationName(caster))
endfunction""",
        "AC_RT_RestoreChargeStandAnimation": """function AC_RT_RestoreChargeStandAnimation takes unit caster returns nothing
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    call SetUnitTimeScale(caster, 1.0)
    if GetWidgetLife(caster) <= 0.405 or IsUnitType(caster, UNIT_TYPE_STUNNED) then
        return
    endif
    call SetUnitAnimation(caster, "stand")
endfunction""",
        "AC_RT_UsesPhantom": """function AC_RT_UsesPhantom takes unit u returns boolean
    local integer playerId
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= AC_RT_MAX_PLAYERS then
        return true
    endif
    return AC_RT_PHANTOM_ENABLED[playerId]
endfunction""",
        "AC_RT_CreateAfterimage": """function AC_RT_CreateAfterimage takes unit u, real x, real y returns nothing
    local integer i = 0
    local unit trailUnit
    local integer dummyType
    local integer dummyKey
    local integer unitType
    local real facing
    local real spawnX
    local real spawnY
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if not AC_RT_UsesPhantom(u) then
        return
    endif
    set unitType = GetUnitTypeId(u)
    set dummyType = LoadInteger(AC_RT_DUMMY_HT, unitType, 0)
    if dummyType == 0 then
        return
    endif
    set dummyKey = unitType
    loop
        exitwhen i >= 32 or AC_RT_TRAIL_UNITS[i] == null
        set i = i + 1
    endloop
    if i >= 32 then
        return
    endif
    set facing = GetUnitFacing(u) * bj_DEGTORAD
    set spawnX = x - Cos(facing) * AC_RT_TRAIL_BACK_DISTANCE
    set spawnY = y - Sin(facing) * AC_RT_TRAIL_BACK_DISTANCE
    set trailUnit = CreateUnit(GetOwningPlayer(u), dummyType, spawnX, spawnY, facing * bj_RADTODEG)
    if trailUnit == null then
        return
    endif
    call SetUnitInvulnerable(trailUnit, true)
    call SetUnitPathing(trailUnit, false)
    call SetUnitFacingTimed(trailUnit, facing * bj_RADTODEG, 0.0)
    if LoadInteger(AC_RT_DUMMY_HT, dummyKey, 1) != 0 then
        call SetUnitAnimation(trailUnit, "stand alternate")
    else
        call SetUnitAnimation(trailUnit, "stand")
    endif
    call SetUnitVertexColor(trailUnit, 255, 255, 255, 180)
    set AC_RT_TRAIL_UNITS[i] = trailUnit
    set AC_RT_TRAIL_ALPHA[i] = 180
    if not AC_RT_FADE_RUNNING then
        set AC_RT_FADE_RUNNING = true
        call TimerStart(AC_RT_FADE_TIMER, 0.04, true, function AC_RT_FadeTick)
    endif
    set trailUnit = null
endfunction""",
        "AC_RT_ShowTimedEffect": """function AC_RT_ShowTimedEffect takes string path, real x, real y, real duration returns nothing
    call AC_ShowTimedEffect(path, x, y, duration)
endfunction""",
        "AC_RT_AddChargeStack": """function AC_RT_AddChargeStack takes unit u returns nothing
    call AC_WarglaiveAddStack(u)
endfunction""",
        "AC_RT_ApplyAgilityFinish": """function AC_RT_ApplyAgilityFinish takes unit u returns nothing
    return
endfunction""",
        "AC_RT_RoutePlanShouldExtend": """function AC_RT_RoutePlanShouldExtend takes integer timerId, integer stage returns boolean
    local real bestGain = AC_RT_RoutePlanBestPartialGain()
    local real softGain = LoadReal(AC_RT_CHARGE_HT, timerId, 47)
    local real remainingDistance
    if AC_RT_ASTAR_STATUS == 1 or AC_RT_ASTAR_STATUS == 3 or AC_RT_ASTAR_STATUS == 4 then
        return true
    endif
    if AC_RT_ASTAR_STATUS == 0 and AC_RT_ASTAR_EXPLORED > 0 and stage < 2 then
        return true
    endif
    if stage <= 0 then
        if AC_RT_ASTAR_START_CLICK_DISTANCE <= 0.5 then
            return false
        endif
        set remainingDistance = AC_RT_ASTAR_START_CLICK_DISTANCE - bestGain
        return bestGain >= AC_RT_PATH_PARTIAL_EXTEND_MIN_GAIN and remainingDistance <= AC_RT_ASTAR_START_CLICK_DISTANCE * AC_RT_PATH_PARTIAL_EXTEND_RATIO
    endif
    if stage == 1 then
        return bestGain >= softGain + AC_RT_PATH_PARTIAL_EXTEND_NEXT_GAIN
    endif
    return false
endfunction""",
        "AC_RT_DealChargeDamage": """function AC_RT_DealChargeDamage takes string phase, integer timerId, unit caster, unit victim, real damage returns nothing
    if caster == null or victim == null or GetUnitTypeId(victim) == 0 then
        return
    endif
    call UnitDamageTarget(caster, victim, damage, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
endfunction""",
        "AC_RT_StunChargeVictim": """function AC_RT_StunChargeVictim takes unit caster, unit victim, boolean sealedCharge returns nothing
    call AC_WarglaiveStunVictim(caster, victim)
endfunction""",
        "AC_RT_HuntingStunAbility": """function AC_RT_HuntingStunAbility takes unit caster returns integer
    if AC_RT_HasFullWarglaive(caster) then
        if AC_RT_AgilityNode(caster, 'T606') then
            return 'A1C6'
        endif
        return 'A1C5'
    endif
    if AC_RT_AgilityNode(caster, 'T606') then
        return 'A1C4'
    endif
    return 'A1C3'
endfunction""",
        "AC_RT_IssueChargeInternalStop": """function AC_RT_IssueChargeInternalStop takes unit caster returns nothing
    if caster != null and GetUnitTypeId(caster) != 0 then
        call IssueImmediateOrder(caster, "stop")
    endif
endfunction""",
        "AC_RT_BeginChargeMove": """function AC_RT_BeginChargeMove takes unit caster, integer timerId returns nothing
    local effect chargeEffect
    call SetUnitPathing(caster, false)
    if AC_WARGLAIVE_CHARGE_EFFECT != "" then
        set chargeEffect = AddSpecialEffectTarget(AC_WARGLAIVE_CHARGE_EFFECT, caster, "origin")
        call SaveEffectHandle(AC_RT_CHARGE_HT, timerId, 9, chargeEffect)
        set chargeEffect = null
    endif
endfunction""",
        "AC_RT_CompleteChargePlan": """function AC_RT_CompleteChargePlan takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 1)
    local integer unitId = LoadInteger(AC_RT_CHARGE_HT, timerId, 10)
    local integer terrainMode = LoadInteger(AC_RT_CHARGE_HT, timerId, 13)
    local real chargeDistance = LoadReal(AC_RT_CHARGE_HT, timerId, 7)
    local integer stepCount
    local real movementDuration
    local integer pathWaypointCount
    local integer waypointIndex
    local real initialFacingAngle
    local timer runtimeWatchdog
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        call AC_RT_CancelChargePlanWatchdog(timerId)
        if hitGroup != null then
            call DestroyGroup(hitGroup)
        endif
        if unitId != 0 and LoadTimerHandle(AC_RT_CASTER_HT, unitId, 0) == t then
            call FlushChildHashtable(AC_RT_CASTER_HT, unitId)
        endif
        call FlushChildHashtable(AC_RT_CHARGE_HT, timerId)
        call DestroyTimer(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    set pathWaypointCount = AC_RT_ROUTE_PATH_COUNT
    if AC_RT_IsRouteMode(terrainMode) and pathWaypointCount <= 0 then
        call AC_RT_RoutePrepareStraightFallback(t, "NO_PATH")
        set pathWaypointCount = AC_RT_ROUTE_PATH_COUNT
    endif
    set initialFacingAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 33)
    set stepCount = R2I(chargeDistance / AC_RT_CHARGE_STEP + 0.999)
    set movementDuration = I2R(stepCount) * AC_RT_CHARGE_INTERVAL
    call SaveReal(AC_RT_CHARGE_HT, timerId, 25, initialFacingAngle)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 26, initialFacingAngle)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 27, -1)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 18, pathWaypointCount)
    set waypointIndex = 0
    loop
        exitwhen waypointIndex >= pathWaypointCount
        call SaveReal(AC_RT_CHARGE_HT, timerId, 1000 + waypointIndex, AC_RT_ROUTE_PATH_X[waypointIndex])
        call SaveReal(AC_RT_CHARGE_HT, timerId, 2000 + waypointIndex, AC_RT_ROUTE_PATH_Y[waypointIndex])
        set waypointIndex = waypointIndex + 1
    endloop
    set runtimeWatchdog = CreateTimer()
    call SaveUnitHandle(AC_RT_PLAN_HT, GetHandleId(runtimeWatchdog), 0, caster)
    call SaveTimerHandle(AC_RT_PLAN_HT, GetHandleId(runtimeWatchdog), 1, t)
    call SaveTimerHandle(AC_RT_CHARGE_HT, timerId, 29, runtimeWatchdog)
    call TimerStart(runtimeWatchdog, movementDuration + AC_RT_CHARGE_RUNTIME_WATCHDOG_MARGIN, false, function AC_RT_ChargeRuntimeWatchdog)
    set runtimeWatchdog = null
    call AC_RT_CancelChargePlanWatchdog(timerId)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 42, AC_RT_CHARGE_STATE_CHARGING)
    call AC_RT_SetChargeState(caster, AC_RT_CHARGE_STATE_CHARGING)
    call PauseUnit(caster, false)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 44, 0)
    call AC_RT_IssueChargeInternalStop(caster)
    call SetUnitFacingTimed(caster, initialFacingAngle * bj_RADTODEG, 0.0)
    call TimerStart(t, AC_RT_CHARGE_INTERVAL, true, function AC_RT_ChargeTick)
    call AC_RT_LogRoute("event=CHARGE_STARTED timer=" + I2S(timerId) + " points=" + I2S(pathWaypointCount) + " paused=" + AC_RT_DebugBool(IsUnitPaused(caster)) + " stunned=" + AC_RT_DebugBool(IsUnitType(caster, UNIT_TYPE_STUNNED)) + " x=" + R2S(GetUnitX(caster)) + " y=" + R2S(GetUnitY(caster)))
    call AC_RT_BeginChargeMove(caster, timerId)
    call AC_RT_PlayChargeCastAnimation(caster)
    set caster = null
    set hitGroup = null
    set t = null
endfunction""",
        "AC_RT_FinishCharge": """function AC_RT_FinishCharge takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local integer unitId = LoadInteger(AC_RT_CHARGE_HT, timerId, 10)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 1)
    local group huntingLapHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 75)
    local group huntingSegmentHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)
    local effect chargeEffect = LoadEffectHandle(AC_RT_CHARGE_HT, timerId, 9)
    local integer passedTarget = LoadInteger(AC_RT_CHARGE_HT, timerId, 22)
    if unitId != 0 then
        if LoadTimerHandle(AC_RT_CASTER_HT, unitId, 0) == t then
            call AC_RT_SetChargeState(caster, AC_RT_CHARGE_STATE_NONE)
            call FlushChildHashtable(AC_RT_CASTER_HT, unitId)
        endif
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        call AC_RT_ReleaseChargeUnit(t)
        call PauseUnit(caster, false)
        call AC_RT_IssueChargeInternalStop(caster)
        call AC_RT_RestoreChargeStandAnimation(caster)
        if passedTarget != 0 and GetWidgetLife(caster) > 0.405 then
            call AC_WarglaiveApplyTrueMan(caster)
        endif
    endif
    if hitGroup != null then
        call DestroyGroup(hitGroup)
    endif
    if huntingLapHits != null then
        call DestroyGroup(huntingLapHits)
    endif
    if huntingSegmentHits != null then
        call DestroyGroup(huntingSegmentHits)
    endif
    if chargeEffect != null then
        call DestroyEffect(chargeEffect)
    endif
    call AC_RT_CancelChargeRuntimeWatchdog(timerId)
    call AC_RT_HuntingReleasePlanning(timerId)
    call AC_RT_HuntingDiscardPrepared(timerId)
    call FlushChildHashtable(AC_RT_CHARGE_HT, AC_RT_HUNTING_REJECTED_PARENT)
    call FlushChildHashtable(AC_RT_CHARGE_HT, AC_RT_HUNTING_FAILED_PARENT)
    call FlushChildHashtable(AC_RT_CHARGE_HT, timerId)
    call DestroyTimer(t)
    set caster = null
    set hitGroup = null
    set huntingLapHits = null
    set huntingSegmentHits = null
    set chargeEffect = null
endfunction""",
    }


def _port_functions() -> str:
    reference = REFERENCE_F.read_text(encoding="utf-8")
    extracted = _extract_functions(reference)
    by_name = dict(extracted)
    selected = _closure(by_name, ROOTS)
    ported = []
    for name, body in extracted:
        if name in selected:
            ported.append(
                (name.replace("WGL_", "AC_RT_", 1),
                 body.replace("WGL_", "AC_RT_"))
            )
    for name, replacement in _adapters().items():
        ported = _replace_or_append(ported, name, replacement)
    play_animation_index = next(
        index
        for index, (name, _body) in enumerate(ported)
        if name == "AC_RT_PlayChargeCastAnimation"
    )
    ported.insert(
        play_animation_index + 1,
        ("AC_RT_UpdateChargeFacing", CHARGE_FACING_HELPER),
    )
    safe_fallback_index = next(
        index
        for index, (name, _body) in enumerate(ported)
        if name == "AC_RT_RoutePrepareStraightFallback"
    )
    ported.insert(
        safe_fallback_index,
        (
            "AC_RT_SafeStraightFallbackDistance",
            CHARGE_SAFE_FALLBACK_HELPER,
        ),
    )
    for index, (name, body) in enumerate(ported):
        if name in _adapters():
            continue
        adapted = re.sub(
            r"BlzSetUnitFacingEx\(([^,\n]+),\s*([^()\n]+)\)",
            r"SetUnitFacingTimed(\1, \2, 0.0)",
            body,
        )
        if name == "AC_RT_ChargeTick":
            adapted = adapted.replace(
                "call SetUnitFacingTimed(caster, "
                "movementAngle * bj_RADTODEG, 0.0)",
                "call AC_RT_UpdateChargeFacing(caster, movementAngle)",
            )
        adapted = adapted.replace(
            "if IsUnitType(caster, UNIT_TYPE_STUNNED) or "
            "IsUnitPaused(caster) then",
            "if IsUnitType(caster, UNIT_TYPE_STUNNED) then",
        )
        if name == "AC_RT_ApplyMovementAnimationSpeed":
            marker = (
                '    if SubString(AC_RT_ChargeAnimationName(u), 0, 4) '
                '== "walk" then\n'
                "        set animationScale = "
                "AC_RT_CHARGE_WALK_TIME_SCALE * speedScale\n"
                "    endif\n"
            )
            if adapted.count(marker) != 1:
                raise RuntimeError(
                    "classic movement animation walk marker is missing "
                    "or duplicated"
                )
            adapted = adapted.replace(marker, "", 1)
        if name == "AC_RT_ChargeTick":
            adapted = adapted.replace(
                "    set step = step + 1\n",
                "    if step == 0 then\n"
                "        call AC_RT_LogRoute(\"event=CHARGE_FIRST_TICK "
                "paused=\" + AC_RT_DebugBool(IsUnitPaused(caster)) + "
                "\" stunned=\" + AC_RT_DebugBool(IsUnitType(caster, "
                "UNIT_TYPE_STUNNED)) + \" x=\" + R2S(GetUnitX(caster)) + "
                "\" y=\" + R2S(GetUnitY(caster)))\n"
                "    endif\n"
                "    set step = step + 1\n",
                1,
            )
        if name == "AC_RT_HuntingPlanTick":
            local_marker = "    local unit attemptedTarget\n"
            call_marker = (
                "    set attemptedTarget = "
                "AC_RT_HuntingSelectTarget(timerId, caster, "
                "markedTargets, previousTarget)\n"
            )
            if (
                adapted.count(local_marker) != 1
                or adapted.count(call_marker) != 1
            ):
                raise RuntimeError(
                    "classic hunting plan batching marker is missing "
                    "or duplicated"
                )
            adapted = adapted.replace(
                local_marker,
                local_marker
                + "    local integer inspected = 0\n",
                1,
            )
            adapted = adapted.replace(
                call_marker,
                "    loop\n"
                "        set attemptedTarget = "
                "AC_RT_HuntingSelectTarget(timerId, caster, "
                "markedTargets, previousTarget)\n"
                "        set inspected = inspected + 1\n"
                "        exitwhen attemptedTarget == null\n"
                "        exitwhen AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES >= "
                "AC_RT_HUNTING_MAX_ROUTE_CANDIDATES\n"
                "        exitwhen AC_RT_HUNTING_ROUND_OUTER_ONLY and "
                "AC_RT_HUNTING_ROUND_OUTER_CANDIDATES >= "
                "AC_RT_HUNTING_FALLBACK_MAX_LOCAL_CANDIDATES\n"
                "        exitwhen AC_RT_HUNTING_ASTAR_STATE != "
                "AC_RT_HUNTING_ASTAR_STATE_IDLE\n"
                "        exitwhen inspected >= "
                "AC_RT_HUNTING_ASTAR_ACTIVE_SLICE_NODES\n"
                "    endloop\n",
                1,
            )
        if name == "AC_RT_HuntingFindPath":
            catalog_block = re.compile(
                r"(?ms)^    if AC_RT_HuntingCatalogPathKind\("
                r"[^\n]+\) > 0 then\n"
                r"        if AC_RT_HuntingResolvePathCandidates\("
                r"[^\n]+\) then\n"
                r"            return 1\n"
                r"        endif\n"
                r"    endif\n"
                r"    if AC_RT_HuntingCatalogPathKind\([^\n]+\) > 0 then\n"
                r"        if AC_RT_HuntingResolvePathCandidates\("
                r"[^\n]+\) then\n"
                r"            return 1\n"
                r"        endif\n"
                r"    endif\n"
            )
            match = catalog_block.search(adapted)
            if match is None:
                raise RuntimeError(
                    "classic hunting catalog path marker is "
                    "missing or duplicated"
                )
            indented = "".join(
                "    " + line
                for line in match.group(0).splitlines(keepends=True)
            )
            adapted = (
                adapted[:match.start()]
                + "    if releaseDistance > 0.0 and "
                "AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES < 2 then\n"
                + indented
                + "    endif\n"
                + adapted[match.end():]
            )
        if name == "AC_RT_HuntingPursuitCollisions":
            local_marker = "    local boolean hitTarget = false\n"
            enum_marker = (
                "    call GroupEnumUnitsInRange("
                "AC_RT_CHARGE_CANDIDATE_GROUP, midpointX, midpointY, "
                "scanRadius, null)\n"
            )
            loop_marker = (
                "    loop\n"
                "        set victim = FirstOfGroup("
                "AC_RT_CHARGE_CANDIDATE_GROUP)\n"
                "        exitwhen victim == null\n"
                "        call GroupRemoveUnit("
                "AC_RT_CHARGE_CANDIDATE_GROUP, victim)\n"
            )
            clear_marker = (
                "    set victim = null\n"
                "    return hitTarget\n"
            )
            if (
                adapted.count(local_marker) != 1
                or adapted.count(enum_marker) != 1
                or adapted.count(loop_marker) != 1
                or adapted.count(clear_marker) != 1
            ):
                raise RuntimeError(
                    "classic hunting collision loop marker is missing "
                    "or duplicated"
                )
            adapted = adapted.replace(
                local_marker,
                local_marker + "    local integer remaining\n",
                1,
            )
            adapted = adapted.replace(
                enum_marker,
                enum_marker
                + "    set remaining = CountUnitsInGroup("
                "AC_RT_CHARGE_CANDIDATE_GROUP)\n",
                1,
            )
            adapted = adapted.replace(
                loop_marker,
                "    loop\n"
                "        exitwhen remaining <= 0\n"
                "        set victim = FirstOfGroup("
                "AC_RT_CHARGE_CANDIDATE_GROUP)\n"
                "        exitwhen victim == null\n"
                "        set remaining = remaining - 1\n"
                "        call GroupRemoveUnit("
                "AC_RT_CHARGE_CANDIDATE_GROUP, victim)\n",
                1,
            )
            adapted = adapted.replace(
                clear_marker,
                "    call GroupClear(AC_RT_CHARGE_CANDIDATE_GROUP)\n"
                + clear_marker,
                1,
            )
        adapted = adapted.replace(
            "local boolean treeBreaking = "
            "AC_RT_AgilityNode(caster, 'T616')",
            "local boolean treeBreaking = "
            "AC_RT_UsesTreeBreaking(caster)",
        )
        adapted = adapted.replace(
            "if AC_RT_AgilityNode(caster, 'T616') then\n"
            "        set AC_RT_TREE_BLOCK_ACTIVE = false",
            "if AC_RT_UsesTreeBreaking(caster) then\n"
            "        set AC_RT_TREE_BLOCK_ACTIVE = false",
        )
        if name == "AC_RT_ApplyKnockbackImpact":
            marker = '    if reason == "TREE" then\n'
            replacement = (
                '    if reason == "TREE" and '
                "AC_RT_UsesTreeBreaking(caster) then\n"
            )
            if adapted.count(marker) != 1:
                raise RuntimeError(
                    "classic knockback tree gate marker is missing "
                    "or duplicated"
                )
            adapted = adapted.replace(marker, replacement, 1)
        if name == "AC_RT_RoutePrepareStraightFallback":
            adapted = adapted.replace(
                "    if fallbackDistance <= 0.5 then\n"
                "        set fallbackDistance = RMaxBJ("
                "chargeDistance, AC_RT_CHARGE_STEP)\n"
                "    endif",
                "    set fallbackDistance = "
                "AC_RT_SafeStraightFallbackDistance("
                "startX, startY, angle, fallbackDistance)\n"
                "    if fallbackDistance <= 0.5 then\n"
                "        set fallbackDistance = 0.0\n"
                "    endif",
            )
        ported[index] = (
            name,
            re.sub(
                r"BlzGetUnitCollisionSize\([^()]+\)",
                "32.0",
                adapted,
            ),
        )

    for _name, body in ported:
        if (
            "local boolean treeBreaking = "
            "AC_RT_AgilityNode(caster, 'T616')" in body
        ):
            raise RuntimeError(
                "classic hunting tree breaking still bypasses wgl config"
            )

    footprint = FOOTPRINTS.build_runtime_jass(
        FOOTPRINTS.find_game_dir(None)
    )
    footprint = footprint.replace("WGL_", "AC_RT_")
    footprint = "\n".join(footprint.splitlines()[1:-1])

    init = """function AC_RT_ClockNoop takes nothing returns nothing
endfunction

function AC_RT_Init takes nothing returns nothing
    local integer i = 0
    set AC_RT_FX_HT = InitHashtable()
    set AC_RT_CHARGE_HT = InitHashtable()
    set AC_RT_CASTER_HT = InitHashtable()
    set AC_RT_DUMMY_HT = InitHashtable()
    set AC_RT_STACK_HT = InitHashtable()
    set AC_RT_STACK_TIMER_HT = InitHashtable()
    set AC_RT_COOLDOWN_HT = InitHashtable()
    set AC_RT_SKILL_GRANT_HT = InitHashtable()
    set AC_RT_GROWTH_HT = InitHashtable()
    set AC_RT_DEFERRED_HT = InitHashtable()
    set AC_RT_PLAN_HT = InitHashtable()
    set AC_RT_AGILITY_BUFF_HT = InitHashtable()
    set AC_RT_ORDER_GUARD_HT = InitHashtable()
    set AC_RT_JUDGMENT_HT = InitHashtable()
    set AC_RT_JUDGMENT_CAST_HT = InitHashtable()
    set AC_RT_CAST_REGISTER_HT = InitHashtable()
    set AC_RT_BUILDING_FOOTPRINT_HT = InitHashtable()
    set AC_RT_CHARGE_CANDIDATE_GROUP = CreateGroup()
    set AC_RT_COOLDOWN_CLOCK = CreateTimer()
    set AC_RT_FADE_TIMER = CreateTimer()
    call TimerStart(AC_RT_COOLDOWN_CLOCK, 1000000.0, false, function AC_RT_ClockNoop)
    set AC_RT_PERF_EFFECTIVE_LEVEL = AC_RT_PERF_LEVEL_HIGH
    set AC_RT_PERF_ACTIVE_SLICE_NODES = AC_RT_PERF_HIGH_SLICE_NODES
    set AC_RT_PERF_ACTIVE_INIT_CELLS = AC_RT_PERF_HIGH_INIT_CELLS
    set AC_RT_PERF_STABLE_JOBS = 0
    set AC_RT_PERF_JOB_AUTO = false
    set AC_RT_PERF_PREVIOUS_TICK_WORKED = false
    loop
        exitwhen i >= AC_RT_MAX_PLAYERS
        set AC_RT_TERRAIN_MODES[i] = AC_RT_TERRAIN_MODE_ROUTE
        set AC_RT_TREE_BREAKING[i] = false
        set AC_RT_STOP_AT_TARGET[i] = true
        set AC_RT_PHANTOM_ENABLED[i] = true
        set AC_RT_PERF_MODES[i] = AC_RT_PERF_MODE_HIGH
        set i = i + 1
    endloop
    set AC_RT_ROUTE_LOG_FILE = "ALAS-ClassicWarglaiveRouteLog.txt"
    set AC_RT_ROUTE_DEBUG = true
    call AC_RT_InitBuildingFootprints()
    call AC_RT_InitDummyTable()
endfunction"""

    dummy_table = next(
        body
        for name, body in ported
        if name == "AC_RT_InitDummyTable"
    )
    blocks = [BEGIN_FUNCTIONS, footprint, dummy_table, init]
    blocks.extend(
        body
        for name, body in ported
        if name != "AC_RT_InitDummyTable"
    )
    blocks.append(END_FUNCTIONS)
    return "\n\n".join(blocks)


def _port_globals() -> str:
    globals_text = REFERENCE_G.read_text(encoding="utf-8")
    globals_text = globals_text.replace("WGL_", "AC_RT_")
    globals_text = globals_text.replace(
        "real AC_RT_CHARGE_MAX_DISTANCE = 3000.0",
        "real AC_RT_CHARGE_MAX_DISTANCE = 1200.0",
    )
    globals_text = globals_text.replace(
        "    integer array AC_RT_BUILDING_BLOCK_GRID",
        "\n".join(
            "    integer array AC_RT_BUILDING_BLOCK_GRID_%d" % chunk
            for chunk in range(8)
        ),
    )
    globals_text = globals_text.replace(
        "real AC_RT_CHARGE_PLAN_WATCHDOG_DELAY = 1.00",
        "real AC_RT_CHARGE_PLAN_WATCHDOG_DELAY = 1.30",
    )
    globals_text = globals_text.replace(
        "real AC_RT_CHARGE_PLAN_SOFT_DEADLINE = 0.45",
        "real AC_RT_CHARGE_PLAN_SOFT_DEADLINE = 0.70",
    )
    globals_text = globals_text.replace(
        "real AC_RT_CHARGE_PLAN_MID_DEADLINE = 0.70",
        "real AC_RT_CHARGE_PLAN_MID_DEADLINE = 1.00",
    )
    globals_text = globals_text.replace(
        "real AC_RT_CHARGE_COOLDOWN = 16.0",
        "real AC_RT_CHARGE_COOLDOWN = 5.0",
    )
    globals_text = globals_text.replace(
        "    real AC_RT_CHARGE_WALK_TIME_SCALE = 2.0\n",
        "",
    )
    globals_text = globals_text.replace(
        'string AC_RT_ROUTE_LOG_FILE = "ALAS-WarglaiveRouteLog.txt"',
        'string AC_RT_ROUTE_LOG_FILE = '
        '"ALAS-ClassicWarglaiveRouteLog.txt"',
    )
    globals_text = globals_text.replace(
        '"ALAS-WarglaiveDamageLog.txt"',
        '"ALAS-ClassicWarglaiveDamageLog.txt"',
    )
    globals_text = globals_text.replace(
        '"ALAS-WarglaiveExceptionLog.txt"',
        '"ALAS-ClassicWarglaiveExceptionLog.txt"',
    )
    return "\n".join(
        [BEGIN_GLOBALS, globals_text.strip(), END_GLOBALS]
    )


def _replace_block(
    text: str,
    begin: str,
    end: str,
    block: str,
    anchor: str | None = None,
) -> str:
    if begin in text and end in text:
        start = text.index(begin)
        finish = text.index(end, start) + len(end)
        text = text[:start].rstrip() + "\n\n" + text[finish:].lstrip("\r\n")
    if anchor is None:
        raise RuntimeError("block anchor missing: " + begin)
    if text.count(anchor) != 1:
        raise RuntimeError("block anchor is not unique: " + anchor)
    return text.replace(anchor, block + "\n\n" + anchor, 1)


def main() -> int:
    functions = _port_functions()
    globals_block = _port_globals()
    f_text = CLASSIC_F.read_text(encoding="utf-8")
    g_text = CLASSIC_G.read_text(encoding="utf-8")
    f_text = _replace_block(
        f_text,
        BEGIN_FUNCTIONS,
        END_FUNCTIONS,
        functions,
        anchor="function AC_WarglaiveFinishCharge takes timer t",
    )
    g_text = _replace_block(
        g_text,
        BEGIN_GLOBALS,
        END_GLOBALS,
        globals_block,
        anchor="integer AC_WARGLAIVE_ITEM = 'I106'",
    )
    CLASSIC_F.write_text(f_text, encoding="utf-8")
    CLASSIC_G.write_text(g_text, encoding="utf-8")
    print("ported", functions.count("\nfunction "), "route functions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
