#!/usr/bin/env python3
"""B/A/C 段文章管线 LLM 审稿：按 quality-gates §6.4 组包，产出 qc/*_llm_review.json。

- ``--dry-run``：只打印组包后的 user 提示（不落盘、不调 API）。
- **OpenAI 兼容**：默认 ``OPENAI_BASE_URL`` 取自 ``config/defaults.yaml`` → ``llm_article_review.openai_base_url``（仓库默认本机 Ollama ``http://127.0.0.1:11434/v1``），可用环境变量覆盖；密钥见 ``docs/workflows/local-openai-llm-tooling.md``（``tools/llm/openai_compatible_client.py``）。
- **Cursor CLI**：``llm_provider: cursor_agent_cli``（``run.yaml`` / ``defaults.yaml`` 的 ``llm_article_review``，或与 ``speaker_script.llm_provider`` 对齐）；本机 PATH 须有 ``agent``。
- 产出前用 ``llm_article_review_report.schema.json`` 校验；失败则退出码 1。
- ``--mode revise_suggest``：**C 段**须一次审完全文（不得被 ``--max-article-chunk-chars`` 切成多块，否则退出码 2）；模型必须返回 trim 后 **≥200** 字符的 ``revised_article_markdown``（全文改稿），并额外落盘 ``qc/C_article_revised.part01of01.md``；B/A 段该字段仍强制为 null。
- ``--apply-revised-to-article``：把 ``qc/C_article_revised*.md`` 覆盖写入 ``c_article_path()``（``article_release.md`` 优先）；可用 ``--revised-md`` 指定文件；``--dry-run`` 仅打印意图。

用法示例::

  python tools/run/llm_article_pipeline_review.py --run-dir runs/<id> --stage B --dry-run
  python tools/run/llm_article_pipeline_review.py --run-dir runs/<id> --stage C --mode advisory
  python tools/run/llm_article_pipeline_review.py --run-dir runs/<id> --stage C --mode revise_suggest
  python tools/run/llm_article_pipeline_review.py --run-dir runs/<id> --apply-revised-to-article
  python tools/run/llm_article_pipeline_review.py --run-dir runs/<id> --stage B --provider cursor_agent_cli
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULTS_YAML_PATH = REPO_ROOT / "config" / "defaults.yaml"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.llm.openai_compatible_client import openai_chat_completions, resolve_openai_api_key_for_bearer

SCHEMA_PATH = REPO_ROOT / "skills" / "_shared" / "schemas" / "llm_article_review_report.schema.json"
PROMPT_VERSION = "2026-05-08-article-review-v3"

PRIOR_LLM_REVIEW_MAX_CHARS = 3500

# 阶段专属顾问指令（接在共用 system 前缀之后）
_STAGE_SYSTEM_B = """
## B 段（主题）追加任务
- 核对 theme_candidates 与启动卡 domain / 目标受众 / 证据强度：选题是否具备「外行 30 秒内能抓住的矛盾或误读」作为故事钩子；selected 是否给出可复述的单一主命题（非口号堆砌）。
- 评估传播风险：选题是否易引发误读式病毒传播；可用 info 提示。
- 若无 issues，summary 须一句话说明「钩子 + 主命题是否成立」的依据；禁止仅复述任务书。
"""

_STAGE_SYSTEM_A = """
## A 段（调研材料）追加任务
- 深度支撑：source_index 与 deep_research 摘录是否足以支撑「为何常见读法会错」的机制层解释，而非仅书目/链接罗列。
- 异文、出土、简号级断言：材料中未给出简号/页码/整理本信息时，若正文计划写强断言，应在 issues 中标 evidence_gap（severity 至少 warn）。
- 正文计划引用的专著名：若无法映射到 source_index 的某条 id 之语义范围，用 index_note_divergence 或 source_gap 指出。
"""

_STAGE_SYSTEM_C = """
## C 段（成稿）追加任务：传播、易懂、深度、听故事
在既有合规审查之外，须从「听众一路听下去」审视正文（本块）；issues 的 detail 建议用前缀 [叙事]、[易懂]、[深度]、[传播] 便于统计；category 仍用现有枚举（优先 structure；语气红线用 tone_compliance；证据用 claim_evidence）。

1) 听故事弧线（structure，detail 以 [叙事] 开头）
- 开场是否尽快给出具体张力（误读/悖论/听众痛点），而非元说明占满首屏。
- 中段是否有「误解→正读→一句收束」的节奏；章节是否像推进而非并列词条。
- 结尾可带走清单是否与开头钩子呼应。

2) 易懂（structure 或 other，[易懂]）
- 术语首次出现是否有人话释义；长句密度；是否先类比/画面后抽象（口播友好）。

3) 深度（structure 或 claim_evidence，[深度]）
- 是否有一层可理解的因果/对比机制；避免参考书堆砌冒充推理深度。

4) 传播（structure，[传播]）
- 是否有 1～3 段可被截取、且有前文的金句段（非标题党）；小标题是否利于理解与中性转发描述。

5) 闭环前序审稿（若 user 中提供 4b 摘要）
- 对 A/B 中 severity 为 warn/critical 或 evidence_gap 为 true 的条目：须在 issues 中说明正文是否已解决；未解决则 summary 不得写「已全部无问题」类表述。

禁止为听感编造事实；缺材料仍须 evidence_gap。
"""

STARTUP_KEYS = (
    "任务意图",
    "主题范围(domain)",
    "证据强度",
    "发布语气",
    "发布约束",
    "红灯预算边界",
)

VALID_ACTIONS = frozenset({"human", "patch_article", "patch_research", "defer"})
# 与 skills/_shared/schemas/llm_article_review_report.schema.json 中 issues[].category 枚举一致
ALLOWED_ISSUE_CATEGORIES = frozenset(
    {
        "topic_alignment",
        "source_gap",
        "structure",
        "claim_evidence",
        "tone_compliance",
        "longform",
        "index_note_divergence",
        "other",
    }
)


def _load_yaml_run_cfg(run_dir: Path) -> dict[str, Any]:
    p = run_dir / "run.yaml"
    if not p.is_file():
        return {}
    try:
        import yaml

        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _load_defaults_yaml() -> dict[str, Any]:
    if not DEFAULTS_YAML_PATH.is_file():
        return {}
    try:
        import yaml

        data = yaml.safe_load(DEFAULTS_YAML_PATH.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def merge_llm_article_review_cfg(run_dir: Path) -> dict[str, Any]:
    """合并 config/defaults.yaml、run.yaml 的 llm_article_review；缺项回退 speaker_script。"""
    defaults = _load_defaults_yaml()
    run_cfg = _load_yaml_run_cfg(run_dir)
    base: dict[str, Any] = {}
    lar_def = defaults.get("llm_article_review")
    if isinstance(lar_def, dict):
        base.update(lar_def)
    lar_run = run_cfg.get("llm_article_review")
    if isinstance(lar_run, dict):
        base.update(lar_run)

    ss_def = defaults.get("speaker_script") if isinstance(defaults.get("speaker_script"), dict) else {}
    ss_run = run_cfg.get("speaker_script") if isinstance(run_cfg.get("speaker_script"), dict) else {}

    if not str(base.get("llm_provider") or "").strip():
        base["llm_provider"] = ss_run.get("llm_provider") or ss_def.get("llm_provider") or "openai_compatible"
    if base.get("llm_model") in (None, ""):
        base["llm_model"] = ss_run.get("llm_model") or ss_def.get("llm_model") or "gpt-4o-mini"
    if base.get("cursor_agent_model") in (None, ""):
        base["cursor_agent_model"] = ss_run.get("cursor_agent_model") or ss_def.get("cursor_agent_model") or "gpt-5.2"
    if not base.get("cursor_agent_timeout_sec"):
        base["cursor_agent_timeout_sec"] = 900
    return base


def normalize_llm_provider(raw: str | None) -> str:
    v = (raw or "openai_compatible").strip().lower()
    if v in ("cursor", "cursor_cli", "cursor_agent"):
        return "cursor_agent_cli"
    return v


def _strip_json_fences(text: str) -> str:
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


def run_cursor_agent_review(
    system: str,
    user: str,
    *,
    model: str,
    timeout_sec: int,
) -> str | None:
    """调用本机 ``agent -p``，与 ``generate_speaker_script`` 一致。"""
    agent_bin = shutil.which("agent")
    if not agent_bin:
        print(
            "❌ 未找到 Cursor CLI 命令 `agent`（需在 PATH 中）。"
            "安装见 https://cursor.com/docs/cli/overview",
            file=sys.stderr,
        )
        return None
    prompt = (
        "你只输出一个 JSON 对象（可含 Markdown 代码围栏，脚本会剥离）。\n\n"
        f"### system\n{system}\n\n### user\n{user}\n"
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
    print(f"✓ 调用 Cursor CLI：{agent_bin} -p --model {model} …", file=sys.stderr)
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=max(60, timeout_sec),
            cwd=str(REPO_ROOT),
            env=os.environ,
        )
    except subprocess.TimeoutExpired:
        print(f"❌ Cursor CLI 执行超时（>{timeout_sec}s）", file=sys.stderr)
        return None
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()
        print(f"❌ Cursor CLI 退出码 {r.returncode}", file=sys.stderr)
        if err:
            print(err[:2000], file=sys.stderr)
        return None
    out = _strip_json_fences(r.stdout or "")
    return out.strip() or None


def invoke_review_llm(
    *,
    provider: str,
    system: str,
    user: str,
    openai_base_url: str,
    openai_api_key: str,
    openai_model: str,
    openai_timeout_sec: int,
    cursor_model: str,
    cursor_timeout_sec: int,
) -> str:
    if provider == "cursor_agent_cli":
        raw = run_cursor_agent_review(system, user, model=cursor_model, timeout_sec=cursor_timeout_sec)
        if raw is None:
            raise RuntimeError("Cursor CLI 无有效输出")
        return raw
    return openai_chat_completions(
        openai_base_url,
        openai_api_key,
        openai_model,
        system,
        user,
        timeout_sec=openai_timeout_sec,
        temperature=0.35,
    )


def resolve_run_id(run_dir: Path, run_cfg: dict[str, Any]) -> str:
    rid = run_cfg.get("run_id")
    if isinstance(rid, str) and rid.strip():
        return rid.strip()
    return run_dir.name


def parse_llm_json_object(text: str) -> dict[str, Any]:
    """从模型输出中解析单个 JSON object。"""
    t = _strip_json_fences(text)
    start = t.find("{")
    end = t.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("输出中未找到 JSON 对象")
    return json.loads(t[start : end + 1])


def load_startup_excerpt(run_dir: Path) -> tuple[str, bool]:
    card = run_dir / "启动确认卡.md"
    if not card.is_file():
        return "(启动确认卡.md 缺失；请补全后再审稿。)\n", True
    from tools.run.validate_startup_card import parse_startup_card

    data = parse_startup_card(card)
    lines: list[str] = []
    for k in STARTUP_KEYS:
        v = (data.get(k) or "").strip()
        if v:
            lines.append(f"- {k}: {v}")
    body = "\n".join(lines) if lines else "(启动卡中未解析到 §6.4 所列关键字段)\n"
    # 未脱敏全文未入包；仅关键行不算 truncated
    return body + "\n", False


def theme_body(run_dir: Path) -> str:
    p = run_dir / "themes" / "theme_candidates.json"
    if not p.is_file():
        return "(themes/theme_candidates.json 缺失)\n"
    return p.read_text(encoding="utf-8") + "\n"


def a_report_passed(run_dir: Path) -> bool:
    rp = run_dir / "qc" / "A_report.json"
    if not rp.is_file():
        return False
    try:
        return bool(json.loads(rp.read_text(encoding="utf-8")).get("passed"))
    except Exception:
        return False


def summarize_source_index(run_dir: Path, max_json_chars: int) -> tuple[str, bool]:
    p = run_dir / "raw" / "source_index.json"
    if not p.is_file():
        return "(raw/source_index.json 缺失)\n", False
    raw = p.read_text(encoding="utf-8")
    truncated = len(raw) > max_json_chars
    snippet = raw[:max_json_chars] if truncated else raw
    if truncated:
        snippet += "\n…(truncated; set higher --max-source-index-chars)\n"
    return snippet + "\n", truncated


def deep_research_excerpt(run_dir: Path, max_chars: int) -> tuple[str, bool]:
    p = run_dir / "raw" / "notes" / "deep_research.md"
    if not p.is_file():
        return "(raw/notes/deep_research.md 缺失)\n", False
    text = p.read_text(encoding="utf-8")
    lines = text.splitlines()
    heads = [ln for ln in lines[:80] if ln.strip().startswith("#")]
    head_block = "\n".join(heads[:40]) if heads else ""
    body = text[:max_chars]
    truncated = len(text) > max_chars
    if truncated:
        body += "\n…(truncated)\n"
    out = f"### 章节标题（摘录）\n{head_block}\n\n### 正文开头（前 {max_chars} 字）\n{body}\n"
    return out, truncated


def c_article_path(run_dir: Path) -> Path | None:
    for rel in ("articles/article_release.md", "articles/article.md"):
        cand = run_dir / rel
        if cand.is_file():
            return cand
    return None


def discover_revised_article_markdown_file(run_dir: Path, explicit: Path | None) -> Path:
    """返回改稿 Markdown 路径；explicit 优先，否则在 qc/ 下解析 C_article_revised*.md。"""
    if explicit is not None:
        p = explicit.expanduser().resolve()
        if not p.is_file():
            raise ValueError(f"--revised-md 不是文件: {p}")
        return p
    qc = run_dir / "qc"
    if not qc.is_dir():
        raise ValueError("run 目录下缺少 qc/")
    hits = sorted(qc.glob("C_article_revised*.md"))
    if not hits:
        raise ValueError("未找到 qc/C_article_revised*.md；请先执行 --stage C --mode revise_suggest")
    if len(hits) == 1:
        return hits[0]
    pref = qc / "C_article_revised.part01of01.md"
    if pref.is_file():
        return pref
    raise ValueError(
        f"发现 {len(hits)} 个 C_article_revised*.md，无法自动选择；请传 --revised-md 或只保留一份改稿"
    )


def apply_revised_article_to_article(run_dir: Path, *, revised_md: Path | None, dry_run: bool) -> int:
    """将改稿覆盖写入 c_article_path() 指向的文件（article_release 优先于 article）。"""
    dest = c_article_path(run_dir)
    if dest is None:
        print("❌ 未找到 articles/article_release.md 或 articles/article.md", file=sys.stderr)
        return 2
    try:
        src = discover_revised_article_markdown_file(run_dir, revised_md)
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2
    body = src.read_text(encoding="utf-8")
    if len(body.strip()) < 200:
        print("❌ 改稿文件过短（<200 字符 trim），拒绝覆盖正文。", file=sys.stderr)
        return 2
    if dry_run:
        n = dest.stat().st_size if dest.is_file() else 0
        rel_s = src.relative_to(REPO_ROOT) if src.is_relative_to(REPO_ROOT) else src
        rel_d = dest.relative_to(REPO_ROOT) if dest.is_relative_to(REPO_ROOT) else dest
        print(f"dry-run: 将把 {rel_s} → {rel_d}（当前正文约 {n} 字节）")
        return 0
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = dest.with_suffix(dest.suffix + f".bak-revised-{ts}")
    shutil.copy2(dest, bak)
    dest.write_text(body, encoding="utf-8")
    rel_d = dest.relative_to(REPO_ROOT) if dest.is_relative_to(REPO_ROOT) else dest
    print(f"✓ 已备份 {bak.name}；已写入 {rel_d}")
    print("下一步：python tools/qa_gate.py --run-dir … --stage C --profile standard")
    return 0


def c_integrity_blockers(run_dir: Path) -> str:
    p = run_dir / "qc" / "C_integrity_report.json"
    if not p.is_file():
        return "(qc/C_integrity_report.json 不存在；可忽略)\n"
    try:
        rep = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return "(C_integrity_report.json 无法解析)\n"
    blockers = rep.get("blockers") or []
    warns = rep.get("warnings") or []
    parts = []
    if blockers:
        parts.append("### blockers\n" + "\n".join(f"- {b}" for b in blockers[:50]))
    if warns:
        parts.append("### warnings（摘录）\n" + "\n".join(f"- {w}" for w in warns[:30]))
    return "\n".join(parts) + "\n" if parts else "(integrity 无 blockers/warnings)\n"


def chunk_markdown_by_size(md: str, max_chars: int) -> list[str]:
    if len(md) <= max_chars:
        return [md]
    blocks = re.split(r"(?m)(?=^## )", md)
    blocks = [b for b in blocks if b.strip()]
    if not blocks:
        return [md[:max_chars]]
    merged: list[str] = []
    buf = ""
    for b in blocks:
        if len(buf) + len(b) > max_chars and buf:
            merged.append(buf)
            buf = b
        elif len(b) > max_chars:
            if buf:
                merged.append(buf)
                buf = ""
            for i in range(0, len(b), max_chars):
                merged.append(b[i : i + max_chars])
        else:
            buf += b
    if buf.strip():
        merged.append(buf)
    return merged if merged else [md[:max_chars]]


def _stage_system_suffix(stage: str) -> str:
    if stage == "B":
        return _STAGE_SYSTEM_B
    if stage == "A":
        return _STAGE_SYSTEM_A
    if stage == "C":
        return _STAGE_SYSTEM_C
    return ""


def build_system_prompt(mode: str, stage: str) -> str:
    revise = mode == "revise_suggest"
    if revise and stage == "C":
        mode_line = (
            "revise_suggest（C 段）：除 issues/summary 等字段外，**必须**输出字符串类型、trim 后长度≥200 的 "
            "`revised_article_markdown`，内容为对 user 中「### 6) 文章真源」代码围栏内 **整篇** Markdown 的修订稿；"
            "禁止该字段为 null、空串或仅空白；禁止仅用 patch_outline 代替全文改稿。详见下文「## revise_suggest（C 段）硬性契约」。"
        )
    elif revise:
        mode_line = "revise_suggest（B/A 段）：`revised_article_markdown` 必须为 JSON null（本段仅审主题/调研，不改 article 正文）。"
    else:
        mode_line = "advisory：`revised_article_markdown` 必须为 JSON null。"
    base = f"""你是中文长内容编辑与质检，负责 B/A/C 管线结构化审稿。
必须遵守：不得编造未出现在所给材料中的强事实（数字、年代、出土编号、具体 URL 等）。
若需补事实但材料不足，将对应 issue 的 evidence_gap 设为 true，severity 至少 warn。
除合规维度外，须从受众听感与传播顾问角出力评价；不得为叙事效果编造未在给定材料中出现的事实。

输出要求：仅输出一个合法 JSON 对象（不要 Markdown 解释），字段须满足：
- run_id, stage, prompt_version, issues（数组；无问题可为空数组）
- issues 每项必填：severity（info|warn|critical）、category、detail、evidence_gap（boolean）
- category 取值：topic_alignment|source_gap|structure|claim_evidence|tone_compliance|longform|index_note_divergence|other
- 可选：suggested_action（human|patch_article|patch_research|defer）、location、summary、passed_advisory、truncated、chunk_index、chunk_total、patch_outline

当前模式：{mode_line}
prompt_version 请填：{PROMPT_VERSION}
"""
    base = base + _stage_system_suffix(stage)
    if revise and stage == "C":
        base += (
            "\n\n## revise_suggest（C 段）硬性契约\n"
            "1) `revised_article_markdown`：非 null 的 string；trim 后字符数 ≥ 200。\n"
            "2) 内容须覆盖「### 6) 文章真源」中 ```markdown … ``` 内的全文（可润色句读、调整小节顺序与标题措辞；"
            "不得引入所给材料中未出现的可验证新事实；不得删除文章顶层 `#` 标题）。\n"
            "3) JSON 内长字符串须合法转义；不要用 Markdown 代码围栏包裹整个 JSON。\n"
        )
    return base


def startup_article_delivery_excerpt(run_dir: Path) -> str:
    """启动卡中与篇幅/时长相关的行，供 C 段对照 longform。"""
    card = run_dir / "启动确认卡.md"
    if not card.is_file():
        return ""
    from tools.run.validate_startup_card import parse_startup_card

    data = parse_startup_card(card)
    keys = ("文章目标篇幅", "目标页数", "目标视频时长秒", "视频目标时长秒", "PPT页数目标")
    lines = []
    for k in keys:
        v = (data.get(k) or "").strip()
        if v:
            lines.append(f"- {k}: {v}")
    return "\n".join(lines) if lines else ""


def format_one_prior_review(label: str, path: Path) -> str:
    lines = [f"#### {label}_llm_review（{path.name}）"]
    if not path.is_file():
        lines.append("（文件不存在）")
        return "\n".join(lines) + "\n"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        lines.append(f"（无法解析 JSON：{exc}）")
        return "\n".join(lines) + "\n"
    lines.append(f"- prompt_version: {data.get('prompt_version', '')}")
    summ = data.get("summary")
    if isinstance(summ, str) and summ.strip():
        lines.append(f"- summary: {summ.strip()}")
    iss = data.get("issues")
    if isinstance(iss, list) and iss:
        lines.append("- issues:")
        for it in iss:
            if not isinstance(it, dict):
                continue
            d = str(it.get("detail", "")).replace("\n", " ").strip()
            if len(d) > 480:
                d = d[:477] + "…"
            lines.append(
                f"  - [{it.get('severity')}] {it.get('category')} evidence_gap={it.get('evidence_gap')!s}: {d}"
            )
    return "\n".join(lines) + "\n"


def prior_llm_reviews_excerpt(run_dir: Path, max_chars: int = PRIOR_LLM_REVIEW_MAX_CHARS) -> str:
    qc = run_dir / "qc"
    parts = [
        format_one_prior_review("B", qc / "B_llm_review.json"),
        format_one_prior_review("A", qc / "A_llm_review.json"),
    ]
    text = "\n".join(parts).strip() + "\n"
    if len(text) > max_chars:
        text = text[: max_chars - 40] + "\n…(前序审稿摘录已截断；以 qc/*.json 原件为准)\n"
    return text


def article_block_stats_line(
    article_text: str,
    chunk_index: int | None,
    chunk_total: int | None,
) -> str:
    body = article_text or ""
    n = len(body)
    h2 = len(re.findall(r"(?m)^##\s+", body))
    ci = chunk_index if chunk_index is not None else 0
    ct = chunk_total if chunk_total is not None else 1
    return f"- UTF-8 字符数（本块）: {n}\n- 二级标题(##)数（本块）: {h2}\n- chunk: {ci + 1}/{ct}\n"


def advisory_should_fail_on_issues(issues: list[Any]) -> bool:
    """存在 critical，或 evidence_gap 且 warn+ 时，passed_advisory 须为 false（后处理强制）。"""
    for it in issues:
        if not isinstance(it, dict):
            continue
        sev = str(it.get("severity") or "").lower()
        if sev == "critical":
            return True
        if it.get("evidence_gap") is True and sev in ("warn", "critical"):
            return True
    return False


def build_user_message(
    stage: str,
    run_dir: Path,
    *,
    startup_excerpt: str,
    startup_trunc: bool,
    max_dr: int,
    max_si: int,
    article_text: str | None,
    article_trunc: bool,
    chunk_index: int | None,
    chunk_total: int | None,
    integrity_excerpt: str,
    mode: str = "advisory",
) -> tuple[str, bool]:
    """返回 (user 文本, 组包内是否发生截断)."""
    truncated_pack = startup_trunc
    parts: list[str] = [
        f"## 审稿阶段：{stage}",
        "",
        "### 1) 启动卡关键字段（§6.4）",
        startup_excerpt,
        f"(启动卡摘要 truncated={startup_trunc})",
        "",
    ]
    if stage in {"B", "A", "C"}:
        parts += ["### 2) themes/theme_candidates.json", theme_body(run_dir), ""]
    if stage in {"A", "C"}:
        si, si_t = summarize_source_index(run_dir, max_si)
        dr, dr_t = deep_research_excerpt(run_dir, max_dr)
        truncated_pack = truncated_pack or si_t or dr_t
        parts += [
            "### 3) raw/source_index.json（摘录）",
            si,
            f"(source_index truncated={si_t})",
            "",
            "### 4) deep_research.md（标题 + 开头）",
            dr,
            f"(deep_research truncated={dr_t})",
            "",
        ]
    if stage == "C":
        truncated_pack = truncated_pack or article_trunc
        parts += [
            "### 4b) 前序 LLM 审稿摘要（C 段须逐项闭环；原件在 qc/B_llm_review.json、qc/A_llm_review.json）",
            prior_llm_reviews_excerpt(run_dir),
            "",
        ]
        delivery = startup_article_delivery_excerpt(run_dir).strip()
        if delivery:
            parts += [
                "### 4c) 启动卡中的篇幅/时长目标（节选）",
                delivery,
                "",
                "若本块字数与「文章目标篇幅」差距大且正文未声明纲要/备料阶段，可用 longform 给出 info 或 warn。",
                "",
            ]
        parts += [
            "### 5) 文章本块统计",
            article_block_stats_line(article_text or "", chunk_index, chunk_total),
            f"(文章 truncated={article_trunc}; chunk_index={chunk_index}; chunk_total={chunk_total})",
            "",
            "### 6) 文章真源（本块）",
            "```markdown\n",
            article_text or "(无正文)\n",
            "```\n",
            "",
            "### 7) qa_content_integrity 摘录（若有）",
            integrity_excerpt,
            "",
        ]
        if mode == "revise_suggest":
            parts += [
                "### 【改稿模式】与 JSON 字段对齐",
                "- 上栏「### 6) 文章真源」即待修订全文；你的 `revised_article_markdown` 须为该全文的修订版（非摘要、非 diff）。",
                "- 若你认为改动极小，仍须输出完整正文字符串以满足长度与可合并需求。",
                "",
            ]
    parts += [
        "请输出 JSON。若无问题，issues 可为空数组；summary 一两句概括。",
        "passed_advisory 表示「顾问视角是否认为可放行」——不替代 qa_gate。",
    ]
    if stage == "C":
        parts += [
            "C 段：若 4b 中存在 warn/critical 或 evidence_gap 条目，issues 中须说明正文是否已解决；未解决则 summary 不得声称「全无问题」。",
            "后处理规则：存在 severity=critical，或 evidence_gap=true 且 severity∈{warn,critical} 的 issue 时，passed_advisory 将强制为 false。",
        ]
    return "\n".join(parts), truncated_pack


def normalize_report(
    raw: dict[str, Any],
    *,
    run_id: str,
    stage: str,
    mode: str,
    truncated: bool,
    chunk_index: int | None,
    chunk_total: int | None,
) -> dict[str, Any]:
    out = dict(raw)
    out["run_id"] = run_id
    out["stage"] = stage
    out["prompt_version"] = str(out.get("prompt_version") or PROMPT_VERSION)
    if "issues" not in out or not isinstance(out["issues"], list):
        out["issues"] = []
    for issue in out["issues"]:
        if not isinstance(issue, dict):
            continue
        raw_cat = str(issue.get("category") or "").strip()
        if raw_cat not in ALLOWED_ISSUE_CATEGORIES:
            issue["category"] = "other"
            if raw_cat:
                d0 = str(issue.get("detail") or "").strip()
                prefix = f"[原category={raw_cat}] "
                issue["detail"] = prefix + d0 if d0 else prefix.rstrip()
        if "evidence_gap" not in issue:
            issue["evidence_gap"] = False
        sa = issue.get("suggested_action")
        if sa is not None and sa not in VALID_ACTIONS:
            issue.pop("suggested_action", None)
    pa = out.get("passed_advisory")
    if not isinstance(pa, bool):
        pa = True
    if advisory_should_fail_on_issues(out["issues"]):
        pa = False
    out["passed_advisory"] = pa
    if truncated:
        out["truncated"] = True
    if chunk_index is not None:
        out["chunk_index"] = chunk_index
    if chunk_total is not None:
        out["chunk_total"] = chunk_total
    if mode != "revise_suggest":
        out["revised_article_markdown"] = None
    elif stage in ("B", "A"):
        out["revised_article_markdown"] = None
    return out


def validate_with_schema(data: dict[str, Any], schema: dict[str, Any]) -> None:
    import jsonschema

    jsonschema.validate(instance=data, schema=schema)


def output_path_for_stage(run_dir: Path, stage: str, chunk_index: int | None, chunk_total: int | None) -> Path:
    qc = run_dir / "qc"
    if stage != "C" or chunk_total is None or chunk_total <= 1:
        return qc / f"{stage}_llm_review.json"
    idx = (chunk_index or 0) + 1
    return qc / f"{stage}_llm_review.part{idx:02d}of{chunk_total:02d}.json"


def run_one_stage(
    run_dir: Path,
    stage: str,
    *,
    provider: str,
    mode: str,
    dry_run: bool,
    max_dr: int,
    max_si: int,
    max_chunk: int,
    openai_base_url: str,
    openai_api_key: str,
    openai_model: str,
    openai_timeout_sec: int,
    cursor_model: str,
    cursor_timeout_sec: int,
    force: bool,
) -> int:
    run_cfg = _load_yaml_run_cfg(run_dir)
    run_id = resolve_run_id(run_dir, run_cfg)
    if stage == "A" and not force and not a_report_passed(run_dir):
        print("❌ A 阶段：qc/A_report.json 未 passed。按文档 §6.3 应仅在 qa_gate A 通过后跑 LLM_A_review。", file=sys.stderr)
        print("   若仍要组包/调用，请加 --force。", file=sys.stderr)
        return 2

    startup_excerpt, st_trunc = load_startup_excerpt(run_dir)
    integrity = c_integrity_blockers(run_dir) if stage == "C" else ""

    article_path = c_article_path(run_dir) if stage == "C" else None
    if stage == "C" and article_path is None:
        print("❌ C 阶段需要 articles/article_release.md 或 articles/article.md", file=sys.stderr)
        return 2
    if stage == "B" and not (run_dir / "themes" / "theme_candidates.json").is_file():
        print("⚠️  B 阶段建议存在 themes/theme_candidates.json（仍继续组包）", file=sys.stderr)

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    system = build_system_prompt(mode, stage)

    if not dry_run:
        try:
            import jsonschema  # noqa: F401
        except ImportError:
            print("Install jsonschema: pip install jsonschema", file=sys.stderr)
            return 2

    if stage != "C":
        user, any_trunc = build_user_message(
            stage,
            run_dir,
            startup_excerpt=startup_excerpt,
            startup_trunc=st_trunc,
            max_dr=max_dr,
            max_si=max_si,
            article_text=None,
            article_trunc=False,
            chunk_index=None,
            chunk_total=None,
            integrity_excerpt=integrity,
            mode=mode,
        )
        if dry_run:
            print(system[:600] + "\n...\n")
            print(user)
            return 0
        if provider == "openai_compatible" and not openai_api_key:
            print(
                "❌ OpenAI 兼容路径无可用 Bearer（云端请设 OPENAI_API_KEY；本机请设 OPENAI_BASE_URL 指向 Ollama/LM Studio，"
                "或设 LOCAL_OPENAI_API_KEY）。也可用 --dry-run / --provider cursor_agent_cli。",
                file=sys.stderr,
            )
            return 2
        try:
            raw_text = invoke_review_llm(
                provider=provider,
                system=system,
                user=user,
                openai_base_url=openai_base_url,
                openai_api_key=openai_api_key,
                openai_model=openai_model,
                openai_timeout_sec=openai_timeout_sec,
                cursor_model=cursor_model,
                cursor_timeout_sec=cursor_timeout_sec,
            )
            raw = parse_llm_json_object(raw_text)
        except (urllib.error.HTTPError, urllib.error.URLError, ValueError, json.JSONDecodeError, RuntimeError) as e:
            print(f"❌ LLM 或解析失败：{e}", file=sys.stderr)
            return 1
        merged_trunc = any_trunc or bool(raw.get("truncated"))
        data = normalize_report(
            raw,
            run_id=run_id,
            stage=stage,
            mode=mode,
            truncated=merged_trunc,
            chunk_index=None,
            chunk_total=None,
        )
        try:
            validate_with_schema(data, schema)
        except Exception as e:
            print(f"❌ Schema 校验失败：{e}", file=sys.stderr)
            return 1
        out_path = output_path_for_stage(run_dir, stage, None, None)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✓ 已写入 {out_path.relative_to(REPO_ROOT) if out_path.is_relative_to(REPO_ROOT) else out_path}")
        return 0

    # C: chunked
    assert article_path is not None
    full_article = article_path.read_text(encoding="utf-8")
    chunks = chunk_markdown_by_size(full_article, max_chunk)
    if mode == "revise_suggest" and len(chunks) > 1:
        print(
            "❌ revise_suggest 须对 article 全文一次改稿：当前正文按 --max-article-chunk-chars "
            f"被切成 {len(chunks)} 块。请增大该参数后重试。",
            file=sys.stderr,
        )
        return 2
    total = len(chunks)
    if dry_run:
        print(system[:600] + "\n...\n")
        for i, ch in enumerate(chunks):
            user, _pack_t = build_user_message(
                "C",
                run_dir,
                startup_excerpt=startup_excerpt,
                startup_trunc=st_trunc,
                max_dr=max_dr,
                max_si=max_si,
                article_text=ch,
                article_trunc=len(ch) >= max_chunk,
                chunk_index=i,
                chunk_total=total,
                integrity_excerpt=integrity if i == 0 else "(同首次块；省略重复 integrity 摘录)\n",
                mode=mode,
            )
            print(f"--- dry-run chunk {i + 1}/{total} ---\n")
            print(user[:12000])
            if len(user) > 12000:
                print(f"\n…(user 消息总长 {len(user)} 字符，此处截断展示)\n")
        return 0
    if provider == "openai_compatible" and not openai_api_key:
        print(
            "❌ OpenAI 兼容路径无可用 Bearer（见 docs/workflows/local-openai-llm-tooling.md）",
            file=sys.stderr,
        )
        return 2

    qc = run_dir / "qc"
    qc.mkdir(parents=True, exist_ok=True)
    for i, ch in enumerate(chunks):
        user, pack_trunc = build_user_message(
            "C",
            run_dir,
            startup_excerpt=startup_excerpt,
            startup_trunc=st_trunc,
            max_dr=max_dr,
            max_si=max_si,
            article_text=ch,
            article_trunc=len(ch) >= max_chunk,
            chunk_index=i,
            chunk_total=total,
            integrity_excerpt=integrity if i == 0 else "(integrity 同 chunk0)\n",
            mode=mode,
        )
        try:
            raw_text = invoke_review_llm(
                provider=provider,
                system=system,
                user=user,
                openai_base_url=openai_base_url,
                openai_api_key=openai_api_key,
                openai_model=openai_model,
                openai_timeout_sec=openai_timeout_sec,
                cursor_model=cursor_model,
                cursor_timeout_sec=cursor_timeout_sec,
            )
            raw = parse_llm_json_object(raw_text)
        except (urllib.error.HTTPError, urllib.error.URLError, ValueError, json.JSONDecodeError, RuntimeError) as e:
            print(f"❌ chunk {i + 1}/{total} 失败：{e}", file=sys.stderr)
            return 1
        merged_trunc = pack_trunc or bool(raw.get("truncated"))
        data = normalize_report(
            raw,
            run_id=run_id,
            stage="C",
            mode=mode,
            truncated=merged_trunc,
            chunk_index=i,
            chunk_total=total,
        )
        try:
            validate_with_schema(data, schema)
        except Exception as e:
            print(f"❌ chunk {i + 1} schema 失败：{e}", file=sys.stderr)
            return 1
        if mode == "revise_suggest":
            rev_body = data.get("revised_article_markdown")
            if not isinstance(rev_body, str) or len(rev_body.strip()) < 200:
                print(
                    "❌ revise_suggest：revised_article_markdown 须为 trim 后≥200 字符的字符串（全文改稿）。",
                    file=sys.stderr,
                )
                return 1
        out_path = output_path_for_stage(run_dir, "C", i, total)
        out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"✓ {out_path.relative_to(REPO_ROOT) if out_path.is_relative_to(REPO_ROOT) else out_path}")
        if mode == "revise_suggest" and data.get("revised_article_markdown"):
            rev_path = qc / f"C_article_revised.part{i + 1:02d}of{total:02d}.md"
            rev_path.write_text(str(data["revised_article_markdown"]), encoding="utf-8")
            print(f"✓ {rev_path.relative_to(REPO_ROOT) if rev_path.is_relative_to(REPO_ROOT) else rev_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True, help="runs/<run_id>")
    parser.add_argument(
        "--stage",
        action="append",
        choices=["B", "A", "C"],
        dest="stages",
        help="可多次指定；顺序即执行顺序",
    )
    parser.add_argument("--all", action="store_true", help="等价于 --stage B --stage A --stage C")
    parser.add_argument("--dry-run", action="store_true", help="只打印组包，不写文件、不调 API")
    parser.add_argument(
        "--mode",
        choices=["advisory", "revise_suggest"],
        default="advisory",
        help="advisory：revised_article_markdown 强制 null；revise_suggest：C 段须输出≥200 字的全文 revised_article_markdown 并写 qc/C_article_revised*.md（article 超长切块时会失败，请加大 --max-article-chunk-chars）",
    )
    parser.add_argument("--force", action="store_true", help="A 段在 A_report 未 passed 时仍执行")
    parser.add_argument("--max-deep-research-chars", type=int, default=12000, help="deep_research.md 开头最大字符")
    parser.add_argument("--max-source-index-chars", type=int, default=24000, help="source_index.json 最大字符")
    parser.add_argument("--max-article-chunk-chars", type=int, default=28000, help="C 段每块最大字符（按 ## 合并）")
    parser.add_argument("--model", default=None, help="OpenAI 模型；或作为 cursor 模型回退")
    parser.add_argument(
        "--provider",
        choices=["openai_compatible", "cursor_agent_cli"],
        default=None,
        help="默认来自 run.yaml/defaults.yaml 的 llm_article_review.llm_provider 或 speaker_script.llm_provider",
    )
    parser.add_argument(
        "--cursor-model",
        default=None,
        dest="cursor_model",
        help="cursor_agent_cli 时传给 agent --model（默认同配置 cursor_agent_model）",
    )
    parser.add_argument(
        "--openai-timeout-sec",
        type=int,
        default=None,
        help="未指定时使用 llm_article_review.openai_timeout_sec（defaults/run.yaml），再退回 180",
    )
    parser.add_argument(
        "--cursor-agent-timeout-sec",
        type=int,
        default=None,
        help="覆盖 llm_article_review.cursor_agent_timeout_sec（默认 900）",
    )
    parser.add_argument(
        "--apply-revised-to-article",
        action="store_true",
        help="将 qc/C_article_revised*.md 覆盖写入正文真源（article_release 优先；先时间戳备份）；不执行审稿",
    )
    parser.add_argument(
        "--revised-md",
        type=Path,
        default=None,
        help="与 --apply-revised-to-article 联用：指定改稿 md；默认 qc/C_article_revised.part01of01.md 或唯一 C_article_revised*.md",
    )
    args = parser.parse_args()

    run_dir = args.run_dir.resolve()
    if not run_dir.is_dir():
        print(f"Not a directory: {run_dir}", file=sys.stderr)
        return 2

    if args.apply_revised_to_article:
        return apply_revised_article_to_article(run_dir, revised_md=args.revised_md, dry_run=bool(args.dry_run))

    stages: list[str]
    if args.all:
        stages = ["B", "A", "C"]
    elif args.stages:
        stages = args.stages
    else:
        print("请指定 --stage B|A|C（可多次）或 --all，或使用 --apply-revised-to-article", file=sys.stderr)
        return 2

    merged = merge_llm_article_review_cfg(run_dir)
    provider = normalize_llm_provider(args.provider or str(merged.get("llm_provider") or ""))

    # 优先级：环境变量 OPENAI_BASE_URL > defaults/run.yaml llm_article_review.openai_base_url > 云端默认
    _cfg_base = str(merged.get("openai_base_url") or "").strip()
    openai_base_url = (
        (os.environ.get("OPENAI_BASE_URL") or "").strip() or _cfg_base or "https://api.openai.com/v1"
    ).strip()
    openai_api_key_raw = os.environ.get("OPENAI_API_KEY", "").strip()
    openai_effective_key = resolve_openai_api_key_for_bearer(openai_base_url, openai_api_key_raw)
    _cfg_timeout = merged.get("openai_timeout_sec")
    try:
        default_timeout = int(_cfg_timeout) if _cfg_timeout is not None else 180
    except (TypeError, ValueError):
        default_timeout = 180
    openai_model = (
        (args.model or os.environ.get("OPENAI_MODEL", "").strip() or str(merged.get("llm_model") or "gpt-4o-mini"))
        .strip()
    )
    cursor_model = str(
        args.cursor_model
        or merged.get("cursor_agent_model")
        or merged.get("llm_model")
        or "gpt-5.2",
    ).strip()
    cursor_timeout_sec = int(
        args.cursor_agent_timeout_sec
        if args.cursor_agent_timeout_sec is not None
        else (merged.get("cursor_agent_timeout_sec") or 900)
    )

    rc_all = 0
    for st in stages:
        rc = run_one_stage(
            run_dir,
            st,
            provider=provider,
            mode=args.mode,
            dry_run=bool(args.dry_run),
            max_dr=max(1000, args.max_deep_research_chars),
            max_si=max(2000, args.max_source_index_chars),
            max_chunk=max(4000, args.max_article_chunk_chars),
            openai_base_url=openai_base_url,
            openai_api_key=openai_effective_key,
            openai_model=openai_model,
            openai_timeout_sec=max(30, int(args.openai_timeout_sec) if args.openai_timeout_sec is not None else default_timeout),
            cursor_model=cursor_model,
            cursor_timeout_sec=max(60, cursor_timeout_sec),
            force=bool(args.force),
        )
        if rc != 0:
            rc_all = rc
    return rc_all


if __name__ == "__main__":
    raise SystemExit(main())
