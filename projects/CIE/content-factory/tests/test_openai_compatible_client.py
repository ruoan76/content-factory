"""Tests for tools/llm/openai_compatible_client.py."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.llm import openai_compatible_client as occ


@pytest.mark.parametrize(
    "url,expected",
    [
        ("http://127.0.0.1:11434/v1", True),
        ("https://localhost:1234/v1", True),
        ("http://192.168.1.5:8080/v1", True),
        ("http://10.0.0.1/v1", True),
        ("http://172.20.0.1/v1", True),
        ("http://172.15.0.1/v1", False),
        ("https://api.openai.com/v1", False),
        ("", False),
    ],
)
def test_is_probably_local_openai_server(url: str, expected: bool):
    assert occ.is_probably_local_openai_server(url) is expected


def test_resolve_key_explicit_wins(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    k = occ.resolve_openai_api_key_for_bearer("https://api.openai.com/v1", "sk-test")
    assert k == "sk-test"


def test_resolve_key_local_placeholder(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LOCAL_OPENAI_API_KEY", raising=False)
    k = occ.resolve_openai_api_key_for_bearer("http://127.0.0.1:11434/v1", "")
    assert k == "ollama"


def test_resolve_key_local_override(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("LOCAL_OPENAI_API_KEY", "lm-studio")
    k = occ.resolve_openai_api_key_for_bearer("http://127.0.0.1:11434/v1", "")
    assert k == "lm-studio"


def test_resolve_key_cloud_empty(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    k = occ.resolve_openai_api_key_for_bearer("https://api.openai.com/v1", "")
    assert k == ""
