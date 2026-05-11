#!/usr/bin/env python3
"""
批量生成 25 张 PPT 配图（使用 Cursor 图像生成 API）
"""
import json
from pathlib import Path

run=Path('/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace')
prompts=json.loads((run/'assets'/'model_prompts_zh.json').read_text())
img_dir=run/'assets'/'model_images_v5'
img_dir.mkdir(parents=True, exist_ok=True)

# 已生成的页码（跳过）
done={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26}

# 需要生成的页码
to_generate=[i for i in range(4,26) if i not in done]

print(f"需要生成 {len(to_generate)} 张图：页 {to_generate}")

# 为每页生成图像（这里需要你手动调用 GenerateImage 工具）
for i,p in enumerate(prompts, start=1):
    if i in done:
        print(f"✓ 跳过第{i}页（已生成）")
        continue
    
    print(f"\n=== 第{i}页 ===")
    print(f"提示词：{p['prompt_zh'][:80]}...")
    print(f"文件名：slide_{i:02d}_cursor.png")
    print("请调用：GenerateImage(description=\"...\", filename=\"slide_{i:02d}_cursor.png\")")

print("\n\n完成！共需生成", len(to_generate), "张图")
