#!/usr/bin/env python3
"""QA checker for deck stage (D)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

try:
    import yaml
except Exception as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: pyyaml") from exc

try:
    import jsonschema
except Exception as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: jsonschema") from exc


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULTS = REPO_ROOT / "config" / "defaults.yaml"
DECK_SCHEMA = REPO_ROOT / "skills" / "_shared" / "schemas" / "deck.schema.json"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.data_report.manifest_qa import check_manifest  # noqa: E402


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_profile(run_dir: Path, profile: str | None) -> str:
    if profile:
        return profile
    p = "standard"
    if DEFAULTS.exists():
        cfg = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8")) or {}
        p = str(cfg.get("qc_profile", p))
    run_cfg = run_dir / "run.yaml"
    if run_cfg.exists():
        cfg = yaml.safe_load(run_cfg.read_text(encoding="utf-8")) or {}
        p = str(cfg.get("qc_profile", p))
    return p


def _warn_data_report_interpretation_profile(run_dir: Path, run_cfg: dict[str, Any], warnings: list[str]) -> None:
    """Non-blocking hints when run is explicitly forked to data-report interpretation."""
    prp = str(run_cfg.get("product_run_profile") or "").strip().lower()
    if prp != "data_report_interpretation":
        return
    video_cfg = run_cfg.get("video") if isinstance(run_cfg.get("video"), dict) else {}
    render_cfg = run_cfg.get("render") if isinstance(run_cfg.get("render"), dict) else {}
    ap = str(video_cfg.get("asset_provider") or render_cfg.get("asset_provider") or "").strip().lower()
    if ap == "hyperframes_html_only":
        warnings.append(
            "product_run_profile=data_report_interpretation: video uses hyperframes_html_only — "
            "add resolvable paths under assets/data_report/asset_manifest.json (embedded by build_composition) "
            "or bind KPIs into HF templates; abstract image_brief alone will not show report deltas."
        )
    manifest = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if not manifest.is_file():
        warnings.append(
            "product_run_profile=data_report_interpretation: missing assets/data_report/asset_manifest.json "
            "(see docs/workflows/data-report-interpretation-run.md)."
        )


def qa_deck(run_dir: Path, profile: str) -> dict[str, Any]:
    blocking: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {}

    slides_path = run_dir / "decks" / "slides.json"
    if not slides_path.exists():
        blocking.append("decks/slides.json missing")
        return {
            "stage": "D",
            "profile": profile,
            "passed": False,
            "blocking_issues": blocking,
            "warnings": warnings,
            "metrics": metrics,
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }

    try:
        deck = load_json(slides_path)
    except Exception as exc:
        blocking.append(f"slides parse error: {exc}")
        return {
            "stage": "D",
            "profile": profile,
            "passed": False,
            "blocking_issues": blocking,
            "warnings": warnings,
            "metrics": metrics,
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }

    if DECK_SCHEMA.exists():
        try:
            schema = load_json(DECK_SCHEMA)
            jsonschema.validate(instance=deck, schema=schema)
        except Exception as exc:
            blocking.append(f"deck.schema validation failed: {exc}")

    slides = deck.get("slides") or []
    if not isinstance(slides, list) or not slides:
        blocking.append("slides empty")
        slides = []

    run_cfg = {}
    if (run_dir / "run.yaml").exists():
        run_cfg = yaml.safe_load((run_dir / "run.yaml").read_text(encoding="utf-8")) or {}
    prp = str(run_cfg.get("product_run_profile") or "").strip().lower() or "default"
    metrics["product_run_profile"] = prp
    _warn_data_report_interpretation_profile(run_dir, run_cfg, warnings)

    manifest_path = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if manifest_path.is_file():
        defaults_cfg: dict[str, Any] = {}
        if DEFAULTS.exists():
            try:
                defaults_cfg = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8")) or {}
            except Exception:
                defaults_cfg = {}
        def_deck = (defaults_cfg.get("qa") or {}).get("deck") if isinstance(defaults_cfg.get("qa"), dict) else {}
        def_deck = def_deck if isinstance(def_deck, dict) else {}
        run_deck = (run_cfg.get("qa") or {}).get("deck") if isinstance(run_cfg.get("qa"), dict) else {}
        run_deck = run_deck if isinstance(run_deck, dict) else {}
        deck_qa = {**def_deck, **run_deck}
        strict_files = bool(deck_qa.get("data_report_chart_files_required", False))
        mb, mw = check_manifest(run_dir, deck, chart_files_required=strict_files)
        blocking.extend(mb)
        warnings.extend(mw)
        try:
            mj = load_json(manifest_path)
            metrics["data_report_manifest_slide_rows"] = len(mj.get("slides") or [])
        except Exception:
            metrics["data_report_manifest_slide_rows"] = -1

    target_pages = run_cfg.get("target_pages")
    if isinstance(target_pages, int) and target_pages > 0 and len(slides) != target_pages:
        blocking.append(f"target_pages mismatch: expected={target_pages}, actual={len(slides)}")

    max_bullets = (
        (((run_cfg.get("render") or {}).get("density") or {}).get("max_bullets_per_slide")) or 5
    )
    try:
        max_bullets = int(max_bullets)
    except Exception:
        max_bullets = 5

    layout_dominant_share_max = ((run_cfg.get("qa") or {}).get("deck") or {}).get(
        "layout_dominant_share_max", 0.40
    )
    try:
        layout_dominant_share_max = float(layout_dominant_share_max)
    except Exception:
        layout_dominant_share_max = 0.40

    seen_ids: set[str] = set()
    bullet_lens: list[int] = []
    must_include_lens: list[int] = []
    must_exclude_rows: list[tuple[str, ...]] = []
    visual_type_dist: Counter[str] = Counter()
    layout_dist: Counter[str] = Counter()

    miss_image_brief = 0
    miss_must_include_min = 0
    title_empty = 0

    for idx, s in enumerate(slides, start=1):
        slide_id = str(s.get("slide_id", "")).strip()
        if not slide_id:
            blocking.append(f"slide[{idx}] missing slide_id")
        elif slide_id in seen_ids:
            blocking.append(f"duplicate slide_id: {slide_id}")
        seen_ids.add(slide_id)

        title = str(s.get("title", "")).strip()
        if not title:
            title_empty += 1
            blocking.append(f"slide[{idx}] title empty")

        bullets = s.get("bullets") or []
        if not isinstance(bullets, list):
            bullets = []
        bullet_lens.append(len(bullets))
        if len(bullets) > max_bullets:
            blocking.append(f"slide[{idx}] bullets>{max_bullets}")

        image_brief = str(s.get("image_brief", "")).strip()
        if not image_brief:
            miss_image_brief += 1

        must_include = s.get("must_include") or []
        if not isinstance(must_include, list):
            must_include = []
        mi_len = len([x for x in must_include if str(x).strip()])
        must_include_lens.append(mi_len)
        if mi_len < 3:
            miss_must_include_min += 1

        must_exclude = s.get("must_exclude") or []
        if not isinstance(must_exclude, list):
            must_exclude = []
        must_exclude_rows.append(tuple(str(x).strip() for x in must_exclude if str(x).strip()))

        vtype = str(s.get("visual_type") or s.get("visual_hint") or "").strip()
        if vtype:
            visual_type_dist[vtype] += 1
        layout = str(s.get("layout") or "").strip()
        if layout:
            layout_dist[layout] += 1

    if miss_must_include_min > 0:
        msg = f"must_include density low: {miss_must_include_min} slide(s) have <3 items"
        if profile == "strict":
            blocking.append(msg)
        else:
            warnings.append(msg)

    if miss_image_brief > 0:
        msg = f"image_brief missing: {miss_image_brief} slide(s)"
        if profile == "strict":
            blocking.append(msg)
        else:
            warnings.append(msg)

    dominant_layout_share = 0.0
    dominant_layout = None
    if slides and layout_dist:
        dominant_layout, dominant_count = layout_dist.most_common(1)[0]
        dominant_layout_share = dominant_count / len(slides)
        if dominant_layout_share > layout_dominant_share_max:
            msg = (
                f"layout dominant share too high: {dominant_layout}={dominant_layout_share:.2f} "
                f"(>{layout_dominant_share_max:.2f})"
            )
            if profile == "strict":
                blocking.append(msg)
            else:
                warnings.append(msg)

    me_variants = len(set(must_exclude_rows))
    if me_variants == 1 and slides and "global_must_exclude" not in deck:
        warnings.append("must_exclude duplicated on all slides; consider global_must_exclude + per-slide delta")

    metrics.update(
        {
            "page_count": len(slides),
            "target_page_count": target_pages if isinstance(target_pages, int) else None,
            "avg_bullets_per_slide": round(sum(bullet_lens) / len(bullet_lens), 2) if bullet_lens else 0.0,
            "max_bullets_per_slide": max(bullet_lens) if bullet_lens else 0,
            "must_include_len_dist": dict(Counter(must_include_lens)),
            "must_exclude_variant_count": me_variants,
            "layout_dist": dict(layout_dist),
            "layout_dominant": dominant_layout,
            "layout_dominant_share": round(dominant_layout_share, 4),
            "visual_type_dist": dict(visual_type_dist),
            "slides_missing_image_brief": miss_image_brief,
            "slides_must_include_lt3": miss_must_include_min,
            "slides_title_empty": title_empty,
        }
    )

    return {
        "stage": "D",
        "profile": profile,
        "passed": len(blocking) == 0,
        "blocking_issues": blocking,
        "warnings": warnings,
        "metrics": metrics,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def main() -> int:
    p = argparse.ArgumentParser(description="QA deck checker")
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
    report = qa_deck(run_dir, profile)
    save_json(run_dir / "qc" / "D_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
