#!/usr/bin/env python3
"""Merge adjacent duplicate ``## Snn`` sections in decks/speaker_script.md (stub + full pattern).

Typical G-semantic glitch: a stub block ``## S05:\\n\\n**口播正文**\\n\\n`` immediately followed by
``## S05: Real title`` + body (sometimes without a second ``**口播正文**`` line). This tool collapses
each run of same slide id into one section: best title (longest non-empty subtitle) + lines between
title and ``**口播正文**`` (e.g. ``> slide_id:``) + concatenated bodies. Preamble before the first ``## S01`` is preserved.

Default: dry-run (no write). Use ``--apply`` to write after ``.bak-merge-<UTC>`` backup.

Exit: 0 always in dry-run if parse ok; 0 if --apply ok; 1 on missing file / nothing to do with apply; 2 bad args.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

HEAD_START = re.compile(r"^## (S\d{2})\b[^\n]*$", re.MULTILINE)
FIRST_LINE = re.compile(r"^## (S\d{2})\b(?:\s*:\s*(.*))?$")


def _script_path(run_dir: Path) -> Path:
    a = run_dir / "decks" / "speaker_script.md"
    b = run_dir / "decks" / "speaker_script_v2.md"
    if a.is_file():
        return a
    if b.is_file():
        return b
    return a


def _split_preamble_and_sections(text: str) -> tuple[str, list[str]]:
    """Return (preamble, list of section strings each starting with ## Snn)."""
    m = HEAD_START.search(text)
    if not m:
        return text, []
    preamble = text[: m.start()]
    rest = text[m.start() :]
    parts = re.split(r"(?=^## S\d{2}\b)", rest, flags=re.MULTILINE)
    # first part should be non-empty and start with ##
    sections = [p for p in parts if p.strip() and p.lstrip().startswith("##")]
    return preamble, sections


def _extract_title_line(section: str) -> tuple[str, str]:
    """Return (sid, subtitle) from first line of section."""
    first = section.strip().splitlines()[0] if section.strip() else ""
    m = FIRST_LINE.match(first.strip())
    if not m:
        return "", ""
    sid = m.group(1)
    sub = (m.group(2) or "").strip()
    return sid, sub


def _extract_prefix_before_script(section: str) -> str:
    """Lines between the title and the first ``**口播正文**`` (e.g. ``> slide_id:``). Empty if no marker."""
    lines = section.splitlines()
    if not lines:
        return ""
    i = 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    script_idx: int | None = None
    for j in range(i, len(lines)):
        if lines[j].strip().startswith("**口播正文"):
            script_idx = j
            break
    if script_idx is None:
        return ""
    prefix_lines = lines[i:script_idx]
    while prefix_lines and not prefix_lines[-1].strip():
        prefix_lines.pop()
    while prefix_lines and not prefix_lines[0].strip():
        prefix_lines.pop(0)
    return "\n".join(prefix_lines).strip()


def _extract_body(section: str) -> str:
    """Body: after **口播正文** (optional :), else non-heading lines after title line."""
    lines = section.splitlines()
    if not lines:
        return ""
    # skip first line (## ...)
    i = 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    body_start = None
    for j in range(i, len(lines)):
        s = lines[j].strip()
        if s.startswith("**口播正文"):
            body_start = j + 1
            break
    if body_start is not None:
        body_lines = lines[body_start:]
    else:
        body_lines = lines[i:]
    # trim trailing --- and blank
    out: list[str] = []
    for ln in body_lines:
        if ln.strip() == "---" and not out:
            continue
        out.append(ln)
    while out and not out[-1].strip():
        out.pop()
    while out and out[-1].strip() == "---":
        out.pop()
        while out and not out[-1].strip():
            out.pop()
    return "\n".join(out).strip()


def merge_duplicate_headers_in_text(text: str) -> tuple[str, int, list[str]]:
    """Return (merged_text, merge_group_count, log_lines). Demote ``## slide_id`` should run first if present."""
    preamble, sections = _split_preamble_and_sections(text)
    if not sections:
        return text, 0, []

    sequence: list[tuple[str, str]] = []
    for sec in sections:
        sid, _ = _extract_title_line(sec)
        if not sid:
            return text, 0, []
        sequence.append((sid, sec))

    collapsed: list[str] = []
    merges = 0
    msgs: list[str] = []
    i = 0
    while i < len(sequence):
        sid, chunk = sequence[i]
        group = [chunk]
        j = i + 1
        while j < len(sequence) and sequence[j][0] == sid:
            group.append(sequence[j][1])
            j += 1
        if len(group) > 1:
            merges += 1
            msgs.append(f"merge {sid}: {len(group)} chunks -> 1")
            collapsed.append(_merge_group(sid, group))
        else:
            collapsed.append(group[0].rstrip() + "\n\n")
        i = j

    out = preamble + "".join(collapsed)
    out = out.rstrip() + "\n"
    return out, merges, msgs


def _merge_group(sid: str, sections: list[str]) -> str:
    titles: list[str] = []
    bodies: list[str] = []
    prefix_parts: list[str] = []
    for sec in sections:
        _, sub = _extract_title_line(sec)
        if sub:
            titles.append(sub)
        pfx = _extract_prefix_before_script(sec)
        if pfx:
            prefix_parts.append(pfx)
        b = _extract_body(sec)
        if b:
            bodies.append(b)
    best_title = ""
    for t in titles:
        if len(t) > len(best_title):
            best_title = t
    ordered_prefixes: list[str] = []
    seen: set[str] = set()
    for p in prefix_parts:
        if p not in seen:
            seen.add(p)
            ordered_prefixes.append(p)
    merged_prefix = "\n\n".join(ordered_prefixes)
    merged_body = "\n\n".join(bodies) if bodies else ""
    if best_title:
        head = f"## {sid}: {best_title}"
    else:
        head = f"## {sid}:"
    if merged_prefix:
        block = f"{head}\n\n{merged_prefix}\n\n**口播正文**  \n{merged_body}\n\n---\n\n"
    else:
        block = f"{head}\n\n**口播正文**  \n{merged_body}\n\n---\n\n"
    return block


def main() -> int:
    ap = argparse.ArgumentParser(description="Merge duplicate ## Snn stub+full sections in speaker_script.md")
    loc = ap.add_mutually_exclusive_group(required=True)
    loc.add_argument("--run-dir", type=Path, help="runs/<id>；默认 decks/speaker_script.md")
    loc.add_argument("--markdown", type=Path, help="任意口播 .md（与 --run-dir 二选一）")
    ap.add_argument("--apply", action="store_true", help="Write merged file after timestamped .bak-merge-* backup")
    args = ap.parse_args()
    if args.markdown is not None:
        sp = args.markdown.resolve()
    else:
        sp = _script_path(args.run_dir.resolve())
    if not sp.is_file():
        print(f"ERROR: missing {sp}", file=sys.stderr)
        return 1

    text = sp.read_text(encoding="utf-8")
    out, merges, msgs = merge_duplicate_headers_in_text(text)
    for m in msgs:
        print(m, file=sys.stderr)

    if merges == 0:
        print("No duplicate ## Snn runs to merge.")
        if args.apply:
            return 0
        return 0

    if not args.apply:
        print(f"DRY-RUN: would merge {merges} slide id(s); use --apply to write {sp}")
        return 0

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bak = sp.parent / f"{sp.name}.bak-merge-{ts}"
    shutil.copy2(sp, bak)
    sp.write_text(out, encoding="utf-8")
    print(f"Wrote {sp} (backup {bak})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
