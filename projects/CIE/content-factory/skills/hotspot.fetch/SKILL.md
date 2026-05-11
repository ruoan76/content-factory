# Skill: `hotspot.fetch`

**阶段**：A（热点采集）

见 [docs/规划设计方案.md](../../docs/规划设计方案.md) §2.1、§3.2、§11.2。归一化条目、去重 URL、尊重 `config/sources` 与速率限制。

## Trigger

- `state.current_stage == "A"` 且未在 `completed[]`。  
- 已完成异步沟通读取与红黄灯判定。  
- 未命中影响 A 阶段的未决红灯。  
- 若 `state.waiting_hitl == true` 且阻塞 A，禁止执行。

## Inputs

- `runs/<id>/run.yaml`：`domain`, `lang`, `max_sources`, `source_whitelist`（若存在）。  
- `config/defaults.yaml`：抓取窗口、速率限制默认值。  
- 可选：`config/sources.local.yaml`（本地源配置，不入库）。  

## Outputs

- `runs/<id>/raw/sources/hotspots.json`（归一化条目）。  
- `runs/<id>/raw/source_index.json`（URL、抓取时间、许可/备注）。  
- `runs/<id>/raw/notes/collector_note.md`（可选）。  
- 更新：
  - `state.artifacts["A"]`
  - `manifest.files["A.hotspots"]`
  - `logs/events.ndjson`（`start/done` 或 `error`）

## Idempotency

- 对输入配置与来源快照做稳定哈希；哈希未变化时允许 `no_op`。  
- 对已存在的 `hotspots.json`，按 `url` 去重后再写入，避免重复项扩散。

## Invalidation

- A 阶段输出发生变化（内容哈希变化）时，默认失效 B-F：  
  - 清理 `state.completed` 中 `B..F`  
  - 记录 `event=invalidate`  
  - 标记下游关键产物过期

## Failure / Retry

- `retryable_error`：网络超时、临时限流、上游 5xx。  
- `fatal`：schema 不可修复、来源配置缺失且无默认兜底。  
- 重试策略：指数退避，次数由 `run.yaml`/`defaults.yaml` 限制。

## QC Hook

- 本阶段后调用 `qa.fetch`（通常由 `qa.gate` 编排）。  
- `qa.fetch` block 时不得将 A 写入 `completed[]`。

## Provider Resolution（provider 决策与红灯边界）
本阶段不应因为缺少“新闻 API / 社交媒体 API Key / token”而中止流水线；相反应进入**可降级模式**，确保输出契约仍满足后续阶段输入要求。

### Provider 类型
1. `manual_seed`（不需要 API key，最低依赖）
   - 输入来源（按优先级）：`runs/<id>/run.yaml` 中的手动热点话题/种子，或 `runs/<id>/raw/notes/hotspot_seed.*`（若存在）
   - 可靠度标记：`reliability = low`（除非 seed 本身包含可核验来源元数据）
2. `rss`（推荐零 key 路径）
   - 输入来源：`config/sources.local.yaml` 中 `type: rss` 的订阅源
   - 可靠度标记：`reliability = medium`
3. `multi_source_tool`（推荐“无需付费 key 的多源聚合”）
   - 在 OpenClaw 环境中，如存在可用的多源聚合能力，**优先**使用本仓库 [`skills/last30days/scripts/last30days.py`](../last30days/scripts/last30days.py)（`--quick` 降低延迟；`--save-dir runs/<id>/raw/notes` 便于与 C 阶段衔接），将结果映射为 `hotspots.json` 条目。
   - 若该能力需要 `SCRAPECREATORS_API_KEY` 等付费 key，则它属于“增强 provider”：默认不启用，或启用时必须在异步沟通红灯解除后才启用。
4. `paid_apis`（红灯事项，默认关闭）
   - 新闻 API（NewsAPI/Google News API 等）、社交平台 API（Twitter/微博等）需要 key/token。
   - 若缺少 key/token：不得硬失败；只允许退回到 `manual_seed` 或 `rss`。

### Provider 优先级（默认）
1. `manual_seed`
2. `rss`
3. `multi_source_tool`（仅在可用且不触发红灯的前提下）
4. `paid_apis`

### 当没有任何可用 provider 时
- 默认行为：进入 `fallback_no_sources`，仍然生成 `hotspots.json`（低可靠度、来源标记为 `fallback_manual`），并写入 `source_index.json` 的 `notes` 说明“未能访问外部数据源，本次为降级生成”。（`run.yaml.hotspot.fail_on_no_sources` 未配置时按 `false` 处理；仅当其为 `true` 才允许 `fatal`）

## Execution Strategy（让 openclaw 自己完成“调研 + 产出文件”）
本阶段在 `executor_mode=model_only` 下运行时，可能无法保证一定能在本机直接执行脚本或 HTTP 请求。因此必须按“**工具可用则用、不可用则退化**”的方式执行。

### Step 1：准备候选热点（Acquire）
- 若命中 `manual_seed`：
  - 读取手动热点种子（话题/关键词/条目）
  - 生成不少于 `min(10, max_sources)` 个“候选热点条目”（先聚合式短句）
- 否则若命中 `rss`：
  - 读取 `config/sources.local.yaml` 中 `type: rss` 的订阅源
  - 对每个 RSS 源抓取/扫描最新条目，得到候选（至少与 `max_sources` 同量级）
  - 对每条候选抽取/构造：`title`, `url`, `fetched_at`, `summary`
- 否则若命中 `multi_source_tool`：
  - 使用等价能力（例如 OpenClaw skill）获得候选热点条目
  - 必须把结果映射到本阶段的统一归一化结构
  - 若工具不可用或触发需要 key 的红灯：退回 `manual_seed`
- 否则：走 `fallback_no_sources`
  - 使用 `run.yaml.domain/lang` + 已知上下文（如选题/主题）生成候选，并标记低可靠度

### Step 2：清洗与归一化（Normalize）
对所有候选条目执行：
- 去重：以 `url` 作为主键去重（无 url 的候选只能在最后降级阶段允许，且必须生成稳定的 `id`）
- 时间字段：`fetched_at` 必须存在（使用本阶段执行的当前时间）
- 摘要字段：
  - 若原始候选有 `summary/snippet`：直接用（必要时截断）
  - 若无：用 `title + 1-2 句解释` 生成摘要，并在 `collector_note.md` 明确标记“摘要为生成”

### Step 3：写入契约文件（Write）
必须保证以下文件写入成功：
- `runs/<id>/raw/sources/hotspots.json`：数组，每项至少包含
  - `id`（稳定，不因顺序变化）
  - `title`
  - `summary`
  - `url`
  - `fetched_at`（ISO8601 时间）
- `runs/<id>/raw/source_index.json`：数组，至少包含
  - `url`
  - `fetched_at`
  - `license` 或 `license_note`（若未知写 `license_note="unknown"`）
  - `notes`（区分 provider：`rss` / `manual_seed` / `fallback_manual` / `paid_apis`）

## 记录（Logging）
建议在 `runs/<id>/raw/notes/collector_note.md` 里落地：
- 本次使用的 provider 列表与启用原因/降级原因
- 是否使用了生成摘要或占位 URL（必须标记）

## 质量自检（Self-check before done）
在 `done` 前，必须自检：
- `hotspots.json` 非空，且去重后条目数 `>= min(3, max_sources)`（降级时也必须满足最低）
- 每项包含 `url/fetched_at/summary`
- URL 去重键在 `hotspots.json` 和 `source_index.json` 中保持一致（降级占位 URL 情况下，collector_note 已解释）

## 推荐方案（GitHub 调研吸收）

- 采用 “抓取 -> 清洗 -> 归一化 -> 去重 -> 索引” 五段式。  
- 参考 BERTopic 思路做语义向量准备（供 B 阶段聚类），而不是仅关键词规则。  
- 输出必须包含 `url`、`fetched_at`、`summary`，并写入 `raw/source_index.json`。

参考仓库：
- `MaartenGr/BERTopic`
- `davidjosipovic/news-trend-analysis`

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
