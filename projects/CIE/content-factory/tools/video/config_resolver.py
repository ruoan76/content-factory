#!/usr/bin/env python3
"""Shared config resolution helpers for video pipeline settings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge_dict(out[k], v)
        else:
            out[k] = v
    return out


def resolve_asset_provider_settings(
    run_dir: Path,
    *,
    defaults_path: Path,
    allowed: set[str] | None = None,
) -> dict[str, Any]:
    valid = allowed or {"comfyui", "hyperframes_html_only"}
    defaults = load_yaml(defaults_path)
    run_cfg = load_yaml(run_dir / "run.yaml")
    merged = merge_dict(defaults, run_cfg)

    video_cfg = merged.get("video", {}) if isinstance(merged.get("video"), dict) else {}
    render_cfg = merged.get("render", {}) if isinstance(merged.get("render"), dict) else {}

    video_value = video_cfg.get("asset_provider")
    render_value = render_cfg.get("asset_provider")
    conflict = video_value is not None and render_value is not None and str(video_value).strip() != str(render_value).strip()

    source = "video.asset_provider" if video_value is not None else "render.asset_provider"
    provider_raw = video_value if video_value is not None else render_value
    provider = str(provider_raw or "comfyui").strip().lower()
    if provider not in valid:
        source = f"{source}:invalid" if source else "default"
        provider = "comfyui"

    return {
        "provider": provider,
        "source": source,
        "conflict": conflict,
        "video_asset_provider": None if video_value is None else str(video_value).strip(),
        "render_asset_provider": None if render_value is None else str(render_value).strip(),
    }
