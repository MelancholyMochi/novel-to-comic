#!/usr/bin/env python3
"""Apply a bundled visual style preset to a series bible JSON file."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_presets(skill_dir: Path) -> dict[str, Any]:
    path = skill_dir / "assets" / "style_presets.json"
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("series_bible", type=Path)
    parser.add_argument("preset_id")
    parser.add_argument(
        "--skill-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    args = parser.parse_args()

    presets = load_presets(args.skill_dir)
    if args.preset_id not in presets:
        choices = ", ".join(sorted(presets))
        raise SystemExit(f"Unknown preset '{args.preset_id}'. Available presets: {choices}")

    if args.series_bible.exists():
        bible = json.loads(args.series_bible.read_text(encoding="utf-8"))
    else:
        bible = {}

    preset = presets[args.preset_id]
    bible["global_style"] = {
        "style_bible_id": args.preset_id,
        **preset,
    }
    args.series_bible.parent.mkdir(parents=True, exist_ok=True)
    args.series_bible.write_text(
        json.dumps(bible, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Applied style preset '{args.preset_id}' to {args.series_bible}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
