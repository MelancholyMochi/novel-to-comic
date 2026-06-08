# Visual Style Guide

Define style as reusable production variables, not as a single vague adjective.

## Bundled Presets

Use `assets/style_presets.json` when the user wants a preset. Current preset IDs:

**Black-and-white horror (texture-focused):**
- `western_horror_bw`: rough brush ink, heavy crosshatching, dry brush edges
- `ec_comics_horror`: 1950s EC Comics, dense hatching, newsprint feel, theatrical shock
- `gekiga_black_ink`: Japanese alternative manga, scratchy G-pen, gritty raw realism
- `scratchboard_horror`: white lines carved from black, woodcut texture, monumental
- `ink_wash_horror`: sumi-e wet brush, bleeding ink, atmospheric fog and wash
- `underground_comix`: DIY zine, xerox grain, obsessive ballpoint, anti-professional
- `charcoal_horror`: finger-smudged charcoal, paper tooth, soft haunted atmosphere
- `ligne_claire_noir`: European clear-line dark, flat blacks, unsettling graphic clarity
- `drypoint_etching`: copper plate intaglio, burr-rich lines, 19th-century bookplate
- `pencil_graphite`: soft graphite, delicate shading, intimate ghostly quality

**Genre/style presets (general use):**
- `horror_manga_bw`: black-and-white horror manga for suspense, dread, and reveals
- `cinematic_dark_fantasy`: limited-palette fantasy with dramatic lighting
- `vertical_color_webtoon`: mobile-first full-color webtoon
- `warm_handdrawn_animation`: cozy full-color hand-drawn animated film look with warm daylight, painterly interiors, and everyday wonder
- `literary_watercolor`: quiet literary adaptation with symbolic visuals
- `comedy_chibi_slice`: readable comedy and slice-of-life timing
- `noir_detective`: high-contrast black-and-white mystery/crime
- `silver_age_american`: 1960s-70s mainstream American, crisp brush ink, dynamic
- `quiet_literary_manga`: restrained literary manga for realism, memory, grief, and silence
- `romance_shoujo`: fine-line romantic shoujo with emotional close-ups and soft screentone
- `dynamic_shonen_action`: high-energy action manga with speed lines and clear body mechanics
- `clean_slice_of_life_manga`: modern everyday manga for school, family, workplace, and friendship
- `color_european_bd`: full-color Franco-Belgian clear-line comic with rich readable settings
- `storybook_children`: gentle full-color children's storybook comic
- `historical_realist_comic`: grounded period drama with accurate props, clothing, and architecture
- `cyberpunk_neon_comic`: saturated near-future city comic with neon light paths and tech detail
- `wuxia_ink_color`: Chinese brush-ink martial arts and historical fantasy
- `romantasy_court_webtoon`: ornate romantic fantasy court webtoon for vertical mobile reading

### Texture Families

Presets are grouped into texture families for easy browsing. When the user asks about "texture" or "质感", present the families:

| Family | Presets | Feels like |
|--------|---------|------------|
| `brush_ink` | `western_horror_bw` | Brush on bristol board, dry edges, crosshatching |
| `golden_age_ink` | `ec_comics_horror` | 1950s newsprint, dense hatching, theatrical |
| `gekiga_ink` | `gekiga_black_ink` | Urgent scratchy G-pen, raw, anti-pretty |
| `scratchboard` | `scratchboard_horror` | Carved from black, woodcut, monumental |
| `ink_wash` | `ink_wash_horror` | Wet bleeding ink, fog, sumi-e atmosphere |
| `underground` | `underground_comix` | Xerox grain, DIY punk, obsessive hatching |
| `charcoal` | `charcoal_horror` | Finger-smudged, paper tooth, soft ghostly |
| `ligne_claire` | `ligne_claire_noir` | Uniform line, flat blacks, unsettling clarity |
| `etching` | `drypoint_etching` | Intaglio burr, plate tone, Gothic bookplate |
| `pencil` | `pencil_graphite` | Soft graphite grain, delicate, intimate |
| `silver_age` | `silver_age_american` | Pro brush ink, Zip-a-Tone, classic American |
| `manga_ink` | `horror_manga_bw` | Thin ink, dense screentone, manga rhythm |
| `hand_painted_animation` | `warm_handdrawn_animation` | Soft cel characters, painterly backgrounds, warm daylight |
| `literary_manga` | `quiet_literary_manga` | Restrained line, soft tones, ordinary rooms, silence |
| `shoujo_manga` | `romance_shoujo` | Fine line, soft screentone, romance motifs |
| `shonen_action` | `dynamic_shonen_action` | Speed lines, impact frames, energetic bodies |
| `slice_manga` | `clean_slice_of_life_manga` | Clean everyday manga, light tones, readable staging |
| `european_bd` | `color_european_bd` | Clear line, full color, precise settings |
| `storybook` | `storybook_children` | Soft rounded line, warm child-friendly color |
| `historical_realism` | `historical_realist_comic` | Period accuracy, muted color, documentary clarity |
| `cyberpunk` | `cyberpunk_neon_comic` | Neon city, rain, screens, techwear |
| `wuxia_ink` | `wuxia_ink_color` | Brush movement, mist, robes, blades |
| `romantasy_webtoon` | `romantasy_court_webtoon` | Jewel tones, ornate costumes, vertical romance |

### How to Pick a Texture

When helping the user choose:

1. **Ask what era or feeling they want**: "Old-school pulp horror?" → EC Comics or scratchboard. "Raw and gritty?" → gekiga or underground. "Atmospheric and haunted?" → ink wash or charcoal.
2. **Show 2-3 options**, not the full list. Use the texture_description field to explain the difference.
3. **Default to `western_horror_bw`** for Western horror — it's the most flexible.
4. **Texture choices interact with the image backend**: a realism-LoRA edit model will fight harder against brush/ink textures than against charcoal or ink wash. For realism-heavy models, lean toward presets with heavier anti-realism negative prompts.

Apply a preset with:

```bash
python3 scripts/apply_style_preset.py series_bible.json western_horror_bw
```

## Style Contract Fields

Bundled presets define a structured `style_contract`. Use this contract when writing render prompts; do not copy a single keyword-string style anchor into each panel.

Keep bundled preset fields brief. A preset should be a compact visual contract, not a full art-direction paragraph. The panel `content_prompt`, references, and director notes carry the scene-specific detail.

- `medium`: manga page, Western comic page, webtoon, storyboard, or cover-art medium
- `line`: thin clean line, rough ink, heavy contour, painterly edge
- `shading`: screentone, cel shading, watercolor wash, noir shadows
- `palette`: black-and-white, limited palette, full color, or specific color plan
- `composition`: cinematic, theatrical, intimate, kinetic action, quiet slice-of-life
- `negative_style`: style-drift and unwanted-rendering controls

Optional stabilizers:

- `texture`: paper, brush, print, pencil, wash, or material surface
- `background_density`: minimal, moderate, dense, or organized rich detail
- `character_rendering`: realistic, semi-realistic, stylized, chibi, or genre-specific acting

## Detail Balance

Anti-AI controls should protect the style without flattening the image.

- `clean`: small panels, dialogue, mobile readability, quick drafts
- `natural`: default interior panels, readable but lived-in
- `rich_controlled`: covers, splash pages, establishing shots, key reveals, ornate settings

For `rich_controlled`, ask for organized density: focal hierarchy, layered depth, meaningful secondary details, and a clear light/value path. Avoid only the actual failure modes: unreadable composition, unrelated objects, impossible geometry, fused props, generated text, and watermark.

## Consistency Anchors

For every project, keep these stable:

- page size or aspect ratio
- reading direction
- panel gutter width
- character palette
- speech bubble style
- caption style
- SFX style

## Batch Strategy

For long works:

1. Make a one-page style test.
2. Make character reference sheets.
3. Adapt one scene into 1-3 pages.
4. Review continuity and pacing.
5. Continue by chapter batches.
