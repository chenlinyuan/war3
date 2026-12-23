globals
//============================================================================
// WINGS / MOUNT SYSTEM - 全局变量
// 翅膀: 物品(技能挂模型) —— `wing <名称>` 添加
// 坐骑: 蛋物品 —— 使用后创建坐骑单位(英雄骑在上面, 英雄不隐藏) + 蛋变"取消骑乘"物品
//============================================================================

// --- 坐骑蛋 -> (坐骑单位类型, 取消骑乘物品) ---
integer array wg_eggItem          // 蛋物品 ID
integer array wg_eggUnit          // 蛋对应的坐骑单位类型 ID
integer array wg_eggOffItem       // 使用后变成的"取消骑乘"物品 ID
string array wg_eggName           // 坐骑名称
real array wg_eggHeight           // 坐骑单位飞行高度 (让英雄骑在背上)
real array wg_eggHeroHeight       // 英雄飞行高度 (骑乘时抬高)
real array wg_eggScale            // 坐骑单位缩放 (SetUnitScale, 同伏魔战记)
integer wg_eggCount = 0

// --- 骑手槽位: **按英雄**记坐骑状态, 不是按玩家 ---
//   ⚠ 以前这些状态是"每玩家一份"(`wg_playerMount[pid]` ...)。战役里一个玩家常常
//     同时控制多个英雄（主角 + 副英雄/宠物），于是第二个英雄一用坐骑蛋就被判
//     "你已经在骑乘中"，两边互相顶掉。现在**每个骑乘中的英雄各占一个槽位**。
//   槽位映射: `wg_slotTable` (GetHandleId(英雄) -> 槽位+1)，槽位占用标记 = (槽位, 1)。
integer WG_MAX_RIDERS = 12
unit array wg_riderHero          // 槽位 -> 英雄
unit array wg_riderMount         // 槽位 -> 坐骑单位
integer array wg_riderEgg        // 槽位 -> 蛋索引 (-1 = 没在骑)
boolean array wg_riderRiding     // 槽位 -> 是否骑乘中
real array wg_riderCd            // 槽位 -> 召唤冷却(游戏时间戳)
unit array wg_riderSum1          // 槽位 -> 召唤物 1
unit array wg_riderSum2          // 槽位 -> 召唤物 2
hashtable wg_slotTable = null
timer wg_mountTimer = null
group wg_equipGroup = null
timer wg_equipTimer = null
group wg_seraphAuraGroup = null
group wg_seraphAuraNextGroup = null
group wg_seraphAuraRangeGroup = null
boolean WG_USE_EQUIPMENT_SLOTS = true
group wg_fallenGroup = null
unit wg_fallenSource = null
player wg_fallenPlayer = null
real wg_fallenSourceX = 0.0
real wg_fallenSourceY = 0.0
boolean wg_fallenFound = false
// --- 召唤小龙的参数 ---
//   ⚠ 下面这段由 tools/war3map-injector/gen_jass_tables.py 从 wings_config.py 生成
//      （summon_count / summon_cd / summon_life）。**战役里把 summon_count 设 0 就关掉召唤。**
// >>> GENERATED:BEGIN g_summon (wings_config.py) >>>
// 每次英雄攻击最多召唤几只小龙（0 = 关掉召唤）
integer WG_SUMMON_COUNT = 0
// 召唤冷却（秒）
real WG_SUMMON_CD = 15.0
// 召唤物存活时间（秒）；0 = 不自动消失，只在下次召唤/卸下时替换
real wg_summonLife = 0.0
// >>> GENERATED:END g_summon <<<

// --- 坐骑自愈 / 诊断 (按槽位) ---
// 坐骑是否死于"死亡事件"(区分"被击杀"与"被引擎替换/移除")
boolean array wg_riderDied
// 单位死亡事件触发器 (坐骑 + 召唤物都注册进来)
trigger wg_deathTrig = null
// 自愈次数 (用于限制提示刷屏)
integer array wg_riderHeal

// --- 骑乘高度 ---
// 下面这两行由 tools/war3map-injector/gen_jass_tables.py 从 wings_config.py 生成，
// 改数值请改配置文件（或直接跑 build_wings.py 重新生成），不要手改生成段。
// 两段高度都由 WG_MountSync 每帧重设，所以英雄位置是动态跟上的。
// >>> GENERATED:BEGIN g_heights (wings_config.py) >>>
real WG_MOUNT_H = 156.0
real WG_HERO_H = 144.0
// >>> GENERATED:END g_heights <<<

// --- 阿克蒙德之手 / 掠夺（脚本被动）---
//   掠夺 = **击杀**敌方单位时按目标等级掠夺金币（数值与判定照抄《西方世界的劫难6》）：
//     非英雄 (base + 等级*per_lv + 随机*rand) / div；英雄另有 hero_* 三个数。
//   全部数值来自配置：plunder_enable（0 = 关掉）、plunder_min_hp（生命门槛）等。
// >>> GENERATED:BEGIN g_hand (wings_config.py) >>>
// 阿克蒙德之手的物品 ID（掠夺挂在它身上）
// 1 = equipment skills are owned by the item; 0 = hero command card.
boolean WG_ITEM_ACTIVE = false
integer WG_HAND_ITEM = 'I103'
// 掠夺总开关（0 = 关掉这个被动）
integer WG_PLUNDER_ENABLE = 1
// 只掠夺最大生命 >= 这个值的单位（0 = 不限）
real WG_PLUNDER_MIN_HP = 300.0
// 非英雄：基础值 / 每级 / 随机系数
integer WG_PLUNDER_BASE = 15
integer WG_PLUNDER_PER_LV = 2
integer WG_PLUNDER_RAND = 2
// 英雄：基础值 / 每级 / 随机系数
integer WG_PLUNDER_HERO_BASE = 150
integer WG_PLUNDER_HERO_PER_LV = 10
integer WG_PLUNDER_HERO_RAND = 5
// 最后除以这个数（照抄原图的 /3）
integer WG_PLUNDER_DIV = 3
// 夺魂：1 = 死亡之指击杀英雄/强敌时永久增加 1 点智力
integer WG_HAND_SOUL_GAIN = 1
integer WG_HAND_SOUL_HERO_CHANCE = 100
integer WG_HAND_SOUL_ELITE_CHANCE = 25
integer WG_HAND_SOUL_MIN_LEVEL = 8
real WG_HAND_SOUL_MIN_HP = 2000.0
// --- 死亡之指（阿克蒙德之手的主动）---
integer WG_FINGER_ABILITY = 'A100'
integer WG_SEALED_FINGER_ABILITY = 'A18C'
integer WG_HAND_AURA = 'A101'
integer WG_HAND_SPEED = 'A102'
integer WG_HAND_BASH = 'W091'
// 对英雄/非英雄的伤害倍率（非英雄=翻倍）
real WG_FINGER_HERO_MULT = 25.0
real WG_FINGER_OTHER_MULT = 50.0
// 施法时画的闪电（原图技能 alig = AFOD）
string WG_FINGER_LIGHTNING = "AFOD"
// 固定耗魔（点错目标时退魔）
integer WG_FINGER_MANA = 100
integer WG_FINGER_SCRIPT_BOLT = 0
// >>> GENERATED:END g_hand <<<
// （掠夺不再需要冷却表：它是击杀制，天然按"战果"限流）

// --- 星魂之力的主动「灰烬雷暴」（照抄 194213 里阿克蒙德的 A6V0）---
//   技能本体是自带的「通道(Channel)」假技能（ANcl），一点原生效果都没有：
//   伤害/回血/减速/二阶全在脚本里演（f.j 的 WG_OnAshFall）。
//   主属性取法 WG_ASH_STAT：0 = 佩戴者的**最高属性**（含装备加成）、1/2/3 = 力量/敏捷/智力。
// >>> GENERATED:BEGIN g_starfall (wings_config.py) >>>
// 灰烬雷暴（星魂之力的主动）：技能 ID / 马甲技能与马甲单位 / 数值 / 主属性取法
integer WG_ASH_ABILITY = 'W089'
integer WG_ASH_THUNDER = 'W092'
integer WG_ASH_ROCKETS = 'W093'
integer WG_ASH_DUMMY_THUNDER = 'n100'
integer WG_ASH_DUMMY_ROCKETS = 'n101'
// 一阶：AoE 伤害 / 属性倍率 / 半径 / 雷击环半径 / 自身回血
integer WG_ASH_DAMAGE = 200
real WG_ASH_STAT_MULT = 4.0
real WG_ASH_RADIUS = 500.0
real WG_ASH_RING = 300.0
integer WG_ASH_HEAL = 200
real WG_ASH_HEAL_MULT = 4.0
// 二阶：每次落点伤害 / 次数 / 间隔 / 进入二阶的等待时间
integer WG_ASH_WAVE_DAMAGE = 200
real WG_ASH_WAVE_MULT = 1.0
integer WG_ASH_WAVE_COUNT = 3
real WG_ASH_WAVE_INT = 0.5
real WG_ASH_COMBO = 1.0
// 观感：屏幕震动强度 / 两个特效模型
real WG_ASH_SHAKE = 3.0
string WG_ASH_FX = "StormfallRed.mdx"
string WG_ASH_FX_CASTER = "ssw1.mdx"
// 主属性取法：0 = 最高属性（含加成）；1/2/3 = 力量/敏捷/智力
integer WG_ASH_STAT = 0
// >>> GENERATED:END g_starfall <<<
// 星魂之力献祭半径（脚本结算；与物品/技能说明保持一致）
real WG_IMMOLATION_RADIUS = 500.0
// >>> GENERATED:BEGIN g_aura_runtime (wings_config.py) >>>
integer WG_FALLEN_ITEM = 'I100'
integer WG_TELEPORT_ABILITY = 'W023'
integer WG_AVATAR_ITEM = 'I102'
integer WG_AVATAR_ABILITY = 'W024'
integer WG_AVATAR_WING_MODEL_ABILITY = 'W021'
integer WG_AVATAR_SPEED_ABILITY = 'W002'
integer WG_AVATAR_WING_BOOK = 'W082'
integer WG_AVATAR_WING_COMMAND = 'W076'
integer WG_AVATAR_WING_ENDURANCE = 'W077'
integer WG_AVATAR_WING_CRIT = 'W078'
integer WG_AVATAR_BUFF = 'BHav'
integer WG_AVATAR_DIVINE_DEFENSE = 6
integer WG_AVATAR_CHAOS_ATTACK = 5
integer WG_AVATAR_AIR_TARGET_FLAG = 4
real WG_AVATAR_DURATION = 45.0
real WG_AVATAR_LIFE_COST_PCT = 0.5
real WG_AVATAR_ATTACK_SPEED_PCT = 1.0
real WG_AVATAR_MOVE_SPEED_PCT = 1.0
real WG_AVATAR_RANGE = 500.0
real WG_AVATAR_PROJECTILE_SPEED = 1200.0
real WG_AVATAR_ACQUIRE_RANGE = 800.0
real WG_AVATAR_SPLASH_FULL = 50.0
real WG_AVATAR_SPLASH_MEDIUM = 150.0
real WG_AVATAR_SPLASH_SMALL = 250.0
real WG_AVATAR_SPLASH_MEDIUM_FACTOR = 0.5
real WG_AVATAR_SPLASH_SMALL_FACTOR = 0.25
string WG_AVATAR_MISSILE = "Abilities\\Weapons\\DemonHunterMissile\\DemonHunterMissile.mdx"
real WG_VAMP_RADIUS = 700.0
real WG_VAMP_PERCENT = 0.4
real WG_TELEPORT_RADIUS = 700.0
integer WG_SERAPH_ITEM = 'I101'
integer WG_SERAPH_AURA_ABILITY = 'W073'
real WG_SERAPH_AURA_RADIUS = 700.0
// >>> GENERATED:END g_aura_runtime <<<
// 灰烬雷暴用的表（键都是句柄 id，天然支持多人同时放）：
//   [计时器 id] -> [0]=单位, [1]=x, [2]=y, [3]=剩余次数（二阶落雷排程）
//                  [4]=玩家（"一阶→二阶"的排程与屏幕震动清除用）
hashtable wg_ashTable = null
// Demon Wings Avatar state: timer handle -> unit, attack snapshot, held item.
hashtable wg_avatarTable = null
hashtable wg_avatarBookTable = null
// Prevent scripted splash damage from recursively triggering itself.
boolean wg_avatarSplashBusy = false

// 死亡之指诊断用：最近一次施法读到的目标名 / 距离 / 两端坐标（`wginfo` 里会打出来）
string wg_fingerLastTarget = "-"
real wg_fingerLastDist = 0.0
real wg_fingerLastX1 = 0.0
real wg_fingerLastY1 = 0.0
real wg_fingerLastX2 = 0.0
real wg_fingerLastY2 = 0.0
real wg_fingerLastTX = 0.0
real wg_fingerLastTY = 0.0
hashtable wg_handCooldownTable = null
hashtable wg_handSkillGrantTable = null

// --- 翅膀附带效果表 (移植到别的图只改这张表) ---
//   物品技能列表有 4 个上限(超出不生效), 所以物品里只放 主动+加速+模型;
//   光环/被动装在"隐藏魔法书"里, 由脚本按需加到英雄身上并隐藏 ——
//   既生效, 又**不占英雄技能栏**。
integer array wg_wingItem        // 翅膀物品 ID
integer array wg_wingBook        // 对应的隐藏魔法书技能 ID
string array wg_wingName         // 翅膀名字（诊断命令 wghp 打印用）
// 第二本隐藏魔法书 (0 = 没有)。
//   ⚠ 一本魔法书实测只有**前 3 个**技能会真正挂到单位上(玩家实测: 重生被排到第 4 个就失效),
//     所以炽天使之翼的重生单独放第二本小书里, 两本都 ≤3 个。
integer array wg_wingBook2
integer wg_wingCount = 0


// --- 注册计时器 ---
timer wg_regTimer = null
// 游戏时间基准计时器 (用于召唤冷却计时)
timer wg_gameTimer = null

// --- 回血量实测 (wghp 命令) ---
real array wg_hpBase
real array wg_hpTime

// 重生(炽天使之翼 I101)没有脚本实现: 完全交给隐藏魔法书 W081 里的原版 AOre
//   (曾加过"脚本兜底复活", 但与原版重生叠加成"连续复活两次", 已删除)。

endglobals
//============================================================================
// WINGS / MOUNT SYSTEM - 函数定义
// 移植自 伏魔战记 (翅膀/坐骑系统)
//
// 翅膀: 物品(技能 TargetArt 挂模型) —— `wing <名称>` 添加, 属性直接生效
// 坐骑: 物品(蛋) —— 使用后创建坐骑单位, 英雄骑在坐骑上(不隐藏英雄);
//       蛋变成"取消骑乘"物品, 点击取消骑乘变回蛋
//
// 命令:
//   wing <名称/ID>   给选中英雄添加翅膀
//   wings            列出全部翅膀
//   mount <名称/ID>  给选中英雄添加坐骑蛋
//   mounts           列出全部坐骑
//   unride           卸下当前坐骑
//   wgtest           诊断
//============================================================================

//---------------------------------------------------------------------------
// 通用工具
//---------------------------------------------------------------------------
function WG_LowerAscii takes string s returns string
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
        else
            set ch = SubString(s, i, i + 1)
        endif
        set result = result + ch
        set i = i + 1
    endloop
    return result
endfunction

function WG_StrEqCI takes string a, string b returns boolean
    return WG_LowerAscii(a) == WG_LowerAscii(b)
endfunction

function WG_Message takes player p, string msg returns nothing
    call DisplayTimedTextToPlayer(p, 0, 0, 15.0, "|cff00ffff[翅膀]|r " + msg)
endfunction

function WG_MountMessage takes player p, string msg returns nothing
    call DisplayTimedTextToPlayer(p, 0, 0, 15.0, "|cffff8800[坐骑]|r " + msg)
endfunction


function WG_GetSelectedUnit takes player p returns unit
    local group g = CreateGroup()
    local unit u
    call GroupEnumUnitsSelected(g, p, null)
    set u = FirstOfGroup(g)
    call DestroyGroup(g)
    set g = null
    return u
endfunction

// 找到玩家的英雄 (优先选中单位)
function WG_GetHero takes player p returns unit
    local unit u = WG_GetSelectedUnit(p)
    local unit h
    if u != null and IsUnitType(u, UNIT_TYPE_HERO) then
        return u
    endif
    call GroupEnumUnitsOfPlayer(bj_lastCreatedGroup, p, null)
    loop
        set h = FirstOfGroup(bj_lastCreatedGroup)
        exitwhen h == null
        call GroupRemoveUnit(bj_lastCreatedGroup, h)
        if IsUnitType(h, UNIT_TYPE_HERO) then
            return h
        endif
    endloop
    return u
endfunction

function WG_Char takes integer c returns string
    if c >= 65 and c <= 90 then
        return SubString("ABCDEFGHIJKLMNOPQRSTUVWXYZ", c - 65, c - 64)
    elseif c >= 97 and c <= 122 then
        return SubString("abcdefghijklmnopqrstuvwxyz", c - 97, c - 96)
    elseif c >= 48 and c <= 57 then
        return SubString("0123456789", c - 48, c - 47)
    endif
    return "?"
endfunction

function WG_GetEquippedItemOfType takes unit u, integer itemId returns item
    local integer slot = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return null
    endif
    set slot = 0
    loop
        exitwhen slot >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(slot))
        if it != null and GetItemTypeId(it) == itemId then
            return it
        endif
        set slot = slot + 1
    endloop
    return null
endfunction

function WG_GetItemOfType takes unit u, integer itemId returns item
    local integer slot = 0
    local integer bagSize = 0
    local item it
    if u == null or GetUnitTypeId(u) == 0 then
        return null
    endif
    loop
        exitwhen slot > 5
        set it = UnitItemInSlot(u, slot)
        if it != null and GetItemTypeId(it) == itemId then
            return it
        endif
        set slot = slot + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set slot = 0
    loop
        exitwhen slot >= bagSize or slot >= 30
        set it = UnitItemInBagSlot(u, slot)
        if it != null and GetItemTypeId(it) == itemId then
            return it
        endif
        set slot = slot + 1
    endloop
    set slot = 0
    loop
        exitwhen slot >= 9
        set it = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(slot))
        if it != null and GetItemTypeId(it) == itemId then
            return it
        endif
        set slot = slot + 1
    endloop
    return null
endfunction

function WG_HasItemOfType takes unit u, integer itemId returns boolean
    local item it = WG_GetItemOfType(u, itemId)
    local boolean found = it != null
    set it = null
    return found
endfunction

function WG_GetHandItem takes unit u returns item
    local item it
    if WG_ITEM_ACTIVE and WG_USE_EQUIPMENT_SLOTS then
        set it = WG_GetEquippedItemOfType(u, WG_HAND_ITEM)
        if it != null then
            return it
        endif
        return WG_GetEquippedItemOfType(u, 'I107')
    endif
    set it = WG_GetItemOfType(u, WG_HAND_ITEM)
    if it != null then
        return it
    endif
    return WG_GetItemOfType(u, 'I107')
endfunction

function WG_HasSealedHandItem takes unit u returns boolean
    local item it
    local boolean found
    if WG_ITEM_ACTIVE and WG_USE_EQUIPMENT_SLOTS then
        set it = WG_GetEquippedItemOfType(u, 'I107')
    else
        set it = WG_GetItemOfType(u, 'I107')
    endif
    set found = it != null
    set it = null
    return found
endfunction

function WG_FingerAbilityFor takes unit u returns integer
    if WG_HasSealedHandItem(u) then
        return WG_SEALED_FINGER_ABILITY
    endif
    return WG_FINGER_ABILITY
endfunction

function WG_HasHandItem takes unit u returns boolean
    local item it = WG_GetHandItem(u)
    local boolean found = it != null
    set it = null
    return found
endfunction

function WG_SyncHandItemAbilities takes unit u returns nothing
    local boolean enabled
    if not WG_ITEM_ACTIVE or u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    set enabled = WG_HasHandItem(u)
    call BlzUnitDisableAbility(u, WG_HAND_AURA, not enabled, not enabled)
    call BlzUnitDisableAbility(u, WG_HAND_SPEED, not enabled, not enabled)
    call BlzUnitDisableAbility(u, WG_HAND_BASH, not enabled, not enabled)
endfunction

function WG_IdStr takes integer id returns string
    local string s = ""
    local integer c
    set c = id / 16777216
    set s = s + WG_Char(c)
    set id = id - c * 16777216
    set c = id / 65536
    set s = s + WG_Char(c)
    set id = id - c * 65536
    set c = id / 256
    set s = s + WG_Char(c)
    set s = s + WG_Char(id - c * 256)
    return s
endfunction

function WG_BoolStr takes boolean b returns string
    if b then
        return "true"
    endif
    return "false"
endfunction

//---------------------------------------------------------------------------
// 翅膀: 添加 (物品技能自动生效)
//---------------------------------------------------------------------------
function WG_AddWing takes player p, integer itemId returns boolean
    local unit u = WG_GetHero(p)
    local item it
    if u == null then
        call WG_Message(p, "请先选中一个单位")
        return false
    endif
    set it = UnitAddItemById(u, itemId)
    if it == null then
        call WG_Message(p, "背包已满，无法添加翅膀")
        return false
    endif
    call WG_Message(p, "已添加翅膀: " + GetItemName(it))
    set it = null
    return true
endfunction

function WG_ListWings takes player p returns nothing
    // >>> GENERATED:BEGIN wing_list (wings_config.py) >>>
    call WG_Message(p, "翅膀: I100 堕落天使之翼 / I101 炽天使之翼 / I102 恶魔之翼 / I104 星魂之力")
    // >>> GENERATED:END wing_list <<<
    call WG_Message(p, "用法: wing <名称或ID>")
endfunction

//---------------------------------------------------------------------------
// 坐骑: 添加蛋 / 骑乘 / 取消
//---------------------------------------------------------------------------
function WG_AddMountEgg takes player p, integer itemId returns boolean
    local unit u = WG_GetHero(p)
    local item it
    if u == null then
        call WG_MountMessage(p, "请先选中一个单位")
        return false
    endif
    set it = UnitAddItemById(u, itemId)
    if it == null then
        call WG_MountMessage(p, "背包已满，无法添加坐骑蛋")
        return false
    endif
    call WG_MountMessage(p, "已添加: " + GetItemName(it) + "（使用后骑乘）")
    set it = null
    return true
endfunction

// 查找蛋 -> 索引 (找不到返回 -1)
function WG_EggIndex takes integer eggId returns integer
    local integer i = 0
    loop
        exitwhen i >= wg_eggCount
        if wg_eggItem[i] == eggId then
            return i
        endif
        set i = i + 1
    endloop
    return -1
endfunction

// 查找"取消骑乘"物品 -> 索引 (找不到返回 -1)
function WG_OffIndex takes integer offId returns integer
    local integer i = 0
    loop
        exitwhen i >= wg_eggCount
        if wg_eggOffItem[i] == offId then
            return i
        endif
        set i = i + 1
    endloop
    return -1
endfunction

// 查找坐骑单位类型 -> 索引 (找不到返回 0)
function WG_UnitIndexOf takes integer unitId returns integer
    local integer i = 0
    loop
        exitwhen i >= wg_eggCount
        if wg_eggUnit[i] == unitId then
            return i
        endif
        set i = i + 1
    endloop
    return 0
endfunction

//---------------------------------------------------------------------------
// 物品/单位小工具
//---------------------------------------------------------------------------
// 取该玩家的第一个英雄 (不看当前选中单位, 供被动效果用)
function WG_PlayerHero takes player p returns unit
    local unit h
    call GroupEnumUnitsOfPlayer(bj_lastCreatedGroup, p, null)
    loop
        set h = FirstOfGroup(bj_lastCreatedGroup)
        exitwhen h == null
        call GroupRemoveUnit(bj_lastCreatedGroup, h)
        if IsUnitType(h, UNIT_TYPE_HERO) then
            return h
        endif
    endloop
    return null
endfunction

// 清掉英雄背包里所有"骑乘中"物品 (换坐骑/卸下时用, 防止出现两件重复的物品)
function WG_ClearRidingItems takes unit u returns nothing
    local integer i = 0
    local item it
    if u == null then
        return
    endif
    loop
        exitwhen i >= 6
        set it = UnitItemInSlot(u, i)
        if it != null then
            if WG_OffIndex(GetItemTypeId(it)) >= 0 then
                call RemoveItem(it)
            endif
        endif
        set i = i + 1
    endloop
    set it = null
endfunction


//---------------------------------------------------------------------------
// 骑手槽位: 坐骑状态**按英雄**存 (不是按玩家)
//   ⚠ 以前是"每玩家一份"，一个玩家同时控制多个英雄时第二个英雄会被判
//     "你已经在骑乘中"。现在每个骑乘中的英雄各占一个槽位。
//---------------------------------------------------------------------------
function WG_SlotOfExisting takes unit hero returns integer
    local integer key
    if hero == null or wg_slotTable == null then
        return -1
    endif
    set key = GetHandleId(hero)
    if HaveSavedInteger(wg_slotTable, key, 0) then
        return LoadInteger(wg_slotTable, key, 0) - 1
    endif
    return -1
endfunction

function WG_SlotOf takes unit hero returns integer
    local integer key
    local integer slot
    local integer i
    if hero == null then
        return -1
    endif
    if wg_slotTable == null then
        set wg_slotTable = InitHashtable()
    endif
    set slot = WG_SlotOfExisting(hero)
    if slot >= 0 then
        return slot
    endif
    set slot = -1
    set i = 0
    loop
        exitwhen i >= WG_MAX_RIDERS
        if not HaveSavedInteger(wg_slotTable, i, 1) then
            set slot = i
            exitwhen true
        endif
        set i = i + 1
    endloop
    if slot < 0 then
        return -1
    endif
    call SaveInteger(wg_slotTable, slot, 1, 1)
    call SaveInteger(wg_slotTable, GetHandleId(hero), 0, slot + 1)
    set wg_riderHero[slot] = hero
    set wg_riderEgg[slot] = -1
    set wg_riderRiding[slot] = false
    set wg_riderMount[slot] = null
    set wg_riderSum1[slot] = null
    set wg_riderSum2[slot] = null
    set wg_riderCd[slot] = 0.0
    set wg_riderDied[slot] = false
    set wg_riderHeal[slot] = 0
    return slot
endfunction

// 槽位换主人 (作者的脚本把英雄换掉/重建时用): 摘掉旧句柄的映射，
//   否则旧句柄被引擎回收复用后，坐骑会误配到别的单位身上。
function WG_AdoptHero takes integer slot, unit u returns nothing
    local unit old = wg_riderHero[slot]
    if u == null then
        return
    endif
    if wg_slotTable == null then
        set wg_slotTable = InitHashtable()
    endif
    if old != null and old != u then
        call RemoveSavedInteger(wg_slotTable, GetHandleId(old), 0)
    endif
    set wg_riderHero[slot] = u
    call SaveInteger(wg_slotTable, GetHandleId(u), 0, slot + 1)
endfunction

// 英雄被换掉时，在本玩家的单位里找"身上带着这个蛋、活着、且不是别的槽位主人"的英雄，
//   把坐骑交给它；找不到返回 null (调用方卸下坐骑)。
function WG_FindHeroWithEgg takes player p, integer eggIdx, integer selfSlot returns unit
    local unit u
    local integer s
    call GroupEnumUnitsOfPlayer(bj_lastCreatedGroup, p, null)
    loop
        set u = FirstOfGroup(bj_lastCreatedGroup)
        exitwhen u == null
        call GroupRemoveUnit(bj_lastCreatedGroup, u)
        if IsUnitType(u, UNIT_TYPE_HERO) and not IsUnitType(u, UNIT_TYPE_DEAD) then
            if WG_HasItemOfType(u, wg_eggItem[eggIdx]) then
                set s = WG_SlotOfExisting(u)
                if s < 0 or s == selfSlot then
                    return u
                endif
            endif
        endif
    endloop
    return null
endfunction

// 创建并配置一只坐骑 (骑乘 + 自愈都走这里)
//
// 与伏魔战记 Trig_PetB1_Actions 对齐的顺序:
//   CreateUnit -> Aloc -> SetUnitPathing(false) -> SetUnitScalePercent
//   -> Amrf 加/删(获得飞行) -> SetUnitFlyHeight -> SetUnitTurnSpeed/BlendTime
//
// ⚠ 曾经在这里/同步循环里调 `UnitRemoveAbility(mount,'Aphx')` 想压制凤凰"变蛋"。
//   这是**错误的**：Aphx 是凤凰的召唤/变蛋本体技能，把它摘掉等于触发了引擎的
//   "凤凰结束"逻辑 —— 引擎会把这只凤凰**替换成凤凰蛋**(hpxe)并销毁原单位，
//   于是我们存的坐骑句柄失效 (GetUnitTypeId==0)，表现为"火凤凰过一会儿就消失"。
//   伏魔战记从不摘 Aphx，坐骑靠 Aloc 就足够安全存活。
function WG_SpawnMount takes unit hero, integer slot, integer idx returns unit
    local player p
    local unit mount
    local real x
    local real y
    if slot < 0 or idx < 0 or idx >= wg_eggCount then
        return null
    endif
    if hero == null or GetUnitTypeId(hero) == 0 then
        return null
    endif
    set p = GetOwningPlayer(hero)
    set x = GetUnitX(hero)
    set y = GetUnitY(hero)
    set mount = CreateUnit(p, wg_eggUnit[idx], x, y, GetUnitFacing(hero))
    if mount == null then
        return null
    endif
    call UnitAddAbility(mount, 'Aloc')
    call SetUnitPathing(mount, false)
    call SetUnitScalePercent(mount, wg_eggScale[idx] * 100.0, 100.0, 100.0)
    call UnitAddAbility(mount, 'Amrf')
    call UnitRemoveAbility(mount, 'Amrf')
    call SetUnitFlyHeight(mount, wg_eggHeight[idx], 0.0)
    call SetUnitTurnSpeed(mount, 0.1)
    call SetUnitBlendTime(mount, 0.1)
    // 额外保险 (伏魔战记没有, 但本图有大量 AoE, 免得坐骑被误杀)
    call SetUnitInvulnerable(mount, true)
    // 不自动索敌: 攻击由英雄攻击带动 (WG_OnMountAttack)
    call SetUnitAcquireRange(mount, 0.0)
    // 死亡事件: 用于区分"被击杀"和"被引擎替换"(诊断)
    call TriggerRegisterUnitEvent(wg_deathTrig, mount, EVENT_UNIT_DEATH)
    set wg_riderMount[slot] = mount
    set wg_riderEgg[slot] = idx
    set wg_riderHero[slot] = hero
    return mount
endfunction

// 单位死亡事件:
//   * 坐骑死 -> 置诊断标记 (自愈时据此区分"被击杀"还是"被替换")
//   * 召唤物死 -> 立刻把变量置空。JASS 的 unit 句柄会被回收复用,
//     残留的旧句柄可能"变成"另一个单位(甚至坐骑), 届时 RemoveUnit 会误删坐骑。
function WG_OnUnitDeath takes nothing returns nothing
    local unit u = GetDyingUnit()
    local integer i = 0
    loop
        exitwhen i >= WG_MAX_RIDERS
        if wg_riderRiding[i] and u == wg_riderMount[i] then
            set wg_riderDied[i] = true
        endif
        if u == wg_riderSum1[i] then
            set wg_riderSum1[i] = null
        endif
        if u == wg_riderSum2[i] then
            set wg_riderSum2[i] = null
        endif
        set i = i + 1
    endloop
    set u = null
endfunction

// 骑乘: 创建坐骑单位, 英雄骑在坐骑上 (英雄不隐藏)
//   ⚠ 参数从 `player` 改成 `unit hero` —— 用蛋的是哪个英雄, 就给哪个英雄上坐骑,
//     这样才能"两个英雄各自骑一只"。以前按玩家存状态, 第二个英雄会被顶掉。
function WG_RideMount takes unit hero, integer eggIdx, string mname returns nothing
    local player p
    local integer slot
    local unit mount
    if hero == null or GetUnitTypeId(hero) == 0 then
        return
    endif
    set p = GetOwningPlayer(hero)
    set slot = WG_SlotOf(hero)
    if slot < 0 then
        call WG_MountMessage(p, "同时骑乘的英雄已达上限(" + I2S(WG_MAX_RIDERS) + ")")
        return
    endif
    if wg_riderRiding[slot] then
        call WG_MountMessage(p, GetUnitName(hero) + " 已经在骑乘中")
        return
    endif
    // 先清掉背包里可能残留的"骑乘中"物品, 避免出现两件重复的
    call WG_ClearRidingItems(hero)
    set wg_riderHero[slot] = hero
    set mount = WG_SpawnMount(hero, slot, eggIdx)
    if mount == null then
        set wg_riderEgg[slot] = -1
        call WG_MountMessage(p, "创建坐骑失败")
        return
    endif
    // 英雄抬高, 骑在坐骑上 (英雄保持可见); Amrf 加/删 = 获得飞行 (同伏魔战记)
    call UnitAddAbility(hero, 'Amrf')
    call UnitRemoveAbility(hero, 'Amrf')
    call SetUnitFlyHeight(hero, wg_eggHeroHeight[eggIdx], 0.0)
    // 注: 曾经在这里关掉英雄寻路(SetUnitPathing(hero,false))想让坐骑能穿过树木/山崖,
    //   玩家实测效果不好(会走过水面/崖壁, 观感很怪) —— 2026-10-10 第七轮已去掉。
    //   现在英雄仍然按地面寻路, 飞行只体现在高度上。
    // 诊断: 如果坐骑身上还有 Aphx(凤凰变蛋), 说明 war3map.w3u 的技能列表覆盖没生效,
    //   凤凰会被引擎"到时间/死亡变蛋"替换掉 -> 请把坐骑基础单位换掉(见文档)。
    if GetUnitAbilityLevel(mount, 'Aphx') > 0 then
        call WG_MountMessage(p, "诊断: 坐骑仍带 Aphx(凤凰变蛋技能)，w3u 技能列表未生效")
    endif
    set wg_riderRiding[slot] = true
    set wg_riderCd[slot] = 0.0
    set wg_riderDied[slot] = false
    set wg_riderHeal[slot] = 0
    if wg_mountTimer != null then
        call ResumeTimer(wg_mountTimer)
    endif
    call WG_MountMessage(p, GetUnitName(hero) + " 已骑乘: " + mname)
    set mount = null
endfunction

// 卸下某个槽位的坐骑 (按槽位操作, 所以"是哪个英雄"是明确的)
//   showMsg = 是否给该英雄的玩家提示
function WG_UnrideSlot takes integer slot, boolean showMsg returns nothing
    local unit hero
    local player p = null
    local unit mount
    if slot < 0 then
        return
    endif
    set hero = wg_riderHero[slot]
    set mount = wg_riderMount[slot]
    if hero != null then
        set p = GetOwningPlayer(hero)
    endif
    if p == null then
        set p = Player(0)
    endif
    if not wg_riderRiding[slot] and mount == null then
        return
    endif
    if hero != null and GetUnitTypeId(hero) != 0 then
        call SetUnitFlyHeight(hero, 0.0, 0.0)
        // 卸下时清掉所有"骑乘中"物品 (点它卸下/丢掉它自动卸下 都走这里)
        call WG_ClearRidingItems(hero)
    endif
    if mount != null then
        call RemoveUnit(mount)
    endif
    set wg_riderMount[slot] = null
    // 移除召唤物 (只删确实是召唤物的: userdata 2000)
    if wg_riderSum1[slot] != null then
        if GetUnitUserData(wg_riderSum1[slot]) == 2000 then
            call RemoveUnit(wg_riderSum1[slot])
        endif
        set wg_riderSum1[slot] = null
    endif
    if wg_riderSum2[slot] != null then
        if GetUnitUserData(wg_riderSum2[slot]) == 2000 then
            call RemoveUnit(wg_riderSum2[slot])
        endif
        set wg_riderSum2[slot] = null
    endif
    set wg_riderEgg[slot] = -1
    set wg_riderRiding[slot] = false
    set wg_riderDied[slot] = false
    set wg_riderCd[slot] = 0.0
    if showMsg then
        call WG_MountMessage(p, "已取消骑乘")
    endif
endfunction

// 按英雄卸下坐骑 (使用/丢弃坐骑蛋、聊天命令都走这里)
function WG_UnrideMount takes unit hero returns nothing
    local integer slot
    if hero == null or GetUnitTypeId(hero) == 0 then
        return
    endif
    set slot = WG_SlotOfExisting(hero)
    if slot < 0 or not wg_riderRiding[slot] then
        call WG_MountMessage(GetOwningPlayer(hero), "这个英雄当前没有骑乘坐骑")
        return
    endif
    call WG_UnrideSlot(slot, true)
endfunction

// 聊天命令 unride: 卸下"当前选中英雄"的坐骑
function WG_UnrideForPlayer takes player p returns nothing
    local unit hero = WG_GetHero(p)
    if hero == null then
        call WG_MountMessage(p, "请先选中要下坐骑的英雄")
        return
    endif
    call WG_UnrideMount(hero)
    set hero = null
endfunction

// 召唤物跟随英雄 (模仿伏魔战记: 空闲且距离远时, 命令其移动到英雄处)
//   offsetDeg: 相对英雄的偏移角度 (让两只召唤物分开, 不重叠)
function WG_FollowSummon takes unit d, unit hero, real offsetDeg returns nothing
    local real dx
    local real dy
    local real dist
    local real tx
    local real ty
    if d == null or GetUnitTypeId(d) == 0 then
        return
    endif
    if IsUnitType(d, UNIT_TYPE_DEAD) then
        return
    endif
    // 仅在空闲时下移动命令 (正在攻击时不打断)
    if GetUnitCurrentOrder(d) != 0 then
        return
    endif
    set dx = GetUnitX(hero) - GetUnitX(d)
    set dy = GetUnitY(hero) - GetUnitY(d)
    set dist = SquareRoot(dx * dx + dy * dy)
    if dist > 250.0 then
        // 目标点 = 英雄位置 + 偏移 (避免两只召唤物叠在同一点)
        set tx = GetUnitX(hero) + 120.0 * Cos(offsetDeg * bj_DEGTORAD)
        set ty = GetUnitY(hero) + 120.0 * Sin(offsetDeg * bj_DEGTORAD)
        call IssuePointOrder(d, "move", tx, ty)
    endif
endfunction

// 坐骑同步: 坐骑跟随英雄 (高频, 消除跳帧卡顿)
//   伏魔战记用 0.04s 周期做 SetUnitX/Y 跟随; 本工程用 0.03s 更顺滑。
//   注意: 不要每帧 SetUnitLifeBJ (会造成血条闪烁/开销) —— 无敌由 SetUnitInvulnerable 保证。
function WG_MountSync takes nothing returns nothing
    local integer slot = 0
    local player p
    local unit mount
    local unit hero
    local integer idx
    local boolean anyActive = false
    loop
        exitwhen slot >= WG_MAX_RIDERS
        if wg_riderRiding[slot] then
            set anyActive = true
            set mount = wg_riderMount[slot]
            set hero = wg_riderHero[slot]
            if hero != null then
                set p = GetOwningPlayer(hero)
            else
                set p = Player(0)
            endif
            // 三种情况都要自愈: 句柄失效 / 单位已死(尸体还没消失) / 被引擎替换
            if mount == null or GetUnitTypeId(mount) == 0 or IsUnitType(mount, UNIT_TYPE_DEAD) then
                // 原地重建, 不掉骑乘 (静默处理: 不再弹提示)
                set wg_riderDied[slot] = false
                set mount = WG_SpawnMount(hero, slot, wg_riderEgg[slot])
                if mount == null then
                    call WG_UnrideSlot(slot, false)
                    call WG_MountMessage(p, "坐骑无法恢复，已卸下")
                endif
            else
                // 英雄句柄失效(被作者脚本换掉/删除) -> 在本玩家单位里找"带着同一个蛋"的英雄
                //   接手；找不到才卸下。**不能**用 WG_GetHero: 它返回"当前选中单位"，
                //   多英雄时会把坐骑接到别的英雄身上。
                if hero == null or GetUnitTypeId(hero) == 0 then
                    set hero = WG_FindHeroWithEgg(p, wg_riderEgg[slot], slot)
                    if hero != null then
                        call WG_AdoptHero(slot, hero)
                    endif
                endif
                // 英雄死亡/不存在 -> 自动取消骑乘
                if hero == null or GetUnitTypeId(hero) == 0 then
                    call WG_UnrideSlot(slot, false)
                    call WG_MountMessage(p, "骑乘的英雄已消失，坐骑已卸下")
                elseif IsUnitType(hero, UNIT_TYPE_DEAD) then
                    // 阵亡一律卸下坐骑(保留坐骑会出 bug); 复活后玩家自己点坐骑蛋再上马
                    call WG_MountMessage(p, GetUnitName(hero) + " 阵亡，已自动卸下坐骑")
                    call WG_UnrideSlot(slot, false)
                else
                    // 坐骑跟随英雄位置 (瞬移式贴合, 高频周期消除视觉跳帧)
                    call SetUnitX(mount, GetUnitX(hero))
                    call SetUnitY(mount, GetUnitY(hero))
                    // 朝向: 无条件跟英雄一致。伏魔战记 Trig_PetC1 就是无条件
                    //   SetUnitFacing —— 之前"只在空闲时同步"会让龙头锁死在攻击目标上,
                    //   与英雄移动方向不一致(玩家反馈的"龙头锁定")。
                    call SetUnitFacing(mount, GetUnitFacing(hero))
                    // 持续抬高 (地面单位 SetUnitFlyHeight 会被 SetUnitX/Y 重置)
                    set idx = wg_riderEgg[slot]
                    if idx >= 0 and idx < wg_eggCount then
                        call SetUnitFlyHeight(mount, wg_eggHeight[idx], 0.0)
                        // CRITICAL: 英雄高度也必须每帧重设! 否则英雄会被重置为地面单位,
                        //   坐骑/小龙的 ground 溅射会打到英雄 (蓝龙减速+伤害, 英雄易死)。
                        call SetUnitFlyHeight(hero, wg_eggHeroHeight[idx], 0.0)
                    endif
                    // 持续维持无敌 (防止被异常杀死; 不重设生命值, 避免血条闪烁)
                    call SetUnitInvulnerable(mount, true)
                    // 召唤物空闲时跟随英雄 (自然跟随, 不瞬移; 两只分开避免重叠)
                    call WG_FollowSummon(wg_riderSum1[slot], hero, 0.0)
                    call WG_FollowSummon(wg_riderSum2[slot], hero, 180.0)
                endif
            endif
        endif
        set slot = slot + 1
    endloop
    if not anyActive and wg_mountTimer != null then
        call PauseTimer(wg_mountTimer)
    endif
endfunction

function WG_ListMounts takes player p returns nothing
    local integer i = 0
    call WG_MountMessage(p, "坐骑蛋列表:")
    loop
        exitwhen i >= wg_eggCount
        call WG_MountMessage(p, "  " + WG_IdStr(wg_eggItem[i]) + "  " + wg_eggName[i])
        set i = i + 1
    endloop
    call WG_MountMessage(p, "用法: mount <名称或ID> 添加蛋, 使用蛋骑乘, 点击\"取消骑乘\"变回蛋")
endfunction

//---------------------------------------------------------------------------
// 按名称/ID 查找并添加
//---------------------------------------------------------------------------
function WG_GiveWingByName takes player p, string key returns nothing
    // >>> GENERATED:BEGIN wing_names (wings_config.py) >>>
    if WG_StrEqCI(key, "堕落天使之翼") or WG_StrEqCI(key, "i100") then
        call WG_AddWing(p, 'I100')
    elseif WG_StrEqCI(key, "炽天使之翼") or WG_StrEqCI(key, "i101") then
        call WG_AddWing(p, 'I101')
    elseif WG_StrEqCI(key, "恶魔之翼") or WG_StrEqCI(key, "i102") then
        call WG_AddWing(p, 'I102')
    elseif WG_StrEqCI(key, "星魂之力") or WG_StrEqCI(key, "i104") then
        call WG_AddWing(p, 'I104')
    // >>> GENERATED:END wing_names <<<
    else
        call WG_Message(p, "未找到翅膀: " + key + "（输入 wings 查看列表）")
    endif
endfunction

function WG_GiveMountByName takes player p, string key returns nothing
    local integer i = 0
    loop
        exitwhen i >= wg_eggCount
        if WG_StrEqCI(wg_eggName[i], key) or WG_StrEqCI(WG_IdStr(wg_eggItem[i]), key) then
            call WG_AddMountEgg(p, wg_eggItem[i])
            return
        endif
        set i = i + 1
    endloop
    call WG_MountMessage(p, "未找到坐骑: " + key + "（输入 mounts 查看列表）")
endfunction

//---------------------------------------------------------------------------
// 使用物品 (EVENT_PLAYER_UNIT_USE_ITEM)
//   使用坐骑蛋 -> 骑乘 + 蛋变成"取消骑乘"物品
//   使用"取消骑乘"物品 -> 取消骑乘 + 变回坐骑蛋
//---------------------------------------------------------------------------
function WG_OnUseItem takes nothing returns nothing
    local item it = GetManipulatedItem()
    local unit u = GetTriggerUnit()
    local player p = GetOwningPlayer(u)
    local integer slot = WG_SlotOfExisting(u)
    local integer itemId = GetItemTypeId(it)
    local integer idx = WG_EggIndex(itemId)

    if idx >= 0 then
        // === 使用坐骑蛋 -> 骑乘 ===
        // 蛋**不再被消耗/替换** —— 它本身就是"取消骑乘"的按钮 (骑乘中再点一次即取消)。
        // 以前那套"蛋 -> 骑乘中物品"会连带出一堆问题: 多余物品、被脚本移除的物品又被
        // 引擎丢到地上一份、换坐骑时旧的"骑乘中"物品没清导致重复。现在这些都不存在了。
        // ⚠ 状态按英雄算: 用蛋的这个单位就是骑手, 别的英雄骑着不影响。
        if slot >= 0 and wg_riderRiding[slot] then
            if wg_riderEgg[slot] == idx then
                // 同一个蛋 -> 取消骑乘
                call WG_UnrideSlot(slot, true)
            else
                // 别的蛋 -> 换坐骑
                call WG_UnrideSlot(slot, true)
                call WG_RideMount(u, idx, wg_eggName[idx])
            endif
        else
            call WG_RideMount(u, idx, wg_eggName[idx])
        endif
    endif

    set it = null
    set u = null
endfunction

//---------------------------------------------------------------------------
// 丢掉坐骑蛋 == 主动下坐骑: 自动取消骑乘 (蛋就留在地上)
//---------------------------------------------------------------------------
function WG_OnDropItem takes nothing returns nothing
    local item it = GetManipulatedItem()
    local unit u = GetTriggerUnit()
    local player p = GetOwningPlayer(u)
    local integer slot = WG_SlotOfExisting(u)
    local integer idx = WG_EggIndex(GetItemTypeId(it))

    if idx >= 0 and slot >= 0 and wg_riderRiding[slot] and wg_riderEgg[slot] == idx then
        call WG_UnrideSlot(slot, true)
        call WG_MountMessage(p, "坐骑蛋被丢下，已自动取消骑乘")
    endif

    set it = null
    set u = null
endfunction

function WG_IsExclusiveArtifact takes integer itemId returns boolean
    return itemId == 'I107' or itemId == 'I108' or itemId == 'I109'
endfunction

function WG_HasOtherExclusiveArtifact takes unit u, item except returns boolean
    local integer i = 0
    local integer bagSize = 0
    local item current
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    loop
        exitwhen i >= 6
        set current = UnitItemInSlot(u, i)
        if current != null and current != except and WG_IsExclusiveArtifact(GetItemTypeId(current)) then
            set current = null
            return true
        endif
        set i = i + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set i = 0
    loop
        exitwhen i >= bagSize or i >= 30
        set current = UnitItemInBagSlot(u, i)
        if current != null and current != except and WG_IsExclusiveArtifact(GetItemTypeId(current)) then
            set current = null
            return true
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 9
        set current = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(i))
        if current != null and current != except and WG_IsExclusiveArtifact(GetItemTypeId(current)) then
            set current = null
            return true
        endif
        set i = i + 1
    endloop
    set current = null
    return false
endfunction

function WG_UnitCarriesItem takes unit u, item it returns boolean
    local integer i = 0
    local integer bagSize = 0
    if u == null or it == null then
        return false
    endif
    loop
        exitwhen i >= 6
        if UnitItemInSlot(u, i) == it then
            return true
        endif
        set i = i + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set i = 0
    loop
        exitwhen i >= bagSize or i >= 30
        if UnitItemInBagSlot(u, i) == it then
            return true
        endif
        set i = i + 1
    endloop
    set i = 0
    loop
        exitwhen i >= 9
        if BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(i)) == it then
            return true
        endif
        set i = i + 1
    endloop
    return false
endfunction

function WG_EnforceArtifactExclusivity takes unit u, item it returns nothing
    local real x
    local real y
    if u == null or it == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if not WG_UnitCarriesItem(u, it) then
        return
    endif
    if not WG_HasOtherExclusiveArtifact(u, it) then
        return
    endif
    set x = GetUnitX(u) + 64.0 * Cos(GetUnitFacing(u) * bj_DEGTORAD)
    set y = GetUnitY(u) + 64.0 * Sin(GetUnitFacing(u) * bj_DEGTORAD)
    call UnitRemoveItem(u, it)
    call SetItemPosition(it, x, y)
endfunction

function WG_OnArtifactPickup takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item it = GetManipulatedItem()
    if u == null or it == null or not WG_IsExclusiveArtifact(GetItemTypeId(it)) then
        set u = null
        set it = null
        return
    endif
    call TriggerSleepAction(0.05)
    call WG_EnforceArtifactExclusivity(u, it)
    set u = null
    set it = null
endfunction

//---------------------------------------------------------------------------
// 聊天命令
//---------------------------------------------------------------------------
// 诊断命令 wginfo: 逐个列出该玩家每个英雄的"翅膀物品 / 隐藏魔法书"状态。
//   技能栏里看不到光环是**正常的**(书被 SetPlayerAbilityAvailable 隐藏了),
//   所以这里直接看"书挂上没有": 书OK = 光环/被动已经在身上了。
// 在世界里标一个点（**诊断用**）：飘一行字 + 点上一个特效。
//   用法：`wginfo` 会把"死亡之指最近一次施法记录的两个点"标出来，
//   一眼就能看出"闪电画在哪"和"脚本以为的坐标"哪个错了。
function WG_FingerMarker takes real x, real y, string txt, integer r, integer g, integer b returns nothing
    local texttag tt = CreateTextTag()
    local effect e = AddSpecialEffect("Abilities\\Spells\\Other\\Aneu\\AneuTarget.mdl", x, y)
    call DestroyEffect(e)
    call SetTextTagText(tt, txt, 0.024)
    call SetTextTagPos(tt, x, y, 120.0)
    call SetTextTagColor(tt, r, g, b, 255)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 6.0)
    call SetTextTagFadepoint(tt, 5.0)
    set e = null
    set tt = null
endfunction

function WG_ReportWings takes player p returns nothing
    local integer pid = GetPlayerId(p)
    local integer i
    local integer found = 0
    local string s
    local unit u
    local timer avatarTimer
    call GroupEnumUnitsOfPlayer(bj_lastCreatedGroup, p, null)
    loop
        set u = FirstOfGroup(bj_lastCreatedGroup)
        exitwhen u == null
        call GroupRemoveUnit(bj_lastCreatedGroup, u)
        if IsUnitType(u, UNIT_TYPE_HERO) then
            set found = found + 1
            set s = GetUnitName(u) + ":"
            set i = 0
            loop
                exitwhen i >= wg_wingCount
                if WG_HasItemOfType(u, wg_wingItem[i]) then
                    set s = s + " " + WG_IdStr(wg_wingItem[i])
                    // 有的翅膀没有书（wg_wingBook[i] = 0，例如星魂之力）→ 不打印这一项
                    if wg_wingBook[i] != 0 then
                        if GetUnitAbilityLevel(u, wg_wingBook[i]) > 0 then
                            set s = s + "(书OK)"
                        else
                            set s = s + "(书缺失)"
                        endif
                    endif
                    if wg_wingBook2[i] != 0 then
                        if GetUnitAbilityLevel(u, wg_wingBook2[i]) > 0 then
                            set s = s + "(书2OK)"
                        else
                            set s = s + "(书2缺)"
                        endif
                    endif
                endif
                set i = i + 1
            endloop
            call WG_MountMessage(p, s)
            // 逐个技能实测: 魔法书只把技能"装"进去, 到底哪些真的挂到单位身上,
            //   用 GetUnitAbilityLevel 一看就知道(每本魔法书实测只挂前 3 个)。
            set s = "DefenseType=" + I2S(BlzGetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE))
            set s = s + " AvatarLevel=" + I2S(GetUnitAbilityLevel(u, WG_AVATAR_ABILITY))
            set s = s + " Type=" + WG_IdStr(GetUnitTypeId(u))
            set s = s + " AttackType1=" + I2S(BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 0))
            set s = s + " AttackType2=" + I2S(BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 1))
            set s = s + " Range1=" + R2S(BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 0))
            set s = s + " Range2=" + R2S(BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 1))
            set s = s + " Cooldown1=" + R2S(BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN, 0))
            set s = s + " Cooldown2=" + R2S(BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN, 1))
            set s = s + " Attack1On=" + WG_BoolStr(BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 0))
            set s = s + " Attack2On=" + WG_BoolStr(BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 1))
            set s = s + " Attack1Show=" + WG_BoolStr(BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACK_SHOW_UI, 0))
            set s = s + " Attack2Show=" + WG_BoolStr(BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACK_SHOW_UI, 1))
            if wg_avatarTable != null then
                set avatarTimer = LoadTimerHandle(wg_avatarTable, GetHandleId(u), 0)
                set s = s + " AvatarActive=" + WG_BoolStr(avatarTimer != null)
                set avatarTimer = null
            else
                set s = s + " AvatarActive=false"
            endif
            set s = s + " Ranged=" + WG_BoolStr(IsUnitType(u, UNIT_TYPE_RANGED_ATTACKER))
            call WG_MountMessage(p, s)
            // >>> GENERATED:BEGIN wing_debug (wings_config.py) >>>
            set s = "技能 堕落[邪恶" + I2S(GetUnitAbilityLevel(u, 'W070'))
            set s = s + " 闪避" + I2S(GetUnitAbilityLevel(u, 'W072')) + "]"
            set s = s + " 炽天使[辉煌" + I2S(GetUnitAbilityLevel(u, 'W073'))
            set s = s + " 治疗" + I2S(GetUnitAbilityLevel(u, 'W074'))
            set s = s + " 展示" + I2S(GetUnitAbilityLevel(u, 'W079'))
            set s = s + " 重生" + I2S(GetUnitAbilityLevel(u, 'W075')) + "]"
            set s = s + " 恶魔[命令" + I2S(GetUnitAbilityLevel(u, 'W076'))
            set s = s + " 耐久" + I2S(GetUnitAbilityLevel(u, 'W077'))
            set s = s + " 暴击" + I2S(GetUnitAbilityLevel(u, 'W078')) + "]"
            // >>> GENERATED:END wing_debug <<<
            call WG_MountMessage(p, s)
            // 光环 buff 实测: 光环如果真的挂在单位身上, 对应 buff 会出现在单位上,
            //   用 GetUnitAbilityLevel(单位, buffID) 就能查出来(缓冲也是"技能"的一种)。
            // 治疗=治疗光环的 buff(原版 Boar, 被 war3map.w3h 覆盖了名称/图标);
            // 阿克蒙德=强击光环 buff(BEar) —— 那条**已经确认能显示图标**, 拿它当对照:
            //   如果 阿克蒙德=1 而 治疗=0, 说明治疗光环这个光环类型根本不挂 buff。
            // 治疗那栏查的是**展示光环**挂的 buff（治疗光环的图标就是它贡献的；
            //   W074 的再生光环引擎不挂 buff，所以查 Boar 永远是 0，别被那个 0 误导）。
            // >>> GENERATED:BEGIN buff_debug (wings_config.py) >>>
            set s = "buff 治疗图标=" + I2S(GetUnitAbilityLevel(u, 'B644'))
            set s = s + " 阿克蒙德=" + I2S(GetUnitAbilityLevel(u, 'B641'))
            set s = s + " 邪恶=" + I2S(GetUnitAbilityLevel(u, 'BUau'))
            set s = s + " 吸血=" + I2S(GetUnitAbilityLevel(u, 'BUav'))
            set s = s + " 辉煌=" + I2S(GetUnitAbilityLevel(u, 'BHab'))
            set s = s + " 命令=" + I2S(GetUnitAbilityLevel(u, 'BOac'))
            set s = s + " 耐久=" + I2S(GetUnitAbilityLevel(u, 'BOae'))
            set s = s + " 邪恶=" + I2S(GetUnitAbilityLevel(u, 'B646'))
            set s = s + " 吸血=" + I2S(GetUnitAbilityLevel(u, 'B647'))
            set s = s + " 辉煌=" + I2S(GetUnitAbilityLevel(u, 'B648'))
            set s = s + " 命令=" + I2S(GetUnitAbilityLevel(u, 'B649'))
            set s = s + " 耐久=" + I2S(GetUnitAbilityLevel(u, 'B64A'))
            set s = s + " 蛮撞=" + I2S(GetUnitAbilityLevel(u, 'B64B'))
            // >>> GENERATED:END buff_debug <<<
            call WG_MountMessage(p, s)
            // 死亡之指自检：最近一次施法的落点信息（排查"闪电位置不对"用）
            //   距离 = 施法者与目标的实际距离；两个坐标都是脚本读到的真实值。
            set s = "|cffcc00ff[死亡之指]|r 技能等级 " + I2S(GetUnitAbilityLevel(u, WG_FINGER_ABILITY))
            set s = s + "  上次目标=" + wg_fingerLastTarget
            set s = s + "  距离=" + I2S(R2I(wg_fingerLastDist))
            set s = s + "  施法者=(" + I2S(R2I(wg_fingerLastX1)) + "," + I2S(R2I(wg_fingerLastY1)) + ")"
            set s = s + "  目标点=(" + I2S(R2I(wg_fingerLastX2)) + "," + I2S(R2I(wg_fingerLastY2)) + ")"
            call WG_MountMessage(p, s)
            set s = s + "  技能目标点=(" + I2S(R2I(wg_fingerLastTX)) + "," + I2S(R2I(wg_fingerLastTY)) + ")"
            set s = s + "  镜头=(" + I2S(R2I(GetCameraTargetPositionX())) + "," + I2S(R2I(GetCameraTargetPositionY())) + ")"
            call WG_MountMessage(p, s)
            // 把脚本记下的那两个点**在世界里标出来**（红=施法者记录点，黄=目标记录点，各 6 秒）。
            //   跑一下就能一眼看出："闪电画在哪"和"脚本以为在哪"到底哪个错了。
            call WG_FingerMarker(wg_fingerLastX1, wg_fingerLastY1, "记录:施法者", 255, 60, 60)
            call WG_FingerMarker(wg_fingerLastX2, wg_fingerLastY2, "记录:目标", 255, 220, 60)
            // 掠夺（阿克蒙德之手）自检：手上有没有这件装备 / 本图开没开
            if WG_HasHandItem(u) then
                set s = "|cffff8800[掠夺]|r 持有魔神之握 ✓"
                if WG_PLUNDER_ENABLE > 0 then
                    set s = s + "  击杀敌人时按等级掠夺金币（生命 >= "
                    set s = s + I2S(R2I(WG_PLUNDER_MIN_HP)) + "，非英雄 "
                    set s = s + I2S(WG_PLUNDER_BASE) + "+等级*" + I2S(WG_PLUNDER_PER_LV)
                    set s = s + "，英雄 " + I2S(WG_PLUNDER_HERO_BASE) + "+等级*"
                    set s = s + I2S(WG_PLUNDER_HERO_PER_LV) + "，都 /" + I2S(WG_PLUNDER_DIV) + "）"
                else
                    set s = s + "，但本图配置里关着（plunder_enable=0）"
                endif
                call DisplayTimedTextToPlayer(p, 0, 0, 15.0, s)
            endif
        endif
    endloop
    if found == 0 then
        call WG_MountMessage(p, "没有找到英雄")
    endif
    set u = null
endfunction

// 找到单位身上带着的翅膀索引（没有就 -1）
function WG_HpWing takes unit u returns integer
    local integer i = 0
    if u == null then
        return -1
    endif
    loop
        exitwhen i >= wg_wingCount
        if WG_HasItemOfType(u, wg_wingItem[i]) then
            return i
        endif
        set i = i + 1
    endloop
    return -1
endfunction

// 诊断命令 wghp: 回血量实测。第一次输入记基准，隔 10 秒左右再输入一次看净变化。
//   以前只测"WG_GetHero"，测量对象含糊（选中别的单位时会测到没翅膀的单位，
//   让人以为光环失效）。现在明确测"带着翅膀的那个单位"，并在消息里写清楚：
//   哪个翅膀、哪个单位、魔法书在不在身上。
//   把一个 3 万血英雄 10 秒回 9000 换算成 3%/秒，一眼就知道光环有没有生效。
function WG_HpProbe takes player p returns nothing
    local unit u = WG_GetSelectedUnit(p)
    local unit h
    local unit sel
    local integer pid = GetPlayerId(p)
    local integer wi = -1
    local real now
    local real dt
    local string s
    // 优先"选中的单位"，但它必须带着翅膀；否则找玩家手上任意带翅膀的单位；
    // 都没有才退回 WG_GetHero（没有翅膀时至少还能看血量）
    set wi = WG_HpWing(u)
    if wi < 0 then
        set u = null
        call GroupEnumUnitsOfPlayer(bj_lastCreatedGroup, p, null)
        loop
            set h = FirstOfGroup(bj_lastCreatedGroup)
            exitwhen h == null
            call GroupRemoveUnit(bj_lastCreatedGroup, h)
            if WG_HpWing(h) >= 0 then
                set u = h
                set wi = WG_HpWing(h)
                call GroupClear(bj_lastCreatedGroup)
            endif
        endloop
    endif
    if u == null then
        set u = WG_GetHero(p)
    endif
    if u == null then
        call WG_MountMessage(p, "请先选中一个单位")
        return
    endif
    set now = GetUnitState(u, UNIT_STATE_LIFE)
    if wi >= 0 then
        set s = wg_wingName[wi] + " 载体「" + GetUnitName(u) + "」"
        if wg_wingBook[wi] != 0 then
            if GetUnitAbilityLevel(u, wg_wingBook[wi]) > 0 then
                set s = s + "[书OK]"
            else
                set s = s + "[书缺]"
            endif
        endif
    else
        set s = "「" + GetUnitName(u) + "」(没带翅膀)"
    endif
    set s = s + " 血量 " + I2S(R2I(now)) + " / 上限 " + I2S(R2I(GetUnitState(u, UNIT_STATE_MAX_LIFE)))
    if wg_hpBase[pid] <= 0.0 then
        set wg_hpBase[pid] = now
        set wg_hpTime[pid] = TimerGetElapsed(wg_gameTimer)
        call WG_MountMessage(p, s + "（已记基准，隔 10 秒左右再输入一次 wghp 看回血量）")
    else
        set dt = TimerGetElapsed(wg_gameTimer) - wg_hpTime[pid]
        if dt <= 0.0 then
            set dt = 1.0
        endif
        set s = s + "，间隔 " + I2S(R2I(dt)) + " 秒"
        set s = s + "，净变化 " + I2S(R2I(now - wg_hpBase[pid]))
        set s = s + "（约 " + I2S(R2I((now - wg_hpBase[pid]) / dt)) + "/秒）"
        // 设计值是"每秒最大生命 3%"，这里顺手把它算出来给玩家对照
        set s = s + "，3%/秒应为 " + I2S(R2I(GetUnitState(u, UNIT_STATE_MAX_LIFE) * 0.03 * dt))
        call WG_MountMessage(p, s)
        set wg_hpBase[pid] = now
        set wg_hpTime[pid] = TimerGetElapsed(wg_gameTimer)
    endif
    // 如果当前选中的是另一个单位，把它也报一下（光环是有范围的，可以对照）
    set sel = WG_GetSelectedUnit(p)
    if sel != null and sel != u then
        set s = "另：选中单位「" + GetUnitName(sel) + "」血量 "
        set s = s + I2S(R2I(GetUnitState(sel, UNIT_STATE_LIFE))) + " / "
        set s = s + I2S(R2I(GetUnitState(sel, UNIT_STATE_MAX_LIFE)))
        call WG_MountMessage(p, s)
    endif
    set u = null
    set sel = null
endfunction

function WG_OnChat takes nothing returns nothing
    local string s = GetEventPlayerChatString()
    local player p = GetTriggerPlayer()
    local integer len = StringLength(s)
    local string cmd
    local string arg
    local integer spacePos = -1
    local integer i = 0
    local unit u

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

    // mount / wing: 添加坐骑蛋 / 翅膀 (按名称或 ID)
    //   ⚠ 本系统**不再监听 additem**: additem 交给装备浏览器(scripts/item-browser)统一处理。
    //     以前两个脚本都监听 additem, 于是同一个名字会加出两件东西、弹两条提示
    //     (例如 additem 红龙 -> 我们的"红龙蛋" + 浏览器的"红龙之卵")。
    if WG_StrEqCI(cmd, "mount") then
        call WG_GiveMountByName(p, arg)
    elseif WG_StrEqCI(cmd, "wing") then
        call WG_GiveWingByName(p, arg)
    // hand: 给选中的英雄发一件阿克蒙德之手
    //   掠夺被动挂在它身上；像 LT 这种没注入物品浏览器的图，这是唯一的入口（测试/自用）
    elseif WG_StrEqCI(cmd, "hand") or WG_StrEqCI(cmd, "ak") then
        set u = WG_GetHero(p)
        if u == null then
            call WG_MountMessage(p, "请先选中一个英雄")
        else
            call UnitAddItemById(u, WG_HAND_ITEM)
            call WG_MountMessage(p, GetUnitName(u) + " 获得 魔神之握")
        endif
    // unride: 卸下坐骑 (物品之外的备用入口)
    elseif WG_StrEqCI(cmd, "unride") then
        call WG_UnrideForPlayer(p)
    // wginfo: 自检 (翅膀物品 / 隐藏魔法书 / 重生冷却)
    elseif WG_StrEqCI(cmd, "wginfo") then
        call WG_ReportWings(p)
    // wghp: 回血量实测 (第一次记基准, 隔 10 秒再输入看净变化)
    elseif WG_StrEqCI(cmd, "wghp") then
        call WG_HpProbe(p)
    endif
    set u = null
endfunction

//---------------------------------------------------------------------------
// 初始化
//---------------------------------------------------------------------------
function WG_InitData takes nothing returns nothing
    // 参数对齐伏魔战记 (Trig_PetA1 数组):
    //   坐骑高度 = arr[600+idx] = 260; 英雄高度 = arr[400+idx]; 缩放 = arr[idx]%
    //   缩放用 SetUnitScalePercent(u, s*100, 100, 100) —— 仅 X 轴 (同伏魔战记)!
    //   凤凰 h01D: 缩放130%, 坐骑高260, 英雄高270
    //   龙 n02L/M/N/P: 缩放140%, 坐骑高260, 英雄高240/250
    //   坐骑单位 = 自定义单位 (war3map.w3u, 完全照抄伏魔战记: 同模型 + 同属性)
    // 模型再放大 20% (玩家反馈偏小): 凤凰 0.78 -> 0.936, 龙 0.84 -> 1.008
    //   注意: 只放大坐骑本体; 召唤的小龙仍是 48%(绝对), 所以相对坐骑会更小一点。
    // >>> GENERATED:BEGIN mount_table (wings_config.py) >>>
    set wg_eggCount = 0
    // >>> GENERATED:END mount_table <<<
    // 骑手槽位表: 英雄句柄 -> 槽位 (按英雄记状态, 见 WG_SlotOf)
    if wg_slotTable == null then
        set wg_slotTable = InitHashtable()
    endif

    // --- 翅膀附带效果表 (移植到别的图只改这里) ---
    //   ⚠ 翅膀物品里只放 主动+加速+模型(物品技能列表有 4 个上限);
    //     光环/被动装进下面的"隐藏魔法书", 由 WG_WingSync 加到英雄身上并隐藏。
    // >>> GENERATED:BEGIN wing_table (wings_config.py) >>>
    set wg_wingCount = 4
    set wg_wingItem[0] = 'I100'
    set wg_wingBook[0] = 'W080'
    set wg_wingBook2[0] = 0
    set wg_wingName[0] = "堕落天使之翼"
    set wg_wingItem[1] = 'I101'
    set wg_wingBook[1] = 'W081'
    set wg_wingBook2[1] = 0
    set wg_wingName[1] = "炽天使之翼"
    set wg_wingItem[2] = 'I102'
    set wg_wingBook[2] = 'W082'
    set wg_wingBook2[2] = 0
    set wg_wingName[2] = "恶魔之翼"
    set wg_wingItem[3] = 'I104'
    set wg_wingBook[3] = 0
    set wg_wingBook2[3] = 0
    set wg_wingName[3] = "星魂之力"
    // >>> GENERATED:END wing_table <<<
endfunction

function WG_RegisterChat3 takes nothing returns nothing
    local trigger t = CreateTrigger()
    local integer i = 0
    loop
        exitwhen i > 11
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wing", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "mount", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "unride", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wginfo", false)
        call TriggerRegisterPlayerChatEvent(t, Player(i), "wghp", false)
        set i = i + 1
    endloop
    call TriggerAddAction(t, function WG_OnChat)
    set t = null
endfunction

function WG_RegisterChat2 takes nothing returns nothing
    set wg_regTimer = CreateTimer()
    call TimerStart(wg_regTimer, 0.02, false, function WG_RegisterChat3)
endfunction

function WG_RegisterChat takes nothing returns nothing
    set wg_regTimer = CreateTimer()
    call TimerStart(wg_regTimer, 0.02, false, function WG_RegisterChat2)
endfunction

// 攻击 -> 命令坐骑攻击同一目标 + 召唤两只小龙 (模仿伏魔战记)
//   由英雄攻击触发 (坐骑本身不索敌, 只做视觉跟随)
//   最多保留 2 只 (超出移除最旧的 -> "先知狼"行为)
function WG_OnMountAttack takes nothing returns nothing
    local unit atk = GetAttacker()
    local integer slot
    local integer i
    local unit d
    local real x
    local real y
    local real ang
    // 状态按英雄算: 攻击者必须正好是某个槽位的骑手
    set slot = WG_SlotOfExisting(atk)
    if slot < 0 or not wg_riderRiding[slot] then
        set atk = null
        return
    endif
    // 保险: 该槽位的主人必须就是攻击者本人
    if wg_riderHero[slot] != atk then
        set atk = null
        return
    endif
    // 命令坐骑攻击英雄的目标 (坐骑不自动索敌, 由英雄攻击带动)
    if wg_riderMount[slot] != null then
        call IssueTargetOrder(wg_riderMount[slot], "attack", GetTriggerUnit())
    endif
    // 召唤小龙: 数量/冷却都来自配置 (WG_SUMMON_COUNT / WG_SUMMON_CD)。
    //   WG_SUMMON_COUNT = 0 就是"关掉召唤" —— 战役里用这个档位,
    //   因为"每次攻击召唤小龙"会明显破坏战役平衡。
    if WG_SUMMON_COUNT <= 0 then
        set atk = null
        return
    endif
    // 召唤冷却 (原版伏魔战记 15 秒) —— 每个骑手各算各的
    if TimerGetElapsed(wg_gameTimer) - wg_riderCd[slot] < WG_SUMMON_CD then
        set atk = null
        return
    endif
    set wg_riderCd[slot] = TimerGetElapsed(wg_gameTimer)
    // 移除上一批召唤物 ("先知狼"行为: 新召唤出现, 旧的消失)
    //   ⚠ 必须确认它真的是召唤物。JASS 的 unit 句柄会被回收复用：召唤物死后
    //   变量里残留的旧句柄可能"变成"另一个单位，直接 RemoveUnit 会把坐骑一起删掉
    //   —— 这正是"坐骑过一段时间自己消失"的元凶（和攻击/召唤节奏绑定）。
    //   伏魔战记用 SetUnitUserData(召唤物, 2000) 做标记，这里照做。
    if wg_riderSum1[slot] != null then
        if wg_riderSum1[slot] != wg_riderMount[slot] and GetUnitUserData(wg_riderSum1[slot]) == 2000 then
            call RemoveUnit(wg_riderSum1[slot])
        endif
        set wg_riderSum1[slot] = null
    endif
    if wg_riderSum2[slot] != null then
        if wg_riderSum2[slot] != wg_riderMount[slot] and GetUnitUserData(wg_riderSum2[slot]) == 2000 then
            call RemoveUnit(wg_riderSum2[slot])
        endif
        set wg_riderSum2[slot] = null
    endif
    // 召唤 N 只小龙 (坐骑的缩小副本), 自动攻击 (参数对齐伏魔战记)
    set i = 0
    loop
        exitwhen i >= WG_SUMMON_COUNT or i > 1
        set ang = GetRandomReal(0.0, 270.0)
        set x = GetUnitX(atk) + 200.0 * Cos(ang * bj_DEGTORAD)
        set y = GetUnitY(atk) + 200.0 * Sin(ang * bj_DEGTORAD)
        set d = CreateUnit(GetOwningPlayer(atk), wg_eggUnit[wg_riderEgg[slot]], x, y, GetUnitFacing(atk))
        // 移动速度: 召唤物是"坐骑单位的副本"，用的是原版速度（龙约 320）——
        //   而英雄戴上翅膀后是 +100 移速，召唤物一开打就掉队。
        //   这里直接给它"英雄当前速度 + 50"（引擎自己会按 522 封顶）。
        call SetUnitMoveSpeed(d, GetUnitMoveSpeed(atk) + 50.0)
        call UnitAddAbility(d, 'Aloc')
        call UnitAddAbility(d, 'Amrf')
        // 身份标记 (同伏魔战记): 清理旧召唤物时靠它确认"这确实是召唤物"
        call SetUnitUserData(d, 2000)
        // 缩放: 仅 X 轴。伏魔战记是 80%(相对它满缩放的坐骑), 而我们的坐骑缩放值
        //   是它的 0.6 倍(龙 84% 对应它的 140%), 所以这里必须是 80*0.6 = 48%
        //   才能和伏魔战记的小龙一样小; 写 80 会让小龙跟坐骑一样大。
        call SetUnitScalePercent(d, 48.0, 100.0, 100.0)
        call SetUnitPathing(d, false)
        // 索敌范围: 不要 30000 (全图追怪会把野怪拉走乱跑)。用适中范围, 只打附近目标。
        call SetUnitAcquireRange(d, 700.0)
        // 本工程坐骑是地面单位(龙), 需显式抬高到坐骑高度 (伏魔战记自定义单位自带默认高度, 故无需)
        call SetUnitFlyHeight(d, GetUnitFlyHeight(wg_riderMount[slot]), 0.0)
        // 存活时间 (wg_summonLife): 0 = 不自动消失, 只在下次召唤/卸下时替换
        if wg_summonLife > 0.0 then
            call UnitApplyTimedLife(d, 'BTLF', wg_summonLife)
        endif
        // 召唤物死亡 -> 立刻清空变量 (防句柄回收复用后误删坐骑)
        call TriggerRegisterUnitEvent(wg_deathTrig, d, EVENT_UNIT_DEATH)
        call IssueTargetOrder(d, "attack", GetTriggerUnit())
        if i == 0 then
            set wg_riderSum1[slot] = d
        else
            set wg_riderSum2[slot] = d
        endif
        set i = i + 1
    endloop
    set atk = null
    set d = null
endfunction

//---------------------------------------------------------------------------
// 掠夺（阿克蒙德之手的被动）: **击杀**敌方单位时按目标等级掠夺金币
//   数值与判定**照抄《西方世界的劫难6》**里的「掠夺」脚本（玩家指定的参考图）：
//     条件: 击杀者持有本装备、目标是敌人、非幻象、非召唤物、最大生命 >= WG_PLUNDER_MIN_HP
//     金币: 非英雄 (base + 等级*per_lv + 随机(1..等级)*rand) / div
//           英雄   (hero_base + 等级*hero_per_lv + 随机(1..等级)*hero_rand) / div
//     表现: 目标位置飘绿色「掠夺+N」，然后加金币（原图是 150 高度、1 秒寿命）。
//   ⚠ 第一版做的是"每次攻击 +3 金"（还有一个全局/同目标冷却），玩家实测体感不好 ——
//     打一下给一点金，和被掠夺的目标毫无关系。改成击杀制后"掠夺"才和战果挂钩。
//---------------------------------------------------------------------------
function WG_OnPlunder takes nothing returns nothing
    local unit killer = GetKillingUnitBJ()
    local unit victim = GetTriggerUnit()
    local player p
    local integer lvl
    local integer r
    local integer gold
    local texttag tt
    if WG_PLUNDER_ENABLE <= 0 then
        set killer = null
        set victim = null
        return
    endif
    if killer == null or victim == null then
        set killer = null
        set victim = null
        return
    endif
    // 击杀者必须是"拿着阿克蒙德之手的单位"
    if not WG_HasHandItem(killer) then
        set killer = null
        set victim = null
        return
    endif
    if IsUnitIllusionBJ(victim) or IsUnitIllusionBJ(killer) then
        set killer = null
        set victim = null
        return
    endif
    // 召唤物不算战果（原图同样排除），友军/自己的单位当然也不掠夺
    if IsUnitType(victim, UNIT_TYPE_SUMMONED) then
        set killer = null
        set victim = null
        return
    endif
    if IsUnitAlly(victim, GetOwningPlayer(killer)) then
        set killer = null
        set victim = null
        return
    endif
    // 只掠夺"够格"的目标（原图：最大生命 >= 500，把小鱼小虾挡掉）
    if WG_PLUNDER_MIN_HP > 0.0 then
        if GetUnitState(victim, UNIT_STATE_MAX_LIFE) < WG_PLUNDER_MIN_HP then
            set killer = null
            set victim = null
            return
        endif
    endif
    set lvl = GetUnitLevel(victim)
    if lvl < 1 then
        set lvl = 1
    endif
    set r = GetRandomInt(1, lvl)
    if IsUnitType(victim, UNIT_TYPE_HERO) then
        set gold = (WG_PLUNDER_HERO_BASE + lvl * WG_PLUNDER_HERO_PER_LV + r * WG_PLUNDER_HERO_RAND) / WG_PLUNDER_DIV
    else
        set gold = (WG_PLUNDER_BASE + lvl * WG_PLUNDER_PER_LV + r * WG_PLUNDER_RAND) / WG_PLUNDER_DIV
    endif
    if gold < 1 then
        set gold = 1
    endif
    set p = GetOwningPlayer(killer)
    call AdjustPlayerStateBJ(gold, p, PLAYER_STATE_RESOURCE_GOLD)
    // 绿色飘字「掠夺+N」（原图是 100/100/30 的 0-100 色值 → 这里用 0-255）
    set tt = CreateTextTag()
    call SetTextTagText(tt, "掠夺+" + I2S(gold), 0.023)
    call SetTextTagPos(tt, GetUnitX(victim), GetUnitY(victim), 150.0)
    call SetTextTagVelocity(tt, 0.0, 0.035)
    call SetTextTagColor(tt, 255, 255, 77, 255)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.0)
    call SetTextTagFadepoint(tt, 0.75)
    set tt = null
    set killer = null
    set victim = null
endfunction

//---------------------------------------------------------------------------
// 星魂之力的主动「灰烬雷暴」—— 照抄 194213 里阿克蒙德的 A6V0
//---------------------------------------------------------------------------
// 星魂之力的被动「献祭」—— 伤害由脚本按"最高属性"算（技能本体只留观感，见 gen_wing.py）
//   原版献祭口径：只烧敌人、**不打魔法免疫**、**不打建筑**；伤害类型 = 魔法/魔法（吃魔抗）
//   数值：500 码 / 每 0.5 秒 / 最高属性 × 0.5（想调就改下面这两个数字）
//   ⚠ 星魂之力在 WINGS 表里是第 4 件 → wg_wingItem[3]；以后换了顺序要跟着改。
function WG_OnImmolationUnit takes nothing returns nothing
    local unit u = GetEnumUnit()
    local unit t
    local player p
    local real dmg
    local group g
    if u == null or GetUnitTypeId(u) == 0 or IsUnitType(u, UNIT_TYPE_DEAD) then
        set u = null
        return
    endif
    if wg_wingItem[3] == 0 or not WG_HasItemOfType(u, wg_wingItem[3]) then
        set u = null
        return
    endif
    set p = GetOwningPlayer(u)
    set dmg = I2R(IMaxBJ(IMaxBJ(GetHeroStr(u, true), GetHeroAgi(u, true)), GetHeroInt(u, true))) * 0.5
    set g = CreateGroup()
    call GroupEnumUnitsInRange(g, GetUnitX(u), GetUnitY(u), WG_IMMOLATION_RADIUS, null)
    loop
        set t = FirstOfGroup(g)
        exitwhen t == null
        call GroupRemoveUnit(g, t)
        if not IsUnitType(t, UNIT_TYPE_DEAD) and IsUnitEnemy(t, p) and not IsUnitType(t, UNIT_TYPE_MAGIC_IMMUNE) and not IsUnitType(t, UNIT_TYPE_STRUCTURE) then
            call UnitDamageTarget(u, t, dmg, true, false, ATTACK_TYPE_MAGIC, DAMAGE_TYPE_MAGIC, WEAPON_TYPE_WHOKNOWS)
        endif
    endloop
    call DestroyGroup(g)
    set g = null
    set u = null
    set t = null
endfunction

function WG_OnImmolation takes nothing returns nothing
    call ForGroup(wg_equipGroup, function WG_OnImmolationUnit)
endfunction

//---------------------------------------------------------------------------
// 星魂之力的主动「灰烬雷暴」—— 照抄 194213 里阿克蒙德的 A6V0
//   技能本体是自带的「通道(Channel)」假技能：一点原生效果都没有，全在这里演。
//   一阶：自身回血(200+最高属性*4) → 起手特效 ssw1 + 屏幕震动 → 9 点雷暴环
//        （中心 + 半径 300 的 8 个方向，方向表照抄原码）→ 地形波纹
//        → 500 范围内"敌人且非魔法免疫"吃 400+最高属性*4 混沌/通用伤害
//        → 假单位放一发 500 范围的雷霆一击（减速 8 秒，buff 是照抄的 B642「灰烬之电」）
//   二阶：一阶放完 1 秒**自动**接上（同一个落点）= 假单位引导集群火箭（3 发导弹的视觉），
//        脚本按 0.5 秒的节奏补 3 次 300+最高属性 的落雷伤害（照原码"最多 3 次"）。
//   ⚠ 主属性 = 佩戴者的**最高属性**（含装备加成）；原码里那一项是"智力"。
//     1.24 没有"读取单位主属性"的原生函数，只能三个属性比大小。
//   ⚠ 原码的二阶是靠"e641 受伤害触发器"补伤害的；我们换成正时器（LT 没有那套
//     伤害触发器），节奏/数值/视觉都按原码来。
//---------------------------------------------------------------------------
function WG_AshStat takes unit hero returns integer
    local integer s
    local integer a
    local integer i
    if hero == null then
        return 0
    endif
    if not IsUnitType(hero, UNIT_TYPE_HERO) then
        return 0
    endif
    if WG_ASH_STAT == 1 then
        return GetHeroStr(hero, true)
    endif
    if WG_ASH_STAT == 2 then
        return GetHeroAgi(hero, true)
    endif
    if WG_ASH_STAT == 3 then
        return GetHeroInt(hero, true)
    endif
    // 最高属性（含装备加成）
    set s = GetHeroStr(hero, true)
    set a = GetHeroAgi(hero, true)
    set i = GetHeroInt(hero, true)
    if s >= a and s >= i then
        return s
    endif
    if a >= i then
        return a
    endif
    return i
endfunction

// 在 9 个点上各放一发特效（中心 + 半径 WG_ASH_RING 的 8 个方向）。
//   方向表**照抄原码**：-90 / 90 / 180 / 360 / 270 / -270 / 45 / -45
//   （其中有重复项，所以实际只有 6 个不同方向 —— 这是原图的样子，不"优化"它）
//   原码是"先放 9 发 Stormfall Red、再放 9 发雷霆一击落地"，所以这里也分两趟调用。
function WG_AshRingPass takes real cx, real cy, string fx returns nothing
    local real r = WG_ASH_RING
    local effect e
    set e = AddSpecialEffect(fx, cx, cy)
    call DestroyEffect(e)
    set e = AddSpecialEffect(fx, cx + r * Cos(-90.0 * bj_DEGTORAD), cy + r * Sin(-90.0 * bj_DEGTORAD))
    call DestroyEffect(e)
    set e = AddSpecialEffect(fx, cx + r * Cos(90.0 * bj_DEGTORAD), cy + r * Sin(90.0 * bj_DEGTORAD))
    call DestroyEffect(e)
    set e = AddSpecialEffect(fx, cx + r * Cos(180.0 * bj_DEGTORAD), cy + r * Sin(180.0 * bj_DEGTORAD))
    call DestroyEffect(e)
    set e = AddSpecialEffect(fx, cx + r * Cos(360.0 * bj_DEGTORAD), cy + r * Sin(360.0 * bj_DEGTORAD))
    call DestroyEffect(e)
    set e = AddSpecialEffect(fx, cx + r * Cos(270.0 * bj_DEGTORAD), cy + r * Sin(270.0 * bj_DEGTORAD))
    call DestroyEffect(e)
    set e = AddSpecialEffect(fx, cx + r * Cos(-270.0 * bj_DEGTORAD), cy + r * Sin(-270.0 * bj_DEGTORAD))
    call DestroyEffect(e)
    set e = AddSpecialEffect(fx, cx + r * Cos(45.0 * bj_DEGTORAD), cy + r * Sin(45.0 * bj_DEGTORAD))
    call DestroyEffect(e)
    set e = AddSpecialEffect(fx, cx + r * Cos(-45.0 * bj_DEGTORAD), cy + r * Sin(-45.0 * bj_DEGTORAD))
    call DestroyEffect(e)
    set e = null
endfunction

// 区域伤害（一阶/二阶共用）：照抄原码的过滤条件 = 敌人 且 非魔法免疫（建筑照打）
//   hitfx = 1 时给每个挨打的单位挂一发爆炸特效（原码二阶每次命中都有这一下）
function WG_AshHit takes unit caster, real cx, real cy, integer dmg_base, real mult, integer hitfx returns nothing
    local group g = CreateGroup()
    local unit u
    local player p = GetOwningPlayer(caster)
    local real dmg = I2R(dmg_base) + I2R(WG_AshStat(caster)) * mult
    local effect e
    call GroupEnumUnitsInRange(g, cx, cy, WG_ASH_RADIUS, null)
    loop
        set u = FirstOfGroup(g)
        exitwhen u == null
        call GroupRemoveUnit(g, u)
        if GetUnitTypeId(u) != 0 and IsUnitType(u, UNIT_TYPE_DEAD) == false and IsUnitEnemy(u, p) and IsUnitType(u, UNIT_TYPE_MAGIC_IMMUNE) != true then
            call UnitDamageTarget(caster, u, dmg, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
            if hitfx == 1 then
                set e = AddSpecialEffectTarget("Objects\\Spawnmodels\\Other\\NeutralBuildingExplosion\\NeutralBuildingExplosion.mdl", u, "origin")
                call DestroyEffect(e)
            endif
        endif
    endloop
    call DestroyGroup(g)
    set e = null
    set g = null
    set u = null
endfunction

// 二阶：按 WG_ASH_WAVE_INT 的节奏砸 WG_ASH_WAVE_COUNT 次（原码"最多 3 次"）
function WG_AshWave takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local unit caster = LoadUnitHandle(wg_ashTable, key, 0)
    local real cx = LoadReal(wg_ashTable, key, 1)
    local real cy = LoadReal(wg_ashTable, key, 2)
    local integer left = LoadInteger(wg_ashTable, key, 3)
    if caster == null or GetUnitTypeId(caster) == 0 then
        call FlushChildHashtable(wg_ashTable, key)
        call DestroyTimer(t)
        set t = null
        return
    endif
    call WG_AshHit(caster, cx, cy, WG_ASH_WAVE_DAMAGE, WG_ASH_WAVE_MULT, 1)
    set left = left - 1
    if left <= 0 then
        call FlushChildHashtable(wg_ashTable, key)
        call DestroyTimer(t)
    else
        call SaveInteger(wg_ashTable, key, 3, left)
    endif
    set caster = null
    set t = null
endfunction

// 屏幕震动到点清掉（原码是 sleep 1.0 后 CameraClearNoiseForPlayer）
//   ⚠ 必须写在 WG_AshComboOn **前面** —— 裸 JASS 不支持"先调用后定义"
function WG_AshClearShake takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local player p = LoadPlayerHandle(wg_ashTable, key, 0)
    if p != null then
        call CameraClearNoiseForPlayer(p)
    endif
    call FlushChildHashtable(wg_ashTable, key)
    call DestroyTimer(t)
    set t = null
endfunction

// 一阶放完 WG_ASH_COMBO 秒后**自动接二阶**（时序照原码的 1 秒）：
//   假单位在同一个落点引导集群火箭（视觉）+ 排 3 次落雷伤害
function WG_AshComboOn takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local unit caster = LoadUnitHandle(wg_ashTable, key, 0)
    local player p = LoadPlayerHandle(wg_ashTable, key, 4)
    local real cx = LoadReal(wg_ashTable, key, 1)
    local real cy = LoadReal(wg_ashTable, key, 2)
    local unit d
    local location loc
    local timer t2
    call FlushChildHashtable(wg_ashTable, key)
    call DestroyTimer(t)
    set t = null
    if caster == null or GetUnitTypeId(caster) == 0 then
        // 英雄没了（死了/被移除）：只把屏幕震动清掉
        if p != null then
            call CameraClearNoiseForPlayer(p)
        endif
    else
        call CameraSetEQNoiseForPlayer(p, WG_ASH_SHAKE)
        set d = CreateUnit(p, WG_ASH_DUMMY_ROCKETS, cx, cy, 0.0)
        call UnitAddAbility(d, WG_ASH_ROCKETS)
        call IssuePointOrder(d, "clusterrockets", cx, cy)
        call UnitApplyTimedLife(d, 'BTLF', 4.0)
        set d = null
        set loc = Location(cx, cy)
        call TerrainDeformationRippleBJ(2.0, false, loc, 600.0, 200.0, 100.0, 0.5, 50.0)
        call RemoveLocation(loc)
        set loc = null
        // 落点补 3 次雷暴伤害（原码里集群火箭"最多 3 次"那一档）
        set t2 = CreateTimer()
        call SaveUnitHandle(wg_ashTable, GetHandleId(t2), 0, caster)
        call SaveReal(wg_ashTable, GetHandleId(t2), 1, cx)
        call SaveReal(wg_ashTable, GetHandleId(t2), 2, cy)
        call SaveInteger(wg_ashTable, GetHandleId(t2), 3, WG_ASH_WAVE_COUNT)
        call TimerStart(t2, WG_ASH_WAVE_INT, true, function WG_AshWave)
        set t2 = null
        // 二阶的屏幕震动 1 秒后清掉
        set t2 = CreateTimer()
        call SavePlayerHandle(wg_ashTable, GetHandleId(t2), 0, p)
        call TimerStart(t2, WG_ASH_COMBO, false, function WG_AshClearShake)
        set t2 = null
    endif
    set caster = null
endfunction

// 主入口：一阶（放完 WG_ASH_COMBO 秒后自动接二阶）
//   注册在 EVENT_PLAYER_UNIT_SPELL_EFFECT
function WG_OnAshFall takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local player p
    local unit d
    local timer t
    local location loc
    local effect e
    local real cx
    local real cy
    if GetSpellAbilityId() != WG_ASH_ABILITY then
        set caster = null
        return
    endif
    if caster == null then
        set caster = null
        return
    endif
    call PlaySound("Abilities\\Spells\\Human\\ThunderClap\\ThunderClapCaster.wav")
    if wg_ashTable == null then
        set wg_ashTable = InitHashtable()
    endif
    set p = GetOwningPlayer(caster)
    set cx = GetSpellTargetX()
    set cy = GetSpellTargetY()
    set loc = Location(cx, cy)
    // ===== 一阶：自身回血 + 起手特效 + 9 点雷暴环 + 区域伤害 + 减速 =====
    call SetUnitState(caster, UNIT_STATE_LIFE, GetUnitState(caster, UNIT_STATE_LIFE) + I2R(WG_ASH_HEAL) + I2R(WG_AshStat(caster)) * WG_ASH_HEAL_MULT)
    set e = AddSpecialEffectTarget(WG_ASH_FX_CASTER, caster, "origin")
    call DestroyEffect(e)
    set e = null
    call CameraSetEQNoiseForPlayer(p, WG_ASH_SHAKE)
    call WG_AshRingPass(cx, cy, WG_ASH_FX)
    call WG_AshRingPass(cx, cy, "Abilities\\Spells\\Human\\ThunderClap\\ThunderClapCaster.mdl")
    call TerrainDeformationRippleBJ(2.0, false, loc, 600.0, 200.0, 100.0, 0.5, 50.0)
    call WG_AshHit(caster, cx, cy, WG_ASH_DAMAGE, WG_ASH_STAT_MULT, 0)
    // 假单位在落点放一发 500 范围的雷霆一击 = 减速那一环（buff 是照抄的 B642「灰烬之电」）
    set d = CreateUnit(p, WG_ASH_DUMMY_THUNDER, cx, cy, 0.0)
    call UnitAddAbility(d, WG_ASH_THUNDER)
    call IssueImmediateOrder(d, "thunderclap")
    call UnitApplyTimedLife(d, 'BTLF', 4.0)
    set d = null
    call RemoveLocation(loc)
    set loc = null
    // WG_ASH_COMBO 秒后自动接二阶（同一个落点）
    //   （屏幕震动的清除也交给二阶那一段：这样两段之间不会闪一下）
    set t = CreateTimer()
    call SaveUnitHandle(wg_ashTable, GetHandleId(t), 0, caster)
    call SaveReal(wg_ashTable, GetHandleId(t), 1, cx)
    call SaveReal(wg_ashTable, GetHandleId(t), 2, cy)
    call SavePlayerHandle(wg_ashTable, GetHandleId(t), 4, p)
    call TimerStart(t, WG_ASH_COMBO, false, function WG_AshComboOn)
    set t = null
    set caster = null
endfunction

//---------------------------------------------------------------------------
// 死亡之指（阿克蒙德之手的主动；2026-10-15 玩家定的数值）
//   伤害 = 智力 × WG_FINGER_HERO_MULT（英雄）/ × WG_FINGER_OTHER_MULT（非英雄翻倍）
//   混沌攻击 + 万能伤害类型 → 无视护甲与魔法免疫（技能说明也是这么写的）
//   ⚠ "魔免单位也能被选中"靠的是技能本体：底子换成 Channel 并打开
//     "物理法术 + 万能法术"两位（见 gen_wing.py 的 Ncl3=15）。原来那个
//     Chain Lightning 底子是魔法系指向性技能，点魔免单位时引擎直接拒绝施法，
//     触发器根本不会跑 —— 脚本这边写得再对也没用。
//   冷却固定 15 秒、耗魔固定 100。
//---------------------------------------------------------------------------
// 闪电 0.35 秒后删掉（一次性计时器，天然支持多人同时放）
function WG_FingerBoltFade takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local lightning bolt = LoadLightningHandle(wg_ashTable, key, 5)
    if bolt != null then
        call DestroyLightning(bolt)
    endif
    call FlushChildHashtable(wg_ashTable, key)
    call DestroyTimer(t)
    set t = null
endfunction

function WG_HandSyncUnit takes unit u returns nothing
    local integer key
    local integer abilityId
    local real cooldown
    local real expires
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if not IsUnitType(u, UNIT_TYPE_HERO) then
        return
    endif
    if WG_ITEM_ACTIVE then
        call WG_SyncHandItemAbilities(u)
        return
    endif
    set key = GetHandleId(u)
    if WG_HasHandItem(u) then
        set abilityId = WG_FingerAbilityFor(u)
        if GetUnitAbilityLevel(u, abilityId) == 0 then
            call UnitAddAbility(u, abilityId)
            call UnitMakeAbilityPermanent(u, true, abilityId)
            if abilityId == WG_FINGER_ABILITY then
                call SaveBoolean(wg_handSkillGrantTable, key, 0, true)
            endif
            set expires = LoadReal(wg_handCooldownTable, key, 0)
            set cooldown = expires - TimerGetElapsed(wg_gameTimer)
            if cooldown > 0.0 then
                call BlzStartUnitAbilityCooldown(u, abilityId, cooldown)
            endif
            call FlushChildHashtable(wg_handCooldownTable, key)
        endif
    else
        set abilityId = 0
        if GetUnitAbilityLevel(u, WG_FINGER_ABILITY) > 0 and LoadBoolean(wg_handSkillGrantTable, key, 0) then
            set abilityId = WG_FINGER_ABILITY
        elseif GetUnitAbilityLevel(u, WG_SEALED_FINGER_ABILITY) > 0 then
            set abilityId = WG_SEALED_FINGER_ABILITY
        endif
        if abilityId != 0 then
            set cooldown = BlzGetUnitAbilityCooldownRemaining(u, abilityId)
            if cooldown > 0.0 then
                call SaveReal(wg_handCooldownTable, key, 0, TimerGetElapsed(wg_gameTimer) + cooldown)
            else
                call FlushChildHashtable(wg_handCooldownTable, key)
            endif
            call UnitRemoveAbility(u, abilityId)
            if abilityId == WG_FINGER_ABILITY then
                call RemoveSavedBoolean(wg_handSkillGrantTable, key, 0)
            endif
        endif
    endif
endfunction

function WG_OnHandItemEvent takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item it = GetManipulatedItem()
    local integer key
    local integer abilityId
    local real cooldown
    if u == null or GetUnitTypeId(u) == 0 then
        set it = null
        set u = null
        return
    endif
    call WG_SyncHandItemAbilities(u)
    if not WG_ITEM_ACTIVE and GetTriggerEventId() == EVENT_PLAYER_UNIT_DROP_ITEM and it != null and (GetItemTypeId(it) == WG_HAND_ITEM or GetItemTypeId(it) == 'I107') then
        set abilityId = WG_FINGER_ABILITY
        if GetItemTypeId(it) == 'I107' then
            set abilityId = WG_SEALED_FINGER_ABILITY
        elseif not LoadBoolean(wg_handSkillGrantTable, GetHandleId(u), 0) then
            set abilityId = 0
        endif
        if abilityId != 0 and GetUnitAbilityLevel(u, abilityId) > 0 then
            set key = GetHandleId(u)
            set cooldown = BlzGetUnitAbilityCooldownRemaining(u, abilityId)
            if cooldown > 0.0 then
                call SaveReal(wg_handCooldownTable, key, 0, TimerGetElapsed(wg_gameTimer) + cooldown)
            else
                call FlushChildHashtable(wg_handCooldownTable, key)
            endif
            call UnitRemoveAbility(u, abilityId)
            if abilityId == WG_FINGER_ABILITY then
                call RemoveSavedBoolean(wg_handSkillGrantTable, key, 0)
            endif
        endif
        set it = null
        set u = null
        return
    endif
    call WG_HandSyncUnit(u)
    set it = null
    set u = null
endfunction

function WG_HandInitialUnit takes nothing returns nothing
    call WG_SyncHandItemAbilities(GetEnumUnit())
    call WG_HandSyncUnit(GetEnumUnit())
endfunction

function WG_IsFingerSoulEligible takes unit caster, unit target returns boolean
    local integer ownerId
    if caster == null or target == null then
        return false
    endif
    if GetUnitTypeId(target) == 0 or GetWidgetLife(target) <= 0.405 then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_STRUCTURE) or IsUnitType(target, UNIT_TYPE_MECHANICAL) then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_SUMMONED) or IsUnitIllusion(target) then
        return false
    endif
    set ownerId = GetPlayerId(GetOwningPlayer(target))
    if ownerId == PLAYER_NEUTRAL_PASSIVE then
        return false
    endif
    if IsUnitEnemy(target, GetOwningPlayer(caster)) then
        return true
    endif
    return ownerId == PLAYER_NEUTRAL_AGGRESSIVE
endfunction

function WG_FingerSoulChance takes unit caster, unit target returns integer
    local integer heroChance = WG_HAND_SOUL_HERO_CHANCE
    local integer eliteChance = WG_HAND_SOUL_ELITE_CHANCE
    if WG_HasSealedHandItem(caster) then
        set heroChance = 25
        set eliteChance = 5
    endif
    if IsUnitType(target, UNIT_TYPE_HERO) then
        return heroChance
    endif
    if GetUnitLevel(target) >= WG_HAND_SOUL_MIN_LEVEL then
        return eliteChance
    endif
    if GetUnitState(target, UNIT_STATE_MAX_LIFE) >= WG_HAND_SOUL_MIN_HP then
        return eliteChance
    endif
    return 0
endfunction

function WG_ShowFingerSoulGain takes unit caster returns nothing
    local texttag tt = CreateTextTag()
    if WG_HasSealedHandItem(caster) then
        call SetTextTagText(tt, "封印·魔神之握·夺魂：智力 +1", 0.023)
    else
        call SetTextTagText(tt, "魔神之握·夺魂：智力 +1", 0.023)
    endif
    call SetTextTagPosUnit(tt, caster, 96.0)
    call SetTextTagColor(tt, 204, 0, 255, 255)
    call SetTextTagVelocity(tt, 0.0, 0.035)
    call SetTextTagPermanent(tt, false)
    call SetTextTagLifespan(tt, 1.6)
    call SetTextTagFadepoint(tt, 1.1)
    call SetTextTagVisibility(tt, GetLocalPlayer() == GetOwningPlayer(caster))
    set tt = null
endfunction

function WG_OnFinger takes nothing returns nothing
    local unit caster = GetTriggerUnit()
    local unit target = GetSpellTargetUnit()
    local player p
    local integer stat
    local integer abilityId = GetSpellAbilityId()
    local real dmg
    local real refund
    local lightning bolt
    local timer t
    local boolean awardSoul = false
    local boolean targetKilled = false
    local integer soulChance
    if abilityId != WG_FINGER_ABILITY and abilityId != WG_SEALED_FINGER_ABILITY then
        set caster = null
        return
    endif
    if caster == null or target == null then
        set caster = null
        set target = null
        return
    endif
    if abilityId == WG_SEALED_FINGER_ABILITY and not WG_HasSealedHandItem(caster) then
        set caster = null
        set target = null
        return
    endif
    if wg_ashTable == null then
        set wg_ashTable = InitHashtable()
    endif
    set p = GetOwningPlayer(caster)
    // ⚠ Channel 本体**没有"目标许可表"**（详见 gen_wing.py 的注释）：自己 / 友军 /
    //   中立被动单位也能被点中。所以这里兜一层 —— 不是敌方就把魔按**当前档**退回去、
    //   提示一句，不放伤害（冷却没法单独清，这条算已知代价）。
    if not IsUnitEnemy(target, p) and GetPlayerId(GetOwningPlayer(target)) != PLAYER_NEUTRAL_PASSIVE and GetPlayerId(GetOwningPlayer(target)) != PLAYER_NEUTRAL_AGGRESSIVE then
        set refund = I2R(WG_FINGER_MANA)
        call SetUnitState(caster, UNIT_STATE_MANA, GetUnitState(caster, UNIT_STATE_MANA) + I2R(R2I(refund + 0.5)))
        call DisplayTimedTextToPlayer(p, 0, 0, 5.0, "|cffcc00ff[死亡之指]|r 只能对敌方或中立单位使用（魔法已退回）。")
        set caster = null
        set target = null
        return
    endif
    set stat = GetHeroInt(caster, true)
    if IsUnitType(target, UNIT_TYPE_HERO) then
        if WG_HasSealedHandItem(caster) then
            set dmg = I2R(stat) * 5.0
        else
            set dmg = I2R(stat) * WG_FINGER_HERO_MULT
        endif
    else
        if WG_HasSealedHandItem(caster) then
            set dmg = I2R(stat) * 10.0
        else
            set dmg = I2R(stat) * WG_FINGER_OTHER_MULT
        endif
    endif
    if dmg < 1.0 then
        set dmg = 1.0
    endif
    // 施法特效：底子已经换成官方 ANfd，**闪电由引擎按技能的 LightningEffect 画**
    //   （引擎锚在单位的显示位置上，不会像脚本那样画歪）。
    //   下面这段只是**兜底**：配置 finger_script_bolt=1 时脚本再补一条（默认关）。
    set wg_fingerLastTarget = GetUnitName(target)
    set wg_fingerLastX1 = GetUnitX(caster)
    set wg_fingerLastY1 = GetUnitY(caster)
    set wg_fingerLastX2 = GetUnitX(target)
    set wg_fingerLastY2 = GetUnitY(target)
    // 技能自己那一份"目标点"（引擎给的），用来和上面的单位坐标对照
    set wg_fingerLastTX = GetSpellTargetX()
    set wg_fingerLastTY = GetSpellTargetY()
    set wg_fingerLastDist = SquareRoot((wg_fingerLastX2 - wg_fingerLastX1) * (wg_fingerLastX2 - wg_fingerLastX1) + (wg_fingerLastY2 - wg_fingerLastY1) * (wg_fingerLastY2 - wg_fingerLastY1))
    if WG_FINGER_SCRIPT_BOLT > 0 then
        set bolt = AddLightningEx(WG_FINGER_LIGHTNING, false, wg_fingerLastX1, wg_fingerLastY1, GetUnitFlyHeight(caster) + 60.0, wg_fingerLastX2, wg_fingerLastY2, GetUnitFlyHeight(target) + 60.0)
        set t = CreateTimer()
        call SaveLightningHandle(wg_ashTable, GetHandleId(t), 5, bolt)
        call TimerStart(t, 0.35, false, function WG_FingerBoltFade)
        set t = null
        set bolt = null
    endif
    if WG_HAND_SOUL_GAIN > 0 and WG_HasHandItem(caster) and WG_IsFingerSoulEligible(caster, target) then
        set soulChance = WG_FingerSoulChance(caster, target)
        set awardSoul = GetRandomInt(1, 100) <= soulChance
    endif
    call SetUnitExploded(target, true)
    call UnitDamageTarget(caster, target, dmg, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
    if GetUnitTypeId(target) == 0 then
        set targetKilled = true
    elseif GetWidgetLife(target) <= 0.405 then
        set targetKilled = true
    else
        call SetUnitExploded(target, false)
    endif
    if awardSoul and targetKilled then
        call SetHeroInt(caster, GetHeroInt(caster, false) + 1, true)
        call WG_ShowFingerSoulGain(caster)
    endif
    set caster = null
    set target = null
endfunction

//---------------------------------------------------------------------------
// 翅膀附带效果: 把"隐藏魔法书"按需加到英雄身上 / 摘掉
//   物品技能列表有 4 个上限(超出不生效), 所以光环/被动装在魔法书里;
//   书用 SetPlayerAbilityAvailable(..., false) 隐藏 —— 技能栏看不到, 效果照常生效。
//---------------------------------------------------------------------------
function WG_SyncUnit takes unit u returns nothing
    local integer i = 0
    if u == null then
        return
    endif
    loop
        exitwhen i >= wg_wingCount
        if WG_HasItemOfType(u, wg_wingItem[i]) then
            // wg_wingBook[i] = 0 表示这件翅膀没有隐藏魔法书（例如"试穿"款只挂模型）
            if wg_wingBook[i] != 0 then
                if GetUnitAbilityLevel(u, wg_wingBook[i]) == 0 then
                    call UnitAddAbility(u, wg_wingBook[i])
                    // 标记为"永久技能": 触发器加的技能默认是临时的, 会被变形/复活/换单位
                    //   之类的事件剥掉。伏魔战记对每个 UnitAddAbility 都会跟一发
                    //   UnitMakeAbilityPermanent —— 照做。(每秒对账其实也会补回来,
                    //   但重生必须"死的那一刻就挂在身上", 不能等 1 秒的轮询。)
                    call UnitMakeAbilityPermanent(u, true, wg_wingBook[i])
                endif
                // 最终章 BlzSetUnitSkin 会重置技能可见性。必须每轮对账都重新隐藏，
                // 不能只在第一次 UnitAddAbility 时隐藏，否则书会占住技能栏并挤掉原技能。
                call SetPlayerAbilityAvailable(GetOwningPlayer(u), wg_wingBook[i], false)
            endif
            // 第二本小书(旧版炽天使配置用来装重生)
            if wg_wingBook2[i] != 0 then
                if GetUnitAbilityLevel(u, wg_wingBook2[i]) == 0 then
                    call UnitAddAbility(u, wg_wingBook2[i])
                    call UnitMakeAbilityPermanent(u, true, wg_wingBook2[i])
                endif
                call SetPlayerAbilityAvailable(GetOwningPlayer(u), wg_wingBook2[i], false)
            endif
        else
            if wg_wingBook[i] != 0 and GetUnitAbilityLevel(u, wg_wingBook[i]) > 0 then
                call UnitRemoveAbility(u, wg_wingBook[i])
            endif
            if wg_wingBook2[i] != 0 then
                if GetUnitAbilityLevel(u, wg_wingBook2[i]) > 0 then
                    call UnitRemoveAbility(u, wg_wingBook2[i])
                endif
            endif
        endif
        set i = i + 1
    endloop
endfunction

// 物品变化即时对账；周期自愈只处理装备了小集合中的英雄，不再枚举所有单位。
function WG_HasManagedEquipment takes unit u returns boolean
    local integer i = 0
    local item handItem
    if u == null or GetUnitTypeId(u) == 0 or not IsUnitType(u, UNIT_TYPE_HERO) then
        return false
    endif
    set handItem = WG_GetHandItem(u)
    if handItem != null then
        set handItem = null
        return true
    endif
    loop
        exitwhen i >= wg_wingCount
        if WG_HasItemOfType(u, wg_wingItem[i]) then
            return true
        endif
        set i = i + 1
    endloop
    return false
endfunction

function WG_TrackEquipmentUnit takes unit u returns nothing
    if u == null then
        return
    endif
    if wg_equipGroup == null then
        set wg_equipGroup = CreateGroup()
    endif
    if WG_HasManagedEquipment(u) then
        if not IsUnitInGroup(u, wg_equipGroup) then
            call GroupAddUnit(wg_equipGroup, u)
        endif
        if wg_equipTimer != null then
            call ResumeTimer(wg_equipTimer)
        endif
    elseif IsUnitInGroup(u, wg_equipGroup) then
        call GroupRemoveUnit(wg_equipGroup, u)
    endif
endfunction

function WG_SyncFallenHolder takes unit u returns nothing
    if wg_fallenGroup == null then
        set wg_fallenGroup = CreateGroup()
    endif
    if u == null then
        return
    endif
    if GetUnitTypeId(u) == 0 then
        if IsUnitInGroup(u, wg_fallenGroup) then
            call GroupRemoveUnit(wg_fallenGroup, u)
        endif
        return
    endif
    if WG_HasItemOfType(u, WG_FALLEN_ITEM) then
        if not IsUnitInGroup(u, wg_fallenGroup) then
            call GroupAddUnit(wg_fallenGroup, u)
        endif
    elseif IsUnitInGroup(u, wg_fallenGroup) then
        call GroupRemoveUnit(wg_fallenGroup, u)
    endif
endfunction

function WG_IsSeraphAuraTarget takes unit source, unit target returns boolean
    local player owner
    if source == null or target == null then
        return false
    endif
    if GetUnitTypeId(target) == 0 or GetWidgetLife(target) <= 0.405 or IsUnitType(target, UNIT_TYPE_DEAD) then
        return false
    endif
    if IsUnitType(target, UNIT_TYPE_STRUCTURE) then
        return false
    endif
    set owner = GetOwningPlayer(source)
    if owner == null then
        return false
    endif
    return IsUnitAlly(target, owner)
endfunction

function WG_ApplySeraphAuraAbility takes unit u, boolean enabled returns nothing
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    // 持有者自己的 W081 会直接授予 W073；只有队友才需要脚本补挂。
    if WG_HasItemOfType(u, WG_SERAPH_ITEM) then
        return
    endif
    if enabled then
        if GetUnitAbilityLevel(u, WG_SERAPH_AURA_ABILITY) == 0 then
            call UnitAddAbility(u, WG_SERAPH_AURA_ABILITY)
            call UnitMakeAbilityPermanent(u, true, WG_SERAPH_AURA_ABILITY)
        endif
        if GetUnitAbilityLevel(u, WG_SERAPH_AURA_ABILITY) > 0 then
            call BlzUnitHideAbility(u, WG_SERAPH_AURA_ABILITY, true)
        endif
    elseif GetUnitAbilityLevel(u, WG_SERAPH_AURA_ABILITY) > 0 then
        call UnitMakeAbilityPermanent(u, false, WG_SERAPH_AURA_ABILITY)
        call UnitRemoveAbility(u, WG_SERAPH_AURA_ABILITY)
    endif
endfunction

function WG_CollectSeraphAura takes nothing returns nothing
    local unit holder = GetEnumUnit()
    local unit target
    if holder == null or GetUnitTypeId(holder) == 0 or not IsUnitType(holder, UNIT_TYPE_HERO) then
        set holder = null
        return
    endif
    if not WG_HasItemOfType(holder, WG_SERAPH_ITEM) then
        set holder = null
        return
    endif
    call GroupAddUnit(wg_seraphAuraNextGroup, holder)
    call GroupClear(wg_seraphAuraRangeGroup)
    call GroupEnumUnitsInRange(wg_seraphAuraRangeGroup, GetUnitX(holder), GetUnitY(holder), WG_SERAPH_AURA_RADIUS, null)
    loop
        set target = FirstOfGroup(wg_seraphAuraRangeGroup)
        exitwhen target == null
        call GroupRemoveUnit(wg_seraphAuraRangeGroup, target)
        if WG_IsSeraphAuraTarget(holder, target) then
            call GroupAddUnit(wg_seraphAuraNextGroup, target)
        endif
    endloop
    set target = null
    set holder = null
endfunction

function WG_ApplySeraphAuraUnit takes nothing returns nothing
    call WG_ApplySeraphAuraAbility(GetEnumUnit(), true)
endfunction

// 只遍历 wg_equipGroup 中实际持有炽天使之翼的英雄，并复用现有1秒装备同步。
function WG_SyncSeraphAura takes nothing returns nothing
    local unit target
    if wg_seraphAuraGroup == null or wg_seraphAuraNextGroup == null or wg_seraphAuraRangeGroup == null then
        return
    endif
    call GroupClear(wg_seraphAuraNextGroup)
    if wg_equipGroup != null then
        call ForGroup(wg_equipGroup, function WG_CollectSeraphAura)
    endif
    loop
        set target = FirstOfGroup(wg_seraphAuraGroup)
        exitwhen target == null
        call GroupRemoveUnit(wg_seraphAuraGroup, target)
        if GetUnitTypeId(target) != 0 and not IsUnitInGroup(target, wg_seraphAuraNextGroup) and not WG_HasItemOfType(target, WG_SERAPH_ITEM) then
            call WG_ApplySeraphAuraAbility(target, false)
        endif
    endloop
    call GroupAddGroup(wg_seraphAuraGroup, wg_seraphAuraNextGroup)
    call GroupClear(wg_seraphAuraNextGroup)
    call ForGroup(wg_seraphAuraGroup, function WG_ApplySeraphAuraUnit)
    set target = null
endfunction

function WG_OnEquipmentItemEvent takes nothing returns nothing
    local unit u = GetTriggerUnit()
    call WG_SyncFallenHolder(u)
    if u != null and GetUnitTypeId(u) != 0 and IsUnitType(u, UNIT_TYPE_HERO) then
        call WG_SyncHandItemAbilities(u)
        call WG_TrackEquipmentUnit(u)
        call WG_SyncUnit(u)
        call WG_SyncSeraphAura()
        call TriggerSleepAction(0.05)
        if u != null and GetUnitTypeId(u) != 0 and IsUnitType(u, UNIT_TYPE_HERO) then
            call WG_SyncHandItemAbilities(u)
            call WG_TrackEquipmentUnit(u)
            call WG_SyncUnit(u)
            call WG_SyncSeraphAura()
        endif
    endif
    call WG_SyncFallenHolder(u)
    set u = null
endfunction

// Per-second reconciliation is limited to heroes that actually carry managed gear.
function WG_WingSync takes nothing returns nothing
    local unit u
    local group nextGroup = CreateGroup()
    loop
        set u = FirstOfGroup(wg_equipGroup)
        exitwhen u == null
        call GroupRemoveUnit(wg_equipGroup, u)
        if GetUnitTypeId(u) != 0 then
            call WG_SyncHandItemAbilities(u)
            call WG_SyncUnit(u)
            call WG_SyncFallenHolder(u)
        endif
        if WG_HasManagedEquipment(u) then
            call GroupAddUnit(nextGroup, u)
        endif
    endloop
    call GroupAddGroup(nextGroup, wg_equipGroup)
    call DestroyGroup(nextGroup)
    call WG_SyncSeraphAura()
    if FirstOfGroup(wg_equipGroup) == null then
        call PauseTimer(GetExpiredTimer())
    endif
    set nextGroup = null
    set u = null
endfunction

function WG_TrackInitialEquipmentUnit takes nothing returns nothing
    local unit u = GetEnumUnit()
    call WG_TrackEquipmentUnit(u)
    call WG_SyncFallenHolder(u)
    set u = null
endfunction

//============================================================================
// Demon Wings: Avatar grants temporary Divine defense and ranged chaos attacks.
//============================================================================
function WG_AvatarItem takes unit u returns item
    if u == null or GetUnitTypeId(u) == 0 then
        return null
    endif
    return WG_GetItemOfType(u, WG_AVATAR_ITEM)
endfunction

function WG_AvatarActive takes unit u returns boolean
    if u == null or GetUnitTypeId(u) == 0 or wg_avatarTable == null then
        return false
    endif
    return LoadTimerHandle(wg_avatarTable, GetHandleId(u), 0) != null
endfunction

function WG_AvatarApplySimple takes unit u, integer key returns nothing
    local item it = LoadItemHandle(wg_avatarTable, key, 10)
    local real baseCooldown = LoadReal(wg_avatarTable, key, 3)
    local real attackCooldown
    local real originalSpeed = LoadReal(wg_avatarTable, key, 51)
    call BlzSetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE, WG_AVATAR_DIVINE_DEFENSE)
    call BlzSetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 0, WG_AVATAR_CHAOS_ATTACK)
    if baseCooldown > 0.0 then
        set attackCooldown = baseCooldown / (1.0 + WG_AVATAR_ATTACK_SPEED_PCT)
        if attackCooldown < 0.1 then
            set attackCooldown = 0.1
        endif
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN, 0, attackCooldown)
    endif
    if originalSpeed > 0.0 then
        call SetUnitMoveSpeed(u, originalSpeed * (1.0 + WG_AVATAR_MOVE_SPEED_PCT))
    endif
    if LoadInteger(wg_avatarTable, key, 13) > 0 and GetUnitAbilityLevel(u, WG_AVATAR_WING_MODEL_ABILITY) > 0 then
        call UnitRemoveAbility(u, WG_AVATAR_WING_MODEL_ABILITY)
    endif
    if it != null then
        call SetItemDroppable(it, false)
    endif
    set it = null
endfunction

function WG_AvatarSimpleExpires takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local unit u = LoadUnitHandle(wg_avatarTable, key, 0)
    local item it = LoadItemHandle(wg_avatarTable, key, 10)
    local integer unitKey
    local real originalSpeed
    // AHav 原生 Buff 负责持续时间；只要它还在，就保持脚本补充的数值。
    if u != null and GetUnitTypeId(u) != 0 and GetUnitAbilityLevel(u, WG_AVATAR_BUFF) > 0 then
        // 原生 AHav 变身可能在施法事件之后重置单位字段，因此这里再次写入。
        call WG_AvatarApplySimple(u, key)
        call TimerStart(t, 0.25, false, function WG_AvatarSimpleExpires)
        set t = null
        set u = null
        set it = null
        return
    endif
    if u != null and GetUnitTypeId(u) != 0 then
        call BlzSetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE, LoadInteger(wg_avatarTable, key, 1))
        call BlzSetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 0, LoadInteger(wg_avatarTable, key, 2))
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN, 0, LoadReal(wg_avatarTable, key, 3))
        set originalSpeed = LoadReal(wg_avatarTable, key, 51)
        if originalSpeed > 0.0 then
            call SetUnitMoveSpeed(u, originalSpeed)
        endif
        if LoadInteger(wg_avatarTable, key, 13) > 0 and it != null and WG_UnitCarriesItem(u, it) then
            call UnitAddAbility(u, WG_AVATAR_WING_MODEL_ABILITY)
            call UnitMakeAbilityPermanent(u, true, WG_AVATAR_WING_MODEL_ABILITY)
            call BlzUnitDisableAbility(u, WG_AVATAR_WING_MODEL_ABILITY, false, false)
        endif
        set unitKey = GetHandleId(u)
        if LoadTimerHandle(wg_avatarTable, unitKey, 0) == t then
            call FlushChildHashtable(wg_avatarTable, unitKey)
        endif
    endif
    if it != null then
        call SetItemDroppable(it, true)
    endif
    call FlushChildHashtable(wg_avatarTable, key)
    call DestroyTimer(t)
    set t = null
    set u = null
    set it = null
endfunction

function WG_OnAvatarSimple takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item it
    local timer t
    local integer key
    local real life
    local real cost
    local real baseCooldown
    local real originalSpeed
    if GetSpellAbilityId() != WG_AVATAR_ABILITY or u == null or GetUnitTypeId(u) == 0 then
        set u = null
        return
    endif
    if wg_avatarTable == null then
        set wg_avatarTable = InitHashtable()
    endif
    if WG_AvatarActive(u) then
        set u = null
        return
    endif
    set it = WG_AvatarItem(u)
    if it == null then
        set u = null
        return
    endif
    set t = CreateTimer()
    set key = GetHandleId(t)
    call SaveUnitHandle(wg_avatarTable, key, 0, u)
    call SaveItemHandle(wg_avatarTable, key, 10, it)
    call SaveInteger(wg_avatarTable, key, 1, BlzGetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE))
    call SaveInteger(wg_avatarTable, key, 2, BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 0))
    set baseCooldown = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN, 0)
    call SaveReal(wg_avatarTable, key, 3, baseCooldown)
    set originalSpeed = GetUnitMoveSpeed(u)
    call SaveReal(wg_avatarTable, key, 51, originalSpeed)
    if GetUnitAbilityLevel(u, WG_AVATAR_WING_MODEL_ABILITY) > 0 then
        call SaveInteger(wg_avatarTable, key, 13, 1)
        call UnitRemoveAbility(u, WG_AVATAR_WING_MODEL_ABILITY)
    else
        call SaveInteger(wg_avatarTable, key, 13, 0)
    endif
    call SaveTimerHandle(wg_avatarTable, GetHandleId(u), 0, t)
    call WG_AvatarApplySimple(u, key)
    set life = GetUnitState(u, UNIT_STATE_LIFE)
    set cost = life * WG_AVATAR_LIFE_COST_PCT
    if cost >= life then
        set cost = life - 1.0
    endif
    if cost > 0.0 then
        call SetUnitState(u, UNIT_STATE_LIFE, life - cost)
    endif
    call TimerStart(t, 0.10, false, function WG_AvatarSimpleExpires)
    set t = null
    set u = null
    set it = null
endfunction

function WG_AvatarSetRange takes unit u, real target returns nothing
    local real currentRange
    local real rangeBonus
    set currentRange = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 0)
    set rangeBonus = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 1)
    if currentRange > 0.0 then
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 1, target - currentRange + rangeBonus)
    else
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 1, target)
    endif
endfunction

function WG_AvatarRestore takes unit u, integer key returns nothing
    local item it = LoadItemHandle(wg_avatarTable, key, 10)
    if u != null and GetUnitTypeId(u) != 0 then
        call BlzSetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE, LoadInteger(wg_avatarTable, key, 1))
        call BlzSetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 0, LoadInteger(wg_avatarTable, key, 2))
        call WG_AvatarSetRange(u, LoadReal(wg_avatarTable, key, 3))
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_PROJECTILE_SPEED, 0, LoadReal(wg_avatarTable, key, 4))
        call BlzSetUnitWeaponStringField(u, UNIT_WEAPON_SF_ATTACK_PROJECTILE_ART, 0, LoadStr(wg_avatarTable, key, 5))
        call BlzSetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_TARGETS_ALLOWED, 0, LoadInteger(wg_avatarTable, key, 6))
        call BlzSetUnitWeaponStringField(u, ConvertUnitWeaponStringField('ua1w'), 0, LoadStr(wg_avatarTable, key, 23))
        call BlzSetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_AREA_OF_EFFECT_TARGETS, 0, LoadInteger(wg_avatarTable, key, 24))
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_FULL_DAMAGE, 0, LoadReal(wg_avatarTable, key, 25))
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_MEDIUM_DAMAGE, 0, LoadReal(wg_avatarTable, key, 26))
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_SMALL_DAMAGE, 0, LoadReal(wg_avatarTable, key, 27))
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_DAMAGE_FACTOR_MEDIUM, 0, LoadReal(wg_avatarTable, key, 28))
        call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_DAMAGE_FACTOR_SMALL, 0, LoadReal(wg_avatarTable, key, 29))
        call BlzSetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 0, LoadInteger(wg_avatarTable, key, 15) > 0)
        call SetUnitAcquireRange(u, LoadReal(wg_avatarTable, key, 7))
        if LoadInteger(wg_avatarTable, key, 8) == 0 then
            call UnitRemoveType(u, UNIT_TYPE_RANGED_ATTACKER)
        else
            call UnitAddType(u, UNIT_TYPE_RANGED_ATTACKER)
        endif
        if LoadInteger(wg_avatarTable, key, 9) == 0 then
            call UnitRemoveType(u, UNIT_TYPE_MELEE_ATTACKER)
        else
            call UnitAddType(u, UNIT_TYPE_MELEE_ATTACKER)
        endif
        if LoadInteger(wg_avatarTable, key, 13) > 0 and it != null and WG_UnitCarriesItem(u, it) then
            call UnitAddAbility(u, WG_AVATAR_WING_MODEL_ABILITY)
            call UnitMakeAbilityPermanent(u, true, WG_AVATAR_WING_MODEL_ABILITY)
            call BlzUnitDisableAbility(u, WG_AVATAR_WING_MODEL_ABILITY, false, false)
        endif
    endif
    if it != null then
        call SetItemDroppable(it, true)
    endif
    set it = null
endfunction

function WG_AvatarExpires takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local unit u = LoadUnitHandle(wg_avatarTable, key, 0)
    local integer unitKey
    call WG_AvatarRestore(u, key)
    if u != null then
        set unitKey = GetHandleId(u)
        if LoadTimerHandle(wg_avatarTable, unitKey, 0) == t then
            call FlushChildHashtable(wg_avatarTable, unitKey)
        endif
    endif
    call FlushChildHashtable(wg_avatarTable, key)
    call DestroyTimer(t)
    set t = null
    set u = null
endfunction

function WG_AvatarApply takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local unit u = LoadUnitHandle(wg_avatarTable, key, 0)
    local item it = LoadItemHandle(wg_avatarTable, key, 10)
    local integer unitKey
    if u == null or GetUnitTypeId(u) == 0 then
        call WG_AvatarRestore(u, key)
        call FlushChildHashtable(wg_avatarTable, key)
        call DestroyTimer(t)
        set t = null
        set u = null
        set it = null
        return
    endif
    call BlzSetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE, WG_AVATAR_DIVINE_DEFENSE)
    // Keep the original weapon slot, attack command and UI panel. Only the
    // existing weapon is temporarily converted to a ranged chaos attack.
    call BlzSetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 0, WG_AVATAR_CHAOS_ATTACK)
    call BlzSetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_TARGETS_ALLOWED, 0, BlzBitOr(LoadInteger(wg_avatarTable, key, 6), WG_AVATAR_AIR_TARGET_FLAG))
    call BlzSetUnitWeaponStringField(u, ConvertUnitWeaponStringField('ua1w'), 0, "missile")
    call BlzSetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_PROJECTILE_SPEED, 0, WG_AVATAR_PROJECTILE_SPEED)
    call BlzSetUnitWeaponStringField(u, UNIT_WEAPON_SF_ATTACK_PROJECTILE_ART, 0, WG_AVATAR_MISSILE)
    call WG_AvatarSetRange(u, WG_AVATAR_RANGE)
    call BlzSetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 0, true)
    call SetUnitAcquireRange(u, WG_AVATAR_ACQUIRE_RANGE)
    if LoadInteger(wg_avatarTable, key, 13) > 0 then
        call UnitRemoveAbility(u, WG_AVATAR_WING_MODEL_ABILITY)
        call BlzUnitDisableAbility(u, WG_AVATAR_WING_MODEL_ABILITY, true, true)
    endif
    if it != null then
        call SetItemDroppable(it, false)
    endif
    set unitKey = GetHandleId(u)
    if LoadTimerHandle(wg_avatarTable, unitKey, 0) == t then
        call TimerStart(t, WG_AVATAR_DURATION, false, function WG_AvatarExpires)
    else
        call FlushChildHashtable(wg_avatarTable, key)
        call DestroyTimer(t)
    endif
    set t = null
    set u = null
    set it = null
endfunction

function WG_AvatarWingBookReady takes unit u returns boolean
    return GetUnitAbilityLevel(u, WG_AVATAR_WING_BOOK) > 0 and GetUnitAbilityLevel(u, WG_AVATAR_WING_COMMAND) > 0 and GetUnitAbilityLevel(u, WG_AVATAR_WING_ENDURANCE) > 0 and GetUnitAbilityLevel(u, WG_AVATAR_WING_CRIT) > 0
endfunction

function WG_EnsureAvatarWingBook takes unit u returns nothing
    if u == null or GetUnitTypeId(u) == 0 or not WG_HasItemOfType(u, WG_AVATAR_ITEM) then
        return
    endif
    if GetUnitAbilityLevel(u, WG_AVATAR_SPEED_ABILITY) == 0 then
        call UnitAddAbility(u, WG_AVATAR_SPEED_ABILITY)
        call UnitMakeAbilityPermanent(u, true, WG_AVATAR_SPEED_ABILITY)
        call BlzUnitHideAbility(u, WG_AVATAR_SPEED_ABILITY, true)
    endif
    if WG_AvatarWingBookReady(u) then
        call SetPlayerAbilityAvailable(GetOwningPlayer(u), WG_AVATAR_WING_BOOK, false)
        return
    endif
    if GetUnitAbilityLevel(u, WG_AVATAR_WING_BOOK) > 0 then
        call UnitRemoveAbility(u, WG_AVATAR_WING_BOOK)
    endif
    call UnitAddAbility(u, WG_AVATAR_WING_BOOK)
    call UnitMakeAbilityPermanent(u, true, WG_AVATAR_WING_BOOK)
    call SetPlayerAbilityAvailable(GetOwningPlayer(u), WG_AVATAR_WING_BOOK, false)
    if GetUnitAbilityLevel(u, WG_AVATAR_WING_COMMAND) == 0 then
        call UnitAddAbility(u, WG_AVATAR_WING_COMMAND)
        call UnitMakeAbilityPermanent(u, true, WG_AVATAR_WING_COMMAND)
        call BlzUnitHideAbility(u, WG_AVATAR_WING_COMMAND, true)
    endif
    if GetUnitAbilityLevel(u, WG_AVATAR_WING_ENDURANCE) == 0 then
        call UnitAddAbility(u, WG_AVATAR_WING_ENDURANCE)
        call UnitMakeAbilityPermanent(u, true, WG_AVATAR_WING_ENDURANCE)
        call BlzUnitHideAbility(u, WG_AVATAR_WING_ENDURANCE, true)
    endif
    if GetUnitAbilityLevel(u, WG_AVATAR_WING_CRIT) == 0 then
        call UnitAddAbility(u, WG_AVATAR_WING_CRIT)
        call UnitMakeAbilityPermanent(u, true, WG_AVATAR_WING_CRIT)
        call BlzUnitHideAbility(u, WG_AVATAR_WING_CRIT, true)
    endif
endfunction

function WG_AvatarBookSyncTick takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local unit u = LoadUnitHandle(wg_avatarBookTable, key, 0)
    local integer ticks = LoadInteger(wg_avatarBookTable, key, 1) + 1
    if u != null and GetUnitTypeId(u) != 0 then
        call WG_EnsureAvatarWingBook(u)
    endif
    if u == null or GetUnitTypeId(u) == 0 or ticks >= 70 then
        call FlushChildHashtable(wg_avatarBookTable, key)
        call DestroyTimer(t)
        set t = null
        set u = null
        return
    endif
    call SaveInteger(wg_avatarBookTable, key, 1, ticks)
    call TimerStart(t, 0.5, false, function WG_AvatarBookSyncTick)
    set t = null
    set u = null
endfunction

function WG_StartAvatarBookSync takes unit u returns nothing
    local timer t
    local integer key
    if u == null or GetUnitTypeId(u) == 0 then
        return
    endif
    if wg_avatarBookTable == null then
        set wg_avatarBookTable = InitHashtable()
    endif
    set t = CreateTimer()
    set key = GetHandleId(t)
    call SaveUnitHandle(wg_avatarBookTable, key, 0, u)
    call SaveInteger(wg_avatarBookTable, key, 1, 0)
    call TimerStart(t, 0.10, false, function WG_AvatarBookSyncTick)
    set t = null
endfunction

function WG_AvatarNativeExpires takes nothing returns nothing
    local timer t = GetExpiredTimer()
    local integer key = GetHandleId(t)
    local unit u = LoadUnitHandle(wg_avatarTable, key, 0)
    local item it = LoadItemHandle(wg_avatarTable, key, 10)
    local integer unitKey
    if u != null and GetUnitTypeId(u) != 0 then
        if LoadInteger(wg_avatarTable, key, 13) > 0 and it != null and WG_UnitCarriesItem(u, it) then
            call UnitAddAbility(u, WG_AVATAR_WING_MODEL_ABILITY)
            call UnitMakeAbilityPermanent(u, true, WG_AVATAR_WING_MODEL_ABILITY)
            call BlzUnitDisableAbility(u, WG_AVATAR_WING_MODEL_ABILITY, false, false)
        endif
        call WG_EnsureAvatarWingBook(u)
        set unitKey = GetHandleId(u)
        if LoadTimerHandle(wg_avatarTable, unitKey, 0) == t then
            call FlushChildHashtable(wg_avatarTable, unitKey)
        endif
    endif
    if it != null then
        call SetItemDroppable(it, true)
    endif
    call FlushChildHashtable(wg_avatarTable, key)
    call DestroyTimer(t)
    set t = null
    set u = null
    set it = null
endfunction

function WG_OnAvatarLegacy takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local timer t
    local item it
    local integer key
    local integer oldDefense
    local integer oldAttackType
    local integer oldAttackType2
    local integer oldTargets
    local integer oldTargets2
    local integer oldSplashTargets
    local integer oldSplashTargets2
    local boolean oldAttack1Enabled
    local boolean oldAttack2Enabled
    local boolean oldAttack1ShowUi
    local boolean oldAttack2ShowUi
    local real oldRange
    local real oldRange2
    local real oldCooldown1
    local real oldCooldown2
    local real oldProjectileSpeed
    local real oldProjectileSpeed2
    local real oldSplashFull
    local real oldSplashMedium
    local real oldSplashSmall
    local real oldSplashMediumFactor
    local real oldSplashSmallFactor
    local real oldSplashFull2
    local real oldSplashMedium2
    local real oldSplashSmall2
    local real oldSplashMediumFactor2
    local real oldSplashSmallFactor2
    local real oldAcquireRange
    local real life
    local real cost
    local string oldProjectileArt
    local string oldProjectileArt2
    local string oldWeaponType1
    local string oldWeaponType2
    if GetSpellAbilityId() != WG_AVATAR_ABILITY or u == null or GetUnitTypeId(u) == 0 then
        set u = null
        return
    endif
    if wg_avatarTable == null then
        set wg_avatarTable = InitHashtable()
    endif
    if WG_AvatarActive(u) then
        set u = null
        return
    endif
    set oldDefense = BlzGetUnitIntegerField(u, UNIT_IF_DEFENSE_TYPE)
    set oldAttackType = BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 0)
    set oldAttackType2 = BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_ATTACK_TYPE, 1)
    set oldRange = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 0)
    set oldRange2 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_RANGE, 1)
    set oldCooldown1 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN, 0)
    set oldCooldown2 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_BASE_COOLDOWN, 1)
    set oldProjectileSpeed = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_PROJECTILE_SPEED, 0)
    set oldProjectileSpeed2 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_PROJECTILE_SPEED, 1)
    set oldProjectileArt = BlzGetUnitWeaponStringField(u, UNIT_WEAPON_SF_ATTACK_PROJECTILE_ART, 0)
    set oldProjectileArt2 = BlzGetUnitWeaponStringField(u, UNIT_WEAPON_SF_ATTACK_PROJECTILE_ART, 1)
    set oldTargets = BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_TARGETS_ALLOWED, 0)
    set oldTargets2 = BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_TARGETS_ALLOWED, 1)
    set oldSplashTargets = BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_AREA_OF_EFFECT_TARGETS, 0)
    set oldSplashTargets2 = BlzGetUnitWeaponIntegerField(u, UNIT_WEAPON_IF_ATTACK_AREA_OF_EFFECT_TARGETS, 1)
    set oldAttack1Enabled = BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 0)
    set oldAttack2Enabled = BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACKS_ENABLED, 1)
    set oldAttack1ShowUi = BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACK_SHOW_UI, 0)
    set oldAttack2ShowUi = BlzGetUnitWeaponBooleanField(u, UNIT_WEAPON_BF_ATTACK_SHOW_UI, 1)
    set oldSplashFull = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_FULL_DAMAGE, 0)
    set oldSplashMedium = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_MEDIUM_DAMAGE, 0)
    set oldSplashSmall = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_SMALL_DAMAGE, 0)
    set oldSplashMediumFactor = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_DAMAGE_FACTOR_MEDIUM, 0)
    set oldSplashSmallFactor = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_DAMAGE_FACTOR_SMALL, 0)
    set oldSplashFull2 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_FULL_DAMAGE, 1)
    set oldSplashMedium2 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_MEDIUM_DAMAGE, 1)
    set oldSplashSmall2 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_AREA_OF_EFFECT_SMALL_DAMAGE, 1)
    set oldSplashMediumFactor2 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_DAMAGE_FACTOR_MEDIUM, 1)
    set oldSplashSmallFactor2 = BlzGetUnitWeaponRealField(u, UNIT_WEAPON_RF_ATTACK_DAMAGE_FACTOR_SMALL, 1)
    set oldWeaponType1 = BlzGetUnitWeaponStringField(u, ConvertUnitWeaponStringField('ua1w'), 0)
    set oldWeaponType2 = BlzGetUnitWeaponStringField(u, ConvertUnitWeaponStringField('ua2w'), 1)
    set oldAcquireRange = GetUnitAcquireRange(u)
    set t = CreateTimer()
    set key = GetHandleId(t)
    call SaveUnitHandle(wg_avatarTable, key, 0, u)
    call SaveInteger(wg_avatarTable, key, 1, oldDefense)
    call SaveInteger(wg_avatarTable, key, 2, oldAttackType)
    call SaveInteger(wg_avatarTable, key, 16, oldAttackType2)
    call SaveReal(wg_avatarTable, key, 3, oldRange)
    call SaveReal(wg_avatarTable, key, 38, oldRange2)
    call SaveReal(wg_avatarTable, key, 39, oldCooldown1)
    call SaveReal(wg_avatarTable, key, 40, oldCooldown2)
    call SaveReal(wg_avatarTable, key, 4, oldProjectileSpeed)
    call SaveReal(wg_avatarTable, key, 17, oldProjectileSpeed2)
    call SaveStr(wg_avatarTable, key, 5, oldProjectileArt)
    call SaveStr(wg_avatarTable, key, 18, oldProjectileArt2)
    call SaveInteger(wg_avatarTable, key, 6, oldTargets)
    call SaveInteger(wg_avatarTable, key, 19, oldTargets2)
    call SaveInteger(wg_avatarTable, key, 24, oldSplashTargets)
    call SaveInteger(wg_avatarTable, key, 32, oldSplashTargets2)
    call SaveReal(wg_avatarTable, key, 25, oldSplashFull)
    call SaveReal(wg_avatarTable, key, 26, oldSplashMedium)
    call SaveReal(wg_avatarTable, key, 27, oldSplashSmall)
    call SaveReal(wg_avatarTable, key, 28, oldSplashMediumFactor)
    call SaveReal(wg_avatarTable, key, 29, oldSplashSmallFactor)
    call SaveReal(wg_avatarTable, key, 33, oldSplashFull2)
    call SaveReal(wg_avatarTable, key, 34, oldSplashMedium2)
    call SaveReal(wg_avatarTable, key, 35, oldSplashSmall2)
    call SaveReal(wg_avatarTable, key, 36, oldSplashMediumFactor2)
    call SaveReal(wg_avatarTable, key, 37, oldSplashSmallFactor2)
    call SaveStr(wg_avatarTable, key, 23, oldWeaponType1)
    call SaveStr(wg_avatarTable, key, 31, oldWeaponType2)
    if oldAttack1Enabled then
        call SaveInteger(wg_avatarTable, key, 15, 1)
    else
        call SaveInteger(wg_avatarTable, key, 15, 0)
    endif
    if oldAttack2Enabled then
        call SaveInteger(wg_avatarTable, key, 21, 1)
    else
        call SaveInteger(wg_avatarTable, key, 21, 0)
    endif
    if oldAttack1ShowUi then
        call SaveInteger(wg_avatarTable, key, 41, 1)
    else
        call SaveInteger(wg_avatarTable, key, 41, 0)
    endif
    if oldAttack2ShowUi then
        call SaveInteger(wg_avatarTable, key, 42, 1)
    else
        call SaveInteger(wg_avatarTable, key, 42, 0)
    endif
    call SaveReal(wg_avatarTable, key, 7, oldAcquireRange)
    set it = WG_AvatarItem(u)
    if it != null then
        call SaveItemHandle(wg_avatarTable, key, 10, it)
    endif
    if GetUnitTypeId(u) == 'Edem' or GetUnitTypeId(u) == 'H0D2' then
        if GetUnitAbilityLevel(u, WG_AVATAR_WING_MODEL_ABILITY) > 0 then
            call SaveInteger(wg_avatarTable, key, 13, 1)
            call UnitRemoveAbility(u, WG_AVATAR_WING_MODEL_ABILITY)
        else
            call SaveInteger(wg_avatarTable, key, 13, 0)
        endif
        set life = GetUnitState(u, UNIT_STATE_LIFE)
        set cost = life * WG_AVATAR_LIFE_COST_PCT
        if cost >= life then
            set cost = life - 1.0
        endif
        if cost > 0.0 then
            call SetUnitState(u, UNIT_STATE_LIFE, life - cost)
        endif
        if it != null then
            call SetItemDroppable(it, false)
        endif
        call WG_Message(GetOwningPlayer(u), "天神下凡：原生变身 / 神圣护甲 / 混乱溅射")
        call TimerStart(t, WG_AVATAR_DURATION, false, function WG_AvatarNativeExpires)
        call WG_StartAvatarBookSync(u)
        set t = null
        set it = null
        set u = null
        return
    endif
    if IsUnitType(u, UNIT_TYPE_RANGED_ATTACKER) then
        call SaveInteger(wg_avatarTable, key, 8, 1)
    else
        call SaveInteger(wg_avatarTable, key, 8, 0)
    endif
    if IsUnitType(u, UNIT_TYPE_MELEE_ATTACKER) then
        call SaveInteger(wg_avatarTable, key, 9, 1)
    else
        call SaveInteger(wg_avatarTable, key, 9, 0)
    endif
    if GetUnitAbilityLevel(u, WG_AVATAR_WING_MODEL_ABILITY) > 0 then
        call SaveInteger(wg_avatarTable, key, 13, 1)
    else
        call SaveInteger(wg_avatarTable, key, 13, 0)
    endif
    call SaveTimerHandle(wg_avatarTable, GetHandleId(u), 0, t)
    set life = GetUnitState(u, UNIT_STATE_LIFE)
    set cost = life * WG_AVATAR_LIFE_COST_PCT
    if cost >= life then
        set cost = life - 1.0
    endif
    if cost > 0.0 then
        call SetUnitState(u, UNIT_STATE_LIFE, life - cost)
    endif
    call WG_Message(GetOwningPlayer(u), "天神下凡：混乱攻击 / 远程 500 / 50-150-250 溅射")
    if it != null then
        call SetItemDroppable(it, false)
    endif
    call TimerStart(t, 0.05, false, function WG_AvatarApply)
    set t = null
    set it = null
    set u = null
endfunction

function WG_OnAvatarSplash takes nothing returns nothing
    local unit attacker = GetEventDamageSource()
    local unit victim = BlzGetEventDamageTarget()
    local unit target
    local player owner
    local group targets
    local real dmg = GetEventDamage()
    local real victimX
    local real victimY
    local real dx
    local real dy
    local real distance
    local real factor
    if attacker == null or GetUnitTypeId(attacker) == 0 then
        set attacker = null
        set victim = null
        return
    endif
    if victim == null then
        set victim = GetTriggerUnit()
    endif
    if victim == null or dmg <= 0.0 or not BlzGetEventIsAttack() then
        set attacker = null
        set victim = null
        return
    endif
    if not WG_AvatarActive(attacker) or not IsUnitEnemy(victim, GetOwningPlayer(attacker)) then
        set attacker = null
        set victim = null
        return
    endif
    if wg_avatarSplashBusy then
        set attacker = null
        set victim = null
        return
    endif
    set wg_avatarSplashBusy = true
    set owner = GetOwningPlayer(attacker)
    set victimX = GetUnitX(victim)
    set victimY = GetUnitY(victim)
    set targets = CreateGroup()
    call GroupEnumUnitsInRange(targets, victimX, victimY, WG_AVATAR_SPLASH_SMALL, null)
    loop
        set target = FirstOfGroup(targets)
        exitwhen target == null
        call GroupRemoveUnit(targets, target)
        if target == victim or target == attacker or GetUnitTypeId(target) == 0 or GetWidgetLife(target) <= 0.405 then
            set target = null
        else
            set dx = GetUnitX(target) - victimX
            set dy = GetUnitY(target) - victimY
            set distance = SquareRoot(dx * dx + dy * dy)
            set factor = 0.0
            if distance <= WG_AVATAR_SPLASH_FULL then
                set factor = 1.0
            elseif distance <= WG_AVATAR_SPLASH_MEDIUM then
                set factor = WG_AVATAR_SPLASH_MEDIUM_FACTOR
            elseif distance <= WG_AVATAR_SPLASH_SMALL then
                set factor = WG_AVATAR_SPLASH_SMALL_FACTOR
            endif
            if factor > 0.0 and IsUnitEnemy(target, owner) and not BlzIsUnitInvulnerable(target) then
                call UnitDamageTarget(attacker, target, dmg * factor, true, false, ATTACK_TYPE_CHAOS, DAMAGE_TYPE_UNIVERSAL, WEAPON_TYPE_WHOKNOWS)
            endif
            set target = null
        endif
    endloop
    call DestroyGroup(targets)
    set wg_avatarSplashBusy = false
    set targets = null
    set attacker = null
    set victim = null
    set owner = null
endfunction

function WG_OnAvatarDropItem takes nothing returns nothing
    local unit u = GetTriggerUnit()
    local item it = GetManipulatedItem()
    if u == null or it == null or GetItemTypeId(it) != WG_AVATAR_ITEM then
        set u = null
        set it = null
        return
    endif
    if not WG_AvatarActive(u) then
        set u = null
        set it = null
        return
    endif
    if not WG_UnitCarriesItem(u, it) then
        if UnitAddItem(u, it) == null then
            call WG_Message(GetOwningPlayer(u), "天神下凡尚未结束，恶魔之翼无法离身")
        endif
    endif
    call SetItemDroppable(it, false)
    set u = null
    set it = null
endfunction

function WG_NoOp takes nothing returns nothing
endfunction

//============================================================================
// Fallen wing: ranged lifesteal supplement and instant mass teleport
//============================================================================
function WG_FallenAuraCandidate takes nothing returns nothing
    local unit u = GetEnumUnit()
    local real dx
    local real dy
    if wg_fallenFound or u == null or u == wg_fallenSource then
        set u = null
        return
    endif
    if GetWidgetLife(u) <= 0.405 or not IsUnitAlly(u, wg_fallenPlayer) then
        set u = null
        return
    endif
    if not WG_HasItemOfType(u, WG_FALLEN_ITEM) then
        set u = null
        return
    endif
    set dx = GetUnitX(u) - wg_fallenSourceX
    set dy = GetUnitY(u) - wg_fallenSourceY
    if dx * dx + dy * dy <= WG_VAMP_RADIUS * WG_VAMP_RADIUS then
        set wg_fallenFound = true
    endif
    set u = null
endfunction

function WG_HasFallenAuraNear takes unit source returns boolean
    local boolean found
    if source == null or GetUnitTypeId(source) == 0 or wg_fallenGroup == null then
        return false
    endif
    if BlzGroupGetSize(wg_fallenGroup) <= 0 then
        return false
    endif
    if WG_HasItemOfType(source, WG_FALLEN_ITEM) then
        return true
    endif
    set wg_fallenSource = source
    set wg_fallenPlayer = GetOwningPlayer(source)
    set wg_fallenSourceX = GetUnitX(source)
    set wg_fallenSourceY = GetUnitY(source)
    set wg_fallenFound = false
    call ForGroup(wg_fallenGroup, function WG_FallenAuraCandidate)
    set found = wg_fallenFound
    set wg_fallenSource = null
    set wg_fallenPlayer = null
    set wg_fallenSourceX = 0.0
    set wg_fallenSourceY = 0.0
    set wg_fallenFound = false
    return found
endfunction

function WG_OnRangedVamp takes nothing returns nothing
    local unit attacker
    local unit victim
    local real dmg
    local real life
    local real maxLife
    if wg_fallenGroup == null or BlzGroupGetSize(wg_fallenGroup) <= 0 then
        return
    endif
    set attacker = GetEventDamageSource()
    set victim = BlzGetEventDamageTarget()
    set dmg = GetEventDamage()
    if attacker == null or GetUnitTypeId(attacker) == 0 then
        set attacker = null
        set victim = null
        return
    endif
    if victim == null then
        set victim = GetTriggerUnit()
    endif
    if victim == null or not BlzGetEventIsAttack() then
        set attacker = null
        set victim = null
        return
    endif
    if not IsUnitType(attacker, UNIT_TYPE_RANGED_ATTACKER) or IsUnitType(attacker, UNIT_TYPE_MELEE_ATTACKER) then
        set attacker = null
        set victim = null
        return
    endif
    if dmg <= 0.0 or not IsUnitEnemy(victim, GetOwningPlayer(attacker)) then
        set attacker = null
        set victim = null
        return
    endif
    if not WG_HasFallenAuraNear(attacker) then
        set attacker = null
        set victim = null
        return
    endif
    set maxLife = GetUnitState(attacker, UNIT_STATE_MAX_LIFE)
    set life = GetUnitState(attacker, UNIT_STATE_LIFE) + dmg * WG_VAMP_PERCENT
    if life > maxLife then
        set life = maxLife
    endif
    call SetUnitState(attacker, UNIT_STATE_LIFE, life)
    set attacker = null
    set victim = null
endfunction

// 重生(炽天使之翼 I101) = 隐藏魔法书 W081 里的原版 AOre。
//   曾经这里有一层"脚本兜底复活", 但玩家实测会和原版重生**叠加**(能连续复活两次),
//   已删除 —— 现在只由引擎触发, 冷却也走技能自己的 150 秒。
function WG_RegisterTriggers takes nothing returns nothing
    local trigger t = CreateTrigger()
    local group handGroup
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_USE_ITEM)
    call TriggerAddAction(t, function WG_OnUseItem)
    set t = null
    // 丢掉"骑乘中"物品 -> 自动卸下坐骑
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(t, function WG_OnDropItem)
    set t = null
    set wg_handCooldownTable = InitHashtable()
    set wg_handSkillGrantTable = InitHashtable()
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerAddAction(t, function WG_OnHandItemEvent)
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerAddAction(t, function WG_OnArtifactPickup)
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(t, function WG_OnHandItemEvent)
    set t = null
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(t, function WG_OnEquipmentItemEvent)
    set t = null
    // 单位死亡事件 (诊断/自愈依据 + 召唤物句柄清理; 创建时逐个注册)
    set wg_deathTrig = CreateTrigger()
    call TriggerAddAction(wg_deathTrig, function WG_OnUnitDeath)
    // 坐骑攻击 -> 召唤两只小龙
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_ATTACKED)
    call TriggerAddAction(t, function WG_OnMountAttack)
    set t = null
    // 掠夺（阿克蒙德之手）：**击杀**敌人时按目标等级掠夺金币
    //   （plunder_enable = 0 时 WG_OnPlunder 第一件事就 return，等于关掉）
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_DEATH)
    call TriggerAddAction(t, function WG_OnPlunder)
    set t = null
    // 灰烬雷暴（星魂之力的主动）：伤害在脚本里按"最高属性"算（技能本体只做特效）
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(t, function WG_OnAshFall)
    set t = null
    // Demon Wings: Avatar grants temporary Divine defense and ranged chaos attacks.
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(t, function WG_OnAvatarSimple)
    set t = null
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(t, function WG_OnAvatarDropItem)
    set t = null
    // 死亡之指（阿克蒙德之手的主动）：伤害在脚本里按智力算
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_SPELL_EFFECT)
    call TriggerAddAction(t, function WG_OnFinger)
    set t = null
    // 原版吸血光环只对近战单位生效; 远程单位在这里补足同一光环的吸血。
    set t = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(t, EVENT_PLAYER_UNIT_DAMAGED)
    call TriggerAddAction(t, function WG_OnRangedVamp)
    set t = null
    // 坐骑跟随只在有人骑乘时运行。
    set wg_mountTimer = CreateTimer()
    call TimerStart(wg_mountTimer, 0.03, true, function WG_MountSync)
    call PauseTimer(wg_mountTimer)
    // 翅膀对账只遍历装备了翅膀/阿克蒙德之手的英雄；空闲时暂停。
    set wg_equipGroup = CreateGroup()
    set wg_fallenGroup = CreateGroup()
    set wg_seraphAuraGroup = CreateGroup()
    set wg_seraphAuraNextGroup = CreateGroup()
    set wg_seraphAuraRangeGroup = CreateGroup()
    set wg_equipTimer = CreateTimer()
    call TimerStart(wg_equipTimer, 1.0, true, function WG_WingSync)
    call PauseTimer(wg_equipTimer)
    // 星魂之力的「献祭」(0.5s): 500 码内每 0.5 秒按最高属性烧一次（不打魔免/不打建筑）
    call TimerStart(CreateTimer(), 0.5, true, function WG_OnImmolation)
    // 游戏时间基准计时器
    set wg_gameTimer = CreateTimer()
    call TimerStart(wg_gameTimer, 1000000.0, false, function WG_NoOp)
    set handGroup = CreateGroup()
    call GroupEnumUnitsInRect(handGroup, bj_mapInitialPlayableArea, null)
    call ForGroup(handGroup, function WG_HandInitialUnit)
    call ForGroup(handGroup, function WG_TrackInitialEquipmentUnit)
    call DestroyGroup(handGroup)
    set handGroup = null
endfunction

function WG_Init takes nothing returns nothing
    call WG_InitData()
    call WG_RegisterTriggers()
    call WG_RegisterChat()
endfunction

function main takes nothing returns nothing
//============================================================================
// WINGS / MOUNT SYSTEM - 入口
//============================================================================
call WG_Init()

endfunction
