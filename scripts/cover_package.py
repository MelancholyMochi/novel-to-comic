#!/usr/bin/env python3
"""Initialize and validate cover-route artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from project_paths import artifact_path, find_artifact, write_project_index


VALID_FORMATS = {"manga_volume", "comic_issue", "webtoon_thumbnail", "novel_cover", "poster"}
VALID_RISKS = {"low", "medium", "high"}
VALID_SHOT_SIZES = {"close_up", "medium", "wide", "symbolic", "silhouette"}
VALID_ANGLES = {"eye_level", "low_angle", "high_angle", "dutch_angle"}
VALID_VIEWPOINTS = {"objective", "character_pov", "restricted"}
STYLE_PRESETS_PATH = Path(__file__).resolve().parents[1] / "assets" / "style_presets.json"


def write_if_missing(path: Path, text: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def cover_style_contract_text(style_preset: str) -> str:
    try:
        presets = json.loads(STYLE_PRESETS_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        presets = {}
    preset = presets.get(style_preset) if isinstance(presets, dict) else None
    contract = preset.get("style_contract") if isinstance(preset, dict) else None
    if not isinstance(contract, dict):
        return f"Style contract: fill approved structured style_contract for {style_preset}."
    labels = [
        ("medium", "Medium"),
        ("line", "Line"),
        ("shading", "Shading"),
        ("palette", "Palette"),
        ("composition", "Composition"),
    ]
    lines = [f"Style contract for {style_preset}:"]
    for key, label in labels:
        value = str(contract.get(key) or "").strip()
        if value:
            lines.append(f"{label}: {value}.")
    return "\n".join(lines)


def init_cover_package(
    project_dir: Path,
    title: str,
    cover_format: str,
    aspect_ratio: str,
    style_preset: str,
) -> list[Path]:
    created: list[Path] = []
    style_contract = cover_style_contract_text(style_preset)
    brief = f"""# {title} Cover Brief

## Project

- Title: {title}
- Format: {cover_format}
- Trim or aspect ratio: {aspect_ratio}
- Target audience:
- Style preset: {style_preset}
- Style contract: see `cover_prompts.md`

## Reader Promise

- Genre:
- Hook:
- Emotional tone:
- Central question:

## Central Subject

- Protagonist or symbolic subject:
- Core conflict:
- Setting and period:
- Motifs:

## Design Constraints

- Title safe area:
- Author credit area:
- Must avoid spoilers:
- Text-free art variant: yes
"""
    concepts = {
        "concepts": [],
        "recommended_concept_id": None,
        "character_design_status": "provisional_cover_design",
        "requires_identity_ref_followup": True,
    }
    prompts = f"""# {title} Cover Prompts

Add one prompt per approved concept. Keep cover art text-free; title and credits are added later.

## cover_a

Comic cover art, {cover_format}, {aspect_ratio}.
Main subject:
Composition: clear title-safe negative space and author-credit space.
Mood:
Setting/motif:
{style_contract}
Detail balance: rich controlled detail, clear focal hierarchy, readable at thumbnail size.
Production notes: text-free art variant.
Negative: generated text, watermark, logo, unreadable typography area, random extra characters.
"""
    files = {
        artifact_path(project_dir, "cover_brief.md"): brief,
        artifact_path(project_dir, "cover_concepts.json"): json.dumps(concepts, ensure_ascii=False, indent=2) + "\n",
        artifact_path(project_dir, "cover_prompts.md"): prompts,
    }
    for path, text in files.items():
        if write_if_missing(path, text):
            created.append(path)
    write_project_index(project_dir)
    return created


def require(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def warn(condition: bool, message: str, warnings: list[str]) -> None:
    if not condition:
        warnings.append(message)


def load_json(path: Path, errors: list[str]) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"Missing {path.name}")
        return {}
    except json.JSONDecodeError as exc:
        errors.append(f"{path.name} is invalid JSON: {exc}")
        return {}
    if not isinstance(data, dict):
        errors.append(f"{path.name} must contain a JSON object")
        return {}
    return data


def validate_concepts(project_dir: Path, errors: list[str], warnings: list[str]) -> None:
    data = load_json(find_artifact(project_dir, "cover_concepts.json"), errors)
    if not data:
        return
    concepts = data.get("concepts")
    require(isinstance(concepts, list), "cover_concepts.json must contain a concepts list", errors)
    if not isinstance(concepts, list):
        return
    warn(len(concepts) >= 2, "Cover route should propose at least 2 concepts before rendering", warnings)
    warn(len(concepts) <= 4, "Cover route usually works best with 2-4 concepts", warnings)

    seen_ids: set[str] = set()
    for index, concept in enumerate(concepts, start=1):
        prefix = f"concepts[{index}]"
        if not isinstance(concept, dict):
            errors.append(f"{prefix} must be an object")
            continue
        concept_id = str(concept.get("concept_id", "")).strip()
        require(bool(concept_id), f"{prefix} missing concept_id", errors)
        if concept_id:
            require(concept_id not in seen_ids, f"Duplicate concept_id: {concept_id}", errors)
            seen_ids.add(concept_id)
        for key in (
            "name",
            "reader_promise",
            "composition",
            "color_or_value_plan",
            "motif",
            "typography_area",
            "reason_to_choose",
            "reason_to_reject",
        ):
            require(bool(str(concept.get(key, "")).strip()), f"{prefix} missing {key}", errors)
        hierarchy = concept.get("subject_hierarchy")
        require(isinstance(hierarchy, list) and bool(hierarchy), f"{prefix} subject_hierarchy must be a non-empty list", errors)
        camera = concept.get("camera")
        require(isinstance(camera, dict), f"{prefix} camera must be an object", errors)
        if isinstance(camera, dict):
            require(camera.get("shot_size") in VALID_SHOT_SIZES, f"{prefix} camera.shot_size is invalid", errors)
            require(camera.get("angle") in VALID_ANGLES, f"{prefix} camera.angle is invalid", errors)
            require(camera.get("viewpoint") in VALID_VIEWPOINTS, f"{prefix} camera.viewpoint is invalid", errors)
        for key in ("spoiler_risk", "production_risk"):
            require(concept.get(key) in VALID_RISKS, f"{prefix} {key} must be low, medium, or high", errors)

    recommended = data.get("recommended_concept_id")
    if concepts:
        require(bool(recommended), "recommended_concept_id is required once concepts exist", errors)
        require(str(recommended) in seen_ids, "recommended_concept_id must match a concept_id", errors)

    status = str(data.get("character_design_status", "")).strip()
    if status == "provisional_cover_design":
        warn(
            data.get("requires_identity_ref_followup") is True,
            "Provisional cover designs should require identity-ref follow-up",
            warnings,
        )


def validate_prompts(project_dir: Path, errors: list[str], warnings: list[str], strict_prompts: bool) -> None:
    prompts_path = find_artifact(project_dir, "cover_prompts.md")
    if not prompts_path.exists():
        warnings.append("Missing cover_prompts.md; write it after selecting a concept")
        return
    text = prompts_path.read_text(encoding="utf-8").lower()
    required_terms = ["no generated text", "no watermark"]
    for term in required_terms:
        has_term = term in text or term.replace("no ", "") in text
        if strict_prompts:
            require(has_term, f"cover_prompts.md should include '{term}'", errors)
        else:
            warn(has_term, f"cover_prompts.md should include '{term}'", warnings)
    warn("title-safe" in text or "title safe" in text, "Cover prompt should reserve a title-safe area", warnings)
    warn("text-free" in text or "text free" in text, "Cover prompt should request a text-free art variant", warnings)


def validate_cover_package(project_dir: Path, strict_prompts: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    require(find_artifact(project_dir, "cover_brief.md").exists(), "Missing cover_brief.md", errors)
    validate_concepts(project_dir, errors, warnings)
    validate_prompts(project_dir, errors, warnings, strict_prompts)
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create cover route starter artifacts")
    init_parser.add_argument("project_dir", type=Path)
    init_parser.add_argument("--title", required=True)
    init_parser.add_argument("--format", default="manga_volume", choices=sorted(VALID_FORMATS))
    init_parser.add_argument("--aspect-ratio", default="2:3")
    init_parser.add_argument("--style-preset", default="horror_manga_bw")

    validate_parser = subparsers.add_parser("validate", help="Validate cover route artifacts")
    validate_parser.add_argument("project_dir", type=Path)
    validate_parser.add_argument("--strict-prompts", action="store_true")

    args = parser.parse_args()
    if args.command == "init":
        created = init_cover_package(args.project_dir, args.title, args.format, args.aspect_ratio, args.style_preset)
        if created:
            print("Created cover artifacts:")
            for path in created:
                print(f"- {path}")
        else:
            print("Cover artifacts already exist; no files overwritten.")
        return 0

    errors, warnings = validate_cover_package(args.project_dir, args.strict_prompts)
    for message in warnings:
        print(f"WARNING: {message}")
    if errors:
        for message in errors:
            print(f"ERROR: {message}")
        return 1
    print("Cover package looks valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
