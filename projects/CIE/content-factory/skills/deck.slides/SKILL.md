# Skill: `deck.slides`

**阶段**：D

叙事线 → 分页结构；控制信息密度；产出稳定序列化后的 `deck_hash`。

- **Schema**：[_shared/schemas/deck.schema.json](../_shared/schemas/deck.schema.json)

## Trigger

- `state.current_stage == "D"` 且 C 已完成。  
- 输入文章存在（`articles/article.json` 或等效结构化输入）。  
- 无影响 D 的未决红灯，且 HITL 不阻塞 D。

## Inputs

- `runs/<id>/articles/article.json`。  
- `run.yaml`：`target_pages`, `lang`；可选 `video.output_mode`（`pc` \| `mobile` \| `both`）。当为 `mobile` 或 `both` 时，单页信息密度应更低（更少 bullet、更短行），便于竖屏阅读与出图。  
- `config/brand.yaml`（可选，用于风格约束）。  
- `templates/deck/*`（若存在）。

## Outputs

- **目录约定（机械步骤）**：在写入 `decks/slides.json` 之前，执行侧必须确保 `runs/<id>/storyboards/` 已存在（`mkdir -p` 即可，可为空）。避免 E 阶段写 `storyboard.json` 时因缺目录失败。新建 run 时可一键：`python tools/run/ensure_run_layout.py --run-dir runs/<id> --qc`。
- `runs/<id>/decks/slides.json`（含 `deck_id`, `slides[]`, `deck_hash`）。  
  - **每页必须包含视觉契约字段**（用于 D-2 `deck.assets` 出图）：  
    - `visual_type`：`diagram|metaphor|product_mock|data_viz|portrait_scene`（与 schema 枚举一致）  
    - `image_brief`：一句话描述画面具体内容（可画、可执行；不写“动画/淡入/停留”）；建议模板：`[构图] + [主体/元素] + [风格/色彩] + [关键元素3-5个] + [留白要求]`  
    - `shot_type`：`wide|medium|close`（景别建议）  
    - `must_include[]`：**3-5 个**必须出现的可画元素（每项 ≤ 8 字，优先名词短语，避免抽象词）  
    - `must_exclude[]`：禁止项（默认至少包含：段落文字/水印/低分辨率/杂乱排版/人物特写）；如采用顶层默认可仅写页级增量项  
    - `style_profile`：风格标签（如 `enterprise-clean-v1`）  
    - `layout`：页面结构类型（建议控制单一 `layout` 占比，避免大面积同质化）
  - **每页建议包含视频镜头建议字段**（用于 E/F 阶段分镜与视频合成）：  
    - `scene_type`：与 `visual_type` 对齐（`diagram|metaphor|product_mock|data_viz|portrait_scene|none`）  
    - `camera`：`static|pan|zoom_in|zoom_out|dolly|none`  
    - `motion_intensity`：`low|medium|high|none`  
    - `beat_points[]`：1-3 条节奏点（可选）  
- 更新：
  - `state.artifacts["D"]`
  - `state.last_successful_hashes.deck_hash`
  - `manifest.files["D.deck"]`
  - `events`（`start/done|error`）

## Idempotency

- 对文章哈希 + 参数（页数、模板约束）做稳定哈希。  
- 输入未变且输出 `deck_hash` 不变时，可 `no_op`。

## Invalidation

- `deck_hash` 变化时，默认失效 E/F。  
- 必须同步写：`state.completed` 下游移除 + `manifest` 过期标记 + `event=invalidate`。

## Failure / Retry

- `retryable_error`：模型暂时不可用、模板加载瞬时失败。  
- `fatal`：输入文章缺失、输出 schema 不可修复。  
- 达到重试上限后写 `state.errors[]`。

## QC Hook

- 调用 `qa.deck` 检查 `slide_id` 唯一、信息密度、空页与结构一致性。  
- **视觉契约门禁**：若任一页缺少上述视觉契约字段（或不可解析为枚举），`qa.deck` 至少 `warn`；在 `strict` profile 下应 `block`。  
- **可画性门禁**：`must_include` 少于 3 项时必须告警；`strict` 下应阻断。  
- **同质化门禁**：`layout` 单一类型占比过高（建议阈值 40%）时告警；`strict` 下可阻断。  
- **镜头建议门禁**：`scene_type/camera/motion_intensity` 缺失时 `warn`；`strict` profile 下应 `block`。  
- `qa.deck` block 时 D 不写入 `completed[]`；D 阶段完成应落盘 `qc/D_report.json`。

## 推荐方案（GitHub 调研吸收）

- 采用“结构真源优先”：先生成 `slides.json`，再交由渲染层输出具体格式。  
- 每页保持低信息密度（标题 + 3-5 要点 + notes），避免长段堆砌。  
- `visual_hint` 明确风格关键词，便于 `deck.assets` 对齐审美参考库。

参考仓库：
- `marp-team/marp`
- `ebibibi/marp2pptx`

- **质检联动**：`qa.deck` 检查 `slide_id` 唯一、bullet 上限、空页。  
- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
