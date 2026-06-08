#!/usr/bin/env python3
"""Export a lean, distributable copy of the novel-to-comic skill."""

from __future__ import annotations

import argparse
import fnmatch
import shutil
from pathlib import Path


DEFAULT_EXCLUDES = [
    ".DS_Store",
    "__pycache__/",
    "*.pyc",
    ".env",
    ".env.*",
    ".git/",
    ".gitignore",
    ".skillignore",
    "README.md",
    "docs/",
    "projects/",
    "webapp/",
    "renders/",
    "render_jobs.json",
    "render_results.json",
    "series_bible.json",
    "storyboard.local.json",
]


def load_ignore_file(skill_dir: Path) -> list[str]:
    ignore_path = skill_dir / ".skillignore"
    if not ignore_path.exists():
        return []
    patterns: list[str] = []
    for raw_line in ignore_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line and not line.startswith("#"):
            patterns.append(line)
    return patterns


def normalize_pattern(pattern: str) -> str:
    return pattern[2:] if pattern.startswith("./") else pattern


def is_excluded(relative_path: Path, patterns: list[str]) -> bool:
    rel = relative_path.as_posix()
    for raw_pattern in patterns:
        pattern = normalize_pattern(raw_pattern)
        directory_pattern = pattern.endswith("/")
        pattern = pattern.rstrip("/")
        if not pattern:
            continue
        if directory_pattern and (rel == pattern or rel.startswith(f"{pattern}/")):
            return True
        if fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(relative_path.name, pattern):
            return True
        if "/" not in pattern and any(part == pattern for part in relative_path.parts):
            return True
    return False


def copy_skill(skill_dir: Path, output_dir: Path, include_readme: bool) -> tuple[int, int]:
    patterns = [*DEFAULT_EXCLUDES, *load_ignore_file(skill_dir)]
    if include_readme:
        patterns = [pattern for pattern in patterns if normalize_pattern(pattern) != "README.md"]

    if output_dir.exists():
        raise SystemExit(f"Output directory already exists: {output_dir}")
    output_dir.mkdir(parents=True)

    copied_files = 0
    skipped_files = 0
    for source in sorted(skill_dir.rglob("*")):
        try:
            source.relative_to(output_dir)
            continue
        except ValueError:
            pass
        relative = source.relative_to(skill_dir)
        if is_excluded(relative, patterns):
            if source.is_file():
                skipped_files += 1
            continue
        target = output_dir / relative
        if source.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied_files += 1
    return copied_files, skipped_files


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Destination directory for the lean skill copy. It must not already exist.",
    )
    parser.add_argument(
        "--skill-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Skill source directory. Defaults to this script's parent skill folder.",
    )
    parser.add_argument(
        "--include-readme",
        action="store_true",
        help="Include README.md in the exported copy for repository-style distributions.",
    )
    args = parser.parse_args()

    skill_dir = args.skill_dir.resolve()
    output_dir = args.output_dir.resolve()
    copied, skipped = copy_skill(skill_dir, output_dir, args.include_readme)
    print(f"Exported lean skill to {output_dir}")
    print(f"Copied {copied} files; skipped {skipped} ignored output files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
