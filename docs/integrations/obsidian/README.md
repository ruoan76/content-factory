# Obsidian 集成文档

_最后更新：2026-03-26_

---

## 📁 文档列表

| 文档 | 说明 | 日期 |
|------|------|------|
| `integration.md` | Obsidian 集成方案 | 2026-03-26 |

---

## 🎯 为什么选择 Obsidian？

### 对比 Bear Notes

| 特性 | Bear | Obsidian |
|------|------|----------|
| 数据存储 | 专有数据库 | ✅ 本地 Markdown |
| API 访问 | ❌ 需要 grizzly | ✅ 直接读写文件 |
| 平台 | 仅 Apple | ✅ 全平台 |
| 价格 | 订阅制 | ✅ 免费 |
| 集成难度 | ❌ 高 | ✅ 低 |

---

## ✅ 集成状态

- **仓库位置**：`~/Documents/Obsidian/ruoan/knowledge1/`
- **CLI 工具**：`workspace/scripts/obsidian-cli.sh`
- **状态**：✅ 已激活可用

---

## 🔧 可用功能

- ✅ 创建笔记
- ✅ 读取笔记
- ✅ 编辑笔记
- ✅ 搜索笔记
- ✅ 列出笔记
- ✅ 今日笔记
- ✅ 快速记录

---

## 📝 使用示例

```bash
# 创建笔记
obsidian create "标题" "内容" "#标签"

# 读取笔记
obsidian read "标题"

# 搜索
obsidian search "关键词"

# 今日笔记
obsidian daily

# 快速记录
obsidian inbox "想法内容"
```

---

## 🔗 相关文档

- Bear 集成问题：`../bear/README.md`
- 技能清单：`../../skills/inventory.md`

---

_Obsidian 本地 Markdown 笔记集成方案_
