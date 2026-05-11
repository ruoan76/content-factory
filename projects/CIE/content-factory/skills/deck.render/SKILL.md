# Skill: `deck.render`

**阶段**: D-2（D 阶段的视觉资产子流程）

**目标**: 
1. 为 PPT 生成专业摄影写真配图
2. 生成演讲者脚本（speaker_script.md）供 TTS 使用

---

## 三层内容逻辑关系（强制）

### 核心原则

**口播稿是主体，PPT 是辅助，镜头语言服务于情感**：
- 口播稿独立创作，不依赖 PPT
- PPT 基于口播稿关键概念设计
- 镜头语言基于口播稿情感节奏设计

### 情感 - 镜头对照表

| 口播稿情感 | 镜头语言 | 时长 | 运动强度 |
|-----------|----------|------|----------|
| **紧张/紧迫** | `zoom_in`（快速推进） | 15-18 秒 | `high` |
| **悬念/疑问** | `static`（静止） | 18-20 秒 | `low` |
| **叙述/说明** | `pan`（缓慢平移） | 20 秒 | `medium` |
| **对比/冲突** | `zoom_out`（拉远） | 20-25 秒 | `medium` |
| **人文/故事** | `static`（静止） | 20-25 秒 | `low` |
| **高潮/结论** | `zoom_in`（推进） | 15-18 秒 | `high` |

### 生成顺序（强制）

1. **参考文章，独立创作口播稿**
   - 不看 PPT，避免依赖
   - 每段标注情感基调
   - 自检：能否脱离 PPT 独立存在？

2. **基于口播稿情感，设计镜头语言**
   - 紧张 → zoom_in
   - 悬念 → static
   - 叙述 → pan
   - 高潮 → zoom_in

3. **基于口播稿关键概念，设计 PPT 视觉**
   - 哪些概念需要视觉化？
   - 哪些数据需要图表？

### 自检清单

**口播稿检查**：
- [ ] 有明确的情感线吗？（紧张 - 舒缓 - 悬念 - 高潮）
- [ ] 能脱离 PPT 独立存在吗？
- [ ] 有具体的人物或案例吗？

**镜头语言检查**：
- [ ] 紧张场景用 zoom_in 了吗？
- [ ] 悬念场景用 static 了吗？
- [ ] 镜头运动与情感匹配吗？

**PPT 检查**：
- [ ] 每页有明确的视觉焦点吗？
- [ ] 避免了大段文字吗？
- [ ] 提供了口播稿中没有的视觉信息吗？

---

## Trigger

- `state.current_stage == "D"` 且 `decks/slides.json` 已生成
- `slides.json` 包含 `photography_prompt` 或 `image_brief` 字段
- 无影响 D 的未决红灯

---

## Inputs

- `runs/<id>/decks/slides.json`（含 `photography_prompt` / `cinematography` 字段）
- `run.yaml`: `render` 配置（可选）
- **可选**: `config/brand.yaml`（品牌配色）
- **可选**: `config/templates/visual_style.json`（视觉风格模板）

---

## Outputs

- `runs/<id>/assets/images/slide_XX.png`（1920×1080 或 1280×720）
- `runs/<id>/assets/asset_manifest.json`（含 `render_source_profile`, `photography_settings`）
- 更新:
  - `state.artifacts["D"]`
  - `manifest.files["D.assets"]`
  - `events`（`start/done|error`）

---

## 摄影写真生成流程（推荐）

### ✅ 使用 ComfyUI Qwen Image（专业质量）

**工作流**:
```python
CLIPLoader(qwen_2.5_vl_7b_fp8_scaled) +
VAELoader(qwen_image_vae) +
CheckpointLoaderSimple(qwen_image_fp8_e4m3fn) +
EmptySD3LatentImage(width, height) +  # 🔑 关键！
CLIPTextEncode(positive/negative) +
KSampler(steps=35, cfg=7.5) +
VAEDecode +
SaveImage
```

**提示词结构**:
```
Professional food photography, [主体描述], [灯光描述], [构图描述], [色彩描述], [分辨率/质量], [负面约束]
```

**示例**:
```
Professional food photography, macro shot of crispy fried pork on cafeteria tray,
warm golden hour lighting from window, shallow depth of field f/2.8, bokeh background,
steam rising from hot food, golden crispy texture visible, appetizing glow,
8k resolution, highly detailed, food styling, natural cafeteria atmosphere,
warm amber and golden color palette, photorealistic, no text, no watermark
```

**参数推荐**:
- 分辨率：1280×720（平衡质量/速度）或 1920×1080（高质量）
- Steps: 30-35
- CFG: 7.0-7.5
- Sampler: euler
- 每图耗时：5-8 分钟

**工具**: `python tools/image/batch_generate.py --backend comfyui`

**详见**: [docs/摄影写真生成最佳实践.md](../../docs/摄影写真生成最佳实践.md)

---

### ✅ 使用 Cursor GenerateImage（快速）

**适用场景**: 快速原型、时间紧迫

**提示词结构**:
```
[版式/构图] + [主体/元素] + [风格/色彩] + [关键元素 3-5 个] + [留白要求]
```

**示例**:
```
Flat editorial illustration, warm creamy beige background with large negative space.
Abstract cafeteria tray silhouette with golden fried food glow.
Minimalist composition, blue-gray accent colors, no text, no watermarks.
```

**参数**:
- 分辨率：1920×1080
- 风格：`editorial-warm-v1`, `realistic_food_photography`
- 每图耗时：30-60 秒

**工具**: Cursor 内置 GenerateImage

---

## 镜头语言增强规范

### ✅ cinematography 字段要求

每个场景的 `slides.json` 应包含：

```json
{
  "slide_id": "slide-01",
  "title": "食堂窗口的甜酸政治学",
  "image_brief": "抽象食堂托盘与油炸金黄光泽剪影，暖米白背景，无菜品写实商标，插画风，大留白。",
  "photography_prompt": "Professional food photography, macro shot of crispy fried pork on cafeteria tray, warm golden hour lighting from window, shallow depth of field f/2.8, bokeh background, steam rising from hot food, golden crispy texture visible, appetizing glow, 8k resolution, highly detailed, food styling, natural cafeteria atmosphere, warm amber and golden color palette, photorealistic, no text, no watermark",
  "cinematography": {
    "camera": "pan",
    "aperture": "f/2.8 shallow depth of field",
    "lighting": "warm golden hour, natural cafeteria lighting",
    "composition": "food photography magazine quality",
    "color_palette": "warm amber, golden, natural food colors",
    "style": "photorealistic 8k, highly detailed, professional food styling",
    "resolution": "8k ultra high definition"
  }
}
```

**字段说明**:
- `camera`: 镜头运动（pan/zoom_in/zoom_out/static）
- `aperture`: 光圈/景深（f/2.8 shallow depth of field）
- `lighting`: 灯光（golden hour, warm natural）
- `composition`: 构图（rule of thirds, overhead flat lay）
- `color_palette`: 色彩调色板（warm amber, golden）
- `style`: 风格（photorealistic, magazine quality）
- `resolution`: 分辨率（8k ultra high definition）

**实施位置**: `skills/storyboard/SKILL.md` - 在 E 阶段生成 `photography_prompt` 和 `cinematography`

---

## 资产清单（asset_manifest）

### ✅ 必填字段

```json
{
  "asset_id": "photography-01",
  "slide_number": 1,
  "slide_id": "slide-01",
  "path": "assets/images/slide_01.png",
  "file_hash": "<sha256>",
  "proof_hash": "<sha256>",
  "retrieval_method": "comfyui_qwen_photography",  # 或 cursor_generate_image
  "render_source_profile": "professional_food_photography",
  "source": "comfyui:127.0.0.1:8000",
  "license": "synthetic_render",
  "status": "final",
  "used_by_slide": ["slide-01"],
  "style": "专业美食摄影写真 (ComfyUI)",
  "size_bytes": 760000,
  "cinematography": {
    "camera": "pan",
    "aperture": "f/2.8",
    "lighting": "warm golden hour",
    "composition": "food photography magazine quality",
    "color_palette": "warm amber, golden",
    "style": "photorealistic 8k"
  }
}
```

**字段规范**: 见 [tools/assets/README.md](../../tools/assets/README.md)

---

## QC Hooks

### ✅ 图片质量检查

1. **分辨率检查**: 宽度 >= 1280，高度 >= 720
2. **文件大小检查**: 500KB - 2MB（合理范围）
3. **风格一致性**: 所有图片使用相同的 `render_source_profile`
4. **提示词质量**: 包含专业摄影术语（光圈、灯光、构图）

**工具**: `python tools/assets/validate_dual_assets.py`

---

## Failure / Retry

- **ComfyUI 失败**: 检查 `EmptySD3LatentImage` 是否使用，CLIP/VAE 模型路径是否正确
- **Cursor 失败**: 重试或切换到 ComfyUI
- **提示词质量差**: 回退到 `image_brief` 基础生成

---

## 成功案例

### ✅ Run `2026-04-11_canteen-guobao-tangcu-liji`

**成果**:
- 11 张 ComfyUI 专业摄影写真（slide 01-11）
- 5 张 Cursor 补充（slide 12-16）
- 风格统一：写实美食摄影，暖光厨房质感
- 文件大小：679K-1.0M（ComfyUI），1.5M-1.8M（Cursor）
- 视频合成成功，QA 全部通过

**经验**:
1. ✅ 必须使用 `EmptySD3LatentImage`
2. ✅ 摄影提示词包含专业术语
3. ✅ 1280x720 是最佳平衡点

**详见**: [BEST_PRACTICES.md](../../BEST_PRACTICES.md#-专业摄影写真生成规范)

---

## 演讲者脚本生成（G 阶段）

### 材料与 last30days（与 C 阶段对齐）

若本 run 在 `runs/<id>/raw/notes/` 下存在 last30days 产出的 `*-raw.md`（见 [`article.research`](../article.research/SKILL.md)），口播**应优先体现**其中已写入正文的高信息密度点：具体数据、对立观点、时间敏感的「最近」讨论——避免口播与文章脱节或比正文更空泛。口播仍须遵守 `policies.md` 与事实边界（不夸大、不捏造）。

### 必须使用以下模板（逐字复制）

**输出文件**: `runs/<id>/decks/speaker_script.md`

**模板格式**:
```markdown
# {文章标题}

**演讲者脚本** | {日期} | 时长：{总时长}

---

## S{页码 01-99}: {页面标题}（{时长}秒）

**口播正文**
{口播内容，100-200 字，口语化表达}

**要点**
- 要点 1
- 要点 2
- 要点 3

---

## S{页码 01-99}: 下一页
...
```

**示例**: `runs/demo_run/decks/speaker_script.md`

**格式要求**（强制）:
1. ✅ 必须使用 `## S01:` 格式（不是 `Slide 1:` 或 `## 1.`）
2. ✅ 必须包含 `**口播正文**` 块
3. ✅ 口播内容 100-200 字，口语化表达
4. ✅ 时长与后续分镜一致（±3 秒；E 阶段 `voiceover` 须与本稿对齐）

---

## 自检步骤（生成后立即执行）

**步骤 1**: 验证口播稿格式
```bash
python tools/tts/batch_generate.py \
  --run-dir runs/{run_id} \
  --dry-run
```

**期望输出**:
```
✓ 解析成功：12 段口播
✓ 参考音频：reference.wav (62.8s)
✓ 参考文本与所有 12 段口播内容均不冲突
```

**如果失败**:
```
❌ 无法解析口播稿
   期望格式：## S01: 标题（时长秒）
             **口播正文**
             口播内容...
   修复方法：见 skills/deck.render/SKILL.md
   示例文件：runs/demo_run/decks/speaker_script.md
```

**步骤 2**: 如果失败，立即修复
1. 打开文件：`code runs/{run_id}/decks/speaker_script.md`
2. 对照模板修正格式
3. 保存后重新运行验证

---

## 自检规则

生成后必须验证以下内容：

**规则 1**: 格式检查
- [ ] 使用 `## S01:` 格式（不是 `Slide 1:`）
- [ ] 包含 `**口播正文**` 块
- [ ] 每段口播 100-200 字

**规则 2**: 内容检查
- [ ] 口播内容与 slide 标题一致
- [ ] 口播时长与分镜时长匹配（±3 秒）
- [ ] 无敏感词汇

**验证命令**:
```bash
python tools/tts/batch_generate.py --run-dir {run_id} --dry-run
```

---

## 关联文档

- [BEST_PRACTICES.md](../../BEST_PRACTICES.md) - 摄影写真生成、镜头语言规范
- [docs/摄影写真生成最佳实践.md](../../docs/摄影写真生成最佳实践.md) - 完整工作流和 FAQ
- [tools/README.md](../../tools/README.md) - 批量生成工具说明
- [tools/image/batch_generate.py](../../tools/image/batch_generate.py) - 实现代码
- [IMPROVEMENT-TRACKER.md](../../IMPROVEMENT-TRACKER.md)（[完整表](../../docs/archive/IMPROVEMENT-TRACKER.md)）- 改进点追踪

---

**最后更新**: 2026-04-11（新增摄影写真生成流程）  
**维护人**: Content Factory Team
