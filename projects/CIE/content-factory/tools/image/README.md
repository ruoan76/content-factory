# 图片生成工具使用说明

**更新日期**: 2026-04-13  
**用途**: 使用 ComfyUI Qwen Image 模型批量生成配图

---

## 快速开始

### 默认生成中文配图（推荐）

```bash
python tools/image/batch_generate.py \
  --run-dir runs/<run_id>
```

**默认设置**:
- ✅ 语言：中文（`--language zh`）
- ✅ 分辨率：1920x1080
- ✅ 采样步数：25 步
- ✅ CFG：7.5
- ✅ 自动补全镜头模板（`slides.camera` + `storyboard.scenes[].camera`）
- ✅ 默认融合 storyboard 语境与口播片段（可在 run.yaml 覆盖）

---

## 命令行参数

### 必需参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `--run-dir` | Run 目录 | `runs/2026-04-13_example` |

### 可选参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--language` | `zh` | 提示词语言：`zh`=中文，`en`=英文 |
| `--width` | `1920` | 图片宽度（像素） |
| `--height` | `1080` | 图片高度（像素） |
| `--steps` | `25` | 采样步数（25-50 推荐） |
| `--cfg` | `7.5` | CFG 尺度（7-8 推荐） |
| `--skip-existing` | `False` | 跳过已存在的图片 |
| `--style-profile` | `visual_assets`（来自配置） | 风格配置文件名；CLI 可覆盖配置 |
| `--use-storyboard / --no-use-storyboard` | `enabled`（来自配置） | 是否融合 `storyboard` 语境 |
| `--max-voiceover-chars` | `72`（来自配置） | 注入口播摘要的最大字符数 |
| `--dump-prompts / --no-dump-prompts` | `true`（来自配置） | 是否写出 `assets/prompt_debug.json` |

---

## 使用示例

### 示例 1：生成中文配图（默认）

```bash
python tools/image/batch_generate.py \
  --run-dir runs/2026-04-13_example
```

**输出**:
- 16 张中文配图的 PNG 图片
- 保存在 `runs/2026-04-13_example/assets/images/`

---

### 示例 2：生成英文配图

```bash
python tools/image/batch_generate.py \
  --run-dir runs/2026-04-13_example \
  --language en
```

**注意**: 除非有特殊需求，否则建议使用默认的中文配图。

---

### 示例 3：生成高清图片

```bash
python tools/image/batch_generate.py \
  --run-dir runs/2026-04-13_example \
  --width 2560 \
  --height 1440 \
  --steps 35
```

**注意**: 高分辨率和高步数会增加生成时间。

---

### 示例 4：跳过已生成的图片

```bash
python tools/image/batch_generate.py \
  --run-dir runs/2026-04-13_example \
  --skip-existing
```

**用途**: 续传生成，避免重复生成。

---

### 示例 5：仅生成镜头模板（不出图）

```bash
python tools/image/generate_camera_template.py \
  --run-dir runs/<run_id> \
  --write
```

**用途**:
- 预先写入结构化镜头字段，便于人工评审与微调
- 与批量出图入口同一套规则（保持一致）

---

## 中文 vs 英文配图

### 中文配图（推荐）✅

**提示词示例**:
```
写实纪实摄影，电影级构图，4k 高细节，真实光影与景深。画面主体明确，色彩克制，避免海报感。
场景主体 + 关键信息点 + 场景语境 + 叙事意图 + 镜头语言。自然灯光，干净背景，照片级真实，无文字，无水印，无 logo
```

**优点**:
- ✅ 图片中的文字标注是中文
- ✅ 适合中文视频和演示
- ✅ 默认设置，无需额外参数

---

### 英文配图

**提示词示例**:
```
Professional food photography, realistic style, 8k, highly detailed, appetizing, warm lighting.
Soft shadows, photorealistic, high detail, natural colors, no text, no watermark, no logo
```

**缺点**:
- ❌ 图片中的文字标注是英文
- ❌ 不适合中文视频
- ❌ 需要后期添加中文字幕

**使用场景**:
- 制作英文视频
- 测试和调试
- 不推荐用于正式中文内容

---

## 生成流程

```
1. 读取 slides.json
   ↓
2. 为每张幻灯片构建提示词（中文/英文）
   ↓
3. 提交到 ComfyUI Qwen Image
   ↓
4. 等待生成（每张约 2-3 分钟）
   ↓
5. 保存 PNG 图片
   ↓
6. 更新 asset_manifest.json
```

---

## 故障排除

### 问题 1：生成的图片是英文标注

**原因**: 使用了 `--language en` 或旧版本工具

**解决**:
```bash
# 确保使用中文（默认）
python tools/image/batch_generate.py \
  --run-dir runs/<run_id>
```

---

### 问题 2：批量生成被拒绝

**原因**: GenerateImage 工具限制批量调用

**解决**:
- 逐张生成（不推荐，太慢）
- 使用 ComfyUI 直接生成（推荐）
- 分 2-3 批生成

---

### 问题 3：生成速度慢

**原因**: 
- 采样步数太高（默认 25 步）
- 分辨率太高（默认 1920x1080）

**解决**:
```bash
# 降低步数到 20 步
python tools/image/batch_generate.py \
  --run-dir runs/<run_id> \
  --steps 20

# 或降低分辨率到 1280x720
python tools/image/batch_generate.py \
  --run-dir runs/<run_id> \
  --width 1280 \
  --height 720
```

---

## 最佳实践

### 1. 始终使用中文配图

```bash
# 默认就是中文，无需额外参数
python tools/image/batch_generate.py \
  --run-dir runs/<run_id>
```

---

### 2. 测试时降低配置

```bash
# 测试用：降低分辨率和步数
python tools/image/batch_generate.py \
  --run-dir runs/<run_id> \
  --width 1280 \
  --height 720 \
  --steps 20
```

---

### 3. 正式生成用标准配置

```bash
# 正式用：标准配置
python tools/image/batch_generate.py \
  --run-dir runs/<run_id> \
  --width 1920 \
  --height 1080 \
  --steps 25 \
  --cfg 7.5
```

---

### 4. 使用 --skip-existing 续传

```bash
# 如果中途失败，可以续传
python tools/image/batch_generate.py \
  --run-dir runs/<run_id> \
  --skip-existing
```

---

## 技术细节

### ComfyUI Qwen Image 工作流

```
CLIPLoader (qwen_2.5_vl_7b_fp8_scaled)
  ↓
VAELoader (qwen_image_vae)
  ↓
CheckpointLoaderSimple (qwen_image_fp8_e4m3fn)
  ↓
EmptySD3LatentImage (关键！不是普通的 EmptyLatentImage)
  ↓
CLIPTextEncode x2 (正/负提示词)
  ↓
KSampler
  ↓
VAEDecode
  ↓
SaveImage
```

---

### 提示词生成流程（当前）

**语境融合 + 模板优化**（当前使用；可扩展接入 LLM）

```
slides.json (image_brief + camera)
  ↓
自动补全 camera 模板（若缺失）
  ↓
storyboard.json（scene 语境 + voiceover 摘要）
  ↓
模板优化提示词（风格 + 语义 + 叙事 + 镜头）
  ↓
优化后的 AI 绘画提示词
  ↓
ComfyUI 生成图片
```

**优势**:
- ✅ **通用性**：适用于任何主题（美食、数据、技术、商业等）
- ✅ **智能优化**：LLM 自动添加风格、灯光、构图、质量描述
- ✅ **易维护**：无需维护硬编码的场景映射
- ✅ **可扩展**：新主题无需改代码

**提示词结构**:
```
[风格描述] + [主体描述] + [细节描述] + [灯光] + [构图] + [质量要求]

示例输入：食堂出餐场景
示例输出：专业摄影，写实风格，8k 超高清，细节丰富。食堂出餐场景，餐盘上的食物，蒸汽腾腾。温暖灯光，柔光阴影。居中构图，照片级真实，自然色彩，无文字，无水印，无 logo，中文元素。
```

---

### 从硬编码到语境融合架构的演进

**方案 1：硬编码场景映射**（已废弃）❌
```python
scene_map = {
    "食堂": "食堂出餐场景...",
    "窗口": "食堂窗口...",
    # ... 只适用于美食主题
}
```
**问题**：换了主题就失效，维护成本高

**方案 2：风格模板**（次优）⚠️
```python
STYLE_TEMPLATES = {
    "数据图表": "专业数据可视化...",
    "流程图": "专业技术流程图...",
    # ... 需要维护模板库
}
```
**问题**：仍需维护模板，不支持新场景

**方案 3：语境融合 + 配置驱动**（当前）✅
```python
def build_image_prompt(slide, scene, style_profile, max_voiceover_chars):
    narrative_hint = compose_narrative_hint(slide, scene, max_voiceover_chars=max_voiceover_chars)
    merged_brief = f"{slide.get('image_brief', '')}；{narrative_hint}"
    optimized_prompt = optimize_prompt_with_llm(merged_brief, "zh", style_profile=style_profile)
    return optimized_prompt
```
**优势**：通用、可控、配置化、可扩展

---

## 更新日志

### 2026-04-13

- ✅ 增加 `prompt_context` 模块（slide + storyboard + camera 融合）
- ✅ 增加自动镜头模板（`auto_prepare_camera_template`）
- ✅ 新增 `generate_camera_template.py` 可独立生成/写回镜头字段
- ✅ 图像流程改为配置驱动（`defaults.yaml -> run.yaml -> CLI`）
- ✅ 新增 `--use-storyboard/--no-use-storyboard` 与 `--dump-prompts/--no-dump-prompts`

### 之前版本

- 使用英文提示词
- 无语言选择参数

---

## 常见问题

**Q: 为什么默认是中文？**  
A: 因为内容工厂主要服务于中文内容创作，中文配图更适合中文视频。

**Q: 可以自定义提示词吗？**  
A: 可以通过三层方式：1）`run.yaml` 覆盖 `render.image_gen.style_profile` 与 `render.image_prompt_context.*`；2）CLI 参数临时覆盖；3）修改 `tools/image/prompt_context.py` 的融合规则。

**Q: 生成失败怎么办？**  
A: 检查 ComfyUI 是否正常运行，查看错误信息，调整参数重试。

---

**维护人**: Content Factory Team  
**最后更新**: 2026-04-13
