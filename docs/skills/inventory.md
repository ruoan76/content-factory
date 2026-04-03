# OpenClaw 可用技能清单

_最后更新：2026-03-26_

## 📊 统计
- **总技能数**: 51 个核心技能 + 扩展技能
- **位置**: `/opt/homebrew/lib/node_modules/openclaw/skills/`

---

## 🔥 核心常用技能

### 编码与开发
| 技能名 | Emoji | 描述 |
|--------|-------|------|
| `coding-agent` | 🧩 | 委托编码任务给 Codex/Claude Code/Pi 代理 |
| `skill-creator` | 📝 | 创建、编辑、审核 AgentSkills |
| `github` | 🐙 | GitHub 操作 (issues, PRs, CI) via `gh` CLI |
| `session-logs` | 📜 | 搜索和分析会话日志 |

### 系统与健康
| 技能名 | Emoji | 描述 |
|--------|-------|------|
| `healthcheck` | 🛡️ | 主机安全加固和风险评估 |
| `node-connect` | 📱 | 诊断 OpenClaw 节点连接问题 |
| `model-usage` | 📊 | 模型使用情况和成本分析 |

### 信息与搜索
| 技能名 | Emoji | 描述 |
|--------|-------|------|
| `weather` | ☔ | 天气预报 (wttr.in / Open-Meteo) |
| `blogwatcher` | 📰 | 博客和 RSS 订阅监控 |
| `clawhub` | 🌐 | ClawHub 技能市场 |

---

## 📦 扩展技能 (Extensions)

### Feishu (飞书)
| 技能名 | 描述 |
|--------|------|
| `feishu-doc` | 飞书文档读写 |
| `feishu-drive` | 飞书云空间文件管理 |
| `feishu-wiki` | 飞书知识库导航 |
| `feishu-perm` | 飞书权限管理 |

### 其他扩展
| 技能名 | 描述 |
|--------|------|
| `tavily` | Tavily 搜索 API |
| `acp-router` | ACP 路由 |
| `diffs` | 差异比较 |
| `tlon-skill` | Tlon 集成 |

---

## 🎨 媒体与内容

| 技能名 | Emoji | 描述 |
|--------|-------|------|
| `sag` | 🎙️ | ElevenLabs TTS 语音合成 |
| `sherpa-onnx-tts` | 🔊 | Sherpa-ONNX 本地 TTS |
| `openai-whisper` | 🎧 | OpenAI Whisper 语音识别 |
| `video-frames` | 🎬 | 视频帧提取 |
| `gifgrep` | 🎞️ | GIF 搜索 |
| `camsnap` | 📷 | 摄像头快照 |
| `peekaboo` | 👀 | 图像查看 |
| `canvas` | 🎨 | Canvas 渲染控制 |
| `nano-pdf` | 📄 | PDF 处理 |

---

## 🏠 智能家居与设备

| 技能名 | Emoji | 描述 |
|--------|-------|------|
| `openhue` | 💡 | Philips Hue 灯光控制 |
| `sonoscli` | 🔊 | Sonos 音响控制 |
| `gog` | 🎮 | GOG 游戏平台 |
| `eightctl` | 🚪 | Eight 智能门锁 |
| `goplaces` | 📍 | 位置服务 |

---

## 📱 通讯与社交

| 技能名 | Emoji | 描述 |
|--------|-------|------|
| `discord` | 💬 | Discord 机器人 |
| `imsg` | 💌 | iMessage |
| `bluebubbles` | 🫧 | BlueBubbles (Android 短信) |
| `mcporter` | ✉️ | 邮件处理 |

---

## 📝 笔记与知识管理

| 技能名 | Emoji | 描述 |
|--------|-------|------|
| `bear-notes` | 🐻 | Bear Notes |
| `notion` | 📓 | Notion |
| `things-mac` | ✅ | Things 3 (Mac) |
| `apple-reminders` | ⏰ | Apple Reminders |
| `oracle` | 🔮 | 知识检索 |

---

## 🛠️ 工具与效率

| 技能名 | Emoji | 描述 |
|--------|-------|------|
| `himalaya` | 📬 | 命令行邮件客户端 |
| `tmux` | 🖥️ | Tmux 会话管理 |
| `ordercli` | 📋 | 订单管理 CLI |
| `xurl` | 🔗 | URL 处理 |
| `summarize` | 📝 | 内容摘要 |
| `blucli` | 🔵 | Bluetooth CLI |

---

## ✅ 技能激活状态

**所有技能默认已安装并可用**，但部分技能需要：

1. **依赖项检查** - 某些技能需要特定 CLI 工具
   - 例如：`github` 需要 `gh` CLI
   - 例如：`coding-agent` 需要 `claude`/`codex`/`opencode`/`pi`

2. **认证配置** - 部分技能需要 API key 或 OAuth
   - 例如：`github` 需要 `gh auth login`
   - 例如：`sag` 需要 ElevenLabs API key

3. **环境配置** - 某些技能需要特定环境
   - 例如：`node-connect` 需要 OpenClaw Gateway 运行

---

## 🔍 如何查看技能详情

```bash
# 查看技能文件位置
find /opt/homebrew/lib/node_modules/openclaw -name "SKILL.md" | grep <skill-name>

# 读取技能描述
cat /opt/homebrew/lib/node_modules/openclaw/skills/<skill-name>/SKILL.md
```

---

## 📌 当前会话可用技能

根据当前 channel=feishu 和环境，以下技能已验证可用：

✅ **已验证可用**:
- `feishu-doc` - 飞书文档
- `feishu-drive` - 飞书云盘
- `feishu-wiki` - 飞书知识库
- `feishu-perm` - 飞书权限
- `coding-agent` - 编码代理
- `skill-creator` - 技能创建
- `github` - GitHub 操作
- `healthcheck` - 健康检查
- `weather` - 天气
- `session-logs` - 会话日志
- `node-connect` - 节点连接诊断

---

_技能列表会随 OpenClaw 更新而变化。使用 `openclaw skills list` 查看最新列表。_
