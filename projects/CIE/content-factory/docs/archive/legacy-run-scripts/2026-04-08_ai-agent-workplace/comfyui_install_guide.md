# ComfyUI + Qwen-Image 20B 安装指南

## 快速开始（10 分钟）

### 步骤 1：下载 ComfyUI 桌面版

访问：**https://www.comfy.org/download**

点击 **"Download for macOS"** 按钮

### 步骤 2：安装

1. 打开下载的 `.dmg` 文件
2. 将 ComfyUI 拖拽到 **Applications** 文件夹
3. 首次运行：右键点击 → **打开**（macOS 安全限制）

### 步骤 3：配置 Qwen-Image 20B

1. 打开 ComfyUI
2. 点击左侧边栏的 **📁 Templates** 图标
3. 选择 **Browse Templates** → **Image** → **Qwen Image**
4. 首次使用会自动下载模型：
   - 模型大小：约 20GB
   - 下载时间：30-60 分钟（取决于网速）
   - 存放位置：`~/Library/Application Support/ComfyUI/models/`

### 步骤 4：测试生成

1. 在提示词框输入：`一只可爱的小猫，高清，专业摄影`
2. 点击 **Queue** 按钮
3. 等待 30-60 秒，查看生成的图片

---

## 批量生成 PPT 图片（30 分钟）

### 前置条件

- ✅ ComfyUI 已安装并运行
- ✅ Qwen-Image 20B 模型已下载完成
- ✅ 已测试单张图片生成成功

### 运行批量脚本

```bash
# 1. 确保 ComfyUI 正在运行
# 2. 打开终端，进入脚本目录
cd /Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace/scripts

# 3. 运行批量生成脚本
python3 comfyui_batch_generate.py
```

### 预期输出

```
============================================================
ComfyUI Qwen-Image 20B 批量生成工具
============================================================

[1/5] 检查 ComfyUI 服务器...
✓ 已连接到 ComfyUI: http://127.0.0.1:8188

[2/5] 加载提示词...
✓ 加载了 25 个提示词

[3/5] 准备输出目录...
✓ 输出目录：.../model_images_v5

[4/5] 开始批量生成...
参数：1024x768, 20 步，CFG=7.5
------------------------------------------------------------

[1/25] 生成 slide-01...
  提示词：中文商务插图。主题：AI Agent 改写 2026 工作方式...
  等待生成完成 (最多 300 秒)...
  ✓ 生成完成
  图片已保存到：.../slide-01.png

...

[25/25] 生成 slide-25...
  ✓ 生成完成

============================================================
[5/5] 生成完成！
成功：25/25
失败：0/25
输出目录：.../model_images_v5
============================================================
```

---

## 故障排查

### 问题 1：无法连接到 ComfyUI

**错误信息**：`无法连接到 ComfyUI 服务器`

**解决方法**：
1. 确保 ComfyUI 正在运行
2. 检查服务器地址是否正确（默认：`http://127.0.0.1:8188`）
3. 在 ComfyUI 设置中确认 API 端口

### 问题 2：模型未找到

**错误信息**：`Model not found: qwen_image_fp8_e4m3fn.safetensors`

**解决方法**：
1. 在 ComfyUI 中重新加载 Qwen Image 模板
2. 等待模型下载完成
3. 刷新浏览器或重启 ComfyUI

### 问题 3：生成速度慢

**优化建议**：
1. 减少生成步数（从 20 改为 15）
2. 使用蒸馏版模型（如果可用）
3. 关闭其他占用 GPU 的程序

---

## 高级配置

### 修改生成参数

编辑 `comfyui_batch_generate.py`：

```python
IMAGE_WIDTH = 1024      # 宽度
IMAGE_HEIGHT = 768      # 高度
STEPS = 20             # 步数（15-30）
CFG_SCALE = 7.5        # 提示词相关性（5-10）
SEED = -1              # -1=随机，固定值=可复现
```

### 使用 API 模式

ComfyUI 也支持命令行模式：

```bash
# 启动 ComfyUI 服务器
/Applications/ComfyUI.app/Contents/MacOS/ComfyUI --listen 127.0.0.1 --port 8188
```

---

## 资源链接

- **ComfyUI 官网**：https://www.comfy.org
- **Qwen-Image 文档**：https://docs.comfy.org/tutorials/image/qwen/qwen-image
- **ComfyUI Wiki**：https://comfyui-wiki.com
- **模型下载**：https://huggingface.co/Comfy-Org/Qwen-Image_ComfyUI

---

## 下一步

生成完成后，运行以下命令合成 PPT：

```bash
cd /Users/tianfch/.openclaw/workspace/projects/CIE/content-factory/runs/2026-04-08_ai-agent-workplace
python3 scripts/sync_images_to_pptx.py
```

这将把所有生成的图片嵌入到新的 PPT 文件中。
