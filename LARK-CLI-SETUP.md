# Lark/Feishu CLI 配置说明

_安装时间：2026-04-03_  
_项目：https://github.com/larksuite/cli_

---

## ✅ 安装状态

### 已完成

- ✅ **CLI 工具**: `lark-cli v1.0.3`
- ✅ **安装位置**: `/opt/homebrew/bin/lark-cli`
- ✅ **安装方式**: npm (`@larksuite/cli@1.0.3`)

### 待完成

- ⚠️ **Skills 配置**: 需要 GitHub 认证
- ⚠️ **飞书认证**: 需要登录飞书账号

---

## 🚀 使用命令

### 基础命令

```bash
# 查看版本
lark-cli --version

# 查看帮助
lark-cli --help

# 查看可用命令
lark-cli commands
```

### 认证配置

```bash
# 交互式配置（推荐）
lark-cli config init

# 或者手动配置
lark-cli config set --app_id <你的 App ID> --app_secret <你的 App Secret>
```

### 常用命令

```bash
# 日历
lark-cli calendar list --days 7

# 消息
lark-cli message send --user <user_id> --text "Hello"

# 云文档
lark-cli docs create --title "新文档"

# 联系人
lark-cli contact search --name "张三"

# 审批
lark-cli approval list --status pending
```

---

## 🔧 Skills 安装（可选）

### 方法 A: 自动安装（需要 GitHub）

```bash
# 先认证 GitHub
gh auth login

# 安装 Skills
npx skills add larksuite/cli -y -g
```

### 方法 B: 手动安装

```bash
# 克隆 Skills 仓库
git clone https://github.com/larksuite/cli.git /tmp/lark-cli
cd /tmp/lark-cli

# 复制 Skills 到全局
cp -r skills/* ~/.skills/larksuite/
```

---

## 📋 飞书开放平台配置

### 1. 创建应用

1. 访问 https://open.feishu.cn/app
2. 创建企业自建应用
3. 获取 App ID 和 App Secret

### 2. 配置权限

需要的权限：
- ✅ 联系人权限
- ✅ 消息权限
- ✅ 日历权限
- ✅ 云文档权限
- ✅ 审批权限

### 3. 配置回调（可选）

如需事件订阅，配置：
- 消息接收配置
- 事件订阅配置

---

## 💡 AI Agent 集成

### OpenClaw 集成

```bash
# 配置飞书渠道（已配置）
# 位置：~/.openclaw/openclaw.json

# 使用 lark-cli 扩展功能
lark-cli message send --user <user_id> --text "消息内容"
```

### 常用 Agent Skills

- `lark_send_message` - 发送消息
- `lark_create_event` - 创建日历事件
- `lark_create_doc` - 创建云文档
- `lark_search_contact` - 搜索联系人
- `lark_get_approval` - 查询审批

---

## 🔍 故障排查

### 问题 1: 命令找不到

**症状**: `command not found: lark-cli`

**解决**:
```bash
# 检查安装
npm list -g @larksuite/cli

# 检查 PATH
echo $PATH | grep npm

# 重新安装
npm install -g @larksuite/cli
```

### 问题 2: 认证失败

**症状**: 配置后仍然提示认证错误

**解决**:
```bash
# 清除旧配置
lark-cli config clear

# 重新配置
lark-cli config init

# 检查配置
lark-cli config show
```

### 问题 3: Skills 安装失败

**症状**: `npx skills add` 失败

**解决**:
```bash
# 方法 1: 使用 GitHub CLI
gh auth login
npx skills add larksuite/cli -y -g

# 方法 2: 手动复制
git clone https://github.com/larksuite/cli.git /tmp/lark-cli
cp -r /tmp/lark-cli/skills/* ~/.skills/larksuite/
```

---

## 📁 配置位置

| 类型 | 位置 |
|------|------|
| **CLI 配置** | `~/.lark-cli/config.json` |
| **Skills** | `~/.skills/larksuite/` |
| **凭证存储** | macOS Keychain |
| **日志文件** | `~/.lark-cli/logs/` |

---

## 🎯 下一步

### 1. 完成认证

```bash
lark-cli config init
```

### 2. 测试命令

```bash
# 测试联系人
lark-cli contact search --name "测试"

# 测试日历
lark-cli calendar list --days 1
```

### 3. 集成到工作流

- 配置自动化脚本
- 集成到 OpenClaw
- 创建快捷命令

---

## 📚 相关资源

- **GitHub**: https://github.com/larksuite/cli
- **npm**: https://www.npmjs.com/package/@larksuite/cli
- **飞书开放平台**: https://open.feishu.cn
- **文档**: https://open.feishu.cn/document

---

_配置说明完成时间：2026-04-03_
