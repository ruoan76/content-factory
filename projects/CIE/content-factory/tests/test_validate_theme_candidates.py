"""Tests for tools/run/validate_theme_candidates.py consistency helpers."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _run_cli(run_dir: Path) -> tuple[int, str, str]:
    cmd = [
        sys.executable,
        str(REPO_ROOT / "tools" / "run" / "validate_theme_candidates.py"),
        "--run-dir",
        str(run_dir),
    ]
    cp = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True)
    return cp.returncode, cp.stdout, cp.stderr


def test_validate_theme_ch05_passes():
    run_dir = REPO_ROOT / "runs" / "2026-05-08_daodejing-ddj-ch05"
    if not (run_dir / "themes" / "theme_candidates.json").is_file():
        pytest.skip("fixture run missing")
    rc, out, err = _run_cli(run_dir)
    assert rc == 0, err
    assert "OK:" in out
    assert "modern" in out


def test_validate_theme_demo_legacy_passes():
    run_dir = REPO_ROOT / "runs" / "demo_run"
    if not (run_dir / "themes" / "theme_candidates.json").is_file():
        pytest.skip("demo_run missing")
    rc, out, err = _run_cli(run_dir)
    assert rc == 0, err
    assert "legacy" in out


def test_consistency_two_selected_fails(tmp_path: Path):
    from tools.run.validate_theme_candidates import consistency_errors

    bad = {
        "candidates": [
            {"theme_id": "A", "title": "a", "selected": True},
            {"theme_id": "B", "title": "b", "selected": True},
        ],
        "selected_theme_id": "A",
    }
    errs = consistency_errors(bad)
    assert any("exactly one" in e.lower() for e in errs)
