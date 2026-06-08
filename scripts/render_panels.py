#!/usr/bin/env python3
"""Render panel jobs from a storyboard through a pluggable image backend."""

from __future__ import annotations

import argparse
import base64
import concurrent.futures
import hashlib
import json
import mimetypes
import os
import shutil
import time
import uuid
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from approval_gates import gate_is_approved


DEFAULT_TEXT_NEGATIVE_PROMPT = (
    "no text, no letters, no captions, no speech bubbles, no sound effects, "
    "no signs, no watermark"
)
MAX_UNAPPROVED_REAL_RENDER_JOBS = 3
STYLE_PRESETS_PATH = Path(__file__).resolve().parents[1] / "assets" / "style_presets.json"


def canonical_json(data: dict[str, Any]) -> bytes:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def storyboard_sha256(data: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(data)).hexdigest()


def ref_image_path(ref_image: Any) -> str:
    if isinstance(ref_image, str):
        return ref_image
    if not isinstance(ref_image, dict):
        return ""
    for key in ("reference_image", "path", "image", "url"):
        value = ref_image.get(key)
        if value:
            return str(value)
    return ""


def append_unique_csv(parts: list[str]) -> str:
    seen: set[str] = set()
    tokens: list[str] = []
    for part in parts:
        for token in str(part).split(","):
            cleaned = token.strip()
            key = cleaned.lower()
            if cleaned and key not in seen:
                seen.add(key)
                tokens.append(cleaned)
    return ", ".join(tokens)


def load_style_presets() -> dict[str, Any]:
    if not STYLE_PRESETS_PATH.exists():
        return {}
    try:
        presets = json.loads(STYLE_PRESETS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return presets if isinstance(presets, dict) else {}


def text_contains(haystack: str, needle: str) -> bool:
    return needle.strip().casefold() in haystack.casefold()


def append_unique_lines(parts: list[str]) -> str:
    seen: set[str] = set()
    lines: list[str] = []
    for part in parts:
        cleaned = str(part or "").strip()
        key = cleaned.casefold()
        if cleaned and key not in seen:
            seen.add(key)
            lines.append(cleaned)
    return "\n".join(lines)


def append_unique_value(values: list[str], value: str) -> None:
    cleaned = str(value or "").strip()
    if cleaned and cleaned.casefold() not in {item.casefold() for item in values}:
        values.append(cleaned)


def storyboard_style_ids(storyboard: dict[str, Any], panel: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    project = storyboard.get("project")
    if isinstance(project, dict):
        style_bible_id = str(project.get("style_bible_id") or "").strip()
        if style_bible_id:
            ids.append(style_bible_id)
    for anchor in panel.get("style_anchors", []) or []:
        anchor_text = str(anchor or "").strip()
        if anchor_text:
            ids.append(anchor_text)
    return ids


def storyboard_global_style(storyboard: dict[str, Any]) -> dict[str, Any]:
    style = storyboard.get("global_style")
    return style if isinstance(style, dict) else {}


def panel_content_prompt(panel: dict[str, Any]) -> str:
    for key in ("content_prompt", "prompt"):
        value = str(panel.get(key) or "").strip()
        if value:
            return value
    return ""


def panel_style_prompt(panel: dict[str, Any]) -> str:
    return str(panel.get("style_prompt") or "").strip()


def brief_style_value(value: Any, *, max_clauses: int = 3, max_words: int = 16) -> str:
    text = str(value or "").strip().strip(".")
    if not text:
        return ""
    clauses = [part.strip().strip(".") for part in text.replace(";", ",").split(",") if part.strip()]
    if clauses:
        text = ", ".join(clauses[:max_clauses])
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]).rstrip(",")


def style_contract_prompt(style: dict[str, Any]) -> str:
    contract = style.get("style_contract")
    if not isinstance(contract, dict):
        return str(style.get("prompt_anchor") or "").strip()
    display_name = str(style.get("display_name") or "").strip()
    raw_medium = str(contract.get("medium") or "").strip()
    medium = raw_medium
    if display_name and (not medium or medium in {"manga_page", "western_comic", "webtoon", "storyboard"}):
        medium = f"{display_name} ({medium})" if medium else display_name
    values = {
        "medium": brief_style_value(medium, max_clauses=1, max_words=8),
        "line": brief_style_value(contract.get("line")),
        "shading": brief_style_value(contract.get("shading")),
        "palette": brief_style_value(contract.get("palette")),
        "composition": brief_style_value(contract.get("composition")),
    }
    labels = [
        ("medium", "Medium"),
        ("line", "Line"),
        ("shading", "Shading"),
        ("palette", "Palette"),
        ("composition", "Composition"),
    ]
    parts = ["Brief style contract:"]
    for key, label in labels:
        value = values[key]
        if value:
            parts.append(f"{label}: {value}.")
    if len(parts) == 1:
        return str(style.get("prompt_anchor") or "").strip()
    return "\n".join(parts).strip()


def style_contract_negative(style: dict[str, Any]) -> str:
    contract = style.get("style_contract")
    if isinstance(contract, dict) and contract.get("negative_style"):
        negative = str(contract.get("negative_style") or "").strip()
        parts = [part.strip() for part in negative.split(",") if part.strip()]
        compact: list[str] = []
        for part in parts:
            lowered = part.lower()
            if part not in compact and len(compact) < 6:
                compact.append(part)
            if lowered in {"generated text", "watermark"} and part not in compact:
                compact.append(part)
        for required in ("generated text", "watermark"):
            if required in negative.lower() and required not in {part.lower() for part in compact}:
                compact.append(required)
        return ", ".join(compact)
    return str(style.get("negative_prompt") or "").strip()


def resolved_style_controls(
    storyboard: dict[str, Any],
    panel: dict[str, Any],
    presets: dict[str, Any],
) -> tuple[str, str, list[str]]:
    positive_parts: list[str] = []
    negative_parts: list[str] = []
    resolved_anchors: list[str] = []

    global_style = storyboard_global_style(storyboard)
    if global_style:
        contract_prompt = style_contract_prompt(global_style)
        negative_prompt = style_contract_negative(global_style)
        if contract_prompt:
            append_unique_value(positive_parts, contract_prompt)
            append_unique_value(resolved_anchors, contract_prompt)
        if negative_prompt:
            negative_parts.append(negative_prompt)

    for style_id in storyboard_style_ids(storyboard, panel):
        preset = presets.get(style_id)
        if isinstance(preset, dict):
            contract_prompt = style_contract_prompt(preset)
            negative_prompt = style_contract_negative(preset)
            if contract_prompt:
                append_unique_value(positive_parts, contract_prompt)
                append_unique_value(resolved_anchors, contract_prompt)
            if negative_prompt:
                negative_parts.append(negative_prompt)
        elif "," in style_id or " " in style_id:
            append_unique_value(positive_parts, style_id)
            append_unique_value(resolved_anchors, style_id)

    panel_style = panel_style_prompt(panel)
    if panel_style:
        append_unique_value(positive_parts, panel_style)
        append_unique_value(resolved_anchors, panel_style)

    return append_unique_lines(positive_parts), append_unique_csv(negative_parts), resolved_anchors


def default_negative_prompt(value: Any, style_negative_prompt: str = "") -> str:
    return append_unique_csv([str(value or ""), style_negative_prompt, DEFAULT_TEXT_NEGATIVE_PROMPT])


def default_render_prompt(value: Any, style_prompt: str = "") -> str:
    prompt = str(value or "").strip()
    if style_prompt and not text_contains(prompt, style_prompt):
        prompt = append_unique_lines([style_prompt, prompt])
    if "no text" in prompt.lower() and "no watermark" in prompt.lower():
        return prompt
    return (
        f"{prompt}\n"
        "Render clean artwork only: no text, no letters, no captions, no speech bubbles, "
        "no sound effects, no signs, no watermark."
    ).strip()


def normalized_ref(ref: Any, kind: str) -> dict[str, Any]:
    if isinstance(ref, str):
        return {"reference_image": ref, "kind": kind}
    if isinstance(ref, dict):
        copy = dict(ref)
        copy.setdefault("kind", kind)
        path = ref_image_path(copy)
        if path:
            copy["reference_image"] = path
        return copy
    return {"kind": kind}


def panel_subject_ids(panel: dict[str, Any], keys: tuple[str, ...]) -> set[str]:
    values: set[str] = set()
    for key in keys:
        value = panel.get(key)
        if isinstance(value, str):
            values.add(value)
        elif isinstance(value, list):
            values.update(str(item) for item in value if item)
    return values


def reference_priority(ref: dict[str, Any], panel: dict[str, Any]) -> tuple[float, int]:
    explicit = ref.get("priority")
    if isinstance(explicit, (int, float)):
        return float(explicit), 0
    try:
        if isinstance(explicit, str) and explicit.strip():
            return float(explicit), 0
    except ValueError:
        pass

    kind = str(ref.get("kind", "")).lower()
    purpose = str(ref.get("purpose", "")).lower()
    ref_type = str(ref.get("ref_type", "")).lower()
    subject_id = str(ref.get("prop_id") or ref.get("motif_id") or ref.get("character_id") or ref.get("id") or "")
    core_props = panel_subject_ids(
        panel,
        ("core_props", "signature_props", "primary_props", "important_props", "motifs", "core_motifs"),
    )
    focus_chars = panel_subject_ids(
        panel,
        ("primary_character", "primary_characters", "focus_character", "focus_characters", "main_character"),
    )
    foreshadowing = panel.get("foreshadowing")
    if isinstance(foreshadowing, dict) and foreshadowing.get("motif_id"):
        core_props.add(str(foreshadowing["motif_id"]))

    is_core_prop = (
        kind == "prop_ref"
        and (
            ref.get("core") is True
            or ref.get("signature") is True
            or subject_id in core_props
            or purpose in {"core_prop", "signature_prop", "motif", "production_prop", "prop_identity"}
            or ref_type in {"prop", "prop_identity", "motif"}
        )
    )
    if is_core_prop:
        return 10.0, 0
    if kind == "character_ref" and subject_id in focus_chars:
        return 20.0, 0
    if kind == "prop_ref":
        return 30.0, 0
    if kind == "character_ref":
        return 40.0, 0
    if kind == "location_ref":
        return 60.0, 0
    if purpose in {"style", "style_reference", "calibration"}:
        return 70.0, 0
    if purpose == "neutral_style_fallback":
        return 90.0, 0
    return 80.0, 0


def sorted_panel_references(panel: dict[str, Any], fallback_reference: str = "") -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    for ref in panel.get("prop_refs", []) or []:
        refs.append(normalized_ref(ref, "prop_ref"))
    for ref in panel.get("character_refs", []) or []:
        refs.append(normalized_ref(ref, "character_ref"))
    for ref in panel.get("location_refs", []) or []:
        refs.append(normalized_ref(ref, "location_ref"))
    for ref in panel.get("reference_images", []) or []:
        refs.append(normalized_ref(ref, "reference_image"))

    existing_paths = {ref_image_path(ref) for ref in refs if ref_image_path(ref)}
    if fallback_reference and not existing_paths and not os.environ.get("NOVEL_TO_COMIC_IMAGE_REFS", "").strip():
        refs.append(
            {
                "reference_image": fallback_reference,
                "purpose": "neutral_style_fallback",
                "kind": "reference_image",
                "priority": 90,
                "strength": 0.25,
            }
        )

    indexed = list(enumerate(refs))
    indexed.sort(key=lambda item: (*reference_priority(item[1], panel), item[0]))
    sorted_refs: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    for _, ref in indexed:
        path = ref_image_path(ref)
        if not path or path in seen_paths:
            continue
        seen_paths.add(path)
        sorted_refs.append(ref)
    return sorted_refs


def create_neutral_reference_canvas(output_dir: Path) -> Path:
    path = output_dir / "neutral_reference_canvas.png"
    if path.exists():
        return path
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image, ImageDraw

        width, height = 832, 1248
        image = Image.new("RGB", (width, height), (238, 238, 232))
        draw = ImageDraw.Draw(image)
        for y in range(0, height, 8):
            shade = 232 + (y // 8) % 7
            draw.line([(0, y), (width, y)], fill=(shade, shade, shade))
        draw.rectangle([32, 32, width - 32, height - 32], outline=(205, 205, 198), width=2)
        image.save(path)
    except Exception:
        path.write_bytes(
            base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADUlEQVR4nGP48OEDAAQCAgBq9ZtqAAAAAElFTkSuQmCC"
            )
        )
    return path


def approved_character_refs(storyboard: dict[str, Any]) -> dict[str, set[str]]:
    refs: dict[str, set[str]] = {}
    for character in storyboard.get("characters", []):
        if not isinstance(character, dict):
            continue
        character_id = character.get("id")
        if not character_id:
            continue
        approved_paths: set[str] = set()
        for ref_image in character.get("ref_images", []):
            if isinstance(ref_image, dict) and ref_image.get("approved") is not True:
                continue
            path = ref_image_path(ref_image)
            if path:
                approved_paths.add(path)
        refs[str(character_id)] = approved_paths
    return refs


def approved_prop_refs(storyboard: dict[str, Any]) -> dict[str, set[str]]:
    refs: dict[str, set[str]] = {}
    for prop in storyboard.get("props", []):
        if not isinstance(prop, dict):
            continue
        prop_id = prop.get("id")
        if not prop_id:
            continue
        approved_paths: set[str] = set()
        for ref_image in prop.get("ref_images", []):
            if isinstance(ref_image, dict) and ref_image.get("approved") is not True:
                continue
            path = ref_image_path(ref_image)
            if path:
                approved_paths.add(path)
        refs[str(prop_id)] = approved_paths
    return refs


def approved_location_refs(storyboard: dict[str, Any]) -> dict[str, set[str]]:
    refs: dict[str, set[str]] = {}
    for location in storyboard.get("locations", []):
        if not isinstance(location, dict):
            continue
        location_id = location.get("id")
        if not location_id:
            continue
        approved_paths: set[str] = set()
        for ref_image in location.get("ref_images", []):
            if isinstance(ref_image, dict) and ref_image.get("approved") is not True:
                continue
            path = ref_image_path(ref_image)
            if path:
                approved_paths.add(path)
        refs[str(location_id)] = approved_paths
    return refs


IDENTITY_REF_PURPOSES = {"identity", "identity_reference", "turnaround"}
IDENTITY_REF_TYPES = {"identity", "turnaround"}
REQUIRED_IDENTITY_VIEWS = {"front", "three_quarter"}
FULL_BODY_CROPS = {"full_body", "full-body", "full body"}
NEUTRAL_CAMERAS = {"eye_level_orthographic", "eye_level", "orthographic", "neutral_eye_level"}
NEUTRAL_BACKGROUNDS = {"plain_light_gray", "plain_gray", "plain_white", "white", "light_gray"}
NEUTRAL_POSES = {"neutral_standing", "neutral", "a_pose", "t_pose", "relaxed_standing"}


def normalized_view(ref_image: dict[str, Any]) -> str:
    view = str(ref_image.get("view", "")).lower().replace("-", "_").replace(" ", "_")
    if view in {"front_fullbody", "front_full_body", "front"}:
        return "front"
    if view in {"three_quarter_fullbody", "three_quarter_full_body", "three_quarter", "3qtr", "three_quarter_view"}:
        return "three_quarter"
    if view in {"profile_fullbody", "profile_full_body", "profile", "side"}:
        return "profile"
    return view


def is_identity_ref(ref_image: Any) -> bool:
    if not isinstance(ref_image, dict):
        return False
    purpose = str(ref_image.get("purpose", "")).lower()
    ref_type = str(ref_image.get("ref_type", "")).lower()
    view = normalized_view(ref_image)
    return purpose in IDENTITY_REF_PURPOSES or ref_type in IDENTITY_REF_TYPES or view in REQUIRED_IDENTITY_VIEWS


def frame_value(ref_image: dict[str, Any], key: str) -> Any:
    frame = ref_image.get("frame")
    if isinstance(frame, dict) and key in frame:
        return frame.get(key)
    return ref_image.get(key)


def numeric_frame_value(ref_image: dict[str, Any], key: str) -> float | None:
    value = frame_value(ref_image, key)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def character_ref_spec_errors(character: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    character_id = character.get("id", "unknown_character")
    approved_identity_refs = [
        ref
        for ref in character.get("ref_images", [])
        if isinstance(ref, dict) and ref.get("approved") is True and is_identity_ref(ref)
    ]
    views = {normalized_view(ref) for ref in approved_identity_refs}
    missing_views = REQUIRED_IDENTITY_VIEWS - views
    if missing_views:
        errors.append(f"Character {character_id} missing approved identity ref views: {', '.join(sorted(missing_views))}")

    identity_frames: list[tuple[str, dict[str, Any]]] = []
    for ref in approved_identity_refs:
        view = normalized_view(ref)
        frame = ref.get("frame")
        path = ref_image_path(ref) or f"{view} ref"
        if not isinstance(frame, dict):
            errors.append(f"Character {character_id} {view} identity ref missing frame metadata")
            continue
        canvas = frame.get("canvas")
        crop = str(frame.get("crop", "")).lower().replace("_", " ")
        camera = str(frame.get("camera", "")).lower()
        background = str(frame.get("background", "")).lower()
        pose = str(frame.get("pose", "")).lower()
        lighting = frame.get("lighting")
        head_top = numeric_frame_value(ref, "head_top")
        feet_baseline = numeric_frame_value(ref, "feet_baseline")
        body_height_ratio = numeric_frame_value(ref, "body_height_ratio")
        if not canvas:
            errors.append(f"Character {character_id} {path} missing frame.canvas")
        if crop not in FULL_BODY_CROPS:
            errors.append(f"Character {character_id} {path} identity ref must use full_body crop")
        if camera not in NEUTRAL_CAMERAS:
            errors.append(f"Character {character_id} {path} identity ref must use a neutral eye-level camera")
        if background not in NEUTRAL_BACKGROUNDS:
            errors.append(f"Character {character_id} {path} identity ref should use a plain light background")
        if pose not in NEUTRAL_POSES:
            errors.append(f"Character {character_id} {path} identity ref should use neutral_standing pose")
        if not lighting:
            errors.append(f"Character {character_id} {path} missing frame.lighting")
        if head_top is None:
            errors.append(f"Character {character_id} {path} missing numeric frame.head_top")
        elif not 0.06 <= head_top <= 0.16:
            errors.append(f"Character {character_id} {path} frame.head_top should stay near 0.10")
        if feet_baseline is None:
            errors.append(f"Character {character_id} {path} missing numeric frame.feet_baseline")
        elif not 0.88 <= feet_baseline <= 0.96:
            errors.append(f"Character {character_id} {path} frame.feet_baseline should stay near 0.92")
        if body_height_ratio is None:
            errors.append(f"Character {character_id} {path} missing numeric frame.body_height_ratio")
        elif not 0.74 <= body_height_ratio <= 0.88:
            errors.append(f"Character {character_id} {path} frame.body_height_ratio should stay near 0.82")
        identity_frames.append((path, frame))

    if len(identity_frames) >= 2:
        base_path, base_frame = identity_frames[0]
        for path, frame in identity_frames[1:]:
            for key in ("canvas", "crop", "camera", "background", "lighting"):
                if frame.get(key) != base_frame.get(key):
                    errors.append(f"Character {character_id} identity refs must keep the same frame.{key}: {base_path} != {path}")
            for key in ("head_top", "feet_baseline", "body_height_ratio"):
                base_value = numeric_frame_value({"frame": base_frame}, key)
                value = numeric_frame_value({"frame": frame}, key)
                if base_value is not None and value is not None and abs(base_value - value) > 0.03:
                    errors.append(
                        f"Character {character_id} identity refs have mismatched frame.{key}: "
                        f"{base_path}={base_value}, {path}={value}"
                    )
    return errors


def character_ref_errors(storyboard: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    approved_refs_by_character = approved_character_refs(storyboard)
    character_ids = {item.get("id") for item in storyboard.get("characters", []) if isinstance(item, dict)}
    location_ids = {item.get("id") for item in storyboard.get("locations", []) if isinstance(item, dict)}
    approved_refs_by_location = approved_location_refs(storyboard)
    props = storyboard.get("props", [])
    prop_ids = {item.get("id") for item in props if isinstance(item, dict)}
    approved_refs_by_prop = approved_prop_refs(storyboard)
    core_prop_ids = {
        str(item.get("id"))
        for item in props
        if isinstance(item, dict)
        and item.get("id")
        and (item.get("core") is True or item.get("signature") is True or item.get("production_required") is True)
    }
    for character in storyboard.get("characters", []):
        if isinstance(character, dict):
            errors.extend(character_ref_spec_errors(character))
    for prop_id in sorted(core_prop_ids):
        if not approved_refs_by_prop.get(prop_id):
            errors.append(f"Core prop {prop_id} has no approved production ref_images")
    for page in storyboard.get("pages", []):
        if not isinstance(page, dict):
            continue
        for panel in page.get("panels", []):
            if not isinstance(panel, dict):
                continue
            panel_id = panel.get("panel_id", "unknown_panel")
            panel_characters = {str(char_id) for char_id in panel.get("characters", []) if char_id}
            location_id = str(panel.get("location_id", "") or "")
            if location_id and location_id not in location_ids:
                errors.append(f"Panel {panel_id} references unknown location: {location_id}")
            panel_props = panel_subject_ids(
                panel,
                ("props", "core_props", "signature_props", "primary_props", "important_props", "motifs", "core_motifs"),
            )
            foreshadowing = panel.get("foreshadowing")
            if isinstance(foreshadowing, dict) and foreshadowing.get("motif_id"):
                panel_props.add(str(foreshadowing["motif_id"]))
            refs_by_character: dict[str, set[str]] = {}
            panel_refs = panel.get("character_refs", [])
            if not isinstance(panel_refs, list):
                errors.append(f"Panel {panel_id} character_refs must be a list")
                continue
            for index, ref in enumerate(panel_refs, start=1):
                if not isinstance(ref, dict):
                    errors.append(f"Panel {panel_id} character_refs[{index}] must include character_id and reference_image")
                    continue
                character_id = str(ref.get("character_id", "") or ref.get("id", ""))
                path = ref_image_path(ref)
                if not character_id or not path:
                    errors.append(f"Panel {panel_id} character_refs[{index}] missing character_id or reference image path")
                    continue
                if character_id not in character_ids:
                    errors.append(f"Panel {panel_id} character_refs[{index}] references unknown character: {character_id}")
                    continue
                if character_id not in panel_characters:
                    errors.append(f"Panel {panel_id} character_refs[{index}] points to a character not in panel.characters: {character_id}")
                if path not in approved_refs_by_character.get(character_id, set()):
                    errors.append(f"Panel {panel_id} uses an unapproved reference image for {character_id}: {path}")
                refs_by_character.setdefault(character_id, set()).add(path)
            for character_id in sorted(panel_characters):
                if not approved_refs_by_character.get(character_id):
                    errors.append(f"Character {character_id} has no approved ref_images")
                if character_id not in refs_by_character:
                    errors.append(f"Panel {panel_id} missing character_refs for {character_id}")
            panel_prop_refs = panel.get("prop_refs", [])
            if not isinstance(panel_prop_refs, list):
                errors.append(f"Panel {panel_id} prop_refs must be a list")
                panel_prop_refs = []
            refs_by_prop: dict[str, set[str]] = {}
            for index, ref in enumerate(panel_prop_refs, start=1):
                if not isinstance(ref, dict):
                    errors.append(f"Panel {panel_id} prop_refs[{index}] must include prop_id and reference_image")
                    continue
                prop_id = str(ref.get("prop_id", "") or ref.get("motif_id", "") or ref.get("id", ""))
                path = ref_image_path(ref)
                if not prop_id or not path:
                    errors.append(f"Panel {panel_id} prop_refs[{index}] missing prop_id/motif_id or reference image path")
                    continue
                if prop_ids and prop_id not in prop_ids:
                    errors.append(f"Panel {panel_id} prop_refs[{index}] references unknown prop/motif: {prop_id}")
                    continue
                if panel_props and prop_id not in panel_props:
                    errors.append(f"Panel {panel_id} prop_refs[{index}] points to a prop not listed in the panel: {prop_id}")
                if approved_refs_by_prop and path not in approved_refs_by_prop.get(prop_id, set()):
                    errors.append(f"Panel {panel_id} uses an unapproved prop reference image for {prop_id}: {path}")
                refs_by_prop.setdefault(prop_id, set()).add(path)
            for prop_id in sorted(panel_props & core_prop_ids):
                if not approved_refs_by_prop.get(prop_id):
                    errors.append(f"Core prop {prop_id} has no approved ref_images")
                if prop_id not in refs_by_prop:
                    errors.append(f"Panel {panel_id} missing prop_refs for core prop {prop_id}")
            panel_location_refs = panel.get("location_refs", [])
            if panel_location_refs is None:
                panel_location_refs = []
            if not isinstance(panel_location_refs, list):
                errors.append(f"Panel {panel_id} location_refs must be a list")
                panel_location_refs = []
            refs_by_location: dict[str, set[str]] = {}
            for index, ref in enumerate(panel_location_refs, start=1):
                if not isinstance(ref, dict):
                    errors.append(f"Panel {panel_id} location_refs[{index}] must include location_id and reference_image")
                    continue
                ref_location_id = str(ref.get("location_id", "") or ref.get("id", ""))
                path = ref_image_path(ref)
                if not ref_location_id or not path:
                    errors.append(f"Panel {panel_id} location_refs[{index}] missing location_id or reference image path")
                    continue
                if ref_location_id not in location_ids:
                    errors.append(f"Panel {panel_id} location_refs[{index}] references unknown location: {ref_location_id}")
                    continue
                if location_id and ref_location_id != location_id:
                    errors.append(f"Panel {panel_id} location_refs[{index}] points to a different location: {ref_location_id}")
                if approved_refs_by_location and path not in approved_refs_by_location.get(ref_location_id, set()):
                    errors.append(f"Panel {panel_id} uses an unapproved location reference image for {ref_location_id}: {path}")
                refs_by_location.setdefault(ref_location_id, set()).add(path)
            if location_id and approved_refs_by_location.get(location_id) and location_id not in refs_by_location:
                errors.append(f"Panel {panel_id} missing location_refs for {location_id}")
    return errors


def approval_error(storyboard_path: Path, storyboard: dict[str, Any]) -> str:
    approval_path = storyboard_path.with_name("storyboard_approval.json")
    if not approval_path.exists():
        return (
            f"Missing approval file: {approval_path}. "
            "Run scripts/lock_storyboard.py and render from 06_production/render_package/storyboard.locked.json."
        )
    try:
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return f"Approval file is not valid JSON: {approval_path}: {exc}"
    if not approval.get("approved"):
        return f"Approval file is not marked approved: {approval_path}"
    expected_digest = approval.get("storyboard_sha256")
    actual_digest = storyboard_sha256(storyboard)
    if expected_digest != actual_digest:
        return (
            "Storyboard hash does not match approval record. "
            "Review the current storyboard and lock it again before rendering."
        )
    character_errors = character_ref_errors(storyboard)
    if character_errors:
        return "Character reference gate failed:\n" + "\n".join(f"- {error}" for error in character_errors[:20])
    return ""


def project_dir_for_storyboard(storyboard_path: Path) -> Path:
    parent = storyboard_path.resolve().parent
    if parent.name == "render_package" and parent.parent.name == "06_production":
        return parent.parent.parent
    if parent.name == "05_storyboard":
        return parent.parent
    return parent


def panel_jobs(storyboard: dict[str, Any], output_dir: Path, fallback_reference: str = "") -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    style_presets = load_style_presets()
    for page in storyboard.get("pages", []):
        for panel in page.get("panels", []):
            panel_id = panel.get("panel_id")
            content_prompt = panel_content_prompt(panel)
            if not panel_id or not content_prompt:
                continue
            style_prompt, style_negative_prompt, resolved_style_anchors = resolved_style_controls(
                storyboard,
                panel,
                style_presets,
            )
            jobs.append(
                {
                    "job_id": f"{panel_id}_v001",
                    "panel_id": panel_id,
                    "kind": "panel",
                    "prompt": default_render_prompt(content_prompt, style_prompt),
                    "content_prompt": content_prompt,
                    "style_prompt": style_prompt,
                    "negative_prompt": default_negative_prompt(panel.get("negative_prompt", ""), style_negative_prompt),
                    "aspect_ratio": panel.get("aspect_ratio", "custom"),
                    "camera": panel.get("camera", {}),
                    "information_density": panel.get("information_density", {}),
                    "panel_director": panel.get("panel_director", {}),
                    "believability": panel.get("believability", {}),
                    "text_image_relationship": panel.get("text_image_relationship", ""),
                    "foreshadowing": panel.get("foreshadowing", {}),
                    "style_anchors": panel.get("style_anchors", []),
                    "resolved_style_anchors": resolved_style_anchors,
                    "character_refs": panel.get("character_refs", []),
                    "prop_refs": panel.get("prop_refs", []),
                    "location_refs": panel.get("location_refs", []),
                    "reference_images": sorted_panel_references(panel, fallback_reference),
                    "seed": panel.get("seed"),
                    "output_path": str(output_dir / f"{panel_id}_v001.png"),
                }
            )
    return jobs


def render_manual(job: dict[str, Any]) -> dict[str, Any]:
    return {
        "job_id": job["job_id"],
        "panel_id": job["panel_id"],
        "status": "skipped",
        "output_path": job["output_path"],
        "provider": "manual",
        "model": "",
        "seed": job.get("seed"),
        "error": "Manual backend writes render_jobs.json only.",
    }


def render_openai_images(job: dict[str, Any]) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY")
    model = os.environ.get("NOVEL_TO_COMIC_IMAGE_MODEL", "gpt-image-2")
    if not api_key:
        return failed(job, "openai_images", model, "OPENAI_API_KEY is not set")

    try:
        from openai import OpenAI  # type: ignore

        client = OpenAI(api_key=api_key)
        response = client.images.generate(
            model=model,
            prompt=job["prompt"],
            size=aspect_ratio_to_size(job.get("aspect_ratio", "custom")),
        )
        image_data = response.data[0]
        if not getattr(image_data, "b64_json", None):
            return failed(job, "openai_images", model, "Image response did not include b64_json")

        import base64

        output_path = Path(job["output_path"])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(base64.b64decode(image_data.b64_json))
        return succeeded(job, "openai_images", model)
    except Exception as exc:  # pragma: no cover - backend/environment dependent
        return failed(job, "openai_images", model, str(exc))


def render_comfyui(job: dict[str, Any]) -> dict[str, Any]:
    provider = "comfyui"
    model = os.environ.get("COMFYUI_WORKFLOW_PATH", "")
    if not os.environ.get("COMFYUI_API_URL"):
        return failed(job, provider, model, "COMFYUI_API_URL is not set")
    return failed(job, provider, model, "ComfyUI adapter needs a project-specific workflow mapping")


def render_stable_diffusion(job: dict[str, Any]) -> dict[str, Any]:
    provider = "stable_diffusion"
    model = os.environ.get("SD_MODEL", "")
    if not os.environ.get("SD_API_URL"):
        return failed(job, provider, model, "SD_API_URL is not set")
    return failed(job, provider, model, "Stable Diffusion adapter needs endpoint-specific payload mapping")


def render_custom_http(job: dict[str, Any]) -> dict[str, Any]:
    provider = "custom_http"
    url = os.environ.get("NOVEL_TO_COMIC_IMAGE_API_URL", "")
    model = os.environ.get("NOVEL_TO_COMIC_IMAGE_MODEL", "")
    if not url:
        return failed(job, provider, model, "NOVEL_TO_COMIC_IMAGE_API_URL is not set")
    protocol = os.environ.get("NOVEL_TO_COMIC_IMAGE_API_PROTOCOL", "json")
    if protocol == "multipart_edit":
        return render_custom_http_multipart_edit(job)

    payload = {
        "job_id": job["job_id"],
        "panel_id": job["panel_id"],
        "kind": job.get("kind", "panel"),
        "prompt": job["prompt"],
        "negative_prompt": job.get("negative_prompt", ""),
        "aspect_ratio": job.get("aspect_ratio", "custom"),
        "size": aspect_ratio_to_size(job.get("aspect_ratio", "custom")),
        "camera": job.get("camera", {}),
        "information_density": job.get("information_density", {}),
        "panel_director": job.get("panel_director", {}),
        "believability": job.get("believability", {}),
        "text_image_relationship": job.get("text_image_relationship", ""),
        "foreshadowing": job.get("foreshadowing", {}),
        "style_anchors": job.get("style_anchors", []),
        "character_refs": job.get("character_refs", []),
        "prop_refs": job.get("prop_refs", []),
        "location_refs": job.get("location_refs", []),
        "reference_images": job.get("reference_images", []),
        "seed": job.get("seed"),
        "model": model,
    }
    extra_payload = os.environ.get("NOVEL_TO_COMIC_IMAGE_API_EXTRA_JSON")
    if extra_payload:
        try:
            payload.update(json.loads(extra_payload))
        except json.JSONDecodeError as exc:
            return failed(job, provider, model, f"Invalid NOVEL_TO_COMIC_IMAGE_API_EXTRA_JSON: {exc}")

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    api_key = os.environ.get("NOVEL_TO_COMIC_IMAGE_API_KEY")
    if api_key:
        auth_header = os.environ.get("NOVEL_TO_COMIC_IMAGE_API_AUTH_HEADER", "Authorization")
        auth_prefix = os.environ.get("NOVEL_TO_COMIC_IMAGE_API_AUTH_PREFIX", "Bearer")
        headers[auth_header] = f"{auth_prefix} {api_key}".strip()

    timeout = float(os.environ.get("NOVEL_TO_COMIC_IMAGE_API_TIMEOUT", "120"))
    retries = int(os.environ.get("NOVEL_TO_COMIC_IMAGE_API_RETRIES", "1"))

    last_error = ""
    for attempt in range(retries + 1):
        try:
            request = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read()
            response_data = normalize_response(json.loads(body.decode("utf-8")))
            output_path = Path(job["output_path"])
            output_path.parent.mkdir(parents=True, exist_ok=True)
            save_custom_http_image(response_data, output_path)
            result = succeeded(job, provider, response_data.get("model", model))
            result["remote_response"] = response_data.get("id") or response_data.get("job_id") or ""
            return result
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
            last_error = str(exc)
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))

    return failed(job, provider, model, last_error)


def render_custom_http_multipart_edit(job: dict[str, Any]) -> dict[str, Any]:
    provider = "custom_http_multipart_edit"
    url = os.environ.get("NOVEL_TO_COMIC_IMAGE_API_URL", "")
    model = os.environ.get("NOVEL_TO_COMIC_IMAGE_MODEL", "")
    image_paths = job_reference_image_paths(job)
    if not image_paths:
        return failed(
            job,
            provider,
            model,
            "multipart_edit requires panel character_refs or NOVEL_TO_COMIC_IMAGE_REFS with 1-3 image paths",
        )

    fields = {
        "prompt": job["prompt"],
        "seed": str(job.get("seed") or os.environ.get("NOVEL_TO_COMIC_IMAGE_SEED", "60")),
        "num_inference_steps": os.environ.get("NOVEL_TO_COMIC_IMAGE_STEPS", "32"),
        "true_cfg_scale": os.environ.get("NOVEL_TO_COMIC_IMAGE_TRUE_CFG_SCALE", "4.0"),
    }
    # Merge job-level negative prompt with global override
    negative_parts = []
    job_negative = job.get("negative_prompt", "")
    global_negative = os.environ.get("NOVEL_TO_COMIC_IMAGE_NEGATIVE_PROMPT", "")
    if job_negative:
        negative_parts.append(str(job_negative))
    if global_negative:
        negative_parts.append(str(global_negative))
    if negative_parts:
        fields["negative_prompt"] = ", ".join(negative_parts)
    # LoRA control: can disable entirely or adjust scale
    lora_enabled = os.environ.get("NOVEL_TO_COMIC_IMAGE_LORA_ENABLED")
    if lora_enabled is not None:
        fields["lora_enabled"] = "true" if lora_enabled.lower() in ("true", "1", "yes") else "false"
    lora_scale = os.environ.get("NOVEL_TO_COMIC_IMAGE_LORA_SCALE")
    if lora_scale:
        fields["lora_scale"] = lora_scale
    extra_prompt = os.environ.get("NOVEL_TO_COMIC_IMAGE_EXTRA_PROMPT")
    if extra_prompt:
        fields["prompt"] = f"{extra_prompt}\n{job['prompt']}"
    # Width/height: env override or derive from aspect_ratio
    env_width = os.environ.get("NOVEL_TO_COMIC_IMAGE_WIDTH")
    env_height = os.environ.get("NOVEL_TO_COMIC_IMAGE_HEIGHT")
    if env_width and env_height:
        fields["width"] = env_width
        fields["height"] = env_height
    else:
        width, height = aspect_ratio_to_dimensions(job.get("aspect_ratio", "custom"))
        fields["width"] = str(width)
        fields["height"] = str(height)

    files = []
    for path_text in image_paths[:3]:
        path = Path(path_text)
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        files.append(("images", path.name, mime, path.read_bytes()))

    try:
        body, content_type = encode_multipart(fields, files)
        headers = {"Content-Type": content_type, "Accept": "image/png,image/jpeg,application/json"}
        request = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(request, timeout=float(os.environ.get("NOVEL_TO_COMIC_IMAGE_API_TIMEOUT", "600"))) as response:
            content_type_header = response.headers.get("Content-Type", "")
            response_body = response.read()

        output_path = Path(job["output_path"])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if "application/json" in content_type_header:
            save_custom_http_image(normalize_response(json.loads(response_body.decode("utf-8"))), output_path)
        else:
            output_path.write_bytes(response_body)
        return succeeded(job, provider, model)
    except Exception as exc:  # pragma: no cover - backend/environment dependent
        return failed(job, provider, model, str(exc))


def job_reference_image_paths(job: dict[str, Any]) -> list[str]:
    paths: list[str] = []
    for ref in job.get("reference_images", []):
        path = ref_image_path(ref)
        if path and path not in paths:
            paths.append(path)
    for ref in job.get("prop_refs", []):
        path = ref_image_path(ref)
        if path and path not in paths:
            paths.append(path)
    for ref in job.get("character_refs", []):
        path = ref_image_path(ref)
        if path and path not in paths:
            paths.append(path)
    for ref in job.get("location_refs", []):
        path = ref_image_path(ref)
        if path and path not in paths:
            paths.append(path)
    for value in os.environ.get("NOVEL_TO_COMIC_IMAGE_REFS", "").split(","):
        value = value.strip()
        if value and value not in paths:
            paths.append(value)
    return paths[:3]


def encode_multipart(fields: dict[str, str], files: list[tuple[str, str, str, bytes]]) -> tuple[bytes, str]:
    boundary = "----NovelToComicBoundary" + uuid.uuid4().hex
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        chunks.append(str(value).encode("utf-8"))
        chunks.append(b"\r\n")
    for field_name, filename, mime, content in files:
        chunks.append(f"--{boundary}\r\n".encode())
        chunks.append(f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode())
        chunks.append(f"Content-Type: {mime}\r\n\r\n".encode())
        chunks.append(content)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def normalize_response(response_data: Any) -> dict[str, Any]:
    if isinstance(response_data, list):
        if not response_data:
            raise ValueError("Custom HTTP response was an empty list")
        return normalize_response(response_data[0])
    if not isinstance(response_data, dict):
        raise ValueError("Custom HTTP response must be a JSON object")

    for key in ("data", "result", "output"):
        value = response_data.get(key)
        if isinstance(value, list) and value:
            nested = normalize_response(value[0])
            return {**response_data, **nested}
        if isinstance(value, dict):
            nested = normalize_response(value)
            return {**response_data, **nested}
    return response_data


def save_custom_http_image(response_data: dict[str, Any], output_path: Path) -> None:
    image_b64 = first_present(response_data, ["image_base64", "b64_json", "image", "base64"])
    image_url = first_present(response_data, ["image_url", "url"])
    image_path = first_present(response_data, ["output_path", "path"])

    if image_b64:
        if isinstance(image_b64, str) and "," in image_b64 and image_b64.startswith("data:"):
            image_b64 = image_b64.split(",", 1)[1]
        output_path.write_bytes(base64.b64decode(image_b64))
        return

    if image_url:
        with urllib.request.urlopen(str(image_url), timeout=120) as response:
            output_path.write_bytes(response.read())
        return

    if image_path:
        source_path = Path(str(image_path))
        if not source_path.exists():
            raise ValueError(f"Remote response path does not exist locally: {source_path}")
        output_path.write_bytes(source_path.read_bytes())
        return

    raise ValueError("Custom HTTP response must include image_base64, b64_json, image_url, url, output_path, or path")


def first_present(data: dict[str, Any], keys: list[str]) -> Any:
    for key in keys:
        value = data.get(key)
        if value:
            return value
    return None


def aspect_ratio_to_size(aspect_ratio: str) -> str:
    mapping = {
        "1:1": "1024x1024",
        "2:3": "1024x1536",
        "3:2": "1536x1024",
        "9:16": "1024x1792",
        "16:9": "1792x1024",
    }
    return mapping.get(aspect_ratio, "1024x1024")


def aspect_ratio_to_dimensions(aspect_ratio: str) -> tuple[int, int]:
    """Map aspect ratio to (width, height) in multiples of 16, ~1M pixel area."""
    mapping = {
        "1:1": (1024, 1024),
        "2:3": (832, 1248),
        "3:2": (1248, 832),
        "9:16": (768, 1344),
        "16:9": (1344, 768),
    }
    return mapping.get(aspect_ratio, (832, 1248))


def succeeded(job: dict[str, Any], provider: str, model: str) -> dict[str, Any]:
    return {
        "job_id": job["job_id"],
        "panel_id": job["panel_id"],
        "status": "succeeded",
        "output_path": job["output_path"],
        "provider": provider,
        "model": model,
        "seed": job.get("seed"),
        "error": "",
    }


def failed(job: dict[str, Any], provider: str, model: str, error: str) -> dict[str, Any]:
    return {
        "job_id": job["job_id"],
        "panel_id": job["panel_id"],
        "status": "failed",
        "output_path": job["output_path"],
        "provider": provider,
        "model": model,
        "seed": job.get("seed"),
        "error": error,
    }


def placeholder_for_failed_result(job: dict[str, Any], result: dict[str, Any]) -> None:
    output_path = Path(job["output_path"])
    if output_path.exists() or result.get("status") not in {"failed", "missing"}:
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image, ImageDraw, ImageFont

        width, height = aspect_ratio_to_dimensions(str(job.get("aspect_ratio", "custom")))
        image = Image.new("RGB", (width, height), (245, 241, 232))
        draw = ImageDraw.Draw(image)
        draw.rectangle([0, 0, width - 1, height - 1], outline=(160, 40, 40), width=8)
        draw.line([0, 0, width, height], fill=(160, 40, 40), width=6)
        draw.line([width, 0, 0, height], fill=(160, 40, 40), width=6)
        font = ImageFont.load_default()
        lines = [
            "MISSING PANEL",
            str(job.get("panel_id", "")),
            str(result.get("error", ""))[:90],
        ]
        y = height // 2 - 32
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            draw.text(((width - (bbox[2] - bbox[0])) // 2, y), line, fill=(90, 20, 20), font=font)
            y += 22
        image.save(output_path)
    except Exception:
        fallback = create_neutral_reference_canvas(output_path.parent)
        shutil.copyfile(fallback, output_path)


def split_evenly(items: list[dict[str, Any]], batch_count: int) -> list[list[dict[str, Any]]]:
    if batch_count <= 1 or not items:
        return [items]
    batch_count = min(batch_count, len(items))
    batches: list[list[dict[str, Any]]] = []
    start = 0
    for index in range(batch_count):
        remaining = len(items) - start
        slots = batch_count - index
        size = (remaining + slots - 1) // slots
        batches.append(items[start : start + size])
        start += size
    return batches


def retarget_job_output(job: dict[str, Any], target_dir: Path) -> dict[str, Any]:
    copy = dict(job)
    copy["output_path"] = str(target_dir / Path(str(job["output_path"])).name)
    return copy


def render_job_list(
    jobs: list[dict[str, Any]],
    renderer: Any,
    parallel: int,
    create_placeholders: bool,
) -> list[dict[str, Any]]:
    if parallel > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=parallel) as executor:
            results = list(executor.map(renderer, jobs))
    else:
        results = [renderer(job) for job in jobs]
    if create_placeholders:
        for job, result in zip(jobs, results):
            placeholder_for_failed_result(job, result)
    return results


def write_missing_panels(output_dir: Path, jobs: list[dict[str, Any]], results: list[dict[str, Any]]) -> None:
    jobs_by_id = {job["job_id"]: job for job in jobs}
    missing: list[dict[str, Any]] = []
    for result in results:
        if result.get("status") == "succeeded":
            continue
        job = jobs_by_id.get(result.get("job_id"), {})
        if result.get("status") == "skipped":
            continue
        missing.append(
            {
                "job_id": result.get("job_id"),
                "panel_id": result.get("panel_id"),
                "status": result.get("status"),
                "placeholder_path": job.get("output_path") or result.get("output_path"),
                "error": result.get("error", ""),
            }
        )
    (output_dir / "missing_panels.json").write_text(
        json.dumps(missing, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def write_contact_sheet(output_dir: Path, jobs: list[dict[str, Any]], results: list[dict[str, Any]]) -> Path | None:
    image_jobs = [
        job
        for job in jobs
        if Path(str(job.get("output_path", ""))).exists()
        and Path(str(job.get("output_path", ""))).suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
    ]
    if not image_jobs:
        return None
    try:
        from PIL import Image, ImageDraw, ImageFont

        thumb_w, thumb_h = 220, 330
        label_h = 32
        margin = 16
        gap = 12
        columns = min(4, max(1, len(image_jobs)))
        rows = (len(image_jobs) + columns - 1) // columns
        width = margin * 2 + columns * thumb_w + (columns - 1) * gap
        height = margin * 2 + rows * (thumb_h + label_h) + (rows - 1) * gap
        sheet = Image.new("RGB", (width, height), (246, 244, 238))
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.load_default()
        results_by_panel = {str(result.get("panel_id")): result for result in results if isinstance(result, dict)}
        for index, job in enumerate(image_jobs):
            path = Path(str(job.get("output_path", "")))
            row, col = divmod(index, columns)
            x = margin + col * (thumb_w + gap)
            y = margin + row * (thumb_h + label_h + gap)
            with Image.open(path) as image:
                image = image.convert("RGB")
                image.thumbnail((thumb_w, thumb_h))
                paste_x = x + (thumb_w - image.width) // 2
                paste_y = y + (thumb_h - image.height) // 2
                sheet.paste(image, (paste_x, paste_y))
            panel_id = str(job.get("panel_id") or "")
            status = str(results_by_panel.get(panel_id, {}).get("status") or "unknown")
            draw.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(70, 70, 70), width=1)
            draw.text((x, y + thumb_h + 6), f"{panel_id}  {status}", fill=(25, 25, 25), font=font)
        sheet_path = output_dir / "render_contact_sheet.jpg"
        sheet.save(sheet_path, quality=92)
        return sheet_path
    except Exception:
        return None


def write_experiment_marker(output_dir: Path, reasons: list[str], storyboard_path: Path) -> None:
    if not reasons:
        return
    (output_dir / "UNAPPROVED_EXPERIMENT.json").write_text(
        json.dumps(
            {
                "experimental": True,
                "approved_for_production": False,
                "reasons": reasons,
                "source_storyboard": str(storyboard_path.resolve()),
                "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def merge_batch_outputs(output_dir: Path, all_jobs: list[dict[str, Any]], all_results: list[dict[str, Any]]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for job in all_jobs:
        source_path = Path(str(job["output_path"]))
        target_path = output_dir / source_path.name
        if source_path.exists() and source_path.resolve() != target_path.resolve():
            shutil.copyfile(source_path, target_path)
            job["output_path"] = str(target_path)
    for result in all_results:
        source_path = Path(str(result.get("output_path", "")))
        target_path = output_dir / source_path.name if source_path.name else source_path
        if source_path.name and source_path.exists() and source_path.resolve() != target_path.resolve():
            result["output_path"] = str(target_path)
    (output_dir / "render_jobs.json").write_text(
        json.dumps(all_jobs, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output_dir / "render_results.json").write_text(
        json.dumps(all_results, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_missing_panels(output_dir, all_jobs, all_results)
    write_contact_sheet(output_dir, all_jobs, all_results)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("storyboard", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument(
        "--backend",
        choices=["manual", "openai_images", "comfyui", "stable_diffusion", "custom_http"],
        default="manual",
    )
    parser.add_argument("--limit", type=int, default=None, help="Render only the first N jobs")
    parser.add_argument("--offset", type=int, default=0, help="Skip the first N jobs")
    parser.add_argument("--parallel", type=int, default=1, help="Number of concurrent render requests (max 8)")
    parser.add_argument(
        "--batches",
        type=int,
        default=1,
        help="Split selected jobs evenly into N independent batch directories, then merge results",
    )
    parser.add_argument(
        "--fallback-reference",
        default="",
        help="Reference image for panels with no character_refs/prop_refs/reference_images",
    )
    parser.add_argument(
        "--no-fallback-reference",
        action="store_true",
        help="Do not auto-create a neutral fallback reference canvas",
    )
    parser.add_argument(
        "--no-placeholders",
        action="store_true",
        help="Do not create clearly marked placeholder images for failed real renders",
    )
    parser.add_argument(
        "--allow-unapproved",
        action="store_true",
        help="Allow a real image backend to render an unlocked storyboard",
    )
    parser.add_argument(
        "--allow-full-batch-before-render-qa",
        action="store_true",
        help="Allow more than 3 real render jobs before render_qa approval; use only for experiments",
    )
    args = parser.parse_args()

    storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
    experiment_reasons: list[str] = []
    if args.backend != "manual" and not args.allow_unapproved:
        error = approval_error(args.storyboard, storyboard)
        if error:
            print(f"ERROR: {error}")
            return 1
    elif args.backend != "manual" and args.allow_unapproved:
        experiment_reasons.append("real image backend rendered with --allow-unapproved")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    fallback_reference = args.fallback_reference
    if not fallback_reference and not args.no_fallback_reference:
        fallback_reference = str(create_neutral_reference_canvas(args.output_dir))
    jobs = panel_jobs(storyboard, args.output_dir, fallback_reference)
    if args.limit is not None:
        jobs = jobs[args.offset : args.offset + args.limit]
    elif args.offset:
        jobs = jobs[args.offset :]
    if (
        args.backend != "manual"
        and len(jobs) > MAX_UNAPPROVED_REAL_RENDER_JOBS
        and not args.allow_full_batch_before_render_qa
        and not gate_is_approved(project_dir_for_storyboard(args.storyboard), "render_qa")
    ):
        print(
            "ERROR: Refusing full batch render before render_qa approval. "
            f"Render at most {MAX_UNAPPROVED_REAL_RENDER_JOBS} calibration/key panels first, "
            "record review in 07_renders/render_qa.json, and approve render_qa. "
            "Use --allow-full-batch-before-render-qa only for experimental runs."
        )
        return 1
    if args.backend != "manual" and args.allow_full_batch_before_render_qa and len(jobs) > MAX_UNAPPROVED_REAL_RENDER_JOBS:
        experiment_reasons.append("full real render batch ran before render_qa approval")

    renderers = {
        "manual": render_manual,
        "openai_images": render_openai_images,
        "comfyui": render_comfyui,
        "stable_diffusion": render_stable_diffusion,
        "custom_http": render_custom_http,
    }
    renderer = renderers[args.backend]
    parallel = max(1, min(args.parallel, 8))
    create_placeholders = args.backend != "manual" and not args.no_placeholders

    if args.batches > 1:
        all_jobs: list[dict[str, Any]] = []
        all_results: list[dict[str, Any]] = []
        for batch_index, batch_jobs in enumerate(split_evenly(jobs, args.batches), start=1):
            batch_dir = args.output_dir / f"batch_{batch_index:02d}"
            batch_dir.mkdir(parents=True, exist_ok=True)
            retargeted_jobs = [retarget_job_output(job, batch_dir) for job in batch_jobs]
            (batch_dir / "render_jobs.json").write_text(
                json.dumps(retargeted_jobs, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            batch_results = render_job_list(retargeted_jobs, renderer, parallel, create_placeholders)
            (batch_dir / "render_results.json").write_text(
                json.dumps(batch_results, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            write_missing_panels(batch_dir, retargeted_jobs, batch_results)
            all_jobs.extend(retargeted_jobs)
            all_results.extend(batch_results)
        merge_batch_outputs(args.output_dir, all_jobs, all_results)
        results = all_results
    else:
        (args.output_dir / "render_jobs.json").write_text(
            json.dumps(jobs, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        results = render_job_list(jobs, renderer, parallel, create_placeholders)
        (args.output_dir / "render_results.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        write_missing_panels(args.output_dir, jobs, results)
        write_contact_sheet(args.output_dir, jobs, results)
    write_experiment_marker(args.output_dir, experiment_reasons, args.storyboard)
    print(f"Wrote {len(jobs)} render jobs and {len(results)} results to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
