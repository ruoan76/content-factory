# `optimize_render_workflow.py` 使用说明

**定位**: 图像渲染优化**配置生成器**（非直接生成工具）

---

## 🎯 核心功能

这个工具的作用是：
1. **生成优化配置文件** (`image_gen_optimized_config.json`)
2. **提供增强文字提示词构建函数**
3. **提供 ComfyUI 工作流优化函数**
4. **提供 PIL 文字叠加备用方案**

**不做什么**：
- ❌ 不直接生成图像
- ❌ 不调用 ComfyUI
- ❌ 不替代 `batch_generate.py`

---

## 📋 调用场景

### 场景 1：启动新 Run 时（推荐）

**时机**: 创建新 run 目录后，第一次图像生成前

**目的**: 为该 run 生成专属优化配置

```bash
# 1. 创建 run 目录
mkdir -p runs/2026-04-15-new-project

# 2. 生成优化配置
python tools/image/optimize_render_workflow.py \
  --run-dir runs/2026-04-15-new-project

# 3. 查看生成的配置
cat runs/2026-04-15-new-project/image_gen_optimized_config.json

# 4. 使用优化配置生成图像
python tools/image/batch_generate.py \
  --run-dir runs/2026-04-15-new-project
```

**输出**:
```
✅ 优化配置已生成：runs/2026-04-15-new-project/image_gen_optimized_config.json
📊 关键优化:
   - 分辨率：1920x1080
   - 采样步数：50
   - CFG: 7.5
   - 文字增强：True
```

---

### 场景 2：测试不同参数组合

**时机**: 想要对比不同参数效果时

**目的**: 快速生成多套配置，对比测试

```bash
# 方案 A：高质量版
python tools/image/optimize_render_workflow.py \
  --run-dir runs/test-high-quality

# 手动修改配置
# steps: 60, cfg: 8.0, width: 2048

# 方案 B：平衡版
python tools/image/optimize_render_workflow.py \
  --run-dir runs/test-balanced

# 手动修改配置
# steps: 50, cfg: 7.5, width: 1920

# 方案 C：快速版
python tools/image/optimize_render_workflow.py \
  --run-dir runs/test-fast

# 手动修改配置
# steps: 35, cfg: 6.0, width: 1600
```

---

### 场景 3：程序化调用（集成到其他工具）

**时机**: 在其他 Python 脚本中需要优化配置时

**目的**: 作为库函数调用

```python
from tools.image.optimize_render_workflow import (
    create_optimized_workflow_config,
    build_enhanced_typography_prompt,
    optimize_comfyui_workflow_for_text
)
from pathlib import Path

# 用法 1：生成配置
run_dir = Path("runs/2026-04-15-test")
config = create_optimized_workflow_config(run_dir)
print(f"配置已生成：{config['image_gen']['resolution']}")

# 用法 2：构建增强提示词
slide_brief = "决策流程图，三个方向分支"
key_text = ["升学", "就业", "转行"]
enhanced_prompt = build_enhanced_typography_prompt(
    slide_brief=slide_brief,
    key_text_elements=key_text,
    typography_mode="in_image_print"
)
print(f"增强提示词：{enhanced_prompt[:100]}...")

# 用法 3：优化 ComfyUI 工作流
workflow = {...}  # 你的 ComfyUI 工作流
optimized = optimize_comfyui_workflow_for_text(workflow)
```

---

### 场景 4：PIL 文字叠加（备用方案）

**时机**: 当 ComfyUI 生成文字效果不佳时

**目的**: 使用 PIL 在底图上添加文字（100% 准确）

```python
from tools.image.optimize_render_workflow import generate_text_overlay_with_pil
from pathlib import Path

# 底图路径
base_img = Path("runs/test/assets/images/slide_02_base.png")

# 文字元素
text_elements = [
    {
        "text": "决策框架",
        "position": (100, 100),
        "font_size": 72,
        "color": (0, 0, 0),  # RGB 黑色
        "align": "left"
    },
    {
        "text": "• 升学",
        "position": (100, 200),
        "font_size": 48,
        "color": (26, 26, 26),
        "align": "left"
    }
]

# 生成带文字的图像
output = generate_text_overlay_with_pil(
    base_image_path=base_img,
    text_elements=text_elements,
    output_path=Path("runs/test/assets/images/slide_02_final.png")
)
print(f"文字叠加完成：{output}")
```

---

## 🔄 与 batch_generate.py 的配合

### 完整流程

```
1. 创建 run 目录
   ↓
2. [可选] 运行 optimize_render_workflow.py 生成优化配置
   ↓
3. 运行 batch_generate.py 生成图像
   ↓
   - batch_generate.py 自动读取：
     a) run/image_gen_optimized_config.json（如有）
     b) config/defaults.yaml（默认配置）
     c) 命令行参数（最高优先级）
   ↓
4. 输出最终图像
```

### 配置优先级

```
命令行参数 > run 级优化配置 > defaults.yaml > 内置默认值
```

**示例**：
```bash
# 使用 run 级优化配置（推荐）
python tools/image/batch_generate.py \
  --run-dir runs/2026-04-15-test

# 命令行参数覆盖优化配置
python tools/image/batch_generate.py \
  --run-dir runs/2026-04-15-test \
  --steps 60 --cfg 8.0  # 覆盖优化配置的 steps=50, cfg=7.5
```

---

## 📊 配置文件结构

生成的 `image_gen_optimized_config.json` 包含：

```json
{
  "run_id": "2026-04-15-test",
  "output_dir": "runs/2026-04-15-test/assets/images",
  "image_gen": {
    "backend": "comfyui",
    "resolution": {
      "width": 1920,
      "height": 1080
    },
    "quality": {
      "steps": 50,
      "cfg": 7.5,
      "sampler": "euler"
    },
    "typography": {
      "mode": "in_image_print",
      "enhanced": true,
      "max_chars_per_line": 20,
      "min_font_size": 48
    }
  },
  "text_overlay": {
    "enabled": false,  // 设为 true 启用 PIL 文字叠加
    "font": "PingFang SC",
    "min_size": 48,
    "color": "#1a1a1a",
    "shadow": true
  },
  "post_process": {
    "sharpen": true,
    "contrast_enhance": true,
    "noise_reduction": true
  }
}
```

---

## 🎯 最佳实践

### ✅ 推荐用法

1. **每个新 run 都生成优化配置**
   ```bash
   python tools/image/optimize_render_workflow.py \
     --run-dir runs/$(date +%Y-%m-%d)-new-run
   ```

2. **对比测试时生成多套配置**
   ```bash
   for quality in high balanced fast; do
     python tools/image/optimize_render_workflow.py \
       --run-dir runs/test-$quality
   done
   ```

3. **程序化调用时使用函数接口**
   ```python
   from tools.image.optimize_render_workflow import create_optimized_workflow_config
   config = create_optimized_workflow_config(Path("runs/my-run"))
   ```

### ❌ 避免用法

1. **不要直接运行而不生成配置**
   ```bash
   # ❌ 错误：运行了但没使用配置
   python tools/image/optimize_render_workflow.py --run-dir runs/test
   # 忘记后续步骤
   python tools/image/batch_generate.py --run-dir runs/test
   ```

2. **不要在 batch_generate 后运行**
   ```bash
   # ❌ 顺序错误
   python tools/image/batch_generate.py --run-dir runs/test
   python tools/image/optimize_render_workflow.py --run-dir runs/test  # 太晚了
   ```

---

## 🔧 进阶用法

### 自定义优化参数

修改 `optimize_render_workflow.py` 中的 `OPTIMIZED_CONFIG`：

```python
OPTIMIZED_CONFIG = {
    # 超高质量（适合关键图像）
    "width": 2048,
    "height": 1152,
    "steps": 60,
    "cfg": 8.0,
    
    # 或快速模式
    # "width": 1600,
    # "height": 900,
    # "steps": 35,
    # "cfg": 6.0,
}
```

### 集成到自动化流程

```python
#!/usr/bin/env python3
"""自动化图像生成流程"""

from pathlib import Path
from tools.image.optimize_render_workflow import create_optimized_workflow_config
from tools.image.batch_generate import batch_generate_skill

def auto_generate(run_id: str):
    run_dir = Path(f"runs/{run_id}")
    
    # 1. 生成优化配置
    config = create_optimized_workflow_config(run_dir)
    
    # 2. 执行图像生成
    result = batch_generate_skill(run_dir)
    
    # 3. 输出报告
    print(f"✅ {run_id} 完成")
    print(f"   配置：{config['image_gen']['resolution']}")
    print(f"   生成：{result['images_generated']} 张")

if __name__ == "__main__":
    auto_generate("2026-04-15-auto-test")
```

---

## 📞 常见问题

### Q: 必须运行这个工具吗？

**A**: 不是必须的。优化配置已写入 `defaults.yaml`，不运行也会使用优化参数。

**但建议运行**，因为：
- 生成 run 级专属配置
- 可以针对特定 run 定制参数
- 方便对比测试

### Q: 运行后如何验证配置生效？

**A**: 查看生成的 JSON 文件：
```bash
cat runs/your-run/image_gen_optimized_config.json
```

检查 `batch_generate.py` 输出日志，会显示使用的配置。

### Q: 可以同时使用多个配置吗？

**A**: 可以。为不同 run 生成不同配置：
```bash
python tools/image/optimize_render_workflow.py --run-dir runs/run-A
python tools/image/optimize_render_workflow.py --run-dir runs/run-B
# 每个 run 使用自己的配置
```

---

**最后更新**: 2026-04-15  
**状态**: ✅ 已部署
