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


def write_panel_placeholders(storyboard_path: Path, render_dir: Path) -> None:
    from PIL import Image, ImageDraw

    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    render_dir.mkdir(parents=True, exist_ok=True)
    colors = [
        (54, 64, 74),
        (94, 76, 58),
        (42, 88, 92),
        (118, 56, 64),
        (80, 82, 58),
        (66, 66, 102),
    ]
    index = 0
    for page in storyboard.get("pages", []):
        for panel in page.get("panels", []):
            panel_id = panel.get("panel_id")
            if not panel_id:
                continue
            color = colors[index % len(colors)]
            image = Image.new("RGB", (832, 1248), color)
            draw = ImageDraw.Draw(image)
            draw.rectangle([24, 24, 808, 1224], outline=(235, 235, 225), width=6)
            draw.text((48, 48), str(panel_id), fill=(245, 245, 235))
            image.save(render_dir / f"{panel_id}_v001.png")
            index += 1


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

        output_pages_dir = project_dir / "08_pages"
        write_panel_placeholders(sample_storyboard, output_renders_dir)
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "assemble_pages.py"),
                str(sample_storyboard),
                str(output_renders_dir),
                str(output_pages_dir),
                "--pdf",
                "--cbz",
                "--export-stem",
                "smoke_test_pages",
            ],
            skill_dir,
        )
        for assembled_output in (
            output_pages_dir / "page_01.png",
            output_pages_dir / "smoke_test_pages.pdf",
            output_pages_dir / "smoke_test_pages.cbz",
        ):
            if not assembled_output.exists() or assembled_output.stat().st_size <= 0:
                raise SystemExit(f"Expected assembled page output: {assembled_output}")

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
