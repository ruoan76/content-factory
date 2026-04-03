# Ollama 本地模型集成

_最后更新：2026-04-03_

---

## 📁 文档列表

| 文档 | 说明 | 日期 |
|------|------|------|
| `local-model-config.md` | Ollama 本地模型配置指南 | 2026-04-03 |

---

## 🚀 快速开始

### 安装 Ollama
```bash
brew install ollama
```

### 下载模型
```bash
# 代码模型
ollama pull qwen3-coder-next:q4_k_m

# Embedding 模型
ollama pull nomic-embed-text
```

### 测试
```bash
ollama run qwen3-coder-next:q4_k_m "你好"
```

---

## 📊 已安装模型

| 模型 | 大小 | 用途 |
|------|------|------|
| `qwen3-coder-next:q4_k_m` | 51GB | 代码生成/对话 |
| `nomic-embed-text` | 274MB | Embedding |

---

## 🔗 相关文档

- Cognee 集成：`../../research/cognee/`
- last30days 集成：`../../skills/last30days/`

---

_Ollama 本地模型配置文档_
