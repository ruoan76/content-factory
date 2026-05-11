#!/usr/bin/env python3
"""Backward-compatible wrapper around qa_content_integrity."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools.content.qa_content_integrity import PROFILES, analyze


def main() -> int:
    parser = argparse.ArgumentParser(description="Compatibility wrapper for article integrity QA")
    parser.add_argument("--article", required=True, help="Path to markdown article")
    parser.add_argument("--report", required=True, help="Path to output JSON report")
    args = parser.parse_args()

    article_path = Path(args.article).resolve()
    report_path = Path(args.report).resolve()
    md = article_path.read_text(encoding="utf-8")
    result = analyze(md, PROFILES["longform"])
    result["profile"] = "longform"
    result["compat_mode"] = "qa_article_integrity"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
