# 原子 Skill 索引

每个子目录对应一个 Skill；**占位**条目仅含简短说明，详细契约见 [docs/规划设计方案.md](../docs/规划设计方案.md) 第 2～3、11 节及 `_shared/schemas/`。

调研沉淀见 [skills/_shared/github_research.md](./_shared/github_research.md)，用于持续吸收 GitHub 领域最佳实践。

**Vendored 调研技能**：[`last30days/`](./last30days/)（GitHub: [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill)）— 近 30 天多平台材料；与流水线阶段字母无绑定，通常在 **C 前**由 `article.research` 触发。更新子模块/目录：`cd skills/last30days && git pull`。

**编排顺序（与 `skills/orchestrator/SKILL.md` 一致）**：内容依赖为：D → G（口播稿 `decks/speaker_script.md`）→ E（`video.script`）→ F → H。G 未单独占表一行时，仍须先落口播稿再写分镜。

**口播 ↔ 分镜 ↔ TTS 同步**：改 `decks/speaker_script.md` 或 `tools/tts/batch_generate.py` 解析后，须 `python tools/storyboard/sync_from_speaker_script.py --run-dir runs/<id>`（默认同步分镜/备注/字幕；无分段音频时加 `--no-captions`），再按需重跑 TTS 与 `sync_durations_from_segments`；契约见 [`.cursor/rules/speaker-script-and-tts-pipeline.mdc`](../.cursor/rules/speaker-script-and-tts-pipeline.mdc)。

| 目录 | 名称 | 状态 |
|------|------|------|
| [orchestrator](./orchestrator/) | 编排说明 | 已写 |
| [pipeline.run](./pipeline.run/) | 流水线入口 | 模型驱动 |
| [hotspot.fetch](./hotspot.fetch/) | A 采集 | 模型驱动 |
| [hotspot.cluster](./hotspot.cluster/) | A 聚类 | 已纳入 A 阶段最小实现 |
| [theme.rank](./theme.rank/) | B 打分 | 模型驱动 |
| [theme.pick](./theme.pick/) | B 定题 | 已纳入 B 阶段最小实现 |
| [article.research](./article.research/) | C 补充检索 | 已纳入 C 阶段最小实现 |
| [article.draft](./article.draft/) | C 成稿 | 模型驱动 |
| [article.review](./article.review/) | C 审读 | 已纳入 C 阶段最小实现 |
| [deck.outline](./deck.outline/) | D 叙事线 | 已纳入 D 阶段最小实现 |
| [deck.slides](./deck.slides/) | D 分页 | 模型驱动 |
| [deck.assets](./deck.assets/) | D 配图 | 已纳入 D 阶段最小实现 |
| [deck.render](./deck.render/) | D 导出 | 已纳入 D 阶段最小实现 |
| [video.script](./video.script/) | E 分镜文案 | 模型驱动 |
| [video.tts](./video.tts/) | E TTS | 已纳入 E/F 阶段最小实现 |
| [video.compose](./video.compose/) | F 合成 | 模型驱动 |
| [qa.gate](./qa.gate/) | QC 汇总 | 模型驱动 |
| [qa.fetch](./qa.fetch/) | A 质检 | 模型驱动 |
| [qa.theme](./qa.theme/) | B 质检 | 模型驱动 |
| [qa.article](./qa.article/) | C 质检 | 模型驱动 |
| [qa.deck](./qa.deck/) | D 质检 | 模型驱动 |
| [qa.storyboard](./qa.storyboard/) | E 质检 | 模型驱动 |
| [qa.video](./qa.video/) | F 质检 | 模型驱动 |
