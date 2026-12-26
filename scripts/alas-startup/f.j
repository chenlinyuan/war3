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
    local questitem guideEntry
    set description = description + "|cff00ff00先选择要修改的英雄，再按 Enter 输入命令。|r"
    set description = description + "|n|cffaaaaaa装备和技能命令作用于当前选中的英雄，其他命令只影响输入者。|r|n"
    set description = description + "|cffff8c00一、搜索与添加|r|n"
    set description = description + "|cffffcc00search 关键词|r：搜索装备名称和ID。|n"
    set description = description + "|cffffcc00additem 名称或ID [数量]|r：添加装备；同名时使用搜索显示的ID。|n"
    set description = description + "|cffffcc00listskill 关键词|r：搜索技能名称和ID。|n"
    set description = description + "|cffffcc00addskill 技能名或ID [等级]|r：添加技能；同名时使用搜索显示的ID。|n"
    set description = description + "|cffff8c00二、地图与蛋刀|r|n"
    set description = description + "|cffffcc00qt|r：开启持续全图。|n"
    set description = description + "|cffffcc00wgl config|r：打开设置窗口，可调整地形模式、撞断树木和冲锋幻影。|n"
    set description = description + "|cffff8c00三、三神器与主动技能|r|n"
    set description = description + "|cff66ccff魔神之握|r：对应主动技能“死亡之指”，也可用 |cffffcc00addskill 死亡之指|r 手动添加。|n"
    set description = description + "|cff66ccff霜之哀伤|r：对应主动技能“冰封践踏”，也可用 |cffffcc00addskill 冰封践踏|r 手动添加。|n"
    set description = description + "|cff66ccff埃辛诺斯战刃|r：对应主动技能“冲锋”，也可用 |cffffcc00addskill 冲锋|r 手动添加。|n"
    set description = description + "|cffaaaaaa神器正常获得后会自动提供对应主动技能；addskill只添加技能本身，不替代additem获取神器。|r|n"
    set description = description + "|cffff8c00四、四翼|r|n"
    set description = description + "堕落天使之翼：吸血与生存；炽天使之翼：团队辅助与重生。|n"
    set description = description + "恶魔之翼：输出与机动；星魂之力：高移速、献祭与灰烬雷暴。|n"
    set description = description + "四翼可用 |cffffcc00search|r、|cffffcc00additem|r 直接获取，也可在神器合成宝库按商店公式合成。|n"
    set description = description + "|cffff8c00五、宝库与工程终端|r|n"
    set description = description + "使用 |cffffcc00宝库部署核心|r 后选择规划师，可建造初级、中级、高级、终极宝库与进阶配方宝库、神器合成宝库。|n"
    set description = description + "在进阶配方宝库或神器合成宝库购买秘石；将秘石和对应材料放入英雄标准六格，点击秘石合成。|n"
    set description = description + "|cffffcc00Alpha 工程终端|r：持有后开放 Delta 与 Alpha 工程能力；|cffffcc00卓越工程终端|r：持有后开放卓越工程能力。|n"
    set description = description + "宝库部署核心、Alpha 工程终端和卓越工程终端都可用 |cffffcc00additem|r 获取。"
    set guide = CreateQuest()
    call QuestSetTitle(guide, "ALAS 修改指南")
    call QuestSetDescription(guide, description)
    call QuestSetIconPath(guide, "ReplaceableTextures\\CommandButtons\\BTNManual2.blp")
    call QuestSetRequired(guide, false)
    call QuestSetDiscovered(guide, true)
    call QuestSetCompleted(guide, false)
    set guideEntry = QuestCreateItem(guide)
    call QuestItemSetDescription(guideEntry, "修改：search / additem / listskill / addskill")
    call QuestItemSetCompleted(guideEntry, false)
    set guideEntry = QuestCreateItem(guide)
    call QuestItemSetDescription(guideEntry, "控制：qt / wgl config")
    call QuestItemSetCompleted(guideEntry, false)
    set guideEntry = QuestCreateItem(guide)
    call QuestItemSetDescription(guideEntry, "装备：三神器 / 四翼")
    call QuestItemSetCompleted(guideEntry, false)
    set guideEntry = QuestCreateItem(guide)
    call QuestItemSetDescription(guideEntry, "建设：宝库 / 工程终端")
    call QuestItemSetCompleted(guideEntry, false)
    set guide = null
    set guideEntry = null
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
