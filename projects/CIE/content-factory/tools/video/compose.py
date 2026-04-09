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
import json
import shutil
import subprocess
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


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_config(run_dir: Path) -> VideoConfig:
    cfg = {}
    if DEFAULTS_PATH.exists():
        cfg = yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8")) or {}
    run_cfg_path = run_dir / "run.yaml"
    if run_cfg_path.exists():
        run_cfg = yaml.safe_load(run_cfg_path.read_text(encoding="utf-8")) or {}
        # shallow merge is enough for current usage
        if "video" in run_cfg:
            cfg.setdefault("video", {}).update(run_cfg["video"])
    v = cfg.get("video", {})
    kb = v.get("ken_burns", {})
    st = v.get("subtitles", {})
    return VideoConfig(
        fps=int(v.get("fps", 30)),
        target_resolution=str(v.get("target_resolution", "1920x1080")),
        audio_bitrate=str(v.get("audio_bitrate", "192k")),
        aspect_ratio=str(v.get("aspect_ratio", "16:9")),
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
    )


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


def find_images(run_dir: Path, scene_count: int) -> list[Path]:
    asset_manifest_path = run_dir / "assets" / "asset_manifest.json"
    images: list[Path] = []
    if asset_manifest_path.exists():
        am = load_json(asset_manifest_path)
        by_num: dict[int, Path] = {}
        for a in am.get("assets", []):
            n = a.get("slide_number")
            p = a.get("path")
            if isinstance(n, int) and p:
                img = run_dir / p
                if img.exists():
                    by_num[n] = img
        for i in range(1, scene_count + 1):
            if i in by_num:
                images.append(by_num[i])
            else:
                images.append(run_dir / "assets" / "images" / f"slide_{i:02d}.png")
    else:
        for i in range(1, scene_count + 1):
            images.append(run_dir / "assets" / "images" / f"slide_{i:02d}.png")
    return images


def find_audio(run_dir: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"full": None, "segments": []}
    state_path = run_dir / "state.json"
    if state_path.exists():
        st = load_json(state_path)
        p = st.get("artifacts", {}).get("F", {}).get("audio_full_wav")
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
    return result


def compute_input_hash(storyboard_path: Path, audio_full: Path | None, asset_manifest: Path, cfg: VideoConfig) -> str:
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


def build_zoompan_expr(camera: str, cfg: VideoConfig, duration_sec: float) -> str:
    total_frames = max(1, int(duration_sec * cfg.fps))
    zoom_in_rate = max(0.00001, (cfg.zoom_max - cfg.zoom_min) / total_frames)
    pan_rate = max(0.05, cfg.pan_offset_px / total_frames)
    camera = (camera or "static").lower()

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
    return {
        "stage": "F",
        "profile": "standard",
        "passed": len(blocking) == 0,
        "blocking_issues": blocking,
        "warnings": warnings,
        "metrics": metrics,
    }


def run_external_video_gate(run_dir: Path) -> dict[str, Any] | None:
    """Prefer qa_gate --stage F; return parsed F report if produced."""
    gate_script = REPO_ROOT / "tools" / "qa_gate.py"
    if not gate_script.exists():
        return None
    _ = run_cmd(["python3", str(gate_script), "--run-dir", str(run_dir), "--stage", "F"])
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
    cfg = load_config(run_dir)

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

    audio = find_audio(run_dir)
    audio_full = audio.get("full")
    input_hash = compute_input_hash(storyboard_path, audio_full, asset_manifest_path, cfg)
    state = load_json(state_path) if state_path.exists() else {}
    if not force and state.get("last_successful_hashes", {}).get("video_hash") == input_hash:
        return {"status": "no_op", "input_hash": input_hash}

    captions_path = video_dir / "captions.srt"
    if cfg.subtitle_mode == "verbatim":
        _ = build_verbatim_captions(captions_path, scenes, audio)
    subtitle_strategy = detect_subtitle_strategy() if cfg.subtitle_prefer_embed else "external_srt"
    images = find_images(run_dir, len(scenes))
    w, h = [int(x) for x in cfg.target_resolution.split("x")]

    temp_dir = Path(tempfile.mkdtemp(prefix="compose_", dir=str(video_dir)))
    scene_files: list[Path] = []
    ken_count = 0
    static_count = 0

    try:
        for idx, scene in enumerate(scenes, start=1):
            image = images[idx - 1]
            if not image.exists():
                image = temp_dir / f"placeholder_{idx:02d}.png"
                ensure_placeholder(image, w, h, scene.get("title", f"Scene {idx}"))
            seg_duration = 0.0
            if idx - 1 < len(audio["segments"]):
                try:
                    seg_duration = ffprobe_duration(audio["segments"][idx - 1])
                except Exception:
                    seg_duration = 0.0
            duration = seg_duration if seg_duration > 0 else float(scene.get("duration_sec", 5) or 5)
            camera = scene.get("camera") or "static"
            expr = build_zoompan_expr(camera, cfg, duration)
            scene_out = temp_dir / f"scene_{idx:02d}.mp4"
            ok = render_scene(image, scene_out, duration, expr, cfg)
            if not ok and cfg.scene_fallback_to_static:
                static_expr = f"zoompan=z='1.0':x='0':y='0':d={int(duration*cfg.fps)}:s={cfg.target_resolution}:fps={cfg.fps}"
                ok = render_scene(image, scene_out, duration, static_expr, cfg)
                static_count += 1
            else:
                ken_count += 1
            if not ok:
                raise RuntimeError(f"Failed rendering scene {idx}")
            scene_files.append(scene_out)

        concat_file = temp_dir / "concat.txt"
        concat_file.write_text("".join([f"file '{p.resolve()}'\n" for p in scene_files]), encoding="utf-8")
        no_audio = temp_dir / "no_audio.mp4"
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

        with_audio = temp_dir / "with_audio.mp4"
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

        final_tmp = temp_dir / "final_output.tmp.mp4"
        if subtitle_strategy == "burn_srt" and captions_path.exists():
            cp = run_cmd(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(with_audio),
                    "-vf",
                    f"subtitles={captions_path}",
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

        final_output = video_dir / "final_output.mp4"
        safe_replace(final_output, final_tmp, cfg.max_compose_retries)

        duration = ffprobe_duration(final_output)
        size_mb = final_output.stat().st_size / (1024 * 1024)
        vm = {
            "video_id": f"{run_dir.name}-v2",
            "compose_timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "input_hash": input_hash,
            "timing_mode": "audio_master",
            "composition": {
                "resolution": cfg.target_resolution,
                "fps": cfg.fps,
                "audio_bitrate": cfg.audio_bitrate,
                "subtitle_strategy": subtitle_strategy,
                "ken_burns_applied": ken_count,
                "static_scenes": static_count,
            },
            "output": {
                "path": "video/final_output.mp4",
                "size_mb": round(size_mb, 2),
                "duration_sec": round(duration, 3),
                "codec_video": "h264",
                "codec_audio": "aac",
            },
            "scenes": [
                {
                    "scene_id": s.get("scene_id", f"SC{i:02d}"),
                    "slide_ref": s.get("slide_ref", f"S{i:02d}"),
                    "camera": (s.get("camera") or "static"),
                    "duration_sec": round(ffprobe_duration(scene_files[i - 1]), 3),
                }
                for i, s in enumerate(scenes, start=1)
            ],
            "subtitles": {
                "file": "video/captions.srt" if captions_path.exists() else None,
                "embedded": subtitle_strategy in {"burn_srt", "soft_subtitle"},
                "embedded_type": subtitle_strategy if captions_path.exists() else None,
            },
            "status": "complete",
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        vm_path = video_dir / "video_manifest.json"
        save_json(vm_path, vm)

        qc = run_external_video_gate(run_dir)
        if qc is None:
            qc = quick_video_qc(final_output, captions_path if captions_path.exists() else None, len(scenes), duration)
            qc_path = run_dir / "qc" / "F_report.json"
            save_json(qc_path, qc)

        if state_path.exists():
            st = load_json(state_path)
            st.setdefault("artifacts", {}).setdefault("F", {})
            st["artifacts"]["F"].update(
                {
                    "video_manifest_json": "video/video_manifest.json",
                    "captions_srt": "video/captions.srt" if captions_path.exists() else None,
                    "final_output_mp4": "video/final_output.mp4",
                    "duration_sec": int(round(duration)),
                    "resolution": cfg.target_resolution,
                    "file_size_mb": round(size_mb, 1),
                    "subtitle_embedded": subtitle_strategy in {"burn_srt", "soft_subtitle"},
                    "subtitle_embedded_type": subtitle_strategy,
                    "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                }
            )
            st.setdefault("last_successful_hashes", {})["video_hash"] = input_hash
            st.setdefault("warnings", [])
            if subtitle_strategy == "external_srt":
                note = "字幕未内嵌（ffmpeg 缺 libass），使用外挂 SRT"
                if note not in st["warnings"]:
                    st["warnings"].append(note)
            save_json(state_path, st)

        if manifest_path.exists():
            mf = load_json(manifest_path)
            mf.setdefault("files", {})
            mf["files"]["video/final_output.mp4"] = {
                "path": "video/final_output.mp4",
                "hash": hashlib.sha256(final_output.read_bytes()).hexdigest(),
                "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "status": "ok",
            }
            mf["files"]["video/video_manifest.json"] = {
                "path": "video/video_manifest.json",
                "hash": hashlib.sha256(vm_path.read_bytes()).hexdigest(),
                "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "status": "ok",
            }
            mf["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
            save_json(manifest_path, mf)

        log(
            f"compose done: output=video/final_output.mp4 duration={duration:.3f}s "
            f"strategy={subtitle_strategy} hash={input_hash[:12]}"
        )
        return {"status": "done", "output": str(final_output), "input_hash": input_hash, "qc_passed": qc["passed"]}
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

