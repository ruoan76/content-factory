# 细化方案：主题已定 → 素材收集完成 → 撰写稿件（质量把控）

**文档版本**：v1.6（审稿脚本 `cursor_agent_cli` + `llm_article_review` 配置；v1.5：P1 审稿脚本等）  
**范围**：本文件只覆盖 **B（主题）→ A（调研）→ C（文章）** 三段的输入契约、门禁、产物与升质路径。  
**不包含**：D 幻灯、G 口播及以后（见 `content-production-safe-execution.md` 与 `content-quality-layered-plan.md`）。

**关联**：

- 流程真源与启动卡：`三万的写作项目.md`
- A/C 硬门编排：`tools/qa_gate.py`（`--stage A` / `--stage C`）
- 调研门禁：`tools/research/qa_research.py`
- 文章结构门禁：`tools/content/qa_content_integrity.py` + `config/qa/content_integrity_artifact_map.yaml` / `content_integrity_profiles.yaml`
- 全文分层质量路线图：`docs/workflows/content-quality-layered-plan.md`（§5 C+ 与本方案衔接）
- **JSON Schema**：`skills/_shared/schemas/theme_candidates.schema.json`、`skills/_shared/schemas/llm_article_review_report.schema.json`

---

## 1. 目标与原则

| 目标 | 说明 |
|------|------|
| **可追溯** | 主题决策、素材类型、文章真源路径可审计（文件 + hash） |
| **可门禁** | 每段有明确 **pass / warn / block** 与对应命令 |
| **防倒置** | 禁止「无 A 或过薄 A」定稿 C；禁止「过程性大纲」冒充正文过 C |
| **内涵渐进** | 规则门保 **底线**；**命题—依据—边界** 由清单或后续 `qa_article_cognitive` 抬上限 |

### 1.1 方案评审摘要（现有机制 vs 缺口）

| 维度 | 已具备（可依赖） | 缺口（本文件 §6 探索用大模型补） |
|------|------------------|----------------------------------|
| **B 主题** | 启动卡 + `theme_candidates`；流程真源清晰 | 无自动 schema/与 `domain` 一致性校验；无「主题—素材」可追溯评审件 |
| **A 调研** | `qa_research` 条数与类型硬门；`deep_research` 存在性 | 不评价笔记**论证质量**、缺口、互斥；不检测「索引与笔记是否脱节」 |
| **C 文章** | `article_json_binding`；`qa_content_integrity` 反过程稿、结构告警 | **不验**命题真伪、引用覆盖、品牌/法务词；内涵依赖 §5.4 人工清单 |

**结论**：现机制是 **强工程 + 弱认知**；引入大模型审稿的价值在于 **在不过 `qa_gate` 替代权** 的前提下，对 B/A/C 输出 **结构化评语 + 可选最小改稿建议**，由人采纳后再跑既有门禁，形成 **「模型扩带宽、规则守底线」** 的双层。

---

## 2. 阶段总览（输入 / 输出 / 门禁）

```text
[B 主题已定]
  输入：启动卡（domain、证据强度、发布语气…）+ 用户 inputs/
  输出：themes/theme_candidates.json（含选定主题 id/摘要）
  门禁：启动卡 validate；无独立 qa_gate B（见 §3）

[A 素材收集完成]
  输入：B 锁定 domain + 证据强度
  输出：raw/source_index.json、raw/notes/deep_research.md、raw/sources/*、qc/A_report.json
  门禁：qa_gate --stage A（qa_research）

[C 撰写稿件]
  输入：A 产物 + article 正文 + article.json
  输出：articles/article_release.md 或 article.md、articles/article.json、qc/C_integrity_report.json
  门禁：qa_gate --stage C（依赖 A + article_json_binding + content_integrity longform）
```

---

## 3. B 段：主题已定（细化）

### 3.1 必达产物

| 产物 | 最低要求 |
|------|-----------|
| `themes/theme_candidates.json` | 至少 **1 个**候选 + **1 个**明确选定；**`selected_theme_id`** 须与某条 `candidates[].theme_id` 一致且该条 `selected: true`（见 §3.1.1） |
| `run.yaml`（建议） | `domain`、与主题一致的 **证据强度**、**发布语气** 已与启动卡对齐，避免 C 与 A 口径漂移 |

### 3.1.1 `theme_candidates.json` 推荐形态与示例

- **机器校验**：`skills/_shared/schemas/theme_candidates.schema.json`（`oneOf`：**modern** `candidates`+`selected_theme_id`；**legacy** `themes[]` 如 `runs/demo_run`，不跑选定一致性）。由 `validate_theme_candidates.py` 调用。  
- **仓库内真实示例**（modern）：`runs/2026-05-08_daodejing-ddj-ch05/themes/theme_candidates.json`  
- **legacy 示例**：`runs/demo_run/themes/theme_candidates.json`  

最小字段示意（**modern**）：

```json
{
  "run_id": "YYYY-MM-DD_topic",
  "candidates": [
    { "theme_id": "T1-main", "title": "…", "score": 0.9, "rationale": "…", "selected": true },
    { "theme_id": "T2-alt", "title": "…", "score": 0.4, "rationale": "…", "selected": false }
  ],
  "selected_theme_id": "T1-main"
}
```

### 3.2 质量把控（当前 + 建议）

| 层级 | 当前 | 建议（细化） |
|------|------|----------------|
| **流程** | 模型写 theme 文件；启动卡锁参数 | 在 `异步沟通.md` 记一行：**选定主题 id + 一句「不做什么」边界** |
| **自动** | 无 `qa_gate --stage B` | **可选 P1**：`tools/run/validate_theme_candidates.py --run-dir`：JSON schema、选定项存在、`domain` 非空 |
| **人审** | 隐含在口令推进 | 红灯未决不得进 A；**评论型** 须额外确认 `发布语气` 与法务边界 |

### 3.3 退出条件（进入 A）

- [ ] `validate_startup_card.py` 通过（或等价启动门）  
- [ ] `themes/theme_candidates.json` 存在且含选定主线  
- [ ] `run.yaml` 与启动卡 **domain / 证据强度** 一致  

---

## 4. A 段：素材收集完成（细化）

### 4.1 必达产物

| 产物 | 说明 |
|------|------|
| `raw/source_index.json` | `sources[]`：每条建议含 `type`、`title`、`url` 或路径、`note` |
| `raw/notes/deep_research.md` | 综合笔记；**非空**且达到脚本最小厚度（见 `qa_research.py`） |
| `raw/sources/*` | 可选单条摘录；与 index 互证 |
| `qc/A_report.json` | **`qa_gate --stage A` 成功后** 由管线写入 |

### 4.2 硬门禁（现网实现摘要）

以 `tools/research/qa_research.py` 为准（数值以仓库当前版本为真；变更时同步改本节）：

| 条件 | 典型处理 |
|------|-----------|
| `sources` **少于 5 条** | **block** |
| 无 **`official_record`** 类型 | **block** |
| 无 **`research`** 类型 | **warn**（不单独 block，除非你们改为 hard） |
| 缺 `deep_research.md` 或过短 | **block**（见脚本内阈值） |

### 4.3 质量提升（按证据强度扩展）

在启动卡已选 **研究级** 时，建议执行侧在 **A 内部**再加一层自检（可先人工 checklist，后自动化）：

| 检查项 | 研究级建议 |
|--------|------------|
| 类型覆盖 | 除 `official_record`、`research` 外，至少 **1 条** 与 domain 强相关的 **primary 或 archive 或专著**（类型名以你们 `source_index` 枚举为准） |
| 互斥与对照 | `deep_research.md` 中含 **「争议/异说/待考」** 一小节，避免单源叙事 |
| 可引用性 | `sources` 每条有 **可复现定位**（页码、章节、检索日） |

**与现工具结合**：若收紧条数，需改 `qa_research.py` 或增加 `run.yaml` → `qa.research_min_sources`（**拟开发**，本方案不假设已存在）。

### 4.4 退出条件（进入 C 撰写）

- [ ] `python tools/qa_gate.py --run-dir runs/<id> --stage A` → **passed**  
- [ ] `inputs/` 用户补充材料已浏览并在 `deep_research` 或 index 中有体现（流程要求，见 `三万的写作项目.md`）  

---

## 5. C 段：撰写稿件（细化）

### 5.1 必达产物

| 产物 | 说明 |
|------|------|
| `articles/article.md` 或 `articles/article_release.md` | 正文真源（**release 优先** 见 `content_integrity_artifact_map`） |
| `articles/article.json` | 元数据 + **`body_md` 与正文绑定**（由 gate 内 `sync_article_json_binding` 写入） |
| `qc/C_integrity_report.json` | `qa_content_integrity` **longform** 报告 |

### 5.2 硬门禁（现网 `qa_gate --stage C`）

| 检查名 | 作用 |
|--------|------|
| `qa.research_dependency` | `qc/A_report.json` **passed**，否则 C 不通过 |
| `qa.article_json_binding` | `article.json.body_md` 与 `article_release.md` / `article.md` 同步 |
| `qa.content_integrity.c` | **longform** profile：见 §5.3 |

### 5.3 `longform` 规则摘要（撰写侧要主动规避）

编写 `qa_content_integrity.py` 与 `config/qa/content_integrity_profiles.yaml` 时以仓库为准；本节描述 **典型** 行为：

- **阻断**：二级标题（`##`）命中 **流程导向** 模式（如「下一轮」「阶段结论」「扩写路线图」等）  
- **警告**：`##` 过多、模板词计数过高、重复词、缺省 **推荐关键词**（如「风险」「结论」——以 profile 为准）

**撰写团队动作**：成稿前用编辑器全文搜「下一轮」「TODO」「待补」；结构上用 **结论 / 风险 / 正文** 真标题，不用「写作过程」当标题。

### 5.4 内涵质量（当前无硬门；本方案规定 **最小人工层**）

在 **`qa_gate --stage C` 通过前**，建议完成下列 **HITL 清单**（可粘贴到 `runs/<id>/qc/article_pre_c_checklist.md` 并勾选）：

| # | 项 | 通过标准 |
|---|-----|-----------|
| 1 | **主命题** | 每大节能用 **一句话** 说清「本节要听众记住什么」 |
| 2 | **依据层级** | 事实 / 学界共识 / 推断 / 讲者体会 **四类不混排**；体会句有明确标记 |
| 3 | **与 A 对齐** | 重要断言能在 `source_index` 或 `deep_research` 中找到 **至少一类**出处提示 |
| 4 | **与启动卡对齐** | `发布约束`、`domain` 无违规扩展（医疗、改运等） |
| 5 | **为口播留接口** | 口诵底本、异文、风险清单在文中 **各至少一处** 可被 G 阶段压缩（不必等于口播逐字） |

### 5.5 退出条件（C 放行，可进入 D）

- [ ] §5.4 清单已勾选或已记例外理由  
- [ ] `python tools/qa_gate.py --run-dir runs/<id> --stage C` → **passed**  
- [ ] `qc/C_integrity_report.json` 中 **blockers 为空**；warnings 若 `qc_fail_on_warn: true` 须清零  

---

## 6. 大模型审稿与改稿完善机制（探索）

本节在 **不替代** `qa_gate --stage A/C` 的前提下，约定如何用 LLM 做 **评审（Review）** 与 **改稿完善（Revise）**，并与 §2～§5 的机制 **串接**。

### 6.1 定位与边界

| 角色 | LLM | 现网规则脚本 |
|------|-----|----------------|
| **否决权** | 无 | `qa_research`、`qa_gate`、`qa_content_integrity` 保留唯一硬顶 |
| **产出** | 结构化报告 + 可选「最小改写草案」 | JSON 报告（A/C integrity） |
| **改稿入真源** | 仅在人确认后写入 `articles/*.md` | 改后 **必须**重跑 `qa_gate --stage C` 与 binding |

**禁止**：模型在审稿中 **发明未出现在 `source_index` / `deep_research` / 正文已有句** 中的强事实（数字、年代、出土编号等）；若建议补事实，须标为 **`evidence_gap: true`** 由人补 A 后再写正文。

### 6.2 与现有门禁的合成关系

```text
B ──► LLM_B_review? ──► A ──► qa_gate A=A_pass
                              │
                              ▼
                         LLM_A_review?（不替代 A_pass）
                              │
                              ▼
                         撰稿（article 真源）
                              │
                              ▼
                         §5.4 清单 ──► LLM_C_review? ──► qa_gate C=C_pass
                              │                │
                              │                └──（若 C 失败）LLM_C_revise? ──► 人合并 ──► 再 qa_gate C
                              │
         qc/B_llm_review.json / qc/A_llm_review.json / qc/C_llm_review.json
                              │
                              └── 人：采纳、驳回或转 A 补料后再跑门禁
```

- **B 段**：`LLM_B_review` 可选；产出 `qc/B_llm_review.json`；**不**自动改 `theme_candidates.json`。  
- **A 段**：**仅**在 `qa_gate A` **passed** 之后跑 **LLM_A_review**（避免模型替脚本「放行」）；用于发现「还可补哪些类型源、索引与笔记是否脱节」，**不自动改** `source_index`（防伪造链接）。  
- **C 段**：建议在 **§5.4 清单自评后**、**首次 `qa_gate C` 前** 跑 **LLM_C_review**（longform + 内涵预检）；若 `qa_gate C` **已失败**，可将 **`qa_content_integrity` blockers** 与相关段落喂给 **LLM_C_revise**（类比 `generate_speaker_script.py --refine`，但针对文章）；合并后 **必须**再跑 `qa_gate --stage C`。

### 6.3 三阶段插入点与建议产物

| 阶段 | 触发时机 | 审稿焦点 | 建议产物路径 |
|------|-----------|-----------|----------------|
| **B+** | 主题写入 `theme_candidates` 后、进 A 前 | 与启动卡 **domain / 证据强度 / 发布语气** 是否一致；主题是否过宽/易违规 | `qc/B_llm_review.json` |
| **A+** | `qa_gate A` **passed** 后 | 笔记与索引是否 **脱节**、缺 **对照/异说**、每条 source 是否 **可定位** | `qc/A_llm_review.json` |
| **C+** | 初稿成、`article_pre_c_checklist` 填毕后 | §5.4 五项 + **longform 风险**（过程标题、模板词）+ **断言—出处** 对齐 | `qc/C_llm_review.json`；可选 `qc/C_article_revised.md`（草案，**不**默认覆盖真源） |

### 6.4 输入包（最小防幻觉集）

每次调用须拼接 **固定顺序** 上下文（可压缩为摘要，但须声明 `truncated: true`）：

1. **启动卡**关键字段：`任务意图`、`domain`、`证据强度`、`发布约束`、`红灯预算边界`（脱敏后文本）。  
2. **B**：`themes/theme_candidates.json` 全文或选定节点。  
3. **A**：`raw/source_index.json` 的 `sources` 列表摘要；`deep_research.md` **前 N 字 + 章节标题**；禁止把整份用户 `inputs/` 无选择塞满（控 token）。  
4. **C**：`articles/article_release.md` 或 `article.md` 全文；若过长则 **按 `##` 分块** 分批审稿并合并报告 `chunk_index`。

### 6.5 输出 JSON 契约与 Schema

- **权威 Schema**：`skills/_shared/schemas/llm_article_review_report.schema.json`（字段含 `issues[].severity`、`evidence_gap`、`chunk_index`/`chunk_total` 分块审稿等）。  
- **校验**（本地有 `jsonschema` 时）：  

```bash
python3 -c "
import json, jsonschema
from pathlib import Path
s = json.loads(Path('skills/_shared/schemas/llm_article_review_report.schema.json').read_text())
jsonschema.validate(
    json.loads(Path('runs/<run_id>/qc/C_llm_review.json').read_text()),
    s,
)
print('ok')
"
```

- **与示例 JSON 的关系**：下表为 **最小可读示例**；以 Schema 为准（允许 `additionalProperties` 便于过渡期）。

```json
{
  "run_id": "string",
  "stage": "B|A|C",
  "model": "string",
  "prompt_version": "string",
  "passed_advisory": true,
  "summary": "string",
  "issues": [
    {
      "severity": "info|warn|critical",
      "category": "topic_alignment|source_gap|structure|claim_evidence|tone_compliance|longform|index_note_divergence|other",
      "location": "optional heading or paragraph hint",
      "detail": "string",
      "suggested_action": "human|patch_article|patch_research|defer",
      "evidence_gap": false
    }
  ],
  "patch_outline": ["可选：分条最小改写指令，不直接当正文"],
  "revised_article_markdown": null
}
```

- **`revised_article_markdown`**：仅当显式跑「改稿模式」且人同意替换时非空；默认 **null**，真源仍以 `articles/*.md` 为准。  
- **`critical` + evidence_gap:true`**：表示须 **回到 A 补源**，禁止模型在文中直接补假出处。  
- **分块审稿**：长文 C 段可写多个 `qc/C_llm_review.chunk02.json` 或在单文件内填 `chunk_index` / `chunk_total`（见 Schema）；合并议题时由人总览后一次性改稿。

### 6.5a `prompt_version` v2（`2026-05-08-article-review-v2` 起）

- **B/A/C 分阶段 system**：在合规与证据闭集之外，增加 **传播、易懂、深度、听故事** 顾问任务；`issues[].detail` 可用前缀 `[叙事]`、`[易懂]`、`[深度]`、`[传播]` 便于扫读（`category` 仍用 Schema 既有枚举，优先 `structure`；语气红线用 `tone_compliance`）。
- **C 段 user 组包**：注入 **前序** `qc/B_llm_review.json` / `qc/A_llm_review.json` 摘要、**本块 UTF-8 字数与 ## 计数**、启动卡 **篇幅/时长** 节选，并要求对前序 `warn` / `critical` / `evidence_gap` 在 C 段 `issues` 中逐项闭环。
- **`passed_advisory` 后处理**：若存在 `severity=critical` 的 issue，或存在 `evidence_gap=true` 且 `severity` 为 `warn` / `critical` 的 issue，脚本将 **`passed_advisory` 强制为 `false`**（与模型自报取严，不替代 `qa_gate`）。

### 6.6 改稿闭环（审 → 改 → 复验）

1. **Review-only**：写 `qc/C_llm_review.json`，不改仓库。  
2. **人择**：对 `issues` 逐条 **采纳 / 驳回 / 转 A 补料**。  
3. **Revise（可选）**：  
   - **人工**按 `patch_outline` 改 `article.md` / `article_release.md`；或  
   - **模型**：在 system 中重申 §6.1 禁止项，输出 **完整修订稿** → 存 `qc/C_article_revised.md`，**diff 后**人工合并入真源。  
4. **复验**：`sync_article_json_binding`（由 `qa_gate C` 触发）+ `qa_gate --stage C`；integrity warnings 按 `qc_fail_on_warn` 处理。

### 6.7 配置建议（`run.yaml`，拟增）

| 键 | 说明 |
|----|------|
| `qa.llm_review_stages: []` | 例：`["B","C"]` 表示启用哪些阶段的审稿脚本 |
| `qa.llm_review_mode: off \| advisory \| revise_suggest` | `advisory` 只写 JSON；`revise_suggest` 允许写 `qc/C_article_revised.md` 草案 |
| `qa.llm_review_block_on_critical: false` | 若为 `true`，仅建议当 **脚本可复核** 的子条件与 LLM 对齐时并入 gate（避免纯模型否决） |
| `llm_article_review.llm_provider` | `openai_compatible`（默认）或 `cursor_agent_cli`；未设置时回退 **`speaker_script.llm_provider`**（与 `generate_speaker_script.py` 对齐） |
| `llm_article_review.llm_model` / `cursor_agent_model` / `cursor_agent_timeout_sec` | 审稿脚本 OpenAI 模型名、Cursor `agent --model`、CLI 超时（秒）；缺省回退 `speaker_script` 对应键 |

实现前：可用 **Cursor 对话 + 本 §6.4～6.5 模板** 手工跑，产物仍落 `qc/*_llm_review.json` 以示审计。

### 6.8 风险与缓解

| 风险 | 缓解 |
|------|------|
| 模型编造来源或数字 | §6.1 硬禁止 + 输出字段 `evidence_gap`；强事实以 A 素材为闭集 |
| 与 `qa_content_integrity` 冲突（模型删「风险」章） | 改稿后再跑脚本；**revise prompt** 中显式列出 `required_keywords` |
| 成本与泄密 | 脱敏启动卡；长文 **分块审稿**；红灯下不调用外网 API（遵守 `异步沟通`） |

### 6.9 落地路线（与分层总方案对齐）

| 子阶段 | 交付物 |
|--------|--------|
| **P0** | 本 §6.4～6.5 作为 **Cursor/HITL 提示模板** + 固定 `qc/*_llm_review.json` 文件名 |
| **P1** | `validate_theme_candidates.py` + `llm_article_pipeline_review.py`（**B/A/C**，`--dry-run` / OpenAI 兼容 API） |
| **P2** | **A+ 调研评审** + `revise_suggest` 与 `qa_gate C` 条件联动（见 `content-quality-layered-plan.md` M1/M2） |

---

## 7. 配置与目录约定（本环节）

| 键 / 路径 | 用途 |
|-----------|------|
| `run.yaml` → `domain`、`qc_profile`、`qc_fail_on_warn` | C integrity 与 warn 是否升格 |
| `run.yaml` → `qa.validate_theme_in_c`（默认 `false`） | 为 `true` 且 **A 已通过** 时，在 C 阶段串联 `validate_theme_candidates.py`；无 `themes/theme_candidates.json` 则跳过该项（视为通过） |
| `config/qa/content_integrity_profiles.yaml` | 覆盖 `longform` 阈值或新增 **典籍专用 profile**（需改 map 指到新 profile） |
| `runs/<id>/qc/article_pre_c_checklist.md` | 人工内涵清单（建议） |
| `runs/<id>/qc/B_llm_review.json` 等 | §6 大模型审稿产出（建议） |
| `skills/_shared/schemas/theme_candidates.schema.json` | B 段主题文件校验（P1） |
| `skills/_shared/schemas/llm_article_review_report.schema.json` | §6 审稿 JSON 校验 |
| `runs/<id>/inputs/` | 用户补充材料入口 |

---

## 8. 命令速查（本环节 only）

```bash
# 布局
python tools/run/ensure_run_layout.py --run-dir runs/<run_id> --qc

# 启动卡
python tools/run/validate_startup_card.py --run-dir runs/<run_id>

# B：主题 JSON（schema + 恰一条 selected；需已安装 jsonschema）
python tools/run/validate_theme_candidates.py --run-dir runs/<run_id>

# （可选）LLM 审稿 JSON：存在 qc/B_llm_review.json 等时校验
python tools/run/validate_llm_article_review.py --run-dir runs/<run_id>

# （可选）调用 LLM 生成上述审稿 JSON（本机 Ollama/LM Studio 见 local-openai-llm-tooling.md；可先 --dry-run）
python tools/run/llm_article_pipeline_review.py --run-dir runs/<run_id> --stage B --dry-run
python tools/run/llm_article_pipeline_review.py --run-dir runs/<run_id> --stage C --mode advisory

# A
python tools/qa_gate.py --run-dir runs/<run_id> --stage A

# C（A 须已通过）
python tools/qa_gate.py --run-dir runs/<run_id> --stage C
# C 内可选：run.yaml 设 qa.validate_theme_in_c: true 时，在 article 绑定前校验 themes/theme_candidates.json
```

---

## 9. 与「分层质量总方案」的衔接

| 本文件环节 | `content-quality-layered-plan.md` 对应 |
|------------|----------------------------------------|
| §5.4 人工清单 | Phase 1 **C+ 认知契约** 的零开发落地 |
| §6 LLM 审稿 / 改稿 | 总方案 **Phase 3 G+ 审稿** 的 **前移等价物**（文章侧）；后续可收敛为 `qa_article_cognitive.py` |
| A 收紧条数 / B schema 校验 | 分层方案 **M1** 可拆出独立 PR |
| 未来 `qa_article_cognitive.py` | 分层方案 **Phase 1 自动化**，输出 `qc/C_cognitive_report.json`，可选并入 C；**主编排**：与 `C_llm_review.json` **对照合并**（见 `content-quality-layered-plan.md` §5.3a） |

---

## 10. 评审表（评审人签字 / 日期）

| 阶段 | 评审人 | 日期 | 备注 |
|------|--------|------|------|
| B 主题 | | | |
| A 调研 | | | |
| C 文章 | | | |
| LLM 审稿（§6） | | | 可选；若运行则附 `qc/*_llm_review.json` 链接 |

---

**文档维护**：`qa_research.py` 或 `longform` profile 数值变更时，同步更新 §4.2、§5.3；**`llm_article_review_report.schema.json` 变更时**同步 §6.5 示例与校验命令；新增审稿脚本或 `run.yaml` 键时同步 §6、§7。
