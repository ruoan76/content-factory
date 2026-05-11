#!/usr/bin/env python3
"""Week-1 acceptance runner for productization milestones."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]


def _run_cmd(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _risk_rank(risk: str) -> int:
    table = {"low": 0, "medium": 1, "high": 2}
    return table.get(str(risk).lower(), 2)


def _summarize_run(run_dir: Path, *, require_visual_report: bool = False) -> dict[str, Any]:
    f_report = _load_json(run_dir / "qc" / "F_report.json", {})
    visual_report_path = run_dir / "qc" / "F_visual_quality_report.json"
    visual_report = _load_json(visual_report_path, {})
    missing_visual_report = not visual_report_path.exists()
    all_passed = _load_json(run_dir / "qc" / "summary.json", {}).get("passed")
    if all_passed is None:
        all_passed = None
    visual_score = float(visual_report.get("overall_score", 0.0) or 0.0)
    visual_risk = str(visual_report.get("risk_level", "high"))
    visual_warnings = list(visual_report.get("warnings", [])) if isinstance(visual_report.get("warnings"), list) else []
    if require_visual_report and missing_visual_report:
        visual_score = 0.0
        visual_risk = "missing"
        visual_warnings = ["visual quality report missing"]
    return {
        "run_id": run_dir.name,
        "run_dir": str(run_dir),
        "qa_all_passed": bool(all_passed) if isinstance(all_passed, bool) else None,
        "f_passed": bool(f_report.get("passed", False)),
        "publishable": bool(f_report.get("publishable", False)),
        "delivery_risk_level": str(f_report.get("delivery_risk_level", "high")),
        "primary_issue": str(f_report.get("primary_issue", "unknown")),
        "warnings": list(f_report.get("warnings", [])) if isinstance(f_report.get("warnings"), list) else [],
        "visual_quality_score": visual_score,
        "visual_quality_risk_level": visual_risk,
        "visual_quality_warnings": visual_warnings,
        "missing_visual_report": missing_visual_report,
    }


def _run_validate_all(run_dir: Path) -> dict[str, Any]:
    cmd = [
        "python3",
        "tools/qa_gate.py",
        "--run-dir",
        str(run_dir),
        "--stage",
        "ALL",
        "--f-mode",
        "validate",
    ]
    cp = _run_cmd(cmd, REPO_ROOT)
    payload = {}
    if cp.stdout.strip():
        try:
            payload = json.loads(cp.stdout.splitlines()[-1])
        except Exception:
            payload = {}
    return {
        "command": " ".join(cmd),
        "exit_code": cp.returncode,
        "stdout_tail": cp.stdout[-1200:],
        "stderr_tail": cp.stderr[-1200:],
        "qa_payload": payload,
    }


def run_acceptance(run_dirs: list[Path], report_out: Path, *, require_visual_report: bool = False) -> dict[str, Any]:
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    runs: list[dict[str, Any]] = []
    for rd in run_dirs:
        validation = _run_validate_all(rd)
        summary = _summarize_run(rd, require_visual_report=require_visual_report)
        runs.append({"validation": validation, "summary": summary})

    total = len(runs)
    publishable_count = sum(1 for r in runs if r["summary"]["publishable"])
    f_pass_count = sum(1 for r in runs if r["summary"]["f_passed"])
    worst_risk = max((r["summary"]["delivery_risk_level"] for r in runs), key=_risk_rank, default="high")
    visual_scores = [float(r["summary"].get("visual_quality_score", 0.0) or 0.0) for r in runs]
    avg_visual_quality_score = round(sum(visual_scores) / total, 4) if total else 0.0
    visual_risks = [r["summary"]["visual_quality_risk_level"] for r in runs if r["summary"]["visual_quality_risk_level"] != "missing"]
    worst_visual_risk = max(visual_risks, key=_risk_rank, default=("missing" if require_visual_report else "high"))
    missing_visual_report_count = sum(1 for r in runs if r["summary"].get("missing_visual_report"))

    report = {
        "generated_at": started,
        "total_runs": total,
        "f_pass_rate": round(f_pass_count / total, 4) if total else 0.0,
        "first_pass_publishable_rate": round(publishable_count / total, 4) if total else 0.0,
        "worst_delivery_risk": worst_risk,
        "avg_visual_quality_score": avg_visual_quality_score,
        "worst_visual_quality_risk": worst_visual_risk,
        "missing_visual_report_count": missing_visual_report_count,
        "require_visual_report": bool(require_visual_report),
        "runs": runs,
    }
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Run week-1 acceptance checks for 3 runs")
    parser.add_argument("--run-dir", action="append", required=True, help="Run directory; pass this arg 3 times")
    parser.add_argument(
        "--report-out",
        default="docs/reports/week1-acceptance-report.json",
        help="Report output path relative to repo root",
    )
    parser.add_argument(
        "--require-visual-report",
        action="store_true",
        help="Mark runs without qc/F_visual_quality_report.json as missing_visual_report",
    )
    args = parser.parse_args()

    run_dirs = [Path(p).resolve() for p in args.run_dir]
    report_path = (REPO_ROOT / args.report_out).resolve()
    report = run_acceptance(run_dirs, report_path, require_visual_report=bool(args.require_visual_report))
    print(json.dumps({"report_out": str(report_path), "summary": {
        "total_runs": report["total_runs"],
        "f_pass_rate": report["f_pass_rate"],
        "first_pass_publishable_rate": report["first_pass_publishable_rate"],
        "worst_delivery_risk": report["worst_delivery_risk"],
        "avg_visual_quality_score": report["avg_visual_quality_score"],
        "worst_visual_quality_risk": report["worst_visual_quality_risk"],
        "missing_visual_report_count": report["missing_visual_report_count"],
    }}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
