# Skill: `qa.article`

**阶段**：C 质检

禁用词、参考文献、结构；与 `brand.yaml`、`_shared/policies.md` 对齐。

## Trigger

- 在 C 阶段产物生成后由 `qa.gate` 调用。  
- `articles/article.json` 存在。

## Inputs

- `runs/<id>/articles/article.json`  
- `skills/_shared/policies.md`  
- `config/brand.yaml`（禁用词与品牌约束）  
- `run.yaml`：`qc_profile`, `qc_fail_on_warn`

## Outputs

- `runs/<id>/qc/C_report.json`（或汇总中的 C 子对象）  
- 字段：`stage`, `profile`, `passed`, `blocking_issues[]`, `warnings[]`, `metrics{}`

## Idempotency

- 输入文章与规则配置未变化时，结果应保持一致。

## Invalidation

- QC 报告不直接使 D-F 失效；但 `passed=false` 必须阻断 C 放行。

## Failure / Retry

- `retryable_error`：读取策略文件冲突、报告落盘瞬时失败。  
- `fatal`：文章主文件缺失或结构不可解析。  

## QC Hook

- 本 Skill 由 `qa.gate` 编排，作为 C 阶段放行依据。

## 推荐方案（GitHub 调研吸收）

- 必检：关键段落是否有引用映射；禁用词命中；必要章节完整性。  
- 建议输出 `metrics`：citation_coverage、段落长度分布、疑似无证据断言数。  
- 对高风险断言做 block，对风格偏差做 warn。

参考仓库/集合：
- `Cartus/Automated-Fact-Checking-Resources`
- `HITsz-TMG/awesome-llm-attributions`

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
