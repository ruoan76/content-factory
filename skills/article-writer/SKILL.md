# article-writer - 文章写作技能

_版本：v1.0 | 创建日期：2026-04-02_

---

## 📌 技能描述

自动生成技术文章、博客草稿、内容营销文案。

## 🎯 触发规则

### 自动触发
- **HEARTBEAT**：每日 9:00 AM PDT（在 `HEARTBEAT.md` 中配置）
- **n8n 工作流**：通过 HTTP 请求调用

### 手动触发
```bash
# 命令行
openclaw run skill article-writer --topic "AI 工作流自动化"

# 对话
"写一篇关于 AI 工作流的文章"
```

## 📥 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `topic` | string | ✅ | 文章主题 |
| `style` | string | ❌ | 写作风格（technical/marketing/casual） |
| `length` | number | ❌ | 目标字数（默认 1500） |
| `audience` | string | ❌ | 目标读者（developer/manager/general） |

## 📤 输出格式

```markdown
# 文章标题

## 摘要
200 字以内的内容摘要

## 正文
...

## 关键要点
- 要点 1
- 要点 2

## 下一步行动
...
```

## 📁 产出位置

- **草稿**：`products/content/YYYY-MM-DD_<topic>.md`
- **发布版**：`products/content/published/`

## 🔗 外部集成

### n8n 工作流
```json
POST /webhook/openclaw-write
{
  "skill": "article-writer",
  "topic": "文章主题",
  "style": "technical"
}
```

### 飞书通知
文章生成后自动发送通知到飞书群。

---

## 🧪 测试命令

```bash
# 测试写作
python3 skills/article-writer/scripts/write.py \
  --topic "AI 工作流自动化" \
  --style technical \
  --output products/content/test-article.md
```

---

_最后更新：2026-04-02_
