"""Validate runs/<id>/assets/data_report/asset_manifest.json for data-report interpretation runs."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

try:
    import jsonschema
except ImportError as exc:  # pragma: no cover
    raise SystemExit("Missing dependency: jsonschema") from exc

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "skills" / "_shared" / "schemas" / "data_report_asset_manifest.schema.json"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_manifest(
    run_dir: Path,
    deck: dict[str, Any] | None,
    *,
    chart_files_required: bool,
) -> tuple[list[str], list[str]]:
    """Return (blocking_issues, warnings)."""
    blocking: list[str] = []
    warnings: list[str] = []
    manifest_path = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if not manifest_path.is_file():
        return blocking, warnings

    try:
        data = load_json(manifest_path)
    except Exception as exc:
        blocking.append(f"data_report asset_manifest.json parse error: {exc}")
        return blocking, warnings

    if SCHEMA_PATH.exists():
        try:
            jsonschema.validate(instance=data, schema=load_json(SCHEMA_PATH))
        except jsonschema.ValidationError as exc:
            blocking.append(f"data_report asset_manifest schema: {exc.message}")

    slides_manifest = data.get("slides")
    if not isinstance(slides_manifest, list):
        blocking.append("data_report asset_manifest: slides must be an array")
        return blocking, warnings

    if len(slides_manifest) == 0:
        warnings.append("data_report asset_manifest: slides array is empty (no chart bindings yet)")

    slide_ids_deck = set()
    if deck and isinstance(deck.get("slides"), list):
        for sl in deck["slides"]:
            sid = str((sl or {}).get("slide_id", "")).strip()
            if sid:
                slide_ids_deck.add(sid)

    seen_m: set[str] = set()
    for i, row in enumerate(slides_manifest):
        if not isinstance(row, dict):
            warnings.append(f"data_report asset_manifest slides[{i}]: expected object, skipped")
            continue
        sid = str(row.get("slide_id", "")).strip()
        if not sid:
            blocking.append(f"data_report asset_manifest slides[{i}]: missing slide_id")
            continue
        if sid in seen_m:
            warnings.append(f"data_report asset_manifest: duplicate slide_id {sid}")
        seen_m.add(sid)
        if slide_ids_deck and sid not in slide_ids_deck:
            warnings.append(f"data_report asset_manifest: slide_id {sid} not found in decks/slides.json")

        chart = str(row.get("chart", "")).strip()
        if not chart:
            warnings.append(f"data_report asset_manifest {sid}: missing chart path")
            continue
        p = (run_dir / chart).resolve()
        try:
            p.relative_to(run_dir.resolve())
        except ValueError:
            blocking.append(f"data_report asset_manifest {sid}: chart path escapes run_dir: {chart}")
            continue
        if not p.is_file():
            msg = f"data_report asset_manifest {sid}: chart file missing: {chart}"
            if chart_files_required:
                blocking.append(msg)
            else:
                warnings.append(msg)

    return blocking, warnings


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Validate data_report asset_manifest.json")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument(
        "--strict-files",
        action="store_true",
        help="Treat missing chart files as errors (exit 1)",
    )
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    deck_path = run_dir / "decks" / "slides.json"
    deck = load_json(deck_path) if deck_path.is_file() else None
    block, warn = check_manifest(run_dir, deck, chart_files_required=bool(args.strict_files))
    print(json.dumps({"passed": len(block) == 0, "blocking_issues": block, "warnings": warn}, ensure_ascii=False, indent=2))
    return 0 if not block else 1


if __name__ == "__main__":
    raise SystemExit(main())
