# QA 工具模型驱动改造计划

**创建日期**: 2026-04-12  
**作者**: Content Factory Team  
**目标**: 用语义理解替代硬编码规则

---

## 一、现状分析

### 当前 QA 工具清单

| 工具 | 类型 | 当前实现 | 问题 |
|------|------|----------|------|
| `qa_deck.py` | 质量检查 | 硬编码规则 | ❌ 无语义理解 |
| `qa_video.py` | 质量检查 | 硬编码规则 | ❌ 无语义理解 |
| `qa_storyboard.py` | 质量检查 | 硬编码规则 | ❌ 无语义理解 |
| `check_cinematography_quality.py` | 质量检查 | 硬编码规则 | ❌ 无语义理解 |
| `expression_diversity.py` | 质量检查 | 硬编码规则 | ❌ 无语义理解 |
| `check_content_flow.py` | 质量检查 | 硬编码规则 | ❌ 无语义理解 |
| `llm_material_judge.py` | 质量检查 | **模型驱动** | ✅ 语义理解 |

### 共同问题

**所有硬编码规则工具的问题**：
1. ❌ **没有语义理解**
   - 只能匹配关键词
   - 无法理解上下文
   - 无法识别反例

2. ❌ **建议抽象**
   - "加入具体细节"
   - 但不知道应该加入什么具体细节

3. ❌ **无法提供示例**
   - 只能指出问题
   - 不能展示如何改进

4. ❌ **维护成本高**
   - 需要不断更新规则
   - 规则越来越多
   - 规则之间可能冲突

---

## 二、改造方案

### 核心理念

**从**："硬编码规则"  
**到**："模型驱动评判"

**从**："指出问题"  
**到**："提供建议 + 示例"

**从**："多个工具"  
**到**："统一接口"

### 统一接口设计

**输入**：
- 待检查的内容（文本/JSON）
- 检查类型（质量/多样性/逻辑等）

**输出**（JSON）：
```json
{
  "total_score": 75,
  "dimension_scores": {...},
  "issues": [...],
  "suggestions": [...],
  "examples": [...]
}
```

### 改造优先级

| 优先级 | 工具 | 改造难度 | 价值 |
|--------|------|----------|------|
| **P0** | `qa_deck.py` | 中 | 高 |
| **P0** | `qa_storyboard.py` | 中 | 高 |
| **P1** | `qa_video.py` | 高 | 中 |
| **P1** | `expression_diversity.py` | 低 | 高 |
| **P2** | `check_cinematography_quality.py` | 中 | 中 |
| **P2** | `check_content_flow.py` | 中 | 中 |

---

## 三、具体改造方案

### P0: `qa_deck.py` 改造

**当前功能**：
- 检查 PPT 结构完整性
- 检查视觉契约字段
- 检查信息密度

**改造后**：
```python
#!/usr/bin/env python3
"""模型驱动的 PPT 质量评判工具"""

import sys
from pathlib import Path

JUDGE_PROMPT = """你是一位资深的 PPT 编辑。

请评判以下 PPT 的质量：

{content}

评判维度（每个 0-20 分）：
1. 结构完整性：有标题、要点、视觉描述
2. 视觉具体性：有具体的视觉描述，不是抽象概念
3. 信息密度：每页信息量适中，不过载
4. 表达清晰：要点清晰，不是陈词滥调
5. 独特性：有独特视角，不是人云亦云

输出 JSON 格式：
{
  "total_score": 75,
  "dimension_scores": {...},
  "issues": [...],
  "suggestions": [...],
  "examples": [...]
}
"""

def judge_deck(deck_content: str) -> dict:
    """用模型评判 PPT 质量"""
    # 调用模型 API
    # 返回评判结果
    pass
```

**优势**：
- ✅ 用语义理解评判
- ✅ 提供具体建议
- ✅ 展示改进示例

---

### P0: `qa_storyboard.py` 改造

**当前功能**：
- 检查分镜结构
- 检查口播稿格式
- 检查时长匹配

**改造后**：
```python
#!/usr/bin/env python3
"""模型驱动的分镜质量评判工具"""

JUDGE_PROMPT = """你是一位资深的视频编辑。

请评判以下分镜的质量：

{content}

评判维度：
1. 叙事连贯性：场景之间有逻辑联系
2. 情感节奏：有起伏，不是平铺直叙
3. 视觉想象：能想象出画面
4. 口播质量：口语化，不是书面语
5. 深度追问：有深度思考

输出 JSON 格式：
{
  "total_score": 75,
  "dimension_scores": {...},
  "issues": [...],
  "suggestions": [...],
  "rewritten_scene": "改写示例"
}
"""
```

**优势**：
- ✅ 理解叙事连贯性
- ✅ 评判情感节奏
- ✅ 提供改写示例

---

### P1: `expression_diversity.py` 改造

**当前功能**：
- 检查口播稿开头模式多样性
- 硬编码分类规则

**改造后**：
```python
#!/usr/bin/env python3
"""模型驱动的表达多样性评判工具"""

JUDGE_PROMPT = """你是一位资深的写作教练。

请评判以下口播稿的表达多样性：

{content}

评判维度：
1. 开头多样性：不重复使用相同开头
2. 句式变化：有长句、短句、疑问句等
3. 连接词丰富：不使用相同的连接词
4. 独特表达：有独特的表达方式
5. 避免陈词：不使用陈词滥调

输出 JSON 格式：
{
  "diversity_score": 80,
  "repeated_patterns": [...],
  "suggestions": [...],
  "alternative_expressions": [...]
}
"""
```

**优势**：
- ✅ 理解表达多样性
- ✅ 识别重复模式
- ✅ 提供替代表达

---

## 四、实施步骤

### 阶段 1: P0 工具改造（1 周）

**第 1-2 天**：改造 `qa_deck.py`
- 设计评判提示词
- 实现模型调用
- 测试和调优

**第 3-4 天**：改造 `qa_storyboard.py`
- 设计评判提示词
- 实现模型调用
- 测试和调优

**第 5 天**：集成测试
- 测试新工具
- 更新文档
- 清理旧工具

### 阶段 2: P1 工具改造（1 周）

**第 1-3 天**：改造 `qa_video.py`
**第 4-5 天**：改造 `expression_diversity.py`

### 阶段 3: P2 工具改造（1 周）

**第 1-3 天**：改造 `check_cinematography_quality.py`
**第 4-5 天**：改造 `check_content_flow.py`

---

## 五、统一工具设计

### 最终架构

```
tools/material/
  └── llm_judge.py (统一入口)
      ├── judge_deck(...)
      ├── judge_storyboard(...)
      ├── judge_video(...)
      ├── judge_expression(...)
      └── judge_cinematography(...)

tools/qa/
  └── (保留 check_content_flow.py，但改用模型驱动)
```

### 统一调用方式

```bash
# PPT 质量评判
python tools/material/llm_judge.py deck <deck_file>

# 分镜质量评判
python tools/material/llm_judge.py storyboard <storyboard_file>

# 视频质量评判
python tools/material/llm_judge.py video <video_manifest_file>

# 表达多样性评判
python tools/material/llm_judge.py expression <script_file>
```

---

## 六、预期效果

| 维度 | 改造前 | 改造后 | 提升 |
|------|--------|--------|------|
| **评判准确** | ❌ 机械匹配 | ✅ 语义理解 | 本质提升 |
| **建议价值** | ❌ 抽象建议 | ✅ 具体示例 | 本质提升 |
| **维护成本** | ❌ 高（更新规则） | ✅ 低（优化提示词） | -70% |
| **用户体验** | ❌ 工具感 | ✅ 对话感 | 本质提升 |
| **可扩展性** | ❌ 低（加规则） | ✅ 高（改提示词） | 本质提升 |

---

## 七、风险与缓解

### 风险 1: 模型调用失败

**缓解**：
- 添加重试机制
- 提供离线降级方案
- 缓存评判结果

### 风险 2: 评判速度慢

**缓解**：
- 异步评判
- 批量评判
- 优化提示词长度

### 风险 3: 评判标准不一致

**缓解**：
- 统一提示词模板
- 定期校准
- 人工抽检

---

## 八、成功标准

### 技术指标

- ✅ 所有 P0/P1/P2 工具完成改造
- ✅ 评判准确率 > 90%
- ✅ 响应时间 < 5 秒
- ✅ 用户满意度 > 4.5/5

### 用户体验指标

- ✅ 建议具体，可操作
- ✅ 示例有帮助
- ✅ 评判合理，可理解
- ✅ 界面友好，易使用

---

**最后更新**: 2026-04-12  
**维护人**: Content Factory Team  
**下次审查**: 2026-04-19
