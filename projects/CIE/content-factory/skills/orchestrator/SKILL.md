# Orchestrator（编排说明）

本文件与 [docs/规划设计方案.md](../../docs/规划设计方案.md) 第 3、5、6、11 节配合使用；**不替代**各原子 Skill 的细节。
流程门禁、阶段偏序与恢复规则以 [../../三万的写作项目.md](../../三万的写作项目.md) 为唯一真源；本文件仅补充编排实现要点，不重复定义门禁语义。
补充调研沉淀见 [../_shared/github_research.md](../_shared/github_research.md)。

## 启动触发

- 当用户明确提出「**三万的写作项目**」时，视为启动指令。  
- 启动后先读取 [../../三万的写作项目.md](../../三万的写作项目.md)；该文件是主驱动文件。  
- 执行范式：**模型驱动**（严格模式），不使用脚本执行器作为唯一手段。  
- **C 前 last30days（已采纳）**：进入 `article.draft` 之前，允许按 [docs/规划设计方案.md](../../docs/规划设计方案.md) **§0.1** 执行 **至多一次** `last30days` 调研，仍属可选 `article.research`，落盘 `runs/<run_id>/raw/notes/`；费用/密钥遵守 [异步沟通.md](../../docs/异步沟通.md)。

## 每次推进前的固定顺序（引用主驱动，不重复定义）

1. 读取 **`docs/异步沟通.md`**（路径可由 `run.yaml` 的 `async_comms_global` 覆盖）。  
2. 若存在 **`runs/<run_id>/异步沟通.md`**，再读取之；run 级与全局冲突时，以 run 级明示的覆盖说明为准。  
3. **红灯 / 黄灯判定**（见 [异步沟通.md](../../docs/异步沟通.md)「决策灯号」）：  
   - **红灯**：将条目写入 `state.json.async_blockers[]`，并标注 `affects_stage`。只暂停受影响阶段及其下游；不受影响步骤继续执行。  
   - **黄灯**：在约束内择优，执行后在本轮「黄灯执行记录」追加一行（ID、备选、选定、理由）。  
4. 读取 **`runs/<run_id>/run.yaml`** 与 **`state.json`**，检查 `force_from`、依赖与 QC 要求。  
4a. **人类反馈（FB-01）**：若存在 **`runs/<run_id>/qc/human_feedback.json`**，在本轮改写主题、口播、分镜或重跑 E 之前阅读 **`entries` 末尾 1～3 条**（按 `recorded_at` 时间倒序），将可执行意见并入本轮约束（不可覆盖红灯）。
- **主题筛选**：参考历史评分高的主题类型和 `score_explanation`
- **口播优化**：避免重复提到的问题（如卡顿、重复句式）
- **配图风格**：复用成功的摄影提示词结构（如 `photography_prompt` 中的光圈/灯光/构图描述）
- **新增反馈**：`python tools/feedback/append_human_feedback.py --run-dir runs/<run_id> --stage F --rating 4 --comment "..."`；模板见 `config/templates/human_feedback.example.json`
- **详见**: [BEST_PRACTICES.md](../BEST_PRACTICES.md#-人类反馈闭环规范)

4b. **跨 Run 知识（改进点 7）**：若存在 **`memory/run_index.json`**，在以下场景自动引用：
- **主题筛选（B 阶段）**：检索相似主题的历史 run，参考其 `score_explanation` 和评分
- **文章撰写（C 阶段）**：在"延伸阅读"段落引用高评分相关 run
- **配图生成（D 阶段）**：复用高评分 run 的 `photography_workflow` 和 `photography_style`
- **工具**：`python tools/knowledge/update_run_index.py --run-dir runs/<run_id>`（run 完成后执行）
- **详见**: [tools/knowledge/README.md](../tools/knowledge/README.md)  
4b. **Run 目录骨架**：首次在某一 run 落盘或从样板复制后，若尚未存在标准子目录，先执行 `python tools/run/ensure_run_layout.py --run-dir runs/<run_id> --qc`，确保含 `storyboards/`、`decks/`、`video/`、`qc/`、`assets/data_report/charts/` 等；解读向可在 `run.yaml` 写好 `product_run_profile: data_report_interpretation` 后由同一命令占位 `asset_manifest.json`，或显式加 `--data-report`。  
5. 阶段偏序与阻塞恢复按主驱动执行（`A->B->C->D->G->E->F->H`）。  
6. 每轮仅执行一个**业务 Skill**（A1）；`qa.gate` 作为 system hook，不计入业务 Skill 数。  
   - 严格模式：固定 `executor_mode=model_only`，仅模型推进。  
7. 执行后写日志、更新 `manifest` 与 `state`（含 `state_version+1`）。  
8. 每轮开头重读异步沟通文档：若相关红灯已回复，自动从最早受影响阶段恢复执行。

## HITL、异步沟通与决策灯号

- **HITL**：即时卡点（如 `waiting_hitl`）。  
- **异步沟通文档**：非实时留言与偏好；执行前必须合并进上下文。  
- **红灯**：人类决策（费用 / 架构 / 大范围）；执行侧不得擅自付费或改架构。  
- **黄灯**：执行侧择优并留痕，不得覆盖红灯规则。
- **自动恢复**：异步文档回复后，执行侧自动恢复此前被红灯阻塞的阶段，无需重复人工触发同一 run。
- **并发保护**：若发现 `state_version` 在本轮内被其他执行者更新，当前轮放弃提交并重算，不覆盖他人结果。

## 回归测试（改进点 8）

**目的**: 修改 `skills/` 后验证全流程是否正常，不 fear breaking changes。

**执行方式**:
1. 运行回归工具（调试用途，非执行器）：
   ```bash
   python tools/regression_check.py examples/model-first-sample
   ```
2. 检查报告：
   - `runs/<id>/qc/regression_report.json`
   - `passed: true/false`
   - 失败时查看 `failed_checks` 列表

**注意**:
- 回归工具**不进入正式编排流程**
- 仅辅助验证，不修改 `state.json` / `manifest.json`
- 建议在修改 `skills/` 后、启动新 run 前执行
