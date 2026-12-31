#!/usr/bin/env python3
"""Add the Warglaive of Azzinoth to the Reforged LotTemple 3.0 map.

The map is the canonical LostTempleLV_BladeMaster30.w3x produced by
build_lost_temple_30.py.  This patch adds:

* item I106, based on gcel;
* A110 (+15 agility) and A111 (+100% attack speed) as item passives;
* an independent A112 based on the native Aoas trigger, pointing at A114,
  an exact AHTs clone with only display text changed;
* a damage-event growth passive with a 1% chance to permanently grant
  1 agility without a cap;
* A113, a one-level Channel ability added/removed by equipment sync;
  scripted 0.05-second movement owns the 650-range terrain-crossing charge,
  per-target damage, and the custom A117/A118/B64B attack stack;
* the Warglaive icon and item-browser entries/aliases.
"""

from pathlib import Path
import argparse
import glob
import io
import os
import struct
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "war3map-injector"))
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(DOCTOR))

import mpq_patch  # noqa: E402
import objparse  # noqa: E402
import war3mpq  # noqa: E402
import alas_item_rules as ITEM_RULES  # noqa: E402
from PIL import Image, ImageOps  # noqa: E402
from doctor.data import objects as OBJ  # noqa: E402
from doctor.models import blpwrite  # noqa: E402


DEFAULT_MAP = (
    ROOT / "maps" / "port" / "lost_temple_30" / "LostTempleLV_BladeMaster30.w3x"
)
ICON_PATH = r"ReplaceableTextures\CommandButtons\BTNWarglaiveOfAzzinoth.blp"
DISABLED_ICON_PATH = (
    r"ReplaceableTextures\CommandButtonsDisabled\DISBTNWarglaiveOfAzzinoth.blp"
)
ICON_IMPORT_PATH = b"ReplaceableTextures/CommandButtons/BTNWarglaiveOfAzzinoth.blp"
DISABLED_ICON_IMPORT_PATH = (
    b"ReplaceableTextures/CommandButtonsDisabled/DISBTNWarglaiveOfAzzinoth.blp"
)
CHARGE_ICON_IMPORT_PATH = (
    b"ReplaceableTextures/CommandButtons/BTNGarrekCharge.blp"
)
CHARGE_DISABLED_IMPORT_PATH = (
    b"ReplaceableTextures/CommandButtonsDisabled/DISBTNGarrekCharge.blp"
)
CHARGE_ICON_SOURCE = (
    r"war3.w3mod:_de.w3mod:replaceabletextures\commandbuttons"
    r"\btnbatteringram.dds"
)
SOURCE_ICON_PATH = r"Textures\Warglaive of Azzinoth.blp"
CHARGE_ABILITY_ID = "A113"
CHARGE_STUN_ID = "A11A"
CHARGE_STUN_DURATION = 5.0
STACK_ATTACK_ID = "A117"
STACK_STATUS_ID = "A118"
STACK_BUFF_ID = "B64B"
JUDGMENT_ATTACK_ID = "A112"
JUDGMENT_WAVE_ID = "A114"
JUDGMENT_NORMAL_CHANCE = 30
JUDGMENT_HERO_CHANCE = 45
JUDGMENT_BACKUP_CHANCE = 30
JUDGMENT_CRITICAL_CHANCE = 45
JUDGMENT_BASE_DAMAGE = 100.0
JUDGMENT_WAVE_DAMAGE = 0.0

ITEM_ID = "I106"
AGILITY_ID = "A110"
SPEED_ID = "A111"
SPELLBOOK_ID = "A116"
ITEM_ABILITY_LIST = ",".join(
    (AGILITY_ID, SPEED_ID, JUDGMENT_ATTACK_ID)
)

ITEM_NAME = "\u57c3\u8f9b\u8bfa\u65af\u6218\u5203"
ATTACK_SPEED_BONUS = 1.0
ATTACK_SPEED_DESCRIPTION = "攻击速度+100%。"
JUDGMENT_NAME = "\u90aa\u5203\u88c1\u51b3"
JUDGMENT_WAVE_NAME = "\u90aa\u7130\u88c2\u6ce2"
JUDGMENT_AGI_MULT = 1.0
JUDGMENT_DESCRIPTION = (
    "普通攻击有%d%%概率触发，攻击英雄时为%d%%，暴击时为%d%%；"
    "释放一道邪焰裂波，对路径上的所有敌人造成%d点基础伤害，"
    "并额外造成等同于敏捷%d%%的伤害。" % (
        JUDGMENT_NORMAL_CHANCE,
        JUDGMENT_HERO_CHANCE,
        JUDGMENT_CRITICAL_CHANCE,
        int(JUDGMENT_BASE_DAMAGE),
        int(JUDGMENT_AGI_MULT * 100),
    )
)
ITEM_TOOLTIP = (
    "|cffff8c00\u795e\u5668|r|n|n"
    + (
        "+15敏捷，攻击速度+%d%%。|n"
        % int(ATTACK_SPEED_BONUS * 100)
    )
    + "|cff5ddf26" + JUDGMENT_NAME + "\uff1a" + JUDGMENT_DESCRIPTION
    + "|r|n"
    + "|cff5ddf26邪魂淬炼：基础攻击有2%概率永久提升1点敏捷。|r|n"
    + "|n"
    + "|cffffcc00这是卡多雷强大而可怕的恶魔猎手的标志性武器。"
    "刃锋经过邪能锻造，至今仍燃烧着永不熄灭的邪焰。|r"
)
ITEM_DESCRIPTION = ITEM_TOOLTIP
CHARGE_NAME = "冲锋"
CHARGE_ICON_PATH = (
    r"ReplaceableTextures\CommandButtons\BTNGarrekCharge.blp"
)
CHARGE_DISABLED_ICON_PATH = (
    r"ReplaceableTextures\CommandButtonsDisabled\DISBTNGarrekCharge.blp"
)
CHARGE_DESCRIPTION = "向目标方向冲锋，对沿途命中的敌人造成3×敏捷的伤害并眩晕5秒。冲锋距离为200+敏捷×10，最低600。每命中1个不同敌人，攻击力+15，最多20层，持续7秒。"
STACK_STATUS_TEXT = (
    "受到冲锋影响："
    "每命中1个不同敌人，攻击力+15，最多20层，持续7秒。"
)


def mod(field, value, typ=None, level=0, column=0):
    if typ is None:
        if isinstance(value, str):
            typ = objparse.T_STRING
        elif isinstance(value, float):
            typ = objparse.T_REAL
        else:
            typ = objparse.T_INT
    return [field, typ, level, column, value]


def warglaive_attack_speed_mods():
    mods = [
        mod("anam", ITEM_NAME),
        mod("ansf", "(\u57c3\u8f9b\u8bfa\u65af)"),
        mod("aart", ICON_PATH),
        mod("arar", ICON_PATH),
        mod("atp1", "\u57c3\u8f9b\u8bfa\u65af\u00b7\u901f\u5ea6"),
        mod("aub1", ATTACK_SPEED_DESCRIPTION),
        mod("alev", 1),
        mod("aite", 1),
        mod("aher", 0),
        mod(
            "Isx1",
            ATTACK_SPEED_BONUS,
            typ=objparse.T_UNREAL,
            level=1,
            column=1,
        ),
    ]
    return mods


def warglaive_ability_specs():
    judgment_attack_mods = [
        mod("anam", JUDGMENT_NAME),
        mod("ansf", "(\u57c3\u8f9b\u8bfa\u65af)"),
        mod("aart", ICON_PATH),
        mod("arar", ICON_PATH),
        mod("atp1", JUDGMENT_NAME, level=1),
        mod("aub1", JUDGMENT_DESCRIPTION, level=1),
        mod("alev", 1),
        mod("aite", 1),
        mod("aher", 0),
        mod("ahky", ""),
        mod("arhk", ""),
        mod("opp1", JUDGMENT_WAVE_ID, level=1, column=1),
        mod("opp2", 100, level=1, column=2),
        mod("opp3", 1, level=1, column=3),
        mod("oap1", JUDGMENT_NORMAL_CHANCE, level=1, column=4),
        mod("oap2", JUDGMENT_HERO_CHANCE, level=1, column=5),
        mod("oap3", JUDGMENT_BACKUP_CHANCE, level=1, column=6),
        mod("oap4", JUDGMENT_CRITICAL_CHANCE, level=1, column=7),
    ]
    judgment_wave_mods = [
        mod("anam", JUDGMENT_WAVE_NAME),
        mod("ansf", "(\u57c3\u8f9b\u8bfa\u65af)"),
        mod("aart", ICON_PATH),
        mod("arar", ICON_PATH),
        mod("atp1", JUDGMENT_WAVE_NAME, level=1),
        mod("aub1", JUDGMENT_DESCRIPTION, level=1),
        mod("Osh1", JUDGMENT_WAVE_DAMAGE, level=1, column=1),
    ]
    charge_mods = [
        mod("anam", CHARGE_NAME),
        mod("ansf", "(埃辛诺斯)"),
        mod("aart", CHARGE_ICON_PATH),
        mod("arar", CHARGE_ICON_PATH),
        mod("atp1", CHARGE_NAME, level=1),
        mod("aub1", CHARGE_DESCRIPTION, level=1),
        mod("alev", 1),
        mod("aite", 0),
        mod("aher", 0),
        mod("ahky", "C"),
        mod("arhk", ""),
        mod("aret", ""),
        mod("arac", "other"),
        mod("aord", "wglcharge"),
        mod(
            "aran",
            ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE,
            typ=objparse.T_UNREAL,
            level=1,
        ),
        mod("aare", 150.0, typ=objparse.T_UNREAL, level=1),
        mod("acdn", 16.0, level=1),
        mod("amcs", 70, level=1),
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
            typ=objparse.T_UNREAL,
            level=1,
            column=1,
        ),
        mod("Ncl2", 2, level=1, column=2),
        mod("Ncl3", 1, level=1, column=3),
        mod(
            "Ncl4",
            1.16,
            typ=objparse.T_UNREAL,
            level=1,
            column=4,
        ),
        mod("Ncl5", 0, level=1, column=5),
        mod("Ncl6", "wglcharge", level=1, column=6),
        mod("atar", "", level=1),
    ]
    charge_stun_mods = [
        mod("anam", CHARGE_NAME + "\u76d1\u7763"),
        mod("aart", ""),
        mod("arar", ""),
        mod("atp1", CHARGE_NAME + "\u76d1\u7763", level=1),
        mod("aub1", "", level=1),
        mod("alev", 1),
        mod("aite", 0),
        mod("aher", 0),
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
            typ=objparse.T_UNREAL,
            level=1,
        ),
        mod(
            "Wrs1",
            0.0,
            typ=objparse.T_UNREAL,
            level=1,
            column=1,
        ),
        mod(
            "adur",
            CHARGE_STUN_DURATION,
            typ=objparse.T_UNREAL,
            level=1,
        ),
        mod(
            "ahdu",
            CHARGE_STUN_DURATION,
            typ=objparse.T_UNREAL,
            level=1,
        ),
        mod("acdn", 0.0, typ=objparse.T_UNREAL, level=1),
        mod("amcs", 0, level=1),
    ]
    attack_mods = [
        mod("anam", "冲锋（攻击力）"),
        mod("aart", CHARGE_ICON_PATH),
        mod("arar", CHARGE_ICON_PATH),
        mod("alev", 20),
        mod("aite", 1),
        mod("aher", 0),
        mod("ahky", ""),
        mod("arhk", ""),
    ]
    attack_mods.extend(
        mod("Iatt", level * 15, level=level, column=1)
        for level in range(1, 21)
    )
    status_mods = [
        mod("anam", CHARGE_NAME),
        mod("aart", CHARGE_ICON_PATH),
        mod("arar", CHARGE_ICON_PATH),
        mod("atp1", CHARGE_NAME, level=1),
        mod("aub1", STACK_STATUS_TEXT, level=1),
        mod("alev", 1),
        mod("aite", 1),
        mod("aher", 0),
        mod("ahky", ""),
        mod("arhk", ""),
        mod("Oae1", 0.0, level=1, column=1),
        mod("Oae2", 0.0, level=1, column=2),
        mod("aare", 1.0, level=1),
        mod("atar", "self", level=1),
        mod("abuf", STACK_BUFF_ID, level=1),
    ]
    return (
        ("AHTj", JUDGMENT_ATTACK_ID, judgment_attack_mods),
        ("AHTs", JUDGMENT_WAVE_ID, judgment_wave_mods),
        ("ANcl", CHARGE_ABILITY_ID, charge_mods),
        ("AOws", CHARGE_STUN_ID, charge_stun_mods),
        ("AIat", STACK_ATTACK_ID, attack_mods),
        ("AOae", STACK_STATUS_ID, status_mods),
    )


def find_campaign(size):
    campaigns = glob.glob(r"H:\Games\War3\Campaigns\*.w3n")
    for path in campaigns:
        try:
            if os.path.getsize(path) == size:
                return Path(path)
        except OSError:
            pass
    raise RuntimeError("cannot find campaign with size %d" % size)


def read_campaign_icon():
    archive = war3mpq.MPQArchive(str(find_campaign(31503019)))
    try:
        data = archive.read_file(SOURCE_ICON_PATH)
    finally:
        archive.close()
    if not data or not data.startswith(b"BLP"):
        raise RuntimeError("Warglaive icon is missing or is not a BLP")
    return data


def normalized_tga(data, brightness, size=64):
    if len(data) < 18 or data[2] != 2:
        raise RuntimeError("BLPconv did not produce an uncompressed TGA")
    header = bytearray(data[:18])
    bits = header[16]
    if bits not in (24, 32):
        raise RuntimeError("unexpected TGA pixel depth %d" % bits)
    width, height = struct.unpack_from("<HH", header, 12)
    if width > size or height > size:
        raise RuntimeError("source icon is larger than %dx%d" % (size, size))
    step = bits // 8
    source = data[18:18 + width * height * step]
    canvas = bytearray(size * size * step)
    if step == 4:
        canvas[3::4] = b"\xff" * (size * size)
    x0 = (size - width) // 2
    y0 = (size - height) // 2
    for y in range(height):
        for x in range(width):
            src = (y * width + x) * step
            dst = ((y + y0) * size + x + x0) * step
            canvas[dst] = source[src] * brightness // 100
            canvas[dst + 1] = source[src + 1] * brightness // 100
            canvas[dst + 2] = source[src + 2] * brightness // 100
            if step == 4:
                canvas[dst + 3] = source[src + 3]
    struct.pack_into("<HH", header, 12, size, size)
    return bytes(header) + bytes(canvas)


def make_icons(source):
    blpconv = glob.glob(
        str(ROOT / "tools" / "war3-tools" / "**" / "BLPconv.exe"),
        recursive=True,
    )
    if not blpconv:
        raise RuntimeError("BLPconv.exe is required to build the disabled icon")
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        source_path = temp / "source.blp"
        normal_tga = temp / "normal.tga"
        normal_resized_tga = temp / "normal64.tga"
        disabled_tga = temp / "disabled.tga"
        normal_blp = temp / "normal.blp"
        disabled_blp = temp / "disabled.blp"
        source_path.write_bytes(source)
        subprocess.run(
            [blpconv[0], str(source_path), str(normal_tga)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        tga_data = normal_tga.read_bytes()
        normal_resized_tga.write_bytes(normalized_tga(tga_data, 100))
        disabled_tga.write_bytes(normalized_tga(tga_data, 35))
        subprocess.run(
            [blpconv[0], str(normal_resized_tga), str(normal_blp)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            [blpconv[0], str(disabled_tga), str(disabled_blp)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        normal = normal_blp.read_bytes()
        disabled = disabled_blp.read_bytes()
        if not normal.startswith(b"BLP") or not disabled.startswith(b"BLP"):
            raise RuntimeError("Warglaive icon conversion did not produce BLP files")
        return normal, disabled


def make_charge_icons():
    game = OBJ.GameBase(locale="zhcn", balance=None)
    data = game.casc.read_data(CHARGE_ICON_SOURCE)
    icon = Image.open(io.BytesIO(data)).convert("RGBA")
    icon = icon.resize((64, 64), Image.Resampling.LANCZOS)
    disabled = ImageOps.grayscale(icon)
    disabled = disabled.point(lambda px: int(px * 0.35))
    disabled = disabled.convert("RGBA")
    disabled.putalpha(icon.getchannel("A"))
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        normal_path = temp / "normal.blp"
        disabled_path = temp / "disabled.blp"
        blpwrite.save_blp(icon, str(normal_path), mipmaps=False)
        blpwrite.save_blp(disabled, str(disabled_path), mipmaps=False)
        normal = normal_path.read_bytes()
        disabled_bytes = disabled_path.read_bytes()
    if not normal.startswith(b"BLP") or not disabled_bytes.startswith(b"BLP"):
        raise RuntimeError("Garrek charge icon conversion did not produce BLP")
    return normal, disabled_bytes


def upsert(custom, old, new, mods):
    updated = [entry for entry in custom if entry["new"] != new]
    updated.append({"old": old, "new": new, "mods": mods})
    return updated


def load_warglaive_runtime():
    runtime_dir = ROOT / "scripts" / "warglaive"
    return (
        (runtime_dir / "g.j").read_text(encoding="utf-8"),
        (runtime_dir / "f.j").read_text(encoding="utf-8"),
    )


def patch_objects(map_path):
    archive = war3mpq.MPQArchive(str(map_path))
    try:
        raw = {
            ext: archive.read_file("war3map." + ext)
            for ext in ("w3a", "w3h", "w3t", "imp")
        }
    finally:
        archive.close()
    for ext in ("w3a", "w3h", "w3t"):
        if not raw[ext]:
            raise RuntimeError("missing war3map." + ext)

    parsed = {
        ext: objparse.read_bytes(raw[ext], ext)
        for ext in ("w3a", "w3h", "w3t")
    }
    versions = {ext: parsed[ext][0] for ext in parsed}
    originals = {ext: parsed[ext][1] for ext in parsed}
    customs = {ext: list(parsed[ext][2]) for ext in parsed}

    occupied = {
        entry["new"]
        for entries in customs.values()
        for entry in entries
    }
    our_ids = {
        ITEM_ID,
        AGILITY_ID,
        SPEED_ID,
        SPELLBOOK_ID,
        JUDGMENT_ATTACK_ID,
        JUDGMENT_WAVE_ID,
        CHARGE_ABILITY_ID,
        CHARGE_STUN_ID,
        STACK_ATTACK_ID,
        STACK_STATUS_ID,
    }
    conflicts = sorted(occupied & our_ids)
    if conflicts:
        print("replacing existing Warglaive object IDs:", ", ".join(conflicts))

    ability_mods = [
        mod("anam", ITEM_NAME),
        mod("ansf", "(\u57c3\u8f9b\u8bfa\u65af)"),
        mod("aart", ICON_PATH),
        mod("arar", ICON_PATH),
        mod("atp1", "\u57c3\u8f9b\u8bfa\u65af\u00b7\u654f\u6377"),
        mod("aub1", "\u6c38\u4e45\u63d0\u9ad8 15 \u70b9\u654f\u6377\u3002"),
        mod("alev", 1),
        mod("aite", 1),
        mod("aher", 0),
        mod("Iagi", 15, level=1, column=1),
    ]
    customs["w3a"] = upsert(customs["w3a"], "AIa1", AGILITY_ID, ability_mods)

    speed_mods = warglaive_attack_speed_mods()
    customs["w3a"] = upsert(customs["w3a"], "AIsx", SPEED_ID, speed_mods)

    spellbook_mods = [
        mod("anam", "[\u4e66]\u57c3\u8f9b\u8bfa\u65af\u6218\u5203"),
        mod("aart", ICON_PATH),
        mod("arar", ICON_PATH),
        mod("alev", 1),
        mod("aite", 1),
        mod("aher", 0),
        mod("spb1", ",".join((AGILITY_ID, SPEED_ID)), level=1, column=1),
        mod("spb5", "spellbook", level=1, column=5),
        mod("spb3", 12, level=1, column=3),
        mod("spb4", 12, level=1, column=4),
    ]
    customs["w3a"] = upsert(customs["w3a"], "Aspb", SPELLBOOK_ID, spellbook_mods)
    customs["w3a"] = [
        entry for entry in customs["w3a"]
        if entry["new"] not in ("A112", "A114", "A115")
    ]

    for base_id, ident, ability_mods in warglaive_ability_specs():
        if base_id == ident:
            continue
        else:
            customs["w3a"] = upsert(
                customs["w3a"], base_id, ident, ability_mods
            )

    customs["w3h"] = [
        entry for entry in customs["w3h"]
        if entry["new"] not in ("B647", "BUbr")
    ]
    buff_mods = [
        mod("fnam", CHARGE_NAME),
        mod("ftip", CHARGE_NAME),
        mod("fube", STACK_STATUS_TEXT),
        mod("fart", CHARGE_ICON_PATH),
    ]
    customs["w3h"] = upsert(
        customs["w3h"], "BHab", STACK_BUFF_ID, buff_mods
    )

    item_mods = [
        mod("unam", "|cffff8c00" + ITEM_NAME + "|r"),
        mod("utip", ITEM_NAME),
        mod("utub", ITEM_TOOLTIP),
        mod("ides", ITEM_DESCRIPTION),
        mod("iabi", ITEM_ABILITY_LIST),
        mod("icid", ""),
        mod("iico", ICON_PATH),
        mod("icla", "Artifact"),
        mod("ilev", 8),
        mod("igol", 1000),
        mod("ihtp", 75),
        mod("idro", 1),
        mod("ipaw", 0),
    ]
    customs["w3t"] = upsert(customs["w3t"], "gcel", ITEM_ID, item_mods)

    output = {}
    for ext in ("w3a", "w3h", "w3t"):
        output["war3map." + ext] = objparse.build_bytes(
            versions[ext], originals[ext], customs[ext], ext
        )

    imp = bytearray(raw["imp"])
    version, count = struct.unpack_from("<ii", imp, 0)
    if version not in (1, 2):
        raise RuntimeError("unexpected war3map.imp version %d" % version)
    added = [
        path
        for path in (
            ICON_IMPORT_PATH,
            DISABLED_ICON_IMPORT_PATH,
            CHARGE_ICON_IMPORT_PATH,
            CHARGE_DISABLED_IMPORT_PATH,
        )
        if path not in imp
    ]
    if added:
        struct.pack_into("<i", imp, 4, count + len(added))
        for path in added:
            imp += b"\x0d" + path + b"\x00"
    source_icon = read_campaign_icon()
    output[ICON_PATH], output[DISABLED_ICON_PATH] = make_icons(source_icon)
    (
        output[CHARGE_ICON_PATH],
        output[CHARGE_DISABLED_ICON_PATH],
    ) = make_charge_icons()
    output["war3map.imp"] = bytes(imp)
    return output


def patch_script(data):
    # The item-browser section assembled by the LT30 build uses LF even though
    # the base Blizzard script still has a few CRLF line endings near the top.
    newline = b"\n"
    item_anchor = (
        b"        set ib_itemCustom[275] = 1" + newline
        + b"        set ib_itemCount = 276" + newline
    )
    item_block = newline.join(
        (
            b"        set ib_itemList[276] = 'I106'",
            b'        set ib_itemName[276] = "'
            + ITEM_NAME.encode("utf-8")
            + b'"',
            b'        set ib_itemNameGbk[276] = "'
            + ITEM_NAME.encode("gbk")
            + b'"',
            b"        set ib_itemCustom[276] = 1",
        )
    )
    if data.count(item_anchor) == 1:
        replacement = (
            b"        set ib_itemCustom[275] = 1" + newline
            + item_block + newline
            + b"        set ib_itemCount = 277" + newline
        )
        data = data.replace(item_anchor, replacement, 1)
    elif not (
        data.count(b"        set ib_itemList[276] = 'I106'") == 1
        and data.count(b"        set ib_itemCount = 277") == 1
    ):
        raise RuntimeError("unexpected item-browser tail")

    alias_anchor = (
        b'        if name == ib_addName or IB_StrEqCI(IB_IdStr(ib_itemList[ib_addIdx]), '
        b'ib_addName) or (ib_addIdx == 273 and IB_StrEqCI(ib_addName, "bag")) '
        b'or (ib_addIdx == 274 and (IB_StrEqCI(ib_addName, "hand") or '
        b'IB_StrEqCI(ib_addName, "akhand"))) or (ib_addIdx == 275 and '
        b'(IB_StrEqCI(ib_addName, "frost") or IB_StrEqCI(ib_addName, "frostmourne"))) then'
        + newline
    )
    if data.count(alias_anchor) == 1:
        alias_replacement = alias_anchor[:-len(b" then" + newline)] + (
            b' or (ib_addIdx == 276 and (IB_StrEqCI(ib_addName, "warglaive") '
            b'or IB_StrEqCI(ib_addName, "glaive") or '
            b'IB_StrEqCI(ib_addName, "eggblade") or '
            b'IB_StrEqCI(ib_addName, "azzinoth"))) then'
            + newline
        )
        data = data.replace(alias_anchor, alias_replacement, 1)
    elif data.count(b'IB_StrEqCI(ib_addName, "warglaive")') != 1:
        raise RuntimeError("unexpected item-browser alias block")

    protect_anchor = (
        b"    elseif abilId == 'AIsw' or abilId == 'AIsx' or abilId == 'AIsz' "
        b"or abilId == 'AIt6' or abilId == 'AIt9' or abilId == 'AIta' "
        b"or abilId == 'AItb' or abilId == 'AItc' then"
        + newline
    )
    protect_line = (
        b"    elseif abilId == 'A110' or abilId == 'A111' or abilId == 'A112' or abilId == 'A114' or abilId == 'AHTj' or abilId == 'AHTs' or abilId == 'A116' or abilId == 'A117' or abilId == 'A118' or abilId == 'A11A' then"
    )
    old_protect_lines = (
        b"    elseif abilId == 'A110' or abilId == 'A111' or abilId == 'A116' then",
        b"    elseif abilId == 'A110' or abilId == 'A111' or abilId == 'A116' or abilId == 'A117' or abilId == 'A118' then",
        b"    elseif abilId == 'A110' or abilId == 'A111' or abilId == 'A115' then",
        b"    elseif abilId == 'A110' or abilId == 'A111' or abilId == 'AHTj' or abilId == 'AHTs' or abilId == 'A116' or abilId == 'A117' or abilId == 'A118' then",
        b"    elseif abilId == 'A110' or abilId == 'A111' or abilId == 'A112' or abilId == 'A114' or abilId == 'AHTj' or abilId == 'AHTs' or abilId == 'A116' or abilId == 'A117' or abilId == 'A118' then",
        b"    elseif abilId == 'A110' or abilId == 'A111' or abilId == 'A112' or abilId == 'AHTj' or abilId == 'AHTs' or abilId == 'A116' or abilId == 'A117' or abilId == 'A118' then",
    )
    if data.count(protect_line) == 1:
        pass
    elif any(data.count(old_protect_line) == 1 for old_protect_line in old_protect_lines):
        old_protect_line = next(
            line for line in old_protect_lines if data.count(line) == 1
        )
        data = data.replace(old_protect_line, protect_line, 1)
    elif data.count(protect_anchor) == 1:
        protect_replacement = (
            protect_line
            + newline
            + b"        return true" + newline
            + protect_anchor
        )
        data = data.replace(protect_anchor, protect_replacement, 1)
    else:
        raise RuntimeError("unexpected item-ability protection block")

    globals_text, functions_text = load_warglaive_runtime()
    globals_code = globals_text.replace("\n", "\r\n").encode("utf-8")
    if b"hashtable WGL_STACK_TIMER_HT = null" not in data:
        old_globals_start = data.find(b"    boolean WGL_INITED = false")
        if old_globals_start < 0:
            old_globals_start = data.find(b"    timer WGL_SYNC_TIMER = null")
        if old_globals_start >= 0:
            globals_end = data.find(b"endglobals", old_globals_start)
            if globals_end < 0:
                raise RuntimeError("unexpected Warglaive globals block")
            data = (
                data[:old_globals_start]
                + globals_code
                + b"\r\n"
                + data[globals_end:]
            )
        else:
            globals_end = b"endglobals\r\n"
            if data.count(globals_end) != 1:
                raise RuntimeError("unexpected JASS globals block")
            data = data.replace(globals_end, globals_code + globals_end, 1)

    main_anchor = b"function main takes nothing returns nothing\r\n"
    if data.count(main_anchor) != 1:
        raise RuntimeError("unexpected JASS main function")
    old_marker = (
        b"//============================================================================\r\n"
        b"// WARGLAIVE OF AZZINOTH - SKILL BAR CHARGE\r\n"
    )
    sync_marker = (
        b"//============================================================================\r\n"
        b"// WARGLAIVE OF AZZINOTH - REFORGED EQUIPMENT SYNC\r\n"
    )
    new_marker = (
        b"//============================================================================\r\n"
        b"// WARGLAIVE OF AZZINOTH - SCRIPTED BARBARIC CHARGE\r\n"
    )
    block_start = data.find(old_marker)
    if block_start < 0:
        block_start = data.find(sync_marker)
    if block_start < 0:
        block_start = data.find(new_marker)
    functions = functions_text.replace("\n", "\r\n").encode("utf-8")
    main_pos = data.find(main_anchor)
    if block_start >= 0 and block_start < main_pos:
        data = data[:block_start] + functions + b"\r\n" + data[main_pos:]
    else:
        data = data.replace(
            main_anchor, functions + b"\r\n" + main_anchor, 1
        )

    init_call = b"    call WGL_Init(  )\r\n"
    if init_call not in data:
        custom_init = b"    call InitCustomTriggers(  )\r\n"
        if data.count(custom_init) != 1:
            raise RuntimeError("unexpected InitCustomTriggers call")
        data = data.replace(custom_init, init_call + custom_init, 1)
    return data


def assert_patched(archive):
    checks = {}
    for ext in ("w3a", "w3h", "w3t"):
        data = archive.read_file("war3map." + ext)
        if not data:
            raise RuntimeError("missing war3map." + ext)
        _version, _original, custom = objparse.read_bytes(data, ext)
        checks[ext] = custom

    item = next(entry for entry in checks["w3t"] if entry["new"] == ITEM_ID)
    item_fields = {entry[0]: entry[4] for entry in item["mods"]}
    expected_item = {
        "iabi": ITEM_ABILITY_LIST,
        "iico": ICON_PATH,
        "icid": "",
        "icla": "Artifact",
        "ilev": 8,
        "ides": ITEM_DESCRIPTION,
        "idro": 1,
        "ipaw": 0,
    }
    for field, expected in expected_item.items():
        if item_fields.get(field) != expected:
            raise RuntimeError("%s.%s is %r, expected %r" %
                               (ITEM_ID, field, item_fields.get(field), expected))
    if item_fields["iabi"] != ITEM_ABILITY_LIST:
        raise RuntimeError(
            "item must expose agility, fixed speed, and judgment"
        )
    item_tooltip = item_fields["utub"]
    for required in ("2%", "\u6c38\u4e45\u63d0\u5347 1 \u70b9\u654f\u6377"):
        if required not in item_tooltip:
            raise RuntimeError("item tooltip lacks " + required)
    if "\u96f7\u970d\u51b2\u950b" in item_tooltip:
        raise RuntimeError("item tooltip must not duplicate the skill-bar entry")

    by_id = {entry["new"]: entry for entry in checks["w3a"]}
    expected_abilities = {
        AGILITY_ID: ("AIa1", "Iagi", 15),
        SPELLBOOK_ID: ("Aspb", "spb1", "A110,A111"),
    }
    for ability_id, (base, field, expected) in expected_abilities.items():
        entry = by_id.get(ability_id)
        if entry is None or entry["old"] != base:
            raise RuntimeError("missing %s based on %s" % (ability_id, base))
        fields = {item[0]: item[4] for item in entry["mods"]}
        actual = fields.get(field)
        if isinstance(expected, str):
            if actual != expected:
                raise RuntimeError("%s.%s is %r, expected %r" %
                                   (ability_id, field, actual, expected))
        elif actual is None or abs(float(actual) - float(expected)) > 0.0001:
            raise RuntimeError("%s.%s is %r, expected %r" %
                               (ability_id, field, actual, expected))

    speed = by_id.get(SPEED_ID)
    if speed is None or speed["old"] != "AIsx":
        raise RuntimeError("missing %s based on AIsx" % SPEED_ID)
    speed_fields = {item[0]: item[4] for item in speed["mods"]}
    speed_levels = {
        item[2]: item[4]
        for item in speed["mods"]
        if item[0] == "Isx1"
    }
    speed_types = {
        item[1]
        for item in speed["mods"]
        if item[0] == "Isx1"
    }
    if speed_types != {objparse.T_UNREAL}:
        raise RuntimeError(
            "%s.Isx1 must use unreal(2), got %r" %
            (SPEED_ID, sorted(speed_types))
        )
    if speed_fields.get("alev") != 1:
        raise RuntimeError(
            "%s.alev is %r, expected %r" %
            (SPEED_ID, speed_fields.get("alev"), 1)
        )
    if len(speed_levels) != 1:
        raise RuntimeError("%s attack-speed level count is not one" % SPEED_ID)
    if abs(float(speed_levels.get(1, -1)) - ATTACK_SPEED_BONUS) > 0.0001:
        raise RuntimeError("%s attack speed is not +100%%" % SPEED_ID)
    if speed_fields.get("aite") != 1:
        raise RuntimeError("%s is not an item passive" % SPEED_ID)
    if ATTACK_SPEED_DESCRIPTION not in speed_fields.get("aub1", ""):
        raise RuntimeError("%s tooltip lacks dynamic attack speed" % SPEED_ID)

    judgment = by_id.get(JUDGMENT_ATTACK_ID)
    if judgment is None or judgment["old"] != "AHTj":
        raise RuntimeError("A112 must use the native Aoas trigger as its base")
    judgment_fields = {item[0]: item[4] for item in judgment["mods"]}
    expected_judgment = {
        "opp1": JUDGMENT_WAVE_ID,
        "opp2": 100,
        "opp3": 1,
        "oap1": JUDGMENT_NORMAL_CHANCE,
        "oap2": JUDGMENT_HERO_CHANCE,
        "oap3": JUDGMENT_BACKUP_CHANCE,
        "oap4": JUDGMENT_CRITICAL_CHANCE,
        "aite": 1,
        "alev": 1,
    }
    for field, expected in expected_judgment.items():
        if judgment_fields.get(field) != expected:
            raise RuntimeError(
                "A112.%s is %r, expected %r"
                % (field, judgment_fields.get(field), expected)
            )

    judgment_wave = by_id.get(JUDGMENT_WAVE_ID)
    if judgment_wave is None or judgment_wave["old"] != "AHTs":
        raise RuntimeError("A114 must be an exact AHTs clone")
    judgment_wave_fields = {
        item[0]: item[4] for item in judgment_wave["mods"]
    }
    if (
        abs(
            float(judgment_wave_fields.get("Osh1", -1.0))
            - JUDGMENT_WAVE_DAMAGE
        )
        > 0.0001
    ):
        raise RuntimeError(
            "A114 base damage is %r, expected %r"
            % (judgment_wave_fields.get("Osh1"), JUDGMENT_WAVE_DAMAGE)
        )
    forbidden_wave_fields = set(judgment_wave_fields) & {
        "Osh2", "Osh3", "Osh4", "aare", "aran",
        "acdn", "amcs", "aani", "atar", "aite", "aher",
    }
    if forbidden_wave_fields:
        raise RuntimeError(
            "A114 must not override gameplay fields: %s"
            % ", ".join(sorted(forbidden_wave_fields))
        )

    for native_id in ("AHTj", "AHTs"):
        if native_id in by_id:
            raise RuntimeError(
                "native %s must remain inherited from game data" % native_id
            )
    if "A119" in by_id:
        raise RuntimeError("obsolete native growth ability A119 remains")

    charge = by_id.get(CHARGE_ABILITY_ID)
    if charge is None or charge["old"] != "ANcl":
        raise RuntimeError("A113 must be based on ANcl")
    charge_fields = {item[0]: item[4] for item in charge["mods"]}
    expected_charge = {
        "ahky": "C",
        "aite": 0,
        "alev": 1,
        "Ncl1": 1.16,
        "Ncl2": 2,
        "Ncl3": 1,
        "Ncl4": 1.16,
        "Ncl5": 0,
        "Ncl6": "wglcharge",
        "aord": "wglcharge",
        "aran": ITEM_RULES.WARGLAIVE_CHARGE_CAST_RANGE,
        "acdn": 16.0,
        "amcs": 70,
        "aart": CHARGE_ICON_PATH,
        "arar": CHARGE_ICON_PATH,
        "atp1": CHARGE_NAME,
        "aub1": CHARGE_DESCRIPTION,
        "atar": "",
    }
    for field, expected in expected_charge.items():
        actual = charge_fields.get(field)
        if isinstance(expected, float):
            if actual is None or abs(float(actual) - expected) > 0.0001:
                raise RuntimeError("A113.%s is %r, expected %r" %
                                   (field, actual, expected))
        elif actual != expected:
            raise RuntimeError("A113.%s is %r, expected %r" %
                               (field, actual, expected))
    for field in ("abuf", "chr1", "chr2", "ubr1", "ubr2", "ubr3"):
        if field in charge_fields:
            raise RuntimeError("A113 must not depend on native AUbr field " + field)

    charge_stun = by_id.get(CHARGE_STUN_ID)
    if charge_stun is None or charge_stun["old"] != "AOws":
        raise RuntimeError("A11A must be based on AOws")
    charge_stun_fields = {
        item[0]: item[4] for item in charge_stun["mods"]
    }
    expected_charge_stun = {
        "aart": "",
        "arar": "",
        "aite": 0,
        "aher": 0,
        "ahky": "",
        "arhk": "",
        "acat": "",
        "aeat": "",
        "amat": "",
        "atar": "ground,air,enemy,neutral,vulnerable",
        "aare": 10.0,
        "Wrs1": 0.0,
        "adur": CHARGE_STUN_DURATION,
        "ahdu": CHARGE_STUN_DURATION,
        "acdn": 0.0,
        "amcs": 0,
        "alev": 1,
    }
    for field, expected in expected_charge_stun.items():
        actual = charge_stun_fields.get(field)
        if isinstance(expected, float):
            if actual is None or abs(float(actual) - expected) > 0.0001:
                raise RuntimeError(
                    "A11A.%s is %r, expected %r"
                    % (field, actual, expected)
                )
        elif actual != expected:
            raise RuntimeError(
                "A11A.%s is %r, expected %r"
                % (field, actual, expected)
            )

    attack = by_id.get(STACK_ATTACK_ID)
    if attack is None or attack["old"] != "AIat":
        raise RuntimeError("A117 must be based on AIat")
    attack_fields = {item[0]: item[4] for item in attack["mods"]}
    if attack_fields.get("aite") != 1:
        raise RuntimeError("A117 must use the green item attack bonus")
    if attack_fields.get("ahky") != "":
        raise RuntimeError("A117 must not expose a command-card hotkey")
    attack_levels = {
        item[2]: item[4]
        for item in attack["mods"]
        if item[0] == "Iatt" and item[3] == 1
    }
    expected_attack_levels = {
        level: level * 15 for level in range(1, 21)
    }
    if attack_levels != expected_attack_levels:
        raise RuntimeError("A117 does not contain 15..300 green attack levels")

    status = by_id.get(STACK_STATUS_ID)
    if status is None or status["old"] != "AOae":
        raise RuntimeError("A118 must be based on AOae")
    status_fields = {item[0]: item[4] for item in status["mods"]}
    for field, expected in (
        ("abuf", STACK_BUFF_ID),
        ("Oae1", 0.0),
        ("Oae2", 0.0),
        ("ahky", ""),
    ):
        actual = status_fields.get(field)
        if isinstance(expected, float):
            if actual is None or abs(float(actual) - expected) > 0.0001:
                raise RuntimeError("A118.%s is %r, expected %r" %
                                   (field, actual, expected))
        elif actual != expected:
            raise RuntimeError("A118.%s is %r, expected %r" %
                               (field, actual, expected))

    for removed in ("A115",):
        if removed in by_id:
            raise RuntimeError("obsolete armour object remains: %s" % removed)
    buffs = {entry["new"]: entry for entry in checks["w3h"]}
    for removed in ("B647", "BUbr"):
        if removed in buffs:
            raise RuntimeError("obsolete native charge buff remains: " + removed)
    stack_buff = buffs.get(STACK_BUFF_ID)
    if stack_buff is None or stack_buff["old"] != "BHab":
        raise RuntimeError("B64B must be an independent BHab custom buff")
    stack_buff_fields = {item[0]: item[4] for item in stack_buff["mods"]}
    for field, expected in (
        ("fnam", CHARGE_NAME),
        ("ftip", CHARGE_NAME),
        ("fube", STACK_STATUS_TEXT),
        ("fart", CHARGE_ICON_PATH),
    ):
        if stack_buff_fields.get(field) != expected:
            raise RuntimeError("B64B.%s is not synchronized" % field)

    script = archive.read_file("war3map.j") or b""
    for token in (
        b"set ib_itemList[276] = 'I106'",
        b"set ib_itemCount = 277",
        b'IB_StrEqCI(ib_addName, "warglaive")',
        b"abilId == 'A110' or abilId == 'A111' or abilId == 'A112' or abilId == 'A114' or abilId == 'AHTj' or abilId == 'AHTs' or abilId == 'A116' or abilId == 'A117' or abilId == 'A118' or abilId == 'A11A'",
        b"function WGL_Init takes nothing returns nothing",
        b"function WGL_OnGrowthAttack takes nothing returns nothing",
        b"BlzGetEventIsAttack()",
        b"EVENT_PLAYER_UNIT_DAMAGED",
        b"EVENT_PLAYER_HERO_LEVEL",
        b"SetHeroAgi(attacker, GetHeroAgi(attacker, false) + 1, true)",
        b"call WGL_Init(  )",
        b"function WGL_SyncUnit takes unit u returns nothing",
        b"function WGL_HideItemPassives takes unit u returns nothing",
        b"call BlzUnitHideAbility(u, 'A110', true)",
        b"call BlzUnitHideAbility(u, 'A111', true)",
        b"call BlzUnitHideAbility(u, 'A112', true)",
        b"call UnitAddAbility(u, 'A113')",
        b"call UnitRemoveAbility(u, 'A113')",
        b"set u = GetTriggerUnit()",
        b"BlzGetUnitAbilityCooldownRemaining(u, 'A113')",
        b"call SaveReal(WGL_COOLDOWN_HT, unitId, 0, TimerGetElapsed(WGL_COOLDOWN_CLOCK) + cooldownRemaining)",
        b"call BlzStartUnitAbilityCooldown(u, 'A113', cooldownRemaining)",
        b"function WGL_OnItemEvent takes nothing returns nothing",
        b"call WGL_ScheduleSync(u)",
        b"call TimerStart(t, 0.05, false, function WGL_DeferredSync)",
        b"function WGL_OnChargePoint takes unit caster, real targetX, real targetY, boolean consumeMana returns nothing",
        b"if not WGL_HasWarglaive(caster) then",
        b"call BlzStartUnitAbilityCooldown(caster, 'A113', WGL_CHARGE_COOLDOWN)",
        b"function WGL_OnCharge takes nothing returns nothing",
        b"function WGL_OnChargeOrder takes nothing returns nothing",
        b'GetIssuedOrderId() == OrderId("wglcharge")',
        b"GetUnitAbilityLevel(caster, 'A113') > 0 and WGL_HasWarglaive(caster)",
        b"function WGL_ChargeTick takes nothing returns nothing",
        b"function WGL_BeginChargeTick takes nothing returns nothing",
        b"function WGL_FinishCharge takes timer t returns nothing",
        b"function WGL_AddChargeStack takes unit u returns nothing",
        b"function WGL_StunChargeVictim takes unit caster, unit victim returns nothing",
        b"function WGL_StackTick takes nothing returns nothing",
        b"integer WGL_STUN_DUMMY_TYPE = 'n100'",
        b"integer WGL_CHARGE_STUN_ABILITY = 'A11A'",
        b"CreateUnit(GetOwningPlayer(caster), WGL_STUN_DUMMY_TYPE, GetUnitX(victim), GetUnitY(victim), 0.0)",
        b"call ShowUnit(dummy, false)",
        b"call UnitAddAbility(dummy, WGL_CHARGE_STUN_ABILITY)",
        b'call IssueImmediateOrder(dummy, "stomp")',
        b"call UnitApplyTimedLife(dummy, 'BTLF', 0.50)",
        b"call WGL_StunChargeVictim(caster, victim)",
        b"call BlzUnitHideAbility(u, 'A117', true)",
        b"call BlzUnitHideAbility(u, 'A118', true)",
        b'call IssueImmediateOrder(caster, "stop")',
        b"I2R(GetHeroAgi(caster, true)) * 3.0",
        b"set traveled = I2R(step) * WGL_CHARGE_STEP",
        b"not IsUnitInGroup(victim, hitGroup)",
        b"call WGL_AddChargeStack(caster)",
        b"real WGL_CHARGE_BASE_DISTANCE = 200.0",
        b"real WGL_CHARGE_AGI_MULT = 10.0",
        b"real WGL_CHARGE_MAX_DISTANCE = 1200.0",
        b"real WGL_CHARGE_MIN_DISTANCE = 600.0",
        b"real WGL_CHARGE_CAST_WINDOW = 1.17",
        b"set chargeDistance = RMinBJ(WGL_CHARGE_MAX_DISTANCE, RMaxBJ(WGL_CHARGE_MIN_DISTANCE, WGL_CHARGE_BASE_DISTANCE + I2R(GetHeroAgi(caster, true)) * WGL_CHARGE_AGI_MULT))",
        b"real WGL_CHARGE_STEP = 50.0",
        b"real WGL_CHARGE_INTERVAL = 0.05",
        b"real WGL_CHARGE_RADIUS = 150.0",
        b"real WGL_CHARGE_COOLDOWN = 16.0",
        b"real WGL_STACK_DURATION = 7.0",
        b"if WGL_ITEM_ACTIVE then",
        b"call SetUnitAnimation(caster, \"spell\")",
        b"call QueueUnitAnimation(caster, \"stand\")",
        b"call TimerStart(t, leadIn, false, function WGL_BeginChargeTick)",
        b"call TimerStart(t, WGL_CHARGE_INTERVAL, true, function WGL_ChargeTick)",
        b"call TriggerRegisterAnyUnitEventBJ(WGL_CAST_TRIGGER, EVENT_PLAYER_UNIT_SPELL_EFFECT)",
        b"call TriggerAddAction(WGL_CAST_TRIGGER, function WGL_OnCharge)",
        b"call TriggerRegisterAnyUnitEventBJ(WGL_ORDER_TRIGGER, EVENT_PLAYER_UNIT_ISSUED_POINT_ORDER)",
        b"call TriggerAddAction(WGL_ORDER_TRIGGER, function WGL_OnChargeOrder)",
        b"call SetUnitPathing(caster, false)",
        b"call SetUnitPathing(caster, true)",
        b"call PauseUnit(caster, true)",
        b"call PauseUnit(caster, false)",
        b"StormfallRed.mdx",
        b"war3campImported\\DemonBoltImpactSilent.mdx",
        b"call TriggerRegisterAnyUnitEventBJ(itemTrigger, EVENT_PLAYER_UNIT_PICKUP_ITEM)",
        b"UnitHasItemOfTypeBJ(u, 'I106')",
        b"BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(8))",
        b"boolean WGL_INITED = false",
    ):
        if script.count(token) < 1:
            raise RuntimeError("script token missing: %r" % token)
    for token in (
        b"function WGL_Init takes nothing returns nothing",
        b"call WGL_Init(  )",
        b"real WGL_CHARGE_BASE_DISTANCE = 200.0",
        b"real WGL_CHARGE_MAX_DISTANCE = 1200.0",
        b"real WGL_CHARGE_MIN_DISTANCE = 600.0",
        b"real WGL_CHARGE_CAST_WINDOW = 1.17",
        b"hashtable WGL_STACK_TIMER_HT = null",
        b"hashtable WGL_COOLDOWN_HT = null",
    ):
        if script.count(token) != 1:
            raise RuntimeError("script token count is not one: %r" % token)
    wgl_start = script.find(
        b"// WARGLAIVE OF AZZINOTH - SCRIPTED BARBARIC CHARGE"
    )
    wgl_end = script.find(b"function main takes nothing returns nothing", wgl_start)
    if wgl_start < 0 or wgl_end < 0:
        raise RuntimeError("Warglaive runtime section not found")
    wgl_script = script[wgl_start:wgl_end]
    ordered_functions = (
        b"function WGL_SyncUnit takes unit u returns nothing",
        b"function WGL_DeferredSync takes nothing returns nothing",
        b"function WGL_ScheduleSync takes unit u returns nothing",
        b"function WGL_OnItemEvent takes nothing returns nothing",
    )
    ordered_positions = []
    for token in ordered_functions:
        if wgl_script.count(token) != 1:
            raise RuntimeError(
                "Warglaive function definition is missing or duplicated: %r"
                % token
            )
        ordered_positions.append(wgl_script.find(token))
    if ordered_positions != sorted(ordered_positions):
        raise RuntimeError(
            "Warglaive functions are not ordered by JASS call dependency"
        )
    for forbidden in (
        b"WGL_SYNC_TIMER",
        b"BlzSetUnitArmor",
        b"BlzGetUnitArmor",
        b"A115",
        b"B647",
        b"AUbr",
        b"BUbr",
        b"WGL_CAST_START_TRIGGER",
        b"WGL_ATTACK_SPEED_TRIGGER",
        b"WGL_SyncAttackSpeed",
        b"WGL_ClearAttackSpeedAbility",
        b"SetUnitAbilityLevel(u, 'A111'",
        b"WGL_OnChargeStart",
        b"WGL_ChargeTrailTick",
        b"WGL_TRAIL_INTERVAL",
        b"SetPlayerAbilityAvailable(GetOwningPlayer(u), 'A117'",
        b"SetPlayerAbilityAvailable(GetOwningPlayer(u), 'A118'",
        b"SetUnitPosition",
        b"BatteringRam",
        b"GetManipulatingUnit()",
    ):
        if forbidden in wgl_script:
            raise RuntimeError("obsolete armour timer token remains: %r" % forbidden)
    icon = archive.read_file(ICON_PATH)
    if not icon or not icon.startswith(b"BLP"):
        raise RuntimeError("Warglaive icon is not readable from the output map")
    disabled = archive.read_file(DISABLED_ICON_PATH)
    if not disabled or not disabled.startswith(b"BLP"):
        raise RuntimeError("disabled Warglaive icon is not readable from the output map")
    charge_icon = archive.read_file(CHARGE_ICON_PATH)
    if not charge_icon or not charge_icon.startswith(b"BLP"):
        raise RuntimeError("Garrek charge icon is not readable from the output map")
    charge_disabled = archive.read_file(CHARGE_DISABLED_ICON_PATH)
    if not charge_disabled or not charge_disabled.startswith(b"BLP"):
        raise RuntimeError("disabled Garrek charge icon is not readable")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_MAP)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    source = args.source.resolve()
    output = args.output
    if output is None:
        output = Path(tempfile.gettempdir()) / (source.stem + "_warglaive.w3x")
    output = output.resolve()
    if not source.is_file():
        raise SystemExit("source map not found: " + str(source))
    if output.exists():
        output.unlink()

    archive = war3mpq.MPQArchive(str(source))
    try:
        script = archive.read_file("war3map.j") or b""
    finally:
        archive.close()
    if not script:
        raise SystemExit("war3map.j is missing")

    patches = patch_objects(source)
    patches["war3map.j"] = patch_script(script)
    mpq_patch.patch(
        str(source),
        list(patches.items()),
        out_path=str(output),
        backup=False,
    )

    check = war3mpq.MPQArchive(str(output))
    try:
        for name, expected in patches.items():
            if check.read_file(name) != expected:
                raise RuntimeError("read-back mismatch: " + name)
        assert_patched(check)
    finally:
        check.close()
    print("verified", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
