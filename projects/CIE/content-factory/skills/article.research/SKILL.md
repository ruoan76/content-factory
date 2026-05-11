# Skill: `article.research`

**阶段**：C（可选）

补充检索，要点卡片带引用。遵守 [skills/_shared/policies.md](../_shared/policies.md)。

## last30days 多源调研（推荐，本仓库已安装）

正式流程约定见 [docs/规划设计方案.md](../../docs/规划设计方案.md) **§0.1**（C 前至多一次；仍属本 Skill，不单独占阶段字母）。

**位置**：内容工厂根目录下的 vendored 技能 [`../last30days/`](../last30days/)（上游：<https://github.com/mvanhorn/last30days-skill>）。

**何时跑**：选题已收敛（B 阶段有明确 `domain`/主题句）之后、**`article.draft` 之前**优先跑一轮；与 A 阶段 `hotspot.fetch` 的「热点条目」互补——last30days 侧重 **近 30 天**多平台讨论与可引用线索。

**本机前置**：`python3`；首次使用见上游 `SKILL.md` 的 Step 0（`~/.config/last30days/.env`）。可用 `python3 skills/last30days/scripts/last30days.py --diagnose` 查看可用信源。

**推荐命令**（在内容工厂根目录执行；将 `<run_id>`、`查询主题` 换成实际值）：

```bash
python3 skills/last30days/scripts/last30days.py --quick --emit md \
  --save-dir "runs/<run_id>/raw/notes" \
  "查询主题"
```

- 需要更高召回时去掉 `--quick` 或加 `--deep`（更慢、更耗配额）。  
- 落盘文件形如 `runs/<run_id>/raw/notes/<slug>-raw.md`（完整材料包）；请在同目录 `source_digest.md`（或新建 `research_trace.md`）中**用 5～10 行**说明：本次查询句、是否 quick/deep、与成稿相关的要点编号/段落引用意向（便于质检审计）。

**与下游契约**：`article.draft` 须将上述 `*-raw.md` 中的可核实主张映射到 `citations[]`；无法核实的内容不得写进正文关键结论，或标注「待核实」并在 `last_factcheck_note` 说明。

## 推荐方案（GitHub 调研吸收）

- 按“主张 -> 证据 -> 反证/风险”组织研究卡片。  
- 研究卡片需保留 `source_refs`，并与后续 `article.citations` 对齐。  
- 对争议性结论标注置信度，避免直接进入正文。

参考仓库/集合：
- `Cartus/Automated-Fact-Checking-Resources`
- `HITsz-TMG/awesome-llm-attributions`

- **质检联动**：`qa.article` 对正文主张进行引用覆盖率抽检。  
- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
