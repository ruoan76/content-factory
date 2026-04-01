# OpenSpec 项目调研报告

**调研时间**: 2026-03-31  
**核心项目**: Fission-AI/OpenSpec

---

## 📌 核心发现

**OpenSpec** 是一个轻量级、灵活的**规范驱动开发 (SDD)** 框架，专为 AI 编程助手设计。与 GitHub Spec-Kit 的"严格阶段门禁"不同，OpenSpec 强调**流动而非僵化、迭代而非瀑布**。

### 项目概况

| 指标 | 数据 |
|------|------|
| **Stars** | 35,919 ⭐ |
| **Forks** | 2,375 |
| **语言** | TypeScript |
| **创建时间** | 2025-08-05 |
| **最后更新** | 2026-03-31 (今日活跃) |
| **npm 下载** | 月下载量可观 |
| **官网** | https://openspec.dev/ |
| **Discord** | 14 万 + 在线用户 |

**链接**: https://github.com/Fission-AI/OpenSpec

---

## 🎯 核心理念

```text
→ fluid not rigid      (流动而非僵化)
→ iterative not waterfall (迭代而非瀑布)
→ easy not complex     (简单而非复杂)
→ built for brownfield not just greenfield (支持存量项目)
→ scalable from personal projects to enterprises (从小项目到企业级)
```

---

## 🚀 快速开始

### 安装
```bash
npm install -g @fission-ai/openspec@latest
```

### 初始化项目
```bash
cd your-project
openspec init
```

### 开始第一个功能
```text
/opsx:propose add-dark-mode
```

---

## 📁 目录结构

```
openspec/
├── specs/              # 系统当前行为的"单一事实来源"
│   └── <domain>/
│       └── spec.md
├── changes/            # 提议的变更 (每个变更一个文件夹)
│   └── <change-name>/
│       ├── proposal.md    # "为什么"和"做什么"
│       ├── design.md      # "怎么做"技术方案
│       ├── tasks.md       # 实现清单
│       └── specs/         # Delta 规范 (变更部分)
│           └── <domain>/
│               └── spec.md
└── config.yaml         # 项目配置 (可选)
```

### 两个核心目录

| 目录 | 作用 |
|------|------|
| **`specs/`** | 系统的"单一事实来源"，按领域组织 (如 `specs/auth/`, `specs/payments/`) |
| **`changes/`** | 提议的修改，每个变更独立文件夹，完成后合并到主 specs |

---

## 🔄 工作流

### 默认快速路径 (Core Profile)
```
/opsx:propose ──► /opsx:apply ──► /opsx:archive
```

### 扩展路径 (Expanded Profile)
```
/opsx:new ──► /opsx:ff 或 /opsx:continue ──► /opsx:apply ──► /opsx:verify ──► /opsx:archive
```

**配置方式**: `openspec config profile` 然后 `openspec update`

---

## 📝 核心工件 (Artifacts)

| 工件 | 目的 |
|------|------|
| `proposal.md` | 意图、范围、方法——"为什么做"和"做什么" |
| `specs/` | Delta 规范，显示 ADDED/MODIFIED/REMOVED |
| `design.md` | 技术方法和架构决策——"怎么做" |
| `tasks.md` | 带复选框的实现清单 |

### 工件迭代关系
```
proposal ──► specs ──► design ──► tasks ──► implement
   ▲           ▲          ▲                    │
   └───────────┴──────────┴────────────────────┘
            在学习过程中可随时更新
```

---

## 🔑 核心概念：Delta 规范

Delta 规范是 OpenSpec 的关键创新，显示**相对于当前规范的变更**。

### 格式示例
```markdown
# Delta for Auth

## ADDED Requirements

### Requirement: Two-Factor Authentication
The system MUST require a second factor during login.

#### Scenario: OTP required
- GIVEN a user with 2FA enabled
- WHEN the user submits valid credentials
- THEN an OTP challenge is presented

## MODIFIED Requirements

### Requirement: Session Timeout
The system SHALL expire sessions after 30 minutes of inactivity.
(Previously: 60 minutes)

## REMOVED Requirements

### Requirement: Remember Me
(Deprecated in favor of 2FA)
```

### 归档时的合并规则
1. **ADDED** → 追加到主规范
2. **MODIFIED** → 替换现有版本
3. **REMOVED** → 从主规范删除

变更文件夹移动到 `openspec/changes/archive/` 保留审计历史。

---

## 💬 Slash Commands

### 核心命令
| 命令 | 作用 |
|------|------|
| `/opsx:propose` | 创建变更 (快速路径) |
| `/opsx:apply` | 实现任务 |
| `/opsx:archive` | 归档变更，合并规范 |
| `/opsx:explore` | 探索现有规范 |

### 扩展命令 (需配置)
| 命令 | 作用 |
|------|------|
| `/opsx:new` | 创建新变更 (分步) |
| `/opsx:ff` | Fast-forward 推进变更 |
| `/opsx:continue` | 继续变更 |
| `/opsx:verify` | 验证实现 |
| `/opsx:sync` | 同步状态 |
| `/opsx:bulk-archive` | 批量归档 |
| `/opsx:onboard` | 新项目引导 |

### CLI 命令
```bash
openspec list              # 列出活跃变更
openspec show <name>       # 查看变更详情
openspec validate <name>   # 验证规范格式
openspec view              # 交互式仪表盘
openspec update            # 更新 AI 指令
```

---

## 🆚 与 Spec-Kit 对比

| 维度 | OpenSpec | Spec-Kit (GitHub) |
|------|----------|-------------------|
| **哲学** | 流动、迭代、轻量 | 严格、阶段门禁、完整 |
| **学习曲线** | 低，快速上手 | 较高，Python 依赖 |
| **目录结构** | `openspec/` 集中管理 | `.claude/` + `.speckit/` 分散 |
| **规范格式** | Delta 规范 (ADDED/MODIFIED/REMOVED) | 完整规范文档 |
| **归档机制** | 自动合并 Delta 到主规范 | 手动管理 |
| **AI 工具支持** | 20+ 工具 | 主要 Claude Code |
| **可视化** | 有 Dashboard | VS Code 扩展 (Companion) |
| **适用场景** | 存量项目 + 新项目 | 新项目为主 |
| **Stars** | 35,919 | 核心 CLI 较小，生态分散 |

### OpenSpec 的优势
- ✅ **更轻量**: 无 Python 依赖，纯 Node.js
- ✅ **Delta 规范**: 清晰显示变更，避免重复文档
- ✅ **自动合并**: 归档时自动整合到主规范
- ✅ **存量项目友好**: 专为 brownfield 设计
- ✅ **工具中立**: 支持 20+ AI 助手

### Spec-Kit 的优势
- ✅ **更完整**: 8 阶段流水线，严格质量门禁
- ✅ **生态丰富**: 多个衍生项目 (Companion, PIV 等)
- ✅ **VS Code 集成**: Companion 扩展提供 GUI
- ✅ **TDD 强制**: PIV 等项目强调测试驱动

---

## 🌟 特色功能

### 1. OpenSpec Dashboard
交互式仪表盘，可视化查看所有变更状态。

```bash
openspec view
```

### 2. 多语言支持
支持中文等非英语规范编写。

### 3. 遥测 (可选关闭)
收集匿名使用统计，仅命令名和版本。
```bash
export OPENSPEC_TELEMETRY=0
```

### 4. 团队协作
团队用户可访问专属 Slack 频道 (teams@openspec.dev)。

### 5. 模型推荐
- **推荐**: Opus 4.5, GPT 5.2 (规划和实现)
- **上下文卫生**: 实现前清理上下文窗口

---

## 📦 安装选项

### npm
```bash
npm install -g @fission-ai/openspec@latest
```

### pnpm / yarn / bun / nix
均支持，详见 [docs/installation.md](https://github.com/Fission-AI/OpenSpec/blob/main/docs/installation.md)

### 更新
```bash
npm install -g @fission-ai/openspec@latest
openspec update  # 在每个项目中更新 AI 指令
```

---

## 🔗 生态系统

### 相关项目 (GitHub 搜索)
| 项目 | 描述 |
|------|------|
| **Fission-AI/OpenSpec** | 核心项目 ⭐35,919 |
| **wenqingyu/ralphy-openspec** | Ralph loop + OpenSpec 集成 (Cursor/OpenCode/ClaudeCode) |
| **ForceInjection/OpenSpec-practise** | OpenSpec 实战指南 (中文) |
| **Octane0411/opencode-plugin-openspec** | OpenCode 插件，添加 'openspec-plan' 模式 |
| **wordflowlab/novel-writer-openspec** | 小说写作的 OpenSpec 方法论探索 |
| **zhuzhaoyun/OpenSpec** | 企业级智能长文档生成平台 (中文) |

### 社区资源
- **官网**: https://openspec.dev/
- **Discord**: https://discord.gg/YctCnvvshC
- **X/Twitter**: @0xTab
- **npm**: https://www.npmjs.com/package/@fission-ai/openspec

---

## 🎯 实战示例：添加深色模式

### 1. 提议变更
```text
You: /opsx:propose add-dark-mode

AI:  Created openspec/changes/add-dark-mode/
     ✓ proposal.md — why we're doing this, what's changing
     ✓ specs/       — requirements and scenarios
     ✓ design.md    — technical approach
     ✓ tasks.md     — implementation checklist
     Ready for implementation!
```

### 2. proposal.md 示例
```markdown
# Proposal: Add Dark Mode

## Intent
Users have requested a dark mode option to reduce eye strain
during nighttime usage.

## Scope
- Add theme toggle in settings
- Support system preference detection
- Persist preference in localStorage

## Approach
Use CSS custom properties for theming with a React context
for state management.
```

### 3. Delta 规范示例
```markdown
# Delta for UI

## ADDED Requirements

### Requirement: Theme Selection
The system SHALL allow users to choose between light and dark themes.

#### Scenario: Manual toggle
- GIVEN a user on any page
- WHEN the user clicks the theme toggle
- THEN the theme switches immediately
- AND the preference persists across sessions
```

### 4. 实现
```text
You: /opsx:apply

AI:  Working through tasks...
     ✓ 1.1 Created ThemeContext with light/dark state
     ✓ 1.2 Added CSS custom properties to globals.css
     ...
     All tasks complete!
```

### 5. 归档
```text
You: /opsx:archive

AI:  Archiving add-dark-mode...
     ✓ Merged specs into openspec/specs/ui/spec.md
     ✓ Moved to openspec/changes/archive/2025-01-24-add-dark-mode/
     Done! Ready for the next feature.
```

---

## 💡 关键洞察

### 1. OpenSpec 的设计哲学
- **增量优于完整**: Delta 规范避免重复写完整文档
- **流动优于僵化**: 可随时回溯更新早期工件
- **实用优于理想**: 支持存量项目，不要求从零开始

### 2. 与 Spec-Kit 的定位差异
| 场景 | 推荐 |
|------|------|
| 快速启动个人项目 | OpenSpec |
| 企业级严格流程 | Spec-Kit (jmanhype 8 阶段) |
| 存量项目改造 | OpenSpec |
| TDD 强制要求 | PIV-SpecKit |
| VS Code GUI 偏好 | Spec-Kit Companion |

### 3. 为什么 OpenSpec 更受欢迎 (35k+ stars)
- ✅ **低门槛**: npm 一键安装，无 Python 依赖
- ✅ **轻量级**: 不强制完整流程，可快速开始
- ✅ **Delta 创新**: 清晰显示变更，归档自动合并
- ✅ **工具中立**: 不绑定特定 AI 助手
- ✅ **社区活跃**: Discord 活跃，今日仍在更新

---

## 🎯 与用户项目的关联

### 你的三个数据分析工具

| 工具 | OpenSpec 整合建议 |
|------|------------------|
| **智能分析报告工具** | 用 `proposal.md` 定义报告生成逻辑，`tasks.md` 追踪实现 |
| **Small Agent 工具** | 用 Delta 规范管理 Agent 行为变更，归档时合并 |
| **Open Manuals 工具** | OpenSpec 的 `specs/` 可与 Open Manuals 文档层结合 |

### 产品化方向
1. **用 OpenSpec 规范化开发流程**: 每个功能变更都有完整的 proposal→design→tasks 记录
2. **Delta 规范作为版本对比**: 清晰显示每个版本的功能增减
3. **归档历史作为产品演进文档**: `changes/archive/` 自动成为产品迭代日志

### SaaS 验证
- 用 OpenSpec 快速迭代 MVP，每个功能变更可追溯
- 归档的规范可作为客户文档基础
- 团队协作时可共享 `specs/` 作为单一事实来源

---

## 📊 项目对比总览

| 维度 | OpenSpec | Spec-Kit 生态 |
|------|----------|---------------|
| **Stars** | 35,919 | 分散 (57+27+26+14) |
| **安装** | npm 一键 | Python/CLI/VSIX |
| **学习曲线** | 低 | 中 - 高 |
| **规范格式** | Delta (增量) | 完整文档 |
| **归档** | 自动合并 | 手动 |
| **AI 支持** | 20+ 工具 | 主要 Claude Code |
| **可视化** | Dashboard CLI | VS Code 扩展 |
| **适用** | 存量 + 新 | 新为主 |
| **TDD** | 可选 | 强制 (PIV) |
| **社区** | Discord 活跃 | 分散多项目 |

---

## 🔗 资源汇总

### 官方文档
- **Getting Started**: https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md
- **Workflows**: https://github.com/Fission-AI/OpenSpec/blob/main/docs/workflows.md
- **Commands**: https://github.com/Fission-AI/OpenSpec/blob/main/docs/commands.md
- **CLI Reference**: https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md
- **Supported Tools**: https://github.com/Fission-AI/OpenSpec/blob/main/docs/supported-tools.md
- **Multi-Language**: https://github.com/Fission-AI/OpenSpec/blob/main/docs/multi-language.md

### 社区
- **Discord**: https://discord.gg/YctCnvvshC
- **X/Twitter**: https://x.com/0xTab
- **团队咨询**: teams@openspec.dev

---

**调研完成时间**: 2026-03-31 04:51 PDT  
**调研工具**: GitHub API, gh CLI, curl
