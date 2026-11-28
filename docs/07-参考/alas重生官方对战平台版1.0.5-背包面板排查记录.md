# ALAS 重生官方对战平台版 1.0.5 背包面板排查记录

日期：2026-11-20

## 现象

目标文件：

```text
C:\Users\Administrator\Documents\Warcraft III\Campaigns\alas 重生官方对战平台版1.0.5.w3n
```

使用 ALAS 离线改图工具打开新背包、装备栏、属性面板和通用天赋后，
英雄物品栏中可以看到背包物品，但点击后原生面板不打开。

全局聊天、天赋点结算、装备掉落等其他系统仍能运行。其他战役使用同一套
背包对象时没有报告该现象。

## 已确认的运行时证据

### 背包发放成功

`ALAS-BackpackLog.txt` 多次出现：

```text
BACKPACK_ADD_OK
BACKPACK_OK ... id=1513107504
```

`1513107504` 对应 `Z000`。因此问题不是背包没有发放、物品栏已满或物品不可见。

### 面板能力实例为 0

加入能力等级诊断后，日志显示：

```text
BACKPACK_ADD_OK ... AIni=0 AEqu=0 ASde=0
BACKPACK_PANEL_SYNC ... before=0/0/0 after=0/0/0
```

显式调用以下 API 后仍全部为 0：

```jass
UnitAddAbility(u, 'AIni')
UnitAddAbility(u, 'AEqu')
UnitAddAbility(u, 'ASde')
```

同一时期天赋日志持续显示：

```text
HERO_INITIALIZED ... Q=0
```

这说明不仅原生背包能力未建立，本图运行时也没有接受 `Qxxx` 天赋根技能。

### 点击没有可捕获订单

增加普通订单和目标订单监听，并在目标物品是 `B30B/Zxxx` 时调用
`UnitUseItem`。日志中没有出现任何 `BACKPACK_ITEM_ORDER`，说明点击背包后
没有产生可被脚本捕获的使用物品或目标物品订单。

### 源图物品事件没有拦截背包

该战役自带 `EVENT_PLAYER_UNIT_USE_ITEM` 触发器，但检查后只处理坐骑蛋；
没有发现针对 `AIni/AEqu/ASde/ATal/B30B/Zxxx` 的移除、禁用或覆盖逻辑。

## 与正常战役的静态对比

将本战役与以下正常构建章节对比：

- `alas 少年杰雷平台版.w3n`
- `alas 燃烧之怒v烈焰降临（更新）.w3n`
- `alas 被遗忘者的诅咒 v4.0a.w3n`

对比结果：

```text
B30B / Z000 均为 old=ebac
iabi 均为 AIni,AEqu,ASde,ATal 或 AIni,AEqu,ASde,Qxxx
icid 均为 AIni
iusa 均为 1
章节 map-info 均为 v31 / game data 2/2
```

源码战役没有覆盖 `AIni/AEqu/ASde/ATal/Q000/ebac` 的额外对象记录。
章节级和战役级对象表中也没有找到第二套同名背包对象。

因此，静态对象字段本身无法解释本战役为何拒绝执行背包能力。

## 尝试过的方案

| 版本 | 方案 | 运行时结果 | 结论 |
| --- | --- | --- | --- |
| `v223` | 基线排查，读取背包与天赋日志 | 背包发放成功，但面板不打开 | 排除发放失败 |
| `v224` | 将 Reforged 新背包物品表强制输出为 `w3t v3` | 日志新增能力等级后仍为 `AIni=0 AEqu=0 ASde=0` | `w3t v2/v3` 不是根因 |
| `v225` | 在物品入栏后显式补挂并永久化 `AIni/AEqu/ASde` | `BACKPACK_PANEL_SYNC` 记录 `after=0/0/0`；`Q=0` | 运行时拒绝直接添加这些能力 |
| `v226` | 监听普通/目标订单，点击背包时直接调用 `UnitUseItem` | 日志没有 `BACKPACK_ITEM_ORDER` | 点击没有产生可捕获订单 |
| `v227` | 自定义背包能力仍为 0 时，替换为原生 `ebac` | 构建完成，但未进行运行时测试即停止 | 方案未验证，已回退 |

## 已回退内容

以上 `v224` 至 `v227` 的代码和测试改动均已撤销：

- 移除强制 `w3t v3` 输出和审计；
- 移除 `AIni/AEqu/ASde` 显式补挂；
- 移除 `BACKPACK_PANEL_SYNC` 诊断；
- 移除物品订单直通和 `BACKPACK_ITEM_ORDER`；
- 移除原生 `ebac` 兜底和 `BACKPACK_NATIVE_*`；
- 工具版本恢复为 `v223`；
- 保留工作区原本已有的 `AInv` 检查和天赋相关修改。

本次生成的 `ALAS-Offline-v224` 至 `ALAS-Offline-v227` 构建已移入回收站，
桌面快捷方式恢复到 `v223`。

没有修改或重建用户自己的战役成品。

## 如果继续排查

下一步应优先验证以下边界，而不是继续改背包对象：

1. 在目标章节创建并直接发放原生 `ebac`，观察原生面板是否工作；
2. 在同一章节尝试添加一个纯原生技能和一个简单自定义技能，确认是
   “所有能力添加失败”还是仅背包/天赋相关 ID 失败；
3. 检查该战役脚本是否在其他位置修改玩家控制、技能栏、物品栏 UI 或
   整体禁用技能对象；
4. 用一个最小 Reforged 测试图加载该章节的 `war3map.w3a`，判断异常来自
   章节脚本还是对象表内容。

以上均需用户进入游戏验证；自动化代理不得启动或操作游戏。
