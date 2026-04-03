# OpenClaw 技能激活状态检查

_检查时间：2026-03-26 14:41 PDT_

---

## ✅ 已激活可用（无需配置）

### 飞书套件 ✅
| 技能 | 状态 | 说明 |
|------|------|------|
| feishu-doc | ✅ 已激活 | 飞书文档读写 |
| feishu-drive | ✅ 已激活 | 飞书云盘 |
| feishu-wiki | ✅ 已激活 | 飞书知识库 |
| feishu-bitable | ✅ 已激活 | 飞书多维表格 |
| feishu-chat | ✅ 已激活 | 飞书聊天 |
| feishu-perm | ✅ 已激活 | 飞书权限 |

**说明**: 飞书套件已通过当前会话认证，可直接使用。

### 基础工具 ✅
| 技能 | 状态 | 依赖 |
|------|------|------|
| weather | ✅ 可用 | curl (系统自带) |
| session-logs | ✅ 可用 | jq, rg (已安装) |
| canvas | ✅ 可用 | 内置 |
| model-usage | ✅ 可用 | 内置 |

### 已安装的编码工具 ✅
| 技能 | 状态 | 说明 |
|------|------|------|
| coding-agent (opencode) | ✅ 可用 | `/opt/homebrew/bin/opencode` 已安装 |

---

## ⚠️ 需要安装/配置

### 编码代理（需要安装）
| 技能 | 状态 | 操作 |
|------|------|------|
| coding-agent (Claude Code) | ❌ 未安装 | `npm install -g @anthropic-ai/claude-code` |
| coding-agent (Codex) | ❌ 未安装 | `npm install -g @openai/codex` |
| coding-agent (Pi) | ❌ 未安装 | `npm install -g @mariozechner/pi-coding-agent` |

### GitHub 集成 ✅
| 技能 | 状态 | 说明 |
|------|------|------|
| github | ✅ 已激活 | 已认证账号：ruoan76 |

### 智能家居（需要设备 + API）
| 技能 | 状态 | 操作 |
|------|------|------|
| openhue (Hue 灯光) | ❌ 待配置 | 需要 Philips Hue 桥接器 |
| sonoscli (Sonos) | ❌ 待配置 | 需要 Sonos 音响在同一网络 |
| eightctl (智能门锁) | ❌ 待配置 | 需要 Eight 门锁 + API |

### 语音服务
| 技能 | 状态 | 说明 |
|------|------|------|
| macOS say TTS | ✅ 已激活 | 默认声音：Ting-Ting（普通话） |
| sag (ElevenLabs) | ⚠️ 需订阅 | 免费账号无法用 API，需 Starter ($5/月) |
| sherpa-onnx-tts | ⚠️ 待测试 | 本地 TTS |
| openai-whisper | ❌ 未配置 | 需要 OpenAI API Key |

### 笔记应用
| 技能 | 状态 | 说明 |
|------|------|------|
| Obsidian | ✅ 已激活 | 仓库：`~/Documents/Obsidian/`，CLI 工具已配置 |
| bear-notes | ⚠️ 部分可用 | grizzly 已消失，仅 URL scheme |
| notion | ❌ 未配置 | 需要 API Token |
| things-mac | ❌ 待检测 | 需要安装 Things 3 |

### 通讯服务（需要配置）
| 技能 | 状态 | 操作 |
|------|------|------|
| discord | ❌ 未配置 | 需要 Discord Bot Token |
| imsg (iMessage) | ⚠️ 待测试 | macOS 内置 |
| bluebubbles | ❌ 未配置 | 需要 BlueBubbles 服务器 |
| mcporter (邮件) | ❌ 未配置 | 需要邮件服务器配置 |

### 其他工具
| 技能 | 状态 | 操作 |
|------|------|------|
| github | ❌ 未安装 | `brew install gh` |
| healthcheck | ✅ 可用 | 内置 |
| node-connect | ✅ 可用 | 内置 (Gateway 模式：local) |
| blogwatcher | ❌ 未配置 | 需要配置 RSS 源 |
| clawhub | ✅ 可用 | 内置 |

---

## 🔧 建议优先激活

根据常用程度，建议按以下顺序激活：

### 优先级 1：开发必备
1. **GitHub 技能** - 代码管理
   ```bash
   brew install gh
   gh auth login
   ```

2. **Claude Code 或 Codex** - 编码代理
   ```bash
   npm install -g @anthropic-ai/claude-code
   # 或
   npm install -g @openai/codex
   ```

### 优先级 2：效率提升
3. **语音合成 (sag)** - 如果需要语音输出
   - 获取 ElevenLabs API Key
   - 设置环境变量

4. **笔记集成** - 根据你用的笔记应用
   - Bear / Notion / Things

### 优先级 3：按需激活
5. **智能家居** - 如果有对应设备
6. **通讯服务** - 如果需要集成

---

## 📊 当前环境摘要

```
OS: macOS 26.4 (arm64)
Node: 22.22.2
Gateway Mode: local
Tailscale: off
Channel: stable

已安装工具:
✅ opencode (编码代理)
✅ curl (天气)
✅ jq, rg (日志搜索)

未安装:
❌ gh (GitHub CLI)
❌ claude (Claude Code)
❌ codex (OpenAI Codex)
❌ pi (Pi Agent)
```

---

## 🎯 下一步行动

**立即可用**:
- 飞书文档/云盘/知识库操作
- 天气查询
- 会话日志搜索
- OpenCode 编码代理

**需要一起激活**:
1. 安装 GitHub CLI 并认证
2. 选择并安装一个编码代理 (Claude Code / Codex)
3. 配置语音服务 (可选)
4. 配置笔记应用 (可选)

---

_使用 `openclaw skills list` 查看完整技能列表_
