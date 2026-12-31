from __future__ import annotations

import importlib
import os
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from paths import DOCTOR, HEROES, INJECTOR, ROOT, SCRIPTS

if str(INJECTOR) not in sys.path:
    sys.path.insert(0, str(INJECTOR))
if str(DOCTOR) not in sys.path:
    sys.path.insert(0, str(DOCTOR))
if str(ROOT / "tools" / "alas-offline") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools" / "alas-offline"))
os.environ.setdefault("WINGS_CONFIG", "wings_config_forsaken_301")

import build_engineering_terminal as ENGINEERING  # noqa: E402
import build_losttemple_talent_tree as TALENT  # noqa: E402
import classic_shops as SHOPS  # noqa: E402
import gen_w3h  # noqa: E402
import gen_w3u  # noqa: E402
import gen_wing  # noqa: E402
import gen_wing_item  # noqa: E402
import hand_data  # noqa: E402
import merge_w3obj  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402
import port_wings as WINGS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as OBJECTS  # noqa: E402
from doctor.data.objects import GameBase  # noqa: E402


WING_CONFIG_NAME = "wings_config_forsaken_301"
CFG = importlib.import_module(WING_CONFIG_NAME)

WING_ITEMS = ("I100", "I101", "I102", "I104")
HAND_ITEM = "I103"
FROST_ITEM = "I105"
WARGLAIVE_ITEM = "I106"
TERMINAL_ITEM = "I10B"
EXCELLENT_TERMINAL_ITEM = "I10D"

FROST_ABILITIES = (
    "A105",
    "A108",
    "A109",
    "A170",
)
TERMINAL_ABILITIES = (
    "A1B0",
    "A1B3",
    "A1B9",
    "A1BA",
)
TALENT_TERMINAL_ABILITIES = ("A1B0", "A1B9", "A1BA")
TERMINAL_BUFFS = ("B64E", "B650")

FROST_ITEM_ABILITIES = "A105,A108,A109"
HAND_ITEM_ABILITIES = "A100,A101,A102,W091"
WARGLAIVE_ITEM_ABILITIES = "A113,A110,A111"
WARGLAIVE_STUN_ABILITY = "A11A"
WARGLAIVE_HUNTING_STUN_ABILITIES = (
    "A1C3",
    "A1C4",
    "A1C5",
    "A1C6",
)
WARGLAIVE_TRUE_MAN_BOOK = "A1C0"
WARGLAIVE_TRUE_MAN_SPEED = "A1C1"
WARGLAIVE_TRUE_MAN_IMMUNITY = "A1C2"
WARGLAIVE_TRUE_MAN_BUFF = "B660"
WARGLAIVE_STUN_DUMMY = "n100"
WARGLAIVE_CHARGE_EFFECT = (
    r"war3campImported\ChargerWindCasterArt.mdx"
)
WARGLAIVE_CHARGE_EFFECT_ASSETS = (
    ("ChargerWindCasterArt.mdx", WARGLAIVE_CHARGE_EFFECT),
)
WARGLAIVE_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNDemonicWarglaives.blp"
)
TRUE_MAN_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNAvatarOn.blp"
)
WARGLAIVE_CHARGE_DESCRIPTION = (
    "向目标方向雷霆冲锋，自动绕开悬崖、深水和建筑，按破树设置处理路径上的树木，"
    "对沿途命中的敌人造成3×敏捷的伤害并眩晕5秒，"
    "每个敌人每次冲锋只眩晕一次。"
    "冲锋距离为200+敏捷×10，最低600，最高1200。"
    "每命中1个不同敌人，攻击力+15，最多20层，持续7秒。"
    "冲锋结束后获得3秒真男人：攻击速度+200%，法术免疫。"
)

FROST_ICON = r"ReplaceableTextures\CommandButtons\BTNFrostMourne.blp"
FROST_ACTIVE_ICON = (
    r"ReplaceableTextures\CommandButtons\BTNBreathOfFrost.blp"
)
FROST_MODEL = r"war3campImported\Frostmourne.mdx"
ICE_STOMP_MODEL = r"war3campImported\IceStompRaised.mdx"

RUNTIME_MARKER = b"// ALAS_CLASSIC_ARTIFACTS_V1"


def _find_game_root() -> Path:
    candidates = []
    for variable in ("WC3_GAME", "WC3_GAME_ROOT"):
        value = os.environ.get(variable)
        if value:
            candidates.append(Path(value))
    candidates.extend(
        (
            Path(r"H:\Games\Warcraft III"),
            Path(r"H:\Games\Warcraft III Reforged"),
            Path(r"C:\Program Files (x86)\Warcraft III"),
            Path(r"C:\Program Files\Warcraft III"),
        )
    )
    for candidate in candidates:
        for root in (candidate, candidate.parent):
            if (
                (root / ".build.info").is_file()
                and (root / "Data" / "data").is_dir()
            ):
                return root.resolve()
    raise RuntimeError(
        "找不到 War3 CASC 根目录；请设置 WC3_GAME，"
        "目录需包含 .build.info 和 Data\\data。"
    )


@dataclass(frozen=True)
class ClassicBundle:
    object_files: dict[str, Path]
    script_dir: Path
    shop_script_dir: Path | None
    assets: tuple[tuple[Path, str], ...]
    item_names: dict[str, tuple[str, ...]]
    skill_names: dict[str, str]
    standalone_warglaive_skill: bool = False


def _mod(
    field_id: str,
    value_type: int,
    value: str | int | float,
    *,
    level: int = 0,
    column: int = 0,
) -> tuple[str, int, int, int, str | int | float, bytes]:
    encoded = value.encode("utf-8") if isinstance(value, str) else value
    return (field_id, value_type, level, column, encoded, b"\0\0\0\0")


def _string(
    field_id: str,
    value: str,
    *,
    level: int = 0,
    column: int = 0,
) -> tuple:
    return _mod(field_id, 3, value, level=level, column=column)


def _integer(
    field_id: str,
    value: int,
    *,
    level: int = 0,
    column: int = 0,
) -> tuple:
    return _mod(field_id, 0, value, level=level, column=column)


def _real(
    field_id: str,
    value: float,
    *,
    level: int = 0,
    column: int = 0,
) -> tuple:
    return _mod(field_id, 2, value, level=level, column=column)


def _write_entries(
    path: Path,
    extension: str,
    entries: list[tuple],
    *,
    version: int = 2,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        OBJECTS.write_objects_bytes(
            version,
            entries,
            extension in ("w3a", "w3q"),
        )
    )


def _replace_fields(
    path: Path,
    extension: str,
    ident: str,
    mods: list[tuple],
) -> None:
    version, entries = ITEM.read_objects_from_path(path, extension)
    output = []
    found = False
    with_levels = extension in ("w3a", "w3q")
    for table, old, new, existing in entries:
        if new.replace("\0", "") != ident:
            output.append((table, old, new, existing))
            continue
        found = True
        keys = {
            (mod[0], mod[2] if len(mod) > 2 else 0,
             mod[3] if len(mod) > 3 else 0)
            for mod in mods
        }
        kept = [
            mod for mod in existing
            if (
                mod[0],
                mod[2] if with_levels else 0,
                mod[3] if with_levels else 0,
            ) not in keys
        ]
        output.append((table, old, new, tuple(kept + mods)))
    if not found:
        raise RuntimeError(
            "%s object not found in %s: %s"
            % (extension, path, ident)
        )
    _write_entries(path, extension, output, version=version)


def _set_base(path: Path, extension: str, ident: str, base: str) -> None:
    version, entries = ITEM.read_objects_from_path(path, extension)
    output = []
    found = False
    for table, old, new, mods in entries:
        if new.replace("\0", "") == ident:
            old = base
            found = True
        output.append((table, old, new, mods))
    if not found:
        raise RuntimeError("object not found: " + ident)
    _write_entries(path, extension, output, version=version)


def _entry_names(path: Path, extension: str) -> dict[str, str]:
    result = {}
    _version, entries = ITEM.read_objects_from_path(path, extension)
    for _table, _old, new, mods in entries:
        ident = new.replace("\0", "")
        if not ident:
            continue
        preferred = ("unam",) if extension == "w3t" else ("anam", "unam")
        for field in preferred:
            values = ITEM.field_values(mods, field)
            if values and values[-1]:
                result[ident] = ITEM.clean_name(values[-1])
                break
    return result


def _patch_wing_objects(w3a: Path, w3t: Path) -> None:
    blink_fields = [
        _string("anam", "闪烁"),
        _string("atp1", "闪烁", level=1),
        _string(
            "aub1",
            "瞬间移动到指定地点，最远1300。",
            level=1,
        ),
        _string("aart", r"ReplaceableTextures\CommandButtons\BTNBootsOfSpeed.blp"),
        _string("arar", r"ReplaceableTextures\CommandButtons\BTNBootsOfSpeed.blp"),
        _integer("aite", 1),
        _integer("aher", 0),
        _integer("alev", 1),
        _real("Ebl1", 1300.0, level=1, column=1),
        _real("acdn", 12.0, level=1),
        _integer("amcs", 0, level=1),
    ]
    _set_base(w3a, "w3a", "W024", "AIbk")
    _replace_fields(w3a, "w3a", "W024", blink_fields)

    demon_tooltip = (
        "|cffff8c00神器|r|n|n"
        "移动速度+100。|n"
        "|cff5ddf26致命一击：35%概率造成3倍伤害。|r|n"
        "|cff5ddf26命令光环：700范围内友军攻击力+50%。|r|n"
        "|cff5ddf26耐久光环：700范围内友军攻击速度+40%。|r|n"
        "|cff66ccff主动·闪烁：瞬间移动到最远1300的位置。|r|n|n"
        "|cffffcc00恶魔以阴影为翼，瞬息之间越过战场。|r"
    )
    _replace_fields(
        w3t,
        "w3t",
        "I102",
        [
            _string("utub", demon_tooltip),
            _string("ides", demon_tooltip),
        ],
    )


def _patch_hand_objects(
    hand_w3a: Path,
    wing_w3a: Path,
    w3t: Path,
) -> None:
    _replace_fields(
        w3t,
        "w3t",
        HAND_ITEM,
        [
            _string("unam", "|cffff8c00魔神之握|r"),
            _string("utip", "魔神之握"),
            _string("iabi", HAND_ITEM_ABILITIES),
            _string("icid", "A100"),
            _string("ihot", "F"),
            _integer("iusa", 1),
        ],
    )
    _replace_fields(
        wing_w3a,
        "w3a",
        "A100",
        [
            _integer("aite", 1),
            _integer("aher", 0),
            _string("ahky", "F"),
        ],
    )
    for ident in ("A101", "A102"):
        _replace_fields(
            hand_w3a,
            "w3a",
            ident,
            [_integer("aite", 1)],
        )
    _replace_fields(
        wing_w3a,
        "w3a",
        "W091",
        [_integer("aite", 1)],
    )


def _build_frostmourne(work: Path) -> tuple[Path, Path]:
    item_path = work / "frostmourne.w3t"
    ability_path = work / "frostmourne.w3a"

    item = (
        1,
        "gcel",
        FROST_ITEM,
        (
            _string("unam", "|cffff8c00霜之哀伤|r"),
            _string("utip", "霜之哀伤"),
            _string(
                "utub",
                "|cffff8c00神器|r|n|n"
                "攻击力 +30|n"
                "魔法回复 +100%|n"
                "|cff5ddf26霜冻新星：普通攻击 15% 概率触发。|r|n"
                "|cff5ddf26噬魂：普通击杀 5%、英雄击杀 50% 概率永久 "
                "力量 +1。|r|n"
                "|cff66ccff主动·冰封践踏：250 范围，"
                "100 + 力量×4 伤害并冰冻；冷却 10 秒，耗魔 100。|r",
            ),
            _string(
                "ides",
                "霜之哀伤：+30 攻击、+100% 魔法回复。"
                "攻击有霜冻新星，击杀可增长力量。",
            ),
            _string("iico", FROST_ICON),
            _string("icla", "Artifact"),
            _integer("ilev", 8),
            _integer("igol", 0),
            _integer("ipaw", 0),
            _integer("idro", 1),
            _integer("iusa", 1),
            _string("ihot", "D"),
            _string("iabi", FROST_ITEM_ABILITIES),
            _string("icid", "A105"),
            _string("ifil", FROST_MODEL),
        ),
    )

    abilities = [
        (
            1,
            "AOws",
            "A105",
            (
                _string("anam", "冰封践踏"),
                _string("atp1", "冰封践踏", level=1),
                _string(
                    "aub1",
                    "对周围敌人造成 100 + 力量×4 伤害；"
                    "普通单位冰冻 5 秒，英雄冰冻 3 秒。",
                    level=1,
                ),
                _string("aart", FROST_ACTIVE_ICON),
                _string("arar", FROST_ACTIVE_ICON),
                _string("ahky", "D"),
                _string("aani", "stand"),
                _integer("aite", 1),
                _integer("aher", 0),
                _integer("alev", 1),
                _real("aare", 250.0, level=1),
                _real("Wrs1", 0.0, level=1, column=1),
                _real("adur", 0.0, level=1),
                _real("ahdu", 0.0, level=1),
                _real("acdn", 10.0, level=1),
                _integer("amcs", 100, level=1),
                _string("acat", ""),
            ),
        ),
        (
            1,
            "AIat",
            "A108",
            (
                _string("anam", "霜之哀伤·攻击力"),
                _integer("alev", 1),
                _integer("aite", 1),
                _integer("aher", 0),
                _integer("Iatt", 30, level=1, column=1),
            ),
        ),
        (
            1,
            "AIrm",
            "A109",
            (
                _string("anam", "霜之哀伤·魔法回复"),
                _integer("alev", 1),
                _integer("aite", 1),
                _integer("aher", 0),
                _real("Imrp", 1.0, level=1, column=1),
            ),
        ),
        (
            1,
            "AUfn",
            "A170",
            (
                _string("anam", "霜冻新星"),
                _integer("alev", 1),
                _integer("aite", 0),
                _integer("aher", 0),
                _real("Ufn1", 50.0, level=1, column=1),
                _real("Ufn2", 250.0, level=1, column=2),
                _real("Ufn3", 0.0, level=1, column=3),
                _real("adur", 4.0, level=1),
                _real("ahdu", 4.0, level=1),
                _real("acdn", 0.0, level=1),
                _integer("amcs", 0, level=1),
                _string("atar", "air,ground,enemy,neutral"),
                _string("acat", ""),
            ),
        ),
    ]
    _write_entries(item_path, "w3t", [item])
    _write_entries(ability_path, "w3a", abilities)
    return item_path, ability_path


def _build_warglaive(
    work: Path,
    *,
    standalone_skill_only: bool = False,
) -> tuple[Path, Path, Path]:
    item_path = work / "warglaive.w3t"
    ability_path = work / "warglaive.w3a"
    buff_path = work / "warglaive.w3h"
    charge_tooltip = WARGLAIVE_CHARGE_DESCRIPTION
    item_tooltip = (
        "|cffff8c00神器|r|n|n"
        "+15敏捷，攻击速度+100%。|n"
        "|cff5ddf26邪刃裁决：攻击有30%概率触发，攻击英雄时为45%；"
        "释放一道邪焰裂波，对路径上的敌人造成100+敏捷的魔法伤害。|r|n"
        "|cff5ddf26邪魂淬炼：攻击有2%概率永久提升1点敏捷。|r|n"
        "|cff66ccff主动·雷霆冲锋：" + charge_tooltip + "|r|n|n"
        "|cffffcc00这是卡多雷强大而可怕的恶魔猎手的标志性武器。"
        "刃锋经过邪能锻造，至今仍燃烧着永不熄灭的邪焰。|r"
    )
    item = (
        1,
        "gcel",
        WARGLAIVE_ITEM,
        (
            _string("unam", "|cffff8c00埃辛诺斯战刃|r"),
            _string("utip", "埃辛诺斯战刃"),
            _string("utub", item_tooltip),
            _string("ides", item_tooltip),
            _string("iabi", WARGLAIVE_ITEM_ABILITIES),
            _string("icid", "A113"),
            _string("iico", WARGLAIVE_ICON),
            _string("icla", "Artifact"),
            _integer("ilev", 8),
            _integer("igol", 0),
            _integer("ipaw", 0),
            _integer("idro", 1),
            _integer("ihtp", 75),
            _integer("iusa", 1),
            _integer("iuse", 0),
            _string("ihot", "C"),
        ),
    )

    stack_attack = [
        _string("anam", "雷霆冲锋（攻击力）"),
        _string("atp1", "雷霆冲锋（攻击力）", level=1),
        _string("aub1", "每层使攻击力+15，最多20层。", level=1),
        _string("aart", WARGLAIVE_ICON),
        _string("arar", WARGLAIVE_ICON),
        _integer("alev", 21),
        _integer("aite", 0),
        _integer("aher", 0),
        _string("ahky", ""),
        _string("arhk", ""),
    ]
    for level in range(1, 22):
        stack_attack.append(
            _integer(
                "Iatt",
                (level - 1) * 15,
                level=level,
                column=1,
            )
        )

    charge_item_flag = 0 if standalone_skill_only else 1
    abilities = [
        (
            1,
            "AIa1",
            "A110",
            (
                _string("anam", "埃辛诺斯战刃·敏捷"),
                _string("atp1", "埃辛诺斯战刃·敏捷", level=1),
                _string("aub1", "敏捷+15。", level=1),
                _string("aart", WARGLAIVE_ICON),
                _string("arar", WARGLAIVE_ICON),
                _integer("aite", 1),
                _integer("aher", 0),
                _integer("alev", 1),
                _integer("Iagi", 15, level=1, column=1),
            ),
        ),
        (
            1,
            "AIsx",
            "A111",
            (
                _string("anam", "埃辛诺斯战刃·攻速"),
                _string("atp1", "埃辛诺斯战刃·攻速", level=1),
                _string("aub1", "攻击速度+100%。", level=1),
                _string("aart", WARGLAIVE_ICON),
                _string("arar", WARGLAIVE_ICON),
                _integer("aite", 1),
                _integer("aher", 0),
                _integer("alev", 1),
                _real("Isx1", 1.0, level=1, column=1),
            ),
        ),
        (
            1,
            "ANcl",
            "A113",
            (
                _string("anam", "雷霆冲锋"),
                _string("atp1", "雷霆冲锋", level=1),
                _string("aub1", charge_tooltip, level=1),
                _string("aart", WARGLAIVE_ICON),
                _string("arar", WARGLAIVE_ICON),
                _string("ahky", "C"),
                _string("aani", "attack"),
                _integer("aite", charge_item_flag),
                _integer("aher", 0),
                _integer("alev", 1),
                _real("Ncl1", 0.0, level=1, column=1),
                _integer("Ncl2", 2, level=1, column=2),
                _integer("Ncl3", 1, level=1, column=3),
                _real("Ncl4", 0.0, level=1, column=4),
                _integer("Ncl5", 0, level=1, column=5),
                _string(
                    "Ncl6",
                    "warglaivecharge",
                    level=1,
                    column=6,
                ),
                _real("aran", 100000.0, level=1),
                _real("aare", 150.0, level=1),
                _real("acdn", 5.0, level=1),
                _integer("amcs", 70, level=1),
                _string("acat", ""),
            ),
        ),
        (
            1,
            "Aspb",
            "A116",
            (
                _string("anam", "雷霆冲锋蓄势"),
                _string("atp1", "雷霆冲锋蓄势", level=1),
                _string(
                    "aub1",
                    "每层使攻击力+15，最多20层，持续7秒。",
                    level=1,
                ),
                _integer("aite", 0),
                _integer("aher", 0),
                _integer("alev", 1),
                _string("spb1", "A117", level=1, column=1),
                _string("spb5", "spellbook", level=1, column=5),
                _integer("spb3", 1, level=1, column=3),
                _integer("spb4", 1, level=1, column=4),
            ),
        ),
        (
            1,
            "AIat",
            "A117",
            tuple(stack_attack),
        ),
        (
            1,
            "AOws",
            WARGLAIVE_STUN_ABILITY,
            (
                _string("anam", "雷霆冲锋眩晕"),
                _string("atp1", "雷霆冲锋眩晕", level=1),
                _string("aub1", "", level=1),
                _string("aart", ""),
                _string("arar", ""),
                _integer("aite", 0),
                _integer("aher", 0),
                _integer("alev", 1),
                _string(
                    "atar",
                    "ground,air,enemy,neutral,vulnerable",
                    level=1,
                ),
                _real("aare", 10.0, level=1),
                _real("Wrs1", 0.0, level=1, column=1),
                _real("adur", 5.0, level=1),
                _real("ahdu", 5.0, level=1),
                _real("acdn", 0.0, level=1),
                _integer("amcs", 0, level=1),
                _string("acat", "", level=1),
                _string("aeat", "", level=1),
                _string("amat", "", level=1),
                _string("ahky", ""),
                _string("arhk", ""),
            ),
        ),
        (
            1,
            "AOae",
            WARGLAIVE_TRUE_MAN_SPEED,
            (
                _string("anam", "雷霆万钧·真男人"),
                _string("atp1", "雷霆万钧·真男人", level=1),
                _string("aub1", "攻击速度+200%。", level=1),
                _string("aart", TRUE_MAN_ICON),
                _string("arar", TRUE_MAN_ICON),
                _integer("aite", 0),
                _integer("aher", 0),
                _integer("alev", 1),
                _real("aare", 1.0, level=1),
                _real("Oae1", 0.0, level=1, column=1),
                _real("Oae2", 2.0, level=1, column=2),
                _string("atar", "self", level=1),
                _string("abuf", WARGLAIVE_TRUE_MAN_BUFF, level=1),
            ),
        ),
        (
            1,
            "Amim",
            WARGLAIVE_TRUE_MAN_IMMUNITY,
            (
                _string("anam", "雷霆万钧·法术免疫"),
                _string("atp1", "雷霆万钧·法术免疫", level=1),
                _string("aub1", "法术免疫。", level=1),
                _integer("aite", 0),
                _integer("aher", 0),
                _integer("alev", 1),
            ),
        ),
        (
            1,
            "Aspb",
            WARGLAIVE_TRUE_MAN_BOOK,
            (
                _string("anam", "真男人"),
                _string("atp1", "真男人", level=1),
                _string("aub1", "攻击速度+200%，法术免疫。", level=1),
                _integer("aite", 0),
                _integer("aher", 0),
                _integer("alev", 1),
                _string(
                    "spb1",
                    WARGLAIVE_TRUE_MAN_SPEED + "," + WARGLAIVE_TRUE_MAN_IMMUNITY,
                    level=1,
                    column=1,
                ),
                _string("spb5", "spellbook", level=1, column=5),
                _integer("spb3", 2, level=1, column=3),
                _integer("spb4", 2, level=1, column=4),
            ),
        ),
    ]
    if standalone_skill_only:
        abilities = [
            entry
            for entry in abilities
            if entry[2] not in ("A110", "A111")
        ]
    buffs = [
        (
            1,
            "BOae",
            WARGLAIVE_TRUE_MAN_BUFF,
            (
                _string("fnam", "真男人"),
                _string("ftip", "真男人"),
                _string("fube", "攻击速度+200%，法术免疫。"),
                _string("fart", TRUE_MAN_ICON),
            ),
        ),
    ]
    _write_entries(item_path, "w3t", [item])
    _write_entries(ability_path, "w3a", abilities)
    _write_entries(buff_path, "w3h", buffs)
    return item_path, ability_path, buff_path


def _build_warglaive_stun_dummy(
    work: Path,
    wing_w3u: Path,
) -> Path:
    version, entries = ITEM.read_objects_from_path(wing_w3u, "w3u")
    dummy_entries = [
        entry
        for entry in entries
        if entry[2].replace("\0", "") == WARGLAIVE_STUN_DUMMY
    ]
    if len(dummy_entries) != 1:
        raise RuntimeError(
            "classic Warglaive stun dummy object is missing"
        )
    output = work / "warglaive_dummy.w3u"
    _write_entries(
        output,
        "w3u",
        dummy_entries,
        version=version,
    )
    return output


def _talent_entry_list() -> tuple[list[dict], list[dict]]:
    abilities = TALENT.build_entries(artifact_contract=True)
    items = TALENT.build_item_entries(artifact_contract=True)
    return abilities, items


def _dict_entry_to_tuple(entry: dict) -> tuple:
    mods = []
    for field, value_type, level, column, value in entry["mods"]:
        mods.append(_mod(field, value_type, value, level=level, column=column))
    return (1, str(entry["old"]), str(entry["new"]), tuple(mods))


def _build_warglaive_talent_helpers(work: Path) -> Path:
    entries = {
        str(entry["new"]): entry
        for entry in TALENT.build_entries(
            artifact_contract=True,
            agility_talent_tree=True,
        )
    }
    missing = [
        ident
        for ident in ("T634", "T635", "T636", "T637")
        if ident not in entries
    ]
    if missing:
        raise RuntimeError(
            "classic hunting stun abilities are missing: "
            + ", ".join(missing)
        )
    output = work / "warglaive_talent_helpers.w3a"
    converted = []
    for source_id, target_id in zip(
        ("T634", "T635", "T636", "T637"),
        WARGLAIVE_HUNTING_STUN_ABILITIES,
    ):
        entry = dict(entries[source_id])
        entry["new"] = target_id
        converted.append(_dict_entry_to_tuple(entry))
    _write_entries(
        output,
        "w3a",
        converted,
    )
    return output


def _build_terminal_objects(
    work: Path,
    source: Path,
) -> dict[str, Path]:
    archive = W.MPQArchive(str(source))
    try:
        source_script = archive.read_file("war3map.j") or b""
        source_w3u = archive.read_file("war3map.w3u") or b""
    finally:
        archive.close()
    resource_mode = ENGINEERING.resolve_resource_mode("auto", source_script)

    game_root = _find_game_root()
    game = GameBase(locale="zhcn", balance=None)
    try:
        unit_table = ENGINEERING.build_map_unit_table(game, source_w3u)
        engineering_files, _summary = ENGINEERING.build_object_files(
            game,
            unit_table,
            resource_mode,
        )
    finally:
        game.casc.on_close()

    ability_entries, item_entries = _talent_entry_list()
    wanted_abilities = {
        entry["new"]
        for entry in ability_entries
        if entry["new"] in TALENT_TERMINAL_ABILITIES
    }
    if wanted_abilities != set(TALENT_TERMINAL_ABILITIES):
        raise RuntimeError(
            "classic terminal abilities missing: "
            + ", ".join(
                sorted(
                    set(TALENT_TERMINAL_ABILITIES) - wanted_abilities
                )
            )
        )
    wanted_items = {
        entry["new"]
        for entry in item_entries
        if entry["new"] in (
            TERMINAL_ITEM,
            EXCELLENT_TERMINAL_ITEM,
        )
    }
    if wanted_items != {
        TERMINAL_ITEM,
        EXCELLENT_TERMINAL_ITEM,
    }:
        raise RuntimeError("classic terminal items are incomplete")

    talent_abilities = []
    for entry in ability_entries:
        if entry["new"] in TALENT_TERMINAL_ABILITIES:
            talent_abilities.append(_dict_entry_to_tuple(entry))
    talent_items = []
    for entry in item_entries:
        if entry["new"] not in (
            TERMINAL_ITEM,
            EXCELLENT_TERMINAL_ITEM,
        ):
            continue
        converted = _dict_entry_to_tuple(entry)
        converted = (
            converted[0],
            "gcel",
            converted[2],
            tuple(
                mod for mod in converted[3]
                if mod[0] not in ("iusa", "ihot")
            )
            + (
                _integer("iusa", 1),
                _string(
                    "ihot",
                    "E"
                    if entry["new"] == TERMINAL_ITEM
                    else "R",
                ),
            ),
        )
        talent_items.append(converted)

    talent_buffs = []
    for entry in TALENT.inciting_aura_buff_entries():
        if entry["new"] in TERMINAL_BUFFS:
            talent_buffs.append(_dict_entry_to_tuple(entry))

    terminal_objects = work / "terminal"
    terminal_objects.mkdir(parents=True, exist_ok=True)
    ability_path = terminal_objects / "terminal.w3a"
    item_path = terminal_objects / "terminal.w3t"
    buff_path = terminal_objects / "terminal.w3h"
    _write_entries(ability_path, "w3a", talent_abilities)
    _write_entries(item_path, "w3t", talent_items)
    _write_entries(buff_path, "w3h", talent_buffs)

    raw_dir = work / "terminal" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    engineering_paths = {}
    for ext, payload in engineering_files.items():
        key = (
            ext.decode("ascii") if isinstance(ext, bytes) else str(ext)
        )
        extension = key.rsplit(".", 1)[-1]
        if isinstance(payload, bytes):
            target = raw_dir / ("engineering." + extension)
            target.write_bytes(payload)
            engineering_paths[extension] = target
        else:
            engineering_paths[extension] = Path(payload)

    # Aagt is a 3.0 equipment ability.  1.27 crashes while registering a
    # custom unit that inherits it, so use the classic native Bloodlust
    # autocast shell for the robot's permanent frenzy.
    _set_base(engineering_paths["w3a"], "w3a", "A1B4", "Ablo")
    _replace_fields(
        engineering_paths["w3a"],
        "w3a",
        "A1B4",
        [
            _integer("aite", 0),
            _integer("aher", 0),
            _integer("amcs", 0, level=1),
        ],
    )
    engineering_paths["w3a"] = _merge_pair(
        work / "terminal" / "engineering.w3a",
        engineering_paths["w3a"],
        ability_path,
    )
    engineering_paths["w3t"] = _merge_pair(
        work / "terminal" / "engineering.w3t",
        engineering_paths["w3t"],
        item_path,
    )
    engineering_paths["w3h"] = _merge_pair(
        work / "terminal" / "engineering.w3h",
        engineering_paths["w3h"],
        buff_path,
    )
    return engineering_paths


def _merge_pair(out: Path, *inputs: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    merge_w3obj.merge_files(str(out), [str(path) for path in inputs])
    return out


def _script_dir(work: Path) -> Path:
    source = ROOT / "tools" / "alas-classic" / "payload" / "artifacts"
    target = work / "_artifact_script"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    return target


def build_bundle(
    source: Path,
    work: Path,
    *,
    include_wings: bool = True,
    include_hand: bool = True,
    include_frostmourne: bool = True,
    include_warglaive: bool = True,
    include_terminals: bool = True,
    include_shops: bool = True,
    standalone_warglaive_skill: bool = False,
) -> ClassicBundle:
    if standalone_warglaive_skill:
        include_wings = False
        include_hand = False
        include_frostmourne = False
        include_warglaive = True
        include_terminals = False
        include_shops = False
    if include_shops and not include_wings:
        raise RuntimeError(
            "classic item shops require the four-wing artifact category"
        )
    if not any((
        include_wings,
        include_hand,
        include_frostmourne,
        include_warglaive,
        include_terminals,
        include_shops,
    )):
        raise RuntimeError("at least one classic artifact category is required")
    work.mkdir(parents=True, exist_ok=True)

    wing_dir = work / "wings"
    wing_dir.mkdir(parents=True, exist_ok=True)
    gen_wing.build(str(wing_dir / "wing.w3a"))
    gen_wing_item.build(str(wing_dir / "wing.w3t"))
    gen_w3u.build(str(wing_dir / "wing.w3u"))
    gen_w3h.build_project_buffs(str(wing_dir / "wing.w3h"))
    hand_data.build(
        str(wing_dir / "hand.w3t"),
        str(wing_dir / "hand.w3a"),
        CFG,
    )

    _patch_wing_objects(
        wing_dir / "wing.w3a",
        wing_dir / "wing.w3t",
    )
    _patch_hand_objects(
        wing_dir / "hand.w3a",
        wing_dir / "wing.w3a",
        wing_dir / "hand.w3t",
    )

    frost_item, frost_ability = _build_frostmourne(work)
    warglaive_item, warglaive_ability, warglaive_buff = _build_warglaive(
        work,
        standalone_skill_only=standalone_warglaive_skill,
    )
    warglaive_talent_helpers = (
        _build_warglaive_talent_helpers(work)
        if include_warglaive
        else None
    )
    object_inputs: dict[str, list[Path]] = {
        "w3a": [],
        "w3t": [],
        "w3u": [],
        "w3h": [],
        "w3q": [],
    }
    if include_wings:
        object_inputs["w3a"].append(wing_dir / "wing.w3a")
        object_inputs["w3t"].append(wing_dir / "wing.w3t")
        object_inputs["w3u"].append(wing_dir / "wing.w3u")
        object_inputs["w3h"].append(wing_dir / "wing.w3h")
    if include_hand:
        object_inputs["w3a"].append(wing_dir / "hand.w3a")
        object_inputs["w3a"].append(wing_dir / "wing.w3a")
        object_inputs["w3t"].append(wing_dir / "hand.w3t")
    if include_frostmourne:
        object_inputs["w3t"].append(frost_item)
        object_inputs["w3a"].append(frost_ability)
        object_inputs["w3u"].append(wing_dir / "wing.w3u")
    if include_warglaive:
        if not standalone_warglaive_skill:
            object_inputs["w3t"].append(warglaive_item)
        object_inputs["w3a"].append(warglaive_ability)
        object_inputs["w3a"].append(warglaive_talent_helpers)
        object_inputs["w3h"].append(warglaive_buff)
        if standalone_warglaive_skill:
            object_inputs["w3u"].append(
                _build_warglaive_stun_dummy(
                    work,
                    wing_dir / "wing.w3u",
                )
            )
        elif not include_wings and not include_frostmourne:
            object_inputs["w3u"].append(wing_dir / "wing.w3u")
    if include_terminals:
        terminal = _build_terminal_objects(work, source)
        for extension, path in terminal.items():
            object_inputs.setdefault(extension, []).append(path)
    if include_shops:
        shop_objects = SHOPS.build_shop_objects(work, CFG)
        for extension, path in shop_objects.items():
            object_inputs.setdefault(extension, []).append(path)

    output_objects: dict[str, Path] = {}
    for extension, inputs in object_inputs.items():
        if not inputs:
            continue
        output = work / ("artifacts." + extension)
        _merge_pair(output, *inputs)
        output_objects[extension] = output

    for extension, path in output_objects.items():
        _check_no_duplicate_ids(path, extension)

    assets: list[tuple[Path, str]] = []
    if include_wings:
        for filename, internal in WINGS.WING_MODELS:
            model = Path(WINGS.model_src(filename))
            if not model.is_file():
                raise RuntimeError("wing asset missing: " + str(model))
            assets.append((model, internal))
    if include_hand or include_frostmourne:
        assets.extend(
            (path, internal)
            for path, internal in ITEM.ICON_ASSETS
            if path.is_file()
        )
    asset_internals = {internal for _path, internal in assets}
    if include_warglaive:
        generated = ROOT / "tools" / "alas-offline" / "assets" / "generated"
        for filename, internal in (
            (
                "BTNDemonicWarglaives.blp",
                WARGLAIVE_ICON,
            ),
            (
                "DISBTNDemonicWarglaives.blp",
                r"ReplaceableTextures\CommandButtonsDisabled"
                r"\DISBTNDemonicWarglaives.blp",
            ),
        ):
            if internal not in asset_internals:
                assets.append((generated / filename, internal))
                asset_internals.add(internal)
        impact = (
            HEROES
            / "frostmourne"
            / "assets"
            / "DemonBoltImpactSilent.mdx"
        )
        impact_internal = r"war3campImported\DemonBoltImpactSilent.mdx"
        if impact_internal not in asset_internals:
            assets.append((impact, impact_internal))
            asset_internals.add(impact_internal)
        charge_effect_dir = (
            ROOT / "tools" / "alas-classic" / "assets" / "warglaive"
        )
        for filename, internal in WARGLAIVE_CHARGE_EFFECT_ASSETS:
            if internal in asset_internals:
                continue
            asset = charge_effect_dir / filename
            if not asset.is_file():
                raise RuntimeError(
                    "classic charge effect asset missing: " + str(asset)
                )
            assets.append((asset, internal))
            asset_internals.add(internal)
    if include_frostmourne:
        for filename, internal in ITEM.FR_ASSETS:
            path = HEROES / "frostmourne" / "assets" / filename
            if internal not in asset_internals:
                assets.append((path, internal))
                asset_internals.add(internal)

    item_names: dict[str, tuple[str, ...]] = {}
    skill_names: dict[str, str] = {}
    browser_item_ids = [
        *WING_ITEMS,
        HAND_ITEM,
        FROST_ITEM,
        WARGLAIVE_ITEM,
        TERMINAL_ITEM,
        EXCELLENT_TERMINAL_ITEM,
    ]
    if include_shops:
        browser_item_ids.extend(SHOPS.SHOP_ITEM_IDS)
    for extension, path in output_objects.items():
        if extension == "w3t":
            names = _entry_names(path, extension)
            for ident in browser_item_ids:
                if ident in names:
                    item_names[ident] = (names[ident],)
        elif extension == "w3a":
            for ident, name in _entry_names(path, extension).items():
                skill_names[ident] = name

    aliases = {
        "I100": ("fallen wing", "fallenwings", "堕落天使之翼"),
        "I101": ("seraph wing", "seraphwings", "炽天使之翼"),
        "I102": ("demon wing", "demonwings", "恶魔之翼"),
        "I104": ("star soul", "starsoul", "星魂之力"),
        "I103": ("hand", "akhand", "魔神之握"),
        "I105": ("frost", "frostmourne", "霜之哀伤"),
        "I106": (
            "warglaive",
            "eggblade",
            "azzinoth",
            "埃辛诺斯战刃",
        ),
        "I10B": ("terminal", "engineering", "Alpha 工程终端"),
        "I10D": ("excellent terminal", "卓越工程终端"),
        SHOPS.STONE_ITEM_ID: (
            "stone",
            "secret stone",
            "synthesis stone",
            "秘石",
        ),
        SHOPS.WORKSHOP_CORE_ITEM_ID: (
            "workshop core",
            "crafting core",
            "treasury core",
            "vault core",
            "宝库部署核心",
        ),
    }
    for ident, values in aliases.items():
        if ident not in item_names:
            continue
        item_names[ident] = tuple(dict.fromkeys(
            (*item_names[ident], *values)
        ))

    return ClassicBundle(
        object_files=output_objects,
        script_dir=_script_dir(work),
        shop_script_dir=(
            SHOPS.prepare_shop_script(work)
            if include_shops
            else None
        ),
        assets=tuple(assets),
        item_names=item_names,
        skill_names=skill_names,
        standalone_warglaive_skill=standalone_warglaive_skill,
    )


def _check_no_duplicate_ids(path: Path, extension: str) -> None:
    _version, entries = ITEM.read_objects_from_path(path, extension)
    seen = set()
    duplicates = []
    for _table, _old, new, _mods in entries:
        ident = new.replace("\0", "")
        if not ident:
            continue
        if ident in seen:
            duplicates.append(ident)
        seen.add(ident)
    if duplicates:
        raise RuntimeError(
            "%s contains duplicate IDs: %s"
            % (path.name, ", ".join(sorted(set(duplicates))))
        )


def validate_generated_bundle(bundle: ClassicBundle) -> None:
    if not bundle.item_names and not bundle.standalone_warglaive_skill:
        raise RuntimeError("generated artifact bundle contains no items")
    script = bundle.script_dir / "f.j"
    text = script.read_text(encoding="utf-8")
    for token in (
        RUNTIME_MARKER.decode("ascii"),
        "function AC_Init takes",
        "function AC_OnFinger",
        "function AC_OnFrostSpell",
        "function AC_OnAshFall",
        "function AC_OnRobotSummon",
        "function AC_OnStrategicConstructFinish",
        "function AC_SyncEngineeringAuthorization",
        "function AC_OnWarglaiveAttack",
        "function AC_OnWarglaiveCharge",
        "function AC_WarglaiveBreakTreesOnPath",
        "function AC_WarglaiveStunVictim",
        "function AC_WarglaiveApplyTrueMan",
        "function AC_WGL_InitTreeTypes",
        "function AC_WGL_InitBuildingTypes",
        "function AC_WGL_LoadTreeBlocks",
        "function AC_WGL_OnConfigCommand",
        "// BEGIN PORTED REFORGED ROUTE TASKS",
        "// END PORTED REFORGED ROUTE TASKS",
        "function AC_RT_Init takes",
        "function AC_RT_InitBuildingFootprints takes",
        "function AC_RT_InitDummyTable takes",
        "call AC_RT_InitDummyTable()",
        "function AC_RT_UpdateChargeFacing takes",
        "call SetUnitFacingTimed(caster, "
        "facingAngle * bj_RADTODEG, 0.0)",
        "function AC_RT_CreateAfterimage takes",
        "call SetUnitVertexColor(trailUnit, 255, 255, 255, 180)",
        "call SetUnitFacingTimed(trailUnit, "
        "facing * bj_RADTODEG, 0.0)",
        "call TimerStart(AC_RT_FADE_TIMER, 0.04, true, "
        "function AC_RT_FadeTick)",
        "call SetUnitAnimation(caster, "
        "AC_RT_ChargeAnimationName(caster))",
        "function AC_RT_MarkBuildingGridCell takes",
        "function AC_RT_BuildingCellBlocked takes",
        "function AC_RT_HasAgilityTalent takes",
        "if abilityId == 'T610' or abilityId == 'T616' then",
        "return AC_RT_HasAgilityTalent(u) and "
        "GetUnitAbilityLevel(u, abilityId) > 0",
        "function AC_RT_HuntingRequiredPursuits takes",
        "function AC_RT_BeginHuntingPursuit takes",
        "local integer inspected = 0",
        "exitwhen AC_RT_HUNTING_ASTAR_STATE != "
        "AC_RT_HUNTING_ASTAR_STATE_IDLE",
        "exitwhen inspected >= "
        "AC_RT_HUNTING_ASTAR_ACTIVE_SLICE_NODES",
        "if releaseDistance > 0.0 and "
        "AC_RT_HUNTING_ROUND_ROUTE_CANDIDATES < 2 then",
        "set remaining = CountUnitsInGroup("
        "AC_RT_CHARGE_CANDIDATE_GROUP)",
        "exitwhen remaining <= 0",
        "set priority = 2",
        "set priority = 3",
        "function AC_RT_BeginKnockback takes",
        "function AC_RT_ExplodeChargeKill takes",
        "call PauseUnit(caster, false)\n"
        "    call SaveInteger(AC_RT_CHARGE_HT, timerId, 44, 0)",
        "call TimerStart(t, AC_RT_CHARGE_INTERVAL, true, "
        "function AC_RT_ChargeTick)",
        "call AC_RT_BeginChargeMove(caster, timerId)",
        "event=CHARGE_STARTED timer=",
        "event=CHARGE_FIRST_TICK paused=",
        'if reason == "TREE" and '
        "AC_RT_UsesTreeBreaking(caster) then",
        "set AC_RT_PERF_EFFECTIVE_LEVEL = AC_RT_PERF_LEVEL_HIGH",
        "set AC_RT_PERF_ACTIVE_SLICE_NODES = "
        "AC_RT_PERF_HIGH_SLICE_NODES",
        "set AC_RT_PERF_MODES[i] = AC_RT_PERF_MODE_HIGH",
        "set AC_RT_BUILDING_BLOCK_GRID_0[slot] = "
        "AC_RT_BUILDING_GRID_STAMP",
        "set AC_RT_BUILDING_BLOCK_GRID_7[slot] = "
        "AC_RT_BUILDING_GRID_STAMP",
        "return AC_RT_BUILDING_BLOCK_GRID_0[slot] == "
        "AC_RT_BUILDING_GRID_STAMP",
        "return AC_RT_BUILDING_BLOCK_GRID_7[slot] == "
        "AC_RT_BUILDING_GRID_STAMP",
        "function AC_RT_SafeStraightFallbackDistance takes",
        "if IsTerrainPathable(x, y, PATHING_TYPE_WALKABILITY) "
        "or AC_RT_BuildingPointBlocked(x, y) then",
        "set fallbackDistance = AC_RT_SafeStraightFallbackDistance("
        "startX, startY, angle, fallbackDistance)",
        "if AC_RT_ASTAR_STATUS == 0 and "
        "AC_RT_ASTAR_EXPLORED > 0 and stage < 2 then",
        "set AC_RT_BUILDING_FOOTPRINT_PATTERN_COUNT = 29",
        "set AC_RT_BUILDING_FOOTPRINT_ROWS[22] = 252",
        "call SaveInteger(AC_RT_BUILDING_FOOTPRINT_HT, "
        "'ncbd', 0, 22)",
        "function AC_RT_OnChargePoint takes",
        "function AC_RT_RouteJobEnqueue takes",
        "function AC_RT_RouteJobTick takes",
        "function AC_RT_RouteFinalizeJob takes",
        "function AC_RT_RouteStage2Start takes",
        "function AC_RT_ChargePlanWatchdog takes",
        "function AC_RT_PathFrontierPlan takes",
        "function AC_RT_AStarUseReachableFallback takes",
        "function AC_RT_RoutePrepareBestPartialFallback takes",
        "call AC_RT_Init()",
        "call AC_RT_OnChargePoint("
        "GetTriggerUnit(), GetSpellTargetX(), GetSpellTargetY(), false)",
        "call AC_RT_RouteJobEnqueue(t)",
        "call SetUnitFacingTimed(caster, "
        "initialFacingAngle * bj_RADTODEG, 0.0)",
        "call AC_RT_UpdateChargeFacing(caster, movementAngle)",
        "return AC_WGL_UsesTreeBreaking(u)",
        "return AC_WGL_IsTreeType(typeId)",
        "return AC_RT_CHARGE_COOLDOWN",
        "call AC_WarglaiveStunVictim(caster, victim)",
        "call AC_WarglaiveAddStack(u)",
        "call AC_WarglaiveApplyTrueMan(caster)",
        "call DestroyEffect(chargeEffect)",
    ):
        if token not in text:
            raise RuntimeError("classic artifact runtime missing: " + token)
    globals_text = script.with_name("g.j").read_text(encoding="utf-8")
    if "integer array AC_RT_BUILDING_BLOCK_GRID_0" not in globals_text:
        raise RuntimeError(
            "classic route globals missing chunked building grid arrays"
        )
    for runtime_contract in (
        "real AC_RT_CHARGE_MAX_DISTANCE = 1200.0",
        "real AC_RT_CHARGE_PLANNING_DISTANCE = 1200.0",
        "real AC_WGL_CHARGE_MAX_DISTANCE = 1200.0",
    ):
        if runtime_contract not in globals_text:
            raise RuntimeError(
                "classic Warglaive runtime contract is missing: "
                + runtime_contract
            )
    if "integer array AC_RT_BUILDING_BLOCK_GRID\n" in globals_text:
        raise RuntimeError(
            "classic route globals still use bounded building grid array"
        )
    if (
        "local boolean treeBreaking = "
        "AC_RT_AgilityNode(caster, 'T616')" in text
    ):
        raise RuntimeError(
            "classic hunting tree breaking still bypasses wgl config"
        )
    if "function AC_RT_HuntingRequiredLaps takes" in text:
        raise RuntimeError(
            "classic Warglaive still uses the retired hunting orbit"
        )
    if (
        "if IsUnitType(caster, UNIT_TYPE_STUNNED) or "
        "IsUnitPaused(caster) then" in text
    ):
        raise RuntimeError(
            "classic Warglaive still depends on the engine pause state"
        )
    for retired in (
        "HUNTING_ROUTE_NEW_HITS",
        "HUNTING_BEST_ROUTE_NEW_HITS",
        "HUNTING_FALLBACK_ROUTE_NEW_HITS",
        "newHits",
    ):
        if retired in text or retired in globals_text:
            raise RuntimeError(
                "classic hunting still evaluates new targets: " + retired
            )
    finish_start = text.index("function AC_RT_FinishCharge takes")
    finish_end = text.index(
        "endfunction",
        finish_start,
    )
    finish_body = text[finish_start:finish_end]
    if (
        "call AC_RT_HuntingReleasePlanning(timerId)" not in finish_body
        or "call AC_RT_HuntingDiscardPrepared(timerId)"
        not in finish_body
        or "local group huntingSegmentHits = "
        "LoadGroupHandle(AC_RT_CHARGE_HT, timerId, 78)"
        not in finish_body
        or "call DestroyGroup(huntingSegmentHits)" not in finish_body
    ):
        raise RuntimeError(
            "classic charge finish does not release hunting planning"
        )
    cast_start = text.index(
        "function AC_RT_PlayChargeCastAnimation takes"
    )
    cast_end = text.index(
        "function AC_RT_UpdateChargeFacing takes",
        cast_start,
    )
    cast_animation = text[cast_start:cast_end]
    if "SetUnitAnimation(caster, \"walk\")" in cast_animation:
        raise RuntimeError(
            "classic charge animation still uses walk"
        )
    if cast_animation.count("SetUnitAnimation(caster,") != 1:
        raise RuntimeError(
            "classic charge animation must play exactly once"
        )
    facing_start = text.index(
        "function AC_RT_UpdateChargeFacing takes"
    )
    facing_end = text.index(
        "function AC_RT_RestoreChargeStandAnimation takes",
        facing_start,
    )
    if "AC_RT_PlayChargeCastAnimation" in text[
        facing_start:facing_end
    ]:
        raise RuntimeError(
            "classic charge facing update replays cast animation"
        )
    facing_update = text[facing_start:facing_end]
    if "call SetUnitFacing(caster," in facing_update:
        raise RuntimeError(
            "classic charge facing update still uses slow facing"
        )
    if (
        "call SetUnitFacingTimed(caster, "
        "facingAngle * bj_RADTODEG, 0.0)"
        not in facing_update
    ):
        raise RuntimeError(
            "classic charge facing update is not instant"
        )
    if "GetUnitFacing(caster)" in facing_update:
        raise RuntimeError(
            "classic charge facing update skips tick refresh after "
            "the logical angle changes"
        )
    complete_start = text.index(
        "function AC_RT_CompleteChargePlan takes"
    )
    complete_end = text.index(
        "function AC_RT_RouteJobDiscard takes",
        complete_start,
    )
    complete_plan = text[complete_start:complete_end]
    if "call SetUnitFacing(caster, initialFacingAngle" in complete_plan:
        raise RuntimeError(
            "classic charge still sets initial facing with slow native"
        )
    pause_index = complete_plan.index(
        "call PauseUnit(caster, false)"
    )
    stop_index = complete_plan.index(
        "call AC_RT_IssueChargeInternalStop(caster)"
    )
    facing_index = complete_plan.index(
        "call SetUnitFacingTimed(caster, "
        "initialFacingAngle * bj_RADTODEG, 0.0)"
    )
    if not (pause_index < stop_index < facing_index):
        raise RuntimeError(
            "classic charge initial facing is not after unpause/stop"
        )
    if text.count("call AC_RT_PlayChargeCastAnimation(caster)") != 2:
        raise RuntimeError(
            "classic charge must start animation for main and hunting"
        )
    for deadline in (
        "real AC_RT_CHARGE_PLAN_SOFT_DEADLINE = 0.70",
        "real AC_RT_CHARGE_PLAN_MID_DEADLINE = 1.00",
        "real AC_RT_CHARGE_PLAN_WATCHDOG_DELAY = 1.30",
    ):
        if deadline not in globals_text:
            raise RuntimeError(
                "classic route planning deadline is not configured"
            )
    ported_begin = text.index(
        "// BEGIN PORTED REFORGED ROUTE TASKS"
    )
    ported_end = text.index(
        "// END PORTED REFORGED ROUTE TASKS",
        ported_begin,
    )
    ported_runtime = text[ported_begin:ported_end]
    leaked_namespace = re.search(
        r"(?<![A-Za-z0-9_])WGL_",
        ported_runtime,
    )
    if leaked_namespace is not None:
        raise RuntimeError(
            "classic route runtime contains a Reforged WGL_ symbol"
        )
    for forbidden in (
        "Blz",
        "ConvertLoadoutSlot",
        "UnitExtendedInventorySize",
        "UnitItemInBagSlot",
        "EVENT_PLAYER_UNIT_DAMAGED",
    ):
        if forbidden in text:
            raise RuntimeError(
                "classic artifact runtime contains forbidden API: "
                + forbidden
            )
    if 'call AC_ShowTimedEffect("StormfallRed.mdx", x, y, 0.55)' in text:
        raise RuntimeError(
            "classic Warglaive charge still creates per-tick lightning"
        )
    if "if not IsUnitPaused(caster)" in text:
        raise RuntimeError(
            "classic Warglaive charge still trusts engine pause state"
        )
    charge_tick_start = text.index("function AC_RT_ChargeTick takes")
    charge_tick_end = text.index(
        "function AC_RT_BeginChargeMove takes",
        charge_tick_start,
    )
    if (
        "call SetUnitFacing(caster, movementAngle * bj_RADTODEG)"
        in text[charge_tick_start:charge_tick_end]
    ):
        raise RuntimeError(
            "classic Warglaive charge still resets animation every tick"
        )
    if (
        "AC_RT_BUILDING_BLOCK_GRID_0[slot]" not in text
        or "AC_RT_BUILDING_BLOCK_GRID_7[slot]" not in text
    ):
        raise RuntimeError(
            "classic Warglaive runtime did not preserve chunked "
            "building grid access"
        )
    expected_assets = {
        internal
        for _filename, internal in WARGLAIVE_CHARGE_EFFECT_ASSETS
    }
    available_assets = {internal for _path, internal in bundle.assets}
    missing_assets = sorted(expected_assets - available_assets)
    if missing_assets:
        raise RuntimeError(
            "classic Warglaive charge effect assets are missing: "
            + ", ".join(missing_assets)
        )
    ability_file = bundle.object_files.get("w3a")
    if ability_file is not None:
        _version, entries = ITEM.read_objects_from_path(
            ability_file,
            "w3a",
        )
        frenzy = next(
            (
                entry for entry in entries
                if entry[2].replace("\0", "") == "A1B4"
            ),
            None,
        )
        if frenzy is not None and frenzy[1].strip("\0") != "Ablo":
            raise RuntimeError(
                "classic robot frenzy still uses a non-classic base"
            )
    if bundle.shop_script_dir is not None:
        failures = SHOPS.shop_script_failures(bundle.shop_script_dir)
        if failures:
            raise RuntimeError(
                "classic shop runtime is invalid:\n" + "\n".join(failures)
            )
    item_file = bundle.object_files.get("w3t")
    if item_file is not None:
        failures = _classic_wing_copy_failures(item_file)
        if failures:
            raise RuntimeError(
                "classic wing copy is invalid:\n" + "\n".join(failures)
            )
    if ability_file is not None:
        failures = _classic_wing_ability_copy_failures(ability_file)
        if failures:
            raise RuntimeError(
                "classic wing ability copy is invalid:\n"
                + "\n".join(failures)
            )
    if bundle.standalone_warglaive_skill:
        failures = _classic_standalone_warglaive_skill_failures(
            ability_file,
            bundle.object_files.get("w3h"),
        )
        if bundle.skill_names.get("A113") != "雷霆冲锋":
            failures.append(
                "standalone A113 is not registered as 雷霆冲锋"
            )
    else:
        failures = _classic_warglaive_object_failures(
            bundle.object_files.get("w3t"),
            ability_file,
            bundle.object_files.get("w3h"),
        )
    if failures:
        raise RuntimeError(
            "classic Warglaive objects are invalid:\n"
            + "\n".join(failures)
        )
    failures = _classic_engineering_tower_failures(bundle)
    if failures:
        raise RuntimeError(
            "classic engineering tower tech is invalid:\n"
            + "\n".join(failures)
        )


def _object_fields(path: Path, extension: str) -> dict[str, dict]:
    _version, entries = ITEM.read_objects_from_path(path, extension)
    result = {}
    for _table, _old, new, mods in entries:
        ident = new.replace("\0", "")
        if ident:
            result[ident] = {mod[0]: mod[4] for mod in mods}
    return result


def _classic_standalone_warglaive_skill_failures(
    ability_file: Path | None,
    buff_file: Path | None,
) -> list[str]:
    if ability_file is None:
        return ["standalone Warglaive skill abilities are missing"]
    _version, entries = ITEM.read_objects_from_path(
        ability_file,
        "w3a",
    )
    by_id = {
        entry[2].replace("\0", ""): entry
        for entry in entries
        if entry[2].replace("\0", "")
    }
    failures: list[str] = []
    expected_bases = {
        "A113": "ANcl",
        "A116": "Aspb",
        "A117": "AIat",
        WARGLAIVE_STUN_ABILITY: "AOws",
        WARGLAIVE_TRUE_MAN_BOOK: "Aspb",
        WARGLAIVE_TRUE_MAN_SPEED: "AOae",
        WARGLAIVE_TRUE_MAN_IMMUNITY: "Amim",
        **{
            ident: "AOws"
            for ident in WARGLAIVE_HUNTING_STUN_ABILITIES
        },
    }
    for ident, expected in expected_bases.items():
        entry = by_id.get(ident)
        if entry is None:
            failures.append(ident + " is missing")
        elif entry[1].strip("\0") != expected:
            failures.append(
                "%s base is %s, expected %s"
                % (ident, entry[1].strip("\0"), expected)
            )
    for ident in ("A110", "A111"):
        if ident in by_id:
            failures.append(
                "standalone Warglaive skill contains item passive " + ident
            )
    if failures:
        return failures
    fields = {
        ident: {mod[0]: mod[4] for mod in by_id[ident][3]}
        for ident in expected_bases
    }
    for ident, duration in zip(
        WARGLAIVE_HUNTING_STUN_ABILITIES,
        (1.5, 2.5, 5.0, 6.0),
    ):
        if fields[ident].get("adur") != duration:
            failures.append(
                "hunting stun %s duration is not %.1f"
                % (ident, duration)
            )
    charge = fields["A113"]
    expected_charge = {
        "anam": "雷霆冲锋".encode("utf-8"),
        "aart": WARGLAIVE_ICON.encode("utf-8"),
        "arar": WARGLAIVE_ICON.encode("utf-8"),
        "aani": b"attack",
        "aite": 0,
        "Ncl2": 2,
        "Ncl3": 1,
        "Ncl6": b"warglaivecharge",
        "acdn": 5.0,
        "amcs": 70,
    }
    for field_id, expected in expected_charge.items():
        if charge.get(field_id) != expected:
            failures.append(
                "A113.%s is %r, expected %r"
                % (field_id, charge.get(field_id), expected)
            )
    speed = fields[WARGLAIVE_TRUE_MAN_SPEED]
    for field_id in ("aart", "arar"):
        if speed.get(field_id) != TRUE_MAN_ICON.encode("utf-8"):
            failures.append(
                "true-man ability %s is not the Avatar icon" % field_id
            )
    if buff_file is None:
        failures.append("standalone true-man buff is missing")
        return failures
    buffs = _object_fields(buff_file, "w3h")
    buff = buffs.get(WARGLAIVE_TRUE_MAN_BUFF)
    if buff is None:
        failures.append("standalone true-man buff object is missing")
    elif buff.get("fart") != TRUE_MAN_ICON.encode("utf-8"):
        failures.append("true-man buff does not use the Avatar icon")
    return failures


def _classic_warglaive_object_failures(
    item_file: Path | None,
    ability_file: Path | None,
    buff_file: Path | None = None,
) -> list[str]:
    if item_file is None:
        return []
    items = _object_fields(item_file, "w3t")
    if WARGLAIVE_ITEM not in items:
        return []
    failures = []
    item = items[WARGLAIVE_ITEM]
    expected_item = {
        "iabi": WARGLAIVE_ITEM_ABILITIES.encode("ascii"),
        "icid": b"A113",
        "iico": WARGLAIVE_ICON.encode("utf-8"),
        "icla": b"Artifact",
        "iusa": 1,
    }
    for field_id, expected in expected_item.items():
        if item.get(field_id) != expected:
            failures.append(
                "I106.%s is %r, expected %r"
                % (field_id, item.get(field_id), expected)
            )
    if ability_file is None:
        failures.append("Warglaive abilities are missing")
        return failures
    _version, entries = ITEM.read_objects_from_path(ability_file, "w3a")
    entries_by_id = {
        entry[2].replace("\0", ""): entry
        for entry in entries
        if entry[2].replace("\0", "")
    }
    expected_bases = {
        "A110": "AIa1",
        "A111": "AIsx",
        "A113": "ANcl",
        "A116": "Aspb",
        "A117": "AIat",
        WARGLAIVE_STUN_ABILITY: "AOws",
        WARGLAIVE_TRUE_MAN_BOOK: "Aspb",
        WARGLAIVE_TRUE_MAN_SPEED: "AOae",
        WARGLAIVE_TRUE_MAN_IMMUNITY: "Amim",
        **{
            ident: "AOws"
            for ident in WARGLAIVE_HUNTING_STUN_ABILITIES
        },
    }
    for ident, expected in expected_bases.items():
        entry = entries_by_id.get(ident)
        if entry is None:
            failures.append(ident + " is missing")
        elif entry[1].strip("\0") != expected:
            failures.append(
                "%s base is %s, expected %s"
                % (ident, entry[1].strip("\0"), expected)
            )
    if failures:
        return failures
    fields = {
        ident: {mod[0]: mod[4] for mod in entries_by_id[ident][3]}
        for ident in expected_bases
    }
    for ident, duration in zip(
        WARGLAIVE_HUNTING_STUN_ABILITIES,
        (1.5, 2.5, 5.0, 6.0),
    ):
        if fields[ident].get("adur") != duration:
            failures.append(
                "hunting stun %s duration is not %.1f"
                % (ident, duration)
            )
    if fields["A110"].get("Iagi") != 15:
        failures.append("A110 agility is not 15")
    if fields["A111"].get("Isx1") != 1.0:
        failures.append("A111 attack speed is not +100%")
    charge = fields["A113"]
    for field_id, expected in {
        "Ncl2": 2,
        "Ncl3": 1,
        "Ncl6": b"warglaivecharge",
        "acdn": 5.0,
        "amcs": 70,
        "aite": 1,
    }.items():
        if charge.get(field_id) != expected:
            failures.append(
                "A113.%s is %r, expected %r"
                % (field_id, charge.get(field_id), expected)
            )
    if charge.get("aub1") != WARGLAIVE_CHARGE_DESCRIPTION.encode("utf-8"):
        failures.append("A113 tooltip does not match the classic charge contract")
    for field_id in ("utub", "ides"):
        tooltip = item.get(field_id)
        if not isinstance(tooltip, bytes):
            failures.append("I106.%s is missing" % field_id)
            continue
        text = tooltip.decode("utf-8", "replace")
        if WARGLAIVE_CHARGE_DESCRIPTION not in text:
            failures.append(
                "I106.%s is missing the classic charge contract" % field_id
            )
        if any(token in text for token in ("\r", "\n", "\\n")):
            failures.append("I106.%s contains raw line-break text" % field_id)
        color_count = len(re.findall(r"\|c[0-9a-fA-F]{8}", text))
        if color_count != text.count("|r"):
            failures.append("I106.%s has unbalanced color tags" % field_id)
        for token in (" +", "+ ", " -", "- ", " ×", "× "):
            if token in text:
                failures.append(
                    "I106.%s has forbidden spacing around a number" % field_id
                )
                break
    if any(
        token in WARGLAIVE_CHARGE_DESCRIPTION
        for token in ("\r", "\n", "\\n", "|n")
    ):
        failures.append("A113 tooltip contains a forbidden line break")
    for token in (" +", "+ ", " -", "- ", " ×", "× "):
        if token in WARGLAIVE_CHARGE_DESCRIPTION:
            failures.append(
                "A113 tooltip has forbidden spacing around a number"
            )
            break
    book = fields["A116"]
    if book.get("spb1") != b"A117":
        failures.append("A116 does not contain only A117")
    if book.get("spb3") != 1 or book.get("spb4") != 1:
        failures.append("A116 spellbook min/max is not 1")
    attack_levels = {
        mod[2]: mod[4]
        for mod in entries_by_id["A117"][3]
        if mod[0] == "Iatt"
    }
    if fields["A117"].get("alev") != 21:
        failures.append("A117 does not have 21 stack levels")
    expected_attack_levels = {
        level: (level - 1) * 15
        for level in range(1, 22)
    }
    if attack_levels != expected_attack_levels:
        failures.append("A117 stack attack growth is incorrect")
    stun = fields[WARGLAIVE_STUN_ABILITY]
    for field_id, expected in {
        "aare": 10.0,
        "Wrs1": 0.0,
        "adur": 5.0,
        "ahdu": 5.0,
        "acdn": 0.0,
        "amcs": 0,
        "aite": 0,
    }.items():
        if stun.get(field_id) != expected:
            failures.append(
                "%s.%s is %r, expected %r"
                % (
                    WARGLAIVE_STUN_ABILITY,
                    field_id,
                    stun.get(field_id),
                    expected,
                )
            )
    speed = fields[WARGLAIVE_TRUE_MAN_SPEED]
    if speed.get("Oae1") != 0.0 or speed.get("Oae2") != 2.0:
        failures.append("true-man endurance aura is not +200% attack speed")
    if speed.get("abuf") != WARGLAIVE_TRUE_MAN_BUFF.encode("ascii"):
        failures.append("true-man endurance aura has the wrong buff")
    for field_id in ("aart", "arar"):
        if speed.get(field_id) != TRUE_MAN_ICON.encode("utf-8"):
            failures.append(
                "true-man ability %s is not the Avatar icon" % field_id
            )
    true_man_book = fields[WARGLAIVE_TRUE_MAN_BOOK]
    expected_children = (
        WARGLAIVE_TRUE_MAN_SPEED + "," + WARGLAIVE_TRUE_MAN_IMMUNITY
    ).encode("ascii")
    if true_man_book.get("spb1") != expected_children:
        failures.append("true-man spellbook children are incorrect")
    if true_man_book.get("spb3") != 2 or true_man_book.get("spb4") != 2:
        failures.append("true-man spellbook min/max is not 2")
    if buff_file is None:
        failures.append("Warglaive true-man buff is missing")
    else:
        buffs = _object_fields(buff_file, "w3h")
        buff = buffs.get(WARGLAIVE_TRUE_MAN_BUFF)
        if buff is None:
            failures.append("Warglaive true-man buff object is missing")
        else:
            for field_id, expected in {
                "fnam": "真男人".encode("utf-8"),
                "ftip": "真男人".encode("utf-8"),
                "fube": "攻击速度+200%，法术免疫。".encode("utf-8"),
            }.items():
                if buff.get(field_id) != expected:
                    failures.append(
                        "%s.%s is not synchronized"
                        % (WARGLAIVE_TRUE_MAN_BUFF, field_id)
                    )
            if buff.get("fart") != TRUE_MAN_ICON.encode("utf-8"):
                failures.append("true-man buff does not use the Avatar icon")
    return failures


def _classic_engineering_tower_failures(
    bundle: ClassicBundle,
) -> list[str]:
    item_file = bundle.object_files.get("w3t")
    if item_file is None:
        return []
    items = _object_fields(item_file, "w3t")
    if TERMINAL_ITEM not in items:
        return []
    failures = []
    if EXCELLENT_TERMINAL_ITEM not in items:
        failures.append("I10D excellent engineering terminal is missing")
    unit_file = bundle.object_files.get("w3u")
    upgrade_file = bundle.object_files.get("w3q")
    ability_file = bundle.object_files.get("w3a")
    if unit_file is None or upgrade_file is None or ability_file is None:
        failures.append("engineering units, upgrades or abilities are missing")
        return failures
    units = _object_fields(unit_file, "w3u")
    upgrades = _object_fields(upgrade_file, "w3q")
    expected_units = {
        ENGINEERING.HUB_ID,
        ENGINEERING.EXCELLENT_HUB_ID,
        ENGINEERING.ROBOT_UNIT_ID,
        ENGINEERING.EXCELLENT_ROBOT_UNIT_ID,
        ENGINEERING.POWER_FOUNTAIN_SITE_ID,
        *(
            level_id
            for level_ids in ENGINEERING.TOWER_LEVEL_IDS.values()
            for level_id in level_ids
        ),
    }
    for ident in sorted(expected_units - set(units)):
        failures.append("engineering unit is missing: " + ident)
    fountain_site = units.get(ENGINEERING.POWER_FOUNTAIN_SITE_ID)
    if fountain_site is not None and fountain_site.get("uabi") != b"Avul":
        failures.append(
            "power fountain construction site must not have auras"
        )
    expected_tech = {
        *ENGINEERING.VISIBLE_TOWER_TECH_IDS,
        ENGINEERING.TOWER_AUTH_TECH_ID,
    }
    for ident in sorted(expected_tech - set(upgrades)):
        failures.append("engineering technology is missing: " + ident)
    if ENGINEERING.HUB_ID in units:
        expected = ",".join(ENGINEERING.ALPHA_HUB_TECH_IDS).encode("ascii")
        if units[ENGINEERING.HUB_ID].get("ures") != expected:
            failures.append("Alpha hub research list is incorrect")
    if ENGINEERING.EXCELLENT_HUB_ID in units:
        expected = ",".join(
            ENGINEERING.VISIBLE_TOWER_TECH_IDS
        ).encode("ascii")
        if units[ENGINEERING.EXCELLENT_HUB_ID].get("ures") != expected:
            failures.append("excellent hub research list is incorrect")
    for level_ids in ENGINEERING.TOWER_LEVEL_IDS.values():
        for ident in level_ids:
            fields = units.get(ident)
            if fields is None:
                continue
            applied_value = fields.get("upgr", b"")
            if not isinstance(applied_value, bytes):
                applied_value = str(applied_value).encode("ascii")
            applied = set(applied_value.decode("ascii").split(","))
            if not {
                ENGINEERING.TOWER_RANGE_TECH_ID,
                ENGINEERING.TOWER_RATE_TECH_ID,
            }.issubset(applied):
                failures.append(ident + " lacks range/rate technologies")
    _version, ability_entries = ITEM.read_objects_from_path(
        ability_file,
        "w3a",
    )
    a1b4 = next(
        (
            entry
            for entry in ability_entries
            if entry[2].replace("\0", "") == "A1B4"
        ),
        None,
    )
    if a1b4 is not None and a1b4[1].strip("\0") != "Ablo":
        failures.append("A1B4 robot overtime does not use Ablo")
    a1b2 = next(
        (
            entry
            for entry in ability_entries
            if entry[2].replace("\0", "") == "A1B2"
        ),
        None,
    )
    if a1b2 is not None and a1b2[1].strip("\0") != "ANba":
        failures.append("A1B2 black arrow does not use ANba")
    return failures


def _classic_wing_copy_failures(item_file: Path) -> list[str]:
    _version, entries = ITEM.read_objects_from_path(item_file, "w3t")
    by_id = {
        entry[2].replace("\0", ""): {
            mod[0]: mod[4] for mod in entry[3]
        }
        for entry in entries
        if entry[2].replace("\0", "")
    }
    present = set(WING_ITEMS) & set(by_id)
    if not present:
        return []
    if present != set(WING_ITEMS):
        return [
            "wing set is incomplete: missing "
            + ", ".join(sorted(set(WING_ITEMS) - present))
        ]

    failures: list[str] = []
    active_names = {
        "I100": "主动·暗影庇护",
        "I101": "主动·群体传送",
        "I102": "主动·闪烁",
        "I104": "主动·灰烬雷暴",
    }
    for ident in WING_ITEMS:
        fields = by_id[ident]
        tooltip_value = fields.get("utub")
        description_value = fields.get("ides")
        if not isinstance(tooltip_value, bytes):
            failures.append(ident + ": tooltip is missing")
            continue
        if tooltip_value != description_value:
            failures.append(ident + ": utub and ides differ")
        tooltip = tooltip_value.decode("utf-8", "replace")
        if fields.get("icla") != b"Artifact":
            failures.append(ident + ": item class is not Artifact")
        if not tooltip.startswith("|cffff8c00神器|r|n|n"):
            failures.append(ident + ": artifact header is missing")
        if tooltip.count("|cffff8c00神器|r") != 1:
            failures.append(ident + ": artifact header is duplicated")
        if any(
            token in tooltip
            for token in ("\r", "\n", "\\n", "|n|n|n")
        ):
            failures.append(ident + ": invalid line-break encoding")
        color_count = len(re.findall(r"\|c[0-9a-fA-F]{8}", tooltip))
        if color_count != tooltip.count("|r"):
            failures.append(ident + ": color tags are not balanced")
        active = active_names[ident]
        active_marker = "|cff66ccff" + active
        if active_marker not in tooltip:
            failures.append(ident + ": active description is incorrect")
        else:
            blue = re.search(
                r"\|cff66ccff(.*?)\|r",
                tooltip,
                re.DOTALL,
            )
            if blue is not None and (
                "|n" in blue.group(1)
                or "冷却" in blue.group(1)
                or "耗魔" in blue.group(1)
            ):
                failures.append(
                    ident + ": active description is split or repeats UI cost"
                )
        for passive in re.findall(
            r"\|cff5ddf26(.*?)\|r",
            tooltip,
            re.DOTALL,
        ):
            if "|n" in passive:
                failures.append(
                    ident + ": passive description contains an internal break"
                )
        if "|n|n|cffffcc00" not in tooltip or not tooltip.endswith("|r"):
            failures.append(ident + ": gold lore is missing")
        for token in (
            " +",
            "+ ",
            " -",
            "- ",
            " ×",
            "× ",
        ):
            if token in tooltip:
                failures.append(
                    ident + ": forbidden space around number/operator"
                )
                break
    demon = by_id["I102"].get("utub", b"").decode("utf-8", "replace")
    if "天神下凡" in demon:
        failures.append("I102: classic blink still claims Avatar")
    if "主动·闪烁：瞬间移动到最远1300的位置。" not in demon:
        failures.append("I102: classic blink description is incorrect")
    return failures


def _classic_wing_ability_copy_failures(ability_file: Path) -> list[str]:
    _version, entries = ITEM.read_objects_from_path(ability_file, "w3a")
    blink = next(
        (
            entry for entry in entries
            if entry[2].replace("\0", "") == "W024"
        ),
        None,
    )
    if blink is None:
        return []
    fields = {mod[0]: mod[4] for mod in blink[3]}
    failures: list[str] = []
    if fields.get("anam") != "闪烁".encode("utf-8"):
        failures.append("W024: ability name is not 闪烁")
    tooltip = fields.get("aub1", b"").decode("utf-8", "replace")
    if tooltip != "瞬间移动到指定地点，最远1300。":
        failures.append("W024: classic blink tooltip is incorrect")
    if "冷却" in tooltip:
        failures.append("W024: active tooltip repeats cooldown")
    return failures
