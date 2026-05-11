#!/usr/bin/env python3
"""Demote ``## slide_id:`` lines so they do not split ``parse_speaker_script`` / ``_parse_standard_format``.

``batch_generate._parse_standard_format`` splits the whole file on the literal ``"## "``. Any
in-section line starting with ``## slide_id`` therefore starts a bogus pseudo-page and drops
the real ``Snn`` body from the narration map.

This tool rewrites each ``^##\\s+slide_id:`` line to a blockquote ``> slide_id:`` (same visible
semantics in most Markdown viewers) so the file only has ``## Snn`` as top-level slide breaks.

Default: dry-run. ``--apply`` writes after ``.bak-slideid-<UTC>`` backup.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

PAT = re.compile(r"^##\s+slide_id\s*:", re.MULTILINE)
REPL = "> slide_id:"


def demote_slide_id_in_text(text: str) -> tuple[str, int]:
    """Return (new_text, replacement_count)."""
    new, n = PAT.subn(REPL, text)
    return new, n


def _script_path(run_dir: Path) -> Path:
    a = run_dir / "decks" / "speaker_script.md"
    b = run_dir / "decks" / "speaker_script_v2.md"
    if a.is_file():
        return a
    if b.is_file():
        return b
    return a


def main() -> int:
    ap = argparse.ArgumentParser(description="Rewrite ## slide_id: lines to > slide_id: for parse_speaker_script")
    loc = ap.add_mutually_exclusive_group(required=True)
    loc.add_argument("--run-dir", type=Path, help="runs/<id>；默认 decks/speaker_script.md")
    loc.add_argument("--markdown", type=Path, help="任意口播 .md 路径（与 --run-dir 二选一）")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if args.markdown is not None:
        sp = args.markdown.resolve()
    else:
        run_dir = args.run_dir.resolve()
        sp = _script_path(run_dir)
    if not sp.is_file():
        print(f"ERROR: missing {sp}", file=sys.stderr)
        return 1
    text = sp.read_text(encoding="utf-8")
    new, n = demote_slide_id_in_text(text)
    if n == 0:
        print("No ## slide_id: lines found.")
        return 0
    print(f"Would rewrite {n} line(s) (## slide_id: -> > slide_id:)")
    if not args.apply:
        print("DRY-RUN: use --apply to write")
        return 0
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bak = sp.parent / f"{sp.name}.bak-slideid-{ts}"
    shutil.copy2(sp, bak)
    sp.write_text(new, encoding="utf-8")
    print(f"Wrote {sp} (backup {bak})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
