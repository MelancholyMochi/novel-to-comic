#!/usr/bin/env python3
"""Move scattered project-root artifacts into stage folders."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from project_paths import ARTIFACT_STAGE, artifact_path, ensure_stage_dirs, write_project_index


DEFAULT_MOVE_FILES = tuple(sorted(ARTIFACT_STAGE))
LEGACY_STAGE_FILES = {
    "01_cover": ["cover_brief.md", "cover_concepts.json", "cover_prompts.md", "cover_review.md", "cover_storyboard.json"],
    "02_planning": [
        "adaptation_notes.md",
        "analysis.json",
        "editorial_plan.json",
        "director_draft.md",
        "storytelling_planners.json",
    ],
    "03_assets": ["characters.json", "series_bible.json", "project_options.json"],
    "04_storyboard": ["storyboard.json", "review.md", "prompts.md"],
    "05_production": ["render_approval.json"],
    "06_renders": ["render_jobs.json", "render_results.json", "missing_panels.json", "render_qa.json"],
    "07_pages": ["page_approval.json"],
}


def archive_project(project_dir: Path, dry_run: bool = False) -> tuple[list[tuple[Path, Path]], list[str]]:
    ensure_stage_dirs(project_dir)
    moved: list[tuple[Path, Path]] = []
    skipped: list[str] = []
    for name in DEFAULT_MOVE_FILES:
        source = project_dir / name
        destination = artifact_path(project_dir, name)
        if source == destination or not source.exists() or not source.is_file():
            continue
        if destination.exists():
            skipped.append(f"{source.name}: destination already exists at {destination.relative_to(project_dir)}")
            continue
        if not dry_run:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(destination))
        moved.append((source, destination))
    for legacy_dir, names in LEGACY_STAGE_FILES.items():
        for name in names:
            source = project_dir / legacy_dir / name
            destination = artifact_path(project_dir, name)
            if not source.exists() or not source.is_file() or source == destination:
                continue
            if destination.exists():
                skipped.append(f"{source.relative_to(project_dir)}: destination already exists at {destination.relative_to(project_dir)}")
                continue
            if not dry_run:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(destination))
            moved.append((source, destination))
    if not dry_run:
        write_project_index(project_dir)
    return moved, skipped


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    moved, skipped = archive_project(args.project_dir, args.dry_run)
    action = "Would move" if args.dry_run else "Moved"
    for source, destination in moved:
        print(f"{action}: {source.name} -> {destination.relative_to(args.project_dir)}")
    for message in skipped:
        print(f"SKIP: {message}")
    if not moved and not skipped:
        print("No scattered project-root artifacts found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
