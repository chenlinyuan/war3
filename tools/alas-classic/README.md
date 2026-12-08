# ALAS Classic 1.27 神器版

这是一个独立于现有 ALAS 改图工具的经典版单图工具。它不会修改
`tools/alas-offline` 的默认行为，也不会启动 Warcraft III 或 World Editor。

## 第一版范围

- 四翼：`I100`、`I101`、`I102`、`I104`
- 魔神之握：`I103`
- 霜之哀伤：`I105`
- 卓越工程终端：`I10B`
- 超载工程终端：`I10C`
- 物品浏览器与英文/ID 别名

本版不包含：

- 蛋刀 `I106`
- 灵魂契约树
- 新背包/装备栏
- 野怪掉落、战役处理、存档修复
- 坐骑

所有主动技能统一放在物品 `iabi/icid` 中。经典版不依赖
`BlzUnitItemInEquipmentSlot`、`ConvertLoadoutSlot`、扩展背包或
`EVENT_PLAYER_UNIT_DAMAGED`。

恶魔之翼第一版采用历史经典版的“闪烁”，不使用 Reforged 的动态
“天神下凡”字段修改。

## 使用

命令行：

```powershell
python tools\alas-classic\alas_classic.py --cli `
  --source "clean-classic-map.w3x" `
  --output "alas classic-map.w3x"
```

不传参数会打开独立 GUI。可分别关闭：

```text
--no-wings
--no-hand
--no-frostmourne
--no-terminals
--no-doctor
```

运行 `build_portable.ps1` 重建工具后，会自动把桌面快捷方式
`ALAS-Classic.exe - 快捷方式.lnk` 指向最新的
`dist\ALAS-Classic-v2\ALAS-Classic.exe`，并保留原快捷方式名称、参数和图标。

## 静态门禁

构建必须通过：

- 1.24/1.27 pjass
- Map Doctor 1.27
- 禁止 Reforged API 扫描
- 物品技能槽与 `icid` 检查
- 终端对象与 `gcel` 经典基底检查
- MDX v800 与导入资源回读
- 最终地图 SHA-256

## 需要实机确认

静态构建不会启动游戏。需要实机确认：

1. `itembrowser` 有响应。
2. `additem I100`、`I101`、`I102`、`I104`、`I103`、`I105`、`I10B`、`I10C`
   均能找到。
3. 四翼模型、闪避/光环/重生和物品主动技能正常。
4. 魔神之握可由物品释放死亡之指，击杀奖励正常。
5. 霜之哀伤可由物品释放冰封践踏，霜冻新星和噬魂正常。
6. 卓越/超载终端可召唤机器人；机器人可建造、维修和采集。
