# Longform Series Bible

For long novels, memory is an artifact, not a feeling. Maintain a `series_bible.json` and update it after every batch.

## Series Bible Structure

```json
{
  "project": {
    "title": "string",
    "format": "string",
    "style_bible_version": "v001"
  },
  "global_style": {
    "format": "manga_page",
    "color_mode": "black-and-white",
    "line": "thin ink with dense shadows",
    "shading": "screentone",
    "panel_gutters": "narrow",
    "lettering": "clean rounded speech bubbles"
  },
  "characters": [
    {
      "id": "char_001",
      "name": "string",
      "status": "alive | dead | missing | unknown",
      "growth_stage": "stage_01",
      "appearance_anchors": ["string"],
      "voice": "string",
      "relationships": [{"character_id": "char_002", "state": "string"}],
      "knowledge": ["string"],
      "current_outfit": "string",
      "wounds": ["string"],
      "held_or_owned_props": ["string"],
      "last_seen": "chapter 12 page 8"
    }
  ],
  "character_arcs": [
    {
      "character_id": "char_001",
      "stages": [
        {
          "stage_id": "stage_01",
          "chapters": "1-10",
          "psychology": "fearful and avoidant",
          "visual_behavior": "small posture, lowered gaze, hesitant hands",
          "costume_or_palette_shift": "plain pale robes"
        },
        {
          "stage_id": "stage_02",
          "chapters": "11-30",
          "psychology": "decisive under pressure",
          "visual_behavior": "direct gaze, squared shoulders, faster actions",
          "costume_or_palette_shift": "darker outer robe"
        }
      ]
    }
  ],
  "locations": [
    {
      "id": "loc_001",
      "name": "string",
      "layout": "string",
      "visual_anchors": ["string"],
      "state": ["door broken", "lamp missing"],
      "last_seen": "chapter 6 page 3"
    }
  ],
  "plot_state": {
    "open_threads": ["string"],
    "resolved_threads": ["string"],
    "secrets": [{"secret": "string", "known_by": ["char_001"]}],
    "timeline": ["string"]
  },
  "batch_summaries": [
    {
      "batch_id": "chapter_001",
      "summary": "string",
      "continuity_changes": ["string"],
      "new_assets_needed": ["string"]
    }
  ]
}
```

## Update Rules

After every chapter or scene batch:

- update who is alive, dead, missing, injured, transformed, or disguised
- update who knows each secret
- update relationships
- update outfit, wounds, props, and location damage
- update character growth stage if behavior changes
- add new recurring motifs
- summarize the batch in 5-10 durable bullets

## Retrieval Rules

Before storyboarding a batch, load only:

- global style
- active characters
- active locations
- relevant open threads
- last 1-3 batch summaries
- any character arc stages involved

Do not stuff the entire long novel into context for every batch.
