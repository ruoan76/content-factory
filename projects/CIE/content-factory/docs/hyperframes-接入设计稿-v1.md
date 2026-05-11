# HyperFrames 接入设计稿（v1，最小改造）

## 1. 目标与边界

目标：在不改动 A-H 产物协议与 QC 机制的前提下，为 F 阶段新增一个 `hyperframes` 渲染后端，和现有 `compose.py` 并行可切换。

边界：
- 不替换 A/B/C/D/G/E/H 的输入输出契约。
- 不改 `qa_gate.py` 的阶段含义，仅扩展 F 内部执行实现。
- 先做 PoC（单 run、3-4 场景）再扩展到全量生产。

## 2. 当前链路复用点

现有可直接复用：
- `runs/<run_id>/storyboards/storyboard.json`（时间线真源）
- `runs/<run_id>/video/audio/audio_full.wav`（总音轨）
- `runs/<run_id>/video/captions.srt`（字幕）
- `runs/<run_id>/assets/asset_manifest.json`（素材映射）
- `tools/qa_gate.py --stage F`（结果门控）

结论：HyperFrames 只替换“渲染执行层”，不动“协议层 + 质检层”。

## 3. 目录与文件设计

新增目录：
- `tools/video/hyperframes/`
  - `build_composition.py`：把 run 目录产物转换为 HyperFrames composition
  - `render_hyperframes.sh`：调用 `npx hyperframes render`
  - `sync_manifest.py`：回填 `video/video_manifest.json` 与 `scene_asset_map.json`

run 侧新增中间产物：
- `runs/<run_id>/video/hyperframes/`
  - `index.html`（composition）
  - `assets/`（软链接或复制素材）
  - `render.log`

最终产物仍保持：
- `video/final_output.mp4`
- `video/captions.srt`
- `video/video_manifest.json`

## 4. 字段映射（核心）

`storyboard.json -> HyperFrames`
- `scene.slide_ref` -> 图像/视频素材选择键
- `scene.duration_sec` -> `data-duration`
- `audio_alignment.start_sec` -> `data-start`
- `scene.camera` / `motion_intensity` -> 动效模板参数（pan / zoom_in / static）
- `scene.voiceover` -> 仅用于字幕与校验，不直接驱动画面

`asset_manifest.json -> HyperFrames`
- `slide_id` 对齐 `scene.slide_ref`
- `path` -> HTML 中 `img/video src`
- `render_source_profile` -> 透传到 `scene_asset_map.json`

`captions.srt`
- v1 方案：仍由现有流水线生成，HyperFrames 仅负责烧录/外挂策略执行

## 5. 执行命令（建议）

以 `run_id=2026-04-21_honor-lightning-halfmarathon-breakthrough` 为例：

```bash
python3 tools/video/hyperframes/build_composition.py \
  --run-dir runs/2026-04-21_honor-lightning-halfmarathon-breakthrough

bash tools/video/hyperframes/render_hyperframes.sh \
  --run-dir runs/2026-04-21_honor-lightning-halfmarathon-breakthrough

python3 tools/video/hyperframes/sync_manifest.py \
  --run-dir runs/2026-04-21_honor-lightning-halfmarathon-breakthrough

python3 tools/qa_gate.py \
  --run-dir runs/2026-04-21_honor-lightning-halfmarathon-breakthrough \
  --stage F
```

## 6. 配置开关（最小）

在 `run.yaml` 新增：

```yaml
video:
  renderer: compose  # compose | hyperframes
```

在 `tools/video/compose.py` 或新增统一入口 `tools/video/render.py`：
- `renderer=compose`：走现有逻辑
- `renderer=hyperframes`：走 HyperFrames 三步（build -> render -> sync）

### 6.1 统一入口决策（拍板）

为避免实现分叉，v1 固定采用：
- 新增统一入口：`tools/video/render.py`
- `render.py` 按 `run.yaml.video.renderer` 分发到 `compose` 或 `hyperframes`
- `compose.py` 保持为现有后端实现，不直接承载分发逻辑

好处：
- 命令入口统一，便于 CI 与文档维护
- 新增后端不污染 `compose.py` 既有逻辑
- 回滚时只改配置，不改调用命令

## 6.2 F 协议对齐清单（必须一致）

HyperFrames 后端必须与现有 F 产物语义保持一致：

1. 必产物（路径固定）
   - `video/final_output.mp4`
   - `video/captions.srt`
   - `video/video_manifest.json`
   - `video/scene_asset_map.json`

2. `video_manifest.json` 最小字段
   - `run_id`
   - `timing_mode`
   - `outputs.pc.path`
   - `outputs.pc.captions_file`
   - `duration_sec`
   - `resolution`

3. `scene_asset_map.json` 最小字段（每 scene）
   - `scene_id`
   - `slide_ref`
   - `image_path`
   - `retrieval_method`
   - `render_source_profile`
   - `camera`
   - `motion_intensity`
   - `scene_type`
   - `duration_sec`

4. 失败语义
   - 缺关键输入（`storyboard.json` / `audio_full.wav`）-> 非 0 退出 + 阻塞 F
   - 仅单 scene 素材缺失 -> 使用 placeholder + warning（不直接阻塞）

## 6.3 字幕策略（v1 固定）

为保证 PoC 可比性，v1 固定单策略：
- 输出 sidecar：`video/captions.srt`
- 成片采用与现有链路一致的字幕处理（先不引入多策略分叉）
- 不在 v1 同时支持“外挂 + 烧录 + 软字幕”三种模式

## 6.4 默认配置优先级（固定）

为避免老 run 行为漂移，配置优先级固定为：

1. `run.yaml.video.renderer`（run 级显式配置，最高优先级）
2. `config/defaults.yaml.video.renderer`（全局默认）
3. 代码兜底值：`compose`

历史约束（v1 文档初稿，**已过期**；以仓库现行配置为准）：

- 初稿曾约定全局默认 `compose`、仅 PoC 用 `hyperframes`。
- **现行**：以 `config/defaults.yaml` 的 `video.renderer` 与 `run.yaml` 覆盖为准（当前默认可为 `hyperframes`）；未写 `video.renderer` 的 run 由 `render.py` 兜底解析。

## 6.5 统一入口职责边界

`tools/video/render.py` 负责：
- 解析 renderer 配置与优先级
- 执行后端（`compose` 或 `hyperframes`）
- 处理失败计数与自动回退状态
- 在日志中写入本次选用 renderer

后端脚本（`compose.py` / `hyperframes/*`）负责：
- 只做渲染与后端内部产物生成
- 返回明确退出码（0 成功，非 0 失败）
- 不做跨 run 的状态决策

## 6.6 F 报告语义对齐（必须）

为保证 `qa_gate --stage F` 的跨后端可比性，HyperFrames 后端产物进入 F 前，必须满足：

1. 保留 `qc/F_report.json` 语义一致
   - 必须包含：`stage`, `passed`, `blockers`, `warnings`, `metrics`
   - `metrics` 至少包含：`duration_sec`, `resolution`

2. 增加 renderer 标识（不破坏旧字段）
   - `renderer`: `compose` | `hyperframes`
   - 便于回归对比与故障定位

3. 质量判定保持同口径
   - 不允许仅因后端切换放宽通过标准
   - 允许新增 warning，但 blocker 规则与现有 F 一致

## 7. PoC 验收标准（2 天）

功能通过：
- 能从 `storyboard.json + audio_full.wav + captions.srt` 产出 `final_output.mp4`
- `qa_gate --stage F` 通过
- `video_manifest.json` 字段完整，供下游 H/归档使用

质量通过：
- 时长漂移 <= 0.5s
- 音画同步主观无明显偏差（抽检头/中/尾 3 点）
- 字幕时间轴可读、无明显断句错误

稳定性通过：
- 同一输入重复渲染，输出时长和关键帧行为一致
- 失败可回退到 `compose`（同 run 不阻塞）

### 7.1 PoC 分阶段里程碑

- M1（半天）：`build_composition.py` 产出可预览 `index.html`
- M2（半天）：`render_hyperframes.sh` 产出 `final_output.mp4`
- M3（半天）：`sync_manifest.py` 对齐 `video_manifest.json` + `scene_asset_map.json`
- M4（半天）：`qa_gate --stage F` 通过，记录与 `compose` 对比数据

## 8. 风险与对策

- Node 版本与依赖不一致  
  对策：固定 Node 版本（>=22）并写入 `docs/` 与脚本 preflight。

- 字幕烧录策略差异  
  对策：v1 先外挂 SRT 或固定一种烧录方式，不做多策略分叉。

- 资产路径在 run 内/外不一致  
  对策：build 阶段统一做路径归一化（相对 run_dir）。

- 渲染失败影响交付  
  对策：保留 `compose` 作为默认回退后端。

### 8.1 明确回滚触发条件

出现任一条件即自动回退 `renderer=compose`：
- `qa_gate --stage F` 连续 2 次失败
- 时长漂移 > 1.0s
- 渲染耗时超过基线 2 倍且无质量收益
- `video_manifest.json` / `scene_asset_map.json` 缺关键字段

### 8.2 回滚状态机（落地规则）

状态文件：`runs/<run_id>/state.json`

新增字段：
- `video.renderer_runtime.current`：当前尝试后端
- `video.renderer_runtime.fail_count`：连续失败次数（仅统计当前后端）
- `video.renderer_runtime.last_reason`：最近失败原因
- `video.renderer_runtime.fallback_applied`：是否已执行回退

计数规则：
- 本次 F 成功：`fail_count = 0`
- 本次 F 失败：`fail_count += 1`
- 切换后端时：对新后端重新从 `0` 计数

自动回退执行者：
- 仅 `tools/video/render.py` 可修改 `renderer_runtime` 与执行回退
- 回退动作：本次 run 内后续 F 统一改走 `compose`，并写入 `异步沟通.md`

可观测性：
- 每次 F 执行记录：`renderer`, `fail_count`, `fallback_applied`
- 回退触发时输出结构化日志，便于后续统计

## 9. 对比结论（用于决策）

- 继续只用 `compose.py`：稳定，但动画表达天花板低。
- 全量迁移 Remotion：能力强，但改造成本与工程复杂度更高。
- 先接 HyperFrames：改造最小，且与 agent 工作流天然兼容，最适合当前阶段。

结论：建议先落地 HyperFrames F 后端 PoC，通过后再决定是否逐步替换默认后端。

## 10. 下一步执行清单（可直接开工）

- [ ] 新建 `tools/video/hyperframes/build_composition.py`（先支持静态图 + pan/zoom）
- [ ] 新建 `tools/video/hyperframes/render_hyperframes.sh`
- [ ] 新建 `tools/video/hyperframes/sync_manifest.py`
- [ ] 新建 `tools/video/render.py` 作为唯一渲染入口
- [ ] 在 `run.yaml` 增加 `video.renderer`
- [ ] 在 `config/defaults.yaml` 增加 `video.renderer: compose`
- [ ] 固定字幕策略为 v1 单策略并写入实现注释
- [ ] 在 `qc/F_report.json` 增加 `renderer` 字段并保持旧字段兼容
- [ ] 在 `state.json` 接入 renderer fail_count 状态机
- [ ] 做 `demo_run` PoC 并跑 `qa_gate --stage F`
- [ ] 输出 PoC 对比报告（时长漂移/渲染耗时/主观评分）
- [ ] 在 `异步沟通.md` 固化 PoC 结果、回滚判定与最终建议
