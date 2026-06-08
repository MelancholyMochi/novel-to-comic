"""Artifact validators for novel-to-comic approval gates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from project_paths import find_artifact


RENDER_QA_REQUIRED_CHECKS = (
    "style_pass",
    "identity_pass",
    "anchor_pass",
    "lettering_pass",
    "panel_meaning_pass",
)


def load_json_artifact(project_dir: Path, name: str, errors: list[str]) -> Any:
    path = find_artifact(project_dir, name)
    if not path.exists():
        errors.append(f"Missing required artifact: {path}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {path}: {exc}")
        return None


def require_file_text(project_dir: Path, name: str, errors: list[str]) -> str:
    path = find_artifact(project_dir, name)
    if not path.exists():
        errors.append(f"Missing required artifact: {path}")
        return ""
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        errors.append(f"Artifact is empty: {path}")
    return text


def require_non_empty(value: Any, label: str, errors: list[str]) -> None:
    if value is None:
        errors.append(f"{label} is missing")
    elif isinstance(value, str) and not value.strip():
        errors.append(f"{label} is empty")
    elif isinstance(value, (list, dict)) and not value:
        errors.append(f"{label} is empty")


def external_ref(value: str) -> bool:
    return value.startswith(("http://", "https://", "data:", "manual://")) or "://" in value


def resolve_project_path(project_dir: Path, value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    candidates = [
        project_dir / value,
        project_dir / "07_renders" / value,
    ]
    return next((candidate for candidate in candidates if candidate.exists()), candidates[0])


def normalized_existing_path(project_dir: Path, value: Any) -> str:
    text = str(value or "").strip()
    if not text or external_ref(text):
        return text
    return str(resolve_project_path(project_dir, text).resolve())


def validate_image_file(project_dir: Path, image_ref: Any, label: str, errors: list[str]) -> None:
    image_text = str(image_ref or "").strip()
    if not image_text:
        errors.append(f"{label}.image is missing")
        return
    if external_ref(image_text):
        errors.append(f"{label}.image must be a local image file for automatic QA, got {image_text}")
        return
    path = resolve_project_path(project_dir, image_text)
    if not path.exists():
        errors.append(f"{label}.image does not exist: {path}")
        return
    if not path.is_file():
        errors.append(f"{label}.image is not a file: {path}")
        return
    if path.stat().st_size <= 0:
        errors.append(f"{label}.image is empty: {path}")
        return
    try:
        from PIL import Image, ImageStat

        with Image.open(path) as image:
            width, height = image.size
            if width < 64 or height < 64:
                errors.append(f"{label}.image is too small for QA: {path} ({width}x{height})")
            thumb = image.convert("RGBA").resize((32, 32))
            stat = ImageStat.Stat(thumb)
            if max(stat.stddev) < 1.0:
                errors.append(f"{label}.image appears blank or near-uniform: {path}")
    except Exception as exc:  # pragma: no cover - depends on optional image codecs
        errors.append(f"{label}.image could not be inspected: {path} ({exc})")


def render_result_map(results: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(results, list):
        return {}
    mapped: dict[str, dict[str, Any]] = {}
    for result in results:
        if not isinstance(result, dict):
            continue
        panel_id = str(result.get("panel_id") or "").strip()
        if panel_id:
            mapped[panel_id] = result
    return mapped


def text_has_body(text: str) -> bool:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return any(not line.startswith("#") for line in lines)


def storyboard_pages(storyboard: Any) -> list[dict[str, Any]]:
    if not isinstance(storyboard, dict):
        return []
    return [page for page in storyboard.get("pages", []) if isinstance(page, dict)]


def storyboard_panels(storyboard: Any) -> list[dict[str, Any]]:
    panels: list[dict[str, Any]] = []
    for page in storyboard_pages(storyboard):
        panels.extend(panel for panel in page.get("panels", []) if isinstance(panel, dict))
    return panels


def validate_style_sample_artifacts(project_dir: Path) -> list[str]:
    errors: list[str] = []
    brief = load_json_artifact(project_dir, "project_brief.json", errors)
    style = load_json_artifact(project_dir, "style_brief.json", errors)
    samples = load_json_artifact(project_dir, "style_samples.json", errors)
    prompts = require_file_text(project_dir, "style_prompts.md", errors)

    if isinstance(brief, dict):
        for key in ("title", "format", "sample_scope", "render_backend"):
            require_non_empty(brief.get(key), f"project_brief.{key}", errors)
    if isinstance(style, dict):
        contract = style.get("style_contract")
        if not isinstance(contract, dict):
            errors.append("style_brief.style_contract must define the approved visual contract")
        else:
            for key in ("medium", "line", "shading", "palette", "composition", "negative_style"):
                require_non_empty(contract.get(key), f"style_brief.style_contract.{key}", errors)
    if isinstance(samples, dict):
        sample_items = samples.get("samples", [])
        if not isinstance(sample_items, list) or len(sample_items) < 2:
            errors.append("style_samples.samples must contain at least 2 sample entries")
        else:
            for index, sample in enumerate(sample_items, start=1):
                if not isinstance(sample, dict):
                    errors.append(f"style_samples.samples[{index}] must be an object")
                    continue
                require_non_empty(sample.get("purpose"), f"style_samples.samples[{index}].purpose", errors)
                if not sample.get("prompt") and not sample.get("image"):
                    errors.append(f"style_samples.samples[{index}] must include a prompt or image")
    if prompts and not text_has_body(prompts):
        errors.append("style_prompts.md must include reusable style prompt text")
    return errors


def validate_character_design_artifacts(project_dir: Path) -> list[str]:
    errors: list[str] = []
    characters = load_json_artifact(project_dir, "characters.json", errors)
    prompts = require_file_text(project_dir, "character_prompts.md", errors)
    if isinstance(characters, list):
        if not characters:
            errors.append("characters.json must contain at least one character")
        for index, character in enumerate(characters, start=1):
            if not isinstance(character, dict):
                errors.append(f"characters[{index}] must be an object")
                continue
            require_non_empty(character.get("id"), f"characters[{index}].id", errors)
            require_non_empty(character.get("name"), f"characters[{index}].name", errors)
            anchors = character.get("visual_anchors")
            if isinstance(anchors, dict):
                if not any(anchors.get(key) for key in ("face", "hair", "body", "costume")):
                    errors.append(f"characters[{index}].visual_anchors must include face, hair, body, or costume")
            elif not character.get("prompt_anchor"):
                errors.append(f"characters[{index}] must include visual_anchors or prompt_anchor")
    elif characters is not None:
        errors.append("characters.json must be a list")
    if prompts and not text_has_body(prompts):
        errors.append("character_prompts.md must include character prompt anchors or reference prompts")
    return errors


def validate_anchor_assets_artifacts(project_dir: Path) -> list[str]:
    errors: list[str] = []
    anchors = load_json_artifact(project_dir, "anchor_bible.json", errors)
    prompts = require_file_text(project_dir, "anchor_prompts.md", errors)
    if isinstance(anchors, dict):
        props = anchors.get("props", [])
        motifs = anchors.get("motifs", [])
        locations = anchors.get("locations", [])
        scene_anchors = anchors.get("scene_anchors", [])
        if not any(isinstance(items, list) and items for items in (props, motifs, locations, scene_anchors)):
            errors.append("anchor_bible must contain at least one prop, motif, location, or scene anchor")
        for collection_name, items in (("props", props), ("motifs", motifs), ("locations", locations), ("scene_anchors", scene_anchors)):
            if items and not isinstance(items, list):
                errors.append(f"anchor_bible.{collection_name} must be a list")
                continue
            for index, item in enumerate(items if isinstance(items, list) else [], start=1):
                if not isinstance(item, dict):
                    errors.append(f"anchor_bible.{collection_name}[{index}] must be an object")
                    continue
                require_non_empty(item.get("id") or item.get("name"), f"anchor_bible.{collection_name}[{index}].id_or_name", errors)
    elif anchors is not None:
        errors.append("anchor_bible.json must be an object")
    if prompts and not text_has_body(prompts):
        errors.append("anchor_prompts.md must include anchor prompt text")
    return errors


def validate_page_plan_artifacts(project_dir: Path) -> list[str]:
    errors: list[str] = []
    page_plan = load_json_artifact(project_dir, "page_plan.json", errors)
    director = require_file_text(project_dir, "director_draft.md", errors)
    if isinstance(page_plan, dict):
        pages = page_plan.get("pages", [])
        if not isinstance(pages, list) or not pages:
            errors.append("page_plan.pages must contain at least one page")
        else:
            for index, page in enumerate(pages, start=1):
                if not isinstance(page, dict):
                    errors.append(f"page_plan.pages[{index}] must be an object")
                    continue
                require_non_empty(page.get("page_id"), f"page_plan.pages[{index}].page_id", errors)
                require_non_empty(page.get("purpose"), f"page_plan.pages[{index}].purpose", errors)
    elif page_plan is not None:
        errors.append("page_plan.json must be an object")
    if director and not text_has_body(director):
        errors.append("director_draft.md must include page or panel direction notes")
    return errors


def validate_storyboard_prompt_artifacts(project_dir: Path) -> list[str]:
    errors: list[str] = []
    storyboard = load_json_artifact(project_dir, "storyboard.json", errors)
    prompts = require_file_text(project_dir, "prompts.md", errors)
    review = require_file_text(project_dir, "review.md", errors)
    panels = storyboard_panels(storyboard)
    if not panels:
        errors.append("storyboard.pages must contain at least one panel")
    for panel in panels:
        panel_id = panel.get("panel_id", "unknown_panel")
        require_non_empty(panel.get("content_prompt") or panel.get("prompt"), f"panel {panel_id}.content_prompt_or_prompt", errors)
        require_non_empty(panel.get("negative_prompt"), f"panel {panel_id}.negative_prompt", errors)
        require_non_empty(panel.get("panel_director"), f"panel {panel_id}.panel_director", errors)
    for page in storyboard_pages(storyboard):
        page_id = page.get("page_id", "unknown_page")
        require_non_empty(page.get("page_director"), f"page {page_id}.page_director", errors)
    if prompts and not text_has_body(prompts):
        errors.append("prompts.md must include panel prompt text")
    if review and "draft" in review.lower() and "approved" not in review.lower():
        errors.append("review.md still appears to be draft; record resolved review status before approval")
    return errors


def validate_render_qa_artifacts(project_dir: Path) -> list[str]:
    errors: list[str] = []
    qa = load_json_artifact(project_dir, "render_qa.json", errors)
    results = load_json_artifact(project_dir, "render_results.json", errors)
    results_by_panel = render_result_map(results)
    if isinstance(qa, dict):
        accepted = qa.get("accepted_panels", [])
        rejected = qa.get("rejected_panels", [])
        missing = qa.get("missing_panels", [])
        if not any(isinstance(items, list) and items for items in (accepted, rejected, missing)):
            errors.append("render_qa must record accepted_panels, rejected_panels, or missing_panels")
        for collection_name, items in (("rejected_panels", rejected), ("missing_panels", missing)):
            if items and not isinstance(items, list):
                errors.append(f"render_qa.{collection_name} must be a list")
        if isinstance(accepted, list):
            for index, panel in enumerate(accepted, start=1):
                label = f"render_qa.accepted_panels[{index}]"
                if not isinstance(panel, dict):
                    errors.append(f"{label} must be an object")
                    continue
                panel_id = str(panel.get("panel_id") or "").strip()
                require_non_empty(panel_id, f"{label}.panel_id", errors)
                validate_image_file(project_dir, panel.get("image") or panel.get("path") or panel.get("output_path"), label, errors)
                if isinstance(results, list) and panel_id:
                    result = results_by_panel.get(panel_id)
                    if result is None:
                        errors.append(f"{label}.panel_id has no matching render_results entry: {panel_id}")
                    else:
                        status = str(result.get("status") or "").lower()
                        if status in {"failed", "error", "missing"}:
                            errors.append(f"{label}.panel_id points to failed render result: {panel_id} ({status})")
                        accepted_image = panel.get("image") or panel.get("path") or panel.get("output_path")
                        result_image = result.get("output_path") or result.get("image") or result.get("path")
                        if normalized_existing_path(project_dir, accepted_image) != normalized_existing_path(project_dir, result_image):
                            errors.append(f"{label}.image must match render_results output_path for {panel_id}")
                checks = panel.get("checks")
                if not isinstance(checks, dict):
                    errors.append(f"{label}.checks must record QA booleans")
                    continue
                for check in RENDER_QA_REQUIRED_CHECKS:
                    if checks.get(check) is not True:
                        errors.append(f"{label}.checks.{check} must be true")
        elif accepted:
            errors.append("render_qa.accepted_panels must be a list")
    elif qa is not None:
        errors.append("render_qa.json must be an object")
    if isinstance(results, list):
        if not results:
            errors.append("render_results.json must contain at least one result")
        for index, result in enumerate(results, start=1):
            if not isinstance(result, dict):
                errors.append(f"render_results[{index}] must be an object")
                continue
            status = str(result.get("status") or "").lower()
            if status in {"failed", "error", "missing"}:
                errors.append(f"render_results[{index}] failed or missing: {result.get('panel_id', 'unknown_panel')} ({status})")
    elif results is not None:
        errors.append("render_results.json must be a list")
    return errors


def validate_final_page_artifacts(project_dir: Path) -> list[str]:
    errors: list[str] = []
    pages_dir = project_dir / "08_pages"
    if not pages_dir.exists():
        errors.append(f"Missing pages directory: {pages_dir}")
        return errors
    outputs = [path for path in pages_dir.iterdir() if path.is_file() and path.suffix.lower() in {".png", ".pdf", ".cbz"}]
    if not outputs:
        errors.append("08_pages must contain at least one PNG, PDF, or CBZ output")
    for path in outputs:
        if path.stat().st_size <= 0:
            errors.append(f"Final page output is empty: {path}")
    return errors


GATE_VALIDATORS = {
    "style_sample": validate_style_sample_artifacts,
    "character_design": validate_character_design_artifacts,
    "anchor_assets": validate_anchor_assets_artifacts,
    "page_plan": validate_page_plan_artifacts,
    "storyboard_prompts": validate_storyboard_prompt_artifacts,
    "render_qa": validate_render_qa_artifacts,
    "final_page": validate_final_page_artifacts,
}


def validate_gate_artifacts(project_dir: Path, gate_id: str) -> list[str]:
    validator = GATE_VALIDATORS.get(gate_id)
    return validator(project_dir) if validator else []
