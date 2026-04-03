# 本地模型配置完成

**配置时间**: 2026-04-03  
**Ollama 版本**: 0.18.2  
**已安装模型**: `qwen3-coder-next:q4_k_m` (51GB)

---

## ✅ 已完成配置

### 1. Ollama 本地模型

**模型**: `qwen3-coder-next:q4_k_m`  
**位置**: `/opt/homebrew/bin/ollama`  
**状态**: ✅ 已安装并运行

### 2. Cognee 项目配置

**位置**: `/Users/tianfch/.openclaw/workspace/cognee-demo/`

**配置文件**: `.env`
```bash
LLM_PROVIDER="ollama"
LLM_MODEL="ollama/qwen3-coder-next:q4_k_m"
LLM_ENDPOINT="http://localhost:11434"
LLM_API_KEY="ollama"
```

**Embedding 配置**:
- ⚠️ Ollama embedding 需要 HuggingFace tokenizer（网络问题可能下载失败）
- ✅ 备选方案：使用 OpenAI embedding（需要 API key）

### 3. last30days-skill 配置

**位置**: `/Users/tianfch/.openclaw/workspace/last30days-demo/`

**配置文件**: `~/.config/last30days/.env`
```bash
OPENAI_API_KEY=ollama
OPENAI_MODEL_POLICY=manual
OPENAI_MODEL_PIN=qwen3-coder-next:q4_k_m
OPENAI_BASE_URL=http://localhost:11434/v1
```

---

## 🚀 使用方法

### Cognee 测试

```bash
cd /Users/tianfch/.openclaw/workspace/cognee-demo
source .venv/bin/activate
python test-local.py
```

### last30days 测试

```bash
cd /Users/tianfch/.openclaw/workspace/last30days-demo
python3 scripts/last30days.py --quick "你的查询主题"
```

---

## 📝 注意事项

### Cognee Embedding 问题

Ollama embedding 需要下载 HuggingFace tokenizer，但可能遇到网络超时：
```
'timed out' while requesting HEAD https://huggingface.co/Xenova/nomic-embed-text-v1
```

**解决方案**:
1. **使用 OpenAI embedding**（当前配置）- 需要 API key
2. **手动下载 tokenizer** - 如果有科学上网
3. **使用默认数据库** - Cognee 可以用 SQLite + LanceDB + Kuzu 运行，不需要外部 embedding

### Ollama 模型选择

当前安装的是 `qwen3-coder-next:q4_k_m` (51GB)，这是一个代码专用模型。

**其他推荐模型**:
```bash
# 通用对话模型
ollama pull qwen2.5:7b-instruct-q4_k_m

# 小模型（速度快）
ollama pull llama3.2:3b-instruct-q4_k_m

# Embedding 模型
ollama pull nomic-embed-text
```

---

## 🔧 故障排查

### 检查 Ollama 状态
```bash
ollama ps          # 查看运行中的模型
ollama list        # 查看已安装的模型
ollama --version   # 查看版本
```

### 测试 Ollama API
```bash
curl http://localhost:11434/api/tags
```

### 查看 Cognee 日志
```bash
cat /Users/tianfch/.openclaw/workspace/cognee-demo/logs/*.log | tail -50
```

---

## 📚 相关文档

- **Cognee**: `/Users/tianfch/.openclaw/workspace/cognee-demo/README.md`
- **last30days**: `/Users/tianfch/.openclaw/workspace/last30days-demo/README.md`
- **Ollama**: https://ollama.ai

---

**配置完成！** 🎉
