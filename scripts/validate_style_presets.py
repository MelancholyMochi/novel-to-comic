#!/usr/bin/env python3
"""Validate bundled style presets use structured style contracts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_STYLE_CONTRACT_FIELDS = (
    "medium",
    "line",
    "shading",
    "palette",
    "composition",
    "negative_style",
)

MAX_STYLE_CONTRACT_WORDS = {
    "medium": 4,
    "line": 10,
    "shading": 10,
    "palette": 10,
    "composition": 12,
    "texture": 8,
    "character_rendering": 8,
    "background_density": 8,
    "negative_style": 16,
}


def require_string(value: Any, label: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label} must be a non-empty string")


def require_brief_string(value: Any, label: str, max_words: int, errors: list[str]) -> None:
    if not isinstance(value, str) or not value.strip():
        return
    word_count = len(value.split())
    if word_count > max_words:
        errors.append(f"{label} should stay brief: {word_count} words > {max_words}")


def validate_preset(preset_id: str, preset: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(preset, dict):
        return [f"{preset_id} must be an object"]
    require_string(preset.get("display_name"), f"{preset_id}.display_name", errors)
    contract = preset.get("style_contract")
    if not isinstance(contract, dict):
        errors.append(f"{preset_id}.style_contract must be an object")
        return errors
    for field in REQUIRED_STYLE_CONTRACT_FIELDS:
        require_string(contract.get(field), f"{preset_id}.style_contract.{field}", errors)
    for field, max_words in MAX_STYLE_CONTRACT_WORDS.items():
        if field in contract:
            require_brief_string(
                contract.get(field),
                f"{preset_id}.style_contract.{field}",
                max_words,
                errors,
            )
    if "prompt_anchor" in preset:
        errors.append(f"{preset_id}.prompt_anchor is a legacy keyword string; use style_contract instead")
    if "negative_prompt" in preset:
        errors.append(f"{preset_id}.negative_prompt is legacy; use style_contract.negative_style instead")
    return errors


def validate_file(path: Path) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"Missing style presets file: {path}"]
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON in {path}: {exc}"]
    if not isinstance(data, dict) or not data:
        return [f"{path} must contain a non-empty object"]
    errors: list[str] = []
    for preset_id, preset in sorted(data.items()):
        errors.extend(validate_preset(str(preset_id), preset))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "assets" / "style_presets.json",
    )
    args = parser.parse_args()
    errors = validate_file(args.path)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"Style presets look valid: {args.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
