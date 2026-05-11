#!/usr/bin/env python3
"""Sync storyboard scene durations from measured TTS WAVs (audio_master timeline).

After ``link-mlx`` produces ``video/audio/segment_NN_000.wav``, run this so
``duration_sec`` and ``audio_alignment`` match real speech. HyperFrames and
compose then share the same per-scene clock as ``audio_full.wav``.

Typical order (口播稿为准时，先对齐正文再量时长):
  python tools/storyboard/sync_from_speaker_script.py --run-dir runs/<id>
  python tools/tts/batch_generate.py --run-id <id>
  python tools/audio/prepare_compose_audio.py --run-dir runs/<id> link-mlx
  python tools/audio/prepare_compose_audio.py --run-dir runs/<id> concat
  python tools/storyboard/sync_durations_from_segments.py --run-dir runs/<id>
  # then F: hyperframes build/render or compose
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any


def ffprobe_duration(path: Path) -> float:
    cp = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    if cp.returncode != 0 or not (cp.stdout or "").strip():
        raise RuntimeError(f"ffprobe failed for {path}: {(cp.stderr or '').strip()}")
    return float(cp.stdout.strip())


def collect_segments(audio_dir: Path) -> list[Path]:
    segs = sorted(audio_dir.glob("segment_*_000.wav"), key=lambda p: p.name)
    return [p for p in segs if not p.name.endswith(".bak")]


def sync_storyboard(run_dir: Path, *, dry_run: bool = False) -> dict[str, Any]:
    sb_path = run_dir / "storyboards" / "storyboard.json"
    audio_dir = run_dir / "video" / "audio"
    if not sb_path.exists():
        raise FileNotFoundError(f"Missing {sb_path}")
    if not audio_dir.is_dir():
        raise FileNotFoundError(f"Missing {audio_dir}")

    segs = collect_segments(audio_dir)
    if not segs:
        raise FileNotFoundError(
            f"No segment_*_000.wav under {audio_dir} (run link-mlx after batch_generate)"
        )

    data = json.loads(sb_path.read_text(encoding="utf-8"))
    scenes = data.get("scenes") or []
    if not scenes:
        raise ValueError("storyboard.scenes is empty")
    if len(scenes) != len(segs):
        raise ValueError(
            f"scene count {len(scenes)} != segment file count {len(segs)}; "
            "check storyboard vs video/audio/segment_*_000.wav"
        )

    cursor = 0.0
    rows: list[dict[str, Any]] = []
    for i, scene in enumerate(scenes):
        path = segs[i]
        dur_raw = ffprobe_duration(path)
        dur = max(0.1, round(dur_raw, 3))
        start = round(cursor, 3)
        cursor += dur
        end = round(cursor, 3)

        scene["duration_sec"] = dur
        align = scene.get("audio_alignment")
        if not isinstance(align, dict):
            align = {}
        align["start_sec"] = start
        align["end_sec"] = end
        align["audio_actual_sec"] = dur
        align["timing_mode"] = "audio_master"
        align["source_segment"] = f"video/audio/{path.name}"
        scene["audio_alignment"] = align
        rows.append(
            {
                "index": i + 1,
                "segment": path.name,
                "duration_sec": dur,
                "start_sec": start,
                "end_sec": end,
            }
        )

    total = round(cursor, 3)
    data["target_duration_sec"] = total
    data["timing_mode"] = "audio_master"

    report: dict[str, Any] = {
        "run_dir": str(run_dir),
        "storyboard": str(sb_path),
        "target_duration_sec": total,
        "scenes_updated": len(rows),
        "rows": rows,
    }

    if dry_run:
        report["dry_run"] = True
        return report

    bak = sb_path.with_suffix(".json.bak")
    bak.write_text(sb_path.read_text(encoding="utf-8"), encoding="utf-8")
    sb_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report["backup"] = str(bak)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Sync storyboard durations from video/audio/segment_*_000.wav (audio_master)"
    )
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    report = sync_storyboard(run_dir, dry_run=args.dry_run)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
