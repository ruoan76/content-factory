# 模型迁移配置指南

_创建时间：2026-04-03_  
_适用：Ollama 本地模型切换_

---

## ✅ 可复用的配置

### 1. Ollama 基础配置（无需修改）

```bash
# API 端点 - 不变
OPENAI_BASE_URL=http://localhost:11434/v1

# API Key - 不变
OPENAI_API_KEY=ollama

# 认证方式 - 不变
# Ollama 本地部署无需真实 API key
```

### 2. 应用集成配置（无需修改）

| 应用 | 配置位置 | 状态 |
|------|---------|------|
| **last30days** | `~/.config/last30days/.env` | ✅ 已更新 |
| **OpenClaw** | `~/.openclaw/openclaw.json` | ✅ 兼容 |
| **Ollama CLI** | 命令行 | ✅ 兼容 |

### 3. 通用参数（无需修改）

```bash
# 上下文窗口 - 相同
CONTEXT_WINDOW=256000

# 温度参数 - 相同范围
TEMPERATURE=0.7  # 推荐 0.7-1.0

# 最大输出 tokens - 相同
MAX_TOKENS=65536
```

---

## 🔧 需要修改的配置

### 1. 模型名称（必须修改）

**之前**:
```bash
OPENAI_MODEL_PIN=qwen3-coder-next:q4_k_m
```

**现在**:
```bash
OPENAI_MODEL_PIN=gemma4:31b
```

**其他可选模型**:
```bash
gemma4:26b      # 26B MoE（更快）
gemma4:e4b      # 4B 端侧（多模态）
gemma4:e2b      # 2B 端侧（最轻量）
```

### 2. 特定应用优化参数（可选）

**Gemma 4 推荐参数**:
```bash
# Top P - 稍高
TOP_P=0.95

# Top K - 适中
TOP_K=64

# Temperature - 根据任务调整
# 代码生成：0.7
# 创意写作：0.9
# 问答分析：0.5
```

---

## 🚀 快速切换方法

### 方法 A: 使用切换脚本（推荐）

```bash
# 切换到 Gemma 4
cd /Users/tianfch/.openclaw/workspace/scripts
./switch-model.sh gemma4:31b

# 切换到其他模型
./switch-model.sh gemma4:26b
./switch-model.sh qwen3-coder-next:q4_k_m
```

### 方法 B: 手动修改

```bash
# 编辑配置文件
nano ~/.config/last30days/.env

# 修改这一行
OPENAI_MODEL_PIN=gemma4:31b

# 保存退出
```

### 方法 C: 命令行临时切换

```bash
# 临时使用不同模型（不影响配置）
ollama run gemma4:26b "你好"
```

---

## 📋 配置验证

### 1. 检查模型是否可用

```bash
ollama list
```

**预期输出**:
```
NAME          SIZE      MODIFIED
gemma4:31b    19 GB     刚刚
nomic-embed   274 MB    5 hours ago
```

### 2. 测试配置是否生效

```bash
# 测试 last30days
cd /Users/tianfch/.openclaw/workspace/skills/last30days
python3 scripts/last30days.py --quick "AI 框架"

# 测试 Ollama
ollama run gemma4:31b "你好"
```

### 3. 检查 API 端点

```bash
curl http://localhost:11434/api/tags
```

---

## 💡 最佳实践

### 1. 保持配置备份

```bash
# 备份配置
cp ~/.config/last30days/.env ~/.config/last30days/.env.backup

# 恢复配置
cp ~/.config/last30days/.env.backup ~/.config/last30days/.env
```

### 2. 使用环境变量

```bash
# 在 ~/.zshrc 中添加
export DEFAULT_OLLAMA_MODEL="gemma4:31b"

# 使用时
ollama run $DEFAULT_OLLAMA_MODEL "你好"
```

### 3. 创建模型别名

```bash
# 在 ~/.zshrc 中添加
alias ai="ollama run gemma4:31b"
alias ai-fast="ollama run gemma4:26b"
alias ai-code="ollama run qwen3-coder-next:q4_k_m"

# 使用
ai "你好"
ai-code "写个快速排序"
```

---

## 🔄 模型对比配置

| 模型 | 内存 | 速度 | 代码 | 通用 | 推荐用途 |
|------|------|------|------|------|---------|
| **gemma4:31b** | 19 GB | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 主力使用 |
| **gemma4:26b** | 15 GB | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | 快速推理 |
| **gemma4:e4b** | 6 GB | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | 端侧测试 |
| **qwen3-coder** | 51 GB | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | 专业代码 |

---

## 📝 常见问题

### Q1: 切换模型后应用报错？

**A**: 检查模型名称是否正确：
```bash
ollama list | grep gemma
```

### Q2: 如何同时保留多个模型？

**A**: Ollama 支持多模型共存：
```bash
# 下载多个模型
ollama pull gemma4:31b
ollama pull gemma4:26b
ollama pull qwen3-coder-next:q4_k_m

# 按需切换
./switch-model.sh gemma4:31b
```

### Q3: 如何节省磁盘空间？

**A**: 删除不用的模型：
```bash
# 查看模型大小
ollama list

# 删除模型
ollama rm qwen3-coder-next:q4_k_m
```

---

## 🎯 推荐配置

### 日常使用（推荐）

```bash
# 主力模型
OPENAI_MODEL_PIN=gemma4:31b

# 优势：平衡性能和资源
```

### 代码专用

```bash
# 代码模型
OPENAI_MODEL_PIN=qwen3-coder-next:q4_k_m

# 优势：代码能力最强
# 劣势：内存占用高
```

### 快速响应

```bash
# 轻量模型
OPENAI_MODEL_PIN=gemma4:26b

# 优势：推理速度快
# 劣势：代码能力略降
```

---

_配置指南完成时间：2026-04-03_
