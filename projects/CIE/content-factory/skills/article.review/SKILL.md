# Skill: `article.review`

**阶段**：C（可选）

敏感表述、引用完整性、逻辑检查；可与 `qa.article` 规则对齐。

## 推荐方案（GitHub 调研吸收）

- 对正文做“主张-证据”映射抽检，缺证据结论标记为 warn/block。  
- 对高风险表述做二次审读并输出修订建议。  
- 与 `article.draft` 联动，形成“写作->审校->回写”闭环。

参考仓库/集合：
- `Cartus/Automated-Fact-Checking-Resources`
- `HITsz-TMG/awesome-llm-attributions`

- **质检联动**：`qa.article` 可复用相同规则执行硬门禁。  
- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
