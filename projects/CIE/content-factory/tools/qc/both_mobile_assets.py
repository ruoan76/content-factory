"""Strict + output_mode=both: mobile-tagged assets must cover every storyboard scene."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_strict_both_mobile_assets(
    run_dir: Path,
    *,
    qc_profile: str,
    output_mode: str,
    storyboard_path: Path,
    stage: str,
) -> tuple[list[str], list[str], list[str]]:
    """
    Returns (blocking_issues, warnings, failed_video_profiles).

    failed_video_profiles is for F_report.failed_profiles (e.g. ["mobile"]).
    """
    blocking: list[str] = []
    warnings: list[str] = []
    failed_video: list[str] = []

    if qc_profile != "strict":
        return blocking, warnings, failed_video
    if str(output_mode).lower() != "both":
        return blocking, warnings, failed_video
    if not storyboard_path.exists():
        return blocking, warnings, failed_video

    try:
        sb = _load_json(storyboard_path)
    except Exception as exc:
        blocking.append(f"storyboard read failed for dual-asset check: {exc}")
        return blocking, warnings, failed_video

    scenes = sb.get("scenes") or []
    n_scenes = len(scenes) if isinstance(scenes, list) else 0
    if n_scenes == 0:
        return blocking, warnings, failed_video

    am_path = run_dir / "assets" / "asset_manifest.json"
    if not am_path.exists():
        msg = "strict: output_mode=both requires assets/asset_manifest.json for dual-generation"
        if stage == "F":
            blocking.append(msg)
            failed_video.append("mobile")
        else:
            warnings.append(msg + " (will block at F if still missing)")
        return blocking, warnings, failed_video

    try:
        am = _load_json(am_path)
    except Exception as exc:
        blocking.append(f"asset_manifest.json parse error: {exc}")
        failed_video.append("mobile")
        return blocking, warnings, failed_video

    mobile_slides: set[int] = set()
    for a in am.get("assets", []):
        if a.get("output_profile") == "mobile" and isinstance(a.get("slide_number"), int):
            mobile_slides.add(int(a["slide_number"]))

    if len(mobile_slides) < n_scenes:
        msg = (
            f"strict: output_mode=both requires mobile assets per slide "
            f"({len(mobile_slides)}/{n_scenes} slides covered)"
        )
        blocking.append(msg)
        failed_video.append("mobile")

    return blocking, warnings, failed_video
