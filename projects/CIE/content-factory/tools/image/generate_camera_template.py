#!/usr/bin/env python3
"""Generate camera language templates for slides/storyboard.

Usage:
  python3 tools/image/generate_camera_template.py --run-dir runs/<id> --write
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def infer_camera(slide: dict) -> dict[str, str]:
    visual_type = str(slide.get("visual_type", "")).strip().lower()
    title = str(slide.get("title", "")).strip()
    text = f"{title} {slide.get('image_brief', '')}".lower()

    profile = {
        "shot_type": "medium",
        "camera_angle": "eye_level",
        "lens": "35mm",
        "composition": "rule_of_thirds",
        "lighting": "soft_daylight",
        "depth_of_field": "medium",
    }
    if visual_type in {"data_viz", "diagram", "timeline", "comparison"}:
        profile.update(
            {
                "shot_type": "wide",
                "camera_angle": "top_down",
                "lens": "24mm",
                "composition": "symmetry",
                "lighting": "clean_soft_light",
                "depth_of_field": "deep",
            }
        )
    elif any(k in text for k in ("风险", "risk", "warning", "核验", "evidence")):
        profile.update(
            {
                "shot_type": "close_up",
                "camera_angle": "eye_level",
                "lens": "50mm",
                "composition": "centered",
                "lighting": "cinematic_contrast",
                "depth_of_field": "shallow",
            }
        )
    elif any(k in text for k in ("结论", "summary", "执行", "plan", "roadmap")):
        profile.update(
            {
                "shot_type": "wide",
                "camera_angle": "slightly_high",
                "lens": "35mm",
                "composition": "leading_lines",
                "lighting": "warm_natural",
                "depth_of_field": "medium",
            }
        )
    return profile


def build_scene_map(storyboard: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for s in storyboard.get("scenes", []):
        ref = str(s.get("slide_ref", "")).strip()
        if ref:
            out[ref] = s
    return out


def apply_camera_templates(run_dir: Path, write: bool = True) -> dict:
    """Apply camera template to slides/storyboard and return report dict."""
    slides_path = run_dir / "decks" / "slides.json"
    storyboard_path = run_dir / "storyboards" / "storyboard.json"
    if not slides_path.exists():
        raise FileNotFoundError(f"Missing {slides_path}")

    slides_doc = load_json(slides_path)
    storyboard = load_json(storyboard_path) if storyboard_path.exists() else {"scenes": []}
    scene_map = build_scene_map(storyboard)

    updated_slides = 0
    updated_scenes = 0
    report_rows = []

    for slide in slides_doc.get("slides", []):
        slide_id = str(slide.get("slide_id", "")).strip()
        if not slide_id:
            continue
        inferred = infer_camera(slide)

        if not isinstance(slide.get("camera"), dict):
            slide["camera"] = {}
        slide_before = dict(slide["camera"])
        for k, v in inferred.items():
            slide["camera"].setdefault(k, v)
        if slide["camera"] != slide_before:
            updated_slides += 1

        scene = scene_map.get(slide_id)
        if isinstance(scene, dict):
            if not isinstance(scene.get("camera"), dict):
                scene["camera"] = {}
            scene_before = dict(scene["camera"])
            for k, v in inferred.items():
                scene["camera"].setdefault(k, v)
            if scene["camera"] != scene_before:
                updated_scenes += 1

        report_rows.append({"slide_id": slide_id, "camera": inferred})

    if write:
        save_json(slides_path, slides_doc)
        if storyboard_path.exists():
            save_json(storyboard_path, storyboard)

    report = {
        "run_id": run_dir.name,
        "updated_slides": updated_slides,
        "updated_scenes": updated_scenes,
        "write_applied": bool(write),
        "rows": report_rows,
    }
    report_path = run_dir / "assets" / "camera_template_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    save_json(report_path, report)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate camera template fields for slides/storyboard")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--write", action="store_true", help="Write updates to slides/storyboard files")
    args = ap.parse_args()

    run_dir = Path(args.run_dir).resolve()
    report = apply_camera_templates(run_dir, write=bool(args.write))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"report: {run_dir / 'assets' / 'camera_template_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
