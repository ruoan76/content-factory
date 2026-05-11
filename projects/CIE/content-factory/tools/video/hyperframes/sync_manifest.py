#!/usr/bin/env python3
"""Sync manifest metadata after HyperFrames backend execution."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path
from typing import Any


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _probe_video(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height",
        "-of",
        "json",
        str(path),
    ]
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if cp.returncode != 0:
            return {}
        data = json.loads(cp.stdout or "{}")
    except Exception:
        return {}
    out: dict[str, Any] = {}
    fmt = data.get("format") or {}
    if isinstance(fmt, dict) and fmt.get("duration") is not None:
        try:
            out["duration_sec"] = round(float(fmt["duration"]), 3)
        except Exception:
            pass
    streams = data.get("streams") or []
    for s in streams:
        if s.get("codec_type") == "video":
            out["codec_video"] = s.get("codec_name")
            if s.get("width") and s.get("height"):
                out["resolution"] = f"{s['width']}x{s['height']}"
        if s.get("codec_type") == "audio":
            out["codec_audio"] = s.get("codec_name")
    out["size_mb"] = round(path.stat().st_size / (1024 * 1024), 2)
    return out


def sync(run_dir: Path) -> dict[str, Any]:
    vm_path = run_dir / "video" / "video_manifest.json"
    manifest = _load_json(vm_path, {})
    if not isinstance(manifest, dict):
        manifest = {}
    output_path = run_dir / "video" / "final_output.mp4"
    probe = _probe_video(output_path)
    manifest.setdefault("output_mode", "pc")
    manifest.setdefault("timing_mode", "audio_master")
    manifest.setdefault("composition", {"fps": 30, "profiles": ["pc"]})
    outputs = manifest.setdefault("outputs", {})
    pc = outputs.setdefault("pc", {})
    pc.setdefault("path", "video/final_output.mp4")
    pc.setdefault("captions_file", "video/captions.srt")
    pc.setdefault("subtitle_strategy", "burn_srt")
    pc.setdefault("embedded", True)
    if probe.get("duration_sec") is not None:
        pc["duration_sec"] = probe["duration_sec"]
    if probe.get("resolution"):
        pc["resolution"] = probe["resolution"]
    if probe.get("size_mb") is not None:
        pc["size_mb"] = probe["size_mb"]
    output_block = manifest.setdefault("output", {})
    output_block["path"] = "video/final_output.mp4"
    if probe.get("duration_sec") is not None:
        output_block["duration_sec"] = probe["duration_sec"]
    if probe.get("size_mb") is not None:
        output_block["size_mb"] = probe["size_mb"]
    if probe.get("codec_video"):
        output_block["codec_video"] = probe["codec_video"]
    if probe.get("codec_audio"):
        output_block["codec_audio"] = probe["codec_audio"]
    subtitles = manifest.setdefault("subtitles", {})
    subtitles.setdefault("files", {"pc": "video/captions.srt"})
    subtitles.setdefault("embedded", True)
    subtitles.setdefault("embedded_type", "burn_srt")
    manifest.setdefault("scene_asset_map_path", "video/scene_asset_map.json")
    manifest.setdefault("status", "complete")
    manifest["renderer"] = "hyperframes"
    manifest["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    _save_json(vm_path, manifest)

    f_report_path = run_dir / "qc" / "F_report.json"
    f_report = _load_json(f_report_path, {})
    if isinstance(f_report, dict) and f_report:
        f_report["renderer"] = "hyperframes"
        _save_json(f_report_path, f_report)

    return {
        "run_id": run_dir.name,
        "video_manifest": str(vm_path),
        "f_report_updated": f_report_path.exists(),
        "renderer": "hyperframes",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync run manifest for hyperframes backend")
    parser.add_argument("--run-dir", required=True)
    args = parser.parse_args()
    run_dir = Path(args.run_dir).resolve()
    res = sync(run_dir)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
