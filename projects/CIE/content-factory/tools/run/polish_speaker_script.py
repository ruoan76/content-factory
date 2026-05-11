#!/usr/bin/env python3
"""在保留文件头与 ## SNN 契约的前提下，用大模型润色现有口播分段（不写 slides、不改 article）。

用法::

  python tools/run/polish_speaker_script.py --run-dir runs/<id>
  python tools/run/polish_speaker_script.py --run-dir runs/<id> --dry-run

依赖：与 ``generate_speaker_script`` 相同，默认 ``speaker_script`` 配置 +
``OPENAI_BASE_URL`` / 密钥解析（见 ``tools/llm/openai_compatible_client.py``）。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]

from tools.llm.openai_compatible_client import openai_chat_completions, resolve_openai_api_key_for_bearer
from tools.tts.batch_generate import parse_speaker_script
from tools.video.generate_speaker_script import _merge_speaker_config, _strip_markdown_fences


def _defaults_llm_review() -> dict:
    p = REPO_ROOT / "config" / "defaults.yaml"
    if yaml is None or not p.is_file():
        return {}
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}
    block = data.get("llm_article_review")
    return block if isinstance(block, dict) else {}


def _slide_count(run_dir: Path) -> int:
    p = run_dir / "decks" / "slides.json"
    if not p.is_file():
        return 0
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        slides = data.get("slides") or []
        return len(slides) if isinstance(slides, list) else 0
    except Exception:
        return 0


def _split_header_and_segments(md: str) -> tuple[str, str]:
    m = re.search(r"^## S\d{2}:", md, flags=re.MULTILINE)
    if not m:
        raise ValueError("未找到 ## SNN: 起始分段（口播标准格式）")
    return md[: m.start()], md[m.start() :].strip() + "\n"


def _no_http_in_narration(nm: dict[int, str]) -> list[str]:
    bad: list[str] = []
    for n, t in nm.items():
        if "http://" in t or "https://" in t:
            bad.append(f"S{n:02d}: 口播正文含 URL")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--dry-run", action="store_true", help="只打印将调用的字数，不写盘")
    args = ap.parse_args()
    run_dir = args.run_dir.expanduser().resolve()
    script_path = run_dir / "decks" / "speaker_script.md"
    if not script_path.is_file():
        print(f"❌ 缺少 {script_path}", file=sys.stderr)
        return 2

    expect = _slide_count(run_dir)
    before = parse_speaker_script(script_path, quiet=True)
    if expect and len(before) != expect:
        print(f"❌ 当前解析段数 {len(before)} 与 slides 页数 {expect} 不一致，请先修复格式。", file=sys.stderr)
        return 2

    raw = script_path.read_text(encoding="utf-8")
    header, segments = _split_header_and_segments(raw)

    cfg = _merge_speaker_config(run_dir)
    review_def = _defaults_llm_review()
    base_url = (
        (os.environ.get("OPENAI_BASE_URL") or "").strip()
        or str(cfg.get("openai_base_url") or review_def.get("openai_base_url") or "")
    ).strip()
    if not base_url:
        base_url = "https://api.openai.com/v1"
    raw_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
    api_key = resolve_openai_api_key_for_bearer(base_url, raw_key)
    if not api_key:
        print("❌ 无可用 API Key（本机请设 OPENAI_BASE_URL + LOCAL_OPENAI_API_KEY 等）", file=sys.stderr)
        return 2

    model = str(cfg.get("llm_model") or review_def.get("llm_model") or "gpt-4o-mini")
    try:
        timeout_sec = int(cfg.get("openai_timeout_sec") or review_def.get("openai_timeout_sec") or 600)
    except (TypeError, ValueError):
        timeout_sec = 600

    kws = cfg.get("project_keywords")
    kw_line = ""
    if isinstance(kws, list) and kws:
        kw_line = "须在口播全文自然覆盖（勿生硬堆砌）：" + "、".join(str(x) for x in kws if str(x).strip()) + "\n\n"

    system = (
        "你是中文互联网口播编辑。任务：在**不改变事实主张与证据指向**的前提下，"
        "让每段「口播正文」更顺口、更有钩子与听众对话感；少用公文套话。\n"
        "硬约束：\n"
        "1) 只输出从第一个「## S01:」开始到全文结束的内容；不要输出文件头、不要代码围栏。\n"
        "2) 保留段数与「## SNN:」行结构（N 与原标题可微调但须与输入同序同号）。\n"
        "3) 每段须保留「**口播正文**」与「**要点**」及要点下的 Markdown 列表。\n"
        "4) 「口播正文」内禁止出现 http:// 或 https:// 完整 URL；用「README」「USAGE 文档」「GitHub 页面」等可听指代。\n"
        "5) 禁止项目内部工程词：启动卡、qa_gate、runs/、异步沟通等。\n"
        "6) 子串质检：口播正文避免包含「说」字（如听说、讲述、说明等），避免单独使用「决定」；可改用「谈到」「写明」「定为」等。\n"
        "7) 不要为听感编造仓库里没有的新数字、新命令或新产品名。"
    )

    user = (
        f"{kw_line}"
        f"共 {len(before)} 段。请润色下列 Markdown（从 ## S01 起）：\n\n---\n{segments}\n---\n"
    )

    if args.dry_run:
        print(f"dry-run: segments_chars={len(segments)} model={model} base={base_url[:48]}…")
        return 0

    try:
        out = openai_chat_completions(
            base_url,
            api_key,
            model,
            system,
            user,
            timeout_sec=max(timeout_sec, 300),
            temperature=0.45,
        )
    except Exception as exc:
        print(f"❌ LLM 调用失败：{exc}", file=sys.stderr)
        return 1

    body = _strip_markdown_fences(out or "").strip()
    if not body.startswith("## S"):
        print("❌ 模型输出未以 ## S 开头", file=sys.stderr)
        return 1

    merged = header.rstrip() + "\n\n" + body.lstrip() + ("\n" if not body.endswith("\n") else "")

    tmp = run_dir / "decks" / ".speaker_script_polish_tmp.md"
    tmp.write_text(merged, encoding="utf-8")
    nm = parse_speaker_script(tmp, quiet=True)
    tmp.unlink(missing_ok=True)

    if len(nm) != len(before):
        print(f"❌ 润色后解析段数 {len(nm)} ≠ 润色前 {len(before)}，已放弃写盘。", file=sys.stderr)
        return 1
    http_err = _no_http_in_narration(nm)
    if http_err:
        print("❌ " + "; ".join(http_err), file=sys.stderr)
        return 1

    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = script_path.with_suffix(f".md.bak-polish-{ts}")
    shutil.copy2(script_path, bak)
    script_path.write_text(merged, encoding="utf-8")
    print(f"✓ 已备份 {bak.name}，并写入 {script_path.relative_to(REPO_ROOT)}")
    print("下一步：python tools/storyboard/sync_from_speaker_script.py --run-dir … --no-slides")
    print("        python tools/qa_gate.py --run-dir … --stage G --profile standard")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
