#!/usr/bin/env python3
"""Quality gate for speaker script content/aesthetics."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.storyboard.opening_bans_yaml import (
    load_extra_repeated_phrases,
    load_internal_process_leak_substrings,
)


DEFAULT_PROFILE = {
    "template_opening_max_share": 0.35,
    "max_repeated_phrase_hits": 4,
    "max_long_sentence_ratio": 0.45,
    "min_evidence_ratio": 0.5,
    "min_specificity_ratio": 0.35,
    "min_action_scenes": 2,
    "block_on_total_score_below": 75,
}

STRICT_PROFILE = {
    **DEFAULT_PROFILE,
    "template_opening_max_share": 0.30,
    "max_repeated_phrase_hits": 3,
    "max_long_sentence_ratio": 0.40,
    "min_evidence_ratio": 0.60,
    "min_specificity_ratio": 0.45,
    "min_action_scenes": 3,
    "block_on_total_score_below": 80,
}

# 互联网口播向：更紧的句式/证据/口语在场，并把常见「软警告」升格为阻断（gate_mode）
WEB_NATIVE_PROFILE: dict[str, Any] = {
    **STRICT_PROFILE,
    "template_opening_max_share": 0.28,
    "max_long_sentence_ratio": 0.38,
    "min_evidence_ratio": 0.55,
    "min_specificity_ratio": 0.40,
    "block_on_total_score_below": 77,
    "gate_mode": "internet_hard",
    "max_abstract_density_per_1k": 8.5,
    "require_opening_hook_s01": True,
    "min_colloquial_scene_ratio": 0.15,
    "max_formal_stiff_hits": 2,
}

REPEATED_PHRASES_CORE = [
    "本页关键抓手是",
    "核心命题是",
    "结论很直接",
    "第一批",
]
_EXTRA_YAML_PHRASES = load_extra_repeated_phrases()
REPEATED_PHRASES = list(dict.fromkeys([*REPEATED_PHRASES_CORE, *_EXTRA_YAML_PHRASES]))
_INTERNAL_LEAK_SUBSTRINGS = load_internal_process_leak_substrings()

ABSTRACT_TERMS = [
    "体系",
    "能力",
    "闭环",
    "方法论",
    "协同",
    "机制",
    "路径",
    "价值",
]

# 口播可念读的「证据感」锚点。刻意不包含 http(s)：**完整 URL 不应出现在口播正文**（见 generate_speaker_script 提示与 BEST_PRACTICES）。
EVIDENCE_MARKERS = [
    "%",
    "数据",
    "指标",
    "样本",
    "来源",
    "case",
    "github",
]

# 人文学术 / 典籍 / 溯源类口播：用可念短语代替念链接，同样计为 evidence scene。
ORAL_CITATION_MARKERS = [
    "整理本",
    "传世本",
    "帛书",
    "竹简",
    "考古",
    "发掘",
    "文物",
    "异文",
    "避讳",
    "学界",
    "专著",
    "白皮书",
    "年报",
    "官网",
    "公开信息",
    "一手",
    "二手",
    "口径",
    "样本量",
]

ACTION_MARKERS = [
    "本周",
    "今天",
    "立即",
    "先",
    "再",
    "执行",
    "验收",
    "清单",
]

FORMAL_STIFF_PHRASES = [
    "综上所述",
    "总而言之",
    "值得注意的是",
    "本文旨在",
    "以期通过",
    "下面我们将围绕",
    "综上所述，",
]

COLLOQUIAL_MARKERS = [
    "说白了",
    "说实话",
    "咱们",
    "这期",
    "这一页",
    "这一集",
    "很多人",
    "你可能会问",
    "你可能会",
    "你会发现",
    "很多人觉得",
    "问题来了",
    "有没有发现",
    "其实大家",
    "先把话说清楚",
    "别急着",
    "看完这条",
    "你先想",
    "你可以",
    "如果你",
    "我们先",
    "咱们来",
    "先别急着",
]

_HOOK_HEAD_CHARS = 120
_HOOK_RE = re.compile(
    r"[？?！!]|吗[，,]|什么|为什么|怎么|凭什么|别急|真相|坑在哪|关键就|先来泼|八成|大多数|注意[，,]|这两|这三"
)


def _has_opening_hook(text: str) -> bool:
    if not text:
        return False
    head = text[:_HOOK_HEAD_CHARS]
    if _HOOK_RE.search(head):
        return True
    return bool(re.search(r"\d", head))


def _has_colloquial(text: str) -> bool:
    return any(m in text for m in COLLOQUIAL_MARKERS)


def _split_scenes(md: str) -> list[dict[str, str]]:
    parts = re.split(r"^##\s+(S\d+):\s*(.+)$", md, flags=re.MULTILINE)
    scenes: list[dict[str, str]] = []
    i = 1
    while i + 2 < len(parts):
        sid = parts[i].strip()
        title = parts[i + 1].strip()
        block = parts[i + 2]
        body = _extract_body(block)
        scenes.append({"id": sid, "title": title, "body": body, "block": block})
        i += 3
    return scenes


def _extract_body(block: str) -> str:
    m = re.search(r"\*\*口播正文\*\*\s*(.*?)\s*(\*\*要点\*\*|$)", block, flags=re.DOTALL)
    if not m:
        return ""
    body = m.group(1).strip()
    body = re.sub(r"\s+", " ", body)
    return body


def _opening_signature(text: str) -> str:
    if not text:
        return ""
    first = re.split(r"[。！？.!?]", text)[0].strip()
    first = re.sub(r"\d+", "#", first)
    return first[:24]


def _sentences(text: str) -> list[str]:
    chunks = re.split(r"[。！？.!?]", text)
    return [c.strip() for c in chunks if c.strip()]


def _has_evidence(text: str) -> bool:
    t = text.lower()
    if any(m in t for m in EVIDENCE_MARKERS):
        return True
    if bool(re.search(r"\d", t)):
        return True
    if any(m in text for m in ORAL_CITATION_MARKERS):
        return True
    # 典籍/专著名对口播可溯源（不念 URL）；成对书名号视为证据锚点，与人文学术类脚本一致
    if "《" in text and "》" in text:
        return True
    return False


_SPOKEN_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


def _has_specificity(text: str, project_keywords: list[str]) -> bool:
    t = text.lower()
    return any(k.lower() in t for k in project_keywords if k.strip())


def _has_action(text: str) -> bool:
    return any(m in text for m in ACTION_MARKERS)


def _has_data_report_numeric_signal(text: str) -> bool:
    """Heuristic for 解读向口播: digits, %, or common comparison vocabulary."""
    if not text:
        return False
    if "%" in text:
        return True
    if re.search(r"\d", text):
        return True
    return any(
        t in text
        for t in ("同比", "环比", "份额", "百分点", "增减", "贡献度", "拆解", "面板", "样本量", "口径")
    )


def _data_report_manifest_chart_row_count(run_dir: Path) -> int:
    dm = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if not dm.is_file():
        return 0
    try:
        dj = json.loads(dm.read_text(encoding="utf-8"))
    except Exception:
        return 0
    rows = dj.get("slides")
    if not isinstance(rows, list):
        return 0
    return sum(1 for r in rows if isinstance(r, dict) and str(r.get("chart", "")).strip())


def augment_data_report_speaker_metrics(
    run_dir: Path, result: dict[str, Any], scenes: list[dict[str, str]]
) -> None:
    """When ``run.yaml`` sets data_report_interpretation, attach soft metrics/warnings (non-blocking)."""
    if yaml is None:
        return
    p = run_dir / "run.yaml"
    if not p.is_file():
        return
    try:
        cfg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return
    if not isinstance(cfg, dict):
        return
    if str(cfg.get("product_run_profile") or "").strip().lower() != "data_report_interpretation":
        return
    if not scenes:
        return
    metrics = result.setdefault("metrics", {})
    if not isinstance(metrics, dict):
        return
    metrics["product_run_profile"] = "data_report_interpretation"
    n_sc = len(scenes)
    with_sig = sum(1 for s in scenes if _has_data_report_numeric_signal(s.get("body") or ""))
    ratio = with_sig / n_sc if n_sc else 0.0
    metrics["data_report_numeric_scene_ratio"] = round(ratio, 4)
    metrics["data_report_numeric_scene_count"] = with_sig
    missing = [s["id"] for s in scenes if not _has_data_report_numeric_signal(s.get("body") or "")]
    metrics["data_report_numeric_missing_slide_ids"] = missing[:16]
    chart_rows = _data_report_manifest_chart_row_count(run_dir)
    metrics["data_report_manifest_chart_rows"] = chart_rows
    warns = result.setdefault("warnings", [])
    if not isinstance(warns, list):
        return
    if n_sc >= 6 and ratio < 0.35:
        warns.append(
            "data_report_interpretation: fewer than 35% of slides use digits, %, or yoy/share vocabulary "
            f"in narration ({with_sig}/{n_sc}); align voiceover with KPI tables or chart footnotes."
        )
    if chart_rows >= 3 and ratio < 0.45:
        warns.append(
            f"data_report_interpretation: manifest lists {chart_rows} chart row(s) but only {with_sig}/{n_sc} "
            "slides show numeric/compare language; tighten binding to on-screen numbers."
        )


def analyze(md: str, profile: dict[str, Any], project_keywords: list[str]) -> dict[str, Any]:
    scenes = _split_scenes(md)
    if not scenes:
        return {
            "passed": False,
            "blocking_issues": ["no scene sections parsed from speaker script"],
            "warnings": [],
            "metrics": {},
            "scores": {},
            "total_score": 0,
        }

    openings = [_opening_signature(s["body"]) for s in scenes if s["body"]]
    opening_dist: dict[str, int] = {}
    for sig in openings:
        opening_dist[sig] = opening_dist.get(sig, 0) + 1
    max_opening_share = (max(opening_dist.values()) / len(openings)) if openings else 0.0

    repeated_phrase_hits = sum(md.count(p) for p in REPEATED_PHRASES)
    abstract_hits = sum(md.count(t) for t in ABSTRACT_TERMS)
    chars = len(md)
    abstract_density = (abstract_hits / max(chars, 1)) * 1000.0

    sentence_lens = [len(sen) for s in scenes for sen in _sentences(s["body"])]
    long_sentence_ratio = (
        sum(1 for ln in sentence_lens if ln >= 40) / len(sentence_lens) if sentence_lens else 0.0
    )

    evidence_scenes = sum(1 for s in scenes if _has_evidence(s["body"]))
    specificity_scenes = sum(1 for s in scenes if _has_specificity(s["body"], project_keywords))
    action_scenes = sum(1 for s in scenes if _has_action(s["body"]))

    url_scenes = [s["id"] for s in scenes if _SPOKEN_URL_RE.search(s.get("body") or "")]

    evidence_ratio = evidence_scenes / len(scenes)
    specificity_ratio = specificity_scenes / len(scenes)
    colloq_n = sum(1 for s in scenes if _has_colloquial(s["body"]))
    colloq_r = (colloq_n / len(scenes)) if scenes else 0.0

    blocking_issues: list[str] = []
    warnings: list[str] = []
    _hard = blocking_issues if profile.get("gate_mode") == "internet_hard" else warnings

    if max_opening_share > profile["template_opening_max_share"]:
        msg = (
            f"opening pattern share too high: {max_opening_share:.2%} "
            f"(>{profile['template_opening_max_share']:.0%})"
        )
        _hard.append(msg)
    if repeated_phrase_hits > profile["max_repeated_phrase_hits"]:
        msg = (
            f"repeated template phrases too many: {repeated_phrase_hits} "
            f"(>{profile['max_repeated_phrase_hits']})"
        )
        _hard.append(msg)
    # 长句占比仅作听感提示，不作为门禁阻断（通顺、信息密度以人工与总分为主）
    if long_sentence_ratio > profile["max_long_sentence_ratio"]:
        msg = (
            f"long sentence ratio elevated (advisory): {long_sentence_ratio:.2%} "
            f"(>{profile['max_long_sentence_ratio']:.0%}; 建议朗读自检停顿，非硬性不通过项)"
        )
        warnings.append(msg)
    if evidence_ratio < profile["min_evidence_ratio"]:
        msg = (
            f"evidence scene ratio too low: {evidence_ratio:.2%} "
            f"(<{profile['min_evidence_ratio']:.0%})"
        )
        _hard.append(msg)
    if project_keywords and specificity_ratio < profile["min_specificity_ratio"]:
        msg = (
            f"project specificity ratio too low: {specificity_ratio:.2%} "
            f"(<{profile['min_specificity_ratio']:.0%})"
        )
        _hard.append(msg)
    if action_scenes < profile["min_action_scenes"]:
        msg = (
            f"action-oriented scenes too few: {action_scenes} "
            f"(<{profile['min_action_scenes']})"
        )
        _hard.append(msg)

    if url_scenes:
        warnings.append(
            "口播正文含完整 http(s) URL（TTS 听感差、难记忆）；请改为机构名/文献名/年份，链接放简介或文稿："
            + ", ".join(url_scenes)
        )

    leak_rows: list[str] = []
    for s in scenes:
        body = s.get("body") or ""
        hits = [t for t in _INTERNAL_LEAK_SUBSTRINGS if t and t in body]
        if hits:
            leak_rows.append(f"{s['id']}: {','.join(hits[:5])}")
    if leak_rows:
        warnings.append(
            "口播正文出现内部流程/工程用语（听众无上下文），请改为对外可理解表述："
            + "; ".join(leak_rows[:10])
            + ("…" if len(leak_rows) > 10 else "")
        )

    formal_stiff_hits = sum(md.count(p) for p in FORMAL_STIFF_PHRASES)
    max_formal = profile.get("max_formal_stiff_hits")
    if max_formal is not None and formal_stiff_hits > int(max_formal):
        blocking_issues.append(
            f"formal/stiff phrasing too many for internet broadcast: {formal_stiff_hits} (>{max_formal})"
        )

    max_abs = profile.get("max_abstract_density_per_1k")
    if max_abs is not None and abstract_density > float(max_abs):
        blocking_issues.append(
            f"abstract term density too high: {abstract_density:.2f} per 1k chars (>{max_abs})"
        )

    if profile.get("require_opening_hook_s01") and scenes:
        body0 = scenes[0].get("body") or ""
        if not _has_opening_hook(body0):
            blocking_issues.append(
                "S01 missing internet-style opening hook "
                "(use question, contrast, number, or punchy line in first ~120 chars)"
            )

    min_colloq = profile.get("min_colloquial_scene_ratio")
    if min_colloq is not None and scenes:
        if colloq_r < float(min_colloq):
            blocking_issues.append(
                f"colloquial presence too low for internet broadcast: {colloq_r:.2%} "
                f"(<{float(min_colloq):.0%}; add natural 口语衔接如「说白了/你可能会问」等)"
            )

    s_diversity = max(0, min(100, int(100 * (1 - max_opening_share))))
    s_rhythm = max(0, min(100, int(100 * (1 - long_sentence_ratio))))
    s_evidence = max(0, min(100, int(100 * evidence_ratio)))
    if project_keywords:
        s_specificity = max(0, min(100, int(100 * specificity_ratio)))
    else:
        s_specificity = s_evidence
    s_action = max(0, min(100, int(100 * min(action_scenes / 4.0, 1.0))))

    total_score = int(
        s_diversity * 0.25
        + s_rhythm * 0.20
        + s_evidence * 0.20
        + s_specificity * 0.20
        + s_action * 0.15
    )
    if total_score < profile["block_on_total_score_below"]:
        blocking_issues.append(
            f"total aesthetic/content score too low: {total_score} "
            f"(<{profile['block_on_total_score_below']})"
        )

    return {
        "passed": len(blocking_issues) == 0,
        "blocking_issues": blocking_issues,
        "warnings": warnings,
        "metrics": {
            "scene_count": len(scenes),
            "max_opening_pattern_share": round(max_opening_share, 4),
            "opening_pattern_distribution": opening_dist,
            "repeated_phrase_hits": repeated_phrase_hits,
            "abstract_term_hits": abstract_hits,
            "abstract_term_density_per_1k_chars": round(abstract_density, 2),
            "long_sentence_ratio": round(long_sentence_ratio, 4),
            "evidence_scene_ratio": round(evidence_ratio, 4),
            "specificity_scene_ratio": round(specificity_ratio, 4),
            "action_scene_count": action_scenes,
            "formal_stiff_hits": formal_stiff_hits,
            "colloquial_scene_ratio": round(colloq_r, 4),
            "scenes_with_spoken_url": len(url_scenes),
            "spoken_url_scene_ids": url_scenes[:16],
            "internal_leak_substring_rule_count": len(_INTERNAL_LEAK_SUBSTRINGS),
            "internal_leak_scene_count": len(leak_rows),
            "internal_leak_preview": leak_rows[:12],
            "opening_hook_s01": bool(scenes and _has_opening_hook(scenes[0].get("body") or "")),
            "project_keywords_configured": bool(project_keywords),
            "shared_opening_bans_extra_count": len(_EXTRA_YAML_PHRASES),
            "repeated_phrase_rule_count": len(REPEATED_PHRASES),
        },
        "scores": {
            "diversity": s_diversity,
            "rhythm": s_rhythm,
            "evidence": s_evidence,
            "specificity": s_specificity,
            "actionability": s_action,
        },
        "total_score": total_score,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="QA gate for speaker content quality")
    parser.add_argument("--input", required=True, help="Path to speaker_script.md")
    parser.add_argument("--report", required=True, help="Path to output report json")
    parser.add_argument(
        "--profile",
        choices=["standard", "strict", "web_native"],
        default="standard",
    )
    parser.add_argument(
        "--project-keywords",
        default="",
        help="Comma-separated project keywords for specificity checks (empty = skip specificity ratio gate)",
    )
    parser.add_argument(
        "--run-dir",
        default="",
        help="Optional runs/<id> root; when run.yaml has product_run_profile=data_report_interpretation, "
        "adds data_report_* metrics and non-blocking narration hints.",
    )
    args = parser.parse_args()

    profile_map = {
        "standard": DEFAULT_PROFILE,
        "strict": STRICT_PROFILE,
        "web_native": WEB_NATIVE_PROFILE,
    }
    profile = profile_map[args.profile]
    input_path = Path(args.input).resolve()
    report_path = Path(args.report).resolve()
    content = input_path.read_text(encoding="utf-8")
    keywords = [x.strip() for x in args.project_keywords.split(",") if x.strip()]

    result = analyze(content, profile, keywords)
    result["profile"] = args.profile
    rd = str(args.run_dir or "").strip()
    if rd:
        augment_data_report_speaker_metrics(Path(rd).resolve(), result, _split_scenes(content))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
