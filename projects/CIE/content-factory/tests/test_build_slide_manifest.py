"""build_slide_manifest: deck_led / article_led / auto + jsonschema."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run import build_slide_manifest as bsm

_DECK_HASH = "a" * 64


def _write_slides(run_dir: Path, *, n: int = 2) -> None:
    slides = []
    for i in range(1, n + 1):
        sid = f"S{i:02d}"
        slides.append(
            {
                "slide_id": sid,
                "slide_number": i,
                "title": f"T{i}",
                "bullets": [f"b{i}a", f"b{i}b"],
                "speaker_notes": f"notes for page {i}",
                "visual_hint": "x",
                "visual_type": "diagram",
                "image_brief": "y",
                "shot_type": "wide",
                "must_include": [],
                "must_exclude": [],
                "style_profile": "p",
                "scene_type": "diagram",
                "camera": "static",
                "motion_intensity": "low",
                "beat_points": ["a", "b"],
            }
        )
    deck = {
        "deck_id": "deck-test",
        "slides": slides,
        "deck_hash": _DECK_HASH,
    }
    (run_dir / "decks").mkdir(parents=True, exist_ok=True)
    (run_dir / "decks" / "slides.json").write_text(
        json.dumps(deck, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _write_pdf_json(run_dir: Path) -> None:
    notes = run_dir / "raw" / "notes"
    notes.mkdir(parents=True, exist_ok=True)
    pages = [
        {"slide_number": 1, "slide_id": "S01", "title_guess": "x", "text": "extract one"},
        {"slide_number": 2, "slide_id": "S02", "title_guess": "y", "text": "extract two"},
    ]
    (notes / "pdf_extract_pages.json").write_text(
        json.dumps({"run_id": run_dir.name, "pages": pages}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def test_deck_led_manifest_validates(tmp_path: Path) -> None:
    run_dir = tmp_path / "r1"
    run_dir.mkdir()
    _write_slides(run_dir)
    _write_pdf_json(run_dir)
    (run_dir / "run.yaml").write_text("domain: test-domain\n", encoding="utf-8")

    m = bsm.build_manifest(run_dir, "deck")
    bsm._validate_schema(m)
    assert m["narration_track"] == "deck_led"
    assert m["deck_hash_ref"] == _DECK_HASH
    assert len(m["slides"]) == 2
    assert m["slides"][0]["slide_id"] == "S01"
    assert m["slides"][0]["extract_text"] == "extract one"
    assert m["slides"][0]["bullets"] == ["b1a", "b1b"]


def test_article_led_manifest_validates(tmp_path: Path) -> None:
    run_dir = tmp_path / "r2"
    run_dir.mkdir()
    _write_slides(run_dir)
    _write_pdf_json(run_dir)
    art = run_dir / "articles"
    art.mkdir(parents=True, exist_ok=True)
    (art / "article_release.md").write_text("# Hello\n\nBody.\n", encoding="utf-8")
    (art / "article.json").write_text(
        json.dumps({"body_source": "articles/article_release.md"}),
        encoding="utf-8",
    )

    m = bsm.build_manifest(run_dir, "article")
    bsm._validate_schema(m)
    assert m["narration_track"] == "article_led"
    assert len(m["article_release_sha256"]) == 64
    assert m["slides"][0]["article_anchor"]["heading_path"].startswith("(auto-by-slide-title)")


def test_auto_prefers_article_when_release_and_body_source(tmp_path: Path) -> None:
    run_dir = tmp_path / "r3"
    run_dir.mkdir()
    _write_slides(run_dir, n=1)
    _write_pdf_json(run_dir)
    art = run_dir / "articles"
    art.mkdir(parents=True, exist_ok=True)
    (art / "article_release.md").write_text("# X\n", encoding="utf-8")
    (art / "article.json").write_text('{"body_source": "articles/article_release.md"}\n', encoding="utf-8")

    m = bsm.build_manifest(run_dir, "auto")
    assert m["narration_track"] == "article_led"


def test_article_anchor_matches_release_bullets() -> None:
    from tools.run import build_slide_manifest as bsm

    md = """## 结构

- 第一部分：大模型热点现象
- 第二部分：发展历史

## 其它

正文
"""
    c = bsm._parse_article_anchor_candidates(md)
    assert any("大模型热点现象" in x for x in c)
    a = bsm._article_anchor_for_slide("第一部分 大模型热点现象", "扉页", c)
    assert "(auto-by-slide-title)" not in a["heading_path"]
    assert "heading_path" in a
    assert a.get("section_id", "").startswith("sec-")


def test_auto_deck_when_run_yaml_says_so(tmp_path: Path) -> None:
    run_dir = tmp_path / "r4"
    run_dir.mkdir()
    _write_slides(run_dir, n=1)
    _write_pdf_json(run_dir)
    art = run_dir / "articles"
    art.mkdir(parents=True, exist_ok=True)
    (art / "article_release.md").write_text("# X\n", encoding="utf-8")
    (art / "article.json").write_text('{"body_source": "articles/article_release.md"}\n', encoding="utf-8")
    (run_dir / "run.yaml").write_text("narration_track: deck_led\n", encoding="utf-8")

    m = bsm.build_manifest(run_dir, "auto")
    assert m["narration_track"] == "deck_led"
