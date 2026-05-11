# Skill: `article.draft`

**阶段**：C

依据 [templates/article/default.md](../../templates/article/default.md) 与 `_shared/policies.md` 成稿；产出 `content_hash`。

- **Schema**：[_shared/schemas/article.schema.json](../_shared/schemas/article.schema.json)

## Trigger

- `state.current_stage == "C"` 且 B 已完成（或已选定主题）。  
- 主题输入存在（`themes/theme_candidates.json` 或等效选题文件）。  
- 无影响 C 的未决红灯；HITL 若要求 C 前审批则先等待。

## Inputs

- `runs/<id>/themes/theme_candidates.json`（及选定 `theme_id`）。  
- `templates/article/default.md`。  
- `skills/_shared/policies.md`（引用、禁用词、免责声明）。  
- `run.yaml`：`lang`, `target_words`（若存在）。
- **若存在**：`runs/<id>/raw/notes/*-raw.md`（由 [`article.research`](../article.research/SKILL.md) 约定的 **last30days** 完整调研落盘）及 `source_digest.md` / `research_trace.md`。成稿须消化其中的**可引用事实与争议点**，并映射到 `citations[]`；不得无视已提供的近因材料而仅写泛化套话。

## Outputs

- `runs/<id>/articles/article.json`：`article_id`, `body_md`, `outline[]`, `citations[]`, `last_factcheck_note`, `content_hash`。  
- 可选：`runs/<id>/articles/article.md`。  
- 更新：
  - `state.artifacts["C"]`
  - `state.last_successful_hashes.article_hash`
  - `manifest.files["C.article"]`
  - `events`（`start/done|error`）

## Idempotency

- 依据 `theme_id + template + constraints` 计算输入哈希；未变化可 `no_op`。  
- `content_hash` 与上次一致时，不触发下游失效。

## Invalidation

- `article_hash` 变化时，默认失效 D/E/F。  
- 失效必须同步更新 `state.completed`、`manifest` 并写 `event=invalidate`。

## Failure / Retry

- `retryable_error`：模型临时失败、上下文窗口超限可重试。  
- `fatal`：无法满足最小 schema、引用严重缺失且不可补齐。  
- 失败写入 `state.errors[]`，保留可复核中间稿（若存在）。

## QC Hook

- 调用 `qa.article` 检查引用、禁用词、结构完整性。  
- `qa.article` block 时 C 不写入 `completed[]`。

---

## 文章质量标准（全局简化版）

### 核心标准（强制，所有内容）

**1. 准确性**：事实准确、引用准确、无误导  
**2. 清晰性**：逻辑清晰、表达清晰、术语有解释  
**3. 原创性**：无抄袭、有自己的分析  

**4. 禁止的陈词滥调**（5 个）：
- 十字路口
- 拭目以待
- 值得期待
- 重要意义
- 关键中的关键

### 推荐做法（非强制，但推荐）

**让文章更好的 3 个技巧**：
1. **用具体代替抽象**（如"凌晨 3 点"而非"深夜"）
2. **追问 1 个"为什么"**（如"为什么是现在？"）
3. **加入 1 个具体人物**（如"德黑兰的一位老人说"）

### 质量检查

**模型驱动评判**（推荐）：
```bash
python tools/material/llm_material_judge.py <素材文件>
```

**人工评审**（仅深度报道、热点解析）：
- 用语义理解评判素材质量
- 提供具体的改进建议和改写示例
- 通过标准：总体评分≥70 分

**模型驱动理念**：
- 类似图片渲染：提示词 → 模型 → 图片
- 素材评判：素材 → 模型 → 评判 + 建议 + 改写
- 用语义理解，而非关键词匹配

---

## 互联网素材搜索（重要）⭐

**核心理念**：互联网就是最好的素材库

**搜索指南**：见 `docs/搜索提示词指南.md`

**搜索流程**：
1. **明确需求**（5 分钟）
   - 需要普通人故事？→ 搜索"事件 + 普通人 + 说"
   - 需要历史对比？→ 搜索"事件 + 历史 + 对比"
   - 需要深度分析？→ 搜索"事件 + 专家 + 分析"

2. **广泛搜索**（15 分钟）
   - 每个类型搜索 10-20 个结果
   - 打开 5-10 个最有希望的链接

3. **品味筛选**（10 分钟）
   - 用 AI 工具检查素材质量
   - 选出 3-5 个高质量素材

4. **创造性改写**（15 分钟）
   - 不要直接复制
   - 模仿结构和表达方式
   - 加入自己的独特视角

**AI 辅助**：
```bash
# 素材质量评判
python tools/material/llm_material_judge.py <素材文件>

# 表达多样性评判
python tools/material/llm_expression_judge.py <口播稿文件>

# 口播稿质量评判
python tools/material/llm_script_quality.py <口播稿文件>
```

**优秀示例**：见 `docs/文章优秀示例.md`

## 推荐方案（GitHub 调研吸收）

- 使用“提纲 -> 段落扩写 -> 引用对齐 -> 事实复核”四步生成。  
- 所有关键结论都应能映射到 `citations[]`，避免无来源断言。  
- 对不确定结论打上“待核实”并在 `last_factcheck_note` 说明。

参考仓库/集合：
- `Cartus/Automated-Fact-Checking-Resources`
- `HITsz-TMG/awesome-llm-attributions`

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
