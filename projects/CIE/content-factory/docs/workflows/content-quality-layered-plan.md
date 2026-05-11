# 分层内容质量方案（文章 → 口播生成 → 定稿）

**版本**：v1.1（与 `quality-gates-topic-research-article.md` v1.1 对齐：B→A→C 流程图、§5.3a 认知/审稿主编排、Schema 引用）  
**目标**：在 **内涵（认知/ grounding）** 与 **审美（听感/传播）** 两条轴上提升整体文稿质量；与 **`qa_speaker_content` 规则门**、**G-semantic 规划**、**现有 `qa_gate` 阶段** 显式对齐，避免「只有一个总分」冒充全面质量。

**关联文档**：

- 执行顺序与硬规则：`docs/workflows/content-production-safe-execution.md`
- G-semantic 四段式与双轨：`docs/workflows/llm-slide-semantic-narration-plan.md`
- 口播审美规约：`docs/qa/speaker_aesthetic_rubric.md`
- **B→A→C 环节细化**（主题、调研、撰稿门禁与清单）：`docs/workflows/quality-gates-topic-research-article.md`
- **审稿 JSON Schema**：`skills/_shared/schemas/llm_article_review_report.schema.json`

---

## 1. 问题陈述

| 痛点 | 根因（归纳） |
|------|--------------|
| 口播 `total_score` 高但听众仍觉得「空」或「不放心」 | 规则门多为**可量化代理指标**，不验命题真伪与文章一致性 |
| 事后改口播成本高 | 命题与证据若在 **文章层** 未定型，口播层只能「流利地讲错」或反复重 TTS |
| 大模型审稿若只看口播孤本 | 缺少 **article / slide 真源**，易幻觉式挑刺或漏判越界断言 |

**方案核心**：把质量责任 **前移到 C（文章）与 G 生成（带契约的 Narrate + Critique）**，**规则门** 守住底线，**可选 LLM 审稿** 抬上限并产出可审计 JSON；三者 **串联** 而非互相替代。

---

## 2. 质量三维与责任矩阵

| 维度 | 含义 | 主要责任阶段 | 主要手段（现有 / 拟增） |
|------|------|----------------|-------------------------|
| **内涵（认知）** | 命题单一、依据可溯、不越界发挥、与底本/异文层级一致 | **C 为主**，G 生成时 **grounding** 为辅 | C：`qa_gate --stage C` + **拟增**文章认知清单或 LLM 审稿（绑 `article_release`）；G：`slide_llm_narrate` Interpret + **`qa_slide_semantic`** |
| **审美（传播）** | 钩子、口语、反模板、句长、行动句 | **G 生成 prompt** + 定稿后 **规则门** | `rubric_injection`、`qa_speaker_content`（`web_native`）、`speaker_aesthetic_rubric.md` |
| **工程（一致）** | 段数、格式、分镜/字幕/TTS 对齐 | **G/E/F/H** | `qa_gate`、 `sync_from_speaker_script`、`check_narration_foundation` |

**原则**：内涵问题 **尽量在 C 关闭**；G 层负责 **「不新增文章未覆盖的强事实」**；口播定稿后规则门负责 **「可上线」**。

---

## 3. 全链路插入点（与 A→H 对齐）

```
B 主题 ──► A 调研 ──► C 文章 ═══► D 幻灯
  （与「三万」流程真源一致：先锁主题与参数，再收素材，再撰稿）
                              ║
         ┌────────────────────┘
         ▼
    【C+】文章认知门禁（拟增/或人工 HITL）
         ▼
    D 已定 slides.json
         ▼
    build_slide_manifest（--track article|deck|auto）
         ▼
    slide_llm_narrate --llm [+ --critique]  或  generate_speaker_script（article 单炮）
         ▼
    （可选）qa_slide_semantic ──► install-to-decks → speaker_script.md
         ▼
    qa_gate --stage G（格式 + integrity + qa_speaker_content [+ 可选 slide_semantic_in_g]）
         ▼
    【G+】LLM 编辑审稿（拟增，默认 warn-only）──► 人工采纳 ──► 再跑 G
         ▼
    sync → TTS → … → E → F → H
```

**硬不变量**（与现网一致）：

- TTS 前 **`decks/speaker_script.md`** 必须通过 **`qa_gate --stage G`**。
- 任意改口播后：**`sync_from_speaker_script` →（按需）全音频链 → F**。

---

## 4. Phase 0：现状对齐（零开发即可执行）

**目标**：不增加代码，先把「分层」跑通。

| 步骤 | 动作 | 产出 / 验收 |
|------|------|----------------|
| 0.1 | C 定稿前执行三遍自审法（见 `speaker_aesthetic_rubric.md` §三，迁移到 **文章**：主张—依据—边界） | 人审记录可写 `runs/<id>/qc/article_editorial_notes.md`（人工件，可选） |
| 0.2 | `generate_speaker_script.py --run-dir … --self-check` 或在 CI 中跑 `qa_speaker_content` | `qc/speaker_generate_self_check.json` |
| 0.3 | 文章轨优先走 **G-semantic**：`build_slide_manifest.py` → `slide_llm_narrate.py --llm` → `--install-to-decks` 前 **diff** | 无静默覆盖；备份 `speaker_script.md.bak-semantic-*` |
| 0.4 | 若 emit slide json：`qa_slide_semantic.py`（按需 `--require-main-claim`） | `qc/slide_semantic_qa_report.json` |
| 0.5 | `qa_gate --stage G` | `qc/G_*` 全绿再 TTS |

**退出标准**：团队确认「C 稿已可当唯一真源」后再 install 口播。

---

## 5. Phase 1：文章层（C）质量契约

**B→A→C 环节**的清单、门禁与 **§6 大模型审稿/改稿探索** 见 **`docs/workflows/quality-gates-topic-research-article.md`**（与本节互为细化与总览）。

### 5.1 目标

- 每章 / 每 run 在 **`qa_gate --stage C` 通过之外**，满足最小 **认知契约**（可人工可半自动）。

### 5.2 建议契约字段（文章侧，不强制改 schema 亦可先用手工清单）

对 `articles/article.md`（或 `article_release.md`）按结构勾选或 YAML  front-matter：

| 字段 / 检查项 | 说明 |
|---------------|------|
| `main_claim_per_section` | 每大节 **1 句可独立站住的主命题** |
| `evidence_tier` | 标注句级：**出土材料 / 传世整理本 / 学界综述 / 讲者体会**（体会不得冒充文献） |
| `taboo` | 本章明确不做的发挥（如医疗、改运、站队宗教） |
| `oral_bridge` | 为口播预留：**口诵底本一句**、**异文一句**、**风险一句**（可与口播 S03/S16 对齐） |

### 5.3 自动化路径（拟开发，优先级 P1）

1. **脚本 `tools/content/qa_article_cognitive.py`（新）**  
   - 输入：`article_release.md` + `run.yaml`（`domain`、`publish_constraints`）。  
   - 输出：`qc/C_cognitive_report.json`：结构启发式（标题层级、段落长度）、**可选** LLM 段落级评语（不默认阻断 C）。  
2. **`qa_gate --stage C` 可选串联**：`run.yaml` 设 `qa.article_cognitive_in_c: true` 时多一条 check（**默认 false**，避免突变卡死旧 run）。

### 5.3a 认知脚本与 LLM 审稿的主编排（避免两套评语打架）

| 产物 | 角色 | 主编排建议 |
|------|------|------------|
| `qc/C_cognitive_report.json`（未来 `qa_article_cognitive.py`） | 偏 **规则 + 可选轻量模型**：标题层级、段落长度、启发式「疑似无据句」 | **基线**：与 `qa_gate C` 同批跑；**blocking 仅来自脚本可证条件** |
| `qc/C_llm_review.json`（`quality-gates` §6） | 偏 **语义带宽**：论证跳跃、听众风险、与 A 素材对齐建议 | **叠加**：在 cognitive **之后**或并行均可；**冲突时**以 **A 素材闭集 + `qa_content_integrity` blockers** 为准，LLM 仅保留 `evidence_gap` / `warn` 级意见 |

合并习惯：交付前维护 **`qc/C_article_quality_summary.md`**（人工 10 行内）写清「采纳 cognitive 第 x 条、采纳 LLM 第 y 条、驳回 z 理由」，避免复盘时无主编。

### 5.4 验收

- 文章层无「强事实句找不到前文支撑」的已知问题；异文与义理分层与启动卡 **发布约束** 一致。

---

## 6. Phase 2：口播生成层（G）质量内嵌

### 6.1 文章轨（`article_led`，道德经类）

| 机制 | 说明 |
|------|------|
| **Manifest** | `build_slide_manifest.py` 写出每页 **`article_anchor`**（见 `llm-slide-semantic-narration-plan.md` §4） |
| **生成** | `slide_llm_narrate.py --llm`：提示词内强制 **画面锚点一句 + 不越 anchor 强事实** |
| **Critique** | `--critique`：第二轮仅 patch；对照 manifest 禁词与数字集（规划 §5、§5a） |
| **单炮兜底** | 无 manifest 时仍可用 `generate_speaker_script.py`，但须 **`rubric_injection: true`** + `--self-check` |

### 6.2 胶片轨（`deck_led`，数据报告 / PDF）

| 机制 | 说明 |
|------|------|
| **数字** | 正文数字 ⊆ **`p0_spans` ∪ extract ∪ Observe**（规划 §6） |
| **`qa_slide_semantic`** | `--strict-manifest`、`--fail-on-degraded` 按项目红灯策略打开 |

### 6.3 与 `generate_speaker_script --refine` 的关系

- **现状**：`--refine` 仅在 **`qa_speaker_content` 自检失败** 且 `openai_compatible` 时触发 **1 轮**全文最小改写。  
- **演进（P2）**：增加 **`--refine-on-warnings`** 或 **「slide_semantic 未通过则 refine」**（仅当技术债接受 API 成本）；**不得**替代 `qa_slide_semantic` 的硬 grounding（应用规则脚本校验，而非纯模型自述）。

---

## 7. Phase 3：口播定稿层（规则 + 可选 LLM 审稿）

### 7.1 规则门（保持为唯一硬顶）

- `tools/content/qa_speaker_content.py` + `qa_gate --stage G`（含格式、integrity、`web_native`）。  
- **不**把 LLM 审稿总分与 `total_score` 合并为一维「过线即走」。

### 7.2 LLM 编辑审稿（拟开发，优先级 P2，默认 advisory）

**脚本（建议名）**：`tools/content/llm_speaker_editorial_review.py`

| 项 | 约定 |
|----|------|
| **输入** | `decks/speaker_script.md` + `articles/article_release.md`（或 `article.md`）节选 + `slides.json` 每页 title/bullets 摘要 + `speaker_script.project_keywords` + `publish_constraints` + `speaker_aesthetic_rubric` 摘要 |
| **输出** | `qc/G_editorial_review.json`：`aesthetic_notes[]`、`cognitive_risks[]`、`patch_candidates[]`（可选）、`model_id`、`prompt_version` |
| **门禁** | 默认 **不写入 `qa_gate` 阻断**；`run.yaml` 设 `qa.editorial_review_block_on_critical: true` 时仅当 JSON 内 **`severity: critical`** 且 **脚本可复核子条件**（如「口播出现 manifest 未列数字」）才 `passed=false`（需与 `qa_slide_semantic` 结果对齐，避免双源冲突） |

### 7.3 人审闭环

- 定稿责任人阅读 `G_editorial_review.json`，采纳 patch 后 **再跑** `qa_gate --stage G` 与（若改口播）全链路同步。

---

## 8. 配置项建议（`run.yaml` / `defaults.yaml`）

| 键 | 类型 | 默认 | 说明 |
|----|------|------|------|
| `qa.article_cognitive_in_c` | bool | `false` | C 阶段附加认知报告（P1） |
| `qa.slide_semantic_in_g` | bool | 已有 | G 内串联 slide semantic |
| `qa.editorial_review_after_g` | bool | `false` | G 通过后自动跑审稿脚本（P2） |
| `qa.editorial_review_block_on_critical` | bool | `false` | 仅当 critical + 可复核 |
| `speaker_script.rubric_injection` | bool | `true` | 生成侧审美注入 |
| `narration_track` | enum | 与 manifest 一致 | `article_led` / `deck_led` |

---

## 9. 产物与目录（汇总）

| 路径 | 阶段 | 说明 |
|------|------|------|
| `qc/C_cognitive_report.json` | C+（P1） | 文章认知抽检 |
| `qc/slide_llm_input_manifest.json` | G 前 | 双轨真源契约 |
| `qc/speaker_script_semantic_*.md` | G 中 | 语义口播草案 |
| `qc/slide_semantic/S*.json` | G 中 | grounding 预览 |
| `qc/slide_semantic_qa_report.json` | G 中 | 语义抽检 |
| `qc/G_speaker_content_report.json` | G | 规则审美门 |
| `qc/G_editorial_review.json` | G+（P2） | LLM 审稿专家 |
| `decks/speaker_script.md` | 真源 | 仅经 install + G 通过后用于 TTS |

---

## 10. 风险与缓解

| 风险 | 缓解 |
|------|------|
| LLM 审稿幻觉（假问题） | 绑 **article_anchor + slide**；critical 仅接 **脚本可验** 条件 |
| 双轨配置错误（文章轨用 deck manifest） | `build_slide_manifest --track` 与 manifest `narration_track` **jsonschema 校验**（已有 schema 方向） |
| 成本与时延 | Full / Lite / Hybrid（见语义规划 §9）；审稿默认 **warn** |
| 团队绕过 C 直接改口播 | `qa.narration_foundation` + 定期对读 **article hash** 与口播摘要（运营规范，可选脚本 diff） |

---

## 11. 实施里程碑（建议）

| 里程碑 | 内容 | 依赖 |
|--------|------|------|
| **M0** | 流程上强制执行 Phase 0 表 + 文档培训 | 无 |
| **M1** | `qa_article_cognitive.py` + 可选并入 C | 产品确认 blocking 策略 |
| **`llm_speaker_editorial_review.py` + `G_editorial_review.json`** | API/CLI 与 `generate_speaker_script` 共用密钥策略 | |
| **M3** | `refine` 与 `slide_semantic` / 审稿 **条件组合** 文档化 + 一个 fixture run E2E | M2、manifest 样例 |

---

## 12. 与「之前质量提升手段」的合成关系

| 手段 | 在分层方案中的位置 |
|------|----------------------|
| 手工 / 规则改口播（如补传世本锚、断长句） | Phase 3，**在 LLM 审稿前后均可**；改后必过 G |
| `qa_speaker_content` | **全程硬底线**，不因引入 LLM 而放宽 |
| `slide_llm_narrate` + Critique | Phase 2 **主战场**（内涵 + 审美内嵌） |
| LLM 事后审稿 | Phase 3 **抬上限 + 审计**，不替代 Phase 2 |

---

## 13. 评审检查表（交付前 5 分钟）

- [ ] `qa_gate --stage C` 通过，且文章侧无异文层级争议未决  
- [ ] manifest 与 `narration_track` 一致（文章轨有 anchor）  
- [ ] `qa_gate --stage G` 通过；`qc/G_speaker_content_report.json` 已生成  
- [ ] 若启用 slide semantic：`qc/slide_semantic_qa_report.json` 无 block 项  
- [ ] 若启用审稿：`qc/G_editorial_review.json` 中 critical 已处理或已签字接受风险  
- [ ] TTS 前 `sync_from_speaker_script` 已执行  

---

**文档维护**：当 `llm-slide-semantic-narration-plan.md` §1b「已落地范围」变更时，同步更新本方案 §6 与 §11 中对「已实现 CLI」的描述。
