# TTS 质量强化方案

## 📋 背景

2026-04-10 在内容工厂教学 run 中遇到 Qwen3-TTS-12Hz-1.7B 生成异常问题，经排查为参考文本与口播内容完全相同导致模型"短路"。本文档记录问题根因、解决方案及框架级改进措施。

---

## 🔍 问题分析

### 问题现象

**之前**：Qwen3-TTS-12Hz-1.7B 效果良好，生成流畅中文口播  
**这次**：生成音频时长异常（1-11 秒）、声音破碎结巴

### 根因诊断

| 项目 | 之前（正常） | 这次（异常） |
|------|-------------|-------------|
| 参考文本 | Salesforce 讲解稿 | S01 口播稿（与生成内容相同） |
| 参考音频 | 62.8s @ 48kHz | 13.7s @ 44.1kHz |
| 生成内容 | S01-S20 口播 | S01-S20 口播 |
| **关键差异** | 参考≠生成 | **参考=生成（S01）** |

**根本原因**：声音克隆模型需要"参考音频说的内容"与"要生成的文本"**不同**，模型才能学习到音色特征并应用到新内容上。如果两者相同，模型会困惑是要克隆音色还是直接复制参考音频，导致生成异常。

### 深层问题

1. **没有前置校验**：未检查参考文本与生成内容的差异性
2. **错误信息不透明**：模型失败但没有明确报错
3. **参考音频格式不统一**：m4a (62.8s) vs wav (13.7s)
4. **缺乏质量检查**：生成后未检测时长/语速异常

---

## ✅ 解决方案

### 1. 框架级改进（已实施）

#### 1.1 参考音频前置校验

**文件**：`tools/tts/batch_generate.py` - `load_reference_audio()`

**校验规则**：
- 参考文本长度 > 10 字
- 参考音频时长 5-60 秒
- 优先使用 WAV 格式（无损）

**代码示例**：
```python
# 校验参考音频时长
duration = float(ffprobe_output)
if duration < 5 or duration > 60:
    raise ValueError(f"参考音频时长异常：{duration:.1f}秒（应在 5-60 秒之间）")
```

#### 1.2 参考文本与口播内容差异性校验

**文件**：`tools/tts/batch_generate.py` - `batch_generate_skill()`

**校验规则**：
- 参考文本 ≠ 任何口播段（完全匹配）
- 参考文本 ∉ 任何口播段（非子串关系）
- 任何口播段 ∉ 参考文本（非子串关系）

**错误提示**：
```
参考文本与 1 段口播内容冲突：S01（完全相同）。
声音克隆要求参考音频说的内容 与 要生成的口播内容 必须不同！
请修改 assets/voices/system/reference_transcript.txt
```

#### 1.3 生成后质量检查

**文件**：`tools/tts/batch_generate.py` - `batch_generate_skill()`

**检查项**：
- 单段时长：3-120 秒
- 平均语速：3-8 字/秒（正常 4-6 字/秒）
- 输出质量报告到 `qc/tts_batch_status.json`

**输出示例**：
```
✅ 批量生成完成！
  成功：20/20 段
  总时长：428.2 秒
  总字数：1971 字
  平均语速：4.6 字/秒

✓ 质量检查通过
```

### 2. 文档化（已实施）

**文件**：`assets/voices/system/README.md`

**内容**：
- 关键规则（参考文本必须与口播不同）
- 参考音频格式要求
- 如何更换参考音色
- 常见错误与解决方案
- 质量检查清单

### 3. 参考音色规范化

**当前配置**：
- 参考音频：`assets/voices/system/reference.wav` (13.7s, 44.1kHz, stereo)
- 参考文本：Salesforce 讲解稿（227 字，与所有口播内容不同）
- TTS 模型：`mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16`

---

## 📊 验证结果

### 改进前（异常）
```
slide_01: 1.28s  ❌
slide_02: 2.16s  ❌
slide_06: 11.30s ❌
slide_09: 0.08s  ❌
```

### 改进后（正常）
```
slide_01: 15.14s ✓
slide_02: 16.60s ✓
slide_06: 25.18s ✓
slide_09: 16.82s ✓
平均语速：4.6 字/秒 ✓
```

---

## 🎯 执行清单

### 下次使用 TTS 时的检查步骤

1. **检查参考文本**
   ```bash
   cat assets/voices/system/reference_transcript.txt
   # 确认与任何口播内容都不同
   ```

2. **运行批量生成**
   ```bash
   python tools/tts/batch_generate.py --run-id <run_id>
   ```

3. **查看质量报告**
   ```bash
   cat runs/<run_id>/qc/tts_batch_status.json
   # 检查 duration_issues 是否为空
   ```

4. **验证生成结果**
   - 每段时长 > 3 秒
   - 平均语速 4-6 字/秒
   - 声音流畅无破碎

---

## 📝 维护指南

### 如何更换参考音色

1. **准备新参考音频**
   - 录制 5-60 秒清晰人声
   - 内容为中性文本（与任何口播都不同）

2. **转换格式**
   ```bash
   ffmpeg -i input.mp3 -ar 48000 -ac 2 reference.wav
   ```

3. **写参考文本**
   - 听写完整内容
   - 保存到 `reference_transcript.txt`

4. **验证**
   ```bash
   python tools/tts/batch_generate.py --run-id <test_run>
   # 应通过所有校验
   ```

### 故障排查

| 症状 | 可能原因 | 解决方案 |
|------|---------|---------|
| 时长<2 秒 | 参考文本与口播相同 | 修改 reference_transcript.txt |
| 声音破碎 | 参考音频质量差 | 更换清晰参考音频 |
| 语速过快 | chunk_max_chars 太小 | 调整为 60-80 |
| 语速过慢 | chunk_max_chars 太大 | 调整为 30-40 |

---

## 🔗 相关文件

- `tools/tts/batch_generate.py`：批量 TTS 生成（含校验逻辑）
- `tools/audio/prepare_compose_audio.py`：音频拼接
- `assets/voices/system/README.md`：参考音色说明
- `docs/TTS 质量强化方案.md`：本文档

---

## 📅 更新记录

- **2026-04-10**：
  - 实施参考文本差异性校验
  - 实施参考音频时长校验
  - 实施生成后质量检查
  - 编写参考音色文档
  - 修复 ffprobe 输出解析问题
