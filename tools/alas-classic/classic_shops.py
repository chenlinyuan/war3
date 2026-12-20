"""Classic 1.27 port of the Lost Temple workshops and synthesis system."""

from __future__ import annotations

import re
import shutil
import sys
from dataclasses import replace
from pathlib import Path

from paths import DOCTOR, INJECTOR, ROOT

if str(INJECTOR) not in sys.path:
    sys.path.insert(0, str(INJECTOR))
if str(DOCTOR) not in sys.path:
    sys.path.insert(0, str(DOCTOR))

import synthesis as SYNTHESIS  # noqa: E402
from doctor.data import objects as OBJECTS  # noqa: E402


RUNTIME_MARKER = b"// ALAS_CLASSIC_SHOPS_V1"
STONE_ITEM_ID = SYNTHESIS.STONE_ITEM_ID
STONE_ABILITY_ID = SYNTHESIS.STONE_ABILITY_ID
WORKSHOP_CORE_ITEM_ID = SYNTHESIS.WORKSHOP_CORE_ITEM_ID
WORKSHOP_MENU_OPEN_ABILITY_ID = SYNTHESIS.WORKSHOP_MENU_OPEN_ABILITY_ID
WORKSHOP_PLANNER_UNIT_ID = SYNTHESIS.WORKSHOP_PLANNER_UNIT_ID
WORKSHOP_BASE_UNIT_ID = SYNTHESIS.WORKSHOP_BASE_UNIT_ID
WORKSHOP_UNIT_IDS = SYNTHESIS.WORKSHOP_UNIT_IDS
WORKSHOP_DISPLAY_ITEM_IDS = SYNTHESIS.WORKSHOP_DISPLAY_ITEM_IDS

SHOP_ABILITY_IDS = (
    STONE_ABILITY_ID,
    WORKSHOP_MENU_OPEN_ABILITY_ID,
)
SHOP_ITEM_IDS = (
    STONE_ITEM_ID,
    WORKSHOP_CORE_ITEM_ID,
    *WORKSHOP_DISPLAY_ITEM_IDS,
)
SHOP_UNIT_IDS = (
    WORKSHOP_PLANNER_UNIT_ID,
    *WORKSHOP_UNIT_IDS,
)
SHOP_BROWSER_ITEM_IDS = (
    STONE_ITEM_ID,
    WORKSHOP_CORE_ITEM_ID,
)

# Reforged items absent from 1.27 are replaced by their closest classic
# counterpart.  The recipe JSON remains the single source of truth.
CLASSIC_ITEM_ALIASES = {
    "war2": "ward",
}

ICON_SECRET_STONE = (
    r"ReplaceableTextures\CommandButtons\BTNPhilosophersStone.blp"
)
ICON_WORKSHOP_CORE = r"ReplaceableTextures\CommandButtons\BTNPeasant.blp"
ICON_WORKSHOP_PLANNER = r"ReplaceableTextures\CommandButtons\BTNPeasant.blp"
ICON_FORMULA_QUEST = (
    r"ReplaceableTextures\CommandButtons\BTNManual2.blp"
)

# Derive every workshop from the exact native building that owns the model.
# This keeps the model, scale, blend, sound and shadows in the native game
# definition instead of relying on umdl overrides.
CLASSIC_SHOP_BASES = {
    "hBFA": "hvlt",  # Arcane Vault
    "hBFB": "ovln",  # Voodoo Lounge
    "hBFD": "eden",  # Ancient of Wonders
    "hBFE": "nfrm",  # Frostmourne pedestal
    "hBF9": "ngme",  # Goblin Merchant
    "hBFF": "nhcn",  # Horn of Cenarius
}

SYNTHESIS_STONE_LORE = (
    "天赋觉醒时骤然出现的奇异石头。|n"
    "敲击石面，隐约可见“赫拉迪克方块”的古纹。"
)
WORKSHOP_CORE_DESCRIPTION = (
    "使用后选中本玩家的宝库规划师，没有时会在英雄身边创建一名。"
)


def _mod(
    field_id: str,
    value_type: int,
    value: str | int | float,
    *,
    level: int = 0,
    column: int = 0,
) -> tuple[str, int, int, int, str | int | float, bytes]:
    encoded = value.encode("utf-8") if isinstance(value, str) else value
    return (
        field_id,
        value_type,
        level,
        column,
        encoded,
        b"\0\0\0\0",
    )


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
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        OBJECTS.write_objects_bytes(
            2,
            entries,
            extension in ("w3a", "w3q"),
        )
    )


def _classic_item_id(ident: str) -> str:
    return CLASSIC_ITEM_ALIASES.get(ident, ident)


def classic_recipes(
    names: dict[str, str] | None = None,
) -> list[SYNTHESIS.Recipe]:
    """Load the shared recipes with only the verified 1.27 item alias."""
    standard_names = names or classic_item_names()
    recipes = []
    for recipe in SYNTHESIS.load_recipes():
        inputs = tuple(
            SYNTHESIS.Ingredient(
                _classic_item_id(ingredient.item_id),
                ingredient.count,
            )
            for ingredient in recipe.inputs
        )
        output_id = _classic_item_id(recipe.output_id)
        label = recipe.label
        if output_id in {"rat9", "ratc", "ratf"}:
            temporary = SYNTHESIS.Recipe(
                recipe_id=recipe.recipe_id,
                enabled=recipe.enabled,
                priority=recipe.priority,
                inputs=inputs,
                output_id=output_id,
                output_count=recipe.output_count,
                label=label,
                unique_output=recipe.unique_output,
            )
            label = (
                _formula_material_line(temporary, standard_names)
                + "→"
                + SYNTHESIS.display_item_name(
                    output_id,
                    standard_names,
                )
            )
        recipes.append(
            SYNTHESIS.Recipe(
                recipe_id=recipe.recipe_id,
                enabled=recipe.enabled,
                priority=recipe.priority,
                inputs=inputs,
                output_id=output_id,
                output_count=recipe.output_count,
                label=label,
                unique_output=recipe.unique_output,
            )
        )
    SYNTHESIS.validate_acyclic(recipes)
    return recipes


def classic_shop_specs() -> tuple[SYNTHESIS.ShopSpec, ...]:
    return tuple(
        replace(
            spec,
            purchase_items=tuple(
                _classic_item_id(ident)
                for ident in spec.purchase_items
                if ident != SYNTHESIS.TALENT_RETRAIN_ITEM_ID
            ),
        )
        for spec in SYNTHESIS.WORKSHOP_SHOP_SPECS
    )


def classic_item_names() -> dict[str, str]:
    names = SYNTHESIS.load_standard_item_names("classic")
    normalized = {}
    for ident, name in names.items():
        updated = name
        if any("\u4e00" <= char <= "\u9fff" for char in name):
            updated = re.sub(r" +(?=[+\-×]?\d)", "", updated)
            updated = re.sub(r"(?<=[+\-×]) +(?=\d)", "", updated)
        normalized[ident] = updated
    return normalized


def validate_classic_catalog(
    recipes: list[SYNTHESIS.Recipe] | None = None,
    specs: tuple[SYNTHESIS.ShopSpec, ...] | None = None,
    names: dict[str, str] | None = None,
) -> None:
    active_recipes = recipes or classic_recipes()
    active_specs = specs or classic_shop_specs()
    standard_names = names or classic_item_names()
    custom_ids = {
        *SHOP_ITEM_IDS,
        *SYNTHESIS.CUSTOM_OUTPUT_IDS,
    }

    missing: list[str] = []
    for recipe in active_recipes:
        for ingredient in recipe.inputs:
            if (
                ingredient.item_id not in standard_names
                and ingredient.item_id not in custom_ids
            ):
                missing.append(ingredient.item_id)
        if (
            recipe.output_id not in standard_names
            and recipe.output_id not in custom_ids
        ):
            missing.append(recipe.output_id)
    for spec in active_specs:
        if len(spec.items) > SYNTHESIS.MAX_SHOP_ITEMS:
            raise RuntimeError(
                "%s has %d items; classic shop limit is %d"
                % (
                    spec.name,
                    len(spec.items),
                    SYNTHESIS.MAX_SHOP_ITEMS,
                )
            )
        for ident in spec.purchase_items:
            if ident == STONE_ITEM_ID:
                continue
            if ident not in standard_names and ident not in custom_ids:
                missing.append(ident)
    if missing:
        raise RuntimeError(
            "classic shop catalog is missing items: "
            + ", ".join(sorted(set(missing)))
        )
    displayed = {
        ident
        for spec in active_specs
        for ident in spec.display_items
    }
    if displayed != set(WORKSHOP_DISPLAY_ITEM_IDS):
        raise RuntimeError(
            "classic formula shops do not display every formula item"
        )
    if SYNTHESIS.TALENT_RETRAIN_ITEM_ID in {
        ident
        for spec in active_specs
        for ident in spec.items
    }:
        raise RuntimeError(
            "classic shops must not include the talent retrain book"
        )


def _formula_material_name(
    ident: str,
    names: dict[str, str],
) -> str:
    override = SYNTHESIS.DISPLAY_NAME_OVERRIDES.get(ident)
    if override is not None:
        return override
    if ident in names:
        return names[ident]
    return SYNTHESIS.MATERIAL_NAMES[ident]


def _formula_material_line(
    recipe: SYNTHESIS.Recipe,
    names: dict[str, str],
) -> str:
    return "+".join(
        _formula_material_name(ingredient.item_id, names)
        + ("" if ingredient.count == 1 else "×%d" % ingredient.count)
        for ingredient in recipe.inputs
    )


def render_formula_quest_description(
    recipes: list[SYNTHESIS.Recipe],
    names: dict[str, str],
) -> str:
    by_output = {
        recipe.output_id: recipe
        for recipe in recipes
        if recipe.enabled and recipe.unique_output
    }
    lines = [
        "|cffff8c00四翼合成公式|r",
        "背包中没有宝库部署核心时，选中英雄后输入 |cffffcc00additem 宝库部署核心|r。",
        "使用宝库部署核心选中宝库规划师。",
        "在规划师的建造栏选择所需宝库并放置到空地。",
        "在宝库购买秘石与各阶根基物品。",
        "使用秘石继续合成中间装备。",
        "",
    ]
    for ident, display_name, _icon_key in SYNTHESIS.WING_OUTPUT_SPECS:
        recipe = by_output.get(ident)
        if recipe is None:
            raise RuntimeError("missing classic wing recipe: " + ident)
        lines.extend([
            "|cff66ccff%s|r" % display_name,
            _formula_material_line(recipe, names),
            "",
        ])
    lines.append(
        "将秘石和对应五件材料放入英雄标准六格，点击秘石合成。"
    )
    return "|n".join(lines)


def render_recipe_loader(recipes: list[SYNTHESIS.Recipe]) -> str:
    lines = [
        "function ACS_LoadRecipeData takes nothing returns nothing",
        "    set ACS_RECIPE_COUNT = %d" % len(recipes),
    ]
    for index, recipe in enumerate(recipes):
        lines.extend([
            "    set ACS_RECIPE_PRIORITY[%d] = %d"
            % (index, recipe.priority),
            "    set ACS_RECIPE_INPUT_TOTAL[%d] = %d"
            % (index, recipe.input_total),
            "    set ACS_RECIPE_ING_COUNT[%d] = %d"
            % (index, len(recipe.inputs)),
            "    set ACS_RECIPE_RESULT_ID[%d] = '%s'"
            % (index, recipe.output_id),
            "    set ACS_RECIPE_RESULT_COUNT[%d] = %d"
            % (index, recipe.output_count),
            "    set ACS_RECIPE_UNIQUE[%d] = %d"
            % (index, 1 if recipe.unique_output else 0),
            "    set ACS_RECIPE_ID[%d] = %s"
            % (index, SYNTHESIS.jass_string(recipe.recipe_id)),
            "    set ACS_RECIPE_LABEL[%d] = %s"
            % (index, SYNTHESIS.jass_string(recipe.label)),
        ])
        for ingredient_index, ingredient in enumerate(recipe.inputs):
            cell = (
                index * SYNTHESIS.MAX_INGREDIENTS + ingredient_index
            )
            lines.extend([
                "    set ACS_RECIPE_ING_ID[%d] = '%s'"
                % (cell, ingredient.item_id),
                "    set ACS_RECIPE_ING_NEED[%d] = %d"
                % (cell, ingredient.count),
            ])
    lines.append("endfunction")
    return "\n".join(lines)


def shop_payload_dir(root: Path | None = None) -> Path:
    """Resolve source and PyInstaller-frozen payload locations."""
    base = root if root is not None else ROOT
    return base / "tools" / "alas-classic" / "payload" / "shops"


def prepare_shop_script(
    work: Path,
    recipes: list[SYNTHESIS.Recipe] | None = None,
    names: dict[str, str] | None = None,
) -> Path:
    active_recipes = recipes or classic_recipes()
    standard_names = names or classic_item_names()
    validate_classic_catalog(active_recipes, names=standard_names)

    source = shop_payload_dir()
    if not source.is_dir():
        raise RuntimeError(
            "classic shop payload is missing: " + str(source)
        )
    target = work / "_shop_script"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)

    globals_path = target / "g.j"
    globals_text = globals_path.read_text(encoding="utf-8")
    description = render_formula_quest_description(
        active_recipes,
        standard_names,
    )
    replacement = (
        "string ACS_FORMULA_DESCRIPTION = "
        + SYNTHESIS.jass_string(description)
    )
    updated, count = re.subn(
        r"(?m)^string ACS_FORMULA_DESCRIPTION = .*$",
        lambda _match: replacement,
        globals_text,
    )
    if count != 1:
        raise RuntimeError(
            "classic shop formula description anchor is not unique"
        )
    globals_path.write_text(updated, encoding="utf-8", newline="\n")

    runtime_path = target / "f.j"
    runtime = runtime_path.read_text(encoding="utf-8")
    start_marker = "// ACS_RECIPE_DATA_BEGIN"
    end_marker = "// ACS_RECIPE_DATA_END"
    if runtime.count(start_marker) != 1 or runtime.count(end_marker) != 1:
        raise RuntimeError(
            "classic shop recipe data markers are not unique"
        )
    pattern = re.compile(
        re.escape(start_marker)
        + r".*?"
        + re.escape(end_marker),
        re.DOTALL,
    )
    replacement = (
        start_marker
        + "\n"
        + render_recipe_loader(active_recipes)
        + "\n"
        + end_marker
    )
    updated, count = pattern.subn(replacement, runtime, count=1)
    if count != 1:
        raise RuntimeError("could not patch classic shop recipe data")
    runtime_path.write_text(updated, encoding="utf-8", newline="\n")
    return target


def _ability_entry(
    ident: str,
    name: str,
    description: str,
    icon: str,
    cooldown: float,
    script_id: str,
) -> tuple:
    return (
        1,
        "ANcl",
        ident,
        (
            _string("anam", name),
            _string("atp1", name, level=1),
            _string("aub1", description, level=1),
            _string("aart", icon),
            _string("arar", icon),
            _integer("aite", 1),
            _integer("aher", 0),
            _integer("alev", 1),
            _real("Ncl1", 0.0, level=1, column=1),
            _integer("Ncl2", 0, level=1, column=2),
            _integer("Ncl3", 1, level=1, column=3),
            _real("Ncl4", 0.0, level=1, column=4),
            _integer("Ncl5", 0, level=1, column=5),
            _string("Ncl6", script_id, level=1, column=6),
            _real("acdn", cooldown, level=1),
            _integer("amcs", 0, level=1),
            _string("acat", ""),
        ),
    )


def _custom_item_entry(
    ident: str,
    name: str,
    tip: str,
    description: str,
    icon: str,
    abilities: str,
    cooldown_id: str,
    *,
    item_class: str,
    stock: tuple[int, int, int, int] | None = None,
    droppable: int = 1,
) -> tuple:
    mods = [
        _string("unam", name),
        _string("utip", tip),
        _string("utub", description),
        _string("ides", description),
        _string("iabi", abilities),
        _string("icid", cooldown_id),
        _string("iico", icon),
        _string("icla", item_class),
        _integer("ilev", 0),
        _integer("igol", 0),
        _integer("ihtp", 75),
        _integer("iusa", 1),
        _integer("iuse", 0),
        _integer("idro", droppable),
        _integer("idrp", 0),
        _integer("iper", 0),
        _integer("ipaw", 0),
        _integer("ipow", 0),
        _integer("isel", 0),
    ]
    if stock is not None:
        for field_id, value in zip(
            ("isto", "isit", "istr", "isst"),
            stock,
        ):
            mods.append(_integer(field_id, value))
    return (1, "engs", ident, tuple(mods))


def _display_item_entry(
    ident: str,
    name: str,
    description: str,
    icon: str,
) -> tuple:
    return (
        1,
        "engs",
        ident,
        (
            _string("unam", name),
            _string("utip", name),
            _string("utub", description),
            _string("ides", description),
            _string("iabi", ""),
            _string("icid", ""),
            _string("iico", icon),
            _string("icla", "Miscellaneous"),
            _integer("ilev", 0),
            _integer("igol", 0),
            _integer("ilum", 0),
            _integer("ihtp", 1),
            _integer("iusa", 0),
            _integer("iuse", 0),
            _integer("idro", 0),
            _integer("idrp", 0),
            _integer("iper", 0),
            _integer("ipaw", 0),
            _integer("ipow", 0),
            _integer("isel", 0),
            _integer("isto", 0),
            _integer("isit", 0),
            _integer("istr", 0),
            _integer("isst", 0),
        ),
    )


def _shop_unit_entry(spec: SYNTHESIS.ShopSpec) -> tuple:
    sold_items = ",".join(spec.items)
    mods = [
        _string("unam", spec.name),
        _string("utip", spec.name),
        _string("utub", spec.description),
        _string("uico", spec.icon),
        _integer("uhpm", spec.max_hp),
        _string("uabi", "Aneu,Apit"),
        _integer("uaen", 0),
        _integer("uwu1", 0),
        _integer("uwu2", 0),
        _integer("ua1b", 0),
        _integer("ua2b", 0),
        _real("uacq", 0.0),
        _string("utyp", "Mechanical"),
        _string("urac", "human"),
        # Race-native shops read Makeitems (umki), while neutral shops read
        # Sellitems (usei).  Set both so a native model base cannot leak its
        # original merchandise.
        _string("usei", sold_items),
        _string("umki", sold_items),
        _string("umvt", "none"),
        _integer("umvs", 0),
        _integer("umas", 0),
        _integer("umis", 0),
        _real("umvr", 0.0),
        _string("upat", spec.pathing_texture),
        _real("ucol", spec.collision_size),
        _string("upar", ""),
        _string("upap", SYNTHESIS.WORKSHOP_PREVENT_PLACEMENT),
        _integer("ugol", 0),
        _integer("ulum", 0),
        _string("ureq", ""),
        _integer("urqc", 0),
        _string("uupt", ""),
        _string("upgr", ""),
    ]
    return (
        1,
        CLASSIC_SHOP_BASES[spec.unit_id],
        spec.unit_id,
        tuple(mods),
    )


def _planner_unit_entry(
    specs: tuple[SYNTHESIS.ShopSpec, ...],
) -> tuple:
    return (
        1,
        "hpea",
        WORKSHOP_PLANNER_UNIT_ID,
        (
            _string("unam", "宝库规划师"),
            _string("utip", "宝库规划师"),
            _string(
                "utub",
                "选择原版建造命令放置宝库。",
            ),
            _string("uico", ICON_WORKSHOP_PLANNER),
            _string("uabi", "Ahar,Ahrp,Avul"),
            _string("utyp", "Peon"),
            _string("ubui", ",".join(spec.unit_id for spec in specs)),
            _integer("umvs", 522),
            _integer("ufoo", 0),
            _integer("ugol", 0),
            _integer("ulum", 0),
            _string("ureq", ""),
            _integer("urqc", 0),
            _string("uupt", ""),
            _string("upgr", ""),
        ),
    )


def build_shop_objects(
    work: Path,
    wing_config,
    recipes: list[SYNTHESIS.Recipe] | None = None,
    names: dict[str, str] | None = None,
) -> dict[str, Path]:
    active_recipes = recipes or classic_recipes()
    standard_names = names or classic_item_names()
    specs = classic_shop_specs()
    validate_classic_catalog(
        active_recipes,
        specs,
        standard_names,
    )

    output_dir = work / "shops"
    output_dir.mkdir(parents=True, exist_ok=True)

    ability_entries = [
        _ability_entry(
            STONE_ABILITY_ID,
            "秘石",
            SYNTHESIS_STONE_LORE,
            ICON_SECRET_STONE,
            0.5,
            "synthesis",
        ),
        _ability_entry(
            WORKSHOP_MENU_OPEN_ABILITY_ID,
            "选择宝库规划师",
            WORKSHOP_CORE_DESCRIPTION,
            ICON_WORKSHOP_CORE,
            1.0,
            "workshopmenuopen",
        ),
    ]
    ability_path = output_dir / "shops.w3a"
    _write_entries(ability_path, "w3a", ability_entries)

    item_entries = [
        _custom_item_entry(
            STONE_ITEM_ID,
            "|cff6295E3秘石|r",
            "秘石",
            SYNTHESIS_STONE_LORE,
            ICON_SECRET_STONE,
            STONE_ABILITY_ID,
            STONE_ABILITY_ID,
            item_class="Miscellaneous",
            stock=(1, 1, 1, 0),
        ),
        _custom_item_entry(
            WORKSHOP_CORE_ITEM_ID,
            "|cffff8c00宝库部署核心|r",
            "宝库部署核心",
            WORKSHOP_CORE_DESCRIPTION,
            ICON_WORKSHOP_CORE,
            WORKSHOP_MENU_OPEN_ABILITY_ID,
            WORKSHOP_MENU_OPEN_ABILITY_ID,
            item_class="Miscellaneous",
        ),
    ]
    for output_id in (
        *SYNTHESIS.PROGRESSION_FORMULA_OUTPUTS,
        *SYNTHESIS.ARTIFACT_FORMULA_OUTPUTS,
    ):
        display_id = SYNTHESIS.FORMULA_DISPLAY_SPECS[output_id][0]
        display_name = SYNTHESIS.display_item_name(
            output_id,
            standard_names,
        )
        icon = SYNTHESIS.FORMULA_DISPLAY_SPECS[output_id][2]
        item_entries.append(
            _display_item_entry(
                display_id,
                display_name,
                SYNTHESIS.render_display_item_tooltip(
                    active_recipes,
                    output_id,
                    standard_names,
                ),
                icon,
            )
        )
    for (output_id, display_name, icon_key), display_id in zip(
        SYNTHESIS.WING_OUTPUT_SPECS,
        SYNTHESIS.WORKSHOP_GALLERY_ITEM_IDS,
    ):
        item_entries.append(
            _display_item_entry(
                display_id,
                display_name,
                SYNTHESIS.render_display_item_tooltip(
                    active_recipes,
                    output_id,
                    standard_names,
                ),
                str(wing_config.ICONS[icon_key]),
            )
        )
    item_path = output_dir / "shops.w3t"
    _write_entries(item_path, "w3t", item_entries)

    unit_entries = [
        *[_shop_unit_entry(spec) for spec in specs],
        _planner_unit_entry(specs),
    ]
    unit_path = output_dir / "shops.w3u"
    _write_entries(unit_path, "w3u", unit_entries)

    return {
        "w3a": ability_path,
        "w3t": item_path,
        "w3u": unit_path,
    }


def patch_shop_item_stock(item_path: Path) -> None:
    """Apply static stock fields to the already merged classic w3t."""
    raw = item_path.read_bytes()
    version, entries, consumed = OBJECTS.read_objects_bytes(
        raw,
        False,
        fname=item_path.name,
        with_end=True,
    )
    if consumed != len(raw):
        raise RuntimeError("classic item object data has trailing bytes")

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

    def apply(entry: list, policy: tuple[int, int, int, int]) -> None:
        mods = entry[3]
        for field_id, value in zip(
            ("isto", "isit", "istr", "isst"),
            policy,
        ):
            set_mod(mods, field_id, value)

    entry_by_id: dict[str, list] = {}
    for entry in entries:
        old_id = str(entry[1]).replace("\0", "")
        new_id = str(entry[2]).replace("\0", "")
        if new_id:
            entry_by_id[new_id] = entry
        elif old_id:
            entry_by_id.setdefault(old_id, entry)

    display_policy = (0, 0, 0, 0)
    for ident in WORKSHOP_DISPLAY_ITEM_IDS:
        entry = entry_by_id.get(ident)
        if entry is None:
            raise RuntimeError(
                "missing classic formula display item: " + ident
            )
        apply(entry, display_policy)

    purchased = tuple(
        dict.fromkeys(
            ident
            for spec in classic_shop_specs()
            for ident in spec.purchase_items
        )
    )
    if set(purchased) & set(WORKSHOP_DISPLAY_ITEM_IDS):
        raise RuntimeError(
            "classic formula display items cannot be purchased"
        )
    normal_policy = (1, 1, 1, 0)
    for ident in purchased:
        entry = entry_by_id.get(ident)
        if entry is None:
            entry = [0, ident, "\0\0\0\0", []]
            entries.append(entry)
            entry_by_id[ident] = entry
        apply(entry, normal_policy)
        set_mod(entry[3], "ureq", b"", 3)

    item_path.write_bytes(
        OBJECTS.write_objects_bytes(
            version,
            [
                (entry[0], entry[1], entry[2], entry[3])
                for entry in entries
            ],
            False,
        )
    )


def shop_script_failures(script_dir: Path) -> list[str]:
    failures: list[str] = []
    globals_text = (script_dir / "g.j").read_text(encoding="utf-8")
    runtime_text = (script_dir / "f.j").read_text(encoding="utf-8")
    main_text = (script_dir / "m.j").read_text(encoding="utf-8")
    combined = globals_text + "\n" + runtime_text + "\n" + main_text
    for token in (
        RUNTIME_MARKER.decode("ascii"),
        "function ACS_Init takes",
        "function ACS_TryCraft takes",
        "call ACS_Init()",
    ):
        if token not in combined:
            failures.append("missing shop runtime token: " + token)
    for forbidden in (
        "Blz",
        "ConvertLoadoutSlot",
        "UnitExtendedInventorySize",
        "UnitItemInBagSlot",
        "EVENT_PLAYER_UNIT_DAMAGED",
        "TT_",
        "I210",
        "A1D2",
        "ACS_OnShopItemSold",
        "ACS_IsWorkshopShop",
        "EVENT_PLAYER_UNIT_SELL_ITEM",
    ):
        if forbidden in combined:
            failures.append("forbidden classic shop token: " + forbidden)
    return failures
