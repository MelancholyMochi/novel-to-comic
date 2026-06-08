"""Project artifact layout helpers for novel-to-comic scripts."""

from __future__ import annotations

from pathlib import Path


STAGE_DIRS = {
    "source": "00_source",
    "style": "01_style",
    "characters": "02_characters",
    "anchors": "03_anchors",
    "planning": "04_page_plan",
    "storyboard": "05_storyboard",
    "production": "06_production",
    "renders": "07_renders",
    "pages": "08_pages",
    "cover": "09_cover",
    "assets": "03_anchors",
}


ARTIFACT_STAGE = {
    "source.txt": "source",
    "manifest.json": "source",
    "project_brief.json": "source",
    "style_brief.json": "style",
    "style_samples.json": "style",
    "style_prompts.md": "style",
    "style_approval.json": "style",
    "characters.json": "characters",
    "character_prompts.md": "characters",
    "character_approval.json": "characters",
    "anchor_bible.json": "anchors",
    "anchor_prompts.md": "anchors",
    "anchor_approval.json": "anchors",
    "adaptation_notes.md": "planning",
    "analysis.json": "planning",
    "editorial_plan.json": "planning",
    "director_draft.md": "planning",
    "storytelling_planners.json": "planning",
    "page_plan.json": "planning",
    "layout_samples.json": "planning",
    "page_plan_approval.json": "planning",
    "series_bible.json": "source",
    "project_options.json": "source",
    "storyboard.json": "storyboard",
    "review.md": "storyboard",
    "prompts.md": "storyboard",
    "storyboard_prompt_approval.json": "storyboard",
    "render_jobs.json": "renders",
    "render_results.json": "renders",
    "missing_panels.json": "renders",
    "render_qa.json": "renders",
    "render_qa_approval.json": "renders",
    "page_approval.json": "pages",
    "cover_brief.md": "cover",
    "cover_concepts.json": "cover",
    "cover_prompts.md": "cover",
    "cover_review.md": "cover",
    "cover_storyboard.json": "cover",
}


def stage_dir(project_dir: Path, stage: str) -> Path:
    return project_dir / STAGE_DIRS[stage]


def artifact_path(project_dir: Path, name: str) -> Path:
    stage = ARTIFACT_STAGE.get(name)
    if stage is None:
        return project_dir / name
    return stage_dir(project_dir, stage) / name


def find_artifact(project_dir: Path, name: str) -> Path:
    staged = artifact_path(project_dir, name)
    if staged.exists():
        return staged
    legacy = project_dir / name
    if legacy.exists():
        return legacy
    return staged


def ensure_stage_dirs(project_dir: Path) -> None:
    for name in STAGE_DIRS.values():
        (project_dir / name).mkdir(parents=True, exist_ok=True)


def render_package_dir(project_dir: Path) -> Path:
    return stage_dir(project_dir, "production") / "render_package"


def renders_dir(project_dir: Path) -> Path:
    return stage_dir(project_dir, "renders")


def pages_dir(project_dir: Path) -> Path:
    return stage_dir(project_dir, "pages")


def project_index_path(project_dir: Path) -> Path:
    return project_dir / "PROJECT_INDEX.md"


def index_lines(project_dir: Path) -> list[str]:
    title = project_dir.name.replace("_", " ").replace("-", " ").title()
    manifest = find_artifact(project_dir, "manifest.json")
    if manifest.exists():
        title = project_dir.name
    return [
        f"# {title}",
        "",
        "Use this index as the project entry point. The workflow locks visual dependencies before page planning, storyboard rendering, and final lettering.",
        "",
        "## Current Stage Folders",
        "",
        f"- `00_source/`: source text, project brief, import manifest, chapter splits.",
        f"- `01_style/`: style brief, style prompts, rendered style samples, style approval.",
        f"- `02_characters/`: character prompt anchors, character sheets, identity approval.",
        f"- `03_anchors/`: key props, motifs, recurring scenes, anchor prompts, anchor approval.",
        f"- `04_page_plan/`: director plan, page plan, layout samples, page-plan approval.",
        f"- `05_storyboard/`: panel storyboard, panel prompts, storyboard-prompt approval.",
        f"- `06_production/`: locked render package and production metadata.",
        f"- `07_renders/`: panel renders, render QA, render jobs/results.",
        f"- `08_pages/`: assembled pages, lettering, balloons, PDF/CBZ exports, final approval.",
        f"- `09_cover/`: optional cover brief, concepts, prompts, cover renders.",
        "",
        "## Main Files",
        "",
        f"- Storyboard draft: `{artifact_path(project_dir, 'storyboard.json').relative_to(project_dir)}`",
        f"- Characters: `{artifact_path(project_dir, 'characters.json').relative_to(project_dir)}`",
        f"- Anchor bible: `{artifact_path(project_dir, 'anchor_bible.json').relative_to(project_dir)}`",
        f"- Page plan: `{artifact_path(project_dir, 'page_plan.json').relative_to(project_dir)}`",
        f"- Review: `{artifact_path(project_dir, 'review.md').relative_to(project_dir)}`",
        f"- Render package: `{render_package_dir(project_dir).relative_to(project_dir)}/`",
        "",
        "## Approval Gates",
        "",
        f"- Style sample: `{artifact_path(project_dir, 'style_approval.json').relative_to(project_dir)}`",
        f"- Character design: `{artifact_path(project_dir, 'character_approval.json').relative_to(project_dir)}`",
        f"- Anchor assets: `{artifact_path(project_dir, 'anchor_approval.json').relative_to(project_dir)}`",
        f"- Page plan: `{artifact_path(project_dir, 'page_plan_approval.json').relative_to(project_dir)}`",
        f"- Storyboard prompts: `{artifact_path(project_dir, 'storyboard_prompt_approval.json').relative_to(project_dir)}`",
        f"- Render QA: `{artifact_path(project_dir, 'render_qa_approval.json').relative_to(project_dir)}`",
        f"- Page final: `{artifact_path(project_dir, 'page_approval.json').relative_to(project_dir)}`",
    ]


def write_project_index(project_dir: Path) -> None:
    project_index_path(project_dir).write_text("\n".join(index_lines(project_dir)) + "\n", encoding="utf-8")
