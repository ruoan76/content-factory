"""Tests for tools/run/validate_llm_article_review.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "tools" / "run" / "validate_llm_article_review.py"


def _run(*args: str) -> tuple[int, str, str]:
    cp = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    return cp.returncode, cp.stdout, cp.stderr


def _minimal_valid() -> dict:
    return {
        "run_id": "t",
        "stage": "C",
        "prompt_version": "v0-test",
        "issues": [],
    }


@pytest.mark.skipif(not SCRIPT.is_file(), reason="script missing")
def test_validate_minimal_review_json_passes(tmp_path: Path):
    p = tmp_path / "C_llm_review.json"
    p.write_text(json.dumps(_minimal_valid(), ensure_ascii=False), encoding="utf-8")
    rc, out, err = _run("--path", str(p))
    assert rc == 0, err
    assert "OK:" in out


@pytest.mark.skipif(not SCRIPT.is_file(), reason="script missing")
def test_validate_missing_issues_fails(tmp_path: Path):
    p = tmp_path / "bad.json"
    p.write_text(json.dumps({"run_id": "x", "stage": "C", "prompt_version": "v"}), encoding="utf-8")
    rc, _, err = _run("--path", str(p))
    assert rc == 1
    assert "issues" in err.lower() or "required" in err.lower()
