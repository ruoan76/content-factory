#!/usr/bin/env python3
"""Deterministic text-only PPT from runs/<id>/decks/slides.json (python-pptx).

Slides on-screen: title + bullets (layout fixed to Title and Content).

Speaker notes also embed IR fields used for downstream visuals / storyboard:
``image_brief``, ``visual_type``, ``layout`` when present — so deck.pptx/pdf
carries the same semantics as ``slides.json`` even before image insertion.

Optional PDF via LibreOffice/soffice if available on PATH.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt

REPO_ROOT = Path(__file__).resolve().parents[2]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _east_asian_ui_font() -> str | None:
    """Prefer a CJK-capable UI font so 中文 renders reliably in .pptx."""
    sysname = platform.system()
    if sysname == "Darwin":
        return "PingFang SC"
    if sysname == "Windows":
        return "Microsoft YaHei"
    return "Noto Sans CJK SC"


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


def build_pptx(deck: dict, out_pptx: Path) -> dict:
    slides = deck.get("slides") or []
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1 = Title and Content
    layout = prs.slide_layouts[1]

    ui_font = _east_asian_ui_font()

    for slide_data in slides:
        slide = prs.slides.add_slide(layout)
        title = slide_data.get("title") or ""
        slide.shapes.title.text = title
        if ui_font:
            for para in slide.shapes.title.text_frame.paragraphs:
                para.font.name = ui_font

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
                if ui_font:
                    para.font.name = ui_font
        else:
            tf.text = ""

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
    return {"page_count": len(slides), "deck_id": deck.get("deck_id", "")}


def _rel_to_repo(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def main() -> int:
    p = argparse.ArgumentParser(description="slides.json → deck.pptx (text only)")
    p.add_argument("--run-id", default=None)
    p.add_argument("--run-dir", default=None)
    p.add_argument("--out", default=None, help="Output .pptx path (default: run_dir/decks/deck.pptx)")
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

    deck = json.loads(slides_path.read_text(encoding="utf-8"))
    out_pptx = Path(args.out).resolve() if args.out else run_dir / "decks" / "deck.pptx"
    meta = build_pptx(deck, out_pptx)
    pptx_hash = _sha256_file(out_pptx)
    slides_hash = _sha256_file(slides_path)
    render_signature = _sha256_text(f"{slides_hash}|python-pptx-text-v1|{pptx_hash}")

    pdf_path = run_dir / "decks" / "deck.pdf"
    pdf_ok = False
    pdf_err: str | None = None
    pdf_hash: str | None = None
    if not args.skip_pdf:
        pdf_ok, pdf_err = _try_pdf_export(out_pptx, pdf_path)
        if pdf_ok and pdf_path.exists():
            pdf_hash = _sha256_file(pdf_path)

    report_path = run_dir / "decks" / "render_report.json"
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    inp: dict = {
        "slides_path": _rel_to_repo(slides_path),
        "slides_json_sha256": slides_hash,
        "render_signature": render_signature,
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
            "renderer_version": "python-pptx-text",
            "template_version": "default-blank-title-content",
            "ir_version": "slides_json",
        },
        "animation_profile": deck.get("animation_profile", "light"),
        "outputs": {
            "pptx": {
                "path": "decks/deck.pptx",
                "sha256": pptx_hash,
                "page_count": meta["page_count"],
            }
        },
        "metrics": {"render_ms": 0, "retry_count": 0, "used_fallback": False, "text_only": True},
        "warnings": [] if pdf_ok or args.skip_pdf else [f"pdf_export_skipped: {pdf_err or 'soffice not found'}"],
        "events": ["slides_json_ok", "render_pptx_ok"] + (["render_pdf_ok"] if pdf_ok else []),
    }

    if pdf_ok and pdf_hash:
        report["outputs"]["pdf"] = {
            "path": "decks/deck.pdf",
            "sha256": pdf_hash,
            "page_count": meta["page_count"],
        }

    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "pptx": str(out_pptx), "sha256": pptx_hash, "report": str(report_path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
