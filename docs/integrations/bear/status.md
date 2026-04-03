# Bear Notes 技能激活状态

_更新时间：2026-03-26 15:10 PDT_

---

## ✅ 已完成

### Bear 应用
- **状态**: ✅ 已安装 (`/Applications/Bear.app`)
- **版本**: 2.7
- **运行状态**: ✅ 可启动

### OpenClaw 集成
- **技能**: `bear-notes` 已注册
- **依赖**: grizzly CLI (Bear 命令行工具)

---

## ⚠️ 待完成

### grizzly CLI 安装（遇到网络问题）

**问题**: Go 模块下载超时（GFW 限制）

**解决方案**（选一个）：

#### 方案 A: 手动下载 grizzly
1. 访问：https://github.com/tylerwince/grizzly/releases
2. 下载 `grizzly_darwin_arm64.tar.gz`
3. 解压后放到 `/usr/local/bin/grizzly`

#### 方案 B: 使用 Bear 原生 URL Scheme（无需 grizzly）
Bear 支持 x-callback-url，可以直接创建/打开笔记：

```bash
# 创建笔记
open "bear://x-callback-url/createNote?title=我的笔记&text=内容"

# 打开笔记
open "bear://x-callback-url/openNote?id=NOTE_ID"

# 搜索标签
open "bear://x-callback-url/openTag?name=work"
```

#### 方案 C: 使用 AppleScript（已验证可用）
```applescript
tell application "Bear"
    -- 可以控制 Bear 但功能有限
end tell
```

---

## 🎯 当前可用功能

### ✅ 可用（通过 URL Scheme）
- 创建新笔记
- 打开指定笔记
- 搜索标签
- 附加到现有笔记

### ❌ 不可用（需要 grizzly）
- 读取笔记内容
- 列出所有笔记
- 管理标签
- 导出 Markdown

---

## 📝 使用示例

### 创建开发笔记
```
在 Bear 中创建一个新笔记，标题是"Superpowers 集成笔记"
```

### 搜索笔记
```
打开所有带 #development 标签的笔记
```

### 记录会议
```
创建会议记录笔记，标签设为 #meeting #2026-03
```

---

## 🔄 下一步

**推荐**: 手动安装 grizzly 以获取完整功能

1. 访问 GitHub Releases: https://github.com/tylerwince/grizzly/releases
2. 下载最新版 `grizzly_darwin_arm64.tar.gz`
3. 解压并移动到 PATH:
   ```bash
   tar -xzf grizzly*.tar.gz
   sudo mv grizzly /usr/local/bin/
   chmod +x /usr/local/bin/grizzly
   ```
4. 获取 Bear Token:
   - 打开 Bear → Help → API Token → Copy Token
   - 保存：`mkdir -p ~/.config/grizzly && echo "YOUR_TOKEN" > ~/.config/grizzly/token`

---

## 🐻 Bear 最佳实践

### 标签组织
- `#development` - 开发笔记
- `#meeting` - 会议记录
- `#ideas` - 想法收集
- `#todo` - 待办事项

### 与 OpenClaw 配合
- 自动记录每日开发日志
- 会议记录自动整理
- 代码片段快速保存
- 项目笔记结构化

---

_等 grizzly 安装完成后，bear-notes 技能将完全激活_
