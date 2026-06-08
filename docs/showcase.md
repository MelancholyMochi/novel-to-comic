# Showcase

`novel-to-comic` turns prose adaptation work into staged comic production artifacts: direction notes, page plans, storyboard JSON, panel prompts, render jobs, QA records, and assembled pages.

## Sample Pages

These pages show the kind of assembled output the render/layout workflow is designed to support.

| Page 8 | Page 11 |
|---|---|
| ![Sample comic page 8](../examples/images/sample-page-08.png) | ![Sample comic page 11](../examples/images/sample-page-11.png) |

## What The Skill Produces

- `04_page_plan/`: adaptation notes, editorial plan, page rhythm, page-turn strategy.
- `05_storyboard/`: structured storyboard JSON, panel intent, camera, crop safety, dialogue intent, prompt readiness review.
- `06_production/render_package/`: locked storyboard, approval metadata, render manifests, prompt package.
- `07_renders/`: render jobs, results, contact sheets, QA records.
- `08_pages/`: assembled page PNG/PDF/CBZ outputs with lettering handled outside generated art.

## Useful Entry Points

Storyboard-only sample:

```bash
python3 scripts/validate_storyboard.py examples/sample_storyboard.json
```

Production-ready micro sample with mock approved references:

```bash
python3 scripts/validate_storyboard.py examples/mini_production_storyboard.json --require-character-refs
```

No-API local smoke test:

```bash
python3 scripts/smoke_test.py
```
