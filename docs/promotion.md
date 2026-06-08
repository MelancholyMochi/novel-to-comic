# Promotion Notes

Use this file as a quick checklist when making the repository easier to discover.

## GitHub Topics

Recommended repository topics:

```text
codex-skill
comic
manga
webtoon
storyboard
image-generation
ai-art
prompt-engineering
comfyui
openai
```

## Release Draft

Title:

```text
v0.1.0 - Novel To Comic
```

Body:

````markdown
First public release of `novel-to-comic`, a Codex skill for turning prose into comic production artifacts.

Highlights:

- Route-first workflows for cover, lite direction, storyboard, production, render, and layout.
- Approval gates for style samples, character refs, anchors, page plans, storyboard prompts, render QA, and final pages.
- Structured storyboard JSON, style presets, render manifests, prompt packages, and page assembly helpers.
- No-API smoke test for local validation.
- Sample assembled manga pages in `examples/images/`.

Try it:

```bash
git clone https://github.com/MelancholyMochi/novel-to-comic.git ~/.codex/skills/novel-to-comic
cd ~/.codex/skills/novel-to-comic
python3 -m pip install -r requirements.txt
python3 scripts/smoke_test.py
```
````

## Short Post

```text
I open-sourced `novel-to-comic`, a Codex skill that turns prose into comic production files: beat planning, page rhythm, storyboard JSON, panel prompts, render QA, and assembled manga/webtoon pages.

It is built for adaptation workflows where you need continuity, visual anchors, approval gates, and reproducible render packages before image generation.

GitHub: https://github.com/MelancholyMochi/novel-to-comic
```

## Longer Post

```text
I open-sourced `novel-to-comic`, a Codex skill for adapting prose into comics and manga.

The idea is simple: image models can make striking panels, but a real comic needs direction first. This skill adds a production layer before rendering: beat extraction, page rhythm, camera logic, character/prop/location anchors, storyboard JSON, panel prompts, render QA, and final page assembly.

It supports lightweight director drafts, cover-first workflows, storyboard-only workflows, and approval-gated production packages. The helper scripts also run without an image API, so you can validate the workflow locally.

GitHub: https://github.com/MelancholyMochi/novel-to-comic
```
