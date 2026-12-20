"""Build-time recipe compiler for the Lost Temple item synthesis system."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_RECIPE_FILE = ROOT / "synthesis" / "lost_temple_recipes.json"

STONE_ITEM_ID = "I10F"
STONE_ABILITY_ID = "A1D1"
TALENT_RETRAIN_ITEM_ID = "I210"
TALENT_RETRAIN_ABILITY_ID = "A1D2"
WORKSHOP_CORE_ITEM_ID = "I1FA"
WORKSHOP_MENU_OPEN_ABILITY_ID = "A1FA"
WORKSHOP_PLANNER_UNIT_ID = "hBF0"
WORKSHOP_BASE_UNIT_ID = "nfrm"
WORKSHOP_UNIT_IDS = (
    "hBFA",
    "hBFB",
    "hBFD",
    "hBFE",
    "hBF9",
    "hBFF",
)
WORKSHOP_GALLERY_ITEM_IDS = (
    "I1FB",
    "I1FC",
    "I1FD",
    "I1FE",
)
PROGRESSION_FORMULA_OUTPUTS = (
    "cnob",
    "ram3",
    "bgst",
    "belv",
    "ciri",
    "rat9",
    "ratc",
    "rde3",
    "rde4",
    "ratf",
)
ARTIFACT_FORMULA_OUTPUTS = (
    "ckng",
    "hval",
    "hcun",
    "mcou",
    "rhth",
    "pmna",
)
FORMULA_DISPLAY_SPECS = {
    "cnob": (
        "I200",
        "贵族头环",
        r"ReplaceableTextures\CommandButtons\BTNCirclet.blp",
    ),
    "ram3": (
        "I201",
        "大法师之戒",
        r"ReplaceableTextures\CommandButtons\BTNRingJadeFalcon.blp",
    ),
    "bgst": (
        "I202",
        "巨人力量腰带",
        r"ReplaceableTextures\CommandButtons\BTNBelt.blp",
    ),
    "belv": (
        "I203",
        "奎尔萨拉斯之靴",
        r"ReplaceableTextures\CommandButtons\BTNBoots.blp",
    ),
    "ciri": (
        "I204",
        "法师长袍",
        r"ReplaceableTextures\CommandButtons\BTNRobeOfTheMagi.blp",
    ),
    "rat9": (
        "I205",
        "攻击之爪+8",
        r"ReplaceableTextures\CommandButtons\BTNClawsOfAttack.blp",
    ),
    "ratc": (
        "I206",
        "攻击之爪+12",
        r"ReplaceableTextures\CommandButtons\BTNClawsOfAttack.blp",
    ),
    "rde3": (
        "I207",
        "防护之戒+4",
        r"ReplaceableTextures\CommandButtons\BTNRingGreen.blp",
    ),
    "rde4": (
        "I208",
        "防护之戒+5",
        r"ReplaceableTextures\CommandButtons\BTNRingGreen.blp",
    ),
    "ckng": (
        "I209",
        "列王之冠",
        r"ReplaceableTextures\CommandButtons\BTNHelmutPurple.blp",
    ),
    "hval": (
        "I20A",
        "勇气头盔",
        r"ReplaceableTextures\CommandButtons\BTNHelmOfValor.blp",
    ),
    "hcun": (
        "I20B",
        "灵巧头巾",
        r"ReplaceableTextures\CommandButtons\BTNHoodOfCunning.blp",
    ),
    "mcou": (
        "I20C",
        "勇气勋章",
        r"ReplaceableTextures\CommandButtons\BTNMedalionOfCourage.blp",
    ),
    "ratf": (
        "I20D",
        "攻击之爪+15",
        r"ReplaceableTextures\CommandButtons\BTNClawsOfAttack.blp",
    ),
    "rhth": (
        "I20E",
        "卡德加的生命宝石",
        r"ReplaceableTextures\CommandButtons\BTNPeriapt1.blp",
    ),
    "pmna": (
        "I20F",
        "法力垂饰",
        r"ReplaceableTextures\CommandButtons\BTNPendantOfMana.blp",
    ),
}
WORKSHOP_PROGRESSION_DISPLAY_IDS = tuple(
    FORMULA_DISPLAY_SPECS[output_id][0]
    for output_id in PROGRESSION_FORMULA_OUTPUTS
)
WORKSHOP_ARTIFACT_DISPLAY_IDS = tuple(
    FORMULA_DISPLAY_SPECS[output_id][0]
    for output_id in ARTIFACT_FORMULA_OUTPUTS
) + WORKSHOP_GALLERY_ITEM_IDS
WORKSHOP_DISPLAY_ITEM_IDS = (
    WORKSHOP_PROGRESSION_DISPLAY_IDS
    + WORKSHOP_ARTIFACT_DISPLAY_IDS
)
WORKSHOP_ID_GROUPS = {
    "SHOP_ITEMS": {
        "stone": STONE_ITEM_ID,
        "talent_retrain": TALENT_RETRAIN_ITEM_ID,
        "workshop_core": WORKSHOP_CORE_ITEM_ID,
        **{
            "formula_" + output_id: FORMULA_DISPLAY_SPECS[output_id][0]
            for output_id in (
                *PROGRESSION_FORMULA_OUTPUTS,
                *ARTIFACT_FORMULA_OUTPUTS,
            )
        },
        "wing_fallen": WORKSHOP_GALLERY_ITEM_IDS[0],
        "wing_seraph": WORKSHOP_GALLERY_ITEM_IDS[1],
        "wing_demon": WORKSHOP_GALLERY_ITEM_IDS[2],
        "wing_star": WORKSHOP_GALLERY_ITEM_IDS[3],
    },
    "SHOP_ABIL": {
        "stone": STONE_ABILITY_ID,
        "talent_retrain": TALENT_RETRAIN_ABILITY_ID,
        "workshop_menu": WORKSHOP_MENU_OPEN_ABILITY_ID,
    },
    "SHOP_UNITS": {
        "planner": WORKSHOP_PLANNER_UNIT_ID,
        "levels_1_2": WORKSHOP_UNIT_IDS[0],
        "level_3": WORKSHOP_UNIT_IDS[1],
        "levels_4_5": WORKSHOP_UNIT_IDS[2],
        "levels_6_8_tomes": WORKSHOP_UNIT_IDS[3],
        "progression_formula": WORKSHOP_UNIT_IDS[4],
        "artifact_formula": WORKSHOP_UNIT_IDS[5],
    },
}
WING_OUTPUT_SPECS = (
    ("I100", "堕落天使之翼", "fallen"),
    ("I101", "炽天使之翼", "seraph"),
    ("I102", "恶魔之翼", "demon"),
    ("I104", "星魂之力", "star"),
)
MATERIAL_NAMES = {
    "rnsp": "优越之戒",
    "cnob": "贵族头环",
    "ram3": "大法师之戒",
    "rst1": "食人魔力量护手+3",
    "rag1": "敏捷便鞋+3",
    "rin1": "智力斗篷+3",
    "rat6": "攻击之爪+4",
    "rat9": "攻击之爪+8",
    "ratc": "攻击之爪+12",
    "rde2": "防护之戒+3",
    "rde3": "防护之戒+4",
    "rde4": "防护之戒+5",
    "prvt": "活力护身符",
    "penr": "能量垂饰",
    "bgst": "巨人力量腰带",
    "belv": "奎尔萨拉斯之靴",
    "ciri": "法师长袍",
    "hcun": "灵巧头巾",
    "sbch": "天灾骨风铃",
    "odef": "黑暗宝珠",
    "spsh": "法盾护符",
    "evtl": "闪避护符",
    "mcou": "勇气勋章",
    "rhth": "卡德加的生命宝石",
    "pmna": "法力垂饰",
    "kpin": "卡德加的洞察烟斗",
    "stel": "传送法杖",
    "hval": "勇气头盔",
    "ratf": "攻击之爪+15",
    "war2": "战歌军鼓",
    "ajen": "远古坚韧杖鼓",
    "gcel": "急速手套",
    "ckng": "列王之冠",
    "clfm": "烈焰披风",
    "bspd": "速度之靴",
    "lgdh": "军团末日号角",
    "lhst": "暴风雄狮号角",
}
STANDARD_ITEM_CATALOGS = {
    "reforged": (
        ROOT / "tools" / "alas-offline" / "assets"
        / "game_item_catalog.tsv"
    ),
    "classic": (
        ROOT / "tools" / "alas-offline" / "assets"
        / "game_item_catalog_classic.tsv"
    ),
}
DISPLAY_NAME_OVERRIDES = {
    "bgst": "巨人力量腰带",
    "belv": "奎尔萨拉斯之靴",
    "ciri": "法师长袍",
    "ckng": "列王之冠",
}


def load_standard_item_names(
    target_client: str = "reforged",
) -> dict[str, str]:
    client = str(target_client).strip().lower()
    _require(
        client in STANDARD_ITEM_CATALOGS,
        "unknown standard item catalog client: " + client,
    )
    path = STANDARD_ITEM_CATALOGS[client]
    _require(
        path.is_file(),
        "standard item catalog is missing: " + str(path),
    )
    names: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and parts[1].strip() and parts[2].strip():
            names[parts[1].strip()] = parts[2].strip()
    return names


def display_item_name(
    output_id: str,
    standard_item_names: dict[str, str] | None = None,
) -> str:
    override = DISPLAY_NAME_OVERRIDES.get(output_id)
    if override is not None:
        return override
    if standard_item_names is not None:
        original = standard_item_names.get(output_id)
        if original:
            return original
    if output_id in FORMULA_DISPLAY_SPECS:
        return FORMULA_DISPLAY_SPECS[output_id][1]
    return next(
        name
        for ident, name, _icon_key in WING_OUTPUT_SPECS
        if ident == output_id
    )


@dataclass(frozen=True)
class ShopSpec:
    key: str
    unit_id: str
    name: str
    purchase_items: tuple[str, ...]
    display_items: tuple[str, ...]
    description: str
    model: str
    icon: str
    pathing_texture: str
    max_hp: int
    model_scale: float = 1.0
    collision_size: float = 50.0

    @property
    def items(self) -> tuple[str, ...]:
        return self.purchase_items + self.display_items

    @property
    def is_formula_store(self) -> bool:
        return bool(self.display_items)

    @property
    def is_artifact_formula_store(self) -> bool:
        return self.key == "artifact_formula"

# Purchase items use an explicit shop order so the command card stays
# visually packed without gaps in the middle.
WORKSHOP_SHOP_SPECS = (
    ShopSpec(
        "levels_1_2",
        WORKSHOP_UNIT_IDS[0],
        "初级宝库",
        (
            "clsd",
            "rag1",
            "rin1",
            "rnsp",
            "rst1",
            "gcel",
            "gemt",
            "rat6",
            "rde2",
            "stel",
        ),
        (),
        "出售初级物品。",
        r"Buildings\Human\ArcaneVault\ArcaneVault.mdx",
        r"ReplaceableTextures\CommandButtons\BTNArcaneVault.blp",
        pathing_texture=r"PathTextures\12x12Simple.tga",
        max_hp=485,
        model_scale=1.0,
        collision_size=50.0,
    ),
    ShopSpec(
        "level_3",
        WORKSHOP_UNIT_IDS[1],
        "中级宝库",
        (
            "bspd",
            "evtl",
            "penr",
            "prvt",
            "rlif",
            "ocor",
            "ofir",
            "oli2",
            "ofro",
            "oven",
            "odef",
        ),
        (),
        "出售中级物品与六种宝珠。",
        r"Buildings\Orc\VoodooLounge\VoodooLounge.mdx",
        r"ReplaceableTextures\CommandButtons\BTNVoodooLounge.blp",
        pathing_texture=r"PathTextures\12x12Simple.tga",
        max_hp=500,
        model_scale=1.0,
        collision_size=50.0,
    ),
    ShopSpec(
        "levels_4_5",
        WORKSHOP_UNIT_IDS[2],
        "高级宝库",
        (
            "afac",
            "brac",
            "dsum",
            "lhst",
            "rwiz",
            "sbch",
            "ajen",
            "clfm",
            "kpin",
            "lgdh",
            "war2",
        ),
        (),
        "出售高级物品。",
        r"Buildings\NightElf\AncientOfWonder\AncientOfWonder.mdx",
        (
            r"ReplaceableTextures\CommandButtons"
            r"\BTNAncientOfWonders.blp"
        ),
        pathing_texture=r"PathTextures\12x12Simple.tga",
        max_hp=450,
        model_scale=1.0,
        collision_size=144.0,
    ),
    ShopSpec(
        "levels_6_8_tomes",
        WORKSHOP_UNIT_IDS[3],
        "终极宝库",
        (
            "spsh",
            "ssil",
            "desc",
            "infs",
            "modt",
            "tstr",
            "tdex",
            "tint",
            TALENT_RETRAIN_ITEM_ID,
            "tkno",
            "tret",
        ),
        (),
        "出售终极物品与各类书籍。",
        r"Buildings\Other\Frostmourne\Frostmourne.mdx",
        r"ReplaceableTextures\CommandButtons\BTNFrostmourne.blp",
        pathing_texture=r"PathTextures\4x4SimpleSolid.tga",
        max_hp=500,
        model_scale=1.0,
        collision_size=50.0,
    ),
    ShopSpec(
        "progression_formula",
        WORKSHOP_UNIT_IDS[4],
        "进阶配方宝库",
        (STONE_ITEM_ID,),
        WORKSHOP_PROGRESSION_DISPLAY_IDS,
        "出售秘石并展示进阶配方。",
        r"Buildings\Other\Merchant\Merchant.mdx",
        r"ReplaceableTextures\CommandButtons\BTNMerchant.blp",
        pathing_texture=r"PathTextures\12x12Simple.tga",
        max_hp=500,
        model_scale=1.0,
        collision_size=50.0,
    ),
    ShopSpec(
        "artifact_formula",
        WORKSHOP_UNIT_IDS[5],
        "神器合成宝库",
        (STONE_ITEM_ID,),
        WORKSHOP_ARTIFACT_DISPLAY_IDS,
        "出售秘石并展示神器配方。",
        r"Buildings\Other\HornOfCenarius\HornOfCenarius.mdx",
        r"ReplaceableTextures\CommandButtons\BTNHornOfCenarius.blp",
        pathing_texture=r"PathTextures\4x4SimpleSolid.tga",
        max_hp=500,
        model_scale=1.0,
        collision_size=50.0,
    ),
)

MAX_INPUT_ITEMS = 5
MAX_INGREDIENTS = 5
MAX_RECIPES = 64
MAX_SHOP_ITEMS = 11
WORKSHOP_PREVENT_PLACEMENT = "unbuildable"
SCOPE = "lost_temple"
ID_RE = re.compile(r"^[0-9A-Za-z]{4}$")
FORBIDDEN_INPUT_IDS = {
    STONE_ITEM_ID,
    TALENT_RETRAIN_ITEM_ID,
    "B30B",
    WORKSHOP_CORE_ITEM_ID,
    *WORKSHOP_DISPLAY_ITEM_IDS,
}
WORKSHOP_REFERENCE_FIELDS = frozenset((
    "iabi",
    "icid",
    "usei",
    "ubui",
    "spb1",
))


def workshop_default_ids() -> set[str]:
    return {
        ident
        for block in WORKSHOP_ID_GROUPS.values()
        for ident in block.values()
    }


def configured_workshop_id_map(
    item_ids: dict[str, str] | None = None,
    ability_ids: dict[str, str] | None = None,
    unit_ids: dict[str, str] | None = None,
) -> dict[str, str]:
    configured = {
        "SHOP_ITEMS": item_ids or {},
        "SHOP_ABIL": ability_ids or {},
        "SHOP_UNITS": unit_ids or {},
    }
    mapping: dict[str, str] = {}
    for group_name, defaults in WORKSHOP_ID_GROUPS.items():
        supplied = configured[group_name]
        for key, default_id in defaults.items():
            selected = str(supplied.get(key, default_id))
            if not ID_RE.fullmatch(selected):
                raise ValueError(
                    "%s.%s is not a four-character object ID: %r"
                    % (group_name, key, selected)
                )
            mapping[default_id] = selected
    return mapping


def _workshop_candidates(preferred: str):
    prefix = preferred[0]
    for value in (*range(0xF00, 0x1000), *range(0x000, 0xF00)):
        yield prefix + "%03X" % value


def resolve_workshop_id_map(
    preferences: dict[str, str] | None = None,
    unavailable: set[str] | None = None,
) -> dict[str, str]:
    defaults = [
        ident
        for block in WORKSHOP_ID_GROUPS.values()
        for ident in block.values()
    ]
    if len(defaults) != len(set(defaults)):
        raise ValueError("workshop default object IDs are not unique")
    preferred = configured_workshop_id_map()
    if preferences:
        unknown = set(preferences) - set(defaults)
        if unknown:
            raise ValueError(
                "workshop ID preferences contain unknown defaults: "
                + ", ".join(sorted(unknown))
            )
        preferred.update(preferences)
    blocked = set(unavailable or ())
    chosen: dict[str, str] = {}
    deferred: list[str] = []
    for default_id in defaults:
        selected = str(preferred.get(default_id, default_id))
        if not ID_RE.fullmatch(selected):
            raise ValueError(
                "invalid workshop object ID preference: %r" % selected
            )
        if selected in blocked:
            deferred.append(default_id)
            continue
        chosen[default_id] = selected
        blocked.add(selected)
    reserved = set(defaults)
    reserved.update(str(value) for value in preferred.values())
    reserved.update(chosen.values())
    blocked.update(reserved)
    for default_id in deferred:
        replacement = next(
            (
                candidate
                for candidate in _workshop_candidates(default_id)
                if candidate not in blocked
            ),
            None,
        )
        if replacement is None:
            raise ValueError(
                "could not allocate a free workshop ID for " + default_id
            )
        chosen[default_id] = replacement
        blocked.add(replacement)
    return chosen


def remap_object_file(
    path: Path,
    ext: str,
    mapping: dict[str, str],
) -> None:
    changed = {
        old: new
        for old, new in mapping.items()
        if old != new
    }
    if not changed:
        return
    import sys

    doctor = (
        ROOT / "tools" / "_devos-map-doctor"
        / "devos-map-doctor-main"
    )
    if str(doctor) not in sys.path:
        sys.path.insert(0, str(doctor))
    from doctor.data import objects as DOBJ

    with_levels = ext.lower().lstrip(".") in ("w3a", "w3q")
    raw = path.read_bytes()
    version, entries, consumed = DOBJ.read_objects_bytes(
        raw,
        with_levels,
        fname=path.name,
        with_end=True,
    )
    if raw[consumed:].strip(b"\0"):
        raise ValueError(
            "%s: trailing object bytes after ID remap" % path
        )

    def remap_list(value: bytes) -> bytes:
        parts = value.decode("latin-1").split(",")
        return ",".join(
            changed.get(part, part)
            for part in parts
        ).encode("latin-1")

    output = []
    for table, old, new, mods in entries:
        ident = new.replace("\0", "")
        mapped_new = changed.get(ident, ident)
        if mapped_new != ident:
            new = mapped_new.ljust(4, "\0")
        for index, mod in enumerate(mods):
            if (
                mod[0] in WORKSHOP_REFERENCE_FIELDS
                and mod[1] == 3
                and isinstance(mod[4], (bytes, bytearray))
            ):
                updated_value = remap_list(bytes(mod[4]))
                if updated_value != mod[4]:
                    mods[index] = (
                        mod[0],
                        mod[1],
                        mod[2],
                        mod[3],
                        updated_value,
                        *mod[5:],
                    )
        output.append((table, old, new, mods))
    path.write_bytes(
        DOBJ.write_objects_bytes(
            version,
            output,
            with_levels,
        )
    )
MESSAGE_LITERALS = {
    "SYN_MSG_NO_RECIPES": (
        "|cffffcc00[秘石]|r 当前没有可用配方。"
    ),
    "SYN_MSG_CHANGED": (
        "|cffffcc00[秘石]|r 材料状态已变化，请再试一次。"
    ),
    "SYN_MSG_SUCCESS": "|cff32cd32[秘石]|r 秘石轻鸣，合成成功：",
    "SYN_MSG_WING_SUCCESS": (
        "|cffffcc00[秘石]|r 赫拉迪克方块虚影一闪，「"
    ),
    "SYN_MSG_FAILED": (
        "|cffff4444[秘石]|r 合成失败，材料已恢复或放回脚下。"
    ),
    "SYN_MSG_NO_MATCH": (
        "|cffffcc00[秘石]|r 没有可用配方。"
    ),
}

CUSTOM_OUTPUT_IDS = {
    "I100",
    "I101",
    "I102",
    "I104",
}


@dataclass(frozen=True)
class Ingredient:
    item_id: str
    count: int


@dataclass(frozen=True)
class Recipe:
    recipe_id: str
    enabled: bool
    priority: int
    inputs: tuple[Ingredient, ...]
    output_id: str
    output_count: int
    label: str
    unique_output: bool

    @property
    def input_total(self) -> int:
        return sum(item.count for item in self.inputs)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _object_id(value: object, context: str) -> str:
    ident = str(value)
    _require(
        bool(ID_RE.fullmatch(ident)),
        "%s must be a four-character object ID: %r"
        % (context, ident),
    )
    return ident


def _positive_int(value: object, context: str) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool) and value > 0,
        "%s must be a positive integer" % context,
    )
    return int(value)


def load_recipes(path: Path = DEFAULT_RECIPE_FILE) -> list[Recipe]:
    data = json.loads(path.read_text(encoding="utf-8"))
    _require(isinstance(data, dict), "recipe file must contain an object")
    _require(data.get("schema") == 1, "unsupported recipe schema")
    scope = data.get("scope")
    _require(
        isinstance(scope, list) and SCOPE in scope,
        "recipe file must include the lost_temple scope",
    )
    raw_recipes = data.get("recipes")
    _require(
        isinstance(raw_recipes, list),
        "recipe file must contain a recipes list",
    )
    _require(
        len(raw_recipes) <= MAX_RECIPES,
        "too many recipes: %d > %d" % (len(raw_recipes), MAX_RECIPES),
    )

    recipes: list[Recipe] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(raw_recipes):
        context = "recipes[%d]" % index
        _require(isinstance(raw, dict), context + " must be an object")
        recipe_id = str(raw.get("id", "")).strip()
        _require(bool(recipe_id), context + ".id is required")
        _require(
            recipe_id not in seen_ids,
            "duplicate recipe id: " + recipe_id,
        )
        seen_ids.add(recipe_id)
        enabled = raw.get("enabled", True)
        _require(isinstance(enabled, bool), context + ".enabled must be bool")
        priority = raw.get("priority", 0)
        _require(isinstance(priority, int), context + ".priority must be int")

        raw_inputs = raw.get("inputs")
        _require(
            isinstance(raw_inputs, list) and raw_inputs,
            context + ".inputs must be a non-empty list",
        )
        _require(
            len(raw_inputs) <= MAX_INGREDIENTS,
            "%s has too many distinct ingredients" % context,
        )
        ingredients: list[Ingredient] = []
        seen_inputs: set[str] = set()
        for input_index, raw_input in enumerate(raw_inputs):
            input_context = "%s.inputs[%d]" % (context, input_index)
            _require(
                isinstance(raw_input, dict),
                input_context + " must be an object",
            )
            item_id = _object_id(
                raw_input.get("id"),
                input_context + ".id",
            )
            _require(
                item_id not in seen_inputs,
                "duplicate input ID in %s: %s" % (recipe_id, item_id),
            )
            seen_inputs.add(item_id)
            _require(
                item_id not in FORBIDDEN_INPUT_IDS
                and not item_id.startswith("Z"),
                "%s cannot use system item %s"
                % (recipe_id, item_id),
            )
            ingredients.append(
                Ingredient(
                    item_id,
                    _positive_int(
                        raw_input.get("count"),
                        input_context + ".count",
                    ),
                )
            )

        raw_output = raw.get("output")
        _require(
            isinstance(raw_output, dict),
            context + ".output must be an object",
        )
        output_id = _object_id(
            raw_output.get("id"),
            context + ".output.id",
        )
        output_count = _positive_int(
            raw_output.get("count"),
            context + ".output.count",
        )
        _require(
            output_count == 1,
            "%s output count must be 1 in schema version 1"
            % recipe_id,
        )
        input_total = sum(item.count for item in ingredients)
        _require(
            2 <= input_total <= MAX_INPUT_ITEMS,
            "%s must consume 2-%d items, got %d"
            % (recipe_id, MAX_INPUT_ITEMS, input_total),
        )
        _require(
            output_id not in seen_inputs,
            "%s cannot output one of its own inputs" % recipe_id,
        )
        label = str(raw.get("label", "")).strip()
        _require(bool(label), context + ".label is required")
        unique_output = raw.get("unique_output", False)
        _require(
            isinstance(unique_output, bool),
            context + ".unique_output must be bool",
        )
        recipes.append(
            Recipe(
                recipe_id=recipe_id,
                enabled=enabled,
                priority=priority,
                inputs=tuple(ingredients),
                output_id=output_id,
                output_count=output_count,
                label=label,
                unique_output=unique_output,
            )
        )

    validate_acyclic([recipe for recipe in recipes if recipe.enabled])
    return sorted(
        (recipe for recipe in recipes if recipe.enabled),
        key=lambda recipe: (
            -recipe.priority,
            -recipe.input_total,
            recipe.recipe_id,
        ),
    )


def validate_acyclic(recipes: list[Recipe]) -> None:
    edges: dict[str, set[str]] = {}
    for recipe in recipes:
        for ingredient in recipe.inputs:
            edges.setdefault(ingredient.item_id, set()).add(
                recipe.output_id
            )
        edges.setdefault(recipe.output_id, set())

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> None:
        if node in visited:
            return
        if node in visiting:
            raise ValueError("recipe graph contains a cycle at " + node)
        visiting.add(node)
        for target in edges.get(node, ()):
            visit(target)
        visiting.remove(node)
        visited.add(node)

    for node in edges:
        visit(node)


def artifact_recipes(recipes: list[Recipe]) -> list[Recipe]:
    by_output = {
        recipe.output_id: recipe
        for recipe in recipes
        if recipe.enabled and recipe.unique_output
    }
    ordered: list[Recipe] = []
    for output_id, display_name, _icon_key in WING_OUTPUT_SPECS:
        recipe = by_output.get(output_id)
        _require(
            recipe is not None,
            "missing unique artifact recipe for " + output_id,
        )
        assert recipe is not None
        _require(
            len(recipe.inputs) == 5 and recipe.input_total == 5,
            "%s (%s) must use exactly five final materials"
            % (display_name, output_id),
        )
        missing_names = [
            ingredient.item_id
            for ingredient in recipe.inputs
            if ingredient.item_id not in MATERIAL_NAMES
        ]
        _require(
            not missing_names,
            "missing display names for workshop materials: "
            + ", ".join(missing_names),
        )
        ordered.append(recipe)

    active_outputs = {
        recipe.output_id
        for recipe in recipes
        if recipe.enabled
    }
    expected_formula_outputs = {
        *PROGRESSION_FORMULA_OUTPUTS,
        *ARTIFACT_FORMULA_OUTPUTS,
        *(output_id for output_id, _name, _icon in WING_OUTPUT_SPECS),
    }
    _require(
        active_outputs == expected_formula_outputs,
        "active recipe outputs must match the formula display catalog",
    )
    purchased_items = {
        item_id
        for spec in WORKSHOP_SHOP_SPECS
        for item_id in spec.purchase_items
    }
    overlap = purchased_items & active_outputs
    _require(
        not overlap,
        "items with active recipes cannot also be sold: "
        + ", ".join(sorted(overlap)),
    )
    for spec in WORKSHOP_SHOP_SPECS:
        _require(
            len(spec.items) <= MAX_SHOP_ITEMS,
            "%s has too many shop items: %d > %d"
            % (spec.name, len(spec.items), MAX_SHOP_ITEMS),
        )
        _require(
            len(spec.items) == len(set(spec.items)),
            spec.name + " contains duplicate shop items",
        )
        _require(
            not (
                set(spec.purchase_items)
                & set(WORKSHOP_DISPLAY_ITEM_IDS)
            ),
            spec.name + " sells a formula display item",
        )
    displayed_items = {
        item_id
        for spec in WORKSHOP_SHOP_SPECS
        for item_id in spec.display_items
    }
    _require(
        displayed_items == set(WORKSHOP_DISPLAY_ITEM_IDS),
        "formula shops must display every generated formula item",
    )
    return ordered


def render_formula_quest_description(
    recipes: list[Recipe],
    standard_item_names: dict[str, str] | None = None,
) -> str:
    active = artifact_recipes(recipes)
    lines = [
        "|cffff8c00四翼合成公式|r",
        "背包中没有宝库部署核心时，选中英雄后输入 |cffffcc00additem 宝库部署核心|r。",
        "使用宝库部署核心选中宝库规划师。",
        "在规划师的建造栏选择所需宝库并放置到空地。",
        "在宝库购买秘石与各阶根基物品。",
        "使用秘石继续合成中间装备。",
        "",
    ]
    for recipe in active:
        display = next(
            name
            for ident, name, _icon_key in WING_OUTPUT_SPECS
            if ident == recipe.output_id
        )
        materials = _formula_material_line(
            recipe,
            standard_item_names,
        )
        lines.extend([
            "|cff66ccff%s|r" % display,
            materials,
            "",
        ])
    lines.append(
        "将秘石和对应五件材料放入英雄标准六格，点击秘石合成。"
    )
    return "|n".join(lines)


def _formula_material_name(
    item_id: str,
    standard_item_names: dict[str, str] | None = None,
) -> str:
    override = DISPLAY_NAME_OVERRIDES.get(item_id)
    if override is not None:
        return override
    if standard_item_names is not None:
        original = standard_item_names.get(item_id)
        if original:
            return original
    return MATERIAL_NAMES[item_id]


def _formula_material_line(
    recipe: Recipe,
    standard_item_names: dict[str, str] | None = None,
) -> str:
    return "+".join(
        _formula_material_name(
            item.item_id,
            standard_item_names,
        )
        + ("" if item.count == 1 else "×%d" % item.count)
        for item in recipe.inputs
    )


def render_display_item_tooltip(
    recipes: list[Recipe],
    output_id: str,
    standard_item_names: dict[str, str] | None = None,
) -> str:
    by_output: dict[str, Recipe] = {}
    for recipe in recipes:
        if recipe.enabled:
            by_output.setdefault(recipe.output_id, recipe)
    recipe = by_output[output_id]
    display_name = display_item_name(output_id, standard_item_names)
    materials = _formula_material_line(recipe, standard_item_names)
    if output_id in {"rat9", "ratc", "ratf"}:
        return "%s→%s" % (materials, display_name)
    return materials


def patch_shop_item_stock(item_path: Path) -> None:
    import sys

    doctor = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
    if str(doctor) not in sys.path:
        sys.path.insert(0, str(doctor))
    from doctor.data import objects as DOBJ

    raw = item_path.read_bytes()
    version, entries, consumed = DOBJ.read_objects_bytes(
        raw,
        False,
        fname=item_path.name,
        with_end=True,
    )
    _require(
        consumed == len(raw),
        "item object data has trailing bytes",
    )

    def set_mod(
        mods: list[tuple],
        field_id: str,
        value: int | bytes,
        value_type: int = 0,
    ) -> None:
        for index, mod in enumerate(mods):
            if mod[0] == field_id:
                mods[index] = (
                    field_id,
                    value_type,
                    0,
                    0,
                    value,
                )
                return
        mods.append((field_id, value_type, 0, 0, value))

    def apply(entry: list[object], policy: tuple[int, int, int]) -> None:
        mods = entry[3]
        assert isinstance(mods, list)
        maximum, initial, regen = policy
        for field_id, value in (
            ("isto", maximum),
            ("isit", initial),
            ("istr", regen),
            ("isst", 0),
        ):
            set_mod(mods, field_id, value)

    entry_by_id: dict[str, list[object]] = {}
    for entry in entries:
        table, old, new, _mods = entry
        old_id = str(old).replace("\0", "")
        new_id = str(new).replace("\0", "")
        if new_id:
            entry_by_id[new_id] = entry
        elif old_id:
            entry_by_id.setdefault(old_id, entry)

    normal_policy = (1, 1, 1)
    display_policy = (0, 0, 0)
    for ident in WORKSHOP_DISPLAY_ITEM_IDS:
        entry = entry_by_id.get(ident)
        _require(
            entry is not None,
            "missing generated display item: " + ident,
        )
        assert entry is not None
        apply(entry, display_policy)
    purchased_items = tuple(
        dict.fromkeys(
            item_id
            for spec in WORKSHOP_SHOP_SPECS
            for item_id in spec.purchase_items
        )
    )
    _require(
        not (set(purchased_items) & set(WORKSHOP_DISPLAY_ITEM_IDS)),
        "formula display items cannot also be purchasable",
    )
    for ident in purchased_items:
        entry = entry_by_id.get(ident)
        if entry is None:
            entry = [0, ident, "\0\0\0\0", []]
            entries.append(entry)
            entry_by_id[ident] = entry
        apply(entry, normal_policy)
        set_mod(entry[3], "ureq", b"", 3)
    item_path.write_bytes(
        DOBJ.write_objects_bytes(
            version,
            [
                (entry[0], entry[1], entry[2], entry[3])
                for entry in entries
            ],
            False,
        )
    )


def validate_against_game(
    recipes: list[Recipe],
    *,
    game: str | None = None,
    locale: str = "zhcn",
) -> None:
    """Validate IDs and item classes against the installed game CASC."""
    import os
    import sys

    doctor = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
    sys.path.insert(0, str(doctor))
    from doctor.data.casc_wc3 import CascWC3
    from doctor.data.objects import GameBase

    candidates = [
        Path(game) if game else None,
        Path(os.environ["WC3_GAME"]) if os.environ.get("WC3_GAME") else None,
        Path(r"H:\Games\Warcraft III"),
        Path(r"H:\Games\Warcraft III Reforged"),
    ]
    root = next(
        (
            candidate
            for candidate in candidates
            if candidate is not None
            and (candidate / ".build.info").is_file()
            and (candidate / "Data" / "data").is_dir()
        ),
        None,
    )
    _require(root is not None, "Warcraft III CASC root was not found")
    casc = CascWC3(str(root))
    try:
        table = GameBase(
            casc=casc,
            balance=None,
            locale=locale,
        ).table("item")
    finally:
        casc.on_close()

    allowed_input_classes = {
        "Permanent",
        "Miscellaneous",
        "Artifact",
    }
    allowed_output_classes = {
        "Permanent",
        "Miscellaneous",
        "Artifact",
    }
    for recipe in recipes:
        for ingredient in recipe.inputs:
            row = table.get(ingredient.item_id)
            _require(
                row is not None,
                "missing input item: " + ingredient.item_id,
            )
            _require(
                str(row.get("class")) in allowed_input_classes,
                "%s is not a passive permanent/miscellaneous item"
                % ingredient.item_id,
            )
        output = table.get(recipe.output_id)
        if recipe.output_id in CUSTOM_OUTPUT_IDS:
            continue
        _require(
            output is not None,
            "missing output item: " + recipe.output_id,
        )
        _require(
            str(output.get("class")) in allowed_output_classes,
            "%s has a disallowed output class" % recipe.output_id,
        )
    allowed_shop_classes = {
        "Permanent",
        "Miscellaneous",
        "Artifact",
        "PowerUp",
        "Purchasable",
        "Charged",
    }
    for spec in WORKSHOP_SHOP_SPECS:
        for item_id in spec.purchase_items:
            if item_id in {
                STONE_ITEM_ID,
                TALENT_RETRAIN_ITEM_ID,
            }:
                continue
            row = table.get(item_id)
            _require(
                row is not None,
                "%s sells missing item: %s" % (spec.name, item_id),
            )
            _require(
                str(row.get("class")) in allowed_shop_classes,
                "%s has invalid shop item class: %s"
                % (item_id, row.get("class")),
            )


def jass_string(value: str) -> str:
    return (
        '"'
        + value.replace("\\", "\\\\").replace('"', '\\"')
        + '"'
    )


def jass_rawcode(value: str) -> str:
    _object_id(value, "rawcode")
    return "'" + value + "'"


def render_recipe_loader(recipes: list[Recipe]) -> str:
    lines = [
        "function SYN_LoadRecipeData takes nothing returns nothing",
        "    set SYN_RECIPE_COUNT = %d" % len(recipes),
    ]
    for index, recipe in enumerate(recipes):
        lines.extend(
            [
                "    set SYN_RECIPE_PRIORITY[%d] = %d"
                % (index, recipe.priority),
                "    set SYN_RECIPE_INPUT_TOTAL[%d] = %d"
                % (index, recipe.input_total),
                "    set SYN_RECIPE_ING_COUNT[%d] = %d"
                % (index, len(recipe.inputs)),
                "    set SYN_RECIPE_RESULT_ID[%d] = %s"
                % (index, jass_rawcode(recipe.output_id)),
                "    set SYN_RECIPE_RESULT_COUNT[%d] = %d"
                % (index, recipe.output_count),
                "    set SYN_RECIPE_UNIQUE[%d] = %d"
                % (index, 1 if recipe.unique_output else 0),
                "    set SYN_RECIPE_ID[%d] = %s"
                % (index, jass_string(recipe.recipe_id)),
                "    set SYN_RECIPE_LABEL[%d] = %s"
                % (index, jass_string(recipe.label)),
            ]
        )
        for input_index, ingredient in enumerate(recipe.inputs):
            cell = index * MAX_INGREDIENTS + input_index
            lines.extend(
                [
                    "    set SYN_RECIPE_ING_ID[%d] = %s"
                    % (cell, jass_rawcode(ingredient.item_id)),
                    "    set SYN_RECIPE_ING_NEED[%d] = %d"
                    % (cell, ingredient.count),
                ]
            )
    lines.append("endfunction")
    return "\n".join(lines)


def patch_talent_script(
    script_dir: Path,
    *,
    enabled: bool,
    recipes: list[Recipe] | None = None,
    standard_item_names: dict[str, str] | None = None,
) -> None:
    globals_path = script_dir / "g.j"
    globals_text = globals_path.read_text(encoding="utf-8")
    updated, count = re.subn(
        r"(?m)^boolean TT_ITEM_SYNTHESIS = (?:true|false)$",
        "boolean TT_ITEM_SYNTHESIS = "
        + ("true" if enabled else "false"),
        globals_text,
    )
    if count != 1:
        raise ValueError(
            "talent global TT_ITEM_SYNTHESIS anchor is not unique"
        )
    if enabled:
        if standard_item_names is None:
            standard_item_names = load_standard_item_names()
        for name, value in MESSAGE_LITERALS.items():
            updated, count = re.subn(
                r'(?m)^string %s = ".*"$' % re.escape(name),
                "string %s = %s" % (name, jass_string(value)),
                updated,
            )
            if count != 1:
                raise ValueError(
                    "talent synthesis message anchor is not unique: "
                    + name
                )
        formula_values = {
            "SYN_FORMULA_TITLE": "四翼合成公式",
            "SYN_FORMULA_DESCRIPTION": (
                render_formula_quest_description(
                    recipes or [],
                    standard_item_names,
                )
            ),
            "SYN_FORMULA_ICON": (
                r"ReplaceableTextures\CommandButtons\BTNManual2.blp"
            ),
        }
        for name, value in formula_values.items():
            replacement = "string %s = %s" % (
                name,
                jass_string(value),
            )
            updated, count = re.subn(
                r'(?m)^string %s = ".*"$' % re.escape(name),
                lambda _match, line=replacement: line,
                updated,
            )
            if count != 1:
                raise ValueError(
                    "talent formula anchor is not unique: " + name
                )
    globals_path.write_text(updated, encoding="utf-8", newline="\n")

    runtime_path = script_dir / "f.j"
    runtime = runtime_path.read_text(encoding="utf-8")
    start_marker = "// SYN_RECIPE_DATA_BEGIN"
    end_marker = "// SYN_RECIPE_DATA_END"
    if runtime.count(start_marker) != 1 or runtime.count(end_marker) != 1:
        raise ValueError(
            "talent synthesis recipe data markers are not unique"
        )
    active = list(recipes or []) if enabled else []
    loader = render_recipe_loader(active)
    pattern = re.compile(
        re.escape(start_marker)
        + r".*?"
        + re.escape(end_marker),
        re.DOTALL,
    )
    replacement = (
        start_marker + "\n" + loader + "\n" + end_marker
    )
    updated, count = pattern.subn(replacement, runtime, count=1)
    if count != 1:
        raise ValueError("could not patch synthesis recipe data")
    runtime_path.write_text(updated, encoding="utf-8", newline="\n")


def is_lost_temple_source(path: Path) -> bool:
    if path.suffix.lower() not in {".w3x", ".w3m"}:
        return False
    normalized = re.sub(r"[^a-z0-9]+", "", path.stem.casefold())
    return "losttemple" in normalized


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--recipes", type=Path, default=DEFAULT_RECIPE_FILE)
    parser.add_argument("--game")
    args = parser.parse_args()
    recipes = load_recipes(args.recipes)
    validate_against_game(recipes, game=args.game)
    print("validated %d Lost Temple synthesis recipes" % len(recipes))
    for recipe in recipes:
        print(
            "%-36s %s"
            % (recipe.recipe_id, recipe.label)
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
