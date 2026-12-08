// ALAS_UNIT_INFO_V1

function ALUI_Message takes player p, string message returns nothing
    call DisplayTimedTextToPlayer(p, 0.0, 0.0, 8.0, "|cff66ccff[ALAS UnitInfo]|r " + message)
endfunction

function ALUI_IsValidUnit takes unit u returns boolean
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    if GetWidgetLife(u) <= 0.405 or IsUnitType(u, UNIT_TYPE_DEAD) then
        return false
    endif
    return true
endfunction

function ALUI_TriggerPlayerFor takes unit u returns player
    local player p = GetTriggerPlayer()
    if p == null and u != null then
        set p = GetOwningPlayer(u)
    endif
    return p
endfunction

function ALUI_HideMove takes player p returns nothing
    local texttag tt
    if p == null then
        return
    endif
    set tt = ALUI_MoveTag[GetPlayerId(p)]
    if tt != null and GetLocalPlayer() == p then
        call SetTextTagVisibility(tt, false)
    endif
    set tt = null
endfunction

function ALUI_HideRange takes player p returns nothing
    local effect fx
    if p == null then
        return
    endif
    set fx = ALUI_RangeEffect[GetPlayerId(p)]
    if fx != null and GetLocalPlayer() == p then
        call BlzSetSpecialEffectPosition(fx, ALUI_OffMapX, ALUI_OffMapY, 0.0)
        call BlzSetSpecialEffectAlpha(fx, 0)
    endif
    set fx = null
endfunction

function ALUI_GetAttackRange takes unit u returns real
    local real range0 = 0.0
    local real range1 = 0.0
    local real best
    if not ALUI_IsValidUnit(u) then
        return 0.0
    endif
    if BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 0) then
        set range0 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 0)
    endif
    if BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 1) then
        set range1 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 1)
    endif
    set best = range0
    if range1 > best then
        set best = range1
    endif
    if best <= ALUI_RangedThreshold then
        return 0.0
    endif
    return best
endfunction

function ALUI_ShowMove takes player p, unit u returns nothing
    local integer playerId
    local integer speed
    local texttag tt
    if p == null or not ALUI_IsValidUnit(u) then
        return
    endif
    if GetLocalPlayer() != p then
        return
    endif
    set playerId = GetPlayerId(p)
    set tt = ALUI_MoveTag[playerId]
    if tt == null then
        return
    endif
    set speed = R2I(GetUnitMoveSpeed(u) + 0.5)
    if speed != ALUI_LastMove[playerId] then
        set ALUI_LastMove[playerId] = speed
        call SetTextTagText(tt, "移速 " + I2S(speed), 0.023)
    endif
    call SetTextTagPosUnit(tt, u, 128.0)
    call SetTextTagVisibility(tt, true)
    set tt = null
endfunction

function ALUI_ShowRange takes player p, unit u, real attackRange returns nothing
    local effect fx
    local real scale
    local real x
    local real y
    local real z
    if p == null or not ALUI_IsValidUnit(u) or attackRange <= ALUI_RangedThreshold then
        call ALUI_HideRange(p)
        return
    endif
    if GetLocalPlayer() != p then
        return
    endif
    set fx = ALUI_RangeEffect[GetPlayerId(p)]
    if fx == null then
        return
    endif
    set scale = attackRange / ALUI_RingRadius
    set x = GetUnitX(u)
    set y = GetUnitY(u)
    call MoveLocation(ALUI_WorldLoc, x, y)
    set z = GetLocationZ(ALUI_WorldLoc) - ALUI_RingHeight * scale + 8.0
    call BlzSetSpecialEffectPosition(fx, x, y, z)
    call BlzSetSpecialEffectScale(fx, scale)
    if IsUnitEnemy(u, p) then
        call BlzSetSpecialEffectColor(fx, 255, 64, 64)
    else
        call BlzSetSpecialEffectColor(fx, 64, 255, 96)
    endif
    call BlzSetSpecialEffectAlpha(fx, 100)
    set fx = null
endfunction

function ALUI_RefreshPlayer takes player p returns nothing
    local integer playerId
    local unit u
    local real attackRange
    if p == null then
        return
    endif
    set playerId = GetPlayerId(p)
    set u = ALUI_Selected[playerId]
    if not ALUI_IsValidUnit(u) then
        set ALUI_Selected[playerId] = null
        call ALUI_HideMove(p)
        call ALUI_HideRange(p)
        return
    endif
    if not IsUnitSelected(u, p) then
        set ALUI_Selected[playerId] = null
        call ALUI_HideMove(p)
        call ALUI_HideRange(p)
        return
    endif
    if ALUI_MoveOn[playerId] then
        call ALUI_ShowMove(p, u)
    else
        call ALUI_HideMove(p)
    endif
    if ALUI_RangeOn[playerId] then
        set attackRange = ALUI_GetAttackRange(u)
        if attackRange > 0.0 then
            call ALUI_ShowRange(p, u, attackRange)
        else
            call ALUI_HideRange(p)
        endif
    else
        call ALUI_HideRange(p)
    endif
    set u = null
endfunction

function ALUI_SelectCurrent takes player p returns unit
    local group g = ALUI_ScanGroup
    local unit u
    if p == null then
        return null
    endif
    set u = ALUI_Selected[GetPlayerId(p)]
    if ALUI_IsValidUnit(u) then
        if IsUnitSelected(u, p) then
            return u
        endif
    endif
    call SyncSelections()
    call GroupClear(g)
    call GroupEnumUnitsSelected(g, p, null)
    set u = FirstOfGroup(g)
    call GroupClear(g)
    return u
endfunction

function ALUI_OnSelected takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local player p = ALUI_TriggerPlayerFor(u)
    if p == null or u == null then
        set u = null
        set p = null
        return
    endif
    set ALUI_Selected[GetPlayerId(p)] = u
    call ALUI_RefreshPlayer(p)
    set u = null
    set p = null
endfunction

function ALUI_OnDeselected takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local player p = ALUI_TriggerPlayerFor(u)
    local integer playerId
    if p == null or u == null then
        set u = null
        set p = null
        return
    endif
    set playerId = GetPlayerId(p)
    if ALUI_Selected[playerId] == u then
        set ALUI_Selected[playerId] = null
        call ALUI_HideMove(p)
        call ALUI_HideRange(p)
    endif
    set u = null
    set p = null
endfunction

function ALUI_OnChat takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local string command = StringCase(GetEventPlayerChatString(), false)
    local integer playerId
    local unit u
    if p == null then
        set p = null
        return
    endif
    set playerId = GetPlayerId(p)
    if command == "movespeed" then
        set ALUI_MoveOn[playerId] = not ALUI_MoveOn[playerId]
        set ALUI_Selected[playerId] = ALUI_SelectCurrent(p)
        if ALUI_MoveOn[playerId] then
            call ALUI_Message(p, "movespeed: ON")
        else
            set ALUI_LastMove[playerId] = -1
            call ALUI_Message(p, "movespeed: OFF")
        endif
        call ALUI_RefreshPlayer(p)
        set p = null
        return
    endif
    if command == "attackrange" then
        set ALUI_RangeOn[playerId] = not ALUI_RangeOn[playerId]
        set ALUI_Selected[playerId] = ALUI_SelectCurrent(p)
        if ALUI_RangeOn[playerId] then
            call ALUI_Message(p, "attackrange: ON")
        else
            call ALUI_Message(p, "attackrange: OFF")
        endif
        call ALUI_RefreshPlayer(p)
        set p = null
        return
    endif
    if command == "unitinfo" then
        call ALUI_Message(p, "movespeed 切换选中单位移速显示")
        call ALUI_Message(p, "attackrange 切换远程单位/建筑攻击范围圆")
        call ALUI_Message(p, "两个开关互相独立，均默认关闭")
    endif
    set p = null
endfunction

function ALUI_Tick takes nothing returns nothing
    local player localP = GetLocalPlayer()
    local integer playerId = GetPlayerId(localP)
    local unit u
    if not ALUI_MoveOn[playerId] and not ALUI_RangeOn[playerId] then
        return
    endif
    set u = ALUI_Selected[playerId]
    if not ALUI_IsValidUnit(u) then
        set ALUI_Selected[playerId] = null
        call ALUI_HideMove(localP)
        call ALUI_HideRange(localP)
        set localP = null
        set u = null
        return
    endif
    if not IsUnitSelected(u, localP) then
        set ALUI_Selected[playerId] = null
        call ALUI_HideMove(localP)
        call ALUI_HideRange(localP)
        set localP = null
        set u = null
        return
    endif
    call ALUI_RefreshPlayer(localP)
    set localP = null
    set u = null
endfunction

function ALUI_Init takes nothing returns nothing
    local integer i = 0
    local player p
    local texttag tt
    local effect fx
    local trigger t
    if ALUI_Inited then
        return
    endif
    set ALUI_ScanGroup = CreateGroup()
    set ALUI_WorldLoc = Location(0.0, 0.0)
    set ALUI_Timer = CreateTimer()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        set p = Player(i)
        set ALUI_MoveOn[i] = false
        set ALUI_RangeOn[i] = false
        set ALUI_Selected[i] = null
        set ALUI_LastMove[i] = -1
        set tt = CreateTextTag()
        set ALUI_MoveTag[i] = tt
        call SetTextTagText(tt, "移速", 0.023)
        call SetTextTagColor(tt, 96, 224, 255, 255)
        call SetTextTagVelocity(tt, 0.0, 0.0)
        call SetTextTagPermanent(tt, true)
        call SetTextTagVisibility(tt, false)
        set fx = AddSpecialEffect("UI\\Feedback\\SelectionCircle\\SelectionCircle.mdx", 0.0, 0.0)
        set ALUI_RangeEffect[i] = fx
        call BlzSetSpecialEffectPosition(fx, ALUI_OffMapX, ALUI_OffMapY, 0.0)
        call BlzSetSpecialEffectScale(fx, 0.001)
        call BlzSetSpecialEffectAlpha(fx, 0)
        set i = i + 1
    endloop

    set i = 0
    set t = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        set p = Player(i)
        call TriggerRegisterPlayerChatEvent(t, p, "movespeed", false)
        call TriggerRegisterPlayerChatEvent(t, p, "attackrange", false)
        call TriggerRegisterPlayerChatEvent(t, p, "unitinfo", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function ALUI_OnChat)

    set i = 0
    set t = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call TriggerRegisterPlayerUnitEvent(t, Player(i), EVENT_PLAYER_UNIT_SELECTED, null)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function ALUI_OnSelected)

    set i = 0
    set t = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call TriggerRegisterPlayerUnitEvent(t, Player(i), EVENT_PLAYER_UNIT_DESELECTED, null)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function ALUI_OnDeselected)

    call TimerStart(ALUI_Timer, 0.05, true, function ALUI_Tick)
    set ALUI_Inited = true
    set p = null
    set tt = null
    set fx = null
    set t = null
endfunction
