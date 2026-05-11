#!/usr/bin/env python3
"""
图像渲染流程优化方案 - 提高文字准确性

问题分析:
1. Qwen-Image/ComfyUI 在生成含文字图像时，容易出现：
   - 文字笔画不完整
   - 乱码/伪字
   - 文字位置偏移
   - 低分辨率下文字模糊

优化策略:
1. 分层渲染：底图 + 文字层分离
2. 提高分辨率：至少 1920x1080
3. 增加步数：steps 从 36 提升到 50-60
4. 优化 CFG：从 5.5 调整到 7-8（增强文字遵循）
5. 负面提示词强化：明确禁止乱码
6. 后期处理：使用 PIL/Pillow 添加文字（可选）
"""

import json
from pathlib import Path
from typing import Any

# 优化配置
OPTIMIZED_CONFIG = {
    # 分辨率提升
    "width": 1920,  # 从 1344 提升到 1920
    "height": 1080,  # 从 768 提升到 1080
    
    # 生成质量
    "steps": 50,  # 从 36 提升到 50
    "cfg": 7.5,  # 从 5.5 提升到 7.5（增强提示词遵循）
    "sampler_name": "euler",
    "scheduler": "normal",
    
    # 文字优化
    "typography_enhanced": True,
    "max_chars_per_line": 20,  # 限制每行字数
    "min_font_size_pt": 48,  # 最小字号
    
    # 负面提示词增强
    "negative_prompt_typography_enhanced": (
        "watermark, logo, blurry illegible text, gibberish characters, random letters, "
        "melted strokes, distorted typography, handwriting, calligraphy brush, smeared ink, "
        "low resolution, deformed, ugly, jpeg artifacts, broken radicals, missing strokes, "
        "fake chinese characters, unreadable text, garbled text, wrong characters, "
        "incomplete radicals, merged characters, overlapping text"
    )
}


def build_enhanced_typography_prompt(
    slide_brief: str,
    key_text_elements: list[str],
    typography_mode: str = "in_image_print"
) -> str:
    """构建增强文字提示词
    
    Args:
        slide_brief: 幻灯片简述
        key_text_elements: 关键文字元素列表（标题、要点等）
        typography_mode: 文字模式 (in_image_print | overlay_only)
    
    Returns:
        优化后的提示词
    """
    
    # 文字质量要求
    typography_requirements = (
        "【文字质量要求】\n"
        "1. 简体中文印刷体，使用黑体/思源黑体/微软雅黑等无衬线字体\n"
        "2. 笔画完整清晰，边缘锐利，无缺笔少画\n"
        "3. 字号足够大（最小 48pt），保证 1080p 下清晰可读\n"
        "4. 文字与背景高对比度（深字浅底或白字深底）\n"
        "5. 禁止草书、行书等手写体\n"
        "6. 禁止乱码、伪字、畸形笔画\n"
    )
    
    # 布局要求
    layout_requirements = (
        "【文字布局要求】\n"
        "1. 标题居中或左对齐，字号最大（60-80pt）\n"
        "2. 要点列表左对齐，统一缩进\n"
        "3. 充足留白，避免文字拥挤\n"
        "4. 文字区域背景简洁（纯色/渐变/模糊）\n"
        "5. 遵循三分法则或黄金分割\n"
    )
    
    # 构建关键文字描述
    if key_text_elements:
        text_desc = "【关键文字内容】\n"
        for i, text in enumerate(key_text_elements, 1):
            if i <= 3:  # 最多 3 个关键文字
                text_desc += f"- 文字{i}: {text}（清晰可读，印刷体）\n"
    else:
        text_desc = ""
    
    # 组合完整提示词
    enhanced_prompt = (
        f"{slide_brief}\n\n"
        f"{typography_requirements}\n"
        f"{layout_requirements}\n"
        f"{text_desc}\n"
        "最终效果：专业平面设计软件（如 Illustrator/Photoshop）导出的矢量感清晰图像，"
        "文字如印刷品般锐利可读，无 AI 生成痕迹。"
    )
    
    return enhanced_prompt


def optimize_comfyui_workflow_for_text(
    workflow: dict[str, Any],
    config: dict[str, Any] = OPTIMIZED_CONFIG
) -> dict[str, Any]:
    """优化 ComfyUI 工作流以提高文字质量
    
    Args:
        workflow: ComfyUI 工作流字典
        config: 优化配置
    
    Returns:
        优化后的工作流
    """
    
    # 1. 提升分辨率
    if "EmptySD3LatentImage" in workflow:
        workflow["EmptySD3LatentImage"]["inputs"]["width"] = config["width"]
        workflow["EmptySD3LatentImage"]["inputs"]["height"] = config["height"]
    
    # 2. 增加采样步数
    if "KSampler" in workflow:
        workflow["KSampler"]["inputs"]["steps"] = config["steps"]
        workflow["KSampler"]["inputs"]["cfg"] = config["cfg"]
    
    # 3. 强化负面提示词
    if "CLIPTextEncode" in workflow:
        clip_node = workflow["CLIPTextEncode"]
        if "negative" in str(clip_node.get("inputs", {}).get("text", "")):
            clip_node["inputs"]["text"] = config["negative_prompt_typography_enhanced"]
    
    # 4. 添加高清修复（可选）
    # 在 workflow 中添加 UltimateSDUpscale 节点
    
    return workflow


def generate_text_overlay_with_pil(
    base_image_path: Path,
    text_elements: list[dict],
    output_path: Path
) -> Path:
    """使用 PIL 在底图上添加文字（最可靠的文字方案）
    
    Args:
        base_image_path: 底图路径
        text_elements: 文字元素列表，每项包含：
            - text: 文字内容
            - position: (x, y) 位置
            - font_size: 字号
            - color: 颜色 (R,G,B)
            - align: 对齐方式 (left, center, right)
        output_path: 输出路径
    
    Returns:
        输出文件路径
    """
    from PIL import Image, ImageDraw, ImageFont
    
    # 打开底图
    base_img = Image.open(base_image_path).convert("RGBA")
    
    # 创建透明图层用于绘制文字
    txt_layer = Image.new("RGBA", base_img.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(txt_layer)
    
    # 加载中文字体（需确保系统有这些字体）
    font_paths = [
        "/System/Library/Fonts/PingFang.ttc",  # macOS
        "C:\\Windows\\Fonts\\simhei.ttf",  # Windows
        "/usr/share/fonts/chinese/simsun.ttf",  # Linux
    ]
    
    for font_path in font_paths:
        try:
            font = ImageFont.truetype(font_path, 48)
            break
        except:
            continue
    else:
        font = ImageFont.load_default()
    
    # 绘制每个文字元素
    for elem in text_elements:
        text = elem["text"]
        pos = elem["position"]
        color = elem.get("color", (0, 0, 0))
        
        draw.text(pos, text, font=font, fill=(*color, 255))
    
    # 合并图层
    final_img = Image.alpha_composite(base_img, txt_layer)
    
    # 转换为 RGB（移除 alpha 通道）
    final_rgb = final_img.convert("RGB")
    
    # 保存
    final_rgb.save(output_path, "PNG", quality=95)
    
    return output_path


def create_optimized_workflow_config(
    run_dir: Path,
    output_dir: Path | None = None
) -> dict[str, Any]:
    """创建优化的工作流配置
    
    Args:
        run_dir: run 目录
        output_dir: 输出目录（默认 run_dir/assets/images）
    
    Returns:
        完整配置字典
    """
    
    if output_dir is None:
        output_dir = run_dir / "assets" / "images"
    
    config = {
        "run_id": run_dir.name,
        "output_dir": str(output_dir),
        
        # 图像生成配置
        "image_gen": {
            "backend": "comfyui",
            "resolution": {
                "width": OPTIMIZED_CONFIG["width"],
                "height": OPTIMIZED_CONFIG["height"]
            },
            "quality": {
                "steps": OPTIMIZED_CONFIG["steps"],
                "cfg": OPTIMIZED_CONFIG["cfg"],
                "sampler": OPTIMIZED_CONFIG["sampler_name"]
            },
            "typography": {
                "mode": "in_image_print",
                "enhanced": True,
                "max_chars_per_line": OPTIMIZED_CONFIG["max_chars_per_line"],
                "min_font_size": OPTIMIZED_CONFIG["min_font_size_pt"]
            }
        },
        
        # 文字叠加配置（可选）
        "text_overlay": {
            "enabled": False,  # 设为 True 启用 PIL 文字叠加
            "font": "PingFang SC",
            "min_size": 48,
            "color": "#1a1a1a",
            "shadow": True
        },
        
        # 后处理配置
        "post_process": {
            "sharpen": True,
            "contrast_enhance": True,
            "noise_reduction": True
        }
    }
    
    # 保存配置
    config_path = run_dir / "image_gen_optimized_config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    
    return config


# 使用示例
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="图像渲染流程优化配置生成器")
    parser.add_argument("--run-dir", required=True, help="Run 目录")
    parser.add_argument("--output-dir", help="输出目录（可选）")
    
    args = parser.parse_args()
    
    run_dir = Path(args.run_dir)
    config = create_optimized_workflow_config(run_dir)
    
    print(f"✅ 优化配置已生成：{run_dir}/image_gen_optimized_config.json")
    print(f"📊 关键优化:")
    print(f"   - 分辨率：{OPTIMIZED_CONFIG['width']}x{OPTIMIZED_CONFIG['height']}")
    print(f"   - 采样步数：{OPTIMIZED_CONFIG['steps']}")
    print(f"   - CFG: {OPTIMIZED_CONFIG['cfg']}")
    print(f"   - 文字增强：{OPTIMIZED_CONFIG['typography_enhanced']}")
