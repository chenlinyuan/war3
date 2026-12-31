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

function AC_WarglaiveClearTrueMan takes unit u returns nothing
    local integer unitId
    local timer t
    if u == null or AC_WGL_TRUE_MAN_TABLE == null then
        return
    endif
    set unitId = GetHandleId(u)
    set t = LoadTimerHandle(AC_WGL_TRUE_MAN_TABLE, unitId, 0)
    if t != null then
        call PauseTimer(t)
        call FlushChildHashtable(AC_WGL_TRUE_MAN_TIMER_TABLE, GetHandleId(t))
        call DestroyTimer(t)
    endif
    call FlushChildHashtable(AC_WGL_TRUE_MAN_TABLE, unitId)
    if GetUnitTypeId(u) != 0 then
        if GetUnitAbilityLevel(u, AC_WARGLAIVE_TRUE_MAN_BOOK) > 0 then
            call UnitMakeAbilityPermanent(u, false, AC_WARGLAIVE_TRUE_MAN_BOOK)
            call UnitRemoveAbility(u, AC_WARGLAIVE_TRUE_MAN_BOOK)
        endif
        call UnitRemoveAbility(u, AC_WARGLAIVE_TRUE_MAN_BUFF)
    endif
    set t = null
endfunction

function AC_WarglaiveTrueManExpire takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit u = LoadUnitHandle(AC_WGL_TRUE_MAN_TIMER_TABLE, timerId, 0)
    if u != null and GetUnitTypeId(u) != 0 then
        call AC_WarglaiveClearTrueMan(u)
    else
        call FlushChildHashtable(AC_WGL_TRUE_MAN_TIMER_TABLE, timerId)
        call DestroyTimer(t)
    endif
    set u = null
    set t = null
endfunction

function AC_WarglaiveApplyTrueMan takes unit u returns nothing
    local integer unitId
    local integer timerId
    local timer t
    if u == null or GetUnitTypeId(u) == 0 or AC_WGL_TRUE_MAN_TABLE == null then
        return
    endif
    if GetUnitAbilityLevel(u, AC_WARGLAIVE_TRUE_MAN_BOOK) == 0 then
        call UnitAddAbility(u, AC_WARGLAIVE_TRUE_MAN_BOOK)
        call UnitMakeAbilityPermanent(u, true, AC_WARGLAIVE_TRUE_MAN_BOOK)
    endif
    call SetPlayerAbilityAvailable(GetOwningPlayer(u), AC_WARGLAIVE_TRUE_MAN_BOOK, false)
    set unitId = GetHandleId(u)
    set t = LoadTimerHandle(AC_WGL_TRUE_MAN_TABLE, unitId, 0)
    if t == null then
        set t = CreateTimer()
        call SaveTimerHandle(AC_WGL_TRUE_MAN_TABLE, unitId, 0, t)
        set timerId = GetHandleId(t)
        call SaveUnitHandle(AC_WGL_TRUE_MAN_TIMER_TABLE, timerId, 0, u)
    endif
    call TimerStart(t, AC_WGL_TRUE_MAN_DURATION, false, function AC_WarglaiveTrueManExpire)
    set t = null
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
    local boolean standaloneSkill
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set standaloneSkill = GetUnitAbilityLevel(u, AC_WARGLAIVE_CHARGE) > 0
    if not AC_HasItem(u, AC_WARGLAIVE_ITEM) and not standaloneSkill then
        return
    endif
    set unitId = GetHandleId(u)
    set stacks = LoadInteger(AC_WGL_STACK_TABLE, unitId, 2) + 1
    if stacks > AC_WGL_STACK_MAX then
        set stacks = AC_WGL_STACK_MAX
    endif
    if GetUnitAbilityLevel(u, AC_WARGLAIVE_STACK_ATTACK) == 0 then
        if standaloneSkill then
            if GetUnitAbilityLevel(u, AC_WARGLAIVE_BOOK) == 0 then
                call UnitAddAbility(u, AC_WARGLAIVE_BOOK)
                call UnitMakeAbilityPermanent(u, true, AC_WARGLAIVE_BOOK)
            endif
            call SetPlayerAbilityAvailable(GetOwningPlayer(u), AC_WARGLAIVE_BOOK, false)
        else
            call AC_WarglaiveSyncUnit(u)
        endif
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

function AC_WGL_InitTreeTypes takes nothing returns nothing
    set AC_WGL_TREE_TYPE_COUNT = 0
endfunction

function AC_WGL_IsTreeType takes integer typeId returns boolean
    local integer i = 0
    loop
        exitwhen i >= AC_WGL_TREE_TYPE_COUNT
        if AC_WGL_TREE_TYPES[i] == typeId then
            return true
        endif
        set i = i + 1
    endloop
    return false
endfunction

function AC_WGL_UsesTreeBreaking takes unit u returns boolean
    local integer playerId
    if u == null or GetUnitTypeId(u) == 0 then
        return true
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= bj_MAX_PLAYERS then
        return true
    endif
    return AC_WGL_TREE_BREAKING[playerId]
endfunction

function AC_WGL_EnumFilter takes nothing returns boolean
    return true
endfunction

function AC_WarglaiveBreakTreeCallback takes nothing returns nothing
    local destructable d = GetEnumDestructable()
    local real x
    local real y
    local real dx
    local real dy
    local real lengthSquared
    local real along
    local real nearestX
    local real nearestY
    if d == null or GetDestructableTypeId(d) == 0 then
        set d = null
        return
    endif
    if not AC_WGL_IsTreeType(GetDestructableTypeId(d)) then
        set d = null
        return
    endif
    if GetDestructableLife(d) <= 0.405 or IsDestructableInvulnerable(d) then
        set d = null
        return
    endif
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set dx = AC_WGL_SEG_X2 - AC_WGL_SEG_X1
    set dy = AC_WGL_SEG_Y2 - AC_WGL_SEG_Y1
    set lengthSquared = dx * dx + dy * dy
    if lengthSquared <= 0.001 then
        set along = 0.0
    else
        set along = ((x - AC_WGL_SEG_X1) * dx + (y - AC_WGL_SEG_Y1) * dy) / lengthSquared
        if along < 0.0 then
            set along = 0.0
        elseif along > 1.0 then
            set along = 1.0
        endif
    endif
    set nearestX = AC_WGL_SEG_X1 + dx * along
    set nearestY = AC_WGL_SEG_Y1 + dy * along
    if SquareRoot((x - nearestX) * (x - nearestX) + (y - nearestY) * (y - nearestY)) <= AC_WGL_TREE_CLEAR_RADIUS then
        call KillDestructable(d)
    endif
    set d = null
endfunction

function AC_WarglaiveBreakTreesOnPath takes real x1, real y1, real x2, real y2 returns nothing
    local real minX
    local real maxX
    local real minY
    local real maxY
    if AC_WGL_TREE_TYPE_COUNT <= 0 then
        return
    endif
    set AC_WGL_SEG_X1 = x1
    set AC_WGL_SEG_Y1 = y1
    set AC_WGL_SEG_X2 = x2
    set AC_WGL_SEG_Y2 = y2
    set minX = RMinBJ(x1, x2) - AC_WGL_TREE_CLEAR_RADIUS
    set maxX = RMaxBJ(x1, x2) + AC_WGL_TREE_CLEAR_RADIUS
    set minY = RMinBJ(y1, y2) - AC_WGL_TREE_CLEAR_RADIUS
    set maxY = RMaxBJ(y1, y2) + AC_WGL_TREE_CLEAR_RADIUS
    if AC_WGL_TREE_AREA == null then
        set AC_WGL_TREE_AREA = Rect(minX, minY, maxX, maxY)
    else
        call SetRect(AC_WGL_TREE_AREA, minX, minY, maxX, maxY)
    endif
    if AC_WGL_TREE_FILTER == null then
        set AC_WGL_TREE_FILTER = Filter(function AC_WGL_EnumFilter)
    endif
    call EnumDestructablesInRect(AC_WGL_TREE_AREA, AC_WGL_TREE_FILTER, function AC_WarglaiveBreakTreeCallback)
endfunction

function AC_WGL_PathFloor takes real value returns integer
    local integer result = R2I(value)
    if I2R(result) > value then
        set result = result - 1
    endif
    return result
endfunction

function AC_WGL_PathIndex takes integer gridX, integer gridY returns integer
    return (gridY - AC_WGL_PATH_MIN_Y) * AC_WGL_PATH_WIDTH + (gridX - AC_WGL_PATH_MIN_X)
endfunction

function AC_WGL_TreeBlockCallback takes nothing returns nothing
    local destructable d = GetEnumDestructable()
    local real x
    local real y
    local integer minGridX
    local integer maxGridX
    local integer minGridY
    local integer maxGridY
    local integer gridX
    local integer gridY
    local real cellX
    local real cellY
    local real dx
    local real dy
    if d == null or GetDestructableTypeId(d) == 0 then
        set d = null
        return
    endif
    if not AC_WGL_IsTreeType(GetDestructableTypeId(d)) then
        set d = null
        return
    endif
    if GetDestructableLife(d) <= 0.405 or IsDestructableInvulnerable(d) then
        set d = null
        return
    endif
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set minGridX = AC_WGL_PathFloor((x - AC_WGL_TREE_PATH_RADIUS) / I2R(AC_WGL_PATH_CELL_SIZE))
    set maxGridX = AC_WGL_PathFloor((x + AC_WGL_TREE_PATH_RADIUS) / I2R(AC_WGL_PATH_CELL_SIZE))
    set minGridY = AC_WGL_PathFloor((y - AC_WGL_TREE_PATH_RADIUS) / I2R(AC_WGL_PATH_CELL_SIZE))
    set maxGridY = AC_WGL_PathFloor((y + AC_WGL_TREE_PATH_RADIUS) / I2R(AC_WGL_PATH_CELL_SIZE))
    if minGridX < AC_WGL_PATH_MIN_X then
        set minGridX = AC_WGL_PATH_MIN_X
    endif
    if maxGridX >= AC_WGL_PATH_MIN_X + AC_WGL_PATH_WIDTH then
        set maxGridX = AC_WGL_PATH_MIN_X + AC_WGL_PATH_WIDTH - 1
    endif
    if minGridY < AC_WGL_PATH_MIN_Y then
        set minGridY = AC_WGL_PATH_MIN_Y
    endif
    if maxGridY >= AC_WGL_PATH_MIN_Y + AC_WGL_PATH_HEIGHT then
        set maxGridY = AC_WGL_PATH_MIN_Y + AC_WGL_PATH_HEIGHT - 1
    endif
    set gridY = minGridY
    loop
        exitwhen gridY > maxGridY
        set gridX = minGridX
        loop
            exitwhen gridX > maxGridX
            set cellX = I2R(gridX * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
            set cellY = I2R(gridY * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
            set dx = cellX - x
            set dy = cellY - y
            if dx * dx + dy * dy <= AC_WGL_TREE_PATH_RADIUS * AC_WGL_TREE_PATH_RADIUS then
                set AC_WGL_PATH_BLOCK[AC_WGL_PathIndex(gridX, gridY)] = AC_WGL_BUILD_STAMP
            endif
            set gridX = gridX + 1
        endloop
        set gridY = gridY + 1
    endloop
    set d = null
endfunction

function AC_WGL_LoadTreeBlocks takes integer minX, integer minY, integer width, integer height returns nothing
    local rect area
    if AC_WGL_TREE_TYPE_COUNT <= 0 then
        return
    endif
    if AC_WGL_TREE_FILTER == null then
        set AC_WGL_TREE_FILTER = Filter(function AC_WGL_EnumFilter)
    endif
    set area = Rect(I2R(minX * AC_WGL_PATH_CELL_SIZE), I2R(minY * AC_WGL_PATH_CELL_SIZE), I2R((minX + width) * AC_WGL_PATH_CELL_SIZE), I2R((minY + height) * AC_WGL_PATH_CELL_SIZE))
    call EnumDestructablesInRect(area, AC_WGL_TREE_FILTER, function AC_WGL_TreeBlockCallback)
    call RemoveRect(area)
    set area = null
endfunction

function AC_WarglaiveTreeSegmentBlockCallback takes nothing returns nothing
    local destructable d = GetEnumDestructable()
    local real x
    local real y
    local real dx
    local real dy
    local real lengthSquared
    local real along
    local real nearestX
    local real nearestY
    if AC_WGL_SEGMENT_BLOCKED or d == null or GetDestructableTypeId(d) == 0 then
        set d = null
        return
    endif
    if not AC_WGL_IsTreeType(GetDestructableTypeId(d)) then
        set d = null
        return
    endif
    if GetDestructableLife(d) <= 0.405 or IsDestructableInvulnerable(d) then
        set d = null
        return
    endif
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set dx = AC_WGL_SEG_X2 - AC_WGL_SEG_X1
    set dy = AC_WGL_SEG_Y2 - AC_WGL_SEG_Y1
    set lengthSquared = dx * dx + dy * dy
    if lengthSquared <= 0.001 then
        set along = 0.0
    else
        set along = ((x - AC_WGL_SEG_X1) * dx + (y - AC_WGL_SEG_Y1) * dy) / lengthSquared
        if along < 0.0 then
            set along = 0.0
        elseif along > 1.0 then
            set along = 1.0
        endif
    endif
    set nearestX = AC_WGL_SEG_X1 + dx * along
    set nearestY = AC_WGL_SEG_Y1 + dy * along
    if SquareRoot((x - nearestX) * (x - nearestX) + (y - nearestY) * (y - nearestY)) <= AC_WGL_TREE_PATH_RADIUS then
        set AC_WGL_SEGMENT_BLOCKED = true
    endif
    set d = null
endfunction

function AC_WarglaiveTreeSegmentBlocked takes real x1, real y1, real x2, real y2 returns boolean
    local real minX
    local real maxX
    local real minY
    local real maxY
    if AC_WGL_TREE_TYPE_COUNT <= 0 then
        return false
    endif
    set AC_WGL_SEG_X1 = x1
    set AC_WGL_SEG_Y1 = y1
    set AC_WGL_SEG_X2 = x2
    set AC_WGL_SEG_Y2 = y2
    set AC_WGL_SEGMENT_BLOCKED = false
    set minX = RMinBJ(x1, x2) - AC_WGL_TREE_PATH_RADIUS
    set maxX = RMaxBJ(x1, x2) + AC_WGL_TREE_PATH_RADIUS
    set minY = RMinBJ(y1, y2) - AC_WGL_TREE_PATH_RADIUS
    set maxY = RMaxBJ(y1, y2) + AC_WGL_TREE_PATH_RADIUS
    if AC_WGL_TREE_AREA == null then
        set AC_WGL_TREE_AREA = Rect(minX, minY, maxX, maxY)
    else
        call SetRect(AC_WGL_TREE_AREA, minX, minY, maxX, maxY)
    endif
    if AC_WGL_TREE_FILTER == null then
        set AC_WGL_TREE_FILTER = Filter(function AC_WGL_EnumFilter)
    endif
    call EnumDestructablesInRect(AC_WGL_TREE_AREA, AC_WGL_TREE_FILTER, function AC_WarglaiveTreeSegmentBlockCallback)
    return AC_WGL_SEGMENT_BLOCKED
endfunction

function AC_WGL_InitBuildingTypes takes nothing returns nothing
    set AC_WGL_BUILDING_TYPE_COUNT = 0
endfunction

function AC_WGL_BuildingSize takes integer typeId returns integer
    local integer i = 0
    loop
        exitwhen i >= AC_WGL_BUILDING_TYPE_COUNT
        if AC_WGL_BUILDING_TYPES[i] == typeId then
            return AC_WGL_BUILDING_WIDTHS[i] * 100 + AC_WGL_BUILDING_HEIGHTS[i]
        endif
        set i = i + 1
    endloop
    return 404
endfunction

function AC_WGL_PathAbs takes integer value returns integer
    if value < 0 then
        return -value
    endif
    return value
endfunction

function AC_WGL_PathEnsureCell takes integer index returns nothing
    if AC_WGL_PATH_STAMP_DATA[index] != AC_WGL_PATH_SEARCH_STAMP then
        set AC_WGL_PATH_STAMP_DATA[index] = AC_WGL_PATH_SEARCH_STAMP
        set AC_WGL_PATH_G[index] = 999999
        set AC_WGL_PATH_PARENT[index] = -1
        set AC_WGL_PATH_STATE[index] = 0
        set AC_WGL_PATH_PASSABLE[index] = -1
    endif
endfunction

function AC_WGL_TerrainPointClear takes real x, real y returns boolean
    return not IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY)
endfunction

function AC_WGL_PathPointClear takes real x, real y returns boolean
    local integer gridX
    local integer gridY
    local integer index
    if not AC_WGL_TerrainPointClear(x, y) then
        return false
    endif
    set gridX = AC_WGL_PathFloor(x / I2R(AC_WGL_PATH_CELL_SIZE))
    set gridY = AC_WGL_PathFloor(y / I2R(AC_WGL_PATH_CELL_SIZE))
    if gridX < AC_WGL_PATH_MIN_X or gridX >= AC_WGL_PATH_MIN_X + AC_WGL_PATH_WIDTH then
        return false
    endif
    if gridY < AC_WGL_PATH_MIN_Y or gridY >= AC_WGL_PATH_MIN_Y + AC_WGL_PATH_HEIGHT then
        return false
    endif
    set index = AC_WGL_PathIndex(gridX, gridY)
    return AC_WGL_PATH_BLOCK[index] != AC_WGL_BUILD_STAMP
endfunction

function AC_WGL_PlanSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real distance = SquareRoot(dx * dx + dy * dy)
    local integer steps
    local integer i = 1
    local real ratio
    if distance <= 0.5 then
        return AC_WGL_PathPointClear(x1, y1)
    endif
    if not AC_WGL_PathPointClear(x2, y2) then
        return false
    endif
    set steps = R2I(distance / 24.0) + 1
    loop
        exitwhen i > steps
        set ratio = I2R(i) / I2R(steps)
        if not AC_WGL_PathPointClear(x1 + dx * ratio, y1 + dy * ratio) then
            return false
        endif
        set i = i + 1
    endloop
    return true
endfunction

function AC_WGL_LoadBuildingBlocks takes integer minX, integer minY, integer width, integer height returns nothing
    local integer i
    local unit u
    local group candidates
    local rect area
    local integer typeId
    local integer packed
    local integer buildingWidth
    local integer buildingHeight
    local real centerX
    local real centerY
    local real halfWidth
    local real halfHeight
    local integer minGridX
    local integer maxGridX
    local integer minGridY
    local integer maxGridY
    set AC_WGL_BUILD_STAMP = AC_WGL_BUILD_STAMP + 1
    if AC_WGL_BUILD_STAMP <= 0 then
        set AC_WGL_BUILD_STAMP = 1
    endif
    set candidates = CreateGroup()
    set area = Rect(I2R(minX * AC_WGL_PATH_CELL_SIZE), I2R(minY * AC_WGL_PATH_CELL_SIZE), I2R((minX + width) * AC_WGL_PATH_CELL_SIZE), I2R((minY + height) * AC_WGL_PATH_CELL_SIZE))
    call GroupEnumUnitsInRect(candidates, area, null)
    loop
        set u = FirstOfGroup(candidates)
        exitwhen u == null
        call GroupRemoveUnit(candidates, u)
        if GetUnitTypeId(u) != 0 and IsUnitType(u, UNIT_TYPE_STRUCTURE) and GetWidgetLife(u) > 0.405 and not IsUnitHidden(u) then
            set typeId = GetUnitTypeId(u)
            set packed = AC_WGL_BuildingSize(typeId)
            set buildingWidth = packed / 100
            set buildingHeight = packed - buildingWidth * 100
            set centerX = GetUnitX(u)
            set centerY = GetUnitY(u)
            set halfWidth = I2R(buildingWidth) * 16.0
            set halfHeight = I2R(buildingHeight) * 16.0
            set minGridX = AC_WGL_PathFloor((centerX - halfWidth) / I2R(AC_WGL_PATH_CELL_SIZE))
            set maxGridX = AC_WGL_PathFloor((centerX + halfWidth) / I2R(AC_WGL_PATH_CELL_SIZE))
            set minGridY = AC_WGL_PathFloor((centerY - halfHeight) / I2R(AC_WGL_PATH_CELL_SIZE))
            set maxGridY = AC_WGL_PathFloor((centerY + halfHeight) / I2R(AC_WGL_PATH_CELL_SIZE))
            if minGridX < minX then
                set minGridX = minX
            endif
            if maxGridX >= minX + width then
                set maxGridX = minX + width - 1
            endif
            if minGridY < minY then
                set minGridY = minY
            endif
            if maxGridY >= minY + height then
                set maxGridY = minY + height - 1
            endif
            loop
                exitwhen minGridY > maxGridY
                set i = minGridX
                loop
                    exitwhen i > maxGridX
                    set AC_WGL_PATH_BLOCK[AC_WGL_PathIndex(i, minGridY)] = AC_WGL_BUILD_STAMP
                    set i = i + 1
                endloop
                set minGridY = minGridY + 1
            endloop
        endif
    endloop
    call DestroyGroup(candidates)
    call RemoveRect(area)
    set candidates = null
    set area = null
    set u = null
endfunction

function AC_WGL_InitPathDirections takes nothing returns nothing
    set AC_WGL_PATH_DIR_X[0] = 1
    set AC_WGL_PATH_DIR_Y[0] = 0
    set AC_WGL_PATH_DIR_COST[0] = 10
    set AC_WGL_PATH_DIR_X[1] = 1
    set AC_WGL_PATH_DIR_Y[1] = 1
    set AC_WGL_PATH_DIR_COST[1] = 14
    set AC_WGL_PATH_DIR_X[2] = 0
    set AC_WGL_PATH_DIR_Y[2] = 1
    set AC_WGL_PATH_DIR_COST[2] = 10
    set AC_WGL_PATH_DIR_X[3] = -1
    set AC_WGL_PATH_DIR_Y[3] = 1
    set AC_WGL_PATH_DIR_COST[3] = 14
    set AC_WGL_PATH_DIR_X[4] = -1
    set AC_WGL_PATH_DIR_Y[4] = 0
    set AC_WGL_PATH_DIR_COST[4] = 10
    set AC_WGL_PATH_DIR_X[5] = -1
    set AC_WGL_PATH_DIR_Y[5] = -1
    set AC_WGL_PATH_DIR_COST[5] = 14
    set AC_WGL_PATH_DIR_X[6] = 0
    set AC_WGL_PATH_DIR_Y[6] = -1
    set AC_WGL_PATH_DIR_COST[6] = 10
    set AC_WGL_PATH_DIR_X[7] = 1
    set AC_WGL_PATH_DIR_Y[7] = -1
    set AC_WGL_PATH_DIR_COST[7] = 14
endfunction

function AC_WGL_PathHeuristic takes integer gridX, integer gridY returns integer
    local integer dx = AC_WGL_PathAbs(AC_WGL_PATH_GOAL_X - gridX)
    local integer dy = AC_WGL_PathAbs(AC_WGL_PATH_GOAL_Y - gridY)
    if dx < dy then
        return 14 * dx + 10 * (dy - dx)
    endif
    return 14 * dy + 10 * (dx - dy)
endfunction

function AC_WGL_PathHeapPush takes integer nodeId, integer score returns nothing
    local integer index
    local integer parent
    if AC_WGL_PATH_HEAP_SIZE >= AC_WGL_PATH_HEAP_CAP then
        return
    endif
    set AC_WGL_PATH_HEAP_SIZE = AC_WGL_PATH_HEAP_SIZE + 1
    set index = AC_WGL_PATH_HEAP_SIZE
    loop
        exitwhen index <= 1
        set parent = index / 2
        exitwhen AC_WGL_PATH_HEAP_F[parent] <= score
        set AC_WGL_PATH_HEAP_NODE[index] = AC_WGL_PATH_HEAP_NODE[parent]
        set AC_WGL_PATH_HEAP_F[index] = AC_WGL_PATH_HEAP_F[parent]
        set index = parent
    endloop
    set AC_WGL_PATH_HEAP_NODE[index] = nodeId
    set AC_WGL_PATH_HEAP_F[index] = score
endfunction

function AC_WGL_PathHeapPop takes nothing returns integer
    local integer result = AC_WGL_PATH_HEAP_NODE[1]
    local integer lastNode = AC_WGL_PATH_HEAP_NODE[AC_WGL_PATH_HEAP_SIZE]
    local integer lastScore = AC_WGL_PATH_HEAP_F[AC_WGL_PATH_HEAP_SIZE]
    local integer index = 1
    local integer child
    set AC_WGL_PATH_HEAP_SIZE = AC_WGL_PATH_HEAP_SIZE - 1
    if AC_WGL_PATH_HEAP_SIZE <= 0 then
        return result
    endif
    loop
        set child = index * 2
        exitwhen child > AC_WGL_PATH_HEAP_SIZE
        if child + 1 <= AC_WGL_PATH_HEAP_SIZE and AC_WGL_PATH_HEAP_F[child + 1] < AC_WGL_PATH_HEAP_F[child] then
            set child = child + 1
        endif
        exitwhen AC_WGL_PATH_HEAP_F[child] >= lastScore
        set AC_WGL_PATH_HEAP_NODE[index] = AC_WGL_PATH_HEAP_NODE[child]
        set AC_WGL_PATH_HEAP_F[index] = AC_WGL_PATH_HEAP_F[child]
        set index = child
    endloop
    set AC_WGL_PATH_HEAP_NODE[index] = lastNode
    set AC_WGL_PATH_HEAP_F[index] = lastScore
    return result
endfunction

function AC_WGL_PathCellPassable takes integer gridX, integer gridY returns boolean
    local integer index
    local real worldX
    local real worldY
    if gridX < AC_WGL_PATH_MIN_X or gridX >= AC_WGL_PATH_MIN_X + AC_WGL_PATH_WIDTH then
        return false
    endif
    if gridY < AC_WGL_PATH_MIN_Y or gridY >= AC_WGL_PATH_MIN_Y + AC_WGL_PATH_HEIGHT then
        return false
    endif
    set index = AC_WGL_PathIndex(gridX, gridY)
    call AC_WGL_PathEnsureCell(index)
    if AC_WGL_PATH_PASSABLE[index] >= 0 then
        return AC_WGL_PATH_PASSABLE[index] == 1
    endif
    set worldX = I2R(gridX * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
    set worldY = I2R(gridY * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
    if AC_WGL_PathPointClear(worldX, worldY) then
        set AC_WGL_PATH_PASSABLE[index] = 1
        return true
    endif
    set AC_WGL_PATH_PASSABLE[index] = 0
    return false
endfunction

function AC_WGL_FindPathStart takes integer startGridX, integer startGridY returns integer
    local integer radius = 0
    local integer x
    local integer y
    if AC_WGL_PathCellPassable(startGridX, startGridY) then
        return AC_WGL_PathIndex(startGridX, startGridY)
    endif
    set radius = 1
    loop
        exitwhen radius > 4
        set x = startGridX - radius
        loop
            exitwhen x > startGridX + radius
            set y = startGridY - radius
            loop
                exitwhen y > startGridY + radius
                if AC_WGL_PathAbs(x - startGridX) == radius or AC_WGL_PathAbs(y - startGridY) == radius then
                    if AC_WGL_PathCellPassable(x, y) then
                        return AC_WGL_PathIndex(x, y)
                    endif
                endif
                set y = y + 1
            endloop
            set x = x + 1
        endloop
        set radius = radius + 1
    endloop
    return -1
endfunction

function AC_WGL_FindPathGoal takes integer goalGridX, integer goalGridY, real targetX, real targetY returns integer
    local integer radius = 0
    local integer x
    local integer y
    local integer bestNode = -1
    local integer targetLayer = GetTerrainCliffLevel(targetX, targetY)
    local real worldX
    local real worldY
    local real distanceSq
    local real bestDistanceSq = 999999999.0
    loop
        exitwhen radius > 16
        set x = goalGridX - radius
        loop
            exitwhen x > goalGridX + radius
            set y = goalGridY - radius
            loop
                exitwhen y > goalGridY + radius
                if AC_WGL_PathAbs(x - goalGridX) == radius or AC_WGL_PathAbs(y - goalGridY) == radius then
                    if AC_WGL_PathCellPassable(x, y) then
                        set worldX = I2R(x * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
                        set worldY = I2R(y * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
                        if GetTerrainCliffLevel(worldX, worldY) == targetLayer then
                            set distanceSq = (worldX - targetX) * (worldX - targetX) + (worldY - targetY) * (worldY - targetY)
                            if distanceSq < bestDistanceSq then
                                set bestDistanceSq = distanceSq
                                set bestNode = AC_WGL_PathIndex(x, y)
                            endif
                        endif
                    endif
                endif
                set y = y + 1
            endloop
            set x = x + 1
        endloop
        set radius = radius + 1
    endloop
    return bestNode
endfunction

function AC_WGL_PathDebugBool takes boolean value returns string
    if value then
        return "1"
    endif
    return "0"
endfunction

function AC_WGL_WritePathLog takes real startX, real startY, real targetX, real targetY, real budget, boolean breakTrees, integer waypointCount returns nothing
    local string line
    set line = "start=" + R2S(startX) + "," + R2S(startY) + " click=" + R2S(targetX) + "," + R2S(targetY) + " goal=" + R2S(AC_WGL_DEBUG_GOAL_X) + "," + R2S(AC_WGL_DEBUG_GOAL_Y) + " budget=" + R2S(budget) + " trees=" + AC_WGL_PathDebugBool(breakTrees) + " waypoints=" + I2S(waypointCount) + " reason=" + I2S(AC_WGL_DEBUG_REASON) + " explored=" + I2S(AC_WGL_DEBUG_EXPLORED) + " nodes=" + I2S(AC_WGL_PATH_MAX_NODES) + " cells=" + I2S(AC_WGL_DEBUG_CELLS)
    call PreloadGenClear()
    call PreloadGenStart()
    call Preload(line)
    call PreloadGenEnd("ALAS-ClassicWarglaiveLog.txt")
endfunction

function AC_WGL_PlanChargePathWorker takes real startX, real startY, real targetX, real targetY, real directionX, real directionY, real budget, boolean breakTrees returns integer
    local real mapMinX = GetRectMinX(bj_mapInitialPlayableArea) + 32.0
    local real mapMaxX = GetRectMaxX(bj_mapInitialPlayableArea) - 32.0
    local real mapMinY = GetRectMinY(bj_mapInitialPlayableArea) + 32.0
    local real mapMaxY = GetRectMaxY(bj_mapInitialPlayableArea) - 32.0
    local real goalX = targetX
    local real goalY = targetY
    local real clickDistance = SquareRoot((targetX - startX) * (targetX - startX) + (targetY - startY) * (targetY - startY))
    local real goalDistance
    local integer startGridX
    local integer startGridY
    local integer goalGridX
    local integer goalGridY
    local integer minX
    local integer maxX
    local integer minY
    local integer maxY
    local integer startNode
    local integer goalNode
    local integer current
    local integer currentX
    local integer currentY
    local integer nextX
    local integer nextY
    local integer nextIndex
    local integer direction
    local integer explored = 0
    local integer maxCost
    local integer bestNode = -1
    local integer score
    local integer count
    local integer index
    local integer candidate
    local integer farthest
    local integer waypointCount
    local integer swapX
    local integer swapY
    local real worldX
    local real worldY
    local real centerX
    local real centerY
    local real forward
    local real lateral
    local real anchorX
    local real anchorY
    local boolean passEast
    local boolean passWest
    local boolean passNorth
    local boolean passSouth
    local boolean neighborPassable
    local boolean cornerBlocked
    local boolean found
    set AC_WGL_DEBUG_REASON = 0
    set AC_WGL_DEBUG_EXPLORED = 0
    set AC_WGL_DEBUG_CELLS = 0
    set AC_WGL_DEBUG_GOAL_X = targetX
    set AC_WGL_DEBUG_GOAL_Y = targetY
    if budget <= 0.5 then
        set AC_WGL_DEBUG_REASON = 1
        return 0
    endif
    if clickDistance > budget then
        set goalX = startX + directionX * budget
        set goalY = startY + directionY * budget
    endif
    set goalX = RMaxBJ(mapMinX, RMinBJ(mapMaxX, goalX))
    set goalY = RMaxBJ(mapMinY, RMinBJ(mapMaxY, goalY))
    set goalDistance = SquareRoot((goalX - startX) * (goalX - startX) + (goalY - startY) * (goalY - startY))
    set AC_WGL_DEBUG_GOAL_X = goalX
    set AC_WGL_DEBUG_GOAL_Y = goalY
    if goalDistance <= 0.5 then
        set AC_WGL_DEBUG_REASON = 2
        return 0
    endif
    set startGridX = AC_WGL_PathFloor(startX / I2R(AC_WGL_PATH_CELL_SIZE))
    set startGridY = AC_WGL_PathFloor(startY / I2R(AC_WGL_PATH_CELL_SIZE))
    set goalGridX = AC_WGL_PathFloor(goalX / I2R(AC_WGL_PATH_CELL_SIZE))
    set goalGridY = AC_WGL_PathFloor(goalY / I2R(AC_WGL_PATH_CELL_SIZE))
    if startGridX < goalGridX then
        set minX = startGridX - AC_WGL_PATH_BOUND_MARGIN
        set maxX = goalGridX + AC_WGL_PATH_BOUND_MARGIN
    else
        set minX = goalGridX - AC_WGL_PATH_BOUND_MARGIN
        set maxX = startGridX + AC_WGL_PATH_BOUND_MARGIN
    endif
    if startGridY < goalGridY then
        set minY = startGridY - AC_WGL_PATH_BOUND_MARGIN
        set maxY = goalGridY + AC_WGL_PATH_BOUND_MARGIN
    else
        set minY = goalGridY - AC_WGL_PATH_BOUND_MARGIN
        set maxY = startGridY + AC_WGL_PATH_BOUND_MARGIN
    endif
    set AC_WGL_PATH_MIN_X = minX
    set AC_WGL_PATH_MIN_Y = minY
    set AC_WGL_PATH_WIDTH = maxX - minX + 1
    set AC_WGL_PATH_HEIGHT = maxY - minY + 1
    set AC_WGL_DEBUG_CELLS = AC_WGL_PATH_WIDTH * AC_WGL_PATH_HEIGHT
    if AC_WGL_PATH_WIDTH * AC_WGL_PATH_HEIGHT > AC_WGL_PATH_MAX_CELLS then
        set AC_WGL_DEBUG_REASON = 3
        return 0
    endif
    set AC_WGL_PATH_SEARCH_STAMP = AC_WGL_PATH_SEARCH_STAMP + 1
    if AC_WGL_PATH_SEARCH_STAMP <= 0 then
        set AC_WGL_PATH_SEARCH_STAMP = 1
    endif
    call AC_WGL_LoadBuildingBlocks(minX, minY, AC_WGL_PATH_WIDTH, AC_WGL_PATH_HEIGHT)
    if not breakTrees then
        call AC_WGL_LoadTreeBlocks(minX, minY, AC_WGL_PATH_WIDTH, AC_WGL_PATH_HEIGHT)
    endif
    if AC_WGL_PlanSegmentClear(startX, startY, goalX, goalY) then
        set AC_WGL_PATH_WP_X[0] = startX
        set AC_WGL_PATH_WP_Y[0] = startY
        set AC_WGL_PATH_WP_X[1] = goalX
        set AC_WGL_PATH_WP_Y[1] = goalY
        return 2
    endif
    call AC_WGL_InitPathDirections()
    set AC_WGL_PATH_GOAL_X = AC_WGL_PathFloor(goalX / I2R(AC_WGL_PATH_CELL_SIZE))
    set AC_WGL_PATH_GOAL_Y = AC_WGL_PathFloor(goalY / I2R(AC_WGL_PATH_CELL_SIZE))
    set startNode = AC_WGL_FindPathStart(startGridX, startGridY)
    if startNode < 0 then
        set AC_WGL_DEBUG_REASON = 4
        return 0
    endif
    set goalNode = AC_WGL_FindPathGoal(AC_WGL_PATH_GOAL_X, AC_WGL_PATH_GOAL_Y, goalX, goalY)
    if goalNode < 0 then
        set AC_WGL_DEBUG_REASON = 5
        return 0
    endif
    set AC_WGL_PATH_GOAL_X = ModuloInteger(goalNode, AC_WGL_PATH_WIDTH) + AC_WGL_PATH_MIN_X
    set AC_WGL_PATH_GOAL_Y = goalNode / AC_WGL_PATH_WIDTH + AC_WGL_PATH_MIN_Y
    call AC_WGL_PathEnsureCell(startNode)
    call AC_WGL_PathEnsureCell(goalNode)
    set AC_WGL_PATH_G[startNode] = 0
    set AC_WGL_PATH_PARENT[startNode] = -1
    set AC_WGL_PATH_STATE[startNode] = 1
    set AC_WGL_PATH_HEAP_SIZE = 0
    call AC_WGL_PathHeapPush(startNode, AC_WGL_PathHeuristic(startGridX, startGridY))
    set maxCost = R2I(budget * 10.0 / I2R(AC_WGL_PATH_CELL_SIZE) + 0.5)
    set found = false
    loop
        exitwhen AC_WGL_PATH_HEAP_SIZE <= 0 or explored >= AC_WGL_PATH_MAX_NODES or found
        set current = AC_WGL_PathHeapPop()
        call AC_WGL_PathEnsureCell(current)
        if AC_WGL_PATH_STATE[current] != 2 then
            set explored = explored + 1
            if ModuloInteger(explored, 160) == 0 then
                call TriggerSleepAction(0.0)
            endif
            if AC_WGL_PATH_G[current] > maxCost then
                exitwhen true
            endif
            set AC_WGL_PATH_STATE[current] = 2
            set currentX = ModuloInteger(current, AC_WGL_PATH_WIDTH) + AC_WGL_PATH_MIN_X
            set currentY = current / AC_WGL_PATH_WIDTH + AC_WGL_PATH_MIN_Y
            set worldX = I2R(currentX * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
            set worldY = I2R(currentY * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
            set forward = (worldX - startX) * directionX + (worldY - startY) * directionY
            set lateral = RAbsBJ((worldX - startX) * directionY - (worldY - startY) * directionX)
            if current == goalNode then
                set bestNode = current
                set found = true
            endif
            if not found then
                set passEast = AC_WGL_PathCellPassable(currentX + 1, currentY)
                set passWest = AC_WGL_PathCellPassable(currentX - 1, currentY)
                set passNorth = AC_WGL_PathCellPassable(currentX, currentY + 1)
                set passSouth = AC_WGL_PathCellPassable(currentX, currentY - 1)
                set direction = 0
                loop
                    exitwhen direction >= 8
                    set nextX = currentX + AC_WGL_PATH_DIR_X[direction]
                    set nextY = currentY + AC_WGL_PATH_DIR_Y[direction]
                    if direction == 0 then
                        set neighborPassable = passEast
                    elseif direction == 2 then
                        set neighborPassable = passNorth
                    elseif direction == 4 then
                        set neighborPassable = passWest
                    elseif direction == 6 then
                        set neighborPassable = passSouth
                    else
                        set neighborPassable = AC_WGL_PathCellPassable(nextX, nextY)
                    endif
                    if neighborPassable then
                        set cornerBlocked = false
                        if AC_WGL_PATH_DIR_COST[direction] == 14 then
                            if direction == 1 then
                                set cornerBlocked = not passEast or not passNorth
                            elseif direction == 3 then
                                set cornerBlocked = not passWest or not passNorth
                            elseif direction == 5 then
                                set cornerBlocked = not passWest or not passSouth
                            else
                                set cornerBlocked = not passEast or not passSouth
                            endif
                        endif
                        if not cornerBlocked then
                            set nextIndex = AC_WGL_PathIndex(nextX, nextY)
                            call AC_WGL_PathEnsureCell(nextIndex)
                            set score = AC_WGL_PATH_G[current] + AC_WGL_PATH_DIR_COST[direction]
                            if score <= maxCost and AC_WGL_PATH_STATE[nextIndex] != 2 and score < AC_WGL_PATH_G[nextIndex] then
                                set AC_WGL_PATH_G[nextIndex] = score
                                set AC_WGL_PATH_PARENT[nextIndex] = current
                                set AC_WGL_PATH_STATE[nextIndex] = 1
                                call AC_WGL_PathHeapPush(nextIndex, score + AC_WGL_PathHeuristic(nextX, nextY))
                            endif
                        endif
                    endif
                    set direction = direction + 1
                endloop
            endif
        endif
    endloop
    set AC_WGL_DEBUG_EXPLORED = explored
    if bestNode < 0 or bestNode != goalNode then
        set AC_WGL_DEBUG_REASON = 6
        return 0
    endif
    set count = 0
    set current = bestNode
    loop
        exitwhen current < 0 or count >= 512
        set AC_WGL_PATH_RESULT_X[count] = ModuloInteger(current, AC_WGL_PATH_WIDTH) + AC_WGL_PATH_MIN_X
        set AC_WGL_PATH_RESULT_Y[count] = current / AC_WGL_PATH_WIDTH + AC_WGL_PATH_MIN_Y
        set current = AC_WGL_PATH_PARENT[current]
        set count = count + 1
    endloop
    if count <= 0 then
        return 0
    endif
    set index = 0
    set current = count - 1
    loop
        exitwhen index >= current
        set swapX = AC_WGL_PATH_RESULT_X[index]
        set swapY = AC_WGL_PATH_RESULT_Y[index]
        set AC_WGL_PATH_RESULT_X[index] = AC_WGL_PATH_RESULT_X[current]
        set AC_WGL_PATH_RESULT_Y[index] = AC_WGL_PATH_RESULT_Y[current]
        set AC_WGL_PATH_RESULT_X[current] = swapX
        set AC_WGL_PATH_RESULT_Y[current] = swapY
        set index = index + 1
        set current = current - 1
    endloop
    set AC_WGL_PATH_WP_X[0] = startX
    set AC_WGL_PATH_WP_Y[0] = startY
    set waypointCount = 1
    set index = 0
    set anchorX = startX
    set anchorY = startY
    loop
        exitwhen index >= count or waypointCount >= 256
        set farthest = -1
        set candidate = index
        loop
            exitwhen candidate >= count or candidate > index + 48
            set centerX = I2R(AC_WGL_PATH_RESULT_X[candidate] * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
            set centerY = I2R(AC_WGL_PATH_RESULT_Y[candidate] * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
            if AC_WGL_PlanSegmentClear(anchorX, anchorY, centerX, centerY) then
                set farthest = candidate
            endif
            set candidate = candidate + 1
        endloop
        if farthest < 0 then
            set AC_WGL_DEBUG_REASON = 7
            return 0
        endif
        set centerX = I2R(AC_WGL_PATH_RESULT_X[farthest] * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
        set centerY = I2R(AC_WGL_PATH_RESULT_Y[farthest] * AC_WGL_PATH_CELL_SIZE) + I2R(AC_WGL_PATH_CELL_SIZE) * 0.5
        set AC_WGL_PATH_WP_X[waypointCount] = centerX
        set AC_WGL_PATH_WP_Y[waypointCount] = centerY
        set waypointCount = waypointCount + 1
        set anchorX = centerX
        set anchorY = centerY
        set index = farthest + 1
    endloop
    if RAbsBJ(goalX - anchorX) > 1.0 or RAbsBJ(goalY - anchorY) > 1.0 then
        if AC_WGL_PlanSegmentClear(anchorX, anchorY, goalX, goalY) then
            set AC_WGL_PATH_WP_X[waypointCount] = goalX
            set AC_WGL_PATH_WP_Y[waypointCount] = goalY
            set waypointCount = waypointCount + 1
        endif
    endif
    return waypointCount
endfunction

function AC_WGL_PlanChargePath takes real startX, real startY, real targetX, real targetY, real directionX, real directionY, real budget, boolean breakTrees returns integer
    local integer waitCount = 0
    local integer waypointCount
    loop
        exitwhen not AC_WGL_PLAN_BUSY or waitCount >= 20
        call TriggerSleepAction(0.05)
        set waitCount = waitCount + 1
    endloop
    if AC_WGL_PLAN_BUSY then
        set AC_WGL_DEBUG_REASON = 8
        call AC_WGL_WritePathLog(startX, startY, targetX, targetY, budget, breakTrees, 0)
        return 0
    endif
    set AC_WGL_PLAN_BUSY = true
    set waypointCount = AC_WGL_PlanChargePathWorker(startX, startY, targetX, targetY, directionX, directionY, budget, breakTrees)
    set AC_WGL_PLAN_BUSY = false
    call AC_WGL_WritePathLog(startX, startY, targetX, targetY, budget, breakTrees, waypointCount)
    return waypointCount
endfunction

function AC_WGL_StoreChargePath takes integer timerId, integer waypointCount, real budget returns boolean
    local integer inputIndex = 1
    local integer outputIndex = 1
    local real lastX = AC_WGL_PATH_WP_X[0]
    local real lastY = AC_WGL_PATH_WP_Y[0]
    local real nextX
    local real nextY
    local real dx
    local real dy
    local real distance
    local real ratio
    local real remaining = budget
    local real pathLength = 0.0
    loop
        exitwhen inputIndex >= waypointCount or remaining <= 0.5
        set nextX = AC_WGL_PATH_WP_X[inputIndex]
        set nextY = AC_WGL_PATH_WP_Y[inputIndex]
        set dx = nextX - lastX
        set dy = nextY - lastY
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance > 0.5 then
            if distance > remaining then
                return false
            endif
            set lastX = nextX
            set lastY = nextY
            set remaining = remaining - distance
            set pathLength = pathLength + distance
            call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 100 + outputIndex, lastX)
            call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 200 + outputIndex, lastY)
            set outputIndex = outputIndex + 1
        endif
        set inputIndex = inputIndex + 1
    endloop
    set outputIndex = outputIndex - 1
    call SaveInteger(AC_WGL_CHARGE_TABLE, timerId, 8, outputIndex)
    call SaveInteger(AC_WGL_CHARGE_TABLE, timerId, 9, 1)
    call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 10, pathLength)
    return outputIndex > 0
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

function AC_WarglaiveStunVictim takes unit caster, unit victim returns nothing
    local unit dummy
    if caster == null or victim == null then
        return
    endif
    if GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    set dummy = CreateUnit(GetOwningPlayer(caster), AC_ASH_THUNDER_DUMMY, GetUnitX(victim), GetUnitY(victim), 0.0)
    if dummy == null then
        return
    endif
    call ShowUnit(dummy, false)
    call UnitAddAbility(dummy, AC_WARGLAIVE_STUN_ABILITY)
    call SetUnitAbilityLevel(dummy, AC_WARGLAIVE_STUN_ABILITY, 1)
    call IssueImmediateOrder(dummy, "stomp")
    call UnitApplyTimedLife(dummy, 'BTLF', 0.50)
    set dummy = null
endfunction

// BEGIN PORTED REFORGED ROUTE TASKS

function AC_RT_InitBuildingFootprints takes nothing returns nothing
    set AC_RT_BUILDING_FOOTPRINT_PATTERN_COUNT = 29
    set AC_RT_BUILDING_BIT_VALUES[0] = 1
    set AC_RT_BUILDING_BIT_VALUES[1] = 2
    set AC_RT_BUILDING_BIT_VALUES[2] = 4
    set AC_RT_BUILDING_BIT_VALUES[3] = 8
    set AC_RT_BUILDING_BIT_VALUES[4] = 16
    set AC_RT_BUILDING_BIT_VALUES[5] = 32
    set AC_RT_BUILDING_BIT_VALUES[6] = 64
    set AC_RT_BUILDING_BIT_VALUES[7] = 128
    set AC_RT_BUILDING_BIT_VALUES[8] = 256
    set AC_RT_BUILDING_BIT_VALUES[9] = 512
    set AC_RT_BUILDING_BIT_VALUES[10] = 1024
    set AC_RT_BUILDING_BIT_VALUES[11] = 2048
    set AC_RT_BUILDING_BIT_VALUES[12] = 4096
    set AC_RT_BUILDING_BIT_VALUES[13] = 8192
    set AC_RT_BUILDING_BIT_VALUES[14] = 16384
    set AC_RT_BUILDING_BIT_VALUES[15] = 32768
    set AC_RT_BUILDING_BIT_VALUES[16] = 65536
    set AC_RT_BUILDING_BIT_VALUES[17] = 131072
    set AC_RT_BUILDING_BIT_VALUES[18] = 262144
    set AC_RT_BUILDING_BIT_VALUES[19] = 524288
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[1] = 10
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[1] = 10
    set AC_RT_BUILDING_FOOTPRINT_ROWS[20] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[21] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[22] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[23] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[24] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[25] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[26] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[27] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[28] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[29] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[2] = 10
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[2] = 10
    set AC_RT_BUILDING_FOOTPRINT_ROWS[40] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[41] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[42] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[43] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[44] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[45] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[46] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[47] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[48] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[49] = 1023
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[3] = 12
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[3] = 12
    set AC_RT_BUILDING_FOOTPRINT_ROWS[60] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[61] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[62] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[63] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[64] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[65] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[66] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[67] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[68] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[69] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[70] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[71] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[4] = 12
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[4] = 12
    set AC_RT_BUILDING_FOOTPRINT_ROWS[80] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[81] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[82] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[83] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[84] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[85] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[86] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[87] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[88] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[89] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[90] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[91] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[5] = 16
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[5] = 16
    set AC_RT_BUILDING_FOOTPRINT_ROWS[100] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[101] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[102] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[103] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[104] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[105] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[106] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[107] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[108] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[109] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[110] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[111] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[112] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[113] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[114] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[115] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[6] = 16
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[6] = 16
    set AC_RT_BUILDING_FOOTPRINT_ROWS[120] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[121] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[122] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[123] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[124] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[125] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[126] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[127] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[128] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[129] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[130] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[131] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[132] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[133] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[134] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[135] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[7] = 2
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[7] = 2
    set AC_RT_BUILDING_FOOTPRINT_ROWS[140] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[141] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[8] = 4
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[8] = 4
    set AC_RT_BUILDING_FOOTPRINT_ROWS[160] = 15
    set AC_RT_BUILDING_FOOTPRINT_ROWS[161] = 15
    set AC_RT_BUILDING_FOOTPRINT_ROWS[162] = 15
    set AC_RT_BUILDING_FOOTPRINT_ROWS[163] = 15
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[9] = 4
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[9] = 4
    set AC_RT_BUILDING_FOOTPRINT_ROWS[180] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[181] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[182] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[183] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[10] = 6
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[10] = 6
    set AC_RT_BUILDING_FOOTPRINT_ROWS[200] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[201] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[202] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[203] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[204] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[205] = 63
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[11] = 6
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[11] = 6
    set AC_RT_BUILDING_FOOTPRINT_ROWS[220] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[221] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[222] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[223] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[224] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[225] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[12] = 8
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[12] = 8
    set AC_RT_BUILDING_FOOTPRINT_ROWS[240] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[241] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[242] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[243] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[244] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[245] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[246] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[247] = 255
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[13] = 8
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[13] = 8
    set AC_RT_BUILDING_FOOTPRINT_ROWS[260] = 60
    set AC_RT_BUILDING_FOOTPRINT_ROWS[261] = 60
    set AC_RT_BUILDING_FOOTPRINT_ROWS[262] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[263] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[264] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[265] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[266] = 60
    set AC_RT_BUILDING_FOOTPRINT_ROWS[267] = 60
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[14] = 8
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[14] = 8
    set AC_RT_BUILDING_FOOTPRINT_ROWS[280] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[281] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[282] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[283] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[284] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[285] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[286] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[287] = 255
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[15] = 8
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[15] = 8
    set AC_RT_BUILDING_FOOTPRINT_ROWS[300] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[301] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[302] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[303] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[304] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[305] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[306] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[307] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[16] = 16
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[16] = 16
    set AC_RT_BUILDING_FOOTPRINT_ROWS[320] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[321] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[322] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[323] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[324] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[325] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[326] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[327] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[328] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[329] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[330] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[331] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[332] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[333] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[334] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[335] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[17] = 10
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[17] = 10
    set AC_RT_BUILDING_FOOTPRINT_ROWS[340] = 240
    set AC_RT_BUILDING_FOOTPRINT_ROWS[341] = 240
    set AC_RT_BUILDING_FOOTPRINT_ROWS[342] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[343] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[344] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[345] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[346] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[347] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[348] = 60
    set AC_RT_BUILDING_FOOTPRINT_ROWS[349] = 60
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[18] = 10
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[18] = 6
    set AC_RT_BUILDING_FOOTPRINT_ROWS[360] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[361] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[362] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[363] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[364] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[365] = 1023
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[19] = 10
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[19] = 10
    set AC_RT_BUILDING_FOOTPRINT_ROWS[380] = 60
    set AC_RT_BUILDING_FOOTPRINT_ROWS[381] = 60
    set AC_RT_BUILDING_FOOTPRINT_ROWS[382] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[383] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[384] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[385] = 1023
    set AC_RT_BUILDING_FOOTPRINT_ROWS[386] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[387] = 1020
    set AC_RT_BUILDING_FOOTPRINT_ROWS[388] = 240
    set AC_RT_BUILDING_FOOTPRINT_ROWS[389] = 240
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[20] = 6
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[20] = 10
    set AC_RT_BUILDING_FOOTPRINT_ROWS[400] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[401] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[402] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[403] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[404] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[405] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[406] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[407] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[408] = 63
    set AC_RT_BUILDING_FOOTPRINT_ROWS[409] = 63
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[21] = 14
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[21] = 16
    set AC_RT_BUILDING_FOOTPRINT_ROWS[420] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[421] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[422] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[423] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[424] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[425] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[426] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[427] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[428] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[429] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[430] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[431] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[432] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[433] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[434] = 255
    set AC_RT_BUILDING_FOOTPRINT_ROWS[435] = 255
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[22] = 20
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[22] = 18
    set AC_RT_BUILDING_FOOTPRINT_ROWS[440] = 3584
    set AC_RT_BUILDING_FOOTPRINT_ROWS[441] = 3584
    set AC_RT_BUILDING_FOOTPRINT_ROWS[442] = 16256
    set AC_RT_BUILDING_FOOTPRINT_ROWS[443] = 16256
    set AC_RT_BUILDING_FOOTPRINT_ROWS[444] = 65504
    set AC_RT_BUILDING_FOOTPRINT_ROWS[445] = 65504
    set AC_RT_BUILDING_FOOTPRINT_ROWS[446] = 262136
    set AC_RT_BUILDING_FOOTPRINT_ROWS[447] = 262136
    set AC_RT_BUILDING_FOOTPRINT_ROWS[448] = 1048574
    set AC_RT_BUILDING_FOOTPRINT_ROWS[449] = 1048574
    set AC_RT_BUILDING_FOOTPRINT_ROWS[450] = 246783
    set AC_RT_BUILDING_FOOTPRINT_ROWS[451] = 246783
    set AC_RT_BUILDING_FOOTPRINT_ROWS[452] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[453] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[454] = 48
    set AC_RT_BUILDING_FOOTPRINT_ROWS[455] = 48
    set AC_RT_BUILDING_FOOTPRINT_ROWS[456] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[457] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[23] = 18
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[23] = 20
    set AC_RT_BUILDING_FOOTPRINT_ROWS[460] = 192
    set AC_RT_BUILDING_FOOTPRINT_ROWS[461] = 960
    set AC_RT_BUILDING_FOOTPRINT_ROWS[462] = 1008
    set AC_RT_BUILDING_FOOTPRINT_ROWS[463] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[464] = 4092
    set AC_RT_BUILDING_FOOTPRINT_ROWS[465] = 16380
    set AC_RT_BUILDING_FOOTPRINT_ROWS[466] = 16368
    set AC_RT_BUILDING_FOOTPRINT_ROWS[467] = 65520
    set AC_RT_BUILDING_FOOTPRINT_ROWS[468] = 65472
    set AC_RT_BUILDING_FOOTPRINT_ROWS[469] = 262080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[470] = 261888
    set AC_RT_BUILDING_FOOTPRINT_ROWS[471] = 261888
    set AC_RT_BUILDING_FOOTPRINT_ROWS[472] = 65280
    set AC_RT_BUILDING_FOOTPRINT_ROWS[473] = 65280
    set AC_RT_BUILDING_FOOTPRINT_ROWS[474] = 16320
    set AC_RT_BUILDING_FOOTPRINT_ROWS[475] = 16320
    set AC_RT_BUILDING_FOOTPRINT_ROWS[476] = 4032
    set AC_RT_BUILDING_FOOTPRINT_ROWS[477] = 4032
    set AC_RT_BUILDING_FOOTPRINT_ROWS[478] = 768
    set AC_RT_BUILDING_FOOTPRINT_ROWS[479] = 768
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[24] = 16
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[24] = 14
    set AC_RT_BUILDING_FOOTPRINT_ROWS[480] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[481] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[482] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[483] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[484] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[485] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[486] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[487] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[488] = 64512
    set AC_RT_BUILDING_FOOTPRINT_ROWS[489] = 64512
    set AC_RT_BUILDING_FOOTPRINT_ROWS[490] = 64512
    set AC_RT_BUILDING_FOOTPRINT_ROWS[491] = 64512
    set AC_RT_BUILDING_FOOTPRINT_ROWS[492] = 64512
    set AC_RT_BUILDING_FOOTPRINT_ROWS[493] = 64512
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[25] = 20
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[25] = 16
    set AC_RT_BUILDING_FOOTPRINT_ROWS[500] = 258048
    set AC_RT_BUILDING_FOOTPRINT_ROWS[501] = 258048
    set AC_RT_BUILDING_FOOTPRINT_ROWS[502] = 1048320
    set AC_RT_BUILDING_FOOTPRINT_ROWS[503] = 1048320
    set AC_RT_BUILDING_FOOTPRINT_ROWS[504] = 1048512
    set AC_RT_BUILDING_FOOTPRINT_ROWS[505] = 1048512
    set AC_RT_BUILDING_FOOTPRINT_ROWS[506] = 262128
    set AC_RT_BUILDING_FOOTPRINT_ROWS[507] = 262128
    set AC_RT_BUILDING_FOOTPRINT_ROWS[508] = 65532
    set AC_RT_BUILDING_FOOTPRINT_ROWS[509] = 65532
    set AC_RT_BUILDING_FOOTPRINT_ROWS[510] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[511] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[512] = 262143
    set AC_RT_BUILDING_FOOTPRINT_ROWS[513] = 262143
    set AC_RT_BUILDING_FOOTPRINT_ROWS[514] = 64572
    set AC_RT_BUILDING_FOOTPRINT_ROWS[515] = 64572
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[26] = 20
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[26] = 16
    set AC_RT_BUILDING_FOOTPRINT_ROWS[520] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[521] = 252
    set AC_RT_BUILDING_FOOTPRINT_ROWS[522] = 4095
    set AC_RT_BUILDING_FOOTPRINT_ROWS[523] = 4095
    set AC_RT_BUILDING_FOOTPRINT_ROWS[524] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[525] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[526] = 65532
    set AC_RT_BUILDING_FOOTPRINT_ROWS[527] = 65532
    set AC_RT_BUILDING_FOOTPRINT_ROWS[528] = 262128
    set AC_RT_BUILDING_FOOTPRINT_ROWS[529] = 262128
    set AC_RT_BUILDING_FOOTPRINT_ROWS[530] = 1048560
    set AC_RT_BUILDING_FOOTPRINT_ROWS[531] = 1048560
    set AC_RT_BUILDING_FOOTPRINT_ROWS[532] = 1048572
    set AC_RT_BUILDING_FOOTPRINT_ROWS[533] = 1048572
    set AC_RT_BUILDING_FOOTPRINT_ROWS[534] = 246768
    set AC_RT_BUILDING_FOOTPRINT_ROWS[535] = 246768
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[27] = 20
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[27] = 16
    set AC_RT_BUILDING_FOOTPRINT_ROWS[540] = 4092
    set AC_RT_BUILDING_FOOTPRINT_ROWS[541] = 4092
    set AC_RT_BUILDING_FOOTPRINT_ROWS[542] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[543] = 16383
    set AC_RT_BUILDING_FOOTPRINT_ROWS[544] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[545] = 65535
    set AC_RT_BUILDING_FOOTPRINT_ROWS[546] = 258108
    set AC_RT_BUILDING_FOOTPRINT_ROWS[547] = 258108
    set AC_RT_BUILDING_FOOTPRINT_ROWS[548] = 258048
    set AC_RT_BUILDING_FOOTPRINT_ROWS[549] = 258048
    set AC_RT_BUILDING_FOOTPRINT_ROWS[550] = 258048
    set AC_RT_BUILDING_FOOTPRINT_ROWS[551] = 258048
    set AC_RT_BUILDING_FOOTPRINT_ROWS[552] = 261120
    set AC_RT_BUILDING_FOOTPRINT_ROWS[553] = 261120
    set AC_RT_BUILDING_FOOTPRINT_ROWS[554] = 63488
    set AC_RT_BUILDING_FOOTPRINT_ROWS[555] = 63488
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[28] = 16
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[28] = 16
    set AC_RT_BUILDING_FOOTPRINT_ROWS[560] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[561] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[562] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[563] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[564] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[565] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[566] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[567] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[568] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[569] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[570] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[571] = 4080
    set AC_RT_BUILDING_FOOTPRINT_ROWS[572] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[573] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[574] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[575] = 0
    set AC_RT_BUILDING_FOOTPRINT_WIDTH[29] = 20
    set AC_RT_BUILDING_FOOTPRINT_HEIGHT[29] = 20
    set AC_RT_BUILDING_FOOTPRINT_ROWS[580] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[581] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[582] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[583] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[584] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[585] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[586] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[587] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[588] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[589] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[590] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[591] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[592] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[593] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[594] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[595] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[596] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[597] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[598] = 0
    set AC_RT_BUILDING_FOOTPRINT_ROWS[599] = 0
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'eaoe', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'eaom', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'eaow', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'eate', 0, 1)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'eden', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'edob', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'edos', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'egol', 0, 5)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'emow', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'eshy', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'etoa', 0, 4)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'etoe', 0, 4)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'etol', 0, 4)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'etrp', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'halt', 0, 1)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'harm', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'haro', 0, 16)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hars', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hatw', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hbar', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hbla', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hcas', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hctw', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hgra', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hgtw', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hhou', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hkee', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hlum', 0, 2)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hshy', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'htow', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hvlt', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'hwtw', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nbfl', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nbse', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nbsm', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nbsw', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nbt1', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nbt2', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nbwd', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncap', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncaw', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb0', 0, 17)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb1', 0, 17)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb2', 0, 17)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb3', 0, 18)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb4', 0, 18)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb5', 0, 18)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb6', 0, 19)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb7', 0, 19)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb8', 0, 19)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncb9', 0, 20)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncba', 0, 20)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncbb', 0, 20)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncbc', 0, 21)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncbd', 0, 22)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncbe', 0, 24)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncbf', 0, 23)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncmw', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncnt', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncop', 0, 9)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncp2', 0, 11)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncp3', 0, 15)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nct1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nct2', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncta', 0, 4)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ncte', 0, 4)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nctl', 0, 4)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndch', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndfl', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndgt', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndh0', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndh1', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndh2', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndh3', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndh4', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndke', 0, 25)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndkw', 0, 26)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndmg', 0, 27)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndrb', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndrg', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndrk', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndro', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndrr', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndru', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndrz', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndt1', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ndt2', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nef0', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nef1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nef2', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nef3', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nef4', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nef5', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nef6', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nef7', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nefm', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'negf', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'negm', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'negt', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'net1', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'net2', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfgo', 0, 12)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfh0', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfh1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfnp', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfoh', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfr1', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfr2', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfrm', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfrt', 0, 13)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nft1', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nft2', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfv0', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfv1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfv2', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfv3', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nfv4', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ngad', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ngme', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ngnh', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ngni', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ngob', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ngol', 0, 5)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ngt2', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ngwr', 0, 19)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nhcn', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nheb', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nhns', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nico', 0, 13)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nitb', 0, 13)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmer', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmg0', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmg1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmgv', 0, 13)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmh0', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmh1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmoo', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr0', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr2', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr3', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr4', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr5', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr6', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr7', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr8', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmr9', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmra', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmrb', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmrc', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmrd', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmre', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmrf', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nmrk', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nnad', 0, 1)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nnfm', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nnsa', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nnsg', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nntg', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nntt', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nnzg', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'npgf', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'npgr', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nshp', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nshr', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ntav', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nten', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nth0', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nth1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ntn2', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ntnt', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ntt1', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ntt2', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ntx2', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nvr0', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nvr1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nvr2', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nwc1', 0, 13)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nwc2', 0, 13)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nwgt', 0, 29)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'nzin', 0, 7)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'oalt', 0, 1)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'obar', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'obea', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ocbw', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ofor', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ofrt', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ogre', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'oshy', 0, 14)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'osld', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ostr', 0, 6)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'otrb', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'otto', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ovln', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'owtw', 0, 8)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'uaod', 0, 1)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ubon', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ugol', 0, 5)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ugrv', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'unp1', 0, 28)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'unp2', 0, 28)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'unpl', 0, 28)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'usap', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'usep', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'ushp', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'uslh', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'utod', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'utom', 0, 3)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'uzg1', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'uzg2', 0, 10)
    call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, 'uzig', 0, 10)
endfunction

function AC_RT_InitDummyTable takes nothing returns nothing
endfunction

function AC_RT_ClockNoop takes nothing returns nothing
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
endfunction

function AC_RT_HasEquippedItem takes unit u, integer itemId returns boolean
    return false
endfunction

function AC_RT_UnitHasItem takes unit u, integer itemId returns boolean
    return AC_HasItem(u, itemId)
endfunction

function AC_RT_HasFullWarglaive takes unit u returns boolean
    return u != null and AC_HasItem(u, AC_WARGLAIVE_ITEM)
endfunction

function AC_RT_HasSealedWarglaive takes unit u returns boolean
    return false
endfunction

function AC_RT_HasAgilityTalent takes unit u returns boolean
    return false
endfunction

function AC_RT_AgilityNode takes unit u, integer abilityId returns boolean
    return false
endfunction

function AC_RT_GetChargeCooldown takes unit caster, integer abilityId, boolean sealedCharge returns real
    return AC_RT_CHARGE_COOLDOWN
endfunction

function AC_RT_ExpireAgilityFinish takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit u = LoadUnitHandle(AC_RT_AGILITY_BUFF_HT, timerId, 0)
    local integer unitId = GetHandleId(u)
    if u != null and GetUnitTypeId(u) != 0 then
        if GetUnitAbilityLevel(u, 'T619') > 0 then
            call UnitMakeAbilityPermanent(u, false, 'T619')
            call UnitRemoveAbility(u, 'T619')
        endif
        call UnitRemoveAbility(u, 'B660')
        if GetUnitAbilityLevel(u, 'T625') > 0 then
            call UnitMakeAbilityPermanent(u, false, 'T625')
            call UnitRemoveAbility(u, 'T625')
        endif
    endif
    if u != null then
        call RemoveSavedHandle(AC_RT_AGILITY_BUFF_HT, unitId, 1)
    endif
    call FlushChildHashtable(AC_RT_AGILITY_BUFF_HT, timerId)
    call DestroyTimer(t)
    set u = null
    set t = null
endfunction

function AC_RT_ApplyAgilityFinish takes unit u returns nothing
    return
endfunction

function AC_RT_DestroyTimedEffect takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer id = GetHandleId(t)
    local effect fx = LoadEffectHandle(AC_RT_FX_HT, id, 0)
    if fx != null then
        call DestroyEffect(fx)
    endif
    call FlushChildHashtable(AC_RT_FX_HT, id)
    call DestroyTimer(t)
    set fx = null
    set t = null
endfunction

function AC_RT_ShowTimedEffect takes string path, real x, real y, real duration returns nothing
    call AC_ShowTimedEffect(path, x, y, duration)
endfunction

function AC_RT_IsChargeTarget takes unit caster, unit target returns boolean
    if target == null or GetUnitTypeId(target) == 0 then
        return false
    endif
    if target == caster or GetWidgetLife(target) <= 0.405 then
        return false
    endif
    if not IsUnitEnemy(target, GetOwningPlayer(caster)) and GetPlayerId(GetOwningPlayer(target)) != PLAYER_NEUTRAL_PASSIVE then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_STRUCTURE) then
        return false
    endif
    return true
endfunction

function AC_RT_IsHuntingTarget takes unit caster, unit target returns boolean
    if not AC_RT_IsChargeTarget(caster, target) then
        return false
    endif
    if GetPlayerId(GetOwningPlayer(target)) == PLAYER_NEUTRAL_PASSIVE then
        return false
    endif
    return true
endfunction

function AC_RT_StunChargeVictim takes unit caster, unit victim, boolean sealedCharge returns nothing
    call AC_WarglaiveStunVictim(caster, victim)
endfunction

function AC_RT_HuntingStunAbility takes unit caster returns integer
    if AC_RT_HasFullWarglaive(caster) then
        if AC_RT_AgilityNode(caster, 'T606') then
            return 'T637'
        endif
        return 'T636'
    endif
    if AC_RT_AgilityNode(caster, 'T606') then
        return 'T635'
    endif
    return 'T634'
endfunction

function AC_RT_HuntingRequiredPursuits takes unit caster returns integer
    if AC_RT_AgilityNode(caster, 'T616') then
        return 3
    endif
    return 1
endfunction

function AC_RT_RefreshHuntingStun takes unit caster, unit victim returns nothing
    local unit dummy
    local integer abilityId
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    if victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    set dummy = CreateUnit(GetOwningPlayer(caster), AC_RT_STUN_DUMMY_TYPE, GetUnitX(victim), GetUnitY(victim), 0.0)
    if dummy == null then
        return
    endif
    set abilityId = AC_RT_HuntingStunAbility(caster)
    call ShowUnit(dummy, false)
    call UnitAddAbility(dummy, abilityId)
    call SetUnitAbilityLevel(dummy, abilityId, 1)
    call IssueImmediateOrder(dummy, "stomp")
    call UnitApplyTimedLife(dummy, 'BTLF', 0.50)
    set dummy = null
endfunction

function AC_RT_RemoveStackAbilities takes unit u returns nothing
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if GetUnitAbilityLevel(u, 'A117') > 0 then
        call UnitMakeAbilityPermanent(u, false, 'A117')
        call UnitRemoveAbility(u, 'A117')
    endif
    if GetUnitAbilityLevel(u, 'A118') > 0 then
        call UnitMakeAbilityPermanent(u, false, 'A118')
        call UnitRemoveAbility(u, 'A118')
    endif
endfunction

function AC_RT_StackTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local integer unitId = LoadInteger(AC_RT_STACK_TIMER_HT, timerId, 0)
    local unit u = LoadUnitHandle(AC_RT_STACK_HT, unitId, 0)
    local real remaining
    if u == null or GetUnitTypeId(u) == 0 or GetWidgetLife(u) <= 0.405 then
        call AC_RT_RemoveStackAbilities(u)
        call FlushChildHashtable(AC_RT_STACK_TIMER_HT, timerId)
        call FlushChildHashtable(AC_RT_STACK_HT, unitId)
        call DestroyTimer(t)
    else
        set remaining = LoadReal(AC_RT_STACK_HT, unitId, 3) - 0.10
        if remaining <= 0.0 then
            call AC_RT_RemoveStackAbilities(u)
            call FlushChildHashtable(AC_RT_STACK_TIMER_HT, timerId)
            call FlushChildHashtable(AC_RT_STACK_HT, unitId)
            call DestroyTimer(t)
        else
            call SaveReal(AC_RT_STACK_HT, unitId, 3, remaining)
        endif
    endif
    set u = null
    set t = null
endfunction

function AC_RT_AddChargeStack takes unit u returns nothing
    call AC_WarglaiveAddStack(u)
endfunction

function AC_RT_IsTreeType takes integer typeId returns boolean
    return AC_WGL_IsTreeType(typeId)
endfunction

function AC_RT_IsTreeDestructable takes destructable d returns boolean
    if d == null or GetDestructableTypeId(d) == 0 then
        return false
    endif
    if not AC_RT_IsTreeType(GetDestructableTypeId(d)) then
        return false
    endif
    return GetDestructableLife(d) > 0.405
endfunction

function AC_RT_PathFloor takes real value returns integer
    local integer result = R2I(value)
    if I2R(result) > value then
        set result = result - 1
    endif
    return result
endfunction

function AC_RT_IsBlockingStructure takes unit structure returns boolean
    if structure == null or GetUnitTypeId(structure) == 0 then
        return false
    endif
    if not IsUnitType(structure, UNIT_TYPE_STRUCTURE) then
        return false
    endif
    if GetWidgetLife(structure) <= 0.405 or IsUnitHidden(structure) then
        return false
    endif
    return true
endfunction

function AC_RT_StructureFilter takes nothing returns boolean
    return AC_RT_IsBlockingStructure(GetFilterUnit())
endfunction

function AC_RT_BuildingFootprintBlocked takes integer pattern, integer column, integer row returns boolean
    local integer rowIndex
    if pattern <= 0 or pattern > AC_RT_BUILDING_FOOTPRINT_PATTERN_COUNT then
        return false
    endif
    if column < 0 or column >= AC_RT_BUILDING_FOOTPRINT_WIDTH[pattern] then
        return false
    endif
    if row < 0 or row >= AC_RT_BUILDING_FOOTPRINT_HEIGHT[pattern] then
        return false
    endif
    set rowIndex = pattern * AC_RT_BUILDING_FOOTPRINT_MAX_HEIGHT + row
    return ModuloInteger(AC_RT_BUILDING_FOOTPRINT_ROWS[rowIndex] / AC_RT_BUILDING_BIT_VALUES[column], 2) != 0
endfunction

function AC_RT_MarkBuildingGridCell takes integer gridX, integer gridY returns nothing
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
endfunction

function AC_RT_MarkBuildingFootprint takes unit structure, integer pattern returns nothing
    local real centerX = GetUnitX(structure)
    local real centerY = GetUnitY(structure)
    local real cellSize = I2R(AC_RT_PATH_CELL_SIZE)
    local integer width
    local integer height
    local integer fallbackSize
    local real halfWidth
    local real halfHeight
    local real extentX
    local real extentY
    local real cosFacing
    local real sinFacing
    local real relativeX
    local real relativeY
    local real localX
    local real localY
    local integer minGridX
    local integer maxGridX
    local integer minGridY
    local integer maxGridY
    local integer gridX
    local integer gridY
    local real worldX
    local real worldY
    local integer column
    local integer row
    if pattern > 0 and pattern <= AC_RT_BUILDING_FOOTPRINT_PATTERN_COUNT then
        set width = AC_RT_BUILDING_FOOTPRINT_WIDTH[pattern]
        set height = AC_RT_BUILDING_FOOTPRINT_HEIGHT[pattern]
    else
        set fallbackSize = R2I((32.0 * 2.0 / cellSize) + 0.999)
        if fallbackSize < 2 then
            set fallbackSize = 2
        endif
        if fallbackSize > AC_RT_BUILDING_FOOTPRINT_MAX_HEIGHT then
            set fallbackSize = AC_RT_BUILDING_FOOTPRINT_MAX_HEIGHT
        endif
        set width = fallbackSize
        set height = fallbackSize
        set pattern = 0
    endif
    if width <= 0 or height <= 0 then
        return
    endif
    set halfWidth = I2R(width) * cellSize * 0.5
    set halfHeight = I2R(height) * cellSize * 0.5
    set cosFacing = Cos(GetUnitFacing(structure) * bj_DEGTORAD)
    set sinFacing = Sin(GetUnitFacing(structure) * bj_DEGTORAD)
    set extentX = RAbsBJ(cosFacing) * halfWidth + RAbsBJ(sinFacing) * halfHeight
    set extentY = RAbsBJ(sinFacing) * halfWidth + RAbsBJ(cosFacing) * halfHeight
    set minGridX = AC_RT_PathFloor((centerX - extentX) / cellSize) - 1
    set maxGridX = AC_RT_PathFloor((centerX + extentX) / cellSize) + 1
    set minGridY = AC_RT_PathFloor((centerY - extentY) / cellSize) - 1
    set maxGridY = AC_RT_PathFloor((centerY + extentY) / cellSize) + 1
    set gridY = minGridY
    loop
        exitwhen gridY > maxGridY
        set gridX = minGridX
        loop
            exitwhen gridX > maxGridX
            set worldX = I2R(gridX * AC_RT_PATH_CELL_SIZE) + cellSize * 0.5
            set worldY = I2R(gridY * AC_RT_PATH_CELL_SIZE) + cellSize * 0.5
            set relativeX = worldX - centerX
            set relativeY = worldY - centerY
            set localX = relativeX * cosFacing + relativeY * sinFacing
            set localY = -relativeX * sinFacing + relativeY * cosFacing
            set column = AC_RT_PathFloor((localX + halfWidth) / cellSize)
            set row = AC_RT_PathFloor((halfHeight - localY) / cellSize)
            if column >= 0 and column < width and row >= 0 and row < height then
                if pattern == 0 or AC_RT_BuildingFootprintBlocked(pattern, column, row) then
                    call AC_RT_MarkBuildingGridCell(gridX, gridY)
                endif
            endif
            set gridX = gridX + 1
        endloop
        set gridY = gridY + 1
    endloop
endfunction

function AC_RT_BuildingBlockCallback takes nothing returns nothing
    local unit structure = GetEnumUnit()
    local integer pattern = LoadInteger(AC_RT_BUILDING_FOOTPRINT_HT, GetUnitTypeId(structure), 0)
    call AC_RT_MarkBuildingFootprint(structure, pattern)
    set structure = null
endfunction

function AC_RT_LoadBuildingBlocks takes real startX, real startY, real travelRadius returns nothing
    local real searchRadius
    local real minWorldX
    local real maxWorldX
    local real minWorldY
    local real maxWorldY
    local integer cellCount
    local group structures
    local boolexpr condition
    local rect area
    set AC_RT_BUILDING_BLOCK_ACTIVE = false
    set AC_RT_BUILDING_GRID_WIDTH = 0
    set AC_RT_BUILDING_GRID_HEIGHT = 0
    if travelRadius <= 0.5 or AC_RT_BUILDING_FOOTPRINT_HT == null then
        return
    endif
    set searchRadius = travelRadius + AC_RT_BUILDING_SCAN_RADIUS
    set minWorldX = startX - searchRadius
    set maxWorldX = startX + searchRadius
    set minWorldY = startY - searchRadius
    set maxWorldY = startY + searchRadius
    set AC_RT_BUILDING_GRID_MIN_X = AC_RT_PathFloor(minWorldX / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_BUILDING_GRID_MIN_Y = AC_RT_PathFloor(minWorldY / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_BUILDING_GRID_WIDTH = AC_RT_PathFloor(maxWorldX / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_BUILDING_GRID_MIN_X + 1
    set AC_RT_BUILDING_GRID_HEIGHT = AC_RT_PathFloor(maxWorldY / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_BUILDING_GRID_MIN_Y + 1
    set cellCount = AC_RT_BUILDING_GRID_WIDTH * AC_RT_BUILDING_GRID_HEIGHT
    if cellCount <= 0 or cellCount > AC_RT_BUILDING_GRID_MAX_CELLS then
        set AC_RT_BUILDING_GRID_WIDTH = 0
        set AC_RT_BUILDING_GRID_HEIGHT = 0
        return
    endif
    set AC_RT_BUILDING_GRID_STAMP = AC_RT_BUILDING_GRID_STAMP + 1
    if AC_RT_BUILDING_GRID_STAMP <= 0 then
        set AC_RT_BUILDING_GRID_STAMP = 1
    endif
    set AC_RT_BUILDING_BLOCK_ACTIVE = true
    set structures = CreateGroup()
    set condition = Filter(function AC_RT_StructureFilter)
    set area = Rect(minWorldX, minWorldY, maxWorldX, maxWorldY)
    call GroupEnumUnitsInRect(structures, area, condition)
    call ForGroup(structures, function AC_RT_BuildingBlockCallback)
    call DestroyBoolExpr(condition)
    call RemoveRect(area)
    call DestroyGroup(structures)
    set structures = null
    set condition = null
    set area = null
endfunction

function AC_RT_BuildingCellBlocked takes integer gridX, integer gridY returns boolean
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
endfunction

function AC_RT_BuildingPointBlocked takes real x, real y returns boolean
    return AC_RT_BuildingCellBlocked(AC_RT_PathFloor(x / I2R(AC_RT_PATH_CELL_SIZE)), AC_RT_PathFloor(y / I2R(AC_RT_PATH_CELL_SIZE)))
endfunction

function AC_RT_UsesPhantom takes unit u returns boolean
    local integer playerId
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= AC_RT_MAX_PLAYERS then
        return true
    endif
    return AC_RT_PHANTOM_ENABLED[playerId]
endfunction

function AC_RT_FadeTick takes nothing returns nothing
    local integer i = 0
    local boolean any = false
    local unit trailUnit
    loop
        exitwhen i >= 32
        set trailUnit = AC_RT_TRAIL_UNITS[i]
        if trailUnit != null then
            set AC_RT_TRAIL_ALPHA[i] = AC_RT_TRAIL_ALPHA[i] - 27
            if AC_RT_TRAIL_ALPHA[i] <= 0 then
                call RemoveUnit(trailUnit)
                set AC_RT_TRAIL_UNITS[i] = null
                set AC_RT_TRAIL_ALPHA[i] = 0
            else
                call SetUnitVertexColor(trailUnit, 255, 255, 255, AC_RT_TRAIL_ALPHA[i])
                set any = true
            endif
        endif
        set i = i + 1
    endloop
    if not any then
        call PauseTimer(AC_RT_FADE_TIMER)
        set AC_RT_FADE_RUNNING = false
    endif
    set trailUnit = null
endfunction

function AC_RT_CreateAfterimage takes unit u, real x, real y returns nothing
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
endfunction

function AC_RT_UsesAlternateAnimations takes unit u returns boolean
    local integer unitType
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    set unitType = GetUnitTypeId(u)
    if HaveSavedInteger(AC_RT_DUMMY_HT, unitType, 1) then
        return LoadInteger(AC_RT_DUMMY_HT, unitType, 1) != 0
    endif
    return false
endfunction

function AC_RT_ChargeAnimationName takes unit u returns string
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
endfunction

function AC_RT_PlayChargeCastAnimation takes unit caster returns nothing
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    call SetUnitTimeScale(caster, 1.0)
    call SetUnitAnimation(caster, AC_RT_ChargeAnimationName(caster))
endfunction

function AC_RT_UpdateChargeFacing takes unit caster, real facingAngle returns nothing
    local real currentFacing
    local real facingDelta
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    set currentFacing = GetUnitFacing(caster) * bj_DEGTORAD
    set facingDelta = Atan2(Sin(facingAngle - currentFacing), Cos(facingAngle - currentFacing))
    if RAbsBJ(facingDelta) <= 0.05 then
        return
    endif
    call SetUnitFacingTimed(caster, facingAngle * bj_RADTODEG, 0.0)
endfunction

function AC_RT_RestoreChargeStandAnimation takes unit caster returns nothing
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    call SetUnitTimeScale(caster, 1.0)
    if GetWidgetLife(caster) <= 0.405 or IsUnitType(caster, UNIT_TYPE_STUNNED) then
        return
    endif
    call SetUnitAnimation(caster, "stand")
endfunction

function AC_RT_HuntingUpdateFacing takes unit caster, real facingAngle returns nothing
    local real currentFacing = GetUnitFacing(caster) * bj_DEGTORAD
    local real facingDelta = Atan2(Sin(facingAngle - currentFacing), Cos(facingAngle - currentFacing))
    if RAbsBJ(facingDelta) <= 0.02 then
        return
    endif
    call SetUnitFacingTimed(caster, facingAngle * bj_RADTODEG, 0.0)
endfunction

function AC_RT_EnumFilter takes nothing returns boolean
    return true
endfunction

function AC_RT_TreeBlockCallback takes nothing returns nothing
    local destructable d = GetEnumDestructable()
    local integer minGridX
    local integer maxGridX
    local integer minGridY
    local integer maxGridY
    local integer gridX
    local integer gridY
    local integer idx
    local integer beamIndex
    local real x
    local real y
    local real clearance
    local real clearanceSquared
    local real cellX
    local real cellY
    local real dx
    local real dy
    set AC_RT_HUNTING_BEAM_TREE_CALLBACKS = AC_RT_HUNTING_BEAM_TREE_CALLBACKS + 1
    if not AC_RT_IsTreeDestructable(d) then
        set d = null
        return
    endif
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set clearance = AC_RT_TREE_LOAD_CLEARANCE
    set clearanceSquared = clearance * clearance
    set minGridX = AC_RT_PathFloor((x - clearance) / I2R(AC_RT_PATH_CELL_SIZE))
    set maxGridX = AC_RT_PathFloor((x + clearance) / I2R(AC_RT_PATH_CELL_SIZE))
    set minGridY = AC_RT_PathFloor((y - clearance) / I2R(AC_RT_PATH_CELL_SIZE))
    set maxGridY = AC_RT_PathFloor((y + clearance) / I2R(AC_RT_PATH_CELL_SIZE))
    if minGridX < AC_RT_TREE_GRID_MIN_X then
        set minGridX = AC_RT_TREE_GRID_MIN_X
    endif
    if maxGridX >= AC_RT_TREE_GRID_MIN_X + AC_RT_TREE_GRID_WIDTH then
        set maxGridX = AC_RT_TREE_GRID_MIN_X + AC_RT_TREE_GRID_WIDTH - 1
    endif
    if minGridY < AC_RT_TREE_GRID_MIN_Y then
        set minGridY = AC_RT_TREE_GRID_MIN_Y
    endif
    if maxGridY >= AC_RT_TREE_GRID_MIN_Y + AC_RT_TREE_GRID_HEIGHT then
        set maxGridY = AC_RT_TREE_GRID_MIN_Y + AC_RT_TREE_GRID_HEIGHT - 1
    endif
    set gridY = minGridY
    loop
        exitwhen gridY > maxGridY
        set gridX = minGridX
        loop
            exitwhen gridX > maxGridX
            set cellX = I2R(gridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
            set cellY = I2R(gridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
            set dx = cellX - x
            set dy = cellY - y
            if dx * dx + dy * dy <= clearanceSquared then
                set idx = (gridY - AC_RT_TREE_GRID_MIN_Y) * AC_RT_TREE_GRID_WIDTH + (gridX - AC_RT_TREE_GRID_MIN_X)
                if AC_RT_TREE_BLOCK_GRID[idx] != AC_RT_TREE_GRID_STAMP then
                    set AC_RT_TREE_BLOCK_GRID[idx] = AC_RT_TREE_GRID_STAMP
                    set AC_RT_TREE_BLOCK_CELLS = AC_RT_TREE_BLOCK_CELLS + 1
                    if AC_RT_HUNTING_BEAM_GRID_ACTIVE and gridX >= AC_RT_HUNTING_BEAM_GRID_MIN_X and gridX < AC_RT_HUNTING_BEAM_GRID_MIN_X + AC_RT_HUNTING_BEAM_GRID_WIDTH and gridY >= AC_RT_HUNTING_BEAM_GRID_MIN_Y and gridY < AC_RT_HUNTING_BEAM_GRID_MIN_Y + AC_RT_HUNTING_BEAM_GRID_HEIGHT then
                        set beamIndex = (gridY - AC_RT_HUNTING_BEAM_GRID_MIN_Y) * AC_RT_HUNTING_BEAM_GRID_WIDTH + (gridX - AC_RT_HUNTING_BEAM_GRID_MIN_X)
                        set AC_RT_HUNTING_BEAM_GRID_PASSABLE[beamIndex] = false
                    endif
                endif
            endif
            set gridX = gridX + 1
        endloop
        set gridY = gridY + 1
    endloop
    set d = null
endfunction

function AC_RT_LoadTreeBlocks takes unit caster, real startX, real startY, real travelRadius returns nothing
    local rect area
    local boolexpr condition
    local real clearance = AC_RT_TREE_PATH_RADIUS
    local real searchRadius
    local real minX
    local real maxX
    local real minY
    local real maxY
    local real cursorX
    local real cursorY
    local real tileMaxX
    local real tileMaxY
    local integer cellCount
    set AC_RT_TREE_BLOCK_CELLS = 0
    set AC_RT_TREE_BLOCK_ACTIVE = false
    if travelRadius <= 0.5 then
        return
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        set clearance = clearance + 32.0
    endif
    set AC_RT_TREE_LOAD_CLEARANCE = clearance
    set searchRadius = travelRadius + clearance
    set minX = startX - searchRadius
    set maxX = startX + searchRadius
    set minY = startY - searchRadius
    set maxY = startY + searchRadius
    set AC_RT_TREE_GRID_MIN_X = AC_RT_PathFloor(minX / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_TREE_GRID_MIN_Y = AC_RT_PathFloor(minY / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_TREE_GRID_WIDTH = AC_RT_PathFloor(maxX / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_TREE_GRID_MIN_X + 1
    set AC_RT_TREE_GRID_HEIGHT = AC_RT_PathFloor(maxY / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_TREE_GRID_MIN_Y + 1
    set cellCount = AC_RT_TREE_GRID_WIDTH * AC_RT_TREE_GRID_HEIGHT
    if cellCount <= 0 or cellCount > AC_RT_TREE_GRID_MAX_CELLS then
        return
    endif
    set AC_RT_TREE_GRID_STAMP = AC_RT_TREE_GRID_STAMP + 1
    if AC_RT_TREE_GRID_STAMP <= 0 then
        set AC_RT_TREE_GRID_STAMP = 1
    endif
    set AC_RT_TREE_BLOCK_ACTIVE = true
    set condition = Filter(function AC_RT_EnumFilter)
    set cursorX = minX
    loop
        exitwhen cursorX >= maxX
        set tileMaxX = RMinBJ(cursorX + AC_RT_TREE_SCAN_TILE, maxX)
        set cursorY = minY
        loop
            exitwhen cursorY >= maxY
            set tileMaxY = RMinBJ(cursorY + AC_RT_TREE_SCAN_TILE, maxY)
            set area = Rect(cursorX, cursorY, tileMaxX, tileMaxY)
            call EnumDestructablesInRect(area, condition, function AC_RT_TreeBlockCallback)
            call RemoveRect(area)
            set cursorY = tileMaxY
        endloop
        set cursorX = tileMaxX
    endloop
    call DestroyBoolExpr(condition)
    set area = null
    set condition = null
endfunction

function AC_RT_TreeCellBlocked takes integer gridX, integer gridY returns boolean
    local integer idx
    if not AC_RT_TREE_BLOCK_ACTIVE then
        return false
    endif
    if gridX < AC_RT_TREE_GRID_MIN_X or gridX >= AC_RT_TREE_GRID_MIN_X + AC_RT_TREE_GRID_WIDTH then
        return false
    endif
    if gridY < AC_RT_TREE_GRID_MIN_Y or gridY >= AC_RT_TREE_GRID_MIN_Y + AC_RT_TREE_GRID_HEIGHT then
        return false
    endif
    set idx = (gridY - AC_RT_TREE_GRID_MIN_Y) * AC_RT_TREE_GRID_WIDTH + (gridX - AC_RT_TREE_GRID_MIN_X)
    return AC_RT_TREE_BLOCK_GRID[idx] == AC_RT_TREE_GRID_STAMP
endfunction

function AC_RT_TreeBlocksPoint takes real x, real y returns boolean
    return AC_RT_TreeCellBlocked(AC_RT_PathFloor(x / I2R(AC_RT_PATH_CELL_SIZE)), AC_RT_PathFloor(y / I2R(AC_RT_PATH_CELL_SIZE)))
endfunction

function AC_RT_TreeSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
    local integer gridX
    local integer gridY
    local integer endGridX
    local integer endGridY
    local integer stepX = 0
    local integer stepY = 0
    local integer maxSteps
    local integer index = 0
    local real dx
    local real dy
    local real cellSize = I2R(AC_RT_PATH_CELL_SIZE)
    local real tMaxX = 1000000.0
    local real tMaxY = 1000000.0
    local real tDeltaX = 1000000.0
    local real tDeltaY = 1000000.0
    if not AC_RT_TREE_BLOCK_ACTIVE then
        return true
    endif
    set gridX = AC_RT_PathFloor(x1 / cellSize)
    set gridY = AC_RT_PathFloor(y1 / cellSize)
    set endGridX = AC_RT_PathFloor(x2 / cellSize)
    set endGridY = AC_RT_PathFloor(y2 / cellSize)
    if AC_RT_TreeCellBlocked(gridX, gridY) or AC_RT_TreeCellBlocked(endGridX, endGridY) then
        return false
    endif
    set dx = x2 - x1
    set dy = y2 - y1
    if dx == 0.0 and dy == 0.0 then
        return true
    endif
    if dx > 0.0 then
        set stepX = 1
        set tMaxX = (I2R((gridX + 1) * AC_RT_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = cellSize / dx
    elseif dx < 0.0 then
        set stepX = -1
        set tMaxX = (I2R(gridX * AC_RT_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = -cellSize / dx
    endif
    if dy > 0.0 then
        set stepY = 1
        set tMaxY = (I2R((gridY + 1) * AC_RT_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = cellSize / dy
    elseif dy < 0.0 then
        set stepY = -1
        set tMaxY = (I2R(gridY * AC_RT_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = -cellSize / dy
    endif
    set maxSteps = endGridX - gridX
    if maxSteps < 0 then
        set maxSteps = -maxSteps
    endif
    set index = endGridY - gridY
    if index < 0 then
        set index = -index
    endif
    set maxSteps = maxSteps + index + 4
    set index = 0
    loop
        exitwhen index >= maxSteps
        if gridX == endGridX and gridY == endGridY then
            return true
        endif
        if tMaxX + 0.0001 < tMaxY then
            set gridX = gridX + stepX
            set tMaxX = tMaxX + tDeltaX
        elseif tMaxY + 0.0001 < tMaxX then
            set gridY = gridY + stepY
            set tMaxY = tMaxY + tDeltaY
        else
            if stepX != 0 and AC_RT_TreeCellBlocked(gridX + stepX, gridY) then
                return false
            endif
            if stepY != 0 and AC_RT_TreeCellBlocked(gridX, gridY + stepY) then
                return false
            endif
            set gridX = gridX + stepX
            set gridY = gridY + stepY
            set tMaxX = tMaxX + tDeltaX
            set tMaxY = tMaxY + tDeltaY
        endif
        if AC_RT_TreeCellBlocked(gridX, gridY) then
            return false
        endif
        set index = index + 1
    endloop
    return true
endfunction

function AC_RT_TreeMoveRatio takes unit caster, real x1, real y1, real x2, real y2 returns real
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real distance = SquareRoot(dx * dx + dy * dy)
    local integer steps
    local integer index = 1
    local real ratio
    if not AC_RT_TREE_BLOCK_ACTIVE then
        return 1.0
    endif
    if distance <= 0.5 then
        if AC_RT_TreeBlocksPoint(x1, y1) then
            return 0.0
        endif
        return 1.0
    endif
    set steps = R2I(distance / 8.0) + 1
    loop
        exitwhen index > steps
        set ratio = I2R(index) / I2R(steps)
        if AC_RT_TreeBlocksPoint(x1 + dx * ratio, y1 + dy * ratio) then
            return I2R(index - 1) / I2R(steps)
        endif
        set index = index + 1
    endloop
    return 1.0
endfunction

function AC_RT_BreakTreeCallback takes nothing returns nothing
    local destructable d = GetEnumDestructable()
    local real x
    local real y
    local real dx
    local real dy
    local real lengthSquared
    local real along
    local real nearestX
    local real nearestY
    if d == null or GetDestructableTypeId(d) == 0 then
        return
    endif
    if not AC_RT_IsTreeDestructable(d) or IsDestructableInvulnerable(d) then
        return
    endif
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set dx = AC_RT_SEG_X2 - AC_RT_SEG_X1
    set dy = AC_RT_SEG_Y2 - AC_RT_SEG_Y1
    set lengthSquared = dx * dx + dy * dy
    if lengthSquared <= 0.001 then
        set along = 0.0
    else
        set along = ((x - AC_RT_SEG_X1) * dx + (y - AC_RT_SEG_Y1) * dy) / lengthSquared
        if along < 0.0 then
            set along = 0.0
        elseif along > 1.0 then
            set along = 1.0
        endif
    endif
    set nearestX = AC_RT_SEG_X1 + dx * along
    set nearestY = AC_RT_SEG_Y1 + dy * along
    if SquareRoot((x - nearestX) * (x - nearestX) + (y - nearestY) * (y - nearestY)) <= AC_RT_TREE_CLEAR_RADIUS then
        call KillDestructable(d)
    endif
    set d = null
endfunction

function AC_RT_BreakTreesOnPath takes real x1, real y1, real x2, real y2 returns nothing
    local real minX
    local real maxX
    local real minY
    local real maxY
    set AC_RT_SEG_X1 = x1
    set AC_RT_SEG_Y1 = y1
    set AC_RT_SEG_X2 = x2
    set AC_RT_SEG_Y2 = y2
    set minX = RMinBJ(x1, x2) - AC_RT_TREE_CLEAR_RADIUS
    set maxX = RMaxBJ(x1, x2) + AC_RT_TREE_CLEAR_RADIUS
    set minY = RMinBJ(y1, y2) - AC_RT_TREE_CLEAR_RADIUS
    set maxY = RMaxBJ(y1, y2) + AC_RT_TREE_CLEAR_RADIUS
    if AC_RT_BREAK_TREE_AREA == null then
        set AC_RT_BREAK_TREE_AREA = Rect(minX, minY, maxX, maxY)
    else
        call SetRect(AC_RT_BREAK_TREE_AREA, minX, minY, maxX, maxY)
    endif
    if AC_RT_BREAK_TREE_FILTER == null then
        set AC_RT_BREAK_TREE_FILTER = Filter(function AC_RT_EnumFilter)
    endif
    call EnumDestructablesInRect(AC_RT_BREAK_TREE_AREA, AC_RT_BREAK_TREE_FILTER, function AC_RT_BreakTreeCallback)
endfunction

function AC_RT_KnockbackTreeCallback takes nothing returns nothing
    local destructable d = GetEnumDestructable()
    local real x
    local real y
    local real dx = AC_RT_SEG_X2 - AC_RT_SEG_X1
    local real dy = AC_RT_SEG_Y2 - AC_RT_SEG_Y1
    local real length = SquareRoot(dx * dx + dy * dy)
    local real directionX
    local real directionY
    local real along
    local real nearestX
    local real nearestY
    local real perpendicularSquared
    local real radiusSquared = AC_RT_KNOCKBACK_TREE_SCAN_RADIUS * AC_RT_KNOCKBACK_TREE_SCAN_RADIUS
    local real halfChord
    local real hitDistance
    if d == null or GetDestructableTypeId(d) == 0 or length <= 0.001 then
        return
    endif
    if not AC_RT_IsTreeDestructable(d) or IsDestructableInvulnerable(d) then
        return
    endif
    set directionX = dx / length
    set directionY = dy / length
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set along = (x - AC_RT_SEG_X1) * directionX + (y - AC_RT_SEG_Y1) * directionY
    if along < -AC_RT_KNOCKBACK_TREE_SCAN_RADIUS or along > length + AC_RT_KNOCKBACK_TREE_SCAN_RADIUS then
        return
    endif
    if along < 0.0 then
        set along = 0.0
    elseif along > length then
        set along = length
    endif
    set nearestX = AC_RT_SEG_X1 + along * directionX
    set nearestY = AC_RT_SEG_Y1 + along * directionY
    set perpendicularSquared = (x - nearestX) * (x - nearestX) + (y - nearestY) * (y - nearestY)
    if perpendicularSquared > radiusSquared then
        return
    endif
    set halfChord = SquareRoot(RMaxBJ(0.0, radiusSquared - perpendicularSquared))
    set hitDistance = RMaxBJ(0.0, along - halfChord)
    if AC_RT_KNOCKBACK_TREE_BEST == null or hitDistance < AC_RT_KNOCKBACK_TREE_BEST_DISTANCE then
        set AC_RT_KNOCKBACK_TREE_BEST = d
        set AC_RT_KNOCKBACK_TREE_BEST_DISTANCE = hitDistance
    endif
    set d = null
endfunction

function AC_RT_FindKnockbackTree takes unit victim, real startX, real startY, real angle, real maxDistance returns destructable
    local real endX = startX + Cos(angle) * maxDistance
    local real endY = startY + Sin(angle) * maxDistance
    local real radius
    local real minX
    local real maxX
    local real minY
    local real maxY
    local destructable best
    if victim == null or GetUnitTypeId(victim) == 0 or maxDistance <= 0.5 then
        set AC_RT_KNOCKBACK_TREE_BEST = null
        set AC_RT_KNOCKBACK_TREE_BEST_DISTANCE = maxDistance + 1.0
        return null
    endif
    set radius = AC_RT_KNOCKBACK_TREE_RADIUS + 32.0 * 0.5
    set AC_RT_KNOCKBACK_TREE_SCAN_RADIUS = radius
    set AC_RT_KNOCKBACK_TREE_BEST = null
    set AC_RT_KNOCKBACK_TREE_BEST_DISTANCE = maxDistance + 1.0
    set AC_RT_SEG_X1 = startX
    set AC_RT_SEG_Y1 = startY
    set AC_RT_SEG_X2 = endX
    set AC_RT_SEG_Y2 = endY
    set minX = RMinBJ(startX, endX) - radius
    set maxX = RMaxBJ(startX, endX) + radius
    set minY = RMinBJ(startY, endY) - radius
    set maxY = RMaxBJ(startY, endY) + radius
    if AC_RT_BREAK_TREE_AREA == null then
        set AC_RT_BREAK_TREE_AREA = Rect(minX, minY, maxX, maxY)
    else
        call SetRect(AC_RT_BREAK_TREE_AREA, minX, minY, maxX, maxY)
    endif
    if AC_RT_BREAK_TREE_FILTER == null then
        set AC_RT_BREAK_TREE_FILTER = Filter(function AC_RT_EnumFilter)
    endif
    call EnumDestructablesInRect(AC_RT_BREAK_TREE_AREA, AC_RT_BREAK_TREE_FILTER, function AC_RT_KnockbackTreeCallback)
    set best = AC_RT_KNOCKBACK_TREE_BEST
    set AC_RT_KNOCKBACK_TREE_BEST = null
    return best
endfunction

function AC_RT_SetChargeState takes unit caster, integer state returns nothing
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    call SaveInteger(AC_RT_CASTER_HT, GetHandleId(caster), 1, state)
endfunction

function AC_RT_IssueChargeInternalStop takes unit caster returns nothing
    if caster != null and GetUnitTypeId(caster) != 0 then
        call IssueImmediateOrder(caster, "stop")
    endif
endfunction

function AC_RT_CancelChargePlanWatchdog takes integer timerId returns nothing
    local timer watchdog = LoadTimerHandle(AC_RT_CHARGE_HT, timerId, 28)
    if watchdog != null then
        call PauseTimer(watchdog)
        call DestroyTimer(watchdog)
        call FlushChildHashtable(AC_RT_PLAN_HT, GetHandleId(watchdog))
        call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 28)
    endif
    set watchdog = null
endfunction

function AC_RT_CancelChargeRuntimeWatchdog takes integer timerId returns nothing
    local timer watchdog = LoadTimerHandle(AC_RT_CHARGE_HT, timerId, 29)
    if watchdog != null then
        call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 29)
        call PauseTimer(watchdog)
        call DestroyTimer(watchdog)
        call FlushChildHashtable(AC_RT_PLAN_HT, GetHandleId(watchdog))
    endif
    set watchdog = null
endfunction

function AC_RT_ReleaseChargeUnit takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local real originalAcquireRange = LoadReal(AC_RT_CHARGE_HT, timerId, 8)
    if caster != null and GetUnitTypeId(caster) != 0 then
        if LoadInteger(AC_RT_CHARGE_HT, timerId, 44) != 0 then
            call PauseUnit(caster, false)
            call SaveInteger(AC_RT_CHARGE_HT, timerId, 44, 0)
        endif
        call SetUnitPathing(caster, true)
        call SetUnitPosition(caster, GetUnitX(caster), GetUnitY(caster))
        if originalAcquireRange <= 0.0 then
            set originalAcquireRange = GetUnitDefaultAcquireRange(caster)
        endif
        call SetUnitAcquireRange(caster, originalAcquireRange)
    endif
    set caster = null
endfunction

function AC_RT_IsRouteMode takes integer mode returns boolean
    return mode == AC_RT_TERRAIN_MODE_ROUTE
endfunction

function AC_RT_TerrainModeName takes integer mode returns string
    if mode == AC_RT_TERRAIN_MODE_ROUTE then
        return "route"
    endif
    if mode == AC_RT_TERRAIN_MODE_THROUGH then
        return "through"
    endif
    return "stop"
endfunction

function AC_RT_DebugBool takes boolean value returns string
    if value then
        return "1"
    endif
    return "0"
endfunction

function AC_RT_WriteRouteLog takes nothing returns nothing
    local integer index
    if not AC_RT_ROUTE_DEBUG or AC_RT_ROUTE_LOG_COUNT <= 0 then
        return
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    set index = 0
    loop
        exitwhen index >= AC_RT_ROUTE_LOG_COUNT
        call Preload(AC_RT_ROUTE_LOG_LINES[index])
        set index = index + 1
    endloop
    call PreloadGenEnd(AC_RT_ROUTE_LOG_FILE)
endfunction

function AC_RT_FlushRouteLogTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    call AC_RT_WriteRouteLog()
    if AC_RT_ROUTE_LOG_TIMER == t then
        set AC_RT_ROUTE_LOG_TIMER = null
    endif
    call DestroyTimer(t)
    set t = null
endfunction

function AC_RT_FlushRouteLog takes nothing returns nothing
    if AC_RT_ROUTE_LOG_TIMER != null then
        call PauseTimer(AC_RT_ROUTE_LOG_TIMER)
        call DestroyTimer(AC_RT_ROUTE_LOG_TIMER)
        set AC_RT_ROUTE_LOG_TIMER = null
    endif
    call AC_RT_WriteRouteLog()
endfunction

function AC_RT_WriteExceptionLog takes nothing returns nothing
    local integer index
    if AC_RT_EXCEPTION_LOG_COUNT <= 0 then
        return
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    set index = 0
    loop
        exitwhen index >= AC_RT_EXCEPTION_LOG_COUNT
        call Preload(AC_RT_EXCEPTION_LOG_LINES[index])
        set index = index + 1
    endloop
    call PreloadGenEnd(AC_RT_EXCEPTION_LOG_FILE)
endfunction

function AC_RT_LogException takes string line returns nothing
    local integer index
    local real elapsed = 0.0
    local string stamped
    if AC_RT_COOLDOWN_CLOCK != null then
        set elapsed = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    endif
    set AC_RT_EXCEPTION_LOG_SEQ = AC_RT_EXCEPTION_LOG_SEQ + 1
    set stamped = "t=" + R2S(elapsed) + " seq=" + I2S(AC_RT_EXCEPTION_LOG_SEQ) + " " + line
    if AC_RT_EXCEPTION_LOG_COUNT < AC_RT_EXCEPTION_LOG_SIZE then
        set AC_RT_EXCEPTION_LOG_LINES[AC_RT_EXCEPTION_LOG_COUNT] = stamped
        set AC_RT_EXCEPTION_LOG_COUNT = AC_RT_EXCEPTION_LOG_COUNT + 1
    else
        set index = 0
        loop
            exitwhen index >= AC_RT_EXCEPTION_LOG_SIZE - 1
            set AC_RT_EXCEPTION_LOG_LINES[index] = AC_RT_EXCEPTION_LOG_LINES[index + 1]
            set index = index + 1
        endloop
        set AC_RT_EXCEPTION_LOG_LINES[AC_RT_EXCEPTION_LOG_SIZE - 1] = stamped
    endif
    call AC_RT_WriteExceptionLog()
endfunction

function AC_RT_DefenseTypeName takes integer defenseType returns string
    if defenseType == 0 then
        return "light"
    elseif defenseType == 1 then
        return "medium"
    elseif defenseType == 2 then
        return "large"
    elseif defenseType == 3 then
        return "fort"
    elseif defenseType == 4 then
        return "normal"
    elseif defenseType == 5 then
        return "hero"
    elseif defenseType == 6 then
        return "divine"
    elseif defenseType == 7 then
        return "none"
    endif
    return "unknown"
endfunction

function AC_RT_WriteDamageLog takes nothing returns nothing
    local integer index
    if not AC_RT_ROUTE_DEBUG or AC_RT_DAMAGE_LOG_COUNT <= 0 then
        return
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    set index = 0
    loop
        exitwhen index >= AC_RT_DAMAGE_LOG_COUNT
        call Preload(AC_RT_DAMAGE_LOG_LINES[index])
        set index = index + 1
    endloop
    call PreloadGenEnd(AC_RT_DAMAGE_LOG_FILE)
endfunction

function AC_RT_FlushDamageLogTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    call AC_RT_WriteDamageLog()
    if AC_RT_DAMAGE_LOG_TIMER == t then
        set AC_RT_DAMAGE_LOG_TIMER = null
    endif
    call DestroyTimer(t)
    set t = null
endfunction

function AC_RT_FlushDamageLog takes nothing returns nothing
    if AC_RT_DAMAGE_LOG_TIMER != null then
        call PauseTimer(AC_RT_DAMAGE_LOG_TIMER)
        call DestroyTimer(AC_RT_DAMAGE_LOG_TIMER)
        set AC_RT_DAMAGE_LOG_TIMER = null
    endif
    call AC_RT_WriteDamageLog()
endfunction

function AC_RT_LogDamage takes string line returns nothing
    local integer index
    local real elapsed = 0.0
    local string stamped
    if not AC_RT_ROUTE_DEBUG then
        return
    endif
    if AC_RT_COOLDOWN_CLOCK != null then
        set elapsed = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    endif
    set AC_RT_DAMAGE_LOG_SEQ = AC_RT_DAMAGE_LOG_SEQ + 1
    set stamped = "t=" + R2S(elapsed) + " seq=" + I2S(AC_RT_DAMAGE_LOG_SEQ) + " " + line
    if AC_RT_DAMAGE_LOG_COUNT < AC_RT_DAMAGE_LOG_SIZE then
        set AC_RT_DAMAGE_LOG_LINES[AC_RT_DAMAGE_LOG_COUNT] = stamped
        set AC_RT_DAMAGE_LOG_COUNT = AC_RT_DAMAGE_LOG_COUNT + 1
    else
        set index = 0
        loop
            exitwhen index >= AC_RT_DAMAGE_LOG_SIZE - 1
            set AC_RT_DAMAGE_LOG_LINES[index] = AC_RT_DAMAGE_LOG_LINES[index + 1]
            set index = index + 1
        endloop
        set AC_RT_DAMAGE_LOG_LINES[AC_RT_DAMAGE_LOG_SIZE - 1] = stamped
    endif
    if AC_RT_DAMAGE_LOG_TIMER == null then
        set AC_RT_DAMAGE_LOG_TIMER = CreateTimer()
        call TimerStart(AC_RT_DAMAGE_LOG_TIMER, AC_RT_DAMAGE_LOG_FLUSH_DELAY, false, function AC_RT_FlushDamageLogTick)
    endif
endfunction

function AC_RT_DealChargeDamage takes string phase, integer timerId, unit caster, unit victim, real damage returns nothing
    if caster == null or victim == null or GetUnitTypeId(victim) == 0 then
        return
    endif
    call UnitDamageTarget(caster, victim, damage, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
endfunction

function AC_RT_LogRoute takes string line returns nothing
    local integer index
    local real elapsed = 0.0
    local string stamped
    if not AC_RT_ROUTE_DEBUG then
        return
    endif
    if AC_RT_COOLDOWN_CLOCK != null then
        set elapsed = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    endif
    set AC_RT_ROUTE_LOG_SEQ = AC_RT_ROUTE_LOG_SEQ + 1
    set stamped = "t=" + R2S(elapsed) + " seq=" + I2S(AC_RT_ROUTE_LOG_SEQ) + " " + line
    if AC_RT_ROUTE_LOG_COUNT < AC_RT_ROUTE_LOG_SIZE then
        set AC_RT_ROUTE_LOG_LINES[AC_RT_ROUTE_LOG_COUNT] = stamped
        set AC_RT_ROUTE_LOG_COUNT = AC_RT_ROUTE_LOG_COUNT + 1
    else
        set index = 0
        loop
            exitwhen index >= AC_RT_ROUTE_LOG_SIZE - 1
            set AC_RT_ROUTE_LOG_LINES[index] = AC_RT_ROUTE_LOG_LINES[index + 1]
            set index = index + 1
        endloop
        set AC_RT_ROUTE_LOG_LINES[AC_RT_ROUTE_LOG_SIZE - 1] = stamped
    endif
    if AC_RT_ROUTE_LOG_TIMER == null then
        set AC_RT_ROUTE_LOG_TIMER = CreateTimer()
        call TimerStart(AC_RT_ROUTE_LOG_TIMER, AC_RT_ROUTE_LOG_FLUSH_DELAY, false, function AC_RT_FlushRouteLogTick)
    endif
endfunction

function AC_RT_LogRouteStop takes timer t, string reason, real x, real y returns nothing
    local integer timerId
    if not AC_RT_ROUTE_DEBUG then
        return
    endif
    set timerId = GetHandleId(t)
    call AC_RT_LogRoute("event=STOP reason=" + reason + " sealed=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 11)) + " passedB=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 22)) + " continuation=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 23)) + " failure=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 20)) + " explored=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 21)) + " waypoint=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 17)) + "/" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 18)) + " moved=" + R2S(LoadReal(AC_RT_CHARGE_HT, timerId, 19)) + " remainingAfterB=" + R2S(LoadReal(AC_RT_CHARGE_HT, timerId, 24)) + " facing=" + R2S(LoadReal(AC_RT_CHARGE_HT, timerId, 25)) + " pos=" + R2S(x) + "," + R2S(y))
    call AC_RT_FlushRouteLog()
endfunction

function AC_RT_PerfLevelName takes integer level returns string
    if level == AC_RT_PERF_LEVEL_ULTRA then
        return "极高"
    endif
    if level == AC_RT_PERF_LEVEL_DEFAULT then
        return "默认"
    endif
    if level == AC_RT_PERF_LEVEL_HIGH then
        return "高"
    endif
    return "低"
endfunction

function AC_RT_PerfLevelCode takes integer level returns string
    if level == AC_RT_PERF_LEVEL_ULTRA then
        return "ultra"
    endif
    if level == AC_RT_PERF_LEVEL_HIGH then
        return "high"
    endif
    if level == AC_RT_PERF_LEVEL_DEFAULT then
        return "default"
    endif
    return "low"
endfunction

function AC_RT_PerfApplyJobLevel takes integer level returns nothing
    if level < AC_RT_PERF_LEVEL_LOW then
        set level = AC_RT_PERF_LEVEL_LOW
    elseif level > AC_RT_PERF_LEVEL_ULTRA then
        set level = AC_RT_PERF_LEVEL_ULTRA
    endif
    set AC_RT_PERF_JOB_LEVEL = level
    if level == AC_RT_PERF_LEVEL_ULTRA then
        set AC_RT_PERF_ACTIVE_SLICE_NODES = AC_RT_PERF_ULTRA_SLICE_NODES
        set AC_RT_PERF_ACTIVE_INIT_CELLS = AC_RT_PERF_HIGH_INIT_CELLS
    elseif level == AC_RT_PERF_LEVEL_HIGH then
        set AC_RT_PERF_ACTIVE_SLICE_NODES = AC_RT_PERF_HIGH_SLICE_NODES
        set AC_RT_PERF_ACTIVE_INIT_CELLS = AC_RT_PERF_HIGH_INIT_CELLS
    elseif level == AC_RT_PERF_LEVEL_DEFAULT then
        set AC_RT_PERF_ACTIVE_SLICE_NODES = AC_RT_PERF_DEFAULT_SLICE_NODES
        set AC_RT_PERF_ACTIVE_INIT_CELLS = AC_RT_PERF_DEFAULT_INIT_CELLS
    else
        set AC_RT_PERF_ACTIVE_SLICE_NODES = AC_RT_PERF_LOW_SLICE_NODES
        set AC_RT_PERF_ACTIVE_INIT_CELLS = AC_RT_PERF_LOW_INIT_CELLS
    endif
    set AC_RT_PATH_SLICE_NODES = AC_RT_PERF_ACTIVE_SLICE_NODES
    set AC_RT_PATH_INIT_SLICE_CELLS = AC_RT_PERF_ACTIVE_INIT_CELLS
endfunction

function AC_RT_PerfApplyAutoLevel takes integer level returns nothing
    if level < AC_RT_PERF_LEVEL_LOW then
        set level = AC_RT_PERF_LEVEL_LOW
    elseif level > AC_RT_PERF_LEVEL_HIGH then
        set level = AC_RT_PERF_LEVEL_HIGH
    endif
    set AC_RT_PERF_EFFECTIVE_LEVEL = level
    call AC_RT_PerfApplyJobLevel(level)
endfunction

function AC_RT_PerfPrepareJob takes unit caster returns nothing
    local integer playerId
    local integer mode = AC_RT_PERF_MODE_AUTO
    local integer level = AC_RT_PERF_LEVEL_LOW
    if caster != null and GetUnitTypeId(caster) != 0 then
        set playerId = GetPlayerId(GetOwningPlayer(caster))
        if playerId >= 0 and playerId < AC_RT_MAX_PLAYERS then
            set mode = AC_RT_PERF_MODES[playerId]
        endif
    endif
    set AC_RT_PERF_JOB_AUTO = mode == AC_RT_PERF_MODE_AUTO
    if AC_RT_PERF_JOB_AUTO then
        set level = AC_RT_PERF_EFFECTIVE_LEVEL
    elseif mode == AC_RT_PERF_MODE_ULTRA then
        set level = AC_RT_PERF_LEVEL_ULTRA
    elseif mode == AC_RT_PERF_MODE_HIGH then
        set level = AC_RT_PERF_LEVEL_HIGH
    elseif mode == AC_RT_PERF_MODE_DEFAULT then
        set level = AC_RT_PERF_LEVEL_DEFAULT
    endif
    call AC_RT_PerfApplyJobLevel(level)
    set AC_RT_PERF_JOB_SLOW_TICKS = 0
    set AC_RT_PERF_JOB_SAMPLES = 0
    set AC_RT_PERF_PREVIOUS_TICK_WORKED = false
    if AC_RT_COOLDOWN_CLOCK != null then
        set AC_RT_PERF_LAST_TICK_TIME = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    else
        set AC_RT_PERF_LAST_TICK_TIME = 0.0
    endif
endfunction

function AC_RT_PerfBeginTick takes nothing returns nothing
    local real now
    local real elapsed
    if AC_RT_PERF_JOB_AUTO and AC_RT_PERF_PREVIOUS_TICK_WORKED and AC_RT_COOLDOWN_CLOCK != null then
        set now = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
        set elapsed = now - AC_RT_PERF_LAST_TICK_TIME
        if elapsed > AC_RT_PERF_SLOW_TICK_THRESHOLD then
            set AC_RT_PERF_JOB_SLOW_TICKS = AC_RT_PERF_JOB_SLOW_TICKS + 1
        else
            set AC_RT_PERF_JOB_SAMPLES = AC_RT_PERF_JOB_SAMPLES + 1
        endif
    endif
    set AC_RT_PERF_PREVIOUS_TICK_WORKED = false
    if AC_RT_COOLDOWN_CLOCK != null then
        set AC_RT_PERF_LAST_TICK_TIME = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    endif
endfunction

function AC_RT_PerfFinishJob takes boolean success returns nothing
    local integer level
    local real now
    if not AC_RT_PERF_JOB_AUTO then
        set AC_RT_PERF_JOB_SLOW_TICKS = 0
        set AC_RT_PERF_JOB_SAMPLES = 0
        set AC_RT_PERF_PREVIOUS_TICK_WORKED = false
        return
    endif
    set level = AC_RT_PERF_EFFECTIVE_LEVEL
    if AC_RT_COOLDOWN_CLOCK != null then
        set now = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    else
        set now = 0.0
    endif
    if AC_RT_PERF_JOB_SLOW_TICKS >= 3 then
        if level > AC_RT_PERF_LEVEL_LOW then
            set level = level - 1
            call AC_RT_PerfApplyAutoLevel(level)
            set AC_RT_PERF_STABLE_JOBS = 0
            set AC_RT_PERF_LAST_CHANGE_TIME = now
            call AC_RT_LogRoute("event=PERF reason=DOWNGRADE level=" + AC_RT_PerfLevelName(AC_RT_PERF_EFFECTIVE_LEVEL) + " slow=" + I2S(AC_RT_PERF_JOB_SLOW_TICKS) + " samples=" + I2S(AC_RT_PERF_JOB_SAMPLES))
        else
            set AC_RT_PERF_STABLE_JOBS = 0
        endif
    elseif success and AC_RT_PERF_JOB_SLOW_TICKS == 0 and AC_RT_PERF_JOB_SAMPLES >= 3 then
        if level == AC_RT_PERF_LEVEL_LOW then
            set AC_RT_PERF_STABLE_JOBS = AC_RT_PERF_STABLE_JOBS + 1
            if AC_RT_PERF_STABLE_JOBS >= 4 and now - AC_RT_PERF_LAST_CHANGE_TIME >= AC_RT_PERF_CHANGE_COOLDOWN then
                set level = AC_RT_PERF_LEVEL_DEFAULT
                call AC_RT_PerfApplyAutoLevel(level)
                set AC_RT_PERF_STABLE_JOBS = 0
                set AC_RT_PERF_LAST_CHANGE_TIME = now
                call AC_RT_LogRoute("event=PERF reason=UPGRADE level=" + AC_RT_PerfLevelName(AC_RT_PERF_EFFECTIVE_LEVEL) + " samples=" + I2S(AC_RT_PERF_JOB_SAMPLES))
            endif
        elseif level == AC_RT_PERF_LEVEL_DEFAULT then
            set AC_RT_PERF_STABLE_JOBS = AC_RT_PERF_STABLE_JOBS + 1
            if AC_RT_PERF_STABLE_JOBS >= 8 and now - AC_RT_PERF_LAST_CHANGE_TIME >= AC_RT_PERF_CHANGE_COOLDOWN then
                set level = AC_RT_PERF_LEVEL_HIGH
                call AC_RT_PerfApplyAutoLevel(level)
                set AC_RT_PERF_STABLE_JOBS = 0
                set AC_RT_PERF_LAST_CHANGE_TIME = now
                call AC_RT_LogRoute("event=PERF reason=UPGRADE level=" + AC_RT_PerfLevelName(AC_RT_PERF_EFFECTIVE_LEVEL) + " samples=" + I2S(AC_RT_PERF_JOB_SAMPLES))
            endif
        endif
    elseif AC_RT_PERF_JOB_SAMPLES >= 3 then
        set AC_RT_PERF_STABLE_JOBS = 0
    endif
    set AC_RT_PERF_JOB_AUTO = false
    set AC_RT_PERF_JOB_SLOW_TICKS = 0
    set AC_RT_PERF_JOB_SAMPLES = 0
    set AC_RT_PERF_PREVIOUS_TICK_WORKED = false
endfunction

function AC_RT_RouteJobFindQueued takes timer job returns integer
    local integer index = 0
    loop
        exitwhen index >= AC_RT_ROUTE_JOB_QUEUE_COUNT
        if AC_RT_ROUTE_JOB_QUEUE[index] == job then
            return index
        endif
        set index = index + 1
    endloop
    return -1
endfunction

function AC_RT_RouteJobRemoveQueued takes timer job returns boolean
    local integer found = AC_RT_RouteJobFindQueued(job)
    local integer index
    if found < 0 then
        return false
    endif
    set index = found
    loop
        exitwhen index >= AC_RT_ROUTE_JOB_QUEUE_COUNT - 1
        set AC_RT_ROUTE_JOB_QUEUE[index] = AC_RT_ROUTE_JOB_QUEUE[index + 1]
        set index = index + 1
    endloop
    set AC_RT_ROUTE_JOB_QUEUE_COUNT = AC_RT_ROUTE_JOB_QUEUE_COUNT - 1
    set AC_RT_ROUTE_JOB_QUEUE[AC_RT_ROUTE_JOB_QUEUE_COUNT] = null
    return true
endfunction

function AC_RT_RouteJobCancel takes timer job returns nothing
    local integer timerId
    if job == null then
        return
    endif
    set timerId = GetHandleId(job)
    if AC_RT_ROUTE_ACTIVE_JOB == job then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 21, AC_RT_PATH_EXPLORED)
        set AC_RT_ROUTE_ACTIVE_JOB = null
        set AC_RT_ROUTE_JOB_PHASE = 0
        return
    endif
    call AC_RT_RouteJobRemoveQueued(job)
endfunction

function AC_RT_HuntingReleasePlanning takes integer timerId returns nothing
    if AC_RT_HUNTING_PLAN_OWNER == timerId then
        if AC_RT_HUNTING_ROUND_ENEMIES != null then
            call DestroyGroup(AC_RT_HUNTING_ROUND_ENEMIES)
            set AC_RT_HUNTING_ROUND_ENEMIES = null
        endif
        set AC_RT_HUNTING_BEST_TARGET = null
        set AC_RT_HUNTING_FALLBACK_TARGET = null
        set AC_RT_HUNTING_PLAN_OWNER = 0
        call FlushChildHashtable(AC_RT_CHARGE_HT, AC_RT_HUNTING_REJECTED_PARENT)
    endif
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 100)
endfunction

function AC_RT_HuntingDiscardPrepared takes integer timerId returns nothing
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 124)
    call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 125)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 126)
    call RemoveSavedReal(AC_RT_CHARGE_HT, timerId, 127)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 128)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 129)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 130)
    call RemoveSavedReal(AC_RT_CHARGE_HT, timerId, 131)
    call RemoveSavedReal(AC_RT_CHARGE_HT, timerId, 132)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 123)
endfunction

function AC_RT_HuntingBeamRelease takes integer timerId returns nothing
    local integer index = 0
    if AC_RT_HUNTING_BEAM_OWNER != timerId then
        return
    endif
    if AC_RT_HUNTING_BEAM_BUILDING_GROUP != null then
        call DestroyGroup(AC_RT_HUNTING_BEAM_BUILDING_GROUP)
        set AC_RT_HUNTING_BEAM_BUILDING_GROUP = null
    endif
    if AC_RT_HUNTING_BEAM_TREE_FILTER != null then
        call DestroyBoolExpr(AC_RT_HUNTING_BEAM_TREE_FILTER)
        set AC_RT_HUNTING_BEAM_TREE_FILTER = null
    endif
    if AC_RT_HUNTING_BEAM_DEDUP_KEY != 0 then
        call FlushChildHashtable(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_DEDUP_KEY)
        set AC_RT_HUNTING_BEAM_DEDUP_KEY = 0
    endif
    loop
        exitwhen index >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
        call FlushChildHashtable(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_HIT_PARENT_BASE - index)
        set AC_RT_HUNTING_BEAM_ENEMY[index] = null
        set index = index + 1
    endloop
    if AC_RT_HUNTING_BEAM_ENEMY_GROUP != null then
        call GroupClear(AC_RT_HUNTING_BEAM_ENEMY_GROUP)
    endif
    set AC_RT_HUNTING_BEAM_ENEMY_COUNT = 0
    set AC_RT_HUNTING_BEAM_EXCLUDED_ENEMIES = 0
    set AC_RT_HUNTING_BEAM_NODE_COUNT = 0
    set AC_RT_HUNTING_BEAM_COUNT = 0
    set AC_RT_HUNTING_BEAM_BEST_NODE = -1
    set AC_RT_HUNTING_BEAM_BEST_HITS = 0
    set AC_RT_HUNTING_BEAM_BEST_LENGTH = 0.0
    set AC_RT_HUNTING_BEAM_BEST_TURN = 0.0
    set AC_RT_HUNTING_BEAM_BEST_ACUTE = 0
    set AC_RT_HUNTING_BEAM_CHILD_COUNT = 0
    set AC_RT_HUNTING_BEAM_PARENT_CURSOR = 0
    set AC_RT_HUNTING_BEAM_DIRECTION_CURSOR = 0
    set AC_RT_HUNTING_BEAM_PREPARE_STAGE = 0
    set AC_RT_HUNTING_BEAM_COMMIT_KEPT = 0
    set AC_RT_HUNTING_BEAM_COMMIT_ACTIVE = false
    set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_COUNT = 0
    set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_READY = false
    set AC_RT_HUNTING_BEAM_FINALIZE_PENDING = false
    set AC_RT_HUNTING_BEAM_PARENT_HIT_NODE = -1
    set AC_RT_HUNTING_BEAM_GRID_ACTIVE = false
    set AC_RT_HUNTING_BEAM_GRID_READY = false
    set AC_RT_HUNTING_BEAM_GRID_WIDTH = 0
    set AC_RT_HUNTING_BEAM_GRID_HEIGHT = 0
    set AC_RT_HUNTING_BEAM_STEP_INDEX = 0
    set AC_RT_HUNTING_BEAM_OWNER = 0
endfunction

function AC_RT_ShowChargeMoveEffect takes unit caster, integer timerId returns nothing
    local effect chargeEffect
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    set chargeEffect = LoadEffectHandle(AC_RT_CHARGE_HT, timerId, 9)
    if chargeEffect != null then
        set chargeEffect = null
        return
    endif
    set chargeEffect = AddSpecialEffectTarget("Abilities\\Spells\\Human\\ValiantCharge\\ValiantCharge.mdl", caster, "origin")
    if chargeEffect != null then
        call SaveEffectHandle(AC_RT_CHARGE_HT, timerId, 9, chargeEffect)
    endif
    set chargeEffect = null
endfunction

function AC_RT_RemoveChargeMoveEffect takes integer timerId returns nothing
    local effect chargeEffect = LoadEffectHandle(AC_RT_CHARGE_HT, timerId, 9)
    if chargeEffect != null then
        call DestroyEffect(chargeEffect)
        call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 9)
    endif
    set chargeEffect = null
endfunction

function AC_RT_FinishCharge takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local integer unitId = LoadInteger(AC_RT_CHARGE_HT, timerId, 10)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 1)
    local group huntingLapHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 75)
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
    if chargeEffect != null then
        call DestroyEffect(chargeEffect)
    endif
    call AC_RT_CancelChargeRuntimeWatchdog(timerId)
    call FlushChildHashtable(AC_RT_CHARGE_HT, timerId)
    call DestroyTimer(t)
    set caster = null
    set hitGroup = null
    set huntingLapHits = null
    set chargeEffect = null
endfunction

function AC_RT_CancelChargeForUnit takes unit u returns nothing
    local timer t
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set t = LoadTimerHandle(AC_RT_CASTER_HT, GetHandleId(u), 0)
    if t != null then
        call AC_RT_FinishCharge(t)
    endif
    set t = null
endfunction

function AC_RT_SafeStraightFallbackDistance takes real startX, real startY, real angle, real maxDistance returns real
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
endfunction

function AC_RT_RoutePrepareStraightFallback takes timer job, string reason returns nothing
    local integer timerId = GetHandleId(job)
    local real startX = LoadReal(AC_RT_CHARGE_HT, timerId, 3)
    local real startY = LoadReal(AC_RT_CHARGE_HT, timerId, 4)
    local real targetX = LoadReal(AC_RT_CHARGE_HT, timerId, 30)
    local real targetY = LoadReal(AC_RT_CHARGE_HT, timerId, 31)
    local real chargeDistance = LoadReal(AC_RT_CHARGE_HT, timerId, 7)
    local real angle = LoadReal(AC_RT_CHARGE_HT, timerId, 5)
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real clickDistance = SquareRoot(dx * dx + dy * dy)
    local real fallbackDistance = chargeDistance
    local real directionX
    local real directionY
    local real endX
    local real endY
    if clickDistance >= 1.0 then
        set angle = Atan2(dy, dx)
    endif
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 40) != 0 and clickDistance > 0.5 then
        set fallbackDistance = RMinBJ(clickDistance, chargeDistance)
    endif
    set fallbackDistance = AC_RT_SafeStraightFallbackDistance(startX, startY, angle, fallbackDistance)
    if fallbackDistance <= 0.5 then
        set fallbackDistance = 0.0
    endif
    set directionX = Cos(angle)
    set directionY = Sin(angle)
    set endX = startX + directionX * fallbackDistance
    set endY = startY + directionY * fallbackDistance
    set AC_RT_ROUTE_PATH_COUNT = 1
    set AC_RT_ROUTE_PATH_X[0] = endX
    set AC_RT_ROUTE_PATH_Y[0] = endY
    set AC_RT_ROUTE_PATH_LENGTH = fallbackDistance
    set AC_RT_PATH_WAYPOINT_COUNT = 1
    set AC_RT_PATH_LENGTH = fallbackDistance
    set AC_RT_PLAN_PATH_COUNT = 1
    set AC_RT_PLAN_PATH_LENGTH = fallbackDistance
    set AC_RT_PLAN_PATH_TO_TARGET = false
    set AC_RT_PLAN_PATH_EXACT = false
    set AC_RT_PLAN_PASSED_TARGET = false
    set AC_RT_PLAN_DIRECTION_X = directionX
    set AC_RT_PLAN_DIRECTION_Y = directionY
    set AC_RT_PLAN_EXIT_ANGLE = angle
    set AC_RT_PLAN_INITIAL_FACING = angle
    set AC_RT_PLAN_TARGET_X = endX
    set AC_RT_PLAN_TARGET_Y = endY
    set AC_RT_ROUTE_REMAINING_AFTER_B = RMaxBJ(0.0, chargeDistance - fallbackDistance)
    set AC_RT_ROUTE_PLAN_NODES_LEFT = 0
    call SaveReal(AC_RT_CHARGE_HT, timerId, 33, angle)
    call AC_RT_LogRoute("event=FALLBACK reason=" + reason + " angle=" + R2S(angle) + " distance=" + R2S(fallbackDistance) + " waypoint=" + R2S(endX) + "," + R2S(endY))
endfunction

function AC_RT_ChargeRuntimeWatchdog takes nothing returns nothing
    local timer watchdog = GetExpiredTimer()
    local integer watchdogId = GetHandleId(watchdog)
    local unit caster = LoadUnitHandle(AC_RT_PLAN_HT, watchdogId, 0)
    local timer chargeTimer = LoadTimerHandle(AC_RT_PLAN_HT, watchdogId, 1)
    local integer timerId
    if chargeTimer != null then
        set timerId = GetHandleId(chargeTimer)
        if caster != null and GetUnitTypeId(caster) != 0 then
            call AC_RT_LogRouteStop(chargeTimer, "RUNTIME_TIMEOUT", GetUnitX(caster), GetUnitY(caster))
        else
            call AC_RT_LogRouteStop(chargeTimer, "RUNTIME_TIMEOUT", 0.0, 0.0)
        endif
        call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 29)
        call FlushChildHashtable(AC_RT_PLAN_HT, watchdogId)
        call AC_RT_FinishCharge(chargeTimer)
    else
        call FlushChildHashtable(AC_RT_PLAN_HT, watchdogId)
    endif
    call DestroyTimer(watchdog)
    set caster = null
    set chargeTimer = null
    set watchdog = null
endfunction

function AC_RT_RouteResetPath takes nothing returns nothing
    set AC_RT_ROUTE_PATH_COUNT = 0
    set AC_RT_ROUTE_PATH_LENGTH = 0.0
endfunction

function AC_RT_RouteAppendPoint takes real x, real y returns nothing
    local real lastX
    local real lastY
    local real dx
    local real dy
    local real distance
    if AC_RT_ROUTE_PATH_COUNT > 0 then
        set lastX = AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT - 1]
        set lastY = AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT - 1]
        set dx = x - lastX
        set dy = y - lastY
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance <= 0.5 then
            return
        endif
        set AC_RT_ROUTE_PATH_LENGTH = AC_RT_ROUTE_PATH_LENGTH + distance
    endif
    set AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT] = x
    set AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT] = y
    set AC_RT_ROUTE_PATH_COUNT = AC_RT_ROUTE_PATH_COUNT + 1
endfunction

function AC_RT_RouteAppendPlan takes nothing returns nothing
    local integer index = 0
    loop
        exitwhen index >= AC_RT_PATH_WAYPOINT_COUNT
        call AC_RT_RouteAppendPoint(AC_RT_PATH_WAYPOINT_X[index], AC_RT_PATH_WAYPOINT_Y[index])
        set index = index + 1
    endloop
endfunction

function AC_RT_RouteTruncatePath takes real maxDistance returns nothing
    local integer index = 1
    local integer count = AC_RT_ROUTE_PATH_COUNT
    local real accumulated = 0.0
    local real x1
    local real y1
    local real x2
    local real y2
    local real dx
    local real dy
    local real segmentLength
    local real ratio
    if count <= 1 or maxDistance <= 0.5 or AC_RT_ROUTE_PATH_LENGTH <= maxDistance + 0.5 then
        return
    endif
    loop
        exitwhen index >= count
        set x1 = AC_RT_ROUTE_PATH_X[index - 1]
        set y1 = AC_RT_ROUTE_PATH_Y[index - 1]
        set x2 = AC_RT_ROUTE_PATH_X[index]
        set y2 = AC_RT_ROUTE_PATH_Y[index]
        set dx = x2 - x1
        set dy = y2 - y1
        set segmentLength = SquareRoot(dx * dx + dy * dy)
        if accumulated + segmentLength >= maxDistance then
            set ratio = (maxDistance - accumulated) / segmentLength
            set AC_RT_ROUTE_PATH_X[index] = x1 + dx * ratio
            set AC_RT_ROUTE_PATH_Y[index] = y1 + dy * ratio
            set AC_RT_ROUTE_PATH_COUNT = index + 1
            set AC_RT_ROUTE_PATH_LENGTH = maxDistance
            return
        endif
        set accumulated = accumulated + segmentLength
        set index = index + 1
    endloop
endfunction

function AC_RT_RouteContinuationAngle takes real targetX, real targetY, real fallbackAngle returns real
    local integer lastIndex = AC_RT_PATH_WAYPOINT_COUNT - 1
    local integer index
    local real anchorX
    local real anchorY
    local real candidateX
    local real candidateY
    local real dx
    local real dy
    local real segmentDistance
    local real accumulated = 0.0
    local real ratio
    local real lookbackX
    local real lookbackY
    if lastIndex < 1 then
        return fallbackAngle
    endif
    if RAbsBJ(AC_RT_PATH_WAYPOINT_X[lastIndex] - targetX) <= 1.0 and RAbsBJ(AC_RT_PATH_WAYPOINT_Y[lastIndex] - targetY) <= 1.0 then
        set lastIndex = lastIndex - 1
    endif
    if lastIndex < 1 then
        return fallbackAngle
    endif
    set anchorX = AC_RT_PATH_WAYPOINT_X[lastIndex]
    set anchorY = AC_RT_PATH_WAYPOINT_Y[lastIndex]
    set index = lastIndex - 1
    loop
        exitwhen index < 0
        set candidateX = AC_RT_PATH_WAYPOINT_X[index]
        set candidateY = AC_RT_PATH_WAYPOINT_Y[index]
        set dx = anchorX - candidateX
        set dy = anchorY - candidateY
        set segmentDistance = SquareRoot(dx * dx + dy * dy)
        if segmentDistance > 0.5 and accumulated + segmentDistance >= AC_RT_ROUTE_TANGENT_LOOKBACK then
            set ratio = (AC_RT_ROUTE_TANGENT_LOOKBACK - accumulated) / segmentDistance
            set lookbackX = anchorX + (candidateX - anchorX) * ratio
            set lookbackY = anchorY + (candidateY - anchorY) * ratio
            return Atan2(targetY - lookbackY, targetX - lookbackX)
        endif
        set accumulated = accumulated + segmentDistance
        set anchorX = candidateX
        set anchorY = candidateY
        set index = index - 1
    endloop
    return fallbackAngle
endfunction

function AC_RT_TerrainPointClear takes real x, real y returns boolean
    return not IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY)
endfunction

function AC_RT_PathingPointClear takes real x, real y returns boolean
    if not AC_RT_TerrainPointClear(x, y) then
        return false
    endif
    return not AC_RT_BuildingPointBlocked(x, y)
endfunction

function AC_RT_PathingGridCellClear takes integer gridX, integer gridY returns boolean
    local real x = I2R(gridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    local real y = I2R(gridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    return AC_RT_PathingPointClear(x, y)
endfunction

function AC_RT_PathingSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real cellSize = I2R(AC_RT_PATH_CELL_SIZE)
    local integer gridX
    local integer gridY
    local integer endGridX
    local integer endGridY
    local integer stepX = 0
    local integer stepY = 0
    local integer maxSteps
    local integer index
    local real tMaxX = 1000000.0
    local real tMaxY = 1000000.0
    local real tDeltaX = 1000000.0
    local real tDeltaY = 1000000.0
    if distance <= 0.5 then
        return AC_RT_PathingPointClear(x1, y1)
    endif
    if not AC_RT_PathingPointClear(x2, y2) then
        return false
    endif
    set gridX = AC_RT_PathFloor(x1 / cellSize)
    set gridY = AC_RT_PathFloor(y1 / cellSize)
    set endGridX = AC_RT_PathFloor(x2 / cellSize)
    set endGridY = AC_RT_PathFloor(y2 / cellSize)
    if dx > 0.0 then
        set stepX = 1
        set tMaxX = (I2R((gridX + 1) * AC_RT_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = cellSize / dx
    elseif dx < 0.0 then
        set stepX = -1
        set tMaxX = (I2R(gridX * AC_RT_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = -cellSize / dx
    endif
    if dy > 0.0 then
        set stepY = 1
        set tMaxY = (I2R((gridY + 1) * AC_RT_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = cellSize / dy
    elseif dy < 0.0 then
        set stepY = -1
        set tMaxY = (I2R(gridY * AC_RT_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = -cellSize / dy
    endif
    set maxSteps = endGridX - gridX
    if maxSteps < 0 then
        set maxSteps = -maxSteps
    endif
    set index = endGridY - gridY
    if index < 0 then
        set index = -index
    endif
    set maxSteps = maxSteps + index + 4
    set index = 0
    loop
        exitwhen index >= maxSteps
        if gridX == endGridX and gridY == endGridY then
            return true
        endif
        if tMaxX + 0.0001 < tMaxY then
            set gridX = gridX + stepX
            set tMaxX = tMaxX + tDeltaX
        elseif tMaxY + 0.0001 < tMaxX then
            set gridY = gridY + stepY
            set tMaxY = tMaxY + tDeltaY
        else
            if stepX != 0 and not AC_RT_PathingGridCellClear(gridX + stepX, gridY) then
                return false
            endif
            if stepY != 0 and not AC_RT_PathingGridCellClear(gridX, gridY + stepY) then
                return false
            endif
            set gridX = gridX + stepX
            set gridY = gridY + stepY
            set tMaxX = tMaxX + tDeltaX
            set tMaxY = tMaxY + tDeltaY
        endif
        if not AC_RT_PathingGridCellClear(gridX, gridY) then
            return false
        endif
        set index = index + 1
    endloop
    return false
endfunction

function AC_RT_HuntingLandingPointClear takes unit caster, real x, real y, boolean ignoreTrees returns boolean
    local real clearance
    local integer index = 0
    local real angle
    local real sampleX
    local real sampleY
    if not RectContainsCoords(bj_mapInitialPlayableArea, x, y) then
        return false
    endif
    if not AC_RT_PathingPointClear(x, y) then
        return false
    endif
    if not ignoreTrees and AC_RT_TreeBlocksPoint(x, y) then
        return false
    endif
    set clearance = 32.0
    if clearance < 0.0 then
        set clearance = 0.0
    endif
    set clearance = clearance + AC_RT_HUNTING_LANDING_CLEARANCE
    loop
        exitwhen index >= 8
        set angle = I2R(index) * bj_PI * 0.25
        set sampleX = x + Cos(angle) * clearance
        set sampleY = y + Sin(angle) * clearance
        if not RectContainsCoords(bj_mapInitialPlayableArea, sampleX, sampleY) then
            return false
        endif
        if not AC_RT_PathingPointClear(sampleX, sampleY) then
            return false
        endif
        if not ignoreTrees and AC_RT_TreeBlocksPoint(sampleX, sampleY) then
            return false
        endif
        set index = index + 1
    endloop
    return true
endfunction

function AC_RT_HuntingLandingCandidateValid takes unit caster, real startX, real startY, real candidateX, real candidateY, real maxDistance, boolean ignoreTrees returns boolean
    local real dx = candidateX - startX
    local real dy = candidateY - startY
    if dx * dx + dy * dy > (maxDistance + 0.5) * (maxDistance + 0.5) then
        return false
    endif
    return AC_RT_HuntingLandingPointClear(caster, candidateX, candidateY, ignoreTrees)
endfunction

function AC_RT_TryOptimizeHuntingLanding takes unit caster, real startX, real startY, real targetX, real targetY, real maxDistance, boolean ignoreTrees returns boolean
    local real backAngle
    local real candidateAngle
    local real candidateRadius = AC_RT_HUNTING_LANDING_BACKOFF_STEP
    local real candidateX
    local real candidateY
    local integer index = 0
    set AC_RT_HUNTING_SAFE_LANDING_X = targetX
    set AC_RT_HUNTING_SAFE_LANDING_Y = targetY
    if AC_RT_HuntingLandingPointClear(caster, targetX, targetY, ignoreTrees) then
        return false
    endif
    if (targetX - startX) * (targetX - startX) + (targetY - startY) * (targetY - startY) <= 1.0 then
        return false
    endif
    set backAngle = Atan2(startY - targetY, startX - targetX)
    loop
        exitwhen index >= 3
        set candidateX = targetX + Cos(backAngle) * candidateRadius
        set candidateY = targetY + Sin(backAngle) * candidateRadius
        if AC_RT_HuntingLandingCandidateValid(caster, startX, startY, candidateX, candidateY, maxDistance, ignoreTrees) then
            set AC_RT_HUNTING_SAFE_LANDING_X = candidateX
            set AC_RT_HUNTING_SAFE_LANDING_Y = candidateY
            return true
        endif
        set candidateRadius = candidateRadius + AC_RT_HUNTING_LANDING_BACKOFF_STEP
        set index = index + 1
    endloop
    set candidateRadius = AC_RT_HUNTING_LANDING_MAX_OFFSET
    set index = 0
    loop
        exitwhen index >= 4
        if index == 0 then
            set candidateAngle = backAngle + bj_PI * 0.25
        elseif index == 1 then
            set candidateAngle = backAngle - bj_PI * 0.25
        elseif index == 2 then
            set candidateAngle = backAngle + bj_PI * 0.5
        else
            set candidateAngle = backAngle - bj_PI * 0.5
        endif
        set candidateX = targetX + Cos(candidateAngle) * candidateRadius
        set candidateY = targetY + Sin(candidateAngle) * candidateRadius
        if AC_RT_HuntingLandingCandidateValid(caster, startX, startY, candidateX, candidateY, maxDistance, ignoreTrees) then
            set AC_RT_HUNTING_SAFE_LANDING_X = candidateX
            set AC_RT_HUNTING_SAFE_LANDING_Y = candidateY
            return true
        endif
        set index = index + 1
    endloop
    return false
endfunction

function AC_RT_HuntingEndpointPointClear takes unit caster, real x, real y, boolean ignoreTrees returns boolean
    local real clearance
    local integer index = 0
    local real angle
    local real sampleX
    local real sampleY
    if not RectContainsCoords(bj_mapInitialPlayableArea, x, y) then
        return false
    endif
    if not AC_RT_PathingPointClear(x, y) then
        return false
    endif
    if not ignoreTrees and AC_RT_TreeBlocksPoint(x, y) then
        return false
    endif
    set clearance = 32.0
    if clearance < 0.0 then
        set clearance = 0.0
    endif
    set clearance = clearance + AC_RT_HUNTING_ENDPOINT_CLEARANCE
    loop
        exitwhen index >= AC_RT_HUNTING_ENDPOINT_DIRECTIONS
        set angle = I2R(index) * bj_PI * 2.0 / I2R(AC_RT_HUNTING_ENDPOINT_DIRECTIONS)
        set sampleX = x + Cos(angle) * clearance
        set sampleY = y + Sin(angle) * clearance
        if not RectContainsCoords(bj_mapInitialPlayableArea, sampleX, sampleY) then
            return false
        endif
        if not AC_RT_PathingPointClear(sampleX, sampleY) then
            return false
        endif
        if not ignoreTrees and AC_RT_TreeBlocksPoint(sampleX, sampleY) then
            return false
        endif
        set index = index + 1
    endloop
    return true
endfunction

function AC_RT_RouteSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
    if not AC_RT_PathingSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    return AC_RT_TreeSegmentClear(x1, y1, x2, y2)
endfunction

function AC_RT_RouteSafeLength takes real x1, real y1, real angle, real maxDistance returns real
    local real dx = Cos(angle) * maxDistance
    local real dy = Sin(angle) * maxDistance
    local real low = 0.0
    local real high = maxDistance
    local real mid
    local integer index = 0
    if maxDistance <= 0.5 then
        return 0.0
    endif
    if AC_RT_RouteSegmentClear(x1, y1, x1 + dx, y1 + dy) then
        return maxDistance
    endif
    loop
        exitwhen index >= 7
        set mid = (low + high) * 0.5
        if AC_RT_RouteSegmentClear(x1, y1, x1 + dx * mid / maxDistance, y1 + dy * mid / maxDistance) then
            set low = mid
        else
            set high = mid
        endif
        set index = index + 1
    endloop
    return low
endfunction

function AC_RT_EdgeAngleOffset takes integer index returns real
    if index == 1 then
        return 0.5235987756
    endif
    if index == 2 then
        return -0.5235987756
    endif
    if index == 3 then
        return 1.0471975512
    endif
    if index == 4 then
        return -1.0471975512
    endif
    if index == 5 then
        return 1.5707963268
    endif
    if index == 6 then
        return -1.5707963268
    endif
    return 0.0
endfunction

function AC_RT_RouteAppendEdgeContinuation takes real startX, real startY, real startAngle, real remaining returns integer
    local real currentX = startX
    local real currentY = startY
    local real baseAngle = startAngle
    local real headingOffset = 0.0
    local real legLength
    local real candidateAngle
    local real safeLength
    local real usableLength
    local real bestUsable = 0.0
    local real bestAngle = startAngle
    local real bestOffset = 0.0
    local real bestScore = -1000000000.0
    local real score
    local real offset
    local real turnDelta
    local boolean fullClear
    local boolean sameHeading
    local integer candidateIndex
    local integer bestIndex
    local integer bestSide
    local integer lockedSide = 0
    local integer legs = 0
    loop
        exitwhen legs >= AC_RT_EDGE_CONTINUATION_MAX_LEGS or remaining <= AC_RT_EDGE_CONTINUATION_MIN_LEG
        set legLength = RMinBJ(AC_RT_EDGE_CONTINUATION_LEG_LENGTH, remaining)
        set bestIndex = -1
        set bestSide = 0
        set bestUsable = 0.0
        set bestOffset = headingOffset
        set bestScore = -1000000000.0
        set candidateIndex = 0
        loop
            exitwhen candidateIndex >= 7
            set offset = AC_RT_EdgeAngleOffset(candidateIndex)
            if lockedSide == 0 or RAbsBJ(offset - headingOffset) <= 0.0001 or (offset > 0.0 and lockedSide > 0 and offset > headingOffset) or (offset < 0.0 and lockedSide < 0 and offset < headingOffset) then
                set candidateAngle = baseAngle + offset
                set safeLength = AC_RT_RouteSafeLength(currentX, currentY, candidateAngle, legLength)
                if safeLength >= legLength then
                    set usableLength = legLength
                else
                    set usableLength = RMaxBJ(0.0, safeLength - AC_RT_EDGE_CONTINUATION_CLEARANCE)
                endif
                if usableLength >= AC_RT_EDGE_CONTINUATION_MIN_LEG and usableLength <= remaining then
                    set fullClear = safeLength >= legLength
                    set sameHeading = RAbsBJ(offset - headingOffset) <= 0.0001
                    set turnDelta = RAbsBJ(offset - headingOffset)
                    set score = usableLength * 100.0 - turnDelta * 100.0
                    if fullClear then
                        set score = score + 100000.0
                    endif
                    if sameHeading then
                        set score = score + 200.0
                    endif
                    if score > bestScore then
                        set bestScore = score
                        set bestUsable = usableLength
                        set bestAngle = candidateAngle
                        set bestOffset = offset
                        set bestIndex = candidateIndex
                        if offset > 0.0 then
                            set bestSide = 1
                        elseif offset < 0.0 then
                            set bestSide = -1
                        else
                            set bestSide = 0
                        endif
                    endif
                endif
            endif
            set candidateIndex = candidateIndex + 1
        endloop
        if bestIndex < 0 then
            set AC_RT_PLAN_EXIT_ANGLE = baseAngle + headingOffset
            return legs
        endif
        set currentX = currentX + bestUsable * Cos(bestAngle)
        set currentY = currentY + bestUsable * Sin(bestAngle)
        call AC_RT_RouteAppendPoint(currentX, currentY)
        set remaining = remaining - bestUsable
        set headingOffset = bestOffset
        if lockedSide == 0 and bestSide != 0 then
            set lockedSide = bestSide
        endif
        set legs = legs + 1
    endloop
    set AC_RT_PLAN_EXIT_ANGLE = baseAngle + headingOffset
    return legs
endfunction

function AC_RT_PathSimplifyWaypoints takes integer count returns integer
    local integer readIndex = 0
    local integer candidate
    local integer farthest
    local integer outCount = 1
    local real anchorX
    local real anchorY
    local real candidateX
    local real candidateY
    local real endpointX
    local real endpointY
    local real dx
    local real dy
    local real segmentDistance
    local real pathLength = 0.0
    if count <= 1 then
        set AC_RT_PATH_LENGTH = 0.0
        set AC_RT_PATH_WAYPOINT_COUNT = count
        return count
    endif
    set anchorX = AC_RT_PATH_WAYPOINT_X[0]
    set anchorY = AC_RT_PATH_WAYPOINT_Y[0]
    loop
        exitwhen readIndex >= count - 1
        set farthest = readIndex + 1
        set endpointX = AC_RT_PATH_WAYPOINT_X[farthest]
        set endpointY = AC_RT_PATH_WAYPOINT_Y[farthest]
        set candidate = readIndex + 2
        loop
            exitwhen candidate >= count
            set candidateX = AC_RT_PATH_WAYPOINT_X[candidate]
            set candidateY = AC_RT_PATH_WAYPOINT_Y[candidate]
            if AC_RT_RouteSegmentClear(anchorX, anchorY, candidateX, candidateY) then
                set farthest = candidate
                set endpointX = candidateX
                set endpointY = candidateY
                set candidate = candidate + 1
            else
                set candidate = count
            endif
        endloop
        set AC_RT_PATH_WAYPOINT_X[outCount] = endpointX
        set AC_RT_PATH_WAYPOINT_Y[outCount] = endpointY
        set dx = endpointX - anchorX
        set dy = endpointY - anchorY
        set segmentDistance = SquareRoot(dx * dx + dy * dy)
        set pathLength = pathLength + segmentDistance
        set anchorX = endpointX
        set anchorY = endpointY
        set readIndex = farthest
        set outCount = outCount + 1
    endloop
    set AC_RT_PATH_LENGTH = pathLength
    set AC_RT_PATH_WAYPOINT_COUNT = outCount
    return outCount
endfunction

function AC_RT_PathAbs takes integer value returns integer
    if value < 0 then
        return -value
    endif
    return value
endfunction

function AC_RT_PathIndex takes integer gridX, integer gridY returns integer
    return (gridY - AC_RT_PATH_MIN_Y) * AC_RT_PATH_WIDTH + (gridX - AC_RT_PATH_MIN_X)
endfunction

function AC_RT_PathEnsureCell takes integer index returns nothing
    if AC_RT_PATH_STAMP[index] != AC_RT_PATH_SEARCH_STAMP then
        set AC_RT_PATH_STAMP[index] = AC_RT_PATH_SEARCH_STAMP
        set AC_RT_PATH_G[index] = 999999
        set AC_RT_PATH_PARENT[index] = -1
        set AC_RT_PATH_STATE[index] = 0
        set AC_RT_PATH_PASSABLE[index] = -1
    endif
endfunction

function AC_RT_PathNextSearchStamp takes nothing returns nothing
    set AC_RT_PATH_SEARCH_STAMP = AC_RT_PATH_SEARCH_STAMP + 1
    if AC_RT_PATH_SEARCH_STAMP <= 0 then
        set AC_RT_PATH_SEARCH_STAMP = 1
    endif
endfunction

function AC_RT_PathCellPassable takes integer gridX, integer gridY returns boolean
    local integer idx
    local real worldX
    local real worldY
    if gridX < AC_RT_PATH_MIN_X or gridX >= AC_RT_PATH_MIN_X + AC_RT_PATH_WIDTH then
        return false
    endif
    if gridY < AC_RT_PATH_MIN_Y or gridY >= AC_RT_PATH_MIN_Y + AC_RT_PATH_HEIGHT then
        return false
    endif
    set idx = AC_RT_PathIndex(gridX, gridY)
    call AC_RT_PathEnsureCell(idx)
    if AC_RT_PATH_PASSABLE[idx] >= 0 then
        return AC_RT_PATH_PASSABLE[idx] == 1
    endif
    set worldX = I2R(gridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    set worldY = I2R(gridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    if AC_RT_TerrainPointClear(worldX, worldY) and not AC_RT_TreeBlocksPoint(worldX, worldY) and not AC_RT_BuildingPointBlocked(worldX, worldY) then
        set AC_RT_PATH_PASSABLE[idx] = 1
        return true
    endif
    set AC_RT_PATH_PASSABLE[idx] = 0
    return false
endfunction

function AC_RT_PathHeuristic takes integer gridX, integer gridY returns integer
    local integer dx = AC_RT_PathAbs(AC_RT_PATH_GOAL_X - gridX)
    local integer dy = AC_RT_PathAbs(AC_RT_PATH_GOAL_Y - gridY)
    if dx > dy then
        return 10 * dy + 14 * (dx - dy)
    endif
    return 10 * dx + 14 * (dy - dx)
endfunction

function AC_RT_PathHeapPush takes integer nodeId, integer score returns nothing
    local integer index
    local integer parent
    if AC_RT_PATH_HEAP_SIZE >= AC_RT_PATH_HEAP_CAP then
        return
    endif
    set AC_RT_PATH_HEAP_SIZE = AC_RT_PATH_HEAP_SIZE + 1
    set index = AC_RT_PATH_HEAP_SIZE
    loop
        exitwhen index <= 1
        set parent = index / 2
        exitwhen AC_RT_PATH_HEAP_F[parent] <= score
        set AC_RT_PATH_HEAP_NODE[index] = AC_RT_PATH_HEAP_NODE[parent]
        set AC_RT_PATH_HEAP_F[index] = AC_RT_PATH_HEAP_F[parent]
        set index = parent
    endloop
    set AC_RT_PATH_HEAP_NODE[index] = nodeId
    set AC_RT_PATH_HEAP_F[index] = score
endfunction

function AC_RT_PathHeapPop takes nothing returns integer
    local integer result = AC_RT_PATH_HEAP_NODE[1]
    local integer lastNode = AC_RT_PATH_HEAP_NODE[AC_RT_PATH_HEAP_SIZE]
    local integer lastScore = AC_RT_PATH_HEAP_F[AC_RT_PATH_HEAP_SIZE]
    local integer index = 1
    local integer child
    set AC_RT_PATH_HEAP_SIZE = AC_RT_PATH_HEAP_SIZE - 1
    if AC_RT_PATH_HEAP_SIZE <= 0 then
        return result
    endif
    loop
        set child = index * 2
        exitwhen child > AC_RT_PATH_HEAP_SIZE
        if child + 1 <= AC_RT_PATH_HEAP_SIZE and AC_RT_PATH_HEAP_F[child + 1] < AC_RT_PATH_HEAP_F[child] then
            set child = child + 1
        endif
        exitwhen AC_RT_PATH_HEAP_F[child] >= lastScore
        set AC_RT_PATH_HEAP_NODE[index] = AC_RT_PATH_HEAP_NODE[child]
        set AC_RT_PATH_HEAP_F[index] = AC_RT_PATH_HEAP_F[child]
        set index = child
    endloop
    set AC_RT_PATH_HEAP_NODE[index] = lastNode
    set AC_RT_PATH_HEAP_F[index] = lastScore
    return result
endfunction

function AC_RT_PathBudgetedLimit takes integer requested returns integer
    if requested > AC_RT_ROUTE_PLAN_NODES_LEFT then
        return AC_RT_ROUTE_PLAN_NODES_LEFT
    endif
    return requested
endfunction

function AC_RT_PathConsumeNodes takes integer explored returns nothing
    set AC_RT_ROUTE_PLAN_NODES_LEFT = AC_RT_ROUTE_PLAN_NODES_LEFT - explored
    if AC_RT_ROUTE_PLAN_NODES_LEFT < 0 then
        set AC_RT_ROUTE_PLAN_NODES_LEFT = 0
    endif
endfunction

function AC_RT_PathFallbackStartNode takes integer startGridX, integer startGridY, real startX, real startY returns integer
    local integer direction = 0
    local integer nextX
    local integer nextY
    local integer preferredNode = -1
    local integer fallbackNode = -1
    local real nextCenterX
    local real nextCenterY
    local real nextDistanceSq
    local real preferredDistanceSq = 999999999.0
    local real fallbackDistanceSq = 999999999.0
    loop
        exitwhen direction >= 8
        set nextX = startGridX + AC_RT_PATH_DIR_X[direction]
        set nextY = startGridY + AC_RT_PATH_DIR_Y[direction]
        if AC_RT_PathCellPassable(nextX, nextY) then
            set nextCenterX = I2R(nextX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
            set nextCenterY = I2R(nextY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
            set nextDistanceSq = (nextCenterX - startX) * (nextCenterX - startX) + (nextCenterY - startY) * (nextCenterY - startY)
            if nextDistanceSq < fallbackDistanceSq then
                set fallbackDistanceSq = nextDistanceSq
                set fallbackNode = AC_RT_PathIndex(nextX, nextY)
            endif
            if not AC_RT_BuildingPointBlocked(nextCenterX, nextCenterY) and nextDistanceSq < preferredDistanceSq then
                set preferredDistanceSq = nextDistanceSq
                set preferredNode = AC_RT_PathIndex(nextX, nextY)
            endif
        endif
        set direction = direction + 1
    endloop
    if preferredNode >= 0 then
        return preferredNode
    endif
    return fallbackNode
endfunction

function AC_RT_AStarInitDirections takes nothing returns nothing
    set AC_RT_PATH_DIR_X[0] = 1
    set AC_RT_PATH_DIR_Y[0] = 0
    set AC_RT_PATH_DIR_COST[0] = 10
    set AC_RT_PATH_DIR_X[1] = 1
    set AC_RT_PATH_DIR_Y[1] = 1
    set AC_RT_PATH_DIR_COST[1] = 14
    set AC_RT_PATH_DIR_X[2] = 0
    set AC_RT_PATH_DIR_Y[2] = 1
    set AC_RT_PATH_DIR_COST[2] = 10
    set AC_RT_PATH_DIR_X[3] = -1
    set AC_RT_PATH_DIR_Y[3] = 1
    set AC_RT_PATH_DIR_COST[3] = 14
    set AC_RT_PATH_DIR_X[4] = -1
    set AC_RT_PATH_DIR_Y[4] = 0
    set AC_RT_PATH_DIR_COST[4] = 10
    set AC_RT_PATH_DIR_X[5] = -1
    set AC_RT_PATH_DIR_Y[5] = -1
    set AC_RT_PATH_DIR_COST[5] = 14
    set AC_RT_PATH_DIR_X[6] = 0
    set AC_RT_PATH_DIR_Y[6] = -1
    set AC_RT_PATH_DIR_COST[6] = 10
    set AC_RT_PATH_DIR_X[7] = 1
    set AC_RT_PATH_DIR_Y[7] = -1
    set AC_RT_PATH_DIR_COST[7] = 14
endfunction

function AC_RT_AStarHeuristic takes integer gridX, integer gridY returns integer
    return AC_RT_PathHeuristic(gridX, gridY)
endfunction

function AC_RT_AStarTrackFallback takes integer gridX, integer gridY returns nothing
    local integer dx = gridX - AC_RT_ASTAR_CLICK_GRID_X
    local integer dy = gridY - AC_RT_ASTAR_CLICK_GRID_Y
    local real worldX
    local real worldY
    local real clickDx
    local real clickDy
    local real distanceSq
    set worldX = I2R(gridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    set worldY = I2R(gridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    set clickDx = worldX - AC_RT_ASTAR_CLICK_X
    set clickDy = worldY - AC_RT_ASTAR_CLICK_Y
    set distanceSq = clickDx * clickDx + clickDy * clickDy
    if distanceSq < AC_RT_ASTAR_PARTIAL_DISTANCE_SQ then
        set AC_RT_ASTAR_PARTIAL_DISTANCE_SQ = distanceSq
        set AC_RT_ASTAR_PARTIAL_NODE = AC_RT_PathIndex(gridX, gridY)
    endif
    if GetTerrainCliffLevel(worldX, worldY) != AC_RT_ASTAR_CLICK_LAYER then
        return
    endif
    if dx * dx + dy * dy > AC_RT_PATH_FALLBACK_GOAL_CELLS * AC_RT_PATH_FALLBACK_GOAL_CELLS then
        return
    endif
    if distanceSq < AC_RT_ASTAR_FALLBACK_DISTANCE then
        set AC_RT_ASTAR_FALLBACK_DISTANCE = distanceSq
        set AC_RT_ASTAR_FALLBACK_NODE = AC_RT_PathIndex(gridX, gridY)
    endif
endfunction

function AC_RT_AStarFallbackReady takes integer explored returns boolean
    local real earlyDistance
    if AC_RT_ASTAR_FALLBACK_NODE < 0 then
        return false
    endif
    set earlyDistance = AC_RT_PATH_FALLBACK_EARLY_DISTANCE
    if AC_RT_ASTAR_FALLBACK_DISTANCE > earlyDistance * earlyDistance then
        return false
    endif
    if AC_RT_ASTAR_CURRENT_MARGIN >= AC_RT_PATH_RETRY2_BOUND_MARGIN then
        return explored >= AC_RT_PATH_FALLBACK_EARLY_NODES
    endif
    if AC_RT_ASTAR_CURRENT_MARGIN >= AC_RT_PATH_RETRY_BOUND_MARGIN then
        return explored >= AC_RT_PATH_RETRY_FALLBACK_EARLY_NODES
    endif
    return false
endfunction

function AC_RT_AStarChooseOuterMargin takes integer startGridX, integer startGridY, integer goalGridX, integer goalGridY, integer requested returns integer
    local integer margin = requested
    local integer diffX = AC_RT_PathAbs(goalGridX - startGridX)
    local integer diffY = AC_RT_PathAbs(goalGridY - startGridY)
    local integer width
    local integer height
    loop
        exitwhen margin < 0
        set width = diffX + margin * 2 + 1
        set height = diffY + margin * 2 + 1
        if width * height <= AC_RT_PATH_MAX_CELLS then
            return margin
        endif
        set margin = margin - 1
    endloop
    return -1
endfunction

function AC_RT_AStarMinGrid takes integer a, integer b returns integer
    if a < b then
        return a
    endif
    return b
endfunction

function AC_RT_AStarMaxGrid takes integer a, integer b returns integer
    if a > b then
        return a
    endif
    return b
endfunction

function AC_RT_AStarApplyLogicalBounds takes integer startGridX, integer startGridY, integer goalGridX, integer goalGridY, integer margin returns nothing
    if startGridX < goalGridX then
        set AC_RT_ASTAR_BOUND_MIN_X = startGridX - margin
        set AC_RT_ASTAR_BOUND_MAX_X = goalGridX + margin
    else
        set AC_RT_ASTAR_BOUND_MIN_X = goalGridX - margin
        set AC_RT_ASTAR_BOUND_MAX_X = startGridX + margin
    endif
    if startGridY < goalGridY then
        set AC_RT_ASTAR_BOUND_MIN_Y = startGridY - margin
        set AC_RT_ASTAR_BOUND_MAX_Y = goalGridY + margin
    else
        set AC_RT_ASTAR_BOUND_MIN_Y = goalGridY - margin
        set AC_RT_ASTAR_BOUND_MAX_Y = startGridY + margin
    endif
    if AC_RT_ASTAR_BOUND_MIN_X < AC_RT_ASTAR_OUTER_MIN_X then
        set AC_RT_ASTAR_BOUND_MIN_X = AC_RT_ASTAR_OUTER_MIN_X
    endif
    if AC_RT_ASTAR_BOUND_MAX_X > AC_RT_ASTAR_OUTER_MAX_X then
        set AC_RT_ASTAR_BOUND_MAX_X = AC_RT_ASTAR_OUTER_MAX_X
    endif
    if AC_RT_ASTAR_BOUND_MIN_Y < AC_RT_ASTAR_OUTER_MIN_Y then
        set AC_RT_ASTAR_BOUND_MIN_Y = AC_RT_ASTAR_OUTER_MIN_Y
    endif
    if AC_RT_ASTAR_BOUND_MAX_Y > AC_RT_ASTAR_OUTER_MAX_Y then
        set AC_RT_ASTAR_BOUND_MAX_Y = AC_RT_ASTAR_OUTER_MAX_Y
    endif
    set AC_RT_ASTAR_CURRENT_MARGIN = margin
endfunction

function AC_RT_AStarSelectSnappedGoal takes real targetX, real targetY, integer snapRadius returns boolean
    local integer centerGridX = AC_RT_PathFloor(targetX / I2R(AC_RT_PATH_CELL_SIZE))
    local integer centerGridY = AC_RT_PathFloor(targetY / I2R(AC_RT_PATH_CELL_SIZE))
    local integer targetLayer = GetTerrainCliffLevel(targetX, targetY)
    local integer offsetX = -snapRadius
    local integer offsetY
    local integer gridX
    local integer gridY
    local integer layer
    local integer bestGridX = 0
    local integer bestGridY = 0
    local real worldX
    local real worldY
    local real dx
    local real dy
    local real distanceSq
    local real bestDistanceSq = 999999999.0
    local boolean found = false
    loop
        exitwhen offsetX > snapRadius
        set offsetY = -snapRadius
        loop
            exitwhen offsetY > snapRadius
            if offsetX * offsetX + offsetY * offsetY <= snapRadius * snapRadius then
                set gridX = centerGridX + offsetX
                set gridY = centerGridY + offsetY
                if AC_RT_PathCellPassable(gridX, gridY) then
                    set worldX = I2R(gridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
                    set worldY = I2R(gridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
                    set layer = GetTerrainCliffLevel(worldX, worldY)
                    if layer == targetLayer then
                        set dx = worldX - targetX
                        set dy = worldY - targetY
                        set distanceSq = dx * dx + dy * dy
                        if distanceSq < bestDistanceSq then
                            set bestDistanceSq = distanceSq
                            set bestGridX = gridX
                            set bestGridY = gridY
                            set found = true
                        endif
                    endif
                endif
            endif
            set offsetY = offsetY + 1
        endloop
        set offsetX = offsetX + 1
    endloop
    if not found then
        return false
    endif
    set AC_RT_ASTAR_GOAL_GRID_X = bestGridX
    set AC_RT_ASTAR_GOAL_GRID_Y = bestGridY
    set AC_RT_ASTAR_TARGET_X = I2R(bestGridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    set AC_RT_ASTAR_TARGET_Y = I2R(bestGridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    return true
endfunction

function AC_RT_AStarFinishInitialization takes nothing returns nothing
    local integer goalGridX = AC_RT_ASTAR_GOAL_GRID_X
    local integer goalGridY = AC_RT_ASTAR_GOAL_GRID_Y
    local integer startGridX = AC_RT_ASTAR_START_GRID_X
    local integer startGridY = AC_RT_ASTAR_START_GRID_Y
    local integer snapRadius = AC_RT_ASTAR_REQUEST_SNAP_RADIUS
    local integer startNode = -1
    local integer goalNode
    call AC_RT_AStarInitDirections()
    if AC_RT_ASTAR_TARGET_BLOCKED or not AC_RT_PathCellPassable(goalGridX, goalGridY) then
        if snapRadius <= 0 then
            set AC_RT_PATH_FAILURE = 3
            set AC_RT_ASTAR_STATUS = 2
            return
        endif
        if not AC_RT_AStarSelectSnappedGoal(AC_RT_ASTAR_CLICK_X, AC_RT_ASTAR_CLICK_Y, snapRadius) then
            set AC_RT_PATH_FAILURE = 3
            set AC_RT_ASTAR_STATUS = 2
            return
        endif
        set goalGridX = AC_RT_ASTAR_GOAL_GRID_X
        set goalGridY = AC_RT_ASTAR_GOAL_GRID_Y
        set AC_RT_ASTAR_SNAP_RADIUS = snapRadius
    endif
    call AC_RT_AStarApplyLogicalBounds(startGridX, startGridY, goalGridX, goalGridY, AC_RT_PATH_BOUND_MARGIN)
    set AC_RT_PATH_GOAL_X = goalGridX
    set AC_RT_PATH_GOAL_Y = goalGridY
    set goalNode = AC_RT_PathIndex(goalGridX, goalGridY)
    call AC_RT_PathEnsureCell(goalNode)
    if AC_RT_PathCellPassable(startGridX, startGridY) then
        set startNode = AC_RT_PathIndex(startGridX, startGridY)
    else
        set startNode = AC_RT_PathFallbackStartNode(startGridX, startGridY, AC_RT_ASTAR_START_X, AC_RT_ASTAR_START_Y)
    endif
    if startNode < 0 then
        set AC_RT_PATH_FAILURE = 4
        set AC_RT_ASTAR_STATUS = 2
        return
    endif
    call AC_RT_PathEnsureCell(startNode)
    set AC_RT_ASTAR_START_NODE = startNode
    set AC_RT_ASTAR_GOAL_NODE = goalNode
    set AC_RT_PATH_HEAP_SIZE = 0
    set AC_RT_PATH_G[startNode] = 0
    set AC_RT_PATH_PARENT[startNode] = -1
    set AC_RT_PATH_STATE[startNode] = 1
    call AC_RT_PathHeapPush(startNode, AC_RT_AStarHeuristic(startGridX, startGridY))
    set AC_RT_ASTAR_STATUS = 0
endfunction

function AC_RT_AStarBeginExact takes real startX, real startY, real targetX, real targetY, integer boundMargin, integer snapRadius, integer maxNodes returns nothing
    local integer startGridX = AC_RT_PathFloor(startX / I2R(AC_RT_PATH_CELL_SIZE))
    local integer startGridY = AC_RT_PathFloor(startY / I2R(AC_RT_PATH_CELL_SIZE))
    local integer goalGridX = AC_RT_PathFloor(targetX / I2R(AC_RT_PATH_CELL_SIZE))
    local integer goalGridY = AC_RT_PathFloor(targetY / I2R(AC_RT_PATH_CELL_SIZE))
    local integer outerRequest
    local integer outerMargin
    local real segmentDistance
    local boolean targetTerrainBlocked
    if boundMargin < AC_RT_PATH_BOUND_MARGIN then
        set boundMargin = AC_RT_PATH_BOUND_MARGIN
    endif
    set outerRequest = boundMargin
    if snapRadius > outerRequest then
        set outerRequest = snapRadius
    endif
    if AC_RT_PATH_RETRY2_BOUND_MARGIN > outerRequest then
        set outerRequest = AC_RT_PATH_RETRY2_BOUND_MARGIN
    endif
    set outerMargin = AC_RT_AStarChooseOuterMargin(startGridX, startGridY, goalGridX, goalGridY, outerRequest)
    if outerMargin < 0 then
        set AC_RT_PATH_FAILURE = 2
        set AC_RT_ASTAR_STATUS = 2
        return
    endif
    set AC_RT_ASTAR_OUTER_MARGIN = outerMargin
    set AC_RT_ASTAR_OUTER_MIN_X = AC_RT_AStarMinGrid(startGridX, goalGridX) - outerMargin
    set AC_RT_ASTAR_OUTER_MAX_X = AC_RT_AStarMaxGrid(startGridX, goalGridX) + outerMargin
    set AC_RT_ASTAR_OUTER_MIN_Y = AC_RT_AStarMinGrid(startGridY, goalGridY) - outerMargin
    set AC_RT_ASTAR_OUTER_MAX_Y = AC_RT_AStarMaxGrid(startGridY, goalGridY) + outerMargin
    set AC_RT_PATH_MIN_X = AC_RT_ASTAR_OUTER_MIN_X
    set AC_RT_PATH_MIN_Y = AC_RT_ASTAR_OUTER_MIN_Y
    set AC_RT_PATH_WIDTH = AC_RT_ASTAR_OUTER_MAX_X - AC_RT_ASTAR_OUTER_MIN_X + 1
    set AC_RT_PATH_HEIGHT = AC_RT_ASTAR_OUTER_MAX_Y - AC_RT_ASTAR_OUTER_MIN_Y + 1
    if AC_RT_PATH_WIDTH * AC_RT_PATH_HEIGHT > AC_RT_PATH_MAX_CELLS then
        set AC_RT_PATH_FAILURE = 2
        set AC_RT_ASTAR_STATUS = 2
        return
    endif
    call AC_RT_PathNextSearchStamp()
    set AC_RT_ASTAR_STATUS = 0
    set AC_RT_ASTAR_EXPLORED = 0
    set AC_RT_ASTAR_MAX_NODES = maxNodes
    set AC_RT_ASTAR_EXPANSION_COUNT = 0
    set AC_RT_ASTAR_START_X = startX
    set AC_RT_ASTAR_START_Y = startY
    set AC_RT_ASTAR_TARGET_X = targetX
    set AC_RT_ASTAR_TARGET_Y = targetY
    set AC_RT_ASTAR_START_GRID_X = startGridX
    set AC_RT_ASTAR_START_GRID_Y = startGridY
    set AC_RT_ASTAR_CLICK_X = targetX
    set AC_RT_ASTAR_CLICK_Y = targetY
    set AC_RT_ASTAR_CLICK_GRID_X = goalGridX
    set AC_RT_ASTAR_CLICK_GRID_Y = goalGridY
    set AC_RT_ASTAR_CLICK_LAYER = GetTerrainCliffLevel(targetX, targetY)
    set AC_RT_ASTAR_FALLBACK_DISTANCE = 999999999.0
    set AC_RT_ASTAR_FALLBACK_NODE = -1
    set AC_RT_ASTAR_PARTIAL_DISTANCE_SQ = 999999999.0
    set AC_RT_ASTAR_PARTIAL_NODE = -1
    set AC_RT_ASTAR_START_CLICK_DISTANCE = SquareRoot((targetX - startX) * (targetX - startX) + (targetY - startY) * (targetY - startY))
    set AC_RT_ASTAR_GOAL_GRID_X = goalGridX
    set AC_RT_ASTAR_GOAL_GRID_Y = goalGridY
    set AC_RT_ASTAR_SNAP_RADIUS = 0
    set AC_RT_ASTAR_REQUEST_SNAP_RADIUS = snapRadius
    set AC_RT_ASTAR_START_NODE = -1
    set AC_RT_ASTAR_GOAL_NODE = -1
    set AC_RT_PATH_FAILURE = 0
    set AC_RT_PATH_EXPLORED = 0
    set AC_RT_PATH_LENGTH = 0.0
    set AC_RT_PATH_WAYPOINT_COUNT = 0
    set AC_RT_PLAN_OWNER = 1
    set targetTerrainBlocked = IsTerrainPathable(targetX, targetY, PATHING_TYPE_WALKABILITY)
    set AC_RT_ASTAR_TARGET_BLOCKED = targetTerrainBlocked
    set segmentDistance = SquareRoot((targetX - startX) * (targetX - startX) + (targetY - startY) * (targetY - startY))
    if not targetTerrainBlocked and AC_RT_RouteSegmentClear(startX, startY, targetX, targetY) then
        set AC_RT_PATH_MIN_X = startGridX
        set AC_RT_PATH_MIN_Y = startGridY
        set AC_RT_PATH_WIDTH = 1
        set AC_RT_PATH_HEIGHT = 1
        set AC_RT_PATH_LENGTH = segmentDistance
        set AC_RT_PATH_WAYPOINT_X[0] = startX
        set AC_RT_PATH_WAYPOINT_Y[0] = startY
        if segmentDistance > 0.5 then
            set AC_RT_PATH_WAYPOINT_X[1] = targetX
            set AC_RT_PATH_WAYPOINT_Y[1] = targetY
            set AC_RT_PATH_WAYPOINT_COUNT = 2
        else
            set AC_RT_PATH_WAYPOINT_COUNT = 1
        endif
        set AC_RT_ASTAR_STATUS = 1
        return
    endif
    call AC_RT_AStarFinishInitialization()
endfunction

function AC_RT_AStarNeighborPassable takes integer gridX, integer gridY returns boolean
    if gridX < AC_RT_ASTAR_BOUND_MIN_X or gridX > AC_RT_ASTAR_BOUND_MAX_X or gridY < AC_RT_ASTAR_BOUND_MIN_Y or gridY > AC_RT_ASTAR_BOUND_MAX_Y then
        return false
    endif
    return AC_RT_PathCellPassable(gridX, gridY)
endfunction

function AC_RT_AStarRelaxNeighbors takes integer current, integer currentX, integer currentY returns nothing
    local integer direction = 0
    local integer dirX
    local integer dirY
    local integer dirCost
    local integer nextX
    local integer nextY
    local integer nextIndex
    local integer tentative
    local boolean passEast = AC_RT_AStarNeighborPassable(currentX + 1, currentY)
    local boolean passWest = AC_RT_AStarNeighborPassable(currentX - 1, currentY)
    local boolean passNorth = AC_RT_AStarNeighborPassable(currentX, currentY + 1)
    local boolean passSouth = AC_RT_AStarNeighborPassable(currentX, currentY - 1)
    local boolean neighborPassable
    local boolean cornerBlocked
    loop
        exitwhen direction >= 8
        set dirX = AC_RT_PATH_DIR_X[direction]
        set dirY = AC_RT_PATH_DIR_Y[direction]
        set dirCost = AC_RT_PATH_DIR_COST[direction]
        set nextX = currentX + dirX
        set nextY = currentY + dirY
        if direction == 0 then
            set neighborPassable = passEast
        elseif direction == 2 then
            set neighborPassable = passNorth
        elseif direction == 4 then
            set neighborPassable = passWest
        elseif direction == 6 then
            set neighborPassable = passSouth
        else
            set neighborPassable = AC_RT_AStarNeighborPassable(nextX, nextY)
        endif
        if neighborPassable then
            set cornerBlocked = false
            if dirCost == 14 then
                if direction == 1 then
                    set cornerBlocked = not passEast or not passNorth
                elseif direction == 3 then
                    set cornerBlocked = not passWest or not passNorth
                elseif direction == 5 then
                    set cornerBlocked = not passWest or not passSouth
                else
                    set cornerBlocked = not passEast or not passSouth
                endif
            endif
            if not cornerBlocked then
                set nextIndex = AC_RT_PathIndex(nextX, nextY)
                call AC_RT_PathEnsureCell(nextIndex)
                set tentative = AC_RT_PATH_G[current] + dirCost
                if AC_RT_PATH_STATE[nextIndex] != 2 and tentative < AC_RT_PATH_G[nextIndex] then
                    set AC_RT_PATH_G[nextIndex] = tentative
                    set AC_RT_PATH_PARENT[nextIndex] = current
                    set AC_RT_PATH_STATE[nextIndex] = 1
                    call AC_RT_PathHeapPush(nextIndex, tentative + AC_RT_AStarHeuristic(nextX, nextY))
                endif
            endif
        endif
        set direction = direction + 1
    endloop
endfunction

function AC_RT_AStarExpandBounds takes nothing returns boolean
    local integer oldMinX = AC_RT_ASTAR_BOUND_MIN_X
    local integer oldMaxX = AC_RT_ASTAR_BOUND_MAX_X
    local integer oldMinY = AC_RT_ASTAR_BOUND_MIN_Y
    local integer oldMaxY = AC_RT_ASTAR_BOUND_MAX_Y
    local integer newMinX = oldMinX
    local integer newMaxX = oldMaxX
    local integer newMinY = oldMinY
    local integer newMaxY = oldMaxY
    local integer x
    local integer y
    local integer index
    local boolean expanded = false
    if oldMinX > AC_RT_ASTAR_OUTER_MIN_X then
        set newMinX = AC_RT_AStarMaxGrid(oldMinX - AC_RT_PATH_BOUND_MARGIN, AC_RT_ASTAR_OUTER_MIN_X)
        set expanded = true
    endif
    if oldMaxX < AC_RT_ASTAR_OUTER_MAX_X then
        set newMaxX = AC_RT_AStarMinGrid(oldMaxX + AC_RT_PATH_BOUND_MARGIN, AC_RT_ASTAR_OUTER_MAX_X)
        set expanded = true
    endif
    if oldMinY > AC_RT_ASTAR_OUTER_MIN_Y then
        set newMinY = AC_RT_AStarMaxGrid(oldMinY - AC_RT_PATH_BOUND_MARGIN, AC_RT_ASTAR_OUTER_MIN_Y)
        set expanded = true
    endif
    if oldMaxY < AC_RT_ASTAR_OUTER_MAX_Y then
        set newMaxY = AC_RT_AStarMinGrid(oldMaxY + AC_RT_PATH_BOUND_MARGIN, AC_RT_ASTAR_OUTER_MAX_Y)
        set expanded = true
    endif
    if not expanded then
        return false
    endif
    set AC_RT_ASTAR_BOUND_MIN_X = newMinX
    set AC_RT_ASTAR_BOUND_MAX_X = newMaxX
    set AC_RT_ASTAR_BOUND_MIN_Y = newMinY
    set AC_RT_ASTAR_BOUND_MAX_Y = newMaxY
    if AC_RT_ASTAR_CURRENT_MARGIN + AC_RT_PATH_BOUND_MARGIN > AC_RT_ASTAR_OUTER_MARGIN then
        set AC_RT_ASTAR_CURRENT_MARGIN = AC_RT_ASTAR_OUTER_MARGIN
    else
        set AC_RT_ASTAR_CURRENT_MARGIN = AC_RT_ASTAR_CURRENT_MARGIN + AC_RT_PATH_BOUND_MARGIN
    endif
    set AC_RT_ASTAR_EXPANSION_COUNT = AC_RT_ASTAR_EXPANSION_COUNT + 1
    set x = oldMinX
    loop
        exitwhen x > oldMaxX
        set index = AC_RT_PathIndex(x, oldMinY)
        call AC_RT_PathEnsureCell(index)
        if AC_RT_PATH_STATE[index] == 2 then
            call AC_RT_AStarRelaxNeighbors(index, x, oldMinY)
        endif
        if oldMaxY != oldMinY then
            set index = AC_RT_PathIndex(x, oldMaxY)
            call AC_RT_PathEnsureCell(index)
            if AC_RT_PATH_STATE[index] == 2 then
                call AC_RT_AStarRelaxNeighbors(index, x, oldMaxY)
            endif
        endif
        set x = x + 1
    endloop
    set y = oldMinY + 1
    loop
        exitwhen y >= oldMaxY
        set index = AC_RT_PathIndex(oldMinX, y)
        call AC_RT_PathEnsureCell(index)
        if AC_RT_PATH_STATE[index] == 2 then
            call AC_RT_AStarRelaxNeighbors(index, oldMinX, y)
        endif
        if oldMaxX != oldMinX then
            set index = AC_RT_PathIndex(oldMaxX, y)
            call AC_RT_PathEnsureCell(index)
            if AC_RT_PATH_STATE[index] == 2 then
                call AC_RT_AStarRelaxNeighbors(index, oldMaxX, y)
            endif
        endif
        set y = y + 1
    endloop
    call AC_RT_LogRoute("event=BOUND_EXPAND margin=" + I2S(AC_RT_ASTAR_CURRENT_MARGIN) + " grid=" + I2S(newMinX) + "," + I2S(newMinY) + " " + I2S(newMaxX - newMinX + 1) + "x" + I2S(newMaxY - newMinY + 1) + " explored=" + I2S(AC_RT_ASTAR_EXPLORED))
    return true
endfunction

function AC_RT_AStarStepExact takes integer sliceNodes returns integer
    local integer steps = 0
    local integer explored = AC_RT_ASTAR_EXPLORED
    local integer current
    local integer currentX
    local integer currentY
    local boolean found = false
    if AC_RT_ASTAR_STATUS != 0 then
        return AC_RT_ASTAR_STATUS
    endif
    loop
        exitwhen steps >= sliceNodes or AC_RT_PATH_HEAP_SIZE <= 0 or explored >= AC_RT_ASTAR_MAX_NODES or found
        set current = AC_RT_PathHeapPop()
        set steps = steps + 1
        call AC_RT_PathEnsureCell(current)
        if AC_RT_PATH_STATE[current] != 2 then
            set AC_RT_PATH_STATE[current] = 2
            set currentX = ModuloInteger(current, AC_RT_PATH_WIDTH) + AC_RT_PATH_MIN_X
            set currentY = current / AC_RT_PATH_WIDTH + AC_RT_PATH_MIN_Y
            call AC_RT_AStarTrackFallback(currentX, currentY)
            if current == AC_RT_ASTAR_GOAL_NODE then
                set found = true
            else
                set explored = explored + 1
                call AC_RT_AStarRelaxNeighbors(current, currentX, currentY)
            endif
        endif
    endloop
    set AC_RT_ASTAR_EXPLORED = explored
    set AC_RT_PATH_EXPLORED = explored
    if found then
        set AC_RT_ASTAR_STATUS = 3
        return 3
    endif
    if AC_RT_AStarFallbackReady(explored) then
        set AC_RT_ASTAR_STATUS = 4
        return 4
    endif
    if AC_RT_PATH_HEAP_SIZE <= 0 and explored < AC_RT_ASTAR_MAX_NODES and AC_RT_AStarExpandBounds() then
        return 0
    endif
    if AC_RT_PATH_HEAP_SIZE <= 0 or explored >= AC_RT_ASTAR_MAX_NODES then
        if explored >= AC_RT_ASTAR_MAX_NODES then
            set AC_RT_PATH_FAILURE = 9
        else
            set AC_RT_PATH_FAILURE = 5
        endif
        set AC_RT_ASTAR_STATUS = 2
        return 2
    endif
    return 0
endfunction

function AC_RT_AStarFinalizeExact takes nothing returns integer
    local integer current = AC_RT_ASTAR_GOAL_NODE
    local integer count = 0
    local integer index
    local integer swapX
    local integer swapY
    local integer compCount
    local integer prevDx
    local integer prevDy
    local integer nextDx
    local integer nextDy
    local integer waypointCount = 0
    local real lastWaypointX
    local real lastWaypointY
    local real candidateWaypointX
    local real candidateWaypointY
    local real segmentDistance
    if AC_RT_ASTAR_STATUS != 3 then
        set AC_RT_ASTAR_STATUS = 2
        return 0
    endif
    loop
        exitwhen current < 0 or count >= AC_RT_ASTAR_MAX_NODES
        call AC_RT_PathEnsureCell(current)
        set AC_RT_PATH_RESULT_X[count] = ModuloInteger(current, AC_RT_PATH_WIDTH) + AC_RT_PATH_MIN_X
        set AC_RT_PATH_RESULT_Y[count] = current / AC_RT_PATH_WIDTH + AC_RT_PATH_MIN_Y
        set current = AC_RT_PATH_PARENT[current]
        set count = count + 1
    endloop
    if count <= 0 then
        set AC_RT_PATH_FAILURE = 6
        set AC_RT_ASTAR_STATUS = 2
        return 0
    endif
    set index = 0
    set current = count - 1
    loop
        exitwhen index >= current
        set swapX = AC_RT_PATH_RESULT_X[index]
        set swapY = AC_RT_PATH_RESULT_Y[index]
        set AC_RT_PATH_RESULT_X[index] = AC_RT_PATH_RESULT_X[current]
        set AC_RT_PATH_RESULT_Y[index] = AC_RT_PATH_RESULT_Y[current]
        set AC_RT_PATH_RESULT_X[current] = swapX
        set AC_RT_PATH_RESULT_Y[current] = swapY
        set index = index + 1
        set current = current - 1
    endloop
    set compCount = 0
    set AC_RT_PATH_COMP_X[compCount] = AC_RT_PATH_RESULT_X[0]
    set AC_RT_PATH_COMP_Y[compCount] = AC_RT_PATH_RESULT_Y[0]
    set compCount = compCount + 1
    set index = 1
    loop
        exitwhen index >= count - 1
        set prevDx = AC_RT_PATH_RESULT_X[index] - AC_RT_PATH_RESULT_X[index - 1]
        set prevDy = AC_RT_PATH_RESULT_Y[index] - AC_RT_PATH_RESULT_Y[index - 1]
        set nextDx = AC_RT_PATH_RESULT_X[index + 1] - AC_RT_PATH_RESULT_X[index]
        set nextDy = AC_RT_PATH_RESULT_Y[index + 1] - AC_RT_PATH_RESULT_Y[index]
        if prevDx != nextDx or prevDy != nextDy then
            set AC_RT_PATH_COMP_X[compCount] = AC_RT_PATH_RESULT_X[index]
            set AC_RT_PATH_COMP_Y[compCount] = AC_RT_PATH_RESULT_Y[index]
            set compCount = compCount + 1
        endif
        set index = index + 1
    endloop
    if count > 1 then
        set AC_RT_PATH_COMP_X[compCount] = AC_RT_PATH_RESULT_X[count - 1]
        set AC_RT_PATH_COMP_Y[compCount] = AC_RT_PATH_RESULT_Y[count - 1]
        set compCount = compCount + 1
    endif
    set waypointCount = 0
    set AC_RT_PATH_LENGTH = 0.0
    set lastWaypointX = AC_RT_ASTAR_START_X
    set lastWaypointY = AC_RT_ASTAR_START_Y
    set AC_RT_PATH_WAYPOINT_X[waypointCount] = AC_RT_ASTAR_START_X
    set AC_RT_PATH_WAYPOINT_Y[waypointCount] = AC_RT_ASTAR_START_Y
    set waypointCount = waypointCount + 1
    set index = 0
    loop
        exitwhen index >= compCount
        set candidateWaypointX = I2R(AC_RT_PATH_COMP_X[index] * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
        set candidateWaypointY = I2R(AC_RT_PATH_COMP_Y[index] * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
        set segmentDistance = SquareRoot((candidateWaypointX - lastWaypointX) * (candidateWaypointX - lastWaypointX) + (candidateWaypointY - lastWaypointY) * (candidateWaypointY - lastWaypointY))
        if segmentDistance > 0.5 then
            set AC_RT_PATH_WAYPOINT_X[waypointCount] = candidateWaypointX
            set AC_RT_PATH_WAYPOINT_Y[waypointCount] = candidateWaypointY
            set waypointCount = waypointCount + 1
            set AC_RT_PATH_LENGTH = AC_RT_PATH_LENGTH + segmentDistance
            set lastWaypointX = candidateWaypointX
            set lastWaypointY = candidateWaypointY
        endif
        set index = index + 1
    endloop
    if RAbsBJ(AC_RT_ASTAR_TARGET_X - lastWaypointX) > 1.0 or RAbsBJ(AC_RT_ASTAR_TARGET_Y - lastWaypointY) > 1.0 then
        set segmentDistance = SquareRoot((AC_RT_ASTAR_TARGET_X - lastWaypointX) * (AC_RT_ASTAR_TARGET_X - lastWaypointX) + (AC_RT_ASTAR_TARGET_Y - lastWaypointY) * (AC_RT_ASTAR_TARGET_Y - lastWaypointY))
        set AC_RT_PATH_WAYPOINT_X[waypointCount] = AC_RT_ASTAR_TARGET_X
        set AC_RT_PATH_WAYPOINT_Y[waypointCount] = AC_RT_ASTAR_TARGET_Y
        set waypointCount = waypointCount + 1
        set AC_RT_PATH_LENGTH = AC_RT_PATH_LENGTH + segmentDistance
    endif
    set AC_RT_PATH_FAILURE = 0
    set waypointCount = AC_RT_PathSimplifyWaypoints(waypointCount)
    set AC_RT_ASTAR_STATUS = 1
    return waypointCount
endfunction

function AC_RT_AStarUseReachableFallback takes nothing returns integer
    local integer fallbackNode = AC_RT_ASTAR_FALLBACK_NODE
    local integer gridX
    local integer gridY
    if fallbackNode < 0 then
        return 0
    endif
    set gridX = ModuloInteger(fallbackNode, AC_RT_PATH_WIDTH) + AC_RT_PATH_MIN_X
    set gridY = fallbackNode / AC_RT_PATH_WIDTH + AC_RT_PATH_MIN_Y
    set AC_RT_ASTAR_GOAL_GRID_X = gridX
    set AC_RT_ASTAR_GOAL_GRID_Y = gridY
    set AC_RT_ASTAR_TARGET_X = I2R(gridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    set AC_RT_ASTAR_TARGET_Y = I2R(gridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    set AC_RT_ASTAR_GOAL_NODE = fallbackNode
    set AC_RT_ASTAR_STATUS = 3
    return AC_RT_AStarFinalizeExact()
endfunction

function AC_RT_AStarCurrentPartialGain takes nothing returns real
    local real remainingDistance
    local real gain
    if AC_RT_ASTAR_PARTIAL_NODE < 0 or AC_RT_ASTAR_START_CLICK_DISTANCE <= 0.5 then
        return 0.0
    endif
    set remainingDistance = SquareRoot(AC_RT_ASTAR_PARTIAL_DISTANCE_SQ)
    set gain = AC_RT_ASTAR_START_CLICK_DISTANCE - remainingDistance
    if gain < 0.0 then
        return 0.0
    endif
    return gain
endfunction

function AC_RT_RoutePersistCurrentPartial takes nothing returns boolean
    local integer partialNode = AC_RT_ASTAR_PARTIAL_NODE
    local integer gridX
    local integer gridY
    local integer count
    local real gain = AC_RT_AStarCurrentPartialGain()
    if partialNode < 0 or gain <= AC_RT_PLAN_BEST_PARTIAL_GAIN + 0.5 then
        return false
    endif
    set gridX = ModuloInteger(partialNode, AC_RT_PATH_WIDTH) + AC_RT_PATH_MIN_X
    set gridY = partialNode / AC_RT_PATH_WIDTH + AC_RT_PATH_MIN_Y
    set AC_RT_ASTAR_GOAL_GRID_X = gridX
    set AC_RT_ASTAR_GOAL_GRID_Y = gridY
    set AC_RT_ASTAR_TARGET_X = I2R(gridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    set AC_RT_ASTAR_TARGET_Y = I2R(gridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
    set AC_RT_ASTAR_GOAL_NODE = partialNode
    set AC_RT_ASTAR_STATUS = 3
    set count = AC_RT_AStarFinalizeExact()
    if count <= 1 then
        return false
    endif
    call AC_RT_RouteResetPath()
    call AC_RT_RouteAppendPlan()
    if AC_RT_ROUTE_PATH_COUNT <= 1 then
        return false
    endif
    set AC_RT_PLAN_BEST_PARTIAL_GAIN = gain
    return true
endfunction

function AC_RT_RoutePlanBestPartialGain takes nothing returns real
    local real currentGain = AC_RT_AStarCurrentPartialGain()
    return RMaxBJ(currentGain, AC_RT_PLAN_BEST_PARTIAL_GAIN)
endfunction

function AC_RT_RoutePrepareBestPartialFallback takes timer job, string reason returns boolean
    local integer timerId = GetHandleId(job)
    local real chargeDistance = LoadReal(AC_RT_CHARGE_HT, timerId, 7)
    local real clickX = LoadReal(AC_RT_CHARGE_HT, timerId, 30)
    local real clickY = LoadReal(AC_RT_CHARGE_HT, timerId, 31)
    local real lastX
    local real lastY
    local real firstX
    local real firstY
    local real dx
    local real dy
    local real distance
    local real firstAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 33)
    local real lastAngle = firstAngle
    local real targetAngle = firstAngle
    local integer index
    local boolean pathToTarget = false
    if AC_RT_ASTAR_STATUS == 0 then
        return false
    endif
    call AC_RT_RoutePersistCurrentPartial()
    if AC_RT_PLAN_BEST_PARTIAL_GAIN < AC_RT_PATH_PARTIAL_MIN_GAIN or AC_RT_ROUTE_PATH_COUNT <= 1 then
        return false
    endif
    call AC_RT_RouteTruncatePath(chargeDistance)
    if AC_RT_ROUTE_PATH_COUNT <= 1 then
        return false
    endif
    set lastX = AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT - 1]
    set lastY = AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT - 1]
    set dx = clickX - lastX
    set dy = clickY - lastY
    set distance = SquareRoot(dx * dx + dy * dy)
    if distance <= 0.5 then
        set pathToTarget = true
    elseif AC_RT_ROUTE_PATH_LENGTH + distance <= chargeDistance + 0.5 and AC_RT_RouteSegmentClear(lastX, lastY, clickX, clickY) then
        call AC_RT_RouteAppendPoint(clickX, clickY)
        set pathToTarget = true
    endif
    set index = 0
    loop
        exitwhen index >= AC_RT_ROUTE_PATH_COUNT
        set AC_RT_PATH_WAYPOINT_X[index] = AC_RT_ROUTE_PATH_X[index]
        set AC_RT_PATH_WAYPOINT_Y[index] = AC_RT_ROUTE_PATH_Y[index]
        set index = index + 1
    endloop
    set AC_RT_PATH_WAYPOINT_COUNT = AC_RT_ROUTE_PATH_COUNT
    set AC_RT_PATH_LENGTH = AC_RT_ROUTE_PATH_LENGTH
    if AC_RT_ROUTE_PATH_COUNT > 1 then
        set firstX = AC_RT_ROUTE_PATH_X[1]
        set firstY = AC_RT_ROUTE_PATH_Y[1]
        set dx = firstX - AC_RT_PLAN_START_X
        set dy = firstY - AC_RT_PLAN_START_Y
        if dx * dx + dy * dy > 0.25 then
            set firstAngle = Atan2(dy, dx)
        endif
        set dx = AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT - 1] - AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT - 2]
        set dy = AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT - 1] - AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT - 2]
        if dx * dx + dy * dy > 0.25 then
            set lastAngle = Atan2(dy, dx)
        endif
    endif
    set dx = AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT - 1] - AC_RT_PLAN_START_X
    set dy = AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT - 1] - AC_RT_PLAN_START_Y
    if dx * dx + dy * dy > 0.25 then
        set targetAngle = Atan2(dy, dx)
    endif
    set AC_RT_PLAN_PATH_COUNT = AC_RT_ROUTE_PATH_COUNT
    set AC_RT_PLAN_PATH_LENGTH = AC_RT_ROUTE_PATH_LENGTH
    set AC_RT_PLAN_TARGET_X = AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT - 1]
    set AC_RT_PLAN_TARGET_Y = AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT - 1]
    set AC_RT_PLAN_PATH_TO_TARGET = pathToTarget
    set AC_RT_PLAN_PATH_EXACT = false
    set AC_RT_PLAN_PASSED_TARGET = pathToTarget
    set AC_RT_PLAN_ANGLE = targetAngle
    set AC_RT_PLAN_EXIT_ANGLE = lastAngle
    set AC_RT_PLAN_INITIAL_FACING = firstAngle
    set AC_RT_PLAN_DIRECTION_X = Cos(targetAngle)
    set AC_RT_PLAN_DIRECTION_Y = Sin(targetAngle)
    set AC_RT_PLAN_SEARCH_RESULT = AC_RT_ROUTE_PATH_COUNT
    set AC_RT_ROUTE_REMAINING_AFTER_B = RMaxBJ(0.0, chargeDistance - AC_RT_ROUTE_PATH_LENGTH)
    set AC_RT_ROUTE_CONTINUATION_MODE = AC_RT_ROUTE_CONTINUATION_PARTIAL
    set AC_RT_ROUTE_PLAN_NODES_LEFT = 0
    set AC_RT_PATH_FAILURE = 0
    call SaveReal(AC_RT_CHARGE_HT, timerId, 33, firstAngle)
    call AC_RT_LogRoute("event=PARTIAL reason=" + reason + " gain=" + R2S(AC_RT_PLAN_BEST_PARTIAL_GAIN) + " distance=" + R2S(AC_RT_ROUTE_PATH_LENGTH) + " waypoints=" + I2S(AC_RT_ROUTE_PATH_COUNT) + " target=" + R2S(AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT - 1]) + "," + R2S(AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT - 1]) + " direct=" + AC_RT_DebugBool(pathToTarget))
    return true
endfunction

function AC_RT_RoutePlanShouldExtend takes integer timerId, integer stage returns boolean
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
endfunction

function AC_RT_PathFrontierPlan takes real startX, real startY, real dirX, real dirY, real budget, integer maxNodes returns integer
    local integer startGridX = AC_RT_PathFloor(startX / I2R(AC_RT_PATH_CELL_SIZE))
    local integer startGridY = AC_RT_PathFloor(startY / I2R(AC_RT_PATH_CELL_SIZE))
    local integer straightGridX = AC_RT_PathFloor((startX + dirX * budget) / I2R(AC_RT_PATH_CELL_SIZE))
    local integer straightGridY = AC_RT_PathFloor((startY + dirY * budget) / I2R(AC_RT_PATH_CELL_SIZE))
    local integer minX
    local integer maxX
    local integer minY
    local integer maxY
    local integer startNode = -1
    local integer current
    local integer currentX
    local integer currentY
    local integer nextIndex
    local integer nextX
    local integer nextY
    local integer tentative
    local integer direction
    local integer dirXInt
    local integer dirYInt
    local integer dirCost
    local integer explored = 0
    local integer maxCost
    local integer bestNode = -1
    local integer bestScore = -1000000000
    local integer score
    local integer count
    local integer index
    local integer swapX
    local integer swapY
    local integer compCount
    local integer prevDx
    local integer prevDy
    local integer nextDx
    local integer nextDy
    local integer waypointCount = 0
    local real worldX
    local real worldY
    local real forward
    local real lateral
    local real lastWaypointX
    local real lastWaypointY
    local real candidateWaypointX
    local real candidateWaypointY
    local real segmentDistance
    local boolean cornerBlocked
    set AC_RT_PATH_FAILURE = 0
    set AC_RT_PATH_EXPLORED = 0
    set AC_RT_PATH_MAX_NODES = maxNodes
    set AC_RT_PATH_LENGTH = 0.0
    if budget <= 0.5 or maxNodes < 64 then
        set AC_RT_PATH_FAILURE = 7
        return 0
    endif
    if startGridX < straightGridX then
        set minX = startGridX - AC_RT_PATH_BOUND_MARGIN
        set maxX = straightGridX + AC_RT_PATH_BOUND_MARGIN
    else
        set minX = straightGridX - AC_RT_PATH_BOUND_MARGIN
        set maxX = startGridX + AC_RT_PATH_BOUND_MARGIN
    endif
    if startGridY < straightGridY then
        set minY = startGridY - AC_RT_PATH_BOUND_MARGIN
        set maxY = straightGridY + AC_RT_PATH_BOUND_MARGIN
    else
        set minY = straightGridY - AC_RT_PATH_BOUND_MARGIN
        set maxY = startGridY + AC_RT_PATH_BOUND_MARGIN
    endif
    set AC_RT_PATH_MIN_X = minX
    set AC_RT_PATH_MIN_Y = minY
    set AC_RT_PATH_WIDTH = maxX - minX + 1
    set AC_RT_PATH_HEIGHT = maxY - minY + 1
    if AC_RT_PATH_WIDTH * AC_RT_PATH_HEIGHT > AC_RT_PATH_MAX_CELLS then
        set AC_RT_PATH_FAILURE = 2
        return 0
    endif
    set count = AC_RT_PATH_WIDTH * AC_RT_PATH_HEIGHT
    call AC_RT_PathNextSearchStamp()
    set index = 0
    loop
        exitwhen index >= count
        set AC_RT_PATH_STAMP[index] = AC_RT_PATH_SEARCH_STAMP
        set AC_RT_PATH_G[index] = 999999
        set AC_RT_PATH_PARENT[index] = -1
        set AC_RT_PATH_STATE[index] = 0
        set AC_RT_PATH_PASSABLE[index] = -1
        set index = index + 1
    endloop
    call AC_RT_AStarInitDirections()
    set AC_RT_PATH_GOAL_X = straightGridX
    set AC_RT_PATH_GOAL_Y = straightGridY
    if AC_RT_PathCellPassable(startGridX, startGridY) then
        set startNode = AC_RT_PathIndex(startGridX, startGridY)
    else
        set startNode = AC_RT_PathFallbackStartNode(startGridX, startGridY, startX, startY)
    endif
    if startNode < 0 then
        set AC_RT_PATH_FAILURE = 4
        return 0
    endif
    set maxCost = R2I(budget * 10.0 / I2R(AC_RT_PATH_CELL_SIZE) + 0.5)
    set AC_RT_PATH_HEAP_SIZE = 0
    set AC_RT_PATH_G[startNode] = 0
    set AC_RT_PATH_PARENT[startNode] = -1
    set AC_RT_PATH_STATE[startNode] = 1
    call AC_RT_PathHeapPush(startNode, 0)
    loop
        exitwhen AC_RT_PATH_HEAP_SIZE <= 0 or explored >= maxNodes
        set current = AC_RT_PathHeapPop()
        if AC_RT_PATH_STATE[current] != 2 then
            if AC_RT_PATH_G[current] <= maxCost then
                set AC_RT_PATH_STATE[current] = 2
                set explored = explored + 1
                set currentX = ModuloInteger(current, AC_RT_PATH_WIDTH) + AC_RT_PATH_MIN_X
                set currentY = current / AC_RT_PATH_WIDTH + AC_RT_PATH_MIN_Y
                set worldX = I2R(currentX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
                set worldY = I2R(currentY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
                set forward = (worldX - startX) * dirX + (worldY - startY) * dirY
                set lateral = RAbsBJ((worldX - startX) * dirY - (worldY - startY) * dirX)
                if forward >= AC_RT_ROUTE_FRONTIER_MIN_PROGRESS and lateral <= forward * AC_RT_ROUTE_DIRECTION_LATERAL_RATIO and lateral <= budget * 0.85 then
                    set score = R2I(forward * 10.0 - lateral * 3.0) - AC_RT_PATH_G[current] * 2
                    if score > bestScore then
                        set bestScore = score
                        set bestNode = current
                    endif
                endif
                set direction = 0
                loop
                    exitwhen direction >= 8
                    set dirXInt = AC_RT_PATH_DIR_X[direction]
                    set dirYInt = AC_RT_PATH_DIR_Y[direction]
                    set dirCost = AC_RT_PATH_DIR_COST[direction]
                    set nextX = currentX + dirXInt
                    set nextY = currentY + dirYInt
                    if AC_RT_PathCellPassable(nextX, nextY) then
                        set cornerBlocked = false
                        if dirCost == 14 then
                            if not AC_RT_PathCellPassable(currentX + dirXInt, currentY) or not AC_RT_PathCellPassable(currentX, currentY + dirYInt) then
                                set cornerBlocked = true
                            endif
                        endif
                        if not cornerBlocked then
                            set nextIndex = AC_RT_PathIndex(nextX, nextY)
                            set tentative = AC_RT_PATH_G[current] + dirCost
                            if tentative <= maxCost and AC_RT_PATH_STATE[nextIndex] != 2 and tentative < AC_RT_PATH_G[nextIndex] then
                                set AC_RT_PATH_G[nextIndex] = tentative
                                set AC_RT_PATH_PARENT[nextIndex] = current
                                set AC_RT_PATH_STATE[nextIndex] = 1
                                call AC_RT_PathHeapPush(nextIndex, tentative)
                            endif
                        endif
                    endif
                    set direction = direction + 1
                endloop
            else
                set AC_RT_PATH_HEAP_SIZE = 0
            endif
        endif
    endloop
    set AC_RT_PATH_EXPLORED = explored
    if bestNode < 0 or bestNode == startNode then
        set AC_RT_PATH_FAILURE = 7
        return 0
    endif
    set count = 0
    set current = bestNode
    loop
        exitwhen current < 0 or count >= AC_RT_PATH_HEAP_CAP
        set AC_RT_PATH_RESULT_X[count] = ModuloInteger(current, AC_RT_PATH_WIDTH) + AC_RT_PATH_MIN_X
        set AC_RT_PATH_RESULT_Y[count] = current / AC_RT_PATH_WIDTH + AC_RT_PATH_MIN_Y
        set current = AC_RT_PATH_PARENT[current]
        set count = count + 1
    endloop
    if count <= 0 then
        set AC_RT_PATH_FAILURE = 6
        return 0
    endif
    set index = 0
    set current = count - 1
    loop
        exitwhen index >= current
        set swapX = AC_RT_PATH_RESULT_X[index]
        set swapY = AC_RT_PATH_RESULT_Y[index]
        set AC_RT_PATH_RESULT_X[index] = AC_RT_PATH_RESULT_X[current]
        set AC_RT_PATH_RESULT_Y[index] = AC_RT_PATH_RESULT_Y[current]
        set AC_RT_PATH_RESULT_X[current] = swapX
        set AC_RT_PATH_RESULT_Y[current] = swapY
        set index = index + 1
        set current = current - 1
    endloop
    set compCount = 0
    set AC_RT_PATH_COMP_X[compCount] = AC_RT_PATH_RESULT_X[0]
    set AC_RT_PATH_COMP_Y[compCount] = AC_RT_PATH_RESULT_Y[0]
    set compCount = compCount + 1
    set index = 1
    loop
        exitwhen index >= count - 1
        set prevDx = AC_RT_PATH_RESULT_X[index] - AC_RT_PATH_RESULT_X[index - 1]
        set prevDy = AC_RT_PATH_RESULT_Y[index] - AC_RT_PATH_RESULT_Y[index - 1]
        set nextDx = AC_RT_PATH_RESULT_X[index + 1] - AC_RT_PATH_RESULT_X[index]
        set nextDy = AC_RT_PATH_RESULT_Y[index + 1] - AC_RT_PATH_RESULT_Y[index]
        if prevDx != nextDx or prevDy != nextDy then
            set AC_RT_PATH_COMP_X[compCount] = AC_RT_PATH_RESULT_X[index]
            set AC_RT_PATH_COMP_Y[compCount] = AC_RT_PATH_RESULT_Y[index]
            set compCount = compCount + 1
        endif
        set index = index + 1
    endloop
    if count > 1 then
        set AC_RT_PATH_COMP_X[compCount] = AC_RT_PATH_RESULT_X[count - 1]
        set AC_RT_PATH_COMP_Y[compCount] = AC_RT_PATH_RESULT_Y[count - 1]
        set compCount = compCount + 1
    endif
    set waypointCount = 0
    set lastWaypointX = startX
    set lastWaypointY = startY
    set AC_RT_PATH_WAYPOINT_X[waypointCount] = startX
    set AC_RT_PATH_WAYPOINT_Y[waypointCount] = startY
    set waypointCount = waypointCount + 1
    set index = 0
    loop
        exitwhen index >= compCount
        set candidateWaypointX = I2R(AC_RT_PATH_COMP_X[index] * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
        set candidateWaypointY = I2R(AC_RT_PATH_COMP_Y[index] * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
        set segmentDistance = SquareRoot((candidateWaypointX - lastWaypointX) * (candidateWaypointX - lastWaypointX) + (candidateWaypointY - lastWaypointY) * (candidateWaypointY - lastWaypointY))
        if segmentDistance > 0.5 then
            set AC_RT_PATH_WAYPOINT_X[waypointCount] = candidateWaypointX
            set AC_RT_PATH_WAYPOINT_Y[waypointCount] = candidateWaypointY
            set waypointCount = waypointCount + 1
            set AC_RT_PATH_LENGTH = AC_RT_PATH_LENGTH + segmentDistance
            set lastWaypointX = candidateWaypointX
            set lastWaypointY = candidateWaypointY
        endif
        set index = index + 1
    endloop
    set AC_RT_PATH_FAILURE = 0
    set waypointCount = AC_RT_PathSimplifyWaypoints(waypointCount)
    return waypointCount
endfunction

function AC_RT_RouteContinueFrontier takes real startX, real startY, real dirX, real dirY, real budget returns nothing
    local integer passes = 1
    local integer frontierCount
    local integer previousCount
    local integer nodeLimit
    local real currentX = startX
    local real currentY = startY
    local real remaining = budget
    local real straightX
    local real straightY
    local real segmentLength
    local real nextX
    local real nextY
    local real progress
    loop
        exitwhen passes >= AC_RT_ROUTE_FRONTIER_MAX_PASSES or remaining <= 1.0 or AC_RT_ROUTE_PLAN_NODES_LEFT < 64
        set straightX = currentX + dirX * remaining
        set straightY = currentY + dirY * remaining
        if AC_RT_RouteSegmentClear(currentX, currentY, straightX, straightY) then
            call AC_RT_RouteAppendPoint(straightX, straightY)
            return
        endif
        set nodeLimit = AC_RT_PathBudgetedLimit(AC_RT_PATH_FRONTIER_MAX_NODES)
        if nodeLimit < 64 then
            return
        endif
        set frontierCount = AC_RT_PathFrontierPlan(currentX, currentY, dirX, dirY, remaining, nodeLimit)
        call AC_RT_PathConsumeNodes(AC_RT_PATH_EXPLORED)
        if frontierCount <= 1 then
            return
        endif
        set segmentLength = AC_RT_PATH_LENGTH
        if segmentLength <= 1.0 then
            return
        endif
        set nextX = AC_RT_PATH_WAYPOINT_X[frontierCount - 1]
        set nextY = AC_RT_PATH_WAYPOINT_Y[frontierCount - 1]
        set progress = (nextX - currentX) * dirX + (nextY - currentY) * dirY
        if progress < AC_RT_ROUTE_FRONTIER_MIN_PROGRESS then
            return
        endif
        set previousCount = AC_RT_ROUTE_PATH_COUNT
        call AC_RT_RouteAppendPlan()
        if AC_RT_ROUTE_PATH_COUNT <= previousCount then
            return
        endif
        set currentX = nextX
        set currentY = nextY
        set remaining = RMaxBJ(0.0, remaining - segmentLength)
        set passes = passes + 1
    endloop
endfunction

function AC_RT_GetTerrainMode takes unit u returns integer
    return AC_RT_TERRAIN_MODE_ROUTE
endfunction

function AC_RT_UsesTreeBreaking takes unit u returns boolean
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    return AC_WGL_UsesTreeBreaking(u)
endfunction

function AC_RT_StopsAtTarget takes unit u returns boolean
    return true
endfunction

function AC_RT_HuntingAngleDelta takes real fromAngle, real toAngle returns real
    return Atan2(Sin(toAngle - fromAngle), Cos(toAngle - fromAngle))
endfunction

function AC_RT_HuntingPointClear takes real x, real y, boolean treeBreaking returns boolean
    if not AC_RT_PathingPointClear(x, y) then
        return false
    endif
    if not treeBreaking and AC_RT_TreeBlocksPoint(x, y) then
        return false
    endif
    return true
endfunction

function AC_RT_HuntingSegmentClear takes real x1, real y1, real x2, real y2, boolean treeBreaking returns boolean
    if not AC_RT_PathingSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    if not treeBreaking and not AC_RT_TreeSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    return true
endfunction

function AC_RT_HuntingAppendPathPoint takes real x, real y returns nothing
    local integer lastIndex = AC_RT_HUNTING_PATH_COUNT - 1
    local real dx
    local real dy
    local real distance
    if lastIndex >= 0 then
        set dx = x - AC_RT_HUNTING_PATH_X[lastIndex]
        set dy = y - AC_RT_HUNTING_PATH_Y[lastIndex]
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance <= 0.5 then
            return
        endif
        set AC_RT_HUNTING_PATH_LENGTH = AC_RT_HUNTING_PATH_LENGTH + distance
    endif
    if AC_RT_HUNTING_PATH_COUNT >= AC_RT_HUNTING_PATH_MAX_POINTS then
        return
    endif
    set AC_RT_HUNTING_PATH_X[AC_RT_HUNTING_PATH_COUNT] = x
    set AC_RT_HUNTING_PATH_Y[AC_RT_HUNTING_PATH_COUNT] = y
    set AC_RT_HUNTING_PATH_COUNT = AC_RT_HUNTING_PATH_COUNT + 1
endfunction

function AC_RT_HuntingAppendStraight takes real startX, real startY, real endX, real endY, boolean treeBreaking returns boolean
    local real dx = endX - startX
    local real dy = endY - startY
    local real distance = SquareRoot(dx * dx + dy * dy)
    local integer steps
    local integer index = 1
    local real previousX = startX
    local real previousY = startY
    local real nextX
    local real nextY
    if distance <= 0.5 then
        return AC_RT_HuntingPointClear(endX, endY, treeBreaking)
    endif
    set steps = R2I(distance / AC_RT_HUNTING_PATH_SAMPLE_DISTANCE + 0.999)
    if steps < 1 then
        set steps = 1
    endif
    loop
        exitwhen index > steps
        set nextX = startX + dx * I2R(index) / I2R(steps)
        set nextY = startY + dy * I2R(index) / I2R(steps)
        if not AC_RT_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
            return false
        endif
        call AC_RT_HuntingAppendPathPoint(nextX, nextY)
        set previousX = nextX
        set previousY = nextY
        set index = index + 1
    endloop
    return true
endfunction

function AC_RT_HuntingTryDirectPath takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking returns real
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real targetAngle
    set AC_RT_HUNTING_PATH_COUNT = 0
    set AC_RT_HUNTING_PATH_LENGTH = 0.0
    if distance <= AC_RT_HUNTING_STEP * 2.0 or distance > AC_RT_HUNTING_MAX_PATH_LENGTH then
        return -1.0
    endif
    set targetAngle = Atan2(dy, dx)
    if RAbsBJ(AC_RT_HuntingAngleDelta(startAngle, targetAngle)) > 0.0017453293 then
        return -1.0
    endif
    call AC_RT_HuntingAppendPathPoint(startX, startY)
    if not AC_RT_HuntingAppendStraight(startX, startY, targetX, targetY, treeBreaking) then
        set AC_RT_HUNTING_PATH_COUNT = 0
        set AC_RT_HUNTING_PATH_LENGTH = 0.0
        return -1.0
    endif
    return AC_RT_HUNTING_PATH_LENGTH
endfunction

function AC_RT_HuntingTryArcPath takes real startX, real startY, real startAngle, real targetX, real targetY, real leadDistance, real turnRadius, integer side, boolean treeBreaking, boolean checkCollision returns real
    local real directionX = Cos(startAngle)
    local real directionY = Sin(startAngle)
    local real leadX = startX + directionX * leadDistance
    local real leadY = startY + directionY * leadDistance
    local real centerX = leadX - directionY * I2R(side) * turnRadius
    local real centerY = leadY + directionX * I2R(side) * turnRadius
    local real targetDx = targetX - centerX
    local real targetDy = targetY - centerY
    local real centerDistance = SquareRoot(targetDx * targetDx + targetDy * targetDy)
    local real alpha
    local real delta
    local real startRadial
    local real tangentRadial
    local real sweep
    local real arcLength
    local real tangentLength
    local real totalLength
    local real tangentX
    local real tangentY
    local integer arcSteps
    local integer index
    local real angle
    local real previousX
    local real previousY
    local real nextX
    local real nextY
    set AC_RT_HUNTING_PATH_COUNT = 0
    set AC_RT_HUNTING_PATH_LENGTH = 0.0
    if centerDistance <= turnRadius + 0.5 then
        return -1.0
    endif
    set alpha = Atan2(targetDy, targetDx)
    set delta = Acos(turnRadius / centerDistance)
    set startRadial = startAngle - I2R(side) * bj_PI * 0.5
    if side > 0 then
        set tangentRadial = alpha - delta
        set sweep = tangentRadial - startRadial
    else
        set tangentRadial = alpha + delta
        set sweep = startRadial - tangentRadial
    endif
    if sweep < 0.0 then
        set sweep = sweep + 2.0 * bj_PI
    endif
    if sweep > 2.0 * bj_PI then
        set sweep = sweep - 2.0 * bj_PI
    endif
    set arcLength = turnRadius * sweep
    set tangentLength = SquareRoot(RMaxBJ(0.0, centerDistance * centerDistance - turnRadius * turnRadius))
    set totalLength = leadDistance + arcLength + tangentLength
    if totalLength > AC_RT_HUNTING_MAX_PATH_LENGTH + 0.5 then
        return -1.0
    endif
    if not checkCollision then
        return totalLength
    endif
    set tangentX = centerX + turnRadius * Cos(tangentRadial)
    set tangentY = centerY + turnRadius * Sin(tangentRadial)
    call AC_RT_HuntingAppendPathPoint(startX, startY)
    if leadDistance > 0.5 and not AC_RT_HuntingAppendStraight(startX, startY, leadX, leadY, treeBreaking) then
        set AC_RT_HUNTING_PATH_COUNT = 0
        set AC_RT_HUNTING_PATH_LENGTH = 0.0
        return -1.0
    endif
    set arcSteps = R2I(arcLength / AC_RT_HUNTING_PATH_SAMPLE_DISTANCE + 0.999)
    if arcSteps < 1 then
        set arcSteps = 1
    endif
    set previousX = leadX
    set previousY = leadY
    set index = 1
    loop
        exitwhen index > arcSteps
        set angle = startRadial + I2R(side) * sweep * I2R(index) / I2R(arcSteps)
        set nextX = centerX + turnRadius * Cos(angle)
        set nextY = centerY + turnRadius * Sin(angle)
        if not AC_RT_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
            set AC_RT_HUNTING_PATH_COUNT = 0
            set AC_RT_HUNTING_PATH_LENGTH = 0.0
            return -1.0
        endif
        call AC_RT_HuntingAppendPathPoint(nextX, nextY)
        set previousX = nextX
        set previousY = nextY
        set index = index + 1
    endloop
    if not AC_RT_HuntingAppendStraight(tangentX, tangentY, targetX, targetY, treeBreaking) then
        set AC_RT_HUNTING_PATH_COUNT = 0
        set AC_RT_HUNTING_PATH_LENGTH = 0.0
        return -1.0
    endif
    if AC_RT_HUNTING_PATH_COUNT < 2 then
        set AC_RT_HUNTING_PATH_COUNT = 0
        set AC_RT_HUNTING_PATH_LENGTH = 0.0
        return -1.0
    endif
    return AC_RT_HUNTING_PATH_LENGTH
endfunction

function AC_RT_HuntingTryDoubleArcPath takes real startX, real startY, real startAngle, real targetX, real targetY, real leadDistance, real turnRadius, integer firstSide, boolean treeBreaking, boolean checkCollision returns real
    local real directionX = Cos(startAngle)
    local real directionY = Sin(startAngle)
    local real leadX = startX + directionX * leadDistance
    local real leadY = startY + directionY * leadDistance
    local real center1X = leadX - directionY * I2R(firstSide) * turnRadius
    local real center1Y = leadY + directionX * I2R(firstSide) * turnRadius
    local real targetDx = targetX - center1X
    local real targetDy = targetY - center1Y
    local real centerDistance = SquareRoot(targetDx * targetDx + targetDy * targetDy)
    local real along
    local real heightSquared
    local real height
    local real unitX
    local real unitY
    local real baseX
    local real baseY
    local real offset
    local real center2X
    local real center2Y
    local real startRadial
    local real tangentRadial
    local real firstSweep
    local real secondStartRadial
    local real endRadial
    local real secondSweep
    local real totalLength
    local real angle
    local real previousX
    local real previousY
    local real nextX
    local real nextY
    local integer secondSide = -firstSide
    local integer arcSteps1
    local integer arcSteps2
    local integer index
    local integer solution = 1
    local boolean failedSolution
    local real bestLength = 999999.0
    set AC_RT_HUNTING_PATH_COUNT = 0
    set AC_RT_HUNTING_PATH_LENGTH = 0.0
    if leadDistance <= 0.5 then
        return -1.0
    endif
    if centerDistance < turnRadius - 0.5 or centerDistance > turnRadius * 3.0 + 0.5 then
        return -1.0
    endif
    set along = (3.0 * turnRadius * turnRadius + centerDistance * centerDistance) / (2.0 * centerDistance)
    set heightSquared = 4.0 * turnRadius * turnRadius - along * along
    if heightSquared < 0.0 then
        if heightSquared > -0.001 then
            set heightSquared = 0.0
        else
            return -1.0
        endif
    endif
    set height = SquareRoot(heightSquared)
    set unitX = targetDx / centerDistance
    set unitY = targetDy / centerDistance
    set baseX = center1X + unitX * along
    set baseY = center1Y + unitY * along
    loop
        exitwhen solution > 2
        if solution == 1 then
            set offset = height
        else
            set offset = -height
        endif
        set center2X = baseX - unitY * offset
        set center2Y = baseY + unitX * offset
        set startRadial = startAngle - I2R(firstSide) * bj_PI * 0.5
        set tangentRadial = Atan2(center2Y - center1Y, center2X - center1X)
        if firstSide > 0 then
            set firstSweep = tangentRadial - startRadial
        else
            set firstSweep = startRadial - tangentRadial
        endif
        if firstSweep < 0.0 then
            set firstSweep = firstSweep + 2.0 * bj_PI
        endif
        if firstSweep > 2.0 * bj_PI then
            set firstSweep = firstSweep - 2.0 * bj_PI
        endif
        set secondStartRadial = tangentRadial + bj_PI
        set endRadial = Atan2(targetY - center2Y, targetX - center2X)
        if secondSide > 0 then
            set secondSweep = endRadial - secondStartRadial
        else
            set secondSweep = secondStartRadial - endRadial
        endif
        if secondSweep < 0.0 then
            set secondSweep = secondSweep + 2.0 * bj_PI
        endif
        if secondSweep > 2.0 * bj_PI then
            set secondSweep = secondSweep - 2.0 * bj_PI
        endif
        set totalLength = leadDistance + turnRadius * (firstSweep + secondSweep)
        if not checkCollision then
            if totalLength < bestLength then
                set bestLength = totalLength
            endif
        elseif totalLength <= AC_RT_HUNTING_MAX_PATH_LENGTH + 0.5 then
            set failedSolution = false
            set AC_RT_HUNTING_PATH_COUNT = 0
            set AC_RT_HUNTING_PATH_LENGTH = 0.0
            call AC_RT_HuntingAppendPathPoint(startX, startY)
            if leadDistance <= 0.5 or AC_RT_HuntingAppendStraight(startX, startY, leadX, leadY, treeBreaking) then
                set arcSteps1 = R2I(turnRadius * firstSweep / AC_RT_HUNTING_PATH_SAMPLE_DISTANCE + 0.999)
                if arcSteps1 < 1 then
                    set arcSteps1 = 1
                endif
                set previousX = leadX
                set previousY = leadY
                set index = 1
                loop
                    exitwhen index > arcSteps1
                    set angle = startRadial + I2R(firstSide) * firstSweep * I2R(index) / I2R(arcSteps1)
                    set nextX = center1X + turnRadius * Cos(angle)
                    set nextY = center1Y + turnRadius * Sin(angle)
                    if not AC_RT_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
                        set failedSolution = true
                        exitwhen true
                    endif
                    call AC_RT_HuntingAppendPathPoint(nextX, nextY)
                    set previousX = nextX
                    set previousY = nextY
                    set index = index + 1
                endloop
                if not failedSolution then
                    set arcSteps2 = R2I(turnRadius * secondSweep / AC_RT_HUNTING_PATH_SAMPLE_DISTANCE + 0.999)
                    if arcSteps2 < 1 then
                        set arcSteps2 = 1
                    endif
                    set index = 1
                    loop
                        exitwhen index > arcSteps2
                        set angle = secondStartRadial + I2R(secondSide) * secondSweep * I2R(index) / I2R(arcSteps2)
                        set nextX = center2X + turnRadius * Cos(angle)
                        set nextY = center2Y + turnRadius * Sin(angle)
                        if not AC_RT_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
                            set failedSolution = true
                            exitwhen true
                        endif
                        call AC_RT_HuntingAppendPathPoint(nextX, nextY)
                        set previousX = nextX
                        set previousY = nextY
                        set index = index + 1
                    endloop
                    if not failedSolution and AC_RT_HuntingAppendStraight(previousX, previousY, targetX, targetY, treeBreaking) and AC_RT_HUNTING_PATH_COUNT >= 2 then
                        return AC_RT_HUNTING_PATH_LENGTH
                    endif
                endif
            else
                set failedSolution = true
            endif
        endif
        set solution = solution + 1
    endloop
    set AC_RT_HUNTING_PATH_COUNT = 0
    set AC_RT_HUNTING_PATH_LENGTH = 0.0
    if not checkCollision and bestLength < AC_RT_HUNTING_MAX_PATH_LENGTH + 0.5 then
        return bestLength
    endif
    return -1.0
endfunction

function AC_RT_HuntingCatalogPathKind takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking, integer pathKind returns integer
    local real leadDistance
    local real turnRadius
    local real candidateLength
    local integer leadIndex = 0
    local integer side
    set AC_RT_HUNTING_CANDIDATE_COUNT = 0
    loop
        exitwhen leadIndex >= 3
        if leadIndex == 0 then
            set leadDistance = 0.0
        elseif leadIndex == 1 then
            set leadDistance = AC_RT_HUNTING_SHORT_LEAD_DISTANCE
        else
            set leadDistance = AC_RT_HUNTING_LONG_LEAD_DISTANCE
        endif
        set turnRadius = AC_RT_HUNTING_MIN_TURN_RADIUS
        loop
            exitwhen turnRadius > AC_RT_HUNTING_MAX_TURN_RADIUS + 0.01
            set side = -1
            loop
                exitwhen side > 1
                if pathKind == 2 then
                    set candidateLength = AC_RT_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, leadDistance, turnRadius, side, treeBreaking, false)
                else
                    set candidateLength = AC_RT_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, leadDistance, turnRadius, side, treeBreaking, false)
                endif
                if candidateLength > 0.0 then
                    set AC_RT_HUNTING_CANDIDATE_LEAD[AC_RT_HUNTING_CANDIDATE_COUNT] = leadDistance
                    set AC_RT_HUNTING_CANDIDATE_RADIUS[AC_RT_HUNTING_CANDIDATE_COUNT] = turnRadius
                    set AC_RT_HUNTING_CANDIDATE_LENGTH[AC_RT_HUNTING_CANDIDATE_COUNT] = candidateLength
                    set AC_RT_HUNTING_CANDIDATE_SIDE[AC_RT_HUNTING_CANDIDATE_COUNT] = side
                    set AC_RT_HUNTING_CANDIDATE_KIND[AC_RT_HUNTING_CANDIDATE_COUNT] = pathKind
                    set AC_RT_HUNTING_CANDIDATE_COUNT = AC_RT_HUNTING_CANDIDATE_COUNT + 1
                endif
                set side = side + 2
            endloop
            set turnRadius = turnRadius + AC_RT_HUNTING_TURN_RADIUS_STEP
        endloop
        set leadIndex = leadIndex + 1
    endloop
    return AC_RT_HUNTING_CANDIDATE_COUNT
endfunction

function AC_RT_HuntingPathReleasesTarget takes real targetX, real targetY, real releaseDistance returns boolean
    local integer index = 0
    local real dx
    local real dy
    local real releaseSquared = releaseDistance * releaseDistance
    loop
        exitwhen index >= AC_RT_HUNTING_PATH_COUNT
        set dx = AC_RT_HUNTING_PATH_X[index] - targetX
        set dy = AC_RT_HUNTING_PATH_Y[index] - targetY
        if dx * dx + dy * dy > releaseSquared then
            return true
        endif
        set index = index + 1
    endloop
    return false
endfunction

function AC_RT_HuntingResolvePathCandidates takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking, real releaseDistance returns boolean
    local real candidateLength
    local integer candidateIndex
    local integer bestIndex
    local integer lastIndex
    local integer bestKind
    local integer bestSide
    local real bestLead
    local real bestRadius
    loop
        exitwhen AC_RT_HUNTING_CANDIDATE_COUNT <= 0
        set bestIndex = 0
        set candidateIndex = 1
        loop
            exitwhen candidateIndex >= AC_RT_HUNTING_CANDIDATE_COUNT
            if AC_RT_HUNTING_CANDIDATE_LENGTH[candidateIndex] < AC_RT_HUNTING_CANDIDATE_LENGTH[bestIndex] then
                set bestIndex = candidateIndex
            endif
            set candidateIndex = candidateIndex + 1
        endloop
        set bestLead = AC_RT_HUNTING_CANDIDATE_LEAD[bestIndex]
        set bestRadius = AC_RT_HUNTING_CANDIDATE_RADIUS[bestIndex]
        set bestSide = AC_RT_HUNTING_CANDIDATE_SIDE[bestIndex]
        set bestKind = AC_RT_HUNTING_CANDIDATE_KIND[bestIndex]
        set lastIndex = AC_RT_HUNTING_CANDIDATE_COUNT - 1
        set AC_RT_HUNTING_CANDIDATE_LEAD[bestIndex] = AC_RT_HUNTING_CANDIDATE_LEAD[lastIndex]
        set AC_RT_HUNTING_CANDIDATE_RADIUS[bestIndex] = AC_RT_HUNTING_CANDIDATE_RADIUS[lastIndex]
        set AC_RT_HUNTING_CANDIDATE_LENGTH[bestIndex] = AC_RT_HUNTING_CANDIDATE_LENGTH[lastIndex]
        set AC_RT_HUNTING_CANDIDATE_SIDE[bestIndex] = AC_RT_HUNTING_CANDIDATE_SIDE[lastIndex]
        set AC_RT_HUNTING_CANDIDATE_KIND[bestIndex] = AC_RT_HUNTING_CANDIDATE_KIND[lastIndex]
        set AC_RT_HUNTING_CANDIDATE_COUNT = AC_RT_HUNTING_CANDIDATE_COUNT - 1
        if bestKind == 2 then
            set candidateLength = AC_RT_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, bestLead, bestRadius, bestSide, treeBreaking, true)
        else
            set candidateLength = AC_RT_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, bestLead, bestRadius, bestSide, treeBreaking, true)
        endif
        if candidateLength > 0.0 and (releaseDistance <= 0.0 or AC_RT_HuntingPathReleasesTarget(targetX, targetY, releaseDistance)) then
            return true
        endif
    endloop
    return false
endfunction

function AC_RT_HuntingPathFinalAngle takes real fallbackAngle returns real
    local integer index = AC_RT_HUNTING_PATH_COUNT - 1
    local real endX
    local real endY
    local real dx
    local real dy
    if index < 1 then
        return fallbackAngle
    endif
    set endX = AC_RT_HUNTING_PATH_X[index]
    set endY = AC_RT_HUNTING_PATH_Y[index]
    loop
        exitwhen index <= 0
        set index = index - 1
        set dx = endX - AC_RT_HUNTING_PATH_X[index]
        set dy = endY - AC_RT_HUNTING_PATH_Y[index]
        if dx * dx + dy * dy > 0.25 then
            return Atan2(dy, dx)
        endif
    endloop
    return fallbackAngle
endfunction

function AC_RT_HuntingAppendGuidePoint takes real x, real y returns nothing
    local integer count = AC_RT_PATH_WAYPOINT_COUNT
    local real lastX
    local real lastY
    local real dx
    local real dy
    if count > 0 then
        set lastX = AC_RT_PATH_WAYPOINT_X[count - 1]
        set lastY = AC_RT_PATH_WAYPOINT_Y[count - 1]
        set dx = x - lastX
        set dy = y - lastY
        if dx * dx + dy * dy <= 16.0 then
            return
        endif
    endif
    set AC_RT_PATH_WAYPOINT_X[count] = x
    set AC_RT_PATH_WAYPOINT_Y[count] = y
    set AC_RT_PATH_WAYPOINT_COUNT = count + 1
endfunction

function AC_RT_HuntingBuildDirectGuides takes real startX, real startY, real targetX, real targetY returns integer
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real distance = SquareRoot(dx * dx + dy * dy)
    local integer steps = R2I(distance / (2.0 * I2R(AC_RT_PATH_CELL_SIZE)) + 0.999)
    local integer index
    set AC_RT_PATH_WAYPOINT_COUNT = 0
    call AC_RT_HuntingAppendGuidePoint(startX, startY)
    if steps < 1 then
        set steps = 1
    endif
    set index = 1
    loop
        exitwhen index > steps
        call AC_RT_HuntingAppendGuidePoint(startX + dx * I2R(index) / I2R(steps), startY + dy * I2R(index) / I2R(steps))
        set index = index + 1
    endloop
    call AC_RT_HuntingAppendGuidePoint(targetX, targetY)
    return AC_RT_PATH_WAYPOINT_COUNT
endfunction

function AC_RT_HuntingBuildAStarGuides takes real startX, real startY, real targetX, real targetY returns integer
    local integer current = AC_RT_ASTAR_GOAL_NODE
    local integer count = 0
    local integer index
    local integer swap
    local integer stepX
    local integer stepY
    local integer nextX
    local integer nextY
    local real worldX
    local real worldY
    local real lastGuideX = startX
    local real lastGuideY = startY
    local real guideDx
    local real guideDy
    local real guideDistanceSquared
    local boolean appendGuide
    loop
        exitwhen current < 0 or count >= AC_RT_PATH_HEAP_CAP
        call AC_RT_PathEnsureCell(current)
        set AC_RT_PATH_RESULT_X[count] = ModuloInteger(current, AC_RT_PATH_WIDTH) + AC_RT_PATH_MIN_X
        set AC_RT_PATH_RESULT_Y[count] = current / AC_RT_PATH_WIDTH + AC_RT_PATH_MIN_Y
        set current = AC_RT_PATH_PARENT[current]
        set count = count + 1
    endloop
    if count <= 0 then
        return 0
    endif
    set index = 0
    set current = count - 1
    loop
        exitwhen index >= current
        set swap = AC_RT_PATH_RESULT_X[index]
        set AC_RT_PATH_RESULT_X[index] = AC_RT_PATH_RESULT_X[current]
        set AC_RT_PATH_RESULT_X[current] = swap
        set swap = AC_RT_PATH_RESULT_Y[index]
        set AC_RT_PATH_RESULT_Y[index] = AC_RT_PATH_RESULT_Y[current]
        set AC_RT_PATH_RESULT_Y[current] = swap
        set index = index + 1
        set current = current - 1
    endloop
    set AC_RT_PATH_WAYPOINT_COUNT = 0
    call AC_RT_HuntingAppendGuidePoint(startX, startY)
    set index = 0
    loop
        exitwhen index >= count
        set worldX = I2R(AC_RT_PATH_RESULT_X[index] * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
        set worldY = I2R(AC_RT_PATH_RESULT_Y[index] * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
        set guideDx = worldX - lastGuideX
        set guideDy = worldY - lastGuideY
        set guideDistanceSquared = guideDx * guideDx + guideDy * guideDy
        set appendGuide = index == 0 or guideDistanceSquared >= 4096.0
        if index > 0 and index + 1 < count then
            set stepX = AC_RT_PATH_RESULT_X[index] - AC_RT_PATH_RESULT_X[index - 1]
            set stepY = AC_RT_PATH_RESULT_Y[index] - AC_RT_PATH_RESULT_Y[index - 1]
            set nextX = AC_RT_PATH_RESULT_X[index + 1] - AC_RT_PATH_RESULT_X[index]
            set nextY = AC_RT_PATH_RESULT_Y[index + 1] - AC_RT_PATH_RESULT_Y[index]
            if stepX != nextX or stepY != nextY then
                set appendGuide = true
            endif
        endif
        if appendGuide then
            call AC_RT_HuntingAppendGuidePoint(worldX, worldY)
            set lastGuideX = worldX
            set lastGuideY = worldY
        endif
        set index = index + 1
    endloop
    call AC_RT_HuntingAppendGuidePoint(targetX, targetY)
    return AC_RT_PATH_WAYPOINT_COUNT
endfunction

function AC_RT_HuntingTryConnectionPath takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking returns boolean
    local real turnRadius
    local real candidateLength
    local real bestLength
    local integer radiusIndex = 0
    local integer side
    local integer bestSide
    if AC_RT_HuntingTryDirectPath(startX, startY, startAngle, targetX, targetY, treeBreaking) > 0.0 then
        return true
    endif
    loop
        exitwhen radiusIndex >= 3
        if radiusIndex == 0 then
            set turnRadius = 120.0
        elseif radiusIndex == 1 then
            set turnRadius = 60.0
        else
            set turnRadius = 30.0
        endif
        set bestLength = 999999.0
        set bestSide = 0
        set side = -1
        loop
            exitwhen side > 1
            set candidateLength = AC_RT_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 0.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set candidateLength = AC_RT_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 80.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set candidateLength = AC_RT_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 120.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set side = side + 2
        endloop
        if bestSide != 0 then
            if AC_RT_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 0.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
            if AC_RT_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 80.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
            if AC_RT_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 120.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
        endif
        set bestLength = 999999.0
        set bestSide = 0
        set side = -1
        loop
            exitwhen side > 1
            set candidateLength = AC_RT_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, 80.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set candidateLength = AC_RT_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, 120.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set side = side + 2
        endloop
        if bestSide != 0 then
            if AC_RT_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, 80.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
            if AC_RT_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, 120.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
        endif
        set radiusIndex = radiusIndex + 1
    endloop
    return false
endfunction

function AC_RT_HuntingRoundElapsed takes nothing returns real
    if AC_RT_COOLDOWN_CLOCK == null then
        return 0.0
    endif
    return RMaxBJ(0.0, TimerGetElapsed(AC_RT_COOLDOWN_CLOCK) - AC_RT_HUNTING_ROUND_START_TIME)
endfunction

function AC_RT_HuntingTryAStarFallback takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking returns boolean
    local integer status = 0
    local integer waypointCount
    local integer currentWaypoint = 0
    local integer candidateWaypoint
    local integer nextWaypoint
    local integer index
    local real currentX = startX
    local real currentY = startY
    local real currentAngle = startAngle
    local real pivotAngle
    local real pivotX
    local real pivotY
    local boolean connected
    if AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS >= AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS then
        call AC_RT_LogRoute("event=HUNTING_ASTAR_SKIP reason=ROUND_BUDGET candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " attempt=" + I2S(AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS) + " elapsed=" + R2S(AC_RT_HuntingRoundElapsed()))
        return false
    endif
    set AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS = AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS + 1
    if AC_RT_ROUTE_ACTIVE_JOB != null or AC_RT_ROUTE_JOB_QUEUE_COUNT > 0 then
        call AC_RT_LogRoute("event=HUNTING_ASTAR_SKIP reason=PLANNER_BUSY candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " attempt=" + I2S(AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS) + " elapsed=" + R2S(AC_RT_HuntingRoundElapsed()))
        return false
    endif
    call AC_RT_AStarBeginExact(startX, startY, targetX, targetY, AC_RT_PATH_BOUND_MARGIN, 0, AC_RT_HUNTING_ASTAR_MAX_NODES)
    set status = AC_RT_ASTAR_STATUS
    loop
        exitwhen status != 0
        set status = AC_RT_AStarStepExact(AC_RT_HUNTING_ASTAR_SLICE_NODES)
    endloop
    if status == 3 then
        set waypointCount = AC_RT_HuntingBuildAStarGuides(startX, startY, targetX, targetY)
        set AC_RT_ASTAR_STATUS = 1
        set AC_RT_PATH_FAILURE = 0
    elseif status == 1 then
        set waypointCount = AC_RT_HuntingBuildDirectGuides(startX, startY, targetX, targetY)
    else
        set waypointCount = 0
    endif
    if waypointCount < 2 then
        call AC_RT_LogRoute("event=HUNTING_ASTAR_SKIP reason=NO_GRID_PATH candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " attempt=" + I2S(AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS) + " status=" + I2S(status) + " explored=" + I2S(AC_RT_ASTAR_EXPLORED) + " elapsed=" + R2S(AC_RT_HuntingRoundElapsed()))
        return false
    endif
    call AC_RT_RouteResetPath()
    call AC_RT_RouteAppendPoint(startX, startY)
    loop
        exitwhen currentWaypoint >= waypointCount - 1
        set candidateWaypoint = waypointCount - 1
        set nextWaypoint = -1
        loop
            exitwhen candidateWaypoint <= currentWaypoint
            set connected = AC_RT_HuntingTryConnectionPath(currentX, currentY, currentAngle, AC_RT_PATH_WAYPOINT_X[candidateWaypoint], AC_RT_PATH_WAYPOINT_Y[candidateWaypoint], treeBreaking)
            if connected and AC_RT_ROUTE_PATH_LENGTH + AC_RT_HUNTING_PATH_LENGTH <= AC_RT_HUNTING_MAX_PATH_LENGTH + 0.5 then
                set nextWaypoint = candidateWaypoint
                exitwhen true
            endif
            set candidateWaypoint = candidateWaypoint - 1
        endloop
        if nextWaypoint < 0 then
            if currentWaypoint == 0 and AC_RT_ROUTE_PATH_LENGTH <= 0.5 and waypointCount >= 2 then
                set pivotX = AC_RT_PATH_WAYPOINT_X[1] - currentX
                set pivotY = AC_RT_PATH_WAYPOINT_Y[1] - currentY
                if pivotX * pivotX + pivotY * pivotY > 0.01 then
                    set pivotAngle = Atan2(pivotY, pivotX)
                    set candidateWaypoint = waypointCount - 1
                    set nextWaypoint = -1
                    loop
                        exitwhen candidateWaypoint <= currentWaypoint
                        set connected = AC_RT_HuntingTryConnectionPath(currentX, currentY, pivotAngle, AC_RT_PATH_WAYPOINT_X[candidateWaypoint], AC_RT_PATH_WAYPOINT_Y[candidateWaypoint], treeBreaking)
                        if connected and AC_RT_ROUTE_PATH_LENGTH + AC_RT_HUNTING_PATH_LENGTH <= AC_RT_HUNTING_MAX_PATH_LENGTH + 0.5 then
                            set nextWaypoint = candidateWaypoint
                            exitwhen true
                        endif
                        set candidateWaypoint = candidateWaypoint - 1
                    endloop
                    if nextWaypoint >= 0 then
                        set AC_RT_HUNTING_PATH_NEEDS_PIVOT = true
                        set AC_RT_HUNTING_PATH_PIVOT_ANGLE = pivotAngle
                        call AC_RT_LogRoute("event=HUNTING_ASTAR_PIVOT candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " angle=" + R2S(pivotAngle) + " guides=" + I2S(waypointCount))
                    endif
                endif
            endif
        endif
        if nextWaypoint < 0 then
            set AC_RT_HUNTING_PATH_NEEDS_PIVOT = false
            call AC_RT_LogRoute("event=HUNTING_ASTAR_SKIP reason=NO_SMOOTH_ROUTE candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " attempt=" + I2S(AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS) + " partial=" + R2S(AC_RT_ROUTE_PATH_LENGTH) + " remaining=" + R2S(RMaxBJ(0.0, AC_RT_HUNTING_MAX_PATH_LENGTH - AC_RT_ROUTE_PATH_LENGTH)) + " anchor=" + I2S(currentWaypoint) + " guides=" + I2S(waypointCount) + " explored=" + I2S(AC_RT_ASTAR_EXPLORED) + " elapsed=" + R2S(AC_RT_HuntingRoundElapsed()))
            return false
        endif
        set index = 1
        loop
            exitwhen index >= AC_RT_HUNTING_PATH_COUNT
            call AC_RT_RouteAppendPoint(AC_RT_HUNTING_PATH_X[index], AC_RT_HUNTING_PATH_Y[index])
            set index = index + 1
        endloop
        set currentX = AC_RT_PATH_WAYPOINT_X[nextWaypoint]
        set currentY = AC_RT_PATH_WAYPOINT_Y[nextWaypoint]
        set currentAngle = AC_RT_HuntingPathFinalAngle(currentAngle)
        set currentWaypoint = nextWaypoint
    endloop
    set AC_RT_HUNTING_PATH_COUNT = AC_RT_ROUTE_PATH_COUNT
    set AC_RT_HUNTING_PATH_LENGTH = AC_RT_ROUTE_PATH_LENGTH
    set index = 0
    loop
        exitwhen index >= AC_RT_HUNTING_PATH_COUNT
        set AC_RT_HUNTING_PATH_X[index] = AC_RT_ROUTE_PATH_X[index]
        set AC_RT_HUNTING_PATH_Y[index] = AC_RT_ROUTE_PATH_Y[index]
        set index = index + 1
    endloop
    call AC_RT_LogRoute("event=HUNTING_ASTAR_ROUTE radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " length=" + R2S(AC_RT_HUNTING_PATH_LENGTH) + " points=" + I2S(AC_RT_HUNTING_PATH_COUNT) + " candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " attempt=" + I2S(AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS) + " explored=" + I2S(AC_RT_ASTAR_EXPLORED) + " elapsed=" + R2S(AC_RT_HuntingRoundElapsed()) + " guides=" + I2S(waypointCount))
    return true
endfunction

function AC_RT_HuntingFindPath takes unit caster, real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking, real releaseDistance, boolean allowAStar returns boolean
    local real directLength
    set AC_RT_HUNTING_PATH_NEEDS_PIVOT = false
    call AC_RT_LoadBuildingBlocks(startX, startY, AC_RT_HUNTING_MAX_PATH_LENGTH)
    if treeBreaking then
        set AC_RT_TREE_BLOCK_ACTIVE = false
        set AC_RT_TREE_BLOCK_CELLS = 0
    else
        call AC_RT_LoadTreeBlocks(caster, startX, startY, AC_RT_HUNTING_MAX_PATH_LENGTH)
    endif
    set directLength = AC_RT_HuntingTryDirectPath(startX, startY, startAngle, targetX, targetY, treeBreaking)
    if directLength > 0.0 and (releaseDistance <= 0.0 or AC_RT_HuntingPathReleasesTarget(targetX, targetY, releaseDistance)) then
        return true
    endif
    if AC_RT_HuntingCatalogPathKind(startX, startY, startAngle, targetX, targetY, treeBreaking, 1) > 0 then
        if AC_RT_HuntingResolvePathCandidates(startX, startY, startAngle, targetX, targetY, treeBreaking, releaseDistance) then
            return true
        endif
    endif
    if AC_RT_HuntingCatalogPathKind(startX, startY, startAngle, targetX, targetY, treeBreaking, 2) > 0 then
        if AC_RT_HuntingResolvePathCandidates(startX, startY, startAngle, targetX, targetY, treeBreaking, releaseDistance) then
            return true
        endif
    endif
    if allowAStar and releaseDistance <= 0.0 then
        if AC_RT_HuntingTryAStarFallback(startX, startY, startAngle, targetX, targetY, treeBreaking) then
            return true
        endif
    endif
    set AC_RT_HUNTING_PATH_NEEDS_PIVOT = false
    set AC_RT_HUNTING_PATH_COUNT = 0
    set AC_RT_HUNTING_PATH_LENGTH = 0.0
    return false
endfunction

function AC_RT_PointSegmentDistanceSquared takes real px, real py, real startX, real startY, real endX, real endY returns real
    local real dx = endX - startX
    local real dy = endY - startY
    local real lengthSquared = dx * dx + dy * dy
    local real ratio
    local real nearestX
    local real nearestY
    local real offsetX
    local real offsetY
    if lengthSquared <= 0.0001 then
        set offsetX = px - startX
        set offsetY = py - startY
        return offsetX * offsetX + offsetY * offsetY
    endif
    set ratio = ((px - startX) * dx + (py - startY) * dy) / lengthSquared
    if ratio < 0.0 then
        set ratio = 0.0
    elseif ratio > 1.0 then
        set ratio = 1.0
    endif
    set nearestX = startX + dx * ratio
    set nearestY = startY + dy * ratio
    set offsetX = px - nearestX
    set offsetY = py - nearestY
    return offsetX * offsetX + offsetY * offsetY
endfunction

function AC_RT_HuntingContactRadius takes unit caster, unit victim, real damageRadius returns real
    local real contactBonus = RMaxBJ(0.0, damageRadius - AC_RT_CHARGE_RADIUS)
    local real casterCollision
    local real victimCollision
    set casterCollision = 32.0
    if casterCollision < 0.0 then
        set casterCollision = 0.0
    endif
    set victimCollision = 32.0
    if victimCollision < 0.0 then
        set victimCollision = 0.0
    endif
    return casterCollision + victimCollision + AC_RT_HUNTING_CONTACT_PADDING + contactBonus
endfunction

function AC_RT_HuntingTargetWithinReleaseDistance takes unit caster, unit victim, real damageRadius, real casterX, real casterY returns boolean
    local real releaseRadius
    local real dx
    local real dy
    if not AC_RT_IsHuntingTarget(caster, victim) then
        return false
    endif
    set releaseRadius = AC_RT_HuntingContactRadius(caster, victim, damageRadius) + AC_RT_HUNTING_CONTACT_RELEASE_MARGIN
    set dx = GetUnitX(victim) - casterX
    set dy = GetUnitY(victim) - casterY
    return dx * dx + dy * dy <= releaseRadius * releaseRadius
endfunction

function AC_RT_HuntingAppendPassThrough takes unit caster, real startX, real startY, real targetX, real targetY, boolean treeBreaking returns boolean
    local integer index = AC_RT_HUNTING_PATH_COUNT - 2
    local integer distanceIndex = 0
    local integer directionIndex
    local integer originalCount = AC_RT_HUNTING_PATH_COUNT
    local real originalLength = AC_RT_HUNTING_PATH_LENGTH
    local real dx
    local real dy
    local real distance
    local real approachAngle
    local real candidateDistance
    local real candidateAngle
    local real candidateX
    local real candidateY
    if AC_RT_HUNTING_PATH_COUNT < 2 then
        return false
    endif
    loop
        exitwhen index < 0
        set dx = targetX - AC_RT_HUNTING_PATH_X[index]
        set dy = targetY - AC_RT_HUNTING_PATH_Y[index]
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance > 4.0 then
            set approachAngle = Atan2(dy, dx)
            set index = -1
        else
            set index = index - 1
        endif
    endloop
    if index == -1 and distance <= 4.0 then
        set dx = targetX - startX
        set dy = targetY - startY
        if dx * dx + dy * dy > 1.0 then
            set approachAngle = Atan2(dy, dx)
        else
            return false
        endif
    elseif index != -1 then
        return false
    endif
    loop
        exitwhen AC_RT_HUNTING_ENDPOINT_SEARCH_DIRECTIONS < 1
        set candidateDistance = AC_RT_HUNTING_PASSTHROUGH_DISTANCE + I2R(distanceIndex) * AC_RT_HUNTING_ENDPOINT_DISTANCE_STEP
        exitwhen candidateDistance > AC_RT_HUNTING_ENDPOINT_MAX_DISTANCE + 0.5
        set directionIndex = 0
        loop
            exitwhen directionIndex >= AC_RT_HUNTING_ENDPOINT_SEARCH_DIRECTIONS
            if directionIndex == 0 then
                set candidateAngle = approachAngle
            elseif directionIndex == 1 then
                set candidateAngle = approachAngle + bj_PI * 0.25
            elseif directionIndex == 2 then
                set candidateAngle = approachAngle - bj_PI * 0.25
            elseif directionIndex == 3 then
                set candidateAngle = approachAngle + bj_PI * 0.5
            else
                set candidateAngle = approachAngle - bj_PI * 0.5
            endif
            set candidateX = targetX + Cos(candidateAngle) * candidateDistance
            set candidateY = targetY + Sin(candidateAngle) * candidateDistance
            if AC_RT_HuntingEndpointPointClear(caster, candidateX, candidateY, treeBreaking) then
                set AC_RT_HUNTING_PATH_COUNT = originalCount
                set AC_RT_HUNTING_PATH_LENGTH = originalLength
                if AC_RT_HuntingAppendStraight(targetX, targetY, candidateX, candidateY, treeBreaking) and AC_RT_HUNTING_PATH_LENGTH <= AC_RT_HUNTING_MAX_PATH_LENGTH + 0.5 then
                    return true
                endif
            endif
            set AC_RT_HUNTING_PATH_COUNT = originalCount
            set AC_RT_HUNTING_PATH_LENGTH = originalLength
            set directionIndex = directionIndex + 1
        endloop
        set distanceIndex = distanceIndex + 1
    endloop
    set AC_RT_HUNTING_PATH_COUNT = originalCount
    set AC_RT_HUNTING_PATH_LENGTH = originalLength
    return false
endfunction

function AC_RT_HuntingAppendRelaxedEndpoint takes unit caster, real startX, real startY, real targetX, real targetY, boolean treeBreaking returns boolean
    local integer index = AC_RT_HUNTING_PATH_COUNT - 2
    local integer distanceIndex = 0
    local integer directionIndex
    local integer originalCount = AC_RT_HUNTING_PATH_COUNT
    local real originalLength = AC_RT_HUNTING_PATH_LENGTH
    local real dx
    local real dy
    local real distance
    local real approachAngle
    local real candidateDistance
    local real candidateAngle
    local real candidateX
    local real candidateY
    if AC_RT_HUNTING_PATH_COUNT < 2 then
        return false
    endif
    loop
        exitwhen index < 0
        set dx = targetX - AC_RT_HUNTING_PATH_X[index]
        set dy = targetY - AC_RT_HUNTING_PATH_Y[index]
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance > 4.0 then
            set approachAngle = Atan2(dy, dx)
            set index = -1
        else
            set index = index - 1
        endif
    endloop
    if index == -1 and distance <= 4.0 then
        set dx = targetX - startX
        set dy = targetY - startY
        if dx * dx + dy * dy > 1.0 then
            set approachAngle = Atan2(dy, dx)
        else
            return false
        endif
    elseif index != -1 then
        return false
    endif
    loop
        exitwhen distanceIndex >= 3
        set candidateDistance = AC_RT_HUNTING_PASSTHROUGH_DISTANCE + I2R(distanceIndex) * AC_RT_HUNTING_ENDPOINT_DISTANCE_STEP
        set directionIndex = 0
        loop
            exitwhen directionIndex >= AC_RT_HUNTING_ENDPOINT_SEARCH_DIRECTIONS
            if directionIndex == 0 then
                set candidateAngle = approachAngle
            elseif directionIndex == 1 then
                set candidateAngle = approachAngle + bj_PI * 0.25
            elseif directionIndex == 2 then
                set candidateAngle = approachAngle - bj_PI * 0.25
            elseif directionIndex == 3 then
                set candidateAngle = approachAngle + bj_PI * 0.5
            else
                set candidateAngle = approachAngle - bj_PI * 0.5
            endif
            set candidateX = targetX + Cos(candidateAngle) * candidateDistance
            set candidateY = targetY + Sin(candidateAngle) * candidateDistance
            if AC_RT_HuntingPointClear(candidateX, candidateY, treeBreaking) then
                set AC_RT_HUNTING_PATH_COUNT = originalCount
                set AC_RT_HUNTING_PATH_LENGTH = originalLength
                if AC_RT_HuntingAppendStraight(targetX, targetY, candidateX, candidateY, treeBreaking) and AC_RT_HUNTING_PATH_LENGTH <= AC_RT_HUNTING_MAX_PATH_LENGTH + 0.5 then
                    return true
                endif
            endif
            set AC_RT_HUNTING_PATH_COUNT = originalCount
            set AC_RT_HUNTING_PATH_LENGTH = originalLength
            set directionIndex = directionIndex + 1
        endloop
        set distanceIndex = distanceIndex + 1
    endloop
    set AC_RT_HUNTING_PATH_COUNT = originalCount
    set AC_RT_HUNTING_PATH_LENGTH = originalLength
    if AC_RT_HuntingPointClear(targetX, targetY, treeBreaking) then
        return true
    endif
    return false
endfunction

function AC_RT_HuntingEvaluateRouteHits takes unit caster, group alreadyHit, real damageRadius returns nothing
    local group scan = AC_RT_CHARGE_CANDIDATE_GROUP
    local group routeEnemies = AC_RT_HUNTING_ROUND_ENEMIES
    local unit victim
    local integer pathIndex
    local integer pathCount = AC_RT_HUNTING_PATH_COUNT
    local real contactRadius
    local real distanceSquared
    local real minX = AC_RT_HUNTING_PATH_X[0]
    local real maxX = AC_RT_HUNTING_PATH_X[0]
    local real minY = AC_RT_HUNTING_PATH_Y[0]
    local real maxY = AC_RT_HUNTING_PATH_Y[0]
    local real victimX
    local real victimY
    local integer newHits = 0
    local integer totalHits = 0
    local boolean victimHit
    set AC_RT_HUNTING_ROUTE_NEW_HITS = 0
    set AC_RT_HUNTING_ROUTE_TOTAL_HITS = 0
    if caster == null or GetUnitTypeId(caster) == 0 or pathCount < 2 then
        return
    endif
    if scan == null then
        set scan = CreateGroup()
        set AC_RT_CHARGE_CANDIDATE_GROUP = scan
    else
        call GroupClear(scan)
    endif
    set pathIndex = 1
    loop
        exitwhen pathIndex >= pathCount
        set minX = RMinBJ(minX, AC_RT_HUNTING_PATH_X[pathIndex])
        set maxX = RMaxBJ(maxX, AC_RT_HUNTING_PATH_X[pathIndex])
        set minY = RMinBJ(minY, AC_RT_HUNTING_PATH_Y[pathIndex])
        set maxY = RMaxBJ(maxY, AC_RT_HUNTING_PATH_Y[pathIndex])
        set pathIndex = pathIndex + 1
    endloop
    if routeEnemies != null then
        call GroupAddGroup(routeEnemies, scan)
    else
        call GroupEnumUnitsInRange(scan, GetUnitX(caster), GetUnitY(caster), AC_RT_HUNTING_MAX_PATH_LENGTH + AC_RT_HUNTING_CONTACT_SCAN_RADIUS + damageRadius, null)
    endif
    loop
        set victim = FirstOfGroup(scan)
        exitwhen victim == null
        call GroupRemoveUnit(scan, victim)
        if AC_RT_IsHuntingTarget(caster, victim) then
            set contactRadius = AC_RT_HuntingContactRadius(caster, victim, damageRadius)
            set victimX = GetUnitX(victim)
            set victimY = GetUnitY(victim)
            set victimHit = victimX >= minX - contactRadius and victimX <= maxX + contactRadius and victimY >= minY - contactRadius and victimY <= maxY + contactRadius
            set pathIndex = 0
            if victimHit then
                set victimHit = false
                loop
                    exitwhen pathIndex >= pathCount - 1
                    set distanceSquared = AC_RT_PointSegmentDistanceSquared(victimX, victimY, AC_RT_HUNTING_PATH_X[pathIndex], AC_RT_HUNTING_PATH_Y[pathIndex], AC_RT_HUNTING_PATH_X[pathIndex + 1], AC_RT_HUNTING_PATH_Y[pathIndex + 1])
                    if distanceSquared <= contactRadius * contactRadius then
                        set victimHit = true
                        set pathIndex = pathCount
                    else
                        set pathIndex = pathIndex + 1
                    endif
                endloop
            endif
            if victimHit then
                set totalHits = totalHits + 1
                if alreadyHit == null or not IsUnitInGroup(victim, alreadyHit) then
                    set newHits = newHits + 1
                endif
            endif
        endif
    endloop
    call GroupClear(scan)
    set scan = null
    set victim = null
    set AC_RT_HUNTING_ROUTE_NEW_HITS = newHits
    set AC_RT_HUNTING_ROUTE_TOTAL_HITS = totalHits
endfunction

function AC_RT_HuntingPathTurnCount takes nothing returns integer
    local integer index = 1
    local integer turnCount = 0
    local real dx
    local real dy
    local real distance
    local real angle
    local real previousAngle = 0.0
    local boolean hasPrevious = false
    loop
        exitwhen index >= AC_RT_HUNTING_PATH_COUNT
        set dx = AC_RT_HUNTING_PATH_X[index] - AC_RT_HUNTING_PATH_X[index - 1]
        set dy = AC_RT_HUNTING_PATH_Y[index] - AC_RT_HUNTING_PATH_Y[index - 1]
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance > 0.5 then
            set angle = Atan2(dy, dx)
            if hasPrevious and RAbsBJ(Atan2(Sin(angle - previousAngle), Cos(angle - previousAngle))) > 0.35 then
                set turnCount = turnCount + 1
            endif
            set previousAngle = angle
            set hasPrevious = true
        endif
        set index = index + 1
    endloop
    return turnCount
endfunction

function AC_RT_HuntingRouteIsBetter takes integer newHits, integer totalHits, real pathLength, integer turnCount returns boolean
    if newHits != AC_RT_HUNTING_BEST_ROUTE_NEW_HITS then
        return newHits > AC_RT_HUNTING_BEST_ROUTE_NEW_HITS
    endif
    if totalHits != AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS then
        return totalHits > AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS
    endif
    if RAbsBJ(pathLength - AC_RT_HUNTING_BEST_PATH_LENGTH) > 0.5 then
        return pathLength < AC_RT_HUNTING_BEST_PATH_LENGTH
    endif
    return turnCount < AC_RT_HUNTING_BEST_ROUTE_TURN_COUNT
endfunction

function AC_RT_HuntingFallbackRouteIsBetter takes integer newHits, integer totalHits, real pathLength, integer turnCount returns boolean
    if newHits != AC_RT_HUNTING_FALLBACK_ROUTE_NEW_HITS then
        return newHits > AC_RT_HUNTING_FALLBACK_ROUTE_NEW_HITS
    endif
    if totalHits != AC_RT_HUNTING_FALLBACK_ROUTE_TOTAL_HITS then
        return totalHits > AC_RT_HUNTING_FALLBACK_ROUTE_TOTAL_HITS
    endif
    if RAbsBJ(pathLength - AC_RT_HUNTING_FALLBACK_PATH_LENGTH) > 0.5 then
        return pathLength < AC_RT_HUNTING_FALLBACK_PATH_LENGTH
    endif
    return turnCount < AC_RT_HUNTING_FALLBACK_ROUTE_TURN_COUNT
endfunction

function AC_RT_HuntingStoreBestRoute takes real targetRadius, boolean releaseFallback, integer newHits, integer totalHits, real pathLength, integer turnCount returns nothing
    local integer index = 0
    set AC_RT_HUNTING_BEST_ROUTE_NEW_HITS = newHits
    set AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS = totalHits
    set AC_RT_HUNTING_BEST_ROUTE_TURN_COUNT = turnCount
    set AC_RT_HUNTING_BEST_PATH_COUNT = AC_RT_HUNTING_PATH_COUNT
    set AC_RT_HUNTING_BEST_PATH_LENGTH = pathLength
    set AC_RT_HUNTING_BEST_TARGET_RADIUS = targetRadius
    set AC_RT_HUNTING_BEST_RELEASE_FALLBACK = releaseFallback
    set AC_RT_HUNTING_BEST_PATH_NEEDS_PIVOT = AC_RT_HUNTING_PATH_NEEDS_PIVOT
    set AC_RT_HUNTING_BEST_PATH_PIVOT_ANGLE = AC_RT_HUNTING_PATH_PIVOT_ANGLE
    loop
        exitwhen index >= AC_RT_HUNTING_PATH_COUNT
        set AC_RT_HUNTING_BEST_PATH_X[index] = AC_RT_HUNTING_PATH_X[index]
        set AC_RT_HUNTING_BEST_PATH_Y[index] = AC_RT_HUNTING_PATH_Y[index]
        set index = index + 1
    endloop
endfunction

function AC_RT_HuntingStoreFallbackRoute takes real targetRadius, boolean releaseFallback, integer newHits, integer totalHits, real pathLength, integer turnCount returns nothing
    local integer index = 0
    set AC_RT_HUNTING_FALLBACK_ROUTE_NEW_HITS = newHits
    set AC_RT_HUNTING_FALLBACK_ROUTE_TOTAL_HITS = totalHits
    set AC_RT_HUNTING_FALLBACK_ROUTE_TURN_COUNT = turnCount
    set AC_RT_HUNTING_FALLBACK_PATH_COUNT = AC_RT_HUNTING_PATH_COUNT
    set AC_RT_HUNTING_FALLBACK_PATH_LENGTH = pathLength
    set AC_RT_HUNTING_FALLBACK_ROUTE_TARGET_RADIUS = targetRadius
    set AC_RT_HUNTING_FALLBACK_RELEASE_FALLBACK = releaseFallback
    set AC_RT_HUNTING_FALLBACK_PATH_NEEDS_PIVOT = AC_RT_HUNTING_PATH_NEEDS_PIVOT
    set AC_RT_HUNTING_FALLBACK_PATH_PIVOT_ANGLE = AC_RT_HUNTING_PATH_PIVOT_ANGLE
    set AC_RT_HUNTING_FALLBACK_STOP_AFTER = true
    loop
        exitwhen index >= AC_RT_HUNTING_PATH_COUNT
        set AC_RT_HUNTING_FALLBACK_PATH_X[index] = AC_RT_HUNTING_PATH_X[index]
        set AC_RT_HUNTING_FALLBACK_PATH_Y[index] = AC_RT_HUNTING_PATH_Y[index]
        set index = index + 1
    endloop
endfunction

function AC_RT_HuntingChooseTarget takes unit caster, group markedTargets, unit previousTarget, real searchRadius, boolean preferFarthest returns unit
    local group scan
    local unit victim
    local unit best = null
    local integer priority
    local integer bestPriority = 99
    local real dx
    local real dy
    local real distanceSquared
    local real bestDistanceSquared = -1.0
    local boolean betterDistance
    if caster == null or GetUnitTypeId(caster) == 0 then
        return null
    endif
    set scan = AC_RT_CHARGE_CANDIDATE_GROUP
    if scan == null then
        set scan = CreateGroup()
        set AC_RT_CHARGE_CANDIDATE_GROUP = scan
    else
        call GroupClear(scan)
    endif
    call GroupEnumUnitsInRange(scan, AC_RT_HUNTING_PLAN_START_X, AC_RT_HUNTING_PLAN_START_Y, searchRadius, null)
    loop
        set victim = FirstOfGroup(scan)
        exitwhen victim == null
        call GroupRemoveUnit(scan, victim)
        if AC_RT_IsHuntingTarget(caster, victim) and not HaveSavedInteger(AC_RT_CHARGE_HT, AC_RT_HUNTING_REJECTED_PARENT, GetHandleId(victim)) then
            if markedTargets == null or not IsUnitInGroup(victim, markedTargets) then
                if victim == previousTarget then
                    set priority = 1
                else
                    set priority = 0
                endif
            else
                if victim == previousTarget then
                    set priority = 3
                else
                    set priority = 2
                endif
            endif
            set dx = GetUnitX(victim) - AC_RT_HUNTING_PLAN_START_X
            set dy = GetUnitY(victim) - AC_RT_HUNTING_PLAN_START_Y
            set distanceSquared = dx * dx + dy * dy
            set betterDistance = preferFarthest and distanceSquared > bestDistanceSquared
            if not preferFarthest and (best == null or distanceSquared < bestDistanceSquared) then
                set betterDistance = true
            endif
            if priority < bestPriority or (priority == bestPriority and betterDistance) then
                set bestPriority = priority
                set bestDistanceSquared = distanceSquared
                set best = victim
            endif
        endif
    endloop
    call GroupClear(scan)
    set scan = null
    set victim = null
    return best
endfunction

function AC_RT_HuntingBeginPlanningRound takes integer timerId, unit caster returns nothing
    local group routeEnemies = AC_RT_HUNTING_ROUND_ENEMIES
    local real scanRadius = AC_RT_HUNTING_MAX_PATH_LENGTH + AC_RT_HUNTING_CONTACT_SCAN_RADIUS + LoadReal(AC_RT_CHARGE_HT, timerId, 49)
    local boolean preplan = LoadInteger(AC_RT_CHARGE_HT, timerId, 123) != 0
    local real planX
    local real planY
    local real planAngle
    if preplan then
        set planX = LoadReal(AC_RT_CHARGE_HT, timerId, 120)
        set planY = LoadReal(AC_RT_CHARGE_HT, timerId, 121)
        set planAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 122)
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 133, LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 2)
    else
        set planX = GetUnitX(caster)
        set planY = GetUnitY(caster)
        set planAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 26)
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 133, LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1)
    endif
    set AC_RT_HUNTING_PLAN_START_X = planX
    set AC_RT_HUNTING_PLAN_START_Y = planY
    set AC_RT_HUNTING_PLAN_ANGLE = planAngle
    set AC_RT_HUNTING_PLAN_OWNER = timerId
    call FlushChildHashtable(AC_RT_CHARGE_HT, AC_RT_HUNTING_REJECTED_PARENT)
    set AC_RT_HUNTING_ROUND_CANDIDATES = 0
    set AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES = 0
    set AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS = 0
    set AC_RT_HUNTING_ROUND_OUTER_CANDIDATES = 0
    set AC_RT_HUNTING_ROUND_OUTER_ONLY = false
    set AC_RT_HUNTING_BEST_TARGET = null
    set AC_RT_HUNTING_FALLBACK_TARGET = null
    set AC_RT_HUNTING_BEST_STOP_AFTER = false
    set AC_RT_HUNTING_FALLBACK_STOP_AFTER = false
    set AC_RT_HUNTING_BEST_ROUTE_NEW_HITS = 0
    set AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS = 0
    set AC_RT_HUNTING_BEST_ROUTE_TURN_COUNT = 0
    set AC_RT_HUNTING_BEST_PATH_COUNT = 0
    set AC_RT_HUNTING_BEST_PATH_LENGTH = 0.0
    set AC_RT_HUNTING_BEST_TARGET_RADIUS = 0.0
    set AC_RT_HUNTING_BEST_RELEASE_FALLBACK = false
    set AC_RT_HUNTING_BEST_PATH_NEEDS_PIVOT = false
    set AC_RT_HUNTING_BEST_PATH_PIVOT_ANGLE = 0.0
    set AC_RT_HUNTING_FALLBACK_ROUTE_NEW_HITS = 0
    set AC_RT_HUNTING_FALLBACK_ROUTE_TOTAL_HITS = 0
    set AC_RT_HUNTING_FALLBACK_ROUTE_TURN_COUNT = 0
    set AC_RT_HUNTING_FALLBACK_PATH_COUNT = 0
    set AC_RT_HUNTING_FALLBACK_PATH_LENGTH = 0.0
    set AC_RT_HUNTING_FALLBACK_ROUTE_TARGET_RADIUS = 0.0
    set AC_RT_HUNTING_FALLBACK_RELEASE_FALLBACK = false
    set AC_RT_HUNTING_FALLBACK_PATH_NEEDS_PIVOT = false
    set AC_RT_HUNTING_FALLBACK_PATH_PIVOT_ANGLE = 0.0
    if AC_RT_COOLDOWN_CLOCK != null then
        set AC_RT_HUNTING_ROUND_START_TIME = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    else
        set AC_RT_HUNTING_ROUND_START_TIME = 0.0
    endif
    if routeEnemies == null then
        set routeEnemies = CreateGroup()
        set AC_RT_HUNTING_ROUND_ENEMIES = routeEnemies
    else
        call GroupClear(routeEnemies)
    endif
    call GroupEnumUnitsInRange(routeEnemies, planX, planY, scanRadius, null)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 100, AC_RT_HUNTING_STATE_ACTIVE)
    set routeEnemies = null
endfunction

function AC_RT_HuntingRangeForUnit takes unit caster returns real
    local integer playerId
    local integer mode
    if caster == null or GetUnitTypeId(caster) == 0 then
        return AC_RT_HUNTING_NEARBY_TARGET_RADIUS
    endif
    set playerId = GetPlayerId(GetOwningPlayer(caster))
    if playerId < 0 or playerId >= AC_RT_MAX_PLAYERS then
        return AC_RT_HUNTING_NEARBY_TARGET_RADIUS
    endif
    set mode = AC_RT_HUNTING_RANGES[playerId]
    if mode == AC_RT_HUNTING_RANGE_MEDIUM then
        return AC_RT_HUNTING_NEARBY_TARGET_RADIUS + 100.0
    elseif mode == AC_RT_HUNTING_RANGE_HIGH then
        return AC_RT_HUNTING_NEARBY_TARGET_RADIUS + 200.0
    endif
    return AC_RT_HUNTING_NEARBY_TARGET_RADIUS
endfunction

function AC_RT_HuntingFallbackRangeForUnit takes unit caster returns real
    return AC_RT_HuntingRangeForUnit(caster) + (AC_RT_HUNTING_FALLBACK_TARGET_RADIUS - AC_RT_HUNTING_NEARBY_TARGET_RADIUS)
endfunction

function AC_RT_HuntingSelectTarget takes integer timerId, unit caster, group markedTargets, unit previousTarget returns unit
    local unit target
    local unit attemptedTarget
    local group hitGroup = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 1)
    local real startX = AC_RT_HUNTING_PLAN_START_X
    local real startY = AC_RT_HUNTING_PLAN_START_Y
    local real startAngle = AC_RT_HUNTING_PLAN_ANGLE
    local real huntingRadius = AC_RT_HuntingRangeForUnit(caster)
    local real fallbackRadius = AC_RT_HuntingFallbackRangeForUnit(caster)
    local real damageRadius = LoadReal(AC_RT_CHARGE_HT, timerId, 49)
    local real routeLength
    local real candidateTargetRadius
    local real targetX
    local real targetY
    local real releaseDistance = 0.0
    local boolean treeBreaking = AC_RT_AgilityNode(caster, 'T616')
    local boolean pathPrepared
    local boolean releaseFallback
    local boolean routeReady
    local boolean relaxedRoute
    local boolean finalPursuit = LoadInteger(AC_RT_CHARGE_HT, timerId, 133) >= AC_RT_HuntingRequiredPursuits(caster)
    local boolean stopAfterRoute
    local integer routeTurnCount
    if AC_RT_HUNTING_ROUND_OUTER_ONLY or AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS >= AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS then
        set AC_RT_HUNTING_ROUND_OUTER_ONLY = true
            set AC_RT_HUNTING_ROUND_TARGET_RADIUS = fallbackRadius
            set target = AC_RT_HuntingChooseTarget(caster, markedTargets, previousTarget, fallbackRadius, false)
    else
            set AC_RT_HUNTING_ROUND_TARGET_RADIUS = huntingRadius
            set target = AC_RT_HuntingChooseTarget(caster, markedTargets, previousTarget, huntingRadius, true)
        if target == null then
                set AC_RT_HUNTING_ROUND_TARGET_RADIUS = fallbackRadius
                set target = AC_RT_HuntingChooseTarget(caster, markedTargets, previousTarget, fallbackRadius, false)
        endif
    endif
    if target == null then
        set hitGroup = null
        return null
    endif
    set attemptedTarget = target
        if AC_RT_HUNTING_ROUND_TARGET_RADIUS == fallbackRadius then
        set AC_RT_HUNTING_ROUND_OUTER_CANDIDATES = AC_RT_HUNTING_ROUND_OUTER_CANDIDATES + 1
    endif
    set AC_RT_HUNTING_ROUND_CANDIDATES = AC_RT_HUNTING_ROUND_CANDIDATES + 1
    set targetX = GetUnitX(target)
    set targetY = GetUnitY(target)
    if AC_RT_HuntingTargetWithinReleaseDistance(caster, target, damageRadius, startX, startY) then
        set releaseDistance = AC_RT_HuntingContactRadius(caster, target, damageRadius) + AC_RT_HUNTING_CONTACT_RELEASE_MARGIN
    endif
    set pathPrepared = false
    set releaseFallback = false
    if AC_RT_HuntingFindPath(caster, startX, startY, startAngle, targetX, targetY, treeBreaking, releaseDistance, not AC_RT_HUNTING_ROUND_OUTER_ONLY) then
        set pathPrepared = true
    endif
    if releaseDistance > 0.0 then
        if not pathPrepared then
            if AC_RT_HuntingFindPath(caster, startX, startY, startAngle, targetX, targetY, treeBreaking, 0.0, not AC_RT_HUNTING_ROUND_OUTER_ONLY) then
                set pathPrepared = true
                set releaseFallback = true
            endif
        endif
    endif
    if pathPrepared then
        set routeReady = false
        set relaxedRoute = false
        set stopAfterRoute = false
        if finalPursuit then
            set routeReady = AC_RT_HuntingAppendRelaxedEndpoint(caster, startX, startY, targetX, targetY, treeBreaking)
            set relaxedRoute = routeReady
        else
            set routeReady = AC_RT_HuntingAppendPassThrough(caster, startX, startY, targetX, targetY, treeBreaking)
            if not routeReady and AC_RT_HuntingAppendRelaxedEndpoint(caster, startX, startY, targetX, targetY, treeBreaking) then
                set routeReady = true
                set relaxedRoute = true
                set stopAfterRoute = true
            endif
        endif
        if routeReady then
            set AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES = AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES + 1
            set routeLength = AC_RT_HUNTING_PATH_LENGTH
            call AC_RT_HuntingEvaluateRouteHits(caster, hitGroup, damageRadius)
            set routeTurnCount = AC_RT_HuntingPathTurnCount()
            call AC_RT_LogRoute("event=HUNTING_ROUTE_EVALUATE candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " routes=" + I2S(AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES) + "/" + I2S(AC_RT_HUNTING_MAX_ROUTE_CANDIDATES) + " new=" + I2S(AC_RT_HUNTING_ROUTE_NEW_HITS) + " total=" + I2S(AC_RT_HUNTING_ROUTE_TOTAL_HITS) + " length=" + R2S(routeLength) + " turns=" + I2S(routeTurnCount) + " target=" + I2S(GetUnitTypeId(target)) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " relaxed=" + AC_RT_DebugBool(relaxedRoute) + " exit=" + AC_RT_DebugBool(stopAfterRoute))
            if stopAfterRoute then
                if AC_RT_HUNTING_FALLBACK_TARGET == null or AC_RT_HuntingFallbackRouteIsBetter(AC_RT_HUNTING_ROUTE_NEW_HITS, AC_RT_HUNTING_ROUTE_TOTAL_HITS, routeLength, routeTurnCount) then
                    set AC_RT_HUNTING_FALLBACK_TARGET = target
                    set candidateTargetRadius = AC_RT_HUNTING_ROUND_TARGET_RADIUS
                    call AC_RT_HuntingStoreFallbackRoute(candidateTargetRadius, releaseFallback, AC_RT_HUNTING_ROUTE_NEW_HITS, AC_RT_HUNTING_ROUTE_TOTAL_HITS, routeLength, routeTurnCount)
                endif
            elseif AC_RT_HUNTING_BEST_TARGET == null or AC_RT_HuntingRouteIsBetter(AC_RT_HUNTING_ROUTE_NEW_HITS, AC_RT_HUNTING_ROUTE_TOTAL_HITS, routeLength, routeTurnCount) then
                set AC_RT_HUNTING_BEST_TARGET = target
                set candidateTargetRadius = AC_RT_HUNTING_ROUND_TARGET_RADIUS
                call AC_RT_HuntingStoreBestRoute(candidateTargetRadius, releaseFallback, AC_RT_HUNTING_ROUTE_NEW_HITS, AC_RT_HUNTING_ROUTE_TOTAL_HITS, routeLength, routeTurnCount)
            endif
        else
            call AC_RT_LogRoute("event=HUNTING_TARGET_SKIP reason=UNSAFE_ENDPOINT candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " target=" + I2S(GetUnitTypeId(target)) + " handle=" + I2S(GetHandleId(target)))
        endif
    else
        call AC_RT_LogRoute("event=HUNTING_TARGET_SKIP reason=NO_PATH candidate=" + I2S(AC_RT_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " attempts=" + I2S(AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS) + " outerOnly=" + AC_RT_DebugBool(AC_RT_HUNTING_ROUND_OUTER_ONLY) + " aStar=" + AC_RT_DebugBool(not AC_RT_HUNTING_ROUND_OUTER_ONLY) + " elapsed=" + R2S(AC_RT_HuntingRoundElapsed()) + " target=" + I2S(GetUnitTypeId(target)) + " handle=" + I2S(GetHandleId(target)) + " releaseDistance=" + R2S(releaseDistance))
    endif
    call SaveInteger(AC_RT_CHARGE_HT, AC_RT_HUNTING_REJECTED_PARENT, GetHandleId(target), 1)
    if AC_RT_HUNTING_ROUND_ASTAR_ATTEMPTS >= AC_RT_HUNTING_ASTAR_MAX_ATTEMPTS then
        set AC_RT_HUNTING_ROUND_OUTER_ONLY = true
    endif
    set target = null
    set hitGroup = null
    return attemptedTarget
endfunction

function AC_RT_HuntingInstallPath takes integer timerId returns nothing
    local integer index = 0
    call SaveReal(AC_RT_CHARGE_HT, timerId, 61, AC_RT_HUNTING_PATH_LENGTH)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 62, AC_RT_HUNTING_PATH_COUNT)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 63, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 64, 0)
    if AC_RT_HUNTING_PATH_NEEDS_PIVOT then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 90, 1)
        call SaveReal(AC_RT_CHARGE_HT, timerId, 91, LoadReal(AC_RT_CHARGE_HT, timerId, 26))
        call SaveReal(AC_RT_CHARGE_HT, timerId, 92, AC_RT_HUNTING_PATH_PIVOT_ANGLE)
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 93, 0)
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 94, AC_RT_HUNTING_PIVOT_TICKS)
        call AC_RT_LogRoute("event=HUNTING_PIVOT angle=" + R2S(AC_RT_HUNTING_PATH_PIVOT_ANGLE) + " ticks=" + I2S(AC_RT_HUNTING_PIVOT_TICKS))
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 90, 0)
        call RemoveSavedReal(AC_RT_CHARGE_HT, timerId, 91)
        call RemoveSavedReal(AC_RT_CHARGE_HT, timerId, 92)
        call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 93)
        call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 94)
    endif
    loop
        exitwhen index >= AC_RT_HUNTING_PATH_COUNT
        call SaveReal(AC_RT_CHARGE_HT, timerId, 3000 + index, AC_RT_HUNTING_PATH_X[index])
        call SaveReal(AC_RT_CHARGE_HT, timerId, 4000 + index, AC_RT_HUNTING_PATH_Y[index])
        set index = index + 1
    endloop
endfunction

function AC_RT_HuntingInstalledFinalAngle takes integer timerId returns real
    local integer count = LoadInteger(AC_RT_CHARGE_HT, timerId, 62)
    local integer index = count - 1
    local real endX
    local real endY
    local real dx
    local real dy
    if count < 2 then
        return LoadReal(AC_RT_CHARGE_HT, timerId, 26)
    endif
    set endX = LoadReal(AC_RT_CHARGE_HT, timerId, 3000 + index)
    set endY = LoadReal(AC_RT_CHARGE_HT, timerId, 4000 + index)
    loop
        exitwhen index <= 0
        set index = index - 1
        set dx = endX - LoadReal(AC_RT_CHARGE_HT, timerId, 3000 + index)
        set dy = endY - LoadReal(AC_RT_CHARGE_HT, timerId, 4000 + index)
        if dx * dx + dy * dy > 0.25 then
            return Atan2(dy, dx)
        endif
    endloop
    return LoadReal(AC_RT_CHARGE_HT, timerId, 26)
endfunction

function AC_RT_HuntingShowSegmentMarker takes integer timerId, unit caster, integer pursuit, integer totalPursuits returns nothing
    local texttag marker
    local real size = 0.026
    local real height
    local integer green = 48
    local integer blue = 48
    local string suffix = ""
    if caster == null or GetUnitTypeId(caster) == 0 or pursuit < 1 or pursuit > 3 then
        return
    endif
    if totalPursuits <= 1 then
        set size = 0.030
        set green = 0
        set blue = 0
    elseif pursuit >= totalPursuits then
        set size = 0.032
        set green = 0
        set blue = 0
        set suffix = "!"
    elseif pursuit == 2 then
        set size = 0.028
        set green = 24
        set blue = 24
    endif
    set height = AC_RT_HUNTING_MARKER_HEIGHT + AC_RT_HUNTING_MARKER_HEIGHT_STEP * I2R(pursuit - 1)
    set marker = CreateTextTag()
    call SetTextTagText(marker, "追击" + I2S(pursuit) + "/" + I2S(totalPursuits) + suffix, size)
    call SetTextTagPos(marker, GetUnitX(caster), GetUnitY(caster), height)
    call SetTextTagColor(marker, 255, green, blue, 255)
    call SetTextTagVelocity(marker, 0.0, AC_RT_HUNTING_MARKER_RISE_SPEED)
    call SetTextTagPermanent(marker, false)
    call SetTextTagLifespan(marker, AC_RT_HUNTING_MARKER_LIFESPAN)
    call SetTextTagFadepoint(marker, AC_RT_HUNTING_MARKER_FADE_POINT)
    call SetTextTagVisibility(marker, GetLocalPlayer() == GetOwningPlayer(caster))
    call SaveTextTagHandle(AC_RT_CHARGE_HT, timerId, 82 + pursuit - 1, marker)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 85 + pursuit - 1, 0)
    set marker = null
endfunction

function AC_RT_HuntingUpdateSegmentMarkers takes integer timerId, unit caster returns nothing
    local integer index = 0
    local integer age
    local texttag marker
    local real height
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    loop
        exitwhen index >= 3
        set marker = LoadTextTagHandle(AC_RT_CHARGE_HT, timerId, 82 + index)
        if marker != null then
            set age = LoadInteger(AC_RT_CHARGE_HT, timerId, 85 + index)
            if age < AC_RT_HUNTING_MARKER_FOLLOW_TICKS then
                set age = age + 1
                set height = AC_RT_HUNTING_MARKER_HEIGHT + AC_RT_HUNTING_MARKER_HEIGHT_STEP * I2R(index)
                call SetTextTagPos(marker, GetUnitX(caster), GetUnitY(caster), height)
                call SaveInteger(AC_RT_CHARGE_HT, timerId, 85 + index, age)
                if age >= AC_RT_HUNTING_MARKER_FOLLOW_TICKS then
                    call SetTextTagVelocity(marker, 0.0, AC_RT_HUNTING_MARKER_RISE_SPEED)
                endif
            endif
        endif
        set index = index + 1
    endloop
    set marker = null
endfunction

function AC_RT_HuntingSchedulePreplan takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local integer completed = LoadInteger(AC_RT_CHARGE_HT, timerId, 71)
    local integer pathCount = LoadInteger(AC_RT_CHARGE_HT, timerId, 62)
    local integer pathIndex = LoadInteger(AC_RT_CHARGE_HT, timerId, 63)
    local real originX
    local real originY
    if caster == null or GetUnitTypeId(caster) == 0 or pathCount < 2 then
        set caster = null
        return false
    endif
    if completed + 1 >= AC_RT_HuntingRequiredPursuits(caster) then
        set caster = null
        return false
    endif
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 100) != 0 or LoadInteger(AC_RT_CHARGE_HT, timerId, 123) != 0 or LoadInteger(AC_RT_CHARGE_HT, timerId, 124) != 0 or LoadInteger(AC_RT_CHARGE_HT, timerId, 114) != 0 then
        set caster = null
        return false
    endif
    if pathIndex <= 0 or pathIndex < pathCount - AC_RT_HUNTING_PREPLAN_PATH_MARGIN or LoadInteger(AC_RT_CHARGE_HT, timerId, 80) == 0 then
        set caster = null
        return false
    endif
    set originX = LoadReal(AC_RT_CHARGE_HT, timerId, 3000 + pathCount - 1)
    set originY = LoadReal(AC_RT_CHARGE_HT, timerId, 4000 + pathCount - 1)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 120, originX)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 121, originY)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 122, AC_RT_HuntingInstalledFinalAngle(timerId))
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 123, 1)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 100, AC_RT_HUNTING_STATE_PRECALC)
    call AC_RT_LogRoute("event=HUNTING_PREPLAN_SCHEDULE remainingPoints=" + I2S(pathCount - pathIndex) + " origin=" + R2S(originX) + "," + R2S(originY))
    set caster = null
    return true
endfunction

function AC_RT_HuntingActivatePrepared takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group markedTargets = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 75)
    local group segmentHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)
    local unit target = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 125)
    local integer completed = LoadInteger(AC_RT_CHARGE_HT, timerId, 71)
    local integer pathCount = LoadInteger(AC_RT_CHARGE_HT, timerId, 126)
    local real pathLength = LoadReal(AC_RT_CHARGE_HT, timerId, 127)
    local boolean releaseFallback = LoadInteger(AC_RT_CHARGE_HT, timerId, 128) != 0
    local boolean stopAfterSegment = LoadInteger(AC_RT_CHARGE_HT, timerId, 129) != 0
    local boolean pivot = LoadInteger(AC_RT_CHARGE_HT, timerId, 130) != 0
    local real pivotAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 131)
    local real targetRadius = LoadReal(AC_RT_CHARGE_HT, timerId, 132)
    local real damageRadius = LoadReal(AC_RT_CHARGE_HT, timerId, 49)
    local integer index = 0
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 124) == 0 or caster == null or target == null or markedTargets == null or not AC_RT_IsHuntingTarget(caster, target) then
        call AC_RT_HuntingDiscardPrepared(timerId)
        set caster = null
        set markedTargets = null
        set segmentHits = null
        set target = null
        return false
    endif
    set AC_RT_HUNTING_PATH_COUNT = pathCount
    set AC_RT_HUNTING_PATH_LENGTH = pathLength
    set AC_RT_HUNTING_PATH_NEEDS_PIVOT = pivot
    set AC_RT_HUNTING_PATH_PIVOT_ANGLE = pivotAngle
    loop
        exitwhen index >= pathCount
        set AC_RT_HUNTING_PATH_X[index] = LoadReal(AC_RT_CHARGE_HT, timerId, 5000 + index)
        set AC_RT_HUNTING_PATH_Y[index] = LoadReal(AC_RT_CHARGE_HT, timerId, 6000 + index)
        set index = index + 1
    endloop
    set AC_RT_HUNTING_ROUND_TARGET_RADIUS = targetRadius
    call AC_RT_HuntingInstallPath(timerId)
    if segmentHits == null then
        set segmentHits = CreateGroup()
        call SaveGroupHandle(AC_RT_CHARGE_HT, timerId, 78, segmentHits)
    else
        call GroupClear(segmentHits)
    endif
    call SaveUnitHandle(AC_RT_CHARGE_HT, timerId, 76, target)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 80, 0)
    if releaseFallback then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 79, 1)
    elseif AC_RT_HuntingTargetWithinReleaseDistance(caster, target, damageRadius, GetUnitX(caster), GetUnitY(caster)) then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 79, 0)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 79, 1)
    endif
    if releaseFallback then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 81, 1)
    else
        call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 81)
    endif
    if stopAfterSegment then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 114, 1)
    else
        call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 114)
    endif
    call GroupAddUnit(markedTargets, target)
    call AC_RT_HuntingShowSegmentMarker(timerId, caster, completed + 1, AC_RT_HuntingRequiredPursuits(caster))
    call AC_RT_LogRoute("event=HUNTING_START pursuit=" + I2S(completed + 1) + " radius=" + R2S(targetRadius) + " pivot=" + AC_RT_DebugBool(pivot) + " target=" + I2S(GetUnitTypeId(target)) + " handle=" + I2S(GetHandleId(target)) + " pathLength=" + R2S(pathLength) + " points=" + I2S(pathCount) + " marked=" + I2S(CountUnitsInGroup(markedTargets)) + " contactReleased=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 79)) + " releaseFallback=" + AC_RT_DebugBool(releaseFallback) + " preplanned=1")
    call AC_RT_HuntingDiscardPrepared(timerId)
    set caster = null
    set markedTargets = null
    set segmentHits = null
    set target = null
    return true
endfunction

function AC_RT_HuntingStorePreparedRound takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local unit target = AC_RT_HUNTING_BEST_TARGET
    local integer index = 0
    if target == null and AC_RT_HUNTING_FALLBACK_TARGET != null then
        set target = AC_RT_HUNTING_FALLBACK_TARGET
        set AC_RT_HUNTING_BEST_ROUTE_NEW_HITS = AC_RT_HUNTING_FALLBACK_ROUTE_NEW_HITS
        set AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS = AC_RT_HUNTING_FALLBACK_ROUTE_TOTAL_HITS
        set AC_RT_HUNTING_BEST_ROUTE_TURN_COUNT = AC_RT_HUNTING_FALLBACK_ROUTE_TURN_COUNT
        set AC_RT_HUNTING_BEST_PATH_COUNT = AC_RT_HUNTING_FALLBACK_PATH_COUNT
        set AC_RT_HUNTING_BEST_PATH_LENGTH = AC_RT_HUNTING_FALLBACK_PATH_LENGTH
        set AC_RT_HUNTING_BEST_TARGET_RADIUS = AC_RT_HUNTING_FALLBACK_ROUTE_TARGET_RADIUS
        set AC_RT_HUNTING_BEST_RELEASE_FALLBACK = AC_RT_HUNTING_FALLBACK_RELEASE_FALLBACK
        set AC_RT_HUNTING_BEST_PATH_NEEDS_PIVOT = AC_RT_HUNTING_FALLBACK_PATH_NEEDS_PIVOT
        set AC_RT_HUNTING_BEST_PATH_PIVOT_ANGLE = AC_RT_HUNTING_FALLBACK_PATH_PIVOT_ANGLE
        set AC_RT_HUNTING_BEST_STOP_AFTER = AC_RT_HUNTING_FALLBACK_STOP_AFTER
        loop
            exitwhen index >= AC_RT_HUNTING_BEST_PATH_COUNT
            set AC_RT_HUNTING_BEST_PATH_X[index] = AC_RT_HUNTING_FALLBACK_PATH_X[index]
            set AC_RT_HUNTING_BEST_PATH_Y[index] = AC_RT_HUNTING_FALLBACK_PATH_Y[index]
            set index = index + 1
        endloop
    endif
    if target == null then
        call AC_RT_HuntingDiscardPrepared(timerId)
        call AC_RT_HuntingReleasePlanning(timerId)
        set target = null
        return
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 124, 1)
    call SaveUnitHandle(AC_RT_CHARGE_HT, timerId, 125, target)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 126, AC_RT_HUNTING_BEST_PATH_COUNT)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 127, AC_RT_HUNTING_BEST_PATH_LENGTH)
    if AC_RT_HUNTING_BEST_RELEASE_FALLBACK then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 128, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 128, 0)
    endif
    if AC_RT_HUNTING_BEST_STOP_AFTER then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 129, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 129, 0)
    endif
    if AC_RT_HUNTING_BEST_PATH_NEEDS_PIVOT then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 130, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 130, 0)
    endif
    call SaveReal(AC_RT_CHARGE_HT, timerId, 131, AC_RT_HUNTING_BEST_PATH_PIVOT_ANGLE)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 132, AC_RT_HUNTING_BEST_TARGET_RADIUS)
    set index = 0
    loop
        exitwhen index >= AC_RT_HUNTING_BEST_PATH_COUNT
        call SaveReal(AC_RT_CHARGE_HT, timerId, 5000 + index, AC_RT_HUNTING_BEST_PATH_X[index])
        call SaveReal(AC_RT_CHARGE_HT, timerId, 6000 + index, AC_RT_HUNTING_BEST_PATH_Y[index])
        set index = index + 1
    endloop
    call AC_RT_LogRoute("event=HUNTING_ROUTE_SELECT routes=" + I2S(AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES) + " new=" + I2S(AC_RT_HUNTING_BEST_ROUTE_NEW_HITS) + " total=" + I2S(AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS) + " length=" + R2S(AC_RT_HUNTING_BEST_PATH_LENGTH) + " turns=" + I2S(AC_RT_HUNTING_BEST_ROUTE_TURN_COUNT) + " target=" + I2S(GetUnitTypeId(target)) + " radius=" + R2S(AC_RT_HUNTING_BEST_TARGET_RADIUS) + " preplanned=1")
    call AC_RT_LogRoute("event=HUNTING_PREPLAN_READY new=" + I2S(AC_RT_HUNTING_BEST_ROUTE_NEW_HITS) + " total=" + I2S(AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS) + " length=" + R2S(AC_RT_HUNTING_BEST_PATH_LENGTH))
    call AC_RT_HuntingReleasePlanning(timerId)
    set target = null
endfunction

function AC_RT_HuntingPlanNext takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group markedTargets = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 75)
    if caster == null or GetUnitTypeId(caster) == 0 or markedTargets == null then
        set caster = null
        set markedTargets = null
        return false
    endif
    call AC_RT_HuntingDiscardPrepared(timerId)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 81)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 90)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 123, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 100, AC_RT_HUNTING_STATE_WAITING)
    set caster = null
    set markedTargets = null
    return true
endfunction

function AC_RT_HuntingFinalizePlanningRound takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group markedTargets = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 75)
    local group segmentHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)
    local unit target = AC_RT_HUNTING_BEST_TARGET
    local integer completed = LoadInteger(AC_RT_CHARGE_HT, timerId, 71)
    local real damageRadius = LoadReal(AC_RT_CHARGE_HT, timerId, 49)
    local boolean releaseFallback
    local integer index
    if target == null and AC_RT_HUNTING_FALLBACK_TARGET != null then
        set target = AC_RT_HUNTING_FALLBACK_TARGET
        set AC_RT_HUNTING_BEST_ROUTE_NEW_HITS = AC_RT_HUNTING_FALLBACK_ROUTE_NEW_HITS
        set AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS = AC_RT_HUNTING_FALLBACK_ROUTE_TOTAL_HITS
        set AC_RT_HUNTING_BEST_ROUTE_TURN_COUNT = AC_RT_HUNTING_FALLBACK_ROUTE_TURN_COUNT
        set AC_RT_HUNTING_BEST_PATH_COUNT = AC_RT_HUNTING_FALLBACK_PATH_COUNT
        set AC_RT_HUNTING_BEST_PATH_LENGTH = AC_RT_HUNTING_FALLBACK_PATH_LENGTH
        set AC_RT_HUNTING_BEST_TARGET_RADIUS = AC_RT_HUNTING_FALLBACK_ROUTE_TARGET_RADIUS
        set AC_RT_HUNTING_BEST_RELEASE_FALLBACK = AC_RT_HUNTING_FALLBACK_RELEASE_FALLBACK
        set AC_RT_HUNTING_BEST_PATH_NEEDS_PIVOT = AC_RT_HUNTING_FALLBACK_PATH_NEEDS_PIVOT
        set AC_RT_HUNTING_BEST_PATH_PIVOT_ANGLE = AC_RT_HUNTING_FALLBACK_PATH_PIVOT_ANGLE
        set AC_RT_HUNTING_BEST_STOP_AFTER = AC_RT_HUNTING_FALLBACK_STOP_AFTER
        set index = 0
        loop
            exitwhen index >= AC_RT_HUNTING_BEST_PATH_COUNT
            set AC_RT_HUNTING_BEST_PATH_X[index] = AC_RT_HUNTING_FALLBACK_PATH_X[index]
            set AC_RT_HUNTING_BEST_PATH_Y[index] = AC_RT_HUNTING_FALLBACK_PATH_Y[index]
            set index = index + 1
        endloop
    endif
    if target == null then
            call AC_RT_LogRoute("event=HUNTING_SKIP reason=NO_TARGET radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " primary=" + R2S(AC_RT_HuntingRangeForUnit(caster)) + " fallback=" + R2S(AC_RT_HuntingFallbackRangeForUnit(caster)) + " completed=" + I2S(completed))
        call AC_RT_HuntingReleasePlanning(timerId)
        set caster = null
        set markedTargets = null
        set segmentHits = null
        return false
    endif
    set releaseFallback = AC_RT_HUNTING_BEST_RELEASE_FALLBACK
    set AC_RT_HUNTING_ROUND_TARGET_RADIUS = AC_RT_HUNTING_BEST_TARGET_RADIUS
    set AC_RT_HUNTING_PATH_COUNT = AC_RT_HUNTING_BEST_PATH_COUNT
    set AC_RT_HUNTING_PATH_LENGTH = AC_RT_HUNTING_BEST_PATH_LENGTH
    set AC_RT_HUNTING_PATH_NEEDS_PIVOT = AC_RT_HUNTING_BEST_PATH_NEEDS_PIVOT
    set AC_RT_HUNTING_PATH_PIVOT_ANGLE = AC_RT_HUNTING_BEST_PATH_PIVOT_ANGLE
    set index = 0
    loop
        exitwhen index >= AC_RT_HUNTING_PATH_COUNT
        set AC_RT_HUNTING_PATH_X[index] = AC_RT_HUNTING_BEST_PATH_X[index]
        set AC_RT_HUNTING_PATH_Y[index] = AC_RT_HUNTING_BEST_PATH_Y[index]
        set index = index + 1
    endloop
    call AC_RT_HuntingInstallPath(timerId)
    if segmentHits == null then
        set segmentHits = CreateGroup()
        call SaveGroupHandle(AC_RT_CHARGE_HT, timerId, 78, segmentHits)
    else
        call GroupClear(segmentHits)
    endif
    call SaveUnitHandle(AC_RT_CHARGE_HT, timerId, 76, target)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 80, 0)
    if releaseFallback then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 79, 1)
    elseif AC_RT_HuntingTargetWithinReleaseDistance(caster, target, damageRadius, GetUnitX(caster), GetUnitY(caster)) then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 79, 0)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 79, 1)
    endif
    if AC_RT_HUNTING_BEST_RELEASE_FALLBACK then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 81, 1)
    else
        call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 81)
    endif
    if AC_RT_HUNTING_BEST_STOP_AFTER then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 114, 1)
    else
        call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 114)
    endif
    call GroupAddUnit(markedTargets, target)
    call AC_RT_HuntingShowSegmentMarker(timerId, caster, completed + 1, AC_RT_HuntingRequiredPursuits(caster))
    call AC_RT_LogRoute("event=HUNTING_ROUTE_SELECT routes=" + I2S(AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES) + " new=" + I2S(AC_RT_HUNTING_BEST_ROUTE_NEW_HITS) + " total=" + I2S(AC_RT_HUNTING_BEST_ROUTE_TOTAL_HITS) + " length=" + R2S(AC_RT_HUNTING_BEST_PATH_LENGTH) + " turns=" + I2S(AC_RT_HUNTING_BEST_ROUTE_TURN_COUNT) + " target=" + I2S(GetUnitTypeId(target)) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS))
    call AC_RT_LogRoute("event=HUNTING_START pursuit=" + I2S(completed + 1) + " radius=" + R2S(AC_RT_HUNTING_ROUND_TARGET_RADIUS) + " pivot=" + AC_RT_DebugBool(AC_RT_HUNTING_PATH_NEEDS_PIVOT) + " target=" + I2S(GetUnitTypeId(target)) + " handle=" + I2S(GetHandleId(target)) + " pathLength=" + R2S(AC_RT_HUNTING_PATH_LENGTH) + " points=" + I2S(AC_RT_HUNTING_PATH_COUNT) + " marked=" + I2S(CountUnitsInGroup(markedTargets)) + " contactReleased=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 79)) + " releaseFallback=" + AC_RT_DebugBool(releaseFallback))
    call AC_RT_HuntingReleasePlanning(timerId)
    set caster = null
    set markedTargets = null
    set segmentHits = null
    set target = null
    return true
endfunction

function AC_RT_HuntingPlanTick takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local integer state = LoadInteger(AC_RT_CHARGE_HT, timerId, 100)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group markedTargets = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 75)
    local unit previousTarget = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 77)
    local unit attemptedTarget
    local boolean preplan = LoadInteger(AC_RT_CHARGE_HT, timerId, 123) != 0
    if caster == null or GetUnitTypeId(caster) == 0 then
        call AC_RT_HuntingReleasePlanning(timerId)
        set caster = null
        set markedTargets = null
        set previousTarget = null
        return
    endif
    if AC_RT_HUNTING_PLAN_OWNER != 0 and AC_RT_HUNTING_PLAN_OWNER != timerId then
        set caster = null
        set markedTargets = null
        set previousTarget = null
        return
    endif
    if state == AC_RT_HUNTING_STATE_WAITING or state == AC_RT_HUNTING_STATE_PRECALC or AC_RT_HUNTING_PLAN_OWNER == 0 then
        set AC_RT_HUNTING_PLAN_OWNER = timerId
        call AC_RT_HuntingBeginPlanningRound(timerId, caster)
        set caster = null
        set markedTargets = null
        set previousTarget = null
        return
    endif
    if state != AC_RT_HUNTING_STATE_ACTIVE then
        set caster = null
        set markedTargets = null
        set previousTarget = null
        return
    endif
    set attemptedTarget = AC_RT_HuntingSelectTarget(timerId, caster, markedTargets, previousTarget)
    if attemptedTarget == null or AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES >= AC_RT_HUNTING_MAX_ROUTE_CANDIDATES or (AC_RT_HUNTING_ROUND_OUTER_ONLY and AC_RT_HUNTING_ROUND_OUTER_CANDIDATES >= AC_RT_HUNTING_FALLBACK_MAX_LOCAL_CANDIDATES) then
        if preplan then
            call AC_RT_HuntingStorePreparedRound(t)
        elseif not AC_RT_HuntingFinalizePlanningRound(t) then
            call AC_RT_FinishCharge(t)
        endif
    endif
    set caster = null
    set markedTargets = null
    set previousTarget = null
    set attemptedTarget = null
endfunction

function AC_RT_HuntingCompleteSegment takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local unit currentTarget = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 76)
    local group segmentHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)
    local integer completed = LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1
    local boolean stopAfterSegment = LoadInteger(AC_RT_CHARGE_HT, timerId, 114) != 0
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 71, completed)
    if currentTarget != null then
        call SaveUnitHandle(AC_RT_CHARGE_HT, timerId, 77, currentTarget)
    endif
    call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 76)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 79)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 80)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 81)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 105)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 113)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 114)
    if segmentHits != null then
        call GroupClear(segmentHits)
    endif
    if caster == null or GetUnitTypeId(caster) == 0 or stopAfterSegment or completed >= AC_RT_HuntingRequiredPursuits(caster) then
        call AC_RT_HuntingDiscardPrepared(timerId)
        set caster = null
        set currentTarget = null
        set segmentHits = null
        return false
    endif
    set caster = null
    set currentTarget = null
    set segmentHits = null
    if AC_RT_HuntingActivatePrepared(t) then
        return true
    endif
    return AC_RT_HuntingPlanNext(t)
endfunction

function AC_RT_HuntingPursuitCollisions takes integer timerId, unit caster, real previousX, real previousY, real nextX, real nextY, real damage, real damageRadius, group uniqueHits, group segmentHits, unit currentTarget, boolean contactReleased returns boolean
    local unit victim
    local group huntingUniqueHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_HIT_SET_KEY)
    local real contactBonus = RMaxBJ(0.0, damageRadius - AC_RT_CHARGE_RADIUS)
    local real contactRadius
    local real distanceSquared
    local real midpointX = (previousX + nextX) * 0.5
    local real midpointY = (previousY + nextY) * 0.5
    local real scanRadius = AC_RT_HUNTING_CONTACT_SCAN_RADIUS + contactBonus
    local boolean hitTarget = false
    if timerId == 0 or caster == null or segmentHits == null then
        return false
    endif
    if AC_RT_CHARGE_CANDIDATE_GROUP == null then
        set AC_RT_CHARGE_CANDIDATE_GROUP = CreateGroup()
    else
        call GroupClear(AC_RT_CHARGE_CANDIDATE_GROUP)
    endif
    call GroupEnumUnitsInRange(AC_RT_CHARGE_CANDIDATE_GROUP, midpointX, midpointY, scanRadius, null)
    loop
        set victim = FirstOfGroup(AC_RT_CHARGE_CANDIDATE_GROUP)
        exitwhen victim == null
        call GroupRemoveUnit(AC_RT_CHARGE_CANDIDATE_GROUP, victim)
        if AC_RT_IsChargeTarget(caster, victim) and not IsUnitInGroup(victim, segmentHits) and (huntingUniqueHits == null or not IsUnitInGroup(victim, huntingUniqueHits)) then
            set contactRadius = AC_RT_HuntingContactRadius(caster, victim, damageRadius)
            set distanceSquared = AC_RT_PointSegmentDistanceSquared(GetUnitX(victim), GetUnitY(victim), previousX, previousY, nextX, nextY)
            if distanceSquared <= contactRadius * contactRadius then
                if victim != currentTarget or contactReleased then
                    call GroupAddUnit(segmentHits, victim)
                    if huntingUniqueHits != null then
                        call GroupAddUnit(huntingUniqueHits, victim)
                    endif
                    if uniqueHits != null and not IsUnitInGroup(victim, uniqueHits) then
                        call GroupAddUnit(uniqueHits, victim)
                    endif
                    call AC_RT_DealChargeDamage("HUNTING", timerId, caster, victim, damage)
                    call AC_RT_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
                    call AC_RT_RefreshHuntingStun(caster, victim)
                    if victim == currentTarget then
                        set hitTarget = true
                    endif
                endif
            endif
        endif
    endloop
    set victim = null
    set huntingUniqueHits = null
    return hitTarget
endfunction

function AC_RT_HuntingBeamScanPendingCollisions takes integer timerId, unit caster, real endX, real endY, real damage, real damageRadius, group uniqueHits, group segmentHits returns nothing
    local real startX = LoadReal(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_COLLISION_SWEEP_X_KEY)
    local real startY = LoadReal(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_COLLISION_SWEEP_Y_KEY)
    local real dx = endX - startX
    local real dy = endY - startY
    if dx * dx + dy * dy > 0.04 then
        call AC_RT_HuntingPursuitCollisions(timerId, caster, startX, startY, endX, endY, damage, damageRadius, uniqueHits, segmentHits, null, true)
        call SaveReal(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_COLLISION_SWEEP_X_KEY, endX)
        call SaveReal(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_COLLISION_SWEEP_Y_KEY, endY)
    endif
endfunction

function AC_RT_HuntingBeamNodeHasHit takes integer node, integer enemyIndex returns boolean
    local integer current = node
    if AC_RT_HUNTING_BEAM_ENEMY_COUNT <= AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS then
        return AC_RT_HUNTING_BEAM_NODE_HIT[node * AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS + enemyIndex]
    endif
    loop
        exitwhen current < 0
        if HaveSavedInteger(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_HIT_PARENT_BASE - enemyIndex, current) then
            return true
        endif
        set current = AC_RT_HUNTING_BEAM_NODE_PARENT[current]
    endloop
    return false
endfunction

function AC_RT_HuntingBeamLoadParentHits takes integer node returns nothing
    local integer enemyIndex = 0
    local integer current
    local integer nodeBase
    local boolean hit
    if AC_RT_HUNTING_BEAM_PARENT_HIT_NODE == node then
        return
    endif
    if AC_RT_HUNTING_BEAM_ENEMY_COUNT <= AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS then
        set nodeBase = node * AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS
        loop
            exitwhen enemyIndex >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
            set AC_RT_HUNTING_BEAM_PARENT_HIT[enemyIndex] = AC_RT_HUNTING_BEAM_NODE_HIT[nodeBase + enemyIndex]
            set enemyIndex = enemyIndex + 1
        endloop
        set AC_RT_HUNTING_BEAM_PARENT_HIT_NODE = node
        return
    endif
    loop
        exitwhen enemyIndex >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
        set hit = false
        set current = node
        loop
            exitwhen current < 0
            set AC_RT_HUNTING_BEAM_PARENT_HOPS = AC_RT_HUNTING_BEAM_PARENT_HOPS + 1
            if HaveSavedInteger(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_HIT_PARENT_BASE - enemyIndex, current) then
                set hit = true
                exitwhen true
            endif
            set current = AC_RT_HUNTING_BEAM_NODE_PARENT[current]
        endloop
        set AC_RT_HUNTING_BEAM_PARENT_HIT[enemyIndex] = hit
        set enemyIndex = enemyIndex + 1
    endloop
    set AC_RT_HUNTING_BEAM_PARENT_HIT_NODE = node
endfunction

function AC_RT_HuntingBeamTrackDirections takes integer processedDirections returns nothing
    if processedDirections > AC_RT_HUNTING_BEAM_MAX_DIRECTIONS_TICK then
        set AC_RT_HUNTING_BEAM_MAX_DIRECTIONS_TICK = processedDirections
    endif
endfunction

function AC_RT_HuntingBeamBeginTickCounters takes nothing returns nothing
    set AC_RT_HUNTING_BEAM_BEFORE_DDA = AC_RT_HUNTING_BEAM_GRID_DDA_CHECKS
    set AC_RT_HUNTING_BEAM_BEFORE_ENEMY = AC_RT_HUNTING_BEAM_ENEMY_CHECKS
    set AC_RT_HUNTING_BEAM_BEFORE_HEAP = AC_RT_HUNTING_BEAM_HEAP_COMPARISONS
endfunction

function AC_RT_HuntingBeamEndTickCounters takes nothing returns nothing
    local integer ddaDelta = AC_RT_HUNTING_BEAM_GRID_DDA_CHECKS - AC_RT_HUNTING_BEAM_BEFORE_DDA
    local integer enemyDelta = AC_RT_HUNTING_BEAM_ENEMY_CHECKS - AC_RT_HUNTING_BEAM_BEFORE_ENEMY
    local integer heapDelta = AC_RT_HUNTING_BEAM_HEAP_COMPARISONS - AC_RT_HUNTING_BEAM_BEFORE_HEAP
    if ddaDelta > AC_RT_HUNTING_BEAM_MAX_TICK_DDA then
        set AC_RT_HUNTING_BEAM_MAX_TICK_DDA = ddaDelta
    endif
    if enemyDelta > AC_RT_HUNTING_BEAM_MAX_TICK_ENEMY then
        set AC_RT_HUNTING_BEAM_MAX_TICK_ENEMY = enemyDelta
    endif
    if heapDelta > AC_RT_HUNTING_BEAM_MAX_TICK_HEAP then
        set AC_RT_HUNTING_BEAM_MAX_TICK_HEAP = heapDelta
    endif
    set AC_RT_HUNTING_BEAM_BEFORE_DDA = AC_RT_HUNTING_BEAM_GRID_DDA_CHECKS
    set AC_RT_HUNTING_BEAM_BEFORE_ENEMY = AC_RT_HUNTING_BEAM_ENEMY_CHECKS
    set AC_RT_HUNTING_BEAM_BEFORE_HEAP = AC_RT_HUNTING_BEAM_HEAP_COMPARISONS
endfunction

function AC_RT_HuntingBeamGridPointClear takes real x, real y returns boolean
    local integer gridX
    local integer gridY
    local integer index
    if AC_RT_HUNTING_BEAM_GRID_WIDTH <= 0 or AC_RT_HUNTING_BEAM_GRID_HEIGHT <= 0 then
        return false
    endif
    set gridX = AC_RT_PathFloor(x / I2R(AC_RT_PATH_CELL_SIZE))
    set gridY = AC_RT_PathFloor(y / I2R(AC_RT_PATH_CELL_SIZE))
    if gridX < AC_RT_HUNTING_BEAM_GRID_MIN_X or gridX >= AC_RT_HUNTING_BEAM_GRID_MIN_X + AC_RT_HUNTING_BEAM_GRID_WIDTH then
        return false
    endif
    if gridY < AC_RT_HUNTING_BEAM_GRID_MIN_Y or gridY >= AC_RT_HUNTING_BEAM_GRID_MIN_Y + AC_RT_HUNTING_BEAM_GRID_HEIGHT then
        return false
    endif
    set index = (gridY - AC_RT_HUNTING_BEAM_GRID_MIN_Y) * AC_RT_HUNTING_BEAM_GRID_WIDTH + (gridX - AC_RT_HUNTING_BEAM_GRID_MIN_X)
    return AC_RT_HUNTING_BEAM_GRID_PASSABLE[index]
endfunction

function AC_RT_HuntingBeamGridCellClear takes integer gridX, integer gridY returns boolean
    local integer index
    if gridX < AC_RT_HUNTING_BEAM_GRID_MIN_X or gridX >= AC_RT_HUNTING_BEAM_GRID_MIN_X + AC_RT_HUNTING_BEAM_GRID_WIDTH then
        return false
    endif
    if gridY < AC_RT_HUNTING_BEAM_GRID_MIN_Y or gridY >= AC_RT_HUNTING_BEAM_GRID_MIN_Y + AC_RT_HUNTING_BEAM_GRID_HEIGHT then
        return false
    endif
    set index = (gridY - AC_RT_HUNTING_BEAM_GRID_MIN_Y) * AC_RT_HUNTING_BEAM_GRID_WIDTH + (gridX - AC_RT_HUNTING_BEAM_GRID_MIN_X)
    return AC_RT_HUNTING_BEAM_GRID_PASSABLE[index]
endfunction

function AC_RT_HuntingBeamGridSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real cellSize = I2R(AC_RT_PATH_CELL_SIZE)
    local integer gridX
    local integer gridY
    local integer endGridX
    local integer endGridY
    local integer stepX = 0
    local integer stepY = 0
    local integer maxSteps
    local integer index
    local real tMaxX = 1000000.0
    local real tMaxY = 1000000.0
    local real tDeltaX = 1000000.0
    local real tDeltaY = 1000000.0
    set AC_RT_HUNTING_BEAM_GRID_DDA_CHECKS = AC_RT_HUNTING_BEAM_GRID_DDA_CHECKS + 1
    if distance <= 0.5 then
        return AC_RT_HuntingBeamGridPointClear(x1, y1)
    endif
    if not AC_RT_HuntingBeamGridPointClear(x2, y2) then
        return false
    endif
    set gridX = AC_RT_PathFloor(x1 / cellSize)
    set gridY = AC_RT_PathFloor(y1 / cellSize)
    set endGridX = AC_RT_PathFloor(x2 / cellSize)
    set endGridY = AC_RT_PathFloor(y2 / cellSize)
    if dx > 0.0 then
        set stepX = 1
        set tMaxX = (I2R((gridX + 1) * AC_RT_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = cellSize / dx
    elseif dx < 0.0 then
        set stepX = -1
        set tMaxX = (I2R(gridX * AC_RT_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = -cellSize / dx
    endif
    if dy > 0.0 then
        set stepY = 1
        set tMaxY = (I2R((gridY + 1) * AC_RT_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = cellSize / dy
    elseif dy < 0.0 then
        set stepY = -1
        set tMaxY = (I2R(gridY * AC_RT_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = -cellSize / dy
    endif
    set maxSteps = endGridX - gridX
    if maxSteps < 0 then
        set maxSteps = -maxSteps
    endif
    set index = endGridY - gridY
    if index < 0 then
        set index = -index
    endif
    set maxSteps = maxSteps + index + 4
    set index = 0
    loop
        exitwhen index >= maxSteps
        if gridX == endGridX and gridY == endGridY then
            return true
        endif
        if tMaxX + 0.0001 < tMaxY then
            set gridX = gridX + stepX
            set tMaxX = tMaxX + tDeltaX
        elseif tMaxY + 0.0001 < tMaxX then
            set gridY = gridY + stepY
            set tMaxY = tMaxY + tDeltaY
        else
            if stepX != 0 and not AC_RT_HuntingBeamGridCellClear(gridX + stepX, gridY) then
                return false
            endif
            if stepY != 0 and not AC_RT_HuntingBeamGridCellClear(gridX, gridY + stepY) then
                return false
            endif
            set gridX = gridX + stepX
            set gridY = gridY + stepY
            set tMaxX = tMaxX + tDeltaX
            set tMaxY = tMaxY + tDeltaY
        endif
        if not AC_RT_HuntingBeamGridCellClear(gridX, gridY) then
            return false
        endif
        set index = index + 1
    endloop
    return false
endfunction

function AC_RT_HuntingBeamBeginBuildingScan takes real startX, real startY, real travelRadius returns boolean
    local real searchRadius
    local real minWorldX
    local real maxWorldX
    local real minWorldY
    local real maxWorldY
    local integer cellCount
    local boolexpr condition
    local rect area
    set AC_RT_BUILDING_BLOCK_ACTIVE = false
    set AC_RT_BUILDING_GRID_WIDTH = 0
    set AC_RT_BUILDING_GRID_HEIGHT = 0
    if AC_RT_HUNTING_BEAM_BUILDING_GROUP != null then
        call DestroyGroup(AC_RT_HUNTING_BEAM_BUILDING_GROUP)
        set AC_RT_HUNTING_BEAM_BUILDING_GROUP = null
    endif
    if travelRadius <= 0.5 or AC_RT_BUILDING_FOOTPRINT_HT == null then
        return true
    endif
    set searchRadius = travelRadius + AC_RT_BUILDING_SCAN_RADIUS
    set minWorldX = startX - searchRadius
    set maxWorldX = startX + searchRadius
    set minWorldY = startY - searchRadius
    set maxWorldY = startY + searchRadius
    set AC_RT_BUILDING_GRID_MIN_X = AC_RT_PathFloor(minWorldX / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_BUILDING_GRID_MIN_Y = AC_RT_PathFloor(minWorldY / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_BUILDING_GRID_WIDTH = AC_RT_PathFloor(maxWorldX / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_BUILDING_GRID_MIN_X + 1
    set AC_RT_BUILDING_GRID_HEIGHT = AC_RT_PathFloor(maxWorldY / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_BUILDING_GRID_MIN_Y + 1
    set cellCount = AC_RT_BUILDING_GRID_WIDTH * AC_RT_BUILDING_GRID_HEIGHT
    if cellCount <= 0 or cellCount > AC_RT_BUILDING_GRID_MAX_CELLS then
        set AC_RT_BUILDING_GRID_WIDTH = 0
        set AC_RT_BUILDING_GRID_HEIGHT = 0
        return true
    endif
    set AC_RT_BUILDING_GRID_STAMP = AC_RT_BUILDING_GRID_STAMP + 1
    if AC_RT_BUILDING_GRID_STAMP <= 0 then
        set AC_RT_BUILDING_GRID_STAMP = 1
    endif
    set AC_RT_BUILDING_BLOCK_ACTIVE = true
    set AC_RT_HUNTING_BEAM_BUILDING_GROUP = CreateGroup()
    set condition = Filter(function AC_RT_StructureFilter)
    set area = Rect(minWorldX, minWorldY, maxWorldX, maxWorldY)
    call GroupEnumUnitsInRect(AC_RT_HUNTING_BEAM_BUILDING_GROUP, area, condition)
    call DestroyBoolExpr(condition)
    call RemoveRect(area)
    set condition = null
    set area = null
    return false
endfunction

function AC_RT_HuntingBeamLoadBuildingSlice takes nothing returns boolean
    local unit structure
    local integer pattern
    local integer processed = 0
    if AC_RT_HUNTING_BEAM_BUILDING_GROUP == null then
        return true
    endif
    loop
        exitwhen processed >= AC_RT_HUNTING_BEAM_BUILDINGS_PER_TICK
        set structure = FirstOfGroup(AC_RT_HUNTING_BEAM_BUILDING_GROUP)
        if structure == null then
            call DestroyGroup(AC_RT_HUNTING_BEAM_BUILDING_GROUP)
            set AC_RT_HUNTING_BEAM_BUILDING_GROUP = null
            return true
        endif
        call GroupRemoveUnit(AC_RT_HUNTING_BEAM_BUILDING_GROUP, structure)
        if AC_RT_IsBlockingStructure(structure) then
            set AC_RT_HUNTING_BEAM_BUILDINGS_SCANNED = AC_RT_HUNTING_BEAM_BUILDINGS_SCANNED + 1
            set pattern = LoadInteger(AC_RT_BUILDING_FOOTPRINT_HT, GetUnitTypeId(structure), 0)
            call AC_RT_MarkBuildingFootprint(structure, pattern)
        endif
        set structure = null
        set processed = processed + 1
    endloop
    if FirstOfGroup(AC_RT_HUNTING_BEAM_BUILDING_GROUP) == null then
        call DestroyGroup(AC_RT_HUNTING_BEAM_BUILDING_GROUP)
        set AC_RT_HUNTING_BEAM_BUILDING_GROUP = null
        return true
    endif
    set structure = null
    return false
endfunction

function AC_RT_HuntingBeamBeginTreeScan takes unit caster, real startX, real startY, real travelRadius returns boolean
    local real clearance = AC_RT_TREE_PATH_RADIUS
    local real searchRadius
    local real minX
    local real maxX
    local real minY
    local real maxY
    local integer cellCount
    set AC_RT_TREE_BLOCK_CELLS = 0
    set AC_RT_TREE_BLOCK_ACTIVE = false
    if AC_RT_HUNTING_BEAM_TREE_FILTER != null then
        call DestroyBoolExpr(AC_RT_HUNTING_BEAM_TREE_FILTER)
        set AC_RT_HUNTING_BEAM_TREE_FILTER = null
    endif
    if travelRadius <= 0.5 then
        return true
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        set clearance = clearance + 32.0
    endif
    set AC_RT_TREE_LOAD_CLEARANCE = clearance
    set searchRadius = travelRadius + clearance
    set minX = startX - searchRadius
    set maxX = startX + searchRadius
    set minY = startY - searchRadius
    set maxY = startY + searchRadius
    set AC_RT_TREE_GRID_MIN_X = AC_RT_PathFloor(minX / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_TREE_GRID_MIN_Y = AC_RT_PathFloor(minY / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_TREE_GRID_WIDTH = AC_RT_PathFloor(maxX / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_TREE_GRID_MIN_X + 1
    set AC_RT_TREE_GRID_HEIGHT = AC_RT_PathFloor(maxY / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_TREE_GRID_MIN_Y + 1
    set cellCount = AC_RT_TREE_GRID_WIDTH * AC_RT_TREE_GRID_HEIGHT
    if cellCount <= 0 or cellCount > AC_RT_TREE_GRID_MAX_CELLS then
        return true
    endif
    set AC_RT_TREE_GRID_STAMP = AC_RT_TREE_GRID_STAMP + 1
    if AC_RT_TREE_GRID_STAMP <= 0 then
        set AC_RT_TREE_GRID_STAMP = 1
    endif
    set AC_RT_TREE_BLOCK_ACTIVE = true
    set AC_RT_HUNTING_BEAM_TREE_MIN_X = minX
    set AC_RT_HUNTING_BEAM_TREE_MAX_X = maxX
    set AC_RT_HUNTING_BEAM_TREE_MIN_Y = minY
    set AC_RT_HUNTING_BEAM_TREE_MAX_Y = maxY
    set AC_RT_HUNTING_BEAM_TREE_CURSOR_X = minX
    set AC_RT_HUNTING_BEAM_TREE_CURSOR_Y = minY
    set AC_RT_HUNTING_BEAM_TREE_FILTER = Filter(function AC_RT_EnumFilter)
    return false
endfunction

function AC_RT_HuntingBeamLoadTreeSlice takes nothing returns boolean
    local rect area
    local real tileMaxX
    local real tileMaxY
    if AC_RT_HUNTING_BEAM_TREE_FILTER == null then
        return true
    endif
    if AC_RT_HUNTING_BEAM_TREE_CURSOR_X >= AC_RT_HUNTING_BEAM_TREE_MAX_X then
        call DestroyBoolExpr(AC_RT_HUNTING_BEAM_TREE_FILTER)
        set AC_RT_HUNTING_BEAM_TREE_FILTER = null
        return true
    endif
    set tileMaxX = RMinBJ(AC_RT_HUNTING_BEAM_TREE_CURSOR_X + AC_RT_HUNTING_BEAM_TREE_TILE_SIZE, AC_RT_HUNTING_BEAM_TREE_MAX_X)
    set tileMaxY = RMinBJ(AC_RT_HUNTING_BEAM_TREE_CURSOR_Y + AC_RT_HUNTING_BEAM_TREE_TILE_SIZE, AC_RT_HUNTING_BEAM_TREE_MAX_Y)
    set area = Rect(AC_RT_HUNTING_BEAM_TREE_CURSOR_X, AC_RT_HUNTING_BEAM_TREE_CURSOR_Y, tileMaxX, tileMaxY)
    call EnumDestructablesInRect(area, AC_RT_HUNTING_BEAM_TREE_FILTER, function AC_RT_TreeBlockCallback)
    call RemoveRect(area)
    set area = null
    set AC_RT_HUNTING_BEAM_TREE_CURSOR_Y = tileMaxY
    if AC_RT_HUNTING_BEAM_TREE_CURSOR_Y >= AC_RT_HUNTING_BEAM_TREE_MAX_Y then
        set AC_RT_HUNTING_BEAM_TREE_CURSOR_Y = AC_RT_HUNTING_BEAM_TREE_MIN_Y
        set AC_RT_HUNTING_BEAM_TREE_CURSOR_X = tileMaxX
    endif
    if AC_RT_HUNTING_BEAM_TREE_CURSOR_X >= AC_RT_HUNTING_BEAM_TREE_MAX_X then
        call DestroyBoolExpr(AC_RT_HUNTING_BEAM_TREE_FILTER)
        set AC_RT_HUNTING_BEAM_TREE_FILTER = null
        return true
    endif
    return false
endfunction

function AC_RT_HuntingBeamBeginGrid takes real centerX, real centerY, real radius returns nothing
    local real extent = radius + I2R(AC_RT_HUNTING_BEAM_GRID_MARGIN)
    local integer cellCount
    set AC_RT_HUNTING_BEAM_GRID_MIN_X = AC_RT_PathFloor((centerX - extent) / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_HUNTING_BEAM_GRID_MIN_Y = AC_RT_PathFloor((centerY - extent) / I2R(AC_RT_PATH_CELL_SIZE))
    set AC_RT_HUNTING_BEAM_GRID_WIDTH = AC_RT_PathFloor((centerX + extent) / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_HUNTING_BEAM_GRID_MIN_X + 1
    set AC_RT_HUNTING_BEAM_GRID_HEIGHT = AC_RT_PathFloor((centerY + extent) / I2R(AC_RT_PATH_CELL_SIZE)) - AC_RT_HUNTING_BEAM_GRID_MIN_Y + 1
    set cellCount = AC_RT_HUNTING_BEAM_GRID_WIDTH * AC_RT_HUNTING_BEAM_GRID_HEIGHT
    set AC_RT_HUNTING_BEAM_GRID_CURSOR = 0
    set AC_RT_HUNTING_BEAM_GRID_READY = false
    set AC_RT_HUNTING_BEAM_GRID_ACTIVE = true
    set AC_RT_HUNTING_BEAM_GRID_CACHE_HITS = 0
    set AC_RT_HUNTING_BEAM_GRID_CACHE_MISSES = 0
    if cellCount <= 0 or cellCount > AC_RT_HUNTING_BEAM_GRID_MAX_CELLS then
        set AC_RT_HUNTING_BEAM_GRID_WIDTH = 0
        set AC_RT_HUNTING_BEAM_GRID_HEIGHT = 0
        set AC_RT_HUNTING_BEAM_GRID_ACTIVE = false
    endif
endfunction

function AC_RT_HuntingBeamLoadGridSlice takes nothing returns boolean
    local integer cellCount = AC_RT_HUNTING_BEAM_GRID_WIDTH * AC_RT_HUNTING_BEAM_GRID_HEIGHT
    local integer index = AC_RT_HUNTING_BEAM_GRID_CURSOR
    local integer row
    local integer column
    local integer worldGridX
    local integer worldGridY
    local integer cacheKey
    local integer cacheMisses = 0
    local integer visited = 0
    local real x
    local real y
    local boolean terrainClear
    if AC_RT_HUNTING_BEAM_GRID_READY then
        return true
    endif
    if cellCount <= 0 then
        return false
    endif
    loop
        exitwhen index >= cellCount or visited >= AC_RT_HUNTING_BEAM_GRID_CACHE_READS_PER_TICK or cacheMisses >= AC_RT_HUNTING_BEAM_GRID_CELLS_PER_TICK
        set row = index / AC_RT_HUNTING_BEAM_GRID_WIDTH
        set column = index - row * AC_RT_HUNTING_BEAM_GRID_WIDTH
        set worldGridX = AC_RT_HUNTING_BEAM_GRID_MIN_X + column
        set worldGridY = AC_RT_HUNTING_BEAM_GRID_MIN_Y + row
        set x = I2R(worldGridX * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
        set y = I2R(worldGridY * AC_RT_PATH_CELL_SIZE) + I2R(AC_RT_PATH_CELL_SIZE) * 0.5
        set cacheKey = (worldGridX + 1024) * 4096 + worldGridY + 1024
        if HaveSavedInteger(AC_RT_HUNTING_TERRAIN_CACHE_HT, 0, cacheKey) then
            set terrainClear = LoadInteger(AC_RT_HUNTING_TERRAIN_CACHE_HT, 0, cacheKey) != 0
            set AC_RT_HUNTING_BEAM_GRID_CACHE_HITS = AC_RT_HUNTING_BEAM_GRID_CACHE_HITS + 1
        else
            set terrainClear = AC_RT_TerrainPointClear(x, y)
            if AC_RT_HUNTING_TERRAIN_CACHE_ENTRIES >= AC_RT_HUNTING_TERRAIN_CACHE_MAX_ENTRIES then
                call FlushChildHashtable(AC_RT_HUNTING_TERRAIN_CACHE_HT, 0)
                set AC_RT_HUNTING_TERRAIN_CACHE_ENTRIES = 0
            endif
            if terrainClear then
                call SaveInteger(AC_RT_HUNTING_TERRAIN_CACHE_HT, 0, cacheKey, 1)
            else
                call SaveInteger(AC_RT_HUNTING_TERRAIN_CACHE_HT, 0, cacheKey, 0)
            endif
            set AC_RT_HUNTING_TERRAIN_CACHE_ENTRIES = AC_RT_HUNTING_TERRAIN_CACHE_ENTRIES + 1
            set AC_RT_HUNTING_BEAM_GRID_CACHE_MISSES = AC_RT_HUNTING_BEAM_GRID_CACHE_MISSES + 1
            set cacheMisses = cacheMisses + 1
        endif
        set AC_RT_HUNTING_BEAM_GRID_PASSABLE[index] = terrainClear and not AC_RT_BuildingPointBlocked(x, y) and not AC_RT_TreeBlocksPoint(x, y)
        set index = index + 1
        set visited = visited + 1
    endloop
    set AC_RT_HUNTING_BEAM_GRID_CURSOR = index
    if index >= cellCount then
        set AC_RT_HUNTING_BEAM_GRID_READY = true
        return true
    endif
    return false
endfunction

function AC_RT_HuntingBeamSegmentClear takes unit caster, real x1, real y1, real x2, real y2, boolean treeBreaking returns boolean
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real length = SquareRoot(dx * dx + dy * dy)
    local real clearance
    local real offsetX
    local real offsetY
    set AC_RT_HUNTING_BEAM_SEGMENT_CHECKS = AC_RT_HUNTING_BEAM_SEGMENT_CHECKS + 1
    if not AC_RT_HuntingBeamGridSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    if length <= 0.5 then
        return true
    endif
    set clearance = AC_RT_HUNTING_BEAM_CLEARANCE
    if clearance <= 0.5 then
        return true
    endif
    set offsetX = -dy / length * clearance
    set offsetY = dx / length * clearance
    if not AC_RT_HuntingBeamGridSegmentClear(x1 + offsetX, y1 + offsetY, x2 + offsetX, y2 + offsetY) then
        return false
    endif
    return AC_RT_HuntingBeamGridSegmentClear(x1 - offsetX, y1 - offsetY, x2 - offsetX, y2 - offsetY)
endfunction

function AC_RT_HuntingBeamAddEnemy takes unit victim, real x, real y, real contactRadius returns nothing
    local integer index
    local integer farthestIndex = -1
    local real dx
    local real dy
    local real distanceSquared
    local real farthestDistanceSquared = -1.0
    if victim == null or contactRadius <= 0.0 then
        return
    endif
    if AC_RT_HUNTING_BEAM_ENEMY_COUNT < AC_RT_HUNTING_BEAM_MAX_ENEMIES then
        set index = AC_RT_HUNTING_BEAM_ENEMY_COUNT
        set AC_RT_HUNTING_BEAM_ENEMY_COUNT = AC_RT_HUNTING_BEAM_ENEMY_COUNT + 1
    else
        set index = 0
        loop
            exitwhen index >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
            set dx = AC_RT_HUNTING_BEAM_ENEMY_X[index] - AC_RT_HUNTING_BEAM_NODE_X[0]
            set dy = AC_RT_HUNTING_BEAM_ENEMY_Y[index] - AC_RT_HUNTING_BEAM_NODE_Y[0]
            set distanceSquared = dx * dx + dy * dy
            if distanceSquared > farthestDistanceSquared then
                set farthestDistanceSquared = distanceSquared
                set farthestIndex = index
            endif
            set index = index + 1
        endloop
        set dx = x - AC_RT_HUNTING_BEAM_NODE_X[0]
        set dy = y - AC_RT_HUNTING_BEAM_NODE_Y[0]
        if dx * dx + dy * dy >= farthestDistanceSquared or farthestIndex < 0 then
            return
        endif
        set index = farthestIndex
    endif
    set AC_RT_HUNTING_BEAM_ENEMY[index] = victim
    set AC_RT_HUNTING_BEAM_ENEMY_X[index] = x
    set AC_RT_HUNTING_BEAM_ENEMY_Y[index] = y
    set AC_RT_HUNTING_BEAM_ENEMY_RADIUS[index] = contactRadius
endfunction

function AC_RT_HuntingBeamCollectEnemies takes integer timerId, unit caster, real centerX, real centerY, real radius, real damageRadius returns nothing
    local unit victim
    local group huntingUniqueHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_HIT_SET_KEY)
    local real dx
    local real dy
    local real radiusSquared = radius * radius
    local real contactRadius
    if AC_RT_HUNTING_BEAM_ENEMY_GROUP == null then
        set AC_RT_HUNTING_BEAM_ENEMY_GROUP = CreateGroup()
    else
        call GroupClear(AC_RT_HUNTING_BEAM_ENEMY_GROUP)
    endif
    call GroupEnumUnitsInRange(AC_RT_HUNTING_BEAM_ENEMY_GROUP, centerX, centerY, radius, null)
    loop
        set victim = FirstOfGroup(AC_RT_HUNTING_BEAM_ENEMY_GROUP)
        exitwhen victim == null
        call GroupRemoveUnit(AC_RT_HUNTING_BEAM_ENEMY_GROUP, victim)
        set dx = GetUnitX(victim) - centerX
        set dy = GetUnitY(victim) - centerY
        if dx * dx + dy * dy <= radiusSquared and AC_RT_IsHuntingTarget(caster, victim) then
            if huntingUniqueHits != null and IsUnitInGroup(victim, huntingUniqueHits) then
                set AC_RT_HUNTING_BEAM_EXCLUDED_ENEMIES = AC_RT_HUNTING_BEAM_EXCLUDED_ENEMIES + 1
            else
                set contactRadius = AC_RT_HuntingContactRadius(caster, victim, damageRadius)
                call AC_RT_HuntingBeamAddEnemy(victim, GetUnitX(victim), GetUnitY(victim), contactRadius)
            endif
        endif
    endloop
    call GroupClear(AC_RT_HUNTING_BEAM_ENEMY_GROUP)
    set victim = null
    set huntingUniqueHits = null
endfunction

function AC_RT_HuntingBeamChildIsBetter takes integer candidate, integer existing returns boolean
    if AC_RT_HUNTING_BEAM_CHILD_HITS[candidate] != AC_RT_HUNTING_BEAM_CHILD_HITS[existing] then
        return AC_RT_HUNTING_BEAM_CHILD_HITS[candidate] > AC_RT_HUNTING_BEAM_CHILD_HITS[existing]
    endif
    if RAbsBJ(AC_RT_HUNTING_BEAM_CHILD_LENGTH[candidate] - AC_RT_HUNTING_BEAM_CHILD_LENGTH[existing]) > 0.001 then
        return AC_RT_HUNTING_BEAM_CHILD_LENGTH[candidate] < AC_RT_HUNTING_BEAM_CHILD_LENGTH[existing]
    endif
    if RAbsBJ(AC_RT_HUNTING_BEAM_CHILD_TURN[candidate] - AC_RT_HUNTING_BEAM_CHILD_TURN[existing]) > 0.0001 then
        return AC_RT_HUNTING_BEAM_CHILD_TURN[candidate] < AC_RT_HUNTING_BEAM_CHILD_TURN[existing]
    endif
    return AC_RT_HUNTING_BEAM_CHILD_ACUTE[candidate] < AC_RT_HUNTING_BEAM_CHILD_ACUTE[existing]
endfunction

function AC_RT_HuntingBeamRouteIsBetter takes integer hits, real length, real turnTotal, integer acuteTurns returns boolean
    if hits <= 0 then
        return false
    endif
    if AC_RT_HUNTING_BEAM_BEST_NODE < 0 then
        return true
    endif
    if hits != AC_RT_HUNTING_BEAM_BEST_HITS then
        return hits > AC_RT_HUNTING_BEAM_BEST_HITS
    endif
    if RAbsBJ(length - AC_RT_HUNTING_BEAM_BEST_LENGTH) > 0.001 then
        return length < AC_RT_HUNTING_BEAM_BEST_LENGTH
    endif
    if RAbsBJ(turnTotal - AC_RT_HUNTING_BEAM_BEST_TURN) > 0.0001 then
        return turnTotal < AC_RT_HUNTING_BEAM_BEST_TURN
    endif
    return acuteTurns < AC_RT_HUNTING_BEAM_BEST_ACUTE
endfunction

function AC_RT_HuntingBeamAppendChild takes integer parent, integer hits, real x, real y, real angle, real length, real turnTotal, integer acuteTurns returns integer
    local integer child
    if AC_RT_HUNTING_BEAM_CHILD_COUNT >= AC_RT_HUNTING_BEAM_CHILD_CAPACITY then
        return -1
    endif
    set child = AC_RT_HUNTING_BEAM_CHILD_COUNT
    set AC_RT_HUNTING_BEAM_CHILD_COUNT = AC_RT_HUNTING_BEAM_CHILD_COUNT + 1
    set AC_RT_HUNTING_BEAM_CHILD_PARENT[child] = parent
    set AC_RT_HUNTING_BEAM_CHILD_HITS[child] = hits
    set AC_RT_HUNTING_BEAM_CHILD_ACUTE[child] = acuteTurns
    set AC_RT_HUNTING_BEAM_CHILD_X[child] = x
    set AC_RT_HUNTING_BEAM_CHILD_Y[child] = y
    set AC_RT_HUNTING_BEAM_CHILD_ANGLE[child] = angle
    set AC_RT_HUNTING_BEAM_CHILD_LENGTH[child] = length
    set AC_RT_HUNTING_BEAM_CHILD_TURN[child] = turnTotal
    return child
endfunction

function AC_RT_HuntingBeamSetChildNewHits takes integer child, integer newHitCount returns nothing
    local integer index = 0
    local integer base
    if child < 0 then
        return
    endif
    set AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[child] = newHitCount
    set base = child * AC_RT_HUNTING_BEAM_MAX_ENEMIES
    loop
        exitwhen index >= newHitCount
        set AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[base + index] = AC_RT_HUNTING_BEAM_TEMP_HIT_INDEX[index]
        set index = index + 1
    endloop
endfunction

function AC_RT_HuntingBeamCopyChildNewHits takes integer destination, integer source returns nothing
    local integer index = 0
    local integer count = AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[source]
    local integer destinationBase = destination * AC_RT_HUNTING_BEAM_MAX_ENEMIES
    local integer sourceBase = source * AC_RT_HUNTING_BEAM_MAX_ENEMIES
    set AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[destination] = count
    loop
        exitwhen index >= count
        set AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[destinationBase + index] = AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[sourceBase + index]
        set index = index + 1
    endloop
endfunction

function AC_RT_HuntingBeamCommitHeapSiftDown takes integer index, integer count returns nothing
    local integer value = AC_RT_HUNTING_BEAM_COMMIT_HEAP[index]
    local integer child
    local integer right
    local integer worst
    loop
        set child = index * 2 + 1
        exitwhen child >= count
        set right = child + 1
        set worst = child
        set AC_RT_HUNTING_BEAM_HEAP_COMPARISONS = AC_RT_HUNTING_BEAM_HEAP_COMPARISONS + 1
        if right < count and AC_RT_HuntingBeamChildIsBetter(AC_RT_HUNTING_BEAM_COMMIT_HEAP[child], AC_RT_HUNTING_BEAM_COMMIT_HEAP[right]) then
            set worst = right
        endif
        set AC_RT_HUNTING_BEAM_HEAP_COMPARISONS = AC_RT_HUNTING_BEAM_HEAP_COMPARISONS + 1
        if not AC_RT_HuntingBeamChildIsBetter(value, AC_RT_HUNTING_BEAM_COMMIT_HEAP[worst]) then
            exitwhen true
        endif
        set AC_RT_HUNTING_BEAM_COMMIT_HEAP[index] = AC_RT_HUNTING_BEAM_COMMIT_HEAP[worst]
        set index = worst
    endloop
    set AC_RT_HUNTING_BEAM_COMMIT_HEAP[index] = value
endfunction

function AC_RT_HuntingBeamBuildCommitQueue takes nothing returns nothing
    local integer queueCount = AC_RT_HUNTING_BEAM_CHILD_COUNT
    local integer index
    local integer remaining
    if queueCount > AC_RT_HUNTING_BEAM_WIDTH then
        set queueCount = AC_RT_HUNTING_BEAM_WIDTH
    endif
    set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_COUNT = queueCount
    if queueCount <= 0 then
        set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_READY = true
        return
    endif
    set index = 0
    loop
        exitwhen index >= queueCount
        set AC_RT_HUNTING_BEAM_COMMIT_HEAP[index] = index
        set index = index + 1
    endloop
    set index = queueCount / 2 - 1
    loop
        exitwhen index < 0
        call AC_RT_HuntingBeamCommitHeapSiftDown(index, queueCount)
        set index = index - 1
    endloop
    set index = queueCount
    loop
        exitwhen index >= AC_RT_HUNTING_BEAM_CHILD_COUNT
        set AC_RT_HUNTING_BEAM_HEAP_COMPARISONS = AC_RT_HUNTING_BEAM_HEAP_COMPARISONS + 1
        if AC_RT_HuntingBeamChildIsBetter(index, AC_RT_HUNTING_BEAM_COMMIT_HEAP[0]) then
            set AC_RT_HUNTING_BEAM_COMMIT_HEAP[0] = index
            call AC_RT_HuntingBeamCommitHeapSiftDown(0, queueCount)
        endif
        set index = index + 1
    endloop
    set remaining = queueCount
    loop
        exitwhen remaining <= 0
        set AC_RT_HUNTING_BEAM_COMMIT_QUEUE[remaining - 1] = AC_RT_HUNTING_BEAM_COMMIT_HEAP[0]
        set remaining = remaining - 1
        if remaining > 0 then
            set AC_RT_HUNTING_BEAM_COMMIT_HEAP[0] = AC_RT_HUNTING_BEAM_COMMIT_HEAP[remaining]
            call AC_RT_HuntingBeamCommitHeapSiftDown(0, remaining)
        endif
    endloop
    set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_READY = true
endfunction

function AC_RT_HuntingBeamRemoveChild takes integer index returns nothing
    local integer last = AC_RT_HUNTING_BEAM_CHILD_COUNT - 1
    local integer newHitCount
    local integer destinationBase
    local integer sourceBase
    local integer hitIndex
    if index < 0 or index > last then
        return
    endif
    if index != last then
        set AC_RT_HUNTING_BEAM_CHILD_PARENT[index] = AC_RT_HUNTING_BEAM_CHILD_PARENT[last]
        set AC_RT_HUNTING_BEAM_CHILD_HITS[index] = AC_RT_HUNTING_BEAM_CHILD_HITS[last]
        set AC_RT_HUNTING_BEAM_CHILD_ACUTE[index] = AC_RT_HUNTING_BEAM_CHILD_ACUTE[last]
        set AC_RT_HUNTING_BEAM_CHILD_X[index] = AC_RT_HUNTING_BEAM_CHILD_X[last]
        set AC_RT_HUNTING_BEAM_CHILD_Y[index] = AC_RT_HUNTING_BEAM_CHILD_Y[last]
        set AC_RT_HUNTING_BEAM_CHILD_ANGLE[index] = AC_RT_HUNTING_BEAM_CHILD_ANGLE[last]
        set AC_RT_HUNTING_BEAM_CHILD_LENGTH[index] = AC_RT_HUNTING_BEAM_CHILD_LENGTH[last]
        set AC_RT_HUNTING_BEAM_CHILD_TURN[index] = AC_RT_HUNTING_BEAM_CHILD_TURN[last]
        set newHitCount = AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[last]
        set AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[index] = newHitCount
        set destinationBase = index * AC_RT_HUNTING_BEAM_MAX_ENEMIES
        set sourceBase = last * AC_RT_HUNTING_BEAM_MAX_ENEMIES
        set hitIndex = 0
        loop
            exitwhen hitIndex >= newHitCount
            set AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[destinationBase + hitIndex] = AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[sourceBase + hitIndex]
            set hitIndex = hitIndex + 1
        endloop
    endif
    set AC_RT_HUNTING_BEAM_CHILD_COUNT = last
endfunction

function AC_RT_HuntingBeamCommitChildren takes nothing returns boolean
    local integer kept = AC_RT_HUNTING_BEAM_COMMIT_KEPT
    local integer total = AC_RT_HUNTING_BEAM_COMMIT_QUEUE_COUNT
    local integer processed = 0
    local integer child
    local integer parent
    local integer node
    local integer newHitCount
    local integer newHitOffset
    local integer newHitIndex
    local integer enemyIndex
    local integer hitSlot
    local integer parentHitBase
    local integer nodeHitBase
    local boolean done = false
    loop
        exitwhen kept >= total or processed >= AC_RT_HUNTING_BEAM_COMMITS_PER_TICK
        if AC_RT_HUNTING_BEAM_NODE_COUNT >= AC_RT_HUNTING_BEAM_MAX_NODES then
            set done = true
            exitwhen true
        endif
        set child = AC_RT_HUNTING_BEAM_COMMIT_QUEUE[kept]
        set parent = AC_RT_HUNTING_BEAM_CHILD_PARENT[child]
        set node = AC_RT_HUNTING_BEAM_NODE_COUNT
        set AC_RT_HUNTING_BEAM_NODE_COUNT = node + 1
        set AC_RT_HUNTING_BEAM_COMMIT_NODES = AC_RT_HUNTING_BEAM_COMMIT_NODES + 1
        set AC_RT_HUNTING_BEAM_NODE_PARENT[node] = parent
        set AC_RT_HUNTING_BEAM_NODE_DEPTH[node] = AC_RT_HUNTING_BEAM_NODE_DEPTH[parent] + 1
        set AC_RT_HUNTING_BEAM_NODE_HITS[node] = AC_RT_HUNTING_BEAM_CHILD_HITS[child]
        set AC_RT_HUNTING_BEAM_NODE_ACUTE[node] = AC_RT_HUNTING_BEAM_CHILD_ACUTE[child]
        set AC_RT_HUNTING_BEAM_NODE_X[node] = AC_RT_HUNTING_BEAM_CHILD_X[child]
        set AC_RT_HUNTING_BEAM_NODE_Y[node] = AC_RT_HUNTING_BEAM_CHILD_Y[child]
        set AC_RT_HUNTING_BEAM_NODE_ANGLE[node] = AC_RT_HUNTING_BEAM_CHILD_ANGLE[child]
        set AC_RT_HUNTING_BEAM_NODE_LENGTH[node] = AC_RT_HUNTING_BEAM_CHILD_LENGTH[child]
        set AC_RT_HUNTING_BEAM_NODE_TURN[node] = AC_RT_HUNTING_BEAM_CHILD_TURN[child]
        set newHitCount = AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[child]
        set newHitOffset = child * AC_RT_HUNTING_BEAM_MAX_ENEMIES
        set newHitIndex = 0
        if AC_RT_HUNTING_BEAM_ENEMY_COUNT <= AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS then
            set parentHitBase = parent * AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS
            set nodeHitBase = node * AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS
            set hitSlot = 0
            loop
                exitwhen hitSlot >= AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS
                set AC_RT_HUNTING_BEAM_NODE_HIT[nodeHitBase + hitSlot] = AC_RT_HUNTING_BEAM_NODE_HIT[parentHitBase + hitSlot]
                set hitSlot = hitSlot + 1
            endloop
            loop
                exitwhen newHitIndex >= newHitCount
                set enemyIndex = AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[newHitOffset + newHitIndex]
                set AC_RT_HUNTING_BEAM_NODE_HIT[nodeHitBase + enemyIndex] = true
                set AC_RT_HUNTING_BEAM_NEW_HIT_WRITES = AC_RT_HUNTING_BEAM_NEW_HIT_WRITES + 1
                set newHitIndex = newHitIndex + 1
            endloop
        else
            loop
                exitwhen newHitIndex >= newHitCount
                set enemyIndex = AC_RT_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[newHitOffset + newHitIndex]
                call SaveInteger(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_HIT_PARENT_BASE - enemyIndex, node, 1)
                set AC_RT_HUNTING_BEAM_NEW_HIT_WRITES = AC_RT_HUNTING_BEAM_NEW_HIT_WRITES + 1
                set newHitIndex = newHitIndex + 1
            endloop
        endif
        set AC_RT_HUNTING_BEAM_NODES[kept] = node
        set kept = kept + 1
        if AC_RT_HuntingBeamRouteIsBetter(AC_RT_HUNTING_BEAM_NODE_HITS[node], AC_RT_HUNTING_BEAM_NODE_LENGTH[node], AC_RT_HUNTING_BEAM_NODE_TURN[node], AC_RT_HUNTING_BEAM_NODE_ACUTE[node]) then
            set AC_RT_HUNTING_BEAM_BEST_NODE = node
            set AC_RT_HUNTING_BEAM_BEST_HITS = AC_RT_HUNTING_BEAM_NODE_HITS[node]
            set AC_RT_HUNTING_BEAM_BEST_LENGTH = AC_RT_HUNTING_BEAM_NODE_LENGTH[node]
            set AC_RT_HUNTING_BEAM_BEST_TURN = AC_RT_HUNTING_BEAM_NODE_TURN[node]
            set AC_RT_HUNTING_BEAM_BEST_ACUTE = AC_RT_HUNTING_BEAM_NODE_ACUTE[node]
        endif
        set processed = processed + 1
    endloop
    set AC_RT_HUNTING_BEAM_COMMIT_KEPT = kept
    if done or kept >= total or AC_RT_HUNTING_BEAM_NODE_COUNT >= AC_RT_HUNTING_BEAM_MAX_NODES then
        set AC_RT_HUNTING_BEAM_COUNT = kept
        set AC_RT_HUNTING_BEAM_CHILD_COUNT = 0
        if AC_RT_HUNTING_BEAM_DEDUP_KEY != 0 then
            call FlushChildHashtable(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_DEDUP_KEY)
            set AC_RT_HUNTING_BEAM_DEDUP_KEY = 0
        endif
        set AC_RT_HUNTING_BEAM_COMMIT_KEPT = 0
        set AC_RT_HUNTING_BEAM_COMMIT_ACTIVE = false
        set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_COUNT = 0
        set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_READY = false
        set AC_RT_HUNTING_BEAM_PARENT_CURSOR = 0
        set AC_RT_HUNTING_BEAM_DIRECTION_CURSOR = 0
        return true
    endif
    return false
endfunction

function AC_RT_HuntingBeamGenerateChildren takes integer timerId, unit caster, boolean treeBreaking returns boolean
    local integer parentIndex
    local integer parentEnd
    local integer directionIndex
    local integer directionCount
    local integer guideEnemy = -1
    local integer guideCandidate
    local integer parent
    local integer enemyIndex
    local integer newHits
    local integer totalHits
    local integer acuteTurns
    local integer child
    local integer existing
    local integer cellX
    local integer cellY
    local integer angleBucket
    local integer childKey
    local integer processedDirections = 0
    local real centerX = LoadReal(AC_RT_CHARGE_HT, timerId, 140)
    local real centerY = LoadReal(AC_RT_CHARGE_HT, timerId, 141)
    local real radius = LoadReal(AC_RT_CHARGE_HT, timerId, 142)
    local real budget = LoadReal(AC_RT_CHARGE_HT, timerId, 143)
    local real radiusSquared = radius * radius
    local real directionDelta
    local real nextAngle
    local real nextX
    local real nextY
    local real nextLength
    local real turnTotal
    local real moveLength
    local real directionX
    local real directionY
    local real relativeX
    local real relativeY
    local real rayProjection
    local real rayConstant
    local real discriminant
    local real circleDistance
    local real guideDistanceSquared
    local real guideBestDistanceSquared
    local real guideAngle
    local real guideDelta
    local real dx
    local real dy
    local real distanceSquared
    local real contactRadiusSquared
    local real segmentMinX
    local real segmentMaxX
    local real segmentMinY
    local real segmentMaxY
    local real enemyX
    local real enemyY
    local real enemyRadius
    if AC_RT_HUNTING_BEAM_COMMIT_ACTIVE then
        if not AC_RT_HUNTING_BEAM_COMMIT_QUEUE_READY then
            call AC_RT_HuntingBeamBuildCommitQueue()
        endif
        return AC_RT_HuntingBeamCommitChildren()
    endif
    if AC_RT_HUNTING_BEAM_COUNT <= 0 then
        return true
    endif
    set AC_RT_HUNTING_BEAM_GENERATE_CALLS = AC_RT_HUNTING_BEAM_GENERATE_CALLS + 1
    if AC_RT_HUNTING_BEAM_PARENT_CURSOR >= AC_RT_HUNTING_BEAM_COUNT then
        set AC_RT_HUNTING_BEAM_PARENT_CURSOR = 0
    endif
    if AC_RT_HUNTING_BEAM_PARENT_CURSOR == 0 and AC_RT_HUNTING_BEAM_DIRECTION_CURSOR == 0 then
        set AC_RT_HUNTING_BEAM_CHILD_COUNT = 0
        set AC_RT_HUNTING_BEAM_PARENT_HIT_NODE = -1
        set AC_RT_HUNTING_BEAM_SEARCH_STAMP = AC_RT_HUNTING_BEAM_SEARCH_STAMP + 1
        if AC_RT_HUNTING_BEAM_SEARCH_STAMP > 2000000000 then
            set AC_RT_HUNTING_BEAM_SEARCH_STAMP = 1
        endif
        set AC_RT_HUNTING_BEAM_DEDUP_KEY = AC_RT_HUNTING_BEAM_DEDUP_PARENT_BASE - AC_RT_HUNTING_BEAM_SEARCH_STAMP
    endif
    set parentIndex = AC_RT_HUNTING_BEAM_PARENT_CURSOR
    set parentEnd = parentIndex + AC_RT_HUNTING_BEAM_PARENTS_PER_TICK
    if parentEnd > AC_RT_HUNTING_BEAM_COUNT then
        set parentEnd = AC_RT_HUNTING_BEAM_COUNT
    endif
    loop
        exitwhen parentIndex >= parentEnd
        set parent = AC_RT_HUNTING_BEAM_NODES[parentIndex]
        call AC_RT_HuntingBeamLoadParentHits(parent)
        set guideEnemy = -1
        set guideBestDistanceSquared = 999999999.0
        if AC_RT_HUNTING_BEAM_NODE_DEPTH[parent] > 0 then
            set guideCandidate = 0
            loop
                exitwhen guideCandidate >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
                if not AC_RT_HUNTING_BEAM_PARENT_HIT[guideCandidate] then
                    set dx = AC_RT_HUNTING_BEAM_ENEMY_X[guideCandidate] - AC_RT_HUNTING_BEAM_NODE_X[parent]
                    set dy = AC_RT_HUNTING_BEAM_ENEMY_Y[guideCandidate] - AC_RT_HUNTING_BEAM_NODE_Y[parent]
                    set guideDistanceSquared = dx * dx + dy * dy
                    if guideDistanceSquared < guideBestDistanceSquared then
                        set guideBestDistanceSquared = guideDistanceSquared
                        set guideEnemy = guideCandidate
                    endif
                endif
                set guideCandidate = guideCandidate + 1
            endloop
        endif
        if AC_RT_HUNTING_BEAM_NODE_DEPTH[parent] == 0 then
            set directionCount = AC_RT_HUNTING_BEAM_INITIAL_DIRECTIONS
        else
            set directionCount = AC_RT_HUNTING_BEAM_DIRECTIONS
            if guideEnemy >= 0 and AC_RT_HUNTING_BEAM_GUIDE_DIRECTIONS > 0 then
                set directionCount = directionCount + AC_RT_HUNTING_BEAM_GUIDE_DIRECTIONS
            endif
        endif
        set directionIndex = AC_RT_HUNTING_BEAM_DIRECTION_CURSOR
        loop
            exitwhen directionIndex >= directionCount
            if AC_RT_HUNTING_BEAM_NODE_DEPTH[parent] == 0 then
                set directionDelta = 0.0
                set nextAngle = 2.0 * bj_PI * I2R(directionIndex) / I2R(directionCount)
            elseif guideEnemy >= 0 and directionIndex >= AC_RT_HUNTING_BEAM_DIRECTIONS then
                set guideAngle = Atan2(AC_RT_HUNTING_BEAM_ENEMY_Y[guideEnemy] - AC_RT_HUNTING_BEAM_NODE_Y[parent], AC_RT_HUNTING_BEAM_ENEMY_X[guideEnemy] - AC_RT_HUNTING_BEAM_NODE_X[parent])
                set guideDelta = Atan2(Sin(guideAngle - AC_RT_HUNTING_BEAM_NODE_ANGLE[parent]), Cos(guideAngle - AC_RT_HUNTING_BEAM_NODE_ANGLE[parent]))
                set directionDelta = guideDelta
                set nextAngle = Atan2(Sin(guideAngle), Cos(guideAngle))
            else
                set directionDelta = I2R(directionIndex - 2) * AC_RT_HUNTING_BEAM_TURN_STEP
                set nextAngle = Atan2(Sin(AC_RT_HUNTING_BEAM_NODE_ANGLE[parent] + directionDelta), Cos(AC_RT_HUNTING_BEAM_NODE_ANGLE[parent] + directionDelta))
            endif
            set directionX = Cos(nextAngle)
            set directionY = Sin(nextAngle)
            set moveLength = RMinBJ(AC_RT_HUNTING_BEAM_STEP, budget - AC_RT_HUNTING_BEAM_NODE_LENGTH[parent])
            set relativeX = AC_RT_HUNTING_BEAM_NODE_X[parent] - centerX
            set relativeY = AC_RT_HUNTING_BEAM_NODE_Y[parent] - centerY
            set rayProjection = relativeX * directionX + relativeY * directionY
            set rayConstant = relativeX * relativeX + relativeY * relativeY - radiusSquared
            set discriminant = rayProjection * rayProjection - rayConstant
            if moveLength > 0.5 and discriminant >= 0.0 then
                set circleDistance = -rayProjection + SquareRoot(discriminant)
                if circleDistance < moveLength then
                    set moveLength = circleDistance
                endif
            else
                set moveLength = 0.0
            endif
            if moveLength > 0.5 then
                set nextX = AC_RT_HUNTING_BEAM_NODE_X[parent] + directionX * moveLength
                set nextY = AC_RT_HUNTING_BEAM_NODE_Y[parent] + directionY * moveLength
                set nextLength = AC_RT_HUNTING_BEAM_NODE_LENGTH[parent] + moveLength
                set dx = nextX - centerX
                set dy = nextY - centerY
                if nextLength <= budget + 0.001 and dx * dx + dy * dy <= radiusSquared + 0.01 and AC_RT_HuntingBeamSegmentClear(caster, AC_RT_HUNTING_BEAM_NODE_X[parent], AC_RT_HUNTING_BEAM_NODE_Y[parent], nextX, nextY, treeBreaking) then
                set newHits = 0
                set segmentMinX = RMinBJ(AC_RT_HUNTING_BEAM_NODE_X[parent], nextX)
                set segmentMaxX = RMaxBJ(AC_RT_HUNTING_BEAM_NODE_X[parent], nextX)
                set segmentMinY = RMinBJ(AC_RT_HUNTING_BEAM_NODE_Y[parent], nextY)
                set segmentMaxY = RMaxBJ(AC_RT_HUNTING_BEAM_NODE_Y[parent], nextY)
                set enemyIndex = 0
                loop
                    exitwhen enemyIndex >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
                    set enemyX = AC_RT_HUNTING_BEAM_ENEMY_X[enemyIndex]
                    set enemyY = AC_RT_HUNTING_BEAM_ENEMY_Y[enemyIndex]
                    set enemyRadius = AC_RT_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex]
                    if enemyX + enemyRadius >= segmentMinX and enemyX - enemyRadius <= segmentMaxX and enemyY + enemyRadius >= segmentMinY and enemyY - enemyRadius <= segmentMaxY then
                        set AC_RT_HUNTING_BEAM_ENEMY_CHECKS = AC_RT_HUNTING_BEAM_ENEMY_CHECKS + 1
                        set distanceSquared = AC_RT_PointSegmentDistanceSquared(enemyX, enemyY, AC_RT_HUNTING_BEAM_NODE_X[parent], AC_RT_HUNTING_BEAM_NODE_Y[parent], nextX, nextY)
                        set contactRadiusSquared = enemyRadius * enemyRadius
                        if distanceSquared <= contactRadiusSquared and not AC_RT_HUNTING_BEAM_PARENT_HIT[enemyIndex] then
                            set AC_RT_HUNTING_BEAM_TEMP_HIT_INDEX[newHits] = enemyIndex
                            set newHits = newHits + 1
                        endif
                    endif
                    set enemyIndex = enemyIndex + 1
                endloop
                set totalHits = AC_RT_HUNTING_BEAM_NODE_HITS[parent] + newHits
                set turnTotal = AC_RT_HUNTING_BEAM_NODE_TURN[parent] + RAbsBJ(directionDelta)
                set acuteTurns = AC_RT_HUNTING_BEAM_NODE_ACUTE[parent]
                if RAbsBJ(directionDelta) >= AC_RT_HUNTING_BEAM_ACUTE_TURN then
                    set acuteTurns = acuteTurns + 1
                endif
                set cellX = AC_RT_PathFloor((nextX - centerX) / 64.0) + 16
                set cellY = AC_RT_PathFloor((nextY - centerY) / 64.0) + 16
                if cellX < 0 then
                    set cellX = 0
                elseif cellX > 32 then
                    set cellX = 32
                endif
                if cellY < 0 then
                    set cellY = 0
                elseif cellY > 32 then
                    set cellY = 32
                endif
                set angleBucket = R2I((nextAngle + bj_PI) / (bj_PI / 16.0))
                if angleBucket < 0 then
                    set angleBucket = 0
                elseif angleBucket > 31 then
                    set angleBucket = 31
                endif
                set childKey = (((cellX * 33 + cellY) * 32 + angleBucket) * (AC_RT_HUNTING_BEAM_MAX_ENEMIES + 1) + totalHits)
                set AC_RT_HUNTING_BEAM_DEDUP_CHECKS = AC_RT_HUNTING_BEAM_DEDUP_CHECKS + 1
                if HaveSavedInteger(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_DEDUP_KEY, childKey) then
                    set existing = LoadInteger(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_DEDUP_KEY, childKey)
                    set child = AC_RT_HuntingBeamAppendChild(parent, totalHits, nextX, nextY, nextAngle, nextLength, turnTotal, acuteTurns)
                    if child >= 0 then
                        call AC_RT_HuntingBeamSetChildNewHits(child, newHits)
                        if AC_RT_HuntingBeamChildIsBetter(child, existing) then
                            set AC_RT_HUNTING_BEAM_CHILD_PARENT[existing] = AC_RT_HUNTING_BEAM_CHILD_PARENT[child]
                            set AC_RT_HUNTING_BEAM_CHILD_HITS[existing] = AC_RT_HUNTING_BEAM_CHILD_HITS[child]
                            set AC_RT_HUNTING_BEAM_CHILD_ACUTE[existing] = AC_RT_HUNTING_BEAM_CHILD_ACUTE[child]
                            set AC_RT_HUNTING_BEAM_CHILD_X[existing] = AC_RT_HUNTING_BEAM_CHILD_X[child]
                            set AC_RT_HUNTING_BEAM_CHILD_Y[existing] = AC_RT_HUNTING_BEAM_CHILD_Y[child]
                            set AC_RT_HUNTING_BEAM_CHILD_ANGLE[existing] = AC_RT_HUNTING_BEAM_CHILD_ANGLE[child]
                            set AC_RT_HUNTING_BEAM_CHILD_LENGTH[existing] = AC_RT_HUNTING_BEAM_CHILD_LENGTH[child]
                            set AC_RT_HUNTING_BEAM_CHILD_TURN[existing] = AC_RT_HUNTING_BEAM_CHILD_TURN[child]
                            call AC_RT_HuntingBeamCopyChildNewHits(existing, child)
                        endif
                        call AC_RT_HuntingBeamRemoveChild(child)
                    endif
                else
                    set child = AC_RT_HuntingBeamAppendChild(parent, totalHits, nextX, nextY, nextAngle, nextLength, turnTotal, acuteTurns)
                    if child >= 0 then
                        call AC_RT_HuntingBeamSetChildNewHits(child, newHits)
                        call SaveInteger(AC_RT_CHARGE_HT, AC_RT_HUNTING_BEAM_DEDUP_KEY, childKey, child)
                    endif
                endif
                endif
            endif
            set directionIndex = directionIndex + 1
            set processedDirections = processedDirections + 1
            set AC_RT_HUNTING_BEAM_DIRECTIONS_SCANNED = AC_RT_HUNTING_BEAM_DIRECTIONS_SCANNED + 1
            if directionIndex < directionCount and processedDirections >= AC_RT_HUNTING_BEAM_DIRECTIONS_PER_TICK then
                set AC_RT_HUNTING_BEAM_PARENT_CURSOR = parentIndex
                set AC_RT_HUNTING_BEAM_DIRECTION_CURSOR = directionIndex
                call AC_RT_HuntingBeamTrackDirections(processedDirections)
                return false
            endif
        endloop
        set AC_RT_HUNTING_BEAM_DIRECTION_CURSOR = 0
        set parentIndex = parentIndex + 1
        if parentIndex < parentEnd and processedDirections >= AC_RT_HUNTING_BEAM_DIRECTIONS_PER_TICK then
            exitwhen true
        endif
    endloop
    set AC_RT_HUNTING_BEAM_PARENT_CURSOR = parentIndex
    if AC_RT_HUNTING_BEAM_PARENT_CURSOR < AC_RT_HUNTING_BEAM_COUNT then
        call AC_RT_HuntingBeamTrackDirections(processedDirections)
        return false
    endif
    set AC_RT_HUNTING_BEAM_PARENT_CURSOR = 0
    set AC_RT_HUNTING_BEAM_DIRECTION_CURSOR = 0
    set AC_RT_HUNTING_BEAM_COMMIT_ACTIVE = true
    set AC_RT_HUNTING_BEAM_COMMIT_KEPT = 0
    set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_READY = false
    call AC_RT_HuntingBeamTrackDirections(processedDirections)
    return false
endfunction

function AC_RT_HuntingBeamPrepare takes integer timerId, unit caster returns nothing
    local real centerX = LoadReal(AC_RT_CHARGE_HT, timerId, 140)
    local real centerY = LoadReal(AC_RT_CHARGE_HT, timerId, 141)
    local real radius = LoadReal(AC_RT_CHARGE_HT, timerId, 142)
    local real clearance = 32.0
    local integer hitSlot = 0
    if clearance < 0.0 then
        set clearance = 0.0
    endif
    set AC_RT_HUNTING_BEAM_CLEARANCE = clearance + AC_RT_HUNTING_CONTACT_PADDING
    set AC_RT_HUNTING_BEAM_OWNER = timerId
    set AC_RT_HUNTING_BEAM_NODE_COUNT = 1
    set AC_RT_HUNTING_BEAM_NODE_PARENT[0] = -1
    set AC_RT_HUNTING_BEAM_NODE_DEPTH[0] = 0
    set AC_RT_HUNTING_BEAM_NODE_HITS[0] = 0
    set AC_RT_HUNTING_BEAM_NODE_ACUTE[0] = 0
    set AC_RT_HUNTING_BEAM_NODE_X[0] = centerX
    set AC_RT_HUNTING_BEAM_NODE_Y[0] = centerY
    set AC_RT_HUNTING_BEAM_NODE_ANGLE[0] = LoadReal(AC_RT_CHARGE_HT, timerId, 149)
    set AC_RT_HUNTING_BEAM_NODE_LENGTH[0] = 0.0
    set AC_RT_HUNTING_BEAM_NODE_TURN[0] = 0.0
    loop
        exitwhen hitSlot >= AC_RT_HUNTING_BEAM_NODE_HIT_SLOTS
        set AC_RT_HUNTING_BEAM_NODE_HIT[hitSlot] = false
        set hitSlot = hitSlot + 1
    endloop
    set AC_RT_HUNTING_BEAM_COUNT = 1
    set AC_RT_HUNTING_BEAM_NODES[0] = 0
    set AC_RT_HUNTING_BEAM_BEST_NODE = -1
    set AC_RT_HUNTING_BEAM_BEST_HITS = 0
    set AC_RT_HUNTING_BEAM_BEST_LENGTH = 0.0
    set AC_RT_HUNTING_BEAM_BEST_TURN = 0.0
    set AC_RT_HUNTING_BEAM_BEST_ACUTE = 0
    set AC_RT_HUNTING_BEAM_CHILD_COUNT = 0
    set AC_RT_HUNTING_BEAM_PARENT_CURSOR = 0
    set AC_RT_HUNTING_BEAM_DIRECTION_CURSOR = 0
    set AC_RT_HUNTING_BEAM_PREPARE_STAGE = 1
    set AC_RT_HUNTING_BEAM_COMMIT_KEPT = 0
    set AC_RT_HUNTING_BEAM_COMMIT_ACTIVE = false
    set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_COUNT = 0
    set AC_RT_HUNTING_BEAM_COMMIT_QUEUE_READY = false
    set AC_RT_HUNTING_BEAM_FINALIZE_PENDING = false
    set AC_RT_HUNTING_BEAM_PARENT_HIT_NODE = -1
    set AC_RT_HUNTING_BEAM_STEP_INDEX = 0
    set AC_RT_HUNTING_BEAM_ENEMY_COUNT = 0
    set AC_RT_HUNTING_BEAM_EXCLUDED_ENEMIES = 0
    set AC_RT_HUNTING_BEAM_GRID_CACHE_HITS = 0
    set AC_RT_HUNTING_BEAM_GRID_CACHE_MISSES = 0
    set AC_RT_HUNTING_BEAM_PREPARE_TICKS = 0
    set AC_RT_HUNTING_BEAM_BUILDINGS_SCANNED = 0
    set AC_RT_HUNTING_BEAM_TREE_CALLBACKS = 0
    set AC_RT_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK = 0
    set AC_RT_HUNTING_BEAM_MAX_GRID_MISSES_TICK = 0
    set AC_RT_HUNTING_BEAM_GENERATE_CALLS = 0
    set AC_RT_HUNTING_BEAM_DIRECTIONS_SCANNED = 0
    set AC_RT_HUNTING_BEAM_MAX_DIRECTIONS_TICK = 0
    set AC_RT_HUNTING_BEAM_SEGMENT_CHECKS = 0
    set AC_RT_HUNTING_BEAM_GRID_DDA_CHECKS = 0
    set AC_RT_HUNTING_BEAM_ENEMY_CHECKS = 0
    set AC_RT_HUNTING_BEAM_PARENT_HOPS = 0
    set AC_RT_HUNTING_BEAM_DEDUP_CHECKS = 0
    set AC_RT_HUNTING_BEAM_HEAP_COMPARISONS = 0
    set AC_RT_HUNTING_BEAM_COMMIT_NODES = 0
    set AC_RT_HUNTING_BEAM_NEW_HIT_WRITES = 0
    set AC_RT_HUNTING_BEAM_MARKER_TESTS = 0
    set AC_RT_HUNTING_BEAM_SHORTCUT_CHECKS = 0
    set AC_RT_HUNTING_BEAM_SMOOTH_CORNERS = 0
    set AC_RT_HUNTING_BEAM_SMOOTH_FALLBACKS = 0
    set AC_RT_HUNTING_BEAM_MAX_TICK_DDA = 0
    set AC_RT_HUNTING_BEAM_MAX_TICK_ENEMY = 0
    set AC_RT_HUNTING_BEAM_MAX_TICK_HEAP = 0
    set AC_RT_HUNTING_BEAM_BEFORE_DDA = 0
    set AC_RT_HUNTING_BEAM_BEFORE_ENEMY = 0
    set AC_RT_HUNTING_BEAM_BEFORE_HEAP = 0
    if AC_RT_COOLDOWN_CLOCK != null then
        call SaveReal(AC_RT_CHARGE_HT, timerId, 157, TimerGetElapsed(AC_RT_COOLDOWN_CLOCK))
    else
        call SaveReal(AC_RT_CHARGE_HT, timerId, 157, 0.0)
    endif
endfunction

function AC_RT_HuntingBeamFinishPrepare takes integer timerId, real radius returns nothing
    local real prepareElapsed
    if AC_RT_COOLDOWN_CLOCK != null then
        set prepareElapsed = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK) - LoadReal(AC_RT_CHARGE_HT, timerId, 157)
        call SaveReal(AC_RT_CHARGE_HT, timerId, 145, TimerGetElapsed(AC_RT_COOLDOWN_CLOCK))
    else
        set prepareElapsed = 0.0
        call SaveReal(AC_RT_CHARGE_HT, timerId, 145, 0.0)
    endif
    call AC_RT_LogRoute("event=HUNTING_BEAM_PLAN_START pursuit=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1) + " radius=" + R2S(radius) + " budget=" + R2S(LoadReal(AC_RT_CHARGE_HT, timerId, 143)) + " enemies=" + I2S(AC_RT_HUNTING_BEAM_ENEMY_COUNT) + " excluded=" + I2S(AC_RT_HUNTING_BEAM_EXCLUDED_ENEMIES) + " prep=" + R2S(prepareElapsed) + " prepTicks=" + I2S(AC_RT_HUNTING_BEAM_PREPARE_TICKS) + " buildings=" + I2S(AC_RT_HUNTING_BEAM_BUILDINGS_SCANNED) + " treeCb=" + I2S(AC_RT_HUNTING_BEAM_TREE_CALLBACKS) + " maxTreeCb=" + I2S(AC_RT_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK) + " gridHits=" + I2S(AC_RT_HUNTING_BEAM_GRID_CACHE_HITS) + " gridMisses=" + I2S(AC_RT_HUNTING_BEAM_GRID_CACHE_MISSES) + " maxGridMiss=" + I2S(AC_RT_HUNTING_BEAM_MAX_GRID_MISSES_TICK))
    set AC_RT_HUNTING_BEAM_PREPARE_STAGE = 8
endfunction

function AC_RT_HuntingBeamPrepareTick takes integer timerId, unit caster returns boolean
    local integer stage = AC_RT_HUNTING_BEAM_PREPARE_STAGE
    local real centerX
    local real centerY
    local real radius
    local real damageRadius
    local boolean buildingReady
    local boolean treeReady
    local boolean gridReady
    local integer treeBefore
    local integer gridMissBefore
    if stage <= 0 or stage >= 8 then
        return stage >= 8
    endif
    set AC_RT_HUNTING_BEAM_PREPARE_TICKS = AC_RT_HUNTING_BEAM_PREPARE_TICKS + 1
    set centerX = LoadReal(AC_RT_CHARGE_HT, timerId, 140)
    set centerY = LoadReal(AC_RT_CHARGE_HT, timerId, 141)
    set radius = LoadReal(AC_RT_CHARGE_HT, timerId, 142)
    if stage == 1 then
        set damageRadius = LoadReal(AC_RT_CHARGE_HT, timerId, 49)
        call AC_RT_HuntingBeamCollectEnemies(timerId, caster, centerX, centerY, radius, damageRadius)
        if AC_RT_HUNTING_BEAM_ENEMY_COUNT <= 0 then
            call AC_RT_HuntingBeamFinishPrepare(timerId, radius)
            return true
        endif
        set AC_RT_HUNTING_BEAM_PREPARE_STAGE = 2
        return false
    endif
    if stage == 2 then
        call AC_RT_HuntingBeamBeginBuildingScan(centerX, centerY, radius)
        if AC_RT_AgilityNode(caster, 'T616') then
            set AC_RT_TREE_BLOCK_ACTIVE = false
            if AC_RT_HUNTING_BEAM_TREE_FILTER != null then
                call DestroyBoolExpr(AC_RT_HUNTING_BEAM_TREE_FILTER)
                set AC_RT_HUNTING_BEAM_TREE_FILTER = null
            endif
        else
            call AC_RT_HuntingBeamBeginTreeScan(caster, centerX, centerY, radius)
        endif
        call AC_RT_HuntingBeamBeginGrid(centerX, centerY, radius)
        set AC_RT_HUNTING_BEAM_PREPARE_STAGE = 3
        return false
    endif
    if stage == 3 then
        set treeBefore = AC_RT_HUNTING_BEAM_TREE_CALLBACKS
        set gridMissBefore = AC_RT_HUNTING_BEAM_GRID_CACHE_MISSES
        set buildingReady = AC_RT_HuntingBeamLoadBuildingSlice()
        set treeReady = true
        if AC_RT_HUNTING_BEAM_TREE_FILTER != null then
            set treeReady = AC_RT_HuntingBeamLoadTreeSlice()
        endif
        set gridReady = false
        if buildingReady then
            set gridReady = AC_RT_HuntingBeamLoadGridSlice()
        endif
        if AC_RT_HUNTING_BEAM_TREE_CALLBACKS - treeBefore > AC_RT_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK then
            set AC_RT_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK = AC_RT_HUNTING_BEAM_TREE_CALLBACKS - treeBefore
        endif
        if AC_RT_HUNTING_BEAM_GRID_CACHE_MISSES - gridMissBefore > AC_RT_HUNTING_BEAM_MAX_GRID_MISSES_TICK then
            set AC_RT_HUNTING_BEAM_MAX_GRID_MISSES_TICK = AC_RT_HUNTING_BEAM_GRID_CACHE_MISSES - gridMissBefore
        endif
        if buildingReady and treeReady and gridReady then
            call AC_RT_HuntingBeamFinishPrepare(timerId, radius)
            return true
        endif
    endif
    return false
endfunction

function AC_RT_HuntingBeamShowPlanMarkers takes unit caster, integer pursuit, integer pathCount returns nothing
    local integer index = 0
    local integer segmentIndex
    local integer enemyIndex
    local integer bestEnemy
    local integer markerOrder = 0
    local real startX
    local real startY
    local real dx
    local real dy
    local real lengthSquared
    local real distanceSquared
    local real radiusSquared
    local real projection
    local real bestProjection
    local texttag marker
    if caster == null or GetUnitTypeId(caster) == 0 or pathCount < 2 then
        return
    endif
    loop
        exitwhen index >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
        set AC_RT_HUNTING_PLAN_MARKER_SEEN[index] = false
        set index = index + 1
    endloop
    set segmentIndex = 1
    loop
        exitwhen segmentIndex >= pathCount
        set startX = AC_RT_HUNTING_PATH_X[segmentIndex - 1]
        set startY = AC_RT_HUNTING_PATH_Y[segmentIndex - 1]
        set dx = AC_RT_HUNTING_PATH_X[segmentIndex] - startX
        set dy = AC_RT_HUNTING_PATH_Y[segmentIndex] - startY
        set lengthSquared = dx * dx + dy * dy
        loop
            set bestEnemy = -1
            set bestProjection = 999999999.0
            set enemyIndex = 0
            loop
                exitwhen enemyIndex >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
                if not AC_RT_HUNTING_PLAN_MARKER_SEEN[enemyIndex] then
                    set AC_RT_HUNTING_BEAM_MARKER_TESTS = AC_RT_HUNTING_BEAM_MARKER_TESTS + 1
                    set distanceSquared = AC_RT_PointSegmentDistanceSquared(AC_RT_HUNTING_BEAM_ENEMY_X[enemyIndex], AC_RT_HUNTING_BEAM_ENEMY_Y[enemyIndex], startX, startY, AC_RT_HUNTING_PATH_X[segmentIndex], AC_RT_HUNTING_PATH_Y[segmentIndex])
                    set radiusSquared = AC_RT_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex] * AC_RT_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex]
                    if distanceSquared <= radiusSquared then
                        if lengthSquared <= 0.0001 then
                            set projection = 0.0
                        else
                            set projection = ((AC_RT_HUNTING_BEAM_ENEMY_X[enemyIndex] - startX) * dx + (AC_RT_HUNTING_BEAM_ENEMY_Y[enemyIndex] - startY) * dy) / lengthSquared
                            if projection < 0.0 then
                                set projection = 0.0
                            elseif projection > 1.0 then
                                set projection = 1.0
                            endif
                        endif
                        if projection < bestProjection then
                            set bestProjection = projection
                            set bestEnemy = enemyIndex
                        endif
                    endif
                endif
                set enemyIndex = enemyIndex + 1
            endloop
            exitwhen bestEnemy < 0
            set AC_RT_HUNTING_PLAN_MARKER_SEEN[bestEnemy] = true
            set markerOrder = markerOrder + 1
            set marker = CreateTextTag()
            call SetTextTagText(marker, I2S(pursuit) + "-" + I2S(markerOrder), AC_RT_HUNTING_PLAN_MARKER_SIZE)
            call SetTextTagPos(marker, AC_RT_HUNTING_BEAM_ENEMY_X[bestEnemy], AC_RT_HUNTING_BEAM_ENEMY_Y[bestEnemy], AC_RT_HUNTING_PLAN_MARKER_HEIGHT)
            call SetTextTagColor(marker, 180, 64, 255, 255)
            call SetTextTagVelocity(marker, 0.0, 0.0)
            call SetTextTagPermanent(marker, false)
            call SetTextTagLifespan(marker, AC_RT_HUNTING_PLAN_MARKER_LIFESPAN)
            call SetTextTagFadepoint(marker, AC_RT_HUNTING_PLAN_MARKER_FADEPOINT)
            call SetTextTagVisibility(marker, GetLocalPlayer() == GetOwningPlayer(caster))
            set marker = null
        endloop
        set segmentIndex = segmentIndex + 1
    endloop
endfunction

function AC_RT_HuntingBeamShortcutPreservesHits takes integer startNode, integer endNode, real startX, real startY, real endX, real endY returns boolean
    local integer enemyIndex = 0
    local real distanceSquared
    local real radiusSquared
    loop
        exitwhen enemyIndex >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
        if AC_RT_HuntingBeamNodeHasHit(endNode, enemyIndex) and not AC_RT_HuntingBeamNodeHasHit(startNode, enemyIndex) then
            set distanceSquared = AC_RT_PointSegmentDistanceSquared(AC_RT_HUNTING_BEAM_ENEMY_X[enemyIndex], AC_RT_HUNTING_BEAM_ENEMY_Y[enemyIndex], startX, startY, endX, endY)
            set radiusSquared = AC_RT_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex] * AC_RT_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex]
            if distanceSquared > radiusSquared then
                return false
            endif
        endif
        set enemyIndex = enemyIndex + 1
    endloop
    return true
endfunction

function AC_RT_HuntingBeamShortcutPath takes unit caster, boolean treeBreaking returns real
    local integer count = AC_RT_HUNTING_PATH_COUNT
    local integer anchor = 0
    local integer candidate
    local integer outputCount = 1
    local integer index
    local real length = 0.0
    local real dx
    local real dy
    local boolean accepted
    if count <= 2 then
        return AC_RT_HUNTING_PATH_LENGTH
    endif
    set AC_RT_HUNTING_BEAM_SMOOTH_X[0] = AC_RT_HUNTING_PATH_X[0]
    set AC_RT_HUNTING_BEAM_SMOOTH_Y[0] = AC_RT_HUNTING_PATH_Y[0]
    set AC_RT_HUNTING_BEAM_SMOOTH_NODES[0] = AC_RT_HUNTING_BEAM_PATH_NODES[0]
    loop
        exitwhen anchor >= count - 1
        set candidate = count - 1
        set accepted = false
        loop
            exitwhen candidate <= anchor
            set AC_RT_HUNTING_BEAM_SHORTCUT_CHECKS = AC_RT_HUNTING_BEAM_SHORTCUT_CHECKS + 1
            if AC_RT_HuntingBeamSegmentClear(caster, AC_RT_HUNTING_PATH_X[anchor], AC_RT_HUNTING_PATH_Y[anchor], AC_RT_HUNTING_PATH_X[candidate], AC_RT_HUNTING_PATH_Y[candidate], treeBreaking) and AC_RT_HuntingBeamShortcutPreservesHits(AC_RT_HUNTING_BEAM_PATH_NODES[anchor], AC_RT_HUNTING_BEAM_PATH_NODES[candidate], AC_RT_HUNTING_PATH_X[anchor], AC_RT_HUNTING_PATH_Y[anchor], AC_RT_HUNTING_PATH_X[candidate], AC_RT_HUNTING_PATH_Y[candidate]) then
                set accepted = true
                exitwhen true
            endif
            set candidate = candidate - 1
        endloop
        if not accepted then
            set candidate = anchor + 1
        endif
        set AC_RT_HUNTING_BEAM_SMOOTH_X[outputCount] = AC_RT_HUNTING_PATH_X[candidate]
        set AC_RT_HUNTING_BEAM_SMOOTH_Y[outputCount] = AC_RT_HUNTING_PATH_Y[candidate]
        set AC_RT_HUNTING_BEAM_SMOOTH_NODES[outputCount] = AC_RT_HUNTING_BEAM_PATH_NODES[candidate]
        set outputCount = outputCount + 1
        set anchor = candidate
    endloop
    set index = 1
    loop
        exitwhen index >= outputCount
        set dx = AC_RT_HUNTING_BEAM_SMOOTH_X[index] - AC_RT_HUNTING_BEAM_SMOOTH_X[index - 1]
        set dy = AC_RT_HUNTING_BEAM_SMOOTH_Y[index] - AC_RT_HUNTING_BEAM_SMOOTH_Y[index - 1]
        set length = length + SquareRoot(dx * dx + dy * dy)
        set index = index + 1
    endloop
    set AC_RT_HUNTING_PATH_COUNT = outputCount
    set AC_RT_HUNTING_PATH_LENGTH = length
    set index = 0
    loop
        exitwhen index >= outputCount
        set AC_RT_HUNTING_PATH_X[index] = AC_RT_HUNTING_BEAM_SMOOTH_X[index]
        set AC_RT_HUNTING_PATH_Y[index] = AC_RT_HUNTING_BEAM_SMOOTH_Y[index]
        set AC_RT_HUNTING_BEAM_PATH_NODES[index] = AC_RT_HUNTING_BEAM_SMOOTH_NODES[index]
        set index = index + 1
    endloop
    return length
endfunction

function AC_RT_HuntingBeamSmoothKeepsHits takes integer lastNode, integer smoothCount returns boolean
    local integer enemyIndex = 0
    local integer segmentIndex
    local real distanceSquared
    local real radiusSquared
    local boolean found
    if smoothCount < 2 then
        return false
    endif
    loop
        exitwhen enemyIndex >= AC_RT_HUNTING_BEAM_ENEMY_COUNT
        if AC_RT_HuntingBeamNodeHasHit(lastNode, enemyIndex) then
            set found = false
            set radiusSquared = AC_RT_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex] * AC_RT_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex]
            set segmentIndex = 1
            loop
                exitwhen segmentIndex >= smoothCount
                set distanceSquared = AC_RT_PointSegmentDistanceSquared(AC_RT_HUNTING_BEAM_ENEMY_X[enemyIndex], AC_RT_HUNTING_BEAM_ENEMY_Y[enemyIndex], AC_RT_HUNTING_BEAM_SMOOTH_X[segmentIndex - 1], AC_RT_HUNTING_BEAM_SMOOTH_Y[segmentIndex - 1], AC_RT_HUNTING_BEAM_SMOOTH_X[segmentIndex], AC_RT_HUNTING_BEAM_SMOOTH_Y[segmentIndex])
                if distanceSquared <= radiusSquared then
                    set found = true
                    exitwhen true
                endif
                set segmentIndex = segmentIndex + 1
            endloop
            if not found then
                return false
            endif
        endif
        set enemyIndex = enemyIndex + 1
    endloop
    return true
endfunction

function AC_RT_HuntingBeamSmoothPath takes unit caster, boolean treeBreaking returns real
    local integer inputCount = AC_RT_HUNTING_PATH_COUNT
    local integer lastNode
    local integer index = 1
    local integer outputCount = 1
    local integer savedOutputCount
    local integer sampleIndex
    local integer capacity = AC_RT_HUNTING_PATH_MAX_POINTS
    local real ax
    local real ay
    local real bx
    local real by
    local real cx
    local real cy
    local real abDx
    local real abDy
    local real bcDx
    local real bcDy
    local real abLength
    local real bcLength
    local real inAngle
    local real outAngle
    local real turnAngle
    local real radius
    local real inX
    local real inY
    local real outX
    local real outY
    local real p1X
    local real p1Y
    local real p2X
    local real p2Y
    local real lastX
    local real lastY
    local real t
    local real oneMinusT
    local real qx
    local real qy
    local real dx
    local real dy
    local real length = 0.0
    local boolean curveClear
    if inputCount <= 2 then
        return AC_RT_HUNTING_PATH_LENGTH
    endif
    set lastNode = AC_RT_HUNTING_BEAM_PATH_NODES[inputCount - 1]
    set AC_RT_HUNTING_BEAM_SMOOTH_X[0] = AC_RT_HUNTING_PATH_X[0]
    set AC_RT_HUNTING_BEAM_SMOOTH_Y[0] = AC_RT_HUNTING_PATH_Y[0]
    loop
        exitwhen index >= inputCount - 1
        set ax = AC_RT_HUNTING_PATH_X[index - 1]
        set ay = AC_RT_HUNTING_PATH_Y[index - 1]
        set bx = AC_RT_HUNTING_PATH_X[index]
        set by = AC_RT_HUNTING_PATH_Y[index]
        set cx = AC_RT_HUNTING_PATH_X[index + 1]
        set cy = AC_RT_HUNTING_PATH_Y[index + 1]
        set abDx = bx - ax
        set abDy = by - ay
        set bcDx = cx - bx
        set bcDy = cy - by
        set abLength = SquareRoot(abDx * abDx + abDy * abDy)
        set bcLength = SquareRoot(bcDx * bcDx + bcDy * bcDy)
        if abLength > 0.5 and bcLength > 0.5 then
            set inAngle = Atan2(abDy, abDx)
            set outAngle = Atan2(bcDy, bcDx)
            set turnAngle = RAbsBJ(Atan2(Sin(outAngle - inAngle), Cos(outAngle - inAngle)))
        else
            set turnAngle = 0.0
        endif
        if abLength <= 0.5 or bcLength <= 0.5 or turnAngle < AC_RT_HUNTING_BEAM_CORNER_SMOOTH_MIN_ANGLE or outputCount + AC_RT_HUNTING_BEAM_CORNER_SMOOTH_SAMPLES + 1 >= capacity then
            if outputCount < capacity then
                set AC_RT_HUNTING_BEAM_SMOOTH_X[outputCount] = bx
                set AC_RT_HUNTING_BEAM_SMOOTH_Y[outputCount] = by
                set outputCount = outputCount + 1
            endif
        else
            set radius = RMinBJ(AC_RT_HUNTING_BEAM_CORNER_SMOOTH_RADIUS, abLength * 0.35)
            set radius = RMinBJ(radius, bcLength * 0.35)
            set inX = abDx / abLength
            set inY = abDy / abLength
            set outX = bcDx / bcLength
            set outY = bcDy / bcLength
            set p1X = bx - inX * radius
            set p1Y = by - inY * radius
            set p2X = bx + outX * radius
            set p2Y = by + outY * radius
            set savedOutputCount = outputCount
            set AC_RT_HUNTING_BEAM_SMOOTH_X[outputCount] = p1X
            set AC_RT_HUNTING_BEAM_SMOOTH_Y[outputCount] = p1Y
            set outputCount = outputCount + 1
            set lastX = p1X
            set lastY = p1Y
            set curveClear = true
            set sampleIndex = 1
            loop
                exitwhen sampleIndex > AC_RT_HUNTING_BEAM_CORNER_SMOOTH_SAMPLES or not curveClear
                set t = I2R(sampleIndex) / I2R(AC_RT_HUNTING_BEAM_CORNER_SMOOTH_SAMPLES)
                set oneMinusT = 1.0 - t
                set qx = oneMinusT * oneMinusT * p1X + 2.0 * oneMinusT * t * bx + t * t * p2X
                set qy = oneMinusT * oneMinusT * p1Y + 2.0 * oneMinusT * t * by + t * t * p2Y
                if not AC_RT_HuntingBeamSegmentClear(caster, lastX, lastY, qx, qy, treeBreaking) or outputCount >= capacity then
                    set curveClear = false
                else
                    set AC_RT_HUNTING_BEAM_SMOOTH_X[outputCount] = qx
                    set AC_RT_HUNTING_BEAM_SMOOTH_Y[outputCount] = qy
                    set outputCount = outputCount + 1
                    set lastX = qx
                    set lastY = qy
                endif
                set sampleIndex = sampleIndex + 1
            endloop
            if curveClear then
                set AC_RT_HUNTING_BEAM_SMOOTH_CORNERS = AC_RT_HUNTING_BEAM_SMOOTH_CORNERS + 1
            else
                set outputCount = savedOutputCount
                if outputCount < capacity then
                    set AC_RT_HUNTING_BEAM_SMOOTH_X[outputCount] = bx
                    set AC_RT_HUNTING_BEAM_SMOOTH_Y[outputCount] = by
                    set outputCount = outputCount + 1
                endif
                set AC_RT_HUNTING_BEAM_SMOOTH_FALLBACKS = AC_RT_HUNTING_BEAM_SMOOTH_FALLBACKS + 1
            endif
        endif
        set index = index + 1
    endloop
    if outputCount >= capacity then
        set outputCount = capacity - 1
    endif
    set AC_RT_HUNTING_BEAM_SMOOTH_X[outputCount] = AC_RT_HUNTING_PATH_X[inputCount - 1]
    set AC_RT_HUNTING_BEAM_SMOOTH_Y[outputCount] = AC_RT_HUNTING_PATH_Y[inputCount - 1]
    set outputCount = outputCount + 1
    if not AC_RT_HuntingBeamSmoothKeepsHits(lastNode, outputCount) then
        set AC_RT_HUNTING_BEAM_SMOOTH_FALLBACKS = AC_RT_HUNTING_BEAM_SMOOTH_FALLBACKS + 1
        return AC_RT_HUNTING_PATH_LENGTH
    endif
    set index = 1
    loop
        exitwhen index >= outputCount
        set dx = AC_RT_HUNTING_BEAM_SMOOTH_X[index] - AC_RT_HUNTING_BEAM_SMOOTH_X[index - 1]
        set dy = AC_RT_HUNTING_BEAM_SMOOTH_Y[index] - AC_RT_HUNTING_BEAM_SMOOTH_Y[index - 1]
        set length = length + SquareRoot(dx * dx + dy * dy)
        set index = index + 1
    endloop
    set AC_RT_HUNTING_PATH_COUNT = outputCount
    set AC_RT_HUNTING_PATH_LENGTH = length
    set index = 0
    loop
        exitwhen index >= outputCount
        set AC_RT_HUNTING_PATH_X[index] = AC_RT_HUNTING_BEAM_SMOOTH_X[index]
        set AC_RT_HUNTING_PATH_Y[index] = AC_RT_HUNTING_BEAM_SMOOTH_Y[index]
        set index = index + 1
    endloop
    return length
endfunction

function AC_RT_HuntingBeamLogWork takes nothing returns nothing
    call AC_RT_LogRoute("event=HUNTING_BEAM_SEARCH_WORK nodes=" + I2S(AC_RT_HUNTING_BEAM_NODE_COUNT) + " steps=" + I2S(AC_RT_HUNTING_BEAM_STEP_INDEX) + " gen=" + I2S(AC_RT_HUNTING_BEAM_GENERATE_CALLS) + " dirs=" + I2S(AC_RT_HUNTING_BEAM_DIRECTIONS_SCANNED) + " maxDirs=" + I2S(AC_RT_HUNTING_BEAM_MAX_DIRECTIONS_TICK) + " seg=" + I2S(AC_RT_HUNTING_BEAM_SEGMENT_CHECKS) + " dda=" + I2S(AC_RT_HUNTING_BEAM_GRID_DDA_CHECKS) + " maxDda=" + I2S(AC_RT_HUNTING_BEAM_MAX_TICK_DDA) + " enemy=" + I2S(AC_RT_HUNTING_BEAM_ENEMY_CHECKS) + " maxEnemy=" + I2S(AC_RT_HUNTING_BEAM_MAX_TICK_ENEMY) + " hops=" + I2S(AC_RT_HUNTING_BEAM_PARENT_HOPS))
    call AC_RT_LogRoute("event=HUNTING_BEAM_FINISH_WORK dedup=" + I2S(AC_RT_HUNTING_BEAM_DEDUP_CHECKS) + " heap=" + I2S(AC_RT_HUNTING_BEAM_HEAP_COMPARISONS) + " maxHeap=" + I2S(AC_RT_HUNTING_BEAM_MAX_TICK_HEAP) + " commit=" + I2S(AC_RT_HUNTING_BEAM_COMMIT_NODES) + " writes=" + I2S(AC_RT_HUNTING_BEAM_NEW_HIT_WRITES) + " marker=" + I2S(AC_RT_HUNTING_BEAM_MARKER_TESTS) + " shortcut=" + I2S(AC_RT_HUNTING_BEAM_SHORTCUT_CHECKS) + " corner=" + I2S(AC_RT_HUNTING_BEAM_SMOOTH_CORNERS) + " cornerFb=" + I2S(AC_RT_HUNTING_BEAM_SMOOTH_FALLBACKS))
endfunction

function AC_RT_HuntingBeamFinalize takes timer t, integer timerId, unit caster returns boolean
    local integer node = AC_RT_HUNTING_BEAM_BEST_NODE
    local integer completed = LoadInteger(AC_RT_CHARGE_HT, timerId, 71)
    local group segmentHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)
    local integer pathCount
    local integer rawPathCount
    local integer index
    local real rawLength = AC_RT_HUNTING_BEAM_BEST_LENGTH
    local real smoothedLength
    local real firstAngle
    local real finalizeStartedAt
    local real searchElapsed
    local real finalizeElapsed
    if AC_RT_COOLDOWN_CLOCK != null then
        set finalizeStartedAt = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
        set searchElapsed = finalizeStartedAt - LoadReal(AC_RT_CHARGE_HT, timerId, 145)
    else
        set finalizeStartedAt = 0.0
        set searchElapsed = 0.0
    endif
    if node < 0 or AC_RT_HUNTING_BEAM_BEST_HITS <= 0 then
        call AC_RT_HuntingBeamEndTickCounters()
        call AC_RT_LogRoute("event=HUNTING_SKIP reason=NO_BEAM_HIT radius=" + R2S(LoadReal(AC_RT_CHARGE_HT, timerId, 142)) + " budget=" + R2S(LoadReal(AC_RT_CHARGE_HT, timerId, 143)) + " enemies=" + I2S(AC_RT_HUNTING_BEAM_ENEMY_COUNT) + " excluded=" + I2S(AC_RT_HUNTING_BEAM_EXCLUDED_ENEMIES) + " nodes=" + I2S(AC_RT_HUNTING_BEAM_NODE_COUNT) + " steps=" + I2S(AC_RT_HUNTING_BEAM_STEP_INDEX) + " plan=" + R2S(searchElapsed))
        call AC_RT_HuntingBeamLogWork()
        call AC_RT_HuntingBeamRelease(timerId)
        return false
    endif
    set pathCount = AC_RT_HUNTING_BEAM_NODE_DEPTH[node] + 1
    loop
        exitwhen node < 0
        set index = AC_RT_HUNTING_BEAM_NODE_DEPTH[node]
        set AC_RT_HUNTING_PATH_X[index] = AC_RT_HUNTING_BEAM_NODE_X[node]
        set AC_RT_HUNTING_PATH_Y[index] = AC_RT_HUNTING_BEAM_NODE_Y[node]
        set AC_RT_HUNTING_BEAM_PATH_NODES[index] = node
        set node = AC_RT_HUNTING_BEAM_NODE_PARENT[node]
    endloop
    call AC_RT_HuntingBeamShowPlanMarkers(caster, completed + 1, pathCount)
    set rawPathCount = pathCount
    set AC_RT_HUNTING_PATH_COUNT = pathCount
    set AC_RT_HUNTING_PATH_LENGTH = rawLength
    set smoothedLength = AC_RT_HuntingBeamShortcutPath(caster, AC_RT_AgilityNode(caster, 'T616'))
    set smoothedLength = AC_RT_HuntingBeamSmoothPath(caster, AC_RT_AgilityNode(caster, 'T616'))
    set pathCount = AC_RT_HUNTING_PATH_COUNT
    set AC_RT_HUNTING_PATH_NEEDS_PIVOT = false
    set AC_RT_HUNTING_PATH_PIVOT_ANGLE = 0.0
    if segmentHits == null then
        set segmentHits = CreateGroup()
        call SaveGroupHandle(AC_RT_CHARGE_HT, timerId, 78, segmentHits)
    else
        call GroupClear(segmentHits)
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_PLANNED_HIT_COUNT_KEY, AC_RT_HUNTING_BEAM_BEST_HITS)
    call SaveReal(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_COLLISION_SWEEP_X_KEY, AC_RT_HUNTING_PATH_X[0])
    call SaveReal(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_COLLISION_SWEEP_Y_KEY, AC_RT_HUNTING_PATH_Y[0])
    call AC_RT_HuntingInstallPath(timerId)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 144, 0)
    call AC_RT_ShowChargeMoveEffect(caster, timerId)
    set firstAngle = Atan2(AC_RT_HUNTING_PATH_Y[1] - AC_RT_HUNTING_PATH_Y[0], AC_RT_HUNTING_PATH_X[1] - AC_RT_HUNTING_PATH_X[0])
    call SetUnitFacingTimed(caster, firstAngle * bj_RADTODEG, 0.0)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 26, firstAngle)
    call AC_RT_PlayChargeCastAnimation(caster)
    call AC_RT_HuntingShowSegmentMarker(timerId, caster, completed + 1, AC_RT_HuntingRequiredPursuits(caster))
    if AC_RT_COOLDOWN_CLOCK != null then
        set finalizeElapsed = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK) - finalizeStartedAt
    else
        set finalizeElapsed = 0.0
    endif
    call AC_RT_HuntingBeamEndTickCounters()
    call AC_RT_LogRoute("event=HUNTING_BEAM_READY pursuit=" + I2S(completed + 1) + " hits=" + I2S(AC_RT_HUNTING_BEAM_BEST_HITS) + " length=" + R2S(smoothedLength) + " rawLength=" + R2S(rawLength) + " points=" + I2S(pathCount) + " rawPoints=" + I2S(rawPathCount) + " turns=" + R2S(AC_RT_HUNTING_BEAM_BEST_TURN) + " acute=" + I2S(AC_RT_HUNTING_BEAM_BEST_ACUTE) + " nodes=" + I2S(AC_RT_HUNTING_BEAM_NODE_COUNT) + " steps=" + I2S(AC_RT_HUNTING_BEAM_STEP_INDEX) + " plan=" + R2S(searchElapsed) + " finalize=" + R2S(finalizeElapsed))
    call AC_RT_HuntingBeamLogWork()
    call AC_RT_HuntingBeamRelease(timerId)
    set segmentHits = null
    return true
endfunction

function AC_RT_HuntingBeamBegin takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local real centerX
    local real centerY
    local real radius
    if caster == null or GetUnitTypeId(caster) == 0 or LoadInteger(AC_RT_CHARGE_HT, timerId, 51) != 1 then
        set caster = null
        return false
    endif
    set centerX = GetUnitX(caster)
    set centerY = GetUnitY(caster)
    set radius = AC_RT_HuntingRangeForUnit(caster)
    call AC_RT_RestoreChargeStandAnimation(caster)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 150, 1)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 144, 1)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 140, centerX)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 141, centerY)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 142, radius)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 143, AC_RT_HUNTING_BEAM_PATH_BUDGET)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 149, GetUnitFacing(caster) * bj_DEGTORAD)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 61, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 62, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 63, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 64, 0)
    call AC_RT_LogRoute("event=HUNTING_BEAM_BEGIN pursuit=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1) + " center=" + R2S(centerX) + "," + R2S(centerY) + " radius=" + R2S(radius) + " budget=" + R2S(AC_RT_HUNTING_BEAM_PATH_BUDGET))
    set caster = null
    return true
endfunction

function AC_RT_HuntingBeamCompleteSegment takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group segmentHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)
    local group huntingUniqueHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_HIT_SET_KEY)
    local integer completed = LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1
    local integer actualHits = 0
    local integer plannedHits = LoadInteger(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_PLANNED_HIT_COUNT_KEY)
    call AC_RT_RemoveChargeMoveEffect(timerId)
    if segmentHits != null then
        set actualHits = CountUnitsInGroup(segmentHits)
    endif
    if segmentHits != null then
        call GroupClear(segmentHits)
    endif
    if huntingUniqueHits != null then
        call GroupClear(huntingUniqueHits)
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 61, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 62, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 63, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 64, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 71, completed)
    call AC_RT_LogRoute("event=HUNTING_BEAM_COMPLETE pursuit=" + I2S(completed) + " hits=" + I2S(actualHits) + " planned=" + I2S(plannedHits))
    if caster == null or GetUnitTypeId(caster) == 0 or completed >= AC_RT_HuntingRequiredPursuits(caster) then
        set caster = null
        set segmentHits = null
        set huntingUniqueHits = null
        return false
    endif
    set caster = null
    set segmentHits = null
    set huntingUniqueHits = null
    return AC_RT_HuntingBeamBegin(t)
endfunction

function AC_RT_HuntingBeamExecuteTick takes timer t, integer timerId, unit caster returns nothing
    local group hitGroup = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 1)
    local group segmentHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)
    local real damage = LoadReal(AC_RT_CHARGE_HT, timerId, 6)
    local real damageRadius = LoadReal(AC_RT_CHARGE_HT, timerId, 49)
    local real centerX = LoadReal(AC_RT_CHARGE_HT, timerId, 140)
    local real centerY = LoadReal(AC_RT_CHARGE_HT, timerId, 141)
    local real radius = LoadReal(AC_RT_CHARGE_HT, timerId, 142)
    local real previousX
    local real previousY
    local real targetX
    local real targetY
    local real nextX
    local real nextY
    local real rootX
    local real rootY
    local real dx
    local real dy
    local real distanceToTarget
    local real moveStep
    local real movementAngle
    local integer pathCount = LoadInteger(AC_RT_CHARGE_HT, timerId, 62)
    local integer pathIndex = LoadInteger(AC_RT_CHARGE_HT, timerId, 63)
    local integer tick = LoadInteger(AC_RT_CHARGE_HT, timerId, 64) + 1
    local boolean treeBreaking = AC_RT_AgilityNode(caster, 'T616')
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 or IsUnitType(caster, UNIT_TYPE_STUNNED) or IsUnitPaused(caster) then
        call AC_RT_FinishCharge(t)
        set hitGroup = null
        set segmentHits = null
        return
    endif
    if pathCount < 2 or segmentHits == null then
        call AC_RT_FinishCharge(t)
        set hitGroup = null
        set segmentHits = null
        return
    endif
    call AC_RT_HuntingUpdateSegmentMarkers(timerId, caster)
    set previousX = GetUnitX(caster)
    set previousY = GetUnitY(caster)
    loop
        exitwhen pathIndex >= pathCount
        set targetX = LoadReal(AC_RT_CHARGE_HT, timerId, 3000 + pathIndex)
        set targetY = LoadReal(AC_RT_CHARGE_HT, timerId, 4000 + pathIndex)
        set distanceToTarget = SquareRoot((targetX - previousX) * (targetX - previousX) + (targetY - previousY) * (targetY - previousY))
        exitwhen distanceToTarget > 0.5
        set pathIndex = pathIndex + 1
    endloop
    if pathIndex >= pathCount then
        if not AC_RT_HuntingBeamCompleteSegment(t) then
            call AC_RT_FinishCharge(t)
        endif
        set hitGroup = null
        set segmentHits = null
        return
    endif
    set targetX = LoadReal(AC_RT_CHARGE_HT, timerId, 3000 + pathIndex)
    set targetY = LoadReal(AC_RT_CHARGE_HT, timerId, 4000 + pathIndex)
    set moveStep = RMinBJ(AC_RT_HUNTING_STEP, distanceToTarget)
    set movementAngle = Atan2(targetY - previousY, targetX - previousX)
    set nextX = previousX + Cos(movementAngle) * moveStep
    set nextY = previousY + Sin(movementAngle) * moveStep
    set dx = nextX - centerX
    set dy = nextY - centerY
    if dx * dx + dy * dy > radius * radius + 4.0 then
        call AC_RT_LogRoute("event=HUNTING_BEAM_STOP reason=CIRCLE_EDGE pursuit=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1) + " x=" + R2S(previousX) + "," + R2S(previousY) + " next=" + R2S(nextX) + "," + R2S(nextY) + " center=" + R2S(centerX) + "," + R2S(centerY))
        call AC_RT_HuntingBeamScanPendingCollisions(timerId, caster, previousX, previousY, damage, damageRadius, hitGroup, segmentHits)
        if not AC_RT_HuntingBeamCompleteSegment(t) then
            call AC_RT_FinishCharge(t)
        endif
        set hitGroup = null
        set segmentHits = null
        return
    endif
    if treeBreaking then
        call AC_RT_BreakTreesOnPath(previousX, previousY, nextX, nextY)
    endif
    if not AC_RT_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
        call AC_RT_HuntingBeamScanPendingCollisions(timerId, caster, previousX, previousY, damage, damageRadius, hitGroup, segmentHits)
        if pathIndex <= 1 then
            set rootX = LoadReal(AC_RT_CHARGE_HT, timerId, 3000)
            set rootY = LoadReal(AC_RT_CHARGE_HT, timerId, 4000)
            if AC_RT_HuntingPointClear(rootX, rootY, treeBreaking) then
                call SetUnitX(caster, rootX)
                call SetUnitY(caster, rootY)
                call SaveReal(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_COLLISION_SWEEP_X_KEY, rootX)
                call SaveReal(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_COLLISION_SWEEP_Y_KEY, rootY)
                call SaveInteger(AC_RT_CHARGE_HT, timerId, 63, 1)
                call AC_RT_LogRoute("event=HUNTING_BEAM_RESYNC reason=ROOT_START pursuit=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1) + " current=" + R2S(previousX) + "," + R2S(previousY) + " root=" + R2S(rootX) + "," + R2S(rootY))
                set hitGroup = null
                set segmentHits = null
                return
            endif
        endif
        call AC_RT_LogRoute("event=HUNTING_BEAM_STOP reason=PATH_BLOCKED pursuit=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1) + " pathIndex=" + I2S(pathIndex) + "/" + I2S(pathCount) + " current=" + R2S(previousX) + "," + R2S(previousY) + " next=" + R2S(nextX) + "," + R2S(nextY))
        if not AC_RT_HuntingBeamCompleteSegment(t) then
            call AC_RT_FinishCharge(t)
        endif
        set hitGroup = null
        set segmentHits = null
        return
    endif
    call SetUnitX(caster, nextX)
    call SetUnitY(caster, nextY)
    call AC_RT_HuntingUpdateFacing(caster, movementAngle)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 26, movementAngle)
    if ModuloInteger(tick - 1, AC_RT_HUNTING_EFFECT_TICK_INTERVAL) == 0 then
        call AC_RT_CreateAfterimage(caster, nextX, nextY)
    endif
    if distanceToTarget <= moveStep + 0.001 then
        set pathIndex = pathIndex + 1
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 63, pathIndex)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 64, tick)
    if ModuloInteger(tick - 1, AC_RT_HUNTING_EFFECT_TICK_INTERVAL) == 0 or pathIndex >= pathCount then
        call AC_RT_HuntingBeamScanPendingCollisions(timerId, caster, nextX, nextY, damage, damageRadius, hitGroup, segmentHits)
    endif
    if pathIndex >= pathCount then
        if not AC_RT_HuntingBeamCompleteSegment(t) then
            call AC_RT_FinishCharge(t)
        endif
    endif
    set hitGroup = null
    set segmentHits = null
endfunction

function AC_RT_HuntingBeamPlanTick takes timer t, integer timerId, unit caster returns nothing
    local real startedAt
    call AC_RT_HuntingBeamBeginTickCounters()
    if AC_RT_HUNTING_BEAM_OWNER != timerId then
        if AC_RT_HUNTING_BEAM_OWNER != 0 then
            call AC_RT_HuntingBeamEndTickCounters()
            return
        endif
        call AC_RT_HuntingBeamPrepare(timerId, caster)
        call AC_RT_HuntingBeamEndTickCounters()
        return
    endif
    if AC_RT_HUNTING_BEAM_PREPARE_STAGE < 8 then
        call AC_RT_HuntingBeamPrepareTick(timerId, caster)
        call AC_RT_HuntingBeamEndTickCounters()
        return
    endif
    if AC_RT_HUNTING_BEAM_FINALIZE_PENDING then
        set AC_RT_HUNTING_BEAM_FINALIZE_PENDING = false
        if not AC_RT_HuntingBeamFinalize(t, timerId, caster) then
            call AC_RT_FinishCharge(t)
        endif
        call AC_RT_HuntingBeamEndTickCounters()
        return
    endif
    if AC_RT_COOLDOWN_CLOCK != null then
        set startedAt = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    else
        set startedAt = 0.0
    endif
    if AC_RT_HUNTING_BEAM_COUNT <= 0 or AC_RT_HUNTING_BEAM_ENEMY_COUNT <= 0 or AC_RT_HUNTING_BEAM_STEP_INDEX >= AC_RT_HUNTING_BEAM_MAX_STEPS or startedAt - LoadReal(AC_RT_CHARGE_HT, timerId, 145) >= AC_RT_HUNTING_BEAM_MAX_PLAN_SECONDS then
        set AC_RT_HUNTING_BEAM_FINALIZE_PENDING = true
        call AC_RT_HuntingBeamEndTickCounters()
        return
    endif
    if AC_RT_HuntingBeamGenerateChildren(timerId, caster, AC_RT_AgilityNode(caster, 'T616')) then
        set AC_RT_HUNTING_BEAM_STEP_INDEX = AC_RT_HUNTING_BEAM_STEP_INDEX + 1
        if AC_RT_HUNTING_BEAM_COUNT <= 0 or AC_RT_HUNTING_BEAM_STEP_INDEX >= AC_RT_HUNTING_BEAM_MAX_STEPS or (AC_RT_HUNTING_BEAM_ENEMY_COUNT > 0 and AC_RT_HUNTING_BEAM_BEST_HITS >= AC_RT_HUNTING_BEAM_ENEMY_COUNT) then
            set AC_RT_HUNTING_BEAM_FINALIZE_PENDING = true
        endif
    endif
    call AC_RT_HuntingBeamEndTickCounters()
endfunction

function AC_RT_HuntingBeamTick takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 150) == 0 then
        set caster = null
        return
    endif
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        call AC_RT_FinishCharge(t)
        set caster = null
        return
    endif
    if IsUnitType(caster, UNIT_TYPE_STUNNED) or IsUnitPaused(caster) then
        call AC_RT_FinishCharge(t)
        set caster = null
        return
    endif
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 144) != 0 then
        call AC_RT_HuntingBeamPlanTick(t, timerId, caster)
    else
        call AC_RT_HuntingBeamExecuteTick(t, timerId, caster)
    endif
    set caster = null
endfunction

function AC_RT_HuntingPivotTick takes integer timerId, unit caster returns nothing
    local integer total = LoadInteger(AC_RT_CHARGE_HT, timerId, 94)
    local integer tick = LoadInteger(AC_RT_CHARGE_HT, timerId, 93) + 1
    local real startAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 91)
    local real targetAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 92)
    local real delta
    local real facingAngle
    if total < 1 then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 90, 0)
        return
    endif
    set delta = AC_RT_HuntingAngleDelta(startAngle, targetAngle)
    set facingAngle = startAngle + delta * I2R(tick) / I2R(total)
    call SetUnitFacingTimed(caster, facingAngle * bj_RADTODEG, 0.0)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 26, facingAngle)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 93, tick)
    if tick >= total then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 90, 0)
    endif
endfunction

function AC_RT_HuntingTryStartSideStep takes integer timerId, unit caster returns boolean
    local real currentAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 26)
    local real pivotAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 92)
    local real turnDelta = AC_RT_HuntingAngleDelta(currentAngle, pivotAngle)
    local real distance
    local real sideAngle
    local real nextX
    local real nextY
    local integer preferredSide
    local integer side
    local integer distanceIndex = 0
    local integer sideIndex
    local boolean treeBreaking = AC_RT_AgilityNode(caster, 'T616')
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 113) != 0 then
        return false
    endif
    if turnDelta >= 0.0 then
        set preferredSide = 1
    else
        set preferredSide = -1
    endif
    loop
        exitwhen distanceIndex >= 2
        if distanceIndex == 0 then
            set distance = AC_RT_HUNTING_SIDESTEP_DISTANCE
        else
            set distance = AC_RT_HUNTING_SIDESTEP_LONG_DISTANCE
        endif
        set sideIndex = 0
        loop
            exitwhen sideIndex >= 2
            if sideIndex == 0 then
                set side = preferredSide
            else
                set side = -preferredSide
            endif
            set sideAngle = currentAngle + I2R(side) * bj_PI * 0.5
            set nextX = GetUnitX(caster) + Cos(sideAngle) * distance
            set nextY = GetUnitY(caster) + Sin(sideAngle) * distance
            if AC_RT_HuntingSegmentClear(GetUnitX(caster), GetUnitY(caster), nextX, nextY, treeBreaking) then
                call SaveInteger(AC_RT_CHARGE_HT, timerId, 105, 1)
                call SaveInteger(AC_RT_CHARGE_HT, timerId, 106, 0)
                call SaveInteger(AC_RT_CHARGE_HT, timerId, 107, AC_RT_HUNTING_SIDESTEP_TICKS)
                call SaveReal(AC_RT_CHARGE_HT, timerId, 108, currentAngle)
                call SaveReal(AC_RT_CHARGE_HT, timerId, 109, sideAngle)
                call SaveReal(AC_RT_CHARGE_HT, timerId, 110, Cos(sideAngle) * distance / I2R(AC_RT_HUNTING_SIDESTEP_TICKS))
                call SaveReal(AC_RT_CHARGE_HT, timerId, 111, Sin(sideAngle) * distance / I2R(AC_RT_HUNTING_SIDESTEP_TICKS))
                call AC_RT_LogRoute("event=HUNTING_SIDESTEP_START angle=" + R2S(currentAngle) + " side=" + R2S(sideAngle) + " distance=" + R2S(distance) + " ticks=" + I2S(AC_RT_HUNTING_SIDESTEP_TICKS))
                return true
            endif
            set sideIndex = sideIndex + 1
        endloop
        set distanceIndex = distanceIndex + 1
    endloop
    return false
endfunction

function AC_RT_HuntingSideStepTick takes timer t, integer timerId, unit caster returns integer
    local integer total = LoadInteger(AC_RT_CHARGE_HT, timerId, 107)
    local integer tick = LoadInteger(AC_RT_CHARGE_HT, timerId, 106) + 1
    local real previousX = GetUnitX(caster)
    local real previousY = GetUnitY(caster)
    local real nextX
    local real nextY
    local real startAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 108)
    local real sideAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 109)
    local real facingAngle
    local boolean treeBreaking = AC_RT_AgilityNode(caster, 'T616')
    if total < 1 then
        call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 105)
        return -1
    endif
    set nextX = previousX + LoadReal(AC_RT_CHARGE_HT, timerId, 110)
    set nextY = previousY + LoadReal(AC_RT_CHARGE_HT, timerId, 111)
    if treeBreaking then
        call AC_RT_BreakTreesOnPath(previousX, previousY, nextX, nextY)
    endif
    if not AC_RT_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
        call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 105)
        call AC_RT_LogRoute("event=HUNTING_SIDESTEP_SKIP reason=BLOCKED x=" + R2S(nextX) + " y=" + R2S(nextY))
        return -1
    endif
    set facingAngle = startAngle + AC_RT_HuntingAngleDelta(startAngle, sideAngle) * I2R(tick) / I2R(total)
    call SetUnitX(caster, nextX)
    call SetUnitY(caster, nextY)
    call SetUnitFacingTimed(caster, facingAngle * bj_RADTODEG, 0.0)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 26, facingAngle)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 106, tick)
    if tick < total then
        return 0
    endif
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 105)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 90)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 26, sideAngle)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 113, 1)
    call AC_RT_LogRoute("event=HUNTING_SIDESTEP_DONE angle=" + R2S(sideAngle) + " x=" + R2S(nextX) + " y=" + R2S(nextY))
    call AC_RT_HuntingPlanNext(t)
    return 1
endfunction

function AC_RT_HuntingTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 1)
    local group segmentHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)
    local unit currentTarget = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 76)
    local real damage = LoadReal(AC_RT_CHARGE_HT, timerId, 6)
    local real damageRadius = LoadReal(AC_RT_CHARGE_HT, timerId, 49)
    local real previousX
    local real previousY
    local real nextX
    local real nextY
    local real targetX
    local real targetY
    local real distanceToTarget
    local real moveStep
    local real movementAngle
    local integer pathCount = LoadInteger(AC_RT_CHARGE_HT, timerId, 62)
    local integer pathIndex = LoadInteger(AC_RT_CHARGE_HT, timerId, 63)
    local integer tick = LoadInteger(AC_RT_CHARGE_HT, timerId, 64) + 1
    local boolean hitTarget
    local boolean contactReleased = LoadInteger(AC_RT_CHARGE_HT, timerId, 79) != 0
    local boolean targetContacted = LoadInteger(AC_RT_CHARGE_HT, timerId, 80) != 0
    local boolean treeBreaking = AC_RT_AgilityNode(caster, 'T616')
    local boolean preplanning
    local integer sideStepResult
    local boolean beamPlanner = LoadInteger(AC_RT_CHARGE_HT, timerId, 150) != 0
    if beamPlanner then
        call AC_RT_HuntingBeamTick(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        call AC_RT_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if IsUnitType(caster, UNIT_TYPE_STUNNED) or IsUnitPaused(caster) then
        call AC_RT_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 100) != 0 then
        set preplanning = LoadInteger(AC_RT_CHARGE_HT, timerId, 123) != 0
        call AC_RT_HuntingPlanTick(t)
        if not preplanning then
            set caster = null
            set hitGroup = null
            set segmentHits = null
            set currentTarget = null
            set t = null
            return
        endif
    endif
    call AC_RT_HuntingUpdateSegmentMarkers(timerId, caster)
    if not targetContacted and not AC_RT_IsHuntingTarget(caster, currentTarget) then
        call AC_RT_LogRoute("event=HUNTING_STOP reason=TARGET_LOST")
        call AC_RT_HuntingDiscardPrepared(timerId)
        if not AC_RT_HuntingCompleteSegment(t) then
            call AC_RT_FinishCharge(t)
        endif
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if pathCount < 2 then
        call AC_RT_LogRoute("event=HUNTING_STOP reason=NO_PATH")
        call AC_RT_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 105) != 0 then
        set sideStepResult = AC_RT_HuntingSideStepTick(t, timerId, caster)
        if sideStepResult >= 0 then
            set caster = null
            set hitGroup = null
            set segmentHits = null
            set currentTarget = null
            set t = null
            return
        endif
    endif
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 90) != 0 then
        if AC_RT_HuntingTryStartSideStep(timerId, caster) then
            set sideStepResult = AC_RT_HuntingSideStepTick(t, timerId, caster)
            if sideStepResult >= 0 then
                set caster = null
                set hitGroup = null
                set segmentHits = null
                set currentTarget = null
                set t = null
                return
            endif
        endif
        call AC_RT_HuntingPivotTick(timerId, caster)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    set previousX = GetUnitX(caster)
    set previousY = GetUnitY(caster)
    loop
        exitwhen pathIndex >= pathCount
        set targetX = LoadReal(AC_RT_CHARGE_HT, timerId, 3000 + pathIndex)
        set targetY = LoadReal(AC_RT_CHARGE_HT, timerId, 4000 + pathIndex)
        set distanceToTarget = SquareRoot((targetX - previousX) * (targetX - previousX) + (targetY - previousY) * (targetY - previousY))
        exitwhen distanceToTarget > 0.5
        set pathIndex = pathIndex + 1
    endloop
    if pathIndex >= pathCount then
        if not AC_RT_HuntingCompleteSegment(t) then
            call AC_RT_FinishCharge(t)
        endif
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    set targetX = LoadReal(AC_RT_CHARGE_HT, timerId, 3000 + pathIndex)
    set targetY = LoadReal(AC_RT_CHARGE_HT, timerId, 4000 + pathIndex)
    set moveStep = RMinBJ(AC_RT_HUNTING_STEP, distanceToTarget)
    set nextX = targetX
    set nextY = targetY
    if distanceToTarget > moveStep + 0.001 then
        set movementAngle = Atan2(targetY - previousY, targetX - previousX)
        set nextX = previousX + moveStep * Cos(movementAngle)
        set nextY = previousY + moveStep * Sin(movementAngle)
    endif
    set movementAngle = Atan2(nextY - previousY, nextX - previousX)
    if treeBreaking then
        call AC_RT_BreakTreesOnPath(previousX, previousY, nextX, nextY)
    endif
    if not AC_RT_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
        call AC_RT_LogRoute("event=HUNTING_STOP reason=PATH_BLOCKED x=" + R2S(previousX) + " y=" + R2S(previousY))
        call AC_RT_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    call SetUnitX(caster, nextX)
    call SetUnitY(caster, nextY)
    call SetUnitFacingTimed(caster, movementAngle * bj_RADTODEG, 0.0)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 26, movementAngle)
    if not contactReleased and not AC_RT_HuntingTargetWithinReleaseDistance(caster, currentTarget, damageRadius, nextX, nextY) then
        set contactReleased = true
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 79, 1)
        call AC_RT_LogRoute("event=HUNTING_RELEASE pursuit=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1) + " x=" + R2S(nextX) + " y=" + R2S(nextY))
    endif
    if ModuloInteger(tick - 1, AC_RT_HUNTING_EFFECT_TICK_INTERVAL) == 0 then
        call AC_RT_CreateAfterimage(caster, nextX, nextY)
    endif
    if distanceToTarget <= moveStep + 0.001 then
        set pathIndex = pathIndex + 1
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 63, pathIndex)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 64, tick)
    set hitTarget = AC_RT_HuntingPursuitCollisions(timerId, caster, previousX, previousY, nextX, nextY, damage, damageRadius, hitGroup, segmentHits, currentTarget, contactReleased)
    if hitTarget and not targetContacted then
        set targetContacted = true
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 80, 1)
        call AC_RT_LogRoute("event=HUNTING_HIT pursuit=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 71) + 1) + " pathIndex=" + I2S(pathIndex) + "/" + I2S(pathCount))
    endif
    call AC_RT_HuntingSchedulePreplan(t)
    if pathIndex >= pathCount then
        if not AC_RT_HuntingCompleteSegment(t) then
            call AC_RT_FinishCharge(t)
        endif
    endif
    set caster = null
    set hitGroup = null
    set segmentHits = null
    set currentTarget = null
    set t = null
endfunction

function AC_RT_BeginHuntingPursuit takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group huntingUniqueHits
    if caster == null or LoadInteger(AC_RT_CHARGE_HT, timerId, 51) != 1 then
        set caster = null
        return false
    endif
    call AC_RT_RemoveChargeMoveEffect(timerId)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 60, 1)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 71, 0)
    call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 76)
    call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 77)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 79)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 80)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 81)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 105)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 113)
    call RemoveSavedInteger(AC_RT_CHARGE_HT, timerId, 114)
    call SaveGroupHandle(AC_RT_CHARGE_HT, timerId, 75, CreateGroup())
    set huntingUniqueHits = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_HIT_SET_KEY)
    if huntingUniqueHits == null then
        set huntingUniqueHits = CreateGroup()
        call SaveGroupHandle(AC_RT_CHARGE_HT, timerId, AC_RT_HUNTING_HIT_SET_KEY, huntingUniqueHits)
    else
        call GroupClear(huntingUniqueHits)
    endif
    call AC_RT_CancelChargeRuntimeWatchdog(timerId)
    if not AC_RT_HuntingBeamBegin(t) then
        set caster = null
        set huntingUniqueHits = null
        return false
    endif
    call TimerStart(t, AC_RT_HUNTING_INTERVAL, true, function AC_RT_HuntingTick)
    set caster = null
    set huntingUniqueHits = null
    return true
endfunction

function AC_RT_FinishKnockback takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    call FlushChildHashtable(AC_RT_CHARGE_HT, timerId)
    call DestroyTimer(t)
endfunction

function AC_RT_RestoreKnockbackPose takes unit victim returns nothing
    if victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    call SetUnitTimeScale(victim, 1.0)
    call ResetUnitAnimation(victim)
endfunction

function AC_RT_PathingSafeLength takes real startX, real startY, real angle, real maxDistance returns real
    local real directionX
    local real directionY
    local real low = 0.0
    local real high
    local real middle
    local integer index = 0
    if maxDistance <= 0.5 then
        return 0.0
    endif
    set directionX = Cos(angle)
    set directionY = Sin(angle)
    if AC_RT_PathingSegmentClear(startX, startY, startX + directionX * maxDistance, startY + directionY * maxDistance) then
        return maxDistance
    endif
    set high = maxDistance
    loop
        exitwhen index >= 7
        set middle = (low + high) * 0.5
        if AC_RT_PathingSegmentClear(startX, startY, startX + directionX * middle, startY + directionY * middle) then
            set low = middle
        else
            set high = middle
        endif
        set index = index + 1
    endloop
    return low
endfunction

function AC_RT_KnockbackWorldReason takes real startX, real startY, real angle, real safeDistance returns string
    local real probeDistance = safeDistance + I2R(AC_RT_PATH_CELL_SIZE)
    local real probeX = startX + Cos(angle) * probeDistance
    local real probeY = startY + Sin(angle) * probeDistance
    if not AC_RT_TerrainPointClear(probeX, probeY) then
        return "TERRAIN"
    endif
    if AC_RT_BuildingPointBlocked(probeX, probeY) then
        return "BUILDING"
    endif
    return "TERRAIN"
endfunction

function AC_RT_KnockbackTreeAlive takes destructable tree returns boolean
    if tree == null or GetDestructableTypeId(tree) == 0 then
        return false
    endif
    return GetDestructableLife(tree) > 0.405
endfunction

function AC_RT_BreakKnockbackTree takes destructable tree returns boolean
    if not AC_RT_KnockbackTreeAlive(tree) then
        return false
    endif
    call KillDestructable(tree)
    return true
endfunction

function AC_RT_ApplyKnockbackImpact takes integer chargeTimerId, unit caster, unit victim, real damage, string reason, destructable hitTree returns nothing
    local boolean treeBroken = false
    if victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    if reason == "TREE" then
        set treeBroken = AC_RT_BreakKnockbackTree(hitTree)
    endif
    call AC_RT_LogDamage("event=KNOCKBACK_STOP target=" + I2S(GetUnitTypeId(victim)) + " handle=" + I2S(GetHandleId(victim)) + " reason=" + reason + " x=" + R2S(GetUnitX(victim)) + " y=" + R2S(GetUnitY(victim)) + " configured=" + R2S(damage) + " treeBroken=" + AC_RT_DebugBool(treeBroken))
    if caster != null and GetUnitTypeId(caster) != 0 then
        call AC_RT_DealChargeDamage("KNOCKBACK", chargeTimerId, caster, victim, damage)
        call AC_RT_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
    endif
endfunction

function AC_RT_KnockbackTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit victim = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 1)
    local integer tick = LoadInteger(AC_RT_CHARGE_HT, timerId, 2) + 1
    local integer chargeTimerId = LoadInteger(AC_RT_CHARGE_HT, timerId, 3)
    local real startX = LoadReal(AC_RT_CHARGE_HT, timerId, 4)
    local real startY = LoadReal(AC_RT_CHARGE_HT, timerId, 5)
    local real angle = LoadReal(AC_RT_CHARGE_HT, timerId, 6)
    local real impactDamage = LoadReal(AC_RT_CHARGE_HT, timerId, 7)
    local real knockbackDistance = LoadReal(AC_RT_CHARGE_HT, timerId, 8)
    local destructable hitTree = LoadDestructableHandle(AC_RT_CHARGE_HT, timerId, 10)
    local string reason = LoadStr(AC_RT_CHARGE_HT, timerId, 11)
    local real progress
    local real remaining
    local real distance
    local real currentX
    local real currentY
    local real nextX
    local real nextY
    if victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        call AC_RT_FinishKnockback(t)
        set victim = null
        set caster = null
        set hitTree = null
        set t = null
        return
    endif
    set progress = I2R(tick) / I2R(AC_RT_KNOCKBACK_TICKS)
    if progress > 1.0 then
        set progress = 1.0
    endif
    set remaining = 1.0 - progress
    set distance = knockbackDistance * (1.0 - remaining * remaining)
    set currentX = GetUnitX(victim)
    set currentY = GetUnitY(victim)
    set nextX = startX + distance * Cos(angle)
    set nextY = startY + distance * Sin(angle)
    if not AC_RT_PathingSegmentClear(currentX, currentY, nextX, nextY) then
        call AC_RT_RestoreKnockbackPose(victim)
        call AC_RT_ApplyKnockbackImpact(chargeTimerId, caster, victim, impactDamage, "TERRAIN", null)
        call AC_RT_FinishKnockback(t)
        set victim = null
        set caster = null
        set hitTree = null
        set t = null
        return
    endif
    call SetUnitX(victim, nextX)
    call SetUnitY(victim, nextY)
    if tick >= AC_RT_KNOCKBACK_TICKS then
        call AC_RT_RestoreKnockbackPose(victim)
        if reason == "TREE" and not AC_RT_KnockbackTreeAlive(hitTree) then
            call AC_RT_LogDamage("event=KNOCKBACK_STOP target=" + I2S(GetUnitTypeId(victim)) + " handle=" + I2S(GetHandleId(victim)) + " reason=TREE_ALREADY_GONE x=" + R2S(GetUnitX(victim)) + " y=" + R2S(GetUnitY(victim)))
        elseif reason != "NONE" and reason != "" then
            call AC_RT_ApplyKnockbackImpact(chargeTimerId, caster, victim, impactDamage, reason, hitTree)
        endif
        call AC_RT_FinishKnockback(t)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 2, tick)
    endif
    set victim = null
    set caster = null
    set hitTree = null
    set t = null
endfunction

function AC_RT_BeginKnockback takes integer chargeTimerId, unit caster, unit victim, real angle, real chargeDamage returns nothing
    local timer t
    local integer timerId
    local real startX
    local real startY
    local real safeDistance
    local real worldDistance
    local real treeDistance
    local destructable hitTree
    local string reason
    if caster == null or victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    set startX = GetUnitX(victim)
    set startY = GetUnitY(victim)
    set worldDistance = AC_RT_PathingSafeLength(startX, startY, angle, AC_RT_KNOCKBACK_DISTANCE)
    set hitTree = AC_RT_FindKnockbackTree(victim, startX, startY, angle, AC_RT_KNOCKBACK_DISTANCE)
    set treeDistance = AC_RT_KNOCKBACK_TREE_BEST_DISTANCE
    if hitTree != null and treeDistance <= worldDistance + 0.5 then
        set safeDistance = treeDistance
        set reason = "TREE"
    elseif worldDistance < AC_RT_KNOCKBACK_DISTANCE - 0.5 then
        set safeDistance = worldDistance
        set hitTree = null
        set reason = AC_RT_KnockbackWorldReason(startX, startY, angle, safeDistance)
    else
        set safeDistance = AC_RT_KNOCKBACK_DISTANCE
        set hitTree = null
        set reason = "NONE"
    endif
    if safeDistance <= 0.5 then
        call AC_RT_ApplyKnockbackImpact(chargeTimerId, caster, victim, chargeDamage * AC_RT_KNOCKBACK_DAMAGE_RATIO, reason, hitTree)
        set hitTree = null
        return
    endif
    set t = CreateTimer()
    set timerId = GetHandleId(t)
    call SaveUnitHandle(AC_RT_CHARGE_HT, timerId, 0, victim)
    call SaveUnitHandle(AC_RT_CHARGE_HT, timerId, 1, caster)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 2, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 3, chargeTimerId)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 4, startX)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 5, startY)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 6, angle)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 7, chargeDamage * AC_RT_KNOCKBACK_DAMAGE_RATIO)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 8, safeDistance)
    call SaveDestructableHandle(AC_RT_CHARGE_HT, timerId, 10, hitTree)
    call SaveStr(AC_RT_CHARGE_HT, timerId, 11, reason)
    call AC_RT_LogDamage("event=KNOCKBACK_BEGIN target=" + I2S(GetUnitTypeId(victim)) + " handle=" + I2S(GetHandleId(victim)) + " distance=" + R2S(safeDistance) + " reason=" + reason + " pose=WALK_STAGGER")
    call SetUnitFacingTimed(victim, angle * bj_RADTODEG + 180.0, 0.0)
    call SetUnitAnimation(victim, "walk")
    call SetUnitTimeScale(victim, AC_RT_KNOCKBACK_POSE_TIME_SCALE)
    call TimerStart(t, AC_RT_KNOCKBACK_INTERVAL, true, function AC_RT_KnockbackTick)
    set hitTree = null
    set t = null
endfunction

function AC_RT_ExplodeChargeKill takes integer chargeTimerId, unit caster, unit victim, real chargeDamage returns nothing
    local real x
    local real y
    local real explosionDamage
    local unit target
    if caster == null or GetUnitTypeId(caster) == 0 or victim == null or GetUnitTypeId(victim) == 0 then
        return
    endif
    set x = GetUnitX(victim)
    set y = GetUnitY(victim)
    set explosionDamage = chargeDamage * AC_RT_EXPLOSION_DAMAGE_RATIO
    if AC_RT_EXPLOSION_GROUP == null then
        set AC_RT_EXPLOSION_GROUP = CreateGroup()
    else
        call GroupClear(AC_RT_EXPLOSION_GROUP)
    endif
    call GroupEnumUnitsInRange(AC_RT_EXPLOSION_GROUP, x, y, AC_RT_EXPLOSION_RADIUS, null)
    call AC_RT_LogDamage("event=CHARGE_EXPLODE target=" + I2S(GetUnitTypeId(victim)) + " handle=" + I2S(GetHandleId(victim)) + " radius=" + R2S(AC_RT_EXPLOSION_RADIUS) + " configured=" + R2S(explosionDamage))
    loop
        set target = FirstOfGroup(AC_RT_EXPLOSION_GROUP)
        exitwhen target == null
        call GroupRemoveUnit(AC_RT_EXPLOSION_GROUP, target)
        if AC_RT_IsChargeTarget(caster, target) then
            call AC_RT_DealChargeDamage("EXPLOSION", chargeTimerId, caster, target, explosionDamage)
        endif
        set target = null
    endloop
endfunction

function AC_RT_ChargeTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 1)
    local unit victim
    local integer step = LoadInteger(AC_RT_CHARGE_HT, timerId, 2)
    local real startX = LoadReal(AC_RT_CHARGE_HT, timerId, 3)
    local real startY = LoadReal(AC_RT_CHARGE_HT, timerId, 4)
    local real angle = LoadReal(AC_RT_CHARGE_HT, timerId, 5)
    local real damage = LoadReal(AC_RT_CHARGE_HT, timerId, 6)
    local real chargeDistance = LoadReal(AC_RT_CHARGE_HT, timerId, 7)
    local real previousX
    local real previousY
    local real traveled
    local real x
    local real y
    local boolean sealedCharge = LoadInteger(AC_RT_CHARGE_HT, timerId, 11) != 0
    local integer terrainMode = LoadInteger(AC_RT_CHARGE_HT, timerId, 13)
    local integer waypointIndex
    local integer waypointCount
    local real targetX
    local real targetY
    local real movementAngle
    local real beforeFacing
    local real afterFacing
    local real previousMovementAngle
    local real turnDelta
    local real remaining
    local real moveStep
    local real distanceToTarget
    local real movedDistance
    local real actualStep
    local real treeRatio
    local boolean routeFinished = false
    local boolean blockedByPathing = false
    local boolean blockedByTree = false
    local boolean treeBreaking = LoadInteger(AC_RT_CHARGE_HT, timerId, 14) != 0
    local boolean treeEscape = LoadInteger(AC_RT_CHARGE_HT, timerId, 16) != 0
    local boolean scanTargets = false
    local boolean finalStep = false
    local boolean explodingKill = false
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        if AC_RT_IsRouteMode(terrainMode) then
            call AC_RT_LogRouteStop(t, "CASTER_INVALID", 0.0, 0.0)
        endif
        call AC_RT_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if sealedCharge and not AC_RT_HasSealedWarglaive(caster) then
        if AC_RT_IsRouteMode(terrainMode) then
            call AC_RT_LogRouteStop(t, "ITEM_LOST", GetUnitX(caster), GetUnitY(caster))
        endif
        call AC_RT_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if IsUnitType(caster, UNIT_TYPE_STUNNED) or IsUnitPaused(caster) then
        if AC_RT_IsRouteMode(terrainMode) then
            call AC_RT_LogRouteStop(t, "INTERRUPTED", GetUnitX(caster), GetUnitY(caster))
        endif
        call AC_RT_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    set step = step + 1
    set traveled = I2R(step) * AC_RT_CHARGE_STEP
    if traveled > chargeDistance then
        set traveled = chargeDistance
    endif
    set previousX = GetUnitX(caster)
    set previousY = GetUnitY(caster)
    if AC_RT_IsRouteMode(terrainMode) then
        set waypointCount = LoadInteger(AC_RT_CHARGE_HT, timerId, 18)
        set waypointIndex = LoadInteger(AC_RT_CHARGE_HT, timerId, 17)
        if waypointCount <= 0 then
            call AC_RT_LogRouteStop(t, "NO_PATH", previousX, previousY)
            call AC_RT_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        loop
            exitwhen waypointIndex >= waypointCount
            set targetX = LoadReal(AC_RT_CHARGE_HT, timerId, 1000 + waypointIndex)
            set targetY = LoadReal(AC_RT_CHARGE_HT, timerId, 2000 + waypointIndex)
            set distanceToTarget = SquareRoot((targetX - previousX) * (targetX - previousX) + (targetY - previousY) * (targetY - previousY))
            exitwhen distanceToTarget > 0.5
            set waypointIndex = waypointIndex + 1
        endloop
        if waypointIndex >= waypointCount then
            if AC_RT_BeginHuntingPursuit(t) then
                set caster = null
                set hitGroup = null
                set t = null
                return
            endif
            call AC_RT_LogRouteStop(t, "WAYPOINTS_DONE", previousX, previousY)
            call AC_RT_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set movedDistance = LoadReal(AC_RT_CHARGE_HT, timerId, 19)
        set remaining = chargeDistance - movedDistance
        if remaining <= 0.001 then
            call AC_RT_LogRouteStop(t, "DISTANCE_BUDGET", previousX, previousY)
            call AC_RT_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set moveStep = RMinBJ(AC_RT_CHARGE_STEP, RMinBJ(remaining, distanceToTarget))
        if moveStep <= 0.001 then
            call AC_RT_LogRouteStop(t, "ZERO_STEP", previousX, previousY)
            call AC_RT_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set movementAngle = Atan2(targetY - previousY, targetX - previousX)
        set x = previousX + moveStep * Cos(movementAngle)
        set y = previousY + moveStep * Sin(movementAngle)
        if treeBreaking then
            call AC_RT_BreakTreesOnPath(previousX, previousY, x, y)
        endif
        if terrainMode != AC_RT_TERRAIN_MODE_THROUGH and not AC_RT_RouteSegmentClear(previousX, previousY, x, y) then
            if AC_RT_TREE_BLOCK_ACTIVE and not AC_RT_TreeSegmentClear(previousX, previousY, x, y) then
                set blockedByTree = true
            else
                set blockedByPathing = true
            endif
            set x = previousX
            set y = previousY
            set moveStep = 0.0
        endif
        set beforeFacing = GetUnitFacing(caster) * bj_DEGTORAD
        call AC_RT_UpdateChargeFacing(caster, movementAngle)
        set afterFacing = GetUnitFacing(caster) * bj_DEGTORAD
        call SaveReal(AC_RT_CHARGE_HT, timerId, 25, afterFacing)
        set previousMovementAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 26)
        set turnDelta = Atan2(Sin(movementAngle - previousMovementAngle), Cos(movementAngle - previousMovementAngle))
        if AC_RT_ROUTE_DEBUG then
            if RAbsBJ(turnDelta) > 0.2617993878 then
                if waypointIndex != LoadInteger(AC_RT_CHARGE_HT, timerId, 27) then
                    call AC_RT_LogRoute("event=TURN waypoint=" + I2S(waypointIndex) + " move=" + R2S(movementAngle) + " before=" + R2S(beforeFacing) + " after=" + R2S(afterFacing) + " turn=" + R2S(turnDelta))
                    call SaveInteger(AC_RT_CHARGE_HT, timerId, 27, waypointIndex)
                endif
            endif
        endif
        call SaveReal(AC_RT_CHARGE_HT, timerId, 26, movementAngle)
        set actualStep = SquareRoot((x - previousX) * (x - previousX) + (y - previousY) * (y - previousY))
        set movedDistance = movedDistance + actualStep
        if not blockedByPathing and not blockedByTree and distanceToTarget <= moveStep + 0.001 then
            set waypointIndex = waypointIndex + 1
        endif
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 17, waypointIndex)
        call SaveReal(AC_RT_CHARGE_HT, timerId, 19, movedDistance)
        if blockedByPathing or blockedByTree or waypointIndex >= waypointCount or movedDistance >= chargeDistance - 0.001 then
            set routeFinished = true
        endif
    else
        set movementAngle = angle
        set x = startX + traveled * Cos(angle)
        set y = startY + traveled * Sin(angle)
        if treeBreaking then
            call AC_RT_BreakTreesOnPath(previousX, previousY, x, y)
        endif
        if terrainMode != AC_RT_TERRAIN_MODE_THROUGH then
            if not AC_RT_PathingSegmentClear(previousX, previousY, x, y) then
                set blockedByPathing = true
                set x = previousX
                set y = previousY
            else
                if not treeBreaking then
                    if treeEscape and not AC_RT_TreeBlocksPoint(previousX, previousY) then
                        set treeEscape = false
                        call SaveInteger(AC_RT_CHARGE_HT, timerId, 16, 0)
                    endif
                    if not treeEscape then
                        set treeRatio = AC_RT_TreeMoveRatio(caster, previousX, previousY, x, y)
                        if treeRatio < 1.0 then
                            set x = previousX + (x - previousX) * treeRatio
                            set y = previousY + (y - previousY) * treeRatio
                            set blockedByTree = true
                        endif
                    endif
                endif
            endif
        endif
    endif
    call SetUnitX(caster, x)
    call SetUnitY(caster, y)
    if ModuloInteger(step, AC_RT_CHARGE_EFFECT_TICK_INTERVAL) == 0 then
        call AC_RT_CreateAfterimage(caster, x, y)
    endif
    if AC_RT_IsRouteMode(terrainMode) then
        set finalStep = routeFinished
    else
        set finalStep = traveled >= chargeDistance or blockedByPathing or blockedByTree
    endif
    set scanTargets = ModuloInteger(step - 1, AC_RT_CHARGE_EFFECT_TICK_INTERVAL) == 0 or finalStep
    if scanTargets then
        if AC_RT_CHARGE_CANDIDATE_GROUP == null then
            set AC_RT_CHARGE_CANDIDATE_GROUP = CreateGroup()
        else
            call GroupClear(AC_RT_CHARGE_CANDIDATE_GROUP)
        endif
        call GroupEnumUnitsInRange(AC_RT_CHARGE_CANDIDATE_GROUP, x, y, LoadReal(AC_RT_CHARGE_HT, timerId, 49), null)
        loop
            set victim = FirstOfGroup(AC_RT_CHARGE_CANDIDATE_GROUP)
            exitwhen victim == null
            call GroupRemoveUnit(AC_RT_CHARGE_CANDIDATE_GROUP, victim)
            if not IsUnitInGroup(victim, hitGroup) and AC_RT_IsChargeTarget(caster, victim) then
                call GroupAddUnit(hitGroup, victim)
                if not sealedCharge then
                    call AC_RT_AddChargeStack(caster)
                endif
                set explodingKill = false
                if not sealedCharge and AC_RT_AgilityNode(caster, 'T616') then
                    if GetRandomInt(1, 100) <= AC_RT_EXPLODE_CHARGE_KILL_CHANCE then
                        set explodingKill = true
                        call SetUnitExploded(victim, true)
                    endif
                endif
                call AC_RT_DealChargeDamage("CHARGE", timerId, caster, victim, damage)
                if explodingKill then
                    if GetWidgetLife(victim) > 0.405 then
                        call SetUnitExploded(victim, false)
                    else
                        call AC_RT_ExplodeChargeKill(timerId, caster, victim, damage)
                    endif
                endif
                call AC_RT_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
                call AC_RT_StunChargeVictim(caster, victim, sealedCharge)
                if not sealedCharge and AC_RT_AgilityNode(caster, 'T616') then
                    call AC_RT_BeginKnockback(timerId, caster, victim, movementAngle, damage)
                endif
            endif
        endloop
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 2, step)
    if AC_RT_IsRouteMode(terrainMode) then
        if routeFinished then
            if not blockedByTree and not blockedByPathing and (waypointIndex >= waypointCount or movedDistance >= chargeDistance - 0.001) and AC_RT_BeginHuntingPursuit(t) then
                set victim = null
                set caster = null
                set hitGroup = null
                set t = null
                return
            endif
            if blockedByTree then
                call AC_RT_LogRouteStop(t, "TREE_BLOCKED", x, y)
            elseif blockedByPathing then
                call AC_RT_LogRouteStop(t, "STEP_BLOCKED", x, y)
            elseif waypointIndex >= waypointCount then
                call AC_RT_LogRouteStop(t, "WAYPOINTS_DONE", x, y)
            else
                call AC_RT_LogRouteStop(t, "DISTANCE_BUDGET", x, y)
            endif
            call AC_RT_FinishCharge(t)
        endif
    elseif traveled >= chargeDistance or blockedByPathing or blockedByTree then
        if not blockedByPathing and not blockedByTree and traveled >= chargeDistance and AC_RT_BeginHuntingPursuit(t) then
            set victim = null
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        call AC_RT_FinishCharge(t)
    endif
    set victim = null
    set caster = null
    set hitGroup = null
    set t = null
endfunction

function AC_RT_BeginChargeMove takes unit caster, integer timerId returns nothing
    local effect chargeEffect
    call SetUnitPathing(caster, false)
    if AC_WARGLAIVE_CHARGE_EFFECT != "" then
        set chargeEffect = AddSpecialEffectTarget(AC_WARGLAIVE_CHARGE_EFFECT, caster, "origin")
        call SaveEffectHandle(AC_RT_CHARGE_HT, timerId, 9, chargeEffect)
        set chargeEffect = null
    endif
endfunction

function AC_RT_CompleteChargePlan takes timer t returns nothing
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
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 44) != 0 then
        call PauseUnit(caster, false)
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 44, 0)
    endif
    call AC_RT_IssueChargeInternalStop(caster)
    call SetUnitFacingTimed(caster, initialFacingAngle * bj_RADTODEG, 0.0)
    call AC_RT_BeginChargeMove(caster, timerId)
    call AC_RT_PlayChargeCastAnimation(caster)
    call TimerStart(t, AC_RT_CHARGE_INTERVAL, true, function AC_RT_ChargeTick)
    set caster = null
    set hitGroup = null
    set t = null
endfunction

function AC_RT_RouteJobDiscard takes timer job returns nothing
    local integer timerId = GetHandleId(job)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 1)
    local integer unitId = LoadInteger(AC_RT_CHARGE_HT, timerId, 10)
    call AC_RT_CancelChargePlanWatchdog(timerId)
    if hitGroup != null then
        call DestroyGroup(hitGroup)
    endif
    if unitId != 0 and LoadTimerHandle(AC_RT_CASTER_HT, unitId, 0) == job then
        call FlushChildHashtable(AC_RT_CASTER_HT, unitId)
    endif
    call AC_RT_ReleaseChargeUnit(job)
    call FlushChildHashtable(AC_RT_CHARGE_HT, timerId)
    call DestroyTimer(job)
    set caster = null
    set hitGroup = null
    set job = null
endfunction

function AC_RT_ChargePlanWatchdog takes nothing returns nothing
    local timer watchdog = GetExpiredTimer()
    local integer watchdogId = GetHandleId(watchdog)
    local timer chargeTimer = LoadTimerHandle(AC_RT_PLAN_HT, watchdogId, 1)
    local integer timerId
    local integer deadlineStage
    local real bestGain
    local real resumeDelay
    local string reason
    local boolean activePlan = false
    if chargeTimer != null then
        set timerId = GetHandleId(chargeTimer)
        set deadlineStage = LoadInteger(AC_RT_CHARGE_HT, timerId, 46)
        if deadlineStage < 2 and AC_RT_RoutePlanShouldExtend(timerId, deadlineStage) then
            set bestGain = AC_RT_RoutePlanBestPartialGain()
            call SaveReal(AC_RT_CHARGE_HT, timerId, 47, bestGain)
            call SaveInteger(AC_RT_CHARGE_HT, timerId, 46, deadlineStage + 1)
            if deadlineStage == 0 then
                set resumeDelay = AC_RT_CHARGE_PLAN_MID_DEADLINE - AC_RT_CHARGE_PLAN_SOFT_DEADLINE
            else
                set resumeDelay = AC_RT_CHARGE_PLAN_WATCHDOG_DELAY - AC_RT_CHARGE_PLAN_MID_DEADLINE
            endif
            call AC_RT_LogRoute("event=DEADLINE stage=" + I2S(deadlineStage) + " action=EXTEND gain=" + R2S(bestGain) + " delay=" + R2S(resumeDelay) + " status=" + I2S(AC_RT_ASTAR_STATUS))
            call TimerStart(watchdog, resumeDelay, false, function AC_RT_ChargePlanWatchdog)
            set chargeTimer = null
            set watchdog = null
            return
        endif
        if deadlineStage == 0 then
            set reason = "SOFT_DEADLINE"
        elseif deadlineStage == 1 then
            set reason = "EXTENSION_STOPPED"
        else
            set reason = "TIMEOUT"
        endif
        call AC_RT_LogRoute("event=DEADLINE stage=" + I2S(deadlineStage) + " action=STOP gain=" + R2S(AC_RT_RoutePlanBestPartialGain()) + " status=" + I2S(AC_RT_ASTAR_STATUS))
        set activePlan = AC_RT_ROUTE_ACTIVE_JOB == chargeTimer
        if activePlan then
            call AC_RT_RouteJobCancel(chargeTimer)
            call AC_RT_PerfFinishJob(false)
        endif
        if not AC_RT_RoutePrepareBestPartialFallback(chargeTimer, reason) then
            call AC_RT_RoutePrepareStraightFallback(chargeTimer, reason)
        endif
        call RemoveSavedHandle(AC_RT_CHARGE_HT, timerId, 28)
        call FlushChildHashtable(AC_RT_PLAN_HT, watchdogId)
        call AC_RT_CompleteChargePlan(chargeTimer)
    endif
    call FlushChildHashtable(AC_RT_PLAN_HT, watchdogId)
    call DestroyTimer(watchdog)
    set chargeTimer = null
    set watchdog = null
endfunction

function AC_RT_RouteJobActivate takes nothing returns nothing
    local timer job
    local integer timerId
    local unit caster
    local timer watchdog
    local integer index
    loop
        exitwhen AC_RT_ROUTE_ACTIVE_JOB != null or AC_RT_ROUTE_JOB_QUEUE_COUNT <= 0
        set job = AC_RT_ROUTE_JOB_QUEUE[0]
        set index = 0
        loop
            exitwhen index >= AC_RT_ROUTE_JOB_QUEUE_COUNT - 1
            set AC_RT_ROUTE_JOB_QUEUE[index] = AC_RT_ROUTE_JOB_QUEUE[index + 1]
            set index = index + 1
        endloop
        set AC_RT_ROUTE_JOB_QUEUE_COUNT = AC_RT_ROUTE_JOB_QUEUE_COUNT - 1
        set AC_RT_ROUTE_JOB_QUEUE[AC_RT_ROUTE_JOB_QUEUE_COUNT] = null
        set timerId = GetHandleId(job)
        set caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
        if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
            call AC_RT_RouteJobDiscard(job)
        else
            set AC_RT_ROUTE_ACTIVE_JOB = job
            set AC_RT_ROUTE_JOB_PHASE = 1
            call AC_RT_PerfPrepareJob(caster)
            set watchdog = LoadTimerHandle(AC_RT_CHARGE_HT, timerId, 28)
            if watchdog != null then
                call TimerStart(watchdog, AC_RT_CHARGE_PLAN_SOFT_DEADLINE, false, function AC_RT_ChargePlanWatchdog)
            endif
            set watchdog = null
        endif
    endloop
    set job = null
    set caster = null
endfunction

function AC_RT_RouteJobSetup takes timer job returns nothing
    local integer timerId = GetHandleId(job)
    local unit caster = LoadUnitHandle(AC_RT_CHARGE_HT, timerId, 0)
    local integer terrainMode = LoadInteger(AC_RT_CHARGE_HT, timerId, 13)
    local boolean treeBreaking = LoadInteger(AC_RT_CHARGE_HT, timerId, 14) != 0
    local real startX = LoadReal(AC_RT_CHARGE_HT, timerId, 3)
    local real startY = LoadReal(AC_RT_CHARGE_HT, timerId, 4)
    local real angle = LoadReal(AC_RT_CHARGE_HT, timerId, 5)
    local real chargeDistance = LoadReal(AC_RT_CHARGE_HT, timerId, 7)
    local real targetX = LoadReal(AC_RT_CHARGE_HT, timerId, 30)
    local real targetY = LoadReal(AC_RT_CHARGE_HT, timerId, 31)
    local real planningDistance = LoadReal(AC_RT_CHARGE_HT, timerId, 32)
    local real initialFacingAngle = LoadReal(AC_RT_CHARGE_HT, timerId, 33)
    local real planStartTime = LoadReal(AC_RT_CHARGE_HT, timerId, 34)
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real clickDistance = SquareRoot(dx * dx + dy * dy)
    local real planTargetX = targetX
    local real planTargetY = targetY
    local real originalPlanTargetX
    local real originalPlanTargetY
    local real landingShift
    local real directionX
    local real directionY
    local integer nodeLimit
    local string chargeAnimation
    local boolean clickBlocked
    set AC_RT_PLAN_START_X = startX
    set AC_RT_PLAN_START_Y = startY
    set AC_RT_PLAN_TARGET_X = targetX
    set AC_RT_PLAN_TARGET_Y = targetY
    set AC_RT_PLAN_CLICK_X = targetX
    set AC_RT_PLAN_CLICK_Y = targetY
    set AC_RT_PLAN_CHARGE_DISTANCE = chargeDistance
    set AC_RT_PLAN_PLANNING_DISTANCE = planningDistance
    set AC_RT_PLAN_ANGLE = angle
    set AC_RT_PLAN_EXIT_ANGLE = angle
    set AC_RT_PLAN_INITIAL_FACING = initialFacingAngle
    set AC_RT_PLAN_START_TIME = planStartTime
    set AC_RT_PLAN_CLICK_DISTANCE = clickDistance
    set AC_RT_PLAN_OWNER = 0
    set AC_RT_PLAN_SEARCH_RESULT = 0
    set clickBlocked = IsTerrainPathable(targetX, targetY, PATHING_TYPE_WALKABILITY)
    set AC_RT_PLAN_CLICK_BLOCKED = clickBlocked
    set AC_RT_PLAN_PATH_COUNT = 0
    set AC_RT_PLAN_PATH_LENGTH = 0.0
    set AC_RT_PLAN_PATH_TO_TARGET = false
    set AC_RT_PLAN_PATH_EXACT = false
    set AC_RT_PLAN_PASSED_TARGET = false
    set AC_RT_ROUTE_REMAINING_AFTER_B = chargeDistance
    if clickDistance < 1.0 then
        set directionX = Cos(angle)
        set directionY = Sin(angle)
    else
        set directionX = dx / clickDistance
        set directionY = dy / clickDistance
    endif
    set AC_RT_PLAN_DIRECTION_X = directionX
    set AC_RT_PLAN_DIRECTION_Y = directionY
    if clickDistance > planningDistance + 0.5 then
        set planTargetX = startX + directionX * planningDistance
        set planTargetY = startY + directionY * planningDistance
        call AC_RT_LogException("event=CAST_RANGE_EXCESS engineAccepted=1 action=CLAMP_PLAN_TARGET sealed=" + AC_RT_DebugBool(LoadInteger(AC_RT_CHARGE_HT, timerId, 11) != 0) + " ability=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 12)) + " clickDistance=" + R2S(clickDistance) + " planning=" + R2S(planningDistance) + " excess=" + R2S(clickDistance - planningDistance) + " charge=" + R2S(chargeDistance) + " start=" + R2S(startX) + "," + R2S(startY) + " click=" + R2S(targetX) + "," + R2S(targetY) + " planTarget=" + R2S(planTargetX) + "," + R2S(planTargetY))
    endif
    set AC_RT_TREE_BLOCK_ACTIVE = false
    set AC_RT_TREE_BLOCK_CELLS = 0
    if not treeBreaking and terrainMode != AC_RT_TERRAIN_MODE_THROUGH then
        call AC_RT_LoadTreeBlocks(caster, startX, startY, planningDistance)
    endif
    if AC_RT_TREE_BLOCK_ACTIVE and AC_RT_TreeBlocksPoint(startX, startY) then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 16, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 16, 0)
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 17, 0)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 18, 0)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 19, 0.0)
    set AC_RT_ROUTE_PLAN_NODES_LEFT = AC_RT_ROUTE_PLAN_NODE_BUDGET
    set AC_RT_PLAN_BEST_PARTIAL_GAIN = 0.0
    set AC_RT_ASTAR_STATUS = 0
    set AC_RT_ASTAR_FALLBACK_DISTANCE = 999999999.0
    set AC_RT_ASTAR_FALLBACK_NODE = -1
    set AC_RT_ASTAR_PARTIAL_DISTANCE_SQ = 999999999.0
    set AC_RT_ASTAR_PARTIAL_NODE = -1
    set AC_RT_ASTAR_START_CLICK_DISTANCE = 0.0
    call AC_RT_LoadBuildingBlocks(startX, startY, chargeDistance)
    set originalPlanTargetX = planTargetX
    set originalPlanTargetY = planTargetY
    if LoadInteger(AC_RT_CHARGE_HT, timerId, 51) == 1 and AC_RT_TryOptimizeHuntingLanding(caster, startX, startY, planTargetX, planTargetY, planningDistance, treeBreaking or terrainMode == AC_RT_TERRAIN_MODE_THROUGH) then
        set planTargetX = AC_RT_HUNTING_SAFE_LANDING_X
        set planTargetY = AC_RT_HUNTING_SAFE_LANDING_Y
        set AC_RT_PLAN_TARGET_X = planTargetX
        set AC_RT_PLAN_TARGET_Y = planTargetY
        if (planTargetX - startX) * (planTargetX - startX) + (planTargetY - startY) * (planTargetY - startY) >= 1.0 then
            set angle = Atan2(planTargetY - startY, planTargetX - startX)
            set AC_RT_PLAN_ANGLE = angle
            set AC_RT_PLAN_EXIT_ANGLE = angle
            set AC_RT_PLAN_DIRECTION_X = Cos(angle)
            set AC_RT_PLAN_DIRECTION_Y = Sin(angle)
        endif
        call SaveReal(AC_RT_CHARGE_HT, timerId, 30, planTargetX)
        call SaveReal(AC_RT_CHARGE_HT, timerId, 31, planTargetY)
        set landingShift = SquareRoot((planTargetX - originalPlanTargetX) * (planTargetX - originalPlanTargetX) + (planTargetY - originalPlanTargetY) * (planTargetY - originalPlanTargetY))
        call AC_RT_LogRoute("event=LANDING_OPTIMIZE reason=INSUFFICIENT_CLEARANCE original=" + R2S(originalPlanTargetX) + "," + R2S(originalPlanTargetY) + " safe=" + R2S(planTargetX) + "," + R2S(planTargetY) + " shift=" + R2S(landingShift) + " clearance=" + R2S(AC_RT_HUNTING_LANDING_CLEARANCE))
    endif
    call AC_RT_RouteResetPath()
    set AC_RT_ROUTE_STAGE1_FAILURE = 0
    set AC_RT_ROUTE_STAGE1_EXPLORED = 0
    set AC_RT_ROUTE_STAGE1_MAX_NODES = 0
    set AC_RT_ROUTE_STAGE1_MARGIN = 0
    set AC_RT_ROUTE_STAGE1_MIN_X = 0
    set AC_RT_ROUTE_STAGE1_MIN_Y = 0
    set AC_RT_ROUTE_STAGE1_WIDTH = 0
    set AC_RT_ROUTE_STAGE1_HEIGHT = 0
    set AC_RT_ROUTE_STAGE1_EXPANSIONS = 0
    set AC_RT_PATH_FAILURE = 0
    set AC_RT_PATH_EXPLORED = 0
    set AC_RT_PATH_WAYPOINT_COUNT = 0
    set AC_RT_PATH_LENGTH = 0.0
    if AC_RT_ROUTE_DEBUG then
        set chargeAnimation = AC_RT_ChargeAnimationName(caster)
        call AC_RT_LogRoute("event=PLAN perf=" + AC_RT_PerfLevelCode(AC_RT_PERF_JOB_LEVEL) + " sliceNodes=" + I2S(AC_RT_PERF_ACTIVE_SLICE_NODES) + " sealed=" + AC_RT_DebugBool(LoadInteger(AC_RT_CHARGE_HT, timerId, 11) != 0) + " ability=" + I2S(LoadInteger(AC_RT_CHARGE_HT, timerId, 12)) + " anim=" + chargeAnimation + " agi=" + I2S(GetHeroAgi(caster, true)) + " mode=" + AC_RT_TerrainModeName(terrainMode) + " distance=" + R2S(chargeDistance) + " planning=" + R2S(planningDistance) + " click=" + R2S(targetX) + "," + R2S(targetY) + " clickDistance=" + R2S(clickDistance) + " clickBlocked=" + AC_RT_DebugBool(clickBlocked) + " start=" + R2S(startX) + "," + R2S(startY) + " direction=" + R2S(angle) + " unitFacing=" + R2S(GetUnitFacing(caster)) + " treeBreaking=" + AC_RT_DebugBool(treeBreaking) + " treeCells=" + I2S(AC_RT_TREE_BLOCK_CELLS))
    endif
    if clickDistance >= 1.0 then
        set AC_RT_ROUTE_STAGE1_MARGIN = AC_RT_PATH_BOUND_MARGIN
        set nodeLimit = AC_RT_PathBudgetedLimit(AC_RT_PATH_RETRY2_MAX_NODES)
        set AC_RT_ROUTE_STAGE1_MAX_NODES = nodeLimit
        if nodeLimit < 64 then
            set AC_RT_PATH_FAILURE = 9
            set AC_RT_PATH_EXPLORED = 0
            set AC_RT_PATH_LENGTH = 0.0
            set AC_RT_PLAN_SEARCH_RESULT = 0
            set AC_RT_ROUTE_STAGE1_FAILURE = 9
            set AC_RT_ROUTE_STAGE1_EXPLORED = 0
            set AC_RT_ROUTE_JOB_PHASE = 3
        else
            call AC_RT_AStarBeginExact(startX, startY, planTargetX, planTargetY, AC_RT_PATH_BOUND_MARGIN, AC_RT_PATH_RETRY_GOAL_SNAP_CELLS, nodeLimit)
            set AC_RT_ROUTE_JOB_PHASE = 2
        endif
    else
        set AC_RT_ROUTE_STAGE1_FAILURE = 8
        set AC_RT_PLAN_SEARCH_RESULT = 0
        set AC_RT_ROUTE_JOB_PHASE = 6
    endif
    set caster = null
endfunction

function AC_RT_RouteFinishSearch takes nothing returns boolean
    local integer result
    local integer status = AC_RT_ASTAR_STATUS
    if status == 0 then
        return false
    endif
    if status == 3 then
        set AC_RT_PLAN_PATH_EXACT = true
        set result = AC_RT_AStarFinalizeExact()
    elseif status == 4 then
        set AC_RT_PLAN_PATH_EXACT = false
        set result = AC_RT_AStarUseReachableFallback()
    elseif status == 1 then
        set AC_RT_PLAN_PATH_EXACT = true
        set result = AC_RT_PATH_WAYPOINT_COUNT
    else
        set AC_RT_PLAN_PATH_EXACT = false
        set result = 0
    endif
    call AC_RT_PathConsumeNodes(AC_RT_PATH_EXPLORED)
    set AC_RT_PLAN_SEARCH_RESULT = result
    set AC_RT_ROUTE_JOB_PHASE = 3
    return true
endfunction

function AC_RT_RouteHandleStage1Search takes nothing returns nothing
    local integer result = AC_RT_PLAN_SEARCH_RESULT
    local integer failure = AC_RT_PATH_FAILURE
    local integer explored = AC_RT_PATH_EXPLORED
    local real dx
    local real dy
    local real effectiveDistance
    if result <= 0 and (failure == 5 or failure == 9) then
        set result = AC_RT_AStarUseReachableFallback()
        if result > 0 then
            set failure = 0
        endif
    endif
    set AC_RT_ROUTE_STAGE1_FAILURE = failure
    set AC_RT_ROUTE_STAGE1_EXPLORED = explored
    set AC_RT_ROUTE_STAGE1_MARGIN = AC_RT_ASTAR_CURRENT_MARGIN
    set AC_RT_ROUTE_STAGE1_EXPANSIONS = AC_RT_ASTAR_EXPANSION_COUNT
    set AC_RT_ROUTE_STAGE1_MIN_X = AC_RT_PATH_MIN_X
    set AC_RT_ROUTE_STAGE1_MIN_Y = AC_RT_PATH_MIN_Y
    set AC_RT_ROUTE_STAGE1_WIDTH = AC_RT_PATH_WIDTH
    set AC_RT_ROUTE_STAGE1_HEIGHT = AC_RT_PATH_HEIGHT
    if result > 0 then
        set AC_RT_PLAN_PATH_COUNT = AC_RT_PATH_WAYPOINT_COUNT
        set AC_RT_PLAN_PATH_LENGTH = AC_RT_PATH_LENGTH
        set AC_RT_PLAN_TARGET_X = AC_RT_ASTAR_TARGET_X
        set AC_RT_PLAN_TARGET_Y = AC_RT_ASTAR_TARGET_Y
        set dx = AC_RT_PLAN_TARGET_X - AC_RT_PLAN_START_X
        set dy = AC_RT_PLAN_TARGET_Y - AC_RT_PLAN_START_Y
        set effectiveDistance = SquareRoot(dx * dx + dy * dy)
        if effectiveDistance > 0.5 then
            set AC_RT_PLAN_ANGLE = Atan2(dy, dx)
            set AC_RT_PLAN_EXIT_ANGLE = AC_RT_PLAN_ANGLE
            set AC_RT_PLAN_DIRECTION_X = dx / effectiveDistance
            set AC_RT_PLAN_DIRECTION_Y = dy / effectiveDistance
            set AC_RT_PLAN_INITIAL_FACING = AC_RT_PLAN_ANGLE
        endif
    else
        set AC_RT_PLAN_PATH_COUNT = 0
        set AC_RT_PLAN_PATH_LENGTH = 0.0
    endif
    if AC_RT_ROUTE_DEBUG then
        call AC_RT_LogRoute("event=STAGE1_BASE result=" + I2S(result) + " failure=" + I2S(failure) + " explored=" + I2S(explored) + " expansions=" + I2S(AC_RT_ROUTE_STAGE1_EXPANSIONS) + " nodesLeft=" + I2S(AC_RT_ROUTE_PLAN_NODES_LEFT) + " snap=" + I2S(AC_RT_ASTAR_SNAP_RADIUS) + " length=" + R2S(AC_RT_PATH_LENGTH))
    endif
    set AC_RT_ROUTE_JOB_PHASE = 6
endfunction

function AC_RT_RouteStage1Done takes nothing returns nothing
    local real originalChargeDistance = AC_RT_PLAN_CHARGE_DISTANCE
    local integer timerId = GetHandleId(AC_RT_ROUTE_ACTIVE_JOB)
    if AC_RT_PLAN_PATH_COUNT > 0 then
        set AC_RT_PATH_WAYPOINT_COUNT = AC_RT_PLAN_PATH_COUNT
        set AC_RT_PATH_LENGTH = AC_RT_PLAN_PATH_LENGTH
        call AC_RT_RouteResetPath()
        call AC_RT_RouteAppendPlan()
        set AC_RT_PLAN_PATH_TO_TARGET = true
        if AC_RT_PLAN_PATH_EXACT and AC_RT_ASTAR_SNAP_RADIUS == 0 and AC_RT_PLAN_CLICK_DISTANCE <= AC_RT_PLAN_PLANNING_DISTANCE + 0.5 and AC_RT_PLAN_CLICK_DISTANCE <= AC_RT_PLAN_CHARGE_DISTANCE + 0.5 and RAbsBJ(AC_RT_PLAN_TARGET_X - AC_RT_PLAN_CLICK_X) <= 1.0 and RAbsBJ(AC_RT_PLAN_TARGET_Y - AC_RT_PLAN_CLICK_Y) <= 1.0 then
            if AC_RT_PLAN_PATH_LENGTH > AC_RT_PLAN_CHARGE_DISTANCE + 0.5 and AC_RT_PLAN_PATH_LENGTH <= AC_RT_CHARGE_MAX_DISTANCE + 0.5 then
                set AC_RT_PLAN_CHARGE_DISTANCE = AC_RT_PLAN_PATH_LENGTH
                call SaveReal(AC_RT_CHARGE_HT, timerId, 7, AC_RT_PLAN_CHARGE_DISTANCE)
                call AC_RT_LogRoute("event=BUDGET_EXTEND old=" + R2S(originalChargeDistance) + " new=" + R2S(AC_RT_PLAN_CHARGE_DISTANCE) + " path=" + R2S(AC_RT_PLAN_PATH_LENGTH) + " clickDistance=" + R2S(AC_RT_PLAN_CLICK_DISTANCE))
            endif
        endif
        if AC_RT_PLAN_PATH_LENGTH <= AC_RT_PLAN_CHARGE_DISTANCE + 0.5 then
            set AC_RT_PLAN_PASSED_TARGET = true
        else
            set AC_RT_PLAN_PASSED_TARGET = false
            call AC_RT_RouteTruncatePath(AC_RT_PLAN_CHARGE_DISTANCE)
        endif
    else
        if not AC_RT_RoutePrepareBestPartialFallback(AC_RT_ROUTE_ACTIVE_JOB, "SEARCH_EXHAUSTED") then
            set AC_RT_PATH_WAYPOINT_COUNT = 0
            set AC_RT_PLAN_PATH_TO_TARGET = false
            set AC_RT_PLAN_PASSED_TARGET = false
        endif
    endif
    if AC_RT_ROUTE_DEBUG then
        call AC_RT_LogRoute("event=STAGE1 sealed=" + AC_RT_DebugBool(LoadInteger(AC_RT_CHARGE_HT, GetHandleId(AC_RT_ROUTE_ACTIVE_JOB), 11) != 0) + " passesB=" + AC_RT_DebugBool(AC_RT_PLAN_PASSED_TARGET) + " snap=" + I2S(AC_RT_ASTAR_SNAP_RADIUS) + " click=" + R2S(AC_RT_PLAN_CLICK_X) + "," + R2S(AC_RT_PLAN_CLICK_Y) + " target=" + R2S(AC_RT_PLAN_TARGET_X) + "," + R2S(AC_RT_PLAN_TARGET_Y) + " clickDistance=" + R2S(AC_RT_PLAN_CLICK_DISTANCE) + " grid=" + I2S(AC_RT_ROUTE_STAGE1_MIN_X) + "," + I2S(AC_RT_ROUTE_STAGE1_MIN_Y) + " " + I2S(AC_RT_ROUTE_STAGE1_WIDTH) + "x" + I2S(AC_RT_ROUTE_STAGE1_HEIGHT) + " explored=" + I2S(AC_RT_ROUTE_STAGE1_EXPLORED) + " maxNodes=" + I2S(AC_RT_ROUTE_STAGE1_MAX_NODES) + " margin=" + I2S(AC_RT_ROUTE_STAGE1_MARGIN) + " expansions=" + I2S(AC_RT_ROUTE_STAGE1_EXPANSIONS) + " failure=" + I2S(AC_RT_ROUTE_STAGE1_FAILURE) + " length=" + R2S(AC_RT_PLAN_PATH_LENGTH) + " waypoints=" + I2S(AC_RT_PLAN_PATH_COUNT))
    endif
    set AC_RT_ROUTE_JOB_PHASE = 7
endfunction

function AC_RT_RouteStage2Start takes nothing returns nothing
    local integer timerId = GetHandleId(AC_RT_ROUTE_ACTIVE_JOB)
    local real remainingRouteDistance
    local real continuationX
    local real continuationY
    local real continuationAngle
    local real continuationDirX
    local real continuationDirY
    local real straightEndX
    local real straightEndY
    local real remainingFrontierDistance
    local integer frontierCount
    local integer nodeLimit
    local integer edgeLegs
    set AC_RT_PLAN_EXIT_ANGLE = AC_RT_PLAN_ANGLE
    if AC_RT_PLAN_PATH_TO_TARGET and AC_RT_PLAN_PASSED_TARGET then
        set remainingRouteDistance = RMaxBJ(0.0, AC_RT_PLAN_CHARGE_DISTANCE - AC_RT_ROUTE_PATH_LENGTH)
        set AC_RT_ROUTE_REMAINING_AFTER_B = remainingRouteDistance
        if LoadInteger(AC_RT_CHARGE_HT, timerId, 40) != 0 then
            set AC_RT_ROUTE_REMAINING_AFTER_B = 0.0
            set AC_RT_ROUTE_CONTINUATION_MODE = 7
            set AC_RT_ROUTE_JOB_PHASE = 11
            return
        endif
        set continuationX = AC_RT_PLAN_TARGET_X
        set continuationY = AC_RT_PLAN_TARGET_Y
        set continuationAngle = AC_RT_PLAN_ANGLE
        set continuationDirX = AC_RT_PLAN_DIRECTION_X
        set continuationDirY = AC_RT_PLAN_DIRECTION_Y
        set continuationAngle = AC_RT_RouteContinuationAngle(AC_RT_PLAN_TARGET_X, AC_RT_PLAN_TARGET_Y, AC_RT_PLAN_ANGLE)
        set continuationDirX = Cos(continuationAngle)
        set continuationDirY = Sin(continuationAngle)
        set AC_RT_PLAN_EXIT_ANGLE = continuationAngle
        if remainingRouteDistance > 1.0 then
            set straightEndX = continuationX + continuationDirX * remainingRouteDistance
            set straightEndY = continuationY + continuationDirY * remainingRouteDistance
            if AC_RT_RouteSegmentClear(continuationX, continuationY, straightEndX, straightEndY) then
                call AC_RT_RouteAppendPoint(straightEndX, straightEndY)
                set AC_RT_ROUTE_CONTINUATION_MODE = 1
                set AC_RT_ROUTE_JOB_PHASE = 11
                return
            endif
            set nodeLimit = AC_RT_PathBudgetedLimit(AC_RT_PATH_FRONTIER_MAX_NODES)
            if nodeLimit >= 64 then
                set frontierCount = AC_RT_PathFrontierPlan(continuationX, continuationY, continuationDirX, continuationDirY, remainingRouteDistance, nodeLimit)
                call AC_RT_PathConsumeNodes(AC_RT_PATH_EXPLORED)
            else
                set frontierCount = 0
            endif
            if frontierCount > 1 then
                call AC_RT_RouteAppendPlan()
                set AC_RT_ROUTE_CONTINUATION_MODE = 2
                set remainingFrontierDistance = remainingRouteDistance - AC_RT_PATH_LENGTH
                if remainingFrontierDistance > 1.0 then
                    call AC_RT_RouteContinueFrontier(AC_RT_ROUTE_PATH_X[AC_RT_ROUTE_PATH_COUNT - 1], AC_RT_ROUTE_PATH_Y[AC_RT_ROUTE_PATH_COUNT - 1], continuationDirX, continuationDirY, remainingFrontierDistance)
                    set AC_RT_PATH_FAILURE = 0
                endif
                set AC_RT_ROUTE_JOB_PHASE = 11
                return
            endif
            set edgeLegs = AC_RT_RouteAppendEdgeContinuation(continuationX, continuationY, continuationAngle, remainingRouteDistance)
            if edgeLegs > 0 then
                set AC_RT_ROUTE_CONTINUATION_MODE = 4
                set AC_RT_ROUTE_JOB_PHASE = 11
                return
            endif
        endif
        set AC_RT_ROUTE_CONTINUATION_MODE = 3
        set AC_RT_ROUTE_JOB_PHASE = 11
        return
    endif
    if AC_RT_PLAN_PATH_TO_TARGET then
        set AC_RT_ROUTE_REMAINING_AFTER_B = 0.0
        set AC_RT_ROUTE_CONTINUATION_MODE = 5
        set AC_RT_ROUTE_JOB_PHASE = 11
        return
    endif
    set AC_RT_ROUTE_REMAINING_AFTER_B = 0.0
    set AC_RT_ROUTE_CONTINUATION_MODE = 0
    set AC_RT_ROUTE_JOB_PHASE = 11
endfunction

function AC_RT_RouteFinalizeJob takes nothing returns nothing
    local timer job = AC_RT_ROUTE_ACTIVE_JOB
    local integer timerId
    local integer pathWaypointCount = AC_RT_ROUTE_PATH_COUNT
    local real firstWaypointX = 0.0
    local real firstWaypointY = 0.0
    local real lastWaypointX = 0.0
    local real lastWaypointY = 0.0
    local real dx
    local real dy
    local real effectiveDistance
    local real initialFacingAngle = AC_RT_PLAN_INITIAL_FACING
    local real planElapsed = 0.0
    if job == null then
        return
    endif
    set timerId = GetHandleId(job)
    if AC_RT_ROUTE_DEBUG and AC_RT_COOLDOWN_CLOCK != null then
        set planElapsed = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK) - AC_RT_PLAN_START_TIME
    endif
    set AC_RT_PLAN_ELAPSED = planElapsed
    set AC_RT_ROUTE_PASSED_TARGET = AC_RT_PLAN_PASSED_TARGET
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 20, AC_RT_PATH_FAILURE)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 21, AC_RT_PATH_EXPLORED)
    if AC_RT_PLAN_PASSED_TARGET then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 22, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 22, 0)
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 23, AC_RT_ROUTE_CONTINUATION_MODE)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 24, AC_RT_ROUTE_REMAINING_AFTER_B)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 18, pathWaypointCount)
    if pathWaypointCount > 0 then
        set firstWaypointX = AC_RT_ROUTE_PATH_X[0]
        set firstWaypointY = AC_RT_ROUTE_PATH_Y[0]
        set lastWaypointX = AC_RT_ROUTE_PATH_X[pathWaypointCount - 1]
        set lastWaypointY = AC_RT_ROUTE_PATH_Y[pathWaypointCount - 1]
        if pathWaypointCount > 1 then
            set firstWaypointX = AC_RT_ROUTE_PATH_X[1]
            set firstWaypointY = AC_RT_ROUTE_PATH_Y[1]
            set dx = firstWaypointX - AC_RT_PLAN_START_X
            set dy = firstWaypointY - AC_RT_PLAN_START_Y
            set effectiveDistance = SquareRoot(dx * dx + dy * dy)
            if effectiveDistance > 0.5 then
                set initialFacingAngle = Atan2(dy, dx)
            endif
        endif
    endif
    call SaveReal(AC_RT_CHARGE_HT, timerId, 33, initialFacingAngle)
    if AC_RT_ROUTE_DEBUG then
        call AC_RT_LogRoute("event=STAGE2 sealed=" + AC_RT_DebugBool(LoadInteger(AC_RT_CHARGE_HT, timerId, 11) != 0) + " continuation=" + I2S(AC_RT_ROUTE_CONTINUATION_MODE) + " grid=" + I2S(AC_RT_PATH_MIN_X) + "," + I2S(AC_RT_PATH_MIN_Y) + " " + I2S(AC_RT_PATH_WIDTH) + "x" + I2S(AC_RT_PATH_HEIGHT) + " explored=" + I2S(AC_RT_PATH_EXPLORED) + " maxNodes=" + I2S(AC_RT_PATH_MAX_NODES) + " failure=" + I2S(AC_RT_PATH_FAILURE))
        call AC_RT_LogRoute("event=ROUTE sealed=" + AC_RT_DebugBool(LoadInteger(AC_RT_CHARGE_HT, timerId, 11) != 0) + " passesB=" + AC_RT_DebugBool(AC_RT_PLAN_PASSED_TARGET) + " routeLength=" + R2S(AC_RT_ROUTE_PATH_LENGTH) + " remainingAfterB=" + R2S(AC_RT_ROUTE_REMAINING_AFTER_B) + " continuation=" + I2S(AC_RT_ROUTE_CONTINUATION_MODE) + " exitAngle=" + R2S(AC_RT_PLAN_EXIT_ANGLE) + " initialFacing=" + R2S(initialFacingAngle * bj_RADTODEG) + " grid=" + I2S(AC_RT_PATH_MIN_X) + "," + I2S(AC_RT_PATH_MIN_Y) + " " + I2S(AC_RT_PATH_WIDTH) + "x" + I2S(AC_RT_PATH_HEIGHT) + " explored=" + I2S(AC_RT_PATH_EXPLORED) + " maxNodes=" + I2S(AC_RT_PATH_MAX_NODES) + " waypoints=" + I2S(pathWaypointCount) + " first=" + R2S(firstWaypointX) + "," + R2S(firstWaypointY) + " last=" + R2S(lastWaypointX) + "," + R2S(lastWaypointY) + " stage1Failure=" + I2S(AC_RT_ROUTE_STAGE1_FAILURE) + " failure=" + I2S(AC_RT_PATH_FAILURE) + " planSeconds=" + R2S(planElapsed))
    endif
    call AC_RT_PerfFinishJob(pathWaypointCount > 0)
    set AC_RT_ROUTE_ACTIVE_JOB = null
    set AC_RT_ROUTE_JOB_PHASE = 0
    call AC_RT_CompleteChargePlan(job)
    set job = null
endfunction

function AC_RT_RouteJobProcessPhase takes nothing returns nothing
    // 1 setup, 2 exact A* search, 3 search result handoff, 6 target commit,
    // 7 straight continuation check, 11 finalize.
    if AC_RT_ROUTE_ACTIVE_JOB == null then
        return
    endif
    if AC_RT_ROUTE_JOB_PHASE == 1 then
        call AC_RT_RouteJobSetup(AC_RT_ROUTE_ACTIVE_JOB)
    elseif AC_RT_ROUTE_JOB_PHASE == 2 then
        if AC_RT_ASTAR_STATUS == 0 then
            set AC_RT_ASTAR_STATUS = AC_RT_AStarStepExact(AC_RT_PATH_SLICE_NODES)
        endif
        if AC_RT_ROUTE_JOB_PHASE == 2 then
            call AC_RT_RouteFinishSearch()
        endif
    elseif AC_RT_ROUTE_JOB_PHASE == 3 then
        call AC_RT_RouteHandleStage1Search()
    elseif AC_RT_ROUTE_JOB_PHASE == 6 then
        call AC_RT_RouteStage1Done()
    elseif AC_RT_ROUTE_JOB_PHASE == 7 then
        call AC_RT_RouteStage2Start()
    elseif AC_RT_ROUTE_JOB_PHASE == 11 then
        call AC_RT_RouteFinalizeJob()
    endif
endfunction

function AC_RT_RouteJobTick takes nothing returns nothing
    local timer worker = GetExpiredTimer()
    local integer phases = 0
    local integer currentPhase
    local timer finishedJob
    local unit activeCaster
    set AC_RT_ROUTE_JOB_SCHEDULED = false
    if AC_RT_ROUTE_ACTIVE_JOB == null then
        call AC_RT_RouteJobActivate()
    else
        call AC_RT_PerfBeginTick()
    endif
    if AC_RT_ROUTE_ACTIVE_JOB != null then
        set activeCaster = LoadUnitHandle(AC_RT_CHARGE_HT, GetHandleId(AC_RT_ROUTE_ACTIVE_JOB), 0)
        if activeCaster == null or GetUnitTypeId(activeCaster) == 0 or GetWidgetLife(activeCaster) <= 0.405 then
            set finishedJob = AC_RT_ROUTE_ACTIVE_JOB
            set AC_RT_ROUTE_ACTIVE_JOB = null
            set AC_RT_ROUTE_JOB_PHASE = 0
            call AC_RT_PerfFinishJob(false)
            call AC_RT_CompleteChargePlan(finishedJob)
            set finishedJob = null
        else
            loop
                exitwhen AC_RT_ROUTE_ACTIVE_JOB == null or phases >= 8
                set currentPhase = AC_RT_ROUTE_JOB_PHASE
                call AC_RT_RouteJobProcessPhase()
                set phases = phases + 1
                exitwhen AC_RT_ROUTE_ACTIVE_JOB == null
            exitwhen AC_RT_ROUTE_JOB_PHASE == 2
                exitwhen currentPhase == 1
            endloop
        endif
    endif
    if AC_RT_ROUTE_ACTIVE_JOB != null and AC_RT_PERF_JOB_AUTO then
        set AC_RT_PERF_PREVIOUS_TICK_WORKED = true
    endif
    if AC_RT_ROUTE_ACTIVE_JOB != null or AC_RT_ROUTE_JOB_QUEUE_COUNT > 0 then
        call TimerStart(worker, AC_RT_ROUTE_JOB_INTERVAL, false, function AC_RT_RouteJobTick)
        set AC_RT_ROUTE_JOB_SCHEDULED = true
    endif
    set activeCaster = null
    set worker = null
endfunction

function AC_RT_RouteJobSchedule takes real delay returns nothing
    if AC_RT_ROUTE_JOB_TIMER == null then
        set AC_RT_ROUTE_JOB_TIMER = CreateTimer()
    endif
    if not AC_RT_ROUTE_JOB_SCHEDULED then
        set AC_RT_ROUTE_JOB_SCHEDULED = true
        call TimerStart(AC_RT_ROUTE_JOB_TIMER, delay, false, function AC_RT_RouteJobTick)
    endif
endfunction

function AC_RT_RouteJobEnqueue takes timer job returns nothing
    if job == null or AC_RT_ROUTE_JOB_QUEUE_COUNT >= AC_RT_ROUTE_JOB_QUEUE_MAX then
        return
    endif
    set AC_RT_ROUTE_JOB_QUEUE[AC_RT_ROUTE_JOB_QUEUE_COUNT] = job
    set AC_RT_ROUTE_JOB_QUEUE_COUNT = AC_RT_ROUTE_JOB_QUEUE_COUNT + 1
    call AC_RT_RouteJobSchedule(0.0)
endfunction

function AC_RT_OnChargePoint takes unit caster, real targetX, real targetY, boolean sealedCharge returns nothing
    local integer unitId
    local integer timerId
    local integer abilityId
    local integer manaCost
    local integer terrainMode
    local timer previous
    local timer t
    local timer planWatchdog
    local group hitGroup
    local real startX
    local real startY
    local real dx
    local real dy
    local real angle
    local real chargeDistance
    local real chargeDistanceCap
    local real originalChargeDistance
    local real chargeCooldown
    local real chargeRadius
    local real planningDistance
    local real chargeDamage
    local real clickDistance
    local boolean treeBreaking
    local boolean stopAtTarget
    local real planStartTime = 0.0
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        return
    endif
    if sealedCharge and not AC_RT_HasSealedWarglaive(caster) then
        return
    endif
    set unitId = GetHandleId(caster)
    set previous = LoadTimerHandle(AC_RT_CASTER_HT, unitId, 0)
    if previous != null then
        call AC_RT_LogRoute("event=CAST_REJECTED reason=ACTIVE_TIMER sealed=" + AC_RT_DebugBool(sealedCharge) + " unit=" + I2S(unitId))
        set previous = null
        return
    endif
    set startX = GetUnitX(caster)
    set startY = GetUnitY(caster)
    set dx = targetX - startX
    set dy = targetY - startY
    set clickDistance = SquareRoot(dx * dx + dy * dy)
    if dx * dx + dy * dy < 1.0 then
        set angle = GetUnitFacing(caster) * bj_DEGTORAD
    else
        set angle = Atan2(dy, dx)
    endif
    if sealedCharge then
        set abilityId = AC_RT_SEALED_CHARGE_ABILITY
        set manaCost = AC_RT_SEALED_CHARGE_MANA_COST
        set chargeDamage = I2R(GetHeroAgi(caster, true)) * AC_RT_SEALED_CHARGE_DAMAGE_MULT
        set chargeDistance = RMinBJ(AC_RT_SEALED_CHARGE_MAX_DISTANCE, AC_RT_SEALED_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * AC_RT_SEALED_CHARGE_AGI_MULT)
    else
        set abilityId = 'A113'
        set manaCost = AC_RT_CHARGE_MANA_COST
        if AC_RT_HasAgilityTalent(caster) and not AC_RT_HasFullWarglaive(caster) then
            set chargeDamage = 40.0 + I2R(GetHeroAgi(caster, true)) * 1.5
            set chargeDistanceCap = 1800.0
            set chargeDistance = RMinBJ(chargeDistanceCap, RMaxBJ(450.0, 200.0 + I2R(GetHeroAgi(caster, true)) * 6.0))
        else
            set chargeDamage = I2R(GetHeroAgi(caster, true)) * 3.0
            set chargeDistance = RMinBJ(AC_RT_CHARGE_MAX_DISTANCE, RMaxBJ(AC_RT_CHARGE_MIN_DISTANCE, AC_RT_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * AC_RT_CHARGE_AGI_MULT))
        endif
        if AC_RT_AgilityNode(caster, 'T603') then
            if AC_RT_HasFullWarglaive(caster) then
                set chargeDistance = RMinBJ(AC_RT_CHARGE_MAX_DISTANCE + 300.0, RMaxBJ(AC_RT_CHARGE_MIN_DISTANCE, AC_RT_CHARGE_BASE_DISTANCE + 200.0 + I2R(GetHeroAgi(caster, true)) * (AC_RT_CHARGE_AGI_MULT + 2.0)))
            else
                set chargeDistanceCap = 2100.0
                set chargeDistance = RMinBJ(chargeDistanceCap, RMaxBJ(450.0, 400.0 + I2R(GetHeroAgi(caster, true)) * 8.0))
            endif
        endif
        if AC_RT_AgilityNode(caster, 'T612') then
            set chargeDamage = chargeDamage + I2R(GetHeroAgi(caster, true)) * 2.0
        endif
    endif
    if AC_RT_AgilityNode(caster, 'T608') then
        set chargeDamage = chargeDamage * 1.15
    endif
    set chargeCooldown = AC_RT_GetChargeCooldown(caster, abilityId, sealedCharge)
    set chargeRadius = AC_RT_CHARGE_RADIUS
    if AC_RT_AgilityNode(caster, 'T606') then
        set chargeRadius = chargeRadius + 60.0
    endif
    set originalChargeDistance = chargeDistance
    set terrainMode = AC_RT_GetTerrainMode(caster)
    set stopAtTarget = (AC_RT_StopsAtTarget(caster) or AC_RT_AgilityNode(caster, 'T610')) and clickDistance > 0.5 and clickDistance <= chargeDistance + 0.5
    if stopAtTarget and not AC_RT_IsRouteMode(terrainMode) then
        set chargeDistance = clickDistance
    endif
    if AC_RT_IsRouteMode(terrainMode) then
        set planningDistance = AC_RT_CHARGE_PLANNING_DISTANCE
    else
        set planningDistance = chargeDistance
    endif
    set treeBreaking = AC_RT_UsesTreeBreaking(caster)
    set t = CreateTimer()
    set timerId = GetHandleId(t)
    set hitGroup = CreateGroup()
    call SaveUnitHandle(AC_RT_CHARGE_HT, timerId, 0, caster)
    call SaveGroupHandle(AC_RT_CHARGE_HT, timerId, 1, hitGroup)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 2, 0)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 3, startX)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 4, startY)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 5, angle)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 6, chargeDamage)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 7, chargeDistance)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 48, chargeCooldown)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 49, chargeRadius)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 50, originalChargeDistance)
    if AC_RT_AgilityNode(caster, 'T610') and not sealedCharge then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 51, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 51, 0)
    endif
    call SaveReal(AC_RT_CHARGE_HT, timerId, 8, GetUnitAcquireRange(caster))
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 10, unitId)
    if sealedCharge then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 11, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 11, 0)
    endif
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 12, abilityId)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 13, terrainMode)
    if stopAtTarget then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 40, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 40, 0)
    endif
    if treeBreaking then
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 14, 1)
    else
        call SaveInteger(AC_RT_CHARGE_HT, timerId, 14, 0)
    endif
    call SaveReal(AC_RT_CHARGE_HT, timerId, 30, targetX)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 31, targetY)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 32, planningDistance)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 33, angle)
    if AC_RT_ROUTE_DEBUG and AC_RT_COOLDOWN_CLOCK != null then
        set planStartTime = TimerGetElapsed(AC_RT_COOLDOWN_CLOCK)
    endif
    call SaveReal(AC_RT_CHARGE_HT, timerId, 34, planStartTime)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 46, 0)
    call SaveReal(AC_RT_CHARGE_HT, timerId, 47, 0.0)
    set planWatchdog = CreateTimer()
    call SaveUnitHandle(AC_RT_PLAN_HT, GetHandleId(planWatchdog), 0, caster)
    call SaveTimerHandle(AC_RT_PLAN_HT, GetHandleId(planWatchdog), 1, t)
    call SaveGroupHandle(AC_RT_PLAN_HT, GetHandleId(planWatchdog), 2, hitGroup)
    call SaveInteger(AC_RT_PLAN_HT, GetHandleId(planWatchdog), 3, abilityId)
    call SaveInteger(AC_RT_PLAN_HT, GetHandleId(planWatchdog), 4, manaCost)
    call SaveInteger(AC_RT_PLAN_HT, GetHandleId(planWatchdog), 5, unitId)
    call SaveTimerHandle(AC_RT_CHARGE_HT, timerId, 28, planWatchdog)
    set planWatchdog = null
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 42, AC_RT_CHARGE_STATE_CASTING)
    call AC_RT_SetChargeState(caster, AC_RT_CHARGE_STATE_CASTING)
    call SaveTimerHandle(AC_RT_CASTER_HT, unitId, 0, t)
    call PauseUnit(caster, true)
    call SaveInteger(AC_RT_CHARGE_HT, timerId, 44, 1)
    call SetUnitPathing(caster, false)
    call SetUnitAcquireRange(caster, 0.0)
    if AC_RT_IsRouteMode(terrainMode) then
        call AC_RT_RouteJobEnqueue(t)
    else
        set AC_RT_ROUTE_PATH_COUNT = 0
        set AC_RT_ROUTE_PATH_LENGTH = 0.0
        set AC_RT_PLAN_START_X = startX
        set AC_RT_PLAN_START_Y = startY
        call AC_RT_CompleteChargePlan(t)
    endif
    set previous = null
    set t = null
    set hitGroup = null
endfunction

function AC_RT_BeginHuntingOrbit takes timer t, real movedDistance returns boolean
    return false
endfunction

// END PORTED REFORGED ROUTE TASKS

function AC_WarglaiveFinishCharge takes timer t, boolean completed returns nothing
    local integer timerId = GetHandleId(t)
    local integer unitId
    local unit caster = LoadUnitHandle(AC_WGL_CHARGE_TABLE, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_WGL_CHARGE_TABLE, timerId, 1)
    local effect chargeEffect = LoadEffectHandle(AC_WGL_CHARGE_TABLE, timerId, 12)
    if caster != null and GetUnitTypeId(caster) != 0 then
        set unitId = GetHandleId(caster)
        if LoadTimerHandle(AC_WGL_CASTER_TABLE, unitId, 0) == t then
            call FlushChildHashtable(AC_WGL_CASTER_TABLE, unitId)
        endif
        call PauseUnit(caster, false)
        call SetUnitPathing(caster, true)
        call SetUnitTimeScale(caster, 1.0)
        call IssueImmediateOrder(caster, "stop")
        call ResetUnitAnimation(caster)
        if completed and GetWidgetLife(caster) > 0.405 and AC_HasItem(caster, AC_WARGLAIVE_ITEM) then
            call AC_WarglaiveApplyTrueMan(caster)
        endif
    endif
    if hitGroup != null then
        call DestroyGroup(hitGroup)
    endif
    if chargeEffect != null then
        call DestroyEffect(chargeEffect)
    endif
    call FlushChildHashtable(AC_WGL_CHARGE_TABLE, timerId)
    call DestroyTimer(t)
    set caster = null
    set hitGroup = null
    set chargeEffect = null
endfunction

function AC_WarglaiveCancelChargeForUnit takes unit u returns nothing
    call AC_RT_CancelChargeForUnit(u)
endfunction

function AC_WarglaiveChargeTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(AC_WGL_CHARGE_TABLE, timerId, 0)
    local group hitGroup = LoadGroupHandle(AC_WGL_CHARGE_TABLE, timerId, 1)
    local group candidates
    local unit victim
    local integer step = LoadInteger(AC_WGL_CHARGE_TABLE, timerId, 2)
    local integer waypointCount = LoadInteger(AC_WGL_CHARGE_TABLE, timerId, 8)
    local integer waypointIndex = LoadInteger(AC_WGL_CHARGE_TABLE, timerId, 9)
    local real damage = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 6)
    local real pathRemaining = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 10)
    local real lastAngle = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 5)
    local real moveRemaining = RMinBJ(AC_WGL_CHARGE_STEP, pathRemaining)
    local real currentX
    local real currentY
    local real targetX
    local real targetY
    local real dx
    local real dy
    local real segmentDistance
    local real moved = 0.0
    local real ratio
    local real proposedMove
    local real x
    local real y
    local integer nextWaypointIndex
    local boolean treeBreaking = LoadInteger(AC_WGL_CHARGE_TABLE, timerId, 11) != 0
    local boolean routeBlocked = false
    local boolean scanTargets
    local boolean finalStep
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 or not AC_HasItem(caster, AC_WARGLAIVE_ITEM) then
        call AC_WarglaiveFinishCharge(t, false)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if LoadTimerHandle(AC_WGL_CASTER_TABLE, GetHandleId(caster), 0) != t or IsUnitType(caster, UNIT_TYPE_STUNNED) then
        call AC_WarglaiveFinishCharge(t, false)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    set currentX = GetUnitX(caster)
    set currentY = GetUnitY(caster)
    set x = currentX
    set y = currentY
    set step = step + 1
    loop
        exitwhen moveRemaining <= 0.001 or waypointIndex > waypointCount
        set targetX = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 100 + waypointIndex)
        set targetY = LoadReal(AC_WGL_CHARGE_TABLE, timerId, 200 + waypointIndex)
        set dx = targetX - currentX
        set dy = targetY - currentY
        set segmentDistance = SquareRoot(dx * dx + dy * dy)
        if segmentDistance <= 0.5 then
            set waypointIndex = waypointIndex + 1
        else
            set lastAngle = Atan2(dy, dx)
            if segmentDistance <= moveRemaining then
                set x = targetX
                set y = targetY
                set proposedMove = segmentDistance
                set nextWaypointIndex = waypointIndex + 1
            else
                set ratio = moveRemaining / segmentDistance
                set x = currentX + dx * ratio
                set y = currentY + dy * ratio
                set proposedMove = moveRemaining
                set nextWaypointIndex = waypointIndex
            endif
            if treeBreaking then
                call AC_WarglaiveBreakTreesOnPath(currentX, currentY, x, y)
            elseif AC_WarglaiveTreeSegmentBlocked(currentX, currentY, x, y) then
                set routeBlocked = true
                set moveRemaining = 0.0
            endif
            if not routeBlocked then
                set currentX = x
                set currentY = y
                set moved = moved + proposedMove
                set moveRemaining = moveRemaining - proposedMove
                set waypointIndex = nextWaypointIndex
            endif
        endif
    endloop
    if routeBlocked then
        set x = currentX
        set y = currentY
    endif
    if moved <= 0.001 then
        call AC_WarglaiveFinishCharge(t, false)
        set candidates = null
        set victim = null
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    set pathRemaining = RMaxBJ(0.0, pathRemaining - moved)
    call SaveInteger(AC_WGL_CHARGE_TABLE, timerId, 9, waypointIndex)
    call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 10, pathRemaining)
    call SetUnitX(caster, x)
    call SetUnitY(caster, y)
    call SetUnitFacing(caster, lastAngle * bj_RADTODEG)
    set finalStep = pathRemaining <= 0.001 or waypointIndex > waypointCount or routeBlocked
    set scanTargets = ModuloInteger(step - 1, 3) == 0 or finalStep
    if scanTargets then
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
                call AC_WarglaiveStunVictim(caster, victim)
                call AC_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
            endif
        endloop
        call DestroyGroup(candidates)
    endif
    call SaveInteger(AC_WGL_CHARGE_TABLE, timerId, 2, step)
    if routeBlocked then
        call AC_WarglaiveFinishCharge(t, false)
    elseif pathRemaining <= 0.001 or waypointIndex > waypointCount then
        call AC_WarglaiveFinishCharge(t, true)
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
    local effect chargeEffect
    local real startX
    local real startY
    local real dx
    local real dy
    local real angle
    local real directionX
    local real directionY
    local real chargeDistance
    local integer waypointCount
    local boolean breakTrees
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
    set startX = GetUnitX(caster)
    set startY = GetUnitY(caster)
    set dx = targetX - startX
    set dy = targetY - startY
    if dx * dx + dy * dy < 1.0 then
        set angle = GetUnitFacing(caster) * bj_DEGTORAD
    else
        set angle = Atan2(dy, dx)
    endif
    set directionX = Cos(angle)
    set directionY = Sin(angle)
    set chargeDistance = RMinBJ(AC_WGL_CHARGE_MAX_DISTANCE, RMaxBJ(AC_WGL_CHARGE_MIN_DISTANCE, AC_WGL_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * AC_WGL_CHARGE_AGI_MULT))
    set breakTrees = AC_WGL_UsesTreeBreaking(caster)
    call PauseUnit(caster, true)
    call SetUnitPathing(caster, false)
    set waypointCount = AC_WGL_PlanChargePath(startX, startY, targetX, targetY, directionX, directionY, chargeDistance, breakTrees)
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 or not AC_HasItem(caster, AC_WARGLAIVE_ITEM) then
        if caster != null and GetUnitTypeId(caster) != 0 then
            call PauseUnit(caster, false)
            call SetUnitPathing(caster, true)
            call ResetUnitAnimation(caster)
        endif
        return
    endif
    if waypointCount < 2 then
        call PauseUnit(caster, false)
        call SetUnitPathing(caster, true)
        call SetUnitTimeScale(caster, 1.0)
        call ResetUnitAnimation(caster)
        call DisplayTimedTextToPlayer(GetOwningPlayer(caster), 0.0, 0.0, 3.0, "|cff66ccff[ALAS Classic]|r 附近没有可冲锋路径")
        return
    endif
    call PlaySound("Abilities\\Spells\\Human\\ThunderClap\\ThunderClapCaster.wav")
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
    call SaveReal(AC_WGL_CHARGE_TABLE, timerId, 7, chargeDistance)
    if breakTrees then
        call SaveInteger(AC_WGL_CHARGE_TABLE, timerId, 11, 1)
    else
        call SaveInteger(AC_WGL_CHARGE_TABLE, timerId, 11, 0)
    endif
    if not AC_WGL_StoreChargePath(timerId, waypointCount, chargeDistance) then
        call FlushChildHashtable(AC_WGL_CHARGE_TABLE, timerId)
        call DestroyGroup(hitGroup)
        call DestroyTimer(t)
        call PauseUnit(caster, false)
        call SetUnitPathing(caster, true)
        call ResetUnitAnimation(caster)
        set previous = null
        set t = null
        set hitGroup = null
        return
    endif
    if AC_WARGLAIVE_CHARGE_EFFECT != "" then
        set chargeEffect = AddSpecialEffectTarget(AC_WARGLAIVE_CHARGE_EFFECT, caster, "origin")
        call SaveEffectHandle(AC_WGL_CHARGE_TABLE, timerId, 12, chargeEffect)
    endif
    call SaveTimerHandle(AC_WGL_CASTER_TABLE, unitId, 0, t)
    call SetUnitFacing(caster, angle * bj_RADTODEG)
    call PauseUnit(caster, false)
    call SetUnitTimeScale(caster, 2.0)
    call SetUnitAnimation(caster, "walk")
    call TimerStart(t, AC_WGL_CHARGE_INTERVAL, true, function AC_WarglaiveChargeTick)
    set previous = null
    set t = null
    set hitGroup = null
    set chargeEffect = null
endfunction

function AC_OnWarglaiveCharge takes nothing returns nothing
    if GetSpellAbilityId() != AC_WARGLAIVE_CHARGE then
        return
    endif
    call AC_RT_OnChargePoint(GetTriggerUnit(), GetSpellTargetX(), GetSpellTargetY(), false)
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
    if victim != null then
        call AC_WarglaiveCancelChargeForUnit(victim)
        call AC_WarglaiveClearTrueMan(victim)
    endif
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

function AC_WGL_ConfigBoolName takes boolean value returns string
    if value then
        return "开启"
    endif
    return "关闭"
endfunction

function AC_WGL_HuntingRangeName takes integer mode returns string
    if mode == 1 then
        return "中（600）"
    elseif mode == 2 then
        return "高（700）"
    endif
    return "低（500）"
endfunction

function AC_WGL_ConfigNextHuntingRange takes integer mode returns integer
    if mode == 0 then
        return 1
    elseif mode == 1 then
        return 2
    endif
    return 0
endfunction

function AC_WGL_RenderConfigDialog takes integer playerId returns nothing
    local dialog dlg = AC_WGL_CONFIG_DIALOG[playerId]
    if dlg == null then
        return
    endif
    call DialogDisplay(Player(playerId), dlg, false)
    call DialogClear(dlg)
    call DialogSetMessage(dlg, "蛋刀冲锋设置｜破树：" + AC_WGL_ConfigBoolName(AC_WGL_TREE_CONFIG_TEMP[playerId]) + "｜狩猎范围：" + AC_WGL_HuntingRangeName(AC_WGL_HUNTING_RANGE_TEMP[playerId]))
    set AC_WGL_CONFIG_TREE_BUTTON[playerId] = DialogAddButton(dlg, "破树：" + AC_WGL_ConfigBoolName(AC_WGL_TREE_CONFIG_TEMP[playerId]) + "（点击切换）", 0)
    set AC_WGL_CONFIG_HUNTING_BUTTON[playerId] = DialogAddButton(dlg, "狩猎范围：" + AC_WGL_HuntingRangeName(AC_WGL_HUNTING_RANGE_TEMP[playerId]) + "（点击切换）", 0)
    set AC_WGL_CONFIG_CONFIRM_BUTTON[playerId] = DialogAddButton(dlg, "确认并关闭", 0)
    set dlg = null
endfunction

function AC_WGL_ShowConfigDialog takes player p returns nothing
    local integer playerId
    if p == null then
        return
    endif
    set playerId = GetPlayerId(p)
    if playerId < 0 or playerId >= bj_MAX_PLAYERS then
        return
    endif
    set AC_WGL_TREE_CONFIG_TEMP[playerId] = AC_WGL_TREE_BREAKING[playerId]
    set AC_WGL_HUNTING_RANGE_TEMP[playerId] = AC_RT_HUNTING_RANGES[playerId]
    call AC_WGL_RenderConfigDialog(playerId)
    call DialogDisplay(p, AC_WGL_CONFIG_DIALOG[playerId], true)
endfunction

function AC_WGL_OnConfigDialog takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local integer playerId = GetPlayerId(p)
    local button clicked = GetClickedButton()
    if playerId < 0 or playerId >= bj_MAX_PLAYERS then
        return
    endif
    if clicked == AC_WGL_CONFIG_TREE_BUTTON[playerId] then
        set AC_WGL_TREE_CONFIG_TEMP[playerId] = not AC_WGL_TREE_CONFIG_TEMP[playerId]
    elseif clicked == AC_WGL_CONFIG_HUNTING_BUTTON[playerId] then
        set AC_WGL_HUNTING_RANGE_TEMP[playerId] = AC_WGL_ConfigNextHuntingRange(AC_WGL_HUNTING_RANGE_TEMP[playerId])
    elseif clicked == AC_WGL_CONFIG_CONFIRM_BUTTON[playerId] then
        set AC_WGL_TREE_BREAKING[playerId] = AC_WGL_TREE_CONFIG_TEMP[playerId]
        set AC_RT_HUNTING_RANGES[playerId] = AC_WGL_HUNTING_RANGE_TEMP[playerId]
        call DialogDisplay(p, AC_WGL_CONFIG_DIALOG[playerId], false)
        call DisplayTimedTextToPlayer(p, 0.0, 0.0, 8.0, "|cff66ccff[ALAS Classic]|r 蛋刀破树：" + AC_WGL_ConfigBoolName(AC_WGL_TREE_BREAKING[playerId]))
        return
    endif
    call AC_WGL_RenderConfigDialog(playerId)
    call DialogDisplay(p, AC_WGL_CONFIG_DIALOG[playerId], true)
endfunction

function AC_WGL_OnConfigCommand takes nothing returns nothing
    call AC_WGL_ShowConfigDialog(GetTriggerPlayer())
endfunction

function AC_WGL_InitConfig takes nothing returns nothing
    local integer i = 0
    local trigger t = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        set AC_WGL_TREE_BREAKING[i] = true
        set AC_WGL_TREE_CONFIG_TEMP[i] = true
        set AC_WGL_HUNTING_RANGES[i] = 0
        set AC_WGL_HUNTING_RANGE_TEMP[i] = 0
        set AC_RT_HUNTING_RANGES[i] = 0
        set AC_WGL_CONFIG_DIALOG[i] = DialogCreate()
        call AC_WGL_RenderConfigDialog(i)
        call TriggerRegisterDialogEvent(t, AC_WGL_CONFIG_DIALOG[i])
        set i = i + 1
    endloop
    call TriggerAddAction(t, function AC_WGL_OnConfigDialog)
    set t = null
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
    call AC_WGL_InitTreeTypes()
    call AC_WGL_InitBuildingTypes()
    call AC_WGL_InitConfig()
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
    set AC_WGL_TRUE_MAN_TABLE = InitHashtable()
    set AC_WGL_TRUE_MAN_TIMER_TABLE = InitHashtable()
    set AC_FX_TABLE = InitHashtable()
    call AC_RT_Init()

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

    set i = 0
    set t = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wgl config", true)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function AC_WGL_OnConfigCommand)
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
