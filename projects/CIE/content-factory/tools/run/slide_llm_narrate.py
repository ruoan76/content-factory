#!/usr/bin/env python3
"""
G-semantic Phase 2：读 qc/slide_llm_input_manifest.json → 口播 Markdown。

- --no-llm：仅从 manifest 拼接草案（qc/speaker_script_semantic_draft.md）。
- --llm：逐页调用模型（单轮提示内嵌 Observe→Interpret→Narrate→Critique 约束），
  默认 qc/speaker_script_semantic_llm.md；通道与 ``speaker_script.llm_provider`` 一致
  （openai_compatible | cursor_agent_cli），配置合并规则同 ``generate_speaker_script.py``。
  ``openai_compatible`` + 本机 ``OPENAI_BASE_URL`` 时密钥解析见 ``docs/workflows/local-openai-llm-tooling.md``
  （``tools/llm/openai_compatible_client.py``；与口播/审稿脚本一致）。
  本机 Ollama 上 Qwen3 等会先写 ``reasoning``：未设 ``speaker_script.openai_max_tokens`` / ``OPENAI_MAX_TOKENS`` 时，
  对本机 base URL 自动带 ``max_tokens=16384``，避免 ``content`` 被截空。

日志：logs/slide_llm_narration.ndjson（每行一条 JSON）。

可选：``--critique`` 每页第二轮只做最小 patch；``--continue-on-error`` 单页失败时回退 manifest 摘录；
``--self-check`` 写盘后调用 ``qa_speaker_content``（报告 ``qc/speaker_semantic_llm_self_check.json``）。

断点：``qc/slide_semantic/checkpoint.json`` + ``--resume``（勿与 ``--from-slide`` / ``--max-slides`` 同用）；
``--force-resume`` 可在无 checkpoint 或 manifest 变更时尽量从已有 ``--output`` md 推断已完成页。

``--install-to-decks``：在写盘（及可选 ``--self-check`` 通过）后，将当前输出**备份**并覆盖为
``decks/speaker_script.md``，供 ``require_g_pass_before_tts.py`` / ``qa_gate --stage G`` 使用。

``--normalize-speaker-md``：写盘前对成稿运行 ``normalize_speaker_script_md``（``## slide_id:`` 降级 + 合并相邻重复 ``## Snn``），减少 ``parse_speaker_script`` 丢页；建议 G-semantic 长胶片与 ``--install-to-decks`` 同开。

``--emit-slide-json``：每页写 ``qc/slide_semantic/Sxx.json``（**确定性**从 manifest + 成稿抽取
observe/interpret/数字 grounding 预览；不额外调模型，便于二期接入 ``qa_slide_semantic``）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None  # type: ignore

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SCHEMA_PATH = REPO_ROOT / "skills" / "_shared" / "schemas" / "slide_llm_input_manifest.schema.json"

from tools.llm.openai_compatible_client import (  # noqa: E402
    is_probably_local_openai_server,
    openai_chat_completions,
    resolve_openai_api_key_for_bearer,
)
from tools.video.generate_speaker_script import (  # noqa: E402
    RUBRIC_SNIPPET,
    _merge_speaker_config,
    _normalize_project_keywords,
    _prompt_cfg,
    _strip_markdown_fences,
)


def _load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def _validate_manifest(instance: dict[str, Any]) -> None:
    if jsonschema is None:
        raise RuntimeError("需要 jsonschema")
    with SCHEMA_PATH.open(encoding="utf-8") as f:
        schema = json.load(f)
    jsonschema.validate(instance=instance, schema=schema)


def _run_language(run_dir: Path) -> str:
    p = run_dir / "run.yaml"
    if not p.is_file() or yaml is None:
        return "zh"
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        if isinstance(data, dict):
            return str(data.get("language") or data.get("lang") or "zh")
    except Exception:
        pass
    return "zh"


def _slide_sort_num(slide: dict[str, Any]) -> int:
    sid = str(slide.get("slide_id") or "")
    if re.match(r"^S\d{2}$", sid):
        return int(sid[1:])
    return 9999


def _normalize_provider(p: str) -> str:
    x = p.strip().lower()
    if x in ("cursor", "cursor_cli", "cursor_agent"):
        return "cursor_agent_cli"
    return x


def _normalize_slide_md_chunk(raw: str, expected_slide_id: str) -> str:
    """去围栏；若缺少页眉则补上最小合法结构。"""
    t = _strip_markdown_fences(raw.strip())
    if not t:
        return f"## {expected_slide_id}: （模型无输出）\n\n**口播正文**\n\n请人工补写。\n"
    if not re.search(rf"^##\s+{re.escape(expected_slide_id)}\b", t, re.MULTILINE):
        title = expected_slide_id
        t = f"## {title}: （模型输出未带标准页眉，已包裹）\n\n{t.strip()}\n"
    if "**口播正文**" not in t and "口播正文" not in t:
        body = t.strip()
        t = f"## {expected_slide_id}: \n\n**口播正文**\n\n{body}\n"
    return t.rstrip() + "\n"


def _constraints_block(manifest: dict[str, Any]) -> str:
    c = manifest.get("constraints")
    if not isinstance(c, dict) or not c:
        return "{}"
    return json.dumps(c, ensure_ascii=False)


def _build_slide_system(lang: str, narration_track: str, rubric_injection: bool) -> str:
    deck_rule = (
        "胶片轨 deck_led：口播中须至少有一句明确锚在「本页画面/胶片/讲义上」的表述，"
        "禁止只复述背景知识而不见画面。"
    )
    art_rule = (
        "文章轨 article_led：口播中须至少有一句与「文章结构/本节要点」挂钩（可用口述「文章里」「导读里」），"
        "且不得引入 article_anchor 未覆盖的强数字或专名新主张；数字与专名只能来自本页输入 JSON 中的字段。"
    )
    track_rule = art_rule if narration_track == "article_led" else deck_rule
    base = (
        f"你是 G-semantic 口播撰稿助手（语言：{lang}）。在内心完成四步，不要输出中间 JSON："
        "观察输入→归纳本页主 claim 与可念数字清单→写口播→自检数字/专名是否均来自输入。"
        "\n输出**仅**一段 Markdown，格式固定为：\n"
        "## slide_id: 短标题（≤24字）\n\n"
        "**口播正文**\n"
        "一段连续口语（约 120～240 字）；不要列表符号；不要完整 http(s):// 链接；"
        "不要出现工程门禁词（qa_gate、runs/、异步沟通 等）。\n"
        f"{track_rule}\n"
    )
    if rubric_injection:
        base += "\n【审美约束摘要】" + RUBRIC_SNIPPET + "\n"
    return base


def _build_slide_user(
    manifest: dict[str, Any],
    slide: dict[str, Any],
    *,
    slide_index: int,
    slide_total: int,
    prev_body_tail: str,
    project_keywords: list[str],
) -> str:
    track = str(manifest.get("narration_track") or "deck_led")
    sid = str(slide.get("slide_id") or "")
    kw = ""
    if project_keywords:
        kw = "须在口播中自然覆盖或等价提到（勿生硬堆砌）：" + "、".join(project_keywords) + "\n\n"
    prev = ""
    if prev_body_tail.strip():
        prev = "上一页口播收束句（供衔接，勿照抄）：\n" + prev_body_tail.strip() + "\n\n"
    block = json.dumps(slide, ensure_ascii=False, indent=2)
    cons = _constraints_block(manifest)
    return (
        f"run_id={manifest.get('run_id')!r}；narration_track={track!r}；"
        f"本页为第 {slide_index + 1}/{slide_total} 页。\n"
        f"顶层约束 JSON：{cons}\n\n"
        f"{kw}{prev}"
        "下列为本页 manifest 条目（事实真源，勿臆造未出现的信息）：\n"
        f"{block}\n\n"
        f"请输出 `## {sid}:` 起头的 Markdown 片段，且包含 **口播正文** 标记。"
    )


def _call_cursor_agent_slide(system: str, user: str, model: str, timeout_sec: int) -> str | None:
    agent_bin = shutil.which("agent")
    if not agent_bin:
        print(
            "ERROR: 未找到 `agent` CLI。安装见 https://cursor.com/docs/cli/overview",
            file=sys.stderr,
        )
        return None
    prompt = f"[System]\n{system}\n\n[User]\n{user}\n\n只输出 Markdown 片段，不要其它说明。"
    cmd = [
        agent_bin,
        "-p",
        "--trust",
        "--output-format",
        "text",
        "--model",
        model,
        prompt,
    ]
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            cwd=str(REPO_ROOT),
            env=os.environ,
        )
    except subprocess.TimeoutExpired:
        print(f"ERROR: Cursor CLI 超时（>{timeout_sec}s）", file=sys.stderr)
        return None
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()
        print(f"ERROR: Cursor CLI 退出码 {r.returncode}: {err[:1500]}", file=sys.stderr)
        return None
    out = _strip_markdown_fences((r.stdout or "").strip())
    return out.strip() or None


def _append_ndjson(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _extract_tail_for_context(md_chunk: str, max_chars: int = 120) -> str:
    m = re.search(r"\*\*口播正文\*\*\s*\n(.+)", md_chunk, re.DOTALL)
    if not m:
        return md_chunk[-max_chars:]
    body = m.group(1).strip()
    return body[-max_chars:] if len(body) > max_chars else body


_NUM_TOKEN_RE = re.compile(r"\d+(?:\.\d+)?")


def _number_tokens(text: str) -> set[str]:
    return set(_NUM_TOKEN_RE.findall(text or ""))


def _slide_text_blob(slide: dict[str, Any]) -> str:
    parts: list[str] = []
    for k in ("title", "extract_text", "speaker_notes"):
        v = slide.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v)
    bullets = slide.get("bullets")
    if isinstance(bullets, list):
        parts.extend(str(b) for b in bullets if isinstance(b, str))
    anchor = slide.get("article_anchor")
    if isinstance(anchor, dict):
        parts.append(json.dumps(anchor, ensure_ascii=False))
    return "\n".join(parts)


def _body_after_marker(md_chunk: str) -> str:
    m = re.search(r"\*\*口播正文\*\*\s*\n(.+)", md_chunk, re.DOTALL)
    if not m:
        return md_chunk.strip()
    body = m.group(1)
    # 勿把 **要点** / 下一页 `## Sxx` 吃进口播正文（否则数字 grounding 与 preview 会脏）
    for pat in (r"\n\s*\*\*要点\*\*", r"\n##\s*S\d{2}\b"):
        sm = re.search(pat, body)
        if sm:
            body = body[: sm.start()]
    return body.strip()


def _support_points_lite(body: str, *, n: int = 3, min_len: int = 12) -> list[str]:
    if not body:
        return []
    out: list[str] = []
    for seg in re.split(r"[。！？\n]+", body):
        s = seg.strip()
        if len(s) >= min_len:
            out.append(s[:200])
        if len(out) >= n:
            break
    return out


def build_slide_semantic_json(
    *,
    manifest: dict[str, Any],
    slide: dict[str, Any],
    sid: str,
    md_chunk: str,
    provider: str,
    model: str,
    degraded: bool,
    resumed: bool,
    critique_used: bool,
) -> dict[str, Any]:
    """确定性「轻语义」JSON，对齐规划中的 Observe/Interpret 审计占位（非模型结构化输出）。"""
    narration_track = str(manifest.get("narration_track") or "deck_led")
    blob = _slide_text_blob(slide)
    ext = slide.get("extract_text") if isinstance(slide.get("extract_text"), str) else ""
    observe_proxy = (ext or blob)[:800]
    body = _body_after_marker(md_chunk)
    main_preview = body[:240].replace("\n", " ")
    allowed_nums = _number_tokens(blob)
    body_nums = _number_tokens(body)
    if not body_nums:
        grounding_ok = True
    elif not allowed_nums:
        grounding_ok = False
    else:
        grounding_ok = body_nums <= allowed_nums
    return {
        "schema_version": "1.0",
        "slide_id": sid,
        "run_id": manifest.get("run_id"),
        "narration_track": narration_track,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "provider": provider,
        "model": model,
        "source": "deterministic_postprocess",
        "observe_lite": {
            "text_proxy": observe_proxy,
            "note": "摘录/manifest 文本代理；非 vision Observe。",
        },
        "interpret_lite": {
            "main_claim_preview": main_preview,
            "support_points": _support_points_lite(body),
            "numbers_allowed_sample": sorted(allowed_nums)[:40],
            "numbers_in_body": sorted(body_nums),
            "numbers_grounding_ok": grounding_ok,
        },
        "flags": {
            "degraded": degraded,
            "resumed": resumed,
            "critique_llm": critique_used,
        },
    }


def write_slide_semantic_json(run_dir: Path, sid: str, payload: dict[str, Any]) -> Path:
    d = run_dir / "qc" / "slide_semantic"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{sid}.json"
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def emit_slide_semantic_jsons_from_speaker_md(
    run_dir: Path,
    manifest: dict[str, Any],
    md_text: str,
    *,
    provider: str,
    model: str,
) -> None:
    """对已写入口播 md 逐节落盘 Sxx.json（用于 --no-llm）。"""
    slides = manifest.get("slides")
    if not isinstance(slides, list):
        return
    by_id = {str(s.get("slide_id")): s for s in slides if isinstance(s, dict) and s.get("slide_id")}
    for sid, chunk in _parse_md_slide_chunks(md_text).items():
        slide = by_id.get(sid)
        if not isinstance(slide, dict):
            continue
        payload = build_slide_semantic_json(
            manifest=manifest,
            slide=slide,
            sid=sid,
            md_chunk=chunk,
            provider=provider,
            model=model,
            degraded=False,
            resumed=False,
            critique_used=False,
        )
        write_slide_semantic_json(run_dir, sid, payload)


def _fallback_chunk_from_manifest_slide(slide: dict[str, Any], sid: str) -> str:
    title = slide.get("title") if isinstance(slide.get("title"), str) else ""
    title_short = (title or "").replace("\n", " ")[:80]
    body = slide.get("speaker_notes")
    if not isinstance(body, str) or not body.strip():
        body = slide.get("extract_text")
    if not isinstance(body, str):
        body = ""
    body = body.strip() or "（本页生成失败，请人工补写。）"
    return (
        f"## {sid}: {title_short}\n\n**口播正文**\n\n"
        f"{body}\n\n> 注：本页因 API/CLI 失败已回退为 manifest 摘录（--continue-on-error）。\n"
    )


_CRITIQUE_SYSTEM = (
    "你是口播质检编辑。输入为「单页 manifest JSON」与「该页口播 Markdown 草稿」。"
    "只做最小必要修改：正文中的数字与专名必须能在 JSON 的 title、extract_text、"
    "speaker_notes、article_anchor、bullets 等字段中找到依据，否则删改或弱化表述；"
    "禁止完整 http(s):// 链接；禁止工程内部词（qa_gate、runs/、异步沟通 等）。\n"
    "若草稿已合规，**原样输出**同一结构 Markdown，不要加解释。\n"
    "输出格式：保持 `## slide_id:` 与 `**口播正文**` 两级结构。"
)


def _critique_user_payload(slide: dict[str, Any], chunk: str) -> str:
    return (
        json.dumps(slide, ensure_ascii=False, indent=2)
        + "\n\n--- 草稿 ---\n\n"
        + chunk.strip()
    )


def _run_critique_patch_openai(
    *,
    base_url: str,
    api_key: str,
    model: str,
    slide: dict[str, Any],
    chunk: str,
    sid: str,
    timeout_sec: int,
    max_tokens: int | None = None,
) -> str:
    user = _critique_user_payload(slide, chunk)
    raw = openai_chat_completions(
        base_url,
        api_key,
        model,
        _CRITIQUE_SYSTEM,
        user,
        timeout_sec=max(timeout_sec, 60),
        temperature=0.15,
        max_tokens=max_tokens,
    )
    return _normalize_slide_md_chunk(raw, sid)


def _run_critique_patch_cursor(
    *,
    slide: dict[str, Any],
    chunk: str,
    sid: str,
    model: str,
    timeout_sec: int,
) -> str:
    user = _critique_user_payload(slide, chunk)
    raw = _call_cursor_agent_slide(_CRITIQUE_SYSTEM, user, model, timeout_sec=timeout_sec)
    if raw is None:
        raise RuntimeError("critique_cursor_failed")
    return _normalize_slide_md_chunk(raw, sid)


def _run_qa_speaker_semantic_check(run_dir: Path, script_path: Path) -> tuple[int, dict[str, Any]]:
    """对任意口播 md 跑 qa_speaker_content；报告单独命名以免与 G 阶段冲突。"""
    from tools.qa_gate import load_run_cfg, resolve_project_keywords, resolve_speaker_aesthetic_profile

    report_path = run_dir / "qc" / "speaker_semantic_llm_self_check.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    rc = load_run_cfg(run_dir)
    gp = rc.get("qc_profile")
    profile = resolve_speaker_aesthetic_profile(run_dir, gp)
    kw = resolve_project_keywords(run_dir)
    cmd = [
        sys.executable,
        str(REPO_ROOT / "tools" / "content" / "qa_speaker_content.py"),
        "--input",
        str(script_path.resolve()),
        "--report",
        str(report_path),
        "--profile",
        profile,
        "--project-keywords",
        kw,
        "--run-dir",
        str(run_dir),
    ]
    cp = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True)
    try:
        rep: dict[str, Any] = json.loads(report_path.read_text(encoding="utf-8"))
    except Exception:
        rep = {"passed": False, "blocking_issues": ["failed to read self-check report"]}
    return cp.returncode, rep


def _install_semantic_to_decks(run_dir: Path, source: Path) -> None:
    """将语义稿安装为口播真源 ``decks/speaker_script.md``（存在则先时间戳备份）。"""
    decks = run_dir / "decks"
    decks.mkdir(parents=True, exist_ok=True)
    target = decks / "speaker_script.md"
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if target.is_file():
        bak = decks / f"speaker_script.md.bak-semantic-{ts}"
        shutil.copy2(target, bak)
        print(f"Backed up existing speaker_script.md → {bak}")
    shutil.copy2(source, target)
    print(f"Installed {source} → {target}")


def _finalize_self_check(run_dir: Path, script_path: Path) -> int:
    """0=通过；4=未通过（文件已写入，便于人工改）。"""
    _, rep = _run_qa_speaker_semantic_check(run_dir, script_path)
    rpath = run_dir / "qc" / "speaker_semantic_llm_self_check.json"
    if rep.get("passed"):
        print(f"✓ qa_speaker_content 通过（{rpath}）")
        return 0
    print(f"⚠ qa_speaker_content 未通过：{rep.get('blocking_issues')}")
    print(f"   报告：{rpath}")
    return 4


def _normalize_speaker_md_text_if_needed(text: str, do_norm: bool) -> str:
    """Demote ``## slide_id:`` + merge duplicate ``## Snn`` so ``parse_speaker_script`` sees one block per page."""
    if not do_norm:
        return text
    from tools.run.normalize_speaker_script_md import normalize_speaker_script_text

    out, stats = normalize_speaker_script_text(text)
    if stats.get("demoted") or stats.get("merged"):
        print(
            f"[normalize-speaker-md] demoted_slide_id_lines={stats.get('demoted', 0)} "
            f"merge_groups={stats.get('merged', 0)}",
            flush=True,
        )
    return out


def _checkpoint_dir(run_dir: Path) -> Path:
    return run_dir / "qc" / "slide_semantic"


def _checkpoint_path(run_dir: Path) -> Path:
    return _checkpoint_dir(run_dir) / "checkpoint.json"


def _output_rel(run_dir: Path, output_path: Path) -> str:
    try:
        return str(output_path.resolve().relative_to(run_dir.resolve())).replace("\\", "/")
    except ValueError:
        return str(output_path.resolve())


def _manifest_sha256(manifest_path: Path | None, manifest: dict[str, Any]) -> str:
    if manifest_path is not None and manifest_path.is_file():
        return hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    blob = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _parse_md_slide_chunks(md: str) -> dict[str, str]:
    """按 ``## S01`` 一级标题切分口播 md，返回 slide_id → 整块文本（含标题行）。"""
    pat = re.compile(r"^## (S\d{2})\b", re.MULTILINE)
    ms = list(pat.finditer(md))
    out: dict[str, str] = {}
    for i, m in enumerate(ms):
        sid = m.group(1)
        start = m.start()
        end = ms[i + 1].start() if i + 1 < len(ms) else len(md)
        out[sid] = md[start:end].strip() + "\n"
    return out


def _load_checkpoint(run_dir: Path) -> dict[str, Any] | None:
    p = _checkpoint_path(run_dir)
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _save_checkpoint(run_dir: Path, payload: dict[str, Any]) -> None:
    _checkpoint_dir(run_dir).mkdir(parents=True, exist_ok=True)
    _checkpoint_path(run_dir).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _ordered_slide_ids(slides: list[dict[str, Any]]) -> list[str]:
    return [str(s.get("slide_id")) for s in slides if isinstance(s.get("slide_id"), str)]


def _resolve_openai_max_tokens(base_url: str, cfg: dict[str, Any]) -> int | None:
    """chat/completions 的 ``max_tokens``；本机默认给足以免 Qwen3 类模型 reasoning 占满后 ``content`` 为空。"""
    raw = cfg.get("openai_max_tokens")
    if raw is not None and str(raw).strip() != "":
        try:
            return max(256, int(raw))
        except (TypeError, ValueError):
            pass
    env_v = (os.environ.get("OPENAI_MAX_TOKENS") or "").strip()
    if env_v:
        try:
            return max(256, int(env_v))
        except ValueError:
            pass
    if is_probably_local_openai_server(base_url):
        return 16384
    return None


def generate_llm_speaker_md(
    run_dir: Path,
    manifest: dict[str, Any],
    *,
    provider_override: str | None = None,
    max_slides: int | None = None,
    from_slide_id: str | None = None,
    log_path: Path | None = None,
    temperature: float | None = None,
    critique: bool = False,
    continue_on_error: bool = False,
    resume: bool = False,
    force_resume: bool = False,
    output_path: Path | None = None,
    manifest_path: Path | None = None,
    emit_slide_json: bool = False,
) -> str:
    """逐页调模型，返回完整 Markdown（不含文件头 run 元信息之外的标准演讲稿头）。"""
    cfg = _merge_speaker_config(run_dir)
    prov = provider_override or str(cfg.get("llm_provider") or "openai_compatible")
    prov = _normalize_provider(prov)
    lang = _run_language(run_dir)
    pc = _prompt_cfg(cfg)
    rubric_injection = bool(pc.get("rubric_injection", True))
    kws = _normalize_project_keywords(cfg)
    narration_track = str(manifest.get("narration_track") or "deck_led")

    slides_in = manifest.get("slides")
    if not isinstance(slides_in, list):
        raise ValueError("manifest 缺少 slides")
    slides_all = sorted([s for s in slides_in if isinstance(s, dict)], key=_slide_sort_num)
    if not slides_all:
        raise ValueError("manifest 无有效 slides")
    manifest_ids = {str(s.get("slide_id")) for s in slides_all if s.get("slide_id")}

    if resume and (from_slide_id or max_slides is not None):
        raise ValueError("--resume 不能与 --from-slide 或 --max-slides 同时使用")

    if resume and output_path is None:
        raise ValueError("--resume 需要有效的 --output 路径以解析已有口播 md")

    if not resume:
        slides_work = slides_all[:]
        if from_slide_id:
            fs = from_slide_id.strip().upper()
            idx = next((i for i, s in enumerate(slides_work) if str(s.get("slide_id")) == fs), None)
            if idx is None:
                raise ValueError(f"--from-slide 未找到页：{from_slide_id!r}")
            slides_work = slides_work[idx:]
        if max_slides is not None and max_slides >= 0:
            slides_work = slides_work[: int(max_slides)]
        if not slides_work:
            raise ValueError("没有可生成的幻灯片（检查 --from-slide / --max-slides）")
    else:
        slides_work = slides_all[:]

    m_sha = _manifest_sha256(manifest_path, manifest)
    out_path = output_path.resolve() if output_path else None
    parsed: dict[str, str] = {}
    if resume and out_path and out_path.is_file():
        parsed = {
            k: v
            for k, v in _parse_md_slide_chunks(out_path.read_text(encoding="utf-8")).items()
            if k in manifest_ids
        }

    completed_skip: set[str] = set()
    ck = _load_checkpoint(run_dir) if resume else None
    ck_model = str(ck.get("model") or "") if ck else ""
    if resume:
        if ck and not force_resume:
            if str(ck.get("manifest_sha256", "")) != m_sha:
                raise ValueError(
                    "checkpoint 中 manifest_sha256 与当前 manifest 不一致；"
                    "删除 qc/slide_semantic/checkpoint.json 或加 --force-resume"
                )
            rel_ck = str(ck.get("output_rel") or "").replace("\\", "/")
            rel_now = _output_rel(run_dir, out_path) if out_path else ""
            if rel_ck and rel_now and rel_ck != rel_now:
                raise ValueError(f"checkpoint output_rel={rel_ck!r} 与当前 --output 不一致")
            if str(ck.get("provider", "")).lower() != prov.lower():
                raise ValueError("checkpoint provider 与当前不一致")
            if bool(ck.get("critique")) != critique:
                raise ValueError("checkpoint critique 标志与当前 --critique 不一致")
            completed_skip = {
                str(x) for x in (ck.get("completed_slide_ids") or []) if str(x) in manifest_ids
            }
        elif force_resume:
            if ck and str(ck.get("manifest_sha256", "")) != m_sha:
                completed_skip = set(parsed.keys())
            elif ck:
                completed_skip = {
                    str(x) for x in (ck.get("completed_slide_ids") or []) if str(x) in manifest_ids
                }
            else:
                completed_skip = set(parsed.keys())
        else:
            raise ValueError(
                "--resume 需要 qc/slide_semantic/checkpoint.json；"
                "或加 --force-resume 并从已有 --output md 推断已完成页"
            )

    system = _build_slide_system(lang, narration_track, rubric_injection)
    temp = float(temperature) if temperature is not None else 0.45

    chunk_by_sid: dict[str, str] = dict(parsed) if resume else {}
    prev_tail = ""
    log_p = log_path or (run_dir / "logs" / "slide_llm_narration.ndjson")
    ts_iso = lambda: datetime.now(timezone.utc).isoformat()
    sid_to_gi = {str(s.get("slide_id")): gi for gi, s in enumerate(slides_all) if s.get("slide_id")}

    def _persist_ck(model_label: str) -> None:
        if out_path is None:
            return
        ordered = [sid for sid in _ordered_slide_ids(slides_all) if sid in chunk_by_sid]
        _save_checkpoint(
            run_dir,
            {
                "schema_version": 1,
                "manifest_sha256": m_sha,
                "provider": prov,
                "model": model_label,
                "critique": critique,
                "output_rel": _output_rel(run_dir, out_path),
                "completed_slide_ids": ordered,
                "updated_at": ts_iso(),
            },
        )

    slides_iter = slides_all if resume else slides_work

    def _emit_semantic(
        slide: dict[str, Any],
        sid: str,
        chunk: str,
        *,
        model_tag: str,
        degraded: bool,
        resumed: bool,
        critique_used: bool,
    ) -> None:
        if not emit_slide_json:
            return
        pl = build_slide_semantic_json(
            manifest=manifest,
            slide=slide,
            sid=sid,
            md_chunk=chunk,
            provider=prov,
            model=model_tag,
            degraded=degraded,
            resumed=resumed,
            critique_used=critique_used,
        )
        write_slide_semantic_json(run_dir, sid, pl)

    if prov == "openai_compatible":
        base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
        api_key = resolve_openai_api_key_for_bearer(base_url, os.environ.get("OPENAI_API_KEY"))
        if not api_key:
            raise RuntimeError(
                "llm_provider=openai_compatible 需要 OPENAI_API_KEY；"
                "若为本机 Ollama/LM Studio，请设置 OPENAI_BASE_URL 为本机/内网地址（"
                "可不设密钥，将使用占位；亦可显式设 LOCAL_OPENAI_API_KEY）。"
                "详见 docs/workflows/local-openai-llm-tooling.md"
            )
        model = str(cfg.get("llm_model") or "gpt-4o-mini")
        timeout_sec = int(cfg.get("openai_timeout_sec") or 120)
        max_toks = _resolve_openai_max_tokens(base_url, cfg)
        if resume and ck and ck_model and ck_model != model:
            print(f"提示：checkpoint model={ck_model!r} 与当前 {model!r} 不同，仍续跑。", file=sys.stderr)
        for slide in slides_iter:
            sid = str(slide.get("slide_id") or "")
            if resume and sid in completed_skip and sid in chunk_by_sid:
                prev_tail = _extract_tail_for_context(chunk_by_sid[sid])
                _append_ndjson(
                    log_p,
                    {
                        "ts": ts_iso(),
                        "run_id": manifest.get("run_id"),
                        "slide_id": sid,
                        "provider": prov,
                        "model": model,
                        "ok": True,
                        "resumed": True,
                        "chars": len(chunk_by_sid[sid]),
                    },
                )
                _emit_semantic(
                    slide,
                    sid,
                    chunk_by_sid[sid],
                    model_tag=model,
                    degraded=False,
                    resumed=True,
                    critique_used=False,
                )
                _persist_ck(model)
                continue
            gi = sid_to_gi.get(sid, 0)
            user = _build_slide_user(
                manifest,
                slide,
                slide_index=gi,
                slide_total=len(slides_all),
                prev_body_tail=prev_tail,
                project_keywords=kws,
            )
            degraded = False
            narrate_err: str | None = None
            chunk: str
            try:
                raw = openai_chat_completions(
                    base_url,
                    api_key,
                    model,
                    system,
                    user,
                    timeout_sec=max(timeout_sec, 90),
                    temperature=temp,
                    max_tokens=max_toks,
                )
                chunk = _normalize_slide_md_chunk(raw, sid)
            except (urllib.error.HTTPError, OSError, RuntimeError) as e:
                narrate_err = str(e)
                _append_ndjson(
                    log_p,
                    {
                        "ts": ts_iso(),
                        "run_id": manifest.get("run_id"),
                        "slide_id": sid,
                        "provider": prov,
                        "model": model,
                        "ok": False,
                        "phase": "narrate",
                        "error": narrate_err,
                    },
                )
                if not continue_on_error:
                    raise
                chunk = _fallback_chunk_from_manifest_slide(slide, sid)
                degraded = True
            if critique and not degraded:
                try:
                    chunk = _run_critique_patch_openai(
                        base_url=base_url,
                        api_key=api_key,
                        model=model,
                        slide=slide,
                        chunk=chunk,
                        sid=sid,
                        timeout_sec=timeout_sec,
                        max_tokens=max_toks,
                    )
                except Exception as e:
                    _append_ndjson(
                        log_p,
                        {
                            "ts": ts_iso(),
                            "run_id": manifest.get("run_id"),
                            "slide_id": sid,
                            "provider": prov,
                            "model": model,
                            "ok": False,
                            "phase": "critique",
                            "error": str(e),
                        },
                    )
                    if not continue_on_error:
                        raise
            chunk_by_sid[sid] = chunk
            prev_tail = _extract_tail_for_context(chunk)
            _append_ndjson(
                log_p,
                {
                    "ts": ts_iso(),
                    "run_id": manifest.get("run_id"),
                    "slide_id": sid,
                    "provider": prov,
                    "model": model,
                    "ok": True,
                    "chars": len(chunk),
                    "degraded": degraded,
                    "critique": bool(critique and not degraded),
                    "narrate_error": narrate_err,
                },
            )
            _emit_semantic(
                slide,
                sid,
                chunk,
                model_tag=model,
                degraded=degraded,
                resumed=False,
                critique_used=bool(critique and not degraded),
            )
            _persist_ck(model)
    elif prov == "cursor_agent_cli":
        model = str(cfg.get("cursor_agent_model") or cfg.get("llm_model") or "gpt-5.2")
        timeout_cli = min(int(cfg.get("cursor_agent_timeout_sec") or 180), 600)
        if resume and ck and ck_model and ck_model != model:
            print(f"提示：checkpoint model={ck_model!r} 与当前 {model!r} 不同，仍续跑。", file=sys.stderr)
        for slide in slides_iter:
            sid = str(slide.get("slide_id") or "")
            if resume and sid in completed_skip and sid in chunk_by_sid:
                prev_tail = _extract_tail_for_context(chunk_by_sid[sid])
                _append_ndjson(
                    log_p,
                    {
                        "ts": ts_iso(),
                        "run_id": manifest.get("run_id"),
                        "slide_id": sid,
                        "provider": prov,
                        "model": model,
                        "ok": True,
                        "resumed": True,
                        "chars": len(chunk_by_sid[sid]),
                    },
                )
                _emit_semantic(
                    slide,
                    sid,
                    chunk_by_sid[sid],
                    model_tag=model,
                    degraded=False,
                    resumed=True,
                    critique_used=False,
                )
                _persist_ck(model)
                continue
            gi = sid_to_gi.get(sid, 0)
            user = _build_slide_user(
                manifest,
                slide,
                slide_index=gi,
                slide_total=len(slides_all),
                prev_body_tail=prev_tail,
                project_keywords=kws,
            )
            degraded = False
            narrate_err: str | None = None
            raw = _call_cursor_agent_slide(system, user, model, timeout_sec=timeout_cli)
            if raw is None:
                narrate_err = "cursor_agent_cli_failed"
                _append_ndjson(
                    log_p,
                    {
                        "ts": ts_iso(),
                        "run_id": manifest.get("run_id"),
                        "slide_id": sid,
                        "provider": prov,
                        "model": model,
                        "ok": False,
                        "phase": "narrate",
                        "error": narrate_err,
                    },
                )
                if not continue_on_error:
                    raise RuntimeError(f"Cursor CLI 失败：{sid}")
                chunk = _fallback_chunk_from_manifest_slide(slide, sid)
                degraded = True
            else:
                chunk = _normalize_slide_md_chunk(raw, sid)
            if critique and not degraded:
                try:
                    chunk = _run_critique_patch_cursor(
                        slide=slide,
                        chunk=chunk,
                        sid=sid,
                        model=model,
                        timeout_sec=timeout_cli,
                    )
                except Exception as e:
                    _append_ndjson(
                        log_p,
                        {
                            "ts": ts_iso(),
                            "run_id": manifest.get("run_id"),
                            "slide_id": sid,
                            "provider": prov,
                            "model": model,
                            "ok": False,
                            "phase": "critique",
                            "error": str(e),
                        },
                    )
                    if not continue_on_error:
                        raise
            chunk_by_sid[sid] = chunk
            prev_tail = _extract_tail_for_context(chunk)
            _append_ndjson(
                log_p,
                {
                    "ts": ts_iso(),
                    "run_id": manifest.get("run_id"),
                    "slide_id": sid,
                    "provider": prov,
                    "model": model,
                    "ok": True,
                    "chars": len(chunk),
                    "degraded": degraded,
                    "critique": bool(critique and not degraded),
                    "narrate_error": narrate_err,
                },
            )
            _emit_semantic(
                slide,
                sid,
                chunk,
                model_tag=model,
                degraded=degraded,
                resumed=False,
                critique_used=bool(critique and not degraded),
            )
            _persist_ck(model)
    else:
        raise RuntimeError(f"不支持的 llm_provider: {prov!r}（支持 openai_compatible | cursor_agent_cli）")

    final_order = slides_all if resume else slides_work
    chunks_out: list[str] = []
    for s in final_order:
        sid = str(s.get("slide_id") or "")
        if sid not in chunk_by_sid:
            raise RuntimeError(f"输出缺页 {sid}（resume/部分生成请检查 manifest 与 md）")
        chunks_out.append(chunk_by_sid[sid])

    run_id = manifest.get("run_id", "")
    header = (
        f"# 演讲者脚本（G-semantic · LLM 草案 · run `{run_id}`）\n\n"
        f"> provider={prov}；narration_track={narration_track}。"
        f"{' resume=on' if resume else ''}\n"
        "> 定稿前请人工审阅并跑 G 门禁。\n\n"
    )
    return header + "\n\n".join(chunks_out) + "\n"


def manifest_to_no_llm_speaker_md(manifest: dict[str, Any]) -> str:
    slides = manifest.get("slides")
    if not isinstance(slides, list):
        raise ValueError("manifest 缺少 slides 数组")
    run_id = manifest.get("run_id", "")
    lines: list[str] = [
        f"# 演讲者脚本（G-semantic · --no-llm 草案 · run `{run_id}`）\n",
        "> 由 `slide_llm_input_manifest` 逐页拼接，未走 LLM；定稿请用 --llm 或人工改写。\n",
    ]
    for slide in sorted(slides, key=_slide_sort_num):
        if not isinstance(slide, dict):
            continue
        sid = slide.get("slide_id", "")
        title = slide.get("title") if isinstance(slide.get("title"), str) else ""
        body = slide.get("speaker_notes")
        if not isinstance(body, str) or not body.strip():
            body = slide.get("extract_text")
        if not isinstance(body, str):
            body = ""
        body = body.strip()
        title_short = (title or "").replace("\n", " ")[:100]
        lines.append(f"## {sid}: {title_short}\n\n**口播正文**\n\n{body}\n")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="G-semantic：manifest → 口播（--no-llm | --llm）")
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="默认：{run-dir}/qc/slide_llm_input_manifest.json",
    )
    ap.add_argument(
        "--output",
        type=Path,
        default=None,
        help="--no-llm 默认 qc/speaker_script_semantic_draft.md；--llm 默认 qc/speaker_script_semantic_llm.md",
    )
    ap.add_argument(
        "--no-llm",
        action="store_true",
        help="不调用模型，仅从 manifest 拼口播草案",
    )
    ap.add_argument(
        "--llm",
        action="store_true",
        help="逐页调用 LLM（耗 API；需 OPENAI_API_KEY 或 Cursor CLI）",
    )
    ap.add_argument(
        "--provider",
        type=str,
        default=None,
        help="覆盖 run.yaml / defaults 的 speaker_script.llm_provider",
    )
    ap.add_argument(
        "--max-slides",
        type=int,
        default=None,
        help="仅生成前 N 页（含 --from-slide 之后计数）",
    )
    ap.add_argument(
        "--from-slide",
        type=str,
        default=None,
        help="从指定 slide_id（如 S05）起生成到末尾（或直至 --max-slides）",
    )
    ap.add_argument(
        "--log",
        type=Path,
        default=None,
        help="ndjson 日志路径，默认 {run-dir}/logs/slide_llm_narration.ndjson",
    )
    ap.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="仅 openai_compatible：采样温度（默认 0.45）",
    )
    ap.add_argument(
        "--critique",
        action="store_true",
        help="每页 Narrate 后再调一轮模型做最小 patch（数字/专名/禁链/内部词）",
    )
    ap.add_argument(
        "--continue-on-error",
        action="store_true",
        help="单页 API/CLI 失败时写入 manifest 回退稿并继续（日志记 degraded）",
    )
    ap.add_argument(
        "--self-check",
        action="store_true",
        help="写盘后运行 qa_speaker_content（报告 qc/speaker_semantic_llm_self_check.json）",
    )
    ap.add_argument(
        "--resume",
        action="store_true",
        help="断点续跑：需已有 checkpoint 与 --output md；勿与 --from-slide / --max-slides 同用",
    )
    ap.add_argument(
        "--force-resume",
        action="store_true",
        help="无 checkpoint 或 manifest 变更时，从已有 --output md 推断已完成页并续跑",
    )
    ap.add_argument(
        "--install-to-decks",
        action="store_true",
        help="写盘且（若启用）self-check 通过后，备份并覆盖 decks/speaker_script.md",
    )
    ap.add_argument(
        "--emit-slide-json",
        action="store_true",
        help="每页写 qc/slide_semantic/Sxx.json（确定性 observe/interpret/数字 grounding 预览）",
    )
    ap.add_argument(
        "--normalize-speaker-md",
        action="store_true",
        help="写盘前对成稿做 normalize（## slide_id: → > ; 合并相邻重复 ## Snn），利于 parse_speaker_script / TTS",
    )
    args = ap.parse_args()
    run_dir = args.run_dir.resolve()
    mpath = args.manifest or (run_dir / "qc" / "slide_llm_input_manifest.json")

    if args.no_llm and args.llm:
        print("ERROR: 不能同时指定 --no-llm 与 --llm", file=sys.stderr)
        return 2
    if not args.no_llm and not args.llm:
        print("ERROR: 请指定 --no-llm（拼草案）或 --llm（调模型）。", file=sys.stderr)
        return 2
    if args.resume and args.no_llm:
        print("ERROR: --resume 仅支持 --llm", file=sys.stderr)
        return 2
    if args.force_resume and not args.resume:
        print("ERROR: --force-resume 须与 --resume 同用", file=sys.stderr)
        return 2

    if not mpath.is_file():
        print(f"ERROR: 缺少 manifest：{mpath}", file=sys.stderr)
        return 1

    try:
        manifest = _load_json(mpath)
        _validate_manifest(manifest)
    except Exception as e:
        print(f"ERROR: manifest 无效：{e}", file=sys.stderr)
        return 1

    if args.no_llm:
        out = args.output or (run_dir / "qc" / "speaker_script_semantic_draft.md")
        try:
            text = manifest_to_no_llm_speaker_md(manifest)
        except Exception as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1
        text = _normalize_speaker_md_text_if_needed(text, bool(args.normalize_speaker_md))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out}")
        if args.emit_slide_json:
            emit_slide_semantic_jsons_from_speaker_md(
                run_dir, manifest, text, provider="no_llm", model=""
            )
        if args.self_check:
            ec = _finalize_self_check(run_dir, out)
            if ec != 0:
                return ec
        if args.install_to_decks:
            _install_semantic_to_decks(run_dir, out)
        return 0

    out = args.output or (run_dir / "qc" / "speaker_script_semantic_llm.md")
    log_p = args.log or (run_dir / "logs" / "slide_llm_narration.ndjson")
    try:
        text = generate_llm_speaker_md(
            run_dir,
            manifest,
            provider_override=args.provider,
            max_slides=args.max_slides,
            from_slide_id=args.from_slide,
            log_path=log_p,
            temperature=args.temperature,
            critique=bool(args.critique),
            continue_on_error=bool(args.continue_on_error),
            resume=bool(args.resume),
            force_resume=bool(args.force_resume),
            output_path=out,
            manifest_path=mpath,
            emit_slide_json=bool(args.emit_slide_json),
        )
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    text = _normalize_speaker_md_text_if_needed(text, bool(args.normalize_speaker_md))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"Wrote {out}")
    print(f"Log {log_p}")
    if args.self_check:
        ec = _finalize_self_check(run_dir, out)
        if ec != 0:
            return ec
    if args.install_to_decks:
        _install_semantic_to_decks(run_dir, out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
