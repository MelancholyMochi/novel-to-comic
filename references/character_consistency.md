# Character Consistency Rules

**MANDATORY.** These rules prevent the most common AI image generation failure: character traits drifting across panels (hair length, build, age, costume).

## Rule 1: Every Prompt Must Describe Physical Traits

For **every** character appearing in a panel, the prompt MUST include these explicit physical anchors:

- **Hair**: length, color, style (e.g., "short neat dark hair, 1920s side-parted hairstyle")
- **Build**: body type (e.g., "gaunt, thin, 30s")
- **Face**: key features (e.g., "gaunt face, deep-set eyes, sharp cheekbones")
- **Clothing**: what they wear (e.g., "rumpled white shirt, suspenders, rolled sleeves")

These anchors go directly in the prompt, near the character's first mention. Do NOT rely on character reference images alone — the model may not follow them.

### Correct:
```
A gaunt man with short neat dark hair, 1920s side-parted hairstyle, 
in rumpled clothes sits at a wooden desk...
```

### Wrong:
```
A gaunt man sits at a wooden desk...
```
(No hair, no clothing — model will randomize both across panels.)

## Rule 2: Negative Prompts Must Exclude Wrong Traits

For every character trait in the prompt, add the OPPOSITE trait to the negative prompt.

| Positive trait | Negative prompt additions |
|---|---|
| short neat dark hair | long hair, shoulder-length hair, messy long hair, flowing hair |
| gaunt thin build | muscular, heavyset, athletic build, bulky |
| 1920s clothing | modern clothing, t-shirt, hoodie, sneakers |
| male | female, woman, feminine |
| pale skin | tanned skin, dark skin |

## Rule 3: Production References Are Single-Subject

Human review refs and render refs are different artifacts:

- `review_refs/`: contact sheets, front+three-quarter sheets, expression sheets, multi-view prop sheets, and comparison boards for human approval.
- `render_refs/`: cropped single-person or single-object images only, with clean background and no text.

Never feed a multi-view/contact sheet directly to a production render backend. The model may read a two-view character sheet as two people, or a prop turnaround as multiple copies of the object. Before panel rendering, crop approved review sheets into single-subject `render_refs/` and mount only those single-subject images.

## Rule 4: Character Reference Images Are Always Passed

When using an image-edit API (FireRed multipart_edit, etc.), ALWAYS attach character reference images alongside the base image. In production storyboard panels, store these as panel-level `character_refs`:

```python
CHAR_REFS = {
    "char_narrator": [
        "renders/char_narrator_front_v001.png",
        "renders/char_narrator_3qtr_v001.png",
    ],
}
# For each panel, if character is present, add their refs:
cmd.extend(["-F", f"images=@{ref}"])
```

Reference images provide visual identity. Prompts provide text constraints. **Both are needed.**

## Rule 4b: Identity References Must Share One Frame Contract

Do not approve random attractive character portraits as identity refs. Identity refs are measurement anchors.

Every production character needs approved `front` and `three_quarter` identity refs with the same:

- canvas, recommended `832x1248`
- full-body crop
- eye-level orthographic or neutral camera
- neutral standing pose
- feet baseline near `0.92`
- head top near `0.10`
- body height ratio near `0.82`
- plain light background
- soft even lighting

Store that contract in `characters[].ref_images[].frame`:

```json
{
  "view": "front",
  "purpose": "identity",
  "ref_type": "identity",
  "path": "refs/char_narrator_front_fullbody_v001.png",
  "approved": true,
  "frame": {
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
}
```

Action poses, expression sheets, dramatic lighting, low angles, and cropped portraits may be useful supplemental refs, but they must be marked as `purpose: "action"` or `purpose: "expression"`. They should never replace the identity refs.

## Rule 5: Prop References Are Mandatory for Core Motifs

Core motifs and signature props use the same approval discipline as characters. If a story depends on a recognizable object, create a production prop record with approved single-object `ref_images`, then attach it as `prop_refs` on every panel where the object matters.

This is mandatory for objects that are easy to literalize incorrectly: animal parts, severed hands, talismans, dolls, masks, unusual tools, weapons, plants, disease symbols, occult objects, or objects named with misleading words.

Prop refs need:

- `review_refs/` sheet for user approval if useful
- `render_refs/` single-object crop for model input
- `prompt_anchor`: exact visual description
- `scale_anchor`: size relationship such as `palm-sized, fits in one hand, smaller than a teacup, beside a matchbox for scale`
- `negative_anchor`: wrong readings and scale failures, including `oversized`

Example:

```json
{
  "id": "prop_monkey_paw",
  "name": "The monkey's paw",
  "core": true,
  "prompt_anchor": "a dried shriveled monkey paw talisman, curled small fingers, leathery dark brown fur remnants",
  "scale_anchor": "palm-sized, fits in one hand, smaller than a teacup, beside a matchbox for scale",
  "negative_anchor": "human hand, living monkey, full animal, monster claw, giant hand, multiple paws, oversized",
  "ref_images": [
    {
      "view": "single_object_top",
      "purpose": "prop_identity",
      "ref_type": "prop",
      "path": "render_refs/prop_monkey_paw_single_v001.png",
      "approved": true
    }
  ]
}
```

Panel refs should prioritize the prop when it is the panel's focal subject:

```json
"prop_refs": [
  {
    "prop_id": "prop_monkey_paw",
    "reference_image": "render_refs/prop_monkey_paw_single_v001.png",
    "purpose": "core_prop",
    "priority": 5,
    "strength": 0.8
  }
]
```

## Rule 6: Pre-Render Scan (Mandatory)

Before starting any batch render, run a scan:

```python
for panel in panels:
    prompt = panel.get("content_prompt") or panel.get("prompt", "")
    chars = panel.get("characters", [])
    for char_id in chars:
        if char_id == "char_narrator":
            assert "short neat dark hair" in prompt.lower(), \
                f"{panel['panel_id']}: MISSING hair description for narrator"
            assert "long hair" in panel.get("negative_prompt", "").lower(), \
                f"{panel['panel_id']}: MISSING long hair in negative prompt"
```

**If the scan fails, fix prompts before rendering. Do not render with incomplete character descriptions.**

## Rule 7: Character Sheet as Source of Truth

Before generating any panel `content_prompt` values, define the canonical physical description in `characters.json`. Every panel that shows a character must derive identity wording from this sheet, either directly in `content_prompt` or when the renderer composes the final render prompt. Never invent new traits per panel.

```json
{
  "char_id": "char_narrator",
  "name": "The Narrator",
  "fixed_traits": {
    "hair": "short neat dark hair, 1920s side-parted hairstyle",
    "build": "gaunt, thin, early 30s",
    "face": "deep-set eyes, sharp cheekbones, haunted expression",
    "clothing": "rumpled white dress shirt, suspenders, rolled sleeves, loosened collar"
  },
  "prompt_anchor": "gaunt man with short neat dark hair, 1920s side-parted hairstyle, in rumpled white shirt with suspenders",
  "negative_anchor": "long hair, shoulder-length hair, messy long hair, modern clothing, t-shirt, muscular build"
}
```

The `prompt_anchor` is an identity anchor, not a style prompt. It should describe stable physical traits only: face, hair, build, clothing, distinctive marks, and other continuity-critical identity details. Put it in the panel `content_prompt` when the character appears, or have the renderer add it while composing the final render prompt.

The `negative_anchor` is identity-specific negative wording, such as forbidden hairstyles, clothing, age, build, or anatomy drift. Append it to the panel `negative_prompt` or renderer-composed final negative prompt.

Do not put medium, palette, linework, shading, brushwork, genre style, or anti-AI style tokens in character anchors. Project-level visual style belongs in the approved `style_contract`, `style_anchors`, and rare panel-local `style_prompt`.

## Why This Matters

AI image models do NOT have memory across generations. Each panel is an independent sample from the prompt distribution. Without explicit physical constraints in both the positive and negative prompt:

- Hair length will drift (short → shoulder-length → long → short)
- Build will drift (gaunt → average → muscular)
- Clothing will modernize (1920s → contemporary)
- Age will shift (30s → 50s → 20s)

Character reference images help but are NOT sufficient alone — the model may prioritize the base image composition or prompt description over the reference. The content/final prompt + identity negative prompt + reference image must ALL agree on what the character looks like.
