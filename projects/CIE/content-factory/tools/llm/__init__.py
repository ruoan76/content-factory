"""Shared LLM HTTP helpers (OpenAI-compatible, local gateway key resolution)."""

from tools.llm.openai_compatible_client import (
    is_probably_local_openai_server,
    openai_chat_completions,
    resolve_openai_api_key_for_bearer,
)

__all__ = [
    "is_probably_local_openai_server",
    "openai_chat_completions",
    "resolve_openai_api_key_for_bearer",
]
