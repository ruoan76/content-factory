# Bear Notes 集成调研报告

_调研时间：2026-03-26 15:55 PDT_

---

## 📊 问题诊断

### 核心问题
**OpenClaw 的 `bear-notes` 技能依赖 `grizzly CLI`，但该项目已从 GitHub 消失。**

---

## 🔍 调研结果

### 1. Grizzly CLI 状态
- **GitHub 项目**: `github.com/tylerwince/grizzly` 
- **状态**: ❌ **已删除/归档**（搜索返回 0 结果）
- **原因**: 未知（可能作者放弃维护）
- **影响**: OpenClaw bear-notes 技能无法使用

### 2. Bear URL Scheme 测试

#### ✅ 可用功能（通过 `bear://` URL）
| 功能 | URL Scheme | 状态 |
|------|-----------|------|
| 创建笔记 | `bear://x-callback-url/createNote?title=X&text=Y` | ✅ 可用 |
| 添加标签 | `bear://x-callback-url/createNote?...&tags=work,inbox` | ✅ 可用 |
| 搜索标签 | `bear://x-callback-url/openTag?name=inbox` | ✅ 可用 |
| 搜索关键词 | `bear://x-callback-url/searchTerm?term=xxx` | ✅ 可用 |
| 打开笔记 | `bear://x-callback-url/openNote?id=NOTE_ID` | ⚠️ 需 ID |

#### ❌ 不可用功能
| 功能 | 原因 |
|------|------|
| 读取笔记内容 | URL scheme 不支持返回内容 |
| 列出所有笔记 | 无对应 URL scheme |
| 获取笔记 ID | 无 API 可查询 |
| 修改现有笔记 | 需要 Bear API Token（grizzly 专用） |
| 管理标签列表 | 需要 Bear API Token |

---

## 🔑 Bear API Token 问题

### Grizzly 使用的认证方式
```bash
# grizzly 需要 Bear API Token
echo "YOUR_TOKEN" > ~/.config/grizzly/token
```

### Token 获取方式
1. 打开 Bear → Help → API Token
2. 复制 Token
3. 保存到配置文件

### 问题
- ✅ Token 可以获取
- ❌ 但 **grizzly 工具已消失**，无法使用 Token
- ❌ Bear **没有官方 CLI 工具**

---

## 💡 解决方案

### 方案 A: 使用 URL Scheme（当前可用）✅

**优点**:
- 立即可用，无需额外工具
- 支持创建、搜索、打开笔记

**缺点**:
- 无法读取笔记内容
- 无法列出笔记
- 无法修改现有笔记
- 单向操作（只能打开 Bear，不能返回数据）

**实现示例**:
```bash
# 创建笔记
open "bear://x-callback-url/createNote?title=会议记录&text=内容"

# 搜索标签
open "bear://x-callback-url/openTag?name=work"

# 搜索关键词
open "bear://x-callback-url/searchTerm?term=OpenClaw"
```

---

### 方案 B: 使用 AppleScript（部分功能）⚠️

**测试**:
```applescript
tell application "Bear"
    -- 可以控制应用，但功能有限
end tell
```

**优点**:
- macOS 原生支持
- 无需额外工具

**缺点**:
- Bear 的 AppleScript 支持有限
- 无法读取笔记内容
- 无法获取笔记列表

---

### 方案 C: 直接读取 Bear 数据库（高级）⚠️

**位置**:
```
~/Library/Group Containers/94UG9N95QF.net.shinyfrog.bear/Data/database.sqlite
```

**优点**:
- 可以读取所有笔记
- 可以搜索内容

**缺点**:
- 需要 SQLite 知识
- 数据库格式可能变化
- Bear 运行时可能锁定数据库
- 非官方支持，有风险

**测试**:
```bash
sqlite3 ~/Library/Group\ Containers/94UG9N95QF.net.shinyfrog.bear/Data/database.sqlite \
  "SELECT ztitle FROM zsfnote LIMIT 10;"
```

---

### 方案 D: 等待 OpenClaw 更新技能（推荐）⏳

**建议 OpenClaw 团队**:
1. 移除对 grizzly 的依赖
2. 实现 URL scheme 基础功能
3. 或者开发新的 Bear CLI 工具

**临时方案**:
- 使用飞书文档（已完全集成）
- 使用 URL scheme 创建笔记

---

### 方案 E: 开发替代工具（长期）🔧

**选项**:
1. **自己开发 grizzly 替代品**
   - 使用 Bear URL scheme + AppleScript
   - 开源贡献给社区

2. **使用其他笔记应用**
   - Notion（有官方 API）
   - Obsidian（本地 Markdown，无 API 限制）
   - Craft（有 API）

---

## 📋 功能对比

| 功能 | Grizzly (已消失) | URL Scheme | AppleScript | 数据库 |
|------|-----------------|------------|-------------|--------|
| 创建笔记 | ✅ | ✅ | ⚠️ | ❌ |
| 读取内容 | ✅ | ❌ | ❌ | ✅ |
| 修改笔记 | ✅ | ❌ | ❌ | ⚠️ |
| 删除笔记 | ✅ | ❌ | ❌ | ⚠️ |
| 列出笔记 | ✅ | ❌ | ❌ | ✅ |
| 搜索标签 | ✅ | ✅ | ❌ | ✅ |
| 管理标签 | ✅ | ❌ | ❌ | ✅ |
| 稳定性 | ❌ (已消失) | ✅ | ✅ | ⚠️ |

---

## 🎯 推荐方案

### 短期（现在）
**使用 URL Scheme** 进行基础操作：
- 创建笔记
- 搜索标签
- 打开笔记

### 中期（1-2 周）
**选项 1**: 向 OpenClaw 提交 issue，请求更新 bear-notes 技能

**选项 2**: 使用飞书文档代替（已完全集成）

**选项 3**: 切换到 Obsidian（本地 Markdown，易集成）

### 长期
**开发或等待替代工具**

---

## 🔧 临时实现（URL Scheme）

创建脚本 `~/bin/bear-cli.sh`:

```bash
#!/bin/bash
# Bear CLI using URL schemes

case $1 in
    create)
        title="$2"
        text="$3"
        tags="$4"
        url="bear://x-callback-url/createNote?title=$title&text=$text"
        [ -n "$tags" ] && url="$url&tags=$tags"
        open "$url"
        ;;
    search)
        term="$2"
        open "bear://x-callback-url/searchTerm?term=$term"
        ;;
    tag)
        name="$2"
        open "bear://x-callback-url/openTag?name=$name"
        ;;
    *)
        echo "用法：bear-cli {create|search|tag} [args]"
        exit 1
        ;;
esac
```

---

## 📝 结论

**问题根源**: grizzly CLI 项目消失，导致 OpenClaw bear-notes 技能无法工作。

**当前最佳方案**: 
1. 使用 URL Scheme 进行基础操作（创建、搜索）
2. 使用飞书文档作为主要笔记工具（已完全集成）
3. 等待 OpenClaw 更新技能或开发替代工具

**建议**: 向 OpenClaw 社区反馈此问题，推动技能更新。

---

_参考链接_:
- Bear URL Scheme: `bear://x-callback-url/...`
- OpenClaw bear-notes skill: `/opt/homebrew/lib/node_modules/openclaw/skills/bear-notes/SKILL.md`
- Grizzly (已消失): `github.com/tylerwince/grizzly`
