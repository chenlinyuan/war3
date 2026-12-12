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



