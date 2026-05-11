#!/usr/bin/env python3
"""Single entry for startup gating: apply token -> qa_gate(A)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run startup gate workflow with one command")
    parser.add_argument("--run-dir", required=True, help="Path to runs/<run_id>")
    parser.add_argument("--user-token", required=True, help="User reply token for this step")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()

    steps = [
        [
            sys.executable,
            str(REPO_ROOT / "tools" / "run" / "apply_startup_token.py"),
            "--run-dir",
            str(run_dir),
            "--user-token",
            args.user_token,
        ],
        [
            sys.executable,
            str(REPO_ROOT / "tools" / "qa_gate.py"),
            "--run-dir",
            str(run_dir),
            "--stage",
            "A",
        ],
    ]

    for idx, cmd in enumerate(steps, start=1):
        cp = run_cmd(cmd)
        if cp.stdout.strip():
            print(cp.stdout.strip())
        if cp.returncode != 0:
            if cp.stderr.strip():
                print(cp.stderr.strip(), file=sys.stderr)
            print(f"startup_gate failed at step {idx}", file=sys.stderr)
            return cp.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
