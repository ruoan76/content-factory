# 口播稿质量提升 — 技术方案

**版本**：v0.2  
**状态**：**核心阶段已落地**（P0–P2）；后续仅做小迭代（阈值微调、Cursor 路径 refine 等）  
**范围**：G 阶段生成、审美门禁、配置与迭代闭环；不涉及替换 TTS/渲染引擎。

### 当前落地清单（维护时可对照）

| 能力 | 入口 |
|------|------|
| 互联网审美 profile | `defaults.yaml` → `qa.speaker_aesthetic_profile: web_native`；`qa_speaker_content --profile web_native` |
| 项目关键词 | `speaker_script.project_keywords` → `qa_gate` → `--project-keywords` |
| 生成提示（关键词 + rubric 摘要） | `generate_speaker_script._build_prompt` + Cursor CLI 附加约束 |
| 生成后自检 / 润色 1 轮 | `generate_speaker_script.py --self-check` / `--refine`（OpenAI 兼容）；`qc/speaker_generate_self_check.json` |
| 全局模板套话扩展 | `config/qa/shared_opening_bans.yaml` → `opening_bans_yaml.load_extra_repeated_phrases` |
| 报告可观测性 | `metrics.shared_opening_bans_extra_count`、`repeated_phrase_rule_count`（口播）；`expression_diversity` 同理 |

---

## 1. 背景与目标

### 1.1 问题

- 口播稿是 **E/F 的真源上游**：质量直接影响听感、证据密度、与分镜一致性。
- 当前 **生成提示**（`generate_speaker_script._build_prompt`）偏「格式 + 字数」，与 **审美规约**（`docs/qa/speaker_aesthetic_rubric.md`）未显式对齐，易出现「门禁能过但需多轮人工改」或「模板腔、证据薄」。
- **`qa_speaker_content.py`** 的 `project-keywords` 需在命令行传入，`qa_gate` 侧若未与 run 绑定，特异性维度对新人不友好。
- **证据启发式曾把 `https://` 当锚点**：易诱发「口播念网址」以满足 evidence 比例；已改为 **口播友好型 oral 锚点**（传世本、整理本、帛书、考古等）计入 evidence，并对正文中的 `http(s)://` **告警**（见 `tools/content/qa_speaker_content.py`）。
- **内部流程词曾误入口播**：如「启动卡」；已在 `config/qa/shared_opening_bans.yaml` 配置 `internal_process_leak_substrings`，由 `qa_speaker_content` 对 **口播正文** 命中项告警，并在 `generate_speaker_script` 提示中禁止。

### 1.2 目标（可验收）

| ID | 目标 | 验收 |
|----|------|------|
| G1 | 生成阶段显式约束 rubric 中的结构/多样性/证据/行动 | 同文章输入下，首稿 `total_score` 较现状基线 **+5 分**（或 blocking 减少 30%），在样本 run 上 A/B |
| G2 | run 级 **project_keywords** 无需手抄命令行 | `run.yaml` 声明后，`qa_gate` G/E 自动传入 `qa_speaker_content` |
| G3 | 定稿迭代有 **固定闭环**：生成 → 门禁报告 → 可选自动二次润色 | 文档化命令；可选 `--refine-on-fail` 单入口 |
| G4 | 与现有 **防错清单** 兼容 | 口播大改后仍强制 `link-mlx → concat → sync_durations`（见 `content-production-safe-execution.md`） |
| G5 | **互联网口播审美默认化** | `qa.speaker_aesthetic_profile: web_native` + `qa_speaker_content` 钩子/口语/公文套话规则 + 生成提示对齐（已实现 v0，见 `docs/qa/speaker_aesthetic_rubric.md` §〇） |

### 1.3 非目标

- 不引入强制在线 LLM judge（成本高、延迟大）作为默认门禁。
- 不改变 `speaker_script.md` 解析结构与 TTS 分段契约。

---

## 2. 现状架构（简图）

```mermaid
flowchart LR
  A[article_release.md] --> G_gen[generate_speaker_script.py]
  G_gen --> SS[speaker_script.md]
  SS --> QG[qa_gate G]
  QG --> QSC[qa_speaker_content G]
  SS --> Sync[sync_from_speaker_script]
  Sync --> SB[storyboard.json]
  SB --> E[qa_gate E]
  E --> QSC2[qa_speaker_content E]
  E --> CF[qa.content_flow]
```

**真源**：口播 = `decks/speaker_script.md`；审美硬规则与打分 = `tools/content/qa_speaker_content.py` + `qc/*_speaker_content_report.json`。

---

## 3. 方案总览

采用 **「配置化提示增强 + 门禁参数下沉 + 可选单轮润色」** 三层，分阶段交付。

| 阶段 | 内容 | 风险 |
|------|------|------|
| **P0** | `run.yaml` / `defaults.yaml` 扩展 `speaker_script.project_keywords` + `speaker_script.prompt.rubric_injection`；生成 prompt 注入 rubric 摘要与关键词；`qa_gate` 传 `--project-keywords` | **已落地**（2026-05） |
| **P1** | 生成后 `qa.speaker_content` 自检 + 可选 **润色 1 轮**（`--self-check` / `--refine`，仅 `openai_compatible`） | **已落地**（`generate_speaker_script.py`；报告 `qc/speaker_generate_self_check.json`） |
| **P2** | **共享 YAML**：`config/qa/shared_opening_bans.yaml` 的 `repeated_template_phrases` 并入 `qa_speaker_content` 与 `expression_diversity` | **已落地（v0）** |

---

## 4. P0：配置与提示对齐（详细设计）

### 4.1 配置 Schema（建议）

在现有 `config/defaults.yaml` → `speaker_script:` 下增加（可被 `runs/<id>/run.yaml` 覆盖）：

```yaml
speaker_script:
  # 现有：mobile_compact, llm_provider, ...
  project_keywords: []           # 字符串列表，逗号分隔亦可解析
  quality_profile: standard      # 与 qc_profile 对齐时可默认继承
  prompt:
    rubric_injection: true       # 是否在 system/user 中注入规约摘要
    max_chars_per_scene: 220
    min_chars_per_scene: 100
    banned_openings: []            # 可选：额外禁止的开头句式（合并进 prompt）
```

**语义**：

- `project_keywords`：写入生成 user 提示（「文中须自然出现以下专有名词…」），并作为 `qa_speaker_content --project-keywords` 的默认来源。
- `prompt.rubric_injection`：为 true 时，将 `speaker_aesthetic_rubric.md` 中 **§一维度 + §二硬规则标题行** 压缩为一段 bullet 注入 system（避免全文过长 token）。

### 4.2 `generate_speaker_script.py` 改动要点

1. `_merge_speaker_config` 已存在：扩展读取 `project_keywords`、`prompt.*`。
2. 新增 `_build_rubric_snippet()`：从固定内嵌常量或读取 `docs/qa/speaker_aesthetic_rubric.md` 前 40 行（失败则内嵌 fallback），保证离线可运行。
3. `_build_prompt` 增加参数：`keywords: list[str]`, `rubric_snippet: str`。
   - System 增补：多样性、证据、行动、禁模板套话等 **3～6 条硬约束**（与 `REPEATED_PHRASES` / rubric 一致）。
   - User 增补：`须在口播中自然覆盖关键词：{keywords}`；每段 **主张→证据→一句可执行或迁移提示**。
4. 保持输出 schema 不变（`## SXX:` + `**口播正文**`）。

### 4.3 `qa_gate.py` / `run_speaker_content_check` 改动要点

- 解析 `run_dir/run.yaml` → `speaker_script.project_keywords`（或顶层 `project_keywords` 若希望更短）。
- 调用 `qa_speaker_content.py` 时追加 `--project-keywords` 拼接字符串（与现 CLI 一致）。

### 4.4 验收（P0）

- 单元级：对 `demo_run` 或 fixture `speaker_script.md`，`qa_gate --stage G` 在有关键词配置时子进程参数含 keywords。
- 人工：任选 1 个历史 run，对比「旧 prompt / 新 prompt」各生成一次，保存 `qc/G_speaker_content_report.json` 对比 `total_score` 与 `blocking_issues`。

---

## 5. P1：可选失败自动润色（详细设计）

### 5.1 触发条件

- `generate_speaker_script.py` 新增 `--self-check`：生成写盘后调用本地 `qa_speaker_content`（subprocess 或 import 函数）。
- 若 `blocking_issues` 非空且 `--refine`：构造 **润色 prompt**：仅包含未通过场景的原文 + blocking 列表 +「保留 SXX 结构与口播正文标记」。

### 5.2 约束

- 默认 **关闭**；`run.yaml` 或 CLI 显式打开。
- **最多 1 次** refine，避免无限循环与费用膨胀。
- 润色后仍须 **完整跑 G 门禁**（不信任模型自评）。

### 5.3 验收（P1）

- 在刻意模板化的输入上，refine 后 blocking 减少；不引入格式解析失败（`parse_speaker_script` 仍通过）。

---

## 6. P2：与「表达多样性」路线协同

- **现状**：**E-QC-01**（`expression_diversity`）与 **口播审美**（`qa_speaker_content`）各自保留 **代码内置** 短语表；**额外** 禁用语统一写在 **`config/qa/shared_opening_bans.yaml`** → `repeated_template_phrases`，由 `tools/storyboard/opening_bans_yaml.py` 加载，在 **`REPEATED_PHRASES`** 与 **`_FORBIDDEN_SUBSTRINGS`** 中 **合并**（去重，不替换内置）。
- 内置列表仍可能不完全一致；需要完全同源时再考虑把内置迁入 YAML 单源。

---

## 7. 观测与回归

- **指标**：`qc/G_speaker_content_report.json` 的 `total_score`、各子分、`blocking_issues` 计数；可选记录到 `manifest.json` 或 `delivery_summary.md` 一行。
- **回归**：现有 `verify_f_state_alignment` 不涉及口播；不强制新增。可选增加 `tools/run/verify_speaker_qc_reports.py` 检查 G/E 报告存在且 `passed`（低优先级）。

---

## 8. 风险与缓解

| 风险 | 缓解 |
|------|------|
| Prompt 变长导致超时/超 token | rubric 只注入摘要；keywords 限制 12 个以内 |
| 生成更「满」导致单段超时 TTS | 保留 `max_chars_per_scene`；与 `chunk_max_chars` 联动文档说明 |
| strict 阈值与生成风格冲突 | `quality_profile` 与 `qc_profile` 一致；strict run 使用更强 system 禁则 |

---

## 9. 实施顺序建议

1. **P0 配置 + prompt 注入 + qa_gate 传 keywords**（1～2 个 PR）。
2. 样本 run **A/B 记录**进 `docs/archive/` 或 run 内 `notes/`（非强制）。
3. **P1 refine** 单独 PR，默认关。
4. **P2**（可选）：共享禁用短语 YAML，或保持双轨人工对齐。

---

## 10. 参考路径

- 审美规约：`docs/qa/speaker_aesthetic_rubric.md`
- 自审清单：`config/templates/speaker_self_review_checklist.md`
- 门禁实现：`tools/content/qa_speaker_content.py`、`tools/qa_gate.py`
- 生成实现：`tools/video/generate_speaker_script.py`（`_build_prompt`）
- 防错执行：`docs/workflows/content-production-safe-execution.md`
