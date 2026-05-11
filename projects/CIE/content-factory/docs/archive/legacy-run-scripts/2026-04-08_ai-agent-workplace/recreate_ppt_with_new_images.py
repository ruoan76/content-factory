#!/usr/bin/env python3
"""
重新合成 PPT - 使用新生成的 Cursor 图片
"""
import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# 配置
RUN_DIR = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace")
SLIDES_FILE = RUN_DIR / "decks" / "slides.json"
IMAGES_DIR = Path("/Users/tianfch/.cursor/projects/Users-tianfch-openclaw-workspace-projects-CIE-content-factory/assets")
OUTPUT_PPTX = RUN_DIR / "decks" / "deck_v8_cursor_full.pptx"

# 图片文件名映射（页码 -> 实际文件名）
IMAGE_FILENAME_MAP = {
    1: "slide_01_cursor.png",
    2: "slide_02_cursor.png",
    3: "slide_03_cursor.png",
    4: "slide_04_copilot_vs_agent.png",
    5: "slide_05_workflow_efficiency.png",
    6: "slide_07_three_nodes.png",  # 注意：原 slide-06 对应 slide_07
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

# 品牌颜色
BRAND_COLORS = {
    "primary": "#1a1a1a",
    "secondary": "#666666",
    "accent": "#0066cc",
}

def hex_to_rgb(hex_color):
    """转换 hex 颜色为 RGB"""
    hex_color = hex_color.lstrip('#')
    return RGBColor(int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))

def create_ppt():
    """创建 PPT"""
    # 加载 slides 数据
    with open(SLIDES_FILE, 'r', encoding='utf-8') as f:
        deck_data = json.load(f)
    
    slides = deck_data['slides']
    
    # 创建 PPT
    prs = Presentation()
    
    # 设置幻灯片尺寸为 16:9
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    print(f"开始创建 PPT，共 {len(slides)} 页...")
    
    for idx, slide_data in enumerate(slides, start=1):
        slide_id = slide_data['slide_id']
        title = slide_data['title']
        speaker_notes = slide_data['speaker_notes']
        
        # 对应的图片文件名（使用映射表）
        img_filename = IMAGE_FILENAME_MAP.get(idx, f"slide_{idx:02d}_cursor.png")
        img_path = IMAGES_DIR / img_filename
        
        # 添加幻灯片（空白版式）
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        # 直接全屏添加图片
        if img_path.exists():
            try:
                slide.shapes.add_picture(
                    str(img_path),
                    Inches(0),
                    Inches(0),
                    width=Inches(13.333),  # 全屏宽度
                    height=Inches(7.5)     # 全屏高度
                )
                print(f"✓ 添加图片：{img_filename} (全屏)")
            except Exception as e:
                print(f"✗ 图片添加失败 {img_filename}: {e}")
        else:
            print(f"⚠ 图片不存在：{img_filename}")
        
        # 添加演讲者备注（保留到备注区）
        notes_slide = slide.notes_slide
        notes_textframe = notes_slide.notes_text_frame
        notes_textframe.text = f"【{title}】\n\n{speaker_notes}"
        
        print(f"✓ 完成第 {idx} 页：{title}")
    
    # 保存 PPT
    prs.save(str(OUTPUT_PPTX))
    print(f"\n✅ PPT 创建完成！")
    print(f"📁 保存位置：{OUTPUT_PPTX}")
    print(f"📊 总页数：{len(slides)}")

if __name__ == "__main__":
    create_ppt()
