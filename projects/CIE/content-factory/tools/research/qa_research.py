#!/usr/bin/env python3
"""QA for A-stage research completeness.

Blocks downstream stages when deep research artifacts are missing or too thin.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_research(run_dir: Path) -> dict[str, Any]:
    source_index = run_dir / "raw" / "source_index.json"
    deep_research = run_dir / "raw" / "notes" / "deep_research.md"
    raw_sources_dir = run_dir / "raw" / "sources"

    blockers: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {}

    if not source_index.exists():
        blockers.append("missing raw/source_index.json")
        return {
            "stage": "A",
            "passed": False,
            "blockers": blockers,
            "warnings": warnings,
            "metrics": metrics,
            "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }

    idx = load_json(source_index)
    sources = idx.get("sources") if isinstance(idx.get("sources"), list) else []
    metrics["source_count"] = len(sources)

    by_type: dict[str, int] = {}
    for s in sources:
        t = str(s.get("type", "")).strip().lower()
        if not t:
            t = "unknown"
        by_type[t] = by_type.get(t, 0) + 1
    metrics["source_types"] = by_type

    # Optional signal (non-blocking): social recency coverage.
    social_type_keys = {
        "social",
        "x",
        "twitter",
        "reddit",
        "youtube",
        "tiktok",
        "instagram",
        "hackernews",
        "polymarket",
    }
    social_source_count = sum(v for k, v in by_type.items() if k in social_type_keys)
    metrics["social_signal"] = {
        "used": social_source_count > 0,
        "source_count": social_source_count,
        "source_types": sorted([k for k in by_type.keys() if k in social_type_keys]),
    }

    # Hard gate: enough breadth + official record anchor + research/context anchor.
    if len(sources) < 5:
        blockers.append("source_count < 5")
    if by_type.get("official_record", 0) < 1:
        blockers.append("missing official_record source")
    if by_type.get("research", 0) < 1:
        warnings.append("missing research source (recommended >=1)")

    if not deep_research.exists():
        blockers.append("missing raw/notes/deep_research.md")
    else:
        txt = deep_research.read_text(encoding="utf-8")
        metrics["deep_research_chars"] = len(txt)
        metrics["social_signal"]["evidence_in_notes"] = (
            "last30days" in txt.lower() or "社媒" in txt or "平台讨论" in txt
        )
        # Minimal structure gate for "做透": must include boundaries/caveats.
        required_sections = [
            "核心事实",
            "可比性",
            "技术拆解",
            "产业意义",
            "表述规范",
        ]
        missing_sections = [sec for sec in required_sections if sec not in txt]
        if missing_sections:
            blockers.append(f"deep_research missing sections: {', '.join(missing_sections)}")

    source_snapshots = []
    if raw_sources_dir.exists():
        source_snapshots = sorted(raw_sources_dir.glob("*.md"))
    metrics["source_snapshot_count"] = len(source_snapshots)
    if len(source_snapshots) < 3:
        warnings.append("raw/sources/*.md snapshots < 3 (recommended)")
    if social_source_count == 0:
        warnings.append("social recency signal not found (optional; recommended for hot-topic/public-opinion tasks)")

    return {
        "stage": "A",
        "passed": len(blockers) == 0,
        "blockers": blockers,
        "warnings": warnings,
        "metrics": metrics,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def main() -> int:
    p = argparse.ArgumentParser(description="QA A-stage deep research completeness")
    p.add_argument("--run-dir", required=True)
    args = p.parse_args()

    run_dir = Path(args.run_dir).resolve()
    report = check_research(run_dir)
    out = run_dir / "qc" / "A_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
