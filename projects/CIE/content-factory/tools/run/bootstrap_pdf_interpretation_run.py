#!/usr/bin/env python3
"""PPT/PDF 导入脚手架：默认只做到「摘录落盘 + A/C 占位」，遵循「三万」A→…→H 顺序。

**默认** ``--workflow extract``（推荐）

- 将 PDF 复制到 ``inputs/``、``raw/sources/``、``decks/deck.pdf``（供后续 D 栅格化）。
- 抽取每页文本 → ``raw/notes/pdf_extract_pages.json`` + ``raw/notes/pdf_page_extract.md``。
- 写入 A 门槛所需的 ``source_index``、``deep_research.md``、``raw/sources`` 备忘 stub。
- 写入 **C 阶段占位** ``articles/article_release.md``（含 longform 所需的「风险」「结论」锚点，待 C 扩写替换）。
- **不写** ``decks/slides.json``、``decks/speaker_script.md``、``storyboards/storyboard.json``（分别对应 D、G、E，须按流程后续产出）。

**显式** ``--workflow gated-full``（非标准捷径）

- 一次性生成 slides + 口播初稿 + 分镜，用于本地跑通工具链；**不等同**于已通过各阶段 ``qa_gate``。

标准后续（摘录之后）见 ``docs/workflows/content-production-safe-execution.md`` 与 ``三万的写作项目.md`` §2：

    qa_gate A → C → D → G → E → F → H

栅格化（在 **D** 已有 ``decks/slides.json`` 之后）::

    python tools/assets/render_deck_pages.py --run-dir runs/<id>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

try:
    import fitz  # PyMuPDF
except ImportError as e:
    raise SystemExit("pip install pymupdf") from e

try:
    import yaml
except ImportError as e:
    raise SystemExit("pip install pyyaml") from e

_JSON_PAGE_TEXT_MAX = 12000
_MD_PAGE_TEXT_MAX = 6000


def _clean_title(text: str, page: int) -> str:
    t = " ".join((text or "").split()).strip()
    if len(t) > 72:
        t = t[:72].rsplit(" ", 1)[0] if " " in t[:72] else t[:72]
    if not t:
        return f"第 {page} 页"
    return t


def _narration(page: int, text: str, n_pages: int) -> str:
    t = " ".join((text or "").split()).strip()
    if not t:
        return (
            "这一页以画面信息为主，文字层较少或不可抽取；请看屏幕上的结构与标注。"
            "口播只做节奏衔接，下一页继续。"
        )
    if len(t) < 60 and re.search(r"第[一二三四五六七八九十\d]+部分", t):
        return (
            f"从这里进入新的板块。画面上的小节标题是「{t[:40]}」。"
            "后面几页会围绕这一组内容展开，你可以把当前页当成章节扉页。"
        )
    if page == 1:
        prefix = "开场这一页："
    elif page == n_pages:
        prefix = "收束这一页："
    else:
        prefix = "这一页对应讲义画面，我把它口头捋一遍，便于你跟读。材料要点是："
    body = t[:300]
    if len(t) > 300:
        if "。" in body:
            body = body[: body.rindex("。") + 1]
        else:
            body = body[:297] + "……"
    tail = "细节与数字以画面为准，这里不逐字念表。" if len(t) > 120 else ""
    out = f"{prefix}{body}{tail}"
    if len(out) > 480:
        out = out[:477] + "……"
    return out


def _stable_deck_hash(slides: list[dict], meta: dict) -> str:
    blob = json.dumps({"meta": meta, "slides": slides}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _parse_keywords(s: str | None) -> list[str]:
    if not s or not str(s).strip():
        return ["幻灯片", "口播", "PDF"]
    parts = [x.strip() for x in str(s).replace("，", ",").split(",") if x.strip()]
    return parts[:24] if len(parts) > 24 else parts


def _safe_filename_stem(name: str) -> str:
    stem = Path(name).name.replace("..", "_").strip() or "SRC-primary-deck"
    return re.sub(r"[^\w.\-]+", "_", stem, flags=re.UNICODE)[:120]


def _write_run_yaml_banner(run_dir: Path, run_cfg: dict, keywords: list[str]) -> None:
    run_cfg = dict(run_cfg)
    run_cfg["speaker_script"] = {"project_keywords": keywords, "mobile_compact": False}
    run_yaml = run_dir / "run.yaml"
    body = yaml.safe_dump(run_cfg, allow_unicode=True, default_flow_style=False, sort_keys=False)
    banner = (
        "# 成片时长以 audio_master 实测为准；target_video_length_sec 为高占位，非硬顶。\n"
        "# 内容流程：须按「三万」A→B→C→D→G→E→F→H 推进；摘录脚本不替代各阶段 qa_gate。\n"
    )
    run_yaml.write_text(banner + body, encoding="utf-8")


def _write_startup_card(
    run_dir: Path,
    *,
    task_intent: str,
    args: argparse.Namespace,
    domain: str,
    n_pages: int,
    next_stage_token: str,
) -> None:
    card = f"""# 三万的写作项目 · 启动确认卡

run_id: {run_dir.name}
任务意图: {task_intent}
目标受众: {args.audience}
主题范围(domain): {domain}
语言(lang): zh-CN
内容风格: {args.content_style}
受众分层: {args.audience_tier}
表达密度: {args.expression_density}
文章目标篇幅: {args.article_size}
视频目标时长秒: {args.video_duration_label}
PPT页数目标: {n_pages}
证据强度: {args.evidence_level}
发布语气: {args.publish_tone}
目标页数: {n_pages}
目标视频时长秒: {args.companion_seconds}
时长原则: 成片以内容与口播为真源（audio_master），需要多长就多长，不设时长封顶；卡上「目标视频时长秒」仅满足启动卡 schema 与校验器配对占位，不表示剪到该秒数。
发布约束: {args.publish_constraints}
红灯预算边界: 本轮不新增付费 API、图库或外包制作。
关键步骤:
- A 调研与来源沉淀 → B 主题（可选）→ C 文章定稿 → D 幻灯 IR（slides.json）→ G 口播稿 → E 分镜 → F 视频 → H 字幕对齐
最终输出物:
- articles/article.json + article_release.md
- decks/slides.json + decks/speaker_script.md
- storyboards/storyboard.json
- video/captions.srt + video/video_manifest.json（及成片）
当前阶段: A
下一阶段触发口令: {next_stage_token}
红灯阻塞阶段: 无
gate_state: running
token_matched: true
next_stage_allowed: true
本次推进口令: 三万的写作项目
"""
    (run_dir / "启动确认卡.md").write_text(card, encoding="utf-8")


def _write_source_bundle(
    run_dir: Path,
    raw: Path,
    *,
    deck_title: str,
    primary_rel: str,
) -> None:
    source_index = {
        "run_id": run_dir.name,
        "sources": [
            {
                "type": "official_record",
                "title": f"主源 PDF：{deck_title}",
                "path": primary_rel,
                "notes": "逐页口播与画面须与胶片一致；摘录见 raw/notes/pdf_page_extract.md",
            },
            {"type": "research", "title": "课题相关补充材料（占位）", "path": "internal", "notes": "A 阶段补全"},
            {"type": "internal", "title": "口径与边界备忘（占位）", "path": "internal", "notes": "发布与合规"},
            {"type": "internal", "title": "术语表（占位）", "path": "internal", "notes": "专有名词"},
            {"type": "internal", "title": "图表与数据出处（占位）", "path": "internal", "notes": "以胶片为准"},
            {"type": "internal", "title": "结构大纲（占位）", "path": "internal", "notes": "章节顺序"},
        ],
    }
    (raw / "source_index.json").write_text(json.dumps(source_index, ensure_ascii=False, indent=2), encoding="utf-8")

    for name, body in [
        ("SRC-note-structure.md", "## 结构备忘\n\n页序与 D 阶段 `slides.json` 须一致。\n"),
        ("SRC-note-terminology.md", "## 术语备忘\n\nG 阶段口播前统一高频词。\n"),
        ("SRC-note-compliance.md", "## 合规备忘\n\n发布边界与脱敏。\n"),
    ]:
        (raw / "sources" / name).write_text(body, encoding="utf-8")


def _write_deep_research(
    run_dir: Path,
    raw: Path,
    *,
    deck_title: str,
    n_pages: int,
    workflow: str,
) -> None:
    extra = ""
    if workflow == "extract":
        extra = (
            "\n## PPT/PDF 机械摘录\n\n"
            "- 机器可读：`raw/notes/pdf_extract_pages.json`\n"
            "- 人类浏览：`raw/notes/pdf_page_extract.md`\n"
            "- **不得**将摘录等同于 A 调研结论；A 阶段须独立检索、核验与补证。\n"
        )
    deep = f"""# 深度调研备忘（PDF / PPT 导出片）

## 核心事实

- 主源为「{deck_title}」PDF，共 {n_pages} 页。
- 胶片为事实真源；口播与文章扩写不得编造未在材料出现的数字与承诺。
{extra}
## 可比性

- 多案例材料仅做结构对照；无胶片支撑不作外延行业定论。

## 技术拆解

- 版式与图示以 D 阶段 `slides.json` + 栅格为准；本文件不替代 D。

## 产业意义

- 按材料自身叙事归纳；待 C 阶段成文后收束表述。

## 表述规范

- 不念长串网址；涉敏内容仅作材料复述边界。

## 社媒与舆情

- 非舆情 run 可占位；需要近30天信号时在 A 阶段启用 last30days 等通道。
"""
    (raw / "notes" / "deep_research.md").write_text(deep, encoding="utf-8")


def _write_pdf_extracts(run_dir: Path, raw: Path, page_texts: list[str], deck_title: str) -> None:
    notes = raw / "notes"
    rows = []
    md_parts = [f"# PDF 文本摘录 · {deck_title}\n", "", "> 由脚本自 PDF 文本层抽取，可能与视觉层不完全一致；定稿请以原 PDF 校对。\n", ""]
    for i, txt in enumerate(page_texts, start=1):
        title = _clean_title(txt, i)
        tjson = txt if len(txt) <= _JSON_PAGE_TEXT_MAX else txt[:_JSON_PAGE_TEXT_MAX] + "\n…(truncated)"
        rows.append({"slide_number": i, "slide_id": f"S{i:02d}", "title_guess": title, "text": tjson})
        body = txt if len(txt) <= _MD_PAGE_TEXT_MAX else txt[:_MD_PAGE_TEXT_MAX] + "\n\n…(truncated)"
        md_parts.append(f"## 第 {i} 页 · {title}\n\n```\n{body}\n```\n")
    (notes / "pdf_extract_pages.json").write_text(
        json.dumps({"run_id": run_dir.name, "pages": rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (notes / "pdf_page_extract.md").write_text("\n".join(md_parts), encoding="utf-8")


def _write_c_placeholder_article(
    run_dir: Path,
    *,
    deck_title: str,
    primary_rel: str,
    n_pages: int,
) -> None:
    """C 占位：含 longform 常见「风险」「结论」锚点，须在 C 阶段整篇替换。"""
    article_body = f"""# {deck_title} · C 阶段占位稿

## 摘要

本稿为 **C 阶段占位**：须结合 **A 阶段调研** 与 ``raw/notes/pdf_page_extract.md`` / ``pdf_extract_pages.json`` 中的机械摘录，扩写为可交付正文后再进入 **D**（``decks/slides.json``）。

## 核心事实

- 源 PDF 共 **{n_pages} 页**，路径 ``{primary_rel}``；胶片为事实真源。

## 风险

- PDF 文本层可能存在缺字、乱序或与视觉不一致；引用数字、比例前须回原页核对。

## 结论

- 在完成 A→C 之前，不应编写定稿口播（G）或分镜（E）；D 阶段须保证 ``slides.json`` 页数与 ``decks/deck.pdf`` 一致后再栅格化。

## 扩写路线图

1. ``python tools/qa_gate.py --run-dir runs/<id> --stage A``（及 B 若启用）
2. 重写本文件为正式 ``articles/article_release.md``，再 ``--stage C``
3. 撰写 ``decks/slides.json`` 后 ``--stage D``，再 ``python tools/assets/render_deck_pages.py --run-dir runs/<id>``
4. ``decks/speaker_script.md`` → ``--stage G`` → ``storyboards/storyboard.json`` → ``--stage E`` → TTS 链 → ``--stage F`` / ``H``
"""
    art_path = run_dir / "articles" / "article.md"
    art_rel = run_dir / "articles" / "article_release.md"
    art_path.write_text(article_body, encoding="utf-8")
    shutil.copy2(art_path, art_rel)
    ah = hashlib.sha256(article_body.encode("utf-8")).hexdigest()
    article_json = {
        "article_id": f"article-{run_dir.name}",
        "body_md": article_body,
        "outline": ["摘要", "核心事实", "风险", "结论", "扩写路线图"],
        "citations": [],
        "last_factcheck_note": "占位稿；C 阶段须替换全文。",
        "content_hash": ah,
        "body_source": "articles/article_release.md",
    }
    (run_dir / "articles" / "article.json").write_text(json.dumps(article_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_gated_full_deck(
    run_dir: Path,
    decks: Path,
    *,
    deck_title: str,
    n_pages: int,
    page_texts: list[str],
) -> tuple[str, dict]:
    slides: list[dict] = []
    narrations: list[tuple[int, str, str]] = []
    for i in range(1, n_pages + 1):
        raw_t = page_texts[i - 1]
        title = _clean_title(raw_t, i)
        sid = f"S{i:02d}"
        narration = _narration(i, raw_t, n_pages)
        narrations.append((i, title, narration))
        slides.append(
            {
                "slide_id": sid,
                "slide_number": i,
                "title": title,
                "layout": "pdf_page",
                "bullets": [],
                "speaker_notes": narration,
                "visual_hint": "deck_pdf_raster",
                "visual_type": "diagram",
                "image_brief": "原始PDF页面栅格，保留版式与文字",
                "shot_type": "wide",
                "must_include": [],
                "must_exclude": ["水印叠加", "低分辨率"],
                "style_profile": "enterprise-keynote-pdf",
                "scene_type": "diagram",
                "camera": "static",
                "motion_intensity": "low",
                "beat_points": ["起", "承", "合"],
            }
        )

    meta_top = {
        "deck_id": f"deck_pdf_{run_dir.name}",
        "article_ref": f"article-{run_dir.name}",
        "theme_ref": f"THM-{run_dir.name}",
        "title": deck_title,
        "target_pages": n_pages,
        "actual_pages": n_pages,
        "animation_profile": "none",
        "output_mode": "pc",
    }
    dh = _stable_deck_hash(slides, meta_top)
    deck_obj = {**meta_top, "slides": slides, "deck_hash": dh}
    (decks / "slides.json").write_text(json.dumps(deck_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines: list[str] = [
        f"# {deck_title} · 口播稿（PDF 原页逐页解读）",
        "",
        f"**与 `decks/slides.json` S01–S{n_pages:02d} 对齐** | 画面真源：`decks/deck.pdf` → `assets/images/slide_*.png`（`deck_pages`）",
        "",
        "---",
        "",
    ]
    for i, title, nar in narrations:
        lines.append(f"## S{i:02d}: {title}（规划槽位）")
        lines.append("")
        lines.append("**口播正文**")
        lines.append(nar)
        lines.append("")
        lines.append("**要点**")
        lines.append(f"- 对应 PDF 第 {i} 页；以画面结构为主")
        lines.append("")
        lines.append("---")
        lines.append("")
    (decks / "speaker_script.md").write_text("\n".join(lines), encoding="utf-8")

    scenes = []
    for i in range(1, n_pages + 1):
        _, title, nar = narrations[i - 1]
        scenes.append(
            {
                "scene_id": f"SC{i:02d}",
                "slide_ref": f"S{i:02d}",
                "title": title,
                "voiceover": nar,
                "duration_sec": 22.0,
                "caption_lines": [nar[:80] + ("……" if len(nar) > 80 else "")],
                "visual_notes": f"assets/images/slide_{i:02d}.png",
                "scene_type": "diagram",
                "camera": "static",
                "motion_intensity": "low",
                "beat_points": ["起", "承", "合"],
                "audio_alignment": {
                    "start_sec": 0.0,
                    "end_sec": 22.0,
                    "timing_mode": "audio_master",
                    "audio_actual_sec": 22.0,
                },
            }
        )

    sb = {
        "storyboard_id": f"SB_{run_dir.name}",
        "deck_ref": deck_obj["deck_id"],
        "article_ref": deck_obj["article_ref"],
        "deck_hash": dh,
        "output_mode": "pc",
        "target_duration_sec": float(n_pages * 22),
        "estimated_duration_sec": float(n_pages * 22),
        "timing_mode": "audio_master",
        "scenes": scenes,
    }
    (run_dir / "storyboards" / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dh, deck_obj


def main() -> int:
    ap = argparse.ArgumentParser(
        description="从 PDF 初始化 run：默认 extract=仅摘录+A/C 占位；gated-full=一键 slides+口播+分镜（非标准捷径）。"
    )
    ap.add_argument("--run-dir", required=True, type=Path, help="run 目录，如 runs/2026-05-07_my-topic")
    ap.add_argument("--pdf", required=True, type=Path, help="源 PDF 绝对或相对路径（建议先由 PPT 导出）")
    ap.add_argument(
        "--workflow",
        choices=["extract", "gated-full"],
        default="extract",
        help="extract=遵循 A→…→H，只落摘录与占位；gated-full=同时写 slides+speaker+storyboard（跳阶段，仅供工具链演练）",
    )
    ap.add_argument(
        "--deck-title",
        default=None,
        help="整册标题；默认取 PDF 文件名（不含扩展名）",
    )
    ap.add_argument(
        "--domain",
        default=None,
        help="主题范围(domain)；默认与 --deck-title 相同",
    )
    ap.add_argument("--audience", default="职场管理者", help="目标受众（启动卡原文）")
    ap.add_argument(
        "--content-style",
        default="解释型",
        choices=["解释型", "研判型", "评论型"],
        help="内容风格（启动卡枚举）",
    )
    ap.add_argument(
        "--audience-tier",
        default="职场管理者",
        choices=["大众", "职场管理者", "行业从业者"],
        help="受众分层（须符合启动卡 schema）",
    )
    ap.add_argument(
        "--expression-density",
        default="标准",
        choices=["轻量", "标准", "高密度"],
        help="表达密度",
    )
    ap.add_argument(
        "--article-size",
        default="3000-5000",
        choices=["1200-2000", "3000-5000", "8000-12000", "20000-30000"],
        help="文章目标篇幅（启动卡枚举）",
    )
    ap.add_argument(
        "--video-duration-label",
        default=">=600s",
        choices=["<=60s", "180s", "300s", ">=600s"],
        help="视频目标时长秒（启动卡枚举；成片仍以 audio_master 实测为准）",
    )
    ap.add_argument(
        "--companion-seconds",
        default="600",
        choices=["60", "180", "300", "600", "3600"],
        help="目标视频时长秒：须与「视频目标时长秒」配对通过校验器；不表示成片硬剪",
    )
    ap.add_argument(
        "--publish-tone",
        default="内部沟通",
        choices=["内部沟通", "对外中性", "对外观点型"],
        help="发布语气",
    )
    ap.add_argument(
        "--publish-constraints",
        default="数字与案例以画面为准；口播不念完整网址。",
        help="发布约束（一行）",
    )
    ap.add_argument(
        "--task-intent",
        default=None,
        help="任务意图；默认按 workflow 与 deck-title 生成",
    )
    ap.add_argument(
        "--primary-source-name",
        default="SRC-primary-deck.pdf",
        help="写入 raw/sources/ 的主 PDF 文件名（仅文件名，防路径穿越）",
    )
    ap.add_argument(
        "--keywords",
        default=None,
        help="口播质检关键词，逗号分隔，写入 run.yaml speaker_script.project_keywords",
    )
    ap.add_argument(
        "--evidence-level",
        default="基础",
        choices=["基础", "严格", "研究级"],
        help="证据强度",
    )
    args = ap.parse_args()

    run_dir = args.run_dir.resolve()
    pdf_src = args.pdf.resolve()
    if not pdf_src.is_file():
        print(f"missing pdf: {pdf_src}", file=sys.stderr)
        return 2

    deck_title = (args.deck_title or pdf_src.stem).strip() or "演示文稿"
    domain = (args.domain or deck_title).strip()
    base = _safe_filename_stem(args.primary_source_name)
    if not base.lower().endswith(".pdf"):
        base += ".pdf"
    primary_rel = f"raw/sources/{base}"
    keywords = _parse_keywords(args.keywords)

    run_dir.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(
        [sys.executable, str(REPO_ROOT / "tools" / "run" / "ensure_run_layout.py"), "--run-dir", str(run_dir), "--qc"]
    )

    decks = run_dir / "decks"
    raw = run_dir / "raw"
    inputs_d = run_dir / "inputs"
    decks.mkdir(parents=True, exist_ok=True)
    (raw / "sources").mkdir(parents=True, exist_ok=True)
    (raw / "notes").mkdir(parents=True, exist_ok=True)
    (run_dir / "articles").mkdir(parents=True, exist_ok=True)
    (run_dir / "themes").mkdir(parents=True, exist_ok=True)
    inputs_d.mkdir(parents=True, exist_ok=True)

    deck_pdf = decks / "deck.pdf"
    shutil.copy2(pdf_src, deck_pdf)
    shutil.copy2(pdf_src, run_dir / primary_rel)
    shutil.copy2(pdf_src, inputs_d / "source_deck.pdf")

    doc = fitz.open(str(deck_pdf))
    n_pages = len(doc)
    page_texts: list[str] = []
    for i in range(n_pages):
        page_texts.append(doc.load_page(i).get_text("text") or "")
    doc.close()

    if args.workflow == "extract":
        task_intent = (args.task_intent or "").strip() or (
            f"基于《{deck_title}》PDF（{n_pages} 页）制作解说视频。"
            "当前已完成文本摘录与 run 骨架；须严格按项目流程执行 A→B→C→D→G→E→F→H，不得跳阶段。"
        )
    else:
        task_intent = (args.task_intent or "").strip() or (
            f"解读《{deck_title}》导出 PDF（{n_pages} 页）；为每页撰写与画面匹配的口播，"
            "画面以 PDF 原页栅格为准，输出完整解说视频。"
        )

    run_cfg: dict = {
        "run_id": run_dir.name,
        "domain": domain,
        "lang": "zh-CN",
        "target_pages": n_pages,
        "target_video_length_sec": 86400,
        "timing_mode": "audio_master",
        "qc_profile": "standard",
        "qc_fail_on_warn": False,
        "executor_mode": "model_only",
        "async_comms_global": "docs/异步沟通.md",
        "async_comms_run": f"runs/{run_dir.name}/异步沟通.md",
        "video": {
            "renderer": "compose",
            "allow_silent_audio_fallback": False,
            "output_mode": "pc",
        },
        "qa": {
            "speaker_aesthetic_profile": "web_native",
            "video": {
                "fail_on_unpublishable": False,
                "enforce_non_silent_audio": True,
                "min_mean_volume_db": -45,
            },
        },
    }
    _write_run_yaml_banner(run_dir, run_cfg, keywords)

    next_token = "进入 C 阶段"
    _write_startup_card(
        run_dir,
        task_intent=task_intent,
        args=args,
        domain=domain,
        n_pages=n_pages,
        next_stage_token=next_token,
    )

    _write_pdf_extracts(run_dir, raw, page_texts, deck_title)
    _write_source_bundle(run_dir, raw, deck_title=deck_title, primary_rel=primary_rel)
    _write_deep_research(run_dir, raw, deck_title=deck_title, n_pages=n_pages, workflow=args.workflow)
    _write_c_placeholder_article(run_dir, deck_title=deck_title, primary_rel=primary_rel, n_pages=n_pages)

    if args.workflow == "gated-full":
        theme_payload = {"themes": [{"theme_id": "T1-main", "title": f"{deck_title}导读"}]}
    else:
        theme_payload = {
            "themes": [
                {
                    "theme_id": "T0-pending-b",
                    "title": f"（待 B 阶段）{deck_title} 主线候选",
                    "notes": "extract 工作流下请在 B 阶段评分、合并或替换",
                }
            ]
        }
    (run_dir / "themes" / "theme_candidates.json").write_text(
        json.dumps(theme_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    out: dict = {
        "ok": True,
        "workflow": args.workflow,
        "run_dir": str(run_dir),
        "pages": n_pages,
        "deck_title": deck_title,
        "primary_source": primary_rel,
        "inputs_copy": "inputs/source_deck.pdf",
    }

    if args.workflow == "gated-full":
        dh, _deck_obj = _write_gated_full_deck(run_dir, decks, deck_title=deck_title, n_pages=n_pages, page_texts=page_texts)
        out["deck_hash"] = dh
        out["warning"] = "gated-full 已预写 D/G/E 产物，不等同于已通过 qa_gate；正式交付请改用默认 extract 并按阶段推进。"
    else:
        out["next_steps"] = [
            "python tools/run/validate_startup_card.py --run-dir runs/<id>",
            "python tools/qa_gate.py --run-dir runs/<id> --stage A",
            "（可选 B）补全 themes 后撰写 articles/article_release.md → qa_gate --stage C",
            "撰写 decks/slides.json → qa_gate --stage D",
            "python tools/assets/render_deck_pages.py --run-dir runs/<id>",
            "撰写 decks/speaker_script.md → qa_gate --stage G（通过前禁止 TTS）",
            "python tools/run/require_g_pass_before_tts.py --run-dir runs/<id> && python tools/tts/batch_generate.py --run-id <id>  # 或 --run-id <id> 代替 --run-dir",
            "python tools/storyboard/sync_from_speaker_script.py --run-dir runs/<id> --no-captions",
            "tools/audio/prepare_compose_audio.py … → qa_gate --stage E → F → H",
        ]
        out["artifacts_skipped_until_d_g_e"] = ["decks/slides.json", "decks/speaker_script.md", "storyboards/storyboard.json"]

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
