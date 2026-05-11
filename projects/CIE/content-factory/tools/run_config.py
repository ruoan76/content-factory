"""Merged run-level flags (defaults.yaml overridden by run.yaml)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import yaml
except Exception as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: pyyaml") from exc

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULTS_PATH = REPO_ROOT / "config" / "defaults.yaml"


def load_merged_speaker_script(run_dir: Path) -> dict[str, Any]:
    """speaker_script block: run.yaml overrides config/defaults.yaml."""
    out: dict[str, Any] = {}
    if DEFAULTS_PATH.exists():
        root = yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8")) or {}
        ss = root.get("speaker_script")
        if isinstance(ss, dict):
            out.update(ss)
    run_yaml = run_dir / "run.yaml"
    if run_yaml.exists():
        rc = yaml.safe_load(run_yaml.read_text(encoding="utf-8")) or {}
        ss = rc.get("speaker_script")
        if isinstance(ss, dict):
            out.update(ss)
    return out


def mobile_compact_enabled(run_dir: Path) -> bool:
    ss = load_merged_speaker_script(run_dir)
    return bool(ss.get("mobile_compact"))


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def _merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge_dict(out[k], v)
        else:
            out[k] = v
    return out


def load_merged_image_gen(run_dir: Path) -> dict[str, Any]:
    """render.image_gen block: run.yaml overrides config/defaults.yaml."""
    base = _load_yaml(DEFAULTS_PATH)
    run_cfg = _load_yaml(run_dir / "run.yaml")
    render_base = base.get("render") if isinstance(base.get("render"), dict) else {}
    render_run = run_cfg.get("render") if isinstance(run_cfg.get("render"), dict) else {}
    ig_base = render_base.get("image_gen") if isinstance(render_base.get("image_gen"), dict) else {}
    ig_run = render_run.get("image_gen") if isinstance(render_run.get("image_gen"), dict) else {}
    return _merge_dict(ig_base, ig_run)


def load_merged_image_prompt_context(run_dir: Path) -> dict[str, Any]:
    """render.image_prompt_context block: run.yaml overrides defaults."""
    base = _load_yaml(DEFAULTS_PATH)
    run_cfg = _load_yaml(run_dir / "run.yaml")
    render_base = base.get("render") if isinstance(base.get("render"), dict) else {}
    render_run = run_cfg.get("render") if isinstance(run_cfg.get("render"), dict) else {}
    pc_base = (
        render_base.get("image_prompt_context")
        if isinstance(render_base.get("image_prompt_context"), dict)
        else {}
    )
    pc_run = (
        render_run.get("image_prompt_context")
        if isinstance(render_run.get("image_prompt_context"), dict)
        else {}
    )
    return _merge_dict(pc_base, pc_run)
