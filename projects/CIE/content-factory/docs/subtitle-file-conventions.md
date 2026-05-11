# 字幕与对齐文件命名约定（H-SUB-01）

避免「JSON / 对齐元数据」误用 `.srt` 扩展名，导致编辑器、FFmpeg `subtitles=` 与人工校对链路混淆。

## 扩展名与用途

| 扩展名 | 用途 | 内容形态 |
|--------|------|----------|
| `.srt` | SubRip 字幕，供烧录、播放器、口播校对 | 纯文本；块以序号行 + `HH:MM:SS,mmm --> HH:MM:SS,mmm` 时间轴开头 |
| `.ass` / `.ssa` | 高级样式字幕（如 `burn_ass`） | ASS 语法 |
| `.vtt` | WebVTT | `WEBVTT` 头或 `00:00:00.000 -->` 样式时间轴 |
| `.json` | TTS 对齐、词级时间戳、工具中间态 | **必须**使用 `.json`，不得伪装成 `.srt` |
| `.ndjson` / `.jsonl` | 按行 JSON 日志或事件流 | 同上 |

## 命名建议（`video/` 下）

- **成片烧录用**：`captions.srt` 或 `subtitles_for_burn.srt`（内容须为真 SRT）。
- **可编辑副本**：`subtitles_for_edit.srt`。
- **TTS / 强制对齐产物**：`tts_alignment.json`、`tts_aligned_proper.srt`（仅当内容符合 SRT 语法时用 `.srt`）。
- **从 MP4 抽取的文本轨**：建议 `extracted_from_mp4.srt`；若实为 JSON，改名为 `extracted_from_mp4.json`。

## 禁止项

- 不得将 **JSON 对象或数组整文件** 保存为 `*.srt`。
- 不得使用「仅改扩展名」把 JSON 当作字幕交给 `ffmpeg -vf subtitles=`（会失败或产生静默错误）。

## 扫描历史 Run

```bash
python3 tools/qc/scan_subtitle_misnamed.py --runs-root runs
```

默认递归 `runs/**`，列出疑似「扩展名为 .srt 但内容为 JSON」的文件；`--fix-suggest` 仅打印建议重命名目标，不修改磁盘。
