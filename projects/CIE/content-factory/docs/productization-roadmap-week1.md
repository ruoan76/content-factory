# Content Factory 产品化改造清单（第 1 周）

> 目标：把“可调试系统”升级为“可经营产品”  
> 核心北极星：**48 小时内从选题到可发布视频的一次通过率（First-pass Publishable Rate）**

## 1) 文件级改造清单（按优先级）

## P0：交付兜底产品化（必须）

- `tools/video/render.py`
  - 增加统一救援链路：
    1. 主渲染器失败后，检查是否存在可解码中间视频（如 `video/hyperframes/hyperframes_output.mp4`）
    2. 若存在且 `video/audio/audio_full.wav` 存在，自动执行 mux（copy video + aac audio）
    3. 自动调用 `tools/video/hyperframes/sync_manifest.py`（或通用 sync）更新 `video_manifest`
    4. 自动执行 `qa_gate --stage F --f-mode validate` 或等价校验
  - 在输出 JSON 增加：
    - `rescue_applied`（bool）
    - `rescue_path`（string: `renderer_failed_then_mux` 等）
    - `rescue_reason`（string）

- `tools/video/hyperframes/render_hyperframes.sh`
  - 在超时/中断情况下明确输出错误分类（`timeout`/`cli_rc`/`output_missing`）
  - 仅允许有效 fps（24/30/60）时提前报错（preflight），避免运行中失败

## P1：发布门禁升级（必须）

- `tools/video/qa_video.py`
  - 增加发布可用性硬门（标准模式可先 warning，strict 模式 blocker）：
    - `video_has_audio_stream`（必须有 audio stream）
    - `non_black_frame_check`（头/中/尾抽帧亮度阈值）
    - `renderer_expected_vs_actual`（配置与产物一致性）
  - `qc/F_report.json` 增加：
    - `publishable`（bool）
    - `delivery_risk_level`（low/medium/high）
    - `primary_issue`（string）

- `tools/qa_gate.py`
  - F 阶段保留 `--f-mode execute|validate`
  - 当 `f_mode=validate` 时，显式输出 `qa.video_render_dispatch.details.skipped=true`
  - 将 `publishable=false` 作为可配置阻塞条件（由 `qc_profile` 控制）

## P2：配置与策略层（建议）

- `config/defaults.yaml`
  - 新增策略段：
    - `video.render_policy: safe_delivery | visual_quality | cost_saver`
  - 明确 `video.asset_provider` 为主键，`render.asset_provider` 标记 deprecated

- `tools/video/config_resolver.py`
  - 输出结构增加：
    - `deprecated_keys_used`（list）
    - `policy_selected`
    - `selection_reason`

## P3：可观测与审计（建议）

- `runs/<id>/video/video_manifest.json`（由 sync 逻辑保证）
  - 增加字段：
    - `renderer_selected`
    - `asset_provider_selected`
    - `policy_selected`
    - `fallback_chain`（数组）
    - `rescue_applied`

- `runs/<id>/state.json`
  - 增加业务态字段：
    - `delivery_status`：`ready_to_publish | needs_review | blocked`
    - `delivery_risk_level`
    - `human_action_required`

---

## 2) 指标级治理（每周固定复盘）

- 北极星指标
  - `first_pass_publishable_rate`（首次可发布率）

- 过程指标
  - `time_to_publish_hours`（A→H 耗时）
  - `fallback_rate`（触发 fallback 的 run 占比）
  - `rescue_rate`（触发自动救援的 run 占比）
  - `manual_intervention_minutes`（人工介入分钟数）

- 质量指标
  - `black_screen_incidents`（黑屏事故数）
  - `missing_audio_incidents`（无音频事故数）
  - `post_publish_rework_rate`（发布后返工率）

---

## 3) 1 周实施节奏（建议）

- Day 1（P0）
  - 完成 `render.py` 救援链路 + 结构化返回
  - 增加 2 个回归测试：渲染失败但中间视频可救；渲染失败且不可救

- Day 2（P1）
  - 在 `qa_video.py` 加发布可用性门禁（音频流、非黑屏、配置一致性）
  - 补对应测试（至少 3 条）

- Day 3（P1/P2）
  - `qa_gate.py` 联动 `publishable` 语义
  - `defaults.yaml` 新增策略键并保持向后兼容

- Day 4（P3）
  - `video_manifest/state` 业务态字段落盘
  - 做 1 次真实 run 演练并记录对比

- Day 5（验收）
  - 固定脚本跑 3 个 run（1 个稳定、1 个复杂、1 个故障注入）
  - 输出周报：指标、异常、改进项

---

## 4) 验收门槛（第 1 周完成定义）

- 功能验收
  - 渲染失败后系统可自动救援生成可发布成片（含音频）
  - `qa_gate --stage ALL --f-mode validate` 可稳定通过

- 质量验收
  - 黑屏事故归零（样本 run 内）
  - 无音频事故归零（样本 run 内）

- 运营验收
  - 每个 run 都可从 `video_manifest/state` 一眼看出“是否可发布、风险等级、是否需人工”

