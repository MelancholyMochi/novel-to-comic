# Storytelling Planners

Run these planners before writing final panels or prompts. They prevent the common failure mode where prose becomes a row of loosely related images.

## Shot Type Planner

For each scene, build a camera ladder before panel prompts:

```text
scene pressure:
reader knowledge:
character knowledge:
shot ladder:
required unusual shots:
shots to avoid:
reason:
```

Use shot choices as story logic:

- wide / extreme wide: scale, isolation, geography, threat size
- medium: readable blocking, dialogue, ordinary action
- close-up: emotion after information changes
- extreme close-up / insert: clue, body detail, object, tactile dread
- POV / restricted view: the reader shares a character's ignorance
- high angle: vulnerability, surveillance, being trapped
- low angle: threat, power, distorted scale
- dutch angle: instability, panic, moral or physical wrongness
- fisheye / distorted perspective: terror, delirium, supernatural pressure

Do not let fear default to "screaming face close-up." For a peak horror reaction, compare at least two camera solutions:

- face close-up
- low-angle distorted body pose
- POV with threat partly visible
- extreme close-up of hand/eye/object
- wide shot where the character is tiny under the threat

## Pacing Planner

Panel count follows beat function, not a fixed "one paragraph = six panels" rule.

Classify every scene or beat:

```text
suspense: slow information release, more small panels and inserts
action: cause/effect movement panels, medium to wide readability
reveal: delay, partial detail, reaction, then whole image or reversal
dialogue: fewer panels unless subtext or reaction timing matters
transition: compress with montage, caption, or establishing image
aftermath: silence, negative space, physical consequence
```

Suggested ranges:

- routine information: 1-2 panels
- dialogue exchange with subtext: 2-5 panels
- suspense approach: 4-8 panels across one or more pages
- major reveal: 1 large panel plus 2-5 setup/reaction panels
- action tactic change: 3-6 panels
- emotional climax or silence: 1-3 large panels, sometimes a full page

Before finalizing a page, name its pacing density:

```text
low density: one dominant idea, large panels, silence or spectacle
medium density: two or three ideas, normal reading
high density: many quick beats, montage, chase, argument, or panic
```

If one page contains more than one major new subject (monster, ship, deep sea, scream, giant hand), split the page or demote some elements into foreshadowing details.

## Information Density Planner

Each panel should have one primary read.

Allowed secondary details:

- 0-1 for small panels
- 1-2 for normal panels
- 2-3 for large panels

Split a panel when it asks the reader to process multiple first-time elements at once, such as:

- new character plus new location plus new monster
- action impact plus emotional reaction plus lore reveal
- dialogue exposition plus visual clue plus page-turn setup
- literary metaphor plus new character-scale visual symbol plus protagonist state change

## Metaphor Literalization Planner

Literary prose often personifies abstract forces. Do not automatically turn that prose figure into a visible character.

Before storyboarding an abstract force, fill this in:

```json
{
  "source_phrase": "cold unseen stranger",
  "abstract_force": "illness",
  "reader_should_read_it_as": "Johnsy becoming vulnerable to pneumonia",
  "do_not_let_it_read_as": "a costumed villain physically attacking her",
  "visual_translation": ["wind at the window", "frost creeping on glass", "Johnsy's brush pausing", "grey light replacing warm light"],
  "accent_color_owner": "the last leaf",
  "forbidden_concrete_props": ["red gloves", "monster hands", "weapon"]
}
```

Rules:

- Prefer environment, light, body reaction, absence, object state, or repeated motif.
- If an abstract force becomes visible, keep it vague: silhouette, weather pressure, shadow, reflection, or partial presence.
- Avoid high-saturation hands, eyes, teeth, gloves, weapons, or costume pieces unless the source or genre makes them essential.
- Before prompts, ask: "Will a first-time reader understand the symbol without thinking it is a new literal character?"

## Believability / Detail Balance Planner

AI images often feel fake when detail has no physical or story logic. Plan hierarchy before prompting: what should be rich, what should be quiet, and what must stay readable.

For each panel, define:

```json
{
  "primary_read": "one thing the reader must understand first",
  "detail_level": "clean | natural | rich_controlled",
  "meaningful_details": ["story-relevant props, texture details, or atmosphere"],
  "background_noise_allowed": "low | medium | high",
  "perspective_rule": "simple consistent room perspective / flat stage / deep wide shot",
  "light_rule": "single clear light direction or clear light path",
  "detail_limits": ["avoid unrelated clutter", "avoid impossible object shapes"]
}
```

Rules:

- Use meaningful props and textures; the number depends on panel size and dramatic function.
- Keep furniture, windows, doors, and shadows physically coherent. They can be complex in large or atmospheric panels.
- Choose one light direction and keep it consistent across nearby panels.
- Prefer clear silhouettes and value hierarchy over equal-detail everywhere.
- Do not fill empty space with unrelated AI clutter.
- Keep texture subordinate to story: wood grain, fabric, clouds, or books should not compete with the primary read.

For covers, splash pages, establishing shots, and important locations, use `rich_controlled`: dense but organized detail, layered depth, and a clear focal path.

## Foreshadow Planner

Create clue chains before major reveals. A good reveal feels surprising and inevitable.

For each important payoff, define:

```json
{
  "motif_id": "water_at_window",
  "payoff": "the sea creature is already outside",
  "plants": [
    {"panel_id": "p001_03", "visible_detail": "water streak on glass"},
    {"panel_id": "p002_02", "visible_detail": "wet footprint near desk"},
    {"panel_id": "p003_04", "visible_detail": "salt water beads under door"}
  ]
}
```

Foreshadowing can be:

- object clue: footprint, stain, broken latch, missing prop
- behavior clue: character avoids a window, lies too quickly, touches a scar
- environment clue: water line, smell, shadow, impossible wind
- composition clue: repeated shape, gaze direction, panel border motif
- sound clue: scratch, drip, distant knock, wrong silence

Use false leads sparingly. Mark whether the clue is visible to the reader, the character, both, or neither.

## Text-Image Planner

Captions and dialogue should not merely name what the art already shows. Decide the relationship:

- direct: text and image say the same thing; use only for clarity or intentional emphasis
- complement: text gives context while image gives emotion/action
- counterpoint: text says one thing while image reveals another
- dramatic irony: reader sees what the speaker does not know
- unreliable: text is contradicted by visible evidence
- silent: image carries the beat without text

Prefer tension-bearing combinations:

```text
caption: "I never truly saw them."
image: an eye outside the window watches him.
```

Before prompts, revise panels where the caption says "he was afraid" and the image is just "afraid face." The image should add cause, consequence, irony, motif, or withheld information.
