# Page Layout System

Comic pages are NOT uniform grids. Layout variety is essential to reading rhythm.

## Rule: Never Use Uniform Grids Exclusively

The Dagon project (June 2026) used identical row-based grids for all 11 pages. Every page was 3+3 or 2+1+2. The result was monotonous — the reader's eye had no variation, no visual surprise. Real comics vary panel size, shape, and arrangement to control pace and emphasis.

## Layout Templates

Each page should use one of these templates, chosen for its dramatic function:

### 1. Splash + Grid
```
┌──────────────────────────────┐
│                              │
│       LARGE PANEL            │
│     (establishing / reveal)  │
│                              │
├──────────┬───────────────────┤
│  small   │     medium        │
├──────────┼───────────────────┤
│  small   │     medium        │
└──────────┴───────────────────┘
```
**When:** Opening a new scene, big reveals. The large panel (50-65% of page) establishes place/mood. Smaller panels provide reaction, detail, or advancing action.

### 2. Full-Width Strip + Grid
```
┌──────────────────────────────┐
│      WIDE STRIP              │
├──────────┬───────────────────┤
│          │                   │
│  panel   │      panel        │
│          │                   │
├──────────┴───────────────────┤
│      WIDE STRIP              │
└──────────────────────────────┘
```
**When:** Cinematic sequences, landscapes, action scenes. Full-width strips create a widescreen feel. Can alternate strip → 2-panel row → strip.

### 3. Staggered / Masonry
```
┌──────────────┬───────────────┐
│              │               │
│   tall       │   square      │
│   panel      ├───────────────┤
│              │   square      │
├──────────────┼───────────────┤
│   wide panel (spans 2 cols)  │
└──────────────────────────────┘
```
**When:** Dialogue scenes, psychological tension, dream sequences. Uneven panel heights create visual tension. Avoid perfect alignment — let panels be slightly different heights.

### 4. Center Focus
```
┌──────────┬───────────────────┐
│ small    │                   │
├──────────┤    MAIN PANEL     │
│ small    │    (centerpiece)  │
├──────────┤                   │
│ small    │                   │
└──────────┴───────────────────┘
```
**When:** A single moment dominates the page. The main panel takes 60-70% of the page. Small side panels provide setup or reaction. The reader's eye is drawn to the large panel.

### 5. Grid with Breakout
```
┌──────────┬───────────────────┐
│          │                   │
│          │                   │
├──────────┤                   │
│          │                   │
│          │                   │
├──────────┼──────────┬────────┤
│  small   │  small   │ small  │
└──────────┴──────────┴────────┘
```
**When:** Building to a climax. Left column: stacked setup panels. Right: one tall panel that "breaks out" of the grid. Bottom: quick reaction beats.

### 6. Silent Grid (for contemplative/passing-time sequences)
```
┌─────┬─────┬─────┬─────┬─────┐
│     │     │     │     │     │
│     │     │     │     │     │
└─────┴─────┴─────┴─────┴─────┘
┌──────────────────────────────┐
│        WIDE FINAL BEAT       │
└──────────────────────────────┘
```
**When:** Time passing, montage, repeated action. Identical small panels create rhythm. The wide final panel breaks the pattern for impact.

## Layout Specification in Storyboard

Each page in `storyboard.json` should include a `layout_grid` field. Use row/column grids for ordinary pages and a cut-tree or polygon backend for complex manga-style layouts.

```json
{
  "page_id": "p008",
  "layout_template": "splash_grid",
  "layout_grid": {
    "rows": [
      {
        "type": "splash",
        "height_fraction": 0.60,
        "panels": ["p008_02"]
      },
      {
        "type": "grid",
        "columns": [0.33, 0.33, 0.34],
        "panels": ["p008_03", "p008_04", "p008_05"]
      }
    ],
    "pre_splash_row": {
      "type": "grid",
      "columns": [1.0],
      "panels": ["p008_01"]
    }
  }
}
```

Key fields:
- `layout_template`: which pattern from above (or "custom")
- `layout_backend`: `manual_grid`, `cut_tree`, or `comfyui_panels`
- `rows`: ordered list of rows from top to bottom
- `height_fraction`: what fraction of usable page height this row occupies (for splash/uneven rows)
- `columns`: width fractions for each column (must sum to ~1.0)
- `panels`: ordered panel IDs in this row

If `layout_grid` is omitted, the assembler falls back to simple uniform grid (acceptable only for pages with all-medium-shot panels).

## Cut-Tree / ComfyUI Panels Backend

For diagonal cuts, irregular panel shapes, imported layout sketches, or ComfyUI mask generation, use a cut-tree or resolved polygon layout. See `references/comfyui_panels_layout.md`.

Minimal page-level example:

```json
{
  "layout_backend": "comfyui_panels",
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
        "children": ["area_top", "area_bottom"]
      }
    ],
    "panel_polygons": [
      {
        "panel_id": "p001_01",
        "points": [[40, 40], [1760, 40], [1760, 1400], [40, 1400]]
      }
    ],
    "reading_order": ["p001_01"]
  }
}
```

Use `layout_cuts` for editable layout intent and `panel_polygons` for resolved production geometry. Every production panel should resolve to exactly one polygon.

## Design Rules

1. **No two consecutive pages should use the same template.** Vary the rhythm.
2. **Key panels (reveals, climaxes) should span more than one column or row.**
3. **Extreme wide shots should span the full page width.** Don't put a 2.35:1 panel in a 1/3 column.
4. **Insert shots should be small** — 1/3 column or less. They're details, not main beats.
5. **Vary panel count per page.** Don't make every page 5-6 panels. Some pages should have 3-4 (with larger panels), some 7-8 (rapid beats).
6. **Gutter width should be consistent** across all pages in the project (6-16px depending on page size).
