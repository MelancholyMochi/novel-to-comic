---
name: novel-to-comic
description: Turn novels, chapters, or prose scenes into comic/manga cover concepts, director drafts, storyboards, panel prompts, page layouts, render packages, and reviewable production files.
---

# Novel To Comic

Use this skill when the user wants to adapt prose into a comic, manga, webtoon, storyboard, cover, or image-generation prompt set.

Default posture: act as a comic director, not a prose illustrator. First solve reader promise, dramatic beats, page rhythm, camera logic, continuity, and motif hierarchy. Only then write prompts or render images.

## Route First

Choose the lightest route that satisfies the request. Do not run the full production pipeline unless the user asks for production files, real rendering, or a locked package.

Before creating artifacts, state the selected route, current stage, required next gate, and whether rendering is allowed. If the request is ambiguous, default to **Lite** or **Storyboard** and stop before production rendering. Do not silently skip route selection.

| Route | Use When | Output |
|---|---|---|
| Cover | User wants a cover before the comic/book | `09_cover/cover_brief.md`, `09_cover/cover_concepts.json`, `09_cover/cover_prompts.md`, optional cover render jobs |
| Lite | User wants quick direction, sample, or taste test | `04_page_plan/adaptation_notes.md`, `04_page_plan/director_draft.md` |
| Visual Development | User wants production-ready visual consistency | `01_style/`, `02_characters/`, `03_anchors/` approval gates |
| Storyboard | User wants pages/panels but not rendering yet | `04_page_plan/page_plan.json`, `05_storyboard/storyboard.json`, `05_storyboard/review.md` |
| Production | User wants real panel rendering | approved visual gates plus `06_production/render_package/`, `07_renders/` |
| Render/Layout | Panels are approved for assembly | `08_pages/` page PNG/PDF/CBZ with balloons/captions/SFX |

If the user says "先做封面", "cover first", "封面", "book cover", "comic cover", or wants a visual direction before adaptation, use the Cover route. Mark cover character designs as provisional unless they use approved identity refs from `02_characters/characters.json`.

Project roots should stay readable. Create/update `PROJECT_INDEX.md` and put artifacts in stage folders: `00_source/`, `01_style/`, `02_characters/`, `03_anchors/`, `04_page_plan/`, `05_storyboard/`, `06_production/`, `07_renders/`, `08_pages/`, and optional `09_cover/`.

## Strict Stage Gates

The pipeline is stage-gated for production work. Treat each gate as a stop sign, not as documentation.

Required production order:

```text
project_brief
-> style_sample approval
-> character_design approval
-> anchor_assets approval
-> page_plan approval
-> storyboard_prompts approval
-> locked render package
-> render_qa approval
-> final_page approval
```

Rules:

- For Lite and Storyboard drafts, write planning/storyboard artifacts but do not call a real image backend.
- For Visual Development, stop after the requested visual gate and ask for review or approval before downstream page work.
- For Production or Render/Layout, initialize approval gates if missing, check `scripts/approval_gates.py status`, and only proceed through approved prerequisites.
- Do not lock a storyboard for production until `style_sample`, `character_design`, `anchor_assets`, `page_plan`, and `storyboard_prompts` are approved.
- Do not batch-render before 2-3 calibration/key panels have been rendered and reviewed in `07_renders/render_qa.json`.
- Do not assemble final pages until render QA is approved.
- `render_qa` approval must pass automatic local-image checks for accepted panels: file exists, is readable, is large enough, and is not blank.
- If the user explicitly asks to bypass gates for an experiment, label outputs as experimental/unapproved, use `--allow-unapproved` only where the script requires it, and do not place those outputs in the approved production package.

## Load Only What You Need

If route choice or reference choice is unclear, read `references/index.md` first. It names the primary references and marks legacy/deep-dive files.

Default references by route:

- Cover: `references/cover_workflow.md`; add `references/visual_style_guide.md` when choosing style.
- Lite: `references/comic_directing.md`.
- Storyboard: `references/comic_directing.md` plus `references/storyboard_schema.md` only when writing or validating JSON.
- Production: `references/production_workflow.md` plus `references/character_consistency.md` and `references/rendering_api.md`.
- Render/Layout: `references/rendering_api.md`; add `references/page_layouts.md` or `references/comfyui_panels_layout.md` only for page assembly, cut-trees, polygon masks, or ComfyUI panel layouts.
- Prompt-only work: add `references/prompt_patterns.md` after the storyboard direction is approved.

Special add-ons:

- Long-form continuity: `references/longform_bible.md`.
- Action-heavy scenes: `references/action_continuity.md`.
- Commercial/readability critique: `references/commercial_rubric.md`.
- User options/backend choices: `references/user_options.md`.
- Usage examples: `references/usage.md`.

Do not load broad references "just in case." The skill's default should feel nimble: plan the comic first, deepen only when the route requires it.

## Core Director Rules

- Treat source text as authority. Preserve causal logic and emotional turning points.
- Panel count follows dramatic function, not paragraph count.
- Translate abstraction into comic behavior: environment, light, body reaction, silence, object state, repeated motif, or page rhythm.
- Do not literalize literary personification by default. Illness, death, fate, grief, memory, and other abstract forces should not become visible characters unless the genre and reader promise clearly benefit.
- Protect motif hierarchy. Strong accent colors and signature props should belong to the story's core subjects, not incidental metaphors that could be misread as new characters, costumes, weapons, or joke props.
- Production references are single-subject by default. Review sheets may show front/three-quarter/multi-view layouts for human approval, but render backends receive only cropped single-person or single-object refs.
- Core motifs and signature props need the same production-ref treatment as characters. Small, easily-misread objects need approved single-object refs, strong negative prompts, and explicit scale anchors.
- Generated panel art must contain no baked-in lettering. Captions, dialogue, signs, and SFX are added only by page assembly or lettering scripts.
- Do not imitate a living artist's exact style; translate into line, palette, era, texture, panel density, lighting, and mood.
- Keep story prompts and style prompts separate. Panel `content_prompt` describes action, acting, camera, setting, continuity, composition, and text-safe space only. Style lives in the approved structured `style_contract`, `style_anchors`, and optional panel-local `style_prompt`; do not mix repeated style keywords into every content prompt.
- Keep continuity explicit in files; never rely on chat memory for appearance, costumes, wounds, props, or location state.
- Do not default from prose straight to image prompts unless the user asks for concept art.
- Use cover or sample pages to test style before committing to a full book.

## Workflow

### Cover

1. Ingest title, source summary/excerpt, genre, and audience. Ask only for missing choices that materially change the cover.
2. Produce `cover_brief.md`: promise, central subject, conflict, motif, emotional hook, title-safe composition.
3. Produce 2-4 `cover_concepts.json` options.
4. Recommend one concept before prompts or rendering.
5. Write `cover_prompts.md`; render only if requested/configured.

### Lite

1. Extract the scene's dramatic beats.
2. Produce a compact adaptation note: compression choice, character state, motif risk, and page rhythm.
3. Draft 1-2 pages or a small panel sequence. Stop before schema-heavy production files.

### Storyboard

1. Clarify only missing choices that materially affect output: format, scope, style, target audience, or render backend.
2. Analyze beats and continuity facts.
3. Build a compact director plan using `references/comic_directing.md`.
4. Run the **Page Director** pass: define each page's dramatic purpose, emotional curve, page rhythm, dominant read, page-turn strategy, layout intent, and reader eye path.
5. Run the **Panel Director** pass inside each approved page plan: define each panel's primary read, camera, acting/action causality, safe-area plan, scene anchor, crop strategy, and render risks.
6. Create stable character IDs, prop IDs, location IDs, and visual anchors in `02_characters/` and `03_anchors/`.
7. Draft `04_page_plan/director_draft.md`, then `05_storyboard/storyboard.json`.
8. Review story clarity, compression, page rhythm, panel camera choices, motif hierarchy, dialogue economy, continuity, and prompt readiness.
9. Create panel prompts only after both director passes pass review.
10. Stop before production lock/render unless the required visual and page gates are approved.

### Production

Follow `references/production_workflow.md`:

1. Write `00_source/project_brief.json`.
2. Choose style direction and generate 2-4 `01_style/` style sample images. Approve `style_sample`.
3. Write character prompt anchors in `02_characters/character_prompts.md`, generate character refs, and approve `character_design`.
4. Write `03_anchors/anchor_bible.json` for key props, motifs, recurring scenes, and locations. Generate refs as needed and approve `anchor_assets`.
5. Run the **Page Director** pass in `04_page_plan/`: page count, page purpose, page turns, rough panel budgets, and layout samples. Approve `page_plan`.
6. Run the **Panel Director** pass in `05_storyboard/`: panel action, camera, crop safety, dialogue intent, refs, `content_prompt`, style anchors, and negative prompts. Approve `storyboard_prompts`.
7. Lock with `scripts/lock_storyboard.py`.
8. Render 2-3 calibration/key panels before a full batch. Track issues in `07_renders/render_qa.json`; approve `render_qa`.
9. Assemble pages in `08_pages/`, adding balloons, captions, SFX, and signs outside generated art. Approve `final_page`.

Production scripts should enforce the same sequence. If `scripts/lock_storyboard.py` refuses to lock because approvals are missing, go back to the named stage instead of bypassing it.

### Render/Layout Defaults

- Every render job automatically appends: `no text, no letters, no captions, no speech bubbles, no sound effects, no signs, no watermark`.
- Text, dialogue, captions, and SFX belong to page assembly/lettering scripts, never the image model.
- Panels with no character or prop refs get a neutral fallback reference canvas for edit backends that require at least one image.
- Continuing scenes must carry location anchors. Dialogue and close-up panels need `scene_continuity` and at least one visible background/light/furniture anchor in the prompt so the setting does not disappear.
- Polygon or cut-tree layouts must include crop-safety data: `panel_polygons[].safe_area` plus panel-level `crop_safety` for focal subjects, must-not-crop story details, and allowed edge crops.
- Use `scripts/render_panels.py --batches N --parallel M` for large jobs. The script writes independent `batch_XX/` job/result manifests and then merges successful images and manifests into the parent output directory.
- Failed real renders get clearly marked placeholder images and `missing_panels.json`; continue page assembly first, then rerender only the missing panels.

## Output Contract

Use the smallest useful artifact set, stored in the staged project layout:

- Cover: `09_cover/cover_brief.md`, `09_cover/cover_concepts.json`, `09_cover/cover_prompts.md`, optional `09_cover/cover_review.md`
- Lite: `04_page_plan/adaptation_notes.md`, `04_page_plan/director_draft.md`
- Visual Development: `01_style/`, `02_characters/`, `03_anchors/`
- Storyboard: `04_page_plan/analysis.json`, `04_page_plan/editorial_plan.json`, `04_page_plan/page_plan.json`, `05_storyboard/storyboard.json`, `05_storyboard/review.md`
- Production: visual gates plus `06_production/render_package/storyboard.locked.json`, `06_production/render_package/storyboard_approval.json`, `06_production/render_package/render_manifest.json`, `06_production/render_package/prompts.md`
- Render/Layout: `07_renders/render_jobs.json`, `07_renders/render_results.json`, `07_renders/render_qa.json`, `08_pages/` page PNG/PDF/CBZ as requested

## Script Helpers

- `scripts/prepare_project.py`: create a project folder and split plain text into rough chapters.
- `scripts/init_production_workflow.py`: add the style/character/anchor/page-plan/render-QA scaffold to an existing project.
- `scripts/archive_project_outputs.py`: migrate scattered root-level project artifacts into stage folders and write `PROJECT_INDEX.md`.
- `scripts/approval_gates.py`: initialize, approve, reopen, and report production approval gates.
- `scripts/cover_package.py`: initialize and validate cover-route artifacts.
- `scripts/validate_storyboard.py`: validate storyboard JSON; warns on metaphor literalization risks; use `--require-character-refs` before production rendering.
- `scripts/lock_storyboard.py`: validate and freeze an approved storyboard into a render package.
- `scripts/render_panels.py`: create render jobs and optionally call a configured image backend.
- `scripts/apply_style_preset.py`: apply a bundled style preset to `00_source/series_bible.json`.
- `scripts/apply_user_options.py`: write `00_source/project_options.json` and sync basic choices into the series bible and storyboard.
- `scripts/package_skill.py`: export a lean distributable skill copy that excludes local projects and render outputs.
- `scripts/smoke_test.py`: run a local quick check of project creation, style preset, validation, and manual render jobs.

For real rendering, keep API credentials outside the skill and use environment variables.
