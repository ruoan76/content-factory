# MEMORY.md - 长期记忆

_最后更新：2026-04-02_

---

## 📌 关于用户

### 项目与技术方向
- **数据分析工具开发**：用户已开发完成三个小工具项目
  1. 智能分析报告工具 - 自动生成分析报告的自动化工具
  2. 基于 Small Agent 的数据分析工具 - 聚焦数据分析，使用 small agent 实现
  3. 基于 Open Manuals 的扩展性数据分析工具 - 有前端交互的扩展性平台

- **技术栈组合**：
  - 数据分析
  - 小模型 Agent（Small Agent / smolagents）
  - Open Manuals（文档驱动扩展）
  - 前端交互

- **下一步方向（待确认）**：
  - 产品化包装（文档/演示/案例）
  - 内容素材拆解（系列文章、教程）
  - SaaS 前置验证（MVP → 小范围收费测试）

### 时区
- America/Los_Angeles (PDT)

### TTS 配置
- **默认**: macOS `say` 命令（免费）
- **默认声音**: Ting-Ting（普通话女声）
- **备选**: Mei-Jia（普通话）、Samantha（英语）
- **ElevenLabs**: 需 Starter 订阅（$5/月）才能用 API

### Obsidian 配置
- **仓库位置**: `~/Documents/Obsidian/ruoan/knowledge1/`
- **集成状态**: ✅ 已激活（2026-03-26）
- **CLI 工具**: `workspace/scripts/obsidian-cli.sh`
- **工作流**: 直接文件操作，无需 API

---

## 📌 重要项目与决策

### 目录管理规范 (2026-04-03) ⭐

**原则**: 
1. 下载/安装项目时必须直接放到规范目录，禁止先放根目录再移动
2. 新增文件时先判断类型，放到正确目录
3. 发现规范不合理时，及时调整规范本身

```
workspace/
├── projects/          # 你的产品项目（持续开发的商业/个人项目）
├── research/          # 调研报告（开源项目分析、技术选型、竞品研究）
├── skills/            # AgentSkills（ClawHub 技能、自定义技能）
├── docs/              # 专题文档（集成方案、技能文档、技术规范）
└── memory/            # 日常笔记（按日期 YYYY-MM-DD.md）
```

**分类标准**:
- `projects/` - 你的产品，有商业价值，持续维护（如 claw-code）
- `research/` - 学习评估，技术调研，不是你的产品（如 cognee）
- `skills/` - 可复用技能，可集成到工作流（如 last30days）
- `docs/` - 专题文档，集成方案，技术规范（如 n8n, ollama）
- `memory/` - 日常笔记，临时记录（按日期命名）

**错误案例**:
```bash
# ❌ 错误：直接克隆到根目录
git clone <url> cognee-demo

# ✅ 正确：直接克隆到目标目录
mkdir -p research/cognee
git clone <url> research/cognee
```

**根目录只保留**:
- 配置文件（AGENTS.md, SOUL.md, USER.md, TOOLS.md, MEMORY.md, HEARTBEAT.md, IDENTITY.md）
- 系统文件（.git, .DS_Store）
- 临时测试文件（用完即删）

**发现问题的处理流程**:
1. 发现文件放错 → 立即移动到正确位置
2. 发现规范不合理 → 修改规范，然后整理现有文件
3. 不确定放哪里 → 先放 research/，后续再整理

---

### Superpowers 集成评估 (2026-03-26)
- **项目**：obra/superpowers - 基于可组合技能的软件开发工作流系统
- **状态**：已分析完成，尚未集成
- **关键发现**：
  - Superpowers 依赖显式触发（`<SKILL: xxx>`）、技能链依赖关系、标准化 SKILL.md 格式
  - 与 OpenClaw 当前技能系统是不同架构
  - 集成需实现：技能发现机制、技能触发规则、技能执行器、技能链管理
- **文档**：已写入飞书文档 https://feishu.cn/docx/PsOQdMsTwo3txyxEofVcBRHgnTd

---

## 📌 工作流与偏好

### 记忆系统规则
- **日常记录**：`memory/YYYY-MM-DD.md` - 原始日志，记录当天发生的事
- **长期记忆**：`MEMORY.md` - 提炼的重要信息，定期从日常记录中整理
- **更新频率**：每几天回顾日常记录，将值得长期保存的内容迁移到 MEMORY.md

### 沟通渠道
- 主要使用飞书 (Feishu) 进行直接对话

---

## 📌 重要项目与决策（续）

### n8n 写作工作流部署 (2026-04-02)
- **项目**：n8n + OpenClaw 全自动写作工作流
- **状态**：✅ 已部署运行中
- **功能**：定时触发 → 文章生成 → 飞书通知
- **配置**：Docker 部署 n8n，Webhook 调用 OpenClaw
- **文档**：`workspace/n8n-setup.md`, `workspace/n8n-writing-workflow.json`

### 合同解读服务 (2026-04-02)
- **项目**：中国烟草四川省公司合同解读
- **金额**：¥4,420,000 元
- **周期**：12 个月
- **产出**：完整合同解读报告（飞书文档 + 本地 Markdown）
- **文档**：`workspace/合同解读 - 烟草四川.md`

### 记忆系统整理 (2026-04-02)
- **决策**：采用方案 A（日常笔记 + 专题文档分离）
- **行动**：
  - 5 个专题文档移动到 `docs/`（按主题分类）
  - 2 个日常笔记保留在 `memory/`（按日期）
  - 创建完整索引系统（memory/README.md, docs/README.md 等）
- **目的**：保持时间线完整性，便于查找和追溯

### 技能配置更新 (2026-04-02)
- **新增**：web-search, tavily-search, github
- **API Key**：Tavily 搜索 API 已配置
- **位置**：`~/.openclaw/openclaw.json`

---

## 📌 待办与关注

### 持续关注
- GitHub 热门项目动态（AI agent、工作流编排方向）
- Superpowers 集成可行性研究
- 用户项目的产品化进展
- n8n 工作流运行情况

### 待确认事项
- 三个小工具项目的产品化方向
- 是否需要 SaaS 化验证
- 视频工作流方案选择（A/B/C）

### 待解决问题
- 飞书文档 API 权限问题（文档创建成功，写入失败）
- 合同乙方信息补充

---

_此文件应定期回顾和更新，保持精炼和相关性。_
