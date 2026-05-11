#!/usr/bin/env python3
"""
使用优化后的口播稿 v2 重新生成音频
"""
import subprocess
import os
from pathlib import Path

RUN_DIR = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace")
ENGINE_ROOT = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory")
SCRIPT_FILE = RUN_DIR / "decks" / "speaker_script_v2.md"
AUDIO_DIR = RUN_DIR / "video" / "audio" / "mlx_auto_v2"

# 参考音频（工程目录）
REF_AUDIO = ENGINE_ROOT / "assets" / "voices" / "system" / "reference.m4a"
REF_TEXT_FILE = ENGINE_ROOT / "assets" / "voices" / "system" / "reference_transcript.txt"

print("=" * 60)
print("重新生成音频（使用优化口播稿 v2）")
print("=" * 60)

# 解析口播稿
with open(SCRIPT_FILE, 'r', encoding='utf-8') as f:
    content = f.read()

pages = content.split('## ')
narration_map = {}

for page in pages:
    if not page.strip():
        continue
    
    lines = page.split('\n')
    title_line = lines[0]
    
    # 提取页码
    page_num = None
    if '(slide-' in title_line:
        # 格式：01. XXX (slide-01)
        parts = title_line.split('(slide-')
        if len(parts) > 1:
            slide_num = parts[1].rstrip(')')
            try:
                page_num = int(slide_num)
            except:
                continue
    
    if page_num is None:
        continue
    
    # 提取口播内容
    narration_start = False
    narration_lines = []
    
    for line in lines:
        stripped = line.strip()
        # 检查全角或半角冒号
        if stripped.startswith('口播:') or stripped.startswith('口播:'):
            narration_start = True
            continue
        if narration_start:
            if stripped.startswith('备注:') or stripped.startswith('备注:') or stripped.startswith('##'):
                break
            if stripped:
                narration_lines.append(stripped)
    
    narration_text = ' '.join(narration_lines)
    if narration_text:
        narration_map[page_num] = narration_text

print(f"解析到 {len(narration_map)} 页口播内容")

# 加载参考文本
with open(REF_TEXT_FILE, 'r', encoding='utf-8') as f:
    ref_text = f.read().strip()

print(f"参考文本：{ref_text[:50]}...")

# 生成音频
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
success_count = 0

print(f"\n开始生成音频...")

for page_num, text in sorted(narration_map.items()):
    output_file = AUDIO_DIR / f"slide_{page_num:02d}.wav"
    print(f"  [{page_num:2d}] {text[:60]}...", end=" ")
    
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
    
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0 and output_file.exists():
            print("✓")
            success_count += 1
        else:
            print(f"✗ (重试)")
            # 重试一次
            result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
            if result.returncode == 0:
                print("  ✓ (重试成功)")
                success_count += 1
            else:
                print(f"  ✗")
    except subprocess.TimeoutExpired:
        print(f"✗ (超时)")

print(f"\n完成：{success_count}/{len(narration_map)} 段成功")

if success_count == len(narration_map):
    print("\n✅ 音频生成完成！")
else:
    print(f"\n⚠️  有 {len(narration_map) - success_count} 段失败")
