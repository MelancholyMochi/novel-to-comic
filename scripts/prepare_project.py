#!/usr/bin/env python3
"""Create a novel-to-comic project folder from a plain-text source."""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from approval_gates import initialize_gate_files
from project_paths import artifact_path, ensure_stage_dirs, stage_dir, write_project_index


CHAPTER_RE = re.compile(
    r"(?im)^\s*((chapter|chap\.?|第)\s*[0-9一二三四五六七八九十百千万零〇]+[章节回部卷]?.*|prologue|epilogue)\s*$"
)


def split_chapters(text: str) -> list[dict[str, str]]:
    matches = list(CHAPTER_RE.finditer(text))
    if not matches:
        return [{"id": "chapter_001", "title": "Full Text", "text": text.strip()}]

    chapters: list[dict[str, str]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        title = match.group(1).strip()
        body = text[start:end].strip()
        if body:
            chapters.append(
                {
                    "id": f"chapter_{index + 1:03d}",
                    "title": title,
                    "text": body,
                }
            )
    return chapters or [{"id": "chapter_001", "title": "Full Text", "text": text.strip()}]


def write_project(source: Path, output_dir: Path, title: str) -> None:
    text = source.read_text(encoding="utf-8")
    chapters = split_chapters(text)
    ensure_stage_dirs(output_dir)
    source_dir = stage_dir(output_dir, "source")
    chapters_dir = source_dir / "chapters"
    chapters_dir.mkdir(exist_ok=True)
    shutil.copyfile(source, source_dir / "source.txt")

    manifest = {
        "title": title,
        "source_file": str(source),
        "layout_version": 3,
        "workflow": "style_character_anchor_pageplan_storyboard_render_pages",
        "chapter_count": len(chapters),
        "chapters": [],
    }

    for chapter in chapters:
        chapter_path = chapters_dir / f"{chapter['id']}.txt"
        chapter_path.write_text(chapter["text"] + "\n", encoding="utf-8")
        manifest["chapters"].append(
            {
                "id": chapter["id"],
                "title": chapter["title"],
                "path": str(chapter_path.relative_to(output_dir)),
                "characters_estimate": len(chapter["text"]),
            }
        )

    artifact_path(output_dir, "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "project_brief.json").write_text(
        json.dumps(
            {
                "title": title,
                "format": "",
                "reading_order": "",
                "target_audience": "",
                "tone": "",
                "sample_scope": "",
                "page_count_target": None,
                "render_backend": "manual",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "style_brief.json").write_text(
        json.dumps(
            {
                "style_preset": "",
                "style_contract": {
                    "medium": "",
                    "line": "",
                    "shading": "",
                    "palette": "",
                    "composition": "",
                    "negative_style": "",
                },
                "panel_density": "",
                "style_sample_images": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "style_samples.json").write_text(
        json.dumps(
            {
                "samples": [
                    {"sample_id": "style_character_closeup", "purpose": "character close-up", "prompt": "", "image": ""},
                    {"sample_id": "style_environment", "purpose": "recurring environment", "prompt": "", "image": ""},
                    {"sample_id": "style_action_emotion", "purpose": "action or emotion", "prompt": "", "image": ""},
                ],
                "recommended_sample_id": None,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "style_prompts.md").write_text(
        f"# {title} Style Prompts\n\nUse the approved structured style contract here before character or page production.\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "adaptation_notes.md").write_text(
        f"# {title}\n\n## Adaptation Notes\n\n- Source imported from `{source.name}`.\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "characters.json").write_text("[]\n", encoding="utf-8")
    artifact_path(output_dir, "character_prompts.md").write_text(
        f"# {title} Character Prompts\n\nCreate prompt anchors and identity reference prompts after style sample approval.\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "anchor_bible.json").write_text(
        json.dumps(
            {
                "props": [],
                "motifs": [],
                "locations": [],
                "scene_anchors": [],
                "approved_refs": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "anchor_prompts.md").write_text(
        f"# {title} Anchor Prompts\n\nUse this for key props, motifs, recurring scenes, and location reference prompts.\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "analysis.json").write_text(
        json.dumps({"title": title, "source_beats": [], "continuity_facts": []}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "editorial_plan.json").write_text(
        json.dumps(
            {
                "target_pages": None,
                "adaptation_strategy": "",
                "scene_budgets": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    storytelling_planners = {
        "shot_type_plans": [],
        "pacing_plans": [],
        "believability_plans": [],
        "foreshadow_chains": [],
        "text_image_plans": [],
    }
    artifact_path(output_dir, "storytelling_planners.json").write_text(
        json.dumps(storytelling_planners, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "page_plan.json").write_text(
        json.dumps(
            {
                "pages": [],
                "layout_samples": [],
                "page_turns": [],
                "approved_scope": "",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "layout_samples.json").write_text(
        json.dumps({"samples": [], "recommended_layout_direction": None}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "director_draft.md").write_text(
        f"# {title} Director Draft\n\n## Page Plan\n\n## Panel Plan\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "series_bible.json").write_text(
        json.dumps(
            {
                "project": {
                    "title": title,
                    "format": "",
                    "style_bible_version": "",
                },
                "global_style": {},
                "characters": [],
                "character_arcs": [],
                "locations": [],
                "plot_state": {
                    "open_threads": [],
                    "resolved_threads": [],
                    "secrets": [],
                    "timeline": [],
                },
                "batch_summaries": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "review.md").write_text(
        f"# {title} Storyboard Review\n\n- Status: draft\n",
        encoding="utf-8",
    )
    artifact_path(output_dir, "storyboard.json").write_text(
        json.dumps(
            {
                "project": {
                    "title": title,
                    "source": str(source),
                    "format": "",
                    "reading_order": "",
                    "target_audience": "",
                    "style_brief": "",
                    "style_bible_id": "",
                },
                "editorial_plan": {
                    "target_pages": None,
                    "adaptation_strategy": "",
                    "scene_budgets": [],
                },
                "storytelling_planners": storytelling_planners,
                "continuity": {
                    "time_period": "",
                    "world_rules": [],
                    "open_threads": [],
                    "must_preserve": [],
                    "location_state": [],
                    "series_bible_refs": [],
                },
                "source_beats": [],
                "characters": [],
                "locations": [],
                "pages": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    initialize_gate_files(output_dir)
    write_project_index(output_dir)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="UTF-8 plain-text novel/chapter file")
    parser.add_argument("output_dir", type=Path, help="Project output directory")
    parser.add_argument("--title", default=None, help="Project title")
    args = parser.parse_args()

    title = args.title or args.source.stem.replace("_", " ").title()
    write_project(args.source, args.output_dir, title)
    print(f"Created novel-to-comic project at {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
