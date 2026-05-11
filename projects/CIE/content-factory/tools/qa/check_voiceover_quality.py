#!/usr/bin/env python3
"""
口播稿质量检查工具

检查内容：
1. 情感化：是否有疑问句、感叹句、情感词汇
2. 故事化：是否有具体案例、用户故事、场景描述
3. 金句：是否有对比型、洞察型、行动型金句
4. 数据解释：复杂数据是否有解释
5. 记忆点：是否有类比、比喻、数字记忆点
"""

import json
import re
from pathlib import Path
from typing import Any


def load_storyboard(storyboard_path: Path) -> list[dict]:
    """Load storyboard.json"""
    if not storyboard_path.exists():
        raise FileNotFoundError(f"Missing {storyboard_path}")
    
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    return storyboard.get("scenes", [])


def check_emotional_content(voiceover: str) -> dict:
    """Check emotional content in voiceover."""
    result = {
        "has_question": False,
        "has_exclamation": False,
        "has_emotional_words": False,
        "score": 0
    }
    
    # Check for questions
    if any(p in voiceover for p in ["？", "?", "在哪里", "为什么", "是什么", "如何", "吗"]):
        result["has_question"] = True
        result["score"] += 1
    
    # Check for exclamations
    if any(p in voiceover for p in ["！", "!", "太", "巨大", "前所未有", "巨大"]):
        result["has_exclamation"] = True
        result["score"] += 1
    
    # Check for emotional words
    emotional_words = ["兴奋", "激动", "挑战", "机遇", "重要", "关键", "巨大", "前所未有"]
    if any(word in voiceover for word in emotional_words):
        result["has_emotional_words"] = True
        result["score"] += 1
    
    return result


def check_storytelling(voiceover: str) -> dict:
    """Check storytelling elements in voiceover."""
    result = {
        "has_case_study": False,
        "has_user_story": False,
        "has_scene_description": False,
        "score": 0
    }
    
    # Check for case studies
    if any(p in voiceover for p in ["比如", "例如", "某公司", "某产品", "案例"]):
        result["has_case_study"] = True
        result["score"] += 1
    
    # Check for user stories
    if any(p in voiceover for p in ["一位", "有人", "用户", "创作者", "分享"]):
        result["has_user_story"] = True
        result["score"] += 1
    
    # Check for scene descriptions
    if any(p in voiceover for p in ["想象", "场景", "描述", "就像"]):
        result["has_scene_description"] = True
        result["score"] += 1
    
    return result


def check_golden_sentences(voiceover: str) -> dict:
    """Check for memorable golden sentences."""
    result = {
        "has_contrast": False,
        "has_insight": False,
        "has_action": False,
        "score": 0
    }
    
    # Check for contrast sentences
    if any(p in voiceover for p in ["不是...而是", "从...到...", "不在于...而在于"]):
        result["has_contrast"] = True
        result["score"] += 1
    
    # Check for insight sentences
    if any(p in voiceover for p in ["真正的", "本质上", "实际上", "关键在于"]):
        result["has_insight"] = True
        result["score"] += 1
    
    # Check for action sentences
    if any(p in voiceover for p in ["现在就开始", "不要等", "要", "立即"]):
        result["has_action"] = True
        result["score"] += 1
    
    return result


def check_data_explanation(voiceover: str) -> dict:
    """Check if complex data is explained."""
    result = {
        "has_data": False,
        "has_explanation": False,
        "score": 0
    }
    
    # Check for data (numbers with %)
    if re.search(r'\d+\.?\d*%', voiceover) or re.search(r'\d+ (亿 | 万|千)', voiceover):
        result["has_data"] = True
        result["score"] += 1
        
        # Check if data is explained
        if any(p in voiceover for p in ["意味着", "这意味着", "相当于", "即", "也就是"]):
            result["has_explanation"] = True
            result["score"] += 1
    
    return result


def check_memory_points(voiceover: str) -> dict:
    """Check for memorable points."""
    result = {
        "has_analogy": False,
        "has_metaphor": False,
        "has_numbered_points": False,
        "score": 0
    }
    
    # Check for analogies
    if any(p in voiceover for p in ["就像", "如同", "好比", "类似于"]):
        result["has_analogy"] = True
        result["score"] += 1
    
    # Check for metaphors
    if any(p in voiceover for p in ["时刻", "革命", "颠覆", "里程碑", "转折点"]):
        result["has_metaphor"] = True
        result["score"] += 1
    
    # Check for numbered points
    if re.search(r'[0-9一二三四五] 个 [关键要点点步骤方面]', voiceover):
        result["has_numbered_points"] = True
        result["score"] += 1
    
    return result


def check_voiceover_quality(scenes: list[dict]) -> dict:
    """Check overall voiceover quality."""
    total_scenes = len(scenes)
    
    emotional_scores = []
    storytelling_scores = []
    golden_scores = []
    data_scores = []
    memory_scores = []
    
    weak_scenes = []
    
    for i, scene in enumerate(scenes, start=1):
        voiceover = scene.get("voiceover", "")
        
        emotional = check_emotional_content(voiceover)
        storytelling = check_storytelling(voiceover)
        golden = check_golden_sentences(voiceover)
        data = check_data_explanation(voiceover)
        memory = check_memory_points(voiceover)
        
        emotional_scores.append(emotional["score"])
        storytelling_scores.append(storytelling["score"])
        golden_scores.append(golden["score"])
        data_scores.append(data["score"])
        memory_scores.append(memory["score"])
        
        # Track weak scenes (score = 0)
        total_score = (emotional["score"] + storytelling["score"] + 
                      golden["score"] + data["score"] + memory["score"])
        if total_score == 0:
            weak_scenes.append({
                "scene_id": i,
                "title": scene.get("slide_ref", f"Scene {i}"),
                "voiceover": voiceover[:50] + "..."
            })
    
    # Calculate overall scores
    results = {
        "total_scenes": total_scenes,
        "emotional": {
            "average_score": sum(emotional_scores) / len(emotional_scores),
            "scenes_with_emotion": sum(1 for s in emotional_scores if s > 0),
            "target": "每 3 页至少 1 次（新标准）"
        },
        "storytelling": {
            "average_score": sum(storytelling_scores) / len(storytelling_scores),
            "scenes_with_story": sum(1 for s in storytelling_scores if s > 0),
            "target": "每 5 页至少 1 个案例（新标准）"
        },
        "golden_sentences": {
            "average_score": sum(golden_scores) / len(golden_scores),
            "scenes_with_golden": sum(1 for s in golden_scores if s > 0),
            "target": "至少 3 个金句贯穿全文（新标准）"
        },
        "data_explanation": {
            "average_score": sum(data_scores) / len(data_scores),
            "scenes_with_data": sum(1 for s in data_scores if s > 0),
            "target": "有数据就要解释（新标准）"
        },
        "memory_points": {
            "average_score": sum(memory_scores) / len(memory_scores),
            "scenes_with_memory": sum(1 for s in memory_scores if s > 0),
            "target": "每页至少 1 个记忆点（新标准）"
        },
        "weak_scenes": weak_scenes,
        "overall_quality": "优秀" if len(weak_scenes) == 0 else "需改进",
        "quality_standard": "LLM 提示词优化版（方案 1）"
    }
    
    return results


def print_quality_report(results: dict):
    """Print quality report."""
    print("\n" + "="*60)
    print("口播稿质量检查报告")
    print("="*60)
    
    print(f"\n总场景数：{results['total_scenes']}")
    print(f"薄弱场景：{len(results['weak_scenes'])}")
    print(f"整体质量：{results['overall_quality']}")
    
    print("\n--- 详细评分 ---")
    print(f"情感化：{results['emotional']['scenes_with_emotion']}/{results['total_scenes']} "
          f"({results['emotional']['target']})")
    print(f"故事化：{results['storytelling']['scenes_with_story']}/{results['total_scenes']} "
          f"({results['storytelling']['target']})")
    print(f"金句：{results['golden_sentences']['scenes_with_golden']}/{results['total_scenes']} "
          f"({results['golden_sentences']['target']})")
    print(f"数据解释：{results['data_explanation']['scenes_with_data']}/{results['total_scenes']} "
          f"({results['data_explanation']['target']})")
    print(f"记忆点：{results['memory_points']['scenes_with_memory']}/{results['total_scenes']} "
          f"({results['memory_points']['target']})")
    
    if results['weak_scenes']:
        print("\n--- 薄弱场景（需改进）---")
        for scene in results['weak_scenes'][:10]:  # Show first 10
            print(f"  Scene {scene['scene_id']}: {scene['title']}")
            print(f"    口播：{scene['voiceover']}")
    
    print("\n" + "="*60)
    print("改进建议:")
    print("1. 在薄弱场景中添加情感词汇、疑问句、感叹句")
    print("2. 添加具体案例、用户故事、场景描述")
    print("3. 创作金句：对比型、洞察型、行动型")
    print("4. 对复杂数据进行解释（'这意味着...'）")
    print("5. 添加记忆点：类比、比喻、数字记忆点")
    print("")
    print("已应用新标准：LLM 提示词优化版（方案 1）")
    print("请参考 skills/video.script/SKILL.md 中的提示词模板")
    print("="*60)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="口播稿质量检查工具")
    parser.add_argument("--run-dir", required=True, help="Run directory")
    args = parser.parse_args()
    
    run_dir = Path(args.run_dir)
    storyboard_path = run_dir / "storyboards" / "storyboard.json"
    
    if not storyboard_path.exists():
        print(f"❌ 文件不存在：{storyboard_path}")
        return 1
    
    scenes = load_storyboard(storyboard_path)
    results = check_voiceover_quality(scenes)
    print_quality_report(results)
    
    # Return 1 if quality needs improvement
    return 0 if results["overall_quality"] == "优秀" else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
