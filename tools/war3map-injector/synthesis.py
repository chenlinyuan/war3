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
UNLOCK_MARKER_ID = "T4C1"
MAX_INPUT_ITEMS = 5
MAX_INGREDIENTS = 5
MAX_RECIPES = 64
SCOPE = "lost_temple"
ID_RE = re.compile(r"^[0-9A-Za-z]{4}$")
FORBIDDEN_INPUT_IDS = {
    STONE_ITEM_ID,
    UNLOCK_MARKER_ID,
    "B30B",
}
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
