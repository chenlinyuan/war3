from __future__ import annotations

import importlib
import os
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
TERMINAL_ITEM = "I10B"
OVERLOAD_ITEM = "I10C"

FROST_ABILITIES = (
    "A105",
    "A106",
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

FROST_ITEM_ABILITIES = "A105,A106,A108,A109"
HAND_ITEM_ABILITIES = "A100,A101,A102,W091"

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
    assets: tuple[tuple[Path, str], ...]
    item_names: dict[str, tuple[str, ...]]
    skill_names: dict[str, str]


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


def _string(field_id: str, value: str, *, level: int = 0) -> tuple:
    return _mod(field_id, 3, value, level=level)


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
            "瞬间移动到指定地点，最远 1300。冷却 12 秒。",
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
        "移动速度 +100|n"
        "|cff5ddf26致命一击：35% 概率造成 3 倍伤害。|r|n"
        "|cff5ddf26命令光环：附近友军攻击力 +50%。|r|n"
        "|cff5ddf26耐久光环：附近友军攻击速度 +40%。|r|n"
        "|cff66ccff主动·闪烁：瞬间移动到最远 1300 的位置；"
        "冷却 12 秒。|r"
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
                "攻击速度 +50%|n"
                "魔法回复 +100%|n"
                "|cff5ddf26霜冻新星：普通攻击 15% 概率触发。|r|n"
                "|cff5ddf26噬魂：普通击杀 5%、英雄击杀 50% 概率永久 "
                "力量 +1。|r|n"
                "|cff66ccff主动·冰封践踏：250 范围，"
                "100 + 力量×4 伤害并冰冻；冷却 10 秒，耗魔 100。|r",
            ),
            _string(
                "ides",
                "霜之哀伤：+30 攻击、+50% 攻速、+100% 魔法回复。"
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
            "AIsx",
            "A106",
            (
                _string("anam", "霜之哀伤·攻击速度"),
                _integer("alev", 1),
                _integer("aite", 1),
                _integer("aher", 0),
                _real("Isx1", 0.50, level=1, column=1),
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


def _talent_entry_list() -> tuple[list[dict], list[dict]]:
    abilities = TALENT.build_entries(artifact_contract=True)
    items = TALENT.build_item_entries(artifact_contract=True)
    return abilities, items


def _dict_entry_to_tuple(entry: dict) -> tuple:
    mods = []
    for field, value_type, level, column, value in entry["mods"]:
        mods.append(_mod(field, value_type, value, level=level, column=column))
    return (1, str(entry["old"]), str(entry["new"]), tuple(mods))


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
        if entry["new"] in (TERMINAL_ITEM, OVERLOAD_ITEM)
    }
    if wanted_items != {TERMINAL_ITEM, OVERLOAD_ITEM}:
        raise RuntimeError("classic terminal items are incomplete")

    talent_abilities = []
    for entry in ability_entries:
        if entry["new"] in TALENT_TERMINAL_ABILITIES:
            talent_abilities.append(_dict_entry_to_tuple(entry))
    talent_items = []
    for entry in item_entries:
        if entry["new"] not in (TERMINAL_ITEM, OVERLOAD_ITEM):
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
                    "E" if entry["new"] == TERMINAL_ITEM else "R",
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
    # AIki is absent from classic_v1 as well.  ANia is the native
    # permanent-immolation shell used by the earlier classic build.
    _set_base(engineering_paths["w3a"], "w3a", "A1B2", "ANia")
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
    include_terminals: bool = True,
) -> ClassicBundle:
    if not any((
        include_wings,
        include_hand,
        include_frostmourne,
        include_terminals,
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
    if include_terminals:
        terminal = _build_terminal_objects(work, source)
        for extension, path in terminal.items():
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
    if include_frostmourne:
        for filename, internal in ITEM.FR_ASSETS:
            path = HEROES / "frostmourne" / "assets" / filename
            assets.append((path, internal))

    item_names: dict[str, tuple[str, ...]] = {}
    skill_names: dict[str, str] = {}
    for extension, path in output_objects.items():
        if extension == "w3t":
            names = _entry_names(path, extension)
            for ident in (
                (*WING_ITEMS, HAND_ITEM, FROST_ITEM,
                 TERMINAL_ITEM, OVERLOAD_ITEM)
            ):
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
        "I10B": ("terminal", "engineering", "卓越工程终端"),
        "I10C": ("overload", "overload terminal", "超载工程终端"),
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
        assets=tuple(assets),
        item_names=item_names,
        skill_names=skill_names,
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
    if not bundle.item_names:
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
    ):
        if token not in text:
            raise RuntimeError("classic artifact runtime missing: " + token)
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
