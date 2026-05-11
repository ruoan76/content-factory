#!/usr/bin/env python3
"""Validate runs/<id>/themes/theme_candidates.json against schema + consistency rules."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "skills" / "_shared" / "schemas" / "theme_candidates.schema.json"


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def consistency_errors(data: dict[str, Any]) -> list[str]:
    """Only applies to modern ``candidates`` + ``selected_theme_id`` shape (see schema oneOf)."""
    if "candidates" not in data:
        return []
    errs: list[str] = []
    cands = data.get("candidates")
    if not isinstance(cands, list):
        return ["candidates must be a list"]
    selected = [c for c in cands if isinstance(c, dict) and c.get("selected") is True]
    if len(selected) != 1:
        errs.append(f"expected exactly one candidate with selected=true, got {len(selected)}")
    sel_id = data.get("selected_theme_id")
    if not isinstance(sel_id, str) or not sel_id.strip():
        errs.append("selected_theme_id must be a non-empty string")
        return errs
    sel_id = sel_id.strip()
    ids = {str(c.get("theme_id", "")).strip() for c in cands if isinstance(c, dict)}
    ids.discard("")
    if sel_id not in ids:
        errs.append(f"selected_theme_id {sel_id!r} not found in candidates[].theme_id")
    if len(selected) == 1:
        tid = str(selected[0].get("theme_id", "")).strip()
        if tid and sel_id != tid:
            errs.append(f"selected_theme_id {sel_id!r} != sole selected candidate's theme_id {tid!r}")
    return errs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=None, help="runs/<run_id>")
    parser.add_argument(
        "--json",
        type=Path,
        default=None,
        help="Path to theme_candidates.json; if relative, requires --run-dir as base",
    )
    args = parser.parse_args()
    if args.json:
        jp = args.json
        if jp.is_absolute():
            path = jp.resolve()
        else:
            if args.run_dir:
                rd = args.run_dir.resolve()
                if not rd.is_dir():
                    print(f"Not a directory: {rd}", file=sys.stderr)
                    return 2
                path = (rd / jp).resolve()
            else:
                path = (Path.cwd() / jp).resolve()
    else:
        if not args.run_dir:
            print("Provide --run-dir or --json", file=sys.stderr)
            return 2
        run_dir = args.run_dir.resolve()
        if not run_dir.is_dir():
            print(f"Not a directory: {run_dir}", file=sys.stderr)
            return 2
        path = (run_dir / "themes" / "theme_candidates.json").resolve()
    if not path.is_file():
        print(f"Missing file: {path}", file=sys.stderr)
        return 2
    try:
        import jsonschema
    except ImportError:
        print("Install jsonschema: pip install jsonschema", file=sys.stderr)
        return 2

    data = _load_json(path)
    schema = _load_json(SCHEMA_PATH)
    try:
        jsonschema.validate(instance=data, schema=schema)
    except jsonschema.ValidationError as e:
        print(f"Schema validation failed: {e.message}", file=sys.stderr)
        if e.absolute_path:
            print(f"  at: {'/'.join(str(p) for p in e.absolute_path)}", file=sys.stderr)
        return 1

    extra = consistency_errors(data)
    if extra:
        for line in extra:
            print(f"Consistency: {line}", file=sys.stderr)
        return 1

    rel = path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path
    if "candidates" in data:
        print(f"OK: {rel} (modern candidates+selected)")
    else:
        print(f"OK: {rel} (legacy themes[]; consistency checks skipped)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
