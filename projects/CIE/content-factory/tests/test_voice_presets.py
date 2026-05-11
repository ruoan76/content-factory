"""voice_preset 与 load_reference_audio 解析（无真实 TTS）。"""

from pathlib import Path

import pytest
import yaml

from tools.tts.batch_generate import ENGINE_ROOT, load_reference_audio


def test_voice_preset_default_neutral(tmp_path: Path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text(
        yaml.safe_dump({"tts": {"voice_preset": "default_neutral"}}),
        encoding="utf-8",
    )
    audio, text = load_reference_audio(run_dir)
    assert "reference.wav" in audio.replace("\\", "/")
    assert "assets/voices/system" in audio.replace("\\", "/")
    assert len(text) > 10


def test_voice_preset_unknown_raises(tmp_path: Path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text(
        yaml.safe_dump({"tts": {"voice_preset": "no_such_preset_xyz"}}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="未知的 tts.voice_preset"):
        load_reference_audio(run_dir)


def test_explicit_paths_override_voice_preset(tmp_path: Path):
    """显式 reference_* 优先于 voice_preset。"""
    sys_ref = ENGINE_ROOT / "assets/voices/system/reference.wav"
    sys_txt = ENGINE_ROOT / "assets/voices/system/reference_transcript.txt"
    if not sys_ref.exists() or not sys_txt.exists():
        pytest.skip("仓库无 system 参考音")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text(
        yaml.safe_dump(
            {
                "tts": {
                    "voice_preset": "teach_clear",
                    "reference_audio": "assets/voices/system/reference.wav",
                    "reference_transcript": "assets/voices/system/reference_transcript.txt",
                }
            }
        ),
        encoding="utf-8",
    )
    audio, _ = load_reference_audio(run_dir)
    assert "assets/voices/system/reference.wav" in audio.replace("\\", "/")
