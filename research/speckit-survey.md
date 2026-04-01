# SpecKit 项目调研报告

**调研时间**: 2026-03-31  
**调研范围**: SpecKit 生态及相关项目

---

## 📌 核心发现

SpecKit 是 GitHub 推动的**规范驱动开发 (Spec-Driven Development, SDD)** 工具链，通过结构化规范文件 + AI 助手实现从"先写代码后补文档"到"先定义规范再生成代码"的范式转变。

---

## 🔍 主要项目

### 1. alfredoperez/speckit-companion ⭐ 27
**类型**: VS Code 扩展  
**语言**: TypeScript  
**创建**: 2025-12  
**更新**: 2026-03-30 (非常活跃)

**核心功能**:
- 可视化工作流编辑器 (Specify → Plan → Tasks → Done 四阶段)
- 规范文档的内联评论审查
- 支持多 AI 提供商 (Claude Code, GitHub Copilot CLI, Gemini CLI, Codex CLI)
- 可自定义工作流和命令
- 侧边栏管理 Specs/Steering/Agents/Skills/Hooks

**关键特性**:
- 支持自定义工作流 (如 Agent Teams Lite)
- 可配置多个规范目录
- 支持子文件/子目录结构
- 自定义命令按钮 (Verify, Archive, Commit, Create PR 等)

**平台支持**: macOS, Linux, Windows WSL (不支持原生 Windows)

**链接**: https://github.com/alfredoperez/speckit-companion

---

### 2. dceoy/speckit-agent-skills ⭐ 57
**类型**: Agent Skills 集合  
**语言**: Shell  
**创建**: 2026-01  
**更新**: 2026-03-31 (今日更新)

**描述**: 为 Spec Kit 提供的 Agent Skills，是最活跃的 SpecKit 衍生项目之一。

**链接**: https://github.com/dceoy/speckit-agent-skills

---

### 3. jmanhype/speckit ⭐ 14
**类型**: Claude Code 工作流框架  
**语言**: Shell  
**创建**: 2025-11  
**更新**: 2026-03-29

**核心功能**: 8 阶段完整流水线

**流水线阶段**:
```
/speckit.constitution  → 定义项目原则
/speckit.specify       → 编写功能规范 (WHAT/WHY)
/speckit.clarify       → 解决歧义
/speckit.plan          → 创建技术计划 (HOW)
/speckit.checklist     → 生成质量检查清单
/speckit.tasks         → 生成依赖排序的任务列表
/speckit.analyze       → 跨工件一致性验证
/speckit.implement     → 执行实现 + 测试门禁
```

**组件**:
- **15 个 Slash Commands** (包括 Linear 集成)
- **7 个 Agents** (OpenAPI 作者、后端工程师、前端工程师、集成测试、规范验证等)
- **4 个 Skills** (工作流指导、Beads 集成、规范验证、项目标准)
- **10 个 Bash 脚本** (Git Hooks、Beads 集成、CI 验证等)
- **5 个 Hooks** (阶段门禁、编辑后、压缩前、会话开始、测试门禁)
- **7 个模板** (规范、计划、任务、检查清单等)

**可选集成**:
- Beads (持久化问题追踪器)
- Linear (项目管理)

**限制**: 仅支持 Claude Code CLI

**链接**: https://github.com/jmanhype/speckit

---

### 4. galando/piv-speckit ⭐ 26
**类型**: PIV 方法论 + SpecKit 混合框架  
**语言**: HTML  
**版本**: 4.4.0  
**创建**: 2026-01

**核心理念**: PIV = Prime → Implement → Validate

**工作流**:
```
1. PLAN (自动加载上下文 + 结构化规范)
   → 创建 spec.md (WHAT), plan.md (HOW), tasks.md (DO), quickstart.md

2. IMPLEMENT (严格 TDD)
   → RED: 先写失败测试
   → GREEN: 写最小代码通过测试
   → REFACTOR: 重构保持测试绿色

3. VALIDATE (自动验证)
   → 测试通过率、覆盖率≥80%、安全扫描、TDD 合规

4. COMMIT
   → 约定式提交
```

**关键特性**:
- 零配置启动 (`/piv-speckit:plan-feature`)
- 自动激活 Skills (TDD、代码审查、安全)
- 上下文分层加载 (~15KB，不加载整个代码库)
- 技术栈无关 (Spring Boot, Node.js, Python, React 等)

**链接**: https://github.com/galando/piv-speckit  
**可视化指南**: https://galando.github.io/piv-speckit/

---

### 5. kkawailab/speckit-tutorial ⭐ (教程集)
**类型**: 日语教程项目  
**创建**: 2026-03-17

**三个渐进式教程**:
1. **基础编 - ToDo 应用** (30 分钟): 基本工作流体验
2. **中級编 - RESTful API** (60 分钟): 多规范文件管理、迭代改进
3. **応用编 - 微服务** (90 分钟): 复杂系统架构、事件驱动设计

**安装方式**:
```bash
uv tool install specify-cli --from git+https://github.com/github/spec-kit.git
```

**链接**: https://github.com/kkawailab/speckit-tutorial

---

## 🧩 生态系统分析

### 项目关系图
```
github/spec-kit (官方核心)
    │
    ├── alfredoperez/speckit-companion (VS Code 扩展，可视化 UI)
    ├── dceoy/speckit-agent-skills (Agent Skills 集合，最活跃)
    ├── jmanhype/speckit (8 阶段完整流水线，Beads 集成)
    ├── galando/piv-speckit (PIV 方法论混合，严格 TDD)
    └── kkawailab/speckit-tutorial (日语教程集)
```

### 共同特征
1. **规范驱动**: 所有项目都遵循"规范先行"理念
2. **AI 助手集成**: 主要支持 Claude Code，部分支持 Copilot/Gemini
3. **结构化 Markdown**: 规范、计划、任务都以 Markdown 工件形式存在
4. **可插拔架构**: 支持自定义工作流、命令、Agents、Skills
5. **质量门禁**: 测试门禁、规范验证、一致性检查

### 差异化定位
| 项目 | 定位 | 目标用户 |
|------|------|----------|
| speckit-companion | VS Code 可视化扩展 | 偏好 GUI 的开发者 |
| speckit-agent-skills | Agent Skills 库 | 需要预构建技能的团队 |
| jmanhype/speckit | 完整 8 阶段流水线 | 需要严格流程的企业 |
| piv-speckit | PIV+TDD 混合 | 测试驱动开发倡导者 |
| speckit-tutorial | 学习资源 | 初学者 |

---

## 💡 关键洞察

### 1. 规范驱动开发的核心价值
- **减少返工**: 先定义 WHAT/HOW，再生成代码
- **知识沉淀**: 规范文档即代码，可版本控制
- **团队协作**: 规范作为单一事实来源，减少沟通成本
- **AI 对齐**: 结构化规范让 AI 更准确理解意图

### 2. 工作流模式对比
| 模式 | 阶段数 | 特点 |
|------|--------|------|
| Companion | 4 阶段 | 轻量、可视化、可定制 |
| jmanhype | 8 阶段 | 完整、严格、含验证环节 |
| PIV | 3 阶段 | 简洁、TDD 强制、自动验证 |

### 3. 技术趋势
- **多 AI 提供商支持**: 从单一 Claude Code 扩展到 Copilot/Gemini/Codex
- **项目管理集成**: Linear、GitHub Issues、Beads 等双向同步
- **可视化增强**: VS Code 扩展提供 GUI 工作流编辑器
- **教程生态**: 日语教程出现，说明社区正在扩大

---

## 🔗 相关资源

### 官方资源
- GitHub Spec-Kit: https://github.com/github/spec-kit (核心 CLI)
- SpecKit Companion: https://github.com/alfredoperez/speckit-companion
- PIV Spec-Kit 可视化指南: https://galando.github.io/piv-speckit/

### 安装方式
```bash
# 官方 CLI
uv tool install specify-cli --from git+https://github.com/github/spec-kit.git

# VS Code 扩展
# 从 .vsix 文件或 VS Code Marketplace 安装

# PIV Spec-Kit 插件
/plugin marketplace add galando/piv-speckit
/plugin install piv-speckit
```

---

## 📊 项目活跃度对比

| 项目 | Stars | Forks | 最后更新 | 语言 |
|------|-------|-------|----------|------|
| speckit-agent-skills | 57 | 8 | 2026-03-31 | Shell |
| speckit-companion | 27 | 12 | 2026-03-30 | TypeScript |
| piv-speckit | 26 | 2 | 2026-03-29 | HTML |
| speckit (jmanhype) | 14 | 2 | 2026-03-29 | Shell |
| speckit-tutorial | - | - | 2026-03-17 | - |

---

## 🎯 建议与下一步

### 如果用户想尝试 SpecKit:
1. **初学者**: 从 `kkawailab/speckit-tutorial` 的 ToDo 应用开始
2. **偏好 GUI**: 安装 `speckit-companion` VS Code 扩展
3. **严格流程**: 使用 `jmanhype/speckit` 的 8 阶段流水线
4. **TDD 倡导者**: 选择 `piv-speckit` 的严格 TDD 工作流

### 与用户现有项目的关联
用户已开发的三个数据分析工具可以考虑:
- 用 SpecKit 规范化现有工具的文档和开发流程
- 将 Open Manuals 扩展性与 SpecKit 的 Skills 系统结合
- 为 Small Agent 项目添加结构化规范层

### 潜在整合方向
- **OpenClaw Skills × SpecKit Skills**: 探索技能系统互通
- **数据分析工具产品化**: 用 SpecKit 规范产品文档和开发流程
- **SaaS 验证**: 用 SpecKit 工作流快速迭代 MVP

---

**调研完成时间**: 2026-03-31 04:45 PDT  
**调研工具**: GitHub API, gh CLI, curl
