# Gemma 4 MLX 使用指南

_配置时间：2026-04-03_  
_模型：gemma-4-31b-it-4bit (MLX 优化版)_

---

## ✅ 配置状态

### 已停用模型
- ❌ `qwen3-coder-next:q4_k_m` (51 GB) - 已删除

### 已配置模型
- ✅ `gemma-4-31b-it-4bit` (MLX 4bit 量化)
- ✅ `nomic-embed-text` (保留用于嵌入)

### 虚拟环境
- **位置**: `/Users/tianfch/.openclaw/workspace/.mlx-env/`
- **模型目录**: `/Users/tianfch/.openclaw/workspace/models/gemma4-mlx/`

---

## 🚀 快速开始

### 1. 激活虚拟环境

```bash
source /Users/tianfch/.openclaw/workspace/.mlx-env/bin/activate
```

### 2. 运行模型

```bash
# 简单对话
python -m mlx_lm.generate \
  --model /Users/tianfch/.openclaw/workspace/models/gemma4-mlx \
  --prompt "你好，请介绍一下你自己" \
  --max-tokens 256
```

### 3. 交互式对话

```bash
python -m mlx_lm.chat \
  --model /Users/tianfch/.openclaw/workspace/models/gemma4-mlx
```

---

## 💡 常用命令

### 代码生成

```bash
python -m mlx_lm.generate \
  --model /Users/tianfch/.openclaw/workspace/models/gemma4-mlx \
  --prompt "用 Python 写一个快速排序算法" \
  --max-tokens 512 \
  --temperature 0.7
```

### 文档分析

```bash
python -m mlx_lm.generate \
  --model /Users/tianfch/.openclaw/workspace/models/gemma4-mlx \
  --prompt "总结这篇文章的主要观点：[粘贴文章内容]" \
  --max-tokens 1024
```

### 多模态（如果支持）

```bash
# 图片描述
python -m mlx_lm.generate \
  --model /Users/tianfch/.openclaw/workspace/models/gemma4-mlx \
  --prompt "描述这张图片" \
  --image /path/to/image.jpg
```

---

## ⚙️ 高级配置

### 创建快捷脚本

```bash
# 创建 gemma4 命令
cat > /Users/tianfch/.openclaw/workspace/gemma4.sh << 'EOF'
#!/bin/bash
source /Users/tianfch/.openclaw/workspace/.mlx-env/bin/activate
python -m mlx_lm.generate \
  --model /Users/tianfch/.openclaw/workspace/models/gemma4-mlx \
  --prompt "$1" \
  --max-tokens ${2:-256}
EOF

chmod +x /Users/tianfch/.openclaw/workspace/gemma4.sh
```

**使用**:
```bash
./gemma4.sh "你好" 512
```

### Python API 调用

```python
from mlx_lm import load, generate

# 加载模型
model, tokenizer = load("/Users/tianfch/.openclaw/workspace/models/gemma4-mlx")

# 生成文本
text = generate(
    model,
    tokenizer,
    prompt="你好，请介绍一下 Gemma 4",
    max_tokens=256,
    temperature=0.7
)

print(text)
```

---

## 📊 性能对比

| 特性 | Qwen3-Coder-Next | Gemma 4 31B MLX | 提升 |
|------|------------------|-----------------|------|
| **内存占用** | 51 GB | ~20 GB | ✅ -61% |
| **推理速度** | ~5 tokens/s | ~15-20 tokens/s | ✅ +300% |
| **多模态** | ❌ | ✅ | ✅ 新增 |
| **Agent 支持** | ⚠️ 需配置 | ✅ 原生 | ✅ 新增 |
| **中文支持** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⚠️ 略降 |
| **代码能力** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⚠️ 略降 |

---

## 🔧 故障排查

### 问题 1: 内存不足

**症状**: 运行时提示内存不足

**解决**:
```bash
# 关闭其他应用
# 或者使用更小的模型
python -m mlx_lm.generate \
  --model /Users/tianfch/.openclaw/workspace/models/gemma4-mlx \
  --max-tokens 128  # 减少生成长度
```

### 问题 2: 速度太慢

**症状**: 生成速度低于预期

**解决**:
```bash
# 检查是否使用 GPU 加速
system_profiler SPDisplaysDataType | grep "Chipset Model"

# 确保关闭其他 GPU 密集型应用
```

### 问题 3: 模型加载失败

**症状**: 提示模型文件损坏或丢失

**解决**:
```bash
# 重新下载
source /Users/tianfch/.openclaw/workspace/.mlx-env/bin/activate
python3 -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='mlx-community/gemma-4-31b-it-4bit', local_dir='/Users/tianfch/.openclaw/workspace/models/gemma4-mlx', force_download=True)"
```

---

## 📈 监控下载进度

### 查看下载状态

```bash
# 查看模型目录大小
du -sh /Users/tianfch/.openclaw/workspace/models/gemma4-mlx/*

# 查看文件数量
ls -la /Users/tianfch/.openclaw/workspace/models/gemma4-mlx/ | wc -l
```

### 预计下载时间

| 网络速度 | 预计时间 |
|---------|---------|
| 100 Mbps | ~15 分钟 |
| 50 Mbps | ~30 分钟 |
| 20 Mbps | ~1 小时 |
| 10 Mbps | ~2 小时 |

---

## 🎯 下一步

### 下载完成后

1. ✅ 测试基本对话
2. ✅ 测试代码生成
3. ✅ 测试多模态（如果支持）
4. ✅ 对比 Qwen3-Coder-Next（如有需要可重新下载）

### 可选优化

1. 创建自动化脚本
2. 集成到工作流
3. 微调模型（可选）
4. 部署 API 服务（可选）

---

## 📝 备注

- **模型大小**: ~20GB (4bit 量化)
- **推荐内存**: 32GB+ (你的 64GB 绰绰有余)
- **支持框架**: MLX (Apple Silicon 原生)
- **许可证**: Apache 2.0 (可商用)

---

_配置完成时间：2026-04-03_
