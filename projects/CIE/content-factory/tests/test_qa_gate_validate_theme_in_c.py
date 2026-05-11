"""qa_gate C-stage optional validate_theme_in_c integration."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import qa_gate


def _c_monkeys(monkeypatch):
    monkeypatch.setattr(qa_gate, "run_content_integrity_check", lambda *_: None)
    monkeypatch.setattr(qa_gate, "sync_article_json_binding", lambda *_: {"skipped": True})


def test_validate_theme_in_c_off_by_default(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "A_report.json").write_text(json.dumps({"passed": True}), encoding="utf-8")
    (run_dir / "run.yaml").write_text("qa:\n  llm_review_enforce: false\n", encoding="utf-8")
    _c_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "C", None)
    names = {c["name"] for c in r["checks"]}
    assert "qa.theme_candidates_validate" not in names


def test_validate_theme_in_c_skipped_when_no_theme_file(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "A_report.json").write_text(json.dumps({"passed": True}), encoding="utf-8")
    (run_dir / "run.yaml").write_text(
        "qa:\n  llm_review_enforce: false\n  validate_theme_in_c: true\n", encoding="utf-8"
    )
    _c_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "C", None)
    theme_checks = [c for c in r["checks"] if c["name"] == "qa.theme_candidates_validate"]
    assert len(theme_checks) == 1
    assert theme_checks[0]["passed"] is True
    assert theme_checks[0]["details"].get("skipped") is True


def test_validate_theme_in_c_not_run_when_a_failed(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "A_report.json").write_text(json.dumps({"passed": False}), encoding="utf-8")
    (run_dir / "themes").mkdir(parents=True)
    bad = {
        "candidates": [
            {"theme_id": "a", "title": "A", "selected": True},
            {"theme_id": "b", "title": "B", "selected": True},
        ],
        "selected_theme_id": "a",
    }
    (run_dir / "themes" / "theme_candidates.json").write_text(json.dumps(bad), encoding="utf-8")
    (run_dir / "run.yaml").write_text(
        "qa:\n  llm_review_enforce: false\n  validate_theme_in_c: true\n", encoding="utf-8"
    )
    _c_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "C", None)
    assert "qa.theme_candidates_validate" not in {c["name"] for c in r["checks"]}


def test_validate_theme_in_c_fails_on_invalid_modern(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "themes").mkdir(parents=True)
    (run_dir / "qc" / "A_report.json").write_text(json.dumps({"passed": True}), encoding="utf-8")
    bad = {
        "candidates": [
            {"theme_id": "a", "title": "A", "selected": True},
            {"theme_id": "b", "title": "B", "selected": True},
        ],
        "selected_theme_id": "a",
    }
    (run_dir / "themes" / "theme_candidates.json").write_text(json.dumps(bad), encoding="utf-8")
    (run_dir / "run.yaml").write_text(
        "qa:\n  llm_review_enforce: false\n  validate_theme_in_c: true\n", encoding="utf-8"
    )
    _c_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "C", None)
    theme_checks = [c for c in r["checks"] if c["name"] == "qa.theme_candidates_validate"]
    assert len(theme_checks) == 1
    assert theme_checks[0]["passed"] is False
    assert r["passed"] is False


def test_validate_theme_in_c_passes_valid_modern(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "themes").mkdir(parents=True)
    (run_dir / "qc" / "A_report.json").write_text(json.dumps({"passed": True}), encoding="utf-8")
    good = {
        "candidates": [
            {"theme_id": "a", "title": "A", "selected": True},
            {"theme_id": "b", "title": "B", "selected": False},
        ],
        "selected_theme_id": "a",
    }
    (run_dir / "themes" / "theme_candidates.json").write_text(json.dumps(good), encoding="utf-8")
    (run_dir / "run.yaml").write_text(
        "qa:\n  llm_review_enforce: false\n  validate_theme_in_c: true\n", encoding="utf-8"
    )
    _c_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "C", None)
    theme_checks = [c for c in r["checks"] if c["name"] == "qa.theme_candidates_validate"]
    assert len(theme_checks) == 1
    assert theme_checks[0]["passed"] is True
