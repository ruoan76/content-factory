#!/usr/bin/env python3
"""H-SUB-01: find *.srt under runs/ whose content looks like JSON (misnamed)."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def _looks_like_srt_header(text: str) -> bool:
    """Heuristic: first non-empty lines resemble SRT index + arrow timeline."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        return False
    if lines[0].isdigit() and "-->" in lines[1]:
        return True
    # Some files start with BOM + digit
    if lines[0].lstrip("\ufeff").isdigit() and len(lines) > 1 and "-->" in lines[1]:
        return True
    return bool(re.search(r"\d{1,2}:\d{2}:\d{2}[,.]\d{3}\s*-->\s*\d{1,2}:\d{2}:\d{2}[,.]\d{3}", text[:2000]))


def _looks_like_json(text: str) -> bool:
    s = text.lstrip("\ufeff \t\n\r")
    if not s:
        return False
    if s[0] not in "{[":
        return False
    try:
        json.loads(s)
        return True
    except json.JSONDecodeError:
        return False


def scan_file(path: Path, *, max_read: int = 65536) -> str | None:
    try:
        raw = path.read_bytes()[:max_read]
    except OSError:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
    if _looks_like_srt_header(text):
        return None
    if _looks_like_json(text):
        return "json_content"
    return None


def main() -> int:
    p = argparse.ArgumentParser(description="Scan .srt files that contain JSON (misnamed)")
    p.add_argument(
        "--runs-root",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "runs",
        help="Root directory to scan (default: repo runs/)",
    )
    p.add_argument(
        "--fix-suggest",
        action="store_true",
        help="Print suggested .json path for each hit (no writes)",
    )
    args = p.parse_args()
    root: Path = args.runs_root.resolve()
    if not root.is_dir():
        print(f"Not a directory: {root}")
        return 1

    hits: list[Path] = []
    for srt in root.rglob("*.srt"):
        reason = scan_file(srt)
        if reason:
            hits.append(srt)

    hits.sort(key=lambda x: str(x))
    for h in hits:
        try:
            rel = h.relative_to(Path.cwd())
        except ValueError:
            rel = h
        print(str(rel))
        if args.fix_suggest:
            suggested = h.with_suffix(".json")
            print(f"  suggest: mv {h} {suggested}")

    print(f"\nTotal misnamed (json-in-srt): {len(hits)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
