"""Tests for tools/run/demote_slide_id_headings.py."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run import demote_slide_id_headings as mod


def test_pat_replaces() -> None:
    src = "## S01: x\n\n## slide_id: foo\n\n**口播正文**\nhi\n"
    new, n = mod.PAT.subn(mod.REPL, src)
    assert n == 1
    assert "> slide_id: foo" in new
    assert "## S01" in new


def test_main_apply(tmp_path: Path) -> None:
    run = tmp_path / "r"
    (run / "decks").mkdir(parents=True)
    (run / "decks" / "speaker_script.md").write_text(
        "## S01: a\n\n## slide_id: meta\n\n**口播正文**\nx\n",
        encoding="utf-8",
    )
    old = sys.argv
    try:
        sys.argv = ["demote_slide_id_headings.py", "--run-dir", str(run), "--apply"]
        assert mod.main() == 0
    finally:
        sys.argv = old
    out = (run / "decks" / "speaker_script.md").read_text(encoding="utf-8")
    assert "> slide_id: meta" in out
    assert "## slide_id" not in out
