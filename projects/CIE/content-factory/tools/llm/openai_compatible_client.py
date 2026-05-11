"""OpenAI-compatible Chat Completions HTTP（Ollama / LM Studio / OpenAI 等）共享客户端。

本机网关常不要求真实 API Key；若 ``OPENAI_API_KEY`` 未设置且 ``OPENAI_BASE_URL`` 判定为本地，
则使用 ``LOCAL_OPENAI_API_KEY`` 环境变量，否则回退占位 ``ollama``（与 tobacco run 注释一致）。
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse


def is_probably_local_openai_server(base_url: str) -> bool:
    """启发式：本机 / 内网常见 OpenAI 兼容服务地址（勿用于安全边界判定）。"""
    raw = (base_url or "").strip()
    if not raw:
        return False
    try:
        u = urlparse(raw if "://" in raw else f"http://{raw}")
        h = (u.hostname or "").lower()
    except Exception:
        return False
    if not h:
        return False
    if h in ("localhost", "::1") or h.endswith(".localhost"):
        return True
    if h.startswith("127."):
        return True
    if h.startswith("10."):
        return True
    if h.startswith("192.168."):
        return True
    if h.startswith("172."):
        parts = h.split(".")
        if len(parts) >= 2 and parts[1].isdigit():
            second = int(parts[1])
            return 16 <= second <= 31
    return False


def resolve_openai_api_key_for_bearer(base_url: str, api_key_from_env: str | None = None) -> str:
    """返回用于 ``Authorization: Bearer …`` 的密钥。

    - 若 ``api_key_from_env`` 或环境变量 ``OPENAI_API_KEY`` 非空，则用之。
    - 否则若 ``base_url`` 似本地服务，则 ``LOCAL_OPENAI_API_KEY`` 或 ``ollama``。
    - 否则返回空串（调用方应对云端拒绝无密钥）。
    """
    explicit = (api_key_from_env if api_key_from_env is not None else os.environ.get("OPENAI_API_KEY", "") or "").strip()
    if explicit:
        return explicit
    if is_probably_local_openai_server(base_url):
        return (os.environ.get("LOCAL_OPENAI_API_KEY", "") or "ollama").strip() or "ollama"
    return ""


def openai_chat_completions(
    base_url: str,
    api_key: str,
    model: str,
    system: str,
    user: str,
    *,
    timeout_sec: int = 120,
    temperature: float = 0.5,
    max_tokens: int | None = None,
) -> str:
    """POST ``/v1/chat/completions``，返回 assistant 文本内容。

    若 ``content`` 为空但存在 ``reasoning``（如 Qwen3 thinking），抛出带调参提示的 ``RuntimeError``。
    """
    url = base_url.rstrip("/") + "/chat/completions"
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": float(temperature),
    }
    if max_tokens is not None:
        payload["max_tokens"] = int(max_tokens)
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        raw = resp.read().decode("utf-8")
    data = json.loads(raw)
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError(f"LLM 响应无 choices: {raw[:500]}")
    msg = choices[0].get("message") or {}
    raw_content = msg.get("content")
    content = (
        raw_content
        if isinstance(raw_content, str)
        else ("" if raw_content is None else str(raw_content))
    ).strip()
    if not content:
        reasoning = msg.get("reasoning")
        hint = ""
        if isinstance(reasoning, str) and reasoning.strip():
            hint = (
                "（含 reasoning 但 content 为空：可调大 speaker_script.openai_max_tokens 或 "
                "OPENAI_MAX_TOKENS，或换 qwen2.5-*-instruct 等非 thinking 模型）"
            )
        raise RuntimeError(f"LLM 响应无 content{hint}: {raw[:500]}")
    return content
