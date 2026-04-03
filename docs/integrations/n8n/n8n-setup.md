# n8n 部署说明

_部署日期：2026-04-02_

---

## 🚀 部署状态

✅ **n8n 已运行**
- **访问地址**: http://localhost:5678
- **账号**: admin
- **密码**: admin123
- **数据目录**: `~/.n8n`

---

## 📦 部署命令

### 启动
```bash
docker run -d --restart=always --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  -e N8N_BASIC_AUTH_ACTIVE=true \
  -e N8N_BASIC_AUTH_USER=admin \
  -e N8N_BASIC_AUTH_PASSWORD=admin123 \
  n8nio/n8n:latest
```

### 停止
```bash
docker stop n8n
```

### 重启
```bash
docker restart n8n
```

### 查看日志
```bash
docker logs -f n8n
```

---

## 📝 工作流文件

已创建测试工作流：
- **文件**: `workspace/n8n-writing-workflow.json`
- **用途**: 每日自动写作 + 飞书通知

### 导入步骤
1. 浏览器访问 http://localhost:5678
2. 登录 (admin / admin123)
3. 左侧菜单 → Workflows → Import from File
4. 选择 `n8n-writing-workflow.json`
5. 激活工作流

---

## 🔗 OpenClaw 集成

### Webhook 端点
n8n 可通过 HTTP 请求调用 OpenClaw：

```bash
# n8n HTTP 节点配置
Method: POST
URL: http://host.docker.internal:5678/webhook/openclaw-write
Body: {
  "skill": "article-writer",
  "topic": "文章主题"
}
```

### 飞书通知
替换工作流中的 `YOUR_WEBHOOK` 为你的飞书机器人 webhook 地址。

---

## 🧪 测试记录

### 2026-04-02 首次测试
- ✅ Docker 部署成功
- ✅ n8n 服务启动 (端口 5678)
- ✅ 健康检查通过 (`/healthz` 返回 ok)
- ✅ article-writer 技能测试通过
- ✅ 生成文章：`products/content/20260402_AI-工作流自动化.md`

---

## 📋 下一步

1. **配置飞书 webhook**（可选）
   - 飞书群 → 机器人 → 添加自定义机器人
   - 复制 webhook URL
   - 更新 n8n 工作流

2. **测试完整流程**
   - 在 n8n 中手动触发工作流
   - 验证文章生成
   - 验证飞书通知

3. **设置定时任务**
   - 编辑工作流中的 Schedule Trigger
   - 设置为每日 9:00 AM

---

_最后更新：2026-04-02_
