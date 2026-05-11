"""Unit tests for tools/run/llm_article_pipeline_review.py (no live API)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run import llm_article_pipeline_review as lar


def test_parse_llm_json_object_strips_fence():
    raw = """Here is JSON:
```json
{"run_id": "x", "stage": "B", "prompt_version": "v", "issues": []}
```
"""
    d = lar.parse_llm_json_object(raw)
    assert d["run_id"] == "x"
    assert d["issues"] == []


def test_chunk_markdown_by_size_single():
    md = "# a\n" + "x" * 100
    assert lar.chunk_markdown_by_size(md, 10000) == [md]


def test_output_path_single_c_chunk(tmp_path):
    run_dir = tmp_path / "r"
    p = lar.output_path_for_stage(run_dir, "C", 0, 1)
    assert p.name == "C_llm_review.json"


def test_output_path_multi_c_chunk(tmp_path):
    run_dir = tmp_path / "r"
    p = lar.output_path_for_stage(run_dir, "C", 1, 3)
    assert "part02of03" in p.name


def test_normalize_report_advisory_clears_revised():
    raw = {"issues": [], "revised_article_markdown": "should go"}
    out = lar.normalize_report(
        raw,
        run_id="rid",
        stage="C",
        mode="advisory",
        truncated=False,
        chunk_index=0,
        chunk_total=2,
    )
    assert out["revised_article_markdown"] is None
    assert out["chunk_index"] == 0
    assert out["chunk_total"] == 2


def test_normalize_report_revise_suggest_c_keeps_revised():
    body = "x" * 220
    raw = {"issues": [], "revised_article_markdown": body}
    out = lar.normalize_report(
        raw,
        run_id="rid",
        stage="C",
        mode="revise_suggest",
        truncated=False,
        chunk_index=0,
        chunk_total=1,
    )
    assert out["revised_article_markdown"] == body


def test_normalize_report_revise_suggest_b_clears_revised():
    raw = {"issues": [], "revised_article_markdown": "noise"}
    out = lar.normalize_report(
        raw,
        run_id="rid",
        stage="B",
        mode="revise_suggest",
        truncated=False,
        chunk_index=None,
        chunk_total=None,
    )
    assert out["revised_article_markdown"] is None


def test_normalize_llm_provider_aliases():
    assert lar.normalize_llm_provider("cursor") == "cursor_agent_cli"
    assert lar.normalize_llm_provider("openai_compatible") == "openai_compatible"


def test_merge_llm_article_review_cfg_fallback_speaker(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text(
        "speaker_script:\n  llm_provider: cursor_agent_cli\n  cursor_agent_model: my-model\n",
        encoding="utf-8",
    )
    m = lar.merge_llm_article_review_cfg(run_dir)
    assert m["llm_provider"] == "cursor_agent_cli"
    assert m["cursor_agent_model"] == "my-model"


def test_invoke_review_llm_openai_path(monkeypatch):
    def fake_chat(base_url, api_key, model, system, user, *, timeout_sec=120, temperature=0.5):
        assert "sys" in system
        assert "usr" in user
        return '{"ok": true}'

    monkeypatch.setattr(lar, "openai_chat_completions", fake_chat)
    out = lar.invoke_review_llm(
        provider="openai_compatible",
        system="sys",
        user="usr",
        openai_base_url="https://x/v1",
        openai_api_key="k",
        openai_model="m",
        openai_timeout_sec=30,
        cursor_model="c",
        cursor_timeout_sec=60,
    )
    assert "ok" in out


def test_normalize_report_coerces_unknown_issue_category():
    raw = {"issues": [{"severity": "info", "category": "transmission", "detail": "bad cat"}]}
    out = lar.normalize_report(
        raw, run_id="r", stage="C", mode="advisory", truncated=False, chunk_index=None, chunk_total=None
    )
    assert out["issues"][0]["category"] == "other"
    assert "[原category=transmission]" in out["issues"][0]["detail"]


def test_normalize_report_fills_evidence_gap():
    raw = {"issues": [{"severity": "info", "category": "other", "detail": "ok"}]}
    out = lar.normalize_report(
        raw,
        run_id="r",
        stage="B",
        mode="advisory",
        truncated=True,
        chunk_index=None,
        chunk_total=None,
    )
    assert out["issues"][0]["evidence_gap"] is False
    assert out.get("truncated") is True
    assert out["passed_advisory"] is True


def test_normalize_report_passed_advisory_forced_false_on_critical():
    raw = {
        "issues": [{"severity": "critical", "category": "other", "detail": "x", "evidence_gap": False}],
        "passed_advisory": True,
    }
    out = lar.normalize_report(
        raw, run_id="r", stage="C", mode="advisory", truncated=False, chunk_index=0, chunk_total=1
    )
    assert out["passed_advisory"] is False


def test_normalize_report_passed_advisory_forced_false_on_evidence_gap_warn():
    raw = {
        "issues": [
            {"severity": "warn", "category": "claim_evidence", "detail": "gap", "evidence_gap": True},
        ],
        "passed_advisory": True,
    }
    out = lar.normalize_report(
        raw, run_id="r", stage="A", mode="advisory", truncated=False, chunk_index=None, chunk_total=None
    )
    assert out["passed_advisory"] is False


def test_build_system_prompt_includes_stage_suffix():
    b = lar.build_system_prompt("advisory", "B")
    c = lar.build_system_prompt("advisory", "C")
    cr = lar.build_system_prompt("revise_suggest", "C")
    assert lar.PROMPT_VERSION in b
    assert "B 段（主题）" in b
    assert "听故事" in c or "[叙事]" in c
    assert "闭环前序审稿" in c
    assert "硬性契约" in cr
    assert "≥200" in cr or "200" in cr


def test_build_user_message_c_includes_prior_and_stats(tmp_path):
    run_dir = tmp_path / "run"
    qc = run_dir / "qc"
    qc.mkdir(parents=True)
    (qc / "A_llm_review.json").write_text(
        json.dumps(
            {
                "summary": "A sum",
                "issues": [{"severity": "warn", "category": "claim_evidence", "detail": "need cite", "evidence_gap": True}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (run_dir / "themes").mkdir()
    (run_dir / "themes" / "theme_candidates.json").write_text("{}", encoding="utf-8")
    (run_dir / "raw").mkdir()
    (run_dir / "raw" / "source_index.json").write_text('{"sources":[]}', encoding="utf-8")
    (run_dir / "raw" / "notes").mkdir()
    (run_dir / "raw" / "notes" / "deep_research.md").write_text("# x\nbody", encoding="utf-8")
    user, _ = lar.build_user_message(
        "C",
        run_dir,
        startup_excerpt="- k: v\n",
        startup_trunc=False,
        max_dr=500,
        max_si=500,
        article_text="## H\n正文",
        article_trunc=False,
        chunk_index=0,
        chunk_total=1,
        integrity_excerpt="(none)\n",
        mode="advisory",
    )
    assert "4b)" in user
    assert "A_llm_review" in user
    assert "need cite" in user
    assert "UTF-8 字符数" in user
    assert "### 6) 文章真源" in user
    user_r, _ = lar.build_user_message(
        "C",
        run_dir,
        startup_excerpt="- k: v\n",
        startup_trunc=False,
        max_dr=500,
        max_si=500,
        article_text="## H\n正文",
        article_trunc=False,
        chunk_index=0,
        chunk_total=1,
        integrity_excerpt="(none)\n",
        mode="revise_suggest",
    )
    assert "【改稿模式】" in user_r


def test_a_report_gate_without_force(tmp_path, monkeypatch):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "A_report.json").write_text(json.dumps({"passed": False}), encoding="utf-8")
    rc = lar.run_one_stage(
        run_dir,
        "A",
        provider="openai_compatible",
        mode="advisory",
        dry_run=True,
        max_dr=1000,
        max_si=2000,
        max_chunk=5000,
        openai_base_url="https://api.openai.com/v1",
        openai_api_key="",
        openai_model="x",
        openai_timeout_sec=30,
        cursor_model="x",
        cursor_timeout_sec=60,
        force=False,
    )
    assert rc == 2


def test_discover_revised_prefers_part01(tmp_path):
    run_dir = tmp_path / "run"
    qc = run_dir / "qc"
    qc.mkdir(parents=True)
    (qc / "C_article_revised.part01of01.md").write_text("x" * 200, encoding="utf-8")
    (qc / "C_article_revised.part02of02.md").write_text("y" * 200, encoding="utf-8")
    p = lar.discover_revised_article_markdown_file(run_dir, None)
    assert p.name == "C_article_revised.part01of01.md"


def test_apply_revised_dry_run(tmp_path):
    run_dir = tmp_path / "run"
    art = run_dir / "articles" / "article.md"
    art.parent.mkdir(parents=True)
    art.write_text("# old\n\nbody " * 30, encoding="utf-8")
    qc = run_dir / "qc"
    qc.mkdir(parents=True)
    (qc / "C_article_revised.part01of01.md").write_text("# new\n\n" + "z" * 200, encoding="utf-8")
    rc = lar.apply_revised_article_to_article(run_dir, revised_md=None, dry_run=True)
    assert rc == 0
    assert "# old" in art.read_text(encoding="utf-8")


def test_apply_revised_writes_and_backup(tmp_path):
    run_dir = tmp_path / "run"
    art = run_dir / "articles" / "article.md"
    art.parent.mkdir(parents=True)
    art.write_text("# old\nshort", encoding="utf-8")
    qc = run_dir / "qc"
    qc.mkdir(parents=True)
    rev_body = "# new\n\n" + "n" * 220
    (qc / "C_article_revised.part01of01.md").write_text(rev_body, encoding="utf-8")
    rc = lar.apply_revised_article_to_article(run_dir, revised_md=None, dry_run=False)
    assert rc == 0
    assert art.read_text(encoding="utf-8") == rev_body
    baks = list((run_dir / "articles").glob("article.md.bak-revised-*"))
    assert len(baks) == 1


def test_c_stage_missing_article(tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "qc").mkdir(parents=True)
    rc = lar.run_one_stage(
        run_dir,
        "C",
        provider="openai_compatible",
        mode="advisory",
        dry_run=True,
        max_dr=1000,
        max_si=2000,
        max_chunk=5000,
        openai_base_url="https://api.openai.com/v1",
        openai_api_key="",
        openai_model="x",
        openai_timeout_sec=30,
        cursor_model="x",
        cursor_timeout_sec=60,
        force=False,
    )
    assert rc == 2
