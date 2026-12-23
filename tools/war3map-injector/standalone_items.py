"""Build standalone ALAS items without requiring talents or a custom bag."""

from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP_DIR = ROOT / "tools" / "alas-offline"
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"

for path in (HERE, APP_DIR, DOCTOR):
    text = str(path)
    if text not in sys.path:
        sys.path.insert(0, text)

import build_engineering_terminal as ENGINEERING  # noqa: E402
import build_losttemple_talent_tree as TALENT_BUILDER  # noqa: E402
import campaign_paths as CAMP  # noqa: E402
import merge_w3obj as M  # noqa: E402
import synthesis as SYNTHESIS  # noqa: E402
import war3mpq as W  # noqa: E402
from doctor.data import objects as DOBJ  # noqa: E402


TERMINAL_ABILITY_IDS = {"A1B0", "A1B9", "A1BA"}
TERMINAL_ITEM_IDS = {"I10B", "I10D"}
RUNTIME_OBJECT_EXTENSIONS = ("w3a", "w3t", "w3h", "w3u", "w3q")

STANDALONE_RUNTIME = r"""
function EET_UnitHasItem takes unit u, integer itemId returns boolean
    local integer slot = 0
    local integer bagSize = 0
    local item current
    if u == null or GetUnitTypeId(u) == 0 then
        return false
    endif
    loop
        exitwhen slot >= 6
        set current = UnitItemInSlot(u, slot)
        if current != null and GetItemTypeId(current) == itemId then
            set current = null
            return true
        endif
        set slot = slot + 1
    endloop
    set bagSize = UnitExtendedInventorySize(u)
    set slot = 0
    loop
        exitwhen slot >= bagSize or slot >= 30
        set current = UnitItemInBagSlot(u, slot)
        if current != null and GetItemTypeId(current) == itemId then
            set current = null
            return true
        endif
        set slot = slot + 1
    endloop
    set slot = 0
    loop
        exitwhen slot >= 9
        set current = BlzUnitItemInEquipmentSlot(u, ConvertLoadoutSlot(slot))
        if current != null and GetItemTypeId(current) == itemId then
            set current = null
            return true
        endif
        set slot = slot + 1
    endloop
    set current = null
    return false
endfunction

function EET_PlayerTerminalMask takes player p returns integer
    local group g
    local unit u
    local integer mask = 0
    if p == null then
        return 0
    endif
    set g = CreateGroup()
    call GroupEnumUnitsOfPlayer(g, p, null)
    loop
        set u = FirstOfGroup(g)
        exitwhen u == null
        call GroupRemoveUnit(g, u)
        if EET_UnitHasItem(u, 'I10D') then
            call DestroyGroup(g)
            set g = null
            set u = null
            return 2
        elseif mask == 0 and EET_UnitHasItem(u, 'I10B') then
            set mask = 1
        endif
    endloop
    call DestroyGroup(g)
    set g = null
    set u = null
    return mask
endfunction

function EET_PlayerHasExcellentTerminal takes player p returns boolean
    return EET_PlayerTerminalMask(p) == 2
endfunction

function EET_EnsureEngineeringRuntime takes player owner returns nothing
    call EEB_RobotPrepare()
    if owner != null then
        call EEB_ActivatePlayer(owner)
    endif
    if not EET_ENGINEERING_RUNTIME_STARTED then
        set EET_ENGINEERING_RUNTIME_STARTED = true
        call EET_FireLogInit()
    endif
endfunction

function EET_ActivateEngineeringRuntime takes player p, integer terminalMask returns nothing
    if p == null or terminalMask == 0 then
        return
    endif
    call EET_EnsureEngineeringRuntime(p)
endfunction

function EET_SyncStandaloneRuntimeForPlayer takes player p returns nothing
    local integer terminalMask
    if p == null then
        return
    endif
    set terminalMask = EET_PlayerTerminalMask(p)
    call EET_ActivateEngineeringRuntime(p, terminalMask)
endfunction

function EET_SyncPreplacedEngineeringUnits takes nothing returns nothing
    local group g = CreateGroup()
    local unit u
    local integer unitType
    call GroupEnumUnitsInRect(g, bj_mapInitialPlayableArea, null)
    loop
        set u = FirstOfGroup(g)
        exitwhen u == null
        call GroupRemoveUnit(g, u)
        set unitType = GetUnitTypeId(u)
        if EEB_IsRobotType(unitType) then
            call EET_EnsureEngineeringRuntime(GetOwningPlayer(u))
        elseif EET_IsFireTowerType(unitType) then
            call EET_EnsureEngineeringRuntime(null)
        endif
    endloop
    call DestroyGroup(g)
    set g = null
    set u = null
endfunction

function EET_SyncAllStandaloneRuntime takes nothing returns nothing
    local integer playerId = 0
    loop
        exitwhen playerId >= bj_MAX_PLAYERS
        call EET_SyncStandaloneRuntimeForPlayer(Player(playerId))
        set playerId = playerId + 1
    endloop
    call EET_SyncPreplacedEngineeringUnits()
endfunction

function EET_OnStandaloneRuntimeItemEvent takes nothing returns nothing
    local unit u = GetTriggerUnit()
    call TriggerSleepAction(0.05)
    if u != null and GetUnitTypeId(u) != 0 then
        call EET_SyncStandaloneRuntimeForPlayer(GetOwningPlayer(u))
    endif
    set u = null
endfunction

function EET_InitStandaloneRuntime takes nothing returns nothing
    if EET_STANDALONE_TRIGGER != null then
        return
    endif
    set EET_STANDALONE_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(EET_STANDALONE_TRIGGER, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerRegisterAnyUnitEventBJ(EET_STANDALONE_TRIGGER, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(EET_STANDALONE_TRIGGER, function EET_OnStandaloneRuntimeItemEvent)
    call TimerStart(CreateTimer(), 0.35, false, function EET_SyncAllStandaloneRuntime)
endfunction
"""


TERMINAL_AUTH_RUNTIME = r"""
function EET_SyncEngineeringAuthorization takes player p returns nothing
    local integer allowed = 0
    local integer terminalMask
    if p == null then
        return
    endif
    set terminalMask = EET_PlayerTerminalMask(p)
    call EET_ActivateEngineeringRuntime(p, terminalMask)
    if terminalMask == 2 then
        set allowed = 1
    endif
    call SetPlayerTechMaxAllowed(p, 'R0EV', 1)
    call SetPlayerTechResearched(p, 'R0EV', allowed)
    call SetPlayerTechMaxAllowed(p, 'R0ES', allowed)
    call SetPlayerTechMaxAllowed(p, 'R0ET', allowed)
    call SetPlayerTechMaxAllowed(p, 'R0EU', allowed)
endfunction

function EET_SyncAllEngineeringAuthorization takes nothing returns nothing
    local integer playerId = 0
    loop
        exitwhen playerId >= bj_MAX_PLAYERS
        call EET_SyncEngineeringAuthorization(Player(playerId))
        set playerId = playerId + 1
    endloop
    call EET_SyncPreplacedEngineeringUnits()
endfunction

function EET_OnTerminalItemEvent takes nothing returns nothing
    local unit u = GetTriggerUnit()
    call TriggerSleepAction(0.05)
    if u != null and GetUnitTypeId(u) != 0 then
        call EET_SyncEngineeringAuthorization(GetOwningPlayer(u))
    endif
    set u = null
endfunction

function EET_InitTerminalAuthorization takes nothing returns nothing
    if EET_AUTH_TRIGGER != null then
        return
    endif
    set EET_AUTH_TRIGGER = CreateTrigger()
    call TriggerRegisterAnyUnitEventBJ(EET_AUTH_TRIGGER, EVENT_PLAYER_UNIT_PICKUP_ITEM)
    call TriggerRegisterAnyUnitEventBJ(EET_AUTH_TRIGGER, EVENT_PLAYER_UNIT_DROP_ITEM)
    call TriggerAddAction(EET_AUTH_TRIGGER, function EET_OnTerminalItemEvent)
    call TimerStart(CreateTimer(), 0.35, false, function EET_SyncAllEngineeringAuthorization)
endfunction
"""


def _read_script(archive) -> bytes:
    for internal in (
        "war3map.lua",
        r"scripts\war3map.lua",
        r"Scripts\war3map.lua",
        "war3map.j",
        r"scripts\war3map.j",
        r"Scripts\war3map.j",
    ):
        data = archive.read_file(internal)
        if data:
            return data
    return b""


def _campaign_chapter_keys(path: Path) -> list[str]:
    ordered = CAMP.campaign_chapter_order(path)
    outer = W.MPQArchive(str(path))
    try:
        available = [
            CAMP.normalize_chapter_name(name)
            for name in outer.listfile
            if name.lower().endswith((".w3x", ".w3m"))
        ]
    finally:
        outer.close()
    if available:
        return CAMP.order_chapter_names(available, ordered)
    return ordered


def _selected_campaign_chapters(
    path: Path,
    chapters: list[str] | tuple[str, ...] | None = None,
) -> list[str]:
    keys = _campaign_chapter_keys(path)
    if not chapters:
        return keys
    wanted = {
        CAMP.normalize_chapter_name(name).casefold()
        for name in chapters
        if str(name).strip()
    }
    selected = [
        key
        for key in keys
        if CAMP.normalize_chapter_name(key).casefold() in wanted
    ]
    missing = wanted - {
        CAMP.normalize_chapter_name(key).casefold()
        for key in selected
    }
    if missing:
        raise RuntimeError(
            "standalone item chapters not found: "
            + ", ".join(sorted(missing))
        )
    return selected


def _campaign_chapter_data(
    path: Path,
    chapters: list[str] | tuple[str, ...] | None = None,
) -> list[tuple[bytes, bytes]]:
    result: list[tuple[bytes, bytes]] = []
    outer = W.MPQArchive(str(path))
    try:
        keys = _selected_campaign_chapters(path, chapters)
        for key in keys:
            data = outer.read_file(key)
            if not data:
                continue
            with tempfile.TemporaryDirectory(prefix="alas-standalone-") as temp:
                chapter = Path(temp) / Path(key).name
                chapter.write_bytes(data)
                archive = W.MPQArchive(str(chapter))
                try:
                    result.append(
                        (
                            archive.read_file("war3map.w3u") or b"",
                            _read_script(archive),
                        )
                    )
                finally:
                    archive.close()
    finally:
        outer.close()
    return result


def _source_inputs(
    source: Path,
    chapters: list[str] | tuple[str, ...] | None = None,
) -> list[tuple[bytes, bytes]]:
    if source.suffix.lower() == ".w3n":
        inputs = _campaign_chapter_data(source, chapters)
        if inputs:
            return inputs
    archive = W.MPQArchive(str(source))
    try:
        return [
            (
                archive.read_file("war3map.w3u") or b"",
                _read_script(archive),
            )
        ]
    finally:
        archive.close()


def _doctor_objects(
    path: Path,
    version: int,
    entries: list[dict[str, object]],
    *,
    with_levels: bool,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        DOBJ.write_objects_bytes(
            version,
            [TALENT_BUILDER.doctor_object(entry) for entry in entries],
            with_levels,
        )
    )


def _merge_extra_objects(
    target: Path,
    base: bytes,
    extension: str,
    entries: list[dict[str, object]],
) -> None:
    base_path = target.parent / (target.stem + "-base" + target.suffix)
    extra_path = target.parent / (target.stem + "-extra" + target.suffix)
    base_path.write_bytes(base)
    _doctor_objects(
        extra_path,
        2,
        entries,
        with_levels=extension in ("w3a", "w3q"),
    )
    M.merge_files(str(target), [str(base_path), str(extra_path)])


def _engineering_objects(
    source: Path,
    target: Path,
    resource_mode: str,
    chapters: list[str] | tuple[str, ...] | None = None,
) -> tuple[list[Path], str]:
    inputs = _source_inputs(source, chapters)
    selected_mode = ENGINEERING.normalize_resource_mode(resource_mode)
    if selected_mode == ENGINEERING.RESOURCE_MODE_AUTO:
        resolved_inputs = {
            ENGINEERING.resolve_resource_mode(
                selected_mode,
                script,
            )
            for _units, script in inputs
            if script
        }
        resolved_mode = (
            ENGINEERING.RESOURCE_MODE_GOLD_ONLY
            if ENGINEERING.RESOURCE_MODE_GOLD_ONLY in resolved_inputs
            else ENGINEERING.RESOURCE_MODE_GOLD_LUMBER
        )
    else:
        resolved_mode = selected_mode
    game = ENGINEERING.GameBase(locale="zhcn", balance=None)
    try:
        units = {
            str(unit_id): dict(row)
            for unit_id, row in game.table("unit").items()
        }
        for unit_data, _script in inputs:
            units.update(
                ENGINEERING.build_map_unit_table(game, unit_data)
            )
        files, _summary = ENGINEERING.build_object_files(
            game,
            units,
            resolved_mode,
        )
    finally:
        game.casc.on_close()

    target.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for extension in RUNTIME_OBJECT_EXTENSIONS:
        internal = "war3map." + extension
        data = files.get(internal)
        if data is None:
            continue
        path = target / ("engineering." + extension)
        path.write_bytes(data)
        outputs.append(path)

    abilities = [
        entry
        for entry in TALENT_BUILDER.inciting_aura_entries()
        if str(entry["new"]) in TERMINAL_ABILITY_IDS
    ]
    items = [
        TALENT_BUILDER.inciting_totem_item_entry(),
        TALENT_BUILDER.excellent_inciting_totem_item_entry(),
    ]
    buffs = TALENT_BUILDER.inciting_aura_buff_entries()
    for extension, entries in (
        ("w3a", abilities),
        ("w3t", items),
        ("w3h", buffs),
    ):
        index = next(
            (
                item
                for item, path in enumerate(outputs)
                if path.name == "engineering." + extension
            ),
            None,
        )
        path = target / ("engineering-with-terminals." + extension)
        if index is None:
            _doctor_objects(
                path,
                2,
                entries,
                with_levels=extension == "w3a",
            )
            outputs.append(path)
        else:
            original = outputs[index]
            _merge_extra_objects(
                path,
                original.read_bytes(),
                extension,
                entries,
            )
            outputs[index] = path
    return outputs, resolved_mode


def _engineering_script(
    target: Path,
    *,
    debug_logging: bool,
    include_terminal_auth: bool,
) -> Path:
    target.mkdir(parents=True, exist_ok=True)
    declarations = ENGINEERING.script_global_declarations(
        debug_logging=debug_logging,
    )
    declarations.extend([
        "    trigger EET_STANDALONE_TRIGGER = null",
        "    boolean EET_ENGINEERING_RUNTIME_STARTED = false",
    ])
    if include_terminal_auth:
        declarations.append("    trigger EET_AUTH_TRIGGER = null")
    (target / "g.j").write_text(
        "\n".join(declarations) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    terminal_auth = TERMINAL_AUTH_RUNTIME if include_terminal_auth else ""
    (target / "f.j").write_text(
        ENGINEERING.robot_script_module(
            debug_logging=debug_logging,
        )
        + "\n\n"
        + ENGINEERING.FIRE_LOG_SCRIPT_MODULE
        + "\n\n"
        + STANDALONE_RUNTIME
        + "\n\n"
        + terminal_auth,
        encoding="utf-8",
        newline="\n",
    )
    if include_terminal_auth:
        init = "call EET_InitTerminalAuthorization()\n"
    else:
        init = "call EET_InitStandaloneRuntime()\n"
    (target / "m.j").write_text(
        init,
        encoding="utf-8",
        newline="\n",
    )
    return target


def _recipe_loader(recipes: list[SYNTHESIS.Recipe]) -> str:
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
                index * SYNTHESIS.MAX_INGREDIENTS
                + ingredient_index
            )
            lines.extend([
                "    set ACS_RECIPE_ING_ID[%d] = '%s'"
                % (cell, ingredient.item_id),
                "    set ACS_RECIPE_ING_NEED[%d] = %d"
                % (cell, ingredient.count),
            ])
    lines.append("endfunction")
    return "\n".join(lines)


def _workshop_objects(target: Path) -> list[Path]:
    target.mkdir(parents=True, exist_ok=True)
    abilities = [
        TALENT_BUILDER.workshop_menu_open_ability_entry(),
        TALENT_BUILDER.synthesis_ability_entry(),
    ]
    items = [
        TALENT_BUILDER.synthesis_stone_item_entry(),
        TALENT_BUILDER.workshop_core_item_entry(),
        *TALENT_BUILDER.workshop_display_item_entries(),
    ]
    units = TALENT_BUILDER.workshop_unit_entries()
    for entry in units:
        mods = []
        for mod in entry["mods"]:
            if mod[0] != "usei":
                mods.append(mod)
                continue
            kept = [
                ident
                for ident in str(mod[4]).split(",")
                if ident
                and ident != SYNTHESIS.TALENT_RETRAIN_ITEM_ID
            ]
            mods.append((*mod[:4], ",".join(kept)))
        entry["mods"] = mods

    outputs = []
    for extension, entries, with_levels in (
        ("w3a", abilities, True),
        ("w3t", items, False),
        ("w3u", units, False),
    ):
        path = target / ("workshop." + extension)
        _doctor_objects(
            path,
            2,
            entries,
            with_levels=with_levels,
        )
        outputs.append(path)
    return outputs


def _workshop_script(target: Path) -> Path:
    source = (
        ROOT
        / "tools"
        / "alas-classic"
        / "payload"
        / "shops"
    )
    if not source.is_dir():
        raise RuntimeError(
            "standalone workshop payload is missing: " + str(source)
        )
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    runtime_path = target / "f.j"
    runtime = runtime_path.read_text(encoding="utf-8")
    start = "// ACS_RECIPE_DATA_BEGIN"
    end = "// ACS_RECIPE_DATA_END"
    pattern = re.compile(
        re.escape(start) + r".*?" + re.escape(end),
        re.DOTALL,
    )
    replacement = (
        start
        + "\n"
        + _recipe_loader(SYNTHESIS.load_recipes())
        + "\n"
        + end
    )
    updated, count = pattern.subn(replacement, runtime, count=1)
    if count != 1:
        raise RuntimeError(
            "standalone workshop recipe anchors are not unique"
        )
    runtime_path.write_text(updated, encoding="utf-8", newline="\n")
    return target


def prepare_bundle(
    source: Path,
    work: Path,
    *,
    resource_mode: str = "auto",
    chapters: list[str] | tuple[str, ...] | None = None,
    include_workshop: bool = True,
    include_terminal_auth: bool | None = None,
    debug_logging: bool = False,
    game_dir: Path | None = None,
) -> dict[str, object]:
    """Prepare final objects and scripts for the one-pass map injector."""
    if include_terminal_auth is None:
        include_terminal_auth = include_workshop
    work.mkdir(parents=True, exist_ok=True)
    object_files: dict[str, list[Path]] = {}

    engineering_dir = work / "engineering"
    previous_game = os.environ.get("WC3_GAME")
    if game_dir is not None:
        os.environ["WC3_GAME"] = str(game_dir)
    try:
        engineering_objects, resolved_resource_mode = _engineering_objects(
            source,
            engineering_dir,
            resource_mode,
            chapters,
        )
    finally:
        if game_dir is not None:
            if previous_game is None:
                os.environ.pop("WC3_GAME", None)
            else:
                os.environ["WC3_GAME"] = previous_game
    for path in engineering_objects:
        extension = path.suffix.lstrip(".")
        object_files.setdefault(extension, []).append(path)

    scripts = [
        _engineering_script(
            work / "engineering-runtime",
            debug_logging=debug_logging,
            include_terminal_auth=include_terminal_auth,
        )
    ]
    if include_workshop:
        workshop_dir = work / "workshop"
        for path in _workshop_objects(workshop_dir):
            extension = path.suffix.lstrip(".")
            object_files.setdefault(extension, []).append(path)
        scripts.append(_workshop_script(work / "workshop-runtime"))

    return {
        "object_files": object_files,
        "script_dirs": scripts,
        "resource_mode": resolved_resource_mode,
    }


def combine_script_dirs(
    target: Path,
    script_dirs: list[Path] | tuple[Path, ...],
) -> Path:
    """Combine JASS script directories into one injectable directory."""
    target.mkdir(parents=True, exist_ok=True)
    globals_parts: list[str] = []
    function_parts: list[str] = []
    init_parts: list[str] = []
    for script_dir in script_dirs:
        directory = Path(script_dir)
        for required in ("g.j", "f.j"):
            if not (directory / required).is_file():
                raise RuntimeError(
                    "script directory is incomplete: " + str(directory)
                )
        globals_parts.append(
            (directory / "g.j").read_text(encoding="utf-8")
        )
        function_parts.append(
            (directory / "f.j").read_text(encoding="utf-8")
        )
        init_path = directory / "m.j"
        if init_path.is_file():
            init_parts.append(init_path.read_text(encoding="utf-8"))
    (target / "g.j").write_text(
        "\n\n".join(globals_parts),
        encoding="utf-8",
        newline="\n",
    )
    (target / "f.j").write_text(
        "\n\n".join(function_parts),
        encoding="utf-8",
        newline="\n",
    )
    (target / "m.j").write_text(
        "\n".join(part.rstrip() for part in init_parts) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target


def write_combined_script_manifest(
    target_dir: Path,
    common_script_dirs: list[Path] | tuple[Path, ...],
    *,
    base_manifest: Path | None = None,
    output_manifest: Path | None = None,
) -> Path:
    """Combine common scripts with optional chapter-specific script dirs."""
    target_dir.mkdir(parents=True, exist_ok=True)
    common = [Path(path) for path in common_script_dirs]
    mapping: dict[str, Path] = {}
    if base_manifest is not None:
        raw = json.loads(
            Path(base_manifest).read_text(encoding="utf-8")
        )
        if not isinstance(raw, dict):
            raise RuntimeError("base script manifest must be an object")
        for key, value in raw.items():
            safe = re.sub(r"[^0-9A-Za-z_.-]+", "_", str(key))
            mapping[str(key)] = combine_script_dirs(
                target_dir / safe,
                [*common, Path(str(value)).resolve()],
            )
    else:
        mapping["*"] = combine_script_dirs(
            target_dir / "all",
            common,
        )
    manifest = (
        Path(output_manifest)
        if output_manifest is not None
        else target_dir / "manifest.json"
    )
    manifest.write_text(
        json.dumps(
            {key: str(path.resolve()) for key, path in mapping.items()},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest
