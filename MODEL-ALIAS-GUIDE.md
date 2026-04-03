# Ollama 模型别名配置指南

_创建时间：2026-04-03_  
_目标：一次配置，永久使用，切换模型无需修改应用配置_

---

## 🎯 核心概念

### 什么是模型别名？

**模型别名** 是一个固定的模型名称（如 `default-model`），指向实际模型（如 `gemma4:31b`）。

```
应用配置 → default-model (别名) → gemma4:31b (实际模型)
                ↓
         切换模型时只需更新箭头指向
         应用配置永远不变！
```

---

## ✅ 已配置别名

### 默认别名

| 别名 | 指向 | 用途 |
|------|------|------|
| **default-model** | `gemma4:31b` | 主力模型，所有应用默认使用 |

### 创建方法

```bash
# 创建别名
ollama create default-model -f << EOF
FROM gemma4:31b
PARAMETER temperature 0.7
PARAMETER top_p 0.95
PARAMETER top_k 64
PARAMETER num_ctx 256000
EOF
```

---

## 🚀 使用方法

### 1. 应用配置（永久不变）

```bash
# ~/.config/last30days/.env
OPENAI_MODEL_PIN=default-model  # ← 永远用这个，不要改！

# 其他应用同理
# 始终使用 default-model，不要直接写具体模型名
```

### 2. 切换模型（一行命令）

```bash
# 切换到 Gemma 4 31B
./scripts/switch-model.sh gemma4:31b

# 切换到 Gemma 4 26B（更快）
./scripts/switch-model.sh gemma4:26b

# 切换到 Qwen3 Coder（代码专用）
./scripts/switch-model.sh qwen3-coder-next:q4_k_m

# 切换到 Llama 3
./scripts/switch-model.sh llama3:70b
```

### 3. 验证切换

```bash
# 查看别名指向
ollama show default-model --modelfile | head -5

# 测试运行
ollama run default-model "你好"
```

---

## 📋 完整配置流程

### 步骤 1: 下载想要的模型

```bash
ollama pull gemma4:31b
ollama pull llama3:70b
# ... 任意模型
```

### 步骤 2: 切换到新模型

```bash
./scripts/switch-model.sh <模型名>
```

### 步骤 3: 验证

```bash
# 检查别名
ollama show default-model --modelfile

# 测试
ollama run default-model "测试"
```

**完成！** 所有应用自动使用新模型，无需修改任何配置！

---

## 💡 高级用法

### 多个别名

可以创建多个别名用于不同场景：

```bash
# 主力模型别名
ollama create default-model -f << EOF
FROM gemma4:31b
PARAMETER temperature 0.7
EOF

# 快速模型别名
ollama create fast-model -f << EOF
FROM gemma4:26b
PARAMETER temperature 0.7
EOF

# 代码专用别名
ollama create code-model -f << EOF
FROM qwen3-coder-next:q4_k_m
PARAMETER temperature 0.5
EOF
```

**使用**:
```bash
# 不同应用使用不同别名
# last30days 用 default-model
# 快速测试用 fast-model
# 代码生成用 code-model
```

### 带参数的别名

```bash
# 创建高创造力版本
ollama create default-model -f << EOF
FROM gemma4:31b
PARAMETER temperature 0.9
PARAMETER top_p 0.95
EOF

# 创建严谨版本
ollama create default-model -f << EOF
FROM gemma4:31b
PARAMETER temperature 0.3
PARAMETER top_p 0.9
EOF
```

---

## 🔧 脚本说明

### switch-model.sh

**位置**: `/Users/tianfch/.openclaw/workspace/scripts/switch-model.sh`

**功能**:
1. 创建新的模型别名
2. 自动继承原模型参数
3. 显示切换结果

**用法**:
```bash
# 基本用法
./scripts/switch-model.sh gemma4:31b

# 查看帮助
./scripts/switch-model.sh --help
```

---

## 📊 配置对比

### ❌ 旧方法（每次都要改）

```bash
# 1. 修改应用配置
nano ~/.config/last30days/.env
# 修改：OPENAI_MODEL_PIN=旧模型 → OPENAI_MODEL_PIN=新模型

# 2. 修改其他应用配置
# ... 每个应用都要改一遍

# 3. 重启应用
# ... 有些应用需要重启
```

### ✅ 新方法（一次配置，永久使用）

```bash
# 只需一行命令
./scripts/switch-model.sh 新模型

# 完成！所有应用自动使用新模型
```

---

## 🎯 推荐实践

### 1. 统一使用别名

**所有应用配置都使用**:
```bash
OPENAI_MODEL_PIN=default-model
```

**不要直接写具体模型名**:
```bash
# ❌ 不要这样
OPENAI_MODEL_PIN=gemma4:31b

# ✅ 要这样
OPENAI_MODEL_PIN=default-model
```

### 2. 定期清理旧模型

```bash
# 查看已安装模型
ollama list

# 删除不用的模型（保留别名）
ollama rm qwen3-coder-next:q4_k_m
ollama rm gemma4:26b
```

### 3. 备份别名配置

```bash
# 备份
ollama show default-model --modelfile > ~/backups/default-model.backup

# 恢复
ollama create default-model -f ~/backups/default-model.backup
```

---

## 📝 常见问题

### Q1: 别名会占用额外空间吗？

**A**: 不会！别名只是一个标签，不占用额外空间。

```bash
# 这两个占用相同空间
ollama list | grep gemma4:31b
ollama list | grep default-model
```

### Q2: 可以同时使用多个别名吗？

**A**: 可以！不同应用可以使用不同别名。

```bash
# 应用 A 使用 default-model
OPENAI_MODEL_PIN=default-model

# 应用 B 使用 fast-model
OPENAI_MODEL_PIN=fast-model
```

### Q3: 别名失效了怎么办？

**A**: 重新创建即可。

```bash
# 删除旧别名
ollama rm default-model

# 创建新别名
./scripts/switch-model.sh gemma4:31b
```

### Q4: 如何查看当前别名指向？

**A**: 使用 show 命令。

```bash
ollama show default-model --modelfile
```

---

## 🎉 总结

### 优势

- ✅ **一次配置**: 应用配置永远不变
- ✅ **快速切换**: 一行命令切换模型
- ✅ **零风险**: 不用担心改错配置
- ✅ **易回滚**: 随时切回旧模型

### 核心命令

```bash
# 切换模型
./scripts/switch-model.sh <模型名>

# 查看别名
ollama show default-model --modelfile

# 测试
ollama run default-model "测试"
```

### 配置位置

| 文件 | 用途 |
|------|------|
| `~/.config/last30days/.env` | 使用 `default-model` |
| `scripts/switch-model.sh` | 切换脚本 |
| `~/.ollama/models/` | 模型存储 |

---

_配置指南完成时间：2026-04-03_
