# MEMORY.md - 长期记忆

_最后更新：2026-03-26_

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

## 📌 待办与关注

### 持续关注
- GitHub 热门项目动态（AI agent、工作流编排方向）
- Superpowers 集成可行性研究
- 用户项目的产品化进展

### 待确认事项
- 三个小工具项目的产品化方向
- 是否需要 SaaS 化验证

---

_此文件应定期回顾和更新，保持精炼和相关性。_
