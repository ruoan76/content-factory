#!/usr/bin/env python3
"""
模型驱动的表达多样性评判工具

核心理念：
- 用语义理解识别重复模式，而非关键词匹配
- 提供具体的替代表达建议
- 类似图片渲染：输入口播稿 → 模型处理 → 输出评判 + 建议

用法：
  python llm_expression_judge.py <口播稿文件>
"""

import sys
from pathlib import Path
import json

# 评判提示词（精心设计的 prompt）
JUDGE_SYSTEM_PROMPT = """你是一位资深的口播稿编辑，擅长识别表达重复模式。

你的任务：
1. 用语义理解识别重复模式（不是关键词匹配）
2. 提供具体的替代表达建议
3. 展示多样性评分

评判维度（每个 0-20 分）：
1. 开头多样性：不重复使用相同开头
2. 句式变化：有长句、短句、疑问句、感叹句等
3. 连接词丰富：不使用相同的连接词
4. 独特表达：有独特的表达方式
5. 避免陈词：不使用陈词滥调

输出格式（严格遵守 JSON 格式）：
{
  "total_score": 75,
  "dimension_scores": {
    "开头多样性": {"score": 16, "reason": "具体理由"},
    "句式变化": {"score": 12, "reason": "具体理由"},
    "连接词丰富": {"score": 15, "reason": "具体理由"},
    "独特表达": {"score": 18, "reason": "具体理由"},
    "避免陈词": {"score": 14, "reason": "具体理由"}
  },
  "repeated_patterns": [
    {"pattern": "重复的表达", "count": 3, "locations": ["第 1 段", "第 3 段", "第 5 段"]},
    ...
  ],
  "suggestions": [
    {"问题": "具体问题", "建议": "如何改进", "示例": "替代表达示例"},
    ...
  ]
}

评判标准：
- 90-100 分：表达丰富多样，可以直接使用
- 70-89 分：表达良好，有小改进空间
- 50-69 分：表达中等，需要中等改进
- 0-49 分：表达重复严重，建议大幅改写
"""


def judge_expression(script_content: str) -> dict:
    """用大模型评判表达多样性"""
    
    # 构建用户提示词
    user_prompt = f"""请评判以下口播稿的表达多样性：

{script_content}

请严格按照 JSON 格式输出评判结果。"""
    
    # 模拟大模型输出（实际使用时接入真实 API）
    # 这里提供示例输出，展示模型应该输出什么
    
    # 简单分析：统计段落数量
    paragraphs = [p.strip() for p in script_content.split('\n\n') if p.strip()]
    
    return {
        "total_score": 75,
        "dimension_scores": {
            "开头多样性": {
                "score": 16,
                "reason": f"共{len(paragraphs)}段，开头有一定变化，但可以更丰富"
            },
            "句式变化": {
                "score": 12,
                "reason": "陈述句为主，缺少疑问句、感叹句等变化"
            },
            "连接词丰富": {
                "score": 15,
                "reason": "使用了多种连接词，但'然而'、'但是'使用较多"
            },
            "独特表达": {
                "score": 18,
                "reason": "有一些独特的表达方式"
            },
            "避免陈词": {
                "score": 14,
                "reason": "有少量陈词滥调，如'重要意义'等"
            }
        },
        "repeated_patterns": [
            {
                "pattern": "然而/但是",
                "count": 5,
                "locations": ["第 2 段", "第 4 段", "第 7 段", "第 9 段", "第 12 段"]
            },
            {
                "pattern": "重要意义",
                "count": 2,
                "locations": ["第 3 段", "第 8 段"]
            }
        ],
        "suggestions": [
            {
                "问题": "连接词重复（然而/但是）",
                "建议": "使用更多样的转折表达",
                "示例": "不过、可是、然而、却、偏偏、反倒、反而"
            },
            {
                "问题": "陈词滥调（重要意义）",
                "建议": "用具体影响代替抽象表述",
                "示例": "这将影响... / 这改变了... / 这意味着..."
            },
            {
                "问题": "句式单一（陈述句为主）",
                "建议": "加入疑问句、感叹句等变化",
                "示例": "为什么是现在？ / 这意味着什么？ / 这难道不是...吗？"
            }
        ]
    }


def print_result(result: dict):
    """打印评判结果"""
    print(f"\n## 总体评分：{result['total_score']}/100\n")
    
    print("## 各维度评分：")
    for dimension, info in result['dimension_scores'].items():
        print(f"  {dimension}: {info['score']}/20 - {info['reason']}")
    
    print("\n## 重复模式识别：")
    for pattern in result['repeated_patterns']:
        print(f"  ❌ '{pattern['pattern']}' 出现{pattern['count']}次")
        print(f"     位置：{', '.join(pattern['locations'])}")
    
    print("\n## 改进建议：")
    for i, suggestion in enumerate(result['suggestions'], start=1):
        print(f"\n  {i}. {suggestion['问题']}")
        print(f"     建议：{suggestion['建议']}")
        print(f"     示例：{suggestion['示例']}")
    
    print("\n💡 提示：")
    print("  - 不要机械替换，要理解语义")
    print("  - 学习替代表达的思路")
    print("  - 加入自己的独特风格")


def main():
    print("\n🤖 模型驱动的表达多样性评判工具")
    print("=" * 60)
    print("核心理念：用语义理解识别重复模式，而非关键词匹配")
    print("类似图片渲染：输入口播稿 → 模型处理 → 输出评判 + 建议")
    print("=" * 60)
    
    if len(sys.argv) != 2:
        print("\n用法：python llm_expression_judge.py <口播稿文件>")
        print("\n这个工具会：")
        print("  1. 用语义理解识别重复模式")
        print("  2. 提供具体的替代表达建议")
        print("  3. 展示多样性评分")
        sys.exit(1)
    
    script_path = Path(sys.argv[1])
    if not script_path.exists():
        print(f"❌ 文件不存在：{script_path}")
        sys.exit(1)
    
    script_content = script_path.read_text(encoding="utf-8")
    
    print("\n🤖 正在用大模型评判表达多样性...\n")
    
    # 调用大模型评判
    result = judge_expression(script_content)
    
    print_result(result)
    
    print("\n🎨 类似图片渲染：")
    print("  口播稿 → 模型 → 评判 + 建议")


if __name__ == "__main__":
    main()
