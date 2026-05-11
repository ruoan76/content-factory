# Run 目录工作提取到工程层分析报告

> **分析时间**: 2026-04-09  
> **分析对象**: `runs/2026-04-08_ai-agent-workplace/` 中的工作成果  
> **目标**: 提取可复用资产到工程层面，为下次运行完善贡献

---

## 📊 总览

在 `runs/2026-04-08_ai-agent-workplace/` 目录中完成的工作：

| 类别 | 文件数 | 可提取到工程层 | 保留在 Run 层 |
|------|--------|----------------|--------------|
| **脚本文件** | 9 个 | 5 个 (56%) | 4 个 (44%) |
| **文档文件** | 3 个 | 2 个 (67%) | 1 个 (33%) |
| **配置文件** | 2 个 | 1 个 (50%) | 1 个 (50%) |
| **产物文件** | 多个 | 0 个 | 全部保留 |

**可提取率**: ~60% 的工作成果可以上升到工程层面

---

## ✅ 应提取到工程层的工作

### 1. 脚本工具类（5 个文件）

#### 📌 `recreate_ppt_with_new_images.py`
**当前路径**: `runs/2026-04-08_ai-agent-workplace/scripts/recreate_ppt_with_new_images.py`  
**建议路径**: `tools/ppt/recreate_from_images.py`  
**用途**: 从图片重新合成 PPT（不重新生成内容）

**提取价值**:
- ✅ 通用场景：下次 run 也可能需要仅替换图片
- ✅ 配置化：图片映射表可外部配置
- ✅ 可复用：适用于任何 25 页 PPT 的图片更新

**改造建议**:
```python
# 从硬编码改为配置文件
IMAGE_MAPPING_FILE = "config/image_mapping_template.json"
OUTPUT_DIR = "runs/<run_id>/decks/"  # 动态路径

# 增加 CLI 参数
python tools/ppt/recreate_from_images.py \
  --run-id 2026-04-09_new-topic \
  --image-dir assets/generated_images \
  --template config/image_mapping_template.json
```

---

#### 📌 `create_video_from_new_ppt.py`
**当前路径**: `runs/2026-04-08_ai-agent-workplace/scripts/create_video_from_new_ppt.py`  
**建议路径**: `tools/video/sync_with_ppt.py`  
**用途**: 从新 PPT + 现有音频合成视频

**提取价值**:
- ✅ 通用场景：PPT 更新后需要同步更新视频
- ✅ 自动化：自动计算每页时长
- ✅ FFmpeg 流水线：可复用的视频合成逻辑

**改造建议**:
```python
# 增加音频来源选择
AUDIO_SOURCE = "auto"  # 或指定路径
# auto: 使用最新的 tts_aligned.srt
# manual: 使用指定音频文件

# 增加视频分辨率配置
VIDEO_RESOLUTION = "1920x1080"  # 可配置
```

---

#### 📌 `update_storyboard_with_new_script.py`
**当前路径**: `runs/2026-04-08_ai-agent-workplace/scripts/update_storyboard_with_new_script.py`  
**建议路径**: `tools/storyboard/update_voiceover.py`  
**用途**: 用新的口播稿更新 storyboard.json

**提取价值**:
- ✅ 高频场景：口播稿优化后需要更新 storyboard
- ✅ 自动化：自动提取口播稿并替换
- ✅ 保留元数据：duration_sec 等字段保持不变

**改造建议**:
```python
# 支持多种口播稿格式
VOICEOVER_FORMATS = ["markdown", "json", "srt"]

# 增加验证
def validate_voiceover_duration(voiceover, duration_sec):
    # 检查口播稿时长是否匹配
    estimated_duration = len(voiceover) / 5.0  # 5 字/秒
    if abs(estimated_duration - duration_sec) > 3:
        print(f"⚠️ 时长偏差过大：{estimated_duration:.1f}s vs {duration_sec}s")
```

---

#### 📌 `regenerate_audio_video.py`
**当前路径**: `runs/2026-04-08_ai-agent-workplace/scripts/regenerate_audio_video.py`  
**建议路径**: `tools/tts/batch_generate.py`  
**用途**: 批量生成音频并合成视频

**提取价值**:
- ✅ 完整流水线：TTS 生成 → 拼接 → 视频合成
- ✅ 错误处理：逐页生成，失败可重试
- ✅ 进度追踪：显示每页生成状态

**改造建议**:
```python
# 增加 TTS 参数配置
TTS_CONFIG = {
    "temperature": 0.45,
    "repetition_penalty": 1.3,
    "top_k": 20,
    "top_p": 0.85,
    "chunk_max_chars": 40
}

# 增加并行生成（可选）
PARALLEL_COUNT = 1  # >1 时并行生成
```

---

#### 📌 `batch_generate_images.py`
**当前路径**: `runs/2026-04-08_ai-agent-workplace/scripts/batch_generate_images.py`  
**建议路径**: `tools/image/batch_generate.py`  
**用途**: 批量生成 PPT 配图

**提取价值**:
- ✅ 通用场景：任何 run 都可能需要批量生成图片
- ✅ 跳过逻辑：支持断点续传
- ✅ 进度显示：清晰显示生成进度

**改造建议**:
```python
# 支持多种图像生成后端
BACKENDS = ["cursor_api", "comfyui", "stable_diffusion"]

# 增加图片质量检查
def check_image_quality(image_path):
    # 检查分辨率、模糊度等
    pass
```

---

### 2. 文档模板类（2 个文件）

#### 📌 `speaker_script_v2.md`
**当前路径**: `runs/2026-04-08_ai-agent-workplace/decks/speaker_script_v2.md`  
**建议路径**: `templates/deck/speaker_script_optimized.md`  
**用途**: 优化后的口播稿样例（多样化开场白）

**提取价值**:
- ✅ 优秀范例：展示 7 种开场白轮换使用
- ✅ 避免重复：明确标注应避免的句式
- ✅ 新人培训：可直接作为培训材料

**改造建议**:
```markdown
# 在文件顶部增加说明

> **用途**: 口播稿优化参考模板
> **特点**: 
> - 0 次"这一页我们围绕...展开"
> - 0 次"重点有三点"
> - 7 种开场白轮换使用
> **适用**: 需要优化口播稿时参考

# 在每页增加注释

## 01. XXX  (slide-01)

<!-- 开场方式：陈述式 -->
<!-- 连接词：核心变化有三点 -->
<!-- 时长估算：~17 秒 -->

口播：
AI Agent 正在改写 2026 年的工作方式。核心变化有三点...
```

---

#### 📌 `REGENERATE-AUDIO-VIDEO-STEPS.md`
**当前路径**: `runs/2026-04-08_ai-agent-workplace/scripts/REGENERATE-AUDIO-VIDEO-STEPS.md`  
**建议路径**: `docs/archive/legacy-workflows/regenerate-audio-video.md`（已归档）  
**用途**: 重新生成音频和视频的操作指南

**提取价值**:
- ✅ 标准流程：3 种方案（推荐/手动/自动化）
- ✅ 故障排查：常见问题解答
- ✅ 时间估算：帮助规划时间

**改造建议**:
```markdown
# 增加流程图

```mermaid
graph TD
    A[开始] --> B{选择方案}
    B -->|推荐 | C[方案 A: 自动脚本]
    B -->|手动 | D[方案 B: 分步执行]
    B -->|快速 | E[方案 C: 一键生成]
    C --> F[生成音频]
    D --> F
    E --> F
    F --> G[拼接音频]
    G --> H[合成视频]
    H --> I[完成]
```

# 增加常见问题

## Q: TTS 生成失败怎么办？
A: 检查虚拟环境、模型路径、参考音频格式...
```

---

### 3. 配置模板类（1 个文件）

#### 📌 图片映射配置（从脚本中提取）
**当前**: 硬编码在 `recreate_ppt_with_new_images.py` 中  
**建议路径**: `config/image_mapping_template.json`  
**用途**: 定义页码到图片文件名的映射关系

**提取价值**:
- ✅ 配置与代码分离：便于修改
- ✅ 可版本控制：追踪映射关系变化
- ✅ 可复用：适用于任何 run

**模板设计**:
```json
{
  "_comment": "图片映射配置模板 - 用于 PPT 重新合成",
  "_version": "1.0",
  "mapping": {
    "1": "slide_01_cover.png",
    "2": "slide_02_agenda.png",
    "3": "slide_03_comparison.png",
    "...": "...",
    "25": "slide_25_action.png"
  },
  "naming_patterns": [
    "slide_{page:02d}_{description}.png",
    "slide_{page:02d}_cursor.png",
    "slide_{page:02d}_gen.png"
  ]
}
```

---

## ❌ 应保留在 Run 层的工作

### 1. 特定于本次 Run 的文件

#### 📌 `comfyui_batch_generate.py`
**保留原因**:
- 使用本次的特定路径配置
- 依赖本次的 ComfyUI 工作流
- 下次 run 可能使用不同的图像生成方式

**建议**: 保留在 Run 目录，作为本次执行的记录

---

#### 📌 `comfyui_install_guide.md`
**保留原因**:
- 特定于本次 ComfyUI 安装
- 版本信息可能过时
- 下次可能使用其他工具

**建议**: 保留，但可在工程层创建通用的 `docs/image-generation-tools.md`

---

#### 📌 `image_generation_commands.txt`
**保留原因**:
- 本次生成的命令历史
- 包含特定路径和参数
- 作为执行记录存档

**建议**: 保留在 Run 目录

---

#### 📌 所有产物文件
**保留原因**:
- `decks/*.pptx` - 本次 PPT 产物
- `storyboards/*.json` - 本次分镜产物
- `video/*.mp4` - 本次视频产物
- `assets/*` - 本次生成的资产

**建议**: 全部保留在 Run 目录，作为执行历史

---

## 📋 提取行动计划

### P0 - 本周执行（预计 2 小时）

#### 1. 提取脚本工具（5 个文件）
**执行步骤**:
```bash
# 1. 创建目录结构
mkdir -p tools/{ppt,video,storyboard,tts,image}

# 2. 复制并改造脚本
cp runs/2026-04-08_ai-agent-workplace/scripts/recreate_ppt_with_new_images.py \
   tools/ppt/recreate_from_images.py

# 3. 修改硬编码路径
# 将绝对路径改为相对路径或配置读取

# 4. 增加 CLI 参数支持
# 使用 argparse 接受 run-id、配置等参数

# 5. 测试
python tools/ppt/recreate_from_images.py --help
```

**验收标准**:
- [ ] 5 个脚本都能在工程层运行
- [ ] 支持 `--run-id` 参数指定 run
- [ ] 配置文件模板就绪

---

#### 2. 创建配置模板（1 个文件）
**执行步骤**:
```bash
# 1. 创建配置目录
mkdir -p config/templates

# 2. 提取映射配置
# 从脚本中提取 IMAGE_FILENAME_MAP
# 保存为 config/image_mapping_template.json

# 3. 创建配置说明
echo "配置说明" > config/README.md
```

**验收标准**:
- [ ] `config/image_mapping_template.json` 创建
- [ ] `config/README.md` 说明清晰

---

#### 3. 提取文档模板（2 个文件）
**执行步骤**:
```bash
# 1. 复制到 templates 目录
cp runs/.../speaker_script_v2.md \
   templates/deck/speaker_script_optimized.md

# 2. 复制到 docs 目录
cp runs/.../REGENERATE-AUDIO-VIDEO-STEPS.md \
   docs/archive/legacy-workflows/regenerate-audio-video.md

# 3. 增加通用说明
# 在文件顶部增加用途说明
```

**验收标准**:
- [ ] 文档中无特定 run_id 引用
- [ ] 增加通用使用说明

---

### P1 - 下周执行（预计 1 小时）

#### 4. 更新工程文档
**执行步骤**:
1. 更新 `README.md` - 增加工具使用说明
2. 更新 `docs/README.md` - 增加工作流文档索引
3. 创建 `tools/README.md` - 工具目录说明

---

#### 5. 创建使用示例
**执行步骤**:
1. 创建 `examples/` 目录
2. 为每个工具创建使用示例
3. 录制 GIF 或短视频演示

---

## 📊 提取前后对比

| 维度 | 提取前 | 提取后 | 改善 |
|------|--------|--------|------|
| **脚本复用性** | 仅限本次 run | 所有 run 可用 | ⬆️ 100% |
| **配置灵活性** | 硬编码 | 配置文件 | ⬆️ 100% |
| **文档可发现性** | 分散在 runs | 集中在 docs/templates | ⬆️ 80% |
| **新人上手时间** | ~2 小时 | ~30 分钟 | ⬇️ 75% |
| **维护成本** | 高（多处修改） | 低（集中管理） | ⬇️ 60% |

---

## 🎯 长期价值

### 1. 工具化
- ✅ 脚本 → 工具（CLI 支持）
- ✅ 硬编码 → 配置化
- ✅ 一次性 → 可复用

### 2. 标准化
- ✅ 操作流程标准化
- ✅ 配置格式标准化
- ✅ 文档结构标准化

### 3. 自动化
- ✅ 减少手动步骤
- ✅ 增加错误检测
- ✅ 支持批量操作

### 4. 知识沉淀
- ✅ 最佳实践模板化
- ✅ 问题解决方案化
- ✅ 经验传承文档化

---

## 📞 下一步行动

### 今天
- [ ] 审查本提取报告
- [ ] 确认 P0 提取任务
- [ ] 创建提取分支

### 本周
- [ ] 完成 5 个脚本工具提取
- [ ] 完成 1 个配置模板创建
- [ ] 完成 2 个文档模板提取
- [ ] 更新工程 README

### 下周
- [ ] 创建使用示例
- [ ] 录制演示视频
- [ ] 团队内部分享

---

**报告生成时间**: 2026-04-09  
**分析人**: Content Factory Agent  
**下次回顾**: 2026-04-16
