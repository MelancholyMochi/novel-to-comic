# Project Layout

Use this reference when creating, reviewing, or migrating project artifacts. The goal is to keep the project root readable and lock visual dependencies before rendering.

## Root Contract

The project root should contain only entry-point and project-level files:

- `PROJECT_INDEX.md`: human entry point and stage map
- optional local notes or commands that are not part of the production contract

Do not place the main production artifacts directly in the root for new projects.

## Stage Folders

- `00_source/`: `source.txt`, `project_brief.json`, `manifest.json`, `chapters/`, `series_bible.json`, `project_options.json`
- `01_style/`: `style_brief.json`, `style_samples.json`, `style_prompts.md`, `style_approval.json`
- `02_characters/`: `characters.json`, `character_prompts.md`, `review_refs/`, `render_refs/`, `character_approval.json`
- `03_anchors/`: `anchor_bible.json`, `anchor_prompts.md`, prop/location/motif refs, `anchor_approval.json`
- `04_page_plan/`: `analysis.json`, `editorial_plan.json`, `adaptation_notes.md`, `director_draft.md`, `page_plan.json`, `layout_samples.json`, `page_plan_approval.json`
- `05_storyboard/`: `storyboard.json`, `review.md`, `prompts.md`, `storyboard_prompt_approval.json`
- `06_production/`: `render_package/storyboard.locked.json`, `render_package/storyboard_approval.json`, `render_package/render_manifest.json`, `render_package/prompts.md`
- `07_renders/`: panel render folders, `render_jobs.json`, `render_results.json`, `missing_panels.json`, `render_qa.json`, `render_qa_approval.json`
- `08_pages/`: assembled page PNGs, PDF, CBZ, contact sheets, ballooned pages, `page_approval.json`
- `09_cover/`: optional cover brief, concepts, prompts, review, and cover renders

## What To Show The User

When asking for review, point to one stage and one primary file:

- Style review: `01_style/style_samples.json` plus sample images
- Character review: `02_characters/characters.json` and `02_characters/character_prompts.md`
- Anchor review: `03_anchors/anchor_bible.json` and `03_anchors/anchor_prompts.md`
- Page plan review: `04_page_plan/page_plan.json` and `04_page_plan/layout_samples.json`
- Storyboard review: `05_storyboard/storyboard.json` plus `05_storyboard/review.md`
- Render QA: `07_renders/render_qa.json` and affected panel images
- Final page review: `08_pages/`

## Migration

For older projects with scattered root-level artifacts, run:

```bash
python3 scripts/archive_project_outputs.py projects/sample
```

The migration moves known top-level artifacts into their stage folders and writes `PROJECT_INDEX.md`. It skips files when the destination already exists.
