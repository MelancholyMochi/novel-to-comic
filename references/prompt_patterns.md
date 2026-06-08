# Prompt Patterns

Use panel prompts that are concrete, visual, and continuity-aware.

## Content Prompt Template

Keep story content separate from visual style. Panel-level `content_prompt` owns narrative content, camera, action, continuity, composition, and text-safe space. It should not repeat the project style preset, medium, line texture, palette, screentone, brushwork, or anti-AI style tokens. The renderer combines `content_prompt` with the approved style contract from `style_anchors`, `style_prompt`, `global_style`, or `assets/style_presets.json`.

Style contracts are structured fields, not keyword strings: `medium`, `line`, `shading`, `palette`, `composition`, and `negative_style` are the minimum stable fields. Extra fields such as `texture`, `character_rendering`, and `background_density` may be added when they help preserve consistency.

```text
{character references with visual anchors}.
Scene: {location and time}. Location anchor: {repeat stable room/corridor/street anchor and light source from locations[].prompt_anchor}. 
Action: {one clear action}. 
Expression: {specific emotion}. 
Camera: {shot size, angle, viewpoint, lens feel/distortion if relevant}. 
Composition: {foreground/midground/background, focal point, reading direction}. 
Information: {primary read only; secondary details kept subordinate}. 
Believability: {simple physical layout, meaningful props only, consistent perspective and light direction}. 
Lighting and mood: {lighting, weather, color mood}. 
Leave clean negative space for {dialogue/caption placement} if needed. 
No text, no letters, no captions, no speech bubbles, no sound effects, no signs, no watermark, no extra limbs, no character design changes.
```

Optional panel-level `style_prompt` is only for local style exceptions such as "flashback panel uses softer graphite shading" or "dream panel uses heavier blacks." Do not put scene action or plot information in `style_prompt`.

## Camera Prompt Rule

The prompt must carry the final Shot Type Planner choice. Do not write only "scary close-up" when the storyboard chose a stronger camera. Spell out the camera:

```text
Camera: low-angle distorted perspective from floor level, door towering above him, slight fisheye panic.
```

For POV panels, name whose POV and what information is restricted:

```text
Camera: Wang's restricted POV through a door crack; only the brush hand and hanging skin are visible.
```

## Information Density Rule

The prompt should emphasize the panel's `information_density.primary_read`. Secondary details can appear, but must not compete with the first read.

Weak:

```text
Monster, deep sea, ship, screaming sailor, giant hand, storm, moon, city, all dramatic.
```

Stronger:

```text
Primary read: one wet giant hand curls over the ship rail. The sailor is a small blurred silhouette in the background; deep sea darkness is only atmosphere.
```

## Metaphor Prompt Rule

When the source uses personification for an abstract force, do not prompt it as a literal character by default.

Weak:

```text
A tall shadowy Pneumonia figure with red fists reaches toward the window.
```

Stronger:

```text
Primary read: cold illness entering the room as environment, not a monster. Frost creeps across the edge of the window glass, warm studio light dulls to grey, Johnsy's brush pauses mid-stroke and her shoulders tighten. No visible monster, no hands, no gloves, no costumed villain.
```

Use concrete props only when they belong to the source or to a locked motif. High-saturation body parts, gloves, weapons, or glowing eyes are high-risk symbols because the reader may read them as literal character design.

## Detail Balance Rule

Make the image believable by organizing detail, not by stripping it away. A good comic image can be rich, dense, and atmospheric if the reader still understands the primary read.

Use one of three levels:

### Clean

For small panels, dialogue, mobile/webtoon readability, fast drafts, or moments where acting is the point.

Prompt language: `clean readable silhouettes, simple believable setting, a few story-relevant props, calm negative space, consistent perspective and light direction`

Negative language: `random clutter, meaningless tiny details, impossible objects, warped furniture, generated text, watermark`

### Natural

Default for most panels.

Prompt language: `believable lived-in setting, layered foreground/midground/background, story-relevant props, readable focal hierarchy, consistent perspective and light direction, texture supports the mood`

Negative language: `nonsensical props, fused objects, inconsistent perspective, inconsistent light direction, unreadable focal point, generated text, watermark`

### Rich Controlled

For covers, splash pages, establishing shots, horror reveals, markets, temples, laboratories, city streets, ornate rooms, and other moments where richness is part of the promise.

Prompt language: `rich atmospheric detail with clear focal hierarchy, dense but organized environment, secondary details subordinate to the main silhouette, layered texture, believable object placement, controlled light path`

Negative language: `unreadable composition, equal-detail everywhere, random unrelated objects, impossible geometry, fused objects, generated text, watermark`

For warm hand-drawn animation in clean or natural panels:

```text
calm hand-painted background, simple believable room, few meaningful household objects,
clear window geometry, consistent sunlight direction, soft simplified texture
```

Avoid the phrase "highly detailed everywhere." If richness is needed, ask for organized density: foreground/midground/background, one focal subject, subordinate secondary details, and a clear value path.

## Text-Image Rule

Do not render captions, dialogue, or speech bubbles into generated art. Still design the image around the planned relationship:

- complement: image carries emotion/action while later text gives context
- counterpoint: image quietly contradicts later text
- dramatic_irony: image reveals something the speaker cannot see
- unreliable: image gives evidence against the narrator
- silent: leave the beat text-free

All render-stage negative prompts must include:

```text
no text, no letters, no captions, no speech bubbles, no sound effects, no signs, no watermark
```

Dialogue, captions, SFX, signs, and readable labels are added later by the page assembly/lettering script only.

## Scene Continuity Rule

Do not let dialogue panels or close-ups erase the setting. Every panel in a continuing scene should repeat at least one concrete location anchor from `locations[].prompt_anchor` or `scene_continuity.persistent_elements`.

Use this pattern:

```text
Scene continuity: same cramped parlor as previous panel, dark floral wallpaper behind them, round table edge in foreground, oil lamp on the left casting the same warm light direction.
```

For close-ups:

```text
Close-up still inside the same parlor; keep the dark floral wallpaper and left-side oil lamp glow visible as blurred background anchors.
```

For reverse angles:

```text
Reverse angle from the same side of the room, preserving the round table between them and the same window behind Mrs. White.
```

Negative prompt when scene dropout appears:

```text
blank background, empty gradient background, floating head, studio portrait, missing room, missing furniture, inconsistent location, changed light direction
```

## Character Reference Prompt

```text
Character design sheet for {character_id}: {name}. 
{age, body, face, hair, costume, palette, signature props}. 
Neutral pose, front view and three-quarter view, consistent comic line art, plain background, no text.
```

For review, a two-view sheet is fine. Before production rendering, crop it into single-subject `render_refs/` images. Do not send multi-view sheets to panel generation.

## Core Prop Reference Prompt

Core motifs and signature props need production refs before full rendering:

```text
Single-object production reference for {prop_id}: {name}.
{specific material, shape, texture, age, color, silhouette}.
Scale anchor: {palm-sized, fits in one hand, smaller than a teacup, beside matchbox for scale}.
Plain background, one object only, no hands unless scale requires a simple neutral hand, no text.
```

Panel prompts that use the prop must repeat the size relation:

```text
The dried monkey paw is palm-sized, fits in one hand, smaller than a teacup, lying beside a matchbox for scale.
```

Negative prompt:

```text
human hand, living animal, full creature, monster claw, multiple copies, giant object, oversized, text, letters, captions, speech bubbles, sound effects, signs, watermark
```

## Continuity Negative Prompt

Use only the relevant constraints:

```text
wrong hair color, changed costume, missing signature prop, extra characters, unreadable hands, distorted face, cropped head, text, watermark, logo, speech bubbles baked into art
```

## Anti-Slop / De-Oiling

AI image models can drift toward glossy, airbrushed, 3D-rendered looks. Counter this with style-specific texture controls, but do not overload every prompt with the full anti-slop list. Use the smallest negative prompt that fixes the actual failure mode.

### Core Anti-Slop Tokens

Use when the model is drifting glossy or photoreal:

```text
smooth plastic skin, airbrushed, 3D render, photorealistic, glossy,
digital art smooth shading, CGI, generated text, watermark
```

For stubborn realism drift, add a stronger second line:

```text
uncanny valley, perfect skin, cosmetic ad, over-rendered, wax figure, soft focus
```

Use positive style contract fields instead of only negative pressure:

```text
hand-drawn comic line art, visible ink lines, controlled texture,
natural paper or print texture, style-appropriate shading
```

Choose texture language from the selected style contract. Do not force crosshatching, screentone, or dry brush onto watercolor, webtoon, pencil, or animation-style projects unless that is the chosen style.

### Model-Aware Tuning

**Image-edit models (FireRed, InstructPix2Pix):** The base image strongly influences output texture. A smooth gradient base produces smooth AI output. Use a base image with the target texture: a comic page, ink drawing, or rough sketch. Pass real comic pages as `NOVEL_TO_COMIC_IMAGE_REFS` — the model preserves their texture.

**Realism LoRA interference:** A realism LoRA (e.g., OmniRealism) fights comic style. Either remove it or double the anti-realism negative tokens. If the model is loaded with a realism LoRA, add `photorealistic skin texture, hyperrealistic detail, 8k resolution, raw photo` to the negative prompt.

**Txt2img models (SD, Flux, DALL-E):** Put `comic panel, hand-drawn line art` at the START of the prompt. Do not bury it after the scene description.

### Style Reference Strategy (edit backends)

For `multipart_edit` backends, style control comes from the reference image:

1. Before batch rendering, find 2-3 comic pages in the target style
2. Pass them as `NOVEL_TO_COMIC_IMAGE_REFS` — up to 3 images
3. The edit model preserves their texture and shading patterns
4. If no reference pages exist: render a **style calibration panel** first with exaggerated style tokens, then use that output as the reference for the real batch

### Line Art Quality Checklist

Before accepting a panel, check:

- Are ink lines visible, not just shaded volumes?
- Is there crosshatching or screentone, not smooth gradients?
- Do shadows have hard edges, not soft airbrushed falloff?
- Is the face rendered with line work, not porcelain-smooth skin?
- Does the image read as "drawn" not "rendered"?

## Style Translation

If the user asks for a living artist's exact style, translate it into neutral traits:

- panel density
- black-and-white vs color
- line weight
- screen tone density
- facial exaggeration level
- cinematic lighting
- background detail level
- era, genre, and mood
