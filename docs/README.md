# 📚 War3 地图编辑知识库

本知识库收集 Warcraft III（魔兽争霸3）地图编辑 / Mod 制作相关资料，按主题分目录组织。

> 适用版本：以 **Reforged 1.32+ / 2.0 / 3.0** 为主，同时标注经典版（1.27 / 1.28）差异。

## 目录导航

| 目录 | 内容 |
| --- | --- |
| [`00-入门/`](00-入门/) | 环境搭建、工具安装、第一个地图、术语表 |
| [`01-地图文件格式/`](01-地图文件格式/) | .w3x/.w3m 容器格式、war3map.* 各文件二进制规范 |
| [`02-脚本编程/`](02-脚本编程/) | JASS、vJASS、Lua、Wurst、触发器编程与 API |
| [`03-对象数据/`](03-对象数据/) | 单位/技能/物品/升级/增益 等对象数据（SLK + 对象数据） |
| [`04-触发器与GUI/`](04-触发器与GUI/) | 触发器编辑器、GUI 事件/条件/动作 |
| [`05-资源制作/`](05-资源制作/) | 模型(mdx)、贴图(blp)、图标、音效、UI |
| [`06-工具链/`](06-工具链/) | 第三方编辑器、MPQ 工具、反编译、Lua 转译、脚本注入 |
| [`07-参考/`](07-参考/) | API 参考、常量表、崩溃列表、外部链接汇总 |
| [`99-模板与片段/`](99-模板与片段/) | 可复用的 JASS/Lua 代码模板 |

## 核心概念速览

> 实战修改、移植和排错优先阅读：[War3 改图避坑总表](07-参考/War3改图避坑总表.md)。
>
> KK/KKWE、小佳系列战役的商城白名单、防作弊分支、缓存传递与软锁总流程：[小佳战役单机化与防作弊解除](07-参考/小佳战役单机化与防作弊解除.md)。
>
> 每次交付前还必须执行：[alas 战役命名、去重与改图后验收规则](alas战役命名与去重规则.md)。
>
> 通用天赋树结构、成长规则、对象 ID 与重置流程：[通用天赋树](通用天赋树.md)。
>
> 对战英雄专属天赋开关、恶魔猎手初版树与脚本边界：[英雄独立天赋](英雄独立天赋.md)。

```mermaid
graph TD
    A[地图 .w3x] --> B[MPQ 容器]
    B --> C[war3map.w3i 地图信息]
    B --> D[war3map.w3e 地形]
    B --> E[war3mapUnits.doo 单位]
    B --> F[war3map.doo 装饰物]
    B --> G[war3map.j / war3map.lua 脚本]
    B --> H[war3map.w3u/w3a/w3t 对象数据]
    B --> I[war3map.wts 字符串表]
    B --> J[war3map.imp 导入资源]
    G --> K[JASS 或 Lua 运行时]
    K --> L[common.j 原生函数]
    K --> M[blizzard.j BJ 函数]
```

## 最权威的外部资源

| 资源 | 说明 | 链接 |
| --- | --- | --- |
| **Hive Workshop** | 最大的 War3 mod 社区，教程/资源/工具 | https://www.hiveworkshop.com/ |
| **JassDoc** | JASS API 百科全书（含 bug 注解） | https://github.com/lep/jassdoc |
| **Jassbot** | JASS API 搜索引擎 | https://lep.nrw/jassbot/ |
| **WC3MapSpecification** | war3map.* 文件格式规范 | https://github.com/ChiefOfGxBxL/WC3MapSpecification |
| **WC3MapTranslator** | war3map ⇄ JSON 互转工具 | https://github.com/ChiefOfGxBxL/WC3MapTranslator |
| **Warcraft3-Formats-KaitaiStruct** | Kaitai 结构化的文件格式定义 | https://github.com/WaterKnight/Warcraft3-Formats-KaitaiStruct |
| **WurstScript** | 现代 War3 编程语言 | https://github.com/wurstscript/WurstScript |

## 使用说明

- 文档以 **中文** 撰写，代码、API 名称、文件格式名保留英文。
- 每个文档顶部标注适用范围与版本。
- 引用外部资料时保留原始链接，便于溯源。
- 本知识库持续更新，欢迎补充。

## 实验归档

- [2026-12-30 冲锋与狩猎停顿、穿透实验](07-参考/实验归档/2026-12-30-冲锋狩猎停顿与穿透实验/README.md)：已回退的实验方案、最终参数和完整代码快照。
