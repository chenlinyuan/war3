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
    lore = "巫妖王的低语。这是一柄萦绕着哀伤的长剑，它会窃取你的灵魂。"
    ubertip = (
        "|cffff8c00神器|r|n|n"
        "攻击力+30，攻击速度+50%，魔法恢复+100%。|n"
        "|cff5ddf26霜冻新星：普通攻击有30%概率触发，"
        "攻击英雄时为45%，暴击时为45%；"
        "对250范围内敌人造成100+力量×2点伤害，"
        "主目标额外受到50点伤害并减速4秒。|r|n"
        "|cff5ddf26噬魂：击杀普通敌人有5%概率永久+1力量；"
        "击杀英雄时为50%。|r|n"
        "|n"
        + "|cffffcc00" + lore + "|r"
    )
    entry = {
        "old": "gcel",
        "new": ITEM_ID,
        "mods": [
            ["unam", O.T_STRING, 0, 0, name],
            ["utip", O.T_STRING, 0, 0, "霜之哀伤"],
            ["utub", O.T_STRING, 0, 0, ubertip],
            ["ides", O.T_STRING, 0, 0, ubertip],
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
        "消耗当前生命20%，不会致死。"
        "对750范围内敌人造成100+4×力量的伤害，越靠近中心效果越强。"
        "核心0～300：冰冻6秒，同时附加冰缓60%，共持续9秒，伤害100%。"
        "中环300～550：冰冻4秒，同时附加冰缓40%，共持续6秒，伤害70%。"
        "外环550～750：冰冻2秒，同时附加冰缓20%，共持续3秒，伤害40%。"
        "建筑只承受冰冻。空中单位不冰冻，但仍受伤害和减速。"
        "魔法免疫单位会被冻结，但不会受到伤害。"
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
