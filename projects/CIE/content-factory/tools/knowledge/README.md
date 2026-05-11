# 跨 Run 知识索引工具

**目标**: 建立跨 run 的知识图谱，实现经验自动传递和复用

---

## 📁 文件结构

```
tools/knowledge/
├── README.md                      # 本文档
├── update_run_index.py            # 更新索引工具
└── search_runs.py                 # 语义检索工具（待实现）

memory/
├── run_index.json                 # 跨 run 索引（主文件）
└── run_index.example.json         # 示例模板
```

---

## 🔧 使用方法

### ✅ 更新索引（run 完成后）

```bash
# 基本用法
python tools/knowledge/update_run_index.py --run-dir runs/2026-04-11_canteen-guobao-tangcu-liji

# 指定仓库根目录
python tools/knowledge/update_run_index.py \
  --run-dir runs/2026-04-11_canteen-guobao-tangcu-liji \
  --repo-root /path/to/content-factory

# 指定索引路径
python tools/knowledge/update_run_index.py \
  --run-dir runs/2026-04-11_canteen-guobao-tangcu-liji \
  --index-path memory/my_run_index.json
```

**功能**:
- 自动提取 run 的关键信息（主题、评分、工作流、经验教训）
- 追加到 `memory/run_index.json`
- 更新统计数据（总 run 数、平均评分、最常用工作流等）

---

### ✅ 查询索引（待实现）

```bash
# 按主题检索
python tools/knowledge/search_runs.py --query "美食摄影"

# 按工作流检索
python tools/knowledge/search_runs.py --workflow comfyui_qwen_image

# 按评分过滤
python tools/knowledge/search_runs.py --min-rating 4.0

# 获取最相关 run 的前 3 个
python tools/knowledge/search_runs.py --query "食堂文化" --top-k 3
```

**输出**:
```json
{
  "query": "美食摄影",
  "results": [
    {
      "run_id": "2026-04-11_canteen-guobao-tangcu-liji",
      "rating": 4.5,
      "themes": ["食堂饮食文化", "锅包肉 vs 糖醋里脊"],
      "photography_workflow": "comfyui_qwen_image",
      "key_learnings": ["ComfyUI Qwen Image 正确工作流..."],
      "relevance_score": 0.92
    }
  ]
}
```

---

## 📊 索引结构

### `memory/run_index.json`

```json
{
  "version": "1.0",
  "created_at": "2026-04-11T00:00:00Z",
  "updated_at": "2026-04-11T00:00:00Z",
  "runs": [
    {
      "run_id": "2026-04-11_canteen-guobao-tangcu-liji",
      "created_at": "2026-04-11T08:00:00Z",
      "themes": ["食堂饮食文化", "锅包肉 vs 糖醋里脊"],
      "domain": "高校与单位食堂 / 东北与鲁式快餐语境下的荤甜口菜肴",
      "rating": {
        "overall": 4.5,
        "article": 5,
        "deck": 5,
        "video": 4,
        "comments": ["配图非常精美，专业摄影写真质量"]
      },
      "key_learnings": [
        "ComfyUI Qwen Image 正确工作流：CLIPLoader + VAELoader + CheckpointLoader + EmptySD3LatentImage",
        "摄影提示词结构：Professional + 主体 + 灯光 + 构图 + 色彩 + 8k"
      ],
      "assets": {
        "photography_workflow": "comfyui_qwen_image",
        "photography_style": "realistic_food_photography",
        "tts_model": "mlx-qwen3-tts-1.7b",
        "video_duration_sec": 245
      },
      "artifacts": {
        "storyboard_photography": "runs/2026-04-11_canteen-guobao-tangcu-liji/storyboards/storyboard_photography.json",
        "asset_manifest": "runs/2026-04-11_canteen-guobao-tangcu-liji/assets/asset_manifest.json",
        "human_feedback": "runs/2026-04-11_canteen-guobao-tangcu-liji/qc/human_feedback.json"
      },
      "tags": ["美食摄影", "ComfyUI", "Qwen Image", "写实风格", "食堂文化"]
    }
  ],
  "statistics": {
    "total_runs": 2,
    "avg_rating": 4.25,
    "most_used_workflow": "comfyui_qwen_image",
    "most_used_style": "realistic_food_photography",
    "common_tags": ["美食摄影", "工作流", "ComfyUI"]
  }
}
```

---

## 🔄 自动化集成

### ✅ 在 orchestrator 中自动引用

**场景 1: 主题筛选（B 阶段）**
```python
# 读取 memory/run_index.json
# 检索相似主题的历史 run
# 参考其 score_explanation 和评分
```

**场景 2: 文章撰写（C 阶段）**
```python
# 在"延伸阅读"段落引用高评分相关 run
# 例如："关于 AI Agent 的更多案例，可参考 run demo_run"
```

**场景 3: 配图生成（D 阶段）**
```python
# 复用高评分 run 的 photography_workflow 和 photography_style
# 例如：使用 comfyui_qwen_image + realistic_food_photography
```

---

## 📈 统计指标

### 自动计算的指标

| 指标 | 说明 | 计算方式 |
|------|------|----------|
| `total_runs` | 总 run 数 | `len(runs)` |
| `avg_rating` | 平均评分 | `sum(rating) / count` |
| `most_used_workflow` | 最常用工作流 | 出现频率最高的 workflow |
| `most_used_style` | 最常用风格 | 出现频率最高的 style |
| `common_tags` | 常见标签 | Top 5 高频 tags |

---

## 🎯 使用场景

### ✅ 场景 1: 启动新 run 时

```bash
# 查看历史 run 统计
cat memory/run_index.json | python3 -m json.tool

# 了解最常用的工作流和风格
# 决定本次 run 的技术选型
```

### ✅ 场景 2: 主题筛选遇到困难

```bash
# 检索相似主题的历史 run
python tools/knowledge/search_runs.py --query "食堂文化"

# 参考高评分 run 的 score_explanation
# 理解为什么选这个主题
```

### ✅ 场景 3: 配图风格选择困难

```bash
# 查看最常用的摄影风格
cat memory/run_index.json | grep "photography_style"

# 复用成功的风格
# realistic_food_photography（最常用）
```

### ✅ 场景 4: run 完成后

```bash
# 更新索引
python tools/knowledge/update_run_index.py --run-dir runs/2026-04-11_canteen-guobao-tangcu-liji

# 贡献经验给社区
# 下次 run 自动受益
```

---

## 🔮 未来扩展

### 待实现功能

1. **语义检索** (`search_runs.py`)
   - 使用 embedding 计算主题相似度
   - 支持多关键词检索
   - 按评分、时间、工作流过滤

2. **自动推荐**
   - 基于当前 run 主题推荐历史相关 run
   - 推荐最佳工作流和风格
   - 推荐延伸阅读

3. **可视化**
   - run 时间线
   - 评分趋势图
   - 工作流使用分布

4. **跨 run 对比**
   - 多 run 并排对比
   - 质量改进追踪
   - 复利曲线可视化

---

## 📚 关联文档

- [BEST_PRACTICES.md](../../BEST_PRACTICES.md) - 最佳实践库
- [IMPROVEMENT-TRACKER.md](../../IMPROVEMENT-TRACKER.md) - 改进点 7
- [docs/archive/planning-retrospectives/复利计划-v1 完成总结.md](../../docs/archive/planning-retrospectives/复利计划-v1%20完成总结.md) - 复利计划总结（归档）
- [skills/orchestrator/SKILL.md](../../skills/orchestrator/SKILL.md) - 编排说明（含跨 run 引用）

---

**最后更新**: 2026-04-11  
**维护人**: Content Factory Team
