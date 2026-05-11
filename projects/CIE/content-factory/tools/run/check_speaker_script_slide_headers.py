#!/usr/bin/env python3
"""Check decks/speaker_script.md for ## Snn heading hygiene (duplicates / gaps vs target_pages).

Does not replace qa_gate G; use before TTS to catch duplicate ``## S05``-style issues that skew
parse_speaker_script / TTS / narration_foundation alignment.

Exit codes: 0 = ok, 1 = violations (or missing script), 2 = bad args.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[2]
HEADING = re.compile(r"^##\s+(S\d{2})\b", re.MULTILINE)


def _load_target_pages(run_dir: Path) -> int | None:
    p = run_dir / "run.yaml"
    if not p.exists() or yaml is None:
        return None
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    v = data.get("target_pages")
    if isinstance(v, int) and v > 0:
        return v
    return None


def _script_path(run_dir: Path) -> Path:
    a = run_dir / "decks" / "speaker_script.md"
    b = run_dir / "decks" / "speaker_script_v2.md"
    if a.is_file():
        return a
    if b.is_file():
        return b
    return a


def main() -> int:
    ap = argparse.ArgumentParser(description="Check ## Snn headings in speaker_script.md for dups/gaps.")
    ap.add_argument("--run-dir", type=Path, required=True, help="runs/<id> root")
    ap.add_argument(
        "--expect",
        type=int,
        default=None,
        help="If set, require each S01..S{expect:02d} exactly once (overrides run.yaml target_pages).",
    )
    args = ap.parse_args()
    run_dir = args.run_dir.resolve()
    if not run_dir.is_dir():
        print(f"ERROR: not a directory: {run_dir}", file=sys.stderr)
        return 2

    expect = args.expect
    if expect is None:
        expect = _load_target_pages(run_dir)

    sp = _script_path(run_dir)
    if not sp.is_file():
        try:
            rel = sp.relative_to(run_dir)
        except ValueError:
            rel = sp
        print(f"ERROR: missing {rel}", file=sys.stderr)
        return 1

    text = sp.read_text(encoding="utf-8")
    ids_in_order = HEADING.findall(text)
    ctr = Counter(ids_in_order)
    dups = sorted([k for k, n in ctr.items() if n > 1])

    lines: list[str] = []
    lines.append(f"speaker_script: {sp}")
    lines.append(f"heading_count={len(ids_in_order)} unique_slides={len(ctr)}")
    if dups:
        lines.append(f"DUPLICATE_HEADINGS: {', '.join(dups)} (counts: {', '.join(f'{d}×{ctr[d]}' for d in dups)})")

    bad = bool(dups)
    if expect is not None:
        want = [f"S{i:02d}" for i in range(1, expect + 1)]
        missing = [s for s in want if ctr[s] == 0]
        wrong_count = [s for s in want if ctr[s] != 1]
        if missing:
            lines.append(f"MISSING: {', '.join(missing)}")
            bad = True
        if wrong_count:
            detail = ", ".join(f"{s}×{ctr[s]}" for s in wrong_count)
            lines.append(f"NOT_EXACTLY_ONCE: {detail}")
            bad = True

    print("\n".join(lines))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
