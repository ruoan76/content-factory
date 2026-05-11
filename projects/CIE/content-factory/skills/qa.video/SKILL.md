# Skill: `qa.video`

**阶段**：F 质检

ffprobe、音轨、分辨率、可选响度/字幕漂移。见 §11.2（F 行）。

## Trigger

- 在 F 阶段产物生成后由 `qa.gate` 调用。  
- 期望成片存在（由 `run.yaml` / `defaults` 的 `video.output_mode` 与 `video.profiles` 决定，可为 PC、Mobile 或两者）。

## Inputs

- `runs/<id>/video/final_output.mp4`（PC 默认）及/或 `final_output_mobile.mp4`（`mobile`/`both`）  
- `runs/<id>/video/video_manifest.json`（含 `outputs`）  
- `runs/<id>/video/captions.srt`；竖屏时 `captions_mobile.srt`（与口播同源时可内容一致）  
- `run.yaml`：`qc_profile`, 分辨率/时长目标（若定义）
- **可选（音频 QC 门禁，复利改进点 3）**：
  - `runs/<id>/video/audio_segments_dir`（如 `icl_1p7b_base_segments/`）
  - `runs/<id>/video/tts_alignment.json`（用于时长对比）

## Outputs

- `runs/<id>/qc/F_report.json`（或汇总中的 F 子对象）  
- 字段：`stage`, `profile`, `passed`, `passed_all`（与多版本输出一致）, `outputs{}`, **`failed_profiles[]`**（有阻塞项的版本 id，如 `pc` / `mobile`）, `blocking_issues[]`, `warnings[]`, `metrics{}`
- `runs/<id>/qc/F_visual_consistency_report.json`：scene→asset 绑定与画面真源检查（覆盖率、缺失场景、匹配方式）。
- `runs/<id>/video/scene_asset_map.json`：每景实际用图、匹配结果、镜头渲染参数（`camera`/`motion_intensity`/`zoompan_expr`）。
- **`qc_profile=strict`**：成片分辨率与对应 `video.profiles[].resolution` 不一致 → **阻塞**；非 strict 为 **warning**。  
- **`qc_profile=strict` 且 `output_mode=both`**：若存在 `assets/asset_manifest.json` 与 storyboard 场景，则要求 manifest 中 `output_profile=mobile` 且带 `slide_number` 的资产覆盖**全部**场景，否则阻塞并通常将 **`mobile`** 记入 `failed_profiles`。
- **`qc_profile=strict` 画面真源门禁**：`asset_manifest.assets[].render_source_profile` 必须属于 `qa.video.strict_allowed_render_source_profiles`（默认仅 `deck_pages`；可在 `run.yaml` 放宽），否则阻塞。
- **可选（音频 QC 门禁，复利改进点 3）**：
  - `runs/<id>/qc/audio_qc_report.json`（含每段时长 ratio 和异常标记）

## Idempotency

- 在媒体文件与规则未变化时重复执行，结果应一致（忽略时间戳）。

## Invalidation

- QC 报告不改变上游状态；但 `passed=false` 阻止 F 放行为完成态。

## Failure / Retry

- `retryable_error`：探针工具临时不可用、I/O 锁冲突。  
- `fatal`：成片缺失或完全不可解码。  

## QC Hook

- 本 Skill 为终态门禁，结果由 `qa.gate` 汇总并决定是否通过发布前检查。

## 推荐方案（GitHub 调研吸收）

- 必检：成片可解码、音轨存在、字幕存在、分辨率符合约定。  
- 建议输出 `metrics`：duration_sec、avg_loudness、subtitle_drift_sec。  
- 技术不可用项为 block；体验类偏差先 warn。

### 音频质量门禁（Audio QC，复利改进点 3）

**目的**: 早期拦截 TTS 退化问题（复读/卡音/提前结束），避免无效渲染。

**执行流程**（在 F 阶段 QC 前执行）:

1. **读取音频分段和对齐时间轴**：
   - 输入：`audio_segments_dir`（如 `icl_1p7b_base_segments/`）
   - 输入：`tts_alignment.json`（用于获取每段时窗）

2. **逐段检查时长比例**：
   - 对每段 `scene_XX.wav`，用 `ffprobe` 获取实际时长
   - 计算 `ratio = wav_duration / srt_slot_duration`
   - 阈值：
     - `ratio < 0.5` → 异常（提前结束，可能卡音）
     - `ratio > 1.6` → 异常（过长，可能复读）

3. **生成 `audio_qc_report.json`**：
   ```json
   {
     "stage": "F_audio",
     "passed": true/false,
     "total_segments": 25,
     "outlier_segments": [
       {"idx": 1, "ratio": 0.07, "status": "early_eos"},
       {"idx": 9, "ratio": 0.07, "status": "early_eos"}
     ],
     "thresholds": {"min_ratio": 0.5, "max_ratio": 1.6},
     "auto_retry_count": 0
   }
   ```

4. **自动重生成逻辑**（可选）:
   - 若 `outlier_segments > 10` 段：
     - 自动触发 TTS 重生成（最多 2 次）
     - 使用更保守参数（`temperature=0.4, repetition_penalty=1.4`）
   - 若重生成后仍 `>10` 段 → `blocking_issues`

**MVP 验收标准**:
- `audio_qc_report.json` 能标红异常段
- 阈值可配置（`min_ratio`, `max_ratio`）
- 自动重生成逻辑工作正常

**对应 Skill 更新**:
- `skills/qa.video/SKILL.md` 的 `Inputs` 和 `Outputs`
- `skills/video.compose/SKILL.md` 的 `QC Hook`（触发音频 QC）

参考实践：
- FFmpeg 生态探针与合成链路

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
