"""qa_gate G-stage optional slide_semantic integration."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import qa_gate


def _minimal_g_monkeys(monkeypatch):
    monkeypatch.setattr(
        qa_gate,
        "check_speaker_script_format",
        lambda _: {"name": "qa.speaker_script", "passed": True, "report": "ok"},
    )
    monkeypatch.setattr(qa_gate, "run_content_integrity_check", lambda *_: None)
    monkeypatch.setattr(qa_gate, "run_speaker_content_check", lambda *_: None)


def test_slide_semantic_off_by_default(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "speaker_script.md").write_text("x", encoding="utf-8")
    _minimal_g_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "G", None)
    assert r["passed"] is True
    assert "qa.slide_semantic" not in {c["name"] for c in r["checks"]}


def test_slide_semantic_in_g_blocks_without_json(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "speaker_script.md").write_text("x", encoding="utf-8")
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "run.yaml").write_text("qa:\n  slide_semantic_in_g: true\n", encoding="utf-8")
    _minimal_g_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "G", None)
    assert "qa.slide_semantic" in {c["name"] for c in r["checks"]}
    assert r["passed"] is False


def test_slide_semantic_relaxed_without_manifest(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "speaker_script.md").write_text("x", encoding="utf-8")
    sem = run_dir / "qc" / "slide_semantic"
    sem.mkdir(parents=True)
    (sem / "S01.json").write_text(
        json.dumps({"slide_id": "S01", "interpret_lite": {"numbers_grounding_ok": True}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (run_dir / "run.yaml").write_text(
        "qa:\n  slide_semantic_in_g: true\n  slide_semantic_strict_manifest: false\n",
        encoding="utf-8",
    )
    _minimal_g_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "G", None)
    sem_chk = next(c for c in r["checks"] if c["name"] == "qa.slide_semantic")
    assert sem_chk["passed"] is True
    assert r["passed"] is True


def test_slide_semantic_strict_requires_manifest(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "speaker_script.md").write_text("x", encoding="utf-8")
    sem = run_dir / "qc" / "slide_semantic"
    sem.mkdir(parents=True)
    (sem / "S01.json").write_text(
        json.dumps({"slide_id": "S01", "interpret_lite": {"numbers_grounding_ok": True}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (run_dir / "run.yaml").write_text("qa:\n  slide_semantic_in_g: true\n", encoding="utf-8")
    _minimal_g_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "G", None)
    sem_chk = next(c for c in r["checks"] if c["name"] == "qa.slide_semantic")
    assert sem_chk["passed"] is False
    assert r["passed"] is False


def test_slide_semantic_fail_on_degraded_in_yaml(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "speaker_script.md").write_text("x", encoding="utf-8")
    sem = run_dir / "qc" / "slide_semantic"
    sem.mkdir(parents=True)
    (sem / "S01.json").write_text(
        '{"slide_id": "S01", "interpret_lite": {"numbers_grounding_ok": true}, "flags": {"degraded": true}}\n',
        encoding="utf-8",
    )
    (run_dir / "run.yaml").write_text(
        "qa:\n"
        "  slide_semantic_in_g: true\n"
        "  slide_semantic_strict_manifest: false\n"
        "  slide_semantic_fail_on_degraded: true\n",
        encoding="utf-8",
    )
    _minimal_g_monkeys(monkeypatch)
    r = qa_gate.gate(run_dir, "G", None)
    assert r["passed"] is False
    sem_chk = next(c for c in r["checks"] if c["name"] == "qa.slide_semantic")
    assert sem_chk["passed"] is False


def test_state_G_semantic_on_pass(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "speaker_script.md").write_text("x", encoding="utf-8")
    sem = run_dir / "qc" / "slide_semantic"
    sem.mkdir(parents=True)
    (sem / "S01.json").write_text(
        json.dumps({"slide_id": "S01", "interpret_lite": {"numbers_grounding_ok": True}}, ensure_ascii=False),
        encoding="utf-8",
    )
    (run_dir / "run.yaml").write_text(
        "qa:\n  slide_semantic_in_g: true\n  slide_semantic_strict_manifest: false\n",
        encoding="utf-8",
    )
    (run_dir / "state.json").write_text(
        json.dumps({"state_version": 1, "completed": [], "pending_tasks": [], "errors": []}),
        encoding="utf-8",
    )
    _minimal_g_monkeys(monkeypatch)
    result = qa_gate.gate(run_dir, "G", None)
    assert result["passed"] is True
    qa_gate.update_state_with_gate_result(run_dir, result)
    st = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
    assert "G_semantic" in st
    assert st["G_semantic"].get("slide_semantic_last_ok_at")
    assert st["G_semantic"].get("slide_semantic_qa_report") == "qc/slide_semantic_qa_report.json"
