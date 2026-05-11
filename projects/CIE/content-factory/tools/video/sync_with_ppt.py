#!/usr/bin/env python3
"""
从 PPT+ 音频合成视频工具（自动化版本）

设计原则:
- 零硬编码：所有配置自动检测
- 零人工干预：支持全自动模式
- 可嵌入 Skill：提供 Skill 调用接口
- 智能处理：自动计算时长、分辨率

用法:
  # 全自动模式
  CONTENT_FACTORY_RUN_ID=2026-04-08_ai-agent-workplace \\
    python tools/video/sync_with_ppt.py
  
  # Skill 调用
  from tools.video.sync_with_ppt import sync_video_skill
  result = sync_video_skill(run_dir)
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ENGINE_ROOT = Path(__file__).parent.parent.parent


def auto_detect_run_id() -> str:
    """自动检测最新 run"""
    runs_dir = ENGINE_ROOT / "runs"
    if not runs_dir.exists():
        return None
    
    runs = sorted(
        [d for d in runs_dir.iterdir() if d.is_dir() and not d.name.startswith('.')],
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )
    
    return runs[0].name if runs else None


def find_ppt_file(run_dir: Path) -> Path:
    """智能查找 PPT 文件"""
    decks_dir = run_dir / "decks"
    
    # 优先级：最新的 deck_*.pptx
    ppt_files = sorted(
        decks_dir.glob("deck_*.pptx"),
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )
    
    if ppt_files:
        return ppt_files[0]
    
    # 回退到 deck.pptx
    default_ppt = decks_dir / "deck.pptx"
    if default_ppt.exists():
        return default_ppt
    
    raise FileNotFoundError("无法找到 PPT 文件")


def find_audio_dir(run_dir: Path) -> Path:
    """智能查找音频目录"""
    # 优先级 1: 新生成的音频
    audio_dirs = [
        run_dir / "video" / "audio" / "mlx_auto",
        run_dir / "video" / "audio" / "mlx_cursor_v4",
        run_dir / "video" / "audio" / "mlx_segments",
    ]
    
    for audio_dir in audio_dirs:
        if audio_dir.exists():
            wav_files = list(audio_dir.glob("*.wav"))
            if wav_files:
                return audio_dir
    
    # 优先级 2: 现有音频
    existing_dirs = [
        run_dir / "video" / "audio" / "base17b_v3",
        run_dir / "video" / "audio" / "customvoice_v3",
    ]
    
    for audio_dir in existing_dirs:
        if audio_dir.exists():
            final_audio = audio_dir / "final_audio_*.wav"
            matches = list(audio_dir.glob("final_audio_*.wav"))
            if matches:
                return audio_dir
    
    raise FileNotFoundError("无法找到音频文件")


def get_audio_duration(audio_file: Path) -> float:
    """获取音频时长（秒）"""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_file)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    return float(result.stdout.strip())


def concat_audio(audio_dir: Path, output_file: Path) -> bool:
    """拼接音频文件"""
    audio_files = sorted(audio_dir.glob("slide_*.wav"))
    
    if not audio_files:
        # 尝试查找最终音频
        final_audio = list(audio_dir.glob("final_audio_*.wav"))
        if final_audio:
            import shutil
            shutil.copy(final_audio[0], output_file)
            return True
        return False
    
    # 创建文件列表
    list_file = audio_dir / "audio_list.txt"
    with open(list_file, 'w') as f:
        for audio_file in audio_files:
            f.write(f"file '{audio_file}'\n")
    
    # 拼接
    cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(list_file),
        "-c", "pcm_s16le", str(output_file)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def sync_video_skill(run_dir: Path, config: dict = None) -> dict:
    """
    Skill 调用接口
    
    Returns:
        {
            "success": bool,
            "output_file": str,
            "duration_sec": float,
            "resolution": str,
            "file_size_mb": float
        }
    """
    result = {
        "success": False,
        "output_file": None,
        "duration_sec": 0.0,
        "resolution": "1920x1080",
        "file_size_mb": 0.0
    }
    
    try:
        # 查找 PPT
        ppt_file = find_ppt_file(run_dir)
        print(f"找到 PPT: {ppt_file.name}")
        
        # 查找音频
        audio_dir = find_audio_dir(run_dir)
        print(f"找到音频目录：{audio_dir.name}")
        
        # 拼接音频
        full_audio = audio_dir / "full_narration.wav"
        if not concat_audio(audio_dir, full_audio):
            result["failed_reason"] = "音频拼接失败"
            return result
        
        print(f"拼接音频：{full_audio.name}")
        
        # 获取音频时长
        duration = get_audio_duration(full_audio)
        result["duration_sec"] = duration
        print(f"音频时长：{duration:.1f}秒")
        
        # 创建输出目录
        video_dir = run_dir / "video"
        video_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成输出文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = video_dir / f"final_auto_{timestamp}.mp4"
        
        # 合成视频
        print(f"\n开始合成视频...")
        cmd = [
            "ffmpeg", "-y",
            "-i", str(ppt_file),
            "-i", str(full_audio),
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
            "-t", str(duration),
            "-shortest",
            str(output_file)
        ]
        
        result_proc = subprocess.run(cmd, capture_output=True, text=True)
        
        if result_proc.returncode != 0:
            result["failed_reason"] = f"FFmpeg 失败：{result_proc.stderr[:200]}"
            return result
        
        # 获取文件信息
        file_size_mb = output_file.stat().st_size / 1024 / 1024
        result["output_file"] = str(output_file)
        result["file_size_mb"] = file_size_mb
        result["success"] = True
        
        print(f"\n✅ 视频合成完成！")
        print(f"  输出：{output_file.name}")
        print(f"  大小：{file_size_mb:.1f} MB")
        print(f"  时长：{duration:.1f}秒")
        
        # 写入状态文件
        status_file = run_dir / "qc" / "video_sync_status.json"
        status_file.parent.mkdir(parents=True, exist_ok=True)
        with open(status_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        return result
        
    except Exception as e:
        result["failed_reason"] = f"异常：{str(e)}"
        return result


def main():
    parser = argparse.ArgumentParser(
        description='从 PPT+ 音频合成视频工具（自动化版本）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 全自动模式
  CONTENT_FACTORY_RUN_ID=2026-04-08_ai-agent-workplace \\
    python tools/video/sync_with_ppt.py
  
  # 手动指定 run
  python tools/video/sync_with_ppt.py --run-id 2026-04-08_ai-agent-workplace
  
  # Skill 模式
  python tools/video/sync_with_ppt.py --skill-mode
        """
    )
    
    parser.add_argument(
        '--run-id',
        default=None,
        help='Run ID（默认从环境变量或自动检测）'
    )
    
    parser.add_argument(
        '--skill-mode',
        action='store_true',
        help='Skill 模式：输出 JSON 结果'
    )
    
    args = parser.parse_args()
    
    if args.skill_mode:
        run_id = args.run_id or os.environ.get('CONTENT_FACTORY_RUN_ID') or auto_detect_run_id()
        run_dir = ENGINE_ROOT / "runs" / run_id
        
        result = sync_video_skill(run_dir)
        print(json.dumps(result, ensure_ascii=False))
        
        sys.exit(0 if result['success'] else 1)
    else:
        run_id = args.run_id or os.environ.get('CONTENT_FACTORY_RUN_ID') or auto_detect_run_id()
        
        if not run_id:
            print("❌ 无法确定 Run ID")
            sys.exit(1)
        
        run_dir = ENGINE_ROOT / "runs" / run_id
        
        if not run_dir.exists():
            print(f"❌ Run 目录不存在：{run_dir}")
            sys.exit(1)
        
        result = sync_video_skill(run_dir)
        
        if not result['success']:
            print(f"\n❌ 失败：{result.get('failed_reason', '未知错误')}")
            sys.exit(1)


if __name__ == "__main__":
    from datetime import datetime
    main()
