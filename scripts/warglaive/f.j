
//============================================================================
// WARGLAIVE OF AZZINOTH - SCRIPTED BARBARIC CHARGE
//============================================================================
function WGL_HasEquippedItem takes unit u, integer itemId returns boolean
    local integer slot = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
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

function WGL_UnitHasItem takes unit u, integer itemId returns boolean
    local integer slot = 0
    local integer bagSize = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    if WGL_ITEM_ACTIVE then
        return WGL_HasEquippedItem(u, itemId)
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

function WGL_HasFullWarglaive takes unit u returns boolean
    return WGL_UnitHasItem(u, 'I106')
endfunction

function WGL_HasSealedWarglaive takes unit u returns boolean
    return WGL_UnitHasItem(u, 'I108')
endfunction

function WGL_HasWarglaive takes unit u returns boolean
    if WGL_HasFullWarglaive(u) then
        return true
    endif
    return WGL_HasSealedWarglaive(u)
endfunction

function WGL_CooldownClockTick takes nothing returns nothing
endfunction

function WGL_JudgmentExpire takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer castId = GetHandleId(t)
    local unit u = LoadUnitHandle(WGL_JUDGMENT_CAST_HT, castId, 0)
    local group targets = LoadGroupHandle(WGL_JUDGMENT_CAST_HT, castId, 1)
    local unit target
    local integer casterId = LoadInteger(WGL_JUDGMENT_CAST_HT, castId, 2)
    local integer hits
    if casterId != 0 and targets != null then
        loop
            set target = FirstOfGroup(targets)
            exitwhen target == null
            call GroupRemoveUnit(targets, target)
            set hits = LoadInteger(WGL_JUDGMENT_HT, casterId, GetHandleId(target))
            if hits <= 1 then
                call RemoveSavedInteger(WGL_JUDGMENT_HT, casterId, GetHandleId(target))
            else
                call SaveInteger(WGL_JUDGMENT_HT, casterId, GetHandleId(target), hits - 1)
            endif
            set target = null
        endloop
    endif
    if targets != null then
        call DestroyGroup(targets)
    endif
    call FlushChildHashtable(WGL_JUDGMENT_CAST_HT, castId)
    call DestroyTimer(t)
    set targets = null
    set u = null
    set t = null
endfunction

function WGL_RegisterJudgmentTargets takes unit u, unit spellTarget, real targetX, real targetY, boolean sealedWave returns integer
    local timer t = CreateTimer()
    local integer castId = GetHandleId(t)
    local integer casterId = GetHandleId(u)
    local integer hits
    local integer count = 0
    local group scan = CreateGroup()
    local group targets = CreateGroup()
    local unit target
    local player owner = GetOwningPlayer(u)
    local real startX = GetUnitX(u)
    local real startY = GetUnitY(u)
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real dirX
    local real dirY
    local real relX
    local real relY
    local real forward
    local real lateral
    local real sealedDamage = 50.0 + I2R(GetHeroAgi(u, true)) * 0.5
    if distance < 1.0 then
        set dirX = Cos(GetUnitFacing(u) * bj_DEGTORAD)
        set dirY = Sin(GetUnitFacing(u) * bj_DEGTORAD)
    else
        set dirX = dx / distance
        set dirY = dy / distance
    endif
    call GroupEnumUnitsInRange(scan, startX, startY, WGL_JUDGMENT_PATH_LENGTH + WGL_JUDGMENT_PATH_RADIUS, null)
    loop
        set target = FirstOfGroup(scan)
        exitwhen target == null
        call GroupRemoveUnit(scan, target)
        if target != u and GetWidgetLife(target) > 0.405 and IsUnitEnemy(target, owner) and not IsUnitType(target, UNIT_TYPE_FLYING) then
            set relX = GetUnitX(target) - startX
            set relY = GetUnitY(target) - startY
            set forward = relX * dirX + relY * dirY
            set lateral = RAbsBJ(relX * dirY - relY * dirX)
            if forward >= -64.0 and forward <= WGL_JUDGMENT_PATH_LENGTH and lateral <= WGL_JUDGMENT_PATH_RADIUS then
                call GroupAddUnit(targets, target)
                if not sealedWave then
                    set hits = LoadInteger(WGL_JUDGMENT_HT, casterId, GetHandleId(target))
                    call SaveInteger(WGL_JUDGMENT_HT, casterId, GetHandleId(target), hits + 1)
                endif
                set count = count + 1
            endif
        endif
        set target = null
    endloop
    if spellTarget != null and GetWidgetLife(spellTarget) > 0.405 and IsUnitEnemy(spellTarget, owner) and not IsUnitInGroup(spellTarget, targets) then
        call GroupAddUnit(targets, spellTarget)
        if not sealedWave then
            set hits = LoadInteger(WGL_JUDGMENT_HT, casterId, GetHandleId(spellTarget))
            call SaveInteger(WGL_JUDGMENT_HT, casterId, GetHandleId(spellTarget), hits + 1)
        endif
        set count = count + 1
    endif
    if sealedWave then
        if count > 0 then
            set WGL_APPLYING_JUDGMENT_DAMAGE = true
            loop
                set target = FirstOfGroup(targets)
                exitwhen target == null
                call GroupRemoveUnit(targets, target)
                call UnitDamageTarget(u, target, sealedDamage, false, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)
                set target = null
            endloop
            set WGL_APPLYING_JUDGMENT_DAMAGE = false
        endif
        call DestroyGroup(targets)
        call DestroyTimer(t)
        set targets = null
    else
        if count > 0 then
            call SaveUnitHandle(WGL_JUDGMENT_CAST_HT, castId, 0, u)
            call SaveGroupHandle(WGL_JUDGMENT_CAST_HT, castId, 1, targets)
            call SaveInteger(WGL_JUDGMENT_CAST_HT, castId, 2, casterId)
            call TimerStart(t, WGL_JUDGMENT_DAMAGE_WINDOW, false, function WGL_JudgmentExpire)
            set targets = null
        else
            call DestroyGroup(targets)
            call DestroyTimer(t)
            set targets = null
        endif
    endif
    call DestroyGroup(scan)
    set scan = null
    set owner = null
    set t = null
    return count
endfunction

function WGL_SyncUnit takes unit u returns nothing
    local integer unitId
    local boolean hasFull
    local boolean hasSealed
    local boolean sealedActive
    local real cooldownRemaining
    local real cooldownExpires
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if not IsUnitType(u, UNIT_TYPE_HERO) then
        return
    endif
    set hasFull = WGL_HasFullWarglaive(u)
    set hasSealed = WGL_HasSealedWarglaive(u)
    set sealedActive = hasSealed and not hasFull
    if WGL_ITEM_ACTIVE then
        if sealedActive then
            if GetUnitAbilityLevel(u, WGL_SEALED_AGILITY_ABILITY) == 0 then
                call UnitAddAbility(u, WGL_SEALED_AGILITY_ABILITY)
                call UnitMakeAbilityPermanent(u, true, WGL_SEALED_AGILITY_ABILITY)
            endif
            call BlzUnitHideAbility(u, WGL_SEALED_AGILITY_ABILITY, true)
        elseif GetUnitAbilityLevel(u, WGL_SEALED_AGILITY_ABILITY) > 0 then
            call UnitMakeAbilityPermanent(u, false, WGL_SEALED_AGILITY_ABILITY)
            call UnitRemoveAbility(u, WGL_SEALED_AGILITY_ABILITY)
        endif
        return
    endif
    if hasFull then
        if GetUnitAbilityLevel(u, 'A114') == 0 then
            call UnitAddAbility(u, 'A114')
            call UnitMakeAbilityPermanent(u, true, 'A114')
        endif
        call BlzUnitHideAbility(u, 'A114', true)
        if GetUnitAbilityLevel(u, 'A114') != 1 then
            call SetUnitAbilityLevel(u, 'A114', 1)
        endif
        if GetUnitAbilityLevel(u, 'A113') == 0 then
            call UnitAddAbility(u, 'A113')
            call UnitMakeAbilityPermanent(u, true, 'A113')
            set unitId = GetHandleId(u)
            set cooldownExpires = LoadReal(WGL_COOLDOWN_HT, unitId, 0)
            set cooldownRemaining = cooldownExpires - TimerGetElapsed(WGL_COOLDOWN_CLOCK)
            if cooldownRemaining > 0.0 then
                call BlzStartUnitAbilityCooldown(u, 'A113', cooldownRemaining)
            endif
            call FlushChildHashtable(WGL_COOLDOWN_HT, unitId)
        endif
    else
        call FlushChildHashtable(WGL_JUDGMENT_HT, GetHandleId(u))
        if GetUnitAbilityLevel(u, 'A114') > 0 then
            call UnitMakeAbilityPermanent(u, false, 'A114')
            call UnitRemoveAbility(u, 'A114')
        endif
        if GetUnitAbilityLevel(u, 'A113') > 0 then
            set unitId = GetHandleId(u)
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(u, 'A113')
            if cooldownRemaining > 0.0 then
                call SaveReal(WGL_COOLDOWN_HT, unitId, 0, TimerGetElapsed(WGL_COOLDOWN_CLOCK) + cooldownRemaining)
            else
                call FlushChildHashtable(WGL_COOLDOWN_HT, unitId)
            endif
            call UnitRemoveAbility(u, 'A113')
        endif
    endif
    if sealedActive then
        if GetUnitAbilityLevel(u, 'A186') == 0 then
            call UnitAddAbility(u, 'A186')
            call UnitMakeAbilityPermanent(u, true, 'A186')
        endif
        call BlzUnitHideAbility(u, 'A186', true)
        if GetUnitAbilityLevel(u, WGL_SEALED_CHARGE_ABILITY) == 0 then
            call UnitAddAbility(u, WGL_SEALED_CHARGE_ABILITY)
            call UnitMakeAbilityPermanent(u, true, WGL_SEALED_CHARGE_ABILITY)
            set unitId = GetHandleId(u)
            set cooldownExpires = LoadReal(WGL_COOLDOWN_HT, unitId, 1)
            set cooldownRemaining = cooldownExpires - TimerGetElapsed(WGL_COOLDOWN_CLOCK)
            if cooldownRemaining > 0.0 then
                call BlzStartUnitAbilityCooldown(u, WGL_SEALED_CHARGE_ABILITY, cooldownRemaining)
            endif
            call RemoveSavedReal(WGL_COOLDOWN_HT, unitId, 1)
        endif
    else
        if GetUnitAbilityLevel(u, 'A186') > 0 then
            call UnitMakeAbilityPermanent(u, false, 'A186')
            call UnitRemoveAbility(u, 'A186')
        endif
        if GetUnitAbilityLevel(u, WGL_SEALED_CHARGE_ABILITY) > 0 then
            set unitId = GetHandleId(u)
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(u, WGL_SEALED_CHARGE_ABILITY)
            if cooldownRemaining > 0.0 then
                call SaveReal(WGL_COOLDOWN_HT, unitId, 1, TimerGetElapsed(WGL_COOLDOWN_CLOCK) + cooldownRemaining)
            else
                call RemoveSavedReal(WGL_COOLDOWN_HT, unitId, 1)
            endif
            call UnitMakeAbilityPermanent(u, false, WGL_SEALED_CHARGE_ABILITY)
            call UnitRemoveAbility(u, WGL_SEALED_CHARGE_ABILITY)
        endif
    endif
endfunction

function WGL_DeferredSync takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit u = LoadUnitHandle(WGL_DEFERRED_HT, timerId, 0)
    if u != null and GetUnitTypeId(u) != 0 then
        call WGL_SyncUnit(u)
    endif
    call FlushChildHashtable(WGL_DEFERRED_HT, timerId)
    call DestroyTimer(t)
    set u = null
    set t = null
endfunction

function WGL_ScheduleSync takes unit u returns nothing
    local timer t = CreateTimer()
    call SaveUnitHandle(WGL_DEFERRED_HT, GetHandleId(t), 0, u)
    call TimerStart(t, 0.05, false, function WGL_DeferredSync)
    set t = null
endfunction

function WGL_DestroyTimedEffect takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer id = GetHandleId(t)
    local effect fx = LoadEffectHandle(WGL_FX_HT, id, 0)
    if fx != null then
        call DestroyEffect(fx)
    endif
    call FlushChildHashtable(WGL_FX_HT, id)
    call DestroyTimer(t)
    set fx = null
    set t = null
endfunction

function WGL_ShowTimedEffect takes string path, real x, real y, real duration returns nothing
    local timer t = CreateTimer()
    local effect fx = AddSpecialEffect(path, x, y)
    call SaveEffectHandle(WGL_FX_HT, GetHandleId(t), 0, fx)
    call TimerStart(t, duration, false, function WGL_DestroyTimedEffect)
    set fx = null
    set t = null
endfunction

function WGL_ShowGrowthText takes unit u returns nothing
    local texttag tt = CreateTextTag()
    if WGL_HasSealedWarglaive(u) then
        call SetTextTagText(tt, "封印·埃辛诺斯战刃·邪魂淬炼：敏捷 +1", 0.023)
    else
        call SetTextTagText(tt, "埃辛诺斯战刃·邪魂淬炼：敏捷 +1", 0.023)
    endif
    call SetTextTagPosUnit(tt, u, 64.0)
    call SetTextTagColor(tt, 120, 255, 140, 255)
    call SetTextTagVelocity(tt, 0.0, 0.035)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.2)
    call SetTextTagFadepoint(tt, 0.8)
    call SetTextTagVisibility(tt, GetLocalPlayer() == GetOwningPlayer(u))
    set tt = null
endfunction

function WGL_OnGrowthAttack takes nothing returns nothing
    local unit attacker = GetEventDamageSource()
    local unit victim = GetTriggerUnit()
    local integer unitId
    local integer agility
    local integer judgmentHits
    local boolean hasWarglaive
    local boolean hasSealed
    local boolean eventIsAttack
    local boolean targetIsEnemy
    local real eventDamage
    local real judgmentDamage
    local real targetLife
    local real now
    if WGL_APPLYING_JUDGMENT_DAMAGE then
        set attacker = null
        set victim = null
        return
    endif
    if attacker == null or GetUnitTypeId(attacker) == 0 then
        set attacker = null
        set victim = null
        return
    endif
    set hasWarglaive = false
    set hasSealed = false
    if IsUnitType(attacker, UNIT_TYPE_HERO) then
        set hasWarglaive = WGL_HasWarglaive(attacker)
        set hasSealed = WGL_HasSealedWarglaive(attacker)
    endif
    if victim == null or GetUnitTypeId(victim) == 0 then
        set attacker = null
        set victim = null
        return
    endif
    set agility = GetHeroAgi(attacker, true)
    set eventIsAttack = BlzGetEventIsAttack()
    set eventDamage = GetEventDamage()
    set targetLife = GetWidgetLife(victim)
    set targetIsEnemy = IsUnitEnemy(victim, GetOwningPlayer(attacker))
    set unitId = GetHandleId(attacker)
    set now = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    set judgmentHits = LoadInteger(WGL_JUDGMENT_HT, unitId, GetHandleId(victim))
    set judgmentDamage = 0.0
    if hasWarglaive and targetIsEnemy and not eventIsAttack and eventDamage >= 0.0 and judgmentHits > 0 then
        if hasSealed then
            set judgmentDamage = 50.0 + I2R(agility) * 0.50
        else
            set judgmentDamage = WGL_JUDGMENT_BASE_DAMAGE + I2R(agility) * WGL_JUDGMENT_AGI_MULT
        endif
        if judgmentHits == 1 then
            call RemoveSavedInteger(WGL_JUDGMENT_HT, unitId, GetHandleId(victim))
        else
            call SaveInteger(WGL_JUDGMENT_HT, unitId, GetHandleId(victim), judgmentHits - 1)
        endif
        set WGL_APPLYING_JUDGMENT_DAMAGE = true
        call UnitDamageTarget(attacker, victim, judgmentDamage, false, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)
        set WGL_APPLYING_JUDGMENT_DAMAGE = false
    endif
    if not IsUnitType(attacker, UNIT_TYPE_HERO) or not hasWarglaive then
        set attacker = null
        set victim = null
        return
    endif
    if targetLife <= 0.405 then
        set attacker = null
        set victim = null
        return
    endif
    if not targetIsEnemy then
        set attacker = null
        set victim = null
        return
    endif
    if not eventIsAttack then
        set attacker = null
        set victim = null
        return
    endif
    if now < LoadReal(WGL_GROWTH_HT, unitId, 0) then
        set attacker = null
        set victim = null
        return
    endif
    call SaveReal(WGL_GROWTH_HT, unitId, 0, now + WGL_GROWTH_ATTACK_GUARD)
    if not IsUnitType(victim, UNIT_TYPE_STRUCTURE) and not IsUnitType(victim, UNIT_TYPE_MECHANICAL) then
        if GetRandomInt(1, 100) <= WGL_GROWTH_CHANCE_PERCENT then
            call SetHeroAgi(attacker, GetHeroAgi(attacker, false) + 1, true)
            call WGL_ShowGrowthText(attacker)
        endif
    endif
    set attacker = null
    set victim = null
endfunction

function WGL_IsChargeTarget takes unit caster, unit target returns boolean
    if target == null or GetUnitTypeId(target) == 0 then
        return false
    endif
    if target == caster or GetWidgetLife(target) <= 0.405 then
        return false
    endif
    if not IsUnitEnemy(target, GetOwningPlayer(caster)) then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_STRUCTURE) then
        return false
    endif
    return true
endfunction

function WGL_StunChargeVictim takes unit caster, unit victim, boolean sealedCharge returns nothing
    local unit dummy
    local integer stunAbility
    if caster == null or victim == null then
        return
    endif
    if GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    set dummy = CreateUnit(GetOwningPlayer(caster), WGL_STUN_DUMMY_TYPE, GetUnitX(victim), GetUnitY(victim), 0.0)
    if dummy == null then
        return
    endif
    if sealedCharge then
        set stunAbility = WGL_SEALED_STUN_ABILITY
    else
        set stunAbility = WGL_CHARGE_STUN_ABILITY
    endif
    call ShowUnit(dummy, false)
    call UnitAddAbility(dummy, stunAbility)
    call SetUnitAbilityLevel(dummy, stunAbility, 1)
    call IssueImmediateOrder(dummy, "stomp")
    call UnitApplyTimedLife(dummy, 'BTLF', 0.50)
    set dummy = null
endfunction

function WGL_RemoveStackAbilities takes unit u returns nothing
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

function WGL_SyncInitialUnit takes nothing returns nothing
    local unit u = GetEnumUnit()
    call WGL_RemoveStackAbilities(u)
    call WGL_SyncUnit(u)
    set u = null
endfunction

function WGL_StackTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local integer unitId = LoadInteger(WGL_STACK_TIMER_HT, timerId, 0)
    local unit u = LoadUnitHandle(WGL_STACK_HT, unitId, 0)
    local real remaining
    if u == null or GetUnitTypeId(u) == 0 or GetWidgetLife(u) <= 0.405 then
        call WGL_RemoveStackAbilities(u)
        call FlushChildHashtable(WGL_STACK_TIMER_HT, timerId)
        call FlushChildHashtable(WGL_STACK_HT, unitId)
        call DestroyTimer(t)
    else
        set remaining = LoadReal(WGL_STACK_HT, unitId, 3) - 0.10
        if remaining <= 0.0 then
            call WGL_RemoveStackAbilities(u)
            call FlushChildHashtable(WGL_STACK_TIMER_HT, timerId)
            call FlushChildHashtable(WGL_STACK_HT, unitId)
            call DestroyTimer(t)
        else
            call SaveReal(WGL_STACK_HT, unitId, 3, remaining)
        endif
    endif
    set u = null
    set t = null
endfunction

function WGL_AddChargeStack takes unit u returns nothing
    local integer unitId = GetHandleId(u)
    local integer oldStacks = LoadInteger(WGL_STACK_HT, unitId, 2)
    local integer stacks = oldStacks + 1
    local timer t = LoadTimerHandle(WGL_STACK_HT, unitId, 1)
    if stacks > WGL_STACK_MAX then
        set stacks = WGL_STACK_MAX
    endif
    if GetUnitAbilityLevel(u, 'A117') == 0 then
        call UnitAddAbility(u, 'A117')
        call UnitMakeAbilityPermanent(u, true, 'A117')
    endif
    if GetUnitAbilityLevel(u, 'A118') == 0 then
        call UnitAddAbility(u, 'A118')
        call UnitMakeAbilityPermanent(u, true, 'A118')
    endif
    call BlzUnitHideAbility(u, 'A117', true)
    call BlzUnitHideAbility(u, 'A118', true)
    if GetUnitAbilityLevel(u, 'A117') != stacks then
        call SetUnitAbilityLevel(u, 'A117', stacks)
    endif
    if GetUnitAbilityLevel(u, 'A118') != 1 then
        call SetUnitAbilityLevel(u, 'A118', 1)
    endif
    call SaveUnitHandle(WGL_STACK_HT, unitId, 0, u)
    call SaveInteger(WGL_STACK_HT, unitId, 2, stacks)
    call SaveReal(WGL_STACK_HT, unitId, 3, WGL_STACK_DURATION)
    if t == null then
        set t = CreateTimer()
        call SaveTimerHandle(WGL_STACK_HT, unitId, 1, t)
        call SaveInteger(WGL_STACK_TIMER_HT, GetHandleId(t), 0, unitId)
        call TimerStart(t, 0.10, true, function WGL_StackTick)
    endif
    set t = null
endfunction

function WGL_IsTreeType takes integer typeId returns boolean
    return typeId == 'ATtr' or typeId == 'BTtw' or typeId == 'CTtr' or typeId == 'FTtw' or typeId == 'LTlt' or typeId == 'NTtw' or typeId == 'WTtw' or typeId == 'WTst' or typeId == 'YTct' or typeId == 'YTwt' or typeId == 'YTst' or typeId == 'YTft' or typeId == 'VTlt' or typeId == 'DTsh' or typeId == 'ZTtw' or typeId == 'ITtw' or typeId == 'ATtc' or typeId == 'OTtw' or typeId == 'KTtw' or typeId == 'JTct' or typeId == 'JTtw' or typeId == 'GTsh' or typeId == 'BTtc' or typeId == 'CTtc' or typeId == 'NTtc' or typeId == 'ZTtc' or typeId == 'ITtc' or typeId == 'Yts1' or typeId == 'Ytsc' or typeId == 'NTiw'
endfunction

function WGL_FadeTick takes nothing returns nothing
    local integer i = 0
    local boolean any = false
    local unit trailUnit
    loop
        exitwhen i >= 32
        set trailUnit = WGL_TRAIL_UNITS[i]
        if trailUnit != null then
            set WGL_TRAIL_ALPHA[i] = WGL_TRAIL_ALPHA[i] - 27
            if WGL_TRAIL_ALPHA[i] <= 0 then
                call RemoveUnit(trailUnit)
                set WGL_TRAIL_UNITS[i] = null
                set WGL_TRAIL_ALPHA[i] = 0
            else
                call SetUnitVertexColor(trailUnit, 255, 255, 255, WGL_TRAIL_ALPHA[i])
                set any = true
            endif
        endif
        set i = i + 1
    endloop
    if not any then
        call PauseTimer(WGL_FADE_TIMER)
        set WGL_FADE_RUNNING = false
    endif
    set trailUnit = null
endfunction

function WGL_CreateAfterimage takes unit u, real x, real y returns nothing
    local integer i = 0
    local unit trailUnit
    local integer dummyType = 0
    local integer dummyKey = 0
    local integer unitType
    local integer skinType
    local real facing
    local real spawnX
    local real spawnY
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set unitType = GetUnitTypeId(u)
    set skinType = BlzGetUnitSkin(u)
    if skinType != 0 then
        set dummyType = LoadInteger(WGL_DUMMY_HT, skinType, 0)
        if dummyType != 0 then
            set dummyKey = skinType
        endif
    endif
    if dummyType == 0 then
        set dummyType = LoadInteger(WGL_DUMMY_HT, unitType, 0)
        set dummyKey = unitType
    endif
    if dummyType == 0 then
        return
    endif
    loop
        exitwhen i >= 32 or WGL_TRAIL_UNITS[i] == null
        set i = i + 1
    endloop
    if i >= 32 then
        return
    endif
    set facing = GetUnitFacing(u) * bj_DEGTORAD
    set spawnX = x - Cos(facing) * WGL_TRAIL_BACK_DISTANCE
    set spawnY = y - Sin(facing) * WGL_TRAIL_BACK_DISTANCE
    set trailUnit = CreateUnit(GetOwningPlayer(u), dummyType, spawnX, spawnY, facing * bj_RADTODEG)
    if trailUnit == null then
        return
    endif
    call SetUnitInvulnerable(trailUnit, true)
    call SetUnitPathing(trailUnit, false)
    if LoadInteger(WGL_DUMMY_HT, dummyKey, 1) != 0 then
        call SetUnitAnimation(trailUnit, "walk alternate")
    else
        call SetUnitAnimation(trailUnit, "walk")
    endif
    call SetUnitVertexColor(trailUnit, 255, 255, 255, 180)
    set WGL_TRAIL_UNITS[i] = trailUnit
    set WGL_TRAIL_ALPHA[i] = 180
    if not WGL_FADE_RUNNING then
        set WGL_FADE_RUNNING = true
        call TimerStart(WGL_FADE_TIMER, 0.04, true, function WGL_FadeTick)
    endif
    set trailUnit = null
endfunction

function WGL_UsesAlternateAnimations takes unit u returns boolean
    local integer unitType
    local integer skinType
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    set unitType = GetUnitTypeId(u)
    set skinType = BlzGetUnitSkin(u)
    if skinType != 0 and HaveSavedInteger(WGL_DUMMY_HT, skinType, 1) then
        return LoadInteger(WGL_DUMMY_HT, skinType, 1) != 0
    endif
    if HaveSavedInteger(WGL_DUMMY_HT, unitType, 1) then
        return LoadInteger(WGL_DUMMY_HT, unitType, 1) != 0
    endif
    return false
endfunction

function WGL_EnumFilter takes nothing returns boolean
    return true
endfunction

function WGL_BreakTreeCallback takes nothing returns nothing
    local destructable d = GetEnumDestructable()
    local integer typeId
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
    set typeId = GetDestructableTypeId(d)
    if not WGL_IsTreeType(typeId) or IsDestructableInvulnerable(d) or GetDestructableLife(d) <= 0.405 then
        return
    endif
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set dx = WGL_SEG_X2 - WGL_SEG_X1
    set dy = WGL_SEG_Y2 - WGL_SEG_Y1
    set lengthSquared = dx * dx + dy * dy
    if lengthSquared <= 0.001 then
        set along = 0.0
    else
        set along = ((x - WGL_SEG_X1) * dx + (y - WGL_SEG_Y1) * dy) / lengthSquared
        if along < 0.0 then
            set along = 0.0
        elseif along > 1.0 then
            set along = 1.0
        endif
    endif
    set nearestX = WGL_SEG_X1 + dx * along
    set nearestY = WGL_SEG_Y1 + dy * along
    if SquareRoot((x - nearestX) * (x - nearestX) + (y - nearestY) * (y - nearestY)) <= WGL_TREE_CLEAR_RADIUS then
        call KillDestructable(d)
    endif
    set d = null
endfunction

function WGL_BreakTreesOnPath takes real x1, real y1, real x2, real y2 returns nothing
    local real minX
    local real maxX
    local real minY
    local real maxY
    local rect area
    local boolexpr condition
    set WGL_SEG_X1 = x1
    set WGL_SEG_Y1 = y1
    set WGL_SEG_X2 = x2
    set WGL_SEG_Y2 = y2
    set minX = RMinBJ(x1, x2) - WGL_TREE_CLEAR_RADIUS
    set maxX = RMaxBJ(x1, x2) + WGL_TREE_CLEAR_RADIUS
    set minY = RMinBJ(y1, y2) - WGL_TREE_CLEAR_RADIUS
    set maxY = RMaxBJ(y1, y2) + WGL_TREE_CLEAR_RADIUS
    set area = Rect(minX, minY, maxX, maxY)
    set condition = Filter(function WGL_EnumFilter)
    call EnumDestructablesInRect(area, condition, function WGL_BreakTreeCallback)
    call DestroyBoolExpr(condition)
    call RemoveRect(area)
    set condition = null
    set area = null
endfunction

function WGL_FinishCharge takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local integer unitId = LoadInteger(WGL_CHARGE_HT, timerId, 10)
    local integer abilityId = LoadInteger(WGL_CHARGE_HT, timerId, 12)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local real originalAcquireRange = LoadReal(WGL_CHARGE_HT, timerId, 8)
    local effect chargeEffect = LoadEffectHandle(WGL_CHARGE_HT, timerId, 9)
    local real cooldownRemaining
    local real cooldownDuration
    local boolean sealedCharge = LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0
    if unitId != 0 then
        if LoadTimerHandle(WGL_CASTER_HT, unitId, 0) == t then
            call FlushChildHashtable(WGL_CASTER_HT, unitId)
        endif
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        call PauseUnit(caster, false)
        call SetUnitPathing(caster, true)
        if originalAcquireRange <= 0.0 then
            set originalAcquireRange = GetUnitDefaultAcquireRange(caster)
        endif
        call SetUnitAcquireRange(caster, originalAcquireRange)
        if abilityId == 0 then
            set abilityId = 'A113'
        endif
        if sealedCharge then
            set cooldownDuration = WGL_SEALED_CHARGE_COOLDOWN
        else
            set cooldownDuration = WGL_CHARGE_COOLDOWN
        endif
        if GetUnitAbilityLevel(caster, abilityId) > 0 then
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(caster, abilityId)
            if cooldownRemaining < 1.0 then
                call BlzStartUnitAbilityCooldown(caster, abilityId, cooldownDuration)
            endif
        endif
    endif
    if hitGroup != null then
        call DestroyGroup(hitGroup)
    endif
    if chargeEffect != null then
        call DestroyEffect(chargeEffect)
    endif
    call FlushChildHashtable(WGL_CHARGE_HT, timerId)
    call DestroyTimer(t)
    set caster = null
    set hitGroup = null
    set chargeEffect = null
endfunction

function WGL_CancelChargeForUnit takes unit u returns nothing
    local timer t
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set t = LoadTimerHandle(WGL_CASTER_HT, GetHandleId(u), 0)
    if t != null then
        call WGL_FinishCharge(t)
    endif
    set t = null
endfunction

function WGL_TerrainModeName takes integer mode returns string
    if mode == WGL_TERRAIN_MODE_ROUTE then
        return "route"
    endif
    if mode == WGL_TERRAIN_MODE_THROUGH then
        return "through"
    endif
    return "stop"
endfunction

function WGL_RoutePointClear takes real x, real y returns boolean
    local real r = WGL_ROUTE_CLEARANCE
    if IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY) then
        return false
    endif
    if IsTerrainPathable(x + r, y, PATHING_TYPE_WALKABILITY) then
        return false
    endif
    if IsTerrainPathable(x - r, y, PATHING_TYPE_WALKABILITY) then
        return false
    endif
    if IsTerrainPathable(x, y + r, PATHING_TYPE_WALKABILITY) then
        return false
    endif
    if IsTerrainPathable(x, y - r, PATHING_TYPE_WALKABILITY) then
        return false
    endif
    return true
endfunction

function WGL_RouteAngleClear takes real x, real y, real angle, real step returns boolean
    return WGL_RoutePointClear(x + step * Cos(angle), y + step * Sin(angle))
endfunction

function WGL_FindRouteAngle takes real x, real y, real preferred, integer side, real step returns real
    local real candidate
    if WGL_RouteAngleClear(x, y, preferred, step) then
        return preferred
    endif
    if side > 0 then
        set candidate = preferred + WGL_ROUTE_TURN_45
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred + WGL_ROUTE_TURN_90
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred - WGL_ROUTE_TURN_45
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred - WGL_ROUTE_TURN_90
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
    elseif side < 0 then
        set candidate = preferred - WGL_ROUTE_TURN_45
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred - WGL_ROUTE_TURN_90
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred + WGL_ROUTE_TURN_45
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred + WGL_ROUTE_TURN_90
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
    else
        set candidate = preferred + WGL_ROUTE_TURN_45
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred - WGL_ROUTE_TURN_45
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred + WGL_ROUTE_TURN_90
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
        set candidate = preferred - WGL_ROUTE_TURN_90
        if WGL_RouteAngleClear(x, y, candidate, step) then
            return candidate
        endif
    endif
    return 999.0
endfunction

function WGL_RouteSide takes real preferred, real chosen returns integer
    local real delta = chosen - preferred
    if delta > 0.0001 then
        return 1
    endif
    if delta < -0.0001 then
        return -1
    endif
    return 0
endfunction

function WGL_GetTerrainMode takes unit u returns integer
    local integer playerId
    if u == null or GetUnitTypeId(u) == 0 then
        return WGL_TERRAIN_MODE_STOP
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        return WGL_TERRAIN_MODE_STOP
    endif
    return WGL_TERRAIN_MODES[playerId]
endfunction

function WGL_TrimCommandArgument takes string s returns string
    loop
        exitwhen s == ""
        exitwhen SubString(s, 0, 1) != " "
        set s = SubString(s, 1, StringLength(s))
    endloop
    return s
endfunction

function WGL_OnTerrainCommand takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local string s = GetEventPlayerChatString()
    local string arg = ""
    local integer playerId = GetPlayerId(p)
    local integer mode
    if StringLength(s) > 11 then
        set arg = WGL_TrimCommandArgument(SubString(s, 11, StringLength(s)))
    endif
    set arg = StringCase(arg, false)
    if arg == "" then
        call DisplayTextToPlayer(p, 0, 0, "蛋刀地形模式：" + WGL_TerrainModeName(WGL_TERRAIN_MODES[playerId]))
        return
    endif
    if arg == "stop" then
        set mode = WGL_TERRAIN_MODE_STOP
    elseif arg == "route" then
        set mode = WGL_TERRAIN_MODE_ROUTE
    elseif arg == "through" then
        set mode = WGL_TERRAIN_MODE_THROUGH
    else
        call DisplayTextToPlayer(p, 0, 0, "用法：wgl terrain [stop|route|through]")
        return
    endif
    if playerId >= 0 and playerId < WGL_MAX_PLAYERS then
        set WGL_TERRAIN_MODES[playerId] = mode
        call DisplayTextToPlayer(p, 0, 0, "蛋刀地形模式已切换为：" + WGL_TerrainModeName(mode))
    endif
endfunction

function WGL_InitTerrainModes takes nothing returns nothing
    local integer i = 0
    loop
        exitwhen i >= WGL_MAX_PLAYERS
        set WGL_TERRAIN_MODES[i] = WGL_TERRAIN_MODE_STOP
        set i = i + 1
    endloop
endfunction

function WGL_RegisterTerrainCommands takes nothing returns nothing
    local trigger t = CreateTrigger()
    local integer i = 0
    loop
        exitwhen i >= WGL_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wgl terrain", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function WGL_OnTerrainCommand)
    set WGL_COMMAND_TRIGGER = t
    set t = null
endfunction

function WGL_ChargeTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local group candidates
    local unit victim
    local integer step = LoadInteger(WGL_CHARGE_HT, timerId, 2)
    local real startX = LoadReal(WGL_CHARGE_HT, timerId, 3)
    local real startY = LoadReal(WGL_CHARGE_HT, timerId, 4)
    local real angle = LoadReal(WGL_CHARGE_HT, timerId, 5)
    local real damage = LoadReal(WGL_CHARGE_HT, timerId, 6)
    local real chargeDistance = LoadReal(WGL_CHARGE_HT, timerId, 7)
    local real previousX
    local real previousY
    local real traveled
    local real x
    local real y
    local boolean sealedCharge = LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0
    local integer terrainMode = LoadInteger(WGL_CHARGE_HT, timerId, 13)
    local integer routeSide
    local real targetX
    local real targetY
    local real preferredAngle
    local real chosenAngle
    local real remaining
    local real moveStep
    local real distanceToTarget
    local boolean routeFinished = false
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if sealedCharge and not WGL_HasSealedWarglaive(caster) then
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if not sealedCharge and not WGL_HasFullWarglaive(caster) then
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if not IsUnitPaused(caster) or IsUnitType(caster, UNIT_TYPE_STUNNED) then
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    set step = step + 1
    set traveled = I2R(step) * WGL_CHARGE_STEP
    if traveled > chargeDistance then
        set traveled = chargeDistance
    endif
    set previousX = GetUnitX(caster)
    set previousY = GetUnitY(caster)
    if terrainMode == WGL_TERRAIN_MODE_ROUTE then
        set routeSide = LoadInteger(WGL_CHARGE_HT, timerId, 15)
        set targetX = startX + chargeDistance * Cos(angle)
        set targetY = startY + chargeDistance * Sin(angle)
        set distanceToTarget = SquareRoot((targetX - previousX) * (targetX - previousX) + (targetY - previousY) * (targetY - previousY))
        if distanceToTarget <= 0.5 then
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set remaining = chargeDistance - I2R(step - 1) * WGL_CHARGE_STEP
        if remaining <= 0.0 then
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set moveStep = RMinBJ(WGL_CHARGE_STEP, RMinBJ(remaining, distanceToTarget))
        if moveStep <= 0.001 then
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        if distanceToTarget <= moveStep + 0.001 then
            set routeFinished = true
        endif
        set preferredAngle = Atan2(targetY - previousY, targetX - previousX)
        set chosenAngle = WGL_FindRouteAngle(previousX, previousY, preferredAngle, routeSide, moveStep)
        if chosenAngle > 900.0 then
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set routeSide = WGL_RouteSide(preferredAngle, chosenAngle)
        set x = previousX + moveStep * Cos(chosenAngle)
        set y = previousY + moveStep * Sin(chosenAngle)
        call WGL_BreakTreesOnPath(previousX, previousY, x, y)
        if IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY) then
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        call SaveInteger(WGL_CHARGE_HT, timerId, 15, routeSide)
    else
        set x = startX + traveled * Cos(angle)
        set y = startY + traveled * Sin(angle)
        call WGL_BreakTreesOnPath(previousX, previousY, x, y)
        if terrainMode != WGL_TERRAIN_MODE_THROUGH and IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY) then
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
    endif
    call SetUnitX(caster, x)
    call SetUnitY(caster, y)
    call WGL_CreateAfterimage(caster, x, y)
    set candidates = CreateGroup()
    call GroupEnumUnitsInRange(candidates, x, y, WGL_CHARGE_RADIUS, null)
    loop
        set victim = FirstOfGroup(candidates)
        exitwhen victim == null
        call GroupRemoveUnit(candidates, victim)
        if not IsUnitInGroup(victim, hitGroup) and WGL_IsChargeTarget(caster, victim) then
            call GroupAddUnit(hitGroup, victim)
            if not sealedCharge then
                call WGL_AddChargeStack(caster)
            endif
            call UnitDamageTarget(caster, victim, damage, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
            call WGL_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
            call WGL_StunChargeVictim(caster, victim, sealedCharge)
        endif
    endloop
    call DestroyGroup(candidates)
    call SaveInteger(WGL_CHARGE_HT, timerId, 2, step)
    if traveled >= chargeDistance or routeFinished then
        call WGL_FinishCharge(t)
    endif
    set candidates = null
    set victim = null
    set caster = null
    set hitGroup = null
    set t = null
endfunction

function WGL_BeginChargeMove takes unit caster, integer timerId returns nothing
    local sound rushSound
    local effect chargeEffect
    call SetUnitPathing(caster, false)
    set chargeEffect = AddSpecialEffectTarget("Abilities\\Spells\\Human\\ValiantCharge\\ValiantCharge.mdl", caster, "origin")
    call SaveEffectHandle(WGL_CHARGE_HT, timerId, 9, chargeEffect)
    set chargeEffect = null
    set rushSound = CreateSound("Abilities\\Spells\\Orc\\MirrorImage\\MirrorImage.ogg", false, true, true, 10, 10, "")
    call AttachSoundToUnit(rushSound, caster)
    call SetSoundVolume(rushSound, 90)
    call StartSound(rushSound)
    call KillSoundWhenDone(rushSound)
    call WGL_CreateAfterimage(caster, GetUnitX(caster), GetUnitY(caster))
    set rushSound = null
endfunction

function WGL_BeginChargeTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local boolean sealedCharge = LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 or not IsUnitPaused(caster) or IsUnitType(caster, UNIT_TYPE_STUNNED) then
        call WGL_FinishCharge(t)
        set caster = null
        set t = null
        return
    endif
    if sealedCharge and not WGL_HasSealedWarglaive(caster) then
        call WGL_FinishCharge(t)
        set caster = null
        set t = null
        return
    endif
    if not sealedCharge and not WGL_HasFullWarglaive(caster) then
        call WGL_FinishCharge(t)
        set caster = null
        set t = null
        return
    endif
    call WGL_BeginChargeMove(caster, timerId)
    call TimerStart(t, WGL_CHARGE_INTERVAL, true, function WGL_ChargeTick)
    set caster = null
    set t = null
endfunction

function WGL_OnChargePoint takes unit caster, real targetX, real targetY, boolean sealedCharge returns nothing
    local integer unitId
    local integer timerId
    local integer stepCount
    local integer abilityId
    local timer previous
    local timer t
    local group hitGroup
    local real startX
    local real startY
    local real dx
    local real dy
    local real angle
    local real chargeDistance
    local real chargeDamage
    local real cooldownDuration
    local real movementDuration
    local real leadIn
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        return
    endif
    if sealedCharge and not WGL_HasSealedWarglaive(caster) then
        return
    endif
    if not sealedCharge and not WGL_HasFullWarglaive(caster) then
        return
    endif
    set unitId = GetHandleId(caster)
    set previous = LoadTimerHandle(WGL_CASTER_HT, unitId, 0)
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
    if sealedCharge then
        set abilityId = WGL_SEALED_CHARGE_ABILITY
        set chargeDamage = I2R(GetHeroAgi(caster, true)) * WGL_SEALED_CHARGE_DAMAGE_MULT
        set chargeDistance = RMinBJ(WGL_SEALED_CHARGE_MAX_DISTANCE, WGL_SEALED_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * WGL_SEALED_CHARGE_AGI_MULT)
        set cooldownDuration = WGL_SEALED_CHARGE_COOLDOWN
    else
        set abilityId = 'A113'
        set chargeDamage = I2R(GetHeroAgi(caster, true)) * 3.0
        set chargeDistance = RMinBJ(WGL_CHARGE_MAX_DISTANCE, RMaxBJ(WGL_CHARGE_MIN_DISTANCE, WGL_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * WGL_CHARGE_AGI_MULT))
        set cooldownDuration = WGL_CHARGE_COOLDOWN
    endif
    set t = CreateTimer()
    set timerId = GetHandleId(t)
    set hitGroup = CreateGroup()
    call SaveUnitHandle(WGL_CHARGE_HT, timerId, 0, caster)
    call SaveGroupHandle(WGL_CHARGE_HT, timerId, 1, hitGroup)
    call SaveInteger(WGL_CHARGE_HT, timerId, 2, 0)
    call SaveReal(WGL_CHARGE_HT, timerId, 3, startX)
    call SaveReal(WGL_CHARGE_HT, timerId, 4, startY)
    call SaveReal(WGL_CHARGE_HT, timerId, 5, angle)
    call SaveReal(WGL_CHARGE_HT, timerId, 6, chargeDamage)
    set stepCount = R2I(chargeDistance / WGL_CHARGE_STEP + 0.999)
    set movementDuration = I2R(stepCount) * WGL_CHARGE_INTERVAL
    set leadIn = RMaxBJ(0.0, WGL_CHARGE_CAST_WINDOW - movementDuration)
    call SaveReal(WGL_CHARGE_HT, timerId, 7, chargeDistance)
    call SaveReal(WGL_CHARGE_HT, timerId, 8, GetUnitAcquireRange(caster))
    call SaveTimerHandle(WGL_CASTER_HT, unitId, 0, t)
    call SaveInteger(WGL_CHARGE_HT, timerId, 10, unitId)
    if sealedCharge then
        call SaveInteger(WGL_CHARGE_HT, timerId, 11, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 11, 0)
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 12, abilityId)
    call SaveInteger(WGL_CHARGE_HT, timerId, 13, WGL_GetTerrainMode(caster))
    call SaveInteger(WGL_CHARGE_HT, timerId, 15, 0)
    call SetUnitPathing(caster, false)
    call SetUnitFacingTimed(caster, angle * bj_RADTODEG, 0.0)
    if WGL_ITEM_ACTIVE then
        if WGL_UsesAlternateAnimations(caster) then
            call SetUnitAnimation(caster, "spell alternate")
            call QueueUnitAnimation(caster, "stand alternate")
        else
            call SetUnitAnimation(caster, "spell")
            call QueueUnitAnimation(caster, "stand")
        endif
    endif
    call PauseUnit(caster, true)
    call BlzStartUnitAbilityCooldown(caster, abilityId, cooldownDuration)
    call SetUnitAcquireRange(caster, 0.0)
    if leadIn > 0.0 then
        call TimerStart(t, leadIn, false, function WGL_BeginChargeTick)
    else
        call WGL_BeginChargeMove(caster, timerId)
        call TimerStart(t, WGL_CHARGE_INTERVAL, true, function WGL_ChargeTick)
    endif
    set previous = null
    set t = null
    set hitGroup = null
endfunction

function WGL_OnCharge takes nothing returns nothing
    local unit caster
    local real targetX
    local real targetY
    local integer abilityId = GetSpellAbilityId()
    local boolean sealedCharge
    if abilityId != 'A113' and abilityId != WGL_SEALED_CHARGE_ABILITY then
        return
    endif
    set sealedCharge = abilityId == WGL_SEALED_CHARGE_ABILITY
    set caster = GetTriggerUnit()
    set targetX = GetSpellTargetX()
    set targetY = GetSpellTargetY()
    call WGL_OnChargePoint(caster, targetX, targetY, sealedCharge)
    set caster = null
endfunction

function WGL_OnItemEvent takes nothing returns nothing
    local unit u
    local item it
    local integer unitId
    local real cooldownRemaining
    set u = GetTriggerUnit()
    set it = GetManipulatedItem()
    if u == null or GetUnitTypeId(u) == 0 then
        set it = null
        set u = null
        return
    endif
    if GetTriggerEventId() == EVENT_PLAYER_UNIT_DROP_ITEM and it != null and GetItemTypeId(it) == 'I108' then
        call WGL_CancelChargeForUnit(u)
        if not WGL_ITEM_ACTIVE and GetUnitAbilityLevel(u, WGL_SEALED_CHARGE_ABILITY) > 0 then
            set unitId = GetHandleId(u)
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(u, WGL_SEALED_CHARGE_ABILITY)
            if cooldownRemaining > 0.0 then
                call SaveReal(WGL_COOLDOWN_HT, unitId, 1, TimerGetElapsed(WGL_COOLDOWN_CLOCK) + cooldownRemaining)
            else
                call RemoveSavedReal(WGL_COOLDOWN_HT, unitId, 1)
            endif
            call UnitMakeAbilityPermanent(u, false, WGL_SEALED_CHARGE_ABILITY)
            call UnitRemoveAbility(u, WGL_SEALED_CHARGE_ABILITY)
        endif
        call WGL_ScheduleSync(u)
        set it = null
        set u = null
        return
    endif
    if not WGL_ITEM_ACTIVE and GetTriggerEventId() == EVENT_PLAYER_UNIT_DROP_ITEM and it != null and GetItemTypeId(it) == 'I106' then
        if GetUnitAbilityLevel(u, 'A113') > 0 then
            set unitId = GetHandleId(u)
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(u, 'A113')
            if cooldownRemaining > 0.0 then
                call SaveReal(WGL_COOLDOWN_HT, unitId, 0, TimerGetElapsed(WGL_COOLDOWN_CLOCK) + cooldownRemaining)
            else
                call FlushChildHashtable(WGL_COOLDOWN_HT, unitId)
            endif
            call UnitRemoveAbility(u, 'A113')
        endif
        set it = null
        set u = null
        return
    endif
    call WGL_SyncUnit(u)
    call WGL_ScheduleSync(u)
    set it = null
    set u = null
endfunction

function WGL_OnHeroLevel takes nothing returns nothing
    local unit u = GetLevelingUnit()
    if u != null and GetUnitTypeId(u) != 0 then
        call WGL_SyncUnit(u)
        call WGL_ScheduleSync(u)
    endif
    set u = null
endfunction

function WGL_OnJudgmentSpell takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local unit target = GetSpellTargetUnit()
    local integer spellId = GetSpellAbilityId()
    local integer targetCount = 0
    local integer priorCount = 0
    local boolean hasWarglaive = false
    local boolean sealedWave = false
    local real targetX = GetSpellTargetX()
    local real targetY = GetSpellTargetY()
    local real priorAt = 0.0
    local real now = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    if spellId != 'A114' and spellId != 'A186' and spellId != 'AHTs' then
        set target = null
        set u = null
        return
    endif
    if u != null and WGL_HasWarglaive(u) then
        set hasWarglaive = true
    endif
    if u != null and WGL_HasSealedWarglaive(u) and not WGL_HasFullWarglaive(u) then
        set sealedWave = true
    endif
    if target != null and GetUnitTypeId(target) != 0 then
        set targetX = GetUnitX(target)
        set targetY = GetUnitY(target)
    endif
    if hasWarglaive and GetTriggerEventId() == EVENT_PLAYER_UNIT_SPELL_CAST then
        set targetCount = WGL_RegisterJudgmentTargets(u, target, targetX, targetY, sealedWave)
        call SaveInteger(WGL_CAST_REGISTER_HT, GetHandleId(u), 0, targetCount)
        call SaveReal(WGL_CAST_REGISTER_HT, GetHandleId(u), 1, now)
    endif
    if hasWarglaive and GetTriggerEventId() == EVENT_PLAYER_UNIT_SPELL_EFFECT then
        set priorCount = LoadInteger(WGL_CAST_REGISTER_HT, GetHandleId(u), 0)
        set priorAt = LoadReal(WGL_CAST_REGISTER_HT, GetHandleId(u), 1)
        if priorCount <= 0 or now - priorAt > 0.25 then
            set targetCount = WGL_RegisterJudgmentTargets(u, target, targetX, targetY, sealedWave)
        else
            set targetCount = priorCount
        endif
        call FlushChildHashtable(WGL_CAST_REGISTER_HT, GetHandleId(u))
    endif
    set target = null
    set u = null
endfunction

function WGL_InitDummyTable takes nothing returns nothing
endfunction

function WGL_Init takes nothing returns nothing
    local group initial
    local trigger itemTrigger
    if WGL_INITED then
        return
    endif
    set WGL_INITED = true
    set WGL_FX_HT = InitHashtable()
    set WGL_CHARGE_HT = InitHashtable()
    set WGL_CASTER_HT = InitHashtable()
    set WGL_DUMMY_HT = InitHashtable()
    set WGL_STACK_HT = InitHashtable()
    set WGL_STACK_TIMER_HT = InitHashtable()
    set WGL_COOLDOWN_HT = InitHashtable()
    set WGL_GROWTH_HT = InitHashtable()
    set WGL_DEFERRED_HT = InitHashtable()
    set WGL_JUDGMENT_HT = InitHashtable()
    set WGL_JUDGMENT_CAST_HT = InitHashtable()
    set WGL_CAST_REGISTER_HT = InitHashtable()
    set WGL_COOLDOWN_CLOCK = CreateTimer()
    call TimerStart(WGL_COOLDOWN_CLOCK, 8640000.0, false, function WGL_CooldownClockTick)
    set WGL_FADE_TIMER = CreateTimer()
    call WGL_InitDummyTable()
    call WGL_InitTerrainModes()
    call WGL_RegisterTerrainCommands()
    set itemTrigger = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(itemTrigger, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerAddAction(itemTrigger, function WGL_OnItemEvent)
    set itemTrigger = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(itemTrigger, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(itemTrigger, function WGL_OnItemEvent)
    set WGL_CAST_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(WGL_CAST_TRIGGER, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(WGL_CAST_TRIGGER, function WGL_OnCharge)
    set WGL_GROWTH_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(WGL_GROWTH_TRIGGER, EVENT_PLAYER_UNIT_DAMAGED)
    call TriggerAddAction(WGL_GROWTH_TRIGGER, function WGL_OnGrowthAttack)
    set WGL_LEVEL_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(WGL_LEVEL_TRIGGER, EVENT_PLAYER_HERO_LEVEL)
    call TriggerAddAction(WGL_LEVEL_TRIGGER, function WGL_OnHeroLevel)
    set WGL_JUDGMENT_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(WGL_JUDGMENT_TRIGGER, EVENT_PLAYER_UNIT_SPELL_CAST)
    call TriggerRegisterAnyUnitEventBJ(WGL_JUDGMENT_TRIGGER, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(WGL_JUDGMENT_TRIGGER, function WGL_OnJudgmentSpell)
    set initial = CreateGroup()
    call GroupEnumUnitsInRect(initial, bj_mapInitialPlayableArea, null)
    call ForGroup(initial, function WGL_SyncInitialUnit)
    call DestroyGroup(initial)
    set initial = null
    set itemTrigger = null
endfunction
