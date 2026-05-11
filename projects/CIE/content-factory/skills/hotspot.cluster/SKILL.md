# Skill: `hotspot.cluster`

**阶段**：A

见 [规划设计方案](../../docs/规划设计方案.md) §3.2。相似话题合并与打标签。

## 推荐方案（GitHub 调研吸收）

- 在清洗后的文本上做语义聚类（embedding + 密度聚类），并输出簇标签。  
- 对同簇来源做代表样本抽取，减少下游重复判断。  
- 聚类结果需保留可追溯来源列表。

参考仓库：
- `MaartenGr/BERTopic`
- `davidjosipovic/news-trend-analysis`

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
