# 记忆规则

_创建时间：2026-04-03_  
_最后更新：2026-04-03_

---

## 🧠 核心原则

**Text > Brain** 📝 —— 能写下来的就不要靠脑子记

---

## 📁 记忆系统架构

```
记忆系统
├── OpenClaw memory/        # AI 会话记忆
│   ├── memory/YYYY-MM-DD.md  # 日常笔记（原始记录）
│   └── MEMORY.md             # 长期记忆（提炼精华）
│
└── Obsidian/               # 人类知识管理
    ├── 00-inbox/           # 快速收集
    ├── 10-daily/           # 每日笔记
    ├── 20-projects/        # 项目笔记
    ├── 40-resources/       # 参考资料
    └── 90-archive/         # 归档
```

---

## 🎯 记录规则

### 何时记录

#### ✅ 必须记录

1. **用户明确要求**
   - "记住这个"、"记下来"、"保存"
   
2. **重要决策**
   - 项目方向、技术方案、配置变更
   
3. **学习成果**
   - 调研报告、技术文档、竞品分析
   
4. **项目进展**
   - 里程碑、问题及解决、总结
   
5. **配置变更**
   - 新工具、API Key、工作流
   
6. **错误教训**
   - 踩坑记录、解决方案

#### ❌ 无需记录

- 临时信息（很快过时）
- 官方文档已有内容
- 敏感信息（密码、隐私）

---

## 📋 存放位置

### OpenClaw memory/

| 文件 | 用途 | 更新频率 |
|------|------|---------|
| `memory/YYYY-MM-DD.md` | 日常会话记录 | 每天 |
| `MEMORY.md` | 长期记忆提炼 | 每周回顾 |

### Obsidian

| 内容类型 | 位置 | 标签 |
|---------|------|------|
| 日常会话 | `10-daily/YYYY-MM-DD.md` | `#daily` |
| 项目文档 | `20-projects/项目名.md` | `#project/xxx` |
| 调研报告 | `40-resources/主题-survey.md` | `#research/xxx` |
| 快速想法 | `00-inbox/时间戳.md` | `#inbox` |
| 配置说明 | `40-resources/config-xxx.md` | `#config` |
| 经验教训 | `40-resources/lessons.md` | `#lesson-learned` |

---

## 🔄 记忆流程

### 日常流程

```
早上：
  → OpenClaw 读取 MEMORY.md + memory/昨日笔记
  → Obsidian daily 创建今日笔记

会话中：
  → 重要信息 → memory/YYYY-MM-DD.md
  → 详细文档 → Obsidian 对应目录

晚上：
  → 整理 Obsidian inbox
  → 回顾今日笔记
```

### 每周回顾

```
1. 阅读本周 memory/YYYY-MM-DD.md
2. 提炼精华到 MEMORY.md
3. 删除过时信息
4. 整理 Obsidian 项目文档
```

---

## 💡 最佳实践

### 1. 会话记录

**OpenClaw memory/YYYY-MM-DD.md**:
```markdown
# 2026-04-03 工作记录

## 项目
- Cognee 调研：完成克隆和配置
- last30days 技能：已集成
- Codex 配置：百炼模型

## 决策
- 目录管理规范：projects/research/skills 分类
- Obsidian 集成：使用 CLI 工具

## 待办
- [ ] 完成 Cognee 测试
- [ ] 整理调研文档
```

### 2. 项目文档

**Obsidian 20-projects/**:
```markdown
# Cognee 项目

_创建：2026-04-03_

---

## 目标
评估 Cognee 作为知识引擎的可行性

## 进展
- 2026-04-03: 完成克隆和配置
- 2026-04-03: 本地模型测试（部分完成）

## 文档
- [[Cognee 配置报告]]
- [[Cognee 测试报告]]

## 待办
- [ ] 完成 embedding 测试
- [ ] 编写使用文档

---

#project/cognee #research
```

### 3. 调研报告

**Obsidian 40-resources/**:
```markdown
# Cognee 调研报告

_调研时间：2026-04-03_
_来源：GitHub trending_

---

## 核心功能
- 向量搜索 + 图数据库
- 持续学习反馈
- 本地部署

## 测试结果
- ✅ LLM 正常（Ollama）
- ⚠️ Embedding 受阻（HuggingFace 超时）

## 建议
- 使用 OpenAI API 完成测试
- 或切换到其他框架

---

#research/cognee #AI #知识图谱
```

---

## 📊 记忆统计

### OpenClaw memory/

| 文件 | 大小 | 最后更新 |
|------|------|---------|
| MEMORY.md | ~5KB | 2026-04-03 |
| memory/2026-04-02.md | ~3KB | 2026-04-02 |
| memory/2026-04-03.md | 自动创建 | 每天 |

### Obsidian

| 目录 | 文件数 | 说明 |
|------|--------|------|
| 00-inbox/ | 0 | 待整理 |
| 10-daily/ | 自动 | 每日笔记 |
| 20-projects/ | 按项目 | 项目文档 |
| 40-resources/ | 按主题 | 参考资料 |

---

## 🔗 相关文档

- AGENTS.md：OpenClaw 工作规则
- TOOLS.md：本地工具配置
- Obsidian 集成：`integration.md`
- 使用规则：`usage-rules.md`

---

_记忆规则，持续优化_
