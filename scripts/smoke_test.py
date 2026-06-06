#!/usr/bin/env python3
"""Run a quick local smoke test for the novel-to-comic skill."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from project_paths import artifact_path, render_package_dir, renders_dir


def run(cmd: list[str], cwd: Path) -> None:
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise SystemExit(result.returncode)


def main() -> int:
    skill_dir = Path(__file__).resolve().parents[1]
    sample_scene = skill_dir / "examples" / "sample_scene.txt"
    sample_storyboard = skill_dir / "examples" / "sample_storyboard.json"

    with tempfile.TemporaryDirectory(prefix="novel_to_comic_smoke_") as tmp:
        tmp_dir = Path(tmp)
        project_dir = tmp_dir / "sample_project"
        output_renders_dir = renders_dir(project_dir)

        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "prepare_project.py"),
                str(sample_scene),
                str(project_dir),
                "--title",
                "Smoke Test",
            ],
            skill_dir,
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "apply_style_preset.py"),
                str(artifact_path(project_dir, "series_bible.json")),
                "horror_manga_bw",
            ],
            skill_dir,
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "apply_user_options.py"),
                str(project_dir),
                "--set",
                "output_mode=storyboard_prompts",
                "--set",
                "style_preset=horror_manga_bw",
                "--set",
                "render_backend=manual",
            ],
            skill_dir,
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "cover_package.py"),
                "init",
                str(project_dir),
                "--title",
                "Smoke Test",
                "--format",
                "manga_volume",
                "--aspect-ratio",
                "2:3",
                "--style-preset",
                "horror_manga_bw",
            ],
            skill_dir,
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "cover_package.py"),
                "validate",
                str(project_dir),
            ],
            skill_dir,
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "approval_gates.py"),
                "status",
                str(project_dir),
            ],
            skill_dir,
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "approval_gates.py"),
                "approve",
                str(project_dir),
                "style_sample",
                "--approved-by",
                "smoke-test",
                "--confirm-dod",
            ],
            skill_dir,
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "validate_storyboard.py"),
                str(sample_storyboard),
            ],
            skill_dir,
        )
        shutil.copyfile(sample_storyboard, artifact_path(project_dir, "storyboard.json"))
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "lock_storyboard.py"),
                str(project_dir),
                "--approved-by",
                "smoke-test",
            ],
            skill_dir,
        )
        locked_storyboard = render_package_dir(project_dir) / "storyboard.locked.json"
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "render_panels.py"),
                str(locked_storyboard),
                str(output_renders_dir),
                "--backend",
                "manual",
                "--limit",
                "1",
            ],
            skill_dir,
        )

        render_jobs = json.loads((output_renders_dir / "render_jobs.json").read_text(encoding="utf-8"))
        if len(render_jobs) != 1:
            raise SystemExit("Expected exactly one render job in smoke test")
        project_options = json.loads(artifact_path(project_dir, "project_options.json").read_text(encoding="utf-8"))
        if project_options.get("output_mode") != "storyboard_prompts":
            raise SystemExit("Expected smoke-test project options to be applied")
        for scattered in (
            "analysis.json",
            "editorial_plan.json",
            "characters.json",
            "director_draft.md",
            "storyboard.json",
            "prompts.md",
            "review.md",
            "project_options.json",
            "series_bible.json",
        ):
            if (project_dir / scattered).exists():
                raise SystemExit(f"Expected staged layout; found root-level {scattered}")
        if not (project_dir / "PROJECT_INDEX.md").exists():
            raise SystemExit("Expected PROJECT_INDEX.md in staged project")
        for required_dir in (
            "00_source",
            "01_style",
            "02_characters",
            "03_anchors",
            "04_page_plan",
            "05_storyboard",
            "06_production",
            "07_renders",
            "08_pages",
            "09_cover",
        ):
            if not (project_dir / required_dir).is_dir():
                raise SystemExit(f"Expected staged directory: {required_dir}")
        style_approval = artifact_path(project_dir, "style_approval.json")
        if json.loads(style_approval.read_text(encoding="utf-8")).get("status") != "approved":
            raise SystemExit("Expected style_sample gate approval in smoke test")

        export_dir = tmp_dir / "novel-to-comic-export"
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "package_skill.py"),
                str(export_dir),
            ],
            skill_dir,
        )
        if (export_dir / "projects").exists():
            raise SystemExit("Lean skill export should not include projects/")
        if (export_dir / "webapp").exists():
            raise SystemExit("Lean skill export should not include webapp/")
        if not (export_dir / "SKILL.md").exists():
            raise SystemExit("Lean skill export should include SKILL.md")
        if not (export_dir / "references" / "index.md").exists():
            raise SystemExit("Lean skill export should include references/index.md")

    print("novel-to-comic smoke test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
