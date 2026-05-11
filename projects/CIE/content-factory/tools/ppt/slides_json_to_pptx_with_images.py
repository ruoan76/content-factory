#!/usr/bin/env python3
"""Deterministic PPT from runs/<id>/decks/slides.json with model-generated images as background.

Slides on-screen: title + bullets (layout fixed to Title and Content) OVERLAYED on model images.

Speaker notes also embed IR fields used for downstream visuals / storyboard:
``image_brief``, ``visual_type``, ``layout`` when present — so deck.pptx/pdf
carries the same semantics as ``slides.json`` even before image insertion.

Optional PDF via LibreOffice/soffice if available on PATH.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

REPO_ROOT = Path(__file__).resolve().parents[2]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def find_images_dir(run_dir: Path) -> Path:
    """Find images directory with fallbacks"""
    candidates = [
        run_dir / "assets" / "images",
        run_dir / "assets",
        run_dir / "images",
        run_dir / "generated_images",
        REPO_ROOT / "assets" / "images"
    ]
    
    for candidate in candidates:
        if candidate.exists():
            return candidate
    
    raise FileNotFoundError(f"Cannot find images directory in run {run_dir}")


def find_image_for_slide(images_dir: Path, slide_number: int) -> Path | None:
    """Find image file for slide number with multiple naming patterns"""
    patterns = [
        f"slide_{slide_number:02d}.png",
        f"slide_{slide_number}.png", 
        f"image_{slide_number:02d}.png",
        f"image_{slide_number}.png",
        f"ppt_{slide_number:02d}.png",
        f"ppt_{slide_number}.png"
    ]
    
    for pattern in patterns:
        img_path = images_dir / pattern
        if img_path.exists():
            return img_path
    
    return None


def _try_pdf_export(pptx_path: Path, out_pdf: Path) -> tuple[bool, str | None]:
    """Headless export using LibreOffice if `soffice` is on PATH."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return False, None
    out_dir = out_pdf.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    cp = subprocess.run(
        [
            soffice,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(out_dir),
            str(pptx_path),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if cp.returncode != 0:
        return False, (cp.stderr or cp.stdout or "")[:500]
    # LibreOffice names output from source basename
    expected = out_dir / (pptx_path.stem + ".pdf")
    if expected.exists():
        if expected.resolve() != out_pdf.resolve():
            expected.replace(out_pdf)
        return True, None
    return False, "pdf not found after soffice"


def _move_shape_to_back(slide, shape) -> None:
    """Send a shape to the back of slide z-order."""
    sp_tree = slide.shapes._spTree
    el = shape.element
    sp_tree.remove(el)
    sp_tree.insert(2, el)


def build_pptx_with_images(deck: dict, out_pptx: Path, images_dir: Path) -> dict:
    slides = deck.get("slides") or []
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1 = Title and Content layout
    layout = prs.slide_layouts[1]

    image_used_count = 0
    image_missing_count = 0

    for i, slide_data in enumerate(slides, start=1):
        slide = prs.slides.add_slide(layout)
        
        # Add model-generated image as background first
        img_path = find_image_for_slide(images_dir, i)
        if img_path:
            # Add image as background (behind text)
            pic = slide.shapes.add_picture(
                str(img_path),
                Inches(0),
                Inches(0),
                width=Inches(13.333),
                height=Inches(7.5)
            )
            _move_shape_to_back(slide, pic)
            image_used_count += 1
        else:
            image_missing_count += 1
        
        # Add title and bullets on top of image
        title = slide_data.get("title") or ""
        slide.shapes.title.text = title

        body_ph = slide.placeholders[1]
        tf = body_ph.text_frame
        tf.clear()
        bullets = slide_data.get("bullets") or []
        if bullets:
            tf.text = bullets[0]
            for b in bullets[1:]:
                p = tf.add_paragraph()
                p.text = b
                p.level = 0
            for para in tf.paragraphs:
                para.font.size = Pt(18)
                para.font.color.rgb = RGBColor(255, 255, 255)  # White text for better contrast on images
        else:
            tf.text = ""

        # Add speaker notes with IR fields
        notes = slide_data.get("speaker_notes") or ""
        extra: list[str] = []
        vb = (slide_data.get("visual_type") or slide_data.get("visual_hint") or "").strip()
        if vb:
            extra.append(f"【画面类型】{vb}")
        ly = (slide_data.get("layout") or "").strip()
        if ly:
            extra.append(f"【版式 IR】{ly}")
        ib = (slide_data.get("image_brief") or "").strip()
        if ib:
            extra.append(f"【画面 brief / 生图约束】\n{ib}")
        if extra:
            notes = (notes + "\n\n" if notes else "") + "\n".join(extra)
        ns = slide.notes_slide.notes_text_frame
        ns.text = f"【{title}】\n\n{notes}"

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))
    
    return {
        "page_count": len(slides),
        "deck_id": deck.get("deck_id", ""),
        "image_used_count": image_used_count,
        "image_missing_count": image_missing_count
    }


def _rel_to_repo(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def main() -> int:
    p = argparse.ArgumentParser(description="slides.json + images → deck.pptx (with images as background)")
    p.add_argument("--run-id", default=None)
    p.add_argument("--run-dir", default=None)
    p.add_argument("--out", default=None, help="Output .pptx path (default: run_dir/decks/deck_with_images.pptx)")
    p.add_argument("--skip-pdf", action="store_true", help="Do not try LibreOffice PDF export")
    args = p.parse_args()

    if args.run_dir:
        run_dir = Path(args.run_dir).resolve()
    elif args.run_id:
        run_dir = (REPO_ROOT / "runs" / args.run_id).resolve()
    else:
        print("Provide --run-id or --run-dir", file=sys.stderr)
        return 2

    slides_path = run_dir / "decks" / "slides.json"
    if not slides_path.exists():
        print(f"Missing {slides_path}", file=sys.stderr)
        return 1

    # Find images directory
    try:
        images_dir = find_images_dir(run_dir)
        print(f"Using images directory: {images_dir}")
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    deck = json.loads(slides_path.read_text(encoding="utf-8"))
    out_pptx = Path(args.out).resolve() if args.out else run_dir / "decks" / "deck_with_images.pptx"
    
    meta = build_pptx_with_images(deck, out_pptx, images_dir)
    
    if meta["image_missing_count"] > 0:
        print(f"Warning: {meta['image_missing_count']} slides missing images")
    
    pptx_hash = _sha256_file(out_pptx)
    slides_hash = _sha256_file(slides_path)
    render_signature = _sha256_text(f"{slides_hash}|python-pptx-with-images-v1|{pptx_hash}")

    pdf_path = run_dir / "decks" / "deck_with_images.pdf"
    pdf_ok = False
    pdf_err: str | None = None
    pdf_hash: str | None = None
    if not args.skip_pdf:
        pdf_ok, pdf_err = _try_pdf_export(out_pptx, pdf_path)
        if pdf_ok and pdf_path.exists():
            pdf_hash = _sha256_file(pdf_path)

    report_path = run_dir / "decks" / "render_report_with_images.json"
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    inp: dict = {
        "slides_path": _rel_to_repo(slides_path),
        "slides_json_sha256": slides_hash,
        "render_signature": render_signature,
        "images_dir": _rel_to_repo(images_dir),
    }
    dh = deck.get("deck_hash")
    if dh:
        inp["deck_hash"] = dh

    report = {
        "stage": "D",
        "status": "success",
        "run_id": run_dir.name,
        "generated_at": now,
        "input": inp,
        "engine": {
            "renderer": "python-pptx",
            "fallback_renderer": None,
            "renderer_version": "python-pptx-with-images",
            "template_version": "title-content-over-image",
            "ir_version": "slides_json",
        },
        "animation_profile": deck.get("animation_profile", "light"),
        "outputs": {
            "pptx": {
                "path": "decks/deck_with_images.pptx",
                "sha256": pptx_hash,
                "page_count": meta["page_count"],
            }
        },
        "metrics": {
            "render_ms": 0, 
            "retry_count": 0, 
            "used_fallback": False, 
            "text_only": False,
            "image_used_count": meta["image_used_count"],
            "image_missing_count": meta["image_missing_count"]
        },
        "warnings": [] if pdf_ok or args.skip_pdf else [f"pdf_export_skipped: {pdf_err or 'soffice not found'}"],
        "events": ["slides_json_ok", "render_pptx_ok", "images_applied"] + (["render_pdf_ok"] if pdf_ok else []),
    }

    if pdf_ok and pdf_hash:
        report["outputs"]["pdf"] = {
            "path": "decks/deck_with_images.pdf",
            "sha256": pdf_hash,
            "page_count": meta["page_count"],
        }

    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {
        "ok": True, 
        "pptx": str(out_pptx), 
        "sha256": pptx_hash, 
        "report": str(report_path),
        "image_used_count": meta["image_used_count"],
        "image_missing_count": meta["image_missing_count"]
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())