"""Tests for tools/run/normalize_speaker_script_md.py."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run.normalize_speaker_script_md import normalize_speaker_script_text


def test_normalize_demote_then_merge_order() -> None:
    md = """# H

## S01: a

**口播正文**
one

---

## S02:

**口播正文**


## S02: long

## slide_id: meta

**口播正文**
two

---

"""
    out, stats = normalize_speaker_script_text(md)
    assert stats["demoted"] == 1
    assert stats["merged"] == 1
    assert "> slide_id: meta" in out
    assert out.count("## S02") == 1
    assert "two" in out


def test_normalize_noop_clean() -> None:
    md = "## S01: x\n\n**口播正文**\na\n\n---\n\n"
    out, stats = normalize_speaker_script_text(md)
    assert stats["demoted"] == 0
    assert stats["merged"] == 0
    assert "## S01" in out
    assert "a" in out
