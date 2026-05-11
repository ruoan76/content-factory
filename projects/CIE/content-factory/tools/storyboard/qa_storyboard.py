#!/usr/bin/env python3
"""QA checker for storyboard stage (E)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

try:
    import yaml
except Exception as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: pyyaml") from exc


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULTS = REPO_ROOT / "config" / "defaults.yaml"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.qc.both_mobile_assets import check_strict_both_mobile_assets  # noqa: E402
from tools.storyboard.expression_diversity import analyze_expression_diversity  # noqa: E402
from tools.video.compose import load_merged_video_dict  # noqa: E402
SCHEMA = REPO_ROOT / "skills" / "_shared" / "schemas" / "storyboard.schema.json"

SCENE_TYPE_ENUM = {"diagram", "metaphor", "product_mock", "data_viz", "portrait_scene", "none"}
CAMERA_ENUM = {"static", "pan", "zoom_in", "zoom_out", "dolly", "none"}
MOTION_ENUM = {"low", "medium", "high", "none"}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_profile(run_dir: Path, profile: str | None) -> str:
    if profile:
        return profile
    p = "standard"
    if DEFAULTS.exists():
        cfg = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8")) or {}
        p = cfg.get("qc_profile", p)
    run_cfg = run_dir / "run.yaml"
    if run_cfg.exists():
        cfg = yaml.safe_load(run_cfg.read_text(encoding="utf-8")) or {}
        p = cfg.get("qc_profile", p)
    return p


def check_schema_like(storyboard: dict[str, Any], blocking: list[str], warnings: list[str]) -> None:
    # Legacy-compatible subset check (avoid hard break on old runs)
    if "scenes" not in storyboard or not isinstance(storyboard["scenes"], list):
        blocking.append("storyboard.scenes missing or invalid")
        return
    if "deck_hash" not in storyboard:
        warnings.append("legacy storyboard missing deck_hash (schema soft-warning)")


def qa_storyboard(run_dir: Path, profile: str) -> dict[str, Any]:
    storyboard_path = run_dir / "storyboards" / "storyboard.json"
    slides_path = run_dir / "decks" / "slides.json"

    blocking: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {}

    if not storyboard_path.exists():
        blocking.append("storyboards/storyboard.json missing")
        return {
            "stage": "E",
            "profile": profile,
            "passed": False,
            "blocking_issues": blocking,
            "warnings": warnings,
            "metrics": metrics,
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }

    try:
        storyboard = load_json(storyboard_path)
    except Exception as exc:
        blocking.append(f"storyboard parse error: {exc}")
        return {
            "stage": "E",
            "profile": profile,
            "passed": False,
            "blocking_issues": blocking,
            "warnings": warnings,
            "metrics": metrics,
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }

    check_schema_like(storyboard, blocking, warnings)

    run_yaml_path = run_dir / "run.yaml"
    run_rc: dict[str, Any] = {}
    timing_mode = ""
    if run_yaml_path.exists():
        try:
            run_rc = yaml.safe_load(run_yaml_path.read_text(encoding="utf-8")) or {}
            v_om = (run_rc.get("video") or {}).get("output_mode")
            sb_om = storyboard.get("output_mode")
            if v_om and sb_om and str(v_om) != str(sb_om):
                warnings.append(
                    f"storyboard.output_mode ({sb_om}) != run.yaml video.output_mode ({v_om})"
                )
            timing_mode = str(run_rc.get("timing_mode") or "").strip().lower()
        except Exception as exc:
            warnings.append(f"run.yaml parse skipped: {exc}")
    if not timing_mode and DEFAULTS.exists():
        try:
            def_cfg = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8")) or {}
            timing_mode = str(def_cfg.get("timing_mode") or "").strip().lower()
        except Exception:
            pass
    # audio_master：单景时长以实测口播为准，不再用固定上沿阻断 E
    audio_master_durations = timing_mode == "audio_master"

    scenes = storyboard.get("scenes", [])
    if not scenes:
        blocking.append("scenes empty")

    slide_ids = set()
    deck_hash_in_slides = None
    if slides_path.exists():
        slides = load_json(slides_path)
        slide_ids = {s.get("slide_id") for s in slides.get("slides", []) if s.get("slide_id")}
        deck_hash_in_slides = slides.get("deck_hash")
    else:
        warnings.append("decks/slides.json missing, slide_ref alignment skipped")

    total_duration = 0.0
    total_chars = 0
    scene_type_dist: dict[str, int] = {}
    camera_dist: dict[str, int] = {}
    motion_dist: dict[str, int] = {}
    beat_counts: list[int] = []

    for s in scenes:
        sid = s.get("scene_id", "?")
        slide_ref = s.get("slide_ref")
        voiceover = (s.get("voiceover") or "").strip()
        dur = float(s.get("duration_sec", 0) or 0)

        if slide_ids and slide_ref not in slide_ids:
            blocking.append(f"{sid}: slide_ref {slide_ref} not found in slides.json")
        if len(voiceover) < 10:
            blocking.append(f"{sid}: voiceover too short (<10 chars)")
        if dur < 2:
            blocking.append(f"{sid}: duration_sec out of range ({dur}; min 2s)")
        elif not audio_master_durations and dur > 60:
            blocking.append(f"{sid}: duration_sec out of range ({dur}; max 60s for non-audio_master)")
        elif audio_master_durations and dur > 60:
            warnings.append(
                f"{sid}: duration_sec={dur:.1f}s exceeds advisory 60s "
                f"(timing_mode=audio_master; measured from TTS, not a gate failure)"
            )

        st = s.get("scene_type")
        cam = s.get("camera")
        mot = s.get("motion_intensity")
        beats = s.get("beat_points")

        if st is not None and st not in SCENE_TYPE_ENUM:
            blocking.append(f"{sid}: invalid scene_type={st}")
        if cam is not None and cam not in CAMERA_ENUM:
            blocking.append(f"{sid}: invalid camera={cam}")
        if mot is not None and mot not in MOTION_ENUM:
            blocking.append(f"{sid}: invalid motion_intensity={mot}")

        if st is None:
            warnings.append(f"{sid}: missing scene_type")
        if cam is None:
            warnings.append(f"{sid}: missing camera")
        if mot is None:
            warnings.append(f"{sid}: missing motion_intensity")
        if not isinstance(beats, list) or len(beats) == 0:
            warnings.append(f"{sid}: missing beat_points")
            beat_counts.append(0)
        else:
            beat_counts.append(len(beats))

        if profile == "strict":
            if st is None:
                blocking.append(f"{sid}: strict missing scene_type")
            if cam is None:
                blocking.append(f"{sid}: strict missing camera")
            if mot is None:
                blocking.append(f"{sid}: strict missing motion_intensity")
            if not isinstance(beats, list) or len(beats) == 0:
                blocking.append(f"{sid}: strict missing beat_points")

        total_duration += dur
        total_chars += len(voiceover)
        scene_type_dist[str(st)] = scene_type_dist.get(str(st), 0) + 1
        camera_dist[str(cam)] = camera_dist.get(str(cam), 0) + 1
        motion_dist[str(mot)] = motion_dist.get(str(mot), 0) + 1

    # E-QC-01: expression diversity (improvement point 9)
    if scenes:
        div_body = analyze_expression_diversity(scenes, profile=profile)
        div_out = {
            "stage": "E",
            "check": "expression_diversity",
            "profile": profile,
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            **div_body,
        }
        save_json(run_dir / "qc" / "expression_diversity_report.json", div_out)
        warnings.extend(div_body["warnings"])
        blocking.extend(div_body["blocking"])
        metrics["expression_diversity"] = div_body["metrics"]
        metrics["expression_pattern_distribution"] = div_body.get("pattern_distribution", {})

    # deck hash consistency (soft for legacy)
    if deck_hash_in_slides and storyboard.get("deck_hash") and storyboard.get("deck_hash") != deck_hash_in_slides:
        blocking.append("deck_hash mismatch between storyboard and slides")
    elif not storyboard.get("deck_hash"):
        warnings.append("deck_hash missing in storyboard (legacy format)")

    try:
        v_merged = load_merged_video_dict(run_dir)
        b_dual, w_dual, _ = check_strict_both_mobile_assets(
            run_dir,
            qc_profile=profile,
            output_mode=str(v_merged.get("output_mode", "pc")),
            storyboard_path=storyboard_path,
            stage="E",
        )
        blocking.extend(b_dual)
        warnings.extend(w_dual)
    except Exception as exc:
        warnings.append(f"dual-generation asset check skipped: {exc}")

    target_duration = storyboard.get("target_duration_sec")
    if isinstance(target_duration, (int, float)) and target_duration > 0:
        drift = abs(total_duration - float(target_duration)) / float(target_duration)
        if drift > 0.30:
            warnings.append(f"total duration drift > 30% ({total_duration:.1f}s vs {target_duration}s)")
        metrics["duration_drift_ratio"] = round(drift, 4)

    metrics.update(
        {
            "scene_count": len(scenes),
            "total_duration_sec": round(total_duration, 2),
            "avg_scene_duration_sec": round(total_duration / len(scenes), 2) if scenes else 0,
            "voiceover_total_chars": total_chars,
            "avg_chars_per_sec": round(total_chars / total_duration, 2) if total_duration > 0 else 0,
            "scene_type_distribution": scene_type_dist,
            "camera_distribution": camera_dist,
            "motion_intensity_distribution": motion_dist,
            "beat_points_avg_count": round(sum(beat_counts) / len(beat_counts), 2) if beat_counts else 0,
        }
    )

    return {
        "stage": "E",
        "profile": profile,
        "passed": len(blocking) == 0,
        "blocking_issues": blocking,
        "warnings": warnings,
        "metrics": metrics,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def main() -> int:
    p = argparse.ArgumentParser(description="QA storyboard checker")
    p.add_argument("--run-id", default=None)
    p.add_argument("--run-dir", default=None)
    p.add_argument("--profile", choices=["minimal", "standard", "strict"], default=None)
    args = p.parse_args()

    if args.run_dir:
        run_dir = Path(args.run_dir).resolve()
    elif args.run_id:
        run_dir = (REPO_ROOT / "runs" / args.run_id).resolve()
    else:
        raise SystemExit("Provide --run-id or --run-dir")

    profile = get_profile(run_dir, args.profile)
    report = qa_storyboard(run_dir, profile)
    out = run_dir / "qc" / "E_report.json"
    save_json(out, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

