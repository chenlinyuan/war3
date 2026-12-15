# -*- coding: utf-8 -*-
"""Generate the Lost Temple Frostmourne item and ability object data."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import objparse as O


ITEM_ID = "I105"
SPELL_ID = "A105"
SPEED_ID = "A106"
FROST_ID = "A107"
ATTACK_ID = "A108"
REGEN_ID = "A109"
ICON = r"ReplaceableTextures\CommandButtons\BTNFrostMourne.blp"
SPELL_ICON = r"ReplaceableTextures\CommandButtons\BTNBreathOfFrost.blp"


def item_entry():
    name = "|cffff8c00霜之哀伤|r"
    lore = (
        "巫妖王的低语。|n"
        "这是一柄萦绕着哀伤的长剑，|n"
        "它会窃取你的灵魂。"
    )
    ubertip = (
        "|cffff8c00神器|r|n|n"
        "攻击力 +30。|n"
        "攻击速度 +50%。|n"
        "魔法恢复 +100%。|n"
        "|cff5ddf26霜冻新星：普通攻击有 30% 概率触发。|n"
        "对 250 范围内敌人造成 100 点伤害。|n"
        "主目标额外受到 50 点伤害并减速 4 秒。|r|n"
        "|cff5ddf26噬魂：击杀普通敌人有 5% 概率永久 +1 力量。|n"
        "击杀英雄时为 50%。|r|n"
        "|cff66ccff装备后获得技能：冰封践踏（D）。|r|n|n"
        + lore
    )
    entry = {
        "old": "gcel",
        "new": ITEM_ID,
        "mods": [
            ["unam", O.T_STRING, 0, 0, name],
            ["utip", O.T_STRING, 0, 0, "霜之哀伤"],
            ["utub", O.T_STRING, 0, 0, ubertip],
            ["ides", O.T_STRING, 0, 0, (
                "攻击力 +30。|n"
                "攻击速度 +50%。|n"
                "魔法恢复 +100%。|n"
                "|cff5ddf26霜冻新星：普通攻击有 30% 概率触发。|n"
                "对 250 范围内敌人造成 100 点伤害。|n"
                "主目标额外受到 50 点伤害并减速 4 秒。|r|n"
                "|cff5ddf26噬魂：击杀普通敌人有 5% 概率永久 +1 力量。|n"
                "击杀英雄时为 50%。|r|n"
                "|cff66ccff装备后获得技能：冰封践踏（D）。|r|n|n"
                + lore
            )],
            ["iico", O.T_STRING, 0, 0, ICON],
            ["icla", O.T_STRING, 0, 0, "Artifact"],
            ["ilev", O.T_INT, 0, 0, 8],
            ["igol", O.T_INT, 0, 0, 1000],
            ["iabi", O.T_STRING, 0, 0,
             ",".join((SPEED_ID, ATTACK_ID, REGEN_ID))],
            ["iusa", O.T_INT, 0, 0, 0],
            ["idro", O.T_INT, 0, 0, 1],
            ["ipaw", O.T_INT, 0, 0, 0],
            ["ifil", O.T_STRING, 0, 0,
             r"war3campImported\Frostmourne.mdx"],
        ],
    }
    return entry


def spell_entry():
    tip = "冰封践踏"
    ubertip = (
        "对 750 范围内敌人造成 100 + 4×力量 的伤害，|n"
        "越靠近中心效果越强。|n"
        "核心 0～300：冰冻 6 秒。|n"
        "同时附加冰缓 60%，共持续 9 秒。|n"
        "伤害 100%。|n"
        "中环 300～550：冰冻 4 秒。|n"
        "同时附加冰缓 40%，共持续 6 秒。|n"
        "伤害 70%。|n"
        "外环 550～750：冰冻 2 秒。|n"
        "同时附加冰缓 20%，共持续 3 秒。|n"
        "伤害 40%。|n"
        "建筑只承受冰冻。|n"
        "空中单位不冰冻，但仍受伤害和减速。|n"
        "魔法免疫单位会被冻结，但不会受到伤害。|n"
        "|cff9d5cff消耗当前生命 20%，不会致死。|r"
    )
    return {
        "old": "AOws",
        "new": SPELL_ID,
        "mods": [
            ["anam", O.T_STRING, 0, 0, "冰封践踏"],
            ["aart", O.T_STRING, 0, 0, SPELL_ICON],
            ["arar", O.T_STRING, 0, 0, SPELL_ICON],
            ["aret", O.T_STRING, 0, 0, tip],
            ["arhk", O.T_STRING, 0, 0, "D"],
            ["ahky", O.T_STRING, 0, 0, "D"],
            ["aani", O.T_STRING, 0, 0, "stand"],
            ["aord", O.T_STRING, 0, 0, "froststomp"],
            ["atp1", O.T_STRING, 1, 0, tip],
            ["aub1", O.T_STRING, 1, 0, ubertip],
            ["alev", O.T_INT, 0, 0, 1],
            ["aite", O.T_INT, 0, 0, 0],
            ["aher", O.T_INT, 0, 0, 0],
            ["atar", O.T_STRING, 1, 0, "air,ground,enemy,neutral,vulnerable"],
            ["aare", O.T_UNREAL, 1, 0, 250.0],
            ["Wrs1", O.T_UNREAL, 1, 1, 0.0],
            ["adur", O.T_UNREAL, 1, 0, 0.0],
            ["ahdu", O.T_UNREAL, 1, 0, 0.0],
            ["abuf", O.T_STRING, 1, 0, ""],
            ["acdn", O.T_UNREAL, 1, 0, 10.0],
            ["amcs", O.T_INT, 1, 0, 100],
            ["acat", O.T_STRING, 0, 0, ""],
            ["arpx", O.T_INT, 0, 0, 2],
            ["aubx", O.T_INT, 0, 0, 1],
            ["abpx", O.T_INT, 0, 0, 2],
            ["abpy", O.T_INT, 0, 0, 1],
        ],
    }


def speed_entry():
    return {
        "old": "AIsx",
        "new": SPEED_ID,
        "mods": [
            ["anam", O.T_STRING, 0, 0, "霜之哀伤·攻击速度"],
            ["alev", O.T_INT, 0, 0, 1],
            ["Isx1", O.T_UNREAL, 1, 1, 0.50],
        ],
    }


def frost_entry():
    return {
        "old": "AIob",
        "new": FROST_ID,
        "mods": [
            ["anam", O.T_STRING, 0, 0, "霜冻攻击"],
            ["alev", O.T_INT, 0, 0, 1],
            ["aite", O.T_INT, 0, 0, 1],
            ["aher", O.T_INT, 0, 0, 0],
            ["Idam", O.T_UNREAL, 1, 1, 0.0],
            ["adur", O.T_UNREAL, 1, 0, 0.1],
            ["ahdu", O.T_UNREAL, 1, 0, 0.1],
        ],
    }


def attack_entry():
    return {
        "old": "AIat",
        "new": ATTACK_ID,
        "mods": [
            ["anam", O.T_STRING, 0, 0, "霜之哀伤·攻击力"],
            ["aart", O.T_STRING, 0, 0, ICON],
            ["arar", O.T_STRING, 0, 0, ICON],
            ["alev", O.T_INT, 0, 0, 1],
            ["aite", O.T_INT, 0, 0, 1],
            ["aher", O.T_INT, 0, 0, 0],
            ["Iatt", O.T_INT, 1, 1, 30],
        ],
    }


def regen_entry():
    return {
        "old": "AIrm",
        "new": REGEN_ID,
        "mods": [
            ["anam", O.T_STRING, 0, 0, "霜之哀伤·魔法恢复"],
            ["aart", O.T_STRING, 0, 0, ICON],
            ["arar", O.T_STRING, 0, 0, ICON],
            ["alev", O.T_INT, 0, 0, 1],
            ["aite", O.T_INT, 0, 0, 1],
            ["aher", O.T_INT, 0, 0, 0],
            ["Imrp", O.T_UNREAL, 1, 1, 1.0],
        ],
    }


def merge_object(source, extra, out, ext):
    version, original, custom = O.read_file(source)
    for entry in extra:
        if any(old["new"] == entry["new"] for old in custom):
            raise SystemExit("object id already exists in %s: %s" % (source, entry["new"]))
        custom.append(entry)
    O.write_file(out, version, original, custom)
    print("%s -> %s (%d custom entries)" % (source, out, len(custom)))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: gen_frostmourne_lt.py WORK_DIR OUT_DIR")
    work, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    merge_object(os.path.join(work, "war3map.w3t"), [item_entry()],
                 os.path.join(out, "war3map.w3t"), "w3t")
    merge_object(os.path.join(work, "war3map.w3a"),
                 [spell_entry(), speed_entry(), frost_entry(),
                  attack_entry(), regen_entry()],
                 os.path.join(out, "war3map.w3a"), "w3a")
    return 0


if __name__ == "__main__":
    sys.exit(main())
