# Skill: `theme.rank`

**阶段**：B

见 [规划设计方案](../../docs/规划设计方案.md) §3.3；输出含 `rank_scores` 的主题包列表。阈值参考 `config/defaults.yaml` 中 `theme_risk_block_above`。

## Trigger

- `state.current_stage == "B"` 且 A 已完成。  
- `runs/<id>/raw/sources/hotspots.json` 存在且可读。  
- 未命中影响 B 的未决红灯，且 HITL 不阻塞 B。

## Inputs

- `runs/<id>/raw/sources/hotspots.json`。  
- `run.yaml`：`max_themes`, `theme_risk_block_above`（若存在）。  
- `config/defaults.yaml`：评分权重、默认阈值。  

## Outputs

- `runs/<id>/themes/theme_candidates.json`，至少包含：
  - `theme_id`, `title`, `angle`, `audience`, `keywords[]`, `risk_flags[]`, `source_refs[]`, `rank_scores`
  - **`score_explanation`**（改进点 5 - 可解释性）：为每个主题生成 4 维度得分解释（heat/novelty/writability/risk），每维度 1-2 句人话说明来源
  - **`human_feedback`**（改进点 10 - 可选）：若存在人类评分则包含 `rating` (1-5 星) 和 `comment`
- 更新：
  - `state.artifacts["B"]`
  - `manifest.files["B.themes"]`
  - `events`（`start/done|error`）

### 输出示例（含 score_explanation）

```json
{
  "theme_id": "theme-01",
  "title": "AI Agent 如何改变 2026 年的工作方式",
  "angle": "从'建议到执行'的拐点分析",
  "audience": "企业管理层、HR 负责人、数字化转型团队",
  "keywords": ["AI Agent", "工作方式", "企业自动化", "人机协作"],
  "risk_flags": [],
  "source_refs": [
    "https://example.com/ai-agent-trend-2026",
    "https://example.com/enterprise-automation"
  ],
  "rank_scores": {
    "heat": 0.85,
    "novelty": 0.72,
    "writability": 0.90,
    "risk": 0.15
  },
  "score_explanation": {
    "heat": "近 7 天内 12 篇相关文章，3 个热门话题提及，GitHub 趋势榜前 10",
    "novelty": "独特视角：从'建议到执行'的拐点分析，而非泛泛而谈 AI 影响",
    "writability": "充足素材：25 个企业案例，5 个落地场景，技术栈清晰",
    "risk": "低风险：无敏感话题，纯技术/管理视角，无品牌贬损"
  }
}
```

## Idempotency

- 对输入热点与参数做稳定哈希，未变化时允许 `no_op`。  
- 同一主题（高相似）应合并或降权，避免重复候选。

## Invalidation

- B 输出变化（候选集合或排序显著变化）时，默认失效 C-F。  
- 若仅补充 metadata 且 `theme_id` 与选中主题未变化，可标记 `partial_success`，由策略决定是否失效下游。

## Failure / Retry

- `retryable_error`：模型暂时不可用、向量服务瞬时失败。  
- `fatal`：输入热点缺失、输出 schema 不可修复。  
- 重试后仍失败则写入 `state.errors[]` 并停止本轮。

## QC Hook

- 调用 `qa.theme` 检查 `source_refs`、风险分流、schema 完整性。  
- `qa.theme` block 时 B 不进入 `completed[]`。

## 推荐方案（GitHub 调研吸收）

- 采用“热度/新颖度/可写性/风险”四维评分，支持阈值淘汰。  
- 对候选主题做语义去重（embedding 相似度），避免同题重复。  
- 输出 `source_refs` 与 `rank_scores`，保证可追溯。

参考仓库：
- `MaartenGr/BERTopic`
- `davidjosipovic/news-trend-analysis`

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
