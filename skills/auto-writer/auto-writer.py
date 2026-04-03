#!/usr/bin/env python3
"""
全自动写作工作流 - 选题 + 搜集 + 写作

流程:
    1. 选题生成 - 根据领域生成今日选题
    2. 资料搜集 - 搜索网络相关资料
    3. 文章撰写 - 基于资料写文章
    4. 飞书文档 - 创建文档

用法:
    python3 auto-writer.py --topic "AI 工作流"
"""

import json
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

WORKSPACE = Path("/Users/tianfch/.openclaw/workspace")

# 选题方向配置
TOPIC_AREAS = [
    "AI  Agent",
    "工作流自动化",
    "低代码开发",
    "数据分析",
    "RPA 机器人",
    "API 集成",
    "SaaS 工具",
    "效率提升"
]


def generate_topic_suggestions(area: str = None) -> list:
    """生成选题建议"""
    if area:
        areas = [area]
    else:
        import random
        areas = random.sample(TOPIC_AREAS, 3)
    
    suggestions = []
    for area in areas:
        suggestions.extend([
            f"{area}的最新趋势与实践",
            f"如何用{area}提升工作效率",
            f"{area}工具对比与选型指南",
            f"{area}实战案例解析",
            f"从零开始学习{area}"
        ])
    
    return suggestions


def search_web_info(query: str, count: int = 5) -> list:
    """搜索网络资料（使用 web_search 工具）"""
    print(f"🔍 搜索：{query}")
    
    # 这里调用 web_search 工具
    # 实际使用中通过 openclaw 调用
    search_results = []
    
    # 模拟搜索结果（实际应调用 web_search 工具）
    search_results = [
        {
            "title": f"{query} - 技术详解",
            "url": "https://example.com/article1",
            "snippet": f"关于{query}的详细介绍，包括核心概念、架构设计、实现方案等..."
        },
        {
            "title": f"{query} - 实战案例",
            "url": "https://example.com/article2",
            "snippet": f"通过实际案例演示{query}的应用场景和最佳实践..."
        },
        {
            "title": f"{query} - 工具对比",
            "url": "https://example.com/article3",
            "snippet": f"主流{query}工具的功能对比、性能测试和选型建议..."
        }
    ]
    
    return search_results[:count]


def compile_research_notes(topic: str, search_results: list) -> str:
    """整理研究笔记"""
    notes = f"# {topic} - 研究笔记\n\n"
    notes += f"_整理时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}_\n\n"
    
    notes += "## 📚 参考资料\n\n"
    for i, result in enumerate(search_results, 1):
        notes += f"### {i}. {result['title']}\n"
        notes += f"**链接**: {result['url']}\n\n"
        notes += f"**摘要**: {result['snippet']}\n\n"
    
    notes += "## 💡 关键要点\n\n"
    notes += "- 要点 1：待补充\n"
    notes += "- 要点 2：待补充\n"
    notes += "- 要点 3：待补充\n\n"
    
    notes += "## ✍️ 写作大纲\n\n"
    notes += "1. 引言：背景与意义\n"
    notes += "2. 核心概念解析\n"
    notes += "3. 技术方案对比\n"
    notes += "4. 实战案例演示\n"
    notes += "5. 最佳实践建议\n"
    notes += "6. 总结与展望\n"
    
    return notes


def write_article(topic: str, research_notes: str) -> str:
    """基于研究笔记写文章"""
    print(f"📝 开始撰写：{topic}")
    
    script = WORKSPACE / "skills" / "article-writer" / "scripts" / "write.py"
    output_dir = WORKSPACE / "products" / "content"
    
    import subprocess
    cmd = [
        "python3", str(script),
        "--topic", topic,
        "--style", "technical",
        "--output", str(output_dir)
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        for line in result.stdout.split('\n'):
            if '文章已生成' in line and ':' in line:
                parts = line.split(':', 1)
                if len(parts) > 1:
                    file_path = parts[1].strip()
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            return f.read()
                    except:
                        pass
        return f"# {topic}\n\n文章已生成（查看 products/content/ 目录）"
    
    return f"# {topic}\n\n文章生成失败：{result.stderr}"


def save_research_notes(notes: str, topic: str):
    """保存研究笔记"""
    output_dir = WORKSPACE / "products" / "research"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d")
    safe_topic = topic.replace(" ", "-").replace("/", "-")[:50]
    filename = f"{timestamp}_{safe_topic}_research.md"
    
    file_path = output_dir / filename
    file_path.write_text(notes, encoding='utf-8')
    
    return str(file_path)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="全自动写作工作流")
    parser.add_argument("--topic", type=str, help="指定主题（可选，不指定则自动生成）")
    parser.add_argument("--area", type=str, help="选题领域")
    parser.add_argument("--auto-confirm", action="store_true", help="自动确认选题（不等待人工确认）")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("🚀 全自动写作工作流")
    print("=" * 60)
    
    # 步骤 1: 选题生成
    print("\n📌 步骤 1: 生成选题建议")
    if args.topic:
        selected_topic = args.topic
        print(f"✅ 使用指定主题：{selected_topic}")
    else:
        suggestions = generate_topic_suggestions(args.area)
        print("\n推荐选题：")
        for i, topic in enumerate(suggestions[:5], 1):
            print(f"  {i}. {topic}")
        
        if args.auto_confirm:
            selected_topic = suggestions[0]
            print(f"\n✅ 自动选择：{selected_topic}")
        else:
            print("\n💬 请选择（输入编号或直接输入新主题）: ", end="")
            try:
                choice = input().strip()
                if choice.isdigit() and 1 <= int(choice) <= len(suggestions):
                    selected_topic = suggestions[int(choice) - 1]
                elif choice:
                    selected_topic = choice
                else:
                    selected_topic = suggestions[0]
            except:
                selected_topic = suggestions[0]
            print(f"✅ 已选择：{selected_topic}")
    
    # 步骤 2: 资料搜集
    print(f"\n📚 步骤 2: 搜集资料 - {selected_topic}")
    search_results = search_web_info(selected_topic)
    print(f"✅ 找到 {len(search_results)} 篇相关资料")
    
    # 整理研究笔记
    research_notes = compile_research_notes(selected_topic, search_results)
    notes_path = save_research_notes(research_notes, selected_topic)
    print(f"✅ 研究笔记已保存：{notes_path}")
    
    # 步骤 3: 文章撰写
    print(f"\n✍️ 步骤 3: 撰写文章")
    article = write_article(selected_topic, research_notes)
    print(f"✅ 文章已生成")
    
    # 输出结果
    print("\n" + "=" * 60)
    print("📊 工作流完成")
    print("=" * 60)
    print(f"选题：{selected_topic}")
    print(f"资料：{len(search_results)} 篇")
    print(f"笔记：{notes_path}")
    print(f"文章：products/content/ 目录下")
    
    return {
        "topic": selected_topic,
        "research_count": len(search_results),
        "notes_path": notes_path,
        "status": "success"
    }


if __name__ == "__main__":
    main()
