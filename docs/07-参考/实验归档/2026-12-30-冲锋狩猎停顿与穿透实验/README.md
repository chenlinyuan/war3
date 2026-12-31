# 2026-12-30 冲锋与狩猎停顿、穿透实验归档

## 状态

本目录保存 2026-12-30 对 Lost Temple 雷霆冲锋与“狩猎”追击进行的一套实验性改动。

实际运行后效果较差，已决定回退。本目录仅用于知识库留档，不代表当前生效实现。

回退基线：

- Git 标签：`losttemple-charge-smooth-turn-pre-pause-20261227`
- 基线提交：`94551af55f6087fb7d76d14d1c3cb34809fca5b6`
- 基线行为：无停顿、分拍平滑转向、侧移修正、提前预规划追击

## 最终实验方案

### 主冲锋与狩猎节奏

- 主冲锋改为原版被遗忘者 `A6FV` 冲锋的持续加速节奏。
- 每 `0.03` 秒推进一次。
- 初始步长为 `15`，每个移动节拍增加 `0.8`。
- 首个实际移动步长为 `15.8`，对应约 `527` 距离/秒。
- 动画从 `100%` 随时间倍率增加到约 `207%`。
- 每段移动结束后切入 `Attack 2`、`200%` 时间倍率，定格约 `0.42` 秒。
- 每段狩猎开始前至少停顿 `0.12` 秒。
- 路线在停顿期间计算，不再提前预规划。
- 路线完成后直接朝向路线第一段方向，与主冲锋的即时朝向方式一致。
- 删除狩猎侧移、分拍原地转向以及侧移后重新规划。

### 终点穿透与目标选择

- 终点穿透过冲距离：`20 -> 120`。
- 终点穿透候选上限：`210 -> 310`。
- 普通狩猎目标搜索半径：`500 -> 600`。
- 兜底狩猎目标搜索半径：`700 -> 800`。
- 单轮最多评估 `3` 条路线，优先撞击怪物数量，其次路线长度和转弯次数。

### 特效与动画生命周期

- 破风特效 `ValiantCharge.mdl` 仅在实际位移期间存在。
- 主冲锋或狩猎停下进入命中定格时立即销毁破风特效。
- 命中定格结束后恢复 `Stand` 动画与 `100%` 时间倍率。
- 下一段狩猎开始移动时重新创建破风特效并启动新的加速动画。

## 最终参数

| 参数 | 最终实验值 |
| --- | ---: |
| 冲锋/狩猎移动间隔 | `0.03` 秒 |
| 初始移动步长 | `15.0` |
| 每拍加速度增量 | `0.8` |
| 初始动画 | `100%` |
| 动画加速阈值 | `200%` |
| 动画实际峰值 | 约 `207%` |
| 命中定格节拍 | `14` 拍，约 `0.42` 秒 |
| 每段狩猎前最短停顿 | `4` 拍，约 `0.12` 秒 |
| 普通目标半径 | `600` |
| 兜底目标半径 | `800` |
| 穿透过冲起点 | `120` |
| 穿透候选上限 | `310` |

## 失败原因

- 每段命中后固定切入 `Attack 2` 定格，使连续狩猎显得频繁中断。
- 多点狩猎与停顿叠加后整体节奏拖沓，动画连续性不如旧版。
- 增大穿透和索敌范围后，选择出的路线虽然更长，但视觉效果没有达到预期。

## 代码快照

`code/` 保存最终实验版本的相关源码、Classic 生成结果和测试：

- `scripts/warglaive/f.j`
- `scripts/warglaive/g.j`
- `tools/war3map-injector/tests/test_losttemple_warglaive_charge.py`
- `tools/war3map-injector/tests/test_losttemple_talent_tree_switch.py`
- `tools/alas-classic/port_reforged_charge_router.py`
- `tools/alas-classic/classic_build.py`
- `tools/alas-classic/classic_artifacts.py`
- `tools/alas-classic/tests/test_classic_artifacts.py`
- `tools/alas-classic/payload/artifacts/f.j`
- `tools/alas-classic/payload/artifacts/g.j`

`changes-vs-baseline.patch` 是该快照相对旧版基线标签的统一差异补丁。

## 恢复实验版本

在仓库根目录执行：

```powershell
Copy-Item -LiteralPath `
  "docs\07-参考\实验归档\2026-12-30-冲锋狩猎停顿与穿透实验\code\scripts\warglaive\f.j" `
  "scripts\warglaive\f.j" -Force
```

其余文件按 `code/` 下的相同相对路径复制回源码目录即可。
