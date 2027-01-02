from __future__ import annotations

import argparse
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import traceback
from dataclasses import asdict, dataclass, field
from pathlib import Path

from offline_core import (
    ARTIFACT_HOTKEY_DEFAULTS,
    EQUIPMENT_MODE_CHOICES,
    EQUIPMENT_MODE_DEFAULT,
    RESOURCE_MODE_CHOICES,
    RESOURCE_MODE_DEFAULT,
    TALENT_TREE_CHOICES,
    TALENT_TREE_DEFAULT,
    WARGLAIVE_PERF_MODE_CHOICES,
    WARGLAIVE_PERF_MODE_DEFAULT,
    OfflineBuilder,
    OfflineToolError,
    analyze_source,
    clear_tool_cache,
    default_cache_dir,
    default_output_dir,
    normalize_artifact_hotkeys,
    profile_cache_fallback,
    suggested_output_name,
)
from version import APP_VERSION, BUILD_TIME


EQUIPMENT_MODE_ITEM_LABEL = "item（装备栏技能，默认）"
EQUIPMENT_MODE_COMMAND_LABEL = "command（普通背包 + 英雄技能）"
EQUIPMENT_MODE_LABELS = {
    "item": EQUIPMENT_MODE_ITEM_LABEL,
    "command": "command（普通背包 + 英雄技能）",
}
TALENT_TREE_LABELS = {
    "classic": "经典天赋树",
    "sealed-artifact-contract": "神器契约树",
}
RESOURCE_MODE_LABELS = {
    "auto": "自动检测（推荐）",
    "gold_lumber": "金币 + 木材",
    "gold_only": "仅金币（木材 1:2 折算）",
}
RESOURCE_MODE_LABEL_TO_VALUE = {
    label: value for value, label in RESOURCE_MODE_LABELS.items()
}
WARGLAIVE_PERF_MODE_LABELS = {
    "auto": "自动",
    "low": "低",
    "default": "默认",
    "high": "高（默认）",
    "ultra": "极高",
}
WARGLAIVE_PERF_MODE_LABEL_TO_VALUE = {
    label: value for value, label in WARGLAIVE_PERF_MODE_LABELS.items()
}
TALENT_TREE_LABEL_TO_VALUE = {
    label: value for value, label in TALENT_TREE_LABELS.items()
}
SOURCE_SUFFIXES = frozenset({".w3x", ".w3m", ".w3n"})
BATCH_OUTPUT_FOLDER_NAME = "ALAS-output"
UI_SETTINGS_FILENAME = "settings.json"
ENCYCLOPEDIA_RELATIVE_PATH = Path("docs") / "百科" / "index.html"
SOURCE_ROOT = Path(__file__).resolve().parents[2]


def selected_artifact_hotkeys_from_gui(app: object) -> dict[str, str]:
    fields = (
        ("finger_hotkey_var", "A100"),
        ("frost_hotkey_var", "A105"),
        ("warglaive_hotkey_var", "A113"),
    )
    selected = {}
    for attribute, ident in fields:
        variable = getattr(app, attribute, None)
        selected[ident] = (
            variable.get()
            if variable is not None and hasattr(variable, "get")
            else ARTIFACT_HOTKEY_DEFAULTS[ident]
        )
    hotkeys = normalize_artifact_hotkeys(selected)
    for attribute, ident in fields:
        variable = getattr(app, attribute, None)
        if variable is not None and hasattr(variable, "set"):
            variable.set(hotkeys[ident])
    return hotkeys


def validated_artifact_hotkeys_from_gui(
    app: object,
) -> dict[str, str] | None:
    try:
        return selected_artifact_hotkeys_from_gui(app)
    except ValueError as exc:
        messagebox = getattr(app, "messagebox", None)
        if messagebox is not None:
            messagebox.showerror("神器快捷键", str(exc))
        return None


def expected_encyclopedia_index(
    *,
    executable_dir: Path | None = None,
    frozen: bool | None = None,
) -> Path:
    is_frozen = (
        bool(getattr(sys, "frozen", False))
        if frozen is None
        else frozen
    )
    if is_frozen:
        base = (
            Path(executable_dir).resolve()
            if executable_dir is not None
            else Path(sys.executable).resolve().parent
        )
        return base / ENCYCLOPEDIA_RELATIVE_PATH
    return SOURCE_ROOT / ENCYCLOPEDIA_RELATIVE_PATH


def encyclopedia_index_path(
    *,
    executable_dir: Path | None = None,
    frozen: bool | None = None,
) -> Path | None:
    is_frozen = (
        bool(getattr(sys, "frozen", False))
        if frozen is None
        else frozen
    )
    candidates: list[Path] = []
    if is_frozen:
        base = (
            Path(executable_dir).resolve()
            if executable_dir is not None
            else Path(sys.executable).resolve().parent
        )
        candidates.append(base / ENCYCLOPEDIA_RELATIVE_PATH)
        bundle_root = getattr(sys, "_MEIPASS", None)
        if bundle_root:
            candidates.append(
                Path(bundle_root) / ENCYCLOPEDIA_RELATIVE_PATH
            )
    else:
        candidates.append(SOURCE_ROOT / ENCYCLOPEDIA_RELATIVE_PATH)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def default_ui_settings_file() -> Path:
    local = Path(
        os.environ.get("LOCALAPPDATA", "").strip()
        or profile_cache_fallback()
    )
    return local / "ALASOffline" / UI_SETTINGS_FILENAME


def _existing_source_path(value: str | Path) -> Path | None:
    try:
        candidate = Path(value).expanduser().resolve()
    except (OSError, ValueError):
        return None
    try:
        if candidate.is_file():
            return (
                candidate
                if candidate.suffix.lower() in SOURCE_SUFFIXES
                else None
            )
        if candidate.is_dir():
            if discover_batch_sources(
                candidate,
                exclude_folder=default_batch_output_dir(candidate),
            ):
                return candidate
    except (OSError, OfflineToolError):
        return None
    return None


def load_last_source(settings_file: Path | None = None) -> Path | None:
    target = settings_file or default_ui_settings_file()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    stored = data.get("last_source")
    if not isinstance(stored, str) or not stored.strip():
        return None
    return _existing_source_path(stored)


def save_last_source(
    source: Path,
    settings_file: Path | None = None,
) -> bool:
    normalized = _existing_source_path(source)
    if normalized is None:
        return False
    target = settings_file or default_ui_settings_file()
    data: dict[str, object] = {}
    try:
        existing = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(existing, dict):
            data.update(existing)
    except (OSError, ValueError, TypeError):
        pass
    data["last_source"] = str(normalized)
    temp_name: str | None = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=target.parent,
            prefix=target.name + ".",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_name = handle.name
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_name, target)
        return True
    except OSError:
        if temp_name:
            try:
                Path(temp_name).unlink(missing_ok=True)
            except OSError:
                pass
        return False


def default_output_for_source(source: Path) -> Path:
    if source.is_dir():
        return default_batch_output_dir(source)
    try:
        name = suggested_output_name(source)
    except Exception:  # noqa: BLE001
        name = _batch_output_name(source)
    return default_output_dir(source) / name


@dataclass(frozen=True)
class BatchJob:
    source: Path
    output: Path
    relative_parent: Path


@dataclass(frozen=True)
class BatchFailure:
    source: Path
    message: str


@dataclass
class BatchBuildSummary:
    source_folder: Path
    output_folder: Path
    total: int
    results: list[object] = field(default_factory=list)
    failures: list[BatchFailure] = field(default_factory=list)
    cancelled: bool = False


@dataclass
class BatchPreflight:
    source: str
    title: str
    source_kind: str
    script_type: str
    chapters: list[str]
    source_bytes: int
    source_sha256: str
    source_backpack_switch_ids: list[str]
    reforged_migration_required: bool
    reforged_migration_supported: bool
    reforged_migration_reason: str
    new_backpack_supported: bool
    new_backpack_direct_supported: bool
    new_backpack_reason: str
    universal_talents_supported: bool
    universal_talents_reason: str
    items: list[object] = field(default_factory=list)
    failures: list[BatchFailure] = field(default_factory=list)


def default_batch_output_dir(source_folder: Path) -> Path:
    return Path(source_folder).expanduser().resolve() / BATCH_OUTPUT_FOLDER_NAME


def discover_batch_sources(
    source_folder: Path,
    *,
    recursive: bool = False,
    exclude_folder: Path | None = None,
) -> list[Path]:
    folder = Path(source_folder).expanduser().resolve()
    if not folder.is_dir():
        raise OfflineToolError("批量源文件夹不存在: " + str(folder))
    excluded = (
        Path(exclude_folder).expanduser().resolve()
        if exclude_folder is not None
        else None
    )
    candidates = folder.rglob("*") if recursive else folder.iterdir()
    sources: list[Path] = []
    for candidate in candidates:
        if (
            not candidate.is_file()
            or candidate.suffix.lower() not in SOURCE_SUFFIXES
        ):
            continue
        resolved = candidate.resolve()
        if excluded is not None and excluded != folder:
            try:
                resolved.relative_to(excluded)
            except ValueError:
                pass
            else:
                continue
        sources.append(resolved)
    return sorted(
        sources,
        key=lambda path: path.relative_to(folder).as_posix().casefold(),
    )


def _batch_output_name(source: Path) -> str:
    try:
        return suggested_output_name(source)
    except Exception:
        stem = source.stem
        if not stem.casefold().startswith("alas "):
            stem = "alas " + stem
        return stem + source.suffix.lower()


def plan_batch_jobs(
    source_folder: Path,
    output_folder: Path,
    *,
    recursive: bool = False,
) -> list[BatchJob]:
    folder = Path(source_folder).expanduser().resolve()
    output_root = Path(output_folder).expanduser().resolve()
    sources = discover_batch_sources(
        folder,
        recursive=recursive,
        exclude_folder=output_root,
    )
    source_set = set(sources)
    candidates: list[tuple[Path, Path, Path]] = []
    self_generated: set[Path] = set()
    for source in sources:
        relative_parent = source.relative_to(folder).parent
        target = output_root / relative_parent / _batch_output_name(source)
        if target.resolve() == source:
            self_generated.add(source)
            continue
        candidates.append((source, target, relative_parent))
    targets = {target.resolve() for _source, target, _parent in candidates}
    if len(targets) != len(candidates):
        raise OfflineToolError("批量成品中出现了重复输出路径。")
    jobs: list[BatchJob] = []
    for source, target, relative_parent in candidates:
        if target.resolve() in source_set - self_generated:
            raise OfflineToolError(
                "成品名称会覆盖另一个源文件，请更换成品目录: "
                + str(target)
            )
        jobs.append(
            BatchJob(
                source=source,
                output=target,
                relative_parent=relative_parent,
            )
        )
    return jobs


def aggregate_batch_preflight(
    source_folder: Path,
    infos: list[object],
    failures: list[BatchFailure],
) -> BatchPreflight:
    kinds = {str(getattr(info, "source_kind", "")) for info in infos}
    script_types = {str(getattr(info, "script_type", "")) for info in infos}
    source_kind = next(iter(kinds)) if len(kinds) == 1 else "folder"
    script_type = (
        next(iter(script_types)) if len(script_types) == 1 else "mixed"
    )
    migration_required = any(
        bool(getattr(info, "reforged_migration_required", False))
        for info in infos
    )
    complete_batch = bool(infos) and not failures
    migration_supported = complete_batch and all(
        not bool(getattr(info, "reforged_migration_required", False))
        or bool(getattr(info, "reforged_migration_supported", False))
        for info in infos
    )
    new_backpack_supported = complete_batch and all(
        bool(getattr(info, "new_backpack_supported", False))
        or (
            bool(getattr(info, "reforged_migration_required", False))
            and bool(getattr(info, "reforged_migration_supported", False))
        )
        for info in infos
    )
    new_backpack_direct_supported = complete_batch and all(
        bool(getattr(info, "new_backpack_supported", False))
        for info in infos
    )
    universal_talents_supported = complete_batch and all(
        bool(getattr(info, "universal_talents_supported", False))
        for info in infos
    )
    backpack_ids = sorted(
        {
            str(ability_id)
            for info in infos
            for ability_id in getattr(info, "source_backpack_switch_ids", ())
        }
    )
    total = len(infos) + len(failures)
    title = "%d 个源文件" % total if total else "空文件夹"
    failure_note = (
        "；%d 个文件预检查失败" % len(failures) if failures else ""
    )
    if new_backpack_direct_supported:
        new_backpack_reason = "全部可识别文件均支持新背包"
    elif new_backpack_supported:
        new_backpack_reason = "部分文件需先执行 Reforged 数据迁移"
    elif infos:
        new_backpack_reason = "部分文件不支持新背包"
    else:
        new_backpack_reason = "没有完成预检查的源文件"
    if universal_talents_supported:
        universal_talents_reason = "全部可识别文件均支持天赋系统"
    else:
        universal_talents_reason = "需要全部源文件都支持天赋系统"
    return BatchPreflight(
        source=str(Path(source_folder).expanduser().resolve()),
        title=title,
        source_kind=source_kind,
        script_type=script_type,
        chapters=[
            str(chapter)
            for info in infos
            for chapter in getattr(info, "chapters", ())
        ],
        source_bytes=sum(
            int(getattr(info, "source_bytes", 0)) for info in infos
        ),
        source_sha256="",
        source_backpack_switch_ids=backpack_ids,
        reforged_migration_required=migration_required,
        reforged_migration_supported=migration_supported,
        reforged_migration_reason=(
            "批量中有文件需要 Reforged 数据迁移"
            if migration_required
            else "批量源文件无需 Reforged 数据迁移"
        )
        + failure_note,
        new_backpack_supported=new_backpack_supported,
        new_backpack_direct_supported=new_backpack_direct_supported,
        new_backpack_reason=new_backpack_reason + failure_note,
        universal_talents_supported=universal_talents_supported,
        universal_talents_reason=universal_talents_reason + failure_note,
        items=list(infos),
        failures=list(failures),
    )


def safe_console_log(text: str) -> None:
    stream = sys.stdout
    if stream is None:
        return
    try:
        stream.write(text + "\n")
        stream.flush()
    except UnicodeEncodeError:
        buffer = getattr(stream, "buffer", None)
        if buffer is not None:
            buffer.write((text + "\n").encode("utf-8", "replace"))
            buffer.flush()


def save_repair_summary(repair) -> str:
    if not repair.enabled:
        return "自动修复存档：已关闭"
    lines = [
        "自动修复存档："
        + (
            "尝试处理 %d 个存档目录" % len(repair.directories)
            if repair.attempted
            else repair.message
        )
    ]
    if repair.attempted:
        lines.append(
            "修改 %d，已经是最新 %d，跳过 %d"
            % (repair.changed, repair.already_current, repair.skipped)
        )
        if repair.backups:
            lines.append("备份：" + "\n".join(repair.backups))
    if repair.errors:
        lines.append("错误：\n" + "\n".join(repair.errors))
    return "\n".join(lines)


def run_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=(
            f"ALAS 离线改图工具 {APP_VERSION}"
            f"（打包时间 {BUILD_TIME}）"
        )
    )
    parser.add_argument("--cli", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--version",
        action="version",
        version=(
            f"ALAS 离线改图工具 {APP_VERSION}"
            f"｜打包时间 {BUILD_TIME}"
        ),
    )
    parser.add_argument(
        "--target-client",
        choices=("reforged", "classic"),
        default="reforged",
        help="reforged: full Reforged 3.0 runtime; classic: 1.27 item browser only",
    )
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        default=True,
        help=argparse.SUPPRESS,
    )
    doctor_group = parser.add_mutually_exclusive_group()
    doctor_group.add_argument(
        "--doctor",
        dest="doctor",
        action="store_true",
        help="执行 Map Doctor 深度检查（默认关闭）",
    )
    doctor_group.add_argument(
        "--no-doctor",
        dest="doctor",
        action="store_false",
        help="跳过 Map Doctor 深度检查",
    )
    parser.set_defaults(doctor=False)
    parser.add_argument(
        "--no-repair-saves",
        action="store_true",
        help="关闭构建完成后的自动存档修复；默认开启。",
    )
    parser.add_argument(
        "--saves",
        type=Path,
        help="指定要自动修复的存档目录；默认按成品名称或战役标题自动查找。",
    )
    parser.add_argument(
        "--no-compact",
        action="store_true",
        help=(
            "同时关闭章节基础压缩和最终深度压缩；"
            "仅在需要最大化排查速度时使用"
        ),
    )
    parser.add_argument(
        "--deep-compact",
        action="store_true",
        help=(
            "enable slow final lossless compaction; disabled by default "
            "for fast iteration"
        ),
    )
    parser.add_argument(
        "--reforged-migrate",
        action="store_true",
        help="将旧版 map-info 迁移到 Reforged v31+/2/2（实验性）",
    )
    parser.add_argument(
        "--equipment-mode",
        choices=EQUIPMENT_MODE_CHOICES,
        default=EQUIPMENT_MODE_DEFAULT,
        help=(
            "equipment skill ownership: item (default, equipment-panel "
            "skill) or command (normal bag + hero skills)"
        ),
    )
    parser.add_argument(
        "--artifact-hotkey-finger",
        default=None,
        metavar="KEY",
        help=(
            "Death Finger command-card hotkey; use an empty string to "
            "disable the hotkey"
        ),
    )
    parser.add_argument(
        "--artifact-hotkey-frost",
        default=None,
        metavar="KEY",
        help=(
            "Frost Stomp command-card hotkey; use an empty string to "
            "disable the hotkey"
        ),
    )
    parser.add_argument(
        "--artifact-hotkey-warglaive",
        default=None,
        metavar="KEY",
        help=(
            "Thunder Charge command-card hotkey; use an empty string to "
            "disable the hotkey"
        ),
    )
    parser.add_argument(
        "--warglaive-perf-mode",
        choices=WARGLAIVE_PERF_MODE_CHOICES,
        default=WARGLAIVE_PERF_MODE_DEFAULT,
        help=(
            "蛋刀寻路默认性能档：auto、low、default、high 或 ultra；"
            "默认 high"
        ),
    )
    parser.add_argument(
        "--resource-mode",
        choices=RESOURCE_MODE_CHOICES,
        default=RESOURCE_MODE_DEFAULT,
        help=(
            "工程塔与科技资源模式：auto 自动检测，gold_lumber 金币+木材，"
            "gold_only 木材按 1:2 折算为金币"
        ),
    )
    parser.add_argument(
        "--game-dir",
        type=Path,
        help=(
            "显式指定 Warcraft III CASC 根目录（包含 .build.info "
            "和 Data\\data）；也可指定 _retail_ 或游戏 EXE"
        ),
    )
    parser.add_argument(
        "--remove-source-backpack-switch",
        action="store_true",
        help=(
            "remove the authored KK backpack-switch ability before "
            "applying Reforged data migration and the ALAS backpack"
        ),
    )
    parser.add_argument(
        "--new-backpack",
        action="store_true",
        help="启用 Reforged 新背包系统",
    )
    parser.add_argument(
        "--new-backpack-panels",
        default="inventory,stats",
        help=(
            "新背包页签，逗号分隔："
            "inventory,equipment,stats,talents"
        ),
    )
    parser.add_argument(
        "--universal-talents",
        action="store_true",
        help="启用六层通用天赋树（Reforged JASS/Lua 地图与战役）",
    )
    parser.add_argument(
        "--talent-tree",
        choices=TALENT_TREE_CHOICES,
        default=TALENT_TREE_DEFAULT,
        help=(
            "universal talent tree layout: classic or "
            "sealed-artifact-contract"
        ),
    )
    parser.add_argument(
        "--melee-hero-talents",
        action="store_true",
        help="为对战英雄启用专属天赋树（当前支持恶魔猎手前四层）",
    )
    parser.add_argument(
        "--agility-talents",
        action="store_true",
        help="启用通用敏捷天赋树，并通过 talent config 动态切换",
    )
    parser.add_argument(
        "--wild-equipment-drops",
        action="store_true",
        help=(
            "enable level-scaled white/green/blue/purple equipment "
            "drops from neutral-hostile creeps; bosses also roll orange"
        ),
    )
    parser.add_argument(
        "--campaign-equipment-drops",
        action="store_true",
        help=(
            "enable per-chapter campaign drops from neutral-hostile "
            "creeps and enemy heroes"
        ),
    )
    parser.add_argument(
        "--runtime-debug-logs",
        action="store_true",
        help=(
            "enable file logging for campaign equipment drops and the "
            "engineering terminal; disabled by default"
        ),
    )
    parser.add_argument(
        "--no-drop-art",
        dest="import_drop_art",
        action="store_false",
        default=True,
        help=(
            "skip Definitive Edition drop models and textures when "
            "equipment drops are enabled"
        ),
    )
    parser.add_argument(
        "--follow-graphics",
        action="store_true",
        help="让地图同时允许 SD/HD，画面跟随游戏设置",
    )
    parser.add_argument(
        "--include-alas-guide",
        action="store_true",
        help=(
            "add the optional ALAS guide quest; disabled by default "
            "to preserve the source map's quest log"
        ),
    )
    parser.add_argument(
        "--include-cinematic-chapters",
        action="store_true",
        help=(
            "include chapters explicitly marked as interludes/cinematics; "
            "they are skipped by default"
        ),
    )
    parser.add_argument(
        "--clear-cache",
        action="store_true",
        help="清除构建缓存、旧成品归档、临时配置和地图备份",
    )
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args(argv)
    if args.clear_cache:
        result = clear_tool_cache()
        print(result.message)
        for error in result.errors:
            print("错误: " + error)
        return 1 if result.errors else 0
    if not args.source:
        parser.error("--source is required in CLI mode")
    if args.preflight:
        print(json.dumps(
            asdict(analyze_source(args.source)),
            ensure_ascii=False,
            indent=2,
        ))
        return 0
    if not args.output:
        args.output = (
            default_output_dir(args.source)
            / suggested_output_name(args.source)
        )
    try:
        OfflineBuilder(
            safe_console_log,
            target_client=args.target_client,
            compact_archive=not args.no_compact,
            deep_compact=(
                args.deep_compact and not args.no_compact
            ),
            reforged_migrate=args.reforged_migrate,
            equipment_mode=args.equipment_mode,
            artifact_hotkeys={
                "A100": (
                    ARTIFACT_HOTKEY_DEFAULTS["A100"]
                    if args.artifact_hotkey_finger is None
                    else args.artifact_hotkey_finger
                ),
                "A105": (
                    ARTIFACT_HOTKEY_DEFAULTS["A105"]
                    if args.artifact_hotkey_frost is None
                    else args.artifact_hotkey_frost
                ),
                "A113": (
                    ARTIFACT_HOTKEY_DEFAULTS["A113"]
                    if args.artifact_hotkey_warglaive is None
                    else args.artifact_hotkey_warglaive
                ),
            },
            warglaive_perf_mode=args.warglaive_perf_mode,
            resource_mode=args.resource_mode,
            game_dir=args.game_dir,
            remove_source_backpack_switch=(
                args.remove_source_backpack_switch
            ),
            new_backpack=args.new_backpack,
            new_backpack_panels=tuple(
                item.strip().lower()
                for item in args.new_backpack_panels.split(",")
                if item.strip()
            ),
            universal_talents=args.universal_talents,
            melee_hero_talents=args.melee_hero_talents,
            talent_tree=args.talent_tree,
            agility_talent_tree=args.agility_talents,
            wild_equipment_drops=args.wild_equipment_drops,
            campaign_equipment_drops=args.campaign_equipment_drops,
            runtime_debug_logs=args.runtime_debug_logs,
            import_drop_art=args.import_drop_art,
            follow_game_graphics=args.follow_graphics,
            include_alas_guide=args.include_alas_guide,
            include_cinematic_chapters=(
                args.include_cinematic_chapters
            ),
            repair_saves=not args.no_repair_saves,
            repair_save_dir=args.saves,
        ).build(
            args.source,
            args.output,
            overwrite=args.overwrite,
            doctor=args.doctor,
        )
    except Exception as exc:  # noqa: BLE001
        message = "错误: " + str(exc) + "\n\n" + traceback.format_exc()
        log = default_cache_dir() / "cli-error.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(message, encoding="utf-8")
        if sys.stderr:
            print(message, file=sys.stderr)
        return 1
    return 0


class OfflineApp:
    def __init__(self, root) -> None:
        import tkinter as tk
        from tkinter import filedialog, messagebox, scrolledtext, ttk

        self.tk = tk
        self.filedialog = filedialog
        self.messagebox = messagebox
        self.root = root
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.builder: OfflineBuilder | None = None
        self.worker: threading.Thread | None = None
        self.last_output: Path | None = None
        self.last_output_dir: Path | None = None
        self.cancel_event = threading.Event()
        self.preflight_info = None

        root.title(
            f"ALAS 离线改图工具 {APP_VERSION}"
            f"｜打包时间 {BUILD_TIME}"
        )
        root.geometry("980x820")
        root.minsize(820, 680)
        root.protocol("WM_DELETE_WINDOW", self.close)

        style = ttk.Style(root)
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass

        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(8, weight=1)

        ttk.Label(
            frame,
            text="ALAS 离线改图工具",
            font=("Microsoft YaHei UI", 18, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w")
        self.encyclopedia_button = ttk.Button(
            frame,
            text="百科",
            command=self.open_encyclopedia,
        )
        self.encyclopedia_button.grid(
            row=0,
            column=2,
            sticky="e",
            padx=(8, 12),
        )
        ttk.Label(
            frame,
            text=(
                f"版本 {APP_VERSION}"
                f"｜打包时间 {BUILD_TIME}"
            ),
            font=("Microsoft YaHei UI", 10, "bold"),
            foreground="#666666",
        ).grid(row=0, column=3, sticky="e")
        ttk.Label(
            frame,
            text="重制版完整功能 / 经典版物品浏览器 · 全本地资源 · 不联网",
            foreground="#355b32",
        ).grid(row=1, column=0, columnspan=4, sticky="w", pady=(4, 16))

        ttk.Label(frame, text="源战役、地图或文件夹").grid(
            row=2, column=0, sticky="w", pady=4
        )
        self.source_var = tk.StringVar()
        self.source_entry = ttk.Entry(frame, textvariable=self.source_var)
        self.source_entry.grid(row=2, column=1, sticky="ew", padx=8)
        self.source_folder_button = ttk.Button(
            frame, text="选择文件夹…", command=self.choose_source_folder
        )
        self.source_folder_button.grid(row=2, column=2, sticky="ew", padx=(0, 4))
        self.source_button = ttk.Button(
            frame, text="选择文件…", command=self.choose_source
        )
        self.source_button.grid(row=2, column=3, sticky="ew")

        ttk.Label(frame, text="成品路径或目录").grid(
            row=3, column=0, sticky="w", pady=4
        )
        self.output_var = tk.StringVar()
        self.output_entry = ttk.Entry(frame, textvariable=self.output_var)
        self.output_entry.grid(
            row=3, column=1, columnspan=2, sticky="ew", padx=8
        )
        self.output_button = ttk.Button(
            frame, text="另存为…", command=self.choose_output
        )
        self.output_button.grid(row=3, column=3, sticky="ew")

        self.info_var = tk.StringVar(
            value="选择 .w3n 战役或 .w3x/.w3m 单图后，将自动识别脚本类型。"
        )
        ttk.Label(
            frame,
            textvariable=self.info_var,
            foreground="#555555",
        ).grid(row=4, column=0, columnspan=3, sticky="w", pady=(8, 8))
        self.recursive_var = tk.BooleanVar(value=False)
        self.recursive_check = ttk.Checkbutton(
            frame,
            text="包含子文件夹",
            variable=self.recursive_var,
            state="disabled",
        )
        self.recursive_check.grid(row=4, column=3, sticky="e", pady=(8, 8))

        options = ttk.Frame(frame)
        options.grid(row=5, column=0, columnspan=4, sticky="ew", pady=(0, 10))
        self.target_client_var = tk.StringVar(
            value="reforged（重制版 3.0：完整功能）"
        )
        self.target_hint_var = tk.StringVar(
            value="重制版模式：注入完整 ALAS 装备系统，并使用 3.0 物品目录。"
        )
        self.overwrite_var = tk.BooleanVar(value=True)
        self.doctor_var = tk.BooleanVar(value=False)
        self.compact_var = tk.BooleanVar(value=True)
        self.deep_compact_var = tk.BooleanVar(value=False)
        self.repair_saves_var = tk.BooleanVar(value=True)
        self.reforged_migrate_var = tk.BooleanVar(value=False)
        self.reforged_migrate_hint_var = tk.StringVar(
            value="Reforged 数据迁移：请先预检查源文件。"
        )
        self.equipment_mode_var = tk.StringVar(
            value=EQUIPMENT_MODE_LABELS[EQUIPMENT_MODE_DEFAULT]
        )
        self.finger_hotkey_var = tk.StringVar(
            value=ARTIFACT_HOTKEY_DEFAULTS["A100"]
        )
        self.frost_hotkey_var = tk.StringVar(
            value=ARTIFACT_HOTKEY_DEFAULTS["A105"]
        )
        self.warglaive_hotkey_var = tk.StringVar(
            value=ARTIFACT_HOTKEY_DEFAULTS["A113"]
        )
        self.warglaive_perf_mode_var = tk.StringVar(
            value=WARGLAIVE_PERF_MODE_LABELS[
                WARGLAIVE_PERF_MODE_DEFAULT
            ]
        )
        self.resource_mode_var = tk.StringVar(
            value=RESOURCE_MODE_LABELS[RESOURCE_MODE_DEFAULT]
        )
        self.game_dir_var = tk.StringVar(
            value=os.environ.get("WC3_GAME", "")
        )
        self.new_backpack_var = tk.BooleanVar(value=False)
        self.remove_source_backpack_switch_var = tk.BooleanVar(
            value=False
        )
        self.new_backpack_inventory_var = tk.BooleanVar(value=True)
        self.new_backpack_stats_var = tk.BooleanVar(value=True)
        self.new_backpack_equipment_var = tk.BooleanVar(value=False)
        self.new_backpack_talents_var = tk.BooleanVar(value=False)
        self.new_backpack_hint_var = tk.StringVar(
            value="新背包系统：请先预检查源文件。"
        )
        self.universal_talents_var = tk.BooleanVar(value=False)
        self.talent_tree_var = tk.StringVar(
            value=TALENT_TREE_LABELS[TALENT_TREE_DEFAULT]
        )
        self.melee_hero_talents_var = tk.BooleanVar(value=False)
        self.agility_talent_tree_var = tk.BooleanVar(value=True)
        self.universal_talents_hint_var = tk.StringVar(
            value="通用天赋树：请先预检 JASS/Lua 地图或战役。"
        )
        self.wild_equipment_drops_var = tk.BooleanVar(value=False)
        self.wild_equipment_drops_hint_var = tk.StringVar(
            value="野怪装备掉落：请先预检 JASS/Lua 单图。"
        )
        self.campaign_equipment_drops_var = tk.BooleanVar(value=False)
        self.campaign_equipment_drops_hint_var = tk.StringVar(
            value="战役掉落：请先预检战役。"
        )
        self.runtime_debug_logs_var = tk.BooleanVar(value=False)
        self.import_drop_art_var = tk.BooleanVar(value=True)
        self.follow_graphics_var = tk.BooleanVar(value=False)
        self.include_alas_guide_var = tk.BooleanVar(value=False)
        self.include_cinematic_chapters_var = tk.BooleanVar(
            value=False
        )
        target_row = ttk.Frame(options)
        target_row.pack(fill="x")
        game_row = ttk.Frame(options)
        game_row.pack(fill="x", pady=(4, 0))
        row1 = ttk.Frame(options)
        row1.pack(fill="x")
        row2 = ttk.Frame(options)
        row2.pack(fill="x", pady=(6, 0))
        hotkey_row = ttk.Frame(options)
        hotkey_row.pack(fill="x", pady=(6, 0))
        warglaive_perf_row = ttk.Frame(options)
        warglaive_perf_row.pack(fill="x", pady=(4, 0))
        migration_row = ttk.Frame(options)
        migration_row.pack(fill="x", pady=(4, 0))
        row3 = ttk.Frame(options)
        row3.pack(fill="x", pady=(6, 0))
        row4 = ttk.Frame(options)
        row4.pack(fill="x", pady=(4, 0))
        talent_row = ttk.Frame(options)
        talent_row.pack(fill="x", pady=(4, 0))
        loot_row = ttk.Frame(options)
        loot_row.pack(fill="x", pady=(4, 0))
        campaign_loot_row = ttk.Frame(options)
        campaign_loot_row.pack(fill="x", pady=(4, 0))
        drop_art_row = ttk.Frame(options)
        drop_art_row.pack(fill="x", pady=(4, 0))
        logging_row = ttk.Frame(options)
        logging_row.pack(fill="x", pady=(4, 0))
        guide_row = ttk.Frame(options)
        guide_row.pack(fill="x", pady=(4, 0))
        ttk.Label(target_row, text="目标客户端：").pack(side="left")
        self.target_client_combo = ttk.Combobox(
            target_row,
            textvariable=self.target_client_var,
            values=(
                "reforged（重制版 3.0：完整功能）",
                "classic（经典版 1.27：物品浏览器）",
            ),
            state="readonly",
            width=34,
        )
        self.target_client_combo.pack(side="left")
        self.target_client_combo.bind(
            "<<ComboboxSelected>>",
            self.on_target_client_change,
        )
        ttk.Label(
            target_row,
            textvariable=self.target_hint_var,
            foreground="#666666",
        ).pack(side="left", padx=(14, 0))
        ttk.Label(game_row, text="魔兽 CASC 目录：").pack(side="left")
        self.game_dir_entry = ttk.Entry(
            game_row,
            textvariable=self.game_dir_var,
            width=58,
        )
        self.game_dir_entry.pack(side="left", padx=(4, 0))
        self.game_dir_button = ttk.Button(
            game_row,
            text="选择…",
            command=self.choose_game_dir,
        )
        self.game_dir_button.pack(side="left", padx=(6, 0))
        ttk.Label(
            game_row,
            text="可选；留空自动查找。也可选择 _retail_ 或游戏 EXE。",
            foreground="#666666",
        ).pack(side="left", padx=(10, 0))
        ttk.Checkbutton(
            row1,
            text="执行 Map Doctor 深度检查（可选）",
            variable=self.doctor_var,
        ).pack(side="left", padx=20)
        ttk.Checkbutton(
            row1,
            text="基础压缩（推荐）",
            variable=self.compact_var,
        ).pack(side="left")
        self.deep_compact_check = ttk.Checkbutton(
            row1,
            text="\u6df1\u5ea6\u538b\u7f29\uff08\u53d1\u5e03\u7248\uff0c\u8f83\u6162\uff09",
            variable=self.deep_compact_var,
        )
        self.deep_compact_check.pack(side="left", padx=(12, 0))
        ttk.Checkbutton(
            row1,
            text=(
                "\u5305\u542b\u7eaf\u8fc7\u573a\u7ae0\u8282"
                "\uff08\u9ed8\u8ba4\u8df3\u8fc7\uff09"
            ),
            variable=self.include_cinematic_chapters_var,
        ).pack(side="left", padx=(20, 0))
        ttk.Checkbutton(
            row1,
            text="自动修复存档（默认）",
            variable=self.repair_saves_var,
        ).pack(side="left", padx=(20, 0))
        ttk.Label(row2, text="装备技能归属：").pack(side="left")
        ttk.Combobox(
            row2,
            textvariable=self.equipment_mode_var,
            values=tuple(
                EQUIPMENT_MODE_LABELS[mode]
                for mode in EQUIPMENT_MODE_CHOICES
            ),
            state="readonly",
            width=30,
        ).pack(side="left")
        ttk.Label(row2, text="工程资源：").pack(
            side="left", padx=(18, 0)
        )
        ttk.Combobox(
            row2,
            textvariable=self.resource_mode_var,
            values=tuple(RESOURCE_MODE_LABELS.values()),
            state="readonly",
            width=24,
        ).pack(side="left", padx=(4, 0))
        ttk.Checkbutton(
            row2,
            text="画面模式跟随游戏设置",
            variable=self.follow_graphics_var,
        ).pack(side="left")
        ttk.Label(hotkey_row, text="神器快捷键：").pack(side="left")
        self.artifact_hotkey_entries = []
        for text, variable in (
            ("死亡之指", self.finger_hotkey_var),
            ("冰封践踏", self.frost_hotkey_var),
            ("冲锋", self.warglaive_hotkey_var),
        ):
            ttk.Label(hotkey_row, text=text).pack(
                side="left", padx=(12, 3)
            )
            entry = ttk.Entry(
                hotkey_row,
                textvariable=variable,
                width=3,
                justify="center",
            )
            entry.pack(side="left")
            self.artifact_hotkey_entries.append(entry)
        ttk.Label(
            hotkey_row,
            text="每个框填写一个英文字母或数字；留空表示仅点击释放。",
            foreground="#666666",
        ).pack(side="left", padx=(12, 0))
        ttk.Label(
            warglaive_perf_row,
            text="蛋刀寻路默认性能档：",
        ).pack(side="left")
        self.warglaive_perf_mode_combo = ttk.Combobox(
            warglaive_perf_row,
            textvariable=self.warglaive_perf_mode_var,
            values=tuple(
                WARGLAIVE_PERF_MODE_LABELS[mode]
                for mode in WARGLAIVE_PERF_MODE_CHOICES
            ),
            state="readonly",
            width=16,
        )
        self.warglaive_perf_mode_combo.pack(side="left", padx=(4, 0))
        ttk.Label(
            warglaive_perf_row,
            text=(
                "高为推荐默认档；极高每批处理更多寻路节点，"
                "响应更快但 CPU 占用更高。"
            ),
            foreground="#666666",
        ).pack(side="left", padx=(12, 0))
        self.reforged_migrate_check = ttk.Checkbutton(
            migration_row,
            text="Reforged 数据迁移（实验性）",
            variable=self.reforged_migrate_var,
            command=self.on_reforged_migration_toggle,
            state="disabled",
        )
        self.reforged_migrate_check.pack(side="left")
        self.reforged_migrate_hint_label = ttk.Label(
            migration_row,
            textvariable=self.reforged_migrate_hint_var,
            foreground="#666666",
        )
        self.reforged_migrate_hint_label.pack(
            side="left", padx=(14, 0)
        )
        self.new_backpack_check = ttk.Checkbutton(
            row3,
            text="新背包系统",
            variable=self.new_backpack_var,
            command=self.on_new_backpack_toggle,
            state="disabled",
        )
        self.new_backpack_check.pack(side="left")
        self.remove_source_backpack_check = ttk.Checkbutton(
            row3,
            text="移除原作者切换背包（由 ALAS 接管）",
            variable=self.remove_source_backpack_switch_var,
            state="disabled",
        )
        self.remove_source_backpack_check.pack(
            side="left", padx=(14, 0)
        )
        self.new_backpack_panel_checks = []
        for text, variable in (
            ("30 格背包", self.new_backpack_inventory_var),
            ("属性面板", self.new_backpack_stats_var),
            ("装备栏", self.new_backpack_equipment_var),
            ("天赋栏", self.new_backpack_talents_var),
        ):
            check = ttk.Checkbutton(
                row3,
                text=text,
                variable=variable,
                command=(
                    self.on_talent_panel_toggle
                    if variable is self.new_backpack_talents_var
                    else None
                ),
                state="disabled",
            )
            check.pack(side="left", padx=(14, 0))
            self.new_backpack_panel_checks.append(check)
        self.new_backpack_hint_label = ttk.Label(
            row4,
            textvariable=self.new_backpack_hint_var,
            foreground="#666666",
        )
        self.new_backpack_hint_label.pack(side="left")
        self.universal_talents_check = ttk.Checkbutton(
            talent_row,
            text="通用天赋树（六层，每英雄独立）",
            variable=self.universal_talents_var,
            command=self.on_talent_toggle,
            state="disabled",
        )
        self.universal_talents_check.pack(side="left")
        ttk.Label(talent_row, text="方案：").pack(
            side="left", padx=(10, 0)
        )
        self.talent_tree_combo = ttk.Combobox(
            talent_row,
            textvariable=self.talent_tree_var,
            values=tuple(TALENT_TREE_LABELS.values()),
            state="disabled",
            width=20,
        )
        self.talent_tree_combo.pack(side="left", padx=(10, 0))
        self.agility_talent_tree_check = ttk.Checkbutton(
            talent_row,
            text="敏捷天赋树（talent config 可切换）",
            variable=self.agility_talent_tree_var,
            state="disabled",
        )
        self.agility_talent_tree_check.pack(
            side="left", padx=(10, 0)
        )
        self.universal_talents_hint_label = ttk.Label(
            talent_row,
            textvariable=self.universal_talents_hint_var,
            foreground="#666666",
        )
        self.universal_talents_hint_label.pack(
            side="left", padx=(14, 0)
        )
        self.melee_hero_talents_check = ttk.Checkbutton(
            talent_row,
            text="英雄独立天赋（对战图）",
            variable=self.melee_hero_talents_var,
            state="disabled",
        )
        self.melee_hero_talents_check.pack(
            side="left", padx=(14, 0)
        )
        self.wild_equipment_drops_check = ttk.Checkbutton(
            loot_row,
            text="野怪装备掉落（仅中立敌对）",
            variable=self.wild_equipment_drops_var,
            command=self.on_wild_equipment_drops_toggle,
            state="disabled",
        )
        self.wild_equipment_drops_check.pack(side="left")
        self.wild_equipment_drops_hint_label = ttk.Label(
            loot_row,
            textvariable=self.wild_equipment_drops_hint_var,
            foreground="#666666",
        )
        self.wild_equipment_drops_hint_label.pack(
            side="left", padx=(14, 0)
        )
        self.campaign_equipment_drops_check = ttk.Checkbutton(
            campaign_loot_row,
            text="战役装备掉落（野怪 + 敌方英雄）",
            variable=self.campaign_equipment_drops_var,
            command=self.on_campaign_equipment_drops_toggle,
            state="disabled",
        )
        self.campaign_equipment_drops_check.pack(side="left")
        self.campaign_equipment_drops_hint_label = ttk.Label(
            campaign_loot_row,
            textvariable=self.campaign_equipment_drops_hint_var,
            foreground="#666666",
        )
        self.campaign_equipment_drops_hint_label.pack(
            side="left", padx=(14, 0)
        )
        self.runtime_debug_logs_check = ttk.Checkbutton(
            logging_row,
            text="启用运行期排障日志（战役掉落与工程终端，默认关闭）",
            variable=self.runtime_debug_logs_var,
        )
        self.runtime_debug_logs_check.pack(side="left")
        ttk.Label(
            logging_row,
            text="仅在排查问题时开启；会明显增加运行期磁盘写入。",
            foreground="#666666",
        ).pack(side="left", padx=(14, 0))
        self.include_alas_guide_check = ttk.Checkbutton(
            guide_row,
            text="添加 ALAS 修改指南任务",
            variable=self.include_alas_guide_var,
        )
        self.include_alas_guide_check.pack(side="left")
        ttk.Label(
            guide_row,
            text="默认关闭，以保留源地图原有任务日志。",
            foreground="#666666",
        ).pack(side="left", padx=(14, 0))
        self.import_drop_art_check = ttk.Checkbutton(
            drop_art_row,
            text="导入决定版掉落模型（默认，增大体积）",
            variable=self.import_drop_art_var,
        )
        self.import_drop_art_check.pack(side="left")
        ttk.Label(
            drop_art_row,
            text=(
                "关闭后仍启用装备掉落，但不写入 DE 独占地面模型和贴图；"
                "缺少 HD 对应资源的物品可能没有可见地面模型。"
            ),
            foreground="#666666",
        ).pack(side="left", padx=(14, 0))
        self.source_var.trace_add("write", self.on_source_path_changed)
        self.update_new_backpack_capability(None)

        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=4, sticky="ew", pady=(0, 10))
        self.preflight_button = ttk.Button(
            buttons, text="预检查", command=self.start_preflight
        )
        self.preflight_button.pack(side="left")
        self.build_button = ttk.Button(
            buttons, text="开始构建", command=self.start_build
        )
        self.build_button.pack(side="left", padx=8)
        self.cancel_button = ttk.Button(
            buttons, text="停止", command=self.cancel, state="disabled"
        )
        self.cancel_button.pack(side="left")
        self.open_button = ttk.Button(
            buttons, text="打开成品目录", command=self.open_output
        )
        self.open_button.pack(side="right")
        self.clear_cache_button = ttk.Button(
            buttons, text="清除全部缓存", command=self.clear_cache
        )
        self.clear_cache_button.pack(side="right", padx=(0, 8))

        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(
            frame,
            textvariable=self.status_var,
            font=("Microsoft YaHei UI", 10, "bold"),
        ).grid(row=7, column=0, columnspan=4, sticky="w", pady=(0, 5))

        self.log_widget = scrolledtext.ScrolledText(
            frame,
            wrap="word",
            font=("Consolas", 9),
            background="#101418",
            foreground="#d9e6d0",
            insertbackground="white",
        )
        self.log_widget.grid(row=8, column=0, columnspan=4, sticky="nsew")
        self.log_widget.configure(state="disabled")
        self.root.after(100, self.poll_events)
        self.restore_last_source()

    def put_log(self, text: str) -> None:
        self.events.put(("log", text))

    def append_log(self, text: str) -> None:
        self.log_widget.configure(state="normal")
        self.log_widget.insert("end", text + "\n")
        self.log_widget.see("end")
        self.log_widget.configure(state="disabled")

    def choose_source(self) -> None:
        initial = default_output_dir(Path("campaign.w3n"))
        path = self.filedialog.askopenfilename(
            title="选择未修改的战役或地图",
            initialdir=str(initial if initial.is_dir() else Path.home()),
            filetypes=[
                ("War3 战役或地图", "*.w3n *.w3x *.w3m"),
                ("战役", "*.w3n"),
                ("单张地图", "*.w3x *.w3m"),
                ("所有文件", "*.*"),
            ],
        )
        if not path:
            return
        source = Path(path)
        save_last_source(source)
        self.recursive_var.set(False)
        self.source_var.set(str(source))
        self.output_var.set(str(default_output_for_source(source)))
        self.start_preflight()

    def choose_game_dir(self) -> None:
        current_text = self.game_dir_var.get().strip()
        current = Path(current_text) if current_text else None
        initial = (
            current
            if current is not None and current.is_dir()
            else Path.home()
        )
        path = self.filedialog.askdirectory(
            title="选择 Warcraft III 安装目录",
            initialdir=str(initial),
            mustexist=True,
        )
        if path:
            self.game_dir_var.set(str(Path(path)))

    def choose_source_folder(self) -> None:
        current = Path(self.source_var.get().strip())
        if current.is_dir():
            initial = current
        elif current.parent.is_dir():
            initial = current.parent
        else:
            initial = Path.home()
        path = self.filedialog.askdirectory(
            title="选择包含 War3 地图或战役的文件夹",
            initialdir=str(initial),
            mustexist=True,
        )
        if not path:
            return
        source = Path(path)
        save_last_source(source)
        self.recursive_var.set(False)
        self.source_var.set(str(source))
        self.output_var.set(str(default_batch_output_dir(source)))
        self.start_preflight()

    def restore_last_source(self) -> bool:
        source = load_last_source()
        if source is None:
            return False
        self.recursive_var.set(False)
        self.source_var.set(str(source))
        self.output_var.set(str(default_output_for_source(source)))
        self.info_var.set(
            "已恢复上次使用的源文件：%s，正在准备预检…" % source.name
        )
        self.append_log("已恢复上次使用的源文件: " + str(source))
        self.root.after(100, self.start_preflight)
        return True

    def choose_output(self) -> None:
        current = Path(self.output_var.get()) if self.output_var.get() else None
        source = Path(self.source_var.get().strip())
        if source.is_dir():
            folder = (
                current
                if current is not None and current.is_dir()
                else (
                    current.parent
                    if current is not None and current.parent.is_dir()
                    else default_batch_output_dir(source)
                )
            )
            path = self.filedialog.askdirectory(
                title="选择批量成品文件夹",
                initialdir=str(folder if folder.is_dir() else source),
                mustexist=False,
            )
            if path:
                self.output_var.set(path)
            return
        suffix = (
            source.suffix.lower()
            if source.suffix.lower() in (".w3x", ".w3m")
            else ".w3n"
        )
        folder = current.parent if current else default_output_dir(source)
        path = self.filedialog.asksaveasfilename(
            title="保存 ALAS 成品",
            initialdir=str(folder),
            initialfile=(
                current.name
                if current
                else "alas地图" + suffix
            ),
            defaultextension=suffix,
            filetypes=[
                ("War3 文件", "*" + suffix),
            ],
        )
        if path:
            self.output_var.set(path)

    def on_target_client_change(self, *_args: object) -> None:
        classic = self.target_client_var.get().startswith("classic")
        if classic:
            self.reforged_migrate_var.set(False)
            self.new_backpack_var.set(False)
            self.universal_talents_var.set(False)
            self.melee_hero_talents_var.set(False)
            agility_var = getattr(
                self, "agility_talent_tree_var", None
            )
            if agility_var is not None:
                agility_var.set(False)
            self.wild_equipment_drops_var.set(False)
            self.campaign_equipment_drops_var.set(False)
            self.import_drop_art_var.set(False)
            self.wild_equipment_drops_check.configure(state="disabled")
            self.campaign_equipment_drops_check.configure(state="disabled")
            self.import_drop_art_check.configure(state="disabled")
            self.follow_graphics_var.set(False)
            self.include_alas_guide_var.set(False)
            self.compact_var.set(False)
            self.deep_compact_var.set(False)
            self.include_cinematic_chapters_var.set(False)
            self.target_hint_var.set(
                "经典版模式：仅支持单张 JASS 地图，注入 1.27 物品/技能浏览器。"
            )
            for widget in (
                self.deep_compact_check,
                self.reforged_migrate_check,
                self.new_backpack_check,
                self.remove_source_backpack_check,
                self.universal_talents_check,
                self.talent_tree_combo,
                self.melee_hero_talents_check,
                self.agility_talent_tree_check,
                self.wild_equipment_drops_check,
                self.campaign_equipment_drops_check,
                self.include_alas_guide_check,
            ):
                widget.configure(state="disabled")
            for widget in self.new_backpack_panel_checks:
                widget.configure(state="disabled")
            for widget in getattr(
                self, "artifact_hotkey_entries", ()
            ):
                widget.configure(state="disabled")
            self.new_backpack_hint_var.set(
                "经典版不启用新背包、装备栏、四翼或神器运行时。"
            )
            self.universal_talents_hint_var.set(
                "经典版不启用通用天赋树。"
            )
            self.wild_equipment_drops_hint_var.set(
                "经典版不启用野怪装备掉落。"
            )
            self.campaign_equipment_drops_hint_var.set(
                "经典版不支持战役装备掉落。"
            )
            return
        self.deep_compact_check.configure(state="normal")
        self.include_alas_guide_check.configure(state="normal")
        self.import_drop_art_var.set(True)
        self.import_drop_art_check.configure(state="normal")
        for widget in getattr(self, "artifact_hotkey_entries", ()):
            widget.configure(state="normal")
        self.compact_var.set(True)
        self.target_hint_var.set(
            "重制版模式：注入完整 ALAS 装备系统，并使用 3.0 物品目录。"
        )
        self.update_new_backpack_capability(self.preflight_info)

    def on_new_backpack_toggle(self) -> None:
        info = self.preflight_info
        drops_pending = bool(
            info is None
            and (
                self.wild_equipment_drops_var.get()
                or self.campaign_equipment_drops_var.get()
            )
        )
        direct = bool(
            info is not None
            and getattr(info, "new_backpack_supported", False)
        )
        migrated = bool(
            info is not None
            and getattr(info, "reforged_migration_supported", False)
            and self.reforged_migrate_var.get()
        )
        available = direct or migrated or drops_pending
        enabled = self.new_backpack_var.get() and available
        if self.new_backpack_var.get() and not available:
            self.new_backpack_var.set(False)
        if not self.new_backpack_var.get():
            self.wild_equipment_drops_var.set(False)
            self.campaign_equipment_drops_var.set(False)
        source_switch = bool(
            info is not None
            and getattr(info, "source_backpack_switch_ids", ())
        )
        if self.new_backpack_var.get() and source_switch:
            self.remove_source_backpack_switch_var.set(True)
        fixed_panels = (
            self.new_backpack_inventory_var,
            self.new_backpack_stats_var,
        )
        panel_variables = (
            self.new_backpack_inventory_var,
            self.new_backpack_stats_var,
            self.new_backpack_equipment_var,
            self.new_backpack_talents_var,
        )
        if enabled:
            self.new_backpack_equipment_var.set(True)
            self.new_backpack_talents_var.set(True)
        for variable, check in zip(
            panel_variables,
            self.new_backpack_panel_checks,
        ):
            fixed = variable in fixed_panels
            if enabled and fixed:
                variable.set(True)
            check.configure(
                state=(
                    "disabled"
                    if not enabled or fixed
                    else "normal"
                )
            )
        self.update_universal_talents_capability(info)

    def on_reforged_migration_toggle(self) -> None:
        self.update_new_backpack_capability(self.preflight_info)

    def on_talent_toggle(self) -> None:
        info = self.preflight_info
        if self.universal_talents_var.get():
            self.new_backpack_inventory_var.set(True)
            self.new_backpack_stats_var.set(True)
            self.new_backpack_equipment_var.set(True)
            self.new_backpack_talents_var.set(True)
            agility_var = getattr(
                self, "agility_talent_tree_var", None
            )
            if agility_var is not None:
                agility_var.set(True)
        else:
            self.melee_hero_talents_var.set(False)
            agility_var = getattr(
                self, "agility_talent_tree_var", None
            )
            if agility_var is not None:
                agility_var.set(False)
            self.talent_tree_var.set(
                TALENT_TREE_LABELS[TALENT_TREE_DEFAULT]
            )
        if (
            self.universal_talents_var.get()
            and info is not None
            and getattr(
                info, "reforged_migration_required", False
            )
            and getattr(
                info, "reforged_migration_supported", False
            )
        ):
            self.reforged_migrate_var.set(True)
        self.update_universal_talents_capability(info)

    def on_talent_panel_toggle(self) -> None:
        if not self.new_backpack_talents_var.get():
            self.universal_talents_var.set(False)
            self.melee_hero_talents_var.set(False)
            agility_var = getattr(
                self, "agility_talent_tree_var", None
            )
            if agility_var is not None:
                agility_var.set(False)
        self.update_universal_talents_capability(self.preflight_info)

    def on_wild_equipment_drops_toggle(self) -> None:
        if self.wild_equipment_drops_var.get():
            self.campaign_equipment_drops_var.set(False)
            info = self.preflight_info
            if (
                info is not None
                and getattr(info, "reforged_migration_required", False)
                and getattr(info, "reforged_migration_supported", False)
            ):
                self.reforged_migrate_var.set(True)
            if (
                info is None
                or self.new_backpack_option_available(info)
            ):
                self.new_backpack_var.set(True)
            self.new_backpack_inventory_var.set(True)
            self.new_backpack_stats_var.set(True)
            self.new_backpack_equipment_var.set(True)
            self.update_new_backpack_capability(info)
        else:
            self.update_wild_equipment_drops_capability(
                self.preflight_info
            )

    def on_campaign_equipment_drops_toggle(self) -> None:
        if self.campaign_equipment_drops_var.get():
            self.wild_equipment_drops_var.set(False)
            info = self.preflight_info
            if (
                info is not None
                and getattr(info, "reforged_migration_required", False)
                and getattr(info, "reforged_migration_supported", False)
            ):
                self.reforged_migrate_var.set(True)
            if (
                info is None
                or self.new_backpack_option_available(info)
            ):
                self.new_backpack_var.set(True)
            self.new_backpack_inventory_var.set(True)
            self.new_backpack_stats_var.set(True)
            self.new_backpack_equipment_var.set(True)
            self.update_new_backpack_capability(info)
        else:
            self.update_campaign_equipment_drops_capability(
                self.preflight_info
            )

    @staticmethod
    def new_backpack_option_available(info: object | None) -> bool:
        if info is None:
            return False
        direct = bool(
            getattr(info, "new_backpack_supported", False)
            and getattr(info, "new_backpack_direct_supported", True)
        )
        migrated = bool(
            getattr(info, "reforged_migration_required", False)
            and getattr(info, "reforged_migration_supported", False)
        )
        return direct or migrated

    @staticmethod
    def option_choice_value(label: str) -> str:
        value = str(label).strip()
        for separator in ("\uff08", "("):
            value = value.split(separator, 1)[0]
        return value.strip().lower()

    @staticmethod
    def source_group_supports(
        info: object | None,
        expected_kind: str,
    ) -> bool:
        if (
            info is None
            or getattr(info, "source_kind", "") != expected_kind
        ):
            return False
        items = getattr(info, "items", None)
        candidates = (
            list(items)
            if isinstance(items, (list, tuple)) and items
            else [info]
        )
        return all(
            getattr(item, "source_kind", "") == expected_kind
            and getattr(item, "script_type", "") in ("jass", "lua")
            for item in candidates
        )

    def on_source_path_changed(self, *_args: object) -> None:
        self.preflight_info = None
        value = self.source_var.get().strip()
        folder_mode = bool(value) and Path(value).is_dir()
        self.recursive_check.configure(
            state="normal" if folder_mode else "disabled"
        )
        if not folder_mode:
            self.recursive_var.set(False)
        self.output_button.configure(
            text="选择目录…" if folder_mode else "另存为…"
        )
        self.update_new_backpack_capability(None)

    def update_new_backpack_capability(self, info: object | None) -> None:
        self.preflight_info = info
        if self.target_client_var.get().startswith("classic"):
            self.on_target_client_change()
            return
        drops_selected = bool(
            self.wild_equipment_drops_var.get()
            or self.campaign_equipment_drops_var.get()
        )
        migration_required = bool(
            info is not None
            and getattr(info, "reforged_migration_required", False)
        )
        migration_supported = bool(
            info is not None
            and getattr(info, "reforged_migration_supported", False)
        )
        migration_available = migration_required and migration_supported
        if migration_available and drops_selected:
            self.reforged_migrate_var.set(True)
        if not migration_available:
            self.reforged_migrate_var.set(False)
        self.reforged_migrate_check.configure(
            state="normal" if migration_available else "disabled"
        )
        source_switch = bool(
            info is not None
            and getattr(info, "source_backpack_switch_ids", ())
        )
        if not source_switch:
            self.remove_source_backpack_switch_var.set(False)
        self.remove_source_backpack_check.configure(
            state="normal" if source_switch else "disabled"
        )
        if info is None:
            self.reforged_migrate_hint_var.set(
                "Reforged 数据迁移：请先预检查源文件。"
            )
            self.reforged_migrate_hint_label.configure(
                foreground="#666666"
            )
        elif migration_available:
            self.reforged_migrate_hint_var.set(
                str(info.reforged_migration_reason)
                + "。不会修改源文件。"
            )
            self.reforged_migrate_hint_label.configure(
                foreground="#8a5a00"
            )
        elif not migration_required:
            self.reforged_migrate_hint_var.set(
                "Reforged 数据迁移："
                + str(info.reforged_migration_reason)
                + "。"
            )
            self.reforged_migrate_hint_label.configure(
                foreground="#666666"
            )
        else:
            self.reforged_migrate_hint_var.set(
                "无法自动迁移：" + str(info.reforged_migration_reason)
            )
            self.reforged_migrate_hint_label.configure(
                foreground="#a33a32"
            )
        direct = bool(
            info is not None
            and getattr(info, "new_backpack_supported", False)
            and getattr(info, "new_backpack_direct_supported", True)
        )
        migrated = (
            migration_available and self.reforged_migrate_var.get()
        )
        pending = info is None and drops_selected
        available = direct or migrated or pending
        if not available:
            self.new_backpack_var.set(False)
        self.new_backpack_check.configure(
            state="normal" if available else "disabled"
        )
        if info is None:
            self.new_backpack_hint_var.set(
                "新背包系统：请先预检查源文件。"
            )
            self.new_backpack_hint_label.configure(foreground="#666666")
        elif direct:
            self.new_backpack_hint_var.set(
                "新背包可用："
                + str(info.new_backpack_reason)
                + "。默认组合：30 格背包 + 属性面板 + 装备栏 + 天赋栏。"
            )
            self.new_backpack_hint_label.configure(foreground="#355b32")
        elif migrated:
            self.new_backpack_hint_var.set(
                "新背包可用：构建时先执行 Reforged 数据迁移。"
                "默认组合：30 格背包 + 属性面板 + 装备栏 + 天赋栏。"
            )
            self.new_backpack_hint_label.configure(foreground="#355b32")
        else:
            self.new_backpack_hint_var.set(
                "新背包不可用："
                + str(info.new_backpack_reason)
                + (
                    "；可启用 Reforged 数据迁移。"
                    if migration_available
                    else "。"
                )
            )
            self.new_backpack_hint_label.configure(foreground="#a33a32")
        self.update_universal_talents_capability(info)
        self.on_new_backpack_toggle()

    def update_universal_talents_capability(
        self, info: object | None
    ) -> None:
        source_supported = bool(
            info is not None
            and getattr(
                info, "universal_talents_supported", False
            )
        )
        supported = (
            source_supported
            and self.new_backpack_var.get()
            and self.new_backpack_talents_var.get()
        )
        if not supported:
            self.universal_talents_var.set(False)
        self.universal_talents_check.configure(
            state="normal" if supported else "disabled"
        )
        melee_supported = supported and self.universal_talents_var.get()
        talent_tree_combo = getattr(
            self, "talent_tree_combo", None
        )
        if talent_tree_combo is not None:
            talent_tree_combo.configure(
                state="readonly" if melee_supported else "disabled"
            )
        if not melee_supported:
            talent_tree_var = getattr(
                self, "talent_tree_var", None
            )
            if talent_tree_var is not None:
                talent_tree_var.set(
                    TALENT_TREE_LABELS[TALENT_TREE_DEFAULT]
                )
        if not melee_supported:
            self.melee_hero_talents_var.set(False)
        self.melee_hero_talents_check.configure(
            state="normal" if melee_supported else "disabled"
        )
        agility_check = getattr(
            self, "agility_talent_tree_check", None
        )
        if agility_check is not None:
            agility_check.configure(
                state="normal" if melee_supported else "disabled"
            )
        if info is None:
            self.universal_talents_hint_var.set(
                "通用天赋树：请先预检 JASS/Lua 地图或战役。"
            )
            self.universal_talents_hint_label.configure(
                foreground="#666666"
            )
        elif source_supported and not self.new_backpack_var.get():
            self.universal_talents_hint_var.set(
                "需先勾选“新背包系统”。"
            )
            self.universal_talents_hint_label.configure(
                foreground="#8a5a00"
            )
        elif source_supported and not self.new_backpack_talents_var.get():
            self.universal_talents_hint_var.set(
                "\u9700\u5148\u52fe\u9009\u201c\u5929\u8d4b\u680f\u201d"
                "\u9875\u7b7e\u3002"
            )
            self.universal_talents_hint_label.configure(
                foreground="#8a5a00"
            )
        elif supported:
            self.universal_talents_hint_var.set(
                "可用："
                + str(info.universal_talents_reason)
                + "；包含独立背包、天赋点与 talentreset。"
            )
            self.universal_talents_hint_label.configure(
                foreground="#355b32"
            )
        else:
            self.universal_talents_hint_var.set(
                "不可用："
                + str(info.universal_talents_reason)
            )
            self.universal_talents_hint_label.configure(
                foreground="#a33a32"
            )

        if supported:
            self.universal_talents_hint_var.set(
                "可用：" + str(info.universal_talents_reason)
                + "；等级节点按地图最高等级平滑分配。"
            )
            self.universal_talents_hint_label.configure(
                foreground="#355b32"
            )
        elif source_supported and not self.new_backpack_var.get():
            self.universal_talents_hint_var.set(
                "请先勾选“新背包系统”。"
            )
            self.universal_talents_hint_label.configure(
                foreground="#8a5a00"
            )
        elif source_supported and not self.new_backpack_talents_var.get():
            self.universal_talents_hint_var.set(
                "\u8bf7\u5148\u52fe\u9009\u201c\u5929\u8d4b\u680f\u201d"
                "\u9875\u7b7e\u3002"
            )
            self.universal_talents_hint_label.configure(
                foreground="#8a5a00"
            )
        elif info is not None:
            self.universal_talents_hint_var.set(
                "不可用：" + str(info.universal_talents_reason)
            )
            self.universal_talents_hint_label.configure(
                foreground="#a33a32"
            )
        self.update_wild_equipment_drops_capability(info)

    def update_wild_equipment_drops_capability(
        self, info: object | None
    ) -> None:
        source_supported = OfflineApp.source_group_supports(
            info,
            "map",
        )
        available = bool(
            info is None
            or (
                source_supported
                and self.new_backpack_option_available(info)
            )
        )
        if not available:
            if info is not None:
                self.wild_equipment_drops_var.set(False)
        self.wild_equipment_drops_check.configure(
            state="normal" if available else "disabled"
        )
        if info is None:
            self.wild_equipment_drops_hint_var.set(
                "野怪装备掉落：可以直接勾选；预检后会检查地图是否支持。"
            )
            self.wild_equipment_drops_hint_label.configure(
                foreground="#8a5a00"
            )
        elif not source_supported:
            self.wild_equipment_drops_hint_var.set(
                "仅支持 JASS/Lua 单图；战役请使用下一项“战役装备掉落”。"
            )
            self.wild_equipment_drops_hint_label.configure(
                foreground="#8a5a00"
            )
        elif available and not self.new_backpack_var.get():
            self.wild_equipment_drops_hint_var.set(
                "可以直接勾选；会自动启用 Reforged 迁移、"
                "新背包和装备栏。"
            )
            self.wild_equipment_drops_hint_label.configure(
                foreground="#8a5a00"
            )
        elif not self.new_backpack_var.get():
            self.wild_equipment_drops_hint_var.set(
                "需先勾选“新背包系统”。"
            )
            self.wild_equipment_drops_hint_label.configure(
                foreground="#8a5a00"
            )
        else:
            self.wild_equipment_drops_hint_var.set(
                "仅中立敌对野怪：按地图等级上限平滑分五档，首领可追加橙装；会自动启用装备栏。"
            )
            self.wild_equipment_drops_hint_label.configure(
                foreground="#355b32"
            )
        self.update_campaign_equipment_drops_capability(info)

    def update_campaign_equipment_drops_capability(
        self, info: object | None
    ) -> None:
        source_supported = OfflineApp.source_group_supports(
            info,
            "campaign",
        )
        available = bool(
            info is None
            or (
                source_supported
                and self.new_backpack_option_available(info)
            )
        )
        if not available:
            if info is not None:
                self.campaign_equipment_drops_var.set(False)
        self.campaign_equipment_drops_check.configure(
            state="normal" if available else "disabled"
        )
        if info is None:
            self.campaign_equipment_drops_hint_var.set(
                "战役装备掉落：可以直接勾选；预检后会检查战役是否支持。"
            )
            self.campaign_equipment_drops_hint_label.configure(
                foreground="#8a5a00"
            )
        elif not source_supported:
            self.campaign_equipment_drops_hint_var.set(
                "仅战役可用；对战图请使用上一项野怪掉落。"
            )
            self.campaign_equipment_drops_hint_label.configure(
                foreground="#8a5a00"
            )
        elif available and not self.new_backpack_var.get():
            self.campaign_equipment_drops_hint_var.set(
                "可以直接勾选；会自动启用必要的新背包功能。"
            )
            self.campaign_equipment_drops_hint_label.configure(
                foreground="#8a5a00"
            )
        elif not self.new_backpack_var.get():
            self.campaign_equipment_drops_hint_var.set(
                "需先勾选“新背包系统”。"
            )
            self.campaign_equipment_drops_hint_label.configure(
                foreground="#8a5a00"
            )
        else:
            self.campaign_equipment_drops_hint_var.set(
                "逐章等级上限；野怪随机掉落，敌方英雄必掉且每章限一次。"
            )
            self.campaign_equipment_drops_hint_label.configure(
                foreground="#355b32"
            )

    def set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.preflight_button.configure(state=state)
        self.build_button.configure(state=state)
        self.clear_cache_button.configure(state=state)
        self.source_button.configure(state=state)
        self.source_folder_button.configure(state=state)
        self.output_button.configure(state=state)
        self.source_entry.configure(state=state)
        self.output_entry.configure(state=state)
        self.game_dir_entry.configure(state=state)
        self.game_dir_button.configure(state=state)
        source_is_folder = Path(self.source_var.get().strip()).is_dir()
        self.recursive_check.configure(
            state=(
                "normal"
                if not busy and source_is_folder
                else "disabled"
            )
        )
        self.cancel_button.configure(state="normal" if busy else "disabled")

    def start_preflight(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        source_text = self.source_var.get().strip()
        if source_text:
            save_last_source(Path(source_text))
        source = Path(source_text)
        self.cancel_event.clear()
        self.preflight_info = None
        self.update_new_backpack_capability(None)
        self.set_busy(True)
        if source.is_dir():
            output_text = self.output_var.get().strip()
            output_folder = (
                Path(output_text)
                if output_text
                else default_batch_output_dir(source)
            )
            recursive = self.recursive_var.get()
            try:
                sources = discover_batch_sources(
                    source,
                    recursive=recursive,
                    exclude_folder=output_folder,
                )
                if not sources:
                    raise OfflineToolError(
                        "所选文件夹中没有 .w3x/.w3m/.w3n 文件。"
                    )
            except Exception as exc:  # noqa: BLE001
                self.status_var.set("预检查失败")
                self.set_busy(False)
                self.messagebox.showerror("预检查失败", str(exc))
                return
            self.status_var.set("正在批量预检查 %d 个文件…" % len(sources))

            def work_batch() -> None:
                infos = []
                failures: list[BatchFailure] = []
                for item in sources:
                    if self.cancel_event.is_set():
                        break
                    try:
                        infos.append(analyze_source(item))
                    except Exception as exc:  # noqa: BLE001
                        failures.append(BatchFailure(item, str(exc)))
                payload = aggregate_batch_preflight(
                    source,
                    infos,
                    failures,
                )
                self.events.put(("batch-preflight", payload))

            self.worker = threading.Thread(target=work_batch, daemon=True)
            self.worker.start()
            return
        self.status_var.set("正在识别源文件…")

        def work() -> None:
            try:
                info = analyze_source(source)
                self.events.put(("preflight", info))
            except Exception as exc:  # noqa: BLE001
                self.events.put(("error", str(exc)))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def preflight_source_is_current(self, source: str) -> bool:
        try:
            current = Path(self.source_var.get().strip()).resolve()
            expected = Path(source).resolve()
        except (OSError, ValueError):
            return False
        return os.path.normcase(str(current)) == os.path.normcase(str(expected))

    def start_batch_build(self, source: Path) -> None:
        artifact_hotkeys = validated_artifact_hotkeys_from_gui(self)
        if artifact_hotkeys is None:
            return
        output = Path(self.output_var.get().strip())
        if not output.name:
            self.messagebox.showerror("路径错误", "请选择批量成品目录。")
            return
        if (
            output.suffix.lower() in SOURCE_SUFFIXES
            or (output.exists() and not output.is_dir())
        ):
            self.messagebox.showerror(
                "路径错误",
                "批量模式的成品路径必须是文件夹。",
            )
            return
        try:
            jobs = plan_batch_jobs(
                source,
                output,
                recursive=self.recursive_var.get(),
            )
        except Exception as exc:  # noqa: BLE001
            self.messagebox.showerror("批量源错误", str(exc))
            return
        if not jobs:
            self.messagebox.showerror(
                "没有可处理文件",
                "所选文件夹中没有 .w3x/.w3m/.w3n 文件。",
            )
            return
        collisions = [job.output for job in jobs if job.output.exists()]
        if collisions and not self.overwrite_var.get():
            answer = self.messagebox.askyesno(
                "批量成品已存在",
                "有 %d 个目标文件已存在。是否将旧成品移入"
                "可恢复目录后继续生成？" % len(collisions),
            )
            if not answer:
                return
            self.overwrite_var.set(True)
        new_backpack = self.new_backpack_var.get()
        new_backpack_panels = []
        if new_backpack:
            if (
                self.wild_equipment_drops_var.get()
                or self.campaign_equipment_drops_var.get()
            ):
                self.new_backpack_equipment_var.set(True)
            for key, variable in (
                ("inventory", self.new_backpack_inventory_var),
                ("equipment", self.new_backpack_equipment_var),
                ("stats", self.new_backpack_stats_var),
                ("talents", self.new_backpack_talents_var),
            ):
                if variable.get():
                    new_backpack_panels.append(key)
            if not new_backpack_panels:
                self.messagebox.showerror(
                    "新背包设置",
                    "新背包系统至少需要选择一个页签。",
                )
                return
        target_client = OfflineApp.option_choice_value(
            self.target_client_var.get()
        )
        builder_options = dict(
            target_client=target_client,
            compact_archive=self.compact_var.get(),
            deep_compact=self.deep_compact_var.get(),
            reforged_migrate=self.reforged_migrate_var.get(),
            equipment_mode=OfflineApp.option_choice_value(
                self.equipment_mode_var.get()
            ),
            artifact_hotkeys=artifact_hotkeys,
            warglaive_perf_mode=(
                WARGLAIVE_PERF_MODE_LABEL_TO_VALUE.get(
                    (
                        self.warglaive_perf_mode_var.get()
                        if hasattr(self, "warglaive_perf_mode_var")
                        else WARGLAIVE_PERF_MODE_LABELS[
                            WARGLAIVE_PERF_MODE_DEFAULT
                        ]
                    ),
                    WARGLAIVE_PERF_MODE_DEFAULT,
                )
            ),
            resource_mode=RESOURCE_MODE_LABEL_TO_VALUE.get(
                (
                    self.resource_mode_var.get()
                    if hasattr(self, "resource_mode_var")
                    else RESOURCE_MODE_LABELS[RESOURCE_MODE_DEFAULT]
                ),
                RESOURCE_MODE_DEFAULT,
            ),
            game_dir=(
                Path(self.game_dir_var.get().strip())
                if self.game_dir_var.get().strip()
                else None
            ),
            remove_source_backpack_switch=(
                self.remove_source_backpack_switch_var.get()
            ),
            new_backpack=new_backpack,
            new_backpack_panels=tuple(new_backpack_panels),
            universal_talents=self.universal_talents_var.get(),
            talent_tree=TALENT_TREE_LABEL_TO_VALUE.get(
                self.talent_tree_var.get(),
                TALENT_TREE_DEFAULT,
            ),
            melee_hero_talents=self.melee_hero_talents_var.get(),
            agility_talent_tree=(
                self.agility_talent_tree_var.get()
                if hasattr(self, "agility_talent_tree_var")
                else False
            ),
            wild_equipment_drops=self.wild_equipment_drops_var.get(),
            campaign_equipment_drops=(
                self.campaign_equipment_drops_var.get()
            ),
            runtime_debug_logs=(
                self.runtime_debug_logs_var.get()
                if hasattr(self, "runtime_debug_logs_var")
                else False
            ),
            import_drop_art=self.import_drop_art_var.get(),
            follow_game_graphics=self.follow_graphics_var.get(),
            include_alas_guide=(
                self.include_alas_guide_var.get()
                if hasattr(self, "include_alas_guide_var")
                else False
            ),
            include_cinematic_chapters=(
                self.include_cinematic_chapters_var.get()
            ),
            repair_saves=self.repair_saves_var.get(),
        )
        overwrite = self.overwrite_var.get()
        doctor = self.doctor_var.get()
        self.cancel_event.clear()
        self.last_output = None
        self.last_output_dir = output.resolve()
        self.set_busy(True)
        self.status_var.set("正在批量构建 0/%d…" % len(jobs))
        self.append_log("=" * 72)
        self.append_log(
            "开始批量构建: %s（%d 个文件）" % (source, len(jobs))
        )

        def work() -> None:
            summary = BatchBuildSummary(
                source_folder=source.resolve(),
                output_folder=output.resolve(),
                total=len(jobs),
            )
            for index, job in enumerate(jobs, start=1):
                if self.cancel_event.is_set():
                    summary.cancelled = True
                    break
                self.events.put(
                    ("batch-progress", (index, len(jobs), job.source))
                )
                self.put_log(
                    "[%d/%d] %s"
                    % (index, len(jobs), job.source.name)
                )
                try:
                    builder = OfflineBuilder(
                        self.put_log,
                        **builder_options,
                    )
                    self.builder = builder
                    result = builder.build(
                        job.source,
                        job.output,
                        overwrite=overwrite,
                        doctor=doctor,
                    )
                    summary.results.append(result)
                    self.put_log(
                        "[%d/%d] 成功: %s"
                        % (index, len(jobs), job.output)
                    )
                except Exception as exc:  # noqa: BLE001
                    if self.cancel_event.is_set():
                        summary.cancelled = True
                    else:
                        summary.failures.append(
                            BatchFailure(job.source, str(exc))
                        )
                        self.put_log(
                            "[%d/%d] 失败: %s"
                            % (index, len(jobs), exc)
                        )
                finally:
                    self.builder = None
                if summary.cancelled:
                    break
            self.events.put(("batch-done", summary))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def start_build(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        source_text = self.source_var.get().strip()
        if source_text:
            save_last_source(Path(source_text))
        source = Path(source_text)
        if source.is_dir():
            self.start_batch_build(source)
            return
        artifact_hotkeys = validated_artifact_hotkeys_from_gui(self)
        if artifact_hotkeys is None:
            return
        self.cancel_event.clear()
        self.last_output_dir = None
        output = Path(self.output_var.get().strip())
        if not output.name:
            self.messagebox.showerror("路径错误", "请选择成品路径。")
            return
        if output.exists() and not self.overwrite_var.get():
            answer = self.messagebox.askyesno(
                "同名成品已存在",
                "是否将旧成品移入可恢复目录后生成新版本？",
            )
            if not answer:
                return
            self.overwrite_var.set(True)
        new_backpack = self.new_backpack_var.get()
        target_client = OfflineApp.option_choice_value(
            self.target_client_var.get()
        )
        new_backpack_panels = []
        if new_backpack:
            if (
                self.wild_equipment_drops_var.get()
                or self.campaign_equipment_drops_var.get()
            ):
                self.new_backpack_equipment_var.set(True)
            for key, variable in (
                ("inventory", self.new_backpack_inventory_var),
                ("equipment", self.new_backpack_equipment_var),
                ("stats", self.new_backpack_stats_var),
                ("talents", self.new_backpack_talents_var),
            ):
                if variable.get():
                    new_backpack_panels.append(key)
            if not new_backpack_panels:
                self.messagebox.showerror(
                    "新背包设置",
                    "新背包系统至少需要选择一个页签。",
                )
                return
        self.last_output = output
        self.set_busy(True)
        self.status_var.set("正在构建…")
        self.append_log("=" * 72)
        self.append_log("开始构建: " + str(source))

        def work() -> None:
            builder = OfflineBuilder(
                self.put_log,
                target_client=target_client,
                compact_archive=self.compact_var.get(),
                deep_compact=self.deep_compact_var.get(),
                reforged_migrate=self.reforged_migrate_var.get(),
                equipment_mode=OfflineApp.option_choice_value(
                    self.equipment_mode_var.get()
                ),
                artifact_hotkeys=artifact_hotkeys,
                warglaive_perf_mode=(
                    WARGLAIVE_PERF_MODE_LABEL_TO_VALUE.get(
                        (
                            self.warglaive_perf_mode_var.get()
                            if hasattr(self, "warglaive_perf_mode_var")
                            else WARGLAIVE_PERF_MODE_LABELS[
                                WARGLAIVE_PERF_MODE_DEFAULT
                            ]
                        ),
                        WARGLAIVE_PERF_MODE_DEFAULT,
                    )
                ),
                resource_mode=RESOURCE_MODE_LABEL_TO_VALUE.get(
                    (
                        self.resource_mode_var.get()
                        if hasattr(self, "resource_mode_var")
                        else RESOURCE_MODE_LABELS[RESOURCE_MODE_DEFAULT]
                    ),
                    RESOURCE_MODE_DEFAULT,
                ),
                game_dir=(
                    Path(self.game_dir_var.get().strip())
                    if self.game_dir_var.get().strip()
                    else None
                ),
                remove_source_backpack_switch=(
                    self.remove_source_backpack_switch_var.get()
                ),
                new_backpack=new_backpack,
                new_backpack_panels=tuple(new_backpack_panels),
                universal_talents=self.universal_talents_var.get(),
                talent_tree=TALENT_TREE_LABEL_TO_VALUE.get(
                    self.talent_tree_var.get(),
                    TALENT_TREE_DEFAULT,
                ),
                melee_hero_talents=(
                    self.melee_hero_talents_var.get()
                ),
                agility_talent_tree=(
                    self.agility_talent_tree_var.get()
                    if hasattr(self, "agility_talent_tree_var")
                    else False
                ),
                wild_equipment_drops=self.wild_equipment_drops_var.get(),
                campaign_equipment_drops=(
                    self.campaign_equipment_drops_var.get()
                ),
                runtime_debug_logs=(
                    self.runtime_debug_logs_var.get()
                    if hasattr(self, "runtime_debug_logs_var")
                    else False
                ),
                import_drop_art=self.import_drop_art_var.get(),
                follow_game_graphics=self.follow_graphics_var.get(),
                include_alas_guide=(
                    self.include_alas_guide_var.get()
                    if hasattr(self, "include_alas_guide_var")
                    else False
                ),
                include_cinematic_chapters=(
                    self.include_cinematic_chapters_var.get()
                ),
                repair_saves=self.repair_saves_var.get(),
            )
            self.builder = builder
            try:
                result = builder.build(
                    source,
                    output,
                    overwrite=self.overwrite_var.get(),
                    doctor=self.doctor_var.get(),
                )
                self.events.put(("done", result))
            except Exception as exc:  # noqa: BLE001
                self.events.put(("error", str(exc)))
            finally:
                self.builder = None

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def cancel(self) -> None:
        self.cancel_event.set()
        if self.builder:
            self.status_var.set("正在停止…")
            self.builder.cancel()

    def poll_events(self) -> None:
        while True:
            try:
                kind, payload = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                self.append_log(str(payload))
            elif kind == "preflight":
                if not self.preflight_source_is_current(payload.source):
                    self.preflight_info = None
                    self.update_new_backpack_capability(None)
                    self.status_var.set("源文件已变化，请重新预检查")
                    self.set_busy(False)
                    continue
                self.preflight_info = payload
                self.update_new_backpack_capability(payload)
                if payload.source_kind == "map":
                    detail = "单张地图"
                else:
                    detail = "%d 章" % len(payload.chapters)
                self.info_var.set(
                    "%s · %s · %s · %.1f MB"
                    % (
                        payload.title,
                        detail,
                        payload.script_type.upper(),
                        payload.source_bytes / 1048576,
                    )
                )
                if payload.new_backpack_supported:
                    status = "预检查通过（新背包可用）"
                elif (
                    payload.reforged_migration_required
                    and payload.reforged_migration_supported
                ):
                    status = "预检查通过（新背包需要 Reforged 迁移）"
                else:
                    status = "预检查通过（新背包不可用）"
                self.status_var.set(status)
                self.set_busy(False)
            elif kind == "batch-preflight":
                if not self.preflight_source_is_current(payload.source):
                    self.preflight_info = None
                    self.update_new_backpack_capability(None)
                    self.status_var.set("源文件夹已变化，请重新预检查")
                    self.set_busy(False)
                    continue
                self.preflight_info = payload
                self.update_new_backpack_capability(payload)
                failed = len(payload.failures)
                self.info_var.set(
                    "%d 个可识别文件 路 %.1f MB 路 %s"
                    % (
                        len(payload.items),
                        payload.source_bytes / 1048576,
                        (
                            "有 %d 个文件预检查失败" % failed
                            if failed
                            else "全部预检查通过"
                        ),
                    )
                )
                if failed:
                    self.status_var.set(
                        "批量预检查完成，%d 个成功，%d 个失败"
                        % (len(payload.items), failed)
                    )
                elif payload.new_backpack_supported:
                    self.status_var.set(
                        "批量预检查通过（新背包可用于全部文件）"
                    )
                else:
                    self.status_var.set("批量预检查通过")
                self.set_busy(False)
            elif kind == "batch-progress":
                index, total, source = payload
                self.status_var.set(
                    "正在批量构建 %d/%d：%s"
                    % (index, total, Path(source).name)
                )
                self.info_var.set(
                    "当前文件 %d/%d：%s" % (index, total, source)
                )
            elif kind == "batch-done":
                self.set_busy(False)
                self.last_output = None
                self.last_output_dir = payload.output_folder
                success_count = len(payload.results)
                failure_count = len(payload.failures)
                if payload.cancelled:
                    self.status_var.set(
                        "批量已停止：%d 成功，%d 失败"
                        % (success_count, failure_count)
                    )
                else:
                    self.status_var.set(
                        "批量完成：%d 成功，%d 失败"
                        % (success_count, failure_count)
                    )
                self.info_var.set(
                    "批量结果：%d 成功，%d 失败"
                    % (success_count, failure_count)
                )
                self.append_log("=" * 72)
                self.append_log(
                    "批量结束：成功 %d，失败 %d，来源 %d"
                    % (success_count, failure_count, payload.total)
                )
                for failure in payload.failures:
                    self.append_log(
                        "失败文件: %s\n原因: %s"
                        % (failure.source, failure.message)
                    )
                failure_lines = [
                    "%s\n  %s" % (failure.source.name, failure.message)
                    for failure in payload.failures[:8]
                ]
                if failure_count > 8:
                    failure_lines.append(
                        "……另有 %d 个失败，请查看日志。"
                        % (failure_count - 8)
                    )
                detail = (
                    "输出目录：\n%s\n\n成功：%d\n失败：%d"
                    % (
                        payload.output_folder,
                        success_count,
                        failure_count,
                    )
                )
                if failure_lines:
                    detail += "\n\n失败文件：\n" + "\n".join(failure_lines)
                if payload.cancelled:
                    detail += "\n\n批次已停止，尚未处理的文件没有构建。"
                    self.messagebox.showinfo("批量构建已停止", detail)
                elif failure_count:
                    self.messagebox.showerror(
                        "批量构建完成，部分失败",
                        detail,
                    )
                else:
                    self.messagebox.showinfo("批量构建完成", detail)
            elif kind == "done":
                self.status_var.set(
                    "构建及审计完成（%.1f 秒）"
                    % float(getattr(payload, "elapsed_seconds", 0.0))
                )
                self.set_busy(False)
                self.last_output = Path(payload.output)
                warning = ""
                if payload.doctor_blockers:
                    warning = (
                        "\n\n注意：Map Doctor 仍有 %d 个阻断项，请查看日志。"
                        % payload.doctor_blockers
                    )
                self.messagebox.showinfo(
                    "完成",
                    "成品已生成并通过离线审计。\n\n"
                    + payload.output
                    + "\n\nSHA-256：\n"
                    + payload.output_sha256
                    + "\n\n构建耗时：%.1f 秒"
                    % float(getattr(payload, "elapsed_seconds", 0.0))
                    + "\n\n"
                    + save_repair_summary(payload.save_repair)
                    + warning,
                )
            elif kind == "error":
                self.preflight_info = None
                self.update_new_backpack_capability(None)
                self.status_var.set("失败")
                self.set_busy(False)
                self.append_log("错误: " + str(payload))
                self.messagebox.showerror("构建失败", str(payload))
            elif kind == "cache-cleared":
                self.status_var.set("缓存已清理")
                self.set_busy(False)
                self.append_log(str(payload.message))
                detail = str(payload.message)
                if payload.errors:
                    detail += "\n\n" + "\n".join(payload.errors)
                self.messagebox.showinfo("清理完成", detail)
            elif kind == "cache-clear-error":
                self.status_var.set("缓存清理失败")
                self.set_busy(False)
                self.append_log("缓存清理失败: " + str(payload))
                self.messagebox.showerror("缓存清理失败", str(payload))
        self.root.after(100, self.poll_events)

    def clear_cache(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        if not self.messagebox.askyesno(
            "清理缓存",
            "将删除工具构建目录、旧成品归档、临时配置、"
            "Map Doctor 缓存和地图标题备份。\n\n"
            "不会删除源战役、地图、当前成品或用户存档。\n\n"
            "继续清理？",
        ):
            return
        self.set_busy(True)
        self.status_var.set("正在清理缓存…")

        def work() -> None:
            try:
                result = clear_tool_cache()
                self.events.put(("cache-cleared", result))
            except Exception as exc:  # noqa: BLE001
                self.events.put(("cache-clear-error", str(exc)))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def open_output(self) -> None:
        target = None
        if self.last_output_dir and self.last_output_dir.exists():
            target = self.last_output_dir
        elif self.last_output:
            target = self.last_output.parent
        elif self.output_var.get():
            configured = Path(self.output_var.get())
            target = configured if configured.is_dir() else configured.parent
        if target and target.exists():
            os.startfile(target)  # type: ignore[attr-defined]

    def open_encyclopedia(self) -> None:
        target = encyclopedia_index_path()
        if target is None:
            expected = expected_encyclopedia_index()
            self.messagebox.showerror(
                "百科文件缺失",
                "未找到离线百科首页：\n"
                + str(expected)
                + "\n\n请确认便携版已完整解压，"
                "且 docs\\百科 目录与工具位于同一位置。",
            )
            return
        try:
            os.startfile(str(target))  # type: ignore[attr-defined]
        except (OSError, AttributeError) as exc:
            self.messagebox.showerror(
                "无法打开百科",
                "无法用默认浏览器打开：\n"
                + str(target)
                + "\n\n"
                + str(exc),
            )

    def close(self) -> None:
        if self.worker and self.worker.is_alive():
            if not self.messagebox.askyesno("退出", "构建仍在运行，是否停止并退出？"):
                return
            self.cancel()
        self.root.destroy()


def run_gui() -> int:
    import tkinter as tk

    root = tk.Tk()
    OfflineApp(root)
    root.mainloop()
    return 0


def main() -> int:
    if "--version" in sys.argv[1:]:
        print(
            f"ALAS 离线改图工具 {APP_VERSION}"
            f"｜打包时间 {BUILD_TIME}"
        )
        return 0
    if "--cli" in sys.argv[1:]:
        return run_cli(sys.argv[1:])
    return run_gui()


if __name__ == "__main__":
    raise SystemExit(main())
