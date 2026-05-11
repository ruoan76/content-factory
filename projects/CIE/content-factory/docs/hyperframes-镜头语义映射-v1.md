# HyperFrames 镜头语义映射（v1）

## 1. 目的

把当前 `storyboards/storyboard.json` 的镜头语义字段，稳定映射到 HyperFrames 动画参数，保证：
- 与现有 `compose.py` 镜头语言一致；
- 可在 F 阶段无缝切换 `renderer=hyperframes`；
- 可被 QC 约束与复现。

## 2. 输入字段（现有）

来自每个 scene：
- `camera`: `static` | `pan` | `zoom_in`
- `motion_intensity`: `low` | `medium` | `high`
- `duration_sec`: 场景时长（秒）
- `scene_type`: `diagram` | `data_viz` | `metaphor`（可扩展）

## 3. 核心映射规则（v1）

### 3.1 camera -> animation preset

- `static`
  - 目标：信息稳定展示
  - 动画：无位移，缩放固定 `scale=1.00`
  - easing：`linear`

- `pan`
  - 目标：横向扫视，增强动势
  - 动画：`translateX(0 -> -pan_px)`，`scale=1.06~1.10`
  - easing：`linear`

- `zoom_in`
  - 目标：聚焦强调
  - 动画：`scale(1.00 -> 1.10~1.16)`，无平移
  - easing：`power1.out`

### 3.2 motion_intensity -> 参数幅度

- `low`
  - `pan_px = 28~44`
  - `zoom_delta = 0.05~0.08`

- `medium`
  - `pan_px = 45~70`
  - `zoom_delta = 0.09~0.13`

- `high`
  - `pan_px = 71~100`
  - `zoom_delta = 0.14~0.18`

### 3.3 duration_sec -> 速度归一化

原则：时长变，镜头语言不变（只调速度，不改幅度）。

建议：
- `pan_speed = pan_px / duration_sec`
- `zoom_rate = zoom_delta / duration_sec`
- 若 `duration_sec < 4`：强制降为 `static`（避免眩晕）

## 4. scene_type 修正因子（可选但建议）

在 camera 映射后应用修正：

- `data_viz`
  - 默认降一档强度（保证可读性）
  - `high -> medium`, `medium -> low`

- `diagram`
  - 保持原强度

- `metaphor`
  - 保持或升半档（上限不超过 `high`）

## 5. HyperFrames 参数模板（实现参考）

每个 scene 生成一个容器层：
- `data-start = audio_alignment.start_sec`
- `data-duration = duration_sec`

并附加动画参数（建议写到 style 或 data attrs）：
- `data-cam`
- `data-intensity`
- `data-pan-px`
- `data-zoom-start`
- `data-zoom-end`
- `data-ease`

## 6. 默认值与降级策略（必须实现）

- camera 非法值 -> `static`
- motion_intensity 缺失 -> `medium`
- duration_sec 缺失或 <= 0 -> 场景报错并阻塞渲染
- 素材缺失：
  - 使用占位图并打 warning
  - 在 `scene_asset_map.json` 标记 `retrieval_method=fallback_placeholder`

## 7. QA 校验点（F 阶段扩展建议）

新增 `qc/F_camera_mapping_report.json`：
- 每场景输入字段合法性
- 实际应用的 camera preset
- 最终幅度参数（pan_px / zoom_delta）
- 降级次数（非法字段、短时长降级、素材缺失降级）

判定建议：
- blocker：`duration_sec` 非法、全部场景都降级失败
- warning：单场景降级到 placeholder 或 static

## 8. v1 范围约束（避免过度设计）

v1 只支持：
- `static` / `pan` / `zoom_in`
- 单层素材（图或短视频）+ 基础字幕层
- 不做复杂 3D、遮罩转场、粒子特效

## 9. v2 扩展方向（后续）

- 新增 `zoom_out` / `dolly_in` / `parallax`
- scene 内关键帧（分段镜头）
- 基于口播节奏自动打点（句级 emphasis）
- 按 `scene_type` 自动匹配转场风格

## 10. 最小示例（伪代码）

```python
def map_camera(scene):
    cam = scene.get("camera", "static")
    intensity = scene.get("motion_intensity", "medium")
    dur = float(scene["duration_sec"])
    if dur < 4:
        cam = "static"

    if scene.get("scene_type") == "data_viz":
        intensity = {"high": "medium", "medium": "low"}.get(intensity, intensity)

    if cam == "pan":
        pan_px = {"low": 36, "medium": 58, "high": 84}[intensity]
        return {"cam": "pan", "pan_px": pan_px, "scale_start": 1.06, "scale_end": 1.06, "ease": "linear"}
    if cam == "zoom_in":
        zd = {"low": 0.07, "medium": 0.11, "high": 0.16}[intensity]
        return {"cam": "zoom_in", "pan_px": 0, "scale_start": 1.00, "scale_end": 1.00 + zd, "ease": "power1.out"}
    return {"cam": "static", "pan_px": 0, "scale_start": 1.00, "scale_end": 1.00, "ease": "linear"}
```
