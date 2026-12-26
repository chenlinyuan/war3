# ALAS Lost Temple：战刃冲锋长路预算与施法状态交接

> 文档日期：2026-12-23
> 用途：在新会话中继续实现 Lost Temple 战刃“雷霆冲锋”的下一阶段改动
> 当前工作区：`G:\工作项目\Work\war3`

## 0. 给新会话的结论摘要

当前版本已经实现并验证了战刃冲锋的自动寻路、性能档位、无路径直线兜底、提前施法动画等改动，用户对当前冲锋效果基本满意，不需要重做。

下一阶段只做两组改动：

1. 只提高“实际路径长度预算”，允许目标点仍在1200施法距离内、但绕路较长时，在英雄敏捷足够的情况下完成到目标点。
2. 把冲锋拆成明确的“施法阶段”和“冲锋位移阶段”，处理打断、霸体和玩家按 `S/H` 主动停止。

关键边界：

- **不要把技能施法距离从1200扩大。**
- **不要把 `3000` 写进技能或物品描述。**
- **不要用临时魔免作为霸体方案。**
- **不要用物理键盘监听模拟 `S/H`。**
- 不得启动、自动化、截图或操作 Warcraft III、World Editor 或工具 GUI。

## 1. 当前已经完成、不要重做的行为

以下功能已存在于当前源码和已打包地图中：

- 路线模式使用分片 A*，运行时性能档位为自动/低/默认/高。
- 单次规划总时限为1.0秒。
- 寻路成功时按前沿/目标点规则继续冲锋。
- 最终无路径或规划超时时，不再报失败和退款，而是朝鼠标点击方向生成单航点直线兜底。
- 直线兜底仍走现有碰撞、悬崖、建筑、树木和伤害逻辑；首步被墙挡住时表现为原地冲锋。
- 路线规划任务激活时就开始播放施法动画，寻路完成后不会重复从头播放。
- “到达目标点停止”设置已存在，开启时目标点成为B点，关闭时过B继续冲锋。
- 目标点周围会继续使用现有“到目标点停止/继续向前”逻辑。

最近一次已部署地图基线：

- 路径：`C:\Users\Administrator\Documents\Warcraft III\Maps\Mod\alas (4)LostTemple_LV.w3x`
- 大小：`1900077` 字节
- SHA-256：`75BC4BE7EADB4A6D9683D4F582FEC92498D764C664F057AE1487F00CDFFCF96E`

最近一次已打包工具基线：

- `dist\ALAS-Offline\ALAS-Offline.exe`
- SHA-256：`F91685EB809E390C0C7CCB4BB4A6772A1C344E56976BE47B29C969A1DEC2A09D`
- 包内 `scripts/warglaive/f.j`、`g.j` 与工作区一致。

这些哈希仅作基线，实施新改动后会变化。

## 2. 尚未实施：调整冲锋路径长度上限

### 2.1 用户最终确认的目标

用户的真实目标是解决以下情况：

- 鼠标B点仍然在现有1200施法距离内；
- 但到B点的实际路径需要绕路，原本因为1200路程预算不足而提前停下；
- 提高敏捷对应的路程预算后，高敏捷英雄可以完成绕路并到达B点。

因此：

- 保持技能施法距离 `aran=1200` 不变。
- 保持当前寻路、绕路、目标点停止和无路径兜底逻辑不变。
- 只调整敏捷公式算出的“实际路径/冲锋预算上限”。
- 不扩大 A* 的空间搜索范围，也不增加1.0秒规划时限。

### 2.2 新公式

完整版 `I106 / A113`：

```text
min(3000, max(600, 200 + 敏捷 × 10))
```

原公式上限为1200，现改为3000。

封印版 `I108 / A190`：

```text
min(800, 400 + 敏捷 × 5)
```

封印版每点敏捷加成从4改为5，正好是完全版每点敏捷加成10的一半。基础400和上限800保持不变。

### 2.3 关键代码位置

- `scripts/warglaive/g.j`
  - `WGL_CHARGE_BASE_DISTANCE`
  - `WGL_CHARGE_AGI_MULT`
  - `WGL_CHARGE_MAX_DISTANCE`
  - `WGL_CHARGE_PLANNING_DISTANCE`
  - `WGL_CHARGE_MIN_DISTANCE`
  - `WGL_SEALED_CHARGE_BASE_DISTANCE`
  - `WGL_SEALED_CHARGE_AGI_MULT`
  - `WGL_SEALED_CHARGE_MAX_DISTANCE`
- `scripts/warglaive/f.j`
  - `WGL_OnChargePoint`：计算 `chargeDistance`、`planningDistance` 和 `stopAtTarget`。
  - `WGL_RouteStage1Done`：用 `path_length <= chargeDistance` 判断是否到达B，否则按预算截断。
  - `WGL_RoutePrepareStraightFallback`：兜底也使用同一个 `chargeDistance`。

注意：B点仍在1200施法距离内，所以不需要修改 `WARGLAIVE_CHARGE_CAST_RANGE`、`A113.aran` 或 `A190.aran`。

### 2.4 描述文案

用户明确要求不要把 `3000` 写进描述。

但完整版现有描述中的“最高1200”会在本次修改后变成错误信息，因此实施时需要处理该陈旧上限文案，不能留下“最高1200”。

可能涉及：

- `tools/war3map-injector/add_warglaive_lt30.py` 的 `CHARGE_DESCRIPTION`
- `tools/war3map-injector/build_losttemple_talent_tree.py` 的 `sealed_charge_tip`
- 其他由 `WGL.CHARGE_DESCRIPTION` / `ITEM.WARGLAIVE_CHARGE_DESCRIPTION` 派生的位置

如果修改技能或物品描述，必须先按仓库规则读取：

- `docs/07-参考/War3改图避坑总表.md` 第3.7节
- 对应对象数据说明

然后运行 UI 文案布局与对象复制的相关回归测试。

## 3. 尚未实施：施法阶段与冲锋移动阶段

### 3.1 两个明确阶段

必须把当前“全程暂停英雄”的模型拆成两个状态。

#### 施法阶段

从按下技能、寻路、播放施法前摇，到开始实际位移之前：

- 按正常施法处理。
- 眩晕、缠绕、沉默等状态可以打断。
- 被打断时立即取消路线任务、施法动作、冲锋计时器和后续直线兜底。
- 恢复普通移动、寻路和玩家操作。
- 已消耗的魔法与冷却不返还。

#### 冲锋位移阶段

英雄开始实际移动后：

- 进入“冲锋霸体”状态。
- 眩晕、魔鬼缠身等控制不再自动中止冲锋。
- 缠绕、沉默等状态也不会自动中止冲锋。
- 脚本继续按固定步进更新英雄坐标。
- 控制状态仍然可以存在并保持正常持续时间；冲锋结束后，剩余控制继续生效。
- 不添加临时魔免或“不可选中”能力。

### 3.2 玩家按 `S/H` 主动停止

不要监听物理键盘事件，不要使用 `BlzTriggerRegisterPlayerKeyEvent` 模拟取消。

利用 Warcraft 引擎自身的命令接收机制：

- 冲锋期间不通过 `PauseUnit` 锁死英雄。
- 用显式冲锋状态保护普通移动、攻击和其他指令。
- 监听 `EVENT_PLAYER_UNIT_ISSUED_ORDER`。
- 收到以下命令时，取消当前冲锋：
  - `OrderId("stop")`，对应 `S`
  - `OrderId("holdposition")`，对应 `H`
- 取消后：
  - 英雄停在当前坐标；
  - 清理路径、特效、临时状态和计时器；
  - 恢复普通寻路与操作；
  - 不返还魔法和冷却；
  - 不再结算后续路径伤害。

引擎自然会处理不同控制状态：

- 眩晕、魔鬼缠身等使单位无法接受玩家命令的状态：玩家发不出 `S/H`，所以不能取消，这是预期行为。
- 沉默只禁用技能，停止和保持原位仍是基础命令：玩家可以按 `S/H` 取消。
- 缠绕限制普通移动，但不阻止停止命令：玩家也可以按 `S/H` 取消。
- 冲锋时玩家发出的普通移动、攻击等其他指令应被忽略，不改变路线，也不中止冲锋。
- 死亡、单位被移除、地图脚本强制终止仍可结束冲锋。

### 3.3 当前实现里需要重点修改的地方

- `WGL_OnChargePoint` 当前直接调用 `PauseUnit(caster, true)`；这会屏蔽玩家输入，需要替代方案。
- `WGL_BeginChargeTick` 当前会在单位眩晕或暂停状态不符合预期时中止。
- `WGL_ChargeTick` 当前会在 `IsUnitType(caster, UNIT_TYPE_STUNNED)` 时中止冲锋。
- `WGL_FinishCharge` 负责恢复暂停、寻路、获取范围和冷却，需要与新状态机统一。
- 当前已有 `WGL_ORDER_TRIGGER`，注册的是点目标 `EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER`；需要另行处理普通即时指令事件，不能混淆两套订单。
- 不要用魔免、不可选中或移除控制 buff 来伪造霸体；需求是“控制可以命中，但冲锋位移不被控制状态中断”。

## 4. 新状态机建议

建议显式记录至少三种状态：

```text
NONE      普通
CASTING   施法/寻路，可被控制打断
CHARGING  实际位移，不可被控制打断，可被引擎允许的S/H取消
```

阶段切换点：

- 技能施放成功：`NONE -> CASTING`
- 路径规划完成并开始实际位移：`CASTING -> CHARGING`
- 正常到B、到距离上限、碰撞停止：
  - 取决于最终阶段，执行统一收尾并回到 `NONE`
- 施法阶段被眩晕/缠绕/沉默打断：
  - `CASTING -> NONE`，无直线兜底
- 冲锋阶段收到有效 `stop/holdposition`：
  - `CHARGING -> NONE`

## 5. 必做回归测试

至少覆盖以下规则：

1. 完整版预算公式：
   - 敏捷100时路程预算为1200；
   - 敏捷200时路程预算为2200；
   - 高敏捷最终封顶3000。
2. 封印版预算公式：
   - 敏捷加成为5；
   - 敏捷80左右达到上限800。
3. 1200施法距离保持不变。
4. B点在1200内且绕路1800：
   - 敏捷100、预算1200时会截断；
   - 敏捷200、预算2200时能完成到B。
5. 施法阶段受眩晕、缠绕、沉默打断：
   - 取消路线任务；
   - 不触发直线兜底；
   - 恢复单位状态；
   - 不返还魔法/冷却。
6. 冲锋阶段受眩晕、缠绕、沉默：
   - 冲锋继续；
   - 控制状态不被移除；
   - 冲锋结束后剩余控制仍有效。
7. 冲锋阶段玩家按 `S/H`：
   - 立即停在当前位置；
   - 清理状态和特效；
   - 后续不造成路径伤害；
   - 不返还魔法/冷却。
8. 眩晕/魔鬼缠身导致玩家无法发出停止命令时冲锋继续；沉默/缠绕时 `S/H` 仍能取消。
9. 冲锋时普通移动、攻击命令不改变冲锋路线。
10. 无路径和规划超时仍遵循当前直线兜底，并继续使用新的路程预算。

## 6. 验证命令

专项测试：

```powershell
& '.venv\Scripts\python.exe' -m unittest -q `
  'tools.war3map-injector.tests.test_losttemple_warglaive_charge'
```

全量注入器测试：

```powershell
& '.venv\Scripts\python.exe' -m unittest discover -q `
  -s 'tools\war3map-injector\tests'
```

JASS 静态检查：

```powershell
& '.venv\Scripts\python.exe' `
  'tools\war3map-injector\check_locals.py' `
  'scripts\warglaive\f.j' 'scripts\warglaive\g.j'
```

差异检查：

```powershell
git diff --check -- `
  scripts/warglaive/f.j scripts/warglaive/g.j `
  tools/war3map-injector/tests/test_losttemple_warglaive_charge.py
```

Lost Temple 重新打包：

```powershell
& '.venv\Scripts\python.exe' 'tools\alas-offline\alas_offline.py' --cli `
  --target-client reforged `
  --source 'C:\Users\Administrator\Documents\Warcraft III\Maps\Download\Season9\(4)LostTemple_LV.w3x' `
  --output 'C:\Users\Administrator\Documents\Warcraft III\Maps\Mod\alas (4)LostTemple_LV.w3x' `
  --overwrite `
  --equipment-mode item `
  --artifact-hotkey-finger F `
  --artifact-hotkey-frost D `
  --artifact-hotkey-warglaive C `
  --new-backpack `
  --new-backpack-panels inventory,equipment,stats,talents `
  --universal-talents `
  --talent-tree sealed-artifact-contract `
  --agility-talents `
  --wild-equipment-drops `
  --runtime-debug-logs `
  --no-drop-art
```

打包后核对部署文件大小、SHA-256，以及注入报告里的新常量和状态机代码。不要启动游戏；需要实机验证时，只提供操作步骤和预期结果。

## 7. 工作区与发布约束

- 工作树已有大量历史改动，属于用户成果，不得 `git reset --hard`、`git checkout --` 或覆盖无关文件。
- 不得启动或操作 Warcraft III、World Editor、游戏窗口或地图编辑工具 GUI。
- 地图修改应继续限定在 Lost Temple 战刃冲锋相关脚本、测试和必要描述生成链。
- 只有用户明确要求打包时才执行地图覆盖部署。
- 如果用户要求打包工具，构建后必须在同一轮更新桌面快捷方式 `ALAS 离线改图工具.lnk`，让快捷方式指向新生成的可执行文件，并静态回读验证。
- 不要用 `--skip-disabled-icons`。
- 不要扩大无关系统、物品、天赋或地图特性。

## 8. 可直接粘贴到新会话的提示词

```text
请先阅读交接文档：
G:\工作项目\Work\war3\docs\ALAS-LostTemple-战刃冲锋-长路预算与施法状态-新会话交接.md

同时完整阅读：
- C:\Users\Administrator\.codex\skills\war3-map-modding\SKILL.md
- C:\Users\Administrator\.codex\skills\alas-war3-map-system\SKILL.md

请基于文档中的当前基线，继续完成尚未实施的两项改动：
1. 完整版冲锋路程预算封顶提高到3000，封印版敏捷加成改为完全版的一半（每点敏捷加成5）；不要扩大1200施法距离，不要重做现有寻路和直线兜底逻辑，也不要把3000写进描述。
2. 将冲锋拆分为可被眩晕/缠绕/沉默打断的“施法阶段”和不可被控制打断、但允许玩家按S/H主动停止的“冲锋位移阶段”。不要添加临时魔免，不要用物理键盘监听模拟S/H；应利用魔兽引擎自身的命令接收与单位可操作状态。

修改前先检查当前工作树和相关代码，保留所有已有无关改动。修改后补齐回归测试，运行文档中的专项测试、全量测试、check_locals 和 diff 检查。不要启动游戏或编辑器；如涉及描述文案，先阅读并遵守 UI 文案规则。完成后重新打包 Lost Temple 地图并核对部署哈希。
```
