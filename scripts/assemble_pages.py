#!/usr/bin/env python3
"""Assemble rendered panels into comic pages with lettering."""

from __future__ import annotations

import argparse
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from approval_gates import gate_is_approved

# ── Page geometry ──────────────────────────────────────────────
PAGE_W = 1800
PAGE_H = 2600
MARGIN = 40
GUTTER = 16
CONTENT_W = PAGE_W - 2 * MARGIN
CONTENT_H = PAGE_H - 2 * MARGIN
ASPECT_RATIO_MAP = {"16:9": 16 / 9, "3:2": 3 / 2, "2:3": 2 / 3, "9:16": 9 / 16, "1:1": 1.0}


def write_experiment_marker(output_dir: Path, storyboard_path: Path) -> None:
    (output_dir / "UNAPPROVED_EXPERIMENT.json").write_text(
        json.dumps(
            {
                "experimental": True,
                "approved_for_production": False,
                "reason": "page assembly ran before render_qa approval",
                "source_storyboard": str(storyboard_path.resolve()),
                "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

# ── Font setup ─────────────────────────────────────────────────
DIALOGUE_FONT_SIZE = 22
CAPTION_FONT_SIZE = 20
SFX_FONT_SIZE = 36
PAGE_NUM_FONT_SIZE = 18

def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Comic Sans MS Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Comic Sans MS.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/STHeiti Light.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


FONT_DIALOGUE = _load_font(DIALOGUE_FONT_SIZE)
FONT_DIALOGUE_BOLD = _load_font(DIALOGUE_FONT_SIZE, bold=True)
FONT_CAPTION = _load_font(CAPTION_FONT_SIZE)
FONT_SFX = _load_font(SFX_FONT_SIZE)
FONT_PAGE = _load_font(PAGE_NUM_FONT_SIZE)


# ── Layout engine ──────────────────────────────────────────────

def _positive_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def _allocate_pixels(total: int, weights: list[float]) -> list[int]:
    if not weights:
        return []
    clean_weights = [weight if weight > 0 else 0 for weight in weights]
    weight_total = sum(clean_weights)
    if weight_total <= 0:
        clean_weights = [1.0] * len(weights)
        weight_total = float(len(weights))

    sizes = [max(1, int(total * weight / weight_total)) for weight in clean_weights]
    delta = total - sum(sizes)
    index = 0
    while delta != 0 and sizes:
        slot = index % len(sizes)
        if delta > 0:
            sizes[slot] += 1
            delta -= 1
        elif sizes[slot] > 1:
            sizes[slot] -= 1
            delta += 1
        index += 1
        if index > len(sizes) * max(total, 1) * 2:
            break
    return sizes


def _panel_index_by_id(panels: list[dict]) -> dict[str, int]:
    return {
        str(panel.get("panel_id")): index
        for index, panel in enumerate(panels)
        if panel.get("panel_id")
    }


def _layout_row_specs(layout_grid: Any) -> list[dict[str, Any]]:
    if not isinstance(layout_grid, dict):
        return []
    specs: list[dict[str, Any]] = []
    pre_splash_row = layout_grid.get("pre_splash_row")
    if isinstance(pre_splash_row, dict):
        specs.append(pre_splash_row)
    rows = layout_grid.get("rows")
    if isinstance(rows, list):
        specs.extend(row for row in rows if isinstance(row, dict))
    return specs


def _row_height_weights(row_specs: list[dict[str, Any]]) -> list[float]:
    explicit: list[float | None] = [_positive_float(row.get("height_fraction")) for row in row_specs]
    specified_total = sum(value for value in explicit if value is not None)
    missing_count = sum(1 for value in explicit if value is None)
    if specified_total <= 0:
        return [1.0] * len(row_specs)
    if missing_count and specified_total < 1:
        auto_weight = (1 - specified_total) / missing_count
    else:
        auto_weight = 1.0
    return [value if value is not None else auto_weight for value in explicit]


def _column_weights(row_spec: dict[str, Any], panel_count: int) -> list[float]:
    columns = row_spec.get("columns")
    if isinstance(columns, list) and len(columns) == panel_count:
        weights = [_positive_float(value) or 0 for value in columns]
        if sum(weights) > 0:
            return weights
    return [1.0] * panel_count


def layout_page_from_grid_rows(page_data: dict, panels: list[dict]) -> list[dict[str, Any]]:
    """Use storyboard layout_grid rows/pre_splash_row when present."""
    row_specs = _layout_row_specs(page_data.get("layout_grid"))
    if not row_specs:
        return []

    panel_indices = _panel_index_by_id(panels)
    expected_ids = set(panel_indices)
    ordered_rows: list[list[str]] = []
    seen_ids: list[str] = []
    for row in row_specs:
        panel_ids = [str(panel_id) for panel_id in row.get("panels", []) if panel_id]
        if not panel_ids or any(panel_id not in panel_indices for panel_id in panel_ids):
            return []
        ordered_rows.append(panel_ids)
        seen_ids.extend(panel_ids)

    if set(seen_ids) != expected_ids or len(seen_ids) != len(set(seen_ids)):
        return []

    row_heights = _allocate_pixels(CONTENT_H - (len(ordered_rows) - 1) * GUTTER, _row_height_weights(row_specs))
    geometry: list[dict[str, Any]] = []
    y = MARGIN
    for row_spec, panel_ids, row_h in zip(row_specs, ordered_rows, row_heights):
        cell_widths = _allocate_pixels(
            CONTENT_W - (len(panel_ids) - 1) * GUTTER,
            _column_weights(row_spec, len(panel_ids)),
        )
        x = MARGIN
        for panel_id, cell_w in zip(panel_ids, cell_widths):
            geometry.append(
                {
                    "panel_index": panel_indices[panel_id],
                    "x": x,
                    "y": y,
                    "w": cell_w,
                    "h": row_h,
                }
            )
            x += cell_w + GUTTER
        y += row_h + GUTTER
    return geometry


def _valid_point(point: Any) -> bool:
    return (
        isinstance(point, list)
        and len(point) == 2
        and isinstance(point[0], (int, float))
        and isinstance(point[1], (int, float))
    )


def layout_page_from_polygons(page_data: dict, panels: list[dict]) -> list[dict[str, Any]]:
    """Use resolved polygon geometry; images are clipped to the polygon mask."""
    layout_grid = page_data.get("layout_grid")
    if not isinstance(layout_grid, dict):
        return []
    panel_polygons = layout_grid.get("panel_polygons")
    if not isinstance(panel_polygons, list):
        return []

    panel_indices = _panel_index_by_id(panels)
    expected_ids = set(panel_indices)
    page_size = layout_grid.get("page_size") if isinstance(layout_grid.get("page_size"), dict) else {}
    source_w = _positive_float(page_size.get("width")) or PAGE_W
    source_h = _positive_float(page_size.get("height")) or PAGE_H
    scale_x = PAGE_W / source_w
    scale_y = PAGE_H / source_h

    by_panel_id: dict[str, dict[str, Any]] = {}
    for polygon in panel_polygons:
        if not isinstance(polygon, dict) or not polygon.get("panel_id"):
            return []
        panel_id = str(polygon["panel_id"])
        points = polygon.get("points")
        if panel_id not in panel_indices or not isinstance(points, list) or len(points) < 3:
            return []
        scaled_points = [
            [int(round(point[0] * scale_x)), int(round(point[1] * scale_y))]
            for point in points
            if _valid_point(point)
        ]
        if len(scaled_points) != len(points):
            return []
        xs = [point[0] for point in scaled_points]
        ys = [point[1] for point in scaled_points]
        left = max(0, min(xs))
        top = max(0, min(ys))
        right = min(PAGE_W, max(xs))
        bottom = min(PAGE_H, max(ys))
        if right <= left or bottom <= top:
            return []
        by_panel_id[panel_id] = {
            "panel_index": panel_indices[panel_id],
            "x": left,
            "y": top,
            "w": right - left,
            "h": bottom - top,
            "polygon_points": scaled_points,
        }

    if set(by_panel_id) != expected_ids:
        return []

    reading_order = layout_grid.get("reading_order")
    if isinstance(reading_order, list) and set(str(panel_id) for panel_id in reading_order) == expected_ids:
        return [by_panel_id[str(panel_id)] for panel_id in reading_order]
    return [by_panel_id[str(panel.get("panel_id"))] for panel in panels if panel.get("panel_id")]

def _row_structure(panels: list[dict]) -> list[list[int]]:
    """Decide which panels go in which rows. Returns list of row panel-index lists."""
    n = len(panels)
    if n <= 2:
        return [list(range(n))]
    if n == 3:
        # Check if first or last panel is wide
        ar0 = panels[0].get("aspect_ratio", "2:3")
        ar2 = panels[2].get("aspect_ratio", "2:3")
        if ar0 in ("16:9", "3:2"):
            return [[0], [1, 2]]
        if ar2 in ("16:9", "3:2"):
            return [[0, 1], [2]]
        # Could be 2+1, 1+2, or 3 in a row
        ar1 = panels[1].get("aspect_ratio", "2:3")
        if ar1 in ("16:9", "3:2"):
            return [[0], [1], [2]]  # wide middle gets its own row
        return [[0, 1], [2]]
    if n == 4:
        return [[0, 1], [2, 3]]
    if n == 5:
        return [[0, 1], [2, 3, 4]]
    if n == 6:
        return [[0, 1], [2, 3], [4, 5]]
    if n == 7:
        return [[0, 1], [2, 3, 4], [5, 6]]
    if n == 8:
        return [[0, 1], [2, 3, 4], [5, 6, 7]]
    if n == 9:
        return [[0, 1, 2], [3, 4, 5], [6, 7, 8]]
    return [list(range(n))]


def _panel_cell_size(ar: str, row_height: int) -> tuple[int, int]:
    """Given a target row height, compute panel width preserving aspect ratio."""
    ratio = ASPECT_RATIO_MAP.get(ar, 2 / 3)
    cell_w = int(row_height * ratio)
    return cell_w, row_height


def layout_page_auto(panels: list[dict]) -> list[dict[str, Any]]:
    """Compute pixel geometry for each panel, preserving exact aspect ratios."""
    rows = _row_structure(panels)
    n_rows = len(rows)

    # Build panel aspect ratios
    panel_ars = []
    for p in panels:
        panel_ars.append(ASPECT_RATIO_MAP.get(p.get("aspect_ratio", "2:3"), 2 / 3))

    # Find row heights that make all rows fit CONTENT_W exactly.
    # For each row: sum(ar_i * row_h) + gutters = CONTENT_W
    # => row_h = (CONTENT_W - gutters) / sum(ar_i)
    ideal_row_heights = []
    for indices in rows:
        gutter_w = (len(indices) - 1) * GUTTER
        sum_ar = sum(panel_ars[i] for i in indices)
        if sum_ar > 0:
            ideal_row_heights.append((CONTENT_W - gutter_w) / sum_ar)
        else:
            ideal_row_heights.append(CONTENT_W)

    # Scale all rows proportionally to fit available height
    total_ideal = sum(ideal_row_heights)
    available_h = CONTENT_H - (n_rows - 1) * GUTTER
    scale = available_h / total_ideal if total_ideal > 0 else 1.0
    row_heights = [int(h * scale) for h in ideal_row_heights]

    # Distribute remainder pixels
    remainder = available_h - sum(row_heights)
    for i in range(remainder):
        row_heights[i % n_rows] += 1

    # Build geometry — cells now match panel aspect ratios exactly
    geometry = []
    y = MARGIN
    for row_idx, indices in enumerate(rows):
        row_h = row_heights[row_idx]
        gutter_w = (len(indices) - 1) * GUTTER

        # Compute exact widths from aspect ratio × row height
        cell_widths = [int(panel_ars[i] * row_h) for i in indices]

        # Distribute any remaining horizontal pixels
        extra = CONTENT_W - gutter_w - sum(cell_widths)
        for i in range(extra):
            cell_widths[i % len(indices)] += 1

        x = MARGIN
        for j, i in enumerate(indices):
            cw = cell_widths[j]
            geometry.append({
                "panel_index": i,
                "x": x,
                "y": y,
                "w": cw,
                "h": row_h,
            })
            x += cw + GUTTER

        y += row_h + GUTTER

    return geometry


def layout_page(page_data: dict, panels: list[dict]) -> list[dict[str, Any]]:
    return (
        layout_page_from_polygons(page_data, panels)
        or layout_page_from_grid_rows(page_data, panels)
        or layout_page_auto(panels)
    )


def cover_crop_image(img: Image.Image, cell_w: int, cell_h: int) -> Image.Image:
    img_ar = img.width / img.height
    cell_ar = cell_w / cell_h

    if img_ar > cell_ar:
        new_h = cell_h
        new_w = int(cell_h * img_ar)
    else:
        new_w = cell_w
        new_h = int(cell_w / img_ar)

    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - cell_w) // 2
    top = (new_h - cell_h) // 2
    return img.crop((left, top, left + cell_w, top + cell_h))


# ── Lettering ──────────────────────────────────────────────────

def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """Simple word-wrap for PIL text."""
    words = text.split()
    if not words:
        return []
    lines = []
    current = words[0]
    for w in words[1:]:
        test = current + " " + w
        bbox = font.getbbox(test)
        if bbox[2] - bbox[0] <= max_width:
            current = test
        else:
            lines.append(current)
            current = w
    lines.append(current)
    return lines


def draw_dialogue_bubble(
    draw: ImageDraw.ImageDraw,
    text: str,
    character: str,
    x: int, y: int,
    panel_w: int, panel_h: int,
    position: str = "bottom",
):
    """Draw a speech bubble on a panel. Position can be top/bottom/left/right."""
    font = FONT_DIALOGUE
    padding = 18
    tail_h = 14
    max_text_w = int(panel_w * 0.72)
    char_name = character if character else ""

    lines = wrap_text(text, font, max_text_w)
    if not lines:
        return

    # Measure text block
    line_heights = []
    for line in lines:
        bbox = font.getbbox(line)
        line_heights.append(bbox[3] - bbox[1])
    text_block_h = sum(line_heights) + (len(lines) - 1) * 4 + padding * 2
    if char_name:
        text_block_h += 24

    max_line_w = max(font.getbbox(l)[2] - font.getbbox(l)[0] for l in lines)
    bubble_w = max_line_w + padding * 2
    bubble_h = text_block_h

    # Bubble position
    if "top" in position:
        by = y + 10
    elif "bottom" in position:
        by = y + panel_h - bubble_h - tail_h - 10
    elif "left" in position:
        bx = x + 10
        by = y + panel_h // 2 - bubble_h // 2
    elif "right" in position:
        bx = x + panel_w - bubble_w - 10
        by = y + panel_h // 2 - bubble_h // 2
    else:
        by = y + panel_h - bubble_h - tail_h - 10

    # Default: center horizontally
    bx = x + (panel_w - bubble_w) // 2

    # Adjust for left/right positioning
    if "left" in position:
        bx = x + 10
    elif "right" in position:
        bx = x + panel_w - bubble_w - 10

    # Keep bubble within panel bounds
    bx = max(x + 4, min(bx, x + panel_w - bubble_w - 4))
    by = max(y + 4, min(by, y + panel_h - bubble_h - tail_h - 4))

    # Draw bubble body (rounded rectangle)
    radius = 16
    draw.rounded_rectangle(
        [bx, by, bx + bubble_w, by + bubble_h],
        radius=radius,
        fill=(255, 255, 255, 245),
        outline=(40, 40, 40),
        width=2,
    )

    # Draw tail
    tail_cx = bx + bubble_w // 2
    tail_points = [
        (tail_cx - 8, by + bubble_h),
        (tail_cx + 8, by + bubble_h),
        (tail_cx, by + bubble_h + tail_h),
    ]
    draw.polygon(tail_points, fill=(255, 255, 255, 245))
    draw.line(
        [(tail_cx - 8, by + bubble_h), (tail_cx, by + bubble_h + tail_h), (tail_cx + 8, by + bubble_h)],
        fill=(40, 40, 40),
        width=2,
    )

    # Draw text
    ty = by + padding
    if char_name:
        draw.text((bx + padding, ty), char_name.upper(), fill=(60, 60, 60), font=FONT_DIALOGUE_BOLD)
        ty += 24
    for i, line in enumerate(lines):
        draw.text((bx + padding, ty), line, fill=(20, 20, 20), font=font)
        ty += line_heights[i] + 4


def draw_caption(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int, y: int,
    panel_w: int, panel_h: int,
    position: str = "top",
):
    """Draw a caption box."""
    font = FONT_CAPTION
    padding = 14
    max_text_w = int(panel_w * 0.75)

    lines = wrap_text(text, font, max_text_w)
    if not lines:
        return

    line_h = font.getbbox("Ag")[3] - font.getbbox("Ag")[1]
    text_h = line_h * len(lines) + (len(lines) - 1) * 4
    max_lw = max(font.getbbox(l)[2] - font.getbbox(l)[0] for l in lines)
    box_w = max_lw + padding * 2
    box_h = text_h + padding * 2

    # Position
    if "top" in position:
        by = y + 8
    elif "bottom" in position:
        by = y + panel_h - box_h - 8
    else:
        by = y + 8
    bx = x + (panel_w - box_w) // 2
    bx = max(x + 4, min(bx, x + panel_w - box_w - 4))
    by = max(y + 4, min(by, y + panel_h - box_h - 4))

    # Semi-transparent dark box
    overlay = Image.new("RGBA", (int(box_w), int(box_h)), (20, 20, 30, 200))
    # We'll paste this during assembly since draw doesn't support alpha rects well
    draw.rectangle([bx, by, bx + box_w, by + box_h], fill=(20, 20, 30, 200))
    ty = by + padding
    for line in lines:
        draw.text((bx + padding, ty), line, fill=(240, 240, 240), font=font)
        ty += line_h + 4


def draw_sfx(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int, y: int,
    panel_w: int, panel_h: int,
):
    """Draw a sound effect."""
    font = FONT_SFX
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    # Place at a random-looking edge position based on text hash
    seed = sum(ord(c) for c in text) % 4
    positions = [
        (x + 16, y + 12),                          # top-left
        (x + panel_w - tw - 16, y + 12),            # top-right
        (x + 16, y + panel_h - th - 12),            # bottom-left
        (x + panel_w - tw - 16, y + panel_h - th - 12),  # bottom-right
    ]
    sx, sy = positions[seed]
    sx = max(x + 4, min(sx, x + panel_w - tw - 4))
    sy = max(y + 4, min(sy, y + panel_h - th - 4))

    # Draw with outline effect
    for dx, dy in [(-1,-1), (-1,1), (1,-1), (1,1)]:
        draw.text((sx + dx, sy + dy), text, fill=(255, 255, 200), font=font)
    draw.text((sx, sy), text, fill=(220, 50, 20), font=font)


# ── Page assembly ──────────────────────────────────────────────

def assemble_page(
    page_data: dict,
    render_dir: Path,
    output_path: Path,
    page_num: int,
    total_pages: int,
) -> Path:
    """Build one comic page from its panels."""
    canvas = Image.new("RGBA", (PAGE_W, PAGE_H), (252, 248, 242, 255))
    draw = ImageDraw.Draw(canvas, "RGBA")

    panels = page_data["panels"]
    geo = layout_page(page_data, panels)

    for g in geo:
        pi = g["panel_index"]
        panel = panels[pi]
        panel_id = panel["panel_id"]

        # Load panel image
        img_path = render_dir / f"{panel_id}_v001.png"
        if not img_path.exists():
            print(f"  WARNING: missing {img_path}")
            continue

        img = Image.open(img_path).convert("RGBA")

        cell_w, cell_h = g["w"], g["h"]
        img = cover_crop_image(img, cell_w, cell_h)

        px, py = g["x"], g["y"]
        polygon_points = g.get("polygon_points")
        if polygon_points:
            local_points = [(point[0] - px, point[1] - py) for point in polygon_points]
            mask = Image.new("L", (cell_w, cell_h), 0)
            ImageDraw.Draw(mask).polygon(local_points, fill=255)
            canvas.paste(img, (px, py), mask)
            draw.line(
                [tuple(point) for point in polygon_points] + [tuple(polygon_points[0])],
                fill=(30, 30, 30),
                width=2,
            )
        else:
            canvas.paste(img, (px, py))
            draw.rectangle(
                [g["x"], g["y"], g["x"] + cell_w, g["y"] + cell_h],
                outline=(30, 30, 30),
                width=2,
            )

        # Dialogue
        dialogues = panel.get("dialogue") or []
        lettering_pos = panel.get("lettering_space", "bottom")
        for di, d in enumerate(dialogues):
            pos = d.get("position", lettering_pos)
            draw_dialogue_bubble(
                draw, d["text"], d.get("character", ""),
                g["x"], g["y"], cell_w, cell_h, pos,
            )

        # Captions
        captions = panel.get("captions") or []
        for c in captions:
            pos = c.get("position", "top")
            draw_caption(
                draw, c["text"],
                g["x"], g["y"], cell_w, cell_h, pos,
            )

        # SFX
        sfx_list = panel.get("sfx") or []
        for sfx_text in sfx_list:
            draw_sfx(draw, sfx_text, g["x"], g["y"], cell_w, cell_h)

    # Page number
    pn_text = f"— {page_num} —"
    bbox = FONT_PAGE.getbbox(pn_text)
    pn_w = bbox[2] - bbox[0]
    draw.text(
        ((PAGE_W - pn_w) // 2, PAGE_H - 34),
        pn_text,
        fill=(100, 100, 100),
        font=FONT_PAGE,
    )

    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = canvas.convert("RGB")
    canvas.save(output_path, "PNG", optimize=True)
    print(f"  {output_path.name} ({len(panels)} panels)")
    return output_path


def write_pdf(page_paths: list[Path], pdf_path: Path) -> None:
    if not page_paths:
        return
    images = [Image.open(path).convert("RGB") for path in page_paths]
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    first, rest = images[0], images[1:]
    first.save(pdf_path, "PDF", save_all=True, append_images=rest, resolution=300.0)
    for image in images:
        image.close()
    print(f"  {pdf_path.name} ({len(page_paths)} pages)")


def write_cbz(page_paths: list[Path], cbz_path: Path) -> None:
    if not page_paths:
        return
    cbz_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(cbz_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in page_paths:
            archive.write(path, arcname=path.name)
    print(f"  {cbz_path.name} ({len(page_paths)} pages)")


def default_export_stem(storyboard_path: Path) -> str:
    return storyboard_path.stem.replace(".locked", "") or "comic"


def project_dir_for_storyboard(storyboard_path: Path) -> Path:
    parent = storyboard_path.resolve().parent
    if parent.name == "render_package" and parent.parent.name == "06_production":
        return parent.parent.parent
    if parent.name == "05_storyboard":
        return parent.parent
    return parent


# ── Main ───────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("storyboard", type=Path)
    parser.add_argument("render_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--page", type=int, default=None, help="Build only a specific page (1-indexed)")
    parser.add_argument("--pdf", action="store_true", help="Also export assembled pages as a single PDF")
    parser.add_argument("--cbz", action="store_true", help="Also export assembled pages as a CBZ archive")
    parser.add_argument("--export-stem", default=None, help="Base filename for PDF/CBZ exports")
    parser.add_argument(
        "--allow-unapproved-render-qa",
        action="store_true",
        help="Allow page assembly before render_qa approval; use only for previews or experiments",
    )
    args = parser.parse_args()

    storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
    if not args.allow_unapproved_render_qa and not gate_is_approved(project_dir_for_storyboard(args.storyboard), "render_qa"):
        print(
            "ERROR: Refusing page assembly before render_qa approval. "
            "Review calibration/batch renders in 07_renders/render_qa.json and approve render_qa first. "
            "Use --allow-unapproved-render-qa only for previews or experiments."
        )
        return 1
    pages = storyboard.get("pages", [])
    total = len(pages)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    page_paths: list[Path] = []

    for i, page in enumerate(pages):
        page_num = i + 1
        if args.page is not None and page_num != args.page:
            continue
        out = args.output_dir / f"page_{page_num:02d}.png"
        page_paths.append(assemble_page(page, args.render_dir, out, page_num, total))

    export_stem = args.export_stem or default_export_stem(args.storyboard)
    if args.pdf:
        write_pdf(page_paths, args.output_dir / f"{export_stem}.pdf")
    if args.cbz:
        write_cbz(page_paths, args.output_dir / f"{export_stem}.cbz")
    if args.allow_unapproved_render_qa:
        write_experiment_marker(args.output_dir, args.storyboard)

    print(f"Done — {len(page_paths)} of {total} pages assembled to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
