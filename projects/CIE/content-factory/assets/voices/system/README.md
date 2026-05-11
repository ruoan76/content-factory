# 系统参考音色说明

## 📍 用途

本目录存放 TTS 声音克隆的参考音频和文本，用于生成统一的口播音色。

多内容类型声线见 **`config/voice_presets.yaml`** 与 **`assets/voices/presets/`**（`run.yaml` → `tts.voice_preset`）；未设置 preset 时仍使用本目录自动发现逻辑。

## ⚠️ 关键规则（必读）

### 1. 参考文本必须与口播内容不同

**错误示例**（会导致 TTS 生成异常）：
- ❌ 参考文本 = S01 口播稿
- ❌ 参考文本 = 任何要生成的口播内容

**正确示例**：
- ✅ 参考文本 = 中性文本（新闻、故事、通用段落）
- ✅ 参考文本 = 与所有口播内容都不同的文本

**原因**：声音克隆模型需要学习"音色特征"，如果参考音频说的内容 和 要生成的文本相同，模型会困惑是要克隆音色还是直接复制参考音频，导致生成异常（时长过短、声音破碎）。

### 2. 参考音频格式要求

| 属性 | 要求 | 说明 |
|------|------|------|
| 格式 | `.wav` (优先) 或 `.m4a` | WAV 无损，避免转码损失 |
| 采样率 | 24kHz / 48kHz | 与 Qwen3-TTS-12Hz 模型匹配 |
| 时长 | 建议 5–60 秒（`batch_generate` 校验 5–65 秒） | 太短学不到音色；过长易引入噪音，略超 60s 的 m4a 直转 wav 可放行 |
| 内容 | 清晰口播、无背景音 | 纯人声最佳 |

### 3. 参考文本要求

| 属性 | 要求 |
|------|------|
| 长度 | > 10 字（建议 30-200 字） |
| 语言 | 与口播一致（中文/英文） |
| 内容 | 完整句子、有标点 |
| 差异性 | 与所有口播内容都不相同 |

## 官方预设音色（CustomVoice，可选）

若在 run 的 `run.yaml` 中设置 `tts.voice`（例如 `Uncle_Fu`），`tools/tts/batch_generate.py` 会改用 **mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16**，走 Qwen3-TTS 内置预设说话人，**不再读取**本目录的 `reference.wav` / `reference_transcript.txt`。与「参考音克隆」二选一；可选 `tts.custom_voice_model` 覆盖默认 CustomVoice 权重 id。

内置名示例（以 mlx-audio 模型 `supported_speakers` 为准，大小写不敏感）：`serena`、`vivian`、`uncle_fu`、`ryan`、`aiden`、`ono_anna`、`sohee`、`eric`、`dylan`。

## 📁 文件说明

- `reference.wav` / `reference.m4a`：参考音频文件（**二者应同源**：若以 m4a 为母带，wav 请用下述命令生成，避免与母带不一致。）
- `reference_transcript.txt`：参考音频的逐字稿（**必须与口播内容不同**）
- `README.md`：本说明文档

**m4a → wav（与母带时长、内容一致）**：

```bash
ffmpeg -y -i reference.m4a -ar 48000 -ac 2 -c:a pcm_s16le reference.wav
```

## 🔧 如何更换参考音色

1. **准备新参考音频**
   - 录制或选取一段 5-60 秒的清晰人声
   - 确保内容中性（与任何口播都不同）

2. **转换格式**（如需要）
   ```bash
   ffmpeg -i input.mp3 -ar 48000 -ac 2 reference.wav
   ```

3. **写参考文本**
   - 听写参考音频的完整内容
   - 保存到 `reference_transcript.txt`
   - **确认与所有口播稿不同**

4. **验证**
   ```bash
   python tools/tts/batch_generate.py --run-id <test_run>
   ```
   - 检查生成的音频时长是否合理（每段 > 3 秒）
   - 检查语速是否正常（4-6 字/秒）

## 🚨 常见错误

### 错误 1：生成音频时长过短（< 2 秒）

**原因**：参考文本与口播内容相同

**解决**：
1. 修改 `reference_transcript.txt` 为不同的文本
2. 重新运行 TTS 生成

### 错误 2：生成声音破碎/结巴

**可能原因**：
- 参考音频质量差（有背景音/噪音）
- 参考音频时长不合适（< 5 秒或 > 60 秒）
- 采样率不匹配

**解决**：
1. 检查参考音频格式（应为 24kHz/48kHz）
2. 更换更清晰的参考音频
3. 调整 `chunk_max_chars` 参数（默认 40）

### 错误 3：语速过快/过慢

**调整参数**（在 `run.yaml` 中）：
```yaml
tts:
  temperature: 0.45      # 降低可使声音更稳定
  chunk_max_chars: 80    # 增大可减少碎片化
```

## 📊 质量检查清单

生成 TTS 后，应检查：

- [ ] 每段时长 > 3 秒
- [ ] 平均语速 4-6 字/秒
- [ ] 声音流畅、无破碎
- [ ] 音色一致性好
- [ ] 无异常静音段

## 🔗 相关工具

- `tools/tts/batch_generate.py`：批量 TTS 生成
- `tools/audio/prepare_compose_audio.py`：音频拼接与对齐
- `tools/video/compose.py`：视频合成

## 📝 更新记录

- **2026-04-10**：明确参考文本与口播内容必须不同的规则（修复 Qwen3-TTS 短路问题）
- 初始版本：参考音频使用 Salesforce 讲解稿（62.8 秒，48kHz）
