# Examples

## Horror Reveal: One Sentence To Six Panels

Source:

```text
Wang pushed the door open and saw the spirit painting a human skin.
```

Weak adaptation:

```text
Panel 1: Wang opens the door and sees the spirit painting a skin.
```

Director adaptation:

Style is intentionally not repeated inside each panel. The project or renderer supplies the approved style contract; panels only carry `content_prompt` for story, camera, continuity, composition, and text-safe space.

```json
{
  "project": {
    "style_bible_id": "horror_manga_bw"
  },
  "source_beats": [
    {
      "beat_id": "beat_001",
      "source_text": "Wang pushed the door open...",
      "beat_type": "approach",
      "dramatic_function": "Move Wang from ignorance toward forbidden knowledge.",
      "emotional_intensity": 6,
      "recommended_treatment": "expand",
      "continuity_changes": ["Wang is outside the room; door is nearly closed."]
    },
    {
      "beat_id": "beat_002",
      "source_text": "...saw the spirit painting a human skin.",
      "beat_type": "reveal",
      "dramatic_function": "Reveal the hidden true nature of the woman.",
      "emotional_intensity": 9,
      "recommended_treatment": "page_turn",
      "continuity_changes": ["Spirit is inside the room; human skin hangs near the lamp."]
    }
  ],
  "pages": [
    {
      "page_id": "p001",
      "purpose": "Build dread before Wang understands what he is seeing.",
      "emotional_curve": "unease to shock",
      "page_turn": "reveal",
      "layout": "six-panel slow reveal",
      "panels": [
        {
          "panel_id": "p001_01",
          "source_beat_ids": ["beat_001"],
          "beat_type": "approach",
          "beat": "Wang reaches the door.",
          "panel_purpose": "Place him outside the forbidden room.",
          "pacing_weight": 2,
          "time_effect": "short_pause",
          "location_id": "loc_room_door",
          "characters": ["char_wang"],
          "camera": {
            "shot_size": "medium",
            "angle": "eye_level",
            "viewpoint": "objective"
          },
          "composition": "Wang in foreground, closed door dominating the right side.",
          "transition_from_previous": "none",
          "action": "Wang raises one hand toward the door.",
          "expression": "uneasy restraint",
          "body_language": "shoulders tight, breath held",
          "dialogue": [],
          "caption": "",
          "sfx": ["creak"],
          "content_prompt": "char_wang in a plain scholar robe approaches a closed wooden door at night, tense shoulders, one hand raised, dim corridor, oil-lamp glow leaking from the crack, leave clean negative space near top left, no text.",
          "style_prompt": "",
          "prompt": "",
          "negative_prompt": "modern clothes, extra characters, changed costume, text, watermark",
          "style_anchors": ["horror_manga_bw"],
          "continuity_dependencies": ["door closed", "Wang outside"],
          "continuity_changes": ["Wang touches the door"],
          "director_reason": "The approach panel creates physical distance and gives the reader time to anticipate danger."
        },
        {
          "panel_id": "p001_02",
          "source_beat_ids": ["beat_001"],
          "beat_type": "approach",
          "beat": "The door opens a narrow crack.",
          "panel_purpose": "Restrict the reader's information.",
          "pacing_weight": 2,
          "time_effect": "short_pause",
          "location_id": "loc_room_door",
          "characters": [],
          "camera": {
            "shot_size": "insert",
            "angle": "eye_level",
            "viewpoint": "restricted"
          },
          "composition": "Extreme narrow vertical slit of light between dark door panels.",
          "transition_from_previous": "moment_to_moment",
          "action": "The door opens just enough to see moving shadow.",
          "expression": "",
          "body_language": "",
          "dialogue": [],
          "caption": "",
          "sfx": [],
          "content_prompt": "Narrow door crack glowing with warm oil-lamp light, dark wooden panels, a distorted moving shadow barely visible inside, restricted insert view, no text.",
          "style_prompt": "",
          "prompt": "",
          "negative_prompt": "wide open door, visible full monster, text, watermark",
          "style_anchors": ["horror_manga_bw"],
          "continuity_dependencies": ["same wooden door", "lamp inside room"],
          "continuity_changes": ["door slightly open"],
          "director_reason": "The insert delays the reveal and turns the door into a visual threshold."
        },
        {
          "panel_id": "p001_03",
          "source_beat_ids": ["beat_002"],
          "beat_type": "reveal",
          "beat": "A figure sits with its back to Wang.",
          "panel_purpose": "Show the secret without explaining it yet.",
          "pacing_weight": 3,
          "time_effect": "slow_motion",
          "location_id": "loc_inner_room",
          "characters": ["char_spirit"],
          "camera": {
            "shot_size": "medium",
            "angle": "back_view",
            "viewpoint": "character_pov"
          },
          "composition": "Seen through the door crack: back of the spirit at a table, brush hand moving.",
          "transition_from_previous": "subject_to_subject",
          "action": "The spirit paints at the table with its back turned.",
          "expression": "hidden",
          "body_language": "unnaturally still except for the brush hand",
          "dialogue": [],
          "caption": "",
          "sfx": ["scratch"],
          "content_prompt": "Restricted doorway POV, back view of char_spirit seated at a low table, long hair falling down, brush hand moving, dim oil lamp, room details partially obscured by door frame, no text.",
          "style_prompt": "",
          "prompt": "",
          "negative_prompt": "front-facing face, modern table, extra characters, text, watermark",
          "style_anchors": ["horror_manga_bw"],
          "continuity_dependencies": ["spirit inside room", "Wang outside sees through crack"],
          "continuity_changes": ["spirit unaware of Wang"],
          "director_reason": "The back view preserves mystery while giving the reader a forbidden glimpse."
        },
        {
          "panel_id": "p001_04",
          "source_beat_ids": ["beat_002"],
          "beat_type": "reveal",
          "beat": "The human skin is visible.",
          "panel_purpose": "Let the reader decode the horror before Wang fully reacts.",
          "pacing_weight": 4,
          "time_effect": "slow_motion",
          "location_id": "loc_inner_room",
          "characters": [],
          "camera": {
            "shot_size": "insert",
            "angle": "low_angle",
            "viewpoint": "restricted"
          },
          "composition": "Human skin hanging beside the lamp, brush tray below.",
          "transition_from_previous": "aspect_to_aspect",
          "action": "Wet painted skin sways slightly.",
          "expression": "",
          "body_language": "",
          "dialogue": [],
          "caption": "",
          "sfx": ["drip"],
          "content_prompt": "Painted human skin hanging on a wooden rack beside an oil lamp, wet ink sheen, brush tray below, shadows crawling across the wall, restricted low insert angle, leave no readable text.",
          "style_prompt": "",
          "prompt": "",
          "negative_prompt": "gore excess, modern props, text, watermark, extra people",
          "style_anchors": ["horror_manga_bw"],
          "continuity_dependencies": ["skin rack near lamp"],
          "continuity_changes": ["human skin established as room prop"],
          "director_reason": "The object insert makes the reveal concrete and more frightening than a caption."
        },
        {
          "panel_id": "p001_05",
          "source_beat_ids": ["beat_002"],
          "beat_type": "reaction",
          "beat": "Wang realizes what he is seeing.",
          "panel_purpose": "Make the horror emotional instead of merely factual.",
          "pacing_weight": 4,
          "time_effect": "instant",
          "location_id": "loc_room_door",
          "characters": ["char_wang"],
          "camera": {
            "shot_size": "extreme_close_up",
            "angle": "eye_level",
            "viewpoint": "objective"
          },
          "composition": "Wang's eye fills the panel; reflected lamplight and skin shape in the pupil.",
          "transition_from_previous": "subject_to_subject",
          "action": "His pupil contracts.",
          "expression": "terror and disbelief",
          "body_language": "frozen",
          "dialogue": [],
          "caption": "",
          "sfx": [],
          "content_prompt": "Extreme close-up of char_wang's eye, pupil contracted, tiny reflection of warm lamplight and hanging skin shape, sweat at brow, fear and disbelief, no text.",
          "style_prompt": "",
          "prompt": "",
          "negative_prompt": "changed face, different eye color, text, watermark, extra eyes",
          "style_anchors": ["horror_manga_bw"],
          "continuity_dependencies": ["Wang outside door", "lamp reflection"],
          "continuity_changes": ["Wang understands the danger"],
          "director_reason": "The reaction panel converts information into emotion."
        },
        {
          "panel_id": "p001_06",
          "source_beat_ids": ["beat_002"],
          "beat_type": "escalation",
          "beat": "The spirit turns back.",
          "panel_purpose": "End the sequence by reversing the gaze.",
          "pacing_weight": 5,
          "time_effect": "instant",
          "location_id": "loc_inner_room",
          "characters": ["char_spirit"],
          "camera": {
            "shot_size": "close_up",
            "angle": "low_angle",
            "viewpoint": "character_pov"
          },
          "composition": "Spirit's head half-turned over shoulder, brush still raised, door crack framing the face.",
          "transition_from_previous": "moment_to_moment",
          "action": "The spirit turns toward Wang.",
          "expression": "calm recognition with hidden menace",
          "body_language": "still hand, turned neck, controlled posture",
          "dialogue": [],
          "caption": "",
          "sfx": [],
          "content_prompt": "Close-up from doorway POV, char_spirit turning over one shoulder, brush still raised, half-lit face, calm threatening expression, door frame cutting the composition, oil-lamp lighting, no text.",
          "style_prompt": "",
          "prompt": "",
          "negative_prompt": "full bright smile, modern makeup, extra characters, text, watermark",
          "style_anchors": ["horror_manga_bw"],
          "continuity_dependencies": ["spirit seated at table", "brush in hand", "door crack POV"],
          "continuity_changes": ["spirit notices Wang"],
          "director_reason": "The final panel turns Wang from observer into prey and creates the next-page hook."
        }
      ]
    }
  ]
}
```

## Why This Works

- The single prose sentence contains approach, reveal, reaction, and escalation.
- The sequence controls what the reader knows at each moment.
- The insert of the human skin is more cinematic than a direct caption.
- Wang's eye panel makes the reveal emotional.
- The last panel reverses the gaze and creates forward motion.
