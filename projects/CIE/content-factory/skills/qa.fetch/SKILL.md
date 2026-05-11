# Skill: `qa.fetch`

**阶段**：A 质检

见 [规划设计方案](../../docs/规划设计方案.md) §11.2（A 行）。输出 `qc/fetch_report.json` 或由 `qa.gate` 汇总。

## Trigger

- 在 A 阶段产物生成后由 `qa.gate` 调用（system hook）。  
- `raw/sources/hotspots.json` 已存在。

## Inputs

- `runs/<id>/raw/sources/hotspots.json`  
- `runs/<id>/raw/source_index.json`  
- `run.yaml`：`qc_profile`, `qc_fail_on_warn`

## Outputs

- `runs/<id>/qc/A_report.json`（或统一汇总中的 A 子对象）  
- 统一字段：`stage`, `profile`, `passed`, `blocking_issues[]`, `warnings[]`, `metrics{}`

## Idempotency

- 输入与规则配置未变化时，重复执行应生成语义等价报告。  

## Invalidation

- QA 报告本身不触发阶段失效；但 `passed=false` 会阻止 A 进入 `completed[]`。

## Failure / Retry

- `retryable_error`：报告写入失败、短暂文件锁冲突。  
- `fatal`：输入文件缺失且无法恢复。  

## QC Hook

- 本 Skill 即 QC 子检查项，结果由 `qa.gate` 汇总并决策放行。

## 推荐方案（GitHub 调研吸收）

- 必检：白名单、必需字段、抓取时间戳、来源可追溯。  
- 建议输出 `metrics`：抓取条数、去重率、可用来源占比。  
- 对 404/空摘要按 warn 记录，缺关键字段按 block。

参考思想：
- `great-expectations/great_expectations`（数据质量门禁）

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
