# 重新生成音频和视频的步骤

> **现行契约**（避免与主流程混淆）：口播真源为 **G** `decks/speaker_script.md`，**E** `storyboard.json` 的 `voiceover` 须与之对齐；编排偏序见 `三万的写作项目.md`。下文为某次历史 run 的迭代备忘，步骤名仍可能写「先分镜后口播」——以主文档为准。  
> **脚本路径**：原 `runs/2026-04-08_ai-agent-workplace/scripts/*.py` 已迁至 `docs/archive/legacy-run-scripts/2026-04-08_ai-agent-workplace/`；下列命令已按新路径书写。

## 已完成的工作

✅ 1. 优化口播稿（`speaker_script_v2.md`）
   - 消除重复句式"这一页我们围绕...展开"
   - 消除高频出现的"重点有三点"
   - 使用 7 种多样化开场方式

✅ 2. 更新规则源头
   - `skills/video.script/SKILL.md` - 新增表达多样性规范
   - `skills/qa.storyboard/SKILL.md` - 新增重复句式检测
   - `templates/deck/speaker_script_example.md` - 优秀样例模板

✅ 3. 更新 storyboard.json
   - 已用 v2 口播稿更新所有 25 页的 voiceover 字段
   - 新文件：`storyboards/storyboard_v2.json`

## 下一步：重新生成音频和视频

### 方案 A：使用现有脚本（推荐）

运行完整生成脚本：

```bash
cd /Users/tianfch/.openclaw/workspace/projects/CIE/content-factory

# 激活 TTS 虚拟环境
source .venv-mlx-audio/bin/activate

# 运行音频生成脚本
python3 docs/archive/legacy-run-scripts/2026-04-08_ai-agent-workplace/regenerate_audio_video.py
```

**预计时间**：约 15-20 分钟（25 段音频生成）

### 方案 B：手动分步执行

#### 步骤 1：生成音频片段

```bash
source .venv-mlx-audio/bin/activate

# 逐页生成音频（示例：第 1 页）
python3 scripts/mlx_qwen3_tts_clone.py one \
  --ref-audio assets/voices/system/reference.m4a \
  --ref-text "与参考音频一致的朗读原文" \
  --text "AI Agent 正在改写 2026 年的工作方式。核心变化有三点..." \
  -o runs/2026-04-08_ai-agent-workplace/video/audio/mlx_cursor_v4/slide_01.wav
```

对 25 页重复此过程。

#### 步骤 2：拼接音频

```bash
cd runs/2026-04-08_ai-agent-workplace/video/audio/mlx_cursor_v4

# 创建音频列表
ls slide_*.wav | sort > audio_list.txt

# 使用 ffmpeg 拼接
ffmpeg -y -f concat -safe 0 -i audio_list.txt -c pcm_s16le full_narration.wav
```

#### 步骤 3：生成新视频

```bash
cd /Users/tianfch/.openclaw/workspace/projects/CIE/content-factory

python3 docs/archive/legacy-run-scripts/2026-04-08_ai-agent-workplace/create_video_from_new_ppt.py
```

**注意**：该脚本会使用新的音频文件合成视频

### 方案 C：使用自动化脚本（最简单）

```bash
cd /Users/tianfch/.openclaw/workspace/projects/CIE/content-factory

# 运行一键生成脚本
python3 docs/archive/legacy-run-scripts/2026-04-08_ai-agent-workplace/regenerate_audio_video.py
```

该脚本会：
1. 解析 `speaker_script_v2.md`
2. 逐页生成 25 段音频
3. 自动拼接所有音频
4. 合成最终视频

## 输出文件

- 音频：`video/audio/mlx_cursor_v4/full_narration.wav`
- 视频：`video/final_cursor_v4.mp4`

## 预计效果

- ✅ 无重复句式"这一页我们围绕...展开"
- ✅ 无高频"重点有三点"（改用多样化表达）
- ✅ 7 种开场方式轮换使用
- ✅ 口语化表达，更自然流畅

## 验证清单

生成完成后，检查：

- [ ] 播放视频，听是否有"重点有三点"重复
- [ ] 检查 SRT 文件，确认无重复句式
- [ ] 统计"重点有三点"出现次数（应 < 3 次）
- [ ] 朗读书面流畅度测试

---

**提示**：如果想快速测试，可以只生成前 3 页音频，验证效果后再完整生成。
