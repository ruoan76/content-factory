# 素材与双版本出图（D-2）

## `retrieval_method` 分 profile 必填字段（D-AST-01）

机器写入 `asset_manifest.json` 时按 **profile** 补齐字段，避免「Pillow 字卡」与「真图 / 生图」混用同一套必填表导致 QC、法务与复现含糊。

| Profile (`retrieval_method`) | 必填（追溯 / QC） | 强烈建议 | 说明 |
|------------------------------|-------------------|----------|------|
| `generated` | `asset_id`, `path`, `license`, `used_by_slide`, `proof_hash`, **`model_name`**, **`prompt_hash`**（或等价摘要字段）, **`seed`** | `source`, `source_url`, `width`, `height`, `output_profile`, `slide_number` | 生图可复现；`proof_hash` 常为内容或许可证指纹 |
| `stock` | `asset_id`, `path`, `license`, `used_by_slide`, `proof_hash`, **`source_url`** | `source`, `usage_scope`, `output_profile`, `slide_number` | 外链与许可可追溯 |
| `internal` | `asset_id`, `path`, `source`, `license`, `used_by_slide`, `proof_hash` | `slide_number`, `output_profile` | 自有素材 |
| `screenshot` | 同 `internal` | 截取上下文说明写入 `source` 或扩展字段 | 慎用，需许可边界 |
| `placeholder` | `asset_id`, `path`, `source`, `license`, `used_by_slide`, `proof_hash` | `slide_number` | 通用占位图（若仅为纯色块见下行） |
| **`pillow_slide_card`** | `asset_id`, `path`, `license`, **`slide_number`**, **`file_hash`**（文件 SHA-256） | `slide_id`, `used_by_slide`, `output_profile`, `width`, `height` | 确定性渲染；无 seed，以 `file_hash` + 脚本版本为追溯锚 |
| **`placeholder_color`** | `asset_id`, `path`, `license`, **`slide_number`**, **`file_hash`** | `used_by_slide`, `output_profile` | `tools/assets/placeholder_slide_images.py` 产出 |

**约定**

- 顶层 manifest 建议保留：`run_id`, `generated_at`, `assets[]`。
- 双版本出图时每条资产带 `output_profile`（`pc` / `mobile`）或按 [下文命名约定](#双份出图命名约定) 区分文件。
- JSON Schema 见 [`skills/_shared/schemas/asset_manifest.schema.json`](../../skills/_shared/schemas/asset_manifest.schema.json)；若某 run 为 Pillow 专用字段，以本表为准做 QC，不必强行填生图才有的 `seed`。

## `output_profile` 字段

`assets/asset_manifest.json` 中每条 `assets[]` 可包含：

| 字段 | 说明 |
|------|------|
| `output_profile` | `pc` \| `mobile`；缺省视为 **pc**（与历史 `slide_NN.png` 一致） |
| `render_source_profile` | `deck_pages` \| `visual_assets` \| `placeholder`；用于 F 阶段视觉一致性门禁 |
| `slide_number` | 可选；与 `used_by_slide` 一起用于定位幻灯片序号 |
| `width` / `height` / `aspect_ratio` | 可选；记录实际像素与比例，便于 QC |

## 双份出图命名约定

- PC（横屏）：`assets/images/slide_01.png` …（默认）
- Mobile（竖屏）：`assets/images/slide_01_mobile.png` …

或在同一份 manifest 中为同一 `slide_number` 写两条记录，分别 `output_profile: pc` / `mobile` 与不同 `path`。

## 与 `video.output_mode` 的关系

- `output_mode: pc`：仅使用 pc 素材（或未标注 profile 的 legacy 素材）。
- `output_mode: mobile`：优先 `output_profile: mobile` 或 `slide_NN_mobile.png`；缺失时回退到 pc 图（compose 内已做 fallback）。
- `output_mode: both`：应对每页尽量提供两套图；若 mobile 缺失则回退到 pc 图并放大裁切（可能影响构图）。

## Deck PDF → 幻灯片 PNG（`deck_pages` 真源）

从 `decks/deck.pdf` 逐页栅格化到 `assets/images/slide_NN.png`，并写入 `render_source_profile: deck_pages`（依赖 **PyMuPDF**）：

```bash
python3 tools/assets/render_deck_pages.py --run-dir runs/<id>
```

## 校验脚本

```bash
python3 tools/assets/validate_dual_assets.py --run-dir runs/<id>
```

当 `run.yaml` / `defaults` 中 `video.output_mode: both` 时，脚本会检查是否同时存在 pc 与 mobile 素材条目（warn，不阻断）。

## 纯色占位图（无出图管线时）

```bash
python tools/assets/placeholder_slide_images.py --run-dir runs/<id>
```

生成 `assets/images/slide_01.png` … 与带 `slide_number` 的 `asset_manifest.json`，供 `tools/video/compose.py` 使用（非纯黑底）。

## 与口播 WAV 的衔接

`compose` 按景读取 `video/audio/segment_NN_000.wav` 控制时长，成片音轨来自 `video/audio/audio_full.wav`。MLX 批量口播落在 `video/audio/mlx_auto/slide_NN.wav` 时，可用：

```bash
python tools/audio/prepare_compose_audio.py --run-dir runs/<id> all
```

（先 `link-mlx` 再 `concat`；需已存在分段 wav。）

无 MLX 时可用分镜时长生成分段静音并拼成 `audio_full.wav`（用于验证链路）：

```bash
python tools/audio/prepare_compose_audio.py --run-dir runs/<id> silent-storyboard
```

校验分镜槽位、分段时长与 `audio_full.wav` 是否一致：

```bash
python tools/audio/prepare_compose_audio.py --run-dir runs/<id> check
```
