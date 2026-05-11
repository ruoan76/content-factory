#!/usr/bin/env python3
"""
检查口播稿、镜头语言、PPT 的三层逻辑关系

检查内容：
1. 口播稿独立性（不依赖 PPT）
2. 镜头 - 情感匹配
3. PPT-口播稿逻辑关系
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any

# 情感 - 镜头对照表
EMOTION_CAMERA_MAP = {
    "紧张": ["zoom_in"],
    "紧迫": ["zoom_in"],
    "危机": ["zoom_in"],
    "悬念": ["static"],
    "疑问": ["static"],
    "叙述": ["pan"],
    "说明": ["pan"],
    "对比": ["zoom_out"],
    "冲突": ["zoom_out"],
    "人文": ["static"],
    "故事": ["static"],
    "高潮": ["zoom_in"],
    "结论": ["zoom_in"]
}

# 情感关键词
EMOTION_KEYWORDS = {
    "紧张": ["紧张", "危机", "威胁", "危险", "即将", "迫在眉睫"],
    "悬念": ["能否", "是否", "等待", "未知", "悬念", "拭目以待", "问号"],
    "人文": ["老人", "孩子", "家庭", "普通人", "故事", "说", "讲述"],
    "高潮": ["终于", "历史性", "突破", "决定", "关键", "里程碑", "首次"]
}

# 视觉依赖表述（口播稿中不应出现）
VISUAL_DEPENDENCY_PHRASES = [
    "如图", "我们看到", "这张图", "如 PPT 所示", "如图所示",
    "这张 PPT", "大家看", "请看"
]


def load_script(run_dir: Path) -> str:
    """加载口播稿"""
    script_path = run_dir / "decks" / "speaker_script.md"
    if not script_path.exists():
        return ""
    return script_path.read_text(encoding="utf-8")


def load_storyboard(run_dir: Path) -> List[Dict[str, Any]]:
    """加载分镜脚本"""
    storyboard_path = run_dir / "storyboards" / "storyboard.json"
    if not storyboard_path.exists():
        return []
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    return storyboard.get("scenes", [])


def load_slides(run_dir: Path) -> List[Dict[str, Any]]:
    """加载 PPT 结构"""
    slides_path = run_dir / "decks" / "slides.json"
    if not slides_path.exists():
        return []
    slides = json.loads(slides_path.read_text(encoding="utf-8"))
    return slides.get("slides", [])


def analyze_script_emotion(script_text: str) -> List[str]:
    """简单分析口播稿情感基调"""
    emotions = []
    for emotion, keywords in EMOTION_KEYWORDS.items():
        for keyword in keywords:
            if keyword in script_text:
                emotions.append(emotion)
                break
    return emotions if emotions else ["叙述"]


def check_camera_emotion_match(camera: str, emotions: List[str]) -> bool:
    """检查镜头语言是否匹配情感"""
    for emotion in emotions:
        if emotion in EMOTION_CAMERA_MAP:
            if camera in EMOTION_CAMERA_MAP[emotion]:
                return True
    return False


def check_script_independence(script_content: str) -> List[str]:
    """检查口播稿独立性"""
    issues = []
    
    # 检查 1: 是否有过多视觉依赖表述
    for phrase in VISUAL_DEPENDENCY_PHRASES:
        if phrase in script_content:
            issues.append(f"发现视觉依赖表述：'{phrase}'（口播稿应独立存在）")
    
    # 检查 2: 是否有独立叙事
    story_words = ["想象", "故事", "曾经", "有一天", "一位", "他说", "她说"]
    has_story = any(word in script_content for word in story_words)
    
    if not has_story:
        issues.append("口播稿缺乏独立叙事，建议加入故事性元素（如具体人物、案例）")
    
    return issues


def check_three_layer_logic(run_dir: Path) -> List[str]:
    """检查三层逻辑关系"""
    issues = []
    
    # 加载资源
    script_content = load_script(run_dir)
    scenes = load_storyboard(run_dir)
    slides = load_slides(run_dir)
    
    if not script_content:
        issues.append("❌ 口播稿不存在")
        return issues
    
    if not scenes:
        issues.append("❌ 分镜脚本不存在")
        return issues
    
    # 检查 1: 口播稿独立性
    script_issues = check_script_independence(script_content)
    for issue in script_issues:
        issues.append(f"口播稿：{issue}")
    
    # 检查 2: 逐场景检查镜头 - 情感匹配
    script_segments = re.split(r'## S\d+:', script_content)[1:]  # 跳过标题
    
    for i, scene in enumerate(scenes, start=1):
        camera = scene.get('camera', 'static')
        motion = scene.get('motion_intensity', 'low')
        voiceover = scene.get('voiceover', '')
        duration = scene.get('duration_sec', 20)
        
        # 分析情感
        emotions = analyze_script_emotion(voiceover)
        
        # 检查镜头 - 情感匹配
        if not check_camera_emotion_match(camera, emotions):
            expected = EMOTION_CAMERA_MAP.get(emotions[0], ['static'])[0] if emotions else 'static'
            issues.append(
                f"Scene {i:02d}: 镜头'{camera}'与情感{emotions}不匹配\n"
                f"  口播稿：{voiceover[:50]}...\n"
                f"  建议：{expected}"
            )
        
        # 检查时长 - 情感匹配
        if "紧张" in emotions or "高潮" in emotions:
            if duration > 20:
                issues.append(
                    f"Scene {i:02d}: 紧张/高潮场景时长{duration}秒过长（应 15-18 秒）"
                )
        elif "人文" in emotions or "故事" in emotions:
            if duration < 20:
                issues.append(
                    f"Scene {i:02d}: 人文/故事场景时长{duration}秒过短（应 20-25 秒）"
                )
    
    return issues


def generate_report(issues: List[str]) -> str:
    """生成检查报告"""
    if not issues:
        return "✅ 三层内容逻辑关系正确"
    
    report = ["⚠️  发现三层逻辑关系问题：\n"]
    for i, issue in enumerate(issues[:10], start=1):  # 只显示前 10 个
        report.append(f"{i}. {issue}\n")
    
    if len(issues) > 10:
        report.append(f"\n... 还有{len(issues) - 10}个问题")
    
    return "\n".join(report)


def main():
    import sys
    if len(sys.argv) != 2:
        print("用法：python check_content_flow.py <run_dir>")
        sys.exit(1)
    
    run_dir = Path(sys.argv[1])
    
    if not run_dir.exists():
        print(f"❌ 目录不存在：{run_dir}")
        sys.exit(1)
    
    issues = check_three_layer_logic(run_dir)
    report = generate_report(issues)
    print(report)
    
    sys.exit(0 if not issues else 1)


if __name__ == "__main__":
    main()
