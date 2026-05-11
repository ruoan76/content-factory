# 内容制作防错执行清单（可直接照跑）

适用场景：A→C→D→G→E→F→H 全链路内容生产。  
目标：减少“阶段通过但最终成片不一致”的问题，保证下次执行稳定可复现。

## 0) 整改回顾（问题 → 防线）

| 现象 | 常见根因 | 防线 |
|------|----------|------|
| 成片无解说 / 音色不对 | 占位或系统音频混入 F 阶段 | F 前看 `qc/F_report.json`：`audio_provider`、MLX 新鲜度；口播变更后必须 **link-mlx → concat → sync_durations** |
| `qa.content_flow` 报时长/镜头 | 口播已改但分镜/分段未重算 | 同上一行全链路；E 前禁止跳过 `sync_durations_from_segments` |
| TTS 仍念「要点」或列表、分镜 `voiceover` 里还带 `**要点**` | 改口播/改解析后未同步，或历史产物未刷新 | `parse_speaker_script` 遇整行 `**要点**` 即结束本段收集；改稿或改 `batch_generate.py` 解析后必须 **`sync_from_speaker_script.py --run-dir runs/<run_id>`**（默认同步分镜/备注/字幕；无分段音频时加 **`--no-captions`**），再按需 **TTS → link-mlx → concat → `sync_durations_from_segments`**（见 §3 G 后） |
| 页眉写「总时长约 180 秒」、成片却 300s+ | 正文远长于「每页规划秒」之和，`audio_master` 以真口播为准 | 页眉/节标题秒数标注为**规划**或省略硬编码总秒；对外时长以 **§4** 的 F_report / manifest 为单一事实来源 |
| 交付文档写旧时长 | 人工复制了上一版数字 | 复盘以 **`qc/F_report.json` → `metrics.duration_sec`** 与 **`video/video_manifest.json` → `outputs.pc`** 为准，再写 `delivery_summary.md` |
| `state.json` 与成片元数据不一致 | 旧逻辑下仅 `compose` 回写 `artifacts.F_video`，HyperFrames 路径曾漏写 | 现已在 `tools/video/render.py` 交付更新时同步 `F_video`；仍应用下方 **§5** 做抽检 |
| 口播像念 PDF、模板句多，但 F 仍「通过」 | **未跑或未通过 `qa_gate --stage G`** 就进入 TTS；F 只校验真源一致与音画可发布性 | **TTS 前必跑 G**（见 §7）；CI/shell 用 `tools/run/require_g_pass_before_tts.py` 与 `batch_generate` 串联；确认存在 **`qc/G_speaker_content_report.json`** 且 `passed=true` |

## 1) 执行前（必须）

- **已有 PPT/PDF 胶片、从摘录开跑**：可用 `python tools/run/bootstrap_pdf_interpretation_run.py --run-dir runs/<run_id> --pdf <导出.pdf>`（默认 **`--workflow extract`**）。脚本只写入 `raw/notes/pdf_*` 摘录、`inputs/source_deck.pdf`、`decks/deck.pdf`、A 门槛材料与 **C 占位稿**；**D/G/E 产物须按阶段手工或模型产出**，不得把「摘录脚本」当成已过门禁的正稿。栅格化命令 `tools/assets/render_deck_pages.py` 仅在 **D** 已落 `decks/slides.json` 后执行。需要一键 slides+口播+分镜占位时用 **`--workflow gated-full`**（非标准顺序，不替代 `qa_gate`）。
- 创建并初始化 run 目录：
  - `python tools/run/ensure_run_layout.py --run-dir runs/<run_id> --qc`
- 通过启动卡校验：
  - `python tools/run/startup_gate.py --run-dir runs/<run_id> --user-token "<用户口令>"`
- 确认参数已锁定（文章篇幅、视频时长、页数、证据强度、发布语气）。

## 2) 阶段执行最小顺序（推荐固定）

**主题 → 调研 → 撰稿** 三段的输入契约、清单与门禁细化见 **`docs/workflows/quality-gates-topic-research-article.md`**（与 A/C `qa_gate` 对齐）。

```bash
# A/C/D/G/E/F/H 最小安全顺序
python tools/qa_gate.py --run-dir runs/<run_id> --stage A
python tools/qa_gate.py --run-dir runs/<run_id> --stage C
python tools/qa_gate.py --run-dir runs/<run_id> --stage D
python tools/qa_gate.py --run-dir runs/<run_id> --stage G
python tools/qa_gate.py --run-dir runs/<run_id> --stage E
python tools/qa_gate.py --run-dir runs/<run_id> --stage F
python tools/qa_gate.py --run-dir runs/<run_id> --stage H
```

规则：任何一个 stage `passed=false`，不得跳过进入下游。

**硬规则（口播链路）**：在首次或任意一次修改 `decks/speaker_script.md` 之后，**必须先** `qa_gate --stage G` 通过，再执行 `tools/tts/batch_generate.py`（及后续 `link-mlx` / `concat`）。F 阶段**不会**替你补跑口播审美检查。TTS 前可选跑 **`python tools/run/check_speaker_script_slide_headers.py --run-dir runs/<run_id>`**（按 `run.yaml` 的 `target_pages` 检查 `## Snn` 是否每页恰好一节，避免重复小节标题导致解析段数与分镜错位）。若存在相邻重复小节（常见于 G-semantic 空壳标题 + 同号正文），可先 **`python tools/run/merge_duplicate_speaker_script_headers.py --run-dir runs/<run_id>`**（dry-run）再 **`--apply`** 合并。若节内含有 **`## slide_id:`** 导致解析段数少于页数，需 **`python tools/run/demote_slide_id_headings.py --run-dir runs/<run_id> --apply`**（将行首改为 **`> slide_id:`**，避免 `## ` 误切）。tobacco 一键脚本 **`run_g_sync_tts_tobacco.sh` / `run_tobacco_video_from_decks.sh`** 默认会先跑 `check_…`；应急可 **`SKIP_HEADER_CHECK=1`**（不推荐正式交付）。  
**默认行为**：`batch_generate.py` / `batch_generate_skill()` 会在合成前**自动**调用 `require_g_pass_before_tts`（再跑一遍 G，与手动前置串联效果一致）。仅测管道或应急时用 **`--skip-g-check`** 或环境变量 **`CONTENT_FACTORY_SKIP_G_BEFORE_TTS=1`**。

## 3) G→E→F 高频故障防错（本轮验证有效）

### G 阶段口播审美（互联网向默认）

- **从「摘录模板」升级为「逐页语义创作」**的通用规划见 **`docs/workflows/llm-slide-semantic-narration-plan.md`**（**文章轨 / 胶片轨双轨**并列；大模型观察 → 理解 → 口播；认知 × 审美、manifest、CLI、`qa_gate` 衔接）。
- 默认使用 `qa.speaker_aesthetic_profile: web_native`（见 `config/defaults.yaml`），对齐知识类口播：开篇钩子、口语在场、少公文腔；演示/骨架 run 可在 `run.yaml` 写 `qa.speaker_aesthetic_profile: standard`。**长句占比**在 `qa_speaker_content` 中**只告警、不单独阻断 G**；门禁仍看其他硬规则与综合分。
- 规约全文：`docs/qa/speaker_aesthetic_rubric.md`。
- **分层质量总方案**（文章 C → 口播生成 G → 定稿与可选审稿）：`docs/workflows/content-quality-layered-plan.md`。
- **项目关键词**：在 `run.yaml` / `defaults.yaml` 的 `speaker_script.project_keywords` 中列出主题词，供生成与 `qa_speaker_content` 特异性检查（见 `tools/qa_gate.resolve_project_keywords`）。
- **额外模板套话**：全局列表 `config/qa/shared_opening_bans.yaml` → `repeated_template_phrases`，与 E 阶段 `expression_diversity` 共用（见 `tools/storyboard/opening_bans_yaml.py`）。

### G 生成口播稿与可选本地自检

从文章生成 `decks/speaker_script.md`（真源）：

```bash
python tools/video/generate_speaker_script.py --run-dir runs/<run_id>
```

- 覆盖已存在文件时加 `--force`。
- **本地审美预检**（不替代 `qa_gate --stage G`，但可提前发现问题）：`--self-check` 写入 `qc/speaker_generate_self_check.json`；`--refine` 在自检失败且 `llm_provider=openai_compatible` 时最多润色 1 轮。详见 `tools/README.md` → `generate_speaker_script.py`。

### G-semantic（manifest 逐页 → 口播，再并入真源）

与「整篇 article 一次生成」并列：**逐页 manifest** 见 `skills/_shared/schemas/slide_llm_input_manifest.schema.json`，规划见 `docs/workflows/llm-slide-semantic-narration-plan.md`。**已实现范围 vs 后续 Phase2** 以该文档 **§1b** 为准（避免把规划全文当作已全部落地）。

1. `python tools/run/build_slide_manifest.py --run-dir runs/<run_id> [--track auto|article|deck]` → `qc/slide_llm_input_manifest.json`
2. `python tools/run/slide_llm_narrate.py --run-dir runs/<run_id> --llm ...`（或 `--no-llm` 拼草案）→ 默认 `qc/speaker_script_semantic_llm.md` / `qc/speaker_script_semantic_draft.md`；可加 **`--emit-slide-json`** 写每页 `qc/slide_semantic/Sxx.json`（确定性 grounding 预览）；断点续跑见 **`--resume` / `--force-resume`**。写 qc 稿前可用 **`--normalize-speaker-md`**（或与 narrate 解耦时单独跑 **`python tools/run/normalize_speaker_script_md.py --markdown <path> --apply`**）做 **`## slide_id:`** demote 与相邻重复 **`## Snn`** 合并，减少手工 merge/demote。
3. **并入 TTS/G 所认的真源**：将语义稿覆盖到 **`decks/speaker_script.md`**，或同一命令加 **`--install-to-decks`**（会先备份已有 `speaker_script.md` 为 `speaker_script.md.bak-semantic-<UTC>`）。`require_g_pass_before_tts.py` 与 **`qa_gate --stage G` 只检查 `decks/speaker_script.md`**，不会自动读 `qc/speaker_script_semantic_*.md`。不重跑模型、仅升格 qc 稿时，可用与 `slide_llm_narrate` 同构的备份命名手工 `cp`，或参考 run 内示例脚本 `runs/2026-05-07_tobacco-llm-exchange-pdf/scripts/install_semantic_qc_to_decks.sh`。
4. （可选）若已 **`--emit-slide-json`**：`python tools/run/qa_slide_semantic.py --run-dir runs/<run_id>` 抽检 `qc/slide_semantic/S*.json`（数字 grounding；`--strict-manifest`；`--bundle`；`--fail-on-degraded`；`--require-main-claim`）。**不替代** `qa_gate --stage G`。若希望在 **`qa_gate --stage G` 内自动串联**同一套校验，在 `run.yaml` / `defaults.yaml` 设 **`qa.slide_semantic_in_g: true`**（及可选 **`qa.slide_semantic_strict_manifest` / `qa.slide_semantic_fail_on_degraded` / `qa.slide_semantic_require_main_claim`**）；通过后 `state.json` 会带 **`G_semantic`**（`slide_semantic_last_ok_at`、manifest sha 等）。
5. 再跑 **`python tools/run/require_g_pass_before_tts.py --run-dir runs/<run_id>`**（或等价 `qa_gate --stage G`）→ `sync_from_speaker_script.py` → TTS（见上节硬规则）。

### G 后（口播稿更新后）

- **口播正文不要念完整 URL**：溯源用机构/文献/年份；链接放文稿或简介。生成时用 `generate_speaker_script.py` 的提示已约束；`qa_speaker_content` 会对正文中的 `http(s)://` 给出告警（`metrics.scenes_with_spoken_url`），人文学术可用「传世本、整理本、帛书」等 oral 锚点过证据比例，无需硬塞链接。
- **口播正文不要带内部流程词**：如「启动卡」「qa_gate」「异步沟通」等（清单见 `config/qa/shared_opening_bans.yaml` → `internal_process_leak_substrings`）。`qa_gate --stage G` 会告警 `internal_leak_preview`；定稿前把合规表述改成听众可懂的话，再进 TTS。

必须重跑（顺序固定，缺一不可）：

**执行下面命令前**：须已满足 **§2 / §7**——对当前 `decks/speaker_script.md` 已 **`python tools/qa_gate.py --run-dir runs/<run_id> --stage G` 通过**（或等价地先跑 `tools/run/require_g_pass_before_tts.py`），再 `sync` → TTS；勿直接复制本块跳过 G。

```bash
# 默认即刷新 storyboard.voiceover、slides.json speaker_notes、captions.srt（与 parse_speaker_script 一致）。
python tools/storyboard/sync_from_speaker_script.py --run-dir runs/<run_id>
python tools/tts/batch_generate.py --run-id <run_id>
python tools/audio/prepare_compose_audio.py --run-dir runs/<run_id> link-mlx
python tools/audio/prepare_compose_audio.py --run-dir runs/<run_id> concat
python tools/storyboard/sync_durations_from_segments.py --run-dir runs/<run_id>
```

不要只跑 `concat` 而跳过 `link-mlx`，否则可能继续使用旧分段音频。  
若仅改 `tools/tts/batch_generate.py` 的解析规则而未改口播汉字，仍须 **`sync_from_speaker_script.py --run-dir runs/<run_id>`**（全量同步），否则分镜/字幕里可能残留旧版「要点」正文。

- **声线预设（克隆）**：`run.yaml` → **`tts.voice_preset`**（注册表 **`config/voice_presets.yaml`**，说明见 **`assets/voices/presets/README.md`**）。若同时写 **`tts.reference_audio`** 与 **`reference_transcript`**，**显式路径优先**于 `voice_preset`。勿与 **`tts.voice`**（CustomVoice 预设）混用。

### E 前（内容流一致性）

- **`qa.storyboard`**：`timing_mode: audio_master` 时，单景 `duration_sec` 可长于口播规划用的参考值（例如 >60s），以 **`sync_durations_from_segments` 实测**为准，仅 **告警** 不因此阻断 E；`fixed_slide` 等仍保留单景上沿硬校验。
- **`qa.content_flow`**：默认有 issue 会阻断 E；长胶片解读可在 `run.yaml` 设 **`qa.content_flow_gate: warn`**（仍输出报告，`passed` 为 true，便于先走通 TTS→成片再迭代口播/分镜）。
- 先跑 `qa_gate --stage E` 看 `qa.content_flow`。
- 若报镜头建议（如 `建议：pan/static`），优先按建议修正 `storyboard.json` 再复检。
- 若报时长问题，先确认是否已完成 `link-mlx + sync_durations_from_segments`。

### F 前（口播真源一致）

`compose.py` 成片后曾会再调 `qa_gate --stage F` 写 `F_report`，会与外层 **`qa_gate --stage F` → `render.py` → `compose`** 形成**递归嵌套**；现已在 `render` 调 `compose` 时设 **`CONTENT_FACTORY_SKIP_NESTED_F_GATE`**，嵌套时改走 `quick_video_qc`，**完整 F 质检仍由外层 `qa_gate` 在 `render` 返回后跑 `qa_video.py`**。

`qa_gate --stage F`（及含 F 的 `ALL`）会先执行 **`qa.narration_foundation`**，报告见 `qc/F_narration_foundation_report.json`：比对 `parse_speaker_script(decks/speaker_script.md)` 与 `storyboards/storyboard.json` 各景 `voiceover`（按 `slide_ref` 尾号对齐页码），并检查 `video/captions.srt` **字幕条数**是否等于分镜场景数。**未通过时不启动 `render.py`**，避免长渲染后发现念稿与字幕分叉。修复路径：先 `sync_from_speaker_script.py`，再按需重跑 TTS → `link-mlx` → `concat` → `sync_durations_from_segments` → 再 `sync`（含字幕）。`run_id` 为 `demo_*` / `example_*` 或含 `sample` 时仅 **warnings** 不阻断。临时跳过可在 `run.yaml` 设 `qa.narration_foundation_check: false`（不推荐）。

**HyperFrames / Node（macOS Homebrew）**：`tools/video/hyperframes/render_hyperframes.sh` 要求 **Node ≥ 24**，并优先使用 `/opt/homebrew/opt/node@24/bin/node`（或 `CONTENT_FACTORY_NODE` / `HF_NODE` 指向的 `node`），避免旧 `node@22` 与新版 `simdjson` dylib 不一致导致 `dyld: Library not loaded: libsimdjson.31.dylib`。

### F 前（音频来源真伪）

确认 `qc/F_report.json` 中至少满足：

- `audio_provider` 在允许集合中（默认模型来源）。
- `mlx_audio_segment_count > 0`
- `newest_mlx_audio_mtime_epoch >= speaker_script_mtime_epoch`

## 4) 发布前最终放行标准（硬门）

- `qc/E_report.json`：`passed=true`
- `qc/F_report.json`：`passed=true` 且 `publishable=true`
- `qc/H_report.json`：`passed=true`
- `qc/G_speaker_content_report.json`：`passed=true`（建议 score >= 75）
- `video/video_manifest.json` 中 `audio_provider` 与 `audio_pipeline` 存在

**时长与体积的单一事实来源（写对外文档前必看）**：

1. `qc/F_report.json` → `metrics.duration_sec` / `metrics.pc_duration_sec`
2. `video/video_manifest.json` → `outputs.pc.duration_sec` / `size_mb`  
   二者应一致或极接近；若与 `state.json` 不一致，以 1、2 为准更新交付文档，并跑 §5 校验。

## 5) 状态一致性抽检（F/H 通过后，约 30 秒）

确认 `state.json` 中 `artifacts.F_video`（或 `artifacts.F`）与 `video_manifest` 的 `outputs.pc` 对齐，避免回归脚本或索引读到旧时长/旧体积：

```bash
python tools/run/verify_f_state_alignment.py --run-dir runs/<run_id>
```

- 退出码 `0`：对齐。
- 退出码非 `0`：若成片与 `F_report` 已正确，多为历史 `state` 遗留；可对照 manifest 手工修正 `artifacts.F_video`，或重新执行一次 **通过的** `qa_gate --stage F`（会触发渲染交付回写）。**不要**在未查清前用错误 `state` 做发布决策。

## 6) 复盘落盘（每轮结束 3 分钟）

至少更新以下文件：

- `runs/<run_id>/delivery_summary.md`（时长、门禁结果、风险等级；数字来自 §4 真源）
- `runs/<run_id>/publish_unified_brief.md`（对外统一口径）

并核对是否还存在旧时长、旧评分、旧门禁结果等过时描述。

## 7) 口播质检闭环与自我完善（检测 → 修复 → 复检 → 沉淀）

目标：避免「只有事后 `speaker_script_review.md` 才发现问题、但已烧完 TTS」；把 **G** 变成 TTS 前的硬顶，并把每轮失败变成可复用的流程资产。

### 7.1 检测（必须落盘）

1. **全量 G**：`python tools/qa_gate.py --run-dir runs/<run_id> --stage G`  
   - 产物至少含 **`qc/G_speaker_content_report.json`**（`qa.speaker_content`）、**`qc/G_integrity_report.json`**、格式检查 `qa.speaker_script`。  
2. **TTS 前一键拦断**（与默认 `batch_generate` 二选一即可；默认已内置 G，下列显式串联用于「只看 G、不烧 TTS」或 Makefile 分步）：

```bash
python tools/run/require_g_pass_before_tts.py --run-dir runs/<run_id> \\
  && python tools/tts/batch_generate.py --run-id <run_id>
# 或：python tools/run/require_g_pass_before_tts.py --run-id <run_id> && ...
# 直接 python tools/tts/batch_generate.py 也会先跑 G；若已手动跑过 G，第二次仅为重复校验（qa_gate 会重写报告）。
```

3. **可选预检**（不替代 G）：`generate_speaker_script.py --self-check` / `--refine` 见 §3。

### 7.2 诊断（读报告，不要猜）

- **`qc/G_speaker_content_report.json`**：`blocking_issues`、`warnings`、`metrics`（模板开场、长句、证据等）。  
- 若需对外可读摘要：可另跑 `tools/content/qa_speaker_content.py` 将 `--report` 指到 `qc/speaker_script_review_pass_metrics.json`，并维护人工结论 `qc/speaker_script_review.md`（**人工件不替代** G 的 `passed` 字段）。

### 7.3 修复（改稿 → 同步 → 再检）

1. **改真源**：手工编辑 `decks/speaker_script.md`，或 `python tools/video/generate_speaker_script.py --run-dir runs/<run_id> [--force] [--refine]`（见 `tools/README.md`）。  
2. **再跑 G**：通过前**禁止** TTS。  
3. **G 通过后再**：`sync_from_speaker_script.py` → `batch_generate` → `link-mlx` → `concat` → `sync_durations_from_segments`（与 §3 一致）。

### 7.4 沉淀（自我完善，每轮 2～5 分钟）

任选其一或组合，避免重复踩坑：

| 动作 | 说明 |
|------|------|
| **Run 内** | 在 `runs/<id>/异步沟通.md`「执行侧备注」记一条：本轮 G 失败原因、改了哪类句式、复检结果。 |
| **规则层** | 若某类套话在多项目重复出现，考虑追加 `config/qa/shared_opening_bans.yaml` → `repeated_template_phrases`（与 E/G 共用）。 |
| **项目层** | 在 `run.yaml` 的 `speaker_script.project_keywords` 补关键词，提高 `qa_speaker_content` 特异性检查信号。 |
| **复盘文档** | `delivery_summary.md` 中写明「G 通过版本」与主要 metrics，避免交付描述与 `G_speaker_content_report.json` 脱节。 |

**退出码约定**：`qa_gate` / `require_g_pass_before_tts.py` 在 G 未通过时返回 **1**，便于 CI 与 shell `&&` 链自动停止。
