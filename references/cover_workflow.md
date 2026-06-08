# Cover Workflow

Use this reference when the user wants to design a comic, manga, webtoon, or book cover before adapting pages.

## Principle

A cover is a reader promise. It should sell the central tension, genre, tone, protagonist signal, and visual motif. It does not need to solve every interior design problem, but it should establish a direction strong enough to guide style tests and early marketing.

## Lightweight Flow

1. Extract only cover-relevant facts:
   - title or working title
   - genre and target audience
   - protagonist/antagonist or symbolic subject
   - central mystery, threat, desire, or emotional wound
   - setting/time period
   - one or two motifs that can carry the book visually
2. Write `cover_brief.md`.
3. Propose 2-4 cover concepts.
4. Recommend one concept with a short reason.
5. After selection, write `cover_prompts.md`.
6. If rendering, create manual render jobs first unless the backend is configured.

## Cover Brief Shape

```json
{
  "project": {
    "title": "string",
    "subtitle": "string",
    "format": "manga_volume | comic_issue | webtoon_thumbnail | novel_cover | poster",
    "trim_or_aspect_ratio": "2:3 | 3:4 | 1:1 | 9:16 | custom",
    "target_audience": "string",
    "style_preset": "string"
  },
  "reader_promise": {
    "genre": "string",
    "hook": "string",
    "emotional_tone": "string",
    "central_question": "string"
  },
  "design_constraints": {
    "title_safe_area": "top_third | middle | bottom_third | custom",
    "author_credit_area": "bottom | top | none",
    "spine_or_series_badge": "string",
    "must_avoid_spoilers": ["string"],
    "text_free_art_variant": true
  }
}
```

## Cover Concepts Shape

```json
{
  "concepts": [
    {
      "concept_id": "cover_a",
      "name": "string",
      "reader_promise": "string",
      "composition": "string",
      "subject_hierarchy": ["title", "protagonist", "motif", "setting"],
      "camera": {
        "shot_size": "close_up | medium | wide | symbolic | silhouette",
        "angle": "eye_level | low_angle | high_angle | dutch_angle",
        "viewpoint": "objective | character_pov | restricted"
      },
      "color_or_value_plan": "string",
      "motif": "string",
      "typography_area": "string",
      "spoiler_risk": "low | medium | high",
      "production_risk": "low | medium | high",
      "reason_to_choose": "string",
      "reason_to_reject": "string"
    }
  ],
  "recommended_concept_id": "cover_a"
}
```

## Prompt Contract

Cover prompts should include:

- cover format and aspect ratio
- title-safe negative space
- main visual hierarchy
- genre and tone
- approved style contract
- clear light/value plan
- text-free art instruction unless lettering is intentionally rendered later
- no generated text, no watermark
- default detail level `rich_controlled` unless the user asks for a minimalist cover

Template:

```text
Comic cover art, {format}, {aspect_ratio}.
Main subject: {subject hierarchy and pose}.
Composition: {large readable silhouette, title-safe area, author-credit space}.
Mood: {genre promise, emotional tone}.
Setting/motif: {specific motif}.
Style contract: {approved style_contract medium, line, shading, palette, composition}.
Detail balance: rich controlled detail, clear focal hierarchy, secondary details subordinate to main silhouette, readable at thumbnail size.
Production notes: text-free art variant, leave clean negative space for title and author credit.
Negative: generated text, watermark, logo, unreadable typography area, random extra characters, inconsistent costume, photorealistic drift unless requested.
```

## Character Status

If `characters.json` already has approved identity refs, cover prompts should attach them as `character_refs`.

If no approved identity refs exist, mark cover designs as provisional:

```json
{
  "character_design_status": "provisional_cover_design",
  "requires_identity_ref_followup": true
}
```

Do not let a provisional cover accidentally lock final character design. After the user approves a cover direction, produce identity refs using `references/character_consistency.md` before production pages.

## Review Checklist

- Reads clearly at thumbnail size.
- Title area is usable.
- The central hook is visible in one glance.
- Genre promise is accurate.
- Does not spoil a reveal the book needs to preserve.
- Main character or symbolic motif is memorable.
- Style can plausibly carry interior pages.
- If rendered, image has no generated text artifacts.
