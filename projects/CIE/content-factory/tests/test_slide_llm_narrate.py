"""slide_llm_narrate --no-llm path."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.llm import openai_compatible_client as occ
from tools.run import slide_llm_narrate as sln

_DECK_HASH = "b" * 64


def _minimal_manifest() -> dict:
    return {
        "schema_version": "1.0.0",
        "run_id": "fixture-x",
        "narration_track": "deck_led",
        "deck_hash_ref": _DECK_HASH,
        "constraints": {"domain": "d"},
        "slides": [
            {
                "slide_id": "S01",
                "title": "封面",
                "extract_text": "ext",
                "speaker_notes": "口播甲",
            },
            {
                "slide_id": "S02",
                "title": "内页",
                "extract_text": "仅摘录",
            },
        ],
    }


def test_manifest_to_no_llm_speaker_md_order_and_body() -> None:
    m = _minimal_manifest()
    sln._validate_manifest(m)
    md = sln.manifest_to_no_llm_speaker_md(m)
    assert "## S01:" in md
    assert "口播甲" in md
    assert "## S02:" in md
    assert "仅摘录" in md
    assert "**口播正文**" in md


def test_build_slide_semantic_json_grounding() -> None:
    man = {"run_id": "r", "narration_track": "deck_led", "slides": []}
    slide = {"slide_id": "S01", "title": "t", "extract_text": "共 5 页说明", "speaker_notes": ""}
    chunk = "## S01: x\n\n**口播正文**\n\n与摘录一致：共 5 页。\n"
    pl = sln.build_slide_semantic_json(
        manifest=man,
        slide=slide,
        sid="S01",
        md_chunk=chunk,
        provider="p",
        model="m",
        degraded=False,
        resumed=False,
        critique_used=False,
    )
    assert pl["interpret_lite"]["numbers_grounding_ok"] is True
    assert "5" in pl["interpret_lite"]["numbers_in_body"]

    chunk_bad = "## S01: x\n\n**口播正文**\n\n神秘数字 999 出现。\n"
    pl2 = sln.build_slide_semantic_json(
        manifest=man,
        slide=slide,
        sid="S01",
        md_chunk=chunk_bad,
        provider="p",
        model="m",
        degraded=False,
        resumed=False,
        critique_used=False,
    )
    assert pl2["interpret_lite"]["numbers_grounding_ok"] is False
    assert "999" in pl2["interpret_lite"]["numbers_in_body"]


def test_emit_from_no_llm_md_writes_json(tmp_path: Path) -> None:
    run_dir = tmp_path / "em"
    run_dir.mkdir()
    man = _minimal_manifest()
    text = sln.manifest_to_no_llm_speaker_md(man)
    sln.emit_slide_semantic_jsons_from_speaker_md(run_dir, man, text, provider="no_llm", model="")
    p = run_dir / "qc" / "slide_semantic" / "S01.json"
    assert p.is_file()
    data = __import__("json").loads(p.read_text(encoding="utf-8"))
    assert data["slide_id"] == "S01"


def test_install_semantic_to_decks_backs_up_existing(tmp_path: Path) -> None:
    run_dir = tmp_path / "inst"
    decks = run_dir / "decks"
    decks.mkdir(parents=True)
    target = decks / "speaker_script.md"
    target.write_text("old\n", encoding="utf-8")
    src = run_dir / "qc" / "new.md"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text("new body\n", encoding="utf-8")
    sln._install_semantic_to_decks(run_dir, src)
    assert target.read_text(encoding="utf-8") == "new body\n"
    baks = list(decks.glob("speaker_script.md.bak-semantic-*"))
    assert len(baks) == 1
    assert baks[0].read_text(encoding="utf-8") == "old\n"


def test_normalize_slide_md_chunk_wraps_body() -> None:
    raw = "仅有一段正文没有标记"
    out = sln._normalize_slide_md_chunk(raw, "S01")
    assert "## S01:" in out
    assert "**口播正文**" in out


def test_normalize_speaker_md_text_if_needed_disabled_passthrough() -> None:
    t = "## S01: x\n\n**口播正文**\na\n"
    assert sln._normalize_speaker_md_text_if_needed(t, False) == t


def test_normalize_speaker_md_text_if_needed_runs_pipeline() -> None:
    md = """# H

## S01: a

**口播正文**
one

---

## S02:

**口播正文**


## S02: long

## slide_id: meta

**口播正文**
two

---

"""
    out = sln._normalize_speaker_md_text_if_needed(md, True)
    assert "> slide_id: meta" in out
    assert out.count("## S02") == 1
    assert "two" in out


def test_generate_llm_critique_second_call_mock(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    run_dir = tmp_path / "run_crit"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text("language: zh\n", encoding="utf-8")

    def fake_chat(
        base_url: str,
        api_key: str,
        model: str,
        system: str,
        user: str,
        *,
        timeout_sec: int = 120,
        temperature: float = 0.45,
        max_tokens: int | None = None,
    ) -> str:
        if "质检编辑" in system:
            return "## S01: 测\n\n**口播正文**\n\n第二轮 patch 句。\n"
        return "## S01: 测\n\n**口播正文**\n\n第一轮 narrate。\n"

    monkeypatch.setattr(sln, "openai_chat_completions", fake_chat)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

    man = _minimal_manifest()
    man["slides"] = man["slides"][:1]
    md = sln.generate_llm_speaker_md(
        run_dir,
        man,
        provider_override="openai_compatible",
        max_slides=1,
        log_path=run_dir / "logs" / "c.ndjson",
        critique=True,
    )
    assert "第二轮 patch" in md


def test_generate_llm_continue_on_error_fallback(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    run_dir = tmp_path / "run_coe"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text("language: zh\n", encoding="utf-8")

    def fake_chat(
        base_url: str,
        api_key: str,
        model: str,
        system: str,
        user: str,
        *,
        timeout_sec: int = 120,
        temperature: float = 0.45,
        max_tokens: int | None = None,
    ) -> str:
        raise OSError("network down")

    monkeypatch.setattr(sln, "openai_chat_completions", fake_chat)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

    man = _minimal_manifest()
    man["slides"] = man["slides"][:1]
    md = sln.generate_llm_speaker_md(
        run_dir,
        man,
        provider_override="openai_compatible",
        max_slides=1,
        log_path=run_dir / "logs" / "e.ndjson",
        continue_on_error=True,
    )
    assert "回退" in md
    assert "口播甲" in md


def test_generate_llm_one_slide_mock(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    run_dir = tmp_path / "run_llm"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text("language: zh\n", encoding="utf-8")

    def fake_chat(
        base_url: str,
        api_key: str,
        model: str,
        system: str,
        user: str,
        *,
        timeout_sec: int = 120,
        temperature: float = 0.45,
        max_tokens: int | None = None,
    ) -> str:
        assert "S01" in user
        return "## S01: 测\n\n**口播正文**\n\n合成一句口播用于单测。\n"

    monkeypatch.setattr(sln, "openai_chat_completions", fake_chat)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-dummy")

    man = _minimal_manifest()
    out_md = run_dir / "out.md"
    mpath = run_dir / "m.json"
    mpath.write_text(__import__("json").dumps(man, ensure_ascii=False), encoding="utf-8")
    md = sln.generate_llm_speaker_md(
        run_dir,
        man,
        provider_override="openai_compatible",
        max_slides=1,
        log_path=run_dir / "logs" / "x.ndjson",
        output_path=out_md,
        manifest_path=mpath,
        emit_slide_json=True,
    )
    assert "合成一句口播" in md
    assert (run_dir / "logs" / "x.ndjson").is_file()
    assert sln._checkpoint_path(run_dir).is_file()
    sj = run_dir / "qc" / "slide_semantic" / "S01.json"
    assert sj.is_file()
    assert "interpret_lite" in sj.read_text(encoding="utf-8")


def test_resume_force_skips_parsed_first_slide(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import json as jsonmod

    run_dir = tmp_path / "rs"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text("language: zh\n", encoding="utf-8")
    man = _minimal_manifest()
    mpath = run_dir / "manifest.json"
    mpath.write_text(jsonmod.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    out_md = run_dir / "semantic.md"
    out_md.write_text(
        "# H\n\n## S01: 旧\n\n**口播正文**\n\n已存在的第一页。\n",
        encoding="utf-8",
    )
    calls: list[str] = []

    def fake_chat(
        base_url: str,
        api_key: str,
        model: str,
        system: str,
        user: str,
        *,
        timeout_sec: int = 120,
        temperature: float = 0.45,
        max_tokens: int | None = None,
    ) -> str:
        calls.append(user)
        assert "S02" in user
        return "## S02: 新\n\n**口播正文**\n\n仅第二页调用模型。\n"

    monkeypatch.setattr(sln, "openai_chat_completions", fake_chat)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

    md = sln.generate_llm_speaker_md(
        run_dir,
        man,
        provider_override="openai_compatible",
        resume=True,
        force_resume=True,
        output_path=out_md,
        manifest_path=mpath,
    )
    assert len(calls) == 1
    assert "仅第二页调用模型" in md
    assert "已存在的第一页" in md


def test_cli_requires_mode(tmp_path: Path) -> None:
    import subprocess

    run_dir = tmp_path / "r0"
    run_dir.mkdir()
    r = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "run" / "slide_llm_narrate.py"), "--run-dir", str(run_dir)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert r.returncode == 2


def test_cli_no_llm_writes_file(tmp_path: Path) -> None:
    import subprocess

    run_dir = tmp_path / "r"
    qc = run_dir / "qc"
    qc.mkdir(parents=True)
    man = _minimal_manifest()
    (qc / "slide_llm_input_manifest.json").write_text(
        json.dumps(man, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    out = qc / "custom_draft.md"
    r = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "tools" / "run" / "slide_llm_narrate.py"),
            "--run-dir",
            str(run_dir),
            "--no-llm",
            "--output",
            str(out),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert out.is_file()
    assert "口播甲" in out.read_text(encoding="utf-8")


def test_resolve_openai_api_key_local_placeholder(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LOCAL_OPENAI_API_KEY", raising=False)
    assert occ.resolve_openai_api_key_for_bearer("http://127.0.0.1:11434/v1", None) == "ollama"
    assert occ.resolve_openai_api_key_for_bearer("http://localhost:1234/v1", None) == "ollama"
    monkeypatch.setenv("LOCAL_OPENAI_API_KEY", "x-key")
    assert occ.resolve_openai_api_key_for_bearer("http://127.0.0.1:11434/v1", None) == "x-key"


def test_resolve_openai_api_key_remote_requires_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert occ.resolve_openai_api_key_for_bearer("https://api.openai.com/v1", None) == ""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-abc")
    assert occ.resolve_openai_api_key_for_bearer("https://api.openai.com/v1", None) == "sk-abc"


def test_resolve_openai_max_tokens_local_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_MAX_TOKENS", raising=False)
    assert sln._resolve_openai_max_tokens("http://127.0.0.1:11434/v1", {}) == 16384
    assert sln._resolve_openai_max_tokens("https://api.openai.com/v1", {}) is None


def test_resolve_openai_max_tokens_cfg_over_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_MAX_TOKENS", "999")
    assert sln._resolve_openai_max_tokens("http://localhost/v1", {"openai_max_tokens": 8192}) == 8192
    monkeypatch.delenv("OPENAI_MAX_TOKENS", raising=False)
    assert sln._resolve_openai_max_tokens("https://api.openai.com/v1", {"openai_max_tokens": 4096}) == 4096
    monkeypatch.setenv("OPENAI_MAX_TOKENS", "2048")
    assert sln._resolve_openai_max_tokens("https://api.openai.com/v1", {}) == 2048
