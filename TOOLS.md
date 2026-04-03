# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

## 🎤 TTS 配置

**默认**: macOS `say` 命令（免费）

### 可用声音
| 声音 | 语言 | 用途 |
|------|------|------|
| `Ting-Ting` | 普通话 | 默认中文语音 |
| `Mei-Jia` | 普通话 | 备选中文 |
| `Samantha` | 英语 | 英文语音 |
| `Alice` | 英语 | 备选英文 |

### 使用示例
```bash
# 中文
say -v "Ting-Ting" "你好"

# 英文
say -v "Samantha" "Hello"

# 保存到文件
say -v "Ting-Ting" -o output.aiff "文本"

# 播放文件
afplay output.aiff
```

### ElevenLabs（备选，需付费）
- API Key: `~/.config/sag/api_key`
- 状态：⚠️ 需 Starter 订阅（$5/月）才能用 API

---

## 📧 Gmail 配置（工作）

| 项目 | 配置 |
|------|------|
| **邮箱地址** | ruoan724996@gmail.com |
| **用途** | GitHub 账号关联、调查问卷系统、工作邮件 |
| **SMTP** | smtp.gmail.com:587 (TLS) |
| **IMAP** | imap.gmail.com:993 (SSL) |
| **授权码** | ✅ 已配置（应用专用密码） |

### 配置步骤

1. **获取应用专用密码**：
   - 登录 Google 账号 → 安全 → 应用专用密码
   - 生成 16 位密码

2. **配置到环境变量**：
   ```bash
   export GMAIL_USER="ruoan724996@gmail.com"
   export GMAIL_APP_PASSWORD="YOUR_APP_PASSWORD"
   ```

3. **测试连接**：
   ```bash
   # IMAP 测试
   openssl s_client -connect imap.gmail.com:993
   
   # SMTP 测试
   openssl s_client -connect smtp.gmail.com:587 -starttls
   ```

---

## 🪨 Obsidian 配置

**仓库位置**: `~/Documents/Obsidian/ruoan/knowledge1/`

### 文件夹结构
| 文件夹 | 用途 |
|--------|------|
| `00-inbox/` | 快速收集 |
| `10-daily/` | 每日笔记 |
| `20-projects/` | 项目笔记 |
| `30-areas/` | 责任领域 |
| `40-resources/` | 参考资料 |
| `90-archive/` | 归档 |

### CLI 工具
```bash
# 位置：workspace/scripts/obsidian-cli.sh

# 创建笔记
obsidian create "标题" "内容" "#标签"

# 读取笔记
obsidian read "标题"

# 搜索
obsidian search "关键词"

# 列出笔记
obsidian list [folder]

# 今日笔记
obsidian daily

# 快速记录
obsidian inbox "想法内容"
```

### 标签系统
- `#work` - 工作
- `#ideas` - 想法
- `#todo` - 待办
- `#meeting` - 会议
- `#daily` - 每日笔记
- `#project/项目名` - 项目

---

Add whatever helps you do your job. This is your cheat sheet.
