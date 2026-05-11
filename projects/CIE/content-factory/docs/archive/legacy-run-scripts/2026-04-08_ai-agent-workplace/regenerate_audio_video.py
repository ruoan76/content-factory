#!/usr/bin/env python3
"""
重新生成音频 + 合成视频（基于新的 25 页 PPT 图片）
"""
import json
import subprocess
import os
from pathlib import Path

# 配置
RUN_DIR = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace")
SPEAKER_SCRIPT = RUN_DIR / "decks" / "speaker_script.md"
AUDIO_OUTPUT_DIR = RUN_DIR / "video" / "audio" / "mlx_cursor_v4"
PPT_IMAGES_DIR = Path("/Users/tianfch/.cursor/projects/Users-tianfch-openclaw-workspace-projects-CIE-content-factory/assets")
VIDEO_OUTPUT = RUN_DIR / "video" / "final_cursor_v4.mp4"

# TTS 配置
REF_AUDIO = RUN_DIR / "assets" / "voices" / "system" / "reference.m4a"
REF_TEXT_FILE = RUN_DIR / "assets" / "voices" / "system" / "reference_transcript.txt"
TTS_SCRIPT = RUN_DIR.parent.parent / "scripts" / "mlx_qwen3_tts_clone.py"

# 图片文件名映射（和 PPT 生成一致）
IMAGE_FILENAME_MAP = {
    1: "slide_01_cursor.png",
    2: "slide_02_cursor.png",
    3: "slide_03_cursor.png",
    4: "slide_04_copilot_vs_agent.png",
    5: "slide_05_workflow_efficiency.png",
    6: "slide_07_three_nodes.png",
    7: "slide_08_three_scenes.png",
    8: "slide_09_summary.png",
    9: "slide_10_io_ops.png",
    10: "slide_11_ops_workflow.png",
    11: "slide_12_role_shift.png",
    12: "slide_13_internal_service.png",
    13: "slide_14_cross_system.png",
    14: "slide_15_approval_gate.png",
    15: "slide_16_front_desk.png",
    16: "slide_17_governance.png",
    17: "slide_18_hitl.png",
    18: "slide_19_pipeline.png",
    19: "slide_20_identity.png",
    20: "slide_21_failure_modes.png",
    21: "slide_22_role_change.png",
    22: "slide_23_org_chart.png",
    23: "slide_24_roadmap.png",
    24: "slide_25_kpi.png",
    25: "slide_26_action_checklist.png",
}

def parse_speaker_script():
    """解析演讲脚本，提取每页的口播内容"""
    with open(SPEAKER_SCRIPT, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 按页面分割
    pages = content.split('## ')[1:]  # 跳过标题前的部分
    narration_map = {}
    
    for page in pages:
        lines = page.split('\n')
        # 提取页码（从标题行）
        title_line = lines[0]
        match = title_line.split('(')
        if len(match) > 1:
            slide_id = match[1].rstrip(')')
        
        # 提取口播内容
        narration_start = False
        narration_lines = []
        for line in lines:
            if line.strip() == '口播：':
                narration_start = True
                continue
            if narration_start:
                if line.strip().startswith('备注：') or line.strip().startswith('## '):
                    break
                narration_lines.append(line.strip())
        
        narration_text = ' '.join(narration_lines)
        if narration_text:
            # 提取页码数字
            page_num = int(slide_id.split('-')[1])
            narration_map[page_num] = narration_text
    
    return narration_map

def generate_audio_segments(narration_map):
    """使用 TTS 生成每页的音频片段"""
    AUDIO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    print(f"开始生成 {len(narration_map)} 段音频...")
    
    for page_num, text in sorted(narration_map.items()):
        output_file = AUDIO_OUTPUT_DIR / f"slide_{page_num:02d}.wav"
        
        # 调用 TTS 脚本
        cmd = [
            "python3", str(TTS_SCRIPT), "one",
            "--ref-audio", str(REF_AUDIO),
            "--ref-text", open(REF_TEXT_FILE).read().strip(),
            "--text", text,
            "-o", str(output_file),
            "--temperature", "0.45",
            "--repetition-penalty", "1.3",
            "--top-k", "20",
            "--top-p", "0.85"
        ]
        
        print(f"生成第 {page_num} 页音频：{text[:50]}...")
        
        # 激活虚拟环境并运行
        env = os.environ.copy()
        env['PATH'] = f"/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/.venv-mlx-audio/bin:{env['PATH']}"
        
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"  ✗ 失败：{result.stderr}")
        else:
            print(f"  ✓ 完成：{output_file}")

def create_video_from_images_and_audio():
    """使用 FFmpeg 合成视频"""
    print("\n开始合成视频...")
    
    # 1. 创建图片列表文件
    concat_file = RUN_DIR / "video" / "concat_images_cursor_v4.txt"
    audio_files = []
    
    with open(concat_file, 'w') as f:
        for page_num in range(1, 26):
            img_filename = IMAGE_FILENAME_MAP.get(page_num)
            audio_file = AUDIO_OUTPUT_DIR / f"slide_{page_num:02d}.wav"
            
            if img_filename and audio_file.exists():
                img_path = PPT_IMAGES_DIR / img_filename
                audio_files.append(str(audio_file))
                
                # 获取音频时长（使用 ffprobe）
                probe_cmd = [
                    "ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1", str(audio_file)
                ]
                result = subprocess.run(probe_cmd, capture_output=True, text=True)
                duration = float(result.stdout.strip())
                
                f.write(f"file '{img_path}'\n")
                f.write(f"duration {duration}\n")
    
    # 最后一张图片需要单独添加（不写 duration）
    last_img = IMAGE_FILENAME_MAP.get(25)
    if last_img:
        img_path = PPT_IMAGES_DIR / last_img
        f.write(f"file '{img_path}'\n")
    
    print(f"✓ 创建图片列表：{concat_file}")
    
    # 2. 拼接所有音频
    concat_audio = AUDIO_OUTPUT_DIR / "full_narration.wav"
    audio_list_file = AUDIO_OUTPUT_DIR / "audio_list.txt"
    
    with open(audio_list_file, 'w') as f:
        for audio_file in audio_files:
            f.write(f"file '{audio_file}'\n")
    
    # 使用 ffmpeg 拼接音频
    concat_cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(audio_list_file),
        "-c", "pcm_s16le", str(concat_audio)
    ]
    subprocess.run(concat_cmd, capture_output=True)
    print(f"✓ 拼接音频：{concat_audio}")
    
    # 3. 合成视频（图片 + 音频）
    video_cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-i", str(concat_audio),
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
        "-shortest",
        str(VIDEO_OUTPUT)
    ]
    
    print("正在合成视频...")
    result = subprocess.run(video_cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"\n✅ 视频合成完成！")
        print(f"📁 位置：{VIDEO_OUTPUT}")
        
        # 显示文件大小
        size_mb = VIDEO_OUTPUT.stat().st_size / 1024 / 1024
        print(f"📊 大小：{size_mb:.1f} MB")
    else:
        print(f"\n✗ 视频合成失败：{result.stderr}")

def main():
    print("=" * 60)
    print("重新生成音频 + 合成视频")
    print("=" * 60)
    
    # 1. 解析演讲脚本
    print("\n1. 解析演讲脚本...")
    narration_map = parse_speaker_script()
    print(f"   找到 {len(narration_map)} 页口播内容")
    
    # 2. 生成音频片段
    print("\n2. 生成音频片段...")
    generate_audio_segments(narration_map)
    
    # 3. 合成视频
    print("\n3. 合成视频...")
    create_video_from_images_and_audio()
    
    print("\n" + "=" * 60)
    print("完成！")
    print("=" * 60)

if __name__ == "__main__":
    main()
