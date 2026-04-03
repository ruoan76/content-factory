# Webhook 集成文档

_最后更新：2026-04-03_

---

## 📁 文档列表

| 文档 | 说明 | 日期 |
|------|------|------|
| `webhook-setup-complete.md` | Webhook 完整配置指南 | 2026-04-02 |

---

## 🚀 快速开始

### 配置 OpenClaw Webhook
参考 `webhook-setup-complete.md`

### 测试 Webhook
```bash
curl -X POST http://localhost:11434/webhook \
  -H "Content-Type: application/json" \
  -d '{"message": "test"}'
```

---

## 🔗 相关文档

- n8n 集成：`../n8n/`
- OpenClaw 配置：`../../TOOLS.md`

---

_Webhook 配置文档_
