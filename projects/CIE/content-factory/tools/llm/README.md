# tools/llm — 共享大模型 HTTP 工具

## `openai_compatible_client`

单文件实现 **OpenAI 兼容** `POST …/chat/completions`，供口播生成、文章审稿等脚本共用。

### 环境变量

| 变量 | 说明 |
|------|------|
| `OPENAI_BASE_URL` | 默认 `https://api.openai.com/v1`；本机 Ollama 常见 `http://127.0.0.1:11434/v1`，LM Studio 常见 `http://127.0.0.1:1234/v1` |
| `OPENAI_API_KEY` | 云端必填；本机若未设，见下 |
| `LOCAL_OPENAI_API_KEY` | 仅当 URL 被判定为**本机/内网**且未设 `OPENAI_API_KEY` 时使用；默认回退字面量 `ollama`（Bearer 占位） |

### Python 调用

```python
from tools.llm.openai_compatible_client import (
    openai_chat_completions,
    resolve_openai_api_key_for_bearer,
)

base = os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:11434/v1").strip()
key = resolve_openai_api_key_for_bearer(base, os.environ.get("OPENAI_API_KEY"))
text = openai_chat_completions(base, key, "qwen3:8b", "You are helpful.", "Hi", timeout_sec=60, temperature=0.3)
```

### 已接入调用方

- `tools/run/llm_article_pipeline_review.py`
- `tools/video/generate_speaker_script.py`
- `tools/run/slide_llm_narrate.py`
- `tools/image/prompt_context.py`（`IMAGE_PROMPT_LLM_*` 环境变量）

`slide_llm_narrate` / `prompt_context` 已使用本模块的 `openai_chat_completions`（含 `max_tokens` 等）。若需 `response_format` 等再扩展 payload。

### 方案说明（与 tobacco run 对齐）

见 `docs/workflows/local-openai-llm-tooling.md`。
