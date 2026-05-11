#!/usr/bin/env python3
"""Validate qc/*_llm_review.json against llm_article_review_report.schema.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "skills" / "_shared" / "schemas" / "llm_article_review_report.schema.json"

def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _discover_paths(qc_dir: Path) -> list[Path]:
    found: list[Path] = []
    for name in ("B_llm_review.json", "A_llm_review.json"):
        p = qc_dir / name
        if p.is_file():
            found.append(p)
    for f in sorted(qc_dir.glob("C_llm_review*.json")):
        if f.is_file():
            found.append(f)
    return found


def validate_one(path: Path, schema: dict[str, Any], jsonschema_module: Any) -> str | None:
    try:
        data = _load_json(path)
    except json.JSONDecodeError as e:
        return f"{path}: invalid JSON ({e})"
    try:
        jsonschema_module.validate(instance=data, schema=schema)
    except jsonschema_module.ValidationError as e:
        loc = "/".join(str(p) for p in e.absolute_path) if e.absolute_path else ""
        return f"{path}: {e.message} (at {loc})"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=None, help="runs/<run_id>; discovers qc/*.json when used without --path")
    parser.add_argument(
        "--path",
        type=Path,
        nargs="*",
        default=None,
        help="One or more review JSON files to validate (if set, --run-dir optional)",
    )
    args = parser.parse_args()

    try:
        import jsonschema
    except ImportError:
        print("Install jsonschema: pip install jsonschema", file=sys.stderr)
        return 2

    schema = _load_json(SCHEMA_PATH)
    paths: list[Path] = []
    if args.path:
        paths = [p.resolve() for p in args.path]
    else:
        if not args.run_dir:
            print("Provide --run-dir or --path", file=sys.stderr)
            return 2
        run_dir = args.run_dir.resolve()
        if not run_dir.is_dir():
            print(f"Not a directory: {run_dir}", file=sys.stderr)
            return 2
        qc_dir = run_dir / "qc"
        if not qc_dir.is_dir():
            print(f"No qc dir: {qc_dir}", file=sys.stderr)
            return 2
        paths = _discover_paths(qc_dir)

    if not paths:
        print("No LLM review JSON files found (expected qc/B_llm_review.json, qc/A_llm_review.json, qc/C_llm_review*.json)")
        return 0

    failed = False
    for p in paths:
        if not p.is_file():
            print(f"Missing: {p}", file=sys.stderr)
            failed = True
            continue
        err = validate_one(p, schema, jsonschema)
        if err:
            print(err, file=sys.stderr)
            failed = True
        else:
            rel = p.relative_to(REPO_ROOT) if p.is_relative_to(REPO_ROOT) else p
            print(f"OK: {rel}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
