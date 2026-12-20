// 1.27-compatible item workshop and synthesis runtime.

// ACS_RECIPE_DATA_BEGIN
function ACS_LoadRecipeData takes nothing returns nothing
    set ACS_RECIPE_COUNT = 0
endfunction
// ACS_RECIPE_DATA_END

function ACS_CreateFormulaQuest takes nothing returns nothing
    if ACS_FORMULA_QUEST_CREATED then
        return
    endif
    call CreateQuestBJ(bj_QUESTTYPE_OPT_DISCOVERED, ACS_FORMULA_TITLE, ACS_FORMULA_DESCRIPTION, ACS_FORMULA_ICON)
    set ACS_FORMULA_QUEST_CREATED = true
endfunction

function ACS_IsHero takes unit u returns boolean
    return u != null and GetUnitTypeId(u) != 0 and IsUnitType(u, UNIT_TYPE_HERO)
endfunction

function ACS_InventoryCount takes unit u, integer itemId returns integer
    local integer count = 0
    local integer slot = 0
    local item it = null
    loop
        exitwhen slot > 5
        set it = UnitItemInSlot(u, slot)
        if it != null and GetItemTypeId(it) == itemId then
            set count = count + 1
        endif
        set slot = slot + 1
    endloop
    set it = null
    return count
endfunction

function ACS_OnWorkshopMenu takes nothing returns nothing
    local unit caster
    local unit planner
    local player owner
    local real x
    local real y
    if GetSpellAbilityId() != ACS_WORKSHOP_MENU_OPEN_ABILITY_ID then
        return
    endif
    set caster = GetTriggerUnit()
    if caster == null or GetUnitTypeId(caster) == 0 then
        set caster = null
        return
    endif
    set owner = GetOwningPlayer(caster)
    set planner = LoadUnitHandle(ACS_STATE_TABLE, GetPlayerId(owner), 0)
    if planner == null or GetUnitTypeId(planner) == 0 then
        set x = GetUnitX(caster) + 64.0
        set y = GetUnitY(caster)
        set planner = CreateUnit(owner, ACS_WORKSHOP_PLANNER_UNIT_ID, x, y, GetUnitFacing(caster))
        if planner != null then
            call SaveUnitHandle(ACS_STATE_TABLE, GetPlayerId(owner), 0, planner)
        endif
    endif
    if planner != null then
        call SelectUnitForPlayerSingle(planner, owner)
    endif
    set planner = null
    set caster = null
endfunction

function ACS_RecipeCanCraft takes unit u, integer recipeIndex returns boolean
    local integer ingredientIndex = 0
    local integer slot = 0
    local integer need = 0
    local integer have = 0
    local integer itemId = 0
    local item it = null
    if recipeIndex < 0 or recipeIndex >= ACS_RECIPE_COUNT then
        return false
    endif
    if ACS_RECIPE_UNIQUE[recipeIndex] == 1 and ACS_InventoryCount(u, ACS_RECIPE_RESULT_ID[recipeIndex]) > 0 then
        return false
    endif
    loop
        exitwhen ingredientIndex >= ACS_RECIPE_ING_COUNT[recipeIndex]
        set itemId = ACS_RECIPE_ING_ID[recipeIndex * 5 + ingredientIndex]
        set need = ACS_RECIPE_ING_NEED[recipeIndex * 5 + ingredientIndex]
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

function ACS_CollectConsumeItems takes unit u, integer recipeIndex returns boolean
    local integer ingredientIndex = 0
    local integer slot = 0
    local integer need = 0
    local integer itemId = 0
    local item it = null
    set ACS_CONSUME_COUNT = 0
    loop
        exitwhen ingredientIndex >= ACS_RECIPE_ING_COUNT[recipeIndex]
        set itemId = ACS_RECIPE_ING_ID[recipeIndex * 5 + ingredientIndex]
        set need = ACS_RECIPE_ING_NEED[recipeIndex * 5 + ingredientIndex]
        set slot = 0
        loop
            exitwhen slot > 5 or need <= 0
            set it = UnitItemInSlot(u, slot)
            if it != null and GetItemTypeId(it) == itemId then
                set ACS_CONSUME_ITEMS[ACS_CONSUME_COUNT] = it
                set ACS_CONSUME_IDS[ACS_CONSUME_COUNT] = itemId
                set ACS_CONSUME_COUNT = ACS_CONSUME_COUNT + 1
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

function ACS_RestoreConsumedItems takes unit u, real x, real y returns nothing
    local integer i = 0
    local item it
    loop
        exitwhen i >= ACS_CONSUME_COUNT
        set it = CreateItem(ACS_CONSUME_IDS[i], x, y)
        if it != null and not UnitAddItem(u, it) then
            call SetItemPosition(it, x, y)
        endif
        set i = i + 1
    endloop
    set it = null
endfunction

function ACS_RemoveCreatedItems takes unit u returns nothing
    local integer i = 0
    local item it
    loop
        exitwhen i >= ACS_CREATED_COUNT
        set it = ACS_CREATED_ITEMS[i]
        if it != null then
            call UnitRemoveItem(u, it)
            call RemoveItem(it)
        endif
        set ACS_CREATED_ITEMS[i] = null
        set i = i + 1
    endloop
    set ACS_CREATED_COUNT = 0
    set it = null
endfunction

function ACS_TryCraft takes unit u returns boolean
    local integer recipeIndex = 0
    local integer i = 0
    local integer resultCount = 0
    local real x = 0.0
    local real y = 0.0
    local item it = null
    local boolean ok = true
    if not ACS_IsHero(u) then
        return false
    endif
    if ACS_RECIPE_COUNT <= 0 then
        call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, ACS_MSG_NO_RECIPES)
        return false
    endif
    loop
        exitwhen recipeIndex >= ACS_RECIPE_COUNT
        if ACS_RecipeCanCraft(u, recipeIndex) then
            if not ACS_CollectConsumeItems(u, recipeIndex) then
                call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, ACS_MSG_CHANGED)
                return false
            endif
            set x = GetUnitX(u)
            set y = GetUnitY(u)
            set i = 0
            loop
                exitwhen i >= ACS_CONSUME_COUNT
                set it = ACS_CONSUME_ITEMS[i]
                if it != null then
                    call UnitRemoveItem(u, it)
                    call RemoveItem(it)
                endif
                set ACS_CONSUME_ITEMS[i] = null
                set i = i + 1
            endloop
            set ACS_CREATED_COUNT = 0
            set resultCount = ACS_RECIPE_RESULT_COUNT[recipeIndex]
            set i = 0
            loop
                exitwhen i >= resultCount
                set it = CreateItem(ACS_RECIPE_RESULT_ID[recipeIndex], x, y)
                if it == null then
                    set ok = false
                elseif UnitAddItem(u, it) then
                    set ACS_CREATED_ITEMS[ACS_CREATED_COUNT] = it
                    set ACS_CREATED_COUNT = ACS_CREATED_COUNT + 1
                else
                    call RemoveItem(it)
                    set ok = false
                endif
                exitwhen not ok
                set i = i + 1
            endloop
            if ok then
                if ACS_RECIPE_UNIQUE[recipeIndex] == 1 then
                    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, ACS_MSG_WING_SUCCESS + ACS_RECIPE_LABEL[recipeIndex])
                else
                    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, ACS_MSG_SUCCESS + ACS_RECIPE_LABEL[recipeIndex])
                endif
                set it = null
                return true
            else
                call ACS_RemoveCreatedItems(u)
                call ACS_RestoreConsumedItems(u, x, y)
                call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, ACS_MSG_FAILED)
                set it = null
                return false
            endif
        endif
        set recipeIndex = recipeIndex + 1
    endloop
    call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0, ACS_MSG_NO_MATCH)
    set it = null
    return false
endfunction

function ACS_OnItemUse takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item used = GetManipulatedItem()
    if u != null and used != null and GetItemTypeId(used) == ACS_STONE_ITEM_ID then
        if ACS_TryCraft(u) then
            call UnitRemoveItem(u, used)
            call RemoveItem(used)
        endif
    endif
    set u = null
    set used = null
endfunction

function ACS_Init takes nothing returns nothing
    if ACS_INITED then
        return
    endif
    set ACS_INITED = true
    set ACS_STATE_TABLE = InitHashtable()
    call ACS_LoadRecipeData()
    call ACS_CreateFormulaQuest()
    set ACS_USE_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(ACS_USE_TRIGGER, EVENT_PLAYER_UNIT_USE_ITEM)
    call TriggerAddAction(ACS_USE_TRIGGER, function ACS_OnItemUse)
    set ACS_SPELL_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(ACS_SPELL_TRIGGER, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(ACS_SPELL_TRIGGER, function ACS_OnWorkshopMenu)
endfunction
