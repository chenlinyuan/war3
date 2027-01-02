function TT_IsLiveHero takes unit u returns boolean
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    return IsUnitType(u, UNIT_TYPE_HERO) and GetHeroLevel(u) > 0
endfunction

function TT_HasInventoryAbility takes unit u returns boolean
    return GetUnitAbilityLevel(u, 'AInv') > 0
endfunction

function TT_IsTalentHero takes unit u returns boolean
    local player p
    if not TT_IsLiveHero(u) or not TT_HasInventoryAbility(u) then
        return false
    endif
    set p = GetOwningPlayer(u)
    return GetPlayerController(p) == MAP_CONTROL_USER and GetPlayerSlotState(p) == PLAYER_SLOT_STATE_PLAYING
endfunction

function TT_NoOp takes nothing returns nothing
endfunction

function TT_LogAppend takes string line returns nothing
    local integer slot = 0
    set TT_LOG_SEQ = TT_LOG_SEQ + 1
    set slot = ModuloInteger(TT_LOG_NEXT, TT_LOG_SIZE)
    set TT_LOG_LINES[slot] = "[TALENT " + I2S(TT_LOG_SEQ) + "] t=" + R2S(TimerGetElapsed(TT_LOG_CLOCK)) + " " + line
    set TT_LOG_NEXT = ModuloInteger(TT_LOG_NEXT + 1, TT_LOG_SIZE)
    if TT_LOG_COUNT < TT_LOG_SIZE then
        set TT_LOG_COUNT = TT_LOG_COUNT + 1
    endif
    set TT_LOG_DIRTY = true
endfunction

function TT_LogFlushNow takes nothing returns nothing
    local integer i = 0
    local integer start = 0
    if TT_LOG_COUNT <= 0 then
        set TT_LOG_DIRTY = false
        return
    endif
    set start = TT_LOG_NEXT - TT_LOG_COUNT
    if start < 0 then
        set start = start + TT_LOG_SIZE
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    loop
        exitwhen i >= TT_LOG_COUNT
        call Preload(TT_LOG_LINES[ModuloInteger(start + i, TT_LOG_SIZE)])
        set i = i + 1
    endloop
    call PreloadGenEnd(TT_LOG_FILE)
    set TT_LOG_DIRTY = false
    set TT_LOG_LAST_WRITE = TimerGetElapsed(TT_LOG_CLOCK)
endfunction

function TT_LogFlush takes nothing returns nothing
    local real now = 0.0
    if not TT_LOG_DIRTY or TT_LOG_COUNT <= 0 then
        return
    endif
    set now = TimerGetElapsed(TT_LOG_CLOCK)
    if TT_LOG_LAST_WRITE > 0.0 and now - TT_LOG_LAST_WRITE < 5.0 then
        return
    endif
    call TT_LogFlushNow()
endfunction

function TT_BackpackLog takes string line returns nothing
    set TT_BACKPACK_LOG_SEQ = TT_BACKPACK_LOG_SEQ + 1
    call PreloadGenClear()
    call PreloadGenStart()
    call Preload("[BACKPACK " + I2S(TT_BACKPACK_LOG_SEQ) + "] t=" + R2S(TimerGetElapsed(TT_LOG_CLOCK)) + " chapter=" + I2S(TT_CAMPAIGN_CHAPTER) + " " + line)
    call PreloadGenEnd(TT_BACKPACK_LOG_FILE)
endfunction

function TT_CampaignAuditBool takes boolean value returns string
    if value then
        return "true"
    endif
    return "false"
endfunction

function TT_CampaignAuditItem takes string kind, integer slot, item it returns nothing
    if it == null then
        return
    endif
    call TT_LogAppend("event=CAMPAIGN_STORE_ITEM kind=" + kind + " slot=" + I2S(slot) + " name=" + GetItemName(it) + " id=" + I2S(GetItemTypeId(it)) + " charges=" + I2S(GetItemCharges(it)))
endfunction

function TT_CampaignAuditInventory takes unit u returns nothing
    local integer i = 0
    local integer bagSize = 0
    local item it
    local integer standardCount = 0
    local integer bagCount = 0
    local integer equipmentCount = 0
    if u == null then
        call TT_LogAppend("event=CAMPAIGN_STORE_STATE unit=none")
        return
    endif
    set bagSize = UnitExtendedInventorySize(u)
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null then
            set standardCount = standardCount + 1
            call TT_CampaignAuditItem("standard", i, it)
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= bagSize or i >= 30
        set it = UnitItemInBagSlot(u, i)
        if it != null then
            set bagCount = bagCount + 1
            call TT_CampaignAuditItem("bag", i, it)
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(i))
        if it != null then
            set equipmentCount = equipmentCount + 1
            call TT_CampaignAuditItem("equipment", i, it)
        endif
        set i = i + 1
    endloop
    set it = null
    call TT_LogAppend("event=CAMPAIGN_STORE_STATE unit=" + GetUnitName(u) + " handle=" + I2S(GetHandleId(u)) + " type=" + I2S(GetUnitTypeId(u)) + " owner=" + GetPlayerName(GetOwningPlayer(u)) + " level=" + I2S(GetHeroLevel(u)) + " dead=" + TT_CampaignAuditBool(IsUnitType(u, UNIT_TYPE_DEAD)) + " hidden=" + TT_CampaignAuditBool(IsUnitHidden(u)) + " life=" + R2S(GetUnitState(u, UNIT_STATE_LIFE)) + " standard=" + I2S(standardCount) + " bag=" + I2S(bagCount) + "/" + I2S(bagSize) + " equipment=" + I2S(equipmentCount))
endfunction

function TT_CampaignAuditAbilities takes unit u, string phase returns nothing
    local integer i = 0
    local integer total = 0
    local ability a
    if u == null then
        return
    endif
    loop
        exitwhen i >= 96
        set a = BlzGetUnitAbilityByIndex(u, i)
        exitwhen a == null
        if BlzGetAbilityId(a) != 0 then
            call TT_LogAppend("event=CAMPAIGN_STORE_ABILITY phase=" + phase + " index=" + I2S(total) + " id=" + I2S(BlzGetAbilityId(a)) + " level=" + I2S(GetUnitAbilityLevel(u, BlzGetAbilityId(a))))
            set total = total + 1
        endif
        set i = i + 1
    endloop
    call TT_LogAppend("event=CAMPAIGN_STORE_ABILITY_STATE phase=" + phase + " unit=" + GetUnitName(u) + " count=" + I2S(total))
    set a = null
endfunction

function TT_CampaignAuditExpect takes gamecache cache, unit u, string key, string missionKey returns nothing
    local integer i = 0
    local string label = "none"
    if cache == null then
        return
    endif
    if TT_CAMPAIGN_AUDIT_CACHE != cache then
        set TT_CAMPAIGN_AUDIT_CACHE = cache
        set TT_CAMPAIGN_AUDIT_COUNT = 0
    endif
    if u != null then
        set label = GetUnitName(u)
    endif
    loop
        exitwhen i >= TT_CAMPAIGN_AUDIT_COUNT
        if TT_CAMPAIGN_AUDIT_MISSIONS[i] == missionKey and TT_CAMPAIGN_AUDIT_KEYS[i] == key then
            set TT_CAMPAIGN_AUDIT_LABELS[i] = label
            return
        endif
        set i = i + 1
    endloop
    if TT_CAMPAIGN_AUDIT_COUNT >= 32 then
        call TT_LogAppend("event=CAMPAIGN_STORE_AUDIT_OVERFLOW mission=" + missionKey + " key=" + key)
        return
    endif
    set TT_CAMPAIGN_AUDIT_MISSIONS[TT_CAMPAIGN_AUDIT_COUNT] = missionKey
    set TT_CAMPAIGN_AUDIT_KEYS[TT_CAMPAIGN_AUDIT_COUNT] = key
    set TT_CAMPAIGN_AUDIT_LABELS[TT_CAMPAIGN_AUDIT_COUNT] = label
    set TT_CAMPAIGN_AUDIT_COUNT = TT_CAMPAIGN_AUDIT_COUNT + 1
endfunction

function TT_CampaignAuditExpected takes gamecache cache, string phase returns nothing
    local integer i = 0
    local boolean stored = false
    if cache == null or TT_CAMPAIGN_AUDIT_CACHE != cache or TT_CAMPAIGN_AUDIT_COUNT <= 0 then
        call TT_LogAppend("event=CAMPAIGN_EXPECTED_CHECK phase=" + phase + " records=0")
        return
    endif
    loop
        exitwhen i >= TT_CAMPAIGN_AUDIT_COUNT
        set stored = HaveStoredUnit(cache, TT_CAMPAIGN_AUDIT_MISSIONS[i], TT_CAMPAIGN_AUDIT_KEYS[i])
        call TT_LogAppend("event=CAMPAIGN_EXPECTED_CHECK phase=" + phase + " index=" + I2S(i) + " unit=" + TT_CAMPAIGN_AUDIT_LABELS[i] + " mission=" + TT_CAMPAIGN_AUDIT_MISSIONS[i] + " key=" + TT_CAMPAIGN_AUDIT_KEYS[i] + " stored=" + TT_CampaignAuditBool(stored))
        set i = i + 1
    endloop
endfunction

function TT_CampaignAuditStore takes unit u, gamecache cache, string key, string missionKey, boolean storeResult returns nothing
    local boolean readBack = false
    call TT_CampaignAuditExpected(cache, "before_store:" + key)
    if cache != null then
        set readBack = HaveStoredUnit(cache, missionKey, key)
    endif
    call TT_CampaignAuditExpect(cache, u, key, missionKey)
    call TT_LogAppend("event=CAMPAIGN_STORE_AUDIT result=" + TT_CampaignAuditBool(storeResult) + " readback=" + TT_CampaignAuditBool(readBack) + " mission=" + missionKey + " key=" + key + " cache=" + I2S(GetHandleId(cache)))
    call TT_CampaignAuditInventory(u)
    call TT_CampaignAuditAbilities(u, "after_store:" + key)
    call TT_LogFlush()
endfunction

function TT_CampaignAuditRestoreProbe takes gamecache cache, string missionKey, string key returns nothing
    local boolean stored = false
    local boolean snapshotStored = false
    if cache != null then
        set stored = HaveStoredUnit(cache, missionKey, key)
        set snapshotStored = HaveStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, missionKey + ":" + key + ":v") and HaveStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, missionKey + ":" + key + ":tree")
    endif
    call TT_LogAppend("event=CAMPAIGN_RESTORE_PROBE mission=" + missionKey + " key=" + key + " cache=" + I2S(GetHandleId(cache)) + " stored=" + TT_CampaignAuditBool(stored) + " snapshot=" + TT_CampaignAuditBool(snapshotStored))
    call TT_LogFlush()
endfunction

function TT_CampaignAuditSave takes gamecache cache, boolean saveResult returns nothing
    local integer i = 0
    local boolean stored = false
    call TT_LogAppend("event=CAMPAIGN_CACHE_SAVE result=" + TT_CampaignAuditBool(saveResult) + " cache=" + I2S(GetHandleId(cache)))
    if cache == null or TT_CAMPAIGN_AUDIT_CACHE != cache or TT_CAMPAIGN_AUDIT_COUNT <= 0 then
        call TT_LogAppend("event=CAMPAIGN_SAVE_RECHECK records=0")
        call TT_LogFlush()
        return
    endif
    loop
        exitwhen i >= TT_CAMPAIGN_AUDIT_COUNT
        set stored = HaveStoredUnit(cache, TT_CAMPAIGN_AUDIT_MISSIONS[i], TT_CAMPAIGN_AUDIT_KEYS[i])
        call TT_LogAppend("event=CAMPAIGN_SAVE_RECHECK index=" + I2S(i) + " unit=" + TT_CAMPAIGN_AUDIT_LABELS[i] + " mission=" + TT_CAMPAIGN_AUDIT_MISSIONS[i] + " key=" + TT_CAMPAIGN_AUDIT_KEYS[i] + " stored=" + TT_CampaignAuditBool(stored))
        set i = i + 1
    endloop
    call TT_LogFlush()
endfunction

function TT_TalentId takes integer heroIndex returns integer
    return 'Q000' + (heroIndex / 10) * 256 + (heroIndex - (heroIndex / 10) * 10)
endfunction

function TT_DemonHunterTalentId takes integer heroIndex returns integer
    return 'QD00' + (heroIndex / 10) * 256 + (heroIndex - (heroIndex / 10) * 10)
endfunction

function TT_AgilityTalentId takes integer heroIndex returns integer
    return 'QX00' + (heroIndex / 10) * 256 + (heroIndex - (heroIndex / 10) * 10)
endfunction

function TT_AgilityBackpackId takes integer heroIndex returns integer
    return 'Y000' + (heroIndex / 10) * 256 + (heroIndex - (heroIndex / 10) * 10)
endfunction

function TT_IsDemonHunter takes unit u returns boolean
    local integer unitTypeId = GetUnitTypeId(u)
    return unitTypeId == 'Edem' or unitTypeId == 'Edmm'
endfunction

function TT_IsAgilityPrimaryAttribute takes unit u returns boolean
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    // upra: 1 = strength, 2 = intelligence, 3 = agility.
    return BlzGetUnitIntegerField(u, ConvertUnitIntegerField('upra')) == 3
endfunction

function TT_UnitTalentTree takes unit u, integer heroIndex returns integer
    local integer slot = 0
    local item it
    if heroIndex >= 0 and heroIndex < 64 and TT_TREE_KIND_SET[heroIndex] then
        return TT_TREE_KIND[heroIndex]
    endif
    if TT_AGILITY_TALENT_TREE and heroIndex >= 0 then
        if GetUnitAbilityLevel(u, TT_AgilityTalentId(heroIndex)) > 0 then
            return TT_TREE_KIND_AGILITY
        endif
        loop
            exitwhen slot > 5
            set it = UnitItemInSlot(u, slot)
            if it != null and GetItemTypeId(it) == TT_AgilityBackpackId(heroIndex) then
                set it = null
                return TT_TREE_KIND_AGILITY
            endif
            set slot = slot + 1
        endloop
        set it = null
    endif
    if TT_MELEE_HERO_TALENTS and heroIndex >= 0 then
        if GetUnitAbilityLevel(u, TT_DemonHunterTalentId(heroIndex)) > 0 then
            return TT_TREE_KIND_ILLIDAN
        endif
    endif
    if heroIndex >= 0 then
        if GetUnitAbilityLevel(u, TT_TalentId(heroIndex)) > 0 then
            return TT_TREE_KIND_COMMON
        endif
    endif
    if TT_MELEE_HERO_TALENTS and TT_IsDemonHunter(u) then
        return TT_TREE_KIND_ILLIDAN
    endif
    if TT_AGILITY_TALENT_TREE and TT_AGILITY_TALENT_DEFAULT and TT_IsAgilityPrimaryAttribute(u) then
        return TT_TREE_KIND_AGILITY
    endif
    return TT_TREE_KIND_COMMON
endfunction

function TT_UnitUsesAgilityTree takes unit u, integer heroIndex returns boolean
    return TT_AGILITY_TALENT_TREE and heroIndex >= 0 and TT_UnitTalentTree(u, heroIndex) == TT_TREE_KIND_AGILITY
endfunction

function TT_UnitUsesDemonHunterTree takes unit u, integer heroIndex returns boolean
    return TT_MELEE_HERO_TALENTS and heroIndex >= 0 and TT_UnitTalentTree(u, heroIndex) == TT_TREE_KIND_ILLIDAN
endfunction

function TT_UnitTalentId takes unit u, integer heroIndex returns integer
    if TT_UnitUsesAgilityTree(u, heroIndex) then
        return TT_AgilityTalentId(heroIndex)
    elseif TT_UnitUsesDemonHunterTree(u, heroIndex) then
        return TT_DemonHunterTalentId(heroIndex)
    endif
    return TT_TalentId(heroIndex)
endfunction

function TT_DemonHunterNodeCode takes integer index returns integer
    if index == 10 then
        return 'DH0A'
    elseif index == 11 then
        return 'DH0B'
    endif
    return 'DH00' + index
endfunction

function TT_BackpackId takes integer heroIndex returns integer
    return 'Z000' + (heroIndex / 10) * 256 + (heroIndex - (heroIndex / 10) * 10)
endfunction

function TT_TalentBackpackId takes unit u, integer heroIndex returns integer
    if TT_UnitUsesAgilityTree(u, heroIndex) then
        return TT_AgilityBackpackId(heroIndex)
    endif
    return TT_BackpackId(heroIndex)
endfunction

function TT_SavedBackpackIndex takes unit u returns integer
    local integer heroIndex = 0
    local integer itemId = 0
    local integer slot = 0
    local item it
    loop
        exitwhen heroIndex >= 64
        set slot = 0
        loop
            exitwhen slot > 5
            set it = UnitItemInSlot(u, slot)
            if it != null then
                set itemId = GetItemTypeId(it)
                if itemId == TT_BackpackId(heroIndex) or itemId == TT_AgilityBackpackId(heroIndex) then
                    set it = null
                    return heroIndex
                endif
            endif
            set slot = slot + 1
        endloop
        set heroIndex = heroIndex + 1
    endloop
    set it = null
    return -1
endfunction

function TT_RegisterHeroCore takes unit u, boolean allowNew returns integer
    local integer i = 0
    local integer savedIndex = -1
    if not TT_IsTalentHero(u) then
        return -1
    endif
    if TT_HERO_COUNT > 64 then
        set TT_HERO_COUNT = 64
    endif
    loop
        exitwhen i >= TT_HERO_COUNT
        if TT_HEROES[i] == u then
            if not TT_TREE_KIND_SET[i] then
                set TT_TREE_KIND[i] = TT_UnitTalentTree(u, i)
                set TT_TREE_KIND_SET[i] = true
            endif
            return i
        endif
        if TT_HEROES[i] != null and GetUnitTypeId(TT_HEROES[i]) == 0 then
            set TT_HEROES[i] = null
            set TT_BACKPACK_ATTEMPTED[i] = false
            set TT_POINT_GRANT_FAILED[i] = false
            set TT_POINT_GRANT_FAILED_LEVEL[i] = 0
            set TT_TREE_KIND_SET[i] = false
        endif
        set i = i + 1
    endloop
    set savedIndex = TT_SavedBackpackIndex(u)
    if savedIndex >= 0 and TT_HEROES[savedIndex] == null then
        set TT_HEROES[savedIndex] = u
        set TT_BACKPACK_ATTEMPTED[savedIndex] = true
        set TT_POINT_GRANT_FAILED[savedIndex] = false
        set TT_POINT_GRANT_FAILED_LEVEL[savedIndex] = 0
        set TT_TREE_KIND[savedIndex] = TT_UnitTalentTree(u, savedIndex)
        set TT_TREE_KIND_SET[savedIndex] = true
        if TT_HERO_COUNT <= savedIndex then
            set TT_HERO_COUNT = savedIndex + 1
        endif
        return savedIndex
    endif
    if not allowNew then
        return -1
    endif
    set i = 0
    loop
        exitwhen i >= 64
        if TT_HEROES[i] == null then
            set TT_HEROES[i] = u
            set TT_BACKPACK_ATTEMPTED[i] = false
            set TT_POINT_GRANT_FAILED[i] = false
            set TT_POINT_GRANT_FAILED_LEVEL[i] = 0
            set TT_TREE_KIND[i] = TT_UnitTalentTree(u, i)
            set TT_TREE_KIND_SET[i] = true
            if TT_HERO_COUNT <= i then
                set TT_HERO_COUNT = i + 1
            endif
            return i
        endif
        set i = i + 1
    endloop
    return -1
endfunction

function TT_RegisterHero takes unit u returns integer
    return TT_RegisterHeroCore(u, false)
endfunction

function TT_RegisteredHeroIndex takes unit u returns integer
    local integer i = 0
    if u == null then
        return -1
    endif
    loop
        exitwhen i >= TT_HERO_COUNT or i >= 64
        if TT_HEROES[i] == u then
            return i
        endif
        set i = i + 1
    endloop
    return -1
endfunction

function TT_InventoryCount takes unit u, integer itemId returns integer
    local integer i = 0
    local integer count = 0
    local item it
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null and GetItemTypeId(it) == itemId then
            set count = count + 1
        endif
        set i = i + 1
    endloop
    set it = null
    return count
endfunction

function TT_FreeInventorySlots takes unit u returns integer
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

function TT_LevelWeight takes integer index returns integer
    local integer weight = 1
    local integer i = 0
    loop
        exitwhen i >= index
        set weight = weight * 2
        set i = i + 1
    endloop
    return weight
endfunction

function TT_IsAwarded takes integer heroIndex, integer index returns boolean
    local integer weight = TT_LevelWeight(index)
    local integer value = TT_AWARDED_MASK[heroIndex] / weight
    return value - (value / 2) * 2 == 1
endfunction

function TT_MarkAwarded takes integer heroIndex, integer index returns nothing
    if not TT_IsAwarded(heroIndex, index) then
        set TT_AWARDED_MASK[heroIndex] = TT_AWARDED_MASK[heroIndex] + TT_LevelWeight(index)
    endif
endfunction

function TT_AwardedCount takes integer heroIndex returns integer
    local integer i = 0
    local integer count = 0
    loop
        exitwhen i >= TT_POINT_COUNT
        if TT_IsAwarded(heroIndex, i) then
            set count = count + 1
        endif
        set i = i + 1
    endloop
    return count
endfunction

function TT_MarkAwardedToCount takes integer heroIndex, integer count returns nothing
    local integer i = 0
    loop
        exitwhen i >= count or i >= TT_POINT_COUNT
        call TT_MarkAwarded(heroIndex, i)
        set i = i + 1
    endloop
endfunction

function TT_SyncAwardedFromMarkers takes unit u returns integer
    local integer heroIndex = TT_RegisterHero(u)
    local integer i = 0
    local integer count = 0
    if heroIndex < 0 then
        return 0
    endif
    loop
        exitwhen i >= TT_POINT_COUNT
        if GetUnitAbilityLevel(u, TT_LEVEL_MARKERS[i]) > 0 then
            call TT_MarkAwarded(heroIndex, i)
        endif
        if TT_IsAwarded(heroIndex, i) then
            set count = count + 1
        endif
        set i = i + 1
    endloop
    return count
endfunction

function TT_EnsureBackpack takes unit u, integer heroIndex returns boolean
    local integer i = 0
    local integer desiredId = TT_TalentBackpackId(u, heroIndex)
    local integer itemId = 0
    local integer oldSlot = -1
    local item it
    local item oldBag = null
    local boolean added = false
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null then
            set itemId = GetItemTypeId(it)
            if itemId == desiredId then
                set TT_BACKPACK_ATTEMPTED[heroIndex] = true
                set TT_TREE_SWITCH_DIRTY = true
                set it = null
                return true
            endif
            if oldBag == null and (itemId == 'B30B' or itemId == TT_BackpackId(heroIndex) or itemId == TT_AgilityBackpackId(heroIndex)) then
                set oldBag = it
                set oldSlot = i
            endif
        endif
        set i = i + 1
    endloop
    if oldBag == null and TT_FreeInventorySlots(u) <= 0 then
        set TT_BACKPACK_ATTEMPTED[heroIndex] = false
        set TT_TREE_SWITCH_DIRTY = true
        call TT_LogAppend("event=BACKPACK_WAIT_FULL hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " id=" + I2S(desiredId))
        call TT_BackpackLog("event=WAIT_FULL hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " id=" + I2S(desiredId) + " free=0")
        call TT_LogFlushNow()
        return false
    endif
    if oldBag != null then
        set it = UnitRemoveItemFromSlot(u, oldSlot)
        set it = null
        set added = UnitAddItemToSlotById(u, desiredId, oldSlot)
    else
        set it = UnitAddItemByIdSwapped(desiredId, u)
        set added = it != null and TT_InventoryCount(u, desiredId) > 0
    endif
    if added and TT_InventoryCount(u, desiredId) > 0 then
        set TT_BACKPACK_ATTEMPTED[heroIndex] = true
        set TT_TREE_SWITCH_DIRTY = true
        if oldBag != null then
            call RemoveItem(oldBag)
            set oldBag = null
        endif
        call TT_LogAppend("event=BACKPACK_OK hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " id=" + I2S(desiredId) + " free=" + I2S(TT_FreeInventorySlots(u)))
        call TT_BackpackLog("event=OK hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " id=" + I2S(desiredId) + " free=" + I2S(TT_FreeInventorySlots(u)))
        call TT_LogFlushNow()
        set it = null
        return true
    else
        set TT_BACKPACK_ATTEMPTED[heroIndex] = false
        set TT_TREE_SWITCH_DIRTY = true
        call TT_LogAppend("event=BACKPACK_FAIL hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " id=" + I2S(desiredId) + " free=" + I2S(TT_FreeInventorySlots(u)))
        call TT_BackpackLog("event=FAIL hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " id=" + I2S(desiredId) + " free=" + I2S(TT_FreeInventorySlots(u)))
        call TT_LogFlushNow()
        if it != null then
            call RemoveItem(it)
            set it = null
        endif
        if oldBag != null then
            if not UnitAddItemToSlotById(u, GetItemTypeId(oldBag), oldSlot) then
                call SetItemPosition(oldBag, GetUnitX(u), GetUnitY(u))
            else
                call RemoveItem(oldBag)
            endif
            call TT_LogAppend("event=BACKPACK_FALLBACK hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " restored=B30B")
            call TT_BackpackLog("event=FALLBACK hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " restored=B30B")
            set oldBag = null
        endif
        set it = null
        return false
    endif
endfunction

function TT_EarnedTalentPoints takes unit u returns integer
    return TT_SyncAwardedFromMarkers(u)
endfunction

function TT_DropItemForTalent takes unit u returns item
    local integer i = 0
    local integer itemId = 0
    local item it
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null then
            set itemId = GetItemTypeId(it)
            if itemId != 'ttal' and itemId != 'B30B' and (itemId < 'Z000' or itemId > 'Z063') and (itemId < 'Y000' or itemId > 'Y063') and (itemId < 'I100' or itemId > 'I106') then
                call UnitRemoveItem(u, it)
                return it
            endif
        endif
        set i = i + 1
    endloop
    set it = null
    return null
endfunction

function TT_GrantOneTalentPoint takes unit u, integer amount returns boolean
    local integer heroIndex = TT_RegisterHero(u)
    local item it
    local item dropped
    local boolean accepted = false
    local integer qLevel = 0
    local string acceptedText = "0"
    if heroIndex < 0 or amount <= 0 then
        return false
    endif
    set dropped = null
    set it = UnitAddItemById(u, 'ttal')
    if it == null then
        set dropped = TT_DropItemForTalent(u)
        set it = UnitAddItemById(u, 'ttal')
    endif
    if it == null then
        if dropped != null then
            if not UnitAddItem(u, dropped) then
                call SetItemPosition(dropped, GetUnitX(u), GetUnitY(u))
            endif
        endif
        set dropped = null
        call TT_LogAppend("event=POINT_ITEM_FAILED index=" + I2S(heroIndex))
        call TT_LogFlush()
        return false
    endif
    set accepted = UnitUseItem(u, it)
    if dropped != null then
        if not UnitAddItem(u, dropped) then
            call SetItemPosition(dropped, GetUnitX(u), GetUnitY(u))
        endif
    endif
    set qLevel = GetUnitAbilityLevel(u, TT_UnitTalentId(u, heroIndex))
    set TT_POINT_USE_ACCEPTED[heroIndex] = accepted
    if accepted then
        set acceptedText = "1"
    endif
    call TT_LogAppend("event=POINT_ITEM_ISSUED index=" + I2S(heroIndex) + " accepted=" + acceptedText + " Q=" + I2S(qLevel))
    call TT_LogFlush()
    set it = null
    set dropped = null
    return true
endfunction

function TT_MarkFirstEarnedMilestone takes unit u, integer heroIndex returns boolean
    local integer i = 0
    local integer level = GetHeroLevel(u)
    loop
        exitwhen i >= TT_POINT_COUNT
        if level >= TT_LEVEL_REQ[i] and not TT_IsAwarded(heroIndex, i) then
            call UnitAddAbility(u, TT_LEVEL_MARKERS[i])
            call UnitMakeAbilityPermanent(u, true, TT_LEVEL_MARKERS[i])
            call BlzUnitHideAbility(u, TT_LEVEL_MARKERS[i], true)
            call TT_MarkAwarded(heroIndex, i)
            return true
        endif
        set i = i + 1
    endloop
    return false
endfunction

function TT_RemoveTalentItems takes unit u returns nothing
    local integer i = 0
    local item it
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null and GetItemTypeId(it) == 'ttal' then
            call RemoveItem(it)
        endif
        set i = i + 1
    endloop
    set it = null
endfunction

function TT_HeroDisplayName takes unit u returns string
    local string heroName = GetHeroProperName(u)
    if heroName == null or heroName == "" then
        set heroName = GetUnitName(u)
    endif
    return heroName
endfunction

function TT_NotifyTalentGrantedLegacy takes unit u, integer amount, integer total returns nothing
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cff32cd32[天赋点]|r " + TT_HeroDisplayName(u) + " 获得 " + I2S(amount) + " 点天赋点。")
endfunction

function TT_NotifyTalentGrantBlockedLegacy takes unit u, integer before, integer target returns nothing
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cffff4444[天赋点]|r 自动补发失败（" + I2S(before) + " -> " + I2S(target) + "），本等级不再自动重试。请输入 talentreset 重建天赋树。")
endfunction

function TT_NotifyTalentGranted takes unit u, integer amount, integer total returns nothing
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cff32cd32[天赋点]|r " + TT_HeroDisplayName(u) + " 获得 " + I2S(amount) + " 点天赋点。")
endfunction

function TT_NotifyTalentGrantBlocked takes unit u, integer before, integer target returns nothing
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cffff4444[天赋点]|r 天赋书无法使用，本等级不再自动重试。请输入 talentreset 重建天赋树。")
endfunction

function TT_OnPointTimer takes nothing returns nothing
    local integer i = 0
    local unit u
    local boolean pending = false
    loop
        exitwhen i >= TT_HERO_COUNT or i >= 64
        set u = TT_HEROES[i]
        if TT_IsTalentHero(u) then
            if TT_POINT_WAIT_CLEANUP[i] then
                call TT_RemoveTalentItems(u)
                set TT_POINT_WAIT_CLEANUP[i] = false
                set TT_POINT_WAIT_TICKS[i] = 0
                set TT_POINT_USE_ACCEPTED[i] = false
                set TT_POINT_GRANT_FAILED[i] = false
                set TT_POINT_GRANT_FAILED_LEVEL[i] = 0
                set TT_PENDING_POINTS[i] = TT_PENDING_POINTS[i] - 1
                call TT_MarkFirstEarnedMilestone(u, i)
                set TT_UNSPENT_POINTS[i] = TT_AwardedCount(i) - TT_SELECTED_TIER_COUNT[i]
                if TT_UNSPENT_POINTS[i] < 0 then
                    set TT_UNSPENT_POINTS[i] = 0
                endif
                set TT_EARNED_POINTS[i] = TT_AwardedCount(i)
                call TT_NotifyTalentGranted(u, 1, TT_EARNED_POINTS[i])
                call TT_LogAppend("event=POINT_GRANT_COMMITTED index=" + I2S(i) + " remaining=" + I2S(TT_PENDING_POINTS[i]) + " unspent=" + I2S(TT_UNSPENT_POINTS[i]))
                call TT_LogFlush()
                if TT_POINT_WAIT_CLEANUP[i] or TT_PENDING_POINTS[i] > 0 then
                    set pending = true
                endif
            elseif TT_PENDING_POINTS[i] > 0 then
                set TT_POINT_WAIT_TICKS[i] = 0
                if TT_GrantOneTalentPoint(u, 1) then
                    set TT_POINT_WAIT_CLEANUP[i] = true
                else
                    set TT_POINT_GRANT_FAILED[i] = true
                    set TT_POINT_GRANT_FAILED_LEVEL[i] = GetHeroLevel(u)
                    set TT_PENDING_POINTS[i] = 0
                    call TT_NotifyTalentGrantBlocked(u, 0, 0)
                    call TT_LogAppend("event=POINT_GRANT_BLOCKED index=" + I2S(i) + " reason=ITEM_UNAVAILABLE level=" + I2S(GetHeroLevel(u)))
                    call TT_LogFlush()
                endif
                if TT_POINT_WAIT_CLEANUP[i] or TT_PENDING_POINTS[i] > 0 then
                    set pending = true
                endif
            endif
        endif
        set i = i + 1
    endloop
    set u = null
    if not pending then
        call PauseTimer(TT_POINT_TIMER)
        call DestroyTimer(TT_POINT_TIMER)
        set TT_POINT_TIMER = null
    endif
endfunction

function TT_StartPointTimer takes nothing returns nothing
    if TT_POINT_TIMER == null then
        set TT_POINT_TIMER = CreateTimer()
        call TimerStart(TT_POINT_TIMER, 0.25, true, function TT_OnPointTimer)
    endif
endfunction

function TT_GrantEarnedPoints takes unit u returns nothing
    local integer i = 0
    local integer missing = 0
    local integer level = GetHeroLevel(u)
    local integer heroIndex = TT_RegisterHero(u)
    local real now = 0.0
    if heroIndex < 0 or GetUnitAbilityLevel(u, 'T405') == 0 then
        return
    endif
    if TT_POINT_GRANT_FAILED[heroIndex] and TT_POINT_GRANT_FAILED_LEVEL[heroIndex] == level then
        return
    endif
    if level > TT_POINT_GRANT_FAILED_LEVEL[heroIndex] then
        set TT_POINT_GRANT_FAILED[heroIndex] = false
    endif
    set now = TimerGetElapsed(TT_LOG_CLOCK)
    if TT_POINT_LEVEL_SEEN[heroIndex] != level then
        set TT_POINT_LEVEL_SEEN[heroIndex] = level
        set TT_POINT_LEVEL_SINCE[heroIndex] = now
        call TT_LogAppend("event=POINT_LEVEL_WAIT hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " level=" + I2S(level))
        call TT_LogFlush()
        return
    endif
    if now - TT_POINT_LEVEL_SINCE[heroIndex] < 0.75 then
        return
    endif
    call TT_SyncAwardedFromMarkers(u)
    loop
        exitwhen i >= TT_POINT_COUNT
        if level >= TT_LEVEL_REQ[i] and not TT_IsAwarded(heroIndex, i) then
            set missing = missing + 1
        endif
        set i = i + 1
    endloop
    if TT_PENDING_POINTS[heroIndex] < missing then
        set TT_PENDING_POINTS[heroIndex] = missing
    endif
    if TT_PENDING_POINTS[heroIndex] > 0 then
        call TT_StartPointTimer()
    endif
endfunction

function TT_ResetNativeTalents takes unit u returns nothing
    call UnitRemoveAbility(u, 'T1AL')
    call UnitRemoveAbility(u, 'ATal')
    call UnitRemoveAbility(u, 'AThg')
    call UnitRemoveAbility(u, 'AThl')
    call UnitRemoveAbility(u, 'AThi')
    call UnitRemoveAbility(u, 'ATug')
    call UnitRemoveAbility(u, 'ATua')
    call UnitRemoveAbility(u, 'ATul')
endfunction

function TT_HideFifthTierAbilities takes unit u returns nothing
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    call BlzUnitHideAbility(u, 'T112', true)
    call BlzUnitHideAbility(u, 'T113', true)
    call BlzUnitHideAbility(u, 'T114', true)
    call BlzUnitHideAbility(u, 'T210', true)
    call BlzUnitHideAbility(u, 'T211', true)
    call BlzUnitHideAbility(u, 'T212', true)
    call BlzUnitHideAbility(u, 'T213', true)
    call BlzUnitHideAbility(u, 'T214', true)
    call BlzUnitHideAbility(u, 'T215', true)
endfunction

function TT_HideTalentBooks takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex >= 0 and TT_TALENT_UI_PRIMING[heroIndex] then
        return
    endif
    if GetUnitAbilityLevel(u, 'T100') > 0 then
        call BlzUnitHideAbility(u, 'T100', true)
    endif
    if GetUnitAbilityLevel(u, 'T101') > 0 then
        call BlzUnitHideAbility(u, 'T101', true)
    endif
    if GetUnitAbilityLevel(u, 'T102') > 0 then
        call BlzUnitHideAbility(u, 'T102', true)
    endif
    if GetUnitAbilityLevel(u, 'T105') > 0 then
        call BlzUnitHideAbility(u, 'T105', true)
    endif
    if GetUnitAbilityLevel(u, 'T112') > 0 then
        call BlzUnitHideAbility(u, 'T112', true)
    endif
    if GetUnitAbilityLevel(u, 'T113') > 0 then
        call BlzUnitHideAbility(u, 'T113', true)
    endif
    if GetUnitAbilityLevel(u, 'T114') > 0 then
        call BlzUnitHideAbility(u, 'T114', true)
    endif
    if GetUnitAbilityLevel(u, 'T210') > 0 then
        call BlzUnitHideAbility(u, 'T210', true)
    endif
    if GetUnitAbilityLevel(u, 'T211') > 0 then
        call BlzUnitHideAbility(u, 'T211', true)
    endif
    if GetUnitAbilityLevel(u, 'T212') > 0 then
        call BlzUnitHideAbility(u, 'T212', true)
    endif
    if GetUnitAbilityLevel(u, 'T213') > 0 then
        call BlzUnitHideAbility(u, 'T213', true)
    endif
    if GetUnitAbilityLevel(u, 'T214') > 0 then
        call BlzUnitHideAbility(u, 'T214', true)
    endif
    if GetUnitAbilityLevel(u, 'T215') > 0 then
        call BlzUnitHideAbility(u, 'T215', true)
    endif
    call TT_HideFifthTierAbilities(u)
endfunction

function TT_DemonHunterHasNode takes unit u, integer index returns boolean
    if not TT_MELEE_HERO_TALENTS or not TT_IsDemonHunter(u) then
        return false
    endif
    return GetUnitAbilityLevel(u, TT_DemonHunterNodeCode(index)) > 0
endfunction

function TT_DemonHunterManaBurnMax takes integer level returns real
    if level <= 1 then
        return 50.0
    elseif level == 2 then
        return 100.0
    endif
    return 150.0
endfunction

function TT_DemonHunterImmolationDamage takes integer level returns real
    if level <= 1 then
        return 6.0
    elseif level == 2 then
        return 11.0
    endif
    return 17.0
endfunction

function TT_DemonHunterSlowIndex takes unit target returns integer
    local integer i = 0
    loop
        exitwhen i >= TT_DH_SLOW_COUNT
        if TT_DH_SLOW_TARGETS[i] == target then
            return i
        endif
        set i = i + 1
    endloop
    return -1
endfunction

function TT_DemonHunterClearSlowAt takes integer index returns nothing
    local integer lastIndex = TT_DH_SLOW_COUNT - 1
    if index < 0 or index > lastIndex then
        return
    endif
    if index != lastIndex then
        set TT_DH_SLOW_TARGETS[index] = TT_DH_SLOW_TARGETS[lastIndex]
        set TT_DH_SLOW_EXPIRE[index] = TT_DH_SLOW_EXPIRE[lastIndex]
        set TT_DH_SLOW_BASE_SPEED[index] = TT_DH_SLOW_BASE_SPEED[lastIndex]
        set TT_DH_SLOW_BASE_COOLDOWN[index] = TT_DH_SLOW_BASE_COOLDOWN[lastIndex]
    endif
    set TT_DH_SLOW_TARGETS[lastIndex] = null
    set TT_DH_SLOW_EXPIRE[lastIndex] = 0.0
    set TT_DH_SLOW_BASE_SPEED[lastIndex] = 0.0
    set TT_DH_SLOW_BASE_COOLDOWN[lastIndex] = 0.0
    set TT_DH_SLOW_COUNT = lastIndex
endfunction

function TT_DemonHunterApplySlow takes unit target returns nothing
    local integer index = TT_DemonHunterSlowIndex(target)
    local real now = TimerGetElapsed(TT_LOG_CLOCK)
    local real baseCooldown = 0.0
    if target == null or GetUnitTypeId(target) == 0 then
        return
    endif
    if index >= 0 then
        set TT_DH_SLOW_EXPIRE[index] = now + TT_DH_MB_LOCK_DURATION
        return
    endif
    if TT_DH_SLOW_COUNT >= 64 then
        return
    endif
    set index = TT_DH_SLOW_COUNT
    set TT_DH_SLOW_TARGETS[index] = target
    set TT_DH_SLOW_EXPIRE[index] = now + TT_DH_MB_LOCK_DURATION
    set TT_DH_SLOW_BASE_SPEED[index] = GetUnitMoveSpeed(target)
    set baseCooldown = BlzGetUnitAttackCooldown(target, 0)
    set TT_DH_SLOW_BASE_COOLDOWN[index] = baseCooldown
    call SetUnitMoveSpeed(target, TT_DH_SLOW_BASE_SPEED[index] * TT_DH_MB_LOCK_SPEED_FACTOR)
    if baseCooldown > 0.0 then
        call BlzSetUnitAttackCooldown(target, baseCooldown / TT_DH_MB_LOCK_SPEED_FACTOR, 0)
    endif
    set TT_DH_SLOW_COUNT = TT_DH_SLOW_COUNT + 1
endfunction

function TT_DemonHunterSyncSlows takes nothing returns nothing
    local integer i = 0
    local unit target
    local real now = TimerGetElapsed(TT_LOG_CLOCK)
    loop
        exitwhen i >= TT_DH_SLOW_COUNT
        set target = TT_DH_SLOW_TARGETS[i]
        if target == null or GetUnitTypeId(target) == 0 or GetWidgetLife(target) <= 0.405 or now >= TT_DH_SLOW_EXPIRE[i] then
            if target != null and GetUnitTypeId(target) != 0 and GetWidgetLife(target) > 0.405 then
                call SetUnitMoveSpeed(target, TT_DH_SLOW_BASE_SPEED[i])
                if TT_DH_SLOW_BASE_COOLDOWN[i] > 0.0 then
                    call BlzSetUnitAttackCooldown(target, TT_DH_SLOW_BASE_COOLDOWN[i], 0)
                endif
            endif
            call TT_DemonHunterClearSlowAt(i)
        else
            set i = i + 1
        endif
    endloop
    set target = null
endfunction

function TT_DemonHunterAfterimage takes unit u, integer heroIndex returns nothing
    local real now = TimerGetElapsed(TT_LOG_CLOCK)
    if heroIndex < 0 then
        return
    endif
    if not TT_DH_AFTERIMAGE_ACTIVE[heroIndex] then
        set TT_DH_AFTERIMAGE_BASE[heroIndex] = GetUnitMoveSpeed(u)
        set TT_DH_AFTERIMAGE_ACTIVE[heroIndex] = true
        call SetUnitMoveSpeed(u, TT_DH_AFTERIMAGE_BASE[heroIndex] * TT_DH_AFTERIMAGE_MULTIPLIER)
    endif
    set TT_DH_AFTERIMAGE_EXPIRE[heroIndex] = now + TT_DH_AFTERIMAGE_DURATION
endfunction

function TT_DemonHunterRestoreAfterimage takes unit u, integer heroIndex returns nothing
    if heroIndex < 0 or not TT_DH_AFTERIMAGE_ACTIVE[heroIndex] then
        return
    endif
    if u != null and GetUnitTypeId(u) != 0 and GetWidgetLife(u) > 0.405 then
        call SetUnitMoveSpeed(u, TT_DH_AFTERIMAGE_BASE[heroIndex])
    endif
    set TT_DH_AFTERIMAGE_ACTIVE[heroIndex] = false
    set TT_DH_AFTERIMAGE_EXPIRE[heroIndex] = 0.0
    set TT_DH_AFTERIMAGE_BASE[heroIndex] = 0.0
endfunction

function TT_DemonHunterSyncAfterimages takes nothing returns nothing
    local integer i = 0
    local unit u
    local real now = TimerGetElapsed(TT_LOG_CLOCK)
    loop
        exitwhen i >= TT_HERO_COUNT or i >= 64
        if TT_DH_AFTERIMAGE_ACTIVE[i] then
            set u = TT_HEROES[i]
            if u == null or GetUnitTypeId(u) == 0 or GetWidgetLife(u) <= 0.405 or now >= TT_DH_AFTERIMAGE_EXPIRE[i] then
                call TT_DemonHunterRestoreAfterimage(u, i)
            endif
        endif
        set i = i + 1
    endloop
    set u = null
endfunction

function TT_DemonHunterTryEvade takes unit victim, unit attacker returns boolean
    local integer heroIndex = TT_RegisteredHeroIndex(victim)
    local integer level = GetUnitAbilityLevel(victim, 'AEev')
    local real chance = 0.0
    if not TT_MELEE_HERO_TALENTS or not TT_IsDemonHunter(victim) or level <= 0 then
        return false
    endif
    set chance = 0.10 * I2R(level)
    if TT_DemonHunterHasNode(victim, 2) then
        set chance = chance + 0.10
    endif
    if GetRandomReal(0.0, 1.0) >= chance then
        return false
    endif
    call BlzSetEventDamage(0.0)
    call TT_LogAppend("event=DH_EVADE hero=" + GetUnitName(victim) + " attacker=" + GetUnitName(attacker) + " chance=" + R2S(chance))
    if TT_DemonHunterHasNode(victim, 5) and heroIndex >= 0 then
        set TT_DH_BLADE_READY[heroIndex] = true
        set TT_DH_BLADE_EXPIRE[heroIndex] = TimerGetElapsed(TT_LOG_CLOCK) + TT_DH_BLADE_DURATION
    endif
    if TT_DemonHunterHasNode(victim, 8) then
        call TT_DemonHunterAfterimage(victim, heroIndex)
    endif
    call TT_LogFlush()
    return true
endfunction

function TT_DemonHunterApplyBladeReturn takes unit attacker returns boolean
    local integer heroIndex = TT_RegisteredHeroIndex(attacker)
    local real now = TimerGetElapsed(TT_LOG_CLOCK)
    local real damage = GetEventDamage()
    if heroIndex < 0 or not TT_DH_BLADE_READY[heroIndex] then
        return false
    endif
    if now > TT_DH_BLADE_EXPIRE[heroIndex] then
        set TT_DH_BLADE_READY[heroIndex] = false
        return false
    endif
    call BlzSetEventDamage(damage * TT_DH_BLADE_MULTIPLIER)
    set TT_DH_BLADE_READY[heroIndex] = false
    set TT_DH_BLADE_EXPIRE[heroIndex] = 0.0
    call TT_LogAppend("event=DH_BLADE_RETURN hero=" + GetUnitName(attacker) + " damage=" + R2S(GetEventDamage()))
    call TT_LogFlush()
    return true
endfunction

function TT_DemonHunterRestoreImmolationCost takes unit u, integer heroIndex returns nothing
    local ability immolationAbility
    local integer level
    if heroIndex < 0 or not TT_DH_IMMO_COST_APPLIED[heroIndex] then
        return
    endif
    set level = TT_DH_IMMO_COST_LEVEL[heroIndex]
    set immolationAbility = BlzGetUnitAbility(u, 'AEim')
    if immolationAbility != null and level > 0 then
        call BlzSetAbilityRealLevelField(immolationAbility, ConvertAbilityRealLevelField('Eim2'), level - 1, TT_DH_IMMO_COST_MANA[heroIndex])
        call BlzSetAbilityRealLevelField(immolationAbility, ConvertAbilityRealLevelField('Eim3'), level - 1, TT_DH_IMMO_COST_ACTIVATE[heroIndex])
    endif
    set TT_DH_IMMO_COST_APPLIED[heroIndex] = false
    set TT_DH_IMMO_COST_LEVEL[heroIndex] = 0
    set immolationAbility = null
endfunction

function TT_DemonHunterApplyImmolationCost takes unit u, integer heroIndex returns nothing
    local ability immolationAbility = BlzGetUnitAbility(u, 'AEim')
    local integer level = GetUnitAbilityLevel(u, 'AEim')
    local real manaCost
    local real activateCost
    if heroIndex < 0 or immolationAbility == null or level <= 0 then
        call TT_DemonHunterRestoreImmolationCost(u, heroIndex)
        set immolationAbility = null
        return
    endif
    if not TT_DemonHunterHasNode(u, 1) then
        call TT_DemonHunterRestoreImmolationCost(u, heroIndex)
        set immolationAbility = null
        return
    endif
    if TT_DH_IMMO_COST_APPLIED[heroIndex] and TT_DH_IMMO_COST_LEVEL[heroIndex] != level then
        call BlzSetAbilityRealLevelField(immolationAbility, ConvertAbilityRealLevelField('Eim2'), TT_DH_IMMO_COST_LEVEL[heroIndex] - 1, TT_DH_IMMO_COST_MANA[heroIndex])
        call BlzSetAbilityRealLevelField(immolationAbility, ConvertAbilityRealLevelField('Eim3'), TT_DH_IMMO_COST_LEVEL[heroIndex] - 1, TT_DH_IMMO_COST_ACTIVATE[heroIndex])
        set TT_DH_IMMO_COST_APPLIED[heroIndex] = false
    endif
    if not TT_DH_IMMO_COST_APPLIED[heroIndex] then
        set TT_DH_IMMO_COST_MANA[heroIndex] = BlzGetAbilityRealLevelField(immolationAbility, ConvertAbilityRealLevelField('Eim2'), level - 1)
        set TT_DH_IMMO_COST_ACTIVATE[heroIndex] = BlzGetAbilityRealLevelField(immolationAbility, ConvertAbilityRealLevelField('Eim3'), level - 1)
        set TT_DH_IMMO_COST_LEVEL[heroIndex] = level
        call BlzSetAbilityRealLevelField(immolationAbility, ConvertAbilityRealLevelField('Eim2'), level - 1, TT_DH_IMMO_COST_MANA[heroIndex] * 0.50)
        call BlzSetAbilityRealLevelField(immolationAbility, ConvertAbilityRealLevelField('Eim3'), level - 1, TT_DH_IMMO_COST_ACTIVATE[heroIndex] * 0.50)
        set TT_DH_IMMO_COST_APPLIED[heroIndex] = true
    endif
    set immolationAbility = null
endfunction

function TT_DemonHunterPulseImmolation takes unit u, integer heroIndex returns nothing
    local unit target
    local integer level
    local real damage
    local real dx
    local real dy
    local real distance
    if not TT_DH_IMMOLATION_ACTIVE[heroIndex] or not TT_DemonHunterHasNode(u, 4) then
        return
    endif
    set level = GetUnitAbilityLevel(u, 'AEim')
    if level <= 0 then
        return
    endif
    set damage = TT_DemonHunterImmolationDamage(level)
    call GroupEnumUnitsInRange(TT_DH_GROUP, GetUnitX(u), GetUnitY(u), TT_DH_IMMO_RADIUS, null)
    loop
        set target = FirstOfGroup(TT_DH_GROUP)
        exitwhen target == null
        call GroupRemoveUnit(TT_DH_GROUP, target)
        set dx = GetUnitX(target) - GetUnitX(u)
        set dy = GetUnitY(target) - GetUnitY(u)
        set distance = SquareRoot(dx * dx + dy * dy)
        if distance > 160.0 and distance <= TT_DH_IMMO_RADIUS and GetWidgetLife(target) > 0.405 and IsUnitEnemy(target, GetOwningPlayer(u)) and not IsUnitType(target, UNIT_TYPE_STRUCTURE) and not IsUnitType(target, UNIT_TYPE_MAGIC_IMMUNE) and not BlzIsUnitInvulnerable(target) then
            set TT_AOE_BUSY = true
            call UnitDamageTarget(u, target, damage, true, false, ATTACK_TYPE_NORMAL, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)
            set TT_AOE_BUSY = false
        endif
    endloop
    set target = null
endfunction

function TT_DemonHunterApplyMetamorphosis takes unit u returns nothing
    local ability metamorphosisAbility = BlzGetUnitAbility(u, 'AEme')
    local real bonusLife = 500.0
    local real duration = 45.0
    local real cooldown = 180.0
    local integer manaCost = 150
    if metamorphosisAbility == null or GetUnitAbilityLevel(u, 'AEme') <= 0 then
        set metamorphosisAbility = null
        return
    endif
    if TT_DemonHunterHasNode(u, 9) then
        set bonusLife = 1000.0
    elseif TT_DemonHunterHasNode(u, 10) then
        set duration = 60.0
    elseif TT_DemonHunterHasNode(u, 11) then
        set cooldown = 120.0
        set manaCost = 100
        set duration = 35.0
    endif
    call BlzSetAbilityRealLevelField(metamorphosisAbility, ConvertAbilityRealLevelField('Eme5'), 0, bonusLife)
    call BlzSetAbilityRealLevelField(metamorphosisAbility, ConvertAbilityRealLevelField('ahdu'), 0, duration)
    call BlzSetAbilityRealLevelField(metamorphosisAbility, ConvertAbilityRealLevelField('acdn'), 0, cooldown)
    call BlzSetAbilityIntegerLevelField(metamorphosisAbility, ConvertAbilityIntegerLevelField('amcs'), 0, manaCost)
    set metamorphosisAbility = null
endfunction

function TT_DemonHunterApplyImmolationSpeed takes unit u, integer heroIndex returns nothing
    local boolean wanted = TT_DH_IMMOLATION_ACTIVE[heroIndex] and TT_DemonHunterHasNode(u, 7)
    if wanted then
        if GetUnitAbilityLevel(u, 'DHS0') == 0 then
            call UnitAddAbility(u, 'DHS0')
        endif
        call UnitMakeAbilityPermanent(u, true, 'DHS0')
        call BlzUnitHideAbility(u, 'DHS0', true)
    elseif GetUnitAbilityLevel(u, 'DHS0') > 0 then
        call UnitRemoveAbility(u, 'DHS0')
    endif
endfunction

function TT_DemonHunterSync takes unit u, integer heroIndex returns nothing
    local ability evasionAbility
    local integer level
    local boolean immolationActive
    local boolean immolationWasActive
    local string immolationStateText = "0"
    local real now = TimerGetElapsed(TT_LOG_CLOCK)
    if not TT_MELEE_HERO_TALENTS or not TT_IsDemonHunter(u) or heroIndex < 0 then
        return
    endif
    set evasionAbility = BlzGetUnitAbility(u, 'AEev')
    set level = GetUnitAbilityLevel(u, 'AEev')
    if evasionAbility != null and level > 0 then
        call BlzSetAbilityRealLevelField(evasionAbility, ConvertAbilityRealLevelField('Eev1'), level - 1, 0.0)
    endif
    set immolationWasActive = TT_DH_IMMOLATION_ACTIVE[heroIndex]
    set immolationActive = GetUnitAbilityLevel(u, 'AEim') > 0 and GetUnitAbilityLevel(u, 'BEim') > 0 and now >= TT_DH_IMMOLATION_OFF_UNTIL[heroIndex]
    set TT_DH_IMMOLATION_ACTIVE[heroIndex] = immolationActive
    if immolationActive then
        set immolationStateText = "1"
    endif
    if immolationActive != immolationWasActive then
        call TT_LogAppend("event=DH_IMMOLATION_SYNC hero=" + GetUnitName(u) + " active=" + immolationStateText)
        call TT_LogFlush()
    endif
    call TT_DemonHunterApplyImmolationCost(u, heroIndex)
    call TT_DemonHunterApplyImmolationSpeed(u, heroIndex)
    call TT_DemonHunterPulseImmolation(u, heroIndex)
    call TT_DemonHunterApplyMetamorphosis(u)
    set evasionAbility = null
endfunction

function TT_DemonHunterOnManaBurnCast takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local unit target
    local integer heroIndex
    if GetSpellAbilityId() != 'AEmb' or not TT_MELEE_HERO_TALENTS or not TT_IsDemonHunter(u) then
        set u = null
        return
    endif
    set heroIndex = TT_RegisteredHeroIndex(u)
    set target = GetSpellTargetUnit()
    if heroIndex < 0 or target == null or GetUnitTypeId(target) == 0 then
        set u = null
        set target = null
        return
    endif
    set TT_DH_MB_TARGET[heroIndex] = target
    set TT_DH_MB_TARGET_MANA[heroIndex] = GetUnitState(target, UNIT_STATE_MANA)
    set TT_DH_MB_PENDING[heroIndex] = true
    set u = null
    set target = null
endfunction

function TT_DemonHunterOnManaBurnEffect takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local unit target
    local integer heroIndex
    local integer level
    local real beforeMana
    local real burned
    local real maxBurned
    local real extraDamage = 0.0
    local real restoreMana = 0.0
    local real restoreLife = 0.0
    if GetSpellAbilityId() != 'AEmb' or not TT_MELEE_HERO_TALENTS or not TT_IsDemonHunter(u) then
        set u = null
        return
    endif
    set heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex < 0 or not TT_DH_MB_PENDING[heroIndex] then
        set u = null
        return
    endif
    set target = TT_DH_MB_TARGET[heroIndex]
    set beforeMana = TT_DH_MB_TARGET_MANA[heroIndex]
    set TT_DH_MB_PENDING[heroIndex] = false
    set TT_DH_MB_TARGET[heroIndex] = null
    set TT_DH_MB_TARGET_MANA[heroIndex] = 0.0
    if target == null or GetUnitTypeId(target) == 0 or GetWidgetLife(target) <= 0.405 then
        set u = null
        set target = null
        return
    endif
    set level = GetUnitAbilityLevel(u, 'AEmb')
    set maxBurned = TT_DemonHunterManaBurnMax(level)
    if beforeMana >= maxBurned then
        set burned = maxBurned
    else
        set burned = beforeMana
    endif
    if burned <= 0.0 then
        set u = null
        set target = null
        return
    endif
    if TT_DemonHunterHasNode(u, 0) then
        set extraDamage = burned * TT_DH_MB_EXTRA_RATIO
        set TT_AOE_BUSY = true
        call UnitDamageTarget(u, target, extraDamage, true, false, ATTACK_TYPE_NORMAL, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)
        set TT_AOE_BUSY = false
    endif
    if TT_DemonHunterHasNode(u, 3) then
        set restoreMana = burned * TT_DH_MB_VORTEX_MANA_RATIO
        set restoreLife = burned * TT_DH_MB_VORTEX_LIFE_RATIO
        if GetUnitState(u, UNIT_STATE_MANA) + restoreMana > GetUnitState(u, UNIT_STATE_MAX_MANA) then
            call SetUnitState(u, UNIT_STATE_MANA, GetUnitState(u, UNIT_STATE_MAX_MANA))
        else
            call SetUnitState(u, UNIT_STATE_MANA, GetUnitState(u, UNIT_STATE_MANA) + restoreMana)
        endif
        if GetWidgetLife(u) + restoreLife > GetUnitState(u, UNIT_STATE_MAX_LIFE) then
            call SetWidgetLife(u, GetUnitState(u, UNIT_STATE_MAX_LIFE))
        else
            call SetWidgetLife(u, GetWidgetLife(u) + restoreLife)
        endif
    endif
    if TT_DemonHunterHasNode(u, 6) and GetWidgetLife(target) > 0.405 then
        call TT_DemonHunterApplySlow(target)
    endif
    call TT_LogAppend("event=DH_MANA_BURN hero=" + GetUnitName(u) + " target=" + GetUnitName(target) + " before=" + R2S(beforeMana) + " burned=" + R2S(burned) + " extra=" + R2S(extraDamage) + " manaGain=" + R2S(restoreMana) + " lifeGain=" + R2S(restoreLife))
    call TT_LogFlush()
    set u = null
    set target = null
endfunction

function TT_DemonHunterOnOrder takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local integer orderId
    local integer heroIndex
    if not TT_MELEE_HERO_TALENTS or not TT_IsDemonHunter(u) then
        set u = null
        return
    endif
    set heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex < 0 then
        set u = null
        return
    endif
    set orderId = GetIssuedOrderId()
    if orderId == OrderId("immolation") then
        set TT_DH_IMMOLATION_ACTIVE[heroIndex] = true
        set TT_DH_IMMOLATION_OFF_UNTIL[heroIndex] = 0.0
        call TT_LogAppend("event=DH_IMMOLATION_ON hero=" + GetUnitName(u))
        call TT_LogFlush()
    elseif orderId == OrderId("unimmolation") then
        set TT_DH_IMMOLATION_ACTIVE[heroIndex] = false
        set TT_DH_IMMOLATION_OFF_UNTIL[heroIndex] = TimerGetElapsed(TT_LOG_CLOCK) + 0.65
        call TT_DemonHunterApplyImmolationSpeed(u, heroIndex)
        call TT_LogAppend("event=DH_IMMOLATION_OFF hero=" + GetUnitName(u))
        call TT_LogFlush()
    endif
    set u = null
endfunction

function TT_DemonHunterResetState takes unit u, integer heroIndex returns nothing
    if heroIndex < 0 then
        return
    endif
    set TT_DH_MB_PENDING[heroIndex] = false
    set TT_DH_MB_TARGET[heroIndex] = null
    set TT_DH_MB_TARGET_MANA[heroIndex] = 0.0
    set TT_DH_IMMOLATION_ACTIVE[heroIndex] = false
    set TT_DH_IMMOLATION_OFF_UNTIL[heroIndex] = 0.0
    set TT_DH_BLADE_READY[heroIndex] = false
    set TT_DH_BLADE_EXPIRE[heroIndex] = 0.0
    call TT_DemonHunterRestoreAfterimage(u, heroIndex)
    call TT_DemonHunterRestoreImmolationCost(u, heroIndex)
    if GetUnitAbilityLevel(u, 'DHS0') > 0 then
        call UnitRemoveAbility(u, 'DHS0')
    endif
endfunction

function TT_ChainTargetCount takes integer level returns integer
    return 1 + (level - 1) / 3
endfunction

function TT_ChainDamagePercent takes integer level returns integer
    return 18 + level * 2
endfunction

function TT_ChainRadius takes integer level returns real
    return I2R(400 + level * 10)
endfunction

function TT_BreakthroughDamage takes nothing returns integer
    return 90
endfunction

function TT_AttributeTalentLevel takes integer statValue returns integer
    local integer level = 1
    if statValue <= 30 then
        return 1
    endif
    set level = 1 + (statValue - 30) / 10
    if level > 10 then
        set level = 10
    endif
    return level
endfunction

function TT_ClearBreakthroughBuffs takes unit u returns nothing
    call UnitRemoveAbility(u, 'B64D')
endfunction

function TT_SetBreakthroughStacks takes unit u, integer heroIndex, integer stacks returns nothing
    if heroIndex < 0 then
        return
    endif
    if stacks < 0 then
        set stacks = 0
    elseif stacks > 5 then
        set stacks = 5
    endif
    set TT_BREAKTHROUGH_STACKS[heroIndex] = stacks
    if GetUnitAbilityLevel(u, 'T107') > 0 then
        if GetUnitAbilityLevel(u, 'T118') == 0 then
            call UnitAddAbility(u, 'T118')
        endif
        if GetUnitAbilityLevel(u, 'T118') != stacks + 1 then
            call SetUnitAbilityLevel(u, 'T118', stacks + 1)
        endif
        call UnitMakeAbilityPermanent(u, true, 'T118')
        call BlzUnitHideAbility(u, 'T118', true)
        if stacks > 0 then
            if GetUnitAbilityLevel(u, 'T11A') == 0 then
                call UnitAddAbility(u, 'T11A')
            endif
            if GetUnitAbilityLevel(u, 'T11A') != stacks then
                call SetUnitAbilityLevel(u, 'T11A', stacks)
            endif
            call UnitMakeAbilityPermanent(u, true, 'T11A')
            call BlzUnitHideAbility(u, 'T11A', true)
        elseif GetUnitAbilityLevel(u, 'T11A') > 0 then
            call UnitRemoveAbility(u, 'T11A')
            call TT_ClearBreakthroughBuffs(u)
        endif
    elseif GetUnitAbilityLevel(u, 'T118') > 0 then
        call UnitRemoveAbility(u, 'T118')
        call TT_ClearBreakthroughBuffs(u)
    endif
    if GetUnitAbilityLevel(u, 'T107') <= 0 and GetUnitAbilityLevel(u, 'T11A') > 0 then
        call UnitRemoveAbility(u, 'T11A')
        call TT_ClearBreakthroughBuffs(u)
    endif
endfunction

function TT_SyncBreakthroughTalent takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    local real now = TimerGetElapsed(TT_LOG_CLOCK)
    if heroIndex < 0 then
        return
    endif
    if GetUnitAbilityLevel(u, 'T107') <= 0 then
        call TT_SetBreakthroughStacks(u, heroIndex, 0)
        set TT_BREAKTHROUGH_TARGET[heroIndex] = null
        return
    endif
    if TT_BREAKTHROUGH_TARGET[heroIndex] != null and GetUnitTypeId(TT_BREAKTHROUGH_TARGET[heroIndex]) == 0 then
        set TT_BREAKTHROUGH_TARGET[heroIndex] = null
        set TT_BREAKTHROUGH_STACKS[heroIndex] = 0
    endif
    if now > TT_BREAKTHROUGH_EXPIRE[heroIndex] then
        set TT_BREAKTHROUGH_TARGET[heroIndex] = null
        set TT_BREAKTHROUGH_STACKS[heroIndex] = 0
    endif
    call TT_SetBreakthroughStacks(u, heroIndex, TT_BREAKTHROUGH_STACKS[heroIndex])
endfunction

function TT_ClearNativeBarrage takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    local integer current = 0
    if heroIndex >= 0 then
        set current = TT_BARRAGE_CURRENT[heroIndex]
    endif
    if current != 0 then
        call UnitRemoveAbility(u, current)
        set TT_BARRAGE_CURRENT[heroIndex] = 0
    endif
    call UnitRemoveAbility(u, 'T120')
    call UnitRemoveAbility(u, 'T121')
    call UnitRemoveAbility(u, 'T122')
endfunction

function TT_BarrageGroupFor takes string art, integer speed returns integer
    local string normalized = StringCase(art, false)
    if normalized == "abilities\\weapons\\arrow\\arrowmissile.mdl" and speed == 900 then
        return 0
    elseif normalized == "abilities\\weapons\\bloodelfmissile\\bloodelfmissile.mdl" and speed == 900 then
        return 1
    elseif normalized == "abilities\\weapons\\demonhuntermissile\\demonhuntermissile.mdl" and speed == 900 then
        return 2
    elseif normalized == "abilities\\weapons\\demonhuntermissile\\demonhuntermissile.mdx" and speed == 1200 then
        return 3
    elseif normalized == "abilities\\weapons\\farseermissile\\farseermissile.mdl" and speed == 1200 then
        return 4
    elseif normalized == "abilities\\weapons\\fireballmissile\\fireballmissile.mdl" and speed == 900 then
        return 5
    elseif normalized == "abilities\\weapons\\keepergrovemissile\\keepergrovemissile.mdl" and speed == 1300 then
        return 6
    elseif normalized == "abilities\\weapons\\keepergrovemissile\\keepergrovemissile.mdl" and speed == 900 then
        return 7
    elseif normalized == "abilities\\weapons\\lichmissile\\lichmissile.mdl" and speed == 900 then
        return 8
    elseif normalized == "abilities\\weapons\\lordofflamemissile\\lordofflamemissile.mdl" and speed == 1200 then
        return 9
    elseif normalized == "abilities\\weapons\\moonpriestessmissile\\moonpriestessmissile.mdl" and speed == 900 then
        return 10
    elseif normalized == "abilities\\weapons\\nagaarrowmissile\\nagaarrowmissile.mdl" and speed == 1200 then
        return 11
    elseif normalized == "abilities\\weapons\\shadowhuntermissile\\shadowhuntermissile.mdl" and speed == 900 then
        return 12
    endif
    return -1
endfunction

function TT_BarrageAbilityFor takes integer artGroup, integer targets returns integer
    if artGroup == 0 then
        if targets <= 3 then
            return 'T120'
        elseif targets <= 4 then
            return 'T121'
        endif
        return 'T122'
    elseif artGroup == 1 then
        if targets <= 3 then
            return 'T123'
        elseif targets <= 4 then
            return 'T124'
        endif
        return 'T125'
    elseif artGroup == 2 then
        if targets <= 3 then
            return 'T126'
        elseif targets <= 4 then
            return 'T127'
        endif
        return 'T128'
    elseif artGroup == 3 then
        if targets <= 3 then
            return 'T129'
        elseif targets <= 4 then
            return 'T130'
        endif
        return 'T131'
    elseif artGroup == 4 then
        if targets <= 3 then
            return 'T132'
        elseif targets <= 4 then
            return 'T133'
        endif
        return 'T134'
    elseif artGroup == 5 then
        if targets <= 3 then
            return 'T135'
        elseif targets <= 4 then
            return 'T136'
        endif
        return 'T137'
    elseif artGroup == 6 then
        if targets <= 3 then
            return 'T138'
        elseif targets <= 4 then
            return 'T139'
        endif
        return 'T140'
    elseif artGroup == 7 then
        if targets <= 3 then
            return 'T141'
        elseif targets <= 4 then
            return 'T142'
        endif
        return 'T143'
    elseif artGroup == 8 then
        if targets <= 3 then
            return 'T144'
        elseif targets <= 4 then
            return 'T145'
        endif
        return 'T146'
    elseif artGroup == 9 then
        if targets <= 3 then
            return 'T147'
        elseif targets <= 4 then
            return 'T148'
        endif
        return 'T149'
    elseif artGroup == 10 then
        if targets <= 3 then
            return 'T150'
        elseif targets <= 4 then
            return 'T151'
        endif
        return 'T152'
    elseif artGroup == 11 then
        if targets <= 3 then
            return 'T153'
        elseif targets <= 4 then
            return 'T154'
        endif
        return 'T155'
    elseif artGroup == 12 then
        if targets <= 3 then
            return 'T156'
        elseif targets <= 4 then
            return 'T157'
        endif
        return 'T158'
    endif
    return 0
endfunction

function TT_SyncNativeBarrage takes unit u returns nothing
    local integer level
    local integer heroIndex
    local integer artGroup
    local integer current
    local integer speed
    local string art
    local integer desired
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set heroIndex = TT_RegisteredHeroIndex(u)
    if GetUnitAbilityLevel(u, 'T107') <= 0 then
        call TT_ClearNativeBarrage(u)
        return
    endif
    set art = BlzGetUnitWeaponStringField(u, UNIT_WEAPON_SF_ATTACK_PROJECTILE_ART, 0)
    set speed = R2I(BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_PROJECTILE_SPEED, 0))
    set artGroup = TT_BarrageGroupFor(art, speed)
    if artGroup < 0 then
        if heroIndex >= 0 and TT_BARRAGE_GROUP_CACHE[heroIndex] != -2 then
            set TT_BARRAGE_GROUP_CACHE[heroIndex] = -2
            call TT_LogAppend("event=BARRAGE_ART_UNMATCHED hero=" + GetUnitName(u) + " art=" + art + " speed=" + I2S(speed))
            call TT_LogFlush()
        endif
        call TT_ClearNativeBarrage(u)
        return
    endif
    if heroIndex >= 0 and TT_BARRAGE_GROUP_CACHE[heroIndex] != artGroup + 1 then
        set TT_BARRAGE_GROUP_CACHE[heroIndex] = artGroup + 1
        call TT_LogAppend("event=BARRAGE_ART_GROUP hero=" + GetUnitName(u) + " group=" + I2S(artGroup) + " art=" + art + " speed=" + I2S(speed))
        call TT_LogFlush()
    endif
    set level = TT_AttributeTalentLevel(GetHeroAgi(u, true))
    set desired = TT_BarrageAbilityFor(artGroup, 3)
    if heroIndex >= 0 then
        set current = TT_BARRAGE_CURRENT[heroIndex]
    else
        set current = 0
    endif
    if current != desired then
        call TT_ClearNativeBarrage(u)
        if desired != 0 then
            call UnitAddAbility(u, desired)
            if heroIndex >= 0 then
                set TT_BARRAGE_CURRENT[heroIndex] = desired
            endif
            call TT_LogAppend("event=BARRAGE_NATIVE_SYNC hero=" + GetUnitName(u) + " agi=" + I2S(GetHeroAgi(u, true)) + " level=" + I2S(level) + " group=" + I2S(artGroup) + " art=" + art + " speed=" + I2S(speed) + " ability=" + I2S(desired))
            call TT_LogFlush()
        endif
    endif
    if GetUnitAbilityLevel(u, desired) > 0 then
        call UnitMakeAbilityPermanent(u, true, desired)
        call BlzUnitHideAbility(u, desired, true)
    endif
endfunction

function TT_SyncTalentPassive takes unit u, integer abilityId, boolean desired returns nothing
    if desired then
        if GetUnitAbilityLevel(u, abilityId) == 0 then
            call UnitAddAbility(u, abilityId)
        endif
        if GetUnitAbilityLevel(u, abilityId) > 0 then
            call UnitMakeAbilityPermanent(u, true, abilityId)
            call BlzUnitHideAbility(u, abilityId, true)
        endif
    elseif GetUnitAbilityLevel(u, abilityId) > 0 then
        call UnitRemoveAbility(u, abilityId)
    endif
endfunction

function TT_PlayerHasSummonSeal takes player p returns boolean
    local integer i = 0
    local unit h
    loop
        exitwhen i >= TT_HERO_COUNT or i >= 64
        set h = TT_HEROES[i]
        if TT_IsLiveHero(h) and GetOwningPlayer(h) == p and GetUnitAbilityLevel(h, 'T104') > 0 then
            set h = null
            return true
        endif
        set i = i + 1
    endloop
    set h = null
    return false
endfunction

function TT_ApplySummonSeal takes unit u returns nothing
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if IsUnitType(u, UNIT_TYPE_HERO) or IsUnitType(u, UNIT_TYPE_STRUCTURE) or IsUnitType(u, UNIT_TYPE_PEON) then
        return
    endif
    if not TT_PlayerHasSummonSeal(GetOwningPlayer(u)) then
        return
    endif
    if GetUnitAbilityLevel(u, 'T216') == 0 then
        call UnitAddAbility(u, 'T216')
    endif
    if GetUnitAbilityLevel(u, 'T217') == 0 then
        call UnitAddAbility(u, 'T217')
    endif
endfunction

function TT_OnSummonSealEnter takes nothing returns nothing
    call TT_ApplySummonSeal(GetTriggerUnit())
endfunction

function TT_PrimaryAttributeCode takes unit u returns integer
    if u == null or GetUnitTypeId(u) == 0 then
        return 0
    endif
    // upra: 1 = strength, 2 = intelligence, 3 = agility.
    return BlzGetUnitIntegerField(u, ConvertUnitIntegerField('upra'))
endfunction

function TT_SyncContractAttributeTalents takes unit u returns nothing
    local integer primary = TT_PrimaryAttributeCode(u)
    local boolean focused = GetUnitAbilityLevel(u, 'T501') > 0
    local boolean doubled = GetUnitAbilityLevel(u, 'T503') > 0
    call TT_SyncTalentPassive(u, 'T250', focused and primary == 1)
    call TT_SyncTalentPassive(u, 'T251', focused and primary == 3)
    call TT_SyncTalentPassive(u, 'T252', focused and primary == 2)
    call TT_SyncTalentPassive(u, 'T253', false)
    call TT_SyncTalentPassive(u, 'T254', focused and doubled and primary == 1)
    call TT_SyncTalentPassive(u, 'T255', focused and doubled and primary == 3)
    call TT_SyncTalentPassive(u, 'T256', focused and doubled and primary == 2)
    call TT_SyncTalentPassive(u, 'T259', false)
endfunction

function TT_NotifyWarglaiveTreeChanged takes unit u returns nothing
endfunction

function TT_SyncAgilityTreeMarker takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    local boolean active = TT_UnitUsesAgilityTree(u, heroIndex)
    local boolean present = GetUnitAbilityLevel(u, 'T618') > 0
    if active then
        if not present then
            call UnitAddAbility(u, 'T618')
            call UnitMakeAbilityPermanent(u, true, 'T618')
        endif
        call BlzUnitHideAbility(u, 'T618', true)
    elseif present then
        call UnitMakeAbilityPermanent(u, false, 'T618')
        call UnitRemoveAbility(u, 'T618')
    endif
    if TT_AGILITY_TALENT_TREE and active != present then
        call TT_NotifyWarglaiveTreeChanged(u)
    endif
endfunction

function TT_SyncTalentChildren takes unit u returns nothing
    local boolean critical = GetUnitAbilityLevel(u, 'T113') > 0
    local boolean vampiric = GetUnitAbilityLevel(u, 'T114') > 0
    local boolean immortal = GetUnitAbilityLevel(u, 'T112') > 0
    local boolean spellCritical = GetUnitAbilityLevel(u, 'T505') > 0
    local boolean agilitySpeed = GetUnitAbilityLevel(u, 'T601') > 0 or GetUnitAbilityLevel(u, 'T610') > 0
    local boolean agilityMove = GetUnitAbilityLevel(u, 'T601') > 0 or GetUnitAbilityLevel(u, 'T610') > 0
    local boolean agilityVigor = GetUnitAbilityLevel(u, 'T602') > 0
    call TT_SyncAgilityTreeMarker(u)
    call TT_SyncTalentPassive(u, 'T212', critical)
    call TT_SyncTalentPassive(u, 'T210', vampiric)
    call TT_SyncTalentPassive(u, 'T211', vampiric)
    call TT_SyncTalentPassive(u, 'T213', immortal)
    call TT_SyncTalentPassive(u, 'T214', immortal)
    call TT_SyncTalentPassive(u, 'T215', spellCritical)
    call TT_SyncTalentPassive(u, 'T621', agilitySpeed)
    call TT_SyncTalentPassive(u, 'T622', agilityMove)
    call TT_SyncTalentPassive(u, 'T623', agilityVigor)
    call TT_SyncTalentPassive(u, 'T624', agilityVigor)
    call TT_SyncContractAttributeTalents(u)
endfunction

function TT_SyncAttributeTalents takes unit u returns nothing
    call TT_SyncBreakthroughTalent(u)
    call TT_SyncTalentChildren(u)
endfunction

function TT_CleaveRadius takes nothing returns real
    return 350.0
endfunction

function TT_IsTalentAoeTarget takes unit caster, unit target returns boolean
    if caster == null or target == null then
        return false
    endif
    if target == caster or GetUnitTypeId(target) == 0 then
        return false
    endif
    if GetWidgetLife(target) <= 0.405 or IsUnitType(target, UNIT_TYPE_DEAD) then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_STRUCTURE) then
        return false
    endif
    if not IsUnitEnemy(target, GetOwningPlayer(caster)) then
        return false
    endif
    if BlzIsUnitInvulnerable(target) then
        return false
    endif
    return true
endfunction

function TT_OnTalentEffectExpire takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local effect fx = LoadEffectHandle(TT_FX_TABLE, GetHandleId(t), 0)
    if fx != null then
        call DestroyEffect(fx)
    endif
    call FlushChildHashtable(TT_FX_TABLE, GetHandleId(t))
    call DestroyTimer(t)
    set fx = null
    set t = null
endfunction

function TT_ShowTalentEffectAt takes string model, real x, real y returns nothing
    local timer t
    local effect fx
    if model == "" or TT_FX_TABLE == null then
        return
    endif
    set fx = AddSpecialEffect(model, x, y)
    set t = CreateTimer()
    call SaveEffectHandle(TT_FX_TABLE, GetHandleId(t), 0, fx)
    call TimerStart(t, 0.45, false, function TT_OnTalentEffectExpire)
    set t = null
    set fx = null
endfunction

function TT_ShowTalentEffectTarget takes string model, unit target returns nothing
    local timer t
    local effect fx
    if model == "" or target == null or TT_FX_TABLE == null then
        return
    endif
    set fx = AddSpecialEffectTarget(model, target, "overhead")
    set t = CreateTimer()
    call SaveEffectHandle(TT_FX_TABLE, GetHandleId(t), 0, fx)
    call TimerStart(t, 0.45, false, function TT_OnTalentEffectExpire)
    set t = null
    set fx = null
endfunction

function TT_ShowColoredTalentText takes unit target, string text, integer red, integer green, integer blue returns nothing
    local texttag tt
    if target == null then
        return
    endif
    set tt = CreateTextTag()
    call SetTextTagPosUnit(tt, target, 40.0)
    call SetTextTagText(tt, text, 0.023)
    call SetTextTagColor(tt, red, green, blue, 255)
    call SetTextTagVelocity(tt, 0.0, 0.03)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.0)
    call SetTextTagFadepoint(tt, 0.8)
    set tt = null
endfunction

function TT_ShowTalentText takes unit target, string text returns nothing
    call TT_ShowColoredTalentText(target, text, 255, 128, 0)
endfunction

function TT_ShowMagicTalentText takes unit target, string text returns nothing
    call TT_ShowColoredTalentText(target, text, 64, 160, 255)
endfunction

function TT_ApplyCleaveTalent takes unit caster, unit victim, real attackDamage returns nothing
    local group g
    local unit target
    local real x
    local real y
    local real radius
    if TT_AOE_BUSY or caster == null or victim == null or not IsUnitType(caster, UNIT_TYPE_MELEE_ATTACKER) then
        return
    endif
    set radius = TT_CleaveRadius()
    set x = GetUnitX(victim)
    set y = GetUnitY(victim)
    set g = CreateGroup()
    set TT_AOE_BUSY = true
    call GroupEnumUnitsInRange(g, x, y, radius, null)
    loop
        set target = FirstOfGroup(g)
        exitwhen target == null
        call GroupRemoveUnit(g, target)
        if target != victim and TT_IsTalentAoeTarget(caster, target) then
            call UnitDamageTarget(caster, target, attackDamage * 0.20, true, false, ATTACK_TYPE_HERO, DAMAGE_TYPE_NORMAL, WEAPON_TYPE_WHOKNOWS)
            call TT_ShowTalentEffectAt("Abilities\\Spells\\Other\\Cleave\\CleaveDamageTarget.mdl", GetUnitX(target), GetUnitY(target))
        endif
    endloop
    set TT_AOE_BUSY = false
    call DestroyGroup(g)
    set target = null
    set g = null
endfunction

function TT_ChainNextTarget takes unit caster, unit source, group hitTargets, real radius returns unit
    local group candidates = CreateGroup()
    local unit candidate
    local unit best = null
    local real x = GetUnitX(source)
    local real y = GetUnitY(source)
    local real dx
    local real dy
    local real distance
    local real bestDistance = radius * radius + 1.0
    call GroupEnumUnitsInRange(candidates, x, y, radius, null)
    loop
        set candidate = FirstOfGroup(candidates)
        exitwhen candidate == null
        call GroupRemoveUnit(candidates, candidate)
        if TT_IsTalentAoeTarget(caster, candidate) and not IsUnitInGroup(candidate, hitTargets) then
            set dx = GetUnitX(candidate) - x
            set dy = GetUnitY(candidate) - y
            set distance = dx * dx + dy * dy
            if distance < bestDistance then
                set bestDistance = distance
                set best = candidate
            endif
        endif
    endloop
    call DestroyGroup(candidates)
    set candidate = null
    return best
endfunction

function TT_OnChainExpire takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer i = 0
    local lightning bolt
    loop
        exitwhen i >= 4
        set bolt = LoadLightningHandle(TT_FX_TABLE, GetHandleId(t), 10 + i)
        if bolt != null then
            call DestroyLightning(bolt)
        endif
        set i = i + 1
    endloop
    call FlushChildHashtable(TT_FX_TABLE, GetHandleId(t))
    call DestroyTimer(t)
    set bolt = null
    set t = null
endfunction

function TT_ApplyChainTalent takes unit caster, unit victim, real attackDamage returns nothing
    local integer level
    local integer maximumTargets
    local integer jump = 1
    local real chainDamage
    local real radius
    local unit source
    local unit target
    local group hitTargets
    local timer t = null
    local lightning bolt
    local real sourceX
    local real sourceY
    local real targetX
    local real targetY
    local real beforeLife
    local real afterLife
    if TT_AOE_BUSY or caster == null or victim == null then
        return
    endif
    set level = TT_AttributeTalentLevel(GetHeroAgi(caster, true))
    set maximumTargets = TT_ChainTargetCount(level)
    set chainDamage = attackDamage * I2R(TT_ChainDamagePercent(level)) * 0.01
    set radius = TT_ChainRadius(level)
    set source = victim
    set hitTargets = CreateGroup()
    call GroupAddUnit(hitTargets, victim)
    if TT_FX_TABLE != null then
        set t = CreateTimer()
    endif
    set TT_AOE_BUSY = true
    loop
        set target = TT_ChainNextTarget(caster, source, hitTargets, radius)
        exitwhen target == null or jump > maximumTargets
        call GroupAddUnit(hitTargets, target)
        set sourceX = GetUnitX(source)
        set sourceY = GetUnitY(source)
        set targetX = GetUnitX(target)
        set targetY = GetUnitY(target)
        if t != null then
            set bolt = AddLightningEx("CLPB", true, sourceX, sourceY, GetUnitFlyHeight(source) + 60.0, targetX, targetY, GetUnitFlyHeight(target) + 60.0)
            call SaveLightningHandle(TT_FX_TABLE, GetHandleId(t), 9 + jump, bolt)
        endif
        set beforeLife = GetWidgetLife(target)
        call UnitDamageTarget(caster, target, chainDamage, true, false, ATTACK_TYPE_HERO, DAMAGE_TYPE_NORMAL, WEAPON_TYPE_WHOKNOWS)
        set afterLife = GetWidgetLife(target)
        call TT_ShowTalentText(target, "-" + I2S(R2I(chainDamage)))
        call TT_LogAppend("event=CHAIN_HIT hero=" + GetUnitName(caster) + " victim=" + GetUnitName(target) + " agi=" + I2S(GetHeroAgi(caster, true)) + " level=" + I2S(level) + " jump=" + I2S(jump) + " damage=" + R2S(chainDamage) + " lifeBefore=" + R2S(beforeLife) + " lifeAfter=" + R2S(afterLife))
        set source = target
        set target = null
        set jump = jump + 1
    endloop
    set TT_AOE_BUSY = false
    if t != null then
        call TimerStart(t, 0.30, false, function TT_OnChainExpire)
    endif
    call DestroyGroup(hitTargets)
    set bolt = null
    set source = null
    set target = null
    set hitTargets = null
    set t = null
endfunction

function TT_BreakthroughWarStomp takes unit caster, unit victim returns nothing
    local group g
    local unit target
    local unit dummy
    local real x = GetUnitX(victim)
    local real y = GetUnitY(victim)
    local real damage
    local integer hitCount = 0
    local boolean wasBusy = TT_AOE_BUSY
    local real beforeLife
    local real afterLife
    if caster == null or victim == null then
        return
    endif
    set damage = I2R(TT_BreakthroughDamage())
    set g = CreateGroup()
    set TT_AOE_BUSY = true
    call GroupEnumUnitsInRange(g, x, y, 250.0, null)
    loop
        set target = FirstOfGroup(g)
        exitwhen target == null
        call GroupRemoveUnit(g, target)
        if TT_IsTalentAoeTarget(caster, target) then
            set beforeLife = GetWidgetLife(target)
            call UnitDamageTarget(caster, target, damage, true, false, ATTACK_TYPE_HERO, DAMAGE_TYPE_NORMAL, WEAPON_TYPE_WHOKNOWS)
            set afterLife = GetWidgetLife(target)
            set hitCount = hitCount + 1
            call TT_LogAppend("event=BREAKTHROUGH_HIT hero=" + GetUnitName(caster) + " victim=" + GetUnitName(target) + " damage=" + R2S(damage) + " lifeBefore=" + R2S(beforeLife) + " lifeAfter=" + R2S(afterLife))
        endif
    endloop
    set TT_AOE_BUSY = wasBusy
    set dummy = CreateUnit(GetOwningPlayer(caster), 'n100', x, y, 0.0)
    if dummy != null then
        call UnitAddAbility(dummy, 'T119')
        call IssueImmediateOrder(dummy, "stomp")
        call UnitApplyTimedLife(dummy, 'BTLF', 0.50)
    endif
    call TT_ShowTalentEffectAt("Abilities\\Spells\\Orc\\WarStomp\\WarStompCaster.mdl", x, y)
    call TT_LogAppend("event=BREAKTHROUGH_STOMP hero=" + GetUnitName(caster) + " damage=" + R2S(damage) + " radius=250.0 stun=1.0 hits=" + I2S(hitCount))
    call TT_LogFlush()
    call DestroyGroup(g)
    set dummy = null
    set target = null
    set g = null
endfunction

function TT_ApplyBreakthroughTalent takes unit caster, unit victim returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(caster)
    local integer stacks
    local real now = TimerGetElapsed(TT_LOG_CLOCK)
    if TT_AOE_BUSY or caster == null or victim == null or heroIndex < 0 then
        return
    endif
    if TT_BREAKTHROUGH_TARGET[heroIndex] != victim or now > TT_BREAKTHROUGH_EXPIRE[heroIndex] then
        set stacks = 1
    elseif TT_BREAKTHROUGH_STACKS[heroIndex] >= 5 then
        call TT_BreakthroughWarStomp(caster, victim)
        set stacks = 0
    else
        set stacks = TT_BREAKTHROUGH_STACKS[heroIndex] + 1
    endif
    set TT_BREAKTHROUGH_TARGET[heroIndex] = victim
    set TT_BREAKTHROUGH_EXPIRE[heroIndex] = now + 3.0
    call TT_SetBreakthroughStacks(caster, heroIndex, stacks)
    call TT_LogAppend("event=BREAKTHROUGH_STACK hero=" + GetUnitName(caster) + " victim=" + GetUnitName(victim) + " stacks=" + I2S(stacks) + " attackSpeedPct=" + I2S(stacks * 7))
    call TT_LogFlush()
endfunction

function TT_ApplyIncinerateTalent takes unit caster, unit victim returns nothing
    local integer heroIndex
    local integer stacks
    local real now
    local real bonus
    local real beforeLife
    local real afterLife
    if TT_AOE_BUSY or caster == null or victim == null then
        return
    endif
    set heroIndex = TT_RegisteredHeroIndex(caster)
    if heroIndex < 0 then
        return
    endif
    set now = TimerGetElapsed(TT_LOG_CLOCK)
    if TT_INCIN_TARGET[heroIndex] != victim or now > TT_INCIN_EXPIRE[heroIndex] then
        set stacks = 1
    else
        set stacks = TT_INCIN_STACKS[heroIndex] + 1
    endif
    if stacks > 5 then
        set stacks = 5
    endif
    set TT_INCIN_TARGET[heroIndex] = victim
    set TT_INCIN_STACKS[heroIndex] = stacks
    set TT_INCIN_EXPIRE[heroIndex] = now + 4.0
    set bonus = I2R(stacks * 6)
    set beforeLife = GetWidgetLife(victim)
    set TT_AOE_BUSY = true
    call UnitDamageTarget(caster, victim, bonus, true, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_FIRE, WEAPON_TYPE_WHOKNOWS)
    set TT_AOE_BUSY = false
    set afterLife = GetWidgetLife(victim)
    call TT_ShowMagicTalentText(victim, I2S(R2I(bonus)))
    call TT_ShowTalentEffectTarget("Abilities\\Spells\\Other\\Incinerate\\IncinerateBuff.mdx", victim)
    call TT_LogAppend("event=INCINERATE_HIT hero=" + GetUnitName(caster) + " victim=" + GetUnitName(victim) + " stack=" + I2S(stacks) + " bonus=" + R2S(bonus) + " lifeBefore=" + R2S(beforeLife) + " lifeAfter=" + R2S(afterLife))
    call TT_LogFlush()
endfunction

function TT_ExplodeIncinerateTalent takes unit caster, unit victim, integer heroIndex returns nothing
    local group g
    local unit target
    local real x
    local real y
    local real damage
    local boolean wasBusy = TT_AOE_BUSY
    local integer hitCount = 0
    local real beforeLife
    local real afterLife
    if caster == null or victim == null then
        return
    endif
    set x = GetUnitX(victim)
    set y = GetUnitY(victim)
    set damage = 120.0
    set g = CreateGroup()
    set TT_AOE_BUSY = true
    call TT_ShowTalentEffectAt("Abilities\\Spells\\Other\\Incinerate\\FireLordDeathExplode.mdx", x, y)
    call TT_LogAppend("event=INCINERATE_EXPLODE hero=" + GetUnitName(caster) + " victim=" + GetUnitName(victim) + " damage=" + R2S(damage))
    call GroupEnumUnitsInRange(g, x, y, 250.0, null)
    loop
        set target = FirstOfGroup(g)
        exitwhen target == null
        call GroupRemoveUnit(g, target)
        if target != victim and TT_IsTalentAoeTarget(caster, target) then
            set beforeLife = GetWidgetLife(target)
            call UnitDamageTarget(caster, target, damage, true, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_FIRE, WEAPON_TYPE_WHOKNOWS)
            set afterLife = GetWidgetLife(target)
            set hitCount = hitCount + 1
            call TT_ShowMagicTalentText(target, "-" + I2S(R2I(damage)))
            call TT_LogAppend("event=INCINERATE_EXPLODE_HIT index=" + I2S(hitCount) + " target=" + GetUnitName(target) + " expected=" + R2S(damage) + " lifeBefore=" + R2S(beforeLife) + " lifeAfter=" + R2S(afterLife))
        endif
    endloop
    set TT_AOE_BUSY = wasBusy
    call DestroyGroup(g)
    set TT_INCIN_TARGET[heroIndex] = null
    set TT_INCIN_STACKS[heroIndex] = 0
    set TT_INCIN_EXPIRE[heroIndex] = 0.0
    call TT_LogAppend("event=INCINERATE_EXPLODE_END hero=" + GetUnitName(caster) + " hits=" + I2S(hitCount))
    call TT_LogFlush()
    set target = null
    set g = null
endfunction

function TT_OnAnyUnitDeath takes nothing returns nothing
    local unit victim = GetTriggerUnit()
    local unit caster
    local integer i = 0
    if victim == null then
        return
    endif
    loop
        exitwhen i >= TT_HERO_COUNT
        set caster = TT_HEROES[i]
        if caster != null and TT_INCIN_TARGET[i] == victim and TimerGetElapsed(TT_LOG_CLOCK) <= TT_INCIN_EXPIRE[i] then
            call TT_ExplodeIncinerateTalent(caster, victim, i)
        endif
        set i = i + 1
    endloop
    set caster = null
    set victim = null
endfunction

function TT_IsArtifactItem takes integer itemId returns boolean
    return itemId == 'I103' or itemId == 'I105' or itemId == 'I106' or itemId == 'I107' or itemId == 'I108' or itemId == 'I109'
endfunction

function TT_IsUnsealItem takes integer itemId returns boolean
    return itemId == 'I10A'
endfunction

function TT_SealedArtifactFor takes integer itemId returns integer
    if itemId == 'I107' then
        return 'I103'
    elseif itemId == 'I108' then
        return 'I106'
    elseif itemId == 'I109' then
        return 'I105'
    endif
    return 0
endfunction

function TT_FullArtifactFor takes integer itemId returns integer
    if itemId == 'I103' then
        return 'I107'
    elseif itemId == 'I106' then
        return 'I108'
    elseif itemId == 'I105' then
        return 'I109'
    endif
    return 0
endfunction

function TT_InventoryCountAll takes unit u, integer itemId returns integer
    local integer i = 0
    local integer bagSize = 0
    local integer count = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return 0
    endif
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null and GetItemTypeId(it) == itemId then
            set count = count + 1
        endif
        set i = i + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set i = 0
    loop
        exitwhen i >= bagSize or i >= 30
        set it = UnitItemInBagSlot(u, i)
        if it != null and GetItemTypeId(it) == itemId then
            set count = count + 1
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(i))
        if it != null and GetItemTypeId(it) == itemId then
            set count = count + 1
        endif
        set i = i + 1
    endloop
    set it = null
    return count
endfunction

function TT_IsBaseIncitingTotemItem takes integer itemId returns boolean
    return itemId == 'I10B'
endfunction

function TT_IsExcellentIncitingTotemItem takes integer itemId returns boolean
    return itemId == 'I10D'
endfunction

function TT_IsIncitingTotemItem takes integer itemId returns boolean
    return TT_IsBaseIncitingTotemItem(itemId) or TT_IsExcellentIncitingTotemItem(itemId)
endfunction

function TT_IncitingTotemItemId takes unit u returns integer
    if GetUnitAbilityLevel(u, 'T503') > 0 or TT_InventoryCountAll(u, 'I10D') > 0 then
        return 'I10D'
    endif
    return 'I10B'
endfunction

function TT_PlayerHasEngineeringAuthorization takes player p returns boolean
    local integer i = 0
    local unit h
    loop
        exitwhen i >= TT_HERO_COUNT or i >= 64
        set h = TT_HEROES[i]
        if TT_IsLiveHero(h) and GetOwningPlayer(h) == p and (GetUnitAbilityLevel(h, 'T503') > 0 or TT_InventoryCountAll(h, 'I10D') > 0) then
            set h = null
            return true
        endif
        set i = i + 1
    endloop
    set h = null
    return false
endfunction

function TT_SyncEngineeringAuthorization takes unit u returns nothing
    local player p
    local integer allowed = 0
    if not TT_IsLiveHero(u) then
        return
    endif
    set p = GetOwningPlayer(u)
    call SetPlayerTechMaxAllowed(p, 'R0EV', 1)
    if TT_PlayerHasEngineeringAuthorization(p) then
        set allowed = 1
        call SetPlayerTechResearched(p, 'R0EV', 1)
    else
        set allowed = 0
        call SetPlayerTechResearched(p, 'R0EV', 0)
    endif
    call SetPlayerTechMaxAllowed(p, 'R0ES', allowed)
    call SetPlayerTechMaxAllowed(p, 'R0ET', allowed)
    call SetPlayerTechMaxAllowed(p, 'R0EU', allowed)
    set p = null
endfunction

function TT_ClearTalentArtifact takes unit u returns nothing
    local integer i = 0
    local integer bagSize = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null and (TT_IsArtifactItem(GetItemTypeId(it)) or TT_IsUnsealItem(GetItemTypeId(it)) or TT_IsIncitingTotemItem(GetItemTypeId(it))) then
            call UnitRemoveItem(u, it)
            call RemoveItem(it)
            set it = null
        endif
        set i = i + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set i = 0
    loop
        exitwhen i >= bagSize or i >= 30
        set it = UnitItemInBagSlot(u, i)
        if it != null and (TT_IsArtifactItem(GetItemTypeId(it)) or TT_IsUnsealItem(GetItemTypeId(it)) or TT_IsIncitingTotemItem(GetItemTypeId(it))) then
            call UnitRemoveItem(u, it)
            call RemoveItem(it)
            set it = null
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(i))
        if it != null and (TT_IsArtifactItem(GetItemTypeId(it)) or TT_IsUnsealItem(GetItemTypeId(it)) or TT_IsIncitingTotemItem(GetItemTypeId(it))) then
            call UnitRemoveItem(u, it)
            call RemoveItem(it)
            set it = null
        endif
        set i = i + 1
    endloop
    set it = null
endfunction

function TT_ClearTalentMilestones takes unit u returns nothing
    local integer i = 0
    loop
        exitwhen i >= TT_POINT_COUNT
        if GetUnitAbilityLevel(u, TT_LEVEL_MARKERS[i]) > 0 then
            call UnitRemoveAbility(u, TT_LEVEL_MARKERS[i])
        endif
        set i = i + 1
    endloop
endfunction

function TT_TalentAbilityId takes integer abilityCode returns integer
    return 'T000' + (abilityCode / 100) * 65536 + ((abilityCode / 10) - (abilityCode / 100) * 10) * 256 + (abilityCode - (abilityCode / 10) * 10)
endfunction

function TT_ChoiceWeight takes integer tier returns integer
    local integer weight = 1
    local integer i = 0
    loop
        exitwhen i >= tier
        set weight = weight * 8
        set i = i + 1
    endloop
    return weight
endfunction

function TT_TierSlot takes integer tier returns integer
    if tier == 1 then
        return 2
    elseif tier == 2 then
        return 1
    endif
    return tier
endfunction

function TT_TierNodeCode takes integer tier, integer choice returns integer
    if TT_ARTIFACT_CONTRACT and tier == 1 then
        return 500 + choice
    endif
    if TT_ARTIFACT_CONTRACT and tier == 5 then
        return 503 + choice
    endif
    return 100 + TT_TierSlot(tier) * 3 + choice
endfunction

function TT_AgilityTierNodeCode takes integer tier, integer choice returns integer
    if tier == 2 then
        if choice == 0 then
            return 606
        elseif choice == 1 then
            return 609
        endif
        return 610
    elseif tier == 3 then
        if choice == 0 then
            return 607
        elseif choice == 1 then
            return 608
        endif
        return 611
    endif
    return 600 + tier * 3 + choice
endfunction

function TT_UnitTierNodeCode takes unit u, integer tier, integer choice returns integer
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    if TT_UnitUsesAgilityTree(u, heroIndex) then
        return TT_AgilityTierNodeCode(tier, choice)
    endif
    if heroIndex >= 0 and TT_UnitUsesDemonHunterTree(u, heroIndex) and tier < 4 then
        return TT_DemonHunterNodeCode(tier * 3 + choice)
    endif
    return TT_TierNodeCode(tier, choice)
endfunction

function TT_ReadTierChoice takes unit u, integer tier returns integer
    local integer choice = 0
    loop
        exitwhen choice >= 3
        if GetUnitAbilityLevel(u, TT_TalentAbilityId(TT_UnitTierNodeCode(u, tier, choice))) > 0 then
            return choice + 1
        endif
        set choice = choice + 1
    endloop
    return 0
endfunction

function TT_SelectedTierCount takes unit u returns integer
    local integer tier = 0
    local integer count = 0
    loop
        exitwhen tier >= 6
        if TT_ReadTierChoice(u, tier) > 0 then
            set count = count + 1
        endif
        set tier = tier + 1
    endloop
    return count
endfunction

function TT_ReadTalentMask takes unit u returns integer
    local integer tier = 0
    local integer choice = 0
    local integer mask = 0
    loop
        exitwhen tier >= 6
        set choice = TT_ReadTierChoice(u, tier)
        if choice > 0 then
            set mask = mask + choice * TT_ChoiceWeight(tier)
        endif
        set tier = tier + 1
    endloop
    return mask
endfunction

function TT_HideSelectedTalentAbilities takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    local integer tier = 0
    local integer choice = 0
    local integer abilityId = 0
    if heroIndex >= 0 and TT_TALENT_UI_PRIMING[heroIndex] then
        return
    endif
    loop
        exitwhen tier >= 6
        set choice = TT_ReadTierChoice(u, tier)
        if choice > 0 then
            set abilityId = TT_TalentAbilityId(TT_UnitTierNodeCode(u, tier, choice - 1))
            if GetUnitAbilityLevel(u, abilityId) > 0 then
                call BlzUnitHideAbility(u, abilityId, true)
                call TT_LogAppend("event=TALENT_SELECTED_ABILITY_HIDDEN hero=" + GetUnitName(u) + " tier=" + I2S(tier) + " choice=" + I2S(choice) + " ability=" + I2S(abilityId))
            endif
        endif
        set tier = tier + 1
    endloop
    call TT_HideFifthTierAbilities(u)
endfunction

function TT_RecomputeUnspentPoints takes unit u, integer heroIndex, string reason returns nothing
    local integer selected = TT_SelectedTierCount(u)
    local integer balance = TT_AwardedCount(heroIndex) - selected
    if balance < 0 then
        set balance = 0
    endif
    set TT_UNSPENT_POINTS[heroIndex] = balance
    set TT_SELECTED_TIER_COUNT[heroIndex] = selected
    call TT_LogAppend("event=TALENT_POINTS_BALANCE hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " awarded=" + I2S(TT_AwardedCount(heroIndex)) + " selected=" + I2S(selected) + " unspent=" + I2S(balance) + " reason=" + reason)
endfunction

function TT_SavedTierChoice takes integer heroIndex, integer tier returns integer
    local integer weight = TT_ChoiceWeight(tier)
    local integer choice = TT_TALENT_MASK[heroIndex] / weight
    return choice - (choice / 8) * 8
endfunction

function TT_MakeTalentPermanent takes unit u, integer abilityId returns nothing
    if GetUnitAbilityLevel(u, abilityId) > 0 then
        call UnitMakeAbilityPermanent(u, true, abilityId)
    endif
endfunction

function TT_PreserveTalentNodes takes unit u returns nothing
    local integer i = 0
    loop
        exitwhen i >= 18
        call TT_MakeTalentPermanent(u, TT_TalentAbilityId(100 + i))
        set i = i + 1
    endloop
    set i = 500
    loop
        exitwhen i > 505
        call TT_MakeTalentPermanent(u, TT_TalentAbilityId(i))
        set i = i + 1
    endloop
    set i = 600
    loop
        exitwhen i > 619
        call TT_MakeTalentPermanent(u, TT_TalentAbilityId(i))
        set i = i + 1
    endloop
    set i = 620
    loop
        exitwhen i > 624
        call TT_MakeTalentPermanent(u, TT_TalentAbilityId(i))
        set i = i + 1
    endloop
    set i = 0
    if TT_MELEE_HERO_TALENTS and TT_UnitUsesDemonHunterTree(u, TT_RegisteredHeroIndex(u)) then
        loop
            exitwhen i >= 12
            call TT_MakeTalentPermanent(u, TT_DemonHunterNodeCode(i))
            set i = i + 1
        endloop
    endif
    set i = 0
    loop
        exitwhen i >= 16
        call TT_MakeTalentPermanent(u, TT_TalentAbilityId(200 + i))
        set i = i + 1
    endloop
    set i = 250
    loop
        exitwhen i > 256
        call TT_MakeTalentPermanent(u, TT_TalentAbilityId(i))
        set i = i + 1
    endloop
    call TT_MakeTalentPermanent(u, TT_TalentAbilityId(259))
endfunction

function TT_SelectionText takes unit u, integer heroIndex returns string
    local integer tier = 0
    local integer choice = 0
    local string result = ""
    loop
        exitwhen tier >= 6
        set choice = TT_ReadTierChoice(u, tier)
        if choice == 0 then
            set choice = TT_SavedTierChoice(heroIndex, tier)
        endif
        if tier > 0 then
            set result = result + ","
        endif
        set result = result + I2S(choice)
        set tier = tier + 1
    endloop
    return result
endfunction

function TT_ActualSelectionText takes unit u returns string
    local integer tier = 0
    local integer choice = 0
    local string result = ""
    loop
        exitwhen tier >= 6
        set choice = TT_ReadTierChoice(u, tier)
        if tier > 0 then
            set result = result + ","
        endif
        set result = result + I2S(choice)
        set tier = tier + 1
    endloop
    return result
endfunction

function TT_LogHeroState takes unit u, integer heroIndex, string eventName returns nothing
    local string ownerName = "none"
    if u == null or heroIndex < 0 then
        call TT_LogAppend("event=" + eventName + " hero=none index=" + I2S(heroIndex))
        return
    endif
    set ownerName = GetPlayerName(GetOwningPlayer(u))
    call TT_LogAppend("event=" + eventName + " hero=" + GetUnitName(u) + " owner=" + ownerName + " level=" + I2S(GetHeroLevel(u)) + " index=" + I2S(heroIndex) + " Q=" + I2S(GetUnitAbilityLevel(u, TT_UnitTalentId(u, heroIndex))) + " earned=" + I2S(TT_EarnedTalentPoints(u)) + " unspent=" + I2S(TT_UNSPENT_POINTS[heroIndex]) + " mask=" + I2S(TT_TALENT_MASK[heroIndex]) + " actual=" + TT_ActualSelectionText(u) + " saved=" + TT_SelectionText(u, heroIndex))
endfunction

function TT_EnsureTalentChild takes unit u, integer abilityCode returns nothing
    local integer abilityId = TT_TalentAbilityId(abilityCode)
    if GetUnitAbilityLevel(u, abilityId) == 0 then
        call UnitAddAbility(u, abilityId)
    endif
    call TT_MakeTalentPermanent(u, abilityId)
    call BlzUnitHideAbility(u, abilityId, true)
endfunction

function TT_CaptureTalentState takes unit u returns nothing
    local integer heroIndex = TT_RegisterHero(u)
    local integer tier = 0
    local integer choice = 0
    local integer level = 0
    local integer selected = 0
    local integer weight = 1
    local integer mask = 0
    local integer abilityId = 0
    local integer previousMask = 0
    if heroIndex < 0 then
        return
    endif
    set previousMask = TT_TALENT_MASK[heroIndex]
    loop
        exitwhen tier >= 6
        set choice = TT_ReadTierChoice(u, tier)
        if choice == 0 then
            set choice = TT_SavedTierChoice(heroIndex, tier)
        endif
        if choice > 0 then
            set weight = TT_ChoiceWeight(tier)
            set mask = mask + choice * weight
        endif
        set tier = tier + 1
    endloop
    set TT_TALENT_MASK[heroIndex] = mask
    set level = TT_SyncAwardedFromMarkers(u)
    set selected = TT_SelectedTierCount(u)
    if selected > level then
        call TT_MarkAwardedToCount(heroIndex, selected)
        set level = TT_AwardedCount(heroIndex)
        call TT_LogAppend("event=TALENT_INFER_AWARDED index=" + I2S(heroIndex) + " selected=" + I2S(selected) + " earned=" + I2S(level))
    endif
    set TT_EARNED_POINTS[heroIndex] = level
    set TT_SELECTED_TIER_COUNT[heroIndex] = selected
    set level = level - selected
    if level < 0 then
        set level = 0
    endif
    set TT_UNSPENT_POINTS[heroIndex] = level
    set level = GetUnitAbilityLevel(u, TT_UnitTalentId(u, heroIndex))
    if level > TT_TALENT_MASTER_LEVEL[heroIndex] then
        set TT_TALENT_MASTER_LEVEL[heroIndex] = level
    endif
    call TT_PreserveTalentNodes(u)
    call TT_HideSelectedTalentAbilities(u)
    if mask != previousMask and TT_AGILITY_TALENT_TREE then
        call TT_NotifyWarglaiveTreeChanged(u)
    endif
endfunction

function TT_CampaignCaptureTalentForStore takes unit u returns nothing
    local integer heroIndex = -1
    local integer tier = 0
    local integer choice = 0
    local integer weight = 1
    local integer mask = 0
    local integer awarded = 0
    local integer selected = 0
    local integer earned = 0
    local integer unspent = 0
    local integer master = 1
    if u == null or GetUnitTypeId(u) == 0 or not TT_IsTalentHero(u) then
        return
    endif
    set heroIndex = TT_RegisterHeroCore(u, true)
    if heroIndex < 0 then
        return
    endif
    set TT_TREE_KIND[heroIndex] = TT_UnitTalentTree(u, heroIndex)
    set TT_TREE_KIND_SET[heroIndex] = true
    loop
        exitwhen tier >= 6
        set choice = TT_ReadTierChoice(u, tier)
        if choice == 0 then
            set choice = TT_SavedTierChoice(heroIndex, tier)
        endif
        if choice > 0 then
            set weight = TT_ChoiceWeight(tier)
            set mask = mask + choice * weight
        endif
        set tier = tier + 1
    endloop
    set TT_TALENT_MASK[heroIndex] = mask
    set awarded = TT_SyncAwardedFromMarkers(u)
    set selected = TT_SelectedTierCount(u)
    if selected > awarded then
        call TT_MarkAwardedToCount(heroIndex, selected)
    endif
    set earned = TT_AwardedCount(heroIndex)
    set unspent = earned - selected
    if unspent < 0 then
        set unspent = 0
    endif
    set TT_EARNED_POINTS[heroIndex] = earned
    set TT_SELECTED_TIER_COUNT[heroIndex] = selected
    set TT_UNSPENT_POINTS[heroIndex] = unspent
    set master = GetUnitAbilityLevel(u, TT_UnitTalentId(u, heroIndex))
    if master > TT_TALENT_MASTER_LEVEL[heroIndex] then
        set TT_TALENT_MASTER_LEVEL[heroIndex] = master
    elseif TT_TALENT_MASTER_LEVEL[heroIndex] < 1 then
        set TT_TALENT_MASTER_LEVEL[heroIndex] = 1
    endif
    call TT_LogAppend("event=CAMPAIGN_PRESTORE_TALENT_CAPTURED hero=" + GetUnitName(u) + " tree=" + I2S(TT_TREE_KIND[heroIndex]) + " mask=" + I2S(mask) + " awarded=" + I2S(earned) + " selected=" + I2S(selected) + " unspent=" + I2S(unspent))
    call TT_LogFlush()
endfunction

function TT_RestoreTalentState takes unit u returns nothing
    local integer heroIndex = TT_RegisterHero(u)
    local integer tier = 0
    local integer choice = 0
    local integer abilityId = 0
    if heroIndex < 0 then
        return
    endif
    loop
        exitwhen tier >= 6
        set choice = TT_SavedTierChoice(heroIndex, tier)
        if choice > 0 then
            set abilityId = TT_TalentAbilityId(TT_UnitTierNodeCode(u, tier, choice - 1))
            if GetUnitAbilityLevel(u, abilityId) == 0 then
                call UnitAddAbility(u, abilityId)
            endif
            call TT_MakeTalentPermanent(u, abilityId)
            if abilityId == 'T100' then
                call TT_EnsureTalentChild(u, 200)
                call TT_EnsureTalentChild(u, 201)
            elseif abilityId == 'T101' then
                call TT_EnsureTalentChild(u, 202)
                call TT_EnsureTalentChild(u, 203)
            elseif abilityId == 'T102' then
                call TT_EnsureTalentChild(u, 204)
                call TT_EnsureTalentChild(u, 205)
                call TT_EnsureTalentChild(u, 206)
                call TT_EnsureTalentChild(u, 207)
            elseif abilityId == 'T105' then
                call TT_EnsureTalentChild(u, 208)
                call TT_EnsureTalentChild(u, 209)
            elseif abilityId == 'T114' then
                call TT_EnsureTalentChild(u, 210)
                call TT_EnsureTalentChild(u, 211)
            endif
        endif
        set tier = tier + 1
    endloop
    call TT_HideTalentBooks(u)
    call TT_SyncTalentChildren(u)
    call TT_HideSelectedTalentAbilities(u)
    if TT_AGILITY_TALENT_TREE then
        call TT_NotifyWarglaiveTreeChanged(u)
    endif
endfunction

function TT_EnsureTalentMaster takes unit u, integer heroIndex returns nothing
    local integer talentId = TT_UnitTalentId(u, heroIndex)
    local integer genericId = TT_TalentId(heroIndex)
    local integer hunterId = TT_DemonHunterTalentId(heroIndex)
    local integer agilityId = TT_AgilityTalentId(heroIndex)
    local integer desired = TT_TALENT_MASTER_LEVEL[heroIndex]
    local integer level = 0
    if talentId != genericId then
        call UnitMakeAbilityPermanent(u, false, genericId)
        call UnitRemoveAbility(u, genericId)
    endif
    if talentId != hunterId then
        call UnitMakeAbilityPermanent(u, false, hunterId)
        call UnitRemoveAbility(u, hunterId)
    endif
    if talentId != agilityId then
        call UnitMakeAbilityPermanent(u, false, agilityId)
        call UnitRemoveAbility(u, agilityId)
    endif
    if GetUnitAbilityLevel(u, talentId) == 0 then
        call UnitAddAbility(u, talentId)
    endif
    set level = GetUnitAbilityLevel(u, talentId)
    if level > 0 then
        if level > desired then
            set desired = level
        endif
        if desired > level then
            call SetUnitAbilityLevel(u, talentId, desired)
            call TT_LogAppend("event=TALENT_MASTER_RAISE hero=" + GetUnitName(u) + " from=" + I2S(level) + " to=" + I2S(desired))
            call TT_LogFlush()
            set level = desired
        endif
        if level > TT_TALENT_MASTER_LEVEL[heroIndex] then
            set TT_TALENT_MASTER_LEVEL[heroIndex] = level
        endif
        call UnitMakeAbilityPermanent(u, true, talentId)
    endif
endfunction

function TT_CampaignSelectedNodeMatches takes unit u, integer heroIndex, integer abilityId returns boolean
    local integer tier = 0
    local integer choice = 0
    loop
        exitwhen tier >= 6
        set choice = TT_SavedTierChoice(heroIndex, tier)
        if choice > 0 then
            if abilityId == TT_TalentAbilityId(TT_UnitTierNodeCode(u, tier, choice - 1)) then
                return true
            endif
        endif
        set tier = tier + 1
    endloop
    return false
endfunction

function TT_CampaignNormalizeUnitForStore takes unit u returns nothing
    local integer heroIndex = -1
    local integer treeKind = TT_TREE_KIND_COMMON
    local integer tier = 0
    local integer choice = 0
    local integer abilityId = 0
    local integer masterLevel = 1
    local integer mask = 0
    local integer awarded = 0
    local integer i = 0
    if u == null or GetUnitTypeId(u) == 0 or not TT_IsTalentHero(u) then
        return
    endif
    set heroIndex = TT_RegisterHero(u)
    if heroIndex < 0 then
        return
    endif
    set treeKind = TT_UnitTalentTree(u, heroIndex)
    set TT_TREE_KIND[heroIndex] = treeKind
    set TT_TREE_KIND_SET[heroIndex] = true
    call TT_CaptureTalentState(u)
    set mask = TT_TALENT_MASK[heroIndex]
    set awarded = TT_AWARDED_MASK[heroIndex]
    set masterLevel = GetUnitAbilityLevel(u, TT_UnitTalentId(u, heroIndex))
    if masterLevel < 1 then
        set masterLevel = 1
    endif
    set TT_TALENT_MASTER_LEVEL[heroIndex] = masterLevel
    call TT_EnsureTalentMaster(u, heroIndex)
    set i = 0
    loop
        exitwhen i >= 18
        if not TT_CampaignSelectedNodeMatches(u, heroIndex, TT_TalentAbilityId(100 + i)) then
            call UnitRemoveAbility(u, TT_TalentAbilityId(100 + i))
        endif
        set i = i + 1
    endloop
    set i = 500
    loop
        exitwhen i > 505
        if not TT_CampaignSelectedNodeMatches(u, heroIndex, TT_TalentAbilityId(i)) then
            call UnitRemoveAbility(u, TT_TalentAbilityId(i))
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 16
        call UnitRemoveAbility(u, TT_TalentAbilityId(200 + i))
        set i = i + 1
    endloop
    set i = 250
    loop
        exitwhen i > 256
        call UnitRemoveAbility(u, TT_TalentAbilityId(i))
        set i = i + 1
    endloop
    call UnitRemoveAbility(u, TT_TalentAbilityId(259))
    set i = 600
    loop
        exitwhen i > 624
        if not TT_CampaignSelectedNodeMatches(u, heroIndex, TT_TalentAbilityId(i)) then
            call UnitRemoveAbility(u, TT_TalentAbilityId(i))
        endif
        set i = i + 1
    endloop
    call UnitRemoveAbility(u, 'T405')
    set i = 0
    loop
        exitwhen i >= TT_POINT_COUNT
        call UnitRemoveAbility(u, TT_LEVEL_MARKERS[i])
        set i = i + 1
    endloop
    set tier = 0
    loop
        exitwhen tier >= 6
        set choice = TT_SavedTierChoice(heroIndex, tier)
        if choice > 0 then
            set abilityId = TT_TalentAbilityId(TT_UnitTierNodeCode(u, tier, choice - 1))
            if GetUnitAbilityLevel(u, abilityId) == 0 then
                call UnitAddAbility(u, abilityId)
            endif
            call UnitMakeAbilityPermanent(u, true, abilityId)
            if abilityId == 'T100' then
                call TT_EnsureTalentChild(u, 200)
                call TT_EnsureTalentChild(u, 201)
            elseif abilityId == 'T101' then
                call TT_EnsureTalentChild(u, 202)
                call TT_EnsureTalentChild(u, 203)
            elseif abilityId == 'T102' then
                call TT_EnsureTalentChild(u, 204)
                call TT_EnsureTalentChild(u, 205)
                call TT_EnsureTalentChild(u, 206)
                call TT_EnsureTalentChild(u, 207)
            elseif abilityId == 'T105' then
                call TT_EnsureTalentChild(u, 208)
                call TT_EnsureTalentChild(u, 209)
            elseif abilityId == 'T114' then
                call TT_EnsureTalentChild(u, 210)
                call TT_EnsureTalentChild(u, 211)
            endif
        endif
        set tier = tier + 1
    endloop
    call TT_EnsureTalentMaster(u, heroIndex)
    set i = 0
    loop
        exitwhen i >= TT_POINT_COUNT
        if TT_IsAwarded(heroIndex, i) then
            call UnitAddAbility(u, TT_LEVEL_MARKERS[i])
            call UnitMakeAbilityPermanent(u, true, TT_LEVEL_MARKERS[i])
            call BlzUnitHideAbility(u, TT_LEVEL_MARKERS[i], true)
        endif
        set i = i + 1
    endloop
    if GetUnitAbilityLevel(u, 'T405') == 0 then
        call UnitAddAbility(u, 'T405')
    endif
    call UnitMakeAbilityPermanent(u, true, 'T405')
    call BlzUnitHideAbility(u, 'T405', true)
    call TT_PreserveTalentNodes(u)
    call TT_HideTalentBooks(u)
    call TT_SyncTalentChildren(u)
    call TT_HideSelectedTalentAbilities(u)
    call TT_SyncAttributeTalents(u)
    set TT_TALENT_MASK[heroIndex] = mask
    set TT_AWARDED_MASK[heroIndex] = awarded
    set TT_EARNED_POINTS[heroIndex] = TT_AwardedCount(heroIndex)
    set TT_TALENT_MASTER_LEVEL[heroIndex] = masterLevel
    call TT_LogAppend("event=CAMPAIGN_NATIVE_NORMALIZE index=" + I2S(heroIndex) + " hero=" + GetUnitName(u) + " tree=" + I2S(treeKind) + " mask=" + I2S(mask) + " awarded=" + I2S(awarded) + " master=" + I2S(masterLevel) + " actual=" + TT_ActualSelectionText(u))
    call TT_LogFlush()
endfunction

function TT_CampaignTalentSnapshotKey takes string missionKey, string key returns string
    return missionKey + ":" + key
endfunction

function TT_EnsureLevelMarkers takes nothing returns nothing
    set TT_LEVEL_MARKERS[0] = 'T410'
    set TT_LEVEL_MARKERS[1] = 'T411'
    set TT_LEVEL_MARKERS[2] = 'T412'
    set TT_LEVEL_MARKERS[3] = 'T413'
    set TT_LEVEL_MARKERS[4] = 'T414'
    set TT_LEVEL_MARKERS[5] = 'T415'
endfunction

function TT_OnTalentUiRebuildTimer takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer timerId = GetHandleId(t)
    local unit u = LoadUnitHandle(TT_TALENT_UI_TABLE, timerId, 0)
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    local integer selectedCount
    if u == null or GetUnitTypeId(u) == 0 or heroIndex < 0 then
        if heroIndex >= 0 then
            set TT_TALENT_UI_PRIMING[heroIndex] = false
            set TT_CAMPAIGN_UI_REBUILD_PENDING[heroIndex] = false
        endif
        call TT_LogAppend("event=TALENT_UI_REBUILD_SKIP unit=" + I2S(GetHandleId(u)))
        call TT_LogFlush()
        call FlushChildHashtable(TT_TALENT_UI_TABLE, timerId)
        call DestroyTimer(t)
        set t = null
        set u = null
        return
    endif
    set TT_TALENT_UI_PRIMING[heroIndex] = false
    call TT_PreserveTalentNodes(u)
    call TT_HideTalentBooks(u)
    call TT_SyncTalentChildren(u)
    call TT_HideSelectedTalentAbilities(u)
    call TT_SyncAttributeTalents(u)
    set selectedCount = TT_SelectedTierCount(u)
    call TT_RecomputeUnspentPoints(u, heroIndex, "UI_REFRESH")
    set TT_TALENT_MASTER_LEVEL[heroIndex] = GetUnitAbilityLevel(u, TT_UnitTalentId(u, heroIndex))
    set TT_CAMPAIGN_UI_REBUILD_PENDING[heroIndex] = false
    call TT_LogAppend("event=TALENT_UI_REFRESH selected=" + I2S(selectedCount) + " Q=" + I2S(TT_TALENT_MASTER_LEVEL[heroIndex]) + " unspent=" + I2S(TT_UNSPENT_POINTS[heroIndex]) + " actual=" + TT_ActualSelectionText(u))
    call TT_LogFlush()
    call FlushChildHashtable(TT_TALENT_UI_TABLE, timerId)
    call DestroyTimer(t)
    set t = null
    set u = null
endfunction

function TT_ScheduleTalentUiRebuild takes unit u, integer heroIndex returns nothing
    local timer t
    if u == null or heroIndex < 0 or TT_CAMPAIGN_UI_REBUILD_PENDING[heroIndex] then
        return
    endif
    if TT_TALENT_UI_TABLE == null then
        set TT_TALENT_UI_TABLE = InitHashtable()
    endif
    set TT_CAMPAIGN_UI_REBUILD_PENDING[heroIndex] = true
    set t = CreateTimer()
    call SaveUnitHandle(TT_TALENT_UI_TABLE, GetHandleId(t), 0, u)
    call TimerStart(t, 0.50, false, function TT_OnTalentUiRebuildTimer)
    set t = null
endfunction

function TT_CampaignStoreTalentSnapshot takes unit u, gamecache cache, string missionKey, string key returns nothing
    local integer heroIndex = -1
    local integer treeKind = TT_TREE_KIND_COMMON
    local integer available = 0
    local integer nativeAvailable = 0
    local string snapshotKey = ""
    if u == null or cache == null or GetUnitTypeId(u) == 0 or not TT_IsLiveHero(u) then
        call TT_LogAppend("event=CAMPAIGN_TALENT_SNAPSHOT_SKIP mission=" + missionKey + " key=" + key + " reason=unit_not_live")
        call TT_LogFlush()
        return
    endif
    set heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex < 0 then
        set heroIndex = TT_SavedBackpackIndex(u)
    endif
    if heroIndex < 0 then
        set heroIndex = TT_RegisterHero(u)
    endif
    if heroIndex < 0 then
        call TT_LogAppend("event=CAMPAIGN_TALENT_SNAPSHOT_SKIP mission=" + missionKey + " key=" + key + " reason=hero_index_missing")
        call TT_LogFlush()
        return
    endif
    if TT_IsTalentHero(u) then
        call TT_CaptureTalentState(u)
    endif
    set treeKind = TT_UnitTalentTree(u, heroIndex)
    set TT_TREE_KIND[heroIndex] = treeKind
    set TT_TREE_KIND_SET[heroIndex] = true
    set available = TT_UNSPENT_POINTS[heroIndex]
    if available < 0 then
        set available = 0
    endif
    set nativeAvailable = GetHeroSkillPoints(u)
    if nativeAvailable < 0 then
        set nativeAvailable = 0
    endif
    set snapshotKey = TT_CampaignTalentSnapshotKey(missionKey, key)
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":v", 2)
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":balance-v", 1)
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":tree", treeKind)
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":mask", TT_TALENT_MASK[heroIndex])
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":awarded", TT_AWARDED_MASK[heroIndex])
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":earned", TT_EARNED_POINTS[heroIndex])
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":master", TT_TALENT_MASTER_LEVEL[heroIndex])
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":points", nativeAvailable)
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":unspent", available)
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":type", GetUnitTypeId(u))
    call StoreInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":level", GetHeroLevel(u))
    call TT_LogAppend("event=CAMPAIGN_TALENT_SNAPSHOT_STORE mission=" + missionKey + " key=" + key + " tree=" + I2S(treeKind) + " mask=" + I2S(TT_TALENT_MASK[heroIndex]) + " awarded=" + I2S(TT_AWARDED_MASK[heroIndex]) + " master=" + I2S(TT_TALENT_MASTER_LEVEL[heroIndex]) + " unspent=" + I2S(available) + " native=" + I2S(nativeAvailable) + " level=" + I2S(GetHeroLevel(u)))
    call TT_LogFlush()
endfunction

function TT_CampaignPreserveNativePoints takes unit u, integer heroIndex returns nothing
    local integer available = 0
    local integer selected = 0
    local integer eligible = 0
    local integer level = 0
    local integer target = 0
    local integer awarded = 0
    local integer i = 0
    if u == null or heroIndex < 0 or GetUnitTypeId(u) == 0 then
        return
    endif
    set available = GetHeroSkillPoints(u)
    if available < 0 then
        set available = 0
    endif
    set selected = TT_SelectedTierCount(u)
    set level = GetHeroLevel(u)
    set i = 0
    loop
        exitwhen i >= TT_POINT_COUNT
        if level >= TT_LEVEL_REQ[i] then
            set eligible = eligible + 1
        endif
        set i = i + 1
    endloop
    set target = available + selected
    if target > eligible then
        set target = eligible
    endif
    if TT_CAMPAIGN_RESTORED_POINTS_UNKNOWN[heroIndex] then
        set target = eligible
        set TT_CAMPAIGN_RESTORED_POINTS_UNKNOWN[heroIndex] = false
        call TT_LogAppend("event=CAMPAIGN_LEGACY_POINTS_ASSUMED_PRESERVED hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " eligible=" + I2S(eligible) + " selected=" + I2S(selected) + " nativeAvailable=" + I2S(available))
    endif
    set awarded = TT_AwardedCount(heroIndex)
    if target < awarded then
        set target = awarded
    endif
    if target > awarded then
        call TT_MarkAwardedToCount(heroIndex, target)
    endif
    set TT_EARNED_POINTS[heroIndex] = target
    set TT_SELECTED_TIER_COUNT[heroIndex] = selected
    set TT_UNSPENT_POINTS[heroIndex] = target - selected
    if TT_UNSPENT_POINTS[heroIndex] < 0 then
        set TT_UNSPENT_POINTS[heroIndex] = 0
    endif
    call TT_EnsureLevelMarkers()
    set i = 0
    loop
        exitwhen i >= target
        if GetUnitAbilityLevel(u, TT_LEVEL_MARKERS[i]) == 0 then
            call UnitAddAbility(u, TT_LEVEL_MARKERS[i])
        endif
        call UnitMakeAbilityPermanent(u, true, TT_LEVEL_MARKERS[i])
        call BlzUnitHideAbility(u, TT_LEVEL_MARKERS[i], true)
        set i = i + 1
    endloop
    call TT_LogAppend("event=CAMPAIGN_NATIVE_POINTS_PRESERVED hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " native=" + I2S(available) + " selected=" + I2S(selected) + " eligible=" + I2S(eligible) + " target=" + I2S(target) + " awarded=" + I2S(TT_AwardedCount(heroIndex)) + " unspent=" + I2S(TT_UNSPENT_POINTS[heroIndex]))
    call TT_LogFlush()
endfunction

function TT_CampaignRestoreTalentSnapshot takes unit u, gamecache cache, string missionKey, string key returns nothing
    local integer heroIndex = -1
    local integer treeKind = TT_TREE_KIND_COMMON
    local integer mask = 0
    local integer awarded = 0
    local integer earned = 0
    local integer master = 1
    local integer storedType = 0
    local integer storedLevel = 0
    local integer storedPoints = 0
    local integer storedUnspent = 0
    local integer unspent = 0
    local integer maxUnspent = 0
    local integer nativeMask = 0
    local integer nativeQ = 0
    local integer nativeSelected = 0
    local integer i = 0
    local boolean nativePreserved = false
    local boolean hasStoredUnspent = false
    local string unspentSource = "LEGACY"
    local string snapshotKey = ""
    if u == null or cache == null or GetUnitTypeId(u) == 0 or not TT_IsTalentHero(u) then
        return
    endif
    set heroIndex = TT_RegisterHeroCore(u, true)
    if heroIndex < 0 then
        return
    endif
    set snapshotKey = TT_CampaignTalentSnapshotKey(missionKey, key)
    if not HaveStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":v") or GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":v") != 2 or not HaveStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":tree") then
        set TT_CAMPAIGN_NATIVE_POINTS_PENDING[heroIndex] = true
        set TT_CAMPAIGN_RESTORED_POINTS_UNKNOWN[heroIndex] = true
        call TT_LogAppend("event=CAMPAIGN_TALENT_SNAPSHOT_MISSING mission=" + missionKey + " key=" + key + " nativeQ=" + I2S(GetUnitAbilityLevel(u, TT_UnitTalentId(u, heroIndex))) + " native=" + I2S(GetHeroSkillPoints(u)) + " unspentUnknown=1")
        call TT_LogFlush()
        return
    endif
    set TT_CAMPAIGN_NATIVE_POINTS_PENDING[heroIndex] = false
    set TT_CAMPAIGN_RESTORED_POINTS_UNKNOWN[heroIndex] = false
    set treeKind = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":tree")
    if treeKind < TT_TREE_KIND_COMMON or treeKind > TT_TREE_KIND_AGILITY then
        set treeKind = TT_TREE_KIND_COMMON
    endif
    if treeKind == TT_TREE_KIND_AGILITY and not TT_AGILITY_TALENT_TREE then
        set treeKind = TT_TREE_KIND_COMMON
    endif
    if treeKind == TT_TREE_KIND_ILLIDAN and (not TT_MELEE_HERO_TALENTS or not TT_IsDemonHunter(u)) then
        set treeKind = TT_TREE_KIND_COMMON
    endif
    set mask = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":mask")
    set awarded = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":awarded")
    set earned = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":earned")
    set master = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":master")
    set storedType = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":type")
    set storedLevel = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":level")
    if HaveStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":points") then
        set storedPoints = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":points")
    endif
    if HaveStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":unspent") then
        set storedUnspent = GetStoredInteger(cache, TT_CAMPAIGN_SNAPSHOT_SECTION, snapshotKey + ":unspent")
        set hasStoredUnspent = true
        set unspentSource = "SNAPSHOT"
    endif
    if mask < 0 then
        set mask = 0
    endif
    if awarded < 0 then
        set awarded = 0
    endif
    if earned < awarded then
        set earned = awarded
    endif
    if master < 1 then
        set master = 1
    endif
    set TT_TREE_KIND[heroIndex] = treeKind
    set TT_TREE_KIND_SET[heroIndex] = true
    set nativeMask = TT_ReadTalentMask(u)
    set nativeQ = GetUnitAbilityLevel(u, TT_UnitTalentId(u, heroIndex))
    set nativeSelected = TT_SelectedTierCount(u)
    if nativeMask == mask and nativeSelected > 0 and nativeQ >= master then
        set nativePreserved = true
    endif
    set TT_TALENT_MASK[heroIndex] = mask
    set TT_AWARDED_MASK[heroIndex] = awarded
    set TT_EARNED_POINTS[heroIndex] = TT_AwardedCount(heroIndex)
    set TT_TALENT_MASTER_LEVEL[heroIndex] = master
    set TT_CAMPAIGN_NATIVE_PRESERVED[heroIndex] = nativePreserved
    set TT_CAMPAIGN_SNAPSHOT_PENDING[heroIndex] = not nativePreserved
    set TT_PENDING_POINTS[heroIndex] = 0
    set TT_POINT_WAIT_CLEANUP[heroIndex] = false
    call TT_EnsureLevelMarkers()
    call TT_EnsureTalentMaster(u, heroIndex)
    if not nativePreserved then
        set TT_TALENT_UI_PRIMING[heroIndex] = true
        call TT_RestoreTalentState(u)
    endif
    set maxUnspent = TT_AwardedCount(heroIndex) - TT_SelectedTierCount(u)
    if maxUnspent < 0 then
        set maxUnspent = 0
    endif
    if hasStoredUnspent then
        set unspent = storedUnspent
    else
        set unspent = maxUnspent
    endif
    if unspent < 0 then
        set unspent = 0
    endif
    if unspent > maxUnspent then
        set unspent = maxUnspent
    endif
    set TT_UNSPENT_POINTS[heroIndex] = unspent
    set TT_SELECTED_TIER_COUNT[heroIndex] = TT_SelectedTierCount(u)
    set i = 0
    loop
        exitwhen i >= TT_POINT_COUNT
        if TT_IsAwarded(heroIndex, i) then
            if GetUnitAbilityLevel(u, TT_LEVEL_MARKERS[i]) == 0 then
                call UnitAddAbility(u, TT_LEVEL_MARKERS[i])
            endif
            call UnitMakeAbilityPermanent(u, true, TT_LEVEL_MARKERS[i])
            call BlzUnitHideAbility(u, TT_LEVEL_MARKERS[i], true)
        endif
        set i = i + 1
    endloop
    if GetUnitAbilityLevel(u, 'T405') == 0 then
        call UnitAddAbility(u, 'T405')
    endif
    call UnitMakeAbilityPermanent(u, true, 'T405')
    call BlzUnitHideAbility(u, 'T405', true)
    call TT_PreserveTalentNodes(u)
    call TT_HideTalentBooks(u)
    call TT_SyncTalentChildren(u)
    call TT_HideSelectedTalentAbilities(u)
    call TT_SyncAttributeTalents(u)
    if TT_START_READY then
        call TT_ScheduleTalentUiRebuild(u, heroIndex)
    endif
    call TT_LogAppend("event=CAMPAIGN_TALENT_SNAPSHOT_RESTORE mission=" + missionKey + " key=" + key + " tree=" + I2S(treeKind) + " mask=" + I2S(mask) + " awarded=" + I2S(awarded) + " earned=" + I2S(TT_EARNED_POINTS[heroIndex]) + " master=" + I2S(master) + " nativeMask=" + I2S(nativeMask) + " nativeQ=" + I2S(nativeQ) + " nativeSelected=" + I2S(nativeSelected) + " preserved=" + TT_CampaignAuditBool(nativePreserved) + " storedType=" + I2S(storedType) + " storedLevel=" + I2S(storedLevel) + " storedNative=" + I2S(storedPoints) + " unspent=" + I2S(unspent) + " source=" + unspentSource + " actual=" + TT_ActualSelectionText(u))
    call TT_LogFlush()
endfunction

function TT_ResetTalentsForTarget takes unit u, integer targetTalentId returns nothing
    local integer i = 0
    local integer heroIndex = TT_RegisterHero(u)
    local integer talentId = 0
    local integer treeKind = TT_TREE_KIND_COMMON
    local integer restorePoints = 0
    local integer level = GetHeroLevel(u)
    if heroIndex < 0 then
        return
    endif
    if TT_AGILITY_TALENT_TREE and targetTalentId == TT_AgilityTalentId(heroIndex) then
        set treeKind = TT_TREE_KIND_AGILITY
    elseif TT_MELEE_HERO_TALENTS and targetTalentId == TT_DemonHunterTalentId(heroIndex) then
        set treeKind = TT_TREE_KIND_ILLIDAN
    endif
    set TT_TREE_KIND[heroIndex] = treeKind
    set TT_TREE_KIND_SET[heroIndex] = true
    set talentId = TT_UnitTalentId(u, heroIndex)
    call TT_LogHeroState(u, heroIndex, "RESET_START")
    call TT_LogFlush()
    call TT_CaptureTalentState(u)
    call TT_DemonHunterResetState(u, heroIndex)
    loop
        exitwhen i >= TT_POINT_COUNT
        if level >= TT_LEVEL_REQ[i] then
            set restorePoints = restorePoints + 1
        endif
        set i = i + 1
    endloop
    call TT_ClearTalentMilestones(u)
    call BlzResetUnitTalents(u)
    call UnitRemoveAbility(u, talentId)
    call UnitRemoveAbility(u, TT_TalentId(heroIndex))
    call UnitRemoveAbility(u, TT_DemonHunterTalentId(heroIndex))
    call UnitRemoveAbility(u, TT_AgilityTalentId(heroIndex))
    loop
        exitwhen i >= 18
        call UnitRemoveAbility(u, TT_TalentAbilityId(100 + i))
        set i = i + 1
    endloop
    set i = 500
    loop
        exitwhen i > 505
        call UnitRemoveAbility(u, TT_TalentAbilityId(i))
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 12
        call UnitRemoveAbility(u, TT_DemonHunterNodeCode(i))
        set i = i + 1
    endloop
    set i = 600
    loop
        exitwhen i > 624
        call UnitRemoveAbility(u, TT_TalentAbilityId(i))
        set i = i + 1
    endloop
    call TT_ClearNativeBarrage(u)
    call TT_SetBreakthroughStacks(u, heroIndex, 0)
    set TT_BREAKTHROUGH_TARGET[heroIndex] = null
    set i = 0
    loop
        exitwhen i >= 16
        call UnitRemoveAbility(u, TT_TalentAbilityId(200 + i))
        set i = i + 1
    endloop
    set i = 250
    loop
        exitwhen i > 256
        call UnitRemoveAbility(u, TT_TalentAbilityId(i))
        set i = i + 1
    endloop
    call UnitRemoveAbility(u, TT_TalentAbilityId(259))
    call TT_ClearTalentArtifact(u)
    call TT_SyncEngineeringAuthorization(u)
    call UnitRemoveAbility(u, 'T480')
    call UnitRemoveAbility(u, 'T481')
    call UnitRemoveAbility(u, 'T482')
    call UnitAddAbility(u, targetTalentId)
    call UnitMakeAbilityPermanent(u, true, targetTalentId)
    set TT_AWARDED_MASK[heroIndex] = 0
    set TT_TALENT_MASK[heroIndex] = 0
    set TT_CAMPAIGN_NATIVE_PRESERVED[heroIndex] = false
    set TT_CAMPAIGN_SNAPSHOT_PENDING[heroIndex] = false
    set TT_CAMPAIGN_NATIVE_POINTS_PENDING[heroIndex] = false
    set TT_CAMPAIGN_RESTORED_POINTS_UNKNOWN[heroIndex] = false
    set TT_PENDING_POINTS[heroIndex] = restorePoints
    set TT_UNSPENT_POINTS[heroIndex] = 0
    set TT_SELECTED_TIER_COUNT[heroIndex] = 0
    set TT_POINT_WAIT_CLEANUP[heroIndex] = false
    set TT_POINT_GRANT_FAILED[heroIndex] = false
    set TT_POINT_GRANT_FAILED_LEVEL[heroIndex] = 0
    if TT_PENDING_POINTS[heroIndex] > 0 then
        call TT_StartPointTimer()
    endif
    call TT_HideTalentBooks(u)
    call TT_SyncTalentChildren(u)
    if TT_AGILITY_TALENT_TREE then
        call TT_NotifyWarglaiveTreeChanged(u)
    endif
    set TT_EARNED_POINTS[heroIndex] = 0
    set TT_TALENT_MASTER_LEVEL[heroIndex] = GetUnitAbilityLevel(u, targetTalentId)
    set TT_INCIN_TARGET[heroIndex] = null
    set TT_INCIN_STACKS[heroIndex] = 0
    set TT_INCIN_EXPIRE[heroIndex] = 0.0
    call TT_LogHeroState(u, heroIndex, "RESET_FINISHED")
    call TT_LogFlush()
endfunction

function TT_ResetTalents takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex < 0 then
        return
    endif
    call TT_ResetTalentsForTarget(u, TT_UnitTalentId(u, heroIndex))
endfunction

function TT_TreeKindAvailableForUnit takes unit u, integer treeKind returns boolean
    if treeKind == 0 then
        return true
    endif
    if treeKind == 1 then
        return TT_MELEE_HERO_TALENTS and TT_IsDemonHunter(u)
    endif
    if treeKind == 2 then
        return TT_AGILITY_TALENT_TREE
    endif
    return false
endfunction

function TT_TreeSwitchTargetCount takes unit u returns integer
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    local integer currentKind = 0
    local integer treeKind = 0
    local integer count = 0
    if heroIndex < 0 or not TT_IsTalentHero(u) then
        return 0
    endif
    if TT_InventoryCount(u, TT_TalentBackpackId(u, heroIndex)) <= 0 then
        return 0
    endif
    set currentKind = TT_UnitTalentTree(u, heroIndex)
    loop
        exitwhen treeKind > 2
        if treeKind != currentKind and TT_TreeKindAvailableForUnit(u, treeKind) then
            set count = count + 1
        endif
        set treeKind = treeKind + 1
    endloop
    return count
endfunction

function TT_CanSwitchTalentTree takes unit u returns boolean
    return TT_TreeSwitchTargetCount(u) > 0
endfunction

function TT_SingleSwitchableSelectedHero takes player p returns unit
    local group selected = CreateGroup()
    local unit u
    local unit found = null
    local integer eligible = 0
    local integer heroes = 0
    call SyncSelections()
    call GroupEnumUnitsSelected(selected, p, null)
    loop
        set u = FirstOfGroup(selected)
        exitwhen u == null
        call GroupRemoveUnit(selected, u)
        if TT_IsTalentHero(u) then
            set heroes = heroes + 1
            if TT_CanSwitchTalentTree(u) then
                set eligible = eligible + 1
                if eligible == 1 then
                    set found = u
                endif
            endif
        endif
    endloop
    call DestroyGroup(selected)
    set selected = null
    set u = null
    if heroes != 1 or eligible != 1 then
        set found = null
    endif
    return found
endfunction

function TT_TreeKindShortName takes integer treeKind returns string
    if treeKind == 1 then
        return "魔"
    elseif treeKind == 2 then
        return "敏"
    endif
    return "普"
endfunction

function TT_CreateQuickActionTooltip takes string frameName, framehandle ownerFrame, string titleText, string bodyText returns framehandle
    local framehandle gameUi = BlzGetOriginFrame(ORIGIN_FRAME_GAME_UI, 0)
    local framehandle tooltipFrame = BlzCreateFrameByType("FRAME", frameName, gameUi, "", 0)
    local framehandle backgroundFrame
    local framehandle topFrame
    local framehandle bottomFrame
    local framehandle leftFrame
    local framehandle rightFrame
    local framehandle titleFrame
    local framehandle textFrame
    if tooltipFrame == null then
        set gameUi = null
        return null
    endif
    set backgroundFrame = BlzCreateFrameByType("BACKDROP", frameName + "Background", tooltipFrame, "", 0)
    set topFrame = BlzCreateFrameByType("BACKDROP", frameName + "BorderTop", tooltipFrame, "", 0)
    set bottomFrame = BlzCreateFrameByType("BACKDROP", frameName + "BorderBottom", tooltipFrame, "", 0)
    set leftFrame = BlzCreateFrameByType("BACKDROP", frameName + "BorderLeft", tooltipFrame, "", 0)
    set rightFrame = BlzCreateFrameByType("BACKDROP", frameName + "BorderRight", tooltipFrame, "", 0)
    set titleFrame = BlzCreateFrameByType("TEXT", frameName + "Title", tooltipFrame, "", 0)
    set textFrame = BlzCreateFrameByType("TEXT", frameName + "Text", tooltipFrame, "", 0)
    call BlzFrameSetLevel(tooltipFrame, 100)
    call BlzFrameSetSize(tooltipFrame, 0.32, 0.042)
    call BlzFrameSetPoint(tooltipFrame, FRAMEPOINT_LEFT, ownerFrame, FRAMEPOINT_RIGHT, 0.012, 0.0)
    call BlzFrameSetAllPoints(backgroundFrame, tooltipFrame)
    call BlzFrameSetTexture(backgroundFrame, "UI\\Widgets\\ToolTips\\Human\\human-tooltip-background.dds", 0, true)
    call BlzFrameSetTexture(topFrame, "Textures\\white.dds", 0, true)
    call BlzFrameSetTexture(bottomFrame, "Textures\\white.dds", 0, true)
    call BlzFrameSetTexture(leftFrame, "Textures\\white.dds", 0, true)
    call BlzFrameSetTexture(rightFrame, "Textures\\white.dds", 0, true)
    call BlzFrameSetSize(topFrame, 0.32, 0.0015)
    call BlzFrameSetPoint(topFrame, FRAMEPOINT_TOPLEFT, tooltipFrame, FRAMEPOINT_TOPLEFT, 0.0, 0.0)
    call BlzFrameSetSize(bottomFrame, 0.32, 0.0015)
    call BlzFrameSetPoint(bottomFrame, FRAMEPOINT_BOTTOMLEFT, tooltipFrame, FRAMEPOINT_BOTTOMLEFT, 0.0, 0.0)
    call BlzFrameSetSize(leftFrame, 0.0015, 0.042)
    call BlzFrameSetPoint(leftFrame, FRAMEPOINT_TOPLEFT, tooltipFrame, FRAMEPOINT_TOPLEFT, 0.0, 0.0)
    call BlzFrameSetSize(rightFrame, 0.0015, 0.042)
    call BlzFrameSetPoint(rightFrame, FRAMEPOINT_TOPRIGHT, tooltipFrame, FRAMEPOINT_TOPRIGHT, 0.0, 0.0)
    call BlzFrameSetSize(titleFrame, 0.296, 0.016)
    call BlzFrameSetPoint(titleFrame, FRAMEPOINT_TOPLEFT, tooltipFrame, FRAMEPOINT_TOPLEFT, 0.012, -0.004)
    call BlzFrameSetTextAlignment(titleFrame, TEXT_JUSTIFY_TOP, TEXT_JUSTIFY_LEFT)
    call BlzFrameSetText(titleFrame, titleText)
    call BlzFrameSetSize(textFrame, 0.296, 0.015)
    call BlzFrameSetPoint(textFrame, FRAMEPOINT_TOPLEFT, tooltipFrame, FRAMEPOINT_TOPLEFT, 0.012, -0.021)
    call BlzFrameSetTextAlignment(textFrame, TEXT_JUSTIFY_TOP, TEXT_JUSTIFY_LEFT)
    call BlzFrameSetText(textFrame, bodyText)
    call BlzFrameSetVisible(tooltipFrame, false)
    set gameUi = null
    set backgroundFrame = null
    set topFrame = null
    set bottomFrame = null
    set leftFrame = null
    set rightFrame = null
    set titleFrame = null
    set textFrame = null
    return tooltipFrame
endfunction

function TT_PlaceFirstQuickActionButton takes framehandle buttonFrame returns nothing
    local framehandle portraitFrame = BlzGetOriginFrame(ORIGIN_FRAME_PORTRAIT, 0)
    if portraitFrame != null then
        call BlzFrameSetPoint(buttonFrame, FRAMEPOINT_BOTTOM, portraitFrame, FRAMEPOINT_TOP, -0.054, 0.030)
    else
        call BlzFrameSetAbsPoint(buttonFrame, FRAMEPOINT_CENTER, 0.135, 0.189)
    endif
    set portraitFrame = null
endfunction

function TT_DestroyQuickActionTooltip takes string frameName returns nothing
    local framehandle titleFrame = BlzGetFrameByName(frameName + "Title", 0)
    local framehandle textFrame = BlzGetFrameByName(frameName + "Text", 0)
    local framehandle backgroundFrame = BlzGetFrameByName(frameName + "Background", 0)
    local framehandle topFrame = BlzGetFrameByName(frameName + "BorderTop", 0)
    local framehandle bottomFrame = BlzGetFrameByName(frameName + "BorderBottom", 0)
    local framehandle leftFrame = BlzGetFrameByName(frameName + "BorderLeft", 0)
    local framehandle rightFrame = BlzGetFrameByName(frameName + "BorderRight", 0)
    local framehandle tooltipFrame = BlzGetFrameByName(frameName, 0)
    if titleFrame != null then
        call BlzDestroyFrame(titleFrame)
    endif
    if textFrame != null then
        call BlzDestroyFrame(textFrame)
    endif
    if backgroundFrame != null then
        call BlzDestroyFrame(backgroundFrame)
    endif
    if topFrame != null then
        call BlzDestroyFrame(topFrame)
    endif
    if bottomFrame != null then
        call BlzDestroyFrame(bottomFrame)
    endif
    if leftFrame != null then
        call BlzDestroyFrame(leftFrame)
    endif
    if rightFrame != null then
        call BlzDestroyFrame(rightFrame)
    endif
    if tooltipFrame != null then
        call BlzDestroyFrame(tooltipFrame)
    endif
    set titleFrame = null
    set textFrame = null
    set backgroundFrame = null
    set topFrame = null
    set bottomFrame = null
    set leftFrame = null
    set rightFrame = null
    set tooltipFrame = null
endfunction

function TT_RefreshTalentTreeSwitchButtonForPlayer takes player p returns nothing
    local unit u
    local integer heroIndex = -1
    local integer currentKind = 0
    local boolean ready = false
    if TT_TREE_SWITCH_FRAME == null then
        set TT_TREE_SWITCH_DIRTY = false
        return
    endif
    if p == null or p != GetLocalPlayer() then
        return
    endif
    set u = TT_SingleSwitchableSelectedHero(p)
    if u != null then
        set heroIndex = TT_RegisteredHeroIndex(u)
        if heroIndex >= 0 then
            set currentKind = TT_UnitTalentTree(u, heroIndex)
            set ready = true
        endif
    endif
    if ready then
        call BlzFrameSetEnable(TT_TREE_SWITCH_FRAME, true)
        call BlzFrameSetTexture(TT_TREE_SWITCH_ICON, "ReplaceableTextures\\CommandButtons\\BTNbackpack", 0, true)
        call BlzFrameSetAlpha(TT_TREE_SWITCH_ICON, 255)
        call BlzFrameSetText(TT_TREE_SWITCH_LABEL, TT_TreeKindShortName(currentKind))
    else
        call BlzFrameSetEnable(TT_TREE_SWITCH_FRAME, true)
        call BlzFrameSetTexture(TT_TREE_SWITCH_ICON, "ReplaceableTextures\\CommandButtons\\BTNbackpack", 0, true)
        call BlzFrameSetAlpha(TT_TREE_SWITCH_ICON, 80)
        call BlzFrameSetText(TT_TREE_SWITCH_LABEL, "")
    endif
    set TT_TREE_SWITCH_DIRTY = false
    set u = null
endfunction

function TT_RefreshTalentTreeSwitchButton takes nothing returns nothing
    call TT_RefreshTalentTreeSwitchButtonForPlayer(GetLocalPlayer())
endfunction

function TT_OnTalentTreeSwitchSelectionChanged takes nothing returns nothing
    local player p = GetTriggerPlayer()
    if p == null or p != GetLocalPlayer() then
        return
    endif
    set TT_TREE_SWITCH_DIRTY = true
    call TT_RefreshTalentTreeSwitchButtonForPlayer(p)
endfunction

function TT_SyncTalentTreeSwitchVisibility takes nothing returns nothing
    local framehandle consoleUi = BlzGetFrameByName("ConsoleUI", 0)
    local boolean visible = true
    if consoleUi == null then
        set consoleUi = BlzGetOriginFrame(ORIGIN_FRAME_COMMAND_BUTTON, 0)
    endif
    if consoleUi != null then
        set visible = BlzFrameIsVisible(consoleUi) and BlzFrameGetAlpha(consoleUi) > 0
    endif
    if visible == TT_TREE_SWITCH_VISIBLE then
        set consoleUi = null
        return
    endif
    set TT_TREE_SWITCH_VISIBLE = visible
    if TT_TREE_SWITCH_FRAME != null then
        call BlzFrameSetVisible(TT_TREE_SWITCH_FRAME, visible)
        call BlzFrameSetVisible(TT_TREE_SWITCH_ICON, visible)
        call BlzFrameSetVisible(TT_TREE_SWITCH_LABEL, visible)
    endif
    if SYN_WORKSHOP_BUTTON_FRAME != null then
        call BlzFrameSetVisible(SYN_WORKSHOP_BUTTON_FRAME, visible)
        call BlzFrameSetVisible(SYN_WORKSHOP_BUTTON_ICON, visible)
    endif
    if not visible then
        if TT_TREE_SWITCH_TOOLTIP_FRAME != null then
            call BlzFrameSetVisible(TT_TREE_SWITCH_TOOLTIP_FRAME, false)
        endif
        if SYN_WORKSHOP_TOOLTIP_FRAME != null then
            call BlzFrameSetVisible(SYN_WORKSHOP_TOOLTIP_FRAME, false)
        endif
    endif
    set consoleUi = null
endfunction

function TT_OnTalentTreeSwitchVisibilityTimer takes nothing returns nothing
    call TT_SyncTalentTreeSwitchVisibility()
endfunction

function TT_SwitchTalentTree takes unit u, integer treeKind returns boolean
    local integer heroIndex = TT_RegisterHero(u)
    local integer targetTalentId = 0
    local integer previousTreeKind = TT_TREE_KIND_COMMON
    local string targetName = "common"
    if heroIndex < 0 or not TT_IsLiveHero(u) then
        return false
    endif
    if treeKind == 1 then
        if not TT_MELEE_HERO_TALENTS or not TT_IsDemonHunter(u) then
            return false
        endif
        set targetTalentId = TT_DemonHunterTalentId(heroIndex)
        set targetName = "illidan"
    elseif treeKind == 2 then
        if not TT_AGILITY_TALENT_TREE then
            return false
        endif
        set targetTalentId = TT_AgilityTalentId(heroIndex)
        set targetName = "agility"
    else
        set targetTalentId = TT_TalentId(heroIndex)
    endif
    set previousTreeKind = TT_UnitTalentTree(u, heroIndex)
    set TT_TREE_KIND[heroIndex] = treeKind
    set TT_TREE_KIND_SET[heroIndex] = true
    if not TT_EnsureBackpack(u, heroIndex) then
        set TT_TREE_KIND[heroIndex] = previousTreeKind
        call TT_LogAppend("event=TALENT_TREE_SWITCH_FAIL hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " target=" + targetName)
        call TT_LogFlush()
        return false
    endif
    call TT_LogAppend("event=TALENT_TREE_SWITCH_START hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " target=" + targetName)
    call TT_ResetTalentsForTarget(u, targetTalentId)
    call TT_LogAppend("event=TALENT_TREE_SWITCH_FINISH hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " target=" + targetName + " master=" + I2S(GetUnitAbilityLevel(u, targetTalentId)))
    call TT_LogFlush()
    return true
endfunction

function TT_SwitchSelectedTalentTree takes player p, integer treeKind returns nothing
    local group selected = CreateGroup()
    local unit u
    local integer affected = 0
    local integer rejected = 0
    call SyncSelections()
    call GroupEnumUnitsSelected(selected, p, null)
    loop
        set u = FirstOfGroup(selected)
        exitwhen u == null
        call GroupRemoveUnit(selected, u)
        if TT_IsLiveHero(u) then
            if TT_SwitchTalentTree(u, treeKind) then
                set affected = affected + 1
            else
                set rejected = rejected + 1
            endif
        endif
    endloop
    call DestroyGroup(selected)
    if affected > 0 then
        if treeKind == 1 then
            call DisplayTextToPlayer(p, 0, 0, "|cff32cd32[天赋切换]|r 已将 " + I2S(affected) + " 名选中英雄切换为 Illidan 天赋树，并重置后按等级重发天赋点。")
        elseif treeKind == 2 then
            call DisplayTextToPlayer(p, 0, 0, "|cff32cd32[天赋切换]|r 已将 " + I2S(affected) + " 名选中英雄切换为敏捷天赋树，并重置后按等级重发天赋点。")
        else
            call DisplayTextToPlayer(p, 0, 0, "|cff32cd32[天赋切换]|r 已将 " + I2S(affected) + " 名选中英雄切换为通用天赋树，并重置后按等级重发天赋点。")
        endif
        if rejected > 0 then
            call DisplayTextToPlayer(p, 0, 0, "|cffffb000[天赋切换]|r 另有 " + I2S(rejected) + " 名选中英雄不符合条件，原天赋保持不变。")
        endif
    elseif treeKind == 1 then
        call DisplayTextToPlayer(p, 0, 0, "|cffff4444[天赋切换]|r 未切换：只有恶魔猎手可以使用 Illidan 天赋树，原天赋保持不变。")
    else
        call DisplayTextToPlayer(p, 0, 0, "|cffff4444[天赋切换]|r 未选中可用英雄。")
    endif
    set TT_TREE_SWITCH_DIRTY = true
    call TT_RefreshTalentTreeSwitchButtonForPlayer(p)
    set u = null
    set selected = null
endfunction

function TT_TreeChoiceName takes integer treeKind returns string
    if treeKind == 1 then
        return "Illidan天赋树"
    elseif treeKind == 2 then
        return "敏捷天赋树"
    endif
    return "通用天赋树"
endfunction

function TT_RenderTalentSwitchDialog takes player p returns nothing
    local integer playerId = GetPlayerId(p)
    local dialog dlg = TT_SWITCH_DIALOG[playerId]
    local string pendingName = "请选择"
    local unit target = null
    local integer targetIndex = -1
    local integer currentKind = -1
    if dlg == null then
        return
    endif
    set target = TT_SWITCH_TARGET[playerId]
    if TT_SWITCH_SINGLE_ONLY[playerId] and target != null then
        set targetIndex = TT_RegisteredHeroIndex(target)
        if targetIndex >= 0 then
            set currentKind = TT_UnitTalentTree(target, targetIndex)
        endif
    endif
    if TT_SWITCH_PENDING[playerId] >= 0 then
        set pendingName = TT_TreeChoiceName(TT_SWITCH_PENDING[playerId])
    endif
    call DialogDisplay(p, dlg, false)
    call DialogClear(dlg)
    call DialogSetMessage(dlg, "天赋切换｜当前选择：" + pendingName + "｜确认后会重置当前天赋并按等级重发天赋点")
    set TT_SWITCH_BTN_COMMON[playerId] = null
    set TT_SWITCH_BTN_ILLIDAN[playerId] = null
    set TT_SWITCH_BTN_AGILITY[playerId] = null
    if TT_SWITCH_SINGLE_ONLY[playerId] then
        if targetIndex >= 0 then
            if currentKind != 0 and TT_TreeKindAvailableForUnit(target, 0) then
                set TT_SWITCH_BTN_COMMON[playerId] = DialogAddButton(dlg, TT_TreeChoiceName(0), 0)
            endif
            if currentKind != 1 and TT_TreeKindAvailableForUnit(target, 1) then
                set TT_SWITCH_BTN_ILLIDAN[playerId] = DialogAddButton(dlg, TT_TreeChoiceName(1), 0)
            endif
            if currentKind != 2 and TT_TreeKindAvailableForUnit(target, 2) then
                set TT_SWITCH_BTN_AGILITY[playerId] = DialogAddButton(dlg, TT_TreeChoiceName(2), 0)
            endif
        endif
    else
        set TT_SWITCH_BTN_COMMON[playerId] = DialogAddButton(dlg, TT_TreeChoiceName(0), 0)
        if TT_MELEE_HERO_TALENTS then
            set TT_SWITCH_BTN_ILLIDAN[playerId] = DialogAddButton(dlg, TT_TreeChoiceName(1), 0)
        endif
        if TT_AGILITY_TALENT_TREE then
            set TT_SWITCH_BTN_AGILITY[playerId] = DialogAddButton(dlg, TT_TreeChoiceName(2), 0)
        endif
    endif
    set TT_SWITCH_BTN_CONFIRM[playerId] = DialogAddButton(dlg, "确认切换", 0)
    set TT_SWITCH_BTN_CANCEL[playerId] = DialogAddButton(dlg, "取消", 0)
    set target = null
    set dlg = null
endfunction

function TT_ClearTalentSwitchDialogState takes integer playerId returns nothing
    set TT_SWITCH_PENDING[playerId] = -1
    set TT_SWITCH_SINGLE_ONLY[playerId] = false
    set TT_SWITCH_TARGET[playerId] = null
endfunction

function TT_OnTalentSwitchDialog takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local integer playerId = GetPlayerId(p)
    local dialog dlg
    local button clicked = GetClickedButton()
    local integer treeKind
    local unit target
    local unit selectedHero
    if playerId < 0 or playerId >= bj_MAX_PLAYERS then
        set p = null
        set clicked = null
        return
    endif
    set dlg = TT_SWITCH_DIALOG[playerId]
    if dlg == null then
        set p = null
        set clicked = null
        return
    endif
    if clicked == TT_SWITCH_BTN_COMMON[playerId] then
        set TT_SWITCH_PENDING[playerId] = 0
    elseif clicked == TT_SWITCH_BTN_ILLIDAN[playerId] then
        set TT_SWITCH_PENDING[playerId] = 1
    elseif clicked == TT_SWITCH_BTN_AGILITY[playerId] then
        set TT_SWITCH_PENDING[playerId] = 2
    elseif clicked == TT_SWITCH_BTN_CONFIRM[playerId] then
        set treeKind = TT_SWITCH_PENDING[playerId]
        if treeKind >= 0 then
            if TT_SWITCH_SINGLE_ONLY[playerId] then
                set target = TT_SWITCH_TARGET[playerId]
                set selectedHero = TT_SingleSwitchableSelectedHero(p)
                if target == null or selectedHero != target then
                    call DisplayTextToPlayer(p, 0, 0, "|cffff4444[天赋切换]|r 选中的英雄已变化，请重新打开切换按钮。")
                    call DialogDisplay(p, dlg, false)
                    call TT_ClearTalentSwitchDialogState(playerId)
                    call TT_RefreshTalentTreeSwitchButtonForPlayer(p)
                    set selectedHero = null
                    set target = null
                    set dlg = null
                    set clicked = null
                    set p = null
                    return
                endif
                set selectedHero = null
                set target = null
            endif
            call TT_SwitchSelectedTalentTree(p, treeKind)
            call DialogDisplay(p, dlg, false)
            call TT_ClearTalentSwitchDialogState(playerId)
            call TT_RefreshTalentTreeSwitchButtonForPlayer(p)
            set dlg = null
            set clicked = null
            set p = null
            return
        endif
        call DisplayTextToPlayer(p, 0, 0, "|cffff4444[天赋切换]|r 请先选择目标天赋树。")
    elseif clicked == TT_SWITCH_BTN_CANCEL[playerId] then
        call DialogDisplay(p, dlg, false)
        call TT_ClearTalentSwitchDialogState(playerId)
        call TT_RefreshTalentTreeSwitchButtonForPlayer(p)
        set dlg = null
        set clicked = null
        set p = null
        return
    endif
    call TT_RenderTalentSwitchDialog(p)
    call DialogDisplay(p, dlg, true)
    set dlg = null
    set clicked = null
    set p = null
endfunction

function TT_ShowTalentSwitchDialog takes player p returns nothing
    local integer playerId = GetPlayerId(p)
    local dialog dlg
    if playerId < 0 or playerId >= bj_MAX_PLAYERS then
        set p = null
        return
    endif
    set TT_SWITCH_PENDING[playerId] = -1
    set TT_SWITCH_SINGLE_ONLY[playerId] = false
    set TT_SWITCH_TARGET[playerId] = null
    set dlg = TT_SWITCH_DIALOG[playerId]
    if dlg == null then
        set dlg = DialogCreate()
        set TT_SWITCH_DIALOG[playerId] = dlg
        if TT_SWITCH_DIALOG_TRIGGER == null then
            set TT_SWITCH_DIALOG_TRIGGER = CreateTrigger()
            call TriggerAddAction(TT_SWITCH_DIALOG_TRIGGER, function TT_OnTalentSwitchDialog)
        endif
        call TriggerRegisterDialogEvent(TT_SWITCH_DIALOG_TRIGGER, dlg)
    endif
    call TT_RenderTalentSwitchDialog(p)
    call DialogDisplay(p, dlg, true)
    set dlg = null
    set p = null
endfunction

function TT_ShowTalentTreeSwitchButtonDialog takes player p, unit u returns nothing
    local integer playerId = GetPlayerId(p)
    local dialog dlg
    if playerId < 0 or playerId >= bj_MAX_PLAYERS or u == null then
        set p = null
        set u = null
        return
    endif
    set TT_SWITCH_PENDING[playerId] = -1
    set TT_SWITCH_SINGLE_ONLY[playerId] = true
    set TT_SWITCH_TARGET[playerId] = u
    set dlg = TT_SWITCH_DIALOG[playerId]
    if dlg == null then
        set dlg = DialogCreate()
        set TT_SWITCH_DIALOG[playerId] = dlg
        if TT_SWITCH_DIALOG_TRIGGER == null then
            set TT_SWITCH_DIALOG_TRIGGER = CreateTrigger()
            call TriggerAddAction(TT_SWITCH_DIALOG_TRIGGER, function TT_OnTalentSwitchDialog)
        endif
        call TriggerRegisterDialogEvent(TT_SWITCH_DIALOG_TRIGGER, dlg)
    endif
    call TT_RenderTalentSwitchDialog(p)
    call DialogDisplay(p, dlg, true)
    set dlg = null
    set p = null
    set u = null
endfunction

function TT_OnTalentTreeSwitchFrameClicked takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local unit u
    local frameeventtype frameEvent = BlzGetTriggerFrameEvent()
    if frameEvent == FRAMEEVENT_MOUSE_ENTER then
        if TT_TREE_SWITCH_TOOLTIP_FRAME != null then
            call BlzFrameSetVisible(TT_TREE_SWITCH_TOOLTIP_FRAME, true)
        endif
        set p = null
        return
    elseif frameEvent == FRAMEEVENT_MOUSE_LEAVE then
        if TT_TREE_SWITCH_TOOLTIP_FRAME != null then
            call BlzFrameSetVisible(TT_TREE_SWITCH_TOOLTIP_FRAME, false)
        endif
        set p = null
        return
    endif
    if TT_TREE_SWITCH_TOOLTIP_FRAME != null then
        call BlzFrameSetVisible(TT_TREE_SWITCH_TOOLTIP_FRAME, false)
    endif
    if p == null or p != GetLocalPlayer() then
        set p = null
        return
    endif
    call SyncSelections()
    set u = TT_SingleSwitchableSelectedHero(p)
    if u == null then
        call TT_RefreshTalentTreeSwitchButtonForPlayer(p)
        set p = null
        return
    endif
    call TT_ShowTalentTreeSwitchButtonDialog(p, u)
    set u = null
    set p = null
endfunction

function TT_CreateTalentTreeSwitchButton takes nothing returns nothing
    local framehandle gameUi
    local framehandle buttonFrame
    local framehandle iconFrame
    local framehandle labelFrame
    if not TT_MELEE_HERO_TALENTS and not TT_AGILITY_TALENT_TREE then
        return
    endif
    if TT_TREE_SWITCH_FRAME != null then
        return
    endif
    // Reforged 1.33+ displaces the cursor when FRAMEEVENT_CONTROL_CLICK fires on GLUEBUTTON; SIMPLEBUTTON avoids that engine bug.
    set gameUi = BlzGetOriginFrame(ORIGIN_FRAME_GAME_UI, 0)
    set buttonFrame = BlzCreateFrameByType("SIMPLEBUTTON", "ALASTalentTreeSwitchFrame", gameUi, "CommandButtonTemplate", 0)
    set iconFrame = BlzCreateFrameByType("BACKDROP", "ALASTalentTreeSwitchIcon", gameUi, "", 0)
    set labelFrame = BlzCreateFrameByType("TEXT", "ALASTalentTreeSwitchLabel", gameUi, "", 0)
    call BlzFrameSetSize(buttonFrame, 0.035, 0.035)
    call TT_PlaceFirstQuickActionButton(buttonFrame)
    call BlzFrameSetAllPoints(iconFrame, buttonFrame)
    call BlzFrameSetPoint(labelFrame, FRAMEPOINT_TOPLEFT, buttonFrame, FRAMEPOINT_TOPLEFT, 0.001, -0.001)
    call BlzFrameSetScale(labelFrame, 1.4)
    set TT_TREE_SWITCH_FRAME = buttonFrame
    set TT_TREE_SWITCH_ICON = iconFrame
    set TT_TREE_SWITCH_LABEL = labelFrame
    call BlzFrameSetEnable(buttonFrame, true)
    call BlzFrameSetTexture(iconFrame, "ReplaceableTextures\\CommandButtons\\BTNbackpack", 0, true)
    call BlzFrameSetAlpha(iconFrame, 80)
    call BlzFrameSetText(labelFrame, "")
    set TT_TREE_SWITCH_TOOLTIP_FRAME = TT_CreateQuickActionTooltip("ALASTalentTreeSwitchTooltip", buttonFrame, "天赋切换", "点击为当前选中的英雄切换天赋树。")
    set TT_TREE_SWITCH_FRAME_TRIGGER = CreateTrigger()
    call BlzTriggerRegisterFrameEvent(TT_TREE_SWITCH_FRAME_TRIGGER, buttonFrame, FRAMEEVENT_CONTROL_CLICK)
    call BlzTriggerRegisterFrameEvent(TT_TREE_SWITCH_FRAME_TRIGGER, buttonFrame, FRAMEEVENT_MOUSE_ENTER)
    call BlzTriggerRegisterFrameEvent(TT_TREE_SWITCH_FRAME_TRIGGER, buttonFrame, FRAMEEVENT_MOUSE_LEAVE)
    call TriggerAddAction(TT_TREE_SWITCH_FRAME_TRIGGER, function TT_OnTalentTreeSwitchFrameClicked)
    set TT_TREE_SWITCH_VISIBLE = true
    set gameUi = null
    set buttonFrame = null
    set iconFrame = null
    set labelFrame = null
endfunction

function TT_RebuildTalentTreeSwitchButtonAfterLoad takes nothing returns nothing
    local framehandle oldIcon = BlzGetFrameByName("ALASTalentTreeSwitchIcon", 0)
    local framehandle oldLabel = BlzGetFrameByName("ALASTalentTreeSwitchLabel", 0)
    local framehandle oldFrame = BlzGetFrameByName("ALASTalentTreeSwitchFrame", 0)
    if not TT_MELEE_HERO_TALENTS and not TT_AGILITY_TALENT_TREE then
        set oldIcon = null
        set oldLabel = null
        set oldFrame = null
        return
    endif
    call TT_DestroyQuickActionTooltip("ALASTalentTreeSwitchTooltip")
    if oldIcon != null then
        call BlzDestroyFrame(oldIcon)
    endif
    if oldLabel != null then
        call BlzDestroyFrame(oldLabel)
    endif
    if oldFrame != null then
        call BlzDestroyFrame(oldFrame)
    endif
    set TT_TREE_SWITCH_FRAME = null
    set TT_TREE_SWITCH_ICON = null
    set TT_TREE_SWITCH_LABEL = null
    set TT_TREE_SWITCH_TOOLTIP_FRAME = null
    set TT_TREE_SWITCH_FRAME_TRIGGER = null
    call TT_CreateTalentTreeSwitchButton()
    if TT_TREE_SWITCH_FRAME != null then
        set TT_TREE_SWITCH_VISIBLE = true
        set TT_TREE_SWITCH_DIRTY = true
        call TT_RefreshTalentTreeSwitchButton()
        call TT_SyncTalentTreeSwitchVisibility()
        call TT_LogAppend("event=TREE_SWITCH_BUTTON_REBUILT")
    endif
    set oldIcon = null
    set oldLabel = null
    set oldFrame = null
endfunction

function TT_EligiblePointCount takes integer level returns integer
    local integer i = 0
    local integer count = 0
    loop
        exitwhen i >= TT_POINT_COUNT
        if level >= TT_LEVEL_REQ[i] then
            set count = count + 1
        endif
        set i = i + 1
    endloop
    return count
endfunction

function TT_TrimMilestonesToCount takes unit u, integer count returns nothing
    local integer i = count
    loop
        exitwhen i >= TT_POINT_COUNT
        if GetUnitAbilityLevel(u, TT_LEVEL_MARKERS[i]) > 0 then
            call UnitRemoveAbility(u, TT_LEVEL_MARKERS[i])
        endif
        set i = i + 1
    endloop
endfunction

function TT_NotifyTalentDeficit takes unit u, integer missing, integer eligible returns nothing
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cff32cd32[天赋点]|r 检测到缺少 " + I2S(missing) + " 点；当前等级应有 " + I2S(eligible) + " 点，正在补发。")
endfunction

function TT_NotifyTalentExcess takes unit u, integer excess, integer eligible returns nothing
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cffff8c00[天赋点]|r 检测到超额 " + I2S(excess) + " 点；当前等级上限为 " + I2S(eligible) + " 点，已重建天赋，请重新选择。")
endfunction

function TT_ValidateTalentPoints takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    local integer level = GetHeroLevel(u)
    local integer eligible = 0
    local integer awarded = 0
    local integer earned = 0
    local integer master = 0
    local integer selected = 0
    local integer highest = 0
    local integer missing = 0
    local integer pending = 0
    if heroIndex < 0 or GetUnitAbilityLevel(u, 'T405') == 0 then
        return
    endif
    call TT_SyncAwardedFromMarkers(u)
    set eligible = TT_EligiblePointCount(level)
    set awarded = TT_AwardedCount(heroIndex)
    set earned = TT_EARNED_POINTS[heroIndex]
    set master = TT_TALENT_MASTER_LEVEL[heroIndex]
    set selected = TT_SelectedTierCount(u)
    set pending = TT_PENDING_POINTS[heroIndex]
    set highest = awarded
    if earned > highest then
        set highest = earned
    endif
    if selected > highest then
        set highest = selected
    endif
    if highest > eligible then
        set TT_RECONCILE_HEALTHY[heroIndex] = false
        call TT_LogHeroState(u, heroIndex, "POINT_RECONCILE_EXCESS")
        call TT_LogAppend("event=POINT_RECONCILE excess from=" + I2S(highest) + " to=" + I2S(eligible) + " award=" + I2S(awarded) + " earned=" + I2S(earned) + " master=" + I2S(master) + " selected=" + I2S(selected) + " level=" + I2S(level))
        call TT_TrimMilestonesToCount(u, eligible)
        set TT_AWARDED_MASK[heroIndex] = TT_LevelWeight(eligible) - 1
        set TT_EARNED_POINTS[heroIndex] = eligible
        call TT_NotifyTalentExcess(u, highest - eligible, eligible)
        call TT_LogFlush()
        call TT_ResetTalents(u)
        return
    endif
    if awarded < eligible then
        set missing = eligible - awarded
        set TT_RECONCILE_HEALTHY[heroIndex] = false
        call TT_LogHeroState(u, heroIndex, "POINT_RECONCILE_DEFICIT")
        call TT_LogAppend("event=POINT_RECONCILE missing=" + I2S(missing) + " awarded=" + I2S(awarded) + " eligible=" + I2S(eligible) + " level=" + I2S(level))
        call TT_GrantEarnedPoints(u)
    elseif not TT_RECONCILE_HEALTHY[heroIndex] then
        set TT_RECONCILE_HEALTHY[heroIndex] = true
        call TT_LogHeroState(u, heroIndex, "POINT_RECONCILE_OK")
    endif
endfunction

// SYN_RECIPE_DATA_BEGIN
function SYN_LoadRecipeData takes nothing returns nothing
    set SYN_RECIPE_COUNT = 0
endfunction
// SYN_RECIPE_DATA_END

function SYN_OpenWorkshopForHero takes player owner, unit anchor returns nothing
    local unit planner
    local real x
    local real y
    if owner == null or anchor == null or GetUnitTypeId(anchor) == 0 then
        set owner = null
        set anchor = null
        return
    endif
    set planner = LoadUnitHandle(SYN_STATE_TABLE, GetPlayerId(owner), 0)
    if planner == null or GetUnitTypeId(planner) == 0 then
        set x = GetUnitX(anchor) + 64.0
        set y = GetUnitY(anchor)
        set planner = CreateUnit(owner, SYN_WORKSHOP_PLANNER_UNIT_ID, x, y, GetUnitFacing(anchor))
        if planner != null then
            call SaveUnitHandle(SYN_STATE_TABLE, GetPlayerId(owner), 0, planner)
        endif
    endif
    if planner != null then
        call SelectUnitForPlayerSingle(planner, owner)
    endif
    set planner = null
    set owner = null
    set anchor = null
endfunction

function SYN_OnWorkshopMenu takes nothing returns nothing
    local unit caster
    if GetSpellAbilityId() != SYN_WORKSHOP_MENU_OPEN_ABILITY_ID then
        return
    endif
    set caster = GetTriggerUnit()
    if caster != null and GetUnitTypeId(caster) != 0 then
        call SYN_OpenWorkshopForHero(GetOwningPlayer(caster), caster)
    endif
    set caster = null
endfunction

function SYN_SingleSelectedWorkshopHero takes player p returns unit
    local group selected
    local unit u
    local unit found = null
    local integer heroes = 0
    if p == null then
        return null
    endif
    if GetPlayerController(p) != MAP_CONTROL_USER or GetPlayerSlotState(p) != PLAYER_SLOT_STATE_PLAYING then
        return null
    endif
    set selected = CreateGroup()
    call SyncSelections()
    call GroupEnumUnitsSelected(selected, p, null)
    loop
        set u = FirstOfGroup(selected)
        exitwhen u == null
        call GroupRemoveUnit(selected, u)
        if TT_IsLiveHero(u) and GetOwningPlayer(u) == p and not IsUnitType(u, UNIT_TYPE_DEAD) and GetUnitState(u, UNIT_STATE_LIFE) > 0 then
            set heroes = heroes + 1
            if heroes == 1 then
                set found = u
            endif
        endif
    endloop
    call DestroyGroup(selected)
    set selected = null
    set u = null
    if heroes != 1 then
        set found = null
    endif
    return found
endfunction

function SYN_RefreshWorkshopQuickButtonForPlayer takes player p returns nothing
    local unit u
    if SYN_WORKSHOP_BUTTON_FRAME == null then
        set p = null
        return
    endif
    if p == null or p != GetLocalPlayer() then
        set p = null
        return
    endif
    set u = SYN_SingleSelectedWorkshopHero(p)
    if u != null then
        call BlzFrameSetAlpha(SYN_WORKSHOP_BUTTON_ICON, 255)
    else
        call BlzFrameSetAlpha(SYN_WORKSHOP_BUTTON_ICON, 80)
    endif
    set u = null
    set p = null
endfunction

function SYN_RefreshWorkshopQuickButton takes nothing returns nothing
    call SYN_RefreshWorkshopQuickButtonForPlayer(GetLocalPlayer())
endfunction

function SYN_OnWorkshopButtonEvent takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local unit u
    local frameeventtype frameEvent = BlzGetTriggerFrameEvent()
    if frameEvent == FRAMEEVENT_MOUSE_ENTER then
        if SYN_WORKSHOP_TOOLTIP_FRAME != null then
            call BlzFrameSetVisible(SYN_WORKSHOP_TOOLTIP_FRAME, true)
        endif
        set p = null
        return
    elseif frameEvent == FRAMEEVENT_MOUSE_LEAVE then
        if SYN_WORKSHOP_TOOLTIP_FRAME != null then
            call BlzFrameSetVisible(SYN_WORKSHOP_TOOLTIP_FRAME, false)
        endif
        set p = null
        return
    endif
    if SYN_WORKSHOP_TOOLTIP_FRAME != null then
        call BlzFrameSetVisible(SYN_WORKSHOP_TOOLTIP_FRAME, false)
    endif
    if p == null or p != GetLocalPlayer() then
        set p = null
        return
    endif
    set u = SYN_SingleSelectedWorkshopHero(p)
    if u != null then
        call SYN_OpenWorkshopForHero(p, u)
    endif
    set u = null
    set p = null
endfunction

function SYN_CreateWorkshopQuickButton takes nothing returns nothing
    local framehandle gameUi
    local framehandle buttonFrame
    local framehandle iconFrame
    if not TT_ITEM_SYNTHESIS or SYN_WORKSHOP_BUTTON_FRAME != null then
        return
    endif
    set gameUi = BlzGetOriginFrame(ORIGIN_FRAME_GAME_UI, 0)
    set buttonFrame = BlzCreateFrameByType("SIMPLEBUTTON", "ALASWorkshopQuickFrame", gameUi, "CommandButtonTemplate", 0)
    set iconFrame = BlzCreateFrameByType("BACKDROP", "ALASWorkshopQuickIcon", gameUi, "", 0)
    call BlzFrameSetSize(buttonFrame, 0.035, 0.035)
    if TT_TREE_SWITCH_FRAME != null then
        call BlzFrameSetPoint(buttonFrame, FRAMEPOINT_CENTER, TT_TREE_SWITCH_FRAME, FRAMEPOINT_CENTER, 0.040, 0.0)
    else
        call TT_PlaceFirstQuickActionButton(buttonFrame)
    endif
    call BlzFrameSetAllPoints(iconFrame, buttonFrame)
    set SYN_WORKSHOP_BUTTON_FRAME = buttonFrame
    set SYN_WORKSHOP_BUTTON_ICON = iconFrame
    call BlzFrameSetTexture(iconFrame, "ReplaceableTextures\\CommandButtons\\BTNPeasant.blp", 0, true)
    call BlzFrameSetAlpha(iconFrame, 80)
    call BlzFrameSetVisible(buttonFrame, TT_TREE_SWITCH_VISIBLE)
    call BlzFrameSetVisible(iconFrame, TT_TREE_SWITCH_VISIBLE)
    set SYN_WORKSHOP_TOOLTIP_FRAME = TT_CreateQuickActionTooltip("ALASWorkshopButtonTooltip", buttonFrame, "宝库工坊", "点击在当前英雄旁创建或选中宝库规划师。")
    set SYN_WORKSHOP_BUTTON_TRIGGER = CreateTrigger()
    call BlzTriggerRegisterFrameEvent(SYN_WORKSHOP_BUTTON_TRIGGER, buttonFrame, FRAMEEVENT_CONTROL_CLICK)
    call BlzTriggerRegisterFrameEvent(SYN_WORKSHOP_BUTTON_TRIGGER, buttonFrame, FRAMEEVENT_MOUSE_ENTER)
    call BlzTriggerRegisterFrameEvent(SYN_WORKSHOP_BUTTON_TRIGGER, buttonFrame, FRAMEEVENT_MOUSE_LEAVE)
    call TriggerAddAction(SYN_WORKSHOP_BUTTON_TRIGGER, function SYN_OnWorkshopButtonEvent)
    set gameUi = null
    set buttonFrame = null
    set iconFrame = null
endfunction

function SYN_RebuildWorkshopQuickButtonAfterLoad takes nothing returns nothing
    local framehandle oldIcon = BlzGetFrameByName("ALASWorkshopQuickIcon", 0)
    local framehandle oldFrame = BlzGetFrameByName("ALASWorkshopQuickFrame", 0)
    if not TT_ITEM_SYNTHESIS or not SYN_INITED then
        set oldIcon = null
        set oldFrame = null
        return
    endif
    call TT_DestroyQuickActionTooltip("ALASWorkshopButtonTooltip")
    if oldIcon != null then
        call BlzDestroyFrame(oldIcon)
    endif
    if oldFrame != null then
        call BlzDestroyFrame(oldFrame)
    endif
    set SYN_WORKSHOP_BUTTON_FRAME = null
    set SYN_WORKSHOP_BUTTON_ICON = null
    set SYN_WORKSHOP_TOOLTIP_FRAME = null
    set SYN_WORKSHOP_BUTTON_TRIGGER = null
    call SYN_CreateWorkshopQuickButton()
    if SYN_WORKSHOP_BUTTON_FRAME != null then
        call TT_LogAppend("event=QUICK_ACTION_BUTTONS_REBUILT")
    endif
    set oldIcon = null
    set oldFrame = null
endfunction

function TT_OnQuickActionSelectionChanged takes nothing returns nothing
    local player p = GetTriggerPlayer()
    if p == null or p != GetLocalPlayer() then
        set p = null
        return
    endif
    set TT_TREE_SWITCH_DIRTY = true
    call TT_RefreshTalentTreeSwitchButtonForPlayer(p)
    call SYN_RefreshWorkshopQuickButtonForPlayer(p)
    set p = null
endfunction

function SYN_RecipeCanCraft takes unit u, integer recipeIndex returns boolean
    local integer ingredientIndex = 0
    local integer slot = 0
    local integer need = 0
    local integer have = 0
    local integer itemId = 0
    local item it = null
    if recipeIndex < 0 or recipeIndex >= SYN_RECIPE_COUNT then
        return false
    endif
    if SYN_RECIPE_UNIQUE[recipeIndex] == 1 and TT_InventoryCountAll(u, SYN_RECIPE_RESULT_ID[recipeIndex]) > 0 then
        return false
    endif
    loop
        exitwhen ingredientIndex >= SYN_RECIPE_ING_COUNT[recipeIndex]
        set itemId = SYN_RECIPE_ING_ID[recipeIndex * 5 + ingredientIndex]
        set need = SYN_RECIPE_ING_NEED[recipeIndex * 5 + ingredientIndex]
        set have = 0
        set slot = 0
        loop
            exitwhen slot > 5
            set it = UnitItemInSlot(u, slot)
            if it != null and GetItemTypeId(it) == itemId then
                set have = have + 1
            endif
            set slot = slot + 1
        endloop
        if have < need then
            set it = null
            return false
        endif
        set ingredientIndex = ingredientIndex + 1
    endloop
    set it = null
    return true
endfunction

function SYN_CollectConsumeItems takes unit u, integer recipeIndex returns boolean
    local integer ingredientIndex = 0
    local integer slot = 0
    local integer need = 0
    local integer itemId = 0
    local item it = null
    set SYN_CONSUME_COUNT = 0
    loop
        exitwhen ingredientIndex >= SYN_RECIPE_ING_COUNT[recipeIndex]
        set itemId = SYN_RECIPE_ING_ID[recipeIndex * 5 + ingredientIndex]
        set need = SYN_RECIPE_ING_NEED[recipeIndex * 5 + ingredientIndex]
        set slot = 0
        loop
            exitwhen slot > 5 or need <= 0
            set it = UnitItemInSlot(u, slot)
            if it != null and GetItemTypeId(it) == itemId then
                set SYN_CONSUME_ITEMS[SYN_CONSUME_COUNT] = it
                set SYN_CONSUME_IDS[SYN_CONSUME_COUNT] = itemId
                set SYN_CONSUME_COUNT = SYN_CONSUME_COUNT + 1
                set need = need - 1
            endif
            set slot = slot + 1
        endloop
        if need > 0 then
            set it = null
            return false
        endif
        set ingredientIndex = ingredientIndex + 1
    endloop
    set it = null
    return true
endfunction

function SYN_RestoreConsumedItems takes unit u, real x, real y returns nothing
    local integer i = 0
    local item it
    loop
        exitwhen i >= SYN_CONSUME_COUNT
        set it = CreateItem(SYN_CONSUME_IDS[i], x, y)
        if it != null and not UnitAddItem(u, it) then
            call SetItemPosition(it, x, y)
        endif
        set i = i + 1
    endloop
    set it = null
endfunction

function SYN_RemoveCreatedItems takes unit u returns nothing
    local integer i = 0
    local item it
    loop
        exitwhen i >= SYN_CREATED_COUNT
        set it = SYN_CREATED_ITEMS[i]
        if it != null then
            call UnitRemoveItem(u, it)
            call RemoveItem(it)
        endif
        set SYN_CREATED_ITEMS[i] = null
        set i = i + 1
    endloop
    set SYN_CREATED_COUNT = 0
    set it = null
endfunction

function SYN_TryCraft takes unit u returns boolean
    local integer recipeIndex = 0
    local integer i = 0
    local integer resultCount = 0
    local real x = 0.0
    local real y = 0.0
    local item it = null
    local boolean ok = true
    if u == null or GetUnitTypeId(u) == 0 or not TT_IsTalentHero(u) then
        return false
    endif
    if SYN_RECIPE_COUNT <= 0 then
        call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, SYN_MSG_NO_RECIPES)
        return false
    endif
    loop
        exitwhen recipeIndex >= SYN_RECIPE_COUNT
        if SYN_RecipeCanCraft(u, recipeIndex) then
            if not SYN_CollectConsumeItems(u, recipeIndex) then
                call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, SYN_MSG_CHANGED)
                return false
            endif
            set x = GetUnitX(u)
            set y = GetUnitY(u)
            set i = 0
            loop
                exitwhen i >= SYN_CONSUME_COUNT
                set it = SYN_CONSUME_ITEMS[i]
                if it != null then
                    call UnitRemoveItem(u, it)
                    call RemoveItem(it)
                endif
                set SYN_CONSUME_ITEMS[i] = null
                set i = i + 1
            endloop
            set SYN_CREATED_COUNT = 0
            set resultCount = SYN_RECIPE_RESULT_COUNT[recipeIndex]
            set i = 0
            loop
                exitwhen i >= resultCount
                set it = CreateItem(SYN_RECIPE_RESULT_ID[recipeIndex], x, y)
                if it == null then
                    set ok = false
                elseif UnitAddItem(u, it) then
                    set SYN_CREATED_ITEMS[SYN_CREATED_COUNT] = it
                    set SYN_CREATED_COUNT = SYN_CREATED_COUNT + 1
                else
                    call RemoveItem(it)
                    set ok = false
                endif
                exitwhen not ok
                set i = i + 1
            endloop
            if ok then
                if SYN_RECIPE_UNIQUE[recipeIndex] == 1 then
                    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, SYN_MSG_WING_SUCCESS + SYN_RECIPE_LABEL[recipeIndex])
                else
                    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, SYN_MSG_SUCCESS + SYN_RECIPE_LABEL[recipeIndex])
                endif
                call TT_LogAppend("event=SYNTHESIS_OK hero=" + GetUnitName(u) + " recipe=" + SYN_RECIPE_ID[recipeIndex] + " priority=" + I2S(SYN_RECIPE_PRIORITY[recipeIndex]))
                call TT_LogFlush()
                set it = null
                return true
            else
                call SYN_RemoveCreatedItems(u)
                call SYN_RestoreConsumedItems(u, x, y)
                call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, SYN_MSG_FAILED)
                call TT_LogAppend("event=SYNTHESIS_FAIL hero=" + GetUnitName(u) + " recipe=" + SYN_RECIPE_ID[recipeIndex])
                call TT_LogFlush()
                set it = null
                return false
            endif
        endif
        set recipeIndex = recipeIndex + 1
    endloop
    call TT_LogAppend("event=SYNTHESIS_NO_MATCH hero=" + GetUnitName(u) + " recipes=" + I2S(SYN_RECIPE_COUNT))
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, SYN_MSG_NO_MATCH)
    call TT_LogFlush()
    set it = null
    return false
endfunction

function SYN_OnItemUse takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item used = GetManipulatedItem()
    if u != null and used != null and GetItemTypeId(used) == SYN_STONE_ITEM_ID then
        call TT_LogAppend("event=SYNTHESIS_USE hero=" + GetUnitName(u) + " item=" + I2S(GetItemTypeId(used)))
        call TT_LogFlush()
        if SYN_TryCraft(u) then
            call UnitRemoveItem(u, used)
            call RemoveItem(used)
            call TT_LogAppend("event=SYNTHESIS_CONSUME hero=" + GetUnitName(u))
            call TT_LogFlush()
        endif
    endif
    set u = null
    set used = null
endfunction

function SYN_Init takes nothing returns nothing
    if not TT_ITEM_SYNTHESIS or SYN_INITED then
        return
    endif
    set SYN_INITED = true
    set SYN_STATE_TABLE = InitHashtable()
    call SYN_LoadRecipeData()
    set SYN_USE_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(SYN_USE_TRIGGER, EVENT_PLAYER_UNIT_USE_ITEM)
    call TriggerAddAction(SYN_USE_TRIGGER, function SYN_OnItemUse)
    set SYN_SPELL_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(SYN_SPELL_TRIGGER, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(SYN_SPELL_TRIGGER, function SYN_OnWorkshopMenu)
    call SYN_CreateWorkshopQuickButton()
    call TT_LogAppend("event=SYNTHESIS_INIT recipes=" + I2S(SYN_RECIPE_COUNT))
    call TT_LogFlush()
endfunction

function TT_EnsureHeroNow takes unit u returns nothing
    local integer heroIndex
    if not TT_IsTalentHero(u) then
        return
    endif
    set heroIndex = TT_RegisterHeroCore(u, true)
    if heroIndex < 0 then
        return
    endif
    if not TT_EnsureBackpack(u, heroIndex) then
        call TT_LogHeroState(u, heroIndex, "HERO_WAIT_BACKPACK")
        return
    endif
    if TT_CAMPAIGN_NATIVE_PRESERVED[heroIndex] then
        set TT_CAMPAIGN_NATIVE_PRESERVED[heroIndex] = false
    elseif TT_CAMPAIGN_SNAPSHOT_PENDING[heroIndex] then
        call TT_EnsureTalentMaster(u, heroIndex)
        call TT_RestoreTalentState(u)
        set TT_CAMPAIGN_SNAPSHOT_PENDING[heroIndex] = false
    else
        call TT_EnsureTalentMaster(u, heroIndex)
        call TT_CaptureTalentState(u)
        call TT_RestoreTalentState(u)
        call TT_EnsureTalentMaster(u, heroIndex)
    endif
    call TT_HideTalentBooks(u)
    call TT_SyncTalentChildren(u)
    call TT_HideSelectedTalentAbilities(u)
    call TT_SyncAttributeTalents(u)
    if GetUnitAbilityLevel(u, 'T405') > 0 then
        if TT_CAMPAIGN_NATIVE_POINTS_PENDING[heroIndex] then
            call TT_CampaignPreserveNativePoints(u, heroIndex)
            set TT_CAMPAIGN_NATIVE_POINTS_PENDING[heroIndex] = false
        endif
        call TT_ValidateTalentPoints(u)
        return
    endif
    call TT_ResetNativeTalents(u)
    call UnitAddAbility(u, 'T405')
    call UnitMakeAbilityPermanent(u, true, 'T405')
    call BlzUnitHideAbility(u, 'T405', true)
    if TT_CAMPAIGN_NATIVE_POINTS_PENDING[heroIndex] then
        call TT_CampaignPreserveNativePoints(u, heroIndex)
        set TT_CAMPAIGN_NATIVE_POINTS_PENDING[heroIndex] = false
    endif
    call TT_ValidateTalentPoints(u)
    call TT_LogHeroState(u, heroIndex, "HERO_INITIALIZED")
    call TT_LogFlush()
endfunction

function TT_EnsureHero takes unit u returns nothing
    if not TT_IsTalentHero(u) then
        return
    endif
    if not TT_START_READY then
        return
    endif
    call TT_EnsureHeroNow(u)
endfunction

function TT_HandleLevelGrant takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    if not TT_IsTalentHero(u) then
        return
    endif
    call TT_LogHeroState(u, heroIndex, "LEVEL_BEFORE_GRANT")
    call TT_EnsureHero(u)
    set heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex >= 0 then
        call TT_ValidateTalentPoints(u)
        call TT_LogHeroState(u, heroIndex, "LEVEL_AFTER_GRANT")
        call TT_LogFlush()
    endif
endfunction

function TT_OnLevel takes nothing returns nothing
    local unit u = GetLevelingUnit()
    call TT_HandleLevelGrant(u)
    set u = null
endfunction

function TT_IsTalentNodeAbilityId takes integer abilityId returns boolean
    if abilityId >= 'T100' and abilityId <= 'T15F' then
        return true
    endif
    if abilityId >= 'T200' and abilityId <= 'T213' then
        return true
    endif
    if abilityId >= 'T250' and abilityId <= 'T259' then
        return true
    endif
    if abilityId >= 'T500' and abilityId <= 'T505' then
        return true
    endif
    if abilityId >= 'T600' and abilityId <= 'T617' then
        return true
    endif
    return false
endfunction

function TT_ApplyTalentSelectionImmediate takes unit u, string reason returns nothing
    local integer heroIndex
    if not TT_IsTalentHero(u) then
        return
    endif
    set heroIndex = TT_RegisterHero(u)
    if heroIndex < 0 then
        return
    endif
    call TT_PreserveTalentNodes(u)
    call TT_CaptureTalentState(u)
    call TT_SyncTalentChildren(u)
    call TT_HideSelectedTalentAbilities(u)
    call TT_SyncAttributeTalents(u)
    call ExecuteFunc("TT_SyncArtifacts")
    if TT_AGILITY_TALENT_TREE then
        call TT_NotifyWarglaiveTreeChanged(u)
    endif
    call TT_LogAppend("event=TALENT_APPLY_IMMEDIATE hero=" + GetUnitName(u) + " index=" + I2S(heroIndex) + " reason=" + reason + " actual=" + TT_ActualSelectionText(u))
    call TT_LogFlush()
endfunction

function TT_OnHeroSkill takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local integer heroIndex
    if not TT_IsTalentHero(u) then
        set u = null
        return
    endif
    call TriggerSleepAction(0.20)
    if not TT_IsTalentHero(u) then
        set u = null
        return
    endif
    set heroIndex = TT_RegisterHero(u)
    call TT_ApplyTalentSelectionImmediate(u, "HERO_SKILL")
    call TT_LogHeroState(u, heroIndex, "HERO_SKILL")
    call TT_LogFlush()
    set u = null
endfunction

function TT_CampaignReconcilePanelPoints takes unit u returns nothing
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex < 0 or GetUnitAbilityLevel(u, 'T405') == 0 then
        return
    endif
    call TT_CaptureTalentState(u)
    call TT_LogHeroState(u, heroIndex, "PANEL_RECONCILE")
    call TT_ValidateTalentPoints(u)
    call TT_ScheduleTalentUiRebuild(u, heroIndex)
    call TT_LogFlush()
endfunction

function TT_OnPanelAbility takes nothing returns nothing
    local integer abilityId = GetSpellAbilityId()
    local unit u = GetTriggerUnit()
    if abilityId == 'AIni' or abilityId == 'AEqu' or abilityId == 'ASde' or abilityId == 'ATal' then
        call TT_LogAppend("event=PANEL_ABILITY hero=" + GetUnitName(u) + " id=" + I2S(abilityId))
        call TT_LogFlush()
        call TT_CampaignReconcilePanelPoints(u)
    elseif TT_IsTalentNodeAbilityId(abilityId) then
        call TT_ApplyTalentSelectionImmediate(u, "TALENT_NODE")
    endif
    set u = null
endfunction

function TT_OnHeroDeath takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local integer heroIndex
    if TT_IsTalentHero(u) then
        set heroIndex = TT_RegisterHero(u)
        call TT_CaptureTalentState(u)
        if heroIndex >= 0 then
            set TT_INCIN_TARGET[heroIndex] = null
            set TT_INCIN_STACKS[heroIndex] = 0
            set TT_INCIN_EXPIRE[heroIndex] = 0.0
            call TT_DemonHunterResetState(u, heroIndex)
        endif
        call TT_LogHeroState(u, heroIndex, "HERO_DEATH")
        call TT_LogFlush()
    endif
    set u = null
endfunction

function TT_OnReviveSettled takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local unit u = LoadUnitHandle(TT_REVIVE_TABLE, GetHandleId(t), 0)
    if u != null then
        call TT_EnsureHero(u)
        call TT_RestoreTalentState(u)
        call TT_GrantEarnedPoints(u)
        call TT_LogHeroState(u, TT_RegisterHero(u), "REVIVE_SETTLED")
        call TT_LogFlush()
    endif
    call FlushChildHashtable(TT_REVIVE_TABLE, GetHandleId(t))
    call DestroyTimer(t)
    set t = null
    set u = null
endfunction

function TT_OnHeroRevive takes nothing returns nothing
    local unit u = GetRevivingUnit()
    local timer t
    if not TT_IsTalentHero(u) then
        set u = null
        return
    endif
    call TT_LogHeroState(u, TT_RegisterHero(u), "REVIVE_START")
    call TT_LogFlush()
    call TT_EnsureHero(u)
    set t = CreateTimer()
    call SaveUnitHandle(TT_REVIVE_TABLE, GetHandleId(t), 0, u)
    call TimerStart(t, 0.10, false, function TT_OnReviveSettled)
    set t = null
    set u = null
endfunction

function TT_HasExclusiveArtifact takes unit u returns boolean
    return TT_InventoryCountAll(u, 'I107') > 0 or TT_InventoryCountAll(u, 'I108') > 0 or TT_InventoryCountAll(u, 'I109') > 0
endfunction

function TT_HasSealedArtifact takes unit u returns boolean
    return TT_InventoryCountAll(u, 'I107') > 0 or TT_InventoryCountAll(u, 'I108') > 0 or TT_InventoryCountAll(u, 'I109') > 0
endfunction

function TT_HasFullArtifact takes unit u returns boolean
    return TT_InventoryCountAll(u, 'I103') > 0 or TT_InventoryCountAll(u, 'I105') > 0 or TT_InventoryCountAll(u, 'I106') > 0
endfunction

function TT_SealedArtifactForPrimary takes unit u returns integer
    local integer primary = TT_PrimaryAttributeCode(u)
    if primary == 1 then
        return 'I109'
    elseif primary == 3 then
        return 'I108'
    elseif primary == 2 then
        return 'I107'
    endif
    return 0
endfunction

function TT_GrantArtifact takes unit u, integer itemId returns nothing
    local real x = GetUnitX(u)
    local real y = GetUnitY(u)
    local item it
    if itemId == 0 then
        return
    endif
    set it = CreateItem(itemId, x, y)
    if it == null then
        return
    endif
    if not UnitAddItem(u, it) then
        call SetItemPosition(it, x, y)
    endif
    call UnitAddAbility(u, 'T480')
    call UnitMakeAbilityPermanent(u, true, 'T480')
    call BlzUnitHideAbility(u, 'T480', true)
    set it = null
endfunction

function TT_GrantIncitingTotem takes unit u returns nothing
    local real x
    local real y
    local item it
    if u == null or GetUnitTypeId(u) == 0 or GetUnitAbilityLevel(u, 'T482') > 0 then
        return
    endif
    set x = GetUnitX(u)
    set y = GetUnitY(u)
    set it = CreateItem(TT_IncitingTotemItemId(u), x, y)
    if it != null and not UnitAddItem(u, it) then
        call SetItemPosition(it, x, y)
    endif
    call UnitAddAbility(u, 'T482')
    call UnitMakeAbilityPermanent(u, true, 'T482')
    call BlzUnitHideAbility(u, 'T482', true)
    set it = null
endfunction

function TT_ReplaceIncitingTotemItem takes unit u, item oldItem, integer newId, integer container, integer slot returns nothing
    local real x = GetUnitX(u)
    local real y = GetUnitY(u)
    local item newItem
    call UnitRemoveItem(u, oldItem)
    call RemoveItem(oldItem)
    if container == 1 then
        if UnitAddItemToSlotById(u, newId, slot) then
            return
        endif
    endif
    set newItem = CreateItem(newId, x, y)
    if newItem == null then
        return
    endif
    if container == 3 and UnitEquipItem(u, newItem) then
        set newItem = null
        return
    endif
    if not UnitAddItem(u, newItem) then
        call SetItemPosition(newItem, x, y)
    endif
    set newItem = null
endfunction

function TT_SyncIncitingTotemTier takes unit u returns nothing
    local integer desired = TT_IncitingTotemItemId(u)
    local integer i = 0
    local integer bagSize = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null and TT_IsIncitingTotemItem(GetItemTypeId(it)) and GetItemTypeId(it) != desired then
            call TT_ReplaceIncitingTotemItem(u, it, desired, 1, i)
            set it = null
            return
        endif
        set i = i + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set i = 0
    loop
        exitwhen i >= bagSize or i >= 30
        set it = UnitItemInBagSlot(u, i)
        if it != null and TT_IsIncitingTotemItem(GetItemTypeId(it)) and GetItemTypeId(it) != desired then
            call TT_ReplaceIncitingTotemItem(u, it, desired, 2, i)
            set it = null
            return
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(i))
        if it != null and TT_IsIncitingTotemItem(GetItemTypeId(it)) and GetItemTypeId(it) != desired then
            call TT_ReplaceIncitingTotemItem(u, it, desired, 3, i)
            set it = null
            return
        endif
        set i = i + 1
    endloop
    set it = null
endfunction

function TT_GrantUnsealItem takes unit u returns nothing
    local real x
    local real y
    local item it
    if u == null or GetUnitTypeId(u) == 0 or GetUnitAbilityLevel(u, 'T481') > 0 then
        return
    endif
    set x = GetUnitX(u)
    set y = GetUnitY(u)
    set it = CreateItem('I10A', x, y)
    if it != null and not UnitAddItem(u, it) then
        call SetItemPosition(it, x, y)
    endif
    call UnitAddAbility(u, 'T481')
    call UnitMakeAbilityPermanent(u, true, 'T481')
    call BlzUnitHideAbility(u, 'T481', true)
    set it = null
endfunction

function TT_SyncArtifactForUnit takes unit u returns nothing
    if not TT_IsLiveHero(u) then
        return
    endif
    if GetUnitAbilityLevel(u, 'T617') > 0 and GetUnitAbilityLevel(u, 'T480') == 0 and TT_InventoryCountAll(u, 'I106') == 0 then
        call TT_GrantArtifact(u, 'I106')
    endif
    if TT_ARTIFACT_CONTRACT then
        call TT_SyncEngineeringAuthorization(u)
        if GetUnitAbilityLevel(u, 'T480') == 0 and not TT_HasExclusiveArtifact(u) then
            if GetUnitAbilityLevel(u, 'T500') > 0 then
                call TT_GrantArtifact(u, TT_SealedArtifactForPrimary(u))
            endif
        endif
        if GetUnitAbilityLevel(u, 'T502') > 0 then
            call TT_GrantIncitingTotem(u)
            call TT_SyncIncitingTotemTier(u)
        endif
        if GetUnitAbilityLevel(u, 'T500') > 0 and GetUnitAbilityLevel(u, 'T503') > 0 then
            call TT_GrantUnsealItem(u)
        endif
        call TT_SyncAttributeTalents(u)
    elseif GetUnitAbilityLevel(u, 'T480') == 0 and not TT_HasExclusiveArtifact(u) then
        if GetUnitAbilityLevel(u, 'T115') > 0 then
            call TT_GrantArtifact(u, 'I103')
        elseif GetUnitAbilityLevel(u, 'T116') > 0 then
            call TT_GrantArtifact(u, 'I106')
        elseif GetUnitAbilityLevel(u, 'T117') > 0 then
            call TT_GrantArtifact(u, 'I105')
        endif
    endif
endfunction

function TT_FindSingleSealedArtifact takes unit u returns integer
    local integer i = 0
    local integer bagSize = 0
    local integer count = 0
    local item it
    set TT_ARTIFACT_FOUND = null
    set TT_ARTIFACT_CONTAINER = 0
    set TT_ARTIFACT_SLOT = 0
    if u == null or GetUnitTypeId(u) == 0 then
        return 0
    endif
    loop
        exitwhen i > 5
        set it = UnitItemInSlot(u, i)
        if it != null and TT_SealedArtifactFor(GetItemTypeId(it)) != 0 then
            set count = count + 1
            if count == 1 then
                set TT_ARTIFACT_FOUND = it
                set TT_ARTIFACT_CONTAINER = 1
                set TT_ARTIFACT_SLOT = i
            endif
        endif
        set i = i + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set i = 0
    loop
        exitwhen i >= bagSize or i >= 30
        set it = UnitItemInBagSlot(u, i)
        if it != null and TT_SealedArtifactFor(GetItemTypeId(it)) != 0 then
            set count = count + 1
            if count == 1 then
                set TT_ARTIFACT_FOUND = it
                set TT_ARTIFACT_CONTAINER = 2
                set TT_ARTIFACT_SLOT = i
            endif
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(i))
        if it != null and TT_SealedArtifactFor(GetItemTypeId(it)) != 0 then
            set count = count + 1
            if count == 1 then
                set TT_ARTIFACT_FOUND = it
                set TT_ARTIFACT_CONTAINER = 3
                set TT_ARTIFACT_SLOT = i
            endif
        endif
        set i = i + 1
    endloop
    set it = null
    return count
endfunction

function TT_RestoreDetachedArtifact takes unit u, item it, integer container, integer slot returns nothing
    local real x
    local real y
    if it == null then
        return
    endif
    if container == 1 then
        if not UnitAddItem(u, it) then
            set x = GetUnitX(u)
            set y = GetUnitY(u)
            call SetItemPosition(it, x, y)
        endif
    elseif container == 3 and UnitEquipItem(u, it) then
        return
    elseif UnitAddItem(u, it) then
        return
    else
        set x = GetUnitX(u)
        set y = GetUnitY(u)
        call SetItemPosition(it, x, y)
    endif
endfunction

function TT_OnArtifactUnsealUse takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item used = GetManipulatedItem()
    local item sealed = null
    local item created = null
    local integer fullId = 0
    local integer sealedCount = 0
    local integer container = 0
    local integer slot = 0
    local real x
    local real y
    if u == null or GetUnitTypeId(u) == 0 or used == null or not TT_IsUnsealItem(GetItemTypeId(used)) then
        set u = null
        set used = null
        return
    endif
    if TT_HasFullArtifact(u) then
        call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cffffcc00[符文石]|r 已携带完整神器，无法解封。")
        set u = null
        set used = null
        return
    endif
    set sealedCount = TT_FindSingleSealedArtifact(u)
    if sealedCount != 1 then
        if sealedCount == 0 then
            call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cffffcc00[符文石]|r 背包、扩展背包和装备栏中没有封印神器，未消耗。")
        else
            call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cffffcc00[符文石]|r 同时存在多件封印神器，为避免丢失，未消耗。")
        endif
        set u = null
        set used = null
        return
    endif
    set sealed = TT_ARTIFACT_FOUND
    set container = TT_ARTIFACT_CONTAINER
    set slot = TT_ARTIFACT_SLOT
    set fullId = TT_SealedArtifactFor(GetItemTypeId(sealed))
    call UnitRemoveItem(u, sealed)
    if container == 1 then
        if UnitAddItemToSlotById(u, fullId, slot) then
            set created = UnitItemInSlot(u, slot)
        endif
    else
        set created = UnitAddItemByIdSwapped(fullId, u)
        if container == 3 and created != null then
            call UnitEquipItem(u, created)
        endif
    endif
    if created == null or TT_InventoryCountAll(u, fullId) <= 0 then
        if created != null then
            call RemoveItem(created)
        endif
        call TT_RestoreDetachedArtifact(u, sealed, container, slot)
        call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cffffcc00[符文石]|r 完整神器放置失败，封印神器已恢复，符文石未消耗。")
        set u = null
        set used = null
        set sealed = null
        set created = null
        return
    endif
    call RemoveItem(sealed)
    call UnitRemoveItem(u, used)
    call RemoveItem(used)
    if GetUnitAbilityLevel(u, 'T480') == 0 then
        call UnitAddAbility(u, 'T480')
        call UnitMakeAbilityPermanent(u, true, 'T480')
        call BlzUnitHideAbility(u, 'T480', true)
    endif
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, "|cffffcc00[符文石]|r 神器已解封。")
    set u = null
    set used = null
    set sealed = null
    set created = null
endfunction

function TT_OnTalentRetrainUse takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item used = GetManipulatedItem()
    if u == null or used == null or GetItemTypeId(used) != TT_TALENT_RETRAIN_ITEM_ID then
        set u = null
        set used = null
        return
    endif
    if not TT_IsLiveHero(u) then
        set u = null
        set used = null
        return
    endif
    call TT_ResetTalents(u)
    call UnitRemoveItem(u, used)
    call RemoveItem(used)
    call TT_LogAppend("event=TALENT_RETRAIN_USE hero=" + GetUnitName(u))
    call TT_LogFlush()
    set u = null
    set used = null
endfunction

function TT_SyncArtifacts takes nothing returns nothing
    local integer i = 0
    local unit u
    loop
        exitwhen i >= TT_HERO_COUNT
        set u = TT_HEROES[i]
        call TT_SyncArtifactForUnit(u)
        set i = i + 1
    endloop
    set u = null
endfunction

function TT_ScanSelectedHeroes takes nothing returns nothing
    local integer playerIndex = 0
    local unit u
    loop
        exitwhen playerIndex >= bj_MAX_PLAYERS
        if GetPlayerController(Player(playerIndex)) == MAP_CONTROL_USER and GetPlayerSlotState(Player(playerIndex)) == PLAYER_SLOT_STATE_PLAYING then
            call GroupClear(TT_SCAN_GROUP)
            call GroupEnumUnitsSelected(TT_SCAN_GROUP, Player(playerIndex), null)
            loop
                set u = FirstOfGroup(TT_SCAN_GROUP)
                exitwhen u == null
                call GroupRemoveUnit(TT_SCAN_GROUP, u)
                if TT_RegisteredHeroIndex(u) < 0 then
                    call TT_EnsureHero(u)
                endif
            endloop
        endif
        set playerIndex = playerIndex + 1
    endloop
    set u = null
endfunction

function TT_SyncPlayers takes nothing returns nothing
    local integer heroIndex = 0
    local unit u
    if not TT_START_READY and not TT_LOAD_RECOVERY_PENDING then
        return
    endif
    if TT_LOAD_RECOVERY_PENDING then
        set TT_LOAD_RECOVERY_PENDING = false
        set TT_START_READY = true
        call TT_LogAppend("event=GAME_LOAD_BACKPACK_SYNC")
        call ExecuteFunc("TT_ScanInitial")
        call TT_RebuildTalentTreeSwitchButtonAfterLoad()
        call SYN_RebuildWorkshopQuickButtonAfterLoad()
        call SYN_RefreshWorkshopQuickButton()
        set TT_TREE_SWITCH_DIRTY = true
    endif
    call TT_ScanSelectedHeroes()
    loop
        exitwhen heroIndex >= TT_HERO_COUNT or heroIndex >= 64
        set u = TT_HEROES[heroIndex]
        if u != null and GetUnitTypeId(u) == 0 then
            set TT_HEROES[heroIndex] = null
            set u = null
        elseif TT_IsTalentHero(u) then
            if GetUnitAbilityLevel(u, 'T405') == 0 then
                call TT_EnsureHero(u)
                call TT_ResetNativeTalents(u)
            endif
            call TT_SyncAttributeTalents(u)
            if GetUnitAbilityLevel(u, 'T405') > 0 then
                if not TT_CAMPAIGN_UI_REBUILD_PENDING[heroIndex] and TT_SelectedTierCount(u) != TT_SELECTED_TIER_COUNT[heroIndex] then
                    call TT_CaptureTalentState(u)
                endif
                call TT_ValidateTalentPoints(u)
            endif
            call TT_DemonHunterSync(u, heroIndex)
        endif
        set heroIndex = heroIndex + 1
    endloop
    call TT_DemonHunterSyncSlows()
    call TT_DemonHunterSyncAfterimages()
    call TT_SyncArtifacts()
    if TT_TREE_SWITCH_DIRTY then
        call TT_RefreshTalentTreeSwitchButton()
    endif
    call TT_LogFlush()
    set u = null
endfunction

function TT_OnDamage takes nothing returns nothing
    local unit victim = BlzGetEventDamageTarget()
    local unit attacker = GetEventDamageSource()
    local real damage = GetEventDamage()
    local integer selected = 0
    local boolean eventIsAttack = BlzGetEventIsAttack()
    if TT_MELEE_HERO_TALENTS and victim != null and attacker != null and damage > 0.0 and eventIsAttack then
        if TT_DemonHunterTryEvade(victim, attacker) then
            set attacker = null
            set victim = null
            return
        endif
        if TT_IsDemonHunter(attacker) then
            call TT_DemonHunterApplyBladeReturn(attacker)
            set damage = GetEventDamage()
        endif
    endif
    if TT_AOE_BUSY and victim != null and attacker != null and damage > 0.0 then
        call TT_LogAppend("event=TALENT_DAMAGE_EVENT source=" + GetUnitName(attacker) + " target=" + GetUnitName(victim) + " damage=" + R2S(damage))
    endif
    if victim != null and attacker != null and damage > 0.0 and not TT_AOE_BUSY and eventIsAttack then
        if IsUnitEnemy(victim, GetOwningPlayer(attacker)) and not IsUnitType(victim, UNIT_TYPE_STRUCTURE) then
            if GetUnitAbilityLevel(attacker, 'T106') > 0 then
                set selected = 106
            elseif GetUnitAbilityLevel(attacker, 'T107') > 0 then
                set selected = 107
            elseif GetUnitAbilityLevel(attacker, 'T108') > 0 then
                set selected = 108
            endif
            if selected > 0 then
                call TT_LogAppend("event=TALENT_ATTACK hero=" + GetUnitName(attacker) + " victim=" + GetUnitName(victim) + " selected=" + I2S(selected) + " damage=" + R2S(damage) + " str=" + I2S(GetHeroStr(attacker, true)) + " agi=" + I2S(GetHeroAgi(attacker, true)) + " int=" + I2S(GetHeroInt(attacker, true)))
                call TT_LogFlush()
            endif
            if selected == 106 then
                call TT_ApplyCleaveTalent(attacker, victim, damage)
            elseif selected == 107 then
                call TT_ApplyBreakthroughTalent(attacker, victim)
            elseif selected == 108 then
                call TT_ApplyIncinerateTalent(attacker, victim)
            endif
        endif
    endif
    set attacker = null
    set victim = null
endfunction

function TT_ScanInitial takes nothing returns nothing
    local unit u
    call GroupEnumUnitsInRect(TT_SCAN_GROUP, bj_mapInitialPlayableArea, null)
    loop
        set u = FirstOfGroup(TT_SCAN_GROUP)
        exitwhen u == null
        call GroupRemoveUnit(TT_SCAN_GROUP, u)
        call TT_EnsureHero(u)
    endloop
    set u = null
endfunction

function TT_SchedulePrimedTalentUis takes nothing returns nothing
    local integer i = 0
    local unit u
    loop
        exitwhen i >= TT_HERO_COUNT or i >= 64
        if TT_TALENT_UI_PRIMING[i] then
            set u = TT_HEROES[i]
            if u != null and GetUnitTypeId(u) != 0 then
                call TT_ScheduleTalentUiRebuild(u, i)
            else
                set TT_TALENT_UI_PRIMING[i] = false
            endif
        endif
        set i = i + 1
    endloop
    set u = null
endfunction

function TT_MarkStartReady takes nothing returns nothing
    set TT_START_READY = true
    call TT_LogAppend("event=START_READY")
    if TT_REPLACEMENT_ACTIVE and TT_REPLACEMENT_NEW != null then
        call ExecuteFunc("TT_FlushDeferredHeroReplacement")
    else
        call TT_ScanInitial()
        call TT_SyncPlayers()
    endif
    call TT_SchedulePrimedTalentUis()
    set TT_TREE_SWITCH_DIRTY = true
    call TT_RefreshTalentTreeSwitchButton()
    call TT_LogFlush()
endfunction

function TT_HandleGameLoaded takes nothing returns nothing
    set TT_LOAD_RECOVERY_PENDING = true
endfunction

function TT_OnEnter takes nothing returns nothing
    local unit u = GetTriggerUnit()
    call TT_EnsureHero(u)
    set u = null
endfunction

function TT_OnTrained takes nothing returns nothing
    local unit u = GetTrainedUnit()
    call TT_EnsureHero(u)
    set u = null
endfunction

function TT_OnSold takes nothing returns nothing
    local unit u = GetSoldUnit()
    call TT_EnsureHero(u)
    set u = null
endfunction

function TT_OnSelected takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local integer heroIndex = TT_RegisteredHeroIndex(u)
    if u == null or heroIndex >= 0 then
        set u = null
        return
    endif
    call TT_LogAppend("event=HERO_SELECTED_CANDIDATE hero=" + GetUnitName(u) + " type=" + I2S(GetUnitTypeId(u)) + " live=" + TT_CampaignAuditBool(TT_IsLiveHero(u)) + " inventory=" + TT_CampaignAuditBool(TT_HasInventoryAbility(u)) + " user=" + TT_CampaignAuditBool(GetPlayerController(GetOwningPlayer(u)) == MAP_CONTROL_USER) + " playing=" + TT_CampaignAuditBool(GetPlayerSlotState(GetOwningPlayer(u)) == PLAYER_SLOT_STATE_PLAYING))
    if not TT_IsTalentHero(u) then
        call TT_LogAppend("event=HERO_SELECTED_SKIP hero=" + GetUnitName(u) + " reason=filter")
        call TT_LogFlush()
        set u = null
        return
    endif
    call TT_EnsureHero(u)
    set heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex >= 0 then
        call TT_LogHeroState(u, heroIndex, "HERO_SELECTED_REGISTERED")
        call TT_LogFlush()
        if GetTriggerPlayer() == GetLocalPlayer() then
            set TT_TREE_SWITCH_DIRTY = true
            call TT_RefreshTalentTreeSwitchButtonForPlayer(GetLocalPlayer())
        endif
    endif
    set u = null
endfunction

function TT_OnChat takes nothing returns nothing
    local player p = GetTriggerPlayer()
    local group g = CreateGroup()
    local unit u
    local string command = StringCase(GetEventPlayerChatString(), false)
    local integer affected = 0
    local integer strValue
    local integer agiValue
    local integer intValue
    local integer heroIndex
    if command == "talentlog" then
        call TT_LogAppend("event=MANUAL_FLUSH player=" + GetPlayerName(p))
        call TT_LogFlushNow()
        call DisplayTextToPlayer(p, 0, 0, "|cff32cd32[天赋日志]|r 已刷新 ALAS-TalentLog.txt。")
        call DestroyGroup(g)
        set g = null
        return
    endif
    if command == "talentstats" then
        call SyncSelections()
        call GroupEnumUnitsSelected(g, p, null)
        set u = FirstOfGroup(g)
        if TT_IsLiveHero(u) then
            set heroIndex = TT_RegisteredHeroIndex(u)
            set strValue = GetHeroStr(u, true)
            set agiValue = GetHeroAgi(u, true)
            set intValue = GetHeroInt(u, true)
            call TT_LogAppend("event=TALENT_STATS hero=" + GetUnitName(u) + " str=" + I2S(strValue) + " agi=" + I2S(agiValue) + " int=" + I2S(intValue) + " cleaveRadius=350.0 breakthroughDamage=90 burnStack=6 burnExplosion=120")
            call TT_LogFlush()
            call DisplayTextToPlayer(p, 0, 0, "|cff32cd32[天赋属性]|r 力量 " + I2S(strValue) + "，敏捷 " + I2S(agiValue) + "，智力 " + I2S(intValue) + "。")
            call DisplayTextToPlayer(p, 0, 0, "分裂半径 350，伤害 20%；破势每层攻速 +7%，满层践踏伤害 " + I2S(TT_BreakthroughDamage()) + "、眩晕 1 秒；燃灰每次追加层数×6，爆炸 120。")
            if heroIndex >= 0 then
                call DisplayTextToPlayer(p, 0, 0, "当前选择 " + TT_ActualSelectionText(u) + "；破势层数 " + I2S(TT_BREAKTHROUGH_STACKS[heroIndex]) + "；燃灰层数 " + I2S(TT_INCIN_STACKS[heroIndex]) + "。")
            endif
        else
            call DisplayTextToPlayer(p, 0, 0, "|cffff4444[天赋属性]|r 请先选中一个英雄。")
        endif
        call DestroyGroup(g)
        set g = null
        set u = null
        return
    endif
    if TT_TREE_SWITCH_COMMANDS and (command == "-talent config" or command == "talent config") then
        call TT_ShowTalentSwitchDialog(p)
        call DestroyGroup(g)
        set g = null
        return
    endif
    if TT_TREE_SWITCH_COMMANDS and command == "-talent use common" then
        call TT_SwitchSelectedTalentTree(p, 0)
        call DestroyGroup(g)
        set g = null
        return
    endif
    if TT_TREE_SWITCH_COMMANDS and command == "-talent use illidan" then
        call TT_SwitchSelectedTalentTree(p, 1)
        call DestroyGroup(g)
        set g = null
        return
    endif
    if TT_TREE_SWITCH_COMMANDS and command == "-talent use agility" then
        call TT_SwitchSelectedTalentTree(p, 2)
        call DestroyGroup(g)
        set g = null
        return
    endif
    if command != "talentreset" then
        call DestroyGroup(g)
        set g = null
        return
    endif
    call DisplayTextToPlayer(p, 0, 0, "|cff32cd32[天赋重置]|r 正在重置当前选中英雄的天赋……")
    call SyncSelections()
    call GroupEnumUnitsSelected(g, p, null)
    loop
        set u = FirstOfGroup(g)
        exitwhen u == null
        call GroupRemoveUnit(g, u)
        if TT_IsLiveHero(u) then
            call TT_ResetTalents(u)
            set affected = affected + 1
        endif
    endloop
    call DestroyGroup(g)
    if affected > 0 then
        call DisplayTextToPlayer(p, 0, 0, "|cff32cd32[天赋重置]|r 已重置 " + I2S(affected) + " 名选中英雄的天赋，并按当前等级恢复天赋点。")
    else
        call DisplayTextToPlayer(p, 0, 0, "|cffff4444[天赋重置]|r 未选中可用英雄。")
    endif
    set g = null
    set u = null
endfunction

function TT_RemoveForeignTalentBackpacks takes unit u, integer keepIndex returns nothing
    local integer slot = 0
    local integer backpackIndex = 0
    local item it
    loop
        exitwhen slot > 5
        set it = UnitItemInSlot(u, slot)
        if it != null then
            set backpackIndex = 0
            loop
                exitwhen backpackIndex >= 64
                if (GetItemTypeId(it) == TT_BackpackId(backpackIndex) or GetItemTypeId(it) == TT_AgilityBackpackId(backpackIndex)) and backpackIndex != keepIndex then
                    call RemoveItem(it)
                    set it = null
                    exitwhen true
                endif
                set backpackIndex = backpackIndex + 1
            endloop
        endif
        set slot = slot + 1
    endloop
    set it = null
endfunction

function TT_UnitCarriesItem takes unit u, item target returns boolean
    local integer slot = 0
    local item it
    loop
        exitwhen slot > 5
        set it = UnitItemInSlot(u, slot)
        if it == target then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set slot = 0
    loop
        exitwhen slot >= 30
        set it = UnitItemInBagSlot(u, slot)
        if it == target then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set slot = 0
    loop
        exitwhen slot >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(slot))
        if it == target then
            set it = null
            return true
        endif
        set slot = slot + 1
    endloop
    set it = null
    return false
endfunction

function TT_CaptureReplacementItems takes unit u returns nothing
    local integer slot = 0
    local item it
    loop
        exitwhen slot >= 30
        set it = UnitItemInBagSlot(u, slot)
        set TT_REPLACEMENT_BAG_ITEMS[slot] = it
        if it != null then
            call TT_LogAppend("event=HERO_REPLACEMENT_EXT_CAPTURE domain=bag slot=" + I2S(slot) + " id=" + I2S(GetItemTypeId(it)))
        endif
        set slot = slot + 1
    endloop
    set slot = 0
    loop
        exitwhen slot >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(slot))
        set TT_REPLACEMENT_EQUIPMENT_ITEMS[slot] = it
        if it != null then
            call TT_LogAppend("event=HERO_REPLACEMENT_EXT_CAPTURE domain=equipment slot=" + I2S(slot) + " id=" + I2S(GetItemTypeId(it)))
        endif
        set slot = slot + 1
    endloop
    set it = null
endfunction

function TT_RestoreReplacementEquipment takes unit u returns nothing
    local integer slot = 0
    local item it
    loop
        exitwhen slot >= 9
        set it = TT_REPLACEMENT_EQUIPMENT_ITEMS[slot]
        if it != null and GetItemTypeId(it) != 0 and not TT_UnitCarriesItem(u, it) then
            if UnitEquipItem(u, it) then
                call TT_LogAppend("event=HERO_REPLACEMENT_EXT_RESTORE domain=equipment slot=" + I2S(slot) + " id=" + I2S(GetItemTypeId(it)))
                call TT_LogFlush()
            elseif UnitAddItem(u, it) then
                call TT_LogAppend("event=HERO_REPLACEMENT_EXT_BAGGED domain=equipment slot=" + I2S(slot) + " id=" + I2S(GetItemTypeId(it)))
                call TT_LogFlush()
            else
                call SetItemPosition(it, GetUnitX(u), GetUnitY(u))
                call TT_LogAppend("event=HERO_REPLACEMENT_EXT_FAIL domain=equipment slot=" + I2S(slot) + " id=" + I2S(GetItemTypeId(it)))
                call TT_LogFlush()
            endif
        endif
        set TT_REPLACEMENT_EQUIPMENT_ITEMS[slot] = null
        set slot = slot + 1
    endloop
    set it = null
endfunction

function TT_RestoreReplacementBag takes unit u returns nothing
    local integer slot = 0
    local item it
    loop
        exitwhen slot >= 30
        set it = TT_REPLACEMENT_BAG_ITEMS[slot]
        if it != null and GetItemTypeId(it) != 0 and not TT_UnitCarriesItem(u, it) then
            if UnitAddItem(u, it) then
                call TT_LogAppend("event=HERO_REPLACEMENT_EXT_RESTORE domain=bag slot=" + I2S(slot) + " id=" + I2S(GetItemTypeId(it)))
                call TT_LogFlush()
            else
                call SetItemPosition(it, GetUnitX(u), GetUnitY(u))
                call TT_LogAppend("event=HERO_REPLACEMENT_EXT_FAIL domain=bag slot=" + I2S(slot) + " id=" + I2S(GetItemTypeId(it)))
                call TT_LogFlush()
            endif
        endif
        set TT_REPLACEMENT_BAG_ITEMS[slot] = null
        set slot = slot + 1
    endloop
    set it = null
endfunction

function TT_RestoreReplacementItems takes unit u returns nothing
    call TT_RestoreReplacementEquipment(u)
    call TT_RestoreReplacementBag(u)
endfunction

function TT_BeginHeroReplacement takes unit u returns nothing
    local integer heroIndex = -1
    if TT_REPLACEMENT_ACTIVE or u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set heroIndex = TT_RegisteredHeroIndex(u)
    if heroIndex < 0 then
        set heroIndex = TT_RegisterHeroCore(u, true)
    endif
    if heroIndex < 0 then
        call TT_LogAppend("event=HERO_REPLACEMENT_BEGIN_SKIP hero=" + GetUnitName(u) + " reason=not_registered")
        call TT_LogFlush()
        return
    endif
    call TT_CaptureReplacementItems(u)
    call TT_CaptureTalentState(u)
    set TT_REPLACEMENT_TREE_KIND = TT_UnitTalentTree(u, heroIndex)
    set TT_REPLACEMENT_ACTIVE = true
    set TT_REPLACEMENT_WAS_SELECTED = IsUnitSelected(u, GetOwningPlayer(u))
    set TT_REPLACEMENT_OLD = u
    set TT_REPLACEMENT_INDEX = heroIndex
    call TT_LogHeroState(u, heroIndex, "HERO_REPLACEMENT_BEGIN")
    call TT_LogFlush()
endfunction

function TT_EndHeroReplacement takes unit u returns nothing
    local integer heroIndex = TT_REPLACEMENT_INDEX
    local integer savedIndex = -1
    if not TT_REPLACEMENT_ACTIVE or u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if not TT_START_READY then
        set TT_REPLACEMENT_NEW = u
        call TT_LogAppend("event=HERO_REPLACEMENT_DEFER_INIT hero=" + GetUnitName(u))
        call TT_LogFlush()
        return
    endif
    if not TT_IsTalentHero(u) then
        call TT_LogAppend("event=HERO_REPLACEMENT_END_DEFER hero=" + GetUnitName(u) + " reason=not_player_hero")
        call TT_LogFlush()
        return
    endif
    if heroIndex < 0 then
        set heroIndex = TT_SavedBackpackIndex(u)
    endif
    if heroIndex < 0 then
        set heroIndex = TT_RegisterHeroCore(u, true)
    endif
    if heroIndex < 0 then
        call TT_LogAppend("event=HERO_REPLACEMENT_END_SKIP hero=" + GetUnitName(u) + " reason=no_slot")
        call TT_LogFlush()
        return
    endif
    set TT_HEROES[heroIndex] = u
    if TT_HERO_COUNT <= heroIndex then
        set TT_HERO_COUNT = heroIndex + 1
    endif
    set TT_TREE_KIND[heroIndex] = TT_REPLACEMENT_TREE_KIND
    set TT_TREE_KIND_SET[heroIndex] = true
    call TT_RestoreReplacementItems(u)
    set TT_CAMPAIGN_NATIVE_PRESERVED[heroIndex] = false
    set TT_CAMPAIGN_SNAPSHOT_PENDING[heroIndex] = true
    set savedIndex = TT_SavedBackpackIndex(u)
    if savedIndex >= 0 and savedIndex != heroIndex then
        call TT_RemoveForeignTalentBackpacks(u, heroIndex)
    endif
    if savedIndex < 0 then
        call TT_RemoveForeignTalentBackpacks(u, heroIndex)
    endif
    if not TT_EnsureBackpack(u, heroIndex) then
        call TT_LogHeroState(u, heroIndex, "HERO_REPLACEMENT_WAIT_BACKPACK")
        call TT_LogFlush()
    else
        call TT_EnsureHeroNow(u)
        call TT_LogHeroState(u, heroIndex, "HERO_REPLACEMENT_TALENT_RESET")
        call TT_ResetTalents(u)
        if TT_REPLACEMENT_WAS_SELECTED then
            call SelectUnitForPlayerSingle(u, GetOwningPlayer(u))
        endif
        call TT_LogHeroState(u, heroIndex, "HERO_REPLACEMENT_END")
        call TT_LogFlush()
    endif
    set TT_REPLACEMENT_ACTIVE = false
    set TT_REPLACEMENT_WAS_SELECTED = false
    set TT_REPLACEMENT_OLD = null
    set TT_REPLACEMENT_NEW = null
    set TT_REPLACEMENT_INDEX = -1
    set TT_REPLACEMENT_TREE_KIND = TT_TREE_KIND_COMMON
endfunction

function TT_YDWEReplaceHeroBJNull takes unit u, integer newUnitId, integer unitStateMethod returns nothing
    local unit oldUnit = u
    local unit newUnit
    local boolean wasHidden
    local integer slot = 0
    local item it
    local real ratio = 0.0
    if u == null or GetUnitTypeId(u) == 0 then
        set bj_lastReplacedUnit = u
        return
    endif
    if GetUnitTypeId(u) == newUnitId then
        set bj_lastReplacedUnit = u
        call TT_LogAppend("event=HERO_REPLACEMENT_SKIP_SAME_TYPE hero=" + GetUnitName(u) + " type=" + I2S(newUnitId))
        call TT_LogFlush()
        return
    endif
    call TT_BeginHeroReplacement(oldUnit)
    set wasHidden = IsUnitHidden(oldUnit)
    call ShowUnit(oldUnit, false)
    if newUnitId == 'ugol' then
        set newUnit = CreateBlightedGoldmine(GetOwningPlayer(oldUnit), GetUnitX(oldUnit), GetUnitY(oldUnit), GetUnitFacing(oldUnit))
    else
        set newUnit = CreateUnit(GetOwningPlayer(oldUnit), newUnitId, GetUnitX(oldUnit), GetUnitY(oldUnit), GetUnitFacing(oldUnit))
    endif
    if newUnit == null then
        call ShowUnit(oldUnit, not wasHidden)
        set TT_REPLACEMENT_ACTIVE = false
        set TT_REPLACEMENT_WAS_SELECTED = false
        set TT_REPLACEMENT_OLD = null
        set TT_REPLACEMENT_NEW = null
        set TT_REPLACEMENT_INDEX = -1
        set TT_REPLACEMENT_TREE_KIND = TT_TREE_KIND_COMMON
        set bj_lastReplacedUnit = oldUnit
        call TT_LogAppend("event=HERO_REPLACEMENT_CREATE_FAIL type=" + I2S(newUnitId))
        call TT_LogFlush()
        return
    endif
    if unitStateMethod == bj_UNIT_STATE_METHOD_RELATIVE then
        if GetUnitState(oldUnit, UNIT_STATE_MAX_LIFE) > 0.0 then
            set ratio = GetUnitState(oldUnit, UNIT_STATE_LIFE) / GetUnitState(oldUnit, UNIT_STATE_MAX_LIFE)
            call SetUnitState(newUnit, UNIT_STATE_LIFE, ratio * GetUnitState(newUnit, UNIT_STATE_MAX_LIFE))
        endif
        if GetUnitState(oldUnit, UNIT_STATE_MAX_MANA) > 0.0 and GetUnitState(newUnit, UNIT_STATE_MAX_MANA) > 0.0 then
            set ratio = GetUnitState(oldUnit, UNIT_STATE_MANA) / GetUnitState(oldUnit, UNIT_STATE_MAX_MANA)
            call SetUnitState(newUnit, UNIT_STATE_MANA, ratio * GetUnitState(newUnit, UNIT_STATE_MAX_MANA))
        endif
    elseif unitStateMethod == bj_UNIT_STATE_METHOD_ABSOLUTE then
        call SetUnitState(newUnit, UNIT_STATE_LIFE, GetUnitState(oldUnit, UNIT_STATE_LIFE))
        if GetUnitState(newUnit, UNIT_STATE_MAX_MANA) > 0.0 then
            call SetUnitState(newUnit, UNIT_STATE_MANA, GetUnitState(oldUnit, UNIT_STATE_MANA))
        endif
    elseif unitStateMethod == bj_UNIT_STATE_METHOD_MAXIMUM then
        call SetUnitState(newUnit, UNIT_STATE_LIFE, GetUnitState(newUnit, UNIT_STATE_MAX_LIFE))
        call SetUnitState(newUnit, UNIT_STATE_MANA, GetUnitState(newUnit, UNIT_STATE_MAX_MANA))
    endif
    call SetResourceAmount(newUnit, GetResourceAmount(oldUnit))
    if IsUnitType(oldUnit, UNIT_TYPE_HERO) and IsUnitType(newUnit, UNIT_TYPE_HERO) then
        call SetHeroXP(newUnit, GetHeroXP(oldUnit), false)
        loop
            exitwhen slot > 5
            set it = UnitItemInSlot(oldUnit, slot)
            if it != null then
                call UnitRemoveItem(oldUnit, it)
                if not UnitAddItem(newUnit, it) then
                    call SetItemPosition(it, GetUnitX(newUnit), GetUnitY(newUnit))
                endif
            endif
            set slot = slot + 1
        endloop
    endif
    if wasHidden then
        call KillUnit(oldUnit)
    endif
    call RemoveUnit(oldUnit)
    set bj_lastReplacedUnit = newUnit
    call TT_EndHeroReplacement(newUnit)
    set oldUnit = null
    set newUnit = null
    set it = null
endfunction

function TT_FlushDeferredHeroReplacement takes nothing returns nothing
    if TT_REPLACEMENT_ACTIVE and TT_REPLACEMENT_NEW != null then
        call TT_EndHeroReplacement(TT_REPLACEMENT_NEW)
    endif
    call TT_ScanInitial()
    call TT_SyncPlayers()
    call TT_LogFlush()
endfunction

function TT_Init takes nothing returns nothing
    local trigger chatTrigger
    local integer i = 0
    if TT_INITED then
        return
    endif
    set TT_INITED = true
    set TT_LOG_FILE = "ALAS-TalentLog-" + I2S(TT_CAMPAIGN_CHAPTER) + ".txt"
    set TT_BACKPACK_LOG_FILE = "ALAS-BackpackDecision-" + I2S(TT_CAMPAIGN_CHAPTER) + ".txt"
    set TT_LOG_CLOCK = CreateTimer()
    call TimerStart(TT_LOG_CLOCK, 8640000.0, false, function TT_NoOp)
    call TT_LogAppend("event=INIT version=v142 chapter=" + I2S(TT_CAMPAIGN_CHAPTER) + " maxLevel=" + I2S(TT_MAX_LEVEL) + " points=" + I2S(TT_POINT_COUNT))
    call TT_LogFlush()
    if TT_MAX_LEVEL < 1 then
        set TT_MAX_LEVEL = 1
    endif
    set TT_POINT_COUNT = TT_MAX_LEVEL
    if TT_POINT_COUNT > 6 then
        set TT_POINT_COUNT = 6
    endif
    loop
        exitwhen i >= TT_POINT_COUNT
        if TT_MAX_LEVEL <= 6 then
            set TT_LEVEL_REQ[i] = i + 1
        else
            set TT_LEVEL_REQ[i] = 1 + ((i * (TT_MAX_LEVEL - 1) + 4) / 5)
        endif
        set i = i + 1
    endloop
    call TT_EnsureLevelMarkers()
    set i = 0
    set chatTrigger = CreateTrigger()
    loop
        exitwhen i >= bj_MAX_PLAYERS
        call TriggerRegisterPlayerChatEvent(chatTrigger, Player(i), "", false)
        set i = i + 1
    endloop
    call TriggerAddAction(chatTrigger, function TT_OnChat)
    set i = 0
    set TT_SCAN_GROUP = CreateGroup()
    set TT_DH_GROUP = CreateGroup()
    set TT_RECT = Rect(GetRectMinX(bj_mapInitialPlayableArea), GetRectMinY(bj_mapInitialPlayableArea), GetRectMaxX(bj_mapInitialPlayableArea), GetRectMaxY(bj_mapInitialPlayableArea))
    set TT_REGION = CreateRegion()
    call RegionAddRect(TT_REGION, TT_RECT)
    set TT_ENTER_TRIGGER = CreateTrigger()
    call TriggerRegisterEnterRegion(TT_ENTER_TRIGGER, TT_REGION, null)
    call TriggerAddAction(TT_ENTER_TRIGGER, function TT_OnEnter)
    set TT_SUMMON_SEAL_TRIGGER = CreateTrigger()
    call TriggerRegisterEnterRectSimple(TT_SUMMON_SEAL_TRIGGER, GetPlayableMapRect())
    call TriggerAddAction(TT_SUMMON_SEAL_TRIGGER, function TT_OnSummonSealEnter)
    set TT_SELECT_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_SELECT_TRIGGER, EVENT_PLAYER_UNIT_SELECTED)
    call TriggerAddAction(TT_SELECT_TRIGGER, function TT_OnSelected)
    set TT_LOAD_TRIGGER = CreateTrigger()
    call TriggerRegisterGameLoadedEventBJ(TT_LOAD_TRIGGER)
    call TriggerAddAction(TT_LOAD_TRIGGER, function TT_HandleGameLoaded)
    call TT_CreateTalentTreeSwitchButton()
    set TT_TRAIN_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_TRAIN_TRIGGER, EVENT_PLAYER_UNIT_TRAIN_FINISH)
    call TriggerAddAction(TT_TRAIN_TRIGGER, function TT_OnTrained)
    set TT_SELL_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_SELL_TRIGGER, EVENT_PLAYER_UNIT_SELL)
    call TriggerAddAction(TT_SELL_TRIGGER, function TT_OnSold)
    set TT_DAMAGE_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_DAMAGE_TRIGGER, EVENT_PLAYER_UNIT_DAMAGED)
    call TriggerAddAction(TT_DAMAGE_TRIGGER, function TT_OnDamage)
    set TT_LEVEL_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_LEVEL_TRIGGER, EVENT_PLAYER_HERO_LEVEL)
    call TriggerAddAction(TT_LEVEL_TRIGGER, function TT_OnLevel)
    set TT_REVIVE_TABLE = InitHashtable()
    set TT_FX_TABLE = InitHashtable()
    set TT_SKILL_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_SKILL_TRIGGER, EVENT_PLAYER_HERO_SKILL)
    call TriggerAddAction(TT_SKILL_TRIGGER, function TT_OnHeroSkill)
    set TT_PANEL_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_PANEL_TRIGGER, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(TT_PANEL_TRIGGER, function TT_OnPanelAbility)
    set TT_ARTIFACT_USE_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_ARTIFACT_USE_TRIGGER, EVENT_PLAYER_UNIT_USE_ITEM)
    call TriggerAddAction(TT_ARTIFACT_USE_TRIGGER, function TT_OnArtifactUnsealUse)
    call TriggerAddAction(TT_ARTIFACT_USE_TRIGGER, function TT_OnTalentRetrainUse)
    set TT_DEATH_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_DEATH_TRIGGER, EVENT_PLAYER_UNIT_DEATH)
    call TriggerAddAction(TT_DEATH_TRIGGER, function TT_OnHeroDeath)
    call TriggerAddAction(TT_DEATH_TRIGGER, function TT_OnAnyUnitDeath)
    set TT_REVIVE_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(TT_REVIVE_TRIGGER, EVENT_PLAYER_HERO_REVIVE_FINISH)
    call TriggerAddAction(TT_REVIVE_TRIGGER, function TT_OnHeroRevive)
    if TT_MELEE_HERO_TALENTS then
        set TT_DH_ORDER_TRIGGER = CreateTrigger()
        call TriggerRegisterAnyUnitEventBJ(TT_DH_ORDER_TRIGGER, EVENT_PLAYER_UNIT_ISSUED_ORDER)
        call TriggerAddAction(TT_DH_ORDER_TRIGGER, function TT_DemonHunterOnOrder)
        set TT_DH_MB_CAST_TRIGGER = CreateTrigger()
        call TriggerRegisterAnyUnitEventBJ(TT_DH_MB_CAST_TRIGGER, EVENT_PLAYER_UNIT_SPELL_CAST)
        call TriggerAddAction(TT_DH_MB_CAST_TRIGGER, function TT_DemonHunterOnManaBurnCast)
        set TT_DH_MB_EFFECT_TRIGGER = CreateTrigger()
        call TriggerRegisterAnyUnitEventBJ(TT_DH_MB_EFFECT_TRIGGER, EVENT_PLAYER_UNIT_SPELL_EFFECT)
        call TriggerAddAction(TT_DH_MB_EFFECT_TRIGGER, function TT_DemonHunterOnManaBurnEffect)
    endif
    call TimerStart(CreateTimer(), 1.50, false, function TT_MarkStartReady)
    call TimerStart(CreateTimer(), 1.00, true, function TT_SyncPlayers)
    call SYN_Init()
    if TT_TREE_SWITCH_FRAME != null or SYN_WORKSHOP_BUTTON_FRAME != null then
        set TT_TREE_SWITCH_SELECTION_TRIGGER = CreateTrigger()
        call TriggerRegisterAnyUnitEventBJ(TT_TREE_SWITCH_SELECTION_TRIGGER, EVENT_PLAYER_UNIT_SELECTED)
        call TriggerRegisterAnyUnitEventBJ(TT_TREE_SWITCH_SELECTION_TRIGGER, EVENT_PLAYER_UNIT_DESELECTED)
        call TriggerAddAction(TT_TREE_SWITCH_SELECTION_TRIGGER, function TT_OnQuickActionSelectionChanged)
        set TT_TREE_SWITCH_VISIBILITY_TIMER = CreateTimer()
        call TimerStart(TT_TREE_SWITCH_VISIBILITY_TIMER, 0.05, true, function TT_OnTalentTreeSwitchVisibilityTimer)
    endif
    set chatTrigger = null
endfunction
