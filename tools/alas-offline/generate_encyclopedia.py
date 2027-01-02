from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from version import APP_VERSION, BUILD_DATE


APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parents[1]
DEFAULT_OUTPUT = ROOT / "docs" / "百科"


@dataclass(frozen=True)
class NavItem:
    slug: str
    label: str


@dataclass(frozen=True)
class Page:
    slug: str
    nav_label: str
    title: str
    description: str
    render_body: Callable[[], str]


NAV_ITEMS = (
    NavItem("index", "百科首页"),
    NavItem("quick-start", "快速上手"),
    NavItem("modules", "功能与依赖"),
    NavItem("talents", "天赋图鉴"),
    NavItem("equipment", "神器与装备"),
    NavItem("workshops", "宝库与工程"),
    NavItem("reference", "参考与排错"),
)


def _file_name(slug: str) -> str:
    return "index.html" if slug == "index" else slug + ".html"


def _stat(value: str, label: str) -> str:
    return (
        '<div class="stat-card">'
        f'<strong>{value}</strong><span>{label}</span>'
        "</div>"
    )


def _callout(kind: str, title: str, body: str) -> str:
    return (
        f'<aside class="callout callout-{kind}">'
        f'<strong>{title}</strong><p>{body}</p></aside>'
    )


def _talent_node(code: str, title: str, effect: str) -> str:
    return (
        '<article class="node-card">'
        f'<span class="node-code">{code}</span>'
        f'<h4>{title}</h4><p>{effect}</p></article>'
    )


def _item_card(
    code: str,
    title: str,
    category: str,
    effect: str,
    tag: str,
) -> str:
    return (
        f'<article class="item-card" data-category="{category}" '
        f'data-search="{code} {title} {effect} {tag}">'
        f'<div class="item-emblem">{code}</div>'
        '<div class="item-copy">'
        f'<div class="item-top"><span class="tag">{tag}</span>'
        f'<span class="item-id">{code}</span></div>'
        f'<h3>{title}</h3><p>{effect}</p></div></article>'
    )


def render_index_body() -> str:
    return """
<section class="hero-panel">
  <div class="hero-copy">
    <p class="eyebrow">OFFLINE CODEX · LOCAL FIRST</p>
    <h1>把一张旧地图，变成一套完整系统。</h1>
    <p class="lead">这里说明 ALAS 离线改图工具的构建流程、功能依赖和注入内容。所有页面随工具本地打包，不联网，也不需要启动游戏或 World Editor。</p>
    <div class="hero-actions">
      <a class="button button-primary" href="quick-start.html">第一次使用：快速上手</a>
      <a class="button button-quiet" href="modules.html">查看功能依赖</a>
    </div>
  </div>
  <div class="hero-crest" aria-hidden="true">
    <svg viewBox="0 0 220 220" role="img">
      <path d="M110 47c20-18 49-21 76-10v103c-28-12-55-8-76 10-21-18-48-22-76-10V37c27-11 56-8 76 10Z"/>
      <path d="M110 48v102M24 32 1 47v97l23-15M196 32l23 15v97l-23-15"/>
      <path d="M59 76c12-3 24-1 34 6M59 98c12-3 24-1 34 6M127 82c10-7 22-9 34-6M127 104c10-7 22-9 34-6"/>
    </svg>
  </div>
</section>

<div class="stat-grid">
  __STATS__
</div>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">从这里开始</p>
    <h2>按你现在要解决的问题进入</h2>
    <p>先读操作页再查图鉴；图鉴中的对象 ID 和机制说明放在折叠区，方便普通使用与排障共用。</p>
  </div>
  <div class="card-grid card-grid-three">
    <a class="link-card" href="quick-start.html">
      <span class="card-index">01</span><h3>我还没构建过</h3>
      <p>从选源文件、预检查、勾选功能到查看结果，完整走一遍。</p>
    </a>
    <a class="link-card" href="talents.html">
      <span class="card-index">02</span><h3>我想了解天赋</h3>
      <p>对比经典天赋树与神器契约树，查看六层节点和神器获取路线。</p>
    </a>
    <a class="link-card" href="equipment.html">
      <span class="card-index">03</span><h3>我想了解装备</h3>
      <p>查看四翼、三件完整神器、独立技能、物品浏览器和装备协作。</p>
    </a>
    <a class="link-card" href="modules.html">
      <span class="card-index">04</span><h3>不知道选项能不能勾</h3>
      <p>先看模块依赖：哪些选项必须组合，哪些只对特定源文件开放。</p>
    </a>
    <a class="link-card" href="workshops.html">
      <span class="card-index">05</span><h3>我想了解宝库与工程</h3>
      <p>查看六座宝库、秘石合成、部署核心和工程终端。</p>
    </a>
    <a class="link-card" href="reference.html">
      <span class="card-index">06</span><h3>构建遇到问题</h3>
      <p>核对 GUI 与 CLI 参数、兼容边界和常见失败现象。</p>
    </a>
  </div>
</section>

<section class="section-block split-section">
  <div>
    <p class="eyebrow">工具主干</p>
    <h2>一次构建，依次完成四件事</h2>
  </div>
  <div class="flow-list">
    <div class="flow-step"><span>1</span><div><strong>识别源文件</strong><p>判断地图、战役、JASS/Lua 与可用模块。</p></div></div>
    <div class="flow-step"><span>2</span><div><strong>组合功能</strong><p>按依赖注入背包、天赋、装备、掉落、宝库和脚本。</p></div></div>
    <div class="flow-step"><span>3</span><div><strong>生成成品</strong><p>一次解包与一次封装，直接写出目标地图或战役。</p></div></div>
    <div class="flow-step"><span>4</span><div><strong>静态校验</strong><p>可选压缩、Map Doctor 与默认存档修复。</p></div></div>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">适用边界</p>
    <h2>先看客户端，再看功能</h2>
  </div>
  <div class="compare-grid">
    <article class="compare-card">
      <span class="tag tag-green">完整路线</span>
      <h3>Reforged 3.0</h3>
      <p>支持当前完整功能：新背包、通用天赋、神器契约、装备、掉落、宝库、合成与工程终端。</p>
    </article>
    <article class="compare-card">
      <span class="tag tag-gold">精简路线</span>
      <h3>Classic 1.27</h3>
      <p>以经典版物品浏览器为主。预检查中未开放的模块不会出现在可构建选项里。</p>
    </article>
  </div>
</section>
""".replace(
        "__STATS__",
        "".join(
            (
                _stat("2", "客户端路线"),
                _stat("6 层", "通用天赋树"),
                _stat("4 件", "核心翅膀"),
                _stat("3 件", "完整神器"),
            )
        ),
    )


def render_quick_start_body() -> str:
    return """
<section class="page-intro">
  <p class="eyebrow">QUICK START</p>
  <h1>从选图到成品，六步完成一次构建</h1>
  <p class="lead">第一次使用时保持选项克制：先预检查，再选择源文件真正支持的模块。工具运行时不会启动 Warcraft III 或 World Editor。</p>
</section>

<div class="steps">
  <article class="step-card"><span>01</span><div><h2>选择源文件</h2><p>选择 <code>.w3n</code> 战役、<code>.w3x/.w3m</code> 单图，或一个包含多张地图的文件夹。选择后工具会自动识别脚本类型并开始预检查。</p></div></article>
  <article class="step-card"><span>02</span><div><h2>确认成品路径</h2><p>单图填写目标文件，战役填写目标路径；批量源文件夹使用 ALAS-output 目录。同名成品存在时会自动归档旧成品后继续生成。</p></div></article>
  <article class="step-card"><span>03</span><div><h2>等待预检查结果</h2><p>只有预检查通过的功能才能勾选。若目标客户端、脚本类型或旧版 map-info 不符合条件，对应选项会保持禁用。</p></div></article>
  <article class="step-card"><span>04</span><div><h2>按依赖组合功能</h2><p>新背包是天赋栏的基础；通用天赋需要新背包与天赋栏；神器契约属于通用天赋的一种方案。装备、掉落和工程模块按源文件能力补充。</p></div></article>
  <article class="step-card"><span>05</span><div><h2>开始构建并查看日志</h2><p>点击“开始构建”。日志区会显示阶段、对象合并、脚本注入和校验结果。构建期间不要重复点击；需要中止时使用“停止”。</p></div></article>
  <article class="step-card"><span>06</span><div><h2>检查成品</h2><p>使用“打开成品目录”查看输出。静态构建完成只证明归档和生成步骤通过；游戏内表现仍应按你的测试流程验证。</p></div></article>
</div>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">推荐起点</p>
    <h2>第一张图的稳妥配置</h2>
  </div>
  <div class="table-wrap">
    <table>
      <thead><tr><th>项目</th><th>建议</th><th>原因</th></tr></thead>
      <tbody>
        <tr><td>目标客户端</td><td>Reforged</td><td>完整模块可用；需要经典版时再切到 Classic。</td></tr>
        <tr><td>基础压缩</td><td>开启</td><td>默认推荐，兼顾构建速度与体积。</td></tr>
        <tr><td>自动修复存档</td><td>开启</td><td>避免新脚本与现有存档不一致。</td></tr>
        <tr><td>深度压缩</td><td>按需开启</td><td>更慢，适合准备发布时使用。</td></tr>
        <tr><td>Map Doctor</td><td>发现问题时开启</td><td>属于额外深度检查，默认关闭以缩短迭代。</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">命令行示例</p>
    <h2>一条命令生成神器契约版</h2>
    <p>CLI 与 GUI 使用同一套构建参数。路径请替换为实际文件。</p>
  </div>
  <div class="code-block">
    <button class="copy-button" type="button">复制</button>
    <pre><code>ALAS-Offline-CLI.exe ^
  --target-client reforged ^
  --source "输入地图.w3x" ^
  --output "输出地图.w3x" ^
  --new-backpack ^
  --new-backpack-panels inventory,stats,equipment,talents ^
  --universal-talents ^
  --talent-tree sealed-artifact-contract</code></pre>
  </div>
</section>

__CALLOUT__

<section class="section-block next-links">
  <a class="link-card" href="modules.html"><h3>下一步：核对模块依赖</h3><p>查看每个选项会注入什么，以及哪些选项互相依赖。</p></a>
  <a class="link-card" href="reference.html"><h3>遇到问题：查看排错</h3><p>按禁用选项、输出路径、脚本类型和百科入口逐项排查。</p></a>
</section>
""".replace(
        "__CALLOUT__",
        _callout(
            "warning",
            "构建成功不等于实机验收",
            "静态检查可以确认对象、脚本、资源和归档结构；聊天命令响应、技能动画、掉落可见性与天赋面板仍需要进入游戏后由使用者确认。",
        ),
    )


def render_modules_body() -> str:
    return """
<section class="page-intro">
  <p class="eyebrow">MODULES</p>
  <h1>先确认依赖，再勾选功能</h1>
  <p class="lead">ALAS 的选项不是一组完全独立的开关。预检查决定哪些能力可用，新背包和天赋栏承载上层天赋与神器契约。</p>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">主依赖链</p>
    <h2>核心功能怎样组合</h2>
  </div>
  <div class="dependency-map" aria-label="核心模块依赖关系">
    <div class="dependency-box"><span>基础兼容</span><strong>预检查 / 数据迁移</strong><small>按源文件需要启用</small></div>
    <div class="dependency-arrow" aria-hidden="true">→</div>
    <div class="dependency-box"><span>容器层</span><strong>新背包系统</strong><small>30格背包与页面</small></div>
    <div class="dependency-arrow" aria-hidden="true">→</div>
    <div class="dependency-box"><span>上层系统</span><strong>天赋栏 / 通用天赋</strong><small>经典树或神器契约</small></div>
  </div>
  <p class="caption">数据迁移只对预检查判定为旧版格式的源文件开放；并非所有地图都需要先迁移。</p>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">模块矩阵</p>
    <h2>每个选项负责什么</h2>
  </div>
  <div class="table-wrap">
    <table class="wide-table">
      <thead><tr><th>模块</th><th>注入内容</th><th>前置或限制</th></tr></thead>
      <tbody>
        <tr><td>新背包系统</td><td>30格扩展背包、属性页、装备页、天赋页和背包技能。</td><td>需要预检查确认源文件支持；天赋功能依赖新背包。</td></tr>
        <tr><td>通用天赋树</td><td>每名英雄独立保存的六层三选一天赋树。</td><td>需要新背包与天赋栏；只在支持的 Reforged JASS/Lua 地图或战役开放。</td></tr>
        <tr><td>经典 / 神器契约</td><td>通用天赋使用不同第2层与第6层。</td><td>只改变方案，不替代新背包和通用天赋依赖。</td></tr>
        <tr><td>英雄独立天赋</td><td>对战英雄专属天赋。</td><td>当前开放范围以预检查和方案说明为准；首版图鉴不把它与通用树混写。</td></tr>
        <tr><td>神器、四翼与物品浏览器</td><td>完整神器、四翼、搜索与添加命令及对应脚本。</td><td>Reforged 走完整注入；Classic 以物品浏览器路线为主。</td></tr>
        <tr><td>野怪 / 战役装备掉落</td><td>按中立敌对单位和敌方英雄生成装备掉落。</td><td>野怪掉落面向单图，战役掉落按章节处理；可关闭 DE 掉落模型。</td></tr>
        <tr><td>宝库、合成与工程</td><td>六座宝库、部署核心、秘石合成和工程终端链路。</td><td>与通用天赋及源文件兼容检查联动。</td></tr>
        <tr><td>ALAS 修改指南</td><td>添加一条独立的操作说明任务。</td><td>默认不勾选，避免改变源地图或战役的任务日志。</td></tr>
        <tr><td>压缩、Doctor、存档修复</td><td>成品体积优化、深度检查和存档兼容修复。</td><td>基础压缩与自动修复默认开启；Doctor 与深度压缩按需开启。</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="section-block split-section">
  <div>
    <p class="eyebrow">装备技能归属</p>
    <h2>item 与 command 的区别</h2>
  </div>
  <div class="compare-grid compare-grid-compact">
    <article class="compare-card">
      <span class="tag tag-green">默认</span><h3>item</h3>
      <p>完整神器从装备栏使用，主动技能与装备面板绑定。适合新背包和装备栏路线。</p>
    </article>
    <article class="compare-card">
      <span class="tag tag-blue">兼容路线</span><h3>command</h3>
      <p>使用普通背包，主动技能进入英雄命令卡。适合没有装备栏或需要保持普通物品栏的地图。</p>
    </article>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">掉落模块</p>
    <h2>谁可以掉落</h2>
  </div>
  <div class="card-grid card-grid-three">
    <article class="info-card"><h3>单图野怪掉落</h3><p>面向中立敌对野怪，按等级缩放掉落品质。</p></article>
    <article class="info-card"><h3>战役装备掉落</h3><p>按章节扫描，覆盖中立敌对野怪与敌方英雄。</p></article>
    <article class="info-card"><h3>决定版掉落模型</h3><p>默认随构建导入；关闭可减小体积，但部分物品可能缺少可见地面模型。</p></article>
  </div>
</section>

__CALLOUT__
""".replace(
        "__CALLOUT__",
        _callout(
            "info",
            "不要跳过预检查",
            "工具会根据预检查结果禁用不支持的选项。手动改配置文件或命令行绕过限制，可能导致章节结构、脚本类型或对象数据不兼容。",
        ),
    )


def render_talents_body() -> str:
    contract_layers = (
        (
            "第 1 层 · 生存基础",
            (
                ("T100", "生生不息", "最大生命 +200，生命恢复 +8/秒。"),
                ("T101", "灵泉不竭", "最大魔法 +100，魔法恢复 +3/秒。"),
                (
                    "T102",
                    "阴阳调和",
                    "最大生命 +100，最大魔法 +50，生命恢复 +4/秒，魔法恢复 +1.5/秒。",
                ),
            ),
        ),
        (
            "第 2 层 · 神器契约分支",
            (
                (
                    "T500",
                    "本命神器",
                    "按主属性发放对应的封印神器：力量→霜之哀伤，敏捷→埃辛诺斯战刃，智力→魔神之握。",
                ),
                ("T501", "本源专精", "英雄主属性 +15。"),
                (
                    "T502",
                    "Alpha 工程终端",
                    "获得一次性 Alpha 工程终端，并解锁 Delta 与 Alpha 工程科技。",
                ),
            ),
        ),
        (
            "第 3 层 · 攻速、召唤与机动",
            (
                ("T103", "疾风骤雨", "攻击速度 +35%。"),
                ("T104", "万灵契约", "符合条件的召唤物获得最大生命 +600、攻击力 +30。"),
                ("T105", "身法兼备", "攻击速度 +20%，移动速度 +40。"),
            ),
        ),
        (
            "第 4 层 · 施法效率",
            (
                ("T109", "心随意动", "主动技能冷却时间 -20%。"),
                ("T110", "灵犀一点", "主动技能魔法消耗 -30%。"),
                ("T111", "奥术澎湃", "主动技能伤害 +20%。"),
            ),
        ),
        (
            "第 5 层 · 生存与输出",
            (
                ("T112", "金刚不坏", "斗志 +15%，魔法抗性 +15%。"),
                ("T113", "致命锋芒", "普通攻击有 25% 概率造成 2 倍伤害。"),
                ("T114", "血契回响", "攻击吸血 +20%，法术吸血 +15%。"),
            ),
        ),
        (
            "第 6 层 · 契约终局",
            (
                (
                    "T503",
                    "契约觉醒",
                    "根据第 2 层路线强化神器、属性或工程终端；持有 Alpha 工程终端时原位升级为卓越终端。",
                ),
                (
                    "T504",
                    "时之回响",
                    "主动技能释放后额外减少 5 秒剩余冷却。",
                ),
                ("T505", "咒法暴击", "法术暴击几率 +20%，法术暴击伤害 +50%。"),
            ),
        ),
    )
    contract_html = []
    for title, nodes in contract_layers:
        cards = "".join(_talent_node(*node) for node in nodes)
        contract_html.append(
            '<div class="talent-layer">'
            f'<h3>{title}</h3><div class="node-grid">{cards}</div></div>'
        )

    classic_panel = f"""
<div class="scheme-note"><strong>经典天赋树</strong><span>第 1、3、4、5 层与神器契约树共用同一组节点。</span></div>
<div class="talent-layer">
  <h3>第 2 层 · 攻击节奏</h3>
  <div class="node-grid">
    {_talent_node("T106", "力破千军", "近战普通攻击对主目标周围350范围敌人造成本次伤害的20%。")}
    {_talent_node("T107", "破势追击", "连续攻击同一目标叠层，每层攻击速度+7%，最多5层；满层后的下一击触发范围践踏。")}
    {_talent_node("T108", "燃灰", "连续攻击同一目标叠加燃灰，每次攻击追加层数×6伤害；目标死亡时触发范围爆炸。")}
  </div>
</div>
<div class="talent-layer">
  <h3>第 6 层 · 直接获得完整神器</h3>
  <div class="node-grid">
    {_talent_node("T115", "魔神之握", "直接获得完整神器：魔神之握。")}
    {_talent_node("T116", "邪刃契约", "直接获得完整神器：埃辛诺斯战刃。")}
    {_talent_node("T117", "霜冠王座", "直接获得完整神器：霜之哀伤。")}
  </div>
</div>
"""

    return f"""
<section class="page-intro">
  <p class="eyebrow">TALENT CODEX</p>
  <h1>六层三选一，每名英雄独立保存</h1>
  <p class="lead">通用天赋树适用于启用了新背包与天赋栏的英雄。默认方案是“神器契约树”；“经典天赋树”保留直接发放完整神器的路线。</p>
</section>

<section class="fact-strip">
  <div><strong>6 层</strong><span>每层只能选择 1 项</span></div>
  <div><strong>最多 6 点</strong><span>随英雄等级解锁</span></div>
  <div><strong>2 套方案</strong><span>神器契约 / 经典</span></div>
  <div><strong>按英雄隔离</strong><span>换皮、复活后继续同步</span></div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">神器契约主线</p>
    <h2>先拿封印神器，再完成契约觉醒</h2>
  </div>
  <div class="route-map">
    <div class="route-node"><span>第 2 层</span><strong>T500 本命神器</strong><small>按主属性发放封印神器</small></div>
    <div class="route-arrow">→</div>
    <div class="route-node"><span>第 6 层</span><strong>T503 契约觉醒</strong><small>持有 T500 时发放一次性解封符</small></div>
    <div class="route-arrow">→</div>
    <div class="route-node route-end"><span>使用解封符</span><strong>完整神器</strong><small>原位转为魔神之握 / 战刃 / 霜之哀伤</small></div>
  </div>
  <p class="caption">完整神器与封印神器由英雄物品所有权管理；同一英雄只能持有一件完整神器。</p>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">方案切换</p>
    <h2>查看两套树的差别</h2>
  </div>
  <div class="scheme-switch" role="group" aria-label="选择天赋方案">
    <button class="switch-button" type="button" data-scheme-target="contract" aria-pressed="true">神器契约树（默认）</button>
    <button class="switch-button" type="button" data-scheme-target="classic" aria-pressed="false">经典天赋树</button>
  </div>
  <div class="scheme-panel" data-scheme="contract">
    <div class="scheme-note"><strong>神器契约树</strong><span>替换经典树第 2、6 层，其余层保留经典通用天赋。</span></div>
    {''.join(contract_html)}
  </div>
  <div class="scheme-panel" data-scheme="classic">
    {classic_panel}
  </div>
</section>

<section class="section-block split-section">
  <div>
    <p class="eyebrow">点数规则</p>
    <h2>等级上限越高，前六点越平滑</h2>
  </div>
  <div class="prose-card">
    <p>每名英雄最多获得 6 个通用天赋点，每层消耗 1 点。地图或战役的英雄等级上限为 10 级时，默认依次在 1、3、5、7、9、10 级获得点数。其他上限会按当前源文件实际等级上限重新分配门槛。</p>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">选择后的表现</p>
    <h2>天赋只在天赋菜单展示</h2>
  </div>
  <div class="card-grid card-grid-three">
    <article class="info-card"><h3>命令卡不泄漏</h3><p>已选择的天赋节点作为隐藏效果运行，不会变成英雄命令卡上的额外按钮。</p></article>
    <article class="info-card"><h3>状态跟随英雄</h3><p>换皮、死亡复活、读档与界面刷新都会重新同步当前天赋状态。</p></article>
    <article class="info-card"><h3>重修只重置天赋</h3><p>天赋重修之书重置当前英雄的通用天赋并恢复对应点数，不重置普通技能。</p></article>
  </div>
</section>

<section class="section-block next-links">
  <a class="link-card" href="equipment.html"><h3>继续查看神器与装备</h3><p>了解完整神器、四翼、独立技能和物品浏览器。</p></a>
  <a class="link-card" href="workshops.html"><h3>查看工程终端与宝库</h3><p>了解 T502 / T503 对应的工程路线与秘石合成。</p></a>
</section>
"""


def render_equipment_body() -> str:
    items = "".join(
        (
            _item_card(
                "I100",
                "堕落天使之翼",
                "wings",
                "四翼之一，作为可检索、可添加的核心物品随装备系统注入。",
                "四翼",
            ),
            _item_card(
                "I101",
                "炽天使之翼",
                "wings",
                "四翼之一，参与特定构建档案中的主动与被动效果。",
                "四翼",
            ),
            _item_card(
                "I102",
                "恶魔之翼",
                "wings",
                "四翼之一，拥有独立的物品说明、模型与能力配置。",
                "四翼",
            ),
            _item_card(
                "I104",
                "星魂之力",
                "wings",
                "四翼之一，与另外三件翅膀共同组成完整四翼集合。",
                "四翼",
            ),
            _item_card(
                "I103",
                "魔神之握（阿克蒙德之手）",
                "artifacts",
                "以智力成长为核心的完整神器，提供命令卡技能“死亡之指”，默认快捷键 F。",
                "完整神器",
            ),
            _item_card(
                "I105",
                "霜之哀伤",
                "artifacts",
                "以力量成长、冰冻与霜冻新星为核心的完整神器，提供命令卡技能，默认快捷键 D。",
                "完整神器",
            ),
            _item_card(
                "I106",
                "埃辛诺斯战刃",
                "artifacts",
                "以敏捷成长、顺劈与冲锋为核心的完整神器，提供命令卡技能，默认快捷键 C。",
                "完整神器",
            ),
            _item_card(
                "I1FA",
                "宝库部署核心",
                "standalone",
                "独立物品，不依赖新背包或天赋树；可直接通过 search 与 additem I1FA 获取。",
                "独立物品",
            ),
            _item_card(
                "I10B",
                "Alpha 工程终端",
                "standalone",
                "独立工程终端，可直接 additem I10B；天赋路线仍可作为额外发放来源。",
                "独立物品",
            ),
            _item_card(
                "I10D",
                "卓越工程终端",
                "standalone",
                "独立工程终端，可直接 additem I10D；不要求先持有 Alpha 终端或选择天赋。",
                "独立物品",
            ),
        )
    )
    return f"""
<section class="page-intro">
  <p class="eyebrow">EQUIPMENT CODEX</p>
  <h1>四翼、三件完整神器与三件独立物品</h1>
  <p class="lead">核心装备既可以由物品浏览器查找，也能作为宝库、合成与掉落系统的产物。主动技能放在哪里由“装备技能归属”决定。</p>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">核心规则</p>
    <h2>先看归属，再看效果</h2>
  </div>
  <div class="compare-grid">
    <article class="compare-card">
      <span class="tag tag-green">item · 默认</span><h3>装备栏技能</h3>
      <p>完整神器位于装备栏，主动能力由装备面板持有。适合新背包与装备栏完整路线。</p>
    </article>
    <article class="compare-card">
      <span class="tag tag-blue">command</span><h3>英雄命令卡技能</h3>
      <p>普通背包存放神器，主动能力进入英雄命令卡。卸下物品时移除技能，再装备时恢复剩余冷却。</p>
    </article>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">装备图鉴</p>
    <h2>搜索名称或对象 ID</h2>
  </div>
  <div class="filter-bar">
    <div class="filter-group" role="group" aria-label="装备类别">
      <button class="chip is-active" type="button" data-item-filter="all" aria-pressed="true">全部 10</button>
      <button class="chip" type="button" data-item-filter="wings" aria-pressed="false">四翼 4</button>
      <button class="chip" type="button" data-item-filter="artifacts" aria-pressed="false">完整神器 3</button>
      <button class="chip" type="button" data-item-filter="standalone" aria-pressed="false">独立物品 3</button>
    </div>
    <label class="search-box">
      <span>搜索</span>
      <input id="equipment-search" type="search" placeholder="名称 / ID / 效果…">
    </label>
    <span class="result-count" id="equipment-count">10 / 10</span>
  </div>
  <div class="item-grid" id="equipment-grid">{items}</div>
  <p class="empty-state" id="equipment-empty" hidden>没有匹配的装备。</p>
</section>

{_callout("info", "完整神器可同时携带", "I103、I105、I106 不再互相排斥，同一英雄可以同时持有三件完整神器，并使用各自的主动技能。宝库部署核心与两种工程终端也已作为独立物品进入目录，不依赖新背包或天赋树。")}

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">物品浏览器</p>
    <h2>在游戏内按名称查找</h2>
  </div>
  <div class="code-block">
    <button class="copy-button" type="button">复制</button>
    <pre><code>search 霜之哀伤
additem 霜之哀伤</code></pre>
  </div>
  <p class="caption">浏览器从实际注入后的对象表建立条目；如果目标地图存在对象 ID 冲突，工具会重分配 ID，并让命令继续引用最终成品中的条目。</p>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">装备来源</p>
    <h2>浏览器之外还能从哪里获得</h2>
  </div>
  <div class="card-grid card-grid-three">
    <article class="info-card"><h3>天赋与契约</h3><p>经典树第 6 层可直接发放完整神器；神器契约通过封印神器与解封符完成路线。</p></article>
    <article class="info-card"><h3>宝库与合成</h3><p>六座宝库提供基础物品、进阶配方与神器合成公式；部署核心和六座宝库随装备独立注入，可直接 additem 获取。</p></article>
    <article class="info-card"><h3>野怪与敌方英雄</h3><p>开启掉落模块后，按单图或战役范围生成装备掉落；可控制是否导入 DE 地面模型。</p></article>
  </div>
</section>
"""


def render_workshops_body() -> str:
    return """
<section class="page-intro">
  <p class="eyebrow">TREASURY & ENGINEERING</p>
  <h1>从基础商品到四翼的六座宝库</h1>
  <p class="lead">宝库、秘石合成和工程终端构成游戏内长期成长链路。部署核心只负责把建造入口交给规划师，实际建造仍使用原版放置交互。</p>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">六座宝库</p>
    <h2>四座物品宝库，两座配方宝库</h2>
  </div>
  <div class="shop-grid">
    <article class="shop-card"><span>01</span><h3>初级宝库</h3><p>提供开局即可使用的基础属性与功能物品。</p></article>
    <article class="shop-card"><span>02</span><h3>中级宝库</h3><p>汇集鞋子、护符、戒指与多色元素宝珠。</p></article>
    <article class="shop-card"><span>03</span><h3>高级宝库</h3><p>提供更成熟的中后期物品与队伍增益。</p></article>
    <article class="shop-card"><span>04</span><h3>终极宝库</h3><p>提供高阶装备、属性书、重修之书与天赋重修之书。</p></article>
    <article class="shop-card shop-card-accent"><span>05</span><h3>进阶配方宝库</h3><p>展示同类升阶与混合终阶公式，并提供秘石。</p></article>
    <article class="shop-card shop-card-accent"><span>06</span><h3>神器合成宝库</h3><p>展示最终材料与四翼公式，并提供秘石。</p></article>
  </div>
</section>

<section class="section-block split-section">
  <div>
    <p class="eyebrow">部署入口</p>
    <h2>宝库部署核心与规划师</h2>
  </div>
  <div class="prose-card">
    <p><code>宝库部署核心</code>可移动、可丢弃，使用后选择永久规划师；没有现成规划师时会在英雄身边创建。规划师使用原版建造列表和放置预览，直接提供六座宝库，不改变原版建筑的落点与建造交互。核心及其运行脚本随装备系统独立注入，不要求开启新背包或天赋树，可直接使用 <code>additem I1FA</code> 或 <code>additem 宝库部署核心</code>。</p>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">秘石合成</p>
    <h2>一次只处理一个标准六格配方</h2>
  </div>
  <div class="rule-grid">
    <article class="rule-card"><span>六格</span><p>点击秘石时只扫描英雄的标准六格物品栏；扩展背包与装备栏不参与材料匹配。</p></article>
    <article class="rule-card"><span>五件</span><p>每个配方最多使用 5 件材料；秘石本身不能继续作为材料。</p></article>
    <article class="rule-card"><span>一次</span><p>一次使用只执行一个配方；材料不足或没有匹配时不消耗秘石。</p></article>
    <article class="rule-card"><span>四翼</span><p>四翼公式同时写入任务日志；同一英雄已经拥有对应翅膀时，会跳过该公式。</p></article>
  </div>
  <div class="recipe-examples">
    <div><span>升阶</span><strong>优越之戒 ×2 → 贵族头环</strong></div>
    <div><span>武器</span><strong>攻击之爪+4 ×2 → 攻击之爪+8</strong></div>
    <div><span>终阶</span><strong>巨人力量腰带 + 奎尔萨拉斯之靴 → 勇气头盔</strong></div>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">工程终端</p>
    <h2>一条天赋路线，带来长期工程能力</h2>
  </div>
  <div class="card-grid card-grid-three">
    <article class="info-card"><h3>Alpha 工程终端</h3><p>可直接 additem I10B，不要求新背包或天赋；神器契约 T502 仍可额外发放。</p></article>
    <article class="info-card"><h3>卓越工程终端</h3><p>可直接 additem I10D，不要求先持有 Alpha 或选择 T503；持有物品即可开放卓越工程能力。</p></article>
    <article class="info-card"><h3>战略设施</h3><p>工程机器人可建造自定义金矿与威能之泉，完工后沿用对应原版设施能力。</p></article>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">工程资源</p>
    <h2>按地图经济选择资源模式</h2>
  </div>
  <div class="table-wrap">
    <table>
      <thead><tr><th>模式</th><th>规则</th><th>适用情况</th></tr></thead>
      <tbody>
        <tr><td>自动检测</td><td>读取源地图可用资源。</td><td>默认推荐。</td></tr>
        <tr><td>金币 + 木材</td><td>工程塔与科技同时消耗两种资源。</td><td>源地图保留完整双资源经济。</td></tr>
        <tr><td>仅金币</td><td>木材需求按 1:2 折算为金币。</td><td>没有木材或希望统一为单资源。</td></tr>
      </tbody>
    </table>
  </div>
</section>

__CALLOUT__
""".replace(
        "__CALLOUT__",
        _callout(
            "info",
            "运行期排障日志默认关闭",
            "战役掉落与工程终端的运行期日志会增加磁盘写入。仅在排查具体问题时打开，完成后再关闭。",
        ),
    )


def render_reference_body() -> str:
    return """
<section class="page-intro">
  <p class="eyebrow">REFERENCE</p>
  <h1>参数、兼容边界与排错入口</h1>
  <p class="lead">这里汇总首版百科最常用的参考信息。工具的预检查结果仍然是可构建范围的最终提示。</p>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">兼容边界</p>
    <h2>先确认目标客户端</h2>
  </div>
  <div class="table-wrap">
    <table>
      <thead><tr><th>路线</th><th>面向对象</th><th>能力范围</th></tr></thead>
      <tbody>
        <tr><td>Reforged 3.0</td><td>JASS/Lua 单图与战役，包含批量源文件夹</td><td>完整功能路线；具体选项仍由预检查逐项决定。</td></tr>
        <tr><td>Classic 1.27</td><td>经典版地图</td><td>物品浏览器路线；不支持的功能不会开放。</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">常用 CLI 参数</p>
    <h2>GUI 选项的命令行对应</h2>
  </div>
  <div class="table-wrap">
    <table class="wide-table">
      <thead><tr><th>参数</th><th>用途</th><th>说明</th></tr></thead>
      <tbody>
        <tr><td><code>--target-client</code></td><td>选择 reforged / classic</td><td>默认 reforged。</td></tr>
        <tr><td><code>--source</code> / <code>--output</code></td><td>源文件与成品路径</td><td>单图支持文件，批量构建支持源文件夹。</td></tr>
        <tr><td><code>--preflight</code></td><td>只输出预检查结果</td><td>不生成成品。</td></tr>
        <tr><td><code>--new-backpack</code></td><td>开启新背包</td><td>配合 <code>--new-backpack-panels</code> 使用。</td></tr>
        <tr><td><code>--universal-talents</code></td><td>开启通用天赋</td><td>配合 <code>--talent-tree classic|sealed-artifact-contract</code>。</td></tr>
        <tr><td><code>--equipment-mode</code></td><td>选择 item / command</td><td>决定主动技能归属。</td></tr>
        <tr><td><code>--resource-mode</code></td><td>选择工程资源经济</td><td>auto / gold_lumber / gold_only。</td></tr>
        <tr><td><code>--wild-equipment-drops</code></td><td>单图野怪掉落</td><td>仅对支持的源文件开放。</td></tr>
        <tr><td><code>--campaign-equipment-drops</code></td><td>战役装备掉落</td><td>按章节规则处理。</td></tr>
        <tr><td><code>--include-alas-guide</code></td><td>添加 ALAS 修改指南任务</td><td>默认关闭，以保留源文件原有任务日志。</td></tr>
        <tr><td><code>--no-compact</code> / <code>--deep-compact</code></td><td>控制压缩</td><td>默认保留基础压缩；深度压缩按需开启。</td></tr>
        <tr><td><code>--doctor</code> / <code>--no-doctor</code></td><td>控制 Map Doctor</td><td>默认关闭。</td></tr>
        <tr><td><code>--no-repair-saves</code></td><td>关闭自动存档修复</td><td>默认开启修复。</td></tr>
      </tbody>
    </table>
  </div>
</section>

<section class="section-block">
  <div class="section-heading">
    <p class="eyebrow">快速排错</p>
    <h2>按现象定位</h2>
  </div>
  <div class="trouble-list">
    <details open><summary>功能选项是灰色的</summary><p>先等待预检查完成。源文件类型、脚本语言、客户端路线或旧版数据格式不满足条件时，工具会主动禁用模块。</p></details>
    <details><summary>找不到“百科”首页</summary><p>确认完整解压了便携版，并存在 <code>docs\\百科\\index.html</code>。按钮不会联网下载页面；文件缺失时会显示工具期望检查的路径。</p></details>
    <details><summary>天赋已启用，但树没有出现</summary><p>检查新背包、天赋栏和通用天赋是否同时启用。神器契约和经典树都只是通用天赋的下层方案。</p></details>
    <details><summary>神器主动技能位置不对</summary><p>核对“装备技能归属”：item 使用装备栏技能，command 使用普通背包并将主动技能放入英雄命令卡。</p></details>
    <details><summary>地图标题被改写或本地化丢失</summary><p>当前版本优先解析简体中文本地化标题并保留中文名，再添加 ALAS 前缀。若仍有问题，记录源标题、源语言文件和构建日志。</p></details>
    <details><summary>关闭掉落模型后装备不可见</summary><p>关闭 DE 地面模型可减小体积，但缺少 HD 对应模型的物品可能没有可见地面外观。需要检查掉落模型时保持该选项开启。</p></details>
  </div>
</section>

<section class="section-block split-section">
  <div>
    <p class="eyebrow">验证边界</p>
    <h2>静态通过之后还需要什么</h2>
  </div>
  <div class="check-grid">
    <div><strong>工具可以自动完成</strong><p>对象字段、脚本编译、资源依赖、归档结构和部署文件哈希。</p></div>
    <div><strong>需要使用者进入游戏确认</strong><p>聊天命令是否响应、天赋面板是否打开、技能效果、掉落模型、拾取事件与界面交互。</p></div>
  </div>
</section>

__CALLOUT__
""".replace(
        "__CALLOUT__",
        _callout(
            "info",
            "离线百科与版本同步",
            "百科由工具源码中的版本信息生成。工具升级后应重新生成页面并随便携版复制，首页页脚会显示当前适用版本与生成日期。",
        ),
    )


PAGES = (
    Page(
        "index",
        "百科首页",
        "ALAS 改图工具百科",
        "ALAS 离线改图工具的离线使用说明、功能依赖和内容图鉴。",
        render_index_body,
    ),
    Page(
        "quick-start",
        "快速上手",
        "快速上手",
        "从选择源地图到检查成品的完整构建流程。",
        render_quick_start_body,
    ),
    Page(
        "modules",
        "功能与依赖",
        "功能与依赖",
        "ALAS 离线改图工具各功能模块及依赖关系。",
        render_modules_body,
    ),
    Page(
        "talents",
        "天赋图鉴",
        "天赋图鉴",
        "经典天赋树与神器契约树六层节点图鉴。",
        render_talents_body,
    ),
    Page(
        "equipment",
        "神器与装备",
        "神器与装备",
        "四翼、完整神器、独立技能、物品浏览器与装备协作。",
        render_equipment_body,
    ),
    Page(
        "workshops",
        "宝库与工程",
        "宝库与工程",
        "六座宝库、秘石合成、部署核心和工程终端。",
        render_workshops_body,
    ),
    Page(
        "reference",
        "参考与排错",
        "参考与排错",
        "CLI 参数、兼容边界、排错与验证范围。",
        render_reference_body,
    ),
)


CREST_SVG = """
<svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true">
  <path d="M32 13c6-5 14-6 22-3v33c-8-3-16-2-22 3-6-5-14-6-22-3V10c8-3 16-2 22 3Z"/>
  <path d="M32 13v33M7 8 1 13v31l6-4M57 8l6 5v31l-6-4"/>
  <path d="M18 24c4-1 8 0 11 2M18 31c4-1 8 0 11 2M35 26c3-2 7-3 11-2M35 33c3-2 7-3 11-2"/>
</svg>
""".strip()


def _render_nav(active_slug: str) -> str:
    links = []
    for item in NAV_ITEMS:
        current = ""
        if item.slug == active_slug:
            current = ' class="is-current" aria-current="page"'
        links.append(
            f'<a href="{_file_name(item.slug)}"{current}>'
            f"{item.label}</a>"
        )
    return "\n".join(links)


def render_page(
    page: Page,
    *,
    app_version: str = APP_VERSION,
    build_date: str = BUILD_DATE,
) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="description" content="{page.description}">
  <title>{page.title} · ALAS 改图工具百科</title>
  <link rel="icon" href="assets/crest.svg" type="image/svg+xml">
  <link rel="stylesheet" href="assets/site.css">
  <script>document.documentElement.classList.add("js");</script>
</head>
<body>
  <a class="skip-link" href="#main">跳到正文</a>
  <header class="masthead">
    <a class="brand" href="index.html" aria-label="返回百科首页">
      {CREST_SVG}
      <span><strong>ALAS 改图工具百科</strong><small>离线使用说明与内容图鉴</small></span>
    </a>
    <div class="version-badge"><span>适用版本</span><strong>{app_version}</strong><small>{build_date}</small></div>
  </header>
  <div class="site-layout">
    <aside class="rail">
      <nav class="side-nav" aria-label="百科页面">
        <p class="nav-title">百科目录</p>
        {_render_nav(page.slug)}
      </nav>
      <div class="rail-note">
        <strong>本地百科</strong>
        <p>不请求网络资源。可通过工具主界面的“百科”按钮重新打开。</p>
      </div>
    </aside>
    <main class="page-sheet" id="main">
      {page.render_body()}
    </main>
  </div>
  <footer class="site-footer">
    <span>ALAS 离线改图工具 · 百科 {app_version}</span>
    <span>生成日期 {build_date} · 静态离线页面</span>
  </footer>
  <script src="assets/site.js"></script>
</body>
</html>
"""


def build_site(
    *,
    app_version: str = APP_VERSION,
    build_date: str = BUILD_DATE,
) -> dict[str, str]:
    return {
        _file_name(page.slug): render_page(
            page,
            app_version=app_version,
            build_date=build_date,
        )
        for page in PAGES
    }


def write_site(
    output: Path = DEFAULT_OUTPUT,
    *,
    app_version: str = APP_VERSION,
    build_date: str = BUILD_DATE,
) -> list[Path]:
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    written = []
    for relative, content in build_site(
        app_version=app_version,
        build_date=build_date,
    ).items():
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
        written.append(target)
    return written


def check_site(
    output: Path = DEFAULT_OUTPUT,
    *,
    app_version: str = APP_VERSION,
    build_date: str = BUILD_DATE,
) -> list[str]:
    output = Path(output).resolve()
    errors = []
    for relative, expected in build_site(
        app_version=app_version,
        build_date=build_date,
    ).items():
        target = output / relative
        if not target.is_file():
            errors.append("缺少页面: " + str(target))
            continue
        actual = target.read_text(encoding="utf-8")
        if actual != expected:
            errors.append("页面未重新生成: " + relative)
    for asset in ("site.css", "site.js", "crest.svg"):
        if not (output / "assets" / asset).is_file():
            errors.append("缺少资源: assets/" + asset)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="生成 ALAS 离线改图工具百科"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="页面输出目录",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查已生成页面是否最新",
    )
    args = parser.parse_args(argv)
    if args.check:
        errors = check_site(args.output)
        if errors:
            for error in errors:
                print("错误:", error)
            return 1
        print("百科页面已是最新:", args.output)
        return 0
    written = write_site(args.output)
    for target in written:
        print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
