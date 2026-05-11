# Skill: `video.script`

**阶段**：E

分镜与口播；`slide_ref` 对齐 `slide_id`；初始 `duration_sec`。

- **Schema**：[_shared/schemas/storyboard.schema.json](../_shared/schemas/storyboard.schema.json)

## Trigger

- `state.current_stage == "E"` 且 **D 与 G 已完成**（`decks/speaker_script.md` 已存在且为口播真源）。  
- 输入 `decks/slides.json` 存在，且可解析 `deck_hash`。  
- **目录约定**：写入 `storyboards/storyboard.json` 前，`runs/<id>/storyboards/` 必须已存在；若不存在须先 `mkdir -p`（或运行 `python tools/run/ensure_run_layout.py --run-dir runs/<id>`）再落盘。  
- 无影响 E 的未决红灯，HITL 如要求分镜审批则先等待。

## Inputs

- **`runs/<id>/decks/speaker_script.md`（必需）**：口播正文真源；`storyboard.json` 中 `scenes[].voiceover` 须与之对齐，不得仅用幻灯片要点另写一套替代文章口径。  
- **`runs/<id>/articles/article.md`（必需）**：全文信息参考，写分镜时核对信息完整性。  
- `runs/<id>/decks/slides.json`：页级结构、`slide_id` / `slide_ref` 绑定与 `deck_hash`。  
- `run.yaml`：`timing_mode`, `target_video_length_sec`, `lang`。  
- 可选：语气/风格约束（来自异步沟通文档）。
- 可选：`runs/<id>/raw/notes/*-raw.md`（last30days 调研包，见 [`article.research`](../article.research/SKILL.md)）：分镜节奏与强调点应与其中**已被正文采纳**的论据一致，避免口播/分镜引入正文未支撑的新断言。
- **可选：`tts_params` 配置**（用于后续 TTS 阶段）：
  - `temperature` (默认 0.45)
  - `repetition_penalty` (默认 1.3)
  - `top_k` (默认 20)
  - `top_p` (默认 0.85)
  - `chunk_max_chars` (默认 40)

## Outputs

- `runs/<id>/storyboards/storyboard.json`，含：
  - `deck_hash`
  - `scenes[]`（`scene_id`, `slide_ref`, `voiceover`, `duration_sec`, `caption_lines[]`, `audio_alignment`）
- 更新：
  - `state.artifacts["E"]`
  - `manifest.files["E.storyboard"]`
  - `events`（`start/done|error`）

## Idempotency

- `speaker_script + slides + timing_mode + 时长约束` 的输入哈希不变时可 `no_op`。  
- 若仅文案微调但 `deck_hash` 不变，可 `partial_success` 并保留可审计差异说明。

## Invalidation

- E 输出变化时，失效 F。  
- 写入 `event=invalidate` 并更新 `state.completed` / `manifest`。

## Failure / Retry

- `retryable_error`：模型暂时不可用、上下文拼装失败可恢复。  
- `fatal`：`slide_ref` 无法对齐、关键字段缺失。  
- 失败写 `state.errors[]`，并结束本轮。

## QC Hook

- 调用 `qa.storyboard` 检查 `slide_ref` 合法性、空口播、时长偏差。  
- `qa.storyboard` block 时 E 不写入 `completed[]`。

## 推荐方案（GitHub 调研吸收）

- **口播文本**以 `speaker_script.md` + `article.md` 为准；`slides.json` 提供**版式与 `slide_ref` 结构**，用于逐页/逐景对齐，而非口播初稿来源。  
- 统一 `timing_mode`，推荐 `audio_master`；初始时长仅作估算。  
- 每个 `scene` 必须绑定合法 `slide_ref`，避免合成阶段错位。

---

### LLM 提示词模板（口播稿生成）⭐

**角色设定**:
```
你是一位专业的演讲撰稿人，擅长将枯燥的技术内容转化为生动有趣的演讲。
你的观众是普通观众，不是专家，所以要用通俗易懂的语言。
```

**写作要求**（必须遵守）:

**1. 情感化**（每 3 页至少 1 次）:
```
疑问句引发思考：
- "这意味着什么？"
- "你准备好了吗？"
- "核心差异在哪里？"

感叹句强调重点：
- "这是一个巨大的机会！"
- "这改变了游戏规则！"
- "这太令人兴奋了！"

情感词汇：
- "令人兴奋"、"挑战巨大"、"机遇前所未有"
- "关键"、"重要"、"颠覆性"
```

**2. 故事化**（每 5 页至少 1 个案例）:
```
具体公司案例：
- "比如某公司使用了这个工具，效率提升了 300%"
- "某知名企业在采用后，成本降低了 50%"

用户故事：
- "一位创作者分享说，这个工具让他每天节省 2 小时"
- "有用户告诉我，这是他们用过的最好用的工具"

场景描述：
- "想象一下，你只需要输入一行指令，剩下的全部自动完成"
- "试想，如果你的工作可以自动化 80%，你会做什么？"
```

**3. 金句创作**（至少 3 个金句贯穿全文）:
```
对比型：
- "不是 AI 取代人，而是会用 AI 的人取代不会用的人"
- "从被动执行到主动规划，这是工作方式的根本转变"

洞察型：
- "真正的机会不在于技术本身，而在于如何用技术解决问题"
- "本质上，这不是工具升级，而是思维升级"

行动型：
- "现在就开始，不要等技术成熟，不要等别人成功"
- "不要等待完美，先开始，再完善"
```

**4. 数据解释**（有数据必须解释）:
```
❌ 错误示范：
"增长率 16.2%"

✅ 正确示范：
"增长率 16.2%，这意味着每 6 年翻一番"
"25 亿美元的市场规模，相当于整个电影产业的大小"
"10 倍效率提升，也就是说，原来 10 天的工作，现在 1 天就能完成"
```

**5. 记忆点**（每页至少 1 个记忆点）:
```
类比：
- "就像智能手机改变了通讯一样"
- "这就像是内容创作领域的工业革命"

比喻：
- "这是内容创作的'iPhone 时刻'"
- "这是一个分水岭，从此以后，世界分为 AI 和非 AI"

数字记忆点：
- "3 个关键"、"5 个步骤"、"10 倍效率"
- "一个核心，两个基本点，三个关键"
```

---

### 口播稿生成规范（TTS-Friendly Voiceover）

**目的**: 在生成口播稿时就避免 TTS 退化问题，从源头保证音频质量。

**生成规则**（模型必须遵守）:

1. **术语本地化**（生成时直接使用口语表达）:
   - 不用 `HITL` → 用 `人工审核`
   - 不用 `CRM` → 用 `客户关系系统`
   - 不用 `I&O` → 用 `运维与运营`
   - 不用 `Runbook` → 用 `标准处置手册`
   - 不用 `SLA` → 用 `服务等级`
   - 不用 `KPI` → 用 `关键指标`

2. **句式口语化**（避免书面符号）:
   - 不用 `→` 箭头 → 用 `，` 或 `然后`
   - 不用 `+` 号 → 用 `和` 或 `与`
   - 不用 `/` 斜杠 → 用 `、` 顿号
   - 不用 `（）` 括号 → 改为逗号分隔的插入语
   - 不用 `：` 冒号 → 用 `，` 或改写句式
   - 不用 `；` 分号 → 用 `。` 分成两句

3. **避免列表格式**:
   - 不用 `1) 2) 3)` 或 `①②③` → 用 `第一、第二、第三` 或 `首先、其次、最后`
   - 不用 `-` 或 `•` 列表符 → 用连贯的段落叙述

4. **标点精简**:
   - 不连续使用多个逗号（如 `，，，`）
   - 每句话末尾加 `。`（完整句子）
   - 单句长度控制在 40 字以内（避免 TTS 断句困难）

5. **时长感知**（可选增强）:
   - 按 `语速 5 字/秒` 估算口播时长
   - 若 `duration_sec` 不足，主动精简内容

6. **表达多样性**（避免重复句式）:
   
   **禁止高频重复的开场白**（每种在 25 页中 ≤ 3 次）:
   - ❌ "这一页我们围绕...展开"
   - ❌ "重点有三点"
   - ❌ "分别是..."
   
   **推荐使用多样化开场**（轮换使用）:
   - ✅ 设问式："...在哪里？"、"为什么...？"、"核心差异是什么？"
   - ✅ 陈述式："核心变化有三点"、"关键在于..."、"主要看..."
   - ✅ 引导式："来看..."、"看一个...示例"、"我们来看..."
   - ✅ 总结式："小结一下"、"总结一下"、"概括来说"
   - ✅ 直接式：直接开始讲解内容，不加套话
   
   **连接词多样化**:
   - 使用"第一、第二、第三"代替"1) 2) 3)"
   - 使用"首先、其次、最后"增加层次感
   - 使用"同时"、"另外"、"此外"等过渡词

**输出格式**:
- `storyboard.json` 的 `scenes[].voiceover` 字段已经是清洗后的口语版本
- `scenes[].caption_lines` 保持原要点（用于字幕）
- **不再需要** `tts_clean.srt`（因为口播稿已经是 TTS-Friendly）

**默认参数模板**（传递给 TTS 阶段）:
```yaml
temperature: 0.45
repetition_penalty: 1.3
top_k: 20
top_p: 0.85
chunk_max_chars: 40
```

**MVP 验收标准**:
- `storyboard.json` 的 `voiceover` 字段无符号噪声（无 `→+/():;` 等）
- 25 段中时长异常段（ratio <0.5 或 >1.6）<10 段
- 口播稿朗读流畅，无书面语感

参考实践：
- FFmpeg 字幕/转码流水线模式（行业标准）

- **质检联动**：`qa.storyboard` 检查 `slide_ref`、空口播、时长偏差。  
- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
