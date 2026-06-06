#!/usr/bin/env python3
"""Write project user options and sync basic project files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from project_paths import artifact_path, find_artifact, write_project_index


def load_json(path: Path, fallback: Any) -> Any:
    if not path.exists():
        return fallback
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def default_options(skill_dir: Path) -> dict[str, str]:
    data = load_json(skill_dir / "assets" / "user_options.json", {})
    return {group["id"]: group["default"] for group in data.get("groups", []) if "default" in group}


def parse_set(values: list[str]) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise SystemExit(f"Expected key=value, got: {value}")
        key, option_value = value.split("=", 1)
        parsed[key.strip()] = option_value.strip()
    return parsed


def sync_project(project_dir: Path, options: dict[str, str]) -> None:
    brief_path = find_artifact(project_dir, "project_brief.json")
    brief = load_json(brief_path, {})
    brief["format"] = options.get("format", brief.get("format", ""))
    brief["render_backend"] = options.get("render_backend", brief.get("render_backend", "manual"))
    brief["sample_scope"] = options.get("adaptation_scope", brief.get("sample_scope", ""))
    write_json(brief_path, brief)

    style_path = find_artifact(project_dir, "style_brief.json")
    style = load_json(style_path, {})
    style["style_preset"] = options.get("style_preset", style.get("style_preset", ""))
    write_json(style_path, style)

    storyboard_path = find_artifact(project_dir, "storyboard.json")
    storyboard = load_json(storyboard_path, {})
    storyboard.setdefault("project", {})
    storyboard["project"]["format"] = options.get("format", storyboard["project"].get("format", ""))
    storyboard["project"]["style_bible_id"] = options.get(
        "style_preset",
        storyboard["project"].get("style_bible_id", ""),
    )
    storyboard.setdefault("workflow_options", {})
    storyboard["workflow_options"].update(
        {
            key: options[key]
            for key in (
                "pacing_density",
                "page_turn_intensity",
                "shot_variety",
                "foreshadowing_intensity",
                "detail_discipline",
            )
            if key in options
        }
    )
    write_json(storyboard_path, storyboard)

    bible_path = find_artifact(project_dir, "series_bible.json")
    bible = load_json(bible_path, {})
    bible.setdefault("project", {})
    bible["project"]["format"] = options.get("format", bible["project"].get("format", ""))
    bible["project"]["style_bible_version"] = options.get(
        "style_preset",
        bible["project"].get("style_bible_version", ""),
    )
    bible.setdefault("workflow_options", {})
    bible["workflow_options"].update(options)
    write_json(bible_path, bible)
    write_project_index(project_dir)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("--set", action="append", default=[], help="Set an option as key=value")
    parser.add_argument(
        "--skill-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    args = parser.parse_args()

    options = default_options(args.skill_dir)
    options.update(parse_set(args.set))
    options_path = artifact_path(args.project_dir, "project_options.json")
    write_json(options_path, options)
    sync_project(args.project_dir, options)
    print(f"Wrote project options to {options_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
