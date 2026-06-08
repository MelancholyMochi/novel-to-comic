# Novel To Comic

[![CI](https://github.com/MelancholyMochi/novel-to-comic/actions/workflows/ci.yml/badge.svg)](https://github.com/MelancholyMochi/novel-to-comic/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Turn prose into comic storyboards, panel prompts, approval-gated render packages, and assembled manga/webtoon pages.

`novel-to-comic` is a Codex skill for adapting novels, chapters, and prose scenes into production-ready comic artifacts. It acts like a comic director before image generation: it plans beats, page rhythm, camera logic, continuity, visual anchors, render QA, and final page assembly.

| Page 8 | Page 11 |
|---|---|
| ![Sample comic page 8](examples/images/sample-page-08.png) | ![Sample comic page 11](examples/images/sample-page-11.png) |

More examples and artifact details: [Showcase](docs/showcase.md).

## Why It Exists

Image models can make striking panels, but long-form comics need more than isolated images. This skill adds the missing production layer:

- Route-first workflows for covers, lite direction, storyboards, production, and page assembly.
- Approval gates for style samples, character refs, anchors, page plans, prompts, render QA, and final pages.
- Structured storyboard JSON, style contracts, character/prop refs, render manifests, and page exports.
- Local helper scripts that work even when image generation is disabled.

## Quick Start

Clone this repository into your Codex skills directory:

```bash
git clone https://github.com/MelancholyMochi/novel-to-comic.git ~/.codex/skills/novel-to-comic
cd ~/.codex/skills/novel-to-comic
python3 -m pip install -r requirements.txt
```

Run the no-API smoke test:

```bash
python3 scripts/smoke_test.py
```

Then restart Codex or refresh skills so `$novel-to-comic` is available.

## Use It In Codex

```text
Use $novel-to-comic to adapt this chapter into a 6-page black-and-white horror manga sample. Follow the production workflow: project brief, style samples, character refs, anchor refs, page plan, storyboard prompts, render QA, and page assembly. Use the horror_manga_bw preset.
```

Cover first:

```text
Use $novel-to-comic to create a cover brief and 3 cover concepts before adapting the interior pages. Do not render yet.
```

Lite direction:

```text
Use $novel-to-comic to adapt this scene into a quick comic director draft. Keep it lightweight: beat map, character sketch, and 1-page panel rhythm only.
```

```text
source text
-> route selection
-> project brief -> style samples -> character refs -> anchor refs -> page plan -> storyboard prompts -> render QA -> page assembly
```

The goal is not illustrated prose. The goal is a reusable comic director layer that chooses only the amount of workflow needed for the current request.

The default directing reference is `references/comic_directing.md`. It consolidates the core beat, pacing, camera, metaphor, text-image, continuity, and review checks that used to be spread across several larger reference files. Deeper production references are still available, but should be loaded only when the route needs them.

## Routes

| Route | Use when | Typical outputs |
|---|---|---|
| Cover | Make the cover before the interior comic | `09_cover/cover_brief.md`, `09_cover/cover_concepts.json`, `09_cover/cover_prompts.md` |
| Lite | Explore direction quickly | `04_page_plan/adaptation_notes.md`, `04_page_plan/director_draft.md` |
| Visual Development | Lock visual consistency before pages | `01_style/`, `02_characters/`, `03_anchors/` |
| Storyboard | Build pages/panels without rendering | `04_page_plan/page_plan.json`, `05_storyboard/storyboard.json`, `05_storyboard/review.md` |
| Production | Prepare real rendering | approved gates, `06_production/render_package/`, `07_renders/` |
| Render/Layout | Render or assemble approved pages | `07_renders/`, `08_pages/` |

## Verify

The helper scripts cover project setup, approval gates, staged artifact archiving, cover package initialization/validation, storyboard validation, locking, rendering, layout, and lean skill export. The production route uses `references/production_workflow.md`.

Requirements: Python 3.9+ and Pillow. From this directory:

```bash
python3 scripts/validate_style_presets.py
python3 scripts/validate_storyboard.py examples/sample_storyboard.json
python3 scripts/validate_storyboard.py examples/mini_production_storyboard.json --require-character-refs
python3 scripts/smoke_test.py
```

The storyboard validator now also warns when an abstract force such as illness, death, fate, or memory appears to be literalized with a high-risk visual prop or accent color.

For complex page geometry, the skill can use a cut-tree / polygon layout contract inspired by [`bmad4ever/comfyui_panels`](https://github.com/bmad4ever/comfyui_panels). See `references/comfyui_panels_layout.md`. This is a layout/rendering aid, not the story or shot-planning engine.

Run the local smoke test:

```bash
python3 scripts/smoke_test.py
```

Export a lean distributable copy that excludes local projects and render outputs:

```bash
python3 scripts/package_skill.py /tmp/novel-to-comic-skill
```

Initialize and validate cover-route artifacts:

```bash
python3 scripts/cover_package.py init projects/sample --title "Sample Title"
python3 scripts/cover_package.py validate projects/sample
```

Archive older root-level outputs into stage folders:

```bash
python3 scripts/archive_project_outputs.py projects/sample
```

Initialize production workflow scaffolding on an existing project:

```bash
python3 scripts/init_production_workflow.py projects/sample
```

Initialize and inspect production approval gates:

```bash
python3 scripts/approval_gates.py init projects/sample
python3 scripts/approval_gates.py status projects/sample
python3 scripts/approval_gates.py approve projects/sample style_sample --approved-by reviewer --confirm-dod
```

Validate the bundled sample:

```bash
python3 scripts/validate_storyboard.py examples/sample_storyboard.json
```

Validate a production storyboard with the character-reference gate enabled:

```bash
python3 scripts/validate_storyboard.py projects/sample/05_storyboard/storyboard.json --require-character-refs
```

Apply a style preset:

```bash
python3 scripts/apply_style_preset.py projects/sample/00_source/series_bible.json horror_manga_bw
```

Create manual render jobs:

```bash
python3 scripts/render_panels.py examples/sample_storyboard.json renders --backend manual
```

Assemble rendered panels into page PNGs, with optional PDF/CBZ export:

```bash
python3 scripts/assemble_pages.py projects/sample/05_storyboard/storyboard.json projects/sample/07_renders projects/sample/08_pages --pdf --cbz
```

Lock an approved storyboard into a render package:

```bash
python3 scripts/lock_storyboard.py projects/sample --approved-by reviewer
```

Render with OpenAI Images when configured:

```bash
OPENAI_API_KEY=... NOVEL_TO_COMIC_IMAGE_MODEL=gpt-image-2 \
python3 scripts/render_panels.py projects/sample/06_production/render_package/storyboard.locked.json projects/sample/07_renders --backend openai_images
```

Render against a custom HTTP image server:

```bash
NOVEL_TO_COMIC_IMAGE_API_URL="https://your-server.example/render" \
NOVEL_TO_COMIC_IMAGE_API_KEY="..." \
python3 scripts/render_panels.py projects/sample/06_production/render_package/storyboard.locked.json projects/sample/07_renders --backend custom_http --limit 1
```

Render against a multipart image-to-image edit endpoint:

```bash
NOVEL_TO_COMIC_IMAGE_API_URL="https://your-server.example/edit" \
NOVEL_TO_COMIC_IMAGE_API_PROTOCOL="multipart_edit" \
NOVEL_TO_COMIC_IMAGE_SEED="60" \
NOVEL_TO_COMIC_IMAGE_STEPS="32" \
NOVEL_TO_COMIC_IMAGE_TRUE_CFG_SCALE="4.0" \
python3 scripts/render_panels.py projects/sample/06_production/render_package/storyboard.locked.json projects/sample/07_renders --backend custom_http --limit 1
```

For `multipart_edit`, the renderer first uses each panel's `character_refs`, then falls back to `NOVEL_TO_COMIC_IMAGE_REFS` for global style or base references.

Backend status: `manual`, `openai_images`, and `custom_http` are usable helper paths. `comfyui` and `stable_diffusion` are adapter hooks that require project-specific workflow or endpoint mapping before they can render images.

## License

MIT. See `LICENSE`.

## Style Presets

Preset IDs live in `assets/style_presets.json`:

- `horror_manga_bw`
- `cinematic_dark_fantasy`
- `vertical_color_webtoon`
- `warm_handdrawn_animation`
- `literary_watercolor`
- `comedy_chibi_slice`
- `noir_detective`
- `western_horror_bw`
- `ec_comics_horror`
- `gekiga_black_ink`
- `scratchboard_horror`
- `ink_wash_horror`
- `underground_comix`
- `charcoal_horror`
- `silver_age_american`
- `ligne_claire_noir`
- `pencil_graphite`
- `drypoint_etching`

## User Options

Workflow option definitions live in `assets/user_options.json`.

Apply defaults and override selected options:

```bash
python3 scripts/apply_user_options.py projects/sample \
  --set output_mode=storyboard_prompts \
  --set style_preset=vertical_color_webtoon \
  --set render_backend=manual
```

## Notes

- Keep API keys out of the repository.
- Use public-domain or owned text in examples.
- Real image backends require a locked storyboard package by default; use manual rendering for prompt review.
- Rendered images are outputs; commit only curated examples intentionally.
- For long works, maintain `series_bible.json` and process chapter batches.
