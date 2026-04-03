# Obsidian 使用规则

_最后更新：2026-04-03_

---

## 📝 核心原则

**Text > Brain** 📝 —— 能写下来的就不要靠脑子记

---

## 🎯 何时使用 Obsidian

### ✅ 应该记录到 Obsidian 的情况

#### 1. 用户明确要求
```
用户说："记住这个"、"记下来"、"保存一下"
→ 使用：obsidian inbox 或 obsidian create
```

#### 2. 重要决策和结论
```
- 项目方向确定
- 技术方案选择
- 配置变更
- 问题解决后总结
→ 使用：obsidian create + 对应标签
```

#### 3. 学习和调研成果
```
- 新项目调研
- 技术文档摘要
- 竞品分析
- 最佳实践总结
→ 使用：obsidian create #research/主题
```

#### 4. 项目进展
```
- 项目启动
- 里程碑完成
- 遇到的问题及解决
- 项目总结
→ 使用：obsidian create #project/项目名
```

#### 5. 配置和工具变更
```
- 新工具安装配置
- 环境变量修改
- API Key 更新
- 工作流调整
→ 使用：obsidian create + 更新 TOOLS.md
```

#### 6. 错误和教训
```
- 遇到的坑
- 解决方案
- 避免方法
→ 使用：obsidian create #lesson-learned
```

---

### ❌ 不需要记录的情况

#### 1. 临时性信息
```
- 临时查询结果
- 一次性操作
- 很快会过时的信息
```

#### 2. 已有文档覆盖
```
- 官方文档已有的内容
- 已有详细记录的操作
```

#### 3. 敏感信息
```
- 密码、密钥（除非加密存储）
- 个人隐私数据
- 第三方机密信息
```

---

## 📁 记录位置规范

### 按内容类型分类

| 内容类型 | Obsidian 位置 | 标签 | 说明 |
|---------|-------------|------|------|
| **日常会话** | `10-daily/YYYY-MM-DD.md` | `#daily` | 每天的工作记录 |
| **项目文档** | `20-projects/项目名.md` | `#project/xxx` | 项目相关笔记 |
| **调研报告** | `40-resources/主题-survey.md` | `#research/xxx` | 技术调研、竞品分析 |
| **快速想法** | `00-inbox/时间戳.md` | `#inbox` | 临时记录，待整理 |
| **配置说明** | `40-resources/config-xxx.md` | `#config` | 工具配置文档 |
| **经验教训** | `40-resources/lessons.md` | `#lesson-learned` | 踩坑记录 |
| **参考资料** | `40-resources/主题.md` | `#reference` | 外部资料整理 |
| **归档内容** | `90-archive/原名.md` | `#archive` | 完成/过时内容 |

---

## 🔄 与 OpenClaw 记忆系统的关系

### OpenClaw `memory/` vs Obsidian

| 特性 | OpenClaw memory/ | Obsidian |
|------|-----------------|---------|
| **用途** | AI 会话上下文 | 人类可读笔记 |
| **格式** | Markdown（简单） | Markdown（丰富） |
| **访问** | AI 自动读取 | 手动 + CLI |
| **组织** | 按日期 | 按主题 + 日期 |
| **双向链接** | ❌ | ✅ |
| **图谱视图** | ❌ | ✅ |

### 使用策略

```
OpenClaw memory/
├── 用于：AI 会话连续性
├── 内容：会话摘要、关键决策
└── 更新：AI 自动

Obsidian
├── 用于：人类知识管理
├── 内容：详细文档、调研、项目
└── 更新：AI + 人类协作
```

---

## 📋 记录流程

### 标准流程

```
1. 判断内容类型
   ↓
2. 选择存放位置
   ↓
3. 使用 CLI 创建
   ↓
4. 添加标签和链接
   ↓
5. （可选）更新索引
```

### 快速记录流程

```
1. obsidian inbox "内容"
   ↓
2. 定期整理 inbox
   ↓
3. 移动到对应目录
```

---

## 💡 最佳实践

### 1. 每日回顾
```bash
# 早上
obsidian daily

# 晚上整理
# 将 inbox 内容移动到正确位置
# 更新项目笔记
```

### 2. 项目文档
```markdown
# 项目名

_创建时间：YYYY-MM-DD_
_最后更新：YYYY-MM-DD_

---

## 目标


## 进展
- YYYY-MM-DD: 完成...

## 文档
- [[相关文档链接]]

## 待办
- [ ] 

---

#project/项目名
```

### 3. 调研报告
```markdown
# 调研主题

_调研时间：YYYY-MM-DD_
_来源：GitHub/官网/..._

---

## 核心发现


## 对比分析


## 建议


---

#research/主题
```

---

## 🔗 相关文档

- OpenClaw 记忆系统：`../../AGENTS.md`
- 目录管理规范：`../../AGENTS.md`
- Obsidian 集成：`integration.md`
- TOOLS.md：`../../TOOLS.md`

---

_Obsidian 使用规则，持续优化_
