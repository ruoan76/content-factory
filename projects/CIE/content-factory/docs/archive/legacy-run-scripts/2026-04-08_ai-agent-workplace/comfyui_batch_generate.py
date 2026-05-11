#!/usr/bin/env python3
"""
ComfyUI Qwen-Image 20B 批量生成脚本
用于生成 PPT 所需的 25 页配图

使用方法：
1. 确保 ComfyUI 已安装并运行
2. 确保 Qwen-Image 20B 模型已下载
3. 运行此脚本：python3 comfyui_batch_generate.py
"""

import json
import requests
import time
import urllib.parse
from pathlib import Path

# ========== 配置区域 ==========
# ComfyUI 桌面版默认常为 8000；独立 main.py 默认多为 8188
COMFYUI_SERVER = "http://127.0.0.1:8000"
OUTPUT_DIR = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace/assets/model_images_v5")
PROMPTS_FILE = Path("/Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace/assets/model_prompts_zh.json")

# 图像生成参数
IMAGE_WIDTH = 1024
IMAGE_HEIGHT = 768
STEPS = 20  # 生成步数（20-30 效果较好）
CFG_SCALE = 7.5  # 提示词相关性
SEED = -1  # -1 表示随机种子
NEGATIVE_PROMPT = "low quality, blurry, distorted, ugly, deformed"
UNET_NAME = "qwen_image_fp8_e4m3fn.safetensors"
CLIP_NAME = "qwen_2.5_vl_7b_fp8_scaled.safetensors"
VAE_NAME = "qwen_image_vae.safetensors"

# ========== ComfyUI 工作流定义 ==========
def create_qwen_workflow(prompt_text, width, height, seed, filename_prefix="slide"):
    """Qwen-Image：UNETLoader + CLIPLoader(type=qwen_image) + VAELoader（与官方模板一致）"""
    seed_val = seed if seed != -1 else int(time.time() * 1000) % (2**32)
    return {
        "1": {
            "class_type": "UNETLoader",
            "inputs": {"unet_name": UNET_NAME, "weight_dtype": "default"},
        },
        "2": {
            "class_type": "CLIPLoader",
            "inputs": {"clip_name": CLIP_NAME, "type": "qwen_image"},
        },
        "3": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": VAE_NAME},
        },
        "4": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": prompt_text, "clip": ["2", 0]},
        },
        "5": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": NEGATIVE_PROMPT, "clip": ["2", 0]},
        },
        "6": {
            "class_type": "EmptySD3LatentImage",
            "inputs": {"width": width, "height": height, "batch_size": 1},
        },
        "7": {
            "class_type": "KSampler",
            "inputs": {
                "seed": seed_val,
                "steps": STEPS,
                "cfg": CFG_SCALE,
                "sampler_name": "euler",
                "scheduler": "normal",
                "denoise": 1.0,
                "model": ["1", 0],
                "positive": ["4", 0],
                "negative": ["5", 0],
                "latent_image": ["6", 0],
            },
        },
        "8": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["7", 0], "vae": ["3", 0]},
        },
        "9": {
            "class_type": "SaveImage",
            "inputs": {"filename_prefix": filename_prefix, "images": ["8", 0]},
        },
    }

def queue_prompt(workflow):
    """提交工作流到 ComfyUI"""
    try:
        response = requests.post(
            f"{COMFYUI_SERVER}/prompt",
            json={"prompt": workflow}
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        print(f"错误：无法连接到 ComfyUI 服务器 ({COMFYUI_SERVER})")
        print("请确保 ComfyUI 正在运行")
        return None
    except Exception as e:
        print(f"提交工作流失败：{e}")
        return None

def get_history(prompt_id):
    """获取生成历史"""
    try:
        response = requests.get(f"{COMFYUI_SERVER}/history/{prompt_id}")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"获取历史失败：{e}")
        return None

def wait_for_completion(prompt_id, timeout=600):
    """等待生成完成（返回 history 条目或 None）"""
    print(f"等待生成完成 (最多 {timeout} 秒)...")
    start_time = time.time()

    while time.time() - start_time < timeout:
        history = get_history(prompt_id)
        if history and prompt_id in history:
            result = history[prompt_id]
            if result.get("outputs"):
                print("✓ 生成完成")
                return result
            st = result.get("status") or {}
            if st.get("status_str") == "error":
                print("✗ 队列报错:", json.dumps(result, ensure_ascii=False)[:800])
                return None
        time.sleep(2)

    print("✗ 超时")
    return None


def download_first_output_image(result_entry, output_path: Path) -> bool:
    """从 history 的 outputs 里取第一张图，经 /view 写入 output_path。"""
    outputs = (result_entry or {}).get("outputs") or {}
    for _node_id, node_out in outputs.items():
        for im in node_out.get("images") or []:
            fn = im.get("filename")
            if not fn:
                continue
            sub = im.get("subfolder", "")
            typ = im.get("type", "output")
            qs = urllib.parse.urlencode(
                {"filename": fn, "subfolder": sub, "type": typ}
            )
            url = f"{COMFYUI_SERVER}/view?{qs}"
            r = requests.get(url, timeout=300)
            r.raise_for_status()
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(r.content)
            print(f"  图片已保存到：{output_path}")
            return True
    print("  ✗ 未在 outputs 中找到图片")
    return False

def main():
    print("=" * 60)
    print("ComfyUI Qwen-Image 20B 批量生成工具")
    print("=" * 60)
    
    # 检查 ComfyUI 连接
    print("\n[1/5] 检查 ComfyUI 服务器...")
    try:
        response = requests.get(f"{COMFYUI_SERVER}/system_stats", timeout=5)
        if response.status_code == 200:
            print(f"✓ 已连接到 ComfyUI: {COMFYUI_SERVER}")
        else:
            print(f"✗ ComfyUI 响应异常：{response.status_code}")
            return
    except requests.exceptions.ConnectionError:
        print(f"✗ 无法连接到 ComfyUI: {COMFYUI_SERVER}")
        print("\n请确保：")
        print("1. ComfyUI 已安装")
        print("2. ComfyUI 正在运行")
        print("3. 服务器地址正确 (桌面版常见 8000，独立运行常见 8188)")
        return
    
    # 加载提示词
    print("\n[2/5] 加载提示词...")
    if not PROMPTS_FILE.exists():
        print(f"✗ 提示词文件不存在：{PROMPTS_FILE}")
        return
    
    prompts = json.loads(PROMPTS_FILE.read_text())
    print(f"✓ 加载了 {len(prompts)} 个提示词")
    
    # 创建输出目录
    print("\n[3/5] 准备输出目录...")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"✓ 输出目录：{OUTPUT_DIR}")
    
    # 批量生成
    print("\n[4/5] 开始批量生成...")
    print(f"参数：{IMAGE_WIDTH}x{IMAGE_HEIGHT}, {STEPS}步，CFG={CFG_SCALE}")
    print("-" * 60)
    
    success_count = 0
    fail_count = 0
    
    for i, p in enumerate(prompts, start=1):
        slide_id = p['slide_id']
        prompt_text = p['prompt_zh']
        output_file = OUTPUT_DIR / f"{slide_id}.png"
        
        print(f"\n[{i}/{len(prompts)}] 生成 {slide_id}...")
        print(f"  提示词：{prompt_text[:60]}...")
        
        prefix = slide_id.replace("-", "_")
        workflow = create_qwen_workflow(
            prompt_text, IMAGE_WIDTH, IMAGE_HEIGHT, SEED, filename_prefix=prefix
        )

        result = queue_prompt(workflow)
        if not result:
            fail_count += 1
            print(f"  ✗ 提交失败")
            continue

        prompt_id = result.get("prompt_id")
        if not prompt_id:
            fail_count += 1
            print(f"  ✗ 未返回 prompt_id")
            continue

        done = wait_for_completion(prompt_id, timeout=900)
        if not done:
            fail_count += 1
            continue
        if download_first_output_image(done, output_file):
            success_count += 1
        else:
            fail_count += 1
    
    # 总结
    print("\n" + "=" * 60)
    print(f"[5/5] 生成完成！")
    print(f"成功：{success_count}/{len(prompts)}")
    print(f"失败：{fail_count}/{len(prompts)}")
    print(f"输出目录：{OUTPUT_DIR}")
    print("=" * 60)
    
    if fail_count > 0:
        print("\n失败的页面可以单独重试")

if __name__ == "__main__":
    main()
