# Obsidian 集成方案

_最后更新：2026-04-03_

---

## 📁 仓库位置

**主仓库**: `~/Documents/Obsidian/ruoan/knowledge1/`

**仓库名称**: `knowledge1`

---

## 📂 目录结构

```
knowledge1/
├── 00-inbox/          # 快速收集（临时笔记）
├── 10-daily/          # 每日笔记（按日期）
├── 20-projects/       # 项目笔记
├── 30-areas/          # 责任领域
├── 40-resources/      # 参考资料
└── 90-archive/        # 归档
```

---

## 🛠️ CLI 工具

**脚本位置**: `workspace/scripts/obsidian-cli.sh`

### 命令列表

| 命令 | 用法 | 说明 |
|------|------|------|
| `create` | `obsidian create "标题" "内容" "#标签"` | 创建笔记 |
| `read` | `obsidian read "标题"` | 读取笔记 |
| `search` | `obsidian search "关键词"` | 搜索笔记 |
| `list` | `obsidian list [folder]` | 列出笔记 |
| `daily` | `obsidian daily` | 创建今日笔记 |
| `inbox` | `obsidian inbox "想法内容"` | 快速记录 |

### 使用示例

```bash
# 创建项目笔记
obsidian create "Cognee 项目分析" "项目调研记录" "#project/cognee #research"

# 快速记录想法
obsidian inbox "今天想到了一个数据分析的新方法"

# 创建今日笔记
obsidian daily

# 搜索相关内容
obsidian search "AI Agent"

# 列出项目笔记
obsidian list 20-projects
```

---

## 🏷️ 标签系统

### 基础标签
- `#work` - 工作
- `#ideas` - 想法
- `#todo` - 待办
- `#meeting` - 会议
- `#daily` - 每日笔记

### 项目标签
- `#project/项目名` - 项目笔记
- `#research/主题` - 调研笔记

### 状态标签
- `#inbox` - 待处理
- `#archive` - 已归档

---

## 📝 笔记模板

### 每日笔记模板
```markdown
# YYYY-MM-DD

## 📅 日期
YYYY 年 MM 月 DD 日 星期 X

## 🎯 今日重点
1. 

## ✅ 待办事项
- [ ] 

## 📝 笔记
### 工作


### 学习


## 🌟 今日总结

### 完成的事


### 改进的地方


### 感恩的事


---

#daily #YYYY-MM-DD
```

### 项目笔记模板
```markdown
# 项目名称

_创建时间：YYYY-MM-DD_

---

## 📖 项目简介


## 🎯 目标


## 📁 目录结构


## 🚀 进展


## 📝 笔记


## ✅ 待办
- [ ] 

---

#project/项目名
```

### 调研报告模板
```markdown
# 调研主题

_调研时间：YYYY-MM-DD_

---

## 问题描述


## 调研结果


## 解决方案


## 推荐方案


---

#research/主题 #调研
```

---

## 🔄 OpenClaw 集成

### 自动记录到 Obsidian

**场景**:
- 会话记录
- 调研报告
- 项目文档
- 日常笔记

**方法**:
1. 使用 CLI 脚本直接写入
2. 通过 OpenClaw 技能调用
3. 手动复制到对应目录

### 文件组织规范

| 内容类型 | 存放位置 | 命名规则 |
|---------|---------|---------|
| 会话记录 | `10-daily/` | `YYYY-MM-DD.md` |
| 项目文档 | `20-projects/` | `项目名.md` |
| 调研报告 | `40-resources/` | `主题-survey.md` |
| 快速想法 | `00-inbox/` | `时间戳.md` |
| 归档内容 | `90-archive/` | `原名.md` |

---

## 💡 最佳实践

### 1. 每日流程
```
早上：obsidian daily → 创建今日笔记
白天：obsidian inbox → 快速记录想法
晚上：整理 inbox → 移动到对应目录
```

### 2. 项目管理
```
新项目：创建项目文件夹 → 添加项目笔记
进展：更新项目笔记 → 添加日期标记
完成：移动到 archive → 添加完成标签
```

### 3. 知识沉淀
```
收集：inbox 快速记录
整理：定期回顾 inbox
提炼：移动到对应目录
关联：添加双向链接
```

---

## 🔗 相关文档

- OpenClaw 技能：`../../skills/`
- 目录管理规范：`../../AGENTS.md`
- 记忆系统：`../../MEMORY.md`

---

_Obsidian 集成方案，持续优化_
