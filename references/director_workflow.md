# Comic Director Workflow

This skill should solve the director layer before image generation. The output should feel like a professional comic script, not illustrated prose.

## Stage 1: Source Beat Extraction

Convert prose into source beats. A source beat is not a sentence; it is a dramatic unit.

Beat types:

- setup: establishes person, place, mood, or object
- approach: a character moves toward danger, intimacy, or information
- reveal: the reader or character sees new information
- reaction: a character processes what changed
- escalation: threat, conflict, or emotion increases
- reversal: expected meaning changes
- release: tension breaks
- transition: time/place/subject changes
- aftermath: consequence lands

For each beat, record:

- source quote or paraphrase
- dramatic function
- emotional intensity from 1 to 10
- required characters and locations
- continuity facts created or changed
- whether it deserves normal, expanded, compressed, or page-turn treatment

## Stage 2: Character Lock [HARD GATE]

Before panels, lock character cards. Separate permanent anchors from scene state.

Permanent anchors:

- silhouette
- face shape
- hair
- costume base
- palette
- posture
- signature props

Scene state:

- expression
- wounds
- dirt, rain, sweat, tears
- disguise
- item held
- distance from other characters

### Stage 2b: Production Reference Image Generation [GATE — USER MUST APPROVE]

After writing character sheets and motif/prop inventory but BEFORE any panel rendering, generate production reference images for every named character and every core motif/signature prop. This is a hard gate. Do not skip this step.

Separate review and render refs:

- `review_refs/`: contact sheets, two-view character sheets, prop turnarounds, multi-view sheets, and comparison boards for human approval.
- `render_refs/`: cropped single-subject model inputs. These must contain one person or one object only, on a clean background, with no text.

Do not feed contact sheets or multi-view references to final panel rendering. A two-view character sheet can be interpreted as two people; a prop turnaround can be interpreted as multiple objects.

There are **two paths** for character references. Ask the user which path for each character. Both paths converge on the same output: approved reference images stored in `characters.json`.

---

#### Path A: User-Provided Reference Images

The user uploads existing images (photos, drawings, actor references, concept art, etc.) as character anchors.

**Process:**
1. Ask the user: "Do you have reference images for {character_name}?"
2. If yes, receive the images and store them in the project's `refs/` directory
3. The user-provided images become the character's `ref_images` — no generation needed
4. These images become approved `ref_images`; later storyboard panels must attach them as panel-level `character_refs`
5. The edit model preserves the character's identity from the reference

**Advantage:** Strongest identity consistency. The model directly references a real image. No iteration needed.

**When to use:**
- User has a clear visual reference in mind (e.g., "a young Peter Cushing", "the creature from Pan's Labyrinth but bigger")
- User wants actor-based casting
- User is adapting their own work and has existing concept art

#### Path B: AI-Generated from Text Description

No reference images exist. Generate character references purely from the novel's description and character sheet.

**Process (for edit backends with multipart_edit):**

1. **Create a rough character block-in sketch** as the base image:
   - Simple silhouette, body proportions, costume shape — nothing polished
   - Use geometric shapes and basic tonal blocks, not photorealistic gradients
   - Purpose: give the edit model enough structure to work with, without imposing a specific face

2. **Generate the front view reference:**
   ```bash
   NOVEL_TO_COMIC_IMAGE_API_URL="http://..." \
   NOVEL_TO_COMIC_IMAGE_API_PROTOCOL="multipart_edit" \
   NOVEL_TO_COMIC_IMAGE_REFS="refs/{char_id}_blockin.png" \
   NOVEL_TO_COMIC_IMAGE_SEED="42" \
   python3 scripts/render_panels.py ... --limit 1
   ```
   The prompt describes the character from the character sheet. The block-in provides composition structure.

3. **Iterate if needed:** Review the front view. If face/proportions are wrong, adjust the block-in or prompt and re-generate. Up to 3 attempts before asking the user for guidance.

4. **Generate the three-quarter view using the approved front view as reference:**
   ```bash
   NOVEL_TO_COMIC_IMAGE_REFS="refs/{char_id}_front_v001.png,refs/{char_id}_blockin.png"
   ```
   This leverages the model's reference-image capability — the front view anchors the face identity while the block-in guides the new angle.

5. **Generate expression/action variants** (optional) using both approved references:
   ```bash
   NOVEL_TO_COMIC_IMAGE_REFS="refs/{char_id}_front_v001.png,refs/{char_id}_3qtr_v001.png"
   ```

**Advantage:** No external assets needed. Works for any character describable in text.

**When to use:**
- Novel characters with detailed written descriptions
- Non-human entities (cosmic horrors, monsters) where user refs are unlikely
- User doesn't have reference images and prefers the model to invent from the text

---

#### Common Output (Both Paths)

For each character, produce a locked identity sheet before any expressive variants:

1. **Front identity view** — full body, neutral standing pose, neutral expression, signature props visible, clean background
2. **Three-quarter identity view** — full body, same scale, same baseline, same camera, same lighting, same costume
3. **Profile identity view** (optional) — full body, same scale and frame contract
4. **Expression/action variants** (optional) — bust expression sheet, hand/prop details, or action poses. These can vary crop and pose, but they do not replace the identity refs.

Identity refs must share one frame contract:

```json
{
  "canvas": "832x1248",
  "crop": "full_body",
  "camera": "eye_level_orthographic",
  "pose": "neutral_standing",
  "feet_baseline": 0.92,
  "head_top": 0.10,
  "body_height_ratio": 0.82,
  "background": "plain_light_gray",
  "lighting": "soft_even_front_light"
}
```

Do not approve identity refs that use low angles, wide-angle distortion, crouching/running poses, dramatic shadows, scenery backgrounds, inconsistent crop, or different character scale. Those images may be useful as action refs, but not as identity refs.

**Reference image prompt template (Path B only):**

```text
Character reference sheet for {character_id}: {name}.
{age, body type, face, hair, costume, palette, signature props}.
Full-body neutral standing pose, front view, eye-level orthographic camera, plain light gray background.
Feet aligned to the same baseline, head top aligned to the same guide, body fills about 82 percent of the canvas.
Style contract: {approved style_contract medium, line, shading, palette, composition}.
Clean consistent line art, full body visible, no cropping, no text.
```

For the three-quarter view:

```text
Character reference: {name}, three-quarter full-body identity view.
Same visual anchors as front view reference: {hair, face, costume details}.
Neutral standing pose, same canvas, same feet baseline, same head-top guide, same body scale, same lighting, same plain background.
Neutral expression unless the character sheet requires a fixed default expression.
Style contract: {approved style_contract medium, line, shading, palette, composition}.
No dramatic pose, no low angle, no wide-angle distortion, no cropping, no text.
```

**Review checklist before user approval (both paths):**

- [ ] Face shape, age, and hair match the character sheet
- [ ] Costume and signature props present and correct
- [ ] No AI-slur/slop artifacts (plastic skin, glossy smoothness, photorealistic creep)
- [ ] Line quality matches the chosen texture preset
- [ ] All reference images of the same character look like the SAME person (consistent face, consistent build)
- [ ] Front and three-quarter identity refs use the same canvas, full-body crop, baseline, head-top guide, camera, background, and lighting
- [ ] Identity refs are neutral standing poses, not action poses or beauty portraits
- [ ] Growth stage is correct (if the character changes across chapters)
- [ ] Character is visually distinct from other characters (different silhouette, different face, different posture)

**After approval:**
- Store reference image paths in `characters.json` under each character's `ref_images` field
- Store identity ref metadata: `purpose`, `ref_type`, `frame`, and `locks`
- Record the reference paths in `series_bible.json` under `character_refs`
- These paths become the `character_refs` for every panel that character appears in
- For final panel rendering, do not rely on global `NOVEL_TO_COMIC_IMAGE_REFS` for character identity. Use panel-level `character_refs`; reserve global refs for extra style sheets, neutral canvases, or calibration images.

#### Core Motif / Signature Prop References

For any object the story asks the reader to recognize across panels, create a top-level `props` entry and approved single-object refs. This is mandatory for easily misread objects such as animal parts, talismans, dolls, masks, unusual tools, weapons, plants, disease symbols, occult objects, and small named objects.

Each prop entry needs:

- `prompt_anchor`: precise object description
- `scale_anchor`: size relationship such as `palm-sized`, `fits in one hand`, `smaller than a teacup`, or `beside matchbox for scale`
- `negative_anchor`: common wrong readings plus `multiple copies` and `oversized`
- approved `ref_images` in `render_refs/`

Attach prop refs at panel level:

```json
"prop_refs": [
  {
    "prop_id": "prop_001",
    "reference_image": "render_refs/prop_001_single_v001.png",
    "purpose": "core_prop",
    "priority": 5,
    "strength": 0.8
  }
]
```

If `multipart_edit` can only accept 1-3 images, choose refs by priority: current core prop or focal character first, then other principal subjects, then supporting characters/style/fallback.

## Stage 3: Location Lock

Create a location card for recurring scenes. Include doors, windows, furniture, light sources, props, entrances, and relative positions.

For adjacent panels in one location, track:

- who is inside/outside
- what each character can see
- camera side of the room
- opened/closed doors
- visible props
- light direction

## Stage 4: Storytelling Planners

Before `director_draft.md` or `storyboard.json`, write planner notes for scenes where pacing, camera, reveal, or text-image relation matters.

### Shot Type Planner

For each scene:

```text
Scene pressure:
Reader knowledge:
Character knowledge:
Shot ladder:
Required unusual shots:
Shots to avoid:
Reason:
```

For high-intensity beats, compare at least two camera options before choosing one. Do not let fear default to a screaming face close-up. Consider low-angle distortion, high-angle vulnerability, character POV, threat POV, dutch angle, extreme close-up insert, silhouette, or extreme wide scale contrast.

### Pacing Planner

Classify each scene or beat before assigning panel count:

- suspense
- action
- reveal
- dialogue
- transition
- aftermath
- mixed

Then choose page density: low, medium, or high. Panel count follows dramatic function; do not use a fixed number of panels per paragraph or page.

### Information Density Planner

Give each page and panel a primary read. Split a page when it introduces several first-time major subjects at once, such as a monster, deep-sea setting, ship, scream, and giant hand.

Each panel records:

```json
{
  "primary_read": "what the reader must process first",
  "secondary_details": ["optional details"],
  "overload_risk": "low | medium | high"
}
```

### Metaphor Literalization Planner

Before drawing a literary personification or abstract force, decide whether it should be visible at all.

Use this check for illness, death, fate, grief, memory, luck, inspiration, social pressure, or narrator metaphors.

```text
source phrase:
abstract force:
reader should read it as:
do not let it read as:
visual translation:
accent color owner:
forbidden concrete props:
```

Default translations:

- illness: cold light, breath, frost, stillness, shallow posture, closed room, doctor props
- death/fate: empty space, shadow direction, threshold, clock, unattended object, repeated silhouette
- grief/memory: missing object, repeated composition, negative space, tactile fragment
- fear: restricted viewpoint, body reaction, distorted space, withheld cause

Only create a visible entity when the project genre calls for allegorical or supernatural characters. If visible, keep it subordinate to the human/emotional beat and avoid costume-like props unless they are source-critical.

### Believability / Detail Balance Planner

For each panel with props, architecture, background texture, or complex light, record:

```json
{
  "detail_level": "clean | natural | rich_controlled",
  "meaningful_details": ["story-relevant props, textures, or atmosphere"],
  "background_noise_allowed": "low | medium | high",
  "perspective_rule": "consistent room perspective / flat stage / deep wide shot",
  "light_rule": "clear light path",
  "detail_limits": ["avoid unrelated clutter", "avoid impossible object shapes"]
}
```

Use this to prevent AI-looking images without making every panel sparse. Covers, splash pages, establishing shots, and ornate locations can be richly detailed when the focal hierarchy stays clear.

### Foreshadow Planner

Before major payoffs, create plant/payoff chains:

```json
{
  "motif_id": "water_at_window",
  "payoff": "the creature is already outside",
  "plants": [
    {"panel_id": "p001_03", "visible_detail": "water streak on glass", "seen_by": "reader"},
    {"panel_id": "p002_02", "visible_detail": "wet footprint", "seen_by": "both"}
  ]
}
```

### Text-Image Planner

For captions and important dialogue, choose one relationship:

- direct
- complement
- counterpoint
- dramatic_irony
- unreliable
- silent

Prefer complement, counterpoint, or dramatic irony when it increases tension without changing source facts.

## Stage 5: Director Draft

Before `storyboard.json`, write a director draft for important scenes.

For each scene:

```text
Scene purpose:
Emotional curve:
Information withheld:
Information revealed:
Recommended page count:
Panel rhythm:
Pacing class and density:
Information-density risk:
Page turn or scroll reveal:
Shot pattern:
Foreshadow chain:
Text-image strategy:
Continuity risks:
```

For key beats, propose two shot plans and choose one.

Example:

```text
Beat: Wang sees the spirit painting a human skin.
Plan A: six-panel slow reveal: approach, door crack, back, skin rack, pupil reaction, head turn.
Plan B: one splash reveal after a silent approach page.
Choice: Plan A if suspense is the priority; Plan B if shock spectacle is the priority.
```

## Stage 6: Storyboard

Turn the chosen director draft into panels. Each panel must include:

- beat type
- panel purpose
- pacing weight
- pacing class
- information-density primary read
- camera
- shot plan for high-intensity beats
- composition
- action
- expression or body language
- transition from previous panel
- continuity dependencies
- text-image relationship when caption or dialogue is present
- foreshadowing role when the panel plants, escalates, pays off, or misdirects a clue
- dialogue/caption/SFX if needed

## Stage 7: Review Before Prompts

Ask these questions before image generation:

- Would the scene still read correctly if all narration was removed?
- Does the panel sequence create suspense, impact, or emotional change?
- Did any panel merely illustrate a sentence without adding comic function?
- Are character and location states carried forward?
- Is there a clear rhythm of wide, medium, close, insert, reaction, and reveal shots?
- Did high-intensity beats compare camera alternatives before settling on a shot?
- Does any page overload the reader with several first-time subjects?
- Do captions/dialogue and images repeat each other, or do they complement/counterpoint/create irony?
- Are major reveals planted with visual clues when the source supports it?
- Could any visual metaphor be misread as a literal new character, costume, weapon, or joke prop?
- Are accent colors reserved for the page's true thematic owner rather than a throwaway metaphor?

### Stage 7b: Character Description Scan [HARD GATE — MANDATORY]

Before rendering, scan EVERY panel `content_prompt` or renderer-composed final prompt for character physical descriptions. This is a 30-second check that prevents hours of re-rendering.

**Rule:** Every character in a panel must have explicit physical anchors in the content/final prompt — hair, build, face, clothing. The content/final prompt, identity negative prompt, AND character reference images must all agree. Style terms must come from the approved `style_contract`, `style_anchors`, or rare panel-local `style_prompt`, not from character anchors. See `references/character_consistency.md` for the full mandatory ruleset.

**Scan script pattern:**

```python
for panel in panels:
    prompt = panel.get("content_prompt") or panel.get("prompt", "")
    chars = panel.get("characters", [])
    for char_id in chars:
        if char_id == "char_narrator":
            assert "short neat dark hair" in prompt.lower(), \
                f"{panel['panel_id']}: MISSING hair description"
            assert "long hair" in panel.get("negative_prompt", "").lower(), \
                f"{panel['panel_id']}: MISSING 'long hair' in negative prompt"
```

**Why:** In the Dagon project (June 2026), 45/47 narrator panels had no hair description in the prompt. The AI randomized hair length across panels (short → long → short), making the character unrecognizable. Character reference images were passed to the API but were NOT sufficient alone.

**Fix pattern:** Carry the character's `prompt_anchor` from `characters.json` into the panel `content_prompt`, or add it while composing the final render prompt, for every panel where that character appears. Carry `negative_anchor` into the panel `negative_prompt` or final negative prompt. These anchors are only for identity and continuity; medium, line, shading, palette, and rendering style come from `style_contract`/`style_anchors`. Never assume the model will infer physical traits from context or reference images.

## Stage 8: Pre-Render Layout Preview [USER REVIEW GATE]

Before spending API time on expensive renders, generate **layout wireframes** of every page for user approval. These are quick PIL-generated images showing:

- Panel frames with IDs and shot types
- Caption box positions and text
- Dialogue bubble positions
- SFX placements
- Beat type badges (setup/reveal/climax/etc.)
- Page turn design notes

**No AI calls needed** — pure programmatic drawing with Pillow/ImageDraw. Each page preview takes < 1 second to generate.

**What to review:**
- Panel reading order and flow
- Caption/dialogue placement doesn't overlap key art areas
- Shot variety (not all medium shots)
- Page turn reveals are positioned correctly
- Panel count matches dramatic weight of the scene

**User must approve layouts before rendering begins.** Fix layout issues in the storyboard (by adjusting lettering_space, panel count, or shot sizes) — not after renders are done.

## Stage 8b: Lock Storyboard For Rendering [USER APPROVAL GATE]

After script, pacing, layout, character references, and prompt review are approved, freeze the editable storyboard into a render package:

```bash
python3 scripts/validate_storyboard.py projects/sample/storyboard.json
python3 scripts/lock_storyboard.py projects/sample --approved-by reviewer
```

Use `project/storyboard.json` for draft edits and `project/render_package/storyboard.locked.json` for real image generation. If any panel text, prompt, camera, layout, or character reference changes after approval, run the lock step again before calling a real backend.

## Stage 9: Single-Pass Panel Rendering

Render each panel directly from a neutral starting canvas. **Do NOT generate separate "base images" per panel** — it doubles API calls with no benefit when style is already controlled by other means.

### CRITICAL: Render at Target Aspect Ratio

**Do NOT render all panels at the same resolution and crop later.** The AI composes the image for whatever canvas shape you give it. If you render a wide establishing shot on a 2:3 portrait canvas, the AI centers the subject for portrait — then cropping to 16:9 cuts off the top and bottom, losing important content.

**Instead: create multiple neutral canvases at different aspect ratios.** The AI composes correctly for each frame from the start.

```python
# Canvas dimensions by shot size — all ~800px on the short side
CANVAS_SIZES = {
    "extreme_wide": (1400, 600),   # 2.33:1  — cinematic splash
    "wide":          (1200, 675),   # 16:9    — landscape
    "medium":        (768, 1024),   # 3:4     — standard portrait
    "close_up":      (900, 900),    # 1:1     — square face/intensity
    "extreme_close_up": (900, 900), # 1:1     — square detail
    "insert":        (800, 800),    # 1:1     — square object
    "over_the_shoulder": (768, 1024), # 3:4   — portrait
}
```

Generate one neutral gray PNG for each size, then for each panel, pick the canvas matching its shot size.

**Single-pass approach (for edit backends like FireRed multipart_edit):**

1. Generate neutral canvases at each target size (solid gray PNGs) — `refs/neutral_{size}.png`
2. For each panel, select the canvas matching its shot size
3. Send ONE API call: sized canvas + character refs + full prompt → final panel
4. No post-render cropping needed — the panel already fits its cell
5. Run panels in parallel (ThreadPoolExecutor, 6 workers)

### Rendering for layout-spanning panels

Some panels span multiple grid columns or rows (splash panels, full-width strips). These need wider or taller canvases:

- **Full-width panel** (spans entire page width): use `wide` or `extreme_wide` canvas
- **Half-page splash**: use `extreme_wide` canvas at larger pixel dimensions, e.g. (1600, 800)
- **Tall panel** (spans 2 rows in a side column): use `medium` canvas at double height, e.g. (768, 2048)

The storyboard's `layout_grid` determines which panels need special sizing. The render script reads the layout grid and selects the appropriate canvas.

## Stage 10: Page Assembly

Combine individual panel renders into full comic pages — **programmatic, no AI.**

**Page layout is defined by `layout_grid` in the storyboard, NOT by a uniform row calculator.** See `references/page_layouts.md` for the full layout template system.

### Assembly algorithm

1. Read the page's `layout_grid` from the storyboard
2. For each row in the grid, calculate row pixel height from `height_fraction` × available page height
3. For each column in a row, calculate column pixel width from `columns` fractions × available page width
4. Place each panel image into its allocated cell — scale to fit, center if aspect ratio differs slightly
5. Add gutters (consistent width across project) and margins
6. Add page numbers — bottom center, small, subtle

### Handling aspect ratio mismatches

Panels rendered at their target aspect ratio should fit their grid cells closely. Small mismatches (< 5%) are handled by scaling to fit with letterboxing. Large mismatches indicate a storyboard error — the panel's shot size doesn't match its layout cell.

### Layout validation before assembly

Before placing panels, validate:

- Each panel ID in `layout_grid` exists in the page's panel list
- Every panel in the page appears exactly once in `layout_grid`
- Column fractions sum to ~1.0 for each row
- Row height fractions sum to ~1.0
- Full-width panels are not placed in partial-width cells
- Insert/extreme_close_up panels are not placed in full-width cells (waste of space)

## Stage 11: Lettering

Add captions, dialogue bubbles, and SFX to assembled pages — **programmatic, no AI.**

**Caption boxes:** Dark semi-transparent rectangle + white text, placed at the `lettering_space` position specified in the storyboard (top_left, bottom_center, etc.).

**Dialogue bubbles:** White ellipse with tail pointing to the speaker. Positioned to avoid overlapping key art.

**SFX:** Large stylized text placed at panel edges or action centers. Use a bold/large font variant.

**Font requirements:** A CJK-compatible TrueType font. Use system fonts (PingFang, Hiragino, STHeiti on macOS) or download a free comic font.

**Why programmatic lettering:** AI image models routinely generate garbled or hallucinated text. Prompts include "no text, no speech bubbles" specifically so lettering can be added cleanly in post-production. This also allows editing and translation without re-rendering.
