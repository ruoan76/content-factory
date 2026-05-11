# Skill: `qa.storyboard`

**阶段**: E-QC（E 阶段的质量门禁）

**目标**: 检查分镜质量，包括口播表达多样性、镜头语言完整性、时长合理性

---

## Trigger

- `state.current_stage == "E"` 且分镜已生成
- `runs/<id>/storyboards/storyboard.json` 存在且可读
- 调用 `qa_gate --stage E` 时自动触发

---

## Inputs

- `runs/<id>/storyboards/storyboard.json`
- `config/defaults.yaml`: `qc_profile`（minimal/standard/strict）
- **可选**: `runs/<id>/qc/human_feedback.json`（历史反馈参考）
- **可选扩展禁用语**：`config/qa/shared_opening_bans.yaml` → `repeated_template_phrases`（与口播门禁 `qa_speaker_content` 共用，合并进 `expression_diversity` 扫描）

---

## Outputs

- `runs/<id>/qc/E_report.json`（总报告）
- `runs/<id>/qc/expression_diversity_report.json`（表达多样性专项报告）
- 更新:
  - `state.errors[]`（若有 blocking 问题）
  - `state.pending_tasks[]`（若需修复）
  - `qa_gate` 的 `checks` 列表

---

## 检查项

### ✅ 1. 表达多样性检测（E-QC-01，改进点 9）

**问题根源**:
- 口播稿高频重复句式（如 25 次"重点有三点"、25 次"这一页我们围绕...展开"）
- 开场白单一（全部使用陈述式）
- 连接词重复（频繁使用"首先/其次/最后"）

**检测规则**:

```python
# 统计开场模式频次
opening_patterns = {
    "设问式": r"^(为什么 | 如何 | 哪几 | 什么)",
    "陈述式": r"^(各位好 | 今天 | 我们)",
    "引导式": r"^(来看 | 看一个 | 我们来看)",
    "总结式": r"^(小结 | 总结 | 概括)",
    "列举式": r"^(这是 | 议程 | 分)",
    "因果式": r"^(由于 | 因为 | 所以)",
    "对比式": r"^(与 | 相比 | 差异)"
}

# 计算主导模式占比
dominant_ratio = max(counts.values()) / total_scenes

# 检查禁用语（内置 + shared_opening_bans.yaml 追加）
banned_phrases = [
    "重点有三点",
    "这一页我们围绕",
    "展开来说",
    "主要有以下"
]
```

仓库内 **额外** 短语见 `config/qa/shared_opening_bans.yaml`，运行时与内置列表合并。

**阈值**:
- `qc_profile=minimal`: 仅 warning，不 block
- `qc_profile=standard`: 主导模式占比 >50% → warning
- `qc_profile=strict`: 主导模式占比 >50% **或** 禁用语总次数 ≥6 → **block**

**输出示例**:
```json
{
  "stage": "E",
  "expression_diversity": {
    "passed": true,
    "opening_mode_distribution": {
      "设问式": 8,
      "陈述式": 5,
      "引导式": 4,
      "总结式": 2,
      "列举式": 3,
      "其他": 3
    },
    "dominant_mode_ratio": 0.32,
    "banned_phrase_hits": {
      "重点有三点": 0,
      "这一页我们围绕": 0,
      "展开来说": 2,
      "主要有以下": 1
    },
    "total_banned_count": 3
  },
  "warnings": ["禁用语'展开来说'出现 2 次，建议优化"],
  "blocking": false
}
```

**修复建议**:
- 使用 7 种开场白轮换（设问/陈述/引导/总结/列举/因果/对比）
- 每种开场白使用 ≤3 次
- 避免高频禁用语

**详见**: [BEST_PRACTICES.md](../../BEST_PRACTICES.md#-口播稿写作规范)

---

### ✅ 2. 镜头语言完整性检查

**问题根源**:
- 分镜只有简单的 `camera: pan/zoom` 描述
- 缺乏专业摄影术语（光圈、灯光、构图）
- 导致图片生成质量不稳定

**检查规则**:

```python
required_fields = [
    "camera",           # 镜头运动
    "motion_intensity", # 运动强度
    "beat_points"       # 节奏点
]

optional_enhanced_fields = [
    "photography_prompt",    # 专业摄影提示词
    "cinematography"         # 详细镜头语言
]

# cinematography 子字段
cinematography_fields = [
    "aperture",       # 光圈
    "lighting",       # 灯光
    "composition",    # 构图
    "color_palette",  # 色彩
    "style"           # 风格
]
```

**阈值**:
- `qc_profile=minimal`: 仅检查 `required_fields`
- `qc_profile=standard`: 检查 `required_fields` + 至少 1 个 `optional_enhanced_fields`
- `qc_profile=strict`: 全部字段完整，且 `cinematography` 包含 ≥3 个子字段

**输出示例**:
```json
{
  "stage": "E",
  "cinematography_completeness": {
    "passed": true,
    "scenes_with_required_fields": 16,
    "total_scenes": 16,
    "scenes_with_photography_prompt": 16,
    "scenes_with_cinematography": 16,
    "avg_cinematography_fields": 5.2
  },
  "warnings": [],
  "blocking": false
}
```

**修复建议**:
- 为每个场景生成 `photography_prompt`（专业摄影提示词）
- 添加 `cinematography` 对象（包含光圈/灯光/构图/色彩/风格）
- 使用标准模板（见 `skills/deck.render/SKILL.md`）

**详见**: [BEST_PRACTICES.md](../../BEST_PRACTICES.md#-镜头语言增强规范)

---

### ✅ 3. 时长合理性检查

**问题根源**:
- 口播时长与分镜槽位不匹配
- 某段口播过长导致视频超时
- 某段口播过短导致画面空白

**检查规则**:

```python
# 计算每段口播预估时长（5 字/秒）
estimated_duration = len(voiceover) / 5.0

# 与分镜槽位时长对比
ratio = estimated_duration / duration_sec

# 阈值
if ratio < 0.5 or ratio > 1.6:
    # 异常：过短或过长
```

**输出示例**:
```json
{
  "stage": "E",
  "duration_reasonability": {
    "passed": true,
    "total_scenes": 16,
    "outlier_scenes": [
      {
        "scene_id": "scene-03",
        "voiceover_length": 120,
        "estimated_duration": 24.0,
        "slot_duration": 30.0,
        "ratio": 0.8,
        "issue": "口播偏短，建议补充内容或缩短槽位"
      }
    ],
    "avg_ratio": 0.95
  },
  "warnings": ["scene-03 口播偏短"],
  "blocking": false
}
```

---

## QC Profile 说明

| Profile | 检查强度 | Blocking 条件 | 适用场景 |
|---------|----------|--------------|----------|
| **minimal** | 仅基础检查 | 无 blocking | 快速原型、内部测试 |
| **standard**（默认） | 完整检查 | 严重问题 blocking | 正式 run、交付物 |
| **strict** | 严格检查 | 任何问题 blocking | 高质量要求、对外发布 |

**配置位置**: `config/defaults.yaml` 的 `qc_profile`

---

## 人类反馈参考（FB-01）

**若存在** `runs/<id>/qc/human_feedback.json`：

1. **读取最近 1-3 条反馈**（按 `recorded_at` 倒序）
2. **检查是否提及口播/分镜问题**
3. **若有**，在本轮检查中重点关注
4. **修复后**，在反馈中记录

**示例**:
```json
// human_feedback.json
{
  "feedback_entries": [
    {
      "stage": "E",
      "rating": 3,
      "comment": "口播在第 3 段有些卡顿，建议优化句式长度。",
      "recorded_at": "2026-04-10T12:00:00Z"
    }
  ]
}

// 本轮检查重点关注 scene-03 的口播长度和句式
```

---

## 失败处理

- **表达多样性不通过**: 重写口播稿，使用 7 种开场白轮换
- **镜头语言不完整**: 补充 `photography_prompt` 和 `cinematography`
- **时长不合理**: 调整口播文案或分镜槽位
- **人类反馈提及问题**: 优先修复并记录

---

## 成功案例

### ✅ Run `2026-04-11_canteen-guobao-tangcu-liji`

**检查结果**:
- ✅ 表达多样性：主导模式占比 32%（<50%），禁用语 0 次
- ✅ 镜头语言：16/16 场景包含 `photography_prompt` 和 `cinematography`
- ✅ 时长合理性：16/16 场景 ratio 在 0.5-1.6 范围内
- ✅ 人类反馈：无负面反馈

**详见**: `runs/2026-04-11_canteen-guobao-tangcu-liji/qc/E_report.json`

---

## 关联文档

- [BEST_PRACTICES.md](../../BEST_PRACTICES.md) - 口播稿写作规范、镜头语言规范
- [IMPROVEMENT-TRACKER.md](../../IMPROVEMENT-TRACKER.md) - 改进点 9（表达多样性检测）
- [docs/archive/planning-retrospectives/复利回顾-2026-04-11.md](../../docs/archive/planning-retrospectives/复利回顾-2026-04-11.md) - 本轮改进总结（归档）

---

**最后更新**: 2026-04-11（新增表达多样性检测、镜头语言检查）  
**维护人**: Content Factory Team
