# Skill: `video.tts`

**阶段**：E/F

文本 → 音频；回写 `audio_actual_sec`。**新开 TTS 商业账号为红灯**。

## Trigger

- E 阶段 `storyboard.json` 已生成后执行（可视作 E→F 过渡）；**上游**应先有 G 阶段 `decks/speaker_script.md`（口播真源），分镜 `voiceover` 与之对齐。  
- `storyboards/storyboard.json` 存在且包含 `scenes[].voiceover`。  
- 若使用新商业 TTS 账号，需先完成红灯审批。

## Inputs

- `runs/<id>/decks/speaker_script.md`（口播真源；与分镜 `voiceover` 一致）  
- `runs/<id>/storyboards/storyboard.json`  
- `run.yaml`：`lang`, `timing_mode`, 音色/语速参数（若定义）  
- `speaker_script.mobile_compact`（`config/defaults.yaml` 与 `run.yaml` 合并）：为 true 时，`tools/tts/batch_generate.py` 将 `tts.chunk_max_chars` 与 **28** 取较小值，便于竖屏短句节奏。  
- TTS 引擎配置（本地或云）
- `config/defaults.yaml` 的 `tts.*`（若 `run.yaml` 未覆盖）

## Outputs

- `runs/<id>/video/audio/scene-*.wav|mp3`（按 scene 分轨）  
- 回写或生成对齐文件，至少记录每段 `audio_actual_sec`  
- 可选：`runs/<id>/video/tts_manifest.json`（音频元数据）  
- 更新 `manifest.files` 与 `events`

## Idempotency

- 对 `voiceover + tts_params` 计算哈希，哈希不变时复用已生成音频。  
- 避免重复合成同一 scene 音频。

## Invalidation

- 任一 scene 音频哈希变化，需失效 F 并触发重新合成。  
- 若 `audio_master` 模式且时长变化显著，需标记字幕/时间轴过期。

## Failure / Retry

- `retryable_error`：TTS 服务超时、临时配额不足。  
- `fatal`：voiceover 缺失、音频输出不可写、红灯未批复却需新订阅。  

## QC Hook

- 由 `qa.video` 或扩展检查验证音频存在性、时长有效性与可解码性。

## 推荐方案（GitHub 调研吸收）

- 逐 scene 合成音频并回写 `audio_actual_sec`，作为 `audio_master` 的主时钟。  
- 口播文本先做可读性规范（断句、数字读法、专有名词）。  
- 输出音频元数据，便于合成与 QC 阶段复核。

## 默认引擎策略（项目约定）

- 默认使用 `mlx_customvoice`（本地声音克隆），参考音色来自：
  - `assets/voices/system/reference.m4a`
  - `assets/voices/system/reference_transcript.txt`
- 仅当本地克隆不可用（模型/环境/文件缺失）时，回退到 `system_say`。
- 若显式指定商用云 TTS（如 ElevenLabs），遵守红灯审批规则。

参考实践：
- TTS + 字幕时间轴流水线（社区通用）

- **红灯规则**：新开商业 TTS 订阅需先审批。  
- **质检联动**：`qa.video` 可校验音频存在性与时长偏差。  
- **调研文档**：见 [../_shared/github_research.md](../_shared/github_research.md)。
