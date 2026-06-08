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


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(cmd: list[str], cwd: Path, expect_success: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if expect_success and result.returncode != 0:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise SystemExit(result.returncode)
    if not expect_success and result.returncode == 0:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise SystemExit("Expected command to fail but it succeeded")
    return result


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


def content_only_storyboard(storyboard: dict) -> dict:
    copy = json.loads(json.dumps(storyboard))
    style_phrases = (
        "Black-and-white horror manga panel, thin ink line, dense screentone shadows. ",
        "Black-and-white horror manga insert panel, ",
        "Black-and-white horror manga panel, ",
        "Black-and-white horror manga close-up, ",
        "dense screentone shadow, ",
        "dense shadows, ",
    )
    for page in copy.get("pages", []):
        for panel in page.get("panels", []):
            prompt = str(panel.get("content_prompt") or panel.get("prompt") or "")
            for phrase in style_phrases:
                prompt = prompt.replace(phrase, "")
            panel["content_prompt"] = prompt.strip()
            panel["style_prompt"] = ""
            panel["prompt"] = ""
    return copy


def main() -> int:
    skill_dir = Path(__file__).resolve().parents[1]
    sample_scene = skill_dir / "examples" / "sample_scene.txt"
    sample_storyboard = skill_dir / "examples" / "sample_storyboard.json"
    mini_production_storyboard = skill_dir / "examples" / "mini_production_storyboard.json"

    with tempfile.TemporaryDirectory(prefix="novel_to_comic_smoke_") as tmp:
        tmp_dir = Path(tmp)
        project_dir = tmp_dir / "sample_project"
        output_renders_dir = renders_dir(project_dir)

        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "validate_storyboard.py"),
                str(mini_production_storyboard),
                "--require-character-refs",
            ],
            skill_dir,
        )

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
                str(skill_dir / "scripts" / "validate_style_presets.py"),
            ],
            skill_dir,
        )
        empty_style_approval = run(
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
            expect_success=False,
        )
        if "Gate artifact validation failed" not in empty_style_approval.stderr:
            raise SystemExit("Expected style_sample approval to reject incomplete artifacts")
        write_json(
            artifact_path(project_dir, "project_brief.json"),
            {
                "title": "Smoke Test",
                "format": "manga_page",
                "reading_order": "rtl",
                "target_audience": "teen horror",
                "tone": "suspense",
                "sample_scope": "sample_scene",
                "page_count_target": 2,
                "render_backend": "manual",
            },
        )
        write_json(
            artifact_path(project_dir, "style_brief.json"),
            {
                "style_preset": "horror_manga_bw",
                "style_contract": {
                    "medium": "manga_page",
                    "line": "thin hand-drawn ink line",
                    "shading": "dense gray screentone",
                    "palette": "black and white",
                    "composition": "restricted viewpoints and close-ups",
                    "texture": "paper grain and visible crosshatching",
                    "negative_style": "smooth plastic skin, glossy 3D render",
                },
                "panel_density": "4-6 panels per page",
                "style_sample_images": ["manual://style_character_closeup", "manual://style_environment"],
            },
        )
        write_json(
            artifact_path(project_dir, "style_samples.json"),
            {
                "samples": [
                    {
                        "sample_id": "style_character_closeup",
                        "purpose": "character close-up",
                        "prompt": "Black-and-white horror manga close-up with thin ink line and dense screentone.",
                        "image": "manual://style_character_closeup",
                    },
                    {
                        "sample_id": "style_environment",
                        "purpose": "recurring environment",
                        "prompt": "Dark wooden corridor in horror manga line art with warm lamplight.",
                        "image": "manual://style_environment",
                    },
                ],
                "recommended_sample_id": "style_character_closeup",
            },
        )
        artifact_path(project_dir, "style_prompts.md").write_text(
            "# Smoke Test Style Prompts\n\nBlack-and-white horror manga panel, thin ink line, dense screentone shadows.\n",
            encoding="utf-8",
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
        storyboard = json.loads(sample_storyboard.read_text(encoding="utf-8"))
        storyboard = content_only_storyboard(storyboard)
        write_json(artifact_path(project_dir, "storyboard.json"), storyboard)
        write_json(artifact_path(project_dir, "characters.json"), storyboard["characters"])
        artifact_path(project_dir, "character_prompts.md").write_text(
            "# Smoke Test Character Prompts\n\nchar_wang: slim scholar, long narrow face, tired eyes, scholar bun, plain robe.\n",
            encoding="utf-8",
        )
        write_json(
            artifact_path(project_dir, "anchor_bible.json"),
            {
                "props": [],
                "motifs": [{"id": "painted_skin", "name": "painted skin nightmare motif"}],
                "locations": storyboard["locations"],
                "scene_anchors": [
                    {
                        "id": "loc_guest_door_anchor",
                        "name": "Guest room door light",
                        "prompt_anchor": "dark wooden guest room door with a thin line of warm lamplight under it",
                    }
                ],
                "approved_refs": ["manual://loc_guest_door"],
            },
        )
        artifact_path(project_dir, "anchor_prompts.md").write_text(
            "# Smoke Test Anchor Prompts\n\nGuest room corridor: dark wooden door, thin warm lamplight under door, quiet floorboards.\n",
            encoding="utf-8",
        )
        write_json(
            artifact_path(project_dir, "page_plan.json"),
            {
                "pages": [
                    {
                        "page_id": page["page_id"],
                        "purpose": page["purpose"],
                        "emotional_curve": page["emotional_curve"],
                        "rough_panel_budget": len(page.get("panels", [])),
                        "page_turn": page.get("page_turn", {}),
                    }
                    for page in storyboard["pages"]
                ],
                "layout_samples": [{"sample_id": "p001_layout", "page_id": "p001", "description": "staggered suspense layout"}],
                "page_turns": [storyboard["pages"][0]["page_turn"]],
                "approved_scope": "sample_scene",
            },
        )
        artifact_path(project_dir, "director_draft.md").write_text(
            "# Smoke Test Director Draft\n\nPage p001 compresses unease, delays the door reveal, and ends on the brush sound.\n",
            encoding="utf-8",
        )
        artifact_path(project_dir, "prompts.md").write_text(
            "# Smoke Test Panel Prompts\n\n"
            + "\n\n".join(panel["content_prompt"] for page in storyboard["pages"] for panel in page["panels"])
            + "\n",
            encoding="utf-8",
        )
        artifact_path(project_dir, "review.md").write_text(
            "# Smoke Test Storyboard Review\n\nStatus: approved for smoke test. No blocking issues.\n",
            encoding="utf-8",
        )
        lock_without_gates = run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "lock_storyboard.py"),
                str(project_dir),
                "--approved-by",
                "smoke-test",
            ],
            skill_dir,
            expect_success=False,
        )
        if "required production gates" not in lock_without_gates.stdout:
            raise SystemExit("Expected lock_storyboard to refuse missing production gate approvals")
        for gate_id in ("character_design", "anchor_assets", "page_plan", "storyboard_prompts"):
            run(
                [
                    sys.executable,
                    str(skill_dir / "scripts" / "approval_gates.py"),
                    "approve",
                    str(project_dir),
                    gate_id,
                    "--approved-by",
                    "smoke-test",
                    "--confirm-dod",
                ],
                skill_dir,
            )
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
        first_job = render_jobs[0]
        if "Black-and-white horror manga" in first_job.get("content_prompt", ""):
            raise SystemExit("Expected render job content_prompt to stay separate from style wording")
        if "Brief style contract:" not in first_job.get("prompt", "") or "Medium:" not in first_job.get("prompt", ""):
            raise SystemExit("Expected render job prompt to include resolved brief style contract")
        if first_job.get("content_prompt", "") not in first_job.get("prompt", ""):
            raise SystemExit("Expected final render prompt to include the content prompt")
        if "3D render" not in first_job.get("negative_prompt", ""):
            raise SystemExit("Expected render job negative_prompt to include resolved brief style negative prompt")
        if not first_job.get("resolved_style_anchors"):
            raise SystemExit("Expected render job to record resolved style anchors")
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
        doctor_midway = run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "doctor.py"),
                str(project_dir),
                "--strict",
            ],
            skill_dir,
            expect_success=False,
        )
        if "Gate is not approved: render_qa" not in doctor_midway.stdout:
            raise SystemExit("Expected doctor to report incomplete downstream gates before render QA")

        output_pages_dir = project_dir / "08_pages"
        write_panel_placeholders(sample_storyboard, output_renders_dir)
        assemble_without_render_qa = run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "assemble_pages.py"),
                str(sample_storyboard),
                str(output_renders_dir),
                str(output_pages_dir),
            ],
            skill_dir,
            expect_success=False,
        )
        if "render_qa approval" not in assemble_without_render_qa.stdout:
            raise SystemExit("Expected assemble_pages to refuse missing render_qa approval")
        from PIL import Image

        blank_render = output_renders_dir / "blank_p001_01.png"
        Image.new("RGB", (832, 1248), (255, 255, 255)).save(blank_render)
        write_json(
            artifact_path(project_dir, "render_qa.json"),
            {
                "accepted_panels": [
                    {
                        "panel_id": "p001_01",
                        "image": str(blank_render),
                        "checks": {
                            "style_pass": True,
                            "identity_pass": True,
                            "anchor_pass": True,
                            "lettering_pass": True,
                            "panel_meaning_pass": True,
                        },
                    }
                ],
                "rejected_panels": [],
                "missing_panels": [],
                "rerender_instructions": [],
            },
        )
        blank_render_qa = run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "approval_gates.py"),
                "approve",
                str(project_dir),
                "render_qa",
                "--approved-by",
                "smoke-test",
                "--confirm-dod",
            ],
            skill_dir,
            expect_success=False,
        )
        if "blank or near-uniform" not in blank_render_qa.stderr:
            raise SystemExit("Expected render_qa approval to reject blank accepted panel images")
        write_json(
            artifact_path(project_dir, "render_qa.json"),
            {
                "accepted_panels": [
                    {
                        "panel_id": "p001_01",
                        "image": str(output_renders_dir / "p001_01_v001.png"),
                        "checks": {
                            "style_pass": True,
                            "identity_pass": True,
                            "anchor_pass": True,
                            "lettering_pass": True,
                            "panel_meaning_pass": True,
                        },
                    }
                ],
                "rejected_panels": [],
                "missing_panels": [],
                "rerender_instructions": [],
            },
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "approval_gates.py"),
                "approve",
                str(project_dir),
                "render_qa",
                "--approved-by",
                "smoke-test",
                "--confirm-dod",
            ],
            skill_dir,
        )
        run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "assemble_pages.py"),
                str(locked_storyboard),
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
        reopen_style = run(
            [
                sys.executable,
                str(skill_dir / "scripts" / "approval_gates.py"),
                "reopen",
                str(project_dir),
                "style_sample",
                "--reopened-by",
                "smoke-test",
                "--reason",
                "style drift check",
            ],
            skill_dir,
        )
        if "Marked stale" not in reopen_style.stdout:
            raise SystemExit("Expected reopening style_sample to mark downstream approvals stale")
        for stale_gate_file in (
            "character_approval.json",
            "anchor_approval.json",
            "page_plan_approval.json",
            "storyboard_prompt_approval.json",
            "render_qa_approval.json",
        ):
            record = json.loads(artifact_path(project_dir, stale_gate_file).read_text(encoding="utf-8"))
            if record.get("status") != "stale" or record.get("approved") is not False:
                raise SystemExit(f"Expected {stale_gate_file} to be marked stale after style_sample reopen")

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
