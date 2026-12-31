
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
    if WGL_ITEM_ACTIVE and WGL_USE_EQUIPMENT_SLOTS then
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

function WGL_HasAgilityTalent takes unit u returns boolean
    return u != null and GetUnitAbilityLevel(u, 'T618') > 0
endfunction

function WGL_AgilityNode takes unit u, integer abilityId returns boolean
    return WGL_HasAgilityTalent(u) and GetUnitAbilityLevel(u, abilityId) > 0
endfunction

function WGL_GetChargeCooldown takes unit caster, integer abilityId, boolean sealedCharge returns real
    local real cooldown
    if sealedCharge or abilityId == WGL_SEALED_CHARGE_ABILITY then
        set cooldown = WGL_SEALED_CHARGE_COOLDOWN
    elseif WGL_HasAgilityTalent(caster) and not WGL_HasFullWarglaive(caster) then
        set cooldown = 20.0
    else
        set cooldown = WGL_CHARGE_COOLDOWN
    endif
    if WGL_AgilityNode(caster, 'T600') then
        set cooldown = cooldown - 4.0
    endif
    if WGL_AgilityNode(caster, 'T605') then
        set cooldown = cooldown * 0.85
    endif
    if cooldown < 8.0 then
        set cooldown = 8.0
    endif
    return cooldown
endfunction

function WGL_ExpireAgilityFinish takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit u = LoadUnitHandle(WGL_AGILITY_BUFF_HT, timerId, 0)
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
        call RemoveSavedHandle(WGL_AGILITY_BUFF_HT, unitId, 1)
    endif
    call FlushChildHashtable(WGL_AGILITY_BUFF_HT, timerId)
    call DestroyTimer(t)
    set u = null
    set t = null
endfunction

function WGL_ApplyAgilityFinish takes unit u returns nothing
    local integer unitId
    local timer t
    if u == null or GetUnitTypeId(u) == 0 or WGL_AGILITY_BUFF_HT == null then
        return
    endif
    if not WGL_AgilityNode(u, 'T615') then
        return
    endif
    set unitId = GetHandleId(u)
    if GetUnitAbilityLevel(u, 'T619') == 0 then
        call UnitAddAbility(u, 'T619')
        call UnitMakeAbilityPermanent(u, true, 'T619')
    endif
    call BlzUnitHideAbility(u, 'T619', true)
    if GetUnitAbilityLevel(u, 'T625') == 0 then
        call UnitAddAbility(u, 'T625')
        call UnitMakeAbilityPermanent(u, true, 'T625')
    endif
    call BlzUnitHideAbility(u, 'T625', true)
    set t = LoadTimerHandle(WGL_AGILITY_BUFF_HT, unitId, 1)
    if t == null then
        set t = CreateTimer()
        call SaveTimerHandle(WGL_AGILITY_BUFF_HT, unitId, 1, t)
        call SaveUnitHandle(WGL_AGILITY_BUFF_HT, GetHandleId(t), 0, u)
    endif
    call TimerStart(t, 3.0, false, function WGL_ExpireAgilityFinish)
    set t = null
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
    set unitId = GetHandleId(u)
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
        if WGL_HasAgilityTalent(u) and not hasFull then
            if GetUnitAbilityLevel(u, 'A113') == 0 then
                call UnitAddAbility(u, 'A113')
                call UnitMakeAbilityPermanent(u, true, 'A113')
                call SaveBoolean(WGL_SKILL_GRANT_HT, unitId, 0, true)
                set cooldownExpires = LoadReal(WGL_COOLDOWN_HT, unitId, 0)
                set cooldownRemaining = cooldownExpires - TimerGetElapsed(WGL_COOLDOWN_CLOCK)
                if cooldownRemaining > 0.0 then
                    call BlzStartUnitAbilityCooldown(u, 'A113', cooldownRemaining)
                endif
                call FlushChildHashtable(WGL_COOLDOWN_HT, unitId)
            endif
        elseif GetUnitAbilityLevel(u, 'A113') > 0 and LoadBoolean(WGL_SKILL_GRANT_HT, unitId, 0) then
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(u, 'A113')
            if cooldownRemaining > 0.0 then
                call SaveReal(WGL_COOLDOWN_HT, unitId, 0, TimerGetElapsed(WGL_COOLDOWN_CLOCK) + cooldownRemaining)
            else
                call FlushChildHashtable(WGL_COOLDOWN_HT, unitId)
            endif
            call UnitRemoveAbility(u, 'A113')
            call RemoveSavedBoolean(WGL_SKILL_GRANT_HT, unitId, 0)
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
    else
        call FlushChildHashtable(WGL_JUDGMENT_HT, GetHandleId(u))
        if GetUnitAbilityLevel(u, 'A114') > 0 then
            call UnitMakeAbilityPermanent(u, false, 'A114')
            call UnitRemoveAbility(u, 'A114')
        endif
    endif
    if hasFull or WGL_HasAgilityTalent(u) then
        if GetUnitAbilityLevel(u, 'A113') == 0 then
            call UnitAddAbility(u, 'A113')
            call UnitMakeAbilityPermanent(u, true, 'A113')
            call SaveBoolean(WGL_SKILL_GRANT_HT, unitId, 0, true)
            set cooldownExpires = LoadReal(WGL_COOLDOWN_HT, unitId, 0)
            set cooldownRemaining = cooldownExpires - TimerGetElapsed(WGL_COOLDOWN_CLOCK)
            if cooldownRemaining > 0.0 then
                call BlzStartUnitAbilityCooldown(u, 'A113', cooldownRemaining)
            endif
            call FlushChildHashtable(WGL_COOLDOWN_HT, unitId)
        endif
    else
        if GetUnitAbilityLevel(u, 'A113') > 0 and LoadBoolean(WGL_SKILL_GRANT_HT, unitId, 0) then
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(u, 'A113')
            if cooldownRemaining > 0.0 then
                call SaveReal(WGL_COOLDOWN_HT, unitId, 0, TimerGetElapsed(WGL_COOLDOWN_CLOCK) + cooldownRemaining)
            else
                call FlushChildHashtable(WGL_COOLDOWN_HT, unitId)
            endif
            call UnitRemoveAbility(u, 'A113')
            call RemoveSavedBoolean(WGL_SKILL_GRANT_HT, unitId, 0)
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

function WGL_EndFailedChargeCooldown takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_DEFERRED_HT, timerId, 0)
    local integer abilityId = LoadInteger(WGL_DEFERRED_HT, timerId, 1)
    if caster != null and GetUnitTypeId(caster) != 0 and abilityId != 0 then
        call BlzEndUnitAbilityCooldown(caster, abilityId)
    endif
    call FlushChildHashtable(WGL_DEFERRED_HT, timerId)
    call DestroyTimer(t)
    set caster = null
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
    if not IsUnitEnemy(target, GetOwningPlayer(caster)) and GetPlayerId(GetOwningPlayer(target)) != PLAYER_NEUTRAL_PASSIVE then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_STRUCTURE) then
        return false
    endif
    return true
endfunction

function WGL_IsHuntingTarget takes unit caster, unit target returns boolean
    if not WGL_IsChargeTarget(caster, target) then
        return false
    endif
    if GetPlayerId(GetOwningPlayer(target)) == PLAYER_NEUTRAL_PASSIVE then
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
    elseif WGL_HasAgilityTalent(caster) then
        if WGL_HasFullWarglaive(caster) then
            if WGL_AgilityNode(caster, 'T606') then
                set stunAbility = 'T629'
            else
                set stunAbility = WGL_CHARGE_STUN_ABILITY
            endif
        elseif WGL_AgilityNode(caster, 'T606') then
            set stunAbility = 'T628'
        else
            set stunAbility = 'T627'
        endif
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

function WGL_HuntingStunAbility takes unit caster returns integer
    if WGL_HasFullWarglaive(caster) then
        if WGL_AgilityNode(caster, 'T606') then
            return 'T637'
        endif
        return 'T636'
    endif
    if WGL_AgilityNode(caster, 'T606') then
        return 'T635'
    endif
    return 'T634'
endfunction

function WGL_HuntingRequiredPursuits takes unit caster returns integer
    if WGL_AgilityNode(caster, 'T616') then
        return 3
    endif
    return 1
endfunction

function WGL_RefreshHuntingStun takes unit caster, unit victim returns nothing
    local unit dummy
    local integer abilityId
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    if victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    set dummy = CreateUnit(GetOwningPlayer(caster), WGL_STUN_DUMMY_TYPE, GetUnitX(victim), GetUnitY(victim), 0.0)
    if dummy == null then
        return
    endif
    set abilityId = WGL_HuntingStunAbility(caster)
    call ShowUnit(dummy, false)
    call UnitAddAbility(dummy, abilityId)
    call SetUnitAbilityLevel(dummy, abilityId, 1)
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

function WGL_IsTreeDestructable takes destructable d returns boolean
    if d == null or GetDestructableTypeId(d) == 0 then
        return false
    endif
    if not WGL_IsTreeType(GetDestructableTypeId(d)) then
        return false
    endif
    return GetDestructableLife(d) > 0.405
endfunction

function WGL_PathFloor takes real value returns integer
    local integer result = R2I(value)
    if I2R(result) > value then
        set result = result - 1
    endif
    return result
endfunction

function WGL_IsBlockingStructure takes unit structure returns boolean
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

function WGL_StructureFilter takes nothing returns boolean
    return WGL_IsBlockingStructure(GetFilterUnit())
endfunction

function WGL_BuildingFootprintBlocked takes integer pattern, integer column, integer row returns boolean
    local integer rowIndex
    if pattern <= 0 or pattern > WGL_BUILDING_FOOTPRINT_PATTERN_COUNT then
        return false
    endif
    if column < 0 or column >= WGL_BUILDING_FOOTPRINT_WIDTH[pattern] then
        return false
    endif
    if row < 0 or row >= WGL_BUILDING_FOOTPRINT_HEIGHT[pattern] then
        return false
    endif
    set rowIndex = pattern * WGL_BUILDING_FOOTPRINT_MAX_HEIGHT + row
    return ModuloInteger(WGL_BUILDING_FOOTPRINT_ROWS[rowIndex] / WGL_BUILDING_BIT_VALUES[column], 2) != 0
endfunction

function WGL_MarkBuildingGridCell takes integer gridX, integer gridY returns nothing
    local integer index
    if not WGL_BUILDING_BLOCK_ACTIVE then
        return
    endif
    if gridX < WGL_BUILDING_GRID_MIN_X or gridX >= WGL_BUILDING_GRID_MIN_X + WGL_BUILDING_GRID_WIDTH then
        return
    endif
    if gridY < WGL_BUILDING_GRID_MIN_Y or gridY >= WGL_BUILDING_GRID_MIN_Y + WGL_BUILDING_GRID_HEIGHT then
        return
    endif
    set index = (gridY - WGL_BUILDING_GRID_MIN_Y) * WGL_BUILDING_GRID_WIDTH + (gridX - WGL_BUILDING_GRID_MIN_X)
    set WGL_BUILDING_BLOCK_GRID[index] = WGL_BUILDING_GRID_STAMP
endfunction

function WGL_MarkBuildingFootprint takes unit structure, integer pattern returns nothing
    local real centerX = GetUnitX(structure)
    local real centerY = GetUnitY(structure)
    local real cellSize = I2R(WGL_PATH_CELL_SIZE)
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
    if pattern > 0 and pattern <= WGL_BUILDING_FOOTPRINT_PATTERN_COUNT then
        set width = WGL_BUILDING_FOOTPRINT_WIDTH[pattern]
        set height = WGL_BUILDING_FOOTPRINT_HEIGHT[pattern]
    else
        set fallbackSize = R2I((BlzGetUnitCollisionSize(structure) * 2.0 / cellSize) + 0.999)
        if fallbackSize < 2 then
            set fallbackSize = 2
        endif
        if fallbackSize > WGL_BUILDING_FOOTPRINT_MAX_HEIGHT then
            set fallbackSize = WGL_BUILDING_FOOTPRINT_MAX_HEIGHT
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
    set minGridX = WGL_PathFloor((centerX - extentX) / cellSize) - 1
    set maxGridX = WGL_PathFloor((centerX + extentX) / cellSize) + 1
    set minGridY = WGL_PathFloor((centerY - extentY) / cellSize) - 1
    set maxGridY = WGL_PathFloor((centerY + extentY) / cellSize) + 1
    set gridY = minGridY
    loop
        exitwhen gridY > maxGridY
        set gridX = minGridX
        loop
            exitwhen gridX > maxGridX
            set worldX = I2R(gridX * WGL_PATH_CELL_SIZE) + cellSize * 0.5
            set worldY = I2R(gridY * WGL_PATH_CELL_SIZE) + cellSize * 0.5
            set relativeX = worldX - centerX
            set relativeY = worldY - centerY
            set localX = relativeX * cosFacing + relativeY * sinFacing
            set localY = -relativeX * sinFacing + relativeY * cosFacing
            set column = WGL_PathFloor((localX + halfWidth) / cellSize)
            set row = WGL_PathFloor((halfHeight - localY) / cellSize)
            if column >= 0 and column < width and row >= 0 and row < height then
                if pattern == 0 or WGL_BuildingFootprintBlocked(pattern, column, row) then
                    call WGL_MarkBuildingGridCell(gridX, gridY)
                endif
            endif
            set gridX = gridX + 1
        endloop
        set gridY = gridY + 1
    endloop
endfunction

function WGL_BuildingBlockCallback takes nothing returns nothing
    local unit structure = GetEnumUnit()
    local integer pattern = LoadInteger(WGL_BUILDING_FOOTPRINT_HT, GetUnitTypeId(structure), 0)
    call WGL_MarkBuildingFootprint(structure, pattern)
    set structure = null
endfunction

function WGL_LoadBuildingBlocks takes real startX, real startY, real travelRadius returns nothing
    local real searchRadius
    local real minWorldX
    local real maxWorldX
    local real minWorldY
    local real maxWorldY
    local integer cellCount
    local group structures
    local boolexpr condition
    local rect area
    set WGL_BUILDING_BLOCK_ACTIVE = false
    set WGL_BUILDING_GRID_WIDTH = 0
    set WGL_BUILDING_GRID_HEIGHT = 0
    if travelRadius <= 0.5 or WGL_BUILDING_FOOTPRINT_HT == null then
        return
    endif
    set searchRadius = travelRadius + WGL_BUILDING_SCAN_RADIUS
    set minWorldX = startX - searchRadius
    set maxWorldX = startX + searchRadius
    set minWorldY = startY - searchRadius
    set maxWorldY = startY + searchRadius
    set WGL_BUILDING_GRID_MIN_X = WGL_PathFloor(minWorldX / I2R(WGL_PATH_CELL_SIZE))
    set WGL_BUILDING_GRID_MIN_Y = WGL_PathFloor(minWorldY / I2R(WGL_PATH_CELL_SIZE))
    set WGL_BUILDING_GRID_WIDTH = WGL_PathFloor(maxWorldX / I2R(WGL_PATH_CELL_SIZE)) - WGL_BUILDING_GRID_MIN_X + 1
    set WGL_BUILDING_GRID_HEIGHT = WGL_PathFloor(maxWorldY / I2R(WGL_PATH_CELL_SIZE)) - WGL_BUILDING_GRID_MIN_Y + 1
    set cellCount = WGL_BUILDING_GRID_WIDTH * WGL_BUILDING_GRID_HEIGHT
    if cellCount <= 0 or cellCount > WGL_BUILDING_GRID_MAX_CELLS then
        set WGL_BUILDING_GRID_WIDTH = 0
        set WGL_BUILDING_GRID_HEIGHT = 0
        return
    endif
    set WGL_BUILDING_GRID_STAMP = WGL_BUILDING_GRID_STAMP + 1
    if WGL_BUILDING_GRID_STAMP <= 0 then
        set WGL_BUILDING_GRID_STAMP = 1
    endif
    set WGL_BUILDING_BLOCK_ACTIVE = true
    set structures = CreateGroup()
    set condition = Filter(function WGL_StructureFilter)
    set area = Rect(minWorldX, minWorldY, maxWorldX, maxWorldY)
    call GroupEnumUnitsInRect(structures, area, condition)
    call ForGroup(structures, function WGL_BuildingBlockCallback)
    call DestroyBoolExpr(condition)
    call RemoveRect(area)
    call DestroyGroup(structures)
    set structures = null
    set condition = null
    set area = null
endfunction

function WGL_BuildingCellBlocked takes integer gridX, integer gridY returns boolean
    local integer index
    if not WGL_BUILDING_BLOCK_ACTIVE then
        return false
    endif
    if gridX < WGL_BUILDING_GRID_MIN_X or gridX >= WGL_BUILDING_GRID_MIN_X + WGL_BUILDING_GRID_WIDTH then
        return false
    endif
    if gridY < WGL_BUILDING_GRID_MIN_Y or gridY >= WGL_BUILDING_GRID_MIN_Y + WGL_BUILDING_GRID_HEIGHT then
        return false
    endif
    set index = (gridY - WGL_BUILDING_GRID_MIN_Y) * WGL_BUILDING_GRID_WIDTH + (gridX - WGL_BUILDING_GRID_MIN_X)
    return WGL_BUILDING_BLOCK_GRID[index] == WGL_BUILDING_GRID_STAMP
endfunction

function WGL_BuildingPointBlocked takes real x, real y returns boolean
    return WGL_BuildingCellBlocked(WGL_PathFloor(x / I2R(WGL_PATH_CELL_SIZE)), WGL_PathFloor(y / I2R(WGL_PATH_CELL_SIZE)))
endfunction

function WGL_UsesPhantom takes unit u returns boolean
    local integer playerId
    if u == null or GetUnitTypeId(u) == 0 then
        return true
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        return true
    endif
    return WGL_PHANTOM_ENABLED[playerId]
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
    if not WGL_UsesPhantom(u) then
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
    call BlzSetUnitFacingEx(trailUnit, facing * bj_RADTODEG)
    call SetUnitInvulnerable(trailUnit, true)
    call SetUnitPathing(trailUnit, false)
    if LoadInteger(WGL_DUMMY_HT, dummyKey, 1) != 0 then
        call SetUnitAnimation(trailUnit, "stand alternate")
    else
        call SetUnitAnimation(trailUnit, "stand")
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

function WGL_ChargeAnimationName takes unit u returns string
    local integer unitType
    local integer skinType
    local integer animationKey = 0
    local string animation = ""
    if u == null or GetUnitTypeId(u) == 0 then
        return "attack"
    endif
    set unitType = GetUnitTypeId(u)
    set skinType = BlzGetUnitSkin(u)
    if skinType != 0 and HaveSavedString(WGL_DUMMY_HT, skinType, 2) then
        set animationKey = skinType
    elseif HaveSavedString(WGL_DUMMY_HT, unitType, 2) then
        set animationKey = unitType
    endif
    if animationKey == 0 then
        return "attack"
    endif
    set animation = LoadStr(WGL_DUMMY_HT, animationKey, 2)
    if animation == "" then
        return "attack"
    endif
    return animation
endfunction

function WGL_PlayChargeCastAnimation takes unit caster returns nothing
    local string chargeAnimation
    local string followAnimation
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    set chargeAnimation = WGL_ChargeAnimationName(caster)
    if SubString(chargeAnimation, 0, 4) == "walk" then
        call SetUnitTimeScale(caster, WGL_CHARGE_WALK_TIME_SCALE)
        call SetUnitAnimation(caster, chargeAnimation)
        return
    endif
    call SetUnitAnimation(caster, chargeAnimation)
    if WGL_UsesAlternateAnimations(caster) then
        set followAnimation = "stand alternate"
    else
        set followAnimation = "stand"
    endif
    call QueueUnitAnimation(caster, followAnimation)
endfunction

function WGL_RestoreChargeStandAnimation takes unit caster returns nothing
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    call SetUnitTimeScale(caster, 1.0)
    if GetWidgetLife(caster) <= 0.405 then
        return
    endif
    if IsUnitType(caster, UNIT_TYPE_STUNNED) then
        return
    endif
    if WGL_UsesAlternateAnimations(caster) then
        call SetUnitAnimation(caster, "stand alternate")
    else
        call SetUnitAnimation(caster, "stand")
    endif
endfunction

function WGL_HuntingUpdateFacing takes unit caster, real facingAngle returns nothing
    local real currentFacing = GetUnitFacing(caster) * bj_DEGTORAD
    local real facingDelta = Atan2(Sin(facingAngle - currentFacing), Cos(facingAngle - currentFacing))
    if RAbsBJ(facingDelta) <= 0.02 then
        return
    endif
    call BlzSetUnitFacingEx(caster, facingAngle * bj_RADTODEG)
endfunction

function WGL_EnumFilter takes nothing returns boolean
    return true
endfunction

function WGL_TreeBlockCallback takes nothing returns nothing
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
    set WGL_HUNTING_BEAM_TREE_CALLBACKS = WGL_HUNTING_BEAM_TREE_CALLBACKS + 1
    if not WGL_IsTreeDestructable(d) then
        set d = null
        return
    endif
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set clearance = WGL_TREE_LOAD_CLEARANCE
    set clearanceSquared = clearance * clearance
    set minGridX = WGL_PathFloor((x - clearance) / I2R(WGL_PATH_CELL_SIZE))
    set maxGridX = WGL_PathFloor((x + clearance) / I2R(WGL_PATH_CELL_SIZE))
    set minGridY = WGL_PathFloor((y - clearance) / I2R(WGL_PATH_CELL_SIZE))
    set maxGridY = WGL_PathFloor((y + clearance) / I2R(WGL_PATH_CELL_SIZE))
    if minGridX < WGL_TREE_GRID_MIN_X then
        set minGridX = WGL_TREE_GRID_MIN_X
    endif
    if maxGridX >= WGL_TREE_GRID_MIN_X + WGL_TREE_GRID_WIDTH then
        set maxGridX = WGL_TREE_GRID_MIN_X + WGL_TREE_GRID_WIDTH - 1
    endif
    if minGridY < WGL_TREE_GRID_MIN_Y then
        set minGridY = WGL_TREE_GRID_MIN_Y
    endif
    if maxGridY >= WGL_TREE_GRID_MIN_Y + WGL_TREE_GRID_HEIGHT then
        set maxGridY = WGL_TREE_GRID_MIN_Y + WGL_TREE_GRID_HEIGHT - 1
    endif
    set gridY = minGridY
    loop
        exitwhen gridY > maxGridY
        set gridX = minGridX
        loop
            exitwhen gridX > maxGridX
            set cellX = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
            set cellY = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
            set dx = cellX - x
            set dy = cellY - y
            if dx * dx + dy * dy <= clearanceSquared then
                set idx = (gridY - WGL_TREE_GRID_MIN_Y) * WGL_TREE_GRID_WIDTH + (gridX - WGL_TREE_GRID_MIN_X)
                if WGL_TREE_BLOCK_GRID[idx] != WGL_TREE_GRID_STAMP then
                    set WGL_TREE_BLOCK_GRID[idx] = WGL_TREE_GRID_STAMP
                    set WGL_TREE_BLOCK_CELLS = WGL_TREE_BLOCK_CELLS + 1
                    if WGL_HUNTING_BEAM_GRID_ACTIVE and gridX >= WGL_HUNTING_BEAM_GRID_MIN_X and gridX < WGL_HUNTING_BEAM_GRID_MIN_X + WGL_HUNTING_BEAM_GRID_WIDTH and gridY >= WGL_HUNTING_BEAM_GRID_MIN_Y and gridY < WGL_HUNTING_BEAM_GRID_MIN_Y + WGL_HUNTING_BEAM_GRID_HEIGHT then
                        set beamIndex = (gridY - WGL_HUNTING_BEAM_GRID_MIN_Y) * WGL_HUNTING_BEAM_GRID_WIDTH + (gridX - WGL_HUNTING_BEAM_GRID_MIN_X)
                        set WGL_HUNTING_BEAM_GRID_PASSABLE[beamIndex] = false
                    endif
                endif
            endif
            set gridX = gridX + 1
        endloop
        set gridY = gridY + 1
    endloop
    set d = null
endfunction

function WGL_LoadTreeBlocks takes unit caster, real startX, real startY, real travelRadius returns nothing
    local rect area
    local boolexpr condition
    local real clearance = WGL_TREE_PATH_RADIUS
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
    set WGL_TREE_BLOCK_CELLS = 0
    set WGL_TREE_BLOCK_ACTIVE = false
    if travelRadius <= 0.5 then
        return
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        set clearance = clearance + BlzGetUnitCollisionSize(caster)
    endif
    set WGL_TREE_LOAD_CLEARANCE = clearance
    set searchRadius = travelRadius + clearance
    set minX = startX - searchRadius
    set maxX = startX + searchRadius
    set minY = startY - searchRadius
    set maxY = startY + searchRadius
    set WGL_TREE_GRID_MIN_X = WGL_PathFloor(minX / I2R(WGL_PATH_CELL_SIZE))
    set WGL_TREE_GRID_MIN_Y = WGL_PathFloor(minY / I2R(WGL_PATH_CELL_SIZE))
    set WGL_TREE_GRID_WIDTH = WGL_PathFloor(maxX / I2R(WGL_PATH_CELL_SIZE)) - WGL_TREE_GRID_MIN_X + 1
    set WGL_TREE_GRID_HEIGHT = WGL_PathFloor(maxY / I2R(WGL_PATH_CELL_SIZE)) - WGL_TREE_GRID_MIN_Y + 1
    set cellCount = WGL_TREE_GRID_WIDTH * WGL_TREE_GRID_HEIGHT
    if cellCount <= 0 or cellCount > WGL_TREE_GRID_MAX_CELLS then
        return
    endif
    set WGL_TREE_GRID_STAMP = WGL_TREE_GRID_STAMP + 1
    if WGL_TREE_GRID_STAMP <= 0 then
        set WGL_TREE_GRID_STAMP = 1
    endif
    set WGL_TREE_BLOCK_ACTIVE = true
    set condition = Filter(function WGL_EnumFilter)
    set cursorX = minX
    loop
        exitwhen cursorX >= maxX
        set tileMaxX = RMinBJ(cursorX + WGL_TREE_SCAN_TILE, maxX)
        set cursorY = minY
        loop
            exitwhen cursorY >= maxY
            set tileMaxY = RMinBJ(cursorY + WGL_TREE_SCAN_TILE, maxY)
            set area = Rect(cursorX, cursorY, tileMaxX, tileMaxY)
            call EnumDestructablesInRect(area, condition, function WGL_TreeBlockCallback)
            call RemoveRect(area)
            set cursorY = tileMaxY
        endloop
        set cursorX = tileMaxX
    endloop
    call DestroyBoolExpr(condition)
    set area = null
    set condition = null
endfunction

function WGL_TreeCellBlocked takes integer gridX, integer gridY returns boolean
    local integer idx
    if not WGL_TREE_BLOCK_ACTIVE then
        return false
    endif
    if gridX < WGL_TREE_GRID_MIN_X or gridX >= WGL_TREE_GRID_MIN_X + WGL_TREE_GRID_WIDTH then
        return false
    endif
    if gridY < WGL_TREE_GRID_MIN_Y or gridY >= WGL_TREE_GRID_MIN_Y + WGL_TREE_GRID_HEIGHT then
        return false
    endif
    set idx = (gridY - WGL_TREE_GRID_MIN_Y) * WGL_TREE_GRID_WIDTH + (gridX - WGL_TREE_GRID_MIN_X)
    return WGL_TREE_BLOCK_GRID[idx] == WGL_TREE_GRID_STAMP
endfunction

function WGL_TreeBlocksPoint takes real x, real y returns boolean
    return WGL_TreeCellBlocked(WGL_PathFloor(x / I2R(WGL_PATH_CELL_SIZE)), WGL_PathFloor(y / I2R(WGL_PATH_CELL_SIZE)))
endfunction

function WGL_TreeSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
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
    local real cellSize = I2R(WGL_PATH_CELL_SIZE)
    local real tMaxX = 1000000.0
    local real tMaxY = 1000000.0
    local real tDeltaX = 1000000.0
    local real tDeltaY = 1000000.0
    if not WGL_TREE_BLOCK_ACTIVE then
        return true
    endif
    set gridX = WGL_PathFloor(x1 / cellSize)
    set gridY = WGL_PathFloor(y1 / cellSize)
    set endGridX = WGL_PathFloor(x2 / cellSize)
    set endGridY = WGL_PathFloor(y2 / cellSize)
    if WGL_TreeCellBlocked(gridX, gridY) or WGL_TreeCellBlocked(endGridX, endGridY) then
        return false
    endif
    set dx = x2 - x1
    set dy = y2 - y1
    if dx == 0.0 and dy == 0.0 then
        return true
    endif
    if dx > 0.0 then
        set stepX = 1
        set tMaxX = (I2R((gridX + 1) * WGL_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = cellSize / dx
    elseif dx < 0.0 then
        set stepX = -1
        set tMaxX = (I2R(gridX * WGL_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = -cellSize / dx
    endif
    if dy > 0.0 then
        set stepY = 1
        set tMaxY = (I2R((gridY + 1) * WGL_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = cellSize / dy
    elseif dy < 0.0 then
        set stepY = -1
        set tMaxY = (I2R(gridY * WGL_PATH_CELL_SIZE) - y1) / dy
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
            if stepX != 0 and WGL_TreeCellBlocked(gridX + stepX, gridY) then
                return false
            endif
            if stepY != 0 and WGL_TreeCellBlocked(gridX, gridY + stepY) then
                return false
            endif
            set gridX = gridX + stepX
            set gridY = gridY + stepY
            set tMaxX = tMaxX + tDeltaX
            set tMaxY = tMaxY + tDeltaY
        endif
        if WGL_TreeCellBlocked(gridX, gridY) then
            return false
        endif
        set index = index + 1
    endloop
    return true
endfunction

function WGL_TreeMoveRatio takes unit caster, real x1, real y1, real x2, real y2 returns real
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real distance = SquareRoot(dx * dx + dy * dy)
    local integer steps
    local integer index = 1
    local real ratio
    if not WGL_TREE_BLOCK_ACTIVE then
        return 1.0
    endif
    if distance <= 0.5 then
        if WGL_TreeBlocksPoint(x1, y1) then
            return 0.0
        endif
        return 1.0
    endif
    set steps = R2I(distance / 8.0) + 1
    loop
        exitwhen index > steps
        set ratio = I2R(index) / I2R(steps)
        if WGL_TreeBlocksPoint(x1 + dx * ratio, y1 + dy * ratio) then
            return I2R(index - 1) / I2R(steps)
        endif
        set index = index + 1
    endloop
    return 1.0
endfunction

function WGL_BreakTreeCallback takes nothing returns nothing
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
    if not WGL_IsTreeDestructable(d) or IsDestructableInvulnerable(d) then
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
    set WGL_SEG_X1 = x1
    set WGL_SEG_Y1 = y1
    set WGL_SEG_X2 = x2
    set WGL_SEG_Y2 = y2
    set minX = RMinBJ(x1, x2) - WGL_TREE_CLEAR_RADIUS
    set maxX = RMaxBJ(x1, x2) + WGL_TREE_CLEAR_RADIUS
    set minY = RMinBJ(y1, y2) - WGL_TREE_CLEAR_RADIUS
    set maxY = RMaxBJ(y1, y2) + WGL_TREE_CLEAR_RADIUS
    if WGL_BREAK_TREE_AREA == null then
        set WGL_BREAK_TREE_AREA = Rect(minX, minY, maxX, maxY)
    else
        call SetRect(WGL_BREAK_TREE_AREA, minX, minY, maxX, maxY)
    endif
    if WGL_BREAK_TREE_FILTER == null then
        set WGL_BREAK_TREE_FILTER = Filter(function WGL_EnumFilter)
    endif
    call EnumDestructablesInRect(WGL_BREAK_TREE_AREA, WGL_BREAK_TREE_FILTER, function WGL_BreakTreeCallback)
endfunction

function WGL_KnockbackTreeCallback takes nothing returns nothing
    local destructable d = GetEnumDestructable()
    local real x
    local real y
    local real dx = WGL_SEG_X2 - WGL_SEG_X1
    local real dy = WGL_SEG_Y2 - WGL_SEG_Y1
    local real length = SquareRoot(dx * dx + dy * dy)
    local real directionX
    local real directionY
    local real along
    local real nearestX
    local real nearestY
    local real perpendicularSquared
    local real radiusSquared = WGL_KNOCKBACK_TREE_SCAN_RADIUS * WGL_KNOCKBACK_TREE_SCAN_RADIUS
    local real halfChord
    local real hitDistance
    if d == null or GetDestructableTypeId(d) == 0 or length <= 0.001 then
        return
    endif
    if not WGL_IsTreeDestructable(d) or IsDestructableInvulnerable(d) then
        return
    endif
    set directionX = dx / length
    set directionY = dy / length
    set x = GetDestructableX(d)
    set y = GetDestructableY(d)
    set along = (x - WGL_SEG_X1) * directionX + (y - WGL_SEG_Y1) * directionY
    if along < -WGL_KNOCKBACK_TREE_SCAN_RADIUS or along > length + WGL_KNOCKBACK_TREE_SCAN_RADIUS then
        return
    endif
    if along < 0.0 then
        set along = 0.0
    elseif along > length then
        set along = length
    endif
    set nearestX = WGL_SEG_X1 + along * directionX
    set nearestY = WGL_SEG_Y1 + along * directionY
    set perpendicularSquared = (x - nearestX) * (x - nearestX) + (y - nearestY) * (y - nearestY)
    if perpendicularSquared > radiusSquared then
        return
    endif
    set halfChord = SquareRoot(RMaxBJ(0.0, radiusSquared - perpendicularSquared))
    set hitDistance = RMaxBJ(0.0, along - halfChord)
    if WGL_KNOCKBACK_TREE_BEST == null or hitDistance < WGL_KNOCKBACK_TREE_BEST_DISTANCE then
        set WGL_KNOCKBACK_TREE_BEST = d
        set WGL_KNOCKBACK_TREE_BEST_DISTANCE = hitDistance
    endif
    set d = null
endfunction

function WGL_FindKnockbackTree takes unit victim, real startX, real startY, real angle, real maxDistance returns destructable
    local real endX = startX + Cos(angle) * maxDistance
    local real endY = startY + Sin(angle) * maxDistance
    local real radius
    local real minX
    local real maxX
    local real minY
    local real maxY
    local destructable best
    if victim == null or GetUnitTypeId(victim) == 0 or maxDistance <= 0.5 then
        set WGL_KNOCKBACK_TREE_BEST = null
        set WGL_KNOCKBACK_TREE_BEST_DISTANCE = maxDistance + 1.0
        return null
    endif
    set radius = WGL_KNOCKBACK_TREE_RADIUS + BlzGetUnitCollisionSize(victim) * 0.5
    set WGL_KNOCKBACK_TREE_SCAN_RADIUS = radius
    set WGL_KNOCKBACK_TREE_BEST = null
    set WGL_KNOCKBACK_TREE_BEST_DISTANCE = maxDistance + 1.0
    set WGL_SEG_X1 = startX
    set WGL_SEG_Y1 = startY
    set WGL_SEG_X2 = endX
    set WGL_SEG_Y2 = endY
    set minX = RMinBJ(startX, endX) - radius
    set maxX = RMaxBJ(startX, endX) + radius
    set minY = RMinBJ(startY, endY) - radius
    set maxY = RMaxBJ(startY, endY) + radius
    if WGL_BREAK_TREE_AREA == null then
        set WGL_BREAK_TREE_AREA = Rect(minX, minY, maxX, maxY)
    else
        call SetRect(WGL_BREAK_TREE_AREA, minX, minY, maxX, maxY)
    endif
    if WGL_BREAK_TREE_FILTER == null then
        set WGL_BREAK_TREE_FILTER = Filter(function WGL_EnumFilter)
    endif
    call EnumDestructablesInRect(WGL_BREAK_TREE_AREA, WGL_BREAK_TREE_FILTER, function WGL_KnockbackTreeCallback)
    set best = WGL_KNOCKBACK_TREE_BEST
    set WGL_KNOCKBACK_TREE_BEST = null
    return best
endfunction

function WGL_SetChargeState takes unit caster, integer state returns nothing
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    call SaveInteger(WGL_CASTER_HT, GetHandleId(caster), 1, state)
endfunction

function WGL_GetChargeState takes unit caster returns integer
    if caster == null or GetUnitTypeId(caster) == 0 then
        return WGL_CHARGE_STATE_NONE
    endif
    return LoadInteger(WGL_CASTER_HT, GetHandleId(caster), 1)
endfunction

function WGL_IssueChargeInternalStop takes unit caster returns nothing
    local real guardUntil
    if caster == null or WGL_ORDER_GUARD_HT == null then
        return
    endif
    set guardUntil = TimerGetElapsed(WGL_COOLDOWN_CLOCK) + 0.25
    call SaveReal(WGL_ORDER_GUARD_HT, GetHandleId(caster), 0, guardUntil)
    call IssueImmediateOrder(caster, "stop")
endfunction

function WGL_CancelChargePlanWatchdog takes integer timerId returns nothing
    local timer watchdog = LoadTimerHandle(WGL_CHARGE_HT, timerId, 28)
    if watchdog != null then
        call PauseTimer(watchdog)
        call DestroyTimer(watchdog)
        call FlushChildHashtable(WGL_PLAN_HT, GetHandleId(watchdog))
        call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 28)
    endif
    set watchdog = null
endfunction

function WGL_CancelChargeRuntimeWatchdog takes integer timerId returns nothing
    local timer watchdog = LoadTimerHandle(WGL_CHARGE_HT, timerId, 29)
    if watchdog != null then
        call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 29)
        call PauseTimer(watchdog)
        call DestroyTimer(watchdog)
        call FlushChildHashtable(WGL_PLAN_HT, GetHandleId(watchdog))
    endif
    set watchdog = null
endfunction

function WGL_ReleaseChargeUnit takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local real originalAcquireRange = LoadReal(WGL_CHARGE_HT, timerId, 8)
    if caster != null and GetUnitTypeId(caster) != 0 then
        if LoadInteger(WGL_CHARGE_HT, timerId, 44) != 0 then
            call PauseUnit(caster, false)
            call SaveInteger(WGL_CHARGE_HT, timerId, 44, 0)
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

function WGL_IsRouteMode takes integer mode returns boolean
    return mode == WGL_TERRAIN_MODE_ROUTE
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

function WGL_DebugBool takes boolean value returns string
    if value then
        return "1"
    endif
    return "0"
endfunction

function WGL_WriteRouteLog takes nothing returns nothing
    local integer index
    if not WGL_ROUTE_DEBUG or WGL_ROUTE_LOG_COUNT <= 0 then
        return
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    set index = 0
    loop
        exitwhen index >= WGL_ROUTE_LOG_COUNT
        call Preload(WGL_ROUTE_LOG_LINES[index])
        set index = index + 1
    endloop
    call PreloadGenEnd(WGL_ROUTE_LOG_FILE)
endfunction

function WGL_FlushRouteLogTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    call WGL_WriteRouteLog()
    if WGL_ROUTE_LOG_TIMER == t then
        set WGL_ROUTE_LOG_TIMER = null
    endif
    call DestroyTimer(t)
    set t = null
endfunction

function WGL_FlushRouteLog takes nothing returns nothing
    if WGL_ROUTE_LOG_TIMER != null then
        call PauseTimer(WGL_ROUTE_LOG_TIMER)
        call DestroyTimer(WGL_ROUTE_LOG_TIMER)
        set WGL_ROUTE_LOG_TIMER = null
    endif
    call WGL_WriteRouteLog()
endfunction

function WGL_WriteExceptionLog takes nothing returns nothing
    local integer index
    if WGL_EXCEPTION_LOG_COUNT <= 0 then
        return
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    set index = 0
    loop
        exitwhen index >= WGL_EXCEPTION_LOG_COUNT
        call Preload(WGL_EXCEPTION_LOG_LINES[index])
        set index = index + 1
    endloop
    call PreloadGenEnd(WGL_EXCEPTION_LOG_FILE)
endfunction

function WGL_LogException takes string line returns nothing
    local integer index
    local real elapsed = 0.0
    local string stamped
    if WGL_COOLDOWN_CLOCK != null then
        set elapsed = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    endif
    set WGL_EXCEPTION_LOG_SEQ = WGL_EXCEPTION_LOG_SEQ + 1
    set stamped = "t=" + R2S(elapsed) + " seq=" + I2S(WGL_EXCEPTION_LOG_SEQ) + " " + line
    if WGL_EXCEPTION_LOG_COUNT < WGL_EXCEPTION_LOG_SIZE then
        set WGL_EXCEPTION_LOG_LINES[WGL_EXCEPTION_LOG_COUNT] = stamped
        set WGL_EXCEPTION_LOG_COUNT = WGL_EXCEPTION_LOG_COUNT + 1
    else
        set index = 0
        loop
            exitwhen index >= WGL_EXCEPTION_LOG_SIZE - 1
            set WGL_EXCEPTION_LOG_LINES[index] = WGL_EXCEPTION_LOG_LINES[index + 1]
            set index = index + 1
        endloop
        set WGL_EXCEPTION_LOG_LINES[WGL_EXCEPTION_LOG_SIZE - 1] = stamped
    endif
    call WGL_WriteExceptionLog()
endfunction

function WGL_DefenseTypeName takes integer defenseType returns string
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

function WGL_WriteDamageLog takes nothing returns nothing
    local integer index
    if not WGL_ROUTE_DEBUG or WGL_DAMAGE_LOG_COUNT <= 0 then
        return
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    set index = 0
    loop
        exitwhen index >= WGL_DAMAGE_LOG_COUNT
        call Preload(WGL_DAMAGE_LOG_LINES[index])
        set index = index + 1
    endloop
    call PreloadGenEnd(WGL_DAMAGE_LOG_FILE)
endfunction

function WGL_FlushDamageLogTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    call WGL_WriteDamageLog()
    if WGL_DAMAGE_LOG_TIMER == t then
        set WGL_DAMAGE_LOG_TIMER = null
    endif
    call DestroyTimer(t)
    set t = null
endfunction

function WGL_FlushDamageLog takes nothing returns nothing
    if WGL_DAMAGE_LOG_TIMER != null then
        call PauseTimer(WGL_DAMAGE_LOG_TIMER)
        call DestroyTimer(WGL_DAMAGE_LOG_TIMER)
        set WGL_DAMAGE_LOG_TIMER = null
    endif
    call WGL_WriteDamageLog()
endfunction

function WGL_LogDamage takes string line returns nothing
    local integer index
    local real elapsed = 0.0
    local string stamped
    if not WGL_ROUTE_DEBUG then
        return
    endif
    if WGL_COOLDOWN_CLOCK != null then
        set elapsed = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    endif
    set WGL_DAMAGE_LOG_SEQ = WGL_DAMAGE_LOG_SEQ + 1
    set stamped = "t=" + R2S(elapsed) + " seq=" + I2S(WGL_DAMAGE_LOG_SEQ) + " " + line
    if WGL_DAMAGE_LOG_COUNT < WGL_DAMAGE_LOG_SIZE then
        set WGL_DAMAGE_LOG_LINES[WGL_DAMAGE_LOG_COUNT] = stamped
        set WGL_DAMAGE_LOG_COUNT = WGL_DAMAGE_LOG_COUNT + 1
    else
        set index = 0
        loop
            exitwhen index >= WGL_DAMAGE_LOG_SIZE - 1
            set WGL_DAMAGE_LOG_LINES[index] = WGL_DAMAGE_LOG_LINES[index + 1]
            set index = index + 1
        endloop
        set WGL_DAMAGE_LOG_LINES[WGL_DAMAGE_LOG_SIZE - 1] = stamped
    endif
    if WGL_DAMAGE_LOG_TIMER == null then
        set WGL_DAMAGE_LOG_TIMER = CreateTimer()
        call TimerStart(WGL_DAMAGE_LOG_TIMER, WGL_DAMAGE_LOG_FLUSH_DELAY, false, function WGL_FlushDamageLogTick)
    endif
endfunction

function WGL_DealChargeDamage takes string phase, integer timerId, unit caster, unit victim, real damage returns nothing
    local real beforeLife
    local real afterLife
    local real lifeDelta
    local real armor
    local integer defenseType
    local integer targetType
    local integer targetHandle
    local integer lap = -1
    local boolean applied
    if caster == null or victim == null or GetUnitTypeId(victim) == 0 then
        return
    endif
    set beforeLife = GetWidgetLife(victim)
    set defenseType = BlzGetUnitIntegerField(victim, UNIT_IF_DEFENSE_TYPE)
    set armor = BlzGetUnitArmor(victim)
    set targetType = GetUnitTypeId(victim)
    set targetHandle = GetHandleId(victim)
    if phase == "HUNTING" then
        set lap = LoadInteger(WGL_CHARGE_HT, timerId, 71)
    endif
    set applied = UnitDamageTarget(caster, victim, damage, true, false, ATTACK_TYPE_HERO, DAMAGE_TYPE_NORMAL, WEAPON_TYPE_WHOKNOWS)
    set afterLife = GetWidgetLife(victim)
    set lifeDelta = RMaxBJ(0.0, beforeLife - afterLife)
    call WGL_LogDamage("event=DAMAGE phase=" + phase + " charge=" + I2S(timerId) + " lap=" + I2S(lap) + " sealed=" + WGL_DebugBool(LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0) + " agi=" + I2S(GetHeroAgi(caster, true)) + " configured=" + R2S(damage) + " t608=" + WGL_DebugBool(WGL_AgilityNode(caster, 'T608')) + " t612=" + WGL_DebugBool(WGL_AgilityNode(caster, 'T612')) + " attack=HERO damage=NORMAL result=" + WGL_DebugBool(applied) + " target=" + I2S(targetType) + " handle=" + I2S(targetHandle) + " defType=" + WGL_DefenseTypeName(defenseType) + " defRaw=" + I2S(defenseType) + " armor=" + R2S(armor) + " before=" + R2S(beforeLife) + " after=" + R2S(afterLife) + " delta=" + R2S(lifeDelta))
endfunction

function WGL_LogRoute takes string line returns nothing
    local integer index
    local real elapsed = 0.0
    local string stamped
    if not WGL_ROUTE_DEBUG then
        return
    endif
    if WGL_COOLDOWN_CLOCK != null then
        set elapsed = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    endif
    set WGL_ROUTE_LOG_SEQ = WGL_ROUTE_LOG_SEQ + 1
    set stamped = "t=" + R2S(elapsed) + " seq=" + I2S(WGL_ROUTE_LOG_SEQ) + " " + line
    if WGL_ROUTE_LOG_COUNT < WGL_ROUTE_LOG_SIZE then
        set WGL_ROUTE_LOG_LINES[WGL_ROUTE_LOG_COUNT] = stamped
        set WGL_ROUTE_LOG_COUNT = WGL_ROUTE_LOG_COUNT + 1
    else
        set index = 0
        loop
            exitwhen index >= WGL_ROUTE_LOG_SIZE - 1
            set WGL_ROUTE_LOG_LINES[index] = WGL_ROUTE_LOG_LINES[index + 1]
            set index = index + 1
        endloop
        set WGL_ROUTE_LOG_LINES[WGL_ROUTE_LOG_SIZE - 1] = stamped
    endif
    if WGL_ROUTE_LOG_TIMER == null then
        set WGL_ROUTE_LOG_TIMER = CreateTimer()
        call TimerStart(WGL_ROUTE_LOG_TIMER, WGL_ROUTE_LOG_FLUSH_DELAY, false, function WGL_FlushRouteLogTick)
    endif
endfunction

function WGL_LogRouteStop takes timer t, string reason, real x, real y returns nothing
    local integer timerId
    if not WGL_ROUTE_DEBUG then
        return
    endif
    set timerId = GetHandleId(t)
    call WGL_LogRoute("event=STOP reason=" + reason + " sealed=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 11)) + " passedB=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 22)) + " continuation=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 23)) + " failure=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 20)) + " explored=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 21)) + " waypoint=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 17)) + "/" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 18)) + " moved=" + R2S(LoadReal(WGL_CHARGE_HT, timerId, 19)) + " remainingAfterB=" + R2S(LoadReal(WGL_CHARGE_HT, timerId, 24)) + " facing=" + R2S(LoadReal(WGL_CHARGE_HT, timerId, 25)) + " pos=" + R2S(x) + "," + R2S(y))
    call WGL_FlushRouteLog()
endfunction

function WGL_PerfModeName takes integer mode returns string
    if mode == WGL_PERF_MODE_LOW then
        return "低"
    endif
    if mode == WGL_PERF_MODE_DEFAULT then
        return "默认"
    endif
    if mode == WGL_PERF_MODE_HIGH then
        return "高"
    endif
    if mode == WGL_PERF_MODE_ULTRA then
        return "极高"
    endif
    return "自动"
endfunction

function WGL_PerfLevelName takes integer level returns string
    if level == WGL_PERF_LEVEL_ULTRA then
        return "极高"
    endif
    if level == WGL_PERF_LEVEL_DEFAULT then
        return "默认"
    endif
    if level == WGL_PERF_LEVEL_HIGH then
        return "高"
    endif
    return "低"
endfunction

function WGL_PerfLevelCode takes integer level returns string
    if level == WGL_PERF_LEVEL_ULTRA then
        return "ultra"
    endif
    if level == WGL_PERF_LEVEL_HIGH then
        return "high"
    endif
    if level == WGL_PERF_LEVEL_DEFAULT then
        return "default"
    endif
    return "low"
endfunction

function WGL_PerfApplyJobLevel takes integer level returns nothing
    if level < WGL_PERF_LEVEL_LOW then
        set level = WGL_PERF_LEVEL_LOW
    elseif level > WGL_PERF_LEVEL_ULTRA then
        set level = WGL_PERF_LEVEL_ULTRA
    endif
    set WGL_PERF_JOB_LEVEL = level
    if level == WGL_PERF_LEVEL_ULTRA then
        set WGL_PERF_ACTIVE_SLICE_NODES = WGL_PERF_ULTRA_SLICE_NODES
        set WGL_PERF_ACTIVE_INIT_CELLS = WGL_PERF_HIGH_INIT_CELLS
    elseif level == WGL_PERF_LEVEL_HIGH then
        set WGL_PERF_ACTIVE_SLICE_NODES = WGL_PERF_HIGH_SLICE_NODES
        set WGL_PERF_ACTIVE_INIT_CELLS = WGL_PERF_HIGH_INIT_CELLS
    elseif level == WGL_PERF_LEVEL_DEFAULT then
        set WGL_PERF_ACTIVE_SLICE_NODES = WGL_PERF_DEFAULT_SLICE_NODES
        set WGL_PERF_ACTIVE_INIT_CELLS = WGL_PERF_DEFAULT_INIT_CELLS
    else
        set WGL_PERF_ACTIVE_SLICE_NODES = WGL_PERF_LOW_SLICE_NODES
        set WGL_PERF_ACTIVE_INIT_CELLS = WGL_PERF_LOW_INIT_CELLS
    endif
    set WGL_PATH_SLICE_NODES = WGL_PERF_ACTIVE_SLICE_NODES
    set WGL_PATH_INIT_SLICE_CELLS = WGL_PERF_ACTIVE_INIT_CELLS
endfunction

function WGL_PerfApplyAutoLevel takes integer level returns nothing
    if level < WGL_PERF_LEVEL_LOW then
        set level = WGL_PERF_LEVEL_LOW
    elseif level > WGL_PERF_LEVEL_HIGH then
        set level = WGL_PERF_LEVEL_HIGH
    endif
    set WGL_PERF_EFFECTIVE_LEVEL = level
    call WGL_PerfApplyJobLevel(level)
endfunction

function WGL_PerfPrepareJob takes unit caster returns nothing
    local integer playerId
    local integer mode = WGL_PERF_MODE_AUTO
    local integer level = WGL_PERF_LEVEL_LOW
    if caster != null and GetUnitTypeId(caster) != 0 then
        set playerId = GetPlayerId(GetOwningPlayer(caster))
        if playerId >= 0 and playerId < WGL_MAX_PLAYERS then
            set mode = WGL_PERF_MODES[playerId]
        endif
    endif
    set WGL_PERF_JOB_AUTO = mode == WGL_PERF_MODE_AUTO
    if WGL_PERF_JOB_AUTO then
        set level = WGL_PERF_EFFECTIVE_LEVEL
    elseif mode == WGL_PERF_MODE_ULTRA then
        set level = WGL_PERF_LEVEL_ULTRA
    elseif mode == WGL_PERF_MODE_HIGH then
        set level = WGL_PERF_LEVEL_HIGH
    elseif mode == WGL_PERF_MODE_DEFAULT then
        set level = WGL_PERF_LEVEL_DEFAULT
    endif
    call WGL_PerfApplyJobLevel(level)
    set WGL_PERF_JOB_SLOW_TICKS = 0
    set WGL_PERF_JOB_SAMPLES = 0
    set WGL_PERF_PREVIOUS_TICK_WORKED = false
    if WGL_COOLDOWN_CLOCK != null then
        set WGL_PERF_LAST_TICK_TIME = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    else
        set WGL_PERF_LAST_TICK_TIME = 0.0
    endif
endfunction

function WGL_PerfBeginTick takes nothing returns nothing
    local real now
    local real elapsed
    if WGL_PERF_JOB_AUTO and WGL_PERF_PREVIOUS_TICK_WORKED and WGL_COOLDOWN_CLOCK != null then
        set now = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
        set elapsed = now - WGL_PERF_LAST_TICK_TIME
        if elapsed > WGL_PERF_SLOW_TICK_THRESHOLD then
            set WGL_PERF_JOB_SLOW_TICKS = WGL_PERF_JOB_SLOW_TICKS + 1
        else
            set WGL_PERF_JOB_SAMPLES = WGL_PERF_JOB_SAMPLES + 1
        endif
    endif
    set WGL_PERF_PREVIOUS_TICK_WORKED = false
    if WGL_COOLDOWN_CLOCK != null then
        set WGL_PERF_LAST_TICK_TIME = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    endif
endfunction

function WGL_PerfFinishJob takes boolean success returns nothing
    local integer level
    local real now
    if not WGL_PERF_JOB_AUTO then
        set WGL_PERF_JOB_SLOW_TICKS = 0
        set WGL_PERF_JOB_SAMPLES = 0
        set WGL_PERF_PREVIOUS_TICK_WORKED = false
        return
    endif
    set level = WGL_PERF_EFFECTIVE_LEVEL
    if WGL_COOLDOWN_CLOCK != null then
        set now = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    else
        set now = 0.0
    endif
    if WGL_PERF_JOB_SLOW_TICKS >= 3 then
        if level > WGL_PERF_LEVEL_LOW then
            set level = level - 1
            call WGL_PerfApplyAutoLevel(level)
            set WGL_PERF_STABLE_JOBS = 0
            set WGL_PERF_LAST_CHANGE_TIME = now
            call WGL_LogRoute("event=PERF reason=DOWNGRADE level=" + WGL_PerfLevelName(WGL_PERF_EFFECTIVE_LEVEL) + " slow=" + I2S(WGL_PERF_JOB_SLOW_TICKS) + " samples=" + I2S(WGL_PERF_JOB_SAMPLES))
        else
            set WGL_PERF_STABLE_JOBS = 0
        endif
    elseif success and WGL_PERF_JOB_SLOW_TICKS == 0 and WGL_PERF_JOB_SAMPLES >= 3 then
        if level == WGL_PERF_LEVEL_LOW then
            set WGL_PERF_STABLE_JOBS = WGL_PERF_STABLE_JOBS + 1
            if WGL_PERF_STABLE_JOBS >= 4 and now - WGL_PERF_LAST_CHANGE_TIME >= WGL_PERF_CHANGE_COOLDOWN then
                set level = WGL_PERF_LEVEL_DEFAULT
                call WGL_PerfApplyAutoLevel(level)
                set WGL_PERF_STABLE_JOBS = 0
                set WGL_PERF_LAST_CHANGE_TIME = now
                call WGL_LogRoute("event=PERF reason=UPGRADE level=" + WGL_PerfLevelName(WGL_PERF_EFFECTIVE_LEVEL) + " samples=" + I2S(WGL_PERF_JOB_SAMPLES))
            endif
        elseif level == WGL_PERF_LEVEL_DEFAULT then
            set WGL_PERF_STABLE_JOBS = WGL_PERF_STABLE_JOBS + 1
            if WGL_PERF_STABLE_JOBS >= 8 and now - WGL_PERF_LAST_CHANGE_TIME >= WGL_PERF_CHANGE_COOLDOWN then
                set level = WGL_PERF_LEVEL_HIGH
                call WGL_PerfApplyAutoLevel(level)
                set WGL_PERF_STABLE_JOBS = 0
                set WGL_PERF_LAST_CHANGE_TIME = now
                call WGL_LogRoute("event=PERF reason=UPGRADE level=" + WGL_PerfLevelName(WGL_PERF_EFFECTIVE_LEVEL) + " samples=" + I2S(WGL_PERF_JOB_SAMPLES))
            endif
        endif
    elseif WGL_PERF_JOB_SAMPLES >= 3 then
        set WGL_PERF_STABLE_JOBS = 0
    endif
    set WGL_PERF_JOB_AUTO = false
    set WGL_PERF_JOB_SLOW_TICKS = 0
    set WGL_PERF_JOB_SAMPLES = 0
    set WGL_PERF_PREVIOUS_TICK_WORKED = false
endfunction

function WGL_RouteJobFindQueued takes timer job returns integer
    local integer index = 0
    loop
        exitwhen index >= WGL_ROUTE_JOB_QUEUE_COUNT
        if WGL_ROUTE_JOB_QUEUE[index] == job then
            return index
        endif
        set index = index + 1
    endloop
    return -1
endfunction

function WGL_RouteJobRemoveQueued takes timer job returns boolean
    local integer found = WGL_RouteJobFindQueued(job)
    local integer index
    if found < 0 then
        return false
    endif
    set index = found
    loop
        exitwhen index >= WGL_ROUTE_JOB_QUEUE_COUNT - 1
        set WGL_ROUTE_JOB_QUEUE[index] = WGL_ROUTE_JOB_QUEUE[index + 1]
        set index = index + 1
    endloop
    set WGL_ROUTE_JOB_QUEUE_COUNT = WGL_ROUTE_JOB_QUEUE_COUNT - 1
    set WGL_ROUTE_JOB_QUEUE[WGL_ROUTE_JOB_QUEUE_COUNT] = null
    return true
endfunction

function WGL_RouteJobCancel takes timer job returns nothing
    local integer timerId
    if job == null then
        return
    endif
    set timerId = GetHandleId(job)
    if WGL_ROUTE_ACTIVE_JOB == job then
        call SaveInteger(WGL_CHARGE_HT, timerId, 21, WGL_PATH_EXPLORED)
        set WGL_ROUTE_ACTIVE_JOB = null
        set WGL_ROUTE_JOB_PHASE = 0
        return
    endif
    call WGL_RouteJobRemoveQueued(job)
endfunction

function WGL_HuntingReleasePlanning takes integer timerId returns nothing
    if WGL_HUNTING_PLAN_OWNER == timerId then
        if WGL_HUNTING_ROUND_ENEMIES != null then
            call DestroyGroup(WGL_HUNTING_ROUND_ENEMIES)
            set WGL_HUNTING_ROUND_ENEMIES = null
        endif
        set WGL_HUNTING_BEST_TARGET = null
        set WGL_HUNTING_FALLBACK_TARGET = null
        set WGL_HUNTING_PLAN_OWNER = 0
        call FlushChildHashtable(WGL_CHARGE_HT, WGL_HUNTING_REJECTED_PARENT)
    endif
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 100)
endfunction

function WGL_HuntingDiscardPrepared takes integer timerId returns nothing
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 124)
    call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 125)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 126)
    call RemoveSavedReal(WGL_CHARGE_HT, timerId, 127)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 128)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 129)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 130)
    call RemoveSavedReal(WGL_CHARGE_HT, timerId, 131)
    call RemoveSavedReal(WGL_CHARGE_HT, timerId, 132)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 123)
endfunction

function WGL_HuntingBeamRelease takes integer timerId returns nothing
    local integer index = 0
    if WGL_HUNTING_BEAM_OWNER != timerId then
        return
    endif
    if WGL_HUNTING_BEAM_BUILDING_GROUP != null then
        call DestroyGroup(WGL_HUNTING_BEAM_BUILDING_GROUP)
        set WGL_HUNTING_BEAM_BUILDING_GROUP = null
    endif
    if WGL_HUNTING_BEAM_TREE_FILTER != null then
        call DestroyBoolExpr(WGL_HUNTING_BEAM_TREE_FILTER)
        set WGL_HUNTING_BEAM_TREE_FILTER = null
    endif
    if WGL_HUNTING_BEAM_DEDUP_KEY != 0 then
        call FlushChildHashtable(WGL_CHARGE_HT, WGL_HUNTING_BEAM_DEDUP_KEY)
        set WGL_HUNTING_BEAM_DEDUP_KEY = 0
    endif
    loop
        exitwhen index >= WGL_HUNTING_BEAM_ENEMY_COUNT
        call FlushChildHashtable(WGL_CHARGE_HT, WGL_HUNTING_BEAM_HIT_PARENT_BASE - index)
        set WGL_HUNTING_BEAM_ENEMY[index] = null
        set index = index + 1
    endloop
    if WGL_HUNTING_BEAM_ENEMY_GROUP != null then
        call GroupClear(WGL_HUNTING_BEAM_ENEMY_GROUP)
    endif
    set WGL_HUNTING_BEAM_ENEMY_COUNT = 0
    set WGL_HUNTING_BEAM_EXCLUDED_ENEMIES = 0
    set WGL_HUNTING_BEAM_NODE_COUNT = 0
    set WGL_HUNTING_BEAM_COUNT = 0
    set WGL_HUNTING_BEAM_BEST_NODE = -1
    set WGL_HUNTING_BEAM_BEST_HITS = 0
    set WGL_HUNTING_BEAM_BEST_LENGTH = 0.0
    set WGL_HUNTING_BEAM_BEST_TURN = 0.0
    set WGL_HUNTING_BEAM_BEST_ACUTE = 0
    set WGL_HUNTING_BEAM_CHILD_COUNT = 0
    set WGL_HUNTING_BEAM_PARENT_CURSOR = 0
    set WGL_HUNTING_BEAM_DIRECTION_CURSOR = 0
    set WGL_HUNTING_BEAM_PREPARE_STAGE = 0
    set WGL_HUNTING_BEAM_COMMIT_KEPT = 0
    set WGL_HUNTING_BEAM_COMMIT_ACTIVE = false
    set WGL_HUNTING_BEAM_COMMIT_QUEUE_COUNT = 0
    set WGL_HUNTING_BEAM_COMMIT_QUEUE_READY = false
    set WGL_HUNTING_BEAM_FINALIZE_PENDING = false
    set WGL_HUNTING_BEAM_PARENT_HIT_NODE = -1
    set WGL_HUNTING_BEAM_GRID_ACTIVE = false
    set WGL_HUNTING_BEAM_GRID_READY = false
    set WGL_HUNTING_BEAM_GRID_WIDTH = 0
    set WGL_HUNTING_BEAM_GRID_HEIGHT = 0
    set WGL_HUNTING_BEAM_STEP_INDEX = 0
    set WGL_HUNTING_BEAM_OWNER = 0
endfunction

function WGL_ShowChargeMoveEffect takes unit caster, integer timerId returns nothing
    local effect chargeEffect
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    set chargeEffect = LoadEffectHandle(WGL_CHARGE_HT, timerId, 9)
    if chargeEffect != null then
        set chargeEffect = null
        return
    endif
    set chargeEffect = AddSpecialEffectTarget("Abilities\\Spells\\Human\\ValiantCharge\\ValiantCharge.mdl", caster, "origin")
    if chargeEffect != null then
        call SaveEffectHandle(WGL_CHARGE_HT, timerId, 9, chargeEffect)
    endif
    set chargeEffect = null
endfunction

function WGL_RemoveChargeMoveEffect takes integer timerId returns nothing
    local effect chargeEffect = LoadEffectHandle(WGL_CHARGE_HT, timerId, 9)
    if chargeEffect != null then
        call DestroyEffect(chargeEffect)
        call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 9)
    endif
    set chargeEffect = null
endfunction

function WGL_FinishCharge takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local integer unitId = LoadInteger(WGL_CHARGE_HT, timerId, 10)
    local integer abilityId = LoadInteger(WGL_CHARGE_HT, timerId, 12)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local group huntingLapHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 75)
    local group huntingSegmentHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 78)
    local group huntingUniqueHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, WGL_HUNTING_HIT_SET_KEY)
    local real cooldownRemaining
    local real cooldownDuration
    local integer hitCount
    local boolean sealedCharge = LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0
    if unitId != 0 then
        if LoadTimerHandle(WGL_CASTER_HT, unitId, 0) == t then
            call WGL_SetChargeState(caster, WGL_CHARGE_STATE_NONE)
            call FlushChildHashtable(WGL_CASTER_HT, unitId)
        endif
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        call WGL_ReleaseChargeUnit(t)
        call WGL_RestoreChargeStandAnimation(caster)
        if abilityId == 0 then
            set abilityId = 'A113'
        endif
        set cooldownDuration = LoadReal(WGL_CHARGE_HT, timerId, 48)
        if cooldownDuration <= 0.0 then
            set cooldownDuration = WGL_GetChargeCooldown(caster, abilityId, sealedCharge)
        endif
        if GetUnitAbilityLevel(caster, abilityId) > 0 then
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(caster, abilityId)
            if cooldownRemaining < 1.0 then
                call BlzStartUnitAbilityCooldown(caster, abilityId, cooldownDuration)
            endif
        endif
        if WGL_AgilityNode(caster, 'T609') and hitGroup != null then
            set hitCount = CountUnitsInGroup(hitGroup)
            if hitCount > 0 then
                call SetUnitState(caster, UNIT_STATE_MANA, RMinBJ(GetUnitState(caster, UNIT_STATE_MAX_MANA), GetUnitState(caster, UNIT_STATE_MANA) + I2R(hitCount) * 10.0))
                if GetUnitAbilityLevel(caster, abilityId) > 0 then
                    set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(caster, abilityId)
                    set cooldownRemaining = RMaxBJ(0.0, cooldownRemaining - I2R(hitCount))
                    if cooldownRemaining <= 0.0 then
                        call BlzEndUnitAbilityCooldown(caster, abilityId)
                    else
                        call BlzStartUnitAbilityCooldown(caster, abilityId, cooldownRemaining)
                    endif
                endif
            endif
        endif
        call WGL_ApplyAgilityFinish(caster)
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
    if huntingUniqueHits != null then
        call DestroyGroup(huntingUniqueHits)
    endif
    call WGL_RemoveChargeMoveEffect(timerId)
    call WGL_CancelChargeRuntimeWatchdog(timerId)
    call WGL_FlushDamageLog()
    call WGL_HuntingBeamRelease(timerId)
    call WGL_HuntingReleasePlanning(timerId)
    call WGL_HuntingDiscardPrepared(timerId)
    call FlushChildHashtable(WGL_CHARGE_HT, timerId)
    call DestroyTimer(t)
    set caster = null
    set hitGroup = null
    set huntingLapHits = null
    set huntingSegmentHits = null
    set huntingUniqueHits = null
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

function WGL_RoutePrepareStraightFallback takes timer job, string reason returns nothing
    local integer timerId = GetHandleId(job)
    local real startX = LoadReal(WGL_CHARGE_HT, timerId, 3)
    local real startY = LoadReal(WGL_CHARGE_HT, timerId, 4)
    local real targetX = LoadReal(WGL_CHARGE_HT, timerId, 30)
    local real targetY = LoadReal(WGL_CHARGE_HT, timerId, 31)
    local real chargeDistance = LoadReal(WGL_CHARGE_HT, timerId, 7)
    local real angle = LoadReal(WGL_CHARGE_HT, timerId, 5)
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
    if LoadInteger(WGL_CHARGE_HT, timerId, 40) != 0 and clickDistance > 0.5 then
        set fallbackDistance = RMinBJ(clickDistance, chargeDistance)
    endif
    if fallbackDistance <= 0.5 then
        set fallbackDistance = RMaxBJ(chargeDistance, WGL_CHARGE_STEP)
    endif
    set directionX = Cos(angle)
    set directionY = Sin(angle)
    set endX = startX + directionX * fallbackDistance
    set endY = startY + directionY * fallbackDistance
    set WGL_ROUTE_PATH_COUNT = 1
    set WGL_ROUTE_PATH_X[0] = endX
    set WGL_ROUTE_PATH_Y[0] = endY
    set WGL_ROUTE_PATH_LENGTH = fallbackDistance
    set WGL_PATH_WAYPOINT_COUNT = 1
    set WGL_PATH_LENGTH = fallbackDistance
    set WGL_PLAN_PATH_COUNT = 1
    set WGL_PLAN_PATH_LENGTH = fallbackDistance
    set WGL_PLAN_PATH_TO_TARGET = false
    set WGL_PLAN_PATH_EXACT = false
    set WGL_PLAN_PASSED_TARGET = false
    set WGL_PLAN_DIRECTION_X = directionX
    set WGL_PLAN_DIRECTION_Y = directionY
    set WGL_PLAN_EXIT_ANGLE = angle
    set WGL_PLAN_INITIAL_FACING = angle
    set WGL_PLAN_TARGET_X = endX
    set WGL_PLAN_TARGET_Y = endY
    set WGL_ROUTE_REMAINING_AFTER_B = RMaxBJ(0.0, chargeDistance - fallbackDistance)
    set WGL_ROUTE_PLAN_NODES_LEFT = 0
    call SaveReal(WGL_CHARGE_HT, timerId, 33, angle)
    call WGL_LogRoute("event=FALLBACK reason=" + reason + " angle=" + R2S(angle) + " distance=" + R2S(fallbackDistance) + " waypoint=" + R2S(endX) + "," + R2S(endY))
endfunction

function WGL_ChargeRuntimeWatchdog takes nothing returns nothing
    local timer watchdog = GetExpiredTimer()
    local integer watchdogId = GetHandleId(watchdog)
    local unit caster = LoadUnitHandle(WGL_PLAN_HT, watchdogId, 0)
    local timer chargeTimer = LoadTimerHandle(WGL_PLAN_HT, watchdogId, 1)
    local integer timerId
    if chargeTimer != null then
        set timerId = GetHandleId(chargeTimer)
        if caster != null and GetUnitTypeId(caster) != 0 then
            call WGL_LogRouteStop(chargeTimer, "RUNTIME_TIMEOUT", GetUnitX(caster), GetUnitY(caster))
        else
            call WGL_LogRouteStop(chargeTimer, "RUNTIME_TIMEOUT", 0.0, 0.0)
        endif
        call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 29)
        call FlushChildHashtable(WGL_PLAN_HT, watchdogId)
        call WGL_FinishCharge(chargeTimer)
    else
        call FlushChildHashtable(WGL_PLAN_HT, watchdogId)
    endif
    call DestroyTimer(watchdog)
    set caster = null
    set chargeTimer = null
    set watchdog = null
endfunction

function WGL_RouteResetPath takes nothing returns nothing
    set WGL_ROUTE_PATH_COUNT = 0
    set WGL_ROUTE_PATH_LENGTH = 0.0
endfunction

function WGL_RouteAppendPoint takes real x, real y returns nothing
    local real lastX
    local real lastY
    local real dx
    local real dy
    local real distance
    if WGL_ROUTE_PATH_COUNT > 0 then
        set lastX = WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1]
        set lastY = WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1]
        set dx = x - lastX
        set dy = y - lastY
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance <= 0.5 then
            return
        endif
        set WGL_ROUTE_PATH_LENGTH = WGL_ROUTE_PATH_LENGTH + distance
    endif
    set WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT] = x
    set WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT] = y
    set WGL_ROUTE_PATH_COUNT = WGL_ROUTE_PATH_COUNT + 1
endfunction

function WGL_RouteAppendPlan takes nothing returns nothing
    local integer index = 0
    loop
        exitwhen index >= WGL_PATH_WAYPOINT_COUNT
        call WGL_RouteAppendPoint(WGL_PATH_WAYPOINT_X[index], WGL_PATH_WAYPOINT_Y[index])
        set index = index + 1
    endloop
endfunction

function WGL_RouteTruncatePath takes real maxDistance returns nothing
    local integer index = 1
    local integer count = WGL_ROUTE_PATH_COUNT
    local real accumulated = 0.0
    local real x1
    local real y1
    local real x2
    local real y2
    local real dx
    local real dy
    local real segmentLength
    local real ratio
    if count <= 1 or maxDistance <= 0.5 or WGL_ROUTE_PATH_LENGTH <= maxDistance + 0.5 then
        return
    endif
    loop
        exitwhen index >= count
        set x1 = WGL_ROUTE_PATH_X[index - 1]
        set y1 = WGL_ROUTE_PATH_Y[index - 1]
        set x2 = WGL_ROUTE_PATH_X[index]
        set y2 = WGL_ROUTE_PATH_Y[index]
        set dx = x2 - x1
        set dy = y2 - y1
        set segmentLength = SquareRoot(dx * dx + dy * dy)
        if accumulated + segmentLength >= maxDistance then
            set ratio = (maxDistance - accumulated) / segmentLength
            set WGL_ROUTE_PATH_X[index] = x1 + dx * ratio
            set WGL_ROUTE_PATH_Y[index] = y1 + dy * ratio
            set WGL_ROUTE_PATH_COUNT = index + 1
            set WGL_ROUTE_PATH_LENGTH = maxDistance
            return
        endif
        set accumulated = accumulated + segmentLength
        set index = index + 1
    endloop
endfunction

function WGL_RouteContinuationAngle takes real targetX, real targetY, real fallbackAngle returns real
    local integer lastIndex = WGL_PATH_WAYPOINT_COUNT - 1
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
    if RAbsBJ(WGL_PATH_WAYPOINT_X[lastIndex] - targetX) <= 1.0 and RAbsBJ(WGL_PATH_WAYPOINT_Y[lastIndex] - targetY) <= 1.0 then
        set lastIndex = lastIndex - 1
    endif
    if lastIndex < 1 then
        return fallbackAngle
    endif
    set anchorX = WGL_PATH_WAYPOINT_X[lastIndex]
    set anchorY = WGL_PATH_WAYPOINT_Y[lastIndex]
    set index = lastIndex - 1
    loop
        exitwhen index < 0
        set candidateX = WGL_PATH_WAYPOINT_X[index]
        set candidateY = WGL_PATH_WAYPOINT_Y[index]
        set dx = anchorX - candidateX
        set dy = anchorY - candidateY
        set segmentDistance = SquareRoot(dx * dx + dy * dy)
        if segmentDistance > 0.5 and accumulated + segmentDistance >= WGL_ROUTE_TANGENT_LOOKBACK then
            set ratio = (WGL_ROUTE_TANGENT_LOOKBACK - accumulated) / segmentDistance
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

function WGL_TerrainPointClear takes real x, real y returns boolean
    return not IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY)
endfunction

function WGL_PathingPointClear takes real x, real y returns boolean
    if not WGL_TerrainPointClear(x, y) then
        return false
    endif
    return not WGL_BuildingPointBlocked(x, y)
endfunction

function WGL_RoutePointClear takes real x, real y returns boolean
    if not WGL_PathingPointClear(x, y) then
        return false
    endif
    return not WGL_TreeBlocksPoint(x, y)
endfunction

function WGL_PathingGridCellClear takes integer gridX, integer gridY returns boolean
    local real x = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    local real y = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    return WGL_PathingPointClear(x, y)
endfunction

function WGL_RouteGridCellClear takes integer gridX, integer gridY returns boolean
    local real x = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    local real y = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    return WGL_RoutePointClear(x, y)
endfunction

function WGL_PathingSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real cellSize = I2R(WGL_PATH_CELL_SIZE)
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
        return WGL_PathingPointClear(x1, y1)
    endif
    if not WGL_PathingPointClear(x2, y2) then
        return false
    endif
    set gridX = WGL_PathFloor(x1 / cellSize)
    set gridY = WGL_PathFloor(y1 / cellSize)
    set endGridX = WGL_PathFloor(x2 / cellSize)
    set endGridY = WGL_PathFloor(y2 / cellSize)
    if dx > 0.0 then
        set stepX = 1
        set tMaxX = (I2R((gridX + 1) * WGL_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = cellSize / dx
    elseif dx < 0.0 then
        set stepX = -1
        set tMaxX = (I2R(gridX * WGL_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = -cellSize / dx
    endif
    if dy > 0.0 then
        set stepY = 1
        set tMaxY = (I2R((gridY + 1) * WGL_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = cellSize / dy
    elseif dy < 0.0 then
        set stepY = -1
        set tMaxY = (I2R(gridY * WGL_PATH_CELL_SIZE) - y1) / dy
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
            if stepX != 0 and not WGL_PathingGridCellClear(gridX + stepX, gridY) then
                return false
            endif
            if stepY != 0 and not WGL_PathingGridCellClear(gridX, gridY + stepY) then
                return false
            endif
            set gridX = gridX + stepX
            set gridY = gridY + stepY
            set tMaxX = tMaxX + tDeltaX
            set tMaxY = tMaxY + tDeltaY
        endif
        if not WGL_PathingGridCellClear(gridX, gridY) then
            return false
        endif
        set index = index + 1
    endloop
    return false
endfunction

function WGL_HuntingLandingPointClear takes unit caster, real x, real y, boolean ignoreTrees returns boolean
    local real clearance
    local integer index = 0
    local real angle
    local real sampleX
    local real sampleY
    if not RectContainsCoords(bj_mapInitialPlayableArea, x, y) then
        return false
    endif
    if not WGL_PathingPointClear(x, y) then
        return false
    endif
    if not ignoreTrees and WGL_TreeBlocksPoint(x, y) then
        return false
    endif
    set clearance = BlzGetUnitCollisionSize(caster)
    if clearance < 0.0 then
        set clearance = 0.0
    endif
    set clearance = clearance + WGL_HUNTING_LANDING_CLEARANCE
    loop
        exitwhen index >= 8
        set angle = I2R(index) * bj_PI * 0.25
        set sampleX = x + Cos(angle) * clearance
        set sampleY = y + Sin(angle) * clearance
        if not RectContainsCoords(bj_mapInitialPlayableArea, sampleX, sampleY) then
            return false
        endif
        if not WGL_PathingPointClear(sampleX, sampleY) then
            return false
        endif
        if not ignoreTrees and WGL_TreeBlocksPoint(sampleX, sampleY) then
            return false
        endif
        set index = index + 1
    endloop
    return true
endfunction

function WGL_HuntingLandingCandidateValid takes unit caster, real startX, real startY, real candidateX, real candidateY, real maxDistance, boolean ignoreTrees returns boolean
    local real dx = candidateX - startX
    local real dy = candidateY - startY
    if dx * dx + dy * dy > (maxDistance + 0.5) * (maxDistance + 0.5) then
        return false
    endif
    return WGL_HuntingLandingPointClear(caster, candidateX, candidateY, ignoreTrees)
endfunction

function WGL_TryOptimizeHuntingLanding takes unit caster, real startX, real startY, real targetX, real targetY, real maxDistance, boolean ignoreTrees returns boolean
    local real backAngle
    local real candidateAngle
    local real candidateRadius = WGL_HUNTING_LANDING_BACKOFF_STEP
    local real candidateX
    local real candidateY
    local integer index = 0
    set WGL_HUNTING_SAFE_LANDING_X = targetX
    set WGL_HUNTING_SAFE_LANDING_Y = targetY
    if WGL_HuntingLandingPointClear(caster, targetX, targetY, ignoreTrees) then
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
        if WGL_HuntingLandingCandidateValid(caster, startX, startY, candidateX, candidateY, maxDistance, ignoreTrees) then
            set WGL_HUNTING_SAFE_LANDING_X = candidateX
            set WGL_HUNTING_SAFE_LANDING_Y = candidateY
            return true
        endif
        set candidateRadius = candidateRadius + WGL_HUNTING_LANDING_BACKOFF_STEP
        set index = index + 1
    endloop
    set candidateRadius = WGL_HUNTING_LANDING_MAX_OFFSET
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
        if WGL_HuntingLandingCandidateValid(caster, startX, startY, candidateX, candidateY, maxDistance, ignoreTrees) then
            set WGL_HUNTING_SAFE_LANDING_X = candidateX
            set WGL_HUNTING_SAFE_LANDING_Y = candidateY
            return true
        endif
        set index = index + 1
    endloop
    return false
endfunction

function WGL_HuntingEndpointPointClear takes unit caster, real x, real y, boolean ignoreTrees returns boolean
    local real clearance
    local integer index = 0
    local real angle
    local real sampleX
    local real sampleY
    if not RectContainsCoords(bj_mapInitialPlayableArea, x, y) then
        return false
    endif
    if not WGL_PathingPointClear(x, y) then
        return false
    endif
    if not ignoreTrees and WGL_TreeBlocksPoint(x, y) then
        return false
    endif
    set clearance = BlzGetUnitCollisionSize(caster)
    if clearance < 0.0 then
        set clearance = 0.0
    endif
    set clearance = clearance + WGL_HUNTING_ENDPOINT_CLEARANCE
    loop
        exitwhen index >= WGL_HUNTING_ENDPOINT_DIRECTIONS
        set angle = I2R(index) * bj_PI * 2.0 / I2R(WGL_HUNTING_ENDPOINT_DIRECTIONS)
        set sampleX = x + Cos(angle) * clearance
        set sampleY = y + Sin(angle) * clearance
        if not RectContainsCoords(bj_mapInitialPlayableArea, sampleX, sampleY) then
            return false
        endif
        if not WGL_PathingPointClear(sampleX, sampleY) then
            return false
        endif
        if not ignoreTrees and WGL_TreeBlocksPoint(sampleX, sampleY) then
            return false
        endif
        set index = index + 1
    endloop
    return true
endfunction

function WGL_RouteSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
    if not WGL_PathingSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    return WGL_TreeSegmentClear(x1, y1, x2, y2)
endfunction

function WGL_RouteSafeLength takes real x1, real y1, real angle, real maxDistance returns real
    local real dx = Cos(angle) * maxDistance
    local real dy = Sin(angle) * maxDistance
    local real low = 0.0
    local real high = maxDistance
    local real mid
    local integer index = 0
    if maxDistance <= 0.5 then
        return 0.0
    endif
    if WGL_RouteSegmentClear(x1, y1, x1 + dx, y1 + dy) then
        return maxDistance
    endif
    loop
        exitwhen index >= 7
        set mid = (low + high) * 0.5
        if WGL_RouteSegmentClear(x1, y1, x1 + dx * mid / maxDistance, y1 + dy * mid / maxDistance) then
            set low = mid
        else
            set high = mid
        endif
        set index = index + 1
    endloop
    return low
endfunction

function WGL_EdgeAngleOffset takes integer index returns real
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

function WGL_RouteAppendEdgeContinuation takes real startX, real startY, real startAngle, real remaining returns integer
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
        exitwhen legs >= WGL_EDGE_CONTINUATION_MAX_LEGS or remaining <= WGL_EDGE_CONTINUATION_MIN_LEG
        set legLength = RMinBJ(WGL_EDGE_CONTINUATION_LEG_LENGTH, remaining)
        set bestIndex = -1
        set bestSide = 0
        set bestUsable = 0.0
        set bestOffset = headingOffset
        set bestScore = -1000000000.0
        set candidateIndex = 0
        loop
            exitwhen candidateIndex >= 7
            set offset = WGL_EdgeAngleOffset(candidateIndex)
            if lockedSide == 0 or RAbsBJ(offset - headingOffset) <= 0.0001 or (offset > 0.0 and lockedSide > 0 and offset > headingOffset) or (offset < 0.0 and lockedSide < 0 and offset < headingOffset) then
                set candidateAngle = baseAngle + offset
                set safeLength = WGL_RouteSafeLength(currentX, currentY, candidateAngle, legLength)
                if safeLength >= legLength then
                    set usableLength = legLength
                else
                    set usableLength = RMaxBJ(0.0, safeLength - WGL_EDGE_CONTINUATION_CLEARANCE)
                endif
                if usableLength >= WGL_EDGE_CONTINUATION_MIN_LEG and usableLength <= remaining then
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
            set WGL_PLAN_EXIT_ANGLE = baseAngle + headingOffset
            return legs
        endif
        set currentX = currentX + bestUsable * Cos(bestAngle)
        set currentY = currentY + bestUsable * Sin(bestAngle)
        call WGL_RouteAppendPoint(currentX, currentY)
        set remaining = remaining - bestUsable
        set headingOffset = bestOffset
        if lockedSide == 0 and bestSide != 0 then
            set lockedSide = bestSide
        endif
        set legs = legs + 1
    endloop
    set WGL_PLAN_EXIT_ANGLE = baseAngle + headingOffset
    return legs
endfunction

function WGL_PathSimplifyWaypoints takes integer count returns integer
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
        set WGL_PATH_LENGTH = 0.0
        set WGL_PATH_WAYPOINT_COUNT = count
        return count
    endif
    set anchorX = WGL_PATH_WAYPOINT_X[0]
    set anchorY = WGL_PATH_WAYPOINT_Y[0]
    loop
        exitwhen readIndex >= count - 1
        set farthest = readIndex + 1
        set endpointX = WGL_PATH_WAYPOINT_X[farthest]
        set endpointY = WGL_PATH_WAYPOINT_Y[farthest]
        set candidate = readIndex + 2
        loop
            exitwhen candidate >= count
            set candidateX = WGL_PATH_WAYPOINT_X[candidate]
            set candidateY = WGL_PATH_WAYPOINT_Y[candidate]
            if WGL_RouteSegmentClear(anchorX, anchorY, candidateX, candidateY) then
                set farthest = candidate
                set endpointX = candidateX
                set endpointY = candidateY
                set candidate = candidate + 1
            else
                set candidate = count
            endif
        endloop
        set WGL_PATH_WAYPOINT_X[outCount] = endpointX
        set WGL_PATH_WAYPOINT_Y[outCount] = endpointY
        set dx = endpointX - anchorX
        set dy = endpointY - anchorY
        set segmentDistance = SquareRoot(dx * dx + dy * dy)
        set pathLength = pathLength + segmentDistance
        set anchorX = endpointX
        set anchorY = endpointY
        set readIndex = farthest
        set outCount = outCount + 1
    endloop
    set WGL_PATH_LENGTH = pathLength
    set WGL_PATH_WAYPOINT_COUNT = outCount
    return outCount
endfunction

function WGL_PathAbs takes integer value returns integer
    if value < 0 then
        return -value
    endif
    return value
endfunction

function WGL_PathIndex takes integer gridX, integer gridY returns integer
    return (gridY - WGL_PATH_MIN_Y) * WGL_PATH_WIDTH + (gridX - WGL_PATH_MIN_X)
endfunction

function WGL_PathEnsureCell takes integer index returns nothing
    if WGL_PATH_STAMP[index] != WGL_PATH_SEARCH_STAMP then
        set WGL_PATH_STAMP[index] = WGL_PATH_SEARCH_STAMP
        set WGL_PATH_G[index] = 999999
        set WGL_PATH_PARENT[index] = -1
        set WGL_PATH_STATE[index] = 0
        set WGL_PATH_PASSABLE[index] = -1
    endif
endfunction

function WGL_PathNextSearchStamp takes nothing returns nothing
    set WGL_PATH_SEARCH_STAMP = WGL_PATH_SEARCH_STAMP + 1
    if WGL_PATH_SEARCH_STAMP <= 0 then
        set WGL_PATH_SEARCH_STAMP = 1
    endif
endfunction

function WGL_PathCellPassable takes integer gridX, integer gridY returns boolean
    local integer idx
    local real worldX
    local real worldY
    if gridX < WGL_PATH_MIN_X or gridX >= WGL_PATH_MIN_X + WGL_PATH_WIDTH then
        return false
    endif
    if gridY < WGL_PATH_MIN_Y or gridY >= WGL_PATH_MIN_Y + WGL_PATH_HEIGHT then
        return false
    endif
    set idx = WGL_PathIndex(gridX, gridY)
    call WGL_PathEnsureCell(idx)
    if WGL_PATH_PASSABLE[idx] >= 0 then
        return WGL_PATH_PASSABLE[idx] == 1
    endif
    set worldX = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set worldY = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    if WGL_TerrainPointClear(worldX, worldY) and not WGL_TreeBlocksPoint(worldX, worldY) and not WGL_BuildingPointBlocked(worldX, worldY) then
        set WGL_PATH_PASSABLE[idx] = 1
        return true
    endif
    set WGL_PATH_PASSABLE[idx] = 0
    return false
endfunction

function WGL_PathHeuristic takes integer gridX, integer gridY returns integer
    local integer dx = WGL_PathAbs(WGL_PATH_GOAL_X - gridX)
    local integer dy = WGL_PathAbs(WGL_PATH_GOAL_Y - gridY)
    if dx > dy then
        return 10 * dy + 14 * (dx - dy)
    endif
    return 10 * dx + 14 * (dy - dx)
endfunction

function WGL_PathHeapPush takes integer nodeId, integer score returns nothing
    local integer index
    local integer parent
    if WGL_PATH_HEAP_SIZE >= WGL_PATH_HEAP_CAP then
        return
    endif
    set WGL_PATH_HEAP_SIZE = WGL_PATH_HEAP_SIZE + 1
    set index = WGL_PATH_HEAP_SIZE
    loop
        exitwhen index <= 1
        set parent = index / 2
        exitwhen WGL_PATH_HEAP_F[parent] <= score
        set WGL_PATH_HEAP_NODE[index] = WGL_PATH_HEAP_NODE[parent]
        set WGL_PATH_HEAP_F[index] = WGL_PATH_HEAP_F[parent]
        set index = parent
    endloop
    set WGL_PATH_HEAP_NODE[index] = nodeId
    set WGL_PATH_HEAP_F[index] = score
endfunction

function WGL_PathHeapPop takes nothing returns integer
    local integer result = WGL_PATH_HEAP_NODE[1]
    local integer lastNode = WGL_PATH_HEAP_NODE[WGL_PATH_HEAP_SIZE]
    local integer lastScore = WGL_PATH_HEAP_F[WGL_PATH_HEAP_SIZE]
    local integer index = 1
    local integer child
    set WGL_PATH_HEAP_SIZE = WGL_PATH_HEAP_SIZE - 1
    if WGL_PATH_HEAP_SIZE <= 0 then
        return result
    endif
    loop
        set child = index * 2
        exitwhen child > WGL_PATH_HEAP_SIZE
        if child + 1 <= WGL_PATH_HEAP_SIZE and WGL_PATH_HEAP_F[child + 1] < WGL_PATH_HEAP_F[child] then
            set child = child + 1
        endif
        exitwhen WGL_PATH_HEAP_F[child] >= lastScore
        set WGL_PATH_HEAP_NODE[index] = WGL_PATH_HEAP_NODE[child]
        set WGL_PATH_HEAP_F[index] = WGL_PATH_HEAP_F[child]
        set index = child
    endloop
    set WGL_PATH_HEAP_NODE[index] = lastNode
    set WGL_PATH_HEAP_F[index] = lastScore
    return result
endfunction

function WGL_PathBudgetedLimit takes integer requested returns integer
    if requested > WGL_ROUTE_PLAN_NODES_LEFT then
        return WGL_ROUTE_PLAN_NODES_LEFT
    endif
    return requested
endfunction

function WGL_PathConsumeNodes takes integer explored returns nothing
    set WGL_ROUTE_PLAN_NODES_LEFT = WGL_ROUTE_PLAN_NODES_LEFT - explored
    if WGL_ROUTE_PLAN_NODES_LEFT < 0 then
        set WGL_ROUTE_PLAN_NODES_LEFT = 0
    endif
endfunction

function WGL_PathFallbackStartNode takes integer startGridX, integer startGridY, real startX, real startY returns integer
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
        set nextX = startGridX + WGL_PATH_DIR_X[direction]
        set nextY = startGridY + WGL_PATH_DIR_Y[direction]
        if WGL_PathCellPassable(nextX, nextY) then
            set nextCenterX = I2R(nextX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
            set nextCenterY = I2R(nextY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
            set nextDistanceSq = (nextCenterX - startX) * (nextCenterX - startX) + (nextCenterY - startY) * (nextCenterY - startY)
            if nextDistanceSq < fallbackDistanceSq then
                set fallbackDistanceSq = nextDistanceSq
                set fallbackNode = WGL_PathIndex(nextX, nextY)
            endif
            if not WGL_BuildingPointBlocked(nextCenterX, nextCenterY) and nextDistanceSq < preferredDistanceSq then
                set preferredDistanceSq = nextDistanceSq
                set preferredNode = WGL_PathIndex(nextX, nextY)
            endif
        endif
        set direction = direction + 1
    endloop
    if preferredNode >= 0 then
        return preferredNode
    endif
    return fallbackNode
endfunction

function WGL_AStarInitDirections takes nothing returns nothing
    set WGL_PATH_DIR_X[0] = 1
    set WGL_PATH_DIR_Y[0] = 0
    set WGL_PATH_DIR_COST[0] = 10
    set WGL_PATH_DIR_X[1] = 1
    set WGL_PATH_DIR_Y[1] = 1
    set WGL_PATH_DIR_COST[1] = 14
    set WGL_PATH_DIR_X[2] = 0
    set WGL_PATH_DIR_Y[2] = 1
    set WGL_PATH_DIR_COST[2] = 10
    set WGL_PATH_DIR_X[3] = -1
    set WGL_PATH_DIR_Y[3] = 1
    set WGL_PATH_DIR_COST[3] = 14
    set WGL_PATH_DIR_X[4] = -1
    set WGL_PATH_DIR_Y[4] = 0
    set WGL_PATH_DIR_COST[4] = 10
    set WGL_PATH_DIR_X[5] = -1
    set WGL_PATH_DIR_Y[5] = -1
    set WGL_PATH_DIR_COST[5] = 14
    set WGL_PATH_DIR_X[6] = 0
    set WGL_PATH_DIR_Y[6] = -1
    set WGL_PATH_DIR_COST[6] = 10
    set WGL_PATH_DIR_X[7] = 1
    set WGL_PATH_DIR_Y[7] = -1
    set WGL_PATH_DIR_COST[7] = 14
endfunction

function WGL_AStarHeuristic takes integer gridX, integer gridY returns integer
    return WGL_PathHeuristic(gridX, gridY)
endfunction

function WGL_AStarTrackFallback takes integer gridX, integer gridY returns nothing
    local integer dx = gridX - WGL_ASTAR_CLICK_GRID_X
    local integer dy = gridY - WGL_ASTAR_CLICK_GRID_Y
    local real worldX
    local real worldY
    local real clickDx
    local real clickDy
    local real distanceSq
    set worldX = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set worldY = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set clickDx = worldX - WGL_ASTAR_CLICK_X
    set clickDy = worldY - WGL_ASTAR_CLICK_Y
    set distanceSq = clickDx * clickDx + clickDy * clickDy
    if distanceSq < WGL_ASTAR_PARTIAL_DISTANCE_SQ then
        set WGL_ASTAR_PARTIAL_DISTANCE_SQ = distanceSq
        set WGL_ASTAR_PARTIAL_NODE = WGL_PathIndex(gridX, gridY)
    endif
    if GetTerrainCliffLevel(worldX, worldY) != WGL_ASTAR_CLICK_LAYER then
        return
    endif
    if dx * dx + dy * dy > WGL_PATH_FALLBACK_GOAL_CELLS * WGL_PATH_FALLBACK_GOAL_CELLS then
        return
    endif
    if distanceSq < WGL_ASTAR_FALLBACK_DISTANCE then
        set WGL_ASTAR_FALLBACK_DISTANCE = distanceSq
        set WGL_ASTAR_FALLBACK_NODE = WGL_PathIndex(gridX, gridY)
    endif
endfunction

function WGL_AStarFallbackReady takes integer explored returns boolean
    local real earlyDistance
    if WGL_ASTAR_FALLBACK_NODE < 0 then
        return false
    endif
    set earlyDistance = WGL_PATH_FALLBACK_EARLY_DISTANCE
    if WGL_ASTAR_FALLBACK_DISTANCE > earlyDistance * earlyDistance then
        return false
    endif
    if WGL_ASTAR_CURRENT_MARGIN >= WGL_PATH_RETRY2_BOUND_MARGIN then
        return explored >= WGL_PATH_FALLBACK_EARLY_NODES
    endif
    if WGL_ASTAR_CURRENT_MARGIN >= WGL_PATH_RETRY_BOUND_MARGIN then
        return explored >= WGL_PATH_RETRY_FALLBACK_EARLY_NODES
    endif
    return false
endfunction

function WGL_AStarChooseOuterMargin takes integer startGridX, integer startGridY, integer goalGridX, integer goalGridY, integer requested returns integer
    local integer margin = requested
    local integer diffX = WGL_PathAbs(goalGridX - startGridX)
    local integer diffY = WGL_PathAbs(goalGridY - startGridY)
    local integer width
    local integer height
    loop
        exitwhen margin < 0
        set width = diffX + margin * 2 + 1
        set height = diffY + margin * 2 + 1
        if width * height <= WGL_PATH_MAX_CELLS then
            return margin
        endif
        set margin = margin - 1
    endloop
    return -1
endfunction

function WGL_AStarMinGrid takes integer a, integer b returns integer
    if a < b then
        return a
    endif
    return b
endfunction

function WGL_AStarMaxGrid takes integer a, integer b returns integer
    if a > b then
        return a
    endif
    return b
endfunction

function WGL_AStarApplyLogicalBounds takes integer startGridX, integer startGridY, integer goalGridX, integer goalGridY, integer margin returns nothing
    if startGridX < goalGridX then
        set WGL_ASTAR_BOUND_MIN_X = startGridX - margin
        set WGL_ASTAR_BOUND_MAX_X = goalGridX + margin
    else
        set WGL_ASTAR_BOUND_MIN_X = goalGridX - margin
        set WGL_ASTAR_BOUND_MAX_X = startGridX + margin
    endif
    if startGridY < goalGridY then
        set WGL_ASTAR_BOUND_MIN_Y = startGridY - margin
        set WGL_ASTAR_BOUND_MAX_Y = goalGridY + margin
    else
        set WGL_ASTAR_BOUND_MIN_Y = goalGridY - margin
        set WGL_ASTAR_BOUND_MAX_Y = startGridY + margin
    endif
    if WGL_ASTAR_BOUND_MIN_X < WGL_ASTAR_OUTER_MIN_X then
        set WGL_ASTAR_BOUND_MIN_X = WGL_ASTAR_OUTER_MIN_X
    endif
    if WGL_ASTAR_BOUND_MAX_X > WGL_ASTAR_OUTER_MAX_X then
        set WGL_ASTAR_BOUND_MAX_X = WGL_ASTAR_OUTER_MAX_X
    endif
    if WGL_ASTAR_BOUND_MIN_Y < WGL_ASTAR_OUTER_MIN_Y then
        set WGL_ASTAR_BOUND_MIN_Y = WGL_ASTAR_OUTER_MIN_Y
    endif
    if WGL_ASTAR_BOUND_MAX_Y > WGL_ASTAR_OUTER_MAX_Y then
        set WGL_ASTAR_BOUND_MAX_Y = WGL_ASTAR_OUTER_MAX_Y
    endif
    set WGL_ASTAR_CURRENT_MARGIN = margin
endfunction

function WGL_AStarSelectSnappedGoal takes real targetX, real targetY, integer snapRadius returns boolean
    local integer centerGridX = WGL_PathFloor(targetX / I2R(WGL_PATH_CELL_SIZE))
    local integer centerGridY = WGL_PathFloor(targetY / I2R(WGL_PATH_CELL_SIZE))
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
                if WGL_PathCellPassable(gridX, gridY) then
                    set worldX = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
                    set worldY = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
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
    set WGL_ASTAR_GOAL_GRID_X = bestGridX
    set WGL_ASTAR_GOAL_GRID_Y = bestGridY
    set WGL_ASTAR_TARGET_X = I2R(bestGridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set WGL_ASTAR_TARGET_Y = I2R(bestGridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    return true
endfunction

function WGL_AStarFinishInitialization takes nothing returns nothing
    local integer goalGridX = WGL_ASTAR_GOAL_GRID_X
    local integer goalGridY = WGL_ASTAR_GOAL_GRID_Y
    local integer startGridX = WGL_ASTAR_START_GRID_X
    local integer startGridY = WGL_ASTAR_START_GRID_Y
    local integer snapRadius = WGL_ASTAR_REQUEST_SNAP_RADIUS
    local integer startNode = -1
    local integer goalNode
    call WGL_AStarInitDirections()
    if WGL_ASTAR_TARGET_BLOCKED or not WGL_PathCellPassable(goalGridX, goalGridY) then
        if snapRadius <= 0 then
            set WGL_PATH_FAILURE = 3
            set WGL_ASTAR_STATUS = 2
            return
        endif
        if not WGL_AStarSelectSnappedGoal(WGL_ASTAR_CLICK_X, WGL_ASTAR_CLICK_Y, snapRadius) then
            set WGL_PATH_FAILURE = 3
            set WGL_ASTAR_STATUS = 2
            return
        endif
        set goalGridX = WGL_ASTAR_GOAL_GRID_X
        set goalGridY = WGL_ASTAR_GOAL_GRID_Y
        set WGL_ASTAR_SNAP_RADIUS = snapRadius
    endif
    call WGL_AStarApplyLogicalBounds(startGridX, startGridY, goalGridX, goalGridY, WGL_PATH_BOUND_MARGIN)
    set WGL_PATH_GOAL_X = goalGridX
    set WGL_PATH_GOAL_Y = goalGridY
    set goalNode = WGL_PathIndex(goalGridX, goalGridY)
    call WGL_PathEnsureCell(goalNode)
    if WGL_PathCellPassable(startGridX, startGridY) then
        set startNode = WGL_PathIndex(startGridX, startGridY)
    else
        set startNode = WGL_PathFallbackStartNode(startGridX, startGridY, WGL_ASTAR_START_X, WGL_ASTAR_START_Y)
    endif
    if startNode < 0 then
        set WGL_PATH_FAILURE = 4
        set WGL_ASTAR_STATUS = 2
        return
    endif
    call WGL_PathEnsureCell(startNode)
    set WGL_ASTAR_START_NODE = startNode
    set WGL_ASTAR_GOAL_NODE = goalNode
    set WGL_PATH_HEAP_SIZE = 0
    set WGL_PATH_G[startNode] = 0
    set WGL_PATH_PARENT[startNode] = -1
    set WGL_PATH_STATE[startNode] = 1
    call WGL_PathHeapPush(startNode, WGL_AStarHeuristic(startGridX, startGridY))
    set WGL_ASTAR_STATUS = 0
endfunction

// Resumable A*: Begin selects a fixed goal and lazy-initializes state, Step
// expands at most sliceNodes and widens bounds on demand, and Finalize
// reconstructs waypoints after the goal is found.
function WGL_AStarBeginExact takes real startX, real startY, real targetX, real targetY, integer boundMargin, integer snapRadius, integer maxNodes returns nothing
    local integer startGridX = WGL_PathFloor(startX / I2R(WGL_PATH_CELL_SIZE))
    local integer startGridY = WGL_PathFloor(startY / I2R(WGL_PATH_CELL_SIZE))
    local integer goalGridX = WGL_PathFloor(targetX / I2R(WGL_PATH_CELL_SIZE))
    local integer goalGridY = WGL_PathFloor(targetY / I2R(WGL_PATH_CELL_SIZE))
    local integer outerRequest
    local integer outerMargin
    local real segmentDistance
    local boolean targetTerrainBlocked
    if boundMargin < WGL_PATH_BOUND_MARGIN then
        set boundMargin = WGL_PATH_BOUND_MARGIN
    endif
    set outerRequest = boundMargin
    if snapRadius > outerRequest then
        set outerRequest = snapRadius
    endif
    if WGL_PATH_RETRY2_BOUND_MARGIN > outerRequest then
        set outerRequest = WGL_PATH_RETRY2_BOUND_MARGIN
    endif
    set outerMargin = WGL_AStarChooseOuterMargin(startGridX, startGridY, goalGridX, goalGridY, outerRequest)
    if outerMargin < 0 then
        set WGL_PATH_FAILURE = 2
        set WGL_ASTAR_STATUS = 2
        return
    endif
    set WGL_ASTAR_OUTER_MARGIN = outerMargin
    set WGL_ASTAR_OUTER_MIN_X = WGL_AStarMinGrid(startGridX, goalGridX) - outerMargin
    set WGL_ASTAR_OUTER_MAX_X = WGL_AStarMaxGrid(startGridX, goalGridX) + outerMargin
    set WGL_ASTAR_OUTER_MIN_Y = WGL_AStarMinGrid(startGridY, goalGridY) - outerMargin
    set WGL_ASTAR_OUTER_MAX_Y = WGL_AStarMaxGrid(startGridY, goalGridY) + outerMargin
    set WGL_PATH_MIN_X = WGL_ASTAR_OUTER_MIN_X
    set WGL_PATH_MIN_Y = WGL_ASTAR_OUTER_MIN_Y
    set WGL_PATH_WIDTH = WGL_ASTAR_OUTER_MAX_X - WGL_ASTAR_OUTER_MIN_X + 1
    set WGL_PATH_HEIGHT = WGL_ASTAR_OUTER_MAX_Y - WGL_ASTAR_OUTER_MIN_Y + 1
    if WGL_PATH_WIDTH * WGL_PATH_HEIGHT > WGL_PATH_MAX_CELLS then
        set WGL_PATH_FAILURE = 2
        set WGL_ASTAR_STATUS = 2
        return
    endif
    call WGL_PathNextSearchStamp()
    set WGL_ASTAR_STATUS = 0
    set WGL_ASTAR_EXPLORED = 0
    set WGL_ASTAR_MAX_NODES = maxNodes
    set WGL_ASTAR_EXPANSION_COUNT = 0
    set WGL_ASTAR_START_X = startX
    set WGL_ASTAR_START_Y = startY
    set WGL_ASTAR_TARGET_X = targetX
    set WGL_ASTAR_TARGET_Y = targetY
    set WGL_ASTAR_START_GRID_X = startGridX
    set WGL_ASTAR_START_GRID_Y = startGridY
    set WGL_ASTAR_CLICK_X = targetX
    set WGL_ASTAR_CLICK_Y = targetY
    set WGL_ASTAR_CLICK_GRID_X = goalGridX
    set WGL_ASTAR_CLICK_GRID_Y = goalGridY
    set WGL_ASTAR_CLICK_LAYER = GetTerrainCliffLevel(targetX, targetY)
    set WGL_ASTAR_FALLBACK_DISTANCE = 999999999.0
    set WGL_ASTAR_FALLBACK_NODE = -1
    set WGL_ASTAR_PARTIAL_DISTANCE_SQ = 999999999.0
    set WGL_ASTAR_PARTIAL_NODE = -1
    set WGL_ASTAR_START_CLICK_DISTANCE = SquareRoot((targetX - startX) * (targetX - startX) + (targetY - startY) * (targetY - startY))
    set WGL_ASTAR_GOAL_GRID_X = goalGridX
    set WGL_ASTAR_GOAL_GRID_Y = goalGridY
    set WGL_ASTAR_SNAP_RADIUS = 0
    set WGL_ASTAR_REQUEST_SNAP_RADIUS = snapRadius
    set WGL_ASTAR_START_NODE = -1
    set WGL_ASTAR_GOAL_NODE = -1
    set WGL_PATH_FAILURE = 0
    set WGL_PATH_EXPLORED = 0
    set WGL_PATH_LENGTH = 0.0
    set WGL_PATH_WAYPOINT_COUNT = 0
    set WGL_PLAN_OWNER = 1
    set targetTerrainBlocked = IsTerrainPathable(targetX, targetY, PATHING_TYPE_WALKABILITY)
    set WGL_ASTAR_TARGET_BLOCKED = targetTerrainBlocked
    set segmentDistance = SquareRoot((targetX - startX) * (targetX - startX) + (targetY - startY) * (targetY - startY))
    if not targetTerrainBlocked and WGL_RouteSegmentClear(startX, startY, targetX, targetY) then
        set WGL_PATH_MIN_X = startGridX
        set WGL_PATH_MIN_Y = startGridY
        set WGL_PATH_WIDTH = 1
        set WGL_PATH_HEIGHT = 1
        set WGL_PATH_LENGTH = segmentDistance
        set WGL_PATH_WAYPOINT_X[0] = startX
        set WGL_PATH_WAYPOINT_Y[0] = startY
        if segmentDistance > 0.5 then
            set WGL_PATH_WAYPOINT_X[1] = targetX
            set WGL_PATH_WAYPOINT_Y[1] = targetY
            set WGL_PATH_WAYPOINT_COUNT = 2
        else
            set WGL_PATH_WAYPOINT_COUNT = 1
        endif
        set WGL_ASTAR_STATUS = 1
        return
    endif
    call WGL_AStarFinishInitialization()
endfunction

function WGL_AStarNeighborPassable takes integer gridX, integer gridY returns boolean
    if gridX < WGL_ASTAR_BOUND_MIN_X or gridX > WGL_ASTAR_BOUND_MAX_X or gridY < WGL_ASTAR_BOUND_MIN_Y or gridY > WGL_ASTAR_BOUND_MAX_Y then
        return false
    endif
    return WGL_PathCellPassable(gridX, gridY)
endfunction

function WGL_AStarRelaxNeighbors takes integer current, integer currentX, integer currentY returns nothing
    local integer direction = 0
    local integer dirX
    local integer dirY
    local integer dirCost
    local integer nextX
    local integer nextY
    local integer nextIndex
    local integer tentative
    local boolean passEast = WGL_AStarNeighborPassable(currentX + 1, currentY)
    local boolean passWest = WGL_AStarNeighborPassable(currentX - 1, currentY)
    local boolean passNorth = WGL_AStarNeighborPassable(currentX, currentY + 1)
    local boolean passSouth = WGL_AStarNeighborPassable(currentX, currentY - 1)
    local boolean neighborPassable
    local boolean cornerBlocked
    loop
        exitwhen direction >= 8
        set dirX = WGL_PATH_DIR_X[direction]
        set dirY = WGL_PATH_DIR_Y[direction]
        set dirCost = WGL_PATH_DIR_COST[direction]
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
            set neighborPassable = WGL_AStarNeighborPassable(nextX, nextY)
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
                set nextIndex = WGL_PathIndex(nextX, nextY)
                call WGL_PathEnsureCell(nextIndex)
                set tentative = WGL_PATH_G[current] + dirCost
                if WGL_PATH_STATE[nextIndex] != 2 and tentative < WGL_PATH_G[nextIndex] then
                    set WGL_PATH_G[nextIndex] = tentative
                    set WGL_PATH_PARENT[nextIndex] = current
                    set WGL_PATH_STATE[nextIndex] = 1
                    call WGL_PathHeapPush(nextIndex, tentative + WGL_AStarHeuristic(nextX, nextY))
                endif
            endif
        endif
        set direction = direction + 1
    endloop
endfunction

function WGL_AStarExpandBounds takes nothing returns boolean
    local integer oldMinX = WGL_ASTAR_BOUND_MIN_X
    local integer oldMaxX = WGL_ASTAR_BOUND_MAX_X
    local integer oldMinY = WGL_ASTAR_BOUND_MIN_Y
    local integer oldMaxY = WGL_ASTAR_BOUND_MAX_Y
    local integer newMinX = oldMinX
    local integer newMaxX = oldMaxX
    local integer newMinY = oldMinY
    local integer newMaxY = oldMaxY
    local integer x
    local integer y
    local integer index
    local boolean expanded = false
    if oldMinX > WGL_ASTAR_OUTER_MIN_X then
        set newMinX = WGL_AStarMaxGrid(oldMinX - WGL_PATH_BOUND_MARGIN, WGL_ASTAR_OUTER_MIN_X)
        set expanded = true
    endif
    if oldMaxX < WGL_ASTAR_OUTER_MAX_X then
        set newMaxX = WGL_AStarMinGrid(oldMaxX + WGL_PATH_BOUND_MARGIN, WGL_ASTAR_OUTER_MAX_X)
        set expanded = true
    endif
    if oldMinY > WGL_ASTAR_OUTER_MIN_Y then
        set newMinY = WGL_AStarMaxGrid(oldMinY - WGL_PATH_BOUND_MARGIN, WGL_ASTAR_OUTER_MIN_Y)
        set expanded = true
    endif
    if oldMaxY < WGL_ASTAR_OUTER_MAX_Y then
        set newMaxY = WGL_AStarMinGrid(oldMaxY + WGL_PATH_BOUND_MARGIN, WGL_ASTAR_OUTER_MAX_Y)
        set expanded = true
    endif
    if not expanded then
        return false
    endif
    set WGL_ASTAR_BOUND_MIN_X = newMinX
    set WGL_ASTAR_BOUND_MAX_X = newMaxX
    set WGL_ASTAR_BOUND_MIN_Y = newMinY
    set WGL_ASTAR_BOUND_MAX_Y = newMaxY
    if WGL_ASTAR_CURRENT_MARGIN + WGL_PATH_BOUND_MARGIN > WGL_ASTAR_OUTER_MARGIN then
        set WGL_ASTAR_CURRENT_MARGIN = WGL_ASTAR_OUTER_MARGIN
    else
        set WGL_ASTAR_CURRENT_MARGIN = WGL_ASTAR_CURRENT_MARGIN + WGL_PATH_BOUND_MARGIN
    endif
    set WGL_ASTAR_EXPANSION_COUNT = WGL_ASTAR_EXPANSION_COUNT + 1
    set x = oldMinX
    loop
        exitwhen x > oldMaxX
        set index = WGL_PathIndex(x, oldMinY)
        call WGL_PathEnsureCell(index)
        if WGL_PATH_STATE[index] == 2 then
            call WGL_AStarRelaxNeighbors(index, x, oldMinY)
        endif
        if oldMaxY != oldMinY then
            set index = WGL_PathIndex(x, oldMaxY)
            call WGL_PathEnsureCell(index)
            if WGL_PATH_STATE[index] == 2 then
                call WGL_AStarRelaxNeighbors(index, x, oldMaxY)
            endif
        endif
        set x = x + 1
    endloop
    set y = oldMinY + 1
    loop
        exitwhen y >= oldMaxY
        set index = WGL_PathIndex(oldMinX, y)
        call WGL_PathEnsureCell(index)
        if WGL_PATH_STATE[index] == 2 then
            call WGL_AStarRelaxNeighbors(index, oldMinX, y)
        endif
        if oldMaxX != oldMinX then
            set index = WGL_PathIndex(oldMaxX, y)
            call WGL_PathEnsureCell(index)
            if WGL_PATH_STATE[index] == 2 then
                call WGL_AStarRelaxNeighbors(index, oldMaxX, y)
            endif
        endif
        set y = y + 1
    endloop
    call WGL_LogRoute("event=BOUND_EXPAND margin=" + I2S(WGL_ASTAR_CURRENT_MARGIN) + " grid=" + I2S(newMinX) + "," + I2S(newMinY) + " " + I2S(newMaxX - newMinX + 1) + "x" + I2S(newMaxY - newMinY + 1) + " explored=" + I2S(WGL_ASTAR_EXPLORED))
    return true
endfunction

function WGL_AStarStepExact takes integer sliceNodes returns integer
    local integer steps = 0
    local integer explored = WGL_ASTAR_EXPLORED
    local integer current
    local integer currentX
    local integer currentY
    local boolean found = false
    if WGL_ASTAR_STATUS != 0 then
        return WGL_ASTAR_STATUS
    endif
    loop
        exitwhen steps >= sliceNodes or WGL_PATH_HEAP_SIZE <= 0 or explored >= WGL_ASTAR_MAX_NODES or found
        set current = WGL_PathHeapPop()
        set steps = steps + 1
        call WGL_PathEnsureCell(current)
        if WGL_PATH_STATE[current] != 2 then
            set WGL_PATH_STATE[current] = 2
            set currentX = ModuloInteger(current, WGL_PATH_WIDTH) + WGL_PATH_MIN_X
            set currentY = current / WGL_PATH_WIDTH + WGL_PATH_MIN_Y
            call WGL_AStarTrackFallback(currentX, currentY)
            if current == WGL_ASTAR_GOAL_NODE then
                set found = true
            else
                set explored = explored + 1
                call WGL_AStarRelaxNeighbors(current, currentX, currentY)
            endif
        endif
    endloop
    set WGL_ASTAR_EXPLORED = explored
    set WGL_PATH_EXPLORED = explored
    if found then
        set WGL_ASTAR_STATUS = 3
        return 3
    endif
    if WGL_AStarFallbackReady(explored) then
        set WGL_ASTAR_STATUS = 4
        return 4
    endif
    if WGL_PATH_HEAP_SIZE <= 0 and explored < WGL_ASTAR_MAX_NODES and WGL_AStarExpandBounds() then
        return 0
    endif
    if WGL_PATH_HEAP_SIZE <= 0 or explored >= WGL_ASTAR_MAX_NODES then
        if explored >= WGL_ASTAR_MAX_NODES then
            set WGL_PATH_FAILURE = 9
        else
            set WGL_PATH_FAILURE = 5
        endif
        set WGL_ASTAR_STATUS = 2
        return 2
    endif
    return 0
endfunction

function WGL_AStarFinalizeExact takes nothing returns integer
    local integer current = WGL_ASTAR_GOAL_NODE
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
    if WGL_ASTAR_STATUS != 3 then
        set WGL_ASTAR_STATUS = 2
        return 0
    endif
    loop
        exitwhen current < 0 or count >= WGL_ASTAR_MAX_NODES
        call WGL_PathEnsureCell(current)
        set WGL_PATH_RESULT_X[count] = ModuloInteger(current, WGL_PATH_WIDTH) + WGL_PATH_MIN_X
        set WGL_PATH_RESULT_Y[count] = current / WGL_PATH_WIDTH + WGL_PATH_MIN_Y
        set current = WGL_PATH_PARENT[current]
        set count = count + 1
    endloop
    if count <= 0 then
        set WGL_PATH_FAILURE = 6
        set WGL_ASTAR_STATUS = 2
        return 0
    endif
    set index = 0
    set current = count - 1
    loop
        exitwhen index >= current
        set swapX = WGL_PATH_RESULT_X[index]
        set swapY = WGL_PATH_RESULT_Y[index]
        set WGL_PATH_RESULT_X[index] = WGL_PATH_RESULT_X[current]
        set WGL_PATH_RESULT_Y[index] = WGL_PATH_RESULT_Y[current]
        set WGL_PATH_RESULT_X[current] = swapX
        set WGL_PATH_RESULT_Y[current] = swapY
        set index = index + 1
        set current = current - 1
    endloop
    set compCount = 0
    set WGL_PATH_COMP_X[compCount] = WGL_PATH_RESULT_X[0]
    set WGL_PATH_COMP_Y[compCount] = WGL_PATH_RESULT_Y[0]
    set compCount = compCount + 1
    set index = 1
    loop
        exitwhen index >= count - 1
        set prevDx = WGL_PATH_RESULT_X[index] - WGL_PATH_RESULT_X[index - 1]
        set prevDy = WGL_PATH_RESULT_Y[index] - WGL_PATH_RESULT_Y[index - 1]
        set nextDx = WGL_PATH_RESULT_X[index + 1] - WGL_PATH_RESULT_X[index]
        set nextDy = WGL_PATH_RESULT_Y[index + 1] - WGL_PATH_RESULT_Y[index]
        if prevDx != nextDx or prevDy != nextDy then
            set WGL_PATH_COMP_X[compCount] = WGL_PATH_RESULT_X[index]
            set WGL_PATH_COMP_Y[compCount] = WGL_PATH_RESULT_Y[index]
            set compCount = compCount + 1
        endif
        set index = index + 1
    endloop
    if count > 1 then
        set WGL_PATH_COMP_X[compCount] = WGL_PATH_RESULT_X[count - 1]
        set WGL_PATH_COMP_Y[compCount] = WGL_PATH_RESULT_Y[count - 1]
        set compCount = compCount + 1
    endif
    set waypointCount = 0
    set WGL_PATH_LENGTH = 0.0
    set lastWaypointX = WGL_ASTAR_START_X
    set lastWaypointY = WGL_ASTAR_START_Y
    set WGL_PATH_WAYPOINT_X[waypointCount] = WGL_ASTAR_START_X
    set WGL_PATH_WAYPOINT_Y[waypointCount] = WGL_ASTAR_START_Y
    set waypointCount = waypointCount + 1
    set index = 0
    loop
        exitwhen index >= compCount
        set candidateWaypointX = I2R(WGL_PATH_COMP_X[index] * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
        set candidateWaypointY = I2R(WGL_PATH_COMP_Y[index] * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
        set segmentDistance = SquareRoot((candidateWaypointX - lastWaypointX) * (candidateWaypointX - lastWaypointX) + (candidateWaypointY - lastWaypointY) * (candidateWaypointY - lastWaypointY))
        if segmentDistance > 0.5 then
            set WGL_PATH_WAYPOINT_X[waypointCount] = candidateWaypointX
            set WGL_PATH_WAYPOINT_Y[waypointCount] = candidateWaypointY
            set waypointCount = waypointCount + 1
            set WGL_PATH_LENGTH = WGL_PATH_LENGTH + segmentDistance
            set lastWaypointX = candidateWaypointX
            set lastWaypointY = candidateWaypointY
        endif
        set index = index + 1
    endloop
    if RAbsBJ(WGL_ASTAR_TARGET_X - lastWaypointX) > 1.0 or RAbsBJ(WGL_ASTAR_TARGET_Y - lastWaypointY) > 1.0 then
        set segmentDistance = SquareRoot((WGL_ASTAR_TARGET_X - lastWaypointX) * (WGL_ASTAR_TARGET_X - lastWaypointX) + (WGL_ASTAR_TARGET_Y - lastWaypointY) * (WGL_ASTAR_TARGET_Y - lastWaypointY))
        set WGL_PATH_WAYPOINT_X[waypointCount] = WGL_ASTAR_TARGET_X
        set WGL_PATH_WAYPOINT_Y[waypointCount] = WGL_ASTAR_TARGET_Y
        set waypointCount = waypointCount + 1
        set WGL_PATH_LENGTH = WGL_PATH_LENGTH + segmentDistance
    endif
    set WGL_PATH_FAILURE = 0
    set waypointCount = WGL_PathSimplifyWaypoints(waypointCount)
    set WGL_ASTAR_STATUS = 1
    return waypointCount
endfunction

function WGL_AStarUseReachableFallback takes nothing returns integer
    local integer fallbackNode = WGL_ASTAR_FALLBACK_NODE
    local integer gridX
    local integer gridY
    if fallbackNode < 0 then
        return 0
    endif
    set gridX = ModuloInteger(fallbackNode, WGL_PATH_WIDTH) + WGL_PATH_MIN_X
    set gridY = fallbackNode / WGL_PATH_WIDTH + WGL_PATH_MIN_Y
    set WGL_ASTAR_GOAL_GRID_X = gridX
    set WGL_ASTAR_GOAL_GRID_Y = gridY
    set WGL_ASTAR_TARGET_X = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set WGL_ASTAR_TARGET_Y = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set WGL_ASTAR_GOAL_NODE = fallbackNode
    set WGL_ASTAR_STATUS = 3
    return WGL_AStarFinalizeExact()
endfunction

function WGL_AStarCurrentPartialGain takes nothing returns real
    local real remainingDistance
    local real gain
    if WGL_ASTAR_PARTIAL_NODE < 0 or WGL_ASTAR_START_CLICK_DISTANCE <= 0.5 then
        return 0.0
    endif
    set remainingDistance = SquareRoot(WGL_ASTAR_PARTIAL_DISTANCE_SQ)
    set gain = WGL_ASTAR_START_CLICK_DISTANCE - remainingDistance
    if gain < 0.0 then
        return 0.0
    endif
    return gain
endfunction

function WGL_RoutePersistCurrentPartial takes nothing returns boolean
    local integer partialNode = WGL_ASTAR_PARTIAL_NODE
    local integer gridX
    local integer gridY
    local integer count
    local real gain = WGL_AStarCurrentPartialGain()
    if partialNode < 0 or gain <= WGL_PLAN_BEST_PARTIAL_GAIN + 0.5 then
        return false
    endif
    set gridX = ModuloInteger(partialNode, WGL_PATH_WIDTH) + WGL_PATH_MIN_X
    set gridY = partialNode / WGL_PATH_WIDTH + WGL_PATH_MIN_Y
    set WGL_ASTAR_GOAL_GRID_X = gridX
    set WGL_ASTAR_GOAL_GRID_Y = gridY
    set WGL_ASTAR_TARGET_X = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set WGL_ASTAR_TARGET_Y = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set WGL_ASTAR_GOAL_NODE = partialNode
    set WGL_ASTAR_STATUS = 3
    set count = WGL_AStarFinalizeExact()
    if count <= 1 then
        return false
    endif
    call WGL_RouteResetPath()
    call WGL_RouteAppendPlan()
    if WGL_ROUTE_PATH_COUNT <= 1 then
        return false
    endif
    set WGL_PLAN_BEST_PARTIAL_GAIN = gain
    return true
endfunction

function WGL_RoutePlanBestPartialGain takes nothing returns real
    local real currentGain = WGL_AStarCurrentPartialGain()
    return RMaxBJ(currentGain, WGL_PLAN_BEST_PARTIAL_GAIN)
endfunction

function WGL_RoutePrepareBestPartialFallback takes timer job, string reason returns boolean
    local integer timerId = GetHandleId(job)
    local real chargeDistance = LoadReal(WGL_CHARGE_HT, timerId, 7)
    local real clickX = LoadReal(WGL_CHARGE_HT, timerId, 30)
    local real clickY = LoadReal(WGL_CHARGE_HT, timerId, 31)
    local real lastX
    local real lastY
    local real firstX
    local real firstY
    local real dx
    local real dy
    local real distance
    local real firstAngle = LoadReal(WGL_CHARGE_HT, timerId, 33)
    local real lastAngle = firstAngle
    local real targetAngle = firstAngle
    local integer index
    local boolean pathToTarget = false
    if WGL_ASTAR_STATUS == 0 then
        return false
    endif
    call WGL_RoutePersistCurrentPartial()
    if WGL_PLAN_BEST_PARTIAL_GAIN < WGL_PATH_PARTIAL_MIN_GAIN or WGL_ROUTE_PATH_COUNT <= 1 then
        return false
    endif
    call WGL_RouteTruncatePath(chargeDistance)
    if WGL_ROUTE_PATH_COUNT <= 1 then
        return false
    endif
    set lastX = WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1]
    set lastY = WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1]
    set dx = clickX - lastX
    set dy = clickY - lastY
    set distance = SquareRoot(dx * dx + dy * dy)
    if distance <= 0.5 then
        set pathToTarget = true
    elseif WGL_ROUTE_PATH_LENGTH + distance <= chargeDistance + 0.5 and WGL_RouteSegmentClear(lastX, lastY, clickX, clickY) then
        call WGL_RouteAppendPoint(clickX, clickY)
        set pathToTarget = true
    endif
    set index = 0
    loop
        exitwhen index >= WGL_ROUTE_PATH_COUNT
        set WGL_PATH_WAYPOINT_X[index] = WGL_ROUTE_PATH_X[index]
        set WGL_PATH_WAYPOINT_Y[index] = WGL_ROUTE_PATH_Y[index]
        set index = index + 1
    endloop
    set WGL_PATH_WAYPOINT_COUNT = WGL_ROUTE_PATH_COUNT
    set WGL_PATH_LENGTH = WGL_ROUTE_PATH_LENGTH
    if WGL_ROUTE_PATH_COUNT > 1 then
        set firstX = WGL_ROUTE_PATH_X[1]
        set firstY = WGL_ROUTE_PATH_Y[1]
        set dx = firstX - WGL_PLAN_START_X
        set dy = firstY - WGL_PLAN_START_Y
        if dx * dx + dy * dy > 0.25 then
            set firstAngle = Atan2(dy, dx)
        endif
        set dx = WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1] - WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 2]
        set dy = WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1] - WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 2]
        if dx * dx + dy * dy > 0.25 then
            set lastAngle = Atan2(dy, dx)
        endif
    endif
    set dx = WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1] - WGL_PLAN_START_X
    set dy = WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1] - WGL_PLAN_START_Y
    if dx * dx + dy * dy > 0.25 then
        set targetAngle = Atan2(dy, dx)
    endif
    set WGL_PLAN_PATH_COUNT = WGL_ROUTE_PATH_COUNT
    set WGL_PLAN_PATH_LENGTH = WGL_ROUTE_PATH_LENGTH
    set WGL_PLAN_TARGET_X = WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1]
    set WGL_PLAN_TARGET_Y = WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1]
    set WGL_PLAN_PATH_TO_TARGET = pathToTarget
    set WGL_PLAN_PATH_EXACT = false
    set WGL_PLAN_PASSED_TARGET = pathToTarget
    set WGL_PLAN_ANGLE = targetAngle
    set WGL_PLAN_EXIT_ANGLE = lastAngle
    set WGL_PLAN_INITIAL_FACING = firstAngle
    set WGL_PLAN_DIRECTION_X = Cos(targetAngle)
    set WGL_PLAN_DIRECTION_Y = Sin(targetAngle)
    set WGL_PLAN_SEARCH_RESULT = WGL_ROUTE_PATH_COUNT
    set WGL_ROUTE_REMAINING_AFTER_B = RMaxBJ(0.0, chargeDistance - WGL_ROUTE_PATH_LENGTH)
    set WGL_ROUTE_CONTINUATION_MODE = WGL_ROUTE_CONTINUATION_PARTIAL
    set WGL_ROUTE_PLAN_NODES_LEFT = 0
    set WGL_PATH_FAILURE = 0
    call SaveReal(WGL_CHARGE_HT, timerId, 33, firstAngle)
    call WGL_LogRoute("event=PARTIAL reason=" + reason + " gain=" + R2S(WGL_PLAN_BEST_PARTIAL_GAIN) + " distance=" + R2S(WGL_ROUTE_PATH_LENGTH) + " waypoints=" + I2S(WGL_ROUTE_PATH_COUNT) + " target=" + R2S(WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1]) + "," + R2S(WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1]) + " direct=" + WGL_DebugBool(pathToTarget))
    return true
endfunction

function WGL_RoutePlanShouldExtend takes integer timerId, integer stage returns boolean
    local real bestGain = WGL_RoutePlanBestPartialGain()
    local real softGain = LoadReal(WGL_CHARGE_HT, timerId, 47)
    local real remainingDistance
    if WGL_ASTAR_STATUS == 1 or WGL_ASTAR_STATUS == 3 or WGL_ASTAR_STATUS == 4 then
        return true
    endif
    if stage <= 0 then
        if WGL_ASTAR_START_CLICK_DISTANCE <= 0.5 then
            return false
        endif
        set remainingDistance = WGL_ASTAR_START_CLICK_DISTANCE - bestGain
        return bestGain >= WGL_PATH_PARTIAL_EXTEND_MIN_GAIN and remainingDistance <= WGL_ASTAR_START_CLICK_DISTANCE * WGL_PATH_PARTIAL_EXTEND_RATIO
    endif
    if stage == 1 then
        return bestGain >= softGain + WGL_PATH_PARTIAL_EXTEND_NEXT_GAIN
    endif
    return false
endfunction

function WGL_PathFrontierPlan takes real startX, real startY, real dirX, real dirY, real budget, integer maxNodes returns integer
    local integer startGridX = WGL_PathFloor(startX / I2R(WGL_PATH_CELL_SIZE))
    local integer startGridY = WGL_PathFloor(startY / I2R(WGL_PATH_CELL_SIZE))
    local integer straightGridX = WGL_PathFloor((startX + dirX * budget) / I2R(WGL_PATH_CELL_SIZE))
    local integer straightGridY = WGL_PathFloor((startY + dirY * budget) / I2R(WGL_PATH_CELL_SIZE))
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
    set WGL_PATH_FAILURE = 0
    set WGL_PATH_EXPLORED = 0
    set WGL_PATH_MAX_NODES = maxNodes
    set WGL_PATH_LENGTH = 0.0
    if budget <= 0.5 or maxNodes < 64 then
        set WGL_PATH_FAILURE = 7
        return 0
    endif
    if startGridX < straightGridX then
        set minX = startGridX - WGL_PATH_BOUND_MARGIN
        set maxX = straightGridX + WGL_PATH_BOUND_MARGIN
    else
        set minX = straightGridX - WGL_PATH_BOUND_MARGIN
        set maxX = startGridX + WGL_PATH_BOUND_MARGIN
    endif
    if startGridY < straightGridY then
        set minY = startGridY - WGL_PATH_BOUND_MARGIN
        set maxY = straightGridY + WGL_PATH_BOUND_MARGIN
    else
        set minY = straightGridY - WGL_PATH_BOUND_MARGIN
        set maxY = startGridY + WGL_PATH_BOUND_MARGIN
    endif
    set WGL_PATH_MIN_X = minX
    set WGL_PATH_MIN_Y = minY
    set WGL_PATH_WIDTH = maxX - minX + 1
    set WGL_PATH_HEIGHT = maxY - minY + 1
    if WGL_PATH_WIDTH * WGL_PATH_HEIGHT > WGL_PATH_MAX_CELLS then
        set WGL_PATH_FAILURE = 2
        return 0
    endif
    set count = WGL_PATH_WIDTH * WGL_PATH_HEIGHT
    call WGL_PathNextSearchStamp()
    set index = 0
    loop
        exitwhen index >= count
        set WGL_PATH_STAMP[index] = WGL_PATH_SEARCH_STAMP
        set WGL_PATH_G[index] = 999999
        set WGL_PATH_PARENT[index] = -1
        set WGL_PATH_STATE[index] = 0
        set WGL_PATH_PASSABLE[index] = -1
        set index = index + 1
    endloop
    call WGL_AStarInitDirections()
    set WGL_PATH_GOAL_X = straightGridX
    set WGL_PATH_GOAL_Y = straightGridY
    if WGL_PathCellPassable(startGridX, startGridY) then
        set startNode = WGL_PathIndex(startGridX, startGridY)
    else
        set startNode = WGL_PathFallbackStartNode(startGridX, startGridY, startX, startY)
    endif
    if startNode < 0 then
        set WGL_PATH_FAILURE = 4
        return 0
    endif
    set maxCost = R2I(budget * 10.0 / I2R(WGL_PATH_CELL_SIZE) + 0.5)
    set WGL_PATH_HEAP_SIZE = 0
    set WGL_PATH_G[startNode] = 0
    set WGL_PATH_PARENT[startNode] = -1
    set WGL_PATH_STATE[startNode] = 1
    call WGL_PathHeapPush(startNode, 0)
    loop
        exitwhen WGL_PATH_HEAP_SIZE <= 0 or explored >= maxNodes
        set current = WGL_PathHeapPop()
        if WGL_PATH_STATE[current] != 2 then
            if WGL_PATH_G[current] <= maxCost then
                set WGL_PATH_STATE[current] = 2
                set explored = explored + 1
                set currentX = ModuloInteger(current, WGL_PATH_WIDTH) + WGL_PATH_MIN_X
                set currentY = current / WGL_PATH_WIDTH + WGL_PATH_MIN_Y
                set worldX = I2R(currentX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
                set worldY = I2R(currentY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
                set forward = (worldX - startX) * dirX + (worldY - startY) * dirY
                set lateral = RAbsBJ((worldX - startX) * dirY - (worldY - startY) * dirX)
                if forward >= WGL_ROUTE_FRONTIER_MIN_PROGRESS and lateral <= forward * WGL_ROUTE_DIRECTION_LATERAL_RATIO and lateral <= budget * 0.85 then
                    set score = R2I(forward * 10.0 - lateral * 3.0) - WGL_PATH_G[current] * 2
                    if score > bestScore then
                        set bestScore = score
                        set bestNode = current
                    endif
                endif
                set direction = 0
                loop
                    exitwhen direction >= 8
                    set dirXInt = WGL_PATH_DIR_X[direction]
                    set dirYInt = WGL_PATH_DIR_Y[direction]
                    set dirCost = WGL_PATH_DIR_COST[direction]
                    set nextX = currentX + dirXInt
                    set nextY = currentY + dirYInt
                    if WGL_PathCellPassable(nextX, nextY) then
                        set cornerBlocked = false
                        if dirCost == 14 then
                            if not WGL_PathCellPassable(currentX + dirXInt, currentY) or not WGL_PathCellPassable(currentX, currentY + dirYInt) then
                                set cornerBlocked = true
                            endif
                        endif
                        if not cornerBlocked then
                            set nextIndex = WGL_PathIndex(nextX, nextY)
                            set tentative = WGL_PATH_G[current] + dirCost
                            if tentative <= maxCost and WGL_PATH_STATE[nextIndex] != 2 and tentative < WGL_PATH_G[nextIndex] then
                                set WGL_PATH_G[nextIndex] = tentative
                                set WGL_PATH_PARENT[nextIndex] = current
                                set WGL_PATH_STATE[nextIndex] = 1
                                call WGL_PathHeapPush(nextIndex, tentative)
                            endif
                        endif
                    endif
                    set direction = direction + 1
                endloop
            else
                set WGL_PATH_HEAP_SIZE = 0
            endif
        endif
    endloop
    set WGL_PATH_EXPLORED = explored
    if bestNode < 0 or bestNode == startNode then
        set WGL_PATH_FAILURE = 7
        return 0
    endif
    set count = 0
    set current = bestNode
    loop
        exitwhen current < 0 or count >= WGL_PATH_HEAP_CAP
        set WGL_PATH_RESULT_X[count] = ModuloInteger(current, WGL_PATH_WIDTH) + WGL_PATH_MIN_X
        set WGL_PATH_RESULT_Y[count] = current / WGL_PATH_WIDTH + WGL_PATH_MIN_Y
        set current = WGL_PATH_PARENT[current]
        set count = count + 1
    endloop
    if count <= 0 then
        set WGL_PATH_FAILURE = 6
        return 0
    endif
    set index = 0
    set current = count - 1
    loop
        exitwhen index >= current
        set swapX = WGL_PATH_RESULT_X[index]
        set swapY = WGL_PATH_RESULT_Y[index]
        set WGL_PATH_RESULT_X[index] = WGL_PATH_RESULT_X[current]
        set WGL_PATH_RESULT_Y[index] = WGL_PATH_RESULT_Y[current]
        set WGL_PATH_RESULT_X[current] = swapX
        set WGL_PATH_RESULT_Y[current] = swapY
        set index = index + 1
        set current = current - 1
    endloop
    set compCount = 0
    set WGL_PATH_COMP_X[compCount] = WGL_PATH_RESULT_X[0]
    set WGL_PATH_COMP_Y[compCount] = WGL_PATH_RESULT_Y[0]
    set compCount = compCount + 1
    set index = 1
    loop
        exitwhen index >= count - 1
        set prevDx = WGL_PATH_RESULT_X[index] - WGL_PATH_RESULT_X[index - 1]
        set prevDy = WGL_PATH_RESULT_Y[index] - WGL_PATH_RESULT_Y[index - 1]
        set nextDx = WGL_PATH_RESULT_X[index + 1] - WGL_PATH_RESULT_X[index]
        set nextDy = WGL_PATH_RESULT_Y[index + 1] - WGL_PATH_RESULT_Y[index]
        if prevDx != nextDx or prevDy != nextDy then
            set WGL_PATH_COMP_X[compCount] = WGL_PATH_RESULT_X[index]
            set WGL_PATH_COMP_Y[compCount] = WGL_PATH_RESULT_Y[index]
            set compCount = compCount + 1
        endif
        set index = index + 1
    endloop
    if count > 1 then
        set WGL_PATH_COMP_X[compCount] = WGL_PATH_RESULT_X[count - 1]
        set WGL_PATH_COMP_Y[compCount] = WGL_PATH_RESULT_Y[count - 1]
        set compCount = compCount + 1
    endif
    set waypointCount = 0
    set lastWaypointX = startX
    set lastWaypointY = startY
    set WGL_PATH_WAYPOINT_X[waypointCount] = startX
    set WGL_PATH_WAYPOINT_Y[waypointCount] = startY
    set waypointCount = waypointCount + 1
    set index = 0
    loop
        exitwhen index >= compCount
        set candidateWaypointX = I2R(WGL_PATH_COMP_X[index] * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
        set candidateWaypointY = I2R(WGL_PATH_COMP_Y[index] * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
        set segmentDistance = SquareRoot((candidateWaypointX - lastWaypointX) * (candidateWaypointX - lastWaypointX) + (candidateWaypointY - lastWaypointY) * (candidateWaypointY - lastWaypointY))
        if segmentDistance > 0.5 then
            set WGL_PATH_WAYPOINT_X[waypointCount] = candidateWaypointX
            set WGL_PATH_WAYPOINT_Y[waypointCount] = candidateWaypointY
            set waypointCount = waypointCount + 1
            set WGL_PATH_LENGTH = WGL_PATH_LENGTH + segmentDistance
            set lastWaypointX = candidateWaypointX
            set lastWaypointY = candidateWaypointY
        endif
        set index = index + 1
    endloop
    set WGL_PATH_FAILURE = 0
    set waypointCount = WGL_PathSimplifyWaypoints(waypointCount)
    return waypointCount
endfunction

function WGL_RouteContinueFrontier takes real startX, real startY, real dirX, real dirY, real budget returns nothing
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
        exitwhen passes >= WGL_ROUTE_FRONTIER_MAX_PASSES or remaining <= 1.0 or WGL_ROUTE_PLAN_NODES_LEFT < 64
        set straightX = currentX + dirX * remaining
        set straightY = currentY + dirY * remaining
        if WGL_RouteSegmentClear(currentX, currentY, straightX, straightY) then
            call WGL_RouteAppendPoint(straightX, straightY)
            return
        endif
        set nodeLimit = WGL_PathBudgetedLimit(WGL_PATH_FRONTIER_MAX_NODES)
        if nodeLimit < 64 then
            return
        endif
        set frontierCount = WGL_PathFrontierPlan(currentX, currentY, dirX, dirY, remaining, nodeLimit)
        call WGL_PathConsumeNodes(WGL_PATH_EXPLORED)
        if frontierCount <= 1 then
            return
        endif
        set segmentLength = WGL_PATH_LENGTH
        if segmentLength <= 1.0 then
            return
        endif
        set nextX = WGL_PATH_WAYPOINT_X[frontierCount - 1]
        set nextY = WGL_PATH_WAYPOINT_Y[frontierCount - 1]
        set progress = (nextX - currentX) * dirX + (nextY - currentY) * dirY
        if progress < WGL_ROUTE_FRONTIER_MIN_PROGRESS then
            return
        endif
        set previousCount = WGL_ROUTE_PATH_COUNT
        call WGL_RouteAppendPlan()
        if WGL_ROUTE_PATH_COUNT <= previousCount then
            return
        endif
        set currentX = nextX
        set currentY = nextY
        set remaining = RMaxBJ(0.0, remaining - segmentLength)
        set passes = passes + 1
    endloop
endfunction

function WGL_GetTerrainMode takes unit u returns integer
    local integer playerId
    if u == null or GetUnitTypeId(u) == 0 then
        return WGL_TERRAIN_MODE_ROUTE
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        return WGL_TERRAIN_MODE_ROUTE
    endif
    return WGL_TERRAIN_MODES[playerId]
endfunction

function WGL_UsesTreeBreaking takes unit u returns boolean
    local integer playerId
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    if WGL_AgilityNode(u, 'T616') then
        return true
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        return false
    endif
    return WGL_TREE_BREAKING[playerId]
endfunction

function WGL_StopsAtTarget takes unit u returns boolean
    local integer playerId
    if u == null or GetUnitTypeId(u) == 0 then
        return true
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        return true
    endif
    return WGL_STOP_AT_TARGET[playerId]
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
    set WGL_PERF_EFFECTIVE_LEVEL = WGL_PERF_LEVEL_LOW
    set WGL_PERF_ACTIVE_SLICE_NODES = WGL_PERF_LOW_SLICE_NODES
    set WGL_PERF_ACTIVE_INIT_CELLS = WGL_PERF_LOW_INIT_CELLS
    set WGL_PERF_STABLE_JOBS = 0
    set WGL_PERF_JOB_AUTO = false
    set WGL_PERF_PREVIOUS_TICK_WORKED = false
    loop
        exitwhen i >= WGL_MAX_PLAYERS
        set WGL_TERRAIN_MODES[i] = WGL_TERRAIN_MODE_ROUTE
        set WGL_TREE_BREAKING[i] = false
        set WGL_PHANTOM_ENABLED[i] = true
        set WGL_STOP_AT_TARGET[i] = true
        set WGL_PERF_MODES[i] = WGL_DEFAULT_PERF_MODE
        set WGL_HUNTING_RANGES[i] = WGL_HUNTING_RANGE_LOW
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

function WGL_OnTreeCommand takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local string s = GetEventPlayerChatString()
    local string arg = ""
    local integer playerId = GetPlayerId(p)
    if StringLength(s) > 9 then
        set arg = WGL_TrimCommandArgument(SubString(s, 9, StringLength(s)))
    endif
    set arg = StringCase(arg, false)
    if arg == "" then
        if WGL_TREE_BREAKING[playerId] then
            call DisplayTextToPlayer(p, 0, 0, "蛋刀破树模式：开启")
        else
            call DisplayTextToPlayer(p, 0, 0, "蛋刀破树模式：关闭（树木视为障碍）")
        endif
        return
    endif
    if arg != "on" and arg != "off" then
        call DisplayTextToPlayer(p, 0, 0, "用法：wgl trees [on|off]")
        return
    endif
    if playerId >= 0 and playerId < WGL_MAX_PLAYERS then
        if arg == "on" then
            set WGL_TREE_BREAKING[playerId] = true
            call DisplayTextToPlayer(p, 0, 0, "蛋刀破树模式已切换为：开启")
        else
            set WGL_TREE_BREAKING[playerId] = false
            call DisplayTextToPlayer(p, 0, 0, "蛋刀破树模式已切换为：关闭（树木视为障碍）")
        endif
    endif
endfunction

function WGL_RegisterTreeCommands takes nothing returns nothing
    local trigger t = CreateTrigger()
    local integer i = 0
    loop
        exitwhen i >= WGL_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wgl trees", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function WGL_OnTreeCommand)
    set WGL_TREE_COMMAND_TRIGGER = t
    set t = null
endfunction

function WGL_OnPhantomCommand takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local string s = GetEventPlayerChatString()
    local string arg = ""
    local integer playerId = GetPlayerId(p)
    if StringLength(s) > 11 then
        set arg = WGL_TrimCommandArgument(SubString(s, 11, StringLength(s)))
    endif
    set arg = StringCase(arg, false)
    if arg == "" then
        if WGL_PHANTOM_ENABLED[playerId] then
            call DisplayTextToPlayer(p, 0, 0, "蛋刀冲锋幻影：开启")
        else
            call DisplayTextToPlayer(p, 0, 0, "蛋刀冲锋幻影：关闭")
        endif
        return
    endif
    if arg != "on" and arg != "off" then
        call DisplayTextToPlayer(p, 0, 0, "用法：wgl phantom [on|off]")
        return
    endif
    if playerId >= 0 and playerId < WGL_MAX_PLAYERS then
        if arg == "on" then
            set WGL_PHANTOM_ENABLED[playerId] = true
            call DisplayTextToPlayer(p, 0, 0, "蛋刀冲锋幻影已切换为：开启")
        else
            set WGL_PHANTOM_ENABLED[playerId] = false
            call DisplayTextToPlayer(p, 0, 0, "蛋刀冲锋幻影已切换为：关闭")
        endif
    endif
endfunction

function WGL_RegisterPhantomCommands takes nothing returns nothing
    local trigger t = CreateTrigger()
    local integer i = 0
    loop
        exitwhen i >= WGL_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wgl phantom", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function WGL_OnPhantomCommand)
    set WGL_PHANTOM_COMMAND_TRIGGER = t
    set t = null
endfunction

function WGL_OnStopTargetCommand takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local string s = GetEventPlayerChatString()
    local string arg = ""
    local integer playerId = GetPlayerId(p)
    if StringLength(s) > 9 then
        set arg = WGL_TrimCommandArgument(SubString(s, 9, StringLength(s)))
    endif
    set arg = StringCase(arg, false)
    if arg == "" then
        if WGL_STOP_AT_TARGET[playerId] then
            call DisplayTextToPlayer(p, 0, 0, "蛋刀到达目标点停止：开启")
        else
            call DisplayTextToPlayer(p, 0, 0, "蛋刀到达目标点停止：关闭")
        endif
        return
    endif
    if arg != "on" and arg != "off" then
        call DisplayTextToPlayer(p, 0, 0, "用法：wgl stopb [on|off]")
        return
    endif
    if playerId >= 0 and playerId < WGL_MAX_PLAYERS then
        if arg == "on" then
            set WGL_STOP_AT_TARGET[playerId] = true
            call DisplayTextToPlayer(p, 0, 0, "蛋刀到达目标点停止已切换为：开启")
        else
            set WGL_STOP_AT_TARGET[playerId] = false
            call DisplayTextToPlayer(p, 0, 0, "蛋刀到达目标点停止已切换为：关闭")
        endif
    endif
endfunction

function WGL_RegisterStopTargetCommand takes nothing returns nothing
    local trigger t = CreateTrigger()
    local integer i = 0
    loop
        exitwhen i >= WGL_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wgl stopb", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function WGL_OnStopTargetCommand)
    set t = null
endfunction

function WGL_OnPerfCommand takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local string s = GetEventPlayerChatString()
    local string arg = ""
    local integer playerId = GetPlayerId(p)
    local integer mode = -1
    if StringLength(s) > 8 then
        set arg = WGL_TrimCommandArgument(SubString(s, 8, StringLength(s)))
    endif
    set arg = StringCase(arg, false)
    if arg == "" then
        if WGL_PERF_MODES[playerId] == WGL_PERF_MODE_AUTO then
            call DisplayTextToPlayer(p, 0, 0, "蛋刀寻路性能：" + WGL_PerfModeName(WGL_PERF_MODES[playerId]) + "（当前有效档：" + WGL_PerfLevelName(WGL_PERF_EFFECTIVE_LEVEL) + "）")
        else
            call DisplayTextToPlayer(p, 0, 0, "蛋刀寻路性能：" + WGL_PerfModeName(WGL_PERF_MODES[playerId]))
        endif
        return
    endif
    if arg == "auto" then
        set mode = WGL_PERF_MODE_AUTO
    elseif arg == "low" then
        set mode = WGL_PERF_MODE_LOW
    elseif arg == "default" then
        set mode = WGL_PERF_MODE_DEFAULT
    elseif arg == "high" then
        set mode = WGL_PERF_MODE_HIGH
    elseif arg == "ultra" then
        set mode = WGL_PERF_MODE_ULTRA
    else
        call DisplayTextToPlayer(p, 0, 0, "用法：wgl perf [auto|low|default|high|ultra]")
        return
    endif
    if playerId >= 0 and playerId < WGL_MAX_PLAYERS then
        set WGL_PERF_MODES[playerId] = mode
        call DisplayTextToPlayer(p, 0, 0, "蛋刀寻路性能已切换为：" + WGL_PerfModeName(mode))
    endif
endfunction

function WGL_RegisterPerfCommand takes nothing returns nothing
    local trigger t = CreateTrigger()
    local integer i = 0
    loop
        exitwhen i >= WGL_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wgl perf", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function WGL_OnPerfCommand)
    set t = null
endfunction

function WGL_ConfigBoolName takes boolean value returns string
    if value then
        return "开启"
    endif
    return "关闭"
endfunction

function WGL_ConfigNextMode takes integer mode returns integer
    if mode == WGL_TERRAIN_MODE_STOP then
        return WGL_TERRAIN_MODE_ROUTE
    endif
    if mode == WGL_TERRAIN_MODE_ROUTE then
        return WGL_TERRAIN_MODE_THROUGH
    endif
    return WGL_TERRAIN_MODE_STOP
endfunction

function WGL_ConfigNextPerfMode takes integer mode returns integer
    if mode == WGL_PERF_MODE_AUTO then
        return WGL_PERF_MODE_LOW
    endif
    if mode == WGL_PERF_MODE_LOW then
        return WGL_PERF_MODE_DEFAULT
    endif
    if mode == WGL_PERF_MODE_DEFAULT then
        return WGL_PERF_MODE_HIGH
    endif
    if mode == WGL_PERF_MODE_HIGH then
        return WGL_PERF_MODE_ULTRA
    endif
    return WGL_PERF_MODE_AUTO
endfunction

function WGL_HuntingRangeName takes integer mode returns string
    if mode == WGL_HUNTING_RANGE_MEDIUM then
        return "中（600）"
    elseif mode == WGL_HUNTING_RANGE_HIGH then
        return "高（700）"
    endif
    return "低（500）"
endfunction

function WGL_ConfigNextHuntingRange takes integer mode returns integer
    if mode == WGL_HUNTING_RANGE_LOW then
        return WGL_HUNTING_RANGE_MEDIUM
    elseif mode == WGL_HUNTING_RANGE_MEDIUM then
        return WGL_HUNTING_RANGE_HIGH
    endif
    return WGL_HUNTING_RANGE_LOW
endfunction

function WGL_RenderConfigDialog takes integer playerId returns nothing
    local dialog dlg = WGL_CONFIG_DIALOG[playerId]
    if dlg == null then
        return
    endif
    call DialogDisplay(Player(playerId), dlg, false)
    call DialogClear(dlg)
    call DialogSetMessage(dlg, "蛋刀冲锋设置｜地形：" + WGL_TerrainModeName(WGL_CONFIG_MODE_TEMP[playerId]) + "｜破树：" + WGL_ConfigBoolName(WGL_CONFIG_TREE_TEMP[playerId]) + "｜幻影：" + WGL_ConfigBoolName(WGL_CONFIG_PHANTOM_TEMP[playerId]) + "｜目标点停止：" + WGL_ConfigBoolName(WGL_CONFIG_STOP_TARGET_TEMP[playerId]) + "｜寻路性能：" + WGL_PerfModeName(WGL_CONFIG_PERF_TEMP[playerId]) + "｜狩猎范围：" + WGL_HuntingRangeName(WGL_CONFIG_HUNTING_RANGE_TEMP[playerId]))
    set WGL_CONFIG_BTN_MODE[playerId] = DialogAddButton(dlg, "地形模式：" + WGL_TerrainModeName(WGL_CONFIG_MODE_TEMP[playerId]) + "（点击切换）", 0)
    set WGL_CONFIG_BTN_TREE[playerId] = DialogAddButton(dlg, "撞断树木：" + WGL_ConfigBoolName(WGL_CONFIG_TREE_TEMP[playerId]) + "（点击切换）", 0)
    set WGL_CONFIG_BTN_PHANTOM[playerId] = DialogAddButton(dlg, "冲锋幻影：" + WGL_ConfigBoolName(WGL_CONFIG_PHANTOM_TEMP[playerId]) + "（点击切换）", 0)
    set WGL_CONFIG_BTN_STOP_TARGET[playerId] = DialogAddButton(dlg, "到达目标点停止：" + WGL_ConfigBoolName(WGL_CONFIG_STOP_TARGET_TEMP[playerId]), 0)
    set WGL_CONFIG_BTN_PERF[playerId] = DialogAddButton(dlg, "寻路性能：" + WGL_PerfModeName(WGL_CONFIG_PERF_TEMP[playerId]) + "（点击切换）", 0)
    set WGL_CONFIG_BTN_HUNTING_RANGE[playerId] = DialogAddButton(dlg, "狩猎范围：" + WGL_HuntingRangeName(WGL_CONFIG_HUNTING_RANGE_TEMP[playerId]) + "（点击切换）", 0)
    set WGL_CONFIG_BTN_CONFIRM[playerId] = DialogAddButton(dlg, "确认并关闭", 0)
    set dlg = null
endfunction

function WGL_OnConfigDialog takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local integer playerId = GetPlayerId(p)
    local dialog dlg
    local button clicked = GetClickedButton()
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        set p = null
        set clicked = null
        return
    endif
    set dlg = WGL_CONFIG_DIALOG[playerId]
    if dlg == null then
        set p = null
        set clicked = null
        return
    endif
    if clicked == WGL_CONFIG_BTN_MODE[playerId] then
        set WGL_CONFIG_MODE_TEMP[playerId] = WGL_ConfigNextMode(WGL_CONFIG_MODE_TEMP[playerId])
    elseif clicked == WGL_CONFIG_BTN_TREE[playerId] then
        set WGL_CONFIG_TREE_TEMP[playerId] = not WGL_CONFIG_TREE_TEMP[playerId]
    elseif clicked == WGL_CONFIG_BTN_PHANTOM[playerId] then
        set WGL_CONFIG_PHANTOM_TEMP[playerId] = not WGL_CONFIG_PHANTOM_TEMP[playerId]
    elseif clicked == WGL_CONFIG_BTN_STOP_TARGET[playerId] then
        set WGL_CONFIG_STOP_TARGET_TEMP[playerId] = not WGL_CONFIG_STOP_TARGET_TEMP[playerId]
    elseif clicked == WGL_CONFIG_BTN_PERF[playerId] then
        set WGL_CONFIG_PERF_TEMP[playerId] = WGL_ConfigNextPerfMode(WGL_CONFIG_PERF_TEMP[playerId])
    elseif clicked == WGL_CONFIG_BTN_HUNTING_RANGE[playerId] then
        set WGL_CONFIG_HUNTING_RANGE_TEMP[playerId] = WGL_ConfigNextHuntingRange(WGL_CONFIG_HUNTING_RANGE_TEMP[playerId])
    elseif clicked == WGL_CONFIG_BTN_CONFIRM[playerId] then
        set WGL_TERRAIN_MODES[playerId] = WGL_CONFIG_MODE_TEMP[playerId]
        set WGL_TREE_BREAKING[playerId] = WGL_CONFIG_TREE_TEMP[playerId]
        set WGL_PHANTOM_ENABLED[playerId] = WGL_CONFIG_PHANTOM_TEMP[playerId]
        set WGL_STOP_AT_TARGET[playerId] = WGL_CONFIG_STOP_TARGET_TEMP[playerId]
        set WGL_PERF_MODES[playerId] = WGL_CONFIG_PERF_TEMP[playerId]
        set WGL_HUNTING_RANGES[playerId] = WGL_CONFIG_HUNTING_RANGE_TEMP[playerId]
        call DialogDisplay(p, dlg, false)
        set dlg = null
        set clicked = null
        set p = null
        return
    endif
    call WGL_RenderConfigDialog(playerId)
    call DialogDisplay(p, dlg, true)
    set dlg = null
    set clicked = null
    set p = null
endfunction

function WGL_ShowConfigDialog takes player p returns nothing
    local integer playerId = GetPlayerId(p)
    local dialog dlg
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        set p = null
        return
    endif
    set WGL_CONFIG_MODE_TEMP[playerId] = WGL_TERRAIN_MODES[playerId]
    set WGL_CONFIG_TREE_TEMP[playerId] = WGL_TREE_BREAKING[playerId]
    set WGL_CONFIG_PHANTOM_TEMP[playerId] = WGL_PHANTOM_ENABLED[playerId]
    set WGL_CONFIG_STOP_TARGET_TEMP[playerId] = WGL_STOP_AT_TARGET[playerId]
    set WGL_CONFIG_PERF_TEMP[playerId] = WGL_PERF_MODES[playerId]
    set WGL_CONFIG_HUNTING_RANGE_TEMP[playerId] = WGL_HUNTING_RANGES[playerId]
    set dlg = WGL_CONFIG_DIALOG[playerId]
    if dlg == null then
        set dlg = DialogCreate()
        set WGL_CONFIG_DIALOG[playerId] = dlg
        if WGL_CONFIG_TRIGGER == null then
            set WGL_CONFIG_TRIGGER = CreateTrigger()
            call TriggerAddAction(WGL_CONFIG_TRIGGER, function WGL_OnConfigDialog)
        endif
        call TriggerRegisterDialogEvent(WGL_CONFIG_TRIGGER, dlg)
    endif
    call WGL_RenderConfigDialog(playerId)
    call DialogDisplay(p, dlg, true)
    set dlg = null
    set p = null
endfunction

function WGL_OnConfigCommand takes nothing returns nothing
    call WGL_ShowConfigDialog(GetTriggerPlayer())
endfunction

function WGL_RegisterConfigCommand takes nothing returns nothing
    local trigger t = CreateTrigger()
    local integer i = 0
    loop
        exitwhen i >= WGL_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wgl config", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function WGL_OnConfigCommand)
    set WGL_CONFIG_COMMAND_TRIGGER = t
    set t = null
endfunction

function WGL_HuntingAngleDelta takes real fromAngle, real toAngle returns real
    return Atan2(Sin(toAngle - fromAngle), Cos(toAngle - fromAngle))
endfunction

function WGL_HuntingPointClear takes real x, real y, boolean treeBreaking returns boolean
    if not WGL_PathingPointClear(x, y) then
        return false
    endif
    if not treeBreaking and WGL_TreeBlocksPoint(x, y) then
        return false
    endif
    return true
endfunction

function WGL_HuntingSegmentClear takes real x1, real y1, real x2, real y2, boolean treeBreaking returns boolean
    if not WGL_PathingSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    if not treeBreaking and not WGL_TreeSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    return true
endfunction

function WGL_HuntingAppendPathPoint takes real x, real y returns nothing
    local integer lastIndex = WGL_HUNTING_PATH_COUNT - 1
    local real dx
    local real dy
    local real distance
    if lastIndex >= 0 then
        set dx = x - WGL_HUNTING_PATH_X[lastIndex]
        set dy = y - WGL_HUNTING_PATH_Y[lastIndex]
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance <= 0.5 then
            return
        endif
        set WGL_HUNTING_PATH_LENGTH = WGL_HUNTING_PATH_LENGTH + distance
    endif
    if WGL_HUNTING_PATH_COUNT >= WGL_HUNTING_PATH_MAX_POINTS then
        return
    endif
    set WGL_HUNTING_PATH_X[WGL_HUNTING_PATH_COUNT] = x
    set WGL_HUNTING_PATH_Y[WGL_HUNTING_PATH_COUNT] = y
    set WGL_HUNTING_PATH_COUNT = WGL_HUNTING_PATH_COUNT + 1
endfunction

function WGL_HuntingAppendStraight takes real startX, real startY, real endX, real endY, boolean treeBreaking returns boolean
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
        return WGL_HuntingPointClear(endX, endY, treeBreaking)
    endif
    set steps = R2I(distance / WGL_HUNTING_PATH_SAMPLE_DISTANCE + 0.999)
    if steps < 1 then
        set steps = 1
    endif
    loop
        exitwhen index > steps
        set nextX = startX + dx * I2R(index) / I2R(steps)
        set nextY = startY + dy * I2R(index) / I2R(steps)
        if not WGL_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
            return false
        endif
        call WGL_HuntingAppendPathPoint(nextX, nextY)
        set previousX = nextX
        set previousY = nextY
        set index = index + 1
    endloop
    return true
endfunction

function WGL_HuntingTryDirectPath takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking returns real
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real targetAngle
    set WGL_HUNTING_PATH_COUNT = 0
    set WGL_HUNTING_PATH_LENGTH = 0.0
    if distance <= WGL_HUNTING_STEP * 2.0 or distance > WGL_HUNTING_MAX_PATH_LENGTH then
        return -1.0
    endif
    set targetAngle = Atan2(dy, dx)
    if RAbsBJ(WGL_HuntingAngleDelta(startAngle, targetAngle)) > 0.0017453293 then
        return -1.0
    endif
    call WGL_HuntingAppendPathPoint(startX, startY)
    if not WGL_HuntingAppendStraight(startX, startY, targetX, targetY, treeBreaking) then
        set WGL_HUNTING_PATH_COUNT = 0
        set WGL_HUNTING_PATH_LENGTH = 0.0
        return -1.0
    endif
    return WGL_HUNTING_PATH_LENGTH
endfunction

function WGL_HuntingTryArcPath takes real startX, real startY, real startAngle, real targetX, real targetY, real leadDistance, real turnRadius, integer side, boolean treeBreaking, boolean checkCollision returns real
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
    set WGL_HUNTING_PATH_COUNT = 0
    set WGL_HUNTING_PATH_LENGTH = 0.0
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
    if totalLength > WGL_HUNTING_MAX_PATH_LENGTH + 0.5 then
        return -1.0
    endif
    if not checkCollision then
        return totalLength
    endif
    set tangentX = centerX + turnRadius * Cos(tangentRadial)
    set tangentY = centerY + turnRadius * Sin(tangentRadial)
    call WGL_HuntingAppendPathPoint(startX, startY)
    if leadDistance > 0.5 and not WGL_HuntingAppendStraight(startX, startY, leadX, leadY, treeBreaking) then
        set WGL_HUNTING_PATH_COUNT = 0
        set WGL_HUNTING_PATH_LENGTH = 0.0
        return -1.0
    endif
    set arcSteps = R2I(arcLength / WGL_HUNTING_PATH_SAMPLE_DISTANCE + 0.999)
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
        if not WGL_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
            set WGL_HUNTING_PATH_COUNT = 0
            set WGL_HUNTING_PATH_LENGTH = 0.0
            return -1.0
        endif
        call WGL_HuntingAppendPathPoint(nextX, nextY)
        set previousX = nextX
        set previousY = nextY
        set index = index + 1
    endloop
    if not WGL_HuntingAppendStraight(tangentX, tangentY, targetX, targetY, treeBreaking) then
        set WGL_HUNTING_PATH_COUNT = 0
        set WGL_HUNTING_PATH_LENGTH = 0.0
        return -1.0
    endif
    if WGL_HUNTING_PATH_COUNT < 2 then
        set WGL_HUNTING_PATH_COUNT = 0
        set WGL_HUNTING_PATH_LENGTH = 0.0
        return -1.0
    endif
    return WGL_HUNTING_PATH_LENGTH
endfunction

function WGL_HuntingTryDoubleArcPath takes real startX, real startY, real startAngle, real targetX, real targetY, real leadDistance, real turnRadius, integer firstSide, boolean treeBreaking, boolean checkCollision returns real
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
    set WGL_HUNTING_PATH_COUNT = 0
    set WGL_HUNTING_PATH_LENGTH = 0.0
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
        elseif totalLength <= WGL_HUNTING_MAX_PATH_LENGTH + 0.5 then
            set failedSolution = false
            set WGL_HUNTING_PATH_COUNT = 0
            set WGL_HUNTING_PATH_LENGTH = 0.0
            call WGL_HuntingAppendPathPoint(startX, startY)
            if leadDistance <= 0.5 or WGL_HuntingAppendStraight(startX, startY, leadX, leadY, treeBreaking) then
                set arcSteps1 = R2I(turnRadius * firstSweep / WGL_HUNTING_PATH_SAMPLE_DISTANCE + 0.999)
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
                    if not WGL_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
                        set failedSolution = true
                        exitwhen true
                    endif
                    call WGL_HuntingAppendPathPoint(nextX, nextY)
                    set previousX = nextX
                    set previousY = nextY
                    set index = index + 1
                endloop
                if not failedSolution then
                    set arcSteps2 = R2I(turnRadius * secondSweep / WGL_HUNTING_PATH_SAMPLE_DISTANCE + 0.999)
                    if arcSteps2 < 1 then
                        set arcSteps2 = 1
                    endif
                    set index = 1
                    loop
                        exitwhen index > arcSteps2
                        set angle = secondStartRadial + I2R(secondSide) * secondSweep * I2R(index) / I2R(arcSteps2)
                        set nextX = center2X + turnRadius * Cos(angle)
                        set nextY = center2Y + turnRadius * Sin(angle)
                        if not WGL_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
                            set failedSolution = true
                            exitwhen true
                        endif
                        call WGL_HuntingAppendPathPoint(nextX, nextY)
                        set previousX = nextX
                        set previousY = nextY
                        set index = index + 1
                    endloop
                    if not failedSolution and WGL_HuntingAppendStraight(previousX, previousY, targetX, targetY, treeBreaking) and WGL_HUNTING_PATH_COUNT >= 2 then
                        return WGL_HUNTING_PATH_LENGTH
                    endif
                endif
            else
                set failedSolution = true
            endif
        endif
        set solution = solution + 1
    endloop
    set WGL_HUNTING_PATH_COUNT = 0
    set WGL_HUNTING_PATH_LENGTH = 0.0
    if not checkCollision and bestLength < WGL_HUNTING_MAX_PATH_LENGTH + 0.5 then
        return bestLength
    endif
    return -1.0
endfunction

function WGL_HuntingCatalogPathKind takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking, integer pathKind returns integer
    local real leadDistance
    local real turnRadius
    local real candidateLength
    local integer leadIndex = 0
    local integer side
    set WGL_HUNTING_CANDIDATE_COUNT = 0
    loop
        exitwhen leadIndex >= 3
        if leadIndex == 0 then
            set leadDistance = 0.0
        elseif leadIndex == 1 then
            set leadDistance = WGL_HUNTING_SHORT_LEAD_DISTANCE
        else
            set leadDistance = WGL_HUNTING_LONG_LEAD_DISTANCE
        endif
        set turnRadius = WGL_HUNTING_MIN_TURN_RADIUS
        loop
            exitwhen turnRadius > WGL_HUNTING_MAX_TURN_RADIUS + 0.01
            set side = -1
            loop
                exitwhen side > 1
                if pathKind == 2 then
                    set candidateLength = WGL_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, leadDistance, turnRadius, side, treeBreaking, false)
                else
                    set candidateLength = WGL_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, leadDistance, turnRadius, side, treeBreaking, false)
                endif
                if candidateLength > 0.0 then
                    set WGL_HUNTING_CANDIDATE_LEAD[WGL_HUNTING_CANDIDATE_COUNT] = leadDistance
                    set WGL_HUNTING_CANDIDATE_RADIUS[WGL_HUNTING_CANDIDATE_COUNT] = turnRadius
                    set WGL_HUNTING_CANDIDATE_LENGTH[WGL_HUNTING_CANDIDATE_COUNT] = candidateLength
                    set WGL_HUNTING_CANDIDATE_SIDE[WGL_HUNTING_CANDIDATE_COUNT] = side
                    set WGL_HUNTING_CANDIDATE_KIND[WGL_HUNTING_CANDIDATE_COUNT] = pathKind
                    set WGL_HUNTING_CANDIDATE_COUNT = WGL_HUNTING_CANDIDATE_COUNT + 1
                endif
                set side = side + 2
            endloop
            set turnRadius = turnRadius + WGL_HUNTING_TURN_RADIUS_STEP
        endloop
        set leadIndex = leadIndex + 1
    endloop
    return WGL_HUNTING_CANDIDATE_COUNT
endfunction

function WGL_HuntingPathReleasesTarget takes real targetX, real targetY, real releaseDistance returns boolean
    local integer index = 0
    local real dx
    local real dy
    local real releaseSquared = releaseDistance * releaseDistance
    loop
        exitwhen index >= WGL_HUNTING_PATH_COUNT
        set dx = WGL_HUNTING_PATH_X[index] - targetX
        set dy = WGL_HUNTING_PATH_Y[index] - targetY
        if dx * dx + dy * dy > releaseSquared then
            return true
        endif
        set index = index + 1
    endloop
    return false
endfunction

function WGL_HuntingResolvePathCandidates takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking, real releaseDistance returns boolean
    local real candidateLength
    local integer candidateIndex
    local integer bestIndex
    local integer lastIndex
    local integer bestKind
    local integer bestSide
    local real bestLead
    local real bestRadius
    loop
        exitwhen WGL_HUNTING_CANDIDATE_COUNT <= 0
        set bestIndex = 0
        set candidateIndex = 1
        loop
            exitwhen candidateIndex >= WGL_HUNTING_CANDIDATE_COUNT
            if WGL_HUNTING_CANDIDATE_LENGTH[candidateIndex] < WGL_HUNTING_CANDIDATE_LENGTH[bestIndex] then
                set bestIndex = candidateIndex
            endif
            set candidateIndex = candidateIndex + 1
        endloop
        set bestLead = WGL_HUNTING_CANDIDATE_LEAD[bestIndex]
        set bestRadius = WGL_HUNTING_CANDIDATE_RADIUS[bestIndex]
        set bestSide = WGL_HUNTING_CANDIDATE_SIDE[bestIndex]
        set bestKind = WGL_HUNTING_CANDIDATE_KIND[bestIndex]
        set lastIndex = WGL_HUNTING_CANDIDATE_COUNT - 1
        set WGL_HUNTING_CANDIDATE_LEAD[bestIndex] = WGL_HUNTING_CANDIDATE_LEAD[lastIndex]
        set WGL_HUNTING_CANDIDATE_RADIUS[bestIndex] = WGL_HUNTING_CANDIDATE_RADIUS[lastIndex]
        set WGL_HUNTING_CANDIDATE_LENGTH[bestIndex] = WGL_HUNTING_CANDIDATE_LENGTH[lastIndex]
        set WGL_HUNTING_CANDIDATE_SIDE[bestIndex] = WGL_HUNTING_CANDIDATE_SIDE[lastIndex]
        set WGL_HUNTING_CANDIDATE_KIND[bestIndex] = WGL_HUNTING_CANDIDATE_KIND[lastIndex]
        set WGL_HUNTING_CANDIDATE_COUNT = WGL_HUNTING_CANDIDATE_COUNT - 1
        if bestKind == 2 then
            set candidateLength = WGL_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, bestLead, bestRadius, bestSide, treeBreaking, true)
        else
            set candidateLength = WGL_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, bestLead, bestRadius, bestSide, treeBreaking, true)
        endif
        if candidateLength > 0.0 and (releaseDistance <= 0.0 or WGL_HuntingPathReleasesTarget(targetX, targetY, releaseDistance)) then
            return true
        endif
    endloop
    return false
endfunction

function WGL_HuntingPathFinalAngle takes real fallbackAngle returns real
    local integer index = WGL_HUNTING_PATH_COUNT - 1
    local real endX
    local real endY
    local real dx
    local real dy
    if index < 1 then
        return fallbackAngle
    endif
    set endX = WGL_HUNTING_PATH_X[index]
    set endY = WGL_HUNTING_PATH_Y[index]
    loop
        exitwhen index <= 0
        set index = index - 1
        set dx = endX - WGL_HUNTING_PATH_X[index]
        set dy = endY - WGL_HUNTING_PATH_Y[index]
        if dx * dx + dy * dy > 0.25 then
            return Atan2(dy, dx)
        endif
    endloop
    return fallbackAngle
endfunction

function WGL_HuntingAppendGuidePoint takes real x, real y returns nothing
    local integer count = WGL_PATH_WAYPOINT_COUNT
    local real lastX
    local real lastY
    local real dx
    local real dy
    if count > 0 then
        set lastX = WGL_PATH_WAYPOINT_X[count - 1]
        set lastY = WGL_PATH_WAYPOINT_Y[count - 1]
        set dx = x - lastX
        set dy = y - lastY
        if dx * dx + dy * dy <= 16.0 then
            return
        endif
    endif
    set WGL_PATH_WAYPOINT_X[count] = x
    set WGL_PATH_WAYPOINT_Y[count] = y
    set WGL_PATH_WAYPOINT_COUNT = count + 1
endfunction

function WGL_HuntingBuildDirectGuides takes real startX, real startY, real targetX, real targetY returns integer
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real distance = SquareRoot(dx * dx + dy * dy)
    local integer steps = R2I(distance / (2.0 * I2R(WGL_PATH_CELL_SIZE)) + 0.999)
    local integer index
    set WGL_PATH_WAYPOINT_COUNT = 0
    call WGL_HuntingAppendGuidePoint(startX, startY)
    if steps < 1 then
        set steps = 1
    endif
    set index = 1
    loop
        exitwhen index > steps
        call WGL_HuntingAppendGuidePoint(startX + dx * I2R(index) / I2R(steps), startY + dy * I2R(index) / I2R(steps))
        set index = index + 1
    endloop
    call WGL_HuntingAppendGuidePoint(targetX, targetY)
    return WGL_PATH_WAYPOINT_COUNT
endfunction

function WGL_HuntingBuildAStarGuides takes real startX, real startY, real targetX, real targetY returns integer
    local integer current = WGL_ASTAR_GOAL_NODE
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
        exitwhen current < 0 or count >= WGL_PATH_HEAP_CAP
        call WGL_PathEnsureCell(current)
        set WGL_PATH_RESULT_X[count] = ModuloInteger(current, WGL_PATH_WIDTH) + WGL_PATH_MIN_X
        set WGL_PATH_RESULT_Y[count] = current / WGL_PATH_WIDTH + WGL_PATH_MIN_Y
        set current = WGL_PATH_PARENT[current]
        set count = count + 1
    endloop
    if count <= 0 then
        return 0
    endif
    set index = 0
    set current = count - 1
    loop
        exitwhen index >= current
        set swap = WGL_PATH_RESULT_X[index]
        set WGL_PATH_RESULT_X[index] = WGL_PATH_RESULT_X[current]
        set WGL_PATH_RESULT_X[current] = swap
        set swap = WGL_PATH_RESULT_Y[index]
        set WGL_PATH_RESULT_Y[index] = WGL_PATH_RESULT_Y[current]
        set WGL_PATH_RESULT_Y[current] = swap
        set index = index + 1
        set current = current - 1
    endloop
    set WGL_PATH_WAYPOINT_COUNT = 0
    call WGL_HuntingAppendGuidePoint(startX, startY)
    set index = 0
    loop
        exitwhen index >= count
        set worldX = I2R(WGL_PATH_RESULT_X[index] * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
        set worldY = I2R(WGL_PATH_RESULT_Y[index] * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
        set guideDx = worldX - lastGuideX
        set guideDy = worldY - lastGuideY
        set guideDistanceSquared = guideDx * guideDx + guideDy * guideDy
        set appendGuide = index == 0 or guideDistanceSquared >= 4096.0
        if index > 0 and index + 1 < count then
            set stepX = WGL_PATH_RESULT_X[index] - WGL_PATH_RESULT_X[index - 1]
            set stepY = WGL_PATH_RESULT_Y[index] - WGL_PATH_RESULT_Y[index - 1]
            set nextX = WGL_PATH_RESULT_X[index + 1] - WGL_PATH_RESULT_X[index]
            set nextY = WGL_PATH_RESULT_Y[index + 1] - WGL_PATH_RESULT_Y[index]
            if stepX != nextX or stepY != nextY then
                set appendGuide = true
            endif
        endif
        if appendGuide then
            call WGL_HuntingAppendGuidePoint(worldX, worldY)
            set lastGuideX = worldX
            set lastGuideY = worldY
        endif
        set index = index + 1
    endloop
    call WGL_HuntingAppendGuidePoint(targetX, targetY)
    return WGL_PATH_WAYPOINT_COUNT
endfunction

function WGL_HuntingTryConnectionPath takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking returns boolean
    local real turnRadius
    local real candidateLength
    local real bestLength
    local integer radiusIndex = 0
    local integer side
    local integer bestSide
    if WGL_HuntingTryDirectPath(startX, startY, startAngle, targetX, targetY, treeBreaking) > 0.0 then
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
            set candidateLength = WGL_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 0.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set candidateLength = WGL_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 80.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set candidateLength = WGL_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 120.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set side = side + 2
        endloop
        if bestSide != 0 then
            if WGL_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 0.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
            if WGL_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 80.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
            if WGL_HuntingTryArcPath(startX, startY, startAngle, targetX, targetY, 120.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
        endif
        set bestLength = 999999.0
        set bestSide = 0
        set side = -1
        loop
            exitwhen side > 1
            set candidateLength = WGL_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, 80.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set candidateLength = WGL_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, 120.0, turnRadius, side, treeBreaking, false)
            if candidateLength > 0.0 and candidateLength < bestLength then
                set bestLength = candidateLength
                set bestSide = side
            endif
            set side = side + 2
        endloop
        if bestSide != 0 then
            if WGL_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, 80.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
            if WGL_HuntingTryDoubleArcPath(startX, startY, startAngle, targetX, targetY, 120.0, turnRadius, bestSide, treeBreaking, true) > 0.0 then
                return true
            endif
        endif
        set radiusIndex = radiusIndex + 1
    endloop
    return false
endfunction

function WGL_HuntingRoundElapsed takes nothing returns real
    if WGL_COOLDOWN_CLOCK == null then
        return 0.0
    endif
    return RMaxBJ(0.0, TimerGetElapsed(WGL_COOLDOWN_CLOCK) - WGL_HUNTING_ROUND_START_TIME)
endfunction

function WGL_HuntingTryAStarFallback takes real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking returns boolean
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
    if WGL_HUNTING_ROUND_ASTAR_ATTEMPTS >= WGL_HUNTING_ASTAR_MAX_ATTEMPTS then
        call WGL_LogRoute("event=HUNTING_ASTAR_SKIP reason=ROUND_BUDGET candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " attempt=" + I2S(WGL_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(WGL_HUNTING_ASTAR_MAX_ATTEMPTS) + " elapsed=" + R2S(WGL_HuntingRoundElapsed()))
        return false
    endif
    set WGL_HUNTING_ROUND_ASTAR_ATTEMPTS = WGL_HUNTING_ROUND_ASTAR_ATTEMPTS + 1
    if WGL_ROUTE_ACTIVE_JOB != null or WGL_ROUTE_JOB_QUEUE_COUNT > 0 then
        call WGL_LogRoute("event=HUNTING_ASTAR_SKIP reason=PLANNER_BUSY candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " attempt=" + I2S(WGL_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(WGL_HUNTING_ASTAR_MAX_ATTEMPTS) + " elapsed=" + R2S(WGL_HuntingRoundElapsed()))
        return false
    endif
    call WGL_AStarBeginExact(startX, startY, targetX, targetY, WGL_PATH_BOUND_MARGIN, 0, WGL_HUNTING_ASTAR_MAX_NODES)
    set status = WGL_ASTAR_STATUS
    loop
        exitwhen status != 0
        set status = WGL_AStarStepExact(WGL_HUNTING_ASTAR_SLICE_NODES)
    endloop
    if status == 3 then
        set waypointCount = WGL_HuntingBuildAStarGuides(startX, startY, targetX, targetY)
        set WGL_ASTAR_STATUS = 1
        set WGL_PATH_FAILURE = 0
    elseif status == 1 then
        set waypointCount = WGL_HuntingBuildDirectGuides(startX, startY, targetX, targetY)
    else
        set waypointCount = 0
    endif
    if waypointCount < 2 then
        call WGL_LogRoute("event=HUNTING_ASTAR_SKIP reason=NO_GRID_PATH candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " attempt=" + I2S(WGL_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(WGL_HUNTING_ASTAR_MAX_ATTEMPTS) + " status=" + I2S(status) + " explored=" + I2S(WGL_ASTAR_EXPLORED) + " elapsed=" + R2S(WGL_HuntingRoundElapsed()))
        return false
    endif
    call WGL_RouteResetPath()
    call WGL_RouteAppendPoint(startX, startY)
    loop
        exitwhen currentWaypoint >= waypointCount - 1
        set candidateWaypoint = waypointCount - 1
        set nextWaypoint = -1
        loop
            exitwhen candidateWaypoint <= currentWaypoint
            set connected = WGL_HuntingTryConnectionPath(currentX, currentY, currentAngle, WGL_PATH_WAYPOINT_X[candidateWaypoint], WGL_PATH_WAYPOINT_Y[candidateWaypoint], treeBreaking)
            if connected and WGL_ROUTE_PATH_LENGTH + WGL_HUNTING_PATH_LENGTH <= WGL_HUNTING_MAX_PATH_LENGTH + 0.5 then
                set nextWaypoint = candidateWaypoint
                exitwhen true
            endif
            set candidateWaypoint = candidateWaypoint - 1
        endloop
        if nextWaypoint < 0 then
            if currentWaypoint == 0 and WGL_ROUTE_PATH_LENGTH <= 0.5 and waypointCount >= 2 then
                set pivotX = WGL_PATH_WAYPOINT_X[1] - currentX
                set pivotY = WGL_PATH_WAYPOINT_Y[1] - currentY
                if pivotX * pivotX + pivotY * pivotY > 0.01 then
                    set pivotAngle = Atan2(pivotY, pivotX)
                    set candidateWaypoint = waypointCount - 1
                    set nextWaypoint = -1
                    loop
                        exitwhen candidateWaypoint <= currentWaypoint
                        set connected = WGL_HuntingTryConnectionPath(currentX, currentY, pivotAngle, WGL_PATH_WAYPOINT_X[candidateWaypoint], WGL_PATH_WAYPOINT_Y[candidateWaypoint], treeBreaking)
                        if connected and WGL_ROUTE_PATH_LENGTH + WGL_HUNTING_PATH_LENGTH <= WGL_HUNTING_MAX_PATH_LENGTH + 0.5 then
                            set nextWaypoint = candidateWaypoint
                            exitwhen true
                        endif
                        set candidateWaypoint = candidateWaypoint - 1
                    endloop
                    if nextWaypoint >= 0 then
                        set WGL_HUNTING_PATH_NEEDS_PIVOT = true
                        set WGL_HUNTING_PATH_PIVOT_ANGLE = pivotAngle
                        call WGL_LogRoute("event=HUNTING_ASTAR_PIVOT candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " angle=" + R2S(pivotAngle) + " guides=" + I2S(waypointCount))
                    endif
                endif
            endif
        endif
        if nextWaypoint < 0 then
            set WGL_HUNTING_PATH_NEEDS_PIVOT = false
            call WGL_LogRoute("event=HUNTING_ASTAR_SKIP reason=NO_SMOOTH_ROUTE candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " attempt=" + I2S(WGL_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(WGL_HUNTING_ASTAR_MAX_ATTEMPTS) + " partial=" + R2S(WGL_ROUTE_PATH_LENGTH) + " remaining=" + R2S(RMaxBJ(0.0, WGL_HUNTING_MAX_PATH_LENGTH - WGL_ROUTE_PATH_LENGTH)) + " anchor=" + I2S(currentWaypoint) + " guides=" + I2S(waypointCount) + " explored=" + I2S(WGL_ASTAR_EXPLORED) + " elapsed=" + R2S(WGL_HuntingRoundElapsed()))
            return false
        endif
        set index = 1
        loop
            exitwhen index >= WGL_HUNTING_PATH_COUNT
            call WGL_RouteAppendPoint(WGL_HUNTING_PATH_X[index], WGL_HUNTING_PATH_Y[index])
            set index = index + 1
        endloop
        set currentX = WGL_PATH_WAYPOINT_X[nextWaypoint]
        set currentY = WGL_PATH_WAYPOINT_Y[nextWaypoint]
        set currentAngle = WGL_HuntingPathFinalAngle(currentAngle)
        set currentWaypoint = nextWaypoint
    endloop
    set WGL_HUNTING_PATH_COUNT = WGL_ROUTE_PATH_COUNT
    set WGL_HUNTING_PATH_LENGTH = WGL_ROUTE_PATH_LENGTH
    set index = 0
    loop
        exitwhen index >= WGL_HUNTING_PATH_COUNT
        set WGL_HUNTING_PATH_X[index] = WGL_ROUTE_PATH_X[index]
        set WGL_HUNTING_PATH_Y[index] = WGL_ROUTE_PATH_Y[index]
        set index = index + 1
    endloop
    call WGL_LogRoute("event=HUNTING_ASTAR_ROUTE radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " length=" + R2S(WGL_HUNTING_PATH_LENGTH) + " points=" + I2S(WGL_HUNTING_PATH_COUNT) + " candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " attempt=" + I2S(WGL_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(WGL_HUNTING_ASTAR_MAX_ATTEMPTS) + " explored=" + I2S(WGL_ASTAR_EXPLORED) + " elapsed=" + R2S(WGL_HuntingRoundElapsed()) + " guides=" + I2S(waypointCount))
    return true
endfunction

function WGL_HuntingFindPath takes unit caster, real startX, real startY, real startAngle, real targetX, real targetY, boolean treeBreaking, real releaseDistance, boolean allowAStar returns boolean
    local real directLength
    set WGL_HUNTING_PATH_NEEDS_PIVOT = false
    call WGL_LoadBuildingBlocks(startX, startY, WGL_HUNTING_MAX_PATH_LENGTH)
    if treeBreaking then
        set WGL_TREE_BLOCK_ACTIVE = false
        set WGL_TREE_BLOCK_CELLS = 0
    else
        call WGL_LoadTreeBlocks(caster, startX, startY, WGL_HUNTING_MAX_PATH_LENGTH)
    endif
    set directLength = WGL_HuntingTryDirectPath(startX, startY, startAngle, targetX, targetY, treeBreaking)
    if directLength > 0.0 and (releaseDistance <= 0.0 or WGL_HuntingPathReleasesTarget(targetX, targetY, releaseDistance)) then
        return true
    endif
    if WGL_HuntingCatalogPathKind(startX, startY, startAngle, targetX, targetY, treeBreaking, 1) > 0 then
        if WGL_HuntingResolvePathCandidates(startX, startY, startAngle, targetX, targetY, treeBreaking, releaseDistance) then
            return true
        endif
    endif
    if WGL_HuntingCatalogPathKind(startX, startY, startAngle, targetX, targetY, treeBreaking, 2) > 0 then
        if WGL_HuntingResolvePathCandidates(startX, startY, startAngle, targetX, targetY, treeBreaking, releaseDistance) then
            return true
        endif
    endif
    if allowAStar and releaseDistance <= 0.0 then
        if WGL_HuntingTryAStarFallback(startX, startY, startAngle, targetX, targetY, treeBreaking) then
            return true
        endif
    endif
    set WGL_HUNTING_PATH_NEEDS_PIVOT = false
    set WGL_HUNTING_PATH_COUNT = 0
    set WGL_HUNTING_PATH_LENGTH = 0.0
    return false
endfunction

function WGL_PointSegmentDistanceSquared takes real px, real py, real startX, real startY, real endX, real endY returns real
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

function WGL_HuntingContactRadius takes unit caster, unit victim, real damageRadius returns real
    local real contactBonus = RMaxBJ(0.0, damageRadius - WGL_CHARGE_RADIUS)
    local real casterCollision
    local real victimCollision
    set casterCollision = BlzGetUnitCollisionSize(caster)
    if casterCollision < 0.0 then
        set casterCollision = 0.0
    endif
    set victimCollision = BlzGetUnitCollisionSize(victim)
    if victimCollision < 0.0 then
        set victimCollision = 0.0
    endif
    return casterCollision + victimCollision + WGL_HUNTING_CONTACT_PADDING + contactBonus
endfunction

function WGL_HuntingTargetWithinReleaseDistance takes unit caster, unit victim, real damageRadius, real casterX, real casterY returns boolean
    local real releaseRadius
    local real dx
    local real dy
    if not WGL_IsHuntingTarget(caster, victim) then
        return false
    endif
    set releaseRadius = WGL_HuntingContactRadius(caster, victim, damageRadius) + WGL_HUNTING_CONTACT_RELEASE_MARGIN
    set dx = GetUnitX(victim) - casterX
    set dy = GetUnitY(victim) - casterY
    return dx * dx + dy * dy <= releaseRadius * releaseRadius
endfunction

function WGL_HuntingAppendPassThrough takes unit caster, real startX, real startY, real targetX, real targetY, boolean treeBreaking returns boolean
    local integer index = WGL_HUNTING_PATH_COUNT - 2
    local integer distanceIndex = 0
    local integer directionIndex
    local integer originalCount = WGL_HUNTING_PATH_COUNT
    local real originalLength = WGL_HUNTING_PATH_LENGTH
    local real dx
    local real dy
    local real distance
    local real approachAngle
    local real candidateDistance
    local real candidateAngle
    local real candidateX
    local real candidateY
    if WGL_HUNTING_PATH_COUNT < 2 then
        return false
    endif
    loop
        exitwhen index < 0
        set dx = targetX - WGL_HUNTING_PATH_X[index]
        set dy = targetY - WGL_HUNTING_PATH_Y[index]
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
        exitwhen WGL_HUNTING_ENDPOINT_SEARCH_DIRECTIONS < 1
        set candidateDistance = WGL_HUNTING_PASSTHROUGH_DISTANCE + I2R(distanceIndex) * WGL_HUNTING_ENDPOINT_DISTANCE_STEP
        exitwhen candidateDistance > WGL_HUNTING_ENDPOINT_MAX_DISTANCE + 0.5
        set directionIndex = 0
        loop
            exitwhen directionIndex >= WGL_HUNTING_ENDPOINT_SEARCH_DIRECTIONS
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
            if WGL_HuntingEndpointPointClear(caster, candidateX, candidateY, treeBreaking) then
                set WGL_HUNTING_PATH_COUNT = originalCount
                set WGL_HUNTING_PATH_LENGTH = originalLength
                if WGL_HuntingAppendStraight(targetX, targetY, candidateX, candidateY, treeBreaking) and WGL_HUNTING_PATH_LENGTH <= WGL_HUNTING_MAX_PATH_LENGTH + 0.5 then
                    return true
                endif
            endif
            set WGL_HUNTING_PATH_COUNT = originalCount
            set WGL_HUNTING_PATH_LENGTH = originalLength
            set directionIndex = directionIndex + 1
        endloop
        set distanceIndex = distanceIndex + 1
    endloop
    set WGL_HUNTING_PATH_COUNT = originalCount
    set WGL_HUNTING_PATH_LENGTH = originalLength
    return false
endfunction

function WGL_HuntingAppendRelaxedEndpoint takes unit caster, real startX, real startY, real targetX, real targetY, boolean treeBreaking returns boolean
    local integer index = WGL_HUNTING_PATH_COUNT - 2
    local integer distanceIndex = 0
    local integer directionIndex
    local integer originalCount = WGL_HUNTING_PATH_COUNT
    local real originalLength = WGL_HUNTING_PATH_LENGTH
    local real dx
    local real dy
    local real distance
    local real approachAngle
    local real candidateDistance
    local real candidateAngle
    local real candidateX
    local real candidateY
    if WGL_HUNTING_PATH_COUNT < 2 then
        return false
    endif
    loop
        exitwhen index < 0
        set dx = targetX - WGL_HUNTING_PATH_X[index]
        set dy = targetY - WGL_HUNTING_PATH_Y[index]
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
        set candidateDistance = WGL_HUNTING_PASSTHROUGH_DISTANCE + I2R(distanceIndex) * WGL_HUNTING_ENDPOINT_DISTANCE_STEP
        set directionIndex = 0
        loop
            exitwhen directionIndex >= WGL_HUNTING_ENDPOINT_SEARCH_DIRECTIONS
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
            if WGL_HuntingPointClear(candidateX, candidateY, treeBreaking) then
                set WGL_HUNTING_PATH_COUNT = originalCount
                set WGL_HUNTING_PATH_LENGTH = originalLength
                if WGL_HuntingAppendStraight(targetX, targetY, candidateX, candidateY, treeBreaking) and WGL_HUNTING_PATH_LENGTH <= WGL_HUNTING_MAX_PATH_LENGTH + 0.5 then
                    return true
                endif
            endif
            set WGL_HUNTING_PATH_COUNT = originalCount
            set WGL_HUNTING_PATH_LENGTH = originalLength
            set directionIndex = directionIndex + 1
        endloop
        set distanceIndex = distanceIndex + 1
    endloop
    set WGL_HUNTING_PATH_COUNT = originalCount
    set WGL_HUNTING_PATH_LENGTH = originalLength
    if WGL_HuntingPointClear(targetX, targetY, treeBreaking) then
        return true
    endif
    return false
endfunction

function WGL_HuntingEvaluateRouteHits takes unit caster, group alreadyHit, real damageRadius returns nothing
    local group scan = WGL_CHARGE_CANDIDATE_GROUP
    local group routeEnemies = WGL_HUNTING_ROUND_ENEMIES
    local unit victim
    local integer pathIndex
    local integer pathCount = WGL_HUNTING_PATH_COUNT
    local real contactRadius
    local real distanceSquared
    local real minX = WGL_HUNTING_PATH_X[0]
    local real maxX = WGL_HUNTING_PATH_X[0]
    local real minY = WGL_HUNTING_PATH_Y[0]
    local real maxY = WGL_HUNTING_PATH_Y[0]
    local real victimX
    local real victimY
    local integer newHits = 0
    local integer totalHits = 0
    local boolean victimHit
    set WGL_HUNTING_ROUTE_NEW_HITS = 0
    set WGL_HUNTING_ROUTE_TOTAL_HITS = 0
    if caster == null or GetUnitTypeId(caster) == 0 or pathCount < 2 then
        return
    endif
    if scan == null then
        set scan = CreateGroup()
        set WGL_CHARGE_CANDIDATE_GROUP = scan
    else
        call GroupClear(scan)
    endif
    set pathIndex = 1
    loop
        exitwhen pathIndex >= pathCount
        set minX = RMinBJ(minX, WGL_HUNTING_PATH_X[pathIndex])
        set maxX = RMaxBJ(maxX, WGL_HUNTING_PATH_X[pathIndex])
        set minY = RMinBJ(minY, WGL_HUNTING_PATH_Y[pathIndex])
        set maxY = RMaxBJ(maxY, WGL_HUNTING_PATH_Y[pathIndex])
        set pathIndex = pathIndex + 1
    endloop
    if routeEnemies != null then
        call GroupAddGroup(routeEnemies, scan)
    else
        call GroupEnumUnitsInRange(scan, GetUnitX(caster), GetUnitY(caster), WGL_HUNTING_MAX_PATH_LENGTH + WGL_HUNTING_CONTACT_SCAN_RADIUS + damageRadius, null)
    endif
    loop
        set victim = FirstOfGroup(scan)
        exitwhen victim == null
        call GroupRemoveUnit(scan, victim)
        if WGL_IsHuntingTarget(caster, victim) then
            set contactRadius = WGL_HuntingContactRadius(caster, victim, damageRadius)
            set victimX = GetUnitX(victim)
            set victimY = GetUnitY(victim)
            set victimHit = victimX >= minX - contactRadius and victimX <= maxX + contactRadius and victimY >= minY - contactRadius and victimY <= maxY + contactRadius
            set pathIndex = 0
            if victimHit then
                set victimHit = false
                loop
                    exitwhen pathIndex >= pathCount - 1
                    set distanceSquared = WGL_PointSegmentDistanceSquared(victimX, victimY, WGL_HUNTING_PATH_X[pathIndex], WGL_HUNTING_PATH_Y[pathIndex], WGL_HUNTING_PATH_X[pathIndex + 1], WGL_HUNTING_PATH_Y[pathIndex + 1])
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
    set WGL_HUNTING_ROUTE_NEW_HITS = newHits
    set WGL_HUNTING_ROUTE_TOTAL_HITS = totalHits
endfunction

function WGL_HuntingPathTurnCount takes nothing returns integer
    local integer index = 1
    local integer turnCount = 0
    local real dx
    local real dy
    local real distance
    local real angle
    local real previousAngle = 0.0
    local boolean hasPrevious = false
    loop
        exitwhen index >= WGL_HUNTING_PATH_COUNT
        set dx = WGL_HUNTING_PATH_X[index] - WGL_HUNTING_PATH_X[index - 1]
        set dy = WGL_HUNTING_PATH_Y[index] - WGL_HUNTING_PATH_Y[index - 1]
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

function WGL_HuntingRouteIsBetter takes integer newHits, integer totalHits, real pathLength, integer turnCount returns boolean
    if newHits != WGL_HUNTING_BEST_ROUTE_NEW_HITS then
        return newHits > WGL_HUNTING_BEST_ROUTE_NEW_HITS
    endif
    if totalHits != WGL_HUNTING_BEST_ROUTE_TOTAL_HITS then
        return totalHits > WGL_HUNTING_BEST_ROUTE_TOTAL_HITS
    endif
    if RAbsBJ(pathLength - WGL_HUNTING_BEST_PATH_LENGTH) > 0.5 then
        return pathLength < WGL_HUNTING_BEST_PATH_LENGTH
    endif
    return turnCount < WGL_HUNTING_BEST_ROUTE_TURN_COUNT
endfunction

function WGL_HuntingFallbackRouteIsBetter takes integer newHits, integer totalHits, real pathLength, integer turnCount returns boolean
    if newHits != WGL_HUNTING_FALLBACK_ROUTE_NEW_HITS then
        return newHits > WGL_HUNTING_FALLBACK_ROUTE_NEW_HITS
    endif
    if totalHits != WGL_HUNTING_FALLBACK_ROUTE_TOTAL_HITS then
        return totalHits > WGL_HUNTING_FALLBACK_ROUTE_TOTAL_HITS
    endif
    if RAbsBJ(pathLength - WGL_HUNTING_FALLBACK_PATH_LENGTH) > 0.5 then
        return pathLength < WGL_HUNTING_FALLBACK_PATH_LENGTH
    endif
    return turnCount < WGL_HUNTING_FALLBACK_ROUTE_TURN_COUNT
endfunction

function WGL_HuntingStoreBestRoute takes real targetRadius, boolean releaseFallback, integer newHits, integer totalHits, real pathLength, integer turnCount returns nothing
    local integer index = 0
    set WGL_HUNTING_BEST_ROUTE_NEW_HITS = newHits
    set WGL_HUNTING_BEST_ROUTE_TOTAL_HITS = totalHits
    set WGL_HUNTING_BEST_ROUTE_TURN_COUNT = turnCount
    set WGL_HUNTING_BEST_PATH_COUNT = WGL_HUNTING_PATH_COUNT
    set WGL_HUNTING_BEST_PATH_LENGTH = pathLength
    set WGL_HUNTING_BEST_TARGET_RADIUS = targetRadius
    set WGL_HUNTING_BEST_RELEASE_FALLBACK = releaseFallback
    set WGL_HUNTING_BEST_PATH_NEEDS_PIVOT = WGL_HUNTING_PATH_NEEDS_PIVOT
    set WGL_HUNTING_BEST_PATH_PIVOT_ANGLE = WGL_HUNTING_PATH_PIVOT_ANGLE
    loop
        exitwhen index >= WGL_HUNTING_PATH_COUNT
        set WGL_HUNTING_BEST_PATH_X[index] = WGL_HUNTING_PATH_X[index]
        set WGL_HUNTING_BEST_PATH_Y[index] = WGL_HUNTING_PATH_Y[index]
        set index = index + 1
    endloop
endfunction

function WGL_HuntingStoreFallbackRoute takes real targetRadius, boolean releaseFallback, integer newHits, integer totalHits, real pathLength, integer turnCount returns nothing
    local integer index = 0
    set WGL_HUNTING_FALLBACK_ROUTE_NEW_HITS = newHits
    set WGL_HUNTING_FALLBACK_ROUTE_TOTAL_HITS = totalHits
    set WGL_HUNTING_FALLBACK_ROUTE_TURN_COUNT = turnCount
    set WGL_HUNTING_FALLBACK_PATH_COUNT = WGL_HUNTING_PATH_COUNT
    set WGL_HUNTING_FALLBACK_PATH_LENGTH = pathLength
    set WGL_HUNTING_FALLBACK_ROUTE_TARGET_RADIUS = targetRadius
    set WGL_HUNTING_FALLBACK_RELEASE_FALLBACK = releaseFallback
    set WGL_HUNTING_FALLBACK_PATH_NEEDS_PIVOT = WGL_HUNTING_PATH_NEEDS_PIVOT
    set WGL_HUNTING_FALLBACK_PATH_PIVOT_ANGLE = WGL_HUNTING_PATH_PIVOT_ANGLE
    set WGL_HUNTING_FALLBACK_STOP_AFTER = true
    loop
        exitwhen index >= WGL_HUNTING_PATH_COUNT
        set WGL_HUNTING_FALLBACK_PATH_X[index] = WGL_HUNTING_PATH_X[index]
        set WGL_HUNTING_FALLBACK_PATH_Y[index] = WGL_HUNTING_PATH_Y[index]
        set index = index + 1
    endloop
endfunction

function WGL_HuntingChooseTarget takes unit caster, group markedTargets, unit previousTarget, real searchRadius, boolean preferFarthest returns unit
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
    set scan = WGL_CHARGE_CANDIDATE_GROUP
    if scan == null then
        set scan = CreateGroup()
        set WGL_CHARGE_CANDIDATE_GROUP = scan
    else
        call GroupClear(scan)
    endif
    call GroupEnumUnitsInRange(scan, WGL_HUNTING_PLAN_START_X, WGL_HUNTING_PLAN_START_Y, searchRadius, null)
    loop
        set victim = FirstOfGroup(scan)
        exitwhen victim == null
        call GroupRemoveUnit(scan, victim)
        if WGL_IsHuntingTarget(caster, victim) and not HaveSavedInteger(WGL_CHARGE_HT, WGL_HUNTING_REJECTED_PARENT, GetHandleId(victim)) then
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
            set dx = GetUnitX(victim) - WGL_HUNTING_PLAN_START_X
            set dy = GetUnitY(victim) - WGL_HUNTING_PLAN_START_Y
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

function WGL_HuntingBeginPlanningRound takes integer timerId, unit caster returns nothing
    local group routeEnemies = WGL_HUNTING_ROUND_ENEMIES
    local real scanRadius = WGL_HUNTING_MAX_PATH_LENGTH + WGL_HUNTING_CONTACT_SCAN_RADIUS + LoadReal(WGL_CHARGE_HT, timerId, 49)
    local boolean preplan = LoadInteger(WGL_CHARGE_HT, timerId, 123) != 0
    local real planX
    local real planY
    local real planAngle
    if preplan then
        set planX = LoadReal(WGL_CHARGE_HT, timerId, 120)
        set planY = LoadReal(WGL_CHARGE_HT, timerId, 121)
        set planAngle = LoadReal(WGL_CHARGE_HT, timerId, 122)
        call SaveInteger(WGL_CHARGE_HT, timerId, 133, LoadInteger(WGL_CHARGE_HT, timerId, 71) + 2)
    else
        set planX = GetUnitX(caster)
        set planY = GetUnitY(caster)
        set planAngle = LoadReal(WGL_CHARGE_HT, timerId, 26)
        call SaveInteger(WGL_CHARGE_HT, timerId, 133, LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1)
    endif
    set WGL_HUNTING_PLAN_START_X = planX
    set WGL_HUNTING_PLAN_START_Y = planY
    set WGL_HUNTING_PLAN_ANGLE = planAngle
    set WGL_HUNTING_PLAN_OWNER = timerId
    call FlushChildHashtable(WGL_CHARGE_HT, WGL_HUNTING_REJECTED_PARENT)
    set WGL_HUNTING_ROUND_CANDIDATES = 0
    set WGL_HUNTING_ROUND_ROUTE_CANDIDATES = 0
    set WGL_HUNTING_ROUND_ASTAR_ATTEMPTS = 0
    set WGL_HUNTING_ROUND_OUTER_CANDIDATES = 0
    set WGL_HUNTING_ROUND_OUTER_ONLY = false
    set WGL_HUNTING_BEST_TARGET = null
    set WGL_HUNTING_FALLBACK_TARGET = null
    set WGL_HUNTING_BEST_STOP_AFTER = false
    set WGL_HUNTING_FALLBACK_STOP_AFTER = false
    set WGL_HUNTING_BEST_ROUTE_NEW_HITS = 0
    set WGL_HUNTING_BEST_ROUTE_TOTAL_HITS = 0
    set WGL_HUNTING_BEST_ROUTE_TURN_COUNT = 0
    set WGL_HUNTING_BEST_PATH_COUNT = 0
    set WGL_HUNTING_BEST_PATH_LENGTH = 0.0
    set WGL_HUNTING_BEST_TARGET_RADIUS = 0.0
    set WGL_HUNTING_BEST_RELEASE_FALLBACK = false
    set WGL_HUNTING_BEST_PATH_NEEDS_PIVOT = false
    set WGL_HUNTING_BEST_PATH_PIVOT_ANGLE = 0.0
    set WGL_HUNTING_FALLBACK_ROUTE_NEW_HITS = 0
    set WGL_HUNTING_FALLBACK_ROUTE_TOTAL_HITS = 0
    set WGL_HUNTING_FALLBACK_ROUTE_TURN_COUNT = 0
    set WGL_HUNTING_FALLBACK_PATH_COUNT = 0
    set WGL_HUNTING_FALLBACK_PATH_LENGTH = 0.0
    set WGL_HUNTING_FALLBACK_ROUTE_TARGET_RADIUS = 0.0
    set WGL_HUNTING_FALLBACK_RELEASE_FALLBACK = false
    set WGL_HUNTING_FALLBACK_PATH_NEEDS_PIVOT = false
    set WGL_HUNTING_FALLBACK_PATH_PIVOT_ANGLE = 0.0
    if WGL_COOLDOWN_CLOCK != null then
        set WGL_HUNTING_ROUND_START_TIME = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    else
        set WGL_HUNTING_ROUND_START_TIME = 0.0
    endif
    if routeEnemies == null then
        set routeEnemies = CreateGroup()
        set WGL_HUNTING_ROUND_ENEMIES = routeEnemies
    else
        call GroupClear(routeEnemies)
    endif
    call GroupEnumUnitsInRange(routeEnemies, planX, planY, scanRadius, null)
    call SaveInteger(WGL_CHARGE_HT, timerId, 100, WGL_HUNTING_STATE_ACTIVE)
    set routeEnemies = null
endfunction

function WGL_HuntingRangeForUnit takes unit caster returns real
    local integer playerId
    local integer mode
    if caster == null or GetUnitTypeId(caster) == 0 then
        return WGL_HUNTING_NEARBY_TARGET_RADIUS
    endif
    set playerId = GetPlayerId(GetOwningPlayer(caster))
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        return WGL_HUNTING_NEARBY_TARGET_RADIUS
    endif
    set mode = WGL_HUNTING_RANGES[playerId]
    if mode == WGL_HUNTING_RANGE_MEDIUM then
        return WGL_HUNTING_NEARBY_TARGET_RADIUS + 100.0
    elseif mode == WGL_HUNTING_RANGE_HIGH then
        return WGL_HUNTING_NEARBY_TARGET_RADIUS + 200.0
    endif
    return WGL_HUNTING_NEARBY_TARGET_RADIUS
endfunction

function WGL_HuntingFallbackRangeForUnit takes unit caster returns real
    return WGL_HuntingRangeForUnit(caster) + (WGL_HUNTING_FALLBACK_TARGET_RADIUS - WGL_HUNTING_NEARBY_TARGET_RADIUS)
endfunction

function WGL_HuntingSelectTarget takes integer timerId, unit caster, group markedTargets, unit previousTarget returns unit
    local unit target
    local unit attemptedTarget
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local real startX = WGL_HUNTING_PLAN_START_X
    local real startY = WGL_HUNTING_PLAN_START_Y
    local real startAngle = WGL_HUNTING_PLAN_ANGLE
    local real huntingRadius = WGL_HuntingRangeForUnit(caster)
    local real fallbackRadius = WGL_HuntingFallbackRangeForUnit(caster)
    local real damageRadius = LoadReal(WGL_CHARGE_HT, timerId, 49)
    local real routeLength
    local real candidateTargetRadius
    local real targetX
    local real targetY
    local real releaseDistance = 0.0
    local boolean treeBreaking = WGL_AgilityNode(caster, 'T616')
    local boolean pathPrepared
    local boolean releaseFallback
    local boolean routeReady
    local boolean relaxedRoute
    local boolean finalPursuit = LoadInteger(WGL_CHARGE_HT, timerId, 133) >= WGL_HuntingRequiredPursuits(caster)
    local boolean stopAfterRoute
    local integer routeTurnCount
    if WGL_HUNTING_ROUND_OUTER_ONLY or WGL_HUNTING_ROUND_ASTAR_ATTEMPTS >= WGL_HUNTING_ASTAR_MAX_ATTEMPTS then
        set WGL_HUNTING_ROUND_OUTER_ONLY = true
            set WGL_HUNTING_ROUND_TARGET_RADIUS = fallbackRadius
            set target = WGL_HuntingChooseTarget(caster, markedTargets, previousTarget, fallbackRadius, false)
    else
            set WGL_HUNTING_ROUND_TARGET_RADIUS = huntingRadius
            set target = WGL_HuntingChooseTarget(caster, markedTargets, previousTarget, huntingRadius, true)
        if target == null then
                set WGL_HUNTING_ROUND_TARGET_RADIUS = fallbackRadius
                set target = WGL_HuntingChooseTarget(caster, markedTargets, previousTarget, fallbackRadius, false)
        endif
    endif
    if target == null then
        set hitGroup = null
        return null
    endif
    set attemptedTarget = target
        if WGL_HUNTING_ROUND_TARGET_RADIUS == fallbackRadius then
        set WGL_HUNTING_ROUND_OUTER_CANDIDATES = WGL_HUNTING_ROUND_OUTER_CANDIDATES + 1
    endif
    set WGL_HUNTING_ROUND_CANDIDATES = WGL_HUNTING_ROUND_CANDIDATES + 1
    set targetX = GetUnitX(target)
    set targetY = GetUnitY(target)
    if WGL_HuntingTargetWithinReleaseDistance(caster, target, damageRadius, startX, startY) then
        set releaseDistance = WGL_HuntingContactRadius(caster, target, damageRadius) + WGL_HUNTING_CONTACT_RELEASE_MARGIN
    endif
    set pathPrepared = false
    set releaseFallback = false
    if WGL_HuntingFindPath(caster, startX, startY, startAngle, targetX, targetY, treeBreaking, releaseDistance, not WGL_HUNTING_ROUND_OUTER_ONLY) then
        set pathPrepared = true
    endif
    if releaseDistance > 0.0 then
        if not pathPrepared then
            if WGL_HuntingFindPath(caster, startX, startY, startAngle, targetX, targetY, treeBreaking, 0.0, not WGL_HUNTING_ROUND_OUTER_ONLY) then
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
            set routeReady = WGL_HuntingAppendRelaxedEndpoint(caster, startX, startY, targetX, targetY, treeBreaking)
            set relaxedRoute = routeReady
        else
            set routeReady = WGL_HuntingAppendPassThrough(caster, startX, startY, targetX, targetY, treeBreaking)
            if not routeReady and WGL_HuntingAppendRelaxedEndpoint(caster, startX, startY, targetX, targetY, treeBreaking) then
                set routeReady = true
                set relaxedRoute = true
                set stopAfterRoute = true
            endif
        endif
        if routeReady then
            set WGL_HUNTING_ROUND_ROUTE_CANDIDATES = WGL_HUNTING_ROUND_ROUTE_CANDIDATES + 1
            set routeLength = WGL_HUNTING_PATH_LENGTH
            call WGL_HuntingEvaluateRouteHits(caster, hitGroup, damageRadius)
            set routeTurnCount = WGL_HuntingPathTurnCount()
            call WGL_LogRoute("event=HUNTING_ROUTE_EVALUATE candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " routes=" + I2S(WGL_HUNTING_ROUND_ROUTE_CANDIDATES) + "/" + I2S(WGL_HUNTING_MAX_ROUTE_CANDIDATES) + " new=" + I2S(WGL_HUNTING_ROUTE_NEW_HITS) + " total=" + I2S(WGL_HUNTING_ROUTE_TOTAL_HITS) + " length=" + R2S(routeLength) + " turns=" + I2S(routeTurnCount) + " target=" + I2S(GetUnitTypeId(target)) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " relaxed=" + WGL_DebugBool(relaxedRoute) + " exit=" + WGL_DebugBool(stopAfterRoute))
            if stopAfterRoute then
                if WGL_HUNTING_FALLBACK_TARGET == null or WGL_HuntingFallbackRouteIsBetter(WGL_HUNTING_ROUTE_NEW_HITS, WGL_HUNTING_ROUTE_TOTAL_HITS, routeLength, routeTurnCount) then
                    set WGL_HUNTING_FALLBACK_TARGET = target
                    set candidateTargetRadius = WGL_HUNTING_ROUND_TARGET_RADIUS
                    call WGL_HuntingStoreFallbackRoute(candidateTargetRadius, releaseFallback, WGL_HUNTING_ROUTE_NEW_HITS, WGL_HUNTING_ROUTE_TOTAL_HITS, routeLength, routeTurnCount)
                endif
            elseif WGL_HUNTING_BEST_TARGET == null or WGL_HuntingRouteIsBetter(WGL_HUNTING_ROUTE_NEW_HITS, WGL_HUNTING_ROUTE_TOTAL_HITS, routeLength, routeTurnCount) then
                set WGL_HUNTING_BEST_TARGET = target
                set candidateTargetRadius = WGL_HUNTING_ROUND_TARGET_RADIUS
                call WGL_HuntingStoreBestRoute(candidateTargetRadius, releaseFallback, WGL_HUNTING_ROUTE_NEW_HITS, WGL_HUNTING_ROUTE_TOTAL_HITS, routeLength, routeTurnCount)
            endif
        else
            call WGL_LogRoute("event=HUNTING_TARGET_SKIP reason=UNSAFE_ENDPOINT candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " target=" + I2S(GetUnitTypeId(target)) + " handle=" + I2S(GetHandleId(target)))
        endif
    else
        call WGL_LogRoute("event=HUNTING_TARGET_SKIP reason=NO_PATH candidate=" + I2S(WGL_HUNTING_ROUND_CANDIDATES) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " attempts=" + I2S(WGL_HUNTING_ROUND_ASTAR_ATTEMPTS) + "/" + I2S(WGL_HUNTING_ASTAR_MAX_ATTEMPTS) + " outerOnly=" + WGL_DebugBool(WGL_HUNTING_ROUND_OUTER_ONLY) + " aStar=" + WGL_DebugBool(not WGL_HUNTING_ROUND_OUTER_ONLY) + " elapsed=" + R2S(WGL_HuntingRoundElapsed()) + " target=" + I2S(GetUnitTypeId(target)) + " handle=" + I2S(GetHandleId(target)) + " releaseDistance=" + R2S(releaseDistance))
    endif
    call SaveInteger(WGL_CHARGE_HT, WGL_HUNTING_REJECTED_PARENT, GetHandleId(target), 1)
    if WGL_HUNTING_ROUND_ASTAR_ATTEMPTS >= WGL_HUNTING_ASTAR_MAX_ATTEMPTS then
        set WGL_HUNTING_ROUND_OUTER_ONLY = true
    endif
    set target = null
    set hitGroup = null
    return attemptedTarget
endfunction

function WGL_HuntingInstallPath takes integer timerId returns nothing
    local integer index = 0
    call SaveReal(WGL_CHARGE_HT, timerId, 61, WGL_HUNTING_PATH_LENGTH)
    call SaveInteger(WGL_CHARGE_HT, timerId, 62, WGL_HUNTING_PATH_COUNT)
    call SaveInteger(WGL_CHARGE_HT, timerId, 63, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 64, 0)
    if WGL_HUNTING_PATH_NEEDS_PIVOT then
        call SaveInteger(WGL_CHARGE_HT, timerId, 90, 1)
        call SaveReal(WGL_CHARGE_HT, timerId, 91, LoadReal(WGL_CHARGE_HT, timerId, 26))
        call SaveReal(WGL_CHARGE_HT, timerId, 92, WGL_HUNTING_PATH_PIVOT_ANGLE)
        call SaveInteger(WGL_CHARGE_HT, timerId, 93, 0)
        call SaveInteger(WGL_CHARGE_HT, timerId, 94, WGL_HUNTING_PIVOT_TICKS)
        call WGL_LogRoute("event=HUNTING_PIVOT angle=" + R2S(WGL_HUNTING_PATH_PIVOT_ANGLE) + " ticks=" + I2S(WGL_HUNTING_PIVOT_TICKS))
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 90, 0)
        call RemoveSavedReal(WGL_CHARGE_HT, timerId, 91)
        call RemoveSavedReal(WGL_CHARGE_HT, timerId, 92)
        call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 93)
        call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 94)
    endif
    loop
        exitwhen index >= WGL_HUNTING_PATH_COUNT
        call SaveReal(WGL_CHARGE_HT, timerId, 3000 + index, WGL_HUNTING_PATH_X[index])
        call SaveReal(WGL_CHARGE_HT, timerId, 4000 + index, WGL_HUNTING_PATH_Y[index])
        set index = index + 1
    endloop
endfunction

function WGL_HuntingInstalledFinalAngle takes integer timerId returns real
    local integer count = LoadInteger(WGL_CHARGE_HT, timerId, 62)
    local integer index = count - 1
    local real endX
    local real endY
    local real dx
    local real dy
    if count < 2 then
        return LoadReal(WGL_CHARGE_HT, timerId, 26)
    endif
    set endX = LoadReal(WGL_CHARGE_HT, timerId, 3000 + index)
    set endY = LoadReal(WGL_CHARGE_HT, timerId, 4000 + index)
    loop
        exitwhen index <= 0
        set index = index - 1
        set dx = endX - LoadReal(WGL_CHARGE_HT, timerId, 3000 + index)
        set dy = endY - LoadReal(WGL_CHARGE_HT, timerId, 4000 + index)
        if dx * dx + dy * dy > 0.25 then
            return Atan2(dy, dx)
        endif
    endloop
    return LoadReal(WGL_CHARGE_HT, timerId, 26)
endfunction

function WGL_HuntingShowSegmentMarker takes integer timerId, unit caster, integer pursuit, integer totalPursuits returns nothing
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
    set height = WGL_HUNTING_MARKER_HEIGHT + WGL_HUNTING_MARKER_HEIGHT_STEP * I2R(pursuit - 1)
    set marker = CreateTextTag()
    call SetTextTagText(marker, "追击" + I2S(pursuit) + "/" + I2S(totalPursuits) + suffix, size)
    call SetTextTagPos(marker, GetUnitX(caster), GetUnitY(caster), height)
    call SetTextTagColor(marker, 255, green, blue, 255)
    call SetTextTagVelocity(marker, 0.0, WGL_HUNTING_MARKER_RISE_SPEED)
    call SetTextTagPermanent(marker, false)
    call SetTextTagLifespan(marker, WGL_HUNTING_MARKER_LIFESPAN)
    call SetTextTagFadepoint(marker, WGL_HUNTING_MARKER_FADE_POINT)
    call SetTextTagVisibility(marker, GetLocalPlayer() == GetOwningPlayer(caster))
    call SaveTextTagHandle(WGL_CHARGE_HT, timerId, 82 + pursuit - 1, marker)
    call SaveInteger(WGL_CHARGE_HT, timerId, 85 + pursuit - 1, 0)
    set marker = null
endfunction

function WGL_HuntingUpdateSegmentMarkers takes integer timerId, unit caster returns nothing
    local integer index = 0
    local integer age
    local texttag marker
    local real height
    if caster == null or GetUnitTypeId(caster) == 0 then
        return
    endif
    loop
        exitwhen index >= 3
        set marker = LoadTextTagHandle(WGL_CHARGE_HT, timerId, 82 + index)
        if marker != null then
            set age = LoadInteger(WGL_CHARGE_HT, timerId, 85 + index)
            if age < WGL_HUNTING_MARKER_FOLLOW_TICKS then
                set age = age + 1
                set height = WGL_HUNTING_MARKER_HEIGHT + WGL_HUNTING_MARKER_HEIGHT_STEP * I2R(index)
                call SetTextTagPos(marker, GetUnitX(caster), GetUnitY(caster), height)
                call SaveInteger(WGL_CHARGE_HT, timerId, 85 + index, age)
                if age >= WGL_HUNTING_MARKER_FOLLOW_TICKS then
                    call SetTextTagVelocity(marker, 0.0, WGL_HUNTING_MARKER_RISE_SPEED)
                endif
            endif
        endif
        set index = index + 1
    endloop
    set marker = null
endfunction

function WGL_HuntingSchedulePreplan takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local integer completed = LoadInteger(WGL_CHARGE_HT, timerId, 71)
    local integer pathCount = LoadInteger(WGL_CHARGE_HT, timerId, 62)
    local integer pathIndex = LoadInteger(WGL_CHARGE_HT, timerId, 63)
    local real originX
    local real originY
    if caster == null or GetUnitTypeId(caster) == 0 or pathCount < 2 then
        set caster = null
        return false
    endif
    if completed + 1 >= WGL_HuntingRequiredPursuits(caster) then
        set caster = null
        return false
    endif
    if LoadInteger(WGL_CHARGE_HT, timerId, 100) != 0 or LoadInteger(WGL_CHARGE_HT, timerId, 123) != 0 or LoadInteger(WGL_CHARGE_HT, timerId, 124) != 0 or LoadInteger(WGL_CHARGE_HT, timerId, 114) != 0 then
        set caster = null
        return false
    endif
    if pathIndex <= 0 or pathIndex < pathCount - WGL_HUNTING_PREPLAN_PATH_MARGIN or LoadInteger(WGL_CHARGE_HT, timerId, 80) == 0 then
        set caster = null
        return false
    endif
    set originX = LoadReal(WGL_CHARGE_HT, timerId, 3000 + pathCount - 1)
    set originY = LoadReal(WGL_CHARGE_HT, timerId, 4000 + pathCount - 1)
    call SaveReal(WGL_CHARGE_HT, timerId, 120, originX)
    call SaveReal(WGL_CHARGE_HT, timerId, 121, originY)
    call SaveReal(WGL_CHARGE_HT, timerId, 122, WGL_HuntingInstalledFinalAngle(timerId))
    call SaveInteger(WGL_CHARGE_HT, timerId, 123, 1)
    call SaveInteger(WGL_CHARGE_HT, timerId, 100, WGL_HUNTING_STATE_PRECALC)
    call WGL_LogRoute("event=HUNTING_PREPLAN_SCHEDULE remainingPoints=" + I2S(pathCount - pathIndex) + " origin=" + R2S(originX) + "," + R2S(originY))
    set caster = null
    return true
endfunction

function WGL_HuntingActivatePrepared takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group markedTargets = LoadGroupHandle(WGL_CHARGE_HT, timerId, 75)
    local group segmentHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 78)
    local unit target = LoadUnitHandle(WGL_CHARGE_HT, timerId, 125)
    local integer completed = LoadInteger(WGL_CHARGE_HT, timerId, 71)
    local integer pathCount = LoadInteger(WGL_CHARGE_HT, timerId, 126)
    local real pathLength = LoadReal(WGL_CHARGE_HT, timerId, 127)
    local boolean releaseFallback = LoadInteger(WGL_CHARGE_HT, timerId, 128) != 0
    local boolean stopAfterSegment = LoadInteger(WGL_CHARGE_HT, timerId, 129) != 0
    local boolean pivot = LoadInteger(WGL_CHARGE_HT, timerId, 130) != 0
    local real pivotAngle = LoadReal(WGL_CHARGE_HT, timerId, 131)
    local real targetRadius = LoadReal(WGL_CHARGE_HT, timerId, 132)
    local real damageRadius = LoadReal(WGL_CHARGE_HT, timerId, 49)
    local integer index = 0
    if LoadInteger(WGL_CHARGE_HT, timerId, 124) == 0 or caster == null or target == null or markedTargets == null or not WGL_IsHuntingTarget(caster, target) then
        call WGL_HuntingDiscardPrepared(timerId)
        set caster = null
        set markedTargets = null
        set segmentHits = null
        set target = null
        return false
    endif
    set WGL_HUNTING_PATH_COUNT = pathCount
    set WGL_HUNTING_PATH_LENGTH = pathLength
    set WGL_HUNTING_PATH_NEEDS_PIVOT = pivot
    set WGL_HUNTING_PATH_PIVOT_ANGLE = pivotAngle
    loop
        exitwhen index >= pathCount
        set WGL_HUNTING_PATH_X[index] = LoadReal(WGL_CHARGE_HT, timerId, 5000 + index)
        set WGL_HUNTING_PATH_Y[index] = LoadReal(WGL_CHARGE_HT, timerId, 6000 + index)
        set index = index + 1
    endloop
    set WGL_HUNTING_ROUND_TARGET_RADIUS = targetRadius
    call WGL_HuntingInstallPath(timerId)
    if segmentHits == null then
        set segmentHits = CreateGroup()
        call SaveGroupHandle(WGL_CHARGE_HT, timerId, 78, segmentHits)
    else
        call GroupClear(segmentHits)
    endif
    call SaveUnitHandle(WGL_CHARGE_HT, timerId, 76, target)
    call SaveInteger(WGL_CHARGE_HT, timerId, 80, 0)
    if releaseFallback then
        call SaveInteger(WGL_CHARGE_HT, timerId, 79, 1)
    elseif WGL_HuntingTargetWithinReleaseDistance(caster, target, damageRadius, GetUnitX(caster), GetUnitY(caster)) then
        call SaveInteger(WGL_CHARGE_HT, timerId, 79, 0)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 79, 1)
    endif
    if releaseFallback then
        call SaveInteger(WGL_CHARGE_HT, timerId, 81, 1)
    else
        call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 81)
    endif
    if stopAfterSegment then
        call SaveInteger(WGL_CHARGE_HT, timerId, 114, 1)
    else
        call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 114)
    endif
    call GroupAddUnit(markedTargets, target)
    call WGL_HuntingShowSegmentMarker(timerId, caster, completed + 1, WGL_HuntingRequiredPursuits(caster))
    call WGL_LogRoute("event=HUNTING_START pursuit=" + I2S(completed + 1) + " radius=" + R2S(targetRadius) + " pivot=" + WGL_DebugBool(pivot) + " target=" + I2S(GetUnitTypeId(target)) + " handle=" + I2S(GetHandleId(target)) + " pathLength=" + R2S(pathLength) + " points=" + I2S(pathCount) + " marked=" + I2S(CountUnitsInGroup(markedTargets)) + " contactReleased=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 79)) + " releaseFallback=" + WGL_DebugBool(releaseFallback) + " preplanned=1")
    call WGL_HuntingDiscardPrepared(timerId)
    set caster = null
    set markedTargets = null
    set segmentHits = null
    set target = null
    return true
endfunction

function WGL_HuntingStorePreparedRound takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local unit target = WGL_HUNTING_BEST_TARGET
    local integer index = 0
    if target == null and WGL_HUNTING_FALLBACK_TARGET != null then
        set target = WGL_HUNTING_FALLBACK_TARGET
        set WGL_HUNTING_BEST_ROUTE_NEW_HITS = WGL_HUNTING_FALLBACK_ROUTE_NEW_HITS
        set WGL_HUNTING_BEST_ROUTE_TOTAL_HITS = WGL_HUNTING_FALLBACK_ROUTE_TOTAL_HITS
        set WGL_HUNTING_BEST_ROUTE_TURN_COUNT = WGL_HUNTING_FALLBACK_ROUTE_TURN_COUNT
        set WGL_HUNTING_BEST_PATH_COUNT = WGL_HUNTING_FALLBACK_PATH_COUNT
        set WGL_HUNTING_BEST_PATH_LENGTH = WGL_HUNTING_FALLBACK_PATH_LENGTH
        set WGL_HUNTING_BEST_TARGET_RADIUS = WGL_HUNTING_FALLBACK_ROUTE_TARGET_RADIUS
        set WGL_HUNTING_BEST_RELEASE_FALLBACK = WGL_HUNTING_FALLBACK_RELEASE_FALLBACK
        set WGL_HUNTING_BEST_PATH_NEEDS_PIVOT = WGL_HUNTING_FALLBACK_PATH_NEEDS_PIVOT
        set WGL_HUNTING_BEST_PATH_PIVOT_ANGLE = WGL_HUNTING_FALLBACK_PATH_PIVOT_ANGLE
        set WGL_HUNTING_BEST_STOP_AFTER = WGL_HUNTING_FALLBACK_STOP_AFTER
        loop
            exitwhen index >= WGL_HUNTING_BEST_PATH_COUNT
            set WGL_HUNTING_BEST_PATH_X[index] = WGL_HUNTING_FALLBACK_PATH_X[index]
            set WGL_HUNTING_BEST_PATH_Y[index] = WGL_HUNTING_FALLBACK_PATH_Y[index]
            set index = index + 1
        endloop
    endif
    if target == null then
        call WGL_HuntingDiscardPrepared(timerId)
        call WGL_HuntingReleasePlanning(timerId)
        set target = null
        return
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 124, 1)
    call SaveUnitHandle(WGL_CHARGE_HT, timerId, 125, target)
    call SaveInteger(WGL_CHARGE_HT, timerId, 126, WGL_HUNTING_BEST_PATH_COUNT)
    call SaveReal(WGL_CHARGE_HT, timerId, 127, WGL_HUNTING_BEST_PATH_LENGTH)
    if WGL_HUNTING_BEST_RELEASE_FALLBACK then
        call SaveInteger(WGL_CHARGE_HT, timerId, 128, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 128, 0)
    endif
    if WGL_HUNTING_BEST_STOP_AFTER then
        call SaveInteger(WGL_CHARGE_HT, timerId, 129, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 129, 0)
    endif
    if WGL_HUNTING_BEST_PATH_NEEDS_PIVOT then
        call SaveInteger(WGL_CHARGE_HT, timerId, 130, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 130, 0)
    endif
    call SaveReal(WGL_CHARGE_HT, timerId, 131, WGL_HUNTING_BEST_PATH_PIVOT_ANGLE)
    call SaveReal(WGL_CHARGE_HT, timerId, 132, WGL_HUNTING_BEST_TARGET_RADIUS)
    set index = 0
    loop
        exitwhen index >= WGL_HUNTING_BEST_PATH_COUNT
        call SaveReal(WGL_CHARGE_HT, timerId, 5000 + index, WGL_HUNTING_BEST_PATH_X[index])
        call SaveReal(WGL_CHARGE_HT, timerId, 6000 + index, WGL_HUNTING_BEST_PATH_Y[index])
        set index = index + 1
    endloop
    call WGL_LogRoute("event=HUNTING_ROUTE_SELECT routes=" + I2S(WGL_HUNTING_ROUND_ROUTE_CANDIDATES) + " new=" + I2S(WGL_HUNTING_BEST_ROUTE_NEW_HITS) + " total=" + I2S(WGL_HUNTING_BEST_ROUTE_TOTAL_HITS) + " length=" + R2S(WGL_HUNTING_BEST_PATH_LENGTH) + " turns=" + I2S(WGL_HUNTING_BEST_ROUTE_TURN_COUNT) + " target=" + I2S(GetUnitTypeId(target)) + " radius=" + R2S(WGL_HUNTING_BEST_TARGET_RADIUS) + " preplanned=1")
    call WGL_LogRoute("event=HUNTING_PREPLAN_READY new=" + I2S(WGL_HUNTING_BEST_ROUTE_NEW_HITS) + " total=" + I2S(WGL_HUNTING_BEST_ROUTE_TOTAL_HITS) + " length=" + R2S(WGL_HUNTING_BEST_PATH_LENGTH))
    call WGL_HuntingReleasePlanning(timerId)
    set target = null
endfunction

function WGL_HuntingPlanNext takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group markedTargets = LoadGroupHandle(WGL_CHARGE_HT, timerId, 75)
    if caster == null or GetUnitTypeId(caster) == 0 or markedTargets == null then
        set caster = null
        set markedTargets = null
        return false
    endif
    call WGL_HuntingDiscardPrepared(timerId)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 81)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 90)
    call SaveInteger(WGL_CHARGE_HT, timerId, 123, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 100, WGL_HUNTING_STATE_WAITING)
    set caster = null
    set markedTargets = null
    return true
endfunction

function WGL_HuntingFinalizePlanningRound takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group markedTargets = LoadGroupHandle(WGL_CHARGE_HT, timerId, 75)
    local group segmentHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 78)
    local unit target = WGL_HUNTING_BEST_TARGET
    local integer completed = LoadInteger(WGL_CHARGE_HT, timerId, 71)
    local real damageRadius = LoadReal(WGL_CHARGE_HT, timerId, 49)
    local boolean releaseFallback
    local integer index
    if target == null and WGL_HUNTING_FALLBACK_TARGET != null then
        set target = WGL_HUNTING_FALLBACK_TARGET
        set WGL_HUNTING_BEST_ROUTE_NEW_HITS = WGL_HUNTING_FALLBACK_ROUTE_NEW_HITS
        set WGL_HUNTING_BEST_ROUTE_TOTAL_HITS = WGL_HUNTING_FALLBACK_ROUTE_TOTAL_HITS
        set WGL_HUNTING_BEST_ROUTE_TURN_COUNT = WGL_HUNTING_FALLBACK_ROUTE_TURN_COUNT
        set WGL_HUNTING_BEST_PATH_COUNT = WGL_HUNTING_FALLBACK_PATH_COUNT
        set WGL_HUNTING_BEST_PATH_LENGTH = WGL_HUNTING_FALLBACK_PATH_LENGTH
        set WGL_HUNTING_BEST_TARGET_RADIUS = WGL_HUNTING_FALLBACK_ROUTE_TARGET_RADIUS
        set WGL_HUNTING_BEST_RELEASE_FALLBACK = WGL_HUNTING_FALLBACK_RELEASE_FALLBACK
        set WGL_HUNTING_BEST_PATH_NEEDS_PIVOT = WGL_HUNTING_FALLBACK_PATH_NEEDS_PIVOT
        set WGL_HUNTING_BEST_PATH_PIVOT_ANGLE = WGL_HUNTING_FALLBACK_PATH_PIVOT_ANGLE
        set WGL_HUNTING_BEST_STOP_AFTER = WGL_HUNTING_FALLBACK_STOP_AFTER
        set index = 0
        loop
            exitwhen index >= WGL_HUNTING_BEST_PATH_COUNT
            set WGL_HUNTING_BEST_PATH_X[index] = WGL_HUNTING_FALLBACK_PATH_X[index]
            set WGL_HUNTING_BEST_PATH_Y[index] = WGL_HUNTING_FALLBACK_PATH_Y[index]
            set index = index + 1
        endloop
    endif
    if target == null then
            call WGL_LogRoute("event=HUNTING_SKIP reason=NO_TARGET radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " primary=" + R2S(WGL_HuntingRangeForUnit(caster)) + " fallback=" + R2S(WGL_HuntingFallbackRangeForUnit(caster)) + " completed=" + I2S(completed))
        call WGL_HuntingReleasePlanning(timerId)
        set caster = null
        set markedTargets = null
        set segmentHits = null
        return false
    endif
    set releaseFallback = WGL_HUNTING_BEST_RELEASE_FALLBACK
    set WGL_HUNTING_ROUND_TARGET_RADIUS = WGL_HUNTING_BEST_TARGET_RADIUS
    set WGL_HUNTING_PATH_COUNT = WGL_HUNTING_BEST_PATH_COUNT
    set WGL_HUNTING_PATH_LENGTH = WGL_HUNTING_BEST_PATH_LENGTH
    set WGL_HUNTING_PATH_NEEDS_PIVOT = WGL_HUNTING_BEST_PATH_NEEDS_PIVOT
    set WGL_HUNTING_PATH_PIVOT_ANGLE = WGL_HUNTING_BEST_PATH_PIVOT_ANGLE
    set index = 0
    loop
        exitwhen index >= WGL_HUNTING_PATH_COUNT
        set WGL_HUNTING_PATH_X[index] = WGL_HUNTING_BEST_PATH_X[index]
        set WGL_HUNTING_PATH_Y[index] = WGL_HUNTING_BEST_PATH_Y[index]
        set index = index + 1
    endloop
    call WGL_HuntingInstallPath(timerId)
    if segmentHits == null then
        set segmentHits = CreateGroup()
        call SaveGroupHandle(WGL_CHARGE_HT, timerId, 78, segmentHits)
    else
        call GroupClear(segmentHits)
    endif
    call SaveUnitHandle(WGL_CHARGE_HT, timerId, 76, target)
    call SaveInteger(WGL_CHARGE_HT, timerId, 80, 0)
    if releaseFallback then
        call SaveInteger(WGL_CHARGE_HT, timerId, 79, 1)
    elseif WGL_HuntingTargetWithinReleaseDistance(caster, target, damageRadius, GetUnitX(caster), GetUnitY(caster)) then
        call SaveInteger(WGL_CHARGE_HT, timerId, 79, 0)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 79, 1)
    endif
    if WGL_HUNTING_BEST_RELEASE_FALLBACK then
        call SaveInteger(WGL_CHARGE_HT, timerId, 81, 1)
    else
        call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 81)
    endif
    if WGL_HUNTING_BEST_STOP_AFTER then
        call SaveInteger(WGL_CHARGE_HT, timerId, 114, 1)
    else
        call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 114)
    endif
    call GroupAddUnit(markedTargets, target)
    call WGL_HuntingShowSegmentMarker(timerId, caster, completed + 1, WGL_HuntingRequiredPursuits(caster))
    call WGL_LogRoute("event=HUNTING_ROUTE_SELECT routes=" + I2S(WGL_HUNTING_ROUND_ROUTE_CANDIDATES) + " new=" + I2S(WGL_HUNTING_BEST_ROUTE_NEW_HITS) + " total=" + I2S(WGL_HUNTING_BEST_ROUTE_TOTAL_HITS) + " length=" + R2S(WGL_HUNTING_BEST_PATH_LENGTH) + " turns=" + I2S(WGL_HUNTING_BEST_ROUTE_TURN_COUNT) + " target=" + I2S(GetUnitTypeId(target)) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS))
    call WGL_LogRoute("event=HUNTING_START pursuit=" + I2S(completed + 1) + " radius=" + R2S(WGL_HUNTING_ROUND_TARGET_RADIUS) + " pivot=" + WGL_DebugBool(WGL_HUNTING_PATH_NEEDS_PIVOT) + " target=" + I2S(GetUnitTypeId(target)) + " handle=" + I2S(GetHandleId(target)) + " pathLength=" + R2S(WGL_HUNTING_PATH_LENGTH) + " points=" + I2S(WGL_HUNTING_PATH_COUNT) + " marked=" + I2S(CountUnitsInGroup(markedTargets)) + " contactReleased=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 79)) + " releaseFallback=" + WGL_DebugBool(releaseFallback))
    call WGL_HuntingReleasePlanning(timerId)
    set caster = null
    set markedTargets = null
    set segmentHits = null
    set target = null
    return true
endfunction

function WGL_HuntingPlanTick takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local integer state = LoadInteger(WGL_CHARGE_HT, timerId, 100)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group markedTargets = LoadGroupHandle(WGL_CHARGE_HT, timerId, 75)
    local unit previousTarget = LoadUnitHandle(WGL_CHARGE_HT, timerId, 77)
    local unit attemptedTarget
    local boolean preplan = LoadInteger(WGL_CHARGE_HT, timerId, 123) != 0
    if caster == null or GetUnitTypeId(caster) == 0 then
        call WGL_HuntingReleasePlanning(timerId)
        set caster = null
        set markedTargets = null
        set previousTarget = null
        return
    endif
    if WGL_HUNTING_PLAN_OWNER != 0 and WGL_HUNTING_PLAN_OWNER != timerId then
        set caster = null
        set markedTargets = null
        set previousTarget = null
        return
    endif
    if state == WGL_HUNTING_STATE_WAITING or state == WGL_HUNTING_STATE_PRECALC or WGL_HUNTING_PLAN_OWNER == 0 then
        set WGL_HUNTING_PLAN_OWNER = timerId
        call WGL_HuntingBeginPlanningRound(timerId, caster)
        set caster = null
        set markedTargets = null
        set previousTarget = null
        return
    endif
    if state != WGL_HUNTING_STATE_ACTIVE then
        set caster = null
        set markedTargets = null
        set previousTarget = null
        return
    endif
    set attemptedTarget = WGL_HuntingSelectTarget(timerId, caster, markedTargets, previousTarget)
    if attemptedTarget == null or WGL_HUNTING_ROUND_ROUTE_CANDIDATES >= WGL_HUNTING_MAX_ROUTE_CANDIDATES or (WGL_HUNTING_ROUND_OUTER_ONLY and WGL_HUNTING_ROUND_OUTER_CANDIDATES >= WGL_HUNTING_FALLBACK_MAX_LOCAL_CANDIDATES) then
        if preplan then
            call WGL_HuntingStorePreparedRound(t)
        elseif not WGL_HuntingFinalizePlanningRound(t) then
            call WGL_FinishCharge(t)
        endif
    endif
    set caster = null
    set markedTargets = null
    set previousTarget = null
    set attemptedTarget = null
endfunction

function WGL_HuntingCompleteSegment takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local unit currentTarget = LoadUnitHandle(WGL_CHARGE_HT, timerId, 76)
    local group segmentHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 78)
    local integer completed = LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1
    local boolean stopAfterSegment = LoadInteger(WGL_CHARGE_HT, timerId, 114) != 0
    call SaveInteger(WGL_CHARGE_HT, timerId, 71, completed)
    if currentTarget != null then
        call SaveUnitHandle(WGL_CHARGE_HT, timerId, 77, currentTarget)
    endif
    call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 76)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 79)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 80)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 81)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 105)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 113)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 114)
    if segmentHits != null then
        call GroupClear(segmentHits)
    endif
    if caster == null or GetUnitTypeId(caster) == 0 or stopAfterSegment or completed >= WGL_HuntingRequiredPursuits(caster) then
        call WGL_HuntingDiscardPrepared(timerId)
        set caster = null
        set currentTarget = null
        set segmentHits = null
        return false
    endif
    set caster = null
    set currentTarget = null
    set segmentHits = null
    if WGL_HuntingActivatePrepared(t) then
        return true
    endif
    return WGL_HuntingPlanNext(t)
endfunction

function WGL_HuntingPursuitCollisions takes integer timerId, unit caster, real previousX, real previousY, real nextX, real nextY, real damage, real damageRadius, group uniqueHits, group segmentHits, unit currentTarget, boolean contactReleased returns boolean
    local unit victim
    local group huntingUniqueHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, WGL_HUNTING_HIT_SET_KEY)
    local real contactBonus = RMaxBJ(0.0, damageRadius - WGL_CHARGE_RADIUS)
    local real contactRadius
    local real distanceSquared
    local real midpointX = (previousX + nextX) * 0.5
    local real midpointY = (previousY + nextY) * 0.5
    local real scanRadius = WGL_HUNTING_CONTACT_SCAN_RADIUS + contactBonus
    local boolean hitTarget = false
    if timerId == 0 or caster == null or segmentHits == null then
        return false
    endif
    if WGL_CHARGE_CANDIDATE_GROUP == null then
        set WGL_CHARGE_CANDIDATE_GROUP = CreateGroup()
    else
        call GroupClear(WGL_CHARGE_CANDIDATE_GROUP)
    endif
    call GroupEnumUnitsInRange(WGL_CHARGE_CANDIDATE_GROUP, midpointX, midpointY, scanRadius, null)
    loop
        set victim = FirstOfGroup(WGL_CHARGE_CANDIDATE_GROUP)
        exitwhen victim == null
        call GroupRemoveUnit(WGL_CHARGE_CANDIDATE_GROUP, victim)
        if WGL_IsChargeTarget(caster, victim) and not IsUnitInGroup(victim, segmentHits) and (huntingUniqueHits == null or not IsUnitInGroup(victim, huntingUniqueHits)) then
            set contactRadius = WGL_HuntingContactRadius(caster, victim, damageRadius)
            set distanceSquared = WGL_PointSegmentDistanceSquared(GetUnitX(victim), GetUnitY(victim), previousX, previousY, nextX, nextY)
            if distanceSquared <= contactRadius * contactRadius then
                if victim != currentTarget or contactReleased then
                    call GroupAddUnit(segmentHits, victim)
                    if huntingUniqueHits != null then
                        call GroupAddUnit(huntingUniqueHits, victim)
                    endif
                    if uniqueHits != null and not IsUnitInGroup(victim, uniqueHits) then
                        call GroupAddUnit(uniqueHits, victim)
                    endif
                    call WGL_DealChargeDamage("HUNTING", timerId, caster, victim, damage)
                    call WGL_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
                    call WGL_RefreshHuntingStun(caster, victim)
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

function WGL_HuntingBeamScanPendingCollisions takes integer timerId, unit caster, real endX, real endY, real damage, real damageRadius, group uniqueHits, group segmentHits returns nothing
    local real startX = LoadReal(WGL_CHARGE_HT, timerId, WGL_HUNTING_COLLISION_SWEEP_X_KEY)
    local real startY = LoadReal(WGL_CHARGE_HT, timerId, WGL_HUNTING_COLLISION_SWEEP_Y_KEY)
    local real dx = endX - startX
    local real dy = endY - startY
    if dx * dx + dy * dy > 0.04 then
        call WGL_HuntingPursuitCollisions(timerId, caster, startX, startY, endX, endY, damage, damageRadius, uniqueHits, segmentHits, null, true)
        call SaveReal(WGL_CHARGE_HT, timerId, WGL_HUNTING_COLLISION_SWEEP_X_KEY, endX)
        call SaveReal(WGL_CHARGE_HT, timerId, WGL_HUNTING_COLLISION_SWEEP_Y_KEY, endY)
    endif
endfunction

function WGL_HuntingBeamNodeHasHit takes integer node, integer enemyIndex returns boolean
    local integer current = node
    if WGL_HUNTING_BEAM_ENEMY_COUNT <= WGL_HUNTING_BEAM_NODE_HIT_SLOTS then
        return WGL_HUNTING_BEAM_NODE_HIT[node * WGL_HUNTING_BEAM_NODE_HIT_SLOTS + enemyIndex]
    endif
    loop
        exitwhen current < 0
        if HaveSavedInteger(WGL_CHARGE_HT, WGL_HUNTING_BEAM_HIT_PARENT_BASE - enemyIndex, current) then
            return true
        endif
        set current = WGL_HUNTING_BEAM_NODE_PARENT[current]
    endloop
    return false
endfunction

function WGL_HuntingBeamLoadParentHits takes integer node returns nothing
    local integer enemyIndex = 0
    local integer current
    local integer nodeBase
    local boolean hit
    if WGL_HUNTING_BEAM_PARENT_HIT_NODE == node then
        return
    endif
    if WGL_HUNTING_BEAM_ENEMY_COUNT <= WGL_HUNTING_BEAM_NODE_HIT_SLOTS then
        set nodeBase = node * WGL_HUNTING_BEAM_NODE_HIT_SLOTS
        loop
            exitwhen enemyIndex >= WGL_HUNTING_BEAM_ENEMY_COUNT
            set WGL_HUNTING_BEAM_PARENT_HIT[enemyIndex] = WGL_HUNTING_BEAM_NODE_HIT[nodeBase + enemyIndex]
            set enemyIndex = enemyIndex + 1
        endloop
        set WGL_HUNTING_BEAM_PARENT_HIT_NODE = node
        return
    endif
    loop
        exitwhen enemyIndex >= WGL_HUNTING_BEAM_ENEMY_COUNT
        set hit = false
        set current = node
        loop
            exitwhen current < 0
            set WGL_HUNTING_BEAM_PARENT_HOPS = WGL_HUNTING_BEAM_PARENT_HOPS + 1
            if HaveSavedInteger(WGL_CHARGE_HT, WGL_HUNTING_BEAM_HIT_PARENT_BASE - enemyIndex, current) then
                set hit = true
                exitwhen true
            endif
            set current = WGL_HUNTING_BEAM_NODE_PARENT[current]
        endloop
        set WGL_HUNTING_BEAM_PARENT_HIT[enemyIndex] = hit
        set enemyIndex = enemyIndex + 1
    endloop
    set WGL_HUNTING_BEAM_PARENT_HIT_NODE = node
endfunction

function WGL_HuntingBeamTrackDirections takes integer processedDirections returns nothing
    if processedDirections > WGL_HUNTING_BEAM_MAX_DIRECTIONS_TICK then
        set WGL_HUNTING_BEAM_MAX_DIRECTIONS_TICK = processedDirections
    endif
endfunction

function WGL_HuntingBeamBeginTickCounters takes nothing returns nothing
    set WGL_HUNTING_BEAM_BEFORE_DDA = WGL_HUNTING_BEAM_GRID_DDA_CHECKS
    set WGL_HUNTING_BEAM_BEFORE_ENEMY = WGL_HUNTING_BEAM_ENEMY_CHECKS
    set WGL_HUNTING_BEAM_BEFORE_HEAP = WGL_HUNTING_BEAM_HEAP_COMPARISONS
endfunction

function WGL_HuntingBeamEndTickCounters takes nothing returns nothing
    local integer ddaDelta = WGL_HUNTING_BEAM_GRID_DDA_CHECKS - WGL_HUNTING_BEAM_BEFORE_DDA
    local integer enemyDelta = WGL_HUNTING_BEAM_ENEMY_CHECKS - WGL_HUNTING_BEAM_BEFORE_ENEMY
    local integer heapDelta = WGL_HUNTING_BEAM_HEAP_COMPARISONS - WGL_HUNTING_BEAM_BEFORE_HEAP
    if ddaDelta > WGL_HUNTING_BEAM_MAX_TICK_DDA then
        set WGL_HUNTING_BEAM_MAX_TICK_DDA = ddaDelta
    endif
    if enemyDelta > WGL_HUNTING_BEAM_MAX_TICK_ENEMY then
        set WGL_HUNTING_BEAM_MAX_TICK_ENEMY = enemyDelta
    endif
    if heapDelta > WGL_HUNTING_BEAM_MAX_TICK_HEAP then
        set WGL_HUNTING_BEAM_MAX_TICK_HEAP = heapDelta
    endif
    set WGL_HUNTING_BEAM_BEFORE_DDA = WGL_HUNTING_BEAM_GRID_DDA_CHECKS
    set WGL_HUNTING_BEAM_BEFORE_ENEMY = WGL_HUNTING_BEAM_ENEMY_CHECKS
    set WGL_HUNTING_BEAM_BEFORE_HEAP = WGL_HUNTING_BEAM_HEAP_COMPARISONS
endfunction

function WGL_HuntingBeamGridPointClear takes real x, real y returns boolean
    local integer gridX
    local integer gridY
    local integer index
    if WGL_HUNTING_BEAM_GRID_WIDTH <= 0 or WGL_HUNTING_BEAM_GRID_HEIGHT <= 0 then
        return false
    endif
    set gridX = WGL_PathFloor(x / I2R(WGL_PATH_CELL_SIZE))
    set gridY = WGL_PathFloor(y / I2R(WGL_PATH_CELL_SIZE))
    if gridX < WGL_HUNTING_BEAM_GRID_MIN_X or gridX >= WGL_HUNTING_BEAM_GRID_MIN_X + WGL_HUNTING_BEAM_GRID_WIDTH then
        return false
    endif
    if gridY < WGL_HUNTING_BEAM_GRID_MIN_Y or gridY >= WGL_HUNTING_BEAM_GRID_MIN_Y + WGL_HUNTING_BEAM_GRID_HEIGHT then
        return false
    endif
    set index = (gridY - WGL_HUNTING_BEAM_GRID_MIN_Y) * WGL_HUNTING_BEAM_GRID_WIDTH + (gridX - WGL_HUNTING_BEAM_GRID_MIN_X)
    return WGL_HUNTING_BEAM_GRID_PASSABLE[index]
endfunction

function WGL_HuntingBeamGridCellClear takes integer gridX, integer gridY returns boolean
    local integer index
    if gridX < WGL_HUNTING_BEAM_GRID_MIN_X or gridX >= WGL_HUNTING_BEAM_GRID_MIN_X + WGL_HUNTING_BEAM_GRID_WIDTH then
        return false
    endif
    if gridY < WGL_HUNTING_BEAM_GRID_MIN_Y or gridY >= WGL_HUNTING_BEAM_GRID_MIN_Y + WGL_HUNTING_BEAM_GRID_HEIGHT then
        return false
    endif
    set index = (gridY - WGL_HUNTING_BEAM_GRID_MIN_Y) * WGL_HUNTING_BEAM_GRID_WIDTH + (gridX - WGL_HUNTING_BEAM_GRID_MIN_X)
    return WGL_HUNTING_BEAM_GRID_PASSABLE[index]
endfunction

function WGL_HuntingBeamGridSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real cellSize = I2R(WGL_PATH_CELL_SIZE)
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
    set WGL_HUNTING_BEAM_GRID_DDA_CHECKS = WGL_HUNTING_BEAM_GRID_DDA_CHECKS + 1
    if distance <= 0.5 then
        return WGL_HuntingBeamGridPointClear(x1, y1)
    endif
    if not WGL_HuntingBeamGridPointClear(x2, y2) then
        return false
    endif
    set gridX = WGL_PathFloor(x1 / cellSize)
    set gridY = WGL_PathFloor(y1 / cellSize)
    set endGridX = WGL_PathFloor(x2 / cellSize)
    set endGridY = WGL_PathFloor(y2 / cellSize)
    if dx > 0.0 then
        set stepX = 1
        set tMaxX = (I2R((gridX + 1) * WGL_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = cellSize / dx
    elseif dx < 0.0 then
        set stepX = -1
        set tMaxX = (I2R(gridX * WGL_PATH_CELL_SIZE) - x1) / dx
        set tDeltaX = -cellSize / dx
    endif
    if dy > 0.0 then
        set stepY = 1
        set tMaxY = (I2R((gridY + 1) * WGL_PATH_CELL_SIZE) - y1) / dy
        set tDeltaY = cellSize / dy
    elseif dy < 0.0 then
        set stepY = -1
        set tMaxY = (I2R(gridY * WGL_PATH_CELL_SIZE) - y1) / dy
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
            if stepX != 0 and not WGL_HuntingBeamGridCellClear(gridX + stepX, gridY) then
                return false
            endif
            if stepY != 0 and not WGL_HuntingBeamGridCellClear(gridX, gridY + stepY) then
                return false
            endif
            set gridX = gridX + stepX
            set gridY = gridY + stepY
            set tMaxX = tMaxX + tDeltaX
            set tMaxY = tMaxY + tDeltaY
        endif
        if not WGL_HuntingBeamGridCellClear(gridX, gridY) then
            return false
        endif
        set index = index + 1
    endloop
    return false
endfunction

function WGL_HuntingBeamBeginBuildingScan takes real startX, real startY, real travelRadius returns boolean
    local real searchRadius
    local real minWorldX
    local real maxWorldX
    local real minWorldY
    local real maxWorldY
    local integer cellCount
    local boolexpr condition
    local rect area
    set WGL_BUILDING_BLOCK_ACTIVE = false
    set WGL_BUILDING_GRID_WIDTH = 0
    set WGL_BUILDING_GRID_HEIGHT = 0
    if WGL_HUNTING_BEAM_BUILDING_GROUP != null then
        call DestroyGroup(WGL_HUNTING_BEAM_BUILDING_GROUP)
        set WGL_HUNTING_BEAM_BUILDING_GROUP = null
    endif
    if travelRadius <= 0.5 or WGL_BUILDING_FOOTPRINT_HT == null then
        return true
    endif
    set searchRadius = travelRadius + WGL_BUILDING_SCAN_RADIUS
    set minWorldX = startX - searchRadius
    set maxWorldX = startX + searchRadius
    set minWorldY = startY - searchRadius
    set maxWorldY = startY + searchRadius
    set WGL_BUILDING_GRID_MIN_X = WGL_PathFloor(minWorldX / I2R(WGL_PATH_CELL_SIZE))
    set WGL_BUILDING_GRID_MIN_Y = WGL_PathFloor(minWorldY / I2R(WGL_PATH_CELL_SIZE))
    set WGL_BUILDING_GRID_WIDTH = WGL_PathFloor(maxWorldX / I2R(WGL_PATH_CELL_SIZE)) - WGL_BUILDING_GRID_MIN_X + 1
    set WGL_BUILDING_GRID_HEIGHT = WGL_PathFloor(maxWorldY / I2R(WGL_PATH_CELL_SIZE)) - WGL_BUILDING_GRID_MIN_Y + 1
    set cellCount = WGL_BUILDING_GRID_WIDTH * WGL_BUILDING_GRID_HEIGHT
    if cellCount <= 0 or cellCount > WGL_BUILDING_GRID_MAX_CELLS then
        set WGL_BUILDING_GRID_WIDTH = 0
        set WGL_BUILDING_GRID_HEIGHT = 0
        return true
    endif
    set WGL_BUILDING_GRID_STAMP = WGL_BUILDING_GRID_STAMP + 1
    if WGL_BUILDING_GRID_STAMP <= 0 then
        set WGL_BUILDING_GRID_STAMP = 1
    endif
    set WGL_BUILDING_BLOCK_ACTIVE = true
    set WGL_HUNTING_BEAM_BUILDING_GROUP = CreateGroup()
    set condition = Filter(function WGL_StructureFilter)
    set area = Rect(minWorldX, minWorldY, maxWorldX, maxWorldY)
    call GroupEnumUnitsInRect(WGL_HUNTING_BEAM_BUILDING_GROUP, area, condition)
    call DestroyBoolExpr(condition)
    call RemoveRect(area)
    set condition = null
    set area = null
    return false
endfunction

function WGL_HuntingBeamLoadBuildingSlice takes nothing returns boolean
    local unit structure
    local integer pattern
    local integer processed = 0
    if WGL_HUNTING_BEAM_BUILDING_GROUP == null then
        return true
    endif
    loop
        exitwhen processed >= WGL_HUNTING_BEAM_BUILDINGS_PER_TICK
        set structure = FirstOfGroup(WGL_HUNTING_BEAM_BUILDING_GROUP)
        if structure == null then
            call DestroyGroup(WGL_HUNTING_BEAM_BUILDING_GROUP)
            set WGL_HUNTING_BEAM_BUILDING_GROUP = null
            return true
        endif
        call GroupRemoveUnit(WGL_HUNTING_BEAM_BUILDING_GROUP, structure)
        if WGL_IsBlockingStructure(structure) then
            set WGL_HUNTING_BEAM_BUILDINGS_SCANNED = WGL_HUNTING_BEAM_BUILDINGS_SCANNED + 1
            set pattern = LoadInteger(WGL_BUILDING_FOOTPRINT_HT, GetUnitTypeId(structure), 0)
            call WGL_MarkBuildingFootprint(structure, pattern)
        endif
        set structure = null
        set processed = processed + 1
    endloop
    if FirstOfGroup(WGL_HUNTING_BEAM_BUILDING_GROUP) == null then
        call DestroyGroup(WGL_HUNTING_BEAM_BUILDING_GROUP)
        set WGL_HUNTING_BEAM_BUILDING_GROUP = null
        return true
    endif
    set structure = null
    return false
endfunction

function WGL_HuntingBeamBeginTreeScan takes unit caster, real startX, real startY, real travelRadius returns boolean
    local real clearance = WGL_TREE_PATH_RADIUS
    local real searchRadius
    local real minX
    local real maxX
    local real minY
    local real maxY
    local integer cellCount
    set WGL_TREE_BLOCK_CELLS = 0
    set WGL_TREE_BLOCK_ACTIVE = false
    if WGL_HUNTING_BEAM_TREE_FILTER != null then
        call DestroyBoolExpr(WGL_HUNTING_BEAM_TREE_FILTER)
        set WGL_HUNTING_BEAM_TREE_FILTER = null
    endif
    if travelRadius <= 0.5 then
        return true
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        set clearance = clearance + BlzGetUnitCollisionSize(caster)
    endif
    set WGL_TREE_LOAD_CLEARANCE = clearance
    set searchRadius = travelRadius + clearance
    set minX = startX - searchRadius
    set maxX = startX + searchRadius
    set minY = startY - searchRadius
    set maxY = startY + searchRadius
    set WGL_TREE_GRID_MIN_X = WGL_PathFloor(minX / I2R(WGL_PATH_CELL_SIZE))
    set WGL_TREE_GRID_MIN_Y = WGL_PathFloor(minY / I2R(WGL_PATH_CELL_SIZE))
    set WGL_TREE_GRID_WIDTH = WGL_PathFloor(maxX / I2R(WGL_PATH_CELL_SIZE)) - WGL_TREE_GRID_MIN_X + 1
    set WGL_TREE_GRID_HEIGHT = WGL_PathFloor(maxY / I2R(WGL_PATH_CELL_SIZE)) - WGL_TREE_GRID_MIN_Y + 1
    set cellCount = WGL_TREE_GRID_WIDTH * WGL_TREE_GRID_HEIGHT
    if cellCount <= 0 or cellCount > WGL_TREE_GRID_MAX_CELLS then
        return true
    endif
    set WGL_TREE_GRID_STAMP = WGL_TREE_GRID_STAMP + 1
    if WGL_TREE_GRID_STAMP <= 0 then
        set WGL_TREE_GRID_STAMP = 1
    endif
    set WGL_TREE_BLOCK_ACTIVE = true
    set WGL_HUNTING_BEAM_TREE_MIN_X = minX
    set WGL_HUNTING_BEAM_TREE_MAX_X = maxX
    set WGL_HUNTING_BEAM_TREE_MIN_Y = minY
    set WGL_HUNTING_BEAM_TREE_MAX_Y = maxY
    set WGL_HUNTING_BEAM_TREE_CURSOR_X = minX
    set WGL_HUNTING_BEAM_TREE_CURSOR_Y = minY
    set WGL_HUNTING_BEAM_TREE_FILTER = Filter(function WGL_EnumFilter)
    return false
endfunction

function WGL_HuntingBeamLoadTreeSlice takes nothing returns boolean
    local rect area
    local real tileMaxX
    local real tileMaxY
    if WGL_HUNTING_BEAM_TREE_FILTER == null then
        return true
    endif
    if WGL_HUNTING_BEAM_TREE_CURSOR_X >= WGL_HUNTING_BEAM_TREE_MAX_X then
        call DestroyBoolExpr(WGL_HUNTING_BEAM_TREE_FILTER)
        set WGL_HUNTING_BEAM_TREE_FILTER = null
        return true
    endif
    set tileMaxX = RMinBJ(WGL_HUNTING_BEAM_TREE_CURSOR_X + WGL_HUNTING_BEAM_TREE_TILE_SIZE, WGL_HUNTING_BEAM_TREE_MAX_X)
    set tileMaxY = RMinBJ(WGL_HUNTING_BEAM_TREE_CURSOR_Y + WGL_HUNTING_BEAM_TREE_TILE_SIZE, WGL_HUNTING_BEAM_TREE_MAX_Y)
    set area = Rect(WGL_HUNTING_BEAM_TREE_CURSOR_X, WGL_HUNTING_BEAM_TREE_CURSOR_Y, tileMaxX, tileMaxY)
    call EnumDestructablesInRect(area, WGL_HUNTING_BEAM_TREE_FILTER, function WGL_TreeBlockCallback)
    call RemoveRect(area)
    set area = null
    set WGL_HUNTING_BEAM_TREE_CURSOR_Y = tileMaxY
    if WGL_HUNTING_BEAM_TREE_CURSOR_Y >= WGL_HUNTING_BEAM_TREE_MAX_Y then
        set WGL_HUNTING_BEAM_TREE_CURSOR_Y = WGL_HUNTING_BEAM_TREE_MIN_Y
        set WGL_HUNTING_BEAM_TREE_CURSOR_X = tileMaxX
    endif
    if WGL_HUNTING_BEAM_TREE_CURSOR_X >= WGL_HUNTING_BEAM_TREE_MAX_X then
        call DestroyBoolExpr(WGL_HUNTING_BEAM_TREE_FILTER)
        set WGL_HUNTING_BEAM_TREE_FILTER = null
        return true
    endif
    return false
endfunction

function WGL_HuntingBeamBeginGrid takes real centerX, real centerY, real radius returns nothing
    local real extent = radius + I2R(WGL_HUNTING_BEAM_GRID_MARGIN)
    local integer cellCount
    set WGL_HUNTING_BEAM_GRID_MIN_X = WGL_PathFloor((centerX - extent) / I2R(WGL_PATH_CELL_SIZE))
    set WGL_HUNTING_BEAM_GRID_MIN_Y = WGL_PathFloor((centerY - extent) / I2R(WGL_PATH_CELL_SIZE))
    set WGL_HUNTING_BEAM_GRID_WIDTH = WGL_PathFloor((centerX + extent) / I2R(WGL_PATH_CELL_SIZE)) - WGL_HUNTING_BEAM_GRID_MIN_X + 1
    set WGL_HUNTING_BEAM_GRID_HEIGHT = WGL_PathFloor((centerY + extent) / I2R(WGL_PATH_CELL_SIZE)) - WGL_HUNTING_BEAM_GRID_MIN_Y + 1
    set cellCount = WGL_HUNTING_BEAM_GRID_WIDTH * WGL_HUNTING_BEAM_GRID_HEIGHT
    set WGL_HUNTING_BEAM_GRID_CURSOR = 0
    set WGL_HUNTING_BEAM_GRID_READY = false
    set WGL_HUNTING_BEAM_GRID_ACTIVE = true
    set WGL_HUNTING_BEAM_GRID_CACHE_HITS = 0
    set WGL_HUNTING_BEAM_GRID_CACHE_MISSES = 0
    if cellCount <= 0 or cellCount > WGL_HUNTING_BEAM_GRID_MAX_CELLS then
        set WGL_HUNTING_BEAM_GRID_WIDTH = 0
        set WGL_HUNTING_BEAM_GRID_HEIGHT = 0
        set WGL_HUNTING_BEAM_GRID_ACTIVE = false
    endif
endfunction

function WGL_HuntingBeamLoadGridSlice takes nothing returns boolean
    local integer cellCount = WGL_HUNTING_BEAM_GRID_WIDTH * WGL_HUNTING_BEAM_GRID_HEIGHT
    local integer index = WGL_HUNTING_BEAM_GRID_CURSOR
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
    if WGL_HUNTING_BEAM_GRID_READY then
        return true
    endif
    if cellCount <= 0 then
        return false
    endif
    loop
        exitwhen index >= cellCount or visited >= WGL_HUNTING_BEAM_GRID_CACHE_READS_PER_TICK or cacheMisses >= WGL_HUNTING_BEAM_GRID_CELLS_PER_TICK
        set row = index / WGL_HUNTING_BEAM_GRID_WIDTH
        set column = index - row * WGL_HUNTING_BEAM_GRID_WIDTH
        set worldGridX = WGL_HUNTING_BEAM_GRID_MIN_X + column
        set worldGridY = WGL_HUNTING_BEAM_GRID_MIN_Y + row
        set x = I2R(worldGridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
        set y = I2R(worldGridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
        set cacheKey = (worldGridX + 1024) * 4096 + worldGridY + 1024
        if HaveSavedInteger(WGL_HUNTING_TERRAIN_CACHE_HT, 0, cacheKey) then
            set terrainClear = LoadInteger(WGL_HUNTING_TERRAIN_CACHE_HT, 0, cacheKey) != 0
            set WGL_HUNTING_BEAM_GRID_CACHE_HITS = WGL_HUNTING_BEAM_GRID_CACHE_HITS + 1
        else
            set terrainClear = WGL_TerrainPointClear(x, y)
            if WGL_HUNTING_TERRAIN_CACHE_ENTRIES >= WGL_HUNTING_TERRAIN_CACHE_MAX_ENTRIES then
                call FlushChildHashtable(WGL_HUNTING_TERRAIN_CACHE_HT, 0)
                set WGL_HUNTING_TERRAIN_CACHE_ENTRIES = 0
            endif
            if terrainClear then
                call SaveInteger(WGL_HUNTING_TERRAIN_CACHE_HT, 0, cacheKey, 1)
            else
                call SaveInteger(WGL_HUNTING_TERRAIN_CACHE_HT, 0, cacheKey, 0)
            endif
            set WGL_HUNTING_TERRAIN_CACHE_ENTRIES = WGL_HUNTING_TERRAIN_CACHE_ENTRIES + 1
            set WGL_HUNTING_BEAM_GRID_CACHE_MISSES = WGL_HUNTING_BEAM_GRID_CACHE_MISSES + 1
            set cacheMisses = cacheMisses + 1
        endif
        set WGL_HUNTING_BEAM_GRID_PASSABLE[index] = terrainClear and not WGL_BuildingPointBlocked(x, y) and not WGL_TreeBlocksPoint(x, y)
        set index = index + 1
        set visited = visited + 1
    endloop
    set WGL_HUNTING_BEAM_GRID_CURSOR = index
    if index >= cellCount then
        set WGL_HUNTING_BEAM_GRID_READY = true
        return true
    endif
    return false
endfunction

function WGL_HuntingBeamSegmentClear takes unit caster, real x1, real y1, real x2, real y2, boolean treeBreaking returns boolean
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real length = SquareRoot(dx * dx + dy * dy)
    local real clearance
    local real offsetX
    local real offsetY
    set WGL_HUNTING_BEAM_SEGMENT_CHECKS = WGL_HUNTING_BEAM_SEGMENT_CHECKS + 1
    if not WGL_HuntingBeamGridSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    if length <= 0.5 then
        return true
    endif
    set clearance = WGL_HUNTING_BEAM_CLEARANCE
    if clearance <= 0.5 then
        return true
    endif
    set offsetX = -dy / length * clearance
    set offsetY = dx / length * clearance
    if not WGL_HuntingBeamGridSegmentClear(x1 + offsetX, y1 + offsetY, x2 + offsetX, y2 + offsetY) then
        return false
    endif
    return WGL_HuntingBeamGridSegmentClear(x1 - offsetX, y1 - offsetY, x2 - offsetX, y2 - offsetY)
endfunction

function WGL_HuntingBeamAddEnemy takes unit victim, real x, real y, real contactRadius returns nothing
    local integer index
    local integer farthestIndex = -1
    local real dx
    local real dy
    local real distanceSquared
    local real farthestDistanceSquared = -1.0
    if victim == null or contactRadius <= 0.0 then
        return
    endif
    if WGL_HUNTING_BEAM_ENEMY_COUNT < WGL_HUNTING_BEAM_MAX_ENEMIES then
        set index = WGL_HUNTING_BEAM_ENEMY_COUNT
        set WGL_HUNTING_BEAM_ENEMY_COUNT = WGL_HUNTING_BEAM_ENEMY_COUNT + 1
    else
        set index = 0
        loop
            exitwhen index >= WGL_HUNTING_BEAM_ENEMY_COUNT
            set dx = WGL_HUNTING_BEAM_ENEMY_X[index] - WGL_HUNTING_BEAM_NODE_X[0]
            set dy = WGL_HUNTING_BEAM_ENEMY_Y[index] - WGL_HUNTING_BEAM_NODE_Y[0]
            set distanceSquared = dx * dx + dy * dy
            if distanceSquared > farthestDistanceSquared then
                set farthestDistanceSquared = distanceSquared
                set farthestIndex = index
            endif
            set index = index + 1
        endloop
        set dx = x - WGL_HUNTING_BEAM_NODE_X[0]
        set dy = y - WGL_HUNTING_BEAM_NODE_Y[0]
        if dx * dx + dy * dy >= farthestDistanceSquared or farthestIndex < 0 then
            return
        endif
        set index = farthestIndex
    endif
    set WGL_HUNTING_BEAM_ENEMY[index] = victim
    set WGL_HUNTING_BEAM_ENEMY_X[index] = x
    set WGL_HUNTING_BEAM_ENEMY_Y[index] = y
    set WGL_HUNTING_BEAM_ENEMY_RADIUS[index] = contactRadius
endfunction

function WGL_HuntingBeamCollectEnemies takes integer timerId, unit caster, real centerX, real centerY, real radius, real damageRadius returns nothing
    local unit victim
    local group huntingUniqueHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, WGL_HUNTING_HIT_SET_KEY)
    local real dx
    local real dy
    local real radiusSquared = radius * radius
    local real contactRadius
    if WGL_HUNTING_BEAM_ENEMY_GROUP == null then
        set WGL_HUNTING_BEAM_ENEMY_GROUP = CreateGroup()
    else
        call GroupClear(WGL_HUNTING_BEAM_ENEMY_GROUP)
    endif
    call GroupEnumUnitsInRange(WGL_HUNTING_BEAM_ENEMY_GROUP, centerX, centerY, radius, null)
    loop
        set victim = FirstOfGroup(WGL_HUNTING_BEAM_ENEMY_GROUP)
        exitwhen victim == null
        call GroupRemoveUnit(WGL_HUNTING_BEAM_ENEMY_GROUP, victim)
        set dx = GetUnitX(victim) - centerX
        set dy = GetUnitY(victim) - centerY
        if dx * dx + dy * dy <= radiusSquared and WGL_IsHuntingTarget(caster, victim) then
            if huntingUniqueHits != null and IsUnitInGroup(victim, huntingUniqueHits) then
                set WGL_HUNTING_BEAM_EXCLUDED_ENEMIES = WGL_HUNTING_BEAM_EXCLUDED_ENEMIES + 1
            else
                set contactRadius = WGL_HuntingContactRadius(caster, victim, damageRadius)
                call WGL_HuntingBeamAddEnemy(victim, GetUnitX(victim), GetUnitY(victim), contactRadius)
            endif
        endif
    endloop
    call GroupClear(WGL_HUNTING_BEAM_ENEMY_GROUP)
    set victim = null
    set huntingUniqueHits = null
endfunction

function WGL_HuntingBeamChildIsBetter takes integer candidate, integer existing returns boolean
    if WGL_HUNTING_BEAM_CHILD_HITS[candidate] != WGL_HUNTING_BEAM_CHILD_HITS[existing] then
        return WGL_HUNTING_BEAM_CHILD_HITS[candidate] > WGL_HUNTING_BEAM_CHILD_HITS[existing]
    endif
    if RAbsBJ(WGL_HUNTING_BEAM_CHILD_LENGTH[candidate] - WGL_HUNTING_BEAM_CHILD_LENGTH[existing]) > 0.001 then
        return WGL_HUNTING_BEAM_CHILD_LENGTH[candidate] < WGL_HUNTING_BEAM_CHILD_LENGTH[existing]
    endif
    if RAbsBJ(WGL_HUNTING_BEAM_CHILD_TURN[candidate] - WGL_HUNTING_BEAM_CHILD_TURN[existing]) > 0.0001 then
        return WGL_HUNTING_BEAM_CHILD_TURN[candidate] < WGL_HUNTING_BEAM_CHILD_TURN[existing]
    endif
    return WGL_HUNTING_BEAM_CHILD_ACUTE[candidate] < WGL_HUNTING_BEAM_CHILD_ACUTE[existing]
endfunction

function WGL_HuntingBeamRouteIsBetter takes integer hits, real length, real turnTotal, integer acuteTurns returns boolean
    if hits <= 0 then
        return false
    endif
    if WGL_HUNTING_BEAM_BEST_NODE < 0 then
        return true
    endif
    if hits != WGL_HUNTING_BEAM_BEST_HITS then
        return hits > WGL_HUNTING_BEAM_BEST_HITS
    endif
    if RAbsBJ(length - WGL_HUNTING_BEAM_BEST_LENGTH) > 0.001 then
        return length < WGL_HUNTING_BEAM_BEST_LENGTH
    endif
    if RAbsBJ(turnTotal - WGL_HUNTING_BEAM_BEST_TURN) > 0.0001 then
        return turnTotal < WGL_HUNTING_BEAM_BEST_TURN
    endif
    return acuteTurns < WGL_HUNTING_BEAM_BEST_ACUTE
endfunction

function WGL_HuntingBeamAppendChild takes integer parent, integer hits, real x, real y, real angle, real length, real turnTotal, integer acuteTurns returns integer
    local integer child
    if WGL_HUNTING_BEAM_CHILD_COUNT >= WGL_HUNTING_BEAM_CHILD_CAPACITY then
        return -1
    endif
    set child = WGL_HUNTING_BEAM_CHILD_COUNT
    set WGL_HUNTING_BEAM_CHILD_COUNT = WGL_HUNTING_BEAM_CHILD_COUNT + 1
    set WGL_HUNTING_BEAM_CHILD_PARENT[child] = parent
    set WGL_HUNTING_BEAM_CHILD_HITS[child] = hits
    set WGL_HUNTING_BEAM_CHILD_ACUTE[child] = acuteTurns
    set WGL_HUNTING_BEAM_CHILD_X[child] = x
    set WGL_HUNTING_BEAM_CHILD_Y[child] = y
    set WGL_HUNTING_BEAM_CHILD_ANGLE[child] = angle
    set WGL_HUNTING_BEAM_CHILD_LENGTH[child] = length
    set WGL_HUNTING_BEAM_CHILD_TURN[child] = turnTotal
    return child
endfunction

function WGL_HuntingBeamSetChildNewHits takes integer child, integer newHitCount returns nothing
    local integer index = 0
    local integer base
    if child < 0 then
        return
    endif
    set WGL_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[child] = newHitCount
    set base = child * WGL_HUNTING_BEAM_MAX_ENEMIES
    loop
        exitwhen index >= newHitCount
        set WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[base + index] = WGL_HUNTING_BEAM_TEMP_HIT_INDEX[index]
        set index = index + 1
    endloop
endfunction

function WGL_HuntingBeamCopyChildNewHits takes integer destination, integer source returns nothing
    local integer index = 0
    local integer count = WGL_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[source]
    local integer destinationBase = destination * WGL_HUNTING_BEAM_MAX_ENEMIES
    local integer sourceBase = source * WGL_HUNTING_BEAM_MAX_ENEMIES
    set WGL_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[destination] = count
    loop
        exitwhen index >= count
        set WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[destinationBase + index] = WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[sourceBase + index]
        set index = index + 1
    endloop
endfunction

function WGL_HuntingBeamSelectBestChild takes integer startIndex returns integer
    local integer index = startIndex
    local integer best
    if WGL_HUNTING_BEAM_CHILD_COUNT <= 0 then
        return -1
    endif
    set best = startIndex
    loop
        exitwhen index >= WGL_HUNTING_BEAM_CHILD_COUNT
        if WGL_HuntingBeamChildIsBetter(index, best) then
            set best = index
        endif
        set index = index + 1
    endloop
    return best
endfunction

function WGL_HuntingBeamCommitHeapSiftDown takes integer index, integer count returns nothing
    local integer value = WGL_HUNTING_BEAM_COMMIT_HEAP[index]
    local integer child
    local integer right
    local integer worst
    loop
        set child = index * 2 + 1
        exitwhen child >= count
        set right = child + 1
        set worst = child
        set WGL_HUNTING_BEAM_HEAP_COMPARISONS = WGL_HUNTING_BEAM_HEAP_COMPARISONS + 1
        if right < count and WGL_HuntingBeamChildIsBetter(WGL_HUNTING_BEAM_COMMIT_HEAP[child], WGL_HUNTING_BEAM_COMMIT_HEAP[right]) then
            set worst = right
        endif
        set WGL_HUNTING_BEAM_HEAP_COMPARISONS = WGL_HUNTING_BEAM_HEAP_COMPARISONS + 1
        if not WGL_HuntingBeamChildIsBetter(value, WGL_HUNTING_BEAM_COMMIT_HEAP[worst]) then
            exitwhen true
        endif
        set WGL_HUNTING_BEAM_COMMIT_HEAP[index] = WGL_HUNTING_BEAM_COMMIT_HEAP[worst]
        set index = worst
    endloop
    set WGL_HUNTING_BEAM_COMMIT_HEAP[index] = value
endfunction

function WGL_HuntingBeamBuildCommitQueue takes nothing returns nothing
    local integer queueCount = WGL_HUNTING_BEAM_CHILD_COUNT
    local integer index
    local integer remaining
    if queueCount > WGL_HUNTING_BEAM_WIDTH then
        set queueCount = WGL_HUNTING_BEAM_WIDTH
    endif
    set WGL_HUNTING_BEAM_COMMIT_QUEUE_COUNT = queueCount
    if queueCount <= 0 then
        set WGL_HUNTING_BEAM_COMMIT_QUEUE_READY = true
        return
    endif
    set index = 0
    loop
        exitwhen index >= queueCount
        set WGL_HUNTING_BEAM_COMMIT_HEAP[index] = index
        set index = index + 1
    endloop
    set index = queueCount / 2 - 1
    loop
        exitwhen index < 0
        call WGL_HuntingBeamCommitHeapSiftDown(index, queueCount)
        set index = index - 1
    endloop
    set index = queueCount
    loop
        exitwhen index >= WGL_HUNTING_BEAM_CHILD_COUNT
        set WGL_HUNTING_BEAM_HEAP_COMPARISONS = WGL_HUNTING_BEAM_HEAP_COMPARISONS + 1
        if WGL_HuntingBeamChildIsBetter(index, WGL_HUNTING_BEAM_COMMIT_HEAP[0]) then
            set WGL_HUNTING_BEAM_COMMIT_HEAP[0] = index
            call WGL_HuntingBeamCommitHeapSiftDown(0, queueCount)
        endif
        set index = index + 1
    endloop
    set remaining = queueCount
    loop
        exitwhen remaining <= 0
        set WGL_HUNTING_BEAM_COMMIT_QUEUE[remaining - 1] = WGL_HUNTING_BEAM_COMMIT_HEAP[0]
        set remaining = remaining - 1
        if remaining > 0 then
            set WGL_HUNTING_BEAM_COMMIT_HEAP[0] = WGL_HUNTING_BEAM_COMMIT_HEAP[remaining]
            call WGL_HuntingBeamCommitHeapSiftDown(0, remaining)
        endif
    endloop
    set WGL_HUNTING_BEAM_COMMIT_QUEUE_READY = true
endfunction

function WGL_HuntingBeamRemoveChild takes integer index returns nothing
    local integer last = WGL_HUNTING_BEAM_CHILD_COUNT - 1
    local integer newHitCount
    local integer destinationBase
    local integer sourceBase
    local integer hitIndex
    if index < 0 or index > last then
        return
    endif
    if index != last then
        set WGL_HUNTING_BEAM_CHILD_PARENT[index] = WGL_HUNTING_BEAM_CHILD_PARENT[last]
        set WGL_HUNTING_BEAM_CHILD_HITS[index] = WGL_HUNTING_BEAM_CHILD_HITS[last]
        set WGL_HUNTING_BEAM_CHILD_ACUTE[index] = WGL_HUNTING_BEAM_CHILD_ACUTE[last]
        set WGL_HUNTING_BEAM_CHILD_X[index] = WGL_HUNTING_BEAM_CHILD_X[last]
        set WGL_HUNTING_BEAM_CHILD_Y[index] = WGL_HUNTING_BEAM_CHILD_Y[last]
        set WGL_HUNTING_BEAM_CHILD_ANGLE[index] = WGL_HUNTING_BEAM_CHILD_ANGLE[last]
        set WGL_HUNTING_BEAM_CHILD_LENGTH[index] = WGL_HUNTING_BEAM_CHILD_LENGTH[last]
        set WGL_HUNTING_BEAM_CHILD_TURN[index] = WGL_HUNTING_BEAM_CHILD_TURN[last]
        set newHitCount = WGL_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[last]
        set WGL_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[index] = newHitCount
        set destinationBase = index * WGL_HUNTING_BEAM_MAX_ENEMIES
        set sourceBase = last * WGL_HUNTING_BEAM_MAX_ENEMIES
        set hitIndex = 0
        loop
            exitwhen hitIndex >= newHitCount
            set WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[destinationBase + hitIndex] = WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[sourceBase + hitIndex]
            set hitIndex = hitIndex + 1
        endloop
    endif
    set WGL_HUNTING_BEAM_CHILD_COUNT = last
endfunction

function WGL_HuntingBeamCommitChildren takes nothing returns boolean
    local integer kept = WGL_HUNTING_BEAM_COMMIT_KEPT
    local integer total = WGL_HUNTING_BEAM_COMMIT_QUEUE_COUNT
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
        exitwhen kept >= total or processed >= WGL_HUNTING_BEAM_COMMITS_PER_TICK
        if WGL_HUNTING_BEAM_NODE_COUNT >= WGL_HUNTING_BEAM_MAX_NODES then
            set done = true
            exitwhen true
        endif
        set child = WGL_HUNTING_BEAM_COMMIT_QUEUE[kept]
        set parent = WGL_HUNTING_BEAM_CHILD_PARENT[child]
        set node = WGL_HUNTING_BEAM_NODE_COUNT
        set WGL_HUNTING_BEAM_NODE_COUNT = node + 1
        set WGL_HUNTING_BEAM_COMMIT_NODES = WGL_HUNTING_BEAM_COMMIT_NODES + 1
        set WGL_HUNTING_BEAM_NODE_PARENT[node] = parent
        set WGL_HUNTING_BEAM_NODE_DEPTH[node] = WGL_HUNTING_BEAM_NODE_DEPTH[parent] + 1
        set WGL_HUNTING_BEAM_NODE_HITS[node] = WGL_HUNTING_BEAM_CHILD_HITS[child]
        set WGL_HUNTING_BEAM_NODE_ACUTE[node] = WGL_HUNTING_BEAM_CHILD_ACUTE[child]
        set WGL_HUNTING_BEAM_NODE_X[node] = WGL_HUNTING_BEAM_CHILD_X[child]
        set WGL_HUNTING_BEAM_NODE_Y[node] = WGL_HUNTING_BEAM_CHILD_Y[child]
        set WGL_HUNTING_BEAM_NODE_ANGLE[node] = WGL_HUNTING_BEAM_CHILD_ANGLE[child]
        set WGL_HUNTING_BEAM_NODE_LENGTH[node] = WGL_HUNTING_BEAM_CHILD_LENGTH[child]
        set WGL_HUNTING_BEAM_NODE_TURN[node] = WGL_HUNTING_BEAM_CHILD_TURN[child]
        set newHitCount = WGL_HUNTING_BEAM_CHILD_NEW_HIT_COUNT[child]
        set newHitOffset = child * WGL_HUNTING_BEAM_MAX_ENEMIES
        set newHitIndex = 0
        if WGL_HUNTING_BEAM_ENEMY_COUNT <= WGL_HUNTING_BEAM_NODE_HIT_SLOTS then
            set parentHitBase = parent * WGL_HUNTING_BEAM_NODE_HIT_SLOTS
            set nodeHitBase = node * WGL_HUNTING_BEAM_NODE_HIT_SLOTS
            set hitSlot = 0
            loop
                exitwhen hitSlot >= WGL_HUNTING_BEAM_NODE_HIT_SLOTS
                set WGL_HUNTING_BEAM_NODE_HIT[nodeHitBase + hitSlot] = WGL_HUNTING_BEAM_NODE_HIT[parentHitBase + hitSlot]
                set hitSlot = hitSlot + 1
            endloop
            loop
                exitwhen newHitIndex >= newHitCount
                set enemyIndex = WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[newHitOffset + newHitIndex]
                set WGL_HUNTING_BEAM_NODE_HIT[nodeHitBase + enemyIndex] = true
                set WGL_HUNTING_BEAM_NEW_HIT_WRITES = WGL_HUNTING_BEAM_NEW_HIT_WRITES + 1
                set newHitIndex = newHitIndex + 1
            endloop
        else
            loop
                exitwhen newHitIndex >= newHitCount
                set enemyIndex = WGL_HUNTING_BEAM_CHILD_NEW_HIT_INDEX[newHitOffset + newHitIndex]
                call SaveInteger(WGL_CHARGE_HT, WGL_HUNTING_BEAM_HIT_PARENT_BASE - enemyIndex, node, 1)
                set WGL_HUNTING_BEAM_NEW_HIT_WRITES = WGL_HUNTING_BEAM_NEW_HIT_WRITES + 1
                set newHitIndex = newHitIndex + 1
            endloop
        endif
        set WGL_HUNTING_BEAM_NODES[kept] = node
        set kept = kept + 1
        if WGL_HuntingBeamRouteIsBetter(WGL_HUNTING_BEAM_NODE_HITS[node], WGL_HUNTING_BEAM_NODE_LENGTH[node], WGL_HUNTING_BEAM_NODE_TURN[node], WGL_HUNTING_BEAM_NODE_ACUTE[node]) then
            set WGL_HUNTING_BEAM_BEST_NODE = node
            set WGL_HUNTING_BEAM_BEST_HITS = WGL_HUNTING_BEAM_NODE_HITS[node]
            set WGL_HUNTING_BEAM_BEST_LENGTH = WGL_HUNTING_BEAM_NODE_LENGTH[node]
            set WGL_HUNTING_BEAM_BEST_TURN = WGL_HUNTING_BEAM_NODE_TURN[node]
            set WGL_HUNTING_BEAM_BEST_ACUTE = WGL_HUNTING_BEAM_NODE_ACUTE[node]
        endif
        set processed = processed + 1
    endloop
    set WGL_HUNTING_BEAM_COMMIT_KEPT = kept
    if done or kept >= total or WGL_HUNTING_BEAM_NODE_COUNT >= WGL_HUNTING_BEAM_MAX_NODES then
        set WGL_HUNTING_BEAM_COUNT = kept
        set WGL_HUNTING_BEAM_CHILD_COUNT = 0
        if WGL_HUNTING_BEAM_DEDUP_KEY != 0 then
            call FlushChildHashtable(WGL_CHARGE_HT, WGL_HUNTING_BEAM_DEDUP_KEY)
            set WGL_HUNTING_BEAM_DEDUP_KEY = 0
        endif
        set WGL_HUNTING_BEAM_COMMIT_KEPT = 0
        set WGL_HUNTING_BEAM_COMMIT_ACTIVE = false
        set WGL_HUNTING_BEAM_COMMIT_QUEUE_COUNT = 0
        set WGL_HUNTING_BEAM_COMMIT_QUEUE_READY = false
        set WGL_HUNTING_BEAM_PARENT_CURSOR = 0
        set WGL_HUNTING_BEAM_DIRECTION_CURSOR = 0
        return true
    endif
    return false
endfunction

function WGL_HuntingBeamGenerateChildren takes integer timerId, unit caster, boolean treeBreaking returns boolean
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
    local real centerX = LoadReal(WGL_CHARGE_HT, timerId, 140)
    local real centerY = LoadReal(WGL_CHARGE_HT, timerId, 141)
    local real radius = LoadReal(WGL_CHARGE_HT, timerId, 142)
    local real budget = LoadReal(WGL_CHARGE_HT, timerId, 143)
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
    if WGL_HUNTING_BEAM_COMMIT_ACTIVE then
        if not WGL_HUNTING_BEAM_COMMIT_QUEUE_READY then
            call WGL_HuntingBeamBuildCommitQueue()
        endif
        return WGL_HuntingBeamCommitChildren()
    endif
    if WGL_HUNTING_BEAM_COUNT <= 0 then
        return true
    endif
    set WGL_HUNTING_BEAM_GENERATE_CALLS = WGL_HUNTING_BEAM_GENERATE_CALLS + 1
    if WGL_HUNTING_BEAM_PARENT_CURSOR >= WGL_HUNTING_BEAM_COUNT then
        set WGL_HUNTING_BEAM_PARENT_CURSOR = 0
    endif
    if WGL_HUNTING_BEAM_PARENT_CURSOR == 0 and WGL_HUNTING_BEAM_DIRECTION_CURSOR == 0 then
        set WGL_HUNTING_BEAM_CHILD_COUNT = 0
        set WGL_HUNTING_BEAM_PARENT_HIT_NODE = -1
        set WGL_HUNTING_BEAM_SEARCH_STAMP = WGL_HUNTING_BEAM_SEARCH_STAMP + 1
        if WGL_HUNTING_BEAM_SEARCH_STAMP > 2000000000 then
            set WGL_HUNTING_BEAM_SEARCH_STAMP = 1
        endif
        set WGL_HUNTING_BEAM_DEDUP_KEY = WGL_HUNTING_BEAM_DEDUP_PARENT_BASE - WGL_HUNTING_BEAM_SEARCH_STAMP
    endif
    set parentIndex = WGL_HUNTING_BEAM_PARENT_CURSOR
    set parentEnd = parentIndex + WGL_HUNTING_BEAM_PARENTS_PER_TICK
    if parentEnd > WGL_HUNTING_BEAM_COUNT then
        set parentEnd = WGL_HUNTING_BEAM_COUNT
    endif
    loop
        exitwhen parentIndex >= parentEnd
        set parent = WGL_HUNTING_BEAM_NODES[parentIndex]
        call WGL_HuntingBeamLoadParentHits(parent)
        set guideEnemy = -1
        set guideBestDistanceSquared = 999999999.0
        if WGL_HUNTING_BEAM_NODE_DEPTH[parent] > 0 then
            set guideCandidate = 0
            loop
                exitwhen guideCandidate >= WGL_HUNTING_BEAM_ENEMY_COUNT
                if not WGL_HUNTING_BEAM_PARENT_HIT[guideCandidate] then
                    set dx = WGL_HUNTING_BEAM_ENEMY_X[guideCandidate] - WGL_HUNTING_BEAM_NODE_X[parent]
                    set dy = WGL_HUNTING_BEAM_ENEMY_Y[guideCandidate] - WGL_HUNTING_BEAM_NODE_Y[parent]
                    set guideDistanceSquared = dx * dx + dy * dy
                    if guideDistanceSquared < guideBestDistanceSquared then
                        set guideBestDistanceSquared = guideDistanceSquared
                        set guideEnemy = guideCandidate
                    endif
                endif
                set guideCandidate = guideCandidate + 1
            endloop
        endif
        if WGL_HUNTING_BEAM_NODE_DEPTH[parent] == 0 then
            set directionCount = WGL_HUNTING_BEAM_INITIAL_DIRECTIONS
        else
            set directionCount = WGL_HUNTING_BEAM_DIRECTIONS
            if guideEnemy >= 0 and WGL_HUNTING_BEAM_GUIDE_DIRECTIONS > 0 then
                set directionCount = directionCount + WGL_HUNTING_BEAM_GUIDE_DIRECTIONS
            endif
        endif
        set directionIndex = WGL_HUNTING_BEAM_DIRECTION_CURSOR
        loop
            exitwhen directionIndex >= directionCount
            if WGL_HUNTING_BEAM_NODE_DEPTH[parent] == 0 then
                set directionDelta = 0.0
                set nextAngle = 2.0 * bj_PI * I2R(directionIndex) / I2R(directionCount)
            elseif guideEnemy >= 0 and directionIndex >= WGL_HUNTING_BEAM_DIRECTIONS then
                set guideAngle = Atan2(WGL_HUNTING_BEAM_ENEMY_Y[guideEnemy] - WGL_HUNTING_BEAM_NODE_Y[parent], WGL_HUNTING_BEAM_ENEMY_X[guideEnemy] - WGL_HUNTING_BEAM_NODE_X[parent])
                set guideDelta = Atan2(Sin(guideAngle - WGL_HUNTING_BEAM_NODE_ANGLE[parent]), Cos(guideAngle - WGL_HUNTING_BEAM_NODE_ANGLE[parent]))
                set directionDelta = guideDelta
                set nextAngle = Atan2(Sin(guideAngle), Cos(guideAngle))
            else
                set directionDelta = I2R(directionIndex - 2) * WGL_HUNTING_BEAM_TURN_STEP
                set nextAngle = Atan2(Sin(WGL_HUNTING_BEAM_NODE_ANGLE[parent] + directionDelta), Cos(WGL_HUNTING_BEAM_NODE_ANGLE[parent] + directionDelta))
            endif
            set directionX = Cos(nextAngle)
            set directionY = Sin(nextAngle)
            set moveLength = RMinBJ(WGL_HUNTING_BEAM_STEP, budget - WGL_HUNTING_BEAM_NODE_LENGTH[parent])
            set relativeX = WGL_HUNTING_BEAM_NODE_X[parent] - centerX
            set relativeY = WGL_HUNTING_BEAM_NODE_Y[parent] - centerY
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
                set nextX = WGL_HUNTING_BEAM_NODE_X[parent] + directionX * moveLength
                set nextY = WGL_HUNTING_BEAM_NODE_Y[parent] + directionY * moveLength
                set nextLength = WGL_HUNTING_BEAM_NODE_LENGTH[parent] + moveLength
                set dx = nextX - centerX
                set dy = nextY - centerY
                if nextLength <= budget + 0.001 and dx * dx + dy * dy <= radiusSquared + 0.01 and WGL_HuntingBeamSegmentClear(caster, WGL_HUNTING_BEAM_NODE_X[parent], WGL_HUNTING_BEAM_NODE_Y[parent], nextX, nextY, treeBreaking) then
                set newHits = 0
                set segmentMinX = RMinBJ(WGL_HUNTING_BEAM_NODE_X[parent], nextX)
                set segmentMaxX = RMaxBJ(WGL_HUNTING_BEAM_NODE_X[parent], nextX)
                set segmentMinY = RMinBJ(WGL_HUNTING_BEAM_NODE_Y[parent], nextY)
                set segmentMaxY = RMaxBJ(WGL_HUNTING_BEAM_NODE_Y[parent], nextY)
                set enemyIndex = 0
                loop
                    exitwhen enemyIndex >= WGL_HUNTING_BEAM_ENEMY_COUNT
                    set enemyX = WGL_HUNTING_BEAM_ENEMY_X[enemyIndex]
                    set enemyY = WGL_HUNTING_BEAM_ENEMY_Y[enemyIndex]
                    set enemyRadius = WGL_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex]
                    if enemyX + enemyRadius >= segmentMinX and enemyX - enemyRadius <= segmentMaxX and enemyY + enemyRadius >= segmentMinY and enemyY - enemyRadius <= segmentMaxY then
                        set WGL_HUNTING_BEAM_ENEMY_CHECKS = WGL_HUNTING_BEAM_ENEMY_CHECKS + 1
                        set distanceSquared = WGL_PointSegmentDistanceSquared(enemyX, enemyY, WGL_HUNTING_BEAM_NODE_X[parent], WGL_HUNTING_BEAM_NODE_Y[parent], nextX, nextY)
                        set contactRadiusSquared = enemyRadius * enemyRadius
                        if distanceSquared <= contactRadiusSquared and not WGL_HUNTING_BEAM_PARENT_HIT[enemyIndex] then
                            set WGL_HUNTING_BEAM_TEMP_HIT_INDEX[newHits] = enemyIndex
                            set newHits = newHits + 1
                        endif
                    endif
                    set enemyIndex = enemyIndex + 1
                endloop
                set totalHits = WGL_HUNTING_BEAM_NODE_HITS[parent] + newHits
                set turnTotal = WGL_HUNTING_BEAM_NODE_TURN[parent] + RAbsBJ(directionDelta)
                set acuteTurns = WGL_HUNTING_BEAM_NODE_ACUTE[parent]
                if RAbsBJ(directionDelta) >= WGL_HUNTING_BEAM_ACUTE_TURN then
                    set acuteTurns = acuteTurns + 1
                endif
                set cellX = WGL_PathFloor((nextX - centerX) / 64.0) + 16
                set cellY = WGL_PathFloor((nextY - centerY) / 64.0) + 16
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
                set childKey = (((cellX * 33 + cellY) * 32 + angleBucket) * (WGL_HUNTING_BEAM_MAX_ENEMIES + 1) + totalHits)
                set WGL_HUNTING_BEAM_DEDUP_CHECKS = WGL_HUNTING_BEAM_DEDUP_CHECKS + 1
                if HaveSavedInteger(WGL_CHARGE_HT, WGL_HUNTING_BEAM_DEDUP_KEY, childKey) then
                    set existing = LoadInteger(WGL_CHARGE_HT, WGL_HUNTING_BEAM_DEDUP_KEY, childKey)
                    set child = WGL_HuntingBeamAppendChild(parent, totalHits, nextX, nextY, nextAngle, nextLength, turnTotal, acuteTurns)
                    if child >= 0 then
                        call WGL_HuntingBeamSetChildNewHits(child, newHits)
                        if WGL_HuntingBeamChildIsBetter(child, existing) then
                            set WGL_HUNTING_BEAM_CHILD_PARENT[existing] = WGL_HUNTING_BEAM_CHILD_PARENT[child]
                            set WGL_HUNTING_BEAM_CHILD_HITS[existing] = WGL_HUNTING_BEAM_CHILD_HITS[child]
                            set WGL_HUNTING_BEAM_CHILD_ACUTE[existing] = WGL_HUNTING_BEAM_CHILD_ACUTE[child]
                            set WGL_HUNTING_BEAM_CHILD_X[existing] = WGL_HUNTING_BEAM_CHILD_X[child]
                            set WGL_HUNTING_BEAM_CHILD_Y[existing] = WGL_HUNTING_BEAM_CHILD_Y[child]
                            set WGL_HUNTING_BEAM_CHILD_ANGLE[existing] = WGL_HUNTING_BEAM_CHILD_ANGLE[child]
                            set WGL_HUNTING_BEAM_CHILD_LENGTH[existing] = WGL_HUNTING_BEAM_CHILD_LENGTH[child]
                            set WGL_HUNTING_BEAM_CHILD_TURN[existing] = WGL_HUNTING_BEAM_CHILD_TURN[child]
                            call WGL_HuntingBeamCopyChildNewHits(existing, child)
                        endif
                        call WGL_HuntingBeamRemoveChild(child)
                    endif
                else
                    set child = WGL_HuntingBeamAppendChild(parent, totalHits, nextX, nextY, nextAngle, nextLength, turnTotal, acuteTurns)
                    if child >= 0 then
                        call WGL_HuntingBeamSetChildNewHits(child, newHits)
                        call SaveInteger(WGL_CHARGE_HT, WGL_HUNTING_BEAM_DEDUP_KEY, childKey, child)
                    endif
                endif
                endif
            endif
            set directionIndex = directionIndex + 1
            set processedDirections = processedDirections + 1
            set WGL_HUNTING_BEAM_DIRECTIONS_SCANNED = WGL_HUNTING_BEAM_DIRECTIONS_SCANNED + 1
            if directionIndex < directionCount and processedDirections >= WGL_HUNTING_BEAM_DIRECTIONS_PER_TICK then
                set WGL_HUNTING_BEAM_PARENT_CURSOR = parentIndex
                set WGL_HUNTING_BEAM_DIRECTION_CURSOR = directionIndex
                call WGL_HuntingBeamTrackDirections(processedDirections)
                return false
            endif
        endloop
        set WGL_HUNTING_BEAM_DIRECTION_CURSOR = 0
        set parentIndex = parentIndex + 1
        if parentIndex < parentEnd and processedDirections >= WGL_HUNTING_BEAM_DIRECTIONS_PER_TICK then
            exitwhen true
        endif
    endloop
    set WGL_HUNTING_BEAM_PARENT_CURSOR = parentIndex
    if WGL_HUNTING_BEAM_PARENT_CURSOR < WGL_HUNTING_BEAM_COUNT then
        call WGL_HuntingBeamTrackDirections(processedDirections)
        return false
    endif
    set WGL_HUNTING_BEAM_PARENT_CURSOR = 0
    set WGL_HUNTING_BEAM_DIRECTION_CURSOR = 0
    set WGL_HUNTING_BEAM_COMMIT_ACTIVE = true
    set WGL_HUNTING_BEAM_COMMIT_KEPT = 0
    set WGL_HUNTING_BEAM_COMMIT_QUEUE_READY = false
    call WGL_HuntingBeamTrackDirections(processedDirections)
    return false
endfunction

function WGL_HuntingBeamPrepare takes integer timerId, unit caster returns nothing
    local real centerX = LoadReal(WGL_CHARGE_HT, timerId, 140)
    local real centerY = LoadReal(WGL_CHARGE_HT, timerId, 141)
    local real radius = LoadReal(WGL_CHARGE_HT, timerId, 142)
    local real clearance = BlzGetUnitCollisionSize(caster)
    local integer hitSlot = 0
    if clearance < 0.0 then
        set clearance = 0.0
    endif
    set WGL_HUNTING_BEAM_CLEARANCE = clearance + WGL_HUNTING_CONTACT_PADDING
    set WGL_HUNTING_BEAM_OWNER = timerId
    set WGL_HUNTING_BEAM_NODE_COUNT = 1
    set WGL_HUNTING_BEAM_NODE_PARENT[0] = -1
    set WGL_HUNTING_BEAM_NODE_DEPTH[0] = 0
    set WGL_HUNTING_BEAM_NODE_HITS[0] = 0
    set WGL_HUNTING_BEAM_NODE_ACUTE[0] = 0
    set WGL_HUNTING_BEAM_NODE_X[0] = centerX
    set WGL_HUNTING_BEAM_NODE_Y[0] = centerY
    set WGL_HUNTING_BEAM_NODE_ANGLE[0] = LoadReal(WGL_CHARGE_HT, timerId, 149)
    set WGL_HUNTING_BEAM_NODE_LENGTH[0] = 0.0
    set WGL_HUNTING_BEAM_NODE_TURN[0] = 0.0
    loop
        exitwhen hitSlot >= WGL_HUNTING_BEAM_NODE_HIT_SLOTS
        set WGL_HUNTING_BEAM_NODE_HIT[hitSlot] = false
        set hitSlot = hitSlot + 1
    endloop
    set WGL_HUNTING_BEAM_COUNT = 1
    set WGL_HUNTING_BEAM_NODES[0] = 0
    set WGL_HUNTING_BEAM_BEST_NODE = -1
    set WGL_HUNTING_BEAM_BEST_HITS = 0
    set WGL_HUNTING_BEAM_BEST_LENGTH = 0.0
    set WGL_HUNTING_BEAM_BEST_TURN = 0.0
    set WGL_HUNTING_BEAM_BEST_ACUTE = 0
    set WGL_HUNTING_BEAM_CHILD_COUNT = 0
    set WGL_HUNTING_BEAM_PARENT_CURSOR = 0
    set WGL_HUNTING_BEAM_DIRECTION_CURSOR = 0
    set WGL_HUNTING_BEAM_PREPARE_STAGE = 1
    set WGL_HUNTING_BEAM_COMMIT_KEPT = 0
    set WGL_HUNTING_BEAM_COMMIT_ACTIVE = false
    set WGL_HUNTING_BEAM_COMMIT_QUEUE_COUNT = 0
    set WGL_HUNTING_BEAM_COMMIT_QUEUE_READY = false
    set WGL_HUNTING_BEAM_FINALIZE_PENDING = false
    set WGL_HUNTING_BEAM_PARENT_HIT_NODE = -1
    set WGL_HUNTING_BEAM_STEP_INDEX = 0
    set WGL_HUNTING_BEAM_ENEMY_COUNT = 0
    set WGL_HUNTING_BEAM_EXCLUDED_ENEMIES = 0
    set WGL_HUNTING_BEAM_GRID_CACHE_HITS = 0
    set WGL_HUNTING_BEAM_GRID_CACHE_MISSES = 0
    set WGL_HUNTING_BEAM_PREPARE_TICKS = 0
    set WGL_HUNTING_BEAM_BUILDINGS_SCANNED = 0
    set WGL_HUNTING_BEAM_TREE_CALLBACKS = 0
    set WGL_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK = 0
    set WGL_HUNTING_BEAM_MAX_GRID_MISSES_TICK = 0
    set WGL_HUNTING_BEAM_GENERATE_CALLS = 0
    set WGL_HUNTING_BEAM_DIRECTIONS_SCANNED = 0
    set WGL_HUNTING_BEAM_MAX_DIRECTIONS_TICK = 0
    set WGL_HUNTING_BEAM_SEGMENT_CHECKS = 0
    set WGL_HUNTING_BEAM_GRID_DDA_CHECKS = 0
    set WGL_HUNTING_BEAM_ENEMY_CHECKS = 0
    set WGL_HUNTING_BEAM_PARENT_HOPS = 0
    set WGL_HUNTING_BEAM_DEDUP_CHECKS = 0
    set WGL_HUNTING_BEAM_HEAP_COMPARISONS = 0
    set WGL_HUNTING_BEAM_COMMIT_NODES = 0
    set WGL_HUNTING_BEAM_NEW_HIT_WRITES = 0
    set WGL_HUNTING_BEAM_MARKER_TESTS = 0
    set WGL_HUNTING_BEAM_SHORTCUT_CHECKS = 0
    set WGL_HUNTING_BEAM_SMOOTH_CORNERS = 0
    set WGL_HUNTING_BEAM_SMOOTH_FALLBACKS = 0
    set WGL_HUNTING_BEAM_MAX_TICK_DDA = 0
    set WGL_HUNTING_BEAM_MAX_TICK_ENEMY = 0
    set WGL_HUNTING_BEAM_MAX_TICK_HEAP = 0
    set WGL_HUNTING_BEAM_BEFORE_DDA = 0
    set WGL_HUNTING_BEAM_BEFORE_ENEMY = 0
    set WGL_HUNTING_BEAM_BEFORE_HEAP = 0
    if WGL_COOLDOWN_CLOCK != null then
        call SaveReal(WGL_CHARGE_HT, timerId, 157, TimerGetElapsed(WGL_COOLDOWN_CLOCK))
    else
        call SaveReal(WGL_CHARGE_HT, timerId, 157, 0.0)
    endif
endfunction

function WGL_HuntingBeamFinishPrepare takes integer timerId, real radius returns nothing
    local real prepareElapsed
    if WGL_COOLDOWN_CLOCK != null then
        set prepareElapsed = TimerGetElapsed(WGL_COOLDOWN_CLOCK) - LoadReal(WGL_CHARGE_HT, timerId, 157)
        call SaveReal(WGL_CHARGE_HT, timerId, 145, TimerGetElapsed(WGL_COOLDOWN_CLOCK))
    else
        set prepareElapsed = 0.0
        call SaveReal(WGL_CHARGE_HT, timerId, 145, 0.0)
    endif
    call WGL_LogRoute("event=HUNTING_BEAM_PLAN_START pursuit=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1) + " radius=" + R2S(radius) + " budget=" + R2S(LoadReal(WGL_CHARGE_HT, timerId, 143)) + " enemies=" + I2S(WGL_HUNTING_BEAM_ENEMY_COUNT) + " excluded=" + I2S(WGL_HUNTING_BEAM_EXCLUDED_ENEMIES) + " prep=" + R2S(prepareElapsed) + " prepTicks=" + I2S(WGL_HUNTING_BEAM_PREPARE_TICKS) + " buildings=" + I2S(WGL_HUNTING_BEAM_BUILDINGS_SCANNED) + " treeCb=" + I2S(WGL_HUNTING_BEAM_TREE_CALLBACKS) + " maxTreeCb=" + I2S(WGL_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK) + " gridHits=" + I2S(WGL_HUNTING_BEAM_GRID_CACHE_HITS) + " gridMisses=" + I2S(WGL_HUNTING_BEAM_GRID_CACHE_MISSES) + " maxGridMiss=" + I2S(WGL_HUNTING_BEAM_MAX_GRID_MISSES_TICK))
    set WGL_HUNTING_BEAM_PREPARE_STAGE = 8
endfunction

function WGL_HuntingBeamPrepareTick takes integer timerId, unit caster returns boolean
    local integer stage = WGL_HUNTING_BEAM_PREPARE_STAGE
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
    set WGL_HUNTING_BEAM_PREPARE_TICKS = WGL_HUNTING_BEAM_PREPARE_TICKS + 1
    set centerX = LoadReal(WGL_CHARGE_HT, timerId, 140)
    set centerY = LoadReal(WGL_CHARGE_HT, timerId, 141)
    set radius = LoadReal(WGL_CHARGE_HT, timerId, 142)
    if stage == 1 then
        set damageRadius = LoadReal(WGL_CHARGE_HT, timerId, 49)
        call WGL_HuntingBeamCollectEnemies(timerId, caster, centerX, centerY, radius, damageRadius)
        if WGL_HUNTING_BEAM_ENEMY_COUNT <= 0 then
            call WGL_HuntingBeamFinishPrepare(timerId, radius)
            return true
        endif
        set WGL_HUNTING_BEAM_PREPARE_STAGE = 2
        return false
    endif
    if stage == 2 then
        call WGL_HuntingBeamBeginBuildingScan(centerX, centerY, radius)
        if WGL_AgilityNode(caster, 'T616') then
            set WGL_TREE_BLOCK_ACTIVE = false
            if WGL_HUNTING_BEAM_TREE_FILTER != null then
                call DestroyBoolExpr(WGL_HUNTING_BEAM_TREE_FILTER)
                set WGL_HUNTING_BEAM_TREE_FILTER = null
            endif
        else
            call WGL_HuntingBeamBeginTreeScan(caster, centerX, centerY, radius)
        endif
        call WGL_HuntingBeamBeginGrid(centerX, centerY, radius)
        set WGL_HUNTING_BEAM_PREPARE_STAGE = 3
        return false
    endif
    if stage == 3 then
        set treeBefore = WGL_HUNTING_BEAM_TREE_CALLBACKS
        set gridMissBefore = WGL_HUNTING_BEAM_GRID_CACHE_MISSES
        set buildingReady = WGL_HuntingBeamLoadBuildingSlice()
        set treeReady = true
        if WGL_HUNTING_BEAM_TREE_FILTER != null then
            set treeReady = WGL_HuntingBeamLoadTreeSlice()
        endif
        set gridReady = false
        if buildingReady then
            set gridReady = WGL_HuntingBeamLoadGridSlice()
        endif
        if WGL_HUNTING_BEAM_TREE_CALLBACKS - treeBefore > WGL_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK then
            set WGL_HUNTING_BEAM_MAX_TREE_CALLBACKS_TICK = WGL_HUNTING_BEAM_TREE_CALLBACKS - treeBefore
        endif
        if WGL_HUNTING_BEAM_GRID_CACHE_MISSES - gridMissBefore > WGL_HUNTING_BEAM_MAX_GRID_MISSES_TICK then
            set WGL_HUNTING_BEAM_MAX_GRID_MISSES_TICK = WGL_HUNTING_BEAM_GRID_CACHE_MISSES - gridMissBefore
        endif
        if buildingReady and treeReady and gridReady then
            call WGL_HuntingBeamFinishPrepare(timerId, radius)
            return true
        endif
    endif
    return false
endfunction

function WGL_HuntingBeamShowPlanMarkers takes unit caster, integer pursuit, integer pathCount returns nothing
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
        exitwhen index >= WGL_HUNTING_BEAM_ENEMY_COUNT
        set WGL_HUNTING_PLAN_MARKER_SEEN[index] = false
        set index = index + 1
    endloop
    set segmentIndex = 1
    loop
        exitwhen segmentIndex >= pathCount
        set startX = WGL_HUNTING_PATH_X[segmentIndex - 1]
        set startY = WGL_HUNTING_PATH_Y[segmentIndex - 1]
        set dx = WGL_HUNTING_PATH_X[segmentIndex] - startX
        set dy = WGL_HUNTING_PATH_Y[segmentIndex] - startY
        set lengthSquared = dx * dx + dy * dy
        loop
            set bestEnemy = -1
            set bestProjection = 999999999.0
            set enemyIndex = 0
            loop
                exitwhen enemyIndex >= WGL_HUNTING_BEAM_ENEMY_COUNT
                if not WGL_HUNTING_PLAN_MARKER_SEEN[enemyIndex] then
                    set WGL_HUNTING_BEAM_MARKER_TESTS = WGL_HUNTING_BEAM_MARKER_TESTS + 1
                    set distanceSquared = WGL_PointSegmentDistanceSquared(WGL_HUNTING_BEAM_ENEMY_X[enemyIndex], WGL_HUNTING_BEAM_ENEMY_Y[enemyIndex], startX, startY, WGL_HUNTING_PATH_X[segmentIndex], WGL_HUNTING_PATH_Y[segmentIndex])
                    set radiusSquared = WGL_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex] * WGL_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex]
                    if distanceSquared <= radiusSquared then
                        if lengthSquared <= 0.0001 then
                            set projection = 0.0
                        else
                            set projection = ((WGL_HUNTING_BEAM_ENEMY_X[enemyIndex] - startX) * dx + (WGL_HUNTING_BEAM_ENEMY_Y[enemyIndex] - startY) * dy) / lengthSquared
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
            set WGL_HUNTING_PLAN_MARKER_SEEN[bestEnemy] = true
            set markerOrder = markerOrder + 1
            set marker = CreateTextTag()
            call SetTextTagText(marker, I2S(pursuit) + "-" + I2S(markerOrder), WGL_HUNTING_PLAN_MARKER_SIZE)
            call SetTextTagPos(marker, WGL_HUNTING_BEAM_ENEMY_X[bestEnemy], WGL_HUNTING_BEAM_ENEMY_Y[bestEnemy], WGL_HUNTING_PLAN_MARKER_HEIGHT)
            call SetTextTagColor(marker, 180, 64, 255, 255)
            call SetTextTagVelocity(marker, 0.0, 0.0)
            call SetTextTagPermanent(marker, false)
            call SetTextTagLifespan(marker, WGL_HUNTING_PLAN_MARKER_LIFESPAN)
            call SetTextTagFadepoint(marker, WGL_HUNTING_PLAN_MARKER_FADEPOINT)
            call SetTextTagVisibility(marker, GetLocalPlayer() == GetOwningPlayer(caster))
            set marker = null
        endloop
        set segmentIndex = segmentIndex + 1
    endloop
endfunction

function WGL_HuntingBeamShortcutPreservesHits takes integer startNode, integer endNode, real startX, real startY, real endX, real endY returns boolean
    local integer enemyIndex = 0
    local real distanceSquared
    local real radiusSquared
    loop
        exitwhen enemyIndex >= WGL_HUNTING_BEAM_ENEMY_COUNT
        if WGL_HuntingBeamNodeHasHit(endNode, enemyIndex) and not WGL_HuntingBeamNodeHasHit(startNode, enemyIndex) then
            set distanceSquared = WGL_PointSegmentDistanceSquared(WGL_HUNTING_BEAM_ENEMY_X[enemyIndex], WGL_HUNTING_BEAM_ENEMY_Y[enemyIndex], startX, startY, endX, endY)
            set radiusSquared = WGL_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex] * WGL_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex]
            if distanceSquared > radiusSquared then
                return false
            endif
        endif
        set enemyIndex = enemyIndex + 1
    endloop
    return true
endfunction

function WGL_HuntingBeamShortcutPath takes unit caster, boolean treeBreaking returns real
    local integer count = WGL_HUNTING_PATH_COUNT
    local integer anchor = 0
    local integer candidate
    local integer outputCount = 1
    local integer index
    local real length = 0.0
    local real dx
    local real dy
    local boolean accepted
    if count <= 2 then
        return WGL_HUNTING_PATH_LENGTH
    endif
    set WGL_HUNTING_BEAM_SMOOTH_X[0] = WGL_HUNTING_PATH_X[0]
    set WGL_HUNTING_BEAM_SMOOTH_Y[0] = WGL_HUNTING_PATH_Y[0]
    set WGL_HUNTING_BEAM_SMOOTH_NODES[0] = WGL_HUNTING_BEAM_PATH_NODES[0]
    loop
        exitwhen anchor >= count - 1
        set candidate = count - 1
        set accepted = false
        loop
            exitwhen candidate <= anchor
            set WGL_HUNTING_BEAM_SHORTCUT_CHECKS = WGL_HUNTING_BEAM_SHORTCUT_CHECKS + 1
            if WGL_HuntingBeamSegmentClear(caster, WGL_HUNTING_PATH_X[anchor], WGL_HUNTING_PATH_Y[anchor], WGL_HUNTING_PATH_X[candidate], WGL_HUNTING_PATH_Y[candidate], treeBreaking) and WGL_HuntingBeamShortcutPreservesHits(WGL_HUNTING_BEAM_PATH_NODES[anchor], WGL_HUNTING_BEAM_PATH_NODES[candidate], WGL_HUNTING_PATH_X[anchor], WGL_HUNTING_PATH_Y[anchor], WGL_HUNTING_PATH_X[candidate], WGL_HUNTING_PATH_Y[candidate]) then
                set accepted = true
                exitwhen true
            endif
            set candidate = candidate - 1
        endloop
        if not accepted then
            set candidate = anchor + 1
        endif
        set WGL_HUNTING_BEAM_SMOOTH_X[outputCount] = WGL_HUNTING_PATH_X[candidate]
        set WGL_HUNTING_BEAM_SMOOTH_Y[outputCount] = WGL_HUNTING_PATH_Y[candidate]
        set WGL_HUNTING_BEAM_SMOOTH_NODES[outputCount] = WGL_HUNTING_BEAM_PATH_NODES[candidate]
        set outputCount = outputCount + 1
        set anchor = candidate
    endloop
    set index = 1
    loop
        exitwhen index >= outputCount
        set dx = WGL_HUNTING_BEAM_SMOOTH_X[index] - WGL_HUNTING_BEAM_SMOOTH_X[index - 1]
        set dy = WGL_HUNTING_BEAM_SMOOTH_Y[index] - WGL_HUNTING_BEAM_SMOOTH_Y[index - 1]
        set length = length + SquareRoot(dx * dx + dy * dy)
        set index = index + 1
    endloop
    set WGL_HUNTING_PATH_COUNT = outputCount
    set WGL_HUNTING_PATH_LENGTH = length
    set index = 0
    loop
        exitwhen index >= outputCount
        set WGL_HUNTING_PATH_X[index] = WGL_HUNTING_BEAM_SMOOTH_X[index]
        set WGL_HUNTING_PATH_Y[index] = WGL_HUNTING_BEAM_SMOOTH_Y[index]
        set WGL_HUNTING_BEAM_PATH_NODES[index] = WGL_HUNTING_BEAM_SMOOTH_NODES[index]
        set index = index + 1
    endloop
    return length
endfunction

function WGL_HuntingBeamSmoothKeepsHits takes integer lastNode, integer smoothCount returns boolean
    local integer enemyIndex = 0
    local integer segmentIndex
    local real distanceSquared
    local real radiusSquared
    local boolean found
    if smoothCount < 2 then
        return false
    endif
    loop
        exitwhen enemyIndex >= WGL_HUNTING_BEAM_ENEMY_COUNT
        if WGL_HuntingBeamNodeHasHit(lastNode, enemyIndex) then
            set found = false
            set radiusSquared = WGL_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex] * WGL_HUNTING_BEAM_ENEMY_RADIUS[enemyIndex]
            set segmentIndex = 1
            loop
                exitwhen segmentIndex >= smoothCount
                set distanceSquared = WGL_PointSegmentDistanceSquared(WGL_HUNTING_BEAM_ENEMY_X[enemyIndex], WGL_HUNTING_BEAM_ENEMY_Y[enemyIndex], WGL_HUNTING_BEAM_SMOOTH_X[segmentIndex - 1], WGL_HUNTING_BEAM_SMOOTH_Y[segmentIndex - 1], WGL_HUNTING_BEAM_SMOOTH_X[segmentIndex], WGL_HUNTING_BEAM_SMOOTH_Y[segmentIndex])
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

function WGL_HuntingBeamSmoothPath takes unit caster, boolean treeBreaking returns real
    local integer inputCount = WGL_HUNTING_PATH_COUNT
    local integer lastNode
    local integer index = 1
    local integer outputCount = 1
    local integer savedOutputCount
    local integer sampleIndex
    local integer capacity = WGL_HUNTING_PATH_MAX_POINTS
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
        return WGL_HUNTING_PATH_LENGTH
    endif
    set lastNode = WGL_HUNTING_BEAM_PATH_NODES[inputCount - 1]
    set WGL_HUNTING_BEAM_SMOOTH_X[0] = WGL_HUNTING_PATH_X[0]
    set WGL_HUNTING_BEAM_SMOOTH_Y[0] = WGL_HUNTING_PATH_Y[0]
    loop
        exitwhen index >= inputCount - 1
        set ax = WGL_HUNTING_PATH_X[index - 1]
        set ay = WGL_HUNTING_PATH_Y[index - 1]
        set bx = WGL_HUNTING_PATH_X[index]
        set by = WGL_HUNTING_PATH_Y[index]
        set cx = WGL_HUNTING_PATH_X[index + 1]
        set cy = WGL_HUNTING_PATH_Y[index + 1]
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
        if abLength <= 0.5 or bcLength <= 0.5 or turnAngle < WGL_HUNTING_BEAM_CORNER_SMOOTH_MIN_ANGLE or outputCount + WGL_HUNTING_BEAM_CORNER_SMOOTH_SAMPLES + 1 >= capacity then
            if outputCount < capacity then
                set WGL_HUNTING_BEAM_SMOOTH_X[outputCount] = bx
                set WGL_HUNTING_BEAM_SMOOTH_Y[outputCount] = by
                set outputCount = outputCount + 1
            endif
        else
            set radius = RMinBJ(WGL_HUNTING_BEAM_CORNER_SMOOTH_RADIUS, abLength * 0.35)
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
            set WGL_HUNTING_BEAM_SMOOTH_X[outputCount] = p1X
            set WGL_HUNTING_BEAM_SMOOTH_Y[outputCount] = p1Y
            set outputCount = outputCount + 1
            set lastX = p1X
            set lastY = p1Y
            set curveClear = true
            set sampleIndex = 1
            loop
                exitwhen sampleIndex > WGL_HUNTING_BEAM_CORNER_SMOOTH_SAMPLES or not curveClear
                set t = I2R(sampleIndex) / I2R(WGL_HUNTING_BEAM_CORNER_SMOOTH_SAMPLES)
                set oneMinusT = 1.0 - t
                set qx = oneMinusT * oneMinusT * p1X + 2.0 * oneMinusT * t * bx + t * t * p2X
                set qy = oneMinusT * oneMinusT * p1Y + 2.0 * oneMinusT * t * by + t * t * p2Y
                if not WGL_HuntingBeamSegmentClear(caster, lastX, lastY, qx, qy, treeBreaking) or outputCount >= capacity then
                    set curveClear = false
                else
                    set WGL_HUNTING_BEAM_SMOOTH_X[outputCount] = qx
                    set WGL_HUNTING_BEAM_SMOOTH_Y[outputCount] = qy
                    set outputCount = outputCount + 1
                    set lastX = qx
                    set lastY = qy
                endif
                set sampleIndex = sampleIndex + 1
            endloop
            if curveClear then
                set WGL_HUNTING_BEAM_SMOOTH_CORNERS = WGL_HUNTING_BEAM_SMOOTH_CORNERS + 1
            else
                set outputCount = savedOutputCount
                if outputCount < capacity then
                    set WGL_HUNTING_BEAM_SMOOTH_X[outputCount] = bx
                    set WGL_HUNTING_BEAM_SMOOTH_Y[outputCount] = by
                    set outputCount = outputCount + 1
                endif
                set WGL_HUNTING_BEAM_SMOOTH_FALLBACKS = WGL_HUNTING_BEAM_SMOOTH_FALLBACKS + 1
            endif
        endif
        set index = index + 1
    endloop
    if outputCount >= capacity then
        set outputCount = capacity - 1
    endif
    set WGL_HUNTING_BEAM_SMOOTH_X[outputCount] = WGL_HUNTING_PATH_X[inputCount - 1]
    set WGL_HUNTING_BEAM_SMOOTH_Y[outputCount] = WGL_HUNTING_PATH_Y[inputCount - 1]
    set outputCount = outputCount + 1
    if not WGL_HuntingBeamSmoothKeepsHits(lastNode, outputCount) then
        set WGL_HUNTING_BEAM_SMOOTH_FALLBACKS = WGL_HUNTING_BEAM_SMOOTH_FALLBACKS + 1
        return WGL_HUNTING_PATH_LENGTH
    endif
    set index = 1
    loop
        exitwhen index >= outputCount
        set dx = WGL_HUNTING_BEAM_SMOOTH_X[index] - WGL_HUNTING_BEAM_SMOOTH_X[index - 1]
        set dy = WGL_HUNTING_BEAM_SMOOTH_Y[index] - WGL_HUNTING_BEAM_SMOOTH_Y[index - 1]
        set length = length + SquareRoot(dx * dx + dy * dy)
        set index = index + 1
    endloop
    set WGL_HUNTING_PATH_COUNT = outputCount
    set WGL_HUNTING_PATH_LENGTH = length
    set index = 0
    loop
        exitwhen index >= outputCount
        set WGL_HUNTING_PATH_X[index] = WGL_HUNTING_BEAM_SMOOTH_X[index]
        set WGL_HUNTING_PATH_Y[index] = WGL_HUNTING_BEAM_SMOOTH_Y[index]
        set index = index + 1
    endloop
    return length
endfunction

function WGL_HuntingBeamLogWork takes nothing returns nothing
    call WGL_LogRoute("event=HUNTING_BEAM_SEARCH_WORK nodes=" + I2S(WGL_HUNTING_BEAM_NODE_COUNT) + " steps=" + I2S(WGL_HUNTING_BEAM_STEP_INDEX) + " gen=" + I2S(WGL_HUNTING_BEAM_GENERATE_CALLS) + " dirs=" + I2S(WGL_HUNTING_BEAM_DIRECTIONS_SCANNED) + " maxDirs=" + I2S(WGL_HUNTING_BEAM_MAX_DIRECTIONS_TICK) + " seg=" + I2S(WGL_HUNTING_BEAM_SEGMENT_CHECKS) + " dda=" + I2S(WGL_HUNTING_BEAM_GRID_DDA_CHECKS) + " maxDda=" + I2S(WGL_HUNTING_BEAM_MAX_TICK_DDA) + " enemy=" + I2S(WGL_HUNTING_BEAM_ENEMY_CHECKS) + " maxEnemy=" + I2S(WGL_HUNTING_BEAM_MAX_TICK_ENEMY) + " hops=" + I2S(WGL_HUNTING_BEAM_PARENT_HOPS))
    call WGL_LogRoute("event=HUNTING_BEAM_FINISH_WORK dedup=" + I2S(WGL_HUNTING_BEAM_DEDUP_CHECKS) + " heap=" + I2S(WGL_HUNTING_BEAM_HEAP_COMPARISONS) + " maxHeap=" + I2S(WGL_HUNTING_BEAM_MAX_TICK_HEAP) + " commit=" + I2S(WGL_HUNTING_BEAM_COMMIT_NODES) + " writes=" + I2S(WGL_HUNTING_BEAM_NEW_HIT_WRITES) + " marker=" + I2S(WGL_HUNTING_BEAM_MARKER_TESTS) + " shortcut=" + I2S(WGL_HUNTING_BEAM_SHORTCUT_CHECKS) + " corner=" + I2S(WGL_HUNTING_BEAM_SMOOTH_CORNERS) + " cornerFb=" + I2S(WGL_HUNTING_BEAM_SMOOTH_FALLBACKS))
endfunction

function WGL_HuntingBeamFinalize takes timer t, integer timerId, unit caster returns boolean
    local integer node = WGL_HUNTING_BEAM_BEST_NODE
    local integer completed = LoadInteger(WGL_CHARGE_HT, timerId, 71)
    local group segmentHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 78)
    local integer pathCount
    local integer rawPathCount
    local integer index
    local real rawLength = WGL_HUNTING_BEAM_BEST_LENGTH
    local real smoothedLength
    local real firstAngle
    local real finalizeStartedAt
    local real searchElapsed
    local real finalizeElapsed
    if WGL_COOLDOWN_CLOCK != null then
        set finalizeStartedAt = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
        set searchElapsed = finalizeStartedAt - LoadReal(WGL_CHARGE_HT, timerId, 145)
    else
        set finalizeStartedAt = 0.0
        set searchElapsed = 0.0
    endif
    if node < 0 or WGL_HUNTING_BEAM_BEST_HITS <= 0 then
        call WGL_HuntingBeamEndTickCounters()
        call WGL_LogRoute("event=HUNTING_SKIP reason=NO_BEAM_HIT radius=" + R2S(LoadReal(WGL_CHARGE_HT, timerId, 142)) + " budget=" + R2S(LoadReal(WGL_CHARGE_HT, timerId, 143)) + " enemies=" + I2S(WGL_HUNTING_BEAM_ENEMY_COUNT) + " excluded=" + I2S(WGL_HUNTING_BEAM_EXCLUDED_ENEMIES) + " nodes=" + I2S(WGL_HUNTING_BEAM_NODE_COUNT) + " steps=" + I2S(WGL_HUNTING_BEAM_STEP_INDEX) + " plan=" + R2S(searchElapsed))
        call WGL_HuntingBeamLogWork()
        call WGL_HuntingBeamRelease(timerId)
        return false
    endif
    set pathCount = WGL_HUNTING_BEAM_NODE_DEPTH[node] + 1
    loop
        exitwhen node < 0
        set index = WGL_HUNTING_BEAM_NODE_DEPTH[node]
        set WGL_HUNTING_PATH_X[index] = WGL_HUNTING_BEAM_NODE_X[node]
        set WGL_HUNTING_PATH_Y[index] = WGL_HUNTING_BEAM_NODE_Y[node]
        set WGL_HUNTING_BEAM_PATH_NODES[index] = node
        set node = WGL_HUNTING_BEAM_NODE_PARENT[node]
    endloop
    call WGL_HuntingBeamShowPlanMarkers(caster, completed + 1, pathCount)
    set rawPathCount = pathCount
    set WGL_HUNTING_PATH_COUNT = pathCount
    set WGL_HUNTING_PATH_LENGTH = rawLength
    set smoothedLength = WGL_HuntingBeamShortcutPath(caster, WGL_AgilityNode(caster, 'T616'))
    set smoothedLength = WGL_HuntingBeamSmoothPath(caster, WGL_AgilityNode(caster, 'T616'))
    set pathCount = WGL_HUNTING_PATH_COUNT
    set WGL_HUNTING_PATH_NEEDS_PIVOT = false
    set WGL_HUNTING_PATH_PIVOT_ANGLE = 0.0
    if segmentHits == null then
        set segmentHits = CreateGroup()
        call SaveGroupHandle(WGL_CHARGE_HT, timerId, 78, segmentHits)
    else
        call GroupClear(segmentHits)
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, WGL_HUNTING_PLANNED_HIT_COUNT_KEY, WGL_HUNTING_BEAM_BEST_HITS)
    call SaveReal(WGL_CHARGE_HT, timerId, WGL_HUNTING_COLLISION_SWEEP_X_KEY, WGL_HUNTING_PATH_X[0])
    call SaveReal(WGL_CHARGE_HT, timerId, WGL_HUNTING_COLLISION_SWEEP_Y_KEY, WGL_HUNTING_PATH_Y[0])
    call WGL_HuntingInstallPath(timerId)
    call SaveInteger(WGL_CHARGE_HT, timerId, 144, 0)
    call WGL_ShowChargeMoveEffect(caster, timerId)
    set firstAngle = Atan2(WGL_HUNTING_PATH_Y[1] - WGL_HUNTING_PATH_Y[0], WGL_HUNTING_PATH_X[1] - WGL_HUNTING_PATH_X[0])
    call BlzSetUnitFacingEx(caster, firstAngle * bj_RADTODEG)
    call SaveReal(WGL_CHARGE_HT, timerId, 26, firstAngle)
    call WGL_PlayChargeCastAnimation(caster)
    call WGL_HuntingShowSegmentMarker(timerId, caster, completed + 1, WGL_HuntingRequiredPursuits(caster))
    if WGL_COOLDOWN_CLOCK != null then
        set finalizeElapsed = TimerGetElapsed(WGL_COOLDOWN_CLOCK) - finalizeStartedAt
    else
        set finalizeElapsed = 0.0
    endif
    call WGL_HuntingBeamEndTickCounters()
    call WGL_LogRoute("event=HUNTING_BEAM_READY pursuit=" + I2S(completed + 1) + " hits=" + I2S(WGL_HUNTING_BEAM_BEST_HITS) + " length=" + R2S(smoothedLength) + " rawLength=" + R2S(rawLength) + " points=" + I2S(pathCount) + " rawPoints=" + I2S(rawPathCount) + " turns=" + R2S(WGL_HUNTING_BEAM_BEST_TURN) + " acute=" + I2S(WGL_HUNTING_BEAM_BEST_ACUTE) + " nodes=" + I2S(WGL_HUNTING_BEAM_NODE_COUNT) + " steps=" + I2S(WGL_HUNTING_BEAM_STEP_INDEX) + " plan=" + R2S(searchElapsed) + " finalize=" + R2S(finalizeElapsed))
    call WGL_HuntingBeamLogWork()
    call WGL_HuntingBeamRelease(timerId)
    set segmentHits = null
    return true
endfunction

function WGL_HuntingBeamBegin takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local real centerX
    local real centerY
    local real radius
    if caster == null or GetUnitTypeId(caster) == 0 or LoadInteger(WGL_CHARGE_HT, timerId, 51) != 1 then
        set caster = null
        return false
    endif
    set centerX = GetUnitX(caster)
    set centerY = GetUnitY(caster)
    set radius = WGL_HuntingRangeForUnit(caster)
    call WGL_RestoreChargeStandAnimation(caster)
    call SaveInteger(WGL_CHARGE_HT, timerId, 150, 1)
    call SaveInteger(WGL_CHARGE_HT, timerId, 144, 1)
    call SaveReal(WGL_CHARGE_HT, timerId, 140, centerX)
    call SaveReal(WGL_CHARGE_HT, timerId, 141, centerY)
    call SaveReal(WGL_CHARGE_HT, timerId, 142, radius)
    call SaveReal(WGL_CHARGE_HT, timerId, 143, WGL_HUNTING_BEAM_PATH_BUDGET)
    call SaveReal(WGL_CHARGE_HT, timerId, 149, GetUnitFacing(caster) * bj_DEGTORAD)
    call SaveInteger(WGL_CHARGE_HT, timerId, 61, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 62, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 63, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 64, 0)
    call WGL_LogRoute("event=HUNTING_BEAM_BEGIN pursuit=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1) + " center=" + R2S(centerX) + "," + R2S(centerY) + " radius=" + R2S(radius) + " budget=" + R2S(WGL_HUNTING_BEAM_PATH_BUDGET))
    set caster = null
    return true
endfunction

function WGL_HuntingBeamCompleteSegment takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group segmentHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 78)
    local group huntingUniqueHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, WGL_HUNTING_HIT_SET_KEY)
    local integer completed = LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1
    local integer actualHits = 0
    local integer plannedHits = LoadInteger(WGL_CHARGE_HT, timerId, WGL_HUNTING_PLANNED_HIT_COUNT_KEY)
    call WGL_RemoveChargeMoveEffect(timerId)
    if segmentHits != null then
        set actualHits = CountUnitsInGroup(segmentHits)
    endif
    if segmentHits != null then
        call GroupClear(segmentHits)
    endif
    if huntingUniqueHits != null then
        call GroupClear(huntingUniqueHits)
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 61, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 62, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 63, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 64, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 71, completed)
    call WGL_LogRoute("event=HUNTING_BEAM_COMPLETE pursuit=" + I2S(completed) + " hits=" + I2S(actualHits) + " planned=" + I2S(plannedHits))
    if caster == null or GetUnitTypeId(caster) == 0 or completed >= WGL_HuntingRequiredPursuits(caster) then
        set caster = null
        set segmentHits = null
        set huntingUniqueHits = null
        return false
    endif
    set caster = null
    set segmentHits = null
    set huntingUniqueHits = null
    return WGL_HuntingBeamBegin(t)
endfunction

function WGL_HuntingBeamExecuteTick takes timer t, integer timerId, unit caster returns nothing
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local group segmentHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 78)
    local real damage = LoadReal(WGL_CHARGE_HT, timerId, 6)
    local real damageRadius = LoadReal(WGL_CHARGE_HT, timerId, 49)
    local real centerX = LoadReal(WGL_CHARGE_HT, timerId, 140)
    local real centerY = LoadReal(WGL_CHARGE_HT, timerId, 141)
    local real radius = LoadReal(WGL_CHARGE_HT, timerId, 142)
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
    local integer pathCount = LoadInteger(WGL_CHARGE_HT, timerId, 62)
    local integer pathIndex = LoadInteger(WGL_CHARGE_HT, timerId, 63)
    local integer tick = LoadInteger(WGL_CHARGE_HT, timerId, 64) + 1
    local boolean treeBreaking = WGL_AgilityNode(caster, 'T616')
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 or IsUnitType(caster, UNIT_TYPE_STUNNED) or IsUnitPaused(caster) then
        call WGL_FinishCharge(t)
        set hitGroup = null
        set segmentHits = null
        return
    endif
    if pathCount < 2 or segmentHits == null then
        call WGL_FinishCharge(t)
        set hitGroup = null
        set segmentHits = null
        return
    endif
    call WGL_HuntingUpdateSegmentMarkers(timerId, caster)
    set previousX = GetUnitX(caster)
    set previousY = GetUnitY(caster)
    loop
        exitwhen pathIndex >= pathCount
        set targetX = LoadReal(WGL_CHARGE_HT, timerId, 3000 + pathIndex)
        set targetY = LoadReal(WGL_CHARGE_HT, timerId, 4000 + pathIndex)
        set distanceToTarget = SquareRoot((targetX - previousX) * (targetX - previousX) + (targetY - previousY) * (targetY - previousY))
        exitwhen distanceToTarget > 0.5
        set pathIndex = pathIndex + 1
    endloop
    if pathIndex >= pathCount then
        if not WGL_HuntingBeamCompleteSegment(t) then
            call WGL_FinishCharge(t)
        endif
        set hitGroup = null
        set segmentHits = null
        return
    endif
    set targetX = LoadReal(WGL_CHARGE_HT, timerId, 3000 + pathIndex)
    set targetY = LoadReal(WGL_CHARGE_HT, timerId, 4000 + pathIndex)
    set moveStep = RMinBJ(WGL_HUNTING_STEP, distanceToTarget)
    set movementAngle = Atan2(targetY - previousY, targetX - previousX)
    set nextX = previousX + Cos(movementAngle) * moveStep
    set nextY = previousY + Sin(movementAngle) * moveStep
    set dx = nextX - centerX
    set dy = nextY - centerY
    if dx * dx + dy * dy > radius * radius + 4.0 then
        call WGL_LogRoute("event=HUNTING_BEAM_STOP reason=CIRCLE_EDGE pursuit=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1) + " x=" + R2S(previousX) + "," + R2S(previousY) + " next=" + R2S(nextX) + "," + R2S(nextY) + " center=" + R2S(centerX) + "," + R2S(centerY))
        call WGL_HuntingBeamScanPendingCollisions(timerId, caster, previousX, previousY, damage, damageRadius, hitGroup, segmentHits)
        if not WGL_HuntingBeamCompleteSegment(t) then
            call WGL_FinishCharge(t)
        endif
        set hitGroup = null
        set segmentHits = null
        return
    endif
    if treeBreaking then
        call WGL_BreakTreesOnPath(previousX, previousY, nextX, nextY)
    endif
    if not WGL_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
        call WGL_HuntingBeamScanPendingCollisions(timerId, caster, previousX, previousY, damage, damageRadius, hitGroup, segmentHits)
        if pathIndex <= 1 then
            set rootX = LoadReal(WGL_CHARGE_HT, timerId, 3000)
            set rootY = LoadReal(WGL_CHARGE_HT, timerId, 4000)
            if WGL_HuntingPointClear(rootX, rootY, treeBreaking) then
                call SetUnitX(caster, rootX)
                call SetUnitY(caster, rootY)
                call SaveReal(WGL_CHARGE_HT, timerId, WGL_HUNTING_COLLISION_SWEEP_X_KEY, rootX)
                call SaveReal(WGL_CHARGE_HT, timerId, WGL_HUNTING_COLLISION_SWEEP_Y_KEY, rootY)
                call SaveInteger(WGL_CHARGE_HT, timerId, 63, 1)
                call WGL_LogRoute("event=HUNTING_BEAM_RESYNC reason=ROOT_START pursuit=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1) + " current=" + R2S(previousX) + "," + R2S(previousY) + " root=" + R2S(rootX) + "," + R2S(rootY))
                set hitGroup = null
                set segmentHits = null
                return
            endif
        endif
        call WGL_LogRoute("event=HUNTING_BEAM_STOP reason=PATH_BLOCKED pursuit=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1) + " pathIndex=" + I2S(pathIndex) + "/" + I2S(pathCount) + " current=" + R2S(previousX) + "," + R2S(previousY) + " next=" + R2S(nextX) + "," + R2S(nextY))
        if not WGL_HuntingBeamCompleteSegment(t) then
            call WGL_FinishCharge(t)
        endif
        set hitGroup = null
        set segmentHits = null
        return
    endif
    call SetUnitX(caster, nextX)
    call SetUnitY(caster, nextY)
    call WGL_HuntingUpdateFacing(caster, movementAngle)
    call SaveReal(WGL_CHARGE_HT, timerId, 26, movementAngle)
    if ModuloInteger(tick - 1, WGL_HUNTING_EFFECT_TICK_INTERVAL) == 0 then
        call WGL_CreateAfterimage(caster, nextX, nextY)
    endif
    if distanceToTarget <= moveStep + 0.001 then
        set pathIndex = pathIndex + 1
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 63, pathIndex)
    call SaveInteger(WGL_CHARGE_HT, timerId, 64, tick)
    if ModuloInteger(tick - 1, WGL_HUNTING_EFFECT_TICK_INTERVAL) == 0 or pathIndex >= pathCount then
        call WGL_HuntingBeamScanPendingCollisions(timerId, caster, nextX, nextY, damage, damageRadius, hitGroup, segmentHits)
    endif
    if pathIndex >= pathCount then
        if not WGL_HuntingBeamCompleteSegment(t) then
            call WGL_FinishCharge(t)
        endif
    endif
    set hitGroup = null
    set segmentHits = null
endfunction

function WGL_HuntingBeamPlanTick takes timer t, integer timerId, unit caster returns nothing
    local real startedAt
    call WGL_HuntingBeamBeginTickCounters()
    if WGL_HUNTING_BEAM_OWNER != timerId then
        if WGL_HUNTING_BEAM_OWNER != 0 then
            call WGL_HuntingBeamEndTickCounters()
            return
        endif
        call WGL_HuntingBeamPrepare(timerId, caster)
        call WGL_HuntingBeamEndTickCounters()
        return
    endif
    if WGL_HUNTING_BEAM_PREPARE_STAGE < 8 then
        call WGL_HuntingBeamPrepareTick(timerId, caster)
        call WGL_HuntingBeamEndTickCounters()
        return
    endif
    if WGL_HUNTING_BEAM_FINALIZE_PENDING then
        set WGL_HUNTING_BEAM_FINALIZE_PENDING = false
        if not WGL_HuntingBeamFinalize(t, timerId, caster) then
            call WGL_FinishCharge(t)
        endif
        call WGL_HuntingBeamEndTickCounters()
        return
    endif
    if WGL_COOLDOWN_CLOCK != null then
        set startedAt = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    else
        set startedAt = 0.0
    endif
    if WGL_HUNTING_BEAM_COUNT <= 0 or WGL_HUNTING_BEAM_ENEMY_COUNT <= 0 or WGL_HUNTING_BEAM_STEP_INDEX >= WGL_HUNTING_BEAM_MAX_STEPS or startedAt - LoadReal(WGL_CHARGE_HT, timerId, 145) >= WGL_HUNTING_BEAM_MAX_PLAN_SECONDS then
        set WGL_HUNTING_BEAM_FINALIZE_PENDING = true
        call WGL_HuntingBeamEndTickCounters()
        return
    endif
    if WGL_HuntingBeamGenerateChildren(timerId, caster, WGL_AgilityNode(caster, 'T616')) then
        set WGL_HUNTING_BEAM_STEP_INDEX = WGL_HUNTING_BEAM_STEP_INDEX + 1
        if WGL_HUNTING_BEAM_COUNT <= 0 or WGL_HUNTING_BEAM_STEP_INDEX >= WGL_HUNTING_BEAM_MAX_STEPS or (WGL_HUNTING_BEAM_ENEMY_COUNT > 0 and WGL_HUNTING_BEAM_BEST_HITS >= WGL_HUNTING_BEAM_ENEMY_COUNT) then
            set WGL_HUNTING_BEAM_FINALIZE_PENDING = true
        endif
    endif
    call WGL_HuntingBeamEndTickCounters()
endfunction

function WGL_HuntingBeamTick takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    if LoadInteger(WGL_CHARGE_HT, timerId, 150) == 0 then
        set caster = null
        return
    endif
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        call WGL_FinishCharge(t)
        set caster = null
        return
    endif
    if IsUnitType(caster, UNIT_TYPE_STUNNED) or IsUnitPaused(caster) then
        call WGL_FinishCharge(t)
        set caster = null
        return
    endif
    if LoadInteger(WGL_CHARGE_HT, timerId, 144) != 0 then
        call WGL_HuntingBeamPlanTick(t, timerId, caster)
    else
        call WGL_HuntingBeamExecuteTick(t, timerId, caster)
    endif
    set caster = null
endfunction

function WGL_HuntingPivotTick takes integer timerId, unit caster returns nothing
    local integer total = LoadInteger(WGL_CHARGE_HT, timerId, 94)
    local integer tick = LoadInteger(WGL_CHARGE_HT, timerId, 93) + 1
    local real startAngle = LoadReal(WGL_CHARGE_HT, timerId, 91)
    local real targetAngle = LoadReal(WGL_CHARGE_HT, timerId, 92)
    local real delta
    local real facingAngle
    if total < 1 then
        call SaveInteger(WGL_CHARGE_HT, timerId, 90, 0)
        return
    endif
    set delta = WGL_HuntingAngleDelta(startAngle, targetAngle)
    set facingAngle = startAngle + delta * I2R(tick) / I2R(total)
    call BlzSetUnitFacingEx(caster, facingAngle * bj_RADTODEG)
    call SaveReal(WGL_CHARGE_HT, timerId, 26, facingAngle)
    call SaveInteger(WGL_CHARGE_HT, timerId, 93, tick)
    if tick >= total then
        call SaveInteger(WGL_CHARGE_HT, timerId, 90, 0)
    endif
endfunction

function WGL_HuntingTryStartSideStep takes integer timerId, unit caster returns boolean
    local real currentAngle = LoadReal(WGL_CHARGE_HT, timerId, 26)
    local real pivotAngle = LoadReal(WGL_CHARGE_HT, timerId, 92)
    local real turnDelta = WGL_HuntingAngleDelta(currentAngle, pivotAngle)
    local real distance
    local real sideAngle
    local real nextX
    local real nextY
    local integer preferredSide
    local integer side
    local integer distanceIndex = 0
    local integer sideIndex
    local boolean treeBreaking = WGL_AgilityNode(caster, 'T616')
    if LoadInteger(WGL_CHARGE_HT, timerId, 113) != 0 then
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
            set distance = WGL_HUNTING_SIDESTEP_DISTANCE
        else
            set distance = WGL_HUNTING_SIDESTEP_LONG_DISTANCE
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
            if WGL_HuntingSegmentClear(GetUnitX(caster), GetUnitY(caster), nextX, nextY, treeBreaking) then
                call SaveInteger(WGL_CHARGE_HT, timerId, 105, 1)
                call SaveInteger(WGL_CHARGE_HT, timerId, 106, 0)
                call SaveInteger(WGL_CHARGE_HT, timerId, 107, WGL_HUNTING_SIDESTEP_TICKS)
                call SaveReal(WGL_CHARGE_HT, timerId, 108, currentAngle)
                call SaveReal(WGL_CHARGE_HT, timerId, 109, sideAngle)
                call SaveReal(WGL_CHARGE_HT, timerId, 110, Cos(sideAngle) * distance / I2R(WGL_HUNTING_SIDESTEP_TICKS))
                call SaveReal(WGL_CHARGE_HT, timerId, 111, Sin(sideAngle) * distance / I2R(WGL_HUNTING_SIDESTEP_TICKS))
                call WGL_LogRoute("event=HUNTING_SIDESTEP_START angle=" + R2S(currentAngle) + " side=" + R2S(sideAngle) + " distance=" + R2S(distance) + " ticks=" + I2S(WGL_HUNTING_SIDESTEP_TICKS))
                return true
            endif
            set sideIndex = sideIndex + 1
        endloop
        set distanceIndex = distanceIndex + 1
    endloop
    return false
endfunction

function WGL_HuntingSideStepTick takes timer t, integer timerId, unit caster returns integer
    local integer total = LoadInteger(WGL_CHARGE_HT, timerId, 107)
    local integer tick = LoadInteger(WGL_CHARGE_HT, timerId, 106) + 1
    local real previousX = GetUnitX(caster)
    local real previousY = GetUnitY(caster)
    local real nextX
    local real nextY
    local real startAngle = LoadReal(WGL_CHARGE_HT, timerId, 108)
    local real sideAngle = LoadReal(WGL_CHARGE_HT, timerId, 109)
    local real facingAngle
    local boolean treeBreaking = WGL_AgilityNode(caster, 'T616')
    if total < 1 then
        call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 105)
        return -1
    endif
    set nextX = previousX + LoadReal(WGL_CHARGE_HT, timerId, 110)
    set nextY = previousY + LoadReal(WGL_CHARGE_HT, timerId, 111)
    if treeBreaking then
        call WGL_BreakTreesOnPath(previousX, previousY, nextX, nextY)
    endif
    if not WGL_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
        call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 105)
        call WGL_LogRoute("event=HUNTING_SIDESTEP_SKIP reason=BLOCKED x=" + R2S(nextX) + " y=" + R2S(nextY))
        return -1
    endif
    set facingAngle = startAngle + WGL_HuntingAngleDelta(startAngle, sideAngle) * I2R(tick) / I2R(total)
    call SetUnitX(caster, nextX)
    call SetUnitY(caster, nextY)
    call BlzSetUnitFacingEx(caster, facingAngle * bj_RADTODEG)
    call SaveReal(WGL_CHARGE_HT, timerId, 26, facingAngle)
    call SaveInteger(WGL_CHARGE_HT, timerId, 106, tick)
    if tick < total then
        return 0
    endif
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 105)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 90)
    call SaveReal(WGL_CHARGE_HT, timerId, 26, sideAngle)
    call SaveInteger(WGL_CHARGE_HT, timerId, 113, 1)
    call WGL_LogRoute("event=HUNTING_SIDESTEP_DONE angle=" + R2S(sideAngle) + " x=" + R2S(nextX) + " y=" + R2S(nextY))
    call WGL_HuntingPlanNext(t)
    return 1
endfunction

function WGL_HuntingTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local group segmentHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, 78)
    local unit currentTarget = LoadUnitHandle(WGL_CHARGE_HT, timerId, 76)
    local real damage = LoadReal(WGL_CHARGE_HT, timerId, 6)
    local real damageRadius = LoadReal(WGL_CHARGE_HT, timerId, 49)
    local real previousX
    local real previousY
    local real nextX
    local real nextY
    local real targetX
    local real targetY
    local real distanceToTarget
    local real moveStep
    local real movementAngle
    local integer pathCount = LoadInteger(WGL_CHARGE_HT, timerId, 62)
    local integer pathIndex = LoadInteger(WGL_CHARGE_HT, timerId, 63)
    local integer tick = LoadInteger(WGL_CHARGE_HT, timerId, 64) + 1
    local boolean hitTarget
    local boolean contactReleased = LoadInteger(WGL_CHARGE_HT, timerId, 79) != 0
    local boolean targetContacted = LoadInteger(WGL_CHARGE_HT, timerId, 80) != 0
    local boolean treeBreaking = WGL_AgilityNode(caster, 'T616')
    local boolean preplanning
    local integer sideStepResult
    local boolean beamPlanner = LoadInteger(WGL_CHARGE_HT, timerId, 150) != 0
    if beamPlanner then
        call WGL_HuntingBeamTick(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if IsUnitType(caster, UNIT_TYPE_STUNNED) or IsUnitPaused(caster) then
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if LoadInteger(WGL_CHARGE_HT, timerId, 100) != 0 then
        set preplanning = LoadInteger(WGL_CHARGE_HT, timerId, 123) != 0
        call WGL_HuntingPlanTick(t)
        if not preplanning then
            set caster = null
            set hitGroup = null
            set segmentHits = null
            set currentTarget = null
            set t = null
            return
        endif
    endif
    call WGL_HuntingUpdateSegmentMarkers(timerId, caster)
    if not targetContacted and not WGL_IsHuntingTarget(caster, currentTarget) then
        call WGL_LogRoute("event=HUNTING_STOP reason=TARGET_LOST")
        call WGL_HuntingDiscardPrepared(timerId)
        if not WGL_HuntingCompleteSegment(t) then
            call WGL_FinishCharge(t)
        endif
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if pathCount < 2 then
        call WGL_LogRoute("event=HUNTING_STOP reason=NO_PATH")
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    if LoadInteger(WGL_CHARGE_HT, timerId, 105) != 0 then
        set sideStepResult = WGL_HuntingSideStepTick(t, timerId, caster)
        if sideStepResult >= 0 then
            set caster = null
            set hitGroup = null
            set segmentHits = null
            set currentTarget = null
            set t = null
            return
        endif
    endif
    if LoadInteger(WGL_CHARGE_HT, timerId, 90) != 0 then
        if WGL_HuntingTryStartSideStep(timerId, caster) then
            set sideStepResult = WGL_HuntingSideStepTick(t, timerId, caster)
            if sideStepResult >= 0 then
                set caster = null
                set hitGroup = null
                set segmentHits = null
                set currentTarget = null
                set t = null
                return
            endif
        endif
        call WGL_HuntingPivotTick(timerId, caster)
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
        set targetX = LoadReal(WGL_CHARGE_HT, timerId, 3000 + pathIndex)
        set targetY = LoadReal(WGL_CHARGE_HT, timerId, 4000 + pathIndex)
        set distanceToTarget = SquareRoot((targetX - previousX) * (targetX - previousX) + (targetY - previousY) * (targetY - previousY))
        exitwhen distanceToTarget > 0.5
        set pathIndex = pathIndex + 1
    endloop
    if pathIndex >= pathCount then
        if not WGL_HuntingCompleteSegment(t) then
            call WGL_FinishCharge(t)
        endif
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    set targetX = LoadReal(WGL_CHARGE_HT, timerId, 3000 + pathIndex)
    set targetY = LoadReal(WGL_CHARGE_HT, timerId, 4000 + pathIndex)
    set moveStep = RMinBJ(WGL_HUNTING_STEP, distanceToTarget)
    set nextX = targetX
    set nextY = targetY
    if distanceToTarget > moveStep + 0.001 then
        set movementAngle = Atan2(targetY - previousY, targetX - previousX)
        set nextX = previousX + moveStep * Cos(movementAngle)
        set nextY = previousY + moveStep * Sin(movementAngle)
    endif
    set movementAngle = Atan2(nextY - previousY, nextX - previousX)
    if treeBreaking then
        call WGL_BreakTreesOnPath(previousX, previousY, nextX, nextY)
    endif
    if not WGL_HuntingSegmentClear(previousX, previousY, nextX, nextY, treeBreaking) then
        call WGL_LogRoute("event=HUNTING_STOP reason=PATH_BLOCKED x=" + R2S(previousX) + " y=" + R2S(previousY))
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set segmentHits = null
        set currentTarget = null
        set t = null
        return
    endif
    call SetUnitX(caster, nextX)
    call SetUnitY(caster, nextY)
    call BlzSetUnitFacingEx(caster, movementAngle * bj_RADTODEG)
    call SaveReal(WGL_CHARGE_HT, timerId, 26, movementAngle)
    if not contactReleased and not WGL_HuntingTargetWithinReleaseDistance(caster, currentTarget, damageRadius, nextX, nextY) then
        set contactReleased = true
        call SaveInteger(WGL_CHARGE_HT, timerId, 79, 1)
        call WGL_LogRoute("event=HUNTING_RELEASE pursuit=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1) + " x=" + R2S(nextX) + " y=" + R2S(nextY))
    endif
    if ModuloInteger(tick - 1, WGL_HUNTING_EFFECT_TICK_INTERVAL) == 0 then
        call WGL_CreateAfterimage(caster, nextX, nextY)
    endif
    if distanceToTarget <= moveStep + 0.001 then
        set pathIndex = pathIndex + 1
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 63, pathIndex)
    call SaveInteger(WGL_CHARGE_HT, timerId, 64, tick)
    set hitTarget = WGL_HuntingPursuitCollisions(timerId, caster, previousX, previousY, nextX, nextY, damage, damageRadius, hitGroup, segmentHits, currentTarget, contactReleased)
    if hitTarget and not targetContacted then
        set targetContacted = true
        call SaveInteger(WGL_CHARGE_HT, timerId, 80, 1)
        call WGL_LogRoute("event=HUNTING_HIT pursuit=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 71) + 1) + " pathIndex=" + I2S(pathIndex) + "/" + I2S(pathCount))
    endif
    call WGL_HuntingSchedulePreplan(t)
    if pathIndex >= pathCount then
        if not WGL_HuntingCompleteSegment(t) then
            call WGL_FinishCharge(t)
        endif
    endif
    set caster = null
    set hitGroup = null
    set segmentHits = null
    set currentTarget = null
    set t = null
endfunction

function WGL_BeginHuntingPursuit takes timer t returns boolean
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group huntingUniqueHits
    if caster == null or LoadInteger(WGL_CHARGE_HT, timerId, 51) != 1 then
        set caster = null
        return false
    endif
    call WGL_RemoveChargeMoveEffect(timerId)
    call SaveInteger(WGL_CHARGE_HT, timerId, 60, 1)
    call SaveInteger(WGL_CHARGE_HT, timerId, 71, 0)
    call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 76)
    call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 77)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 79)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 80)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 81)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 105)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 113)
    call RemoveSavedInteger(WGL_CHARGE_HT, timerId, 114)
    call SaveGroupHandle(WGL_CHARGE_HT, timerId, 75, CreateGroup())
    set huntingUniqueHits = LoadGroupHandle(WGL_CHARGE_HT, timerId, WGL_HUNTING_HIT_SET_KEY)
    if huntingUniqueHits == null then
        set huntingUniqueHits = CreateGroup()
        call SaveGroupHandle(WGL_CHARGE_HT, timerId, WGL_HUNTING_HIT_SET_KEY, huntingUniqueHits)
    else
        call GroupClear(huntingUniqueHits)
    endif
    call WGL_CancelChargeRuntimeWatchdog(timerId)
    if not WGL_HuntingBeamBegin(t) then
        set caster = null
        set huntingUniqueHits = null
        return false
    endif
    call TimerStart(t, WGL_HUNTING_INTERVAL, true, function WGL_HuntingTick)
    set caster = null
    set huntingUniqueHits = null
    return true
endfunction

function WGL_FinishKnockback takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    call FlushChildHashtable(WGL_CHARGE_HT, timerId)
    call DestroyTimer(t)
endfunction

function WGL_RestoreKnockbackPose takes unit victim returns nothing
    if victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    call SetUnitTimeScale(victim, 1.0)
    call ResetUnitAnimation(victim)
endfunction

function WGL_PathingSafeLength takes real startX, real startY, real angle, real maxDistance returns real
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
    if WGL_PathingSegmentClear(startX, startY, startX + directionX * maxDistance, startY + directionY * maxDistance) then
        return maxDistance
    endif
    set high = maxDistance
    loop
        exitwhen index >= 7
        set middle = (low + high) * 0.5
        if WGL_PathingSegmentClear(startX, startY, startX + directionX * middle, startY + directionY * middle) then
            set low = middle
        else
            set high = middle
        endif
        set index = index + 1
    endloop
    return low
endfunction

function WGL_KnockbackWorldReason takes real startX, real startY, real angle, real safeDistance returns string
    local real probeDistance = safeDistance + I2R(WGL_PATH_CELL_SIZE)
    local real probeX = startX + Cos(angle) * probeDistance
    local real probeY = startY + Sin(angle) * probeDistance
    if not WGL_TerrainPointClear(probeX, probeY) then
        return "TERRAIN"
    endif
    if WGL_BuildingPointBlocked(probeX, probeY) then
        return "BUILDING"
    endif
    return "TERRAIN"
endfunction

function WGL_KnockbackTreeAlive takes destructable tree returns boolean
    if tree == null or GetDestructableTypeId(tree) == 0 then
        return false
    endif
    return GetDestructableLife(tree) > 0.405
endfunction

function WGL_BreakKnockbackTree takes destructable tree returns boolean
    if not WGL_KnockbackTreeAlive(tree) then
        return false
    endif
    call KillDestructable(tree)
    return true
endfunction

function WGL_ApplyKnockbackImpact takes integer chargeTimerId, unit caster, unit victim, real damage, string reason, destructable hitTree returns nothing
    local boolean treeBroken = false
    if victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        return
    endif
    if reason == "TREE" then
        set treeBroken = WGL_BreakKnockbackTree(hitTree)
    endif
    call WGL_LogDamage("event=KNOCKBACK_STOP target=" + I2S(GetUnitTypeId(victim)) + " handle=" + I2S(GetHandleId(victim)) + " reason=" + reason + " x=" + R2S(GetUnitX(victim)) + " y=" + R2S(GetUnitY(victim)) + " configured=" + R2S(damage) + " treeBroken=" + WGL_DebugBool(treeBroken))
    if caster != null and GetUnitTypeId(caster) != 0 then
        call WGL_DealChargeDamage("KNOCKBACK", chargeTimerId, caster, victim, damage)
        call WGL_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
    endif
endfunction

function WGL_KnockbackTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit victim = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 1)
    local integer tick = LoadInteger(WGL_CHARGE_HT, timerId, 2) + 1
    local integer chargeTimerId = LoadInteger(WGL_CHARGE_HT, timerId, 3)
    local real startX = LoadReal(WGL_CHARGE_HT, timerId, 4)
    local real startY = LoadReal(WGL_CHARGE_HT, timerId, 5)
    local real angle = LoadReal(WGL_CHARGE_HT, timerId, 6)
    local real impactDamage = LoadReal(WGL_CHARGE_HT, timerId, 7)
    local real knockbackDistance = LoadReal(WGL_CHARGE_HT, timerId, 8)
    local destructable hitTree = LoadDestructableHandle(WGL_CHARGE_HT, timerId, 10)
    local string reason = LoadStr(WGL_CHARGE_HT, timerId, 11)
    local real progress
    local real remaining
    local real distance
    local real currentX
    local real currentY
    local real nextX
    local real nextY
    if victim == null or GetUnitTypeId(victim) == 0 or GetWidgetLife(victim) <= 0.405 then
        call WGL_FinishKnockback(t)
        set victim = null
        set caster = null
        set hitTree = null
        set t = null
        return
    endif
    set progress = I2R(tick) / I2R(WGL_KNOCKBACK_TICKS)
    if progress > 1.0 then
        set progress = 1.0
    endif
    set remaining = 1.0 - progress
    set distance = knockbackDistance * (1.0 - remaining * remaining)
    set currentX = GetUnitX(victim)
    set currentY = GetUnitY(victim)
    set nextX = startX + distance * Cos(angle)
    set nextY = startY + distance * Sin(angle)
    if not WGL_PathingSegmentClear(currentX, currentY, nextX, nextY) then
        call WGL_RestoreKnockbackPose(victim)
        call WGL_ApplyKnockbackImpact(chargeTimerId, caster, victim, impactDamage, "TERRAIN", null)
        call WGL_FinishKnockback(t)
        set victim = null
        set caster = null
        set hitTree = null
        set t = null
        return
    endif
    call SetUnitX(victim, nextX)
    call SetUnitY(victim, nextY)
    if tick >= WGL_KNOCKBACK_TICKS then
        call WGL_RestoreKnockbackPose(victim)
        if reason == "TREE" and not WGL_KnockbackTreeAlive(hitTree) then
            call WGL_LogDamage("event=KNOCKBACK_STOP target=" + I2S(GetUnitTypeId(victim)) + " handle=" + I2S(GetHandleId(victim)) + " reason=TREE_ALREADY_GONE x=" + R2S(GetUnitX(victim)) + " y=" + R2S(GetUnitY(victim)))
        elseif reason != "NONE" and reason != "" then
            call WGL_ApplyKnockbackImpact(chargeTimerId, caster, victim, impactDamage, reason, hitTree)
        endif
        call WGL_FinishKnockback(t)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 2, tick)
    endif
    set victim = null
    set caster = null
    set hitTree = null
    set t = null
endfunction

function WGL_BeginKnockback takes integer chargeTimerId, unit caster, unit victim, real angle, real chargeDamage returns nothing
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
    set worldDistance = WGL_PathingSafeLength(startX, startY, angle, WGL_KNOCKBACK_DISTANCE)
    set hitTree = WGL_FindKnockbackTree(victim, startX, startY, angle, WGL_KNOCKBACK_DISTANCE)
    set treeDistance = WGL_KNOCKBACK_TREE_BEST_DISTANCE
    if hitTree != null and treeDistance <= worldDistance + 0.5 then
        set safeDistance = treeDistance
        set reason = "TREE"
    elseif worldDistance < WGL_KNOCKBACK_DISTANCE - 0.5 then
        set safeDistance = worldDistance
        set hitTree = null
        set reason = WGL_KnockbackWorldReason(startX, startY, angle, safeDistance)
    else
        set safeDistance = WGL_KNOCKBACK_DISTANCE
        set hitTree = null
        set reason = "NONE"
    endif
    if safeDistance <= 0.5 then
        call WGL_ApplyKnockbackImpact(chargeTimerId, caster, victim, chargeDamage * WGL_KNOCKBACK_DAMAGE_RATIO, reason, hitTree)
        set hitTree = null
        return
    endif
    set t = CreateTimer()
    set timerId = GetHandleId(t)
    call SaveUnitHandle(WGL_CHARGE_HT, timerId, 0, victim)
    call SaveUnitHandle(WGL_CHARGE_HT, timerId, 1, caster)
    call SaveInteger(WGL_CHARGE_HT, timerId, 2, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 3, chargeTimerId)
    call SaveReal(WGL_CHARGE_HT, timerId, 4, startX)
    call SaveReal(WGL_CHARGE_HT, timerId, 5, startY)
    call SaveReal(WGL_CHARGE_HT, timerId, 6, angle)
    call SaveReal(WGL_CHARGE_HT, timerId, 7, chargeDamage * WGL_KNOCKBACK_DAMAGE_RATIO)
    call SaveReal(WGL_CHARGE_HT, timerId, 8, safeDistance)
    call SaveDestructableHandle(WGL_CHARGE_HT, timerId, 10, hitTree)
    call SaveStr(WGL_CHARGE_HT, timerId, 11, reason)
    call WGL_LogDamage("event=KNOCKBACK_BEGIN target=" + I2S(GetUnitTypeId(victim)) + " handle=" + I2S(GetHandleId(victim)) + " distance=" + R2S(safeDistance) + " reason=" + reason + " pose=WALK_STAGGER")
    call BlzSetUnitFacingEx(victim, angle * bj_RADTODEG + 180.0)
    call SetUnitAnimation(victim, "walk")
    call SetUnitTimeScale(victim, WGL_KNOCKBACK_POSE_TIME_SCALE)
    call TimerStart(t, WGL_KNOCKBACK_INTERVAL, true, function WGL_KnockbackTick)
    set hitTree = null
    set t = null
endfunction

function WGL_ExplodeChargeKill takes integer chargeTimerId, unit caster, unit victim, real chargeDamage returns nothing
    local real x
    local real y
    local real explosionDamage
    local unit target
    if caster == null or GetUnitTypeId(caster) == 0 or victim == null or GetUnitTypeId(victim) == 0 then
        return
    endif
    set x = GetUnitX(victim)
    set y = GetUnitY(victim)
    set explosionDamage = chargeDamage * WGL_EXPLOSION_DAMAGE_RATIO
    if WGL_EXPLOSION_GROUP == null then
        set WGL_EXPLOSION_GROUP = CreateGroup()
    else
        call GroupClear(WGL_EXPLOSION_GROUP)
    endif
    call GroupEnumUnitsInRange(WGL_EXPLOSION_GROUP, x, y, WGL_EXPLOSION_RADIUS, null)
    call WGL_LogDamage("event=CHARGE_EXPLODE target=" + I2S(GetUnitTypeId(victim)) + " handle=" + I2S(GetHandleId(victim)) + " radius=" + R2S(WGL_EXPLOSION_RADIUS) + " configured=" + R2S(explosionDamage))
    loop
        set target = FirstOfGroup(WGL_EXPLOSION_GROUP)
        exitwhen target == null
        call GroupRemoveUnit(WGL_EXPLOSION_GROUP, target)
        if WGL_IsChargeTarget(caster, target) then
            call WGL_DealChargeDamage("EXPLOSION", chargeTimerId, caster, target, explosionDamage)
        endif
        set target = null
    endloop
endfunction

function WGL_ChargeTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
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
    local boolean treeBreaking = LoadInteger(WGL_CHARGE_HT, timerId, 14) != 0
    local boolean treeEscape = LoadInteger(WGL_CHARGE_HT, timerId, 16) != 0
    local boolean scanTargets = false
    local boolean finalStep = false
    local boolean explodingKill = false
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        if WGL_IsRouteMode(terrainMode) then
            call WGL_LogRouteStop(t, "CASTER_INVALID", 0.0, 0.0)
        endif
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if sealedCharge and not WGL_HasSealedWarglaive(caster) then
        if WGL_IsRouteMode(terrainMode) then
            call WGL_LogRouteStop(t, "ITEM_LOST", GetUnitX(caster), GetUnitY(caster))
        endif
        call WGL_FinishCharge(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    if IsUnitType(caster, UNIT_TYPE_STUNNED) or IsUnitPaused(caster) then
        if WGL_IsRouteMode(terrainMode) then
            call WGL_LogRouteStop(t, "INTERRUPTED", GetUnitX(caster), GetUnitY(caster))
        endif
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
    if WGL_IsRouteMode(terrainMode) then
        set waypointCount = LoadInteger(WGL_CHARGE_HT, timerId, 18)
        set waypointIndex = LoadInteger(WGL_CHARGE_HT, timerId, 17)
        if waypointCount <= 0 then
            call WGL_LogRouteStop(t, "NO_PATH", previousX, previousY)
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        loop
            exitwhen waypointIndex >= waypointCount
            set targetX = LoadReal(WGL_CHARGE_HT, timerId, 1000 + waypointIndex)
            set targetY = LoadReal(WGL_CHARGE_HT, timerId, 2000 + waypointIndex)
            set distanceToTarget = SquareRoot((targetX - previousX) * (targetX - previousX) + (targetY - previousY) * (targetY - previousY))
            exitwhen distanceToTarget > 0.5
            set waypointIndex = waypointIndex + 1
        endloop
        if waypointIndex >= waypointCount then
            if WGL_BeginHuntingPursuit(t) then
                set caster = null
                set hitGroup = null
                set t = null
                return
            endif
            call WGL_LogRouteStop(t, "WAYPOINTS_DONE", previousX, previousY)
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set movedDistance = LoadReal(WGL_CHARGE_HT, timerId, 19)
        set remaining = chargeDistance - movedDistance
        if remaining <= 0.001 then
            call WGL_LogRouteStop(t, "DISTANCE_BUDGET", previousX, previousY)
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set moveStep = RMinBJ(WGL_CHARGE_STEP, RMinBJ(remaining, distanceToTarget))
        if moveStep <= 0.001 then
            call WGL_LogRouteStop(t, "ZERO_STEP", previousX, previousY)
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set movementAngle = Atan2(targetY - previousY, targetX - previousX)
        set x = previousX + moveStep * Cos(movementAngle)
        set y = previousY + moveStep * Sin(movementAngle)
        if treeBreaking then
            call WGL_BreakTreesOnPath(previousX, previousY, x, y)
        endif
        if terrainMode != WGL_TERRAIN_MODE_THROUGH and not WGL_RouteSegmentClear(previousX, previousY, x, y) then
            if WGL_TREE_BLOCK_ACTIVE and not WGL_TreeSegmentClear(previousX, previousY, x, y) then
                set blockedByTree = true
            else
                set blockedByPathing = true
            endif
            set x = previousX
            set y = previousY
            set moveStep = 0.0
        endif
        set beforeFacing = GetUnitFacing(caster) * bj_DEGTORAD
        call BlzSetUnitFacingEx(caster, movementAngle * bj_RADTODEG)
        set afterFacing = GetUnitFacing(caster) * bj_DEGTORAD
        call SaveReal(WGL_CHARGE_HT, timerId, 25, afterFacing)
        set previousMovementAngle = LoadReal(WGL_CHARGE_HT, timerId, 26)
        set turnDelta = Atan2(Sin(movementAngle - previousMovementAngle), Cos(movementAngle - previousMovementAngle))
        if WGL_ROUTE_DEBUG then
            if RAbsBJ(turnDelta) > 0.2617993878 then
                if waypointIndex != LoadInteger(WGL_CHARGE_HT, timerId, 27) then
                    call WGL_LogRoute("event=TURN waypoint=" + I2S(waypointIndex) + " move=" + R2S(movementAngle) + " before=" + R2S(beforeFacing) + " after=" + R2S(afterFacing) + " turn=" + R2S(turnDelta))
                    call SaveInteger(WGL_CHARGE_HT, timerId, 27, waypointIndex)
                endif
            endif
        endif
        call SaveReal(WGL_CHARGE_HT, timerId, 26, movementAngle)
        set actualStep = SquareRoot((x - previousX) * (x - previousX) + (y - previousY) * (y - previousY))
        set movedDistance = movedDistance + actualStep
        if not blockedByPathing and not blockedByTree and distanceToTarget <= moveStep + 0.001 then
            set waypointIndex = waypointIndex + 1
        endif
        call SaveInteger(WGL_CHARGE_HT, timerId, 17, waypointIndex)
        call SaveReal(WGL_CHARGE_HT, timerId, 19, movedDistance)
        if blockedByPathing or blockedByTree or waypointIndex >= waypointCount or movedDistance >= chargeDistance - 0.001 then
            set routeFinished = true
        endif
    else
        set movementAngle = angle
        set x = startX + traveled * Cos(angle)
        set y = startY + traveled * Sin(angle)
        if treeBreaking then
            call WGL_BreakTreesOnPath(previousX, previousY, x, y)
        endif
        if terrainMode != WGL_TERRAIN_MODE_THROUGH then
            if not WGL_PathingSegmentClear(previousX, previousY, x, y) then
                set blockedByPathing = true
                set x = previousX
                set y = previousY
            else
                if not treeBreaking then
                    if treeEscape and not WGL_TreeBlocksPoint(previousX, previousY) then
                        set treeEscape = false
                        call SaveInteger(WGL_CHARGE_HT, timerId, 16, 0)
                    endif
                    if not treeEscape then
                        set treeRatio = WGL_TreeMoveRatio(caster, previousX, previousY, x, y)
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
    if ModuloInteger(step, WGL_CHARGE_EFFECT_TICK_INTERVAL) == 0 then
        call WGL_CreateAfterimage(caster, x, y)
    endif
    if WGL_IsRouteMode(terrainMode) then
        set finalStep = routeFinished
    else
        set finalStep = traveled >= chargeDistance or blockedByPathing or blockedByTree
    endif
    set scanTargets = ModuloInteger(step - 1, WGL_CHARGE_EFFECT_TICK_INTERVAL) == 0 or finalStep
    if scanTargets then
        if WGL_CHARGE_CANDIDATE_GROUP == null then
            set WGL_CHARGE_CANDIDATE_GROUP = CreateGroup()
        else
            call GroupClear(WGL_CHARGE_CANDIDATE_GROUP)
        endif
        call GroupEnumUnitsInRange(WGL_CHARGE_CANDIDATE_GROUP, x, y, LoadReal(WGL_CHARGE_HT, timerId, 49), null)
        loop
            set victim = FirstOfGroup(WGL_CHARGE_CANDIDATE_GROUP)
            exitwhen victim == null
            call GroupRemoveUnit(WGL_CHARGE_CANDIDATE_GROUP, victim)
            if not IsUnitInGroup(victim, hitGroup) and WGL_IsChargeTarget(caster, victim) then
                call GroupAddUnit(hitGroup, victim)
                if not sealedCharge then
                    call WGL_AddChargeStack(caster)
                endif
                set explodingKill = false
                if not sealedCharge and WGL_AgilityNode(caster, 'T616') then
                    if GetRandomInt(1, 100) <= WGL_EXPLODE_CHARGE_KILL_CHANCE then
                        set explodingKill = true
                        call SetUnitExploded(victim, true)
                    endif
                endif
                call WGL_DealChargeDamage("CHARGE", timerId, caster, victim, damage)
                if explodingKill then
                    if GetWidgetLife(victim) > 0.405 then
                        call SetUnitExploded(victim, false)
                    else
                        call WGL_ExplodeChargeKill(timerId, caster, victim, damage)
                    endif
                endif
                call WGL_ShowTimedEffect("war3campImported\\DemonBoltImpactSilent.mdx", GetUnitX(victim), GetUnitY(victim), 0.8)
                call WGL_StunChargeVictim(caster, victim, sealedCharge)
                if not sealedCharge and WGL_AgilityNode(caster, 'T616') then
                    call WGL_BeginKnockback(timerId, caster, victim, movementAngle, damage)
                endif
            endif
        endloop
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 2, step)
    if WGL_IsRouteMode(terrainMode) then
        if routeFinished then
            if not blockedByTree and not blockedByPathing and (waypointIndex >= waypointCount or movedDistance >= chargeDistance - 0.001) and WGL_BeginHuntingPursuit(t) then
                set victim = null
                set caster = null
                set hitGroup = null
                set t = null
                return
            endif
            if blockedByTree then
                call WGL_LogRouteStop(t, "TREE_BLOCKED", x, y)
            elseif blockedByPathing then
                call WGL_LogRouteStop(t, "STEP_BLOCKED", x, y)
            elseif waypointIndex >= waypointCount then
                call WGL_LogRouteStop(t, "WAYPOINTS_DONE", x, y)
            else
                call WGL_LogRouteStop(t, "DISTANCE_BUDGET", x, y)
            endif
            call WGL_FinishCharge(t)
        endif
    elseif traveled >= chargeDistance or blockedByPathing or blockedByTree then
        if not blockedByPathing and not blockedByTree and traveled >= chargeDistance and WGL_BeginHuntingPursuit(t) then
            set victim = null
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        call WGL_FinishCharge(t)
    endif
    set victim = null
    set caster = null
    set hitGroup = null
    set t = null
endfunction

function WGL_BeginChargeMove takes unit caster, integer timerId returns nothing
    call SetUnitPathing(caster, false)
    call WGL_ShowChargeMoveEffect(caster, timerId)
    call WGL_CreateAfterimage(caster, GetUnitX(caster), GetUnitY(caster))
endfunction

function WGL_CanBeginCharge takes unit caster, real targetX, real targetY returns boolean
    local integer terrainMode = WGL_GetTerrainMode(caster)
    local real startX = GetUnitX(caster)
    local real startY = GetUnitY(caster)
    local real dx = targetX - startX
    local real dy = targetY - startY
    local real distance = SquareRoot(dx * dx + dy * dy)
    local real directionX
    local real directionY
    if terrainMode == WGL_TERRAIN_MODE_THROUGH then
        return true
    endif
    if terrainMode == WGL_TERRAIN_MODE_ROUTE then
        return true
    endif
    set WGL_TREE_BLOCK_ACTIVE = false
    set WGL_TREE_BLOCK_CELLS = 0
    if not WGL_UsesTreeBreaking(caster) then
        call WGL_LoadTreeBlocks(caster, startX, startY, WGL_CHARGE_PREFLIGHT_STEP)
    endif
    call WGL_LoadBuildingBlocks(startX, startY, RMinBJ(distance, WGL_CHARGE_MAX_DISTANCE + 300.0))
    if distance < 1.0 then
        set directionX = Cos(GetUnitFacing(caster) * bj_DEGTORAD)
        set directionY = Sin(GetUnitFacing(caster) * bj_DEGTORAD)
    else
        set directionX = dx / distance
        set directionY = dy / distance
    endif
    return WGL_RouteSegmentClear(startX, startY, startX + directionX * WGL_CHARGE_PREFLIGHT_STEP, startY + directionY * WGL_CHARGE_PREFLIGHT_STEP)
endfunction

function WGL_CompleteChargePlan takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local integer unitId = LoadInteger(WGL_CHARGE_HT, timerId, 10)
    local boolean sealedCharge = LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0
    local integer abilityId = LoadInteger(WGL_CHARGE_HT, timerId, 12)
    local integer terrainMode = LoadInteger(WGL_CHARGE_HT, timerId, 13)
    local real chargeDistance = LoadReal(WGL_CHARGE_HT, timerId, 7)
    local integer stepCount
    local real movementDuration
    local integer pathWaypointCount
    local integer waypointIndex
    local real initialFacingAngle
    local real cooldownDuration
    local timer runtimeWatchdog
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 or (sealedCharge and not WGL_HasSealedWarglaive(caster)) then
        call WGL_CancelChargePlanWatchdog(timerId)
        if hitGroup != null then
            call DestroyGroup(hitGroup)
        endif
        if unitId != 0 and LoadTimerHandle(WGL_CASTER_HT, unitId, 0) == t then
            call FlushChildHashtable(WGL_CASTER_HT, unitId)
        endif
        call FlushChildHashtable(WGL_CHARGE_HT, timerId)
        call DestroyTimer(t)
        set caster = null
        set hitGroup = null
        set t = null
        return
    endif
    set pathWaypointCount = WGL_ROUTE_PATH_COUNT
    if WGL_IsRouteMode(terrainMode) and pathWaypointCount <= 0 then
        call WGL_RoutePrepareStraightFallback(t, "NO_PATH")
        set pathWaypointCount = WGL_ROUTE_PATH_COUNT
    endif
    set initialFacingAngle = LoadReal(WGL_CHARGE_HT, timerId, 33)
    set stepCount = R2I(chargeDistance / WGL_CHARGE_STEP + 0.999)
    set movementDuration = I2R(stepCount) * WGL_CHARGE_INTERVAL
    set cooldownDuration = LoadReal(WGL_CHARGE_HT, timerId, 48)
    if cooldownDuration <= 0.0 then
        set cooldownDuration = WGL_GetChargeCooldown(caster, abilityId, sealedCharge)
    endif
    call BlzSetUnitFacingEx(caster, initialFacingAngle * bj_RADTODEG)
    call BlzStartUnitAbilityCooldown(caster, abilityId, cooldownDuration)
    call SaveReal(WGL_CHARGE_HT, timerId, 25, initialFacingAngle)
    call SaveReal(WGL_CHARGE_HT, timerId, 26, initialFacingAngle)
    call SaveInteger(WGL_CHARGE_HT, timerId, 27, -1)
    call SaveInteger(WGL_CHARGE_HT, timerId, 18, pathWaypointCount)
    set waypointIndex = 0
    loop
        exitwhen waypointIndex >= pathWaypointCount
        call SaveReal(WGL_CHARGE_HT, timerId, 1000 + waypointIndex, WGL_ROUTE_PATH_X[waypointIndex])
        call SaveReal(WGL_CHARGE_HT, timerId, 2000 + waypointIndex, WGL_ROUTE_PATH_Y[waypointIndex])
        set waypointIndex = waypointIndex + 1
    endloop
    set runtimeWatchdog = CreateTimer()
    call SaveUnitHandle(WGL_PLAN_HT, GetHandleId(runtimeWatchdog), 0, caster)
    call SaveTimerHandle(WGL_PLAN_HT, GetHandleId(runtimeWatchdog), 1, t)
    call SaveTimerHandle(WGL_CHARGE_HT, timerId, 29, runtimeWatchdog)
    call TimerStart(runtimeWatchdog, movementDuration + WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN, false, function WGL_ChargeRuntimeWatchdog)
    set runtimeWatchdog = null
    call WGL_CancelChargePlanWatchdog(timerId)
    call SaveInteger(WGL_CHARGE_HT, timerId, 42, WGL_CHARGE_STATE_CHARGING)
    call WGL_SetChargeState(caster, WGL_CHARGE_STATE_CHARGING)
    if LoadInteger(WGL_CHARGE_HT, timerId, 44) != 0 then
        call PauseUnit(caster, false)
        call SaveInteger(WGL_CHARGE_HT, timerId, 44, 0)
    endif
    call WGL_IssueChargeInternalStop(caster)
    call WGL_BeginChargeMove(caster, timerId)
    // Play last so the internal stop cannot cancel the chosen model sequence.
    call WGL_PlayChargeCastAnimation(caster)
    call TimerStart(t, WGL_CHARGE_INTERVAL, true, function WGL_ChargeTick)
    set caster = null
    set hitGroup = null
    set t = null
endfunction

function WGL_RouteJobDiscard takes timer job returns nothing
    local integer timerId = GetHandleId(job)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local integer unitId = LoadInteger(WGL_CHARGE_HT, timerId, 10)
    call WGL_CancelChargePlanWatchdog(timerId)
    if hitGroup != null then
        call DestroyGroup(hitGroup)
    endif
    if unitId != 0 and LoadTimerHandle(WGL_CASTER_HT, unitId, 0) == job then
        call FlushChildHashtable(WGL_CASTER_HT, unitId)
    endif
    call WGL_ReleaseChargeUnit(job)
    call FlushChildHashtable(WGL_CHARGE_HT, timerId)
    call DestroyTimer(job)
    set caster = null
    set hitGroup = null
    set job = null
endfunction

function WGL_ChargePlanWatchdog takes nothing returns nothing
    local timer watchdog = GetExpiredTimer()
    local integer watchdogId = GetHandleId(watchdog)
    local timer chargeTimer = LoadTimerHandle(WGL_PLAN_HT, watchdogId, 1)
    local integer timerId
    local integer deadlineStage
    local real bestGain
    local real resumeDelay
    local string reason
    local boolean activePlan = false
    if chargeTimer != null then
        set timerId = GetHandleId(chargeTimer)
        set deadlineStage = LoadInteger(WGL_CHARGE_HT, timerId, 46)
        if deadlineStage < 2 and WGL_RoutePlanShouldExtend(timerId, deadlineStage) then
            set bestGain = WGL_RoutePlanBestPartialGain()
            call SaveReal(WGL_CHARGE_HT, timerId, 47, bestGain)
            call SaveInteger(WGL_CHARGE_HT, timerId, 46, deadlineStage + 1)
            if deadlineStage == 0 then
                set resumeDelay = WGL_CHARGE_PLAN_MID_DEADLINE - WGL_CHARGE_PLAN_SOFT_DEADLINE
            else
                set resumeDelay = WGL_CHARGE_PLAN_WATCHDOG_DELAY - WGL_CHARGE_PLAN_MID_DEADLINE
            endif
            call WGL_LogRoute("event=DEADLINE stage=" + I2S(deadlineStage) + " action=EXTEND gain=" + R2S(bestGain) + " delay=" + R2S(resumeDelay) + " status=" + I2S(WGL_ASTAR_STATUS))
            call TimerStart(watchdog, resumeDelay, false, function WGL_ChargePlanWatchdog)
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
        call WGL_LogRoute("event=DEADLINE stage=" + I2S(deadlineStage) + " action=STOP gain=" + R2S(WGL_RoutePlanBestPartialGain()) + " status=" + I2S(WGL_ASTAR_STATUS))
        set activePlan = WGL_ROUTE_ACTIVE_JOB == chargeTimer
        if activePlan then
            call WGL_RouteJobCancel(chargeTimer)
            call WGL_PerfFinishJob(false)
        endif
        if not WGL_RoutePrepareBestPartialFallback(chargeTimer, reason) then
            call WGL_RoutePrepareStraightFallback(chargeTimer, reason)
        endif
        call RemoveSavedHandle(WGL_CHARGE_HT, timerId, 28)
        call FlushChildHashtable(WGL_PLAN_HT, watchdogId)
        call WGL_CompleteChargePlan(chargeTimer)
    endif
    call FlushChildHashtable(WGL_PLAN_HT, watchdogId)
    call DestroyTimer(watchdog)
    set chargeTimer = null
    set watchdog = null
endfunction

function WGL_RouteJobActivate takes nothing returns nothing
    local timer job
    local integer timerId
    local unit caster
    local timer watchdog
    local integer index
    loop
        exitwhen WGL_ROUTE_ACTIVE_JOB != null or WGL_ROUTE_JOB_QUEUE_COUNT <= 0
        set job = WGL_ROUTE_JOB_QUEUE[0]
        set index = 0
        loop
            exitwhen index >= WGL_ROUTE_JOB_QUEUE_COUNT - 1
            set WGL_ROUTE_JOB_QUEUE[index] = WGL_ROUTE_JOB_QUEUE[index + 1]
            set index = index + 1
        endloop
        set WGL_ROUTE_JOB_QUEUE_COUNT = WGL_ROUTE_JOB_QUEUE_COUNT - 1
        set WGL_ROUTE_JOB_QUEUE[WGL_ROUTE_JOB_QUEUE_COUNT] = null
        set timerId = GetHandleId(job)
        set caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
        if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
            call WGL_RouteJobDiscard(job)
        else
            set WGL_ROUTE_ACTIVE_JOB = job
            set WGL_ROUTE_JOB_PHASE = 1
            call WGL_PerfPrepareJob(caster)
            set watchdog = LoadTimerHandle(WGL_CHARGE_HT, timerId, 28)
            if watchdog != null then
                call TimerStart(watchdog, WGL_CHARGE_PLAN_SOFT_DEADLINE, false, function WGL_ChargePlanWatchdog)
            endif
            set watchdog = null
        endif
    endloop
    set job = null
    set caster = null
endfunction

function WGL_RouteJobSetup takes timer job returns nothing
    local integer timerId = GetHandleId(job)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local integer terrainMode = LoadInteger(WGL_CHARGE_HT, timerId, 13)
    local boolean treeBreaking = LoadInteger(WGL_CHARGE_HT, timerId, 14) != 0
    local real startX = LoadReal(WGL_CHARGE_HT, timerId, 3)
    local real startY = LoadReal(WGL_CHARGE_HT, timerId, 4)
    local real angle = LoadReal(WGL_CHARGE_HT, timerId, 5)
    local real chargeDistance = LoadReal(WGL_CHARGE_HT, timerId, 7)
    local real targetX = LoadReal(WGL_CHARGE_HT, timerId, 30)
    local real targetY = LoadReal(WGL_CHARGE_HT, timerId, 31)
    local real planningDistance = LoadReal(WGL_CHARGE_HT, timerId, 32)
    local real initialFacingAngle = LoadReal(WGL_CHARGE_HT, timerId, 33)
    local real planStartTime = LoadReal(WGL_CHARGE_HT, timerId, 34)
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
    set WGL_PLAN_START_X = startX
    set WGL_PLAN_START_Y = startY
    set WGL_PLAN_TARGET_X = targetX
    set WGL_PLAN_TARGET_Y = targetY
    set WGL_PLAN_CLICK_X = targetX
    set WGL_PLAN_CLICK_Y = targetY
    set WGL_PLAN_CHARGE_DISTANCE = chargeDistance
    set WGL_PLAN_PLANNING_DISTANCE = planningDistance
    set WGL_PLAN_ANGLE = angle
    set WGL_PLAN_EXIT_ANGLE = angle
    set WGL_PLAN_INITIAL_FACING = initialFacingAngle
    set WGL_PLAN_START_TIME = planStartTime
    set WGL_PLAN_CLICK_DISTANCE = clickDistance
    set WGL_PLAN_OWNER = 0
    set WGL_PLAN_SEARCH_RESULT = 0
    set clickBlocked = IsTerrainPathable(targetX, targetY, PATHING_TYPE_WALKABILITY)
    set WGL_PLAN_CLICK_BLOCKED = clickBlocked
    set WGL_PLAN_PATH_COUNT = 0
    set WGL_PLAN_PATH_LENGTH = 0.0
    set WGL_PLAN_PATH_TO_TARGET = false
    set WGL_PLAN_PATH_EXACT = false
    set WGL_PLAN_PASSED_TARGET = false
    set WGL_ROUTE_REMAINING_AFTER_B = chargeDistance
    if clickDistance < 1.0 then
        set directionX = Cos(angle)
        set directionY = Sin(angle)
    else
        set directionX = dx / clickDistance
        set directionY = dy / clickDistance
    endif
    set WGL_PLAN_DIRECTION_X = directionX
    set WGL_PLAN_DIRECTION_Y = directionY
    if clickDistance > planningDistance + 0.5 then
        set planTargetX = startX + directionX * planningDistance
        set planTargetY = startY + directionY * planningDistance
        call WGL_LogException("event=CAST_RANGE_EXCESS engineAccepted=1 action=CLAMP_PLAN_TARGET sealed=" + WGL_DebugBool(LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0) + " ability=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 12)) + " clickDistance=" + R2S(clickDistance) + " planning=" + R2S(planningDistance) + " excess=" + R2S(clickDistance - planningDistance) + " charge=" + R2S(chargeDistance) + " start=" + R2S(startX) + "," + R2S(startY) + " click=" + R2S(targetX) + "," + R2S(targetY) + " planTarget=" + R2S(planTargetX) + "," + R2S(planTargetY))
    endif
    set WGL_TREE_BLOCK_ACTIVE = false
    set WGL_TREE_BLOCK_CELLS = 0
    if not treeBreaking and terrainMode != WGL_TERRAIN_MODE_THROUGH then
        call WGL_LoadTreeBlocks(caster, startX, startY, planningDistance)
    endif
    if WGL_TREE_BLOCK_ACTIVE and WGL_TreeBlocksPoint(startX, startY) then
        call SaveInteger(WGL_CHARGE_HT, timerId, 16, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 16, 0)
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 17, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 18, 0)
    call SaveReal(WGL_CHARGE_HT, timerId, 19, 0.0)
    set WGL_ROUTE_PLAN_NODES_LEFT = WGL_ROUTE_PLAN_NODE_BUDGET
    set WGL_PLAN_BEST_PARTIAL_GAIN = 0.0
    set WGL_ASTAR_STATUS = 0
    set WGL_ASTAR_FALLBACK_DISTANCE = 999999999.0
    set WGL_ASTAR_FALLBACK_NODE = -1
    set WGL_ASTAR_PARTIAL_DISTANCE_SQ = 999999999.0
    set WGL_ASTAR_PARTIAL_NODE = -1
    set WGL_ASTAR_START_CLICK_DISTANCE = 0.0
    call WGL_LoadBuildingBlocks(startX, startY, chargeDistance)
    set originalPlanTargetX = planTargetX
    set originalPlanTargetY = planTargetY
    if LoadInteger(WGL_CHARGE_HT, timerId, 51) == 1 and WGL_TryOptimizeHuntingLanding(caster, startX, startY, planTargetX, planTargetY, planningDistance, treeBreaking or terrainMode == WGL_TERRAIN_MODE_THROUGH) then
        set planTargetX = WGL_HUNTING_SAFE_LANDING_X
        set planTargetY = WGL_HUNTING_SAFE_LANDING_Y
        set WGL_PLAN_TARGET_X = planTargetX
        set WGL_PLAN_TARGET_Y = planTargetY
        if (planTargetX - startX) * (planTargetX - startX) + (planTargetY - startY) * (planTargetY - startY) >= 1.0 then
            set angle = Atan2(planTargetY - startY, planTargetX - startX)
            set WGL_PLAN_ANGLE = angle
            set WGL_PLAN_EXIT_ANGLE = angle
            set WGL_PLAN_DIRECTION_X = Cos(angle)
            set WGL_PLAN_DIRECTION_Y = Sin(angle)
        endif
        call SaveReal(WGL_CHARGE_HT, timerId, 30, planTargetX)
        call SaveReal(WGL_CHARGE_HT, timerId, 31, planTargetY)
        set landingShift = SquareRoot((planTargetX - originalPlanTargetX) * (planTargetX - originalPlanTargetX) + (planTargetY - originalPlanTargetY) * (planTargetY - originalPlanTargetY))
        call WGL_LogRoute("event=LANDING_OPTIMIZE reason=INSUFFICIENT_CLEARANCE original=" + R2S(originalPlanTargetX) + "," + R2S(originalPlanTargetY) + " safe=" + R2S(planTargetX) + "," + R2S(planTargetY) + " shift=" + R2S(landingShift) + " clearance=" + R2S(WGL_HUNTING_LANDING_CLEARANCE))
    endif
    call WGL_RouteResetPath()
    set WGL_ROUTE_STAGE1_FAILURE = 0
    set WGL_ROUTE_STAGE1_EXPLORED = 0
    set WGL_ROUTE_STAGE1_MAX_NODES = 0
    set WGL_ROUTE_STAGE1_MARGIN = 0
    set WGL_ROUTE_STAGE1_MIN_X = 0
    set WGL_ROUTE_STAGE1_MIN_Y = 0
    set WGL_ROUTE_STAGE1_WIDTH = 0
    set WGL_ROUTE_STAGE1_HEIGHT = 0
    set WGL_ROUTE_STAGE1_EXPANSIONS = 0
    set WGL_PATH_FAILURE = 0
    set WGL_PATH_EXPLORED = 0
    set WGL_PATH_WAYPOINT_COUNT = 0
    set WGL_PATH_LENGTH = 0.0
    if WGL_ROUTE_DEBUG then
        set chargeAnimation = WGL_ChargeAnimationName(caster)
        call WGL_LogRoute("event=PLAN perf=" + WGL_PerfLevelCode(WGL_PERF_JOB_LEVEL) + " sliceNodes=" + I2S(WGL_PERF_ACTIVE_SLICE_NODES) + " sealed=" + WGL_DebugBool(LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0) + " ability=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 12)) + " anim=" + chargeAnimation + " agi=" + I2S(GetHeroAgi(caster, true)) + " mode=" + WGL_TerrainModeName(terrainMode) + " distance=" + R2S(chargeDistance) + " planning=" + R2S(planningDistance) + " click=" + R2S(targetX) + "," + R2S(targetY) + " clickDistance=" + R2S(clickDistance) + " clickBlocked=" + WGL_DebugBool(clickBlocked) + " start=" + R2S(startX) + "," + R2S(startY) + " direction=" + R2S(angle) + " unitFacing=" + R2S(GetUnitFacing(caster)) + " treeBreaking=" + WGL_DebugBool(treeBreaking) + " treeCells=" + I2S(WGL_TREE_BLOCK_CELLS))
    endif
    if clickDistance >= 1.0 then
        set WGL_ROUTE_STAGE1_MARGIN = WGL_PATH_BOUND_MARGIN
        set nodeLimit = WGL_PathBudgetedLimit(WGL_PATH_RETRY2_MAX_NODES)
        set WGL_ROUTE_STAGE1_MAX_NODES = nodeLimit
        if nodeLimit < 64 then
            set WGL_PATH_FAILURE = 9
            set WGL_PATH_EXPLORED = 0
            set WGL_PATH_LENGTH = 0.0
            set WGL_PLAN_SEARCH_RESULT = 0
            set WGL_ROUTE_STAGE1_FAILURE = 9
            set WGL_ROUTE_STAGE1_EXPLORED = 0
            set WGL_ROUTE_JOB_PHASE = 3
        else
            call WGL_AStarBeginExact(startX, startY, planTargetX, planTargetY, WGL_PATH_BOUND_MARGIN, WGL_PATH_RETRY_GOAL_SNAP_CELLS, nodeLimit)
            set WGL_ROUTE_JOB_PHASE = 2
        endif
    else
        set WGL_ROUTE_STAGE1_FAILURE = 8
        set WGL_PLAN_SEARCH_RESULT = 0
        set WGL_ROUTE_JOB_PHASE = 6
    endif
    set caster = null
endfunction

function WGL_RouteFinishSearch takes nothing returns boolean
    local integer result
    local integer status = WGL_ASTAR_STATUS
    if status == 0 then
        return false
    endif
    if status == 3 then
        set WGL_PLAN_PATH_EXACT = true
        set result = WGL_AStarFinalizeExact()
    elseif status == 4 then
        set WGL_PLAN_PATH_EXACT = false
        set result = WGL_AStarUseReachableFallback()
    elseif status == 1 then
        set WGL_PLAN_PATH_EXACT = true
        set result = WGL_PATH_WAYPOINT_COUNT
    else
        set WGL_PLAN_PATH_EXACT = false
        set result = 0
    endif
    call WGL_PathConsumeNodes(WGL_PATH_EXPLORED)
    set WGL_PLAN_SEARCH_RESULT = result
    set WGL_ROUTE_JOB_PHASE = 3
    return true
endfunction

function WGL_RouteHandleStage1Search takes nothing returns nothing
    local integer result = WGL_PLAN_SEARCH_RESULT
    local integer failure = WGL_PATH_FAILURE
    local integer explored = WGL_PATH_EXPLORED
    local real dx
    local real dy
    local real effectiveDistance
    if result <= 0 and (failure == 5 or failure == 9) then
        set result = WGL_AStarUseReachableFallback()
        if result > 0 then
            set failure = 0
        endif
    endif
    set WGL_ROUTE_STAGE1_FAILURE = failure
    set WGL_ROUTE_STAGE1_EXPLORED = explored
    set WGL_ROUTE_STAGE1_MARGIN = WGL_ASTAR_CURRENT_MARGIN
    set WGL_ROUTE_STAGE1_EXPANSIONS = WGL_ASTAR_EXPANSION_COUNT
    set WGL_ROUTE_STAGE1_MIN_X = WGL_PATH_MIN_X
    set WGL_ROUTE_STAGE1_MIN_Y = WGL_PATH_MIN_Y
    set WGL_ROUTE_STAGE1_WIDTH = WGL_PATH_WIDTH
    set WGL_ROUTE_STAGE1_HEIGHT = WGL_PATH_HEIGHT
    if result > 0 then
        set WGL_PLAN_PATH_COUNT = WGL_PATH_WAYPOINT_COUNT
        set WGL_PLAN_PATH_LENGTH = WGL_PATH_LENGTH
        set WGL_PLAN_TARGET_X = WGL_ASTAR_TARGET_X
        set WGL_PLAN_TARGET_Y = WGL_ASTAR_TARGET_Y
        set dx = WGL_PLAN_TARGET_X - WGL_PLAN_START_X
        set dy = WGL_PLAN_TARGET_Y - WGL_PLAN_START_Y
        set effectiveDistance = SquareRoot(dx * dx + dy * dy)
        if effectiveDistance > 0.5 then
            set WGL_PLAN_ANGLE = Atan2(dy, dx)
            set WGL_PLAN_EXIT_ANGLE = WGL_PLAN_ANGLE
            set WGL_PLAN_DIRECTION_X = dx / effectiveDistance
            set WGL_PLAN_DIRECTION_Y = dy / effectiveDistance
            set WGL_PLAN_INITIAL_FACING = WGL_PLAN_ANGLE
        endif
    else
        set WGL_PLAN_PATH_COUNT = 0
        set WGL_PLAN_PATH_LENGTH = 0.0
    endif
    if WGL_ROUTE_DEBUG then
        call WGL_LogRoute("event=STAGE1_BASE result=" + I2S(result) + " failure=" + I2S(failure) + " explored=" + I2S(explored) + " expansions=" + I2S(WGL_ROUTE_STAGE1_EXPANSIONS) + " nodesLeft=" + I2S(WGL_ROUTE_PLAN_NODES_LEFT) + " snap=" + I2S(WGL_ASTAR_SNAP_RADIUS) + " length=" + R2S(WGL_PATH_LENGTH))
    endif
    set WGL_ROUTE_JOB_PHASE = 6
endfunction

function WGL_RouteStage1Done takes nothing returns nothing
    local real originalChargeDistance = WGL_PLAN_CHARGE_DISTANCE
    local integer timerId = GetHandleId(WGL_ROUTE_ACTIVE_JOB)
    if WGL_PLAN_PATH_COUNT > 0 then
        set WGL_PATH_WAYPOINT_COUNT = WGL_PLAN_PATH_COUNT
        set WGL_PATH_LENGTH = WGL_PLAN_PATH_LENGTH
        call WGL_RouteResetPath()
        call WGL_RouteAppendPlan()
        set WGL_PLAN_PATH_TO_TARGET = true
        if WGL_PLAN_PATH_EXACT and WGL_ASTAR_SNAP_RADIUS == 0 and WGL_PLAN_CLICK_DISTANCE <= WGL_PLAN_PLANNING_DISTANCE + 0.5 and WGL_PLAN_CLICK_DISTANCE <= WGL_PLAN_CHARGE_DISTANCE + 0.5 and RAbsBJ(WGL_PLAN_TARGET_X - WGL_PLAN_CLICK_X) <= 1.0 and RAbsBJ(WGL_PLAN_TARGET_Y - WGL_PLAN_CLICK_Y) <= 1.0 then
            if WGL_PLAN_PATH_LENGTH > WGL_PLAN_CHARGE_DISTANCE + 0.5 and WGL_PLAN_PATH_LENGTH <= WGL_CHARGE_MAX_DISTANCE + 0.5 then
                set WGL_PLAN_CHARGE_DISTANCE = WGL_PLAN_PATH_LENGTH
                call SaveReal(WGL_CHARGE_HT, timerId, 7, WGL_PLAN_CHARGE_DISTANCE)
                call WGL_LogRoute("event=BUDGET_EXTEND old=" + R2S(originalChargeDistance) + " new=" + R2S(WGL_PLAN_CHARGE_DISTANCE) + " path=" + R2S(WGL_PLAN_PATH_LENGTH) + " clickDistance=" + R2S(WGL_PLAN_CLICK_DISTANCE))
            endif
        endif
        if WGL_PLAN_PATH_LENGTH <= WGL_PLAN_CHARGE_DISTANCE + 0.5 then
            set WGL_PLAN_PASSED_TARGET = true
        else
            set WGL_PLAN_PASSED_TARGET = false
            call WGL_RouteTruncatePath(WGL_PLAN_CHARGE_DISTANCE)
        endif
    else
        if not WGL_RoutePrepareBestPartialFallback(WGL_ROUTE_ACTIVE_JOB, "SEARCH_EXHAUSTED") then
            set WGL_PATH_WAYPOINT_COUNT = 0
            set WGL_PLAN_PATH_TO_TARGET = false
            set WGL_PLAN_PASSED_TARGET = false
        endif
    endif
    if WGL_ROUTE_DEBUG then
        call WGL_LogRoute("event=STAGE1 sealed=" + WGL_DebugBool(LoadInteger(WGL_CHARGE_HT, GetHandleId(WGL_ROUTE_ACTIVE_JOB), 11) != 0) + " passesB=" + WGL_DebugBool(WGL_PLAN_PASSED_TARGET) + " snap=" + I2S(WGL_ASTAR_SNAP_RADIUS) + " click=" + R2S(WGL_PLAN_CLICK_X) + "," + R2S(WGL_PLAN_CLICK_Y) + " target=" + R2S(WGL_PLAN_TARGET_X) + "," + R2S(WGL_PLAN_TARGET_Y) + " clickDistance=" + R2S(WGL_PLAN_CLICK_DISTANCE) + " grid=" + I2S(WGL_ROUTE_STAGE1_MIN_X) + "," + I2S(WGL_ROUTE_STAGE1_MIN_Y) + " " + I2S(WGL_ROUTE_STAGE1_WIDTH) + "x" + I2S(WGL_ROUTE_STAGE1_HEIGHT) + " explored=" + I2S(WGL_ROUTE_STAGE1_EXPLORED) + " maxNodes=" + I2S(WGL_ROUTE_STAGE1_MAX_NODES) + " margin=" + I2S(WGL_ROUTE_STAGE1_MARGIN) + " expansions=" + I2S(WGL_ROUTE_STAGE1_EXPANSIONS) + " failure=" + I2S(WGL_ROUTE_STAGE1_FAILURE) + " length=" + R2S(WGL_PLAN_PATH_LENGTH) + " waypoints=" + I2S(WGL_PLAN_PATH_COUNT))
    endif
    set WGL_ROUTE_JOB_PHASE = 7
endfunction

function WGL_RouteStage2Start takes nothing returns nothing
    local integer timerId = GetHandleId(WGL_ROUTE_ACTIVE_JOB)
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
    set WGL_PLAN_EXIT_ANGLE = WGL_PLAN_ANGLE
    if WGL_PLAN_PATH_TO_TARGET and WGL_PLAN_PASSED_TARGET then
        set remainingRouteDistance = RMaxBJ(0.0, WGL_PLAN_CHARGE_DISTANCE - WGL_ROUTE_PATH_LENGTH)
        set WGL_ROUTE_REMAINING_AFTER_B = remainingRouteDistance
        if LoadInteger(WGL_CHARGE_HT, timerId, 40) != 0 then
            set WGL_ROUTE_REMAINING_AFTER_B = 0.0
            set WGL_ROUTE_CONTINUATION_MODE = 7
            set WGL_ROUTE_JOB_PHASE = 11
            return
        endif
        set continuationX = WGL_PLAN_TARGET_X
        set continuationY = WGL_PLAN_TARGET_Y
        set continuationAngle = WGL_PLAN_ANGLE
        set continuationDirX = WGL_PLAN_DIRECTION_X
        set continuationDirY = WGL_PLAN_DIRECTION_Y
        set continuationAngle = WGL_RouteContinuationAngle(WGL_PLAN_TARGET_X, WGL_PLAN_TARGET_Y, WGL_PLAN_ANGLE)
        set continuationDirX = Cos(continuationAngle)
        set continuationDirY = Sin(continuationAngle)
        set WGL_PLAN_EXIT_ANGLE = continuationAngle
        if remainingRouteDistance > 1.0 then
            set straightEndX = continuationX + continuationDirX * remainingRouteDistance
            set straightEndY = continuationY + continuationDirY * remainingRouteDistance
            if WGL_RouteSegmentClear(continuationX, continuationY, straightEndX, straightEndY) then
                call WGL_RouteAppendPoint(straightEndX, straightEndY)
                set WGL_ROUTE_CONTINUATION_MODE = 1
                set WGL_ROUTE_JOB_PHASE = 11
                return
            endif
            set nodeLimit = WGL_PathBudgetedLimit(WGL_PATH_FRONTIER_MAX_NODES)
            if nodeLimit >= 64 then
                set frontierCount = WGL_PathFrontierPlan(continuationX, continuationY, continuationDirX, continuationDirY, remainingRouteDistance, nodeLimit)
                call WGL_PathConsumeNodes(WGL_PATH_EXPLORED)
            else
                set frontierCount = 0
            endif
            if frontierCount > 1 then
                call WGL_RouteAppendPlan()
                set WGL_ROUTE_CONTINUATION_MODE = 2
                set remainingFrontierDistance = remainingRouteDistance - WGL_PATH_LENGTH
                if remainingFrontierDistance > 1.0 then
                    call WGL_RouteContinueFrontier(WGL_ROUTE_PATH_X[WGL_ROUTE_PATH_COUNT - 1], WGL_ROUTE_PATH_Y[WGL_ROUTE_PATH_COUNT - 1], continuationDirX, continuationDirY, remainingFrontierDistance)
                    set WGL_PATH_FAILURE = 0
                endif
                set WGL_ROUTE_JOB_PHASE = 11
                return
            endif
            set edgeLegs = WGL_RouteAppendEdgeContinuation(continuationX, continuationY, continuationAngle, remainingRouteDistance)
            if edgeLegs > 0 then
                set WGL_ROUTE_CONTINUATION_MODE = 4
                set WGL_ROUTE_JOB_PHASE = 11
                return
            endif
        endif
        set WGL_ROUTE_CONTINUATION_MODE = 3
        set WGL_ROUTE_JOB_PHASE = 11
        return
    endif
    if WGL_PLAN_PATH_TO_TARGET then
        set WGL_ROUTE_REMAINING_AFTER_B = 0.0
        set WGL_ROUTE_CONTINUATION_MODE = 5
        set WGL_ROUTE_JOB_PHASE = 11
        return
    endif
    set WGL_ROUTE_REMAINING_AFTER_B = 0.0
    set WGL_ROUTE_CONTINUATION_MODE = 0
    set WGL_ROUTE_JOB_PHASE = 11
endfunction

function WGL_RouteFinalizeJob takes nothing returns nothing
    local timer job = WGL_ROUTE_ACTIVE_JOB
    local integer timerId
    local integer pathWaypointCount = WGL_ROUTE_PATH_COUNT
    local real firstWaypointX = 0.0
    local real firstWaypointY = 0.0
    local real lastWaypointX = 0.0
    local real lastWaypointY = 0.0
    local real dx
    local real dy
    local real effectiveDistance
    local real initialFacingAngle = WGL_PLAN_INITIAL_FACING
    local real planElapsed = 0.0
    if job == null then
        return
    endif
    set timerId = GetHandleId(job)
    if WGL_ROUTE_DEBUG and WGL_COOLDOWN_CLOCK != null then
        set planElapsed = TimerGetElapsed(WGL_COOLDOWN_CLOCK) - WGL_PLAN_START_TIME
    endif
    set WGL_PLAN_ELAPSED = planElapsed
    set WGL_ROUTE_PASSED_TARGET = WGL_PLAN_PASSED_TARGET
    call SaveInteger(WGL_CHARGE_HT, timerId, 20, WGL_PATH_FAILURE)
    call SaveInteger(WGL_CHARGE_HT, timerId, 21, WGL_PATH_EXPLORED)
    if WGL_PLAN_PASSED_TARGET then
        call SaveInteger(WGL_CHARGE_HT, timerId, 22, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 22, 0)
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 23, WGL_ROUTE_CONTINUATION_MODE)
    call SaveReal(WGL_CHARGE_HT, timerId, 24, WGL_ROUTE_REMAINING_AFTER_B)
    call SaveInteger(WGL_CHARGE_HT, timerId, 18, pathWaypointCount)
    if pathWaypointCount > 0 then
        set firstWaypointX = WGL_ROUTE_PATH_X[0]
        set firstWaypointY = WGL_ROUTE_PATH_Y[0]
        set lastWaypointX = WGL_ROUTE_PATH_X[pathWaypointCount - 1]
        set lastWaypointY = WGL_ROUTE_PATH_Y[pathWaypointCount - 1]
        if pathWaypointCount > 1 then
            set firstWaypointX = WGL_ROUTE_PATH_X[1]
            set firstWaypointY = WGL_ROUTE_PATH_Y[1]
            set dx = firstWaypointX - WGL_PLAN_START_X
            set dy = firstWaypointY - WGL_PLAN_START_Y
            set effectiveDistance = SquareRoot(dx * dx + dy * dy)
            if effectiveDistance > 0.5 then
                set initialFacingAngle = Atan2(dy, dx)
            endif
        endif
    endif
    call SaveReal(WGL_CHARGE_HT, timerId, 33, initialFacingAngle)
    if WGL_ROUTE_DEBUG then
        call WGL_LogRoute("event=STAGE2 sealed=" + WGL_DebugBool(LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0) + " continuation=" + I2S(WGL_ROUTE_CONTINUATION_MODE) + " grid=" + I2S(WGL_PATH_MIN_X) + "," + I2S(WGL_PATH_MIN_Y) + " " + I2S(WGL_PATH_WIDTH) + "x" + I2S(WGL_PATH_HEIGHT) + " explored=" + I2S(WGL_PATH_EXPLORED) + " maxNodes=" + I2S(WGL_PATH_MAX_NODES) + " failure=" + I2S(WGL_PATH_FAILURE))
        call WGL_LogRoute("event=ROUTE sealed=" + WGL_DebugBool(LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0) + " passesB=" + WGL_DebugBool(WGL_PLAN_PASSED_TARGET) + " routeLength=" + R2S(WGL_ROUTE_PATH_LENGTH) + " remainingAfterB=" + R2S(WGL_ROUTE_REMAINING_AFTER_B) + " continuation=" + I2S(WGL_ROUTE_CONTINUATION_MODE) + " exitAngle=" + R2S(WGL_PLAN_EXIT_ANGLE) + " initialFacing=" + R2S(initialFacingAngle * bj_RADTODEG) + " grid=" + I2S(WGL_PATH_MIN_X) + "," + I2S(WGL_PATH_MIN_Y) + " " + I2S(WGL_PATH_WIDTH) + "x" + I2S(WGL_PATH_HEIGHT) + " explored=" + I2S(WGL_PATH_EXPLORED) + " maxNodes=" + I2S(WGL_PATH_MAX_NODES) + " waypoints=" + I2S(pathWaypointCount) + " first=" + R2S(firstWaypointX) + "," + R2S(firstWaypointY) + " last=" + R2S(lastWaypointX) + "," + R2S(lastWaypointY) + " stage1Failure=" + I2S(WGL_ROUTE_STAGE1_FAILURE) + " failure=" + I2S(WGL_PATH_FAILURE) + " planSeconds=" + R2S(planElapsed))
    endif
    call WGL_PerfFinishJob(pathWaypointCount > 0)
    set WGL_ROUTE_ACTIVE_JOB = null
    set WGL_ROUTE_JOB_PHASE = 0
    call WGL_CompleteChargePlan(job)
    set job = null
endfunction

function WGL_RouteJobProcessPhase takes nothing returns nothing
    // 1 setup, 2 exact A* search, 3 search result handoff, 6 target commit,
    // 7 straight continuation check, 11 finalize.
    if WGL_ROUTE_ACTIVE_JOB == null then
        return
    endif
    if WGL_ROUTE_JOB_PHASE == 1 then
        call WGL_RouteJobSetup(WGL_ROUTE_ACTIVE_JOB)
    elseif WGL_ROUTE_JOB_PHASE == 2 then
        if WGL_ASTAR_STATUS == 0 then
            set WGL_ASTAR_STATUS = WGL_AStarStepExact(WGL_PATH_SLICE_NODES)
        endif
        if WGL_ROUTE_JOB_PHASE == 2 then
            call WGL_RouteFinishSearch()
        endif
    elseif WGL_ROUTE_JOB_PHASE == 3 then
        call WGL_RouteHandleStage1Search()
    elseif WGL_ROUTE_JOB_PHASE == 6 then
        call WGL_RouteStage1Done()
    elseif WGL_ROUTE_JOB_PHASE == 7 then
        call WGL_RouteStage2Start()
    elseif WGL_ROUTE_JOB_PHASE == 11 then
        call WGL_RouteFinalizeJob()
    endif
endfunction

function WGL_RouteJobTick takes nothing returns nothing
    local timer worker = GetExpiredTimer()
    local integer phases = 0
    local integer currentPhase
    local timer finishedJob
    local unit activeCaster
    set WGL_ROUTE_JOB_SCHEDULED = false
    if WGL_ROUTE_ACTIVE_JOB == null then
        call WGL_RouteJobActivate()
    else
        call WGL_PerfBeginTick()
    endif
    if WGL_ROUTE_ACTIVE_JOB != null then
        set activeCaster = LoadUnitHandle(WGL_CHARGE_HT, GetHandleId(WGL_ROUTE_ACTIVE_JOB), 0)
        if activeCaster == null or GetUnitTypeId(activeCaster) == 0 or GetWidgetLife(activeCaster) <= 0.405 then
            set finishedJob = WGL_ROUTE_ACTIVE_JOB
            set WGL_ROUTE_ACTIVE_JOB = null
            set WGL_ROUTE_JOB_PHASE = 0
            call WGL_PerfFinishJob(false)
            call WGL_CompleteChargePlan(finishedJob)
            set finishedJob = null
        else
            loop
                exitwhen WGL_ROUTE_ACTIVE_JOB == null or phases >= 8
                set currentPhase = WGL_ROUTE_JOB_PHASE
                call WGL_RouteJobProcessPhase()
                set phases = phases + 1
                exitwhen WGL_ROUTE_ACTIVE_JOB == null
            exitwhen WGL_ROUTE_JOB_PHASE == 2
                exitwhen currentPhase == 1
            endloop
        endif
    endif
    if WGL_ROUTE_ACTIVE_JOB != null and WGL_PERF_JOB_AUTO then
        set WGL_PERF_PREVIOUS_TICK_WORKED = true
    endif
    if WGL_ROUTE_ACTIVE_JOB != null or WGL_ROUTE_JOB_QUEUE_COUNT > 0 then
        call TimerStart(worker, WGL_ROUTE_JOB_INTERVAL, false, function WGL_RouteJobTick)
        set WGL_ROUTE_JOB_SCHEDULED = true
    endif
    set activeCaster = null
    set worker = null
endfunction

function WGL_RouteJobSchedule takes real delay returns nothing
    if WGL_ROUTE_JOB_TIMER == null then
        set WGL_ROUTE_JOB_TIMER = CreateTimer()
    endif
    if not WGL_ROUTE_JOB_SCHEDULED then
        set WGL_ROUTE_JOB_SCHEDULED = true
        call TimerStart(WGL_ROUTE_JOB_TIMER, delay, false, function WGL_RouteJobTick)
    endif
endfunction

function WGL_RouteJobEnqueue takes timer job returns nothing
    if job == null or WGL_ROUTE_JOB_QUEUE_COUNT >= WGL_ROUTE_JOB_QUEUE_MAX then
        return
    endif
    set WGL_ROUTE_JOB_QUEUE[WGL_ROUTE_JOB_QUEUE_COUNT] = job
    set WGL_ROUTE_JOB_QUEUE_COUNT = WGL_ROUTE_JOB_QUEUE_COUNT + 1
    call WGL_RouteJobSchedule(0.0)
endfunction

function WGL_OnChargePoint takes unit caster, real targetX, real targetY, boolean sealedCharge returns nothing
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
    if sealedCharge and not WGL_HasSealedWarglaive(caster) then
        return
    endif
    set unitId = GetHandleId(caster)
    set previous = LoadTimerHandle(WGL_CASTER_HT, unitId, 0)
    if previous != null then
        call WGL_LogRoute("event=CAST_REJECTED reason=ACTIVE_TIMER sealed=" + WGL_DebugBool(sealedCharge) + " unit=" + I2S(unitId))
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
        set abilityId = WGL_SEALED_CHARGE_ABILITY
        set manaCost = WGL_SEALED_CHARGE_MANA_COST
        set chargeDamage = I2R(GetHeroAgi(caster, true)) * WGL_SEALED_CHARGE_DAMAGE_MULT
        set chargeDistance = RMinBJ(WGL_SEALED_CHARGE_MAX_DISTANCE, WGL_SEALED_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * WGL_SEALED_CHARGE_AGI_MULT)
    else
        set abilityId = 'A113'
        set manaCost = WGL_CHARGE_MANA_COST
        if WGL_HasAgilityTalent(caster) and not WGL_HasFullWarglaive(caster) then
            set chargeDamage = 40.0 + I2R(GetHeroAgi(caster, true)) * 1.5
            set chargeDistanceCap = 1800.0
            set chargeDistance = RMinBJ(chargeDistanceCap, RMaxBJ(450.0, 200.0 + I2R(GetHeroAgi(caster, true)) * 6.0))
        else
            set chargeDamage = I2R(GetHeroAgi(caster, true)) * 3.0
            set chargeDistance = RMinBJ(WGL_CHARGE_MAX_DISTANCE, RMaxBJ(WGL_CHARGE_MIN_DISTANCE, WGL_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * WGL_CHARGE_AGI_MULT))
        endif
        if WGL_AgilityNode(caster, 'T603') then
            if WGL_HasFullWarglaive(caster) then
                set chargeDistance = RMinBJ(WGL_CHARGE_MAX_DISTANCE + 300.0, RMaxBJ(WGL_CHARGE_MIN_DISTANCE, WGL_CHARGE_BASE_DISTANCE + 200.0 + I2R(GetHeroAgi(caster, true)) * (WGL_CHARGE_AGI_MULT + 2.0)))
            else
                set chargeDistanceCap = 2100.0
                set chargeDistance = RMinBJ(chargeDistanceCap, RMaxBJ(450.0, 400.0 + I2R(GetHeroAgi(caster, true)) * 8.0))
            endif
        endif
        if WGL_AgilityNode(caster, 'T612') then
            set chargeDamage = chargeDamage + I2R(GetHeroAgi(caster, true)) * 2.0
        endif
    endif
    if WGL_AgilityNode(caster, 'T608') then
        set chargeDamage = chargeDamage * 1.15
    endif
    set chargeCooldown = WGL_GetChargeCooldown(caster, abilityId, sealedCharge)
    set chargeRadius = WGL_CHARGE_RADIUS
    if WGL_AgilityNode(caster, 'T606') then
        set chargeRadius = chargeRadius + 60.0
    endif
    set originalChargeDistance = chargeDistance
    set terrainMode = WGL_GetTerrainMode(caster)
    set stopAtTarget = (WGL_StopsAtTarget(caster) or WGL_AgilityNode(caster, 'T610')) and clickDistance > 0.5 and clickDistance <= chargeDistance + 0.5
    if stopAtTarget and not WGL_IsRouteMode(terrainMode) then
        set chargeDistance = clickDistance
    endif
    if WGL_IsRouteMode(terrainMode) then
        set planningDistance = WGL_CHARGE_PLANNING_DISTANCE
    else
        set planningDistance = chargeDistance
    endif
    set treeBreaking = WGL_UsesTreeBreaking(caster)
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
    call SaveReal(WGL_CHARGE_HT, timerId, 7, chargeDistance)
    call SaveReal(WGL_CHARGE_HT, timerId, 48, chargeCooldown)
    call SaveReal(WGL_CHARGE_HT, timerId, 49, chargeRadius)
    call SaveReal(WGL_CHARGE_HT, timerId, 50, originalChargeDistance)
    if WGL_AgilityNode(caster, 'T610') and not sealedCharge then
        call SaveInteger(WGL_CHARGE_HT, timerId, 51, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 51, 0)
    endif
    call SaveReal(WGL_CHARGE_HT, timerId, 8, GetUnitAcquireRange(caster))
    call SaveInteger(WGL_CHARGE_HT, timerId, 10, unitId)
    if sealedCharge then
        call SaveInteger(WGL_CHARGE_HT, timerId, 11, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 11, 0)
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 12, abilityId)
    call SaveInteger(WGL_CHARGE_HT, timerId, 13, terrainMode)
    if stopAtTarget then
        call SaveInteger(WGL_CHARGE_HT, timerId, 40, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 40, 0)
    endif
    if treeBreaking then
        call SaveInteger(WGL_CHARGE_HT, timerId, 14, 1)
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 14, 0)
    endif
    call SaveReal(WGL_CHARGE_HT, timerId, 30, targetX)
    call SaveReal(WGL_CHARGE_HT, timerId, 31, targetY)
    call SaveReal(WGL_CHARGE_HT, timerId, 32, planningDistance)
    call SaveReal(WGL_CHARGE_HT, timerId, 33, angle)
    if WGL_ROUTE_DEBUG and WGL_COOLDOWN_CLOCK != null then
        set planStartTime = TimerGetElapsed(WGL_COOLDOWN_CLOCK)
    endif
    call SaveReal(WGL_CHARGE_HT, timerId, 34, planStartTime)
    call SaveInteger(WGL_CHARGE_HT, timerId, 46, 0)
    call SaveReal(WGL_CHARGE_HT, timerId, 47, 0.0)
    set planWatchdog = CreateTimer()
    call SaveUnitHandle(WGL_PLAN_HT, GetHandleId(planWatchdog), 0, caster)
    call SaveTimerHandle(WGL_PLAN_HT, GetHandleId(planWatchdog), 1, t)
    call SaveGroupHandle(WGL_PLAN_HT, GetHandleId(planWatchdog), 2, hitGroup)
    call SaveInteger(WGL_PLAN_HT, GetHandleId(planWatchdog), 3, abilityId)
    call SaveInteger(WGL_PLAN_HT, GetHandleId(planWatchdog), 4, manaCost)
    call SaveInteger(WGL_PLAN_HT, GetHandleId(planWatchdog), 5, unitId)
    call SaveTimerHandle(WGL_CHARGE_HT, timerId, 28, planWatchdog)
    set planWatchdog = null
    call SaveInteger(WGL_CHARGE_HT, timerId, 42, WGL_CHARGE_STATE_CASTING)
    call WGL_SetChargeState(caster, WGL_CHARGE_STATE_CASTING)
    call SaveTimerHandle(WGL_CASTER_HT, unitId, 0, t)
    call PauseUnit(caster, true)
    call SaveInteger(WGL_CHARGE_HT, timerId, 44, 1)
    call SetUnitPathing(caster, false)
    call SetUnitAcquireRange(caster, 0.0)
    if WGL_IsRouteMode(terrainMode) then
        call WGL_RouteJobEnqueue(t)
    else
        set WGL_ROUTE_PATH_COUNT = 0
        set WGL_ROUTE_PATH_LENGTH = 0.0
        set WGL_PLAN_START_X = startX
        set WGL_PLAN_START_Y = startY
        call WGL_CompleteChargePlan(t)
    endif
    set previous = null
    set t = null
    set hitGroup = null
endfunction

function WGL_OnChargeOrder takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local integer orderId = GetIssuedOrderId()
    local integer chargeState
    local boolean fullOrder = orderId == OrderId("wglcharge")
    local boolean sealedOrder = orderId == OrderId("wglsealedcharge")
    local real targetX
    local real targetY
    local real startX
    local real startY
    local boolean allowed
    local integer terrainMode
    if caster != null and WGL_INTERNAL_ORDER_GUARD_UNIT == GetHandleId(caster) then
        set caster = null
        return
    endif
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 then
        set caster = null
        return
    endif
    set chargeState = WGL_GetChargeState(caster)
    if chargeState != WGL_CHARGE_STATE_NONE then
        call WGL_IssueChargeInternalStop(caster)
        set caster = null
        return
    endif
    if GetTriggerEventId() != EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER then
        set caster = null
        return
    endif
    if not fullOrder and not sealedOrder then
        set caster = null
        return
    endif
    if sealedOrder and (not WGL_HasSealedWarglaive(caster) or WGL_HasFullWarglaive(caster)) then
        set caster = null
        return
    endif
    set targetX = GetOrderPointX()
    set targetY = GetOrderPointY()
    set startX = GetUnitX(caster)
    set startY = GetUnitY(caster)
    set terrainMode = WGL_GetTerrainMode(caster)
    if WGL_ROUTE_ACTIVE_JOB != null or WGL_ROUTE_JOB_QUEUE_COUNT > 0 then
        set allowed = true
    else
        set allowed = WGL_CanBeginCharge(caster, targetX, targetY)
    endif
    if WGL_ROUTE_DEBUG then
        call WGL_LogRoute("event=PREFLIGHT sealed=" + WGL_DebugBool(sealedOrder) + " allowed=" + WGL_DebugBool(allowed) + " mode=" + WGL_TerrainModeName(terrainMode) + " click=" + R2S(targetX) + "," + R2S(targetY) + " start=" + R2S(startX) + "," + R2S(startY))
    endif
    if not allowed then
        call DisplayTextToPlayer(GetOwningPlayer(caster), 0, 0, "附近没有可冲锋路径")
        call WGL_IssueChargeInternalStop(caster)
    endif
    set caster = null
endfunction

function WGL_OnChargeImmediateOrder takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local integer unitId
    local integer orderId = GetIssuedOrderId()
    local integer chargeState
    local integer stopOrderId = OrderId("stop")
    local integer holdOrderId = OrderId("holdposition")
    local timer t
    local real guardUntil
    if caster == null or GetUnitTypeId(caster) == 0 then
        set caster = null
        return
    endif
    set unitId = GetHandleId(caster)
    if WGL_ORDER_GUARD_HT != null then
        set guardUntil = LoadReal(WGL_ORDER_GUARD_HT, unitId, 0)
        if guardUntil > 0.0 then
            call RemoveSavedReal(WGL_ORDER_GUARD_HT, unitId, 0)
            if TimerGetElapsed(WGL_COOLDOWN_CLOCK) <= guardUntil then
                set caster = null
                return
            endif
        endif
    endif
    if WGL_INTERNAL_ORDER_GUARD_UNIT == unitId then
        set caster = null
        return
    endif
    set chargeState = WGL_GetChargeState(caster)
    if chargeState == WGL_CHARGE_STATE_NONE then
        set caster = null
        return
    endif
    if chargeState == WGL_CHARGE_STATE_CHARGING and (orderId == stopOrderId or orderId == holdOrderId) then
        set t = LoadTimerHandle(WGL_CASTER_HT, unitId, 0)
        if t != null then
            if orderId == stopOrderId then
                call WGL_LogRouteStop(t, "PLAYER_STOP", GetUnitX(caster), GetUnitY(caster))
            else
                call WGL_LogRouteStop(t, "PLAYER_HOLD_POSITION", GetUnitX(caster), GetUnitY(caster))
            endif
            call WGL_FinishCharge(t)
        endif
    else
        call WGL_IssueChargeInternalStop(caster)
    endif
    set caster = null
    set t = null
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
        set unitId = GetHandleId(u)
        if GetUnitAbilityLevel(u, 'A113') > 0 and LoadBoolean(WGL_SKILL_GRANT_HT, unitId, 0) then
            set cooldownRemaining = BlzGetUnitAbilityCooldownRemaining(u, 'A113')
            if cooldownRemaining > 0.0 then
                call SaveReal(WGL_COOLDOWN_HT, unitId, 0, TimerGetElapsed(WGL_COOLDOWN_CLOCK) + cooldownRemaining)
            else
                call FlushChildHashtable(WGL_COOLDOWN_HT, unitId)
            endif
            call UnitRemoveAbility(u, 'A113')
            call RemoveSavedBoolean(WGL_SKILL_GRANT_HT, unitId, 0)
        endif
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

// BEGIN GENERATED BUILDING FOOTPRINTS
function WGL_InitBuildingFootprints takes nothing returns nothing
    set WGL_BUILDING_FOOTPRINT_PATTERN_COUNT = 29
    set WGL_BUILDING_BIT_VALUES[0] = 1
    set WGL_BUILDING_BIT_VALUES[1] = 2
    set WGL_BUILDING_BIT_VALUES[2] = 4
    set WGL_BUILDING_BIT_VALUES[3] = 8
    set WGL_BUILDING_BIT_VALUES[4] = 16
    set WGL_BUILDING_BIT_VALUES[5] = 32
    set WGL_BUILDING_BIT_VALUES[6] = 64
    set WGL_BUILDING_BIT_VALUES[7] = 128
    set WGL_BUILDING_BIT_VALUES[8] = 256
    set WGL_BUILDING_BIT_VALUES[9] = 512
    set WGL_BUILDING_BIT_VALUES[10] = 1024
    set WGL_BUILDING_BIT_VALUES[11] = 2048
    set WGL_BUILDING_BIT_VALUES[12] = 4096
    set WGL_BUILDING_BIT_VALUES[13] = 8192
    set WGL_BUILDING_BIT_VALUES[14] = 16384
    set WGL_BUILDING_BIT_VALUES[15] = 32768
    set WGL_BUILDING_BIT_VALUES[16] = 65536
    set WGL_BUILDING_BIT_VALUES[17] = 131072
    set WGL_BUILDING_BIT_VALUES[18] = 262144
    set WGL_BUILDING_BIT_VALUES[19] = 524288
    set WGL_BUILDING_FOOTPRINT_WIDTH[1] = 10
    set WGL_BUILDING_FOOTPRINT_HEIGHT[1] = 10
    set WGL_BUILDING_FOOTPRINT_ROWS[20] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[21] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[22] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[23] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[24] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[25] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[26] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[27] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[28] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[29] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[2] = 10
    set WGL_BUILDING_FOOTPRINT_HEIGHT[2] = 10
    set WGL_BUILDING_FOOTPRINT_ROWS[40] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[41] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[42] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[43] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[44] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[45] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[46] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[47] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[48] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[49] = 1023
    set WGL_BUILDING_FOOTPRINT_WIDTH[3] = 12
    set WGL_BUILDING_FOOTPRINT_HEIGHT[3] = 12
    set WGL_BUILDING_FOOTPRINT_ROWS[60] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[61] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[62] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[63] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[64] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[65] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[66] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[67] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[68] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[69] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[70] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[71] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[4] = 12
    set WGL_BUILDING_FOOTPRINT_HEIGHT[4] = 12
    set WGL_BUILDING_FOOTPRINT_ROWS[80] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[81] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[82] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[83] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[84] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[85] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[86] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[87] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[88] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[89] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[90] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[91] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[5] = 16
    set WGL_BUILDING_FOOTPRINT_HEIGHT[5] = 16
    set WGL_BUILDING_FOOTPRINT_ROWS[100] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[101] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[102] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[103] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[104] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[105] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[106] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[107] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[108] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[109] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[110] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[111] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[112] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[113] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[114] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[115] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[6] = 16
    set WGL_BUILDING_FOOTPRINT_HEIGHT[6] = 16
    set WGL_BUILDING_FOOTPRINT_ROWS[120] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[121] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[122] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[123] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[124] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[125] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[126] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[127] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[128] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[129] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[130] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[131] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[132] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[133] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[134] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[135] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[7] = 2
    set WGL_BUILDING_FOOTPRINT_HEIGHT[7] = 2
    set WGL_BUILDING_FOOTPRINT_ROWS[140] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[141] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[8] = 4
    set WGL_BUILDING_FOOTPRINT_HEIGHT[8] = 4
    set WGL_BUILDING_FOOTPRINT_ROWS[160] = 15
    set WGL_BUILDING_FOOTPRINT_ROWS[161] = 15
    set WGL_BUILDING_FOOTPRINT_ROWS[162] = 15
    set WGL_BUILDING_FOOTPRINT_ROWS[163] = 15
    set WGL_BUILDING_FOOTPRINT_WIDTH[9] = 4
    set WGL_BUILDING_FOOTPRINT_HEIGHT[9] = 4
    set WGL_BUILDING_FOOTPRINT_ROWS[180] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[181] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[182] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[183] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[10] = 6
    set WGL_BUILDING_FOOTPRINT_HEIGHT[10] = 6
    set WGL_BUILDING_FOOTPRINT_ROWS[200] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[201] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[202] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[203] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[204] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[205] = 63
    set WGL_BUILDING_FOOTPRINT_WIDTH[11] = 6
    set WGL_BUILDING_FOOTPRINT_HEIGHT[11] = 6
    set WGL_BUILDING_FOOTPRINT_ROWS[220] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[221] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[222] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[223] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[224] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[225] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[12] = 8
    set WGL_BUILDING_FOOTPRINT_HEIGHT[12] = 8
    set WGL_BUILDING_FOOTPRINT_ROWS[240] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[241] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[242] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[243] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[244] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[245] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[246] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[247] = 255
    set WGL_BUILDING_FOOTPRINT_WIDTH[13] = 8
    set WGL_BUILDING_FOOTPRINT_HEIGHT[13] = 8
    set WGL_BUILDING_FOOTPRINT_ROWS[260] = 60
    set WGL_BUILDING_FOOTPRINT_ROWS[261] = 60
    set WGL_BUILDING_FOOTPRINT_ROWS[262] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[263] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[264] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[265] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[266] = 60
    set WGL_BUILDING_FOOTPRINT_ROWS[267] = 60
    set WGL_BUILDING_FOOTPRINT_WIDTH[14] = 8
    set WGL_BUILDING_FOOTPRINT_HEIGHT[14] = 8
    set WGL_BUILDING_FOOTPRINT_ROWS[280] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[281] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[282] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[283] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[284] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[285] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[286] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[287] = 255
    set WGL_BUILDING_FOOTPRINT_WIDTH[15] = 8
    set WGL_BUILDING_FOOTPRINT_HEIGHT[15] = 8
    set WGL_BUILDING_FOOTPRINT_ROWS[300] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[301] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[302] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[303] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[304] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[305] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[306] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[307] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[16] = 16
    set WGL_BUILDING_FOOTPRINT_HEIGHT[16] = 16
    set WGL_BUILDING_FOOTPRINT_ROWS[320] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[321] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[322] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[323] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[324] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[325] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[326] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[327] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[328] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[329] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[330] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[331] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[332] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[333] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[334] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[335] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[17] = 10
    set WGL_BUILDING_FOOTPRINT_HEIGHT[17] = 10
    set WGL_BUILDING_FOOTPRINT_ROWS[340] = 240
    set WGL_BUILDING_FOOTPRINT_ROWS[341] = 240
    set WGL_BUILDING_FOOTPRINT_ROWS[342] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[343] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[344] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[345] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[346] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[347] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[348] = 60
    set WGL_BUILDING_FOOTPRINT_ROWS[349] = 60
    set WGL_BUILDING_FOOTPRINT_WIDTH[18] = 10
    set WGL_BUILDING_FOOTPRINT_HEIGHT[18] = 6
    set WGL_BUILDING_FOOTPRINT_ROWS[360] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[361] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[362] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[363] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[364] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[365] = 1023
    set WGL_BUILDING_FOOTPRINT_WIDTH[19] = 10
    set WGL_BUILDING_FOOTPRINT_HEIGHT[19] = 10
    set WGL_BUILDING_FOOTPRINT_ROWS[380] = 60
    set WGL_BUILDING_FOOTPRINT_ROWS[381] = 60
    set WGL_BUILDING_FOOTPRINT_ROWS[382] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[383] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[384] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[385] = 1023
    set WGL_BUILDING_FOOTPRINT_ROWS[386] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[387] = 1020
    set WGL_BUILDING_FOOTPRINT_ROWS[388] = 240
    set WGL_BUILDING_FOOTPRINT_ROWS[389] = 240
    set WGL_BUILDING_FOOTPRINT_WIDTH[20] = 6
    set WGL_BUILDING_FOOTPRINT_HEIGHT[20] = 10
    set WGL_BUILDING_FOOTPRINT_ROWS[400] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[401] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[402] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[403] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[404] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[405] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[406] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[407] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[408] = 63
    set WGL_BUILDING_FOOTPRINT_ROWS[409] = 63
    set WGL_BUILDING_FOOTPRINT_WIDTH[21] = 14
    set WGL_BUILDING_FOOTPRINT_HEIGHT[21] = 16
    set WGL_BUILDING_FOOTPRINT_ROWS[420] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[421] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[422] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[423] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[424] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[425] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[426] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[427] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[428] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[429] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[430] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[431] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[432] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[433] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[434] = 255
    set WGL_BUILDING_FOOTPRINT_ROWS[435] = 255
    set WGL_BUILDING_FOOTPRINT_WIDTH[22] = 20
    set WGL_BUILDING_FOOTPRINT_HEIGHT[22] = 18
    set WGL_BUILDING_FOOTPRINT_ROWS[440] = 3584
    set WGL_BUILDING_FOOTPRINT_ROWS[441] = 3584
    set WGL_BUILDING_FOOTPRINT_ROWS[442] = 16256
    set WGL_BUILDING_FOOTPRINT_ROWS[443] = 16256
    set WGL_BUILDING_FOOTPRINT_ROWS[444] = 65504
    set WGL_BUILDING_FOOTPRINT_ROWS[445] = 65504
    set WGL_BUILDING_FOOTPRINT_ROWS[446] = 262136
    set WGL_BUILDING_FOOTPRINT_ROWS[447] = 262136
    set WGL_BUILDING_FOOTPRINT_ROWS[448] = 1048574
    set WGL_BUILDING_FOOTPRINT_ROWS[449] = 1048574
    set WGL_BUILDING_FOOTPRINT_ROWS[450] = 246783
    set WGL_BUILDING_FOOTPRINT_ROWS[451] = 246783
    set WGL_BUILDING_FOOTPRINT_ROWS[452] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[453] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[454] = 48
    set WGL_BUILDING_FOOTPRINT_ROWS[455] = 48
    set WGL_BUILDING_FOOTPRINT_ROWS[456] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[457] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[23] = 18
    set WGL_BUILDING_FOOTPRINT_HEIGHT[23] = 20
    set WGL_BUILDING_FOOTPRINT_ROWS[460] = 192
    set WGL_BUILDING_FOOTPRINT_ROWS[461] = 960
    set WGL_BUILDING_FOOTPRINT_ROWS[462] = 1008
    set WGL_BUILDING_FOOTPRINT_ROWS[463] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[464] = 4092
    set WGL_BUILDING_FOOTPRINT_ROWS[465] = 16380
    set WGL_BUILDING_FOOTPRINT_ROWS[466] = 16368
    set WGL_BUILDING_FOOTPRINT_ROWS[467] = 65520
    set WGL_BUILDING_FOOTPRINT_ROWS[468] = 65472
    set WGL_BUILDING_FOOTPRINT_ROWS[469] = 262080
    set WGL_BUILDING_FOOTPRINT_ROWS[470] = 261888
    set WGL_BUILDING_FOOTPRINT_ROWS[471] = 261888
    set WGL_BUILDING_FOOTPRINT_ROWS[472] = 65280
    set WGL_BUILDING_FOOTPRINT_ROWS[473] = 65280
    set WGL_BUILDING_FOOTPRINT_ROWS[474] = 16320
    set WGL_BUILDING_FOOTPRINT_ROWS[475] = 16320
    set WGL_BUILDING_FOOTPRINT_ROWS[476] = 4032
    set WGL_BUILDING_FOOTPRINT_ROWS[477] = 4032
    set WGL_BUILDING_FOOTPRINT_ROWS[478] = 768
    set WGL_BUILDING_FOOTPRINT_ROWS[479] = 768
    set WGL_BUILDING_FOOTPRINT_WIDTH[24] = 16
    set WGL_BUILDING_FOOTPRINT_HEIGHT[24] = 14
    set WGL_BUILDING_FOOTPRINT_ROWS[480] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[481] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[482] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[483] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[484] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[485] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[486] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[487] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[488] = 64512
    set WGL_BUILDING_FOOTPRINT_ROWS[489] = 64512
    set WGL_BUILDING_FOOTPRINT_ROWS[490] = 64512
    set WGL_BUILDING_FOOTPRINT_ROWS[491] = 64512
    set WGL_BUILDING_FOOTPRINT_ROWS[492] = 64512
    set WGL_BUILDING_FOOTPRINT_ROWS[493] = 64512
    set WGL_BUILDING_FOOTPRINT_WIDTH[25] = 20
    set WGL_BUILDING_FOOTPRINT_HEIGHT[25] = 16
    set WGL_BUILDING_FOOTPRINT_ROWS[500] = 258048
    set WGL_BUILDING_FOOTPRINT_ROWS[501] = 258048
    set WGL_BUILDING_FOOTPRINT_ROWS[502] = 1048320
    set WGL_BUILDING_FOOTPRINT_ROWS[503] = 1048320
    set WGL_BUILDING_FOOTPRINT_ROWS[504] = 1048512
    set WGL_BUILDING_FOOTPRINT_ROWS[505] = 1048512
    set WGL_BUILDING_FOOTPRINT_ROWS[506] = 262128
    set WGL_BUILDING_FOOTPRINT_ROWS[507] = 262128
    set WGL_BUILDING_FOOTPRINT_ROWS[508] = 65532
    set WGL_BUILDING_FOOTPRINT_ROWS[509] = 65532
    set WGL_BUILDING_FOOTPRINT_ROWS[510] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[511] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[512] = 262143
    set WGL_BUILDING_FOOTPRINT_ROWS[513] = 262143
    set WGL_BUILDING_FOOTPRINT_ROWS[514] = 64572
    set WGL_BUILDING_FOOTPRINT_ROWS[515] = 64572
    set WGL_BUILDING_FOOTPRINT_WIDTH[26] = 20
    set WGL_BUILDING_FOOTPRINT_HEIGHT[26] = 16
    set WGL_BUILDING_FOOTPRINT_ROWS[520] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[521] = 252
    set WGL_BUILDING_FOOTPRINT_ROWS[522] = 4095
    set WGL_BUILDING_FOOTPRINT_ROWS[523] = 4095
    set WGL_BUILDING_FOOTPRINT_ROWS[524] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[525] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[526] = 65532
    set WGL_BUILDING_FOOTPRINT_ROWS[527] = 65532
    set WGL_BUILDING_FOOTPRINT_ROWS[528] = 262128
    set WGL_BUILDING_FOOTPRINT_ROWS[529] = 262128
    set WGL_BUILDING_FOOTPRINT_ROWS[530] = 1048560
    set WGL_BUILDING_FOOTPRINT_ROWS[531] = 1048560
    set WGL_BUILDING_FOOTPRINT_ROWS[532] = 1048572
    set WGL_BUILDING_FOOTPRINT_ROWS[533] = 1048572
    set WGL_BUILDING_FOOTPRINT_ROWS[534] = 246768
    set WGL_BUILDING_FOOTPRINT_ROWS[535] = 246768
    set WGL_BUILDING_FOOTPRINT_WIDTH[27] = 20
    set WGL_BUILDING_FOOTPRINT_HEIGHT[27] = 16
    set WGL_BUILDING_FOOTPRINT_ROWS[540] = 4092
    set WGL_BUILDING_FOOTPRINT_ROWS[541] = 4092
    set WGL_BUILDING_FOOTPRINT_ROWS[542] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[543] = 16383
    set WGL_BUILDING_FOOTPRINT_ROWS[544] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[545] = 65535
    set WGL_BUILDING_FOOTPRINT_ROWS[546] = 258108
    set WGL_BUILDING_FOOTPRINT_ROWS[547] = 258108
    set WGL_BUILDING_FOOTPRINT_ROWS[548] = 258048
    set WGL_BUILDING_FOOTPRINT_ROWS[549] = 258048
    set WGL_BUILDING_FOOTPRINT_ROWS[550] = 258048
    set WGL_BUILDING_FOOTPRINT_ROWS[551] = 258048
    set WGL_BUILDING_FOOTPRINT_ROWS[552] = 261120
    set WGL_BUILDING_FOOTPRINT_ROWS[553] = 261120
    set WGL_BUILDING_FOOTPRINT_ROWS[554] = 63488
    set WGL_BUILDING_FOOTPRINT_ROWS[555] = 63488
    set WGL_BUILDING_FOOTPRINT_WIDTH[28] = 16
    set WGL_BUILDING_FOOTPRINT_HEIGHT[28] = 16
    set WGL_BUILDING_FOOTPRINT_ROWS[560] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[561] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[562] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[563] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[564] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[565] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[566] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[567] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[568] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[569] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[570] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[571] = 4080
    set WGL_BUILDING_FOOTPRINT_ROWS[572] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[573] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[574] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[575] = 0
    set WGL_BUILDING_FOOTPRINT_WIDTH[29] = 20
    set WGL_BUILDING_FOOTPRINT_HEIGHT[29] = 20
    set WGL_BUILDING_FOOTPRINT_ROWS[580] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[581] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[582] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[583] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[584] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[585] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[586] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[587] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[588] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[589] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[590] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[591] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[592] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[593] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[594] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[595] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[596] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[597] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[598] = 0
    set WGL_BUILDING_FOOTPRINT_ROWS[599] = 0
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'eaoe', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'eaom', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'eaow', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'eate', 0, 1)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'eden', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'edob', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'edos', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'egol', 0, 5)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'emow', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'eshy', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'etoa', 0, 4)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'etoe', 0, 4)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'etol', 0, 4)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'etrp', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'halt', 0, 1)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'harm', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'haro', 0, 16)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hars', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hatw', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hbar', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hbla', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hcas', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hctw', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hgra', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hgtw', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hhou', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hkee', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hlum', 0, 2)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hshy', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'htow', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hvlt', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'hwtw', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nbfl', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nbse', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nbsm', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nbsw', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nbt1', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nbt2', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nbwd', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncap', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncaw', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb0', 0, 17)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb1', 0, 17)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb2', 0, 17)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb3', 0, 18)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb4', 0, 18)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb5', 0, 18)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb6', 0, 19)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb7', 0, 19)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb8', 0, 19)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncb9', 0, 20)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncba', 0, 20)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncbb', 0, 20)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncbc', 0, 21)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncbd', 0, 22)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncbe', 0, 24)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncbf', 0, 23)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncmw', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncnt', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncop', 0, 9)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncp2', 0, 11)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncp3', 0, 15)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nct1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nct2', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncta', 0, 4)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ncte', 0, 4)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nctl', 0, 4)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndch', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndfl', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndgt', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndh0', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndh1', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndh2', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndh3', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndh4', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndke', 0, 25)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndkw', 0, 26)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndmg', 0, 27)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndrb', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndrg', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndrk', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndro', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndrr', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndru', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndrz', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndt1', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ndt2', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nef0', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nef1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nef2', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nef3', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nef4', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nef5', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nef6', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nef7', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nefm', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'negf', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'negm', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'negt', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'net1', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'net2', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfgo', 0, 12)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfh0', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfh1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfnp', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfoh', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfr1', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfr2', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfrm', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfrt', 0, 13)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nft1', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nft2', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfv0', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfv1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfv2', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfv3', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nfv4', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ngad', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ngme', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ngnh', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ngni', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ngob', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ngol', 0, 5)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ngt2', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ngwr', 0, 19)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nhcn', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nheb', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nhns', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nico', 0, 13)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nitb', 0, 13)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmer', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmg0', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmg1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmgv', 0, 13)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmh0', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmh1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmoo', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr0', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr2', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr3', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr4', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr5', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr6', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr7', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr8', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmr9', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmra', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmrb', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmrc', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmrd', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmre', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmrf', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nmrk', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nnad', 0, 1)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nnfm', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nnsa', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nnsg', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nntg', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nntt', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nnzg', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'npgf', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'npgr', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nshp', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nshr', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ntav', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nten', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nth0', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nth1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ntn2', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ntnt', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ntt1', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ntt2', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ntx2', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nvr0', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nvr1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nvr2', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nwc1', 0, 13)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nwc2', 0, 13)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nwgt', 0, 29)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'nzin', 0, 7)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'oalt', 0, 1)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'obar', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'obea', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ocbw', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ofor', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ofrt', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ogre', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'oshy', 0, 14)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'osld', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ostr', 0, 6)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'otrb', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'otto', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ovln', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'owtw', 0, 8)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'uaod', 0, 1)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ubon', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ugol', 0, 5)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ugrv', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'unp1', 0, 28)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'unp2', 0, 28)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'unpl', 0, 28)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'usap', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'usep', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'ushp', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'uslh', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'utod', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'utom', 0, 3)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'uzg1', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'uzg2', 0, 10)
    call SaveInteger(WGL_BUILDING_FOOTPRINT_HT, 'uzig', 0, 10)
endfunction
// END GENERATED BUILDING FOOTPRINTS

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
    set WGL_SKILL_GRANT_HT = InitHashtable()
    set WGL_GROWTH_HT = InitHashtable()
    set WGL_DEFERRED_HT = InitHashtable()
    set WGL_PLAN_HT = InitHashtable()
    set WGL_AGILITY_BUFF_HT = InitHashtable()
    set WGL_ORDER_GUARD_HT = InitHashtable()
    set WGL_JUDGMENT_HT = InitHashtable()
    set WGL_JUDGMENT_CAST_HT = InitHashtable()
    set WGL_CAST_REGISTER_HT = InitHashtable()
    set WGL_BUILDING_FOOTPRINT_HT = InitHashtable()
    set WGL_HUNTING_TERRAIN_CACHE_HT = InitHashtable()
    set WGL_COOLDOWN_CLOCK = CreateTimer()
    call TimerStart(WGL_COOLDOWN_CLOCK, 8640000.0, false, function WGL_CooldownClockTick)
    set WGL_FADE_TIMER = CreateTimer()
    call WGL_InitDummyTable()
    call WGL_InitBuildingFootprints()
    call WGL_InitTerrainModes()
    call WGL_RegisterTerrainCommands()
    call WGL_RegisterTreeCommands()
    call WGL_RegisterPhantomCommands()
    call WGL_RegisterStopTargetCommand()
    call WGL_RegisterPerfCommand()
    call WGL_RegisterConfigCommand()
    set itemTrigger = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(itemTrigger, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerAddAction(itemTrigger, function WGL_OnItemEvent)
    set itemTrigger = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(itemTrigger, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(itemTrigger, function WGL_OnItemEvent)
    set WGL_ORDER_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(WGL_ORDER_TRIGGER, EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER)
    call TriggerRegisterAnyUnitEventBJ(WGL_ORDER_TRIGGER, EVENT_PLAYER_UNIT_ISSUED_TARGET_ORDER)
    call TriggerAddAction(WGL_ORDER_TRIGGER, function WGL_OnChargeOrder)
    set WGL_IMMEDIATE_ORDER_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(WGL_IMMEDIATE_ORDER_TRIGGER, EVENT_PLAYER_UNIT_ISSUED_ORDER)
    call TriggerAddAction(WGL_IMMEDIATE_ORDER_TRIGGER, function WGL_OnChargeImmediateOrder)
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
