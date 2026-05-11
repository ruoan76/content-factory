# 大模型逐页语义理解与口播创作——通用方案（认知 × 审美）

面向整条内容工厂链路（A→…→H），**不限** PDF 解读或 PPT 教学；目标是把「口播真源」从**字符级摘录**升级为**在胶片约束下的语义创作**，并用**认知高度**与**审美高度**定义质量，再与现有 **G 门禁**、**TTS**、**E/F** 衔接。

---

## 1. 背景与目标

| 现状（典型） | 目标 |
|--------------|------|
| `_narration()` 式：抽页文字 + 固定前缀 + 截断 | 每页（或每镜）经 **观察 → 结构化理解 → 口播创作 → 自检/互检** |
| 质量主要靠后处理过 `qa_speaker_content` | 质量在**生成规范**里定义：认知（讲对、讲透、可迁移）+ 审美（听感、节奏、不念表） |
| 深度依赖听众自己看画面 | 讲者承担**取舍、钩子、结论张力**，画面作证据而非念稿对象 |

**成功判据（产品级）**

- **认知**：听众不背胶片也能复述「本页一个核心命题 + 与前后页关系 + 若只能记一条应记什么」。
- **审美**：在既定 `speaker_aesthetic_profile`（如 `web_native`）下 **G 阶段稳定通过**，且人工抽检「不像播 PDF」。

---

## 1a. 方案评审摘要（双轨强制）

| 评审项 | 结论 |
|--------|------|
| **双轨并列** | **文章轨（Article-led）** 与 **胶片轨（Deck-led）** 须在同一套 G-semantic 工具链中 **一等支持**：同一 CLI/Schema 用 `narration_track` 区分输入与 grounding，**禁止**「先做胶片轨、文章轨凑合用同一 prompt」。 |
| **与现网衔接** | `generate_speaker_script.py` 代表文章向能力；`bootstrap`+摘录代表胶片向素材。**G-semantic** 应抽象二者公共子模块（合并、自检、日志），两轨仅 **Observe/Interpret 的输入与校验源** 不同。 |
| **风险** | 文章轨易「脱离画面」；胶片轨易「播 PDF」。两轨均在 **Interpret** 强制 `main_claim` + **Narrate** 强制画面/文章锚点一句，并在 **Critique** 做轨别检查项（见 §5a）。 |
| **落地顺序** | Phase 1 的 manifest **同时**给出 article-led / deck-led 的 JSON Schema 子集与校验器；Phase 2 的批跑 **同参** `--track {article,deck,auto}`。 |

---

## 1b. 仓库落地现状（MVP）与未做项（Phase2+）

**读本节可避免把「规划全文」误当成「已全部实现」。** 口播真源与 TTS 仍以 **`decks/speaker_script.md` + `qa_gate --stage G`** 为准；下列 G-semantic 能力**可选**，默认不阻断老流程。

| 状态 | 内容 |
|------|------|
| **已在仓库（MVP）** | `tools/run/build_slide_manifest.py` → `qc/slide_llm_input_manifest.json`（jsonschema）；`tools/run/slide_llm_narrate.py`（`--no-llm` / `--llm`、critique、resume、自检、`--emit-slide-json`、`--install-to-decks`）；`qc/slide_semantic/Sxx.json` 为**确定性** `observe_lite` / `interpret_lite`（非模型完整 Observe/Interpret）；`tools/run/qa_slide_semantic.py`（grounding、strict manifest、bundle、warn-only、fail-on-degraded、require-main-claim）；可选 **`qa.slide_semantic_in_g`** 并入 **`qa_gate` G**，通过后 **`state.json` → `G_semantic`**；执行顺序见 **`docs/workflows/content-production-safe-execution.md`** §G-semantic。 |
| **规划中 / 未做或仅部分** | 模型输出的 **Observe + Interpret 全量 JSON**；**Vision / `image_ref`**；**`--track auto`** 与 CLI 文档的完全对齐（以 manifest `narration_track` 为准）；**`main_claim` / `prev_link` / hook-body-land** 等**结构化认知字段**（当前质检为 **`main_claim_preview`** 等规则）；**按章 HITL**（`chapter_XX_approved.json`）；**`delivery_summary` / 复盘模板**自动引用 semantic；**§13** 级幂等（`cache_hit` 等）与 **`manifest.json` 键名**的完全对齐。 |

---

## 2. 质量定义：两层 rubric（可量化 + 可门禁）

### 2.1 认知维（Cognitive）

建议作为 **每页生成约束** 与 **可选自动抽检**（JSON schema / 小模型判别 / 规则）：

| 维度 | 含义 | 最低要求（示例） |
|------|------|------------------|
| **命题单一性** | 本页只立 **1 个主命题**（或 1 主 + 1 辅），不堆全表 | 输出结构中显式字段 `main_claim` |
| **边界与依据** | 数字、专名、比例 **仅来自胶片/摘录真源**；禁止无来源推断 | 与 `slides.json` / `pdf_extract` 对齐校验 |
| **结构显式** | 先钩子或矛盾，再展开，**收束一句可带走的话** | 段落标签：`hook` / `body` / `land` |
| **跨页连贯** | 与上一页 **承接或对比** 一句（章首可豁免） | `prev_link` 字段或模板强制 |
| **迁移价值** | 至少一句 **听众场景**（「若你是…」）或 **反事实/对比** | 与 `run.yaml` audience 对齐 |

### 2.2 审美维（Aesthetic）

与现有 **`docs/qa/speaker_aesthetic_rubric.md`**、`qa_speaker_content` **对齐并略抬高**（生成侧约束 > 仅靠门禁过滤）：

| 维度 | 生成侧约束（示例） |
|------|----------------------|
| **开场多样性** | 全 deck 开场签名在模型提示中要求 **轮换语类**（问句 / 对比 / 数字锚点 / 场景），并设 **软上限**（如任意模板 ≤15% 场景） |
| **长句与气口** | 目标句长分布写进 prompt；**禁止**单句超过 N 字无标点 |
| **口语在场** | 必须包含 rubric 认可的衔接语池子之一（与 `COLLOQUIAL_MARKERS` 可共用扩展） |
| **念表抑制** | 列表页：**最多口述 K 个条目**，其余用「左中右三列分别讲 X/Y/Z，请看画面」类表述 |

**门禁关系**：生成后仍走 **`qa_gate --stage G`**（含 `qa.speaker_content`）；认知维可先以 **结构化输出 + 脚本校验** 实现部分硬门，再逐步并入 `qa_gate` 或 `qc/` 报告。

---

## 3. 在整体流程中的位置（通用 + 双轨）

推荐把「逐页语义口播」定位为 **D 之后、G 正稿之前** 的 **G-semantic**（名称可议），与现有 **G-format / G-integrity** 并列逻辑顺序：

```text
… → D（slides IR + 可选栅格）→ G-semantic（LLM 逐页/逐镜理解与口播创作）
  → 写入 decks/speaker_script.md → qa_gate --stage G（格式 + 完整性 + 审美）
  → sync_from_speaker_script → TTS → … → E → F → H
```

**双轨定义（须同时支持，无主次之分）**

| 维度 | **文章轨 `article_led`** | **胶片轨 `deck_led`** |
|------|--------------------------|-------------------------|
| **典型场景** | 三万主线：C 定稿后再做片；教学/观点片以文章为真源 | PDF/PPT 解读、数据报告胶片、现场讲义翻拍 |
| **真源优先级** | `articles/article_release.md`（+ `article.json` 绑定）；画面是 **例证与结构** | `slides.json` + `extract_text`（+ 栅格图）；文章若有仅作 **域/语气** 摘要 |
| **Observe 主输入** | 本页 IR + 摘录（若有）+ **文章对应段落摘要/标题路径** | 本页 IR + `extract_text` + **可选** `image_ref` |
| **Interpret 强约束** | `main_claim` 必须能在文章段落中找到 **语义锚点**（不要求字面复制）；`numbers_grounded` 来自文章或胶片上显式数字，**二源取交** | `numbers_grounded` 必须 ⊆ 摘录∪IR∪Observe；**禁止**文章细节补全胶片未出现的数 |
| **Narrate 强制句** | 每页至少一句 **画面锚点**（「胶片上这一格/这张图」），防脱离画面 | 每页至少一句 **文章级钩子或听众场景**（若 run 同时有 C 稿摘要），防纯念表——**无 C 稿时**用 rubric 里的场景句 |
| **降级** | 文章缺失时 **禁止**默默切胶片轨；应 **报错** 或要求 `--track deck` 显式切换 | 摘录为空页走现有「画面为主」模板 + 打标 |

`run.yaml` 建议显式字段（可与 `product_run_profile` 并存）：`narration_track: article_led | deck_led`；CLI 支持 `--track auto`：读 `narration_track`，缺省则 **deck_led**（仅存在 `article_release` 且 `article.json.body_source` 指向 release 时 **article_led**）。

与 `content-production-safe-execution.md` 的关系：**不替代** A/C/D；**替代**「仅靠 bootstrap 模板写死口播」的捷径；**仍必须**过原有 G/TTS 链。

---

## 4. 每页输入契约（通用、可版本化、双轨字段）

建议固定 **`runs/<id>/qc/slide_llm_input_manifest.json`**（或由 `slides.json` 派生），每页一条，**顶层含 `narration_track`**，便于审计与重跑：

| 字段 | 说明 |
|------|------|
| `narration_track` | **`article_led`** \| **`deck_led`**，与 §3 一致；全文件应同质，**禁止**混轨除非分段 manifest（不推荐） |
| `slide_id` | 与 `slides.json` 一致 |
| `title` / `bullets` / `speaker_notes` | IR 层已有则填入 |
| `extract_text` | PDF/PPT 文本层（**deck_led 必填**；article_led **推荐**作画面 OCR 补充） |
| `image_ref` | 可选：`assets/images/slide_XX.png`；**deck_led 强烈建议**；article_led 可选 |
| `article_anchor` | **article_led 必填**：`{ "section_id", "heading_path", "excerpt_sha256", "char_span" }` 之一组合，用于溯源 |
| `chapter_id` | 由模型或规则标注，用于跨页摘要 |
| `p0_spans` | **可选**：人工或规则预标「本页必念数字/专名」；**deck_led 建议默认可从 extract 正则预填** |
| `constraints` | 来自 `run.yaml`：`domain`、`publish_tone`、`evidence_level`、`speaker_aesthetic_profile` |

**多模态**：若成本允许，**每页一图**（或关键页）走 vision；否则 **文本 IR + 摘录** 为基线，vision 为增强。**两轨均支持** Full / Lite / Hybrid（§9），参数表相同，仅 **deck_led 默认更依赖 image_ref**。

---

## 5. 推荐 LLM 管线（四段式，可在一轮或两轮 API 中实现）

对每一页（或每一 `scene`）执行同一逻辑骨架：

1. **Observe（观察）**  
   - 输入：manifest 该条 + 可选图像。  
   - 输出：**仅描述**「画面上有什么结构、标题、数字区块」（不允许价值判断），用于 grounding。

2. **Interpret（语义理解）**  
   - 输入：Observe 输出 + 摘录 + 上文摘要（上一页 `main_claim` 一句）。  
   - 输出：结构化 JSON：`main_claim`、`support_points`（≤3）、`numbers_grounded`（必须来自输入列表）、`taboo`（不能说的）。

3. **Narrate（口播创作）**  
   - 输入：Interpret JSON + 审美/认知 rubric 要点。  
   - 输出：一段 **口播正文**（符合 `speaker_script.md` 模板：`## Sxx` + `**口播正文**`），长度与 `timing_mode` 策略一致（可先长后由 E 收束，或生成时带目标秒）。

4. **Critique & Patch（自检）**  
   - 同模型或弱模型：对照 `numbers_grounded` 与正文是否一致；是否出现禁词；开场是否与邻页重复。  
   - 不通过则 **仅 patch 正文**，保留 JSON 审计。

### 5a. Critique 轨别检查项（双轨硬差异）

| 检查项 | `article_led` | `deck_led` |
|--------|----------------|------------|
| 数字与专名 | 正文 ⊆ **article_anchor 允许集** ∪ 胶片显式数（若 manifest 合并两源） | 正文 ⊆ **extract ∪ IR ∪ Observe** |
| 画面相关性 | 必须含 **画面锚点** 子串或等价评分通过 | 必须含 **结构/标题** 与摘录之一对齐（防纯臆测） |
| 文章漂移 | 禁止出现 anchor **未覆盖** 的强事实新主张 | 若存在 C 稿摘要，禁止与其 **矛盾**；无摘要则跳过 |

**批处理**：为省 token，可按 **章** 批（一次 3–5 页）带 **rolling summary**（每批末尾更新「章摘要」供下一批用）；超长 deck 必须 **checkpoint** 写盘，支持断点续跑。**文章轨** rolling 摘要须含 **文章章节进度**；**胶片轨** 须含 **时间轴/表结构进度**。

---

## 6. 防幻觉与合规（通用硬约束）

- **数字/专名**：`deck_led`：正文数字 ⊆ `p0_spans` ∪ `extract_text` 正则 ∪ Observe 登记集合。`article_led`：**另并**文章锚点段落中出现的数字集合，**三源合一校验**（禁止锚点外新数）；否则 **阻断或打回 Patch**。
- **内部流程词**：沿用 `shared_opening_bans` / `internal_process_leak_substrings`。
- **发布语气**：`publish_tone`、`publish_constraints` 注入 system；涉敏页 **中性转述** 模板写进 rubric。
- **胶片对齐**：若 `slides.json` 与 `extract_text` 冲突，**以 IR + 图像 observe 为准**，摘录仅作辅证。

---

## 7. 产物与目录约定

| 产物 | 路径（建议） |
|------|----------------|
| 合并口播真源 | `decks/speaker_script.md`（与现有一致） |
| 逐页语义 JSON（审计） | `qc/slide_semantic/` 下 `S01.json` … 或单文件 `slide_semantic_bundle.json` |
| 批跑日志 | `logs/slide_llm_narration.ndjson`（请求 id、slide_id、hash、重试次数） |
| 人审入口 | 延续 `qc/speaker_script_review.md` + `human_feedback.json` |

合并规则：按 `slide_id` 排序拼接为 `speaker_script.md`；**禁止**静默覆盖已通过 G 的稿件（版本号或 `speaker_script.md` + 时间戳备份）。

---

## 8. 与现有工具的分工

| 组件 | 角色 |
|------|------|
| `bootstrap_pdf_interpretation_run.py --workflow extract` | 仍负责摘录与布局；**不再承担**「正稿口播」；产出供 **deck_led** manifest |
| `generate_speaker_script.py` | **article_led** 的既有入口；与 **G-semantic** 共用「合并 + 自检 + 日志」时，应改为调用同一子模块或标注 `legacy_single_shot` 以便迁移 |
| **G-semantic CLI（待建）** | **统一入口**：`--track article\|deck\|auto`；内部四段式相同，**仅 manifest 构建与 Critique 规则集** 分轨 |
| `qa_gate --stage G` | **最终裁决**不变；可在 G 内增加可选 `qa.slide_semantic_schema`（二期），**schema 校验器分轨** |
| `qa_speaker_content.py` | 继续作为审美主门；认知 schema 校验可先独立脚本，**输出按 `narration_track` 分栏** 便于复盘 |

---

## 9. 成本、时延与降级

| 模式 | 说明 |
|------|------|
| **Full** | 每页 vision + 四段式；质量最高 |
| **Lite** | 仅文本 IR + 摘录，无图；Observe 降级为「摘录结构分段」 |
| **Hybrid** | 章首/含表/高密度页 vision，其余 Lite |
| **降级** | LLM 失败时回退到 **当前 `_narration` 模板** 并打标 `qc/degraded_from_semantic_plan.md`，禁止静默当正稿 |

---

## 10. 实施路线（建议三阶段）

**Phase 1 — 契约与批跑壳（1–2 周）**  
- **JSON Schema 真源**：`skills/_shared/schemas/slide_llm_input_manifest.schema.json`（`oneOf`：`article_led` / `deck_led` 两根；含 `deck_hash_ref`、`article_release_sha256`、`constraints`、逐页字段）。  
- 导出工具 **`build_slide_manifest.py`**：`--run-dir` **必填**，`--track article|deck|auto`；**deck** 从 `slides.json` + `raw/notes/pdf_*` + 可选图路径；**article** 额外解析 `articles/article_release.md` 标题树与 `article.json` 绑定，**写出每页 `article_anchor`**（可先启发式分段，人工校正为黄灯）。  
- **不接模型**也可跑通：`jsonschema` 校验 manifest；**校验失败即非零退出**（不进 LLM）。

**Phase 2 — LLM 四段式 + 合并（2–4 周）**  
- 同一 CLI 门面 **`slide_llm_narrate.py`（名称可议）**：`--track` 与 Phase 1 一致；per-slide / per-batch、合并 `speaker_script.md`、ndjson 日志。  
- **双轨单测**：fixture run 各一（article-only、deck-only），Critique 规则快照对比。  
- 与 `run.yaml` 中 `llm_provider` / 密钥策略对齐（遵守 `异步沟通` 红灯）。

**Phase 3 — 门禁与认知抽检入库（持续）**  
- 将「数字 grounding」「main_claim 非空」等纳入 `qa_gate` 或独立 `qa_slide_semantic.py`。（**MVP 已落地**：`tools/run/qa_slide_semantic.py` 抽检 `numbers_grounding_ok`；可选 `--strict-manifest` / `--bundle` / **`--fail-on-degraded`** / **`--require-main-claim`**（`main_claim_preview` 非空）；报告 `qc/slide_semantic_qa_report.json`。）**可选并入 G**：`qa.slide_semantic_in_g: true` 时追加 `qa.slide_semantic`（YAML 键与 CLI 对齐：`slide_semantic_fail_on_degraded`、`slide_semantic_require_main_claim`）；通过后回写 **`G_semantic`**。  
- 与 `delivery_summary`、复盘模板联动。

---

## 11. 待决事项（需产品拍板）

- **Vision 是否默认开**：成本与画质隐私（内部胶片是否允许出网）；**可轨别默认**：`deck_led` 默认 Hybrid，`article_led` 默认 Lite（仅 IR+文）。  
- **口播长度**：生成时是否带「目标秒」、仍否坚持 `audio_master` 事后真源。  
- **人机分工**：是否要求每章 **HITL 解锁** 后再跑下一章（**两轨同一策略**）。  
- **与 `gated-full` 关系**：**gated-full 仅骨架**；正稿须 **`extract` + G-semantic（`deck_led`）** 或 **C 定稿 + G-semantic（`article_led`）**；**两轨平等**，不得只文档化其中一轨。  
- **`article_anchor` 自动对齐精度**：弱对齐时是否允许黄灯进入 TTS（默认建议 **红灯** 直至 anchor 可校验）。

---

## 12. JSON Schema 与附录示例

- **Schema 路径**：`skills/_shared/schemas/slide_llm_input_manifest.schema.json`（`schema_version` 当前 **`1.0.0`**；演进时 bump minor）。  
- **输出路径**：`runs/<id>/qc/slide_llm_input_manifest.json`（与 `slides.json` 同目录侧 qc，便于权限与备份）。

**`deck_led` 最小片段（示意）**

```json
{
  "schema_version": "1.0.0",
  "run_id": "example-deck",
  "narration_track": "deck_led",
  "deck_hash_ref": "sha256…",
  "constraints": { "domain": "…", "speaker_aesthetic_profile": "web_native" },
  "slides": [
    {
      "slide_id": "S01",
      "extract_text": "…本页 PDF 摘录…",
      "title": "封面",
      "vision_mode": "hybrid"
    }
  ]
}
```

**`article_led` 最小片段（示意）**

```json
{
  "schema_version": "1.0.0",
  "run_id": "example-article",
  "narration_track": "article_led",
  "deck_hash_ref": "sha256…",
  "article_release_sha256": "sha256…",
  "constraints": { "speaker_aesthetic_profile": "web_native" },
  "slides": [
    {
      "slide_id": "S01",
      "article_anchor": { "heading_path": "三、结论 / 建议" },
      "title": "结论页",
      "vision_mode": "lite"
    }
  ]
}
```

---

## 13. 运行态、幂等与编排衔接

| 主题 | 约定 |
|------|------|
| **`deck_hash_ref`** | 与 `decks/slides.json` 根字段 **`deck_hash`** 一致；D 后 slides 变更则须 **重生成 manifest**，禁止旧 manifest 驱动新 IR。 |
| **`article_release_sha256`** | `article_led` 必填；C 稿改动后 hash 变 → **全量重跑 G-semantic**（或从首变更页 `--from-slide` 增量，二期）。 |
| **Checkpoint** | `qc/slide_semantic/checkpoint.json`：`{ "last_completed_slide_id", "manifest_sha256", "model_id", "updated_at" }`；批中断可续跑。 |
| **幂等** | 同一 `(manifest_sha256, model_id, prompt_template_version)` 成功产出可 **跳过** 重调 API，除非 `--force`；日志 ndjson 记 `cache_hit`。 |
| **`state.json` / `manifest.json`** | 建议在 `artifacts` 或 `pending_tasks` 增加 **`G.slide_llm_manifest`**、`G.slide_semantic_last_ok_at`（具体键名与 `state.schema` 对齐时走一次迁移）；编排 **SKILL** 在进 TTS 前检查该键与 **G 通过** 一致。 |
| **HITL 闸门（可选）** | 每章结束写 `qc/slide_semantic/chapter_XX_approved.json`（人工口令或异步沟通链接）再跑下一章；**两轨同一机制**。 |

---

## 14. 安全、隐私与出网

- **图像出网**：Vision API 上传前 **缩放至边长上限**（如长边 1536）、**剥离 EXIF**；敏感胶片用 **本地 vision** 或 **Lite 关图**（§9）。  
- **日志**：`logs/slide_llm_narration.ndjson` **禁止**写入密钥、cookie、完整原文（可只记 hash 与 slide_id）。  
- **合规**：`publish_constraints` 进入 **system** 且进入 **Critique** 禁词表；涉政涉密行业 **额外** `taboo` 列表可由 run 级 YAML 提供。

---

## 15. 与 `product_run_profile`（如 data_report_interpretation）

- 若 `run.yaml` 含 **`product_run_profile: data_report_interpretation`**（或同类），manifest 的 `constraints` 中应携带 profile 名；**Narrate** 提示词引用 `tools/content/qa_speaker_content.py` 中 **解读向软指标**（数字/同比词汇比例等），与现有 augment 逻辑 **同一口径**。  
- **图表行**：可在 slide 条目中增加可选 **`chart_manifest_refs`**（指向 `asset_manifest.json` 行 id），Observe 阶段优先读 **表头+单位**，避免模型编单位。

---

## 16. Phase 验收 KPI（建议）

| 阶段 | KPI（示例） |
|------|-------------|
| **Phase 1** | `jsonschema` 对 fixture **100%** 通过；`deck_hash_ref` 与 slides **不一致** 时 CLI **必失败**。 |
| **Phase 2** | 试点 run：`qa_gate G` **通过率 ≥ 目标**（如 90% 页无需人工改口播）；ndjson **可重放**同 manifest 得同 `speaker_script` hash（在 `temperature=0` 策略下）。 |
| **Phase 3** | `qa_slide_semantic`（若独立）与 **F 前 narration_foundation** **零冲突**；`delivery_summary` 自动引用 **G + semantic** 摘要字段。 |

---

## 17. 端到端流程（双轨共用骨架）

```mermaid
flowchart TB
  subgraph inputs [输入]
    D[decks/slides.json + deck_hash]
    E[extract / raw/notes]
    A[articles/article_release.md]
  end
  subgraph p1 [Phase 1]
    M[build_slide_manifest.py --track]
    V[jsonschema 校验]
  end
  subgraph p2 [Phase 2 G-semantic]
    O[Observe]
    I[Interpret JSON]
    N[Narrate 口播段落]
    C[Critique 轨别规则]
  end
  D --> M
  E --> M
  A --> M
  M --> V
  V --> O --> I --> N --> C
  C --> W[合并 speaker_script.md]
  W --> G[qa_gate --stage G]
  G --> TTS[sync + TTS 链]
```

---

## 18. 延伸阅读

- 执行清单与 G/TTS 顺序：`content-production-safe-execution.md`  
- 口播审美规约：`docs/qa/speaker_aesthetic_rubric.md`  
- PDF 脚手架说明：`tools/run/bootstrap_pdf_interpretation_run.py` 文件头注释  
- **Manifest Schema**：`skills/_shared/schemas/slide_llm_input_manifest.schema.json`  

本文件为**规划真源**；落地时以 `skills/orchestrator/SKILL.md` 与主驱动 `三万的写作项目.md` 的阶段偏序为准，必要时在异步沟通中增加 **G-semantic** 红灯/黄灯规则。
