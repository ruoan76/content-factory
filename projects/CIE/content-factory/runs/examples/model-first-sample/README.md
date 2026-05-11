# Run 样板（Model-First）

本目录提供 A + A1 协议下的**可跑通结构样板**，供团队新建 run 时复制参考：

- `run.yaml`：本 run 的目标与执行参数（含 `render.*`）  
- `state.json`：状态机当前快照（含 `state_version`、阻塞队列、last_tick_result）  
- `manifest.json`：产物哈希与工具链记录（路径字段可按你实际 run 改写）  
- `logs/events.ndjson`：逐轮事件日志（单行 JSON）  
- `decks/slides.json`：**12 页** IR 样例（含 `deck_hash`、视觉契约字段），与 `run.yaml.target_pages` 对齐  
- `decks/speaker_script.md`：**G 阶段**口播真源，**S01–S12** 格式样例（分镜 `voiceover` 应与之对齐）  
- `storyboards/storyboard.json`：**E 阶段分镜**样例（`slide_ref` 对齐 `slides.json`，总时长 180s）  
- `decks/render_report.json`：D 阶段渲染报告样例（引擎、版本、耗时、输出）

使用建议：

1. 复制本目录到新的 `runs/<run_id>/`。  
2. **先跑目录骨架**（避免漏 `storyboards/` 等）：  
   `python tools/run/ensure_run_layout.py --run-dir runs/<run_id> --qc`  
3. 根据实际 `run.yaml`、阶段产物路径与哈希更新 `manifest.json` / `state.json` 等字段。  
4. 每轮执行后先写 `events`，再落 `state/manifest`。  
5. 替换 `slides.json` / `storyboard.json` / `speaker_script.md` 时，务必重算 **`deck_hash`** 并保持 **分镜与 slides 一致**。
