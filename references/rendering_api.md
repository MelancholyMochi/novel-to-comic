# Rendering API

Keep image generation as a replaceable backend. The comic pipeline should work even when rendering is disabled.

## Where API Details Belong

Put stable API guidance in this reference:

- provider choices
- required environment variables
- request/response shape
- output file naming
- retry and correction policy
- safety and rights checks

Do not put API keys, account IDs, private endpoints, or one user's local secrets in the skill. Use environment variables or a project-local ignored config file.

## Backend Contract

Real image backends must render from a locked storyboard package by default:

```text
project/
  PROJECT_INDEX.md
  01_style/
    style_approval.json            style_sample gate
  02_characters/
    character_approval.json        character_design gate
  03_anchors/
    anchor_approval.json           anchor_assets gate
  05_storyboard/
    storyboard.json                editable draft
    storyboard_prompt_approval.json
  06_production/
    render_package/
      storyboard.locked.json       approved render input
      storyboard_approval.json     lock metadata and storyboard hash
      render_manifest.json
      prompts.md
```

Create the package after human review:

```bash
python3 scripts/validate_storyboard.py projects/sample/05_storyboard/storyboard.json
python3 scripts/approval_gates.py status projects/sample
python3 scripts/lock_storyboard.py projects/sample --approved-by reviewer
```

There are two approval layers:

- Stage gates live in project folders. `lock_storyboard.py` refuses to create the render package until `style_sample`, `character_design`, `anchor_assets`, `page_plan`, and `storyboard_prompts` are approved. The storyboard stage gate writes `05_storyboard/storyboard_prompt_approval.json`.
- The render package then records `06_production/render_package/storyboard_approval.json`, which is lock metadata containing the approved storyboard hash. `render_panels.py` checks this adjacent file for real image backends and refuses to render if the locked storyboard hash no longer matches.

`scripts/render_panels.py` allows `manual` prompt review on draft storyboards. For `openai_images`, `custom_http`, `comfyui`, and `stable_diffusion`, render from `06_production/render_package/storyboard.locked.json` by default. It also requires every panel character to have approved `characters[].ref_images` and matching panel-level `character_refs`. Use `--allow-unapproved` only for deliberate experiments.

Every rendering backend should accept a panel render job:

```json
{
  "job_id": "p001_01_v001",
  "panel_id": "p001_01",
  "kind": "character_reference | style_test | panel | correction",
  "prompt": "string",
  "negative_prompt": "string",
  "aspect_ratio": "1:1 | 2:3 | 3:2 | 9:16 | 16:9 | custom",
  "camera": {
    "shot_size": "wide",
    "angle": "low_angle",
    "viewpoint": "restricted"
  },
  "information_density": {
    "primary_read": "string",
    "secondary_details": ["string"],
    "overload_risk": "low"
  },
  "believability": {
    "meaningful_details": ["string"],
    "background_noise_allowed": "low",
    "perspective_rule": "string",
    "light_rule": "string",
    "detail_limits": ["string"]
  },
  "text_image_relationship": "direct | complement | counterpoint | dramatic_irony | unreliable | silent",
  "foreshadowing": {
    "role": "none | plant | escalation | payoff | red_herring",
    "motif_id": "string",
    "visible_detail": "string",
    "seen_by": "reader | character | both | neither"
  },
  "style_anchors": ["string"],
  "prop_refs": [
    {
      "prop_id": "prop_001",
      "reference_image": "path-or-url",
      "purpose": "core_prop",
      "priority": 5,
      "strength": 0.8
    }
  ],
  "character_refs": [
    {
      "character_id": "char_001",
      "reference_image": "path-or-url",
      "strength": 0.75
    }
  ],
  "reference_images": [
    {
      "reference_image": "path-or-url",
      "purpose": "style | calibration | neutral_style_fallback",
      "priority": 90
    }
  ],
  "seed": 12345,
  "output_path": "renders/p001_01_v001.png"
}
```

Every backend should return a render result:

```json
{
  "job_id": "p001_01_v001",
  "panel_id": "p001_01",
  "status": "succeeded | failed | skipped",
  "output_path": "renders/p001_01_v001.png",
  "provider": "openai_images | comfyui | stable_diffusion | custom_http | manual",
  "model": "string",
  "seed": 12345,
  "error": ""
}
```

## Recommended Backends

### OpenAI Images

Good for quick managed image generation and editing when the project uses OpenAI APIs.

Expected environment variables:

```text
OPENAI_API_KEY
NOVEL_TO_COMIC_IMAGE_MODEL
```

Use for:

- style tests
- character reference sheets
- panel images
- image edits or corrections when supported by the selected model

Default to `gpt-image-2` for new OpenAI projects. Use `gpt-image-1.5`, `gpt-image-1`, or `gpt-image-1-mini` only for compatibility, cost, or account-availability reasons.

For simple one-prompt rendering, use the Image API. For conversational or multi-turn image editing, use the Responses API with image generation as a tool.

### ComfyUI

Good for controllable local or hosted workflows, especially with reference images, ControlNet-like constraints, LoRAs, and consistent style pipelines.

Status: adapter hook. `scripts/render_panels.py --backend comfyui` validates the call path but needs a project-specific workflow mapping before it can submit render jobs.

Expected environment variables:

```text
COMFYUI_API_URL
COMFYUI_WORKFLOW_PATH
```

Use for:

- long-form consistency
- fixed workflows
- reference-heavy production
- batch rendering
- page layout masks and panel compositing when paired with a cut-tree or polygon layout contract

For comic page geometry, `bmad4ever/comfyui_panels` is a useful MIT-licensed reference for panel cuts, polygon panels, masks, borders, and layout detection. Keep story decisions in `storyboard.json`; use ComfyUI Panels-style geometry only after panel purpose and reading order are decided. See `references/comfyui_panels_layout.md`.

### Stable Diffusion HTTP Adapter

Use when the user has an Automatic1111-compatible or custom HTTP server.

Status: adapter hook. `scripts/render_panels.py --backend stable_diffusion` needs endpoint-specific payload mapping before it can submit render jobs.

Expected environment variables:

```text
SD_API_URL
SD_MODEL
```

Use for:

- local generation
- low-cost iteration
- style/seed control

### Custom HTTP

Use when the user has deployed a custom remote image model and can expose an HTTP endpoint.

Expected environment variables:

```text
NOVEL_TO_COMIC_IMAGE_API_URL
NOVEL_TO_COMIC_IMAGE_API_KEY
NOVEL_TO_COMIC_IMAGE_MODEL
NOVEL_TO_COMIC_IMAGE_API_AUTH_HEADER
NOVEL_TO_COMIC_IMAGE_API_AUTH_PREFIX
NOVEL_TO_COMIC_IMAGE_API_TIMEOUT
NOVEL_TO_COMIC_IMAGE_API_RETRIES
NOVEL_TO_COMIC_IMAGE_API_EXTRA_JSON
NOVEL_TO_COMIC_IMAGE_API_PROTOCOL
NOVEL_TO_COMIC_IMAGE_REFS
NOVEL_TO_COMIC_IMAGE_SEED
NOVEL_TO_COMIC_IMAGE_STEPS
NOVEL_TO_COMIC_IMAGE_TRUE_CFG_SCALE
```

Only `NOVEL_TO_COMIC_IMAGE_API_URL` is required. The script sends a `POST` request with this JSON shape:

```json
{
  "job_id": "p001_01_v001",
  "panel_id": "p001_01",
  "kind": "panel",
  "prompt": "string",
  "negative_prompt": "string",
  "aspect_ratio": "1:1",
  "size": "1024x1024",
  "camera": {},
  "information_density": {},
  "believability": {},
  "text_image_relationship": "silent",
  "foreshadowing": {},
  "style_anchors": ["horror_manga_bw"],
  "character_refs": [],
  "seed": 12345,
  "model": "string"
}
```

The remote server should return one of these fields:

```json
{
  "image_base64": "base64-png-or-jpeg",
  "model": "model-name"
}
```

or:

```json
{
  "b64_json": "base64-png-or-jpeg",
  "model": "model-name"
}
```

or:

```json
{
  "image_url": "https://example.com/generated.png",
  "model": "model-name"
}
```

Nested variants are also accepted, such as:

```json
{
  "data": [
    {
      "b64_json": "base64-png-or-jpeg"
    }
  ]
}
```

or:

```json
{
  "result": {
    "image_url": "https://example.com/generated.png"
  }
}
```

Use a one-panel smoke test first:

```bash
NOVEL_TO_COMIC_IMAGE_API_URL="https://your-server.example/render" \
NOVEL_TO_COMIC_IMAGE_API_KEY="..." \
python3 scripts/render_panels.py projects/sample/06_production/render_package/storyboard.locked.json projects/sample/07_renders --backend custom_http --limit 1
```

For multipart image-to-image edit servers, use `multipart_edit`:

```bash
NOVEL_TO_COMIC_IMAGE_API_URL="https://your-server.example/edit" \
NOVEL_TO_COMIC_IMAGE_API_PROTOCOL="multipart_edit" \
NOVEL_TO_COMIC_IMAGE_SEED="60" \
NOVEL_TO_COMIC_IMAGE_STEPS="32" \
NOVEL_TO_COMIC_IMAGE_TRUE_CFG_SCALE="4.0" \
NOVEL_TO_COMIC_IMAGE_NEGATIVE_PROMPT="no text, no letters, no captions, no speech bubbles, no sound effects, no signs, no watermark" \
NOVEL_TO_COMIC_IMAGE_LORA_SCALE="1.0" \
python3 scripts/render_panels.py projects/sample/06_production/render_package/storyboard.locked.json projects/sample/07_renders --backend custom_http --limit 1
```

This endpoint sends `multipart/form-data` with repeated `images` file fields plus `prompt`, `seed`, `num_inference_steps`, `true_cfg_scale`, optional `negative_prompt`, optional `lora_enabled` (boolean), optional `lora_scale` (float), optional `extra_prompt`, optional `width` and `height` (integers). It returns raw PNG/JPEG bytes.

For `multipart_edit`, the renderer chooses reference images in this order:

1. Panel-level `prop_refs` for the current core motif/signature prop.
2. Panel-level focal `character_refs`.
3. Other panel-level `prop_refs` and `character_refs`.
4. Panel-level `reference_images`, useful for style sheets, calibration panels, or neutral fallback.
5. Extra comma-separated global references from `NOVEL_TO_COMIC_IMAGE_REFS`.

Only the first three resolved references are sent, because many edit endpoints cap image inputs at three.

Production refs must be single-subject. Use `review_refs/` for two-view character sheets, contact sheets, prop turnarounds, and human approval boards. Use `render_refs/` for cropped single-person or single-object refs sent to the backend. Multi-view images can be interpreted as multiple characters or multiple objects.

If a panel has no panel-level refs and `NOVEL_TO_COMIC_IMAGE_REFS` is unset, `scripts/render_panels.py` creates and attaches a neutral fallback canvas so edit backends that require at least one image do not fail on empty environment/establishing shots. Override with `--fallback-reference path/to/image.png` or disable with `--no-fallback-reference`.

**Width and height parameters:** Always pass both `width` and `height` together (never pass only one). Use multiples of 16. Default recommended size is 832×1248 (≈1M pixels, portrait 2:3). Larger sizes are slower and risk GPU OOM.

```bash
# Recommended sizes (multiples of 16, ~1M pixel area):
-F "width=832" -F "height=1248"   # portrait 2:3, ~1.04M px (default)
-F "width=1024" -F "height=1024"  # square 1:1, ~1.05M px
-F "width=768" -F "height=1024"   # portrait 3:4, ~0.79M px
-F "width=1024" -F "height=1536"  # portrait 2:3, ~1.57M px (higher quality, slower)
```

Env var overrides:
```bash
NOVEL_TO_COMIC_IMAGE_WIDTH="832"
NOVEL_TO_COMIC_IMAGE_HEIGHT="1248"
```

If not set, the script derives width/height from the job's `aspect_ratio` field, defaulting to 832×1248.

**LoRA control (critical for comic style):** Many image-edit servers load a realism/photo-realistic LoRA by default (e.g., OmniRealism). This LoRA pushes output toward glossy photorealism — the exact opposite of comic line art. For comic/manga output:

```bash
NOVEL_TO_COMIC_IMAGE_LORA_ENABLED="false"
```

This disables the realism LoRA and lets the base model produce illustration/comic-style output. Set `lora_enabled=true` and `lora_scale=0.8` only when you explicitly want photo-realistic style transfer.

**Anti-slop for edit backends:** Edit models (FireRed, InstructPix2Pix) preserve the texture of the input image. A smooth gradient base image produces glossy AI output. To get comic-style output:
- **First priority:** disable the realism LoRA with `NOVEL_TO_COMIC_IMAGE_LORA_ENABLED=false`
- Use base images with the target texture: real comic pages, ink drawings, rough sketches, or a previously-accepted calibration panel
- Pass the strongest anti-slop negative prompt via `NOVEL_TO_COMIC_IMAGE_NEGATIVE_PROMPT`: `"smooth plastic skin, airbrushed, 3D render, photorealistic, glossy, digital art smooth shading, bloom lighting, CGI, uncanny valley, perfect skin, over-rendered, wax figure, soft gradient, photorealism, beauty portrait, soft focus"`
- If style is still too glossy, add `NOVEL_TO_COMIC_IMAGE_EXTRA_PROMPT` to inject style-enforcing tokens: `"rough ink line art, crosshatching, dry brush texture, halftone dots, visible paper grain, hand-drawn comic style, no smooth rendering, no digital polish"`

### Manual

Use when rendering is disabled or done outside the agent. The skill should still output prompts and render jobs.

## Render Passes

### Optimized Pipeline (Recommended)

The Dagon project (June 2026) validated a streamlined pipeline that avoids unnecessary API calls:

1. **Character reference pass** — Render reference sheets for recurring characters. Store in `02_characters/review_refs/` for human approval, crop production inputs into `02_characters/render_refs/`, and record approved refs in `02_characters/characters.json`. This is a hard gate — user must approve before panel rendering.
2. **Single-pass panel rendering** — One API call per panel. Use a neutral canvas as the starting image for all panels. Do NOT generate per-panel intermediate base images — the neutral canvas + character refs + full prompt produce the final panel directly.
3. **Correction pass** — Re-render failed or rejected panels. Use the failed panel's base image or a same-scene successful panel as the starting image for better consistency.

**Skip the separate base-image generation pass.** It doubles API calls (47 base images + 47 final renders = 94 calls for the Dagon project). The neutral canvas approach achieves the same result in one pass.

### Full Pipeline (for projects without established style)

1. **Style calibration pass (required for edit backends)**
   - Before full rendering, run 2-3 calibration panels covering a character panel, a prop/motif panel, and an environment/empty panel if the project has one.
   - For `multipart_edit`: find 2-3 real comic pages in the target style as reference images. Pass them via `NOVEL_TO_COMIC_IMAGE_REFS`. The edit model preserves their texture.
   - If no real reference pages exist: render a calibration panel with exaggerated style tokens first, review it, then use that output as the reference for subsequent panels.
   - **Calibration checks**: no AI lettering; no duplicated characters/props from reference sheets; no multi-view ref interpreted as multiple subjects; core prop scale is correct; genre atmosphere matches the brief; period/costume details hold; action causality reads.
   - **Anti-slop check**: Does the output have visible ink lines, not smooth shading? Are shadows hard-edged, not airbrushed? If the calibration output is glossy/smooth, strengthen the negative prompt and re-test before batch rendering.
   - Do not batch-render until the calibration panel passes review.
2. Character reference pass
   - Render reference sheets or portraits for recurring characters.
   - Store reference paths in `series_bible.json`.
3. Key panel pass
   - Render the most important reveal/emotion/action panels first.
   - Use these to catch style drift early.
4. Full panel pass
   - Batch render panels after story, style, and references are stable.
   - For large jobs, split evenly into independent batches:
     ```bash
     python3 scripts/render_panels.py project/06_production/render_package/storyboard.locked.json project/07_renders \
       --backend custom_http --batches 3 --parallel 4
     ```
   - Each `batch_XX/` directory gets its own `render_jobs.json` and `render_results.json`; the parent output dir receives merged manifests and copied successful/placeholder images.
   - Failed real renders create clearly marked placeholder panels and `missing_panels.json` so page assembly can continue before local rerenders.
5. Correction pass
   - Re-render or edit panels that fail review.

## Correction Triggers

Re-render or edit when:

- wrong character design
- wrong outfit or growth stage
- wrong location state
- missing prop
- unreadable action
- emotion does not match panel purpose
- generated text appears in the image
- insufficient lettering space
- style drift

## File Naming

Use stable names:

```text
renders/
  style_v001_01.png
  char_001_ref_v001.png
  p001_01_v001.png
  p001_01_v002.png
render_jobs.json
render_results.json
```

## Post-Processing: Page Assembly and Lettering

After all panels are rendered, assemble them into pages and add text — programmatically, without AI.

### Page Assembly

Use PIL/Pillow to combine individual panel renders into full comic pages:

- Each panel is cropped to its shot-appropriate aspect ratio (see `references/director_workflow.md` Stage 9 for the shot-to-ratio mapping)
- Panels are arranged in reading order on a page canvas with gutters and margins.
- If `layout_grid.rows` or `pre_splash_row` is present, the assembler uses row `height_fraction`, `columns`, and panel IDs.
- If resolved `panel_polygons` are present, the assembler clips panels to those polygon masks.
- If layout metadata is absent or incomplete, the assembler falls back to automatic row layout.
- Export full-page PNGs to `08_pages/`; add `--pdf` and/or `--cbz` for packaged reading copies.

```bash
python3 scripts/assemble_pages.py 06_production/render_package/storyboard.locked.json 07_renders 08_pages --pdf --cbz
```

**No AI is used for assembly.** AI compositing is unreliable for precise layout and introduces artifacts at panel boundaries.

### Lettering

Add captions, dialogue bubbles, and SFX to assembled pages using PIL ImageDraw:

- **Captions:** Dark semi-transparent boxes with white text at `lettering_space` positions
- **Dialogue bubbles:** White ellipses with tails, positioned to avoid key art
- **SFX:** Large stylized text placed at panel edges

**Prompts must include "no text, no speech bubbles, no watermark"** so lettering space is clean. Text added by the AI model is almost always garbled or hallucinated — programmatic lettering ensures readable, editable text.

### Fonts

Use CJK-compatible TrueType fonts. macOS system fonts that work:
- `/System/Library/Fonts/PingFang.ttc`
- `/System/Library/Fonts/STHeiti Light.ttc`
- `/System/Library/Fonts/Hiragino Sans GB.ttc`

For comic-specific fonts (hand-drawn feel), download free options like ZCOOL KuaiLe or use the system fonts above.

## Production Rule

Rendering should consume `06_production/render_package/storyboard.locked.json`, not raw novel text or editable draft `05_storyboard/storyboard.json`. If the storyboard has not passed review, generate prompts only and delay image calls.
