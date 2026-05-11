# 口播质量审美规约（Speaker Aesthetic Rubric）

用于在 E/G 阶段对 `decks/speaker_script.md` 做内容层自审与门禁，目标是避免“工程合规但听感机械”，并**向互联网知识类口播的优质水平对齐**（信息密度、钩子、口语在场、少公文腔）。

## 〇、互联网口播优质水平（审美锚点）

对标常见优质知识区口播（B 站/视频号/播客类短视频），**不等于**低俗标题党，而是：

| 要求 | 说明 |
|------|------|
| **开篇钩子** | S01 口播正文前约 120 字内应有：问句、对比、数字、悬念或短促判断句，避免温吞铺垫 |
| **听众在场** | 足够比例段落出现直接对话感（如「你可以」「这一页」「如果你」），避免纯第三人称摘要腔 |
| **少公文翻译腔** | 禁用或极少使用「综上所述」「本文旨在」「值得注意的是」等书面语 |
| **节奏** | 控制超长句比例，便于 TTS 与跟听 |
| **证据与具体名词** | 与原有 Evidence / Specificity 维度一致，避免空泛「体系/闭环」 |
| **可行动** | 结尾或关键段给出可执行步骤与验收点 |

门禁 profile **`web_native`**（见 `tools/content/qa_speaker_content.py`）将上述部分量化为阻断项；`standard` / `strict` 仍为偏「通用讲演稿」阈值。

默认策略：`config/defaults.yaml` 中 `qa.speaker_aesthetic_profile: web_native`；骨架/演示 run 可在 `run.yaml` 中写 `qa.speaker_aesthetic_profile: standard` 降级。

## 一、评分维度（100 分）

- Diversity（25 分）：开场句式、段落结构是否多样，是否摆脱模板腔。
- Rhythm（20 分）：长短句比例、停顿可读性、口播顺口度。
- Evidence（20 分）：每页是否有可核验信息（数据、来源、案例、指标）。
- Specificity（20 分）：是否绑定具体项目而非泛化空话。
- Actionability（15 分）：是否给出可执行动作与验收点。

建议阈值：

- `standard`: 75 分
- `strict`: 80 分
- `web_native`: 77 分（与更严的句式/证据/钩子规则配套）

## 二、硬规则（建议门禁）

- 单一开场模板占比不高于 35%（strict 30%，**web_native 28% 且升格为阻断**）。
- 重复模板短语（如“本页关键抓手是”）不高于 4 次（strict 3，**web_native 阻断**）。
- 长句（>=40 字）占比阈值仍写入报告（45% / strict 40% / web_native 38%），**仅作告警与节奏子分参考，不作为 `passed=false` 的硬性阻断**；是否通顺以听感与总分、其他硬规则为准。
- 有证据场景占比不低于 50%（strict 60%，**web_native 55% 且阻断**）。
- 项目特异性场景占比不低于 35%（strict 45%，**web_native 40% 且阻断**）。
- 行动导向场景数不少于 2（strict 3，**web_native 3 且阻断**）。
- **web_native 追加**：S01 须有开篇钩子；全稿「口语在场」场景占比 ≥15%；抽象大词密度上限；公文套话出现次数 ≤2（详见脚本内阈值）。

## 三、三遍自审法（人工）

- 结构审：检查每页是否具备 `主张 -> 证据 -> 迁移/行动`。
- 听感审：朗读并标注卡顿位置，拆分超长句，减少抽象词堆叠。
- 传播审：每页保留一个记忆钩子（对比、反问、数字、金句）。

## 四、推荐自动检查命令

```bash
# 互联网向（与默认 defaults 一致）
python tools/content/qa_speaker_content.py \
  --input runs/<run_id>/decks/speaker_script.md \
  --report runs/<run_id>/qc/speaker_content_report.json \
  --profile web_native \
  --project-keywords "mattpocock,skills,github,agent,workflow"

# 通用讲演向
python tools/content/qa_speaker_content.py \
  --input runs/<run_id>/decks/speaker_script.md \
  --report runs/<run_id>/qc/speaker_content_report.json \
  --profile standard \
  --project-keywords "mattpocock,skills,github,agent,workflow"
```

`qa_gate` G/E 会读取 `run.yaml` 与 `defaults.yaml` 的 `qa.speaker_aesthetic_profile` 并传入 `--profile`。

**关键词**：`speaker_script.project_keywords`（列表或逗号分隔字符串）在 **`defaults.yaml` 与 `run.yaml` 合并** 后，由 `qa_gate` 传给 `qa_speaker_content --project-keywords`。为空时不做「特异性占比」阻断（特异性子分按证据分 Proxy），详见 `tools/qa_gate.resolve_project_keywords`。

**额外模板套话**：与 E 阶段 `expression_diversity` 共用 **`config/qa/shared_opening_bans.yaml`**（`repeated_template_phrases`），合并进本门禁的重复短语计数。

## 五、输出解释

报告输出：

- `blocking_issues`: 必须修复后才能过稿的问题。
- `warnings`: 建议优化项（可在下轮迭代优先处理）。
- `scores`: 五维度子分。
- `total_score`: 综合评分（用于发布前阈值判断）。
- `metrics`: 含 `opening_hook_s01`、`colloquial_scene_ratio`、`formal_stiff_hits` 等互联网向指标（profile 为 `web_native` 时更有参考价值）；另含 `shared_opening_bans_extra_count`（YAML 追加条数）、`repeated_phrase_rule_count`（合并后规则总数）。

## 六、与「运营数据口播价值框架」的关系

面向 **业务运营 / 数据报告解读** 的口播与长文，除本 rubric 的量化维度外，应叠加语义层约束：**哪些话对用户有决策价值、哪些应压缩或删除、通顺度与审稿产出格式**。详见同目录 **[`operational-narration-review-framework.md`](./operational-narration-review-framework.md)**（Pass A/B/C：**先标注价值 → 再出结构化修改意见 → 最后改稿**）。量化门禁仍以此 rubric 与 `qa_speaker_content` 为准；价值分层为必做的显式审稿步骤，不因脚本高分而省略。
