---
name: war3-map-editing
description: Warcraft III 地图编辑 / Mod 制作专业知识。当用户需要创建、编辑、调试 War3 地图（.w3x/.w3m）、编写 JASS/vJASS/Lua 脚本、操作对象数据（单位/技能/物品）、处理 war3map.* 文件格式、导入自定义资源、排查内存泄漏或 desync 时使用本技能。触发词：war3, 魔兽争霸3, Warcraft III, 地图编辑, World Editor, JASS, vJASS, war3map, w3x, 触发器, 对象编辑器, 技能制作, 模型导入, MPQ。
---

# Warcraft III 地图编辑技能

本技能提供 War3 地图编辑 / Mod 制作的领域知识与工作流程。

## 知识库位置

本仓库的知识库位于 `docs/`：

| 目录 | 内容 |
| --- | --- |
| `docs/00-入门/` | 环境搭建、第一个地图、术语表 |
| `docs/01-地图文件格式/` | .w3x 容器、war3map.* 二进制格式 |
| `docs/02-脚本编程/` | JASS / vJASS / Lua / API / 内存与 desync |
| `docs/03-对象数据/` | 单位、技能、物品、升级、增益 |
| `docs/04-触发器与GUI/` | 触发器编辑器、GUI 速查、GUI→JASS |
| `docs/05-资源制作/` | 模型、贴图、图标、音效、UI |
| `docs/06-工具链/` | 编辑器、MPQ/CASC、脚本、资源工具 |
| `docs/07-参考/` | 外部链接、常量、崩溃、版本差异 |
| `docs/99-模板与片段/` | 可复用代码模板与设计模式 |

## 工作流程

### 场景 1：创建新地图

1. 阅读 `docs/00-入门/第一个地图.md`。
2. 确定脚本语言（新项目推荐 Lua，见 `docs/02-脚本编程/脚本语言概览.md`）。
3. 在 `maps/<地图名>/` 创建工程目录。
4. 使用 World Editor 或编程方式（War3Net）创建地图。

### 场景 2：编写脚本

1. 确认脚本语言（JASS / Lua）。
2. 参考 `docs/02-脚本编程/`：
   - JASS → `JASS基础.md`
   - Lua → `Lua编程.md`
   - API → `API参考.md`
3. 使用 `docs/99-模板与片段/` 中的模板起步。
4. **必读** `docs/02-脚本编程/内存泄漏与Desync.md`。

### 场景 3：操作对象数据

1. 参考 `docs/03-对象数据/`。
2. 单位字段 → `单位数据.md`
3. 技能字段 → `技能数据.md`
4. 物品/升级 → `物品与升级.md`

### 场景 4：处理地图文件格式

1. 参考 `docs/01-地图文件格式/`。
2. 使用 WC3MapTranslator 转换 war3map.* ⇄ JSON。
3. 使用 War3Net（C#）编程读写。

### 场景 5：导入自定义资源

1. 参考 `docs/05-资源制作/资源导入.md`。
2. 注意路径规范（反斜杠、大小写敏感）。
3. 模型需同时导入贴图。

### 场景 6：排查问题

1. 崩溃 → `docs/07-参考/常见崩溃与问题.md`
2. 内存泄漏 → `docs/02-脚本编程/内存泄漏与Desync.md`
3. Desync → 同上
4. 版本兼容 → `docs/07-参考/版本差异.md`
5. 主动装备、技能栏同步、物品落地特效、法球字段 →
   `docs/07-参考/主动装备技能与物品特效排障.md`

## 核心原则

### 性能、体积与构建时间确认

- 任何地图或战役改动前，都要评估它是否会增加周期性全图扫描、定时器、
  特效/单位创建或逐单位处理，从而影响游戏帧率。
- 评估新增资源、重复对象数据或额外打包步骤造成的成品体积增长。
- 评估重复解包、重打包、重压缩或可提前完成的全图扫描造成的构建时间增长。
- 优先采用事件驱动、有界处理、资源复用和一次解包/一次打包流程。
- 如果方案可能造成明显帧率下降、成品体积明显变大或构建时间明显变长，
  必须先向用户说明权衡并取得确认，再执行改动。

### 内存管理

- **所有创建的对象必须销毁**：`DestroyGroup`, `RemoveLocation`, `DestroyTimer` 等。
- **JASS 中所有局部 agent 变量必须置 `null`**。
- **Lua 中不需要置 nil**，但需手动销毁游戏对象。

### 同步（多人游戏）

- **`GetLocalPlayer` 块内只做视觉/本地操作**（摄像机、UI、声音）。
- **禁止在 `GetLocalPlayer` 块内改变游戏状态**（创建/销毁单位、修改属性）。
- **Lua 中 table 遍历需排序**（`pairs` 顺序不确定）。
- **`table.sort` 需加唯一 tie-breaker**。
- **随机数必须在同步上下文调用**。

### 版本兼容

- Reforged 地图默认不兼容经典版。
- 使用 Lua / Frame API 会破坏经典版兼容性。
- 通过 `war3map.w3i` 的 Editor Version 控制兼容性。

### 对象悬浮说明

- 禁止在 `utub`、`ides`、`aub1`、`fube` 中写真实 CR/LF 或 Python 字符串转义 `\n`；换行只能
  使用 War3 的 `|n`。
- **同一技能、同一效果、同一句话必须保持连续**：不要在逗号、分号、并列项或句子中间主动插
  `|n` 强行排版，让游戏界面自动换行。`|n` 只用于分隔不同技能、不同能力段或真正的段落。
- 中文数字表达中，**汉字、百分比、括号与数字或 `+/-/×` 运算符之间不留半角空格**：
  写成 `攻击速度+100%`、`造成100点伤害`、`100+4×力量`。Reforged 会把数字前的空格当作自动
  换行点，表现为数字或 `+100%` 单独掉到下一行。
- 同一物品的 `utub` 与 `ides` 使用同一份文案；颜色标签 `|cAARRGGBB` / `|r` 必须成对闭合，
  修改后回读最终对象数据。
- 删除重复类别和废话式说明：不重复物品名标题，不写“永久物品”“一次性物品”“使用后不会
  消耗”，不写没有信息量的“弱化/封印”效果前缀，不列“不提供某技能”，主动技能说明不重复
  冷却和耗魔（界面确实需要说明代价时除外）。
- 用户要求沿用原版短说明时，只保留原版式标题，并把 `utub` 显式写成空字符串。删除覆盖项
  只会继承基底对象的描述，并不等于清空；自定义单位若继承自带说明的原版建筑，尤其要回读
  最终字段，防止显示基底建筑的旧文案。
- 文案必须与对象字段和脚本实现一致：写数值前核对实际配置，区分“最大生命/当前生命”、
  “攻击速度/移动速度”和“智力/攻击速度”等容易写错的属性；技能改名后，物品、技能和 Buff
  文案一起同步。
- 修复同类问题时增加生成级回归测试：拒绝原始换行、三个以上连续 `|n`、未闭合颜色标签，并
  用完整句子断言关键效果内部没有被 `|n` 拆开；不要再按固定 48 列强制拆行。
- 每个维护中的生成器必须调用自己的 UI 文案校验器并在写出对象数据前失败；不能只把规则留在
  文档里靠人工记忆。离线工具的最低门禁是 `validate_ui_copy_layout`，并必须由对象数据测试
  覆盖。

### 原生变身与持续状态

- `AHav` 固定挂载原生 `BHav`；把 `abuf` 指向自定义 Avatar Buff 不会让它生效，不要用
  `B64C` 等自定义 Buff 判断变身是否持续。
- 原生 `AHav` 负责体型、血条锚点、魔法免疫和倒计时；不要再手动 `SetUnitScale`，也不要叠加
  `Amim`。脚本只补充护甲、攻击类型、攻速和移速，并在原生变身生效后重新写入、在 `BHav`
  存续期间保持。
- 先查对象回读和运行日志，再改生成链或最终归档，不凭印象判断原生 Buff、模型缩放或状态栏
  行为。
- 调试日志和额外屏幕消息只在用户要求或定位阶段保留；修复确认后删除，并用回归测试断言不再存在。

## 常用命令

```powershell
# 解包地图
MPQEditor.exe extract MyMap.w3x * ./MyMap_unpacked

# war3map.* → JSON
wc3maptranslator ./MyMap_unpacked --toJson

# JSON → war3map.*
wc3maptranslator ./MyMap_json --toWar

# 打包地图
MPQEditor.exe add MyMap.w3x ./MyMap_unpacked\* /r
```

## 权威参考

| 资源 | 链接 |
| --- | --- |
| Hive Workshop | https://www.hiveworkshop.com/ |
| JassDoc | https://github.com/lep/jassdoc |
| Jassbot | https://lep.nrw/jassbot/ |
| WC3MapSpecification | https://github.com/ChiefOfGxBxL/WC3MapSpecification |
| WC3MapTranslator | https://github.com/ChiefOfGxBxL/WC3MapTranslator |
| Lua 指南 | https://www.hiveworkshop.com/threads/a-comprehensive-guide-to-mapping-in-lua.341880/ |
| WurstScript | https://github.com/wurstscript/WurstScript |

## 注意事项

1. **不要假设 API 行为**：查询 JassDoc / Jassbot 确认。
2. **注意版本差异**：某些原生函数仅特定版本可用。
3. **多人大厅测试**：本地测试无法发现 desync。
4. **备份地图**：编辑前备份。
5. **资源路径大小写**：保持一致性。

## 工作区强制约束

- 严禁由代理主动启动、截图、点击、输入或操作 Warcraft III、World Editor
  或其他游戏/编辑器 GUI 进程，包括命令行 `-loadfile` 实机测试。
- 静态检查、构建、pjass、归档校验、哈希和 Map Doctor 仍须正常执行。
- 需要实机验证时，先停下并告诉用户准确的测试步骤、预期现象和反馈位置，
  不自行打开游戏。
- 每次重新打包离线工具，版本号递增；同一轮内把桌面快捷方式指向最新的
  `ALAS-Offline.exe`，回读验证目标、工作目录、图标和描述，但不启动工具。

## 输出规范

- 代码块标注语言（`jass` / `lua`）。
- 引用文件时使用相对路径。
- 提及 API 时给出完整签名。
- 涉及版本差异时明确标注。

## Process independence

- Warcraft III, World Editor, and the map-editing tool are separate programs.
  A running game or editor process must not block source inspection, builds,
  repacks, deployment, or static validation.
- A full game restart is required only before runtime verification, because
  the client may keep object and ability caches from an older artifact.

## Silent tool execution

- Every normal GUI or tool build must remain completely silent on Windows.
- All launched processes and nested descendants, including Worker, injector,
  Python, Node, Doctor, compaction, taskkill, and save-repair helpers, must use
  hidden startup information and `CREATE_NO_WINDOW`.
- No console or terminal window may flash during a build. Child stdout/stderr
  belongs in the tool log or an internal pipe, never in a visible window.
