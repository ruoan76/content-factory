# Skill: `qa.gate`

按 `current_stage` 调用 `qa.fetch` … `qa.video` 中 applicable 子集，汇总 **`runs/<id>/qc/`** 报告。

## Trigger

- 在每个业务阶段成功产出后由 `pipeline.run` 触发。  
- 作为 **system hook** 执行，不计入 A1 的“每轮一个业务 Skill”限制。

## Inputs

- `runs/<id>/state.json`（至少含 `current_stage`、`completed[]`）。  
- `runs/<id>/run.yaml`：`qc_profile`, `qc_fail_on_warn`, `qc_skip_stages`, `qc_block_on`。  
- 当前阶段产物与对应 `qa.*` 所需输入文件。

## 阶段路由决策表（固定）

- `A` -> `qa.fetch`  
- `B` -> `qa.theme`  
- `C` -> `qa.article`  
- `D` -> `qa.deck`  
- `E` -> `qa.storyboard`  
- `F` -> `qa.video`

说明：
- 字母 **G**（口播稿）未单独占一行路由：产物为 `decks/speaker_script.md`，格式校验见 `tools/qa_gate.py` 的 `qa.speaker_script`（常用 `--stage ALL` 或 E 前自检）。  
- 若 `current_stage` 在 `qc_skip_stages`，写 `skip` 事件并跳过子检查。  
- 若阶段无对应产物，直接输出 `passed=false` 的 block 报告。  
- 若未来增加阶段，必须同步扩展该路由表与 `docs/规划设计方案.md`。

### D 阶段 schema 门禁（强制）

在调用 `qa.deck` 前，先执行 schema 校验：

- `skills/_shared/schemas/deck.schema.json`
- `skills/_shared/schemas/deck_ir.schema.json`（若 `deck_ir.json` 存在）
- `skills/_shared/schemas/asset_manifest.schema.json`（若 `asset_manifest.json` 存在）

任何一个校验失败，直接输出 `passed=false`，并将问题类型标记为 `artifact_unusable`。

## 阻断判定（`qc_block_on`）

默认阻断类型：

- `compliance`
- `copyright`
- `artifact_unusable`

建议判定流程：

1. 先由各 `qa.*` 输出问题条目，并为每个问题标注类型（如 `content_quality`, `timing_quality`, `compliance`）。  
2. `qa.gate` 将问题类型与 `run.yaml.qc_block_on` 做交集。  
3. 有交集 -> `passed=false` 且 `event=qc_fail`（阻断）。  
4. 无交集 -> 允许继续主链路，并将修复建议写入 `pending_tasks[]`（迭代输入）。

## Outputs

- `runs/<id>/qc/<stage>_report.json`（子检查结果）。  
- `runs/<id>/qc/summary.json`（可选汇总，按阶段聚合）。  
- `events` 中写入：`start`、`done`、`qc_fail`、`error`（按结果）。
- 每份 QC 报告必须附带 `remediation_suggestions[]`（可执行修复建议）与 `next_iteration_inputs[]`（下一轮迭代输入）。

## 必读

- [规划设计方案](../../docs/规划设计方案.md) 第 11 节  
- `run.yaml`：`qc_profile`、`qc_fail_on_warn`、`qc_skip_stages`

## 行为摘要

- **minimal**：schema + 哈希一致性。  
- **standard / strict**：按阶段扩展 block/warn 规则（见方案 §11.2）。  
- 默认策略：**尽量不阻断主流程**，除非命中不可协商项（合规、版权、核心数据完整性、产物不可用）。
- `passed == false` 且命中不可协商项时：不写入下游 `completed[]`；否则允许“带改进项继续”，并写入 `pending_tasks` 作为后续修复任务。

## Idempotency

- 同一阶段、同一输入、同一 `qc_profile` 下重复执行，报告应语义一致（忽略时间戳）。  

## Failure / Retry

- `retryable_error`：报告写入冲突、瞬时文件锁。  
- `fatal`：关键输入缺失且不可恢复、路由配置缺失。  
- 重试耗尽后写 `state.errors[]`，并发出 `event=error`。

## 方案吸收（GitHub 调研）

- 采用“质量门禁 + 迭代输入”模式：阶段完成即质检，优先给出修复路径；仅高风险问题阻断。  
- 报告结构统一：`passed` / `blocking_issues` / `warnings` / `metrics`。  
- 支持 profile 分级（minimal/standard/strict），便于从小到大演进质量策略。

参考仓库：
- `great-expectations/great_expectations`（数据质量门禁思想）
- `prefecthq/prefect`（状态与恢复思想）

## 输出

- `qc/<stage>_report.json` 或 `qc/summary.json`，字段含 `passed`、`blocking_issues`、`warnings`、`metrics`。

## 运行说明（最小可执行）

- 由 `pipeline.run` 在每阶段完成后自动触发。  
- 严格模式下由模型编排按本 Skill 约定执行 QC，不依赖脚本内置实现。
