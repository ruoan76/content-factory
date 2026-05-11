#!/usr/bin/env python3
"""
Compose final video from storyboard + images + audio.

Key behaviors:
- Auto-detect run directory and required inputs
- Idempotent via stable input hash
- Per-scene Ken Burns effect mapped from camera/motion fields
- Audio-master timing (segment duration preferred)
- Subtitle strategy detection (burn when supported, otherwise sidecar)
- Emit video_manifest.json, qc/F_report.json, compose.log
"""

from __future__ import annotations

import argparse
import errno
import hashlib
import os
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: pyyaml. Run: pip install pyyaml") from exc


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULTS_PATH = REPO_ROOT / "config" / "defaults.yaml"


@dataclass
class VideoConfig:
    fps: int = 30
    target_resolution: str = "1920x1080"
    audio_bitrate: str = "192k"
    aspect_ratio: str = "16:9"
    zoom_in_rate: float = 0.0003
    zoom_out_rate: float = 0.0003
    zoom_max: float = 1.15
    zoom_min: float = 1.0
    pan_offset_px: float = 60.0
    pan_duration_ratio: float = 0.5
    max_compose_retries: int = 3
    scene_fallback_to_static: bool = True
    subtitle_mode: str = "verbatim"  # verbatim | existing
    subtitle_prefer_embed: bool = True
    subtitle_fallback_external: bool = True
    output_mode: str = "pc"  # pc | mobile | both
    profile_id: str = "pc"  # current render target (for logging / manifest)
    burn_margin_v: int = 36
    burn_font_size: int = 0  # 0 = default


def run_cmd(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)


def ffprobe_duration(path: Path) -> float:
    out = run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
    )
    if out.returncode != 0 or not out.stdout.strip():
        raise RuntimeError(f"ffprobe failed for {path}: {out.stderr.strip()}")
    return float(out.stdout.strip())


def extract_mean_volume_db(path: Path) -> float | None:
    cp = run_cmd(
        [
            "ffmpeg",
            "-v",
            "info",
            "-i",
            str(path),
            "-vn",
            "-af",
            "volumedetect",
            "-f",
            "null",
            "-",
        ]
    )
    text = f"{cp.stdout}\n{cp.stderr}"
    m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", text)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _deep_merge_profiles(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, val in override.items():
        if k in out and isinstance(out[k], dict) and isinstance(val, dict):
            out[k] = _deep_merge_profiles(out[k], val)
        else:
            out[k] = val
    return out


def load_merged_video_dict(run_dir: Path) -> dict[str, Any]:
    cfg: dict[str, Any] = {}
    if DEFAULTS_PATH.exists():
        cfg = yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8")) or {}
    v = dict(cfg.get("video", {}))
    run_cfg_path = run_dir / "run.yaml"
    if run_cfg_path.exists():
        run_cfg = yaml.safe_load(run_cfg_path.read_text(encoding="utf-8")) or {}
        if "video" in run_cfg:
            rv = run_cfg["video"]
            if isinstance(rv.get("profiles"), dict) and isinstance(v.get("profiles"), dict):
                merged_p: dict[str, Any] = {}
                all_keys = set(v["profiles"].keys()) | set(rv["profiles"].keys())
                for pk in all_keys:
                    merged_p[pk] = _deep_merge_profiles(
                        dict(v["profiles"].get(pk, {}) or {}),
                        dict(rv["profiles"].get(pk, {}) or {}),
                    )
                v = {**v, **rv, "profiles": merged_p}
            else:
                v = {**v, **rv}
    return v


def _resolve_audio_policy(run_dir: Path) -> tuple[float, bool]:
    min_db = -45.0
    allow_silent = False
    if DEFAULTS_PATH.exists():
        cfg = yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8")) or {}
        qa_video = ((cfg.get("qa") or {}).get("video") or {})
        video = (cfg.get("video") or {})
        min_db = float(qa_video.get("min_mean_volume_db", min_db))
        allow_silent = bool(video.get("allow_silent_audio_fallback", allow_silent))
    run_cfg_path = run_dir / "run.yaml"
    if run_cfg_path.exists():
        run_cfg = yaml.safe_load(run_cfg_path.read_text(encoding="utf-8")) or {}
        qa_video = ((run_cfg.get("qa") or {}).get("video") or {})
        video = (run_cfg.get("video") or {})
        if "min_mean_volume_db" in qa_video:
            min_db = float(qa_video.get("min_mean_volume_db", min_db))
        if "allow_silent_audio_fallback" in video:
            allow_silent = bool(video.get("allow_silent_audio_fallback", allow_silent))
    return min_db, allow_silent


def resolve_active_profiles(v: dict[str, Any]) -> list[dict[str, Any]]:
    """Return list of profile specs: id, resolution, aspect_ratio, audio_bitrate, output_file, captions_file, burn_margin_v, burn_font_size."""
    om = str(v.get("output_mode", "pc")).lower()
    profiles_def = v.get("profiles") or {}

    def one(pid: str, prof: dict[str, Any], fallback_res: str, fallback_br: str, fallback_out: str, fallback_cap: str) -> dict[str, Any]:
        st_sub = (prof.get("subtitles") or {}) if isinstance(prof.get("subtitles"), dict) else {}
        return {
            "id": pid,
            "resolution": str(prof.get("resolution", fallback_res)),
            "aspect_ratio": str(prof.get("aspect_ratio", "16:9" if pid == "pc" else "9:16")),
            "audio_bitrate": str(prof.get("audio_bitrate", fallback_br)),
            "output_file": str(prof.get("output_file", fallback_out)),
            "captions_file": str(prof.get("captions_file", fallback_cap)),
            "burn_margin_v": int(st_sub.get("burn_margin_v", 36 if pid == "pc" else 120)),
            "burn_font_size": int(st_sub.get("burn_font_size", 0 if pid == "pc" else 48)),
            "enabled": bool(prof.get("enabled", True)),
        }

    legacy_res = str(v.get("target_resolution", "1920x1080"))
    legacy_br = str(v.get("audio_bitrate", "192k"))

    if not profiles_def:
        return [
            one(
                "pc",
                {},
                legacy_res,
                legacy_br,
                "video/final_output.mp4",
                "video/captions.srt",
            )
        ]

    out: list[dict[str, Any]] = []
    if om in {"pc", "both"}:
        p = profiles_def.get("pc") or {}
        if p.get("enabled", True):
            out.append(
                one(
                    "pc",
                    p if isinstance(p, dict) else {},
                    legacy_res,
                    legacy_br,
                    "video/final_output.mp4",
                    "video/captions.srt",
                )
            )
    if om in {"mobile", "both"}:
        m = profiles_def.get("mobile") or {}
        if m.get("enabled", om == "mobile"):
            out.append(
                one(
                    "mobile",
                    m if isinstance(m, dict) else {},
                    "1080x1920",
                    "160k",
                    "video/final_output_mobile.mp4",
                    "video/captions_mobile.srt",
                )
            )
    if not out:
        out.append(
            one(
                "pc",
                profiles_def.get("pc") or {},
                legacy_res,
                legacy_br,
                "video/final_output.mp4",
                "video/captions.srt",
            )
        )
    return out


def video_dict_to_config(v: dict[str, Any], profile_spec: dict[str, Any] | None = None) -> VideoConfig:
    kb = v.get("ken_burns", {})
    st = v.get("subtitles", {})
    spec = profile_spec or {}
    margin = int(spec.get("burn_margin_v", 36))
    bfs = int(spec.get("burn_font_size", 0))
    pid = str(spec.get("id", "pc"))
    return VideoConfig(
        fps=int(v.get("fps", 30)),
        target_resolution=str(spec.get("resolution", v.get("target_resolution", "1920x1080"))),
        audio_bitrate=str(spec.get("audio_bitrate", v.get("audio_bitrate", "192k"))),
        aspect_ratio=str(spec.get("aspect_ratio", v.get("aspect_ratio", "16:9"))),
        zoom_in_rate=float(kb.get("zoom_in_rate", 0.0003)),
        zoom_out_rate=float(kb.get("zoom_out_rate", 0.0003)),
        zoom_max=float(kb.get("zoom_max", 1.15)),
        zoom_min=float(kb.get("zoom_min", 1.0)),
        pan_offset_px=float(kb.get("pan_offset_px", 60)),
        pan_duration_ratio=float(kb.get("pan_duration_ratio", 0.5)),
        max_compose_retries=int(v.get("max_compose_retries", 3)),
        scene_fallback_to_static=bool(v.get("scene_fallback_to_static", True)),
        subtitle_mode=str(st.get("mode", "verbatim")),
        subtitle_prefer_embed=bool(st.get("prefer_embed", True)),
        subtitle_fallback_external=bool(st.get("fallback_external", True)),
        output_mode=str(v.get("output_mode", "pc")),
        profile_id=pid,
        burn_margin_v=margin,
        burn_font_size=bfs,
    )


def load_config(run_dir: Path) -> VideoConfig:
    """Backward-compatible: single-profile (pc) config for callers expecting one VideoConfig."""
    v = load_merged_video_dict(run_dir)
    specs = resolve_active_profiles(v)
    pc_spec = next((s for s in specs if s["id"] == "pc"), specs[0])
    return video_dict_to_config(v, pc_spec)


def detect_run_dir(run_id: str | None, run_dir: str | None) -> Path:
    if run_dir:
        p = Path(run_dir).resolve()
        if p.exists():
            return p
        raise FileNotFoundError(f"run_dir not found: {p}")
    if run_id:
        p = (REPO_ROOT / "runs" / run_id).resolve()
        if p.exists():
            return p
        raise FileNotFoundError(f"run_id not found: {run_id}")
    runs_dir = REPO_ROOT / "runs"
    runs = sorted([d for d in runs_dir.iterdir() if d.is_dir()], key=lambda x: x.stat().st_mtime, reverse=True)
    if not runs:
        raise FileNotFoundError("No runs found")
    return runs[0]


def detect_subtitle_strategy() -> str:
    cp = run_cmd(["ffmpeg", "-filters"])
    if cp.returncode != 0:
        return "soft_subtitle"
    for line in cp.stdout.splitlines():
        line = line.strip()
        if line.endswith("subtitles         V->V       Render text subtitles onto input video using the libass library."):
            return "burn_srt"
    return "soft_subtitle"


def format_srt_ts(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h = ms // 3_600_000
    ms %= 3_600_000
    m = ms // 60_000
    ms %= 60_000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_verbatim_captions(captions_path: Path, scenes: list[dict[str, Any]], audio: dict[str, Any]) -> int:
    lines: list[str] = []
    cursor = 0.0
    segments: list[Path] = audio.get("segments", [])
    for idx, scene in enumerate(scenes, start=1):
        seg_duration = 0.0
        if idx - 1 < len(segments):
            try:
                seg_duration = ffprobe_duration(segments[idx - 1])
            except Exception:
                seg_duration = 0.0
        duration = seg_duration if seg_duration > 0 else float(scene.get("duration_sec", 5) or 5)
        text = str(scene.get("voiceover", "")).strip()
        if not text:
            # Fallback to existing caption_lines joined, then title.
            cap_lines = scene.get("caption_lines") or []
            if isinstance(cap_lines, list):
                text = " ".join([str(x).strip() for x in cap_lines if str(x).strip()])
        if not text:
            text = str(scene.get("title", f"Scene {idx}"))
        start = cursor
        end = cursor + max(0.1, duration)
        lines.extend(
            [
                str(idx),
                f"{format_srt_ts(start)} --> {format_srt_ts(end)}",
                text,
                "",
            ]
        )
        cursor = end
    captions_path.write_text("\n".join(lines), encoding="utf-8")
    return len(scenes)


def _scene_ref_to_number(slide_ref: Any) -> int | None:
    if slide_ref is None:
        return None
    s = str(slide_ref).strip()
    m = re.search(r"(\d+)$", s)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def _data_report_chart_paths_by_slide_id(run_dir: Path) -> dict[str, Path]:
    """Map slide_id -> chart image path from assets/data_report/asset_manifest.json when file exists."""
    mp = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if not mp.is_file():
        return {}
    try:
        data = load_json(mp)
    except Exception:
        return {}
    rows = data.get("slides")
    if not isinstance(rows, list):
        return {}
    root = run_dir.resolve()
    ok_suffix = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
    out: dict[str, Path] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        sid = str(row.get("slide_id", "")).strip()
        rel = str(row.get("chart", "")).strip()
        if not sid or not rel:
            continue
        p = (run_dir / rel).resolve()
        try:
            p.relative_to(root)
        except ValueError:
            continue
        if p.is_file() and p.suffix.lower() in ok_suffix:
            out[sid] = p
    return out


def find_images(run_dir: Path, scenes: list[dict[str, Any]], profile_id: str = "pc") -> list[Path]:
    """Resolve scene images per output profile.

    Priority:
    1) asset_manifest by scene.slide_ref -> slide_id exact match
    2) asset_manifest by scene.slide_ref numeric suffix -> slide_number
    3) data_report asset_manifest chart path by slide_id (existing file under run)
    4) fallback by scene index (legacy behavior)
    """
    asset_manifest_path = run_dir / "assets" / "asset_manifest.json"
    images: list[Path] = []
    by_num: dict[int, Path] = {}
    by_num_mobile: dict[int, Path] = {}
    by_id: dict[str, Path] = {}
    by_id_mobile: dict[str, Path] = {}

    if asset_manifest_path.exists():
        am = load_json(asset_manifest_path)
        for a in am.get("assets", []):
            n = a.get("slide_number")
            sid = str(a.get("slide_id", "")).strip()
            p = a.get("path")
            op = a.get("output_profile")
            if not p:
                continue
            img = run_dir / p
            if not img.exists():
                continue
            if op == "mobile":
                if isinstance(n, int):
                    by_num_mobile[n] = img
                if sid:
                    by_id_mobile[sid] = img
            elif op == "pc":
                if isinstance(n, int):
                    by_num[n] = img
                if sid:
                    by_id[sid] = img
            else:
                # Legacy: no output_profile → treat as pc canvas
                if isinstance(n, int):
                    by_num[n] = img
                if sid:
                    by_id[sid] = img

    dr_by_id = _data_report_chart_paths_by_slide_id(run_dir)

    for i, scene in enumerate(scenes, start=1):
        slide_ref = str(scene.get("slide_ref", "")).strip()
        ref_num = _scene_ref_to_number(slide_ref)
        if profile_id == "mobile":
            if slide_ref and slide_ref in by_id_mobile:
                images.append(by_id_mobile[slide_ref])
            elif ref_num is not None and ref_num in by_num_mobile:
                images.append(by_num_mobile[ref_num])
            elif i in by_num_mobile:
                images.append(by_num_mobile[i])
            elif slide_ref and slide_ref in dr_by_id:
                images.append(dr_by_id[slide_ref])
            else:
                mob = run_dir / "assets" / "images" / f"slide_{i:02d}_mobile.png"
                pc_fallback = run_dir / "assets" / "images" / f"slide_{i:02d}.png"
                images.append(mob if mob.exists() else pc_fallback)
        else:
            if slide_ref and slide_ref in by_id:
                images.append(by_id[slide_ref])
            elif ref_num is not None and ref_num in by_num:
                images.append(by_num[ref_num])
            elif i in by_num:
                images.append(by_num[i])
            elif slide_ref and slide_ref in dr_by_id:
                images.append(dr_by_id[slide_ref])
            else:
                images.append(run_dir / "assets" / "images" / f"slide_{i:02d}.png")
    return images


def find_audio(run_dir: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"full": None, "segments": []}
    state_path = run_dir / "state.json"
    if state_path.exists():
        st = load_json(state_path)
        art_f = st.get("artifacts", {}).get("F")
        p = None
        if isinstance(art_f, dict):
            p = art_f.get("audio_full_wav")
        if p:
            f = run_dir / p
            if f.exists():
                result["full"] = f
    if result["full"] is None:
        for p in [
            run_dir / "video" / "audio" / "audio_full.wav",
            run_dir / "video" / "audio_full.wav",
            run_dir / "video" / "audio" / "final_audio.wav",
        ]:
            if p.exists() and p.stat().st_size > 100_000:
                result["full"] = p
                break
    seg_dir = run_dir / "video" / "audio"
    if seg_dir.exists():
        result["segments"] = sorted(seg_dir.glob("segment_*_000.wav"))
    if result["full"] is None and not result["segments"]:
        raise FileNotFoundError("No audio found")
    min_db, allow_silent = _resolve_audio_policy(run_dir)
    if result["full"] is not None:
        mean_db = extract_mean_volume_db(result["full"])
        if mean_db is not None and mean_db <= min_db and not allow_silent:
            raise RuntimeError(
                f"Detected silent narration audio ({mean_db:.1f}dB <= {min_db:.1f}dB). "
                "Set video.allow_silent_audio_fallback=true in run.yaml only for demo runs."
            )
    return result


def _fmt_ts(ts: float | None) -> str | None:
    if ts is None:
        return None
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(ts))


def detect_audio_provenance(run_dir: Path, audio: dict[str, Any]) -> dict[str, Any]:
    """Build audio provenance payload for video_manifest."""
    run_cfg_path = run_dir / "run.yaml"
    configured_provider = None
    if DEFAULTS_PATH.exists():
        defaults_cfg = yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8")) or {}
        configured_provider = ((defaults_cfg.get("tts") or {}).get("provider")) or configured_provider
    if run_cfg_path.exists():
        run_cfg = yaml.safe_load(run_cfg_path.read_text(encoding="utf-8")) or {}
        configured_provider = ((run_cfg.get("tts") or {}).get("provider")) or configured_provider
    configured_provider = str(configured_provider or "unknown")

    audio_full = audio.get("full")
    segments = [Path(p) for p in (audio.get("segments") or [])]
    mlx_auto_dir = run_dir / "video" / "audio" / "mlx_auto"
    mlx_wavs = sorted(mlx_auto_dir.glob("*.wav")) if mlx_auto_dir.exists() else []
    is_mlx_audio = len(mlx_wavs) > 0

    provider = "mlx_customvoice" if is_mlx_audio else "unknown_non_mlx"
    pipeline = (
        "tools/tts/batch_generate.py -> tools/audio/prepare_compose_audio.py -> tools/video/compose.py"
        if is_mlx_audio
        else "external_or_manual_audio -> tools/video/compose.py"
    )
    mtimes: list[float] = []
    if audio_full and Path(audio_full).exists():
        mtimes.append(Path(audio_full).stat().st_mtime)
    mtimes.extend([p.stat().st_mtime for p in segments if p.exists()])
    mtimes.extend([p.stat().st_mtime for p in mlx_wavs if p.exists()])
    generated_at = _fmt_ts(max(mtimes)) if mtimes else None

    speaker_script_path = run_dir / "decks" / "speaker_script.md"
    speaker_script_mtime = _fmt_ts(speaker_script_path.stat().st_mtime) if speaker_script_path.exists() else None

    return {
        "audio_provider": provider,
        "audio_pipeline": pipeline,
        "audio_generated_at": generated_at,
        "detected_audio_source": "mlx_auto" if is_mlx_audio else "non_mlx_or_manual",
        "configured_tts_provider": configured_provider,
        "speaker_script_mtime": speaker_script_mtime,
        "uses_mlx_audio_segments": is_mlx_audio,
        "mlx_segment_count": len(mlx_wavs),
    }


def compute_input_hash(
    storyboard_path: Path,
    audio_full: Path | None,
    asset_manifest: Path,
    cfg: VideoConfig,
    video_dict: dict[str, Any] | None = None,
    active_profile_specs: list[dict[str, Any]] | None = None,
) -> str:
    hparts: list[str] = []
    sb = load_json(storyboard_path)
    scenes = []
    for s in sb.get("scenes", []):
        cleaned = {k: v for k, v in s.items() if k not in {"audio_alignment"}}
        scenes.append(cleaned)
    hparts.append(hashlib.sha256(json.dumps(scenes, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest())
    if audio_full and audio_full.exists():
        hparts.append(hashlib.sha256(audio_full.read_bytes()).hexdigest())
    am = load_json(asset_manifest) if asset_manifest.exists() else {"assets": []}
    fh = sorted([a.get("file_hash", "") for a in am.get("assets", [])])
    hparts.append(hashlib.sha256("|".join(fh).encode("utf-8")).hexdigest())
    cfg_blob = json.dumps(cfg.__dict__, sort_keys=True, ensure_ascii=False)
    hparts.append(hashlib.sha256(cfg_blob.encode("utf-8")).hexdigest())
    if video_dict is not None:
        vd = {
            "output_mode": video_dict.get("output_mode"),
            "fps": video_dict.get("fps"),
            "ken_burns": video_dict.get("ken_burns"),
            "profiles": active_profile_specs,
        }
        hparts.append(
            hashlib.sha256(json.dumps(vd, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
        )
    return hashlib.sha256("::".join(hparts).encode("utf-8")).hexdigest()


def ensure_placeholder(path: Path, w: int, h: int, text: str) -> None:
    # simple fallback: generate black frame with ffmpeg color source
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c=black:s={w}x{h}:d=1",
        "-frames:v",
        "1",
        str(path),
    ]
    cp = run_cmd(cmd)
    if cp.returncode != 0:
        raise RuntimeError(f"Failed to create placeholder: {cp.stderr.strip()}")


def build_zoompan_expr(
    camera: str,
    cfg: VideoConfig,
    duration_sec: float,
    motion_intensity: str | None = None,
    scene_type: str | None = None,
) -> str:
    total_frames = max(1, int(duration_sec * cfg.fps))
    base_zoom_rate = max(0.00001, (cfg.zoom_max - cfg.zoom_min) / total_frames)
    base_pan_rate = max(0.05, cfg.pan_offset_px / total_frames)
    camera = (camera or "static").lower()
    mot = (motion_intensity or "medium").lower()
    st = (scene_type or "none").lower()

    motion_mul = {"none": 0.0, "low": 0.6, "medium": 1.0, "high": 1.5}.get(mot, 1.0)
    # Data slides prefer steadier camera; portrait/metaphor can move a bit more.
    scene_mul = {"data_viz": 0.7, "diagram": 0.85, "portrait_scene": 1.15, "metaphor": 1.1}.get(st, 1.0)
    zoom_in_rate = max(0.00001, base_zoom_rate * motion_mul * scene_mul)
    pan_rate = max(0.01, base_pan_rate * motion_mul * scene_mul)

    if camera == "zoom_in":
        z = f"min(zoom+{zoom_in_rate:.6f},{cfg.zoom_max:.3f})"
        x = "0"
        y = "0"
    elif camera == "zoom_out":
        # Use explicit first-frame init for reliable zoom out.
        z = f"if(eq(on,0),{cfg.zoom_max:.3f},max(zoom-{cfg.zoom_out_rate:.6f},{cfg.zoom_min:.3f}))"
        x = "0"
        y = "0"
    elif camera in {"pan", "dolly"}:
        z = "1.08" if camera == "pan" else f"min(zoom+{zoom_in_rate:.6f},1.12)"
        x = f"if(eq(on,0),0,min(x+{pan_rate:.3f},{cfg.pan_offset_px:.1f}))"
        y = "0"
    else:
        z = "1.0"
        x = "0"
        y = "0"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={total_frames}:s={cfg.target_resolution}:fps={cfg.fps}"


def render_scene(image: Path, out_path: Path, duration_sec: float, expr: str, cfg: VideoConfig) -> bool:
    tw, th = cfg.target_resolution.split("x")
    vf = (
        f"{expr},"
        f"scale={tw}:{th}:force_original_aspect_ratio=decrease,"
        f"pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color=black"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        str(image),
        "-f",
        "lavfi",
        "-i",
        "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-t",
        f"{duration_sec:.3f}",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        str(out_path),
    ]
    cp = run_cmd(cmd)
    return cp.returncode == 0 and out_path.exists()


def build_subtitles_vf_filter(captions_path: Path, cfg: VideoConfig) -> str:
    """Build -vf filter string for libass burn-in with safe-area margin."""
    abs_path = captions_path.resolve()
    escaped = str(abs_path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    margin = max(0, cfg.burn_margin_v)
    if cfg.burn_font_size > 0:
        style = f"MarginV={margin},FontSize={cfg.burn_font_size}"
    else:
        style = f"MarginV={margin}"
    return f"subtitles={escaped}:force_style='{style}'"


def safe_replace(output_path: Path, built_path: Path, retries: int) -> None:
    for i in range(retries):
        try:
            if output_path.exists():
                output_path.unlink()
            built_path.rename(output_path)
            return
        except OSError as e:
            if e.errno in (errno.EBUSY, errno.EPERM, errno.EACCES) and i < retries - 1:
                time.sleep(1)
                continue
            raise


def quick_video_qc(video_path: Path, captions_path: Path | None, scene_count: int, expected_duration: float) -> dict[str, Any]:
    blocking: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {}

    if not video_path.exists():
        blocking.append("final video missing")
    else:
        cp = run_cmd(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,codec_name,width,height",
                "-show_entries",
                "format=duration,size,bit_rate",
                "-of",
                "json",
                str(video_path),
            ]
        )
        if cp.returncode != 0:
            blocking.append("video not decodable")
        else:
            data = json.loads(cp.stdout)
            streams = data.get("streams", [])
            has_video = any(s.get("codec_type") == "video" for s in streams)
            has_audio = any(s.get("codec_type") == "audio" for s in streams)
            if not has_video:
                blocking.append("missing video stream")
            if not has_audio:
                blocking.append("missing audio stream")
            fmt = data.get("format", {})
            dur = float(fmt.get("duration", "0") or 0)
            size_mb = (int(fmt.get("size", "0") or 0)) / (1024 * 1024)
            metrics.update(
                {
                    "duration_sec": round(dur, 3),
                    "file_size_mb": round(size_mb, 2),
                    "scene_count": scene_count,
                }
            )
            if expected_duration > 0 and abs(dur - expected_duration) / expected_duration > 0.1:
                warnings.append("duration drift > 10%")
    if captions_path is None or not captions_path.exists():
        warnings.append("captions sidecar missing")
        metrics["subtitle_lines"] = 0
    else:
        lines = captions_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        cues = sum(1 for l in lines if l.strip().isdigit())
        metrics["subtitle_lines"] = cues
    ok = len(blocking) == 0
    return {
        "stage": "F",
        "profile": "standard",
        "passed": ok,
        "passed_all": ok,
        "blocking_issues": blocking,
        "warnings": warnings,
        "metrics": metrics,
    }


def run_external_video_gate(run_dir: Path) -> dict[str, Any] | None:
    """Prefer qa_gate --stage F; return parsed F report if produced."""
    # render.py → compose 已在「外层 qa_gate --stage F」之内；禁止再嵌套跑 F，否则会递归启动 render/ffmpeg。
    if os.environ.get("CONTENT_FACTORY_SKIP_NESTED_F_GATE"):
        return None
    gate_script = REPO_ROOT / "tools" / "qa_gate.py"
    if not gate_script.exists():
        return None
    _ = run_cmd([sys.executable, str(gate_script), "--run-dir", str(run_dir), "--stage", "F"])
    # qa_gate may return non-zero when blocked, but still writes report.
    report_path = run_dir / "qc" / "F_report.json"
    if report_path.exists():
        try:
            return load_json(report_path)
        except Exception:
            return None
    return None


def compose(run_dir: Path, force: bool = False, keep_temp: bool = False) -> dict[str, Any]:
    video_dir = run_dir / "video"
    storyboard_path = run_dir / "storyboards" / "storyboard.json"
    asset_manifest_path = run_dir / "assets" / "asset_manifest.json"
    state_path = run_dir / "state.json"
    manifest_path = run_dir / "manifest.json"
    log_path = video_dir / "compose.log"

    video_dir.mkdir(parents=True, exist_ok=True)
    video_dict = load_merged_video_dict(run_dir)
    profile_specs = resolve_active_profiles(video_dict)
    hash_cfg = video_dict_to_config(video_dict, profile_specs[0])

    def log(msg: str) -> None:
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n"
        with log_path.open("a", encoding="utf-8") as f:
            f.write(line)

    if not storyboard_path.exists():
        raise FileNotFoundError(f"Missing storyboard: {storyboard_path}")

    storyboard = load_json(storyboard_path)
    scenes = storyboard.get("scenes", [])
    if not scenes:
        raise RuntimeError("storyboard.scenes is empty")
    am = load_json(asset_manifest_path) if asset_manifest_path.exists() else {"assets": []}
    assets = am.get("assets", []) if isinstance(am.get("assets", []), list) else []
    asset_by_relpath: dict[str, dict[str, Any]] = {}
    for a in assets:
        p = str(a.get("path", "")).strip()
        if p:
            asset_by_relpath[p] = a

    audio = find_audio(run_dir)
    audio_full = audio.get("full")
    input_hash = compute_input_hash(
        storyboard_path,
        audio_full,
        asset_manifest_path,
        hash_cfg,
        video_dict,
        profile_specs,
    )
    state = load_json(state_path) if state_path.exists() else {}
    if not force and state.get("last_successful_hashes", {}).get("video_hash") == input_hash:
        return {"status": "no_op", "input_hash": input_hash}

    temp_dir = Path(tempfile.mkdtemp(prefix="compose_", dir=str(video_dir)))
    outputs_payload: dict[str, Any] = {}
    last_scene_files: list[Path] = []
    scene_asset_map_rows: list[dict[str, Any]] = []
    primary_final: Path | None = None
    primary_captions: Path | None = None

    try:
        for pspec in profile_specs:
            cfg = video_dict_to_config(video_dict, pspec)
            captions_path = (run_dir / pspec["captions_file"]).resolve()
            captions_path.parent.mkdir(parents=True, exist_ok=True)
            if cfg.subtitle_mode == "verbatim":
                _ = build_verbatim_captions(captions_path, scenes, audio)
            subtitle_strategy = detect_subtitle_strategy() if cfg.subtitle_prefer_embed else "external_srt"
            images = find_images(run_dir, scenes, pspec["id"])
            w, h = [int(x) for x in cfg.target_resolution.split("x")]
            prof_d = temp_dir / pspec["id"]
            prof_d.mkdir(parents=True, exist_ok=True)
            scene_files: list[Path] = []
            ken_count = 0
            static_count = 0

            for idx, scene in enumerate(scenes, start=1):
                image = images[idx - 1]
                if not image.exists():
                    image = prof_d / f"placeholder_{idx:02d}.png"
                    ensure_placeholder(image, w, h, scene.get("title", f"Scene {idx}"))
                seg_duration = 0.0
                if idx - 1 < len(audio["segments"]):
                    try:
                        seg_duration = ffprobe_duration(audio["segments"][idx - 1])
                    except Exception:
                        seg_duration = 0.0
                duration = seg_duration if seg_duration > 0 else float(scene.get("duration_sec", 5) or 5)
                camera = scene.get("camera") or "static"
                motion_intensity = scene.get("motion_intensity")
                scene_type = scene.get("scene_type")
                expr = build_zoompan_expr(camera, cfg, duration, motion_intensity, scene_type)
                scene_out = prof_d / f"scene_{idx:02d}.mp4"
                ok = render_scene(image, scene_out, duration, expr, cfg)
                if not ok and cfg.scene_fallback_to_static:
                    static_expr = f"zoompan=z='1.0':x='0':y='0':d={int(duration*cfg.fps)}:s={cfg.target_resolution}:fps={cfg.fps}"
                    ok = render_scene(image, scene_out, duration, static_expr, cfg)
                    static_count += 1
                else:
                    ken_count += 1
                if not ok:
                    raise RuntimeError(f"Failed rendering scene {idx} profile={pspec['id']}")
                scene_files.append(scene_out)
                if pspec["id"] == "pc":
                    try:
                        rel_img = image.relative_to(run_dir).as_posix()
                    except ValueError:
                        rel_img = str(image)
                    asset = asset_by_relpath.get(rel_img, {})
                    scene_asset_map_rows.append(
                        {
                            "scene_id": scene.get("scene_id", f"SC{idx:02d}"),
                            "slide_ref": scene.get("slide_ref", f"S{idx:02d}"),
                            "profile": pspec["id"],
                            "image_path": rel_img,
                            "asset_id": asset.get("asset_id"),
                            "retrieval_method": asset.get("retrieval_method"),
                            "render_source_profile": asset.get("render_source_profile"),
                            "camera": camera,
                            "motion_intensity": motion_intensity,
                            "scene_type": scene_type,
                            "duration_sec": round(duration, 3),
                            "zoompan_expr": expr,
                        }
                    )

            concat_file = prof_d / "concat.txt"
            concat_file.write_text("".join([f"file '{p.resolve()}'\n" for p in scene_files]), encoding="utf-8")
            no_audio = prof_d / "no_audio.mp4"
            cp = run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(no_audio)])
            if cp.returncode != 0:
                cp = run_cmd(
                    [
                        "ffmpeg",
                        "-y",
                        "-f",
                        "concat",
                        "-safe",
                        "0",
                        "-i",
                        str(concat_file),
                        "-c:v",
                        "libx264",
                        "-preset",
                        "fast",
                        "-crf",
                        "18",
                        "-pix_fmt",
                        "yuv420p",
                        "-c:a",
                        "aac",
                        str(no_audio),
                    ]
                )
                if cp.returncode != 0:
                    raise RuntimeError(f"concat failed: {cp.stderr[:300]}")

            with_audio = prof_d / "with_audio.mp4"
            if audio_full and audio_full.exists():
                cp = run_cmd(
                    [
                        "ffmpeg",
                        "-y",
                        "-i",
                        str(no_audio),
                        "-i",
                        str(audio_full),
                        "-c:v",
                        "copy",
                        "-c:a",
                        "aac",
                        "-b:a",
                        cfg.audio_bitrate,
                        "-map",
                        "0:v:0",
                        "-map",
                        "1:a:0",
                        "-shortest",
                        str(with_audio),
                    ]
                )
                if cp.returncode != 0:
                    raise RuntimeError(f"audio mix failed: {cp.stderr[:300]}")
            else:
                shutil.copy2(no_audio, with_audio)

            final_tmp = prof_d / "final_output.tmp.mp4"
            if subtitle_strategy == "burn_srt" and captions_path.exists():
                vf = build_subtitles_vf_filter(captions_path, cfg)
                cp = run_cmd(["ffmpeg", "-y", "-i", str(with_audio), "-vf", vf, "-c:a", "copy", str(final_tmp)])
                if cp.returncode != 0:
                    cp = run_cmd(
                        [
                            "ffmpeg",
                            "-y",
                            "-i",
                            str(with_audio),
                            "-vf",
                            f"subtitles={str(captions_path)}",
                            "-c:a",
                            "copy",
                            str(final_tmp),
                        ]
                    )
                    if cp.returncode != 0:
                        subtitle_strategy = "soft_subtitle"
            if subtitle_strategy == "soft_subtitle" and captions_path.exists():
                cp = run_cmd(
                    [
                        "ffmpeg",
                        "-y",
                        "-i",
                        str(with_audio),
                        "-i",
                        str(captions_path),
                        "-map",
                        "0:v:0",
                        "-map",
                        "0:a:0",
                        "-map",
                        "1:0",
                        "-c:v",
                        "copy",
                        "-c:a",
                        "copy",
                        "-c:s",
                        "mov_text",
                        "-metadata:s:s:0",
                        "language=chi",
                        str(final_tmp),
                    ]
                )
                if cp.returncode != 0:
                    subtitle_strategy = "external_srt"
                    shutil.copy2(with_audio, final_tmp)
            else:
                if not final_tmp.exists():
                    shutil.copy2(with_audio, final_tmp)
            if subtitle_strategy == "external_srt" and not cfg.subtitle_fallback_external:
                raise RuntimeError("Subtitle embedding failed and fallback_external is disabled")

            out_rel = pspec["output_file"]
            final_output = run_dir / out_rel
            final_output.parent.mkdir(parents=True, exist_ok=True)
            safe_replace(final_output, final_tmp, cfg.max_compose_retries)

            duration = ffprobe_duration(final_output)
            size_mb = final_output.stat().st_size / (1024 * 1024)
            outputs_payload[pspec["id"]] = {
                "path": out_rel,
                "size_mb": round(size_mb, 2),
                "duration_sec": round(duration, 3),
                "resolution": cfg.target_resolution,
                "aspect_ratio": pspec.get("aspect_ratio"),
                "subtitle_strategy": subtitle_strategy,
                "captions_file": pspec.get("captions_file"),
                "ken_burns_applied": ken_count,
                "static_scenes": static_count,
                "embedded": subtitle_strategy in {"burn_srt", "soft_subtitle"},
            }
            last_scene_files = scene_files
            if pspec["id"] == "pc" or primary_final is None:
                primary_final = final_output
                primary_captions = captions_path

        assert primary_final is not None
        pc_entry = outputs_payload.get("pc")
        legacy_out = outputs_payload.get("pc") or next(iter(outputs_payload.values()))
        legacy_path_str = legacy_out["path"]
        duration_primary = float(legacy_out["duration_sec"])
        primary_sub_strategy = str(legacy_out.get("subtitle_strategy", "external_srt"))

        vm = {
            "video_id": f"{run_dir.name}-v2",
            "compose_timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "renderer": "compose",
            "input_hash": input_hash,
            "output_mode": video_dict.get("output_mode", "pc"),
            "timing_mode": "audio_master",
            "composition": {
                "fps": hash_cfg.fps,
                "profiles": list(outputs_payload.keys()),
            },
            "outputs": outputs_payload,
            "output": {
                "path": legacy_path_str,
                "size_mb": legacy_out["size_mb"],
                "duration_sec": round(duration_primary, 3),
                "codec_video": "h264",
                "codec_audio": "aac",
            },
            "scenes": [
                {
                    "scene_id": s.get("scene_id", f"SC{i:02d}"),
                    "slide_ref": s.get("slide_ref", f"S{i:02d}"),
                    "camera": (s.get("camera") or "static"),
                    "motion_intensity": (s.get("motion_intensity") or "medium"),
                    "scene_type": (s.get("scene_type") or "none"),
                    "duration_sec": round(ffprobe_duration(last_scene_files[i - 1]), 3),
                }
                for i, s in enumerate(scenes, start=1)
            ],
            "scene_asset_map_path": "video/scene_asset_map.json",
            "subtitles": {
                "files": {k: v.get("captions_file") for k, v in outputs_payload.items()},
                "embedded": primary_sub_strategy in {"burn_srt", "soft_subtitle"},
                "embedded_type": primary_sub_strategy,
            },
            "status": "complete",
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        audio_meta = detect_audio_provenance(run_dir, audio)
        vm["audio_provider"] = audio_meta["audio_provider"]
        vm["audio_pipeline"] = audio_meta["audio_pipeline"]
        vm["audio_generated_at"] = audio_meta["audio_generated_at"]
        vm["audio"] = audio_meta
        vm_path = video_dir / "video_manifest.json"
        save_json(vm_path, vm)
        scene_asset_map_path = video_dir / "scene_asset_map.json"
        save_json(
            scene_asset_map_path,
            {
                "run_id": run_dir.name,
                "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "rows": scene_asset_map_rows,
            },
        )

        qc = run_external_video_gate(run_dir)
        if qc is None:
            qc = quick_video_qc(
                primary_final,
                primary_captions if primary_captions and primary_captions.exists() else None,
                len(scenes),
                duration_primary,
            )
            qc_path = run_dir / "qc" / "F_report.json"
            save_json(qc_path, qc)

        qc_passed = bool(qc.get("passed_all", qc.get("passed", True))) if isinstance(qc, dict) else True

        if state_path.exists():
            st = load_json(state_path)
            art = st.setdefault("artifacts", {})
            f_artifact: dict[str, Any] = {
                "video_manifest_json": "video/video_manifest.json",
                "scene_asset_map_json": "video/scene_asset_map.json",
                "final_output_mp4": legacy_path_str,
                "duration_sec": int(round(duration_primary)),
                "resolution": (pc_entry or legacy_out).get("resolution", hash_cfg.target_resolution),
                "file_size_mb": (pc_entry or legacy_out)["size_mb"],
                "subtitle_embedded": primary_sub_strategy in {"burn_srt", "soft_subtitle"},
                "subtitle_embedded_type": primary_sub_strategy,
                "output_mode": video_dict.get("output_mode", "pc"),
                "outputs": {
                    k: {
                        "final_output_mp4": v["path"],
                        "resolution": v.get("resolution"),
                        "duration_sec": v.get("duration_sec"),
                    }
                    for k, v in outputs_payload.items()
                },
                "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            }
            if outputs_payload.get("pc"):
                f_artifact["captions_srt"] = outputs_payload["pc"].get("captions_file", "video/captions.srt")
            else:
                first_cap = next(iter(outputs_payload.values())).get("captions_file")
                f_artifact["captions_srt"] = first_cap
            f_slot = art.get("F")
            if isinstance(f_slot, dict):
                f_slot.update(f_artifact)
            else:
                # Legacy state uses artifacts.F as a path list; keep it and store compose metadata aside.
                art["F_video"] = f_artifact
            st.setdefault("last_successful_hashes", {})["video_hash"] = input_hash
            st.setdefault("warnings", [])
            if primary_sub_strategy == "external_srt":
                note = "字幕未内嵌（ffmpeg 缺 libass），使用外挂 SRT"
                if note not in st["warnings"]:
                    st["warnings"].append(note)
            save_json(state_path, st)

        if manifest_path.exists():
            mf = load_json(manifest_path)
            mf.setdefault("files", {})
            for pid, info in outputs_payload.items():
                rel = info["path"]
                fp = run_dir / rel
                if fp.exists():
                    mf["files"][rel] = {
                        "path": rel,
                        "hash": hashlib.sha256(fp.read_bytes()).hexdigest(),
                        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                        "status": "ok",
                        "profile": pid,
                    }
            mf["files"]["video/video_manifest.json"] = {
                "path": "video/video_manifest.json",
                "hash": hashlib.sha256(vm_path.read_bytes()).hexdigest(),
                "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "status": "ok",
            }
            if scene_asset_map_path.exists():
                mf["files"]["video/scene_asset_map.json"] = {
                    "path": "video/scene_asset_map.json",
                    "hash": hashlib.sha256(scene_asset_map_path.read_bytes()).hexdigest(),
                    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "status": "ok",
                }
            mf["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
            save_json(manifest_path, mf)

        log(
            f"compose done: profiles={list(outputs_payload.keys())} primary={legacy_path_str} "
            f"duration={duration_primary:.3f}s hash={input_hash[:12]}"
        )
        return {
            "status": "done",
            "output": str(primary_final),
            "outputs": {k: str(run_dir / v["path"]) for k, v in outputs_payload.items()},
            "input_hash": input_hash,
            "qc_passed": qc_passed,
        }
    finally:
        if keep_temp:
            log(f"temp kept: {temp_dir}")
        else:
            shutil.rmtree(temp_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compose video for content-factory run")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--run-dir", default=None)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args()

    run_dir = detect_run_dir(args.run_id, args.run_dir)
    result = compose(run_dir, force=args.force, keep_temp=args.keep_temp)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") in {"done", "no_op"} else 1


if __name__ == "__main__":
    raise SystemExit(main())

