# Release-First Run 一页式清单

适用场景：任何需要长文 + 演讲稿 + 分镜 + 成片的 run。

建议复制到：`runs/<run_id>/RUN-CHECKLIST.md` 并逐项打勾。

---

## 0) 起步准备

- [ ] 建立双版本文章文件：`articles/article_release.md`、`articles/article_working.md`。  
- [ ] 确认 `article_release.md` 为对外交付稿，`article_working.md` 仅保留过程与模板。  
- [ ] 运行一次 C 阶段门禁，确认 `article.json` 已自动绑定 release 源。

```bash
python3 tools/qa_gate.py --run-dir runs/<run_id> --stage C
```

---

## 1) G 阶段（口播真源）

- [ ] 用 release-first 入口生成 `decks/speaker_script.md`。  
- [ ] 口播稿结构可被解析（至少 3 段，`## SNN` + `**口播正文**`）。

```bash
python3 tools/video/generate_speaker_script.py --run-dir runs/<run_id> --no-llm --force
python3 tools/qa_gate.py --run-dir runs/<run_id> --stage G
```

---

## 2) D 阶段（PPT 结构）

- [ ] 存在 `decks/slides.json`。  
- [ ] 每页包含最小必需字段（尤其 `visual_hint`）。  
- [ ] `slide_id` 与 E 阶段 `slide_ref` 可对应。

```bash
python3 tools/qa_gate.py --run-dir runs/<run_id> --stage D
```

---

## 3) E 阶段（分镜）

- [ ] 存在 `storyboards/storyboard.json`。  
- [ ] 分镜字段齐全：`scene_type`、`camera`、`motion_intensity`、`beat_points`。  
- [ ] `slide_ref` 全部可在 `slides.json` 中解析。

```bash
python3 tools/qa_gate.py --run-dir runs/<run_id> --stage E
python3 tools/qa_gate.py --run-dir runs/<run_id> --stage G
```

---

## 4) F 阶段（成片）

- [ ] 存在音轨；若无真实音轨，先补静音兜底。  
- [ ] 合成 `video/final_output.mp4` 后复跑视频 QA。

```bash
ffmpeg -y -f lavfi -i anullsrc=r=48000:cl=stereo -t 180 runs/<run_id>/video/audio/audio_full.wav
python3 tools/video/compose.py --run-dir runs/<run_id> --force
python3 tools/qa_gate.py --run-dir runs/<run_id> --stage F
```

---

## 5) 收官验收

- [ ] 执行 `ALL` 门禁，确保 A/C/D/E/F/G 全部通过。  
- [ ] 新增 run 收官总结（建议命名：`RUN-CLOSURE-SUMMARY.md`）。  
- [ ] 在 `docs/复利计划-执行状态.md` 回写本轮结果。

```bash
python3 tools/qa_gate.py --run-dir runs/<run_id> --stage ALL
```

