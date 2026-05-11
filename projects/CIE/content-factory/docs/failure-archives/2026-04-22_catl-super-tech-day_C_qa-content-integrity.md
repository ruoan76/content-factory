# 失败归档：2026-04-22_catl-super-tech-day / C / qa.content_integrity

## 1) 事件摘要
- 归档 ID：`FAIL-20260422-01`
- 发生时间：`2026-04-22`
- run：`runs/2026-04-22_catl-super-tech-day`
- 阶段：`C`
- QA 名称：`qa.content_integrity`
- 严重级别：`P2`
- 结论：`阻塞（待重构 release 稿）`

## 2) 触发条件（Trigger）
- 触发命令：`python3 tools/qa_gate.py --run-dir runs/2026-04-22_catl-super-tech-day --stage C`
- 触发前状态：A 阶段已通过，进入 C 阶段出稿质量门禁
- 触发信号：`Process-oriented headings found: 5`

## 3) 证据（Evidence）
- 报告文件：`runs/2026-04-22_catl-super-tech-day/qc/C_integrity_report.json`
- 核心指标：
  - `h2_count = 46`
  - `process_heading_hits = 5`
  - `template_term_count = 71`
  - `chars = 20198`
- 关键命中标题：
  - `八、三万字扩写路线图（本稿后续计划）`
  - `二十六、阶段结论（第二轮扩写后）`
  - `三十二、第三轮阶段结论`
  - `三十九、第四轮阶段结论`
  - `四十四、第五轮阶段结论`

## 4) 根因分析（Root Cause）
- 直接原因（现象层）：连续扩写中将“过程管理信息”直接沉淀到交付正文，触发过程标题 blocker。  
- 系统原因（流程层）：此前缺少 release/working 双版本硬约束，追加式写作未强制“重排轮”。  
- 放大因素（执行层）：章节数失控（46 个 H2）与模板词频偏高（71）同步放大可读性与完整性风险。

## 5) 修复动作（Fix Actions）
- 立即止血：将 C 阶段默认门禁改为执行 `qa.content_integrity`，阻止问题稿继续流入下游。  
- 结构性修复：落地 B1-02 双版本规范（`article_release.md` / `article_working.md`）并规定 `article.json` 只绑定 release。  
- 回归验证命令：
  - `python3 tools/qa_gate.py --run-dir runs/2026-04-22_catl-super-tech-day --stage C`
  - `python3 tools/content/qa_content_integrity.py --input "runs/2026-04-22_catl-super-tech-day/articles/article_release.md" --profile longform --report "runs/2026-04-22_catl-super-tech-day/qc/C_integrity_report_release.json"`

## 6) 复发防线（Prevention）
- 流程防线：每 2 轮扩写必须执行一次全稿“重排轮”，禁止过程标题进入 release。  
- 工具防线：C 阶段 `qa_gate` 默认检查 `qa.content_integrity`（blocker 强制拦截）。  
- 模板防线：发布稿固定 8-12 主章节，方法模板与教学 rubric 仅保留在 working 稿。

## 7) 关闭条件（Exit Criteria）
- [ ] blocker 清零
- [ ] 对应 QA 报告 `passed=true`
- [ ] `state.json` 从 blocked 恢复
- [x] 执行状态文档已回写

## 8) 复盘结论（Lessons）
- “扩写速度”必须被“结构重排节奏”约束，否则质量会指数衰减。  
- QA 工具应绑定流程阶段与内容形态，不应绑定题材。  
- 失败归档要在当次事故中落地，才能形成真正可复用的复发防线。

