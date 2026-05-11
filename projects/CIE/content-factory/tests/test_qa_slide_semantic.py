"""qa_slide_semantic: grounding + strict manifest."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run import qa_slide_semantic as qss


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_qa_passes_when_all_grounding_ok(tmp_path: Path) -> None:
    run_dir = tmp_path / "r1"
    sem = run_dir / "qc" / "slide_semantic"
    _write_json(
        sem / "S01.json",
        {
            "slide_id": "S01",
            "interpret_lite": {"numbers_grounding_ok": True},
            "flags": {},
        },
    )
    ok, rep = qss.run_qa(
        run_dir,
        manifest_path=None,
        strict_manifest=False,
        write_bundle=True,
        warn_only=False,
    )
    assert ok and rep["passed"]
    assert (run_dir / "qc" / "slide_semantic" / "bundle.json").is_file()


def test_qa_fails_on_grounding(tmp_path: Path) -> None:
    run_dir = tmp_path / "r2"
    sem = run_dir / "qc" / "slide_semantic"
    _write_json(
        sem / "S01.json",
        {"slide_id": "S01", "interpret_lite": {"numbers_grounding_ok": False}, "flags": {}},
    )
    ok, rep = qss.run_qa(
        run_dir,
        manifest_path=None,
        strict_manifest=False,
        write_bundle=False,
        warn_only=False,
    )
    assert not ok and not rep["passed"]
    assert "S01" in rep["numbers_grounding_failures"]


def test_strict_manifest_missing_slide(tmp_path: Path) -> None:
    run_dir = tmp_path / "r3"
    sem = run_dir / "qc" / "slide_semantic"
    _write_json(
        sem / "S01.json",
        {"slide_id": "S01", "interpret_lite": {"numbers_grounding_ok": True}, "flags": {}},
    )
    man = {
        "slides": [
            {"slide_id": "S01"},
            {"slide_id": "S02"},
        ],
    }
    mp = run_dir / "qc" / "slide_llm_input_manifest.json"
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8")

    ok, rep = qss.run_qa(
        run_dir,
        manifest_path=mp,
        strict_manifest=True,
        write_bundle=False,
        warn_only=False,
    )
    assert not ok
    assert "S02" in rep["missing_json_vs_manifest"]


def test_fail_on_degraded(tmp_path: Path) -> None:
    run_dir = tmp_path / "r4"
    sem = run_dir / "qc" / "slide_semantic"
    _write_json(
        sem / "S01.json",
        {
            "slide_id": "S01",
            "interpret_lite": {"numbers_grounding_ok": True},
            "flags": {"degraded": True},
        },
    )
    ok_loose, rep_loose = qss.run_qa(
        run_dir,
        manifest_path=None,
        strict_manifest=False,
        write_bundle=False,
        warn_only=False,
        fail_on_degraded=False,
    )
    assert ok_loose and rep_loose["passed"] and rep_loose["degraded_slides"] == ["S01"]

    ok_strict, rep_strict = qss.run_qa(
        run_dir,
        manifest_path=None,
        strict_manifest=False,
        write_bundle=False,
        warn_only=False,
        fail_on_degraded=True,
    )
    assert not ok_strict and not rep_strict["passed"]
    assert rep_strict["degraded_blocks_gate"] is True


def test_require_main_claim(tmp_path: Path) -> None:
    run_dir = tmp_path / "r5"
    sem = run_dir / "qc" / "slide_semantic"
    _write_json(
        sem / "S01.json",
        {"slide_id": "S01", "interpret_lite": {"numbers_grounding_ok": True, "main_claim_preview": "  "}, "flags": {}},
    )
    ok, rep = qss.run_qa(
        run_dir,
        manifest_path=None,
        strict_manifest=False,
        write_bundle=False,
        warn_only=False,
        require_main_claim=True,
    )
    assert not ok and "S01" in rep["empty_main_claim_slides"]
