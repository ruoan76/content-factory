# last30days：本地 OpenAI 兼容推理 — 完善方案（v1）

适用范围：内容工厂 vendored `skills/last30days/`（上游 [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill)）。  
目标：**最小改动**接入 **Ollama / LM Studio / llama.cpp server / vLLM** 等 **`POST /v1/chat/completions`** 端点，使 Planner / Rerank / FunJudge 等 `ReasoningClient` 调用可走本地。

**实现状态（内容工厂 fork）**：已在 `scripts/lib/providers.py` 实现 `OpenAICompatibleClient`、`normalize_openai_compat_chat_completions_url`、`resolve_runtime` 分支；`env.py` / `schema.py` / `pipeline.diagnose` 已接好；单元见 `tests/test_providers_v3.py`。

---

## 1. 目标与非目标

### 1.1 目标

- 新增推理后端 **`openai_compatible`**（实现名可同义），协议对齐 **`OpenRouterClient`**（chat completions + messages）。
- 通过环境变量配置 **Base URL**、可选 **API Key**、**Planner/Rerank 模型名**（与 Ollama tag 一致）。
- **显式启用**：`LAST30DAYS_REASONING_PROVIDER=openai_compatible`；**第一轮不改 `auto` 默认链**，避免误用本地。
- **诊断可用**：`--diagnose` 能反映「已配置本地兼容推理」且 **`local_mode` 不为真**（当仅依赖本地推理时）。

### 1.2 非目标（本轮不做）

- 不改造 **`OpenAIClient`** 去支持可配置 **`/v1/responses`**（第三方「New API」若仅 chat，仍走本方案的 `openai_compatible` 即可）。
- 不在 `auto` 中默认优先本地（可选未来增强：探测 `/v1/models` 后再插入）。
- 不保证小模型与云端 **同等 JSON 质量**（依赖现有 deterministic / rerank fallback）。

---

## 2. 环境变量契约

| 变量 | 必填 | 说明 |
|------|------|------|
| `LAST30DAYS_REASONING_PROVIDER` | 使用本地时 |设为 **`openai_compatible`** |
| `LAST30DAYS_OPENAI_COMPAT_BASE_URL` | 是 | 服务根；见 **§3 URL 规范化** |
| `LAST30DAYS_OPENAI_COMPAT_API_KEY` | 否 | 有则加 `Authorization: Bearer …`；Ollama 常可省略 |
| `LAST30DAYS_PLANNER_MODEL` | 建议 | 覆盖默认；如 `qwen2.5:14b` |
| `LAST30DAYS_RERANK_MODEL` | 建议 | 可与 planner 相同或略小 |

**与云端并存**：若同时存在 `GOOGLE_API_KEY` / `OPENAI_API_KEY` 等，只要 **`LAST30DAYS_REASONING_PROVIDER=openai_compatible`**，**强制**走本地（显式优先，避免歧义）。

---

## 3. Base URL 规范化（必须实现）

用户可能填写以下形式，实现须 **归一为「chat completions 完整 URL」**：

| 用户输入 | 规范化后（示例） |
|----------|------------------|
| `http://127.0.0.1:11434` | `http://127.0.0.1:11434/v1/chat/completions` |
| `http://127.0.0.1:11434/` | 同上 |
| `http://127.0.0.1:11434/v1` | `http://127.0.0.1:11434/v1/chat/completions` |
| `http://127.0.0.1:11434/v1/` | 同上 |
| 已带 `.../v1/chat/completions` | 直接使用（或禁止重复拼接，二选一写死） |

**推荐算法（伪代码）**：

```text
b = strip(BASE_URL)
if b.endswith("/v1/chat/completions"): url = b
elif b.rstrip("/").endswith("/v1"): url = b.rstrip("/") + "/chat/completions"
else: url = b.rstrip("/") + "/v1/chat/completions"
```

文档中 **只推荐一种写法**（例如：「填到 `/v1` 为止」），减少支持成本。

---

## 4. HTTP 请求与响应解析

### 4.1 请求体（与 OpenRouter 对齐）

```json
{
  "model": "<planner_or_rerank_model>",
  "messages": [{"role": "user", "content": "<prompt>"}],
  "temperature": 0
}
```

### 4.2 Headers

- `Content-Type: application/json`
- 若 `LAST30DAYS_OPENAI_COMPAT_API_KEY` 非空：`Authorization: Bearer <key>`
- 若为空：**不发送** `Authorization`（适配 Ollama 默认）

### 4.3 响应解析

沿用 `extract_openai_text(payload)`（`scripts/lib/providers.py`）。  
Ollama 典型返回：`choices[0].message.content` 为 **字符串**，已有分支：

```405:407:skills/last30days/scripts/lib/providers.py
            message = item.get("message") or {}
            if isinstance(message, dict) and isinstance(message.get("content"), str):
                return message["content"]
```

若某后端返回 `content` 为 **数组**（多模态），再补一小段兼容（MVP 可只支持字符串）。

### 4.4 JSON模式

`generate_json` 仍用 **提示词约束 + `extract_json`**，**不强制** `response_format: json_object`（提高与旧本地后端兼容性）。

---

## 5. 代码改动清单

### 5.1 `scripts/lib/providers.py`

1. **新增** `OpenAICompatibleClient(ReasoningClient)`   - `__init__(self, chat_completions_url: str, api_key: str | None)`  
   - `generate_text`：`http.post(chat_completions_url, payload, headers=..., timeout=90)`  
2. **`_MODEL_DEFAULTS`** 增加：  
   `"openai_compatible": ("qwen2.5:14b", "qwen2.5:14b")`（或项目统一默认，文档说明可覆盖）  
3. **`_resolve_model_pins`**：当 `provider_name == "openai_compatible"` 时 **跳过** `_require_gemini_31_preview`。  
4. **`resolve_runtime`**：  
   - `if provider_name == "openai_compatible":`  
     - 读取并规范化 base → `chat_completions_url`  
     - 若缺失 base → `raise RuntimeError(...)`  
     - `return ProviderRuntime(..., reasoning_provider="openai_compatible", ...), OpenAICompatibleClient(...)`  
 - **`auto` 分支**：**不**加入 `openai_compatible`（保持 MVP）。

### 5.2 `scripts/lib/schema.py`

扩展 `ProviderRuntime.reasoning_provider` 的 `Literal`，至少包含：

- `"openai_compatible"`

并建议 **一并纳入** 当前运行时已返回但类型未列出的 **`"openrouter"`**（与 `resolve_runtime` 一致，避免静态类型/文档漂移）。

### 5.3 `scripts/lib/env.py`

在 `keys` 列表中增加：

- `('LAST30DAYS_OPENAI_COMPAT_BASE_URL', None)`
- `('LAST30DAYS_OPENAI_COMPAT_API_KEY', None)`

### 5.4 `scripts/lib/pipeline.py` — `diagnose`

1. **`providers_status`** 增加：  
   `"openai_compatible": bool(config.get("LAST30DAYS_OPENAI_COMPAT_BASE_URL"))`  
   （或 `strip` 后非空）  
2. **`local_mode`**改为：  
   `not any(providers_status.values())`  
   从而在 **仅配置本地兼容** 时 **`local_mode` 为 false**（与「无推理 key」区分）。

可选：增加 `openai_compat_base_url_host` 仅主机名（脱敏），便于排障。

### 5.5 `scripts/lib/providers.py` — `mock_runtime`

若 `mock_runtime` 内对 `provider_name` 有枚举校验，需允许 `openai_compatible`（或 mock 仍走 gemini 默认，与现网一致）。

### 5.6 测试（建议）

- **单元测试**：mock `http.post` 返回最小 `{"choices":[{"message":{"content":"{\"a\":1}"}}]}`，断言 `OpenAICompatibleClient.generate_json` 可解析。  
- **可选**：URL 规范化函数表驱动测试（3～5 个用例）。

---

## 6. 失败与降级（沿用现网）

| 阶段 | 行为 |
|------|------|
| Planner `generate_json` 失败 | 现有 **deterministic fallback**（日志已打印） |
| Rerank `generate_json` 失败 | 现有 **local-score fallback** |
| FunJudge 等 | 各自 try/except，与现网一致 |

---

## 7. 文档与示例

1. 新增或合并 **`docs/integrations/last30days/local-setup.md`**（或本节附录）。  
2. **`cloud.env.example`** 末尾增加「本地兼容」注释块（无真实 URL敏感信息）。  
3. **`skills/article.research/SKILL.md`**（可选）：一句「可选用 `openai_compatible`，见 `docs/integrations/last30days/local-openai-compatible-plan.md`」。

### 7.1 示例 `.env` 片段

```bash
LAST30DAYS_REASONING_PROVIDER=openai_compatible
LAST30DAYS_OPENAI_COMPAT_BASE_URL=http://127.0.0.1:11434/v1
# LAST30DAYS_OPENAI_COMPAT_API_KEY=ollama
LAST30DAYS_PLANNER_MODEL=qwen2.5:14b
LAST30DAYS_RERANK_MODEL=qwen2.5:14b
```

---

## 8. 验收标准

1. `LAST30DAYS_REASONING_PROVIDER=openai_compatible` + Ollama 已 `pull` 模型，`python3 scripts/last30days.py --diagnose` 中：  
   - `openai_compatible`（或等价键）为 **true**  
   - `local_mode` 为 **false**  
2. `python3 scripts/last30days.py --quick "smoke topic" --save-dir /tmp/t`：  
   - 进程退出码 0  
   - 日志中 **Planner/Rerank 不持续**报连接拒绝（若报 JSON 错误偶发可接受，不应全程无 LLM 却 silent）  
3. `git diff` 限定在约定文件，便于上游 `git pull` 后 rebase。

---

## 9. 与上游同步策略

- 改动集中 **`providers.py` / `env.py` / `schema.py` / `pipeline.py`**，冲突时优先以 **单文件 patch** 维护「内容工厂 fork 说明」（如 `docs/integrations/last30days/FORK-PATCHES.md` 一行列表）。  
- 若上游日后官方支持同类能力，可 **删除本地 patch** 切回上游。

---

## 10. 风险摘要

| 风险 | 缓解 |
|------|------|
| 小模型 JSON 差 | 文档推荐 Qwen2.5 14B+；接受 fallback |
| 上下文截断 | 缩短 rerank shortlist 或换长上下文模型 |
| `local_mode` 误导 | 必做 §5.4 diagnose |
| `Literal` 与运行时不一致 | schema 补全 `openrouter` + `openai_compatible` |

---

## 11. 实现须避坑（代码级）

1. **`_MODEL_DEFAULTS` 必须包含 `openai_compatible`**  
   `_resolve_model_pins` 使用 `_MODEL_DEFAULTS.get(provider_name, (GEMINI_FLASH_LITE, GEMINI_FLASH_LITE))`。若漏加键，**会静默退回 Gemini 默认模型名**，Ollama 将报「model not found」或行为怪异。  
2. **`mock_runtime`** 使用 `if provider_name not in _MODEL_DEFAULTS: raise`。不把 `openai_compatible` 写入 `_MODEL_DEFAULTS` 会导致 **`--mock` 路径**显式选本地时直接报错。  
3. **`ProviderRuntime.reasoning_provider`** 若仍用窄 `Literal`，需在 **`openrouter` / `openai_compatible`** 上三处一致：`schema.py`、`resolve_runtime` 返回值、`Report` 序列化（`to_dict` 无枚举校验，但类型与文档应一致）。  
4. **`extract_openai_text` 与 `choices` 形态**：多数 Ollama 返回 `choices` 为列表且含 `message.content` 字符串；若后端只返回 `choices[0].delta`（流式误开），需关闭流式或改客户端。  
5. **显式 `LAST30DAYS_REASONING_PROVIDER=openai_compatible` 但未配置 BASE_URL**：须在 **`resolve_runtime` 分支首行** `raise RuntimeError`，避免落入末尾 `Unsupported reasoning provider`。

---

## 12. 修订记录

| 版本 | 日期 | 说明 |
|------|------|------|
| v1 | 2026-04-13 | 初稿：评审后完善 URL/Header/schema/diagnose/验收 |
| v1.1 | 2026-04-13 | 全面评审：补充 §11 实现避坑（`_MODEL_DEFAULTS` / mock / Literal） |
