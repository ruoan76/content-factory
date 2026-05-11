"""E-QC-01: voiceover opening-pattern diversity (improvement point 9).

Writes qc/expression_diversity_report.json; qa_storyboard merges warnings/blocks.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from .opening_bans_yaml import load_extra_repeated_phrases

# High-frequency template phrases (video.script forbids overuse) + config/qa/shared_opening_bans.yaml
_FORBIDDEN_SUBSTRINGS_BASE = (
    "重点有三点",
    "这一页我们围绕",
    "这一页我们强调三个要点",
    "三个要点，逐项说明",
)
_EXTRA_OPENING_BANS = load_extra_repeated_phrases()
_FORBIDDEN_SUBSTRINGS = tuple(dict.fromkeys((*_FORBIDDEN_SUBSTRINGS_BASE, *_EXTRA_OPENING_BANS)))


def _opening_snippet(voiceover: str, max_len: int = 36) -> str:
    t = (voiceover or "").strip()
    if not t:
        return ""
    m = re.search(r"[。！？；\n]", t)
    if m and m.start() > 8:
        return t[: m.start() + 1].strip()
    return t[:max_len].strip()


def _normalize_sig(snippet: str) -> str:
    s = re.sub(r"\s+", "", snippet)
    return s[:24] if len(s) > 24 else s


def classify_opening(voiceover: str) -> str:
    """Coarse bucket for diversity stats (first match wins)."""
    t = (voiceover or "").strip()
    if not t:
        return "empty"
    head = t[:48]
    if re.search(r"(为什么|怎么|哪些|吗\？|吗\?)", head):
        return "question"
    if re.search(r"(来看|看下|接下来|下面|先看|我们来看)", head):
        return "guide"
    if re.search(r"(各位好|大家好|欢迎)", head):
        return "greeting"
    if re.search(r"(首先|第一[，、]|其一|第二点|第三)", head):
        return "enumerate"
    if re.search(r"(综上|小结|总结|最后)", head):
        return "summary"
    if re.search(r"(核心|关键|要点是|本质上)", head):
        return "statement"
    if re.search(r"(这一页|本页|本讲|本段)", head):
        return "page_ref"
    return "other"


def analyze_expression_diversity(
    scenes: list[dict[str, Any]],
    *,
    profile: str,
) -> dict[str, Any]:
    """
    Returns report dict with keys:
      pattern_distribution, opening_signature_counts, metrics,
      warnings (list str), blocking (list str) — blocking only for strict profile.
    """
    warnings: list[str] = []
    blocking: list[str] = []

    voiceovers = [(s.get("voiceover") or "").strip() for s in scenes]
    n = len([v for v in voiceovers if v])
    if n == 0:
        return {
            "version": 1,
            "pattern_distribution": {},
            "opening_signature_counts": {},
            "forbidden_hits": [],
            "metrics": {
                "scene_count": len(scenes),
                "non_empty_voiceover": 0,
                "unique_opening_patterns": 0,
                "max_pattern_share": 0.0,
                "max_signature_repeat": 0,
                "forbidden_occurrences": 0,
                "shared_opening_bans_extra_count": len(_EXTRA_OPENING_BANS),
                "forbidden_substring_rule_count": len(_FORBIDDEN_SUBSTRINGS),
            },
            "warnings": [],
            "blocking": [],
        }

    patterns = [classify_opening(v) for v in voiceovers]
    pat_counter = Counter(patterns)
    sigs = [_normalize_sig(_opening_snippet(v)) for v in voiceovers if v]
    sig_counter = Counter(s for s in sigs if s)

    max_pat_count = max(pat_counter.values()) if pat_counter else 0
    max_pattern_share = max_pat_count / n if n else 0.0
    unique_patterns = len(pat_counter)

    max_sig_repeat = max(sig_counter.values()) if sig_counter else 0
    for sig, cnt in sig_counter.items():
        if cnt >= 5:
            warnings.append(
                f"expression_diversity: opening signature repeats {cnt}× "
                f"(≥5): {sig!r}…"
            )

    if max_pattern_share > 0.50:
        msg = (
            f"expression_diversity: dominant opening pattern "
            f"covers {max_pattern_share:.0%} of scenes (>50% threshold)"
        )
        warnings.append(msg)
        if profile == "strict":
            blocking.append(msg)
    elif max_pattern_share > 0.30:
        warnings.append(
            f"expression_diversity: dominant opening pattern "
            f"covers {max_pattern_share:.0%} of scenes (warn >30%)"
        )

    if unique_patterns <= 2 and n >= 8:
        warnings.append(
            f"expression_diversity: only {unique_patterns} distinct opening pattern(s) "
            f"for {n} scenes (suggest ≥3)"
        )

    forbidden_hits: list[dict[str, Any]] = []
    forb_total = 0
    for i, v in enumerate(voiceovers, start=1):
        if not v:
            continue
        for sub in _FORBIDDEN_SUBSTRINGS:
            if sub in v:
                c = v.count(sub)
                forb_total += c
                forbidden_hits.append({"scene_index": i, "phrase": sub, "count": c})

    if forb_total > 0:
        warnings.append(
            f"expression_diversity: forbidden template phrases appear {forb_total} time(s) "
            f"(see report forbidden_hits)"
        )
        if forb_total >= 6 and profile == "strict":
            blocking.append(
                "expression_diversity: strict block — too many forbidden template phrases "
                f"({forb_total})"
            )

    metrics = {
        "scene_count": len(scenes),
        "non_empty_voiceover": n,
        "unique_opening_patterns": unique_patterns,
        "max_pattern_share": round(max_pattern_share, 4),
        "max_signature_repeat": max_sig_repeat,
        "forbidden_occurrences": forb_total,
        "shared_opening_bans_extra_count": len(_EXTRA_OPENING_BANS),
        "forbidden_substring_rule_count": len(_FORBIDDEN_SUBSTRINGS),
    }

    return {
        "version": 1,
        "pattern_distribution": dict(pat_counter),
        "opening_signature_counts": {k: v for k, v in sig_counter.most_common(20)},
        "forbidden_hits": forbidden_hits,
        "metrics": metrics,
        "warnings": warnings,
        "blocking": blocking,
    }
