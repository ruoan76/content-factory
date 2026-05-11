# Skill: `qa.deck`

**阶段**：D 质检

验证 D 阶段渲染输入/输出质量，覆盖结构、信息密度、视觉覆盖、动画档位、品牌约束、产物可读性。见 `docs/工厂化渲染方案-v1.md`。

## Trigger

- 在 D 阶段产物生成后由 `qa.gate` 调用。  
- `decks/slides.json` 存在。

## Inputs

- `runs/<id>/decks/slides.json`  
- 可选：`runs/<id>/decks/deck_ir.json`  
- 可选：`runs/<id>/decks/deck.pptx`, `deck.pdf`, `images/*`  
- 可选：`runs/<id>/assets/asset_manifest.json`  
- 可选：`runs/<id>/decks/render_report.json`  
- `run.yaml`：`qc_profile`, `target_pages`, `qc_fail_on_warn`, `render.*`  
- `config/brand.yaml`（可选）
- schema：
  - `skills/_shared/schemas/deck.schema.json`
  - `skills/_shared/schemas/deck_ir.schema.json`
  - `skills/_shared/schemas/asset_manifest.schema.json`

## Outputs

- `runs/<id>/qc/D_report.json`（或汇总中的 D 子对象）  
- 字段：`stage`, `profile`, `passed`, `blocking_issues[]`, `warnings[]`, `metrics{}`

## Idempotency

- 输入与规则不变时，输出报告语义应一致（忽略时间戳）。

## Invalidation

- QA 报告不触发上游失效；`passed=false` 时阻断 D 放行。

## Failure / Retry

- `retryable_error`：文件锁、报告落盘失败。  
- `fatal`：`slides.json` 缺失或结构不可解析。  

## QC Hook

- 本 Skill 由 `qa.gate` 编排，作为 D 阶段门禁依据。

## Rule Set（可执行阈值）

### Block（默认阻断）

- `slides.json` 不可解析或 schema 不通过。
- `deck_ir.json` 存在但 schema 不通过。
- `asset_manifest.json` 存在但 schema 不通过。
- `slide_id` 重复。
- 标题为空。
- `target_pages` 存在且页数不一致。
- 单页 `bullets` 超过上限（默认 5，允许 `run.yaml.render.density.max_bullets_per_slide` 覆盖）。
- `strict` 下任一页 `must_include` 数量 < 3（可画元素密度不足）。
- `strict` 下任一页 `image_brief` 缺失或空串。
- `strict` 下 `layout` 单一类型占比超过阈值（建议默认 0.40，可配置）。
- 必要产物缺失（至少 `deck.pptx`，若 `strict_pdf=true` 还需 `deck.pdf`）。
- 外部素材缺 `license` 或 `source_url`（当 `render.assets.block_if_unlicensed=true`）。
- 生成素材缺关键追溯字段（`model_name`、`prompt_hash`、`seed`、`proof_hash`）。
- `animation_profile` 与 `run.yaml.render.animation_profile` 不一致（若二者均存在）。

### Warn（默认告警）

- 单 bullet 文本超长（默认 > 60 字，允许配置覆盖）。
- `speaker_notes` 覆盖率低于阈值（默认关键内容页应有备注）。
- 品牌颜色/字体不在白名单（若可检测）。
- 页面密度过高（平均 bullets 过阈值）。
- 任一页 `must_include` 数量 < 3（standard 下默认告警）。
- `must_exclude` 在全页完全重复且未使用顶层默认（`global_must_exclude`）时告警（IR 噪音过高）。
- `image_coverage_ratio` 低于阈值（默认 0.70，可配置）。
- `no_visual_slide_ratio` 高于阈值（默认 0.15，可配置）。
- `layout_diversity_score` 低于阈值（默认 0.60，可配置）。
- `layout` 单一类型占比过高（建议阈值 0.40）。
- 使用占位图回退（应留痕并提示人工复核）。
- 图文语义相似度低于阈值（按 `visual_type` 分层阈值）。

### Info（统计）

- 总页数、平均 bullets、最大 bullets、notes 覆盖率。
- 是否存在视觉提示缺失（`visual_hint` 为空）。
- `image_coverage_ratio`、`no_visual_slide_ratio`、`layout_diversity_score`。
- `slides_without_visual_count`、`asset_fallback_level`。
- `semantic_match_score_avg`、`semantic_match_score_p10`。
- `placeholder_count`、`fallback_chain_histogram`。
- `must_include_len_dist`（可画元素数量分布）。
- `layout_dist`（版式分布）与 `layout_dominant_share`。
- `must_exclude_variant_count`（负面约束去重评估）。

## Semantic Threshold Mapping（按场景分层）

- `diagram` / `data_viz`：`semantic_match_score >= 0.70`
- `product_mock`：`semantic_match_score >= 0.62`
- `metaphor`：`semantic_match_score >= 0.50`
- `portrait_scene`：`semantic_match_score >= 0.45`

说明：统一阈值会误判，必须按场景类型分层评估。

## Profile Mapping

- `minimal`：仅 schema + 基础结构（id/title/page count）。
- `standard`：启用 block + 关键 warn（默认）。
- `strict`：更多 warn 视为失败，或提高阈值要求。

当 `qc_fail_on_warn=true` 时，warn 亦导致 `passed=false`。

## Suggested Metrics

- `page_count`
- `target_page_count`
- `page_count_delta`
- `avg_bullets_per_slide`
- `max_bullets_per_slide`
- `notes_coverage_ratio`
- `overlong_bullet_count`
- `image_coverage_ratio`
- `no_visual_slide_ratio`
- `layout_diversity_score`
- `slides_without_visual_count`
- `asset_fallback_level`
- `animation_profile`
- `semantic_match_score_avg`
- `semantic_match_score_p10`
- `placeholder_count`

参考仓库：
- `marp-team/marp`
- `ebibibi/marp2pptx`

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
