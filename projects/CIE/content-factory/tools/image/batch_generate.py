#!/usr/bin/env python3
"""Batch generate images for slides using ComfyUI with Qwen Image model.

Official Qwen Image workflow:
- CLIPLoader: qwen_2.5_vl_7b_fp8_scaled.safetensors (type=qwen_image)
- VAELoader: qwen_image_vae.safetensors
- CheckpointLoaderSimple: qwen_image_fp8_e4m3fn.safetensors
- EmptySD3LatentImage (NOT regular EmptyLatentImage!)
- CLIPTextEncode x2
- KSampler
- VAEDecode
- SaveImage

See: https://comfyanonymous.github.io/ComfyUI_examples/qwen_image/
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parents[2]
for p in (REPO_ROOT, REPO_ROOT / "tools"):
    sp = str(p)
    if sp not in sys.path:
        sys.path.insert(0, sp)

try:
    from tools.image.prompt_context import compose_narrative_hint, load_storyboard_scene_map
except Exception:
    from prompt_context import compose_narrative_hint, load_storyboard_scene_map
try:
    from tools.image.generate_camera_template import apply_camera_templates
except Exception:
    from generate_camera_template import apply_camera_templates
try:
    from tools.run_config import load_merged_image_gen, load_merged_image_prompt_context
except Exception:
    from run_config import load_merged_image_gen, load_merged_image_prompt_context


def _comfy_req_kw(comfyui_host: str) -> dict:
    """Local ComfyUI must not go through HTTP_PROXY (otherwise 127.0.0.1 hits the proxy and returns 503)."""
    h = (comfyui_host or "").strip().lower()
    if h in ("127.0.0.1", "localhost", "::1"):
        return {"proxies": {"http": None, "https": None}}
    return {}


def trim_positive_prompt_for_clip(text: str, max_chars: int) -> tuple[str, bool]:
    """Shorten positive prompt for CLIP encode.

    Very long Chinese prompts (style + brief + narrative + camera meta) dilute attention
    and often look worse than a shorter, front-loaded description. Keep head (style /
    subject lead) and tail (concrete scene / keywords).
    """
    t = (text or "").strip()
    if not t or max_chars <= 0 or len(t) <= max_chars:
        return t, False
    sep = " … "
    head = max_chars * 55 // 100
    tail = max_chars - len(sep) - head
    if tail < 80:
        tail = 80
        head = max_chars - len(sep) - tail
    a = t[:head]
    if "。" in a:
        a = a.rsplit("。", 1)[0] + "。"
    b = t[-tail:] if tail > 0 else ""
    out = (a + sep + b).strip()
    if len(out) > max_chars:
        out = out[: max_chars - 1].rstrip() + "…"
    return out, True


def resolve_typography_mode(image_gen_cfg: dict, args: argparse.Namespace) -> str:
    """overlay_only: no in-image copy; in_image_print: prompt for crisp print-style glyphs."""
    cli = getattr(args, "typography", None)
    if cli in ("overlay_only", "in_image_print"):
        return cli
    if bool(getattr(args, "allow_in_image_text", False)):
        return "in_image_print"
    t = str(image_gen_cfg.get("typography", "") or "").strip().lower()
    if t in ("overlay_only", "in_image_print"):
        return t
    if image_gen_cfg.get("text_free_background") is not None:
        return "overlay_only" if bool(image_gen_cfg.get("text_free_background")) else "in_image_print"
    return "in_image_print"


def load_slides_json(run_dir: Path) -> list[dict]:
    slides_path = run_dir / "decks" / "slides.json"
    if not slides_path.exists():
        raise FileNotFoundError(f"Missing {slides_path}")
    deck = json.loads(slides_path.read_text(encoding="utf-8"))
    return deck.get("slides", [])


def infer_style_from_slide_visual_type(visual_type: str | None) -> str | None:
    """Map slides.json visual_type → optimize_prompt style branch (infographic / illustration / …).

    Without this, image_brief rarely contains「信息图」等触发词，会 12 页全部落到 photorealistic 纪实前缀，画面高度趋同。
    """
    vt = (visual_type or "").strip().lower()
    if not vt:
        return None
    return {
        "diagram": "infographic",
        "data_viz": "infographic",
        "comparison": "infographic",
        "timeline": "infographic",
        "metaphor": "illustration",
        "product_mock": "ppt_visual",
        "portrait_scene": "photorealistic",
    }.get(vt)


# 无叙事 LLM 时仍强制页间差异：轮换镜头/景别/是否出现人物，减轻「同一人 + 同一段字」模板感
_SHOT_DIVERSITY_ZH: list[str] = [
    "俯视广角办公桌面双显示器与流程箭头草图，避免正面人像特写",
    "侧视中景剪影手势指向屏幕上的模块化分区示意",
    "纯扁平矢量信息图：四象限与箭头连线，无真人",
    "轴测分层架构块与数据流线，插画材质非单反摄影",
    "等轴测插画：时钟与任务队列图标，突出调度感",
    "浅色 UI 线框：配置表与依赖小图标，无肖像",
    "抽象折线柱状与指标卡片，无完整人脸",
    "三列对比色块：风险与合规对照，符号化无真人",
    "横向时间轴节点与里程碑旗标，插画风",
    "用户旅程步骤条与漏斗示意，俯视排版",
    "清单与印章符号的扁平插画，无演讲者形象",
    "远景路线图与图标阵列收束，留白多",
]


def _shot_hint_zh(slide_number: int) -> str:
    n = max(1, int(slide_number))
    return _SHOT_DIVERSITY_ZH[(n - 1) % len(_SHOT_DIVERSITY_ZH)]


def optimize_prompt_with_llm(
    image_brief: str,
    language: str = "zh",
    style_profile: str = "visual_assets",
    typography_mode: str = "in_image_print",
    visual_type: str | None = None,
) -> str:
    """Use LLM to optimize image_brief into AI painting prompt.
    
    This is a generic solution that works for ANY topic, not just food.
    
    Args:
        image_brief: Original image description from slides.json
        language: "zh" for Chinese, "en" for English (default: "zh")
    
    Returns:
        Optimized prompt suitable for AI image generation
    """
    if not image_brief:
        image_brief = "场景图" if language == "zh" else "Scene illustration"
    
    # LLM prompt templates for optimization
    if language == "zh":
        if typography_mode == "in_image_print":
            llm_system_prompt = """你是一位专业的 AI 绘画提示词工程师。
优化目标：图内中文清晰、印刷体完稿感（非手写），少字大字号，高对比，边缘锐利。

规则摘要：黑体/无衬线；禁止草书与乱码伪字；信息图留白充足；无水印无 logo。"""
        else:
            llm_system_prompt = """你是一位专业的 AI 绘画提示词工程师。
优化目标：无字底图，色块与图标表达结构；正文由 PPT/后期叠字。"""
        llm_user_prompt = f"""请优化以下图像描述为 AI 绘画提示词：
原始描述：{image_brief}

优化后的提示词："""
    else:
        if typography_mode == "in_image_print":
            llm_system_prompt = """You are an AI art prompt engineer. Goal: crisp printed typography in-image,
sans-serif, high contrast, few words, large point size, vector-clean edges. No watermark, no logo."""
        else:
            llm_system_prompt = """You are an AI art prompt engineer. Goal: wordless background plates;
use shapes and icons; typeset copy outside the image."""
        llm_user_prompt = f"""Please optimize the following image description for AI art generation:
Original description: {image_brief}

Optimized prompt:"""
    
    # Call LLM to optimize (using local model or API)
    # For now, use a simple template-based approach
    # In production, replace with actual LLM API call
    
    # Template-based optimization (fallback when LLM not available)
    # Style profile presets; actual render style can be overridden by model hints in image_brief.
    zh_style_map = {
        "visual_assets": (
            "写实纪实摄影，电影级构图，8k 超精细，真实光影与景深，材质清晰。"
            "画面主体明确，色彩克制，避免海报感与塑料肤色。"
        ),
        "placeholder": "信息图插画风格，结构清晰，简洁构图。",
        "realistic_food_photography": "专业摄影，写实风格，8k 超高清，细节丰富。",
    }
    en_style_map = {
        "visual_assets": (
            "Photorealistic documentary photography, cinematic composition, 4k details, "
            "natural lighting and depth of field. Clear subject, restrained color grading."
        ),
        "placeholder": "Clean infographic illustration style, structured composition.",
        "realistic_food_photography": "Professional photography, realistic style, 8k ultra HD, highly detailed.",
    }
    brief = image_brief or ""
    brief_l = brief.lower()
    inferred_style = "photorealistic"
    vt_style = infer_style_from_slide_visual_type(visual_type)
    if vt_style:
        inferred_style = vt_style
    elif ("风格类型：anime" in brief) or ("动漫" in brief) or ("二次元" in brief):
        inferred_style = "anime"
    elif ("风格类型：illustration" in brief) or ("插画" in brief):
        inferred_style = "illustration"
    elif ("风格类型：infographic" in brief) or ("信息图" in brief):
        inferred_style = "infographic"
    elif ("风格类型：ppt_visual" in brief) or ("ppt" in brief_l):
        inferred_style = "ppt_visual"
    elif ("风格类型：cinematic_3d" in brief) or ("3d" in brief_l):
        inferred_style = "cinematic_3d"

    overlay = typography_mode == "overlay_only"

    if language == "zh":
        style_prefix = zh_style_map.get(style_profile, zh_style_map["visual_assets"])
        if inferred_style == "anime":
            style_prefix = "高质量动漫风格，镜头叙事明确，线条干净，角色表情自然，色彩统一。"
        elif inferred_style == "illustration":
            if overlay:
                style_prefix = (
                    "专业叙事插画风格，层次清晰，构图稳定；用符号与场景隐喻表达信息，"
                    "画面内无可读文字与数字。"
                )
            else:
                style_prefix = (
                    "专业叙事插画风格，层次清晰；若出现文案则为简体中文黑体印刷短标签，"
                    "少字大字号，笔画清晰无断裂。"
                )
        elif inferred_style == "infographic":
            if overlay:
                style_prefix = (
                    "高清信息图底图：矢量感边缘，结构化布局，模块对比与箭头关系明确，"
                    "印刷级锐利细节，通透配色；全画面无任何可读文字数字，仅用色块与留白标题位暗示分区。"
                )
            else:
                style_prefix = (
                    "中文信息图印刷完稿风：矢量锐利边缘，模块化分区，箭头对比明确；"
                    "标题与关键词用黑体/思源黑体类无衬线印刷体，少字大字号，白底或浅底高对比，"
                    "仿平面软件导出清晰度，禁止草书与乱码伪字。"
                )
        elif inferred_style == "ppt_visual":
            if overlay:
                style_prefix = (
                    "高端演示视觉底图，强版面节奏，信息模块分区清晰，大面积留白给后期叠字，"
                    "材质细腻，8k 级清晰；画面内零汉字零英文零数字。"
                )
            else:
                style_prefix = (
                    "高端演示幻灯片完稿风：大标题区黑体印刷字，要点区极简短词，"
                    "留白充足、对齐栅格、均匀柔光、8k 锐利，无手写无畸形笔画。"
                )
        elif inferred_style == "cinematic_3d":
            style_prefix = "电影感三维渲染风格，材质真实，空间层次明显，光影戏剧化，细腻反射与体积感。"
        if overlay:
            style_suffix = (
                "。纯底图层：画面内禁止任何可读文字、字母、数字、假字幕、扭曲笔画；"
                "无水印，无 logo；整体清晰锐利，避免发灰与涂抹感。"
            )
        else:
            # 字效：与分辨率/步数并列重要；过长正文会触发 trim，字块仍应前置在 image_brief
            style_suffix = (
                "。图内中文排版：仅黑体或思源黑体类无衬线印刷体；全画面汉字总数≤14、"
                "分区标签每处≤4字、横排对齐；白底或浅灰底配纯黑字，或深底白字，二选一高对比；"
                "笔画横平竖直、字距清晰、边缘锐利无晕染；禁止草书连笔、禁止伪字缺笔、"
                "禁止透视扭曲与弧形排字、禁止满屏小字段落；无水印，无 logo。"
            )
    else:
        style_prefix = en_style_map.get(style_profile, en_style_map["visual_assets"]) + " "
        if overlay:
            style_suffix = (
                " Background-only layer: no readable text, letters, digits, or fake subtitles; "
                "no watermark, no logo. Clean and sharp."
            )
        else:
            style_suffix = (
                " Printed typography in-image: crisp sans-serif, few words, high contrast, "
                "vector-sharp edges, no gibberish glyphs; no watermark, no logo."
            )
    
    # Simple combination (LLM optimization would replace this)
    optimized_prompt = style_prefix + image_brief + style_suffix
    
    # TODO: Replace with actual LLM call when available
    # Example implementations:
    
    # Option 1: Local LLM (e.g., Ollama, LM Studio)
    # def call_local_llm(system_prompt: str, user_prompt: str) -> str:
    #     import requests
    #     response = requests.post(
    #         "http://localhost:11434/api/generate",  # Ollama example
    #         json={
    #             "model": "qwen2.5:7b",
    #             "system": system_prompt,
    #             "prompt": user_prompt,
    #             "stream": False
    #         }
    #     )
    #     return response.json()["response"].strip()
    
    # Option 2: Cloud LLM API (e.g., OpenAI, Anthropic, DeepSeek)
    # def call_cloud_llm(system_prompt: str, user_prompt: str) -> str:
    #     import openai
    #     response = openai.ChatCompletion.create(
    #         model="gpt-4o-mini",
    #         messages=[
    #             {"role": "system", "content": system_prompt},
    #             {"role": "user", "content": user_prompt}
    #         ]
    #     )
    #     return response.choices[0].message.content.strip()
    
    # For now, use template-based fallback (implemented above)
    # In production, uncomment and configure your preferred LLM API
    
    return optimized_prompt


def build_image_prompt(
    slide: dict,
    language: str = "zh",
    style_profile: str = "visual_assets",
    scene: dict | None = None,
    max_voiceover_chars: int = 220,
    typography_mode: str = "in_image_print",
    narrative_context: bool = True,
) -> str:
    """Build image prompt dynamically from slide's image_brief using LLM optimization.
    
    This is a GENERIC solution that works for ANY topic:
    - Food photography
    - Data visualization
    - Technical diagrams
    - Business charts
    - Any other topic
    
    Args:
        slide: Slide dict with title and image_brief
        language: "zh" for Chinese, "en" for English (default: "zh")
    
    Returns:
        Optimized AI painting prompt
    """
    # Get image_brief from slide (this is the key input)
    image_brief = slide.get("image_brief", "")
    
    # If no image_brief, use title as fallback
    if not image_brief:
        title = slide.get("title", "")
        visual_type = slide.get("visual_type", "")
        
        # Generate basic description from visual_type
        if visual_type == "data_viz":
            image_brief = f"{title}数据可视化图表" if language == "zh" else f"{title} data visualization chart"
        elif visual_type == "timeline":
            image_brief = f"{title}时间轴信息图" if language == "zh" else f"{title} timeline infographic"
        elif visual_type == "diagram":
            image_brief = f"{title}技术流程图" if language == "zh" else f"{title} technical flowchart"
        elif visual_type == "comparison":
            image_brief = f"{title}对比分析图" if language == "zh" else f"{title} comparison analysis chart"
        else:
            image_brief = title if title else ("场景图" if language == "zh" else "Scene illustration")
    
    # Optional: slide + storyboard + camera LLM (requires OpenAI-compatible HTTP).
    # When disabled, only image_brief (+ template style) is used — ComfyUI still runs.
    merged_brief = image_brief
    if narrative_context:
        narrative_hint = compose_narrative_hint(
            slide=slide,
            scene=scene,
            language=language,
            max_voiceover_chars=max_voiceover_chars,
            typography_mode=typography_mode,
        )
        if narrative_hint:
            merged_brief = (
                f"{image_brief}；{narrative_hint}" if language == "zh" else f"{image_brief}. {narrative_hint}"
            )

    # 镜头语言：叙事 LLM 关闭时仍注入页间轮换的景别/构图约束，避免全套「同一人念同一段字」
    sn = int(slide.get("slide_number") or 1)
    if language == "zh":
        merged_brief = f"{merged_brief}；镜头与构图：{_shot_hint_zh(sn)}"
    else:
        merged_brief = f"{merged_brief}. Shot/canvas: slide {sn} unique framing, avoid repeating the same presenter pose."

    # Use LLM/template optimizer on merged brief.
    optimized_prompt = optimize_prompt_with_llm(
        merged_brief,
        language,
        style_profile=style_profile,
        typography_mode=typography_mode,
        visual_type=str(slide.get("visual_type") or "") or None,
    )
    
    return optimized_prompt


def _try_fetch_image_from_history(
    prompt_id: str,
    output_dir: Path,
    filename: str,
    comfyui_host: str,
    comfyui_port: int,
) -> str | None:
    """Fetch rendered image from ComfyUI history if available."""
    resp = requests.get(
        f"http://{comfyui_host}:{comfyui_port}/history/{prompt_id}",
        timeout=10,
        **_comfy_req_kw(comfyui_host),
    )
    if resp.status_code != 200:
        return None
    history = resp.json()
    if prompt_id not in history:
        return None
    result = history[prompt_id]
    if "outputs" not in result:
        return None
    for node_out in result["outputs"].values():
        if "images" not in node_out:
            continue
        for img in node_out["images"]:
            if "filename" not in img:
                continue
            img_resp = requests.get(
                f"http://{comfyui_host}:{comfyui_port}/view",
                params={
                    "filename": img["filename"],
                    "subfolder": img.get("subfolder", ""),
                    "type": img.get("type", "output"),
                },
                timeout=60,
                **_comfy_req_kw(comfyui_host),
            )
            if img_resp.status_code == 200:
                output_path = output_dir / filename
                output_path.write_bytes(img_resp.content)
                return str(output_path)
    return None


def submit_to_comfyui(
    prompt_text: str,
    output_dir: Path,
    filename: str,
    seed: int = 42,
    steps: int = 32,
    cfg: float = 5.5,
    width: int = 1344,
    height: int = 768,
    comfyui_host: str = "127.0.0.1",
    comfyui_port: int = 8000,
    max_wait: int = 3600,
    retries: int = 2,
    negative_prompt: str | None = None,
    sampler_name: str = "euler",
    scheduler: str = "normal",
) -> str | None:
    """Submit with OFFICIAL Qwen Image workflow."""
    neg = (negative_prompt or "").strip() or (
        "text, watermark, logo, blurry, bad quality, low resolution, deformed, ugly"
    )
    
    # OFFICIAL workflow for Qwen Image
    workflow = {
        "1": {  # CLIPLoader
            "class_type": "CLIPLoader",
            "inputs": {
                "clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors",
                "type": "qwen_image"
            }
        },
        "2": {  # VAELoader
            "class_type": "VAELoader",
            "inputs": {
                "vae_name": "qwen_image_vae.safetensors"
            }
        },
        "3": {  # CheckpointLoaderSimple
            "class_type": "CheckpointLoaderSimple",
            "inputs": {
                "ckpt_name": "qwen_image_fp8_e4m3fn.safetensors"
            }
        },
        "4": {  # CLIPTextEncode positive
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": prompt_text,
                "clip": ["1", 0]
            }
        },
        "5": {  # CLIPTextEncode negative
            "class_type": "CLIPTextEncode",
            "inputs": {
                "text": neg,
                "clip": ["1", 0],
            },
        },
        "6": {  # EmptySD3LatentImage (KEY DIFFERENCE!)
            "class_type": "EmptySD3LatentImage",
            "inputs": {
                "width": width,
                "height": height,
                "batch_size": 1
            }
        },
        "7": {  # KSampler
            "class_type": "KSampler",
            "inputs": {
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": sampler_name,
                "scheduler": scheduler,
                "denoise": 1.0,
                "model": ["3", 0],
                "positive": ["4", 0],
                "negative": ["5", 0],
                "latent_image": ["6", 0]
            }
        },
        "8": {  # VAEDecode
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["7", 0],
                "vae": ["2", 0]
            }
        },
        "9": {  # SaveImage
            "class_type": "SaveImage",
            "inputs": {
                "filename_prefix": filename.replace(".png", ""),
                "images": ["8", 0]
            }
        }
    }
    
    for attempt in range(1, retries + 2):
        try:
            # First attempt full quality; later attempts mild backoff (avoid 0.75^N steps → mush).
            cur_steps = max(24, int(steps) - (attempt - 1) * 4)
            cur_cfg = max(4.5, float(cfg) - (attempt - 1) * 0.35)
            if attempt == 1:
                cur_w, cur_h = int(width), int(height)
            else:
                f = 0.92 ** (attempt - 2)
                cur_w = int(width * f)
                cur_h = int(height * f)
            cur_w = max(1024, cur_w - (cur_w % 64))
            cur_h = max(576, cur_h - (cur_h % 64))

            workflow["7"]["inputs"]["steps"] = cur_steps
            workflow["7"]["inputs"]["cfg"] = cur_cfg
            workflow["6"]["inputs"]["width"] = cur_w
            workflow["6"]["inputs"]["height"] = cur_h

            print(
                f"  Submitting to ComfyUI (attempt {attempt}, {cur_w}x{cur_h}, "
                f"steps={cur_steps}, cfg={cur_cfg:.2f})..."
            )
            resp = requests.post(
                f"http://{comfyui_host}:{comfyui_port}/prompt",
                json={"prompt": workflow},
                timeout=30,
                **_comfy_req_kw(comfyui_host),
            )
            if resp.status_code != 200:
                print(f"  Submit error {resp.status_code}: {resp.text[:200]}")
                continue

            data = resp.json()
            prompt_id = data.get("prompt_id")
            if not prompt_id:
                print("  No prompt_id")
                continue

            print(f"  Prompt ID: {prompt_id}, waiting for result...")
            start = time.time()
            while time.time() - start < max_wait:
                path = _try_fetch_image_from_history(
                    prompt_id, output_dir, filename, comfyui_host, comfyui_port
                )
                if path:
                    print(f"  Saved to {path}")
                    return path
                time.sleep(5)
                elapsed = int(time.time() - start)
                if elapsed % 30 == 0:
                    print(f"  Still waiting... ({elapsed}s)")

            # Last history check before retry.
            path = _try_fetch_image_from_history(
                prompt_id, output_dir, filename, comfyui_host, comfyui_port
            )
            if path:
                print(f"  Saved to {path}")
                return path
            print(f"  Timeout after {max_wait}s")
        except Exception as e:
            print(f"  Error: {e}")
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="ComfyUI Qwen Image batch (OFFICIAL workflow)")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--backend", choices=["comfyui"], default="comfyui")
    ap.add_argument("--output-dir", default=None)
    ap.add_argument("--comfyui-host", default="127.0.0.1")
    ap.add_argument("--comfyui-port", type=int, default=8000)
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--style-profile", default=None, help="Prompt style profile (default from merged config)")
    ap.add_argument(
        "--steps",
        type=int,
        default=None,
        help="KSampler steps (default: render.image_gen.comfyui.steps or 32)",
    )
    ap.add_argument(
        "--cfg",
        type=float,
        default=None,
        help="CFG (default: render.image_gen.comfyui.cfg or 5.5)",
    )
    ap.add_argument(
        "--width",
        type=int,
        default=None,
        help="Latent width (default: render.image_gen.comfyui.width or 1344)",
    )
    ap.add_argument(
        "--height",
        type=int,
        default=None,
        help="Latent height (default: render.image_gen.comfyui.height or 768)",
    )
    ap.add_argument("--language", choices=["zh", "en"], default="zh", help="Prompt language: zh=Chinese (default), en=English")
    ap.add_argument(
        "--max-wait-sec",
        type=int,
        default=3600,
        help="Max wait per image attempt (Qwen 1920p can exceed 15–25min; default 3600s)",
    )
    ap.add_argument("--retries", type=int, default=2, help="Retries with adaptive downgrade")
    ap.add_argument(
        "--use-storyboard",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Inject storyboard scene context into image prompt (default from merged config)",
    )
    ap.add_argument(
        "--max-voiceover-chars",
        type=int,
        default=None,
        help="Max chars used from scene voiceover in prompt context (default from merged config)",
    )
    ap.add_argument(
        "--max-slides",
        type=int,
        default=None,
        metavar="N",
        help="Process at most N slides (slide_number>=1, in JSON order); omit for all",
    )
    ap.add_argument(
        "--typography",
        choices=["overlay_only", "in_image_print"],
        default=None,
        help="overlay_only=无字底图叠 PPT；in_image_print=图内印刷体提示（默认读 run.yaml/defaults）",
    )
    ap.add_argument(
        "--allow-in-image-text",
        action="store_true",
        help="等价于 --typography in_image_print（兼容旧参数）",
    )
    ap.add_argument("--dry-run", action="store_true", help="Only build prompts, do not call ComfyUI")
    ap.add_argument(
        "--dump-prompts",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Write built prompts to assets/prompt_debug.json (default from merged config)",
    )
    args = ap.parse_args()
    
    run_dir = Path(args.run_dir).resolve()
    output_dir = Path(args.output_dir) if args.output_dir else run_dir / "assets" / "images"
    output_dir.mkdir(parents=True, exist_ok=True)

    image_gen_cfg = load_merged_image_gen(run_dir)
    prompt_ctx_cfg = load_merged_image_prompt_context(run_dir)
    comfy_cfg = image_gen_cfg.get("comfyui") if isinstance(image_gen_cfg.get("comfyui"), dict) else {}
    steps_eff = int(args.steps) if args.steps is not None else int(comfy_cfg.get("steps", 32))
    cfg_eff = float(args.cfg) if args.cfg is not None else float(comfy_cfg.get("cfg", 5.5))
    width_eff = int(args.width) if args.width is not None else int(comfy_cfg.get("width", 1344))
    height_eff = int(args.height) if args.height is not None else int(comfy_cfg.get("height", 768))
    typography_mode = resolve_typography_mode(image_gen_cfg, args)
    if typography_mode == "in_image_print":
        max_pos_chars = int(
            comfy_cfg.get("max_positive_chars_typography") or comfy_cfg.get("max_positive_chars") or 1100
        )
        neg_eff = str(comfy_cfg.get("negative_prompt_typography", "")).strip()
    else:
        max_pos_chars = int(comfy_cfg.get("max_positive_chars", 960))
        neg_eff = str(comfy_cfg.get("negative_prompt", "")).strip()
    sampler_eff = str(comfy_cfg.get("sampler_name", "euler")).strip() or "euler"
    sched_eff = str(comfy_cfg.get("scheduler", "normal")).strip() or "normal"
    if os.environ.get("IMAGE_GEN_FORCE_HD", "").strip() in ("1", "true", "yes"):
        width_eff, height_eff = 1920, 1080

    style_profile = args.style_profile or str(image_gen_cfg.get("style_profile") or "visual_assets")
    use_storyboard = bool(prompt_ctx_cfg.get("enabled", True)) if args.use_storyboard is None else bool(args.use_storyboard)
    narrative_context = bool(prompt_ctx_cfg.get("enabled", True))
    max_voiceover_chars = int(prompt_ctx_cfg.get("max_voiceover_chars", 220)) if args.max_voiceover_chars is None else int(args.max_voiceover_chars)
    dump_prompts = bool(prompt_ctx_cfg.get("dump_prompts", True)) if args.dump_prompts is None else bool(args.dump_prompts)
    auto_prepare_camera = bool(prompt_ctx_cfg.get("auto_prepare_camera_template", False))

    if auto_prepare_camera:
        try:
            rep = apply_camera_templates(run_dir, write=True)
            print(
                "Auto camera template: "
                f"slides+{rep.get('updated_slides', 0)}, scenes+{rep.get('updated_scenes', 0)}"
            )
        except Exception as exc:
            print(f"Auto camera template skipped: {exc}")
    
    slides = load_slides_json(run_dir)
    scene_map = load_storyboard_scene_map(run_dir) if use_storyboard else {}
    print(f"Loaded {len(slides)} slides")
    print(f"Using OFFICIAL Qwen Image workflow:")
    print(f"  - CLIPLoader: qwen_2.5_vl_7b_fp8_scaled")
    print(f"  - VAELoader: qwen_image_vae")
    print(f"  - CheckpointLoader: qwen_image_fp8_e4m3fn")
    print(f"  - EmptySD3LatentImage (key!)")
    print(
        f"Settings: {width_eff}x{height_eff}, steps={steps_eff}, cfg={cfg_eff}, "
        f"sampler={sampler_eff}/{sched_eff}, max_positive_chars={max_pos_chars}"
    )
    print(f"Style profile: {style_profile}")
    if use_storyboard:
        print(f"Storyboard context enabled: matched {len(scene_map)} scenes")
    print(f"Narrative/camera LLM (image_prompt_context.enabled): {narrative_context}")
    print(f"Typography mode: {typography_mode}")
    
    assets = []
    prompt_debug_rows = []
    generated = skipped = failed = 0
    
    slide_budget_used = 0
    for slide in slides:
        n = int(slide.get("slide_number", 0))
        if n < 1:
            continue
        if args.max_slides is not None and slide_budget_used >= args.max_slides:
            break
        slide_budget_used += 1

        filename = f"slide_{n:02d}.png"
        output_path = output_dir / filename
        
        if args.skip_existing and output_path.exists():
            print(f"\nSkip: {filename}")
            skipped += 1
            h = hashlib.sha256(output_path.read_bytes()).hexdigest()
            assets.append({
                "asset_id": f"{style_profile}-{n:02d}",
                "slide_number": n,
                "slide_id": slide.get("slide_id", f"slide-{n:02d}"),
                "path": f"assets/images/slide_{n:02d}.png",
                "file_hash": h, "proof_hash": h,
                "retrieval_method": "comfyui_qwen_official",
                "render_source_profile": style_profile,
                "source": f"comfyui:{args.comfyui_host}:{args.comfyui_port}",
                "license": "synthetic_render", "status": "final",
                "used_by_slide": [slide.get("slide_id")],
                "style": "写实美食摄影 (Qwen Image Official)"
            })
            continue
        
        slide_ref = str(slide.get("slide_id", f"S{n:02d}"))
        scene = scene_map.get(slide_ref)
        prompt_full = build_image_prompt(
            slide,
            language=args.language,
            style_profile=style_profile,
            scene=scene,
            max_voiceover_chars=max_voiceover_chars,
            typography_mode=typography_mode,
            narrative_context=narrative_context,
        )
        prompt_clip, was_trimmed = trim_positive_prompt_for_clip(prompt_full, max_pos_chars)
        row = {
            "slide_number": n,
            "slide_id": slide_ref,
            "scene_used": bool(scene),
            "title": slide.get("title", ""),
            "prompt": prompt_full,
            "positive_sent_to_comfyui": prompt_clip,
            "positive_clip_trimmed": was_trimmed,
        }
        prompt_debug_rows.append(row)

        print(f"\n[{n:02d}] {slide.get('title', '')[:40]}")
        print(f"  Language: {'中文 (Chinese)' if args.language == 'zh' else 'English'}")
        print(f"  Prompt: {prompt_clip[:80]}...")

        if args.dry_run:
            skipped += 1
            continue
        
        path = submit_to_comfyui(
            prompt_text=prompt_clip,
            output_dir=output_dir,
            filename=filename,
            seed=42 + n,
            steps=steps_eff,
            cfg=cfg_eff,
            width=width_eff,
            height=height_eff,
            comfyui_host=args.comfyui_host,
            comfyui_port=args.comfyui_port,
            max_wait=args.max_wait_sec,
            retries=args.retries,
            negative_prompt=neg_eff or None,
            sampler_name=sampler_eff,
            scheduler=sched_eff,
        )
        
        if path:
            generated += 1
            h = hashlib.sha256(output_path.read_bytes()).hexdigest()
            assets.append({
                "asset_id": f"{style_profile}-{n:02d}",
                "slide_number": n, "slide_id": slide.get("slide_id", f"slide-{n:02d}"),
                "path": f"assets/images/slide_{n:02d}.png",
                "file_hash": h, "proof_hash": h,
                "retrieval_method": "comfyui_qwen_official",
                "render_source_profile": style_profile,
                "source": f"comfyui:{args.comfyui_host}:{args.comfyui_port}",
                "license": "synthetic_render", "status": "final",
                "used_by_slide": [slide.get("slide_id")],
                "style": "写实美食摄影 (Qwen Image Official)"
            })
        else:
            failed += 1
    
    # Manifest
    manifest = {
        "run_id": run_dir.name,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "note": (
            f"ComfyUI Qwen Image OFFICIAL workflow; EmptySD3LatentImage; "
            f"{width_eff}x{height_eff}; steps={steps_eff}; cfg={cfg_eff}; typography={typography_mode}"
        ),
        "assets": assets,
        "render_source_profile": style_profile,
        "backend": args.backend,
        "model": "qwen_image_fp8_e4m3fn",
        "clip": "qwen_2.5_vl_7b_fp8_scaled",
        "vae": "qwen_image_vae",
        "workflow": "official",
        "stats": {"total": len(slides), "generated": generated, "skipped": skipped, "failed": failed}
    }
    
    (run_dir / "assets" / "asset_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    if dump_prompts:
        (run_dir / "assets" / "prompt_debug.json").write_text(
            json.dumps(
                {
                    "run_id": run_dir.name,
                    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                    "style_profile": style_profile,
                    "use_storyboard": bool(use_storyboard),
                    "max_voiceover_chars": max_voiceover_chars,
                    "typography_mode": typography_mode,
                    "comfyui_effective": {
                        "width": width_eff,
                        "height": height_eff,
                        "steps": steps_eff,
                        "cfg": cfg_eff,
                        "sampler_name": sampler_eff,
                        "scheduler": sched_eff,
                        "max_positive_chars": max_pos_chars,
                    },
                    "rows": prompt_debug_rows,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    
    print(f"\n{'='*60}")
    print(f"Done! Generated: {generated}, Skipped: {skipped}, Failed: {failed}")
    print(f"{'='*60}")
    
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
