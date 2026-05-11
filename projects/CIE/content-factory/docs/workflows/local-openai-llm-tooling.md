# 方案：本机 OpenAI 兼容大模型调用工具化（方案 A）

**目标**：与 `runs/2026-05-07_tobacco-llm-exchange-pdf/run.yaml` 等实践一致，在 **不设真实云密钥** 时仍能调用本机 **Ollama / LM Studio** 等 OpenAI 兼容 HTTP；并把 HTTP 调用 **收敛到单一模块**，供审稿、口播、后续脚本复用。

**实现状态（仓库已落地）**：

- 模块：`tools/llm/openai_compatible_client.py`（`resolve_openai_api_key_for_bearer`、`is_probably_local_openai_server`、`openai_chat_completions`）。
- 接入：`tools/run/llm_article_pipeline_review.py`、`tools/video/generate_speaker_script.py`、`tools/run/slide_llm_narrate.py`、`tools/image/prompt_context.py`（出图导演镜头 JSON）。
- 说明：`tools/llm/README.md`。

---

## 1. 行为约定

| 场景 | `OPENAI_BASE_URL` | `OPENAI_API_KEY` | 行为 |
|------|-------------------|------------------|------|
| 云端 OpenAI 等 | `https://api.openai.com/v1` 等 | **必填** | 无密钥则脚本拒绝调用 |
| 本机 Ollama / LM Studio | `http://127.0.0.1:11434/v1` 等 | 可省略 | 自动使用 `LOCAL_OPENAI_API_KEY`，否则 Bearer **`ollama`**（占位） |

**「本机」判定**：对 hostname 做启发式（`localhost`、`127.*`、`::1`、`10.*`、`192.168.*`、`172.16–31.*`）。**不**据此做安全授权边界，仅用于「是否允许空 `OPENAI_API_KEY` 时注入占位 Bearer」。

---

## 2. 环境变量（运维速查）

```bash
export OPENAI_BASE_URL=http://127.0.0.1:11434/v1   # Ollama OpenAI 插件默认
# 可选：显式密钥（云或本机都要求 Bearer 时）
export OPENAI_API_KEY=sk-...
# 可选：本机且未设 OPENAI_API_KEY 时覆盖默认占位 ollama
export LOCAL_OPENAI_API_KEY=lm-studio
```

`run.yaml` 的 `speaker_script.llm_model` / `openai_timeout_sec` 等仍与 `generate_speaker_script.py` 一致。  
**审稿脚本** `llm_article_pipeline_review.py` 单独读取 `llm_article_review`：`openai_base_url` / `llm_model` / `openai_timeout_sec` 默认在 `config/defaults.yaml` 中指向本机 Ollama（可用环境变量或 `run.yaml` 覆盖）。**本机模型**：仓库默认 `qwen3.6:latest`（`ollama list` 可见；试跑可改 `qwen2.5:7b-instruct` 或 `qwen3:32b`）。口播 `generate_speaker_script.py` 的 `speaker_script.llm_model` 已与上述默认对齐，仍须 `OPENAI_BASE_URL` 指向 Ollama（脚本尚未从 yaml 读 base URL）。

---

## 3. 调用方接入步骤（新脚本）

1. `from tools.llm.openai_compatible_client import openai_chat_completions, resolve_openai_api_key_for_bearer`
2. `base = os.environ.get("OPENAI_BASE_URL", ...).strip()`
3. `key = resolve_openai_api_key_for_bearer(base, os.environ.get("OPENAI_API_KEY"))`
4. 若 `not key`：对云端报错退出；本机已由 resolve 填占位。
5. `openai_chat_completions(base, key, model, system, user, timeout_sec=..., temperature=...)`

需要 **`max_tokens` / `response_format`** 时：在共享模块上扩展可选参数（保持默认简单），避免各脚本复制 urllib。

---

## 4. 后续可迁（未强制）

| 脚本 | 现状 | 建议 |
|------|------|------|
| `tools/run/slide_llm_narrate.py` | **已迁入** `openai_chat_completions`（`max_tokens`、reasoning 空 content 提示） | 若需 `response_format` 等再扩展共享模块 |
| `tools/image/prompt_context.py` | **已迁入** `openai_chat_completions`；默认 `OPENAI_BASE_URL` 仍为 `http://127.0.0.1:11434/v1` | 云端须显式 `OPENAI_API_KEY`，否则启动前即报错 |

---

## 5. 与质量门禁文档的关系

文章管线审稿命令见 `docs/workflows/quality-gates-topic-research-article.md` §8；本文件说明 **方案 A 工具层**，不替代 `qa_gate` 硬门。

---

**维护**：新增调用 OpenAI 兼容 HTTP 的脚本时，优先使用 `tools/llm/openai_compatible_client.py`，并在本表「已接入调用方」中登记。
