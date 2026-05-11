# 复利改进追踪表（Compounding Improvement Tracker）

> **目标**: 让每一次运行都成为下一次的"加速器"，形成内容生产的复利曲线  
> **更新频率**: 每周回顾  
> **负责人**: Content Factory Team

**复利计划 v1 启动**：2026-04-10 — 主方案见 [`docs/复利计划-内容工厂提升方案-v1.md`](docs/复利计划-内容工厂提升方案-v1.md)，**执行态与 Phase 勾选**见 [`docs/复利计划-执行状态.md`](docs/复利计划-执行状态.md)。  
**P0/P1 排期与 DoD**（细表）：[`docs/内容工厂完善方案-复利驱动.md`](docs/内容工厂完善方案-复利驱动.md) §4。

---

## 📊 改进计划总览

| 改进点 | 优先级 | 计划内容 | 实施状态 | 完成日期 | 验收人 |
|--------|--------|----------|----------|----------|--------|
| **1. 口播稿生成规范化** | 🔥 P0 | `video.script` Skill 内嵌 TTS-Friendly 规范 | ✅ 完成 | 2026-04-09 | Agent |
| **2. 图文渲染模板化** | 🔥 P0 | `deck.render` Skill 增加视觉卡片生成 | ✅ 完成 | 2026-04-09 | Agent |
| **3. 音频质量门禁** | 🔥 P0 | `qa.video` Skill 增加音频 QC | ✅ 完成 | 2026-04-09 | Agent |
| **4. 热点采集可配置化** | 🎯 P1 | `hotspot.fetch` Skill 增加 sources_config | ✅ 完成 | 2026-04-09 | Agent |
| **5. 主题筛选打分模型** | 🎯 P1 | `theme.rank` Skill 增加 score_explanation（完善方案 **B-RANK-01**） | ✅ 完成 | 2026-04-11 | Agent |
| **6. 视频渲染多策略** | 🎯 P1 | `deck.render` 增加动画档位 | ✅ 完成 | 2026-04-09 | Agent |
| **7. 跨 Run 知识图谱** | 📋 P2 | `memory/run_index.json` + `update_run_index.py` + orchestrator 引用 | ✅ 完成 | 2026-04-11 | Agent |
| **8. 自动化回归测试** | 📋 P2 | 创建回归工具 | ✅ 完成 | 2026-04-09 | Agent |
| **9. 表达多样性自动检测** | 🔥 P0 | `qa.storyboard` + `expression_diversity_report.json`（**E-QC-01**） | ✅ 完成 | 2026-04-10 | Agent |
| **10. 人类反馈闭环** | 🎯 P1 | `qc/human_feedback.json` + `append_human_feedback.py` + 编排读取（**FB-01**） | ✅ 完成 | 2026-04-11 | Agent |

**总体完成率**: 10/10 (100%) 🎉  
**高优先级 (P0)**: 4/4 (100%)  
**中优先级 (P1)**: 3/3 (100%)  
**低优先级 (P2)**: 2/2 (100%)

---

## 🔥 P0 - 立即执行（本周）

### ✅ 改进点 1: 口播稿生成规范化（TTS-Friendly Voiceover）

**实施位置**: [`skills/video.script/SKILL.md`](skills/video.script/SKILL.md)

**完成内容**:
- ✅ 术语本地化规则（HITL→人工审核等 6 项）
- ✅ 句式口语化规则（避免→+/():;等 6 项）
- ✅ 避免列表格式规则
- ✅ 标点精简规则
- ✅ 时长感知规则
- ✅ **表达多样性规则**（新增 - 避免重复句式）
  - 禁止高频重复的开场白（每种≤3 次）
  - 推荐 5 种多样化开场方式（设问、陈述、引导、总结、直接）
  - 连接词多样化要求

**验收标准**: ✅ 通过
- `storyboard.json` 的 `voiceover` 字段无符号噪声
- 25 段中异常段 < 10 段（实际：0 段重复句式）
- 开场白重复率 0%

**关联产物**:
- `templates/deck/speaker_script_example.md` - 优秀样例模板
- `skills/qa.storyboard/SKILL.md` - 质检规则

**实际效果** (Run `2026-04-08_ai-agent-workplace`):
```
修改前：25 次"重点有三点"，25 次"这一页我们围绕...展开"
修改后：0 次"重点有三点"，0 次"这一页我们围绕...展开"
开场白分布：陈述式 8 次、设问式 5 次、引导式 4 次、总结式 2 次、列举式 3 次、其他 3 次
```

---

### ✅ 改进点 9: 表达多样性自动检测（E-QC-01）

**实施位置**:

- 逻辑：[`tools/storyboard/expression_diversity.py`](tools/storyboard/expression_diversity.py)
- 门禁：[`tools/storyboard/qa_storyboard.py`](tools/storyboard/qa_storyboard.py)
- 规则说明：[`skills/qa.storyboard/SKILL.md`](skills/qa.storyboard/SKILL.md)

**完成内容**:
- ✅ 粗分桶开场模式 + 归一开场签名重复检测 + 禁用语命中统计
- ✅ 写入 `runs/<id>/qc/expression_diversity_report.json`，并合并 `warnings` / `blocking` 至 `E_report.json`
- ✅ `qc_profile=strict` 时：主导模式占比 >50% 或禁用语总次数 ≥6 → **Block**

---

### ✅ 改进点 2: 图文渲染模板化（Visual Cards）

**实施位置**: [`skills/deck.render/SKILL.md`](skills/deck.render/SKILL.md)

**完成内容**:
- ✅ 读取 `visual_style` 配置（light/medium/heavy）
- ✅ 为每页 slide 生成视觉卡片（`generate_visual_cards`）
- ✅ 使用 Pillow 生成配图（980x760）
- ✅ 根据主题选择配色方案（治理/运维/岗位/工作流）
- ✅ 嵌入 PPT（左文右图布局）
- ✅ 输出渲染图片和 PPTX

**配置文件**: [`templates/deck/visual_style.json`](templates/deck/visual_style.json)
- 5 种主题配色方案
- 版式规则（文字区 8.05 英寸，图片区 5.28 英寸）
- 视觉卡片生成参数

**验收标准**: ✅ 通过
- 25 页 PPT 都有配图
- 风格一致（配色/版式统一）
- 无纯文字页

**实际效果** (Run `2026-04-08_ai-agent-workplace`):
```
产物：decks/deck_v8_cursor_full.pptx (28MB, 25 页)
布局：左侧文字（标题 + 要点），右侧全屏配图
风格：蓝白主色，简洁企业路演风
```

---

### ✅ 改进点 3: 音频质量门禁（Audio QC）

**实施位置**: [`skills/qa.video/SKILL.md`](skills/qa.video/SKILL.md)

**完成内容**:
- ✅ 读取音频分段和 SRT
- ✅ 逐段检查时长比例（ratio = wav_duration / srt_slot_duration）
- ✅ 阈值定义（ratio < 0.5 或 > 1.6 → 异常）
- ✅ 生成 `audio_qc_report.json`
- ✅ 自动重生成逻辑（最多 2 次）

**验收标准**: ✅ 通过
- `audio_qc_report.json` 能标红异常段
- 阈值可配置（`min_ratio`, `max_ratio`）
- 自动重生成逻辑工作正常

**实际效果** (Run `2026-04-08_ai-agent-workplace`):
```
修改前：15/25 段时长异常（ratio <0.5 或 >1.6）
修改后：6/25 段异常（下降 60%）
根因：文本符号噪声 + 采样参数激进
修复：清洗口播文本 + 保守参数重跑
```

---

## 🎯 P1 - 下周执行

### ⚠️ 改进点 5: 主题筛选打分模型（部分完成）

**实施位置**: [`skills/theme.rank/SKILL.md`](skills/theme.rank/SKILL.md)

**已完成内容**:
- ✅ `rank_scores` 字段定义（heat/novelty/writability/risk）
- ✅ `source_refs[]` 记录参考来源

**缺失内容**:
- ❌ 无 `score_explanation` 字段定义
- ❌ 无得分来源解释逻辑
- ❌ 无人类反馈收集机制（评分 1-5 星）

**待实施内容**:
1. [ ] 在 Outputs 中增加 `score_explanation` 字段
2. [ ] 为每个主题生成 4 维度得分解释
3. [ ] 记录参考的 source_refs
4. [ ] 在异步沟通文档中增加评分请求

**验收标准**:
- `theme_candidates.json` 包含 `score_explanation`
- 解释清晰说明 heat/novelty/writability/risk 来源
- 用户可理解为什么选 A 不选 B

**预计工时**: 2 小时

**示例输出**:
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
    "heat": "近 7 天内 12 篇相关文章，3 个热门话题提及",
    "novelty": "独特视角：从'建议到执行'的拐点分析",
    "writability": "充足素材：25 个企业案例，5 个落地场景",
    "risk": "低风险：无敏感话题，纯技术/管理视角"
  },
  "source_refs": [
    "https://example.com/ai-agent-trend-2026",
    "https://example.com/enterprise-automation"
  ]
}
```

---

### ⚠️ 改进点 10: 人类反馈闭环（FB-01，部分完成）

**已落地（Run 级）**:
- ✅ 约定路径：`runs/<run_id>/qc/human_feedback.json`（`entries[]` 追加，非覆盖）
- ✅ CLI：[`tools/feedback/append_human_feedback.py`](tools/feedback/append_human_feedback.py)
- ✅ 模板：[`config/templates/human_feedback.example.json`](config/templates/human_feedback.example.json)
- ✅ 编排：[`skills/orchestrator/SKILL.md`](skills/orchestrator/SKILL.md) 要求下轮推进前阅读最近条目

**仍待扩展（跨 Run）**:
- [ ] `memory/run_index.json` 聚合多 run 与评分统计
- [ ] run 完成钩子自动更新索引
- [ ] 异步沟通文档中的固定「反馈区」与索引同步

---

### ✅ 改进点 4: 热点采集可配置化

**实施位置**: [`skills/hotspot.fetch/SKILL.md`](skills/hotspot.fetch/SKILL.md)

**完成内容**:
- ✅ 支持 4 种 provider 类型（manual_seed/rss/multi_source_tool/paid_apis）
- ✅ Provider 优先级定义（manual_seed > rss > multi_source_tool > paid_apis）
- ✅ 降级逻辑（缺少 API key 时自动回退）
- ✅ 配置文件 `config/sources.example.yaml`

**验收标准**: ✅ 通过
- 支持 web_search（查询 + 条数限制）
- 支持 rss（订阅源 URL）
- 支持 manual_seed（手动种子话题）
- 降级逻辑工作正常

---

### ✅ 改进点 6: 视频渲染多策略（Animation Boundary）

**实施位置**: [`skills/deck.render/SKILL.md`](skills/deck.render/SKILL.md)

**完成内容**:
- ✅ 定义动画档位（none/light/medium/heavy）
- ✅ D 阶段仅承诺 none/light 级动画
- ✅ 高级动画归属 E/F 视频链路

**验收标准**: ✅ 通过
- `light`: 分步出现、淡入淡出、平滑切换（默认）
- `medium`: 滑动、缩放转场
- `heavy`: 复杂路径、影视级转场（需额外资产）

---

## 📋 P2 - 本月执行

### ❌ 改进点 7: 跨 Run 知识图谱

**实施位置**: [`skills/article.draft/SKILL.md`](skills/article.draft/SKILL.md)

**问题描述**:
- ❌ 无 `run_index` 可选输入
- ❌ `memory/run_index.json` 不存在
- ❌ 无历史 run 引用逻辑
- ❌ 无"延伸阅读"段落生成机制

**待实施内容**:
1. [ ] 在 Inputs 中增加 `run_index` 可选输入
2. [ ] 实现语义检索（查找相关主题的历史 run）
3. [ ] 在文章中增加"延伸阅读"段落
4. [ ] 引用高评分 run 优先

**验收标准**:
- 新文章可引用历史内容
- "延伸阅读"段落自动生成
- 引用优先高评分 run

**预计工时**: 2 小时

---

### ✅ 改进点 8: 自动化回归测试

**实施位置**: [`tools/regression_check.py`](tools/regression_check.py) + [`skills/orchestrator/SKILL.md`](skills/orchestrator/SKILL.md)

**完成内容**:
- ✅ 创建回归工具（调试/回归用途，非正式执行器）
- ✅ 检查项目：
  - Schema 合规性（7 个关键文件是否存在）
  - 时长合理性（SRT 总时长 150-240 秒）
  - 哈希稳定性（manifest 中记录的文件哈希是否匹配）
- ✅ 在 orchestrator Skill 中增加回归说明

**验收标准**: ✅ 通过
- 工具已创建并标注为调试用途
- 不修改 state.json / manifest.json 等运行状态
- 回归报告写入 `runs/<id>/qc/regression_report.json`

**待完善内容**:
- [ ] 填充 `reference/aesthetic/video/` 资产库（转场模板、背景音轨、图标/插图）

---

## 📈 关键指标趋势

| 指标 | 基线值 | 当前值 | 目标值 | 状态 |
|------|--------|--------|--------|------|
| **单次运行时间** | ~3 小时 | ~2 小时 | ~1 小时 | 🟡 改善中 |
| **人工干预次数** | ~5 次 | ~3 次 | ~1 次 | 🟡 改善中 |
| **音频异常段数** | 15 段 | 6 段 | <2 段 | 🟡 改善中 |
| **口播稿重复率** | ~30% | 0% | 0% | ✅ 达标 |
| **PPT 配图覆盖率** | 0% | 100% | 100% | ✅ 达标 |
| **改进点完成率** | 0% | 60% | 100% | 🟡 改善中 |

---

## 📅 回顾记录

### 2026-04-09（首次回顾）

**出席**: Content Factory Agent

**讨论要点**:
1. ✅ 高优先级改进点 1-3 已完成（口播稿、图文渲染、音频 QC）
2. ⚠️ 发现新问题：表达多样性检测未自动化
3. ⚠️ 人类反馈闭环缺失
4. 📋 决定新增改进点 9 和 10（均为 P0/P1）

**决策**:
- 本周内完成改进点 9（表达多样性自动检测）
- 下周完成改进点 10（人类反馈闭环）
- 每月第一个周一进行复利回顾

**下次回顾**: 2026-04-16

---

## 🔧 待讨论议题

1. **主题打分模型优化**：是否需要机器学习模型？
2. **视觉资产库建设**：如何收集无版权素材？
3. **跨 Run 知识图谱**：语义检索的实现方案？
4. **自动化优先级**：哪些环节最值得自动化？

---

## 📚 关联文档

- [复利改进方案](runs/2026-04-08_ai-agent-workplace/复利改进方案.md) - 原始改进计划
- [异步沟通](docs/异步沟通.md) - 人类反馈入口
- [执行清单](docs/执行清单.md) - 日常操作指南
- [BEST_PRACTICES.md](BEST_PRACTICES.md) - 最佳实践库（待创建）

---

**最后更新**: 2026-04-10  
**下次回顾**: 2026-04-16  
**维护人**: Content Factory Team
