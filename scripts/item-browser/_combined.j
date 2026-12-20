globals
//============================================================================
// ITEM BROWSER - 全局变量
//============================================================================

// 物品 ID 列表（注入时预扫描硬编码）
integer array ib_itemList
// 物品名称列表（注入时预扫描硬编码，避免依赖 GetObjectName）
string array ib_itemName
// 物品名称 GBK 版（游戏聊天输入为 GBK，用于中文匹配）
string array ib_itemNameGbk
// 是否自定义物品（1=自定义, 0=原版）
integer array ib_itemCustom
integer ib_itemCount = 0
boolean ALAS_SHOW_STATIC_MESSAGES = false

// 初始化填充状态（分帧调用 IB_FillN，避免 main 阶段单次执行超操作数上限）
integer ib_fillIdx = 0
integer ib_fillTotal = 0
timer ib_fillTimer = null

// 聊天注册分帧（避免一次注册过多聊天事件而失败）
timer ib_regTimer = null

// 搜索状态（分帧扫描，避免单次执行超操作数上限）
integer ib_searchIdx = 0
integer ib_searchFound = 0
string ib_searchKey = ""
string ib_searchStd = ""
string ib_searchCus = ""
integer ib_searchStdN = 0
integer ib_searchCusN = 0
player ib_searchPlayer = null
timer ib_searchTimer = null
integer ib_searchPage = 1
integer ib_searchPages = 1
integer ib_searchStdPageN = 0
integer ib_searchCusPageN = 0
integer ib_searchPageSize = 15

// 添加状态（分帧扫描，避免单次执行超操作数上限）
integer ib_addIdx = 0
integer ib_addCount = 1
string ib_addName = ""
integer ib_addFoundId = 0
integer ib_addFoundIdx = -1
player ib_addPlayer = null
timer ib_addTimer = null

//---------------------------------------------------------------------------
// 技能系统（给选中英雄添加/移除技能）
//---------------------------------------------------------------------------
// 技能 ID 列表（注入时预扫描硬编码）
integer array ib_skillList
// 技能名称列表（注入时预扫描硬编码，UTF-8）
string array ib_skillName
// 技能是否自定义（1=自定义, 0=标准）
integer array ib_skillCustom
integer ib_skillCount = 0

// 技能填充状态（分帧调用 IB_SkillFillN）
integer ib_skFillIdx = 0
integer ib_skFillTotal = 0
timer ib_skFillTimer = null

// 技能搜索状态（分帧扫描）
integer ib_skSearchIdx = 0
string ib_skSearchKey = ""
string ib_skSearchStd = ""
string ib_skSearchCus = ""
integer ib_skSearchStdN = 0
integer ib_skSearchCusN = 0
player ib_skSearchPlayer = null
timer ib_skSearchTimer = null

// 添加技能状态（分帧扫描）
integer ib_skAddIdx = 0
string ib_skAddName = ""
integer ib_skAddFoundId = 0
integer ib_skAddFoundIdx = -1
integer ib_skAddLevel = 1
player ib_skAddPlayer = null
timer ib_skAddTimer = null

// 移除技能状态（分帧扫描）
integer ib_skRemIdx = 0
string ib_skRemName = ""
integer ib_skRemFoundId = 0
player ib_skRemPlayer = null
timer ib_skRemTimer = null

// 设置技能等级状态（分帧扫描）
integer ib_skSetIdx = 0
string ib_skSetName = ""
integer ib_skSetFoundId = 0
integer ib_skSetFoundIdx = -1
integer ib_skSetLevel = 1
player ib_skSetPlayer = null
timer ib_skSetTimer = null

// 移除技能对话框状态
dialog ib_remDialog = null
integer array ib_remDlgAbil      // 按钮索引 -> 技能 ID
button array ib_remDlgButton     // 按钮句柄（用于比对点击）
button ib_remDlgCancel = null
unit ib_remDlgUnit = null
player ib_remDlgPlayer = null
integer ib_remDlgCount = 0
trigger ib_remDlgTrig = null

// remove/add skill diagnostics
string array ib_diagLines
integer ib_diagCount = 0
integer ib_diagSeq = 0

// 移除全部技能状态（分帧扫描技能列表）
integer ib_skClrIdx = 0
integer ib_skClrCount = 0
player ib_skClrPlayer = null
unit ib_skClrUnit = null
timer ib_skClrTimer = null


//---------------------------------------------------------------------------
// 单位系统（给玩家添加/删除单位）
//---------------------------------------------------------------------------
// 单位 ID 列表（注入时预扫描硬编码）
integer array ib_unitList
// 单位名称列表（注入时预扫描硬编码）
string array ib_unitName
// 单位名称的 GBK 字节版本（用于匹配游戏聊天输入的 GBK 编码）
string array ib_unitNameGbk
// 单位护甲类型（hero/large/medium/small/fort/none/divine）
string array ib_unitArmor
integer ib_unitCount = 0

// 单位填充状态（分帧调用 IB_UnitFillN）
integer ib_unFillIdx = 0
integer ib_unFillTotal = 0
timer ib_unFillTimer = null

// 单位搜索状态（分帧扫描）
integer ib_unSearchIdx = 0
string ib_unSearchKey = ""
string ib_unSearchOut = ""
integer ib_unSearchN = 0
player ib_unSearchPlayer = null
timer ib_unSearchTimer = null

// 添加单位状态（分帧扫描找匹配）
integer ib_unAddIdx = 0
string ib_unAddName = ""
integer ib_unAddFoundId = 0
integer ib_unAddFoundIdx = -1
player ib_unAddPlayer = null
timer ib_unAddTimer = null

// 删除单位状态（分帧扫描找匹配）
integer ib_unRemIdx = 0
string ib_unRemName = ""
integer ib_unRemFoundId = 0
integer ib_unRemFoundIdx = -1
player ib_unRemPlayer = null
timer ib_unRemTimer = null

//---------------------------------------------------------------------------
// 死亡之指（秒杀任意单位，含魔免）
//---------------------------------------------------------------------------
// 秒杀伤害值（用 UNIVERSAL 伤害类型绕过魔免与护甲）
real ib_fingerDamage = 1000000.0
// 死亡之指技能 ID（由 war3map.w3a 定义，技能栏图标）
integer ib_fingerAbility = 'A000'
// 统计
integer ib_fingerCount = 0




endglobals
//============================================================================
// ITEM BROWSER - 装备搜索与添加系统
// 作者: chenlinyuan (war3 mod 项目)
// 功能:
//   输入 "search <关键词>"  搜索名称包含关键词的装备
//   输入 "additem <名称>"   添加装备给当前选中的英雄（背包满则掉地上）
//   输入 "additem <名称> n" 添加 n 个
//   输入 "itembrowser"      显示帮助
//
// 说明:
//   - 物品 ID 列表在注入时预先扫描并硬编码，进游戏立即可用（无需枚举）
//   - 支持中文名称匹配（不区分大小写）
//============================================================================

//---------------------------------------------------------------------------
// [工具] ASCII 转小写（仅处理 A-Z，不动中文等多字节字符）
// 注意：不能用 StringCase，它会把 GBK 中文字节也改写导致乱码
//---------------------------------------------------------------------------
function IB_LowerAscii takes string s returns string
    local integer len = StringLength(s)
    local integer i = 0
    local string result = ""
    local string ch
    loop
        exitwhen i >= len
        set ch = SubString(s, i, i + 1)
        if ch == "A" then
            set ch = "a"
        elseif ch == "B" then
            set ch = "b"
        elseif ch == "C" then
            set ch = "c"
        elseif ch == "D" then
            set ch = "d"
        elseif ch == "E" then
            set ch = "e"
        elseif ch == "F" then
            set ch = "f"
        elseif ch == "G" then
            set ch = "g"
        elseif ch == "H" then
            set ch = "h"
        elseif ch == "I" then
            set ch = "i"
        elseif ch == "J" then
            set ch = "j"
        elseif ch == "K" then
            set ch = "k"
        elseif ch == "L" then
            set ch = "l"
        elseif ch == "M" then
            set ch = "m"
        elseif ch == "N" then
            set ch = "n"
        elseif ch == "O" then
            set ch = "o"
        elseif ch == "P" then
            set ch = "p"
        elseif ch == "Q" then
            set ch = "q"
        elseif ch == "R" then
            set ch = "r"
        elseif ch == "S" then
            set ch = "s"
        elseif ch == "T" then
            set ch = "t"
        elseif ch == "U" then
            set ch = "u"
        elseif ch == "V" then
            set ch = "v"
        elseif ch == "W" then
            set ch = "w"
        elseif ch == "X" then
            set ch = "x"
        elseif ch == "Y" then
            set ch = "y"
        elseif ch == "Z" then
            set ch = "z"
        endif
        set result = result + ch
        set i = i + 1
    endloop
    return result
endfunction

//---------------------------------------------------------------------------
// [工具] 字符串不区分大小写比较（仅 ASCII 转小写，不动中文）
//---------------------------------------------------------------------------
function IB_StrEqCI takes string a, string b returns boolean
    return IB_LowerAscii(a) == IB_LowerAscii(b)
endfunction

//---------------------------------------------------------------------------
// [工具] 发送消息给玩家
//---------------------------------------------------------------------------
function IB_Message takes player p, string msg returns nothing
    call DisplayTimedTextToPlayer(p, 0, 0, 15.0, "|cff00ff00[装备]|r " + msg)
endfunction

//---------------------------------------------------------------------------
// [工具] 发送技能消息给玩家
//---------------------------------------------------------------------------
function IB_SkillMessage takes player p, string msg returns nothing
    call DisplayTimedTextToPlayer(p, 0, 0, 15.0, "|cff00ffff[技能]|r " + msg)
endfunction

//---------------------------------------------------------------------------
// [工具] 布尔转字符串（诊断用）
//---------------------------------------------------------------------------
function IB_BoolStr takes boolean b returns string
    if b then
        return "true"
    endif
    return "false"
endfunction

//---------------------------------------------------------------------------
// [工具] 获取物品显示名：直接返回预扫描名称（已去颜色码）
//---------------------------------------------------------------------------
function IB_ItemName takes integer index returns string
    return ib_itemName[index]
endfunction

//---------------------------------------------------------------------------
// [工具] 单个字节 -> 字符（可打印 ASCII 原样，否则 .）
//---------------------------------------------------------------------------
function IB_Char takes integer c returns string
    if c >= 32 and c <= 126 then
        return SubString(" !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~", c - 32, c - 31)
    endif
    return "."
endfunction

//---------------------------------------------------------------------------
// [工具] 把物品 ID（FourCC 整数）转成 4 字符字符串，用于区分同名物品
//---------------------------------------------------------------------------
function IB_IdStr takes integer id returns string
    local integer b0 = id - (id / 256) * 256
    local integer b1 = (id / 256) - (id / 65536) * 256
    local integer b2 = (id / 65536) - (id / 16777216) * 256
    local integer b3 = id / 16777216
    return IB_Char(b3) + IB_Char(b2) + IB_Char(b1) + IB_Char(b0)
endfunction

//---------------------------------------------------------------------------
// [工具] 判断名称是否包含关键词（逐字节直接比较，不做任何字符串重建）
// 预扫描时名称已去颜色码并转小写；此处只对 keyword 做 ASCII 转小写。
//---------------------------------------------------------------------------
function IB_NameMatch takes string name, string keyword returns boolean
    local string key = IB_LowerAscii(keyword)
    local integer nameLen = StringLength(name)
    local integer keyLen = StringLength(key)
    local integer i = 0
    local integer j
    local boolean matched

    if keyLen == 0 then
        return true
    endif
    if keyLen > nameLen then
        return false
    endif

    loop
        exitwhen i + keyLen > nameLen
        set j = 0
        set matched = true
        loop
            exitwhen j >= keyLen
            if SubString(name, i + j, i + j + 1) != SubString(key, j, j + 1) then
                set matched = false
                set j = keyLen
            endif
            set j = j + 1
        endloop
        if matched then
            return true
        endif
        set i = i + 1
    endloop
    return false
endfunction

//---------------------------------------------------------------------------
// [工具] 获取玩家当前选中的第一个单位
//---------------------------------------------------------------------------
function IB_GetSelectedUnit takes player p returns unit
    local group g = CreateGroup()
    local unit u
    call GroupEnumUnitsSelected(g, p, null)
    set u = FirstOfGroup(g)
    call DestroyGroup(g)
    set g = null
    return u
endfunction

//---------------------------------------------------------------------------
// 搜索装备（分帧扫描：每帧处理 40 项，原版/自定义分开显示）
//---------------------------------------------------------------------------
function IB_SearchStep takes nothing returns nothing
    local integer n = 0
    local string name
    local string nameGbk
    loop
        exitwhen ib_searchIdx >= ib_itemCount or n >= 40
        set nameGbk = ib_itemNameGbk[ib_searchIdx]
        if IB_NameMatch(IB_ItemName(ib_searchIdx), ib_searchKey) or (StringLength(nameGbk) > 0 and IB_NameMatch(nameGbk, ib_searchKey)) then
            set ib_searchFound = ib_searchFound + 1
            set name = IB_ItemName(ib_searchIdx) + "[" + IB_IdStr(ib_itemList[ib_searchIdx]) + "]"
            if ib_itemCustom[ib_searchIdx] == 1 then
                set ib_searchCusN = ib_searchCusN + 1
                if ib_searchCusN <= 15 then
                    set ib_searchCus = ib_searchCus + name + "  "
                endif
            else
                set ib_searchStdN = ib_searchStdN + 1
                if ib_searchStdN <= 15 then
                    set ib_searchStd = ib_searchStd + name + "  "
                endif
            endif
        endif
        set ib_searchIdx = ib_searchIdx + 1
        set n = n + 1
    endloop

    if ib_searchIdx >= ib_itemCount then
        call PauseTimer(ib_searchTimer)
        call DestroyTimer(ib_searchTimer)
        set ib_searchTimer = null
        if ib_searchFound == 0 then
            call IB_Message(ib_searchPlayer, "未找到包含 \"" + ib_searchKey + "\" 的装备")
        else
            call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cff00ff00[装备]|r 共找到 " + I2S(ib_searchFound) + " 件")
            if ib_searchStdN > 0 then
                call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cffaaaaaa原版(" + I2S(ib_searchStdN) + "):|r " + ib_searchStd)
            endif
            if ib_searchCusN > 0 then
                call DisplayTextToPlayer(ib_searchPlayer, 0, 0, "|cff00ff00自定义(" + I2S(ib_searchCusN) + "):|r " + ib_searchCus)
            endif
        endif
        set ib_searchPlayer = null
    endif
endfunction

function IB_Search takes player p, string keyword returns nothing
    if StringLength(keyword) == 0 then
        call IB_Message(p, "请输入关键词，如: search 剑")
        return
    endif
    call IB_Message(p, "搜索 \"" + keyword + "\" ...")
    set ib_searchIdx = 0
    set ib_searchFound = 0
    set ib_searchKey = keyword
    set ib_searchStd = ""
    set ib_searchCus = ""
    set ib_searchStdN = 0
    set ib_searchCusN = 0
    set ib_searchPlayer = p
    if ib_searchTimer != null then
        call PauseTimer(ib_searchTimer)
        call DestroyTimer(ib_searchTimer)
    endif
    set ib_searchTimer = CreateTimer()
    call TimerStart(ib_searchTimer, 0.01, true, function IB_SearchStep)
endfunction

//---------------------------------------------------------------------------
// 添加装备（分帧扫描：先精确/ID匹配，再包含匹配；避免超操作数上限）
//---------------------------------------------------------------------------
function IB_AddGive takes player p, integer itemId, integer count returns nothing
    local unit u = IB_GetSelectedUnit(p)
    local item it
    local real x
    local real y
    local integer added = 0
    local integer created = 0
    if u == null then
        call IB_Message(p, "请先选中一个英雄/单位")
        return
    endif
    set x = GetUnitX(u)
    set y = GetUnitY(u)
    loop
        exitwhen created >= count
        set it = CreateItem(itemId, x, y)
        if it != null then
            if not UnitAddItem(u, it) then
                call SetItemPosition(it, x, y)
            endif
            set added = added + 1
        endif
        set created = created + 1
        set it = null
    endloop
    call IB_Message(p, "已添加 " + I2S(added) + " 个 \"" + IB_ItemName(ib_addFoundIdx) + "\"")
    set u = null
endfunction

function IB_AddStep takes nothing returns nothing
    local integer n = 0
    local string name
    local string nameGbk
    loop
        exitwhen ib_addIdx >= ib_itemCount or n >= 40
        set name = IB_ItemName(ib_addIdx)
        set nameGbk = ib_itemNameGbk[ib_addIdx]
        // 精确匹配 或 ID 匹配（ID 需不区分大小写，因为 ib_addName 已被转小写）
        if name == ib_addName or IB_StrEqCI(IB_IdStr(ib_itemList[ib_addIdx]), ib_addName) then
            set ib_addFoundId = ib_itemList[ib_addIdx]
            set ib_addFoundIdx = ib_addIdx
            set ib_addIdx = ib_itemCount
        elseif ib_addFoundId == 0 then
            // 记录第一个包含匹配（继续扫描以优先找精确匹配）
            // 同时匹配 UTF-8 名和 GBK 名（游戏聊天输入为 GBK）
            if IB_NameMatch(name, ib_addName) or (StringLength(nameGbk) > 0 and IB_NameMatch(nameGbk, ib_addName)) then
                set ib_addFoundId = ib_itemList[ib_addIdx]
                set ib_addFoundIdx = ib_addIdx
            endif
        endif
        set ib_addIdx = ib_addIdx + 1
        set n = n + 1
    endloop

    if ib_addIdx >= ib_itemCount then
        call PauseTimer(ib_addTimer)
        call DestroyTimer(ib_addTimer)
        set ib_addTimer = null
        if ib_addFoundId == 0 then
            call IB_Message(ib_addPlayer, "未找到装备 \"" + ib_addName + "\"")
        else
            call IB_AddGive(ib_addPlayer, ib_addFoundId, ib_addCount)
        endif
        set ib_addPlayer = null
    endif
endfunction

function IB_AddItem takes player p, string itemName, integer count returns nothing
    if count < 1 then
        set count = 1
    endif
    set ib_addIdx = 0
    set ib_addCount = count
    set ib_addName = IB_LowerAscii(itemName)
    set ib_addFoundId = 0
    set ib_addFoundIdx = -1
    set ib_addPlayer = p
    if ib_addTimer != null then
        call PauseTimer(ib_addTimer)
        call DestroyTimer(ib_addTimer)
    endif
    set ib_addTimer = CreateTimer()
    call TimerStart(ib_addTimer, 0.01, true, function IB_AddStep)
endfunction

//---------------------------------------------------------------------------
// 解析 additem 参数："名称" 或 "名称 数量"
//---------------------------------------------------------------------------
function IB_ParseAddItem takes player p, string arg returns nothing
    local integer len = StringLength(arg)
    local integer i = len
    local integer lastSpace = -1
    local string itemName
    local string numStr
    local integer count = 1
    local boolean isNum
    local string ch

    loop
        exitwhen i <= 0
        if SubString(arg, i - 1, i) == " " then
            set lastSpace = i - 1
            set i = 0
        endif
        set i = i - 1
    endloop

    if lastSpace > 0 then
        set numStr = SubString(arg, lastSpace + 1, len)
        set isNum = StringLength(numStr) > 0
        set i = 0
        loop
            exitwhen i >= StringLength(numStr)
            set ch = SubString(numStr, i, i + 1)
            if ch == "0" or ch == "1" or ch == "2" or ch == "3" or ch == "4" or ch == "5" or ch == "6" or ch == "7" or ch == "8" or ch == "9" then
                // 数字
            else
                set isNum = false
                set i = StringLength(numStr)
            endif
            set i = i + 1
        endloop
        if isNum then
            set itemName = SubString(arg, 0, lastSpace)
            set count = S2I(numStr)
        else
            set itemName = arg
        endif
    else
        set itemName = arg
    endif

    call IB_AddItem(p, itemName, count)
endfunction

//---------------------------------------------------------------------------
// 诊断：统计匹配数（限制扫描数量，测试是否触发操作数上限）
//---------------------------------------------------------------------------
function IB_CountMatch takes player p, string keyword returns nothing
    local integer i = 0
    local integer found = 0
    local integer limit = 50
    local string out = ""
    loop
        exitwhen i >= ib_itemCount or i >= limit
        if IB_NameMatch(IB_ItemName(i), keyword) then
            set found = found + 1
            if found <= 5 then
                set out = out + I2S(i) + ":" + IB_ItemName(i) + "  "
            endif
        endif
        set i = i + 1
    endloop
    call DisplayTextToPlayer(p, 0, 0, "|cff00ff00[诊断]|r 扫描前" + I2S(limit) + "项 匹配数=" + I2S(found) + " 前5: " + out)
endfunction

//---------------------------------------------------------------------------
// 技能系统: 给选中英雄添加/移除技能
//---------------------------------------------------------------------------
function IB_SkillName takes integer idx returns string
    return ib_skillName[idx]
endfunction

// 实际添加技能到选中单位
function IB_DiagClear takes nothing returns nothing
    set ib_diagCount = 0
    set ib_diagSeq = 0
endfunction

function IB_DiagLog takes string line returns nothing
    if ib_diagCount >= 128 then
        return
    endif
    set ib_diagSeq = ib_diagSeq + 1
    set ib_diagLines[ib_diagCount] = "[REMOVE " + I2S(ib_diagSeq) + "] " + line
    set ib_diagCount = ib_diagCount + 1
endfunction

function IB_DiagFlush takes nothing returns nothing
    local integer i = 0
    if ib_diagCount <= 0 then
        return
    endif
    call PreloadGenClear()
    call PreloadGenStart()
    loop
        exitwhen i >= ib_diagCount
        call Preload(ib_diagLines[i])
        set i = i + 1
    endloop
    call PreloadGenEnd("ALAS-RemoveSkillLog.txt")
    set ib_diagCount = 0
endfunction
function IB_SkillGive takes player p, integer abilId, integer level returns nothing
    local unit u = IB_GetSelectedUnit(p)
    local ability a
    local integer buttonX
    local integer buttonY
    local string iconArt
    if u == null then
        call IB_SkillMessage(p, "请先选中一个英雄/单位")
        return
    endif
    call IB_DiagLog("[ALAS-ADD] begin unit=" + GetUnitName(u) + " type=" + IB_IdStr(GetUnitTypeId(u)) + " id=" + IB_IdStr(abilId) + " before=" + I2S(GetUnitAbilityLevel(u, abilId)) + " level=" + I2S(level))
    call UnitAddAbility(u, abilId)
    call UnitMakeAbilityPermanent(u, true, abilId)
    if level > 1 then
        call SetUnitAbilityLevel(u, abilId, level)
    endif
    set a = BlzGetUnitAbility(u, abilId)
    if a == null then
        call IB_DiagLog("[ALAS-ADD] result id=" + IB_IdStr(abilId) + " level=" + I2S(GetUnitAbilityLevel(u, abilId)) + " handle=null")
    else
        set buttonX = BlzGetAbilityIntegerField(a, ConvertAbilityIntegerField('abpx'))
        set buttonY = BlzGetAbilityIntegerField(a, ConvertAbilityIntegerField('abpy'))
        set iconArt = BlzGetAbilityIcon(abilId)
        call IB_DiagLog("[ALAS-ADD] result id=" + IB_IdStr(abilId) + " level=" + I2S(GetUnitAbilityLevel(u, abilId)) + " item=" + IB_BoolStr(BlzGetAbilityBooleanField(a, ConvertAbilityBooleanField('aite'))) + " x=" + I2S(buttonX) + " y=" + I2S(buttonY) + " art=" + I2S(StringLength(iconArt)))
        set iconArt = ""
    endif
    set a = null
    call IB_DiagFlush()
    call IB_SkillMessage(p, "已添加技能 \"" + IB_SkillName(ib_skAddFoundIdx) + "\" [" + IB_IdStr(abilId) + "] 等级" + I2S(level) + " 到 " + GetUnitName(u))
    set u = null
endfunction

// 设置选中单位已有技能的等级
function IB_SkillSetLevel takes player p, integer abilId, integer level returns nothing
    local unit u = IB_GetSelectedUnit(p)
    local integer cur
    if u == null then
        call IB_SkillMessage(p, "请先选中一个英雄/单位")
        return
    endif
    set cur = GetUnitAbilityLevel(u, abilId)
    if cur == 0 then
        // 没有该技能 -> 直接添加
        call UnitAddAbility(u, abilId)
        call UnitMakeAbilityPermanent(u, true, abilId)
    endif
    call SetUnitAbilityLevel(u, abilId, level)
    call IB_SkillMessage(p, "已设置技能 \"" + IB_SkillName(ib_skSetFoundIdx) + "\" [" + IB_IdStr(abilId) + "] 为 " + I2S(level) + " 级 (原" + I2S(cur) + "级)")
    set u = null
endfunction

// 设置技能等级: 分帧扫描找匹配
function IB_SkillSetStep takes nothing returns nothing
    local integer n = 0
    local string name
    loop
        exitwhen ib_skSetIdx >= ib_skillCount or n >= 40
        set name = IB_SkillName(ib_skSetIdx)
        if name == ib_skSetName or IB_StrEqCI(IB_IdStr(ib_skillList[ib_skSetIdx]), ib_skSetName) then
            set ib_skSetFoundId = ib_skillList[ib_skSetIdx]
            set ib_skSetFoundIdx = ib_skSetIdx
            set ib_skSetIdx = ib_skillCount
        elseif ib_skSetFoundId == 0 then
            if IB_NameMatch(name, ib_skSetName) then
                set ib_skSetFoundId = ib_skillList[ib_skSetIdx]
                set ib_skSetFoundIdx = ib_skSetIdx
            endif
        endif
        set ib_skSetIdx = ib_skSetIdx + 1
        set n = n + 1
    endloop
    if ib_skSetIdx >= ib_skillCount then
        call PauseTimer(ib_skSetTimer)
        call DestroyTimer(ib_skSetTimer)
        set ib_skSetTimer = null
        if ib_skSetFoundId == 0 then
            call IB_SkillMessage(ib_skSetPlayer, "未找到技能 \"" + ib_skSetName + "\"")
        else
            call IB_SkillSetLevel(ib_skSetPlayer, ib_skSetFoundId, ib_skSetLevel)
        endif
        set ib_skSetPlayer = null
    endif
endfunction

function IB_SetSkill takes player p, string skillName, integer level returns nothing
    if level < 1 then
        set level = 1
    endif
    set ib_skSetIdx = 0
    set ib_skSetName = IB_LowerAscii(skillName)
    set ib_skSetFoundId = 0
    set ib_skSetFoundIdx = -1
    set ib_skSetLevel = level
    set ib_skSetPlayer = p
    if ib_skSetTimer != null then
        call PauseTimer(ib_skSetTimer)
        call DestroyTimer(ib_skSetTimer)
    endif
    set ib_skSetTimer = CreateTimer()
    call TimerStart(ib_skSetTimer, 0.01, true, function IB_SkillSetStep)
endfunction

// 解析 setskill 参数: "名称 等级"
function IB_ParseSetSkill takes player p, string arg returns nothing
    local integer len = StringLength(arg)
    local integer i = len
    local integer lastSpace = -1
    local string skillName
    local string numStr
    local integer level = 1
    local boolean isNum
    local string ch

    loop
        exitwhen i <= 0
        if SubString(arg, i - 1, i) == " " then
            set lastSpace = i - 1
            set i = 0
        endif
        set i = i - 1
    endloop

    if lastSpace <= 0 then
        call IB_SkillMessage(p, "用法: setskill <技能名> <等级>")
        return
    endif
    set skillName = SubString(arg, 0, lastSpace)
    set numStr = SubString(arg, lastSpace + 1, len)
    set isNum = StringLength(numStr) > 0
    set i = 0
    loop
        exitwhen i >= StringLength(numStr)
        set ch = SubString(numStr, i, i + 1)
        if ch == "0" or ch == "1" or ch == "2" or ch == "3" or ch == "4" or ch == "5" or ch == "6" or ch == "7" or ch == "8" or ch == "9" then
        else
            set isNum = false
            set i = StringLength(numStr)
        endif
        set i = i + 1
    endloop
    if not isNum then
        call IB_SkillMessage(p, "等级必须是数字，用法: setskill <技能名> <等级>")
        return
    endif
    set level = S2I(numStr)
    call IB_SetSkill(p, skillName, level)
endfunction
// 添加技能: 分帧扫描找匹配
function IB_SkillAddStep takes nothing returns nothing
    local integer n = 0
    local string name
    loop
        exitwhen ib_skAddIdx >= ib_skillCount or n >= 40
        set name = IB_SkillName(ib_skAddIdx)
        if name == ib_skAddName or IB_StrEqCI(IB_IdStr(ib_skillList[ib_skAddIdx]), ib_skAddName) then
            set ib_skAddFoundId = ib_skillList[ib_skAddIdx]
            set ib_skAddFoundIdx = ib_skAddIdx
            set ib_skAddIdx = ib_skillCount
        elseif ib_skAddFoundId == 0 then
            if IB_NameMatch(name, ib_skAddName) then
                set ib_skAddFoundId = ib_skillList[ib_skAddIdx]
                set ib_skAddFoundIdx = ib_skAddIdx
            endif
        endif
        set ib_skAddIdx = ib_skAddIdx + 1
        set n = n + 1
    endloop
    if ib_skAddIdx >= ib_skillCount then
        call PauseTimer(ib_skAddTimer)
        call DestroyTimer(ib_skAddTimer)
        set ib_skAddTimer = null
        if ib_skAddFoundId == 0 then
            call IB_SkillMessage(ib_skAddPlayer, "未找到技能 \"" + ib_skAddName + "\"")
        else
            call IB_SkillGive(ib_skAddPlayer, ib_skAddFoundId, ib_skAddLevel)
        endif
        set ib_skAddPlayer = null
    endif
endfunction

// 添加技能入口
function IB_AddSkill takes player p, string skillName, integer level returns nothing
    if level < 1 then
        set level = 1
    endif
    set ib_skAddIdx = 0
    set ib_skAddName = IB_LowerAscii(skillName)
    set ib_skAddFoundId = 0
    set ib_skAddFoundIdx = -1
    set ib_skAddLevel = level
    set ib_skAddPlayer = p
    if ib_skAddTimer != null then
        call PauseTimer(ib_skAddTimer)
        call DestroyTimer(ib_skAddTimer)
    endif
    set ib_skAddTimer = CreateTimer()
    call TimerStart(ib_skAddTimer, 0.01, true, function IB_SkillAddStep)
endfunction

function IB_SkillRemove takes player p, integer abilId returns nothing
    local unit u = IB_GetSelectedUnit(p)
    if u == null then
        call IB_SkillMessage(p, "请先选中一个英雄/单位")
        return
    endif
    call UnitRemoveAbility(u, abilId)
    call IB_SkillMessage(p, "已移除技能 [" + IB_IdStr(abilId) + "]")
    set u = null
endfunction

// 判断技能是否"受保护"（不展示、不移除）
// 受保护: 物品技能(AI*)、英雄(AH*)、物品栏(AInv)、攻击(Aatk/Aat1-3)、移动(Amov)、
//         蝗虫(Aloc)、防御(Adef)、采集(Ahrl) 等核心/被动基础技能。
function IB_IsItemAbility takes integer abilId returns boolean
    if abilId == 'AI2m' or abilId == 'AIa1' or abilId == 'AIa3' or abilId == 'AIa4' or abilId == 'AIa6' or abilId == 'AIaa' or abilId == 'AIad' or abilId == 'AIae' then
        return true
    elseif abilId == 'AIam' or abilId == 'AIan' or abilId == 'AIar' or abilId == 'AIat' or abilId == 'AIau' or abilId == 'AIav' or abilId == 'AIaz' or abilId == 'AIba' then
        return true
    elseif abilId == 'AIbb' or abilId == 'AIbf' or abilId == 'AIbg' or abilId == 'AIbh' or abilId == 'AIbk' or abilId == 'AIbl' or abilId == 'AIbm' or abilId == 'AIbr' then
        return true
    elseif abilId == 'AIbs' or abilId == 'AIbt' or abilId == 'AIbx' or abilId == 'AIcb' or abilId == 'AIcd' or abilId == 'AIcf' or abilId == 'AIcl' or abilId == 'AIcm' then
        return true
    elseif abilId == 'AIco' or abilId == 'AIcs' or abilId == 'AIct' or abilId == 'AIcy' or abilId == 'AId0' or abilId == 'AId1' or abilId == 'AId2' or abilId == 'AId3' then
        return true
    elseif abilId == 'AId4' or abilId == 'AId5' or abilId == 'AId7' or abilId == 'AId8' or abilId == 'AIda' or abilId == 'AIdb' or abilId == 'AIdc' or abilId == 'AIdd' then
        return true
    elseif abilId == 'AIdf' or abilId == 'AIdi' or abilId == 'AIdm' or abilId == 'AIdn' or abilId == 'AIdp' or abilId == 'AIds' or abilId == 'AIdv' or abilId == 'AIe2' then
        return true
    elseif abilId == 'AIem' or abilId == 'AIev' or abilId == 'AIfa' or abilId == 'AIfb' or abilId == 'AIfd' or abilId == 'AIfe' or abilId == 'AIff' or abilId == 'AIfg' then
        return true
    elseif abilId == 'AIfh' or abilId == 'AIfl' or abilId == 'AIfm' or abilId == 'AIfn' or abilId == 'AIfo' or abilId == 'AIfr' or abilId == 'AIfs' or abilId == 'AIft' then
        return true
    elseif abilId == 'AIfu' or abilId == 'AIfw' or abilId == 'AIfx' or abilId == 'AIfz' or abilId == 'AIgd' or abilId == 'AIgf' or abilId == 'AIgm' or abilId == 'AIgo' then
        return true
    elseif abilId == 'AIgu' or abilId == 'AIgx' or abilId == 'AIh1' or abilId == 'AIh2' or abilId == 'AIh3' or abilId == 'AIha' or abilId == 'AIhb' or abilId == 'AIhl' then
        return true
    elseif abilId == 'AIhw' or abilId == 'AIhx' or abilId == 'AIi1' or abilId == 'AIi3' or abilId == 'AIi4' or abilId == 'AIi6' or abilId == 'AIil' or abilId == 'AIim' then
        return true
    elseif abilId == 'AIin' or abilId == 'AIir' or abilId == 'AIl1' or abilId == 'AIl2' or abilId == 'AIlb' or abilId == 'AIlf' or abilId == 'AIll' or abilId == 'AIlm' then
        return true
    elseif abilId == 'AIlp' or abilId == 'AIls' or abilId == 'AIlu' or abilId == 'AIlx' or abilId == 'AIlz' or abilId == 'AIm1' or abilId == 'AIm2' or abilId == 'AImb' then
        return true
    elseif abilId == 'AImh' or abilId == 'AImo' or abilId == 'AImr' or abilId == 'AIms' or abilId == 'AImt' or abilId == 'AImv' or abilId == 'AImx' or abilId == 'AImz' then
        return true
    elseif abilId == 'AInd' or abilId == 'AInm' or abilId == 'AIob' or abilId == 'AIos' or abilId == 'AIp1' or abilId == 'AIp2' or abilId == 'AIp3' or abilId == 'AIp4' then
        return true
    elseif abilId == 'AIp5' or abilId == 'AIp6' or abilId == 'AIpb' or abilId == 'AIpg' or abilId == 'AIpl' or abilId == 'AIpm' or abilId == 'AIpr' or abilId == 'AIps' then
        return true
    elseif abilId == 'AIpv' or abilId == 'AIpx' or abilId == 'AIpz' or abilId == 'AIra' or abilId == 'AIrb' or abilId == 'AIrc' or abilId == 'AIrd' or abilId == 'AIre' then
        return true
    elseif abilId == 'AIri' or abilId == 'AIrl' or abilId == 'AIrm' or abilId == 'AIrn' or abilId == 'AIrr' or abilId == 'AIrs' or abilId == 'AIrt' or abilId == 'AIrv' then
        return true
    elseif abilId == 'AIrx' or abilId == 'AIs1' or abilId == 'AIs2' or abilId == 'AIs3' or abilId == 'AIs4' or abilId == 'AIs6' or abilId == 'AIsa' or abilId == 'AIsb' then
        return true
    elseif abilId == 'AIse' or abilId == 'AIsh' or abilId == 'AIsi' or abilId == 'AIsl' or abilId == 'AIsm' or abilId == 'AIso' or abilId == 'AIsp' or abilId == 'AIsr' then
        return true
    elseif abilId == 'AIsw' or abilId == 'AIsx' or abilId == 'AIsz' or abilId == 'AIt6' or abilId == 'AIt9' or abilId == 'AIta' or abilId == 'AItb' or abilId == 'AItc' then
        return true
    elseif abilId == 'AItf' or abilId == 'AItg' or abilId == 'AIth' or abilId == 'AIti' or abilId == 'AItj' or abilId == 'AItk' or abilId == 'AItl' or abilId == 'AItm' then
        return true
    elseif abilId == 'AItn' or abilId == 'AItp' or abilId == 'AItx' or abilId == 'AIuf' or abilId == 'AIuv' or abilId == 'AIuw' or abilId == 'AIv1' or abilId == 'AIv2' then
        return true
    elseif abilId == 'AIva' or abilId == 'AIvl' or abilId == 'AIvu' or abilId == 'AIwb' or abilId == 'AIwm' or abilId == 'AIx1' or abilId == 'AIx2' or abilId == 'AIx3' then
        return true
    elseif abilId == 'AIx4' or abilId == 'AIx5' or abilId == 'AIxk' or abilId == 'AIxm' or abilId == 'AIxs' or abilId == 'AIzb' or abilId == 'ANbs' or abilId == 'ANpr' then
        return true
    elseif abilId == 'ANsa' or abilId == 'ANse' or abilId == 'ANss' or abilId == 'APdi' or abilId == 'APh1' or abilId == 'APh2' or abilId == 'APh3' or abilId == 'APmg' then
        return true
    elseif abilId == 'APmr' or abilId == 'APra' or abilId == 'APrl' or abilId == 'APrr' or abilId == 'APsa' or abilId == 'APwt' or abilId == 'AUds' or abilId == 'Ablp' then
        return true
    elseif abilId == 'Amec' or abilId == 'Apo2' or abilId == 'Arel' or abilId == 'Aret' or abilId == 'Arll' or abilId == 'Ashs' or abilId == 'Asou' or abilId == 'Aspb' then
        return true
    elseif abilId == 'Aspp' or abilId == 'Aste' or abilId == 'YDb0' or abilId == 'YDb1' or abilId == 'YDb2' or abilId == 'YDb3' or abilId == 'YDb4' or abilId == 'YDb5' then
        return true
    elseif abilId == 'YDb6' or abilId == 'YDb7' or abilId == 'YDb8' or abilId == 'YDb9' or abilId == 'YDba' or abilId == 'YDbb' or abilId == 'YDbc' or abilId == 'YDbd' then
        return true
    elseif abilId == 'YDbe' or abilId == 'YDbf' or abilId == 'YDbg' or abilId == 'YDbh' or abilId == 'YDbi' or abilId == 'YDbj' or abilId == 'YDbk' or abilId == 'YDbl' then
        return true
    elseif abilId == 'YDbm' or abilId == 'YDbn' or abilId == 'YDc0' or abilId == 'YDc1' or abilId == 'YDc2' or abilId == 'YDc3' or abilId == 'YDc4' or abilId == 'YDc5' then
        return true
    elseif abilId == 'YDc6' or abilId == 'YDc7' or abilId == 'YDc8' or abilId == 'YDc9' or abilId == 'YDca' or abilId == 'YDcb' or abilId == 'YDcc' or abilId == 'YDl0' then
        return true
    elseif abilId == 'YDl1' or abilId == 'YDl2' or abilId == 'YDl3' or abilId == 'YDl4' or abilId == 'YDl5' or abilId == 'YDl6' or abilId == 'YDl7' or abilId == 'YDl8' then
        return true
    elseif abilId == 'YDl9' or abilId == 'YDla' or abilId == 'YDlb' or abilId == 'YDlc' or abilId == 'YDld' or abilId == 'YDle' or abilId == 'YDlf' or abilId == 'YDm0' then
        return true
    elseif abilId == 'YDm1' or abilId == 'YDm2' or abilId == 'YDm3' or abilId == 'YDm4' or abilId == 'YDm5' or abilId == 'YDm6' or abilId == 'YDm7' or abilId == 'YDm8' then
        return true
    elseif abilId == 'YDm9' or abilId == 'YDma' or abilId == 'YDmb' or abilId == 'YDmc' or abilId == 'YDmd' or abilId == 'YDme' or abilId == 'YDmf' or abilId == 'Aclq' then
        return true
    endif
    return false
endfunction

function IB_SkillCanRemoveInteractive takes integer abilId returns boolean
    local string id = IB_IdStr(abilId)
    // Interactive removal only targets displayed, non-item abilities.
    if IB_IsItemAbility(abilId) then
        return false
    endif
    if SubString(id, 0, 1) == "B" or SubString(id, 0, 1) == "T" then
        return false
    endif
    if abilId == 'AInv' or abilId == 'AHer' or abilId == 'Aloc' then
        return false
    endif
    if abilId == 'Adef' or abilId == 'Ahrl' or abilId == 'Amov' or abilId == 'Aatk' then
        return false
    endif
    if abilId == 'Aat1' or abilId == 'Aat2' or abilId == 'Aat3' then
        return false
    endif
    return true
endfunction

function IB_SkillIsProtected takes integer abilId returns boolean
    local string id = IB_IdStr(abilId)
    if not IB_SkillCanRemoveInteractive(abilId) then
        return true
    endif
    if IB_IsItemAbility(abilId) then
        return true
    endif
    // removeallskill keeps the conservative hero-skill protection.
    if SubString(id, 0, 2) == "AH" then
        return true
    endif
    return false
endfunction

// 移除技能: 分帧扫描
function IB_SkillRemStep takes nothing returns nothing
    local integer n = 0
    local string name
    loop
        exitwhen ib_skRemIdx >= ib_skillCount or n >= 40
        set name = IB_SkillName(ib_skRemIdx)
        if name == ib_skRemName or IB_StrEqCI(IB_IdStr(ib_skillList[ib_skRemIdx]), ib_skRemName) then
            // 受保护技能不可移除
            if IB_SkillCanRemoveInteractive(ib_skillList[ib_skRemIdx]) then
                set ib_skRemFoundId = ib_skillList[ib_skRemIdx]
            endif
            set ib_skRemIdx = ib_skillCount
        elseif ib_skRemFoundId == 0 then
            if IB_NameMatch(name, ib_skRemName) and IB_SkillCanRemoveInteractive(ib_skillList[ib_skRemIdx]) then
                set ib_skRemFoundId = ib_skillList[ib_skRemIdx]
            endif
        endif
        set ib_skRemIdx = ib_skRemIdx + 1
        set n = n + 1
    endloop
    if ib_skRemIdx >= ib_skillCount then
        call PauseTimer(ib_skRemTimer)
        call DestroyTimer(ib_skRemTimer)
        set ib_skRemTimer = null
        if ib_skRemFoundId == 0 then
            call IB_SkillMessage(ib_skRemPlayer, "未找到技能 \"" + ib_skRemName + "\"")
        else
            call IB_SkillRemove(ib_skRemPlayer, ib_skRemFoundId)
        endif
        set ib_skRemPlayer = null
    endif
endfunction

function IB_RemoveSkill takes player p, string skillName returns nothing
    set ib_skRemIdx = 0
    set ib_skRemName = IB_LowerAscii(skillName)
    set ib_skRemFoundId = 0
    set ib_skRemPlayer = p
    if ib_skRemTimer != null then
        call PauseTimer(ib_skRemTimer)
        call DestroyTimer(ib_skRemTimer)
    endif
    set ib_skRemTimer = CreateTimer()
    call TimerStart(ib_skRemTimer, 0.01, true, function IB_SkillRemStep)
endfunction

// 搜索技能: 分帧扫描
function IB_SkillSearchStep takes nothing returns nothing
    local integer n = 0
    local string name
    loop
        exitwhen ib_skSearchIdx >= ib_skillCount or n >= 40
        if IB_NameMatch(IB_SkillName(ib_skSearchIdx), ib_skSearchKey) then
            if ib_skillCustom[ib_skSearchIdx] == 1 then
                set ib_skSearchCusN = ib_skSearchCusN + 1
                if ib_skSearchCusN <= 30 then
                    set name = IB_SkillName(ib_skSearchIdx) + "[" + IB_IdStr(ib_skillList[ib_skSearchIdx]) + "]"
                    set ib_skSearchCus = ib_skSearchCus + name + "  "
                endif
            else
                set ib_skSearchStdN = ib_skSearchStdN + 1
                if ib_skSearchStdN <= 30 then
                    set name = IB_SkillName(ib_skSearchIdx) + "[" + IB_IdStr(ib_skillList[ib_skSearchIdx]) + "]"
                    set ib_skSearchStd = ib_skSearchStd + name + "  "
                endif
            endif
        endif
        set ib_skSearchIdx = ib_skSearchIdx + 1
        set n = n + 1
    endloop
    if ib_skSearchIdx >= ib_skillCount then
        call PauseTimer(ib_skSearchTimer)
        call DestroyTimer(ib_skSearchTimer)
        set ib_skSearchTimer = null
        call IB_SkillMessage(ib_skSearchPlayer, "搜索 \"" + ib_skSearchKey + "\" 共 " + I2S(ib_skSearchStdN + ib_skSearchCusN) + " 个")
        if ib_skSearchStdN > 0 then
            call IB_SkillMessage(ib_skSearchPlayer, "标准(" + I2S(ib_skSearchStdN) + "): " + ib_skSearchStd)
        endif
        if ib_skSearchCusN > 0 then
            call IB_SkillMessage(ib_skSearchPlayer, "自定义(" + I2S(ib_skSearchCusN) + "): " + ib_skSearchCus)
        endif
        if ib_skSearchStdN > 30 or ib_skSearchCusN > 30 then
            call IB_SkillMessage(ib_skSearchPlayer, "(结果过多，每类最多显示30个，请用更精确的关键词)")
        endif
        set ib_skSearchPlayer = null
    endif
endfunction

function IB_SkillSearch takes player p, string keyword returns nothing
    if StringLength(keyword) == 0 then
        call IB_SkillMessage(p, "请输入关键词，如: listskill 致命")
        return
    endif
    set ib_skSearchIdx = 0
    set ib_skSearchKey = IB_LowerAscii(keyword)
    set ib_skSearchStd = ""
    set ib_skSearchCus = ""
    set ib_skSearchStdN = 0
    set ib_skSearchCusN = 0
    set ib_skSearchPlayer = p
    if ib_skSearchTimer != null then
        call PauseTimer(ib_skSearchTimer)
        call DestroyTimer(ib_skSearchTimer)
    endif
    set ib_skSearchTimer = CreateTimer()
    call TimerStart(ib_skSearchTimer, 0.01, true, function IB_SkillSearchStep)
endfunction

// 解析 addskill 参数: "名称" 或 "名称 等级"
function IB_ParseAddSkill takes player p, string arg returns nothing
    local integer len = StringLength(arg)
    local integer i = len
    local integer lastSpace = -1
    local string skillName
    local string numStr
    local integer level = 1
    local boolean isNum
    local string ch

    loop
        exitwhen i <= 0
        if SubString(arg, i - 1, i) == " " then
            set lastSpace = i - 1
            set i = 0
        endif
        set i = i - 1
    endloop

    if lastSpace > 0 then
        set numStr = SubString(arg, lastSpace + 1, len)
        set isNum = StringLength(numStr) > 0
        set i = 0
        loop
            exitwhen i >= StringLength(numStr)
            set ch = SubString(numStr, i, i + 1)
            if ch == "0" or ch == "1" or ch == "2" or ch == "3" or ch == "4" or ch == "5" or ch == "6" or ch == "7" or ch == "8" or ch == "9" then
            else
                set isNum = false
                set i = StringLength(numStr)
            endif
            set i = i + 1
        endloop
        if isNum then
            set skillName = SubString(arg, 0, lastSpace)
            set level = S2I(numStr)
        else
            set skillName = arg
        endif
    else
        set skillName = arg
    endif
    call IB_AddSkill(p, skillName, level)
endfunction

//---------------------------------------------------------------------------
// 移除技能对话框: 列出选中单位拥有的技能, 点击按钮移除
//---------------------------------------------------------------------------
function IB_CloseRemoveSkillDialog takes nothing returns nothing
    if ib_remDialog != null then
        call DialogDestroy(ib_remDialog)
    endif
    set ib_remDialog = null
    set ib_remDlgUnit = null
    set ib_remDlgPlayer = null
    set ib_remDlgCancel = null
    set ib_remDlgCount = 0
endfunction

function IB_CommandButtonSlotVisible takes integer slot returns boolean
    local framehandle frame
    local framehandle child
    local integer i = 0
    local integer childCount
    if slot < 0 or slot > 11 then
        return false
    endif
    set frame = BlzGetOriginFrame(ORIGIN_FRAME_COMMAND_BUTTON, slot)
    if frame == null then
        call IB_DiagLog("[ALAS-REMOVE] frame slot=" + I2S(slot) + " missing")
        return true
    endif
    set childCount = BlzFrameGetChildrenCount(frame)
    call IB_DiagLog("[ALAS-REMOVE] frame slot=" + I2S(slot) + " visible=" + IB_BoolStr(BlzFrameIsVisible(frame)) + " alpha=" + I2S(BlzFrameGetAlpha(frame)) + " name=" + BlzFrameGetName(frame) + " text=" + BlzFrameGetText(frame) + " children=" + I2S(childCount))
    loop
        exitwhen i >= childCount or i >= 12
        set child = BlzFrameGetChild(frame, i)
        if child != null then
            call IB_DiagLog("[ALAS-REMOVE] child slot=" + I2S(slot) + " index=" + I2S(i) + " visible=" + IB_BoolStr(BlzFrameIsVisible(child)) + " alpha=" + I2S(BlzFrameGetAlpha(child)) + " name=" + BlzFrameGetName(child) + " text=" + BlzFrameGetText(child))
        endif
        set i = i + 1
    endloop
    set child = null
    set frame = null
    return BlzFrameIsVisible(BlzGetOriginFrame(ORIGIN_FRAME_COMMAND_BUTTON, slot))
endfunction
function IB_SkillHasCommandButton takes unit u, integer aid returns boolean
    local ability a = BlzGetUnitAbility(u, aid)
    local integer x
    local integer y
    local integer slot
    local string iconArt
    if a == null then
        call IB_DiagLog("[ALAS-REMOVE] button id=" + IB_IdStr(aid) + " handle=null fallback=pass")
        // 1.27 compatibility fallback: no runtime ability handle.
        return true
    endif
    set x = BlzGetAbilityIntegerField(a, ConvertAbilityIntegerField('abpx'))
    set y = BlzGetAbilityIntegerField(a, ConvertAbilityIntegerField('abpy'))
    set iconArt = BlzGetAbilityIcon(aid)
    call IB_DiagLog("[ALAS-REMOVE] button id=" + IB_IdStr(aid) + " item=" + IB_BoolStr(BlzGetAbilityBooleanField(a, ConvertAbilityBooleanField('aite'))) + " x=" + I2S(x) + " y=" + I2S(y) + " art=" + I2S(StringLength(iconArt)))
    if BlzGetAbilityBooleanField(a, ConvertAbilityBooleanField('aite')) then
        return false
    endif
    if x < 0 or x > 3 or y < 0 or y > 2 then
        return false
    endif
    if StringLength(iconArt) == 0 then
        return false
    endif
    set slot = y * 4 + x
    call IB_DiagLog("[ALAS-REMOVE] slot id=" + IB_IdStr(aid) + " slot=" + I2S(slot) + " visible=" + IB_BoolStr(IB_CommandButtonSlotVisible(slot)))
    if not IB_CommandButtonSlotVisible(slot) then
        return false
    endif
    return true
endfunction

function IB_SkillCommandButtonSlot takes unit u, integer aid returns integer
    local ability a = BlzGetUnitAbility(u, aid)
    local integer x
    local integer y
    if a == null then
        return 12
    endif
    set x = BlzGetAbilityIntegerField(a, ConvertAbilityIntegerField('abpx'))
    set y = BlzGetAbilityIntegerField(a, ConvertAbilityIntegerField('abpy'))
    if x < 0 or x > 3 or y < 0 or y > 2 then
        return 12
    endif
    return y * 4 + x
endfunction

function IB_AddRemoveSkillCandidate takes unit u, integer aid, integer n returns integer
    local integer j = 0
    if aid != 0 then
        call IB_DiagLog("[ALAS-REMOVE] cand unit=" + GetUnitName(u) + " id=" + IB_IdStr(aid) + " item=" + IB_BoolStr(IB_IsItemAbility(aid)))
    endif
    if aid == 0 or n >= 11 or not IB_SkillCanRemoveInteractive(aid) or not IB_SkillHasCommandButton(u, aid) then
        return n
    endif
    loop
        exitwhen j >= n
        if ib_remDlgAbil[j] == aid then
            return n
        endif
        set j = j + 1
    endloop
    set ib_remDlgAbil[n] = aid
    set ib_remDlgButton[n] = null
    set ib_remDlgCount = n + 1
    return n + 1
endfunction

function IB_RemoveSkillDialogClick takes nothing returns nothing
    local button b = GetClickedButton()
    local integer i = 0
    local integer aid
    if b == ib_remDlgCancel then
        call IB_SkillMessage(ib_remDlgPlayer, "已取消移除技能")
        call IB_CloseRemoveSkillDialog()
        return
    endif
    loop
        exitwhen i >= ib_remDlgCount
        if b == ib_remDlgButton[i] then
            set aid = ib_remDlgAbil[i]
            if ib_remDlgUnit != null and GetUnitTypeId(ib_remDlgUnit) != 0 then
                call UnitRemoveAbility(ib_remDlgUnit, aid)
                call IB_SkillMessage(ib_remDlgPlayer, "已移除技能 [" + IB_IdStr(aid) + "]")
            endif
            call IB_CloseRemoveSkillDialog()
            set i = ib_remDlgCount
        endif
        set i = i + 1
    endloop
endfunction

function IB_ShowRemoveSkillDialog takes player p returns nothing
    local unit u = IB_GetSelectedUnit(p)
    local integer i = 0
    local integer aid
    local integer n = 0
    local string nm
    local integer keyId
    local integer keySlot
    local integer j
    local ability runtimeAbility
    if u == null then
        call IB_SkillMessage(p, "请先选中一个英雄/单位")
        return
    endif
    if ib_remDialog != null then
        call IB_CloseRemoveSkillDialog()
    endif
    set ib_remDialog = DialogCreate()
    set ib_remDlgUnit = u
    set ib_remDlgPlayer = p
    set ib_remDlgCount = 0
    call IB_DiagClear()
    call IB_DiagLog("[ALAS-REMOVE] begin unit=" + GetUnitName(u) + " type=" + IB_IdStr(GetUnitTypeId(u)))
    set ib_remDlgCancel = DialogAddButton(ib_remDialog, "取消", 0)
    // Authoritative runtime read: use the unit's current ability handles.
    set i = 0
    loop
        exitwhen i >= 96 or n >= 11
        set runtimeAbility = BlzGetUnitAbilityByIndex(u, i)
        if runtimeAbility != null then
            set aid = BlzGetAbilityId(runtimeAbility)
            set n = IB_AddRemoveSkillCandidate(u, aid, n)
        endif
        set runtimeAbility = null
        set i = i + 1
    endloop
    // Classic fallback when runtime ability enumeration is unavailable.
    set i = 0
    loop
        exitwhen i >= ib_skillCount or n >= 11
        set aid = ib_skillList[i]
        if GetUnitAbilityLevel(u, aid) > 0 then
            set n = IB_AddRemoveSkillCandidate(u, aid, n)
        endif
        set i = i + 1
    endloop
    if GetUnitAbilityLevel(u, ib_fingerAbility) > 0 then
        set n = IB_AddRemoveSkillCandidate(u, ib_fingerAbility, n)
    endif
    // Sort by command-card slot so visible buttons win the limited space.
    set i = 1
    loop
        exitwhen i >= n
        set keyId = ib_remDlgAbil[i]
        set keySlot = IB_SkillCommandButtonSlot(u, keyId)
        set j = i - 1
        loop
            exitwhen j < 0 or IB_SkillCommandButtonSlot(u, ib_remDlgAbil[j]) <= keySlot
            set ib_remDlgAbil[j + 1] = ib_remDlgAbil[j]
            set j = j - 1
        endloop
        set ib_remDlgAbil[j + 1] = keyId
        set i = i + 1
    endloop
    // Create buttons after sorting.
    set i = 0
    loop
        exitwhen i >= n
        set aid = ib_remDlgAbil[i]
        set nm = ""
        set runtimeAbility = BlzGetUnitAbility(u, aid)
        if runtimeAbility != null then
            set nm = BlzGetAbilityStringField(runtimeAbility, ConvertAbilityStringField('anam'))
        endif
        if StringLength(nm) == 0 then
            set j = 0
            loop
                exitwhen j >= ib_skillCount
                if ib_skillList[j] == aid then
                    set nm = ib_skillName[j]
                    set j = ib_skillCount
                endif
                set j = j + 1
            endloop
        endif
        if StringLength(nm) == 0 then
            if aid == ib_fingerAbility then
                set nm = "死亡之指"
            else
                set nm = IB_IdStr(aid)
            endif
        endif
        set ib_remDlgButton[i] = DialogAddButton(ib_remDialog, nm + " [" + IB_IdStr(aid) + "]", 0)
        set i = i + 1
    endloop
    set ib_remDlgCount = n
    call IB_DiagLog("[ALAS-REMOVE] end candidates=" + I2S(n))
    call IB_DiagFlush()
    if n == 0 then
        call IB_SkillMessage(p, "该单位命令面板上没有可移除的技能")
        call IB_CloseRemoveSkillDialog()
        set u = null
        return
    endif
    if ib_remDlgTrig == null then
        set ib_remDlgTrig = CreateTrigger()
        call TriggerRegisterDialogEvent(ib_remDlgTrig, ib_remDialog)
        call TriggerAddAction(ib_remDlgTrig, function IB_RemoveSkillDialogClick)
    else
        call TriggerRegisterDialogEvent(ib_remDlgTrig, ib_remDialog)
    endif
    call DialogSetMessage(ib_remDialog, "选择要移除的技能（点击取消可返回）")
    call IB_DiagFlush()
    call DialogDisplay(p, ib_remDialog, true)
    set runtimeAbility = null
    set u = null
endfunction

function IB_ParseRemoveSkill takes player p, string arg returns nothing
    // 无参数 -> 弹出对话框列出单位技能供点击移除
    if StringLength(arg) == 0 then
        call IB_ShowRemoveSkillDialog(p)
        return
    endif
    call IB_RemoveSkill(p, arg)
endfunction




//---------------------------------------------------------------------------
// 移除选中单位的全部技能（分帧遍历技能列表，逐个检测并移除）
// JASS 1.27 无法直接枚举单位技能，故遍历内嵌技能表 + GetUnitAbilityLevel 检测
//---------------------------------------------------------------------------
function IB_RemoveAllSkillStep takes nothing returns nothing
    local integer n = 0
    local integer lvl
    local integer aid
    // 单位可能已失效（死亡/移除）-> 直接结束
    if ib_skClrUnit == null or GetUnitTypeId(ib_skClrUnit) == 0 then
        call PauseTimer(ib_skClrTimer)
        call DestroyTimer(ib_skClrTimer)
        set ib_skClrTimer = null
        set ib_skClrPlayer = null
        set ib_skClrUnit = null
        return
    endif
    loop
        exitwhen ib_skClrIdx >= ib_skillCount or n >= 60
        set aid = ib_skillList[ib_skClrIdx]
        // 跳过受保护技能（移除会导致崩溃/破坏单位）
        if not IB_SkillIsProtected(aid) then
            set lvl = GetUnitAbilityLevel(ib_skClrUnit, aid)
            if lvl > 0 then
                call UnitRemoveAbility(ib_skClrUnit, aid)
                set ib_skClrCount = ib_skClrCount + 1
            endif
        endif
        set ib_skClrIdx = ib_skClrIdx + 1
        set n = n + 1
    endloop
    if ib_skClrIdx >= ib_skillCount then
        // 额外移除我们添加的自定义技能（不在标准技能表中）
                if GetUnitAbilityLevel(ib_skClrUnit, ib_fingerAbility) > 0 then
            call UnitRemoveAbility(ib_skClrUnit, ib_fingerAbility)
            set ib_skClrCount = ib_skClrCount + 1
        endif
        call PauseTimer(ib_skClrTimer)
        call DestroyTimer(ib_skClrTimer)
        set ib_skClrTimer = null
        call IB_SkillMessage(ib_skClrPlayer, "已移除 " + GetUnitName(ib_skClrUnit) + " 的 " + I2S(ib_skClrCount) + " 个技能")
        set ib_skClrPlayer = null
        set ib_skClrUnit = null
    endif
endfunction

function IB_RemoveAllSkill takes player p returns nothing
    local unit u = IB_GetSelectedUnit(p)
    if u == null then
        call IB_SkillMessage(p, "请先选中一个英雄/单位")
        return
    endif
    set ib_skClrIdx = 0
    set ib_skClrCount = 0
    set ib_skClrPlayer = p
    set ib_skClrUnit = u
    if ib_skClrTimer != null then
        call PauseTimer(ib_skClrTimer)
        call DestroyTimer(ib_skClrTimer)
    endif
    set ib_skClrTimer = CreateTimer()
    call TimerStart(ib_skClrTimer, 0.01, true, function IB_RemoveAllSkillStep)
    set u = null
endfunction

//===========================================================================
// 单位系统（给玩家添加/删除单位）
//---------------------------------------------------------------------------
// 命令:
//   listunit <关键词>   搜索单位名或护甲类型（如 listunit 圣 或 listunit divine）
//   addunit <名称>      在选中单位位置创建一个该单位，归属玩家
//   addunit <单位ID>    按 ID 创建（区分同名，如 addunit hfoo）
//   removeunit          删除当前选中的单位
//   removeunit <名称>   删除玩家拥有的所有该名称/ID 的单位
//===========================================================================

// 单位显示名
function IB_UnitName takes integer idx returns string
    return ib_unitName[idx]
endfunction

// 单位名匹配：同时匹配 UTF-8 名和 GBK 名（游戏聊天输入可能是 GBK）
function IB_UnitNameMatch takes integer idx, string key returns boolean
    if IB_NameMatch(ib_unitName[idx], key) then
        return true
    endif
    if StringLength(ib_unitNameGbk[idx]) > 0 then
        if IB_NameMatch(ib_unitNameGbk[idx], key) then
            return true
        endif
    endif
    return false
endfunction


// 发送单位消息给玩家
function IB_UnitMessage takes player p, string msg returns nothing
    call DisplayTimedTextToPlayer(p, 0, 0, 15.0, "|cffffcc00[单位]|r " + msg)
endfunction

//---------------------------------------------------------------------------
// [诊断] 编码探测: 报告输入字节长度 + 与存储单位名比较
//---------------------------------------------------------------------------
function IB_EncProbe takes player p, string s returns nothing
    local integer len = StringLength(s)
    local integer i = 0
    local integer found = -1
    local string nm
    call IB_UnitMessage(p, "输入: \"" + s + "\" 字节长度=" + I2S(len))
    // 找第一个名字里含"圣"的单位，报告其字节长度
    loop
        exitwhen i >= ib_unitCount
        set nm = ib_unitName[i]
        if IB_NameMatch(nm, "圣") then
            set found = i
            set i = ib_unitCount
        endif
        set i = i + 1
    endloop
    if found >= 0 then
        call IB_UnitMessage(p, "单位[0]=\"" + ib_unitName[found] + "\" UTF8长度=" + I2S(StringLength(ib_unitName[found])) + " GBK长度=" + I2S(StringLength(ib_unitNameGbk[found])))
        call IB_UnitMessage(p, "匹配UTF8名? " + IB_BoolStr(IB_NameMatch(ib_unitName[found], s)) + "  匹配GBK名? " + IB_BoolStr(IB_NameMatch(ib_unitNameGbk[found], s)))
    else
        call IB_UnitMessage(p, "存储列表里找不到含\"圣\"的单位(数据问题)")
    endif
endfunction

//---------------------------------------------------------------------------
// 搜索单位（分帧扫描：每帧 40 项；匹配名称或护甲类型）
//---------------------------------------------------------------------------
function IB_UnitSearchStep takes nothing returns nothing
    local integer n = 0
    local string line
    loop
        exitwhen ib_unSearchIdx >= ib_unitCount or n >= 40
        if IB_UnitNameMatch(ib_unSearchIdx, ib_unSearchKey) or IB_StrEqCI(ib_unitArmor[ib_unSearchIdx], ib_unSearchKey) then
            set ib_unSearchN = ib_unSearchN + 1
            if ib_unSearchN <= 30 then
                set line = IB_UnitName(ib_unSearchIdx) + "[" + IB_IdStr(ib_unitList[ib_unSearchIdx]) + "/" + ib_unitArmor[ib_unSearchIdx] + "]"
                set ib_unSearchOut = ib_unSearchOut + line + "  "
            endif
        endif
        set ib_unSearchIdx = ib_unSearchIdx + 1
        set n = n + 1
    endloop
    if ib_unSearchIdx >= ib_unitCount then
        call PauseTimer(ib_unSearchTimer)
        call DestroyTimer(ib_unSearchTimer)
        set ib_unSearchTimer = null
        if ib_unSearchN == 0 then
            call IB_UnitMessage(ib_unSearchPlayer, "未找到单位 \"" + ib_unSearchKey + "\"")
        else
            call IB_UnitMessage(ib_unSearchPlayer, "单位 \"" + ib_unSearchKey + "\" 共 " + I2S(ib_unSearchN) + " 个:")
            call IB_UnitMessage(ib_unSearchPlayer, ib_unSearchOut)
        endif
        set ib_unSearchPlayer = null
    endif
endfunction

function IB_UnitSearch takes player p, string keyword returns nothing
    if StringLength(keyword) == 0 then
        call IB_UnitMessage(p, "请输入关键词，如: listunit 圣 或 listunit divine")
        return
    endif
    set ib_unSearchIdx = 0
    set ib_unSearchKey = IB_LowerAscii(keyword)
    set ib_unSearchOut = ""
    set ib_unSearchN = 0
    set ib_unSearchPlayer = p
    if ib_unSearchTimer != null then
        call PauseTimer(ib_unSearchTimer)
        call DestroyTimer(ib_unSearchTimer)
    endif
    set ib_unSearchTimer = CreateTimer()
    call TimerStart(ib_unSearchTimer, 0.01, true, function IB_UnitSearchStep)
endfunction

//---------------------------------------------------------------------------
// 添加单位: 分帧扫描找匹配 -> 在选中单位位置创建，归属玩家
//---------------------------------------------------------------------------
// 实际创建单位
function IB_UnitGive takes player p, integer unitId returns nothing
    local unit src = IB_GetSelectedUnit(p)
    local real x
    local real y
    local unit u
    if src == null then
        call IB_UnitMessage(p, "请先选中一个单位作为创建位置")
        return
    endif
    set x = GetUnitX(src)
    set y = GetUnitY(src)
    set u = CreateUnit(p, unitId, x, y, GetUnitFacing(src))
    if u == null then
        call IB_UnitMessage(p, "创建单位失败 [" + IB_IdStr(unitId) + "]（该单位可能不可创建）")
    else
        call IB_UnitMessage(p, "已在选中位置创建 \"" + IB_UnitName(ib_unAddFoundIdx) + "\" [" + IB_IdStr(unitId) + "] 归属 " + GetPlayerName(p))
    endif
    set src = null
    set u = null
endfunction

function IB_UnitAddStep takes nothing returns nothing
    local integer n = 0
    local string name
    loop
        exitwhen ib_unAddIdx >= ib_unitCount or n >= 40
        set name = IB_UnitName(ib_unAddIdx)
        if name == ib_unAddName or IB_StrEqCI(IB_IdStr(ib_unitList[ib_unAddIdx]), ib_unAddName) then
            set ib_unAddFoundId = ib_unitList[ib_unAddIdx]
            set ib_unAddFoundIdx = ib_unAddIdx
            set ib_unAddIdx = ib_unitCount
        elseif ib_unAddFoundId == 0 then
            if IB_UnitNameMatch(ib_unAddIdx, ib_unAddName) then
                set ib_unAddFoundId = ib_unitList[ib_unAddIdx]
                set ib_unAddFoundIdx = ib_unAddIdx
            endif
        endif
        set ib_unAddIdx = ib_unAddIdx + 1
        set n = n + 1
    endloop
    if ib_unAddIdx >= ib_unitCount then
        call PauseTimer(ib_unAddTimer)
        call DestroyTimer(ib_unAddTimer)
        set ib_unAddTimer = null
        if ib_unAddFoundId == 0 then
            call IB_UnitMessage(ib_unAddPlayer, "未找到单位 \"" + ib_unAddName + "\"")
        else
            call IB_UnitGive(ib_unAddPlayer, ib_unAddFoundId)
        endif
        set ib_unAddPlayer = null
    endif
endfunction

function IB_AddUnit takes player p, string unitName returns nothing
    set ib_unAddIdx = 0
    set ib_unAddName = unitName
    set ib_unAddFoundId = 0
    set ib_unAddFoundIdx = -1
    set ib_unAddPlayer = p
    if ib_unAddTimer != null then
        call PauseTimer(ib_unAddTimer)
        call DestroyTimer(ib_unAddTimer)
    endif
    set ib_unAddTimer = CreateTimer()
    call TimerStart(ib_unAddTimer, 0.01, true, function IB_UnitAddStep)
endfunction

//---------------------------------------------------------------------------
// 删除单位: 无参数删选中单位；有参数删玩家拥有的该名称/ID 单位
//---------------------------------------------------------------------------
// 实际删除：遍历玩家单位，移除匹配的
function IB_UnitRemoveGive takes player p, integer unitId returns nothing
    local group g = CreateGroup()
    local unit u
    local integer cnt = 0
    if unitId == 0 then
        call IB_UnitMessage(p, "未找到单位 \"" + ib_unRemName + "\"")
        call DestroyGroup(g)
        set g = null
        return
    endif
    call GroupEnumUnitsOfPlayer(g, p, null)
    loop
        set u = FirstOfGroup(g)
        exitwhen u == null
        if GetUnitTypeId(u) == unitId then
            call RemoveUnit(u)
            set cnt = cnt + 1
        endif
        call GroupRemoveUnit(g, u)
    endloop
    call DestroyGroup(g)
    set g = null
    call IB_UnitMessage(p, "已删除 " + I2S(cnt) + " 个 \"" + IB_UnitName(ib_unRemFoundIdx) + "\" 单位")
endfunction

function IB_UnitRemoveStep takes nothing returns nothing
    local integer n = 0
    local string name
    loop
        exitwhen ib_unRemIdx >= ib_unitCount or n >= 40
        set name = IB_UnitName(ib_unRemIdx)
        if name == ib_unRemName or IB_StrEqCI(IB_IdStr(ib_unitList[ib_unRemIdx]), ib_unRemName) then
            set ib_unRemFoundId = ib_unitList[ib_unRemIdx]
            set ib_unRemFoundIdx = ib_unRemIdx
            set ib_unRemIdx = ib_unitCount
        elseif ib_unRemFoundId == 0 then
            if IB_UnitNameMatch(ib_unRemIdx, ib_unRemName) then
                set ib_unRemFoundId = ib_unitList[ib_unRemIdx]
                set ib_unRemFoundIdx = ib_unRemIdx
            endif
        endif
        set ib_unRemIdx = ib_unRemIdx + 1
        set n = n + 1
    endloop
    if ib_unRemIdx >= ib_unitCount then
        call PauseTimer(ib_unRemTimer)
        call DestroyTimer(ib_unRemTimer)
        set ib_unRemTimer = null
        call IB_UnitRemoveGive(ib_unRemPlayer, ib_unRemFoundId)
        set ib_unRemPlayer = null
    endif
endfunction

// 删除选中单位
function IB_RemoveSelectedUnit takes player p returns nothing
    local unit u = IB_GetSelectedUnit(p)
    if u == null then
        call IB_UnitMessage(p, "请先选中一个单位")
        return
    endif
    call IB_UnitMessage(p, "已删除选中的 " + GetUnitName(u))
    call RemoveUnit(u)
    set u = null
endfunction

function IB_RemoveUnit takes player p, string arg returns nothing
    if StringLength(arg) == 0 then
        call IB_RemoveSelectedUnit(p)
        return
    endif
    set ib_unRemIdx = 0
    set ib_unRemName = arg
    set ib_unRemFoundId = 0
    set ib_unRemFoundIdx = -1
    set ib_unRemPlayer = p
    if ib_unRemTimer != null then
        call PauseTimer(ib_unRemTimer)
        call DestroyTimer(ib_unRemTimer)
    endif
    set ib_unRemTimer = CreateTimer()
    call TimerStart(ib_unRemTimer, 0.01, true, function IB_UnitRemoveStep)
endfunction

//===========================================================================
// 死亡之指（秒杀任意单位，含魔免）
//---------------------------------------------------------------------------
// 命令:
//   deathfinger          秒杀当前选中的单位（对魔免也生效）
//   deathfinger <伤害>   自定义秒杀伤害（默认 1000000）
//
// 原理: 用 DAMAGE_TYPE_UNIVERSAL 伤害类型绕过魔法免疫与护甲，
//       造成极大伤害实现"秒杀"。对英雄/建筑同样有效。
//===========================================================================

// 发送死亡之指消息
function IB_FingerMessage takes player p, string msg returns nothing
    call DisplayTimedTextToPlayer(p, 0, 0, 15.0, "|cffcc00ff[死亡之指]|r " + msg)
endfunction

// 秒杀指定单位（UNIVERSAL 伤害绕过魔免/护甲）
function IB_FingerKillUnit takes player p, unit u, real dmg returns nothing
    call UnitDamageTarget(u, u, dmg, true, true, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
    // 兜底: 若目标仍存活（如无敌/免疫伤害），再直接置 0 血
    if GetUnitState(u, UNIT_STATE_LIFE) > 0.0 and not IsUnitType(u, UNIT_TYPE_DEAD) then
        call SetUnitLifeBJ(u, 1.0)
        call UnitDamageTarget(u, u, dmg, true, true, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
    endif
endfunction

// 秒杀当前选中单位
function IB_FingerKill takes player p, string arg returns nothing
    local unit u = IB_GetSelectedUnit(p)
    local real dmg = ib_fingerDamage
    if u == null then
        call IB_FingerMessage(p, "请先选中一个目标单位")
        return
    endif
    // 解析可选伤害参数
    if StringLength(arg) > 0 then
        if S2I(arg) > 0 then
            set dmg = I2R(S2I(arg))
        endif
    endif
    if IsUnitType(u, UNIT_TYPE_DEAD) then
        call IB_FingerMessage(p, "目标已死亡")
        set u = null
        return
    endif
    call IB_FingerKillUnit(p, u, dmg)
    set ib_fingerCount = ib_fingerCount + 1
    call IB_FingerMessage(p, "已对 " + GetUnitName(u) + " 施放死亡之指（伤害 " + R2S(dmg) + "，累计 " + I2S(ib_fingerCount) + " 次）")
    set u = null
endfunction

//---------------------------------------------------------------------------
// 技能栏版本: 玩家点击「死亡之指」技能图标释放
// 技能 ID = ib_fingerAbility（默认 A000，由 war3map.w3a 定义）
//---------------------------------------------------------------------------
function IB_FingerOnCast takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local unit target = GetSpellTargetUnit()
    local player p = GetOwningPlayer(caster)
    if GetSpellAbilityId() != ib_fingerAbility then
        set caster = null
        set target = null
        return
    endif
    if target == null then
        call IB_FingerMessage(p, "死亡之指需要目标单位")
        set caster = null
        return
    endif
    call IB_FingerKillUnit(p, target, ib_fingerDamage)
    set ib_fingerCount = ib_fingerCount + 1
    // 击杀后不显示文字提示（保持界面干净）
    set caster = null
    set target = null
endfunction

// 注册技能释放事件（在 IB_Init 中调用）
function IB_FingerCastInit takes nothing returns nothing
    local trigger t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(t, function IB_FingerOnCast)
    set t = null
endfunction

// 给选中单位添加「死亡之指」技能（技能栏图标）
function IB_FingerAddAbility takes player p returns nothing
    local unit u = IB_GetSelectedUnit(p)
    if u == null then
        call IB_FingerMessage(p, "请先选中一个英雄/单位")
        return
    endif
    call UnitAddAbility(u, ib_fingerAbility)
    call UnitMakeAbilityPermanent(u, true, ib_fingerAbility)
    // 添加成功不提示（保持界面干净）
    set u = null
endfunction

// [诊断] 添加标准单位技能 ACcl(连锁闪电) 测试技能栏机制
function IB_FingerAddTest takes player p returns nothing
    local unit u = IB_GetSelectedUnit(p)
    local integer lvl
    if u == null then
        call IB_FingerMessage(p, "请先选中一个英雄/单位")
        return
    endif
    call UnitAddAbility(u, 'ACcl')
    call UnitMakeAbilityPermanent(u, true, 'ACcl')
    set lvl = GetUnitAbilityLevel(u, 'ACcl')
    call IB_FingerMessage(p, "测试: 已添加标准技能 ACcl 连锁闪电, 等级=" + I2S(lvl))
    set u = null
endfunction

// [诊断] 添加自定义技能 A00O(来自 sj 地图的真实自定义技能) 测试 w3a 是否被读取
function IB_FingerAddTest2 takes player p returns nothing
    local unit u = IB_GetSelectedUnit(p)
    local integer lvl
    if u == null then
        call IB_FingerMessage(p, "请先选中一个英雄/单位")
        return
    endif
    call UnitAddAbility(u, 'A00O')
    call UnitMakeAbilityPermanent(u, true, 'A00O')
    set lvl = GetUnitAbilityLevel(u, 'A00O')
    call IB_FingerMessage(p, "测试2: 已添加自定义技能 A00O, 等级=" + I2S(lvl))
    set u = null
endfunction

//---------------------------------------------------------------------------
// 解析聊天命令
//---------------------------------------------------------------------------
function IB_OnChat takes nothing returns nothing
    local string s = GetEventPlayerChatString()
    local player p = GetTriggerPlayer()
    local integer len = StringLength(s)
    local string cmd
    local string arg
    local integer spacePos = -1
    local integer i = 0

    loop
        exitwhen i >= len
        if SubString(s, i, i + 1) == " " then
            set spacePos = i
            set i = len
        endif
        set i = i + 1
    endloop

    if spacePos == -1 then
        set cmd = s
        set arg = ""
    else
        set cmd = SubString(s, 0, spacePos)
        set arg = SubString(s, spacePos + 1, len)
    endif

    if IB_StrEqCI(cmd, "search") then
        call IB_Search(p, arg)
    elseif IB_StrEqCI(cmd, "additem") then
        call IB_ParseAddItem(p, arg)
    elseif IB_StrEqCI(cmd, "itembrowser") then
        call IB_Message(p, "装备系统就绪，共 " + I2S(ib_itemCount) + " 件装备")
        call IB_Message(p, "search <关键词>  搜索装备（原版/自定义分开显示）")
        call IB_Message(p, "additem <名称> [数量]  添加装备")
        call IB_Message(p, "additem <物品ID>  按ID添加（区分同名，如 additem I000）")
    elseif IB_StrEqCI(cmd, "ibtest") then
        call IB_Message(p, "诊断: ib_itemCount=" + I2S(ib_itemCount))
        call IB_Message(p, "name[0]=" + IB_ItemName(0))
        call IB_Message(p, "name[273]=" + IB_ItemName(273))
        call IB_Message(p, "len(arg)=" + I2S(StringLength(arg)) + " arg=" + arg)
        call IB_Message(p, "match(arg,name273)=" + IB_BoolStr(IB_NameMatch(IB_ItemName(273), arg)))
        call IB_Message(p, "match(arg,name0)=" + IB_BoolStr(IB_NameMatch(IB_ItemName(0), arg)))
    elseif IB_StrEqCI(cmd, "ibcount") then
        call IB_Message(p, "统计 \"" + arg + "\" 匹配数...")
        call IB_CountMatch(p, arg)
    elseif IB_StrEqCI(cmd, "addskill") then
        call IB_ParseAddSkill(p, arg)
    elseif IB_StrEqCI(cmd, "removeskill") then
        call IB_ParseRemoveSkill(p, arg)
    elseif IB_StrEqCI(cmd, "listskill") then
        call IB_SkillSearch(p, arg)
    elseif IB_StrEqCI(cmd, "setskill") then
        call IB_ParseSetSkill(p, arg)
    elseif IB_StrEqCI(cmd, "listitem") then
        call IB_Search(p, arg)
    elseif IB_StrEqCI(cmd, "listunit") then
        call IB_UnitSearch(p, arg)
    elseif IB_StrEqCI(cmd, "addunit") then
        call IB_AddUnit(p, arg)
    elseif IB_StrEqCI(cmd, "removeunit") then
        call IB_RemoveUnit(p, arg)
    elseif IB_StrEqCI(cmd, "unitdiag") then
        call IB_EncProbe(p, arg)
    elseif IB_StrEqCI(cmd, "deathfinger") or IB_StrEqCI(cmd, "finger") then
        call IB_FingerKill(p, arg)
    elseif IB_StrEqCI(cmd, "removeallskill") then
        call IB_RemoveAllSkill(p)
    elseif IB_StrEqCI(cmd, "fingeradd") then
        call IB_FingerAddAbility(p)
    elseif IB_StrEqCI(cmd, "fingertest") then
        call IB_FingerAddTest(p)
    elseif IB_StrEqCI(cmd, "fingertest2") then
        call IB_FingerAddTest2(p)
    endif
endfunction

//---------------------------------------------------------------------------
// 注册聊天事件
// 用 TriggerAddAction（而非 Condition）注册：部分地图/版本下仅含 condition
// 的聊天触发器不会触发；用 action 更可靠。
//---------------------------------------------------------------------------
function IB_RegisterChat8 takes nothing returns nothing
    local integer i = 0
    local trigger t = CreateTrigger()
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerChatEvent(t, Player(i), "listunit", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "addunit", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "removeunit", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "unitdiag", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "deathfinger", false)
        // "finger" 用精确匹配，否则会误匹配 fingeradd/fingertest
        call TriggerRegisterPlayerChatEvent(t, Player(i), "finger", true)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "removeallskill", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "fingeradd", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "fingertest", true)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "fingertest2", true)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function IB_OnChat)
    set t = null
    call PauseTimer(ib_regTimer)
    call DestroyTimer(ib_regTimer)
    set ib_regTimer = null
endfunction


function IB_RegisterChat6 takes nothing returns nothing
    local integer i = 0
    local trigger t = CreateTrigger()
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerChatEvent(t, Player(i), "listitem", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function IB_OnChat)
    set t = null
    call TimerStart(ib_regTimer, 0.02, false, function IB_RegisterChat8)
endfunction

function IB_RegisterChat5 takes nothing returns nothing
    local integer i = 0
    local trigger t = CreateTrigger()
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerChatEvent(t, Player(i), "listskill", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "setskill", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function IB_OnChat)
    set t = null
    call TimerStart(ib_regTimer, 0.02, false, function IB_RegisterChat6)
endfunction

function IB_RegisterChat4 takes nothing returns nothing
    local integer i = 0
    local trigger t = CreateTrigger()
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerChatEvent(t, Player(i), "removeskill", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function IB_OnChat)
    set t = null
    call TimerStart(ib_regTimer, 0.02, false, function IB_RegisterChat5)
endfunction

function IB_RegisterChat3 takes nothing returns nothing
    local integer i = 0
    local trigger t = CreateTrigger()
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerChatEvent(t, Player(i), "addskill", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function IB_OnChat)
    set t = null
    call TimerStart(ib_regTimer, 0.02, false, function IB_RegisterChat4)
endfunction

function IB_RegisterChat2 takes nothing returns nothing
    local integer i = 0
    local trigger t = CreateTrigger()
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerChatEvent(t, Player(i), "additem", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function IB_OnChat)
    set t = null
    // 第三组命令(技能)继续分帧注册
    call TimerStart(ib_regTimer, 0.02, false, function IB_RegisterChat3)
endfunction
function IB_RegisterChat takes nothing returns nothing
    local integer i = 0
    local trigger t = CreateTrigger()
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerChatEvent(t, Player(i), "search", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "itembrowser", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "ibtest", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "ibcount", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function IB_OnChat)
    set t = null
    // 第二组命令用 timer 分帧注册,避免一次注册过多聊天事件而超限
    set ib_regTimer = CreateTimer()
    call TimerStart(ib_regTimer, 0.02, false, function IB_RegisterChat2)
endfunction

//---------------------------------------------------------------------------
// 入口：直接填充预扫描的物品 ID 列表，立即注册聊天事件（无需枚举）
//---------------------------------------------------------------------------












function IB_Fill0 takes nothing returns nothing
    set ib_itemList[0] = 'ckng'
    set ib_itemName[0] = "国王之冠 +5"
    set ib_itemCustom[0] = 0
    set ib_itemNameGbk[0] = "����֮�� +5"
    set ib_itemList[1] = 'modt'
    set ib_itemName[1] = "死亡面罩"
    set ib_itemCustom[1] = 0
    set ib_itemNameGbk[1] = "��������"
    set ib_itemList[2] = 'tkno'
    set ib_itemName[2] = "能量之书"
    set ib_itemCustom[2] = 0
    set ib_itemNameGbk[2] = "����֮��"
    set ib_itemList[3] = 'ratf'
    set ib_itemName[3] = "攻击之爪 +15"
    set ib_itemCustom[3] = 0
    set ib_itemNameGbk[3] = "����֮צ +15"
    set ib_itemList[4] = 'rde4'
    set ib_itemName[4] = "守护指环 +5"
    set ib_itemCustom[4] = 0
    set ib_itemNameGbk[4] = "�ػ�ָ�� +5"
    set ib_itemList[5] = 'ofro'
    set ib_itemName[5] = "霜冻之球"
    set ib_itemCustom[5] = 0
    set ib_itemNameGbk[5] = "˪��֮��"
    set ib_itemList[6] = 'desc'
    set ib_itemName[6] = "科勒恩的逃脱匕首"
    set ib_itemCustom[6] = 0
    set ib_itemNameGbk[6] = "���ն�������ذ��"
    set ib_itemList[7] = 'fgdg'
    set ib_itemName[7] = "恶魔雕像"
    set ib_itemCustom[7] = 0
    set ib_itemNameGbk[7] = "��ħ����"
    set ib_itemList[8] = 'infs'
    set ib_itemName[8] = "恶魔岩石"
    set ib_itemCustom[8] = 0
    set ib_itemNameGbk[8] = "��ħ��ʯ"
    set ib_itemList[9] = 'shar'
    set ib_itemName[9] = "冰冻碎片"
    set ib_itemCustom[9] = 0
    set ib_itemNameGbk[9] = "������Ƭ"
    set ib_itemList[10] = 'sand'
    set ib_itemName[10] = "操作死尸卷轴"
    set ib_itemCustom[10] = 0
    set ib_itemNameGbk[10] = "������ʬ����"
    set ib_itemList[11] = 'wild'
    set ib_itemName[11] = "野性护身符"
    set ib_itemCustom[11] = 0
    set ib_itemNameGbk[11] = "Ұ�Ի�����"
    set ib_itemList[12] = 'srrc'
    set ib_itemName[12] = "复活卷轴"
    set ib_itemCustom[12] = 0
    set ib_itemNameGbk[12] = "�������"
    set ib_itemList[13] = 'odef'
    set ib_itemName[13] = "黑暗之球"
    set ib_itemCustom[13] = 0
    set ib_itemNameGbk[13] = "�ڰ�֮��"
    set ib_itemList[14] = 'rde3'
    set ib_itemName[14] = "守护指环 +4"
    set ib_itemCustom[14] = 0
    set ib_itemNameGbk[14] = "�ػ�ָ�� +4"
    set ib_itemList[15] = 'pmna'
    set ib_itemName[15] = "魔法垂饰"
    set ib_itemCustom[15] = 0
    set ib_itemNameGbk[15] = "ħ������"
    set ib_itemList[16] = 'rhth'
    set ib_itemName[16] = "卡嘉医疗宝石"
    set ib_itemCustom[16] = 0
    set ib_itemNameGbk[16] = "����ҽ�Ʊ�ʯ"
    set ib_itemList[17] = 'ssil'
    set ib_itemName[17] = "沉默权杖"
    set ib_itemCustom[17] = 0
    set ib_itemNameGbk[17] = "��ĬȨ��"
    set ib_itemList[18] = 'spsh'
    set ib_itemName[18] = "魔法护盾护身符"
    set ib_itemCustom[18] = 0
    set ib_itemNameGbk[18] = "ħ�����ܻ�����"
    set ib_itemList[19] = 'sres'
    set ib_itemName[19] = "恢复卷轴"
    set ib_itemCustom[19] = 0
    set ib_itemNameGbk[19] = "�ָ�����"
    set ib_itemList[20] = 'pdiv'
    set ib_itemName[20] = "神圣药水"
    set ib_itemCustom[20] = 0
    set ib_itemNameGbk[20] = "��ʥҩˮ"
    set ib_itemList[21] = 'pres'
    set ib_itemName[21] = "恢复药水"
    set ib_itemCustom[21] = 0
    set ib_itemNameGbk[21] = "�ָ�ҩˮ"
    set ib_itemList[22] = 'totw'
    set ib_itemName[22] = "野性护符"
    set ib_itemCustom[22] = 0
    set ib_itemNameGbk[22] = "Ұ�Ի���"
    set ib_itemList[23] = 'fgfh'
    set ib_itemName[23] = "长钉衣领"
    set ib_itemCustom[23] = 0
    set ib_itemNameGbk[23] = "��������"
    set ib_itemList[24] = 'fgrd'
    set ib_itemName[24] = "红龙之卵"
    set ib_itemCustom[24] = 0
    set ib_itemNameGbk[24] = "����֮��"
    set ib_itemList[25] = 'fgrg'
    set ib_itemName[25] = "岩石印记"
    set ib_itemCustom[25] = 0
    set ib_itemNameGbk[25] = "��ʯӡ��"
    set ib_itemList[26] = 'hcun'
    set ib_itemName[26] = "灵巧头巾"
    set ib_itemCustom[26] = 0
    set ib_itemNameGbk[26] = "����ͷ��"
    set ib_itemList[27] = 'hval'
    set ib_itemName[27] = "英勇面具"
    set ib_itemCustom[27] = 0
    set ib_itemNameGbk[27] = "Ӣ�����"
    set ib_itemList[28] = 'mcou'
    set ib_itemName[28] = "勇气勋章"
    set ib_itemCustom[28] = 0
    set ib_itemNameGbk[28] = "����ѫ��"
    set ib_itemList[29] = 'ajen'
    set ib_itemName[29] = "古之忍耐姜歌"
    set ib_itemCustom[29] = 0
    set ib_itemNameGbk[29] = "��֮���ͽ���"
    set ib_itemList[30] = 'clfm'
    set ib_itemName[30] = "火焰风衣"
    set ib_itemCustom[30] = 0
    set ib_itemNameGbk[30] = "�������"
    set ib_itemList[31] = 'ratc'
    set ib_itemName[31] = "攻击之爪 +12"
    set ib_itemCustom[31] = 0
    set ib_itemNameGbk[31] = "����֮צ +12"
    set ib_itemList[32] = 'ward'
    set ib_itemName[32] = "战歌之鼓"
    set ib_itemCustom[32] = 0
    set ib_itemNameGbk[32] = "ս��֮��"
    set ib_itemList[33] = 'kpin'
    set ib_itemName[33] = "卡嘉长萧"
    set ib_itemCustom[33] = 0
    set ib_itemNameGbk[33] = "���γ���"
    set ib_itemList[34] = 'crys'
    set ib_itemName[34] = "水晶球"
    set ib_itemCustom[34] = 0
    set ib_itemNameGbk[34] = "ˮ����"
    set ib_itemList[35] = 'lgdh'
    set ib_itemName[35] = "毁灭之角"
    set ib_itemCustom[35] = 0
    set ib_itemNameGbk[35] = "����֮��"
    set ib_itemList[36] = 'ankh'
    set ib_itemName[36] = "重生十字章"
    set ib_itemCustom[36] = 0
    set ib_itemNameGbk[36] = "����ʮ����"
    set ib_itemList[37] = 'whwd'
    set ib_itemName[37] = "治疗守卫"
    set ib_itemCustom[37] = 0
    set ib_itemNameGbk[37] = "��������"
    set ib_itemList[38] = 'fgsk'
    set ib_itemName[38] = "死亡之书"
    set ib_itemCustom[38] = 0
    set ib_itemNameGbk[38] = "����֮��"
    set ib_itemList[39] = 'wcyc'
    set ib_itemName[39] = "飓风权杖"
    set ib_itemCustom[39] = 0
    set ib_itemNameGbk[39] = "쫷�Ȩ��"
    set ib_itemList[40] = 'hlst'
    set ib_itemName[40] = "医疗石"
    set ib_itemCustom[40] = 0
    set ib_itemNameGbk[40] = "ҽ��ʯ"
    set ib_itemList[41] = 'mnst'
    set ib_itemName[41] = "魔法石"
    set ib_itemCustom[41] = 0
    set ib_itemNameGbk[41] = "ħ��ʯ"
    set ib_itemList[42] = 'belv'
    set ib_itemName[42] = "奎尔萨拉斯之靴 +6"
    set ib_itemCustom[42] = 0
    set ib_itemNameGbk[42] = "��������˹֮ѥ +6"
    set ib_itemList[43] = 'bgst'
    set ib_itemName[43] = "巨人力量腰带+6"
    set ib_itemCustom[43] = 0
    set ib_itemNameGbk[43] = "������������+6"
    set ib_itemList[44] = 'ciri'
    set ib_itemName[44] = "法师长袍 +6"
    set ib_itemCustom[44] = 0
    set ib_itemNameGbk[44] = "��ʦ���� +6"
    set ib_itemList[45] = 'lhst'
    set ib_itemName[45] = "风暴狮角"
    set ib_itemCustom[45] = 0
    set ib_itemNameGbk[45] = "�籩ʨ��"
    set ib_itemList[46] = 'afac'
    set ib_itemName[46] = "阿利亚之笛"
    set ib_itemCustom[46] = 0
    set ib_itemNameGbk[46] = "������֮��"
    set ib_itemList[47] = 'sbch'
    set ib_itemName[47] = "天灾骨钟"
    set ib_itemCustom[47] = 0
    set ib_itemNameGbk[47] = "���ֹ���"
    set ib_itemList[48] = 'brac'
    set ib_itemName[48] = "神秘腰带"
    set ib_itemCustom[48] = 0
    set ib_itemNameGbk[48] = "��������"
    set ib_itemList[49] = 'rwiz'
    set ib_itemName[49] = "艺人面罩"
    set ib_itemCustom[49] = 0
    set ib_itemNameGbk[49] = "��������"
    set ib_itemList[50] = 'pghe'
    set ib_itemName[50] = "大生命药水"
    set ib_itemCustom[50] = 0
    set ib_itemNameGbk[50] = "������ҩˮ"
    set ib_itemList[51] = 'pgma'
    set ib_itemName[51] = "大魔法药水"
    set ib_itemCustom[51] = 0
    set ib_itemNameGbk[51] = "��ħ��ҩˮ"
    set ib_itemList[52] = 'pnvu'
    set ib_itemName[52] = "无敌药水"
    set ib_itemCustom[52] = 0
    set ib_itemNameGbk[52] = "�޵�ҩˮ"
    set ib_itemList[53] = 'sror'
    set ib_itemName[53] = "野兽卷轴"
    set ib_itemCustom[53] = 0
    set ib_itemNameGbk[53] = "Ұ�޾���"
    set ib_itemList[54] = 'woms'
    set ib_itemName[54] = "魔法盗取权杖"
    set ib_itemCustom[54] = 0
    set ib_itemNameGbk[54] = "ħ����ȡȨ��"
    set ib_itemList[55] = 'evtl'
    set ib_itemName[55] = "闪避护符"
    set ib_itemCustom[55] = 0
    set ib_itemNameGbk[55] = "���ܻ���"
    set ib_itemList[56] = 'penr'
    set ib_itemName[56] = "能量垂饰"
    set ib_itemCustom[56] = 0
    set ib_itemNameGbk[56] = "��������"
    set ib_itemList[57] = 'prvt'
    set ib_itemName[57] = "生命护身符"
    set ib_itemCustom[57] = 0
    set ib_itemNameGbk[57] = "����������"
    set ib_itemList[58] = 'rat9'
    set ib_itemName[58] = "攻击之爪 +9"
    set ib_itemCustom[58] = 0
    set ib_itemNameGbk[58] = "����֮צ +9"
    set ib_itemList[59] = 'rde2'
    set ib_itemName[59] = "守护指环 +3"
    set ib_itemCustom[59] = 0
    set ib_itemNameGbk[59] = "�ػ�ָ�� +3"
    set ib_itemList[60] = 'rlif'
    set ib_itemName[60] = "恢复指环"
    set ib_itemCustom[60] = 0
    set ib_itemNameGbk[60] = "�ָ�ָ��"
    set ib_itemList[61] = 'bspd'
    set ib_itemName[61] = "速度之靴"
    set ib_itemCustom[61] = 0
    set ib_itemNameGbk[61] = "�ٶ�֮ѥ"
    set ib_itemList[62] = 'rej3'
    set ib_itemName[62] = "恢复药水"
    set ib_itemCustom[62] = 0
    set ib_itemNameGbk[62] = "�ָ�ҩˮ"
    set ib_itemList[63] = 'will'
    set ib_itemName[63] = "幻象权杖"
    set ib_itemCustom[63] = 0
    set ib_itemNameGbk[63] = "����Ȩ��"
    set ib_itemList[64] = 'wlsd'
    set ib_itemName[64] = "闪电护盾权杖"
    set ib_itemCustom[64] = 0
    set ib_itemNameGbk[64] = "���绤��Ȩ��"
    set ib_itemList[65] = 'wswd'
    set ib_itemName[65] = "岗哨守卫"
    set ib_itemCustom[65] = 0
    set ib_itemNameGbk[65] = "��������"
    set ib_itemList[66] = 'cnob'
    set ib_itemName[66] = "贵族圆环"
    set ib_itemCustom[66] = 0
    set ib_itemNameGbk[66] = "����Բ��"
    set ib_itemList[67] = 'gcel'
    set ib_itemName[67] = "加速手套"
    set ib_itemCustom[67] = 0
    set ib_itemNameGbk[67] = "��������"
    set ib_itemList[68] = 'rat6'
    set ib_itemName[68] = "攻击之爪 +6"
    set ib_itemCustom[68] = 0
    set ib_itemNameGbk[68] = "����֮צ +6"
    set ib_itemList[69] = 'rde1'
    set ib_itemName[69] = "守护指环 +2"
    set ib_itemCustom[69] = 0
    set ib_itemNameGbk[69] = "�ػ�ָ�� +2"
    set ib_itemList[70] = 'tdx2'
    set ib_itemName[70] = "敏捷之书 +2"
    set ib_itemCustom[70] = 0
    set ib_itemNameGbk[70] = "����֮�� +2"
    set ib_itemList[71] = 'texp'
    set ib_itemName[71] = "经验之书"
    set ib_itemCustom[71] = 0
    set ib_itemNameGbk[71] = "����֮��"
    set ib_itemList[72] = 'tin2'
    set ib_itemName[72] = "智力之书 +2"
    set ib_itemCustom[72] = 0
    set ib_itemNameGbk[72] = "����֮�� +2"
    set ib_itemList[73] = 'tpow'
    set ib_itemName[73] = "知识之书"
    set ib_itemCustom[73] = 0
    set ib_itemNameGbk[73] = "֪ʶ֮��"
    set ib_itemList[74] = 'tst2'
    set ib_itemName[74] = "力量之书 +2"
    set ib_itemCustom[74] = 0
    set ib_itemNameGbk[74] = "����֮�� +2"
    set ib_itemList[75] = 'pnvl'
    set ib_itemName[75] = "较小的无敌药水"
    set ib_itemCustom[75] = 0
    set ib_itemNameGbk[75] = "��С���޵�ҩˮ"
    set ib_itemList[76] = 'clsd'
    set ib_itemName[76] = "影子风衣"
    set ib_itemCustom[76] = 0
    set ib_itemNameGbk[76] = "Ӱ�ӷ���"
    set ib_itemList[77] = 'rag1'
    set ib_itemName[77] = "敏捷便鞋  +3"
    set ib_itemCustom[77] = 0
    set ib_itemNameGbk[77] = "���ݱ�Ь  +3"
    set ib_itemList[78] = 'rin1'
    set ib_itemName[78] = "智力斗篷 +3"
    set ib_itemCustom[78] = 0
    set ib_itemNameGbk[78] = "�������� +3"
    set ib_itemList[79] = 'rst1'
    set ib_itemName[79] = "食人鬼手套 +3"
    set ib_itemCustom[79] = 0
    set ib_itemNameGbk[79] = "ʳ�˹����� +3"
endfunction
function IB_Fill1 takes nothing returns nothing
    set ib_itemList[80] = 'manh'
    set ib_itemName[80] = "生命手册"
    set ib_itemCustom[80] = 0
    set ib_itemNameGbk[80] = "�����ֲ�"
    set ib_itemList[81] = 'tdex'
    set ib_itemName[81] = "敏捷之书"
    set ib_itemCustom[81] = 0
    set ib_itemNameGbk[81] = "����֮��"
    set ib_itemList[82] = 'tint'
    set ib_itemName[82] = "智力之书"
    set ib_itemCustom[82] = 0
    set ib_itemNameGbk[82] = "����֮��"
    set ib_itemList[83] = 'tstr'
    set ib_itemName[83] = "力量之书"
    set ib_itemCustom[83] = 0
    set ib_itemNameGbk[83] = "����֮��"
    set ib_itemList[84] = 'pomn'
    set ib_itemName[84] = "全知药水"
    set ib_itemCustom[84] = 0
    set ib_itemNameGbk[84] = "ȫ֪ҩˮ"
    set ib_itemList[85] = 'wshs'
    set ib_itemName[85] = "影子权杖"
    set ib_itemCustom[85] = 0
    set ib_itemNameGbk[85] = "Ӱ��Ȩ��"
    set ib_itemList[86] = 'rej6'
    set ib_itemName[86] = "大型恢复卷轴"
    set ib_itemCustom[86] = 0
    set ib_itemNameGbk[86] = "���ͻָ�����"
    set ib_itemList[87] = 'rej5'
    set ib_itemName[87] = "小型恢复卷轴"
    set ib_itemCustom[87] = 0
    set ib_itemNameGbk[87] = "С�ͻָ�����"
    set ib_itemList[88] = 'rej4'
    set ib_itemName[88] = "大型恢复药水"
    set ib_itemCustom[88] = 0
    set ib_itemNameGbk[88] = "���ͻָ�ҩˮ"
    set ib_itemList[89] = 'ram4'
    set ib_itemName[89] = "大魔法师指环"
    set ib_itemCustom[89] = 0
    set ib_itemNameGbk[89] = "��ħ��ʦָ��"
    set ib_itemList[90] = 'dsum'
    set ib_itemName[90] = "召唤钻石"
    set ib_itemCustom[90] = 0
    set ib_itemNameGbk[90] = "�ٻ���ʯ"
    set ib_itemList[91] = 'ofir'
    set ib_itemName[91] = "火焰之球"
    set ib_itemCustom[91] = 0
    set ib_itemNameGbk[91] = "����֮��"
    set ib_itemList[92] = 'ocor'
    set ib_itemName[92] = "腐蚀之球"
    set ib_itemCustom[92] = 0
    set ib_itemNameGbk[92] = "��ʴ֮��"
    set ib_itemList[93] = 'oli2'
    set ib_itemName[93] = "闪电之球"
    set ib_itemCustom[93] = 0
    set ib_itemNameGbk[93] = "����֮��"
    set ib_itemList[94] = 'oven'
    set ib_itemName[94] = "毒液之球"
    set ib_itemCustom[94] = 0
    set ib_itemNameGbk[94] = "��Һ֮��"
    set ib_itemList[95] = 'ram3'
    set ib_itemName[95] = "大魔法师指环"
    set ib_itemCustom[95] = 0
    set ib_itemNameGbk[95] = "��ħ��ʦָ��"
    set ib_itemList[96] = 'tret'
    set ib_itemName[96] = "再训练之书"
    set ib_itemCustom[96] = 0
    set ib_itemNameGbk[96] = "��ѵ��֮��"
    set ib_itemList[97] = 'tgrh'
    set ib_itemName[97] = "小型的大厅"
    set ib_itemCustom[97] = 0
    set ib_itemNameGbk[97] = "С�͵Ĵ���"
    set ib_itemList[98] = 'rej2'
    set ib_itemName[98] = "小型恢复药水"
    set ib_itemCustom[98] = 0
    set ib_itemNameGbk[98] = "С�ͻָ�ҩˮ"
    set ib_itemList[99] = 'gemt'
    set ib_itemName[99] = "显形宝石"
    set ib_itemCustom[99] = 0
    set ib_itemNameGbk[99] = "���α�ʯ"
    set ib_itemList[100] = 'ram2'
    set ib_itemName[100] = "大魔法师指环"
    set ib_itemCustom[100] = 0
    set ib_itemNameGbk[100] = "��ħ��ʦָ��"
    set ib_itemList[101] = 'stel'
    set ib_itemName[101] = "传送权杖"
    set ib_itemCustom[101] = 0
    set ib_itemNameGbk[101] = "����Ȩ��"
    set ib_itemList[102] = 'stwp'
    set ib_itemName[102] = "回城卷轴"
    set ib_itemCustom[102] = 0
    set ib_itemNameGbk[102] = "�سǾ���"
    set ib_itemList[103] = 'wneg'
    set ib_itemName[103] = "否决权杖"
    set ib_itemCustom[103] = 0
    set ib_itemNameGbk[103] = "���Ȩ��"
    set ib_itemList[104] = 'sneg'
    set ib_itemName[104] = "否决权杖"
    set ib_itemCustom[104] = 0
    set ib_itemNameGbk[104] = "���Ȩ��"
    set ib_itemList[105] = 'wneu'
    set ib_itemName[105] = "中和权杖"
    set ib_itemCustom[105] = 0
    set ib_itemNameGbk[105] = "�к�Ȩ��"
    set ib_itemList[106] = 'shea'
    set ib_itemName[106] = "医疗卷轴"
    set ib_itemCustom[106] = 0
    set ib_itemNameGbk[106] = "ҽ�ƾ���"
    set ib_itemList[107] = 'sman'
    set ib_itemName[107] = "魔法卷轴"
    set ib_itemCustom[107] = 0
    set ib_itemNameGbk[107] = "ħ������"
    set ib_itemList[108] = 'rej1'
    set ib_itemName[108] = "小型恢复药水"
    set ib_itemCustom[108] = 0
    set ib_itemNameGbk[108] = "С�ͻָ�ҩˮ"
    set ib_itemList[109] = 'pspd'
    set ib_itemName[109] = "速度药水"
    set ib_itemCustom[109] = 0
    set ib_itemNameGbk[109] = "�ٶ�ҩˮ"
    set ib_itemList[110] = 'dust'
    set ib_itemName[110] = "尘土之影"
    set ib_itemCustom[110] = 0
    set ib_itemNameGbk[110] = "����֮Ӱ"
    set ib_itemList[111] = 'ram1'
    set ib_itemName[111] = "大魔法师指环"
    set ib_itemCustom[111] = 0
    set ib_itemNameGbk[111] = "��ħ��ʦָ��"
    set ib_itemList[112] = 'pinv'
    set ib_itemName[112] = "隐形药水"
    set ib_itemCustom[112] = 0
    set ib_itemNameGbk[112] = "����ҩˮ"
    set ib_itemList[113] = 'phea'
    set ib_itemName[113] = "生命药水"
    set ib_itemCustom[113] = 0
    set ib_itemNameGbk[113] = "����ҩˮ"
    set ib_itemList[114] = 'pman'
    set ib_itemName[114] = "魔法药水"
    set ib_itemCustom[114] = 0
    set ib_itemNameGbk[114] = "ħ��ҩˮ"
    set ib_itemList[115] = 'spro'
    set ib_itemName[115] = "守护卷轴"
    set ib_itemCustom[115] = 0
    set ib_itemNameGbk[115] = "�ػ�����"
    set ib_itemList[116] = 'hslv'
    set ib_itemName[116] = "医疗剂"
    set ib_itemCustom[116] = 0
    set ib_itemNameGbk[116] = "ҽ�Ƽ�"
    set ib_itemList[117] = 'moon'
    set ib_itemName[117] = "月亮石"
    set ib_itemCustom[117] = 0
    set ib_itemNameGbk[117] = "����ʯ"
    set ib_itemList[118] = 'shas'
    set ib_itemName[118] = "速度卷轴"
    set ib_itemCustom[118] = 0
    set ib_itemNameGbk[118] = "�ٶȾ���"
    set ib_itemList[119] = 'skul'
    set ib_itemName[119] = "献祭头骨"
    set ib_itemCustom[119] = 0
    set ib_itemNameGbk[119] = "�׼�ͷ��"
    set ib_itemList[120] = 'mcri'
    set ib_itemName[120] = "机械类的小玩艺"
    set ib_itemCustom[120] = 0
    set ib_itemNameGbk[120] = "��е���С����"
    set ib_itemList[121] = 'rnec'
    set ib_itemName[121] = "巫术妖棍"
    set ib_itemCustom[121] = 0
    set ib_itemNameGbk[121] = "��������"
    set ib_itemList[122] = 'tsct'
    set ib_itemName[122] = "象牙塔"
    set ib_itemCustom[122] = 0
    set ib_itemNameGbk[122] = "������"
    set ib_itemList[123] = 'azhr'
    set ib_itemName[123] = "埃苏尼之心"
    set ib_itemCustom[123] = 0
    set ib_itemNameGbk[123] = "������֮��"
    set ib_itemList[124] = 'bzbe'
    set ib_itemName[124] = "空瓶"
    set ib_itemCustom[124] = 0
    set ib_itemNameGbk[124] = "��ƿ"
    set ib_itemList[125] = 'bzbf'
    set ib_itemName[125] = "盛满泉水的瓶子"
    set ib_itemCustom[125] = 0
    set ib_itemNameGbk[125] = "ʢ��Ȫˮ��ƿ��"
    set ib_itemList[126] = 'ches'
    set ib_itemName[126] = "奶酪"
    set ib_itemCustom[126] = 0
    set ib_itemNameGbk[126] = "����"
    set ib_itemList[127] = 'cnhn'
    set ib_itemName[127] = "赛纳留斯的号角"
    set ib_itemCustom[127] = 0
    set ib_itemNameGbk[127] = "������˹�ĺŽ�"
    set ib_itemList[128] = 'glsk'
    set ib_itemName[128] = "古尔丹之颅"
    set ib_itemCustom[128] = 0
    set ib_itemNameGbk[128] = "�Ŷ���֮­"
    set ib_itemList[129] = 'gopr'
    set ib_itemName[129] = "净化浮雕"
    set ib_itemCustom[129] = 0
    set ib_itemNameGbk[129] = "��������"
    set ib_itemList[130] = 'k3m1'
    set ib_itemName[130] = "月亮水晶"
    set ib_itemCustom[130] = 0
    set ib_itemNameGbk[130] = "����ˮ��"
    set ib_itemList[131] = 'k3m2'
    set ib_itemName[131] = "三月之钥的另外一个部分"
    set ib_itemCustom[131] = 0
    set ib_itemNameGbk[131] = "����֮Կ������һ������"
    set ib_itemList[132] = 'k3m3'
    set ib_itemName[132] = "三月之钥"
    set ib_itemCustom[132] = 0
    set ib_itemNameGbk[132] = "����֮Կ"
    set ib_itemList[133] = 'ktrm'
    set ib_itemName[133] = "泰瑞纳斯国王的骨灰瓮"
    set ib_itemCustom[133] = 0
    set ib_itemNameGbk[133] = "̩����˹�����Ĺǻ���"
    set ib_itemList[134] = 'kybl'
    set ib_itemName[134] = "鲜血钥匙"
    set ib_itemCustom[134] = 0
    set ib_itemNameGbk[134] = "��ѪԿ��"
    set ib_itemList[135] = 'kygh'
    set ib_itemName[135] = "魔鬼钥匙"
    set ib_itemCustom[135] = 0
    set ib_itemNameGbk[135] = "ħ��Կ��"
    set ib_itemList[136] = 'kymn'
    set ib_itemName[136] = "月之钥匙"
    set ib_itemCustom[136] = 0
    set ib_itemNameGbk[136] = "��֮Կ��"
    set ib_itemList[137] = 'kysn'
    set ib_itemName[137] = "太阳钥匙"
    set ib_itemCustom[137] = 0
    set ib_itemNameGbk[137] = "̫��Կ��"
    set ib_itemList[138] = 'ledg'
    set ib_itemName[138] = "吉拉德的帐本"
    set ib_itemCustom[138] = 0
    set ib_itemNameGbk[138] = "�����µ��ʱ�"
    set ib_itemList[139] = 'phlt'
    set ib_itemName[139] = "李维特"
    set ib_itemCustom[139] = 0
    set ib_itemNameGbk[139] = "��ά��"
    set ib_itemList[140] = 'sehr'
    set ib_itemName[140] = "赛瑞诺克斯之心"
    set ib_itemCustom[140] = 0
    set ib_itemNameGbk[140] = "����ŵ��˹֮��"
    set ib_itemList[141] = 'engs'
    set ib_itemName[141] = "魔法宝石"
    set ib_itemCustom[141] = 0
    set ib_itemNameGbk[141] = "ħ����ʯ"
    set ib_itemList[142] = 'sorf'
    set ib_itemName[142] = "影子之球碎片"
    set ib_itemCustom[142] = 0
    set ib_itemNameGbk[142] = "Ӱ��֮����Ƭ"
    set ib_itemList[143] = 'gmfr'
    set ib_itemName[143] = "宝石碎片"
    set ib_itemCustom[143] = 0
    set ib_itemNameGbk[143] = "��ʯ��Ƭ"
    set ib_itemList[144] = 'jpnt'
    set ib_itemName[144] = "给吉安娜?普罗德摩尔的便条"
    set ib_itemCustom[144] = 0
    set ib_itemNameGbk[144] = "��������?���޵�Ħ���ı���"
    set ib_itemList[145] = 'shwd'
    set ib_itemName[145] = "荧光草"
    set ib_itemCustom[145] = 0
    set ib_itemNameGbk[145] = "ӫ���"
    set ib_itemList[146] = 'skrt'
    set ib_itemName[146] = "骸骨宝物"
    set ib_itemCustom[146] = 0
    set ib_itemNameGbk[146] = "���Ǳ���"
    set ib_itemList[147] = 'thle'
    set ib_itemName[147] = "雷霆蜥蜴之蛋"
    set ib_itemCustom[147] = 0
    set ib_itemNameGbk[147] = "��������֮��"
    set ib_itemList[148] = 'sclp'
    set ib_itemName[148] = "秘密关卡激活"
    set ib_itemCustom[148] = 0
    set ib_itemNameGbk[148] = "���ܹؿ�����"
    set ib_itemList[149] = 'wtlg'
    set ib_itemName[149] = "怀特之腿"
    set ib_itemCustom[149] = 0
    set ib_itemNameGbk[149] = "����֮��"
    set ib_itemList[150] = 'wolg'
    set ib_itemName[150] = "怀特的另一条腿"
    set ib_itemCustom[150] = 0
    set ib_itemNameGbk[150] = "���ص���һ����"
    set ib_itemList[151] = 'mgtk'
    set ib_itemName[151] = "魔法钥匙串"
    set ib_itemCustom[151] = 0
    set ib_itemNameGbk[151] = "ħ��Կ�״�"
    set ib_itemList[152] = 'mort'
    set ib_itemName[152] = "莫哥林的报告"
    set ib_itemCustom[152] = 0
    set ib_itemNameGbk[152] = "Ī���ֵı���"
    set ib_itemList[153] = 'dphe'
    set ib_itemName[153] = "雷霆凤凰蛋"
    set ib_itemCustom[153] = 0
    set ib_itemNameGbk[153] = "������˵�"
    set ib_itemList[154] = 'dkfw'
    set ib_itemName[154] = "雷霆水桶"
    set ib_itemCustom[154] = 0
    set ib_itemNameGbk[154] = "����ˮͰ"
    set ib_itemList[155] = 'dthb'
    set ib_itemName[155] = "雷电花芯"
    set ib_itemCustom[155] = 0
    set ib_itemNameGbk[155] = "�׵绨о"
    set ib_itemList[156] = 'fgun'
    set ib_itemName[156] = "信号枪"
    set ib_itemCustom[156] = 0
    set ib_itemNameGbk[156] = "�ź�ǹ"
    set ib_itemList[157] = 'lure'
    set ib_itemName[157] = "怪兽诱捕守卫"
    set ib_itemCustom[157] = 0
    set ib_itemNameGbk[157] = "�����ղ�����"
    set ib_itemList[158] = 'olig'
    set ib_itemName[158] = "闪电之球"
    set ib_itemCustom[158] = 0
    set ib_itemNameGbk[158] = "����֮��"
    set ib_itemList[159] = 'amrc'
    set ib_itemName[159] = "召唤护身符"
    set ib_itemCustom[159] = 0
    set ib_itemNameGbk[159] = "�ٻ�������"
endfunction
function IB_Fill2 takes nothing returns nothing
    set ib_itemList[160] = 'ccmd'
    set ib_itemName[160] = "统治权杖"
    set ib_itemCustom[160] = 0
    set ib_itemNameGbk[160] = "ͳ��Ȩ��"
    set ib_itemList[161] = 'flag'
    set ib_itemName[161] = "人族旗帜"
    set ib_itemCustom[161] = 0
    set ib_itemNameGbk[161] = "��������"
    set ib_itemList[162] = 'gobm'
    set ib_itemName[162] = "地精地雷"
    set ib_itemCustom[162] = 0
    set ib_itemNameGbk[162] = "�ؾ�����"
    set ib_itemList[163] = 'gsou'
    set ib_itemName[163] = "灵魂宝石"
    set ib_itemCustom[163] = 0
    set ib_itemNameGbk[163] = "��걦ʯ"
    set ib_itemList[164] = 'nflg'
    set ib_itemName[164] = "暗夜精灵族旗帜"
    set ib_itemCustom[164] = 0
    set ib_itemNameGbk[164] = "��ҹ����������"
    set ib_itemList[165] = 'nspi'
    set ib_itemName[165] = "魔法免疫项链"
    set ib_itemCustom[165] = 0
    set ib_itemNameGbk[165] = "ħ����������"
    set ib_itemList[166] = 'oflg'
    set ib_itemName[166] = "兽族旗帜"
    set ib_itemCustom[166] = 0
    set ib_itemNameGbk[166] = "��������"
    set ib_itemList[167] = 'pams'
    set ib_itemName[167] = "抗体药水"
    set ib_itemCustom[167] = 0
    set ib_itemNameGbk[167] = "����ҩˮ"
    set ib_itemList[168] = 'pgin'
    set ib_itemName[168] = "大隐形药水"
    set ib_itemCustom[168] = 0
    set ib_itemNameGbk[168] = "������ҩˮ"
    set ib_itemList[169] = 'rat3'
    set ib_itemName[169] = "攻击之爪 +3"
    set ib_itemCustom[169] = 0
    set ib_itemNameGbk[169] = "����֮צ +3"
    set ib_itemList[170] = 'rde0'
    set ib_itemName[170] = "守护指环 +1"
    set ib_itemCustom[170] = 0
    set ib_itemNameGbk[170] = "�ػ�ָ�� +1"
    set ib_itemList[171] = 'rnsp'
    set ib_itemName[171] = "优越之戒"
    set ib_itemCustom[171] = 0
    set ib_itemNameGbk[171] = "��Խ֮��"
    set ib_itemList[172] = 'soul'
    set ib_itemName[172] = "灵魂"
    set ib_itemCustom[172] = 0
    set ib_itemNameGbk[172] = "���"
    set ib_itemList[173] = 'tels'
    set ib_itemName[173] = "地精夜视镜"
    set ib_itemCustom[173] = 0
    set ib_itemNameGbk[173] = "�ؾ�ҹ�Ӿ�"
    set ib_itemList[174] = 'tgxp'
    set ib_itemName[174] = "超级经验之书"
    set ib_itemCustom[174] = 0
    set ib_itemNameGbk[174] = "��������֮��"
    set ib_itemList[175] = 'uflg'
    set ib_itemName[175] = "不死族旗帜"
    set ib_itemCustom[175] = 0
    set ib_itemNameGbk[175] = "����������"
    set ib_itemList[176] = 'anfg'
    set ib_itemName[176] = "远古雕像"
    set ib_itemCustom[176] = 0
    set ib_itemNameGbk[176] = "Զ�ŵ���"
    set ib_itemList[177] = 'brag'
    set ib_itemName[177] = "敏捷腰带"
    set ib_itemCustom[177] = 0
    set ib_itemNameGbk[177] = "��������"
    set ib_itemList[178] = 'drph'
    set ib_itemName[178] = "德鲁伊布袋"
    set ib_itemCustom[178] = 0
    set ib_itemNameGbk[178] = "��³������"
    set ib_itemList[179] = 'iwbr'
    set ib_itemName[179] = "铁树枝干"
    set ib_itemCustom[179] = 0
    set ib_itemNameGbk[179] = "����֦��"
    set ib_itemList[180] = 'jdrn'
    set ib_itemName[180] = "灵巧指环"
    set ib_itemCustom[180] = 0
    set ib_itemNameGbk[180] = "����ָ��"
    set ib_itemList[181] = 'lnrn'
    set ib_itemName[181] = "雄狮之戒"
    set ib_itemCustom[181] = 0
    set ib_itemNameGbk[181] = "��ʨ֮��"
    set ib_itemList[182] = 'mlst'
    set ib_itemName[182] = "力量之锤"
    set ib_itemCustom[182] = 0
    set ib_itemNameGbk[182] = "����֮��"
    set ib_itemList[183] = 'oslo'
    set ib_itemName[183] = "减速之球"
    set ib_itemCustom[183] = 0
    set ib_itemNameGbk[183] = "����֮��"
    set ib_itemList[184] = 'sbok'
    set ib_itemName[184] = "魔法书"
    set ib_itemCustom[184] = 0
    set ib_itemNameGbk[184] = "ħ����"
    set ib_itemList[185] = 'sksh'
    set ib_itemName[185] = "防护面具"
    set ib_itemCustom[185] = 0
    set ib_itemNameGbk[185] = "�������"
    set ib_itemList[186] = 'sprn'
    set ib_itemName[186] = "蜘蛛戒指"
    set ib_itemCustom[186] = 0
    set ib_itemNameGbk[186] = "֩���ָ"
    set ib_itemList[187] = 'tmmt'
    set ib_itemName[187] = "力量图腾"
    set ib_itemCustom[187] = 0
    set ib_itemNameGbk[187] = "����ͼ��"
    set ib_itemList[188] = 'vddl'
    set ib_itemName[188] = "巫毒玩偶"
    set ib_itemCustom[188] = 0
    set ib_itemNameGbk[188] = "�׶���ż"
    set ib_itemList[189] = 'spre'
    set ib_itemName[189] = "保存权杖"
    set ib_itemCustom[189] = 0
    set ib_itemNameGbk[189] = "����Ȩ��"
    set ib_itemList[190] = 'sfog'
    set ib_itemName[190] = "乌云号角"
    set ib_itemCustom[190] = 0
    set ib_itemNameGbk[190] = "���ƺŽ�"
    set ib_itemList[191] = 'sor1'
    set ib_itemName[191] = "影子之球 +1"
    set ib_itemCustom[191] = 0
    set ib_itemNameGbk[191] = "Ӱ��֮�� +1"
    set ib_itemList[192] = 'sor2'
    set ib_itemName[192] = "影子之球 +2"
    set ib_itemCustom[192] = 0
    set ib_itemNameGbk[192] = "Ӱ��֮�� +2"
    set ib_itemList[193] = 'sor3'
    set ib_itemName[193] = "影子之球 +3"
    set ib_itemCustom[193] = 0
    set ib_itemNameGbk[193] = "Ӱ��֮�� +3"
    set ib_itemList[194] = 'sor4'
    set ib_itemName[194] = "影子之球 +4"
    set ib_itemCustom[194] = 0
    set ib_itemNameGbk[194] = "Ӱ��֮�� +4"
    set ib_itemList[195] = 'sor5'
    set ib_itemName[195] = "影子之球 +5"
    set ib_itemCustom[195] = 0
    set ib_itemNameGbk[195] = "Ӱ��֮�� +5"
    set ib_itemList[196] = 'sor6'
    set ib_itemName[196] = "影子之球 +6"
    set ib_itemCustom[196] = 0
    set ib_itemNameGbk[196] = "Ӱ��֮�� +6"
    set ib_itemList[197] = 'sor7'
    set ib_itemName[197] = "影子之球 +7"
    set ib_itemCustom[197] = 0
    set ib_itemNameGbk[197] = "Ӱ��֮�� +7"
    set ib_itemList[198] = 'sor8'
    set ib_itemName[198] = "影子之球 +8"
    set ib_itemCustom[198] = 0
    set ib_itemNameGbk[198] = "Ӱ��֮�� +8"
    set ib_itemList[199] = 'sor9'
    set ib_itemName[199] = "影子之球 +9"
    set ib_itemCustom[199] = 0
    set ib_itemNameGbk[199] = "Ӱ��֮�� +9"
    set ib_itemList[200] = 'sora'
    set ib_itemName[200] = "影子之球 +10"
    set ib_itemCustom[200] = 0
    set ib_itemNameGbk[200] = "Ӱ��֮�� +10"
    set ib_itemList[201] = 'fwss'
    set ib_itemName[201] = "冰霜巨龙头骨护盾"
    set ib_itemCustom[201] = 0
    set ib_itemNameGbk[201] = "��˪����ͷ�ǻ���"
    set ib_itemList[202] = 'shtm'
    set ib_itemName[202] = "萨满图腾"
    set ib_itemCustom[202] = 0
    set ib_itemNameGbk[202] = "����ͼ��"
    set ib_itemList[203] = 'esaz'
    set ib_itemName[203] = "埃苏尼之精髓"
    set ib_itemCustom[203] = 0
    set ib_itemNameGbk[203] = "������֮����"
    set ib_itemList[204] = 'btst'
    set ib_itemName[204] = "战斗标准"
    set ib_itemCustom[204] = 0
    set ib_itemNameGbk[204] = "ս����׼"
    set ib_itemList[205] = 'tbsm'
    set ib_itemName[205] = "微型铁匠铺"
    set ib_itemCustom[205] = 0
    set ib_itemNameGbk[205] = "΢��������"
    set ib_itemList[206] = 'tfar'
    set ib_itemName[206] = "微型农场"
    set ib_itemCustom[206] = 0
    set ib_itemNameGbk[206] = "΢��ũ��"
    set ib_itemList[207] = 'tlum'
    set ib_itemName[207] = "微型伐木场"
    set ib_itemCustom[207] = 0
    set ib_itemNameGbk[207] = "΢�ͷ�ľ��"
    set ib_itemList[208] = 'tbar'
    set ib_itemName[208] = "微型兵营"
    set ib_itemCustom[208] = 0
    set ib_itemNameGbk[208] = "΢�ͱ�Ӫ"
    set ib_itemList[209] = 'tbak'
    set ib_itemName[209] = "微型国王祭坛"
    set ib_itemCustom[209] = 0
    set ib_itemNameGbk[209] = "΢�͹�����̳"
    set ib_itemList[210] = 'gldo'
    set ib_itemName[210] = "基尔加丹之球"
    set ib_itemCustom[210] = 0
    set ib_itemNameGbk[210] = "�����ӵ�֮��"
    set ib_itemList[211] = 'stre'
    set ib_itemName[211] = "鼓舞权杖"
    set ib_itemCustom[211] = 0
    set ib_itemNameGbk[211] = "����Ȩ��"
    set ib_itemList[212] = 'horl'
    set ib_itemName[212] = "稀有神器"
    set ib_itemCustom[212] = 0
    set ib_itemNameGbk[212] = "ϡ������"
    set ib_itemList[213] = 'hbth'
    set ib_itemName[213] = "战舰之舵"
    set ib_itemCustom[213] = 0
    set ib_itemNameGbk[213] = "ս��֮��"
    set ib_itemList[214] = 'blba'
    set ib_itemName[214] = "剑刃护甲"
    set ib_itemCustom[214] = 0
    set ib_itemNameGbk[214] = "���л���"
    set ib_itemList[215] = 'rugt'
    set ib_itemName[215] = "神秘手套"
    set ib_itemCustom[215] = 0
    set ib_itemNameGbk[215] = "��������"
    set ib_itemList[216] = 'frhg'
    set ib_itemName[216] = "火焰手套"
    set ib_itemCustom[216] = 0
    set ib_itemNameGbk[216] = "��������"
    set ib_itemList[217] = 'gvsm'
    set ib_itemName[217] = "法术大师手套"
    set ib_itemCustom[217] = 0
    set ib_itemNameGbk[217] = "������ʦ����"
    set ib_itemList[218] = 'crdt'
    set ib_itemName[218] = "死亡领主皇冠"
    set ib_itemCustom[218] = 0
    set ib_itemNameGbk[218] = "���������ʹ�"
    set ib_itemList[219] = 'arsc'
    set ib_itemName[219] = "神秘卷轴"
    set ib_itemCustom[219] = 0
    set ib_itemNameGbk[219] = "���ؾ���"
    set ib_itemList[220] = 'scul'
    set ib_itemName[220] = "邪恶军团卷轴"
    set ib_itemCustom[220] = 0
    set ib_itemNameGbk[220] = "а����ž���"
    set ib_itemList[221] = 'tmsc'
    set ib_itemName[221] = "牺牲之书"
    set ib_itemCustom[221] = 0
    set ib_itemNameGbk[221] = "����֮��"
    set ib_itemList[222] = 'dtsb'
    set ib_itemName[222] = "德雷克萨尔魔法书"
    set ib_itemCustom[222] = 0
    set ib_itemNameGbk[222] = "���׿�����ħ����"
    set ib_itemList[223] = 'grsl'
    set ib_itemName[223] = "灵魂宝物"
    set ib_itemCustom[223] = 0
    set ib_itemNameGbk[223] = "��걦��"
    set ib_itemList[224] = 'arsh'
    set ib_itemName[224] = "芒硝护盾"
    set ib_itemCustom[224] = 0
    set ib_itemNameGbk[224] = "â������"
    set ib_itemList[225] = 'shdt'
    set ib_itemName[225] = "死亡领主护盾"
    set ib_itemCustom[225] = 0
    set ib_itemNameGbk[225] = "������������"
    set ib_itemList[226] = 'shhn'
    set ib_itemName[226] = "荣誉护盾"
    set ib_itemCustom[226] = 0
    set ib_itemNameGbk[226] = "��������"
    set ib_itemList[227] = 'shen'
    set ib_itemName[227] = "施魔护盾"
    set ib_itemCustom[227] = 0
    set ib_itemNameGbk[227] = "ʩħ����"
    set ib_itemList[228] = 'thdm'
    set ib_itemName[228] = "雷霆蜥蜴钻石"
    set ib_itemCustom[228] = 0
    set ib_itemNameGbk[228] = "����������ʯ"
    set ib_itemList[229] = 'stpg'
    set ib_itemName[229] = "时钟企鹅"
    set ib_itemCustom[229] = 0
    set ib_itemNameGbk[229] = "ʱ�����"
    set ib_itemList[230] = 'shrs'
    set ib_itemName[230] = "烤肉"
    set ib_itemCustom[230] = 0
    set ib_itemNameGbk[230] = "����"
    set ib_itemList[231] = 'bfhr'
    set ib_itemName[231] = "血羽之心"
    set ib_itemCustom[231] = 0
    set ib_itemNameGbk[231] = "Ѫ��֮��"
    set ib_itemList[232] = 'cosl'
    set ib_itemName[232] = "灵魂之球"
    set ib_itemCustom[232] = 0
    set ib_itemNameGbk[232] = "���֮��"
    set ib_itemList[233] = 'shcw'
    set ib_itemName[233] = "萨满利爪"
    set ib_itemCustom[233] = 0
    set ib_itemNameGbk[233] = "������צ"
    set ib_itemList[234] = 'srbd'
    set ib_itemName[234] = "灼热之刀"
    set ib_itemCustom[234] = 0
    set ib_itemNameGbk[234] = "����֮��"
    set ib_itemList[235] = 'frgd'
    set ib_itemName[235] = "霜冻守卫"
    set ib_itemCustom[235] = 0
    set ib_itemNameGbk[235] = "˪������"
    set ib_itemList[236] = 'envl'
    set ib_itemName[236] = "魔法小瓶"
    set ib_itemCustom[236] = 0
    set ib_itemNameGbk[236] = "ħ��Сƿ"
    set ib_itemList[237] = 'rump'
    set ib_itemName[237] = "生锈的矿铲"
    set ib_itemCustom[237] = 0
    set ib_itemNameGbk[237] = "����Ŀ��"
    set ib_itemList[238] = 'srtl'
    set ib_itemName[238] = "瑟拉思尔"
    set ib_itemCustom[238] = 0
    set ib_itemNameGbk[238] = "ɪ��˼��"
    set ib_itemList[239] = 'stwa'
    set ib_itemName[239] = "战斧"
    set ib_itemCustom[239] = 0
    set ib_itemNameGbk[239] = "ս��"
endfunction
function IB_Fill3 takes nothing returns nothing
    set ib_itemList[240] = 'klmm'
    set ib_itemName[240] = "远古战斧"
    set ib_itemCustom[240] = 0
    set ib_itemNameGbk[240] = "Զ��ս��"
    set ib_itemList[241] = 'rots'
    set ib_itemName[241] = "海之权杖"
    set ib_itemCustom[241] = 0
    set ib_itemNameGbk[241] = "��֮Ȩ��"
    set ib_itemList[242] = 'axas'
    set ib_itemName[242] = "先祖权杖"
    set ib_itemCustom[242] = 0
    set ib_itemNameGbk[242] = "����Ȩ��"
    set ib_itemList[243] = 'mnsf'
    set ib_itemName[243] = "心灵权杖"
    set ib_itemCustom[243] = 0
    set ib_itemNameGbk[243] = "����Ȩ��"
    set ib_itemList[244] = 'schl'
    set ib_itemName[244] = "医疗权杖"
    set ib_itemCustom[244] = 0
    set ib_itemNameGbk[244] = "ҽ��Ȩ��"
    set ib_itemList[245] = 'asbl'
    set ib_itemName[245] = "刺客佩刀"
    set ib_itemCustom[245] = 0
    set ib_itemNameGbk[245] = "�̿��嵶"
    set ib_itemList[246] = 'kgal'
    set ib_itemName[246] = "麦酒桶"
    set ib_itemCustom[246] = 0
    set ib_itemNameGbk[246] = "���Ͱ"
    set ib_itemList[247] = 'gold'
    set ib_itemName[247] = "金币"
    set ib_itemCustom[247] = 0
    set ib_itemNameGbk[247] = "���"
    set ib_itemList[248] = 'lmbr'
    set ib_itemName[248] = "木材堆"
    set ib_itemCustom[248] = 0
    set ib_itemNameGbk[248] = "ľ�Ķ�"
    set ib_itemList[249] = 'gfor'
    set ib_itemName[249] = "防御浮雕"
    set ib_itemCustom[249] = 0
    set ib_itemNameGbk[249] = "��������"
    set ib_itemList[250] = 'guvi'
    set ib_itemName[250] = "夜视浮雕"
    set ib_itemCustom[250] = 0
    set ib_itemNameGbk[250] = "ҹ�Ӹ���"
    set ib_itemList[251] = 'rspl'
    set ib_itemName[251] = "灵魂锁链神符"
    set ib_itemCustom[251] = 0
    set ib_itemNameGbk[251] = "����������"
    set ib_itemList[252] = 'rre1'
    set ib_itemName[252] = "小型复活神符"
    set ib_itemCustom[252] = 0
    set ib_itemNameGbk[252] = "С�͸������"
    set ib_itemList[253] = 'rre2'
    set ib_itemName[253] = "大型复活神符"
    set ib_itemCustom[253] = 0
    set ib_itemNameGbk[253] = "���͸������"
    set ib_itemList[254] = 'gomn'
    set ib_itemName[254] = "全知浮雕"
    set ib_itemCustom[254] = 0
    set ib_itemNameGbk[254] = "ȫ֪����"
    set ib_itemList[255] = 'rsps'
    set ib_itemName[255] = "护盾神符"
    set ib_itemCustom[255] = 0
    set ib_itemNameGbk[255] = "�������"
    set ib_itemList[256] = 'rspd'
    set ib_itemName[256] = "速度神符"
    set ib_itemCustom[256] = 0
    set ib_itemNameGbk[256] = "�ٶ����"
    set ib_itemList[257] = 'rman'
    set ib_itemName[257] = "魔法神符"
    set ib_itemCustom[257] = 0
    set ib_itemNameGbk[257] = "ħ�����"
    set ib_itemList[258] = 'rma2'
    set ib_itemName[258] = "大型魔法神符"
    set ib_itemCustom[258] = 0
    set ib_itemNameGbk[258] = "����ħ�����"
    set ib_itemList[259] = 'rres'
    set ib_itemName[259] = "恢复神符"
    set ib_itemCustom[259] = 0
    set ib_itemNameGbk[259] = "�ָ����"
    set ib_itemList[260] = 'rreb'
    set ib_itemName[260] = "重生神符"
    set ib_itemCustom[260] = 0
    set ib_itemNameGbk[260] = "�������"
    set ib_itemList[261] = 'rhe1'
    set ib_itemName[261] = "小型治疗神符"
    set ib_itemCustom[261] = 0
    set ib_itemNameGbk[261] = "С���������"
    set ib_itemList[262] = 'rhe2'
    set ib_itemName[262] = "治疗神符"
    set ib_itemCustom[262] = 0
    set ib_itemNameGbk[262] = "�������"
    set ib_itemList[263] = 'rhe3'
    set ib_itemName[263] = "大型治疗神符"
    set ib_itemCustom[263] = 0
    set ib_itemNameGbk[263] = "�����������"
    set ib_itemList[264] = 'rdis'
    set ib_itemName[264] = "驱魔神符"
    set ib_itemCustom[264] = 0
    set ib_itemNameGbk[264] = "��ħ���"
    set ib_itemList[265] = 'rwat'
    set ib_itemName[265] = "岗哨神符"
    set ib_itemCustom[265] = 0
    set ib_itemNameGbk[265] = "�������"
    set ib_itemList[266] = 'pclr'
    set ib_itemName[266] = "净化药水"
    set ib_itemCustom[266] = 0
    set ib_itemNameGbk[266] = "����ҩˮ"
    set ib_itemList[267] = 'plcl'
    set ib_itemName[267] = "小净化药水"
    set ib_itemCustom[267] = 0
    set ib_itemNameGbk[267] = "С����ҩˮ"
    set ib_itemList[268] = 'silk'
    set ib_itemName[268] = "蜘蛛丝饰针"
    set ib_itemCustom[268] = 0
    set ib_itemNameGbk[268] = "֩��˿����"
    set ib_itemList[269] = 'vamp'
    set ib_itemName[269] = "吸血药水"
    set ib_itemCustom[269] = 0
    set ib_itemNameGbk[269] = "��Ѫҩˮ"
    set ib_itemList[270] = 'sreg'
    set ib_itemName[270] = "恢复卷轴"
    set ib_itemCustom[270] = 0
    set ib_itemNameGbk[270] = "�ָ�����"
    set ib_itemList[271] = 'ssan'
    set ib_itemName[271] = "避难权杖"
    set ib_itemCustom[271] = 0
    set ib_itemNameGbk[271] = "����Ȩ��"
    set ib_itemList[272] = 'tcas'
    set ib_itemName[272] = "小城堡"
    set ib_itemCustom[272] = 0
    set ib_itemNameGbk[272] = "С�Ǳ�"
    set ib_itemList[273] = 'RStl'
    set ib_itemName[273] = ""
    set ib_itemCustom[273] = 1
    set ib_itemNameGbk[273] = ""
    set ib_itemList[274] = 'RoSt'
    set ib_itemName[274] = ""
    set ib_itemCustom[274] = 1
    set ib_itemNameGbk[274] = ""
    set ib_itemList[275] = 'CStl'
    set ib_itemName[275] = ""
    set ib_itemCustom[275] = 1
    set ib_itemNameGbk[275] = ""
    set ib_itemList[276] = 'CrSt'
    set ib_itemName[276] = ""
    set ib_itemCustom[276] = 1
    set ib_itemNameGbk[276] = ""
    set ib_itemList[277] = 'Cchn'
    set ib_itemName[277] = ""
    set ib_itemCustom[277] = 1
    set ib_itemNameGbk[277] = ""
    set ib_itemList[278] = 'Cpck'
    set ib_itemName[278] = ""
    set ib_itemCustom[278] = 1
    set ib_itemNameGbk[278] = ""
    set ib_itemList[279] = 'Cgnt'
    set ib_itemName[279] = ""
    set ib_itemCustom[279] = 1
    set ib_itemNameGbk[279] = ""
    set ib_itemList[280] = 'Caxe'
    set ib_itemName[280] = ""
    set ib_itemCustom[280] = 1
    set ib_itemNameGbk[280] = ""
    set ib_itemList[281] = 'Csmb'
    set ib_itemName[281] = ""
    set ib_itemCustom[281] = 1
    set ib_itemNameGbk[281] = ""
    set ib_itemList[282] = 'Cban'
    set ib_itemName[282] = ""
    set ib_itemCustom[282] = 1
    set ib_itemNameGbk[282] = ""
    set ib_itemList[283] = 'CrnR'
    set ib_itemName[283] = ""
    set ib_itemCustom[283] = 1
    set ib_itemNameGbk[283] = ""
    set ib_itemList[284] = 'CamV'
    set ib_itemName[284] = ""
    set ib_itemCustom[284] = 1
    set ib_itemNameGbk[284] = ""
    set ib_itemList[285] = 'Cbck'
    set ib_itemName[285] = ""
    set ib_itemCustom[285] = 1
    set ib_itemNameGbk[285] = ""
    set ib_itemList[286] = 'Cshs'
    set ib_itemName[286] = ""
    set ib_itemCustom[286] = 1
    set ib_itemNameGbk[286] = ""
    set ib_itemList[287] = 'Cvst'
    set ib_itemName[287] = ""
    set ib_itemCustom[287] = 1
    set ib_itemNameGbk[287] = ""
    set ib_itemList[288] = 'Clmw'
    set ib_itemName[288] = ""
    set ib_itemCustom[288] = 1
    set ib_itemNameGbk[288] = ""
    set ib_itemList[289] = 'Urwv'
    set ib_itemName[289] = ""
    set ib_itemCustom[289] = 1
    set ib_itemNameGbk[289] = ""
    set ib_itemList[290] = 'Cwtb'
    set ib_itemName[290] = ""
    set ib_itemCustom[290] = 1
    set ib_itemNameGbk[290] = ""
    set ib_itemList[291] = 'Uwba'
    set ib_itemName[291] = ""
    set ib_itemCustom[291] = 1
    set ib_itemNameGbk[291] = ""
    set ib_itemList[292] = 'Rsst'
    set ib_itemName[292] = ""
    set ib_itemCustom[292] = 1
    set ib_itemNameGbk[292] = ""
    set ib_itemList[293] = 'Ushc'
    set ib_itemName[293] = ""
    set ib_itemCustom[293] = 1
    set ib_itemNameGbk[293] = ""
    set ib_itemList[294] = 'Ckoa'
    set ib_itemName[294] = ""
    set ib_itemCustom[294] = 1
    set ib_itemNameGbk[294] = ""
    set ib_itemList[295] = 'Ubvm'
    set ib_itemName[295] = ""
    set ib_itemCustom[295] = 1
    set ib_itemNameGbk[295] = ""
    set ib_itemList[296] = 'UpoF'
    set ib_itemName[296] = ""
    set ib_itemCustom[296] = 1
    set ib_itemNameGbk[296] = ""
    set ib_itemList[297] = 'Ucrs'
    set ib_itemName[297] = ""
    set ib_itemCustom[297] = 1
    set ib_itemNameGbk[297] = ""
    set ib_itemList[298] = 'Rsoh'
    set ib_itemName[298] = ""
    set ib_itemCustom[298] = 1
    set ib_itemNameGbk[298] = ""
    set ib_itemList[299] = 'Usng'
    set ib_itemName[299] = ""
    set ib_itemCustom[299] = 1
    set ib_itemNameGbk[299] = ""
    set ib_itemList[300] = 'Crfa'
    set ib_itemName[300] = ""
    set ib_itemCustom[300] = 1
    set ib_itemNameGbk[300] = ""
    set ib_itemList[301] = 'Uboh'
    set ib_itemName[301] = ""
    set ib_itemCustom[301] = 1
    set ib_itemNameGbk[301] = ""
    set ib_itemList[302] = 'Rars'
    set ib_itemName[302] = ""
    set ib_itemCustom[302] = 1
    set ib_itemNameGbk[302] = ""
    set ib_itemList[303] = 'Romb'
    set ib_itemName[303] = ""
    set ib_itemCustom[303] = 1
    set ib_itemNameGbk[303] = ""
    set ib_itemList[304] = 'Rfhg'
    set ib_itemName[304] = ""
    set ib_itemCustom[304] = 1
    set ib_itemNameGbk[304] = ""
    set ib_itemList[305] = 'Upol'
    set ib_itemName[305] = ""
    set ib_itemCustom[305] = 1
    set ib_itemNameGbk[305] = ""
    set ib_itemList[306] = 'Urrp'
    set ib_itemName[306] = ""
    set ib_itemCustom[306] = 1
    set ib_itemNameGbk[306] = ""
    set ib_itemList[307] = 'Umgr'
    set ib_itemName[307] = ""
    set ib_itemCustom[307] = 1
    set ib_itemNameGbk[307] = ""
    set ib_itemList[308] = 'Cptb'
    set ib_itemName[308] = ""
    set ib_itemCustom[308] = 1
    set ib_itemNameGbk[308] = ""
    set ib_itemList[309] = 'Udwt'
    set ib_itemName[309] = ""
    set ib_itemCustom[309] = 1
    set ib_itemNameGbk[309] = ""
    set ib_itemList[310] = 'Uhob'
    set ib_itemName[310] = ""
    set ib_itemCustom[310] = 1
    set ib_itemNameGbk[310] = ""
    set ib_itemList[311] = 'Usch'
    set ib_itemName[311] = ""
    set ib_itemCustom[311] = 1
    set ib_itemNameGbk[311] = ""
    set ib_itemList[312] = 'Rsag'
    set ib_itemName[312] = ""
    set ib_itemCustom[312] = 1
    set ib_itemNameGbk[312] = ""
    set ib_itemList[313] = 'Rsoa'
    set ib_itemName[313] = ""
    set ib_itemCustom[313] = 1
    set ib_itemNameGbk[313] = ""
    set ib_itemList[314] = 'Ucop'
    set ib_itemName[314] = ""
    set ib_itemCustom[314] = 1
    set ib_itemNameGbk[314] = ""
    set ib_itemList[315] = 'Upov'
    set ib_itemName[315] = ""
    set ib_itemCustom[315] = 1
    set ib_itemNameGbk[315] = ""
    set ib_itemList[316] = 'Urcg'
    set ib_itemName[316] = ""
    set ib_itemCustom[316] = 1
    set ib_itemNameGbk[316] = ""
    set ib_itemList[317] = 'Usrg'
    set ib_itemName[317] = ""
    set ib_itemCustom[317] = 1
    set ib_itemNameGbk[317] = ""
    set ib_itemList[318] = 'Uads'
    set ib_itemName[318] = ""
    set ib_itemCustom[318] = 1
    set ib_itemNameGbk[318] = ""
    set ib_itemList[319] = 'Utcv'
    set ib_itemName[319] = ""
    set ib_itemCustom[319] = 1
    set ib_itemNameGbk[319] = ""
endfunction
function IB_Fill4 takes nothing returns nothing
    set ib_itemList[320] = 'Rbtb'
    set ib_itemName[320] = ""
    set ib_itemCustom[320] = 1
    set ib_itemNameGbk[320] = ""
    set ib_itemList[321] = 'Ursf'
    set ib_itemName[321] = ""
    set ib_itemCustom[321] = 1
    set ib_itemNameGbk[321] = ""
    set ib_itemList[322] = 'Rthd'
    set ib_itemName[322] = ""
    set ib_itemCustom[322] = 1
    set ib_itemNameGbk[322] = ""
    set ib_itemList[323] = 'Rdtb'
    set ib_itemName[323] = ""
    set ib_itemCustom[323] = 1
    set ib_itemNameGbk[323] = ""
    set ib_itemList[324] = 'Upos'
    set ib_itemName[324] = ""
    set ib_itemCustom[324] = 1
    set ib_itemNameGbk[324] = ""
    set ib_itemList[325] = 'Croe'
    set ib_itemName[325] = ""
    set ib_itemCustom[325] = 1
    set ib_itemNameGbk[325] = ""
    set ib_itemList[326] = 'Urng'
    set ib_itemName[326] = ""
    set ib_itemCustom[326] = 1
    set ib_itemNameGbk[326] = ""
    set ib_itemList[327] = 'Rrom'
    set ib_itemName[327] = ""
    set ib_itemCustom[327] = 1
    set ib_itemNameGbk[327] = ""
    set ib_itemList[328] = 'Rans'
    set ib_itemName[328] = ""
    set ib_itemCustom[328] = 1
    set ib_itemNameGbk[328] = ""
    set ib_itemList[329] = 'Rcdl'
    set ib_itemName[329] = ""
    set ib_itemCustom[329] = 1
    set ib_itemNameGbk[329] = ""
    set ib_itemList[330] = 'Eklm'
    set ib_itemName[330] = ""
    set ib_itemCustom[330] = 1
    set ib_itemNameGbk[330] = ""
    set ib_itemList[331] = 'Cspg'
    set ib_itemName[331] = ""
    set ib_itemCustom[331] = 1
    set ib_itemNameGbk[331] = ""
    set ib_itemList[332] = 'Rshd'
    set ib_itemName[332] = ""
    set ib_itemCustom[332] = 1
    set ib_itemNameGbk[332] = ""
    set ib_itemList[333] = 'Ubbs'
    set ib_itemName[333] = ""
    set ib_itemCustom[333] = 1
    set ib_itemNameGbk[333] = ""
    set ib_itemList[334] = 'Ebsw'
    set ib_itemName[334] = ""
    set ib_itemCustom[334] = 1
    set ib_itemNameGbk[334] = ""
    set ib_itemList[335] = 'Lcfr'
    set ib_itemName[335] = ""
    set ib_itemCustom[335] = 1
    set ib_itemNameGbk[335] = ""
    set ib_itemList[336] = 'Ugoa'
    set ib_itemName[336] = ""
    set ib_itemCustom[336] = 1
    set ib_itemNameGbk[336] = ""
    set ib_itemList[337] = 'Rhcc'
    set ib_itemName[337] = ""
    set ib_itemCustom[337] = 1
    set ib_itemNameGbk[337] = ""
    set ib_itemList[338] = 'Rnck'
    set ib_itemName[338] = ""
    set ib_itemCustom[338] = 1
    set ib_itemNameGbk[338] = ""
    set ib_itemList[339] = 'Rwgs'
    set ib_itemName[339] = ""
    set ib_itemCustom[339] = 1
    set ib_itemNameGbk[339] = ""
    set ib_itemList[340] = 'Rfws'
    set ib_itemName[340] = ""
    set ib_itemCustom[340] = 1
    set ib_itemNameGbk[340] = ""
    set ib_itemList[341] = 'Eclt'
    set ib_itemName[341] = ""
    set ib_itemCustom[341] = 1
    set ib_itemNameGbk[341] = ""
    set ib_itemList[342] = 'Erbs'
    set ib_itemName[342] = ""
    set ib_itemCustom[342] = 1
    set ib_itemNameGbk[342] = ""
    set ib_itemList[343] = 'OgBS'
    set ib_itemName[343] = "战斗标准"
    set ib_itemCustom[343] = 1
    set ib_itemNameGbk[343] = "ս����׼"
    set ib_itemList[344] = 'Rdsi'
    set ib_itemName[344] = ""
    set ib_itemCustom[344] = 1
    set ib_itemNameGbk[344] = ""
    set ib_itemList[345] = 'Lkde'
    set ib_itemName[345] = ""
    set ib_itemCustom[345] = 1
    set ib_itemNameGbk[345] = ""
    set ib_itemList[346] = 'Lsrp'
    set ib_itemName[346] = ""
    set ib_itemCustom[346] = 1
    set ib_itemNameGbk[346] = ""
    set ib_itemList[347] = 'Udfs'
    set ib_itemName[347] = ""
    set ib_itemCustom[347] = 1
    set ib_itemNameGbk[347] = ""
    set ib_itemList[348] = 'Ustb'
    set ib_itemName[348] = ""
    set ib_itemCustom[348] = 1
    set ib_itemNameGbk[348] = ""
    set ib_itemList[349] = 'Uorc'
    set ib_itemName[349] = ""
    set ib_itemCustom[349] = 1
    set ib_itemNameGbk[349] = ""
    set ib_itemList[350] = 'Uwbd'
    set ib_itemName[350] = ""
    set ib_itemCustom[350] = 1
    set ib_itemNameGbk[350] = ""
    set ib_itemList[351] = 'Umbd'
    set ib_itemName[351] = ""
    set ib_itemCustom[351] = 1
    set ib_itemNameGbk[351] = ""
    set ib_itemList[352] = 'Rcol'
    set ib_itemName[352] = ""
    set ib_itemCustom[352] = 1
    set ib_itemNameGbk[352] = ""
    set ib_itemList[353] = 'Ublc'
    set ib_itemName[353] = ""
    set ib_itemCustom[353] = 1
    set ib_itemNameGbk[353] = ""
    set ib_itemList[354] = 'Umgt'
    set ib_itemName[354] = ""
    set ib_itemCustom[354] = 1
    set ib_itemNameGbk[354] = ""
    set ib_itemList[355] = 'Qbdc'
    set ib_itemName[355] = ""
    set ib_itemCustom[355] = 1
    set ib_itemNameGbk[355] = ""
    set ib_itemList[356] = 'Esrt'
    set ib_itemName[356] = ""
    set ib_itemCustom[356] = 1
    set ib_itemNameGbk[356] = ""
    set ib_itemList[357] = 'Rbog'
    set ib_itemName[357] = ""
    set ib_itemCustom[357] = 1
    set ib_itemNameGbk[357] = ""
    set ib_itemList[358] = 'Rdgm'
    set ib_itemName[358] = ""
    set ib_itemCustom[358] = 1
    set ib_itemNameGbk[358] = ""
    set ib_itemList[359] = 'Qsle'
    set ib_itemName[359] = ""
    set ib_itemCustom[359] = 1
    set ib_itemNameGbk[359] = ""
    set ib_itemList[360] = 'Qwkc'
    set ib_itemName[360] = ""
    set ib_itemCustom[360] = 1
    set ib_itemNameGbk[360] = ""
    set ib_itemList[361] = 'Rskh'
    set ib_itemName[361] = ""
    set ib_itemCustom[361] = 1
    set ib_itemNameGbk[361] = ""
    set ib_itemList[362] = 'Rssb'
    set ib_itemName[362] = ""
    set ib_itemCustom[362] = 1
    set ib_itemNameGbk[362] = ""
    set ib_itemList[363] = 'Rfgg'
    set ib_itemName[363] = ""
    set ib_itemCustom[363] = 1
    set ib_itemNameGbk[363] = ""
    set ib_itemList[364] = 'Rhap'
    set ib_itemName[364] = ""
    set ib_itemCustom[364] = 1
    set ib_itemNameGbk[364] = ""
    set ib_itemList[365] = 'Rhkt'
    set ib_itemName[365] = ""
    set ib_itemCustom[365] = 1
    set ib_itemNameGbk[365] = ""
    set ib_itemList[366] = 'Urov'
    set ib_itemName[366] = ""
    set ib_itemCustom[366] = 1
    set ib_itemNameGbk[366] = ""
    set ib_itemList[367] = 'Rwrb'
    set ib_itemName[367] = ""
    set ib_itemCustom[367] = 1
    set ib_itemNameGbk[367] = ""
    set ib_itemList[368] = 'Rswt'
    set ib_itemName[368] = ""
    set ib_itemCustom[368] = 1
    set ib_itemNameGbk[368] = ""
    set ib_itemList[369] = 'Lblr'
    set ib_itemName[369] = ""
    set ib_itemCustom[369] = 1
    set ib_itemNameGbk[369] = ""
    set ib_itemList[370] = 'Cprt'
    set ib_itemName[370] = ""
    set ib_itemCustom[370] = 1
    set ib_itemNameGbk[370] = ""
    set ib_itemList[371] = 'Rchc'
    set ib_itemName[371] = ""
    set ib_itemCustom[371] = 1
    set ib_itemNameGbk[371] = ""
    set ib_itemList[372] = 'Rpom'
    set ib_itemName[372] = ""
    set ib_itemCustom[372] = 1
    set ib_itemNameGbk[372] = ""
    set ib_itemList[373] = 'I103'
    set ib_itemName[373] = "阿克蒙德之手"
    set ib_itemCustom[373] = 1
    set ib_itemNameGbk[373] = "�����ɵ�֮��"
    set ib_itemList[374] = 'I100'
    set ib_itemName[374] = "堕落天使之翼"
    set ib_itemCustom[374] = 1
    set ib_itemNameGbk[374] = "������ʹ֮��"
    set ib_itemList[375] = 'I101'
    set ib_itemName[375] = "天使之翼"
    set ib_itemCustom[375] = 1
    set ib_itemNameGbk[375] = "��ʹ֮��"
    set ib_itemList[376] = 'I102'
    set ib_itemName[376] = "恶魔之翼"
    set ib_itemCustom[376] = 1
    set ib_itemNameGbk[376] = "��ħ֮��"
    set ib_itemList[377] = 'I104'
    set ib_itemName[377] = "星魂之力"
    set ib_itemCustom[377] = 1
    set ib_itemNameGbk[377] = "�ǻ�֮��"
    set ib_itemList[378] = 'RStl'
    set ib_itemName[378] = "rstl"
    set ib_itemCustom[378] = 1
    set ib_itemNameGbk[378] = "rstl"
    set ib_itemList[379] = 'RoSt'
    set ib_itemName[379] = "rost"
    set ib_itemCustom[379] = 1
    set ib_itemNameGbk[379] = "rost"
    set ib_itemList[380] = 'CStl'
    set ib_itemName[380] = "cstl"
    set ib_itemCustom[380] = 1
    set ib_itemNameGbk[380] = "cstl"
    set ib_itemList[381] = 'CrSt'
    set ib_itemName[381] = "crst"
    set ib_itemCustom[381] = 1
    set ib_itemNameGbk[381] = "crst"
    set ib_itemList[382] = 'Cchn'
    set ib_itemName[382] = "cchn"
    set ib_itemCustom[382] = 1
    set ib_itemNameGbk[382] = "cchn"
    set ib_itemList[383] = 'Cpck'
    set ib_itemName[383] = "cpck"
    set ib_itemCustom[383] = 1
    set ib_itemNameGbk[383] = "cpck"
    set ib_itemList[384] = 'Cgnt'
    set ib_itemName[384] = "cgnt"
    set ib_itemCustom[384] = 1
    set ib_itemNameGbk[384] = "cgnt"
    set ib_itemList[385] = 'Caxe'
    set ib_itemName[385] = "caxe"
    set ib_itemCustom[385] = 1
    set ib_itemNameGbk[385] = "caxe"
    set ib_itemList[386] = 'Csmb'
    set ib_itemName[386] = "csmb"
    set ib_itemCustom[386] = 1
    set ib_itemNameGbk[386] = "csmb"
    set ib_itemList[387] = 'Cban'
    set ib_itemName[387] = "cban"
    set ib_itemCustom[387] = 1
    set ib_itemNameGbk[387] = "cban"
    set ib_itemList[388] = 'CrnR'
    set ib_itemName[388] = "crnr"
    set ib_itemCustom[388] = 1
    set ib_itemNameGbk[388] = "crnr"
    set ib_itemList[389] = 'CamV'
    set ib_itemName[389] = "camv"
    set ib_itemCustom[389] = 1
    set ib_itemNameGbk[389] = "camv"
    set ib_itemList[390] = 'Cbck'
    set ib_itemName[390] = "cbck"
    set ib_itemCustom[390] = 1
    set ib_itemNameGbk[390] = "cbck"
    set ib_itemList[391] = 'Cshs'
    set ib_itemName[391] = "cshs"
    set ib_itemCustom[391] = 1
    set ib_itemNameGbk[391] = "cshs"
    set ib_itemList[392] = 'Cvst'
    set ib_itemName[392] = "cvst"
    set ib_itemCustom[392] = 1
    set ib_itemNameGbk[392] = "cvst"
    set ib_itemList[393] = 'Clmw'
    set ib_itemName[393] = "clmw"
    set ib_itemCustom[393] = 1
    set ib_itemNameGbk[393] = "clmw"
    set ib_itemList[394] = 'Urwv'
    set ib_itemName[394] = "urwv"
    set ib_itemCustom[394] = 1
    set ib_itemNameGbk[394] = "urwv"
    set ib_itemList[395] = 'Cwtb'
    set ib_itemName[395] = "cwtb"
    set ib_itemCustom[395] = 1
    set ib_itemNameGbk[395] = "cwtb"
    set ib_itemList[396] = 'Uwba'
    set ib_itemName[396] = "uwba"
    set ib_itemCustom[396] = 1
    set ib_itemNameGbk[396] = "uwba"
    set ib_itemList[397] = 'Rsst'
    set ib_itemName[397] = "rsst"
    set ib_itemCustom[397] = 1
    set ib_itemNameGbk[397] = "rsst"
    set ib_itemList[398] = 'Ushc'
    set ib_itemName[398] = "ushc"
    set ib_itemCustom[398] = 1
    set ib_itemNameGbk[398] = "ushc"
    set ib_itemList[399] = 'Ckoa'
    set ib_itemName[399] = "ckoa"
    set ib_itemCustom[399] = 1
    set ib_itemNameGbk[399] = "ckoa"
endfunction
function IB_Fill5 takes nothing returns nothing
    set ib_itemList[400] = 'Ubvm'
    set ib_itemName[400] = "ubvm"
    set ib_itemCustom[400] = 1
    set ib_itemNameGbk[400] = "ubvm"
    set ib_itemList[401] = 'UpoF'
    set ib_itemName[401] = "upof"
    set ib_itemCustom[401] = 1
    set ib_itemNameGbk[401] = "upof"
    set ib_itemList[402] = 'Ucrs'
    set ib_itemName[402] = "ucrs"
    set ib_itemCustom[402] = 1
    set ib_itemNameGbk[402] = "ucrs"
    set ib_itemList[403] = 'Rsoh'
    set ib_itemName[403] = "rsoh"
    set ib_itemCustom[403] = 1
    set ib_itemNameGbk[403] = "rsoh"
    set ib_itemList[404] = 'Usng'
    set ib_itemName[404] = "usng"
    set ib_itemCustom[404] = 1
    set ib_itemNameGbk[404] = "usng"
    set ib_itemList[405] = 'Crfa'
    set ib_itemName[405] = "crfa"
    set ib_itemCustom[405] = 1
    set ib_itemNameGbk[405] = "crfa"
    set ib_itemList[406] = 'Uboh'
    set ib_itemName[406] = "uboh"
    set ib_itemCustom[406] = 1
    set ib_itemNameGbk[406] = "uboh"
    set ib_itemList[407] = 'Rars'
    set ib_itemName[407] = "rars"
    set ib_itemCustom[407] = 1
    set ib_itemNameGbk[407] = "rars"
    set ib_itemList[408] = 'Romb'
    set ib_itemName[408] = "romb"
    set ib_itemCustom[408] = 1
    set ib_itemNameGbk[408] = "romb"
    set ib_itemList[409] = 'Rfhg'
    set ib_itemName[409] = "rfhg"
    set ib_itemCustom[409] = 1
    set ib_itemNameGbk[409] = "rfhg"
    set ib_itemList[410] = 'Upol'
    set ib_itemName[410] = "upol"
    set ib_itemCustom[410] = 1
    set ib_itemNameGbk[410] = "upol"
    set ib_itemList[411] = 'Urrp'
    set ib_itemName[411] = "urrp"
    set ib_itemCustom[411] = 1
    set ib_itemNameGbk[411] = "urrp"
    set ib_itemList[412] = 'Umgr'
    set ib_itemName[412] = "umgr"
    set ib_itemCustom[412] = 1
    set ib_itemNameGbk[412] = "umgr"
    set ib_itemList[413] = 'Cptb'
    set ib_itemName[413] = "cptb"
    set ib_itemCustom[413] = 1
    set ib_itemNameGbk[413] = "cptb"
    set ib_itemList[414] = 'Udwt'
    set ib_itemName[414] = "udwt"
    set ib_itemCustom[414] = 1
    set ib_itemNameGbk[414] = "udwt"
    set ib_itemList[415] = 'Uhob'
    set ib_itemName[415] = "uhob"
    set ib_itemCustom[415] = 1
    set ib_itemNameGbk[415] = "uhob"
    set ib_itemList[416] = 'Usch'
    set ib_itemName[416] = "usch"
    set ib_itemCustom[416] = 1
    set ib_itemNameGbk[416] = "usch"
    set ib_itemList[417] = 'Rsag'
    set ib_itemName[417] = "rsag"
    set ib_itemCustom[417] = 1
    set ib_itemNameGbk[417] = "rsag"
    set ib_itemList[418] = 'Rsoa'
    set ib_itemName[418] = "rsoa"
    set ib_itemCustom[418] = 1
    set ib_itemNameGbk[418] = "rsoa"
    set ib_itemList[419] = 'Ucop'
    set ib_itemName[419] = "ucop"
    set ib_itemCustom[419] = 1
    set ib_itemNameGbk[419] = "ucop"
    set ib_itemList[420] = 'Upov'
    set ib_itemName[420] = "upov"
    set ib_itemCustom[420] = 1
    set ib_itemNameGbk[420] = "upov"
    set ib_itemList[421] = 'Urcg'
    set ib_itemName[421] = "urcg"
    set ib_itemCustom[421] = 1
    set ib_itemNameGbk[421] = "urcg"
    set ib_itemList[422] = 'Usrg'
    set ib_itemName[422] = "usrg"
    set ib_itemCustom[422] = 1
    set ib_itemNameGbk[422] = "usrg"
    set ib_itemList[423] = 'Uads'
    set ib_itemName[423] = "uads"
    set ib_itemCustom[423] = 1
    set ib_itemNameGbk[423] = "uads"
    set ib_itemList[424] = 'Utcv'
    set ib_itemName[424] = "utcv"
    set ib_itemCustom[424] = 1
    set ib_itemNameGbk[424] = "utcv"
    set ib_itemList[425] = 'Rbtb'
    set ib_itemName[425] = "rbtb"
    set ib_itemCustom[425] = 1
    set ib_itemNameGbk[425] = "rbtb"
    set ib_itemList[426] = 'Ursf'
    set ib_itemName[426] = "ursf"
    set ib_itemCustom[426] = 1
    set ib_itemNameGbk[426] = "ursf"
    set ib_itemList[427] = 'Rthd'
    set ib_itemName[427] = "rthd"
    set ib_itemCustom[427] = 1
    set ib_itemNameGbk[427] = "rthd"
    set ib_itemList[428] = 'Rdtb'
    set ib_itemName[428] = "rdtb"
    set ib_itemCustom[428] = 1
    set ib_itemNameGbk[428] = "rdtb"
    set ib_itemList[429] = 'Upos'
    set ib_itemName[429] = "upos"
    set ib_itemCustom[429] = 1
    set ib_itemNameGbk[429] = "upos"
    set ib_itemList[430] = 'Croe'
    set ib_itemName[430] = "croe"
    set ib_itemCustom[430] = 1
    set ib_itemNameGbk[430] = "croe"
    set ib_itemList[431] = 'Urng'
    set ib_itemName[431] = "urng"
    set ib_itemCustom[431] = 1
    set ib_itemNameGbk[431] = "urng"
    set ib_itemList[432] = 'Rrom'
    set ib_itemName[432] = "rrom"
    set ib_itemCustom[432] = 1
    set ib_itemNameGbk[432] = "rrom"
    set ib_itemList[433] = 'Rans'
    set ib_itemName[433] = "rans"
    set ib_itemCustom[433] = 1
    set ib_itemNameGbk[433] = "rans"
    set ib_itemList[434] = 'Rcdl'
    set ib_itemName[434] = "rcdl"
    set ib_itemCustom[434] = 1
    set ib_itemNameGbk[434] = "rcdl"
    set ib_itemList[435] = 'Eklm'
    set ib_itemName[435] = "eklm"
    set ib_itemCustom[435] = 1
    set ib_itemNameGbk[435] = "eklm"
    set ib_itemList[436] = 'Cspg'
    set ib_itemName[436] = "cspg"
    set ib_itemCustom[436] = 1
    set ib_itemNameGbk[436] = "cspg"
    set ib_itemList[437] = 'Rshd'
    set ib_itemName[437] = "rshd"
    set ib_itemCustom[437] = 1
    set ib_itemNameGbk[437] = "rshd"
    set ib_itemList[438] = 'Ubbs'
    set ib_itemName[438] = "ubbs"
    set ib_itemCustom[438] = 1
    set ib_itemNameGbk[438] = "ubbs"
    set ib_itemList[439] = 'Ebsw'
    set ib_itemName[439] = "ebsw"
    set ib_itemCustom[439] = 1
    set ib_itemNameGbk[439] = "ebsw"
    set ib_itemList[440] = 'Lcfr'
    set ib_itemName[440] = "lcfr"
    set ib_itemCustom[440] = 1
    set ib_itemNameGbk[440] = "lcfr"
    set ib_itemList[441] = 'Ugoa'
    set ib_itemName[441] = "ugoa"
    set ib_itemCustom[441] = 1
    set ib_itemNameGbk[441] = "ugoa"
    set ib_itemList[442] = 'Rhcc'
    set ib_itemName[442] = "rhcc"
    set ib_itemCustom[442] = 1
    set ib_itemNameGbk[442] = "rhcc"
    set ib_itemList[443] = 'Rnck'
    set ib_itemName[443] = "rnck"
    set ib_itemCustom[443] = 1
    set ib_itemNameGbk[443] = "rnck"
    set ib_itemList[444] = 'Rwgs'
    set ib_itemName[444] = "rwgs"
    set ib_itemCustom[444] = 1
    set ib_itemNameGbk[444] = "rwgs"
    set ib_itemList[445] = 'Rfws'
    set ib_itemName[445] = "rfws"
    set ib_itemCustom[445] = 1
    set ib_itemNameGbk[445] = "rfws"
    set ib_itemList[446] = 'Eclt'
    set ib_itemName[446] = "eclt"
    set ib_itemCustom[446] = 1
    set ib_itemNameGbk[446] = "eclt"
    set ib_itemList[447] = 'Erbs'
    set ib_itemName[447] = "erbs"
    set ib_itemCustom[447] = 1
    set ib_itemNameGbk[447] = "erbs"
    set ib_itemList[448] = 'Rdsi'
    set ib_itemName[448] = "rdsi"
    set ib_itemCustom[448] = 1
    set ib_itemNameGbk[448] = "rdsi"
    set ib_itemList[449] = 'Lkde'
    set ib_itemName[449] = "lkde"
    set ib_itemCustom[449] = 1
    set ib_itemNameGbk[449] = "lkde"
    set ib_itemList[450] = 'Lsrp'
    set ib_itemName[450] = "lsrp"
    set ib_itemCustom[450] = 1
    set ib_itemNameGbk[450] = "lsrp"
    set ib_itemList[451] = 'Udfs'
    set ib_itemName[451] = "udfs"
    set ib_itemCustom[451] = 1
    set ib_itemNameGbk[451] = "udfs"
    set ib_itemList[452] = 'Ustb'
    set ib_itemName[452] = "ustb"
    set ib_itemCustom[452] = 1
    set ib_itemNameGbk[452] = "ustb"
    set ib_itemList[453] = 'Uorc'
    set ib_itemName[453] = "uorc"
    set ib_itemCustom[453] = 1
    set ib_itemNameGbk[453] = "uorc"
    set ib_itemList[454] = 'Uwbd'
    set ib_itemName[454] = "uwbd"
    set ib_itemCustom[454] = 1
    set ib_itemNameGbk[454] = "uwbd"
    set ib_itemList[455] = 'Umbd'
    set ib_itemName[455] = "umbd"
    set ib_itemCustom[455] = 1
    set ib_itemNameGbk[455] = "umbd"
    set ib_itemList[456] = 'Rcol'
    set ib_itemName[456] = "rcol"
    set ib_itemCustom[456] = 1
    set ib_itemNameGbk[456] = "rcol"
    set ib_itemList[457] = 'Ublc'
    set ib_itemName[457] = "ublc"
    set ib_itemCustom[457] = 1
    set ib_itemNameGbk[457] = "ublc"
    set ib_itemList[458] = 'Umgt'
    set ib_itemName[458] = "umgt"
    set ib_itemCustom[458] = 1
    set ib_itemNameGbk[458] = "umgt"
    set ib_itemList[459] = 'Qbdc'
    set ib_itemName[459] = "qbdc"
    set ib_itemCustom[459] = 1
    set ib_itemNameGbk[459] = "qbdc"
    set ib_itemList[460] = 'Esrt'
    set ib_itemName[460] = "esrt"
    set ib_itemCustom[460] = 1
    set ib_itemNameGbk[460] = "esrt"
    set ib_itemList[461] = 'Rbog'
    set ib_itemName[461] = "rbog"
    set ib_itemCustom[461] = 1
    set ib_itemNameGbk[461] = "rbog"
    set ib_itemList[462] = 'Rdgm'
    set ib_itemName[462] = "rdgm"
    set ib_itemCustom[462] = 1
    set ib_itemNameGbk[462] = "rdgm"
    set ib_itemList[463] = 'Qsle'
    set ib_itemName[463] = "qsle"
    set ib_itemCustom[463] = 1
    set ib_itemNameGbk[463] = "qsle"
    set ib_itemList[464] = 'Qwkc'
    set ib_itemName[464] = "qwkc"
    set ib_itemCustom[464] = 1
    set ib_itemNameGbk[464] = "qwkc"
    set ib_itemList[465] = 'Rskh'
    set ib_itemName[465] = "rskh"
    set ib_itemCustom[465] = 1
    set ib_itemNameGbk[465] = "rskh"
    set ib_itemList[466] = 'Rssb'
    set ib_itemName[466] = "rssb"
    set ib_itemCustom[466] = 1
    set ib_itemNameGbk[466] = "rssb"
    set ib_itemList[467] = 'Rfgg'
    set ib_itemName[467] = "rfgg"
    set ib_itemCustom[467] = 1
    set ib_itemNameGbk[467] = "rfgg"
    set ib_itemList[468] = 'Rhap'
    set ib_itemName[468] = "rhap"
    set ib_itemCustom[468] = 1
    set ib_itemNameGbk[468] = "rhap"
    set ib_itemList[469] = 'Rhkt'
    set ib_itemName[469] = "rhkt"
    set ib_itemCustom[469] = 1
    set ib_itemNameGbk[469] = "rhkt"
    set ib_itemList[470] = 'Urov'
    set ib_itemName[470] = "urov"
    set ib_itemCustom[470] = 1
    set ib_itemNameGbk[470] = "urov"
    set ib_itemList[471] = 'Rwrb'
    set ib_itemName[471] = "rwrb"
    set ib_itemCustom[471] = 1
    set ib_itemNameGbk[471] = "rwrb"
    set ib_itemList[472] = 'Rswt'
    set ib_itemName[472] = "rswt"
    set ib_itemCustom[472] = 1
    set ib_itemNameGbk[472] = "rswt"
    set ib_itemList[473] = 'Lblr'
    set ib_itemName[473] = "lblr"
    set ib_itemCustom[473] = 1
    set ib_itemNameGbk[473] = "lblr"
    set ib_itemList[474] = 'Cprt'
    set ib_itemName[474] = "cprt"
    set ib_itemCustom[474] = 1
    set ib_itemNameGbk[474] = "cprt"
    set ib_itemList[475] = 'Rchc'
    set ib_itemName[475] = "rchc"
    set ib_itemCustom[475] = 1
    set ib_itemNameGbk[475] = "rchc"
    set ib_itemList[476] = 'Rpom'
    set ib_itemName[476] = "rpom"
    set ib_itemCustom[476] = 1
    set ib_itemNameGbk[476] = "rpom"
    set ib_itemList[477] = 'RStl'
    set ib_itemName[477] = "雷克萨的行囊"
    set ib_itemCustom[477] = 1
    set ib_itemNameGbk[477] = "�׿���������"
    set ib_itemList[478] = 'RoSt'
    set ib_itemName[478] = "罗汉的行囊"
    set ib_itemCustom[478] = 1
    set ib_itemNameGbk[478] = "�޺�������"
    set ib_itemList[479] = 'CStl'
    set ib_itemName[479] = "老陈的行囊"
    set ib_itemCustom[479] = 1
    set ib_itemNameGbk[479] = "�ϳµ�����"
endfunction
function IB_Fill6 takes nothing returns nothing
    set ib_itemList[480] = 'CrSt'
    set ib_itemName[480] = "凯恩的行囊"
    set ib_itemCustom[480] = 1
    set ib_itemNameGbk[480] = "����������"
    set ib_itemList[481] = 'Cchn'
    set ib_itemName[481] = "轻型锁甲"
    set ib_itemCustom[481] = 1
    set ib_itemNameGbk[481] = "��������"
    set ib_itemList[482] = 'Cpck'
    set ib_itemName[482] = "生锈的十字镐"
    set ib_itemCustom[482] = 1
    set ib_itemNameGbk[482] = "�����ʮ�ָ�"
    set ib_itemList[483] = 'Cgnt'
    set ib_itemName[483] = "野猪皮手套"
    set ib_itemCustom[483] = 1
    set ib_itemNameGbk[483] = "Ұ��Ƥ����"
    set ib_itemList[484] = 'Caxe'
    set ib_itemName[484] = "磨损的战斧"
    set ib_itemCustom[484] = 1
    set ib_itemNameGbk[484] = "ĥ���ս��"
    set ib_itemList[485] = 'Csmb'
    set ib_itemName[485] = "鳞甲战靴"
    set ib_itemCustom[485] = 1
    set ib_itemNameGbk[485] = "�ۼ�սѥ"
    set ib_itemList[486] = 'Cban'
    set ib_itemName[486] = "学徒头巾"
    set ib_itemCustom[486] = 1
    set ib_itemNameGbk[486] = "ѧͽͷ��"
    set ib_itemList[487] = 'CrnR'
    set ib_itemName[487] = "恢复之戒"
    set ib_itemCustom[487] = 1
    set ib_itemNameGbk[487] = "�ָ�֮��"
    set ib_itemList[488] = 'CamV'
    set ib_itemName[488] = "活力护身符"
    set ib_itemCustom[488] = 1
    set ib_itemNameGbk[488] = "����������"
    set ib_itemList[489] = 'Cbck'
    set ib_itemName[489] = "磨损的小圆盾"
    set ib_itemCustom[489] = 1
    set ib_itemNameGbk[489] = "ĥ���СԲ��"
    set ib_itemList[490] = 'Cshs'
    set ib_itemName[490] = "暗影骷髅"
    set ib_itemCustom[490] = 1
    set ib_itemNameGbk[490] = "��Ӱ����"
    set ib_itemList[491] = 'Cvst'
    set ib_itemName[491] = "游牧背心"
    set ib_itemCustom[491] = 1
    set ib_itemNameGbk[491] = "��������"
    set ib_itemList[492] = 'Clmw'
    set ib_itemName[492] = "次级魔杖"
    set ib_itemCustom[492] = 1
    set ib_itemNameGbk[492] = "�μ�ħ��"
    set ib_itemList[493] = 'Urwv'
    set ib_itemName[493] = "闪避之戒"
    set ib_itemCustom[493] = 1
    set ib_itemNameGbk[493] = "����֮��"
    set ib_itemList[494] = 'Cwtb'
    set ib_itemName[494] = "破旧的盗贼之靴"
    set ib_itemCustom[494] = 1
    set ib_itemNameGbk[494] = "�ƾɵĵ���֮ѥ"
    set ib_itemList[495] = 'Uwba'
    set ib_itemName[495] = "战歌战斧"
    set ib_itemCustom[495] = 1
    set ib_itemNameGbk[495] = "ս��ս��"
    set ib_itemList[496] = 'Rsst'
    set ib_itemName[496] = "神圣萨满图腾"
    set ib_itemCustom[496] = 1
    set ib_itemNameGbk[496] = "��ʥ����ͼ��"
    set ib_itemList[497] = 'Ushc'
    set ib_itemName[497] = "萨满之爪"
    set ib_itemCustom[497] = 1
    set ib_itemNameGbk[497] = "����֮צ"
    set ib_itemList[498] = 'Ckoa'
    set ib_itemName[498] = "一桶麦芽酒"
    set ib_itemCustom[498] = 1
    set ib_itemNameGbk[498] = "һͰ��ѿ��"
    set ib_itemList[499] = 'Ubvm'
    set ib_itemName[499] = "大巫毒面具"
    set ib_itemCustom[499] = 1
    set ib_itemNameGbk[499] = "���׶����"
    set ib_itemList[500] = 'UpoF'
    set ib_itemName[500] = "能量宝珠：烈火"
    set ib_itemCustom[500] = 1
    set ib_itemNameGbk[500] = "�������飺�һ�"
    set ib_itemList[501] = 'Ucrs'
    set ib_itemName[501] = "牧师之杖"
    set ib_itemCustom[501] = 1
    set ib_itemNameGbk[501] = "��ʦ֮��"
    set ib_itemList[502] = 'Rsoh'
    set ib_itemName[502] = "荣誉之盾"
    set ib_itemCustom[502] = 1
    set ib_itemNameGbk[502] = "����֮��"
    set ib_itemList[503] = 'Usng'
    set ib_itemName[503] = "哨兵盾牌"
    set ib_itemCustom[503] = 1
    set ib_itemNameGbk[503] = "�ڱ�����"
    set ib_itemList[504] = 'Crfa'
    set ib_itemName[504] = "幸运冒险家之戒"
    set ib_itemCustom[504] = 1
    set ib_itemNameGbk[504] = "����ð�ռ�֮��"
    set ib_itemList[505] = 'Uboh'
    set ib_itemName[505] = "加速战靴"
    set ib_itemCustom[505] = 1
    set ib_itemNameGbk[505] = "����սѥ"
    set ib_itemList[506] = 'Rars'
    set ib_itemName[506] = "奥金之盾"
    set ib_itemCustom[506] = 1
    set ib_itemNameGbk[506] = "�½�֮��"
    set ib_itemList[507] = 'Romb'
    set ib_itemName[507] = "华丽秘银胸甲"
    set ib_itemCustom[507] = 1
    set ib_itemNameGbk[507] = "���������ؼ�"
    set ib_itemList[508] = 'Rfhg'
    set ib_itemName[508] = "烈焰之手"
    set ib_itemCustom[508] = 1
    set ib_itemNameGbk[508] = "����֮��"
    set ib_itemList[509] = 'Upol'
    set ib_itemName[509] = "能量宝珠：闪电"
    set ib_itemCustom[509] = 1
    set ib_itemNameGbk[509] = "�������飺����"
    set ib_itemList[510] = 'Urrp'
    set ib_itemName[510] = "能量红宝石之戒"
    set ib_itemCustom[510] = 1
    set ib_itemNameGbk[510] = "�����챦ʯ֮��"
    set ib_itemList[511] = 'Umgr'
    set ib_itemName[511] = "魔导师之戒"
    set ib_itemCustom[511] = 1
    set ib_itemNameGbk[511] = "ħ��ʦ֮��"
    set ib_itemList[512] = 'Cptb'
    set ib_itemName[512] = "小偷的短刃"
    set ib_itemCustom[512] = 1
    set ib_itemNameGbk[512] = "С͵�Ķ���"
    set ib_itemList[513] = 'Udwt'
    set ib_itemName[513] = "暗织之靴"
    set ib_itemCustom[513] = 1
    set ib_itemNameGbk[513] = "��֮֯ѥ"
    set ib_itemList[514] = 'Uhob'
    set ib_itemName[514] = "血羽之心"
    set ib_itemCustom[514] = 1
    set ib_itemNameGbk[514] = "Ѫ��֮��"
    set ib_itemList[515] = 'Usch'
    set ib_itemName[515] = "巫师之帽"
    set ib_itemCustom[515] = 1
    set ib_itemNameGbk[515] = "��ʦ֮ñ"
    set ib_itemList[516] = 'Rsag'
    set ib_itemName[516] = "首席地脉法师之杖"
    set ib_itemCustom[516] = 1
    set ib_itemNameGbk[516] = "��ϯ������ʦ֮��"
    set ib_itemList[517] = 'Rsoa'
    set ib_itemName[517] = "大法师之杖"
    set ib_itemCustom[517] = 1
    set ib_itemNameGbk[517] = "��ʦ֮��"
    set ib_itemList[518] = 'Ucop'
    set ib_itemName[518] = "能量之冠"
    set ib_itemCustom[518] = 1
    set ib_itemNameGbk[518] = "����֮��"
    set ib_itemList[519] = 'Upov'
    set ib_itemName[519] = "能量宝珠：剧毒"
    set ib_itemCustom[519] = 1
    set ib_itemNameGbk[519] = "�������飺�綾"
    set ib_itemList[520] = 'Urcg'
    set ib_itemName[520] = "钢背召灵者手套"
    set ib_itemCustom[520] = 1
    set ib_itemNameGbk[520] = "�ֱ�����������"
    set ib_itemList[521] = 'Usrg'
    set ib_itemName[521] = "草原巡林者手套"
    set ib_itemCustom[521] = 1
    set ib_itemNameGbk[521] = "��ԭѲ��������"
    set ib_itemList[522] = 'Uads'
    set ib_itemName[522] = "德鲁伊学徒法杖"
    set ib_itemCustom[522] = 1
    set ib_itemNameGbk[522] = "��³��ѧͽ����"
    set ib_itemList[523] = 'Utcv'
    set ib_itemName[523] = "追踪者背心"
    set ib_itemCustom[523] = 1
    set ib_itemNameGbk[523] = "׷���߱���"
    set ib_itemList[524] = 'Rbtb'
    set ib_itemName[524] = "血蹄战图腾"
    set ib_itemCustom[524] = 1
    set ib_itemNameGbk[524] = "Ѫ��սͼ��"
    set ib_itemList[525] = 'Ursf'
    set ib_itemName[525] = "磐石刚毅之戒"
    set ib_itemCustom[525] = 1
    set ib_itemNameGbk[525] = "��ʯ����֮��"
    set ib_itemList[526] = 'Rthd'
    set ib_itemName[526] = "雷霆蜥蜴钻石"
    set ib_itemCustom[526] = 1
    set ib_itemNameGbk[526] = "����������ʯ"
    set ib_itemList[527] = 'Rdtb'
    set ib_itemName[527] = "德雷克塔尔的法术书"
    set ib_itemCustom[527] = 1
    set ib_itemNameGbk[527] = "���׿������ķ�����"
    set ib_itemList[528] = 'Upos'
    set ib_itemName[528] = "能量宝珠：减速"
    set ib_itemCustom[528] = 1
    set ib_itemNameGbk[528] = "�������飺����"
    set ib_itemList[529] = 'Croe'
    set ib_itemName[529] = "能量之戒"
    set ib_itemCustom[529] = 1
    set ib_itemNameGbk[529] = "����֮��"
    set ib_itemList[530] = 'Urng'
    set ib_itemName[530] = "符文手套"
    set ib_itemCustom[530] = 1
    set ib_itemNameGbk[530] = "��������"
    set ib_itemList[531] = 'Rrom'
    set ib_itemName[531] = "法师长袍"
    set ib_itemCustom[531] = 1
    set ib_itemNameGbk[531] = "��ʦ����"
    set ib_itemList[532] = 'Rans'
    set ib_itemName[532] = "巫医之杖"
    set ib_itemCustom[532] = 1
    set ib_itemNameGbk[532] = "��ҽ֮��"
    set ib_itemList[533] = 'Rcdl'
    set ib_itemName[533] = "死亡领主之冠"
    set ib_itemCustom[533] = 1
    set ib_itemNameGbk[533] = "��������֮��"
    set ib_itemList[534] = 'Eklm'
    set ib_itemName[534] = "残杀之刃"
    set ib_itemCustom[534] = 1
    set ib_itemNameGbk[534] = "��ɱ֮��"
    set ib_itemList[535] = 'Cspg'
    set ib_itemName[535] = "法术强度护目镜"
    set ib_itemCustom[535] = 1
    set ib_itemNameGbk[535] = "����ǿ�Ȼ�Ŀ��"
    set ib_itemList[536] = 'Rshd'
    set ib_itemName[536] = "死亡领主之盾"
    set ib_itemCustom[536] = 1
    set ib_itemNameGbk[536] = "��������֮��"
    set ib_itemList[537] = 'Ubbs'
    set ib_itemName[537] = "强盗的阔剑"
    set ib_itemCustom[537] = 1
    set ib_itemNameGbk[537] = "ǿ��������"
    set ib_itemList[538] = 'Ebsw'
    set ib_itemName[538] = "海妖之弓"
    set ib_itemCustom[538] = 1
    set ib_itemNameGbk[538] = "����֮��"
    set ib_itemList[539] = 'Lcfr'
    set ib_itemName[539] = "辛西娅的传家戒指"
    set ib_itemCustom[539] = 1
    set ib_itemNameGbk[539] = "����櫵Ĵ��ҽ�ָ"
    set ib_itemList[540] = 'Ugoa'
    set ib_itemName[540] = "竞技场手套"
    set ib_itemCustom[540] = 1
    set ib_itemNameGbk[540] = "����������"
    set ib_itemList[541] = 'Rnck'
    set ib_itemName[541] = "放逐法术项链"
    set ib_itemCustom[541] = 1
    set ib_itemNameGbk[541] = "����������"
    set ib_itemList[542] = 'Rwgs'
    set ib_itemName[542] = "破旧巨剑"
    set ib_itemCustom[542] = 1
    set ib_itemNameGbk[542] = "�ƾɾ޽�"
    set ib_itemList[543] = 'Rfws'
    set ib_itemName[543] = "冰霜巨龙颅骨盾牌"
    set ib_itemCustom[543] = 1
    set ib_itemNameGbk[543] = "��˪����­�Ƕ���"
    set ib_itemList[544] = 'Eclt'
    set ib_itemName[544] = "塔伦达尔领主之冠"
    set ib_itemCustom[544] = 1
    set ib_itemNameGbk[544] = "���״������֮��"
    set ib_itemList[545] = 'Erbs'
    set ib_itemName[545] = "燃魂之戒"
    set ib_itemCustom[545] = 1
    set ib_itemNameGbk[545] = "ȼ��֮��"
    set ib_itemList[546] = 'OgBS'
    set ib_itemName[546] = "奥格瑞玛战旗"
    set ib_itemCustom[546] = 1
    set ib_itemNameGbk[546] = "�¸�����ս��"
    set ib_itemList[547] = 'Rdsi'
    set ib_itemName[547] = "暗矛徽记"
    set ib_itemCustom[547] = 1
    set ib_itemNameGbk[547] = "��ì�ռ�"
    set ib_itemList[548] = 'Lkde'
    set ib_itemName[548] = "柯尔恩的逃脱匕首"
    set ib_itemCustom[548] = 1
    set ib_itemNameGbk[548] = "�¶���������ذ��"
    set ib_itemList[549] = 'Lsrp'
    set ib_itemName[549] = "阿斯里克司的能量之戒"
    set ib_itemCustom[549] = 1
    set ib_itemNameGbk[549] = "��˹���˾������֮��"
    set ib_itemList[550] = 'Udfs'
    set ib_itemName[550] = "凹陷的步兵盾牌"
    set ib_itemCustom[550] = 1
    set ib_itemNameGbk[550] = "���ݵĲ�������"
    set ib_itemList[551] = 'Ustb'
    set ib_itemName[551] = "海洋霸主胸甲"
    set ib_itemCustom[551] = 1
    set ib_itemNameGbk[551] = "��������ؼ�"
    set ib_itemList[552] = 'Uorc'
    set ib_itemName[552] = "能量宝珠：冰霜"
    set ib_itemCustom[552] = 1
    set ib_itemNameGbk[552] = "�������飺��˪"
    set ib_itemList[553] = 'Uwbd'
    set ib_itemName[553] = "战歌战鼓"
    set ib_itemCustom[553] = 1
    set ib_itemNameGbk[553] = "ս��ս��"
    set ib_itemList[554] = 'Umbd'
    set ib_itemName[554] = "饮血者面具"
    set ib_itemCustom[554] = 1
    set ib_itemNameGbk[554] = "��Ѫ�����"
    set ib_itemList[555] = 'Rcol'
    set ib_itemName[555] = "龙虾人之爪"
    set ib_itemCustom[555] = 1
    set ib_itemNameGbk[555] = "��Ϻ��֮צ"
    set ib_itemList[556] = 'Ublc'
    set ib_itemName[556] = "洛丹伦队长胸甲"
    set ib_itemCustom[556] = 1
    set ib_itemNameGbk[556] = "�嵤�׶ӳ��ؼ�"
    set ib_itemList[557] = 'Umgt'
    set ib_itemName[557] = "莫高雷图腾"
    set ib_itemCustom[557] = 1
    set ib_itemNameGbk[557] = "Ī����ͼ��"
    set ib_itemList[558] = 'Qbdc'
    set ib_itemName[558] = "黑龙鳞片"
    set ib_itemCustom[558] = 1
    set ib_itemNameGbk[558] = "������Ƭ"
    set ib_itemList[559] = 'Esrt'
    set ib_itemName[559] = "塞拉希尔"
    set ib_itemCustom[559] = 1
    set ib_itemNameGbk[559] = "����ϣ��"
endfunction
function IB_Fill7 takes nothing returns nothing
    set ib_itemList[560] = 'Rbog'
    set ib_itemName[560] = "严酷试炼战靴"
    set ib_itemCustom[560] = 1
    set ib_itemNameGbk[560] = "�Ͽ�����սѥ"
    set ib_itemList[561] = 'Rdgm'
    set ib_itemName[561] = "恶魔魔典"
    set ib_itemCustom[561] = 1
    set ib_itemNameGbk[561] = "��ħħ��"
    set ib_itemList[562] = 'Qsle'
    set ib_itemName[562] = "风暴领主之眼"
    set ib_itemCustom[562] = 1
    set ib_itemNameGbk[562] = "�籩����֮��"
    set ib_itemList[563] = 'Qwkc'
    set ib_itemName[563] = "狂暴枭兽之爪"
    set ib_itemCustom[563] = 1
    set ib_itemNameGbk[563] = "������֮צ"
    set ib_itemList[564] = 'Rskh'
    set ib_itemName[564] = "粉碎者的硬壳"
    set ib_itemCustom[564] = 1
    set ib_itemNameGbk[564] = "�����ߵ�Ӳ��"
    set ib_itemList[565] = 'Rssb'
    set ib_itemName[565] = "影钢护腕"
    set ib_itemCustom[565] = 1
    set ib_itemNameGbk[565] = "Ӱ�ֻ���"
    set ib_itemList[566] = 'Rfgg'
    set ib_itemName[566] = "烈焰守卫手套"
    set ib_itemCustom[566] = 1
    set ib_itemNameGbk[566] = "������������"
    set ib_itemList[567] = 'Rhap'
    set ib_itemName[567] = "蛮锤鹰巢山战锤"
    set ib_itemCustom[567] = 1
    set ib_itemNameGbk[567] = "����ӥ��ɽս��"
    set ib_itemList[568] = 'Rhkt'
    set ib_itemName[568] = "肯瑞托兜帽"
    set ib_itemCustom[568] = 1
    set ib_itemNameGbk[568] = "�����ж�ñ"
    set ib_itemList[569] = 'Urov'
    set ib_itemName[569] = "活力之戒"
    set ib_itemCustom[569] = 1
    set ib_itemNameGbk[569] = "����֮��"
    set ib_itemList[570] = 'Rwrb'
    set ib_itemName[570] = "战争狼骑兵板甲"
    set ib_itemCustom[570] = 1
    set ib_itemNameGbk[570] = "ս����������"
    set ib_itemList[571] = 'Rswt'
    set ib_itemName[571] = "迅捷斥候皮甲"
    set ib_itemCustom[571] = 1
    set ib_itemNameGbk[571] = "Ѹ�ݳ��Ƥ��"
    set ib_itemList[572] = 'Lblr'
    set ib_itemName[572] = "金光闪闪之戒"
    set ib_itemCustom[572] = 1
    set ib_itemNameGbk[572] = "�������֮��"
    set ib_itemList[573] = 'Cprt'
    set ib_itemName[573] = "净化图腾"
    set ib_itemCustom[573] = 1
    set ib_itemNameGbk[573] = "����ͼ��"
    set ib_itemList[574] = 'Rchc'
    set ib_itemName[574] = "上尉的勇气头盔"
    set ib_itemCustom[574] = 1
    set ib_itemNameGbk[574] = "��ξ������ͷ��"
    set ib_itemList[575] = 'Rpom'
    set ib_itemName[575] = "能量宝珠：神话"
    set ib_itemCustom[575] = 1
    set ib_itemNameGbk[575] = "�������飺��"
    set ib_itemList[576] = 'I000'
    set ib_itemName[576] = "火焰手套"
    set ib_itemCustom[576] = 1
    set ib_itemNameGbk[576] = "��������"
    set ib_itemList[577] = 'I001'
    set ib_itemName[577] = "芒硝护盾"
    set ib_itemCustom[577] = 1
    set ib_itemNameGbk[577] = "â������"
    set ib_itemList[578] = 'I002'
    set ib_itemName[578] = "剑刃护甲"
    set ib_itemCustom[578] = 1
    set ib_itemNameGbk[578] = "���л���"
    set ib_itemList[579] = 'I002'
    set ib_itemName[579] = "华丽秘银胸甲"
    set ib_itemCustom[579] = 1
    set ib_itemNameGbk[579] = "���������ؼ�"
    set ib_itemList[580] = 'I003'
    set ib_itemName[580] = "雷霆水桶"
    set ib_itemCustom[580] = 1
    set ib_itemNameGbk[580] = "����ˮͰ"
    set ib_itemList[581] = 'I004'
    set ib_itemName[581] = "雷霆水桶"
    set ib_itemCustom[581] = 1
    set ib_itemNameGbk[581] = "����ˮͰ"
    set ib_itemList[582] = 'I005'
    set ib_itemName[582] = "雷霆水桶"
    set ib_itemCustom[582] = 1
    set ib_itemNameGbk[582] = "����ˮͰ"
    set ib_itemList[583] = 'I006'
    set ib_itemName[583] = "雷霆水桶"
    set ib_itemCustom[583] = 1
    set ib_itemNameGbk[583] = "����ˮͰ"
    set ib_itemList[584] = 'I007'
    set ib_itemName[584] = "雷霆水桶"
    set ib_itemCustom[584] = 1
    set ib_itemNameGbk[584] = "����ˮͰ"
    set ib_itemList[585] = 'I003'
    set ib_itemName[585] = "不稳定药剂"
    set ib_itemCustom[585] = 1
    set ib_itemNameGbk[585] = "���ȶ�ҩ��"
    set ib_itemList[586] = 'I004'
    set ib_itemName[586] = "不稳定药剂"
    set ib_itemCustom[586] = 1
    set ib_itemNameGbk[586] = "���ȶ�ҩ��"
    set ib_itemList[587] = 'I005'
    set ib_itemName[587] = "不稳定药剂"
    set ib_itemCustom[587] = 1
    set ib_itemNameGbk[587] = "���ȶ�ҩ��"
    set ib_itemList[588] = 'I006'
    set ib_itemName[588] = "不稳定药剂"
    set ib_itemCustom[588] = 1
    set ib_itemNameGbk[588] = "���ȶ�ҩ��"
    set ib_itemList[589] = 'I007'
    set ib_itemName[589] = "不稳定药剂"
    set ib_itemCustom[589] = 1
    set ib_itemNameGbk[589] = "���ȶ�ҩ��"
    set ib_itemList[590] = 'Qgtk'
    set ib_itemName[590] = "qgtk"
    set ib_itemCustom[590] = 1
    set ib_itemNameGbk[590] = "qgtk"
    set ib_itemList[591] = 'Qgtk'
    set ib_itemName[591] = "大门钥匙"
    set ib_itemCustom[591] = 1
    set ib_itemNameGbk[591] = "����Կ��"
    set ib_itemList[592] = 'I004'
    set ib_itemName[592] = "野性护符"
    set ib_itemCustom[592] = 1
    set ib_itemNameGbk[592] = "Ұ�Ի���"
    set ib_itemList[593] = 'I005'
    set ib_itemName[593] = "野性护符"
    set ib_itemCustom[593] = 1
    set ib_itemNameGbk[593] = "Ұ�Ի���"
    set ib_itemList[594] = 'I008'
    set ib_itemName[594] = "幻象权杖"
    set ib_itemCustom[594] = 1
    set ib_itemNameGbk[594] = "����Ȩ��"
    set ib_itemList[595] = 'I004'
    set ib_itemName[595] = "野性符文"
    set ib_itemCustom[595] = 1
    set ib_itemNameGbk[595] = "Ұ�Է���"
    set ib_itemList[596] = 'I005'
    set ib_itemName[596] = "岩石傀儡符文"
    set ib_itemCustom[596] = 1
    set ib_itemNameGbk[596] = "��ʯ���ܷ���"
    set ib_itemList[597] = 'I008'
    set ib_itemName[597] = "幻象符文"
    set ib_itemCustom[597] = 1
    set ib_itemNameGbk[597] = "�������"
    set ib_itemList[598] = 'I003'
    set ib_itemName[598] = "金币"
    set ib_itemCustom[598] = 1
    set ib_itemNameGbk[598] = "���"
    set ib_itemList[599] = 'I003'
    set ib_itemName[599] = "海盗战利品"
    set ib_itemCustom[599] = 1
    set ib_itemNameGbk[599] = "����ս��Ʒ"
    set ib_itemList[600] = 'I003'
    set ib_itemName[600] = "德雷克萨尔魔法书"
    set ib_itemCustom[600] = 1
    set ib_itemNameGbk[600] = "���׿�����ħ����"
    set ib_itemList[601] = 'I004'
    set ib_itemName[601] = "知识之书"
    set ib_itemCustom[601] = 1
    set ib_itemNameGbk[601] = "֪ʶ֮��"
    set ib_itemList[602] = 'I005'
    set ib_itemName[602] = "魔法垂饰"
    set ib_itemCustom[602] = 1
    set ib_itemNameGbk[602] = "ħ������"
    set ib_itemList[603] = 'I006'
    set ib_itemName[603] = "大魔法师指环"
    set ib_itemCustom[603] = 1
    set ib_itemNameGbk[603] = "��ħ��ʦָ��"
    set ib_itemList[604] = 'I007'
    set ib_itemName[604] = "统治权杖"
    set ib_itemCustom[604] = 1
    set ib_itemNameGbk[604] = "ͳ��Ȩ��"
    set ib_itemList[605] = 'I003'
    set ib_itemName[605] = "回城之书"
    set ib_itemCustom[605] = 1
    set ib_itemNameGbk[605] = "�س�֮��"
    set ib_itemList[606] = 'I004'
    set ib_itemName[606] = "禁断知识之书"
    set ib_itemCustom[606] = 1
    set ib_itemNameGbk[606] = "����֪ʶ֮��"
    set ib_itemList[607] = 'I005'
    set ib_itemName[607] = "泰坦石项链"
    set ib_itemCustom[607] = 1
    set ib_itemNameGbk[607] = "̩̹ʯ����"
    set ib_itemList[608] = 'I006'
    set ib_itemName[608] = "阿斯里克司的能量之戒"
    set ib_itemCustom[608] = 1
    set ib_itemNameGbk[608] = "��˹���˾������֮��"
    set ib_itemList[609] = 'I007'
    set ib_itemName[609] = "金光闪闪之戒"
    set ib_itemCustom[609] = 1
    set ib_itemNameGbk[609] = "�������֮��"
endfunction

function IB_SkillFill0 takes nothing returns nothing
    set ib_skillList[0] = 'A100'
    set ib_skillName[0] = "死亡之指"
    set ib_skillCustom[0] = 1
    set ib_skillList[1] = 'A101'
    set ib_skillName[1] = "阿克蒙德之力"
    set ib_skillCustom[1] = 1
    set ib_skillList[2] = 'A102'
    set ib_skillName[2] = "攻击速度加成"
    set ib_skillCustom[2] = 1
    set ib_skillList[3] = 'AAns'
    set ib_skillName[3] = "收费"
    set ib_skillCustom[3] = 0
    set ib_skillList[4] = 'ACac'
    set ib_skillName[4] = "命令光环"
    set ib_skillCustom[4] = 0
    set ib_skillList[5] = 'ACad'
    set ib_skillName[5] = "操纵死尸"
    set ib_skillCustom[5] = 0
    set ib_skillList[6] = 'ACah'
    set ib_skillName[6] = "荆棘光环"
    set ib_skillCustom[6] = 0
    set ib_skillList[7] = 'ACam'
    set ib_skillName[7] = "反魔法外壳"
    set ib_skillCustom[7] = 0
    set ib_skillList[8] = 'ACat'
    set ib_skillName[8] = "强击光环"
    set ib_skillCustom[8] = 0
    set ib_skillList[9] = 'ACav'
    set ib_skillName[9] = "专注光环"
    set ib_skillCustom[9] = 0
    set ib_skillList[10] = 'ACba'
    set ib_skillName[10] = "辉煌光环"
    set ib_skillCustom[10] = 0
    set ib_skillList[11] = 'ACbb'
    set ib_skillName[11] = "嗜血术"
    set ib_skillCustom[11] = 0
    set ib_skillList[12] = 'ACbc'
    set ib_skillName[12] = "火焰呼吸"
    set ib_skillCustom[12] = 0
    set ib_skillList[13] = 'ACbf'
    set ib_skillName[13] = "霜冻闪电"
    set ib_skillCustom[13] = 0
    set ib_skillList[14] = 'ACbh'
    set ib_skillName[14] = "重击"
    set ib_skillCustom[14] = 0
    set ib_skillList[15] = 'ACbk'
    set ib_skillName[15] = "黑暗之箭"
    set ib_skillCustom[15] = 0
    set ib_skillList[16] = 'ACbl'
    set ib_skillName[16] = "嗜血术"
    set ib_skillCustom[16] = 0
    set ib_skillList[17] = 'ACbn'
    set ib_skillName[17] = "驱散"
    set ib_skillCustom[17] = 0
    set ib_skillList[18] = 'ACbr'
    set ib_skillName[18] = "狂暴愤怒"
    set ib_skillCustom[18] = 0
    set ib_skillList[19] = 'ACbz'
    set ib_skillName[19] = "暴风雪"
    set ib_skillCustom[19] = 0
    set ib_skillList[20] = 'ACc2'
    set ib_skillName[20] = "冲击波"
    set ib_skillCustom[20] = 0
    set ib_skillList[21] = 'ACc3'
    set ib_skillName[21] = "冲击波"
    set ib_skillCustom[21] = 0
    set ib_skillList[22] = 'ACca'
    set ib_skillName[22] = "腐臭蜂群"
    set ib_skillCustom[22] = 0
    set ib_skillList[23] = 'ACcb'
    set ib_skillName[23] = "霜冻闪电"
    set ib_skillCustom[23] = 0
    set ib_skillList[24] = 'ACce'
    set ib_skillName[24] = "分裂攻击"
    set ib_skillCustom[24] = 0
    set ib_skillList[25] = 'ACch'
    set ib_skillName[25] = "符咒"
    set ib_skillCustom[25] = 0
    set ib_skillList[26] = 'ACcl'
    set ib_skillName[26] = "闪电链"
    set ib_skillCustom[26] = 0
    set ib_skillList[27] = 'ACcn'
    set ib_skillName[27] = "吞食尸体"
    set ib_skillCustom[27] = 0
    set ib_skillList[28] = 'ACcr'
    set ib_skillName[28] = "残废"
    set ib_skillCustom[28] = 0
    set ib_skillList[29] = 'ACcs'
    set ib_skillName[29] = "诅咒"
    set ib_skillCustom[29] = 0
    set ib_skillList[30] = 'ACct'
    set ib_skillName[30] = "致命一击"
    set ib_skillCustom[30] = 0
    set ib_skillList[31] = 'ACcv'
    set ib_skillName[31] = "冲击波"
    set ib_skillCustom[31] = 0
    set ib_skillList[32] = 'ACcw'
    set ib_skillName[32] = "冰冻冷箭"
    set ib_skillCustom[32] = 0
    set ib_skillList[33] = 'ACcy'
    set ib_skillName[33] = "飓风"
    set ib_skillCustom[33] = 0
    set ib_skillList[34] = 'ACd2'
    set ib_skillName[34] = "驱逐魔法"
    set ib_skillCustom[34] = 0
    set ib_skillList[35] = 'ACdc'
    set ib_skillName[35] = "死亡缠绕"
    set ib_skillCustom[35] = 0
    set ib_skillList[36] = 'ACde'
    set ib_skillName[36] = "吞噬魔法"
    set ib_skillCustom[36] = 0
    set ib_skillList[37] = 'ACdm'
    set ib_skillName[37] = "驱逐魔法"
    set ib_skillCustom[37] = 0
    set ib_skillList[38] = 'ACdr'
    set ib_skillName[38] = "生命汲取"
    set ib_skillCustom[38] = 0
    set ib_skillList[39] = 'ACds'
    set ib_skillName[39] = "神圣护甲"
    set ib_skillCustom[39] = 0
    set ib_skillList[40] = 'ACdv'
    set ib_skillName[40] = "吞噬"
    set ib_skillCustom[40] = 0
    set ib_skillList[41] = 'ACen'
    set ib_skillName[41] = "诱捕"
    set ib_skillCustom[41] = 0
    set ib_skillList[42] = 'ACes'
    set ib_skillName[42] = "闪避"
    set ib_skillCustom[42] = 0
    set ib_skillList[43] = 'ACev'
    set ib_skillName[43] = "闪避"
    set ib_skillCustom[43] = 0
    set ib_skillList[44] = 'ACf2'
    set ib_skillName[44] = "霜冻护甲"
    set ib_skillCustom[44] = 0
    set ib_skillList[45] = 'ACf3'
    set ib_skillName[45] = "痛苦之指"
    set ib_skillCustom[45] = 0
    set ib_skillList[46] = 'ACfa'
    set ib_skillName[46] = "霜冻护甲"
    set ib_skillCustom[46] = 0
    set ib_skillList[47] = 'ACfb'
    set ib_skillName[47] = "霹雳闪电"
    set ib_skillCustom[47] = 0
    set ib_skillList[48] = 'ACfd'
    set ib_skillName[48] = "痛苦之指"
    set ib_skillCustom[48] = 0
    set ib_skillList[49] = 'ACff'
    set ib_skillName[49] = "精灵之火"
    set ib_skillCustom[49] = 0
    set ib_skillList[50] = 'ACfl'
    set ib_skillName[50] = "叉状闪电"
    set ib_skillCustom[50] = 0
    set ib_skillList[51] = 'ACfn'
    set ib_skillName[51] = "霜冻新星"
    set ib_skillCustom[51] = 0
    set ib_skillList[52] = 'ACfr'
    set ib_skillName[52] = "自然之力"
    set ib_skillCustom[52] = 0
    set ib_skillList[53] = 'ACfs'
    set ib_skillName[53] = "烈焰风暴"
    set ib_skillCustom[53] = 0
    set ib_skillList[54] = 'ACfu'
    set ib_skillName[54] = "霜冻护甲"
    set ib_skillCustom[54] = 0
    set ib_skillList[55] = 'AChv'
    set ib_skillName[55] = "医疗波"
    set ib_skillCustom[55] = 0
    set ib_skillList[56] = 'AChw'
    set ib_skillName[56] = "治疗守卫"
    set ib_skillCustom[56] = 0
    set ib_skillList[57] = 'AChx'
    set ib_skillName[57] = "妖术"
    set ib_skillCustom[57] = 0
    set ib_skillList[58] = 'ACif'
    set ib_skillName[58] = "心灵之火"
    set ib_skillCustom[58] = 0
    set ib_skillList[59] = 'ACim'
    set ib_skillName[59] = "献祭"
    set ib_skillCustom[59] = 0
    set ib_skillList[60] = 'ACls'
    set ib_skillName[60] = "闪电护盾"
    set ib_skillCustom[60] = 0
    set ib_skillList[61] = 'ACm2'
    set ib_skillName[61] = "魔法免疫"
    set ib_skillCustom[61] = 0
    set ib_skillList[62] = 'ACm3'
    set ib_skillName[62] = "魔法免疫"
    set ib_skillCustom[62] = 0
    set ib_skillList[63] = 'ACmf'
    set ib_skillName[63] = "魔法护盾"
    set ib_skillCustom[63] = 0
    set ib_skillList[64] = 'ACmi'
    set ib_skillName[64] = "魔法免疫"
    set ib_skillCustom[64] = 0
    set ib_skillList[65] = 'ACmo'
    set ib_skillName[65] = "季风"
    set ib_skillCustom[65] = 0
    set ib_skillList[66] = 'ACmp'
    set ib_skillName[66] = "穿刺"
    set ib_skillCustom[66] = 0
    set ib_skillList[67] = 'ACnr'
    set ib_skillName[67] = "生命恢复光环"
    set ib_skillCustom[67] = 0
    set ib_skillList[68] = 'ACpa'
    set ib_skillName[68] = "寄生虫"
    set ib_skillCustom[68] = 0
    set ib_skillList[69] = 'ACps'
    set ib_skillName[69] = "占据"
    set ib_skillCustom[69] = 0
    set ib_skillList[70] = 'ACpu'
    set ib_skillName[70] = "净化"
    set ib_skillCustom[70] = 0
    set ib_skillList[71] = 'ACpv'
    set ib_skillName[71] = "粉碎"
    set ib_skillCustom[71] = 0
    set ib_skillList[72] = 'ACpy'
    set ib_skillName[72] = "变形术"
    set ib_skillCustom[72] = 0
    set ib_skillList[73] = 'ACr1'
    set ib_skillName[73] = "咆哮"
    set ib_skillCustom[73] = 0
    set ib_skillList[74] = 'ACr2'
    set ib_skillName[74] = "生命恢复"
    set ib_skillCustom[74] = 0
    set ib_skillList[75] = 'ACrd'
    set ib_skillName[75] = "复活死尸"
    set ib_skillCustom[75] = 0
    set ib_skillList[76] = 'ACrf'
    set ib_skillName[76] = "火焰雨"
    set ib_skillCustom[76] = 0
    set ib_skillList[77] = 'ACrg'
    set ib_skillName[77] = "火焰雨"
    set ib_skillCustom[77] = 0
    set ib_skillList[78] = 'ACrj'
    set ib_skillName[78] = "生命恢复"
    set ib_skillCustom[78] = 0
    set ib_skillList[79] = 'ACrk'
    set ib_skillName[79] = "抗性皮肤"
    set ib_skillCustom[79] = 0
endfunction
function IB_SkillFill1 takes nothing returns nothing
    set ib_skillList[80] = 'ACrn'
    set ib_skillName[80] = "重生"
    set ib_skillCustom[80] = 0
    set ib_skillList[81] = 'ACro'
    set ib_skillName[81] = "咆哮"
    set ib_skillCustom[81] = 0
    set ib_skillList[82] = 'ACs7'
    set ib_skillName[82] = "野兽幽魂"
    set ib_skillCustom[82] = 0
    set ib_skillList[83] = 'ACs8'
    set ib_skillName[83] = "灵兽"
    set ib_skillCustom[83] = 0
    set ib_skillList[84] = 'ACs9'
    set ib_skillName[84] = "野兽幽魂"
    set ib_skillCustom[84] = 0
    set ib_skillList[85] = 'ACsa'
    set ib_skillName[85] = "灼热之箭"
    set ib_skillCustom[85] = 0
    set ib_skillList[86] = 'ACsf'
    set ib_skillName[86] = "野兽幽魂"
    set ib_skillCustom[86] = 0
    set ib_skillList[87] = 'ACsh'
    set ib_skillName[87] = "震荡波"
    set ib_skillCustom[87] = 0
    set ib_skillList[88] = 'ACsi'
    set ib_skillName[88] = "沉默魔法"
    set ib_skillCustom[88] = 0
    set ib_skillList[89] = 'ACsk'
    set ib_skillName[89] = "抗性皮肤"
    set ib_skillCustom[89] = 0
    set ib_skillList[90] = 'ACsl'
    set ib_skillName[90] = "睡眠"
    set ib_skillCustom[90] = 0
    set ib_skillList[91] = 'ACsm'
    set ib_skillName[91] = "魔法吸吮"
    set ib_skillCustom[91] = 0
    set ib_skillList[92] = 'ACsp'
    set ib_skillName[92] = "睡眠"
    set ib_skillCustom[92] = 0
    set ib_skillList[93] = 'ACst'
    set ib_skillName[93] = "震荡波"
    set ib_skillCustom[93] = 0
    set ib_skillList[94] = 'ACsw'
    set ib_skillName[94] = "减速"
    set ib_skillCustom[94] = 0
    set ib_skillList[95] = 'ACt2'
    set ib_skillName[95] = "雷霆一击"
    set ib_skillCustom[95] = 0
    set ib_skillList[96] = 'ACtb'
    set ib_skillName[96] = "投石"
    set ib_skillCustom[96] = 0
    set ib_skillList[97] = 'ACtc'
    set ib_skillName[97] = "雷霆一击"
    set ib_skillCustom[97] = 0
    set ib_skillList[98] = 'ACtn'
    set ib_skillName[98] = "产卵触角"
    set ib_skillCustom[98] = 0
    set ib_skillList[99] = 'ACua'
    set ib_skillName[99] = "邪恶光环"
    set ib_skillCustom[99] = 0
    set ib_skillList[100] = 'ACuf'
    set ib_skillName[100] = "邪恶狂热"
    set ib_skillCustom[100] = 0
    set ib_skillList[101] = 'ACvp'
    set ib_skillName[101] = "吸血光环"
    set ib_skillCustom[101] = 0
    set ib_skillList[102] = 'ACvs'
    set ib_skillName[102] = "浸毒武器"
    set ib_skillCustom[102] = 0
    set ib_skillList[103] = 'ACwb'
    set ib_skillName[103] = "蛛网"
    set ib_skillCustom[103] = 0
    set ib_skillList[104] = 'ACwe'
    set ib_skillName[104] = "召唤海元素"
    set ib_skillCustom[104] = 0
    set ib_skillList[105] = 'AEIl'
    set ib_skillName[105] = "变身"
    set ib_skillCustom[105] = 0
    set ib_skillList[106] = 'AEah'
    set ib_skillName[106] = "荆棘光环"
    set ib_skillCustom[106] = 0
    set ib_skillList[107] = 'AEar'
    set ib_skillName[107] = "强击光环"
    set ib_skillCustom[107] = 0
    set ib_skillList[108] = 'AEbl'
    set ib_skillName[108] = "闪烁"
    set ib_skillCustom[108] = 0
    set ib_skillList[109] = 'AEbu'
    set ib_skillName[109] = "建造 (暗夜精灵)"
    set ib_skillCustom[109] = 0
    set ib_skillList[110] = 'AEer'
    set ib_skillName[110] = "纠缠根须"
    set ib_skillCustom[110] = 0
    set ib_skillList[111] = 'AEev'
    set ib_skillName[111] = "闪避"
    set ib_skillCustom[111] = 0
    set ib_skillList[112] = 'AEfk'
    set ib_skillName[112] = "刀阵旋风"
    set ib_skillCustom[112] = 0
    set ib_skillList[113] = 'AEfn'
    set ib_skillName[113] = "自然之力"
    set ib_skillCustom[113] = 0
    set ib_skillList[114] = 'AEim'
    set ib_skillName[114] = "献祭"
    set ib_skillCustom[114] = 0
    set ib_skillList[115] = 'AEmb'
    set ib_skillName[115] = "法力燃烧"
    set ib_skillCustom[115] = 0
    set ib_skillList[116] = 'AEme'
    set ib_skillName[116] = "变身"
    set ib_skillCustom[116] = 0
    set ib_skillList[117] = 'AEpa'
    set ib_skillName[117] = "毒箭"
    set ib_skillCustom[117] = 0
    set ib_skillList[118] = 'AEsb'
    set ib_skillName[118] = "群星坠落"
    set ib_skillCustom[118] = 0
    set ib_skillList[119] = 'AEsf'
    set ib_skillName[119] = "群星坠落"
    set ib_skillCustom[119] = 0
    set ib_skillList[120] = 'AEsh'
    set ib_skillName[120] = "暗影突袭"
    set ib_skillCustom[120] = 0
    set ib_skillList[121] = 'AEst'
    set ib_skillName[121] = "侦察"
    set ib_skillCustom[121] = 0
    set ib_skillList[122] = 'AEsv'
    set ib_skillName[122] = "复仇之魂"
    set ib_skillCustom[122] = 0
    set ib_skillList[123] = 'AEtq'
    set ib_skillName[123] = "宁静"
    set ib_skillCustom[123] = 0
    set ib_skillList[124] = 'AEvi'
    set ib_skillName[124] = "变身"
    set ib_skillCustom[124] = 0
    set ib_skillList[125] = 'AGbu'
    set ib_skillName[125] = "建造(娜迦)"
    set ib_skillCustom[125] = 0
    set ib_skillList[126] = 'AHab'
    set ib_skillName[126] = "辉煌光环"
    set ib_skillCustom[126] = 0
    set ib_skillList[127] = 'AHad'
    set ib_skillName[127] = "专注光环"
    set ib_skillCustom[127] = 0
    set ib_skillList[128] = 'AHav'
    set ib_skillName[128] = "天神下凡"
    set ib_skillCustom[128] = 0
    set ib_skillList[129] = 'AHbh'
    set ib_skillName[129] = "重击"
    set ib_skillCustom[129] = 0
    set ib_skillList[130] = 'AHbn'
    set ib_skillName[130] = "驱散"
    set ib_skillCustom[130] = 0
    set ib_skillList[131] = 'AHbu'
    set ib_skillName[131] = "建造(人族)"
    set ib_skillCustom[131] = 0
    set ib_skillList[132] = 'AHbz'
    set ib_skillName[132] = "暴风雪"
    set ib_skillCustom[132] = 0
    set ib_skillList[133] = 'AHca'
    set ib_skillName[133] = "冰冻冷箭"
    set ib_skillCustom[133] = 0
    set ib_skillList[134] = 'AHdr'
    set ib_skillName[134] = "魔法吸吮"
    set ib_skillCustom[134] = 0
    set ib_skillList[135] = 'AHds'
    set ib_skillName[135] = "神圣护甲"
    set ib_skillCustom[135] = 0
    set ib_skillList[136] = 'AHer'
    set ib_skillName[136] = "英雄"
    set ib_skillCustom[136] = 0
    set ib_skillList[137] = 'AHfa'
    set ib_skillName[137] = "灼热之箭"
    set ib_skillCustom[137] = 0
    set ib_skillList[138] = 'AHfs'
    set ib_skillName[138] = "烈焰风暴"
    set ib_skillCustom[138] = 0
    set ib_skillList[139] = 'AHhb'
    set ib_skillName[139] = "神圣之光"
    set ib_skillCustom[139] = 0
    set ib_skillList[140] = 'AHmt'
    set ib_skillName[140] = "群体传送"
    set ib_skillCustom[140] = 0
    set ib_skillList[141] = 'AHpx'
    set ib_skillName[141] = "火凤凰"
    set ib_skillCustom[141] = 0
    set ib_skillList[142] = 'AHre'
    set ib_skillName[142] = "复活"
    set ib_skillCustom[142] = 0
    set ib_skillList[143] = 'AHta'
    set ib_skillName[143] = "显示"
    set ib_skillCustom[143] = 0
    set ib_skillList[144] = 'AHtb'
    set ib_skillName[144] = "风暴之锤"
    set ib_skillCustom[144] = 0
    set ib_skillList[145] = 'AHtc'
    set ib_skillName[145] = "雷霆一击"
    set ib_skillCustom[145] = 0
    set ib_skillList[146] = 'AHwe'
    set ib_skillName[146] = "召唤水元素"
    set ib_skillCustom[146] = 0
    set ib_skillList[147] = 'AI2m'
    set ib_skillName[147] = "能增加魔法值的物品(200)"
    set ib_skillCustom[147] = 0
    set ib_skillList[148] = 'AIa1'
    set ib_skillName[148] = "能提高英雄属性的物品"
    set ib_skillCustom[148] = 0
    set ib_skillList[149] = 'AIa3'
    set ib_skillName[149] = "能提高英雄属性的物品"
    set ib_skillCustom[149] = 0
    set ib_skillList[150] = 'AIa4'
    set ib_skillName[150] = "能提高英雄属性的物品"
    set ib_skillCustom[150] = 0
    set ib_skillList[151] = 'AIa6'
    set ib_skillName[151] = "能提高英雄属性的物品"
    set ib_skillCustom[151] = 0
    set ib_skillList[152] = 'AIaa'
    set ib_skillName[152] = "能增加攻击力的物品"
    set ib_skillCustom[152] = 0
    set ib_skillList[153] = 'AIab'
    set ib_skillName[153] = "能提高英雄属性的物品"
    set ib_skillCustom[153] = 0
    set ib_skillList[154] = 'AIam'
    set ib_skillName[154] = "能增加敏捷度的物品"
    set ib_skillCustom[154] = 0
    set ib_skillList[155] = 'AIan'
    set ib_skillName[155] = "能操纵死尸的物品"
    set ib_skillCustom[155] = 0
    set ib_skillList[156] = 'AIas'
    set ib_skillName[156] = "能提高攻击速度的物品"
    set ib_skillCustom[156] = 0
    set ib_skillList[157] = 'AIat'
    set ib_skillName[157] = "增加攻击力的物品"
    set ib_skillCustom[157] = 0
    set ib_skillList[158] = 'AIaz'
    set ib_skillName[158] = "能提高英雄属性的物品"
    set ib_skillCustom[158] = 0
    set ib_skillList[159] = 'AIbb'
    set ib_skillName[159] = "建造微型铁匠铺"
    set ib_skillCustom[159] = 0
endfunction
function IB_SkillFill2 takes nothing returns nothing
    set ib_skillList[160] = 'AIbf'
    set ib_skillName[160] = "建造微型农场"
    set ib_skillCustom[160] = 0
    set ib_skillList[161] = 'AIbg'
    set ib_skillName[161] = "建造小型的大厅"
    set ib_skillCustom[161] = 0
    set ib_skillList[162] = 'AIbh'
    set ib_skillName[162] = "建造微型国王祭坛"
    set ib_skillCustom[162] = 0
    set ib_skillList[163] = 'AIbk'
    set ib_skillName[163] = "闪烁(物品等级)"
    set ib_skillCustom[163] = 0
    set ib_skillList[164] = 'AIbl'
    set ib_skillName[164] = "建造小型的城堡"
    set ib_skillCustom[164] = 0
    set ib_skillList[165] = 'AIbm'
    set ib_skillName[165] = "能增加魔法值的物品"
    set ib_skillCustom[165] = 0
    set ib_skillList[166] = 'AIbr'
    set ib_skillName[166] = "建造微型伐木场"
    set ib_skillCustom[166] = 0
    set ib_skillList[167] = 'AIbs'
    set ib_skillName[167] = "建造微型兵营"
    set ib_skillCustom[167] = 0
    set ib_skillList[168] = 'AIbt'
    set ib_skillName[168] = "建造小型的哨塔"
    set ib_skillCustom[168] = 0
    set ib_skillList[169] = 'AIbx'
    set ib_skillName[169] = "重击"
    set ib_skillCustom[169] = 0
    set ib_skillList[170] = 'AIcb'
    set ib_skillName[170] = "带有腐蚀攻击效果的物品"
    set ib_skillCustom[170] = 0
    set ib_skillList[171] = 'AIcf'
    set ib_skillName[171] = "具有献祭效果的物品"
    set ib_skillCustom[171] = 0
    set ib_skillList[172] = 'AIcl'
    set ib_skillName[172] = "闪电链"
    set ib_skillCustom[172] = 0
    set ib_skillList[173] = 'AIcm'
    set ib_skillName[173] = "控制魔法"
    set ib_skillCustom[173] = 0
    set ib_skillList[174] = 'AIco'
    set ib_skillName[174] = "命令物品"
    set ib_skillCustom[174] = 0
    set ib_skillList[175] = 'AIcs'
    set ib_skillName[175] = "致命一击"
    set ib_skillCustom[175] = 0
    set ib_skillList[176] = 'AIct'
    set ib_skillName[176] = "改变一天的时间"
    set ib_skillCustom[176] = 0
    set ib_skillList[177] = 'AIcy'
    set ib_skillName[177] = "飓风"
    set ib_skillCustom[177] = 0
    set ib_skillList[178] = 'AId0'
    set ib_skillName[178] = "能提高护甲的物品"
    set ib_skillCustom[178] = 0
    set ib_skillList[179] = 'AId1'
    set ib_skillName[179] = "能提高护甲的物品"
    set ib_skillCustom[179] = 0
    set ib_skillList[180] = 'AId2'
    set ib_skillName[180] = "能提高护甲的物品"
    set ib_skillCustom[180] = 0
    set ib_skillList[181] = 'AId3'
    set ib_skillName[181] = "能提高护甲的物品"
    set ib_skillCustom[181] = 0
    set ib_skillList[182] = 'AId4'
    set ib_skillName[182] = "能提高护甲的物品"
    set ib_skillCustom[182] = 0
    set ib_skillList[183] = 'AId5'
    set ib_skillName[183] = "能提高护甲的物品"
    set ib_skillCustom[183] = 0
    set ib_skillList[184] = 'AId7'
    set ib_skillName[184] = "能加强护甲的物品"
    set ib_skillCustom[184] = 0
    set ib_skillList[185] = 'AId8'
    set ib_skillName[185] = "能提高护甲的物品"
    set ib_skillCustom[185] = 0
    set ib_skillList[186] = 'AIda'
    set ib_skillName[186] = "能暂时提高一定范围内所有单位护甲的物品"
    set ib_skillCustom[186] = 0
    set ib_skillList[187] = 'AIdb'
    set ib_skillName[187] = "能暂时加强范围内所有单位护甲的物品"
    set ib_skillCustom[187] = 0
    set ib_skillList[188] = 'AIdc'
    set ib_skillName[188] = "带有锁链驱逐效果的物品"
    set ib_skillCustom[188] = 0
    set ib_skillList[189] = 'AIdd'
    set ib_skillName[189] = "passive defense"
    set ib_skillCustom[189] = 0
    set ib_skillList[190] = 'AIde'
    set ib_skillName[190] = "能增加护甲的物品"
    set ib_skillCustom[190] = 0
    set ib_skillList[191] = 'AIdf'
    set ib_skillName[191] = "能带有黑箭攻击伤害的物品"
    set ib_skillCustom[191] = 0
    set ib_skillList[192] = 'AIdi'
    set ib_skillName[192] = "具有驱逐魔法效果的物品"
    set ib_skillCustom[192] = 0
    set ib_skillList[193] = 'AIdm'
    set ib_skillName[193] = "能对范围内的树木/墙壁造成伤害的物品"
    set ib_skillCustom[193] = 0
    set ib_skillList[194] = 'AIdn'
    set ib_skillName[194] = "影子之球 技能"
    set ib_skillCustom[194] = 0
    set ib_skillList[195] = 'AIdp'
    set ib_skillName[195] = "死亡契约"
    set ib_skillCustom[195] = 0
    set ib_skillList[196] = 'AIds'
    set ib_skillName[196] = "具有驱逐魔法效果的物品"
    set ib_skillCustom[196] = 0
    set ib_skillList[197] = 'AIdv'
    set ib_skillName[197] = "物品神圣护甲"
    set ib_skillCustom[197] = 0
    set ib_skillList[198] = 'AIe2'
    set ib_skillName[198] = "能获取经验值的物品"
    set ib_skillCustom[198] = 0
    set ib_skillList[199] = 'AIem'
    set ib_skillName[199] = "能获取经验值的物品"
    set ib_skillCustom[199] = 0
    set ib_skillList[200] = 'AIev'
    set ib_skillName[200] = "闪避"
    set ib_skillCustom[200] = 0
    set ib_skillList[201] = 'AIfa'
    set ib_skillName[201] = "信号枪"
    set ib_skillCustom[201] = 0
    set ib_skillList[202] = 'AIfb'
    set ib_skillName[202] = "能带有火焰伤害的物品"
    set ib_skillCustom[202] = 0
    set ib_skillList[203] = 'AIfc'
    set ib_skillName[203] = "飞行地毯"
    set ib_skillCustom[203] = 0
    set ib_skillList[204] = 'AIfd'
    set ib_skillName[204] = "能召唤红龙的物品"
    set ib_skillCustom[204] = 0
    set ib_skillList[205] = 'AIfe'
    set ib_skillName[205] = "抢夺旗帜"
    set ib_skillCustom[205] = 0
    set ib_skillList[206] = 'AIff'
    set ib_skillName[206] = "能召唤熊怪的物品"
    set ib_skillCustom[206] = 0
    set ib_skillList[207] = 'AIfg'
    set ib_skillName[207] = "乌云技能"
    set ib_skillCustom[207] = 0
    set ib_skillList[208] = 'AIfh'
    set ib_skillName[208] = "能召唤地狱犬的物品"
    set ib_skillCustom[208] = 0
    set ib_skillList[209] = 'AIfi'
    set ib_skillName[209] = "霹雳闪电物品"
    set ib_skillCustom[209] = 0
    set ib_skillList[210] = 'AIfl'
    set ib_skillName[210] = "抢夺旗帜"
    set ib_skillCustom[210] = 0
    set ib_skillList[211] = 'AIfm'
    set ib_skillName[211] = "抢夺旗帜"
    set ib_skillCustom[211] = 0
    set ib_skillList[212] = 'AIfn'
    set ib_skillName[212] = "抢夺旗帜"
    set ib_skillCustom[212] = 0
    set ib_skillList[213] = 'AIfo'
    set ib_skillName[213] = "抢夺旗帜"
    set ib_skillCustom[213] = 0
    set ib_skillList[214] = 'AIfr'
    set ib_skillName[214] = "能召唤岩石傀儡的物品"
    set ib_skillCustom[214] = 0
    set ib_skillList[215] = 'AIfs'
    set ib_skillName[215] = "能召唤骷髅战士的物品"
    set ib_skillCustom[215] = 0
    set ib_skillList[216] = 'AIft'
    set ib_skillName[216] = "近战攻击带有冰冻伤害"
    set ib_skillCustom[216] = 0
    set ib_skillList[217] = 'AIfu'
    set ib_skillName[217] = "能召唤毁灭守卫的物品"
    set ib_skillCustom[217] = 0
    set ib_skillList[218] = 'AIfw'
    set ib_skillName[218] = "近战攻击带有火焰伤害"
    set ib_skillCustom[218] = 0
    set ib_skillList[219] = 'AIfx'
    set ib_skillName[219] = "物品兽族战斗标准"
    set ib_skillCustom[219] = 0
    set ib_skillList[220] = 'AIfz'
    set ib_skillName[220] = "死亡之指"
    set ib_skillCustom[220] = 0
    set ib_skillList[221] = 'AIgd'
    set ib_skillName[221] = "能带有火焰伤害的物品"
    set ib_skillCustom[221] = 0
    set ib_skillList[222] = 'AIgf'
    set ib_skillName[222] = "防御浮雕"
    set ib_skillCustom[222] = 0
    set ib_skillList[223] = 'AIgm'
    set ib_skillName[223] = "能增加敏捷度的物品"
    set ib_skillCustom[223] = 0
    set ib_skillList[224] = 'AIgo'
    set ib_skillName[224] = "金箱子"
    set ib_skillCustom[224] = 0
    set ib_skillList[225] = 'AIgu'
    set ib_skillName[225] = "防御浮雕"
    set ib_skillCustom[225] = 0
    set ib_skillList[226] = 'AIgx'
    set ib_skillName[226] = "恢复光环"
    set ib_skillCustom[226] = 0
    set ib_skillList[227] = 'AIh1'
    set ib_skillName[227] = "具有医疗效果的物品"
    set ib_skillCustom[227] = 0
    set ib_skillList[228] = 'AIh2'
    set ib_skillName[228] = "具有医疗效果的物品"
    set ib_skillCustom[228] = 0
    set ib_skillList[229] = 'AIh3'
    set ib_skillName[229] = "最小的医疗能力"
    set ib_skillCustom[229] = 0
    set ib_skillList[230] = 'AIha'
    set ib_skillName[230] = "能进行范围医疗的物品"
    set ib_skillCustom[230] = 0
    set ib_skillList[231] = 'AIhb'
    set ib_skillName[231] = "能进行范围医疗的物品"
    set ib_skillCustom[231] = 0
    set ib_skillList[232] = 'AIhe'
    set ib_skillName[232] = "具有医疗效果的物品"
    set ib_skillCustom[232] = 0
    set ib_skillList[233] = 'AIhl'
    set ib_skillName[233] = "神圣之光"
    set ib_skillCustom[233] = 0
    set ib_skillList[234] = 'AIhw'
    set ib_skillName[234] = "治疗守卫"
    set ib_skillCustom[234] = 0
    set ib_skillList[235] = 'AIhx'
    set ib_skillName[235] = "具有医疗效果的物品"
    set ib_skillCustom[235] = 0
    set ib_skillList[236] = 'AIi1'
    set ib_skillName[236] = "能提高英雄属性的物品"
    set ib_skillCustom[236] = 0
    set ib_skillList[237] = 'AIi3'
    set ib_skillName[237] = "能提高英雄属性的物品"
    set ib_skillCustom[237] = 0
    set ib_skillList[238] = 'AIi4'
    set ib_skillName[238] = "能提高英雄属性的物品"
    set ib_skillCustom[238] = 0
    set ib_skillList[239] = 'AIi6'
    set ib_skillName[239] = "能提高英雄属性的物品"
    set ib_skillCustom[239] = 0
endfunction
function IB_SkillFill3 takes nothing returns nothing
    set ib_skillList[240] = 'AIil'
    set ib_skillName[240] = "幻象物品"
    set ib_skillCustom[240] = 0
    set ib_skillList[241] = 'AIim'
    set ib_skillName[241] = "能提高智力的物品"
    set ib_skillCustom[241] = 0
    set ib_skillList[242] = 'AIir'
    set ib_skillName[242] = "能召唤冰冻幽灵的物品"
    set ib_skillCustom[242] = 0
    set ib_skillList[243] = 'AIl1'
    set ib_skillName[243] = "能增加生命值的物品"
    set ib_skillCustom[243] = 0
    set ib_skillList[244] = 'AIl2'
    set ib_skillName[244] = "能增加生命值的物品"
    set ib_skillCustom[244] = 0
    set ib_skillList[245] = 'AIlb'
    set ib_skillName[245] = "能带有闪电伤害的物品"
    set ib_skillCustom[245] = 0
    set ib_skillList[246] = 'AIlf'
    set ib_skillName[246] = "能增加生命值的物品"
    set ib_skillCustom[246] = 0
    set ib_skillList[247] = 'AIll'
    set ib_skillName[247] = "闪电之球(新的)"
    set ib_skillCustom[247] = 0
    set ib_skillList[248] = 'AIlm'
    set ib_skillName[248] = "能提高等级的物品"
    set ib_skillCustom[248] = 0
    set ib_skillList[249] = 'AIlp'
    set ib_skillName[249] = "带有净化效果的物品"
    set ib_skillCustom[249] = 0
    set ib_skillList[250] = 'AIls'
    set ib_skillName[250] = "闪电护盾"
    set ib_skillCustom[250] = 0
    set ib_skillList[251] = 'AIlu'
    set ib_skillName[251] = "木材堆"
    set ib_skillCustom[251] = 0
    set ib_skillList[252] = 'AIlx'
    set ib_skillName[252] = "近战攻击带有闪电伤害"
    set ib_skillCustom[252] = 0
    set ib_skillList[253] = 'AIlz'
    set ib_skillName[253] = "能增加生命值的物品"
    set ib_skillCustom[253] = 0
    set ib_skillList[254] = 'AIm1'
    set ib_skillName[254] = "能增加魔法恢复速度的物品"
    set ib_skillCustom[254] = 0
    set ib_skillList[255] = 'AIm2'
    set ib_skillName[255] = "能增加魔法恢复速度的物品"
    set ib_skillCustom[255] = 0
    set ib_skillList[256] = 'AIma'
    set ib_skillName[256] = "能增加魔法恢复速度的物品"
    set ib_skillCustom[256] = 0
    set ib_skillList[257] = 'AImb'
    set ib_skillName[257] = "能增加魔法值的物品"
    set ib_skillCustom[257] = 0
    set ib_skillList[258] = 'AImh'
    set ib_skillName[258] = "能永久增加生命值的物品"
    set ib_skillCustom[258] = 0
    set ib_skillList[259] = 'AImi'
    set ib_skillName[259] = "能增加生命值的物品"
    set ib_skillCustom[259] = 0
    set ib_skillList[260] = 'AIml'
    set ib_skillName[260] = "能增加生命值的物品"
    set ib_skillCustom[260] = 0
    set ib_skillList[261] = 'AImm'
    set ib_skillName[261] = "能增加魔法值的物品"
    set ib_skillCustom[261] = 0
    set ib_skillList[262] = 'AImo'
    set ib_skillName[262] = "怪兽诱捕守卫"
    set ib_skillCustom[262] = 0
    set ib_skillList[263] = 'AImr'
    set ib_skillName[263] = "能提高一定范围内所有单位魔法值的物品"
    set ib_skillCustom[263] = 0
    set ib_skillList[264] = 'AIms'
    set ib_skillName[264] = "能提高移动速度的物品"
    set ib_skillCustom[264] = 0
    set ib_skillList[265] = 'AImt'
    set ib_skillName[265] = "传送权杖"
    set ib_skillCustom[265] = 0
    set ib_skillList[266] = 'AImv'
    set ib_skillName[266] = "能增加魔法值的物品(75)"
    set ib_skillCustom[266] = 0
    set ib_skillList[267] = 'AImx'
    set ib_skillName[267] = "魔法免疫"
    set ib_skillCustom[267] = 0
    set ib_skillList[268] = 'AImz'
    set ib_skillName[268] = "能增加魔法值的物品(100)"
    set ib_skillCustom[268] = 0
    set ib_skillList[269] = 'AInd'
    set ib_skillName[269] = "鼓舞"
    set ib_skillCustom[269] = 0
    set ib_skillList[270] = 'AInm'
    set ib_skillName[270] = "能增加力量的物品"
    set ib_skillCustom[270] = 0
    set ib_skillList[271] = 'AInv'
    set ib_skillName[271] = "物品栏"
    set ib_skillCustom[271] = 0
    set ib_skillList[272] = 'AIob'
    set ib_skillName[272] = "带有霜冻攻击效果的物品"
    set ib_skillCustom[272] = 0
    set ib_skillList[273] = 'AIos'
    set ib_skillName[273] = "减速"
    set ib_skillCustom[273] = 0
    set ib_skillList[274] = 'AIp1'
    set ib_skillName[274] = "普通物品-回复效果"
    set ib_skillCustom[274] = 0
    set ib_skillList[275] = 'AIp2'
    set ib_skillName[275] = "普通物品-回复效果"
    set ib_skillCustom[275] = 0
    set ib_skillList[276] = 'AIp3'
    set ib_skillName[276] = "普通物品-回复效果"
    set ib_skillCustom[276] = 0
    set ib_skillList[277] = 'AIp4'
    set ib_skillName[277] = "普通物品-回复效果"
    set ib_skillCustom[277] = 0
    set ib_skillList[278] = 'AIp5'
    set ib_skillName[278] = "普通物品-回复效果"
    set ib_skillCustom[278] = 0
    set ib_skillList[279] = 'AIp6'
    set ib_skillName[279] = "普通物品-回复效果"
    set ib_skillCustom[279] = 0
    set ib_skillList[280] = 'AIpb'
    set ib_skillName[280] = "带有毒药效果的物品"
    set ib_skillCustom[280] = 0
    set ib_skillList[281] = 'AIpg'
    set ib_skillName[281] = "带有净化效果的物品"
    set ib_skillCustom[281] = 0
    set ib_skillList[282] = 'AIpl'
    set ib_skillName[282] = "小净化药水"
    set ib_skillCustom[282] = 0
    set ib_skillList[283] = 'AIpm'
    set ib_skillName[283] = "能置放地精地雷的物品"
    set ib_skillCustom[283] = 0
    set ib_skillList[284] = 'AIpr'
    set ib_skillName[284] = "净化药水"
    set ib_skillCustom[284] = 0
    set ib_skillList[285] = 'AIps'
    set ib_skillName[285] = "带有净化效果的物品"
    set ib_skillCustom[285] = 0
    set ib_skillList[286] = 'AIpv'
    set ib_skillName[286] = "吸血药水"
    set ib_skillCustom[286] = 0
    set ib_skillList[287] = 'AIpx'
    set ib_skillName[287] = "能永久增加生命值的物品"
    set ib_skillCustom[287] = 0
    set ib_skillList[288] = 'AIpz'
    set ib_skillName[288] = "企鹅怪兽"
    set ib_skillCustom[288] = 0
    set ib_skillList[289] = 'AIra'
    set ib_skillName[289] = "能提高一定范围内所有单位魔法值和生命值的物品"
    set ib_skillCustom[289] = 0
    set ib_skillList[290] = 'AIrb'
    set ib_skillName[290] = "重生"
    set ib_skillCustom[290] = 0
    set ib_skillList[291] = 'AIrc'
    set ib_skillName[291] = "具有重生效果的物品"
    set ib_skillCustom[291] = 0
    set ib_skillList[292] = 'AIrd'
    set ib_skillName[292] = "复活死尸(物品)"
    set ib_skillCustom[292] = 0
    set ib_skillList[293] = 'AIre'
    set ib_skillName[293] = "能进行医疗和增加魔法值的单位"
    set ib_skillCustom[293] = 0
    set ib_skillList[294] = 'AIri'
    set ib_skillName[294] = "随机物品"
    set ib_skillCustom[294] = 0
    set ib_skillList[295] = 'AIrl'
    set ib_skillName[295] = "医疗剂"
    set ib_skillCustom[295] = 0
    set ib_skillList[296] = 'AIrm'
    set ib_skillName[296] = "能增加魔法恢复速度的物品"
    set ib_skillCustom[296] = 0
    set ib_skillList[297] = 'AIrr'
    set ib_skillName[297] = "咆哮"
    set ib_skillCustom[297] = 0
    set ib_skillList[298] = 'AIrs'
    set ib_skillName[298] = "具有复活效果的物品"
    set ib_skillCustom[298] = 0
    set ib_skillList[299] = 'AIrt'
    set ib_skillName[299] = "召唤物品"
    set ib_skillCustom[299] = 0
    set ib_skillList[300] = 'AIrv'
    set ib_skillName[300] = "能显示整个地图的物品"
    set ib_skillCustom[300] = 0
    set ib_skillList[301] = 'AIrx'
    set ib_skillName[301] = "具有复活效果的物品"
    set ib_skillCustom[301] = 0
    set ib_skillList[302] = 'AIs1'
    set ib_skillName[302] = "能提高英雄属性的物品"
    set ib_skillCustom[302] = 0
    set ib_skillList[303] = 'AIs2'
    set ib_skillName[303] = "能提高进攻速度的物品"
    set ib_skillCustom[303] = 0
    set ib_skillList[304] = 'AIs3'
    set ib_skillName[304] = "能提高英雄属性的物品"
    set ib_skillCustom[304] = 0
    set ib_skillList[305] = 'AIs4'
    set ib_skillName[305] = "能提高英雄属性的物品"
    set ib_skillCustom[305] = 0
    set ib_skillList[306] = 'AIs6'
    set ib_skillName[306] = "能提高英雄属性的物品"
    set ib_skillCustom[306] = 0
    set ib_skillList[307] = 'AIsa'
    set ib_skillName[307] = "加速卷轴"
    set ib_skillCustom[307] = 0
    set ib_skillList[308] = 'AIsb'
    set ib_skillName[308] = "减速之球"
    set ib_skillCustom[308] = 0
    set ib_skillList[309] = 'AIse'
    set ib_skillName[309] = "物品沉默"
    set ib_skillCustom[309] = 0
    set ib_skillList[310] = 'AIsh'
    set ib_skillName[310] = "召唤巨魔猎头者"
    set ib_skillCustom[310] = 0
    set ib_skillList[311] = 'AIsi'
    set ib_skillName[311] = "能提高视野范围的物品"
    set ib_skillCustom[311] = 0
    set ib_skillList[312] = 'AIsl'
    set ib_skillName[312] = "恢复卷轴"
    set ib_skillCustom[312] = 0
    set ib_skillList[313] = 'AIsm'
    set ib_skillName[313] = "能增加力量的物品"
    set ib_skillCustom[313] = 0
    set ib_skillList[314] = 'AIso'
    set ib_skillName[314] = "能盗取单位灵魂的物品"
    set ib_skillCustom[314] = 0
    set ib_skillList[315] = 'AIsp'
    set ib_skillName[315] = "能暂时加快移动速度的物品"
    set ib_skillCustom[315] = 0
    set ib_skillList[316] = 'AIsr'
    set ib_skillName[316] = "魔法伤害减少"
    set ib_skillCustom[316] = 0
    set ib_skillList[317] = 'AIsw'
    set ib_skillName[317] = "岗哨守卫"
    set ib_skillCustom[317] = 0
    set ib_skillList[318] = 'AIsx'
    set ib_skillName[318] = "能提高攻击速度的物品"
    set ib_skillCustom[318] = 0
    set ib_skillList[319] = 'AIsz'
    set ib_skillName[319] = "慢性毒药"
    set ib_skillCustom[319] = 0
endfunction
function IB_SkillFill4 takes nothing returns nothing
    set ib_skillList[320] = 'AIt6'
    set ib_skillName[320] = "增加攻击力的物品"
    set ib_skillCustom[320] = 0
    set ib_skillList[321] = 'AIt9'
    set ib_skillName[321] = "增加攻击力的物品"
    set ib_skillCustom[321] = 0
    set ib_skillList[322] = 'AIta'
    set ib_skillName[322] = "能探测一定区域的物品"
    set ib_skillCustom[322] = 0
    set ib_skillList[323] = 'AItb'
    set ib_skillName[323] = "尘土之影"
    set ib_skillCustom[323] = 0
    set ib_skillList[324] = 'AItc'
    set ib_skillName[324] = "增加攻击力的物品"
    set ib_skillCustom[324] = 0
    set ib_skillList[325] = 'AItf'
    set ib_skillName[325] = "增加攻击力的物品"
    set ib_skillCustom[325] = 0
    set ib_skillList[326] = 'AItg'
    set ib_skillName[326] = "增加攻击力的物品"
    set ib_skillCustom[326] = 0
    set ib_skillList[327] = 'AIth'
    set ib_skillName[327] = "增加攻击力的物品"
    set ib_skillCustom[327] = 0
    set ib_skillList[328] = 'AIti'
    set ib_skillName[328] = "增加攻击力的物品"
    set ib_skillCustom[328] = 0
    set ib_skillList[329] = 'AItj'
    set ib_skillName[329] = "增加攻击力的物品"
    set ib_skillCustom[329] = 0
    set ib_skillList[330] = 'AItk'
    set ib_skillName[330] = "增加攻击力的物品"
    set ib_skillCustom[330] = 0
    set ib_skillList[331] = 'AItl'
    set ib_skillName[331] = "增加攻击力的物品"
    set ib_skillCustom[331] = 0
    set ib_skillList[332] = 'AItm'
    set ib_skillName[332] = "能提高智力的物品"
    set ib_skillCustom[332] = 0
    set ib_skillList[333] = 'AItn'
    set ib_skillName[333] = "增加攻击力的物品"
    set ib_skillCustom[333] = 0
    set ib_skillList[334] = 'AItp'
    set ib_skillName[334] = "回城卷轴物品"
    set ib_skillCustom[334] = 0
    set ib_skillList[335] = 'AItx'
    set ib_skillName[335] = "增加攻击力的物品"
    set ib_skillCustom[335] = 0
    set ib_skillList[336] = 'AIuf'
    set ib_skillName[336] = "邪恶狂热"
    set ib_skillCustom[336] = 0
    set ib_skillList[337] = 'AIuv'
    set ib_skillName[337] = "夜视能力"
    set ib_skillCustom[337] = 0
    set ib_skillList[338] = 'AIuw'
    set ib_skillName[338] = "能召唤熊怪战士的物品"
    set ib_skillCustom[338] = 0
    set ib_skillList[339] = 'AIv1'
    set ib_skillName[339] = "能让单位暂时隐身的物品"
    set ib_skillCustom[339] = 0
    set ib_skillList[340] = 'AIv2'
    set ib_skillName[340] = "能让单位暂时隐身的物品"
    set ib_skillCustom[340] = 0
    set ib_skillList[341] = 'AIva'
    set ib_skillName[341] = "能盗取生命值的物品"
    set ib_skillCustom[341] = 0
    set ib_skillList[342] = 'AIvi'
    set ib_skillName[342] = "能让单位暂时隐身的物品"
    set ib_skillCustom[342] = 0
    set ib_skillList[343] = 'AIvl'
    set ib_skillName[343] = "能让单位暂时无敌的物品"
    set ib_skillCustom[343] = 0
    set ib_skillList[344] = 'AIvu'
    set ib_skillName[344] = "能让单位暂时无敌的物品"
    set ib_skillCustom[344] = 0
    set ib_skillList[345] = 'AIwb'
    set ib_skillName[345] = "带有蛛网技能的物品"
    set ib_skillCustom[345] = 0
    set ib_skillList[346] = 'AIwm'
    set ib_skillName[346] = "水奴"
    set ib_skillCustom[346] = 0
    set ib_skillList[347] = 'AIx1'
    set ib_skillName[347] = "能提高英雄属性的物品"
    set ib_skillCustom[347] = 0
    set ib_skillList[348] = 'AIx2'
    set ib_skillName[348] = "能提高英雄属性的物品"
    set ib_skillCustom[348] = 0
    set ib_skillList[349] = 'AIx5'
    set ib_skillName[349] = "能提高英雄属性的物品"
    set ib_skillCustom[349] = 0
    set ib_skillList[350] = 'AIxk'
    set ib_skillName[350] = "狂暴愤怒"
    set ib_skillCustom[350] = 0
    set ib_skillList[351] = 'AIxm'
    set ib_skillName[351] = "能提高英雄三个属性的物品"
    set ib_skillCustom[351] = 0
    set ib_skillList[352] = 'AIxs'
    set ib_skillName[352] = "具有反魔法盾的物品"
    set ib_skillCustom[352] = 0
    set ib_skillList[353] = 'AIzb'
    set ib_skillName[353] = "带有冰冻攻击伤害的物品"
    set ib_skillCustom[353] = 0
    set ib_skillList[354] = 'ANab'
    set ib_skillName[354] = "酸性炸弹"
    set ib_skillCustom[354] = 0
    set ib_skillList[355] = 'ANak'
    set ib_skillName[355] = "刚毛飞射"
    set ib_skillCustom[355] = 0
    set ib_skillList[356] = 'ANav'
    set ib_skillName[356] = "天神下凡"
    set ib_skillCustom[356] = 0
    set ib_skillList[357] = 'ANb2'
    set ib_skillName[357] = "重击"
    set ib_skillCustom[357] = 0
    set ib_skillList[358] = 'ANba'
    set ib_skillName[358] = "黑暗之箭"
    set ib_skillCustom[358] = 0
    set ib_skillList[359] = 'ANbf'
    set ib_skillName[359] = "火焰呼吸"
    set ib_skillCustom[359] = 0
    set ib_skillList[360] = 'ANbh'
    set ib_skillName[360] = "重击"
    set ib_skillCustom[360] = 0
    set ib_skillList[361] = 'ANbl'
    set ib_skillName[361] = "闪烁"
    set ib_skillCustom[361] = 0
    set ib_skillList[362] = 'ANbr'
    set ib_skillName[362] = "战争咆哮"
    set ib_skillCustom[362] = 0
    set ib_skillList[363] = 'ANbs'
    set ib_skillName[363] = "黑暗之球"
    set ib_skillCustom[363] = 0
    set ib_skillList[364] = 'ANbu'
    set ib_skillName[364] = "建造(中立)"
    set ib_skillCustom[364] = 0
    set ib_skillList[365] = 'ANc1'
    set ib_skillName[365] = "火箭群"
    set ib_skillCustom[365] = 0
    set ib_skillList[366] = 'ANc2'
    set ib_skillName[366] = "火箭群"
    set ib_skillCustom[366] = 0
    set ib_skillList[367] = 'ANc3'
    set ib_skillName[367] = "火箭群"
    set ib_skillCustom[367] = 0
    set ib_skillList[368] = 'ANca'
    set ib_skillName[368] = "分裂攻击"
    set ib_skillCustom[368] = 0
    set ib_skillList[369] = 'ANcf'
    set ib_skillName[369] = "火焰呼吸"
    set ib_skillCustom[369] = 0
    set ib_skillList[370] = 'ANch'
    set ib_skillName[370] = "符咒"
    set ib_skillCustom[370] = 0
    set ib_skillList[371] = 'ANcl'
    set ib_skillName[371] = "通魔"
    set ib_skillCustom[371] = 0
    set ib_skillList[372] = 'ANcr'
    set ib_skillName[372] = "化学风暴"
    set ib_skillCustom[372] = 0
    set ib_skillList[373] = 'ANcs'
    set ib_skillName[373] = "火箭群"
    set ib_skillCustom[373] = 0
    set ib_skillList[374] = 'ANd1'
    set ib_skillName[374] = "粉碎"
    set ib_skillCustom[374] = 0
    set ib_skillList[375] = 'ANd2'
    set ib_skillName[375] = "粉碎"
    set ib_skillCustom[375] = 0
    set ib_skillList[376] = 'ANd3'
    set ib_skillName[376] = "粉碎"
    set ib_skillCustom[376] = 0
    set ib_skillList[377] = 'ANdb'
    set ib_skillName[377] = "醉拳"
    set ib_skillCustom[377] = 0
    set ib_skillList[378] = 'ANdc'
    set ib_skillName[378] = "黑暗转换"
    set ib_skillCustom[378] = 0
    set ib_skillList[379] = 'ANde'
    set ib_skillName[379] = "粉碎"
    set ib_skillCustom[379] = 0
    set ib_skillList[380] = 'ANdh'
    set ib_skillName[380] = "醉酒云雾"
    set ib_skillCustom[380] = 0
    set ib_skillList[381] = 'ANdo'
    set ib_skillName[381] = "末日审判"
    set ib_skillCustom[381] = 0
    set ib_skillList[382] = 'ANdp'
    set ib_skillName[382] = "黑暗之门"
    set ib_skillCustom[382] = 0
    set ib_skillList[383] = 'ANdr'
    set ib_skillName[383] = "生命汲取"
    set ib_skillCustom[383] = 0
    set ib_skillList[384] = 'ANef'
    set ib_skillName[384] = "\"火土风暴\""
    set ib_skillCustom[384] = 0
    set ib_skillList[385] = 'ANeg'
    set ib_skillName[385] = "工程升级"
    set ib_skillCustom[385] = 0
    set ib_skillList[386] = 'ANen'
    set ib_skillName[386] = "诱捕"
    set ib_skillCustom[386] = 0
    set ib_skillList[387] = 'ANf1'
    set ib_skillName[387] = "工厂"
    set ib_skillCustom[387] = 0
    set ib_skillList[388] = 'ANf2'
    set ib_skillName[388] = "工厂"
    set ib_skillCustom[388] = 0
    set ib_skillList[389] = 'ANf3'
    set ib_skillName[389] = "工厂"
    set ib_skillCustom[389] = 0
    set ib_skillList[390] = 'ANfa'
    set ib_skillName[390] = "霜冻之箭"
    set ib_skillCustom[390] = 0
    set ib_skillList[391] = 'ANfb'
    set ib_skillName[391] = "霹雳闪电"
    set ib_skillCustom[391] = 0
    set ib_skillList[392] = 'ANfd'
    set ib_skillName[392] = "死亡之指"
    set ib_skillCustom[392] = 0
    set ib_skillList[393] = 'ANfl'
    set ib_skillName[393] = "叉状闪电"
    set ib_skillCustom[393] = 0
    set ib_skillList[394] = 'ANfs'
    set ib_skillName[394] = "烈焰风暴"
    set ib_skillCustom[394] = 0
    set ib_skillList[395] = 'ANfy'
    set ib_skillName[395] = "工厂"
    set ib_skillCustom[395] = 0
    set ib_skillList[396] = 'ANg1'
    set ib_skillName[396] = "机器人地精"
    set ib_skillCustom[396] = 0
    set ib_skillList[397] = 'ANg2'
    set ib_skillName[397] = "机器人地精"
    set ib_skillCustom[397] = 0
    set ib_skillList[398] = 'ANg3'
    set ib_skillName[398] = "机器人地精"
    set ib_skillCustom[398] = 0
    set ib_skillList[399] = 'ANgl'
    set ib_skillName[399] = "用黄金交换木材"
    set ib_skillCustom[399] = 0
endfunction
function IB_SkillFill5 takes nothing returns nothing
    set ib_skillList[400] = 'ANha'
    set ib_skillName[400] = "采集"
    set ib_skillCustom[400] = 0
    set ib_skillList[401] = 'ANhs'
    set ib_skillName[401] = "医疗气雾"
    set ib_skillCustom[401] = 0
    set ib_skillList[402] = 'ANht'
    set ib_skillName[402] = "恐怖嚎叫"
    set ib_skillCustom[402] = 0
    set ib_skillList[403] = 'ANhw'
    set ib_skillName[403] = "医疗波"
    set ib_skillCustom[403] = 0
    set ib_skillList[404] = 'ANhx'
    set ib_skillName[404] = "妖术"
    set ib_skillCustom[404] = 0
    set ib_skillList[405] = 'ANia'
    set ib_skillName[405] = "燃灰"
    set ib_skillCustom[405] = 0
    set ib_skillList[406] = 'ANic'
    set ib_skillName[406] = "燃灰"
    set ib_skillCustom[406] = 0
    set ib_skillList[407] = 'ANin'
    set ib_skillName[407] = "地狱火"
    set ib_skillCustom[407] = 0
    set ib_skillList[408] = 'ANlg'
    set ib_skillName[408] = "用木材交换黄金"
    set ib_skillCustom[408] = 0
    set ib_skillList[409] = 'ANlm'
    set ib_skillName[409] = "召唤炎魔"
    set ib_skillCustom[409] = 0
    set ib_skillList[410] = 'ANmo'
    set ib_skillName[410] = "季风"
    set ib_skillCustom[410] = 0
    set ib_skillList[411] = 'ANmr'
    set ib_skillName[411] = "心灵腐烂"
    set ib_skillCustom[411] = 0
    set ib_skillList[412] = 'ANms'
    set ib_skillName[412] = "魔法护盾"
    set ib_skillCustom[412] = 0
    set ib_skillList[413] = 'ANpa'
    set ib_skillName[413] = "寄生虫"
    set ib_skillCustom[413] = 0
    set ib_skillList[414] = 'ANpi'
    set ib_skillName[414] = "永久的献祭"
    set ib_skillCustom[414] = 0
    set ib_skillList[415] = 'ANpr'
    set ib_skillName[415] = "保存权杖"
    set ib_skillCustom[415] = 0
    set ib_skillList[416] = 'ANr2'
    set ib_skillName[416] = "重生"
    set ib_skillCustom[416] = 0
    set ib_skillList[417] = 'ANr3'
    set ib_skillName[417] = "混乱之雨"
    set ib_skillCustom[417] = 0
    set ib_skillList[418] = 'ANrc'
    set ib_skillName[418] = "混乱之雨"
    set ib_skillCustom[418] = 0
    set ib_skillList[419] = 'ANre'
    set ib_skillName[419] = "魔法恢复光环"
    set ib_skillCustom[419] = 0
    set ib_skillList[420] = 'ANrf'
    set ib_skillName[420] = "火焰雨"
    set ib_skillCustom[420] = 0
    set ib_skillList[421] = 'ANrg'
    set ib_skillName[421] = "机器人地精"
    set ib_skillCustom[421] = 0
    set ib_skillList[422] = 'ANrl'
    set ib_skillName[422] = "生命值恢复速度"
    set ib_skillCustom[422] = 0
    set ib_skillList[423] = 'ANrn'
    set ib_skillName[423] = "重生"
    set ib_skillCustom[423] = 0
    set ib_skillList[424] = 'ANs1'
    set ib_skillName[424] = "口袋工厂"
    set ib_skillCustom[424] = 0
    set ib_skillList[425] = 'ANs2'
    set ib_skillName[425] = "口袋工厂"
    set ib_skillCustom[425] = 0
    set ib_skillList[426] = 'ANs3'
    set ib_skillName[426] = "口袋工厂"
    set ib_skillCustom[426] = 0
    set ib_skillList[427] = 'ANsa'
    set ib_skillName[427] = "避难权杖"
    set ib_skillCustom[427] = 0
    set ib_skillList[428] = 'ANsb'
    set ib_skillName[428] = "风暴之锤"
    set ib_skillCustom[428] = 0
    set ib_skillList[429] = 'ANse'
    set ib_skillName[429] = "魔法护盾"
    set ib_skillCustom[429] = 0
    set ib_skillList[430] = 'ANsg'
    set ib_skillName[430] = "召唤熊"
    set ib_skillCustom[430] = 0
    set ib_skillList[431] = 'ANsh'
    set ib_skillName[431] = "震荡波"
    set ib_skillCustom[431] = 0
    set ib_skillList[432] = 'ANsi'
    set ib_skillName[432] = "沉默魔法"
    set ib_skillCustom[432] = 0
    set ib_skillList[433] = 'ANsl'
    set ib_skillName[433] = "灵魂保存"
    set ib_skillCustom[433] = 0
    set ib_skillList[434] = 'ANso'
    set ib_skillName[434] = "灵魂燃烧"
    set ib_skillCustom[434] = 0
    set ib_skillList[435] = 'ANsp'
    set ib_skillName[435] = "间谍"
    set ib_skillCustom[435] = 0
    set ib_skillList[436] = 'ANsq'
    set ib_skillName[436] = "召唤豪猪"
    set ib_skillCustom[436] = 0
    set ib_skillList[437] = 'ANss'
    set ib_skillName[437] = "魔法护盾"
    set ib_skillCustom[437] = 0
    set ib_skillList[438] = 'ANst'
    set ib_skillName[438] = "惊吓"
    set ib_skillCustom[438] = 0
    set ib_skillList[439] = 'ANsw'
    set ib_skillName[439] = "召唤战鹰"
    set ib_skillCustom[439] = 0
    set ib_skillList[440] = 'ANsy'
    set ib_skillName[440] = "口袋工厂"
    set ib_skillCustom[440] = 0
    set ib_skillList[441] = 'ANt2'
    set ib_skillName[441] = "尖刺外壳"
    set ib_skillCustom[441] = 0
    set ib_skillList[442] = 'ANta'
    set ib_skillName[442] = "嘲讽"
    set ib_skillCustom[442] = 0
    set ib_skillList[443] = 'ANth'
    set ib_skillName[443] = "尖刺外壳"
    set ib_skillCustom[443] = 0
    set ib_skillList[444] = 'ANtm'
    set ib_skillName[444] = "点金术"
    set ib_skillCustom[444] = 0
    set ib_skillList[445] = 'ANto'
    set ib_skillName[445] = "龙卷风"
    set ib_skillCustom[445] = 0
    set ib_skillList[446] = 'ANtr'
    set ib_skillName[446] = "真实视域"
    set ib_skillCustom[446] = 0
    set ib_skillList[447] = 'ANvc'
    set ib_skillName[447] = "火山爆发"
    set ib_skillCustom[447] = 0
    set ib_skillList[448] = 'ANwk'
    set ib_skillName[448] = "疾风步"
    set ib_skillCustom[448] = 0
    set ib_skillList[449] = 'ANwm'
    set ib_skillName[449] = "水奴"
    set ib_skillCustom[449] = 0
    set ib_skillList[450] = 'AOac'
    set ib_skillName[450] = "命令光环"
    set ib_skillCustom[450] = 0
    set ib_skillList[451] = 'AOae'
    set ib_skillName[451] = "耐久光环"
    set ib_skillCustom[451] = 0
    set ib_skillList[452] = 'AObu'
    set ib_skillName[452] = "建造(兽族)"
    set ib_skillCustom[452] = 0
    set ib_skillList[453] = 'AOcl'
    set ib_skillName[453] = "闪电链"
    set ib_skillCustom[453] = 0
    set ib_skillList[454] = 'AOcr'
    set ib_skillName[454] = "致命一击"
    set ib_skillCustom[454] = 0
    set ib_skillList[455] = 'AOeq'
    set ib_skillName[455] = "地震"
    set ib_skillCustom[455] = 0
    set ib_skillList[456] = 'AOfs'
    set ib_skillName[456] = "透视"
    set ib_skillCustom[456] = 0
    set ib_skillList[457] = 'AOhw'
    set ib_skillName[457] = "医疗波"
    set ib_skillCustom[457] = 0
    set ib_skillList[458] = 'AOhx'
    set ib_skillName[458] = "妖术"
    set ib_skillCustom[458] = 0
    set ib_skillList[459] = 'AOls'
    set ib_skillName[459] = "巫毒幽魂"
    set ib_skillCustom[459] = 0
    set ib_skillList[460] = 'AOmi'
    set ib_skillName[460] = "镜像"
    set ib_skillCustom[460] = 0
    set ib_skillList[461] = 'AOr2'
    set ib_skillName[461] = "耐久光环"
    set ib_skillCustom[461] = 0
    set ib_skillList[462] = 'AOr3'
    set ib_skillName[462] = "重生"
    set ib_skillCustom[462] = 0
    set ib_skillList[463] = 'AOre'
    set ib_skillName[463] = "重生"
    set ib_skillCustom[463] = 0
    set ib_skillList[464] = 'AOs2'
    set ib_skillName[464] = "震荡波"
    set ib_skillCustom[464] = 0
    set ib_skillList[465] = 'AOsf'
    set ib_skillName[465] = "野兽幽魂"
    set ib_skillCustom[465] = 0
    set ib_skillList[466] = 'AOsh'
    set ib_skillName[466] = "震荡波"
    set ib_skillCustom[466] = 0
    set ib_skillList[467] = 'AOsw'
    set ib_skillName[467] = "毒蛇守卫"
    set ib_skillCustom[467] = 0
    set ib_skillList[468] = 'AOvd'
    set ib_skillName[468] = "巫毒"
    set ib_skillCustom[468] = 0
    set ib_skillList[469] = 'AOw2'
    set ib_skillName[469] = "战争践踏"
    set ib_skillCustom[469] = 0
    set ib_skillList[470] = 'AOwk'
    set ib_skillName[470] = "疾步风"
    set ib_skillCustom[470] = 0
    set ib_skillList[471] = 'AOws'
    set ib_skillName[471] = "战争践踏"
    set ib_skillCustom[471] = 0
    set ib_skillList[472] = 'AOww'
    set ib_skillName[472] = "剑刃风暴"
    set ib_skillCustom[472] = 0
    set ib_skillList[473] = 'APdi'
    set ib_skillName[473] = "力量上升驱散"
    set ib_skillCustom[473] = 0
    set ib_skillList[474] = 'APh1'
    set ib_skillName[474] = "力量上升治疗区域减小"
    set ib_skillCustom[474] = 0
    set ib_skillList[475] = 'APh2'
    set ib_skillName[475] = "力量上升治疗区域"
    set ib_skillCustom[475] = 0
    set ib_skillList[476] = 'APh3'
    set ib_skillName[476] = "力量上升治疗区域增强"
    set ib_skillCustom[476] = 0
    set ib_skillList[477] = 'APmg'
    set ib_skillName[477] = "神秘区域魔法恢复增强"
    set ib_skillCustom[477] = 0
    set ib_skillList[478] = 'APmr'
    set ib_skillName[478] = "神秘区域魔法恢复"
    set ib_skillCustom[478] = 0
    set ib_skillList[479] = 'APra'
    set ib_skillName[479] = "神秘区域生命/魔法恢复"
    set ib_skillCustom[479] = 0
endfunction
function IB_SkillFill6 takes nothing returns nothing
    set ib_skillList[480] = 'APrl'
    set ib_skillName[480] = "小型复活神符"
    set ib_skillCustom[480] = 0
    set ib_skillList[481] = 'APrr'
    set ib_skillName[481] = "大型复活神符"
    set ib_skillCustom[481] = 0
    set ib_skillList[482] = 'APsa'
    set ib_skillName[482] = "速度神符"
    set ib_skillCustom[482] = 0
    set ib_skillList[483] = 'APwt'
    set ib_skillName[483] = "岗哨神符"
    set ib_skillCustom[483] = 0
    set ib_skillList[484] = 'ARal'
    set ib_skillName[484] = "集结"
    set ib_skillCustom[484] = 0
    set ib_skillList[485] = 'AUan'
    set ib_skillName[485] = "操纵死尸"
    set ib_skillCustom[485] = 0
    set ib_skillList[486] = 'AUau'
    set ib_skillName[486] = "邪恶光环"
    set ib_skillCustom[486] = 0
    set ib_skillList[487] = 'AUav'
    set ib_skillName[487] = "吸血光环"
    set ib_skillCustom[487] = 0
    set ib_skillList[488] = 'AUbu'
    set ib_skillName[488] = "建造(不死族)"
    set ib_skillCustom[488] = 0
    set ib_skillList[489] = 'AUcb'
    set ib_skillName[489] = "腐尸甲虫"
    set ib_skillCustom[489] = 0
    set ib_skillList[490] = 'AUcs'
    set ib_skillName[490] = "腐臭蜂群"
    set ib_skillCustom[490] = 0
    set ib_skillList[491] = 'AUdc'
    set ib_skillName[491] = "死亡缠绕"
    set ib_skillCustom[491] = 0
    set ib_skillList[492] = 'AUdd'
    set ib_skillName[492] = "死亡凋零"
    set ib_skillCustom[492] = 0
    set ib_skillList[493] = 'AUdp'
    set ib_skillName[493] = "死亡契约"
    set ib_skillCustom[493] = 0
    set ib_skillList[494] = 'AUdr'
    set ib_skillName[494] = "黑暗仪式"
    set ib_skillCustom[494] = 0
    set ib_skillList[495] = 'AUds'
    set ib_skillName[495] = "黑暗召唤"
    set ib_skillCustom[495] = 0
    set ib_skillList[496] = 'AUfa'
    set ib_skillName[496] = "霜冻护甲"
    set ib_skillCustom[496] = 0
    set ib_skillList[497] = 'AUfn'
    set ib_skillName[497] = "霜冻新星"
    set ib_skillCustom[497] = 0
    set ib_skillList[498] = 'AUfu'
    set ib_skillName[498] = "霜冻护甲"
    set ib_skillCustom[498] = 0
    set ib_skillList[499] = 'AUim'
    set ib_skillName[499] = "穿刺"
    set ib_skillCustom[499] = 0
    set ib_skillList[500] = 'AUin'
    set ib_skillName[500] = "地狱火"
    set ib_skillCustom[500] = 0
    set ib_skillList[501] = 'AUls'
    set ib_skillName[501] = "蝗虫群"
    set ib_skillCustom[501] = 0
    set ib_skillList[502] = 'AUmd'
    set ib_skillName[502] = "黑暗召唤(马哥尼斯)"
    set ib_skillCustom[502] = 0
    set ib_skillList[503] = 'AUsl'
    set ib_skillName[503] = "睡眠"
    set ib_skillCustom[503] = 0
    set ib_skillList[504] = 'AUts'
    set ib_skillName[504] = "尖刺外壳"
    set ib_skillCustom[504] = 0
    set ib_skillList[505] = 'Aabr'
    set ib_skillName[505] = "荒芜光环"
    set ib_skillCustom[505] = 0
    set ib_skillList[506] = 'Aabs'
    set ib_skillName[506] = "吸收魔法"
    set ib_skillCustom[506] = 0
    set ib_skillList[507] = 'Aadm'
    set ib_skillName[507] = "驱逐魔法"
    set ib_skillCustom[507] = 0
    set ib_skillList[508] = 'Aaha'
    set ib_skillName[508] = "采集"
    set ib_skillCustom[508] = 0
    set ib_skillList[509] = 'Aakb'
    set ib_skillName[509] = "战鼓"
    set ib_skillCustom[509] = 0
    set ib_skillList[510] = 'Aall'
    set ib_skillName[510] = "共享商店，联盟建筑物"
    set ib_skillCustom[510] = 0
    set ib_skillList[511] = 'Aalr'
    set ib_skillName[511] = "警报"
    set ib_skillCustom[511] = 0
    set ib_skillList[512] = 'Aam2'
    set ib_skillName[512] = "反魔法外壳"
    set ib_skillCustom[512] = 0
    set ib_skillList[513] = 'Aami'
    set ib_skillName[513] = "具有反魔法盾的物品"
    set ib_skillCustom[513] = 0
    set ib_skillList[514] = 'Aamk'
    set ib_skillName[514] = "属性附加"
    set ib_skillCustom[514] = 0
    set ib_skillList[515] = 'Aams'
    set ib_skillName[515] = "反魔法外壳"
    set ib_skillCustom[515] = 0
    set ib_skillList[516] = 'Aap1'
    set ib_skillName[516] = "疾病云雾"
    set ib_skillCustom[516] = 0
    set ib_skillList[517] = 'Aap2'
    set ib_skillName[517] = "疾病云雾"
    set ib_skillCustom[517] = 0
    set ib_skillList[518] = 'Aap3'
    set ib_skillName[518] = "疾病云雾"
    set ib_skillCustom[518] = 0
    set ib_skillList[519] = 'Aap4'
    set ib_skillName[519] = "疾病云雾"
    set ib_skillCustom[519] = 0
    set ib_skillList[520] = 'Aapl'
    set ib_skillName[520] = "疾病云雾"
    set ib_skillCustom[520] = 0
    set ib_skillList[521] = 'Aarm'
    set ib_skillName[521] = "魔法恢复光环"
    set ib_skillCustom[521] = 0
    set ib_skillList[522] = 'Aasl'
    set ib_skillName[522] = "减速光环"
    set ib_skillCustom[522] = 0
    set ib_skillList[523] = 'Aast'
    set ib_skillName[523] = "先祖幽灵"
    set ib_skillCustom[523] = 0
    set ib_skillList[524] = 'Aatk'
    set ib_skillName[524] = "攻击"
    set ib_skillCustom[524] = 0
    set ib_skillList[525] = 'Aave'
    set ib_skillName[525] = "破坏者形态"
    set ib_skillCustom[525] = 0
    set ib_skillList[526] = 'Aawa'
    set ib_skillName[526] = "立刻复活英雄"
    set ib_skillCustom[526] = 0
    set ib_skillList[527] = 'Abdl'
    set ib_skillName[527] = "大型荒芜之地驱散"
    set ib_skillCustom[527] = 0
    set ib_skillList[528] = 'Abds'
    set ib_skillName[528] = "小型荒芜之地驱散"
    set ib_skillCustom[528] = 0
    set ib_skillList[529] = 'Abdt'
    set ib_skillName[529] = "钻地探测"
    set ib_skillCustom[529] = 0
    set ib_skillList[530] = 'Abgl'
    set ib_skillName[530] = "大型荒芜之地蔓延"
    set ib_skillCustom[530] = 0
    set ib_skillList[531] = 'Abgm'
    set ib_skillName[531] = "闹鬼金矿技能"
    set ib_skillCustom[531] = 0
    set ib_skillList[532] = 'Abgs'
    set ib_skillName[532] = "小型荒芜之地蔓延"
    set ib_skillCustom[532] = 0
    set ib_skillList[533] = 'Abli'
    set ib_skillName[533] = "荒芜之地"
    set ib_skillCustom[533] = 0
    set ib_skillList[534] = 'Ablo'
    set ib_skillName[534] = "嗜血术"
    set ib_skillCustom[534] = 0
    set ib_skillList[535] = 'Ablp'
    set ib_skillName[535] = "荒芜之地的置放"
    set ib_skillCustom[535] = 0
    set ib_skillList[536] = 'Abof'
    set ib_skillName[536] = "燃烧之油"
    set ib_skillCustom[536] = 0
    set ib_skillList[537] = 'Abrf'
    set ib_skillName[537] = "变熊"
    set ib_skillCustom[537] = 0
    set ib_skillList[538] = 'Absk'
    set ib_skillName[538] = "狂战士"
    set ib_skillCustom[538] = 0
    set ib_skillList[539] = 'Abtl'
    set ib_skillName[539] = "战斗位置"
    set ib_skillCustom[539] = 0
    set ib_skillList[540] = 'Abu2'
    set ib_skillName[540] = "钻地"
    set ib_skillCustom[540] = 0
    set ib_skillList[541] = 'Abu3'
    set ib_skillName[541] = "钻地"
    set ib_skillCustom[541] = 0
    set ib_skillList[542] = 'Abu5'
    set ib_skillName[542] = "钻地"
    set ib_skillCustom[542] = 0
    set ib_skillList[543] = 'Abun'
    set ib_skillName[543] = "货物保持 (兽族地洞)"
    set ib_skillCustom[543] = 0
    set ib_skillList[544] = 'Abur'
    set ib_skillName[544] = "钻地"
    set ib_skillCustom[544] = 0
    set ib_skillList[545] = 'Acan'
    set ib_skillName[545] = "吞食尸体"
    set ib_skillCustom[545] = 0
    set ib_skillList[546] = 'Acar'
    set ib_skillName[546] = "货物保持"
    set ib_skillCustom[546] = 0
    set ib_skillList[547] = 'Acdb'
    set ib_skillName[547] = "醉拳"
    set ib_skillCustom[547] = 0
    set ib_skillList[548] = 'Acdh'
    set ib_skillName[548] = "醉酒云雾"
    set ib_skillCustom[548] = 0
    set ib_skillList[549] = 'Acef'
    set ib_skillName[549] = "\"火土风暴\""
    set ib_skillCustom[549] = 0
    set ib_skillList[550] = 'Acha'
    set ib_skillName[550] = "混乱的"
    set ib_skillCustom[550] = 0
    set ib_skillList[551] = 'Achd'
    set ib_skillName[551] = "运输船保持原位"
    set ib_skillCustom[551] = 0
    set ib_skillList[552] = 'Ache'
    set ib_skillName[552] = "瓦解光线"
    set ib_skillCustom[552] = 0
    set ib_skillList[553] = 'Achl'
    set ib_skillName[553] = "装载"
    set ib_skillCustom[553] = 0
    set ib_skillList[554] = 'Acht'
    set ib_skillName[554] = "恐怖嚎叫"
    set ib_skillCustom[554] = 0
    set ib_skillList[555] = 'Aclf'
    set ib_skillName[555] = "乌云技能"
    set ib_skillCustom[555] = 0
    set ib_skillList[556] = 'Acmg'
    set ib_skillName[556] = "控制魔法"
    set ib_skillCustom[556] = 0
    set ib_skillList[557] = 'Acn2'
    set ib_skillName[557] = "吞食尸体"
    set ib_skillCustom[557] = 0
    set ib_skillList[558] = 'Acny'
    set ib_skillName[558] = "飓风"
    set ib_skillCustom[558] = 0
    set ib_skillList[559] = 'Aco2'
    set ib_skillName[559] = "骑乘角鹰兽"
    set ib_skillCustom[559] = 0
endfunction
function IB_SkillFill7 takes nothing returns nothing
    set ib_skillList[560] = 'Aco3'
    set ib_skillName[560] = "搭载弓箭手"
    set ib_skillCustom[560] = 0
    set ib_skillList[561] = 'Acoa'
    set ib_skillName[561] = "骑乘角鹰兽"
    set ib_skillCustom[561] = 0
    set ib_skillList[562] = 'Acoh'
    set ib_skillName[562] = "搭载弓箭手"
    set ib_skillCustom[562] = 0
    set ib_skillList[563] = 'Acor'
    set ib_skillName[563] = "腐蚀喷吐"
    set ib_skillCustom[563] = 0
    set ib_skillList[564] = 'Acpf'
    set ib_skillName[564] = "灵肉形态"
    set ib_skillCustom[564] = 0
    set ib_skillList[565] = 'Acri'
    set ib_skillName[565] = "残废"
    set ib_skillCustom[565] = 0
    set ib_skillList[566] = 'Acrs'
    set ib_skillName[566] = "诅咒"
    set ib_skillCustom[566] = 0
    set ib_skillList[567] = 'Acyc'
    set ib_skillName[567] = "飓风"
    set ib_skillCustom[567] = 0
    set ib_skillList[568] = 'Adch'
    set ib_skillName[568] = "消魔"
    set ib_skillCustom[568] = 0
    set ib_skillList[569] = 'Adcn'
    set ib_skillName[569] = "消魔"
    set ib_skillCustom[569] = 0
    set ib_skillList[570] = 'Adda'
    set ib_skillName[570] = "范围性攻击伤害"
    set ib_skillCustom[570] = 0
    set ib_skillList[571] = 'Adec'
    set ib_skillName[571] = "卸载"
    set ib_skillCustom[571] = 0
    set ib_skillList[572] = 'Adef'
    set ib_skillName[572] = "防御"
    set ib_skillCustom[572] = 0
    set ib_skillList[573] = 'Adet'
    set ib_skillName[573] = "探测者"
    set ib_skillCustom[573] = 0
    set ib_skillList[574] = 'Adev'
    set ib_skillName[574] = "吞噬"
    set ib_skillCustom[574] = 0
    set ib_skillList[575] = 'Adis'
    set ib_skillName[575] = "驱逐魔法"
    set ib_skillCustom[575] = 0
    set ib_skillList[576] = 'Adri'
    set ib_skillName[576] = "立刻卸载"
    set ib_skillCustom[576] = 0
    set ib_skillList[577] = 'Adro'
    set ib_skillName[577] = "卸载"
    set ib_skillCustom[577] = 0
    set ib_skillList[578] = 'Adsm'
    set ib_skillName[578] = "驱逐魔法"
    set ib_skillCustom[578] = 0
    set ib_skillList[579] = 'Adt1'
    set ib_skillName[579] = "探测者"
    set ib_skillCustom[579] = 0
    set ib_skillList[580] = 'Adta'
    set ib_skillName[580] = "显示"
    set ib_skillCustom[580] = 0
    set ib_skillList[581] = 'Adtg'
    set ib_skillName[581] = "真实视域"
    set ib_skillCustom[581] = 0
    set ib_skillList[582] = 'Adtn'
    set ib_skillName[582] = "爆炸"
    set ib_skillCustom[582] = 0
    set ib_skillList[583] = 'Adts'
    set ib_skillName[583] = "魔法岗哨"
    set ib_skillCustom[583] = 0
    set ib_skillList[584] = 'Advc'
    set ib_skillName[584] = "吞噬货物"
    set ib_skillCustom[584] = 0
    set ib_skillList[585] = 'Advm'
    set ib_skillName[585] = "吞噬魔法"
    set ib_skillCustom[585] = 0
    set ib_skillList[586] = 'Aeat'
    set ib_skillName[586] = "吞食树木"
    set ib_skillCustom[586] = 0
    set ib_skillList[587] = 'Aegm'
    set ib_skillName[587] = "缠绕金矿技能"
    set ib_skillCustom[587] = 0
    set ib_skillList[588] = 'Aegr'
    set ib_skillName[588] = "艾鲁尼之优雅"
    set ib_skillCustom[588] = 0
    set ib_skillList[589] = 'Aenc'
    set ib_skillName[589] = "装载"
    set ib_skillCustom[589] = 0
    set ib_skillList[590] = 'Aenr'
    set ib_skillName[590] = "纠缠根须"
    set ib_skillCustom[590] = 0
    set ib_skillList[591] = 'Aens'
    set ib_skillName[591] = "诱捕"
    set ib_skillCustom[591] = 0
    set ib_skillList[592] = 'Aent'
    set ib_skillName[592] = "缠绕金矿"
    set ib_skillCustom[592] = 0
    set ib_skillList[593] = 'Aenw'
    set ib_skillName[593] = "纠缠根须"
    set ib_skillCustom[593] = 0
    set ib_skillList[594] = 'Aesn'
    set ib_skillName[594] = "哨兵"
    set ib_skillCustom[594] = 0
    set ib_skillList[595] = 'Aesr'
    set ib_skillName[595] = "哨兵"
    set ib_skillCustom[595] = 0
    set ib_skillList[596] = 'Aetf'
    set ib_skillName[596] = "虚无形态"
    set ib_skillCustom[596] = 0
    set ib_skillList[597] = 'Aeth'
    set ib_skillName[597] = "幽灵"
    set ib_skillCustom[597] = 0
    set ib_skillList[598] = 'Aetl'
    set ib_skillName[598] = "虚无状态"
    set ib_skillCustom[598] = 0
    set ib_skillList[599] = 'Aexh'
    set ib_skillName[599] = "挖掘尸体"
    set ib_skillCustom[599] = 0
    set ib_skillList[600] = 'Aeye'
    set ib_skillName[600] = "岗哨守卫"
    set ib_skillCustom[600] = 0
    set ib_skillList[601] = 'Afa2'
    set ib_skillName[601] = "精灵之火"
    set ib_skillCustom[601] = 0
    set ib_skillList[602] = 'Afae'
    set ib_skillName[602] = "精灵之火"
    set ib_skillCustom[602] = 0
    set ib_skillList[603] = 'Afak'
    set ib_skillName[603] = "毁灭之球"
    set ib_skillCustom[603] = 0
    set ib_skillList[604] = 'Afbb'
    set ib_skillName[604] = "反馈"
    set ib_skillCustom[604] = 0
    set ib_skillList[605] = 'Afbk'
    set ib_skillName[605] = "魔法回应"
    set ib_skillCustom[605] = 0
    set ib_skillList[606] = 'Afbt'
    set ib_skillName[606] = "魔法回应"
    set ib_skillCustom[606] = 0
    set ib_skillList[607] = 'Afih'
    set ib_skillName[607] = "着火(人族)"
    set ib_skillCustom[607] = 0
    set ib_skillList[608] = 'Afin'
    set ib_skillName[608] = "着火(暗夜精灵)"
    set ib_skillCustom[608] = 0
    set ib_skillList[609] = 'Afio'
    set ib_skillName[609] = "着火(兽族)"
    set ib_skillCustom[609] = 0
    set ib_skillList[610] = 'Afir'
    set ib_skillName[610] = "着火"
    set ib_skillCustom[610] = 0
    set ib_skillList[611] = 'Afiu'
    set ib_skillName[611] = "着火(不死族)"
    set ib_skillCustom[611] = 0
    set ib_skillList[612] = 'Afla'
    set ib_skillName[612] = "照明弹"
    set ib_skillCustom[612] = 0
    set ib_skillList[613] = 'Aflk'
    set ib_skillName[613] = "高射炮火"
    set ib_skillCustom[613] = 0
    set ib_skillList[614] = 'Afod'
    set ib_skillName[614] = "死亡之指"
    set ib_skillCustom[614] = 0
    set ib_skillList[615] = 'Afr2'
    set ib_skillName[615] = "霜冻攻击"
    set ib_skillCustom[615] = 0
    set ib_skillList[616] = 'Afra'
    set ib_skillName[616] = "霜之攻击"
    set ib_skillCustom[616] = 0
    set ib_skillList[617] = 'Afrb'
    set ib_skillName[617] = "霜冻呼吸"
    set ib_skillCustom[617] = 0
    set ib_skillList[618] = 'Afrz'
    set ib_skillName[618] = "冰冻喷吐"
    set ib_skillCustom[618] = 0
    set ib_skillList[619] = 'Afsh'
    set ib_skillName[619] = "碎片攻击"
    set ib_skillCustom[619] = 0
    set ib_skillList[620] = 'Afzy'
    set ib_skillName[620] = "狂热"
    set ib_skillCustom[620] = 0
    set ib_skillList[621] = 'Agho'
    set ib_skillName[621] = "幽灵"
    set ib_skillCustom[621] = 0
    set ib_skillList[622] = 'Agld'
    set ib_skillName[622] = "金矿能力"
    set ib_skillCustom[622] = 0
    set ib_skillList[623] = 'Agra'
    set ib_skillName[623] = "战棍"
    set ib_skillCustom[623] = 0
    set ib_skillList[624] = 'Agyb'
    set ib_skillName[624] = "飞行机器炸弹"
    set ib_skillCustom[624] = 0
    set ib_skillList[625] = 'Agyd'
    set ib_skillName[625] = "创建尸体"
    set ib_skillCustom[625] = 0
    set ib_skillList[626] = 'Agyv'
    set ib_skillName[626] = "真实视域"
    set ib_skillCustom[626] = 0
    set ib_skillList[627] = 'Ahar'
    set ib_skillName[627] = "采集"
    set ib_skillCustom[627] = 0
    set ib_skillList[628] = 'Ahea'
    set ib_skillName[628] = "医疗"
    set ib_skillCustom[628] = 0
    set ib_skillList[629] = 'Ahid'
    set ib_skillName[629] = "影遁"
    set ib_skillCustom[629] = 0
    set ib_skillList[630] = 'Ahnl'
    set ib_skillName[630] = "召唤仪式"
    set ib_skillCustom[630] = 0
    set ib_skillList[631] = 'Ahr2'
    set ib_skillName[631] = "采集"
    set ib_skillCustom[631] = 0
    set ib_skillList[632] = 'Ahr3'
    set ib_skillName[632] = "采集"
    set ib_skillCustom[632] = 0
    set ib_skillList[633] = 'Ahrl'
    set ib_skillName[633] = "采集"
    set ib_skillCustom[633] = 0
    set ib_skillList[634] = 'Ahrp'
    set ib_skillName[634] = "修理"
    set ib_skillCustom[634] = 0
    set ib_skillList[635] = 'Ahwd'
    set ib_skillName[635] = "治疗守卫"
    set ib_skillCustom[635] = 0
    set ib_skillList[636] = 'Aien'
    set ib_skillName[636] = "单位物品栏"
    set ib_skillCustom[636] = 0
    set ib_skillList[637] = 'Aihn'
    set ib_skillName[637] = "单位物品栏"
    set ib_skillCustom[637] = 0
    set ib_skillList[638] = 'Ainf'
    set ib_skillName[638] = "心灵之火"
    set ib_skillCustom[638] = 0
    set ib_skillList[639] = 'Aion'
    set ib_skillName[639] = "单位物品栏"
    set ib_skillCustom[639] = 0
endfunction
function IB_SkillFill8 takes nothing returns nothing
    set ib_skillList[640] = 'Aiun'
    set ib_skillName[640] = "单位物品栏"
    set ib_skillCustom[640] = 0
    set ib_skillList[641] = 'Aivs'
    set ib_skillName[641] = "隐形术"
    set ib_skillCustom[641] = 0
    set ib_skillList[642] = 'Alam'
    set ib_skillName[642] = "牺牲"
    set ib_skillCustom[642] = 0
    set ib_skillList[643] = 'Aliq'
    set ib_skillName[643] = "液体炸弹"
    set ib_skillCustom[643] = 0
    set ib_skillList[644] = 'Alit'
    set ib_skillName[644] = "闪电攻击"
    set ib_skillCustom[644] = 0
    set ib_skillList[645] = 'Aloa'
    set ib_skillName[645] = "装载"
    set ib_skillCustom[645] = 0
    set ib_skillList[646] = 'Aloc'
    set ib_skillName[646] = "蝗虫"
    set ib_skillCustom[646] = 0
    set ib_skillList[647] = 'Alsh'
    set ib_skillName[647] = "闪电护盾"
    set ib_skillCustom[647] = 0
    set ib_skillList[648] = 'Amb2'
    set ib_skillName[648] = "恢复魔法"
    set ib_skillCustom[648] = 0
    set ib_skillList[649] = 'Ambb'
    set ib_skillName[649] = "法力燃烧"
    set ib_skillCustom[649] = 0
    set ib_skillList[650] = 'Ambd'
    set ib_skillName[650] = "法力燃烧"
    set ib_skillCustom[650] = 0
    set ib_skillList[651] = 'Ambt'
    set ib_skillName[651] = "补充魔法和生命值"
    set ib_skillCustom[651] = 0
    set ib_skillList[652] = 'Amdf'
    set ib_skillName[652] = "魔法防御"
    set ib_skillCustom[652] = 0
    set ib_skillList[653] = 'Amec'
    set ib_skillName[653] = "机械类的小玩艺"
    set ib_skillCustom[653] = 0
    set ib_skillList[654] = 'Amed'
    set ib_skillName[654] = "卸载尸体"
    set ib_skillCustom[654] = 0
    set ib_skillList[655] = 'Amel'
    set ib_skillName[655] = "得到尸体"
    set ib_skillCustom[655] = 0
    set ib_skillList[656] = 'Amfl'
    set ib_skillName[656] = "魔力之焰"
    set ib_skillCustom[656] = 0
    set ib_skillList[657] = 'Amgl'
    set ib_skillName[657] = "月刃"
    set ib_skillCustom[657] = 0
    set ib_skillList[658] = 'Amgr'
    set ib_skillName[658] = "月刃"
    set ib_skillCustom[658] = 0
    set ib_skillList[659] = 'Amic'
    set ib_skillName[659] = "战斗号召"
    set ib_skillCustom[659] = 0
    set ib_skillList[660] = 'Amil'
    set ib_skillName[660] = "战斗号召"
    set ib_skillCustom[660] = 0
    set ib_skillList[661] = 'Amim'
    set ib_skillName[661] = "魔法免疫"
    set ib_skillCustom[661] = 0
    set ib_skillList[662] = 'Amin'
    set ib_skillName[662] = "地雷引爆"
    set ib_skillCustom[662] = 0
    set ib_skillList[663] = 'Amls'
    set ib_skillName[663] = "空中锁镣"
    set ib_skillCustom[663] = 0
    set ib_skillList[664] = 'Amnb'
    set ib_skillName[664] = "法力燃烧"
    set ib_skillCustom[664] = 0
    set ib_skillList[665] = 'Amnx'
    set ib_skillName[665] = "范围性攻击伤害"
    set ib_skillCustom[665] = 0
    set ib_skillList[666] = 'Amnz'
    set ib_skillName[666] = "范围性攻击伤害"
    set ib_skillCustom[666] = 0
    set ib_skillList[667] = 'Amou'
    set ib_skillName[667] = "骑乘"
    set ib_skillCustom[667] = 0
    set ib_skillList[668] = 'Amov'
    set ib_skillName[668] = "移动"
    set ib_skillCustom[668] = 0
    set ib_skillList[669] = 'Amrf'
    set ib_skillName[669] = "乌鸦形态"
    set ib_skillCustom[669] = 0
    set ib_skillList[670] = 'Amtc'
    set ib_skillName[670] = "保持原位"
    set ib_skillCustom[670] = 0
    set ib_skillList[671] = 'Andm'
    set ib_skillName[671] = "驱逐魔法"
    set ib_skillCustom[671] = 0
    set ib_skillList[672] = 'Andt'
    set ib_skillName[672] = "显示"
    set ib_skillCustom[672] = 0
    set ib_skillList[673] = 'Ane2'
    set ib_skillName[673] = "选择单位"
    set ib_skillCustom[673] = 0
    set ib_skillList[674] = 'Anei'
    set ib_skillName[674] = "选择使用者"
    set ib_skillCustom[674] = 0
    set ib_skillList[675] = 'Aneu'
    set ib_skillName[675] = "选择英雄"
    set ib_skillCustom[675] = 0
    set ib_skillList[676] = 'Anh1'
    set ib_skillName[676] = "医疗"
    set ib_skillCustom[676] = 0
    set ib_skillList[677] = 'Anh2'
    set ib_skillName[677] = "医疗"
    set ib_skillCustom[677] = 0
    set ib_skillList[678] = 'Anhe'
    set ib_skillName[678] = "医疗"
    set ib_skillCustom[678] = 0
    set ib_skillList[679] = 'Anit'
    set ib_skillName[679] = "跟踪"
    set ib_skillCustom[679] = 0
    set ib_skillList[680] = 'Ansk'
    set ib_skillName[680] = "硬化皮肤"
    set ib_skillCustom[680] = 0
    set ib_skillList[681] = 'Aoar'
    set ib_skillName[681] = "治疗守卫光环"
    set ib_skillCustom[681] = 0
    set ib_skillList[682] = 'Apak'
    set ib_skillName[682] = "行囊技能"
    set ib_skillCustom[682] = 0
    set ib_skillList[683] = 'Apg2'
    set ib_skillName[683] = "净化"
    set ib_skillCustom[683] = 0
    set ib_skillList[684] = 'Aphx'
    set ib_skillName[684] = "火凤凰变形(和凤凰蛋有关的)"
    set ib_skillCustom[684] = 0
    set ib_skillList[685] = 'Apig'
    set ib_skillName[685] = "永久的献祭"
    set ib_skillCustom[685] = 0
    set ib_skillList[686] = 'Apit'
    set ib_skillName[686] = "商店购买物品"
    set ib_skillCustom[686] = 0
    set ib_skillList[687] = 'Apiv'
    set ib_skillName[687] = "永久的隐形"
    set ib_skillCustom[687] = 0
    set ib_skillList[688] = 'Aply'
    set ib_skillName[688] = "变形术"
    set ib_skillCustom[688] = 0
    set ib_skillList[689] = 'Apmf'
    set ib_skillName[689] = "凤凰火焰"
    set ib_skillCustom[689] = 0
    set ib_skillList[690] = 'Apo2'
    set ib_skillName[690] = "毒刺"
    set ib_skillCustom[690] = 0
    set ib_skillList[691] = 'Apoi'
    set ib_skillName[691] = "毒刺"
    set ib_skillCustom[691] = 0
    set ib_skillList[692] = 'Apos'
    set ib_skillName[692] = "占据"
    set ib_skillCustom[692] = 0
    set ib_skillList[693] = 'Aprg'
    set ib_skillName[693] = "净化"
    set ib_skillCustom[693] = 0
    set ib_skillList[694] = 'Aps2'
    set ib_skillName[694] = "占据"
    set ib_skillCustom[694] = 0
    set ib_skillList[695] = 'Apsh'
    set ib_skillName[695] = "变相移动"
    set ib_skillCustom[695] = 0
    set ib_skillList[696] = 'Apts'
    set ib_skillName[696] = "疾病云雾"
    set ib_skillCustom[696] = 0
    set ib_skillList[697] = 'Apxf'
    set ib_skillName[697] = "凤凰火焰"
    set ib_skillCustom[697] = 0
    set ib_skillList[698] = 'Ara2'
    set ib_skillName[698] = "咆哮"
    set ib_skillCustom[698] = 0
    set ib_skillList[699] = 'Arai'
    set ib_skillName[699] = "复活死尸"
    set ib_skillCustom[699] = 0
    set ib_skillList[700] = 'Arav'
    set ib_skillName[700] = "风暴之鸦"
    set ib_skillCustom[700] = 0
    set ib_skillList[701] = 'Arbr'
    set ib_skillName[701] = "加强型地洞升级"
    set ib_skillCustom[701] = 0
    set ib_skillList[702] = 'Arej'
    set ib_skillName[702] = "生命恢复"
    set ib_skillCustom[702] = 0
    set ib_skillList[703] = 'Arel'
    set ib_skillName[703] = "提高英雄生命值恢复速度的物品"
    set ib_skillCustom[703] = 0
    set ib_skillList[704] = 'Aren'
    set ib_skillName[704] = "更新"
    set ib_skillCustom[704] = 0
    set ib_skillList[705] = 'Arep'
    set ib_skillName[705] = "修理"
    set ib_skillCustom[705] = 0
    set ib_skillList[706] = 'Aret'
    set ib_skillName[706] = "再训练之书"
    set ib_skillCustom[706] = 0
    set ib_skillList[707] = 'Arev'
    set ib_skillName[707] = "复活英雄"
    set ib_skillCustom[707] = 0
    set ib_skillList[708] = 'Argd'
    set ib_skillName[708] = "送回黄金"
    set ib_skillCustom[708] = 0
    set ib_skillList[709] = 'Argl'
    set ib_skillName[709] = "送回黄金和木材"
    set ib_skillCustom[709] = 0
    set ib_skillList[710] = 'Arll'
    set ib_skillName[710] = "提高英雄生命值恢复速度的物品"
    set ib_skillCustom[710] = 0
    set ib_skillList[711] = 'Arlm'
    set ib_skillName[711] = "送回木材"
    set ib_skillCustom[711] = 0
    set ib_skillList[712] = 'Arng'
    set ib_skillName[712] = "复仇"
    set ib_skillCustom[712] = 0
    set ib_skillList[713] = 'Aro1'
    set ib_skillName[713] = "扎根"
    set ib_skillCustom[713] = 0
    set ib_skillList[714] = 'Aro2'
    set ib_skillName[714] = "扎根"
    set ib_skillCustom[714] = 0
    set ib_skillList[715] = 'Aroa'
    set ib_skillName[715] = "咆哮"
    set ib_skillCustom[715] = 0
    set ib_skillList[716] = 'Aroc'
    set ib_skillName[716] = "弹幕攻击"
    set ib_skillCustom[716] = 0
    set ib_skillList[717] = 'Aroo'
    set ib_skillName[717] = "扎根"
    set ib_skillCustom[717] = 0
    set ib_skillList[718] = 'Arpb'
    set ib_skillName[718] = "补充魔法和生命值"
    set ib_skillCustom[718] = 0
    set ib_skillList[719] = 'Arpl'
    set ib_skillName[719] = "枯萎精髓"
    set ib_skillCustom[719] = 0
endfunction
function IB_SkillFill9 takes nothing returns nothing
    set ib_skillList[720] = 'Arpm'
    set ib_skillName[720] = "灵魂触摸"
    set ib_skillCustom[720] = 0
    set ib_skillList[721] = 'Arsg'
    set ib_skillName[721] = "召唤米纱"
    set ib_skillCustom[721] = 0
    set ib_skillList[722] = 'Arsk'
    set ib_skillName[722] = "抗性皮肤"
    set ib_skillCustom[722] = 0
    set ib_skillList[723] = 'Arsp'
    set ib_skillName[723] = "惊吓"
    set ib_skillCustom[723] = 0
    set ib_skillList[724] = 'Arsq'
    set ib_skillName[724] = "召唤豪猪"
    set ib_skillCustom[724] = 0
    set ib_skillList[725] = 'Arst'
    set ib_skillName[725] = "恢复"
    set ib_skillCustom[725] = 0
    set ib_skillList[726] = 'Arsw'
    set ib_skillName[726] = "毒蛇守卫"
    set ib_skillCustom[726] = 0
    set ib_skillList[727] = 'Artn'
    set ib_skillName[727] = "返回"
    set ib_skillCustom[727] = 0
    set ib_skillList[728] = 'Asac'
    set ib_skillName[728] = "牺牲"
    set ib_skillCustom[728] = 0
    set ib_skillList[729] = 'Asal'
    set ib_skillName[729] = "掠夺"
    set ib_skillCustom[729] = 0
    set ib_skillList[730] = 'Asb1'
    set ib_skillName[730] = "潜水"
    set ib_skillCustom[730] = 0
    set ib_skillList[731] = 'Asb2'
    set ib_skillName[731] = "潜水"
    set ib_skillCustom[731] = 0
    set ib_skillList[732] = 'Asb3'
    set ib_skillName[732] = "潜水"
    set ib_skillCustom[732] = 0
    set ib_skillList[733] = 'Asd2'
    set ib_skillName[733] = "卡布恩"
    set ib_skillCustom[733] = 0
    set ib_skillList[734] = 'Asd3'
    set ib_skillName[734] = "卡布恩"
    set ib_skillCustom[734] = 0
    set ib_skillList[735] = 'Asdg'
    set ib_skillName[735] = "卡布恩"
    set ib_skillCustom[735] = 0
    set ib_skillList[736] = 'Asds'
    set ib_skillName[736] = "卡布恩"
    set ib_skillCustom[736] = 0
    set ib_skillList[737] = 'Ashm'
    set ib_skillName[737] = "影遁"
    set ib_skillCustom[737] = 0
    set ib_skillList[738] = 'Ashs'
    set ib_skillName[738] = "影子权杖"
    set ib_skillCustom[738] = 0
    set ib_skillList[739] = 'Asid'
    set ib_skillName[739] = "出售物品"
    set ib_skillCustom[739] = 0
    set ib_skillList[740] = 'Asla'
    set ib_skillName[740] = "一直睡眠"
    set ib_skillCustom[740] = 0
    set ib_skillList[741] = 'Aslo'
    set ib_skillName[741] = "减速"
    set ib_skillCustom[741] = 0
    set ib_skillList[742] = 'Aslp'
    set ib_skillName[742] = "召唤巨虾"
    set ib_skillCustom[742] = 0
    set ib_skillList[743] = 'Asod'
    set ib_skillName[743] = "产卵之骨"
    set ib_skillCustom[743] = 0
    set ib_skillList[744] = 'Asou'
    set ib_skillName[744] = "能占据单位灵魂的物品"
    set ib_skillCustom[744] = 0
    set ib_skillList[745] = 'Asp1'
    set ib_skillName[745] = "球体"
    set ib_skillCustom[745] = 0
    set ib_skillList[746] = 'Asp2'
    set ib_skillName[746] = "球体"
    set ib_skillCustom[746] = 0
    set ib_skillList[747] = 'Asp3'
    set ib_skillName[747] = "球体"
    set ib_skillCustom[747] = 0
    set ib_skillList[748] = 'Asp4'
    set ib_skillName[748] = "球体"
    set ib_skillCustom[748] = 0
    set ib_skillList[749] = 'Asp5'
    set ib_skillName[749] = "球体"
    set ib_skillCustom[749] = 0
    set ib_skillList[750] = 'Asp6'
    set ib_skillName[750] = "球体"
    set ib_skillCustom[750] = 0
    set ib_skillList[751] = 'Aspa'
    set ib_skillName[751] = "蜘蛛攻击"
    set ib_skillCustom[751] = 0
    set ib_skillList[752] = 'Aspb'
    set ib_skillName[752] = "魔法书"
    set ib_skillCustom[752] = 0
    set ib_skillList[753] = 'Aspd'
    set ib_skillName[753] = "小蜘蛛"
    set ib_skillCustom[753] = 0
    set ib_skillList[754] = 'Asph'
    set ib_skillName[754] = "球体"
    set ib_skillCustom[754] = 0
    set ib_skillList[755] = 'Aspi'
    set ib_skillName[755] = "尖形路障"
    set ib_skillCustom[755] = 0
    set ib_skillList[756] = 'Aspl'
    set ib_skillName[756] = "灵魂锁链"
    set ib_skillCustom[756] = 0
    set ib_skillList[757] = 'Aspo'
    set ib_skillName[757] = "慢性毒药"
    set ib_skillCustom[757] = 0
    set ib_skillList[758] = 'Aspp'
    set ib_skillName[758] = "灵魂锁链"
    set ib_skillCustom[758] = 0
    set ib_skillList[759] = 'Asps'
    set ib_skillName[759] = "魔法盗取"
    set ib_skillCustom[759] = 0
    set ib_skillList[760] = 'Aspt'
    set ib_skillName[760] = "诞生刺蛇幼虫"
    set ib_skillCustom[760] = 0
    set ib_skillList[761] = 'Aspy'
    set ib_skillName[761] = "诞生刺蛇"
    set ib_skillCustom[761] = 0
    set ib_skillList[762] = 'Assk'
    set ib_skillName[762] = "硬化皮肤"
    set ib_skillCustom[762] = 0
    set ib_skillList[763] = 'Assp'
    set ib_skillName[763] = "小蜘蛛"
    set ib_skillCustom[763] = 0
    set ib_skillList[764] = 'Asta'
    set ib_skillName[764] = "静止陷阱"
    set ib_skillCustom[764] = 0
    set ib_skillList[765] = 'Astd'
    set ib_skillName[765] = "卸载苦工"
    set ib_skillCustom[765] = 0
    set ib_skillList[766] = 'Aste'
    set ib_skillName[766] = "盗取"
    set ib_skillCustom[766] = 0
    set ib_skillList[767] = 'Asth'
    set ib_skillName[767] = "风暴战锤"
    set ib_skillCustom[767] = 0
    set ib_skillList[768] = 'Astn'
    set ib_skillName[768] = "石像形态"
    set ib_skillCustom[768] = 0
    set ib_skillList[769] = 'Asud'
    set ib_skillName[769] = "出售单位"
    set ib_skillCustom[769] = 0
    set ib_skillList[770] = 'Atau'
    set ib_skillName[770] = "嘲讽"
    set ib_skillCustom[770] = 0
    set ib_skillList[771] = 'Atdg'
    set ib_skillName[771] = "建筑物破坏光环"
    set ib_skillCustom[771] = 0
    set ib_skillList[772] = 'Atdp'
    set ib_skillName[772] = "卸载驾驶员"
    set ib_skillCustom[772] = 0
    set ib_skillList[773] = 'Atlp'
    set ib_skillName[773] = "装载驾驶员"
    set ib_skillCustom[773] = 0
    set ib_skillList[774] = 'Atol'
    set ib_skillName[774] = "生命之树升级技能"
    set ib_skillCustom[774] = 0
    set ib_skillList[775] = 'Atru'
    set ib_skillName[775] = "真实视域"
    set ib_skillCustom[775] = 0
    set ib_skillList[776] = 'Atsp'
    set ib_skillName[776] = "龙卷旋风"
    set ib_skillCustom[776] = 0
    set ib_skillList[777] = 'Attu'
    set ib_skillName[777] = "坦克围城"
    set ib_skillCustom[777] = 0
    set ib_skillList[778] = 'Atwa'
    set ib_skillName[778] = "龙卷风漫步者"
    set ib_skillCustom[778] = 0
    set ib_skillList[779] = 'Auco'
    set ib_skillName[779] = "不稳定化合物"
    set ib_skillCustom[779] = 0
    set ib_skillList[780] = 'Auhf'
    set ib_skillName[780] = "邪恶狂热"
    set ib_skillCustom[780] = 0
    set ib_skillList[781] = 'Ault'
    set ib_skillName[781] = "夜视能力"
    set ib_skillCustom[781] = 0
    set ib_skillList[782] = 'Auns'
    set ib_skillName[782] = "反召唤建筑"
    set ib_skillCustom[782] = 0
    set ib_skillList[783] = 'Aven'
    set ib_skillName[783] = "浸毒武器"
    set ib_skillCustom[783] = 0
    set ib_skillList[784] = 'Avng'
    set ib_skillName[784] = "复仇之魂"
    set ib_skillCustom[784] = 0
    set ib_skillList[785] = 'Avul'
    set ib_skillName[785] = "无敌的"
    set ib_skillCustom[785] = 0
    set ib_skillList[786] = 'Awan'
    set ib_skillName[786] = "游荡者"
    set ib_skillCustom[786] = 0
    set ib_skillList[787] = 'Awar'
    set ib_skillName[787] = "粉碎"
    set ib_skillCustom[787] = 0
    set ib_skillList[788] = 'Aweb'
    set ib_skillName[788] = "蛛网"
    set ib_skillCustom[788] = 0
    set ib_skillList[789] = 'Awfb'
    set ib_skillName[789] = "霹雳闪电"
    set ib_skillCustom[789] = 0
    set ib_skillList[790] = 'Awh2'
    set ib_skillName[790] = "采集"
    set ib_skillCustom[790] = 0
    set ib_skillList[791] = 'Awha'
    set ib_skillName[791] = "采集"
    set ib_skillCustom[791] = 0
    set ib_skillList[792] = 'Awhe'
    set ib_skillName[792] = "医疗"
    set ib_skillCustom[792] = 0
    set ib_skillList[793] = 'Awrg'
    set ib_skillName[793] = "战争践踏"
    set ib_skillCustom[793] = 0
    set ib_skillList[794] = 'Awrh'
    set ib_skillName[794] = "战争践踏"
    set ib_skillCustom[794] = 0
    set ib_skillList[795] = 'Awrp'
    set ib_skillName[795] = "传送门技能"
    set ib_skillCustom[795] = 0
    set ib_skillList[796] = 'Awrs'
    set ib_skillName[796] = "战争践踏"
    set ib_skillCustom[796] = 0
    set ib_skillList[797] = 'Azcr'
    set ib_skillName[797] = "致命一击"
    set ib_skillCustom[797] = 0
    set ib_skillList[798] = 'Bdbb'
    set ib_skillName[798] = "吸取生命值和魔法值（附加）"
    set ib_skillCustom[798] = 0
    set ib_skillList[799] = 'Bdbl'
    set ib_skillName[799] = "吸取生命（附加）"
    set ib_skillCustom[799] = 0
endfunction
function IB_SkillFill10 takes nothing returns nothing
    set ib_skillList[800] = 'Bdbm'
    set ib_skillName[800] = "吸取魔法（附加）"
    set ib_skillCustom[800] = 0
    set ib_skillList[801] = 'SCae'
    set ib_skillName[801] = "耐久光环"
    set ib_skillCustom[801] = 0
    set ib_skillList[802] = 'SCc1'
    set ib_skillName[802] = "飓风"
    set ib_skillCustom[802] = 0
    set ib_skillList[803] = 'SCva'
    set ib_skillName[803] = "窃取生命"
    set ib_skillCustom[803] = 0
    set ib_skillList[804] = 'SNdc'
    set ib_skillName[804] = "黑暗转换"
    set ib_skillCustom[804] = 0
    set ib_skillList[805] = 'SNdd'
    set ib_skillName[805] = "死亡凋零"
    set ib_skillCustom[805] = 0
    set ib_skillList[806] = 'SNeq'
    set ib_skillName[806] = "地震"
    set ib_skillCustom[806] = 0
    set ib_skillList[807] = 'SNin'
    set ib_skillName[807] = "地狱火"
    set ib_skillCustom[807] = 0
    set ib_skillList[808] = 'Sbsk'
    set ib_skillName[808] = "狂暴愤怒升级"
    set ib_skillCustom[808] = 0
    set ib_skillList[809] = 'Sbtl'
    set ib_skillName[809] = "战备状态"
    set ib_skillCustom[809] = 0
    set ib_skillList[810] = 'Sch2'
    set ib_skillName[810] = "保持原位"
    set ib_skillCustom[810] = 0
    set ib_skillList[811] = 'Sch3'
    set ib_skillName[811] = "保持原位"
    set ib_skillCustom[811] = 0
    set ib_skillList[812] = 'Sch4'
    set ib_skillName[812] = "保持原位"
    set ib_skillCustom[812] = 0
    set ib_skillList[813] = 'Sch5'
    set ib_skillName[813] = "保持原位"
    set ib_skillCustom[813] = 0
    set ib_skillList[814] = 'Scri'
    set ib_skillName[814] = "残废"
    set ib_skillCustom[814] = 0
    set ib_skillList[815] = 'Sdro'
    set ib_skillName[815] = "卸载"
    set ib_skillCustom[815] = 0
    set ib_skillList[816] = 'Slo2'
    set ib_skillName[816] = "装载小精灵"
    set ib_skillCustom[816] = 0
    set ib_skillList[817] = 'Slo3'
    set ib_skillName[817] = "装载"
    set ib_skillCustom[817] = 0
    set ib_skillList[818] = 'Sloa'
    set ib_skillName[818] = "装载"
    set ib_skillCustom[818] = 0
    set ib_skillList[819] = 'Sshm'
    set ib_skillName[819] = "影遁"
    set ib_skillCustom[819] = 0
    set ib_skillList[820] = 'Suhf'
    set ib_skillName[820] = "邪恶狂热"
    set ib_skillCustom[820] = 0
    set ib_skillList[821] = 'W000'
    set ib_skillName[821] = "[翅膀]堕落天使之翼"
    set ib_skillCustom[821] = 0
    set ib_skillList[822] = 'W002'
    set ib_skillName[822] = "[翅膀]移动速度 +100"
    set ib_skillCustom[822] = 0
    set ib_skillList[823] = 'W020'
    set ib_skillName[823] = "[翅膀]炽天使之翼"
    set ib_skillCustom[823] = 0
    set ib_skillList[824] = 'W021'
    set ib_skillName[824] = "[翅膀]恶魔之翼"
    set ib_skillCustom[824] = 0
    set ib_skillList[825] = 'W022'
    set ib_skillName[825] = "暗影庇护"
    set ib_skillCustom[825] = 0
    set ib_skillList[826] = 'W023'
    set ib_skillName[826] = "群体传送"
    set ib_skillCustom[826] = 0
    set ib_skillList[827] = 'W024'
    set ib_skillName[827] = "闪烁"
    set ib_skillCustom[827] = 0
    set ib_skillList[828] = 'W070'
    set ib_skillName[828] = "[光环]邪恶: 移速+20% 回血+30"
    set ib_skillCustom[828] = 0
    set ib_skillList[829] = 'W071'
    set ib_skillName[829] = "[光环]吸血 +40%"
    set ib_skillCustom[829] = 0
    set ib_skillList[830] = 'W072'
    set ib_skillName[830] = "闪避 30%"
    set ib_skillCustom[830] = 0
    set ib_skillList[831] = 'W073'
    set ib_skillName[831] = "[光环]魔法恢复 +300%"
    set ib_skillCustom[831] = 0
    set ib_skillList[832] = 'W074'
    set ib_skillName[832] = "[光环]每秒回复最大生命 3%"
    set ib_skillCustom[832] = 0
    set ib_skillList[833] = 'W075'
    set ib_skillName[833] = "重生"
    set ib_skillCustom[833] = 0
    set ib_skillList[834] = 'W076'
    set ib_skillName[834] = "[光环]命令: 攻击力 +50%"
    set ib_skillCustom[834] = 0
    set ib_skillList[835] = 'W077'
    set ib_skillName[835] = "[光环]攻击速度 +40%"
    set ib_skillCustom[835] = 0
    set ib_skillList[836] = 'W078'
    set ib_skillName[836] = "致命一击 35% x3"
    set ib_skillCustom[836] = 0
    set ib_skillList[837] = 'W079'
    set ib_skillName[837] = "[光环]治疗光环(展示)"
    set ib_skillCustom[837] = 0
    set ib_skillList[838] = 'W080'
    set ib_skillName[838] = "[书]堕落天使"
    set ib_skillCustom[838] = 0
    set ib_skillList[839] = 'W081'
    set ib_skillName[839] = "[书]炽天使"
    set ib_skillCustom[839] = 0
    set ib_skillList[840] = 'W082'
    set ib_skillName[840] = "[书]恶魔"
    set ib_skillCustom[840] = 0
    set ib_skillList[841] = 'W085'
    set ib_skillName[841] = "[翅膀]星魂之力"
    set ib_skillCustom[841] = 0
    set ib_skillList[842] = 'W089'
    set ib_skillName[842] = "灰烬雷暴"
    set ib_skillCustom[842] = 0
    set ib_skillList[843] = 'W090'
    set ib_skillName[843] = "[星魂]献祭"
    set ib_skillCustom[843] = 0
    set ib_skillList[844] = 'W091'
    set ib_skillName[844] = "[手]重击"
    set ib_skillCustom[844] = 0
    set ib_skillList[845] = 'W092'
    set ib_skillName[845] = "雷霆一击-灰烬雷暴"
    set ib_skillCustom[845] = 0
    set ib_skillList[846] = 'W093'
    set ib_skillName[846] = "火箭群-灰烬雷暴"
    set ib_skillCustom[846] = 0
    set ib_skillList[847] = 'W095'
    set ib_skillName[847] = "[星魂]移动速度 顶满"
    set ib_skillCustom[847] = 0
    set ib_skillList[848] = 'RStm'
    set ib_skillName[848] = "风暴之锤"
    set ib_skillCustom[848] = 0
    set ib_skillList[849] = 'RSta'
    set ib_skillName[849] = "惊吓"
    set ib_skillCustom[849] = 0
    set ib_skillList[850] = 'RHeW'
    set ib_skillName[850] = "医疗波"
    set ib_skillCustom[850] = 0
    set ib_skillList[851] = 'RoHx'
    set ib_skillName[851] = "妖术"
    set ib_skillCustom[851] = 0
    set ib_skillList[852] = 'RVdo'
    set ib_skillName[852] = "巫毒幽魂"
    set ib_skillCustom[852] = 0
    set ib_skillList[853] = 'SCmd'
    set ib_skillName[853] = "scmd"
    set ib_skillCustom[853] = 0
    set ib_skillList[854] = 'Afhg'
    set ib_skillName[854] = "afhg"
    set ib_skillCustom[854] = 0
    set ib_skillList[855] = 'Umri'
    set ib_skillName[855] = "镜像"
    set ib_skillCustom[855] = 0
    set ib_skillList[856] = 'Cbof'
    set ib_skillName[856] = "火焰呼吸"
    set ib_skillCustom[856] = 0
    set ib_skillList[857] = 'Cdrh'
    set ib_skillName[857] = "醉酒云雾"
    set ib_skillCustom[857] = 0
    set ib_skillList[858] = 'Ifrb'
    set ib_skillName[858] = "霹雳闪电"
    set ib_skillCustom[858] = 0
    set ib_skillList[859] = 'Arcg'
    set ib_skillName[859] = "arcg"
    set ib_skillCustom[859] = 0
    set ib_skillList[860] = 'Srcg'
    set ib_skillName[860] = "srcg"
    set ib_skillCustom[860] = 0
    set ib_skillList[861] = 'Dchn'
    set ib_skillName[861] = "闪电链"
    set ib_skillCustom[861] = 0
    set ib_skillList[862] = 'DTcl'
    set ib_skillName[862] = "闪电链"
    set ib_skillCustom[862] = 0
    set ib_skillList[863] = 'DTfs'
    set ib_skillName[863] = "野兽幽魂"
    set ib_skillCustom[863] = 0
    set ib_skillList[864] = 'HAwt'
    set ib_skillName[864] = "治疗守卫光环"
    set ib_skillCustom[864] = 0
    set ib_skillList[865] = 'DTtw'
    set ib_skillName[865] = "治疗守卫"
    set ib_skillCustom[865] = 0
    set ib_skillList[866] = 'Sbrz'
    set ib_skillName[866] = "sbrz"
    set ib_skillCustom[866] = 0
    set ib_skillList[867] = 'CrnA'
    set ib_skillName[867] = "crna"
    set ib_skillCustom[867] = 0
    set ib_skillList[868] = 'CrnH'
    set ib_skillName[868] = "crnh"
    set ib_skillCustom[868] = 0
    set ib_skillList[869] = 'Cans'
    set ib_skillName[869] = "野兽幽魂"
    set ib_skillCustom[869] = 0
    set ib_skillList[870] = 'Ageo'
    set ib_skillName[870] = "ageo"
    set ib_skillCustom[870] = 0
    set ib_skillList[871] = 'Sslw'
    set ib_skillName[871] = "减速"
    set ib_skillCustom[871] = 0
    set ib_skillList[872] = 'Dbln'
    set ib_skillName[872] = "闪烁"
    set ib_skillCustom[872] = 0
    set ib_skillList[873] = 'TalR'
    set ib_skillName[873] = "talr"
    set ib_skillCustom[873] = 0
    set ib_skillList[874] = 'Mror'
    set ib_skillName[874] = "咆哮"
    set ib_skillCustom[874] = 0
    set ib_skillList[875] = 'Cmsh'
    set ib_skillName[875] = "cmsh"
    set ib_skillCustom[875] = 0
    set ib_skillList[876] = 'Fmsh'
    set ib_skillName[876] = "fmsh"
    set ib_skillCustom[876] = 0
    set ib_skillList[877] = 'ClvS'
    set ib_skillName[877] = "分裂攻击"
    set ib_skillCustom[877] = 0
    set ib_skillList[878] = 'Tmsh'
    set ib_skillName[878] = "tmsh"
    set ib_skillCustom[878] = 0
    set ib_skillList[879] = 'RslH'
    set ib_skillName[879] = "硬化皮肤"
    set ib_skillCustom[879] = 0
endfunction
function IB_SkillFill11 takes nothing returns nothing
    set ib_skillList[880] = 'Rt11'
    set ib_skillName[880] = "rt11"
    set ib_skillCustom[880] = 0
    set ib_skillList[881] = 'TalK'
    set ib_skillName[881] = "talk"
    set ib_skillCustom[881] = 0
    set ib_skillList[882] = 'Rt12'
    set ib_skillName[882] = "rt12"
    set ib_skillCustom[882] = 0
    set ib_skillList[883] = 'RHex'
    set ib_skillName[883] = "医疗波"
    set ib_skillCustom[883] = 0
    set ib_skillList[884] = 'RHef'
    set ib_skillName[884] = "医疗波"
    set ib_skillCustom[884] = 0
    set ib_skillList[885] = 'Rt13'
    set ib_skillName[885] = "rt13"
    set ib_skillCustom[885] = 0
    set ib_skillList[886] = 'TalS'
    set ib_skillName[886] = "tals"
    set ib_skillCustom[886] = 0
    set ib_skillList[887] = 'CboR'
    set ib_skillName[887] = "火焰呼吸"
    set ib_skillCustom[887] = 0
    set ib_skillList[888] = 'SBt1'
    set ib_skillName[888] = "sbt1"
    set ib_skillCustom[888] = 0
    set ib_skillList[889] = 'CboB'
    set ib_skillName[889] = "火焰呼吸"
    set ib_skillCustom[889] = 0
    set ib_skillList[890] = 'SBt2'
    set ib_skillName[890] = "sbt2"
    set ib_skillCustom[890] = 0
    set ib_skillList[891] = 'CboQ'
    set ib_skillName[891] = "火焰呼吸"
    set ib_skillCustom[891] = 0
    set ib_skillList[892] = 'Sbt3'
    set ib_skillName[892] = "sbt3"
    set ib_skillCustom[892] = 0
    set ib_skillList[893] = 'Mtl1'
    set ib_skillName[893] = "mtl1"
    set ib_skillCustom[893] = 0
    set ib_skillList[894] = 'Mtl2'
    set ib_skillName[894] = "mtl2"
    set ib_skillCustom[894] = 0
    set ib_skillList[895] = 'Mtl3'
    set ib_skillName[895] = "mtl3"
    set ib_skillCustom[895] = 0
    set ib_skillList[896] = 'Cdh1'
    set ib_skillName[896] = "醉酒云雾"
    set ib_skillCustom[896] = 0
    set ib_skillList[897] = 'DHt1'
    set ib_skillName[897] = "dht1"
    set ib_skillCustom[897] = 0
    set ib_skillList[898] = 'DHt2'
    set ib_skillName[898] = "dht2"
    set ib_skillCustom[898] = 0
    set ib_skillList[899] = 'Cdh2'
    set ib_skillName[899] = "醉酒云雾"
    set ib_skillCustom[899] = 0
    set ib_skillList[900] = 'Cdh3'
    set ib_skillName[900] = "醉酒云雾"
    set ib_skillCustom[900] = 0
    set ib_skillList[901] = 'DHt3'
    set ib_skillName[901] = "dht3"
    set ib_skillCustom[901] = 0
    set ib_skillList[902] = 'EvmB'
    set ib_skillName[902] = "浸毒武器"
    set ib_skillCustom[902] = 0
    set ib_skillList[903] = 'SwT1'
    set ib_skillName[903] = "毒蛇守卫"
    set ib_skillCustom[903] = 0
    set ib_skillList[904] = 'SpW1'
    set ib_skillName[904] = "spw1"
    set ib_skillCustom[904] = 0
    set ib_skillList[905] = 'SwT2'
    set ib_skillName[905] = "毒蛇守卫"
    set ib_skillCustom[905] = 0
    set ib_skillList[906] = 'SpW2'
    set ib_skillName[906] = "spw2"
    set ib_skillCustom[906] = 0
    set ib_skillList[907] = 'SwT3'
    set ib_skillName[907] = "毒蛇守卫"
    set ib_skillCustom[907] = 0
    set ib_skillList[908] = 'SpW3'
    set ib_skillName[908] = "spw3"
    set ib_skillCustom[908] = 0
    set ib_skillList[909] = 'RTs1'
    set ib_skillName[909] = "rts1"
    set ib_skillCustom[909] = 0
    set ib_skillList[910] = 'RTs2'
    set ib_skillName[910] = "rts2"
    set ib_skillCustom[910] = 0
    set ib_skillList[911] = 'RTs3'
    set ib_skillName[911] = "增加攻击力的物品"
    set ib_skillCustom[911] = 0
    set ib_skillList[912] = 'KTs1'
    set ib_skillName[912] = "kts1"
    set ib_skillCustom[912] = 0
    set ib_skillList[913] = 'KTs2'
    set ib_skillName[913] = "kts2"
    set ib_skillCustom[913] = 0
    set ib_skillList[914] = 'KTs3'
    set ib_skillName[914] = "kts3"
    set ib_skillCustom[914] = 0
    set ib_skillList[915] = 'CTs1'
    set ib_skillName[915] = "cts1"
    set ib_skillCustom[915] = 0
    set ib_skillList[916] = 'CTs2'
    set ib_skillName[916] = "cts2"
    set ib_skillCustom[916] = 0
    set ib_skillList[917] = 'CTs3'
    set ib_skillName[917] = "cts3"
    set ib_skillCustom[917] = 0
    set ib_skillList[918] = 'DHit'
    set ib_skillName[918] = "醉酒云雾"
    set ib_skillCustom[918] = 0
    set ib_skillList[919] = 'RUt1'
    set ib_skillName[919] = "rut1"
    set ib_skillCustom[919] = 0
    set ib_skillList[920] = 'RUa1'
    set ib_skillName[920] = "惊吓"
    set ib_skillCustom[920] = 0
    set ib_skillList[921] = 'RUa2'
    set ib_skillName[921] = "惊吓"
    set ib_skillCustom[921] = 0
    set ib_skillList[922] = 'RUt2'
    set ib_skillName[922] = "rut2"
    set ib_skillCustom[922] = 0
    set ib_skillList[923] = 'RUa3'
    set ib_skillName[923] = "惊吓"
    set ib_skillCustom[923] = 0
    set ib_skillList[924] = 'RUt3'
    set ib_skillName[924] = "rut3"
    set ib_skillCustom[924] = 0
    set ib_skillList[925] = 'VDS1'
    set ib_skillName[925] = "巫毒幽魂"
    set ib_skillCustom[925] = 0
    set ib_skillList[926] = 'VSt1'
    set ib_skillName[926] = "vst1"
    set ib_skillCustom[926] = 0
    set ib_skillList[927] = 'VDS2'
    set ib_skillName[927] = "巫毒幽魂"
    set ib_skillCustom[927] = 0
    set ib_skillList[928] = 'VSt2'
    set ib_skillName[928] = "vst2"
    set ib_skillCustom[928] = 0
    set ib_skillList[929] = 'VDS3'
    set ib_skillName[929] = "巫毒幽魂"
    set ib_skillCustom[929] = 0
    set ib_skillList[930] = 'VSt3'
    set ib_skillName[930] = "vst3"
    set ib_skillCustom[930] = 0
    set ib_skillList[931] = 'Umi1'
    set ib_skillName[931] = "镜像"
    set ib_skillCustom[931] = 0
    set ib_skillList[932] = 'CUt1'
    set ib_skillName[932] = "cut1"
    set ib_skillCustom[932] = 0
    set ib_skillList[933] = 'Umi2'
    set ib_skillName[933] = "镜像"
    set ib_skillCustom[933] = 0
    set ib_skillList[934] = 'CUt2'
    set ib_skillName[934] = "cut2"
    set ib_skillCustom[934] = 0
    set ib_skillList[935] = 'Umi3'
    set ib_skillName[935] = "镜像"
    set ib_skillCustom[935] = 0
    set ib_skillList[936] = 'CUt3'
    set ib_skillName[936] = "cut3"
    set ib_skillCustom[936] = 0
    set ib_skillList[937] = 'RHee'
    set ib_skillName[937] = "医疗波"
    set ib_skillCustom[937] = 0
    set ib_skillList[938] = 'Sstb'
    set ib_skillName[938] = "sstb"
    set ib_skillCustom[938] = 0
    set ib_skillList[939] = 'Pstb'
    set ib_skillName[939] = "pstb"
    set ib_skillCustom[939] = 0
    set ib_skillList[940] = 'Jcnt'
    set ib_skillName[940] = "控制魔法"
    set ib_skillCustom[940] = 0
    set ib_skillList[941] = 'Mrp1'
    set ib_skillName[941] = "mrp1"
    set ib_skillCustom[941] = 0
    set ib_skillList[942] = 'Mrp2'
    set ib_skillName[942] = "mrp2"
    set ib_skillCustom[942] = 0
    set ib_skillList[943] = 'Mrp3'
    set ib_skillName[943] = "mrp3"
    set ib_skillCustom[943] = 0
    set ib_skillList[944] = 'Mrp4'
    set ib_skillName[944] = "mrp4"
    set ib_skillCustom[944] = 0
    set ib_skillList[945] = 'WrsB'
    set ib_skillName[945] = "咆哮"
    set ib_skillCustom[945] = 0
    set ib_skillList[946] = 'ClrD'
    set ib_skillName[946] = "驱逐魔法"
    set ib_skillCustom[946] = 0
    set ib_skillList[947] = 'ClrP'
    set ib_skillName[947] = "clrp"
    set ib_skillCustom[947] = 0
    set ib_skillList[948] = 'AdsR'
    set ib_skillName[948] = "生命恢复"
    set ib_skillCustom[948] = 0
    set ib_skillList[949] = 'AdsP'
    set ib_skillName[949] = "adsp"
    set ib_skillCustom[949] = 0
    set ib_skillList[950] = 'Cres'
    set ib_skillName[950] = "复活"
    set ib_skillCustom[950] = 0
    set ib_skillList[951] = 'Cent'
    set ib_skillName[951] = "纠缠根须"
    set ib_skillCustom[951] = 0
    set ib_skillList[952] = 'ClwP'
    set ib_skillName[952] = "clwp"
    set ib_skillCustom[952] = 0
    set ib_skillList[953] = 'Cshb'
    set ib_skillName[953] = "霹雳闪电"
    set ib_skillCustom[953] = 0
    set ib_skillList[954] = 'RoFF'
    set ib_skillName[954] = "火焰雨"
    set ib_skillCustom[954] = 0
    set ib_skillList[955] = 'Kslm'
    set ib_skillName[955] = "雷霆一击"
    set ib_skillCustom[955] = 0
    set ib_skillList[956] = 'Ssth'
    set ib_skillName[956] = "ssth"
    set ib_skillCustom[956] = 0
    set ib_skillList[957] = 'Krsh'
    set ib_skillName[957] = "硬化皮肤"
    set ib_skillCustom[957] = 0
    set ib_skillList[958] = 'ShdB'
    set ib_skillName[958] = "霹雳闪电"
    set ib_skillCustom[958] = 0
    set ib_skillList[959] = 'SmFH'
    set ib_skillName[959] = "野兽幽魂"
    set ib_skillCustom[959] = 0
endfunction
function IB_SkillFill12 takes nothing returns nothing
    set ib_skillList[960] = 'SmGF'
    set ib_skillName[960] = "野兽幽魂"
    set ib_skillCustom[960] = 0
    set ib_skillList[961] = 'Simp'
    set ib_skillName[961] = "野兽幽魂"
    set ib_skillCustom[961] = 0
    set ib_skillList[962] = 'DrnB'
    set ib_skillName[962] = "致命一击"
    set ib_skillCustom[962] = 0
    set ib_skillList[963] = 'ThPP'
    set ib_skillName[963] = "thpp"
    set ib_skillCustom[963] = 0
    set ib_skillList[964] = 'ClTP'
    set ib_skillName[964] = "闪电链"
    set ib_skillCustom[964] = 0
    set ib_skillList[965] = 'Kthn'
    set ib_skillName[965] = "荆棘光环"
    set ib_skillCustom[965] = 0
    set ib_skillList[966] = 'Lspp'
    set ib_skillName[966] = "lspp"
    set ib_skillCustom[966] = 0
    set ib_skillList[967] = 'Mspp'
    set ib_skillName[967] = "mspp"
    set ib_skillCustom[967] = 0
    set ib_skillList[968] = 'Gspp'
    set ib_skillName[968] = "gspp"
    set ib_skillCustom[968] = 0
    set ib_skillList[969] = 'Hchp'
    set ib_skillName[969] = "hchp"
    set ib_skillCustom[969] = 0
    set ib_skillList[970] = 'Hbat'
    set ib_skillName[970] = "闪电之球(新的)"
    set ib_skillCustom[970] = 0
    set ib_skillList[971] = 'Hcr1'
    set ib_skillName[971] = "致命一击"
    set ib_skillCustom[971] = 0
    set ib_skillList[972] = 'Hcr2'
    set ib_skillName[972] = "致命一击"
    set ib_skillCustom[972] = 0
    set ib_skillList[973] = 'Hcr3'
    set ib_skillName[973] = "致命一击"
    set ib_skillCustom[973] = 0
    set ib_skillList[974] = 'Hcr4'
    set ib_skillName[974] = "致命一击"
    set ib_skillCustom[974] = 0
    set ib_skillList[975] = 'Spr0'
    set ib_skillName[975] = "spr0"
    set ib_skillCustom[975] = 0
    set ib_skillList[976] = 'SpS1'
    set ib_skillName[976] = "sps1"
    set ib_skillCustom[976] = 0
    set ib_skillList[977] = 'SpS2'
    set ib_skillName[977] = "sps2"
    set ib_skillCustom[977] = 0
    set ib_skillList[978] = 'SpS3'
    set ib_skillName[978] = "sps3"
    set ib_skillCustom[978] = 0
    set ib_skillList[979] = 'SpS4'
    set ib_skillName[979] = "sps4"
    set ib_skillCustom[979] = 0
    set ib_skillList[980] = 'SpD1'
    set ib_skillName[980] = "硬化皮肤"
    set ib_skillCustom[980] = 0
    set ib_skillList[981] = 'SpD2'
    set ib_skillName[981] = "硬化皮肤"
    set ib_skillCustom[981] = 0
    set ib_skillList[982] = 'SpD3'
    set ib_skillName[982] = "硬化皮肤"
    set ib_skillCustom[982] = 0
    set ib_skillList[983] = 'SpD4'
    set ib_skillName[983] = "硬化皮肤"
    set ib_skillCustom[983] = 0
    set ib_skillList[984] = 'Cbs0'
    set ib_skillName[984] = "通魔"
    set ib_skillCustom[984] = 0
    set ib_skillList[985] = 'Cbs1'
    set ib_skillName[985] = "通魔"
    set ib_skillCustom[985] = 0
    set ib_skillList[986] = 'Cbs2'
    set ib_skillName[986] = "通魔"
    set ib_skillCustom[986] = 0
    set ib_skillList[987] = 'Cbs3'
    set ib_skillName[987] = "通魔"
    set ib_skillCustom[987] = 0
    set ib_skillList[988] = 'Spr1'
    set ib_skillName[988] = "spr1"
    set ib_skillCustom[988] = 0
    set ib_skillList[989] = 'Spr2'
    set ib_skillName[989] = "spr2"
    set ib_skillCustom[989] = 0
    set ib_skillList[990] = 'Spr3'
    set ib_skillName[990] = "spr3"
    set ib_skillCustom[990] = 0
    set ib_skillList[991] = 'Sp20'
    set ib_skillName[991] = "sp20"
    set ib_skillCustom[991] = 0
    set ib_skillList[992] = 'Sp30'
    set ib_skillName[992] = "sp30"
    set ib_skillCustom[992] = 0
    set ib_skillList[993] = 'Sp40'
    set ib_skillName[993] = "sp40"
    set ib_skillCustom[993] = 0
    set ib_skillList[994] = 'SsT0'
    set ib_skillName[994] = "sst0"
    set ib_skillCustom[994] = 0
    set ib_skillList[995] = 'Sp21'
    set ib_skillName[995] = "sp21"
    set ib_skillCustom[995] = 0
    set ib_skillList[996] = 'Sp31'
    set ib_skillName[996] = "sp31"
    set ib_skillCustom[996] = 0
    set ib_skillList[997] = 'Sp41'
    set ib_skillName[997] = "sp41"
    set ib_skillCustom[997] = 0
    set ib_skillList[998] = 'SsT1'
    set ib_skillName[998] = "sst1"
    set ib_skillCustom[998] = 0
    set ib_skillList[999] = 'Sp22'
    set ib_skillName[999] = "sp22"
    set ib_skillCustom[999] = 0
    set ib_skillList[1000] = 'Sp32'
    set ib_skillName[1000] = "sp32"
    set ib_skillCustom[1000] = 0
    set ib_skillList[1001] = 'Sp43'
    set ib_skillName[1001] = "sp43"
    set ib_skillCustom[1001] = 0
    set ib_skillList[1002] = 'SsT2'
    set ib_skillName[1002] = "sst2"
    set ib_skillCustom[1002] = 0
    set ib_skillList[1003] = 'Sp13'
    set ib_skillName[1003] = "sp13"
    set ib_skillCustom[1003] = 0
    set ib_skillList[1004] = 'Sp33'
    set ib_skillName[1004] = "sp33"
    set ib_skillCustom[1004] = 0
    set ib_skillList[1005] = 'Sp34'
    set ib_skillName[1005] = "sp34"
    set ib_skillCustom[1005] = 0
    set ib_skillList[1006] = 'SsT3'
    set ib_skillName[1006] = "sst3"
    set ib_skillCustom[1006] = 0
    set ib_skillList[1007] = 'Rara'
    set ib_skillName[1007] = "rara"
    set ib_skillCustom[1007] = 0
    set ib_skillList[1008] = 'AMRz'
    set ib_skillName[1008] = "amrz"
    set ib_skillCustom[1008] = 0
    set ib_skillList[1009] = 'Rgld'
    set ib_skillName[1009] = "金箱子"
    set ib_skillCustom[1009] = 0
    set ib_skillList[1010] = 'Ibld'
    set ib_skillName[1010] = "嗜血术"
    set ib_skillCustom[1010] = 0
    set ib_skillList[1011] = 'IshP'
    set ib_skillName[1011] = "ishp"
    set ib_skillCustom[1011] = 0
    set ib_skillList[1012] = 'Omth'
    set ib_skillName[1012] = "能带有火焰伤害的物品"
    set ib_skillCustom[1012] = 0
    set ib_skillList[1013] = 'Pmh1'
    set ib_skillName[1013] = "pmh1"
    set ib_skillCustom[1013] = 0
    set ib_skillList[1014] = 'Shrd'
    set ib_skillName[1014] = "shrd"
    set ib_skillCustom[1014] = 0
    set ib_skillList[1015] = 'Pprl'
    set ib_skillName[1015] = "残废"
    set ib_skillCustom[1015] = 0
    set ib_skillList[1016] = 'Pmh2'
    set ib_skillName[1016] = "pmh2"
    set ib_skillCustom[1016] = 0
    set ib_skillList[1017] = 'Shk0'
    set ib_skillName[1017] = "通魔"
    set ib_skillCustom[1017] = 0
    set ib_skillList[1018] = 'dslw'
    set ib_skillName[1018] = "减速"
    set ib_skillCustom[1018] = 0
    set ib_skillList[1019] = 'Shk1'
    set ib_skillName[1019] = "通魔"
    set ib_skillCustom[1019] = 0
    set ib_skillList[1020] = 'Tcrn'
    set ib_skillName[1020] = "tcrn"
    set ib_skillCustom[1020] = 0
    set ib_skillList[1021] = 'Shsw'
    set ib_skillName[1021] = "shsw"
    set ib_skillCustom[1021] = 0
    set ib_skillList[1022] = 'Shel'
    set ib_skillName[1022] = "shel"
    set ib_skillCustom[1022] = 0
    set ib_skillList[1023] = 'Shk2'
    set ib_skillName[1023] = "通魔"
    set ib_skillCustom[1023] = 0
    set ib_skillList[1024] = 'Shk3'
    set ib_skillName[1024] = "通魔"
    set ib_skillCustom[1024] = 0
    set ib_skillList[1025] = 'Shst'
    set ib_skillName[1025] = "shst"
    set ib_skillCustom[1025] = 0
    set ib_skillList[1026] = 'Wst1'
    set ib_skillName[1026] = "wst1"
    set ib_skillCustom[1026] = 0
    set ib_skillList[1027] = 'Wst2'
    set ib_skillName[1027] = "wst2"
    set ib_skillCustom[1027] = 0
    set ib_skillList[1028] = 'SR20'
    set ib_skillName[1028] = "sr20"
    set ib_skillCustom[1028] = 0
    set ib_skillList[1029] = 'SP30'
    set ib_skillName[1029] = "sp30"
    set ib_skillCustom[1029] = 0
    set ib_skillList[1030] = 'SP40'
    set ib_skillName[1030] = "sp40"
    set ib_skillCustom[1030] = 0
    set ib_skillList[1031] = 'EAS1'
    set ib_skillName[1031] = "eas1"
    set ib_skillCustom[1031] = 0
    set ib_skillList[1032] = 'EAS2'
    set ib_skillName[1032] = "eas2"
    set ib_skillCustom[1032] = 0
    set ib_skillList[1033] = 'EAS3'
    set ib_skillName[1033] = "eas3"
    set ib_skillCustom[1033] = 0
    set ib_skillList[1034] = 'EAS4'
    set ib_skillName[1034] = "eas4"
    set ib_skillCustom[1034] = 0
    set ib_skillList[1035] = 'EndA'
    set ib_skillName[1035] = "耐久光环"
    set ib_skillCustom[1035] = 0
    set ib_skillList[1036] = 'Wsp0'
    set ib_skillName[1036] = "通魔"
    set ib_skillCustom[1036] = 0
    set ib_skillList[1037] = 'DStn'
    set ib_skillName[1037] = "霹雳闪电"
    set ib_skillCustom[1037] = 0
    set ib_skillList[1038] = 'Wsp1'
    set ib_skillName[1038] = "通魔"
    set ib_skillCustom[1038] = 0
    set ib_skillList[1039] = 'ArmB'
    set ib_skillName[1039] = "心灵之火"
    set ib_skillCustom[1039] = 0
endfunction
function IB_SkillFill13 takes nothing returns nothing
    set ib_skillList[1040] = 'Wsp2'
    set ib_skillName[1040] = "通魔"
    set ib_skillCustom[1040] = 0
    set ib_skillList[1041] = 'DSn2'
    set ib_skillName[1041] = "霹雳闪电"
    set ib_skillCustom[1041] = 0
    set ib_skillList[1042] = 'Wsp3'
    set ib_skillName[1042] = "通魔"
    set ib_skillCustom[1042] = 0
    set ib_skillList[1043] = 'Wst3'
    set ib_skillName[1043] = "wst3"
    set ib_skillCustom[1043] = 0
    set ib_skillList[1044] = 'Can1'
    set ib_skillName[1044] = "野兽幽魂"
    set ib_skillCustom[1044] = 0
    set ib_skillList[1045] = 'Anc1'
    set ib_skillName[1045] = "anc1"
    set ib_skillCustom[1045] = 0
    set ib_skillList[1046] = 'HAn1'
    set ib_skillName[1046] = "治疗守卫光环"
    set ib_skillCustom[1046] = 0
    set ib_skillList[1047] = 'HAn2'
    set ib_skillName[1047] = "治疗守卫光环"
    set ib_skillCustom[1047] = 0
    set ib_skillList[1048] = 'HAn3'
    set ib_skillName[1048] = "治疗守卫光环"
    set ib_skillCustom[1048] = 0
    set ib_skillList[1049] = 'Can2'
    set ib_skillName[1049] = "野兽幽魂"
    set ib_skillCustom[1049] = 0
    set ib_skillList[1050] = 'Anc2'
    set ib_skillName[1050] = "anc2"
    set ib_skillCustom[1050] = 0
    set ib_skillList[1051] = 'Can3'
    set ib_skillName[1051] = "野兽幽魂"
    set ib_skillCustom[1051] = 0
    set ib_skillList[1052] = 'Anc3'
    set ib_skillName[1052] = "anc3"
    set ib_skillCustom[1052] = 0
    set ib_skillList[1053] = 'Cplz'
    set ib_skillName[1053] = "粉碎"
    set ib_skillCustom[1053] = 0
    set ib_skillList[1054] = 'CTh1'
    set ib_skillName[1054] = "cth1"
    set ib_skillCustom[1054] = 0
    set ib_skillList[1055] = 'Camp'
    set ib_skillName[1055] = "camp"
    set ib_skillCustom[1055] = 0
    set ib_skillList[1056] = 'A000'
    set ib_skillName[1056] = "闪避"
    set ib_skillCustom[1056] = 1
    set ib_skillList[1057] = 'Jsps'
    set ib_skillName[1057] = "魔法盗取"
    set ib_skillCustom[1057] = 0
    set ib_skillList[1058] = 'A001'
    set ib_skillName[1058] = "能召唤熊怪的物品"
    set ib_skillCustom[1058] = 1
    set ib_skillList[1059] = 'A002'
    set ib_skillName[1059] = "毒蛇守卫"
    set ib_skillCustom[1059] = 1
    set ib_skillList[1060] = 'A004'
    set ib_skillName[1060] = "静止陷阱"
    set ib_skillCustom[1060] = 1
    set ib_skillList[1061] = 'Kchg'
    set ib_skillName[1061] = "kchg"
    set ib_skillCustom[1061] = 0
    set ib_skillList[1062] = 'A003'
    set ib_skillName[1062] = "虚无形态"
    set ib_skillCustom[1062] = 1
endfunction

function IB_UnitFill0 takes nothing returns nothing
    set ib_unitList[0] = 'Ecen'
    set ib_unitName[0] = "半神人"
    set ib_unitArmor[0] = "divine"
    set ib_unitNameGbk[0] = "������"
    set ib_unitList[1] = 'Edem'
    set ib_unitName[1] = "恶魔猎手"
    set ib_unitArmor[1] = "hero"
    set ib_unitNameGbk[1] = "��ħ����"
    set ib_unitList[2] = 'Edmm'
    set ib_unitName[2] = "恶魔猎手"
    set ib_unitArmor[2] = "hero"
    set ib_unitNameGbk[2] = "��ħ����"
    set ib_unitList[3] = 'Eevi'
    set ib_unitName[3] = "恶魔猎手"
    set ib_unitArmor[3] = "hero"
    set ib_unitNameGbk[3] = "��ħ����"
    set ib_unitList[4] = 'Eevm'
    set ib_unitName[4] = "恶魔猎手"
    set ib_unitArmor[4] = "hero"
    set ib_unitNameGbk[4] = "��ħ����"
    set ib_unitList[5] = 'Efur'
    set ib_unitName[5] = "丛林守护者"
    set ib_unitArmor[5] = "hero"
    set ib_unitNameGbk[5] = "�����ػ���"
    set ib_unitList[6] = 'Eidm'
    set ib_unitName[6] = "恶魔猎手"
    set ib_unitArmor[6] = "hero"
    set ib_unitNameGbk[6] = "��ħ����"
    set ib_unitList[7] = 'Eill'
    set ib_unitName[7] = "恶魔猎手"
    set ib_unitArmor[7] = "hero"
    set ib_unitNameGbk[7] = "��ħ����"
    set ib_unitList[8] = 'Eilm'
    set ib_unitName[8] = "恶魔猎手"
    set ib_unitArmor[8] = "hero"
    set ib_unitNameGbk[8] = "��ħ����"
    set ib_unitList[9] = 'Ekee'
    set ib_unitName[9] = "丛林守护者"
    set ib_unitArmor[9] = "hero"
    set ib_unitNameGbk[9] = "�����ػ���"
    set ib_unitList[10] = 'Ekgg'
    set ib_unitName[10] = "丛林守护者"
    set ib_unitArmor[10] = "hero"
    set ib_unitNameGbk[10] = "�����ػ���"
    set ib_unitList[11] = 'Emfr'
    set ib_unitName[11] = "丛林守护者"
    set ib_unitArmor[11] = "hero"
    set ib_unitNameGbk[11] = "�����ػ���"
    set ib_unitList[12] = 'Emns'
    set ib_unitName[12] = "丛林守护者"
    set ib_unitArmor[12] = "hero"
    set ib_unitNameGbk[12] = "�����ػ���"
    set ib_unitList[13] = 'Emoo'
    set ib_unitName[13] = "月之女祭司"
    set ib_unitArmor[13] = "hero"
    set ib_unitNameGbk[13] = "��֮Ů��˾"
    set ib_unitList[14] = 'Etyr'
    set ib_unitName[14] = "月之女祭司"
    set ib_unitArmor[14] = "hero"
    set ib_unitNameGbk[14] = "��֮Ů��˾"
    set ib_unitList[15] = 'Ewar'
    set ib_unitName[15] = "守望者"
    set ib_unitArmor[15] = "hero"
    set ib_unitNameGbk[15] = "������"
    set ib_unitList[16] = 'Ewrd'
    set ib_unitName[16] = "守望者"
    set ib_unitArmor[16] = "hero"
    set ib_unitNameGbk[16] = "������"
    set ib_unitList[17] = 'Hamg'
    set ib_unitName[17] = "大魔法师"
    set ib_unitArmor[17] = "hero"
    set ib_unitNameGbk[17] = "��ħ��ʦ"
    set ib_unitList[18] = 'Hant'
    set ib_unitName[18] = "大魔法师"
    set ib_unitArmor[18] = "hero"
    set ib_unitNameGbk[18] = "��ħ��ʦ"
    set ib_unitList[19] = 'Hapm'
    set ib_unitName[19] = "圣骑士"
    set ib_unitArmor[19] = "hero"
    set ib_unitNameGbk[19] = "ʥ��ʿ"
    set ib_unitList[20] = 'Harf'
    set ib_unitName[20] = "圣骑士"
    set ib_unitArmor[20] = "hero"
    set ib_unitNameGbk[20] = "ʥ��ʿ"
    set ib_unitList[21] = 'Hart'
    set ib_unitName[21] = "圣骑士"
    set ib_unitArmor[21] = "hero"
    set ib_unitNameGbk[21] = "ʥ��ʿ"
    set ib_unitList[22] = 'Hblm'
    set ib_unitName[22] = ""
    set ib_unitArmor[22] = "hero"
    set ib_unitNameGbk[22] = ""
    set ib_unitList[23] = 'Hdgo'
    set ib_unitName[23] = "圣骑士"
    set ib_unitArmor[23] = "hero"
    set ib_unitNameGbk[23] = "ʥ��ʿ"
    set ib_unitList[24] = 'Hgam'
    set ib_unitName[24] = "幽灵大魔法师"
    set ib_unitArmor[24] = "hero"
    set ib_unitNameGbk[24] = "�����ħ��ʦ"
    set ib_unitList[25] = 'Hhkl'
    set ib_unitName[25] = "圣骑士"
    set ib_unitArmor[25] = "hero"
    set ib_unitNameGbk[25] = "ʥ��ʿ"
    set ib_unitList[26] = 'Hjai'
    set ib_unitName[26] = "大魔法师"
    set ib_unitArmor[26] = "hero"
    set ib_unitNameGbk[26] = "��ħ��ʦ"
    set ib_unitList[27] = 'Hkal'
    set ib_unitName[27] = "血魔法师"
    set ib_unitArmor[27] = "hero"
    set ib_unitNameGbk[27] = "Ѫħ��ʦ"
    set ib_unitList[28] = 'Hlgr'
    set ib_unitName[28] = "黑暗骑士"
    set ib_unitArmor[28] = "hero"
    set ib_unitNameGbk[28] = "�ڰ���ʿ"
    set ib_unitList[29] = 'Hmbr'
    set ib_unitName[29] = "山丘之王"
    set ib_unitArmor[29] = "hero"
    set ib_unitNameGbk[29] = "ɽ��֮��"
    set ib_unitList[30] = 'Hmgd'
    set ib_unitName[30] = "圣骑士"
    set ib_unitArmor[30] = "hero"
    set ib_unitNameGbk[30] = "ʥ��ʿ"
    set ib_unitList[31] = 'Hmkg'
    set ib_unitName[31] = "山丘之王"
    set ib_unitArmor[31] = "hero"
    set ib_unitNameGbk[31] = "ɽ��֮��"
    set ib_unitList[32] = 'Hpal'
    set ib_unitName[32] = "圣骑士"
    set ib_unitArmor[32] = "hero"
    set ib_unitNameGbk[32] = "ʥ��ʿ"
    set ib_unitList[33] = 'Hpb1'
    set ib_unitName[33] = "圣骑士"
    set ib_unitArmor[33] = "hero"
    set ib_unitNameGbk[33] = "ʥ��ʿ"
    set ib_unitList[34] = 'Hpb2'
    set ib_unitName[34] = "圣骑士"
    set ib_unitArmor[34] = "hero"
    set ib_unitNameGbk[34] = "ʥ��ʿ"
    set ib_unitList[35] = 'Huth'
    set ib_unitName[35] = "圣骑士"
    set ib_unitArmor[35] = "hero"
    set ib_unitNameGbk[35] = "ʥ��ʿ"
    set ib_unitList[36] = 'Hvsh'
    set ib_unitName[36] = "娜迦女海巫"
    set ib_unitArmor[36] = "hero"
    set ib_unitNameGbk[36] = "����Ů����"
    set ib_unitList[37] = 'Hvwd'
    set ib_unitName[37] = "游侠"
    set ib_unitArmor[37] = "hero"
    set ib_unitNameGbk[37] = "����"
    set ib_unitList[38] = 'Naka'
    set ib_unitName[38] = "贤者"
    set ib_unitArmor[38] = "hero"
    set ib_unitNameGbk[38] = "����"
    set ib_unitList[39] = 'Nal2'
    set ib_unitName[39] = "炼金术士"
    set ib_unitArmor[39] = "hero"
    set ib_unitNameGbk[39] = "������ʿ"
    set ib_unitList[40] = 'Nal3'
    set ib_unitName[40] = "炼金术士"
    set ib_unitArmor[40] = "hero"
    set ib_unitNameGbk[40] = "������ʿ"
    set ib_unitList[41] = 'Nalc'
    set ib_unitName[41] = "炼金术士"
    set ib_unitArmor[41] = "hero"
    set ib_unitNameGbk[41] = "������ʿ"
    set ib_unitList[42] = 'Nalm'
    set ib_unitName[42] = "炼金术士"
    set ib_unitArmor[42] = "hero"
    set ib_unitNameGbk[42] = "������ʿ"
    set ib_unitList[43] = 'Nbbc'
    set ib_unitName[43] = "剑圣"
    set ib_unitArmor[43] = "hero"
    set ib_unitNameGbk[43] = "��ʥ"
    set ib_unitList[44] = 'Nbrn'
    set ib_unitName[44] = "黑暗游侠"
    set ib_unitArmor[44] = "hero"
    set ib_unitNameGbk[44] = "�ڰ�����"
    set ib_unitList[45] = 'Nbst'
    set ib_unitName[45] = "驯兽师"
    set ib_unitArmor[45] = "hero"
    set ib_unitNameGbk[45] = "ѱ��ʦ"
    set ib_unitList[46] = 'Nfir'
    set ib_unitName[46] = "火焰巨魔"
    set ib_unitArmor[46] = "hero"
    set ib_unitNameGbk[46] = "�����ħ"
    set ib_unitList[47] = 'Nkjx'
    set ib_unitName[47] = "巫师"
    set ib_unitArmor[47] = "hero"
    set ib_unitNameGbk[47] = "��ʦ"
    set ib_unitList[48] = 'Nklj'
    set ib_unitName[48] = "巫师"
    set ib_unitArmor[48] = "hero"
    set ib_unitNameGbk[48] = "��ʦ"
    set ib_unitList[49] = 'Nmag'
    set ib_unitName[49] = "深渊魔王"
    set ib_unitArmor[49] = "hero"
    set ib_unitNameGbk[49] = "��Ԩħ��"
    set ib_unitList[50] = 'Nman'
    set ib_unitName[50] = "深渊魔王"
    set ib_unitArmor[50] = "hero"
    set ib_unitNameGbk[50] = "��Ԩħ��"
    set ib_unitList[51] = 'Nngs'
    set ib_unitName[51] = "娜迦女海巫"
    set ib_unitArmor[51] = "hero"
    set ib_unitNameGbk[51] = "����Ů����"
    set ib_unitList[52] = 'Npbm'
    set ib_unitName[52] = "熊猫酒仙"
    set ib_unitArmor[52] = "hero"
    set ib_unitNameGbk[52] = "��è����"
    set ib_unitList[53] = 'Npld'
    set ib_unitName[53] = "深渊魔王"
    set ib_unitArmor[53] = "hero"
    set ib_unitNameGbk[53] = "��Ԩħ��"
    set ib_unitList[54] = 'Nplh'
    set ib_unitName[54] = "深渊魔王"
    set ib_unitArmor[54] = "hero"
    set ib_unitNameGbk[54] = "��Ԩħ��"
    set ib_unitList[55] = 'Nrob'
    set ib_unitName[55] = "修补匠"
    set ib_unitArmor[55] = "hero"
    set ib_unitNameGbk[55] = "�޲���"
    set ib_unitList[56] = 'Nsjs'
    set ib_unitName[56] = "熊猫酒仙"
    set ib_unitArmor[56] = "hero"
    set ib_unitNameGbk[56] = "��è����"
    set ib_unitList[57] = 'Ntin'
    set ib_unitName[57] = "修补匠"
    set ib_unitArmor[57] = "hero"
    set ib_unitNameGbk[57] = "�޲���"
    set ib_unitList[58] = 'Obla'
    set ib_unitName[58] = "剑圣"
    set ib_unitArmor[58] = "hero"
    set ib_unitNameGbk[58] = "��ʥ"
    set ib_unitList[59] = 'Ocb2'
    set ib_unitName[59] = "牛头人酋长"
    set ib_unitArmor[59] = "hero"
    set ib_unitNameGbk[59] = "ţͷ������"
    set ib_unitList[60] = 'Ocbh'
    set ib_unitName[60] = "牛头人酋长"
    set ib_unitArmor[60] = "hero"
    set ib_unitNameGbk[60] = "ţͷ������"
    set ib_unitList[61] = 'Odrt'
    set ib_unitName[61] = "先知"
    set ib_unitArmor[61] = "hero"
    set ib_unitNameGbk[61] = "��֪"
    set ib_unitList[62] = 'Ofar'
    set ib_unitName[62] = "先知"
    set ib_unitArmor[62] = "hero"
    set ib_unitNameGbk[62] = "��֪"
    set ib_unitList[63] = 'Ogld'
    set ib_unitName[63] = "巫师"
    set ib_unitArmor[63] = "hero"
    set ib_unitNameGbk[63] = "��ʦ"
    set ib_unitList[64] = 'Ogrh'
    set ib_unitName[64] = "剑圣"
    set ib_unitArmor[64] = "hero"
    set ib_unitNameGbk[64] = "��ʥ"
    set ib_unitList[65] = 'Opgh'
    set ib_unitName[65] = "剑圣"
    set ib_unitArmor[65] = "hero"
    set ib_unitNameGbk[65] = "��ʥ"
    set ib_unitList[66] = 'Orex'
    set ib_unitName[66] = "驯兽师"
    set ib_unitArmor[66] = "hero"
    set ib_unitNameGbk[66] = "ѱ��ʦ"
    set ib_unitList[67] = 'Orkn'
    set ib_unitName[67] = "暗影猎手"
    set ib_unitArmor[67] = "hero"
    set ib_unitNameGbk[67] = "��Ӱ����"
    set ib_unitList[68] = 'Osam'
    set ib_unitName[68] = "剑圣"
    set ib_unitArmor[68] = "hero"
    set ib_unitNameGbk[68] = "��ʥ"
    set ib_unitList[69] = 'Oshd'
    set ib_unitName[69] = "暗影猎手"
    set ib_unitArmor[69] = "hero"
    set ib_unitNameGbk[69] = "��Ӱ����"
    set ib_unitList[70] = 'Otcc'
    set ib_unitName[70] = "牛头人酋长"
    set ib_unitArmor[70] = "hero"
    set ib_unitNameGbk[70] = "ţͷ������"
    set ib_unitList[71] = 'Otch'
    set ib_unitName[71] = "牛头人酋长"
    set ib_unitArmor[71] = "hero"
    set ib_unitNameGbk[71] = "ţͷ������"
    set ib_unitList[72] = 'Othr'
    set ib_unitName[72] = "先知"
    set ib_unitArmor[72] = "hero"
    set ib_unitNameGbk[72] = "��֪"
    set ib_unitList[73] = 'Uanb'
    set ib_unitName[73] = "地穴领主"
    set ib_unitArmor[73] = "hero"
    set ib_unitNameGbk[73] = "��Ѩ����"
    set ib_unitList[74] = 'Ubal'
    set ib_unitName[74] = "恐惧魔王"
    set ib_unitArmor[74] = "hero"
    set ib_unitNameGbk[74] = "�־�ħ��"
    set ib_unitList[75] = 'Uclc'
    set ib_unitName[75] = "巫妖"
    set ib_unitArmor[75] = "hero"
    set ib_unitNameGbk[75] = "����"
    set ib_unitList[76] = 'Ucrl'
    set ib_unitName[76] = ""
    set ib_unitArmor[76] = "hero"
    set ib_unitNameGbk[76] = ""
    set ib_unitList[77] = 'Udea'
    set ib_unitName[77] = "死亡骑士"
    set ib_unitArmor[77] = "hero"
    set ib_unitNameGbk[77] = "������ʿ"
    set ib_unitList[78] = 'Udre'
    set ib_unitName[78] = "恐惧魔王"
    set ib_unitArmor[78] = "hero"
    set ib_unitNameGbk[78] = "�־�ħ��"
    set ib_unitList[79] = 'Udth'
    set ib_unitName[79] = "恐惧魔王"
    set ib_unitArmor[79] = "hero"
    set ib_unitNameGbk[79] = "�־�ħ��"
endfunction
function IB_UnitFill1 takes nothing returns nothing
    set ib_unitList[80] = 'Uear'
    set ib_unitName[80] = "死亡骑士"
    set ib_unitArmor[80] = "hero"
    set ib_unitNameGbk[80] = "������ʿ"
    set ib_unitList[81] = 'Uktl'
    set ib_unitName[81] = "巫妖"
    set ib_unitArmor[81] = "hero"
    set ib_unitNameGbk[81] = "����"
    set ib_unitList[82] = 'Ulic'
    set ib_unitName[82] = "巫妖"
    set ib_unitArmor[82] = "hero"
    set ib_unitNameGbk[82] = "����"
    set ib_unitList[83] = 'Umal'
    set ib_unitName[83] = "恐惧魔王"
    set ib_unitArmor[83] = "hero"
    set ib_unitNameGbk[83] = "�־�ħ��"
    set ib_unitList[84] = 'Usyl'
    set ib_unitName[84] = "黑暗游侠"
    set ib_unitArmor[84] = "hero"
    set ib_unitNameGbk[84] = "�ڰ�����"
    set ib_unitList[85] = 'Utic'
    set ib_unitName[85] = "恐惧魔王"
    set ib_unitArmor[85] = "divine"
    set ib_unitNameGbk[85] = "�־�ħ��"
    set ib_unitList[86] = 'Uvar'
    set ib_unitName[86] = "恐惧魔王"
    set ib_unitArmor[86] = "hero"
    set ib_unitNameGbk[86] = "�־�ħ��"
    set ib_unitList[87] = 'Uvng'
    set ib_unitName[87] = "恐惧魔王"
    set ib_unitArmor[87] = "hero"
    set ib_unitNameGbk[87] = "�־�ħ��"
    set ib_unitList[88] = 'Uwar'
    set ib_unitName[88] = "巫师"
    set ib_unitArmor[88] = "divine"
    set ib_unitNameGbk[88] = "��ʦ"
    set ib_unitList[89] = 'eaoe'
    set ib_unitName[89] = "知识古树"
    set ib_unitArmor[89] = "fort"
    set ib_unitNameGbk[89] = "֪ʶ����"
    set ib_unitList[90] = 'eaom'
    set ib_unitName[90] = "战争古树"
    set ib_unitArmor[90] = "fort"
    set ib_unitNameGbk[90] = "ս������"
    set ib_unitList[91] = 'eaow'
    set ib_unitName[91] = "风之古树"
    set ib_unitArmor[91] = "fort"
    set ib_unitNameGbk[91] = "��֮����"
    set ib_unitList[92] = 'earc'
    set ib_unitName[92] = "弓箭手"
    set ib_unitArmor[92] = "medium"
    set ib_unitNameGbk[92] = "������"
    set ib_unitList[93] = 'eate'
    set ib_unitName[93] = "长者祭坛"
    set ib_unitArmor[93] = "fort"
    set ib_unitNameGbk[93] = "���߼�̳"
    set ib_unitList[94] = 'ebal'
    set ib_unitName[94] = "投刃车"
    set ib_unitArmor[94] = "large"
    set ib_unitNameGbk[94] = "Ͷ�г�"
    set ib_unitList[95] = 'ebsh'
    set ib_unitName[95] = "暗夜精灵族战舰"
    set ib_unitArmor[95] = "large"
    set ib_unitNameGbk[95] = "��ҹ������ս��"
    set ib_unitList[96] = 'echm'
    set ib_unitName[96] = "奇美拉"
    set ib_unitArmor[96] = "small"
    set ib_unitNameGbk[96] = "������"
    set ib_unitList[97] = 'edcm'
    set ib_unitName[97] = "利爪德鲁伊"
    set ib_unitArmor[97] = "large"
    set ib_unitNameGbk[97] = "��צ��³��"
    set ib_unitList[98] = 'eden'
    set ib_unitName[98] = "奇迹古树"
    set ib_unitArmor[98] = "fort"
    set ib_unitNameGbk[98] = "�漣����"
    set ib_unitList[99] = 'edes'
    set ib_unitName[99] = "暗夜精灵族护卫舰"
    set ib_unitArmor[99] = "small"
    set ib_unitNameGbk[99] = "��ҹ�����廤����"
    set ib_unitList[100] = 'edob'
    set ib_unitName[100] = "猎手大厅"
    set ib_unitArmor[100] = "fort"
    set ib_unitNameGbk[100] = "���ִ���"
    set ib_unitList[101] = 'edoc'
    set ib_unitName[101] = "利爪德鲁伊"
    set ib_unitArmor[101] = "large"
    set ib_unitNameGbk[101] = "��צ��³��"
    set ib_unitList[102] = 'edos'
    set ib_unitName[102] = "奇美拉栖木"
    set ib_unitArmor[102] = "fort"
    set ib_unitNameGbk[102] = "��������ľ"
    set ib_unitList[103] = 'edot'
    set ib_unitName[103] = "猛禽德鲁伊"
    set ib_unitArmor[103] = "none"
    set ib_unitNameGbk[103] = "���ݵ�³��"
    set ib_unitList[104] = 'edry'
    set ib_unitName[104] = "树妖"
    set ib_unitArmor[104] = "none"
    set ib_unitNameGbk[104] = "����"
    set ib_unitList[105] = 'edtm'
    set ib_unitName[105] = "猛禽德鲁伊"
    set ib_unitArmor[105] = "none"
    set ib_unitNameGbk[105] = "���ݵ�³��"
    set ib_unitList[106] = 'efdr'
    set ib_unitName[106] = "精灵龙"
    set ib_unitArmor[106] = "small"
    set ib_unitNameGbk[106] = "������"
    set ib_unitList[107] = 'efon'
    set ib_unitName[107] = "树人"
    set ib_unitArmor[107] = "large"
    set ib_unitNameGbk[107] = "����"
    set ib_unitList[108] = 'egol'
    set ib_unitName[108] = "被缠绕的金矿"
    set ib_unitArmor[108] = "fort"
    set ib_unitNameGbk[108] = "�����ƵĽ��"
    set ib_unitList[109] = 'ehip'
    set ib_unitName[109] = "角鹰兽"
    set ib_unitArmor[109] = "none"
    set ib_unitNameGbk[109] = "��ӥ��"
    set ib_unitList[110] = 'ehpr'
    set ib_unitName[110] = "角鹰兽骑士"
    set ib_unitArmor[110] = "small"
    set ib_unitNameGbk[110] = "��ӥ����ʿ"
    set ib_unitList[111] = 'eilw'
    set ib_unitName[111] = "囚车"
    set ib_unitArmor[111] = "large"
    set ib_unitNameGbk[111] = "����"
    set ib_unitList[112] = 'emow'
    set ib_unitName[112] = "月亮井"
    set ib_unitArmor[112] = "fort"
    set ib_unitNameGbk[112] = "������"
    set ib_unitList[113] = 'emtg'
    set ib_unitName[113] = "山岭巨人"
    set ib_unitArmor[113] = "medium"
    set ib_unitNameGbk[113] = "ɽ�����"
    set ib_unitList[114] = 'enec'
    set ib_unitName[114] = "暗夜精灵信使"
    set ib_unitArmor[114] = "medium"
    set ib_unitNameGbk[114] = "��ҹ������ʹ"
    set ib_unitList[115] = 'ensh'
    set ib_unitName[115] = "娜萨"
    set ib_unitArmor[115] = "large"
    set ib_unitNameGbk[115] = "����"
    set ib_unitList[116] = 'esen'
    set ib_unitName[116] = "女猎手"
    set ib_unitArmor[116] = "none"
    set ib_unitNameGbk[116] = "Ů����"
    set ib_unitList[117] = 'eshd'
    set ib_unitName[117] = "塞恩德里斯"
    set ib_unitArmor[117] = "medium"
    set ib_unitNameGbk[117] = "��������˹"
    set ib_unitList[118] = 'eshy'
    set ib_unitName[118] = "暗夜精灵族船坞"
    set ib_unitArmor[118] = "fort"
    set ib_unitNameGbk[118] = "��ҹ�����崬��"
    set ib_unitList[119] = 'espv'
    set ib_unitName[119] = "复仇天神"
    set ib_unitArmor[119] = "large"
    set ib_unitNameGbk[119] = "��������"
    set ib_unitList[120] = 'etoa'
    set ib_unitName[120] = "远古之树"
    set ib_unitArmor[120] = "fort"
    set ib_unitNameGbk[120] = "Զ��֮��"
    set ib_unitList[121] = 'etoe'
    set ib_unitName[121] = "永恒之树"
    set ib_unitArmor[121] = "fort"
    set ib_unitNameGbk[121] = "����֮��"
    set ib_unitList[122] = 'etol'
    set ib_unitName[122] = "生命之树"
    set ib_unitArmor[122] = "fort"
    set ib_unitNameGbk[122] = "����֮��"
    set ib_unitList[123] = 'etrp'
    set ib_unitName[123] = "远古守护者"
    set ib_unitArmor[123] = "fort"
    set ib_unitNameGbk[123] = "Զ���ػ���"
    set ib_unitList[124] = 'etrs'
    set ib_unitName[124] = "暗夜精灵族运输船"
    set ib_unitArmor[124] = "large"
    set ib_unitNameGbk[124] = "��ҹ���������䴬"
    set ib_unitList[125] = 'even'
    set ib_unitName[125] = "复仇之魂"
    set ib_unitArmor[125] = "large"
    set ib_unitNameGbk[125] = "����֮��"
    set ib_unitList[126] = 'ewsp'
    set ib_unitName[126] = "小精灵"
    set ib_unitArmor[126] = "medium"
    set ib_unitNameGbk[126] = "С����"
    set ib_unitList[127] = 'halt'
    set ib_unitName[127] = "国王祭坛"
    set ib_unitArmor[127] = "fort"
    set ib_unitNameGbk[127] = "������̳"
    set ib_unitList[128] = 'harm'
    set ib_unitName[128] = "车间"
    set ib_unitArmor[128] = "fort"
    set ib_unitNameGbk[128] = "����"
    set ib_unitList[129] = 'haro'
    set ib_unitName[129] = "神秘了望台"
    set ib_unitArmor[129] = "fort"
    set ib_unitNameGbk[129] = "��������̨"
    set ib_unitList[130] = 'hars'
    set ib_unitName[130] = "神秘圣地"
    set ib_unitArmor[130] = "fort"
    set ib_unitNameGbk[130] = "����ʥ��"
    set ib_unitList[131] = 'hatw'
    set ib_unitName[131] = "神秘之塔"
    set ib_unitArmor[131] = "large"
    set ib_unitNameGbk[131] = "����֮��"
    set ib_unitList[132] = 'hbar'
    set ib_unitName[132] = "兵营"
    set ib_unitArmor[132] = "fort"
    set ib_unitNameGbk[132] = "��Ӫ"
    set ib_unitList[133] = 'hbew'
    set ib_unitName[133] = "车"
    set ib_unitArmor[133] = "large"
    set ib_unitNameGbk[133] = "��"
    set ib_unitList[134] = 'hbla'
    set ib_unitName[134] = "铁匠铺"
    set ib_unitArmor[134] = "fort"
    set ib_unitNameGbk[134] = "������"
    set ib_unitList[135] = 'hbot'
    set ib_unitName[135] = "人族运输船"
    set ib_unitArmor[135] = "large"
    set ib_unitNameGbk[135] = "�������䴬"
    set ib_unitList[136] = 'hbsh'
    set ib_unitName[136] = "人族战舰"
    set ib_unitArmor[136] = "large"
    set ib_unitNameGbk[136] = "����ս��"
    set ib_unitList[137] = 'hcas'
    set ib_unitName[137] = "城堡"
    set ib_unitArmor[137] = "fort"
    set ib_unitNameGbk[137] = "�Ǳ�"
    set ib_unitList[138] = 'hcth'
    set ib_unitName[138] = "船长"
    set ib_unitArmor[138] = "large"
    set ib_unitNameGbk[138] = "����"
    set ib_unitList[139] = 'hctw'
    set ib_unitName[139] = "炮塔"
    set ib_unitArmor[139] = "fort"
    set ib_unitNameGbk[139] = "����"
    set ib_unitList[140] = 'hdes'
    set ib_unitName[140] = "人族护卫舰"
    set ib_unitArmor[140] = "small"
    set ib_unitNameGbk[140] = "���廤����"
    set ib_unitList[141] = 'hdhw'
    set ib_unitName[141] = "龙鹰骑士"
    set ib_unitArmor[141] = "small"
    set ib_unitNameGbk[141] = "��ӥ��ʿ"
    set ib_unitList[142] = 'hfoo'
    set ib_unitName[142] = "步兵"
    set ib_unitArmor[142] = "large"
    set ib_unitNameGbk[142] = "����"
    set ib_unitList[143] = 'hgra'
    set ib_unitName[143] = "狮鹫笼"
    set ib_unitArmor[143] = "fort"
    set ib_unitNameGbk[143] = "ʨ����"
    set ib_unitList[144] = 'hgry'
    set ib_unitName[144] = "狮鹫骑士"
    set ib_unitArmor[144] = "small"
    set ib_unitNameGbk[144] = "ʨ����ʿ"
    set ib_unitList[145] = 'hgtw'
    set ib_unitName[145] = "防御塔"
    set ib_unitArmor[145] = "large"
    set ib_unitNameGbk[145] = "������"
    set ib_unitList[146] = 'hgyr'
    set ib_unitName[146] = "飞行机器"
    set ib_unitArmor[146] = "large"
    set ib_unitNameGbk[146] = "���л���"
    set ib_unitList[147] = 'hhdl'
    set ib_unitName[147] = "无人之马"
    set ib_unitArmor[147] = "large"
    set ib_unitNameGbk[147] = "����֮��"
    set ib_unitList[148] = 'hhes'
    set ib_unitName[148] = "剑士"
    set ib_unitArmor[148] = "large"
    set ib_unitNameGbk[148] = "��ʿ"
    set ib_unitList[149] = 'hhou'
    set ib_unitName[149] = "农场"
    set ib_unitArmor[149] = "fort"
    set ib_unitNameGbk[149] = "ũ��"
    set ib_unitList[150] = 'hkee'
    set ib_unitName[150] = "主城"
    set ib_unitArmor[150] = "fort"
    set ib_unitNameGbk[150] = "����"
    set ib_unitList[151] = 'hkni'
    set ib_unitName[151] = "骑士"
    set ib_unitArmor[151] = "large"
    set ib_unitNameGbk[151] = "��ʿ"
    set ib_unitList[152] = 'hlum'
    set ib_unitName[152] = "伐木场"
    set ib_unitArmor[152] = "fort"
    set ib_unitNameGbk[152] = "��ľ��"
    set ib_unitList[153] = 'hmil'
    set ib_unitName[153] = "民兵"
    set ib_unitArmor[153] = "large"
    set ib_unitNameGbk[153] = "���"
    set ib_unitList[154] = 'hmpr'
    set ib_unitName[154] = "牧师"
    set ib_unitArmor[154] = "none"
    set ib_unitNameGbk[154] = "��ʦ"
    set ib_unitList[155] = 'hmtm'
    set ib_unitName[155] = "迫击炮小队"
    set ib_unitArmor[155] = "large"
    set ib_unitNameGbk[155] = "�Ȼ���С��"
    set ib_unitList[156] = 'hmtt'
    set ib_unitName[156] = "蒸汽机车"
    set ib_unitArmor[156] = "fort"
    set ib_unitNameGbk[156] = "��������"
    set ib_unitList[157] = 'hpea'
    set ib_unitName[157] = "农民"
    set ib_unitArmor[157] = "medium"
    set ib_unitNameGbk[157] = "ũ��"
    set ib_unitList[158] = 'hphx'
    set ib_unitName[158] = "火凤凰"
    set ib_unitArmor[158] = "small"
    set ib_unitNameGbk[158] = "����"
    set ib_unitList[159] = 'hprt'
    set ib_unitName[159] = "传送门"
    set ib_unitArmor[159] = "fort"
    set ib_unitNameGbk[159] = "������"
endfunction
function IB_UnitFill2 takes nothing returns nothing
    set ib_unitList[160] = 'hpxe'
    set ib_unitName[160] = "凤凰蛋"
    set ib_unitArmor[160] = "large"
    set ib_unitNameGbk[160] = "��˵�"
    set ib_unitList[161] = 'hrdh'
    set ib_unitName[161] = "背负背包的马"
    set ib_unitArmor[161] = "large"
    set ib_unitNameGbk[161] = "������������"
    set ib_unitList[162] = 'hrif'
    set ib_unitName[162] = "矮人火枪手"
    set ib_unitArmor[162] = "medium"
    set ib_unitNameGbk[162] = "���˻�ǹ��"
    set ib_unitList[163] = 'hrtt'
    set ib_unitName[163] = "蒸汽机车"
    set ib_unitArmor[163] = "fort"
    set ib_unitNameGbk[163] = "��������"
    set ib_unitList[164] = 'hshy'
    set ib_unitName[164] = "人族船坞"
    set ib_unitArmor[164] = "fort"
    set ib_unitNameGbk[164] = "���崬��"
    set ib_unitList[165] = 'hsor'
    set ib_unitName[165] = "女巫"
    set ib_unitArmor[165] = "none"
    set ib_unitNameGbk[165] = "Ů��"
    set ib_unitList[166] = 'hspt'
    set ib_unitName[166] = "魔法破坏者"
    set ib_unitArmor[166] = "medium"
    set ib_unitNameGbk[166] = "ħ���ƻ���"
    set ib_unitList[167] = 'htow'
    set ib_unitName[167] = "城镇大厅"
    set ib_unitArmor[167] = "fort"
    set ib_unitNameGbk[167] = "�������"
    set ib_unitList[168] = 'hvlt'
    set ib_unitName[168] = "神秘藏宝室"
    set ib_unitArmor[168] = "fort"
    set ib_unitNameGbk[168] = "���زر���"
    set ib_unitList[169] = 'hwat'
    set ib_unitName[169] = "水元素"
    set ib_unitArmor[169] = "large"
    set ib_unitNameGbk[169] = "ˮԪ��"
    set ib_unitList[170] = 'hwt2'
    set ib_unitName[170] = "水元素"
    set ib_unitArmor[170] = "large"
    set ib_unitNameGbk[170] = "ˮԪ��"
    set ib_unitList[171] = 'hwt3'
    set ib_unitName[171] = "水元素"
    set ib_unitArmor[171] = "large"
    set ib_unitNameGbk[171] = "ˮԪ��"
    set ib_unitList[172] = 'hwtw'
    set ib_unitName[172] = "哨塔"
    set ib_unitArmor[172] = "small"
    set ib_unitNameGbk[172] = "����"
    set ib_unitList[173] = 'nadk'
    set ib_unitName[173] = "蓝蜉蝣"
    set ib_unitArmor[173] = "large"
    set ib_unitNameGbk[173] = "������"
    set ib_unitList[174] = 'nadr'
    set ib_unitName[174] = "蓝龙"
    set ib_unitArmor[174] = "large"
    set ib_unitNameGbk[174] = "����"
    set ib_unitList[175] = 'nadw'
    set ib_unitName[175] = "蓝幼龙"
    set ib_unitArmor[175] = "large"
    set ib_unitNameGbk[175] = "������"
    set ib_unitList[176] = 'nahy'
    set ib_unitName[176] = "远古九头怪蛇"
    set ib_unitArmor[176] = "large"
    set ib_unitNameGbk[176] = "Զ�ž�ͷ����"
    set ib_unitList[177] = 'nalb'
    set ib_unitName[177] = "信天翁"
    set ib_unitArmor[177] = "medium"
    set ib_unitNameGbk[177] = "������"
    set ib_unitList[178] = 'nanb'
    set ib_unitName[178] = "阿卡那瑟德刺人"
    set ib_unitArmor[178] = "medium"
    set ib_unitNameGbk[178] = "������ɪ�´���"
    set ib_unitList[179] = 'nanc'
    set ib_unitName[179] = "水晶阿卡那瑟德"
    set ib_unitArmor[179] = "large"
    set ib_unitNameGbk[179] = "ˮ��������ɪ��"
    set ib_unitList[180] = 'nane'
    set ib_unitName[180] = "阿卡那瑟德掘地者"
    set ib_unitArmor[180] = "medium"
    set ib_unitNameGbk[180] = "������ɪ�¾����"
    set ib_unitList[181] = 'nanm'
    set ib_unitName[181] = "阿卡那瑟德刺人"
    set ib_unitArmor[181] = "medium"
    set ib_unitNameGbk[181] = "������ɪ�´���"
    set ib_unitList[182] = 'nano'
    set ib_unitName[182] = "阿卡那瑟德领主"
    set ib_unitArmor[182] = "large"
    set ib_unitNameGbk[182] = "������ɪ������"
    set ib_unitList[183] = 'nanw'
    set ib_unitName[183] = "阿卡那瑟德战士"
    set ib_unitArmor[183] = "large"
    set ib_unitNameGbk[183] = "������ɪ��սʿ"
    set ib_unitList[184] = 'narg'
    set ib_unitName[184] = "傀儡战士"
    set ib_unitArmor[184] = "medium"
    set ib_unitNameGbk[184] = "����սʿ"
    set ib_unitList[185] = 'nass'
    set ib_unitName[185] = "刺客"
    set ib_unitArmor[185] = "medium"
    set ib_unitNameGbk[185] = "�̿�"
    set ib_unitList[186] = 'nba2'
    set ib_unitName[186] = "毁灭守卫"
    set ib_unitArmor[186] = "large"
    set ib_unitNameGbk[186] = "��������"
    set ib_unitList[187] = 'nbal'
    set ib_unitName[187] = "毁灭守卫"
    set ib_unitArmor[187] = "large"
    set ib_unitNameGbk[187] = "��������"
    set ib_unitList[188] = 'nban'
    set ib_unitName[188] = "强盗"
    set ib_unitArmor[188] = "large"
    set ib_unitNameGbk[188] = "ǿ��"
    set ib_unitList[189] = 'nbda'
    set ib_unitName[189] = "龙卵学徒"
    set ib_unitArmor[189] = "medium"
    set ib_unitNameGbk[189] = "����ѧͽ"
    set ib_unitList[190] = 'nbdk'
    set ib_unitName[190] = "黑蜉蝣"
    set ib_unitArmor[190] = "large"
    set ib_unitNameGbk[190] = "������"
    set ib_unitList[191] = 'nbdm'
    set ib_unitName[191] = "龙卵盗贼"
    set ib_unitArmor[191] = "large"
    set ib_unitNameGbk[191] = "���ѵ���"
    set ib_unitList[192] = 'nbdo'
    set ib_unitName[192] = "龙卵领主"
    set ib_unitArmor[192] = "large"
    set ib_unitNameGbk[192] = "��������"
    set ib_unitList[193] = 'nbdr'
    set ib_unitName[193] = "黑幼龙"
    set ib_unitArmor[193] = "large"
    set ib_unitNameGbk[193] = "������"
    set ib_unitList[194] = 'nbds'
    set ib_unitName[194] = "龙之男巫"
    set ib_unitArmor[194] = "medium"
    set ib_unitNameGbk[194] = "��֮����"
    set ib_unitList[195] = 'nbdw'
    set ib_unitName[195] = "龙卵战士"
    set ib_unitArmor[195] = "large"
    set ib_unitNameGbk[195] = "����սʿ"
    set ib_unitList[196] = 'nbee'
    set ib_unitName[196] = "血精灵工程师"
    set ib_unitArmor[196] = "large"
    set ib_unitNameGbk[196] = "Ѫ���鹤��ʦ"
    set ib_unitList[197] = 'nbel'
    set ib_unitName[197] = "血精灵中尉"
    set ib_unitArmor[197] = "large"
    set ib_unitNameGbk[197] = "Ѫ������ξ"
    set ib_unitList[198] = 'nbfl'
    set ib_unitName[198] = "血浴之泉"
    set ib_unitArmor[198] = "fort"
    set ib_unitNameGbk[198] = "Ѫԡ֮Ȫ"
    set ib_unitList[199] = 'nbld'
    set ib_unitName[199] = "强盗领主"
    set ib_unitArmor[199] = "large"
    set ib_unitNameGbk[199] = "ǿ������"
    set ib_unitList[200] = 'nbnb'
    set ib_unitName[200] = "钻地的阿卡那瑟德刺人"
    set ib_unitArmor[200] = "large"
    set ib_unitNameGbk[200] = "��صİ�����ɪ�´���"
    set ib_unitList[201] = 'nbot'
    set ib_unitName[201] = "运输船"
    set ib_unitArmor[201] = "large"
    set ib_unitNameGbk[201] = "���䴬"
    set ib_unitList[202] = 'nbrg'
    set ib_unitName[202] = "土匪"
    set ib_unitArmor[202] = "large"
    set ib_unitNameGbk[202] = "����"
    set ib_unitList[203] = 'nbse'
    set ib_unitName[203] = "复活石"
    set ib_unitArmor[203] = "fort"
    set ib_unitNameGbk[203] = "����ʯ"
    set ib_unitList[204] = 'nbsm'
    set ib_unitName[204] = "召唤底座之书"
    set ib_unitArmor[204] = "fort"
    set ib_unitNameGbk[204] = "�ٻ�����֮��"
    set ib_unitList[205] = 'nbsp'
    set ib_unitName[205] = "船只"
    set ib_unitArmor[205] = "fort"
    set ib_unitNameGbk[205] = "��ֻ"
    set ib_unitList[206] = 'nbsw'
    set ib_unitName[206] = "复活石"
    set ib_unitArmor[206] = "fort"
    set ib_unitNameGbk[206] = "����ʯ"
    set ib_unitList[207] = 'nbt1'
    set ib_unitName[207] = "巨石之塔"
    set ib_unitArmor[207] = "fort"
    set ib_unitNameGbk[207] = "��ʯ֮��"
    set ib_unitList[208] = 'nbt2'
    set ib_unitName[208] = "高级巨石之塔"
    set ib_unitArmor[208] = "fort"
    set ib_unitNameGbk[208] = "�߼���ʯ֮��"
    set ib_unitList[209] = 'nbwd'
    set ib_unitName[209] = "兽穴"
    set ib_unitArmor[209] = "fort"
    set ib_unitNameGbk[209] = "��Ѩ"
    set ib_unitList[210] = 'nbwm'
    set ib_unitName[210] = "黑龙"
    set ib_unitArmor[210] = "large"
    set ib_unitNameGbk[210] = "����"
    set ib_unitList[211] = 'nbzd'
    set ib_unitName[211] = "青龙"
    set ib_unitArmor[211] = "large"
    set ib_unitNameGbk[211] = "����"
    set ib_unitList[212] = 'nbzk'
    set ib_unitName[212] = "青蜉蝣"
    set ib_unitArmor[212] = "large"
    set ib_unitNameGbk[212] = "������"
    set ib_unitList[213] = 'nbzw'
    set ib_unitName[213] = "青幼龙"
    set ib_unitArmor[213] = "large"
    set ib_unitNameGbk[213] = "������"
    set ib_unitList[214] = 'ncap'
    set ib_unitName[214] = "远古守护者"
    set ib_unitArmor[214] = "fort"
    set ib_unitNameGbk[214] = "Զ���ػ���"
    set ib_unitList[215] = 'ncat'
    set ib_unitName[215] = "达拉内尔粉碎者"
    set ib_unitArmor[215] = "large"
    set ib_unitNameGbk[215] = "�����ڶ�������"
    set ib_unitList[216] = 'ncaw'
    set ib_unitName[216] = "战争古树"
    set ib_unitArmor[216] = "fort"
    set ib_unitNameGbk[216] = "ս������"
    set ib_unitList[217] = 'ncb0'
    set ib_unitName[217] = "城市建筑物"
    set ib_unitArmor[217] = "fort"
    set ib_unitNameGbk[217] = "���н�����"
    set ib_unitList[218] = 'ncb1'
    set ib_unitName[218] = "城市建筑物"
    set ib_unitArmor[218] = "fort"
    set ib_unitNameGbk[218] = "���н�����"
    set ib_unitList[219] = 'ncb2'
    set ib_unitName[219] = "城市建筑物"
    set ib_unitArmor[219] = "fort"
    set ib_unitNameGbk[219] = "���н�����"
    set ib_unitList[220] = 'ncb3'
    set ib_unitName[220] = "城市建筑物"
    set ib_unitArmor[220] = "fort"
    set ib_unitNameGbk[220] = "���н�����"
    set ib_unitList[221] = 'ncb4'
    set ib_unitName[221] = "城市建筑物"
    set ib_unitArmor[221] = "fort"
    set ib_unitNameGbk[221] = "���н�����"
    set ib_unitList[222] = 'ncb5'
    set ib_unitName[222] = "城市建筑物"
    set ib_unitArmor[222] = "fort"
    set ib_unitNameGbk[222] = "���н�����"
    set ib_unitList[223] = 'ncb6'
    set ib_unitName[223] = "城市建筑物"
    set ib_unitArmor[223] = "fort"
    set ib_unitNameGbk[223] = "���н�����"
    set ib_unitList[224] = 'ncb7'
    set ib_unitName[224] = "城市建筑物"
    set ib_unitArmor[224] = "fort"
    set ib_unitNameGbk[224] = "���н�����"
    set ib_unitList[225] = 'ncb8'
    set ib_unitName[225] = "城市建筑物"
    set ib_unitArmor[225] = "fort"
    set ib_unitNameGbk[225] = "���н�����"
    set ib_unitList[226] = 'ncb9'
    set ib_unitName[226] = "城市建筑物"
    set ib_unitArmor[226] = "fort"
    set ib_unitNameGbk[226] = "���н�����"
    set ib_unitList[227] = 'ncba'
    set ib_unitName[227] = "城市建筑物"
    set ib_unitArmor[227] = "fort"
    set ib_unitNameGbk[227] = "���н�����"
    set ib_unitList[228] = 'ncbb'
    set ib_unitName[228] = "城市建筑物"
    set ib_unitArmor[228] = "fort"
    set ib_unitNameGbk[228] = "���н�����"
    set ib_unitList[229] = 'ncbc'
    set ib_unitName[229] = "城市建筑物"
    set ib_unitArmor[229] = "fort"
    set ib_unitNameGbk[229] = "���н�����"
    set ib_unitList[230] = 'ncbd'
    set ib_unitName[230] = "城市建筑物"
    set ib_unitArmor[230] = "fort"
    set ib_unitNameGbk[230] = "���н�����"
    set ib_unitList[231] = 'ncbe'
    set ib_unitName[231] = "城市建筑物"
    set ib_unitArmor[231] = "fort"
    set ib_unitNameGbk[231] = "���н�����"
    set ib_unitList[232] = 'ncbf'
    set ib_unitName[232] = "城市建筑物"
    set ib_unitArmor[232] = "fort"
    set ib_unitNameGbk[232] = "���н�����"
    set ib_unitList[233] = 'ncea'
    set ib_unitName[233] = "半人马弓箭手"
    set ib_unitArmor[233] = "large"
    set ib_unitNameGbk[233] = "������������"
    set ib_unitList[234] = 'ncen'
    set ib_unitName[234] = "半人马先行者"
    set ib_unitArmor[234] = "large"
    set ib_unitNameGbk[234] = "������������"
    set ib_unitList[235] = 'ncer'
    set ib_unitName[235] = "半人马苦工"
    set ib_unitArmor[235] = "large"
    set ib_unitNameGbk[235] = "�������๤"
    set ib_unitList[236] = 'ncfs'
    set ib_unitName[236] = "水奴"
    set ib_unitArmor[236] = "large"
    set ib_unitNameGbk[236] = "ˮū"
    set ib_unitList[237] = 'ncg1'
    set ib_unitName[237] = "人工地精"
    set ib_unitArmor[237] = "large"
    set ib_unitNameGbk[237] = "�˹��ؾ�"
    set ib_unitList[238] = 'ncg2'
    set ib_unitName[238] = "人工地精"
    set ib_unitArmor[238] = "large"
    set ib_unitNameGbk[238] = "�˹��ؾ�"
    set ib_unitList[239] = 'ncg3'
    set ib_unitName[239] = "人工地精"
    set ib_unitArmor[239] = "large"
    set ib_unitNameGbk[239] = "�˹��ؾ�"
endfunction
function IB_UnitFill3 takes nothing returns nothing
    set ib_unitList[240] = 'ncgb'
    set ib_unitName[240] = "人工地精"
    set ib_unitArmor[240] = "large"
    set ib_unitNameGbk[240] = "�˹��ؾ�"
    set ib_unitList[241] = 'nchg'
    set ib_unitName[241] = "邪恶的兽族步兵"
    set ib_unitArmor[241] = "large"
    set ib_unitNameGbk[241] = "а������岽��"
    set ib_unitList[242] = 'nchp'
    set ib_unitName[242] = "牧师"
    set ib_unitArmor[242] = "none"
    set ib_unitNameGbk[242] = "��ʦ"
    set ib_unitList[243] = 'nchr'
    set ib_unitName[243] = "邪恶的掠夺者"
    set ib_unitArmor[243] = "small"
    set ib_unitNameGbk[243] = "а����Ӷ���"
    set ib_unitList[244] = 'nchw'
    set ib_unitName[244] = "邪恶的巫师"
    set ib_unitArmor[244] = "medium"
    set ib_unitNameGbk[244] = "а�����ʦ"
    set ib_unitList[245] = 'ncim'
    set ib_unitName[245] = "半人马刺客"
    set ib_unitArmor[245] = "large"
    set ib_unitNameGbk[245] = "�������̿�"
    set ib_unitList[246] = 'nckb'
    set ib_unitName[246] = "邪恶的科多兽"
    set ib_unitArmor[246] = "small"
    set ib_unitNameGbk[246] = "а��Ŀƶ���"
    set ib_unitList[247] = 'ncks'
    set ib_unitName[247] = "半人马巫师"
    set ib_unitArmor[247] = "large"
    set ib_unitNameGbk[247] = "��������ʦ"
    set ib_unitList[248] = 'ncmw'
    set ib_unitName[248] = "月亮井"
    set ib_unitArmor[248] = "fort"
    set ib_unitNameGbk[248] = "������"
    set ib_unitList[249] = 'ncnk'
    set ib_unitName[249] = "半人马可汗"
    set ib_unitArmor[249] = "large"
    set ib_unitNameGbk[249] = "�������ɺ�"
    set ib_unitList[250] = 'ncnt'
    set ib_unitName[250] = "半人马帐篷"
    set ib_unitArmor[250] = "fort"
    set ib_unitNameGbk[250] = "����������"
    set ib_unitList[251] = 'ncop'
    set ib_unitName[251] = "能量圈"
    set ib_unitArmor[251] = "fort"
    set ib_unitNameGbk[251] = "����Ȧ"
    set ib_unitList[252] = 'ncp2'
    set ib_unitName[252] = "能量圈"
    set ib_unitArmor[252] = "fort"
    set ib_unitNameGbk[252] = "����Ȧ"
    set ib_unitList[253] = 'ncp3'
    set ib_unitName[253] = "能量圈"
    set ib_unitArmor[253] = "fort"
    set ib_unitNameGbk[253] = "����Ȧ"
    set ib_unitList[254] = 'ncpn'
    set ib_unitName[254] = "邪恶的苦工"
    set ib_unitArmor[254] = "large"
    set ib_unitNameGbk[254] = "а��Ŀ๤"
    set ib_unitList[255] = 'ncrb'
    set ib_unitName[255] = "螃蟹"
    set ib_unitArmor[255] = "medium"
    set ib_unitNameGbk[255] = "�з"
    set ib_unitList[256] = 'nct1'
    set ib_unitName[256] = "半人马帐篷"
    set ib_unitArmor[256] = "fort"
    set ib_unitNameGbk[256] = "����������"
    set ib_unitList[257] = 'nct2'
    set ib_unitName[257] = "半人马帐篷"
    set ib_unitArmor[257] = "fort"
    set ib_unitNameGbk[257] = "����������"
    set ib_unitList[258] = 'ncta'
    set ib_unitName[258] = "远古之树"
    set ib_unitArmor[258] = "fort"
    set ib_unitNameGbk[258] = "Զ��֮��"
    set ib_unitList[259] = 'ncte'
    set ib_unitName[259] = "永恒之树"
    set ib_unitArmor[259] = "fort"
    set ib_unitNameGbk[259] = "����֮��"
    set ib_unitList[260] = 'nctl'
    set ib_unitName[260] = "生命之树"
    set ib_unitArmor[260] = "fort"
    set ib_unitNameGbk[260] = "����֮��"
    set ib_unitList[261] = 'ndch'
    set ib_unitName[261] = "达拉内尔酋长之屋"
    set ib_unitArmor[261] = "fort"
    set ib_unitNameGbk[261] = "�����ڶ�����֮��"
    set ib_unitList[262] = 'nder'
    set ib_unitName[262] = "雄鹿"
    set ib_unitArmor[262] = "medium"
    set ib_unitNameGbk[262] = "��¹"
    set ib_unitList[263] = 'ndfl'
    set ib_unitName[263] = "被污染的生命之泉"
    set ib_unitArmor[263] = "fort"
    set ib_unitNameGbk[263] = "����Ⱦ������֮Ȫ"
    set ib_unitList[264] = 'ndgt'
    set ib_unitName[264] = "达拉然守卫塔"
    set ib_unitArmor[264] = "fort"
    set ib_unitNameGbk[264] = "����Ȼ������"
    set ib_unitList[265] = 'ndh0'
    set ib_unitName[265] = "达拉内尔小屋"
    set ib_unitArmor[265] = "fort"
    set ib_unitNameGbk[265] = "�����ڶ�С��"
    set ib_unitList[266] = 'ndh1'
    set ib_unitName[266] = "达拉内尔小屋"
    set ib_unitArmor[266] = "fort"
    set ib_unitNameGbk[266] = "�����ڶ�С��"
    set ib_unitList[267] = 'ndh2'
    set ib_unitName[267] = "达拉内尔港口"
    set ib_unitArmor[267] = "fort"
    set ib_unitNameGbk[267] = "�����ڶ��ۿ�"
    set ib_unitList[268] = 'ndh3'
    set ib_unitName[268] = "达拉内尔兵营"
    set ib_unitArmor[268] = "fort"
    set ib_unitNameGbk[268] = "�����ڶ���Ӫ"
    set ib_unitList[269] = 'ndh4'
    set ib_unitName[269] = "先知洞穴"
    set ib_unitArmor[269] = "fort"
    set ib_unitNameGbk[269] = "��֪��Ѩ"
    set ib_unitList[270] = 'ndke'
    set ib_unitName[270] = "异次元大门"
    set ib_unitArmor[270] = "fort"
    set ib_unitNameGbk[270] = "���Ԫ����"
    set ib_unitList[271] = 'ndkw'
    set ib_unitName[271] = "异次元大门"
    set ib_unitArmor[271] = "fort"
    set ib_unitNameGbk[271] = "���Ԫ����"
    set ib_unitList[272] = 'ndmg'
    set ib_unitName[272] = "恶魔之门"
    set ib_unitArmor[272] = "fort"
    set ib_unitNameGbk[272] = "��ħ֮��"
    set ib_unitList[273] = 'ndmu'
    set ib_unitName[273] = "达拉然之变种怪物"
    set ib_unitArmor[273] = "large"
    set ib_unitNameGbk[273] = "����Ȼ֮���ֹ���"
    set ib_unitList[274] = 'ndog'
    set ib_unitName[274] = "野狗"
    set ib_unitArmor[274] = "medium"
    set ib_unitNameGbk[274] = "Ұ��"
    set ib_unitList[275] = 'ndqn'
    set ib_unitName[275] = "女妖精"
    set ib_unitArmor[275] = "large"
    set ib_unitNameGbk[275] = "Ů����"
    set ib_unitList[276] = 'ndqp'
    set ib_unitName[276] = "痛苦少女"
    set ib_unitArmor[276] = "large"
    set ib_unitNameGbk[276] = "ʹ����Ů"
    set ib_unitList[277] = 'ndqs'
    set ib_unitName[277] = "苦难女王"
    set ib_unitArmor[277] = "large"
    set ib_unitNameGbk[277] = "����Ů��"
    set ib_unitList[278] = 'ndqt'
    set ib_unitName[278] = "恶妇"
    set ib_unitArmor[278] = "large"
    set ib_unitNameGbk[278] = "��"
    set ib_unitList[279] = 'ndqv'
    set ib_unitName[279] = "恶男"
    set ib_unitArmor[279] = "medium"
    set ib_unitNameGbk[279] = "����"
    set ib_unitList[280] = 'ndr1'
    set ib_unitName[280] = "小黑暗之奴"
    set ib_unitArmor[280] = "large"
    set ib_unitNameGbk[280] = "С�ڰ�֮ū"
    set ib_unitList[281] = 'ndr2'
    set ib_unitName[281] = "黑暗之奴"
    set ib_unitArmor[281] = "large"
    set ib_unitNameGbk[281] = "�ڰ�֮ū"
    set ib_unitList[282] = 'ndr3'
    set ib_unitName[282] = "大黑暗之奴"
    set ib_unitArmor[282] = "large"
    set ib_unitNameGbk[282] = "��ڰ�֮ū"
    set ib_unitList[283] = 'ndrb'
    set ib_unitName[283] = "龙之栖木"
    set ib_unitArmor[283] = "fort"
    set ib_unitNameGbk[283] = "��֮��ľ"
    set ib_unitList[284] = 'ndrd'
    set ib_unitName[284] = "达拉内尔暗黑屠杀者"
    set ib_unitArmor[284] = "large"
    set ib_unitNameGbk[284] = "�����ڶ�������ɱ��"
    set ib_unitList[285] = 'ndrf'
    set ib_unitName[285] = "达拉内尔守卫"
    set ib_unitArmor[285] = "large"
    set ib_unitNameGbk[285] = "�����ڶ�����"
    set ib_unitList[286] = 'ndrg'
    set ib_unitName[286] = "绿龙巢穴"
    set ib_unitArmor[286] = "fort"
    set ib_unitNameGbk[286] = "������Ѩ"
    set ib_unitList[287] = 'ndrh'
    set ib_unitName[287] = "达拉内尔先驱"
    set ib_unitArmor[287] = "medium"
    set ib_unitNameGbk[287] = "�����ڶ�����"
    set ib_unitList[288] = 'ndrj'
    set ib_unitName[288] = "达拉然之孤胆怪物"
    set ib_unitArmor[288] = "medium"
    set ib_unitNameGbk[288] = "����Ȼ֮�µ�����"
    set ib_unitList[289] = 'ndrk'
    set ib_unitName[289] = "黑龙巢穴"
    set ib_unitArmor[289] = "fort"
    set ib_unitNameGbk[289] = "������Ѩ"
    set ib_unitList[290] = 'ndrl'
    set ib_unitName[290] = "达拉内尔工人"
    set ib_unitArmor[290] = "medium"
    set ib_unitNameGbk[290] = "�����ڶ�����"
    set ib_unitList[291] = 'ndrm'
    set ib_unitName[291] = "达拉内尔信徒"
    set ib_unitArmor[291] = "medium"
    set ib_unitNameGbk[291] = "�����ڶ���ͽ"
    set ib_unitList[292] = 'ndrn'
    set ib_unitName[292] = "达拉内尔辩护者"
    set ib_unitArmor[292] = "large"
    set ib_unitNameGbk[292] = "�����ڶ��绤��"
    set ib_unitList[293] = 'ndro'
    set ib_unitName[293] = "耐瑟龙栖木"
    set ib_unitArmor[293] = "fort"
    set ib_unitNameGbk[293] = "��ɪ����ľ"
    set ib_unitList[294] = 'ndrp'
    set ib_unitName[294] = "达拉内尔护卫"
    set ib_unitArmor[294] = "large"
    set ib_unitNameGbk[294] = "�����ڶ�����"
    set ib_unitList[295] = 'ndrr'
    set ib_unitName[295] = "红龙巢穴"
    set ib_unitArmor[295] = "fort"
    set ib_unitNameGbk[295] = "������Ѩ"
    set ib_unitList[296] = 'ndrs'
    set ib_unitName[296] = "达拉内尔先知"
    set ib_unitArmor[296] = "large"
    set ib_unitNameGbk[296] = "�����ڶ���֪"
    set ib_unitList[297] = 'ndrt'
    set ib_unitName[297] = "达拉内尔漫步者"
    set ib_unitArmor[297] = "large"
    set ib_unitNameGbk[297] = "�����ڶ�������"
    set ib_unitList[298] = 'ndru'
    set ib_unitName[298] = "蓝龙巢穴"
    set ib_unitArmor[298] = "fort"
    set ib_unitNameGbk[298] = "������Ѩ"
    set ib_unitList[299] = 'ndrv'
    set ib_unitName[299] = "深渊幽灵"
    set ib_unitArmor[299] = "large"
    set ib_unitNameGbk[299] = "��Ԩ����"
    set ib_unitList[300] = 'ndrw'
    set ib_unitName[300] = "达拉内尔哨兵"
    set ib_unitArmor[300] = "large"
    set ib_unitNameGbk[300] = "�����ڶ��ڱ�"
    set ib_unitList[301] = 'ndrz'
    set ib_unitName[301] = "青龙巢穴"
    set ib_unitArmor[301] = "fort"
    set ib_unitNameGbk[301] = "������Ѩ"
    set ib_unitList[302] = 'ndsa'
    set ib_unitName[302] = "火蜥蜴"
    set ib_unitArmor[302] = "medium"
    set ib_unitNameGbk[302] = "������"
    set ib_unitList[303] = 'ndt1'
    set ib_unitName[303] = "冰霜之塔"
    set ib_unitArmor[303] = "fort"
    set ib_unitNameGbk[303] = "��˪֮��"
    set ib_unitList[304] = 'ndt2'
    set ib_unitName[304] = "高级冰霜之塔"
    set ib_unitArmor[304] = "fort"
    set ib_unitNameGbk[304] = "�߼���˪֮��"
    set ib_unitList[305] = 'ndtb'
    set ib_unitName[305] = "黑魔狂战士"
    set ib_unitArmor[305] = "medium"
    set ib_unitNameGbk[305] = "��ħ��սʿ"
    set ib_unitList[306] = 'ndth'
    set ib_unitName[306] = "黑魔高级牧师"
    set ib_unitArmor[306] = "medium"
    set ib_unitNameGbk[306] = "��ħ�߼���ʦ"
    set ib_unitList[307] = 'ndtp'
    set ib_unitName[307] = "黑魔影子牧师"
    set ib_unitArmor[307] = "large"
    set ib_unitNameGbk[307] = "��ħӰ����ʦ"
    set ib_unitList[308] = 'ndtr'
    set ib_unitName[308] = "黑暗巨魔"
    set ib_unitArmor[308] = "large"
    set ib_unitNameGbk[308] = "�ڰ���ħ"
    set ib_unitList[309] = 'ndtt'
    set ib_unitName[309] = "黑魔猎手"
    set ib_unitArmor[309] = "medium"
    set ib_unitNameGbk[309] = "��ħ����"
    set ib_unitList[310] = 'ndtw'
    set ib_unitName[310] = "黑魔首领"
    set ib_unitArmor[310] = "large"
    set ib_unitNameGbk[310] = "��ħ����"
    set ib_unitList[311] = 'ndwm'
    set ib_unitName[311] = "沙丘之虫"
    set ib_unitArmor[311] = "medium"
    set ib_unitNameGbk[311] = "ɳ��֮��"
    set ib_unitList[312] = 'nech'
    set ib_unitName[312] = "小鸡"
    set ib_unitArmor[312] = "medium"
    set ib_unitNameGbk[312] = "С��"
    set ib_unitList[313] = 'necr'
    set ib_unitName[313] = "兔子"
    set ib_unitArmor[313] = "medium"
    set ib_unitNameGbk[313] = "����"
    set ib_unitList[314] = 'nef0'
    set ib_unitName[314] = "高等精灵农场"
    set ib_unitArmor[314] = "fort"
    set ib_unitNameGbk[314] = "�ߵȾ���ũ��"
    set ib_unitList[315] = 'nef1'
    set ib_unitName[315] = "高等精灵农场"
    set ib_unitArmor[315] = "fort"
    set ib_unitNameGbk[315] = "�ߵȾ���ũ��"
    set ib_unitList[316] = 'nef2'
    set ib_unitName[316] = "高等精灵农场"
    set ib_unitArmor[316] = "fort"
    set ib_unitNameGbk[316] = "�ߵȾ���ũ��"
    set ib_unitList[317] = 'nef3'
    set ib_unitName[317] = "高等精灵农场"
    set ib_unitArmor[317] = "fort"
    set ib_unitNameGbk[317] = "�ߵȾ���ũ��"
    set ib_unitList[318] = 'nef4'
    set ib_unitName[318] = "高等精灵农场"
    set ib_unitArmor[318] = "fort"
    set ib_unitNameGbk[318] = "�ߵȾ���ũ��"
    set ib_unitList[319] = 'nef5'
    set ib_unitName[319] = "高等精灵农场"
    set ib_unitArmor[319] = "fort"
    set ib_unitNameGbk[319] = "�ߵȾ���ũ��"
endfunction
function IB_UnitFill4 takes nothing returns nothing
    set ib_unitList[320] = 'nef6'
    set ib_unitName[320] = "高等精灵农场"
    set ib_unitArmor[320] = "fort"
    set ib_unitNameGbk[320] = "�ߵȾ���ũ��"
    set ib_unitList[321] = 'nef7'
    set ib_unitName[321] = "高等精灵农场"
    set ib_unitArmor[321] = "fort"
    set ib_unitNameGbk[321] = "�ߵȾ���ũ��"
    set ib_unitList[322] = 'nefm'
    set ib_unitName[322] = "高等精灵农场"
    set ib_unitArmor[322] = "fort"
    set ib_unitNameGbk[322] = "�ߵȾ���ũ��"
    set ib_unitList[323] = 'negf'
    set ib_unitName[323] = "地怒之塔"
    set ib_unitArmor[323] = "fort"
    set ib_unitNameGbk[323] = "��ŭ֮��"
    set ib_unitList[324] = 'negm'
    set ib_unitName[324] = "天怒之塔"
    set ib_unitArmor[324] = "fort"
    set ib_unitNameGbk[324] = "��ŭ֮��"
    set ib_unitList[325] = 'negt'
    set ib_unitName[325] = "高等精灵防御塔"
    set ib_unitArmor[325] = "fort"
    set ib_unitNameGbk[325] = "�ߵȾ��������"
    set ib_unitList[326] = 'negz'
    set ib_unitName[326] = "工程师加兹劳"
    set ib_unitArmor[326] = "large"
    set ib_unitNameGbk[326] = "����ʦ������"
    set ib_unitList[327] = 'nehy'
    set ib_unitName[327] = "九头怪蛇长者"
    set ib_unitArmor[327] = "large"
    set ib_unitNameGbk[327] = "��ͷ���߳���"
    set ib_unitList[328] = 'nelb'
    set ib_unitName[328] = "狂暴元素"
    set ib_unitArmor[328] = "large"
    set ib_unitNameGbk[328] = "��Ԫ��"
    set ib_unitList[329] = 'nele'
    set ib_unitName[329] = "狂怒元素"
    set ib_unitArmor[329] = "large"
    set ib_unitNameGbk[329] = "��ŭԪ��"
    set ib_unitList[330] = 'nemi'
    set ib_unitName[330] = "使者"
    set ib_unitArmor[330] = "medium"
    set ib_unitNameGbk[330] = "ʹ��"
    set ib_unitList[331] = 'nenc'
    set ib_unitName[331] = "堕落树人"
    set ib_unitArmor[331] = "large"
    set ib_unitNameGbk[331] = "��������"
    set ib_unitList[332] = 'nenf'
    set ib_unitName[332] = "强制者"
    set ib_unitArmor[332] = "large"
    set ib_unitNameGbk[332] = "ǿ����"
    set ib_unitList[333] = 'nenp'
    set ib_unitName[333] = "毒性树人"
    set ib_unitArmor[333] = "large"
    set ib_unitNameGbk[333] = "��������"
    set ib_unitList[334] = 'nepl'
    set ib_unitName[334] = "灾祸树人"
    set ib_unitArmor[334] = "large"
    set ib_unitNameGbk[334] = "�ֻ�����"
    set ib_unitList[335] = 'nerd'
    set ib_unitName[335] = "埃瑞达-信魔者"
    set ib_unitArmor[335] = "large"
    set ib_unitNameGbk[335] = "�����-��ħ��"
    set ib_unitList[336] = 'ners'
    set ib_unitName[336] = "埃瑞达男巫"
    set ib_unitArmor[336] = "large"
    set ib_unitNameGbk[336] = "���������"
    set ib_unitList[337] = 'nerw'
    set ib_unitName[337] = "埃瑞达法师"
    set ib_unitArmor[337] = "large"
    set ib_unitNameGbk[337] = "����﷨ʦ"
    set ib_unitList[338] = 'net1'
    set ib_unitName[338] = "能量之塔"
    set ib_unitArmor[338] = "fort"
    set ib_unitNameGbk[338] = "����֮��"
    set ib_unitList[339] = 'net2'
    set ib_unitName[339] = "高级能量之塔"
    set ib_unitArmor[339] = "fort"
    set ib_unitNameGbk[339] = "�߼�����֮��"
    set ib_unitList[340] = 'nfa1'
    set ib_unitName[340] = "口袋工厂"
    set ib_unitArmor[340] = "medium"
    set ib_unitNameGbk[340] = "�ڴ�����"
    set ib_unitList[341] = 'nfa2'
    set ib_unitName[341] = "口袋工厂"
    set ib_unitArmor[341] = "medium"
    set ib_unitNameGbk[341] = "�ڴ�����"
    set ib_unitList[342] = 'nfac'
    set ib_unitName[342] = "口袋工厂"
    set ib_unitArmor[342] = "medium"
    set ib_unitNameGbk[342] = "�ڴ�����"
    set ib_unitList[343] = 'nfbr'
    set ib_unitName[343] = "野猪"
    set ib_unitArmor[343] = "medium"
    set ib_unitNameGbk[343] = "Ұ��"
    set ib_unitList[344] = 'nfel'
    set ib_unitName[344] = "邪恶漫步者"
    set ib_unitArmor[344] = "large"
    set ib_unitNameGbk[344] = "а��������"
    set ib_unitList[345] = 'nfgb'
    set ib_unitName[345] = "血恶魔"
    set ib_unitArmor[345] = "large"
    set ib_unitNameGbk[345] = "Ѫ��ħ"
    set ib_unitList[346] = 'nfgl'
    set ib_unitName[346] = "灵肉傀儡"
    set ib_unitArmor[346] = "medium"
    set ib_unitNameGbk[346] = "�������"
    set ib_unitList[347] = 'nfgo'
    set ib_unitName[347] = "遗忘者"
    set ib_unitArmor[347] = "large"
    set ib_unitNameGbk[347] = "������"
    set ib_unitList[348] = 'nfgt'
    set ib_unitName[348] = "触须"
    set ib_unitArmor[348] = "large"
    set ib_unitNameGbk[348] = "����"
    set ib_unitList[349] = 'nfgu'
    set ib_unitName[349] = "狂暴守卫"
    set ib_unitArmor[349] = "large"
    set ib_unitNameGbk[349] = "������"
    set ib_unitList[350] = 'nfh0'
    set ib_unitName[350] = "森林巨魔小屋"
    set ib_unitArmor[350] = "fort"
    set ib_unitNameGbk[350] = "ɭ�־�ħС��"
    set ib_unitList[351] = 'nfh1'
    set ib_unitName[351] = "森林巨魔小屋"
    set ib_unitArmor[351] = "fort"
    set ib_unitNameGbk[351] = "ɭ�־�ħС��"
    set ib_unitList[352] = 'nfnp'
    set ib_unitName[352] = "威力之泉"
    set ib_unitArmor[352] = "fort"
    set ib_unitNameGbk[352] = "����֮Ȫ"
    set ib_unitList[353] = 'nfod'
    set ib_unitName[353] = "无名死灵"
    set ib_unitArmor[353] = "large"
    set ib_unitNameGbk[353] = "��������"
    set ib_unitList[354] = 'nfoh'
    set ib_unitName[354] = "生命之泉"
    set ib_unitArmor[354] = "fort"
    set ib_unitNameGbk[354] = "����֮Ȫ"
    set ib_unitList[355] = 'nfor'
    set ib_unitName[355] = "无名骗士"
    set ib_unitArmor[355] = "large"
    set ib_unitNameGbk[355] = "����ƭʿ"
    set ib_unitList[356] = 'nfot'
    set ib_unitName[356] = "无名恐怖者"
    set ib_unitArmor[356] = "large"
    set ib_unitNameGbk[356] = "�����ֲ���"
    set ib_unitList[357] = 'nfov'
    set ib_unitName[357] = "领主"
    set ib_unitArmor[357] = "large"
    set ib_unitNameGbk[357] = "����"
    set ib_unitList[358] = 'nfpc'
    set ib_unitName[358] = "北极熊怪战士"
    set ib_unitArmor[358] = "large"
    set ib_unitNameGbk[358] = "�����ܹ�սʿ"
    set ib_unitList[359] = 'nfpe'
    set ib_unitName[359] = "北极熊怪萨满长者"
    set ib_unitArmor[359] = "large"
    set ib_unitNameGbk[359] = "�����ܹ���������"
    set ib_unitList[360] = 'nfpl'
    set ib_unitName[360] = "北极熊怪"
    set ib_unitArmor[360] = "large"
    set ib_unitNameGbk[360] = "�����ܹ�"
    set ib_unitList[361] = 'nfps'
    set ib_unitName[361] = "北极熊怪萨满"
    set ib_unitArmor[361] = "medium"
    set ib_unitNameGbk[361] = "�����ܹ�����"
    set ib_unitList[362] = 'nfpt'
    set ib_unitName[362] = "北极熊怪追踪者"
    set ib_unitArmor[362] = "large"
    set ib_unitNameGbk[362] = "�����ܹ�׷����"
    set ib_unitList[363] = 'nfpu'
    set ib_unitName[363] = "北极熊怪乌萨战士"
    set ib_unitArmor[363] = "large"
    set ib_unitNameGbk[363] = "�����ܹ�����սʿ"
    set ib_unitList[364] = 'nfr1'
    set ib_unitName[364] = "熊怪小屋"
    set ib_unitArmor[364] = "fort"
    set ib_unitNameGbk[364] = "�ܹ�С��"
    set ib_unitList[365] = 'nfr2'
    set ib_unitName[365] = "熊怪小屋"
    set ib_unitArmor[365] = "fort"
    set ib_unitNameGbk[365] = "�ܹ�С��"
    set ib_unitList[366] = 'nfra'
    set ib_unitName[366] = "熊怪乌萨战士"
    set ib_unitArmor[366] = "large"
    set ib_unitNameGbk[366] = "�ܹ�����սʿ"
    set ib_unitList[367] = 'nfrb'
    set ib_unitName[367] = "熊怪追踪者"
    set ib_unitArmor[367] = "large"
    set ib_unitNameGbk[367] = "�ܹ�׷����"
    set ib_unitList[368] = 'nfre'
    set ib_unitName[368] = "熊怪萨满长者"
    set ib_unitArmor[368] = "large"
    set ib_unitNameGbk[368] = "�ܹ���������"
    set ib_unitList[369] = 'nfrg'
    set ib_unitName[369] = "熊怪战士"
    set ib_unitArmor[369] = "large"
    set ib_unitNameGbk[369] = "�ܹ�սʿ"
    set ib_unitList[370] = 'nfrl'
    set ib_unitName[370] = "熊怪"
    set ib_unitArmor[370] = "large"
    set ib_unitNameGbk[370] = "�ܹ�"
    set ib_unitList[371] = 'nfrm'
    set ib_unitName[371] = "霜之哀伤底座"
    set ib_unitArmor[371] = "fort"
    set ib_unitNameGbk[371] = "˪֮���˵���"
    set ib_unitList[372] = 'nfro'
    set ib_unitName[372] = "青蛙"
    set ib_unitArmor[372] = "medium"
    set ib_unitNameGbk[372] = "����"
    set ib_unitList[373] = 'nfrp'
    set ib_unitName[373] = "熊猫"
    set ib_unitArmor[373] = "large"
    set ib_unitNameGbk[373] = "��è"
    set ib_unitList[374] = 'nfrs'
    set ib_unitName[374] = "熊怪萨满"
    set ib_unitArmor[374] = "medium"
    set ib_unitNameGbk[374] = "�ܹ�����"
    set ib_unitList[375] = 'nfrt'
    set ib_unitName[375] = "水果店"
    set ib_unitArmor[375] = "fort"
    set ib_unitNameGbk[375] = "ˮ����"
    set ib_unitList[376] = 'nfsh'
    set ib_unitName[376] = "树魔高级牧师"
    set ib_unitArmor[376] = "medium"
    set ib_unitNameGbk[376] = "��ħ�߼���ʦ"
    set ib_unitList[377] = 'nfsp'
    set ib_unitName[377] = "树魔影子牧师"
    set ib_unitArmor[377] = "large"
    set ib_unitNameGbk[377] = "��ħӰ����ʦ"
    set ib_unitList[378] = 'nft1'
    set ib_unitName[378] = "火焰之塔"
    set ib_unitArmor[378] = "fort"
    set ib_unitNameGbk[378] = "����֮��"
    set ib_unitList[379] = 'nft2'
    set ib_unitName[379] = "高级火焰之塔"
    set ib_unitArmor[379] = "fort"
    set ib_unitNameGbk[379] = "�߼�����֮��"
    set ib_unitList[380] = 'nftb'
    set ib_unitName[380] = "树魔狂战士"
    set ib_unitArmor[380] = "medium"
    set ib_unitNameGbk[380] = "��ħ��սʿ"
    set ib_unitList[381] = 'nftk'
    set ib_unitName[381] = "树魔首领"
    set ib_unitArmor[381] = "large"
    set ib_unitNameGbk[381] = "��ħ����"
    set ib_unitList[382] = 'nftr'
    set ib_unitName[382] = "森林巨魔"
    set ib_unitArmor[382] = "large"
    set ib_unitNameGbk[382] = "ɭ�־�ħ"
    set ib_unitList[383] = 'nftt'
    set ib_unitName[383] = "树魔猎手"
    set ib_unitArmor[383] = "medium"
    set ib_unitNameGbk[383] = "��ħ����"
    set ib_unitList[384] = 'nfv0'
    set ib_unitName[384] = "暗夜精灵族渔村"
    set ib_unitArmor[384] = "fort"
    set ib_unitNameGbk[384] = "��ҹ���������"
    set ib_unitList[385] = 'nfv1'
    set ib_unitName[385] = "暗夜精灵族渔村"
    set ib_unitArmor[385] = "fort"
    set ib_unitNameGbk[385] = "��ҹ���������"
    set ib_unitList[386] = 'nfv2'
    set ib_unitName[386] = "暗夜精灵族渔村"
    set ib_unitArmor[386] = "fort"
    set ib_unitNameGbk[386] = "��ҹ���������"
    set ib_unitList[387] = 'nfv3'
    set ib_unitName[387] = "暗夜精灵族渔村"
    set ib_unitArmor[387] = "fort"
    set ib_unitNameGbk[387] = "��ҹ���������"
    set ib_unitList[388] = 'nfv4'
    set ib_unitName[388] = "暗夜精灵族渔村"
    set ib_unitArmor[388] = "fort"
    set ib_unitNameGbk[388] = "��ҹ���������"
    set ib_unitList[389] = 'ngad'
    set ib_unitName[389] = "地精实验室"
    set ib_unitArmor[389] = "fort"
    set ib_unitNameGbk[389] = "�ؾ�ʵ����"
    set ib_unitList[390] = 'ngbl'
    set ib_unitName[390] = "地精爆破工"
    set ib_unitArmor[390] = "large"
    set ib_unitNameGbk[390] = "�ؾ����ƹ�"
    set ib_unitList[391] = 'ngdk'
    set ib_unitName[391] = "绿蜉蝣"
    set ib_unitArmor[391] = "large"
    set ib_unitNameGbk[391] = "������"
    set ib_unitList[392] = 'nggr'
    set ib_unitName[392] = "花岗岩傀儡"
    set ib_unitArmor[392] = "large"
    set ib_unitNameGbk[392] = "�����ҿ���"
    set ib_unitList[393] = 'ngh1'
    set ib_unitName[393] = "幽灵"
    set ib_unitArmor[393] = "medium"
    set ib_unitNameGbk[393] = "����"
    set ib_unitList[394] = 'ngh2'
    set ib_unitName[394] = "幽魂"
    set ib_unitArmor[394] = "large"
    set ib_unitNameGbk[394] = "�Ļ�"
    set ib_unitList[395] = 'ngir'
    set ib_unitName[395] = "地精撕裂者"
    set ib_unitArmor[395] = "large"
    set ib_unitNameGbk[395] = "�ؾ�˺����"
    set ib_unitList[396] = 'nglm'
    set ib_unitName[396] = "地精地雷"
    set ib_unitArmor[396] = "medium"
    set ib_unitNameGbk[396] = "�ؾ�����"
    set ib_unitList[397] = 'ngme'
    set ib_unitName[397] = "地精商店"
    set ib_unitArmor[397] = "fort"
    set ib_unitNameGbk[397] = "�ؾ��̵�"
    set ib_unitList[398] = 'ngna'
    set ib_unitName[398] = "豺狼偷猎者"
    set ib_unitArmor[398] = "large"
    set ib_unitNameGbk[398] = "����͵����"
    set ib_unitList[399] = 'ngnb'
    set ib_unitName[399] = "豺狼野兽"
    set ib_unitArmor[399] = "large"
    set ib_unitNameGbk[399] = "����Ұ��"
endfunction
function IB_UnitFill5 takes nothing returns nothing
    set ib_unitList[400] = 'ngnh'
    set ib_unitName[400] = "豺狼人小屋"
    set ib_unitArmor[400] = "fort"
    set ib_unitNameGbk[400] = "������С��"
    set ib_unitList[401] = 'ngni'
    set ib_unitName[401] = "腐烂谷仓"
    set ib_unitArmor[401] = "fort"
    set ib_unitNameGbk[401] = "���ùȲ�"
    set ib_unitList[402] = 'ngno'
    set ib_unitName[402] = "豺狼"
    set ib_unitArmor[402] = "large"
    set ib_unitNameGbk[402] = "����"
    set ib_unitList[403] = 'ngns'
    set ib_unitName[403] = "豺狼刺客"
    set ib_unitArmor[403] = "medium"
    set ib_unitNameGbk[403] = "���Ǵ̿�"
    set ib_unitList[404] = 'ngnv'
    set ib_unitName[404] = "豺狼首领"
    set ib_unitArmor[404] = "large"
    set ib_unitNameGbk[404] = "��������"
    set ib_unitList[405] = 'ngnw'
    set ib_unitName[405] = "豺狼守望者"
    set ib_unitArmor[405] = "medium"
    set ib_unitNameGbk[405] = "����������"
    set ib_unitList[406] = 'ngob'
    set ib_unitName[406] = "魔法宝石塔"
    set ib_unitArmor[406] = "fort"
    set ib_unitNameGbk[406] = "ħ����ʯ��"
    set ib_unitList[407] = 'ngol'
    set ib_unitName[407] = "金矿"
    set ib_unitArmor[407] = "fort"
    set ib_unitNameGbk[407] = "���"
    set ib_unitList[408] = 'ngrd'
    set ib_unitName[408] = "绿龙"
    set ib_unitArmor[408] = "large"
    set ib_unitNameGbk[408] = "����"
    set ib_unitList[409] = 'ngrk'
    set ib_unitName[409] = "泥潭傀儡"
    set ib_unitArmor[409] = "medium"
    set ib_unitNameGbk[409] = "��̶����"
    set ib_unitList[410] = 'ngrw'
    set ib_unitName[410] = "绿幼龙"
    set ib_unitArmor[410] = "small"
    set ib_unitNameGbk[410] = "������"
    set ib_unitList[411] = 'ngsp'
    set ib_unitName[411] = "地精工兵"
    set ib_unitArmor[411] = "large"
    set ib_unitNameGbk[411] = "�ؾ�����"
    set ib_unitList[412] = 'ngst'
    set ib_unitName[412] = "岩石傀儡"
    set ib_unitArmor[412] = "large"
    set ib_unitNameGbk[412] = "��ʯ����"
    set ib_unitList[413] = 'ngt2'
    set ib_unitName[413] = "豺狼人小屋"
    set ib_unitArmor[413] = "fort"
    set ib_unitNameGbk[413] = "������С��"
    set ib_unitList[414] = 'ngwr'
    set ib_unitName[414] = "谷仓"
    set ib_unitArmor[414] = "fort"
    set ib_unitNameGbk[414] = "�Ȳ�"
    set ib_unitList[415] = 'ngz1'
    set ib_unitName[415] = "熊"
    set ib_unitArmor[415] = "large"
    set ib_unitNameGbk[415] = "��"
    set ib_unitList[416] = 'ngz2'
    set ib_unitName[416] = "怒熊"
    set ib_unitArmor[416] = "large"
    set ib_unitNameGbk[416] = "ŭ��"
    set ib_unitList[417] = 'ngz3'
    set ib_unitName[417] = "灵魂之熊"
    set ib_unitArmor[417] = "large"
    set ib_unitNameGbk[417] = "���֮��"
    set ib_unitList[418] = 'ngz4'
    set ib_unitName[418] = "米纱"
    set ib_unitArmor[418] = "large"
    set ib_unitNameGbk[418] = "��ɴ"
    set ib_unitList[419] = 'ngza'
    set ib_unitName[419] = "米纱"
    set ib_unitArmor[419] = "large"
    set ib_unitNameGbk[419] = "��ɴ"
    set ib_unitList[420] = 'ngzc'
    set ib_unitName[420] = "米纱"
    set ib_unitArmor[420] = "large"
    set ib_unitNameGbk[420] = "��ɴ"
    set ib_unitList[421] = 'ngzd'
    set ib_unitName[421] = "米纱"
    set ib_unitArmor[421] = "large"
    set ib_unitNameGbk[421] = "��ɴ"
    set ib_unitList[422] = 'nhar'
    set ib_unitName[422] = "女妖侦察者"
    set ib_unitArmor[422] = "large"
    set ib_unitNameGbk[422] = "Ů�������"
    set ib_unitList[423] = 'nhcn'
    set ib_unitName[423] = "半神赛纳留斯之角"
    set ib_unitArmor[423] = "fort"
    set ib_unitNameGbk[423] = "����������˹֮��"
    set ib_unitList[424] = 'nhdc'
    set ib_unitName[424] = "欺骗者"
    set ib_unitArmor[424] = "large"
    set ib_unitNameGbk[424] = "��ƭ��"
    set ib_unitList[425] = 'nhea'
    set ib_unitName[425] = "弓箭手"
    set ib_unitArmor[425] = "medium"
    set ib_unitNameGbk[425] = "������"
    set ib_unitList[426] = 'nheb'
    set ib_unitName[426] = "高等精灵兵营"
    set ib_unitArmor[426] = "fort"
    set ib_unitNameGbk[426] = "�ߵȾ����Ӫ"
    set ib_unitList[427] = 'nhef'
    set ib_unitName[427] = "高等精灵"
    set ib_unitArmor[427] = "medium"
    set ib_unitNameGbk[427] = "�ߵȾ���"
    set ib_unitList[428] = 'nhem'
    set ib_unitName[428] = "高等精灵"
    set ib_unitArmor[428] = "medium"
    set ib_unitNameGbk[428] = "�ߵȾ���"
    set ib_unitList[429] = 'nhew'
    set ib_unitName[429] = "工人"
    set ib_unitArmor[429] = "medium"
    set ib_unitNameGbk[429] = "����"
    set ib_unitList[430] = 'nhfp'
    set ib_unitName[430] = "堕落牧师"
    set ib_unitArmor[430] = "medium"
    set ib_unitNameGbk[430] = "������ʦ"
    set ib_unitList[431] = 'nhhr'
    set ib_unitName[431] = "异教徒"
    set ib_unitArmor[431] = "large"
    set ib_unitNameGbk[431] = "���ͽ"
    set ib_unitList[432] = 'nhmc'
    set ib_unitName[432] = "螃蟹隐士"
    set ib_unitArmor[432] = "medium"
    set ib_unitNameGbk[432] = "�з��ʿ"
    set ib_unitList[433] = 'nhns'
    set ib_unitName[433] = "女妖巢穴"
    set ib_unitArmor[433] = "fort"
    set ib_unitNameGbk[433] = "Ů����Ѩ"
    set ib_unitList[434] = 'nhrh'
    set ib_unitName[434] = "女妖风暴巫师"
    set ib_unitArmor[434] = "large"
    set ib_unitNameGbk[434] = "Ů���籩��ʦ"
    set ib_unitList[435] = 'nhrq'
    set ib_unitName[435] = "女妖女皇"
    set ib_unitArmor[435] = "large"
    set ib_unitNameGbk[435] = "Ů��Ů��"
    set ib_unitList[436] = 'nhrr'
    set ib_unitName[436] = "鹰身女妖流氓"
    set ib_unitArmor[436] = "large"
    set ib_unitNameGbk[436] = "ӥ��Ů����å"
    set ib_unitList[437] = 'nhrw'
    set ib_unitName[437] = "鹰身女妖巫婆"
    set ib_unitArmor[437] = "small"
    set ib_unitNameGbk[437] = "ӥ��Ů������"
    set ib_unitList[438] = 'nhyc'
    set ib_unitName[438] = "龙龟"
    set ib_unitArmor[438] = "large"
    set ib_unitNameGbk[438] = "����"
    set ib_unitList[439] = 'nhyd'
    set ib_unitName[439] = "九头怪蛇"
    set ib_unitArmor[439] = "large"
    set ib_unitNameGbk[439] = "��ͷ����"
    set ib_unitList[440] = 'nhyh'
    set ib_unitName[440] = "小九头怪蛇"
    set ib_unitArmor[440] = "medium"
    set ib_unitNameGbk[440] = "С��ͷ����"
    set ib_unitList[441] = 'nhym'
    set ib_unitName[441] = "术士"
    set ib_unitArmor[441] = "none"
    set ib_unitNameGbk[441] = "��ʿ"
    set ib_unitList[442] = 'nico'
    set ib_unitName[442] = "寒冰王座方尖塔"
    set ib_unitArmor[442] = "fort"
    set ib_unitNameGbk[442] = "��������������"
    set ib_unitList[443] = 'nina'
    set ib_unitName[443] = "地狱战舰"
    set ib_unitArmor[443] = "large"
    set ib_unitNameGbk[443] = "����ս��"
    set ib_unitList[444] = 'ninc'
    set ib_unitName[444] = "地狱火机关人"
    set ib_unitArmor[444] = "large"
    set ib_unitNameGbk[444] = "�����������"
    set ib_unitList[445] = 'ninf'
    set ib_unitName[445] = "地狱火"
    set ib_unitArmor[445] = "large"
    set ib_unitNameGbk[445] = "������"
    set ib_unitList[446] = 'ninm'
    set ib_unitName[446] = "地狱火机械人"
    set ib_unitArmor[446] = "large"
    set ib_unitNameGbk[446] = "�������е��"
    set ib_unitList[447] = 'nitb'
    set ib_unitName[447] = "冰之宝盒"
    set ib_unitArmor[447] = "fort"
    set ib_unitNameGbk[447] = "��֮����"
    set ib_unitList[448] = 'nith'
    set ib_unitName[448] = "冰魔高级牧师"
    set ib_unitArmor[448] = "medium"
    set ib_unitNameGbk[448] = "��ħ�߼���ʦ"
    set ib_unitList[449] = 'nitp'
    set ib_unitName[449] = "冰魔牧师"
    set ib_unitArmor[449] = "large"
    set ib_unitNameGbk[449] = "��ħ��ʦ"
    set ib_unitList[450] = 'nitr'
    set ib_unitName[450] = "冰之巨魔"
    set ib_unitArmor[450] = "large"
    set ib_unitNameGbk[450] = "��֮��ħ"
    set ib_unitList[451] = 'nits'
    set ib_unitName[451] = "冰魔狂战士"
    set ib_unitArmor[451] = "medium"
    set ib_unitNameGbk[451] = "��ħ��սʿ"
    set ib_unitList[452] = 'nitt'
    set ib_unitName[452] = "冰魔猎手"
    set ib_unitArmor[452] = "medium"
    set ib_unitNameGbk[452] = "��ħ����"
    set ib_unitList[453] = 'nitw'
    set ib_unitName[453] = "冰魔首领"
    set ib_unitArmor[453] = "large"
    set ib_unitNameGbk[453] = "��ħ����"
    set ib_unitList[454] = 'njg1'
    set ib_unitName[454] = "丛林漫步者"
    set ib_unitArmor[454] = "large"
    set ib_unitNameGbk[454] = "����������"
    set ib_unitList[455] = 'njga'
    set ib_unitName[455] = "丛林漫步者长老"
    set ib_unitArmor[455] = "large"
    set ib_unitNameGbk[455] = "���������߳���"
    set ib_unitList[456] = 'njgb'
    set ib_unitName[456] = "怒之丛林漫步者"
    set ib_unitArmor[456] = "large"
    set ib_unitNameGbk[456] = "ŭ֮����������"
    set ib_unitList[457] = 'njks'
    set ib_unitName[457] = "监狱小卒"
    set ib_unitArmor[457] = "large"
    set ib_unitNameGbk[457] = "����С��"
    set ib_unitList[458] = 'nkob'
    set ib_unitName[458] = "狗头人"
    set ib_unitArmor[458] = "large"
    set ib_unitNameGbk[458] = "��ͷ��"
    set ib_unitList[459] = 'nkog'
    set ib_unitName[459] = "狗头人占卜者"
    set ib_unitArmor[459] = "medium"
    set ib_unitNameGbk[459] = "��ͷ��ռ����"
    set ib_unitList[460] = 'nkol'
    set ib_unitName[460] = "狗头人首领"
    set ib_unitArmor[460] = "large"
    set ib_unitNameGbk[460] = "��ͷ������"
    set ib_unitList[461] = 'nkot'
    set ib_unitName[461] = "地穴狗头人"
    set ib_unitArmor[461] = "medium"
    set ib_unitNameGbk[461] = "��Ѩ��ͷ��"
    set ib_unitList[462] = 'nlds'
    set ib_unitName[462] = "马库拉先知"
    set ib_unitArmor[462] = "medium"
    set ib_unitNameGbk[462] = "��������֪"
    set ib_unitList[463] = 'nlkl'
    set ib_unitName[463] = "马库拉潮汐领主"
    set ib_unitArmor[463] = "large"
    set ib_unitNameGbk[463] = "��������ϫ����"
    set ib_unitList[464] = 'nlpd'
    set ib_unitName[464] = "马库拉池人"
    set ib_unitArmor[464] = "large"
    set ib_unitNameGbk[464] = "����������"
    set ib_unitList[465] = 'nlpr'
    set ib_unitName[465] = "巨虾"
    set ib_unitArmor[465] = "large"
    set ib_unitNameGbk[465] = "��Ϻ"
    set ib_unitList[466] = 'nlps'
    set ib_unitName[466] = "召唤出来的巨虾"
    set ib_unitArmor[466] = "large"
    set ib_unitNameGbk[466] = "�ٻ������ľ�Ϻ"
    set ib_unitList[467] = 'nlrv'
    set ib_unitName[467] = "深渊领主幽灵"
    set ib_unitArmor[467] = "large"
    set ib_unitNameGbk[467] = "��Ԩ��������"
    set ib_unitList[468] = 'nlsn'
    set ib_unitName[468] = "马库拉甲鱼"
    set ib_unitArmor[468] = "large"
    set ib_unitNameGbk[468] = "����������"
    set ib_unitList[469] = 'nltc'
    set ib_unitName[469] = "马库拉潮汐召唤者"
    set ib_unitArmor[469] = "medium"
    set ib_unitNameGbk[469] = "��������ϫ�ٻ���"
    set ib_unitList[470] = 'nltl'
    set ib_unitName[470] = "闪电蜥蜴"
    set ib_unitArmor[470] = "large"
    set ib_unitNameGbk[470] = "��������"
    set ib_unitList[471] = 'nlur'
    set ib_unitName[471] = "怪兽诱捕守卫"
    set ib_unitArmor[471] = "medium"
    set ib_unitNameGbk[471] = "�����ղ�����"
    set ib_unitList[472] = 'nlv1'
    set ib_unitName[472] = "炎魔"
    set ib_unitArmor[472] = "large"
    set ib_unitNameGbk[472] = "��ħ"
    set ib_unitList[473] = 'nlv2'
    set ib_unitName[473] = "炎魔"
    set ib_unitArmor[473] = "large"
    set ib_unitNameGbk[473] = "��ħ"
    set ib_unitList[474] = 'nlv3'
    set ib_unitName[474] = "炎魔"
    set ib_unitArmor[474] = "large"
    set ib_unitNameGbk[474] = "��ħ"
    set ib_unitList[475] = 'nmam'
    set ib_unitName[475] = "猛犸"
    set ib_unitArmor[475] = "large"
    set ib_unitNameGbk[475] = "����"
    set ib_unitList[476] = 'nmbg'
    set ib_unitName[476] = "穆格尔血女巫"
    set ib_unitArmor[476] = "medium"
    set ib_unitNameGbk[476] = "�¸��ѪŮ��"
    set ib_unitList[477] = 'nmcf'
    set ib_unitName[477] = "穆格尔岩人"
    set ib_unitArmor[477] = "large"
    set ib_unitNameGbk[477] = "�¸������"
    set ib_unitList[478] = 'nmdm'
    set ib_unitName[478] = "麦迪文"
    set ib_unitArmor[478] = "large"
    set ib_unitNameGbk[478] = "�����"
    set ib_unitList[479] = 'nmdr'
    set ib_unitName[479] = "恐怖猛犸"
    set ib_unitArmor[479] = "large"
    set ib_unitNameGbk[479] = "�ֲ�����"
endfunction
function IB_UnitFill6 takes nothing returns nothing
    set ib_unitList[480] = 'nmed'
    set ib_unitName[480] = "麦迪文"
    set ib_unitArmor[480] = "large"
    set ib_unitNameGbk[480] = "�����"
    set ib_unitList[481] = 'nmer'
    set ib_unitName[481] = "雇佣兵营地"
    set ib_unitArmor[481] = "fort"
    set ib_unitNameGbk[481] = "��Ӷ��Ӫ��"
    set ib_unitList[482] = 'nmfs'
    set ib_unitName[482] = "两栖食肉者"
    set ib_unitArmor[482] = "large"
    set ib_unitNameGbk[482] = "����ʳ����"
    set ib_unitList[483] = 'nmg0'
    set ib_unitName[483] = "穆格尔小屋"
    set ib_unitArmor[483] = "fort"
    set ib_unitNameGbk[483] = "�¸��С��"
    set ib_unitList[484] = 'nmg1'
    set ib_unitName[484] = "穆格尔小屋"
    set ib_unitArmor[484] = "fort"
    set ib_unitNameGbk[484] = "�¸��С��"
    set ib_unitList[485] = 'nmgd'
    set ib_unitName[485] = "玛格娜托破坏者"
    set ib_unitArmor[485] = "large"
    set ib_unitNameGbk[485] = "��������ƻ���"
    set ib_unitList[486] = 'nmgr'
    set ib_unitName[486] = "玛格娜托撕裂者"
    set ib_unitArmor[486] = "large"
    set ib_unitNameGbk[486] = "�������˺����"
    set ib_unitList[487] = 'nmgv'
    set ib_unitName[487] = "魔法宝箱"
    set ib_unitArmor[487] = "fort"
    set ib_unitNameGbk[487] = "ħ������"
    set ib_unitList[488] = 'nmgw'
    set ib_unitName[488] = "玛格娜托战士"
    set ib_unitArmor[488] = "large"
    set ib_unitNameGbk[488] = "�������սʿ"
    set ib_unitList[489] = 'nmh0'
    set ib_unitName[489] = "两栖鱼人小屋"
    set ib_unitArmor[489] = "fort"
    set ib_unitNameGbk[489] = "��������С��"
    set ib_unitList[490] = 'nmh1'
    set ib_unitName[490] = "两栖鱼人小屋"
    set ib_unitArmor[490] = "fort"
    set ib_unitNameGbk[490] = "��������С��"
    set ib_unitList[491] = 'nmit'
    set ib_unitName[491] = "冰牙猛犸"
    set ib_unitArmor[491] = "large"
    set ib_unitNameGbk[491] = "��������"
    set ib_unitList[492] = 'nmmu'
    set ib_unitName[492] = "变异两栖人"
    set ib_unitArmor[492] = "large"
    set ib_unitNameGbk[492] = "����������"
    set ib_unitList[493] = 'nmoo'
    set ib_unitName[493] = "魔法之泉"
    set ib_unitArmor[493] = "fort"
    set ib_unitNameGbk[493] = "ħ��֮Ȫ"
    set ib_unitList[494] = 'nmpe'
    set ib_unitName[494] = "穆格尔奴隶"
    set ib_unitArmor[494] = "none"
    set ib_unitNameGbk[494] = "�¸��ū��"
    set ib_unitList[495] = 'nmpg'
    set ib_unitName[495] = "两栖苦难者"
    set ib_unitArmor[495] = "large"
    set ib_unitNameGbk[495] = "���ܿ�����"
    set ib_unitList[496] = 'nmr0'
    set ib_unitName[496] = "雇佣兵营地"
    set ib_unitArmor[496] = "fort"
    set ib_unitNameGbk[496] = "��Ӷ��Ӫ��"
    set ib_unitList[497] = 'nmr2'
    set ib_unitName[497] = "雇佣兵营地"
    set ib_unitArmor[497] = "fort"
    set ib_unitNameGbk[497] = "��Ӷ��Ӫ��"
    set ib_unitList[498] = 'nmr3'
    set ib_unitName[498] = "雇佣兵营地"
    set ib_unitArmor[498] = "fort"
    set ib_unitNameGbk[498] = "��Ӷ��Ӫ��"
    set ib_unitList[499] = 'nmr4'
    set ib_unitName[499] = "雇佣兵营地"
    set ib_unitArmor[499] = "fort"
    set ib_unitNameGbk[499] = "��Ӷ��Ӫ��"
    set ib_unitList[500] = 'nmr5'
    set ib_unitName[500] = "雇佣兵营地"
    set ib_unitArmor[500] = "fort"
    set ib_unitNameGbk[500] = "��Ӷ��Ӫ��"
    set ib_unitList[501] = 'nmr6'
    set ib_unitName[501] = "雇佣兵营地"
    set ib_unitArmor[501] = "fort"
    set ib_unitNameGbk[501] = "��Ӷ��Ӫ��"
    set ib_unitList[502] = 'nmr7'
    set ib_unitName[502] = "雇佣兵营地"
    set ib_unitArmor[502] = "fort"
    set ib_unitNameGbk[502] = "��Ӷ��Ӫ��"
    set ib_unitList[503] = 'nmr8'
    set ib_unitName[503] = "雇佣兵营地"
    set ib_unitArmor[503] = "fort"
    set ib_unitNameGbk[503] = "��Ӷ��Ӫ��"
    set ib_unitList[504] = 'nmr9'
    set ib_unitName[504] = "雇佣兵营地"
    set ib_unitArmor[504] = "fort"
    set ib_unitNameGbk[504] = "��Ӷ��Ӫ��"
    set ib_unitList[505] = 'nmra'
    set ib_unitName[505] = "雇佣兵营地"
    set ib_unitArmor[505] = "fort"
    set ib_unitNameGbk[505] = "��Ӷ��Ӫ��"
    set ib_unitList[506] = 'nmrb'
    set ib_unitName[506] = "雇佣兵营地"
    set ib_unitArmor[506] = "fort"
    set ib_unitNameGbk[506] = "��Ӷ��Ӫ��"
    set ib_unitList[507] = 'nmrc'
    set ib_unitName[507] = "雇佣兵营地"
    set ib_unitArmor[507] = "fort"
    set ib_unitNameGbk[507] = "��Ӷ��Ӫ��"
    set ib_unitList[508] = 'nmrd'
    set ib_unitName[508] = "雇佣兵营地"
    set ib_unitArmor[508] = "fort"
    set ib_unitNameGbk[508] = "��Ӷ��Ӫ��"
    set ib_unitList[509] = 'nmre'
    set ib_unitName[509] = "雇佣兵营地"
    set ib_unitArmor[509] = "fort"
    set ib_unitNameGbk[509] = "��Ӷ��Ӫ��"
    set ib_unitList[510] = 'nmrf'
    set ib_unitName[510] = "雇佣兵营地"
    set ib_unitArmor[510] = "fort"
    set ib_unitNameGbk[510] = "��Ӷ��Ӫ��"
    set ib_unitList[511] = 'nmrk'
    set ib_unitName[511] = "市场"
    set ib_unitArmor[511] = "fort"
    set ib_unitNameGbk[511] = "�г�"
    set ib_unitList[512] = 'nmrl'
    set ib_unitName[512] = "两栖追随者"
    set ib_unitArmor[512] = "large"
    set ib_unitNameGbk[512] = "����׷����"
    set ib_unitList[513] = 'nmrm'
    set ib_unitName[513] = "两栖夜行者"
    set ib_unitArmor[513] = "large"
    set ib_unitNameGbk[513] = "����ҹ����"
    set ib_unitList[514] = 'nmrr'
    set ib_unitName[514] = "两栖人猎手"
    set ib_unitArmor[514] = "large"
    set ib_unitNameGbk[514] = "����������"
    set ib_unitList[515] = 'nmrv'
    set ib_unitName[515] = "穆格尔掠夺者"
    set ib_unitArmor[515] = "large"
    set ib_unitNameGbk[515] = "�¸���Ӷ���"
    set ib_unitList[516] = 'nmsc'
    set ib_unitName[516] = "穆格尔影子法师"
    set ib_unitArmor[516] = "large"
    set ib_unitNameGbk[516] = "�¸��Ӱ�ӷ�ʦ"
    set ib_unitList[517] = 'nmsh'
    set ib_unitName[517] = "米纱"
    set ib_unitArmor[517] = "large"
    set ib_unitNameGbk[517] = "��ɴ"
    set ib_unitList[518] = 'nmsn'
    set ib_unitName[518] = "穆格尔猎人"
    set ib_unitArmor[518] = "medium"
    set ib_unitNameGbk[518] = "�¸������"
    set ib_unitList[519] = 'nmtw'
    set ib_unitName[519] = "穆格尔潮汐战士"
    set ib_unitArmor[519] = "large"
    set ib_unitNameGbk[519] = "�¸����ϫսʿ"
    set ib_unitList[520] = 'nmyr'
    set ib_unitName[520] = "娜迦暴徒"
    set ib_unitArmor[520] = "large"
    set ib_unitNameGbk[520] = "���ȱ�ͽ"
    set ib_unitList[521] = 'nmys'
    set ib_unitName[521] = "潜水的娜迦暴徒"
    set ib_unitArmor[521] = "large"
    set ib_unitNameGbk[521] = "Ǳˮ�����ȱ�ͽ"
    set ib_unitList[522] = 'nnad'
    set ib_unitName[522] = "深渊祭坛"
    set ib_unitArmor[522] = "fort"
    set ib_unitNameGbk[522] = "��Ԩ��̳"
    set ib_unitList[523] = 'nndk'
    set ib_unitName[523] = "耐瑟蜉蝣"
    set ib_unitArmor[523] = "large"
    set ib_unitNameGbk[523] = "��ɪ����"
    set ib_unitList[524] = 'nndr'
    set ib_unitName[524] = "耐瑟龙"
    set ib_unitArmor[524] = "large"
    set ib_unitNameGbk[524] = "��ɪ��"
    set ib_unitList[525] = 'nnfm'
    set ib_unitName[525] = "珊瑚礁"
    set ib_unitArmor[525] = "fort"
    set ib_unitNameGbk[525] = "ɺ����"
    set ib_unitList[526] = 'nnht'
    set ib_unitName[526] = "耐瑟幼龙"
    set ib_unitArmor[526] = "large"
    set ib_unitNameGbk[526] = "��ɪ����"
    set ib_unitList[527] = 'nnmg'
    set ib_unitName[527] = "穆格尔掠夺者"
    set ib_unitArmor[527] = "large"
    set ib_unitNameGbk[527] = "�¸���Ӷ���"
    set ib_unitList[528] = 'nnrg'
    set ib_unitName[528] = "娜迦皇家卫兵"
    set ib_unitArmor[528] = "large"
    set ib_unitNameGbk[528] = "���Ȼʼ�����"
    set ib_unitList[529] = 'nnrs'
    set ib_unitName[529] = "潜水的娜迦皇家卫兵"
    set ib_unitArmor[529] = "large"
    set ib_unitNameGbk[529] = "Ǳˮ�����Ȼʼ�����"
    set ib_unitList[530] = 'nnsa'
    set ib_unitName[530] = "艾萨拉女王神殿"
    set ib_unitArmor[530] = "fort"
    set ib_unitNameGbk[530] = "������Ů�����"
    set ib_unitList[531] = 'nnsg'
    set ib_unitName[531] = "产卵之地"
    set ib_unitArmor[531] = "fort"
    set ib_unitNameGbk[531] = "����֮��"
    set ib_unitList[532] = 'nnsu'
    set ib_unitName[532] = "召唤者"
    set ib_unitArmor[532] = "none"
    set ib_unitNameGbk[532] = "�ٻ���"
    set ib_unitList[533] = 'nnsw'
    set ib_unitName[533] = "娜迦海妖"
    set ib_unitArmor[533] = "none"
    set ib_unitNameGbk[533] = "���Ⱥ���"
    set ib_unitList[534] = 'nntg'
    set ib_unitName[534] = "守护者"
    set ib_unitArmor[534] = "fort"
    set ib_unitNameGbk[534] = "�ػ���"
    set ib_unitList[535] = 'nntt'
    set ib_unitName[535] = "潮汐神庙"
    set ib_unitArmor[535] = "fort"
    set ib_unitNameGbk[535] = "��ϫ����"
    set ib_unitList[536] = 'nnwa'
    set ib_unitName[536] = "蛛网怪战士"
    set ib_unitArmor[536] = "large"
    set ib_unitNameGbk[536] = "������սʿ"
    set ib_unitList[537] = 'nnwl'
    set ib_unitName[537] = "蛛网怪织网者"
    set ib_unitArmor[537] = "large"
    set ib_unitNameGbk[537] = "������֯����"
    set ib_unitList[538] = 'nnwq'
    set ib_unitName[538] = "蛛网怪女皇"
    set ib_unitArmor[538] = "large"
    set ib_unitNameGbk[538] = "������Ů��"
    set ib_unitList[539] = 'nnwr'
    set ib_unitName[539] = "蛛网怪预言者"
    set ib_unitArmor[539] = "large"
    set ib_unitNameGbk[539] = "������Ԥ����"
    set ib_unitList[540] = 'nnws'
    set ib_unitName[540] = "蛛网怪首领"
    set ib_unitArmor[540] = "large"
    set ib_unitNameGbk[540] = "����������"
    set ib_unitList[541] = 'nnzg'
    set ib_unitName[541] = "通灵塔"
    set ib_unitArmor[541] = "fort"
    set ib_unitNameGbk[541] = "ͨ����"
    set ib_unitList[542] = 'noga'
    set ib_unitName[542] = "石槌酋长"
    set ib_unitArmor[542] = "large"
    set ib_unitNameGbk[542] = "ʯ�����"
    set ib_unitList[543] = 'nogl'
    set ib_unitName[543] = "食人鬼首领"
    set ib_unitArmor[543] = "large"
    set ib_unitNameGbk[543] = "ʳ�˹�����"
    set ib_unitList[544] = 'nogm'
    set ib_unitName[544] = "食人鬼拳手"
    set ib_unitArmor[544] = "large"
    set ib_unitNameGbk[544] = "ʳ�˹�ȭ��"
    set ib_unitList[545] = 'nogn'
    set ib_unitName[545] = "石槌法师"
    set ib_unitArmor[545] = "large"
    set ib_unitNameGbk[545] = "ʯ鳷�ʦ"
    set ib_unitList[546] = 'nogo'
    set ib_unitName[546] = "石槌食人魔"
    set ib_unitArmor[546] = "large"
    set ib_unitNameGbk[546] = "ʯ�ʳ��ħ"
    set ib_unitList[547] = 'nogr'
    set ib_unitName[547] = "食人鬼战士"
    set ib_unitArmor[547] = "large"
    set ib_unitNameGbk[547] = "ʳ�˹�սʿ"
    set ib_unitList[548] = 'nomg'
    set ib_unitName[548] = "食人鬼魔法师"
    set ib_unitArmor[548] = "large"
    set ib_unitNameGbk[548] = "ʳ�˹�ħ��ʦ"
    set ib_unitList[549] = 'now2'
    set ib_unitName[549] = "猫头鹰侦察者"
    set ib_unitArmor[549] = "medium"
    set ib_unitNameGbk[549] = "èͷӥ�����"
    set ib_unitList[550] = 'now3'
    set ib_unitName[550] = "猫头鹰侦察者"
    set ib_unitArmor[550] = "medium"
    set ib_unitNameGbk[550] = "èͷӥ�����"
    set ib_unitList[551] = 'nowb'
    set ib_unitName[551] = "迅猛野兽"
    set ib_unitArmor[551] = "large"
    set ib_unitNameGbk[551] = "Ѹ��Ұ��"
    set ib_unitList[552] = 'nowe'
    set ib_unitName[552] = "暴怒野兽"
    set ib_unitArmor[552] = "large"
    set ib_unitNameGbk[552] = "��ŭҰ��"
    set ib_unitList[553] = 'nowk'
    set ib_unitName[553] = "狂性野兽"
    set ib_unitArmor[553] = "large"
    set ib_unitNameGbk[553] = "����Ұ��"
    set ib_unitList[554] = 'nowl'
    set ib_unitName[554] = "猫头鹰侦察者"
    set ib_unitArmor[554] = "medium"
    set ib_unitNameGbk[554] = "èͷӥ�����"
    set ib_unitList[555] = 'npfl'
    set ib_unitName[555] = "狂暴野兽"
    set ib_unitArmor[555] = "large"
    set ib_unitNameGbk[555] = "��Ұ��"
    set ib_unitList[556] = 'npfm'
    set ib_unitName[556] = "狂暴洗劫者"
    set ib_unitArmor[556] = "large"
    set ib_unitNameGbk[556] = "��ϴ����"
    set ib_unitList[557] = 'npgf'
    set ib_unitName[557] = "猪圈农场"
    set ib_unitArmor[557] = "fort"
    set ib_unitNameGbk[557] = "��Ȧũ��"
    set ib_unitList[558] = 'npgr'
    set ib_unitName[558] = "能量产生器"
    set ib_unitArmor[558] = "fort"
    set ib_unitNameGbk[558] = "����������"
    set ib_unitList[559] = 'npig'
    set ib_unitName[559] = "野猪"
    set ib_unitArmor[559] = "medium"
    set ib_unitNameGbk[559] = "Ұ��"
endfunction
function IB_UnitFill7 takes nothing returns nothing
    set ib_unitList[560] = 'nplb'
    set ib_unitName[560] = "北极熊"
    set ib_unitArmor[560] = "large"
    set ib_unitNameGbk[560] = "������"
    set ib_unitList[561] = 'nplg'
    set ib_unitName[561] = "巨型北极熊"
    set ib_unitArmor[561] = "large"
    set ib_unitNameGbk[561] = "���ͱ�����"
    set ib_unitList[562] = 'npn1'
    set ib_unitName[562] = "火焰"
    set ib_unitArmor[562] = "large"
    set ib_unitNameGbk[562] = "����"
    set ib_unitList[563] = 'npn2'
    set ib_unitName[563] = "风暴"
    set ib_unitArmor[563] = "large"
    set ib_unitNameGbk[563] = "�籩"
    set ib_unitList[564] = 'npn3'
    set ib_unitName[564] = "大地"
    set ib_unitArmor[564] = "large"
    set ib_unitNameGbk[564] = "���"
    set ib_unitList[565] = 'npn4'
    set ib_unitName[565] = "火之熊猫战士"
    set ib_unitArmor[565] = "large"
    set ib_unitNameGbk[565] = "��֮��èսʿ"
    set ib_unitList[566] = 'npn5'
    set ib_unitName[566] = "风之熊猫战士"
    set ib_unitArmor[566] = "large"
    set ib_unitNameGbk[566] = "��֮��èսʿ"
    set ib_unitList[567] = 'npn6'
    set ib_unitName[567] = "地之熊猫战士"
    set ib_unitArmor[567] = "large"
    set ib_unitNameGbk[567] = "��֮��èսʿ"
    set ib_unitList[568] = 'npng'
    set ib_unitName[568] = "企鹅"
    set ib_unitArmor[568] = "medium"
    set ib_unitNameGbk[568] = "���"
    set ib_unitList[569] = 'npnw'
    set ib_unitName[569] = "企鹅"
    set ib_unitArmor[569] = "medium"
    set ib_unitNameGbk[569] = "���"
    set ib_unitList[570] = 'nqb1'
    set ib_unitName[570] = "豪猪"
    set ib_unitArmor[570] = "medium"
    set ib_unitNameGbk[570] = "����"
    set ib_unitList[571] = 'nqb2'
    set ib_unitName[571] = "凶恶豪猪"
    set ib_unitArmor[571] = "medium"
    set ib_unitNameGbk[571] = "�׶����"
    set ib_unitList[572] = 'nqb3'
    set ib_unitName[572] = "影子豪猪"
    set ib_unitArmor[572] = "medium"
    set ib_unitNameGbk[572] = "Ӱ�Ӻ���"
    set ib_unitList[573] = 'nqb4'
    set ib_unitName[573] = "狂暴豪猪"
    set ib_unitArmor[573] = "medium"
    set ib_unitNameGbk[573] = "�񱩺���"
    set ib_unitList[574] = 'nqbh'
    set ib_unitName[574] = "豪猪猎手"
    set ib_unitArmor[574] = "medium"
    set ib_unitNameGbk[574] = "��������"
    set ib_unitList[575] = 'nrac'
    set ib_unitName[575] = "浣熊"
    set ib_unitArmor[575] = "medium"
    set ib_unitNameGbk[575] = "���"
    set ib_unitList[576] = 'nrat'
    set ib_unitName[576] = "老鼠"
    set ib_unitArmor[576] = "medium"
    set ib_unitNameGbk[576] = "����"
    set ib_unitList[577] = 'nrdk'
    set ib_unitName[577] = "红幼龙"
    set ib_unitArmor[577] = "small"
    set ib_unitNameGbk[577] = "������"
    set ib_unitList[578] = 'nrdr'
    set ib_unitName[578] = "红蜉蝣"
    set ib_unitArmor[578] = "large"
    set ib_unitNameGbk[578] = "������"
    set ib_unitList[579] = 'nrel'
    set ib_unitName[579] = "暗礁元素"
    set ib_unitArmor[579] = "medium"
    set ib_unitNameGbk[579] = "����Ԫ��"
    set ib_unitList[580] = 'nrog'
    set ib_unitName[580] = "流氓"
    set ib_unitArmor[580] = "large"
    set ib_unitNameGbk[580] = "��å"
    set ib_unitList[581] = 'nrvd'
    set ib_unitName[581] = "死亡幽魂"
    set ib_unitArmor[581] = "large"
    set ib_unitNameGbk[581] = "�����Ļ�"
    set ib_unitList[582] = 'nrvf'
    set ib_unitName[582] = "火焰幽魂"
    set ib_unitArmor[582] = "large"
    set ib_unitNameGbk[582] = "�����Ļ�"
    set ib_unitList[583] = 'nrvi'
    set ib_unitName[583] = "冰之幽魂"
    set ib_unitArmor[583] = "large"
    set ib_unitNameGbk[583] = "��֮�Ļ�"
    set ib_unitList[584] = 'nrvl'
    set ib_unitName[584] = "闪电幽魂"
    set ib_unitArmor[584] = "medium"
    set ib_unitNameGbk[584] = "�����Ļ�"
    set ib_unitList[585] = 'nrvs'
    set ib_unitName[585] = "霜冻幽魂"
    set ib_unitArmor[585] = "large"
    set ib_unitNameGbk[585] = "˪���Ļ�"
    set ib_unitList[586] = 'nrwm'
    set ib_unitName[586] = "红龙"
    set ib_unitArmor[586] = "large"
    set ib_unitNameGbk[586] = "����"
    set ib_unitList[587] = 'nrzb'
    set ib_unitName[587] = "尖毛兽野蛮人"
    set ib_unitArmor[587] = "large"
    set ib_unitNameGbk[587] = "��ë��Ұ����"
    set ib_unitList[588] = 'nrzg'
    set ib_unitName[588] = "尖毛兽酋长"
    set ib_unitArmor[588] = "large"
    set ib_unitNameGbk[588] = "��ë������"
    set ib_unitList[589] = 'nrzm'
    set ib_unitName[589] = "尖毛兽医生"
    set ib_unitArmor[589] = "large"
    set ib_unitNameGbk[589] = "��ë��ҽ��"
    set ib_unitList[590] = 'nrzs'
    set ib_unitName[590] = "尖毛兽侦察兵"
    set ib_unitArmor[590] = "large"
    set ib_unitNameGbk[590] = "��ë������"
    set ib_unitList[591] = 'nrzt'
    set ib_unitName[591] = "豪猪"
    set ib_unitArmor[591] = "large"
    set ib_unitNameGbk[591] = "����"
    set ib_unitList[592] = 'nsat'
    set ib_unitName[592] = "赛特斯之魔法师"
    set ib_unitArmor[592] = "large"
    set ib_unitNameGbk[592] = "����˹֮ħ��ʦ"
    set ib_unitList[593] = 'nsbm'
    set ib_unitName[593] = "血浴之母"
    set ib_unitArmor[593] = "large"
    set ib_unitNameGbk[593] = "Ѫԡ֮ĸ"
    set ib_unitList[594] = 'nsbs'
    set ib_unitName[594] = "潜水的飞龙"
    set ib_unitArmor[594] = "medium"
    set ib_unitNameGbk[594] = "Ǳˮ�ķ���"
    set ib_unitList[595] = 'nsc2'
    set ib_unitName[595] = "蜘蛛螃蟹肢体撕裂者"
    set ib_unitArmor[595] = "large"
    set ib_unitNameGbk[595] = "֩���з֫��˺����"
    set ib_unitList[596] = 'nsc3'
    set ib_unitName[596] = "蜘蛛螃蟹巨兽"
    set ib_unitArmor[596] = "large"
    set ib_unitNameGbk[596] = "֩���з����"
    set ib_unitList[597] = 'nsca'
    set ib_unitName[597] = "骷髅弓箭手"
    set ib_unitArmor[597] = "large"
    set ib_unitNameGbk[597] = "���ù�����"
    set ib_unitList[598] = 'nscb'
    set ib_unitName[598] = "蜘蛛螃蟹"
    set ib_unitArmor[598] = "large"
    set ib_unitNameGbk[598] = "֩���з"
    set ib_unitList[599] = 'nsce'
    set ib_unitName[599] = "骷髅战士"
    set ib_unitArmor[599] = "large"
    set ib_unitNameGbk[599] = "����սʿ"
    set ib_unitList[600] = 'nsea'
    set ib_unitName[600] = "海豹"
    set ib_unitArmor[600] = "medium"
    set ib_unitNameGbk[600] = "����"
    set ib_unitList[601] = 'nsel'
    set ib_unitName[601] = "海元素"
    set ib_unitArmor[601] = "medium"
    set ib_unitNameGbk[601] = "��Ԫ��"
    set ib_unitList[602] = 'nser'
    set ib_unitName[602] = "西里诺克斯"
    set ib_unitArmor[602] = "small"
    set ib_unitNameGbk[602] = "����ŵ��˹"
    set ib_unitList[603] = 'nsgb'
    set ib_unitName[603] = "深海巨兽"
    set ib_unitArmor[603] = "large"
    set ib_unitNameGbk[603] = "�����"
    set ib_unitList[604] = 'nsgg'
    set ib_unitName[604] = "攻城傀儡"
    set ib_unitArmor[604] = "large"
    set ib_unitNameGbk[604] = "���ǿ���"
    set ib_unitList[605] = 'nsgh'
    set ib_unitName[605] = "深海巨猎人"
    set ib_unitArmor[605] = "large"
    set ib_unitNameGbk[605] = "�������"
    set ib_unitList[606] = 'nsgn'
    set ib_unitName[606] = "海巨人"
    set ib_unitArmor[606] = "large"
    set ib_unitNameGbk[606] = "������"
    set ib_unitList[607] = 'nsgt'
    set ib_unitName[607] = "巨型蜘蛛"
    set ib_unitArmor[607] = "large"
    set ib_unitNameGbk[607] = "����֩��"
    set ib_unitList[608] = 'nsha'
    set ib_unitName[608] = "绵羊"
    set ib_unitArmor[608] = "medium"
    set ib_unitNameGbk[608] = "����"
    set ib_unitList[609] = 'nshe'
    set ib_unitName[609] = "绵羊"
    set ib_unitArmor[609] = "medium"
    set ib_unitNameGbk[609] = "����"
    set ib_unitList[610] = 'nshf'
    set ib_unitName[610] = "乳羊"
    set ib_unitArmor[610] = "medium"
    set ib_unitNameGbk[610] = "����"
    set ib_unitList[611] = 'nshp'
    set ib_unitName[611] = "地精船坞"
    set ib_unitArmor[611] = "fort"
    set ib_unitNameGbk[611] = "�ؾ�����"
    set ib_unitList[612] = 'nshr'
    set ib_unitName[612] = "神殿"
    set ib_unitArmor[612] = "fort"
    set ib_unitNameGbk[612] = "���"
    set ib_unitList[613] = 'nshw'
    set ib_unitName[613] = "绵羊"
    set ib_unitArmor[613] = "medium"
    set ib_unitNameGbk[613] = "����"
    set ib_unitList[614] = 'nska'
    set ib_unitName[614] = "骷髅弓箭手"
    set ib_unitArmor[614] = "large"
    set ib_unitNameGbk[614] = "���ù�����"
    set ib_unitList[615] = 'nske'
    set ib_unitName[615] = "骷髅战士"
    set ib_unitArmor[615] = "large"
    set ib_unitNameGbk[615] = "����սʿ"
    set ib_unitList[616] = 'nskf'
    set ib_unitName[616] = "火焰弓箭手"
    set ib_unitArmor[616] = "large"
    set ib_unitNameGbk[616] = "���湭����"
    set ib_unitList[617] = 'nskg'
    set ib_unitName[617] = "巨型骷髅战士"
    set ib_unitArmor[617] = "large"
    set ib_unitNameGbk[617] = "��������սʿ"
    set ib_unitList[618] = 'nskk'
    set ib_unitName[618] = "小蜥蜴"
    set ib_unitArmor[618] = "medium"
    set ib_unitNameGbk[618] = "С����"
    set ib_unitList[619] = 'nskm'
    set ib_unitName[619] = "骷髅射手"
    set ib_unitArmor[619] = "large"
    set ib_unitNameGbk[619] = "��������"
    set ib_unitList[620] = 'nsko'
    set ib_unitName[620] = "兽族骷髅"
    set ib_unitArmor[620] = "large"
    set ib_unitNameGbk[620] = "��������"
    set ib_unitList[621] = 'nslf'
    set ib_unitName[621] = "淤泥投手"
    set ib_unitArmor[621] = "medium"
    set ib_unitNameGbk[621] = "����Ͷ��"
    set ib_unitList[622] = 'nslh'
    set ib_unitName[622] = "小蜥蜴"
    set ib_unitArmor[622] = "large"
    set ib_unitNameGbk[622] = "С����"
    set ib_unitList[623] = 'nsll'
    set ib_unitName[623] = "蜥蜴领主"
    set ib_unitArmor[623] = "large"
    set ib_unitNameGbk[623] = "��������"
    set ib_unitList[624] = 'nslm'
    set ib_unitName[624] = "淤泥战士"
    set ib_unitArmor[624] = "medium"
    set ib_unitNameGbk[624] = "����սʿ"
    set ib_unitList[625] = 'nsln'
    set ib_unitName[625] = "淤泥怪物"
    set ib_unitArmor[625] = "large"
    set ib_unitNameGbk[625] = "�������"
    set ib_unitList[626] = 'nslr'
    set ib_unitName[626] = "蜥蜴怪物"
    set ib_unitArmor[626] = "large"
    set ib_unitNameGbk[626] = "�������"
    set ib_unitList[627] = 'nslv'
    set ib_unitName[627] = "大型蜥蜴怪物"
    set ib_unitArmor[627] = "large"
    set ib_unitNameGbk[627] = "�����������"
    set ib_unitList[628] = 'nsno'
    set ib_unitName[628] = "雪鹰"
    set ib_unitArmor[628] = "medium"
    set ib_unitNameGbk[628] = "ѩӥ"
    set ib_unitList[629] = 'nsnp'
    set ib_unitName[629] = "飞龙"
    set ib_unitArmor[629] = "medium"
    set ib_unitNameGbk[629] = "����"
    set ib_unitList[630] = 'nsns'
    set ib_unitName[630] = "水奴"
    set ib_unitArmor[630] = "medium"
    set ib_unitNameGbk[630] = "ˮū"
    set ib_unitList[631] = 'nsoc'
    set ib_unitName[631] = "兽族战士骷髅"
    set ib_unitArmor[631] = "large"
    set ib_unitNameGbk[631] = "����սʿ����"
    set ib_unitList[632] = 'nsog'
    set ib_unitName[632] = "兽族步兵骷髅"
    set ib_unitArmor[632] = "large"
    set ib_unitNameGbk[632] = "���岽������"
    set ib_unitList[633] = 'nspb'
    set ib_unitName[633] = "黑蜘蛛"
    set ib_unitArmor[633] = "large"
    set ib_unitNameGbk[633] = "��֩��"
    set ib_unitList[634] = 'nspc'
    set ib_unitName[634] = "支柱"
    set ib_unitArmor[634] = "fort"
    set ib_unitNameGbk[634] = "֧��"
    set ib_unitList[635] = 'nspd'
    set ib_unitName[635] = "小蜘蛛"
    set ib_unitArmor[635] = "medium"
    set ib_unitNameGbk[635] = "С֩��"
    set ib_unitList[636] = 'nspg'
    set ib_unitName[636] = "森林蜘蛛"
    set ib_unitArmor[636] = "large"
    set ib_unitNameGbk[636] = "ɭ��֩��"
    set ib_unitList[637] = 'nspp'
    set ib_unitName[637] = "灵魂之猪"
    set ib_unitArmor[637] = "large"
    set ib_unitNameGbk[637] = "���֮��"
    set ib_unitList[638] = 'nspr'
    set ib_unitName[638] = "蜘蛛"
    set ib_unitArmor[638] = "large"
    set ib_unitNameGbk[638] = "֩��"
    set ib_unitList[639] = 'nsqa'
    set ib_unitName[639] = "古代野人"
    set ib_unitArmor[639] = "large"
    set ib_unitNameGbk[639] = "�Ŵ�Ұ��"
endfunction
function IB_UnitFill8 takes nothing returns nothing
    set ib_unitList[640] = 'nsqe'
    set ib_unitName[640] = "野人长者"
    set ib_unitArmor[640] = "large"
    set ib_unitNameGbk[640] = "Ұ�˳���"
    set ib_unitList[641] = 'nsqo'
    set ib_unitName[641] = "野人神使"
    set ib_unitArmor[641] = "large"
    set ib_unitNameGbk[641] = "Ұ����ʹ"
    set ib_unitList[642] = 'nsqt'
    set ib_unitName[642] = "野人"
    set ib_unitArmor[642] = "large"
    set ib_unitNameGbk[642] = "Ұ��"
    set ib_unitList[643] = 'nsra'
    set ib_unitName[643] = "风暴撕裂者学徒"
    set ib_unitArmor[643] = "medium"
    set ib_unitNameGbk[643] = "�籩˺����ѧͽ"
    set ib_unitList[644] = 'nsrh'
    set ib_unitName[644] = "风暴撕裂者隐士"
    set ib_unitArmor[644] = "medium"
    set ib_unitNameGbk[644] = "�籩˺������ʿ"
    set ib_unitList[645] = 'nsrn'
    set ib_unitName[645] = "风暴撕裂者术士"
    set ib_unitArmor[645] = "large"
    set ib_unitNameGbk[645] = "�籩˺������ʿ"
    set ib_unitList[646] = 'nsrv'
    set ib_unitName[646] = "海之幽灵"
    set ib_unitArmor[646] = "large"
    set ib_unitNameGbk[646] = "��֮����"
    set ib_unitList[647] = 'nsrw'
    set ib_unitName[647] = "风暴撕裂者巫师"
    set ib_unitArmor[647] = "large"
    set ib_unitNameGbk[647] = "�籩˺������ʦ"
    set ib_unitList[648] = 'nssn'
    set ib_unitName[648] = "守望者"
    set ib_unitArmor[648] = "large"
    set ib_unitNameGbk[648] = "������"
    set ib_unitList[649] = 'nssp'
    set ib_unitName[649] = "毒液蜘蛛"
    set ib_unitArmor[649] = "large"
    set ib_unitNameGbk[649] = "��Һ֩��"
    set ib_unitList[650] = 'nsth'
    set ib_unitName[650] = "赛特斯之地狱使者"
    set ib_unitArmor[650] = "large"
    set ib_unitNameGbk[650] = "����˹֮����ʹ��"
    set ib_unitList[651] = 'nstl'
    set ib_unitName[651] = "赛特斯之灵魂盗贼"
    set ib_unitArmor[651] = "large"
    set ib_unitNameGbk[651] = "����˹֮������"
    set ib_unitList[652] = 'nsts'
    set ib_unitName[652] = "赛特斯之黑暗舞者"
    set ib_unitArmor[652] = "medium"
    set ib_unitNameGbk[652] = "����˹֮�ڰ�����"
    set ib_unitList[653] = 'nstw'
    set ib_unitName[653] = "风暴巨龙"
    set ib_unitArmor[653] = "large"
    set ib_unitNameGbk[653] = "�籩����"
    set ib_unitList[654] = 'nsty'
    set ib_unitName[654] = "赛特斯"
    set ib_unitArmor[654] = "large"
    set ib_unitNameGbk[654] = "����˹"
    set ib_unitList[655] = 'nsw1'
    set ib_unitName[655] = "小型灵兽"
    set ib_unitArmor[655] = "large"
    set ib_unitNameGbk[655] = "С������"
    set ib_unitList[656] = 'nsw2'
    set ib_unitName[656] = "灵兽"
    set ib_unitArmor[656] = "large"
    set ib_unitNameGbk[656] = "����"
    set ib_unitList[657] = 'nsw3'
    set ib_unitName[657] = "大型灵兽"
    set ib_unitArmor[657] = "large"
    set ib_unitNameGbk[657] = "��������"
    set ib_unitList[658] = 'ntav'
    set ib_unitName[658] = "小酒馆"
    set ib_unitArmor[658] = "fort"
    set ib_unitNameGbk[658] = "С�ƹ�"
    set ib_unitList[659] = 'nten'
    set ib_unitName[659] = "帐篷"
    set ib_unitArmor[659] = "fort"
    set ib_unitNameGbk[659] = "����"
    set ib_unitList[660] = 'nth0'
    set ib_unitName[660] = "冰之巨魔小屋"
    set ib_unitArmor[660] = "fort"
    set ib_unitNameGbk[660] = "��֮��ħС��"
    set ib_unitList[661] = 'nth1'
    set ib_unitName[661] = "冰之巨魔小屋"
    set ib_unitArmor[661] = "fort"
    set ib_unitNameGbk[661] = "��֮��ħС��"
    set ib_unitList[662] = 'nthl'
    set ib_unitName[662] = "雷霆蜥蜴"
    set ib_unitArmor[662] = "large"
    set ib_unitNameGbk[662] = "��������"
    set ib_unitList[663] = 'nthr'
    set ib_unitName[663] = "萨里法斯"
    set ib_unitArmor[663] = "small"
    set ib_unitNameGbk[663] = "���﷨˹"
    set ib_unitList[664] = 'ntka'
    set ib_unitName[664] = "图斯卡尔枪兵"
    set ib_unitArmor[664] = "large"
    set ib_unitNameGbk[664] = "ͼ˹����ǹ��"
    set ib_unitList[665] = 'ntkc'
    set ib_unitName[665] = "图斯卡尔酋长"
    set ib_unitArmor[665] = "large"
    set ib_unitNameGbk[665] = "ͼ˹��������"
    set ib_unitList[666] = 'ntkf'
    set ib_unitName[666] = "图斯卡尔格斗者"
    set ib_unitArmor[666] = "large"
    set ib_unitNameGbk[666] = "ͼ˹��������"
    set ib_unitList[667] = 'ntkh'
    set ib_unitName[667] = "图斯卡尔巫师"
    set ib_unitArmor[667] = "medium"
    set ib_unitNameGbk[667] = "ͼ˹������ʦ"
    set ib_unitList[668] = 'ntks'
    set ib_unitName[668] = "图斯卡尔男巫"
    set ib_unitArmor[668] = "medium"
    set ib_unitNameGbk[668] = "ͼ˹��������"
    set ib_unitList[669] = 'ntkt'
    set ib_unitName[669] = "图斯卡尔猎人"
    set ib_unitArmor[669] = "medium"
    set ib_unitNameGbk[669] = "ͼ˹��������"
    set ib_unitList[670] = 'ntkw'
    set ib_unitName[670] = "图斯卡尔战士"
    set ib_unitArmor[670] = "large"
    set ib_unitNameGbk[670] = "ͼ˹����սʿ"
    set ib_unitList[671] = 'ntn2'
    set ib_unitName[671] = "帐篷"
    set ib_unitArmor[671] = "fort"
    set ib_unitNameGbk[671] = "����"
    set ib_unitList[672] = 'ntnt'
    set ib_unitName[672] = "牛头人帐篷"
    set ib_unitArmor[672] = "fort"
    set ib_unitNameGbk[672] = "ţͷ������"
    set ib_unitList[673] = 'ntor'
    set ib_unitName[673] = "龙卷风"
    set ib_unitArmor[673] = "large"
    set ib_unitNameGbk[673] = "������"
    set ib_unitList[674] = 'ntrd'
    set ib_unitName[674] = "龙龟"
    set ib_unitArmor[674] = "large"
    set ib_unitNameGbk[674] = "����"
    set ib_unitList[675] = 'ntrg'
    set ib_unitName[675] = "大海龟"
    set ib_unitArmor[675] = "large"
    set ib_unitNameGbk[675] = "�󺣹�"
    set ib_unitList[676] = 'ntrh'
    set ib_unitName[676] = "小海龟"
    set ib_unitArmor[676] = "medium"
    set ib_unitNameGbk[676] = "С����"
    set ib_unitList[677] = 'ntrs'
    set ib_unitName[677] = "海龟"
    set ib_unitArmor[677] = "large"
    set ib_unitNameGbk[677] = "����"
    set ib_unitList[678] = 'ntrt'
    set ib_unitName[678] = "大海龟"
    set ib_unitArmor[678] = "medium"
    set ib_unitNameGbk[678] = "�󺣹�"
    set ib_unitList[679] = 'ntrv'
    set ib_unitName[679] = "潮汐幽灵"
    set ib_unitArmor[679] = "large"
    set ib_unitNameGbk[679] = "��ϫ����"
    set ib_unitList[680] = 'ntt1'
    set ib_unitName[680] = "死亡之塔"
    set ib_unitArmor[680] = "fort"
    set ib_unitNameGbk[680] = "����֮��"
    set ib_unitList[681] = 'ntt2'
    set ib_unitName[681] = "牛头人帐篷"
    set ib_unitArmor[681] = "fort"
    set ib_unitNameGbk[681] = "ţͷ������"
    set ib_unitList[682] = 'ntws'
    set ib_unitName[682] = "水奴"
    set ib_unitArmor[682] = "large"
    set ib_unitNameGbk[682] = "ˮū"
    set ib_unitList[683] = 'ntx2'
    set ib_unitName[683] = "高级死亡之塔"
    set ib_unitArmor[683] = "fort"
    set ib_unitNameGbk[683] = "�߼�����֮��"
    set ib_unitList[684] = 'nubk'
    set ib_unitName[684] = "无敌黑暗猎人"
    set ib_unitArmor[684] = "large"
    set ib_unitNameGbk[684] = "�޵кڰ�����"
    set ib_unitList[685] = 'nubr'
    set ib_unitName[685] = "无敌狂暴者"
    set ib_unitArmor[685] = "large"
    set ib_unitNameGbk[685] = "�޵п���"
    set ib_unitList[686] = 'nubw'
    set ib_unitName[686] = "无敌黑暗舞者"
    set ib_unitArmor[686] = "large"
    set ib_unitNameGbk[686] = "�޵кڰ�����"
    set ib_unitList[687] = 'nvde'
    set ib_unitName[687] = "虚无行者长老"
    set ib_unitArmor[687] = "large"
    set ib_unitNameGbk[687] = "�������߳���"
    set ib_unitList[688] = 'nvdg'
    set ib_unitName[688] = "巨大虚无行者长老"
    set ib_unitArmor[688] = "large"
    set ib_unitNameGbk[688] = "�޴��������߳���"
    set ib_unitList[689] = 'nvdl'
    set ib_unitName[689] = "小型虚无行者"
    set ib_unitArmor[689] = "medium"
    set ib_unitNameGbk[689] = "С����������"
    set ib_unitList[690] = 'nvdw'
    set ib_unitName[690] = "虚无行者"
    set ib_unitArmor[690] = "medium"
    set ib_unitNameGbk[690] = "��������"
    set ib_unitList[691] = 'nvil'
    set ib_unitName[691] = "村民"
    set ib_unitArmor[691] = "medium"
    set ib_unitNameGbk[691] = "����"
    set ib_unitList[692] = 'nvk2'
    set ib_unitName[692] = "小孩"
    set ib_unitArmor[692] = "medium"
    set ib_unitNameGbk[692] = "С��"
    set ib_unitList[693] = 'nvl2'
    set ib_unitName[693] = "村民"
    set ib_unitArmor[693] = "medium"
    set ib_unitNameGbk[693] = "����"
    set ib_unitList[694] = 'nvlk'
    set ib_unitName[694] = "小孩"
    set ib_unitArmor[694] = "medium"
    set ib_unitNameGbk[694] = "С��"
    set ib_unitList[695] = 'nvlw'
    set ib_unitName[695] = "村民"
    set ib_unitArmor[695] = "medium"
    set ib_unitNameGbk[695] = "����"
    set ib_unitList[696] = 'nvr0'
    set ib_unitName[696] = "暗夜精灵族渔村"
    set ib_unitArmor[696] = "fort"
    set ib_unitNameGbk[696] = "��ҹ���������"
    set ib_unitList[697] = 'nvr1'
    set ib_unitName[697] = "暗夜精灵族渔村"
    set ib_unitArmor[697] = "fort"
    set ib_unitNameGbk[697] = "��ҹ���������"
    set ib_unitList[698] = 'nvr2'
    set ib_unitName[698] = "暗夜精灵族渔村"
    set ib_unitArmor[698] = "fort"
    set ib_unitNameGbk[698] = "��ҹ���������"
    set ib_unitList[699] = 'nvul'
    set ib_unitName[699] = "秃鹰"
    set ib_unitArmor[699] = "medium"
    set ib_unitNameGbk[699] = "ͺӥ"
    set ib_unitList[700] = 'nw2w'
    set ib_unitName[700] = "兽族巫师"
    set ib_unitArmor[700] = "large"
    set ib_unitNameGbk[700] = "������ʦ"
    set ib_unitList[701] = 'nwad'
    set ib_unitName[701] = "观察守卫"
    set ib_unitArmor[701] = "medium"
    set ib_unitNameGbk[701] = "�۲�����"
    set ib_unitList[702] = 'nwat'
    set ib_unitName[702] = "岗哨"
    set ib_unitArmor[702] = "large"
    set ib_unitNameGbk[702] = "����"
    set ib_unitList[703] = 'nwc1'
    set ib_unitName[703] = "双足飞龙牢笼"
    set ib_unitArmor[703] = "fort"
    set ib_unitNameGbk[703] = "˫���������"
    set ib_unitList[704] = 'nwc2'
    set ib_unitName[704] = "双足飞龙牢笼"
    set ib_unitArmor[704] = "fort"
    set ib_unitNameGbk[704] = "˫���������"
    set ib_unitList[705] = 'nwe1'
    set ib_unitName[705] = "战鹰"
    set ib_unitArmor[705] = "small"
    set ib_unitNameGbk[705] = "սӥ"
    set ib_unitList[706] = 'nwe2'
    set ib_unitName[706] = "雷霆战鹰"
    set ib_unitArmor[706] = "small"
    set ib_unitNameGbk[706] = "����սӥ"
    set ib_unitList[707] = 'nwe3'
    set ib_unitName[707] = "影子战鹰"
    set ib_unitArmor[707] = "small"
    set ib_unitNameGbk[707] = "Ӱ��սӥ"
    set ib_unitList[708] = 'nwen'
    set ib_unitName[708] = "雪怪"
    set ib_unitArmor[708] = "large"
    set ib_unitNameGbk[708] = "ѩ��"
    set ib_unitList[709] = 'nwgs'
    set ib_unitName[709] = "飞蛇"
    set ib_unitArmor[709] = "small"
    set ib_unitNameGbk[709] = "����"
    set ib_unitList[710] = 'nwgt'
    set ib_unitName[710] = "传送门"
    set ib_unitArmor[710] = "fort"
    set ib_unitNameGbk[710] = "������"
    set ib_unitList[711] = 'nwiz'
    set ib_unitName[711] = "巫师学徒"
    set ib_unitArmor[711] = "medium"
    set ib_unitNameGbk[711] = "��ʦѧͽ"
    set ib_unitList[712] = 'nwld'
    set ib_unitName[712] = "恐怖之狼"
    set ib_unitArmor[712] = "large"
    set ib_unitNameGbk[712] = "�ֲ�֮��"
    set ib_unitList[713] = 'nwlg'
    set ib_unitName[713] = "巨狼"
    set ib_unitArmor[713] = "large"
    set ib_unitNameGbk[713] = "����"
    set ib_unitList[714] = 'nwlt'
    set ib_unitName[714] = "大灰狼"
    set ib_unitArmor[714] = "large"
    set ib_unitNameGbk[714] = "�����"
    set ib_unitList[715] = 'nwna'
    set ib_unitName[715] = "远古雪怪"
    set ib_unitArmor[715] = "large"
    set ib_unitNameGbk[715] = "Զ��ѩ��"
    set ib_unitList[716] = 'nwnr'
    set ib_unitName[716] = "雪怪长者"
    set ib_unitArmor[716] = "large"
    set ib_unitNameGbk[716] = "ѩ�ֳ���"
    set ib_unitList[717] = 'nwns'
    set ib_unitName[717] = "雪怪萨满祭司"
    set ib_unitArmor[717] = "large"
    set ib_unitNameGbk[717] = "ѩ��������˾"
    set ib_unitList[718] = 'nwrg'
    set ib_unitName[718] = "战争傀儡"
    set ib_unitArmor[718] = "large"
    set ib_unitNameGbk[718] = "ս������"
    set ib_unitList[719] = 'nws1'
    set ib_unitName[719] = "龙鹰"
    set ib_unitArmor[719] = "small"
    set ib_unitNameGbk[719] = "��ӥ"
endfunction
function IB_UnitFill9 takes nothing returns nothing
    set ib_unitList[720] = 'nwwd'
    set ib_unitName[720] = "恐怖霜冻之狼"
    set ib_unitArmor[720] = "large"
    set ib_unitNameGbk[720] = "�ֲ�˪��֮��"
    set ib_unitList[721] = 'nwwf'
    set ib_unitName[721] = "霜冻之狼"
    set ib_unitArmor[721] = "large"
    set ib_unitNameGbk[721] = "˪��֮��"
    set ib_unitList[722] = 'nwwg'
    set ib_unitName[722] = "巨型霜冻之狼"
    set ib_unitArmor[722] = "large"
    set ib_unitNameGbk[722] = "����˪��֮��"
    set ib_unitList[723] = 'nwzd'
    set ib_unitName[723] = "黑暗巫师"
    set ib_unitArmor[723] = "large"
    set ib_unitNameGbk[723] = "�ڰ���ʦ"
    set ib_unitList[724] = 'nwzg'
    set ib_unitName[724] = "巫师变节者"
    set ib_unitArmor[724] = "medium"
    set ib_unitNameGbk[724] = "��ʦ�����"
    set ib_unitList[725] = 'nwzr'
    set ib_unitName[725] = "流氓巫师"
    set ib_unitArmor[725] = "medium"
    set ib_unitNameGbk[725] = "��å��ʦ"
    set ib_unitList[726] = 'nzep'
    set ib_unitName[726] = "地精飞艇"
    set ib_unitArmor[726] = "small"
    set ib_unitNameGbk[726] = "�ؾ���ͧ"
    set ib_unitList[727] = 'nzin'
    set ib_unitName[727] = "地区显示"
    set ib_unitArmor[727] = "fort"
    set ib_unitNameGbk[727] = "������ʾ"
    set ib_unitList[728] = 'nzlc'
    set ib_unitName[728] = "巫妖王"
    set ib_unitArmor[728] = "fort"
    set ib_unitNameGbk[728] = "������"
    set ib_unitList[729] = 'nzom'
    set ib_unitName[729] = "僵尸"
    set ib_unitArmor[729] = "medium"
    set ib_unitNameGbk[729] = "��ʬ"
    set ib_unitList[730] = 'oalt'
    set ib_unitName[730] = ""
    set ib_unitArmor[730] = "fort"
    set ib_unitNameGbk[730] = ""
    set ib_unitList[731] = 'obar'
    set ib_unitName[731] = "兵营"
    set ib_unitArmor[731] = "fort"
    set ib_unitNameGbk[731] = "��Ӫ"
    set ib_unitList[732] = 'obea'
    set ib_unitName[732] = "兽栏"
    set ib_unitArmor[732] = "fort"
    set ib_unitNameGbk[732] = "����"
    set ib_unitList[733] = 'obot'
    set ib_unitName[733] = "兽族运输船"
    set ib_unitArmor[733] = "large"
    set ib_unitNameGbk[733] = "�������䴬"
    set ib_unitList[734] = 'ocat'
    set ib_unitName[734] = "粉碎者"
    set ib_unitArmor[734] = "large"
    set ib_unitNameGbk[734] = "������"
    set ib_unitList[735] = 'ocbw'
    set ib_unitName[735] = "邪恶兽族地洞"
    set ib_unitArmor[735] = "large"
    set ib_unitNameGbk[735] = "а������ض�"
    set ib_unitList[736] = 'odes'
    set ib_unitName[736] = "兽族护卫舰"
    set ib_unitArmor[736] = "small"
    set ib_unitNameGbk[736] = "���廤����"
    set ib_unitList[737] = 'odkt'
    set ib_unitName[737] = "德拉克苏尔"
    set ib_unitArmor[737] = "medium"
    set ib_unitNameGbk[737] = "�������ն�"
    set ib_unitList[738] = 'odoc'
    set ib_unitName[738] = "巨魔巫医"
    set ib_unitArmor[738] = "none"
    set ib_unitNameGbk[738] = "��ħ��ҽ"
    set ib_unitList[739] = 'oeye'
    set ib_unitName[739] = "岗哨守卫"
    set ib_unitArmor[739] = "medium"
    set ib_unitNameGbk[739] = "��������"
    set ib_unitList[740] = 'ofor'
    set ib_unitName[740] = "战争磨坊"
    set ib_unitArmor[740] = "fort"
    set ib_unitNameGbk[740] = "ս��ĥ��"
    set ib_unitList[741] = 'ofrt'
    set ib_unitName[741] = "堡垒"
    set ib_unitArmor[741] = "fort"
    set ib_unitNameGbk[741] = "����"
    set ib_unitList[742] = 'ogre'
    set ib_unitName[742] = "大厅"
    set ib_unitArmor[742] = "fort"
    set ib_unitNameGbk[742] = "����"
    set ib_unitList[743] = 'ogrk'
    set ib_unitName[743] = "加索克"
    set ib_unitArmor[743] = "large"
    set ib_unitNameGbk[743] = "������"
    set ib_unitList[744] = 'ogru'
    set ib_unitName[744] = "兽族步兵"
    set ib_unitArmor[744] = "large"
    set ib_unitNameGbk[744] = "���岽��"
    set ib_unitList[745] = 'ohun'
    set ib_unitName[745] = "巨魔猎头者"
    set ib_unitArmor[745] = "medium"
    set ib_unitNameGbk[745] = "��ħ��ͷ��"
    set ib_unitList[746] = 'ohwd'
    set ib_unitName[746] = "治疗守卫"
    set ib_unitArmor[746] = "medium"
    set ib_unitNameGbk[746] = "��������"
    set ib_unitList[747] = 'ojgn'
    set ib_unitName[747] = "兽族魔力战舰"
    set ib_unitArmor[747] = "large"
    set ib_unitNameGbk[747] = "����ħ��ս��"
    set ib_unitList[748] = 'okod'
    set ib_unitName[748] = "科多兽"
    set ib_unitArmor[748] = "none"
    set ib_unitNameGbk[748] = "�ƶ���"
    set ib_unitList[749] = 'omtg'
    set ib_unitName[749] = "马索格"
    set ib_unitArmor[749] = "large"
    set ib_unitNameGbk[749] = "������"
    set ib_unitList[750] = 'onzg'
    set ib_unitName[750] = "那滋盖尔"
    set ib_unitArmor[750] = "medium"
    set ib_unitNameGbk[750] = "���̸Ƕ�"
    set ib_unitList[751] = 'oosc'
    set ib_unitName[751] = "科多兽"
    set ib_unitArmor[751] = "large"
    set ib_unitNameGbk[751] = "�ƶ���"
    set ib_unitList[752] = 'opeo'
    set ib_unitName[752] = "苦工"
    set ib_unitArmor[752] = "medium"
    set ib_unitNameGbk[752] = "�๤"
    set ib_unitList[753] = 'orai'
    set ib_unitName[753] = "掠夺者"
    set ib_unitArmor[753] = "medium"
    set ib_unitNameGbk[753] = "�Ӷ���"
    set ib_unitList[754] = 'oshm'
    set ib_unitName[754] = "萨满祭司"
    set ib_unitArmor[754] = "none"
    set ib_unitNameGbk[754] = "������˾"
    set ib_unitList[755] = 'oshy'
    set ib_unitName[755] = "兽族船坞"
    set ib_unitArmor[755] = "fort"
    set ib_unitNameGbk[755] = "���崬��"
    set ib_unitList[756] = 'osld'
    set ib_unitName[756] = "灵魂归宿"
    set ib_unitArmor[756] = "fort"
    set ib_unitNameGbk[756] = "������"
    set ib_unitList[757] = 'osp1'
    set ib_unitName[757] = "毒蛇守卫"
    set ib_unitArmor[757] = "large"
    set ib_unitNameGbk[757] = "��������"
    set ib_unitList[758] = 'osp2'
    set ib_unitName[758] = "毒蛇守卫"
    set ib_unitArmor[758] = "large"
    set ib_unitNameGbk[758] = "��������"
    set ib_unitList[759] = 'osp3'
    set ib_unitName[759] = "毒蛇守卫"
    set ib_unitArmor[759] = "large"
    set ib_unitNameGbk[759] = "��������"
    set ib_unitList[760] = 'osp4'
    set ib_unitName[760] = "毒蛇守卫"
    set ib_unitArmor[760] = "large"
    set ib_unitNameGbk[760] = "��������"
    set ib_unitList[761] = 'ospm'
    set ib_unitName[761] = "灵魂行者"
    set ib_unitArmor[761] = "none"
    set ib_unitNameGbk[761] = "�������"
    set ib_unitList[762] = 'ospw'
    set ib_unitName[762] = "灵魂行者"
    set ib_unitArmor[762] = "none"
    set ib_unitNameGbk[762] = "�������"
    set ib_unitList[763] = 'ostr'
    set ib_unitName[763] = "要塞"
    set ib_unitArmor[763] = "fort"
    set ib_unitNameGbk[763] = "Ҫ��"
    set ib_unitList[764] = 'osw1'
    set ib_unitName[764] = "幽魂之狼"
    set ib_unitArmor[764] = "large"
    set ib_unitNameGbk[764] = "�Ļ�֮��"
    set ib_unitList[765] = 'osw2'
    set ib_unitName[765] = "恐惧之狼"
    set ib_unitArmor[765] = "large"
    set ib_unitNameGbk[765] = "�־�֮��"
    set ib_unitList[766] = 'osw3'
    set ib_unitName[766] = "阴影之狼"
    set ib_unitArmor[766] = "large"
    set ib_unitNameGbk[766] = "��Ӱ֮��"
    set ib_unitList[767] = 'oswy'
    set ib_unitName[767] = "灵魂飞龙"
    set ib_unitArmor[767] = "small"
    set ib_unitNameGbk[767] = "������"
    set ib_unitList[768] = 'otau'
    set ib_unitName[768] = "牛头人"
    set ib_unitArmor[768] = "large"
    set ib_unitNameGbk[768] = "ţͷ��"
    set ib_unitList[769] = 'otbk'
    set ib_unitName[769] = "巨魔狂暴战士"
    set ib_unitArmor[769] = "medium"
    set ib_unitNameGbk[769] = "��ħ��սʿ"
    set ib_unitList[770] = 'otbr'
    set ib_unitName[770] = "巨魔蝙蝠骑士"
    set ib_unitArmor[770] = "small"
    set ib_unitNameGbk[770] = "��ħ������ʿ"
    set ib_unitList[771] = 'otot'
    set ib_unitName[771] = "静止陷阱"
    set ib_unitArmor[771] = "medium"
    set ib_unitNameGbk[771] = "��ֹ����"
    set ib_unitList[772] = 'otrb'
    set ib_unitName[772] = "兽族地洞"
    set ib_unitArmor[772] = "large"
    set ib_unitNameGbk[772] = "����ض�"
    set ib_unitList[773] = 'otto'
    set ib_unitName[773] = "牛头人图腾"
    set ib_unitArmor[773] = "fort"
    set ib_unitNameGbk[773] = "ţͷ��ͼ��"
    set ib_unitList[774] = 'ovlj'
    set ib_unitName[774] = "沃尔京"
    set ib_unitArmor[774] = "none"
    set ib_unitNameGbk[774] = "�ֶ���"
    set ib_unitList[775] = 'ovln'
    set ib_unitName[775] = "巫毒商店"
    set ib_unitArmor[775] = "fort"
    set ib_unitNameGbk[775] = "�׶��̵�"
    set ib_unitList[776] = 'owar'
    set ib_unitName[776] = "兽族战争首领"
    set ib_unitArmor[776] = "large"
    set ib_unitNameGbk[776] = "����ս������"
    set ib_unitList[777] = 'ownr'
    set ib_unitName[777] = "双足飞龙"
    set ib_unitArmor[777] = "small"
    set ib_unitNameGbk[777] = "˫�����"
    set ib_unitList[778] = 'owtw'
    set ib_unitName[778] = "了望塔"
    set ib_unitArmor[778] = "large"
    set ib_unitNameGbk[778] = "������"
    set ib_unitList[779] = 'owyv'
    set ib_unitName[779] = "风骑士"
    set ib_unitArmor[779] = "small"
    set ib_unitNameGbk[779] = "����ʿ"
    set ib_unitList[780] = 'uabc'
    set ib_unitName[780] = "憎恶"
    set ib_unitArmor[780] = "small"
    set ib_unitNameGbk[780] = "����"
    set ib_unitList[781] = 'uabo'
    set ib_unitName[781] = "憎恶"
    set ib_unitArmor[781] = "large"
    set ib_unitNameGbk[781] = "����"
    set ib_unitList[782] = 'uaco'
    set ib_unitName[782] = "侍僧"
    set ib_unitArmor[782] = "medium"
    set ib_unitNameGbk[782] = "��ɮ"
    set ib_unitList[783] = 'uaod'
    set ib_unitName[783] = "黑暗祭坛"
    set ib_unitArmor[783] = "fort"
    set ib_unitNameGbk[783] = "�ڰ���̳"
    set ib_unitList[784] = 'uarb'
    set ib_unitName[784] = "飞艇"
    set ib_unitArmor[784] = "small"
    set ib_unitNameGbk[784] = "��ͧ"
    set ib_unitList[785] = 'uban'
    set ib_unitName[785] = "女妖"
    set ib_unitArmor[785] = "none"
    set ib_unitNameGbk[785] = "Ů��"
    set ib_unitList[786] = 'ubdd'
    set ib_unitName[786] = "萨皮洛恩"
    set ib_unitArmor[786] = "small"
    set ib_unitNameGbk[786] = "��Ƥ���"
    set ib_unitList[787] = 'ubdr'
    set ib_unitName[787] = "萨皮洛恩"
    set ib_unitArmor[787] = "small"
    set ib_unitNameGbk[787] = "��Ƥ���"
    set ib_unitList[788] = 'ubon'
    set ib_unitName[788] = "埋骨地"
    set ib_unitArmor[788] = "fort"
    set ib_unitNameGbk[788] = "��ǵ�"
    set ib_unitList[789] = 'ubot'
    set ib_unitName[789] = "不死族运输船"
    set ib_unitArmor[789] = "large"
    set ib_unitNameGbk[789] = "���������䴬"
    set ib_unitList[790] = 'ubsp'
    set ib_unitName[790] = "破坏者"
    set ib_unitArmor[790] = "small"
    set ib_unitNameGbk[790] = "�ƻ���"
    set ib_unitList[791] = 'ucrm'
    set ib_unitName[791] = "钻入地下的穴居恶魔"
    set ib_unitArmor[791] = "medium"
    set ib_unitNameGbk[791] = "������µ�Ѩ�Ӷ�ħ"
    set ib_unitList[792] = 'ucry'
    set ib_unitName[792] = "穴居恶魔"
    set ib_unitArmor[792] = "medium"
    set ib_unitNameGbk[792] = "Ѩ�Ӷ�ħ"
    set ib_unitList[793] = 'ucs1'
    set ib_unitName[793] = "腐尸甲虫"
    set ib_unitArmor[793] = "large"
    set ib_unitNameGbk[793] = "��ʬ�׳�"
    set ib_unitList[794] = 'ucs2'
    set ib_unitName[794] = "腐尸甲虫"
    set ib_unitArmor[794] = "large"
    set ib_unitNameGbk[794] = "��ʬ�׳�"
    set ib_unitList[795] = 'ucs3'
    set ib_unitName[795] = "腐尸甲虫"
    set ib_unitArmor[795] = "large"
    set ib_unitNameGbk[795] = "��ʬ�׳�"
    set ib_unitList[796] = 'ucsB'
    set ib_unitName[796] = "钻入地下的腐尸甲虫"
    set ib_unitArmor[796] = "large"
    set ib_unitNameGbk[796] = "������µĸ�ʬ�׳�"
    set ib_unitList[797] = 'ucsC'
    set ib_unitName[797] = "钻入地下的腐尸甲虫"
    set ib_unitArmor[797] = "large"
    set ib_unitNameGbk[797] = "������µĸ�ʬ�׳�"
    set ib_unitList[798] = 'udes'
    set ib_unitName[798] = "不死族族护卫舰"
    set ib_unitArmor[798] = "small"
    set ib_unitNameGbk[798] = "�������廤����"
    set ib_unitList[799] = 'ufro'
    set ib_unitName[799] = "冰霜巨龙"
    set ib_unitArmor[799] = "small"
    set ib_unitNameGbk[799] = "��˪����"
endfunction
function IB_UnitFill10 takes nothing returns nothing
    set ib_unitList[800] = 'ugar'
    set ib_unitName[800] = "石像鬼"
    set ib_unitArmor[800] = "none"
    set ib_unitNameGbk[800] = "ʯ���"
    set ib_unitList[801] = 'ugho'
    set ib_unitName[801] = "食尸鬼"
    set ib_unitArmor[801] = "large"
    set ib_unitNameGbk[801] = "ʳʬ��"
    set ib_unitList[802] = 'ugol'
    set ib_unitName[802] = "闹鬼金矿"
    set ib_unitArmor[802] = "fort"
    set ib_unitNameGbk[802] = "�ֹ����"
    set ib_unitList[803] = 'ugrm'
    set ib_unitName[803] = "石像形态下的石像鬼"
    set ib_unitArmor[803] = "none"
    set ib_unitNameGbk[803] = "ʯ����̬�µ�ʯ���"
    set ib_unitList[804] = 'ugrv'
    set ib_unitName[804] = "坟场"
    set ib_unitArmor[804] = "fort"
    set ib_unitNameGbk[804] = "�س�"
    set ib_unitList[805] = 'uktg'
    set ib_unitName[805] = "克尔苏加德"
    set ib_unitArmor[805] = "large"
    set ib_unitNameGbk[805] = "�˶��ռӵ�"
    set ib_unitList[806] = 'uktn'
    set ib_unitName[806] = "克尔苏加德"
    set ib_unitArmor[806] = "large"
    set ib_unitNameGbk[806] = "�˶��ռӵ�"
    set ib_unitList[807] = 'uloc'
    set ib_unitName[807] = "蝗虫"
    set ib_unitArmor[807] = "small"
    set ib_unitNameGbk[807] = "�ȳ�"
    set ib_unitList[808] = 'umtw'
    set ib_unitName[808] = "绞肉车"
    set ib_unitArmor[808] = "large"
    set ib_unitNameGbk[808] = "���⳵"
    set ib_unitList[809] = 'unec'
    set ib_unitName[809] = "不死族巫师"
    set ib_unitArmor[809] = "none"
    set ib_unitNameGbk[809] = "��������ʦ"
    set ib_unitList[810] = 'unp1'
    set ib_unitName[810] = "亡者大厅"
    set ib_unitArmor[810] = "fort"
    set ib_unitNameGbk[810] = "���ߴ���"
    set ib_unitList[811] = 'unp2'
    set ib_unitName[811] = "黑色城堡"
    set ib_unitArmor[811] = "fort"
    set ib_unitNameGbk[811] = "��ɫ�Ǳ�"
    set ib_unitList[812] = 'unpl'
    set ib_unitName[812] = "大墓地"
    set ib_unitArmor[812] = "fort"
    set ib_unitNameGbk[812] = "��Ĺ��"
    set ib_unitList[813] = 'uobs'
    set ib_unitName[813] = "十胜石雕像"
    set ib_unitArmor[813] = "large"
    set ib_unitNameGbk[813] = "ʮʤʯ����"
    set ib_unitList[814] = 'uplg'
    set ib_unitName[814] = "疾病云雾"
    set ib_unitArmor[814] = "medium"
    set ib_unitNameGbk[814] = "��������"
    set ib_unitList[815] = 'usap'
    set ib_unitName[815] = "牺牲深渊"
    set ib_unitArmor[815] = "fort"
    set ib_unitNameGbk[815] = "������Ԩ"
    set ib_unitList[816] = 'usep'
    set ib_unitName[816] = "地穴"
    set ib_unitArmor[816] = "fort"
    set ib_unitNameGbk[816] = "��Ѩ"
    set ib_unitList[817] = 'ushd'
    set ib_unitName[817] = "阴影"
    set ib_unitArmor[817] = "medium"
    set ib_unitNameGbk[817] = "��Ӱ"
    set ib_unitList[818] = 'ushp'
    set ib_unitName[818] = "不死族船坞"
    set ib_unitArmor[818] = "fort"
    set ib_unitNameGbk[818] = "�����崬��"
    set ib_unitList[819] = 'uske'
    set ib_unitName[819] = "骷髅战士"
    set ib_unitArmor[819] = "large"
    set ib_unitNameGbk[819] = "����սʿ"
    set ib_unitList[820] = 'uskm'
    set ib_unitName[820] = "骷髅魔法师"
    set ib_unitArmor[820] = "medium"
    set ib_unitNameGbk[820] = "����ħ��ʦ"
    set ib_unitList[821] = 'uslh'
    set ib_unitName[821] = "屠宰场"
    set ib_unitArmor[821] = "fort"
    set ib_unitNameGbk[821] = "���׳�"
    set ib_unitList[822] = 'uswb'
    set ib_unitName[822] = "追风之西尔瓦娜斯"
    set ib_unitArmor[822] = "medium"
    set ib_unitNameGbk[822] = "׷��֮��������˹"
    set ib_unitList[823] = 'utod'
    set ib_unitName[823] = "诅咒神庙"
    set ib_unitArmor[823] = "fort"
    set ib_unitNameGbk[823] = "��������"
    set ib_unitList[824] = 'utom'
    set ib_unitName[824] = "古墓废墟"
    set ib_unitArmor[824] = "fort"
    set ib_unitNameGbk[824] = "��Ĺ����"
    set ib_unitList[825] = 'uubs'
    set ib_unitName[825] = "不死族战舰"
    set ib_unitArmor[825] = "large"
    set ib_unitNameGbk[825] = "������ս��"
    set ib_unitList[826] = 'uzg1'
    set ib_unitName[826] = "幽魂之塔"
    set ib_unitArmor[826] = "fort"
    set ib_unitNameGbk[826] = "�Ļ�֮��"
    set ib_unitList[827] = 'uzg2'
    set ib_unitName[827] = "蛛网怪塔"
    set ib_unitArmor[827] = "fort"
    set ib_unitNameGbk[827] = "��������"
    set ib_unitList[828] = 'uzig'
    set ib_unitName[828] = "通灵塔"
    set ib_unitArmor[828] = "fort"
    set ib_unitNameGbk[828] = "ͨ����"
    set ib_unitList[829] = 'zcso'
    set ib_unitName[829] = "空间邪恶兽族"
    set ib_unitArmor[829] = "medium"
    set ib_unitNameGbk[829] = "�ռ�а������"
    set ib_unitList[830] = 'zhyd'
    set ib_unitName[830] = "刺蛇"
    set ib_unitArmor[830] = "medium"
    set ib_unitNameGbk[830] = "����"
    set ib_unitList[831] = 'zjug'
    set ib_unitName[831] = "兽族魔力战舰"
    set ib_unitArmor[831] = "small"
    set ib_unitNameGbk[831] = "����ħ��ս��"
    set ib_unitList[832] = 'zmar'
    set ib_unitName[832] = "马里恩"
    set ib_unitArmor[832] = "medium"
    set ib_unitNameGbk[832] = "�����"
    set ib_unitList[833] = 'zshv'
    set ib_unitName[833] = "小鬼挖掘者"
    set ib_unitArmor[833] = "medium"
    set ib_unitNameGbk[833] = "С���ھ���"
    set ib_unitList[834] = 'zsmc'
    set ib_unitName[834] = "大兵"
    set ib_unitArmor[834] = "medium"
    set ib_unitNameGbk[834] = "���"
    set ib_unitList[835] = 'zzrg'
    set ib_unitName[835] = "小狗"
    set ib_unitArmor[835] = "medium"
    set ib_unitNameGbk[835] = "С��"
endfunction

function IB_FillStep takes nothing returns nothing
    if ib_fillIdx == 0 then
        call IB_Fill0()
    elseif ib_fillIdx == 1 then
        call IB_Fill1()
    elseif ib_fillIdx == 2 then
        call IB_Fill2()
    elseif ib_fillIdx == 3 then
        call IB_Fill3()
    elseif ib_fillIdx == 4 then
        call IB_Fill4()
    elseif ib_fillIdx == 5 then
        call IB_Fill5()
    elseif ib_fillIdx == 6 then
        call IB_Fill6()
    elseif ib_fillIdx == 7 then
        call IB_Fill7()
    endif
    set ib_fillIdx = ib_fillIdx + 1
    if ib_fillIdx >= ib_fillTotal then
        set ib_itemCount = 610
        call PauseTimer(ib_fillTimer)
        call DestroyTimer(ib_fillTimer)
        set ib_fillTimer = null
    endif
endfunction

function IB_SkillFillStep takes nothing returns nothing
    if ib_skFillIdx == 0 then
        call IB_SkillFill0()
    elseif ib_skFillIdx == 1 then
        call IB_SkillFill1()
    elseif ib_skFillIdx == 2 then
        call IB_SkillFill2()
    elseif ib_skFillIdx == 3 then
        call IB_SkillFill3()
    elseif ib_skFillIdx == 4 then
        call IB_SkillFill4()
    elseif ib_skFillIdx == 5 then
        call IB_SkillFill5()
    elseif ib_skFillIdx == 6 then
        call IB_SkillFill6()
    elseif ib_skFillIdx == 7 then
        call IB_SkillFill7()
    elseif ib_skFillIdx == 8 then
        call IB_SkillFill8()
    elseif ib_skFillIdx == 9 then
        call IB_SkillFill9()
    elseif ib_skFillIdx == 10 then
        call IB_SkillFill10()
    elseif ib_skFillIdx == 11 then
        call IB_SkillFill11()
    elseif ib_skFillIdx == 12 then
        call IB_SkillFill12()
    elseif ib_skFillIdx == 13 then
        call IB_SkillFill13()
    endif
    set ib_skFillIdx = ib_skFillIdx + 1
    if ib_skFillIdx >= ib_skFillTotal then
        set ib_skillCount = 1063
        call PauseTimer(ib_skFillTimer)
        call DestroyTimer(ib_skFillTimer)
        set ib_skFillTimer = null
    endif
endfunction

function IB_UnitFillStep takes nothing returns nothing
    if ib_unFillIdx == 0 then
        call IB_UnitFill0()
    elseif ib_unFillIdx == 1 then
        call IB_UnitFill1()
    elseif ib_unFillIdx == 2 then
        call IB_UnitFill2()
    elseif ib_unFillIdx == 3 then
        call IB_UnitFill3()
    elseif ib_unFillIdx == 4 then
        call IB_UnitFill4()
    elseif ib_unFillIdx == 5 then
        call IB_UnitFill5()
    elseif ib_unFillIdx == 6 then
        call IB_UnitFill6()
    elseif ib_unFillIdx == 7 then
        call IB_UnitFill7()
    elseif ib_unFillIdx == 8 then
        call IB_UnitFill8()
    elseif ib_unFillIdx == 9 then
        call IB_UnitFill9()
    elseif ib_unFillIdx == 10 then
        call IB_UnitFill10()
    endif
    set ib_unFillIdx = ib_unFillIdx + 1
    if ib_unFillIdx >= ib_unFillTotal then
        set ib_unitCount = 836
        call PauseTimer(ib_unFillTimer)
        call DestroyTimer(ib_unFillTimer)
        set ib_unFillTimer = null
    endif
endfunction

function IB_Init takes nothing returns nothing
    set ib_itemCount = 0
    set ib_skillCount = 0
    set ib_unitCount = 0
    call IB_RegisterChat()
    set ib_fillIdx = 0
    set ib_fillTotal = 8
    set ib_fillTimer = CreateTimer()
    call TimerStart(ib_fillTimer, 0.01, true, function IB_FillStep)
    set ib_skFillIdx = 0
    set ib_skFillTotal = 14
    set ib_skFillTimer = CreateTimer()
    call TimerStart(ib_skFillTimer, 0.01, true, function IB_SkillFillStep)
    set ib_unFillIdx = 0
    set ib_unFillTotal = 11
    set ib_unFillTimer = CreateTimer()
    call TimerStart(ib_unFillTimer, 0.01, true, function IB_UnitFillStep)
    // call IB_FingerCastInit()
endfunction

//---------------------------------------------------------------------------
// 分帧填充:每帧调用一个 IB_FillN,全部完成后设置 ib_itemCount
//---------------------------------------------------------------------------

function main takes nothing returns nothing
//============================================================================
// ITEM BROWSER - 入口（注入到地图 main 函数）
//============================================================================
call IB_Init()

endfunction
