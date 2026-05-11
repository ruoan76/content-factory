# Skill: `qa.theme`

**阶段**：B 质检

见 [规划设计方案](../../docs/规划设计方案.md) §11.2（B 行）。

## Trigger

- 在 B 阶段产物生成后由 `qa.gate` 调用。  
- `themes/theme_candidates.json` 已存在。

## Inputs

- `runs/<id>/themes/theme_candidates.json`  
- `run.yaml`：`qc_profile`, `theme_risk_block_above`  
- `config/defaults.yaml`：评分/阈值默认

## Outputs

- `runs/<id>/qc/B_report.json`（或汇总中的 B 子对象）  
- 字段：`stage`, `profile`, `passed`, `blocking_issues[]`, `warnings[]`, `metrics{}`

## Idempotency

- 同输入同规则重复执行，输出应一致（忽略时间戳）。

## Invalidation

- 仅输出 QC 报告，不直接失效下游；`passed=false` 时阻止 B 放行。

## Failure / Retry

- `retryable_error`：读取临时失败或报告写入冲突。  
- `fatal`：候选主题文件缺失或 schema 无法解析。  

## QC Hook

- 本 Skill 结果由 `qa.gate` 汇总，并映射到 block/warn 策略。

## 推荐方案（GitHub 调研吸收）

- 必检：`source_refs` 非空、`rank_scores` 合法、风险阈值分流正确。  
- 对高相似主题做 warn（避免同题重复）。  
- 输出 `metrics`：候选主题数、被淘汰主题数、高风险占比。

参考思想：
- BERTopic 语义聚类后再评分

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
