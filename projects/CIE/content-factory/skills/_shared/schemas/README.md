# 数据契约示例（JSON Schema 草案）

以下为与 [docs/规划设计方案.md](../../../docs/规划设计方案.md) §2.2 对齐的**最小**示例，实现时可收紧 `required` 与字段类型。

| 文件 | 说明 |
|------|------|
| [theme_pack.schema.json](./theme_pack.schema.json) | 主题包 |
| [article.schema.json](./article.schema.json) | 文章 |
| [deck.schema.json](./deck.schema.json) | 幻灯片结构 |
| [deck_ir.schema.json](./deck_ir.schema.json) | 渲染中间表示（IR） |
| [asset_manifest.schema.json](./asset_manifest.schema.json) | 视觉资产清单与许可证追溯 |
| [storyboard.schema.json](./storyboard.schema.json) | 分镜表（多场景数组） |

稳定序列化后计算 `content_hash` / `deck_hash` 的规则须在实现中固定并写入 `manifest`。

## 渲染契约补充（D 阶段）

为支持工厂化渲染，建议在 `manifest` / `state` 中维护以下字段：

- `last_successful_hashes.render_signature`
- `toolchain.render.renderer_version`
- `toolchain.render.template_version`
- `toolchain.render.ir_version`
- `render_metadata`（`render_signature`、版本三元组、`report_path`）
- `render_state`（版本三元组、`report_path`、`last_render_at`）

相关 schema：

- [manifest.schema.json](./manifest.schema.json)
- [state.schema.json](./state.schema.json)
- [deck_ir.schema.json](./deck_ir.schema.json)
