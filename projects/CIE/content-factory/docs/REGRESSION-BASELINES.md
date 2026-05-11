# 回归基线（竖屏多版本）

用于手工或 `tools/regression_check.py` 验证三类配置：

| 配置 | `video.output_mode` | 期望产物 |
|------|---------------------|----------|
| PC 默认 | `pc`（或缺省） | `video/final_output.mp4`，`video/captions.srt` |
| 仅竖屏 | `mobile` | `video/final_output_mobile.mp4`（或 profiles 中 `output_file`），`captions_mobile.srt` |
| 双版本 | `both` | 上表两者皆有；`video_manifest.json` 中 `outputs.pc` 与 `outputs.mobile` |

**QC**：`python3 tools/video/qa_video.py --run-dir runs/<id>` 应按 `defaults`+`run.yaml` 检查所有期望文件。

**素材**：`both` 时见 [tools/assets/README.md](../tools/assets/README.md)。
