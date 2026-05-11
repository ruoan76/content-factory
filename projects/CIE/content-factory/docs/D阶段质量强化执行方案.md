# D 阶段质量强化执行方案

> 适用范围：`deck.slides` -> `decks/slides.json` -> `deck.render` -> E/F 下游联动  
> 目标：把 D 阶段从“可运行”升级到“可稳定产出高质量画面定义”

---

## 1. 背景与问题基线

基于 `runs/2026-04-10_content-factory-teaching-pc` 的量化评审：

- 页数与结构完整：20/20，`deck_hash` 与 `storyboard.json` 对齐。
- 视觉契约字段覆盖完整（无空缺）。
- 质量瓶颈集中在“可执行细节密度”：
  - `must_include`：15/20 页仅 2 项，低于当前约定的 3-5 项。
  - `layout`：`title_bullets` 占 9/20，版式同质化偏高。
  - `must_exclude`：20/20 完全相同，语义正确但 IR 噪音高、可读性低。
- 过程问题：该 run 未见 `qc/D_report.json`，D 阶段门禁未形成稳定留痕。

结论：当前链路可跑通，但 D 阶段“画面定义质量”还没有被 QA 规则强约束。

---

## 2. 优化原则

1. **职责分层不混淆**  
   - D：定义每页内容与画面契约（what to show）。  
   - E：定义镜头时序与运动（how to shoot）。  
   - F：执行渲染与真源门禁（how to render and verify）。

2. **先契约，后质量，再审美**  
   先把可执行字段和门禁规则变硬，再做风格和多样性优化。

3. **保持 D->F 真源稳定**  
   继续以 `deck_pages` 作为 F strict 的真源门禁，不回退到弱来源。

---

## 3. 目标状态（Definition of Done）

### 3.1 D 阶段必达

- 每次 D 完成后必产出 `qc/D_report.json`。
- `must_include` 每页 3-5 项，且项值可画、具体。
- `image_brief` 每页非空且可执行。
- `layout` 单一类型占比受控（建议阈值：<= 40%）。
- `deck_hash` 正确写入并可用于 E/F 对齐与失效链。

### 3.2 E/F 联动必达

- `storyboard.scenes[].slide_ref` 100% 对齐 `slides.slide_id`。
- F strict 下 `render_source_profile=deck_pages` 覆盖率 100%。
- `qc/F_visual_consistency_report.json` 无 missing scene。

---

## 4. 规则改造清单

## 4.1 `skills/deck.slides/SKILL.md`

新增或强化以下输出约束：

- `must_include`：每页 3-5 项，项值需为可画元素（名词短语），避免抽象表述。
- `image_brief`：固定模板（构图 + 主体 + 风格 + 3-5 关键元素 + 留白）。
- `layout` 配额控制：`title_bullets` 不得长期占比过高。
- 若不采用顶层默认，保留页级 `must_exclude`；若采用默认，迁移为“全局默认 + 页级增量”模式（见 4.2）。

## 4.2 `skills/_shared/schemas/deck.schema.json`

建议增量字段（向后兼容）：

- 顶层可选：
  - `global_must_exclude: string[]`
- 页级可选：
  - `must_exclude_extra: string[]`

说明：
- 旧 run 继续支持页级 `must_exclude`。
- 新 run 优先用 `global_must_exclude + must_exclude_extra`，减少重复噪音。

## 4.3 `qa.deck` 规则收紧

在 `strict` 下新增阻断：

- 任一页 `must_include_count < 3` -> block
- `image_brief` 缺失或空串 -> block
- `layout` 主导占比 > 阈值 -> block（或先 warn，灰度后转 block）
- 视觉契约字段缺失 -> block

在 `standard` 下至少告警：

- `must_include_count < 3`
- 版式同质化高
- `must_exclude` 重复率过高且未使用顶层默认

输出要求：

- 强制写 `qc/D_report.json`
- 报告中包含分布指标：`layout_dist`、`must_include_len_dist`、`visual_type_dist`

## 4.4 pipeline/orchestrator 门禁

把 D 阶段完成条件改为：

1. `decks/slides.json` 存在且可解析  
2. `qc/D_report.json.passed=true`  
3. 才允许进入 E

---

## 5. 生成策略优化（提示词/执行侧）

## 5.1 提示词层

- 明确“禁止偷懒模板化”：
  - 不允许 `must_include` 只给 1-2 个泛词。
  - 不允许大量页使用同一类 `layout`。
- 给“可画元素库”示例，指导模型输出可执行对象：
  - 形状（卡片、箭头、矩阵、泳道）
  - 语义图标（门禁、链路、目录树、计时器）
  - 构图限定（中心、左右对比、三段式）

## 5.2 后处理层（可选但建议）

- 在 D 产出后做轻量补全器：
  - 若 `must_include < 3`，按 `visual_type + title + bullets` 自动补到 3 项候选并标记为 `auto_fill=true`。
- 不改原始语义，只补“可执行约束密度”。

---

## 6. 实施节奏

### Phase A（1-2 天）

- 更新 `deck.slides` 规范文案。
- 明确 D 完成必须产出 `qc/D_report.json` 的流程要求。

### Phase B（2-3 天）

- 收紧 `qa.deck` strict 规则（先灰度 warn，再转 block）。
- 增加分布指标输出。

### Phase C（2-3 天）

- 引入 schema 增量（`global_must_exclude` / `must_exclude_extra`，向后兼容）。
- 在 2-3 条 run 回归验证（demo、teaching、历史 run）。

### Phase D（持续）

- 每周抽样复盘 D 报告：看 `must_include_len_dist` 与 `layout_dist` 趋势是否改善。

---

## 7. 验收指标

硬指标（连续 3 条 run 达标）：

- `must_include >= 3` 页比例：100%
- `image_brief` 非空率：100%
- `qc/D_report.json` 落盘率：100%
- `slide_ref` 对齐率：100%
- F strict `deck_pages` 覆盖率：100%

软指标（建议）：

- `title_bullets` 占比 <= 40%
- `visual_type` 分布中单一类型占比不过高（按主题可设白名单）

---

## 8. 风险与回退

- 风险：strict 收紧会使短期失败率上升。  
  处理：先以 `standard=warn` 灰度 1 周，再切 strict block。

- 风险：历史 run 不满足新字段。  
  处理：保持 schema 向后兼容；仅对新 run 强制。

---

## 9. 最小执行清单（可直接照做）

- [ ] 更新 `skills/deck.slides/SKILL.md`（强化 must_include/layout 约束）
- [ ] 更新 `skills/qa.deck/SKILL.md`（strict 门禁新增项）
- [ ] 在执行流中强制 D 落盘 `qc/D_report.json`
- [ ] （可选）更新 `deck.schema.json` 支持全局负面约束
- [ ] 选 3 条 run 做回归并记录指标

---

## 10. 备注

本方案不改变现有“D->F 真源固定为 `deck_pages`”策略；  
优化重点是提升 `slides.json` 作为内容与画面定义 IR 的质量，使后续出图与视频生成更稳、更可控。

