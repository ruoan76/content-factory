"""Tests for tools/run/check_speaker_script_slide_headers.py."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run import check_speaker_script_slide_headers as mod


def _invoke(run: Path, *extra: str) -> int:
    old = sys.argv
    try:
        sys.argv = ["check_speaker_script_slide_headers.py", "--run-dir", str(run), *extra]
        return int(mod.main())
    finally:
        sys.argv = old


def test_ok_invoke(tmp_path: Path) -> None:
    run = tmp_path / "r"
    (run / "decks").mkdir(parents=True)
    (run / "run.yaml").write_text("target_pages: 2\n", encoding="utf-8")
    (run / "decks" / "speaker_script.md").write_text(
        "## S01: a\n\n**口播正文**\nx\n\n---\n\n## S02: b\n\n**口播正文**\ny\n",
        encoding="utf-8",
    )
    assert _invoke(run) == 0


def test_dup_heading_fails_invoke(tmp_path: Path) -> None:
    run = tmp_path / "r2"
    (run / "decks").mkdir(parents=True)
    (run / "run.yaml").write_text("target_pages: 2\n", encoding="utf-8")
    (run / "decks" / "speaker_script.md").write_text(
        "## S01: a\n\n**口播正文**\nx\n\n---\n\n## S01: dup\n\n**口播正文**\nz\n",
        encoding="utf-8",
    )
    assert _invoke(run) == 1


def test_expect_override_missing(tmp_path: Path) -> None:
    run = tmp_path / "r3"
    (run / "decks").mkdir(parents=True)
    (run / "run.yaml").write_text("target_pages: 1\n", encoding="utf-8")
    (run / "decks" / "speaker_script.md").write_text(
        "## S01: a\n\n**口播正文**\nx\n",
        encoding="utf-8",
    )
    assert _invoke(run, "--expect", "2") == 1
