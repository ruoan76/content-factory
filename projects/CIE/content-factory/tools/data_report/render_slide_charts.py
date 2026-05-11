#!/usr/bin/env python3
"""Render data-report chart PNGs from ``decks/slides.json`` + ``asset_manifest.json``.

Layout goal (HyperFrames ``hyperframes_html_only``):
  * **Transparent** canvas (RGBA) so the scene gradient shows through — no extra white
    or rounded "slide card" inside the PNG.
  * Title + bullets drawn directly on the canvas with a thin accent rule only (no filled
    inner panel).

Typical usage::

    python tools/data_report/render_slide_charts.py --run-dir runs/<run_id>

Requires Pillow. Uses a CJK-capable system font when available (macOS PingFang / STHeiti).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

CANVAS_W, CANVAS_H = 1920, 1080
MARGIN_X = 96
MARGIN_Y_TOP = 100
MARGIN_Y_BOTTOM = 96
MAX_TEXT_W = CANVAS_W - 2 * MARGIN_X
COLOR_TITLE = (244, 247, 255, 255)
COLOR_BODY = (199, 212, 238, 255)
COLOR_ACCENT = (102, 209, 255, 255)


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _find_cjk_font(size: int, *, bold: bool) -> Any:
    from PIL import ImageFont

    candidates: list[tuple[str, int | None]] = []
    if bold:
        candidates += [
            ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
            ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", None),
        ]
    candidates += [
        ("/System/Library/Fonts/PingFang.ttc", 0),
        ("/System/Library/Fonts/STHeiti Light.ttc", 0),
        ("/Library/Fonts/Arial Unicode.ttf", None),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
        ("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc", 0),
    ]
    for path, index in candidates:
        p = Path(path)
        if not p.is_file():
            continue
        try:
            if index is not None:
                return ImageFont.truetype(str(p), size=size, index=index)
            return ImageFont.truetype(str(p), size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _text_width(draw: Any, text: str, font: Any) -> float:
    try:
        return float(draw.textlength(text, font=font))
    except Exception:
        bbox = draw.textbbox((0, 0), text, font=font)
        return float(bbox[2] - bbox[0])


def _wrap_to_width(draw: Any, text: str, font: Any, max_w: float) -> list[str]:
    """Greedy line wrap (works for CJK without spaces)."""
    text = text.strip()
    if not text:
        return []
    lines: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text[i].isspace():
            i += 1
            continue
        lo, hi = i + 1, n + 1
        best = i + 1
        while lo < hi:
            mid = (lo + hi) // 2
            chunk = text[i:mid]
            if _text_width(draw, chunk, font) <= max_w:
                best = mid
                lo = mid + 1
            else:
                hi = mid
        if best <= i:
            best = i + 1
        lines.append(text[i:best])
        i = best
    return lines


def _slides_by_id(run_dir: Path) -> dict[str, dict[str, Any]]:
    deck_path = run_dir / "decks" / "slides.json"
    if not deck_path.is_file():
        raise FileNotFoundError(f"Missing {deck_path}")
    data = _load_json(deck_path)
    slides = data.get("slides") or []
    out: dict[str, dict[str, Any]] = {}
    for sl in slides:
        if not isinstance(sl, dict):
            continue
        sid = str(sl.get("slide_id", "")).strip()
        if sid:
            out[sid] = sl
    return out


def _manifest_chart_paths(run_dir: Path) -> list[tuple[str, Path]]:
    mp = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if not mp.is_file():
        raise FileNotFoundError(f"Missing {mp}")
    data = _load_json(mp)
    rows = data.get("slides") or []
    out: list[tuple[str, Path]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        sid = str(row.get("slide_id", "")).strip()
        rel = str(row.get("chart", "")).strip()
        if not sid or not rel:
            continue
        out.append((sid, (run_dir / rel).resolve()))
    return out


def render_one_slide(
    slide: dict[str, Any],
    out_path: Path,
    *,
    title_size: int = 52,
    body_size: int = 30,
    dry_run: bool,
) -> dict[str, Any]:
    from PIL import Image, ImageDraw

    title = str(slide.get("title") or "").strip()
    bullets = slide.get("bullets") or []
    if not isinstance(bullets, list):
        bullets = []
    bullet_lines = [str(b).strip() for b in bullets if str(b).strip()]

    if dry_run:
        return {"slide_id": str(slide.get("slide_id") or ""), "out": str(out_path), "dry_run": True}

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font_title = _find_cjk_font(title_size, bold=True)
    font_body = _find_cjk_font(body_size, bold=False)

    y = float(MARGIN_Y_TOP)
    for line in _wrap_to_width(draw, title, font_title, MAX_TEXT_W):
        draw.text((MARGIN_X, y), line, font=font_title, fill=COLOR_TITLE)
        y += title_size * 1.25

    y += 28.0
    accent_x0 = MARGIN_X
    accent_x1 = MARGIN_X + 4
    line_step = body_size * 1.38

    for btext in bullet_lines:
        wrapped = _wrap_to_width(draw, f"· {btext}", font_body, MAX_TEXT_W - 24)
        if not wrapped:
            continue
        if y + len(wrapped) * line_step > CANVAS_H - MARGIN_Y_BOTTOM:
            body_size = max(22, int(body_size * 0.88))
            font_body = _find_cjk_font(body_size, bold=False)
            line_step = body_size * 1.38
            wrapped = _wrap_to_width(draw, f"· {btext}", font_body, MAX_TEXT_W - 24)
        block_h = len(wrapped) * line_step
        y_top = int(y)
        draw.rectangle(
            [accent_x0, y_top + 2, accent_x1, y_top + int(block_h) - 2],
            fill=COLOR_ACCENT,
        )
        for ln in wrapped:
            draw.text((MARGIN_X + 20, y), ln, font=font_body, fill=COLOR_BODY)
            y += line_step
        y += 12.0
        if y > CANVAS_H - MARGIN_Y_BOTTOM:
            break

    img.save(out_path, format="PNG", optimize=True)
    return {"slide_id": slide.get("slide_id"), "out": str(out_path), "bytes": out_path.stat().st_size}


def main() -> int:
    ap = argparse.ArgumentParser(description="Render transparent data-report chart PNGs from slides.json")
    ap.add_argument("--run-dir", required=True, help="runs/<id> root")
    ap.add_argument("--dry-run", action="store_true", help="Print planned outputs only")
    ap.add_argument("--title-size", type=int, default=52)
    ap.add_argument("--body-size", type=int, default=30)
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    if not run_dir.is_dir():
        print(json.dumps({"error": "run_dir not found", "path": str(run_dir)}, ensure_ascii=False))
        return 2

    try:
        by_id = _slides_by_id(run_dir)
        pairs = _manifest_chart_paths(run_dir)
    except FileNotFoundError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 2

    results: list[dict[str, Any]] = []
    for sid, out_path in pairs:
        slide = by_id.get(sid)
        if not slide:
            results.append({"slide_id": sid, "error": "slide not in decks/slides.json", "out": str(out_path)})
            continue
        row = render_one_slide(
            slide,
            out_path,
            title_size=int(args.title_size),
            body_size=int(args.body_size),
            dry_run=bool(args.dry_run),
        )
        results.append(row)

    print(json.dumps({"run_dir": str(run_dir), "rendered": results}, ensure_ascii=False, indent=2))
    if any("error" in r for r in results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
