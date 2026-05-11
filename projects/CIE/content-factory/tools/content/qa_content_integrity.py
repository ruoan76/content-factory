#!/usr/bin/env python3
"""Generic integrity gate for content artifacts (article/script/brief/etc.)."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILES_PATH = REPO_ROOT / "config" / "qa" / "content_integrity_profiles.yaml"

DEFAULT_PROFILES: dict[str, dict[str, Any]] = {
    "longform": {
        "max_h2": 12,
        "template_warn_threshold": 30,
        "required_keywords": ["风险", "结论"],
        "process_patterns": [
            r"阶段结论",
            r"下一轮",
            r"扩写路线图",
            r"第[一二三四五六七八九十0-9]+轮",
        ],
        "template_terms": ["模板", "建议", "示例", "可直接用", "写法", "附录"],
        "dup_keywords": ["持续交付", "可持续成本", "系统协同"],
    },
    "script": {
        "max_h2": 20,
        "template_warn_threshold": 40,
        "required_keywords": [],
        "process_patterns": [r"下一轮", r"待补", r"TODO", r"TBD"],
        "template_terms": ["模板", "示例", "占位", "待补"],
        "dup_keywords": ["我们", "接下来", "然后"],
    },
    "brief": {
        "max_h2": 8,
        "template_warn_threshold": 20,
        "required_keywords": [],
        "process_patterns": [r"下一轮", r"阶段结论", r"TODO", r"TBD"],
        "template_terms": ["模板", "建议", "示例"],
        "dup_keywords": ["建议", "方向", "策略"],
    },
}


def _merge_profile(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        merged[key] = value
    return merged


def load_profiles(profiles_path: Path | None = None) -> dict[str, dict[str, Any]]:
    path = (profiles_path or DEFAULT_PROFILES_PATH).resolve()
    if not path.exists():
        return DEFAULT_PROFILES

    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    loaded = data.get("profiles", {}) if isinstance(data, dict) else {}
    if not isinstance(loaded, dict):
        raise ValueError("Invalid profiles YAML: top-level 'profiles' must be a mapping")

    merged_profiles: dict[str, dict[str, Any]] = {k: dict(v) for k, v in DEFAULT_PROFILES.items()}
    for profile_name, profile_cfg in loaded.items():
        if not isinstance(profile_cfg, dict):
            raise ValueError(f"Invalid profile '{profile_name}': expected mapping")
        base = merged_profiles.get(profile_name, {})
        merged_profiles[profile_name] = _merge_profile(base, profile_cfg)
    return merged_profiles


PROFILES: dict[str, dict[str, Any]] = load_profiles()


def analyze(md: str, profile: dict[str, Any]) -> dict[str, Any]:
    h2 = re.findall(r"^##\s+(.+)$", md, flags=re.MULTILINE)
    blockers: list[str] = []
    warnings: list[str] = []

    process_hits = []
    for title in h2:
        for patt in profile["process_patterns"]:
            if re.search(patt, title):
                process_hits.append(title)
                break
    if process_hits:
        blockers.append(f"Process-oriented headings found: {len(process_hits)}")

    if len(h2) > int(profile["max_h2"]):
        warnings.append(f"Too many H2 sections: {len(h2)} (>{profile['max_h2']})")

    template_count = sum(md.count(term) for term in profile["template_terms"])
    if template_count >= int(profile["template_warn_threshold"]):
        warnings.append(f"Template-heavy language count is high: {template_count}")

    repeated = 0
    for kw in profile["dup_keywords"]:
        if md.count(kw) >= 8:
            repeated += 1
    if repeated >= 3:
        warnings.append("Potential repetitive wording detected")

    missing_keywords = [kw for kw in profile["required_keywords"] if kw not in md]
    if missing_keywords:
        warnings.append(f"Missing recommended sections/keywords: {','.join(missing_keywords)}")

    return {
        "passed": len(blockers) == 0,
        "blockers": blockers,
        "warnings": warnings,
        "metrics": {
            "h2_count": len(h2),
            "process_heading_hits": process_hits,
            "template_term_count": template_count,
            "chars": len(md),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generic QA gate for content integrity")
    parser.add_argument("--input", required=True, help="Path to content markdown/text file")
    parser.add_argument("--report", required=True, help="Path to output JSON report")
    parser.add_argument(
        "--profiles-yaml",
        default=None,
        help="Optional YAML file with profile overrides (default: config/qa/content_integrity_profiles.yaml)",
    )
    parser.add_argument(
        "--profile",
        default="longform",
        help="Quality profile by content type",
    )
    args = parser.parse_args()

    profiles = load_profiles(Path(args.profiles_yaml).resolve() if args.profiles_yaml else None)
    if args.profile not in profiles:
        raise SystemExit(
            f"Unknown profile: {args.profile}. Available: {', '.join(sorted(profiles.keys()))}"
        )

    input_path = Path(args.input).resolve()
    report_path = Path(args.report).resolve()
    md = input_path.read_text(encoding="utf-8")
    result = analyze(md, profiles[args.profile])
    result["profile"] = args.profile
    result["profiles_yaml"] = str((Path(args.profiles_yaml).resolve() if args.profiles_yaml else DEFAULT_PROFILES_PATH))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
