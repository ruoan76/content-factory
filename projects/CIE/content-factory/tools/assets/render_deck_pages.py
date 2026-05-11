#!/usr/bin/env python3
"""Rasterize decks/deck.pdf to assets/images/slide_NN.png and write asset_manifest (render_source_profile=deck_pages).

Uses PyMuPDF (fitz) for reliable multi-page PDF → PNG. FFmpeg / pdftoppm are not required.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

try:
    import fitz  # PyMuPDF
except ImportError as e:
    raise SystemExit("pip install pymupdf") from e

try:
    fitz.TOOLS.mupdf_display_errors(False)  # noqa: SLF001 — 抑制结构树等非致命 MuPDF stderr
except Exception:
    pass


def _fmt_local_ts() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")


def main() -> int:
    ap = argparse.ArgumentParser(description="Rasterize deck PDF to slide PNGs (deck_pages profile)")
    ap.add_argument("--run-dir", required=True, help="Run directory containing decks/ and assets/")
    ap.add_argument(
        "--pdf",
        default=None,
        help="Path to PDF relative to run-dir (default: decks/deck.pdf)",
    )
    ap.add_argument(
        "--target-width",
        type=int,
        default=1920,
        help="Raster width in pixels; height follows PDF aspect ratio (default: 1920)",
    )
    args = ap.parse_args()

    run_dir = Path(args.run_dir).resolve()
    pdf_rel = (args.pdf or "decks/deck.pdf").replace("\\", "/")
    pdf_path = run_dir / pdf_rel
    slides_path = run_dir / "decks" / "slides.json"
    if not pdf_path.is_file():
        print(json.dumps({"ok": False, "error": f"missing_pdf: {pdf_path}"}, ensure_ascii=False))
        return 2
    if not slides_path.is_file():
        print(json.dumps({"ok": False, "error": f"missing_slides_json: {slides_path}"}, ensure_ascii=False))
        return 2

    deck = json.loads(slides_path.read_text(encoding="utf-8"))
    slides = deck.get("slides") or []
    ordered = sorted(
        [s for s in slides if int(s.get("slide_number", 0) or 0) >= 1],
        key=lambda s: int(s["slide_number"]),
    )
    if not ordered:
        print(json.dumps({"ok": False, "error": "no_slides_in_slides_json"}, ensure_ascii=False))
        return 2

    doc = fitz.open(pdf_path)
    try:
        n_pages = len(doc)
        max_n = max(int(s["slide_number"]) for s in ordered)
        if n_pages < max_n:
            doc.close()
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": "pdf_page_count_mismatch",
                        "pdf_pages": n_pages,
                        "max_slide_number": max_n,
                    },
                    ensure_ascii=False,
                )
            )
            return 2

        img_dir = run_dir / "assets" / "images"
        img_dir.mkdir(parents=True, exist_ok=True)

        assets: list[dict] = []
        for s in ordered:
            n = int(s["slide_number"])
            slide_id = str(s.get("slide_id", f"S{n:02d}"))
            page_ix = n - 1
            page = doc.load_page(page_ix)
            zoom = float(args.target_width) / float(page.rect.width)
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            out = img_dir / f"slide_{n:02d}.png"
            pix.save(str(out))
            file_hash = hashlib.sha256(out.read_bytes()).hexdigest()
            w_px, h_px = int(pix.width), int(pix.height)
            assets.append(
                {
                    "asset_id": f"deck-page-{n:02d}",
                    "slide_number": n,
                    "slide_id": slide_id,
                    "path": f"assets/images/slide_{n:02d}.png",
                    "file_hash": file_hash,
                    "proof_hash": file_hash,
                    "retrieval_method": "internal",
                    "source": pdf_rel,
                    "license": "internal_course_material",
                    "status": "final",
                    "render_source_profile": "deck_pages",
                    "used_by_slide": [slide_id],
                    "width": w_px,
                    "height": h_px,
                }
            )
    finally:
        doc.close()

    manifest = {
        "run_id": run_dir.name,
        "generated_at": _fmt_local_ts(),
        "note": f"PyMuPDF raster of {pdf_rel} at target_width={args.target_width}px; D→F 画面真源=deck_pages。",
        "assets": assets,
        "render_source_profile": "deck_pages",
    }
    mp = run_dir / "assets" / "asset_manifest.json"
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {"ok": True, "slides": len(assets), "manifest": str(mp), "pdf": pdf_rel},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
