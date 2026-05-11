#!/bin/bash
# 自动生成音频和视频脚本（符合最新自动化模式）

set -e

RUN_DIR="/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace"
ENGINE_ROOT="/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory"
SCRIPT_DIR="$RUN_DIR/scripts"
AUDIO_DIR="$RUN_DIR/video/audio/mlx_auto"
VIDEO_DIR="$RUN_DIR/video"

echo "=========================================="
echo "自动生成音频和视频"
echo "=========================================="
echo "Run: $(basename $RUN_DIR)"
echo ""

# 1. 解析口播稿，提取每页内容
echo "1. 解析口播稿..."
SPEAKER_SCRIPT="$RUN_DIR/decks/speaker_script_v2.md"

if [ ! -f "$SPEAKER_SCRIPT" ]; then
    echo "❌ 口播稿不存在：$SPEAKER_SCRIPT"
    exit 1
fi

# 2. 创建音频输出目录
echo "2. 创建音频输出目录..."
mkdir -p "$AUDIO_DIR"

# 3. 逐页生成音频
echo "3. 批量生成音频..."
source "$ENGINE_ROOT/.venv-mlx-audio/bin/activate"

python3 << 'PYTHON_SCRIPT'
import re
from pathlib import Path
import subprocess
import os

RUN_DIR = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace")
ENGINE_ROOT = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory")
SCRIPT_FILE = RUN_DIR / "decks" / "speaker_script_v2.md"
AUDIO_DIR = RUN_DIR / "video" / "audio" / "mlx_auto"
REF_AUDIO = RUN_DIR / "assets" / "voices" / "system" / "reference.m4a"
REF_TEXT_FILE = RUN_DIR / "assets" / "voices" / "system" / "reference_transcript.txt"

# 解析口播稿
with open(SCRIPT_FILE, 'r', encoding='utf-8') as f:
    content = f.read()

pages = content.split('## ')[1:]
narration_map = {}

for page in pages:
    lines = page.split('\n')
    title_line = lines[0]
    
    if '(' in title_line:
        slide_id = title_line.split('(')[1].rstrip(')')
        page_num = int(slide_id.split('-')[1])
    
    narration_start = False
    narration_lines = []
    
    for line in lines:
        if line.strip() == '口播:':
            narration_start = True
            continue
        if narration_start:
            if line.strip().startswith('备注:') or line.strip().startswith('## '):
                break
            narration_lines.append(line.strip())
    
    narration_text = ' '.join(narration_lines)
    if narration_text:
        narration_map[page_num] = narration_text

# 加载参考文本
with open(REF_TEXT_FILE, 'r', encoding='utf-8') as f:
    ref_text = f.read().strip()

# 生成音频
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
success_count = 0

for page_num, text in sorted(narration_map.items()):
    output_file = AUDIO_DIR / f"slide_{page_num:02d}.wav"
    print(f"生成第 {page_num} 页...", end=" ")
    
    cmd = [
        "python3", str(ENGINE_ROOT / "scripts" / "mlx_qwen3_tts_clone.py"), "one",
        "--ref-audio", str(REF_AUDIO),
        "--ref-text", ref_text,
        "--text", text,
        "-o", str(output_file),
        "--temperature", "0.45",
        "--repetition-penalty", "1.3",
        "--top-k", "20",
        "--top-p", "0.85"
    ]
    
    env = os.environ.copy()
    venv_bin = ENGINE_ROOT / ".venv-mlx-audio" / "bin"
    if venv_bin.exists():
        env['PATH'] = f"{venv_bin}:{env['PATH']}"
    
    result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
    
    if result.returncode == 0 and output_file.exists():
        print("✓")
        success_count += 1
    else:
        print(f"✗ (重试 1 次)")
        # 重试一次
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            print("  ✓ (重试成功)")
            success_count += 1
        else:
            print(f"  ✗ (重试失败)")

print(f"\n完成：{success_count}/{len(narration_map)} 段成功")
PYTHON_SCRIPT

# 4. 拼接音频
echo ""
echo "4. 拼接音频..."
cd "$AUDIO_DIR"

# 创建文件列表
ls slide_*.wav | sort > audio_list.txt

# 拼接
ffmpeg -y -f concat -safe 0 -i audio_list.txt -c pcm_s16le full_narration.wav

echo "✓ 音频拼接完成：$AUDIO_DIR/full_narration.wav"

# 5. 合成视频
echo ""
echo "5. 合成视频..."

# 查找最新的 PPT
PPT_FILE=$(ls -t "$RUN_DIR/decks"/deck_*.pptx 2>/dev/null | head -1)
if [ -z "$PPT_FILE" ]; then
    PPT_FILE="$RUN_DIR/decks/deck.pptx"
fi

echo "使用 PPT: $(basename $PPT_FILE)"

# 获取音频时长
DURATION=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$AUDIO_DIR/full_narration.wav")
echo "音频时长：${DURATION}秒"

# 生成输出文件名
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTPUT_FILE="$VIDEO_DIR/final_auto_${TIMESTAMP}.mp4"

# 合成视频
ffmpeg -y \
    -i "$PPT_FILE" \
    -i "$AUDIO_DIR/full_narration.wav" \
    -c:v libx264 -preset medium -crf 20 \
    -c:a aac -b:a 192k \
    -pix_fmt yuv420p \
    -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" \
    -t "$DURATION" \
    -shortest \
    "$OUTPUT_FILE"

echo ""
echo "=========================================="
echo "✅ 完成！"
echo "=========================================="
echo "视频：$OUTPUT_FILE"
echo ""

# 显示文件大小
FILE_SIZE=$(ls -lh "$OUTPUT_FILE" | awk '{print $5}')
echo "文件大小：$FILE_SIZE"
echo "视频时长：约 ${DURATION}秒"
