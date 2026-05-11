#!/usr/bin/env python3
"""
从新的 PPT 图片 + 现有音频文件合成视频
"""
import subprocess
import json
from pathlib import Path

# 配置
RUN_DIR = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace")
PPT_IMAGES_DIR = Path("/Users/tianfch/.cursor/projects/Users-tianfch-openclaw-workspace-projects-CIE-content-factory/assets")
EXISTING_AUDIO = RUN_DIR / "video" / "audio" / "base17b_v3" / "final_audio_base17b_v3.wav"
VIDEO_OUTPUT = RUN_DIR / "video" / "final_cursor_v4.mp4"
CONCAT_FILE = RUN_DIR / "video" / "concat_images_cursor_v4.txt"

# 图片文件名映射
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

def get_audio_duration(audio_file):
    """获取音频文件时长（秒）"""
    probe_cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio_file)
    ]
    result = subprocess.run(probe_cmd, capture_output=True, text=True)
    return float(result.stdout.strip())

def create_video():
    """创建视频"""
    print(" 开始从 PPT 图片合成视频...")
    
    # 检查现有音频文件
    if not EXISTING_AUDIO.exists():
        print(f"⚠️  现有音频文件不存在：{EXISTING_AUDIO}")
        print("将只创建图片序列，稍后需要手动添加音频")
        
        # 仅创建图片列表
        with open(CONCAT_FILE, 'w') as f:
            for page_num in range(1, 26):
                img_filename = IMAGE_FILENAME_MAP.get(page_num)
                if img_filename:
                    img_path = PPT_IMAGES_DIR / img_filename
                    if img_path.exists():
                        # 默认每页 5 秒
                        f.write(f"file '{img_path}'\n")
                        f.write(f"duration 5\n")
                        print(f"  ✓ 添加第 {page_num} 页：{img_filename}")
                    else:
                        print(f"  ✗ 图片不存在：{img_filename}")
                else:
                    print(f"  ✗ 无映射：页码 {page_num}")
        
        print(f"\n✅ 图片列表创建完成：{CONCAT_FILE}")
        return
    
    # 有音频文件，计算每页时长并创建视频
    print(f"📊 使用现有音频：{EXISTING_AUDIO.name}")
    total_duration = get_audio_duration(EXISTING_AUDIO)
    avg_duration = total_duration / 25  # 25 页
    
    print(f"   总时长：{total_duration:.1f}秒")
    print(f"   平均每页：{avg_duration:.2f}秒")
    
    # 创建图片列表文件
    with open(CONCAT_FILE, 'w') as f:
        for page_num in range(1, 26):
            img_filename = IMAGE_FILENAME_MAP.get(page_num)
            if img_filename:
                img_path = PPT_IMAGES_DIR / img_filename
                if img_path.exists():
                    f.write(f"file '{img_path}'\n")
                    f.write(f"duration {avg_duration}\n")
                    print(f"  ✓ 添加第 {page_num} 页：{img_filename} ({avg_duration:.1f}秒)")
                else:
                    print(f"  ✗ 图片不存在：{img_filename}")
        
        # 最后一张图片
        last_img = IMAGE_FILENAME_MAP.get(25)
        if last_img:
            img_path = PPT_IMAGES_DIR / last_img
            f.write(f"file '{img_path}'\n")
    
    print(f"\n📝 图片列表：{CONCAT_FILE}")
    
    # 合成视频
    print("\n🎥 正在合成视频...")
    video_cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(CONCAT_FILE),
        "-i", str(EXISTING_AUDIO),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
        "-shortest",
        str(VIDEO_OUTPUT)
    ]
    
    result = subprocess.run(video_cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"\n✅ 视频合成完成！")
        print(f"📁 位置：{VIDEO_OUTPUT}")
        size_mb = VIDEO_OUTPUT.stat().st_size / 1024 / 1024
        print(f"📊 大小：{size_mb:.1f} MB")
        duration = get_audio_duration(EXISTING_AUDIO)
        print(f"⏱️  时长：{duration:.1f}秒")
    else:
        print(f"\n❌ 视频合成失败！")
        print(f"错误：{result.stderr}")

if __name__ == "__main__":
    create_video()
