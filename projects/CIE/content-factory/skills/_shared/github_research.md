# GitHub 方案调研沉淀（用于 Skill 完善）

本文用于沉淀可复用的开源方案，不绑定单一框架；执行范式仍为**模型驱动优先**。

## 1) 热点采集与主题发现（A/B）

- `MaartenGr/BERTopic`：语义嵌入 + 聚类 + 可解释主题标签，适合热点聚类与主题可读化。  
- `news-trend-analysis`（社区项目）：新闻抓取、主题建模、情绪分析、可视化的流水线参考。

建议吸收：
- 先做来源去重和清洗，再做语义聚类（不要直接关键词聚类）。
- 主题输出时保留 `source_refs` 与 `rank_scores`，便于审计。

## 2) 文章生成与事实校验（C）

- `Cartus/Automated-Fact-Checking-Resources`：事实核查研究资源集合。  
- `HITsz-TMG/awesome-llm-attributions`：LLM 归因与证据支撑方法集合。
- **本仓库**：`mvanhorn/last30days-skill`（安装于 `skills/last30days/`）用于 **近 30 天**多源检索与结构化材料；执行约定见 [`article.research`](../article.research/SKILL.md)。

建议吸收：
- 采用“先提纲后正文再引用核对”的三段式生成。
- 文章每个关键结论要能映射到 `citations[]`。

## 3) 幻灯片生成（D）

- `marp-team/marp`：Markdown 幻灯片生态。  
- `ebibibi/marp2pptx`：从 Marp 生成可编辑 PPTX 的社区实践。

建议吸收：
- 模型先产出 `slides.json`（结构真源），再渲染到具体格式。  
- 强制信息密度门槛（每页 bullet 上限）+ `visual_hint`。

## 4) 视频流水线（E/F）

- FFmpeg 生态（行业事实标准）：字幕、拼接、转码、音画合成。  
- TTS + 字幕模板流水线（社区通用模式）：先口播脚本，后时间轴，再合成。

建议吸收：
- 统一 `timing_mode` 主时钟（推荐 `audio_master`）。  
- 成片前执行技术门禁（可解码、字幕存在、时长合理）。

## 5) 编排与质检门禁

- `prefecthq/prefect`：工作流状态管理、重试、可恢复思想。  
- `great-expectations/great_expectations`：数据/产物质量门禁思想。

建议吸收：
- 状态机 + 可恢复 + 门禁前置：失败要“可解释、可恢复、可追溯”。  
- 每阶段落 `qc_report`，允许 profile 分级（minimal/standard/strict）。

## 6) 采用策略

- 本项目不直接“照搬框架”，而是吸收其**模式**：
  - 语义聚类（BERTopic 思路）
  - 结构先行（slides/storyboard JSON）
  - 状态机可恢复（orchestrator）
  - 质量门禁（qa.gate + qa.*）

