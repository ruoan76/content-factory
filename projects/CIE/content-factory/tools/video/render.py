#!/usr/bin/env python3
"""Unified F-stage renderer dispatcher with fallback state tracking."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULTS_PATH = REPO_ROOT / "config" / "defaults.yaml"
BRAND_VISUAL_PATH = REPO_ROOT / "config" / "brand_visual_system.yaml"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def detect_run_dir(run_id: str | None, run_dir: str | None) -> Path:
    if run_dir:
        return Path(run_dir).resolve()
    if run_id:
        return (REPO_ROOT / "runs" / run_id).resolve()
    env_run = (Path.cwd() / "runs")
    if env_run.exists():
        latest = sorted((d for d in env_run.iterdir() if d.is_dir()), key=lambda p: p.stat().st_mtime, reverse=True)
        if latest:
            return latest[0].resolve()
    raise FileNotFoundError("Cannot determine run dir, provide --run-id or --run-dir")


def resolve_renderer(run_dir: Path, cli_renderer: str | None) -> str:
    if cli_renderer:
        return cli_renderer
    run_cfg = _load_yaml(run_dir / "run.yaml")
    from_run = ((run_cfg.get("video") or {}).get("renderer") if isinstance(run_cfg.get("video"), dict) else None)
    if isinstance(from_run, str) and from_run:
        return from_run
    defaults = _load_yaml(DEFAULTS_PATH)
    from_defaults = ((defaults.get("video") or {}).get("renderer") if isinstance(defaults.get("video"), dict) else None)
    if isinstance(from_defaults, str) and from_defaults:
        return from_defaults
    return "compose"


def _load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _resolve_render_policy(run_dir: Path) -> str:
    policy = "safe_delivery"
    defaults = _load_yaml(DEFAULTS_PATH)
    policy = str(((defaults.get("video") or {}).get("render_policy")) or policy)
    run_cfg = _load_yaml(run_dir / "run.yaml")
    policy = str(((run_cfg.get("video") or {}).get("render_policy")) or policy)
    policy = policy.strip().lower()
    return policy if policy in {"safe_delivery", "visual_quality", "cost_saver"} else "safe_delivery"


def _resolve_brand_preset(run_dir: Path, cli_brand_preset: str | None) -> str | None:
    if isinstance(cli_brand_preset, str) and cli_brand_preset.strip():
        return cli_brand_preset.strip()
    run_cfg = _load_yaml(run_dir / "run.yaml")
    from_run = ((run_cfg.get("brand") or {}).get("preset") if isinstance(run_cfg.get("brand"), dict) else None)
    if isinstance(from_run, str) and from_run.strip():
        return from_run.strip()
    brand_cfg = _load_yaml(BRAND_VISUAL_PATH)
    from_brand = ((brand_cfg.get("brand") or {}).get("default_preset") if isinstance(brand_cfg.get("brand"), dict) else None)
    if isinstance(from_brand, str) and from_brand.strip():
        return from_brand.strip()
    return None


def update_runtime_state(run_dir: Path, renderer: str, ok: bool, reason: str, fallback_applied: bool) -> dict[str, Any]:
    state_path = run_dir / "state.json"
    state = _load_state(state_path)
    video = state.setdefault("video", {})
    rr = video.setdefault("renderer_runtime", {})
    prev_renderer = rr.get("current")
    fail_count = int(rr.get("fail_count", 0)) if isinstance(rr.get("fail_count", 0), int) else 0
    if prev_renderer != renderer:
        fail_count = 0
    fail_count = 0 if ok else fail_count + 1
    rr.update(
        {
            "current": renderer,
            "fail_count": fail_count,
            "last_reason": reason,
            "fallback_applied": bool(fallback_applied),
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
    )
    _write_state(state_path, state)
    return rr


def _compute_delivery_fields(
    requested_renderer: str,
    selected_renderer: str,
    ok: bool,
    fallback_applied: bool,
    rescue_applied: bool,
    payload: dict[str, Any],
    policy_selected: str,
) -> dict[str, Any]:
    chain: list[str] = [requested_renderer]
    if rescue_applied:
        chain.append("hyperframes_salvage")
    elif fallback_applied and selected_renderer != requested_renderer:
        chain.append(selected_renderer)
    if isinstance(payload, dict) and "reused existing final_output.mp4" in str(payload.get("note", "")):
        chain.append("existing_output")

    if not ok:
        status = "blocked"
        risk = "high"
        need_human = True
    elif rescue_applied or fallback_applied:
        status = "needs_review"
        risk = "medium"
        need_human = True
    else:
        status = "ready_to_publish"
        risk = "low"
        need_human = False

    return {
        "delivery_status": status,
        "delivery_risk_level": risk,
        "human_action_required": need_human,
        "fallback_chain": chain,
        "policy_selected": policy_selected,
    }


def _sync_f_video_artifact_from_manifest(run_dir: Path, state: dict[str, Any], manifest: dict[str, Any], now: str) -> None:
    """Keep state.json artifacts in sync with video_manifest (compose does this; HyperFrames-only path did not)."""
    pc = (manifest.get("outputs") or {}).get("pc")
    if not isinstance(pc, dict) or not pc.get("path"):
        return
    out_path = str(pc["path"])
    dur_raw = pc.get("duration_sec")
    if dur_raw is None:
        return
    sub = str(pc.get("subtitle_strategy") or "burn_srt")
    subtitle_embedded = sub in {"burn_srt", "soft_subtitle"}
    f_artifact: dict[str, Any] = {
        "video_manifest_json": "video/video_manifest.json",
        "scene_asset_map_json": "video/scene_asset_map.json",
        "final_output_mp4": out_path,
        "duration_sec": int(round(float(dur_raw))),
        "resolution": str(pc.get("resolution") or "1920x1080"),
        "file_size_mb": float(pc.get("size_mb") or 0),
        "subtitle_embedded": subtitle_embedded,
        "subtitle_embedded_type": sub,
        "output_mode": str(manifest.get("output_mode") or "pc"),
        "outputs": {
            "pc": {
                "final_output_mp4": out_path,
                "resolution": pc.get("resolution"),
                "duration_sec": pc.get("duration_sec"),
            }
        },
        "completed_at": str(manifest.get("updated_at") or now),
        "captions_srt": str(pc.get("captions_file") or "video/captions.srt"),
    }
    art = state.setdefault("artifacts", {})
    f_slot = art.get("F")
    if isinstance(f_slot, dict):
        f_slot.update(f_artifact)
    else:
        art["F_video"] = f_artifact
    ih = manifest.get("input_hash")
    if isinstance(ih, str) and ih.strip():
        state.setdefault("last_successful_hashes", {})["video_hash"] = ih.strip()


def _update_delivery_state_and_manifest(run_dir: Path, delivery: dict[str, Any]) -> None:
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    state_path = run_dir / "state.json"
    state = _load_state(state_path)
    video = state.setdefault("video", {})
    video["delivery_status"] = delivery["delivery_status"]
    video["delivery_risk_level"] = delivery["delivery_risk_level"]
    video["human_action_required"] = delivery["human_action_required"]
    video["fallback_chain"] = delivery["fallback_chain"]
    video["policy_selected"] = delivery["policy_selected"]
    video["delivery_updated_at"] = now

    manifest_path = run_dir / "video" / "video_manifest.json"
    manifest = _load_json_safe(manifest_path)
    if isinstance(manifest, dict) and manifest:
        try:
            from tools.video.compose import detect_audio_provenance, find_audio

            audio_meta = detect_audio_provenance(run_dir, find_audio(run_dir))
            manifest["audio_provider"] = audio_meta.get("audio_provider")
            manifest["audio_pipeline"] = audio_meta.get("audio_pipeline")
            manifest["audio_generated_at"] = audio_meta.get("audio_generated_at")
            manifest["audio"] = audio_meta
        except Exception:
            # Do not fail delivery state update when provenance enrichment is unavailable.
            pass
        manifest["delivery_status"] = delivery["delivery_status"]
        manifest["delivery_risk_level"] = delivery["delivery_risk_level"]
        manifest["human_action_required"] = delivery["human_action_required"]
        manifest["fallback_chain"] = delivery["fallback_chain"]
        manifest["policy_selected"] = delivery["policy_selected"]
        manifest["updated_at"] = now
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        _sync_f_video_artifact_from_manifest(run_dir, state, manifest, now)

    _write_state(state_path, state)


def _compose_backend(run_dir: Path, force: bool, keep_temp: bool) -> tuple[bool, dict[str, Any], str]:
    from tools.video.compose import compose

    # 防止 compose 末尾 run_external_video_gate 再次执行 qa_gate --stage F → 无限嵌套 render。
    prev = os.environ.get("CONTENT_FACTORY_SKIP_NESTED_F_GATE")
    os.environ["CONTENT_FACTORY_SKIP_NESTED_F_GATE"] = "1"
    try:
        result = compose(run_dir, force=force, keep_temp=keep_temp)
        ok = result.get("status") in {"done", "no_op"}
        return ok, result, "" if ok else f"compose status={result.get('status')}"
    except Exception as exc:
        return False, {}, f"compose exception: {exc}"
    finally:
        if prev is None:
            os.environ.pop("CONTENT_FACTORY_SKIP_NESTED_F_GATE", None)
        else:
            os.environ["CONTENT_FACTORY_SKIP_NESTED_F_GATE"] = prev


def _existing_output_fallback(run_dir: Path) -> tuple[bool, dict[str, Any], str]:
    out = run_dir / "video" / "final_output.mp4"
    if out.exists():
        return True, {"status": "no_op", "output": str(out), "note": "reused existing final_output.mp4"}, ""
    return False, {}, "existing output missing"


def _hyperframes_salvage_fallback(run_dir: Path) -> tuple[bool, dict[str, Any], str]:
    """Try to salvage a usable final output from HyperFrames intermediate video."""
    tmp_video = run_dir / "video" / "hyperframes" / "hyperframes_output.mp4"
    audio_full = run_dir / "video" / "audio" / "audio_full.wav"
    final_out = run_dir / "video" / "final_output.mp4"
    sync_cmd = [
        sys.executable,
        str(REPO_ROOT / "tools" / "video" / "hyperframes" / "sync_manifest.py"),
        "--run-dir",
        str(run_dir),
    ]
    dur = _ffprobe_duration(tmp_video)
    if not dur or dur <= 1.0:
        return False, {}, "salvage missing/invalid hyperframes_output.mp4"
    if not audio_full.exists():
        return False, {}, "salvage missing audio_full.wav"
    ok_audio, audio_err = _validate_audio_not_silent(run_dir, audio_full)
    if not ok_audio:
        return False, {}, audio_err
    ok_mux, mux_err = _mux_video_with_audio(tmp_video, audio_full, final_out)
    if not ok_mux:
        return False, {}, f"salvage mux failed: {mux_err}"
    cp = subprocess.run(sync_cmd, capture_output=True, text=True, timeout=120)
    if cp.returncode != 0:
        err = cp.stderr.strip() or cp.stdout.strip()
        return False, {}, f"salvage sync_manifest failed: {err}"
    payload = {
        "status": "done",
        "output": str(final_out),
        "note": "recovered final output from hyperframes intermediate video",
        "partial_video_sec": dur,
        "sync": cp.stdout.strip(),
    }
    return True, payload, ""


def _load_json_safe(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _resolve_audio_policy(run_dir: Path) -> tuple[float, bool]:
    min_db = -45.0
    allow_silent = False
    defaults = _load_yaml(DEFAULTS_PATH)
    qa_video = ((defaults.get("qa") or {}).get("video") or {})
    video_cfg = (defaults.get("video") or {})
    min_db = float(qa_video.get("min_mean_volume_db", min_db))
    allow_silent = bool(video_cfg.get("allow_silent_audio_fallback", allow_silent))
    run_cfg = _load_yaml(run_dir / "run.yaml")
    qa_video = ((run_cfg.get("qa") or {}).get("video") or {})
    video_cfg = (run_cfg.get("video") or {})
    if "min_mean_volume_db" in qa_video:
        min_db = float(qa_video.get("min_mean_volume_db", min_db))
    if "allow_silent_audio_fallback" in video_cfg:
        allow_silent = bool(video_cfg.get("allow_silent_audio_fallback", allow_silent))
    return min_db, allow_silent


def _extract_mean_volume_db(path: Path) -> float | None:
    if not path.exists():
        return None
    cp = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    import re

    m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", f"{cp.stdout}\n{cp.stderr}")
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def _validate_audio_not_silent(run_dir: Path, audio_path: Path) -> tuple[bool, str]:
    min_db, allow_silent = _resolve_audio_policy(run_dir)
    mean_db = _extract_mean_volume_db(audio_path)
    if mean_db is None:
        return True, ""
    if mean_db <= min_db and not allow_silent:
        return (
            False,
            f"silent audio blocked ({mean_db:.1f}dB <= {min_db:.1f}dB); set video.allow_silent_audio_fallback=true only for demo runs",
        )
    return True, ""


def _ffprobe_duration(path: Path) -> float | None:
    if not path.exists():
        return None
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if cp.returncode != 0:
            return None
        return float((cp.stdout or "").strip())
    except Exception:
        return None


def _mux_video_with_audio(video_in: Path, audio_in: Path, video_out: Path) -> tuple[bool, str]:
    if not video_in.exists():
        return False, "missing video input"
    if not audio_in.exists():
        return False, "missing audio input"
    tmp = video_out.with_suffix(".tmp_mux.mp4")
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_in),
        "-i",
        str(audio_in),
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-shortest",
        str(tmp),
    ]
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if cp.returncode != 0:
            return False, (cp.stderr or cp.stdout or "").strip()[:800]
        tmp.replace(video_out)
        return True, ""
    except Exception as exc:
        return False, f"mux exception: {exc}"


def _kill_hyperframes_render(run_dir: Path) -> None:
    """Best-effort cleanup if subprocess timeout leaves npx/node running."""
    run_dir = run_dir.resolve()
    patterns = [
        f"hyperframes render --output {run_dir}/video/hyperframes/hyperframes_output.mp4",
        f"npm exec hyperframes render --output {run_dir}/video/hyperframes/hyperframes_output.mp4",
    ]
    for pat in patterns:
        try:
            subprocess.run(["pkill", "-f", pat], capture_output=True, text=True, timeout=5)
        except Exception:
            pass


def _hyperframes_backend(
    _run_dir: Path, _force: bool, _keep_temp: bool, _brand_preset: str | None = None
) -> tuple[bool, dict[str, Any], str]:
    tools_dir = REPO_ROOT / "tools" / "video" / "hyperframes"
    build_cmd = [sys.executable, str(tools_dir / "build_composition.py"), "--run-dir", str(_run_dir)]
    resolved_brand_preset = _resolve_brand_preset(_run_dir, _brand_preset)
    if resolved_brand_preset:
        build_cmd.extend(["--brand-preset", resolved_brand_preset])
    render_cmd = [str(tools_dir / "render_hyperframes.sh"), "--run-dir", str(_run_dir)]
    if _force:
        render_cmd.append("--force")
    if _keep_temp:
        render_cmd.append("--keep-temp")
    sync_cmd = [sys.executable, str(tools_dir / "sync_manifest.py"), "--run-dir", str(_run_dir)]

    try:
        sb = _load_json_safe(_run_dir / "storyboards" / "storyboard.json")
        target_sec = float((sb.get("target_duration_sec", 180) if isinstance(sb, dict) else 180) or 180)
        # Adaptive timeout: HyperFrames frame capture scales with composition duration.
        # Previous cap (900s) was too low for 180s compositions on some machines.
        render_timeout_sec = int(min(7200, max(900, 300 + int(target_sec * 12))))
        default_quality = "draft" if target_sec >= 150 else "standard"
        default_workers = "auto"
        hf_env = {
            **os.environ,
            "CI": "1",
            "npm_config_yes": "true",
            "npm_config_update_notifier": "false",
            "HF_RENDER_QUALITY": os.environ.get("CONTENT_FACTORY_HF_RENDER_QUALITY", default_quality),
            "HF_RENDER_WORKERS": os.environ.get("CONTENT_FACTORY_HF_RENDER_WORKERS", default_workers),
            "HF_RENDER_FPS": os.environ.get("CONTENT_FACTORY_HF_RENDER_FPS", "30"),
            "HF_RENDER_GPU": os.environ.get("CONTENT_FACTORY_HF_RENDER_GPU", "0"),
        }
        cp1 = subprocess.run(build_cmd, capture_output=True, text=True, timeout=120)
        if cp1.returncode != 0:
            return False, {}, f"build_composition failed: {cp1.stderr.strip() or cp1.stdout.strip()}"
        try:
            cp2 = subprocess.run(
                render_cmd,
                capture_output=True,
                text=True,
                timeout=render_timeout_sec,
                env=hf_env,
            )
        except subprocess.TimeoutExpired:
            _kill_hyperframes_render(_run_dir)
            tmp_video = _run_dir / "video" / "hyperframes" / "hyperframes_output.mp4"
            audio_full = _run_dir / "video" / "audio" / "audio_full.wav"
            final_out = _run_dir / "video" / "final_output.mp4"
            dur = _ffprobe_duration(tmp_video)
            if dur and dur > 1.0 and audio_full.exists():
                ok_audio, audio_err = _validate_audio_not_silent(_run_dir, audio_full)
                if not ok_audio:
                    return False, {}, audio_err
                ok_mux, mux_err = _mux_video_with_audio(tmp_video, audio_full, final_out)
                if ok_mux:
                    cp3 = subprocess.run(sync_cmd, capture_output=True, text=True, timeout=120)
                    if cp3.returncode != 0:
                        return False, {}, f"sync_manifest failed after timeout mux: {cp3.stderr.strip() or cp3.stdout.strip()}"
                    payload = {
                        "status": "done",
                        "render_timeout_sec": render_timeout_sec,
                        "note": "hyperframes subprocess timeout; recovered partial render + mux audio",
                        "partial_video_sec": dur,
                        "build": cp1.stdout.strip(),
                        "render": "(timeout)",
                        "sync": cp3.stdout.strip(),
                        "output": str(final_out),
                    }
                    return True, payload, ""
            return False, {}, f"hyperframes render timed out after {render_timeout_sec}s"
        if cp2.returncode != 0:
            return False, {}, f"render_hyperframes failed: {cp2.stderr.strip() or cp2.stdout.strip()}"
        cp3 = subprocess.run(sync_cmd, capture_output=True, text=True, timeout=120)
        if cp3.returncode != 0:
            return False, {}, f"sync_manifest failed: {cp3.stderr.strip() or cp3.stdout.strip()}"
        payload: dict[str, Any] = {
            "status": "done",
            "render_timeout_sec": render_timeout_sec,
            "hf_render_quality": hf_env.get("HF_RENDER_QUALITY"),
            "hf_render_workers": hf_env.get("HF_RENDER_WORKERS"),
            "hf_render_gpu": hf_env.get("HF_RENDER_GPU"),
            "brand_preset": resolved_brand_preset,
            "build": cp1.stdout.strip(),
            "render": cp2.stdout.strip(),
            "sync": cp3.stdout.strip(),
            "output": str(_run_dir / "video" / "final_output.mp4"),
        }
        return True, payload, ""
    except Exception as exc:
        return False, {}, f"hyperframes exception: {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Unified video renderer dispatcher")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--run-dir", default=None)
    parser.add_argument("--renderer", choices=["compose", "hyperframes"], default=None)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--keep-temp", action="store_true")
    parser.add_argument("--allow-fallback", action="store_true", default=True)
    parser.add_argument("--brand-preset", default=None, help="Brand preset for hyperframes build")
    args = parser.parse_args()

    run_dir = detect_run_dir(args.run_id, args.run_dir)
    selected = resolve_renderer(run_dir, args.renderer)
    requested = selected
    policy_selected = _resolve_render_policy(run_dir)

    if selected == "compose":
        ok, payload, reason = _compose_backend(run_dir, args.force, args.keep_temp)
    else:
        ok, payload, reason = _hyperframes_backend(
            run_dir, args.force, args.keep_temp, _brand_preset=args.brand_preset
        )

    fallback_applied = False
    rescue_applied = False
    if (not ok) and selected == "hyperframes" and args.allow_fallback:
        fallback_applied = True
        ok_rescue, payload_rescue, reason_rescue = _hyperframes_salvage_fallback(run_dir)
        if ok_rescue:
            ok = True
            payload = payload_rescue
            rescue_applied = True
            reason = f"hyperframes failed: {reason}; rescue: ok"
        else:
            ok2, payload2, reason2 = _compose_backend(run_dir, args.force, args.keep_temp)
            ok = ok2
            payload = payload2 if ok2 else payload
            if not ok:
                ok3, payload3, reason3 = _existing_output_fallback(run_dir)
                ok = ok3
                if ok3:
                    payload = payload3
                reason2 = reason2 or reason3
            reason = (
                f"hyperframes failed: {reason}; rescue: {reason_rescue or 'failed'}; "
                f"fallback compose/existing: {reason2 or 'ok'}"
            )
            selected = "compose"

    runtime = update_runtime_state(run_dir, selected, ok, reason, fallback_applied)
    delivery = _compute_delivery_fields(
        requested_renderer=requested,
        selected_renderer=selected,
        ok=ok,
        fallback_applied=fallback_applied,
        rescue_applied=rescue_applied,
        payload=payload if isinstance(payload, dict) else {},
        policy_selected=policy_selected,
    )
    _update_delivery_state_and_manifest(run_dir, delivery)
    out = {
        "run_dir": str(run_dir),
        "renderer": selected,
        "ok": ok,
        "fallback_applied": fallback_applied,
        "rescue_applied": rescue_applied,
        **delivery,
        "renderer_runtime": runtime,
        "result": payload,
        "reason": reason,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
