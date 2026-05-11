# Skill: `pipeline.run`

**角色**：纯模型状态机入口（A + A1）。  
**原则**：每轮 tick 最多执行一个业务原子 Skill；`qa.gate` 作为 system hook。

## 必读

1. [../../三万的写作项目.md](../../三万的写作项目.md)  
2. [../../docs/异步沟通.md](../../docs/异步沟通.md) 与 `runs/<id>/异步沟通.md`（若存在）  
3. [../orchestrator/SKILL.md](../orchestrator/SKILL.md)  
4. [../../docs/superpowers/specs/2026-04-07-skill-orchestration-design.md](../../docs/superpowers/specs/2026-04-07-skill-orchestration-design.md)  
5. `runs/<id>/run.yaml`、`runs/<id>/state.json`、`runs/<id>/manifest.json`

## Tick 协议（固定）

1. 按固定读取顺序载入上下文（门禁解释以 `三万的写作项目.md` 为准）。  
2. 按固定仲裁顺序判定；红/黄灯与门禁优先级解释以 `三万的写作项目.md` 为唯一真源。  
3. 选择 0/1 个业务 Skill 执行；无可执行项则进入 `blocked/waiting`。  
4. 若有产物，执行 `qa.gate` system hook。  
5. 更新 `state.json` / `manifest.json` / `logs/events.ndjson` 并结束本轮。

## Run 初始化（强制）

若本轮是新建 run 或首次落盘，先执行：

```bash
python tools/run/ensure_run_layout.py --run-dir runs/<id> --qc
# 数据报告解读向可先写好 run.yaml 的 product_run_profile 后再执行同一命令，或显式加 --data-report
```

要求：
- 该步骤必须在读取 `runs/<id>/异步沟通.md` 与阶段推进前完成。  
- 未执行时，不得进入 A 阶段。  
- 该命令会补齐标准目录并自动创建 run 级 `异步沟通.md`（若缺失）。
- 启动阶段推进入口默认使用单入口：`python tools/run/startup_gate.py --run-dir runs/<id> --user-token "<用户回复>"`。  
- 分步调试链路与字段语义说明不在此重复定义，以 `三万的写作项目.md` 为准。

## D 阶段执行补充（素材与 schema 强约束）

当本轮执行 D 阶段（`deck.assets` / `deck.render` / `qa.deck`）时，必须执行：

1. 对 `decks/slides.json` 做 `deck.schema.json` 校验。  
2. 若存在 `decks/deck_ir.json`，做 `deck_ir.schema.json` 校验。  
3. 若存在 `assets/asset_manifest.json`，做 `asset_manifest.schema.json` 校验。  
4. 任一校验失败：
   - 本轮标记 `last_tick_result=failed`
   - 写 `event=qc_fail`（类型 `artifact_unusable`）
   - 禁止推进 E/F。

## 执行模式（严格）

固定读取 `run.yaml.executor_mode=model_only`：

- 仅按模型动作执行。  
- 不使用脚本执行器参与正式编排。

## 状态与并发约束

- `state.json` 必含 `state_version`；写回时必须 `+1`。  
- 若写回前检测到版本变化，放弃写入并重读后重算。  
- `pending_tasks[]` 必含 `task_id`、`status`、`retry_count`。  
- `last_tick_result` 允许：`success | no_op | partial_success | blocked | waiting | failed`。

## 下游失效规则

- `article_hash` 变化 -> 失效 D/G/E/F/H。  
- `deck_hash` 变化 -> 失效 G/E/F/H。  
- `speaker_script` 变化 -> 失效 E/F/H。  
- `storyboard` 变化 -> 失效 F/H。  
- 失效动作必须同时写入：`state.completed`、`manifest`、`events(event=invalidate)`。

## 说明

- 编排权威是本协议与 `orchestrator`；内容与阶段推进由模型驱动完成。
