# ComfyUI Panels Layout Reference

Use this reference when a project wants ComfyUI-assisted page geometry, panel masks, border drawing, or layout extraction from a reference image.

This reference is inspired by `bmad4ever/comfyui_panels`, an MIT-licensed ComfyUI custom node repo for generating and organizing comic/manga panel layouts. It is useful for the layout/render layer, not for story adaptation or shot planning.

Source: https://github.com/bmad4ever/comfyui_panels

## What To Borrow

`comfyui_panels` models page layout as geometry:

- start with a full page
- split it with horizontal or vertical cuts
- control cut position, angle, and cut count
- support multiple equally-spaced cuts for grid-like subdivisions
- represent panels as polygons
- transform polygons with rotate, scale, translate, skew, bevel, and bounds offset operations
- convert panels to masks
- draw panel edges
- draw solid, dashed, or dotted borders after panel geometry is resolved
- optionally detect panels from a black/white layout image

Use these ideas when `layout_grid` rows/columns are too limited for manga-style pages with diagonal cuts, irregular panels, inset panels, or imported reference layouts.

Important distinction from the upstream model: a panel layout is an abstract cut hierarchy, not a final page style. It does not store concrete corner shape, page-border margins, line thickness, or stroke style. Store those as separate layout/render metadata if the project needs them.

## What Not To Borrow

Do not treat it as the storyboard brain. Keep these decisions in the normal director workflow:

- source beat analysis
- page-turn logic
- panel purpose
- shot size/angle/viewpoint
- dialogue adaptation
- character continuity
- reader information control

The layout backend should answer "where does the panel go?" after the storyboard answers "why does this panel exist?"

## Storyboard Fields

For ComfyUI-compatible layout planning, add these fields at page level:

```json
{
  "layout_backend": "manual_grid | cut_tree | comfyui_panels",
  "layout_template": "custom",
  "layout_grid": {
    "page_size": {"width": 1800, "height": 2600},
    "gutter": 16,
    "backend": "comfyui_panels",
    "layout_cuts": [
      {
        "cut_id": "cut_001",
        "parent": "page",
        "orientation": "horizontal",
        "position": 0.58,
        "angle_degrees": 0,
        "cut_count": 1,
        "children": ["area_top", "area_bottom"]
      },
      {
        "cut_id": "cut_002",
        "parent": "area_bottom",
        "orientation": "vertical",
        "position": 0.42,
        "angle_degrees": -4,
        "cut_count": 1,
        "children": ["p001_03", "p001_04"]
      }
    ],
    "panel_polygons": [
      {
        "panel_id": "p001_01",
        "points": [[40, 40], [1760, 40], [1760, 1400], [40, 1400]],
        "safe_area": {
          "type": "polygon",
          "points": [[120, 120], [1680, 120], [1660, 1320], [120, 1320]]
        },
        "edge_crop_intent": "only crop background shadow, empty air, or non-story texture"
      }
    ],
    "reading_order": ["p001_01", "p001_02", "p001_03", "p001_04"]
  }
}
```

Keep `panel_polygons` optional in director drafts. It becomes useful after layout resolution, mask generation, or importing an existing layout image.

For every resolved polygon, also add a `safe_area`. The safe area is the place where faces, hands, core props, action contact points, and lettering clearance must remain fully visible. Panel edges, diagonal cuts, masks, and bevels should only crop allowed background or atmosphere.

## Mapping Rules

- `layout_cuts` are for editable layout intent.
- `panel_polygons` are for resolved production geometry.
- `reading_order` must match the project reading direction: LTR, RTL, or vertical scroll.
- A saved cut layout can be reused for LTR or RTL; reading direction affects panel order and visual coherence, not the underlying cut data.
- Cut sequence can imply panel order and relative spacing. Override `reading_order` explicitly when story order should differ from the visual grouping implied by cuts.
- Use `cut_count` only for equally-spaced repeated cuts; otherwise model separate cuts so the layout remains editable.
- Every production `panel_id` should appear exactly once in resolved geometry.
- Every resolved polygon should include `safe_area`; every matching panel should include `crop_safety`.
- Gutter and border widths belong to layout metadata, not prompt text.
- Diagonal cuts should be motivated by action, instability, dread, speed, or visual emphasis.
- Avoid diagonal cuts on dialogue-heavy pages unless the instability is intentional.
- Never let a diagonal edge cut a face, hand, core prop, action contact point, or planned lettering area unless the panel purpose explicitly depends on that crop.

## Crop Safety Contract

`panel_polygons[].safe_area` protects the geometry. Panel-level `crop_safety` protects the story:

```json
{
  "panel_id": "p001_03",
  "crop_safety": {
    "safe_area": {
      "type": "polygon",
      "points": [[980, 900], [1700, 890], [1680, 1440], [930, 1440]]
    },
    "focal_subjects": ["char_mr_white", "prop_monkey_paw"],
    "must_not_crop": ["face", "both hands", "palm-sized monkey paw", "hand-to-paw contact point"],
    "crop_allowed": ["background wall shadow", "empty tabletop edge", "atmospheric darkness"],
    "lettering_clearance": "top-left caption area remains outside focal subjects"
  }
}
```

Prompts for polygon panels should carry this constraint in image language:

```text
Keep Mr. White's face, both hands, and the palm-sized monkey paw fully inside the central safe area; diagonal panel edges may crop only background wall shadows and empty tabletop.
```

If a panel is an insert, the insert subject is the protected focal subject. If a panel is intentionally cropped for horror/suspense, list the visible part in `must_not_crop` and the intentionally hidden part in `crop_allowed` or `edge_crop_intent`.

## Mask And Render Use

When using a ComfyUI layout backend:

1. Resolve `layout_cuts` into panel polygons.
2. Apply polygon transforms if needed: rotate, scale, translate, skew, bevel, or offset bounds.
3. Define or verify each polygon's `safe_area` and the panel's `crop_safety`.
4. Convert each polygon to a mask. Prefer a resized polygon mask when the render workflow crops/pastes panel art back into a page.
5. Render or place panel art using the corresponding mask.
6. Composite panels back onto the page.
7. Draw panel borders/gutters last.
8. Add lettering after image cleanup, not inside raw panel renders.

This keeps panel art, page geometry, and lettering separate enough for correction passes.

## Detecting Layouts From Images

If the user provides a black/white layout sketch or a reference page:

1. Detect panels from the image.
2. Normalize detected panels to project page size.
3. Assign panel IDs in reading order.
4. Store the result as `panel_polygons`.
5. Ask the user to approve or adjust before rendering.

Detection works best on clean, simple layouts with black shapes or strong panel boundaries. Use detected geometry as a starting point, not as automatic story structure.

## Attribution

If code or workflows are copied directly from `bmad4ever/comfyui_panels`, preserve MIT license attribution. If only the concepts are used, cite it in project notes when relevant.
