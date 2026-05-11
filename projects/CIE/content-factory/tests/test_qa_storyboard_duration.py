"""qa_storyboard per-scene duration vs timing_mode."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.storyboard import qa_storyboard as qs


def _write_minimal_run(tmp: Path, *, timing_mode: str | None) -> Path:
    run_dir = tmp / "r"
    (run_dir / "storyboards").mkdir(parents=True)
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "qc").mkdir(parents=True)
    if timing_mode is not None:
        (run_dir / "run.yaml").write_text(f'timing_mode: "{timing_mode}"\n', encoding="utf-8")
    (run_dir / "decks" / "slides.json").write_text(
        json.dumps({"slides": [{"slide_id": "slide-01", "title": "t"}]}, ensure_ascii=False),
        encoding="utf-8",
    )
    sb = {
        "deck_hash": "x" * 64,
        "scenes": [
            {
                "scene_id": "S01",
                "slide_ref": "slide-01",
                "voiceover": "一二三四五六七八九十一二三四五",
                "duration_sec": 65.0,
                "scene_type": "diagram",
                "camera": "static",
                "motion_intensity": "low",
                "beat_points": [0.0, 0.5, 1.0],
            }
        ],
    }
    (run_dir / "storyboards" / "storyboard.json").write_text(
        json.dumps(sb, ensure_ascii=False),
        encoding="utf-8",
    )
    return run_dir


def test_audio_master_long_scene_is_warning_not_block(tmp_path: Path) -> None:
    run_dir = _write_minimal_run(tmp_path, timing_mode="audio_master")
    out = qs.qa_storyboard(run_dir, "standard")
    assert not any("out of range" in b for b in out["blocking_issues"])
    assert any("advisory 60s" in w for w in out["warnings"])


def test_fixed_slide_long_scene_blocks(tmp_path: Path) -> None:
    run_dir = _write_minimal_run(tmp_path, timing_mode="fixed_slide")
    out = qs.qa_storyboard(run_dir, "standard")
    assert any("out of range" in b and "65.0" in b for b in out["blocking_issues"])
