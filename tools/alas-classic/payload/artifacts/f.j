// ALAS_CLASSIC_ARTIFACTS_V1
// 1.27-compatible, item-owned artifact runtime.

function AC_NoOp takes nothing returns nothing
endfunction

function AC_Message takes player p, string s returns nothing
    call DisplayTimedTextToPlayer(p, 0.0, 0.0, 12.0, "|cff66ccff[ALAS Classic]|r " + s)
endfunction

function AC_GetSelectedUnit takes player p returns unit
    local group g = CreateGroup()
    local unit u
    call GroupEnumUnitsSelected(g, p, null)
    set u = FirstOfGroup(g)
    call DestroyGroup(g)
    set g = null
    return u
endfunction

function AC_GetHero takes player p returns unit
    local unit u = AC_GetSelectedUnit(p)
    local unit h
    if u != null and IsUnitType(u, UNIT_TYPE_HERO) then
        return u
    endif
    call GroupEnumUnitsOfPlayer(bj_lastCreatedGroup, p, null)
    loop
        set h = FirstOfGroup(bj_lastCreatedGroup)
        exitwhen h == null
        call GroupRemoveUnit(bj_lastCreatedGroup, h)
        if IsUnitType(h, UNIT_TYPE_HERO) and not IsUnitType(h, UNIT_TYPE_DEAD) then
            return h
        endif
    endloop
    return u
endfunction

function AC_HasItem takes unit u, integer itemId returns boolean
    local integer slot = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    loop
        exitwhen slot >= 6
        set it = UnitItemInSlot(u, slot)
        if it != null and GetItemTypeId(it) == itemId then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set it = null
    return false
endfunction

function AC_WingIndex takes integer itemId returns integer
    local integer i = 1
    loop
        exitwhen i >= AC_WING_COUNT
        if AC_WING_ITEMS[i] == itemId then
            return i
        endif
        set i = i + 1
    endloop
    return -1
endfunction

function AC_HasManagedEquipment takes unit u returns boolean
    local integer i = 0
    if u == null or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
        return false
    endif
    if AC_HasItem(u, AC_HAND_ITEM) or AC_HasItem(u, AC_FROST_ITEM) or AC_HasItem(u, AC_WARGLAIVE_ITEM) then
        return true
    endif
    if AC_HasItem(u, AC_TERMINAL_ITEM) or AC_HasItem(u, AC_EXCELLENT_TERMINAL_ITEM) then
        return true
    endif
    loop
        exitwhen i >= AC_WING_COUNT
        if AC_HasItem(u, AC_WING_ITEMS[i]) then
            return true
        endif
        set i = i + 1
    endloop
    return false
endfunction

function AC_PlayerHasExcellentTerminal takes player p returns boolean
    local group g = CreateGroup()
    local unit u
    call GroupEnumUnitsOfPlayer(g, p, null)
    loop
        set u = FirstOfGroup(g)
        exitwhen u == null
        call GroupRemoveUnit(g, u)
        if AC_HasItem(u, AC_EXCELLENT_TERMINAL_ITEM) then
            call DestroyGroup(g)
            set g = null
            set u = null
            return true
        endif
    endloop
    call DestroyGroup(g)
    set g = null
    set u = null
    return false
endfunction

function AC_SyncEngineeringAuthorization takes player p returns nothing
    local integer allowed = 0
    local integer playerId
    if p == null then
        return
    endif
    set playerId = GetPlayerId(p)
    if AC_PlayerHasExcellentTerminal(p) then
        set allowed = 1
        set AC_ENGINEERING_AUTH_ACTIVE[playerId] = true
    elseif not AC_ENGINEERING_AUTH_ACTIVE[playerId] then
        return
    else
        set AC_ENGINEERING_AUTH_ACTIVE[playerId] = false
    endif
    call SetPlayerTechMaxAllowed(p, AC_ENGINEERING_AUTH_TECH, 1)
    call SetPlayerTechResearched(p, AC_ENGINEERING_AUTH_TECH, allowed)
    call SetPlayerTechMaxAllowed(p, AC_ENGINEERING_SIGMA_TECH, allowed)
    call SetPlayerTechMaxAllowed(p, AC_ENGINEERING_EXCELLENT_TECH, allowed)
    call SetPlayerTechMaxAllowed(p, AC_ENGINEERING_OMEGA_TECH, allowed)
    set p = null
endfunction

function AC_ClearWarglaiveStack takes unit u returns nothing
    local integer unitId
    local timer t
    if u == null or AC_WGL_STACK_TABLE == null then
        return
    endif
    set unitId = GetHandleId(u)
    set t = LoadTimerHandle(AC_WGL_STACK_TABLE, unitId, 1)
    if t != null then
        call PauseTimer(t)
        call FlushChildHashtable(AC_WGL_STACK_TIMER_TABLE, GetHandleId(t))
        call DestroyTimer(t)
    endif
    call FlushChildHashtable(AC_WGL_STACK_TABLE, unitId)
    if GetUnitTypeId(u) != 0 and GetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK) > 0 then
        call SetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK, 1)
    endif
    set t = null
endfunction

function AC_WarglaiveSyncUnit takes unit u returns nothing
    local boolean hasItem
    if u == null or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
        return
    endif
    set hasItem = AC_HasItem(u, AC_WARGLAIVE_ITEM)
    if hasItem then
        if GetUnitAbilityLevel(u, AC_WARGLAIVE_BOOK) == 0 then
            call UnitAddAbility(u, AC_WARGLAIVE_BOOK)
            call UnitMakeAbilityPermanent(u, true, AC_WARGLAIVE_BOOK)
        endif
        call SetPlayerAbilityAvailable(GetOwningPlayer(u), AC_WARGLAIVE_BOOK, false)
    else
        call AC_ClearWarglaiveStack(u)
        if GetUnitAbilityLevel(u, AC_WARGLAIVE_BOOK) > 0 then
            call UnitMakeAbilityPermanent(u, false, AC_WARGLAIVE_BOOK)
            call UnitRemoveAbility(u, AC_WARGLAIVE_BOOK)
        endif
    endif
endfunction

function AC_TrackUnit takes unit u returns nothing
    if u == null or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
        return
    endif
    if AC_HasManagedEquipment(u) then
        if not IsUnitInGroup(u, AC_TRACKED) then
            call GroupAddUnit(AC_TRACKED, u)
        endif
    elseif IsUnitInGroup(u, AC_TRACKED) then
        call GroupRemoveUnit(AC_TRACKED, u)
    endif
endfunction

function AC_FingerLevel takes unit u returns integer
    local integer value = GetHeroInt(u, true)
    local integer level = 1 + value / AC_FINGER_STAT_STEP
    if level < 1 then
        set level = 1
    elseif level > AC_FINGER_MAX_LEVEL then
        set level = AC_FINGER_MAX_LEVEL
    endif
    return level
endfunction

function AC_FingerSync takes unit u returns nothing
    local integer level
    if u == null or GetUnitTypeId(u) == 0 or not AC_HasItem(u, AC_HAND_ITEM) then
        return
    endif
    if GetUnitAbilityLevel(u, AC_FINGER_ABILITY) <= 0 then
        return
    endif
    set level = AC_FingerLevel(u)
    if GetUnitAbilityLevel(u, AC_FINGER_ABILITY) != level then
        call SetUnitAbilityLevel(u, AC_FINGER_ABILITY, level)
    endif
endfunction

function AC_SyncBooks takes unit u, integer index returns nothing
    local integer book = AC_WING_BOOKS[index]
    if AC_HasItem(u, AC_WING_ITEMS[index]) then
        if book != 0 then
            if GetUnitAbilityLevel(u, book) == 0 then
                call UnitAddAbility(u, book)
                call UnitMakeAbilityPermanent(u, true, book)
            endif
            call SetPlayerAbilityAvailable(GetOwningPlayer(u), book, false)
        endif
    elseif book != 0 and GetUnitAbilityLevel(u, book) > 0 then
        call UnitRemoveAbility(u, book)
    endif
endfunction

function AC_SyncUnit takes unit u returns nothing
    local integer i = 0
    if u == null or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
        return
    endif
    loop
        exitwhen i >= AC_WING_COUNT
        call AC_SyncBooks(u, i)
        set i = i + 1
    endloop
    call AC_FingerSync(u)
    call AC_WarglaiveSyncUnit(u)
    call AC_SyncEngineeringAuthorization(GetOwningPlayer(u))
    call AC_TrackUnit(u)
endfunction

function AC_OnInventoryEvent takes nothing returns nothing
    local unit u = GetTriggerUnit()
    if u != null and GetUnitTypeId(u) != 0 and IsUnitType(u, UNIT_TYPE_HERO) then
        call AC_SyncUnit(u)
        call TriggerSleepAction(0.05)
        if u != null and GetUnitTypeId(u) != 0 then
            call AC_SyncUnit(u)
        endif
    endif
    set u = null
endfunction

function AC_SyncTracked takes nothing returns nothing
    local group work = CreateGroup()
    local unit u
    call GroupAddGroup(AC_TRACKED, work)
    loop
        set u = FirstOfGroup(work)
        exitwhen u == null
        call GroupRemoveUnit(work, u)
        if GetUnitTypeId(u) != 0 and IsUnitType(u, UNIT_TYPE_HERO) then
            call AC_SyncUnit(u)
        endif
    endloop
    call DestroyGroup(work)
    set work = null
    set u = null
endfunction

function AC_ShowFingerSoul takes unit u returns nothing
    local texttag tt = CreateTextTag()
    call SetTextTagText(tt, "魔神之握·夺魂：智力 +1", 0.023)
    call SetTextTagPosUnit(tt, u, 96.0)
    call SetTextTagColor(tt, 204, 0, 255, 255)
    call SetTextTagVelocity(tt, 0.0, 0.035)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.5)
    call SetTextTagFadepoint(tt, 1.0)
    call SetTextTagVisibility(tt, GetLocalPlayer() == GetOwningPlayer(u))
    set tt = null
endfunction

function AC_FingerSoulEligible takes unit target returns boolean
    local integer ownerId
    if target == null or GetUnitTypeId(target) == 0 then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_STRUCTURE) or IsUnitType(target, UNIT_TYPE_MECHANICAL) then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_SUMMONED) or IsUnitIllusion(target) then
        return false
    endif
    set ownerId = GetPlayerId(GetOwningPlayer(target))
    return ownerId != PLAYER_NEUTRAL_PASSIVE
endfunction

function AC_FingerSoulChance takes unit target returns integer
    if IsUnitType(target, UNIT_TYPE_HERO) then
        return 100
    endif
    if GetUnitLevel(target) >= 8 or GetUnitState(target, UNIT_STATE_MAX_LIFE) >= 2000.0 then
        return 25
    endif
    return 0
endfunction

function AC_OnFinger takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local unit target = GetSpellTargetUnit()
    local player p
    local integer stat
    local integer soulChance
    local boolean awardSoul
    local boolean targetKilled = false
    local real damage
    if GetSpellAbilityId() != AC_FINGER_ABILITY then
        set caster = null
        set target = null
        return
    endif
    if caster == null or target == null or not AC_HasItem(caster, AC_HAND_ITEM) then
        set caster = null
        set target = null
        return
    endif
    if not IsUnitEnemy(target, GetOwningPlayer(caster)) then
        set caster = null
        set target = null
        return
    endif
    set p = GetOwningPlayer(caster)
    set stat = GetHeroInt(caster, true)
    if IsUnitType(target, UNIT_TYPE_HERO) then
        set damage = I2R(stat) * AC_FINGER_HERO_MULT
    else
        set damage = I2R(stat) * AC_FINGER_OTHER_MULT
    endif
    if damage < 1.0 then
        set damage = 1.0
    endif
    set soulChance = 0
    if AC_FingerSoulEligible(target) then
        set soulChance = AC_FingerSoulChance(target)
    endif
    set awardSoul = soulChance > 0 and GetRandomInt(1, 100) <= soulChance
    call SetUnitExploded(target, true)
    call UnitDamageTarget(caster, target, damage, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
    if GetUnitTypeId(target) == 0 or GetWidgetLife(target) <= 0.405 then
        set targetKilled = true
    else
        call SetUnitExploded(target, false)
    endif
    if awardSoul and targetKilled then
        call SetHeroInt(caster, GetHeroInt(caster, false) + 1, true)
        call AC_FingerSync(caster)
        call AC_ShowFingerSoul(caster)
    endif
    set p = null
    set caster = null
    set target = null
endfunction

function AC_OnPlunder takes unit killer, unit victim returns nothing
    local integer level
    local integer roll
    local integer gold
    local texttag tt
    if killer == null or victim == null or not AC_HasItem(killer, AC_HAND_ITEM) then
        return
    endif
    if IsUnitType(victim, UNIT_TYPE_STRUCTURE) or IsUnitType(victim, UNIT_TYPE_MECHANICAL) then
        return
    endif
    if IsUnitType(victim, UNIT_TYPE_SUMMONED) or IsUnitIllusion(victim) then
        return
    endif
    if IsUnitAlly(victim, GetOwningPlayer(killer)) then
        return
    endif
    if GetUnitState(victim, UNIT_STATE_MAX_LIFE) < AC_PLUNDER_MIN_HP then
        return
    endif
    set level = GetUnitLevel(victim)
    if level < 1 then
        set level = 1
    endif
    set roll = GetRandomInt(1, level)
    set gold = (AC_PLUNDER_BASE + level * AC_PLUNDER_PER_LEVEL + roll * AC_PLUNDER_RANDOM) / AC_PLUNDER_DIV
    if gold < 1 then
        set gold = 1
    endif
    call AdjustPlayerStateBJ(gold, GetOwningPlayer(killer), PLAYER_STATE_RESOURCE_GOLD)
    set tt = CreateTextTag()
    call SetTextTagText(tt, "掠夺+" + I2S(gold), 0.023)
    call SetTextTagPos(tt, GetUnitX(victim), GetUnitY(victim), 150.0)
    call SetTextTagVelocity(tt, 0.0, 0.035)
    call SetTextTagColor(tt, 255, 255, 77, 255)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.0)
    call SetTextTagFadepoint(tt, 0.75)
    set tt = null
endfunction

function AC_IsValidEnemy takes unit source, unit target returns boolean
    if source == null or target == null or GetUnitTypeId(target) == 0 then
        return false
    endif
    if target == source or GetWidgetLife(target) <= 0.405 or IsUnitType(target, UNIT_TYPE_DEAD) then
        return false
    endif
    return IsUnitEnemy(target, GetOwningPlayer(source))
endfunction

function AC_DestroyTimedEffect takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local effect fx = LoadEffectHandle(AC_FX_TABLE, key, 0)
    if fx != null then
        call DestroyEffect(fx)
    endif
    call FlushChildHashtable(AC_FX_TABLE, key)
    call DestroyTimer(t)
    set fx = null
    set t = null
endfunction

function AC_ShowTimedEffect takes string path, real x, real y, real duration returns nothing
    local timer t = CreateTimer()
    local effect fx = AddSpecialEffect(path, x, y)
    call SaveEffectHandle(AC_FX_TABLE, GetHandleId(t), 0, fx)
    call TimerStart(t, duration, false, function AC_DestroyTimedEffect)
    set fx = null
    set t = null
endfunction

function AC_ShowWarglaiveGrowthText takes unit u returns nothing
    local texttag tt = CreateTextTag()
    call SetTextTagText(tt, "埃辛诺斯战刃·邪魂淬炼：敏捷 +1", 0.023)
    call SetTextTagPosUnit(tt, u, 96.0)
    call SetTextTagColor(tt, 120, 255, 140, 255)
    call SetTextTagVelocity(tt, 0.0, 0.035)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.2)
    call SetTextTagFadepoint(tt, 0.8)
    call SetTextTagVisibility(tt, GetLocalPlayer() == GetOwningPlayer(u))
    set tt = null
endfunction

function AC_WarglaiveStackTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local integer unitId = LoadInteger(AC_WGL_STACK_TIMER_TABLE, timerId, 0)
    local unit u = LoadUnitHandle(AC_WGL_STACK_TABLE, unitId, 0)
    local real remaining
    if u == null or GetUnitTypeId(u) == 0 or GetWidgetLife(u) <= 0.405 then
        if u != null and GetUnitTypeId(u) != 0 and GetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK) > 0 then
            call SetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK, 1)
        endif
        call FlushChildHashtable(AC_WGL_STACK_TIMER_TABLE, timerId)
        call FlushChildHashtable(AC_WGL_STACK_TABLE, unitId)
        call DestroyTimer(t)
    else
        set remaining = LoadReal(AC_WGL_STACK_TABLE, unitId, 3) - 0.10
        if remaining <= 0.0 then
            if GetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK) > 0 then
                call SetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK, 1)
            endif
            call FlushChildHashtable(AC_WGL_STACK_TIMER_TABLE, timerId)
            call FlushChildHashtable(AC_WGL_STACK_TABLE, unitId)
            call DestroyTimer(t)
        else
            call SaveReal(AC_WGL_STACK_TABLE, unitId, 3, remaining)
        endif
    endif
    set u = null
    set t = null
endfunction

function AC_WarglaiveAddStack takes unit u returns nothing
    local integer unitId
    local integer stacks
    local timer t
    if u == null or GetUnitTypeId(u) == 0 or not AC_HasItem(u, AC_WARGLAIVE_ITEM) then
        return
    endif
    set unitId = GetHandleId(u)
    set stacks = LoadInteger(AC_WGL_STACK_TABLE, unitId, 2) + 1
    if stacks > AC_WGL_STACK_MAX then
        set stacks = AC_WGL_STACK_MAX
    endif
    if GetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK) == 0 then
        call AC_WarglaiveSyncUnit(u)
    endif
    if GetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK) > 0 then
        call SetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK, stacks + 1)
    endif
    call SaveUnitHandle(AC_WGL_STACK_TABLE, unitId, 0, u)
    call SaveInteger(AC_WGL_STACK_TABLE, unitId, 2, stacks)
    call SaveReal(AC_WGL_STACK_TABLE, unitId, 3, AC_WGL_STACK_DURATION)
    set t = LoadTimerHandle(AC_WGL_STACK_TABLE, unitId, 1)
    if t == null then
        set t = CreateTimer()
        call SaveTimerHandle(AC_WGL_STACK_TABLE, unitId, 1, t)
        call SaveInteger(AC_WGL_STACK_TIMER_TABLE, GetHandleId(t), 0, unitId)
        call TimerStart(t, 0.10, true, function AC_WarglaiveStackTick)
    endif
    set t = null
endfunction

function AC_WarglaiveIsChargeTarget takes unit caster, unit target returns boolean
    if target == null or GetUnitTypeId(target) == 0 then
        return false
    endif
    if target == caster or GetWidgetLife(target) <= 0.405 then
        return false
    endif
    if not IsUnitEnemy(target, GetOwningPlayer(caster)) then
        return false
    endif
    return not IsUnitType(target, UNIT_TYPE_STRUCTURE)
endfunction

function AC_WarglaiveFinishCharge takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local integer unitId
    local unit caster = LoadUnitHandle(AC_WGL_CHARGE_TABLE, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_WGL_CHARGE_TABLE, timerId, 1)
    if caster != null and GetUnitTypeId(caster) != 0 then
        set unitId = GetHandleId(caster)
        if LoadTimerHandle(AC_WGL_CASTER_TABLE, unitId, 0) == t then
            call FlushChildHashtable(AC_WGL_CASTER_TABLE, unitId)
        endif
        call PauseUnit(caster, false)
        call SetUnitPathing(caster, true)
        call IssueImmediateOrder(caster, "stop")
        call ResetUnitAnimation(caster)
    endif
    if hitGroup != null then
        call DestroyGroup(hitGroup)
    endif
    call FlushChildHashtable(AC_WGL_CHARGE_TABLE, timerId)
    call DestroyTimer(t)
    set caster = null
    set hitGroup = null
endfunction

function AC_WarglaiveChargeTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_WGL_CHARGE_TABLE, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_WGL_CHARGE_TABLE, timerId, 1)
    local group candidates
    local unit victim
    local integer step = LoadInteger(AC_WGL_CHARGE_TABLE, timerId, 2)
    local real startX = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 3)
    local real startY = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 4)
    local real angle = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 5)
    local real damage = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 6)
    local real chargeDistance = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 7)
    local real traveled
    local real x
    local real y
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 or not AC_HasItem(caster, AC_WARGLAIVE_ITEM) then
        call AC_WarglaiveFinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if not IsUnitPaused(caster) or IsUnitType(caster, UNIT_TYPE_STUNNED) then
        call AC_WarglaiveFinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    set step = step + 1
    set traveled = I2R(step) * AC_WGL_CHARGE_STEP
    if traveled > chargeDistance then
        set traveled = chargeDistance
    endif
    set x = startX + traveled * Cos(angle)
    set y = startY + traveled * Sin(angle)
    call SetUnitX(caster, x)
    call SetUnitY(caster, y)
    call SetUnitFacing(caster, angle * bj_RADTODEG)
    call AC_ShowTimedEffect("StormfallRed.mdx", x, y, 0.55)
    set candidates = CreateGroup()
    call GroupEnumUnitsInRange(candidates, x, y, AC_WGL_CHARGE_RADIUS, null)
    loop
        set victim = FirstOfGroup(candidates)
        exitwhen victim == null
        call GroupRemoveUnit(candidates, victim)
        if not IsUnitInGroup(victim, hitGroup) and AC_WarglaiveIsChargeTarget(caster, victim) then
            call GroupAddUnit(hitGroup, victim)
            call AC_WarglaiveAddStack(caster)
            call UnitDamageTarget(caster, victim, damage, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
            call AC_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
        endif
    endloop
    call DestroyGroup(candidates)
    call SaveInteger(AC_WGL_CHARGE_TABLE, timerId, 2, step)
    if traveled >= chargeDistance then
        call AC_WarglaiveFinishCharge(t)
    endif
    set candidates = null
    set victim = null
    set caster = null
    set hitGroup = null
    set t = null
endfunction

function AC_WarglaiveStartCharge takes unit caster, real targetX, real targetY returns nothing
    local integer unitId
    local integer timerId
    local timer previous
    local timer t
    local group hitGroup
    local real startX
    local real startY
    local real dx
    local real dy
    local real angle
    local real chargeDistance
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        return
    endif
    if not AC_HasItem(caster, AC_WARGLAIVE_ITEM) then
        return
    endif
    set unitId = GetHandleId(caster)
    set previous = LoadTimerHandle(AC_WGL_CASTER_TABLE, unitId, 0)
    if previous != null then
        set previous = null
        return
    endif
    call PlaySound("Abilities\\Spells\\Human\\ThunderClap\\ThunderClapCaster.wav")
    set startX = GetUnitX(caster)
    set startY = GetUnitY(caster)
    set dx = targetX - startX
    set dy = targetY - startY
    if dx * dx + dy * dy < 1.0 then
        set angle = GetUnitFacing(caster) * bj_DEGTORAD
    else
        set angle = Atan2(dy, dx)
    endif
    set t = CreateTimer()
    set timerId = GetHandleId(t)
    set hitGroup = CreateGroup()
    call SaveUnitHandle(AC_WGL_CHARGE_TABLE, timerId, 0, caster)
    call SaveGroupHandle(AC_WGL_CHARGE_TABLE, timerId, 1, hitGroup)
    call SaveInteger(AC_WGL_CHARGE_TABLE, timerId, 2, 0)
    call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 3, startX)
    call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 4, startY)
    call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 5, angle)
    call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 6, I2R(GetHeroAgi(caster, true)) * AC_WGL_CHARGE_DAMAGE_MULT)
    set chargeDistance = RMinBJ(AC_WGL_CHARGE_MAX_DISTANCE, AC_WGL_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * AC_WGL_CHARGE_AGI_MULT)
    call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 7, chargeDistance)
    call SaveTimerHandle(AC_WGL_CASTER_TABLE, unitId, 0, t)
    call SetUnitPathing(caster, false)
    call SetUnitFacing(caster, angle * bj_RADTODEG)
    call SetUnitAnimation(caster, "attack slam")
    call PauseUnit(caster, true)
    call TimerStart(t, AC_WGL_CHARGE_INTERVAL, true, function AC_WarglaiveChargeTick)
    set previous = null
    set t = null
    set hitGroup = null
endfunction

function AC_OnWarglaiveCharge takes nothing returns nothing
    if GetSpellAbilityId() != AC_WARGLAIVE_CHARGE then
        return
    endif
    call AC_WarglaiveStartCharge(GetTriggerUnit(), GetSpellTargetX(), GetSpellTargetY())
endfunction

function AC_WarglaiveJudgment takes unit attacker, unit victim returns nothing
    local group scan = CreateGroup()
    local group targets = CreateGroup()
    local unit target
    local player owner = GetOwningPlayer(attacker)
    local real startX = GetUnitX(attacker)
    local real startY = GetUnitY(attacker)
    local real targetX = GetUnitX(victim)
    local real targetY = GetUnitY(victim)
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real dirX
    local real dirY
    local real relX
    local real relY
    local real forward
    local real lateral
    local real damage = AC_WGL_JUDGMENT_BASE_DAMAGE + I2R(GetHeroAgi(attacker, true))
    local integer i = 0
    if distance < 1.0 then
        set dirX = Cos(GetUnitFacing(attacker) * bj_DEGTORAD)
        set dirY = Sin(GetUnitFacing(attacker) * bj_DEGTORAD)
    else
        set dirX = dx / distance
        set dirY = dy / distance
    endif
    call GroupEnumUnitsInRange(scan, startX, startY, AC_WGL_JUDGMENT_PATH_LENGTH + AC_WGL_JUDGMENT_PATH_RADIUS, null)
    loop
        set target = FirstOfGroup(scan)
        exitwhen target == null
        call GroupRemoveUnit(scan, target)
        if target != attacker and GetWidgetLife(target) > 0.405 and IsUnitEnemy(target, owner) and not IsUnitType(target, UNIT_TYPE_FLYING) then
            set relX = GetUnitX(target) - startX
            set relY = GetUnitY(target) - startY
            set forward = relX * dirX + relY * dirY
            set lateral = RAbsBJ(relX * dirY - relY * dirX)
            if forward >= -64.0 and forward <= AC_WGL_JUDGMENT_PATH_LENGTH and lateral <= AC_WGL_JUDGMENT_PATH_RADIUS then
                call GroupAddUnit(targets, target)
            endif
        endif
        set target = null
    endloop
    if victim != null and GetWidgetLife(victim) > 0.405 and IsUnitEnemy(victim, owner) and not IsUnitInGroup(victim, targets) then
        call GroupAddUnit(targets, victim)
    endif
    loop
        exitwhen i > 5
        call AC_ShowTimedEffect("StormfallRed.mdx", startX + dirX * I2R(i * 150), startY + dirY * I2R(i * 150), 0.55)
        set i = i + 1
    endloop
    loop
        set target = FirstOfGroup(targets)
        exitwhen target == null
        call GroupRemoveUnit(targets, target)
        call UnitDamageTarget(attacker, target, damage, false, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)
        call AC_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(target), GetUnitY(target), 0.8)
        set target = null
    endloop
    call DestroyGroup(scan)
    call DestroyGroup(targets)
    set scan = null
    set targets = null
    set target = null
    set owner = null
endfunction

function AC_OnWarglaiveAttack takes nothing returns nothing
    local unit attacker = GetAttacker()
    local unit victim = GetTriggerUnit()
    local integer chance
    if attacker == null or victim == null or GetUnitTypeId(attacker) == 0 then
        set attacker = null
        set victim = null
        return
    endif
    if not IsUnitType(attacker, UNIT_TYPE_HERO) or not AC_HasItem(attacker, AC_WARGLAIVE_ITEM) then
        set attacker = null
        set victim = null
        return
    endif
    if not AC_IsValidEnemy(attacker, victim) then
        set attacker = null
        set victim = null
        return
    endif
    if not IsUnitType(victim, UNIT_TYPE_STRUCTURE) and not IsUnitType(victim, UNIT_TYPE_MECHANICAL) then
        if GetRandomInt(1, 100) <= AC_WGL_GROWTH_CHANCE then
            call SetHeroAgi(attacker, GetHeroAgi(attacker, false) + 1, true)
            call AC_ShowWarglaiveGrowthText(attacker)
        endif
    endif
    set chance = AC_WGL_JUDGMENT_NORMAL_CHANCE
    if IsUnitType(victim, UNIT_TYPE_HERO) then
        set chance = AC_WGL_JUDGMENT_HERO_CHANCE
    endif
    if GetRandomInt(1, 100) <= chance then
        call AC_WarglaiveJudgment(attacker, victim)
    endif
    set attacker = null
    set victim = null
endfunction

function AC_ClearFreeze takes unit u returns nothing
    local integer unitKey
    local integer timerKey
    local timer t
    local effect fx
    if u == null or AC_FREEZE_TABLE == null then
        return
    endif
    set unitKey = GetHandleId(u)
    if HaveSavedHandle(AC_FREEZE_TABLE, unitKey, 0) then
        set t = LoadTimerHandle(AC_FREEZE_TABLE, unitKey, 0)
        if t != null then
            set timerKey = GetHandleId(t)
            set fx = LoadEffectHandle(AC_FREEZE_TIMER_TABLE, timerKey, 1)
            if fx != null then
                call DestroyEffect(fx)
            endif
            call FlushChildHashtable(AC_FREEZE_TIMER_TABLE, timerKey)
            call DestroyTimer(t)
        endif
        call FlushChildHashtable(AC_FREEZE_TABLE, unitKey)
    endif
    if GetUnitTypeId(u) != 0 then
        call PauseUnit(u, false)
        call SetUnitTimeScale(u, 1.0)
    endif
    set t = null
    set fx = null
endfunction

function AC_Unfreeze takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerKey = GetHandleId(t)
    local unit u = LoadUnitHandle(AC_FREEZE_TIMER_TABLE, timerKey, 0)
    local integer unitKey = LoadInteger(AC_FREEZE_TIMER_TABLE, timerKey, 2)
    local effect fx = LoadEffectHandle(AC_FREEZE_TIMER_TABLE, timerKey, 1)
    if fx != null then
        call DestroyEffect(fx)
    endif
    if u != null and GetUnitTypeId(u) != 0 then
        call PauseUnit(u, false)
        call SetUnitTimeScale(u, 1.0)
    endif
    call FlushChildHashtable(AC_FREEZE_TABLE, unitKey)
    call FlushChildHashtable(AC_FREEZE_TIMER_TABLE, timerKey)
    call DestroyTimer(t)
    set u = null
    set fx = null
    set t = null
endfunction

function AC_FreezeUnit takes unit u, real duration returns nothing
    local integer unitKey
    local integer timerKey
    local timer t
    local effect fx
    if u == null or GetUnitTypeId(u) == 0 or GetWidgetLife(u) <= 0.405 then
        return
    endif
    if GetUnitAbilityLevel(u, 'Avul') > 0 then
        return
    endif
    set unitKey = GetHandleId(u)
    if HaveSavedHandle(AC_FREEZE_TABLE, unitKey, 0) then
        set t = LoadTimerHandle(AC_FREEZE_TABLE, unitKey, 0)
        set timerKey = GetHandleId(t)
        call TimerStart(t, duration, false, function AC_Unfreeze)
        set t = null
        return
    endif
    set t = CreateTimer()
    set timerKey = GetHandleId(t)
    set fx = AddSpecialEffectTarget("Abilities\\Spells\\Undead\\FreezingBreath\\FreezingBreathTargetArt.mdl", u, "origin")
    call SaveTimerHandle(AC_FREEZE_TABLE, unitKey, 0, t)
    call SaveUnitHandle(AC_FREEZE_TIMER_TABLE, timerKey, 0, u)
    call SaveEffectHandle(AC_FREEZE_TIMER_TABLE, timerKey, 1, fx)
    call SaveInteger(AC_FREEZE_TIMER_TABLE, timerKey, 2, unitKey)
    call PauseUnit(u, true)
    call SetUnitTimeScale(u, 0.0)
    call TimerStart(t, duration, false, function AC_Unfreeze)
    set t = null
    set fx = null
endfunction

function AC_OnFrostSpell takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local unit target
    local group g
    local real damage
    local real freezeDuration
    if GetSpellAbilityId() != AC_FROST_ABILITY then
        set caster = null
        return
    endif
    if caster == null or not AC_HasItem(caster, AC_FROST_ITEM) then
        set caster = null
        return
    endif
    call SetUnitAnimation(caster, "stand")
    call AC_ShowTimedEffect("war3campImported\\IceStompRaised.mdx", GetUnitX(caster), GetUnitY(caster), 1.5)
    call TriggerSleepAction(0.05)
    if caster == null or GetUnitTypeId(caster) == 0 then
        set caster = null
        return
    endif
    set damage = I2R(AC_FROST_DAMAGE) + I2R(GetHeroStr(caster, true)) * AC_FROST_STAT_MULT
    set g = CreateGroup()
    call GroupEnumUnitsInRange(g, GetUnitX(caster), GetUnitY(caster), AC_FROST_RADIUS, null)
    loop
        set target = FirstOfGroup(g)
        exitwhen target == null
        call GroupRemoveUnit(g, target)
        if AC_IsValidEnemy(caster, target) then
            if not IsUnitType(target, UNIT_TYPE_MAGIC_IMMUNE) then
                call UnitDamageTarget(caster, target, damage, true, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)
            endif
            if IsUnitType(target, UNIT_TYPE_HERO) then
                set freezeDuration = 3.0
            else
                set freezeDuration = 5.0
            endif
            call AC_FreezeUnit(target, freezeDuration)
        endif
    endloop
    call DestroyGroup(g)
    set g = null
    set target = null
    set caster = null
endfunction

function AC_ClearNovaSource takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerKey = GetHandleId(t)
    local integer dummyKey = LoadInteger(AC_NOVA_SOURCE_TABLE, timerKey, 0)
    call FlushChildHashtable(AC_NOVA_SOURCE_TABLE, dummyKey)
    call FlushChildHashtable(AC_NOVA_SOURCE_TABLE, timerKey)
    call DestroyTimer(t)
    set t = null
endfunction

function AC_OnFrostAttack takes nothing returns nothing
    local unit attacker = GetAttacker()
    local unit victim = GetTriggerUnit()
    local unit dummy
    local timer t
    if attacker == null or victim == null or not AC_HasItem(attacker, AC_FROST_ITEM) then
        set attacker = null
        set victim = null
        return
    endif
    if not AC_IsValidEnemy(attacker, victim) or IsUnitType(victim, UNIT_TYPE_STRUCTURE) then
        set attacker = null
        set victim = null
        return
    endif
    if GetRandomReal(0.0, 1.0) > AC_FROST_NOVA_CHANCE then
        set attacker = null
        set victim = null
        return
    endif
    set dummy = CreateUnit(GetOwningPlayer(attacker), AC_ASH_THUNDER_DUMMY, GetUnitX(victim), GetUnitY(victim), 0.0)
    call UnitAddAbility(dummy, 'Aloc')
    call SetUnitScale(dummy, 0.01, 0.01, 0.01)
    call SetUnitVertexColor(dummy, 255, 255, 255, 0)
    call UnitAddAbility(dummy, AC_FROST_NOVA_ABILITY)
    call SaveUnitHandle(AC_NOVA_SOURCE_TABLE, GetHandleId(dummy), 0, attacker)
    call IssueTargetOrder(dummy, "frostnova", victim)
    call UnitApplyTimedLife(dummy, 'BTLF', 1.2)
    set t = CreateTimer()
    call SaveInteger(AC_NOVA_SOURCE_TABLE, GetHandleId(t), 0, GetHandleId(dummy))
    call TimerStart(t, 1.2, false, function AC_ClearNovaSource)
    set dummy = null
    set t = null
    set attacker = null
    set victim = null
endfunction

function AC_ShowFrostSoul takes unit u returns nothing
    local texttag tt = CreateTextTag()
    call SetTextTagText(tt, "霜之哀伤·噬魂：力量 +1", 0.023)
    call SetTextTagPosUnit(tt, u, 96.0)
    call SetTextTagColor(tt, 157, 92, 255, 255)
    call SetTextTagVelocity(tt, 0.0, 0.035)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.5)
    call SetTextTagFadepoint(tt, 1.0)
    call SetTextTagVisibility(tt, GetLocalPlayer() == GetOwningPlayer(u))
    set tt = null
endfunction

function AC_FrostSoulEligible takes unit source, unit victim returns boolean
    local integer ownerId
    if source == null or victim == null or GetUnitTypeId(victim) == 0 then
        return false
    endif
    if IsUnitType(victim, UNIT_TYPE_STRUCTURE) or IsUnitType(victim, UNIT_TYPE_MECHANICAL) then
        return false
    endif
    if IsUnitType(victim, UNIT_TYPE_SUMMONED) or IsUnitIllusion(victim) then
        return false
    endif
    set ownerId = GetPlayerId(GetOwningPlayer(victim))
    if ownerId == PLAYER_NEUTRAL_PASSIVE then
        return false
    endif
    return IsUnitEnemy(victim, GetOwningPlayer(source)) or ownerId == PLAYER_NEUTRAL_AGGRESSIVE
endfunction

function AC_OnDeath takes nothing returns nothing
    local unit victim = GetDyingUnit()
    local unit killer = GetKillingUnit()
    local unit source = killer
    local real chance
    if victim == null or killer == null then
        set victim = null
        set killer = null
        set source = null
        return
    endif
    call AC_OnPlunder(killer, victim)
    call AC_ClearFreeze(victim)
    if not AC_HasItem(killer, AC_FROST_ITEM) then
        set source = LoadUnitHandle(AC_NOVA_SOURCE_TABLE, GetHandleId(killer), 0)
    endif
    if source == null or not IsUnitType(source, UNIT_TYPE_HERO) or not AC_HasItem(source, AC_FROST_ITEM) then
        set victim = null
        set killer = null
        set source = null
        return
    endif
    if not AC_FrostSoulEligible(source, victim) then
        set victim = null
        set killer = null
        set source = null
        return
    endif
    if IsUnitType(victim, UNIT_TYPE_HERO) then
        set chance = AC_FROST_SOUL_HERO
    else
        set chance = AC_FROST_SOUL_NORMAL
    endif
    if GetRandomReal(0.0, 1.0) <= chance then
        call SetHeroStr(source, GetHeroStr(source, false) + 1, true)
        call AC_ShowFrostSoul(source)
    endif
    set victim = null
    set killer = null
    set source = null
endfunction

function AC_HighestStat takes unit u returns integer
    local integer best = GetHeroStr(u, true)
    local integer value = GetHeroAgi(u, true)
    if value > best then
        set best = value
    endif
    set value = GetHeroInt(u, true)
    if value > best then
        set best = value
    endif
    return best
endfunction

function AC_ImmolationUnit takes nothing returns nothing
    local unit caster = GetEnumUnit()
    local group g
    local unit target
    local real damage
    if caster == null or GetUnitTypeId(caster) == 0 or not AC_HasItem(caster, AC_STAR_ITEM) then
        set caster = null
        return
    endif
    set damage = I2R(AC_HighestStat(caster)) * AC_IMMO_STAT_MULT
    set g = CreateGroup()
    call GroupEnumUnitsInRange(g, GetUnitX(caster), GetUnitY(caster), AC_IMMO_RADIUS, null)
    loop
        set target = FirstOfGroup(g)
        exitwhen target == null
        call GroupRemoveUnit(g, target)
        if AC_IsValidEnemy(caster, target) and not IsUnitType(target, UNIT_TYPE_MAGIC_IMMUNE) and not IsUnitType(target, UNIT_TYPE_STRUCTURE) then
            call UnitDamageTarget(caster, target, damage, true, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)
        endif
    endloop
    call DestroyGroup(g)
    set g = null
    set target = null
    set caster = null
endfunction

function AC_ImmolationStep takes nothing returns nothing
    call ForGroup(AC_TRACKED, function AC_ImmolationUnit)
endfunction

function AC_AshHit takes unit caster, real x, real y, integer baseDamage, real statMult returns nothing
    local group g = CreateGroup()
    local unit target
    local real damage = I2R(baseDamage) + I2R(AC_HighestStat(caster)) * statMult
    call GroupEnumUnitsInRange(g, x, y, AC_ASH_RADIUS, null)
    loop
        set target = FirstOfGroup(g)
        exitwhen target == null
        call GroupRemoveUnit(g, target)
        if AC_IsValidEnemy(caster, target) and not IsUnitType(target, UNIT_TYPE_MAGIC_IMMUNE) then
            call UnitDamageTarget(caster, target, damage, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
        endif
    endloop
    call DestroyGroup(g)
    set g = null
    set target = null
endfunction

function AC_AshWave takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_ASH_TABLE, key, 0)
    local real x = LoadReal(AC_ASH_TABLE, key, 1)
    local real y = LoadReal(AC_ASH_TABLE, key, 2)
    local integer left = LoadInteger(AC_ASH_TABLE, key, 3)
    local effect fx
    if caster == null or GetUnitTypeId(caster) == 0 then
        call FlushChildHashtable(AC_ASH_TABLE, key)
        call DestroyTimer(t)
        set t = null
        return
    endif
    call AC_AshHit(caster, x, y, AC_ASH_WAVE_DAMAGE, AC_ASH_WAVE_MULT)
    set fx = AddSpecialEffect("StormfallRed.mdx", x, y)
    call DestroyEffect(fx)
    set left = left - 1
    if left <= 0 then
        call FlushChildHashtable(AC_ASH_TABLE, key)
        call DestroyTimer(t)
    else
        call SaveInteger(AC_ASH_TABLE, key, 3, left)
    endif
    set fx = null
    set caster = null
    set t = null
endfunction

function AC_OnAshFall takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local unit thunder
    local unit rockets
    local player p
    local real x
    local real y
    local timer t
    local effect fx
    if GetSpellAbilityId() != AC_ASH_ABILITY then
        set caster = null
        return
    endif
    if caster == null or not AC_HasItem(caster, AC_STAR_ITEM) then
        set caster = null
        return
    endif
    set p = GetOwningPlayer(caster)
    set x = GetSpellTargetX()
    set y = GetSpellTargetY()
    call PlaySound("Abilities\\Spells\\Human\\ThunderClap\\ThunderClapCaster.wav")
    call SetUnitState(caster, UNIT_STATE_LIFE, GetUnitState(caster, UNIT_STATE_LIFE) + I2R(AC_ASH_HEAL) + I2R(AC_HighestStat(caster)) * AC_ASH_HEAL_MULT)
    set fx = AddSpecialEffectTarget("ssw1.mdx", caster, "origin")
    call DestroyEffect(fx)
    set fx = AddSpecialEffect("StormfallRed.mdx", x, y)
    call DestroyEffect(fx)
    call AC_AshHit(caster, x, y, AC_ASH_DAMAGE, AC_ASH_STAT_MULT)
    set thunder = CreateUnit(p, AC_ASH_THUNDER_DUMMY, x, y, 0.0)
    call UnitAddAbility(thunder, 'Aloc')
    call UnitAddAbility(thunder, AC_ASH_THUNDER)
    call IssueImmediateOrder(thunder, "thunderclap")
    call UnitApplyTimedLife(thunder, 'BTLF', 2.0)
    set rockets = CreateUnit(p, AC_ASH_ROCKET_DUMMY, x, y, 0.0)
    call UnitAddAbility(rockets, 'Aloc')
    call UnitAddAbility(rockets, AC_ASH_ROCKETS)
    call IssuePointOrder(rockets, "clusterrockets", x, y)
    call UnitApplyTimedLife(rockets, 'BTLF', 4.0)
    set t = CreateTimer()
    call SaveUnitHandle(AC_ASH_TABLE, GetHandleId(t), 0, caster)
    call SaveReal(AC_ASH_TABLE, GetHandleId(t), 1, x)
    call SaveReal(AC_ASH_TABLE, GetHandleId(t), 2, y)
    call SaveInteger(AC_ASH_TABLE, GetHandleId(t), 3, AC_ASH_WAVE_COUNT)
    call TimerStart(t, AC_ASH_WAVE_INTERVAL, true, function AC_AshWave)
    set t = null
    set thunder = null
    set rockets = null
    set p = null
    set caster = null
    set fx = null
endfunction

function AC_OnStrategicConstructFinish takes nothing returns nothing
    local unit built = GetTriggerUnit()
    if built != null and GetUnitTypeId(built) == 'hB0I' then
        if GetUnitAbilityLevel(built, 'ACnr') == 0 then
            call UnitAddAbility(built, 'ACnr')
            call UnitMakeAbilityPermanent(built, true, 'ACnr')
        endif
        if GetUnitAbilityLevel(built, 'ANre') == 0 then
            call UnitAddAbility(built, 'ANre')
            call UnitMakeAbilityPermanent(built, true, 'ANre')
        endif
    endif
    set built = null
endfunction

function AC_OnRobotSummon takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local player owner
    local group g
    local unit u
    local unit keep = null
    local unit tracked
    if caster == null or (GetSpellAbilityId() != AC_TERMINAL_SUMMON and GetSpellAbilityId() != AC_OVERLOAD_SUMMON) then
        set caster = null
        return
    endif
    set owner = GetOwningPlayer(caster)
    call TriggerSleepAction(0.05)
    set tracked = LoadUnitHandle(AC_ROBOT_TABLE, GetHandleId(owner), 0)
    set g = CreateGroup()
    call GroupEnumUnitsOfPlayer(g, owner, null)
    loop
        set u = FirstOfGroup(g)
        exitwhen u == null
        call GroupRemoveUnit(g, u)
        if GetUnitTypeId(u) == AC_ROBOT_UNIT then
            if u == tracked then
                call RemoveUnit(u)
            elseif keep == null then
                set keep = u
            else
                call RemoveUnit(u)
            endif
        endif
    endloop
    if keep == null then
        call FlushChildHashtable(AC_ROBOT_TABLE, GetHandleId(owner))
    else
        call SaveUnitHandle(AC_ROBOT_TABLE, GetHandleId(owner), 0, keep)
    endif
    call DestroyGroup(g)
    set g = null
    set u = null
    set tracked = null
    set keep = null
    set owner = null
    set caster = null
endfunction

function AC_OnRobotOrder takes nothing returns nothing
    local unit u = GetTriggerUnit()
    if u != null and GetUnitTypeId(u) == AC_ROBOT_UNIT then
        if GetIssuedOrderId() == OrderId("repair") then
            call SetUnitTimeScale(u, 1.5)
        else
            call SetUnitTimeScale(u, 1.0)
        endif
    endif
    set u = null
endfunction

function AC_GiveWing takes player p, integer itemId returns nothing
    local unit u = AC_GetHero(p)
    local item it
    if u == null or not IsUnitType(u, UNIT_TYPE_HERO) then
        call AC_Message(p, "请先选中一个英雄。")
        return
    endif
    set it = UnitAddItemById(u, itemId)
    if it == null then
        call AC_Message(p, "背包已满。")
    else
        call AC_Message(p, "已获得：" + GetItemName(it))
    endif
    set it = null
    set u = null
endfunction

function AC_LowerAscii takes string s returns string
    local integer i = 0
    local integer c
    local string out = ""
    loop
        exitwhen i >= StringLength(s)
        set c = 0
        if SubString(s, i, i + 1) == "A" then
            set out = out + "a"
        elseif SubString(s, i, i + 1) == "B" then
            set out = out + "b"
        elseif SubString(s, i, i + 1) == "C" then
            set out = out + "c"
        elseif SubString(s, i, i + 1) == "D" then
            set out = out + "d"
        elseif SubString(s, i, i + 1) == "E" then
            set out = out + "e"
        elseif SubString(s, i, i + 1) == "F" then
            set out = out + "f"
        elseif SubString(s, i, i + 1) == "G" then
            set out = out + "g"
        elseif SubString(s, i, i + 1) == "H" then
            set out = out + "h"
        elseif SubString(s, i, i + 1) == "I" then
            set out = out + "i"
        elseif SubString(s, i, i + 1) == "J" then
            set out = out + "j"
        elseif SubString(s, i, i + 1) == "K" then
            set out = out + "k"
        elseif SubString(s, i, i + 1) == "L" then
            set out = out + "l"
        elseif SubString(s, i, i + 1) == "M" then
            set out = out + "m"
        elseif SubString(s, i, i + 1) == "N" then
            set out = out + "n"
        elseif SubString(s, i, i + 1) == "O" then
            set out = out + "o"
        elseif SubString(s, i, i + 1) == "P" then
            set out = out + "p"
        elseif SubString(s, i, i + 1) == "Q" then
            set out = out + "q"
        elseif SubString(s, i, i + 1) == "R" then
            set out = out + "r"
        elseif SubString(s, i, i + 1) == "S" then
            set out = out + "s"
        elseif SubString(s, i, i + 1) == "T" then
            set out = out + "t"
        elseif SubString(s, i, i + 1) == "U" then
            set out = out + "u"
        elseif SubString(s, i, i + 1) == "V" then
            set out = out + "v"
        elseif SubString(s, i, i + 1) == "W" then
            set out = out + "w"
        elseif SubString(s, i, i + 1) == "X" then
            set out = out + "x"
        elseif SubString(s, i, i + 1) == "Y" then
            set out = out + "y"
        elseif SubString(s, i, i + 1) == "Z" then
            set out = out + "z"
        else
            set out = out + SubString(s, i, i + 1)
        endif
        set i = i + 1
    endloop
    return out
endfunction

function AC_OnWingChat takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local string text = AC_LowerAscii(GetEventPlayerChatString())
    local string key = ""
    if text == "wings" then
        call AC_Message(p, "I100 fallen wing / I101 seraph wing / I102 demon wing / I104 star soul")
        return
    endif
    if SubString(text, 0, 5) == "wing " then
        set key = SubString(text, 5, StringLength(text))
    else
        return
    endif
    if key == "i100" or key == "fallen" or key == "fallenwing" then
        call AC_GiveWing(p, 'I100')
    elseif key == "i101" or key == "seraph" or key == "seraphwing" then
        call AC_GiveWing(p, 'I101')
    elseif key == "i102" or key == "demon" or key == "demonwing" then
        call AC_GiveWing(p, 'I102')
    elseif key == "i104" or key == "star" or key == "starsoul" then
        call AC_GiveWing(p, 'I104')
    else
        call AC_Message(p, "未找到翅膀：" + key)
    endif
endfunction

function AC_InitData takes nothing returns nothing
    set AC_WING_COUNT = 4
    set AC_WING_ITEMS[0] = 'I100'
    set AC_WING_BOOKS[0] = 'W080'
    set AC_WING_NAMES[0] = "堕落天使之翼"
    set AC_WING_ITEMS[1] = 'I101'
    set AC_WING_BOOKS[1] = 'W081'
    set AC_WING_NAMES[1] = "炽天使之翼"
    set AC_WING_ITEMS[2] = 'I102'
    set AC_WING_BOOKS[2] = 'W082'
    set AC_WING_NAMES[2] = "恶魔之翼"
    set AC_WING_ITEMS[3] = 'I104'
    set AC_WING_BOOKS[3] = 0
    set AC_WING_NAMES[3] = "星魂之力"
endfunction

function AC_InitialUnit takes nothing returns nothing
    call AC_SyncUnit(GetEnumUnit())
endfunction

function AC_Init takes nothing returns nothing
    local integer i = 0
    local trigger t
    local group initial
    if AC_INITED then
        return
    endif
    set AC_INITED = true
    call AC_InitData()
    set AC_TRACKED = CreateGroup()
    set AC_FREEZE_TABLE = InitHashtable()
    set AC_FREEZE_TIMER_TABLE = InitHashtable()
    set AC_ASH_TABLE = InitHashtable()
    set AC_NOVA_SOURCE_TABLE = InitHashtable()
    set AC_ROBOT_TABLE = InitHashtable()
    set AC_WGL_CHARGE_TABLE = InitHashtable()
    set AC_WGL_CASTER_TABLE = InitHashtable()
    set AC_WGL_STACK_TABLE = InitHashtable()
    set AC_WGL_STACK_TIMER_TABLE = InitHashtable()
    set AC_FX_TABLE = InitHashtable()

    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(t, function AC_OnInventoryEvent)
    set t = null

    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(t, function AC_OnFinger)
    call TriggerAddAction(t, function AC_OnFrostSpell)
    call TriggerAddAction(t, function AC_OnAshFall)
    call TriggerAddAction(t, function AC_OnRobotSummon)
    call TriggerAddAction(t, function AC_OnWarglaiveCharge)
    set t = null

    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_ATTACKED)
    call TriggerAddAction(t, function AC_OnFrostAttack)
    call TriggerAddAction(t, function AC_OnWarglaiveAttack)
    set t = null

    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_DEATH)
    call TriggerAddAction(t, function AC_OnDeath)
    set t = null

    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_CONSTRUCT_FINISH)
    call TriggerAddAction(t, function AC_OnStrategicConstructFinish)
    set t = null

    set t = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call TriggerRegisterPlayerUnitEvent(t, Player(i), EVENT_PLAYER_UNIT_ISSUED_ORDER, null)
        call TriggerRegisterPlayerUnitEvent(t, Player(i), EVENT_PLAYER_UNIT_ISSUED_TARGET_ORDER, null)
        call TriggerRegisterPlayerUnitEvent(t, Player(i), EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER, null)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function AC_OnRobotOrder)
    set t = null

    set i = 0
    set t = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wings", true)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wing ", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function AC_OnWingChat)
    set t = null

    set AC_TRACK_TIMER = CreateTimer()
    call TimerStart(AC_TRACK_TIMER, 0.5, true, function AC_ImmolationStep)
    call TimerStart(CreateTimer(), 1.0, true, function AC_SyncTracked)

    set initial = CreateGroup()
    call GroupEnumUnitsInRect(initial, bj_mapInitialPlayableArea, null)
    call ForGroup(initial, function AC_InitialUnit)
    call DestroyGroup(initial)
    set initial = null
    call AC_Message(Player(0), "经典版神器包已加载。输入 itembrowser 或 search 查询物品。")
endfunction
