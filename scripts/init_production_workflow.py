#!/usr/bin/env python3
"""Add the production workflow scaffold to an existing project."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from approval_gates import initialize_gate_files
from project_paths import artifact_path, ensure_stage_dirs, write_project_index


def write_json_if_missing(path: Path, data: object) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def write_text_if_missing(path: Path, text: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def init_project(project_dir: Path, title: str) -> list[Path]:
    ensure_stage_dirs(project_dir)
    created: list[Path] = []
    defaults: list[tuple[Path, object]] = [
        (
            artifact_path(project_dir, "project_brief.json"),
            {
                "title": title,
                "format": "",
                "reading_order": "",
                "target_audience": "",
                "tone": "",
                "sample_scope": "",
                "page_count_target": None,
                "render_backend": "manual",
            },
        ),
        (
            artifact_path(project_dir, "style_brief.json"),
            {
                "style_preset": "",
                "style_contract": {
                    "medium": "",
                    "line": "",
                    "shading": "",
                    "palette": "",
                    "composition": "",
                    "negative_style": "",
                },
                "panel_density": "",
                "style_sample_images": [],
            },
        ),
        (
            artifact_path(project_dir, "style_samples.json"),
            {
                "samples": [],
                "recommended_sample_id": None,
            },
        ),
        (
            artifact_path(project_dir, "anchor_bible.json"),
            {
                "props": [],
                "motifs": [],
                "locations": [],
                "scene_anchors": [],
                "approved_refs": [],
            },
        ),
        (
            artifact_path(project_dir, "page_plan.json"),
            {
                "pages": [],
                "layout_samples": [],
                "page_turns": [],
                "approved_scope": "",
            },
        ),
        (
            artifact_path(project_dir, "layout_samples.json"),
            {"samples": [], "recommended_layout_direction": None},
        ),
        (
            artifact_path(project_dir, "render_qa.json"),
            {
                "accepted_panels": [],
                "rejected_panels": [],
                "missing_panels": [],
                "rerender_instructions": [],
                "accepted_panel_checklist": [
                    "style_pass",
                    "identity_pass",
                    "anchor_pass",
                    "lettering_pass",
                    "panel_meaning_pass",
                ],
            },
        ),
    ]
    for path, data in defaults:
        if write_json_if_missing(path, data):
            created.append(path)

    text_defaults = [
        (artifact_path(project_dir, "style_prompts.md"), f"# {title} Style Prompts\n\nUse the approved structured style contract here.\n"),
        (artifact_path(project_dir, "character_prompts.md"), f"# {title} Character Prompts\n\n"),
        (artifact_path(project_dir, "anchor_prompts.md"), f"# {title} Anchor Prompts\n\n"),
    ]
    for path, text in text_defaults:
        if write_text_if_missing(path, text):
            created.append(path)

    created.extend(initialize_gate_files(project_dir))
    write_project_index(project_dir)
    return created


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("--title", default=None)
    args = parser.parse_args()

    title = args.title or args.project_dir.name.replace("_", " ").replace("-", " ").title()
    created = init_project(args.project_dir, title)
    if created:
        for path in created:
            print(f"Wrote {path}")
    else:
        print("Production workflow scaffold already exists.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
