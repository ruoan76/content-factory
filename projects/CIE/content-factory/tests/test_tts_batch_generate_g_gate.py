"""Fast tests: TTS batch_generate G-gate is skipped when requested; runs when not."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.tts import batch_generate as bg

_SKIP_ENV = "CONTENT_FACTORY_SKIP_G_BEFORE_TTS"


def _minimal_speaker_script() -> str:
    return """## S01: T（1）

**口播正文**

第一段口播正文用于测试解析。

## S02: T（1）

**口播正文**

第二段口播正文用于测试解析。
"""


@pytest.fixture
def run_dir_with_script(tmp_path: Path) -> Path:
    run_dir = tmp_path / "fake_run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "speaker_script.md").write_text(_minimal_speaker_script(), encoding="utf-8")
    return run_dir


def test_should_skip_g_respects_cli_config_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(_SKIP_ENV, raising=False)
    assert not bg._should_skip_g_before_tts(cli_skip_g=False, config=None)
    assert bg._should_skip_g_before_tts(cli_skip_g=True, config=None)
    assert bg._should_skip_g_before_tts(cli_skip_g=False, config={"skip_g_check": True})
    assert not bg._should_skip_g_before_tts(cli_skip_g=False, config=None)
    monkeypatch.setenv(_SKIP_ENV, "1")
    assert bg._should_skip_g_before_tts(cli_skip_g=False, config=None)
    monkeypatch.setenv(_SKIP_ENV, "true")
    assert bg._should_skip_g_before_tts(cli_skip_g=False, config=None)


def test_g_gate_failure_returns_without_tts(run_dir_with_script: Path) -> None:
    with patch.object(bg, "_run_pre_tts_g_gate", return_value=1) as mock_g:
        out = bg.batch_generate_skill(run_dir_with_script, skip_g_check=False)
    mock_g.assert_called_once()
    assert out["success"] is False
    assert out["failed_segments"]
    assert "G_stage_gate_failed" in out["failed_segments"][0]


def test_skip_g_check_does_not_invoke_gate(run_dir_with_script: Path) -> None:
    with patch.object(bg, "_run_pre_tts_g_gate") as mock_g, patch.object(
        bg, "parse_speaker_script", side_effect=RuntimeError("stop_after_gate")
    ):
        out = bg.batch_generate_skill(run_dir_with_script, skip_g_check=True)
    mock_g.assert_not_called()
    assert out["success"] is False
    assert any("stop_after_gate" in x for x in out["failed_segments"])


def test_env_skip_g_does_not_invoke_gate(run_dir_with_script: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(_SKIP_ENV, "1")
    with patch.object(bg, "_run_pre_tts_g_gate") as mock_g, patch.object(
        bg, "parse_speaker_script", side_effect=RuntimeError("stop_after_gate")
    ):
        out = bg.batch_generate_skill(run_dir_with_script)
    mock_g.assert_not_called()
    assert out["success"] is False
    assert any("stop_after_gate" in x for x in out["failed_segments"])


def test_default_invokes_gate_before_parse(run_dir_with_script: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(_SKIP_ENV, raising=False)
    with patch.object(bg, "_run_pre_tts_g_gate", return_value=0) as mock_g, patch.object(
        bg, "parse_speaker_script", side_effect=RuntimeError("stop_after_gate")
    ):
        out = bg.batch_generate_skill(run_dir_with_script, skip_g_check=False)
    mock_g.assert_called_once()
    assert out["success"] is False
    assert any("stop_after_gate" in x for x in out["failed_segments"])
