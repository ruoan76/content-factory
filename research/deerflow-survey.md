# DeerFlow 项目调研报告

**调研时间**: 2026-03-31  
**官方仓库**: https://github.com/bytedance/deer-flow  
**版本**: 2.0 (2026-02 重构版本)

---

## 📌 核心发现

**DeerFlow** 是字节跳动开源的**长周期 SuperAgent 编排框架**，定位从"深度研究工具"演变为"通用智能体运行时"。2026-02-28 登顶 GitHub Trending #1，当前 ⭐55,238，Fork 6,688。

### 项目概况

| 指标 | 数据 |
|------|------|
| **Stars** | 55,238 ⭐ |
| **Forks** | 6,688 |
| **语言** | Python (后端) + TypeScript (前端) |
| **创建** | 2025-05-07 |
| **v2.0 发布** | 2026-02-28 (Trending #1) |
| **License** | MIT |
| **官网** | https://deerflow.tech |
| **Discord** | 活跃社区 |

**核心定位**: 
> "An open-source long-horizon SuperAgent harness that researches, codes, and creates."

---

## 🎯 核心理念

### 从 Deep Research 到 SuperAgent Harness

DeerFlow 最初是深度研究框架，但社区将其用于：
- 构建数据管道
- 生成幻灯片
- 创建仪表板
- 自动化内容工作流

**v2.0 关键转变**:
```
v1.x: Deep Research Framework (你手动组装)
  ↓
v2.0: SuperAgent Harness (开箱即用，完全可扩展)
```

**设计哲学**:
```text
→ fluid not rigid      (流动而非僵化)
→ iterative not waterfall (迭代而非瀑布)
→ easy not complex     (简单而非复杂)
→ built for brownfield not just greenfield (支持存量项目)
→ scalable from personal projects to enterprises (从小项目到企业级)
```

---

## 🏗️ 技术架构

### 系统架构
```
┌─────────────────────────────────────────────────────────────┐
│                    DeerFlow 2.0                              │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │  Frontend   │  │   Nginx     │  │   Gateway   │         │
│  │  Next.js    │  │  (port 2026)│  │  (port 8001)│         │
│  │  (port 3000)│  │  Reverse    │  │  FastAPI    │         │
│  └─────────────┘  │   Proxy     │  │             │         │
│                   └──────┬──────┘  └──────┬──────┘         │
│                          │                │                 │
│                   ┌──────▼────────────────▼──────┐         │
│                   │      LangGraph Server        │         │
│                   │         (port 2024)          │         │
│                   │      Agent Runtime           │         │
│                   └──────────────────────────────┘         │
└─────────────────────────────────────────────────────────────┘
```

### 核心组件

| 组件 | 端口 | 技术栈 | 作用 |
|------|------|--------|------|
| **LangGraph Server** | 2024 | Python/LangGraph | Agent 运行时和工作流执行 |
| **Gateway API** | 8001 | Python/FastAPI | REST API (模型/MCP/Skills/内存/文件) |
| **Frontend** | 3000 | Next.js | Web 界面 |
| **Nginx** | 2026 | Nginx | 统一反向代理入口 |
| **Provisioner** | 8002 | Python | Kubernetes 模式沙箱编排 (可选) |

### 项目结构
```
deer-flow/
├── Makefile                    # 根目录命令 (check/install/dev/stop)
├── config.yaml                 # 主配置文件
├── extensions_config.json      # MCP 服务器和 Skills 配置
├── backend/                    # 后端应用
│   ├── Makefile               # 后端专用命令
│   ├── langgraph.json         # LangGraph 服务器配置
│   ├── packages/
│   │   └── harness/           # deerflow-harness 包 (可发布)
│   │       ├── deerflow/
│   │       │   ├── agents/            # LangGraph Agent 系统
│   │       │   ├── sandbox/           # 沙箱执行系统
│   │       │   ├── subagents/         # 子 Agent 委派系统
│   │       │   ├── tools/             # 工具系统
│   │       │   ├── mcp/               # MCP 集成
│   │       │   ├── models/            # 模型工厂
│   │       │   ├── skills/            # Skills 发现/加载
│   │       │   ├── config/            # 配置系统
│   │       │   ├── community/         # 社区工具
│   │       │   └── client.py          # 嵌入式 Python 客户端
│   │       └── pyproject.toml
│   ├── app/                   # 应用层 (未发布)
│   │   ├── gateway/           # FastAPI Gateway API
│   │   └── channels/          # IM 平台集成 (飞书/Slack/Telegram)
│   ├── tests/                 # 测试套件
│   └── docs/                  # 文档
├── frontend/                   # Next.js 前端
└── skills/                     # Agent Skills 目录
    ├── public/                # 公共 Skills (已提交)
    └── custom/                # 自定义 Skills (gitignore)
```

---

## 🔑 核心特性

### 1. Skills & Tools 系统

**Skills** 是结构化能力模块——Markdown 文件定义工作流、最佳实践和引用资源。

**内置 Skills**:
- research (研究)
- report-generation (报告生成)
- slide-creation (幻灯片创建)
- web-page (网页生成)
- image-generation (图像生成)
- video-generation (视频生成)

**Skills 加载机制**:
```
/mnt/skills/public
├── research/SKILL.md
├── report-generation/SKILL.md
├── slide-creation/SKILL.md
├── web-page/SKILL.md
└── image-generation/SKILL.md

/mnt/skills/custom
└── your-custom-skill/SKILL.md ← 用户自定义
```

**渐进式加载**: 仅在任务需要时加载 Skills，保持上下文窗口精简。

**Tools**:
- 核心工具集：web search, web fetch, file operations, bash execution
- 支持通过 MCP servers 和 Python functions 扩展自定义工具
- 社区工具：tavily (搜索), jina_ai (抓取), firecrawl (爬取)

---

### 2. Sub-Agents 子 Agent 系统

**复杂任务分解**: Lead Agent 可动态生成子 Agent，每个子 Agent 拥有：
- 独立的上下文范围
- 专用工具集
- 独立的终止条件

**执行机制**:
```
Lead Agent
    │
    ├─→ Sub-Agent 1 (并行) ──→ 结构化结果 ──┐
    ├─→ Sub-Agent 2 (并行) ──→ 结构化结果 ──┤
    └─→ Sub-Agent 3 (并行) ──→ 结构化结果 ──┴─→ 综合输出
```

**并发控制**:
- `_scheduler_pool`: 3 workers
- `_execution_pool`: 3 workers
- `MAX_CONCURRENT_SUBAGENTS = 3`
- 15 分钟超时

**内置子 Agent**:
- `general-purpose`: 通用 Agent (除 task 外的所有工具)
- `bash`: 命令专家

---

### 3. Sandbox 沙箱系统

**DeerFlow 有自己的计算机**——每个任务获得独立的执行环境：

**虚拟路径系统**:
```
# 沙箱容器内路径
/mnt/user-data/
├── uploads/      # 用户上传文件
├── workspace/    # Agent 工作目录
└── outputs/      # 最终交付物

/mnt/skills/      # Skills 目录
/mnt/acp-workspace/ # ACP Agent 工作区 (只读)
```

**执行模式**:
| 模式 | 描述 | 隔离级别 |
|------|------|----------|
| **Local Execution** | 直接在宿主机运行 | 低 (每线程目录隔离) |
| **Docker Execution** | Docker 容器内运行 | 中 |
| **Kubernetes (Provisioner)** | K8s Pod 内运行 | 高 |

**沙箱工具** (`sandbox/tools.py`):
- `bash`: 执行命令 (带路径转换)
- `ls`: 目录列表 (树形格式，最大 2 层)
- `read_file`: 读取文件 (支持行范围)
- `write_file`: 写入文件 (自动创建目录)
- `str_replace`: 字符串替换

---

### 4. Context Engineering 上下文工程

**长任务上下文管理**:
- **Summarization**: 完成子任务后自动摘要
- **Offloading**: 中间结果卸载到文件系统
- **Compression**: 压缩不再立即相关的内容

**Middleware 链** (按顺序执行):
1. **ThreadDataMiddleware** - 创建每线程目录
2. **UploadsMiddleware** - 注入新上传文件
3. **SandboxMiddleware** - 获取沙箱
4. **DanglingToolCallMiddleware** - 注入占位符 ToolMessages
5. **GuardrailMiddleware** - 工具调用授权检查 (可选)
6. **SummarizationMiddleware** - 上下文缩减 (可选)
7. **TodoListMiddleware** - 任务追踪 (计划模式)
8. **TitleMiddleware** - 自动生成线程标题
9. **MemoryMiddleware** - 队列对话用于异步内存更新
10. **ViewImageMiddleware** - 注入 base64 图像数据
11. **SubagentLimitMiddleware** - 限制并发子 Agent 数量
12. **ClarificationMiddleware** - 拦截澄清请求 (必须最后)

---

### 5. Long-Term Memory 长期记忆

**跨会话记忆**:
- 用户画像、偏好设置、累积知识
- 本地存储，用户完全控制
- 随使用次数增长而优化

**记忆数据结构** (`backend/.deer-flow/memory.json`):
```json
{
  "userContext": {
    "workContext": "...",
    "personalContext": "...",
    "topOfMind": "..."
  },
  "history": {
    "recentMonths": [...],
    "earlierContext": [...],
    "longTermBackground": [...]
  },
  "facts": [
    {
      "id": "fact_001",
      "content": "用户偏好 TypeScript",
      "category": "preference",
      "confidence": 0.95,
      "createdAt": "2026-03-31T00:00:00Z",
      "source": "conversation"
    }
  ]
}
```

**记忆工作流**:
```
1. MemoryMiddleware 过滤消息 (用户输入 + 最终 AI 响应)
2. 队列去抖动 (默认 30 秒)
3. 后台线程调用 LLM 提取上下文更新和事实
4. 原子写入 (临时文件 + 重命名)
5. 下次交互注入前 15 个事实 + 上下文到系统提示
```

**配置** (`config.yaml` → `memory`):
- `enabled`: 总开关
- `debounce_seconds`: 等待时间 (默认 30)
- `max_facts`: 事实数量上限 (默认 100)
- `fact_confidence_threshold`: 置信度阈值 (默认 0.7)

---

### 6. IM Channels 即时通讯集成

**支持平台**:
| 平台 | 传输方式 | 难度 |
|------|----------|------|
| **Telegram** | Bot API (长轮询) | 简单 |
| **Slack** | Socket Mode | 中等 |
| **Feishu/Lark** | WebSocket | 中等 |

**配置示例** (`config.yaml`):
```yaml
channels:
  langgraph_url: http://localhost:2024
  gateway_url: http://localhost:8001
  
  feishu:
    enabled: true
    app_id: $FEISHU_APP_ID
    app_secret: $FEISHU_APP_SECRET
  
  slack:
    enabled: true
    bot_token: $SLACK_BOT_TOKEN
    app_token: $SLACK_APP_TOKEN
  
  telegram:
    enabled: true
    bot_token: $TELEGRAM_BOT_TOKEN
```

**命令支持**:
| 命令 | 描述 |
|------|------|
| `/new` | 开始新对话 |
| `/status` | 显示当前线程信息 |
| `/models` | 列出可用模型 |
| `/memory` | 查看记忆 |
| `/help` | 显示帮助 |

---

### 7. MCP 服务器集成

**MCP (Model Context Protocol)** 支持:
- **传输方式**: stdio, SSE, HTTP
- **OAuth 支持**: `client_credentials`, `refresh_token` 自动刷新
- **懒加载**: 首次使用时加载工具
- **缓存失效**: 配置文件 mtime 变化时自动刷新

**配置** (`extensions_config.json`):
```json
{
  "mcpServers": {
    "filesystem": {
      "enabled": true,
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem"]
    },
    "database": {
      "enabled": true,
      "type": "sse",
      "url": "http://localhost:8080/sse"
    }
  }
}
```

---

### 8. Claude Code 集成

**claude-to-deerflow Skill**:
```bash
npx skills add https://github.com/bytedance/deer-flow --skill claude-to-deerflow
```

**功能**:
- 从 Claude Code 终端发送研究任务
- 选择执行模式：flash (快速), standard, pro (规划), ultra (子 Agent)
- 检查 DeerFlow 健康状态
- 管理线程和对话历史
- 上传文件分析

**环境变量**:
```bash
DEERFLOW_URL=http://localhost:2026
DEERFLOW_GATEWAY_URL=http://localhost:8001
DEERFLOW_LANGGRAPH_URL=http://localhost:2024/api/langgraph
```

---

## 🚀 快速开始

### 一键安装
```bash
# 克隆仓库
git clone https://github.com/bytedance/deer-flow.git
cd deer-flow

# 生成配置文件
make config

# 配置模型 (编辑 config.yaml)
# 设置 API 密钥 (编辑 .env 或 export)

# Docker 模式 (推荐)
make docker-init   # 拉取沙箱镜像
make docker-start  # 启动服务

# 本地开发模式
make check         # 检查依赖
make install       # 安装依赖
make dev           # 启动服务

# 访问 http://localhost:2026
```

### 配置模型示例
```yaml
models:
  - name: gpt-4
    display_name: GPT-4
    use: langchain_openai:ChatOpenAI
    model: gpt-4
    api_key: $OPENAI_API_KEY
    max_tokens: 4096
    temperature: 0.7

  - name: openrouter-gemini-2.5-flash
    display_name: Gemini 2.5 Flash (OpenRouter)
    use: langchain_openai:ChatOpenAI
    model: google/gemini-2.5-flash-preview
    api_key: $OPENAI_API_KEY
    base_url: https://openrouter.ai/api/v1
```

### 推荐模型
DeerFlow 官方推荐:
- **Doubao-Seed-2.0-Code**
- **DeepSeek v3.2**
- **Kimi 2.5**

**模型要求**:
- 长上下文窗口 (100k+ tokens)
- 推理能力 (自适应规划)
- 多模态输入 (图像/视频理解)
- 强工具使用能力 (可靠函数调用)

---

## 🆚 与 Spec-Kit/OpenSpec 对比

| 维度 | DeerFlow | OpenSpec | Spec-Kit |
|------|----------|----------|----------|
| **定位** | SuperAgent 运行时 | 规范驱动开发框架 | 规范驱动开发框架 |
| **核心能力** | 多 Agent 编排 + 沙箱执行 | Delta 规范管理 | 完整规范文档 |
| **架构复杂度** | 高 (多服务 + 沙箱) | 低 (CLI 工具) | 中 (CLI+VSCode) |
| **执行能力** | ✅ 完整沙箱环境 | ❌ 依赖外部 AI | ❌ 依赖外部 AI |
| **子 Agent** | ✅ 动态生成 | ❌ | ❌ |
| **长期记忆** | ✅ 跨会话记忆 | ❌ | ❌ |
| **IM 集成** | ✅ 飞书/Slack/Telegram | ❌ | ❌ |
| **安装方式** | Docker/本地 | npm | npm/Python/VSIX |
| **Stars** | 55,238 | 35,919 | 分散 |
| **适用场景** | 长周期复杂任务 | 规范驱动开发 | 规范驱动开发 |
| **学习曲线** | 陡峭 | 平缓 | 中等 |

### DeerFlow 的独特优势
1. **完整执行环境**: 不只是聊天机器人，有真正的沙箱计算机
2. **多 Agent 编排**: 动态生成子 Agent 并行处理复杂任务
3. **长期记忆**: 跨会话学习用户偏好和工作流
4. **IM 集成**: 直接在飞书/Slack/Telegram 中使用
5. **字节背书**: 官方支持和持续迭代

### DeerFlow 的劣势
1. **复杂度高**: 多服务架构，部署和维护成本高
2. **资源消耗**: Docker + 多服务，内存占用较大
3. **学习曲线**: 需要理解 LangGraph、Agent 系统等概念

---

## 🌟 生态系统

### 官方资源
- **官网**: https://deerflow.tech
- **GitHub**: https://github.com/bytedance/deer-flow
- **文档**: https://github.com/bytedance/deer-flow/tree/main/docs
- **Discord**: 活跃社区

### 社区项目
| 项目 | 描述 |
|------|------|
| **awesome-deerflow** |  curated 资源列表 |
| **deerflow-book** | DeerFlow 源码解析书籍 |
| **deerflow2.0-enhanced** | 中文本地化 + 新 Skills |
| **deer-flow-go** | Go 语言实现版本 |
| **deer-trade** | 交易研究框架 (受 DeerFlow 启发) |
| **on-page-agent** | SEO 页面生成 Agent (基于 DeerFlow) |
| **deerflow4j** | Spring AI Alibaba 实现版本 |

### 第三方资源
- **YouTube**: "ByteDance DeerFlow - Deep Research Agents with a LOCAL LLM!"
- **VentureBeat**: "What is DeerFlow 2.0 and what should enterprises know?"
- **Dev.to**: "DeerFlow 2.0: What It Is, How It Works, and Why Developers Should Pay Attention"
- **DeepLearning.ai**: "DeerFlow 2.0 puts new spin on Claw-like agents"

---

## 💡 关键洞察

### 1. DeerFlow 的设计演进
```
v1.x: Deep Research Framework
  ↓ (社区推动)
v2.0: SuperAgent Harness
  ↓ (未来方向)
通用智能体运行时
```

### 2. 与 OpenClaw 的对比
| 维度 | DeerFlow | OpenClaw |
|------|----------|----------|
| **定位** | SuperAgent 运行时 | 个人 AI 助手运行时 |
| **架构** | 多服务 (LangGraph+Gateway+Frontend) | 单进程 + 工具插件 |
| **沙箱** | Docker/K8s 隔离 | 本地执行 |
| **记忆** | 结构化事实数据库 | Markdown 文件 |
| **Skills** | SKILL.md + 容器路径 | SKILL.md + 本地执行 |
| **IM 集成** | 飞书/Slack/Telegram | 飞书 (当前) |
| **子 Agent** | 动态生成 | sessions_spawn |

### 3. 潜在整合方向
- **DeerFlow × OpenClaw Skills**: 借鉴 Skills 加载机制
- **沙箱执行**: 为 OpenClaw 添加 Docker 沙箱选项
- **长期记忆**: 结构化事实存储 vs Markdown 文件
- **子 Agent 编排**: 改进 sessions_spawn 的并发管理

---

## 🎯 与用户项目的关联

### 你的三个数据分析工具

| 工具 | DeerFlow 整合建议 |
|------|------------------|
| **智能分析报告工具** | 用 DeerFlow 的 report-generation Skill + 子 Agent 并行数据收集 |
| **Small Agent 工具** | 借鉴 DeerFlow 的 subagent 系统，实现动态 Agent 生成 |
| **Open Manuals 工具** | 与 DeerFlow 的 Skills 系统结合，形成文档驱动的扩展机制 |

### 产品化方向
1. **用 DeerFlow 作为执行引擎**: 用户输入分析需求 → DeerFlow 编排子 Agent → 生成报告/仪表板
2. **Skills 市场**: 将你的数据分析能力封装为 DeerFlow Skills
3. **SaaS 验证**: 用 DeerFlow 快速构建 MVP，验证多 Agent 工作流

### 技术借鉴
- **渐进式 Skill 加载**: 仅在需要时加载，节省 token
- **沙箱隔离**: 为敏感数据操作提供安全边界
- **记忆系统**: 跨会话学习用户偏好和分析习惯
- **IM 集成**: 直接在飞书中触发分析任务

---

## 📊 项目活跃度对比

| 项目 | Stars | Forks | 最后更新 | 语言 |
|------|-------|-------|----------|------|
| **DeerFlow** | 55,238 | 6,688 | 2026-03-31 | Python+TS |
| **OpenSpec** | 35,919 | 2,375 | 2026-03-31 | TypeScript |
| **Spec-Kit 生态** | ~124 | ~51 | 分散 | 多语言 |

---

## 🔗 资源汇总

### 官方文档
- **README**: https://github.com/bytedance/deer-flow/blob/main/README.md
- **配置指南**: https://github.com/bytedance/deer-flow/blob/main/backend/docs/CONFIGURATION.md
- **架构概述**: https://github.com/bytedance/deer-flow/blob/main/backend/CLAUDE.md
- **贡献指南**: https://github.com/bytedance/deer-flow/blob/main/CONTRIBUTING.md
- **MCP 服务器**: https://github.com/bytedance/deer-flow/blob/main/backend/docs/MCP_SERVER.md
- **沙箱配置**: https://github.com/bytedance/deer-flow/blob/main/backend/docs/CONFIGURATION.md#sandbox

### 社区资源
- **awesome-deerflow**: https://github.com/lahavi/awesome-deerflow
- **DeerFlow 源码解析**: https://github.com/coolclaws/deerflow-book
- **中文学习版**: https://github.com/lefttooth/deerflow-learn
- **Windows 适配**: https://github.com/hougithub2018/deer-flow-windows

### 第三方分析
- **VentureBeat**: https://venturebeat.com/orchestration/what-is-deerflow-and-what-should-enterprises-know-about-this-new-local-ai
- **DeepLearning.ai**: https://www.deeplearning.ai/the-batch/deerflow-2-0-puts-new-spin-on-claw-like-agents
- **The Sequence**: https://thesequence.substack.com/p/the-sequence-engineering-661-create

---

## ⚠️ 安全提示

DeerFlow 默认部署在本地信任环境 (127.0.0.1)，具有以下高权限能力:
- 系统命令执行
- 文件读写
- 业务逻辑调用

**部署建议**:
- 使用 IP 白名单 (iptables/防火墙 ACL)
- 配置反向代理 + 强认证
- 网络隔离 (专用 VLAN)
- 及时更新安全补丁

---

**调研完成时间**: 2026-03-31 17:46 PDT  
**调研工具**: GitHub API, gh CLI, curl, web_fetch
