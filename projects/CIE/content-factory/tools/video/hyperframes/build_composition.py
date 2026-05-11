#!/usr/bin/env python3
"""Build a minimal HyperFrames composition from run artifacts."""

from __future__ import annotations

import argparse
import html
import json
import re
import time
import shutil
import sys
from pathlib import Path
from typing import Any

import yaml


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULTS_PATH = REPO_ROOT / "config" / "defaults.yaml"
VISUAL_PROFILE_PATH = REPO_ROOT / "config" / "hyperframes_visual.yaml"
BRAND_VISUAL_PATH = REPO_ROOT / "config" / "brand_visual_system.yaml"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.video.config_resolver import resolve_asset_provider_settings


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge_dict(out[k], v)
        else:
            out[k] = v
    return out


def _resolve_asset_provider(run_dir: Path) -> str:
    return str(resolve_asset_provider_settings(run_dir, defaults_path=DEFAULTS_PATH)["provider"])

def _run_yaml_light(run_dir: Path) -> dict[str, Any]:
    p = run_dir / "run.yaml"
    if not p.exists():
        return {}
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _data_report_chart_sources(run_dir: Path) -> dict[str, Path]:
    """When product_run_profile=data_report_interpretation, map slide_id -> chart file path.

    Reads ``assets/data_report/asset_manifest.json``; only includes entries whose ``chart``
    path exists under the run directory and has a common raster/vector suffix.
    """
    cfg = _run_yaml_light(run_dir)
    if str(cfg.get("product_run_profile") or "").strip().lower() != "data_report_interpretation":
        return {}
    mp = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if not mp.is_file():
        return {}
    try:
        data = json.loads(mp.read_text(encoding="utf-8"))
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


def _slides_map(run_dir: Path) -> dict[str, dict[str, Any]]:
    p = run_dir / "decks" / "slides.json"
    if not p.exists():
        return {}
    try:
        deck = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}
    out: dict[str, dict[str, Any]] = {}
    for s in deck.get("slides", []):
        sid = str(s.get("slide_id", ""))
        if sid:
            out[sid] = s
    return out


def _camera_name(scene: dict[str, Any]) -> str:
    cam = scene.get("camera")
    if isinstance(cam, str):
        return cam
    return "static"


def _motion_intensity(scene: dict[str, Any]) -> str:
    val = str(scene.get("motion_intensity", "medium")).lower()
    return val if val in {"low", "medium", "high"} else "medium"


def _scene_asset_map(run_dir: Path) -> dict[str, dict[str, Any]]:
    p = run_dir / "video" / "scene_asset_map.json"
    if not p.exists():
        return {}
    try:
        rows = json.loads(p.read_text(encoding="utf-8")).get("rows", [])
    except Exception:
        return {}
    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        sid = str(r.get("scene_id", ""))
        if sid:
            out[sid] = r
    return out


def _extract_scene_points(slide: dict[str, Any], scene: dict[str, Any]) -> list[str]:
    pts: list[str] = []
    # Prefer slide bullets to preserve page-level meaning.
    for b in (slide.get("bullets") or [])[:5]:
        t = str(b).strip()
        if t:
            pts.append(t)
    # Add visual notes as explicit page content when present.
    visual_hint = str(slide.get("visual_hint") or scene.get("visual_notes") or "").strip()
    if visual_hint and visual_hint not in pts:
        pts.append(visual_hint)
    # Captions are used as weak fallback only (often truncated upstream).
    for c in (scene.get("caption_lines") or [])[:2]:
        t = str(c).strip()
        if t and t not in pts:
            pts.append(t)
    # If still sparse, sample a complete sentence from voiceover.
    voiceover = str(scene.get("voiceover") or "").strip()
    if len(pts) < 3 and voiceover:
        for seg in re.split(r"[。！？!?；;]", voiceover):
            cand = seg.strip()
            if len(cand) >= 10 and cand not in pts:
                pts.append(cand)
            if len(pts) >= 5:
                break
    # Deduplicate near-identical fragments caused by truncation.
    dedup: list[str] = []
    seen_norm: set[str] = set()
    for p in pts:
        norm = re.sub(r"\s+", "", p)[:14]
        if norm and norm not in seen_norm:
            dedup.append(p)
            seen_norm.add(norm)
    pts = dedup
    if not pts:
        pts = ["关键结论待补充", "支撑事实待补充"]
    return pts[:5]


def _extract_scene_beats(scene: dict[str, Any], points: list[str]) -> list[str]:
    def _weak_beat(x: str) -> bool:
        t = str(x).strip()
        return (not t) or (t in {"重点", "关键点", "要点"}) or (len(t) <= 3)

    beats: list[str] = []
    for b in (scene.get("beat_points") or [])[:4]:
        t = str(b).strip()
        if t and not _weak_beat(t):
            beats.append(_shorten_point(t, 22))
    # Prefer voiceover-derived beats when placeholders are weak.
    if len(beats) < 2:
        voiceover = str(scene.get("voiceover") or "").strip()
        for seg in re.split(r"[，。！？!?；;]", voiceover):
            cand = seg.strip()
            if len(cand) >= 6:
                beats.append(_shorten_point(cand, 24))
            if len(beats) >= 4:
                break
    if not beats:
        beats = [_shorten_point(p, 20) for p in points[:3] if p]
    return [b for b in beats if b][:4]


def _extract_scene_keywords(scene: dict[str, Any], points: list[str], policy: dict[str, Any]) -> list[str]:
    kws: list[str] = []
    max_kw = int(policy.get("max_keywords", 10) or 10)
    min_len = int(policy.get("min_keyword_len", 2) or 2)
    max_len = int(policy.get("max_keyword_len", 8) or 8)
    for p in points:
        for tok in re.findall(r"[\u4e00-\u9fffA-Za-z0-9%]+", str(p)):
            tok = tok[:max_len]
            if len(tok) < min_len:
                continue
            if tok not in kws:
                kws.append(tok)
            if len(kws) >= max_kw:
                break
        if len(kws) >= max_kw:
            break
    for b in (scene.get("beat_points") or [])[:3]:
        tok = str(b).strip()
        if tok and tok not in kws:
            kws.append(tok[:max_len])
        if len(kws) >= max_kw:
            break
    return kws[:max_kw]


def _shorten_point(text: str, max_chars: int = 24) -> str:
    t = str(text).strip()
    if not t:
        return ""
    # Keep complete sentences where possible; avoid hard-cut fragments.
    stop = max(t.find("，"), t.find("。"))
    if stop > 0 and stop <= max_chars + 4:
        return t[: stop + 1]
    if len(t) <= max_chars:
        return t
    return t[: max_chars - 1] + "…"


def _visual_topic_label(title: str, points: list[str]) -> str:
    raw = f"{title} {' '.join(points)}"
    # Order matters: conclusion should not be swallowed by "risk".
    if any(k in raw for k in ["结论", "总结", "退出机制", "失效条件", "不押注", "收束", "纪律"]):
        return "conclusion"
    if any(k in raw for k in ["策略", "组合", "配置", "路径", "模板"]):
        return "strategy"
    if any(k in raw for k in ["风险", "冲击", "波动", "失效", "触发器"]):
        return "risk"
    return "analysis"


def _extract_numeric_tokens(points: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for p in points:
        m = re.search(r"(\d{1,3})\s*%", p) or re.search(r"(\d{1,3})\s*(美元|倍|年|月|周|天)", p)
        if m:
            v = max(5, min(100, int(m.group(1))))
            out.append((_shorten_point(p, 18), v))
    return out[:3]


def _load_visual_profile(run_dir: Path, brand_preset: str | None = None) -> dict[str, Any]:
    """Resolve visual profile with precedence:
    run override > brand preset > brand base > hyperframes visual.
    """
    hyperframes_cfg = _load_yaml(VISUAL_PROFILE_PATH)
    brand_cfg = _load_yaml(BRAND_VISUAL_PATH)
    run_cfg = _load_yaml(run_dir / "run.yaml")

    resolved: dict[str, Any] = {}

    def _drop_none(d: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in d.items() if v is not None}

    # 1) hyperframes visual config as baseline defaults
    if isinstance(hyperframes_cfg, dict):
        resolved = _merge_dict(resolved, hyperframes_cfg)

    # 2) brand base tokens
    if isinstance(brand_cfg, dict) and brand_cfg:
        b_brand = brand_cfg.get("brand", {})
        if isinstance(b_brand, dict):
            resolved = _merge_dict(
                resolved,
                {
                    "brand": {
                        "id": b_brand.get("id"),
                        "display_name": b_brand.get("display_name"),
                    }
                },
            )
        b_tokens = brand_cfg.get("tokens", {})
        if isinstance(b_tokens, dict):
            base_palette = _drop_none(
                {
                    "bg_start": b_tokens.get("color", {}).get("bg_start"),
                    "bg_mid": b_tokens.get("color", {}).get("bg_mid"),
                    "bg_end": b_tokens.get("color", {}).get("bg_end"),
                    "text_primary": b_tokens.get("color", {}).get("text_primary"),
                    "text_secondary": b_tokens.get("color", {}).get("text_secondary"),
                    "accent": b_tokens.get("color", {}).get("primary"),
                    "accent_warn": b_tokens.get("color", {}).get("risk"),
                }
            )
            base_typography = _drop_none(
                {
                    "title_size": b_tokens.get("typography", {}).get("title_size"),
                    "point_size": b_tokens.get("typography", {}).get("body_size"),
                    "caption_size": b_tokens.get("typography", {}).get("caption_size"),
                }
            )
            base_spacing = _drop_none(
                {
                    "safe_margin_x": b_tokens.get("spacing", {}).get("safe_margin_x"),
                    "safe_margin_y": b_tokens.get("spacing", {}).get("safe_margin_y"),
                    "safe_top": b_tokens.get("spacing", {}).get("safe_top"),
                    "safe_bottom": b_tokens.get("spacing", {}).get("safe_bottom"),
                }
            )
            resolved["tokens"] = {
                "palette": base_palette,
                "typography": base_typography,
                "spacing": base_spacing,
                "keyword_policy": b_tokens.get("keyword_policy", {}),
            }
            # brand motion.policy + semantic transitions
            bm = brand_cfg.get("motion", {})
            if isinstance(bm, dict):
                resolved["tokens"]["motion"] = dict((bm.get("policy") or {}))
                resolved["tokens"]["semantic_transitions"] = bm.get("semantic_transitions", {})
        b_components = brand_cfg.get("components", {})
        if isinstance(b_components, dict):
            resolved = _merge_dict(resolved, {"components": b_components})

        # Brand layout families -> runtime scene_type layout map.
        # This ensures visual identity affects actual layout planning rather than
        # only color/typography tokens.
        b_layouts = brand_cfg.get("layouts", {})
        families = b_layouts.get("families", {}) if isinstance(b_layouts, dict) else {}
        if isinstance(families, dict) and families:
            opening = [str(x).strip() for x in (families.get("opening") or []) if str(x).strip()]
            analysis = [str(x).strip() for x in (families.get("analysis") or []) if str(x).strip()]
            strategy = [str(x).strip() for x in (families.get("strategy") or []) if str(x).strip()]
            conclusion = [str(x).strip() for x in (families.get("conclusion") or []) if str(x).strip()]

            def _uniq(seq: list[str]) -> list[str]:
                out: list[str] = []
                for item in seq:
                    if item and item not in out:
                        out.append(item)
                return out

            resolved = _merge_dict(
                resolved,
                {
                    "layouts": {
                        "diagram": _uniq(opening + analysis),
                        "data_viz": _uniq(analysis + strategy),
                        "metaphor": _uniq(strategy + conclusion),
                        "default": _uniq(opening + analysis + strategy + conclusion),
                    }
                },
            )

    # 3) brand preset override
    preset_name = (
        brand_preset
        or ((run_cfg.get("brand") or {}).get("preset") if isinstance(run_cfg.get("brand"), dict) else None)
        or ((brand_cfg.get("brand") or {}).get("default_preset") if isinstance(brand_cfg.get("brand"), dict) else None)
    )
    if isinstance(brand_cfg.get("presets"), dict) and preset_name in brand_cfg["presets"]:
        p = brand_cfg["presets"][preset_name]
        if isinstance(p, dict):
            p_tokens = p.get("tokens", {})
            if isinstance(p_tokens, dict):
                palette_patch = {
                    "accent": p_tokens.get("color", {}).get("primary"),
                    "accent_warn": p_tokens.get("color", {}).get("risk"),
                    "bg_start": p_tokens.get("color", {}).get("bg_start"),
                    "bg_mid": p_tokens.get("color", {}).get("bg_mid"),
                    "bg_end": p_tokens.get("color", {}).get("bg_end"),
                    "text_primary": p_tokens.get("color", {}).get("text_primary"),
                    "text_secondary": p_tokens.get("color", {}).get("text_secondary"),
                }
                resolved = _merge_dict(resolved, {"tokens": {"palette": _drop_none(palette_patch)}})
                typo_patch = {
                    "title_size": p_tokens.get("typography", {}).get("title_size"),
                    "point_size": p_tokens.get("typography", {}).get("body_size"),
                    "caption_size": p_tokens.get("typography", {}).get("caption_size"),
                }
                resolved = _merge_dict(resolved, {"tokens": {"typography": _drop_none(typo_patch)}})
                spacing_patch = {
                    "safe_margin_x": p_tokens.get("spacing", {}).get("safe_margin_x"),
                    "safe_margin_y": p_tokens.get("spacing", {}).get("safe_margin_y"),
                    "safe_top": p_tokens.get("spacing", {}).get("safe_top"),
                    "safe_bottom": p_tokens.get("spacing", {}).get("safe_bottom"),
                }
                resolved = _merge_dict(resolved, {"tokens": {"spacing": _drop_none(spacing_patch)}})
            p_motion = p.get("motion", {})
            if isinstance(p_motion, dict):
                resolved = _merge_dict(resolved, {"tokens": {"motion": p_motion.get("policy", {})}})
                if isinstance(p_motion.get("highlight_policy"), dict):
                    resolved = _merge_dict(
                        resolved, {"tokens": {"keyword_policy": p_motion.get("highlight_policy", {})}}
                    )
                if isinstance(p_motion.get("semantic_transitions"), dict):
                    resolved = _merge_dict(
                        resolved,
                        {"tokens": {"semantic_transitions": p_motion.get("semantic_transitions", {})}},
                    )
            p_layouts = p.get("layouts", {})
            if isinstance(p_layouts, dict):
                resolved = _merge_dict(resolved, {"layouts": p_layouts})
            p_components = p.get("components", {})
            if isinstance(p_components, dict):
                resolved = _merge_dict(resolved, {"components": p_components})

    # 4) run-level override (optional)
    run_visual = (run_cfg.get("video") or {}).get("visual_profile_overrides") if isinstance(run_cfg.get("video"), dict) else None
    if isinstance(run_visual, dict):
        resolved = _merge_dict(resolved, run_visual)

    # Keep per-section theme palette aligned with resolved brand palette so
    # scene-level data-* updates do not overwrite preset-level identity colors.
    tokens = resolved.get("tokens", {}) if isinstance(resolved.get("tokens"), dict) else {}
    palette = tokens.get("palette", {}) if isinstance(tokens.get("palette"), dict) else {}
    section_themes = resolved.get("section_themes", [])
    if isinstance(section_themes, list) and palette:
        for theme in section_themes:
            if not isinstance(theme, dict):
                continue
            theme_palette = theme.get("palette", {})
            if not isinstance(theme_palette, dict):
                continue
            for k in ("bg_start", "bg_mid", "bg_end", "accent", "accent_warn"):
                v = palette.get(k)
                if v is not None:
                    theme_palette[k] = v
            theme["palette"] = theme_palette

    return resolved


def _layout_for_scene(scene: dict[str, Any], idx: int, profile: dict[str, Any]) -> str:
    scene_type = str(scene.get("scene_type", "")).strip().lower()
    layouts = profile.get("layouts", {}) if isinstance(profile.get("layouts"), dict) else {}
    candidates = layouts.get(scene_type) or layouts.get("default") or ["split_compare"]
    values = [str(x).strip() for x in candidates if str(x).strip()]
    if not values:
        values = ["split_compare"]
    return values[idx % len(values)]


def _compute_layout_plan(scenes: list[dict[str, Any]], profile: dict[str, Any]) -> list[str]:
    plans: list[str] = []
    last = ""
    global_count: dict[str, int] = {}
    recent: list[str] = []
    layouts_cfg = profile.get("layouts", {}) if isinstance(profile.get("layouts"), dict) else {}
    for idx, s in enumerate(scenes):
        scene_type = str(s.get("scene_type", "")).strip().lower()
        candidates_raw = layouts_cfg.get(scene_type) or layouts_cfg.get("default") or ["split_compare"]
        candidates = [str(x).strip() for x in candidates_raw if str(x).strip()]
        if not candidates:
            candidates = ["split_compare"]
        # Score candidates by global repetition + immediate/near repetition penalties.
        best = None
        best_score = 10**9
        for c in candidates:
            score = global_count.get(c, 0) * 3
            if c == last:
                score += 6
            if c in recent[-2:]:
                score += 4
            if best is None or score < best_score:
                best = c
                best_score = score
        choice = best or candidates[idx % len(candidates)]
        plans.append(choice)
        global_count[choice] = global_count.get(choice, 0) + 1
        recent.append(choice)
        last = choice
    return plans


def _stabilize_camera_plan(scenes: list[dict[str, Any]], max_repeat: int) -> list[str]:
    fallback_by_type = {
        "diagram": ["pan", "zoom_in", "dolly", "static"],
        "data_viz": ["zoom_in", "pan", "static", "dolly"],
        "metaphor": ["dolly", "zoom_out", "pan", "static"],
    }
    out: list[str] = []
    last = ""
    repeat = 0
    for i, s in enumerate(scenes):
        cam = str(s.get("camera", "static") or "static").strip().lower()
        scene_type = str(s.get("scene_type", "")).strip().lower()
        if cam == last:
            repeat += 1
        else:
            repeat = 1
        if cam == last and repeat > max_repeat:
            options = fallback_by_type.get(scene_type, ["pan", "zoom_in", "dolly", "static"])
            chosen = next((c for c in options if c != cam), "static")
            cam = chosen
            repeat = 1
        out.append(cam)
        last = cam
        _ = i
    return out


def _apply_camera_policy(camera_plan: list[str], profile: dict[str, Any]) -> list[str]:
    tokens = profile.get("tokens", {}) if isinstance(profile.get("tokens"), dict) else {}
    motion = tokens.get("motion", {}) if isinstance(tokens.get("motion"), dict) else {}
    allowed = motion.get("allowed_cameras", ["pan", "dolly", "static"])
    allowed_set = {str(x).strip().lower() for x in allowed if str(x).strip()}
    disable_zoom = bool(motion.get("disable_zoom_camera", False))

    out: list[str] = []
    last = ""
    streak = 0
    alt_cycle = [c for c in ["pan", "dolly", "static"] if c in allowed_set] or ["static"]
    max_repeat = int(motion.get("camera_max_repeat", 2) or 2)
    for i, cam in enumerate(camera_plan):
        c = str(cam or "static").strip().lower()
        if disable_zoom and c in {"zoom_in", "zoom_out"}:
            # Avoid mapping all zoom variants into pan only.
            c = "dolly" if "dolly" in allowed_set else "pan"
        if allowed_set and c not in allowed_set:
            c = alt_cycle[i % len(alt_cycle)]
        if c == last:
            streak += 1
            if streak > max(1, max_repeat):
                c = next((x for x in alt_cycle if x != c), c)
                streak = 1
        else:
            streak = 1
        out.append(c)
        last = c
    return out


def _render_placeholder_markup(
    *,
    layout_id: str,
    title: str,
    scene_type: str,
    camera: str,
    intensity: str,
    points: list[str],
    scene_index: int,
) -> str:
    esc_title = html.escape(title)
    esc_type = html.escape(scene_type)
    esc_cam = html.escape(camera)
    esc_intensity = html.escape(intensity)
    points_short = [_shorten_point(p, 36) for p in points[:5]]
    points_short = [p for p in points_short if p]
    p_markup = "".join(f'<li class="ph-point">{html.escape(p)}</li>' for p in points_short)
    badge = f"{esc_type} / {esc_cam} / {esc_intensity}"
    topic = _visual_topic_label(title, points_short)
    topic_chip = f'<div class="ph-topic ph-topic-{html.escape(topic)}">{html.escape(topic)}</div>'
    numeric_tokens = _extract_numeric_tokens(points_short)
    chart_rows = "".join(
        f'<div class="ph-chart-row"><span>{html.escape(lbl)}</span><div class="ph-chart-bar"><i style="width:{val}%"></i></div></div>'
        for lbl, val in numeric_tokens
    )
    chart_panel = (
        '<div class="ph-chart-panel">'
        f"{chart_rows}"
        "</div>"
        if numeric_tokens
        else f'<div class="ph-banner">本页为语义型结论页，未检测到可量化数值，采用逻辑表达。</div>'
    )
    if layout_id == "matrix_flow":
        half = max(1, min(2, len(points)))
        left = "".join(f'<li class="ph-point">{html.escape(p)}</li>' for p in points[:half])
        right = "".join(f'<li class="ph-point">{html.escape(p)}</li>' for p in points[half:4])
        return (
            '<div class="placeholder hf-html-scene layout-matrix_flow">'
            f'<div class="ph-kicker">{badge}</div>'
            f"{topic_chip}"
            f'<div class="ph-title">{esc_title}</div>'
            '<div class="ph-grid">'
            f'<ul class="ph-points ph-col">{left}</ul>'
            f'<ul class="ph-points ph-col">{right}</ul>'
            "</div>"
            f'<div class="ph-meta">scene {scene_index:02d}</div>'
            "</div>"
        )
    if layout_id == "chart_focus":
        return (
            '<div class="placeholder hf-html-scene layout-chart_focus">'
            f'<div class="ph-kicker">{badge}</div>'
            f"{topic_chip}"
            f'<div class="ph-title">{esc_title}</div>'
            f"{chart_panel}"
            f'<ul class="ph-points">{p_markup}</ul>'
            "</div>"
        )
    if layout_id == "number_hero":
        hero = html.escape(points[0] if points else "核心指标")
        rest = "".join(f'<li class="ph-point">{html.escape(p)}</li>' for p in points[1:4])
        return (
            '<div class="placeholder hf-html-scene layout-number_hero">'
            f'<div class="ph-kicker">{badge}</div>'
            f"{topic_chip}"
            f'<div class="ph-title">{esc_title}</div>'
            f'<div class="ph-hero-number">{hero}</div>'
            f'<ul class="ph-points">{rest}</ul>'
            "</div>"
        )
    if layout_id == "hero_statement":
        return (
            '<div class="placeholder hf-html-scene layout-hero_statement">'
            f'<div class="ph-kicker">{badge}</div>'
            f"{topic_chip}"
            f'<div class="ph-title">{esc_title}</div>'
            f'<div class="ph-quote">{html.escape(points[0] if points else "核心结论")}</div>'
            f'<ul class="ph-points">{p_markup}</ul>'
            "</div>"
        )
    if layout_id == "spotlight_quote":
        quote = html.escape(points[0] if points else "洞察")
        return (
            '<div class="placeholder hf-html-scene layout-spotlight_quote">'
            f'<div class="ph-kicker">{badge}</div>'
            f"{topic_chip}"
            f'<div class="ph-title">{esc_title}</div>'
            f'<div class="ph-spotlight">{quote}</div>'
            f'<ul class="ph-points">{p_markup}</ul>'
            "</div>"
        )
    if layout_id == "chart_dual_axis":
        dual_panel = (
            '<div class="ph-chart-panel dual-axis">'
            f"{chart_rows}"
            '<div class="ph-axis left"></div><div class="ph-axis right"></div>'
            "</div>"
            if numeric_tokens
            else f'<div class="ph-banner">当前段落以机制链路为主，采用双轴语义注释而非比例图。</div>'
        )
        return (
            '<div class="placeholder hf-html-scene layout-chart_dual_axis">'
            f'<div class="ph-kicker">{badge}</div>'
            f"{topic_chip}"
            f'<div class="ph-title">{esc_title}</div>'
            f"{dual_panel}"
            f'<ul class="ph-points">{p_markup}</ul>'
            "</div>"
        )
    if layout_id == "quote_stack":
        first = html.escape(points[0] if points else "关键观察")
        second = html.escape(points[1] if len(points) > 1 else "次级观察")
        rest = "".join(f'<li class="ph-point">{html.escape(p)}</li>' for p in points[2:4])
        return (
            '<div class="placeholder hf-html-scene layout-quote_stack">'
            f'<div class="ph-kicker">{badge}</div>'
            f"{topic_chip}"
            f'<div class="ph-title">{esc_title}</div>'
            f'<div class="ph-quote">{first}</div>'
            f'<div class="ph-spotlight">{second}</div>'
            f'<ul class="ph-points">{rest}</ul>'
            "</div>"
        )
    if layout_id == "insight_banner":
        banner = html.escape(points[0] if points else "核心洞察")
        rest = "".join(f'<li class="ph-point">{html.escape(p)}</li>' for p in points[1:4])
        return (
            '<div class="placeholder hf-html-scene layout-insight_banner">'
            f'<div class="ph-kicker">{badge}</div>'
            f"{topic_chip}"
            f'<div class="ph-title">{esc_title}</div>'
            f'<div class="ph-banner">{banner}</div>'
            f'<ul class="ph-points">{rest}</ul>'
            "</div>"
        )
    return (
        '<div class="placeholder hf-html-scene layout-split_compare">'
        f'<div class="ph-kicker">{badge}</div>'
        f"{topic_chip}"
        f'<div class="ph-title">{esc_title}</div>'
        f'<ul class="ph-points">{p_markup}</ul>'
        f'<div class="ph-meta">scene {scene_index:02d}</div>'
        "</div>"
    )


def _resolve_section_theme(
    idx: int,
    total: int,
    profile: dict[str, Any],
    base_palette: dict[str, Any],
    motion: dict[str, Any],
) -> dict[str, Any]:
    themes = profile.get("section_themes", [])
    ratio = (idx / max(1, total - 1)) if total > 1 else 0.0
    if not isinstance(themes, list):
        themes = []
    selected: dict[str, Any] | None = None
    for t in themes:
        if not isinstance(t, dict):
            continue
        start = float(t.get("ratio_start", 0.0) or 0.0)
        end = float(t.get("ratio_end", 1.0) or 1.0)
        if start <= ratio < end or (ratio == 1.0 and end >= 1.0):
            selected = t
            break
    if selected is None:
        selected = {"id": "default", "palette": {}, "motion_ease": motion.get("ease_strategy", "power1.inOut")}
    pal = dict(base_palette)
    themed = selected.get("palette", {})
    if isinstance(themed, dict):
        pal.update({str(k): v for k, v in themed.items()})
    return {
        "id": str(selected.get("id", "default")),
        "palette": pal,
        "motion_ease": str(selected.get("motion_ease", motion.get("ease_strategy", "power1.inOut"))),
    }


def _compute_visual_quality_report(
    *,
    layout_ids: list[str],
    camera_plan: list[str],
    section_meta: list[dict[str, Any]],
) -> dict[str, Any]:
    total = max(1, len(layout_ids))
    unique_layout = len(set(layout_ids))
    layout_diversity = round(unique_layout / total, 4)
    max_repeat = 1
    cur = 0
    last = ""
    for cam in camera_plan:
        if cam == last:
            cur += 1
        else:
            cur = 1
            last = cam
        max_repeat = max(max_repeat, cur)
    repetition_penalty = max(0.0, (max_repeat - 2) * 0.15)
    camera_repeat_score = round(max(0.0, 1.0 - repetition_penalty), 4)

    themes = [str(x.get("section_theme", "")) for x in section_meta if isinstance(x, dict)]
    theme_set = {x for x in themes if x}
    section_coverage = round(len(theme_set) / 4.0, 4)

    overall = round((layout_diversity * 0.4) + (camera_repeat_score * 0.3) + (section_coverage * 0.3), 4)
    risk = "low" if overall >= 0.75 else ("medium" if overall >= 0.5 else "high")
    warnings: list[str] = []
    if layout_diversity < 0.35:
        warnings.append("low layout diversity")
    if camera_repeat_score < 0.6:
        warnings.append("camera repetition too high")
    if section_coverage < 0.75:
        warnings.append("section theme coverage incomplete")
    return {
        "stage": "F_visual_quality",
        "layout_diversity_score": layout_diversity,
        "camera_repeat_score": camera_repeat_score,
        "section_theme_coverage_score": section_coverage,
        "overall_score": overall,
        "risk_level": risk,
        "warnings": warnings,
        "layout_ids": layout_ids,
        "camera_plan": camera_plan,
        "section_themes": sorted(theme_set),
    }


def build(run_dir: Path, brand_preset: str | None = None) -> dict[str, Any]:
    sb_path = run_dir / "storyboards" / "storyboard.json"
    if not sb_path.exists():
        raise FileNotFoundError(f"Missing storyboard: {sb_path}")
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    scenes = sb.get("scenes", [])
    target_duration = float(sb.get("target_duration_sec", 0) or 0)
    scene_map = _scene_asset_map(run_dir)
    slides_map = _slides_map(run_dir)
    data_report_charts = _data_report_chart_sources(run_dir)
    asset_provider = _resolve_asset_provider(run_dir)
    html_only_mode = asset_provider == "hyperframes_html_only"
    visual_profile = _load_visual_profile(run_dir, brand_preset=brand_preset)
    tokens = visual_profile.get("tokens", {}) if isinstance(visual_profile.get("tokens"), dict) else {}
    brand_meta = visual_profile.get("brand", {}) if isinstance(visual_profile.get("brand"), dict) else {}
    palette = tokens.get("palette", {}) if isinstance(tokens.get("palette"), dict) else {}
    typo = tokens.get("typography", {}) if isinstance(tokens.get("typography"), dict) else {}
    spacing = tokens.get("spacing", {}) if isinstance(tokens.get("spacing"), dict) else {}
    motion = tokens.get("motion", {}) if isinstance(tokens.get("motion"), dict) else {}
    keyword_policy = (
        tokens.get("keyword_policy", {}) if isinstance(tokens.get("keyword_policy"), dict) else {}
    )
    semantic_transitions = (
        tokens.get("semantic_transitions", {})
        if isinstance(tokens.get("semantic_transitions"), dict)
        else {}
    )
    components = visual_profile.get("components", {}) if isinstance(visual_profile.get("components"), dict) else {}
    visibility = components.get("visibility", {}) if isinstance(components.get("visibility"), dict) else {}
    show_brand_anchor = bool(visibility.get("show_brand_anchor", False))
    show_chapter_bar = bool(visibility.get("show_chapter_bar", False))
    brand_id = str(brand_meta.get("id") or "brand")
    brand_display_name = "若安"
    if brand_meta.get("display_name"):
        brand_display_name = str(brand_meta.get("display_name"))
    safe_margin_x = int(spacing.get("safe_margin_x", 120) or 120)
    safe_margin_y = int(spacing.get("safe_margin_y", 90) or 90)
    safe_top = int(spacing.get("safe_top", 118) or 118)
    safe_bottom = int(spacing.get("safe_bottom", 128) or 128)
    focus_dim_opacity = float(motion.get("focus_dim_opacity", 0.46) or 0.46)
    phase_intro_ratio = float(motion.get("phase_intro_ratio", 0.18) or 0.18)
    phase_outro_ratio = float(motion.get("phase_outro_ratio", 0.14) or 0.14)
    max_repeat = int(motion.get("camera_max_repeat", 2) or 2)
    camera_plan = _stabilize_camera_plan(scenes, max_repeat=max(1, max_repeat))
    camera_plan = _apply_camera_policy(camera_plan, visual_profile)

    out_dir = run_dir / "video" / "hyperframes"
    out_dir.mkdir(parents=True, exist_ok=True)
    local_assets_dir = out_dir / "assets"
    local_assets_dir.mkdir(parents=True, exist_ok=True)
    index_path = out_dir / "index.html"
    manifest_path = out_dir / "composition_manifest.json"

    stage_w, stage_h = 1920, 1080
    cursor = 0.0
    blocks: list[str] = []
    missing_assets: list[str] = []
    layout_ids: list[str] = _compute_layout_plan(scenes, visual_profile)
    section_meta: list[dict[str, Any]] = []
    data_report_embeds: list[dict[str, Any]] = []
    run_root = run_dir.resolve()
    html_scene_asset_rows: list[dict[str, Any]] = []
    for i, s in enumerate(scenes, start=1):
        sid = str(s.get("scene_id") or f"scene-{i:02d}")
        dur = float(s.get("duration_sec", 0) or 0)
        row = scene_map.get(sid, {})
        title = html.escape(str(s.get("slide_ref", sid)))
        slide_ref = str(s.get("slide_ref", ""))
        slide = slides_map.get(slide_ref, {})
        cam_raw = camera_plan[i - 1] if i - 1 < len(camera_plan) else _camera_name(s)
        cam = html.escape(cam_raw)
        intensity = html.escape(_motion_intensity(s))
        theme = _resolve_section_theme(i - 1, len(scenes), visual_profile, palette, motion)
        section_meta.append({"scene_id": sid, "section_theme": theme["id"], "motion_ease": theme["motion_ease"]})
        slide_points = _extract_scene_points(slide, s)
        caption_src = (s.get("caption_lines") or [])[:2]
        if not caption_src:
            caption_src = slide_points[:2]
        beats = _extract_scene_beats(s, slide_points)
        keywords = _extract_scene_keywords(s, slide_points, keyword_policy)
        beats_attr = html.escape("||".join(beats))
        keywords_attr = html.escape("||".join(keywords))
        topic_label = _visual_topic_label(str(slide.get("title") or title), slide_points)
        caption = html.escape(" ".join(_shorten_point(str(x), 22) for x in caption_src))
        img_src = ""
        data_report_src: Path | None = None
        if html_only_mode and slide_ref:
            dr = data_report_charts.get(slide_ref)
            if dr and dr.is_file():
                data_report_src = dr
        if data_report_src is not None:
            local_name = f"dr_{slide_ref}_{i:02d}{data_report_src.suffix or '.png'}"
            local_copy = local_assets_dir / local_name
            shutil.copy2(data_report_src, local_copy)
            img_src = f"assets/{local_name}"
            try:
                src_rel = str(data_report_src.resolve().relative_to(run_root))
            except ValueError:
                src_rel = str(data_report_src)
            data_report_embeds.append(
                {
                    "scene_id": sid,
                    "slide_ref": slide_ref,
                    "scene_index": i,
                    "source_chart": src_rel,
                    "hyperframes_asset": img_src,
                }
            )
        elif not html_only_mode:
            img_rel = row.get("image_path") or f"assets/images/slide_{i:02d}.png"
            img_abs = (run_dir / img_rel).resolve()
            if img_abs.exists():
                # Keep assets local to hyperframes workspace to avoid file server path mismatches.
                local_name = f"scene_{i:02d}{img_abs.suffix or '.png'}"
                local_copy = local_assets_dir / local_name
                shutil.copy2(img_abs, local_copy)
                img_src = f"assets/{local_name}"
            else:
                missing_assets.append(f"{sid} -> {img_rel}")

        if img_src:
            if data_report_src is not None:
                img_markup = f'<img class="hf-data-chart" src="{img_src}" alt="{title}" />'
            else:
                img_markup = f'<img src="{img_src}" alt="{title}" />'
        else:
            pts = slide_points
            scene_type_raw = str(s.get("scene_type", "insight"))
            layout_id = layout_ids[i - 1] if i - 1 < len(layout_ids) else _layout_for_scene(s, i - 1, visual_profile)
            img_markup = _render_placeholder_markup(
                layout_id=layout_id,
                title=str(slide.get("title") or title),
                scene_type=scene_type_raw,
                camera=cam_raw,
                intensity=_motion_intensity(s),
                points=pts,
                scene_index=i,
            )
        blocks.append(
            f"""  <section class="scene clip" data-start="{cursor:.3f}" data-duration="{dur:.3f}" data-track-index="0" data-cam="{cam}" data-intensity="{intensity}" data-motion-ease="{html.escape(theme["motion_ease"])}" data-section-theme="{html.escape(str(theme['id']))}" data-beats="{beats_attr}" data-beat-count="{len(beats)}" data-keywords="{keywords_attr}" data-topic="{html.escape(topic_label)}"
      data-bg-start="{html.escape(str(theme["palette"].get("bg_start", "#0E1726")))}"
      data-bg-mid="{html.escape(str(theme["palette"].get("bg_mid", "#1A2D47")))}"
      data-bg-end="{html.escape(str(theme["palette"].get("bg_end", "#111D2E")))}"
      data-accent="{html.escape(str(theme["palette"].get("accent", "#66D1FF")))}"
      data-accent-warn="{html.escape(str(theme["palette"].get("accent_warn", "#FFB86B")))}">
    <div class="meta">{title} | {cam} | {intensity}</div>
    {img_markup}
    <div class="caption">{caption}</div>
  </section>"""
        )
        if html_only_mode:
            hf_index_rel = "video/hyperframes/index.html"
            image_run_rel = (
                f"video/hyperframes/{img_src}" if (data_report_src is not None and img_src) else hf_index_rel
            )
            html_scene_asset_rows.append(
                {
                    "scene_id": sid,
                    "slide_ref": slide_ref or sid,
                    "profile": "pc",
                    "image_path": image_run_rel,
                    "render_source_profile": "hyperframes_html_only",
                    "retrieval_method": (
                        "data_report_chart" if data_report_src is not None else "hyperframes_placeholder"
                    ),
                    "camera": cam_raw,
                    "motion_intensity": _motion_intensity(s),
                    "scene_type": s.get("scene_type"),
                    "duration_sec": round(dur, 3),
                }
            )
        cursor += dur

    if (not html_only_mode) and missing_assets:
        preview = "; ".join(missing_assets[:6])
        extra = ""
        if len(missing_assets) > 6:
            extra = f"; ... +{len(missing_assets) - 6} more"
        raise RuntimeError(
            "asset_provider=comfyui requires mapped scene images; "
            f"missing {len(missing_assets)} scene asset(s): {preview}{extra}"
        )

    # HyperFrames captures frames for the composition duration.
    # audio_master: per-scene durations come from measured TTS; scene sum is authoritative (do not cap to stale target).
    # fixed_slide / default: cap to target_duration_sec when set (legacy slide-budget behavior).
    timing_mode = str(sb.get("timing_mode") or "").strip().lower()
    if timing_mode == "audio_master" and cursor > 0:
        composition_duration = cursor
    elif target_duration > 0:
        composition_duration = min(cursor, target_duration) if cursor > 0 else target_duration
    else:
        composition_duration = cursor

    brand_anchor_html = ""
    if show_brand_anchor:
        brand_anchor_html = f"""
    <div class="brand-anchor brand-anchor-top">
      <div class="brand-chip">{html.escape(brand_id)}</div>
      <div class="brand-chip brand-chip-mid" id="brandChapterLabel">opening</div>
      <div class="brand-chip brand-chip-sub">{html.escape(brand_display_name)}</div>
    </div>
    <div class="brand-anchor brand-anchor-bottom">
      <div class="brand-footer-left">CONTENT FACTORY</div>
      <div class="brand-footer-right" id="brandSceneCounter">Scene 01/{len(scenes):02d}</div>
    </div>"""

    chapter_bar_html = ""
    if show_chapter_bar:
        chapter_bar_html = """
    <div class="chapter-bar-wrap">
      <div class="chapter-bar-track"><div class="chapter-bar-fill" id="chapterBarFill"></div></div>
    </div>"""

    html_doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" href="data:," />
  <title>HyperFrames Composition - {run_dir.name}</title>
  <style>
    :root {{
      --bg-start: {palette.get("bg_start", "#0E1726")};
      --bg-mid: {palette.get("bg_mid", "#1A2D47")};
      --bg-end: {palette.get("bg_end", "#111D2E")};
      --text-primary: {palette.get("text_primary", "#F4F7FF")};
      --text-secondary: {palette.get("text_secondary", "#C7D4EE")};
      --accent: {palette.get("accent", "#66D1FF")};
      --accent-warn: {palette.get("accent_warn", "#FFB86B")};
      --title-size: {int(typo.get("title_size", 58) or 58)}px;
      --point-size: {int(typo.get("point_size", 34) or 34)}px;
      --caption-size: {int(typo.get("caption_size", 34) or 34)}px;
    }}
    body {{ margin: 0; background: #111; color: var(--text-primary); font-family: -apple-system, BlinkMacSystemFont, sans-serif; }}
    #stage {{ width: {stage_w}px; height: {stage_h}px; margin: 0 auto; position: relative; overflow: hidden; background: linear-gradient(135deg, var(--bg-start) 0%, var(--bg-mid) 45%, var(--bg-end) 100%); }}
    .scene {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; opacity: 0; }}
    .scene::before {{
      content: "";
      position: absolute;
      inset: 0;
      background: linear-gradient(135deg, var(--bg-start) 0%, var(--bg-mid) 45%, var(--bg-end) 100%);
      z-index: 0;
    }}
    .scene > * {{ position: relative; z-index: 2; }}
    .scene img {{ width: 100%; height: 100%; object-fit: cover; }}
    /* Data-report PNGs often already include an inner “card” panel; keep the img large so
       on-canvas text is not double-squeezed by HyperFrames margins + in-image framing. */
    .scene img.hf-data-chart {{ width: auto; height: auto; max-width: 96%; max-height: 78%; object-fit: contain; }}
    .meta {{ display: none; }}
    .brand-anchor {{
      position: absolute;
      left: 24px;
      right: 24px;
      z-index: 12;
      display: flex;
      align-items: center;
      justify-content: space-between;
      pointer-events: none;
    }}
    .brand-anchor-top {{ top: 16px; }}
    .brand-anchor-bottom {{ bottom: 14px; font-size: 13px; letter-spacing: 0.5px; opacity: 0.92; }}
    .brand-chip {{
      border: 1px solid color-mix(in srgb, var(--accent) 58%, white 20%);
      background: color-mix(in srgb, var(--accent) 18%, rgba(0,0,0,0.35));
      color: var(--text-primary);
      border-radius: 999px;
      padding: 5px 12px;
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: .7px;
      font-weight: 600;
      backdrop-filter: blur(4px);
    }}
    .brand-chip-sub {{
      border-color: color-mix(in srgb, var(--accent-warn) 55%, white 20%);
      background: color-mix(in srgb, var(--accent-warn) 16%, rgba(0,0,0,0.35));
    }}
    .brand-chip-mid {{
      border-color: rgba(255,255,255,.34);
      background: rgba(0,0,0,.24);
      min-width: 124px;
      text-align: center;
    }}
    .brand-footer-left, .brand-footer-right {{
      color: color-mix(in srgb, var(--text-secondary) 88%, white 12%);
      text-shadow: 0 1px 4px rgba(0,0,0,.35);
    }}
    .chapter-bar-wrap {{
      position: absolute;
      top: 54px;
      left: 24px;
      right: 24px;
      z-index: 11;
      pointer-events: none;
    }}
    .chapter-bar-track {{
      height: 4px;
      border-radius: 999px;
      background: rgba(255,255,255,.18);
      overflow: hidden;
    }}
    .chapter-bar-fill {{
      width: 0%;
      height: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, var(--accent), var(--accent-warn));
      transition: width .18s linear;
    }}
    .caption {{
      position: absolute; left: {safe_margin_x}px; right: {safe_margin_x}px; bottom: {safe_bottom}px;
      font-size: var(--caption-size); line-height: 1.3; text-shadow: 0 2px 8px rgba(0,0,0,.85);
      background: linear-gradient(180deg, rgba(0,0,0,0.0), rgba(0,0,0,.45));
      padding: 20px 16px 14px 16px; border-radius: 10px; z-index: 3;
      transition: transform .22s ease, opacity .22s ease;
    }}
    .caption.is-active {{ transform: translateY(-2px); opacity: 1; }}
    .caption .kw {{ color: var(--accent); font-weight: 700; }}
    .placeholder {{
      width: 100%; height: 100%;
      padding: {safe_top}px {safe_margin_x}px {safe_bottom}px {safe_margin_x}px;
      box-sizing: border-box;
      background: linear-gradient(135deg, rgba(31,42,61,0.68) 0%, rgba(39,57,86,0.58) 45%, rgba(27,39,56,0.7) 100%);
      color: var(--text-primary);
      display: flex; flex-direction: column; justify-content: center; gap: 18px;
    }}
    .ph-title {{ font-size: var(--title-size); font-weight: 700; line-height: 1.15; max-width: 88%; }}
    .ph-kicker {{
      width: fit-content;
      font-size: 20px;
      letter-spacing: .8px;
      text-transform: uppercase;
      opacity: .9;
      border: 1px solid color-mix(in srgb, var(--accent) 50%, white 20%);
      border-radius: 999px;
      padding: 6px 12px;
      margin-bottom: 8px;
      background: color-mix(in srgb, var(--accent) 22%, transparent);
    }}
    .ph-topic {{
      width: fit-content;
      font-size: 13px;
      letter-spacing: .4px;
      text-transform: uppercase;
      border-radius: 999px;
      padding: 4px 10px;
      margin-bottom: 6px;
      border: 1px solid rgba(255,255,255,.28);
      color: rgba(255,255,255,.92);
      background: rgba(255,255,255,.06);
    }}
    /* Hide internal semantic/debug labels in delivery video */
    .ph-kicker, .ph-topic {{ display: none !important; }}
    .ph-topic-risk {{ border-color: #ff8f70; color: #ffc1b0; }}
    .ph-topic-strategy {{ border-color: #7be0b4; color: #c3f4de; }}
    .ph-topic-conclusion {{ border-color: #9eb8ff; color: #d6e2ff; }}
    .ph-topic-analysis {{ border-color: #7ecfff; color: #cae9ff; }}
    .ph-points {{ margin: 0; padding-left: 26px; display: grid; gap: 10px; max-width: 92%; }}
    .ph-point {{ font-size: var(--point-size); line-height: 1.35; opacity: 0.95; color: var(--text-secondary); transition: color .24s ease, opacity .24s ease, transform .24s ease; }}
    .scene.has-active-point .ph-point {{ opacity: {focus_dim_opacity:.2f}; transform: translateX(0); }}
    .ph-point.is-active {{ color: var(--text-primary); opacity: 1 !important; transform: translateX(2px); text-shadow: 0 2px 12px rgba(0,0,0,.28); }}
    .ph-point .kw {{ color: var(--accent-warn); font-weight: 700; }}
    .ph-meta {{ margin-top: 16px; font-size: 20px; opacity: 0.68; color: var(--text-secondary); }}
    .ph-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; max-width: 94%; }}
    .ph-col {{ margin: 0; }}
    .ph-chart-panel {{
      width: 92%;
      height: 240px;
      border-radius: 16px;
      background: linear-gradient(180deg, rgba(255,255,255,.12), rgba(255,255,255,.04));
      border: 1px solid rgba(255,255,255,.2);
      display: grid;
      align-content: end;
      padding: 18px;
      gap: 10px;
    }}
    .ph-chart-line {{ height: 10px; border-radius: 99px; background: linear-gradient(90deg, var(--accent), rgba(255,255,255,.25)); }}
    .ph-chart-row {{ display: grid; grid-template-columns: 160px 1fr; align-items: center; gap: 10px; }}
    .ph-chart-row span {{ font-size: 16px; color: var(--text-secondary); }}
    .ph-chart-bar {{ height: 9px; border-radius: 99px; background: rgba(255,255,255,.12); overflow: hidden; }}
    .ph-chart-bar i {{ display: block; height: 100%; border-radius: 99px; background: linear-gradient(90deg, var(--accent), color-mix(in srgb, var(--accent-warn) 52%, var(--accent))); }}
    .ph-chart-panel.dual-axis {{ position: relative; }}
    .ph-axis {{ position: absolute; top: 10px; bottom: 10px; width: 2px; background: rgba(255,255,255,.28); }}
    .ph-axis.left {{ left: 8px; }}
    .ph-axis.right {{ right: 8px; }}
    .ph-hero-number {{
      font-size: calc(var(--title-size) + 26px);
      line-height: 1.05;
      font-weight: 800;
      color: var(--accent);
      letter-spacing: .4px;
      margin: 8px 0 4px 0;
      text-shadow: 0 8px 24px rgba(0, 0, 0, .3);
    }}
    .ph-quote, .ph-spotlight {{
      font-size: calc(var(--point-size) + 8px);
      line-height: 1.25;
      max-width: 90%;
      color: var(--text-primary);
      border-left: 4px solid var(--accent-warn);
      padding-left: 14px;
      margin: 2px 0 4px 0;
    }}
    .ph-banner {{
      width: fit-content;
      max-width: 92%;
      font-size: calc(var(--point-size) + 4px);
      line-height: 1.25;
      background: linear-gradient(90deg, color-mix(in srgb, var(--accent) 28%, transparent), transparent);
      border: 1px solid color-mix(in srgb, var(--accent) 44%, white 10%);
      border-radius: 12px;
      padding: 10px 14px;
      color: var(--text-primary);
      margin: 8px 0 2px 0;
    }}
    .controls {{
      position: fixed; left: 24px; right: 24px; bottom: 16px; z-index: 20;
      background: rgba(0,0,0,.6); backdrop-filter: blur(6px);
      border: 1px solid rgba(255,255,255,.14); border-radius: 12px;
      padding: 10px 14px; display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
    }}
    /* Never show playback controls in exported video frames. */
    body:not(.hf-debug-controls) .controls {{ display: none !important; }}
    .controls button {{
      background: #2f4f7a; color: #fff; border: 0; border-radius: 8px;
      padding: 8px 12px; font-size: 14px; cursor: pointer;
    }}
    .controls button:hover {{ background: #41669a; }}
    .controls input[type="range"] {{ flex: 1; }}
    .seek-wrap {{ position: relative; flex: 1; display: flex; align-items: center; }}
    .seek-markers {{
      position: absolute; left: 0; right: 0; top: -6px; height: 6px; pointer-events: none;
    }}
    .seek-dot {{
      position: absolute; width: 2px; height: 6px; background: rgba(255,255,255,.55); transform: translateX(-1px);
    }}
    .controls .time {{ min-width: 125px; font-size: 13px; color: #dbe6f8; text-align: right; }}
    .markers {{
      width: 100%; display: flex; gap: 6px; overflow-x: auto; padding-top: 4px;
    }}
    .marker-btn {{
      background: rgba(255,255,255,.12); color: #e8f0ff; border: 0;
      border-radius: 6px; padding: 4px 8px; font-size: 12px; cursor: pointer; white-space: nowrap;
    }}
    .marker-btn.active {{ background: #4b78b8; color: #fff; }}
  </style>
</head>
<body>
  <div id="stage" data-composition-id="{run_dir.name}" data-start="0" data-width="{stage_w}" data-height="{stage_h}" data-duration="{composition_duration:.3f}">
{brand_anchor_html}
{chapter_bar_html}
{chr(10).join(blocks)}
  </div>
  <div class="controls">
    <button id="btnPrevScene">Prev Scene</button>
    <button id="btnNextScene">Next Scene</button>
    <button id="btnPlay">Play</button>
    <button id="btnPause">Pause</button>
    <div class="seek-wrap">
      <div id="seekMarkers" class="seek-markers"></div>
      <input id="seek" type="range" min="0" max="{composition_duration:.3f}" step="0.01" value="0" />
    </div>
    <div id="sceneLabel" class="time">Scene 01/01</div>
    <div id="timeLabel" class="time">00:00 / 00:00</div>
    <div id="markers" class="markers"></div>
  </div>
  <script src="https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js"></script>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    const intensityScale = {{ low: 0.65, medium: 1.0, high: 1.35 }};
    const escapeHtml = (s) => String(s || "").replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
    const keywordTopN = {int(keyword_policy.get("highlight_top_n", 3) or 3)};
    const semanticTransitions = {json.dumps(semantic_transitions, ensure_ascii=False)};
    const phaseIntroRatio = {phase_intro_ratio:.3f};
    const phaseOutroRatio = {phase_outro_ratio:.3f};
    const highlightKeywords = (text, kws) => {{
      const t = escapeHtml(text || "");
      if (!kws || !kws.length) return t;
      let out = t;
      kws.slice(0, keywordTopN).forEach((k) => {{
        if (!k || String(k).length < 2) return;
        const safe = escapeHtml(String(k));
        out = out.split(safe).join(`<span class="kw">${{safe}}</span>`);
      }});
      return out;
    }};
    const sceneEls = Array.from(document.querySelectorAll(".scene.clip"));
    sceneEls.forEach((el) => {{
      const start = parseFloat(el.dataset.start || "0");
      const duration = Math.max(0.01, parseFloat(el.dataset.duration || "1"));
      const cam = (el.dataset.cam || "static").toLowerCase();
      const intensity = (el.dataset.intensity || "medium").toLowerCase();
      const k = intensityScale[intensity] || 1.0;
      const easeName = (el.dataset.motionEase || "power1.inOut");
      const fade = Math.min(0.25, duration * {float(motion.get("fade_ratio", 0.2) or 0.2)});
      const bgStart = el.dataset.bgStart || getComputedStyle(document.documentElement).getPropertyValue("--bg-start").trim();
      const bgMid = el.dataset.bgMid || getComputedStyle(document.documentElement).getPropertyValue("--bg-mid").trim();
      const bgEnd = el.dataset.bgEnd || getComputedStyle(document.documentElement).getPropertyValue("--bg-end").trim();
      const accent = el.dataset.accent || getComputedStyle(document.documentElement).getPropertyValue("--accent").trim();
      const accentWarn = el.dataset.accentWarn || getComputedStyle(document.documentElement).getPropertyValue("--accent-warn").trim();
      const topic = (el.dataset.topic || "analysis").toLowerCase();
      // Ensure only active scene is visible in its own time slice.
      tl.set(el, {{ opacity: 0 }}, 0);
      tl.to(el, {{
        opacity: 1,
        duration: fade,
        ease: "power1.out",
        onStart: () => {{
          document.documentElement.style.setProperty("--bg-start", bgStart);
          document.documentElement.style.setProperty("--bg-mid", bgMid);
          document.documentElement.style.setProperty("--bg-end", bgEnd);
          document.documentElement.style.setProperty("--accent", accent);
          document.documentElement.style.setProperty("--accent-warn", accentWarn);
        }}
      }}, start);
      tl.to(el, {{ opacity: 0, duration: fade, ease: "power1.in" }}, start + Math.max(0.01, duration - fade));
      const place = el.querySelector(".placeholder");
      if (place) {{
        const tr = semanticTransitions[topic] || null;
        if (tr && tr.effect === "brightness_pulse") {{
          const d = Math.min(Number(tr.max_duration || 0.6), duration * Number(tr.duration_ratio || 0.2));
          tl.fromTo(place, {{ filter: `brightness(${{Number(tr.from || 0.92)}})` }}, {{
            filter: `brightness(${{Number(tr.to || 1.03)}})`,
            duration: d,
            yoyo: Boolean(tr.yoyo),
            repeat: Number(tr.repeat || 1),
            ease: String(tr.ease || "sine.inOut")
          }}, start + Number(tr.start_offset_sec || 0.08));
        }} else if (tr && tr.effect === "lift_in") {{
          const d = Math.min(Number(tr.max_duration || 0.7), duration * Number(tr.duration_ratio || 0.24));
          tl.fromTo(place, {{
            y: Number(tr.from_y || 8),
            opacity: Number(tr.from_opacity || 0.88)
          }}, {{
            y: Number(tr.to_y || 0),
            opacity: Number(tr.to_opacity || 1.0),
            duration: d,
            ease: String(tr.ease || "power2.out")
          }}, start + Number(tr.start_offset_sec || 0.08));
        }} else if (tr && tr.effect === "contrast_focus") {{
          const d = Math.min(Number(tr.max_duration || 0.55), duration * Number(tr.duration_ratio || 0.18));
          tl.fromTo(place, {{ filter: `contrast(${{Number(tr.from || 0.95)}})` }}, {{
            filter: `contrast(${{Number(tr.to || 1.08)}})`,
            duration: d,
            ease: String(tr.ease || "power1.out")
          }}, start + Number(tr.start_offset_sec || 0.1));
        }}
        if (tr && tr.effect === "thesis_lock") {{
          const d = Math.min(Number(tr.max_duration || 0.72), duration * Number(tr.duration_ratio || 0.28));
          const titleNode = el.querySelector(".ph-title");
          if (titleNode) {{
            tl.fromTo(titleNode, {{
              opacity: Number(tr.from_opacity || 0.88),
              y: Number(tr.from_y || 6),
              textShadow: "0 0 0 rgba(0,0,0,0)"
            }}, {{
              opacity: Number(tr.to_opacity || 1.0),
              y: Number(tr.to_y || 0),
              textShadow: "0 0 22px color-mix(in srgb, var(--accent) 62%, transparent)",
              duration: d,
              ease: String(tr.ease || "power2.out")
            }}, start + Number(tr.start_offset_sec || 0.08));
          }}
        }}
      }}
      // Disable simple translational "camera" motion to avoid naive drifting visuals.
      // Keep canvas stable and rely on semantic transitions + element-level reveals.

      const kicker = el.querySelector(".ph-kicker");
      const titleEl = el.querySelector(".ph-title");
      const pointEls = Array.from(el.querySelectorAll(".ph-point"));
      if (kicker) {{
        tl.fromTo(kicker, {{ y: 8, opacity: 0 }}, {{ y: 0, opacity: 1, duration: Math.min(0.55, duration * 0.12), ease: "power2.out" }}, start + 0.06);
      }}
      if (titleEl) {{
        tl.fromTo(titleEl, {{ y: 18, opacity: 0 }}, {{ y: 0, opacity: 1, duration: Math.min(0.75, duration * 0.16), ease: "power2.out" }}, start + 0.12);
      }}
      const beatCount = Math.max(1, parseInt(el.dataset.beatCount || "1", 10));
      const beatTexts = String(el.dataset.beats || "").split("||").map(x => x.trim()).filter(Boolean);
      const keywords = String(el.dataset.keywords || "").split("||").map(x => x.trim()).filter(Boolean);
      const beatLead = Math.min(0.45, duration * phaseIntroRatio);
      const beatOutro = Math.min(0.38, duration * phaseOutroRatio);
      const beatWindow = Math.max(0.35, duration - beatLead - beatOutro);
      const beatStep = beatWindow / beatCount;
      const captionEl = el.querySelector(".caption");
      const originalCaption = captionEl ? captionEl.textContent : "";
      pointEls.forEach((p, idx) => {{
        const t0 = start + beatLead + (Math.min(idx, beatCount - 1) * beatStep);
        tl.fromTo(p, {{ x: 12, opacity: 0.42 }}, {{ x: 0, opacity: 1, duration: Math.min(0.42, duration * 0.09), ease: "power1.out" }}, t0);
        tl.call(() => {{
          el.classList.add("has-active-point");
          pointEls.forEach((x) => x.classList.remove("is-active"));
          p.classList.add("is-active");
          if (captionEl) {{
            captionEl.classList.add("is-active");
            const nextText = beatTexts[idx] || beatTexts[beatTexts.length - 1] || originalCaption || "";
            captionEl.innerHTML = highlightKeywords(nextText || originalCaption || "", keywords);
          }}
        }}, [], t0 + 0.01);
      }});
      if (captionEl) {{
        tl.call(() => {{
          el.classList.remove("has-active-point");
          captionEl.classList.remove("is-active");
          captionEl.textContent = originalCaption || "";
          pointEls.forEach((x) => x.classList.remove("is-active"));
        }}, [], start + Math.max(0.05, duration - 0.06));
      }}
    }});
    const total = {composition_duration:.3f};
    const seek = document.getElementById("seek");
    const lbl = document.getElementById("timeLabel");
    const sceneLbl = document.getElementById("sceneLabel");
    const btnPlay = document.getElementById("btnPlay");
    const btnPause = document.getElementById("btnPause");
    const btnPrevScene = document.getElementById("btnPrevScene");
    const btnNextScene = document.getElementById("btnNextScene");
    const markersEl = document.getElementById("markers");
    const seekMarkers = document.getElementById("seekMarkers");
    const brandSceneCounter = document.getElementById("brandSceneCounter");
    const brandChapterLabel = document.getElementById("brandChapterLabel");
    const chapterBarFill = document.getElementById("chapterBarFill");
    const fmt = (s) => {{
      const v = Math.max(0, s || 0);
      const m = Math.floor(v / 60);
      const sec = Math.floor(v % 60);
      return `${{String(m).padStart(2, "0")}}:${{String(sec).padStart(2, "0")}}`;
    }};
    const updateUi = () => {{
      const t = tl.time();
      if (seek && !seek.matches(":active")) seek.value = String(t);
      if (lbl) lbl.textContent = `${{fmt(t)}} / ${{fmt(total)}}`;
      let activeIdx = 0;
      sceneEls.forEach((el, idx) => {{
        const start = parseFloat(el.dataset.start || "0");
        const dur = Math.max(0.01, parseFloat(el.dataset.duration || "1"));
        if (t >= start && t < start + dur) activeIdx = idx;
      }});
      if (sceneLbl) {{
        sceneLbl.textContent = `Scene ${{String(activeIdx + 1).padStart(2, "0")}}/${{String(sceneEls.length).padStart(2, "0")}}`;
      }}
      if (brandSceneCounter) {{
        brandSceneCounter.textContent = `Scene ${{String(activeIdx + 1).padStart(2, "0")}}/${{String(sceneEls.length).padStart(2, "0")}}`;
      }}
      if (brandChapterLabel && sceneEls[activeIdx]) {{
        const th = String(sceneEls[activeIdx].dataset.sectionTheme || "analysis");
        brandChapterLabel.textContent = th;
      }}
      if (chapterBarFill && sceneEls.length > 0) {{
        const ratio = Math.max(0, Math.min(1, (activeIdx + 1) / sceneEls.length));
        chapterBarFill.style.width = `${{(ratio * 100).toFixed(2)}}%`;
      }}
      if (markersEl) {{
        const nodes = Array.from(markersEl.querySelectorAll(".marker-btn"));
        nodes.forEach((n) => n.classList.remove("active"));
        if (nodes[activeIdx]) nodes[activeIdx].classList.add("active");
      }}
    }};
    tl.eventCallback("onUpdate", updateUi);
    updateUi();
    if (btnPlay) btnPlay.addEventListener("click", () => tl.play());
    if (btnPause) btnPause.addEventListener("click", () => tl.pause());
    if (seek) seek.addEventListener("input", (e) => {{
      const v = parseFloat(e.target.value || "0");
      tl.pause(v);
      updateUi();
    }});
    const getActiveSceneIndex = () => {{
      const t = tl.time();
      let idx = 0;
      sceneEls.forEach((el, i) => {{
        const start = parseFloat(el.dataset.start || "0");
        const dur = Math.max(0.01, parseFloat(el.dataset.duration || "1"));
        if (t >= start && t < start + dur) idx = i;
      }});
      return idx;
    }};
    const jumpToScene = (idx) => {{
      if (!sceneEls.length) return;
      const safe = Math.max(0, Math.min(sceneEls.length - 1, idx));
      const start = parseFloat(sceneEls[safe].dataset.start || "0");
      tl.pause(start);
      updateUi();
    }};
    if (btnPrevScene) btnPrevScene.addEventListener("click", () => jumpToScene(getActiveSceneIndex() - 1));
    if (btnNextScene) btnNextScene.addEventListener("click", () => jumpToScene(getActiveSceneIndex() + 1));
    if (markersEl) {{
      sceneEls.forEach((el, idx) => {{
        const start = parseFloat(el.dataset.start || "0");
        const title = (el.querySelector(".meta")?.textContent || `S${{idx+1}}`).split("|")[0].trim();
        const b = document.createElement("button");
        b.className = "marker-btn";
        b.textContent = `${{String(idx+1).padStart(2, "0")}} ${{title}}`;
        b.addEventListener("click", () => {{
          tl.pause(start);
          updateUi();
        }});
        markersEl.appendChild(b);
      }});
    }}
    if (seekMarkers && total > 0) {{
      sceneEls.forEach((el) => {{
        const start = parseFloat(el.dataset.start || "0");
        const ratio = Math.max(0, Math.min(1, start / total));
        const d = document.createElement("div");
        d.className = "seek-dot";
        d.style.left = `${{ratio * 100}}%`;
        seekMarkers.appendChild(d);
      }});
    }}
    document.addEventListener("keydown", (ev) => {{
      if (ev.key === " " || ev.code === "Space") {{
        ev.preventDefault();
        if (tl.paused()) tl.play();
        else tl.pause();
        return;
      }}
      if (ev.key === "ArrowRight") {{
        ev.preventDefault();
        tl.pause(Math.min(total, tl.time() + 1));
        updateUi();
        return;
      }}
      if (ev.key === "ArrowLeft") {{
        ev.preventDefault();
        tl.pause(Math.max(0, tl.time() - 1));
        updateUi();
        return;
      }}
      if (ev.key === "ArrowUp") {{
        ev.preventDefault();
        jumpToScene(getActiveSceneIndex() - 1);
        return;
      }}
      if (ev.key === "ArrowDown") {{
        ev.preventDefault();
        jumpToScene(getActiveSceneIndex() + 1);
        return;
      }}
      if (ev.key === "j" || ev.key === "J") {{
        ev.preventDefault();
        jumpToScene(getActiveSceneIndex() - 1);
        return;
      }}
      if (ev.key === "k" || ev.key === "K") {{
        ev.preventDefault();
        jumpToScene(getActiveSceneIndex() + 1);
      }}
    }});
    window.__timelines = window.__timelines || {{}};
    window.__timelines["{run_dir.name}"] = tl;
  </script>
</body>
</html>
"""
    index_path.write_text(html_doc, encoding="utf-8")

    if html_only_mode and html_scene_asset_rows:
        sam_path = run_dir / "video" / "scene_asset_map.json"
        sam_path.parent.mkdir(parents=True, exist_ok=True)
        sam_path.write_text(
            json.dumps(
                {
                    "run_id": run_dir.name,
                    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "rows": html_scene_asset_rows,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    manifest = {
        "run_id": run_dir.name,
        "source_storyboard": str(sb_path.relative_to(run_dir)),
        "asset_provider": asset_provider,
        "visual_profile": str(visual_profile.get("profile", "default")),
        "scene_count": len(scenes),
        "section_theme_map": section_meta,
        "target_duration_sec": target_duration,
        "estimated_duration_sec": round(cursor, 3),
        "composition_duration_sec": round(composition_duration, 3),
        "composition_html": "video/hyperframes/index.html",
        "brand_visual_profile": str((visual_profile.get("profile") or "brand_default")),
        "brand_preset": brand_preset or "default",
        "data_report_chart_embeds": data_report_embeds,
        "data_report_manifest_slides": len(data_report_charts),
    }
    if html_only_mode and html_scene_asset_rows:
        manifest["scene_asset_map"] = "video/scene_asset_map.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    visual_quality = _compute_visual_quality_report(
        layout_ids=layout_ids,
        camera_plan=camera_plan,
        section_meta=section_meta,
    )
    vq_path = run_dir / "qc" / "F_visual_quality_report.json"
    vq_path.parent.mkdir(parents=True, exist_ok=True)
    vq_path.write_text(json.dumps(visual_quality, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build HyperFrames composition HTML from run files")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--brand-preset", default=None)
    args = parser.parse_args()
    run_dir = Path(args.run_dir).resolve()
    res = build(run_dir, brand_preset=args.brand_preset)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
