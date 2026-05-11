# Content Factory 工具集

> 本目录包含可复用的命令行工具，适用于所有 Run

---

## 📁 目录结构

```
tools/
├── llm/                      # 共享 OpenAI 兼容 HTTP（本机密钥解析、chat/completions）
│   └── openai_compatible_client.py
├── run/                      # Run 骨架
│   ├── ensure_run_layout.py       # 创建 storyboards/decks/video/qc 等标准子目录
│   ├── require_g_pass_before_tts.py  # TTS 前强制 qa_gate --stage G（见防错清单 §7）
│   ├── validate_theme_candidates.py  # B：theme_candidates.json schema + 选定一致性
│   ├── validate_llm_article_review.py  # qc/*_llm_review.json schema（见 quality-gates §6）
│   └── llm_article_pipeline_review.py   # §6.4 组包 + OpenAI 兼容 API 写 qc/B|A|C_llm_review*.json（--dry-run 不调 API）
├── qc/                       # 跨阶段 QC 小工具
│   ├── scan_subtitle_misnamed.py # H-SUB-01：扫描扩展名为 .srt 实为 JSON 的文件
│   └── check_narration_foundation.py # F 前：口播稿 ↔ 分镜 voiceover ↔ captions 条数
├── feedback/                 # 人类反馈落盘（FB-01）
│   └── append_human_feedback.py   # 追加 runs/<id>/qc/human_feedback.json 条目
├── ppt/                      # PPT 相关工具
│   └── recreate_from_images.py    # 从图片重新合成 PPT
├── assets/                   # 素材约定与校验
│   ├── README.md                  # 双版本出图、output_profile、D-AST-01 profile 表
│   └── validate_dual_assets.py    # both 模式下 mobile 素材检查（warn）
├── video/                    # 视频相关工具
│   ├── compose.py                 # 新版视频合成（storyboard + images + audio）
│   ├── generate_speaker_script.py # G：从 article.md 生成口播稿 speaker_script.md
│   ├── qa_video.py                # 视频阶段 QA（含音频分段 QC）
│   └── sync_with_ppt.py           # 旧版兼容工具（回退链路）
├── storyboard/               # 分镜相关工具
│   ├── qa_storyboard.py           # 分镜阶段 QA
│   ├── sync_durations_from_segments.py  # TTS 分段时长写回 storyboard（audio_master）
│   └── sync_from_speaker_script.py      # 口播稿为准：对齐 storyboard / slides / captions
├── tts/                      # TTS 相关工具
│   └── batch_generate.py          # 批量生成音频（默认先跑 G 门禁）
├── content/                  # 内容质量工具
│   └── qa_speaker_content.py      # 口播审美/内容质量门禁（合并 shared_opening_bans.yaml）
└── image/                    # 图片相关工具
    └── batch_generate.py          # 批量生成图片（支持 ComfyUI Qwen Image 专业摄影写真）
```

---

## 🛠️ 工具列表

### Run 骨架

#### `run/ensure_run_layout.py`

**用途**：新建或复制 run 后，一次性创建 `storyboards/`、`decks/`、`video/`、`qc/` 等标准子目录，避免 E 阶段写 `storyboard.json` 时因目录缺失失败。

```bash
python tools/run/ensure_run_layout.py --run-dir runs/<run_id> --qc
# 解读向占位 manifest（或与 run.yaml 中 product_run_profile: data_report_interpretation 联动）：
python tools/run/ensure_run_layout.py --run-dir runs/<run_id> --qc --data-report
```

约定见 `skills/deck.slides/SKILL.md`、`skills/video.script/SKILL.md`、`skills/orchestrator/SKILL.md`。

#### `run/require_g_pass_before_tts.py`

**用途**：独立执行 **`qa_gate --stage G`**（失败非零退出）。`tts/batch_generate.py` **默认已内置**对本脚本的调用；仍可用于「只验 G、不烧 TTS」或 Makefile 分步。详见 `docs/workflows/content-production-safe-execution.md` §7。

```bash
python tools/run/require_g_pass_before_tts.py --run-dir runs/<run_id> \\
  && python tools/tts/batch_generate.py --run-id <run_id>
# 或只给目录名：python tools/run/require_g_pass_before_tts.py --run-id <run_id> && ...
```

前置条件不满足（无 `runs/<id>` 或无 `decks/speaker_script.md`）时退出码 **2**；G 未通过时与 `qa_gate` 一致为 **1**。

#### `run/verify_f_state_alignment.py`

**用途**：只读校验 `state.json` 里 F 阶段产物摘要（`artifacts.F_video` / `artifacts.F`）是否与 `video/video_manifest.json` 的 `outputs.pc` 一致（路径、时长、体积），避免 HyperFrames/历史 run 遗留与真源脱节。详见 `docs/workflows/content-production-safe-execution.md` §5。

```bash
python tools/run/verify_f_state_alignment.py --run-dir runs/<run_id>
```

#### `run/validate_theme_candidates.py`

**用途**：校验 `themes/theme_candidates.json` 是否符合 `skills/_shared/schemas/theme_candidates.schema.json`，并检查 **恰有一条** `selected: true` 且与 `selected_theme_id` 一致。依赖 **`jsonschema`**（与 `validate_startup_card.py` 相同）。

```bash
python tools/run/validate_theme_candidates.py --run-dir runs/<run_id>
# 或指定文件（绝对路径，或与当前工作目录相对的路径）：
python tools/run/validate_theme_candidates.py --json runs/<run_id>/themes/theme_candidates.json
python tools/run/validate_theme_candidates.py --run-dir runs/<run_id> --json themes/theme_candidates.json
```

退出码：**0** 通过；**1** schema/一致性失败；**2** 参数或缺文件或未安装 jsonschema。

在 **`qa_gate --stage C`** 中可选启用：在 `run.yaml` 的 `qa` 下设置 `validate_theme_in_c: true`（默认 `false`）。仅当 `qc/A_report.json` 已通过且存在 `themes/theme_candidates.json` 时才执行校验；缺主题文件则跳过该检查项。

#### `run/validate_llm_article_review.py`

**用途**：校验 `qc/B_llm_review.json`、`qc/A_llm_review.json`、`qc/C_llm_review*.json`（含分块命名）是否符合 `skills/_shared/schemas/llm_article_review_report.schema.json`。无上述文件时 **退出 0**（便于 CI 可选步骤）。

```bash
python tools/run/validate_llm_article_review.py --run-dir runs/<run_id>
python tools/run/validate_llm_article_review.py --path runs/<run_id>/qc/C_llm_review.json
```

**与 `qa_gate` 联动**：`config/defaults.yaml` 中 **`qa.llm_review_enforce: true`**（且 `llm_review_stages` 非空）时，`qa_gate --stage A` / `--stage C` 会要求对应 `qc/*_llm_review.json` 已存在并调用本脚本做 schema 校验；`runs/<run_id>/run.yaml` 可设 **`qa.llm_review_enforce: false`** 豁免。详见 **`三万的写作项目.md`** §4.1.1。

#### `llm/openai_compatible_client.py`

**用途**：各脚本共用的 **OpenAI 兼容** `chat/completions` HTTP 与本机 **Bearer 解析**（`resolve_openai_api_key_for_bearer`）。说明见 `docs/workflows/local-openai-llm-tooling.md`、`tools/llm/README.md`。

#### `run/llm_article_pipeline_review.py`

**用途**：按 `docs/workflows/quality-gates-topic-research-article.md` §6.4 顺序拼接启动卡、主题、调研摘录与文章，调用 **OpenAI 兼容** Chat Completions，让模型输出 **单一 JSON 对象**，校验 schema 后写入 `qc/B_llm_review.json`、`qc/A_llm_review.json`、`qc/C_llm_review.json`（长文 C 段多块时为 `qc/C_llm_review.partNNofMM.json`）。**不替代** `qa_gate`。

**环境**：

- **openai_compatible**（默认）：`OPENAI_BASE_URL` 优先读环境变量，否则用 **`config/defaults.yaml`** 的 `llm_article_review.openai_base_url`（仓库默认本机 Ollama `http://127.0.0.1:11434/v1`）；云端请设 `OPENAI_API_KEY` 并覆盖 URL。模型默认 `llm_article_review.llm_model`（可与口播 `speaker_script.llm_model` 不同）。详见 **`docs/workflows/local-openai-llm-tooling.md`**。
- **cursor_agent_cli**：PATH 中需 `agent`；`--model` 或 `--cursor-model` 或配置里的 `cursor_agent_model`。`--provider cursor_agent_cli` 可覆盖 `run.yaml` / `defaults.yaml` 的 `llm_article_review.llm_provider`（未写时也可沿用 `speaker_script.llm_provider`）。

需 **`jsonschema`**。A 段默认要求 `qc/A_report.json` 已 `passed`（否则退出码 2；`--force` 跳过）。

```bash
# 仅预览组包（不写文件、不调 API）
python tools/run/llm_article_pipeline_review.py --run-dir runs/<run_id> --stage B --dry-run

# B 然后 C（须已配置 API）
python tools/run/llm_article_pipeline_review.py --run-dir runs/<run_id> --stage B --stage C --mode advisory

# Cursor CLI（与 generate_speaker_script 同源 agent -p）
python tools/run/llm_article_pipeline_review.py --run-dir runs/<run_id> --stage B --provider cursor_agent_cli
```

#### `data_report/render_slide_charts.py`

**用途**：按 `decks/slides.json` 标题与 bullets，把 `asset_manifest.json` 里每条 `chart` 路径写成 **1920×1080、RGBA 透明底** 的 PNG（无圆角内框），便于 HyperFrames 场景渐变透出、避免「图里再套一层白底卡片」。

```bash
python tools/data_report/render_slide_charts.py --run-dir runs/<run_id>
python tools/data_report/manifest_qa.py --run-dir runs/<run_id> --strict-files
```

### PPT 工具

#### `ppt/recreate_from_images.py`

**用途**: 从图片重新合成 PPT（不重新生成内容）

**适用场景**:
- 图片更新后需要同步到 PPT
- 使用不同图片源重新合成 PPT
- 快速生成多个版本的 PPT

**用法**:
```bash
# 基本用法
python tools/ppt/recreate_from_images.py \
  --run-id 2026-04-08_ai-agent-workplace

# 指定图片目录
python tools/ppt/recreate_from_images.py \
  --run-id 2026-04-08_ai-agent-workplace \
  --image-dir /path/to/images

# 使用自定义映射配置
python tools/ppt/recreate_from_images.py \
  --run-id 2026-04-08_ai-agent-workplace \
  --mapping-config config/my_mapping.json

# 指定输出文件
python tools/ppt/recreate_from_images.py \
  --run-id 2026-04-08_ai-agent-workplace \
  --output decks/deck_new.pptx
```

**参数说明**:
- `--run-id` (必需): Run ID
- `--image-dir` (可选): 图片目录路径
- `--mapping-config` (可选): 图片映射配置文件路径
- `--output` (可选): 输出 PPT 文件路径

**配置文件**:
- 默认映射：内置在脚本中
- 模板：`config/templates/image_mapping_template.json`
- 品牌配置：`config/brand.yaml`

---

### 视频工具

#### `video/compose.py`（推荐）

**用途**: 统一视频合成入口（scene 级镜头 + audio_master + 幂等）

**能力**:
- 输入：`storyboards/storyboard.json` + `assets/images/*.png` + `video/audio/*.wav`
- 配置：`config/defaults.yaml` 与 `run.yaml` 中的 `video.output_mode`（`pc` \| `mobile` \| `both`）及 `video.profiles`
- 输出：`video/final_output.mp4`（PC）；`both` 时额外 `video/final_output_mobile.mp4`；`video/video_manifest.json`（含 `outputs`）；`qc/F_report.json`
- 自动探测字幕内嵌能力（无 libass 时自动降级外挂 SRT）
- 幂等：输入哈希不变时返回 `no_op`

**用法**:
```bash
python tools/video/compose.py --run-id 2026-04-09_worker-llm-adaptation
python tools/video/compose.py --run-id 2026-04-09_worker-llm-adaptation --force
```

#### `video/generate_speaker_script.py`（G）

**用途**：从 `articles/article.md` 生成 `decks/speaker_script.md`（TTS 与 E 阶段口播真源）。

- **配置**：`config/defaults.yaml` → `speaker_script.llm_provider`
  - `cursor_agent_cli`：本机 [Cursor CLI](https://cursor.com/docs/cli/overview) `agent -p --model …`（与编辑器 Agent 同源订阅模型；`CURSOR_API_KEY` 或 `agent login`）
  - `openai_compatible`：OpenAI 兼容 HTTP（`OPENAI_API_KEY`，与 Cursor 无关）
- **无密钥占位**：`--no-llm` 均分正文为分段格式。
- **生成后自检**：`--self-check` 调用 `qa_speaker_content`，报告 `qc/speaker_generate_self_check.json`；`--refine` 在自检失败时再润色 **1 轮**（仅 `openai_compatible`）。也可在 `speaker_script.self_check` / `refine_on_fail` 开启。

```bash
python tools/video/generate_speaker_script.py --run-dir runs/<run_id>
python tools/video/generate_speaker_script.py --run-dir runs/<run_id> --provider cursor_agent_cli
python tools/video/generate_speaker_script.py --run-dir runs/<run_id> --no-llm
python tools/video/generate_speaker_script.py --run-dir runs/<run_id> --self-check
python tools/video/generate_speaker_script.py --run-dir runs/<run_id> --refine
```

#### 参考：从 Deck IR 到成片（D→G→E→F，**D-VIS-01**）

典型顺序（在 `content-factory` 根目录、已激活 `.venv`）：

```bash
RUN=runs/<run_id>
python tools/run/ensure_run_layout.py --run-dir "$RUN" --qc
# D：slides.json 已由 deck.slides 阶段写好
python tools/ppt/slides_json_to_pptx.py --run-dir "$RUN"
# G：口播真源（article → speaker_script.md；可选 LLM 辅助）
# python tools/video/generate_speaker_script.py --run-dir "$RUN"
# 可选：Pillow 字卡（title + image_brief）→ assets/images/slide_XX.png
python tools/assets/render_slide_cards_pillow.py --run-dir "$RUN"
# E：storyboard.json（voiceover 对齐 speaker_script）、再 TTS / 或静音占位
python tools/audio/prepare_compose_audio.py --run-dir "$RUN" all   # 或 silent-storyboard / check
python tools/storyboard/qa_storyboard.py --run-dir "$RUN"
python tools/video/compose.py --run-dir "$RUN"
python tools/qa_gate.py --run-dir "$RUN" --stage ALL
```

生图替换字卡后重新 `compose --force`；TTS 见 `tools/tts/batch_generate.py` 与 `tools/audio/prepare_compose_audio.py`。

#### `video/qa_video.py`

**用途**: F 阶段质量门禁（可解码性/流存在/分辨率/字幕/音频分段比值）

**输出**:
- `runs/<id>/qc/F_report.json`
- `runs/<id>/qc/audio_qc_report.json`
- `runs/<id>/qc/F_visual_consistency_report.json`（scene->asset 绑定覆盖率、strict 真源门禁）
- `runs/<id>/video/scene_asset_map.json`（每景实际用图、匹配方式、镜头表达式）

#### `video/sync_with_ppt.py`

**用途**: 从 PPT+ 音频合成视频（旧版回退链路）

**适用场景**:
- PPT 更新后需要同步更新视频
- 使用不同音频重新合成视频
- 快速生成多个版本的视频

**用法** (待实现):
```bash
python tools/video/sync_with_ppt.py \
  --run-id 2026-04-08_ai-agent-workplace \
  --ppt decks/deck_new.pptx \
  --audio video/audio/full_narration.wav
```

---

### 分镜工具

#### `storyboard/qa_storyboard.py`

**用途**: E 阶段质量门禁（slide_ref 对齐、时长范围、镜头字段合法性、**口播表达多样性 E-QC-01**）

**输出**:
- `runs/<id>/qc/E_report.json`
- `runs/<id>/qc/expression_diversity_report.json`（开场模式分布、禁用语命中；`strict` 下部分项会进入 `blocking_issues`）；禁用语可在 **`config/qa/shared_opening_bans.yaml`** 扩展（与 `qa_speaker_content` 共用）

#### `storyboard/sync_from_speaker_script.py`

**用途**: **口播稿为准**——将 `decks/speaker_script.md` 正文写回 `storyboards/storyboard.json` 的 `voiceover`、`decks/slides.json` 的 `speaker_notes`，并按当前分镜 + 分段音频再生 `video/captions.srt`。默认三项全开；`--storyboard-only` / `--no-slides` / `--no-captions` 可裁剪。

```bash
python tools/storyboard/sync_from_speaker_script.py --run-dir runs/<run_id>
```

#### `storyboard/sync_durations_from_segments.py`

**用途**: TTS 分段落盘后，把 `video/audio/segment_*_000.wav` 实测时长写回分镜并更新 `target_duration_sec`（与 `sync_from_speaker_script` 配合：先对齐正文，再对齐时长）。

```bash
python tools/storyboard/sync_durations_from_segments.py --run-dir runs/<run_id>
```

#### `qc/scan_subtitle_misnamed.py`

**用途**: 扫描 `runs/**.srt` 中内容为 JSON 的误命名文件（**H-SUB-01**）。约定见 [`docs/subtitle-file-conventions.md`](../docs/subtitle-file-conventions.md)。

```bash
python3 tools/qc/scan_subtitle_misnamed.py --runs-root runs
python3 tools/qc/scan_subtitle_misnamed.py --runs-root runs --fix-suggest
```

#### `qc/check_narration_foundation.py`

**用途**: F 前真源检查——`speaker_script.md` 解析正文与 `storyboard.voiceover` 是否一致、`captions.srt` 条数是否与分镜场景数一致。`qa_gate --stage F` 已内置；也可单独跑。

```bash
python3 tools/qc/check_narration_foundation.py --run-dir runs/<run_id>
python3 tools/qc/check_narration_foundation.py --run-dir runs/<run_id> --strict
```

`--strict`：即使 `demo_*` 等样本 run 也在正文不一致时返回非 0。

#### `feedback/append_human_feedback.py`

**用途**: 向 `runs/<id>/qc/human_feedback.json` 追加一条人类反馈（**FB-01**），供下轮编排读取。

```bash
python3 tools/feedback/append_human_feedback.py --run-dir runs/<id> --scope E --comment "口播第3景过快"
```

#### `qa_gate.py`

**用途**: QA 路由入口（按阶段触发 A/C/D/G/E/F/H 质检，并回写 `state.json` 阻断状态）

**用法**:
```bash
python tools/qa_gate.py --run-id 2026-04-09_worker-llm-adaptation --stage E
python tools/qa_gate.py --run-id 2026-04-09_worker-llm-adaptation --stage F
python tools/qa_gate.py --run-id 2026-04-09_worker-llm-adaptation --stage ALL
```

**输出**（stdout JSON）：`passed`, `checks[]`；当 `stage` 为 `F` 或 `ALL` 时额外包含 **`failed_profiles`**（与 `qc/F_report.json` 一致，标明有阻塞项的版本 id）。

补充（口播质量）：

- `stage=G/E/ALL` 会自动触发 `qa_speaker_content.py`
- profile 由 `run.yaml` / `defaults.yaml` 的 `qa.speaker_aesthetic_profile` 决定（`standard` | `strict` | **`web_native`**，默认互联网口播向）
- 产出报告：`qc/G_speaker_content_report.json` / `qc/E_speaker_content_report.json`
- check 名称：`qa.speaker_content.g` / `qa.speaker_content.e`
- **G-semantic（可选）**：`qa.slide_semantic_in_g: true`（`run.yaml` / `defaults.yaml`）时，G 阶段追加 `qa.slide_semantic`（与 `tools/run/qa_slide_semantic.py` 一致，可选 `slide_semantic_fail_on_degraded` / `slide_semantic_require_main_claim`）；通过后 `state.json` 含 `G_semantic.slide_semantic_last_ok_at` 等

#### `regression_check.py`（辅助）

**用途**：对指定 run 做文件存在性、时长区间（相对 `storyboard.target_duration_sec`）、`manifest.files` 哈希抽样校验；写入 `runs/<id>/qc/regression_report.json`。

```bash
python tools/regression_check.py 2026-04-10_content-factory-teaching-pc
```

---

### 音频（compose 前处理）

#### `audio/prepare_compose_audio.py`

**用途**: 把分段口播对齐到 `compose.py` 约定（`segment_NN_000.wav`、`audio_full.wav`），并可按分镜生成分段静音做链路验证。

**用法**:
```bash
python tools/audio/prepare_compose_audio.py --run-dir runs/<id> check
python tools/audio/prepare_compose_audio.py --run-dir runs/<id> silent-storyboard
python tools/audio/prepare_compose_audio.py --run-dir runs/<id> all   # link-mlx + concat
```

依赖：本机 `ffmpeg`、`ffprobe`；MLX 口播需先有 `video/audio/mlx_auto/slide_NN.wav`（见 `tts/batch_generate.py`）。

---

### TTS 工具

#### `tts/batch_generate.py`

**用途**: 按 `decks/speaker_script.md` 批量生成口播 WAV（MLX 克隆），输出到 `video/audio/mlx_auto/slide_NN.wav`。

**依赖**: 参考音 + 逐字稿；默认自动发现 `assets/voices/system/`，或在 `run.yaml` 写 `tts.voice_preset`（见 `config/voice_presets.yaml`）、或 `tts.reference_audio` + `reference_transcript` 显式路径。另见 `scripts/mlx_qwen3_tts_clone.py`；推荐 `.venv-mlx-audio`。

**用法**:
```bash
python tools/tts/batch_generate.py --run-id <run_id>
# 跳过内置 G（不推荐）：--skip-g-check 或 CONTENT_FACTORY_SKIP_G_BEFORE_TTS=1
```

**门禁**：启动合成前会先跑 `tools/run/require_g_pass_before_tts.py`（等价 `qa_gate --stage G`）。`batch_generate_skill(..., skip_g_check=True)` 或 `config` 含 `skip_g_check: true` 可跳过。

**快速单测**（不跑真实 TTS）：`pip install -r requirements-dev.txt`，再在仓库根执行 `pytest tests/test_tts_batch_generate_g_gate.py -v`。

生成后再执行 `audio/prepare_compose_audio.py … all` 与 `video/compose.py --force`。

---

### 图片工具（待提取）

#### `image/batch_generate.py`

**用途**: 批量生成 PPT 配图（支持 ComfyUI Qwen Image 专业摄影写真）

**适用场景**:
- 为 16-25 页 PPT 生成配图
- 使用 ComfyUI Qwen Image 本地渲染
- 使用 Cursor GenerateImage 快速生成
- 断点续传（跳过已生成的图片）

**用法**:
```bash
# ComfyUI 专业摄影写真（推荐）
python tools/image/batch_generate.py \
  --run-id 2026-04-11_canteen-guobao-tangcu-liji \
  --backend comfyui \
  --comfyui-host 127.0.0.1 \
  --comfyui-port 8000 \
  --style-profile realistic_food_photography \
  --steps 35 --cfg 7.5

# Cursor GenerateImage（快速）
python tools/image/batch_generate.py \
  --run-id 2026-04-11_canteen-guobao-tangcu-liji \
  --backend cursor \
  --skip-existing
```

**工作流说明**：
- **ComfyUI Qwen Image**: CLIPLoader + VAELoader + CheckpointLoader + **EmptySD3LatentImage**（关键！）
- **摄影提示词**: 包含光圈 f/2.8、黄金时段灯光、杂志级构图、暖色调
- **参数**: 1280x720, steps=35, cfg=7.5, 每图 5-8 分钟

**成功案例**：Run `2026-04-11_canteen-guobao-tangcu-liji` 生成 11 张专业美食摄影写真

**详见**: [BEST_PRACTICES.md](../BEST_PRACTICES.md#-专业摄影写真生成规范)

---

## 📋 通用约定

### 参数命名

所有工具遵循统一的参数命名规范：

- `--run-id`: 指定 Run ID
- `--output`: 指定输出文件路径
- `--config`: 指定配置文件路径
- `--verbose`: 显示详细输出

### 路径处理

- 所有路径支持相对路径和绝对路径
- 相对路径相对于工程根目录
- 自动创建不存在的输出目录

### 错误处理

- 成功返回 exit code 0
- 失败返回 exit code 1
- 警告信息打印到 stderr
- 错误信息包含详细原因和解决建议

---

## 🔧 配置管理

### 配置层级

1. **内置默认值**: 脚本中定义的默认参数
2. **模板配置**: `config/templates/` 目录中的模板
3. **用户配置**: `config/` 目录中的自定义配置
4. **命令行参数**: 优先级最高，覆盖所有配置

### 配置文件格式

- JSON: 结构化配置（如映射关系）
- YAML: 层次化配置（如品牌配置）
- Markdown: 文档化配置（如口播稿）

---

## 📚 相关文档

- [工作流文档](docs/workflows/) - 标准操作流程（含 [G-semantic 双轨口播规划](docs/workflows/llm-slide-semantic-narration-plan.md)）  
- **G-semantic 输入契约 Schema**：`skills/_shared/schemas/slide_llm_input_manifest.schema.json`  
- **G-semantic CLI**：`tools/run/build_slide_manifest.py`（写 `qc/slide_llm_input_manifest.json`）；`tools/run/slide_llm_narrate.py`（`--no-llm` / `--llm` / `--critique` / `--continue-on-error` / `--self-check` / `--resume` / `--force-resume` / `--install-to-decks` / `--normalize-speaker-md` 写盘前 demote+合并重复节 / `--emit-slide-json` → `qc/slide_semantic/Sxx.json`，checkpoint 在 `qc/slide_semantic/checkpoint.json`）；`tools/run/qa_slide_semantic.py`（抽检 `S*.json`：grounding、可选 `--strict-manifest` / `--bundle` / `--fail-on-degraded` / `--require-main-claim`）；`tools/run/check_speaker_script_slide_headers.py`（TTS 前：`decks/speaker_script.md` 中 `## Snn` 是否重复/缺页，默认对照 `run.yaml` 的 `target_pages`）；`tools/run/normalize_speaker_script_md.py`（对任意 `.md` 串联 demote+merge，CLI：`--markdown` + `--apply`）；`tools/run/merge_duplicate_speaker_script_headers.py`（将相邻重复 `## Snn` 空壳+正文合并为一节，标题与 `**口播正文**` 之间的块如 `> slide_id:` 会保留，默认 dry-run，`--apply` 写回并备份）；`tools/run/demote_slide_id_headings.py`（把误用的 **`## slide_id:`** 改成 **`> slide_id:`**，避免 `parse_speaker_script` 按 `## ` 切碎丢页）
- [配置模板](config/templates/) - 可复用的配置模板
- [最佳实践](BEST_PRACTICES.md) - 使用指南和技巧

---

## 🚀 开发新工具

### 目录结构

```
tools/
└── <category>/
    └── <tool_name>.py
```

### 必备要素

1. **Shebang**: `#!/usr/bin/env python3`
2. **文档字符串**: 说明用途、用法、参数
3. **argparse**: 命令行参数解析
4. **错误处理**: try-except 和 exit code
5. **路径处理**: 使用 `Path` 对象，支持相对路径

### 示例模板

```python
#!/usr/bin/env python3
"""
工具名称

用途：简短说明
用法：示例命令
"""

import argparse
import sys
from pathlib import Path

ENGINE_ROOT = Path(__file__).parent.parent.parent

def main():
    parser = argparse.ArgumentParser(description='工具描述')
    parser.add_argument('--run-id', required=True, help='Run ID')
    parser.add_argument('--output', help='输出文件路径')
    args = parser.parse_args()
    
    # 实现逻辑
    pass

if __name__ == "__main__":
    main()
```

---

## 📞 支持

遇到问题？

1. 查看工具顶部的文档字符串
2. 运行 `python <tool>.py --help` 查看帮助
3. 查看 [docs/workflows/](docs/workflows/) 中的详细指南
4. 在 GitHub Issues 中提问

---

**最后更新**: 2026-04-09  
**维护人**: Content Factory Team
