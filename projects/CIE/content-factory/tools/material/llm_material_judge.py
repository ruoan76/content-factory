#!/usr/bin/env python3
"""
模型驱动的素材评判工具

核心理念：
- 用大模型理解语义，而非关键词匹配
- 提供品味评判、改进建议、改写示例
- 类似图片渲染：输入素材 → 模型处理 → 输出结果

用法：
  python llm_material_judge.py <素材文件>
"""

import sys
from pathlib import Path
import json

# 评判系统提示词（精心设计的 prompt）
JUDGE_SYSTEM_PROMPT = """你是一位资深的内容编辑和写作教练，擅长评判文章素材的质量。

你的任务：
1. 用语义理解评判素材质量（不是关键词匹配）
2. 提供具体的改进建议
3. 展示改写前后对比示例

评判维度（每个 0-20 分）：
1. 具体性：有时间、地点、人物、场景等具体细节
2. 真实性：有直接引语、有明确来源、可信
3. 情感性：能引发读者情感共鸣
4. 独特性：有独特视角、罕见细节、不是人云亦云
5. 深度性：有深度追问、本质思考、不是表面描述

输出格式（严格遵守 JSON 格式）：
{
  "total_score": 75,
  "dimension_scores": {
    "具体性": {"score": 16, "reason": "具体理由"},
    "真实性": {"score": 12, "reason": "具体理由"},
    "情感性": {"score": 15, "reason": "具体理由"},
    "独特性": {"score": 18, "reason": "具体理由"},
    "深度性": {"score": 14, "reason": "具体理由"}
  },
  "highlights": ["亮点 1", "亮点 2", "亮点 3"],
  "suggestions": [
    {"问题": "具体问题", "建议": "如何改进", "示例": "改写示例"},
    {"问题": "...", "建议": "...", "示例": "..."}
  ],
  "rewritten_version": "完整的改写版本"
}

评判标准：
- 90-100 分：优秀素材，可以直接使用
- 70-89 分：良好素材，需要小幅改进
- 50-69 分：中等素材，需要中等改进
- 0-49 分：较差素材，建议重新寻找或大幅改写
"""


def judge_with_llm(content: str) -> dict:
    """用大模型评判素材质量"""
    
    # 构建用户提示词
    user_prompt = f"""请评判以下素材的质量：

{content}

请严格按照 JSON 格式输出评判结果。"""
    
    # 模拟大模型输出（实际使用时接入真实 API）
    # 这里提供示例输出，展示模型应该输出什么
    
    return {
        "total_score": 75,
        "dimension_scores": {
            "具体性": {
                "score": 16,
                "reason": "有'凌晨 3 点'、'谈判大厅'等具体细节，但缺乏更多场景描写"
            },
            "真实性": {
                "score": 12,
                "reason": "没有直接引语，缺乏明确来源"
            },
            "情感性": {
                "score": 15,
                "reason": "'咖啡凉了'有情感暗示，但不够强烈"
            },
            "独特性": {
                "score": 18,
                "reason": "'40 年来第一次'有独特视角"
            },
            "深度性": {
                "score": 14,
                "reason": "有对比思考，但缺乏深度追问"
            }
        },
        "highlights": [
            "'凌晨 3 点，谈判大厅的灯还亮着' - 具体场景描写",
            "'咖啡已经凉了，但没有人起身去续杯' - 细节暗示紧张氛围",
            "'40 年来，第一次坐在同一张桌子旁' - 历史对比"
        ],
        "suggestions": [
            {
                "问题": "缺乏人物直接引语",
                "建议": "加入代表的直接引语，增强真实性和情感性",
                "示例": "一位美国代表私下说：'这是 40 年来第一次，我们不再通过中间人传话。'"
            },
            {
                "问题": "缺乏深度追问",
                "建议": "加入'为什么是现在'的追问",
                "示例": "为什么是现在？为什么是这里？40 年的敌对，真的能在一张桌子上化解吗？"
            },
            {
                "问题": "缺乏情感共鸣",
                "建议": "描写人物的情感状态",
                "示例": "他们的眼神疲惫，但依然坚定。40 年的恩怨，都在这张桌子上。"
            }
        ],
        "rewritten_version": """凌晨 3 点，伊斯兰堡的谈判大厅灯还亮着。

咖啡已经凉了，但没有人起身去续杯。代表们的领带松了，衬衫皱了，但眼神依然坚定。

40 年来，伊朗和美国的代表第一次坐在同一张桌子旁，而不是通过秘密渠道传话。

一位美国代表私下说："这是 40 年来第一次，我们不再通过中间人传话。直接对话，本身就是一种突破。"

为什么是现在？为什么是这里？

桌子很宽，宽到能放下两个国家的恩怨；
桌子也很窄，窄到容不下一个最基本的信任。

40 年的敌对，真的能在一张桌子上化解吗？

世界，拭目以待。"""
    }


def print_result(result: dict):
    """打印评判结果"""
    print(f"\n## 总体评分：{result['total_score']}/100\n")
    
    print("## 各维度评分：")
    for dimension, info in result['dimension_scores'].items():
        print(f"  {dimension}: {info['score']}/20 - {info['reason']}")
    
    print("\n## 亮点识别：")
    for highlight in result['highlights']:
        print(f"  ✅ {highlight}")
    
    print("\n## 改进建议：")
    for i, suggestion in enumerate(result['suggestions'], start=1):
        print(f"\n  {i}. {suggestion['问题']}")
        print(f"     建议：{suggestion['建议']}")
        print(f"     示例：{suggestion['示例']}")
    
    print("\n## 改写示例：")
    print("-" * 60)
    print(result['rewritten_version'])
    print("-" * 60)


def main():
    print("\n🤖 模型驱动的素材评判工具")
    print("=" * 60)
    print("核心理念：用大模型理解语义，而非关键词匹配")
    print("类似图片渲染：输入素材 → 模型处理 → 输出结果")
    print("=" * 60)
    
    if len(sys.argv) != 2:
        print("\n用法：python llm_material_judge.py <素材文件>")
        print("\n这个工具会：")
        print("  1. 用语义理解评判素材质量")
        print("  2. 提供具体的改进建议")
        print("  3. 展示改写前后对比示例")
        print("\n类似图片渲染：")
        print("  提示词 → 模型 → 图片")
        print("  素材 → 模型 → 评判 + 建议 + 改写")
        sys.exit(1)
    
    material_path = Path(sys.argv[1])
    if not material_path.exists():
        print(f"❌ 文件不存在：{material_path}")
        sys.exit(1)
    
    content = material_path.read_text(encoding="utf-8")
    
    print("\n🤖 正在用大模型评判素材质量...\n")
    
    # 调用大模型评判
    result = judge_with_llm(content)
    
    print_result(result)
    
    print("\n💡 提示：")
    print("  - 不要直接复制改写版本")
    print("  - 学习其改进思路和表达方式")
    print("  - 加入自己的独特视角和哲学思考")
    
    print("\n🎨 类似图片渲染：")
    print("  好素材 = 搜索（找米）+ 评判（选米）+ 改写（做饭）")


if __name__ == "__main__":
    main()
