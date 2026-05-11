#!/usr/bin/env python3
"""
简单直接的音频生成脚本（最终版）
"""
import subprocess
import os
import re
from pathlib import Path

RUN_DIR = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace")
ENGINE_ROOT = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory")
SCRIPT_FILE = RUN_DIR / "decks" / "speaker_script_v2.md"
AUDIO_DIR = RUN_DIR / "video" / "audio" / "mlx_auto_v2"
REF_AUDIO = ENGINE_ROOT / "assets" / "voices" / "system" / "reference.m4a"
REF_TEXT_FILE = ENGINE_ROOT / "assets" / "voices" / "system" / "reference_transcript.txt"

print("=" * 60)
print("重新生成音频（使用优化口播稿 v2）")
print("=" * 60)

# 读取文件并标准化换行符
with open(SCRIPT_FILE, 'r', encoding='utf-8') as f:
    content = f.read()
content = content.replace('\r\n', '\n').replace('\n', ' ')

# 用正则表达式提取口播内容
pattern = r'##.*?\(slide-(\d+)\).*?口播：(.*?)备注：'
matches = re.findall(pattern, content, re.DOTALL)

print(f"解析到 {len(matches)} 页口播内容")

# 加载参考文本
with open(REF_TEXT_FILE, 'r', encoding='utf-8') as f:
    ref_text = f.read().strip()

print(f"参考文本：{ref_text[:50]}...")

# 生成音频
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
success_count = 0

# 确定 Python 可执行文件
venv_bin = ENGINE_ROOT / ".venv-mlx-audio" / "bin"
if venv_bin.exists():
    python_exe = str(venv_bin / "python3")
    print(f"使用虚拟环境 Python: {python_exe}")
else:
    python_exe = "python3"
    print("使用系统 Python")

print(f"\n开始生成音频...")

for match in matches:
    page_num = int(match[0])
    narration_text = match[1].strip()
    
    # 清理文本
    narration_text = ' '.join(narration_text.split())
    
    if not narration_text:
        continue
    
    output_file = AUDIO_DIR / f"slide_{page_num:02d}.wav"
    print(f"  [{page_num:2d}] {narration_text[:50]}...", end=" ")
    
    cmd = [
        python_exe, str(ENGINE_ROOT / "scripts" / "mlx_qwen3_tts_clone.py"),
        "--temperature", "0.45",
        "--repetition-penalty", "1.3",
        "--top-k", "20",
        "--top-p", "0.85",
        "one",
        "--ref-audio", str(REF_AUDIO),
        "--ref-text", ref_text,
        "--text", narration_text,
        "-o", str(output_file),
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0 and output_file.exists():
            print("✓")
            success_count += 1
        else:
            print(f"✗")
            if result.returncode != 0:
                print(f"    错误：{result.stderr[:100]}")
    except subprocess.TimeoutExpired:
        print(f"✗ (超时)")

print(f"\n完成：{success_count}/{len(matches)} 段成功")

if success_count == len(matches):
    print("\n✅ 音频生成完成！")
else:
    print(f"\n⚠️  有 {len(matches) - success_count} 段失败")
