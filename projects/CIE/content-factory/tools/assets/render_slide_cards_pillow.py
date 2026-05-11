#!/usr/bin/env python3
"""Render 1920×1080 slide cards from decks/slides.json (Pillow): title + image_brief + slide index.

For production video frames with full slide typography (title + bullets), use instead:
  tools/ppt/slides_json_to_pptx.py → deck.pdf
  tools/assets/render_deck_pages.py --pdf decks/deck.pdf
This script is a lightweight placeholder when PDF/LibreOffice raster is unavailable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:
    raise SystemExit("pip install pillow") from e


def _font(size: int) -> ImageFont.FreeTypeFont:
    for path in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        p = Path(path)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    slides_path = run_dir / "decks" / "slides.json"
    deck = json.loads(slides_path.read_text(encoding="utf-8"))
    slides = deck.get("slides") or []
    img_dir = run_dir / "assets" / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    W, H = 1920, 1080
    assets: list[dict] = []
    title_font = _font(56)
    brief_font = _font(32)
    small = _font(24)

    for s in slides:
        n = int(s.get("slide_number", 0))
        if n < 1:
            continue
        title = str(s.get("title", ""))[:80]
        brief = str(s.get("image_brief", ""))[:420]
        hue = (28 + (n * 11) % 80, 45 + (n * 7) % 60, 72 + (n * 13) % 55)
        top = tuple(min(255, c + 40) for c in hue)
        bot = tuple(max(0, c - 25) for c in hue)

        im = Image.new("RGB", (W, H), top)
        dr = ImageDraw.Draw(im)
        for y in range(H):
            t = y / H
            r = int(top[0] * (1 - t) + bot[0] * t)
            g = int(top[1] * (1 - t) + bot[1] * t)
            b = int(top[2] * (1 - t) + bot[2] * t)
            dr.line([(0, y), (W, y)], fill=(r, g, b))

        margin = 80
        dr.text((margin, 100), f"S{n:02d}", fill=(255, 255, 255), font=small)
        dr.text((margin, 160), title, fill=(255, 255, 255), font=title_font)

        y = 320
        for line in _wrap(brief, 42):
            dr.text((margin, y), line, fill=(230, 235, 245), font=brief_font)
            y += 48
            if y > H - 120:
                break

        out = img_dir / f"slide_{n:02d}.png"
        im.save(out, "PNG", optimize=True)
        h = hashlib.sha256(out.read_bytes()).hexdigest()
        assets.append(
            {
                "asset_id": f"pillow-card-{n:02d}",
                "slide_number": n,
                "slide_id": s.get("slide_id", f"S{n:02d}"),
                "path": f"assets/images/slide_{n:02d}.png",
                "file_hash": h,
                "retrieval_method": "pillow_slide_card",
                "render_source_profile": "placeholder",
                "license": "synthetic_render",
                "status": "final",
            }
        )

    manifest = {
        "run_id": run_dir.name,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "note": "Pillow 渐变底 + 标题 + image_brief 折行；教学级「真版式」配图。",
        "assets": sorted(assets, key=lambda x: x["slide_number"]),
    }
    mp = run_dir / "assets" / "asset_manifest.json"
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "slides": len(assets), "manifest": str(mp)}, ensure_ascii=False))
    return 0


def _wrap(text: str, width: int) -> list[str]:
    if not text:
        return []
    lines: list[str] = []
    cur = ""
    for ch in text:
        if len(cur) >= width and ch in " ，、；。,.;":
            lines.append(cur)
            cur = ""
            continue
        cur += ch
    if cur:
        lines.append(cur)
    return lines if lines else [text[: width * 2]]


if __name__ == "__main__":
    raise SystemExit(main())
