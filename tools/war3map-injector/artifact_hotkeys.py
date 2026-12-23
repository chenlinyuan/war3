"""Build-time hotkey settings for the three artifact active skills."""

from __future__ import annotations

import os
from collections.abc import Mapping


DEFAULT_HOTKEYS = {
    "A100": "F",
    "A105": "D",
    "A113": "C",
}
ENV_VARS = {
    "A100": "ALAS_ARTIFACT_HOTKEY_FINGER",
    "A105": "ALAS_ARTIFACT_HOTKEY_FROST",
    "A113": "ALAS_ARTIFACT_HOTKEY_WARGLAIVE",
}
LABELS = {
    "A100": "死亡之指",
    "A105": "冰封践踏",
    "A113": "雷霆冲锋",
}


def normalize_hotkey(value: object, ident: str) -> str:
    """Return one uppercase ASCII letter/digit, or an empty disabled key."""
    text = "" if value is None else str(value).strip()
    if not text:
        return ""
    if len(text) != 1 or not text.isascii() or not text.isalnum():
        raise ValueError(
            "%s（%s）快捷键只能留空或填写一个英文字母或数字。"
            % (LABELS[ident], ident)
        )
    return text.upper()


def normalize_hotkeys(
    values: Mapping[str, object] | None = None,
) -> dict[str, str]:
    """Merge caller values with defaults and validate all three settings."""
    provided = dict(values or {})
    unknown = sorted(set(provided) - set(DEFAULT_HOTKEYS))
    if unknown:
        raise ValueError(
            "unknown artifact hotkey id: " + ", ".join(unknown)
        )
    merged = dict(DEFAULT_HOTKEYS)
    merged.update(provided)
    return {
        ident: normalize_hotkey(merged[ident], ident)
        for ident in DEFAULT_HOTKEYS
    }


def configured_hotkeys() -> dict[str, str]:
    """Read the selected hotkeys from the build environment."""
    return normalize_hotkeys(
        {
            ident: os.environ.get(
                ENV_VARS[ident],
                DEFAULT_HOTKEYS[ident],
            )
            for ident in DEFAULT_HOTKEYS
        }
    )


def write_environment(
    env: dict[str, str],
    values: Mapping[str, object] | None = None,
) -> dict[str, str]:
    """Write normalized hotkeys into a child-process environment."""
    normalized = normalize_hotkeys(values)
    for ident, value in normalized.items():
        env[ENV_VARS[ident]] = value
    return normalized
