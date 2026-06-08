#!/usr/bin/env python3
"""Lightweight validator for novel-to-comic storyboard JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def require(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def warn(condition: bool, message: str, warnings: list[str]) -> None:
    if not condition:
        warnings.append(message)


def camera_for(panel: dict) -> dict:
    camera = panel.get("camera")
    return camera if isinstance(camera, dict) else {}


def content_prompt_for(panel: dict) -> str:
    return str(panel.get("content_prompt") or panel.get("prompt") or "")


def collect_layout_panel_ids(layout_grid: object) -> list[str]:
    if not isinstance(layout_grid, dict):
        return []
    panel_ids: list[str] = []
    for panel_id in layout_grid.get("reading_order", []):
        if panel_id:
            panel_ids.append(str(panel_id))
    for polygon in layout_grid.get("panel_polygons", []):
        if isinstance(polygon, dict) and polygon.get("panel_id"):
            panel_ids.append(str(polygon["panel_id"]))
    for row in layout_grid.get("rows", []):
        if isinstance(row, dict):
            panel_ids.extend(str(panel_id) for panel_id in row.get("panels", []) if panel_id)
    pre_splash_row = layout_grid.get("pre_splash_row")
    if isinstance(pre_splash_row, dict):
        panel_ids.extend(str(panel_id) for panel_id in pre_splash_row.get("panels", []) if panel_id)
    return panel_ids


def valid_point(point: object) -> bool:
    return (
        isinstance(point, list)
        and len(point) == 2
        and all(isinstance(value, (int, float)) for value in point)
    )


def point_on_segment(point: list[float], start: list[float], end: list[float]) -> bool:
    px, py = point
    x1, y1 = start
    x2, y2 = end
    cross = (py - y1) * (x2 - x1) - (px - x1) * (y2 - y1)
    if abs(cross) > 1e-6:
        return False
    return min(x1, x2) - 1e-6 <= px <= max(x1, x2) + 1e-6 and min(y1, y2) - 1e-6 <= py <= max(y1, y2) + 1e-6


def point_in_polygon(point: list[float], polygon: list[list[float]]) -> bool:
    for index, start in enumerate(polygon):
        end = polygon[(index + 1) % len(polygon)]
        if point_on_segment(point, start, end):
            return True

    px, py = point
    inside = False
    j = len(polygon) - 1
    for i, current in enumerate(polygon):
        xi, yi = current
        xj, yj = polygon[j]
        intersects = (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-9) + xi
        if intersects:
            inside = not inside
        j = i
    return inside


def safe_area_points(safe_area: object) -> list[list[float]]:
    if not isinstance(safe_area, dict):
        return []
    if safe_area.get("type", "polygon") == "rect":
        rect = safe_area.get("rect")
        if (
            isinstance(rect, list)
            and len(rect) == 4
            and all(isinstance(value, (int, float)) for value in rect)
        ):
            x, y, width, height = rect
            return [[x, y], [x + width, y], [x + width, y + height], [x, y + height]]
    points = safe_area.get("points")
    if isinstance(points, list):
        return points
    return []


def validate_crop_safety(
    page_id: str,
    panel_id: str,
    polygon: dict,
    panel: dict | None,
    panel_points: list[list[float]],
    errors: list[str],
) -> None:
    panel_crop_safety = panel.get("crop_safety") if isinstance(panel, dict) else None
    if not isinstance(panel_crop_safety, dict):
        errors.append(f"Panel {panel_id} has resolved polygon geometry but missing crop_safety")
        return

    polygon_safe_area = polygon.get("safe_area")
    panel_safe_area = panel_crop_safety.get("safe_area")
    safe_area = polygon_safe_area or panel_safe_area
    if not isinstance(safe_area, dict):
        errors.append(f"Panel {panel_id} polygon missing safe_area for crop-safe composition")
        return

    safe_points = safe_area_points(safe_area)
    if not isinstance(safe_points, list) or len(safe_points) < 3:
        errors.append(f"Panel {panel_id} safe_area must be a polygon or rect with at least 3 points")
    else:
        for point in safe_points:
            if not valid_point(point):
                errors.append(f"Panel {panel_id} safe_area has invalid point: {point}")
                continue
            if not point_in_polygon(point, panel_points):
                errors.append(f"Panel {panel_id} safe_area point falls outside panel polygon: {point}")

    focal_subjects = panel_crop_safety.get("focal_subjects")
    must_not_crop = panel_crop_safety.get("must_not_crop")
    crop_allowed = panel_crop_safety.get("crop_allowed")
    if not isinstance(focal_subjects, list) or not any(str(item).strip() for item in focal_subjects):
        errors.append(f"Panel {panel_id} crop_safety.focal_subjects must list protected story subjects")
    if not isinstance(must_not_crop, list) or not any(str(item).strip() for item in must_not_crop):
        errors.append(f"Panel {panel_id} crop_safety.must_not_crop must list protected faces, hands, props, or action contact points")
    if not isinstance(crop_allowed, list) or not any(str(item).strip() for item in crop_allowed):
        errors.append(f"Panel {panel_id} crop_safety.crop_allowed must list background/atmosphere regions that edges may crop")

    prompt = content_prompt_for(panel if isinstance(panel, dict) else {}).lower()
    if "safe area" not in prompt and "fully inside" not in prompt and "do not crop" not in prompt:
        errors.append(f"Panel {panel_id} prompt must state how key subjects stay inside the safe area")


def validate_layout_geometry(page: dict, page_panel_ids: set[str], errors: list[str]) -> None:
    page_id = page.get("page_id", "unknown_page")
    layout_backend = page.get("layout_backend")
    layout_grid = page.get("layout_grid")
    if layout_backend in {"cut_tree", "comfyui_panels"} and not isinstance(layout_grid, dict):
        errors.append(f"Page {page_id} uses {layout_backend} but has no layout_grid object")
        return
    if not isinstance(layout_grid, dict):
        return

    backend = layout_grid.get("backend") or layout_backend
    layout_cuts = layout_grid.get("layout_cuts", [])
    panel_polygons = layout_grid.get("panel_polygons", [])
    reading_order = layout_grid.get("reading_order", [])
    if backend in {"cut_tree", "comfyui_panels"} and not layout_cuts and not panel_polygons:
        errors.append(f"Page {page_id} uses {backend} but has no layout_cuts or panel_polygons")
    if reading_order:
        reading_order_ids = [str(panel_id) for panel_id in reading_order if panel_id]
        for panel_id in reading_order_ids:
            if panel_id not in page_panel_ids:
                errors.append(f"Page {page_id} reading_order references unknown panel: {panel_id}")
        for panel_id in sorted(page_panel_ids - set(reading_order_ids)):
            errors.append(f"Page {page_id} panel missing from reading_order: {panel_id}")
    if panel_polygons:
        polygon_ids: list[str] = []
        panels_by_id = {
            str(panel.get("panel_id")): panel
            for panel in page.get("panels", [])
            if isinstance(panel, dict) and panel.get("panel_id")
        }
        for index, polygon in enumerate(panel_polygons, start=1):
            if not isinstance(polygon, dict):
                errors.append(f"Page {page_id} panel_polygons[{index}] is not an object")
                continue
            panel_id = str(polygon.get("panel_id", ""))
            points = polygon.get("points")
            if not panel_id:
                errors.append(f"Page {page_id} panel_polygons[{index}] missing panel_id")
                continue
            polygon_ids.append(panel_id)
            if panel_id not in page_panel_ids:
                errors.append(f"Page {page_id} panel_polygons[{index}] references unknown panel: {panel_id}")
            if not isinstance(points, list) or len(points) < 3:
                errors.append(f"Page {page_id} polygon for {panel_id} must have at least 3 points")
                continue
            for point in points:
                if not valid_point(point):
                    errors.append(f"Page {page_id} polygon for {panel_id} has invalid point: {point}")
                    break
            else:
                validate_crop_safety(page_id, panel_id, polygon, panels_by_id.get(panel_id), points, errors)
        for panel_id in sorted(page_panel_ids - set(polygon_ids)):
            errors.append(f"Page {page_id} panel missing from panel_polygons: {panel_id}")
        for panel_id in sorted(set(polygon_ids)):
            if polygon_ids.count(panel_id) > 1:
                errors.append(f"Page {page_id} panel_polygons repeats panel: {panel_id}")


def ref_image_path(ref_image: object) -> str:
    if isinstance(ref_image, str):
        return ref_image
    if not isinstance(ref_image, dict):
        return ""
    for key in ("reference_image", "path", "image", "url"):
        value = ref_image.get(key)
        if value:
            return str(value)
    return ""


def approved_prop_refs(data: dict) -> dict[str, set[str]]:
    refs: dict[str, set[str]] = {}
    for prop in data.get("props", []):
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


def approved_location_refs(data: dict) -> dict[str, set[str]]:
    refs: dict[str, set[str]] = {}
    for location in data.get("locations", []):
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


def panel_subject_ids(panel: dict, keys: tuple[str, ...]) -> set[str]:
    values: set[str] = set()
    for key in keys:
        value = panel.get(key)
        if isinstance(value, str):
            values.add(value)
        elif isinstance(value, list):
            values.update(str(item) for item in value if item)
    return values


def approved_character_refs(data: dict) -> dict[str, set[str]]:
    refs: dict[str, set[str]] = {}
    for character in data.get("characters", []):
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


IDENTITY_REF_PURPOSES = {"identity", "identity_reference", "turnaround"}
IDENTITY_REF_TYPES = {"identity", "turnaround"}
REQUIRED_IDENTITY_VIEWS = {"front", "three_quarter"}
FULL_BODY_CROPS = {"full_body", "full-body", "full body"}
NEUTRAL_CAMERAS = {"eye_level_orthographic", "eye_level", "orthographic", "neutral_eye_level"}
NEUTRAL_BACKGROUNDS = {"plain_light_gray", "plain_gray", "plain_white", "white", "light_gray"}
NEUTRAL_POSES = {"neutral_standing", "neutral", "a_pose", "t_pose", "relaxed_standing"}

ABSTRACT_FORCE_TERMS = {
    "abstract force",
    "allegory",
    "death",
    "disease",
    "fate",
    "fear",
    "fever",
    "grief",
    "illness",
    "memory",
    "personification",
    "personified",
    "pneumonia",
    "sickness",
    "unseen stranger",
}
LITERALIZATION_RISK_TERMS = {
    "bright red hand",
    "bright red hands",
    "colored fist",
    "colored fists",
    "colored glove",
    "colored gloves",
    "costumed villain",
    "glowing eyes",
    "monster hand",
    "monster hands",
    "red fist",
    "red fists",
    "red glove",
    "red gloves",
    "red hand",
    "red hands",
}


def normalized_view(ref_image: dict) -> str:
    view = str(ref_image.get("view", "")).lower().replace("-", "_").replace(" ", "_")
    if view in {"front_fullbody", "front_full_body", "front"}:
        return "front"
    if view in {"three_quarter_fullbody", "three_quarter_full_body", "three_quarter", "3qtr", "three_quarter_view"}:
        return "three_quarter"
    if view in {"profile_fullbody", "profile_full_body", "profile", "side"}:
        return "profile"
    return view


def is_identity_ref(ref_image: object) -> bool:
    if not isinstance(ref_image, dict):
        return False
    purpose = str(ref_image.get("purpose", "")).lower()
    ref_type = str(ref_image.get("ref_type", "")).lower()
    view = normalized_view(ref_image)
    return purpose in IDENTITY_REF_PURPOSES or ref_type in IDENTITY_REF_TYPES or view in REQUIRED_IDENTITY_VIEWS


def frame_value(ref_image: dict, key: str) -> object:
    frame = ref_image.get("frame")
    if isinstance(frame, dict) and key in frame:
        return frame.get(key)
    return ref_image.get(key)


def numeric_frame_value(ref_image: dict, key: str) -> float | None:
    value = frame_value(ref_image, key)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def character_ref_spec_errors(character: dict, require_identity_refs: bool) -> list[str]:
    errors: list[str] = []
    character_id = character.get("id", "unknown_character")
    approved_identity_refs = [
        ref
        for ref in character.get("ref_images", [])
        if isinstance(ref, dict) and ref.get("approved") is True and is_identity_ref(ref)
    ]
    views = {normalized_view(ref) for ref in approved_identity_refs}
    missing_views = REQUIRED_IDENTITY_VIEWS - views
    if require_identity_refs and missing_views:
        errors.append(
            f"Character {character_id} missing approved identity ref views: {', '.join(sorted(missing_views))}"
        )

    identity_frames: list[tuple[str, dict]] = []
    for ref in approved_identity_refs:
        view = normalized_view(ref)
        frame = ref.get("frame")
        if require_identity_refs and not isinstance(frame, dict):
            errors.append(f"Character {character_id} {view} identity ref missing frame metadata")
            continue
        if not isinstance(frame, dict):
            continue

        path = ref_image_path(ref) or f"{view} ref"
        canvas = frame.get("canvas")
        crop = str(frame.get("crop", "")).lower().replace("_", " ")
        camera = str(frame.get("camera", "")).lower()
        background = str(frame.get("background", "")).lower()
        pose = str(frame.get("pose", "")).lower()
        lighting = frame.get("lighting")
        head_top = numeric_frame_value(ref, "head_top")
        feet_baseline = numeric_frame_value(ref, "feet_baseline")
        body_height_ratio = numeric_frame_value(ref, "body_height_ratio")

        if require_identity_refs and not canvas:
            errors.append(f"Character {character_id} {path} missing frame.canvas")
        if require_identity_refs and crop not in FULL_BODY_CROPS:
            errors.append(f"Character {character_id} {path} identity ref must use full_body crop")
        if require_identity_refs and camera not in NEUTRAL_CAMERAS:
            errors.append(f"Character {character_id} {path} identity ref must use a neutral eye-level camera")
        if require_identity_refs and background not in NEUTRAL_BACKGROUNDS:
            errors.append(f"Character {character_id} {path} identity ref should use a plain light background")
        if require_identity_refs and pose not in NEUTRAL_POSES:
            errors.append(f"Character {character_id} {path} identity ref should use neutral_standing pose")
        if require_identity_refs and not lighting:
            errors.append(f"Character {character_id} {path} missing frame.lighting")
        if require_identity_refs and head_top is None:
            errors.append(f"Character {character_id} {path} missing numeric frame.head_top")
        if require_identity_refs and feet_baseline is None:
            errors.append(f"Character {character_id} {path} missing numeric frame.feet_baseline")
        if require_identity_refs and body_height_ratio is None:
            errors.append(f"Character {character_id} {path} missing numeric frame.body_height_ratio")
        if head_top is not None and not 0.06 <= head_top <= 0.16:
            errors.append(f"Character {character_id} {path} frame.head_top should stay near 0.10")
        if feet_baseline is not None and not 0.88 <= feet_baseline <= 0.96:
            errors.append(f"Character {character_id} {path} frame.feet_baseline should stay near 0.92")
        if body_height_ratio is not None and not 0.74 <= body_height_ratio <= 0.88:
            errors.append(f"Character {character_id} {path} frame.body_height_ratio should stay near 0.82")
        identity_frames.append((path, frame))

    if require_identity_refs and len(identity_frames) >= 2:
        base_path, base_frame = identity_frames[0]
        for path, frame in identity_frames[1:]:
            for key in ("canvas", "crop", "camera", "background", "lighting"):
                if frame.get(key) != base_frame.get(key):
                    errors.append(
                        f"Character {character_id} identity refs must keep the same frame.{key}: "
                        f"{base_path} != {path}"
                    )
            for key in ("head_top", "feet_baseline", "body_height_ratio"):
                base_value = numeric_frame_value({"frame": base_frame}, key)
                value = numeric_frame_value({"frame": frame}, key)
                if base_value is not None and value is not None and abs(base_value - value) > 0.03:
                    errors.append(
                        f"Character {character_id} identity refs have mismatched frame.{key}: "
                        f"{base_path}={base_value}, {path}={value}"
                    )
    return errors


DETAIL_BALANCE_POSITIVE = (
    "focal hierarchy",
    "readable focal",
    "clear focal",
    "primary read",
    "layered foreground",
    "layered texture",
    "believable lived-in",
    "rich atmospheric",
    "dense but organized",
    "secondary details subordinate",
    "meaningful",
    "consistent perspective",
    "clear light direction",
    "clear light path",
    "consistent sunlight",
    "clean readable",
)

DETAIL_BALANCE_NEGATIVE = (
    "unreadable composition",
    "unreadable focal point",
    "equal-detail everywhere",
    "random unrelated",
    "random clutter",
    "impossible object",
    "warped furniture",
    "inconsistent perspective",
    "inconsistent light",
    "nonsensical prop",
    "fused object",
)

TEXT_BAN_TERMS = (
    "no text",
    "no letters",
    "no captions",
    "no speech bubbles",
    "no sound effects",
    "no signs",
    "no watermark",
)

SIZE_ANCHOR_TERMS = (
    "palm-sized",
    "fits in one hand",
    "one hand",
    "smaller than",
    "beside matchbox",
    "for scale",
    "teacup",
    "matchbox",
    "pocket-sized",
)


def validate(data: dict, require_character_refs: bool = False) -> list[str]:
    errors: list[str] = []
    require(isinstance(data.get("project"), dict), "Missing object: project", errors)
    require(isinstance(data.get("characters"), list), "Missing list: characters", errors)
    require(isinstance(data.get("locations"), list), "Missing list: locations", errors)
    require(isinstance(data.get("pages"), list), "Missing list: pages", errors)

    character_ids = {item.get("id") for item in data.get("characters", []) if isinstance(item, dict)}
    approved_refs_by_character = approved_character_refs(data)
    location_by_id = {
        str(item.get("id")): item
        for item in data.get("locations", [])
        if isinstance(item, dict) and item.get("id")
    }
    approved_refs_by_location = approved_location_refs(data)
    props = data.get("props", [])
    prop_ids = {item.get("id") for item in props if isinstance(item, dict)}
    approved_refs_by_prop = approved_prop_refs(data)
    core_prop_ids = {
        str(item.get("id"))
        for item in props
        if isinstance(item, dict)
        and item.get("id")
        and (item.get("core") is True or item.get("signature") is True or item.get("production_required") is True)
    }
    if require_character_refs:
        for prop_id in sorted(core_prop_ids):
            if not approved_refs_by_prop.get(prop_id):
                errors.append(f"Core prop {prop_id} has no approved production ref_images")
    if require_character_refs:
        for character in data.get("characters", []):
            if isinstance(character, dict):
                errors.extend(character_ref_spec_errors(character, require_identity_refs=True))
    location_ids = {item.get("id") for item in data.get("locations", []) if isinstance(item, dict)}
    location_by_id = {
        str(item.get("id")): item
        for item in data.get("locations", [])
        if isinstance(item, dict) and item.get("id")
    }
    approved_refs_by_location = approved_location_refs(data)
    source_beat_ids = {item.get("beat_id") for item in data.get("source_beats", []) if isinstance(item, dict)}
    page_ids: set[str] = set()
    panel_ids: set[str] = set()

    for page_index, page in enumerate(data.get("pages", []), start=1):
        if not isinstance(page, dict):
            errors.append(f"Page {page_index} is not an object")
            continue
        page_id = page.get("page_id")
        require(bool(page_id), f"Page {page_index} missing page_id", errors)
        if page_id in page_ids:
            errors.append(f"Duplicate page_id: {page_id}")
        page_ids.add(page_id)

        panels = page.get("panels")
        require(isinstance(panels, list), f"Page {page_id} missing panels list", errors)
        page_panel_ids: set[str] = set()
        page_director = page.get("page_director")
        if not isinstance(page_director, dict):
            errors.append(f"Page {page_id} missing page_director")
        else:
            for key in (
                "page_purpose",
                "emotional_curve",
                "dominant_page_read",
                "rhythm",
                "layout_intent",
                "reader_eye_path",
                "page_turn_strategy",
            ):
                if not page_director.get(key):
                    errors.append(f"Page {page_id} page_director missing {key}")
        for panel_index, panel in enumerate(panels or [], start=1):
            if not isinstance(panel, dict):
                errors.append(f"Panel {page_id}/{panel_index} is not an object")
                continue
            panel_id = panel.get("panel_id")
            require(bool(panel_id), f"Panel {page_id}/{panel_index} missing panel_id", errors)
            if panel_id in panel_ids:
                errors.append(f"Duplicate panel_id: {panel_id}")
            panel_ids.add(panel_id)
            page_panel_ids.add(panel_id)
            panel_director = panel.get("panel_director")
            if not isinstance(panel_director, dict):
                errors.append(f"Panel {panel_id} missing panel_director")
            else:
                for key in (
                    "primary_read",
                    "camera_choice",
                    "acting_note",
                    "action_causality",
                    "safe_area_plan",
                    "scene_anchor",
                    "crop_strategy",
                    "reference_priority",
                    "render_risks",
                ):
                    if not panel_director.get(key):
                        errors.append(f"Panel {panel_id} panel_director missing {key}")

            for beat_id in panel.get("source_beat_ids", []):
                if source_beat_ids and beat_id not in source_beat_ids:
                    errors.append(f"Panel {panel_id} references unknown source beat: {beat_id}")
            for char_id in panel.get("characters", []):
                if char_id not in character_ids:
                    errors.append(f"Panel {panel_id} references unknown character: {char_id}")
            panel_props = panel_subject_ids(
                panel,
                ("props", "core_props", "signature_props", "primary_props", "important_props", "motifs", "core_motifs"),
            )
            panel_foreshadowing = panel.get("foreshadowing")
            if isinstance(panel_foreshadowing, dict) and panel_foreshadowing.get("motif_id"):
                panel_props.add(str(panel_foreshadowing["motif_id"]))
            for prop_id in sorted(panel_props):
                if prop_ids and prop_id not in prop_ids:
                    errors.append(f"Panel {panel_id} references unknown prop/motif: {prop_id}")
            panel_character_refs = panel.get("character_refs", [])
            if panel_character_refs is None:
                panel_character_refs = []
            if not isinstance(panel_character_refs, list):
                errors.append(f"Panel {panel_id} character_refs must be a list")
                panel_character_refs = []
            panel_characters = set(panel.get("characters", []))
            refs_by_character: dict[str, set[str]] = {}
            for ref_index, ref in enumerate(panel_character_refs, start=1):
                if isinstance(ref, str):
                    character_id = ""
                    reference_image = ref
                elif isinstance(ref, dict):
                    character_id = str(ref.get("character_id", "") or ref.get("id", ""))
                    reference_image = ref_image_path(ref)
                else:
                    errors.append(f"Panel {panel_id} character_refs[{ref_index}] must be an object or path string")
                    continue
                if not reference_image:
                    errors.append(f"Panel {panel_id} character_refs[{ref_index}] missing reference image path")
                    continue
                if not character_id:
                    errors.append(f"Panel {panel_id} character_refs[{ref_index}] missing character_id")
                    continue
                if character_id not in character_ids:
                    errors.append(f"Panel {panel_id} character_refs[{ref_index}] references unknown character: {character_id}")
                    continue
                if character_id not in panel_characters:
                    errors.append(
                        f"Panel {panel_id} character_refs[{ref_index}] points to {character_id}, "
                        "but that character is not listed in panel.characters"
                    )
                if reference_image not in approved_refs_by_character.get(character_id, set()):
                    errors.append(
                        f"Panel {panel_id} character_refs[{ref_index}] uses an unapproved reference image "
                        f"for {character_id}: {reference_image}"
                    )
                refs_by_character.setdefault(character_id, set()).add(reference_image)
            if require_character_refs:
                for char_id in sorted(panel_characters):
                    if not approved_refs_by_character.get(str(char_id)):
                        errors.append(f"Character {char_id} has no approved ref_images for production rendering")
                    if str(char_id) not in refs_by_character:
                        errors.append(f"Panel {panel_id} missing character_refs for {char_id}")
            panel_prop_refs = panel.get("prop_refs", [])
            if panel_prop_refs is None:
                panel_prop_refs = []
            if not isinstance(panel_prop_refs, list):
                errors.append(f"Panel {panel_id} prop_refs must be a list")
                panel_prop_refs = []
            refs_by_prop: dict[str, set[str]] = {}
            for ref_index, ref in enumerate(panel_prop_refs, start=1):
                if isinstance(ref, str):
                    prop_id = ""
                    reference_image = ref
                elif isinstance(ref, dict):
                    prop_id = str(ref.get("prop_id", "") or ref.get("motif_id", "") or ref.get("id", ""))
                    reference_image = ref_image_path(ref)
                else:
                    errors.append(f"Panel {panel_id} prop_refs[{ref_index}] must be an object or path string")
                    continue
                if not reference_image:
                    errors.append(f"Panel {panel_id} prop_refs[{ref_index}] missing reference image path")
                    continue
                if not prop_id:
                    errors.append(f"Panel {panel_id} prop_refs[{ref_index}] missing prop_id or motif_id")
                    continue
                if prop_ids and prop_id not in prop_ids:
                    errors.append(f"Panel {panel_id} prop_refs[{ref_index}] references unknown prop/motif: {prop_id}")
                    continue
                if panel_props and prop_id not in panel_props:
                    errors.append(
                        f"Panel {panel_id} prop_refs[{ref_index}] points to {prop_id}, "
                        "but that prop/motif is not listed in the panel"
                    )
                if approved_refs_by_prop and reference_image not in approved_refs_by_prop.get(prop_id, set()):
                    errors.append(
                        f"Panel {panel_id} prop_refs[{ref_index}] uses an unapproved reference image "
                        f"for {prop_id}: {reference_image}"
                    )
                refs_by_prop.setdefault(prop_id, set()).add(reference_image)
            if require_character_refs:
                for prop_id in sorted(panel_props & core_prop_ids):
                    if not approved_refs_by_prop.get(prop_id):
                        errors.append(f"Core prop {prop_id} has no approved ref_images for production rendering")
                    if prop_id not in refs_by_prop:
                        errors.append(f"Panel {panel_id} missing prop_refs for core prop {prop_id}")
            loc_id = panel.get("location_id")
            if loc_id and loc_id not in location_ids:
                errors.append(f"Panel {panel_id} references unknown location: {loc_id}")
            scene_continuity = panel.get("scene_continuity")
            has_dialogue_or_close_character = bool(panel.get("dialogue") or camera_for(panel).get("shot_size") in {"medium", "close_up", "extreme_close_up"})
            if loc_id and has_dialogue_or_close_character:
                if not isinstance(scene_continuity, dict):
                    errors.append(f"Panel {panel_id} needs scene_continuity so the background/location does not disappear")
                else:
                    required_keys = ("location_anchor", "persistent_elements", "camera_position")
                    for key in required_keys:
                        value = scene_continuity.get(key)
                        if not value:
                            errors.append(f"Panel {panel_id} scene_continuity missing {key}")
                    prompt_text = content_prompt_for(panel).lower()
                    location = location_by_id.get(str(loc_id), {})
                    anchors = []
                    prompt_anchor = location.get("prompt_anchor")
                    if prompt_anchor:
                        anchors.append(str(prompt_anchor))
                    for anchor in location.get("visual_anchors", []):
                        anchors.append(str(anchor))
                    persistent = scene_continuity.get("persistent_elements", [])
                    if isinstance(persistent, list):
                        anchors.extend(str(item) for item in persistent)
                    anchor_hits = [anchor for anchor in anchors if anchor and anchor.lower() in prompt_text]
                    if anchors and len(anchor_hits) < 1:
                        errors.append(f"Panel {panel_id} prompt must repeat at least one location anchor to prevent scene dropout")
            panel_location_refs = panel.get("location_refs", [])
            if panel_location_refs is None:
                panel_location_refs = []
            if not isinstance(panel_location_refs, list):
                errors.append(f"Panel {panel_id} location_refs must be a list")
                panel_location_refs = []
            refs_by_location: dict[str, set[str]] = {}
            for ref_index, ref in enumerate(panel_location_refs, start=1):
                if isinstance(ref, str):
                    location_ref_id = ""
                    reference_image = ref
                elif isinstance(ref, dict):
                    location_ref_id = str(ref.get("location_id", "") or ref.get("id", ""))
                    reference_image = ref_image_path(ref)
                else:
                    errors.append(f"Panel {panel_id} location_refs[{ref_index}] must be an object or path string")
                    continue
                if not reference_image:
                    errors.append(f"Panel {panel_id} location_refs[{ref_index}] missing reference image path")
                    continue
                if not location_ref_id:
                    errors.append(f"Panel {panel_id} location_refs[{ref_index}] missing location_id")
                    continue
                if location_ref_id not in location_ids:
                    errors.append(f"Panel {panel_id} location_refs[{ref_index}] references unknown location: {location_ref_id}")
                    continue
                if loc_id and location_ref_id != str(loc_id):
                    errors.append(
                        f"Panel {panel_id} location_refs[{ref_index}] points to {location_ref_id}, "
                        "but panel.location_id is different"
                    )
                if approved_refs_by_location and reference_image not in approved_refs_by_location.get(location_ref_id, set()):
                    errors.append(
                        f"Panel {panel_id} location_refs[{ref_index}] uses an unapproved reference image "
                        f"for {location_ref_id}: {reference_image}"
                    )
                refs_by_location.setdefault(location_ref_id, set()).add(reference_image)
            if require_character_refs and loc_id and approved_refs_by_location.get(str(loc_id)) and str(loc_id) not in refs_by_location:
                errors.append(f"Panel {panel_id} missing location_refs for {loc_id}")
            pacing_weight = panel.get("pacing_weight")
            if pacing_weight is not None and not isinstance(pacing_weight, int):
                errors.append(f"Panel {panel_id} pacing_weight must be an integer")
            if isinstance(pacing_weight, int) and not 1 <= pacing_weight <= 5:
                errors.append(f"Panel {panel_id} pacing_weight should be from 1 to 5")
            camera = panel.get("camera")
            if camera is not None and not isinstance(camera, dict):
                errors.append(f"Panel {panel_id} camera must be an object")
            if isinstance(camera, dict):
                for key in ("shot_size", "angle", "viewpoint"):
                    if not camera.get(key):
                        errors.append(f"Panel {panel_id} camera missing {key}")
            if not panel.get("adaptation_decision"):
                errors.append(f"Panel {panel_id} missing adaptation_decision")
            if not panel.get("lettering_space"):
                errors.append(f"Panel {panel_id} missing lettering_space")
            if panel.get("adaptation_decision") == "dialogue" and not panel.get("dialogue"):
                errors.append(f"Panel {panel_id} marked dialogue but has no dialogue")
            if panel.get("beat_type") in {"escalation", "reversal"} and panel.get("action"):
                action_bridge = panel.get("action_bridge")
                if not isinstance(action_bridge, dict):
                    errors.append(f"Panel {panel_id} should include action_bridge for action continuity")
            if not panel.get("director_reason"):
                errors.append(f"Panel {panel_id} missing director_reason")
            for dialogue in panel.get("dialogue", []):
                speaker_id = dialogue.get("speaker_id") if isinstance(dialogue, dict) else None
                if speaker_id and speaker_id not in character_ids:
                    errors.append(f"Panel {panel_id} dialogue references unknown speaker: {speaker_id}")
                text = dialogue.get("text", "") if isinstance(dialogue, dict) else ""
                if len(text) > 80:
                    errors.append(f"Panel {panel_id} dialogue may be too long for one bubble")
                source = dialogue.get("source") if isinstance(dialogue, dict) else None
                if source == "invented_from_subtext" and not dialogue.get("intention"):
                    errors.append(f"Panel {panel_id} invented dialogue needs an intention")

        validate_layout_geometry(page, page_panel_ids, errors)
        if isinstance(page_director, dict) and page_director.get("anchor_panel_id"):
            anchor_panel_id = str(page_director.get("anchor_panel_id"))
            if anchor_panel_id not in page_panel_ids:
                errors.append(f"Page {page_id} page_director.anchor_panel_id references unknown panel: {anchor_panel_id}")
        layout_grid = page.get("layout_grid")
        layout_has_resolved_geometry = (
            isinstance(layout_grid, dict)
            and (layout_grid.get("panel_polygons") or layout_grid.get("reading_order"))
        )
        layout_panel_ids = [] if layout_has_resolved_geometry else collect_layout_panel_ids(layout_grid)
        if layout_panel_ids:
            layout_panel_id_set = set(layout_panel_ids)
            for layout_panel_id in layout_panel_id_set:
                if layout_panel_id not in page_panel_ids:
                    errors.append(f"Page {page_id} layout_grid references unknown panel: {layout_panel_id}")
            missing_from_layout = page_panel_ids - layout_panel_id_set
            for missing_panel_id in sorted(missing_from_layout):
                errors.append(f"Page {page_id} panel missing from layout_grid: {missing_panel_id}")
            for layout_panel_id in sorted(layout_panel_id_set):
                if layout_panel_ids.count(layout_panel_id) > 1:
                    errors.append(f"Page {page_id} layout_grid repeats panel: {layout_panel_id}")

    planners = data.get("storytelling_planners")
    if isinstance(planners, dict):
        for chain in planners.get("foreshadow_chains", []):
            if not isinstance(chain, dict):
                continue
            motif_id = chain.get("motif_id", "unknown_motif")
            for plant in chain.get("plants", []):
                if not isinstance(plant, dict):
                    continue
                plant_panel_id = plant.get("panel_id")
                if plant_panel_id and plant_panel_id not in panel_ids:
                    errors.append(f"Foreshadow chain {motif_id} references unknown panel: {plant_panel_id}")

    return errors


def quality_warnings(data: dict) -> list[str]:
    warnings: list[str] = []
    pages = data.get("pages", [])
    if not isinstance(pages, list):
        return warnings

    planners = data.get("storytelling_planners")
    has_foreshadow_chain = False
    if isinstance(planners, dict):
        has_foreshadow_chain = bool(planners.get("foreshadow_chains"))
    else:
        warnings.append("Missing storytelling_planners; shot, pacing, foreshadow, and text-image planning may be underdeveloped")

    all_panels: list[dict] = []
    approved_refs_by_character = approved_character_refs(data)
    location_by_id = {
        str(item.get("id")): item
        for item in data.get("locations", [])
        if isinstance(item, dict) and item.get("id")
    }
    approved_refs_by_location = approved_location_refs(data)
    character_ids = {str(item.get("id")) for item in data.get("characters", []) if isinstance(item, dict) and item.get("id")}
    character_by_id = {
        str(item.get("id")): item
        for item in data.get("characters", [])
        if isinstance(item, dict) and item.get("id")
    }
    prop_by_id = {
        str(item.get("id")): item
        for item in data.get("props", [])
        if isinstance(item, dict) and item.get("id")
    }
    approved_refs_by_prop = approved_prop_refs(data)
    core_prop_ids = {
        prop_id
        for prop_id, prop in prop_by_id.items()
        if prop.get("core") is True or prop.get("signature") is True or prop.get("production_required") is True
    }
    for prop_id in sorted(core_prop_ids):
        if not approved_refs_by_prop.get(prop_id):
            warnings.append(f"Core prop/motif {prop_id} has no approved production ref_images")
    for char_id in sorted(character_ids):
        if not approved_refs_by_character.get(char_id):
            warnings.append(f"Character {char_id} has no approved ref_images; render consistency is not production-ready")
        else:
            spec_warnings = character_ref_spec_errors(character_by_id[char_id], require_identity_refs=False)
            for warning in spec_warnings:
                warnings.append(f"{warning}; reference sheet may drift across panels")
            identity_views = {
                normalized_view(ref)
                for ref in character_by_id[char_id].get("ref_images", [])
                if isinstance(ref, dict) and ref.get("approved") is True and is_identity_ref(ref)
            }
            missing_identity_views = REQUIRED_IDENTITY_VIEWS - identity_views
            if missing_identity_views:
                warnings.append(
                    f"Character {char_id} lacks approved identity views "
                    f"({', '.join(sorted(missing_identity_views))}); production reference sheet is incomplete"
                )
    page_panel_counts: list[int] = []
    for page in pages:
        if not isinstance(page, dict):
            continue
        page_id = page.get("page_id", "unknown_page")
        panels = [panel for panel in page.get("panels", []) if isinstance(panel, dict)]
        page_panel_counts.append(len(panels))
        all_panels.extend(panels)

        warn(bool(page.get("pacing_class")), f"Page {page_id} missing pacing_class", warnings)
        warn(bool(page.get("information_density")), f"Page {page_id} missing information_density", warnings)
        if len(panels) >= 4:
            shot_sizes = {camera_for(panel).get("shot_size") for panel in panels}
            angles = {camera_for(panel).get("angle") for panel in panels}
            viewpoints = {camera_for(panel).get("viewpoint") for panel in panels}
            variety_count = len(shot_sizes - {None}) + len(angles - {None}) + len(viewpoints - {None})
            warn(variety_count >= 6, f"Page {page_id} may have weak shot variety", warnings)

        page_density = page.get("information_density")
        if page_density == "high" and len(panels) <= 3:
            warnings.append(f"Page {page_id} is marked high density but has only {len(panels)} panels; check hierarchy")
        previous_location_id = ""
        for panel in panels:
            panel_id = panel.get("panel_id", "unknown_panel")
            loc_id = str(panel.get("location_id", "") or "")
            if not loc_id:
                previous_location_id = ""
                continue
            scene_continuity = panel.get("scene_continuity")
            is_continuing_scene = bool(previous_location_id and previous_location_id == loc_id)
            is_dialogue_or_close = bool(panel.get("dialogue") or camera_for(panel).get("shot_size") in {"medium", "close_up", "extreme_close_up"})
            if is_continuing_scene and is_dialogue_or_close and not isinstance(scene_continuity, dict):
                warnings.append(f"Panel {panel_id} continues {loc_id} but lacks scene_continuity; scene may disappear")
            prompt_text = content_prompt_for(panel).lower()
            location = location_by_id.get(loc_id, {})
            anchors = []
            if location.get("prompt_anchor"):
                anchors.append(str(location.get("prompt_anchor")))
            anchors.extend(str(item) for item in location.get("visual_anchors", []))
            if anchors and not any(anchor.lower() in prompt_text for anchor in anchors):
                warnings.append(f"Panel {panel_id} prompt does not repeat a location anchor for {loc_id}")
            if approved_refs_by_location.get(loc_id):
                panel_location_ref_ids = {
                    str(ref.get("location_id") or ref.get("id"))
                    for ref in panel.get("location_refs", [])
                    if isinstance(ref, dict) and (ref.get("location_id") or ref.get("id"))
                }
                if loc_id not in panel_location_ref_ids:
                    warnings.append(f"Panel {panel_id} has approved location refs for {loc_id} but does not attach location_refs")
            previous_location_id = loc_id

    if len(page_panel_counts) >= 3 and len(set(page_panel_counts)) == 1:
        warnings.append("All pages have the same panel count; check for fixed pacing instead of dynamic pacing")

    if not all_panels:
        return warnings

    close_medium = 0
    cameras_seen = 0
    unusual_camera = 0
    for panel in all_panels:
        panel_id = panel.get("panel_id", "unknown_panel")
        panel_characters = [char_id for char_id in panel.get("characters", []) if char_id]
        if panel_characters:
            panel_ref_character_ids = {
                ref.get("character_id") or ref.get("id")
                for ref in panel.get("character_refs", [])
                if isinstance(ref, dict)
            }
            for char_id in panel_characters:
                if approved_refs_by_character.get(str(char_id)) and str(char_id) not in panel_ref_character_ids:
                    warnings.append(f"Panel {panel_id} contains {char_id} but does not attach approved character_refs")
        camera = camera_for(panel)
        shot_size = camera.get("shot_size")
        angle = camera.get("angle")
        viewpoint = camera.get("viewpoint")
        if shot_size or angle or viewpoint:
            cameras_seen += 1
        if shot_size in {"close_up", "medium"}:
            close_medium += 1
        if (
            shot_size in {"extreme_wide", "wide", "extreme_close_up", "insert", "over_the_shoulder", "silhouette"}
            or angle in {"low_angle", "high_angle", "dutch_angle", "profile", "back_view", "fisheye", "distorted_perspective"}
            or viewpoint in {"character_pov", "restricted"}
        ):
            unusual_camera += 1

        pacing_weight = panel.get("pacing_weight")
        is_high_intensity = (
            isinstance(pacing_weight, int)
            and pacing_weight >= 4
            or panel.get("beat_type") in {"reveal", "reversal", "escalation"}
        )
        if is_high_intensity:
            warn(
                bool(panel.get("shot_plan")) or (
                    shot_size in {"extreme_wide", "wide", "extreme_close_up", "insert", "over_the_shoulder", "silhouette"}
                    or angle in {"low_angle", "high_angle", "dutch_angle", "fisheye", "distorted_perspective"}
                    or viewpoint in {"character_pov", "restricted"}
                ),
                f"Panel {panel_id} is high-intensity but lacks a shot_plan or stronger camera choice",
                warnings,
            )

        info_density = panel.get("information_density")
        if isinstance(info_density, dict):
            warn(bool(info_density.get("primary_read")), f"Panel {panel_id} missing information_density.primary_read", warnings)
            if info_density.get("overload_risk") == "high":
                warnings.append(f"Panel {panel_id} has high overload_risk; consider splitting the beat")
        else:
            warnings.append(f"Panel {panel_id} missing information_density object")

        prompt_text = content_prompt_for(panel).lower()
        negative_text = str(panel.get("negative_prompt", "")).lower()
        missing_text_bans = [term for term in TEXT_BAN_TERMS if term not in negative_text]
        if missing_text_bans:
            warnings.append(
                f"Panel {panel_id} negative_prompt missing default text bans: {', '.join(missing_text_bans)}"
            )
        panel_props = panel_subject_ids(
            panel,
            ("props", "core_props", "signature_props", "primary_props", "important_props", "motifs", "core_motifs"),
        )
        foreshadowing = panel.get("foreshadowing")
        if isinstance(foreshadowing, dict) and foreshadowing.get("motif_id"):
            panel_props.add(str(foreshadowing["motif_id"]))
        panel_prop_ref_ids = {
            str(ref.get("prop_id") or ref.get("motif_id") or ref.get("id"))
            for ref in panel.get("prop_refs", [])
            if isinstance(ref, dict) and (ref.get("prop_id") or ref.get("motif_id") or ref.get("id"))
        }
        for prop_id in sorted(panel_props & core_prop_ids):
            prop = prop_by_id.get(prop_id, {})
            prop_text = " ".join(
                str(prop.get(key, ""))
                for key in ("name", "description", "prompt_anchor", "scale_anchor", "negative_anchor")
            ).lower()
            if prop_id not in panel_prop_ref_ids:
                warnings.append(f"Panel {panel_id} contains core prop/motif {prop_id} but does not attach prop_refs")
            if not any(term in f"{prompt_text} {prop_text}" for term in SIZE_ANCHOR_TERMS):
                warnings.append(
                    f"Panel {panel_id} core prop/motif {prop_id} should include a size anchor "
                    "(for example palm-sized, fits in one hand, or beside matchbox for scale)"
                )
            if "oversized" not in negative_text and "oversized" not in prop_text:
                warnings.append(f"Panel {panel_id} core prop/motif {prop_id} negative prompt should forbid oversized")
        symbolic_text = " ".join(
            str(panel.get(key, ""))
            for key in (
                "beat",
                "panel_purpose",
                "source_material_handling",
                "composition",
                "action",
                "director_reason",
                "content_prompt",
                "prompt",
            )
        ).lower()
        if any(term in symbolic_text for term in ABSTRACT_FORCE_TERMS) and any(
            term in symbolic_text for term in LITERALIZATION_RISK_TERMS
        ):
            warnings.append(
                f"Panel {panel_id} may literalize an abstract force with a high-risk visual prop/color; "
                "confirm it will not read as a random costumed character, or translate it through environment/body reaction"
            )
        believability = panel.get("believability")
        has_believability_field = isinstance(believability, dict) and bool(believability)
        has_detail_level = isinstance(believability, dict) and bool(believability.get("detail_level"))
        has_positive_detail_control = any(token in prompt_text for token in DETAIL_BALANCE_POSITIVE)
        has_negative_detail_control = any(token in negative_text for token in DETAIL_BALANCE_NEGATIVE)
        if not has_believability_field and not (has_positive_detail_control or has_negative_detail_control):
            warnings.append(
                f"Panel {panel_id} may lack detail-balance controls for focal hierarchy and believable props"
            )
        if has_believability_field and not has_detail_level:
            warnings.append(f"Panel {panel_id} believability should include detail_level: clean, natural, or rich_controlled")

        has_text = bool(panel.get("caption") or panel.get("dialogue"))
        if has_text:
            warn(
                bool(panel.get("text_image_relationship")),
                f"Panel {panel_id} has text but missing text_image_relationship",
                warnings,
            )

        if panel.get("beat_type") in {"reveal", "reversal"}:
            foreshadowing = panel.get("foreshadowing")
            has_panel_foreshadow = isinstance(foreshadowing, dict) and foreshadowing.get("role") in {
                "plant",
                "escalation",
                "payoff",
                "red_herring",
            }
            if not has_panel_foreshadow and not has_foreshadow_chain:
                warnings.append(f"Panel {panel_id} is a reveal/reversal with no foreshadowing link")

    if cameras_seen:
        ratio = close_medium / cameras_seen
        if cameras_seen >= 4 and ratio > 0.75:
            warnings.append(
                f"{ratio:.0%} of camera shots are close_up/medium; add wide, insert, POV, high/low angle, dutch, or distorted shots"
            )
        if cameras_seen >= 6 and unusual_camera < 2:
            warnings.append("Storyboard uses fewer than two non-default camera choices across 6+ panels")

    return warnings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("storyboard", type=Path)
    parser.add_argument(
        "--require-character-refs",
        action="store_true",
        help="Fail when character panels do not attach approved character reference images",
    )
    args = parser.parse_args()

    data = json.loads(args.storyboard.read_text(encoding="utf-8"))
    errors = validate(data, require_character_refs=args.require_character_refs)
    warnings = quality_warnings(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    for item in warnings:
        print(f"WARNING: {item}")
    print("Storyboard JSON looks valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
