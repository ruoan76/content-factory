#!/usr/bin/env python3
"""Normalize G-semantic / slide-led speaker Markdown for ``parse_speaker_script`` (demote + merge).

1. ``## slide_id:`` → ``> slide_id:`` (avoid spurious ``## `` splits).
2. Adjacent duplicate ``## Snn`` stub + full sections → one section.

Use from CLI on any path, or import ``normalize_speaker_script_text`` from ``slide_llm_narrate`` (``--normalize-speaker-md``).

Exit: 0 ok; 1 missing file; 2 bad args.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from tools.run.demote_slide_id_headings import demote_slide_id_in_text
from tools.run.merge_duplicate_speaker_script_headers import merge_duplicate_headers_in_text


def normalize_speaker_script_text(text: str) -> tuple[str, dict[str, int]]:
    """Return (normalized_text, stats dict with demoted, merged)."""
    t, demoted = demote_slide_id_in_text(text)
    t, merged, msgs = merge_duplicate_headers_in_text(t)
    for m in msgs:
        print(m, file=sys.stderr)
    return t, {"demoted": demoted, "merged": merged}


def main() -> int:
    ap = argparse.ArgumentParser(description="Normalize speaker_script.md for TTS parse (slide_id + duplicate Snn)")
    ap.add_argument("--markdown", type=Path, required=True, help="Path to .md file")
    ap.add_argument("--apply", action="store_true", help="Write in place after .bak-normalize-* backup")
    args = ap.parse_args()
    sp = args.markdown.resolve()
    if not sp.is_file():
        print(f"ERROR: missing {sp}", file=sys.stderr)
        return 1
    raw = sp.read_text(encoding="utf-8")
    out, stats = normalize_speaker_script_text(raw)
    changed = out != raw
    print(
        f"normalize: demoted_lines={stats['demoted']} merge_groups={stats['merged']} changed={changed}",
        file=sys.stderr,
    )
    if not changed:
        return 0
    if not args.apply:
        print("DRY-RUN: use --apply to write", file=sys.stderr)
        return 0
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bak = sp.parent / f"{sp.name}.bak-normalize-{ts}"
    shutil.copy2(sp, bak)
    sp.write_text(out, encoding="utf-8")
    print(f"Wrote {sp} (backup {bak})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
