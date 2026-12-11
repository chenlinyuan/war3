"""Bundle built-in item art that only exists in the Definitive Edition CASC."""

from __future__ import annotations

import hashlib
import re
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(DOCTOR))

from doctor.data import objects as DOBJ  # noqa: E402
from doctor.port import art_packs  # noqa: E402


DE_ROOT = "war3.w3mod:_de.w3mod:"
HD_ROOT = "war3.w3mod:_hd.w3mod:"
GENERIC_ROOT = "war3.w3mod:"
MODEL_SUFFIXES = frozenset((".mdx",))
TEXTURE_SUFFIXES = frozenset(
    (".blp", ".dds", ".tga", ".tif", ".png", ".jpg", ".jpeg")
)


@dataclass(frozen=True)
class DropArtBundle:
    """Deterministic map-local copies of DE-only item art."""

    assets: tuple[tuple[Path, str], ...]
    model_paths: tuple[str, ...]
    dependency_paths: tuple[str, ...]
    raw_bytes: int
    packed_bytes_estimate: int
    casc_version: str
    warnings: tuple[str, ...]

    def manifest(self) -> dict[str, object]:
        return {
            "assets": [
                {"local": str(local), "internal": internal}
                for local, internal in self.assets
            ],
            "models": list(self.model_paths),
            "dependencies": list(self.dependency_paths),
            "files": len(self.assets),
            "raw_bytes": self.raw_bytes,
            "packed_bytes_estimate": self.packed_bytes_estimate,
            "casc_version": self.casc_version,
            "warnings": list(self.warnings),
        }


def empty_drop_art_bundle(version: str = "") -> DropArtBundle:
    return DropArtBundle(
        assets=(),
        model_paths=(),
        dependency_paths=(),
        raw_bytes=0,
        packed_bytes_estimate=0,
        casc_version=version,
        warnings=(),
    )


def _relative(path: str) -> str:
    value = path.strip().strip('"').replace("/", "\\").lstrip("\\")
    while "\\\\" in value:
        value = value.replace("\\\\", "\\")
    return value


def _variants(path: str) -> tuple[str, ...]:
    relative = _relative(path)
    variants = [relative]
    lower = relative.lower()
    if lower.endswith(".mdl"):
        variants.append(relative[:-4] + ".mdx")
    elif lower.endswith(".tif"):
        variants.append(relative[:-4] + ".dds")
    elif lower.endswith(".blp"):
        variants.extend(
            (relative[:-4] + ".dds", relative[:-4] + ".tga")
        )
    elif lower.endswith(".dds"):
        variants.extend(
            (relative[:-4] + ".tif", relative[:-4] + ".blp")
        )
    unique: list[str] = []
    seen: set[str] = set()
    for variant in variants:
        key = variant.casefold()
        if key not in seen:
            seen.add(key)
            unique.append(variant)
    return tuple(unique)


def _resolve(
    game,
    path: str,
    roots: Iterable[str],
) -> tuple[str, str, str] | None:
    file_set = game.casc.file_set
    for variant in _variants(path):
        lower = variant.replace("/", "\\").lstrip("\\").lower()
        for root, label in roots:
            key = root + lower
            if key in file_set:
                return label, key, lower
    return None


def _existing(
    game,
    path: str,
) -> tuple[str, str, str] | None:
    return _resolve(
        game,
        path,
        ((HD_ROOT, "hd"), (GENERIC_ROOT, "generic")),
    )


def _definitive(
    game,
    path: str,
) -> tuple[str, str, str] | None:
    return _resolve(game, path, ((DE_ROOT, "de"),))


def _local_path(work: Path, internal: str, data: bytes) -> Path:
    digest = hashlib.sha256(data).hexdigest()
    name = re.sub(r"[^0-9A-Za-z._-]+", "_", Path(internal).name)
    target = work / digest[:16] / name
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_file() or target.read_bytes() != data:
        target.write_bytes(data)
    return target


def prepare_drop_art_bundle(
    item_ids: Iterable[str],
    work: Path,
    *,
    game=None,
    game_root: str | Path | None = None,
    source_item_ids: Iterable[str] = (),
) -> DropArtBundle:
    """Copy the DE-only art required by a drop pool into ``work``.

    The returned internal names deliberately omit ``_de.w3mod``. A map-local
    generic path overrides the base CASC asset in both Definitive Edition and
    Reforged graphics modes.
    """

    ids = sorted({str(ident) for ident in item_ids})
    source_ids = {str(ident) for ident in source_item_ids}
    if not ids:
        raise ValueError("drop art: item pool is empty")
    if game is None:
        game = DOBJ.GameBase(
            game=str(game_root) if game_root is not None else None,
            locale="zhcn",
            balance=None,
        )
    table = game.table("item")
    root_models: set[str] = set()
    warnings: list[str] = []
    for ident in ids:
        row = table.get(ident)
        if row is None:
            if ident in source_ids:
                warnings.append(
                    "custom item uses map-local art: " + ident
                )
                continue
            raise ValueError("drop art: item is absent from CASC: " + ident)
        model = str(
            row.get("ifil")
            or row.get("file")
            or row.get("model")
            or ""
        )
        if not model:
            raise ValueError(
                "drop art: item has no ground model: " + ident
            )
        root_models.add(art_packs.norm(model))

    work.mkdir(parents=True, exist_ok=True)
    assets: dict[str, tuple[Path, str, bytes]] = {}
    model_paths: set[str] = set()
    dependency_paths: set[str] = set()
    queue = sorted(root_models, key=str.casefold)

    while queue:
        requested = queue.pop(0)
        normalized = art_packs.norm(requested)
        suffix = Path(normalized).suffix.lower()
        if suffix not in MODEL_SUFFIXES:
            raise ValueError(
                "drop art: model reference did not normalize to MDX: "
                + requested
            )
        if _existing(game, normalized) is not None:
            continue
        source = _definitive(game, normalized)
        if source is None:
            raise ValueError(
                "drop art: Definitive Edition model is missing: "
                + normalized
            )
        _root, key, internal = source
        data = game.casc.read_data(key)
        if not data.startswith(b"MDLX"):
            raise ValueError(
                "drop art: CASC model is not an MDX: " + internal
            )
        model_paths.add(internal)
        assets.setdefault(
            internal.casefold(),
            (_local_path(work, internal, data), internal, data),
        )

        for reference in art_packs.mdx_references(data):
            normalized_reference = art_packs.norm(reference)
            reference_suffix = Path(normalized_reference).suffix.lower()
            if reference_suffix in MODEL_SUFFIXES:
                if (
                    _existing(game, normalized_reference) is None
                    and normalized_reference not in queue
                ):
                    queue.append(normalized_reference)
                    queue.sort(key=str.casefold)
                continue
            if reference_suffix not in TEXTURE_SUFFIXES:
                warnings.append(
                    "unsupported drop-art reference %r in %s"
                    % (reference, internal)
                )
                continue
            if _existing(game, normalized_reference) is not None:
                continue
            dependency = _definitive(game, normalized_reference)
            if dependency is None:
                raise ValueError(
                    "drop art: texture is missing from both HD and DE: "
                    + normalized_reference
                )
            _root, dependency_key, dependency_internal = dependency
            dependency_data = game.casc.read_data(dependency_key)
            dependency_paths.add(dependency_internal)
            assets.setdefault(
                dependency_internal.casefold(),
                (
                    _local_path(
                        work,
                        dependency_internal,
                        dependency_data,
                    ),
                    dependency_internal,
                    dependency_data,
                ),
            )

    ordered = tuple(
        (local, internal)
        for local, internal, _data in sorted(
            assets.values(),
            key=lambda item: item[1].casefold(),
        )
    )
    raw_bytes = sum(len(data) for _local, _internal, data in assets.values())
    packed_bytes = sum(
        len(zlib.compress(data, 9))
        for _local, _internal, data in assets.values()
    )
    return DropArtBundle(
        assets=ordered,
        model_paths=tuple(sorted(model_paths, key=str.casefold)),
        dependency_paths=tuple(
            sorted(dependency_paths, key=str.casefold)
        ),
        raw_bytes=raw_bytes,
        packed_bytes_estimate=packed_bytes,
        casc_version=str(getattr(game.casc, "version_num", "")),
        warnings=tuple(warnings),
    )


def merged_assets(
    *groups: Iterable[tuple[Path, str]],
) -> tuple[tuple[Path, str], ...]:
    result: dict[str, tuple[Path, str]] = {}
    for group in groups:
        for local, internal in group:
            result.setdefault(internal.casefold(), (local, internal))
    return tuple(
        result[key] for key in sorted(result)
    )
