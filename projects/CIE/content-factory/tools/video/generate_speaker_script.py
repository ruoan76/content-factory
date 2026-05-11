#!/usr/bin/env python3
"""
从 article_release.md（优先）/article.md（回退）生成 decks/speaker_script.md（G 阶段口播真源）。

编排顺序：article → speaker_script → storyboard（不得从 storyboard 反推口播）。

口播稿结构约定（见 ``.cursor/rules/speaker-script-and-tts-pipeline.mdc``、
``BEST_PRACTICES.md``）：``**口播正文**`` 下为必念内容；``**要点**`` 及列表为
讲者备忘，TTS 不会收录——勿把必播句只写在要点里。页眉/节标题中的「秒」宜标为
规划或与 ``audio_master`` 下真时长区分，避免与成片 ``F_report`` 矛盾。

模型通道（见 config/defaults.yaml `speaker_script.llm_provider`）：

1) cursor_agent_cli — 与本机 Cursor CLI `agent` 同源（订阅内模型，`--model` 与 `agent models` 一致）。
   文档：https://cursor.com/docs/cli/overview · 认证：CURSOR_API_KEY 或 `agent login`。

2) openai_compatible — OpenAI 兼容 Chat Completions HTTP（与 Cursor 无关）。
   云端：OPENAI_API_KEY；可选 OPENAI_BASE_URL（默认 https://api.openai.com/v1）。
   本机 Ollama/LM Studio：见 ``docs/workflows/local-openai-llm-tooling.md``（``tools/llm/openai_compatible_client.py``）。

用法:
  python tools/video/generate_speaker_script.py --run-dir runs/<run_id>
  python tools/video/generate_speaker_script.py --run-dir runs/<run_id> --provider cursor_agent_cli
  python tools/video/generate_speaker_script.py --run-dir runs/<run_id> --no-llm
  python tools/video/generate_speaker_script.py --run-dir runs/<run_id> --self-check
  python tools/video/generate_speaker_script.py --run-dir runs/<run_id> --refine  # 自检失败时最多润色 1 轮（仅 openai_compatible）
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import shutil
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]


ENGINE_ROOT = Path(__file__).resolve().parent.parent.parent
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))

from tools.llm.openai_compatible_client import openai_chat_completions, resolve_openai_api_key_for_bearer
DEFAULTS_PATH = ENGINE_ROOT / "config" / "defaults.yaml"

# 与 qa_speaker_content / speaker_aesthetic_rubric 对齐的短摘要（注入 token 可控）
RUBRIC_SNIPPET = (
    "审美锚点：开场句式多样、控制长句密度、每段有证据点；绑定具体名词；中段或结尾给出可执行动作；"
    "少用「综上所述」「本文旨在」等公文套话；互联网口播需开篇有钩子、对听众直接对话感。"
)


def _normalize_project_keywords(cfg: dict[str, Any]) -> list[str]:
    raw = cfg.get("project_keywords")
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    if isinstance(raw, str):
        return [x.strip() for x in raw.split(",") if x.strip()]
    return []


def _prompt_cfg(cfg: dict[str, Any]) -> dict[str, Any]:
    p = cfg.get("prompt")
    return p if isinstance(p, dict) else {}


def _resolve_article_source(run_dir: Path) -> Path | None:
    candidates = [
        run_dir / "articles" / "article_release.md",
        run_dir / "articles" / "article.md",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists() or yaml is None:
        return {}
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data if isinstance(data, dict) else {}


def _merge_speaker_config(run_dir: Path) -> dict[str, Any]:
    base = _load_yaml(DEFAULTS_PATH).get("speaker_script") or {}
    run_yaml = run_dir / "run.yaml"
    if run_yaml.exists() and yaml is not None:
        merged = _load_yaml(run_yaml).get("speaker_script") or {}
        out = dict(base)
        out.update(merged)
        return out
    return dict(base)


def _load_slides_meta(run_dir: Path) -> tuple[list[str], list[str]]:
    """返回 (每页标题, slide_id 列表)。无 slides 时返回 ([], [])。"""
    path = run_dir / "decks" / "slides.json"
    if not path.exists():
        return [], []
    try:
        with open(path, encoding="utf-8") as f:
            deck = json.load(f)
    except (json.JSONDecodeError, OSError):
        return [], []
    slides = deck.get("slides") or []
    titles: list[str] = []
    ids: list[str] = []
    for s in slides:
        if not isinstance(s, dict):
            continue
        titles.append(str(s.get("title") or "未命名页"))
        ids.append(str(s.get("slide_id") or ""))
    return titles, ids


def _split_article_plain(article: str, n: int) -> list[str]:
    """无 LLM 时将正文近似均分为 n 段（按字符）。"""
    text = article.strip()
    if n <= 1:
        return [text]
    chunk = max(len(text) // n, 1)
    parts: list[str] = []
    for i in range(n):
        start = i * chunk
        end = (i + 1) * chunk if i < n - 1 else len(text)
        seg = text[start:end].strip()
        if seg:
            parts.append(seg)
    while len(parts) < n:
        parts.append(parts[-1] if parts else text)
    return parts[:n]


def _build_prompt(
    article: str,
    titles: list[str],
    lang: str,
    *,
    project_keywords: list[str],
    rubric_injection: bool,
) -> tuple[str, str]:
    system = (
        "你是专业互联网口播撰稿人，将长文章转化为面向短视频/知识类口播（TTS）的分段讲稿。"
        "风格要求：像优质知识区 UP 主——开篇有钩子（反问、对比、数字或悬念），少用公文套话"
        "（如「综上所述」「本文旨在」），多用自然口语衔接（如「这一页」「你可以」「如果你」）；"
        "每段保持「主张→证据或案例→对听众有什么用」；必须严格使用输出格式，"
        "除指定 Markdown 结构外避免符号堆砌。"
        "【念读边界】「口播正文」内禁止出现完整 http(s) 网址字符串；溯源请用机构名、文献/报告名、年份、"
        "章节号等可听锚点。链接若需要，只放在 `**要点**` 列表或配套文稿/视频简介，勿让 TTS 念字母串。"
        "【听众边界】不得出现项目内部用语（如「启动卡」「qa_gate」「异步沟通」「runs/xxx」等）；"
        "合规与预算约束请改写为听众可理解的话（如「不承诺医疗功效」「不涉及付费推广」），勿复述工程门禁名。"
    )
    if rubric_injection:
        system += "\n\n【审美约束摘要】" + RUBRIC_SNIPPET
    n = len(titles) if titles else 1
    title_hint = ""
    if titles:
        lines = "\n".join(f"  - 第{i+1}段标题栏请用：{t}" for i, t in enumerate(titles))
        title_hint = f"分段与幻灯片页数一致（共 {n} 段），每段一级标题格式为 `## SXX: …`，"
        title_hint += "建议副标题与下列页标题语义对应：\n" + lines + "\n"
    kw_block = ""
    if project_keywords:
        kw_block = (
            "\n须在口播全文自然覆盖以下专有名词或等价表达（勿生硬堆砌）："
            + "、".join(project_keywords)
            + "\n"
        )

    user = f"""语言：{lang}

全文如下（请在保留信息量的前提下改写为口播，禁止整段照抄堆砌）：

---
{article}
---

{kw_block}
请输出 **仅** Markdown 正文，共 {n} 个一级章节。每个章节格式必须如下（可复制结构）：

## S01: （本段短标题，可与幻灯片页题接近）（可选秒数如 24秒）

**口播正文**
（100～220 字为宜，一段内连续口语，不要列表符号；至少一两句直接对听众说「你/我们」，避免整段像论文摘要；
不要写 https:// 或 http:// 整链，引用用「某某机构官网」「某某年出土」「某整理本」等口语化溯源即可）

---

（重复 S02… 直到 S{n:02d}）

{title_hint}
"""
    return system, user


def _validate_has_body(md: str) -> bool:
    return "**口播正文**" in md or "口播正文" in md


def _strip_markdown_fences(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        lines = t.split("\n")
        if len(lines) >= 2 and lines[0].startswith("```"):
            end = None
            for i in range(1, len(lines)):
                if lines[i].strip() == "```":
                    end = i
                    break
            if end is not None:
                t = "\n".join(lines[1:end]).strip()
    return t


def _run_qa_speaker_content_self_check(run_dir: Path) -> tuple[int, dict[str, Any]]:
    """调用 qa_speaker_content.py；报告写入 qc/speaker_generate_self_check.json（不覆盖 G 阶段正式报告）。"""
    from tools.qa_gate import load_run_cfg, resolve_project_keywords, resolve_speaker_aesthetic_profile

    report_path = run_dir / "qc" / "speaker_generate_self_check.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    rc = load_run_cfg(run_dir)
    gp = rc.get("qc_profile")
    profile = resolve_speaker_aesthetic_profile(run_dir, gp)
    kw = resolve_project_keywords(run_dir)
    cmd = [
        sys.executable,
        str(ENGINE_ROOT / "tools" / "content" / "qa_speaker_content.py"),
        "--input",
        str(run_dir / "decks" / "speaker_script.md"),
        "--report",
        str(report_path),
        "--profile",
        profile,
        "--project-keywords",
        kw,
        "--run-dir",
        str(run_dir),
    ]
    cp = subprocess.run(cmd, cwd=str(ENGINE_ROOT), capture_output=True, text=True)
    try:
        rep: dict[str, Any] = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception:
        rep = {"passed": False, "blocking_issues": ["failed to read self-check report"]}
    return cp.returncode, rep


def _refine_speaker_markdown(
    full_md: str,
    issues: list[str],
    profile_label: str,
    base_url: str,
    api_key: str,
    model: str,
    timeout_sec: int,
) -> str | None:
    system = (
        "你是中文互联网口播编辑。根据下列门禁阻塞项对全文做最小必要改写；"
        "必须保留所有「## SNN:」章节与「**口播正文**」标记；"
        "输出完整 Markdown，不要代码围栏，不要解释。"
    )
    user = (
        f"当前审美 profile：{profile_label}\n\n"
        "阻塞项：\n"
        + "\n".join(f"- {x}" for x in issues)
        + "\n\n---\n\n请输出修订后的完整口播稿：\n\n"
        + full_md
    )
    try:
        return openai_chat_completions(
            base_url,
            api_key,
            model,
            system,
            user,
            timeout_sec=timeout_sec,
            temperature=0.55,
        )
    except Exception as exc:
        print(f"❌ 润色 API 失败：{exc}")
        return None


def _post_write_self_check(
    run_dir: Path,
    cfg: dict[str, Any],
    provider: str,
    speaker_script_path: Path,
    *,
    self_check: bool,
    refine: bool,
    refine_ctx: dict[str, Any] | None,
) -> bool:
    eff_self = self_check or refine or bool(cfg.get("self_check"))
    eff_refine = refine or bool(cfg.get("refine_on_fail"))
    if eff_refine:
        eff_self = True
    if not eff_self:
        return True
    _, rep = _run_qa_speaker_content_self_check(run_dir)
    if rep.get("passed"):
        print("✓ qa_speaker_content 自检通过（报告：qc/speaker_generate_self_check.json）")
        return True
    issues = [str(x) for x in (rep.get("blocking_issues") or [])]
    print(f"❌ qa_speaker_content 自检未通过：{issues}")
    if not eff_refine:
        return False
    if provider != "openai_compatible" or not refine_ctx:
        print("提示：--refine / speaker_script.refine_on_fail 仅支持 llm_provider=openai_compatible 且已配置 API。")
        return False
    from tools.qa_gate import load_run_cfg, resolve_speaker_aesthetic_profile

    rc = load_run_cfg(run_dir)
    pl = resolve_speaker_aesthetic_profile(run_dir, rc.get("qc_profile"))
    full = speaker_script_path.read_text(encoding="utf-8")
    timeout = int(refine_ctx.get("timeout_sec", 180))
    refined = _refine_speaker_markdown(
        full,
        issues,
        pl,
        str(refine_ctx["base_url"]),
        str(refine_ctx["api_key"]),
        str(refine_ctx["model"]),
        timeout,
    )
    if not refined or not refined.strip():
        print("❌ 润色无有效输出")
        return False
    speaker_script_path.write_text(refined.strip() + "\n", encoding="utf-8")
    print("✓ 已写入润色稿（最多 1 轮），复检中…")
    _, rep2 = _run_qa_speaker_content_self_check(run_dir)
    if rep2.get("passed"):
        print("✓ 复检通过（仍须正式跑 qa_gate --stage G）")
        return True
    print(f"❌ 复检仍失败：{rep2.get('blocking_issues')}")
    return False


def _run_cursor_agent_cli(
    run_dir: Path,
    cfg: dict[str, Any],
    lang: str,
    n: int,
) -> str | None:
    """调用本机 `agent -p`（Cursor CLI），与编辑器 Agent 共享模型与账号。"""
    agent_bin = shutil.which("agent")
    if not agent_bin:
        print(
            "❌ 未找到 Cursor CLI 命令 `agent`（需在 PATH 中）。"
            "安装见 https://cursor.com/docs/cli/overview",
        )
        return None

    model = str(cfg.get("cursor_agent_model") or cfg.get("llm_model") or "gpt-5.2")
    article_source = _resolve_article_source(run_dir)
    article_abs = str(article_source.resolve()) if article_source else str((run_dir / "articles" / "article.md").resolve())
    slides_path = run_dir / "decks" / "slides.json"
    slides_abs = str(slides_path.resolve()) if slides_path.exists() else ""
    slides_note = (
        f"若存在请阅读 `{slides_abs}` 以确定分段数与页标题。"
        if slides_abs
        else "无 slides.json 时按正文自然分段。"
    )

    kws = _normalize_project_keywords(cfg)
    pc = _prompt_cfg(cfg)
    rubric_injection = bool(pc.get("rubric_injection", True))
    extra_constraints = ""
    if kws:
        extra_constraints += "\n须在全文自然覆盖关键词：" + "、".join(kws) + "。\n"
    if rubric_injection:
        extra_constraints += "\n" + RUBRIC_SNIPPET + "\n"

    prompt = (
        "请只输出 Markdown 正文，不要输出代码块围栏以外的说明文字。\n\n"
        "任务：根据文章撰写互联网知识类 TTS 口播稿，多段「## S01 / S02 …」格式。\n\n"
        f"必读文件：{article_abs}\n"
        f"{slides_note}\n\n"
        "格式要求（每一段）：\n"
        "## SNN: 短标题（可与幻灯片页题接近）\n\n"
        "**口播正文**\n"
        f"一段连续口语（约 100～220 字，语言：{lang}）\n\n"
        f"分段数：尽量与幻灯片页数一致（约 {n} 段）；若无 slides，则约 {n} 段。\n"
        "不要输出「以下是口播」等套话。"
        f"{extra_constraints}"
    )

    cmd = [
        agent_bin,
        "-p",
        "--output-format",
        "text",
        "--model",
        model,
        prompt,
    ]
    print(f"✓ 调用 Cursor CLI：{agent_bin} -p --model {model} …")
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=900,
            cwd=str(ENGINE_ROOT),
            env=os.environ,
        )
    except subprocess.TimeoutExpired:
        print("❌ Cursor CLI 执行超时（>900s）")
        return None

    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()
        print(f"❌ Cursor CLI 退出码 {r.returncode}")
        if err:
            print(err[:2000])
        return None

    out = _strip_markdown_fences(r.stdout or "")
    return out.strip() or None


def generate_speaker_script_from_article(
    run_dir: Path,
    *,
    no_llm: bool = False,
    force: bool = False,
    provider_override: str | None = None,
    self_check: bool = False,
    refine: bool = False,
) -> bool:
    article_path = _resolve_article_source(run_dir)
    speaker_script_path = run_dir / "decks" / "speaker_script.md"
    if article_path is None:
        print(f"❌ 文章源不存在：{run_dir / 'articles' / 'article_release.md'} 或 {run_dir / 'articles' / 'article.md'}")
        return False
    if speaker_script_path.exists() and not force:
        print(f"❌ 已存在 {speaker_script_path}，如需覆盖请加 --force")
        return False

    article = article_path.read_text(encoding="utf-8")
    cfg = _merge_speaker_config(run_dir)
    lang = cfg.get("lang") or "zh-CN"
    titles, _ = _load_slides_meta(run_dir)
    n = len(titles) if titles else max(1, len([p for p in re.split(r"\n{2,}", article) if p.strip()]) or 1)

    speaker_script_path.parent.mkdir(parents=True, exist_ok=True)

    if no_llm:
        segments = _split_article_plain(article, n)
        source_name = article_path.name
        lines: list[str] = [
            "# 演讲者脚本（自动生成 · --no-llm）\n",
            f"> 由 `{source_name}` 均分 {n} 段，仅作占位；发布前请人工润色或改用 LLM 生成。\n\n---\n\n",
        ]
        for i, seg in enumerate(segments, start=1):
            title = titles[i - 1] if i - 1 < len(titles) else f"第 {i} 段"
            lines.append(f"## S{i:02d}: {title}\n\n**口播正文**\n{seg}\n\n---\n\n")
        speaker_script_path.write_text("".join(lines), encoding="utf-8")
        print(f"✓ 已写入（无 LLM）：{speaker_script_path}")
        return _post_write_self_check(
            run_dir,
            cfg,
            "no_llm",
            speaker_script_path,
            self_check=self_check,
            refine=refine,
            refine_ctx=None,
        )

    if provider_override:
        cfg["llm_provider"] = provider_override

    provider = str(cfg.get("llm_provider") or "openai_compatible").strip().lower()
    if provider in ("cursor", "cursor_cli", "cursor_agent"):
        provider = "cursor_agent_cli"

    content: str | None = None
    source_label = ""
    refine_ctx: dict[str, Any] | None = None

    if provider == "cursor_agent_cli":
        content = _run_cursor_agent_cli(run_dir, cfg, lang, n)
        source_label = "Cursor CLI（agent）"
        if content is None:
            print(
                "提示：可改 `speaker_script.llm_provider: openai_compatible` 并设置 OPENAI_API_KEY，"
                "或先用 --no-llm。",
            )
            return False
    else:
        base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
        raw_key = os.environ.get("OPENAI_API_KEY", "").strip()
        api_key = resolve_openai_api_key_for_bearer(base_url, raw_key)
        if not api_key:
            print(
                "❌ llm_provider=openai_compatible 但无可用 API Key（云端请设 OPENAI_API_KEY；"
                "本机 OpenAI 兼容请设 OPENAI_BASE_URL 指向 Ollama/LM Studio，可选 LOCAL_OPENAI_API_KEY）。\n"
                "   若要用 Cursor 订阅模型，请在 defaults.yaml / run.yaml 设 "
                "`speaker_script.llm_provider: cursor_agent_cli` 并安装 `agent` CLI。",
            )
            return False

        model = str(cfg.get("llm_model") or "gpt-4o-mini")
        timeout_sec = int(cfg.get("openai_timeout_sec") or 120)
        refine_ctx = {
            "base_url": base_url,
            "api_key": api_key,
            "model": model,
            "timeout_sec": max(timeout_sec, 180),
        }

        kws = _normalize_project_keywords(cfg)
        pc = _prompt_cfg(cfg)
        rubric_injection = bool(pc.get("rubric_injection", True))
        system, user = _build_prompt(
            article,
            titles,
            lang,
            project_keywords=kws,
            rubric_injection=rubric_injection,
        )
        try:
            content = openai_chat_completions(
                base_url,
                api_key,
                model,
                system,
                user,
                timeout_sec=timeout_sec,
                temperature=0.55,
            )
        except urllib.error.HTTPError as e:
            print(f"❌ API HTTP 错误：{e.code} {e.reason}")
            try:
                print(e.read().decode("utf-8", errors="replace")[:800])
            except Exception:
                pass
            return False
        except Exception as e:
            print(f"❌ 调用 LLM 失败：{e}")
            return False
        source_label = f"OpenAI 兼容 API（{model}）"

    if not content:
        return False

    if not _validate_has_body(content):
        print("⚠️  模型输出未检测到「口播正文」标记，仍写入文件，请人工检查。")
    header = f"# 演讲者脚本（{source_label} 生成）\n\n"
    speaker_script_path.write_text(header + content + "\n", encoding="utf-8")
    print(f"✓ speaker_script.md 已生成：{speaker_script_path}")
    return _post_write_self_check(
        run_dir,
        cfg,
        provider,
        speaker_script_path,
        self_check=self_check,
        refine=refine,
        refine_ctx=refine_ctx,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="从 article_release.md/article.md 生成 decks/speaker_script.md（口播真源，G 阶段）",
    )
    parser.add_argument("--run-dir", required=True, type=Path, help="Run 目录")
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="不用 API，将正文按段均分写入标准格式（占位）",
    )
    parser.add_argument("--force", action="store_true", help="覆盖已有 speaker_script.md")
    parser.add_argument(
        "--provider",
        choices=["cursor_agent_cli", "openai_compatible"],
        default=None,
        help="覆盖配置中的 speaker_script.llm_provider",
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="写盘后运行 qa_speaker_content（报告 qc/speaker_generate_self_check.json）",
    )
    parser.add_argument(
        "--refine",
        action="store_true",
        help="自检失败时最多润色 1 轮（仅 openai_compatible）；隐含 --self-check",
    )
    args = parser.parse_args()
    run_dir = args.run_dir.expanduser().resolve()
    if not run_dir.is_dir():
        print(f"❌ 不是目录：{run_dir}")
        return 1
    ok = generate_speaker_script_from_article(
        run_dir,
        no_llm=args.no_llm,
        force=args.force,
        provider_override=args.provider,
        self_check=args.self_check,
        refine=args.refine,
    )
    if ok:
        print("\n下一步：审阅口播稿 → E 阶段写 storyboard.json（voiceover 对齐）→ TTS")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
