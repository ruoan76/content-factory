# 集成方案文档

_最后更新：2026-04-02_

---

## 📁 子目录

| 目录 | 说明 | 文档数 |
|------|------|--------|
| `bear/` | Bear Notes 集成 | 2 篇 |
| `obsidian/` | Obsidian 集成 | 1 篇 |
| `n8n/` | n8n 自动化工作流 | 4 篇 |
| `ollama/` | Ollama 本地模型 | 1 篇 |
| `webhook/` | Webhook 配置 | 1 篇 |

---

## 📊 文档列表

### Bear Notes 集成

| 文档 | 说明 | 日期 |
|------|------|------|
| `research.md` | Bear 集成问题调研 | 2026-03-26 |
| `status.md` | Bear 集成当前状态 | 2026-03-26 |

**背景**：OpenClaw 的 `bear-notes` 技能依赖 `grizzly CLI`，但该项目已从 GitHub 消失。

**结论**：
- ✅ 可用 URL Scheme 进行基础操作
- ❌ 无法读取笔记内容
- ✅ 推荐转向 Obsidian 集成

---

### Obsidian 集成

| 文档 | 说明 | 日期 |
|------|------|------|
| `integration.md` | Obsidian 集成方案 | 2026-03-26 |

**优势**：
- ✅ 本地 Markdown 文件，直接读写
- ✅ 无需 API，无依赖
- ✅ 全平台支持
- ✅ 丰富的插件生态

**状态**：✅ 已激活可用

---

## 🔗 相关文档

- 技能清单：`../skills/inventory.md`
- 技能状态：`../skills/status.md`
- 长期记忆：`../../MEMORY.md`

---

_外部应用集成方案，按应用分类管理_
