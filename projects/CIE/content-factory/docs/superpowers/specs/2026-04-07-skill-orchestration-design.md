# 纯模型状态机执行协议 v1（A + A1）

本文定义 `content-factory` 在 **纯模型驱动（A）** 与 **单步推进（A1）** 前提下的统一执行协议。  
目标：不依赖脚本编排入口，仍具备状态机可恢复、质量门禁、红黄灯治理与可审计能力。

---

## 1. 设计结论

- 采用 **A + A1**：
  - A：严格模型驱动，不使用脚本执行器。
  - A1：每一轮（tick）最多执行一个原子 Skill，完成后立即落盘并结束该轮。

---

## 2. 术语

- **Tick**：一次推进轮次。固定流程：读取上下文 -> 仲裁 -> 执行 0/1 个 Skill -> 落盘。
- **Stage**：A/B/C/D/E/F/G/H 阶段。
- **Skill**：原子能力单元（如 `hotspot.fetch`、`theme.rank`、`article.draft`）。
- **Gate**：门禁结果，来自红灯/HITL/QC。
- **Run Journal**：本 run 的状态与日志总和（`state.json`、`manifest.json`、`logs/events.ndjson`、`qc/*`）。

---

## 3. 执行不变量（必须满足）

1. 每次执行任何阶段前，必须重读异步沟通文档（全局 + run 级）。
2. 每次 tick 最多执行一个**业务原子 Skill**（A1）；`qa.gate` 视为 **system hook**，不计入 A1 配额。
3. 红灯只阻塞受影响阶段与其下游，不得全局无差别停摆。
4. 阶段完成后默认触发 `qa.gate`（受 `qc_profile`、`qc_skip_stages`、`qc_fail_on_warn` 控制）。
5. 关键哈希变更必须触发下游失效（至少 `deck_hash` -> 失效 G/E/F；`speaker_script` -> 失效 E/F）。
6. 任何状态变更都必须写入 `events.ndjson` 与 `state.json`。
7. 未落盘不得宣称成功；落盘失败视为本轮失败。

---

## 4. Tick 协议（pipeline.run 行为）

`pipeline.run` 不再是脚本入口概念，而是模型每轮执行时必须遵守的协议。

### 4.1 读取顺序（固定）

1. `三万的写作项目.md`
2. `docs/异步沟通.md`
3. `runs/<run_id>/异步沟通.md`（存在则读取，且可覆盖全局冲突项）
4. `runs/<run_id>/run.yaml`
5. `runs/<run_id>/state.json`
6. `runs/<run_id>/manifest.json`（若存在）
7. `runs/<run_id>/qc/*.json`（最近一次结果）

### 4.2 仲裁顺序（固定）

1. 红灯（费用/架构/大范围）  
2. QC block  
3. HITL  
4. 黄灯  
5. QC warn

### 4.2.1 阶段偏序（固定）

- 默认偏序：`A -> B -> C -> D -> G -> E -> F -> H`（口播 G 在分镜 E 之前；与 `skills/orchestrator/SKILL.md` 一致）。
- 红灯若声明 `affects_stage: ["C"]`，则默认阻塞 `C` 及其下游各阶段（按上列偏序自动推导）。
- 若需非线性并行准备任务，必须在 `run.yaml` 中显式声明额外 DAG；未声明即按线性偏序处理。

### 4.3 本轮决策结果（二选一）

- **执行分支**：选择唯一一个可执行 Skill，写入 `event=start`，执行后进入落盘。
- **等待分支**：若无可执行 Skill，写入 `event=blocked|waiting`，并更新 `state.waiting_*` 后结束本轮。

---

## 5. `state.json` 规范（v1）

建议结构：

```json
{
  "state_version": 3,
  "current_stage": "A",
  "completed": [],
  "waiting_hitl": false,
  "waiting_hitl_stage": null,
  "waiting_async_comms": false,
  "async_blockers": [
    {
      "id": "Q-2026-04-07-001",
      "type": "red_light",
      "reason": "new paid API required",
      "affects_stage": ["B", "C", "D", "E", "F", "G", "H"],
      "detected_at": "2026-04-07T12:00:00Z",
      "status": "open"
    }
  ],
  "pending_tasks": [
    {
      "task_id": "task-B-theme-rank-001",
      "stage": "B",
      "skill": "theme.rank",
      "blocked_by": ["Q-2026-04-07-001"],
      "reason": "red light unresolved",
      "status": "blocked",
      "retry_count": 0,
      "created_at": "2026-04-07T12:00:00Z",
      "resumed_at": null
    }
  ],
  "artifacts": {},
  "errors": [],
  "last_successful_hashes": {
    "article_hash": "",
    "deck_hash": ""
  },
  "last_tick_at": "2026-04-07T12:00:00Z",
  "last_tick_result": "success"
}
```

关键说明：

- `async_blockers` 从“字符串列表”升级为对象，必须包含 `affects_stage[]`。
- `pending_tasks.status` 枚举：`blocked | ready | running | done | failed`。
- `last_tick_result` 枚举：`success | no_op | partial_success | blocked | waiting | failed`。
- 并发保护：写回 `state.json` 时必须使用 `state_version + 1`；若落盘前版本已变化，则放弃写入并重读后重算本轮决策。

---

## 6. `manifest.json` 规范（v1）

最低要求字段：

- `run_id`
- `generated_at`
- `files`（产物路径与 sha256）
- `last_successful_hashes.article_hash`
- `last_successful_hashes.deck_hash`
- `toolchain`（结构固定，见下）

建议每次产物更新时同步更新 `files.<key>.updated_at`。

`toolchain` 最小结构：

```json
{
  "llm": {"provider": "openai", "model": "gpt-5.x", "version": "2026-xx"},
  "tts": {"provider": "xxx", "model": "xxx", "version": "x.y"},
  "render": {"engine": "ffmpeg", "version": "x.y.z"}
}
```

---

## 7. `logs/events.ndjson` 事件协议（v1）

每行一个 JSON，建议字段：

- `ts`：UTC ISO 时间
- `run_id`
- `stage`
- `skill`
- `event`：`start | done | skip | blocked | waiting | resume | retry | qc_fail | error | invalidate`
- `detail`
- `state_patch`：可选，描述本次状态变化摘要

示例：

```json
{"ts":"2026-04-07T12:01:00Z","run_id":"2026-04-07_salesforce-intro","stage":"B","skill":"theme.rank","event":"start","detail":"tick begin"}
{"ts":"2026-04-07T12:01:22Z","run_id":"2026-04-07_salesforce-intro","stage":"B","skill":"theme.rank","event":"done","detail":"generated 6 candidates"}
```

---

## 8. 原子 Skill 契约模板（必须补齐到各 `skills/*/SKILL.md`）

每个 Skill 固定包含以下章节，缺一视为未完成接入：

1. **Trigger**：触发条件（阶段、依赖文件、红灯/HITL/QC 前置）
2. **Inputs**：读取路径、必需字段、可选字段与默认值
3. **Outputs**：写入路径、schema、必须更新的 `state/manifest` 字段
4. **Idempotency**：重复执行判定、no-op 条件
5. **Invalidation**：输出变化对下游的失效规则
6. **Failure/Retry**：`retryable_error | fatal` 的判定与重试策略
7. **QC Hook**：对应 `qa.*` 与 `qa.gate` 行为

---

## 9. 下游失效规则（v1）

最小必需规则：

1. `article_hash` 变化 -> 失效 D/G/E/F/H（至少清空其 completed 标记与关键产物指针）
2. `deck_hash` 变化 -> 失效 G/E/F/H
3. `speaker_script` 变化 -> 失效 E/F/H（分镜口播须与口播稿对齐）
4. `storyboard` 变化 -> 失效 F/H

失效必须记录：

- `state.completed` 删除对应阶段
- `manifest` 删除或标记过期相关条目
- `events.ndjson` 追加 `event=invalidate`

---

## 10. QC 协议（v1）

- 每阶段默认执行 `qa.gate`（**system hook**，不计入 A1 的“一个业务 Skill”限制）。
- 报告统一结构：
  - `stage`
  - `profile`
  - `passed`
  - `blocking_issues[]`
  - `warnings[]`
  - `metrics{}`
- `passed=false` 时：
  - 当前阶段不写入 `completed`
  - 写入 `state.errors[]`
  - 记录 `event=error` 并结束本轮

---

## 11. 红黄灯与恢复机制（v1）

### 11.1 红灯

- 红灯必须有 ID、原因、影响阶段 `affects_stage[]`。
- 命中红灯时：
  - 若当前候选 Skill 在影响范围内 -> 本轮 blocked
  - 若不在影响范围内 -> 可继续执行不受影响的前序/并行准备任务

### 11.2 黄灯

- 执行侧可择优执行，但必须在异步沟通文档写“黄灯执行记录”。

### 11.3 自动恢复

- 每轮重读异步沟通文档。
- 当红灯状态改为 resolved：
  - 从 `async_blockers` 标记关闭或移除
  - 从 `pending_tasks` 恢复最早任务
  - 写 `event=done`（detail: blocker resolved, resumed）

---

## 12. 单轮执行清单（Agent 操作卡）

每轮必须按顺序完成：

1. 读取固定上下文（见 4.1）
2. 计算 gate（红灯/HITL/QC）
3. 选择 0/1 个 Skill
4. 执行 Skill（或进入等待）
5. 运行 `qa.gate` system hook（若本轮有产物）
6. 更新 state/manifest
7. 写 events
8. 输出本轮结果摘要

---

## 13. 与执行器关系

- 本协议是唯一执行权威。  
- 严格模式不使用脚本执行器，正式 run 仅依赖模型编排与 run 产物落盘。

---

## 14. 近期落地任务（文档层，不改运行脚本）

1. 将本协议关键段落同步到：
   - `skills/pipeline.run/SKILL.md`
   - `skills/orchestrator/SKILL.md`
   - `docs/规划设计方案.md`（5.x、6、11 节）
2. 为每个原子 Skill 按第 8 节补齐模板章节。
3. 在 `skills/_shared/schemas/` 增加：
   - `state.schema.json`
   - `manifest.schema.json`
   - `qc_report.schema.json`
   - `event.schema.json`
   - `summary_qc.schema.json`
4. 建立一份 `runs/<id>/logs/events.ndjson` 示例供回归检查。
5. 团队执行时使用 `docs/执行清单.md` 作为每轮 tick 操作卡。

---

## 15. 评审结论

在当前项目目标（模型驱动、持续迭代、低耦合）下，`A + A1` 是最稳态方案：  
模型保留决策自由度，协议提供执行边界，QC 提供门禁，Run Journal 提供记忆与可恢复性。
