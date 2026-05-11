# last30days：方案 1（云端 key）配置指南

面向内容工厂 `skills/last30days/`；权威行为以仓库内脚本为准。

**本地 OpenAI 兼容（Ollama 等）改造方案**（设计与验收）：见 [local-openai-compatible-plan.md](./local-openai-compatible-plan.md)。

## 1. 配置文件位置

默认：**`~/.config/last30days/.env`**（权限建议 `chmod 600`）。

可选：在内容工厂或某 run 目录上层的 **`.claude/last30days.env`**（会覆盖全局同名字段）。

## 2. 最小可跑（推荐先 Gemini）

1. 打开 [Google AI Studio](https://aistudio.google.com/apikey) 创建 **API key**。  
2. 写入 `~/.config/last30days/.env`：

```bash
GOOGLE_API_KEY=你的密钥
LAST30DAYS_REASONING_PROVIDER=auto
SETUP_COMPLETE=true
```

3. 自检：

```bash
cd /path/to/content-factory
python3 skills/last30days/scripts/last30days.py --diagnose
python3 skills/last30days/scripts/last30days.py --quick --emit md --save-dir /tmp/l30d-test "测试主题"
```

`--diagnose` 中应能看到 `providers` 里与 Google/OpenAI 等相关的可用性；若推理仍走 `local`，说明 key 未载入或 `OPENAI_AUTH_STATUS` 未通过。

## 3. 选用 OpenAI 官方

在 `.env` 中设置 `OPENAI_API_KEY`；保持 `LAST30DAYS_REASONING_PROVIDER=auto` 时，**仅当没有配置有效的 Google key** 时才会优先用 OpenAI（见 `scripts/lib/providers.py` 中 `resolve_runtime`）。若只想用 OpenAI：

```bash
LAST30DAYS_REASONING_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

## 4. 选用 OpenRouter

```bash
OPENROUTER_API_KEY=sk-or-v1-...
LAST30DAYS_REASONING_PROVIDER=openrouter
```

可按需设置 `LAST30DAYS_PLANNER_MODEL` / `LAST30DAYS_RERANK_MODEL`（OpenRouter 模型 ID）。

## 5. 增强信源（按需）

| 目标 | 变量 |
|------|------|
| Reddit 评论 / TikTok / Instagram | `SCRAPECREATORS_API_KEY` |
| X 搜索 | `AUTH_TOKEN` + `CT0`，或运行 `setup` |
| Web 检索 | `BRAVE_API_KEY` / `EXA_API_KEY` / `SERPER_API_KEY` 等（与 diagnose 一致） |

## 6. 与内容工厂 run 衔接

```bash
python3 skills/last30days/scripts/last30days.py --quick --emit md \
  --save-dir "runs/<run_id>/raw/notes" \
  "你的查询句"
```

详见 `skills/article.research/SKILL.md` 与 `docs/规划设计方案.md` §0.1。

## 7. 示例模板文件

可复制：`docs/integrations/last30days/cloud.env.example`
