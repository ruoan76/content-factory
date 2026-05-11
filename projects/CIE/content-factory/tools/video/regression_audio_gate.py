#!/usr/bin/env python3
"""Regression check: detect silent final video audio early."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULTS_PATH = REPO_ROOT / "config" / "defaults.yaml"


def _load_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def _resolve_run_dir(run_id: str | None, run_dir: str | None) -> Path:
    if run_dir:
        return Path(run_dir).resolve()
    if run_id:
        return (REPO_ROOT / "runs" / run_id).resolve()
    raise SystemExit("Provide --run-id or --run-dir")


def _resolve_threshold(run_dir: Path, cli_threshold: float | None) -> float:
    if cli_threshold is not None:
        return float(cli_threshold)
    threshold = -45.0
    defaults = _load_yaml(DEFAULTS_PATH)
    threshold = float((((defaults.get("qa") or {}).get("video") or {}).get("min_mean_volume_db", threshold)))
    run_cfg = _load_yaml(run_dir / "run.yaml")
    run_qa_video = ((run_cfg.get("qa") or {}).get("video") or {})
    if "min_mean_volume_db" in run_qa_video:
        threshold = float(run_qa_video.get("min_mean_volume_db"))
    return threshold


def _extract_mean_volume_db(video_path: Path) -> float | None:
    cp = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "info",
            "-i",
            str(video_path),
            "-vn",
            "-af",
            "volumedetect",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", f"{cp.stdout}\n{cp.stderr}")
    if not m:
        return None
    return float(m.group(1))


def main() -> int:
    ap = argparse.ArgumentParser(description="Regression check for silent video audio")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--run-dir", default=None)
    ap.add_argument("--threshold-db", type=float, default=None)
    ap.add_argument("--video-file", default="video/final_output.mp4")
    args = ap.parse_args()

    run_dir = _resolve_run_dir(args.run_id, args.run_dir)
    threshold = _resolve_threshold(run_dir, args.threshold_db)
    video_path = run_dir / args.video_file
    if not video_path.exists():
        print(json.dumps({"passed": False, "reason": f"missing file: {video_path}"}, ensure_ascii=False, indent=2))
        return 2

    mean_db = _extract_mean_volume_db(video_path)
    if mean_db is None:
        out = {
            "passed": False,
            "reason": "mean volume unavailable",
            "video_file": str(video_path),
            "threshold_db": threshold,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 2

    passed = mean_db > threshold
    out = {
        "passed": passed,
        "video_file": str(video_path),
        "mean_volume_db": round(mean_db, 3),
        "threshold_db": threshold,
        "rule": "mean_volume_db must be greater than threshold_db",
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
