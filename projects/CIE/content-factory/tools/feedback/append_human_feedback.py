#!/usr/bin/env python3
"""Append human feedback entry to runs/<id>/qc/human_feedback.json."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from datetime import datetime, timezone


def main() -> int:
    ap = argparse.ArgumentParser(description="Append human feedback to run")
    ap.add_argument("--run-id", required=True, help="Run ID")
    ap.add_argument("--run-dir", default=None, help="Run directory (alternative to --run-id)")
    ap.add_argument("--stage", required=True, choices=["A", "B", "C", "D", "E", "F", "G", "H"], help="Stage being reviewed")
    ap.add_argument("--rating", type=int, choices=[1, 2, 3, 4, 5], help="Overall rating (1-5 stars)")
    ap.add_argument("--comment", required=True, help="Feedback comment")
    ap.add_argument("--category", default="general", help="Feedback category")
    ap.add_argument("--output", default=None, help="Output file (default: runs/<id>/qc/human_feedback.json)")
    args = ap.parse_args()
    
    if args.run_dir:
        run_dir = Path(args.run_dir).resolve()
    else:
        repo_root = Path(__file__).resolve().parents[2]
        run_dir = repo_root / "runs" / args.run_id
    
    feedback_file = Path(args.output) if args.output else run_dir / "qc" / "human_feedback.json"
    feedback_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Load existing feedback or create new
    if feedback_file.exists():
        data = json.loads(feedback_file.read_text(encoding="utf-8"))
    else:
        data = {
            "run_id": run_dir.name,
            "feedback_entries": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
    
    # Append new entry
    entry = {
        "entry_id": f"fb-{len(data['feedback_entries']) + 1:03d}",
        "stage": args.stage,
        "rating": args.rating,
        "comment": args.comment,
        "category": args.category,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "recorded_by": "human"
    }
    
    data["feedback_entries"].append(entry)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # Save
    feedback_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    
    print(f"✓ Feedback appended to {feedback_file}")
    print(f"  Entry ID: {entry['entry_id']}")
    print(f"  Stage: {entry['stage']}")
    if entry['rating']:
        print(f"  Rating: {'★' * entry['rating']}{'☆' * (5 - entry['rating'])}")
    print(f"  Comment: {entry['comment'][:100]}...")
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
