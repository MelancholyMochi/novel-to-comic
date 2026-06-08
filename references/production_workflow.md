# Production Workflow

Use this reference for real comic production, especially when images will be rendered and assembled into pages. The workflow locks visual dependencies before page planning and panel rendering.

## Production Order

1. Project brief
2. Style direction
3. Style sample images
4. Character prompt anchors and character refs
5. Anchor assets: key props, motifs, recurring scenes, and locations
6. Page director plan and rough layout samples
7. Panel storyboard and panel prompts
8. Render QA
9. Page assembly, balloons, captions, SFX, and final export

## Gates

The gate files are created with `scripts/approval_gates.py init project_dir`. Approve only after the listed review target passes its Definition of Done.

```bash
python3 scripts/approval_gates.py status projects/sample
python3 scripts/approval_gates.py approve projects/sample style_sample --approved-by reviewer --confirm-dod
python3 scripts/approval_gates.py reopen projects/sample style_sample --reopened-by reviewer --reason "style drift in samples"
```

## 1. Project Brief

Write `00_source/project_brief.json` before making style decisions. Keep it compact:

- format and reading direction
- target audience
- genre promise and tone
- sample scope or chapter scope
- page count target
- render backend, or `manual`

This prevents style samples from solving the wrong reader promise.

## 2. Style Direction And Samples

Write `01_style/style_brief.json` and `01_style/style_prompts.md`, then generate or queue 2-4 samples in `01_style/style_samples.json`.

Good sample set:

- character close-up: face/line quality/acting
- environment: scene texture, lighting, background density
- action or emotion: motion clarity and body language
- atmosphere or motif: mood, value design, symbolic restraint

Convert style into a reusable structured contract instead of a keyword string.

```json
{
  "style_contract": {
    "medium": "black-and-white horror manga page",
    "line": "thin hand-drawn ink with dry-brush edges",
    "shading": "dense screentone and crushed blacks",
    "palette": "monochrome high contrast",
    "composition": "restricted viewpoints, inserts, close-ups, page-turn reveals",
    "texture": "paper grain and visible crosshatching",
    "negative_style": "photorealistic skin, smooth airbrushed shading, glossy 3D render, generated text"
  }
}
```

Do not approve style until the samples show both attractive art and production stability.

## 3. Character Design

Use the approved style contract to write `02_characters/character_prompts.md` and `02_characters/characters.json`.

Each recurring character needs:

- stable `id`
- canonical prompt anchor
- face, hair, body, costume, posture, and signature detail
- negative anchor to prevent identity drift
- approved single-subject refs or a crop plan from review sheets

Advanced method: separate review refs from render refs.

- `02_characters/review_refs/`: contact sheets, turnarounds, expression sheets for human review
- `02_characters/render_refs/`: cropped single-subject images for model input

Never feed a multi-view sheet into panel rendering when a backend may interpret it as multiple people.

## 4. Anchor Assets

Write `03_anchors/anchor_bible.json` and `03_anchors/anchor_prompts.md`.

Anchor assets include:

- key props
- small objects with scale risk
- symbolic motifs
- recurring rooms, streets, doors, windows, furniture, and light sources
- scene continuity anchors that must survive close-ups and dialogue panels

Advanced method: treat important props like characters. Give them stable IDs, approved single-object refs, scale anchors, and negative prompts.

## 5. Page Director Plan

Write `04_page_plan/page_plan.json`, `04_page_plan/director_draft.md`, and optional `04_page_plan/layout_samples.json`.

The page plan owns:

- page count and page IDs
- dramatic purpose of each page
- emotional curve
- page-turn question or reveal
- rough panel budget
- dominant page read
- rough layout sample or thumbnail direction

Layout samples should be rough and cheap. They can be diagrammatic thumbnails, generated roughs, or JSON layout descriptions. Do not spend production rendering on unapproved page plans.

Advanced method: page plan first, panel prompts later. A page can fail even when every panel is pretty.

## 6. Storyboard And Panel Prompts

Write `05_storyboard/storyboard.json`, `05_storyboard/prompts.md`, and `05_storyboard/review.md`.

Each panel should carry:

- primary read
- action causality
- camera and crop strategy
- dialogue/caption intent
- style anchors, separate from story content
- character refs
- prop/location/scene anchor refs
- `content_prompt` for story/camera/continuity only
- negative prompt guardrails

Do not create new character designs, props, or scenes in the panel prompt unless the relevant gate is reopened.

## 7. Render QA

Render 2-3 calibration/key panels before full batch rendering. Track decisions in `07_renders/render_qa.json`.

`render_qa` approval also runs automatic checks on every accepted local image path:

- image path exists and is local
- accepted image path matches the panel's `render_results.json` output path
- file is non-empty and readable
- dimensions are at least 64x64
- image is not blank or near-uniform
- `07_renders/render_contact_sheet.jpg` is available after rendering when local panel images exist

QA should classify each issue:

- prompt issue: wording or negative prompt needs correction
- ref issue: character/prop/location ref is missing or wrong
- storyboard issue: panel action/camera/page plan needs reopening
- backend issue: seed, strength, LoRA, sampler, or resolution
- assembly issue: crop or lettering can be fixed later

Accepted panels must record machine-readable checks:

```json
{
  "panel_id": "p001_01",
  "image": "07_renders/p001_01_v001.png",
  "checks": {
    "style_pass": true,
    "identity_pass": true,
    "anchor_pass": true,
    "lettering_pass": true,
    "panel_meaning_pass": true
  }
}
```

Approve `render_qa` only when accepted panels preserve style, identity, anchors, panel meaning, and no generated lettering.

## 8. Page Assembly And Lettering

Assemble pages in `08_pages/`.

Text belongs here:

- balloons
- captions
- SFX
- signs
- title and credits

Generated panel art should stay text-free. Page approval freezes page order, panel placement, crops, gutters, lettering text, and export files.
