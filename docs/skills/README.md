# 技能文档

_最后更新：2026-03-26_

---

## 📁 文档列表

| 文档 | 说明 | 日期 |
|------|------|------|
| `inventory.md` | 51 个核心技能详细说明 | 2026-03-26 |
| `status.md` | 技能激活状态检查 | 2026-03-26 |

---

## 📊 技能统计

- **总技能数**：51 个核心技能 + 扩展技能
- **位置**：`/opt/homebrew/lib/node_modules/openclaw/skills/`

---

## 🔥 核心技能分类

### 编码与开发
- `coding-agent` - 委托编码任务
- `skill-creator` - 创建/编辑技能
- `github` - GitHub 操作

### 系统与健康
- `healthcheck` - 主机安全加固
- `node-connect` - 节点连接诊断
- `model-usage` - 模型使用分析

### 信息与搜索
- `weather` - 天气预报
- `blogwatcher` - 博客监控
- `clawhub` - ClawHub 技能市场

### 飞书套件
- `feishu-doc` - 飞书文档
- `feishu-drive` - 飞书云盘
- `feishu-wiki` - 飞书知识库

### 笔记应用
- `obsidian` - Obsidian 集成 ✅
- `bear-notes` - Bear 集成 ⚠️ (部分可用)

---

## 📝 技能状态图

```
✅ 已激活 (无需配置)
  ├─→ 飞书套件
  ├─→ 基础工具 (weather, session-logs)
  ├─→ GitHub 集成
  └─→ Obsidian
  │
⚠️ 部分可用
  ├─→ bear-notes (仅 URL scheme)
  └─→ sag (ElevenLabs, 需订阅)
  │
❌ 未配置
  ├─→ Claude Code, Codex, Pi
  └─→ Discord, iMessage, Notion
```

---

## 🔗 相关文档

- 集成方案：`../integrations/README.md`
- 长期记忆：`../../MEMORY.md`

---

_OpenClaw 技能系统文档，定期更新_
