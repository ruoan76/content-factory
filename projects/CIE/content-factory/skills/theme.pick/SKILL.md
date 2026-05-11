# Skill: `theme.pick`

**阶段**：B

见 [规划设计方案](../../docs/规划设计方案.md) §2.1。可人工或自动定稿 `theme_id`，写入 `runs/<id>/themes/`。

## 推荐方案（GitHub 调研吸收）

- 若 HITL 开启：输出 Top-N 主题并附 `rank_scores` 供人工定稿。  
- 若自动定稿：按风险阈值过滤后选择最高综合分主题。  
- 结果必须记录“为何选中”说明，便于审计回溯。

参考仓库：
- `MaartenGr/BERTopic`

- **质检联动**：`qa.theme` 校验选中主题引用与风险标注。  
- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
