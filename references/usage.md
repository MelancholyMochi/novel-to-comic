# Usage

This skill can be used in two ways:

1. Ask Codex to use `$novel-to-comic`.
2. Run the bundled helper scripts on local project files.

## Codex Invocation

Use the skill by naming it explicitly:

```text
Use $novel-to-comic to adapt this chapter into a 6-page black-and-white horror manga sample. Follow the production workflow: project brief, style samples, character refs, anchor refs, page plan, storyboard prompts, render QA, and page assembly.
```

For a short scene:

```text
Use $novel-to-comic to turn the following scene into a professional comic director draft. Focus on pacing, page turns, and camera language before prompts.
```

For a cover-first workflow:

```text
Use $novel-to-comic to create a cover brief and 3 cover concepts before adapting the interior pages. Do not render yet. Put cover artifacts in 09_cover/.
```

For rendering:

```text
Use $novel-to-comic to validate 05_storyboard/storyboard.json, lock the approved storyboard into 06_production/render_package/, then render from storyboard.locked.json.
```

## Local Script Flow

Run a local smoke test:

```bash
python3 skills/novel-to-comic/scripts/smoke_test.py
```

Prepare a project from a plain-text novel or chapter:

```bash
python3 skills/novel-to-comic/scripts/prepare_project.py skills/novel-to-comic/examples/sample_scene.txt /private/tmp/sample_scene --title "Sample Scene"
```

Apply a style preset:

```bash
python3 skills/novel-to-comic/scripts/apply_style_preset.py /private/tmp/sample_scene/00_source/series_bible.json horror_manga_bw
```

Apply user workflow options:

```bash
python3 skills/novel-to-comic/scripts/apply_user_options.py /private/tmp/sample_scene \
  --set output_mode=storyboard_prompts \
  --set style_preset=horror_manga_bw \
  --set render_backend=manual
```

Validate a storyboard:

```bash
python3 skills/novel-to-comic/scripts/validate_storyboard.py skills/novel-to-comic/examples/sample_storyboard.json
```

Create render jobs without calling an image API:

```bash
python3 skills/novel-to-comic/scripts/render_panels.py skills/novel-to-comic/examples/sample_storyboard.json /private/tmp/sample_scene/07_renders --backend manual
```

Lock the reviewed storyboard before real image generation:

```bash
python3 skills/novel-to-comic/scripts/lock_storyboard.py /private/tmp/sample_scene --approved-by feifan
```

Render with OpenAI Images when configured:

```bash
OPENAI_API_KEY=... NOVEL_TO_COMIC_IMAGE_MODEL=gpt-image-2 \
python3 skills/novel-to-comic/scripts/render_panels.py /private/tmp/sample_scene/06_production/render_package/storyboard.locked.json /private/tmp/sample_scene/07_renders --backend openai_images
```

Render one test panel with a custom remote image API:

```bash
NOVEL_TO_COMIC_IMAGE_API_URL="https://your-server.example/render" \
NOVEL_TO_COMIC_IMAGE_API_KEY="..." \
python3 skills/novel-to-comic/scripts/render_panels.py /private/tmp/sample_scene/06_production/render_package/storyboard.locked.json /private/tmp/sample_scene/07_renders --backend custom_http --limit 1
```

## Recommended Product Loop

1. Optionally start with a cover brief and 2-4 cover concepts to lock the reader promise.
2. Pick a cover direction and style preset before heavy interior work.
3. Produce storyboard-only output for the first scene/chapter.
4. Approve style samples in `01_style/`.
5. Generate and approve character refs in `02_characters/`.
6. Generate and approve key prop/scene anchors in `03_anchors/`.
7. Review `04_page_plan/page_plan.json` and layout samples before panel-level work.
8. Review `05_storyboard/storyboard.json` and panel prompts.
9. Lock the approved storyboard into `06_production/render_package/storyboard.locked.json`.
10. Render key panels first and record QA in `07_renders/render_qa.json`.
11. Assemble pages, balloons, captions, and SFX in `08_pages/`.

## Open Source Hygiene

- Do not commit API keys.
- Do not commit generated render outputs unless they are intentional examples.
- Keep provider-specific secrets in environment variables.
- Keep copyrighted source text out of examples unless it is public domain or user-owned.
