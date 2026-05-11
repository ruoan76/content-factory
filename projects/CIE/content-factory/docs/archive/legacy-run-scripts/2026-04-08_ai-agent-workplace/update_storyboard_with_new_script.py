#!/usr/bin/env python3
"""
用新的口播稿 v2 更新 storyboard.json
"""
import json
from pathlib import Path

RUN_DIR = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace")
SPEAKER_SCRIPT_V2 = RUN_DIR / "decks" / "speaker_script_v2.md"
STORYBOARD_FILE = RUN_DIR / "storyboards" / "storyboard.json"
OUTPUT_FILE = RUN_DIR / "storyboards" / "storyboard_v2.json"

def parse_speaker_script_v2():
    """解析 v2 口播稿，提取每页的口播内容"""
    with open(SPEAKER_SCRIPT_V2, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 按页面分割
    pages = content.split('## ')[1:]  # 跳过标题前的部分
    narration_map = {}
    
    for page in pages:
        lines = page.split('\n')
        # 提取页码（从标题行）
        title_line = lines[0]
        if '(' in title_line:
            slide_id = title_line.split('(')[1].rstrip(')')
        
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

def update_storyboard():
    """更新 storyboard.json"""
    # 解析新的口播稿
    narration_map = parse_speaker_script_v2()
    print(f"从 v2 口播稿中提取到 {len(narration_map)} 页内容")
    
    # 读取原 storyboard
    with open(STORYBOARD_FILE, 'r', encoding='utf-8') as f:
        storyboard = json.load(f)
    
    # 更新 voiceover 字段
    updated_count = 0
    for scene in storyboard['scenes']:
        # 从 slide_ref 提取页码
        slide_ref = scene['slide_ref']  # 如 "slide-01"
        page_num = int(slide_ref.split('-')[1])
        
        if page_num in narration_map:
            old_voiceover = scene['voiceover']
            new_voiceover = narration_map[page_num]
            
            # 更新 voiceover
            scene['voiceover'] = new_voiceover
            
            # 重新估算时长（按 5 字/秒）
            char_count = len(new_voiceover.replace('，', '').replace('。', ''))
            estimated_duration = char_count / 5.0
            
            # 保留原有的 duration 或更新
            # scene['duration_sec'] = estimated_duration
            
            updated_count += 1
            print(f"✓ 更新第 {page_num} 页")
            print(f"  旧：{old_voiceover[:50]}...")
            print(f"  新：{new_voiceover[:50]}...")
    
    # 保存新的 storyboard
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(storyboard, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 更新了 {updated_count} 页口播稿")
    print(f"📁 新文件：{OUTPUT_FILE}")

if __name__ == "__main__":
    update_storyboard()
