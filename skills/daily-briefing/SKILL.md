---
name: daily-briefing
description: Generate automated daily briefings with weather, calendar, GitHub activity, email summary, and other personalized updates. Use when user asks for daily summary or as part of heartbeat workflow.
---

# Daily Briefing - 每日简报

自动生成个性化每日简报，整合多个信息源。

---

## 🎯 触发条件

**自动触发**:
- 每日心跳检查（9:00 AM PDT）
- 用户说"今日简报"、"今天有什么"、"早上好"

**手动触发**:
- "今天天气怎么样"
- "今天有会议吗"
- "GitHub 有什么新动态"

---

## 📋 简报结构

### 标准格式

```
早！今日简报 [日期]

🌤️ 天气
[天气状况]，[温度]，[降雨概率]
[简短建议，如"带伞"、"注意防晒"]
[可选：比昨天高/低 X°F]

📅 日历
今天有 [N] 个会议：
- [时间] [会议名]
- [时间] [会议名]
...
[如有即将开始的会议，提前 30 分钟提醒]
[可选：昨天 N 个，今天 M 个]

🐙 GitHub
[项目名]:
- [N] 个新 issues
- [N] 个 PRs 待 review
- [CI 状态]
[或"无新动态"]

📧 邮件
[N] 封未读
[紧急邮件标题，如有]
[或"无紧急邮件"]

---
需要展开哪一项吗？
```

### 简洁格式（无事项时）

```
HEARTBEAT_OK
```

---

## 🛠️ 数据源

### 天气 (weather 技能)
```bash
curl -s "wttr.in/Los+Angeles?format=%l:+%c+%t+(feels+like+%f),+%w+wind,+%h+humidity,+%p"
```

提取：
- 天气状况（晴/雨/云）
- 温度（°F）
- 降雨概率（%）
- 风速

**昨日对比**:
- 读取 `memory/heartbeat-state.json` 中的昨天气温
- 计算差值，生成"比昨天高/低 X°F"

### 日历 (gog 技能)
```bash
gog calendar events primary --from "$(date -I)" --to "$(date -I -d 'tomorrow')" --json
```

提取：
- 会议数量
- 会议时间 + 名称
- 会议链接（如有）

**昨日对比**:
- 读取 `memory/heartbeat-state.json` 中的昨天会议数
- 生成"昨天 X 个，今天 Y 个"

### GitHub (github 技能)
```bash
# 检查关注的 repos
gh api /user/repos --jq '.[] | {name: .full_name, updated: .pushed_at}'
gh issue list --state open --limit 10
gh pr list --state open --limit 10
```

提取：
- 新 issues 数量
- 待 review PRs 数量
- CI 失败通知

### 邮件 (himalaya 技能)
```bash
himalaya envelope list --folder INBOX --limit 20 --output json
```

提取：
- 未读邮件数量
- 紧急邮件（根据发件人或关键词判断）

---

## 📊 智能判断

### 天气预警
| 条件 | 建议 |
|------|------|
| 降雨概率 > 50% | "记得带伞" |
| 温度 < 50°F | "天气较冷，注意保暖" |
| 温度 > 85°F | "天气炎热，注意防暑" |
| 风速 > 20mph | "大风天气，注意安全" |

### 会议提醒
| 时间差 | 动作 |
|--------|------|
| > 1 小时 | 正常列出 |
| 30-60 分钟 | "即将开始：[会议名]" |
| < 30 分钟 | "⚠️ [会议名] 即将开始！" |

### 邮件优先级
| 判断条件 | 优先级 |
|----------|--------|
| 发件人包含 boss/manager | 紧急 |
| 标题包含 urgent/ASAP | 紧急 |
| 标题包含 reply/re: | 高 |
| 其他 | 普通 |

---

## 🎨 输出模板

### 模板文件

见 `templates/briefing.md`：

```markdown
早！今日简报 {{date}}

🌤️ 天气
{{weather_summary}}
{{weather_advice}}

📅 日历
今天有 {{meeting_count}} 个会议：
{{#meetings}}
- {{time}} {{title}}
{{/meetings}}
{{meeting_advice}}

🐙 GitHub
{{github_summary}}

📧 邮件
{{email_summary}}

---
需要展开哪一项吗？
```

---

## ⚡ 快速命令

### 完整简报
```bash
# 天气
curl -s "wttr.in/Los+Angeles?format=3"

# 日历
gog calendar events primary --from "$(date -I)" --json | jq '.[] | {summary, start}'

# GitHub
gh issue list --state open --limit 5
gh pr list --state open --limit 5

# 邮件
himalaya envelope list --limit 10
```

### 单项检查
```bash
# 只查天气
curl -s "wttr.in/Los+Angeles?format=3"

# 只查日历
gog calendar events primary --from "$(date -I)" --json

# 只查 GitHub
gh api /notifications --jq '.[] | {repo: .repository.full_name, title: .subject.title}'
```

---

## 🔄 与心跳集成

### 每日心跳流程

1. 读取 `HEARTBEAT.md`
2. 调用 `daily-briefing` 技能
3. 收集各数据源
4. 生成简报
5. 如有事项：发送完整简报
6. 如无事项：回复 `HEARTBEAT_OK`

### 每周心跳（周一）额外内容

```
📊 本周聚焦
- 上周完成：[N] 个任务
- 待办：[N] 个事项

🔍 新技能推荐
- ClawHub 新增：[技能名]
- 值得安装：[理由]

🧠 记忆更新
- 上周新增：[N] 条记忆
- 需要整理：[是/否]
```

---

## 📌 注意事项

### 隐私保护
- 不泄露邮件具体内容
- 不泄露会议链接给第三方
- GitHub 动态只报告公开信息

### 性能优化
- 并行获取各数据源
- 设置超时（每项最多 10 秒）
- 失败时降级（某项失败不影响其他）

### 错误处理
- 天气失败：显示"天气数据暂不可用"
- 日历失败：显示"日历同步中"
- GitHub 失败：显示"GitHub 连接中"
- 邮件失败：显示"邮件检查中"

---

## 🎯 持续优化

根据用户反馈调整：
- 简报时间（目前 9:00 AM）
- 数据源优先级
- 详细程度
- 添加新数据源（如新闻、股票等）
