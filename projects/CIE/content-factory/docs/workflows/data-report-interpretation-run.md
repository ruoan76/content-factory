# 数据报告解读 Run：产品分叉说明（评审稿 → 工程契约）

## 1. 背景与问题

默认「三万写作项目」链路偏 **叙事 / 口径 / 抽象画面**（`hyperframes_html_only` + `image_brief` 常含「无小字图表」），与 **经营详版 Markdown / artifact 表** 驱动的 **数据报告解读视频** 需求不一致。若不显式分叉，会出现：

- 口播少复述面板具体数；
- 画面难呈现同比、结构、贡献分解；
- 无逐页图表资产与 `asset_manifest` 对齐。

本文件定义 **`product_run_profile`** 分叉，使「默认内容片」与「数据报告解读片」在配置与质检上可区分、可演进。

---

## 2. 分叉开关（权威配置）

在 **`runs/<id>/run.yaml` 顶层**（与 `run_id`、`video` 同级）增加：

```yaml
# default：沿用现有叙事型内容工厂默认行为（可不写，等价 default）
# data_report_interpretation：数据报告解读契约（见本文档）
product_run_profile: data_report_interpretation
```

| 取值 | 含义 |
|------|------|
| `default` 或未设置 | 现有默认：抽象 HyperFrames、口播以叙事过检为主。 |
| `data_report_interpretation` | **数据报告解读**：下文 C/D/G/F 义务与资产约定生效；D 阶段 `qa_deck` 会追加**非阻断警告**提示缺口。 |

与 `video.asset_provider`、`qa.speaker_aesthetic_profile` **正交**：同一 profile 下仍可组合 `hyperframes_html_only` 或 `comfyui`，但解读向 **推荐** 见 §4。

---

## 3. 阶段义务矩阵（解读向）

| 阶段 | `default` | `data_report_interpretation` |
|------|-----------|------------------------------|
| **A** | source_index + deep_research | **外加**：`raw/notes/` 中须有一份 **KPI 摘录表**（日期、口令样本、核心面板数）与 `inputs/SOURCE_REPORT.md` 对齐；见 §5。 |
| **C** | article 叙事可为主 | 正文须含 **可核对数字块**（与详版一致），并标明样本边界。 |
| **D** | bullets + image_brief | 每页至少一条 **可上屏数**（bullet 或 `data_points` 扩展字段）；`visual_type=data_viz` 页占比建议 ≥ 对应章节页数一半（人工评审）。 |
| **G** | 口播过检即可 | **口播正文**须 **逐页绑定** C 或 KPI 摘录中的具体数/同比/份额（允许口播简写，须在 `articles` 或摘录表可核对）。 |
| **E** | 现有分镜 | voiceover 与 G 一致；若引入图表序列，在 `visual_notes` 或后续 schema 扩展中标注 **asset id**。 |
| **F** | 现有渲染 | **推荐**：`assets/data_report/asset_manifest.json`（§5）+ 图表 PNG/SVG；或 `video.asset_provider: comfyui` 且 deck 映射到逐页出图。 |

**说明**：表中「须」除 G 与 C 的编辑规范外，**自动化门禁仅逐步落地**；当前 **D 阶段**在 `product_run_profile=data_report_interpretation` 时由 `qa_deck` 输出 **警告**（见 `tools/deck/qa_deck.py`），不默认阻断，避免一夜之间卡死历史 run。

---

## 4. 渲染与素材策略（推荐组合）

| 目标 | 推荐 `video.asset_provider` | 说明 |
|------|-----------------------------|------|
| 快速、无外部生图 | `hyperframes_html_only` | `build_composition` 在 `product_run_profile=data_report_interpretation` 时从 `assets/data_report/asset_manifest.json` **拷贝已存在图表**进 `video/hyperframes/assets/`，并写入 `video/scene_asset_map.json`（占位镜指向 `index.html`）；仍须在口播/正文绑定 KPI。 |
| 图表像素级可控 | `comfyui`（或混合管线） | 逐页生成 **含轴标签、单位、脚注** 的图，写入 `assets/...` 并由 manifest 引用。 |

解读向 **不推荐**长期停留在「纯抽象图 + 无 manifest」组合；若暂时无法出图，应在 `异步沟通.md` 写明黄灯原因与补齐时间。

---

## 5. 资产约定（建议路径）

以下路径供 **HyperFrames / compose** 后续接入与 F 质检扩展使用：

```
runs/<id>/assets/data_report/
  asset_manifest.json    # 列表：slide_id → 相对路径图表 + 可选 kpis
  charts/                # PNG 或 SVG，命名建议 slide_S03_sales_yoy.png
```

- **Run 骨架**：`python tools/run/ensure_run_layout.py --run-dir runs/<id> --qc` 会创建 `assets/data_report/charts/`；若 `run.yaml` 已设 `product_run_profile: data_report_interpretation`（或显式传入 `--data-report`），且尚无 `asset_manifest.json`，则写入 **空 `slides` 占位** manifest 与 `charts/.gitkeep`，便于渐进填图。  
- **从幻灯片重绘静态图（推荐）**：在已存在 `decks/slides.json` 与 `assets/data_report/asset_manifest.json`（含各 `slide_id` 的 `chart` 相对路径）时，可执行 `python tools/data_report/render_slide_charts.py --run-dir runs/<id>`：生成 **透明底、无圆角内框** 的 `s*_chart.png`（标题 + bullets，与 HyperFrames 渐变底叠加），再 `build_composition` → `render`。  
- **JSON Schema**：`skills/_shared/schemas/data_report_asset_manifest.schema.json`  
- **CLI 校验**：`python tools/data_report/manifest_qa.py --run-dir runs/<id>`；加 `--strict-files` 时图表路径缺文件会 **exit 1**。  
- **D 阶段合并**：`tools/deck/qa_deck.py` 若发现 `assets/data_report/asset_manifest.json`，会调用同一校验逻辑；缺图表文件默认 **警告**，若在 `run.yaml`（或与 `config/defaults.yaml` 合并后）设置 `qa.deck.data_report_chart_files_required: true` 则 **阻断**。  
- **compose `find_images`**：若无 Comfy 的 `assets/asset_manifest.json`，在匹配完 deck 资产后仍按 **`slide_ref` ↔ manifest `slide_id`** 使用已存在的 `chart` 文件；其余镜回退 `assets/images/slide_XX.png`。

`asset_manifest.json` **最小**示例（字段可扩展）：

```json
{
  "run_id": "<run_id>",
  "source_digest": "inputs/SOURCE_REPORT.md 或详版 hash",
  "slides": [
    {
      "slide_id": "S03",
      "chart": "assets/data_report/charts/slide_S03.png",
      "kpis": [{"label": "销量同比", "value": "-9.58%", "unit": ""}]
    }
  ]
}
```

`slides` 可先为空数组（占位），`qa_deck` 会提示 **slides array is empty**，用于渐进补齐。

**F 与 HyperFrames**：`hyperframes_html_only` 下 **`qa_video` 不要求** Comfy 的 `assets/asset_manifest.json`；会读 `video/hyperframes/composition_manifest.json` 的 `data_report_chart_embeds` / `data_report_manifest_slides`，并在 `scene_rows` 上标注 `data_report_chart`。`build_composition` 同步生成 **`video/scene_asset_map.json`**（含 `retrieval_method: data_report_chart` 或 `hyperframes_placeholder`），避免 `qc_profile=strict` 仅因缺 map 而误阻塞。

---

## 6. 口播质检（解读向软指标）

**语义层（推荐强制）**：改口播前须按 **`docs/qa/operational-narration-review-framework.md`** 做 Pass A/B（价值 P0/P1/P2 + 结构化修改意见），再 Pass C 改稿；模板 **`docs/qa/templates/speaker_script_review_checklist.md`**；Cursor 规则 **`.cursor/rules/operational-narration-review.mdc`**。自动化高分不能替代「哪些话对用户有价值」的人工/模型显式判断。

在 `product_run_profile=data_report_interpretation` 且调用 **`qa_speaker_content.py` 时传入 `--run-dir runs/<id>`**（`qa_gate` / `generate_speaker_script` 自检已自动传入）时，报告 `metrics` 会多出：

- `data_report_numeric_scene_ratio` / `data_report_numeric_scene_count`：各镜「口播正文」是否含 **数字、`%`、同比/环比/份额/百分点** 等启发式信号；
- `data_report_manifest_chart_rows`：`asset_manifest.json` 中带 `chart` 路径的行数；
- `data_report_numeric_missing_slide_ids`：未命中信号的前若干 `slide_id`。

**非阻断** `warnings` 规则（可随实践调参）：

- 镜数 ≥ 6 且含上述信号的镜占比 **&lt; 35%** → 提示与 KPI / 图表脚注对齐口播；
- manifest 中 **≥ 3** 条 chart 行且信号镜占比 **&lt; 45%** → 提示「图多、口播数少」张力。

仍以 **`project_keywords`**、既有审美 profile 与人工审片为主；上列为解读向增量提示。

---

## 7. 与现行文档关系

- 执行顺序与防错清单：[content-production-safe-execution.md](./content-production-safe-execution.md)
- 口播质量技术方案：[../tech-specs/speaker-script-quality-technical-plan.md](../tech-specs/speaker-script-quality-technical-plan.md)
- 顶层项目契约：[../../三万的写作项目.md](../../三万的写作项目.md)

**变更记录**：引入 `product_run_profile` 与 D 阶段解读向警告（工程最小落地）。
