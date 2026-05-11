"""qa_gate: optional llm_review_enforce integration (defaults.yaml merge via run.yaml)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import qa_gate

_MIN_B = {
    "run_id": "t-run",
    "stage": "B",
    "prompt_version": "2026-05-08-article-review-v2",
    "issues": [],
}
_MIN_A = {
    "run_id": "t-run",
    "stage": "A",
    "prompt_version": "2026-05-08-article-review-v2",
    "issues": [],
}
_MIN_C = {
    "run_id": "t-run",
    "stage": "C",
    "prompt_version": "2026-05-08-article-review-v2",
    "issues": [],
}


def _c_monkeys(monkeypatch):
    monkeypatch.setattr(qa_gate, "run_content_integrity_check", lambda *_: None)
    monkeypatch.setattr(qa_gate, "sync_article_json_binding", lambda *_: {"skipped": True})


def test_llm_review_blocks_c_when_enforced_and_files_missing(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "A_report.json").write_text(json.dumps({"passed": True}), encoding="utf-8")
    (run_dir / "run.yaml").write_text(
        "run_id: t-run\nqa:\n  llm_review_enforce: true\n  llm_review_stages: [B, A, C]\n",
        encoding="utf-8",
    )
    _c_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "C", None)
    llm = [c for c in r["checks"] if c["name"] == "qa.llm_review_artifacts"]
    assert len(llm) == 1
    assert llm[0]["passed"] is False
    assert r["passed"] is False


def test_llm_review_passes_c_when_enforced_and_files_present(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    qc = run_dir / "qc"
    qc.mkdir(parents=True)
    (qc / "A_report.json").write_text(json.dumps({"passed": True}), encoding="utf-8")
    (qc / "B_llm_review.json").write_text(json.dumps(_MIN_B), encoding="utf-8")
    (qc / "A_llm_review.json").write_text(json.dumps(_MIN_A), encoding="utf-8")
    (qc / "C_llm_review.json").write_text(json.dumps(_MIN_C), encoding="utf-8")
    (run_dir / "run.yaml").write_text(
        "run_id: t-run\nqa:\n  llm_review_enforce: true\n  llm_review_stages: [B, A, C]\n",
        encoding="utf-8",
    )
    _c_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "C", None)
    llm = [c for c in r["checks"] if c["name"] == "qa.llm_review_artifacts"]
    assert len(llm) == 1
    assert llm[0]["passed"] is True


def test_llm_review_blocks_a_when_enforced_and_b_missing(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "run.yaml").write_text(
        "run_id: t-run\nqa:\n  llm_review_enforce: true\n  llm_review_stages: [B, A, C]\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(qa_gate, "check_startup_card", lambda *_: {"passed": True, "report": "", "details": {}})

    def _fake_run(cmd: list[str]) -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(qa_gate, "run", _fake_run)

    def _fake_load_json(path: Path) -> dict:
        if path.name == "A_report.json":
            return {"passed": True}
        return {}

    monkeypatch.setattr(qa_gate, "load_json", _fake_load_json)
    r = qa_gate.gate(run_dir, "A", None)
    llm = [c for c in r["checks"] if c["name"] == "qa.llm_review_artifacts"]
    assert len(llm) == 1
    assert llm[0]["passed"] is False
    assert r["passed"] is False


def test_llm_review_skipped_when_enforce_false(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "A_report.json").write_text(json.dumps({"passed": True}), encoding="utf-8")
    (run_dir / "run.yaml").write_text(
        "run_id: t-run\nqa:\n  llm_review_enforce: false\n  llm_review_stages: [B, A, C]\n",
        encoding="utf-8",
    )
    _c_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "C", None)
    llm = [c for c in r["checks"] if c["name"] == "qa.llm_review_artifacts"]
    assert len(llm) == 1
    assert llm[0]["passed"] is True
    assert llm[0]["details"].get("skipped") is True
