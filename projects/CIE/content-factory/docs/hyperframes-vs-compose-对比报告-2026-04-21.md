# HyperFrames vs Compose 对比报告（2026-04-21）

## 1. 对比范围

- 目标 run：`runs/2026-04-21_honor-lightning-halfmarathon-breakthrough`
- 对比对象：
  - `compose`（现有 Python/ffmpeg 合成链路）
  - `hyperframes`（已接入真实 `npx hyperframes render` + 音轨回灌）
- 对比维度：可用性、协议一致性、渲染耗时、成片指标、风险项

## 2. 当前结论

- 两个后端都可产出有效成片并通过 `qa_gate --stage F`。
- `hyperframes` 链路已达到“可运行 + 可回退 + 可观测”状态。
- 在当前实现下，`hyperframes` 渲染耗时显著高于 `compose`，但镜头语言模板化能力更强。

## 3. 结果快照（Honor run）

### 3.1 HyperFrames（最新结果）

- 入口命令：`python3 tools/video/render.py --run-id 2026-04-21_honor-lightning-halfmarathon-breakthrough --renderer hyperframes`
- 运行状态：`ok=true`，`fallback_applied=false`
- F 质检：`passed=true`
- 成片指标：
  - 时长：`175.205s`
  - 分辨率：`1920x1080`
  - 编码：`h264 + aac`
  - 文件体积：`3.65MB`
- 语义对齐：
  - `video/video_manifest.json` 已包含 `renderer=hyperframes`
  - `qc/F_report.json` 已包含 `renderer=hyperframes`

### 3.2 Compose（同 run 历史基线）

- 来源：同 run 的 `video_manifest.json` 历史 compose 产物字段（`compose_timestamp`）
- 成片指标（历史）：  
  - 时长：`175.205s`
  - 分辨率：`1920x1080`
  - 编码：`h264 + aac`
  - 文件体积：`5.46MB`（后续被 hyperframes 产物覆盖）

## 4. 耗时观察（本次实施）

> 说明：当前为工程调试期实测，非严格压测环境。

- `compose`：约 1.5 分钟量级（此前多次在 90~110 秒区间完成）
- `hyperframes`：约 5~6 分钟量级（本次完整渲染 + 音轨回灌约 335 秒）

判断：
- 现阶段 `hyperframes` 耗时约为 `compose` 的 3x 左右。
- 主要耗时来自浏览器帧捕获与 CLI 初始化，不是音频回灌步骤。

## 5. 兼容性与流程影响

### 已解决

- 统一入口：`tools/video/render.py`（可按配置切换后端）
- 默认安全：`config/defaults.yaml` 固定 `video.renderer=compose`
- 失败回退：hyperframes 失败后自动回退 compose / 既有成片
- 运行态可观测：`state.json.video.renderer_runtime.*`

### 当前遗留

- HyperFrames 生成阶段仍存在非阻塞资源告警（日志中有 404/加载告警）
- `build_composition.py` 目前是 v1 模板，镜头参数映射还未细化到 GSAP 动画曲线层
- 真实视觉收益（主观质感）还需在多 run 对比确认

## 6. 是否可作为默认后端

当前建议：**暂不切默认**，保持：

- 默认：`compose`
- 白名单 run：显式 `run.yaml.video.renderer=hyperframes`

切默认的门槛建议：

1. 连续 5 个 run，F 阶段通过率与 compose 持平
2. hyperframes 渲染耗时降低到 compose 的 2x 以内
3. 404/非阻塞告警显著减少
4. 主观画面评分对比 compose 有稳定提升

## 7. 下一步优化建议

1. 在 `build_composition.py` 引入更细粒度镜头映射（按 `camera + motion_intensity + scene_type` 应用 GSAP 参数）。
2. 减少外链资源依赖（避免运行时网络因素导致渲染不稳定）。
3. 增加 `qc/F_camera_mapping_report.json`，把镜头映射可观测化并纳入回归。
4. 对 `demo_run` + 2 条真实 run 做固定脚本基准测试，形成周报化对比数据。
