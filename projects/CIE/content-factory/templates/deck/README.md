# 幻灯片模板约定

- 版式：标题 + 要点列表为主；单页 `bullets` 上限见 `config/defaults.yaml` 与 `qa.deck`。  
- 长段放入 `speaker_notes`，避免单页堆砌正文。  
- 视觉：`visual_hint` 与 `reference/aesthetic/deck/` 对标；成图须符合 `config/brand.yaml`。  
- 导出：`deck.render` 产出 `slides.json` + `.pptx` 或 PDF/图片序列至 `runs/<id>/decks/`。
