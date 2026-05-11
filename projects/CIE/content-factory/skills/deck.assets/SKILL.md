# Skill: `deck.assets`

**阶段**：D（可选）

基于 **视觉契约**（`image_brief/must_include/style_profile` 等）生成配图或绑定可商用素材；**新付费图库为红灯**。输出 `asset_manifest`。

## Trigger

- D 阶段可选子步骤：`deck.slides` 产出后、`deck.render` 前执行。  
- 仅在需要外部素材或品牌素材映射时执行。  
- 若需新付费资源，必须先过红灯审批。

## Inputs

- `runs/<id>/decks/slides.json`（视觉契约来源：`visual_type/image_brief/shot_type/must_include/must_exclude/style_profile`；兜底 `visual_hint`）  
- 可选：`runs/<id>/storyboards/storyboard.json`（`scene_type` 作为视觉真源；`visual_notes` 仅作视频提示，不作为 PPT 配图内容契约）
- `config/brand.yaml`（品牌素材与禁用项）  
- `run.yaml` / `config/defaults.yaml`：素材预算、候选数、超时阈值、来源限制

## Outputs

- `runs/<id>/assets/prompts_manifest.json`（建议产出，用于审计与复现：每页 `prompt_visual/prompt_negative/seed`）  
- `runs/<id>/assets/asset_manifest.json`，至少包含：`asset_id`, `path|url`, `source`, `license`, `used_by_slide[]`, `retrieval_method`, `model_name`, `prompt_hash`, `seed`, `proof_hash`。  
- 可选下载素材文件写入 `runs/<id>/assets/`。  
- 更新 `manifest.files["D.assets_manifest"]` 与 `events`。

## Truth Source（强约束）

- 视觉语义真源优先级：
  1. `storyboards/scenes[].scene_type`（若存在）
  2. `slides[].visual_type`（若存在）
  3. `slides[].visual_hint`（兜底）
- 不允许 `slides` 与 `storyboard` 双向手工漂移；若冲突，按上述优先级并写 `warnings[]`。

## Idempotency

- 对（`visual_type + image_brief + must_include + must_exclude + style_profile + engine + candidate_count`）做稳定映射；未变化时允许 `no_op`。  
- 避免重复下载同一素材（按来源 URL/内容哈希去重）。

## Invalidation

- `asset_manifest` 变化应标记 D 渲染产物过期（至少失效 `deck.render` 导出件）。  
- 若影响视觉时序，可进一步失效 E/F（按项目策略）。

## Failure / Retry

- `retryable_error`：外部资源临时不可达。  
- `fatal`：许可不可用且无替代、红灯未批复却需要付费资源。  

## Generation Contract（可执行）

- 每页默认最多生成 `candidate_count=2` 个候选（可配，范围 1-4）。
- 单页生成超时默认 `timeout_sec=25`（可配）。
- 图像生成引擎选择：读取 `render.image_gen.engine`（默认 `cursor`）。  
- 当前策略：**优先使用 Cursor GenerateImage**；ComfyUI (Qwen-Image 20B) 作为未来升级通道，不纳入当前正式链路。  
- 超时或失败按固定回退链路：
  1. `stock`（有许可）
  2. `generated`（模型出图）
  3. `internal`（内部图库）
  4. 占位图（仅 `warn`，禁止静默纯文字页）
- 任一步回退都必须写入 `asset_manifest` 与 `events`。

## Prompt Contract（新增，强约束）

- `deck.slides` 必须为每页提供 `image_brief` 等视觉契约字段；`deck.assets` 禁止从 `speaker_notes` 中“猜图”。  
- `prompt_visual` 必须是**可画的视觉描述**，避免口播叙事长句；建议英文，长度 50-120 词。  
- `prompt_negative` 必须至少包含：`dense text`, `paragraphs`, `watermark`, `low resolution`, `cluttered typography`。  
- `prompts_manifest.json` 中必须记录 `prompt_visual` 的 `prompt_hash`、候选 seed、最终选用的 asset_id。

## QC Hook

- 由 `qa.deck` 或扩展 QA 检查资产许可证字段完整性与来源可追溯性。

## 推荐方案（GitHub 调研吸收）

- 建立“视觉提示 -> 素材检索 -> 许可证校验 -> asset_manifest”流程。  
- 优先使用品牌素材与已授权资源，避免临时外采风险。  
- `asset_manifest` 必须包含来源与许可字段，供 QC 与法务追溯。
- 生成图需记录 `model_name + prompt_hash + seed`，确保可复现与可追责。

参考实践：
- Marp/Markdown 渲染生态中的素材引用模式

- **红灯规则**：新付费订阅、超预算素材采购必须先审批。  
- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
