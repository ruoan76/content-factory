"""prompt_context LLM path uses tools.llm.openai_compatible_client."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def test_llm_generate_requires_key_on_openai_cloud(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    from tools.image import prompt_context as pc

    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        pc._llm_generate_camera_profile({"title": "t", "image_brief": "b", "key_points": []}, None)


def test_llm_generate_local_placeholder_calls_shared_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LOCAL_OPENAI_API_KEY", raising=False)

    payload = {
        "render_style": "infographic",
        "style_directive": "平面高对比",
        "shot_type": "medium",
        "camera_angle": "eye_level",
        "lens": "35mm",
        "composition": "centered",
        "lighting": "soft_daylight",
        "depth_of_field": "medium",
        "scene_directive": "实验室与口播一致的可视化",
    }

    def fake_openai(*_a, **_k) -> str:
        return json.dumps(payload, ensure_ascii=False)

    monkeypatch.setattr("tools.image.prompt_context.openai_chat_completions", fake_openai)
    from tools.image import prompt_context as pc

    out = pc._llm_generate_camera_profile(
        {"title": "t", "image_brief": "b", "key_points": ["点"], "slide_id": "S01"},
        {"voiceover": "参观实验室", "slide_ref": "S01"},
    )
    assert out.get("render_style") == "infographic"
    assert out.get("lens") == "35mm"
