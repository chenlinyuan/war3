#!/usr/bin/env python3
"""Build the six-tier LostTemple talent tree with complete ALAS equipment."""

from __future__ import annotations

import argparse
import importlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DOCTOR))

import objparse as O  # noqa: E402
import synthesis as SYNTHESIS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402

OPENER_ID = "ATal"
MARKER_ID = "T405"
ARTIFACT_MARKER_ID = "T480"
HERO_POOL_SIZE = 64
TALENT_ID_BASE = "Q000"
AGILITY_TALENT_PREFIX = "QX"
BACKPACK_ID_BASE = "Z000"
BACKPACK_ID_END = "Z063"
AGILITY_BACKPACK_ID_BASE = "Y000"
AGILITY_BACKPACK_ID_END = "Y063"
EQUIPMENT_IDS = (
    "I100", "I101", "I102", "I103", "I104", "I105", "I106",
)
TIER_COUNT = 6
CHOICES_PER_TIER = 3
# Ability IDs stay stable; this table controls which row exposes each node.
AGILITY_TIER_NODE_CODES = (
    (600, 601, 602),
    (603, 604, 605),
    (606, 609, 610),
    (607, 608, 611),
    (612, 613, 614),
    (615, 616, 617),
)
# Displayed tier -> semantic node group. Combat stays T106-T108 and
# mobility stays T103-T105; only their unlock positions are exchanged.
TIER_SLOT_ORDER = (0, 2, 1, 3, 4, 5)
DEMON_HUNTER_TIER_COUNT = 4
DEMON_HUNTER_NODE_BASE = "DH00"
DEMON_HUNTER_TALENT_PREFIX = "QD"
DEMON_HUNTER_SPEED_ID = "DHS0"
AGILITY_NODE_START = 600
AGILITY_TREE_MARKER_ID = "T618"
AGILITY_FINISH_SPEED_ID = "T619"
AGILITY_FINISH_MAGIC_IMMUNITY_ID = "T625"
AGILITY_FINISH_SPEED_DURATION = 3.0
AGILITY_FINISH_BUFF_ID = "B660"
AGILITY_FORM_ABILITY_ID = "T639"
AGILITY_FORM_BUFF_ID = "B661"
AGILITY_FORM_DURATION = 10.0
CHOICE_START = 100
CHILD_START = 200
BREAKTHROUGH_SPEED_ID = "T118"
BREAKTHROUGH_STUN_ID = "T119"
BREAKTHROUGH_STATUS_ID = "T11A"
SUMMON_SEAL_NODE_ID = "T104"
SUMMON_SEAL_DAMAGE_ID = "T216"
SUMMON_SEAL_LIFE_ID = "T217"
BREAKTHROUGH_BUFF_ID_BASE = "B64D"
BREAKTHROUGH_BUFF_IDS = (BREAKTHROUGH_BUFF_ID_BASE,)
ARTIFACT_CONTRACT_TIER2_NODE_START = 500
ARTIFACT_CONTRACT_TIER6_NODE_START = 503
ARTIFACT_CONTRACT_NODE_IDS = (
    "T500", "T501", "T502", "T503", "T504", "T505",
)
INCITING_TOTEM_ITEM_ID = "I10B"
INCITING_AURA_ID = "A1B0"
INCITING_AURA_BUFF_ID = "B64E"
INCITING_SUMMON_ABILITY_ID = "A1B3"
INCITING_SUMMON_BUFF_ID = "B64F"
EXCELLENT_INCITING_TOTEM_ITEM_ID = "I10D"
EXCELLENT_INCITING_AURA_ID = "A1B9"
EXCELLENT_INCITING_AURA_BUFF_ID = "B650"
EXCELLENT_INCITING_SUMMON_ABILITY_ID = "A1BA"
ENGINEERING_AUTH_TECH_ID = "R0EV"
INCITING_TOTEM_MARKER_ID = "T482"
CONTRACT_PRIMARY_STR_ID = "T250"
CONTRACT_PRIMARY_AGI_ID = "T251"
CONTRACT_PRIMARY_INT_ID = "T252"
CONTRACT_BALANCE_ID = "T253"
CONTRACT_DOUBLE_STR_ID = "T254"
CONTRACT_DOUBLE_AGI_ID = "T255"
CONTRACT_DOUBLE_INT_ID = "T256"
CONTRACT_BALANCE_DOUBLE_ID = "T259"
CONTRACT_SEALED_ALL_STATS_ID = "T25A"
CONTRACT_SEALED_LIFE_ID = "T257"
CONTRACT_SEALED_MANA_ID = "T258"
CONTRACT_SEALED_PENALTY_BOOK_ID = "A18F"
CONTRACT_CHILD_IDS = (
    CONTRACT_PRIMARY_STR_ID,
    CONTRACT_PRIMARY_AGI_ID,
    CONTRACT_PRIMARY_INT_ID,
    CONTRACT_BALANCE_ID,
    CONTRACT_DOUBLE_STR_ID,
    CONTRACT_DOUBLE_AGI_ID,
    CONTRACT_DOUBLE_INT_ID,
    CONTRACT_BALANCE_DOUBLE_ID,
    CONTRACT_SEALED_ALL_STATS_ID,
    CONTRACT_SEALED_LIFE_ID,
    CONTRACT_SEALED_MANA_ID,
)
SEALED_ARTIFACT_HAND_ID = "I107"
SEALED_ARTIFACT_WARGLAIVE_ID = "I108"
SEALED_ARTIFACT_FROSTMOURNE_ID = "I109"
ARTIFACT_UNSEAL_ITEM_ID = "I10A"
ARTIFACT_UNSEAL_MARKER_ID = "T481"
SEALED_ARTIFACT_IDS = (
    SEALED_ARTIFACT_HAND_ID,
    SEALED_ARTIFACT_WARGLAIVE_ID,
    SEALED_ARTIFACT_FROSTMOURNE_ID,
)
ARTIFACT_IDS = (
    "I103", "I105", "I106",
    SEALED_ARTIFACT_HAND_ID,
    SEALED_ARTIFACT_WARGLAIVE_ID,
    SEALED_ARTIFACT_FROSTMOURNE_ID,
)
SEALED_HAND_BASH_ID = "A180"
SEALED_HAND_INT_ID = "A182"
SEALED_GLAIVE_AGILITY_ID = "A183"
SEALED_GLAIVE_SPEED_ID = "A184"
SEALED_GLAIVE_JUDGMENT_ID = "A185"
SEALED_GLAIVE_WAVE_ID = "A186"
SEALED_FROST_ATTACK_ID = "A187"
SEALED_FROST_SPEED_ID = "A188"
SEALED_FROST_REGEN_ID = "A189"
SEALED_FROST_NOVA_ID = "A18A"
ARTIFACT_UNSEAL_ABILITY_ID = "A18B"
SEALED_FINGER_ABILITY_ID = "A18C"
SEALED_GLAIVE_CHARGE_ID = "A190"
SEALED_FROST_ACTIVE_NOVA_ID = "A191"
SEALED_GLAIVE_STUN_ID = "A192"
SEALED_FROST_TRIGGER_ID = "A194"
CRITICAL_STRIKE_CHILD_ID = "T212"
MAGIC_RESIST_CHILD_ID = "T213"
RESOLVE_CHILD_ID = "T214"
SPELL_CRIT_CHILD_ID = "T215"
FULL_PORT = HERE / "port_alas_jass_map.py"
TALENT_SCRIPT = ROOT / "scripts" / "talent-test"
WING_CONFIG = "wings_config_forsaken_301"
OBJECT_TEMPLATE = (
    ROOT / "maps" / "LostTemple"
    / "alasLostTempleLV_Clean_UniversalBackpack_Fix_v16.w3x"
)

DEFAULT_SOURCE = Path(
    r"C:\Users\Administrator\Desktop"
    r"\LostTempleLV_Clean_UniversalBackpack.w3x"
)
DEFAULT_OUTPUT = (
    ROOT / "maps" / "alas LostTempleLV_TalentTree.w3x"
)
DEFAULT_WORK = (
    ROOT / "maps" / "port" / "lost_temple_talent_tree"
)

ICON_STR = r"ReplaceableTextures\CommandButtons\BTNBelt.blp"
ICON_AGI = (
    r"ReplaceableTextures\CommandButtons\BTNSlippersOfAgility.blp"
)
ICON_INT = r"ReplaceableTextures\CommandButtons\BTNBrilliance.dds"
ICON_LIFE = r"ReplaceableTextures\CommandButtons\BTNRejuvenation.dds"
ICON_MANA = r"ReplaceableTextures\CommandButtons\BTNWellSpring.dds"
ICON_BALANCE = r"ReplaceableTextures\CommandButtons\BTNSpiritLink.dds"
ICON_ARTIFACT_GENERIC = (
    r"ReplaceableTextures\CommandButtons\BTNOrbOfCorruption.blp"
)
ICON_PRIMARY_ATTRIBUTE = (
    r"ReplaceableTextures\CommandButtons\BTNManual3.blp"
)
ICON_BALANCED_ATTRIBUTE = (
    r"ReplaceableTextures\CommandButtons\BTNManual2.blp"
)
ICON_MOVEMENT = r"ReplaceableTextures\CommandButtons\BTNBlink.dds"
ICON_TALENT = r"ReplaceableTextures\CommandButtons\BTNTomeRed.blp"
ICON_TALENT_RETRAIN = (
    r"ReplaceableTextures\CommandButtons\BTNTomeOfRetraining.blp"
)
ICON_RUNE = r"ReplaceableTextures\CommandButtons\BTNRune.blp"
ICON_SECRET_STONE = (
    r"ReplaceableTextures\CommandButtons\BTNPhilosophersStone.blp"
)
ICON_WORKSHOP_CORE = (
    r"ReplaceableTextures\CommandButtons\BTNPeasant.blp"
)
ICON_WORKSHOP_PLANNER = (
    r"ReplaceableTextures\CommandButtons\BTNPeasant.blp"
)
ICON_CLEAVE = (
    r"ReplaceableTextures\CommandButtons\BTNCleavingAttack.blp"
)
ICON_CHAIN = (
    r"ReplaceableTextures\CommandButtons\BTNChainLightning.blp"
)
ICON_BREAKTHROUGH = (
    r"ReplaceableTextures\CommandButtons\BTNWarStomp.blp"
)
ICON_INCINERATE = (
    r"ReplaceableTextures\CommandButtons\BTNIncinerate.blp"
)
ICON_INCITING_TOTEM = (
    r"ReplaceableTextures\CommandButtons\BTNClockwerkGoblin.blp"
)
ICON_MANA_BURN = (
    r"ReplaceableTextures\CommandButtons\BTNManaBurn.dds"
)
ICON_IMMOLATION = (
    r"ReplaceableTextures\CommandButtons\BTNImmolationOn.dds"
)
ICON_EVASION = (
    r"ReplaceableTextures\CommandButtons\BTNEvasion.dds"
)
ICON_VAMPIRIC = (
    r"ReplaceableTextures\CommandButtons\BTNVampiricAura.blp"
)
ICON_SPELL_VAMP = (
    r"ReplaceableTextures\CommandButtons\BTNNecromancerAdept.blp"
)
ICON_METAMORPHOSIS = (
    r"ReplaceableTextures\CommandButtons\BTNMetamorphosis.dds"
)
ICON_TRUE_MAN = (
    r"ReplaceableTextures\CommandButtons\BTNAvatarOn.blp"
)
ICON_HAND = (
    r"ReplaceableTextures\CommandButtons"
    r"\BTNArchimondeHand_30HD.blp"
)
ICON_ARMOR = (
    r"ReplaceableTextures\CommandButtons\BTNHumanArmorUpOne.blp"
)
ICON_CRIT = (
    r"ReplaceableTextures\CommandButtons\BTNCriticalStrike.blp"
)
ICON_CRIT_ALTERNATE = (
    r"ReplaceableTextures\CommandButtons\BTNVorpalBlades.blp"
)
ICON_COOLDOWN = (
    r"ReplaceableTextures\CommandButtons\BTNStaffOfTeleportation.blp"
)
ICON_SPELL_CRIT = (
    r"ReplaceableTextures\CommandButtons\BTNInnerFire.blp"
)
ICON_GLAIVE = (
    r"ReplaceableTextures\CommandButtons"
    r"\BTNDemonicWarglaives.blp"
)
ICON_GLAIVE_ALTERNATE = (
    r"ReplaceableTextures\CommandButtons\BTNNagaWeaponUp3.blp"
)
ICON_GLAIVE_CHARGE = (
    r"ReplaceableTextures\CommandButtons\BTNGarrekCharge.blp"
)
ICON_FROST = (
    r"ReplaceableTextures\CommandButtons"
    r"\BTNFrostmourne_30HD.blp"
)
ICON_ICE_CROWN = (
    r"ReplaceableTextures\CommandButtons"
    r"\BTNIceCrownObelisk.blp"
)
ICON_SUMMON_SEAL = (
    r"ReplaceableTextures\CommandButtons"
    r"\BTNGrizzlyBear.blp"
)
ICON_BACKPACK = (
    r"ReplaceableTextures\CommandButtons\BTNbackpack.blp"
)
BACKPACK_NAME = "背包"
BACKPACK_TOOLTIP = "点击打开背包，可存放额外物品。"
BACKPACK_DESCRIPTION = "背包"
SEALED_PENALTY_DESCRIPTION = (
    "|cffff4444封印反噬：最大生命-400，最大魔法-200，全属性-5。|r|n"
)
SEALED_HAND_DESCRIPTION = SEALED_PENALTY_DESCRIPTION + (
    "智力+5。|n"
    "|cff5ddf26重击：攻击时有4%概率造成300点额外伤害并眩晕。|r|n"
    "|cff5ddf26夺魂：死亡之指击杀英雄时永久+1智力；击杀等级≥8，或最大生命≥2000的强敌时，有5%概率永久+1智力。|r"
)
SEALED_GLAIVE_DESCRIPTION = SEALED_PENALTY_DESCRIPTION + (
    "敏捷+10。|n"
    "|cff5ddf26攻击速度+30%。|r|n"
    "|cff5ddf26裂波：普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%；对路径上的敌人造成50点基础伤害，并额外造成敏捷×50%的伤害。|r|n"
    "|cff5ddf26邪魂淬炼：基础攻击有2%概率永久+1敏捷。|r"
)
SEALED_FROST_DESCRIPTION = SEALED_PENALTY_DESCRIPTION + (
    "攻击力+15。|n"
    "攻击速度+25%。|n"
    "魔法回复+50%。|n"
    "|cff5ddf26霜寒余波：普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%；对250范围内敌人造成50+力量×2伤害，并减速4秒。|r|n"
    "|cff5ddf26噬魂：击杀普通敌人有2%概率永久+1力量；击杀英雄时为25%。|r"
)
SEALED_FROST_NATIVE_DESCRIPTION = SEALED_PENALTY_DESCRIPTION + (
    "攻击力+15。|n"
    "攻击速度+25%。|n"
    "魔法回复+50%。|n"
    "|cff5ddf26霜寒余波：普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%；对250范围内敌人造成50点伤害并减速4秒。|r|n"
    "|cff5ddf26噬魂：击杀普通敌人有2%概率永久+1力量；击杀英雄时为25%。|r"
)
SEALED_FROST_NOVA_DESCRIPTION = (
    "普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%；"
    "对250范围内敌人造成50+力量×2伤害，并减速4秒。"
)
SEALED_FROST_NOVA_NATIVE_DESCRIPTION = (
    "普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%；"
    "对250范围内敌人造成50点伤害并减速4秒。"
)


def mod(
    field_id: str,
    value: object,
    kind: int | None = None,
    *,
    level: int = 0,
    column: int = 0,
) -> tuple[str, int, int, int, object]:
    if kind is None:
        if isinstance(value, str):
            kind = O.T_STRING
        elif isinstance(value, float):
            kind = O.T_UNREAL
        else:
            kind = O.T_INT
    return field_id, kind, level, column, value


def node_id(tier: int, choice: int) -> str:
    return "T%03d" % (CHOICE_START + tier * CHOICES_PER_TIER + choice)


def tier_node_id(
    tier: int,
    choice: int,
    artifact_contract: bool = False,
) -> str:
    if artifact_contract and tier == 1:
        return "T%03d" % (ARTIFACT_CONTRACT_TIER2_NODE_START + choice)
    if artifact_contract and tier == 5:
        return "T%03d" % (ARTIFACT_CONTRACT_TIER6_NODE_START + choice)
    return node_id(TIER_SLOT_ORDER[tier], choice)


def demon_hunter_node_id(tier: int, choice: int) -> str:
    return "DH%02X" % (tier * CHOICES_PER_TIER + choice)


def demon_hunter_talent_id(index: int) -> str:
    return "QD%02d" % index


def agility_node_id(tier: int, choice: int) -> str:
    return "T%03d" % (AGILITY_NODE_START + tier * CHOICES_PER_TIER + choice)


def agility_tier_node_id(tier: int, choice: int) -> str:
    return "T%03d" % AGILITY_TIER_NODE_CODES[tier][choice]


def agility_talent_id(index: int) -> str:
    return AGILITY_TALENT_PREFIX + "%02d" % index


def child_id(index: int) -> str:
    return "T%03d" % (CHILD_START + index)


def talent_pool_id(index: int) -> str:
    return "Q%03d" % index


def backpack_pool_id(
    index: int,
    base_id: str = BACKPACK_ID_BASE,
) -> str:
    if (
        len(base_id) != 4
        or base_id[0] != "Z"
        or not base_id[1:].isdigit()
    ):
        raise ValueError("invalid backpack ID base: " + str(base_id))
    return "Z%03d" % (int(base_id[1:]) + index)


def agility_backpack_pool_id(
    index: int,
    base_id: str = AGILITY_BACKPACK_ID_BASE,
) -> str:
    if (
        len(base_id) != 4
        or base_id[0] != "Y"
        or not base_id[1:].isdigit()
    ):
        raise ValueError("invalid agility backpack ID base: " + str(base_id))
    return "Y%03d" % (int(base_id[1:]) + index)


def ability_entry(
    ident: str,
    old: str,
    name: str,
    tip: str,
    *,
    extra: list[tuple[str, int, int, int, object]] | None = None,
    icon: str | None = None,
    item_ability: int = 1,
    hero_ability: int = 0,
) -> dict[str, object]:
    mods = [
        mod("anam", name),
        mod("atp1", name, level=1),
        mod("aub1", tip, level=1),
        mod("alev", 1),
        mod("aite", item_ability),
        mod("aher", hero_ability),
    ]
    if icon:
        mods.extend([mod("aart", icon), mod("arar", icon)])
    if extra:
        mods.extend(extra)
    return {"old": old, "new": ident, "mods": mods}


def attribute_entry(
    ident: str,
    name: str,
    icon: str,
    values: tuple[int, int, int],
    tip: str | None = None,
) -> dict[str, object]:
    return ability_entry(
        ident,
        "AIst",
        name,
        tip or name,
        icon=icon,
        extra=[
            mod("Istr", values[0], level=1, column=3),
            mod("Iagi", values[1], level=1, column=1),
            mod("Iint", values[2], level=1, column=2),
        ],
    )


def scaling_attribute_entry(
    ident: str,
    name: str,
    tip: str,
    field_id: str,
) -> dict[str, object]:
    mods = [
        mod("anam", name),
        mod("alev", CONTRACT_ATTRIBUTE_LEVEL_CAP + 1),
        mod("aite", 1),
        mod("aher", 0),
    ]
    for level in range(1, CONTRACT_ATTRIBUTE_LEVEL_CAP + 2):
        mods.extend([
            mod("atp1", name, level=level, column=1),
            mod("aub1", tip, level=level, column=1),
            mod(field_id, level - 1, level=level, column=1),
        ])
    return {"old": "AIst", "new": ident, "mods": mods}


def marker_talent_entry(
    ident: str,
    name: str,
    icon: str,
    tip: str,
) -> dict[str, object]:
    if ident == "T503":
        tip = (
            "若有本命神器，获得一次性符文石。|n"
            "若有本源专精，主属性额外 +15。|n"
            "可将一件封印神器原位替换为完整神器。|n"
            "持有 Alpha 工程终端时，升级为卓越工程终端。|n"
            "解锁 Sigma、卓越与 Omega 防御科技。"
        )
    return ability_entry(
        ident,
        "AIst",
        name,
        tip,
        icon=icon,
        extra=[
            mod("Istr", 0, O.T_INT, level=1, column=3),
            mod("Iagi", 0, O.T_INT, level=1, column=1),
            mod("Iint", 0, O.T_INT, level=1, column=2),
        ],
    )

def book_entry(
    ident: str,
    name: str,
    tip: str,
    children: list[str],
    icon: str = ICON_TALENT,
) -> dict[str, object]:
    return ability_entry(
        ident,
        "Aspb",
        name,
        tip,
        icon=icon,
        extra=[
            mod("spb1", ",".join(children), level=1, column=1),
            mod("spb3", len(children), level=1, column=3),
            mod("spb4", len(children), level=1, column=4),
            mod("spb5", "spellbook", level=1, column=5),
            mod("abpx", 0),
            mod("abpy", -11),
        ],
    )


def talent_entry(
    ident: str,
    artifact_contract: bool = False,
) -> dict[str, object]:
    mods = [
        mod("anam", "通用天赋"),
        mod("aart", ICON_TALENT),
        mod("arar", ICON_TALENT),
        mod("atp1", "通用天赋", level=1),
        mod("aub1", "六层天赋，每层选择一个。", level=1),
        mod("alev", TIER_COUNT),
        mod("aite", 0),
        mod("aher", 0),
        mod("abpx", 0),
        mod("abpy", -11),
    ]
    for tier in range(TIER_COUNT):
        mods.append(mod(
            "aabi",
            ",".join(
                tier_node_id(tier, choice, artifact_contract)
                for choice in range(3)
            ),
            level=tier + 1,
        ))
    return {"old": OPENER_ID, "new": ident, "mods": mods}


def demon_hunter_talent_entry(
    ident: str,
    artifact_contract: bool = False,
) -> dict[str, object]:
    mods = [
        mod("anam", "恶魔猎手天赋"),
        mod("aart", ICON_METAMORPHOSIS),
        mod("arar", ICON_METAMORPHOSIS),
        mod("atp1", "恶魔猎手天赋", level=1),
        mod("aub1", "前四层为恶魔猎手专属天赋，第五、六层沿用通用天赋。", level=1),
        mod("alev", TIER_COUNT),
        mod("aite", 0),
        mod("aher", 0),
        mod("abpx", 0),
        mod("abpy", -11),
    ]
    for tier in range(DEMON_HUNTER_TIER_COUNT):
        mods.append(mod(
            "aabi",
            ",".join(
                demon_hunter_node_id(tier, choice)
                for choice in range(CHOICES_PER_TIER)
            ),
            level=tier + 1,
        ))
    for tier in range(DEMON_HUNTER_TIER_COUNT, TIER_COUNT):
        mods.append(mod(
            "aabi",
            ",".join(
                tier_node_id(tier, choice, artifact_contract)
                for choice in range(3)
            ),
            level=tier + 1,
        ))
    return {"old": OPENER_ID, "new": ident, "mods": mods}


def demon_hunter_node_entries() -> list[dict[str, object]]:
    specs = (
        ("邪能灼烧", ICON_MANA_BURN, "法力燃烧额外造成等同实际燃烧法力值的伤害。"),
        ("不熄余烬", ICON_IMMOLATION, "献祭启动耗魔和每秒耗魔减半。"),
        ("猎手直觉", ICON_EVASION, "闪避率额外提高 10%。"),
        ("法力涡流", ICON_MANA_BURN, "法力燃烧的实际燃魔量转化为自身法力与生命。"),
        ("烈焰扩张", ICON_IMMOLATION, "献祭伤害范围由 160 提高到 320。"),
        ("刃返", ICON_EVASION, "闪避后 3 秒内下一次普通攻击额外造成 50% 伤害。"),
        ("魔能封锁", ICON_MANA_BURN, "法力燃烧使命中目标移速和攻速降低 30%，持续 2 秒。"),
        ("焦土之躯", ICON_IMMOLATION, "献祭开启期间攻击速度提高 50%。"),
        ("残影", ICON_EVASION, "闪避后移动速度提高 100%，持续 3 秒。"),
        ("恶魔暴君", ICON_METAMORPHOSIS, "变身额外生命由 500 提高到 1000。"),
        ("无尽猎杀", ICON_METAMORPHOSIS, "变身持续时间由 45 秒提高到 60 秒。"),
        ("猎杀降临", ICON_METAMORPHOSIS, "变身冷却降至 120 秒、耗魔降至 100，持续降至 35 秒。"),
    )
    entries: list[dict[str, object]] = []
    for index, (name, icon, tip) in enumerate(specs):
        entries.append(ability_entry(
            "DH%02X" % index,
            "AIst",
            name,
            tip,
            icon=icon,
            extra=[
                mod("Istr", 0, O.T_INT, level=1, column=3),
                mod("Iagi", 0, O.T_INT, level=1, column=1),
                mod("Iint", 0, O.T_INT, level=1, column=2),
            ],
        ))
    return entries


def demon_hunter_speed_entry() -> dict[str, object]:
    return ability_entry(
        DEMON_HUNTER_SPEED_ID,
        "AIsx",
        "焦土之躯·攻速",
        "献祭开启期间攻击速度提高 50%。",
        icon=ICON_IMMOLATION,
        extra=[
            mod("Isx1", 0.50, O.T_UNREAL, level=1, column=1),
            mod("abpx", 0, level=1),
            mod("abpy", -11, level=1),
        ],
    )


def agility_talent_entry(index: int) -> dict[str, object]:
    ident = agility_talent_id(index)
    mods = [
        mod("anam", "敏捷天赋"),
        mod("aart", r"ReplaceableTextures\CommandButtons\BTNThunderClap.blp"),
        mod("arar", r"ReplaceableTextures\CommandButtons\BTNThunderClap.blp"),
        mod("atp1", "雷霆猎手", level=1),
        mod("aub1", "六层敏捷天赋。切换时重置并从当前等级重新发放天赋点。", level=1),
        mod("alev", TIER_COUNT),
        mod("aite", 0),
        mod("aher", 0),
        mod("abpx", 0),
        mod("abpy", -11),
    ]
    for tier in range(TIER_COUNT):
        mods.append(mod(
            "aabi",
            ",".join(
                agility_tier_node_id(tier, choice)
                for choice in range(CHOICES_PER_TIER)
            ),
            level=tier + 1,
        ))
    return {"old": OPENER_ID, "new": ident, "mods": mods}


def agility_stun_entry(
    ident: str,
    duration: float,
    radius: float = 10.0,
) -> dict[str, object]:
    return ability_entry(
        ident,
        "AOws",
        "敏捷天赋·冲锋眩晕",
        "供敏捷天赋冲锋使用的眩晕。",
        icon="",
        item_ability=0,
        hero_ability=0,
        extra=[
            mod("atar", "ground,air,enemy,neutral,vulnerable", O.T_STRING),
            mod("aare", radius, O.T_UNREAL, level=1),
            mod("Wrs1", 0.0, O.T_UNREAL, level=1, column=1),
            mod("adur", duration, O.T_UNREAL, level=1),
            mod("ahdu", duration, O.T_UNREAL, level=1),
            mod("acdn", 0.0, O.T_UNREAL, level=1),
            mod("amcs", 0, O.T_INT, level=1),
            mod("acat", "", O.T_STRING),
            mod("aeat", "", O.T_STRING),
            mod("amat", "", O.T_STRING),
            mod("ahky", "", O.T_STRING),
            mod("arhk", "", O.T_STRING),
        ],
    )


def agility_node_entries() -> list[dict[str, object]]:
    icon_clap = r"ReplaceableTextures\CommandButtons\BTNThunderClap.blp"
    icon_frenzy = r"ReplaceableTextures\CommandButtons\BTNGhoulFrenzy.blp"
    icon_health = r"ReplaceableTextures\CommandButtons\BTNHealthStone.blp"
    icon_stormbolt = r"ReplaceableTextures\CommandButtons\BTNStormBolt.blp"
    icon_boots = r"ReplaceableTextures\CommandButtons\BTNBootsOfSpeed.blp"
    icon_mastery = r"ReplaceableTextures\CommandButtons\BTNManaRecharge.blp"
    icon_area_stun = (
        r"ReplaceableTextures\CommandButtons\BTNGolemThunderClap.blp"
    )
    icon_windwalk = (
        r"ReplaceableTextures\CommandButtons\BTNWindWalkOn.blp"
    )
    icon_spell_power = (
        r"ReplaceableTextures\CommandButtons\BTNOrbOfLightning.blp"
    )
    icon_rule = (
        r"ReplaceableTextures\CommandButtons\BTNCommand.blp"
    )
    icon_unbroken = r"ReplaceableTextures\CommandButtons\BTNUnbroken.blp"
    icon_manaflare = r"ReplaceableTextures\CommandButtons\BTNManaFlare.blp"
    icon_hammer = r"ReplaceableTextures\CommandButtons\BTNStormHammer.blp"
    icon_blades = ICON_CRIT
    icon_vampire = (
        r"ReplaceableTextures\CommandButtons\BTNPotionOfVampirism.blp"
    )
    icon_hunting = (
        r"ReplaceableTextures\CommandButtons\BTNSylvanusWindRunner.blp"
    )
    icon_weapon_upgrade = ICON_GLAIVE
    return [
        marker_talent_entry(
            agility_node_id(0, 0),
            "雷行",
            icon_clap,
            "冲锋冷却时间-4秒。",
        ),
        book_entry(
            agility_node_id(0, 1),
            "疾风骤雨",
            "攻击速度+20%，移动速度+40。",
            ["T621", "T622"],
            icon=icon_frenzy,
        ),
        book_entry(
            agility_node_id(0, 2),
            "韧体",
            "最大生命+200，生命恢复+8/秒。",
            ["T623", "T624"],
            icon=icon_health,
        ),
        marker_talent_entry(
            agility_node_id(1, 0),
            "奔雷",
            icon_stormbolt,
            "冲锋距离基础值+200，敏捷系数+2，距离上限+300。",
        ),
        ability_entry(
            agility_node_id(1, 1),
            "AIst",
            "轻灵之躯",
            "敏捷+12。",
            icon=icon_boots,
            extra=[mod("Iagi", 12, O.T_INT, level=1, column=1)],
        ),
        ability_entry(
            agility_node_id(1, 2),
            "ATcr",
            "迅捷施法",
            "所有主动技能冷却时间-15%。",
            icon=icon_mastery,
            extra=[mod("Icr1", 0.15, O.T_UNREAL, level=1, column=1)],
        ),
        marker_talent_entry(
            agility_node_id(2, 0),
            "雷鸣法相",
            icon_area_stun,
            "冲锋命中半径+60，眩晕时间+1秒。",
        ),
        ability_entry(
            agility_node_id(2, 1),
            "AEev",
            "雷影闪身",
            "闪避率+15%。",
            icon=icon_windwalk,
            extra=[mod("Eev1", 0.15, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            agility_node_id(2, 2),
            "AAPp",
            "奥术奔流",
            "所有主动技能伤害+15%。",
            icon=icon_spell_power,
            extra=[mod("Isa1", 0.15, O.T_UNREAL, level=1, column=1)],
        ),
        marker_talent_entry(
            agility_node_id(3, 0),
            "统治",
            icon_rule,
            (
                "主冲锋停止时，将周围800范围内的敌人牵引至身边，"
                "随后释放一次雷霆一击，"
                "对350范围内的敌人造成本次冲锋伤害60%的伤害。"
            ),
        ),
        marker_talent_entry(
            agility_node_id(3, 1),
            "狩猎",
            icon_hunting,
            "主冲锋结束后，自动追击1次可到达的敌人。",
        ),
        ability_entry(
            agility_node_id(3, 2),
            "ATme",
            "灵能节约",
            "所有主动技能魔法消耗-25%。",
            icon=icon_manaflare,
            extra=[mod("Ime1", 0.25, O.T_UNREAL, level=1, column=1)],
        ),
        marker_talent_entry(
            agility_node_id(4, 0),
            "雷鸣重压",
            icon_hammer,
            "冲锋的敏捷伤害系数+2。",
        ),
        ability_entry(
            agility_node_id(4, 1),
            "AOcr",
            "致命锋芒",
            "普通攻击有20%概率造成2倍伤害。",
            icon=icon_blades,
            extra=[
                mod("Ocr1", 20.0, O.T_UNREAL, level=1, column=1),
                mod("Ocr2", 2.0, O.T_UNREAL, level=1, column=2),
            ],
        ),
        ability_entry(
            agility_node_id(4, 2),
            "AIvx",
            "血契回响",
            "普通攻击吸血+15%。",
            icon=icon_vampire,
            extra=[mod("Ivam", 0.15, O.T_UNREAL, level=1, column=1)],
        ),
        marker_talent_entry(
            agility_node_id(5, 0),
            "雷霆万钧",
            ICON_TRUE_MAN,
            (
                "冲锋结束后3秒内攻击速度+300%并法术免疫。|n"
                "选择统治时，牵引结束后额外释放两次雷霆一击。"
            ),
        ),
        marker_talent_entry(
            agility_node_id(5, 1),
            "锐不可当",
            icon_unbroken,
            (
                "冲锋可撞断沿途树木；直接撞死的敌人有30%概率尸体爆炸，"
                "对周围200范围内的敌人造成本次冲锋伤害50%的伤害。|n"
                "冲锋命中的敌人会沿冲锋方向被撞飞；"
                "撞上树木、建筑或不可通行地形时，"
                "额外受到本次冲锋伤害50%的伤害，树木会被撞断。|n"
                "选择狩猎时，额外增加2次追击。"
            ),
        ),
        marker_talent_entry(
            agility_node_id(5, 2),
            "埃辛诺斯契约",
            icon_weapon_upgrade,
            "获得完整埃辛诺斯战刃。",
        ),
        marker_talent_entry(
            AGILITY_TREE_MARKER_ID,
            "敏捷天赋树标记",
            icon_clap,
            "当前激活敏捷天赋树。",
        ),
        ability_entry(
            AGILITY_FINISH_SPEED_ID,
            "AOae",
            "雷霆万钧·真男人",
            "攻击速度+300%，法术免疫。",
            icon=ICON_TRUE_MAN,
            extra=[
                mod("aare", 1.0, O.T_UNREAL, level=1),
                mod("atar", "self", O.T_STRING, level=1),
                mod("Oae1", 0.0, O.T_UNREAL, level=1, column=1),
                mod("Oae2", 3.0, O.T_UNREAL, level=1, column=2),
                mod("abuf", AGILITY_FINISH_BUFF_ID, O.T_STRING, level=1),
            ],
        ),
        ability_entry(
            AGILITY_FINISH_MAGIC_IMMUNITY_ID,
            "Amim",
            "雷霆万钧·法术免疫",
            "法术免疫。",
            item_ability=0,
        ),
        ability_entry(
            "T621",
            "AIsx",
            "疾风攻击速度",
            "攻击速度+20%。",
            item_ability=0,
            extra=[mod("Isx1", 0.20, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            "T622",
            "AIms",
            "疾风移动速度",
            "移动速度+40。",
            item_ability=0,
            extra=[mod("Imvb", 40, O.T_INT, level=1, column=1)],
        ),
        ability_entry(
            "T623",
            "AIl3",
            "韧体·生命",
            "最大生命+200。",
            item_ability=0,
            extra=[mod("Ilif", 200, O.T_INT, level=1, column=1)],
        ),
        ability_entry(
            "T624",
            "Arel",
            "韧体·恢复",
            "生命恢复+8/秒。",
            item_ability=0,
            extra=[mod("Ihpr", 8, O.T_INT, level=1, column=1)],
        ),
        agility_stun_entry("T627", 1.5),
        agility_stun_entry("T628", 2.5),
        agility_stun_entry("T629", 6.0),
        agility_stun_entry("T630", 1.5, 150.0),
        agility_stun_entry("T631", 2.5, 150.0),
        agility_stun_entry("T632", 5.0, 150.0),
        agility_stun_entry("T633", 6.0, 150.0),
        agility_stun_entry("T634", 1.5),
        agility_stun_entry("T635", 2.5),
        agility_stun_entry("T636", 5.0),
        agility_stun_entry("T637", 6.0),
        ability_entry(
            AGILITY_FORM_ABILITY_ID,
            "Ablo",
            "雷鸣法相",
            "",
            item_ability=0,
            extra=[
                mod("acdn", 0.0, O.T_UNREAL, level=1),
                mod("amcs", 0, O.T_INT, level=1),
                mod("adur", AGILITY_FORM_DURATION, O.T_UNREAL, level=1),
                mod("ahdu", AGILITY_FORM_DURATION, O.T_UNREAL, level=1),
                mod("abuf", AGILITY_FORM_BUFF_ID, O.T_STRING, level=1),
                mod("Blo1", 0.0, O.T_UNREAL, level=1, column=1),
                mod("Blo2", 0.0, O.T_UNREAL, level=1, column=2),
                mod("Blo3", 0.2, O.T_UNREAL, level=1, column=3),
                mod("areq", ""),
                mod("arqa", 0, O.T_INT),
                mod(
                    "atar",
                    "air,ground,friend,organic,mechanical,"
                    "self,neutral,vuln,invu",
                    O.T_STRING,
                    level=1,
                ),
                mod("arac", "other"),
                mod("aart", ""),
                mod("arar", ""),
                mod("acat", ""),
                mod("aeat", ""),
                mod("atat", ""),
                mod("aefs", ""),
                mod("aefl", ""),
            ],
        ),
    ]


def backpack_entry(ident: str, talent: str) -> dict[str, object]:
    ability_list = "AIni,AEqu,ASde," + talent
    return {
        "old": "ebac",
        "new": ident,
        "mods": [
            mod("unam", BACKPACK_NAME),
            mod("utip", "\u80cc\u5305"),
            mod("utub", BACKPACK_TOOLTIP),
            mod("ides", BACKPACK_DESCRIPTION),
            mod("iabi", ability_list),
            mod("icid", "AIni"),
            mod("iico", ICON_BACKPACK),
            mod("icla", "Campaign"),
            mod("ilev", 0),
            mod("igol", 0),
            mod("ihtp", 75),
            mod("iusa", 1),
            mod("idro", 0),
            mod("ipaw", 0),
        ],
    }


def breakthrough_speed_entry() -> dict[str, object]:
    mods = [
        mod("anam", "破势追击·攻速"),
        mod("aart", ICON_BREAKTHROUGH),
        mod("arar", ICON_BREAKTHROUGH),
        mod("aite", 1),
        mod("aher", 0),
        mod("alev", 6),
    ]
    for level in range(1, 7):
        mods.append(mod("atp1", "破势追击·攻速", level=level))
        mods.append(
            mod(
                "aub1",
                "攻击速度 +%d%%。" % ((level - 1) * 7),
                level=level,
            )
        )
        mods.append(
            mod(
                "Isx1",
                (level - 1) * 0.07,
                O.T_UNREAL,
                level=level,
                column=1,
            )
        )
    return {"old": "AIsx", "new": BREAKTHROUGH_SPEED_ID, "mods": mods}


def breakthrough_stun_entry() -> dict[str, object]:
    return ability_entry(
        BREAKTHROUGH_STUN_ID,
        "AOws",
        "破势追击·战争践踏",
        "造成 1 秒眩晕，伤害由破势追击脚本单独结算。",
        icon=ICON_BREAKTHROUGH,
        item_ability=0,
        hero_ability=0,
        extra=[
            mod("atar", "ground,air,enemy,neutral,vulnerable", O.T_STRING, level=1),
            mod("aare", 250.0, O.T_UNREAL, level=1),
            mod("Wrs1", 0.0, O.T_UNREAL, level=1, column=1),
            mod("adur", 1.0, O.T_UNREAL, level=1),
            mod("ahdu", 1.0, O.T_UNREAL, level=1),
            mod("acdn", 0.0, O.T_UNREAL, level=1),
            mod("amcs", 0, O.T_INT, level=1),
            mod("acat", "", O.T_STRING),
        ],
    )


def breakthrough_status_entry(
    breakthrough_buff_id: str = BREAKTHROUGH_BUFF_ID_BASE,
) -> dict[str, object]:
    mods = [
        mod("anam", "破势"),
        mod("aart", ICON_BREAKTHROUGH),
        mod("arar", ICON_BREAKTHROUGH),
        mod("aite", 1),
        mod("aher", 0),
        mod("alev", 5),
        mod("aare", 1.0, O.T_UNREAL, level=1),
        mod("atar", "self", O.T_STRING, level=1),
        mod("Oae1", 0.0, O.T_UNREAL, level=1, column=1),
        mod("Oae2", 0.0, O.T_UNREAL, level=1, column=2),
    ]
    for level in range(1, 6):
        mods.append(mod("atp1", "破势", level=level))
        mods.append(
            mod(
                "aub1",
                "破势 %d/5：攻击速度 +%d%%。"
                % (level, level * 7),
                level=level,
            )
        )
        mods.append(
            mod(
                "abuf",
                breakthrough_buff_id,
                O.T_STRING,
                level=level,
            )
        )
    return {
        "old": "AOae",
        "new": BREAKTHROUGH_STATUS_ID,
        "mods": mods,
    }


def breakthrough_buff_entries(
    breakthrough_buff_id: str = BREAKTHROUGH_BUFF_ID_BASE,
) -> list[dict[str, object]]:
    return [
        {
            "old": "BOae",
            "new": breakthrough_buff_id,
            "mods": [
                mod("fnam", "破势"),
                mod("ftip", "破势"),
                mod(
                    "fube",
                    "连续攻击同一目标时，每层攻击速度 +7%，最多 5 层。"
                    "满 5 层后的下一次攻击触发战争践踏并眩晕 1 秒。",
                ),
                mod("fart", ICON_BREAKTHROUGH),
            ],
        }
    ]


def agility_finish_buff_entries() -> list[dict[str, object]]:
    return [
        {
            "old": "BOae",
            "new": AGILITY_FINISH_BUFF_ID,
            "mods": [
                mod("fnam", "真男人"),
                mod("ftip", "真男人"),
                mod("fube", "攻击速度+300%，法术免疫。"),
                mod(
                    "fart",
                    ICON_TRUE_MAN,
                ),
            ],
        },
        {
            "old": "Bblo",
            "new": AGILITY_FORM_BUFF_ID,
            "mods": [
                mod("fnam", ""),
                mod("ftip", ""),
                mod("fube", ""),
                mod("fart", ""),
                mod("ftac", 0, O.T_INT),
                mod("ftat", ""),
            ],
        },
    ]


def inciting_aura_entries(
    inciting_aura_buff_id: str = INCITING_AURA_BUFF_ID,
    excellent_inciting_aura_buff_id: str = EXCELLENT_INCITING_AURA_BUFF_ID,
) -> list[dict[str, object]]:
    return [
        ability_entry(
            INCITING_AURA_ID,
            "AIae",
            "煽动光环",
            "周围友方建筑攻击速度+50%，作用范围900。",
            icon=ICON_INCITING_TOTEM,
            extra=[
                mod("aare", 900.0, O.T_UNREAL, level=1),
                mod(
                    "atar",
                    "structure,friend,self,vuln,invu",
                    O.T_STRING,
                    level=1,
                ),
                mod(
                    "Oae1",
                    0.0,
                    O.T_UNREAL,
                    level=1,
                    column=1,
                ),
                mod(
                    "Oae2",
                    0.5,
                    O.T_UNREAL,
                    level=1,
                    column=2,
                ),
                mod(
                    "abuf",
                    inciting_aura_buff_id,
                    O.T_STRING,
                    level=1,
                ),
            ],
        ),
        ability_entry(
            EXCELLENT_INCITING_AURA_ID,
            "AIae",
            "卓越煽动光环",
            "周围友方建筑攻击速度+100%，作用范围900。",
            icon=ICON_INCITING_TOTEM,
            extra=[
                mod("aare", 900.0, O.T_UNREAL, level=1),
                mod(
                    "atar",
                    "structure,friend,self,vuln,invu",
                    O.T_STRING,
                    level=1,
                ),
                mod(
                    "Oae1",
                    0.0,
                    O.T_UNREAL,
                    level=1,
                    column=1,
                ),
                mod(
                    "Oae2",
                    1.0,
                    O.T_UNREAL,
                    level=1,
                    column=2,
                ),
                mod(
                    "abuf",
                    excellent_inciting_aura_buff_id,
                    O.T_STRING,
                    level=1,
                ),
            ],
        ),
        ability_entry(
            EXCELLENT_INCITING_SUMMON_ABILITY_ID,
            "AIsh",
            "部署卓越工程机器人",
            "召唤卓越工程机器人，持续180秒。",
            icon=ICON_INCITING_TOTEM,
            extra=[
                mod("Osf1", "hB0F", level=1),
                mod("Osf2", 1, O.T_INT, level=1, column=2),
                mod("abuf", INCITING_SUMMON_BUFF_ID, level=1),
                mod("adur", 180.0, O.T_UNREAL, level=1),
                mod("acdn", 20.0, O.T_UNREAL, level=1),
                mod("amcs", 0, O.T_INT, level=1),
                mod("ahky", "E"),
                mod("abpx", 0, O.T_INT),
                mod("abpy", 0, O.T_INT),
                mod("arac", "other"),
            ],
        ),
        marker_talent_entry(
            INCITING_TOTEM_MARKER_ID,
            "隐藏·Alpha 工程终端发放标记",
            ICON_INCITING_TOTEM,
            "",
        ),
    ]


def inciting_aura_buff_entries(
    inciting_aura_buff_id: str = INCITING_AURA_BUFF_ID,
    excellent_inciting_aura_buff_id: str = EXCELLENT_INCITING_AURA_BUFF_ID,
) -> list[dict[str, object]]:
    return [
        {
            "old": "BOae",
            "new": inciting_aura_buff_id,
            "mods": [
                mod("fnam", "煽动光环"),
                mod("ftip", "煽动光环"),
                mod("fube", "友方建筑攻击速度+50%。"),
                mod("fart", ICON_INCITING_TOTEM),
            ],
        },
        {
            "old": "BOae",
            "new": excellent_inciting_aura_buff_id,
            "mods": [
                mod("fnam", "卓越煽动光环"),
                mod("ftip", "卓越煽动光环"),
                mod("fube", "友方建筑攻击速度+100%。"),
                mod("fart", ICON_INCITING_TOTEM),
            ],
        },
    ]


def inciting_totem_item_entry() -> dict[str, object]:
    tooltip = (
        "|cff6295E3卓越集团 Alpha 工程终端|r|n"
        "|cffaeaeae携带时强化周围友方建筑。|r|n"
        "|cfff23333部署工程机器人：召唤工程机器人，持续120秒。机器人可以建造 Alpha 工程枢纽与工程防御塔，并自动施放“奋斗”。|r|n"
        "|cff66ccff煽动光环：周围900范围内友方建筑攻击速度+50%。|r|n"
        "|cff66ccff科技权限：解锁 Delta 与 Alpha 防御科技。|r|n"
        "|cff66ccff机器人规格：每名玩家最多1台；每次携带20黄金或木材，采金耗时0.75秒，伐木伤害2，移动速度270。|r"
    )
    return {
        "old": "eagt",
        "new": INCITING_TOTEM_ITEM_ID,
        "mods": [
            mod("unam", "|cff6295E3Alpha 工程终端|r"),
            mod("utip", "Alpha 工程终端"),
            mod("utub", tooltip),
            mod("ides", tooltip),
            mod(
                "iabi",
                INCITING_SUMMON_ABILITY_ID + "," + INCITING_AURA_ID,
            ),
            mod("icid", INCITING_SUMMON_ABILITY_ID),
            mod("iico", ICON_INCITING_TOTEM),
        ],
    }


def excellent_inciting_totem_item_entry() -> dict[str, object]:
    tooltip = (
        "|cffff8c00传说品质 · 最终强化后的工程核心|r|n"
        "|cfff23333部署工程机器人：召唤卓越工程机器人，持续180秒，冷却20秒。机器人可以建造、修理、采集黄金与木材，并自动施放“奋斗”。|r|n"
        "|cff66ccff卓越煽动光环：周围900范围内友方建筑攻击速度+100%。|r|n"
        "|cff66ccff科技权限：解锁 Sigma、卓越与 Omega 防御科技。|r|n"
        "|cff66ccff机器人规格：每名玩家最多2台；首次召唤会清除已有 Alpha 机器人。每次携带30黄金或木材，采金耗时0.5秒，伐木伤害3，移动速度320。|r"
    )
    return {
        "old": "eagt",
        "new": EXCELLENT_INCITING_TOTEM_ITEM_ID,
        "mods": [
            mod("unam", "|cffff8c00卓越工程终端|r"),
            mod("utip", "卓越工程终端"),
            mod("utub", tooltip),
            mod("ides", tooltip),
            mod(
                "iabi",
                EXCELLENT_INCITING_SUMMON_ABILITY_ID
                + ","
                + EXCELLENT_INCITING_AURA_ID,
            ),
            mod("icid", EXCELLENT_INCITING_SUMMON_ABILITY_ID),
            mod("iico", ICON_INCITING_TOTEM),
            mod("icla", "Artifact"),
            mod("ilev", 8),
            mod("ifil", "Chest_Legendary.mdx"),
        ],
    }


SYNTHESIS_STONE_LORE = (
    "天赋觉醒时骤然出现的奇异石头。|n"
    "敲击石面，隐约可见“赫拉迪克方块”的古纹。"
)
TALENT_RETRAIN_DESCRIPTION = (
    "使用后重置当前英雄的通用天赋，并按当前等级恢复天赋点。"
)
WORKSHOP_CORE_DESCRIPTION = (
    "使用后选中本玩家的宝库规划师，没有时会在英雄身边创建一名。"
)


def synthesis_ability_entry() -> dict[str, object]:
    description = SYNTHESIS_STONE_LORE
    return ability_entry(
        SYNTHESIS.STONE_ABILITY_ID,
        "ANcl",
        "\u79d8\u77f3",
        description,
        icon=ICON_SECRET_STONE,
        extra=[
            mod("Ncl1", 0.0, O.T_UNREAL, level=1, column=1),
            mod("Ncl2", 0, level=1, column=2),
            mod("Ncl3", 1, level=1, column=3),
            mod("Ncl4", 0.0, O.T_UNREAL, level=1, column=4),
            mod("Ncl5", 0, level=1, column=5),
            mod("Ncl6", "synthesis", level=1, column=6),
            mod("acdn", 0.5, O.T_UNREAL, level=1),
            mod("amcs", 0, level=1),
            mod("acat", "", O.T_STRING),
        ],
    )


def synthesis_stone_item_entry() -> dict[str, object]:
    tooltip = SYNTHESIS_STONE_LORE
    return {
        "old": "engs",
        "new": SYNTHESIS.STONE_ITEM_ID,
        "mods": [
            mod("unam", "|cff6295E3\u79d8\u77f3|r"),
            mod("utip", "\u79d8\u77f3"),
            mod("utub", tooltip),
            mod("ides", tooltip),
            mod("iabi", SYNTHESIS.STONE_ABILITY_ID),
            mod("icid", SYNTHESIS.STONE_ABILITY_ID),
            mod("iico", ICON_SECRET_STONE),
            mod("icla", "Miscellaneous"),
            mod("ilev", 0),
            mod("igol", 0),
            mod("ihtp", 75),
            mod("iusa", 1),
            mod("iuse", 0),
            mod("idro", 1),
            mod("idrp", 0),
            mod("iper", 0),
            mod("ipaw", 0),
            mod("ipow", 0),
            mod("isel", 0),
        ],
    }


def talent_retrain_ability_entry() -> dict[str, object]:
    return ability_entry(
        SYNTHESIS.TALENT_RETRAIN_ABILITY_ID,
        "ANcl",
        "天赋重修之书",
        TALENT_RETRAIN_DESCRIPTION,
        icon=ICON_TALENT_RETRAIN,
        extra=[
            mod("Ncl1", 0.0, O.T_UNREAL, level=1, column=1),
            mod("Ncl2", 0, level=1, column=2),
            mod("Ncl3", 1, level=1, column=3),
            mod("Ncl4", 0.0, O.T_UNREAL, level=1, column=4),
            mod("Ncl5", 0, level=1, column=5),
            mod("Ncl6", "talentretrain", level=1, column=6),
            mod("acdn", 0.5, O.T_UNREAL, level=1),
            mod("amcs", 0, O.T_INT, level=1),
            mod("acat", "", O.T_STRING),
        ],
    )


def talent_retrain_item_entry() -> dict[str, object]:
    tooltip = TALENT_RETRAIN_DESCRIPTION
    return {
        "old": "tret",
        "new": SYNTHESIS.TALENT_RETRAIN_ITEM_ID,
        "mods": [
            mod("unam", "|cffffcc00\u5929\u8d4b\u91cd\u4fee\u4e4b\u4e66|r"),
            mod("utip", "\u5929\u8d4b\u91cd\u4fee\u4e4b\u4e66"),
            mod("utub", tooltip),
            mod("ides", tooltip),
            mod("iabi", SYNTHESIS.TALENT_RETRAIN_ABILITY_ID),
            mod("icid", SYNTHESIS.TALENT_RETRAIN_ABILITY_ID),
            mod("iico", ICON_TALENT_RETRAIN),
            mod("iusa", 1),
            mod("iuse", 0),
            mod("idro", 1),
            mod("idrp", 0),
            mod("iper", 0),
        ],
    }


def _workshop_icon(icon_key: str) -> str:
    wing_config = importlib.import_module(WING_CONFIG)
    return str(wing_config.ICONS[icon_key])


def workshop_display_item_entries(
    recipes: list[SYNTHESIS.Recipe] | None = None,
    standard_item_names: dict[str, str] | None = None,
) -> list[dict[str, object]]:
    active = recipes or SYNTHESIS.load_recipes()
    if standard_item_names is None:
        standard_item_names = (
            SYNTHESIS.load_standard_item_names("reforged")
        )
    entries: list[dict[str, object]] = []

    def append_entry(
        display_id: str,
        output_id: str,
        display_name: str,
        icon: str,
    ) -> None:
        tooltip = SYNTHESIS.render_display_item_tooltip(
            active,
            output_id,
            standard_item_names,
        )
        entries.append(
            {
                "old": "engs",
                "new": display_id,
                "mods": [
                    mod("unam", display_name),
                    mod("utip", display_name),
                    mod("utub", tooltip),
                    mod("ides", tooltip),
                    mod("iabi", ""),
                    mod("icid", ""),
                    mod("iico", icon),
                    mod("icla", "Miscellaneous"),
                    mod("ilev", 0),
                    mod("igol", 0),
                    mod("ilum", 0),
                    mod("ihtp", 1),
                    mod("iusa", 0),
                    mod("iuse", 0),
                    mod("idro", 0),
                    mod("idrp", 0),
                    mod("iper", 0),
                    mod("ipaw", 0),
                    mod("ipow", 0),
                    mod("isel", 0),
                    mod("isto", 0, O.T_INT),
                    mod("isit", 0, O.T_INT),
                    mod("istr", 0, O.T_INT),
                    mod("isst", 0, O.T_INT),
                ],
            }
        )

    for output_id in (
        *SYNTHESIS.PROGRESSION_FORMULA_OUTPUTS,
        *SYNTHESIS.ARTIFACT_FORMULA_OUTPUTS,
    ):
        display_id = SYNTHESIS.FORMULA_DISPLAY_SPECS[output_id][0]
        display_name = SYNTHESIS.display_item_name(
            output_id,
            standard_item_names,
        )
        icon = SYNTHESIS.FORMULA_DISPLAY_SPECS[output_id][2]
        append_entry(display_id, output_id, display_name, icon)
    for (output_id, display_name, icon_key), display_id in zip(
        SYNTHESIS.WING_OUTPUT_SPECS,
        SYNTHESIS.WORKSHOP_GALLERY_ITEM_IDS,
    ):
        append_entry(
            display_id,
            output_id,
            display_name,
            _workshop_icon(icon_key),
        )
    return entries


def workshop_menu_open_ability_entry() -> dict[str, object]:
    return ability_entry(
        SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID,
        "ANcl",
        "选择宝库规划师",
        WORKSHOP_CORE_DESCRIPTION,
        icon=ICON_WORKSHOP_CORE,
        extra=[
            mod("Ncl1", 0.0, O.T_UNREAL, level=1, column=1),
            mod("Ncl2", 0, O.T_INT, level=1, column=2),
            mod("Ncl3", 1, O.T_INT, level=1, column=3),
            mod("Ncl4", 0.0, O.T_UNREAL, level=1, column=4),
            mod("Ncl5", 0, O.T_INT, level=1, column=5),
            mod("Ncl6", "workshopmenuopen", level=1, column=6),
            mod("acdn", 1.0, O.T_UNREAL, level=1),
            mod("amcs", 0, O.T_INT, level=1),
            mod("acat", "", O.T_STRING),
        ],
    )


def workshop_core_item_entry() -> dict[str, object]:
    tooltip = WORKSHOP_CORE_DESCRIPTION
    return {
        "old": "engs",
        "new": SYNTHESIS.WORKSHOP_CORE_ITEM_ID,
        "mods": [
            mod("unam", "|cffff8c00宝库部署核心|r"),
            mod("utip", "宝库部署核心"),
            mod("utub", tooltip),
            mod("ides", tooltip),
            mod("iabi", SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID),
            mod("icid", SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID),
            mod("iico", ICON_WORKSHOP_CORE),
            mod("icla", "Miscellaneous"),
            mod("ilev", 0),
            mod("igol", 0),
            mod("ihtp", 75),
            mod("iusa", 1),
            mod("iuse", 0),
            mod("idro", 1),
            mod("idrp", 0),
            mod("iper", 0),
            mod("ipaw", 0),
            mod("ipow", 0),
            mod("isel", 0),
        ],
    }


def workshop_unit_entries() -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for spec in SYNTHESIS.WORKSHOP_SHOP_SPECS:
        entries.append(
            {
                "old": SYNTHESIS.WORKSHOP_BASE_UNIT_ID,
                "new": spec.unit_id,
                "mods": [
                    mod("unam", spec.name),
                    mod("utip", spec.name),
                    mod("utub", spec.description),
                    mod("uico", spec.icon),
                    mod("umdl", spec.model),
                    mod("usca", spec.model_scale, O.T_REAL),
                    mod("uhpm", spec.max_hp, O.T_INT),
                    mod("uabi", "Aneu,Apit"),
                    mod("utyp", "Mechanical"),
                    mod("urac", "human"),
                    mod("usei", ",".join(spec.items)),
                    mod(
                        "upat",
                        spec.pathing_texture,
                    ),
                    mod(
                        "ucol",
                        spec.collision_size,
                        O.T_UNREAL,
                    ),
                    mod("upar", ""),
                    mod(
                        "upap",
                        SYNTHESIS.WORKSHOP_PREVENT_PLACEMENT,
                    ),
                    mod("ugol", 0, O.T_INT),
                    mod("ulum", 0, O.T_INT),
                    mod("ureq", ""),
                    mod("urqc", 0, O.T_INT),
                    mod("uupt", ""),
                    mod("upgr", ""),
                ],
            }
        )
    entries.append(
        {
            "old": "hpea",
            "new": SYNTHESIS.WORKSHOP_PLANNER_UNIT_ID,
            "mods": [
                mod("unam", "宝库规划师"),
                mod("utip", "宝库规划师"),
                mod(
                    "utub",
                    "选择原版建造命令放置宝库。",
                ),
                mod("uico", ICON_WORKSHOP_PLANNER),
                mod("uabi", "Ahar,Ahrp,Avul"),
                mod("utyp", "Peon"),
                mod(
                    "ubui",
                    ",".join(SYNTHESIS.WORKSHOP_UNIT_IDS),
                ),
                mod("umvs", 522, O.T_INT),
                mod("ufoo", 0, O.T_INT),
                mod("ugol", 0, O.T_INT),
                mod("ulum", 0, O.T_INT),
                mod("ureq", ""),
                mod("urqc", 0, O.T_INT),
                mod("uupt", ""),
                mod("upgr", ""),
            ],
        }
    )
    return entries


def sealed_artifact_ability_entries(
    native_frost_nova: bool = False,
) -> list[dict[str, object]]:
    wing_config = importlib.import_module(WING_CONFIG)
    finger_range = float(
        wing_config.COMMON.get("finger_range", 800.0)
    )
    finger_levels = wing_config.finger_level_table(
        wing_config.COMMON
    )
    fixed_finger_mana = int(
        wing_config.COMMON.get("finger_mana_base", 100)
    )
    finger_levels = [
        (15.0, fixed_finger_mana)
        for _cooldown, _mana in finger_levels
    ]
    judgment_description = (
        "普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%；"
        "释放一道邪焰裂波，对路径上的所有敌人造成50点基础伤害，"
        "并额外造成等同于敏捷50%的伤害。"
    )
    finger_icon = (
        r"ReplaceableTextures\CommandButtons"
        r"\BTNCorpseExplode.blp"
    )
    finger_tip = (
        "对英雄造成智力×5伤害；对非英雄造成智力×10伤害。"
    )
    sealed_charge_tip = (
        "向目标方向冲锋，对沿途每个敌人造成敏捷×1.5伤害并眩晕2秒；"
        "冲锋距离为400+敏捷×5，最高800。"
    )
    sealed_frost_nova_tip = (
        "向敌方单位释放一波冰霜冲击，对目标造成50+力量×2点伤害，"
        "并对目标周围300范围内的其他敌人造成50+力量×2点新星伤害。"
        "冰霜伤害会降低敌人的移动速度和攻击速度，持续4秒。"
    )
    sealed_frost_passive_tip = (
        SEALED_FROST_NOVA_NATIVE_DESCRIPTION
        if native_frost_nova
        else SEALED_FROST_NOVA_DESCRIPTION
    )
    finger_targets = (
        "air,ground,hero,nonhero,ancient,nonancient,"
        "structure,enemy,neutral"
    )
    finger_mods = [
        mod("alev", 7),
        mod("aart", finger_icon),
        mod("arar", finger_icon),
        mod("ahky", "F"),
        mod("alig", str(wing_config.COMMON.get(
            "finger_lightning",
            "AFOD",
        ))),
        mod(
            "atat",
            r"Abilities\Spells\Demon\DemonBoltImpact"
            r"\DemonBoltImpact.mdl",
        ),
        mod("acat", ""),
        mod("aeat", ""),
        mod(
            "aefs",
            str(wing_config.COMMON.get(
                "finger_sound_label",
                "SoulPreservation",
            )),
        ),
    ]
    for level, (cooldown, mana) in enumerate(
        finger_levels,
        start=1,
    ):
        finger_mods.extend([
            # A18C is an independent native ANfd clone. Copy every
            # gameplay field instead of inheriting from the map-level A100.
            mod("atar", finger_targets, level=level),
            mod("aran", finger_range, O.T_UNREAL, level=level),
            mod("Nfd1", 0.25, O.T_UNREAL, level=level, column=1),
            mod("Nfd2", 1.0, O.T_UNREAL, level=level, column=2),
            mod("Nfd3", 0.0, O.T_UNREAL, level=level, column=3),
            mod("acdn", cooldown, O.T_UNREAL, level=level),
            mod("amcs", mana, O.T_INT, level=level),
        ])
        if level > 1:
            finger_mods.extend([
                mod("atp1", "死亡之指", level=level),
                mod("aub1", finger_tip, level=level),
            ])
    return [
        ability_entry(
            SEALED_FINGER_ABILITY_ID,
            "ANfd",
            "死亡之指",
            finger_tip,
            icon=finger_icon,
            extra=finger_mods,
        ),
        ability_entry(
            SEALED_HAND_BASH_ID,
            "AHbh",
            "重击",
            "攻击时有4%概率造成300点额外伤害并眩晕。",
            icon=ICON_HAND,
            extra=[
                mod("Hbh1", 4.0, O.T_UNREAL, level=1, column=1),
                mod("Hbh3", 300.0, O.T_UNREAL, level=1, column=3),
            ],
        ),
        ability_entry(
            SEALED_HAND_INT_ID,
            "AIi1",
            "封印·魔神之握·智力",
            "智力+5。",
            icon=ICON_HAND,
            extra=[mod("Iint", 5, level=1, column=2)],
        ),
        ability_entry(
            SEALED_GLAIVE_CHARGE_ID,
            "ANcl",
            "冲锋",
            sealed_charge_tip,
            icon=ICON_GLAIVE_CHARGE,
            extra=[
                mod("ansf", ""),
                mod("ahky", "C"),
                mod("arhk", ""),
                mod("aret", ""),
                mod("arac", "other"),
                mod("aord", "wglsealedcharge"),
                mod(
                    "aran",
                    800.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod(
                    "aare",
                    150.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod(
                    "acdn",
                    20.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod("amcs", 60, level=1),
                mod("acat", ""),
                mod("aeat", ""),
                mod("atat", ""),
                mod("amat", ""),
                mod("abuf", ""),
                mod("abpx", 2),
                mod("abpy", 1),
                mod(
                    "Ncl1",
                    1.16,
                    O.T_UNREAL,
                    level=1,
                    column=1,
                ),
                mod("Ncl2", 2, level=1, column=2),
                mod("Ncl3", 1, level=1, column=3),
                mod(
                    "Ncl4",
                    1.16,
                    O.T_UNREAL,
                    level=1,
                    column=4,
                ),
                mod("Ncl5", 0, level=1, column=5),
                mod(
                    "Ncl6",
                    "wglsealedcharge",
                    level=1,
                    column=6,
                ),
                mod("atar", "", level=1),
            ],
        ),
        ability_entry(
            SEALED_GLAIVE_STUN_ID,
            "AOws",
            "封印·冲锋眩晕",
            "供冲锋使用的眩晕效果。",
            icon="",
            item_ability=0,
            extra=[
                mod("ahky", ""),
                mod("arhk", ""),
                mod("acat", ""),
                mod("aeat", ""),
                mod("amat", ""),
                mod(
                    "atar",
                    "ground,air,enemy,neutral,vulnerable",
                    level=1,
                ),
                mod(
                    "aare",
                    10.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod(
                    "Wrs1",
                    0.0,
                    O.T_UNREAL,
                    level=1,
                    column=1,
                ),
                mod(
                    "adur",
                    2.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod(
                    "ahdu",
                    2.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod(
                    "acdn",
                    0.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod("amcs", 0, level=1),
            ],
        ),
        ability_entry(
            SEALED_GLAIVE_AGILITY_ID,
            "AIa1",
            "封印·埃辛诺斯战刃·敏捷",
            "敏捷+10。",
            icon=ICON_GLAIVE,
            extra=[mod("Iagi", 10, level=1, column=1)],
        ),
        ability_entry(
            SEALED_GLAIVE_SPEED_ID,
            "AIsx",
            "封印·埃辛诺斯战刃·攻速",
            "攻击速度+30%。",
            icon=ICON_GLAIVE,
            extra=[
                mod("Isx1", 0.30, O.T_UNREAL, level=1, column=1),
            ],
        ),
        ability_entry(
            SEALED_GLAIVE_JUDGMENT_ID,
            "AHTj",
            "裂波",
            judgment_description,
            icon=ICON_GLAIVE,
            extra=[
                mod("opp1", SEALED_GLAIVE_WAVE_ID, level=1, column=1),
                mod("opp2", 100, level=1, column=2),
                mod("opp3", 1, level=1, column=3),
                mod("oap1", 15, level=1, column=4),
                mod("oap2", 30, level=1, column=5),
                mod("oap3", 15, level=1, column=6),
                mod("oap4", 30, level=1, column=7),
                mod("ahky", "", O.T_STRING),
                mod("arhk", "", O.T_STRING),
            ],
        ),
        ability_entry(
            SEALED_GLAIVE_WAVE_ID,
            "AHTs",
            "裂波",
            judgment_description,
            icon=ICON_GLAIVE,
            item_ability=0,
            extra=[
                mod("Osh1", 0.0, O.T_UNREAL, level=1, column=1),
            ],
        ),
        ability_entry(
            SEALED_FROST_ACTIVE_NOVA_ID,
            "AUfn",
            "霜冻新星",
            sealed_frost_nova_tip,
            extra=[
                mod("ahky", "D"),
                mod("arhk", "D"),
                mod(
                    "aran",
                    800.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod(
                    "aare",
                    300.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod(
                    "acdn",
                    18.0,
                    O.T_UNREAL,
                    level=1,
                ),
                mod("amcs", 80, level=1),
                mod("Ufn1", 0.0, O.T_UNREAL, level=1, column=1),
                mod("Ufn2", 0.0, O.T_UNREAL, level=1, column=2),
                mod(
                    "atar",
                    "ground,air,organic,enemy,neutral",
                    level=1,
                ),
                mod("adur", 4.0, O.T_UNREAL, level=1),
                mod("ahdu", 4.0, O.T_UNREAL, level=1),
                mod("abpx", 2),
                mod("abpy", 1),
            ],
        ),
        ability_entry(
            SEALED_FROST_TRIGGER_ID,
            "AHTj",
            "霜寒余波",
            "普通攻击有15%概率触发，攻击英雄时为30%，暴击时为30%。",
            icon="",
            extra=[
                mod("ahky", ""),
                mod("arhk", ""),
                mod("opp1", SEALED_FROST_NOVA_ID, level=1, column=1),
                mod("opp2", 100, level=1, column=2),
                mod("opp3", 1, level=1, column=3),
                mod("oap1", 15, level=1, column=4),
                mod("oap2", 30, level=1, column=5),
                mod("oap3", 15, level=1, column=6),
                mod("oap4", 30, level=1, column=7),
            ],
        ),
        ability_entry(
            SEALED_FROST_ATTACK_ID,
            "AIat",
            "封印·霜之哀伤·攻击",
            "攻击力+15。",
            icon=ICON_FROST,
            extra=[mod("Iatt", 15, level=1, column=1)],
        ),
        ability_entry(
            SEALED_FROST_SPEED_ID,
            "AIsx",
            "封印·霜之哀伤·攻速",
            "攻击速度+25%。",
            icon=ICON_FROST,
            extra=[
                mod("Isx1", 0.25, O.T_UNREAL, level=1, column=1),
            ],
        ),
        ability_entry(
            SEALED_FROST_REGEN_ID,
            "AIrm",
            "封印·霜之哀伤·回复",
            "魔法回复+50%。",
            icon=ICON_FROST,
            extra=[
                mod("Imrp", 0.5, O.T_UNREAL, level=1, column=1),
            ],
        ),
        ability_entry(
            SEALED_FROST_NOVA_ID,
            "Acrz",
            "霜寒余波",
            sealed_frost_passive_tip,
            icon=ICON_FROST,
            extra=[
                mod("acdn", 0.01, O.T_UNREAL, level=1),
                mod("amcs", 0, level=1),
                mod("aare", 250.0, O.T_UNREAL, level=1),
                mod("Ufn1", 50.0, O.T_UNREAL, level=1, column=1),
                mod("Ufn2", 50.0, O.T_UNREAL, level=1, column=2),
                mod(
                    "atar",
                    "ground,air,organic,enemy,neutral",
                    level=1,
                ),
                mod("adur", 4.0, O.T_UNREAL, level=1),
                mod("ahdu", 4.0, O.T_UNREAL, level=1),
            ],
        ),
        ability_entry(
            ARTIFACT_UNSEAL_ABILITY_ID,
            "ANcl",
            "使用符文石",
            "点击后将一件封印神器原位替换为完整神器；",
            icon=ICON_RUNE,
            extra=[
                mod("Ncl1", 0.0, O.T_UNREAL, level=1, column=1),
                mod("Ncl2", 0, level=1, column=2),
                mod("Ncl3", 1, level=1, column=3),
                mod("Ncl4", 0.0, O.T_UNREAL, level=1, column=4),
                mod("Ncl5", 1, level=1, column=5),
                mod("Ncl6", "channel", level=1, column=6),
                mod("acdn", 0.0, O.T_UNREAL, level=1),
                mod("amcs", 0, level=1),
                mod("acat", "", O.T_STRING),
            ],
        ),
    ]


def artifact_contract_child_entries() -> list[dict[str, object]]:
    return [
        attribute_entry(
            CONTRACT_PRIMARY_STR_ID,
            "隐藏·主属性力量",
            ICON_STR,
            (15, 0, 0),
            tip="主属性为力量时，力量 +15。",
        ),
        attribute_entry(
            CONTRACT_PRIMARY_AGI_ID,
            "隐藏·主属性敏捷",
            ICON_AGI,
            (0, 15, 0),
            tip="主属性为敏捷时，敏捷 +15。",
        ),
        attribute_entry(
            CONTRACT_PRIMARY_INT_ID,
            "隐藏·主属性智力",
            ICON_INT,
            (0, 0, 15),
            tip="主属性为智力时，智力 +15。",
        ),
        attribute_entry(
            CONTRACT_BALANCE_ID,
            "隐藏·均衡契约",
            ICON_BALANCE,
            (8, 8, 8),
            tip="力量、敏捷、智力各 +8。",
        ),
        attribute_entry(
            CONTRACT_DOUBLE_STR_ID,
            "隐藏·本源专精力量倍增",
            ICON_STR,
            (15, 0, 0),
            tip="属性倍增：主属性为力量时，再增加力量 +15。",
        ),
        attribute_entry(
            CONTRACT_DOUBLE_AGI_ID,
            "隐藏·本源专精敏捷倍增",
            ICON_AGI,
            (0, 15, 0),
            tip="属性倍增：主属性为敏捷时，再增加敏捷 +15。",
        ),
        attribute_entry(
            CONTRACT_DOUBLE_INT_ID,
            "隐藏·本源专精智力倍增",
            ICON_INT,
            (0, 0, 15),
            tip="属性倍增：主属性为智力时，再增加智力 +15。",
        ),
        attribute_entry(
            CONTRACT_BALANCE_DOUBLE_ID,
            "隐藏·均衡契约倍增",
            ICON_BALANCE,
            (8, 8, 8),
            tip="属性倍增：均衡契约的力量、敏捷、智力再各 +8。",
        ),
        ability_entry(
            CONTRACT_SEALED_LIFE_ID,
            "AIl3",
            "隐藏·封印反噬生命",
            "封印反噬：最大生命-400。",
            extra=[
                mod("Ilif", -400, level=1, column=1),
            ],
        ),
        ability_entry(
            CONTRACT_SEALED_MANA_ID,
            "AMMq",
            "隐藏·封印反噬魔法",
            "封印反噬：最大魔法-200。",
            extra=[
                mod("Iman", -200, level=1, column=1),
            ],
        ),
        attribute_entry(
            CONTRACT_SEALED_ALL_STATS_ID,
            "隐藏·封印反噬属性",
            ICON_BALANCE,
            (-5, -5, -5),
            tip="封印反噬：全属性-5。",
        ),
        book_entry(
            CONTRACT_SEALED_PENALTY_BOOK_ID,
            "封印反噬",
            "携带封印神器时最大生命-400、最大魔法-200。",
            [
                CONTRACT_SEALED_LIFE_ID,
                CONTRACT_SEALED_MANA_ID,
                CONTRACT_SEALED_ALL_STATS_ID,
            ],
        ),
    ]


def artifact_contract_talent_entries() -> list[dict[str, object]]:
    return [
        marker_talent_entry(
            "T500",
            "本命神器",
            ICON_FROST,
            (
                "按主属性发放对应封印神器。|n"
                "力量：封印·霜之哀伤|n"
                "敏捷：封印·埃辛诺斯战刃|n"
                "智力：封印·魔神之握"
            ),
        ),
        marker_talent_entry(
            "T501",
            "本源专精",
            ICON_PRIMARY_ATTRIBUTE,
            "主属性 +15。",
        ),
        marker_talent_entry(
            "T502",
            "Alpha 工程终端",
            ICON_INCITING_TOTEM,
            "获得物品：Alpha 工程终端。"
            "|n解锁 Delta 与 Alpha 防御科技。",
        ),
        marker_talent_entry(
            "T503",
            "契约觉醒",
            ICON_TALENT,
            ""
                "力量、敏捷、智力总值各提高一倍。"
                ""
                "原位替换为完整神器。"
                "|n若持有 Alpha 工程终端，"
                "原位替换为卓越工程终端。"
        ),
        ability_entry(
            "T504",
            "AIcr",
            "时之回响",
            "所有技能的冷却时间缩短5秒。",
            icon=ICON_COOLDOWN,
            extra=[
                mod("Icr1", 5.0, O.T_UNREAL, level=1, column=1),
                mod("Icr2", 1, O.T_INT, level=1, column=2),
            ],
        ),
        marker_talent_entry(
            "T505",
            "咒法暴击",
            ICON_SPELL_CRIT,
            "法术暴击几率 +20%，法术暴击伤害 +50%。",
        ),
    ]


def build_entries(
    breakthrough_buff_id: str = BREAKTHROUGH_BUFF_ID_BASE,
    melee_hero_talents: bool = False,
    artifact_contract: bool = False,
    inciting_aura_buff_id: str = INCITING_AURA_BUFF_ID,
    excellent_inciting_aura_buff_id: str = EXCELLENT_INCITING_AURA_BUFF_ID,
    item_synthesis: bool = False,
    native_frost_nova: bool = False,
    agility_talent_tree: bool = False,
) -> list[dict[str, object]]:
    entries = [
        *[
            talent_entry(talent_pool_id(index), artifact_contract)
            for index in range(HERO_POOL_SIZE)
        ],
        attribute_entry(MARKER_ID, "天赋初始化标记", ICON_TALENT, (0, 0, 0)),
        attribute_entry(
            ARTIFACT_MARKER_ID,
            "神器领取标记",
            ICON_TALENT,
            (0, 0, 0),
        ),
        attribute_entry(
            ARTIFACT_UNSEAL_MARKER_ID,
            "Unseal Marker",
            ICON_TALENT,
            (0, 0, 0),
        ),
        *[
            attribute_entry(
                "T%03d" % (410 + index),
                "天赋点标记%d" % (index + 1),
                ICON_TALENT,
                (0, 0, 0),
            )
            for index in range(TIER_COUNT)
        ],
        breakthrough_speed_entry(),
        breakthrough_stun_entry(),
        breakthrough_status_entry(breakthrough_buff_id),
        ability_entry(
            SUMMON_SEAL_DAMAGE_ID,
            "AItx",
            "隐藏·万灵契约·攻击",
            "攻击力 +30。",
            item_ability=0,
            extra=[mod("Iatt", 30, level=1, column=1)],
        ),
        ability_entry(
            SUMMON_SEAL_LIFE_ID,
            "AIl2",
            "隐藏·万灵契约·生命",
            "最大生命 +600。",
            item_ability=0,
            extra=[mod("Ilif", 600, level=1, column=1)],
        ),
        book_entry(
            node_id(0, 0),
            "生生不息",
            "最大生命 +200，生命恢复 +8/秒。",
            [child_id(0), child_id(1)],
            icon=ICON_LIFE,
        ),
        book_entry(
            node_id(0, 1),
            "灵泉不竭",
            "最大魔法 +100，魔法恢复 +3/秒。",
            [child_id(2), child_id(3)],
            icon=ICON_MANA,
        ),
        book_entry(
            node_id(0, 2),
            "阴阳调和",
            (
                "最大生命 +100，最大魔法 +50，|n"
                "生命恢复 +4/秒，魔法恢复 +1.5/秒。"
            ),
            [child_id(i) for i in range(4, 8)],
            icon=ICON_BALANCE,
        ),
        ability_entry(
            node_id(1, 0), "AIsx", "疾风骤雨", "攻击速度 +35%。",
            extra=[mod("Isx1", 0.35, O.T_UNREAL, level=1, column=1)],
        ),
        marker_talent_entry(
            SUMMON_SEAL_NODE_ID,
            "万灵契约",
            ICON_SUMMON_SEAL,
            "召唤物获得最大生命 +600、攻击力 +30。",
        ),
        book_entry(
            node_id(1, 2),
            "身法兼备",
            "攻击速度 +20%，移动速度 +40。",
            [child_id(8), child_id(9)],
            icon=ICON_MOVEMENT,
        ),
        marker_talent_entry(
            node_id(2, 0),
            "力破千军",
            ICON_CLEAVE,
            (
                "仅近战普通攻击生效。|n"
                "对主目标周围 350 范围敌人|n"
                "造成本次伤害的 20%。"
            ),
        ),
        marker_talent_entry(
            node_id(2, 1),
            "破势追击",
            ICON_BREAKTHROUGH,
            (
                "连续攻击同一目标时，|n"
                "每层攻击速度 +7%，最多 5 层。|n"
                "满 5 层后的下一次同目标攻击|n"
                "触发 250 范围战争践踏，|n"
                "造成 90 点伤害并眩晕 1 秒，|n"
                "同时清空层数。|n"
                "切换目标或停手 3 秒会断连。"
            ),
        ),
        marker_talent_entry(
            node_id(2, 2),
            "燃灰",
            ICON_INCINERATE,
            (
                "连续攻击同一目标时叠加燃灰，|n"
                "最多 5 层。|n"
                "每次攻击追加层数×6 点伤害。|n"
                "带燃灰效果的目标死亡时，|n"
                "对周围 250 范围造成 120 点伤害。|n"
                "切换目标或停手 4 秒会断连。"
            ),
        ),
        ability_entry(
            node_id(3, 0),
            "ATcr",
            "心随意动",
            "主动技能冷却时间 -20%。",
            extra=[mod("Icr1", 0.20, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            node_id(3, 1),
            "ATme",
            "灵犀一点",
            "主动技能魔法消耗 -30%。",
            extra=[mod("Ime1", 0.30, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            node_id(3, 2),
            "AAPp",
            "奥术澎湃",
            "主动技能伤害 +20%。",
            extra=[mod("Isa1", 0.20, O.T_UNREAL, level=1, column=1)],
        ),
        marker_talent_entry(
            node_id(4, 0),
            "金刚不坏",
            ICON_ARMOR,
            "斗志 +15%，魔法抗性 +15%。",
        ),
        marker_talent_entry(
            node_id(4, 1),
            "致命锋芒",
            ICON_CRIT_ALTERNATE,
            "普通攻击有 25% 概率造成 2 倍伤害。",
        ),
        attribute_entry(
            node_id(4, 2),
            "血契回响",
            ICON_VAMPIRIC,
            (0, 0, 0),
            tip="攻击吸血 +20%，法术吸血 +15%。",
        ),
        attribute_entry(
            node_id(5, 0),
            "魔神之握",
            ICON_HAND,
            (0, 0, 0),
            tip="获得神器：魔神之握。",
        ),
        attribute_entry(
            node_id(5, 1),
            "邪刃契约",
            ICON_GLAIVE_ALTERNATE,
            (0, 0, 0),
            tip="获得神器：埃辛诺斯战刃。",
        ),
        attribute_entry(
            node_id(5, 2),
            "霜冠王座",
            ICON_ICE_CROWN,
            (0, 0, 0),
            tip="获得神器：霜之哀伤。",
        ),
        ability_entry(
            child_id(0), "AIl3", "生命 +200", "最大生命 +200。",
            extra=[mod("Ilif", 200, level=1, column=1)],
        ),
        ability_entry(
            child_id(1), "Arel", "生命恢复 +8", "生命恢复 +8/秒。",
            extra=[mod("Ihpr", 8, level=1, column=1)],
        ),
        ability_entry(
            child_id(2), "AMMq", "魔法 +100", "最大魔法 +100。",
            extra=[mod("Iman", 100, level=1, column=1)],
        ),
        ability_entry(
            child_id(3), "AIrm", "魔法恢复 +3", "魔法恢复 +3/秒。",
            extra=[mod("Imrp", 3.0, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            child_id(4), "AIl3", "生命 +100", "最大生命 +100。",
            extra=[mod("Ilif", 100, level=1, column=1)],
        ),
        ability_entry(
            child_id(5), "AMMq", "魔法 +50", "最大魔法 +50。",
            extra=[mod("Iman", 50, level=1, column=1)],
        ),
        ability_entry(
            child_id(6), "Arel", "生命恢复 +4", "生命恢复 +4/秒。",
            extra=[mod("Ihpr", 4, level=1, column=1)],
        ),
        ability_entry(
            child_id(7), "AIrm", "魔法恢复 +1.5", "魔法恢复 +1.5/秒。",
            extra=[mod("Imrp", 1.5, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            child_id(8), "AIsx", "攻击速度 +20%", "攻击速度 +20%。",
            extra=[mod("Isx1", 0.20, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            child_id(9), "AIms", "移动速度 +40", "移动速度 +40。",
            extra=[mod("Imvb", 40, level=1, column=1)],
        ),
        ability_entry(
            child_id(10),
            "AIvx",
            "攻击吸血 +20%",
            (
                "普通攻击对主目标造成伤害时，|n"
                "恢复实际伤害的 20% 生命。"
            ),
            icon=ICON_VAMPIRIC,
            extra=[mod("Ivam", 0.20, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            child_id(11),
            "AIsv",
            "法术吸血 +15%",
            "造成法术伤害时，恢复实际伤害的 15% 生命。",
            icon=ICON_SPELL_VAMP,
            extra=[mod("Isv1", 0.15, O.T_UNREAL, level=1, column=1)],
        ),
        ability_entry(
            CRITICAL_STRIKE_CHILD_ID,
            "AOcr",
            "致命锋芒",
            "普通攻击有 25% 概率造成 2 倍伤害。",
            icon=ICON_CRIT,
            extra=[
                mod("Ocr1", 25.0, O.T_UNREAL, level=1, column=1),
                mod("Ocr2", 2.0, O.T_UNREAL, level=1, column=2),
            ],
        ),
        ability_entry(
            MAGIC_RESIST_CHILD_ID,
            "AIsr",
            "隐藏·魔法抗性",
            "魔法抗性 +15%。",
            icon=ICON_BALANCE,
            extra=[
                mod("isr2", 0.15, O.T_UNREAL, level=1, column=2),
            ],
        ),
        ability_entry(
            RESOLVE_CHILD_ID,
            "AIlv",
            "隐藏·斗志",
            "斗志 +15%。",
            icon=ICON_ARMOR,
            extra=[
                mod("Ilv1", 0.15, O.T_UNREAL, level=1, column=1),
            ],
        ),
        ability_entry(
            SPELL_CRIT_CHILD_ID,
            "AIsc",
            "隐藏·咒法暴击",
            "法术暴击几率 +20%，法术暴击伤害 +50%。",
            icon=ICON_SPELL_CRIT,
            extra=[
                mod("Ocr1", 20.0, O.T_UNREAL, level=1, column=1),
                mod("Ixr2", 50.0, O.T_UNREAL, level=1, column=2),
            ],
        ),
    ]
    if artifact_contract:
        entries.extend(
            sealed_artifact_ability_entries(native_frost_nova)
        )
        inciting_entries = inciting_aura_entries(
            inciting_aura_buff_id,
            excellent_inciting_aura_buff_id,
        )
        for aura_entry in inciting_entries:
            if str(aura_entry["new"]) != EXCELLENT_INCITING_SUMMON_ABILITY_ID:
                continue
            updated_mods = []
            for aura_mod in aura_entry["mods"]:
                if aura_mod[0] == "aub1":
                    updated_mods.append(
                        mod(
                            "aub1",
                            (
                                "召唤卓越工程机器人，持续180秒，冷却20秒。"
                                "每名玩家最多2台；首次召唤会清除已有 Alpha 机器人。"
                                "每次携带30黄金或木材，采金耗时0.5秒，"
                                "伐木伤害3，移动速度320。"
                            ),
                            level=1,
                        )
                    )
                else:
                    updated_mods.append(aura_mod)
            aura_entry["mods"] = updated_mods
        entries.extend(inciting_entries)
        entries.extend(artifact_contract_talent_entries())
        entries.extend(artifact_contract_child_entries())
    if melee_hero_talents:
        entries.extend([
            *[
                demon_hunter_talent_entry(
                    demon_hunter_talent_id(index),
                    artifact_contract,
                )
                for index in range(HERO_POOL_SIZE)
            ],
            *demon_hunter_node_entries(),
            demon_hunter_speed_entry(),
        ])
    if agility_talent_tree:
        entries.extend([
            *[
                agility_talent_entry(index)
                for index in range(HERO_POOL_SIZE)
            ],
            *agility_node_entries(),
        ])
    if item_synthesis:
        entries.extend([
            synthesis_ability_entry(),
            talent_retrain_ability_entry(),
            workshop_menu_open_ability_entry(),
        ])
    return entries


def sealed_artifact_item_entries(
    native_frost_nova: bool = False,
) -> list[dict[str, object]]:
    hand_tip = SEALED_HAND_DESCRIPTION
    glaive_tip = SEALED_GLAIVE_DESCRIPTION
    frost_tip = (
        SEALED_FROST_NATIVE_DESCRIPTION
        if native_frost_nova
        else SEALED_FROST_DESCRIPTION
    )
    unlock_tip = "点击后将一件封印神器原位替换为完整神器；"
    return [
        {
            "old": "gcel",
            "new": SEALED_ARTIFACT_HAND_ID,
            "mods": [
                mod("unam", "|cffff8c00封印·魔神之握|r"),
                mod("utip", "封印·魔神之握"),
                mod("utub", hand_tip),
                mod("ides", hand_tip),
                mod(
                    "iabi",
                    ",".join((
                        SEALED_FINGER_ABILITY_ID,
                        SEALED_HAND_BASH_ID,
                        SEALED_HAND_INT_ID,
                        CONTRACT_SEALED_PENALTY_BOOK_ID,
                    )),
                ),
                mod("iico", ICON_HAND),
                mod("icla", "Artifact"),
                mod("ilev", 8),
                mod("igol", 0),
                mod("ihtp", 75),
                mod("iusa", 0),
                mod("icid", SEALED_FINGER_ABILITY_ID),
                mod("idro", 1),
                mod("ifil", "Chest_Legendary.mdx"),
                mod("ipaw", 0),
                mod("isel", 0),
            ],
        },
        {
            "old": "gcel",
            "new": SEALED_ARTIFACT_WARGLAIVE_ID,
            "mods": [
                mod("unam", "|cffff8c00封印·埃辛诺斯战刃|r"),
                mod("utip", "封印·埃辛诺斯战刃"),
                mod("utub", glaive_tip),
                mod("ides", glaive_tip),
                mod(
                    "iabi",
                    ",".join((
                        SEALED_GLAIVE_CHARGE_ID,
                        SEALED_GLAIVE_SPEED_ID,
                        SEALED_GLAIVE_JUDGMENT_ID,
                        CONTRACT_SEALED_PENALTY_BOOK_ID,
                    )),
                ),
                mod("iico", ICON_GLAIVE),
                mod("icla", "Artifact"),
                mod("ilev", 8),
                mod("igol", 0),
                mod("ihtp", 75),
                mod("iusa", 0),
                mod("icid", SEALED_GLAIVE_CHARGE_ID),
                mod("idro", 1),
                mod("ifil", "Chest_Legendary.mdx"),
                mod("ipaw", 0),
                mod("isel", 0),
            ],
        },
        {
            "old": "gcel",
            "new": SEALED_ARTIFACT_FROSTMOURNE_ID,
            "mods": [
                mod("unam", "|cffff8c00封印·霜之哀伤|r"),
                mod("utip", "封印·霜之哀伤"),
                mod("utub", frost_tip),
                mod("ides", frost_tip),
                mod(
                    "iabi",
                    ",".join((
                        SEALED_FROST_ACTIVE_NOVA_ID,
                        SEALED_FROST_TRIGGER_ID,
                        SEALED_FROST_SPEED_ID,
                        CONTRACT_SEALED_PENALTY_BOOK_ID,
                    )),
                ),
                mod("iico", ICON_FROST),
                mod("icla", "Artifact"),
                mod("ilev", 8),
                mod("igol", 0),
                mod("ihtp", 75),
                mod("iusa", 0),
                mod("icid", SEALED_FROST_ACTIVE_NOVA_ID),
                mod("idro", 1),
                mod("ifil", r"war3campImported\Frostmourne.mdx"),
                mod("ipaw", 0),
                mod("isel", 0),
            ],
        },
        {
            "old": "gcel",
            "new": ARTIFACT_UNSEAL_ITEM_ID,
            "mods": [
                mod("unam", "|cffffcc00符文石|r"),
                mod("utip", "符文石"),
                mod("utub", unlock_tip),
                mod("ides", unlock_tip),
                mod("iabi", ARTIFACT_UNSEAL_ABILITY_ID),
                mod("icid", ARTIFACT_UNSEAL_ABILITY_ID),
                mod("iico", ICON_RUNE),
                mod("icla", "Artifact"),
                mod("ilev", 8),
                mod("igol", 0),
                mod("ihtp", 1),
                mod("iusa", 1),
                mod("idro", 0),
                mod("ifil", "Chest_Legendary.mdx"),
                mod("ipaw", 0),
                mod("isel", 0),
            ],
        },
    ]


def build_item_entries(
    artifact_contract: bool = False,
    item_synthesis: bool = False,
    standard_item_names: dict[str, str] | None = None,
    backpack_base_id: str = BACKPACK_ID_BASE,
    agility_backpack_base_id: str = AGILITY_BACKPACK_ID_BASE,
    native_frost_nova: bool = False,
    agility_talent_tree: bool = False,
) -> list[dict[str, object]]:
    entries = [
        backpack_entry(
            backpack_pool_id(index, backpack_base_id),
            talent_pool_id(index),
        )
        for index in range(HERO_POOL_SIZE)
    ]
    if agility_talent_tree:
        entries.extend(
            backpack_entry(
                agility_backpack_pool_id(index, agility_backpack_base_id),
                agility_talent_id(index),
            )
            for index in range(HERO_POOL_SIZE)
        )
    if artifact_contract:
        entries.extend(
            sealed_artifact_item_entries(native_frost_nova)
        )
        entries.append(inciting_totem_item_entry())
        entries.append(excellent_inciting_totem_item_entry())
    if item_synthesis:
        entries.extend([
            synthesis_stone_item_entry(),
            talent_retrain_item_entry(),
            workshop_core_item_entry(),
            *workshop_display_item_entries(
                standard_item_names=standard_item_names,
            ),
        ])
    return entries


def build_unit_entries(
    item_synthesis: bool = False,
) -> list[dict[str, object]]:
    return workshop_unit_entries() if item_synthesis else []


def doctor_object(entry: dict[str, object]) -> tuple:
    mods = []
    for field_id, kind, level, column, value in entry["mods"]:
        if isinstance(value, str):
            value = value.encode("utf-8")
        mods.append((field_id, kind, level, column, value))
    return (1, entry["old"], entry["new"], mods)


def write_talent_objects(
    ability_path: Path,
    item_path: Path,
    buff_path: Path,
    breakthrough_buff_id: str = BREAKTHROUGH_BUFF_ID_BASE,
    melee_hero_talents: bool = False,
    artifact_contract: bool = False,
    inciting_aura_buff_id: str = INCITING_AURA_BUFF_ID,
    excellent_inciting_aura_buff_id: str = EXCELLENT_INCITING_AURA_BUFF_ID,
    item_synthesis: bool = False,
    unit_path: Path | None = None,
    standard_item_names: dict[str, str] | None = None,
    backpack_base_id: str = BACKPACK_ID_BASE,
    agility_backpack_base_id: str = AGILITY_BACKPACK_ID_BASE,
    native_frost_nova: bool = False,
    agility_talent_tree: bool = False,
) -> None:
    data = DOBJ.write_objects_bytes(
        3,
        [
            doctor_object(entry)
            for entry in build_entries(
                breakthrough_buff_id,
                melee_hero_talents,
                artifact_contract,
                inciting_aura_buff_id,
                excellent_inciting_aura_buff_id,
                item_synthesis,
                native_frost_nova,
                agility_talent_tree,
            )
        ],
        True,
    )
    ability_path.write_bytes(data)
    item_data = DOBJ.write_objects_bytes(
        2,
        [
            doctor_object(entry)
            for entry in build_item_entries(
                artifact_contract,
                item_synthesis,
                standard_item_names,
                backpack_base_id,
                agility_backpack_base_id,
                native_frost_nova,
                agility_talent_tree,
            )
        ],
        False,
    )
    item_path.write_bytes(item_data)
    buff_entries = breakthrough_buff_entries(breakthrough_buff_id)
    if artifact_contract:
        buff_entries.extend(
            inciting_aura_buff_entries(
                inciting_aura_buff_id,
                excellent_inciting_aura_buff_id,
            )
        )
    if agility_talent_tree:
        buff_entries.extend(agility_finish_buff_entries())
    buff_data = DOBJ.write_objects_bytes(
        2,
        [doctor_object(entry) for entry in buff_entries],
        False,
    )
    buff_path.write_bytes(buff_data)
    if unit_path is not None:
        unit_data = DOBJ.write_objects_bytes(
            2,
            [
                doctor_object(entry)
                for entry in build_unit_entries(item_synthesis)
            ],
            False,
        )
        unit_path.write_bytes(unit_data)


def prepare_artifact_contract_script(
    work: Path,
    *,
    item_synthesis: bool = False,
    agility_talent_tree: bool = False,
) -> Path:
    target = work / "talent-script"
    shutil.copytree(TALENT_SCRIPT, target)
    globals_path = target / "g.j"
    text = globals_path.read_text(encoding="utf-8")
    updated, count = re.subn(
        r"(?m)^boolean TT_ARTIFACT_CONTRACT = (?:true|false)$",
        "boolean TT_ARTIFACT_CONTRACT = true",
        text,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_ARTIFACT_CONTRACT anchor is not unique"
        )
    for global_name in (
        "TT_MELEE_HERO_TALENTS",
        "TT_TREE_SWITCH_COMMANDS",
    ):
        updated, count = re.subn(
            r"(?m)^boolean %s = (?:true|false)$" % global_name,
            "boolean %s = true" % global_name,
            updated,
        )
        if count != 1:
            raise ValueError(
                "talent global %s anchor is not unique" % global_name
            )
    updated, count = re.subn(
        r"(?m)^boolean TT_AGILITY_TALENT_DEFAULT = (?:true|false)$",
        "boolean TT_AGILITY_TALENT_DEFAULT = "
        + ("true" if agility_talent_tree else "false"),
        updated,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_AGILITY_TALENT_DEFAULT anchor is not unique"
        )
    globals_path.write_text(updated, encoding="utf-8", newline="\n")
    SYNTHESIS.patch_talent_script(
        target,
        enabled=item_synthesis,
        recipes=SYNTHESIS.load_recipes() if item_synthesis else None,
    )
    return target


def run_full_port(
    source: Path,
    output: Path,
    work: Path,
    talent_ability: Path,
    talent_item: Path,
    talent_buff: Path,
    talent_unit: Path,
    object_source: Path,
) -> None:
    talent_script = prepare_artifact_contract_script(
        work.parent,
        item_synthesis=True,
        agility_talent_tree=True,
    )
    env = dict(os.environ)
    env.update({
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
        "ALAS_EQUIPMENT_MODE": "command",
    })
    command = [
        sys.executable,
        str(FULL_PORT),
        "--map",
        str(source),
        "--work",
        str(work),
        "--config",
        WING_CONFIG,
        "--object-source",
        str(object_source),
        "--output",
        str(output),
        "--extra-script",
        str(talent_script),
        "--extra-object",
        "w3a=" + str(talent_ability),
        "--extra-object",
        "w3t=" + str(talent_item),
        "--extra-object",
        "w3h=" + str(talent_buff),
        "--extra-object",
        "w3u=" + str(talent_unit),
        "--new-backpack",
        "--new-backpack-panels",
        "inventory,equipment,stats,talents",
        "--suppress-source-backpack-auto",
    ]
    result = subprocess.run(
        command,
        cwd=str(ROOT),
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode:
        raise SystemExit("full ALAS talent build failed")


def verify(output: Path) -> None:
    archive = W.MPQArchive(str(output))
    try:
        ability = archive.read_file("war3map.w3a") or b""
        item = archive.read_file("war3map.w3t") or b""
        buff = archive.read_file("war3map.w3h") or b""
        unit_data = archive.read_file("war3map.w3u") or b""
        script = archive.read_file("war3map.j") or b""
    finally:
        archive.close()
    version, entries, consumed = DOBJ.read_objects_bytes(
        ability, True, fname="war3map.w3a", with_end=True
    )
    if version != 3 or consumed != len(ability):
        raise SystemExit("invalid w3a")
    abilities = {
        new.replace("\0", ""): (table, old.replace("\0", ""), mods)
        for table, old, new, mods in entries
        if new.replace("\0", "")
    }
    _item_version, item_entries, _item_consumed = (
        DOBJ.read_objects_bytes(
            item,
            False,
            fname="war3map.w3t",
            with_end=True,
        )
    )
    items = {
        new.replace("\0", ""): {
            "old": old.replace("\0", ""),
            "mods": mods,
        }
        for _table, old, new, mods in item_entries
        if new.replace("\0", "")
    }
    _unit_version, unit_entries, _unit_consumed = (
        DOBJ.read_objects_bytes(
            unit_data,
            False,
            fname="war3map.w3u",
            with_end=True,
        )
    )
    units = {
        new.replace("\0", ""): {
            "old": old.replace("\0", ""),
            "mods": mods,
        }
        for _table, old, new, mods in unit_entries
        if new.replace("\0", "")
    }
    _buff_version, buff_entries, _buff_consumed = (
        DOBJ.read_objects_bytes(
            buff,
            False,
            fname="war3map.w3h",
            with_end=True,
        )
    )
    buffs = {
        new.replace("\0", ""): old.replace("\0", "")
        for _table, old, new, _mods in buff_entries
        if new.replace("\0", "")
    }
    for ident in ("I103", "I105", "I106"):
        if ident not in items:
            raise SystemExit("artifact missing: " + ident)
    synthesis_item = items.get(SYNTHESIS.STONE_ITEM_ID)
    if synthesis_item is None or synthesis_item["old"] != "engs":
        raise SystemExit(
            "synthesis stone is missing or has the wrong base"
        )
    synthesis_item_fields = {
        m[0]: (
            m[4].decode("utf-8", "replace")
            if isinstance(m[4], bytes)
            else m[4]
        )
        for m in synthesis_item["mods"]
    }
    if (
        synthesis_item_fields.get("iabi")
        != SYNTHESIS.STONE_ABILITY_ID
        or synthesis_item_fields.get("icid")
        != SYNTHESIS.STONE_ABILITY_ID
        or synthesis_item_fields.get("iusa") != 1
        or synthesis_item_fields.get("iuse") != 0
        or synthesis_item_fields.get("iper") != 0
        or synthesis_item_fields.get("idro") != 1
        or synthesis_item_fields.get("idrp") != 0
        or synthesis_item_fields.get("ihtp") != 75
        or synthesis_item_fields.get("iico") != ICON_SECRET_STONE
        or synthesis_item_fields.get("utub") != SYNTHESIS_STONE_LORE
        or synthesis_item_fields.get("ides") != SYNTHESIS_STONE_LORE
    ):
        raise SystemExit("synthesis stone fields are incorrect")
    if SYNTHESIS.STONE_ABILITY_ID not in abilities:
        raise SystemExit("synthesis item ability is missing")
    talent_retrain = items.get(SYNTHESIS.TALENT_RETRAIN_ITEM_ID)
    if talent_retrain is None or talent_retrain["old"] != "tret":
        raise SystemExit(
            "talent retraining book is missing or has the wrong base"
        )
    talent_retrain_fields = {
        m[0]: (
            m[4].decode("utf-8", "replace")
            if isinstance(m[4], bytes)
            else m[4]
        )
        for m in talent_retrain["mods"]
    }
    if (
        talent_retrain_fields.get("iabi")
        != SYNTHESIS.TALENT_RETRAIN_ABILITY_ID
        or talent_retrain_fields.get("icid")
        != SYNTHESIS.TALENT_RETRAIN_ABILITY_ID
        or talent_retrain_fields.get("iusa") != 1
        or talent_retrain_fields.get("iuse") != 0
        or talent_retrain_fields.get("iper") != 0
        or talent_retrain_fields.get("idro") != 1
        or talent_retrain_fields.get("idrp") != 0
        or talent_retrain_fields.get("iico") != ICON_TALENT_RETRAIN
        or talent_retrain_fields.get("utub") != TALENT_RETRAIN_DESCRIPTION
        or talent_retrain_fields.get("ides") != TALENT_RETRAIN_DESCRIPTION
    ):
        raise SystemExit("talent retraining book fields are incorrect")
    if (
        SYNTHESIS.TALENT_RETRAIN_ABILITY_ID not in abilities
        or abilities[SYNTHESIS.TALENT_RETRAIN_ABILITY_ID][1] != "ANcl"
    ):
        raise SystemExit("talent retraining ability is missing")
    workshop_core = items.get(SYNTHESIS.WORKSHOP_CORE_ITEM_ID)
    if workshop_core is None or workshop_core["old"] != "engs":
        raise SystemExit("workshop deployment core is missing")
    workshop_core_fields = {
        m[0]: (
            m[4].decode("utf-8", "replace")
            if isinstance(m[4], bytes)
            else m[4]
        )
        for m in workshop_core["mods"]
    }
    if (
        workshop_core_fields.get("iabi")
        != SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID
        or workshop_core_fields.get("iusa") != 1
        or workshop_core_fields.get("iuse") != 0
        or workshop_core_fields.get("idro") != 1
        or workshop_core_fields.get("idrp") != 0
        or workshop_core_fields.get("iper") != 0
        or workshop_core_fields.get("ihtp") != 75
        or workshop_core_fields.get("iico") != ICON_WORKSHOP_CORE
        or workshop_core_fields.get("ipow") != 0
    ):
        raise SystemExit("workshop deployment core fields are incorrect")
    if SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID not in abilities:
        raise SystemExit("workshop menu open ability is missing")
    planner = units.get(SYNTHESIS.WORKSHOP_PLANNER_UNIT_ID)
    if planner is None or planner["old"] != "hpea":
        raise SystemExit("workshop planner unit is missing")
    planner_fields = {
        m[0]: (
            m[4].decode("utf-8", "replace")
            if isinstance(m[4], bytes)
            else m[4]
        )
        for m in planner["mods"]
    }
    if (
        planner_fields.get("ubui")
        != ",".join(SYNTHESIS.WORKSHOP_UNIT_IDS)
        or "Peon" not in str(planner_fields.get("utyp", "")).split(",")
        or "Avul" not in str(planner_fields.get("uabi", "")).split(",")
        or planner_fields.get("uico") != ICON_WORKSHOP_PLANNER
    ):
        raise SystemExit("workshop planner fields are incorrect")
    for spec in SYNTHESIS.WORKSHOP_SHOP_SPECS:
        shop = units.get(spec.unit_id)
        expected_base = SYNTHESIS.WORKSHOP_BASE_UNIT_ID
        if shop is None or shop["old"] != expected_base:
            raise SystemExit("workshop unit is missing: " + spec.unit_id)
        fields = {
            m[0]: (
                m[4].decode("utf-8", "replace")
                if isinstance(m[4], bytes)
                else m[4]
            )
            for m in shop["mods"]
        }
        if (
            fields.get("usei") != ",".join(spec.items)
            or fields.get("umdl") != spec.model
            or fields.get("uico") != spec.icon
            or fields.get("usca") != spec.model_scale
            or fields.get("uhpm") != spec.max_hp
            or str(fields.get("uabi", "")) != "Aneu,Apit"
            or "Mechanical" not in str(fields.get("utyp", "")).split(",")
            or "Avul" in str(fields.get("uabi", "")).split(",")
            or fields.get("upat")
            != spec.pathing_texture
            or fields.get("ucol")
            != spec.collision_size
            or fields.get("upar") != ""
            or fields.get("upap")
            != SYNTHESIS.WORKSHOP_PREVENT_PLACEMENT
            or fields.get("utub") != spec.description
        ):
            raise SystemExit(
                "workshop shop fields are incorrect: " + spec.unit_id
            )
        if "ussc" in fields:
            raise SystemExit(
                "workshop unit overrides Frostmourne selection scale: "
                + spec.unit_id
            )
        for unit_stock in ("usit", "usma", "usrg", "usst"):
            if unit_stock in fields:
                raise SystemExit(
                    "workshop unit overrides item stock: %s: %s"
                    % (unit_stock, spec.unit_id)
                )

    display_catalog: dict[str, tuple[str, str]] = {}
    for output_id in (
        *SYNTHESIS.PROGRESSION_FORMULA_OUTPUTS,
        *SYNTHESIS.ARTIFACT_FORMULA_OUTPUTS,
    ):
        display_id, display_name, _icon = (
            SYNTHESIS.FORMULA_DISPLAY_SPECS[output_id]
        )
        display_catalog[display_id] = (output_id, display_name)
    for (output_id, display_name, _icon_key), display_id in zip(
        SYNTHESIS.WING_OUTPUT_SPECS,
        SYNTHESIS.WORKSHOP_GALLERY_ITEM_IDS,
    ):
        display_catalog[display_id] = (output_id, display_name)
    active_recipes = SYNTHESIS.load_recipes()
    for display_id, (output_id, display_name) in display_catalog.items():
        if display_id not in items:
            raise SystemExit("display formula item missing: " + display_id)
        display_fields = {
            m[0]: (
                m[4].decode("utf-8", "replace")
                if isinstance(m[4], bytes)
                else m[4]
            )
            for m in items[display_id]["mods"]
        }
        expected_tooltip = SYNTHESIS.render_display_item_tooltip(
            active_recipes,
            output_id,
        )
        if (
            display_fields.get("iabi") != ""
            or display_fields.get("iusa") != 0
            or display_fields.get("iuse") != 0
            or display_fields.get("idro") != 0
            or display_fields.get("icla") != "Miscellaneous"
            or display_fields.get("unam") != display_name
            or display_fields.get("utip") != display_name
            or display_fields.get("utub") != expected_tooltip
            or display_fields.get("ides") != expected_tooltip
            or display_fields.get("isto") != 0
            or display_fields.get("isit") != 0
            or display_fields.get("istr") != 0
            or display_fields.get("isst") != 0
        ):
            raise SystemExit(
                "display formula item fields are incorrect: " + display_id
            )
    inciting_item = items.get(INCITING_TOTEM_ITEM_ID)
    if inciting_item is None or inciting_item["old"] != "eagt":
        raise SystemExit("inciting totem item is missing or has the wrong base")
    inciting_item_fields = {
        m[0]: (
            m[4].decode("utf-8", "replace")
            if isinstance(m[4], bytes)
            else m[4]
        )
        for m in inciting_item["mods"]
    }
    expected_inciting_iabi = (
        INCITING_SUMMON_ABILITY_ID + "," + INCITING_AURA_ID
    )
    if inciting_item_fields.get("iabi") != expected_inciting_iabi:
        raise SystemExit("inciting totem ability list is incorrect")
    if inciting_item_fields.get("icid") != INCITING_SUMMON_ABILITY_ID:
        raise SystemExit("inciting totem cooldown id is incorrect")
    if buffs.get(INCITING_AURA_BUFF_ID) != "BOae":
        raise SystemExit("inciting aura buff is missing or has the wrong base")
    if b"boolean TT_ARTIFACT_CONTRACT = true" not in script:
        raise SystemExit("artifact contract runtime switch is not enabled")
    if b"boolean TT_ITEM_SYNTHESIS = true" not in script:
        raise SystemExit("item synthesis runtime switch is not enabled")
    if b"set SYN_RECIPE_COUNT = 0" in script:
        raise SystemExit("item synthesis recipes were not compiled")
    for marker in (b"function SYN_OnWorkshopMenu",):
        if marker not in script:
            raise SystemExit(
                "workshop runtime marker missing: " + repr(marker)
            )
    for index in range(HERO_POOL_SIZE):
        for _mode in (False,):
            talent = talent_pool_id(index)
            backpack = backpack_pool_id(index)
            master = abilities.get(talent)
            if (
                master is None
                or master[0] != 1
                or master[1] != OPENER_ID
            ):
                raise SystemExit("talent master missing: " + talent)
            master_fields = {}
            for m in master[2]:
                value = (
                    m[4].decode("utf-8", "replace")
                    if isinstance(m[4], bytes)
                    else m[4]
                )
                master_fields[m[0]] = value
                master_fields[(m[0], m[2])] = value
            if master_fields.get("alev") != TIER_COUNT:
                raise SystemExit("wrong tier count: " + talent)
            for tier in range(TIER_COUNT):
                expected = ",".join(
                    tier_node_id(
                        tier,
                        choice,
                        artifact_contract=True,
                    )
                    for choice in range(3)
                )
                if master_fields.get(("aabi", tier + 1)) != expected:
                    raise SystemExit(
                        "tier mapping mismatch: %s tier %d"
                        % (talent, tier + 1)
                    )
            bag = items.get(backpack)
            if bag is None:
                raise SystemExit("hero backpack missing: " + backpack)
            bag_fields = {}
            for mod in bag["mods"]:
                field, _kind, _level, _column, value = mod[:5]
                if isinstance(value, bytes):
                    value = value.decode("utf-8", "replace")
                bag_fields[field] = value
            expected_iabi = "AIni,AEqu,ASde," + talent
            if bag_fields.get("iabi") != expected_iabi:
                raise SystemExit(
                    "backpack talent mismatch: %s" % backpack
                )
        if bag_fields.get("icid") != "AIni":
            raise SystemExit("backpack primary action mismatch: " + backpack)
        expected_bag_fields = {
            "unam": BACKPACK_NAME,
            "utip": "\u80cc\u5305",
            "utub": BACKPACK_TOOLTIP,
            "ides": BACKPACK_DESCRIPTION,
            "iico": ICON_BACKPACK,
            "icla": "Campaign",
            "ilev": 0,
            "igol": 0,
            "ihtp": 75,
            "iusa": 1,
            "idro": 0,
            "ipaw": 0,
        }
        for field, expected in expected_bag_fields.items():
            if bag_fields.get(field) != expected:
                raise SystemExit(
                    "%s.%s mismatch: %r != %r"
                    % (backpack, field, bag_fields.get(field), expected)
                )
    def talent_fields(ident: str) -> dict[object, object]:
        fields = {}
        for m in abilities[ident][2]:
            value = (
                m[4].decode("utf-8", "replace")
                if isinstance(m[4], bytes)
                else m[4]
            )
            fields[m[0]] = value
            fields[(m[0], m[2])] = value
        return fields

    def field_matches(actual: object, expected: object) -> bool:
        if isinstance(expected, float) and isinstance(actual, (int, float)):
            return abs(float(actual) - expected) < 0.0001
        return actual == expected

    expected_talents = {
        "T100": {
            "spb1": child_id(0) + "," + child_id(1),
            "atp1": "生生不息",
            "aub1": "最大生命 +200，生命恢复 +8/秒。",
            "aart": ICON_LIFE,
            "arar": ICON_LIFE,
        },
        "T101": {
            "spb1": child_id(2) + "," + child_id(3),
            "atp1": "灵泉不竭",
            "aub1": "最大魔法 +100，魔法恢复 +3/秒。",
            "aart": ICON_MANA,
            "arar": ICON_MANA,
        },
        "T102": {
            "spb1": ",".join(child_id(i) for i in range(4, 8)),
            "atp1": "阴阳调和",
            "aub1": (
                "最大生命 +100，最大魔法 +50，|n"
                "生命恢复 +4/秒，魔法恢复 +1.5/秒。"
            ),
            "aart": ICON_BALANCE,
            "arar": ICON_BALANCE,
        },
        "T103": {
            ("Isx1", 1): 0.35,
            "atp1": "疾风骤雨",
            "aub1": "攻击速度 +35%。",
        },
        "T104": {
            "old": "AIst",
            "alev": 1,
            "atp1": "万灵契约",
            "aub1": "召唤物获得最大生命 +600、攻击力 +30。",
            "aart": ICON_SUMMON_SEAL,
            "arar": ICON_SUMMON_SEAL,
        },
        "T105": {
            "spb1": child_id(8) + "," + child_id(9),
            "atp1": "身法兼备",
            "aub1": "攻击速度 +20%，移动速度 +40。",
            "aart": ICON_MOVEMENT,
            "arar": ICON_MOVEMENT,
        },
        "T106": {
            "old": "AIst",
            "alev": 1,
            "aart": ICON_CLEAVE,
            "arar": ICON_CLEAVE,
            "aub1": (
                "仅近战普通攻击生效。|n"
                "对主目标周围 350 范围敌人|n"
                "造成本次伤害的 20%。"
            ),
        },
        "T107": {
            "old": "AIst",
            "alev": 1,
            "aart": ICON_BREAKTHROUGH,
            "arar": ICON_BREAKTHROUGH,
            "aub1": (
                "连续攻击同一目标时，|n"
                "每层攻击速度 +7%，最多 5 层。|n"
                "满 5 层后的下一次同目标攻击|n"
                "触发 250 范围战争践踏，|n"
                "造成 90 点伤害并眩晕 1 秒，|n"
                "同时清空层数。|n"
                "切换目标或停手 3 秒会断连。"
            ),
        },
        "T108": {
            "old": "AIst",
            "alev": 1,
            "aart": ICON_INCINERATE,
            "arar": ICON_INCINERATE,
            "aub1": (
                "连续攻击同一目标时叠加燃灰，|n"
                "最多 5 层。|n"
                "每次攻击追加层数×6 点伤害。|n"
                "带燃灰效果的目标死亡时，|n"
                "对周围 250 范围造成 120 点伤害。|n"
                "切换目标或停手 4 秒会断连。"
            ),
        },
        "T109": {
            ("Icr1", 1): 0.2,
            "atp1": "心随意动",
            "aub1": "主动技能冷却时间 -20%。",
        },
        "T110": {
            ("Ime1", 1): 0.3,
            "atp1": "灵犀一点",
            "aub1": "主动技能魔法消耗 -30%。",
        },
        "T111": {
            ("Isa1", 1): 0.2,
            "atp1": "奥术澎湃",
            "aub1": "主动技能伤害 +20%。",
        },
        "T112": {
            "old": "AIst",
            "atp1": "金刚不坏",
            "aub1": "斗志 +15%，魔法抗性 +15%。",
        },
        "T113": {
            "old": "AIst",
            "atp1": "致命锋芒",
            "aub1": "普通攻击有 25% 概率造成 2 倍伤害。",
        },
        "T114": {
            "old": "AIst",
            "alev": 1,
            "atp1": "血契回响",
            "aub1": "攻击吸血 +20%，法术吸血 +15%。",
            "aart": ICON_VAMPIRIC,
            "arar": ICON_VAMPIRIC,
        },
        "T115": {
            "atp1": "魔神之握",
            "aub1": "获得神器：魔神之握。",
        },
        "T116": {
            "atp1": "邪刃契约",
            "aub1": "获得神器：埃辛诺斯战刃。",
        },
        "T117": {
            "atp1": "霜冠王座",
            "aub1": "获得神器：霜之哀伤。",
        },
    }
    for ident, expected in expected_talents.items():
        if ident not in abilities:
            raise SystemExit("talent node missing: " + ident)
        fields = talent_fields(ident)
        if "old" in expected:
            if abilities[ident][1] != expected["old"]:
                raise SystemExit(
                    "%s base mismatch: %r != %r"
                    % (
                        ident,
                        abilities[ident][1],
                        expected["old"],
                    )
                )
        for key, value in expected.items():
            if key == "old":
                continue
            if not field_matches(fields.get(key), value):
                raise SystemExit(
                    "%s field mismatch: %r != %r"
                    % (ident, fields.get(key), value)
                )
    for ident in ("T106", "T107", "T108"):
        marker = talent_fields(ident)
        for field in ("Istr", "Iagi", "Iint"):
            if not field_matches(marker.get((field, 1)), 0):
                raise SystemExit("%s %s is not zero" % (ident, field))
    for ident, base, field, value in (
        ("T212", "AOcr", "Ocr1", 25.0),
        ("T212", "AOcr", "Ocr2", 2.0),
        ("T213", "AIsr", "isr2", 0.15),
        ("T214", "AIlv", "Ilv1", 0.15),
        ("T215", "AIsc", "Ocr1", 20.0),
        ("T215", "AIsc", "Ixr2", 50.0),
        ("T210", "AIvx", "Ivam", 0.20),
        ("T211", "AIsv", "Isv1", 0.15),
    ):
        entry = abilities.get(ident)
        if entry is None or entry[1] != base:
            raise SystemExit(
                "%s is missing or is not based on %s" % (ident, base)
            )
        fields = talent_fields(ident)
        if not field_matches(fields.get((field, 1)), value):
            raise SystemExit(
                "%s.%s is not %s" % (ident, field, value)
            )
    speed_buff = abilities.get(BREAKTHROUGH_SPEED_ID)
    if speed_buff is None or speed_buff[1] != "AIsx":
        raise SystemExit("breakthrough speed ability missing")
    speed_fields = talent_fields(BREAKTHROUGH_SPEED_ID)
    for level in range(1, 7):
        if not field_matches(
            speed_fields.get(("Isx1", level)),
            (level - 1) * 0.07,
        ):
            raise SystemExit(
                "breakthrough speed mismatch at level %d" % level
            )
    stun = abilities.get(BREAKTHROUGH_STUN_ID)
    if stun is None or stun[1] != "AOws":
        raise SystemExit("breakthrough stun ability missing")
    stun_fields = talent_fields(BREAKTHROUGH_STUN_ID)
    for key, value in (
        (("aare", 1), 250.0),
        (("Wrs1", 1), 0.0),
        (("adur", 1), 1.0),
        (("ahdu", 1), 1.0),
    ):
        if not field_matches(stun_fields.get(key), value):
            raise SystemExit(
                "breakthrough stun mismatch: %r != %r"
                % (stun_fields.get(key), value)
            )
    status = abilities.get(BREAKTHROUGH_STATUS_ID)
    if status is None or status[1] != "AOae":
        raise SystemExit("breakthrough status aura missing")
    status_fields = talent_fields(BREAKTHROUGH_STATUS_ID)
    for level in range(1, 6):
        if status_fields.get(("abuf", level)) != BREAKTHROUGH_BUFF_IDS[0]:
            raise SystemExit(
                "breakthrough status buff mismatch at level %d" % level
            )
    if buffs.get(BREAKTHROUGH_BUFF_IDS[0]) != "BOae":
        raise SystemExit("breakthrough custom buff missing")
    for index, expected in (
        (0, ("Ilif", 1, 200)),
        (1, ("Ihpr", 1, 8)),
        (2, ("Iman", 1, 100)),
        (3, ("Imrp", 1, 3.0)),
        (4, ("Ilif", 1, 100)),
        (5, ("Iman", 1, 50)),
        (6, ("Ihpr", 1, 4)),
        (7, ("Imrp", 1, 1.5)),
        (8, ("Isx1", 1, 0.20)),
        (9, ("Imvb", 1, 40)),
        (10, ("Ivam", 1, 0.20)),
        (11, ("Isv1", 1, 0.15)),
    ):
        ident = child_id(index)
        fields = talent_fields(ident)
        field, level, value = expected
        if not field_matches(fields.get((field, level)), value):
            raise SystemExit(
                "%s field mismatch: %r != %r"
                % (
                    ident,
                    fields.get((field, level)),
                    value,
                )
            )
    avatar = abilities.get("W024")
    if avatar is None or avatar[1] != "AHav":
        raise SystemExit("Demon Wings avatar must use native AHav")
    avatar_fields = {}
    for m in avatar[2]:
        value = (
            m[4].decode("utf-8", "replace")
            if isinstance(m[4], bytes)
            else m[4]
        )
        avatar_fields[m[0]] = value
        avatar_fields[(m[0], m[2])] = value
    expected_avatar_buff = "BHav"
    if avatar_fields.get("abuf") != expected_avatar_buff:
        raise SystemExit("Demon Wings avatar buff mismatch")
    for field in ("Hav1", "Hav2", "Hav3", "Hav4"):
        if (field, 1) not in avatar_fields:
            raise SystemExit("Demon Wings avatar missing " + field)
    for field in ("Ncl1", "Ncl2", "Ncl6", "aord", "aani"):
        if field in avatar_fields:
            raise SystemExit("Demon Wings avatar still contains ANcl field " + field)
    expected_aura_buffs = {
        "W070": "BUau",
        "W071": "BUav",
        "W098": "BHab",
        "W076": "BOac",
        "W077": "BOae",
        "A101": "B641",
        INCITING_AURA_ID: INCITING_AURA_BUFF_ID,
    }
    brilliance = abilities.get("W073")
    if brilliance is None or brilliance[1] != "AIrm":
        raise SystemExit("brilliance aura must remain the AIrm recovery skill")
    if any(m[0] == "abuf" for m in brilliance[2]):
        raise SystemExit("brilliance aura must not carry the visual buff")
    for ident, expected_buff in expected_aura_buffs.items():
        entry = abilities.get(ident)
        if entry is None:
            raise SystemExit("aura ability missing: " + ident)
        actual_buff = next(
            (m[4] for m in entry[2] if m[0] == "abuf"),
            None,
        )
        if isinstance(actual_buff, bytes):
            actual_buff = actual_buff.decode("utf-8", "replace")
        if actual_buff != expected_buff:
            raise SystemExit(
                "%s buff mismatch: %r != %r"
                % (ident, actual_buff, expected_buff)
            )
    inciting_aura = abilities.get(INCITING_AURA_ID)
    if inciting_aura is None or inciting_aura[1] != "AIae":
        raise SystemExit("inciting aura is missing or has the wrong base")
    inciting_fields = {}
    for m in inciting_aura[2]:
        value = (
            m[4].decode("utf-8", "replace")
            if isinstance(m[4], bytes)
            else m[4]
        )
        inciting_fields[m[0]] = value
        inciting_fields[(m[0], m[2])] = value
    if "structure" not in str(inciting_fields.get("atar", "")):
        raise SystemExit("inciting aura does not target structures")
    if abs(float(inciting_fields.get("Oae1", -1.0))) > 0.000001:
        raise SystemExit("inciting aura movement speed bonus is not zero")
    if abs(float(inciting_fields.get("Oae2", -1.0)) - 0.5) > 0.000001:
        raise SystemExit("inciting aura attack speed bonus is not 50%")
    if abs(float(inciting_fields.get("aare", -1.0)) - 900.0) > 0.000001:
        raise SystemExit("inciting aura radius is not 900")
    excellent_aura = abilities.get(EXCELLENT_INCITING_AURA_ID)
    if excellent_aura is None or excellent_aura[1] != "AIae":
        raise SystemExit("excellent terminal aura is missing or has the wrong base")
    excellent_fields = {
        m[0]: m[4].decode("utf-8", "replace")
        if isinstance(m[4], bytes)
        else m[4]
        for m in excellent_aura[2]
    }
    if abs(float(excellent_fields.get("Oae2", -1.0)) - 1.0) > 0.000001:
        raise SystemExit("excellent terminal attack speed bonus is not 100%")
    if excellent_fields.get("abuf") != EXCELLENT_INCITING_AURA_BUFF_ID:
        raise SystemExit("excellent terminal aura has the wrong buff")
    excellent_summon = abilities.get(EXCELLENT_INCITING_SUMMON_ABILITY_ID)
    if excellent_summon is None or excellent_summon[1] != "AIsh":
        raise SystemExit("excellent robot summon is missing or has the wrong base")
    excellent_summon_fields = {
        m[0]: (
            m[4].decode("utf-8", "replace")
            if isinstance(m[4], bytes)
            else m[4]
        )
        for m in excellent_summon[2]
    }
    if str(excellent_summon_fields.get("Osf1")) != "hB0F":
        raise SystemExit("excellent robot summon has the wrong unit")
    if abs(float(excellent_summon_fields.get("adur", -1.0)) - 180.0) > 0.000001:
        raise SystemExit("excellent robot duration is not 180")
    if abs(float(excellent_summon_fields.get("acdn", -1.0)) - 20.0) > 0.000001:
        raise SystemExit("excellent robot cooldown is not 20")
    if EXCELLENT_INCITING_TOTEM_ITEM_ID not in items:
        raise SystemExit("excellent engineering terminal item is missing")
    if "I10C" in items:
        raise SystemExit("obsolete overload terminal item remains")
    base_backpack = items.get("B30B")
    if base_backpack is None:
        raise SystemExit("base B30B missing")
    base_iabi = next(
        m[4] for m in base_backpack["mods"] if m[0] == "iabi"
    )
    if not isinstance(base_iabi, str):
        base_iabi = base_iabi.decode("utf-8", "replace")
    if any(talent_pool_id(i) in base_iabi for i in range(HERO_POOL_SIZE)):
        raise SystemExit("base B30B still uses a shared talent tree")
    for ident in EQUIPMENT_IDS:
        if ident.encode("ascii") in unit_data:
            raise SystemExit(
                "equipment appears in a wild unit drop definition: " + ident
            )
    for marker in (
        b"call UnitAddAbility(u, 'T405')",
        b"function TT_IsTalentHero takes unit u returns boolean",
        b"GetPlayerController(p) == MAP_CONTROL_USER",
        b"function TT_EnsureBackpack takes unit u, integer heroIndex returns boolean",
        b"if not TT_EnsureBackpack(u, heroIndex) then",
        b"call TT_ResetNativeTalents(u)",
        b"function TT_TalentId takes integer heroIndex returns integer",
        b"function TT_BackpackId takes integer heroIndex returns integer",
        b"function TT_HideTalentBooks takes unit u returns nothing",
        b"function TT_AttributeTalentLevel takes integer statValue returns integer",
        b"function TT_SyncAttributeTalents takes unit u returns nothing",
        b"function TT_SyncTalentChildren takes unit u returns nothing",
        b"function TT_PrimaryAttributeCode takes unit u returns integer",
        b"function TT_SyncContractAttributeTalents takes unit u returns nothing",
        b"function TT_GrantIncitingTotem takes unit u returns nothing",
        b"function TT_SyncIncitingTotemTier takes unit u returns nothing",
        b"function TT_SyncEngineeringAuthorization takes unit u returns nothing",
        b"function TT_ReplaceIncitingTotemItem takes unit u, item oldItem, integer newId, integer container, integer slot returns nothing",
        b"function TT_SealedArtifactForPrimary takes unit u returns integer",
        b"call TT_SyncTalentPassive(u, 'T250', focused and primary == 1)",
        b"call TT_GrantArtifact(u, TT_SealedArtifactForPrimary(u))",
        b"if GetUnitAbilityLevel(u, 'T502') > 0 then",
        b"call TT_GrantIncitingTotem(u)",
        b"call TT_SyncIncitingTotemTier(u)",
        b"call TT_SyncEngineeringAuthorization(u)",
        b"call SetPlayerTechResearched(p, 'R0EV', 1)",
        b"if GetUnitAbilityLevel(u, 'T500') > 0 and GetUnitAbilityLevel(u, 'T503') > 0 then",
        b"call TT_GrantUnsealItem(u)",
        b"call UnitRemoveAbility(u, 'T482')",
        b"call TT_SyncTalentPassive(u, 'T210', vampiric)",
        b"call TT_SyncTalentPassive(u, 'T211', vampiric)",
        b"call TT_SyncTalentPassive(u, 'T212', critical)",
        b"call TT_SyncTalentPassive(u, 'T213', immortal)",
        b"call TT_SyncTalentPassive(u, 'T214', immortal)",
        b"call TT_SyncTalentPassive(u, 'T215', spellCritical)",
        b"return 350.0",
        b"return 90",
        b"attackDamage * 0.20",
        b"I2R(stacks * 6)",
        b"set damage = 120.0",
        b"function TT_ApplyCleaveTalent takes unit caster, unit victim, real attackDamage",
        b"function TT_ApplyBreakthroughTalent takes unit caster, unit victim returns nothing",
        b"function TT_ApplyIncinerateTalent takes unit caster, unit victim returns nothing",
        b"function TT_ExplodeIncinerateTalent takes unit caster, unit victim, integer heroIndex",
        b"function TT_OnAnyUnitDeath takes nothing returns nothing",
        b"call TriggerAddAction(TT_DEATH_TRIGGER, function TT_OnAnyUnitDeath)",
        b"set TT_FX_TABLE = InitHashtable()",
        b'"talentstats"',
        b"event=TALENT_ATTACK",
        b"event=BREAKTHROUGH_STOMP",
        b"event=INCINERATE_HIT",
        b"event=INCINERATE_EXPLODE",
        b"event=INCINERATE_EXPLODE_HIT",
        b"event=TALENT_STATS",
        b"event=TALENT_DAMAGE_EVENT",
        b"call TT_SyncAttributeTalents(u)",
        b"function TT_OnSummonSealEnter takes nothing returns nothing",
        b"TriggerRegisterEnterRectSimple(TT_SUMMON_SEAL_TRIGGER, GetPlayableMapRect())",
        b"call UnitAddAbility(u, 'T216')",
        b"call UnitAddAbility(u, 'T217')",
        b"if GetUnitAbilityLevel(u, 'T100') > 0 then",
        b"if GetUnitAbilityLevel(u, 'T101') > 0 then",
        b"if GetUnitAbilityLevel(u, 'T102') > 0 then",
        b"if GetUnitAbilityLevel(u, 'T105') > 0 then",
        b"if GetUnitAbilityLevel(u, 'T112') > 0 then",
        b"if GetUnitAbilityLevel(u, 'T113') > 0 then",
        b"if GetUnitAbilityLevel(u, 'T114') > 0 then",
        b"if GetUnitAbilityLevel(u, 'T210') > 0 then",
        b"if GetUnitAbilityLevel(u, 'T211') > 0 then",
        b"function TT_ResetTalents takes unit u returns nothing",
        b"function TT_TalentAbilityId takes integer abilityCode returns integer",
        b"function TT_TierSlot takes integer tier returns integer",
        b"function TT_TierNodeCode takes integer tier, integer choice returns integer",
        b"if tier == 1 then",
        b"return 2",
        b"elseif tier == 2 then",
        b"return 1",
        b"return 100 + TT_TierSlot(tier) * 3 + choice",
        b"call BlzResetUnitTalents(u)",
        b"function TT_ClearTalentMilestones takes unit u returns nothing",
        b"call TT_GrantEarnedPoints(u)",
        b"integer TT_MAX_LEVEL = 10",
        b"integer TT_CAMPAIGN_CHAPTER = 1",
        b"function TT_ClearTalentArtifact takes unit u returns nothing",
        b'"talentreset"',
        b"set it = UnitAddItemByIdSwapped(desiredId, u)",
        b"function TT_RegisterHeroCore takes unit u, boolean allowNew",
        b"function TT_EnsureHeroNow takes unit u",
        b"boolean TT_START_READY = false",
        b"function TT_MarkStartReady takes nothing returns nothing",
        b"event=START_READY",
        b"function TT_EligiblePointCount takes integer level returns integer",
        b"function TT_TrimMilestonesToCount takes unit u, integer count",
        b"function TT_ValidateTalentPoints takes unit u returns nothing",
        b"function TT_NotifyTalentDeficit takes unit u, integer missing, integer eligible",
        b"function TT_NotifyTalentExcess takes unit u, integer excess, integer eligible",
        b"call DisplayTextToPlayer(GetOwningPlayer(u), 0, 0",
        b"return TT_RegisterHeroCore(u, false)",
        b"TT_RegisterHeroCore(u, true)",
        b"if heroIndex < 0 or GetUnitAbilityLevel(u, 'T405') == 0 then",
        b"call TT_EnsureHeroNow(u)",
        b"if not TT_START_READY then",
        b"HERO_WAIT_BACKPACK",
        b"POINT_RECONCILE_EXCESS",
        b"POINT_RECONCILE_DEFICIT",
        b"POINT_RECONCILE_OK",
        b"TALENT_INFER_AWARDED",
        b"function TT_CaptureTalentState takes unit u returns nothing",
        b"function TT_ActualSelectionText takes unit u returns string",
        b"function TT_RestoreTalentState takes unit u returns nothing",
        b"function TT_EarnedTalentPoints takes unit u returns integer",
        b"function TT_SyncAwardedFromMarkers takes unit u returns integer",
        b"function TT_IsAwarded takes integer heroIndex, integer index returns boolean",
        b"function TT_CampaignCaptureTalentForStore takes unit u",
        b"function TT_CampaignNormalizeUnitForStore takes unit u returns nothing",
        b"function TT_CampaignStoreTalentSnapshot takes unit u, gamecache cache",
        b"function TT_CampaignRestoreTalentSnapshot takes unit u, gamecache cache",
        b"function TT_OnTalentUiRebuildTimer takes nothing returns nothing",
        b"function TT_ScheduleTalentUiRebuild takes unit u, integer heroIndex",
        b"CAMPAIGN_NATIVE_NORMALIZE",
        b"CAMPAIGN_PRESTORE_TALENT_CAPTURED",
        b"CAMPAIGN_TALENT_SNAPSHOT_STORE",
        b"CAMPAIGN_TALENT_SNAPSHOT_RESTORE",
        b"CAMPAIGN_TALENT_SNAPSHOT_MISSING",
        b"TALENT_UI_REFRESH",
        b"function TT_CampaignAuditAbilities takes unit u, string phase returns nothing",
        b"function TT_CampaignAuditStore takes unit u, gamecache cache",
        b"function TT_CampaignAuditRestoreProbe takes gamecache cache",
        b"function TT_CampaignAuditSave takes gamecache cache",
        b"function TT_RegisteredHeroIndex takes unit u returns integer",
        b"function TT_OnPointTimer takes nothing returns nothing",
        b"integer array TT_PENDING_POINTS",
        b"integer array TT_POINT_LEVEL_SEEN",
        b"real array TT_POINT_LEVEL_SINCE",
        b"integer array TT_UNSPENT_POINTS",
        b"integer array TT_SELECTED_TIER_COUNT",
        b"function TT_HideSelectedTalentAbilities",
        b"TT_REPLACEMENT_WAS_SELECTED",
        b"boolean array TT_POINT_WAIT_CLEANUP",
        b"integer array TT_POINT_WAIT_TICKS",
        b"boolean array TT_POINT_USE_ACCEPTED",
        b"boolean array TT_POINT_GRANT_FAILED",
        b"integer array TT_POINT_GRANT_FAILED_LEVEL",
        b"CAMPAIGN_STORE_AUDIT",
        b"CAMPAIGN_STORE_ABILITY",
        b"CAMPAIGN_RESTORE_PROBE",
        b"CAMPAIGN_CACHE_SAVE",
        b"CAMPAIGN_SAVE_RECHECK",
        b"CAMPAIGN_EXPECTED_CHECK",
        b"CAMPAIGN_STORE_ITEM",
        b"string TT_LOG_FILE = \"ALAS-TalentLog.txt\"",
        b"START_READY",
        b"POINT_ITEM_ISSUED",
        b"POINT_LEVEL_WAIT",
        b"POINT_GRANT_COMMITTED",
        b"event=POINT_GRANT_BLOCKED",
        b"UnitUseItem(u, it)",
        b"call TT_StartPointTimer()",
        b"call UnitRemoveAbility(u, talentId)",
        b"call GroupEnumUnitsSelected(g, p, null)",
        b"function TT_LogFlush takes nothing returns nothing",
        b"PreloadGenEnd(TT_LOG_FILE)",
        b'"talentlog"',
        b"call UnitMakeAbilityPermanent(u, true, talentId)",
        b"EVENT_PLAYER_HERO_REVIVE_FINISH",
        b"EVENT_PLAYER_HERO_SKILL",
        b"EVENT_PLAYER_UNIT_DAMAGED",
        b"TT_SyncArtifacts",
    ):
        if marker not in script:
            raise SystemExit("script marker missing: %r" % marker)
    for forbidden in (
        b"damage * 0.85",
        b"event=TALENT_SPELL_CRIT",
        b"GetEventDamage() * 1.50",
        b"function TT_ApplyActiveCooldownTalent takes",
        b"TT_COOLDOWN_ECHO_HT",
    ):
        if forbidden in script:
            raise SystemExit(
                "legacy scripted talent effect remains: %r" % forbidden
            )
    if b"damage * 0.60" in script:
        raise SystemExit("legacy 40% talent damage reduction remains")
    if b'"talentpoints"' in script:
        raise SystemExit("legacy talent point command still registered")
    if b"call UnitAddItemByIdSwapped('B30B', u)" in script:
        raise SystemExit("source backpack autogrant still active")
    if b"CreateItem(TT_BackpackId(heroIndex)" in script:
        raise SystemExit("talent backpack still uses detached item creation")
    if b"TT_TalentAbilityId(100 + tier * 3 +" in script:
        raise SystemExit("talent tier mapping still assumes physical order")
    for forbidden in (
        b"function TT_CampaignStore takes",
        b"function TT_CampaignRestore takes",
        b"TT_CAMPAIGN_STATE_PENDING",
        b"TT_CAMPAIGN_RESTORE_UNITS",
        b"TT_RESTORE_TABLE",
        b'"ALAS_TALENT",',
        b"CAMPAIGN_FALLBACK_RESTORE",
    ):
        if forbidden in script:
            raise SystemExit(
                "legacy campaign state marker remains: %r" % forbidden
            )
    print(
        "verified 64 six-tier talent trees, "
        "per-hero backpack owners, and ALAS artifacts"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--work", type=Path, default=DEFAULT_WORK)
    parser.add_argument("--object-source", type=Path, default=OBJECT_TEMPLATE)
    args = parser.parse_args()
    source = args.source.resolve()
    output = args.output.resolve()
    work = args.work.resolve()
    object_source = args.object_source.resolve()
    if not source.is_file():
        raise SystemExit("source missing")
    if not object_source.is_file():
        raise SystemExit("object source missing")
    if output.exists():
        raise SystemExit("output exists")
    if work.exists() and any(work.iterdir()):
        raise SystemExit("work is not empty")
    SYNTHESIS.load_recipes()
    work.mkdir(parents=True, exist_ok=True)
    talent_ability = work / "talent.w3a"
    talent_item = work / "talent.w3t"
    talent_buff = work / "talent.w3h"
    talent_unit = work / "talent.w3u"
    write_talent_objects(
        talent_ability,
        talent_item,
        talent_buff,
        melee_hero_talents=True,
        agility_talent_tree=True,
        artifact_contract=True,
        item_synthesis=True,
        unit_path=talent_unit,
    )
    run_full_port(
        source,
        output,
        work / "full",
        talent_ability,
        talent_item,
        talent_buff,
        talent_unit,
        object_source,
    )
    verify(output)
    print("output:", output)
    print("bytes:", output.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
