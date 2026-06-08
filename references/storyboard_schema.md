# Storyboard JSON Schema

Use this structure for `storyboard.json`. Keep IDs stable across batches.

```json
{
  "project": {
    "title": "string",
    "source": "string",
    "format": "manga_page | western_comic | webtoon | storyboard_only",
    "reading_order": "ltr | rtl | vertical",
    "target_audience": "string",
    "style_brief": "string",
    "style_bible_id": "style_v001"
  },
  "editorial_plan": {
    "target_pages": 24,
    "adaptation_strategy": "string",
    "scene_budgets": [
      {
        "scene_id": "scene_001",
        "source_range": "string",
        "dramatic_function": "string",
        "page_budget": 4,
        "pacing_class": "suspense | action | reveal | dialogue | transition | aftermath | mixed",
        "information_density": "low | medium | high",
        "treatment": "string",
        "must_keep": ["string"],
        "compress": ["string"],
        "omit": ["string"],
        "symbolic_or_visual_translation": ["string"],
        "foreshadowing": ["string"],
        "dialogue_to_invent": ["string"],
        "page_turn_candidates": ["string"]
      }
    ]
  },
  "storytelling_planners": {
    "shot_type_plans": [
      {
        "scene_id": "scene_001",
        "scene_pressure": "string",
        "reader_knowledge": "string",
        "character_knowledge": "string",
        "shot_ladder": [
          {
            "beat_id": "beat_001",
            "default_shot": "close_up",
            "stronger_alternative": "low_angle_distorted",
            "chosen_shot": "low_angle",
            "reason": "string"
          }
        ],
        "required_unusual_shots": ["pov", "dutch_angle", "extreme_wide"],
        "shots_to_avoid": ["repeated screaming close-ups"]
      }
    ],
    "pacing_plans": [
      {
        "scene_id": "scene_001",
        "pacing_class": "suspense | action | reveal | dialogue | transition | aftermath | mixed",
        "density": "low | medium | high",
        "panel_budget_reason": "string",
        "beats_to_expand": ["beat_001"],
        "beats_to_compress": ["beat_002"]
      }
    ],
    "foreshadow_chains": [
      {
        "motif_id": "string",
        "payoff": "string",
        "plants": [
          {
            "panel_id": "p001_01",
            "visible_detail": "string",
            "seen_by": "reader | character | both | neither"
          }
        ]
      }
    ],
    "text_image_plans": [
      {
        "panel_id": "p001_01",
        "relationship": "direct | complement | counterpoint | dramatic_irony | unreliable | silent",
        "reason": "string"
      }
    ]
  },
  "continuity": {
    "time_period": "string",
    "world_rules": ["string"],
    "open_threads": ["string"],
    "must_preserve": ["string"],
    "location_state": [
      {
        "location_id": "loc_001",
        "doors": ["front door closed"],
        "windows": ["west window half-open"],
        "furniture": ["screen stands behind table"],
        "props": ["skin rack near lamp"],
        "lighting": "single oil lamp from rear left"
      }
    ],
    "series_bible_refs": ["char_001.stage_02", "loc_001", "style_v001"]
  },
  "source_beats": [
    {
      "beat_id": "beat_001",
      "source_text": "string",
      "beat_type": "setup | approach | reveal | reaction | escalation | reversal | release | transition | aftermath",
      "dramatic_function": "string",
      "emotional_intensity": 1,
      "recommended_treatment": "compress | normal | expand | page_turn | splash",
      "continuity_changes": ["string"]
    }
  ],
  "characters": [
    {
      "id": "char_001",
      "name": "string",
      "aliases": ["string"],
      "role": "protagonist | antagonist | supporting | background",
      "personality": "string",
      "growth_stage": {
        "stage_id": "stage_01",
        "psychology": "string",
        "visual_behavior": "string",
        "voice": "string"
      },
      "visual_anchors": {
        "age": "string",
        "body": "string",
        "face": "string",
        "hair": "string",
        "costume": "string",
        "palette": "string",
        "signature_props": ["string"]
      },
      "ref_images": [
        {
          "view": "front | three_quarter | profile | expression | action",
          "purpose": "identity | expression | action | costume_detail | style",
          "ref_type": "identity | action | expression | style",
          "path": "refs/char_001_front_fullbody_v001.png",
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
          },
          "locks": {
            "identity": true,
            "costume": true,
            "body_proportion": true,
            "pose": false
          }
        }
      ],
      "state": {
        "current_emotion": "string",
        "injuries": ["string"],
        "temporary_changes": ["string"],
        "held_items": ["string"],
        "position": "string"
      }
    }
  ],
  "locations": [
    {
      "id": "loc_001",
      "name": "string",
      "visual_anchors": ["string"],
      "prompt_anchor": "stable scene anchor repeated in every panel prompt for this location",
      "persistent_elements": ["door/window/furniture/light source that must remain visible across dialogue panels"],
      "mood": "string",
      "ref_images": [
        {
          "view": "establishing | reverse_angle | detail",
          "purpose": "location_identity | lighting | continuity",
          "ref_type": "location",
          "path": "render_refs/loc_001_establishing_v001.png",
          "approved": true
        }
      ]
    }
  ],
  "props": [
    {
      "id": "prop_001",
      "name": "string",
      "role": "core_motif | signature_prop | clue | set_dressing",
      "core": true,
      "prompt_anchor": "single-object visual description",
      "scale_anchor": "palm-sized, fits in one hand, smaller than a teacup, beside matchbox for scale",
      "negative_anchor": "wrong object readings, multiple copies, oversized",
      "ref_images": [
        {
          "view": "single_object_front | single_object_top | detail",
          "purpose": "prop_identity | scale | texture | style",
          "ref_type": "prop",
          "path": "render_refs/prop_001_single_v001.png",
          "approved": true,
          "review_source": "review_refs/prop_001_turnaround_v001.png"
        }
      ]
    }
  ],
  "pages": [
    {
      "page_id": "p001",
      "purpose": "string",
      "emotional_curve": "string",
      "pacing_class": "suspense | action | reveal | dialogue | transition | aftermath | mixed",
      "information_density": "low | medium | high",
      "page_turn": {
        "role": "none | setup | reveal | scare | reversal | confession | joke | aftermath",
        "withheld_information": "string",
        "reader_question": "string",
        "reveal_after_turn": "string"
      },
      "page_director": {
        "page_purpose": "what this page changes for the reader",
        "emotional_curve": "first-panel state -> last-panel state",
        "dominant_page_read": "the one thing the reader should remember from this page",
        "rhythm": "dense | sparse | escalating | silent | fragmented | symmetrical | mixed",
        "layout_intent": "why the page uses this panel arrangement",
        "reader_eye_path": "how the eye moves through the page",
        "page_turn_strategy": "what is withheld, revealed, or released at the page boundary",
        "anchor_panel_id": "p001_01",
        "risk_notes": ["page-level risks such as illustration collage, weak causality, missing scene geography"]
      },
      "layout": "string",
      "layout_template": "splash_grid | full_width_strip_grid | staggered_masonry | center_focus | grid_breakout | silent_grid | custom",
      "layout_backend": "manual_grid | cut_tree | comfyui_panels",
      "layout_grid": {
        "page_size": {"width": 1800, "height": 2600},
        "gutter": 16,
        "backend": "manual_grid | cut_tree | comfyui_panels",
        "rows": [],
        "layout_cuts": [
          {
            "cut_id": "cut_001",
            "parent": "page | area_id",
            "orientation": "horizontal | vertical",
            "position": 0.5,
            "angle_degrees": 0,
            "children": ["area_or_panel_id"]
          }
        ],
        "panel_polygons": [
          {
            "panel_id": "p001_01",
            "points": [[40, 40], [1760, 40], [1760, 1400], [40, 1400]],
            "safe_area": {
              "type": "polygon",
              "points": [[120, 120], [1680, 120], [1660, 1320], [120, 1320]]
            },
            "edge_crop_intent": "panel edges may crop only background shadow or empty air"
          }
        ],
        "reading_order": ["p001_01"]
      },
      "panels": [
        {
          "panel_id": "p001_01",
          "source_beat_ids": ["beat_001"],
          "beat_type": "setup | approach | reveal | reaction | escalation | reversal | release | transition | aftermath",
          "beat": "string",
          "panel_purpose": "string",
          "adaptation_decision": "draw | compress | montage | caption | dialogue | symbolic | omit_reference",
          "source_material_handling": "string",
          "pacing_weight": 1,
          "pacing_class": "suspense | action | reveal | dialogue | transition | aftermath | mixed",
          "information_density": {
            "primary_read": "string",
            "secondary_details": ["string"],
            "overload_risk": "low | medium | high"
          },
          "believability": {
            "meaningful_details": ["string"],
            "background_noise_allowed": "low | medium | high",
            "perspective_rule": "string",
            "light_rule": "string",
            "detail_limits": ["string"]
          },
          "time_effect": "instant | short_pause | long_pause | slow_motion | time_skip",
          "location_id": "loc_001",
          "characters": ["char_001"],
          "props": ["prop_001"],
          "location_refs": [
            {
              "location_id": "loc_001",
              "reference_image": "render_refs/loc_001_establishing_v001.png",
              "strength": 0.45,
              "purpose": "location_identity | lighting | reverse_angle | continuity",
              "priority": 60
            }
          ],
          "character_refs": [
            {
              "character_id": "char_001",
              "reference_image": "refs/char_001_front_v001.png",
              "strength": 0.75,
              "purpose": "identity | costume | expression | pose | style"
            }
          ],
          "prop_refs": [
            {
              "prop_id": "prop_001",
              "reference_image": "render_refs/prop_001_single_v001.png",
              "strength": 0.8,
              "purpose": "core_prop | signature_prop | clue | scale",
              "priority": 5
            }
          ],
          "reference_images": [
            {
              "reference_image": "render_refs/neutral_reference_canvas.png",
              "purpose": "neutral_style_fallback | style | calibration",
              "priority": 90
            }
          ],
          "camera": {
            "shot_size": "extreme_wide | wide | medium | close_up | extreme_close_up | insert | over_the_shoulder | silhouette | pov | restricted_view",
            "angle": "eye_level | low_angle | high_angle | dutch_angle | profile | back_view | fisheye | distorted_perspective",
            "viewpoint": "objective | character_pov | restricted | omniscient"
          },
          "panel_director": {
            "primary_read": "what the reader must see first in this panel",
            "camera_choice": "chosen shot, angle, viewpoint, and why it serves the page plan",
            "acting_note": "specific facial/body performance or silence",
            "action_causality": "what changed from the previous panel and what this panel causes next",
            "safe_area_plan": "what must sit inside the safe area",
            "scene_anchor": "location anchor that remains visible or implied",
            "crop_strategy": "what edges may crop and what must not be cropped",
            "reference_priority": ["prop_001", "char_001", "loc_001"],
            "render_risks": ["scene dropout", "oversized prop", "duplicated subject", "AI text"]
          },
          "crop_safety": {
            "safe_area": {
              "type": "polygon",
              "points": [[120, 120], [1680, 120], [1660, 1320], [120, 1320]]
            },
            "focal_subjects": ["char_001", "prop_001"],
            "must_not_crop": ["face", "hands", "signature prop", "action contact point"],
            "crop_allowed": ["background wall shadow", "empty floor", "atmospheric darkness"],
            "lettering_clearance": "lettering_space stays outside focal_subjects"
          },
          "scene_continuity": {
            "location_anchor": "repeat the stable room/corridor/table/window/door anchor in this panel",
            "persistent_elements": ["same closed door", "same oil lamp direction", "same table edge"],
            "camera_position": "same side of the room | reverse angle | closer shot from established position",
            "spatial_relation": "who is left/right/front/back relative to the anchor",
            "must_remain_visible": ["at least one background anchor", "light source direction", "key furniture edge"],
            "may_simplify": ["distant wall texture", "minor clutter"]
          },
          "shot_plan": {
            "default_shot": "string",
            "stronger_alternative": "string",
            "chosen_reason": "string",
            "reader_information_control": "string"
          },
          "composition": "string",
          "transition_from_previous": "action_to_action | subject_to_subject | aspect_to_aspect | moment_to_moment | scene_to_scene | match_cut | none",
          "action_bridge": {
            "start_pose": "string",
            "movement": "string",
            "contact_or_change": "string",
            "result_pose": "string"
          },
          "action": "string",
          "expression": "string",
          "body_language": "string",
          "dialogue": [
            {
              "speaker_id": "char_001",
              "text": "string",
              "bubble": "speech | whisper | shout | thought",
              "source": "quoted | adapted | invented_from_subtext",
              "intention": "string"
            }
          ],
          "caption": "string",
          "caption_source": "none | source_text | compressed_bridge | invented_bridge",
          "text_image_relationship": "direct | complement | counterpoint | dramatic_irony | unreliable | silent",
          "foreshadowing": {
            "role": "none | plant | escalation | payoff | red_herring",
            "motif_id": "string",
            "visible_detail": "string",
            "seen_by": "reader | character | both | neither"
          },
          "sfx": ["string"],
          "lettering_space": "top_left | top_right | bottom_left | bottom_right | center | none",
          "content_prompt": "story/camera/continuity prompt without style words",
          "style_prompt": "optional panel-local style exception only; normally empty",
          "prompt": "legacy combined prompt; new storyboards should use content_prompt",
          "negative_prompt": "string",
          "continuity_dependencies": ["string"],
          "continuity_changes": ["string"],
          "style_anchors": ["string"],
          "director_reason": "string"
        }
      ]
    }
  ]
}
```

## Validation Rules

- `page_id` and `panel_id` must be unique.
- `source_beat_ids` should refer to existing `source_beats`.
- Every character reference in a panel should exist in `characters`.
- Every character in a production panel should have approved `characters[].ref_images`.
- Every production panel that contains a character should include `character_refs` entries pointing to that character's approved `ref_images`.
- Every core motif or signature prop should appear in top-level `props` with approved single-object `ref_images`.
- Every production panel that contains a core prop should include `prop_refs` entries pointing to approved `props[].ref_images`.
- Recurring/important locations should include `prompt_anchor`, `persistent_elements`, and approved `ref_images` when using reference-heavy rendering.
- Dialogue, close-up, and continuing-scene panels must include `scene_continuity` and repeat at least one location anchor in the prompt.
- If a location has approved `ref_images`, production panels in that location should attach `location_refs`.
- Human review refs belong in `review_refs/`; model-facing refs belong in `render_refs/` and must be single-subject.
- Panel reference priority is: current core prop or focal character first, other principal subjects second, supporting subjects/style/neutral fallback last.
- Every production character should have at least two approved identity refs: `front` and `three_quarter`.
- Identity refs must use a consistent frame contract: same canvas, full-body crop, neutral eye-level/orthographic camera, neutral standing pose, plain light background, same lighting, feet baseline near `0.92`, head top near `0.10`, and body height ratio near `0.82`.
- Expression/action refs may vary pose and crop, but should not replace the required identity refs.
- Core prop prompts must include size anchors such as `palm-sized`, `fits in one hand`, `smaller than a teacup`, or `beside matchbox for scale`; negative prompts should include `oversized`.
- Panel negative prompts must ban generated lettering: `no text, no letters, no captions, no speech bubbles, no sound effects, no signs, no watermark`.
- Use `scripts/validate_storyboard.py --require-character-refs` before real backend rendering or production lockoff.
- Every location reference in a panel should exist in `locations`.
- Dialogue text should be short enough to fit inside bubbles.
- Important panels should include `adaptation_decision`, `pacing_weight`, `camera`, `transition_from_previous`, `lettering_space`, and `director_reason`.
- High-intensity scenes should include `storytelling_planners` or panel-level `shot_plan` fields showing alternatives and reasons.
- Pages should include `pacing_class` and `information_density` when the output is production-oriented.
- Pages should include `page_director`; it owns page purpose, page rhythm, dominant read, layout intent, reader eye path, and page-turn strategy.
- Panels should include `panel_director`; it owns primary read, camera choice, acting/action causality, safe-area plan, scene anchor, crop strategy, reference priority, and render risks.
- `panel_director` must serve `page_director`; do not let every panel compete as an isolated illustration.
- Panels should include `information_density.primary_read`; high overload risk should be revised before prompting.
- Production panels should include `believability.detail_level` or detail-balance language in the prompt/negative prompt.
- Captions/dialogue should include `text_image_relationship`; repeated text/image information should be intentional.
- Major reveals should connect to `foreshadowing` plants or explain why no plant is appropriate.
- Action panels should include `action_bridge` when a movement changes position, injury, weapon state, or physical control.
- Invented dialogue should be marked `invented_from_subtext`.
- Pages with reveals should describe withheld information and the reader question.
- If `layout_backend` is `cut_tree` or `comfyui_panels`, `layout_grid` should include `layout_cuts` or resolved `panel_polygons`.
- If `panel_polygons` are present, every polygon `panel_id` should refer to an existing panel and every page panel should appear once in `reading_order`.
- If `panel_polygons` are present, every polygon must include `safe_area`, and every corresponding panel must include `crop_safety`.
- `safe_area` points must sit inside the panel polygon. Diagonal or irregular edges may crop only items listed in `crop_allowed`.
- `crop_safety.must_not_crop` must protect faces, hands, core props, action contact points, and lettering clearance when relevant.
- Panel prompts for polygon layouts must tell the image model to keep focal subjects fully inside the safe area and allow edge cropping only on background/atmosphere.
- Prompts should describe the image only; keep page-layout instructions separate unless the image backend needs them.
- New storyboards should separate style from story: put action, camera, setting, continuity, composition, and text-safe space in `content_prompt`; put project style in `style_anchors`/style bible; keep `style_prompt` for rare panel-local style exceptions. Legacy `prompt` is accepted for older files.
