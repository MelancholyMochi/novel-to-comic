#!/usr/bin/env python3
"""Lock an approved storyboard into a render package."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from approval_gates import unapproved_gates
from project_paths import find_artifact, render_package_dir
from validate_storyboard import quality_warnings, validate


REQUIRED_LOCK_GATES = ("style_sample", "character_design", "anchor_assets", "page_plan", "storyboard_prompts")

OPTIONAL_PROJECT_FILES = (
    "project_brief.json",
    "style_brief.json",
    "style_samples.json",
    "analysis.json",
    "editorial_plan.json",
    "page_plan.json",
    "anchor_bible.json",
    "series_bible.json",
    "project_options.json",
    "storytelling_planners.json",
    "characters.json",
    "character_prompts.md",
    "anchor_prompts.md",
    "director_draft.md",
    "review.md",
)


def canonical_json(data: dict[str, Any]) -> bytes:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def storyboard_sha256(data: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(data)).hexdigest()


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_experiment_marker(path: Path, reason: str, source: Path) -> None:
    write_json(
        path / "UNAPPROVED_EXPERIMENT.json",
        {
            "experimental": True,
            "approved_for_production": False,
            "reason": reason,
            "source": str(source.resolve()),
            "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        },
    )


def resolve_paths(target: Path, storyboard_arg: Path | None, package_arg: Path | None) -> tuple[Path, Path, Path]:
    if storyboard_arg is not None:
        project_dir = target
        storyboard_path = storyboard_arg
    elif target.suffix.lower() == ".json":
        storyboard_path = target
        project_dir = target.parent
    else:
        project_dir = target
        storyboard_path = find_artifact(project_dir, "storyboard.json")

    package_dir = package_arg or render_package_dir(project_dir)
    return project_dir, storyboard_path, package_dir


def prompt_lines(storyboard: dict[str, Any], digest: str) -> list[str]:
    lines = [
        "# Approved Panel Prompts",
        "",
        f"Storyboard SHA256: `{digest}`",
        "",
    ]
    for page in storyboard.get("pages", []):
        if not isinstance(page, dict):
            continue
        page_id = page.get("page_id", "unknown_page")
        lines.extend([f"## {page_id}", ""])
        for panel in page.get("panels", []):
            if not isinstance(panel, dict):
                continue
            panel_id = panel.get("panel_id", "unknown_panel")
            lines.append(f"### {panel_id}")
            action = panel.get("action")
            if action:
                lines.extend(["", f"Action: {action}"])
            camera = panel.get("camera")
            if isinstance(camera, dict) and camera:
                camera_text = ", ".join(f"{key}: {value}" for key, value in camera.items() if value)
                if camera_text:
                    lines.append(f"Camera: {camera_text}")
            prompt = panel.get("content_prompt") or panel.get("prompt", "")
            style_prompt = panel.get("style_prompt", "")
            style_anchors = panel.get("style_anchors", [])
            negative_prompt = panel.get("negative_prompt", "")
            lines.extend(["", "Content prompt:", "", str(prompt), ""])
            if style_prompt:
                lines.extend(["Style prompt:", "", str(style_prompt), ""])
            if style_anchors:
                lines.extend(["Style anchors:", "", ", ".join(str(anchor) for anchor in style_anchors), ""])
            if negative_prompt:
                lines.extend(["Negative prompt:", "", str(negative_prompt), ""])
    return lines


def copy_optional_project_files(project_dir: Path, package_dir: Path) -> list[str]:
    copied: list[str] = []
    for name in OPTIONAL_PROJECT_FILES:
        source = find_artifact(project_dir, name)
        if not source.exists() or not source.is_file():
            continue
        destination = package_dir / name
        shutil.copy2(source, destination)
        copied.append(name)
    return copied


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("target", type=Path, help="Project directory or storyboard JSON to approve")
    parser.add_argument("--storyboard", type=Path, default=None, help="Storyboard path when target is a project directory")
    parser.add_argument("--package-dir", type=Path, default=None, help="Output render package directory")
    parser.add_argument("--approved-by", default="human", help="Name or role approving the storyboard")
    parser.add_argument("--notes", default="", help="Approval notes")
    parser.add_argument("--fail-on-warnings", action="store_true", help="Refuse to lock if quality warnings are present")
    parser.add_argument(
        "--allow-unapproved-gates",
        action="store_true",
        help="Allow locking without required production gate approvals; use only for experiments or legacy samples",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite an existing render package for a changed storyboard")
    args = parser.parse_args()

    project_dir, storyboard_path, package_dir = resolve_paths(args.target, args.storyboard, args.package_dir)
    if not storyboard_path.exists():
        print(f"ERROR: Storyboard not found: {storyboard_path}")
        return 1

    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    errors = validate(storyboard)
    warnings = quality_warnings(storyboard)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    if warnings:
        for warning in warnings:
            print(f"WARNING: {warning}")
        if args.fail_on_warnings:
            print("ERROR: Refusing to lock because --fail-on-warnings was set.")
            return 1
    missing_gates = unapproved_gates(project_dir, REQUIRED_LOCK_GATES)
    if missing_gates and not args.allow_unapproved_gates:
        print(
            "ERROR: Refusing to lock storyboard before required production gates are approved: "
            + ", ".join(missing_gates)
        )
        print(
            "Run scripts/approval_gates.py status, finish the named stages, and approve them with --confirm-dod. "
            "Use --allow-unapproved-gates only for experimental or legacy packages."
        )
        return 1

    digest = storyboard_sha256(storyboard)
    approval_path = package_dir / "storyboard_approval.json"
    locked_storyboard_path = package_dir / "storyboard.locked.json"

    if approval_path.exists() and not args.force:
        existing = json.loads(approval_path.read_text(encoding="utf-8"))
        existing_digest = existing.get("storyboard_sha256")
        if existing_digest and existing_digest != digest:
            print(
                "ERROR: Existing render_package was approved for a different storyboard. "
                "Use --force to replace it."
            )
            return 1

    package_dir.mkdir(parents=True, exist_ok=True)
    approved_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    is_experimental = bool(missing_gates and args.allow_unapproved_gates)
    approval = {
        "approved": not is_experimental,
        "experimental": is_experimental,
        "approved_for_production": not is_experimental,
        "approved_at": approved_at,
        "approved_by": args.approved_by,
        "notes": args.notes,
        "storyboard_sha256": digest,
        "source_storyboard": str(storyboard_path.resolve()),
        "locked_storyboard": str(locked_storyboard_path.resolve()),
        "warnings": warnings,
        "missing_gate_approvals": missing_gates if is_experimental else [],
    }

    write_json(locked_storyboard_path, storyboard)
    write_json(approval_path, approval)
    (package_dir / "prompts.md").write_text("\n".join(prompt_lines(storyboard, digest)).rstrip() + "\n", encoding="utf-8")
    copied_files = copy_optional_project_files(project_dir, package_dir)
    if is_experimental:
        write_experiment_marker(package_dir, f"missing gate approvals: {', '.join(missing_gates)}", storyboard_path)

    manifest = {
        "package_version": 1,
        "created_at": approved_at,
        "approved": not is_experimental,
        "experimental": is_experimental,
        "storyboard_sha256": digest,
        "storyboard": "storyboard.locked.json",
        "approval": "storyboard_approval.json",
        "prompts": "prompts.md",
        "copied_files": copied_files,
    }
    write_json(package_dir / "render_manifest.json", manifest)

    print(f"Locked storyboard: {locked_storyboard_path}")
    print(f"Approval record: {approval_path}")
    print(f"Render package: {package_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
