# 每日简报模板

---

## 完整版

```
早！今日简报 {{date}}

🌤️ 天气
{{weather_summary}}
{{weather_advice}}
{{#weather_comparison}}比昨天{{change}} {{diff}}°F{{/weather_comparison}}

📅 日历
今天有 {{meeting_count}} 个会议：
{{#meetings}}
- {{time}} {{title}}{{#link}} ({{link}}){{/link}}
{{/meetings}}
{{meeting_advice}}
{{#meeting_comparison}}昨天{{yesterday_count}}个，今天{{meeting_count}}个{{/meeting_comparison}}

🐙 GitHub
{{#repos}}
**{{name}}**:
- {{issues}} 个新 issues
- {{prs}} 个 PRs 待 review
- CI: {{ci_status}}
{{/repos}}
{{github_summary}}

📧 邮件
{{email_count}} 封未读
{{#urgent_emails}}
⚠️ {{subject}} (from: {{from}})
{{/urgent_emails}}
{{email_summary}}

---
需要展开哪一项吗？
```

---

## 简洁版（无事项）

```
HEARTBEAT_OK
```

---

## 天气建议模板

| 条件 | 建议 |
|------|------|
| 雨 > 50% | "记得带伞" |
| 温度 < 50°F | "天气较冷，注意保暖" |
| 温度 > 85°F | "天气炎热，注意防暑" |
| 风速 > 20mph | "大风天气，注意安全" |
| 晴好 | "好天气，适合出行" |

---

## 会议提醒模板

| 时间差 | 提醒 |
|--------|------|
| > 1 小时 | 正常列出 |
| 30-60 分钟 | "即将开始：{{title}}" |
| < 30 分钟 | "⚠️ {{title}} 即将开始！" |

---

## 使用示例

### 示例 1：普通工作日

```
早！今日简报 2026-04-01

🌤️ 天气
晴，65°F，降雨概率 10%
好天气，适合出行

📅 日历
今天有 3 个会议：
- 10:00 AM 团队站会
- 2:00 PM 产品评审
- 4:00 PM 1:1 with manager

🐙 GitHub
**tianfch/data-tool**:
- 2 个新 issues
- 1 个 PRs 待 review
- CI: 全部通过

📧 邮件
5 封未读
无紧急邮件

---
需要展开哪一项吗？
```

### 示例 2：雨天有会

```
早！今日简报 2026-04-02

🌤️ 天气
小雨，58°F，降雨概率 80%
记得带伞

📅 日历
今天有 2 个会议：
- 11:00 AM 客户演示
- 3:00 PM 技术评审
⚠️ 团队站会 即将开始！

🐙 GitHub
无新动态

📧 邮件
3 封未读
⚠️ Re: Q2 预算审批 (from: manager@company.com)

---
需要展开哪一项吗？
```

### 示例 3：周末/假日

```
早！今日简报 2026-04-05 (周六)

🌤️ 天气
晴，72°F，降雨概率 5%
好天气，适合户外活动

📅 日历
今天没有会议 🎉

🐙 GitHub
无新动态

📧 邮件
1 封未读
无紧急邮件

---
享受周末！需要我帮忙处理什么吗？
```
