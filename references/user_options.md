# User Options

Use `assets/user_options.json` to drive workflow controls and backend defaults.

## Recommended First-Run Defaults

For a new user:

```json
{
  "adaptation_scope": "sample_scene",
  "output_mode": "director_only",
  "format": "manga_page",
  "style_preset": "horror_manga_bw",
  "pacing_density": "balanced",
  "page_turn_intensity": "standard",
  "shot_variety": "cinematic",
  "foreshadowing_intensity": "standard",
  "detail_discipline": "natural",
  "dialogue_policy": "faithful_subtext",
  "continuity_strictness": "production",
  "render_backend": "manual",
  "review_depth": "standard",
  "export_target": "json_only"
}
```

These defaults keep the first run focused on the valuable director layer and avoid accidental API spending.

## Backend Behavior

- Persist user choices to `00_source/project_options.json`.
- Copy `style_preset` into `00_source/series_bible.json` and `01_style/style_brief.json` when present.
- Copy `format` into `05_storyboard/storyboard.json`.
- Use `dialogue_policy` to decide how freely to invent dialogue.
- Use `pacing_density` and `page_turn_intensity` in the director draft prompt.
- Use `shot_variety` in the Shot Type Planner.
- Use `foreshadowing_intensity` in the Foreshadow Planner.
- Use `detail_discipline` as the detail-balance level in the Believability / Detail Balance Planner.
- Use `continuity_strictness` and `review_depth` to decide whether rendering is blocked by review failures.
- Use `render_backend` when calling `scripts/render_panels.py`.

## Good Product Defaults

- Default to storyboard-only before rendering.
- Default to sample-scene adaptation before full chapters.
- Default to strict continuity for production outputs.
- Default to manual render jobs when no image API is configured.
