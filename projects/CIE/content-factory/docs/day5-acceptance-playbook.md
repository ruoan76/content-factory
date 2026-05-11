# Day 5 验收手册（Week-1 产品化）

## 目标

- 用固定脚本跑 3 个 run，输出统一验收报告。
- 关注三件事：
  - F 阶段通过率（`f_pass_rate`）
  - 首次可发布率（`first_pass_publishable_rate`）
  - 最差交付风险（`worst_delivery_risk`）
  - 视觉质量均分（`avg_visual_quality_score`）
  - 最差视觉风险（`worst_visual_quality_risk`）

## 推荐样本

- `run-A`（稳定样本）：历史稳定通过 run
- `run-B`（复杂样本）：页面多/时长长/多分支路径 run
- `run-C`（故障注入样本）：有明确风险或 fallback 记录 run

## 执行命令

在仓库根目录执行：

```bash
python3 tools/acceptance/week1_acceptance.py \
  --run-dir runs/<run-A> \
  --run-dir runs/<run-B> \
  --run-dir runs/<run-C> \
  --require-visual-report \
  --report-out docs/reports/week1-acceptance-report.json
```

## 输出

- 汇总报告：`docs/reports/week1-acceptance-report.json`
- 每个 run 仍保留其原有 `qc/F_report.json` 与 `qa_gate` 输出作为原始证据。
- 若启用 `--require-visual-report`，缺少 `qc/F_visual_quality_report.json` 的 run 会被标记为 `missing_visual_report=true`，不与“低分”混淆。

## 通过门槛（建议）

- `f_pass_rate == 1.0`
- `first_pass_publishable_rate >= 0.67`（3 个样本至少 2 个可发布）
- `worst_delivery_risk != high`
- `avg_visual_quality_score >= 0.70`
- `worst_visual_quality_risk != high`

## 处置规则

- 若 `first_pass_publishable_rate < 0.67`
  - 回看 `primary_issue` Top1，优先修复可复现系统性问题（如黑屏、无音频、renderer 不一致）。
- 若 `worst_delivery_risk == high`
  - 停止扩大 run 范围，先执行 P0/P1 对应修复并复测。
- 若仅单 run 失败
  - 记录 run 特异性问题，不立即调整全局默认策略。

