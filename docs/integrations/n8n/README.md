# n8n 集成文档

_最后更新：2026-04-03_

---

## 📁 文档列表

| 文档 | 说明 | 日期 |
|------|------|------|
| `n8n-setup.md` | n8n 基础安装配置 | 2026-04-02 |
| `n8n-gmail-setup.md` | Gmail 集成配置 | 2026-04-02 |
| `n8n-gmail-workflow.json` | Gmail 工作流导出 | 2026-04-02 |
| `n8n-writing-workflow.json` | 自动写作工作流 | 2026-04-02 |

---

## 🚀 快速开始

### 安装 n8n
```bash
# Docker 安装
docker run -d --name n8n -p 5678:5678 n8nio/n8n
```

### 配置 Gmail
参考 `n8n-gmail-setup.md`

### 导入工作流
1. 打开 n8n Web 界面
2. Settings → Import Workflow
3. 选择对应的 `.json` 文件

---

## 🔗 相关文档

- OpenClaw 集成：`../openclaw/`
- Webhook 配置：`../webhook/`

---

_n8n 自动化工作流文档_
