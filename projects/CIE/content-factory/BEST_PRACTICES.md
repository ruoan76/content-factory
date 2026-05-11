# Content Factory 最佳实践库

> 目标：沉淀优秀实践，避免重复踩坑  
> 更新频率：每次 run 后发现新实践时  
> 维护人：Content Factory Team

---

## 📝 口播稿写作规范

### ✅ 多样化开场白（7 种轮换使用）

#### 1. 设问式开场（推荐指数：⭐⭐⭐⭐⭐）

**适用场景**：解释原因、对比差异、引入新概念

**示例**：
```
Copilot 和 Agent 的核心差异在哪里？Copilot 提供回答和建议，
人负责最后动作；Agent 主动规划并发起下一步...

为什么 Agent 能带来链路级效率提升？关键在于四点...

哪三类场景最容易获得收益？第一类是...
```

**效果**：引发听众好奇，增加互动感

---

#### 2. 陈述式开场（推荐指数：⭐⭐⭐⭐）

**适用场景**：开场、总结、核心观点

**示例**：
```
AI Agent 正在改写 2026 年的工作方式。核心变化有三点...

小结一下，Agent 的价值不是更聪明，而是更能办事...

落地路径分五步走。第一步...
```

**效果**：直接点明主题，简洁有力

---

#### 3. 引导式开场（推荐指数：⭐⭐⭐⭐）

**适用场景**：场景介绍、案例分析

**示例**：
```
来看第一个场景，I&O 运维的自治同事...

看一个端到端的跨系统办理示例...

我们来看第二个场景...
```

**效果**：像导游一样引导听众，增加代入感

---

#### 4. 总结式开场（推荐指数：⭐⭐⭐）

**适用场景**：过渡页、章节总结

**示例**：
```
小结一下，Agent 的价值不是更聪明，而是更能办事...

概括来说，治理加审批网关决定能否规模化...

总结一下，成功需要从四个维度度量...
```

**效果**：承上启下，强化记忆

---

#### 5. 列举式开场（推荐指数：⭐⭐⭐）

**适用场景**：目录、要点页

**示例**：
```
这是本次分享的议程。你会了解五个方面...

成功怎么度量？从四个维度来看...

现在就可以开始做三件小事。第一...
```

**效果**：清晰列举，便于理解

---

#### 6. 因果式开场（推荐指数：⭐⭐⭐⭐）

**适用场景**：解释原因、分析逻辑

**示例**：
```
为什么 Agent 能带来链路级效率提升？关键在于...

治理加审批网关为什么决定能否规模化？原因是...

岗位影响为什么会变化？核心驱动是...
```

**效果**：用"为什么"引发好奇，适合解释原因

---

#### 7. 场景式开场（推荐指数：⭐⭐⭐⭐）

**适用场景**：案例、示例、故事

**示例**：
```
看一个端到端的跨系统办理示例。员工提出需求...

想象一个场景：值班工程师早上来到公司...

让我们通过一个实际案例来说明...
```

**效果**：用具体案例引入，增强代入感

---

### ❌ 应避免的重复句式

#### 高频重复（每种在 25 页中 ≤ 3 次）

```markdown
❌ "这一页我们围绕...展开"（出现 25 次 → 枯燥）
❌ "重点有三点"（出现 25 次 → 麻木）
❌ "分别是..."（出现 10+ 次 → 单调）
```

**问题**：听众会感到枯燥和混乱，注意力下降

**解决**：使用上述 7 种开场方式轮换

---

### ✅ 连接词多样化

#### 列举要点

```markdown
✅ 第一、第二、第三
✅ 首先、其次、最后
✅ 一来、二来、三来
❌ 1) 2) 3)（书面化）
❌ ①②③（视觉符号）
```

#### 递进关系

```markdown
✅ 同时
✅ 另外
✅ 此外
✅ 不仅如此
❌ +（书面符号）
```

#### 转折关系

```markdown
✅ 但是
✅ 然而
✅ 不过
✅ 相比之下
```

#### 因果关系

```markdown
✅ 因此
✅ 所以
✅ 由此可见
✅ 正因如此
```

#### 总结关系

```markdown
✅ 总之
✅ 概括来说
✅ 简而言之
✅ 总的来说
```

---

### ✅ 溯源与证据（口播不念 URL）

- **`口播正文` 禁止完整 `http://` / `https://` 链**：听众记不住，TTS 也容易念得碎、听得累。
- **可听、可核验的写法**：机构全名、考古/出版年份、整理本或报告名、章节与页码提示（如「传世本第一章」）；一句话点明「公开可查」即可。
- **链接放哪**：`articles` 参考文献、视频简介/置顶、`delivery_summary`、或本节 `**要点**` 下的备忘列表（要点不进入 TTS）。
- **与门禁对齐**：`qa_speaker_content` 会把「传世本、整理本、帛书、考古、官网、口径」等算作证据锚点，**不必**为了过分数在正文里塞网址。

### ✅ 听众向表述（禁止内部流程词入麦）

- **`口播正文` 的听众 = 视频观众**，不是项目组同事；不要出现「启动卡」「qa_gate」「异步沟通」「runs/…」「F_report」等 **工程/流程词**（详见 `config/qa/shared_opening_bans.yaml` → `internal_process_leak_substrings`；`qa_gate --stage G` 会对命中项告警）。
- **合规与预算**：写成观众能懂的一句，例如「本节目不承诺治病改运」「不涉及付费推广」；内部「红灯/预算/门禁」留在 `启动确认卡`、QC 报告与异步沟通，**不要念出来**。
- **英文站名**：除非栏目定位必须念英文，优先「维基百科相关条目」「数字古籍库」等中文说法，避免口播里中英体裁硬切。

---

### ✅ 术语本地化（TTS-Friendly）

| 英文术语 | 中文表达 | 使用场景 |
|----------|----------|----------|
| HITL | 人工审核 | 审批流程 |
| CRM | 客户关系系统 | 销售/客服 |
| I&O | 运维与运营 | IT 基础设施 |
| Runbook | 标准处置手册 | 运维流程 |
| SLA | 服务等级 | 服务质量 |
| KPI | 关键指标 | 绩效考核 |
| Agent | 智能代理/自治代理 | 首次出现用全称 |
| Copilot | 辅助驾驶/副驾驶 | 首次出现用全称 |
| workflow | 工作流/工作流程 | 通用场景 |
| governance | 治理/管控 | 管理场景 |

**规则**：
- 首次出现：用中文表达 + 英文括号（如"智能代理（Agent）"）
- 后续出现：纯中文表达
-  caption_lines 可保留英文（用于字幕）
-  voiceover 必须用中文（用于 TTS）

---

### ✅ 句式口语化

#### 避免书面符号

```markdown
❌ 不用 `→` 箭头 → 用 `，` 或 `然后`
示例：
  ❌ 建议→执行
  ✅ 建议，然后执行

❌ 不用 `+` 号 → 用 `和` 或 `与`
示例：
  ❌ CRM+ 工单 + 知识库
  ✅ CRM、工单和知识库

❌ 不用 `/` 斜杠 → 用 `、` 顿号
示例：
  ❌ 销售/客服/供应链
  ✅ 销售、客服、供应链

❌ 不用 `（）` 括号 → 改为逗号分隔的插入语
示例：
  ❌ I&O（运维与运营）
  ✅ I&O，也就是运维与运营

❌ 不用 `：` 冒号 → 用 `，` 或改写句式
示例：
  ❌ 核心差异：Copilot...
  ✅ 核心差异是，Copilot...

❌ 不用 `；` 分号 → 用 `。` 分成两句
示例：
  ❌ 第一点...；第二点...
  ✅ 第一点...。第二点...
```

#### 避免列表格式

```markdown
❌ 不用 `1) 2) 3)` 或 `①②③`
✅ 用 `第一、第二、第三` 或 `首先、其次、最后`

❌ 不用 `-` 或 `•` 列表符
✅ 用连贯的段落叙述
```

#### 标点精简

```markdown
✅ 每句话末尾加 `。（完整句子）`
✅ 单句长度控制在 40 字以内（避免 TTS 断句困难）
❌ 不连续使用多个逗号（如 `，，，`）
```

### ✅ 口播真源与分镜 / TTS 契约（系统规则）

1. **唯一念读源**：`decks/speaker_script.md` 中每节 `**口播正文**` 下的段落；TTS 由 `tools/tts/batch_generate.py` 的 `parse_speaker_script` 抽取，**不得**用 `storyboard.json` 里的 `voiceover` 反推为生成输入。
2. **`**要点**` 与下列表**：仅供讲者/后期备忘，**不进入 TTS**（解析遇整行 `**要点**` / `**要点**:` 即停止收集该段）。**不可把必须播出的句子只写在要点里。**
3. **改口播或改解析逻辑后**：执行 `python tools/storyboard/sync_from_speaker_script.py --run-dir runs/<run_id>`（默认同步分镜/备注/字幕；无分段音频时加 `--no-captions`），再按需 `batch_generate` → `prepare_compose_audio`（link-mlx、concat）→ `sync_durations_from_segments`，避免 `voiceover`、`speaker_notes`、`captions.srt` 与 TTS 实际文本分叉。
4. **时长表述**：`audio_master` 下成片时长以 **`qc/F_report.json` / `video_manifest.json`** 为准；页眉「总时长约 XXX 秒」与节标题「（15秒）」只表示**规划或 slot 意图**，勿与真实口播秒数简单相乘冒充交付时长。

---

## 🎨 视觉设计原则

### ✅ 配色方案（按主题选择）

#### 治理/审批/合规主题
```json
{
  "bg": [229, 242, 255],      // 浅蓝色
  "accent": [0, 102, 204],    // 强调蓝
  "dark": [15, 66, 120]       // 深蓝色
}
```
**关键词**：专业、信任、稳定

---

#### 运维/IT/基础设施主题
```json
{
  "bg": [236, 244, 250],      // 浅灰色
  "accent": [43, 108, 176],   // 技术蓝
  "dark": [26, 54, 93]        // 深蓝色
}
```
**关键词**：技术、可靠、专业

---

#### 岗位/能力/组织变革主题
```json
{
  "bg": [242, 237, 255],      // 浅紫色
  "accent": [124, 58, 237],   // 活力紫
  "dark": [76, 29, 149]       // 深紫色
}
```
**关键词**：成长、变革、创新

---

#### 工作流/协作/流程主题
```json
{
  "bg": [232, 244, 232],      // 浅绿色
  "accent": [76, 175, 80],    // 生机绿
  "dark": [27, 94, 32]        // 深绿色
}
```
**关键词**：效率、协作、流畅

---

### ✅ 版式规则

#### 左文右图布局（推荐）
```
┌─────────────────────────────────────┐
│  文字区（60%）  │  图片区（40%）    │
│  - 标题         │  - 视觉卡片       │
│  - 3-5 个要点    │  - 几何图形       │
│  - 备注（可选）  │  - 图表/数据      │
└─────────────────────────────────────┘
```

**尺寸**：
- 文字区：8.05 英寸宽
- 图片区：5.28 英寸宽
- 图片下方：图文要点卡片（70 字内）

---

#### 全屏图片布局（推荐用于完整插图）
```
┌─────────────────────────────────────┐
│                                     │
│           全屏图片                   │
│         （1920x1080）               │
│                                     │
└─────────────────────────────────────┘
```

**适用场景**：
- 封面页
- 章节过渡页
- 总结页
- 复杂流程图

---

### ✅ 视觉卡片生成参数

#### 几何图形元素
- 圆角矩形（表示模块/系统）
- 线条连接（表示流程/关系）
- 圆形/椭圆（表示角色/人员）
- 三角形（表示警告/重点）

#### 图表条数
- `light` 档：3-5 根
- `medium` 档：5-8 根
- `heavy` 档：8-12 根 + 图标

#### 页码和主题标签
- 位置：右下角
- 格式：`页码 / 总页数 | 主题标签`
- 示例：`12 / 25 | 治理框架`

---

## 🎬 动画使用指南

### ✅ 动画档位选择

#### `light` 档（默认，推荐）
**适用场景**：企业路演、正式演示

**动画类型**：
- 分步出现（bullet 逐条显示）
- 淡入淡出（场景切换）
- 平滑切换（页面过渡）

**优点**：
- 专业稳重
- 不分散注意力
- 兼容性好（PPTX/PDF 均可）

---

#### `medium` 档
**适用场景**：产品发布、培训视频

**动画类型**：
- 滑动（内容从侧边进入）
- 缩放（强调重点）
- 擦除（表示流程方向）

**优点**：
- 增加视觉吸引力
- 引导观众视线
- 适合视频合成

---

#### `heavy` 档
**适用场景**：影视级制作、展会演示

**动画类型**：
- 复杂路径（自定义运动轨迹）
- 3D 转场
- 粒子效果

**注意**：
- 需要额外资产支持
- 仅适合视频格式
- 渲染时间长

---

### ✅ 动画使用原则

#### 适度原则
```markdown
✅ 每页动画 ≤ 3 种
✅ 每个动画时长 0.5-1.5 秒
✅ 动画节奏一致（不忽快忽慢）
❌ 避免过度动画（分散注意力）
```

#### 一致性原则
```markdown
✅ 同章节动画风格统一
✅ 同类内容动画方式相同
✅ 转场效果全片一致
❌ 避免风格跳跃
```

#### 目的性原则
```markdown
✅ 动画服务于内容（强调重点、引导视线）
✅ 分步出现帮助理解复杂流程
✅ 转场区分章节
❌ 避免"为动画而动画"
```

---

## 🔍 热点采集技巧

### ✅ Provider 选择策略

#### 优先级顺序
1. **manual_seed**（手动种子）
   - 适用：有明确主题方向
   - 优点：精准、快速
   - 缺点：需要人工输入

2. **rss**（订阅源）
   - 适用：持续跟踪特定领域
   - 优点：自动化、稳定
   - 缺点：覆盖面有限

3. **multi_source_tool**（多源聚合）
   - 适用：广泛采集热点
   - 优点：全面、新颖
   - 缺点：可能需要 API key

4. **paid_apis**（付费 API）
   - 适用：商业级需求
   - 优点：实时、权威
   - 缺点：成本高

---

### ✅ 查询词设计

#### 好查询词的特征
```markdown
✅ 具体明确：`"AI Agent enterprise governance 2026"`
✅ 包含时间：`"2026"`、`"latest"`
✅ 包含场景：`"enterprise"`、`"workplace"`
✅ 使用引号：精确匹配关键短语
```

#### 避免的查询词
```markdown
❌ 过于宽泛：`"AI"`
❌ 缺少时间：`"automation"`
❌ 缺少场景：`"agent"`
❌ 歧义短语：`"work"`（可能指工作、作品、工厂等）
```

---

## 📊 主题筛选打分模型

### ✅ 四维度评分标准

#### 1. 热度（Heat）- 权重 30%
**评分依据**：
- 相关文章数量（近 7 天）
- 社交媒体提及次数
- 搜索指数趋势

**得分区间**：
- 0.8-1.0：爆款话题（>50 篇文章）
- 0.6-0.8：热门话题（20-50 篇）
- 0.4-0.6：中等热度（5-20 篇）
- 0.2-0.4：小众话题（<5 篇）

---

#### 2. 新颖性（Novelty）- 权重 25%
**评分依据**：
- 独特视角/切入点
- 首次提出的概念
- 反常识的洞察

**得分区间**：
- 0.8-1.0：全新视角（前所未有）
- 0.6-0.8：独特角度（少见但有价值）
- 0.4-0.6：常规角度（老话题新案例）
- 0.2-0.4：陈词滥调（老生常谈）

---

#### 3. 可写性（Writability）- 权重 25%
**评分依据**：
- 素材充足度（案例、数据、引用）
- 结构清晰度（能否拆分为 25 页 PPT）
- 故事性（能否讲出好故事）

**得分区间**：
- 0.8-1.0：素材丰富（>25 个案例）
- 0.6-0.8：素材充足（10-25 个案例）
- 0.4-0.6：素材一般（5-10 个案例）
- 0.2-0.4：素材匮乏（<5 个案例）

---

#### 4. 风险（Risk）- 权重 20%（反向评分）
**评分依据**：
- 敏感话题（政治、宗教、种族）
- 争议性观点
- 法律/合规风险

**得分区间**：
- 0.8-1.0：低风险（纯技术/管理）
- 0.6-0.8：较低风险（轻微争议）
- 0.4-0.6：中等风险（需要谨慎表述）
- 0.2-0.4：高风险（建议避免）

---

### ✅ 综合得分计算
```python
total_score = (
    heat * 0.30 +
    novelty * 0.25 +
    writability * 0.25 +
    (1 - risk) * 0.20  # 风险反向计分
)
```

**推荐阈值**：
- ≥ 0.75：强烈推荐（S 级）
- 0.65-0.75：推荐（A 级）
- 0.55-0.65：可考虑（B 级）
- < 0.55：不推荐（C 级）

---

## 🎯 人类反馈收集

### ✅ 评分标准（1-5 星）

#### 5 星（卓越）
- 超出预期
- 可直接使用无需修改
- 愿意推荐给他人

#### 4 星（优秀）
- 符合预期
- 仅需微调
- 整体满意

#### 3 星（良好）
- 基本符合预期
- 需要一些修改
- 可接受但有改进空间

#### 2 星（一般）
- 部分不符合预期
- 需要较多修改
- 勉强可用

#### 1 星（差）
- 完全不符合预期
- 无法使用需重做
- 非常失望

---

### ✅ 反馈模板

```markdown
## Run ID: 2026-04-08_ai-agent-workplace

**评分**: ⭐⭐⭐⭐ (4/5)

**优点**:
- 口播稿流畅自然，无重复句式
- PPT 配图精美，风格统一
- 视频节奏合理

**待改进**:
- 音频个别段落语速偏快
- 部分专业术语未解释

**建议**:
- 增加术语解释环节
- 优化音频采样参数

**是否推荐**: ✅ 是
```

---

## 📈 关键指标参考值

### ✅ 口播稿质量
- **重复率**: 0%（目标）
- **开场白多样性**: ≥ 5 种
- **术语本地化**: 100%
- **句式口语化**: 无书面符号

### ✅ 音频质量
- **异常段数**: < 2 段（25 段中）
- **平均时长**: 15-20 秒/段
- **时长偏差**: ratio 0.8-1.2

### ✅ PPT 质量
- **配图覆盖率**: 100%
- **风格一致性**: 高
- **信息密度**: 3-5 要点/页

### ✅ 视频质量
- **总时长**: 5-10 分钟
- **画音同步**: 偏差 < 0.5 秒
- **转场流畅度**: 高

---

## 📚 关联文档

- [口播稿样例模板](templates/deck/speaker_script_example.md)
- [视觉风格配置](templates/deck/visual_style.json)
- [复利改进追踪](IMPROVEMENT-TRACKER.md)
- [复利计划执行状态](docs/复利计划-执行状态.md)（与 [`docs/复利计划-内容工厂提升方案-v1.md`](docs/复利计划-内容工厂提升方案-v1.md) 配套）
- [内容工厂完善方案（复利驱动）](docs/内容工厂完善方案-复利驱动.md)
- 从 `slides.json` 到成片命令顺序：[tools/README.md — D→F 参考](tools/README.md)（搜索「D-VIS-01」）
- [异步沟通](docs/异步沟通.md)

---

---

## 📸 专业摄影写真生成规范（2026-04-11 新增）

### ✅ ComfyUI Qwen Image 工作流

**问题根源**：
- 使用 `EmptyLatentImage` 导致生成失败
- 未分离加载 CLIP/VAE/Model
- 提示词缺乏摄影专业性

**正确工作流**：

```python
# 必须使用的节点组合
workflow = {
    "1": {"class_type": "CLIPLoader", "inputs": {
        "clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors",
        "type": "qwen_image"
    }},
    "2": {"class_type": "VAELoader", "inputs": {
        "vae_name": "qwen_image_vae.safetensors"
    }},
    "3": {"class_type": "CheckpointLoaderSimple", "inputs": {
        "ckpt_name": "qwen_image_fp8_e4m3fn.safetensors"
    }},
    "4": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["1", 0]}},
    "5": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["1", 0]}},
    "6": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},  # 关键！
    "7": {"class_type": "KSampler", "inputs": {...}},
    "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["2", 0]}},
    "9": {"class_type": "SaveImage"}
}
```

**关键要点**：
1. ✅ **必须使用 `EmptySD3LatentImage`** 而非 `EmptyLatentImage`（Qwen Image 必需）
2. ✅ **分离加载**：CLIPLoader + VAELoader + CheckpointLoader
3. ✅ **摄影提示词结构**：
   - 专业术语（macro shot, shallow depth of field f/2.8, bokeh）
   - 灯光描述（golden hour, warm natural lighting）
   - 构图说明（rule of thirds, overhead flat lay）
   - 色彩调色板（warm amber, golden, natural food colors）
   - 分辨率（8k, highly detailed, photorealistic）

**示例提示词**：
```
Professional food photography, macro shot of crispy fried pork on cafeteria tray,
warm golden hour lighting from window, shallow depth of field f/2.8, bokeh background,
steam rising from hot food, golden crispy texture visible, appetizing glow,
8k resolution, highly detailed, food styling, natural cafeteria atmosphere,
warm amber and golden color palette, photorealistic, no text, no watermark
```

**参数推荐**：
- 分辨率：1280x720（平衡质量和速度）
- Steps: 30-35（高质量）
- CFG: 7.0-7.5
- 每图耗时：5-8 分钟

**工具**：`tools/image/batch_generate.py`

---

### ✅ 镜头语言增强规范

**问题根源**：
- 分镜只有简单的 `camera: pan/zoom` 描述
- 缺乏专业摄影术语
- 模型生成图片质量不稳定

**增强后的镜头语言**：

```json
{
  "scene_id": "scene-01",
  "title": "食堂窗口的甜酸政治学",
  "photography_prompt": "Professional food photography, macro shot of crispy fried pork on cafeteria tray, warm golden hour lighting from window, shallow depth of field f/2.8, bokeh background, steam rising from hot food, golden crispy texture visible, appetizing glow, 8k resolution, highly detailed, food styling, natural cafeteria atmosphere, warm amber and golden color palette, photorealistic, no text, no watermark",
  "cinematography": {
    "camera": "pan",
    "aperture": "f/2.8 shallow depth of field",
    "lighting": "warm golden hour, natural cafeteria lighting",
    "composition": "food photography magazine quality",
    "color_palette": "warm amber, golden, natural food colors",
    "style": "photorealistic 8k, highly detailed, professional food styling",
    "resolution": "8k ultra high definition"
  }
}
```

**实施位置**：
- `skills/storyboard/SKILL.md` - 增加 cinematography 字段要求
- `tools/storyboard/generate_photography_prompts.py` - 生成专业提示词

---

## 🔧 主题打分可解释性规范（2026-04-11 新增）

### ✅ score_explanation 字段

**问题根源**：
- 主题筛选只有分数没有解释
- 人类无法理解模型决策依据
- 难以调试和优化打分模型

**输出格式**：

```json
{
  "theme_id": "theme-01",
  "title": "AI Agent 如何改变 2026 年的工作方式",
  "rank_scores": {
    "heat": 0.85,
    "novelty": 0.72,
    "writability": 0.90,
    "risk": 0.15
  },
  "score_explanation": {
    "heat": "近 7 天内 12 篇相关文章，3 个热门话题提及，GitHub 趋势榜前 10",
    "novelty": "独特视角：从'建议到执行'的拐点分析，而非泛泛而谈 AI 影响",
    "writability": "充足素材：25 个企业案例，5 个落地场景，技术栈清晰",
    "risk": "低风险：无敏感话题，纯技术/管理视角，无品牌贬损"
  },
  "source_refs": [
    "https://example.com/ai-agent-trend-2026",
    "https://example.com/enterprise-automation"
  ]
}
```

**实施位置**：`skills/theme.rank/SKILL.md`

---

## 👥 人类反馈闭环规范（2026-04-11 新增）

### ✅ feedback 收集与使用

**问题根源**：
- 人工干预经验无记录
- 每次 run 重复踩坑
- 无法跨 run 传递经验

**反馈路径**：
1. **Run 级反馈**：`runs/<run_id>/qc/human_feedback.json`
2. **CLI 工具**：`python tools/feedback/append_human_feedback.py --run-dir <dir> --stage F --rating 4 --comment "..."`
3. **编排读取**：orchestrator 在下轮推进前阅读最近 1-3 条反馈

**反馈字段**：
```json
{
  "entry_id": "fb-001",
  "stage": "F",
  "rating": 4,
  "comment": "视频整体质量很好，但口播在第 3 段有些卡顿，建议重新生成 TTS。配图风格统一，很喜欢写实摄影风格。",
  "category": "video_quality",
  "recorded_at": "2026-04-11T12:00:00Z",
  "recorded_by": "human"
}
```

**使用场景**：
- 主题筛选：参考历史评分高的主题
- 口播优化：避免重复提到的问题
- 配图风格：复用成功的摄影提示词

**实施位置**：
- `tools/feedback/append_human_feedback.py`
- `config/templates/human_feedback.example.json`
- `skills/orchestrator/SKILL.md` §4a

---

**最后更新**: 2026-04-11（新增摄影写真、主题可解释性、人类反馈闭环）  
**维护人**: Content Factory Team  
**贡献方式**: 发现新最佳实践时提交 PR 更新
