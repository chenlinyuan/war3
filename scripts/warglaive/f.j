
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
            call SaveBoolean(WGL_SKILL_GRANT_HT, unitId, 0, true)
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

function WGL_StructureHitRatio takes integer structureIndex, real x1, real y1, real x2, real y2 returns real
    local real dx = x2 - x1
    local real dy = y2 - y1
    local real offsetX = x1 - WGL_STRUCTURE_X[structureIndex]
    local real offsetY = y1 - WGL_STRUCTURE_Y[structureIndex]
    local real radius = WGL_STRUCTURE_RADIUS[structureIndex]
    local real lengthSquared = dx * dx + dy * dy
    local real b = 2.0 * (offsetX * dx + offsetY * dy)
    local real c = offsetX * offsetX + offsetY * offsetY - radius * radius
    local real discriminant
    local real ratio
    if radius <= 0.0 then
        return 1.0
    endif
    if c <= 0.0 then
        if offsetX * dx + offsetY * dy > 0.0 then
            return 1.0
        endif
        return 0.0
    endif
    if lengthSquared <= 0.0001 then
        return 1.0
    endif
    set discriminant = b * b - 4.0 * lengthSquared * c
    if discriminant < 0.0 then
        return 1.0
    endif
    set ratio = (-b - SquareRoot(discriminant)) / (2.0 * lengthSquared)
    if ratio >= 0.0 and ratio <= 1.0 then
        return ratio
    endif
    return 1.0
endfunction

function WGL_StructureMoveRatio takes unit caster, real x1, real y1, real x2, real y2 returns real
    local integer index = 0
    local unit structure
    local real bestRatio = 1.0
    local real candidateRatio
    loop
        exitwhen index >= WGL_STRUCTURE_COUNT
        set structure = WGL_STRUCTURE_UNITS[index]
        if WGL_IsBlockingStructure(structure) then
            set candidateRatio = WGL_StructureHitRatio(index, x1, y1, x2, y2)
            if candidateRatio < bestRatio then
                set bestRatio = candidateRatio
            endif
        endif
        set index = index + 1
    endloop
    set structure = null
    return bestRatio
endfunction

function WGL_StructureFilter takes nothing returns boolean
    return WGL_IsBlockingStructure(GetFilterUnit())
endfunction

function WGL_LoadStructures takes unit caster, real startX, real startY, real searchRadius returns nothing
    local group structures
    local boolexpr condition
    local rect area
    local unit structure
    local real casterRadius = 0.0
    local real structureRadius
    set WGL_STRUCTURE_COUNT = 0
    if searchRadius <= 0.5 then
        return
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        set casterRadius = BlzGetUnitCollisionSize(caster)
    endif
    set structures = CreateGroup()
    set condition = Filter(function WGL_StructureFilter)
    set area = Rect(startX - searchRadius, startY - searchRadius, startX + searchRadius, startY + searchRadius)
    call GroupEnumUnitsInRect(structures, area, condition)
    loop
        set structure = FirstOfGroup(structures)
        exitwhen structure == null or WGL_STRUCTURE_COUNT >= WGL_STRUCTURE_MAX_COUNT
        call GroupRemoveUnit(structures, structure)
        set structureRadius = BlzGetUnitCollisionSize(structure) + casterRadius
        if structureRadius > 0.0 then
            set WGL_STRUCTURE_UNITS[WGL_STRUCTURE_COUNT] = structure
            set WGL_STRUCTURE_X[WGL_STRUCTURE_COUNT] = GetUnitX(structure)
            set WGL_STRUCTURE_Y[WGL_STRUCTURE_COUNT] = GetUnitY(structure)
            set WGL_STRUCTURE_RADIUS[WGL_STRUCTURE_COUNT] = structureRadius
            set WGL_STRUCTURE_COUNT = WGL_STRUCTURE_COUNT + 1
        endif
    endloop
    call DestroyBoolExpr(condition)
    call RemoveRect(area)
    call DestroyGroup(structures)
    set structure = null
    set area = null
    set condition = null
    set structures = null
endfunction

function WGL_StructureBlocksPoint takes real x, real y returns boolean
    local integer index = 0
    local real dx
    local real dy
    local real radius
    loop
        exitwhen index >= WGL_STRUCTURE_COUNT
        set dx = x - WGL_STRUCTURE_X[index]
        set dy = y - WGL_STRUCTURE_Y[index]
        set radius = WGL_STRUCTURE_RADIUS[index]
        if dx * dx + dy * dy <= radius * radius then
            return true
        endif
        set index = index + 1
    endloop
    return false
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
    local string animation = ""
    if u == null or GetUnitTypeId(u) == 0 then
        return "spell"
    endif
    set unitType = GetUnitTypeId(u)
    set skinType = BlzGetUnitSkin(u)
    if skinType != 0 and HaveSavedString(WGL_DUMMY_HT, skinType, 2) then
        set animation = LoadStr(WGL_DUMMY_HT, skinType, 2)
    elseif HaveSavedString(WGL_DUMMY_HT, unitType, 2) then
        set animation = LoadStr(WGL_DUMMY_HT, unitType, 2)
    endif
    if animation == "" then
        return "spell"
    endif
    if WGL_UsesAlternateAnimations(u) then
        return animation + " alternate"
    endif
    return animation
endfunction

function WGL_PlayChargeCastAnimation takes unit caster, integer timerId returns nothing
    local string chargeAnimation
    if WGL_ITEM_ACTIVE then
        if caster == null or GetUnitTypeId(caster) == 0 then
            return
        endif
        set chargeAnimation = WGL_ChargeAnimationName(caster)
        call SetUnitAnimation(caster, chargeAnimation)
        if WGL_UsesAlternateAnimations(caster) then
            call QueueUnitAnimation(caster, "stand alternate")
        else
            call QueueUnitAnimation(caster, "stand")
        endif
        call SaveInteger(WGL_CHARGE_HT, timerId, 41, 1)
    endif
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
    local real x
    local real y
    local real clearance
    local real clearanceSquared
    local real cellX
    local real cellY
    local real dx
    local real dy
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
    local integer previousGuard = WGL_INTERNAL_ORDER_GUARD_UNIT
    set WGL_INTERNAL_ORDER_GUARD_UNIT = GetHandleId(caster)
    call IssueImmediateOrder(caster, "stop")
    set WGL_INTERNAL_ORDER_GUARD_UNIT = previousGuard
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
    return "自动"
endfunction

function WGL_PerfLevelName takes integer level returns string
    if level == WGL_PERF_LEVEL_DEFAULT then
        return "默认"
    endif
    if level == WGL_PERF_LEVEL_HIGH then
        return "高"
    endif
    return "低"
endfunction

function WGL_PerfApplyJobLevel takes integer level returns nothing
    if level < WGL_PERF_LEVEL_LOW then
        set level = WGL_PERF_LEVEL_LOW
    elseif level > WGL_PERF_LEVEL_HIGH then
        set level = WGL_PERF_LEVEL_HIGH
    endif
    if level == WGL_PERF_LEVEL_HIGH then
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

function WGL_FinishCharge takes timer t returns nothing
    local integer timerId = GetHandleId(t)
    local integer unitId = LoadInteger(WGL_CHARGE_HT, timerId, 10)
    local integer abilityId = LoadInteger(WGL_CHARGE_HT, timerId, 12)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local group hitGroup = LoadGroupHandle(WGL_CHARGE_HT, timerId, 1)
    local effect chargeEffect = LoadEffectHandle(WGL_CHARGE_HT, timerId, 9)
    local real cooldownRemaining
    local real cooldownDuration
    local boolean sealedCharge = LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0
    if unitId != 0 then
        if LoadTimerHandle(WGL_CASTER_HT, unitId, 0) == t then
            call WGL_SetChargeState(caster, WGL_CHARGE_STATE_NONE)
            call FlushChildHashtable(WGL_CASTER_HT, unitId)
        endif
    endif
    if caster != null and GetUnitTypeId(caster) != 0 then
        call WGL_ReleaseChargeUnit(t)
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
    call WGL_CancelChargeRuntimeWatchdog(timerId)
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

function WGL_RoutePointClear takes real x, real y returns boolean
    if not WGL_TerrainPointClear(x, y) then
        return false
    endif
    if WGL_TreeBlocksPoint(x, y) then
        return false
    endif
    return not WGL_StructureBlocksPoint(x, y)
endfunction

function WGL_RouteGridCellClear takes integer gridX, integer gridY returns boolean
    local real x = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    local real y = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    return WGL_RoutePointClear(x, y)
endfunction

function WGL_RouteSegmentClear takes real x1, real y1, real x2, real y2 returns boolean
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
        return WGL_RoutePointClear(x1, y1)
    endif
    if not WGL_TreeSegmentClear(x1, y1, x2, y2) then
        return false
    endif
    if not WGL_RoutePointClear(x1, y1) or not WGL_RoutePointClear(x2, y2) then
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
            if stepX != 0 and not WGL_RouteGridCellClear(gridX + stepX, gridY) then
                return false
            endif
            if stepY != 0 and not WGL_RouteGridCellClear(gridX, gridY + stepY) then
                return false
            endif
            set gridX = gridX + stepX
            set gridY = gridY + stepY
            set tMaxX = tMaxX + tDeltaX
            set tMaxY = tMaxY + tDeltaY
        endif
        if not WGL_RouteGridCellClear(gridX, gridY) then
            return false
        endif
        set index = index + 1
    endloop
    return false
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

function WGL_PathMarkStructures takes nothing returns nothing
    local integer structureIndex = 0
    local integer minGridX
    local integer maxGridX
    local integer minGridY
    local integer maxGridY
    local integer gridX
    local integer gridY
    local integer idx
    local real radius
    local real dx
    local real dy
    local real worldX
    local real worldY
    loop
        exitwhen structureIndex >= WGL_STRUCTURE_COUNT
        set radius = WGL_STRUCTURE_RADIUS[structureIndex]
        set minGridX = WGL_PathFloor((WGL_STRUCTURE_X[structureIndex] - radius) / I2R(WGL_PATH_CELL_SIZE))
        set maxGridX = WGL_PathFloor((WGL_STRUCTURE_X[structureIndex] + radius) / I2R(WGL_PATH_CELL_SIZE))
        set minGridY = WGL_PathFloor((WGL_STRUCTURE_Y[structureIndex] - radius) / I2R(WGL_PATH_CELL_SIZE))
        set maxGridY = WGL_PathFloor((WGL_STRUCTURE_Y[structureIndex] + radius) / I2R(WGL_PATH_CELL_SIZE))
        if minGridX < WGL_PATH_MIN_X then
            set minGridX = WGL_PATH_MIN_X
        endif
        if maxGridX >= WGL_PATH_MIN_X + WGL_PATH_WIDTH then
            set maxGridX = WGL_PATH_MIN_X + WGL_PATH_WIDTH - 1
        endif
        if minGridY < WGL_PATH_MIN_Y then
            set minGridY = WGL_PATH_MIN_Y
        endif
        if maxGridY >= WGL_PATH_MIN_Y + WGL_PATH_HEIGHT then
            set maxGridY = WGL_PATH_MIN_Y + WGL_PATH_HEIGHT - 1
        endif
        set gridY = minGridY
        loop
            exitwhen gridY > maxGridY
            set gridX = minGridX
            loop
                exitwhen gridX > maxGridX
                set idx = WGL_PathIndex(gridX, gridY)
                if WGL_PATH_PASSABLE[idx] == -1 then
                    set worldX = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
                    set worldY = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
                    set dx = worldX - WGL_STRUCTURE_X[structureIndex]
                    set dy = worldY - WGL_STRUCTURE_Y[structureIndex]
                    if dx * dx + dy * dy <= radius * radius then
                        set WGL_PATH_PASSABLE[idx] = 0
                    endif
                endif
                set gridX = gridX + 1
            endloop
            set gridY = gridY + 1
        endloop
        set structureIndex = structureIndex + 1
    endloop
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
    if WGL_PATH_PASSABLE[idx] >= 0 then
        return WGL_PATH_PASSABLE[idx] == 1
    endif
    set worldX = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set worldY = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    if WGL_TerrainPointClear(worldX, worldY) and not WGL_TreeBlocksPoint(worldX, worldY) then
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
            if WGL_StructureMoveRatio(null, startX, startY, nextCenterX, nextCenterY) >= 1.0 and nextDistanceSq < preferredDistanceSq then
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
    if WGL_PATH_FALLBACK_GOAL_CELLS <= 0 then
        return
    endif
    if dx * dx + dy * dy > WGL_PATH_FALLBACK_GOAL_CELLS * WGL_PATH_FALLBACK_GOAL_CELLS then
        return
    endif
    set worldX = I2R(gridX * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    set worldY = I2R(gridY * WGL_PATH_CELL_SIZE) + I2R(WGL_PATH_CELL_SIZE) * 0.5
    if GetTerrainCliffLevel(worldX, worldY) != WGL_ASTAR_CLICK_LAYER then
        return
    endif
    set clickDx = worldX - WGL_ASTAR_CLICK_X
    set clickDy = worldY - WGL_ASTAR_CLICK_Y
    set distanceSq = clickDx * clickDx + clickDy * clickDy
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
    if WGL_PLAN_OWNER == 2 then
        return explored >= WGL_PATH_RETRY_FALLBACK_EARLY_NODES
    endif
    if WGL_PLAN_OWNER == 3 then
        return explored >= WGL_PATH_FALLBACK_EARLY_NODES
    endif
    return false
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

// Resumable A*: Begin selects a fixed goal and initializes state, Step expands
// at most sliceNodes, and Finalize reconstructs waypoints after the goal is found.
function WGL_AStarBeginExact takes real startX, real startY, real targetX, real targetY, integer boundMargin, integer snapRadius, integer maxNodes returns nothing
    local integer startGridX = WGL_PathFloor(startX / I2R(WGL_PATH_CELL_SIZE))
    local integer startGridY = WGL_PathFloor(startY / I2R(WGL_PATH_CELL_SIZE))
    local integer goalGridX = WGL_PathFloor(targetX / I2R(WGL_PATH_CELL_SIZE))
    local integer goalGridY = WGL_PathFloor(targetY / I2R(WGL_PATH_CELL_SIZE))
    local integer minX
    local integer maxX
    local integer minY
    local integer maxY
    local real segmentDistance
    local boolean targetTerrainBlocked
    set WGL_ASTAR_STATUS = 0
    set WGL_ASTAR_EXPLORED = 0
    set WGL_ASTAR_MAX_NODES = maxNodes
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
    if snapRadius > boundMargin then
        set boundMargin = snapRadius
    endif
    if startGridX < goalGridX then
        set minX = startGridX - boundMargin
        set maxX = goalGridX + boundMargin
    else
        set minX = goalGridX - boundMargin
        set maxX = startGridX + boundMargin
    endif
    if startGridY < goalGridY then
        set minY = startGridY - boundMargin
        set maxY = goalGridY + boundMargin
    else
        set minY = goalGridY - boundMargin
        set maxY = startGridY + boundMargin
    endif
    set WGL_PATH_MIN_X = minX
    set WGL_PATH_MIN_Y = minY
    set WGL_PATH_WIDTH = maxX - minX + 1
    set WGL_PATH_HEIGHT = maxY - minY + 1
    if WGL_PATH_WIDTH * WGL_PATH_HEIGHT > WGL_PATH_MAX_CELLS then
        set WGL_PATH_FAILURE = 2
        set WGL_ASTAR_STATUS = 2
        return
    endif
    set WGL_ASTAR_INIT_INDEX = 0
    set WGL_ASTAR_INIT_COUNT = WGL_PATH_WIDTH * WGL_PATH_HEIGHT
    set WGL_ASTAR_STATUS = 5
endfunction

function WGL_AStarFinishInitialization takes nothing returns nothing
    local integer goalGridX = WGL_ASTAR_GOAL_GRID_X
    local integer goalGridY = WGL_ASTAR_GOAL_GRID_Y
    local integer startGridX = WGL_ASTAR_START_GRID_X
    local integer startGridY = WGL_ASTAR_START_GRID_Y
    local integer snapRadius = WGL_ASTAR_REQUEST_SNAP_RADIUS
    local integer startNode = -1
    local integer goalNode
    call WGL_PathMarkStructures()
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
    set WGL_PATH_GOAL_X = goalGridX
    set WGL_PATH_GOAL_Y = goalGridY
    set goalNode = WGL_PathIndex(goalGridX, goalGridY)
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
    set WGL_ASTAR_START_NODE = startNode
    set WGL_ASTAR_GOAL_NODE = goalNode
    set WGL_PATH_HEAP_SIZE = 0
    set WGL_PATH_G[startNode] = 0
    set WGL_PATH_PARENT[startNode] = -1
    set WGL_PATH_STATE[startNode] = 1
    call WGL_PathHeapPush(startNode, WGL_AStarHeuristic(startGridX, startGridY))
    set WGL_ASTAR_STATUS = 0
endfunction

function WGL_AStarInitializeStep takes integer sliceCells returns integer
    local integer index = WGL_ASTAR_INIT_INDEX
    local integer endIndex
    if WGL_ASTAR_STATUS != 5 then
        return WGL_ASTAR_STATUS
    endif
    set endIndex = index + sliceCells
    if endIndex > WGL_ASTAR_INIT_COUNT then
        set endIndex = WGL_ASTAR_INIT_COUNT
    endif
    loop
        exitwhen index >= endIndex
        set WGL_PATH_G[index] = 999999
        set WGL_PATH_PARENT[index] = -1
        set WGL_PATH_STATE[index] = 0
        set WGL_PATH_PASSABLE[index] = -1
        set index = index + 1
    endloop
    set WGL_ASTAR_INIT_INDEX = index
    if index >= WGL_ASTAR_INIT_COUNT then
        call WGL_AStarFinishInitialization()
    endif
    return WGL_ASTAR_STATUS
endfunction

function WGL_AStarStepExact takes integer sliceNodes returns integer
    local integer steps = 0
    local integer explored = WGL_ASTAR_EXPLORED
    local integer current
    local integer currentX
    local integer currentY
    local integer nextIndex
    local integer nextX
    local integer nextY
    local integer tentative
    local integer direction
    local integer dirX
    local integer dirY
    local integer dirCost
    local boolean found = false
    local boolean cornerBlocked
    local boolean passEast
    local boolean passWest
    local boolean passNorth
    local boolean passSouth
    local boolean neighborPassable
    if WGL_ASTAR_STATUS != 0 then
        return WGL_ASTAR_STATUS
    endif
    loop
        exitwhen steps >= sliceNodes or WGL_PATH_HEAP_SIZE <= 0 or explored >= WGL_ASTAR_MAX_NODES or found
        set current = WGL_PathHeapPop()
        set steps = steps + 1
        if WGL_PATH_STATE[current] != 2 then
            set WGL_PATH_STATE[current] = 2
            set currentX = ModuloInteger(current, WGL_PATH_WIDTH) + WGL_PATH_MIN_X
            set currentY = current / WGL_PATH_WIDTH + WGL_PATH_MIN_Y
            call WGL_AStarTrackFallback(currentX, currentY)
            if current == WGL_ASTAR_GOAL_NODE then
                set found = true
            else
                set explored = explored + 1
                set passEast = WGL_PathCellPassable(currentX + 1, currentY)
                set passWest = WGL_PathCellPassable(currentX - 1, currentY)
                set passNorth = WGL_PathCellPassable(currentX, currentY + 1)
                set passSouth = WGL_PathCellPassable(currentX, currentY - 1)
                set direction = 0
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
                        set neighborPassable = WGL_PathCellPassable(nextX, nextY)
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
    set index = 0
    loop
        exitwhen index >= count
        set WGL_PATH_G[index] = 999999
        set WGL_PATH_PARENT[index] = -1
        set WGL_PATH_STATE[index] = 0
        set WGL_PATH_PASSABLE[index] = -1
        set index = index + 1
    endloop
    call WGL_AStarInitDirections()
    call WGL_PathMarkStructures()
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
        return true
    endif
    set playerId = GetPlayerId(GetOwningPlayer(u))
    if playerId < 0 or playerId >= WGL_MAX_PLAYERS then
        return true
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
        set WGL_TREE_BREAKING[i] = true
        set WGL_PHANTOM_ENABLED[i] = true
        set WGL_STOP_AT_TARGET[i] = true
        set WGL_PERF_MODES[i] = WGL_PERF_MODE_AUTO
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
    else
        call DisplayTextToPlayer(p, 0, 0, "用法：wgl perf [auto|low|default|high]")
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
    return WGL_PERF_MODE_AUTO
endfunction

function WGL_RenderConfigDialog takes integer playerId returns nothing
    local dialog dlg = WGL_CONFIG_DIALOG[playerId]
    if dlg == null then
        return
    endif
    call DialogDisplay(Player(playerId), dlg, false)
    call DialogClear(dlg)
    call DialogSetMessage(dlg, "蛋刀冲锋设置｜地形：" + WGL_TerrainModeName(WGL_CONFIG_MODE_TEMP[playerId]) + "｜破树：" + WGL_ConfigBoolName(WGL_CONFIG_TREE_TEMP[playerId]) + "｜幻影：" + WGL_ConfigBoolName(WGL_CONFIG_PHANTOM_TEMP[playerId]) + "｜目标点停止：" + WGL_ConfigBoolName(WGL_CONFIG_STOP_TARGET_TEMP[playerId]) + "｜寻路性能：" + WGL_PerfModeName(WGL_CONFIG_PERF_TEMP[playerId]))
    set WGL_CONFIG_BTN_MODE[playerId] = DialogAddButton(dlg, "地形模式：" + WGL_TerrainModeName(WGL_CONFIG_MODE_TEMP[playerId]) + "（点击切换）", 0)
    set WGL_CONFIG_BTN_TREE[playerId] = DialogAddButton(dlg, "撞断树木：" + WGL_ConfigBoolName(WGL_CONFIG_TREE_TEMP[playerId]) + "（点击切换）", 0)
    set WGL_CONFIG_BTN_PHANTOM[playerId] = DialogAddButton(dlg, "冲锋幻影：" + WGL_ConfigBoolName(WGL_CONFIG_PHANTOM_TEMP[playerId]) + "（点击切换）", 0)
    set WGL_CONFIG_BTN_STOP_TARGET[playerId] = DialogAddButton(dlg, "到达目标点停止：" + WGL_ConfigBoolName(WGL_CONFIG_STOP_TARGET_TEMP[playerId]), 0)
    set WGL_CONFIG_BTN_PERF[playerId] = DialogAddButton(dlg, "寻路性能：" + WGL_PerfModeName(WGL_CONFIG_PERF_TEMP[playerId]) + "（点击切换）", 0)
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
    elseif clicked == WGL_CONFIG_BTN_CONFIRM[playerId] then
        set WGL_TERRAIN_MODES[playerId] = WGL_CONFIG_MODE_TEMP[playerId]
        set WGL_TREE_BREAKING[playerId] = WGL_CONFIG_TREE_TEMP[playerId]
        set WGL_PHANTOM_ENABLED[playerId] = WGL_CONFIG_PHANTOM_TEMP[playerId]
        set WGL_STOP_AT_TARGET[playerId] = WGL_CONFIG_STOP_TARGET_TEMP[playerId]
        set WGL_PERF_MODES[playerId] = WGL_CONFIG_PERF_TEMP[playerId]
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
    local real structureRatio
    local real treeRatio
    local boolean routeFinished = false
    local boolean blockedByStructure = false
    local boolean blockedByTree = false
    local boolean treeBreaking = LoadInteger(WGL_CHARGE_HT, timerId, 14) != 0
    local boolean treeEscape = LoadInteger(WGL_CHARGE_HT, timerId, 16) != 0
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
        if IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY) then
            call WGL_LogRouteStop(t, "STEP_BLOCKED", x, y)
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set structureRatio = 1.0
        if terrainMode != WGL_TERRAIN_MODE_THROUGH then
            set structureRatio = WGL_StructureMoveRatio(caster, previousX, previousY, x, y)
            if not treeBreaking then
                if treeEscape and not WGL_TreeBlocksPoint(previousX, previousY) then
                    set treeEscape = false
                    call SaveInteger(WGL_CHARGE_HT, timerId, 16, 0)
                endif
                if not treeEscape then
                    set treeRatio = WGL_TreeMoveRatio(caster, previousX, previousY, x, y)
                    if treeRatio < structureRatio then
                        set structureRatio = treeRatio
                        set blockedByTree = true
                    endif
                endif
            endif
        endif
        if structureRatio < 1.0 then
            set x = previousX + (x - previousX) * structureRatio
            set y = previousY + (y - previousY) * structureRatio
            set moveStep = moveStep * structureRatio
            if not blockedByTree then
                set blockedByStructure = true
            endif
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
        if not blockedByStructure and distanceToTarget <= moveStep + 0.001 then
            set waypointIndex = waypointIndex + 1
        endif
        call SaveInteger(WGL_CHARGE_HT, timerId, 17, waypointIndex)
        call SaveReal(WGL_CHARGE_HT, timerId, 19, movedDistance)
        if blockedByStructure or blockedByTree or waypointIndex >= waypointCount or movedDistance >= chargeDistance - 0.001 then
            set routeFinished = true
        endif
    else
        set x = startX + traveled * Cos(angle)
        set y = startY + traveled * Sin(angle)
        if treeBreaking then
            call WGL_BreakTreesOnPath(previousX, previousY, x, y)
        endif
        if terrainMode != WGL_TERRAIN_MODE_THROUGH and IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY) then
            call WGL_FinishCharge(t)
            set caster = null
            set hitGroup = null
            set t = null
            return
        endif
        set structureRatio = 1.0
        if terrainMode != WGL_TERRAIN_MODE_THROUGH then
            set structureRatio = WGL_StructureMoveRatio(caster, previousX, previousY, x, y)
            if not treeBreaking then
                if treeEscape and not WGL_TreeBlocksPoint(previousX, previousY) then
                    set treeEscape = false
                    call SaveInteger(WGL_CHARGE_HT, timerId, 16, 0)
                endif
                if not treeEscape then
                    set treeRatio = WGL_TreeMoveRatio(caster, previousX, previousY, x, y)
                    if treeRatio < structureRatio then
                        set structureRatio = treeRatio
                        set blockedByTree = true
                    endif
                endif
            endif
        endif
        if structureRatio < 1.0 then
            set x = previousX + (x - previousX) * structureRatio
            set y = previousY + (y - previousY) * structureRatio
            if not blockedByTree then
                set blockedByStructure = true
            endif
        endif
    endif
    call SetUnitX(caster, x)
    call SetUnitY(caster, y)
    call WGL_CreateAfterimage(caster, x, y)
    if WGL_CHARGE_CANDIDATE_GROUP == null then
        set WGL_CHARGE_CANDIDATE_GROUP = CreateGroup()
    else
        call GroupClear(WGL_CHARGE_CANDIDATE_GROUP)
    endif
    call GroupEnumUnitsInRange(WGL_CHARGE_CANDIDATE_GROUP, x, y, WGL_CHARGE_RADIUS, null)
    loop
        set victim = FirstOfGroup(WGL_CHARGE_CANDIDATE_GROUP)
        exitwhen victim == null
        call GroupRemoveUnit(WGL_CHARGE_CANDIDATE_GROUP, victim)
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
    call SaveInteger(WGL_CHARGE_HT, timerId, 2, step)
    if WGL_IsRouteMode(terrainMode) then
        if routeFinished then
            if blockedByTree then
                call WGL_LogRouteStop(t, "TREE_BLOCKED", x, y)
            elseif blockedByStructure then
                call WGL_LogRouteStop(t, "STRUCTURE_BLOCKED", x, y)
            elseif waypointIndex >= waypointCount then
                call WGL_LogRouteStop(t, "WAYPOINTS_DONE", x, y)
            else
                call WGL_LogRouteStop(t, "DISTANCE_BUDGET", x, y)
            endif
            call WGL_FinishCharge(t)
        endif
    elseif traveled >= chargeDistance or blockedByStructure or blockedByTree then
        call WGL_FinishCharge(t)
    endif
    set victim = null
    set caster = null
    set hitGroup = null
    set t = null
endfunction

function WGL_BeginChargeMove takes unit caster, integer timerId returns nothing
    local effect chargeEffect
    call SetUnitPathing(caster, false)
    set chargeEffect = AddSpecialEffectTarget("Abilities\\Spells\\Human\\ValiantCharge\\ValiantCharge.mdl", caster, "origin")
    call SaveEffectHandle(WGL_CHARGE_HT, timerId, 9, chargeEffect)
    set chargeEffect = null
    call WGL_CreateAfterimage(caster, GetUnitX(caster), GetUnitY(caster))
endfunction

function WGL_BeginChargeTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit caster = LoadUnitHandle(WGL_CHARGE_HT, timerId, 0)
    local boolean sealedCharge = LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0
    local integer facingStepCount = LoadInteger(WGL_CHARGE_HT, timerId, 39)
    local integer facingStepIndex
    local real startFacingAngle
    local real facingDelta
    local real facingStepInterval
    local real facingAngle
    if caster == null or GetUnitTypeId(caster) == 0 or GetWidgetLife(caster) <= 0.405 or not IsUnitPaused(caster) or IsUnitType(caster, UNIT_TYPE_STUNNED) then
        if caster != null and IsUnitType(caster, UNIT_TYPE_STUNNED) then
            call WGL_LogRouteStop(t, "BEFORE_MOVE_STUNNED", 0.0, 0.0)
        else
            call WGL_LogRouteStop(t, "INTERRUPTED_BEFORE_MOVE", 0.0, 0.0)
        endif
        call WGL_FinishCharge(t)
        set caster = null
        set t = null
        return
    endif
    if sealedCharge and not WGL_HasSealedWarglaive(caster) then
        call WGL_LogRouteStop(t, "ITEM_LOST_BEFORE_MOVE", GetUnitX(caster), GetUnitY(caster))
        call WGL_FinishCharge(t)
        set caster = null
        set t = null
        return
    endif
    if facingStepCount > 1 then
        set facingStepIndex = LoadInteger(WGL_CHARGE_HT, timerId, 38) + 1
        set startFacingAngle = LoadReal(WGL_CHARGE_HT, timerId, 35)
        set facingDelta = LoadReal(WGL_CHARGE_HT, timerId, 36)
        set facingAngle = startFacingAngle + facingDelta * I2R(facingStepIndex) / I2R(facingStepCount)
        call BlzSetUnitFacingEx(caster, facingAngle * bj_RADTODEG)
        call SaveInteger(WGL_CHARGE_HT, timerId, 38, facingStepIndex)
        if facingStepIndex < facingStepCount then
            set facingStepInterval = LoadReal(WGL_CHARGE_HT, timerId, 37)
            call TimerStart(t, facingStepInterval, false, function WGL_BeginChargeTick)
            set caster = null
            set t = null
            return
        endif
    endif
    call SaveInteger(WGL_CHARGE_HT, timerId, 42, WGL_CHARGE_STATE_CHARGING)
    call WGL_SetChargeState(caster, WGL_CHARGE_STATE_CHARGING)
    if LoadInteger(WGL_CHARGE_HT, timerId, 44) != 0 then
        call PauseUnit(caster, false)
        call SaveInteger(WGL_CHARGE_HT, timerId, 44, 0)
    endif
    call WGL_IssueChargeInternalStop(caster)
    call WGL_BeginChargeMove(caster, timerId)
    call TimerStart(t, WGL_CHARGE_INTERVAL, true, function WGL_ChargeTick)
    set caster = null
    set t = null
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
        call WGL_LoadTreeBlocks(caster, startX, startY, WGL_CHARGE_STEP)
    endif
    call WGL_LoadStructures(caster, startX, startY, WGL_CHARGE_STEP + WGL_STRUCTURE_SCAN_RADIUS)
    if distance < 1.0 then
        set directionX = Cos(GetUnitFacing(caster) * bj_DEGTORAD)
        set directionY = Sin(GetUnitFacing(caster) * bj_DEGTORAD)
    else
        set directionX = dx / distance
        set directionY = dy / distance
    endif
    return WGL_RouteSegmentClear(startX, startY, startX + directionX * WGL_CHARGE_STEP, startY + directionY * WGL_CHARGE_STEP)
endfunction

function WGL_ChargeFacingDelta takes real startAngle, real targetAngle, real clickAngle returns real
    local real delta = Atan2(Sin(targetAngle - startAngle), Cos(targetAngle - startAngle))
    local real clickDelta = Atan2(Sin(clickAngle - startAngle), Cos(clickAngle - startAngle))
    if RAbsBJ(delta) > 2.95 then
        if clickDelta > 0.0 and delta < 0.0 then
            set delta = delta + 6.2831853072
        elseif clickDelta < 0.0 and delta > 0.0 then
            set delta = delta - 6.2831853072
        endif
    endif
    return delta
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
    local real leadIn
    local integer pathWaypointCount
    local integer waypointIndex
    local real initialFacingAngle
    local real startFacingAngle
    local real facingDelta
    local real facingStepInterval
    local real clickAngle
    local integer facingStepCount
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
    set leadIn = RMaxBJ(WGL_CHARGE_MIN_CAST_TIME, WGL_CHARGE_CAST_WINDOW - movementDuration)
    set startFacingAngle = GetUnitFacing(caster) * bj_DEGTORAD
    set facingDelta = 0.0
    set facingStepInterval = leadIn
    set facingStepCount = 1
    if WGL_IsRouteMode(terrainMode) and pathWaypointCount > 0 and leadIn > 0.0 then
        set facingStepCount = R2I(leadIn / WGL_CHARGE_INTERVAL + 0.999)
        if facingStepCount < 1 then
            set facingStepCount = 1
        endif
        set clickAngle = LoadReal(WGL_CHARGE_HT, timerId, 5)
        set facingDelta = WGL_ChargeFacingDelta(startFacingAngle, initialFacingAngle, clickAngle)
        if RAbsBJ(facingDelta) <= 0.01 then
            set facingStepCount = 1
        else
            set facingStepInterval = leadIn / I2R(facingStepCount)
        endif
    endif
    if sealedCharge then
        set cooldownDuration = WGL_SEALED_CHARGE_COOLDOWN
    else
        set cooldownDuration = WGL_CHARGE_COOLDOWN
    endif
    if facingStepCount <= 1 then
        call BlzSetUnitFacingEx(caster, initialFacingAngle * bj_RADTODEG)
    endif
    if LoadInteger(WGL_CHARGE_HT, timerId, 41) == 0 then
        call WGL_PlayChargeCastAnimation(caster, timerId)
    endif
    call BlzStartUnitAbilityCooldown(caster, abilityId, cooldownDuration)
    call SaveReal(WGL_CHARGE_HT, timerId, 25, initialFacingAngle)
    call SaveReal(WGL_CHARGE_HT, timerId, 26, initialFacingAngle)
    call SaveInteger(WGL_CHARGE_HT, timerId, 27, -1)
    call SaveReal(WGL_CHARGE_HT, timerId, 35, startFacingAngle)
    call SaveReal(WGL_CHARGE_HT, timerId, 36, facingDelta)
    call SaveReal(WGL_CHARGE_HT, timerId, 37, facingStepInterval)
    call SaveInteger(WGL_CHARGE_HT, timerId, 38, 0)
    call SaveInteger(WGL_CHARGE_HT, timerId, 39, facingStepCount)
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
    call TimerStart(runtimeWatchdog, leadIn + movementDuration + WGL_CHARGE_RUNTIME_WATCHDOG_MARGIN, false, function WGL_ChargeRuntimeWatchdog)
    set runtimeWatchdog = null
    call WGL_CancelChargePlanWatchdog(timerId)
    if leadIn > 0.0 then
        if facingStepCount > 1 then
            call TimerStart(t, facingStepInterval, false, function WGL_BeginChargeTick)
        else
            call TimerStart(t, leadIn, false, function WGL_BeginChargeTick)
        endif
    else
        call SaveInteger(WGL_CHARGE_HT, timerId, 42, WGL_CHARGE_STATE_CHARGING)
        call WGL_SetChargeState(caster, WGL_CHARGE_STATE_CHARGING)
        if LoadInteger(WGL_CHARGE_HT, timerId, 44) != 0 then
            call PauseUnit(caster, false)
            call SaveInteger(WGL_CHARGE_HT, timerId, 44, 0)
        endif
        call WGL_IssueChargeInternalStop(caster)
        call WGL_BeginChargeMove(caster, timerId)
        call TimerStart(t, WGL_CHARGE_INTERVAL, true, function WGL_ChargeTick)
    endif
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
    local boolean activePlan = false
    if chargeTimer != null then
        set activePlan = WGL_ROUTE_ACTIVE_JOB == chargeTimer
        if activePlan then
            call WGL_RouteJobCancel(chargeTimer)
            call WGL_PerfFinishJob(false)
        endif
        call WGL_RoutePrepareStraightFallback(chargeTimer, "TIMEOUT")
        call RemoveSavedHandle(WGL_CHARGE_HT, GetHandleId(chargeTimer), 28)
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
            call WGL_PlayChargeCastAnimation(caster, timerId)
            set watchdog = LoadTimerHandle(WGL_CHARGE_HT, timerId, 28)
            if watchdog != null then
                call TimerStart(watchdog, WGL_CHARGE_PLAN_WATCHDOG_DELAY, false, function WGL_ChargePlanWatchdog)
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
    call WGL_LoadStructures(caster, startX, startY, planningDistance + WGL_STRUCTURE_SCAN_RADIUS)
    call WGL_RouteResetPath()
    set WGL_ROUTE_STAGE1_FAILURE = 0
    set WGL_ROUTE_STAGE1_EXPLORED = 0
    set WGL_ROUTE_STAGE1_MAX_NODES = 0
    set WGL_ROUTE_STAGE1_MARGIN = 0
    set WGL_ROUTE_STAGE1_MIN_X = 0
    set WGL_ROUTE_STAGE1_MIN_Y = 0
    set WGL_ROUTE_STAGE1_WIDTH = 0
    set WGL_ROUTE_STAGE1_HEIGHT = 0
    set WGL_ROUTE_STAGE1_RETRY = 0
    set WGL_PATH_FAILURE = 0
    set WGL_PATH_EXPLORED = 0
    set WGL_PATH_WAYPOINT_COUNT = 0
    set WGL_PATH_LENGTH = 0.0
    if WGL_ROUTE_DEBUG then
        set chargeAnimation = WGL_ChargeAnimationName(caster)
        call WGL_LogRoute("event=PLAN sealed=" + WGL_DebugBool(LoadInteger(WGL_CHARGE_HT, timerId, 11) != 0) + " ability=" + I2S(LoadInteger(WGL_CHARGE_HT, timerId, 12)) + " anim=" + chargeAnimation + " agi=" + I2S(GetHeroAgi(caster, true)) + " mode=" + WGL_TerrainModeName(terrainMode) + " distance=" + R2S(chargeDistance) + " planning=" + R2S(planningDistance) + " click=" + R2S(targetX) + "," + R2S(targetY) + " clickDistance=" + R2S(clickDistance) + " clickBlocked=" + WGL_DebugBool(clickBlocked) + " start=" + R2S(startX) + "," + R2S(startY) + " direction=" + R2S(angle) + " unitFacing=" + R2S(GetUnitFacing(caster)) + " treeBreaking=" + WGL_DebugBool(treeBreaking) + " treeCells=" + I2S(WGL_TREE_BLOCK_CELLS))
    endif
    if clickDistance >= 1.0 and clickDistance <= planningDistance + 0.5 then
        set WGL_ROUTE_STAGE1_MARGIN = WGL_PATH_BOUND_MARGIN
        set nodeLimit = WGL_PathBudgetedLimit(WGL_PATH_MAX_NODES)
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
            call WGL_AStarBeginExact(startX, startY, targetX, targetY, WGL_PATH_BOUND_MARGIN, WGL_PATH_GOAL_SNAP_CELLS, nodeLimit)
            set WGL_PLAN_OWNER = 1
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
    if WGL_ASTAR_STATUS == 0 then
        return false
    endif
    if WGL_ASTAR_STATUS == 3 then
        set result = WGL_AStarFinalizeExact()
    elseif WGL_ASTAR_STATUS == 4 then
        set result = WGL_AStarUseReachableFallback()
    elseif WGL_ASTAR_STATUS == 1 then
        set result = WGL_PATH_WAYPOINT_COUNT
    else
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
    local integer nodeLimit
    local real dx
    local real dy
    local real effectiveDistance
    if WGL_PLAN_OWNER == 1 and result <= 0 and (failure == 3 or failure == 5 or failure == 9) and WGL_ROUTE_PLAN_NODES_LEFT >= 64 then
        set WGL_ROUTE_STAGE1_RETRY = 1
        set WGL_ROUTE_STAGE1_MARGIN = WGL_PATH_RETRY_BOUND_MARGIN
        set nodeLimit = WGL_PathBudgetedLimit(WGL_PATH_RETRY_MAX_NODES)
        set WGL_ROUTE_STAGE1_MAX_NODES = nodeLimit
        call WGL_LogRoute("event=STAGE1_RETRY tier=1 margin=" + I2S(WGL_PATH_RETRY_BOUND_MARGIN) + " maxNodes=" + I2S(nodeLimit))
        call WGL_AStarBeginExact(WGL_PLAN_START_X, WGL_PLAN_START_Y, WGL_PLAN_TARGET_X, WGL_PLAN_TARGET_Y, WGL_PATH_RETRY_BOUND_MARGIN, WGL_PATH_RETRY_GOAL_SNAP_CELLS, nodeLimit)
        set WGL_PLAN_OWNER = 2
        set WGL_ROUTE_JOB_PHASE = 2
        return
    endif
    if WGL_PLAN_OWNER == 2 and result <= 0 and (failure == 3 or failure == 5 or failure == 9) and WGL_ROUTE_PLAN_NODES_LEFT >= 64 then
        set WGL_ROUTE_STAGE1_RETRY = 2
        set WGL_ROUTE_STAGE1_MARGIN = WGL_PATH_RETRY2_BOUND_MARGIN
        set nodeLimit = WGL_PathBudgetedLimit(WGL_PATH_RETRY2_MAX_NODES)
        set WGL_ROUTE_STAGE1_MAX_NODES = nodeLimit
        call WGL_LogRoute("event=STAGE1_RETRY tier=2 margin=" + I2S(WGL_PATH_RETRY2_BOUND_MARGIN) + " maxNodes=" + I2S(nodeLimit))
        call WGL_AStarBeginExact(WGL_PLAN_START_X, WGL_PLAN_START_Y, WGL_PLAN_TARGET_X, WGL_PLAN_TARGET_Y, WGL_PATH_RETRY2_BOUND_MARGIN, WGL_PATH_RETRY_GOAL_SNAP_CELLS, nodeLimit)
        set WGL_PLAN_OWNER = 3
        set WGL_ROUTE_JOB_PHASE = 2
        return
    endif
    if result <= 0 and WGL_PLAN_OWNER == 3 and (failure == 5 or failure == 9) then
        set result = WGL_AStarUseReachableFallback()
        if result > 0 then
            set failure = 0
        endif
    endif
    set WGL_ROUTE_STAGE1_FAILURE = failure
    set WGL_ROUTE_STAGE1_EXPLORED = explored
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
        call WGL_LogRoute("event=STAGE1_BASE result=" + I2S(result) + " failure=" + I2S(failure) + " explored=" + I2S(explored) + " retry=" + I2S(WGL_ROUTE_STAGE1_RETRY) + " nodesLeft=" + I2S(WGL_ROUTE_PLAN_NODES_LEFT) + " snap=" + I2S(WGL_ASTAR_SNAP_RADIUS) + " length=" + R2S(WGL_PATH_LENGTH))
    endif
    set WGL_ROUTE_JOB_PHASE = 6
endfunction

function WGL_RouteStage1Done takes nothing returns nothing
    if WGL_PLAN_PATH_COUNT > 0 then
        set WGL_PATH_WAYPOINT_COUNT = WGL_PLAN_PATH_COUNT
        set WGL_PATH_LENGTH = WGL_PLAN_PATH_LENGTH
        call WGL_RouteAppendPlan()
        set WGL_PLAN_PATH_TO_TARGET = true
        if WGL_PLAN_PATH_LENGTH <= WGL_PLAN_CHARGE_DISTANCE + 0.5 then
            set WGL_PLAN_PASSED_TARGET = true
        else
            set WGL_PLAN_PASSED_TARGET = false
            call WGL_RouteTruncatePath(WGL_PLAN_CHARGE_DISTANCE)
        endif
    else
        set WGL_PATH_WAYPOINT_COUNT = 0
        set WGL_PLAN_PATH_TO_TARGET = false
        set WGL_PLAN_PASSED_TARGET = false
    endif
    if WGL_ROUTE_DEBUG then
        call WGL_LogRoute("event=STAGE1 sealed=" + WGL_DebugBool(LoadInteger(WGL_CHARGE_HT, GetHandleId(WGL_ROUTE_ACTIVE_JOB), 11) != 0) + " passesB=" + WGL_DebugBool(WGL_PLAN_PASSED_TARGET) + " snap=" + I2S(WGL_ASTAR_SNAP_RADIUS) + " click=" + R2S(WGL_PLAN_CLICK_X) + "," + R2S(WGL_PLAN_CLICK_Y) + " target=" + R2S(WGL_PLAN_TARGET_X) + "," + R2S(WGL_PLAN_TARGET_Y) + " clickDistance=" + R2S(WGL_PLAN_CLICK_DISTANCE) + " grid=" + I2S(WGL_ROUTE_STAGE1_MIN_X) + "," + I2S(WGL_ROUTE_STAGE1_MIN_Y) + " " + I2S(WGL_ROUTE_STAGE1_WIDTH) + "x" + I2S(WGL_ROUTE_STAGE1_HEIGHT) + " explored=" + I2S(WGL_ROUTE_STAGE1_EXPLORED) + " maxNodes=" + I2S(WGL_ROUTE_STAGE1_MAX_NODES) + " margin=" + I2S(WGL_ROUTE_STAGE1_MARGIN) + " retry=" + I2S(WGL_ROUTE_STAGE1_RETRY) + " failure=" + I2S(WGL_ROUTE_STAGE1_FAILURE) + " length=" + R2S(WGL_PLAN_PATH_LENGTH) + " waypoints=" + I2S(WGL_PLAN_PATH_COUNT))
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
    // 1 setup, 2 exact A* search, 3 retry/path handoff, 6 target commit,
    // 7 straight continuation check, 11 finalize.
    if WGL_ROUTE_ACTIVE_JOB == null then
        return
    endif
    if WGL_ROUTE_JOB_PHASE == 1 then
        call WGL_RouteJobSetup(WGL_ROUTE_ACTIVE_JOB)
    elseif WGL_ROUTE_JOB_PHASE == 2 then
        if WGL_ASTAR_STATUS == 5 then
            set WGL_ASTAR_STATUS = WGL_AStarInitializeStep(WGL_PATH_INIT_SLICE_CELLS)
        endif
        if WGL_ASTAR_STATUS == 0 then
            set WGL_ASTAR_STATUS = WGL_AStarStepExact(WGL_PATH_SLICE_NODES)
        endif
        if WGL_ROUTE_JOB_PHASE == 2 and WGL_ASTAR_STATUS != 5 then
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
        set chargeDamage = I2R(GetHeroAgi(caster, true)) * 3.0
        set chargeDistance = RMinBJ(WGL_CHARGE_MAX_DISTANCE, RMaxBJ(WGL_CHARGE_MIN_DISTANCE, WGL_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * WGL_CHARGE_AGI_MULT))
    endif
    set terrainMode = WGL_GetTerrainMode(caster)
    set stopAtTarget = WGL_StopsAtTarget(caster) and clickDistance > 0.5 and clickDistance <= chargeDistance + 0.5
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
    if caster == null or GetUnitTypeId(caster) == 0 then
        set caster = null
        return
    endif
    set unitId = GetHandleId(caster)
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
    set WGL_JUDGMENT_HT = InitHashtable()
    set WGL_JUDGMENT_CAST_HT = InitHashtable()
    set WGL_CAST_REGISTER_HT = InitHashtable()
    set WGL_COOLDOWN_CLOCK = CreateTimer()
    call TimerStart(WGL_COOLDOWN_CLOCK, 8640000.0, false, function WGL_CooldownClockTick)
    set WGL_FADE_TIMER = CreateTimer()
    call WGL_InitDummyTable()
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
