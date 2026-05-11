# 热点 → 主题 → 文章 → PPT → 视频（Skill 流水线）

本项目**不是传统代码仓库**，而是一套基于 **Skill 编排、资产目录与质量门禁** 的「内容工厂」流程定义与运行约定。

## 文档索引

| 文档 | 说明 |
|------|------|
| [docs/规划设计方案.md](./docs/规划设计方案.md) | 目标与合规/密钥、流水线、数据契约、Skill（含 `deck.assets` 与 **质检 `qa.*`**）、`qc_profile`、失败重试、目录与落地顺序 |
| [docs/工厂化渲染方案-v1.md](./docs/工厂化渲染方案-v1.md) | PPT 渲染工厂化方案：执行边界、IR 版本、原子落盘、QA 阈值、素材合规与 SLO |
| [docs/异步沟通.md](./docs/异步沟通.md) | **每次执行步骤前必读**；**红灯**（费用/架构/大范围）须你决策，**黄灯**由执行侧择优并记录；与 HITL、QC 配合 |
| [docs/控制机制对照.md](./docs/控制机制对照.md) | HITL / 异步 / QC / 红灯 / 黄灯 **优先级与分工** |
| [三万的写作项目.md](./三万的写作项目.md) | **主驱动文件**：当提出“**三万的写作项目**”时，按此文件启动模型驱动执行 |
| [skills/README.md](./skills/README.md) | 原子 Skill 目录索引与实现状态 |
| [reference/aesthetic/README.md](./reference/aesthetic/README.md) | 审美参考素材目录说明（幻灯片/视频/配色字体/动效），制作时风格对标用 |
| [docs/archive/README.md](./docs/archive/README.md) | 历史报告、复盘稿、旧脚本归档（非现行流程主入口） |
| [docs/workflows/README.md](./docs/workflows/README.md) | 工作流目录说明（历史步骤见 `docs/archive/legacy-workflows/`） |
| [docs/workflows/content-production-safe-execution.md](./docs/workflows/content-production-safe-execution.md) | **防错执行清单（建议每次 run 固定执行）** |
| [.cursor/rules/speaker-script-and-tts-pipeline.mdc](./.cursor/rules/speaker-script-and-tts-pipeline.mdc) | **口播 ↔ TTS ↔ 分镜** 契约：`**要点**` 不念读、改稿后 `sync_from_speaker_script`（默认同步分镜/备注/字幕）、时长单一事实来源 |

## 快速理解

1. **热点采集** → **主题筛选** → **文章撰写** → **PPT 生成** → **口播稿（G）** → **视频分镜（E）** → **视频合成（F）** → **字幕对齐（H）**  
2. 每次完整执行对应 `runs/<run_id>/` 下可追溯的产物与状态。  
3. 关键步骤支持 **人在回路（HITL）** 审批后再继续。  
4. **创作上游**为文章等 → 落盘 `decks/speaker_script.md`；**运行与 TTS/字幕真源**为该稿 `parse_speaker_script` 结果，分镜（E）须与之对齐。编排偏序与 `skills/orchestrator/SKILL.md` 一致：**`D→G→E→F→H`**。  
5. 动画策略默认双轨：`deck.pptx` 走可编辑轻动画，高级视觉动效归属视频链路（E/F）。  
6. 改口播或调整 TTS 解析后：用 **`sync_from_speaker_script.py --run-dir runs/<id>`**（默认刷新 `voiceover` / `speaker_notes` / `captions`；无分段音频时加 **`--no-captions`**），再跑 TTS 与时长同步；细则见上表「口播 ↔ TTS」规则与 [防错清单](./docs/workflows/content-production-safe-execution.md) §3。

详细字段、目录树与 Skill 列表见 [规划设计方案](./docs/规划设计方案.md)。当你说“**三万的写作项目**”时，执行侧应先读 [三万的写作项目驱动文件](./三万的写作项目.md)，并在每个阶段前重读 [异步沟通](./docs/异步沟通.md)。高审美对标图与用法见 [reference/aesthetic](./reference/aesthetic/README.md)。

## Model-First 快速开始

1. **确定 run_id 并准备目录**  
   - 新建 `runs/<run_id>/`（可参考 [runs/examples/model-first-sample](./runs/examples/model-first-sample/README.md)）。

2. **先读入口文档（固定顺序）**  
   - [三万的写作项目.md](./三万的写作项目.md)  
   - [docs/异步沟通.md](./docs/异步沟通.md)（再读 run 级异步沟通，如存在）  
   - [skills/pipeline.run/SKILL.md](./skills/pipeline.run/SKILL.md)  
   - [skills/orchestrator/SKILL.md](./skills/orchestrator/SKILL.md)  
   - [docs/执行清单.md](./docs/执行清单.md)

3. **按 A + A1 执行每轮 tick**  
   - 每轮最多执行 1 个业务 Skill；`qa.gate` 是 system hook。  
   - 每轮落盘：`state.json`、`manifest.json`、`logs/events.ndjson`。  
   - 红灯只阻塞受影响阶段及下游；黄灯执行后必须留痕。

4. **执行后做最小验收**  
   - 检查 `qc/<stage>_report.json` 或 `qc/summary.json`。  
   - `passed=false` 不得推进下游。  
   - 哈希变化按协议触发下游失效（article/deck/storyboard）。

5. **需要回归时**  
   - 严格模式下仅使用 `runs/` 产物与 `skills/` 协议做回归核对，不依赖脚本执行器。
