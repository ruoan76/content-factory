# runs 目录说明

- 每次端到端执行为一个子目录：`runs/<YYYY-MM-DD>_<run_id>/`。  
- 内含 `run.yaml`、`state.json`、`manifest.json`、各阶段产物；详见 [docs/规划设计方案.md](../docs/规划设计方案.md) 第 4～5 节。  
- **`runs/demo_run/`**（**通用契约骨架**）：中性占位文案，用于跑通字段与工具；**不是**业务交付目录。说明见 [demo_run/README.md](demo_run/README.md)。正式「内容工厂」教学成片见 `runs/2026-04-10_content-factory-teaching-pc/`。  
- 参考样板见 `runs/examples/model-first-sample/`（含 `decks/slides.json`、`storyboards/storyboard.json`、`state.json`、`manifest.json`、`logs/events.ndjson`）。  
- **新建 run**：复制样板后执行 `python tools/run/ensure_run_layout.py --run-dir runs/<run_id> --qc`，保证含 `storyboards/` 等目录；**G 阶段**先落 `decks/speaker_script.md`（口播真源），**E 阶段**再写 `storyboards/storyboard.json`（见 `skills/orchestrator/SKILL.md`、`skills/video.script/SKILL.md`）。历史 run 的确认卡若仍为旧顺序字符串，以编排文档为准。  
- **PPT/Keynote → PDF 逐页解说**：`python tools/run/bootstrap_pdf_interpretation_run.py --run-dir runs/<id> --pdf <导出.pdf>`（默认 **`--workflow extract`**：只落摘录 + A/C 占位，**不**预写 `slides.json` / `speaker_script` / `storyboard`；须再按 **`docs/workflows/content-production-safe-execution.md`** 跑 **A→C→D→G→E→F→H**）。一键骨架用 **`--workflow gated-full`**（跳阶段，仅供工具链演练）。`render_deck_pages.py` 须在 **D** 已有 `decks/slides.json` 之后执行。  
- **外部选题资料统一放 `raw/`**，建议子目录：  
  - `raw/sources/`：原始抓取结果（JSON/CSV/NDJSON）  
  - `raw/snapshots/`：网页快照或截图  
  - `raw/notes/`：人工补充笔记  
  - `raw/source_index.json`：来源索引（URL、抓取时间、许可/备注）
- **勿**将密钥、`secrets/`、含隐私的抓取原文提交到版本库；已列入根目录 `.gitignore` 的除外。  
- 可选：`runs/<id>/异步沟通.md` 覆盖全局 [docs/异步沟通.md](../docs/异步沟通.md) 中与本 run 冲突的条目（须写明覆盖关系）。

---

## 新建 run 检查表（一页纸）

对应完善方案 **RUN-01**（见 [docs/内容工厂完善方案-复利驱动.md](../docs/内容工厂完善方案-复利驱动.md) §4.1）。

1. [ ] 目录名与 `run.yaml` 中 `run_id` 一致（或与团队约定一致）。  
2. [ ] 执行 `python tools/run/ensure_run_layout.py --run-dir runs/<run_id> --qc`。  
3. [ ] `run.yaml` 中 `target_pages`、`target_video_length_sec` 与 `decks/slides.json`、`storyboards/storyboard.json` 页数/总时长一致（或明确为占位待填）。  
4. [ ] `decks/slides.json` 与 `storyboards/storyboard.json` 根字段 **`deck_hash`** 相同。  
5. [ ] 每个分镜 `slide_ref` 在 `slides.json` 的 `slide_id` 中可解析。  
6. [ ] `voiceover` 与 `caption_lines` 拼接一致（可用 `qa_storyboard` 校验）。  
7. [ ] 首次合成前：`.venv/bin/python tools/storyboard/qa_storyboard.py --run-dir runs/<run_id>` 通过或可接受 warn。  
8. [ ] **TTS 前**：`speaker_script.md` 定稿或修改后须 **G 通过**（`qc/G_speaker_content_report.json` 为 `passed=true`）。``python tools/tts/batch_generate.py`` **默认会先跑 G**；亦可显式 ``require_g_pass_before_tts.py`` 再 batch。应急跳过：``--skip-g-check`` 或 ``CONTENT_FACTORY_SKIP_G_BEFORE_TTS=1``（见 `docs/workflows/content-production-safe-execution.md` §7）。  
9. [ ] （可选）全链路门禁：`.venv/bin/python tools/qa_gate.py --run-dir runs/<run_id> --stage E`。  
10. [ ] C 阶段启用双版本：`articles/article_release.md`（对外交付）+ `articles/article_working.md`（内部底稿）；`article.json.body_md` 仅绑定 release（迁移期可回退 `article.md`）。  
11. [ ] 启动前完成「启动确认卡」并补齐最小字段：`当前阶段`、`下一阶段触发口令`、`红灯阻塞阶段`（见 `三万的写作项目.md`）。  
12. [ ] 每次推进前先读 `docs/异步沟通.md`（及 run 级覆盖）；红灯未解除时不推进，非标准表达（如“同意/继续”）先进入待确认态。  
13. [ ] 若发生越级推进或跳过门控，在 `docs/异步沟通.md` 的「流程违规日志」追加记录并按规则回滚到最近已确认阶段；**G 未过即 TTS** 的，补跑门禁并记录根因（§7 沉淀）。
