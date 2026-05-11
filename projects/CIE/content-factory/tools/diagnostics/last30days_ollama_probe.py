#!/usr/bin/env python3
"""
Probe last30days -> Ollama (OpenAI-compatible chat completions) reliability.

Why this exists:
- last30days sometimes logs Planner/Rerank/FunJudge HTTP 503 even when GPU looks idle.
- This script isolates the LLM calls (no crawling) and records:
  HTTP code, latency, response size, extracted text length, and JSON parse success.

It reuses last30days prompt builders so the payload matches real pipeline behavior.

Usage (repo root):
  python tools/diagnostics/last30days_ollama_probe.py \
    --base-url http://127.0.0.1:11434/v1 \
    --model gemma4:26b \
    --topic "中国 生物技术 本科 大二 读研 就业 职业规划 生物信息 制药 2025 2026" \
    --runs 5
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


def normalize_chat_completions_url(base_url: str) -> str:
    b = (base_url or "").strip().rstrip("/")
    if not b:
        raise SystemExit("--base-url is empty")
    if b.endswith("/v1/chat/completions"):
        return b
    if b.endswith("/v1"):
        return f"{b}/chat/completions"
    return f"{b}/v1/chat/completions"


def load_last30days_openai_text_extractor() -> Callable[[dict[str, Any]], str]:
    """Import the extractor from vendored last30days to match real behavior."""
    import sys
    from pathlib import Path as _Path

    repo_root = _Path(__file__).resolve().parents[2]
    scripts_dir = repo_root / "skills" / "last30days" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    from lib.providers import extract_openai_text as _extract  # type: ignore

    return _extract


def extract_first_json_object(text: str) -> dict[str, Any]:
    text = (text or "").strip()
    if not text:
        raise ValueError("empty text")
    # Fast path
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Search for first {...} block (good enough for probes)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("no JSON object found in text")
    return json.loads(text[start : end + 1])


def enforce_json_prompt(prompt: str) -> str:
    return (
        prompt
        + "\n\n"
        + "CRITICAL OUTPUT CONTRACT:\n"
        + "- Return STRICT JSON only.\n"
        + "- Do not wrap with markdown fences.\n"
        + "- Do not output explanations or reasoning text.\n"
    )


def http_post_json(url: str, payload: dict[str, Any], *, timeout_sec: int) -> tuple[int, str]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "User-Agent": "content-factory/last30days_ollama_probe",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return int(resp.status), body
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return int(e.code), body
    except TimeoutError:
        return 0, "TIMEOUT"


@dataclass
class ProbeResult:
    name: str
    http_code: int
    elapsed_ms: int
    body_bytes: int
    extracted_text_chars: int
    json_ok: bool
    json_error: str | None = None
    extracted_preview: str | None = None


def make_planner_prompt(topic: str, depth: str) -> str:
    # Import last30days planner prompt builder (keeps behavior aligned)
    import sys
    from pathlib import Path

    repo_root = Path(__file__).resolve().parents[2]
    scripts_dir = repo_root / "skills" / "last30days" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    from lib.planner import _build_prompt  # type: ignore

    available = ["reddit", "tiktok", "instagram", "x", "youtube", "hackernews", "polymarket", "github", "grounding"]
    return _build_prompt(topic, available, None, depth)


def make_rerank_prompt(topic: str) -> str:
    import sys
    from pathlib import Path

    repo_root = Path(__file__).resolve().parents[2]
    scripts_dir = repo_root / "skills" / "last30days" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    from lib import rerank as rerank_mod  # type: ignore
    from lib import schema  # type: ignore

    plan = schema.QueryPlan(
        intent="factual",
        freshness_mode="balanced_recent",
        cluster_mode="none",
        raw_topic=topic,
        subqueries=[schema.SubQuery(label="q1", search_query="生物技术 就业 读研", ranking_query="生物技术专业读研还是就业更合适？", sources=["grounding"], weight=1.0)],
        source_weights={"grounding": 1.0},
        notes=[],
    )
    # 12 fake candidates with realistic field lengths
    candidates: list[schema.Candidate] = []
    for i in range(12):
        candidates.append(
            schema.Candidate(
                candidate_id=f"c{i}",
                item_id=f"it{i}",
                source="grounding",
                title=("候选标题 " + ("生物技术 " * 20))[:220],
                url="https://example.com",
                snippet=("摘要 " + ("就业 读研 生信 制药 " * 50))[:420],
                subquery_labels=["q1"],
                native_ranks={},
                local_relevance=0.5,
                freshness=50,
                engagement=None,
                source_quality=0.5,
                rrf_score=0.1,
            )
        )
    return rerank_mod._build_prompt(topic, plan, candidates)


def make_funj_prompt(topic: str) -> str:
    import sys
    from pathlib import Path

    repo_root = Path(__file__).resolve().parents[2]
    scripts_dir = repo_root / "skills" / "last30days" / "scripts"
    sys.path.insert(0, str(scripts_dir))
    from lib import rerank as rerank_mod  # type: ignore
    from lib import schema  # type: ignore

    # Reuse Candidate schema; fun judge prompt builder expects candidates list
    candidates: list[schema.Candidate] = []
    for i in range(30):
        candidates.append(
            schema.Candidate(
                candidate_id=f"c{i}",
                item_id=f"it{i}",
                source="grounding",
                title=("标题 " + ("生物医药 " * 30))[:220],
                url="https://example.com",
                snippet=("片段 " + ("AI 制药 生物信息 CRO " * 40))[:420],
                subquery_labels=["q1"],
                native_ranks={},
                local_relevance=0.5,
                freshness=50,
                engagement=None,
                source_quality=0.5,
                rrf_score=0.1,
            )
        )
    return rerank_mod._build_fun_prompt(topic, candidates)


def one_call(
    name: str,
    url: str,
    model: str,
    prompt: str,
    *,
    timeout_sec: int,
    max_tokens: int | None,
    json_mode: str,
) -> tuple[ProbeResult, str, str]:
    req_prompt = enforce_json_prompt(prompt) if json_mode in {"prompt_only", "both"} else prompt
    payload: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": req_prompt}],
        "temperature": 0,
        "stream": False,
    }
    if max_tokens is not None:
        payload["max_tokens"] = int(max_tokens)
    if json_mode in {"response_format", "both"}:
        payload["response_format"] = {"type": "json_object"}
    t0 = time.time()
    code, body = http_post_json(url, payload, timeout_sec=timeout_sec)
    elapsed_ms = int((time.time() - t0) * 1000)
    json_ok = False
    jerr = None
    extracted = ""
    if code == 200:
        try:
            parsed = json.loads(body) if body else {}
            extracted = load_last30days_openai_text_extractor()(parsed)
            _ = extract_first_json_object(extracted)
            json_ok = True
        except Exception as e:
            jerr = f"{type(e).__name__}: {e}"
    else:
        jerr = f"http_{code}"
    result = ProbeResult(
        name=name,
        http_code=code,
        elapsed_ms=elapsed_ms,
        body_bytes=len(body.encode("utf-8", errors="replace")) if isinstance(body, str) else 0,
        extracted_text_chars=len(extracted),
        json_ok=json_ok,
        json_error=jerr,
        extracted_preview=extracted[:240].replace("\n", "\\n") if extracted else "",
    )
    return result, json.dumps(payload, ensure_ascii=False), body


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True, help="e.g. http://127.0.0.1:11434/v1")
    ap.add_argument("--model", required=True, help="e.g. gemma4:26b")
    ap.add_argument("--topic", required=True)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--timeout-sec", type=int, default=120)
    ap.add_argument("--max-tokens", type=int, default=800, help="Set <0 to omit max_tokens from payload (match last30days default).")
    ap.add_argument("--depth", default="quick", choices=["quick", "default", "deep"])
    ap.add_argument("--json-mode", default="none", choices=["none", "prompt_only", "response_format", "both"])
    ap.add_argument("--out-dir", default=None, help="Optional output directory for raw payload/response dumps")
    args = ap.parse_args()

    url = normalize_chat_completions_url(args.base_url)
    model = args.model
    topic = args.topic

    planner_prompt = make_planner_prompt(topic, args.depth)
    rerank_prompt = make_rerank_prompt(topic)
    fun_prompt = make_funj_prompt(topic)

    max_tokens = None if int(args.max_tokens) < 0 else int(args.max_tokens)
    print(json.dumps({"chat_completions_url": url, "model": model, "runs": args.runs, "timeout_sec": args.timeout_sec, "max_tokens": max_tokens, "json_mode": args.json_mode}, ensure_ascii=False))
    print(json.dumps({"planner_prompt_chars": len(planner_prompt), "rerank_prompt_chars": len(rerank_prompt), "fun_prompt_chars": len(fun_prompt)}, ensure_ascii=False))

    dump_dir: Path | None = None
    if args.out_dir:
        dump_dir = Path(args.out_dir).expanduser().resolve()
        dump_dir.mkdir(parents=True, exist_ok=True)

    all_rows: list[dict[str, Any]] = []
    for i in range(1, args.runs + 1):
        for name, prompt in [("planner", planner_prompt), ("rerank", rerank_prompt), ("funjudge", fun_prompt)]:
            r, payload_s, body_s = one_call(
                name,
                url,
                model,
                prompt,
                timeout_sec=args.timeout_sec,
                max_tokens=max_tokens,
                json_mode=args.json_mode,
            )
            row = {"iter": i, **r.__dict__}
            all_rows.append(row)
            print(json.dumps(row, ensure_ascii=False))
            if dump_dir is not None:
                stem = f"iter{i:02d}_{name}"
                (dump_dir / f"{stem}.request.json").write_text(payload_s, encoding="utf-8")
                (dump_dir / f"{stem}.response.json").write_text(body_s or "", encoding="utf-8")

    ok = [r for r in all_rows if r["http_code"] == 200 and r["json_ok"]]
    total = len(all_rows)
    stage_summary: dict[str, dict[str, int]] = {}
    for stage in ("planner", "rerank", "funjudge"):
        rows = [r for r in all_rows if r["name"] == stage]
        stage_summary[stage] = {
            "total": len(rows),
            "http_200": sum(1 for r in rows if r["http_code"] == 200),
            "json_ok": sum(1 for r in rows if r["json_ok"]),
            "http_5xx": sum(1 for r in rows if 500 <= int(r["http_code"]) < 600),
            "empty_text": sum(1 for r in rows if int(r["extracted_text_chars"]) == 0),
        }
    print(json.dumps({"total_calls": total, "ok_calls": len(ok), "stage_summary": stage_summary}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

