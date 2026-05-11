# 声线克隆预设（voice_preset）

v1 评审冻结四个 slug，与 `config/voice_presets.yaml` 一一对应：

| slug | 适用内容 | 录制气质要点 |
|------|----------|----------------|
| `default_neutral` | 通用深度稿 | 中性、稳、少表演 |
| `briefing_exec` | 研判、职场、商业 | 短句、结论感，忌演讲喊麦 |
| `teach_clear` | 教程、清单、How-to | 咬字清、教学停顿 |
| `story_warm` | 人文、叙事主线 | 有温度，仍保持口齿清楚 |

## 用法

在 run 的 `run.yaml` 中：

```yaml
tts:
  voice_preset: briefing_exec
```

若同时写 `reference_audio` + `reference_transcript`，**显式路径优先**，`voice_preset` 被忽略。

## 资产约定

每档（除仅指向 system 的 `default_neutral` 外）在 `presets/<slug>/` 下放置：

- `reference.wav`（或暂用指向 `../system/` 的占位链接）
- `reference_transcript.txt`（与 wav 内容一致，且与**任意**项目口播全文不同）

详见 `assets/voices/system/README.md` 中的参考音规则。
