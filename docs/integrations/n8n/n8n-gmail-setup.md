# n8n Gmail 集成配置指南

_配置时间：2026-04-02 19:17_

---

## 📧 Gmail 凭证信息

| 项目 | 配置 |
|------|------|
| **邮箱** | ruoan724996@gmail.com |
| **SMTP** | smtp.gmail.com:587 (TLS) |
| **IMAP** | imap.gmail.com:993 (SSL) |
| **应用密码** | paroblmnzftdqybu |

---

## 🔧 n8n 配置步骤

### 方法 1：导入工作流（推荐）

1. **打开 n8n**
   - 访问：http://localhost:5678
   - 登录：admin / admin123

2. **导入工作流**
   - 点击右上角 **⋮** → **Import from File**
   - 选择文件：`~/workspace/n8n-gmail-workflow.json`
   - 点击 **Import**

3. **配置 Gmail 凭证**
   - 点击 **Gmail 邮件通知** 节点
   - 在 **Credential** 下拉框选择 **Create New**
   - 填写：
     - **Email**: ruoan724996@gmail.com
     - **Password**: paroblmnzftdqybu（应用专用密码）
   - 点击 **Save**
   - 点击 **Test Connection** 验证

4. **激活工作流**
   - 点击右上角 **Activate** 开关
   - 设置为每日 9:00 AM 执行

---

### 方法 2：手动配置 Gmail 凭证

1. **打开 n8n 凭证管理**
   - 左侧菜单 → **Credentials**
   - 点击右上角 **Add Credential**

2. **选择 Gmail**
   - 搜索：**Gmail**
   - 选择 **Gmail OAuth2** 或 **Gmail IMAP/SMTP**

3. **填写凭证**
   ```
   Name: Gmail Account
   Email: ruoan724996@gmail.com
   Password: paroblmnzftdqybu
   ```

4. **测试连接**
   - 点击 **Test Connection**
   - 看到 **✅ Connection Successful** 即成功

---

## 📝 工作流说明

### 节点流程

```
[每日定时触发]
       ↓
[调用 OpenClaw 写作]
       ↓
[Gmail 邮件通知] ← 新增
       ↓
[飞书通知]
```

### Gmail 节点配置

- **Operation**: Send
- **To**: ruoan724996@gmail.com（或其他收件人）
- **Subject**: 📝 新文章已生成
- **Message**: 包含文章路径、主题、字数

---

## 🧪 测试步骤

1. **手动触发工作流**
   - 点击 **Execute Workflow**
   - 查看每个节点的执行结果

2. **检查邮件**
   - 登录 Gmail 查看是否收到通知邮件

3. **查看日志**
   - n8n 执行日志 → 查看 Gmail 节点输出

---

## ⚠️ 注意事项

### Gmail 限制
- **每日发送限制**：500 封（普通账号）
- **频率限制**：避免短时间内大量发送
- **内容过滤**：避免发送垃圾邮件内容

### 安全建议
- ✅ 使用应用专用密码（已配置）
- ✅ 不要分享密码
- ✅ 定期更新密码
- ✅ 监控异常登录

---

## 🔗 相关文件

| 文件 | 说明 |
|------|------|
| `n8n-gmail-workflow.json` | Gmail 工作流配置 |
| `n8n-writing-workflow.json` | 原写作工作流 |
| `~/.config/openclaw/gmail-credentials` | Gmail 凭证（加密存储） |

---

## 📞 故障排查

### 问题 1：连接失败
```
错误：Invalid credentials
解决：检查应用专用密码是否正确
```

### 问题 2：邮件未发送
```
错误：Quota exceeded
解决：等待 24 小时或减少发送频率
```

### 问题 3：OAuth2 认证失败
```
错误：Access denied
解决：使用 IMAP/SMTP 方式代替 OAuth2
```

---

_配置完成时间：2026-04-02 19:17 CST_
