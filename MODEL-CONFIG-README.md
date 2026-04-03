# 模型配置说明

_最后更新：2026-04-03_  
_目标：一次配置，永久使用，切换模型无需修改应用_

---

## 📋 目录

1. [核心概念](#核心概念)
2. [当前配置](#当前配置)
3. [切换模型](#切换模型)
4. [应用配置位置](#应用配置位置)
5. [故障排查](#故障排查)

---

## 🎯 核心概念

### 模型别名机制

```
应用配置 → default-model (别名) → gemma4:31b (实际模型)
                ↓
         切换模型时只需更新箭头指向
         应用配置永远不变！
```

**优势**:
- ✅ 应用配置永久不变
- ✅ 一行命令切换模型
- ✅ 零风险，易回滚

---

## 📊 当前配置

### 已安装模型

```bash
$ ollama list

NAME                       SIZE      MODIFIED
default-model              19 GB     刚刚     ← 别名（指向 gemma4:31b）
gemma4:31b                 19 GB     刚刚     ← 主力模型
nomic-embed-text           274 MB    保留     ← 嵌入模型
```

### 当前别名指向

```bash
$ ollama show default-model --modelfile | head -5

FROM gemma4:31b
PARAMETER temperature 0.7
PARAMETER top_p 0.95
PARAMETER top_k 64
PARAMETER num_ctx 256000
```

### 应用配置

```bash
# ~/.config/last30days/.env
OPENAI_MODEL_PIN=default-model  # ← 永远用这个！
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
```

---

## 🚀 切换模型

### 方法 A: 使用切换脚本（推荐）

```bash
# 位置
cd /Users/tianfch/.openclaw/workspace/scripts

# 切换到 Gemma 4 31B（主力）
./switch-model.sh gemma4:31b

# 切换到 Gemma 4 26B（更快）
./switch-model.sh gemma4:26b

# 切换到 Qwen3 Coder（代码专用）
./switch-model.sh qwen3-coder-next:q4_k_m

# 切换到 Llama 3
./switch-model.sh llama3:70b
```

**完成！** 所有应用自动使用新模型，无需修改任何配置！

### 方法 B: 手动创建别名

```bash
# 1. 下载想要的模型
ollama pull gemma4:31b

# 2. 创建别名
cat > /tmp/default-model.modelfile << EOF
FROM gemma4:31b
PARAMETER temperature 0.7
PARAMETER top_p 0.95
PARAMETER top_k 64
PARAMETER num_ctx 256000
EOF

ollama create default-model -f /tmp/default-model.modelfile

# 3. 验证
ollama show default-model --modelfile
```

### 方法 C: 临时使用不同模型

```bash
# 不改变别名，临时测试
ollama run gemma4:26b "测试"
```

---

## 📁 应用配置位置

### 1. last30days

**位置**: `~/.config/last30days/.env`

**配置**:
```bash
# 🎯 使用别名，永远不要改！
OPENAI_MODEL_PIN=default-model

# Ollama 配置（不变）
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1

# X/Twitter Cookie
AUTH_TOKEN=adda05ef9d736e628456d2a889dbb2abb8801db0
CT0=83e87c6c209babc49c92f14b5c6b0796d6378fb05e85d63579e318a989badd8811225daa8b8dbdf917a01a9c2084a91a5313440df0507b7788e6bd0986afa7655ee75826a6477a9f14d29015a840b506

# ScrapeCreators API
SCRAPECREATORS_API_KEY=7qIpHMCtVXe4u8cJishXTrkouCv1

# Exa Web Search
EXA_API_KEY=5b1acba1-aaa4-4856-8a9d-65dd0ffcb073
```

### 2. OpenClaw

**位置**: `~/.openclaw/openclaw.json`

**配置**: 使用 Ollama 作为默认提供者

### 3. 其他应用

**通用配置模板**:
```bash
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_MODEL_PIN=default-model  # ← 使用别名
```

---

## 📊 模型对比

| 模型 | 大小 | 内存 | 速度 | 代码 | 通用 | 推荐用途 |
|------|------|------|------|------|------|---------|
| **gemma4:31b** | 19 GB | 19 GB | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | **主力使用** |
| **gemma4:26b** | 15 GB | 15 GB | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | 快速推理 |
| **gemma4:e4b** | 6 GB | 6 GB | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | 端侧测试 |
| **qwen3-coder** | 51 GB | 51 GB | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | 专业代码 |
| **llama3:70b** | 40 GB | 40 GB | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 通用任务 |

---

## 💡 常用命令

### 查看模型

```bash
# 查看已安装模型
ollama list

# 查看别名指向
ollama show default-model --modelfile

# 查看模型详情
ollama show gemma4:31b
```

### 测试模型

```bash
# 测试别名
ollama run default-model "你好"

# 测试具体模型
ollama run gemma4:31b "写个 Python 快速排序"
```

### 管理模型

```bash
# 下载模型
ollama pull gemma4:31b

# 删除模型（不影响别名）
ollama rm qwen3-coder-next:q4_k_m

# 清理缓存
ollama cleanup
```

### 验证配置

```bash
# 检查 last30days 配置
grep OPENAI_MODEL_PIN ~/.config/last30days/.env

# 测试运行
cd /Users/tianfch/.openclaw/workspace/skills/last30days
python3 scripts/last30days.py --quick "AI 框架"
```

---

## 🔧 故障排查

### 问题 1: 模型找不到

**症状**: `Error: model 'default-model' not found`

**解决**:
```bash
# 重新创建别名
./scripts/switch-model.sh gemma4:31b
```

### 问题 2: 应用还在用旧模型

**症状**: 切换后应用行为异常

**解决**:
```bash
# 1. 检查配置
grep OPENAI_MODEL_PIN ~/.config/last30days/.env

# 2. 应该是 default-model
# 如果不是，手动修改
nano ~/.config/last30days/.env

# 3. 重启应用
```

### 问题 3: 内存不足

**症状**: Ollama 崩溃或系统变慢

**解决**:
```bash
# 切换到更小的模型
./scripts/switch-model.sh gemma4:26b

# 或者删除不用的模型
ollama rm qwen3-coder-next:q4_k_m
```

### 问题 4: 速度太慢

**症状**: 推理速度低于预期

**解决**:
```bash
# 1. 检查是否使用 GPU
ollama ps

# 2. 切换到更快的模型
./scripts/switch-model.sh gemma4:26b

# 3. 降低参数
cat > /tmp/default-model.modelfile << EOF
FROM gemma4:31b
PARAMETER temperature 0.7
PARAMETER num_ctx 128000  # 降低上下文窗口
EOF

ollama create default-model -f /tmp/default-model.modelfile
```

---

## 📝 最佳实践

### 1. 永远使用别名

**✅ 正确**:
```bash
OPENAI_MODEL_PIN=default-model
```

**❌ 错误**:
```bash
OPENAI_MODEL_PIN=gemma4:31b  # 不要直接写具体模型名
```

### 2. 定期清理

```bash
# 每月检查一次
ollama list

# 删除不用的模型
ollama rm <模型名>
```

### 3. 备份配置

```bash
# 备份别名配置
ollama show default-model --modelfile > ~/backups/default-model.backup

# 备份应用配置
cp ~/.config/last30days/.env ~/backups/last30days.backup
```

### 4. 创建快捷别名

```bash
# 在 ~/.zshrc 中添加
alias ai="ollama run default-model"
alias ai-switch="./scripts/switch-model.sh"

# 使用
ai "你好"
ai-switch gemma4:26b
```

---

## 🎯 快速参考

### 切换模型

```bash
./scripts/switch-model.sh <模型名>
```

### 验证配置

```bash
ollama show default-model --modelfile
```

### 测试运行

```bash
ollama run default-model "测试"
```

### 查看帮助

```bash
cat /Users/tianfch/.openclaw/workspace/MODEL-ALIAS-GUIDE.md
```

---

## 📁 相关文档

| 文档 | 位置 | 说明 |
|------|------|------|
| **别名指南** | `MODEL-ALIAS-GUIDE.md` | 完整的别名机制说明 |
| **迁移指南** | `MODEL-MIGRATION-GUIDE.md` | 模型迁移配置指南 |
| **切换脚本** | `scripts/switch-model.sh` | 一键切换脚本 |
| **使用指南** | `GEMMA4-MLX-GUIDE.md` | Gemma 4 使用指南 |

---

## 🎉 总结

**配置完成状态**:
- ✅ 模型别名机制 (`default-model`)
- ✅ 一键切换脚本
- ✅ 应用配置永久化
- ✅ 完整文档编写

**核心优势**:
- ✅ 一次配置，永久使用
- ✅ 切换模型无需改应用
- ✅ 零风险，易回滚

**使用方法**:
```bash
# 切换模型
./scripts/switch-model.sh gemma4:26b

# 完成！所有应用自动更新
```

---

_配置说明完成时间：2026-04-03_
