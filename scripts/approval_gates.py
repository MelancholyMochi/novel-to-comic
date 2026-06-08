#!/usr/bin/env python3
"""Manage production approval gates for novel-to-comic projects."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from gate_validators import validate_gate_artifacts
from project_paths import artifact_path, ensure_stage_dirs, write_project_index


GATES: dict[str, dict[str, Any]] = {
    "style_sample": {
        "name": "Style Sample Approval",
        "approval_file": "style_approval.json",
        "review_targets": ["01_style/style_brief.json", "01_style/style_samples.json", "01_style/style_prompts.md"],
        "requires": [],
        "definition_of_done": [
            "project brief defines format, audience, tone, reading direction, and sample scope",
            "style brief records line language, value/color plan, texture, panel density, and anti-style-drift negatives",
            "2-4 style sample prompts cover character close-up, environment, action/emotion, and atmosphere when relevant",
            "rendered style sample images or manual sample jobs are reviewed",
            "approved style tokens are specific enough to reuse without naming a living artist",
        ],
        "frozen_fields": [
            "approved style preset or custom style tokens",
            "line/ink treatment",
            "palette or value system",
            "texture/material language",
            "panel density and page mood",
            "anti-drift negative prompt rules",
            "approved style sample image paths",
        ],
        "allowed_after_approval": [
            "backend parameter tuning that preserves the approved visual language",
            "additional style samples for edge cases",
            "minor wording cleanup that does not change style identity",
        ],
    },
    "character_design": {
        "name": "Character Design Approval",
        "approval_file": "character_approval.json",
        "review_targets": ["02_characters/characters.json", "02_characters/character_prompts.md"],
        "requires": ["style_sample"],
        "definition_of_done": [
            "each recurring character has a stable ID and prompt anchor",
            "identity prompts use the approved style tokens and explicit physical anchors",
            "front/three-quarter or equivalent identity images are generated or queued for generation",
            "approved character refs are single-subject or have a clear crop plan for render backends",
            "character differences are visible in silhouette, face, posture, costume, or signature detail",
        ],
        "frozen_fields": [
            "character IDs",
            "canonical names and roles",
            "face/hair/body/costume anchors",
            "signature props or costume details",
            "approved identity ref paths",
            "character prompt anchors and negative anchors",
        ],
        "allowed_after_approval": [
            "add expression or action refs that preserve locked identity",
            "crop approved sheets into render_refs",
            "add minor temporary state such as injuries or held objects",
        ],
    },
    "anchor_assets": {
        "name": "Anchor Asset Approval",
        "approval_file": "anchor_approval.json",
        "review_targets": ["03_anchors/anchor_bible.json", "03_anchors/anchor_prompts.md"],
        "requires": ["style_sample"],
        "definition_of_done": [
            "key props, motifs, recurring scenes, and location anchors are listed with stable IDs",
            "small or easily-misread props have scale anchors and negative prompts",
            "scene anchors identify persistent layout/light/furniture/background details",
            "anchor prompts use approved style tokens and avoid accidental new characters or symbols",
            "approved prop/location refs are generated, attached, or explicitly deferred for the sample scope",
        ],
        "frozen_fields": [
            "core prop and motif IDs",
            "prop scale and shape anchors",
            "recurring location IDs",
            "scene continuity anchors",
            "approved prop/location ref paths",
            "anchor prompt and negative prompt rules",
        ],
        "allowed_after_approval": [
            "add one-off background props",
            "add additional angles of approved objects or locations",
            "tune backend ref strength without changing anchor identity",
        ],
    },
    "page_plan": {
        "name": "Page Plan Approval",
        "approval_file": "page_plan_approval.json",
        "review_targets": ["04_page_plan/page_plan.json", "04_page_plan/director_draft.md", "04_page_plan/layout_samples.json"],
        "requires": ["style_sample", "character_design", "anchor_assets"],
        "definition_of_done": [
            "source beats are compressed into a page-level director plan",
            "each page has dramatic purpose, emotional curve, page-turn strategy, and rough panel budget",
            "rough layout samples or thumbnails show page density, dominant panel logic, and reading path",
            "page plan uses only approved style, character, prop, motif, and scene anchors or marks gaps",
            "review resolves blocking pacing, clarity, and page-turn issues before panel-level work",
        ],
        "frozen_fields": [
            "page count for the approved scope",
            "page IDs and page order",
            "page dramatic purpose",
            "page-turn strategy",
            "rough panel budget per page",
            "layout density and dominant read",
            "approved sample layout direction",
        ],
        "allowed_after_approval": [
            "minor panel count adjustment inside the approved page purpose",
            "layout refinement that preserves the approved rhythm",
            "page note wording cleanup",
        ],
    },
    "storyboard_prompts": {
        "name": "Storyboard And Prompt Approval",
        "approval_file": "storyboard_prompt_approval.json",
        "review_targets": ["05_storyboard/storyboard.json", "05_storyboard/prompts.md", "05_storyboard/review.md"],
        "requires": ["style_sample", "character_design", "anchor_assets", "page_plan"],
        "definition_of_done": [
            "each panel has primary read, action causality, camera, crop safety, and dialogue/caption intent",
            "each panel references approved characters, props, motifs, and scenes where needed",
            "prompts preserve approved page plan and do not invent new identities or anchors",
            "negative prompts block lettering, watermark, style drift, extra characters, and known prop mistakes",
            "blocking storyboard review issues are resolved before production rendering",
        ],
        "frozen_fields": [
            "panel IDs and reading order",
            "panel primary read and action",
            "camera choice and crop strategy",
            "dialogue/caption intent",
            "character/prop/location refs per panel",
            "prompt semantic content",
            "negative prompt guardrails",
        ],
        "allowed_after_approval": [
            "seed and backend parameter selection",
            "non-semantic prompt cleanup",
            "rerender/correction notes after render QA",
        ],
    },
    "render_qa": {
        "name": "Render QA Approval",
        "approval_file": "render_qa_approval.json",
        "review_targets": ["07_renders/render_results.json", "07_renders/render_qa.json"],
        "requires": ["storyboard_prompts"],
        "definition_of_done": [
            "2-3 calibration or key panels pass style, identity, prop scale, scene continuity, and no-lettering checks",
            "batch render results are reviewed for failed/missing panels",
            "render_qa.json records accepted panels, rejected panels, and rerender instructions",
            "accepted panels preserve approved style, character identity, anchors, and panel meaning",
            "blocking visual issues are resolved or explicitly deferred before page assembly",
        ],
        "frozen_fields": [
            "accepted panel image paths",
            "rejected/missing panel list",
            "rerender instructions",
            "approved calibration result",
            "render QA status per panel",
        ],
        "allowed_after_approval": [
            "rerender rejected panels after reopening render_qa",
            "assemble accepted panels into pages",
            "lettering and balloons outside generated panel art",
        ],
    },
    "final_page": {
        "name": "Final Page Approval",
        "approval_file": "page_approval.json",
        "review_targets": ["08_pages/"],
        "requires": ["render_qa"],
        "definition_of_done": [
            "pages are assembled in approved reading order with approved panel images",
            "dialogue balloons, captions, SFX, and signs are added outside generated art",
            "lettering placement, gutters, crops, page turns, and safe areas pass review",
            "final export target is present, such as page PNGs, PDF, or CBZ",
            "no blocking story, continuity, visual, or text issue remains",
        ],
        "frozen_fields": [
            "final page order",
            "panel placement and crop",
            "balloon and caption text",
            "lettering placement",
            "exported final files",
        ],
        "allowed_after_approval": [
            "archive packaging",
            "metadata updates",
            "reopen final_page for typo or export corrections",
        ],
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def approval_path(project_dir: Path, gate_id: str) -> Path:
    gate = GATES[gate_id]
    return artifact_path(project_dir, str(gate["approval_file"]))


def pending_record(gate_id: str) -> dict[str, Any]:
    gate = GATES[gate_id]
    return {
        "gate_id": gate_id,
        "gate_name": gate["name"],
        "status": "pending",
        "approved": False,
        "approved_by": None,
        "approved_at": None,
        "review_targets": gate["review_targets"],
        "requires": gate["requires"],
        "definition_of_done": gate["definition_of_done"],
        "definition_of_done_confirmed": False,
        "frozen_fields": gate["frozen_fields"],
        "allowed_after_approval": gate["allowed_after_approval"],
        "notes": "",
    }


def load_record(project_dir: Path, gate_id: str) -> dict[str, Any]:
    path = approval_path(project_dir, gate_id)
    if not path.exists():
        return pending_record(gate_id)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return pending_record(gate_id)
    record = pending_record(gate_id)
    record.update(data)
    return record


def write_record(project_dir: Path, gate_id: str, record: dict[str, Any]) -> Path:
    ensure_stage_dirs(project_dir)
    path = approval_path(project_dir, gate_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_project_index(project_dir)
    return path


def initialize_gate_files(project_dir: Path, overwrite: bool = False) -> list[Path]:
    written: list[Path] = []
    ensure_stage_dirs(project_dir)
    for gate_id in GATES:
        path = approval_path(project_dir, gate_id)
        if path.exists() and not overwrite:
            continue
        write_record(project_dir, gate_id, pending_record(gate_id))
        written.append(path)
    write_project_index(project_dir)
    return written


def gate_is_approved(project_dir: Path, gate_id: str) -> bool:
    record = load_record(project_dir, gate_id)
    return bool(record.get("approved")) and str(record.get("status")) == "approved"


def unapproved_gates(project_dir: Path, gate_ids: list[str] | tuple[str, ...]) -> list[str]:
    return [gate_id for gate_id in gate_ids if not gate_is_approved(project_dir, gate_id)]


def missing_prerequisites(project_dir: Path, gate_id: str) -> list[str]:
    return [required for required in GATES[gate_id]["requires"] if not gate_is_approved(project_dir, required)]


def downstream_gates(gate_id: str) -> list[str]:
    downstream: list[str] = []
    seen: set[str] = set()
    frontier = [gate_id]
    while frontier:
        current = frontier.pop(0)
        for candidate, gate in GATES.items():
            if candidate in seen or current not in gate["requires"]:
                continue
            seen.add(candidate)
            downstream.append(candidate)
            frontier.append(candidate)
    return downstream


def approve_gate(
    project_dir: Path,
    gate_id: str,
    approved_by: str,
    notes: str,
    confirm_dod: bool,
    allow_missing_prereqs: bool,
    allow_invalid_artifacts: bool,
) -> Path:
    if not confirm_dod:
        raise SystemExit("Approval requires --confirm-dod so the approver explicitly accepts the gate checklist.")
    missing = missing_prerequisites(project_dir, gate_id)
    if missing and not allow_missing_prereqs:
        raise SystemExit(f"Missing prerequisite approvals for {gate_id}: {', '.join(missing)}")
    artifact_errors = validate_gate_artifacts(project_dir, gate_id)
    if artifact_errors and not allow_invalid_artifacts:
        message = "\n".join(f"- {error}" for error in artifact_errors)
        raise SystemExit(f"Gate artifact validation failed for {gate_id}:\n{message}")
    record = load_record(project_dir, gate_id)
    record.update(
        {
            "status": "approved",
            "approved": True,
            "approved_by": approved_by,
            "approved_at": utc_now(),
            "definition_of_done_confirmed": True,
            "notes": notes,
            "missing_prerequisites_allowed": missing if missing else [],
            "artifact_validation": {
                "status": "bypassed" if artifact_errors else "passed",
                "errors_allowed": artifact_errors,
            },
        }
    )
    return write_record(project_dir, gate_id, record)


def reopen_gate(project_dir: Path, gate_id: str, reopened_by: str, reason: str) -> tuple[Path, list[Path]]:
    record = load_record(project_dir, gate_id)
    record.update(
        {
            "status": "reopened",
            "approved": False,
            "reopened_by": reopened_by,
            "reopened_at": utc_now(),
            "reopen_reason": reason,
        }
    )
    reopened_path = write_record(project_dir, gate_id, record)
    stale_paths: list[Path] = []
    for downstream_gate_id in downstream_gates(gate_id):
        downstream_record = load_record(project_dir, downstream_gate_id)
        if not downstream_record.get("approved"):
            continue
        downstream_record.update(
            {
                "status": "stale",
                "approved": False,
                "stale_because": gate_id,
                "stale_at": utc_now(),
                "stale_reason": reason,
            }
        )
        stale_paths.append(write_record(project_dir, downstream_gate_id, downstream_record))
    return reopened_path, stale_paths


def status_lines(project_dir: Path) -> list[str]:
    lines: list[str] = []
    for gate_id in GATES:
        record = load_record(project_dir, gate_id)
        status = record.get("status", "pending")
        approver = record.get("approved_by") or "-"
        path = approval_path(project_dir, gate_id)
        try:
            rel_path = path.relative_to(project_dir)
        except ValueError:
            rel_path = path
        lines.append(f"{gate_id}: {status} by {approver} ({rel_path})")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create pending approval files")
    init_parser.add_argument("project_dir", type=Path)
    init_parser.add_argument("--overwrite", action="store_true")

    status_parser = subparsers.add_parser("status", help="Print approval gate status")
    status_parser.add_argument("project_dir", type=Path)

    approve_parser = subparsers.add_parser("approve", help="Approve a gate")
    approve_parser.add_argument("project_dir", type=Path)
    approve_parser.add_argument("gate_id", choices=sorted(GATES))
    approve_parser.add_argument("--approved-by", required=True)
    approve_parser.add_argument("--notes", default="")
    approve_parser.add_argument("--confirm-dod", action="store_true")
    approve_parser.add_argument("--allow-missing-prereqs", action="store_true")
    approve_parser.add_argument(
        "--allow-invalid-artifacts",
        action="store_true",
        help="Approve even when gate artifact validation fails; use only for deliberate experiments",
    )

    reopen_parser = subparsers.add_parser("reopen", help="Reopen an approved gate for changes")
    reopen_parser.add_argument("project_dir", type=Path)
    reopen_parser.add_argument("gate_id", choices=sorted(GATES))
    reopen_parser.add_argument("--reopened-by", required=True)
    reopen_parser.add_argument("--reason", required=True)

    args = parser.parse_args()
    if args.command == "init":
        written = initialize_gate_files(args.project_dir, overwrite=args.overwrite)
        if written:
            for path in written:
                print(f"Wrote {path}")
        else:
            print("Approval gate files already exist.")
        return 0
    if args.command == "status":
        print("\n".join(status_lines(args.project_dir)))
        return 0
    if args.command == "approve":
        path = approve_gate(
            args.project_dir,
            args.gate_id,
            args.approved_by,
            args.notes,
            args.confirm_dod,
            args.allow_missing_prereqs,
            args.allow_invalid_artifacts,
        )
        print(f"Approved {args.gate_id}: {path}")
        return 0
    if args.command == "reopen":
        path, stale_paths = reopen_gate(args.project_dir, args.gate_id, args.reopened_by, args.reason)
        print(f"Reopened {args.gate_id}: {path}")
        for stale_path in stale_paths:
            print(f"Marked stale: {stale_path}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
