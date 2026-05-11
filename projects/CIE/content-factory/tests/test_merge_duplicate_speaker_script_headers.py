"""Tests for tools/run/merge_duplicate_speaker_script_headers.py."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run import merge_duplicate_speaker_script_headers as mod


def test_merge_preserves_prefix_before_口播正文() -> None:
    md = """## S02:

**口播正文**


## S02: long

> slide_id: meta

**口播正文**
two

---
"""
    preamble, sections = mod._split_preamble_and_sections(md)
    assert len(sections) == 2
    merged = mod._merge_group("S02", sections)
    assert "> slide_id: meta" in merged
    assert "two" in merged
    assert merged.count("## S02") == 1


def test_merge_stub_then_full(tmp_path: Path) -> None:
    run = tmp_path / "r"
    (run / "decks").mkdir(parents=True)
    md = """# X

## S01: A

**口播正文**
one

---

## S02:

**口播正文**


## S02: B title

two body

---

"""
    (run / "decks" / "speaker_script.md").write_text(md, encoding="utf-8")
    preamble, sections = mod._split_preamble_and_sections(md)
    assert "# X" in preamble
    assert len(sections) == 3
    merged = mod._merge_group("S02", [sections[1], sections[2]])
    assert "B title" in merged
    assert "two body" in merged
    assert merged.count("## S02") == 1


def test_main_apply_roundtrip(tmp_path: Path) -> None:
    run = tmp_path / "r2"
    (run / "decks").mkdir(parents=True)
    (run / "decks" / "speaker_script.md").write_text(
        "## S01: a\n\n**口播正文**\nx\n\n---\n\n## S01:\n\n**口播正文**\n\n\n## S01: long\n\ny\n\n---\n\n",
        encoding="utf-8",
    )
    old = sys.argv
    try:
        sys.argv = ["merge_duplicate_speaker_script_headers.py", "--run-dir", str(run), "--apply"]
        assert mod.main() == 0
    finally:
        sys.argv = old
    out = (run / "decks" / "speaker_script.md").read_text(encoding="utf-8")
    assert out.count("## S01") == 1
    assert "long" in out
    assert "x" in out and "y" in out
