# Comic Directing

Use this compact reference for Lite and Storyboard routes. It replaces loading several overlapping directing files by default.

## 1. Beat Extraction

A source beat is a dramatic unit, not a sentence. Classify beats by function:

- setup: establishes person, place, mood, object, or promise
- approach: movement toward danger, intimacy, or information
- reveal: reader or character sees new information
- reaction: consequence lands emotionally
- escalation: threat, conflict, or desire increases
- reversal: expected meaning changes
- transition: time, place, or subject changes
- aftermath: silence, consequence, or changed state

For each beat, record the source fact, dramatic function, emotional intensity, required characters/locations, continuity changes, and whether to compress, normalize, expand, or save for a page turn.

## 2. Editorial Compression

Adaptation is selection. Preserve cause, turning points, and emotional contract; compress repeated exposition, static backstory, and already-understood feelings.

Useful compression moves:

- montage for routine time or repeated action
- object insert for memory, guilt, clue, or desire
- reaction panel for consequence
- caption only when art cannot carry the needed fact
- symbolic image when prose is reflective or abstract

Avoid one-sentence-one-panel adaptation. If a panel only illustrates a sentence without changing reader knowledge, emotion, rhythm, or continuity, merge or cut it.

## 3. Pacing

Panel count is story meaning.

- routine information: 1-2 panels
- action plus reaction: 2-3 panels
- suspenseful approach: 3-6 panels
- major reveal: setup/detail/reaction/reveal, often 3-6 panels plus page turn
- emotional silence: 1-4 panels depending on whether the silence changes pressure
- transition: montage, caption, establishing image, or motif

Page density:

- low: 1-3 panels, one dominant idea, silence or spectacle
- medium: 4-6 panels, normal scene movement
- high: 7-9 panels, montage, panic, argument, fragmented perception

Split a page or panel when it introduces several first-time subjects at once: new location, new character-scale symbol, new threat, lore reveal, and protagonist state change.

## 3b. Two-Level Directing Pass

Separate page direction from panel direction.

### Page Director

The Page Director owns the reader's experience across the whole page:

- page dramatic purpose
- emotional curve from first panel to last
- dominant page read
- page-turn strategy or withheld question
- rhythm: dense, sparse, silent, escalating, fragmented, or symmetrical
- layout intent: dominant panel, top-row compression, object insert, silent beat, diagonal instability
- reader eye path and reading order
- which panel is the anchor, reveal, reaction, or release

Do this before choosing every individual shot. A page can fail even if every panel is attractive.

### Panel Director

The Panel Director works inside the approved page plan:

- panel primary read
- camera choice and why this shot beats the default shot
- acting/body language/action causality
- focal subjects and safe area
- scene continuity anchor
- prop scale and reference priority
- crop strategy: what must not be cropped vs what edges may crop
- render risks: duplicated refs, missing scene, oversized prop, style drift, AI text

Panel direction should serve the page rhythm. Do not let every panel become a separate illustration competing for attention.

## 4. Camera Ladder

Camera choices express information and emotion.

- extreme wide/wide: geography, isolation, atmosphere, scale
- medium: blocking, ordinary action, dialogue
- close-up: emotion after information changes
- extreme close-up/insert: clue, tactile dread, hand, eye, object
- POV/restricted view: shared ignorance, voyeurism, danger, partial knowledge
- high angle: vulnerability, surveillance, being trapped
- low angle: threat, power, awe
- dutch/fisheye/distorted: instability, panic, supernatural pressure
- silhouette/back view/profile: withheld identity, distance, ritual, ambiguity

For high-intensity beats, compare at least two shots before choosing. Do not let fear default to a screaming face close-up.

Shot planner:

```text
beat function:
reader knowledge:
character knowledge:
default shot:
stronger alternative:
chosen shot:
reason:
```

## 5. Metaphor Literalization

Literary prose often personifies abstract forces. Do not automatically turn that prose figure into a visible character.

Use this check for illness, death, fate, grief, memory, luck, inspiration, social pressure, narrator metaphors, and similar abstractions:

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

Default translations:

- illness: cold light, breath, frost, stillness, shallow posture, closed room, doctor props
- death/fate: empty space, threshold, clock, unattended object, shadow direction
- grief/memory: missing object, repeated composition, negative space, tactile fragment
- fear: restricted viewpoint, body reaction, distorted space, withheld cause

Only create a visible entity when the genre calls for allegorical or supernatural characters. If visible, keep it subordinate to the human/emotional beat and avoid costume-like props unless they are source-critical.

## 6. Information And Detail Hierarchy

Every panel needs one primary read. Secondary details must stay subordinate.

Detail levels:

- clean: small panels, dialogue, fast acting, mobile readability
- natural: default lived-in settings with meaningful props
- rich_controlled: covers, splash panels, establishing shots, ornate locations, major reveals

For each panel, define:

```json
{
  "primary_read": "one thing the reader must understand first",
  "detail_level": "clean | natural | rich_controlled",
  "meaningful_details": ["story-relevant props, textures, or atmosphere"],
  "background_noise_allowed": "low | medium | high",
  "perspective_rule": "consistent room perspective / flat stage / deep wide shot",
  "light_rule": "single clear direction or readable light path",
  "detail_limits": ["avoid unrelated clutter", "avoid impossible object shapes"]
}
```

## 7. Text-Image Strategy

Captions and dialogue should not merely name what the art already shows.

- direct: text and image say the same thing; use sparingly for clarity or emphasis
- complement: text gives context while image gives emotion/action
- counterpoint: text says one thing while image reveals another
- dramatic_irony: reader sees what the speaker does not know
- unreliable: visible evidence contradicts text
- silent: image carries the beat

Prefer complement, counterpoint, dramatic irony, or silence when it increases tension without changing source facts.

## 8. Page Turns And Foreshadowing

Use a page turn or scroll gap when the reader should experience delayed information: reveal, reversal, death/injury, confession response, joke payoff, or identity change.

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

Plants can be object clues, behavior clues, environment clues, repeated composition, gaze direction, sound, or absence.

## 9. Continuity Locks

Before panels, lock character and location facts.

Character permanent anchors:

- silhouette, face shape, hair, costume base, palette, posture, signature props

Scene state:

- expression, injury, dirt/rain/tears, disguise, held item, distance, body orientation

Location anchors:

- doors, windows, furniture, light sources, props, entrances, relative positions, what each character can see

Do not rely on chat memory for continuity. Put state in files.

## 10. Review Checklist

Run this before prompts or rendering:

- Would the scene read if all narration disappeared?
- Did compression preserve cause and effect?
- Does panel count match dramatic importance?
- Does each page have one clear hierarchy?
- Are shot choices motivated by reader knowledge or emotion?
- Could any visual metaphor be misread as a literal new character, costume, weapon, or joke prop?
- Are accent colors reserved for the correct motif or character?
- Are major reveals planted when the source supports it?
- Are captions/dialogue short and designed around negative space?
- Are character and location states carried forward?
- Is the prompt stage ready, or does the director draft still need approval?
