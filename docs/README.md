# Docs 目录索引

_最后更新：2026-04-02_

---

## 📁 目录说明

本目录存放**专题文档**（调研报告、集成方案、技能文档等）。

**日常笔记**存放在 `memory/` 目录。

---

## 📂 目录结构

```
docs/
├── README.md                    # 本索引
├── integrations/                # 集成方案
│   ├── README.md               # 集成文档索引
│   ├── bear/                   # Bear Notes 集成
│   │   ├── README.md
│   │   ├── research.md         # Bear 集成调研
│   │   └── status.md           # Bear 集成状态
│   └── obsidian/               # Obsidian 集成
│       ├── README.md
│       └── integration.md      # Obsidian 集成方案
└── skills/                      # 技能文档
    ├── README.md               # 技能文档索引
    ├── inventory.md            # 技能清单
    └── status.md               # 技能状态
```

---

## 📊 文档清单

### 集成方案 (integrations/)

| 文档 | 位置 | 日期 | 说明 |
|------|------|------|------|
| Bear 调研 | `integrations/bear/research.md` | 2026-03-26 | Bear Notes 集成问题分析 |
| Bear 状态 | `integrations/bear/status.md` | 2026-03-26 | Bear 集成当前状态 |
| Obsidian 方案 | `integrations/obsidian/integration.md` | 2026-03-26 | Obsidian 集成方案 |

### 技能文档 (skills/)

| 文档 | 位置 | 日期 | 说明 |
|------|------|------|------|
| 技能清单 | `skills/inventory.md` | 2026-03-26 | 51 个核心技能详细说明 |
| 技能状态 | `skills/status.md` | 2026-03-26 | 技能激活状态检查 |

---

## 🔗 文档关系

```
技能系统调研 (2026-03-26)
    │
    ├─→ skills/status.md (发现问题)
    │       │
    │       └─→ bear-notes 技能有问题
    │               │
    │               ├─→ integrations/bear/research.md (调研)
    │               └─→ integrations/bear/status.md (状态)
    │                       │
    │                       └─→ 寻找替代方案
    │                               │
    │                               └─→ integrations/obsidian/integration.md
    │
    └─→ skills/inventory.md (技能清单)
```

---

## 📝 文档规范

### 调研报告格式

```markdown
# 调研主题

_调研时间：YYYY-MM-DD_

---

## 问题描述
...

## 调研结果
...

## 解决方案
...

## 推荐方案
...
```

### 集成方案格式

```markdown
# 集成方案：XXX

_方案时间：YYYY-MM-DD_

---

## 为什么选择 XXX
...

## 集成优势
...

## 实施步骤
...

## 使用示例
...
```

---

## 🔍 快速查找

- **按主题**：浏览对应子目录
- **按关键词**：`grep -r "关键词" docs/`
- **按日期**：查看文档头部时间戳

---

_专题文档，长期保存，定期更新_
