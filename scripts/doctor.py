#!/usr/bin/env python3
"""Check a novel-to-comic project for workflow drift."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from approval_gates import GATES, gate_is_approved, load_record
from gate_validators import validate_gate_artifacts
from project_paths import artifact_path, render_package_dir, renders_dir
from validate_storyboard import quality_warnings, validate


REQUIRED_STAGE_DIRS = (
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
)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def add(messages: list[str], level: str, text: str) -> None:
    messages.append(f"{level}: {text}")


def check_stage_dirs(project_dir: Path, messages: list[str]) -> None:
    for dirname in REQUIRED_STAGE_DIRS:
        path = project_dir / dirname
        if not path.is_dir():
            add(messages, "ERROR", f"Missing stage directory: {dirname}/")


def check_storyboard(project_dir: Path, messages: list[str], require_refs: bool) -> None:
    storyboard_path = artifact_path(project_dir, "storyboard.json")
    if not storyboard_path.exists():
        add(messages, "WARNING", "No editable storyboard found at 05_storyboard/storyboard.json")
        return
    try:
        storyboard = load_json(storyboard_path)
    except json.JSONDecodeError as exc:
        add(messages, "ERROR", f"Storyboard JSON is invalid: {exc}")
        return
    for error in validate(storyboard, require_character_refs=require_refs):
        add(messages, "ERROR", error)
    for warning in quality_warnings(storyboard):
        add(messages, "WARNING", warning)


def check_gates(project_dir: Path, messages: list[str]) -> None:
    for gate_id in GATES:
        record = load_record(project_dir, gate_id)
        status = str(record.get("status") or "pending")
        if status == "stale":
            add(messages, "ERROR", f"Gate is stale: {gate_id}")
        elif not gate_is_approved(project_dir, gate_id):
            add(messages, "WARNING", f"Gate is not approved: {gate_id} ({status})")
        if gate_is_approved(project_dir, gate_id):
            artifact_errors = validate_gate_artifacts(project_dir, gate_id)
            for error in artifact_errors:
                add(messages, "ERROR", f"Approved gate {gate_id} no longer validates: {error}")


def check_render_package(project_dir: Path, messages: list[str]) -> None:
    package_dir = render_package_dir(project_dir)
    locked_storyboard = package_dir / "storyboard.locked.json"
    approval = package_dir / "storyboard_approval.json"
    manifest = package_dir / "render_manifest.json"
    if not package_dir.exists():
        add(messages, "WARNING", "No render package found at 06_production/render_package/")
        return
    for path in (locked_storyboard, approval, manifest):
        if not path.exists():
            add(messages, "ERROR", f"Render package missing {path.name}")
    marker = package_dir / "UNAPPROVED_EXPERIMENT.json"
    if marker.exists():
        add(messages, "WARNING", f"Render package is marked experimental: {marker}")
    if approval.exists():
        try:
            approval_data = load_json(approval)
        except json.JSONDecodeError as exc:
            add(messages, "ERROR", f"storyboard_approval.json is invalid: {exc}")
            return
        if approval_data.get("approved") is not True:
            add(messages, "ERROR", "Render package storyboard_approval.json is not approved for production")
        if approval_data.get("experimental"):
            add(messages, "WARNING", "Render package approval is experimental")


def check_renders(project_dir: Path, messages: list[str]) -> None:
    render_dir = renders_dir(project_dir)
    marker = render_dir / "UNAPPROVED_EXPERIMENT.json"
    if marker.exists():
        add(messages, "WARNING", f"Render output is marked experimental: {marker}")
    results = artifact_path(project_dir, "render_results.json")
    if results.exists():
        try:
            results_data = load_json(results)
        except json.JSONDecodeError as exc:
            add(messages, "ERROR", f"render_results.json is invalid: {exc}")
            return
        if isinstance(results_data, list):
            failed = [
                result
                for result in results_data
                if isinstance(result, dict) and str(result.get("status") or "").lower() in {"failed", "error", "missing"}
            ]
            for result in failed[:10]:
                add(messages, "ERROR", f"Render failed or missing: {result.get('panel_id', 'unknown_panel')}")
    if artifact_path(project_dir, "render_qa.json").exists():
        for error in validate_gate_artifacts(project_dir, "render_qa"):
            add(messages, "ERROR", f"Render QA validation: {error}")


def check_pages(project_dir: Path, messages: list[str]) -> None:
    marker = project_dir / "08_pages" / "UNAPPROVED_EXPERIMENT.json"
    if marker.exists():
        add(messages, "WARNING", f"Page output is marked experimental: {marker}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("--require-character-refs", action="store_true")
    parser.add_argument("--strict", action="store_true", help="Return nonzero when warnings are present")
    args = parser.parse_args()

    project_dir = args.project_dir.resolve()
    messages: list[str] = []
    if not project_dir.exists():
        print(f"ERROR: Project directory does not exist: {project_dir}")
        return 1
    check_stage_dirs(project_dir, messages)
    check_storyboard(project_dir, messages, args.require_character_refs)
    check_gates(project_dir, messages)
    check_render_package(project_dir, messages)
    check_renders(project_dir, messages)
    check_pages(project_dir, messages)

    if messages:
        print("\n".join(messages))
    else:
        print(f"OK: {project_dir} looks production-ready")
    has_errors = any(message.startswith("ERROR:") for message in messages)
    has_warnings = any(message.startswith("WARNING:") for message in messages)
    return 1 if has_errors or (args.strict and has_warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
