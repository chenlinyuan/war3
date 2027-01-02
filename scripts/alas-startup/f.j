//============================================================================
// ALAS EQUIPMENT - unified startup acknowledgement
//============================================================================
function ALAS_StartupMessage takes nothing returns nothing
    call Preload("[ALAS-STATIC] |cff00ff00[ALAS 装备系统]|r 已加载：物品/技能浏览器、四翼、魔神之握、霜之哀伤、埃辛诺斯战刃。")
    call Preload("[ALAS-STATIC] 输入 qt 开全图")
    call Preload("[ALAS-STATIC] 输入 unitinfo 查看 movespeed / attackrange 命令")
endfunction

function ALAS_InitGuide takes nothing returns nothing
    local string description = ""
    local quest guide
    set description = "|cff00ff00选择要修改的英雄后，在聊天栏输入命令。|r|n"
    set description = description + "|cffff8c00修改与浏览|r|n"
    set description = description + "|cffffcc00search 关键词|r：搜索装备；|cffffcc00additem 名称或ID [数量]|r：添加装备。|n"
    set description = description + "|cffffcc00listskill 关键词|r：搜索技能；|cffffcc00addskill 名称或ID [等级]|r：添加技能。|n"
    set description = description + "|cffff8c00控制与地图|r|n"
    set description = description + "|cffffcc00qt|r：开启持续全图；|cffffcc00wgl config|r：打开战刃设置。|n"
    set description = description + "|cffff8c00神器、四翼与工程|r|n"
    set description = description + "神器主动、四翼与工程终端可通过 |cffffcc00additem|r 获取；对应主动技能也可用 |cffffcc00addskill|r 添加。|n"
    set description = description + "宝库部署核心、Alpha 工程终端和卓越工程终端同样可用 |cffffcc00additem|r 获取。"
    set guide = CreateQuest()
    call QuestSetTitle(guide, "ALAS 修改指南")
    call QuestSetDescription(guide, description)
    call QuestSetIconPath(guide, "ReplaceableTextures\\CommandButtons\\BTNManual2.blp")
    call QuestSetRequired(guide, false)
    call QuestSetDiscovered(guide, true)
    call QuestSetCompleted(guide, false)
    set guide = null
endfunction

function ALAS_SpawnLostTempleTestHero takes nothing returns nothing
    local player owner = Player(0)
    local integer startIndex
    local real x
    local real y
    local unit hero
    if not ALAS_LOSTTEMPLE_TEST_KIT then
        return
    endif
    set startIndex = GetPlayerStartLocation(owner)
    if startIndex < 0 then
        set startIndex = 0
    endif
    set x = GetStartLocationX(startIndex)
    set y = GetStartLocationY(startIndex)
    set hero = CreateUnit(owner, 'Hmkg', x, y, 270.0)
    if hero == null then
        return
    endif
    call SetHeroLevel(hero, 10, false)
    call SetHeroAgi(hero, 100, true)
    call SetHeroInt(hero, 100, true)
    call CreateItem('ecof', x + 128.0, y)
    call CreateItem('ecof', x - 128.0, y)
    set hero = null
endfunction

function ALAS_ScheduleLostTempleTestHero takes nothing returns nothing
    if not ALAS_LOSTTEMPLE_TEST_KIT then
        return
    endif
    call TimerStart(CreateTimer(), 0.20, false, function ALAS_SpawnLostTempleTestHero)
endfunction
