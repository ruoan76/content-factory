# Skill: `video.compose`

**阶段**：F

画面 + 音频 + 字幕；遵守 `timing_mode` 与 [templates/video/README.md](../../templates/video/README.md)。

## Trigger

- `state.current_stage == "F"` 且 E 已完成。  
- 必需输入存在：`storyboards/storyboard.json`、音频资源、字幕/时间轴数据。  
- 无影响 F 的未决红灯，HITL 若要求发布前确认则先等待。

## Inputs

- `runs/<id>/storyboards/storyboard.json`。  
- `runs/<id>/video/` 下音频与字幕中间产物（按团队约定命名）。  
- `run.yaml`：`timing_mode`, `target_video_length_sec`, `lang`。  
- `templates/video/README.md`：分辨率、画幅比、字幕格式默认。

## Outputs

- `runs/<id>/video/final_output.mp4`（横屏 PC，默认）。  
- `runs/<id>/video/final_output_mobile.mp4`（当 `video.output_mode` 为 `mobile` 或 `both` 时）。  
- `runs/<id>/video/captions.srt`（PC）；`captions_mobile.srt`（竖屏，与 PC 同源口播时可内容一致、样式由 compose 侧 `burn_margin_v` 区分）。  
- `runs/<id>/video/video_manifest.json`（含 `outputs.pc` / `outputs.mobile` 与 `output_mode`）。  
- 更新：
  - `state.artifacts["F"]`
  - `manifest.files["F.video"]`, `manifest.files["F.captions"]`, `manifest.files["F.video_manifest"]`
  - `events`（`start/done|error`）

## Idempotency

- 对 storyboard + 音频 + 参数计算稳定哈希；哈希未变化时允许 `no_op`。  
- 若仅封装参数变化但输出二进制一致，可 `partial_success` 并更新 manifest metadata。

## Invalidation

- F 为终态阶段；若输入 `storyboard` 或音频哈希变化，应视已有成片过期并重做 F。  
- 过期动作需写 `event=invalidate` 与旧产物引用的 manifest 标记。

## Failure / Retry

- `retryable_error`：转码中断、临时资源读写失败。  
- `fatal`：关键输入缺失、解码器不支持、时间轴不可对齐。  
- 重试上限后失败，写入 `state.errors[]` 与 `event=error`。

## QC Hook

- 调用 `qa.video`：可解码性、音轨存在、分辨率/字幕检查。  
- `qa.video` block 时 F 不得写入 `completed[]`。

## 推荐方案（GitHub 调研吸收）

- 合成前先校验输入完整性（storyboard、字幕、音频/画面资源）。  
- `audio_master` 模式下，以音频实际长度回写最终时长。  
- 产出层分离：真实成片与 `video_manifest` 同时保留，便于回归。

参考实践：
- FFmpeg 生态流水线（字幕烧录、拼接、转码）

- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
