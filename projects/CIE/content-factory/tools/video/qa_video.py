#!/usr/bin/env python3
"""QA checker for video stage (F), including optional audio segment QC."""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from typing import Any

try:
    import yaml
except Exception as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: pyyaml") from exc

import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULTS = REPO_ROOT / "config" / "defaults.yaml"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.qc.both_mobile_assets import check_strict_both_mobile_assets  # noqa: E402
from tools.video.config_resolver import resolve_asset_provider_settings  # noqa: E402
from tools.video.compose import load_merged_video_dict, resolve_active_profiles  # noqa: E402


def expected_output_videos(run_dir: Path) -> list[tuple[str, Path]]:
    v = load_merged_video_dict(run_dir)
    specs = resolve_active_profiles(v)
    return [(str(s["id"]), run_dir / str(s["output_file"])) for s in specs]


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_scene_slots_from_storyboard(path: Path) -> list[tuple[int, float]]:
    """Return per-scene slot durations indexed 1..N from storyboard."""
    sb = load_json(path)
    scenes = sb.get("scenes", [])
    out: list[tuple[int, float]] = []
    for i, scene in enumerate(scenes, start=1):
        align = scene.get("audio_alignment") or {}
        if "start_sec" in align and "end_sec" in align:
            slot = max(0.0, float(align["end_sec"]) - float(align["start_sec"]))
        else:
            slot = float(scene.get("duration_sec", 0) or 0)
        out.append((i, slot))
    return out


def ffprobe_duration(path: Path) -> float:
    cp = run_cmd(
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
    if cp.returncode != 0 or not cp.stdout.strip():
        return 0.0
    return float(cp.stdout.strip())


def _extract_mean_volume_db(path: Path) -> float | None:
    """Return mean_volume from ffmpeg volumedetect, or None when unavailable."""
    if not path.exists():
        return None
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


def _audio_gate_settings(run_dir: Path) -> tuple[float, bool]:
    """Return (min_mean_volume_db, enforce_gate)."""
    min_db = -45.0
    enforce = True
    defaults_cfg = _load_yaml_dict(DEFAULTS)
    qa_video_cfg = ((defaults_cfg.get("qa") or {}).get("video") or {})
    min_db = float(qa_video_cfg.get("min_mean_volume_db", min_db))
    enforce = bool(qa_video_cfg.get("enforce_non_silent_audio", enforce))
    run_cfg = _load_yaml_dict(run_dir / "run.yaml")
    qa_video_cfg = ((run_cfg.get("qa") or {}).get("video") or {})
    if "min_mean_volume_db" in qa_video_cfg:
        min_db = float(qa_video_cfg.get("min_mean_volume_db", min_db))
    if "enforce_non_silent_audio" in qa_video_cfg:
        enforce = bool(qa_video_cfg.get("enforce_non_silent_audio", enforce))
    return min_db, enforce


def _audio_source_gate_settings(run_dir: Path) -> tuple[bool, list[str], bool]:
    enforce_model_source = True
    allowed_audio_providers = ["mlx_customvoice", "mlx_qwen3_tts", "qwen3_tts", "mlx"]
    enforce_audio_freshness = True

    defaults_cfg = _load_yaml_dict(DEFAULTS)
    qa_video_cfg = ((defaults_cfg.get("qa") or {}).get("video") or {})
    enforce_model_source = bool(qa_video_cfg.get("enforce_model_tts_source", enforce_model_source))
    allowed_audio_providers = [str(x) for x in qa_video_cfg.get("allowed_audio_providers", allowed_audio_providers)]
    enforce_audio_freshness = bool(qa_video_cfg.get("enforce_audio_freshness", enforce_audio_freshness))

    run_cfg = _load_yaml_dict(run_dir / "run.yaml")
    qa_video_cfg = ((run_cfg.get("qa") or {}).get("video") or {})
    if "enforce_model_tts_source" in qa_video_cfg:
        enforce_model_source = bool(qa_video_cfg.get("enforce_model_tts_source", enforce_model_source))
    if "allowed_audio_providers" in qa_video_cfg:
        allowed_audio_providers = [str(x) for x in qa_video_cfg.get("allowed_audio_providers", allowed_audio_providers)]
    if "enforce_audio_freshness" in qa_video_cfg:
        enforce_audio_freshness = bool(qa_video_cfg.get("enforce_audio_freshness", enforce_audio_freshness))
    return enforce_model_source, allowed_audio_providers, enforce_audio_freshness


def _check_audio_source_and_freshness(run_dir: Path) -> tuple[dict[str, Any], list[str], list[str]]:
    metrics: dict[str, Any] = {}
    blocking: list[str] = []
    warnings: list[str] = []
    enforce_model_source, allowed_audio_providers, enforce_audio_freshness = _audio_source_gate_settings(run_dir)
    metrics["audio_enforce_model_tts_source"] = enforce_model_source
    metrics["audio_allowed_providers"] = allowed_audio_providers
    metrics["audio_enforce_freshness"] = enforce_audio_freshness

    vm_path = run_dir / "video" / "video_manifest.json"
    provider = None
    if vm_path.exists():
        try:
            vm = load_json(vm_path)
            provider = vm.get("audio_provider") or ((vm.get("audio") or {}).get("audio_provider"))
            metrics["audio_provider"] = provider
            metrics["audio_pipeline"] = vm.get("audio_pipeline") or ((vm.get("audio") or {}).get("audio_pipeline"))
            metrics["audio_generated_at"] = vm.get("audio_generated_at") or ((vm.get("audio") or {}).get("audio_generated_at"))
        except Exception as exc:
            warnings.append(f"audio source: failed to parse video_manifest ({exc})")
    else:
        warnings.append("audio source: video_manifest.json missing")

    if enforce_model_source:
        if not provider:
            blocking.append("audio source gate: missing audio_provider in video_manifest")
        elif str(provider) not in set(allowed_audio_providers):
            blocking.append(
                f"audio source gate: audio_provider='{provider}' not in allowed set {allowed_audio_providers}"
            )

    speaker_script = run_dir / "decks" / "speaker_script.md"
    mlx_auto_dir = run_dir / "video" / "audio" / "mlx_auto"
    mlx_wavs = sorted(mlx_auto_dir.glob("*.wav")) if mlx_auto_dir.exists() else []
    metrics["mlx_audio_segment_count"] = len(mlx_wavs)
    if speaker_script.exists():
        script_mtime = speaker_script.stat().st_mtime
        metrics["speaker_script_mtime_epoch"] = round(script_mtime, 3)
    else:
        script_mtime = None
        warnings.append("audio freshness: speaker_script.md missing")

    newest_mlx = max((p.stat().st_mtime for p in mlx_wavs), default=None)
    if newest_mlx is not None:
        metrics["newest_mlx_audio_mtime_epoch"] = round(newest_mlx, 3)

    if enforce_audio_freshness:
        if script_mtime is not None and newest_mlx is None:
            blocking.append("audio freshness gate: no mlx_auto wav found for current speaker script")
        elif script_mtime is not None and newest_mlx is not None and newest_mlx < script_mtime:
            blocking.append("audio freshness gate: mlx audio older than speaker_script.md")
    return metrics, blocking, warnings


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


def get_allowed_render_profiles(run_dir: Path) -> list[str]:
    allowed = ["deck_pages"]
    if DEFAULTS.exists():
        cfg = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8")) or {}
        allowed = (
            (((cfg.get("qa") or {}).get("video") or {}).get("strict_allowed_render_source_profiles"))
            or allowed
        )
    run_cfg = run_dir / "run.yaml"
    if run_cfg.exists():
        cfg = yaml.safe_load(run_cfg.read_text(encoding="utf-8")) or {}
        allowed = (
            (((cfg.get("qa") or {}).get("video") or {}).get("strict_allowed_render_source_profiles"))
            or allowed
        )
    return [str(x) for x in allowed]


def get_asset_provider(run_dir: Path) -> str:
    return str(resolve_asset_provider_settings(run_dir, defaults_path=DEFAULTS)["provider"])


def _load_yaml_dict(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _expected_renderer(run_dir: Path) -> str:
    renderer = "compose"
    defaults_cfg = _load_yaml_dict(DEFAULTS)
    renderer = str(((defaults_cfg.get("video") or {}).get("renderer")) or renderer)
    run_cfg = _load_yaml_dict(run_dir / "run.yaml")
    renderer = str(((run_cfg.get("video") or {}).get("renderer")) or renderer)
    renderer = renderer.strip().lower()
    return renderer if renderer in {"compose", "hyperframes"} else "compose"


def _actual_renderer(run_dir: Path) -> str | None:
    vm_path = run_dir / "video" / "video_manifest.json"
    if not vm_path.exists():
        return None
    try:
        data = load_json(vm_path)
    except Exception:
        return None
    value = str(data.get("renderer", "") or "").strip().lower()
    return value or None


def _sample_frame_luma(video_path: Path) -> list[float]:
    if not video_path.exists():
        return []
    dur = ffprobe_duration(video_path)
    if dur <= 0:
        return []
    points = [min(5.0, max(0.0, dur * 0.1)), dur * 0.5, max(0.0, dur - min(5.0, dur * 0.1))]
    samples: list[float] = []
    for sec in points:
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{sec:.3f}",
            "-i",
            str(video_path),
            "-vf",
            "scale=32:32,format=gray",
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-",
        ]
        cp_bin = subprocess.run(cmd, capture_output=True)
        if cp_bin.returncode != 0:
            continue
        raw = cp_bin.stdout
        if not raw:
            continue
        mean = sum(raw) / len(raw)
        samples.append(round(float(mean), 3))
    return samples


def _check_audio_padding_issues(run_dir: Path) -> dict[str, Any]:
    """Check if audio segments have been padded with silence (causing discontinuity)."""
    result = {
        "has_padding": False,
        "padded_segments": 0,
        "total_segments": 0,
        "total_padded_sec": 0.0,
    }
    
    audio_dir = run_dir / "video" / "audio"
    seg_files = sorted(audio_dir.glob("segment_*_000.wav"))
    result["total_segments"] = len(seg_files)
    
    for seg in seg_files:
        # Backup files from pad-tts have .wav.bak extension
        bak = seg.parent / (seg.name + ".bak")
        if bak.exists():
            # Has backup, meaning it was padded
            try:
                cp = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=noprint_wrappers=1", str(seg)],
                    capture_output=True, text=True
                )
                if cp.returncode == 0:
                    output = cp.stdout.strip()
                    if '=' in output:
                        output = output.split('=')[1]
                    cur_dur = float(output)
                else:
                    continue
                    
                cp = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=noprint_wrappers=1", str(bak)],
                    capture_output=True, text=True
                )
                if cp.returncode == 0:
                    output = cp.stdout.strip()
                    if '=' in output:
                        output = output.split('=')[1]
                    orig_dur = float(output)
                else:
                    continue
                
                padded_sec = cur_dur - orig_dur
                if padded_sec > 0.1:  # More than 0.1s padding
                    result["padded_segments"] += 1
                    result["total_padded_sec"] += padded_sec
            except (ValueError, subprocess.SubprocessError):
                continue
    
    result["has_padding"] = result["padded_segments"] > 0
    return result


def _check_one_video_file(
    video_path: Path,
    captions: Path | None,
    storyboard: Path,
    metrics: dict[str, Any],
    label: str,
    expected_wh: tuple[int, int] | None,
    qc_profile: str,
) -> tuple[list[str], list[str]]:
    """Returns (blocking_issues, warnings) for this profile (no prefix)."""
    loc_b: list[str] = []
    loc_w: list[str] = []
    if not video_path.exists():
        loc_b.append(f"file missing: {video_path.as_posix()}")
        return loc_b, loc_w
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
        loc_b.append("video not decodable")
        return loc_b, loc_w
    data = json.loads(cp.stdout)
    streams = data.get("streams", [])
    if not any(s.get("codec_type") == "video" for s in streams):
        loc_b.append("missing video stream")
    if not any(s.get("codec_type") == "audio" for s in streams):
        loc_b.append("missing audio stream")
    vf = next((s for s in streams if s.get("codec_type") == "video"), {})
    fmt = data.get("format", {})
    duration = float(fmt.get("duration", "0") or 0)
    size_mb = (int(fmt.get("size", "0") or 0)) / (1024 * 1024)
    w, h = int(vf.get("width", 0) or 0), int(vf.get("height", 0) or 0)
    metrics[f"{label}_duration_sec"] = round(duration, 3)
    metrics[f"{label}_resolution"] = f"{w}x{h}"
    metrics[f"{label}_file_size_mb"] = round(size_mb, 2)
    if qc_profile == "strict" and expected_wh and w and h:
        ew, eh = expected_wh
        if (w, h) != (ew, eh):
            loc_b.append(f"resolution {w}x{h} != expected {ew}x{eh} (strict)")
    elif expected_wh and w and h:
        ew, eh = expected_wh
        if (w, h) != (ew, eh):
            loc_w.append(f"resolution {w}x{h} != configured {ew}x{eh}")
    if storyboard.exists() and duration > 0:
        sb = load_json(storyboard)
        target = float(sb.get("target_duration_sec", 0) or 0)
        if target > 0:
            drift = abs(duration - target) / target
            metrics[f"{label}_target_duration_drift_ratio"] = round(drift, 4)
            if drift > 0.10:
                loc_w.append(f"duration drift > 10% (target={target}s)")
    if captions and captions.exists():
        lines = captions.read_text(encoding="utf-8", errors="ignore").splitlines()
        cues = sum(1 for l in lines if l.strip().isdigit())
        metrics[f"{label}_subtitle_lines"] = cues
        if qc_profile == "strict" and cues < 1:
            loc_b.append("captions file has no cues (strict)")
    else:
        loc_w.append("captions sidecar missing")
        metrics[f"{label}_subtitle_lines"] = 0
        if qc_profile == "strict":
            loc_b.append("captions sidecar missing (strict)")
    return loc_b, loc_w


def _parse_resolution(res: str | None) -> tuple[int, int] | None:
    if not res or "x" not in str(res):
        return None
    try:
        a, b = str(res).lower().split("x", 1)
        return int(a.strip()), int(b.strip())
    except Exception:
        return None


def _ref_to_num(slide_ref: Any) -> int | None:
    if slide_ref is None:
        return None
    m = re.search(r"(\d+)$", str(slide_ref).strip())
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def _data_report_manifest_chart_slide_ids(run_dir: Path) -> list[str]:
    """slide_id values in assets/data_report/asset_manifest.json that declare a non-empty chart path."""
    dm = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if not dm.is_file():
        return []
    try:
        dj = load_json(dm)
    except Exception:
        return []
    slides = dj.get("slides")
    if not isinstance(slides, list):
        return []
    out: list[str] = []
    for r in slides:
        if not isinstance(r, dict) or not str(r.get("chart", "")).strip():
            continue
        sid = str(r.get("slide_id", "")).strip()
        if sid:
            out.append(sid)
    return out


def evaluate_visual_consistency(run_dir: Path, qc_profile: str) -> tuple[dict[str, Any], list[str], list[str]]:
    storyboard_path = run_dir / "storyboards" / "storyboard.json"
    am_path = run_dir / "assets" / "asset_manifest.json"
    scene_map_path = run_dir / "video" / "scene_asset_map.json"
    warnings: list[str] = []
    blocking: list[str] = []
    report: dict[str, Any] = {
        "stage": "F_visual",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "scene_count": 0,
        "mapped_count": 0,
        "missing_count": 0,
        "mapping_coverage_ratio": 0.0,
        "issues": [],
    }
    if not storyboard_path.exists():
        warnings.append("visual consistency skipped: storyboard missing")
        report["issues"].append("storyboard missing")
        return report, blocking, warnings

    provider_info = resolve_asset_provider_settings(run_dir, defaults_path=DEFAULTS)
    asset_provider = str(provider_info["provider"])

    sb = load_json(storyboard_path)
    scenes = sb.get("scenes", []) or []

    if asset_provider == "hyperframes_html_only":
        total = len(scenes)
        comp_path = run_dir / "video" / "hyperframes" / "composition_manifest.json"
        embeds: list[dict[str, Any]] = []
        dr_manifest_slides = 0
        if comp_path.is_file():
            try:
                comp = load_json(comp_path)
                raw = comp.get("data_report_chart_embeds") or []
                embeds = raw if isinstance(raw, list) else []
                dr_manifest_slides = int(comp.get("data_report_manifest_slides", 0) or 0)
            except Exception as exc:
                warnings.append(f"composition_manifest parse skipped ({exc})")
        by_ref_embed: dict[str, dict[str, Any]] = {}
        for e in embeds:
            if not isinstance(e, dict):
                continue
            sr = str(e.get("slide_ref", "")).strip()
            if sr:
                by_ref_embed[sr] = e
        scene_rows: list[dict[str, Any]] = []
        for idx, s in enumerate(scenes, start=1):
            ref = str(s.get("slide_ref", "")).strip()
            row: dict[str, Any] = {
                "scene_id": s.get("scene_id", f"SC{idx:02d}"),
                "slide_ref": ref,
                "status": "ok_html",
                "render_source_profile": "hyperframes_html_only",
                "matched_by": "html_composition",
            }
            em = by_ref_embed.get(ref)
            if em:
                row["data_report_chart"] = True
                row["data_report_hyperframes_asset"] = em.get("hyperframes_asset")
                row["data_report_source_chart"] = em.get("source_chart")
            scene_rows.append(row)
        report.update(
            {
                "asset_provider": asset_provider,
                "asset_provider_source": provider_info["source"],
                "asset_provider_conflict": bool(provider_info["conflict"]),
                "scene_count": total,
                "mapped_count": total,
                "missing_count": 0,
                "mapping_coverage_ratio": 1.0 if total else 0.0,
                "scene_rows": scene_rows,
                "required_render_source_profiles": sorted(set(get_allowed_render_profiles(run_dir))),
                "data_report_chart_embeds": embeds,
                "data_report_manifest_slides_resolved": dr_manifest_slides,
            }
        )
        run_cfg = _load_yaml_dict(run_dir / "run.yaml")
        prp = str(run_cfg.get("product_run_profile") or "").strip().lower()
        chart_manifest_ids = _data_report_manifest_chart_slide_ids(run_dir)
        embedded_refs = {str(e.get("slide_ref", "")).strip() for e in embeds if isinstance(e, dict)}
        embedded_refs.discard("")
        if prp == "data_report_interpretation" and chart_manifest_ids:
            if not embeds:
                warnings.append(
                    "data_report: asset_manifest lists chart path(s) but composition has no "
                    "data_report_chart_embeds (run tools/video/hyperframes/build_composition.py after charts exist)."
                )
            missing = sorted(set(chart_manifest_ids) - embedded_refs)
            if missing:
                warnings.append(
                    "data_report: manifest chart slide(s) not embedded in HyperFrames (no matching storyboard "
                    f"slide_ref or stale composition): {', '.join(missing[:16])}"
                    + (" ..." if len(missing) > 16 else "")
                )
        if scene_map_path.exists():
            try:
                sm = load_json(scene_map_path)
                report["scene_asset_map_present"] = True
                report["scene_asset_map_rows"] = len(sm.get("rows", []) or [])
            except Exception as exc:
                warnings.append(f"scene_asset_map parse skipped: {exc}")
        else:
            msg = "scene_asset_map.json missing"
            report["issues"].append(msg)
            if qc_profile == "strict":
                blocking.append(msg)
            else:
                warnings.append(msg)

        return report, blocking, warnings

    if not am_path.exists():
        msg = "visual consistency: asset_manifest missing"
        report["issues"].append(msg)
        if qc_profile == "strict":
            blocking.append(msg)
        else:
            warnings.append(msg)
        return report, blocking, warnings

    am = load_json(am_path)
    assets = am.get("assets", []) or []
    by_id = {str(a.get("slide_id", "")).strip(): a for a in assets if str(a.get("slide_id", "")).strip()}
    by_num = {int(a.get("slide_number")): a for a in assets if isinstance(a.get("slide_number"), int)}
    scene_rows: list[dict[str, Any]] = []
    mapped = 0

    for idx, s in enumerate(scenes, start=1):
        ref = str(s.get("slide_ref", "")).strip()
        asset = by_id.get(ref)
        matched_by = "slide_id"
        if asset is None:
            n = _ref_to_num(ref)
            if n is not None:
                asset = by_num.get(n)
                matched_by = "slide_number"
        if asset is None:
            scene_rows.append({"scene_id": s.get("scene_id", f"SC{idx:02d}"), "slide_ref": ref, "status": "missing"})
            continue
        mapped += 1
        rmethod = str(asset.get("retrieval_method", ""))
        rs_profile = str(asset.get("render_source_profile", am.get("render_source_profile", ""))).strip()
        row = {
            "scene_id": s.get("scene_id", f"SC{idx:02d}"),
            "slide_ref": ref,
            "status": "ok",
            "asset_id": asset.get("asset_id"),
            "asset_path": asset.get("path"),
            "retrieval_method": rmethod,
            "render_source_profile": rs_profile or None,
            "matched_by": matched_by,
        }
        if s.get("scene_type") in {"diagram", "data_viz", "product_mock"} and rmethod in {"placeholder", "placeholder_color"}:
            row["warn"] = "semantic weak asset for structured scene_type"
        scene_rows.append(row)

    total = len(scenes)
    miss = total - mapped
    strict_allowed = set(get_allowed_render_profiles(run_dir))
    report.update(
        {
            "asset_provider": asset_provider,
            "asset_provider_source": provider_info["source"],
            "asset_provider_conflict": bool(provider_info["conflict"]),
            "scene_count": total,
            "mapped_count": mapped,
            "missing_count": miss,
            "mapping_coverage_ratio": round(mapped / total, 4) if total else 0.0,
            "scene_rows": scene_rows,
            "required_render_source_profiles": sorted(strict_allowed),
        }
    )
    if miss > 0:
        msg = f"visual consistency: {miss} scene(s) missing mapped asset"
        report["issues"].append(msg)
        blocking.append(msg)

    if scene_map_path.exists():
        try:
            sm = load_json(scene_map_path)
            report["scene_asset_map_present"] = True
            report["scene_asset_map_rows"] = len(sm.get("rows", []) or [])
        except Exception as exc:
            warnings.append(f"scene_asset_map parse skipped: {exc}")
    else:
        msg = "scene_asset_map.json missing"
        report["issues"].append(msg)
        if qc_profile == "strict":
            blocking.append(msg)
        else:
            warnings.append(msg)

    if qc_profile == "strict":
        bad = [
            r
            for r in scene_rows
            if r.get("status") == "ok" and r.get("render_source_profile") not in strict_allowed
        ]
        if bad:
            msg = f"strict: {len(bad)} scene(s) use non-approved render_source_profile"
            report["issues"].append(msg)
            blocking.append(msg)
    else:
        no_prof = [r for r in scene_rows if r.get("status") == "ok" and not r.get("render_source_profile")]
        if no_prof:
            warnings.append(f"visual consistency: {len(no_prof)} mapped assets missing render_source_profile")
    if provider_info["conflict"]:
        warnings.append(
            "asset provider config conflict: video.asset_provider overrides legacy render.asset_provider"
        )

    return report, blocking, warnings


def qa_video(run_dir: Path, profile: str) -> tuple[dict[str, Any], dict[str, Any]]:
    video_cfg = load_merged_video_dict(run_dir)
    specs = resolve_active_profiles(video_cfg)
    spec_by_id = {str(s["id"]): s for s in specs}
    expected = expected_output_videos(run_dir)
    storyboard = run_dir / "storyboards" / "storyboard.json"
    audio_dir = run_dir / "video" / "audio"

    blocking: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {}
    outputs_detail: dict[str, Any] = {}
    failed_profiles: list[str] = []

    caption_by_profile = {
        "pc": run_dir / "video" / "captions.srt",
        "mobile": run_dir / "video" / "captions_mobile.srt",
    }

    any_video = False
    for pid, vp in expected:
        cap = caption_by_profile.get(pid)
        if vp.exists():
            any_video = True
        exp_wh = _parse_resolution(spec_by_id.get(pid, {}).get("resolution"))
        loc_b, loc_w = _check_one_video_file(vp, cap, storyboard, metrics, pid, exp_wh, profile)
        for x in loc_b:
            blocking.append(f"{pid}: {x}")
        for x in loc_w:
            warnings.append(f"{pid}: {x}")
        if loc_b:
            failed_profiles.append(pid)
        try:
            rel_disp = vp.relative_to(run_dir).as_posix()
        except ValueError:
            rel_disp = str(vp)
        outputs_detail[pid] = {"path": rel_disp, "exists": vp.exists(), "passed": len(loc_b) == 0}

    if not any_video:
        blocking.append("no expected video outputs found on disk")
        failed_profiles = [pid for pid, _ in expected]

    b_dual, w_dual, fp_dual = check_strict_both_mobile_assets(
        run_dir,
        qc_profile=profile,
        output_mode=str(video_cfg.get("output_mode", "")),
        storyboard_path=storyboard,
        stage="F",
    )
    blocking.extend(b_dual)
    warnings.extend(w_dual)
    for pid in fp_dual:
        if pid not in failed_profiles:
            failed_profiles.append(pid)

    visual_report, b_visual, w_visual = evaluate_visual_consistency(run_dir, profile)
    blocking.extend(b_visual)
    warnings.extend(w_visual)
    save_json(run_dir / "qc" / "F_visual_consistency_report.json", visual_report)
    metrics["visual_mapping_coverage_ratio"] = visual_report.get("mapping_coverage_ratio", 0.0)
    metrics["visual_missing_scene_count"] = visual_report.get("missing_count", 0)
    
    # 检查音频填充问题（检测是否使用了 pad-tts 导致不连贯）
    audio_check = _check_audio_padding_issues(run_dir)
    if audio_check["has_padding"]:
        # padding_ratio = 填充时长 / (填充后总时长 - 填充时长) = 填充占比
        content_sec = max(1.0, metrics.get("duration_sec", 1.0) - audio_check["total_padded_sec"])
        padding_ratio = audio_check["total_padded_sec"] / max(1.0, content_sec + audio_check["total_padded_sec"])
        msg = (
            f"音频有 {audio_check['padded_segments']}/{audio_check['total_segments']} "
            f"段被填充了静音（+{audio_check['total_padded_sec']:.1f}秒，占总时长 {padding_ratio:.1%}），可能导致口播不连贯。"
            f"如需连贯口播，使用 'python tools/audio/prepare_compose_audio.py --run-dir <run> concat'"
        )
        # strict/standard 模式下，padding 超过 20% 时长视为 blocking 问题
        if profile in {"strict", "standard"} and padding_ratio > 0.20:
            blocking.append(msg)
        else:
            warnings.append(msg)

    # Legacy single-file metrics for tooling (primary = pc or first)
    if outputs_detail.get("pc", {}).get("exists"):
        primary_id = "pc"
    elif outputs_detail:
        primary_id = next(iter(outputs_detail))
    else:
        primary_id = "pc"
    if f"{primary_id}_duration_sec" in metrics:
        metrics["duration_sec"] = metrics[f"{primary_id}_duration_sec"]
    if f"{primary_id}_resolution" in metrics:
        metrics["resolution"] = metrics[f"{primary_id}_resolution"]
    if f"{primary_id}_file_size_mb" in metrics:
        metrics["file_size_mb"] = metrics[f"{primary_id}_file_size_mb"]
    cap_primary = run_dir / "video" / "captions.srt"
    if cap_primary.exists():
        lines = cap_primary.read_text(encoding="utf-8", errors="ignore").splitlines()
        metrics["subtitle_lines"] = sum(1 for l in lines if l.strip().isdigit())
    elif f"{primary_id}_subtitle_lines" in metrics:
        metrics["subtitle_lines"] = metrics.get(f"{primary_id}_subtitle_lines", 0)

    # target duration drift (aggregate on primary)
    if storyboard.exists() and "duration_sec" in metrics:
        sb = load_json(storyboard)
        target = float(sb.get("target_duration_sec", 0) or 0)
        if target > 0 and "duration_sec" in metrics:
            drift = abs(metrics["duration_sec"] - target) / target
            metrics["target_duration_drift_ratio"] = round(drift, 4)
            if drift > 0.10:
                warnings.append(f"duration drift > 10% (target={target}s)")

    primary_video_path = next((vp for pid, vp in expected if pid == "pc"), expected[0][1] if expected else (run_dir / "video" / "final_output.mp4"))
    luma_samples = _sample_frame_luma(primary_video_path)
    if luma_samples:
        metrics["frame_luma_samples"] = luma_samples
        if all(v < 8.0 for v in luma_samples):
            warnings.append("publishability: frames appear near-black")
    else:
        warnings.append("publishability: frame luma sampling unavailable")

    min_mean_volume_db, enforce_non_silent_audio = _audio_gate_settings(run_dir)
    measured_mean_db = _extract_mean_volume_db(primary_video_path) if primary_video_path.exists() else None
    metrics["audio_mean_volume_db"] = measured_mean_db
    metrics["audio_min_mean_volume_db"] = min_mean_volume_db
    metrics["audio_enforce_non_silent"] = enforce_non_silent_audio
    if measured_mean_db is None:
        warnings.append("publishability: audio mean volume unavailable")
    elif measured_mean_db <= min_mean_volume_db:
        msg = (
            f"publishability: audio appears silent "
            f"(mean_volume={measured_mean_db:.1f}dB <= {min_mean_volume_db:.1f}dB)"
        )
        if enforce_non_silent_audio:
            blocking.append(msg)
        else:
            warnings.append(msg)

    audio_src_metrics, audio_src_blocking, audio_src_warnings = _check_audio_source_and_freshness(run_dir)
    metrics.update(audio_src_metrics)
    blocking.extend(audio_src_blocking)
    warnings.extend(audio_src_warnings)

    expected_renderer = _expected_renderer(run_dir)
    actual_renderer = _actual_renderer(run_dir)
    metrics["expected_renderer"] = expected_renderer
    metrics["actual_renderer"] = actual_renderer
    renderer_mismatch = bool(actual_renderer) and actual_renderer != expected_renderer
    if renderer_mismatch:
        warnings.append(f"publishability: renderer mismatch (expected={expected_renderer}, actual={actual_renderer})")

    # Audio QC
    outliers = []
    thresholds = {"min_ratio": 0.5, "max_ratio": 1.6}
    slots = parse_scene_slots_from_storyboard(storyboard) if storyboard.exists() else []
    slot_map = {idx: dur for idx, dur in slots}
    segments = sorted(audio_dir.glob("segment_*_000.wav")) if audio_dir.exists() else []
    for seg in segments:
        # segment_02_000.wav -> 2
        parts = seg.stem.split("_")
        idx = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else None
        if idx is None or idx not in slot_map:
            continue
        wav_dur = ffprobe_duration(seg)
        slot_dur = slot_map[idx]
        if slot_dur <= 0:
            continue
        ratio = wav_dur / slot_dur
        if ratio < thresholds["min_ratio"] or ratio > thresholds["max_ratio"]:
            outliers.append(
                {
                    "idx": idx,
                    "ratio": round(ratio, 3),
                    "wav_duration_sec": round(wav_dur, 3),
                    "srt_slot_sec": round(slot_dur, 3),
                    "status": "early_eos" if ratio < thresholds["min_ratio"] else "overlong_repeat",
                }
            )

    audio_report = {
        "stage": "F_audio",
        "passed": len(outliers) == 0,
        "total_segments": len(segments),
        "outlier_segments": outliers,
        "thresholds": thresholds,
        "auto_retry_count": 0,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }

    if len(outliers) > 10:
        blocking.append("audio qc outliers > 10 segments")
    elif len(outliers) > 0:
        warnings.append(f"audio qc outliers: {len(outliers)}")

    metrics["audio_outlier_count"] = len(outliers)
    passed_core = len(blocking) == 0
    has_missing_audio = any("missing audio stream" in msg for msg in blocking)
    has_black_screen = any("near-black" in msg for msg in warnings)
    publishability_issues: list[str] = []
    if has_missing_audio:
        publishability_issues.append("missing audio stream")
    if any("audio appears silent" in msg for msg in blocking + warnings):
        publishability_issues.append("audio appears silent")
    if has_black_screen:
        publishability_issues.append("frames appear near-black")
    if renderer_mismatch:
        publishability_issues.append("renderer mismatch")
    publishable = len(publishability_issues) == 0
    if publishable and len(warnings) == 0:
        delivery_risk = "low"
    elif publishable:
        delivery_risk = "medium"
    elif has_missing_audio or has_black_screen:
        delivery_risk = "high"
    else:
        delivery_risk = "medium"
    primary_issue = publishability_issues[0] if publishability_issues else (blocking[0] if blocking else (warnings[0] if warnings else "ok"))
    failed_profiles = list(dict.fromkeys(failed_profiles))
    report = {
        "stage": "F",
        "profile": profile,
        "passed": passed_core,
        "passed_all": passed_core,
        "output_mode": video_cfg.get("output_mode", "pc"),
        "outputs": outputs_detail,
        "visual_report": "qc/F_visual_consistency_report.json",
        "failed_profiles": failed_profiles,
        "blocking_issues": blocking,
        "warnings": warnings,
        "publishable": publishable,
        "delivery_risk_level": delivery_risk,
        "primary_issue": primary_issue,
        "metrics": metrics,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    return report, audio_report


def main() -> int:
    p = argparse.ArgumentParser(description="QA video checker")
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
    report, audio_report = qa_video(run_dir, profile)
    save_json(run_dir / "qc" / "F_report.json", report)
    save_json(run_dir / "qc" / "audio_qc_report.json", audio_report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(audio_report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

