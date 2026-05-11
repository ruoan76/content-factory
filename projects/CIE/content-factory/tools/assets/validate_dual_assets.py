#!/usr/bin/env python3
"""Warn when output_mode=both but asset_manifest lacks mobile entries."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.video.compose import load_merged_video_dict  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--run-dir", required=True)
    args = p.parse_args()
    run_dir = Path(args.run_dir).resolve()
    v = load_merged_video_dict(run_dir)
    if str(v.get("output_mode", "pc")).lower() != "both":
        print("output_mode is not both; nothing to check.")
        return 0

    am_path = run_dir / "assets" / "asset_manifest.json"
    if not am_path.exists():
        print("WARN: asset_manifest.json missing")
        return 0

    data = json.loads(am_path.read_text(encoding="utf-8"))
    slides_pc: set[int] = set()
    slides_mo: set[int] = set()
    for a in data.get("assets", []):
        n = a.get("slide_number")
        if not isinstance(n, int):
            continue
        op = a.get("output_profile")
        if op == "mobile":
            slides_mo.add(n)
        elif op == "pc":
            slides_pc.add(n)
        else:
            slides_pc.add(n)

    storyboard_path = run_dir / "storyboards" / "storyboard.json"
    scene_count = 0
    if storyboard_path.exists():
        try:
            sb = json.loads(storyboard_path.read_text(encoding="utf-8"))
            scene_count = len(sb.get("scenes") or [])
        except Exception:
            scene_count = 0
    if scene_count <= 0:
        scene_count = len(slides_pc | slides_mo) or 1
    missing_mobile = [i for i in range(1, scene_count + 1) if i not in slides_mo]
    if missing_mobile:
        print(f"WARN: mobile assets missing for slide numbers: {missing_mobile[:20]}{'...' if len(missing_mobile) > 20 else ''}")
        return 0
    print("OK: each slide has a mobile-tagged or parallel mobile asset entry.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
