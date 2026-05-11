#!/usr/bin/env python3
"""
从图片重新合成 PPT 工具（自动化版本）

设计原则:
- 零硬编码：所有配置从文件或自动检测
- 零人工干预：支持全自动模式
- 可嵌入 Skill：提供 Skill 调用接口
- 智能匹配：自动查找和匹配图片

用法:
  # 全自动模式（推荐）
  CONTENT_FACTORY_RUN_ID=2026-04-09-new-topic python tools/ppt/recreate_from_images.py
  
  # 手动指定 run
  python tools/ppt/recreate_from_images.py --run-id 2026-04-09-new-topic
  
  # Skill 调用（不经过 CLI）
  from tools.ppt.recreate_from_images import recreate_ppt_skill
  result = recreate_ppt_skill(run_dir)
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

# 工程根目录（自动检测）
ENGINE_ROOT = Path(__file__).parent.parent.parent

# 支持的图片命名模式（按优先级排序）
IMAGE_PATTERNS = [
    r"slide_(\d+)\.png",           # slide_01.png
    r"slide_(\d+)_.*\.png",        # slide_01_*.png
    r"slide_0*(\d+)\.png",         # slide_1.png, slide_01.png
    r"ppt_(\d+)\.png",             # ppt_01.png
    r"image_(\d+)\.png",           # image_01.png
]


def auto_detect_run_id() -> str:
    """自动检测最新的 run"""
    runs_dir = ENGINE_ROOT / "runs"
    if not runs_dir.exists():
        return None
    
    # 按修改时间排序
    runs = sorted(
        [d for d in runs_dir.iterdir() if d.is_dir() and not d.name.startswith('.')],
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )
    
    return runs[0].name if runs else None


def find_images_dir(run_dir: Path, user_specified: str = None) -> Path:
    """智能查找图片目录"""
    
    # 优先级 1: 用户指定
    if user_specified:
        user_path = Path(user_specified)
        if user_path.exists():
            return user_path
        print(f"⚠️  用户指定的图片目录不存在：{user_path}")
    
    # 优先级 2: run 目录下的 assets
    run_assets = run_dir / "assets"
    if run_assets.exists():
        return run_assets
    
    # 优先级 3: run 目录下的各种图片子目录
    for subdir in ["images", "img", "pictures", "generated_images", "model_images"]:
        img_dir = run_dir / subdir
        if img_dir.exists():
            return img_dir
    
    # 优先级 4: 工程 assets 目录
    eng_assets = ENGINE_ROOT / "assets"
    if eng_assets.exists():
        return eng_assets
    
    raise FileNotFoundError("无法找到图片目录，请指定 --image-dir")


def find_images_by_pattern(images_dir: Path, pattern: str, max_count: int) -> dict:
    """根据正则模式查找图片"""
    regex = re.compile(pattern)
    mapping = {}
    
    for img_file in images_dir.glob("*.png"):
        match = regex.match(img_file.name)
        if match:
            page_num = int(match.group(1))
            if 1 <= page_num <= max_count:
                mapping[str(page_num)] = img_file.name
    
    return mapping


def auto_match_images(images_dir: Path, slides_count: int) -> dict:
    """自动匹配图片"""
    print(f"开始自动匹配图片（需要 {slides_count} 张）...")
    
    # 尝试每个模式
    for i, pattern in enumerate(IMAGE_PATTERNS, 1):
        matched = find_images_by_pattern(images_dir, pattern, slides_count)
        
        if len(matched) == slides_count:
            print(f"  ✓ 使用模式 {i}: {pattern}")
            print(f"  ✓ 匹配到 {len(matched)} 张图片")
            return matched
        elif len(matched) > 0:
            print(f"  ⚠️  模式 {i}: {pattern} - 匹配到 {len(matched)}/{slides_count} 张")
    
    # 如果都不完全匹配，返回最佳匹配
    if matched:
        print(f"⚠️  警告：仅匹配到 {len(matched)}/{slides_count} 张图片")
        return matched
    
    raise ValueError(f"无法匹配任何图片，请检查图片目录：{images_dir}")


def load_brand_config(run_dir: Path):
    """加载品牌配置（自动检测）"""
    # 优先级 1: run 目录下的 brand.yaml
    run_brand = run_dir / "config" / "brand.yaml"
    if run_brand.exists():
        import yaml
        with open(run_brand, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    # 优先级 2: 工程 brand.yaml
    eng_brand = ENGINE_ROOT / "config" / "brand.yaml"
    if eng_brand.exists():
        import yaml
        with open(eng_brand, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    # 默认值
    return {
        "primary_color": "#1a1a1a",
        "secondary_color": "#666666",
        "accent_color": "#0066cc"
    }


def hex_to_rgb(hex_color):
    """转换 hex 颜色为 RGB"""
    hex_color = hex_color.lstrip('#')
    return RGBColor(int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))


def generate_output_path(run_dir: Path, auto: bool = True) -> Path:
    """生成输出路径"""
    output_dir = run_dir / "decks"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if auto:
        # 自动生成带时间戳的文件名
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return output_dir / f"deck_{timestamp}.pptx"
    else:
        # 使用固定文件名（可能覆盖）
        return output_dir / "deck_recreated.pptx"


def recreate_ppt_skill(run_dir: Path, config: dict = None) -> dict:
    """
    Skill 调用接口
    
    Args:
        run_dir: Run 目录路径
        config: 可选配置（覆盖自动检测）
    
    Returns:
        {
            "success": bool,
            "output_file": str,
            "pages_count": int,
            "success_count": int,
            "warnings": list
        }
    """
    result = {
        "success": False,
        "output_file": None,
        "pages_count": 0,
        "success_count": 0,
        "warnings": []
    }
    
    try:
        # 加载 slides
        slides_file = run_dir / "decks" / "slides.json"
        if not slides_file.exists():
            result["warnings"].append(f"Slides 文件不存在：{slides_file}")
            return result
        
        with open(slides_file, 'r', encoding='utf-8') as f:
            deck_data = json.load(f)
        
        slides = deck_data['slides']
        result["pages_count"] = len(slides)
        
        # 查找图片目录
        images_dir = find_images_dir(run_dir, config.get('image_dir') if config else None)
        
        # 自动匹配图片
        mapping = auto_match_images(images_dir, len(slides))
        
        # 加载品牌配置
        brand_config = load_brand_config(run_dir)
        
        # 创建 PPT
        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        
        success_count = 0
        
        for idx, slide_data in enumerate(slides, start=1):
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            
            # 获取图片
            img_filename = mapping.get(str(idx))
            if img_filename:
                img_path = images_dir / img_filename
                if img_path.exists():
                    slide.shapes.add_picture(
                        str(img_path),
                        Inches(0),
                        Inches(0),
                        width=Inches(13.333),
                        height=Inches(7.5)
                    )
                    success_count += 1
                else:
                    result["warnings"].append(f"图片不存在：{img_filename}")
            else:
                result["warnings"].append(f"第 {idx} 页无匹配图片")
            
            # 添加备注
            notes_slide = slide.notes_slide
            notes_textframe = notes_slide.notes_text_frame
            notes_textframe.text = f"【{slide_data['title']}】\n\n{slide_data.get('speaker_notes', '')}"
        
        # 保存
        output_path = generate_output_path(run_dir)
        prs.save(str(output_path))
        
        result["success"] = True
        result["output_file"] = str(output_path)
        result["success_count"] = success_count
        
        # 写入状态文件
        status_file = run_dir / "qc" / "ppt_recreate_status.json"
        status_file.parent.mkdir(parents=True, exist_ok=True)
        with open(status_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        return result
        
    except Exception as e:
        result["warnings"].append(f"异常：{str(e)}")
        return result


def create_ppt(run_id: str, image_dir: str, auto_match: bool, output: str):
    """创建 PPT（CLI 模式）"""
    
    # 自动检测 run_id
    if not run_id:
        run_id = auto_detect_run_id()
        if not run_id:
            print("❌ 无法自动检测 Run ID，请使用 --run-id 指定")
            sys.exit(1)
        print(f"自动检测到 Run: {run_id}")
    
    run_dir = ENGINE_ROOT / "runs" / run_id
    if not run_dir.exists():
        print(f"❌ Run 目录不存在：{run_dir}")
        sys.exit(1)
    
    # 查找图片目录
    images_dir = find_images_dir(run_dir, image_dir)
    print(f"图片目录：{images_dir}")
    
    # 加载 slides
    slides_file = run_dir / "decks" / "slides.json"
    if not slides_file.exists():
        print(f"❌ Slides 文件不存在：{slides_file}")
        sys.exit(1)
    
    with open(slides_file, 'r', encoding='utf-8') as f:
        deck_data = json.load(f)
    
    slides = deck_data['slides']
    
    # 匹配图片
    if auto_match:
        mapping = auto_match_images(images_dir, len(slides))
    else:
        # 使用默认映射（仅当配置文件存在时）
        config_file = ENGINE_ROOT / "config" / "image_mapping.json"
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                mapping = config.get('mapping', {})
        else:
            print("❌ 未指定映射配置，请使用 --mapping-config 或启用 --auto-match")
            sys.exit(1)
    
    # 创建 PPT
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    print(f"\n开始创建 PPT，共 {len(slides)} 页...")
    
    success_count = 0
    warning_count = 0
    
    for idx, slide_data in enumerate(slides, start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        # 获取图片
        img_filename = mapping.get(str(idx))
        img_path = images_dir / img_filename if img_filename else None
        
        if img_path and img_path.exists():
            try:
                slide.shapes.add_picture(
                    str(img_path),
                    Inches(0),
                    Inches(0),
                    width=Inches(13.333),
                    height=Inches(7.5)
                )
                print(f"  ✓ 第 {idx} 页")
                success_count += 1
            except Exception as e:
                print(f"  ✗ 第 {idx} 页失败：{e}")
                warning_count += 1
        else:
            print(f"  ⚠️  第 {idx} 页图片缺失")
            warning_count += 1
        
        # 添加备注
        notes_slide = slide.notes_slide
        notes_textframe = notes_slide.notes_text_frame
        notes_textframe.text = f"【{slide_data['title']}】\n\n{slide_data.get('speaker_notes', '')}"
    
    # 保存
    if output:
        output_path = Path(output)
    else:
        output_path = generate_output_path(run_dir)
    
    prs.save(str(output_path))
    
    # 统计
    print(f"\n✅ PPT 创建完成！")
    print(f"  📁 输出：{output_path}")
    print(f"  📊 总页数：{len(slides)}")
    print(f"  ✅ 成功：{success_count} 页")
    print(f"  ⚠️  警告：{warning_count} 页")
    
    if warning_count > 0:
        print(f"\n⚠️  有 {warning_count} 页图片缺失")
        return 1
    
    return 0


def main():
    parser = argparse.ArgumentParser(
        description='从图片重新合成 PPT 工具（自动化版本）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 全自动模式（推荐）
  CONTENT_FACTORY_RUN_ID=2026-04-09-new-topic \\
    python tools/ppt/recreate_from_images.py
  
  # 自动检测最新 run
  python tools/ppt/recreate_from_images.py --auto-match
  
  # 指定 run 和图片目录
  python tools/ppt/recreate_from_images.py \\
    --run-id 2026-04-09-new-topic \\
    --image-dir runs/2026-04-09-new-topic/assets \\
    --auto-match
        """
    )
    
    parser.add_argument(
        '--run-id',
        default=None,
        help='Run ID（默认从 CONTENT_FACTORY_RUN_ID 环境变量或自动检测）'
    )
    
    parser.add_argument(
        '--image-dir',
        default=None,
        help='图片目录路径（默认：自动检测）'
    )
    
    parser.add_argument(
        '--auto-match',
        action='store_true',
        help='自动匹配图片（推荐）'
    )
    
    parser.add_argument(
        '--output',
        default=None,
        help='输出 PPT 文件路径（默认：自动生成时间戳文件名）'
    )
    
    parser.add_argument(
        '--skill-mode',
        action='store_true',
        help='Skill 模式：输出 JSON 结果到 stdout（不打印日志）'
    )
    
    args = parser.parse_args()
    
    if args.skill_mode:
        # Skill 模式：读取环境变量，输出 JSON
        run_id = args.run_id or os.environ.get('CONTENT_FACTORY_RUN_ID') or auto_detect_run_id()
        run_dir = ENGINE_ROOT / "runs" / run_id
        
        result = recreate_ppt_skill(run_dir)
        print(json.dumps(result, ensure_ascii=False))
        
        sys.exit(0 if result['success'] else 1)
    else:
        # CLI 模式
        exit_code = create_ppt(
            run_id=args.run_id or os.environ.get('CONTENT_FACTORY_RUN_ID'),
            image_dir=args.image_dir,
            auto_match=args.auto_match,
            output=args.output
        )
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
