#!/usr/bin/env python3
"""Minimal QA gate router for stage A/C/D/E/F/G/H."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run.state_store import save_state_if_version_matches

CONTENT_INTEGRITY_MAP_PATH = REPO_ROOT / "config" / "qa" / "content_integrity_artifact_map.yaml"
DEFAULTS_YAML_PATH = REPO_ROOT / "config" / "defaults.yaml"


def _load_defaults_yaml() -> dict[str, Any]:
    if not DEFAULTS_YAML_PATH.exists():
        return {}
    try:
        data = yaml.safe_load(DEFAULTS_YAML_PATH.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def resolve_speaker_aesthetic_profile(run_dir: Path, gate_profile: str | None) -> str:
    """standard | strict | web_native — run.yaml 优先，其次 defaults.yaml，最后随 gate strict。"""
    run_cfg = load_run_cfg(run_dir)
    qa_run = run_cfg.get("qa") if isinstance(run_cfg.get("qa"), dict) else {}
    v = str(qa_run.get("speaker_aesthetic_profile") or "").strip().lower()
    if v in {"standard", "strict", "web_native"}:
        return v
    qa_def = _load_defaults_yaml().get("qa")
    qa_def = qa_def if isinstance(qa_def, dict) else {}
    v2 = str(qa_def.get("speaker_aesthetic_profile") or "").strip().lower()
    if v2 in {"standard", "strict", "web_native"}:
        return v2
    return "strict" if str(gate_profile or "").lower() == "strict" else "standard"


def resolve_project_keywords(run_dir: Path) -> str:
    """Merge defaults.speaker_script with run.speaker_script; return comma-separated keywords."""
    ddef = _load_defaults_yaml().get("speaker_script")
    base = dict(ddef) if isinstance(ddef, dict) else {}
    run_cfg = load_run_cfg(run_dir)
    run_ss = run_cfg.get("speaker_script")
    if isinstance(run_ss, dict):
        merged = dict(base)
        merged.update(run_ss)
    else:
        merged = base
    raw = merged.get("project_keywords")
    if raw is None:
        return ""
    if isinstance(raw, list):
        parts = [str(x).strip() for x in raw if str(x).strip()]
    elif isinstance(raw, str):
        parts = [x.strip() for x in raw.split(",") if x.strip()]
    else:
        return ""
    return ",".join(parts)


def resolve_slide_semantic_gate(
    run_dir: Path,
) -> tuple[bool, bool, bool, bool]:
    """Slide semantic QA inside G: enabled, strict manifest, fail-on-degraded, require-main-claim.

    Keys under ``qa`` in ``run.yaml`` then ``config/defaults.yaml``:
    ``slide_semantic_in_g`` (default false), ``slide_semantic_strict_manifest`` (default true),
    ``slide_semantic_fail_on_degraded`` (default false), ``slide_semantic_require_main_claim`` (default false).
    """
    qa_def = _load_defaults_yaml().get("qa")
    qa_def = qa_def if isinstance(qa_def, dict) else {}
    run_cfg = load_run_cfg(run_dir)
    qa_run = run_cfg.get("qa") if isinstance(run_cfg.get("qa"), dict) else {}

    def _bool_from(d: dict[str, Any], key: str, default: bool) -> bool:
        v = d.get(key)
        if isinstance(v, bool):
            return v
        if isinstance(v, str):
            return v.strip().lower() in {"1", "true", "yes", "on"}
        return default

    in_g = _bool_from(qa_run, "slide_semantic_in_g", _bool_from(qa_def, "slide_semantic_in_g", False))
    strict = _bool_from(
        qa_run,
        "slide_semantic_strict_manifest",
        _bool_from(qa_def, "slide_semantic_strict_manifest", True),
    )
    fail_degr = _bool_from(
        qa_run,
        "slide_semantic_fail_on_degraded",
        _bool_from(qa_def, "slide_semantic_fail_on_degraded", False),
    )
    req_claim = _bool_from(
        qa_run,
        "slide_semantic_require_main_claim",
        _bool_from(qa_def, "slide_semantic_require_main_claim", False),
    )
    return in_g, strict, fail_degr, req_claim


def _any_slide_semantic_json(run_dir: Path) -> bool:
    d = run_dir / "qc" / "slide_semantic"
    if not d.is_dir():
        return False
    return any(p.is_file() and _SLIDE_SEM_JSON.match(p.name) for p in d.iterdir())


def run_slide_semantic_gate(run_dir: Path, results: dict[str, Any]) -> None:
    """Optional G-stage check for ``qc/slide_semantic/S*.json`` (see ``tools/run/qa_slide_semantic.py``)."""
    enabled, strict, fail_on_degraded, require_main_claim = resolve_slide_semantic_gate(run_dir)
    if not enabled:
        return

    report_path = run_dir / "qc" / "slide_semantic_qa_report.json"
    mpath = run_dir / "qc" / "slide_llm_input_manifest.json"

    if not _any_slide_semantic_json(run_dir):
        results["checks"].append(
            {
                "name": "qa.slide_semantic",
                "passed": False,
                "report": report_path.as_posix(),
                "details": {
                    "reason": "no_slide_semantic_json",
                    "hint": "Emit qc/slide_semantic/S*.json (e.g. slide_llm_narrate.py --emit-slide-json) or set qa.slide_semantic_in_g: false",
                },
            }
        )
        return

    if strict and not mpath.is_file():
        results["checks"].append(
            {
                "name": "qa.slide_semantic",
                "passed": False,
                "report": report_path.as_posix(),
                "details": {
                    "reason": "strict_manifest_missing",
                    "manifest": mpath.as_posix(),
                    "hint": "Add qc/slide_llm_input_manifest.json or set qa.slide_semantic_strict_manifest: false",
                },
            }
        )
        return

    from tools.run.qa_slide_semantic import run_qa

    eff_ok, report = run_qa(
        run_dir,
        manifest_path=mpath if strict else None,
        strict_manifest=strict,
        write_bundle=False,
        warn_only=False,
        fail_on_degraded=fail_on_degraded,
        require_main_claim=require_main_claim,
    )
    results["checks"].append(
        {
            "name": "qa.slide_semantic",
            "passed": bool(eff_ok),
            "report": report_path.as_posix(),
            "details": {
                "strict_manifest": strict,
                "fail_on_degraded": fail_on_degraded,
                "require_main_claim": require_main_claim,
                "numbers_grounding_failures": report.get("numbers_grounding_failures"),
                "missing_interpret_lite": report.get("missing_interpret_lite"),
                "missing_json_vs_manifest": report.get("missing_json_vs_manifest"),
                "degraded_slides": report.get("degraded_slides"),
                "empty_main_claim_slides": report.get("empty_main_claim_slides"),
            },
        }
    )


STAGE_SPEC: dict[str, dict[str, Any]] = {
    "A": {
        "rank": 1,
        "next_token": "进入 C 阶段",
        "artifacts": ["raw/source_index.json", "raw/notes/deep_research.md", "qc/A_report.json"],
        "manifest_keys": {
            "raw/source_index.json": "A.source_index",
            "raw/notes/deep_research.md": "A.deep_research",
            "qc/A_report.json": "A.qa_report",
        },
    },
    "C": {
        "rank": 2,
        "next_token": "进入 D 阶段",
        "artifacts": ["articles/article_release.md", "articles/article.json", "qc/C_integrity_report.json"],
        "manifest_keys": {
            "articles/article_release.md": "C.article",
            "articles/article.json": "C.article_json",
            "qc/C_integrity_report.json": "C.integrity_report",
        },
    },
    "D": {
        "rank": 3,
        "next_token": "进入 G 阶段",
        "artifacts": ["decks/slides.json", "qc/D_report.json"],
        "manifest_keys": {
            "decks/slides.json": "D.slides",
            "qc/D_report.json": "D.qa_report",
        },
    },
    "G": {
        "rank": 4,
        "next_token": "进入 E 阶段",
        "artifacts": ["decks/speaker_script.md", "qc/G_integrity_report.json", "qc/G_speaker_content_report.json"],
        "manifest_keys": {
            "decks/speaker_script.md": "G.speaker_script",
            "qc/G_integrity_report.json": "G.integrity_report",
            "qc/G_speaker_content_report.json": "G.speaker_content_report",
        },
    },
    "E": {
        "rank": 5,
        "next_token": "进入 F 阶段",
        "artifacts": ["storyboards/storyboard.json", "qc/E_report.json", "qc/E_speaker_content_report.json"],
        "manifest_keys": {
            "storyboards/storyboard.json": "E.storyboard",
            "qc/E_report.json": "E.qa_report",
            "qc/E_speaker_content_report.json": "E.speaker_content_report",
        },
    },
    "F": {
        "rank": 6,
        "next_token": "进入 H 阶段",
        "artifacts": ["video/video_manifest.json", "qc/F_report.json"],
        "manifest_keys": {
            "video/video_manifest.json": "F.video_manifest",
            "qc/F_report.json": "F.qa_report",
        },
    },
    "H": {
        "rank": 7,
        "next_token": "继续",
        "artifacts": ["video/video_manifest.json", "video/captions.srt", "qc/H_report.json"],
        "manifest_keys": {
            "video/video_manifest.json": "H.video_manifest",
            "video/captions.srt": "H.captions",
            "qc/H_report.json": "H.qa_report",
        },
    },
}

CHECK_FAILURE_STAGE: dict[str, str] = {
    "qa.research": "A",
    "qa.research_dependency": "C",
    "qa.theme_candidates_validate": "C",
    "qa.content_integrity.c": "C",
    "qa.deck": "D",
    "qa.storyboard": "E",
    "qa.content_flow": "E",
    "qa.video": "F",
    "qa.speaker_script": "G",
    "qa.content_integrity.g": "G",
    "qa.speaker_content.g": "G",
    "qa.slide_semantic": "G",
    "qa.speaker_content.e": "E",
    "qa.subtitle_alignment": "H",
}

_SLIDE_SEM_JSON = re.compile(r"^S\d{2}\.json$")


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage_rank(stage: str) -> int:
    st = STAGE_SPEC.get(str(stage).upper(), {})
    return int(st.get("rank", 0) or 0)


def load_run_cfg(run_dir: Path) -> dict[str, Any]:
    run_yaml = run_dir / "run.yaml"
    if not run_yaml.exists():
        return {}
    try:
        return yaml.safe_load(run_yaml.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def _defaults_qa() -> dict[str, Any]:
    qa = _load_defaults_yaml().get("qa")
    return qa if isinstance(qa, dict) else {}


def _effective_llm_review_enforce(run_dir: Path, run_cfg: dict[str, Any]) -> bool:
    if is_sample_run(run_dir):
        return False
    qa = run_cfg.get("qa") if isinstance(run_cfg.get("qa"), dict) else {}
    if "llm_review_enforce" in qa:
        return bool(qa.get("llm_review_enforce"))
    return bool(_defaults_qa().get("llm_review_enforce"))


def _effective_llm_review_stages(run_cfg: dict[str, Any]) -> list[str]:
    qa = run_cfg.get("qa") if isinstance(run_cfg.get("qa"), dict) else {}
    if "llm_review_stages" in qa:
        raw = qa.get("llm_review_stages")
    else:
        raw = _defaults_qa().get("llm_review_stages")
    if not isinstance(raw, list):
        return []
    return [str(x).strip().upper() for x in raw if str(x).strip()]


def check_llm_review_artifacts(run_dir: Path, run_cfg: dict[str, Any], *, anchor_stage: str) -> dict[str, Any]:
    """B+/A+/C+：在 qa_gate A/C 锚点校验 qc/*_llm_review.json 存在且 schema 合法（不替代审稿脚本本身）。"""
    qc_dir = run_dir / "qc"
    if not _effective_llm_review_enforce(run_dir, run_cfg):
        return {
            "name": "qa.llm_review_artifacts",
            "passed": True,
            "report": qc_dir.as_posix(),
            "details": {"skipped": True, "reason": "llm_review_enforce off or sample_run"},
        }
    stages = _effective_llm_review_stages(run_cfg)
    if not stages:
        return {
            "name": "qa.llm_review_artifacts",
            "passed": True,
            "report": qc_dir.as_posix(),
            "details": {"skipped": True, "reason": "llm_review_stages empty"},
        }

    missing: list[str] = []
    if anchor_stage == "A":
        if "B" in stages and not (qc_dir / "B_llm_review.json").is_file():
            missing.append("qc/B_llm_review.json")
    elif anchor_stage == "C":
        if "B" in stages and not (qc_dir / "B_llm_review.json").is_file():
            missing.append("qc/B_llm_review.json")
        if "A" in stages and not (qc_dir / "A_llm_review.json").is_file():
            missing.append("qc/A_llm_review.json")
        if "C" in stages:
            c_files = list(qc_dir.glob("C_llm_review*.json")) if qc_dir.is_dir() else []
            if not c_files:
                missing.append("qc/C_llm_review*.json")
    else:
        return {
            "name": "qa.llm_review_artifacts",
            "passed": True,
            "report": qc_dir.as_posix(),
            "details": {"skipped": True, "reason": f"no rules for anchor_stage={anchor_stage!r}"},
        }

    if missing:
        return {
            "name": "qa.llm_review_artifacts",
            "passed": False,
            "report": qc_dir.as_posix(),
            "details": {
                "anchor_stage": anchor_stage,
                "required_stages": stages,
                "missing": missing,
                "hint": "python tools/run/llm_article_pipeline_review.py --run-dir runs/<run_id> --stage B|A|C",
            },
        }

    vcmd = [
        sys.executable,
        str(REPO_ROOT / "tools" / "run" / "validate_llm_article_review.py"),
        "--run-dir",
        str(run_dir),
    ]
    cp = run(vcmd)
    ok = cp.returncode == 0
    return {
        "name": "qa.llm_review_artifacts",
        "passed": ok,
        "report": qc_dir.as_posix(),
        "details": {
            "anchor_stage": anchor_stage,
            "required_stages": stages,
            "validate_exit_code": cp.returncode,
            "validate_stderr": (cp.stderr or "").strip()[:1200],
            "validate_stdout": (cp.stdout or "").strip()[:800],
        },
    }


def is_sample_run(run_dir: Path) -> bool:
    """Demo/example runs are allowed to warn (not block) on content-flow checks."""
    data = load_run_cfg(run_dir)
    run_id = str(data.get("run_id", "")).strip().lower()
    if not run_id:
        return False
    return run_id.startswith("demo") or run_id.startswith("example") or "sample" in run_id


def check_startup_card(run_dir: Path) -> dict[str, Any]:
    """A阶段前置门：启动确认卡必须通过 schema 与 gate 逻辑校验。"""
    report_path = run_dir / "qc" / "startup_card_report.json"
    cmd = [
        sys.executable,
        str(REPO_ROOT / "tools" / "run" / "validate_startup_card.py"),
        "--run-dir",
        str(run_dir),
        "--report",
        str(report_path),
    ]
    cp = run(cmd)
    if report_path.exists():
        report = load_json(report_path)
    else:
        report = {"passed": False, "errors": [cp.stderr.strip() or "startup card validation failed"]}

    return {
        "passed": bool(report.get("passed")),
        "report": report_path.as_posix(),
        "details": {
            "errors": report.get("errors", []),
            "missing_fields": report.get("missing_fields", []),
        },
    }


def load_content_integrity_map() -> dict[str, dict[str, str]]:
    default_map: dict[str, dict[str, Any]] = {
        "C": {
            "artifact_candidates": ["articles/article_release.md", "articles/article.md"],
            "profile": "longform",
            "report": "qc/C_integrity_report.json",
            "required": "true",
        },
        "G": {
            "artifact": "decks/speaker_script.md",
            "profile": "script",
            "report": "qc/G_integrity_report.json",
            "required": "true",
        },
    }
    if not CONTENT_INTEGRITY_MAP_PATH.exists():
        return default_map
    data = yaml.safe_load(CONTENT_INTEGRITY_MAP_PATH.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        return default_map
    stages = data.get("stages", {})
    if not isinstance(stages, dict):
        return default_map
    merged = dict(default_map)
    for stage_name, stage_cfg in stages.items():
        if not isinstance(stage_cfg, dict):
            continue
        current = dict(merged.get(stage_name, {}))
        for k, v in stage_cfg.items():
            if v is None:
                continue
            if isinstance(v, list):
                current[k] = [str(x) for x in v]
            else:
                current[k] = str(v)
        merged[stage_name] = current
    return merged


def run_content_integrity_check(run_dir: Path, stage_name: str, results: dict[str, Any]) -> None:
    mapping = load_content_integrity_map().get(stage_name.upper())
    if not mapping:
        return

    candidate_paths: list[Path] = []
    candidates = mapping.get("artifact_candidates")
    if isinstance(candidates, list) and candidates:
        candidate_paths = [run_dir / str(p) for p in candidates]
    elif mapping.get("artifact"):
        candidate_paths = [run_dir / str(mapping.get("artifact"))]
    artifact_path = next((p for p in candidate_paths if p.exists()), candidate_paths[0] if candidate_paths else run_dir)
    report_path = run_dir / mapping.get("report", f"qc/{stage_name.upper()}_integrity_report.json")
    profile = mapping.get("profile", "longform")
    required = str(mapping.get("required", "true")).lower() == "true"
    if artifact_path.exists():
        cmd = [
            sys.executable,
            str(REPO_ROOT / "tools" / "content" / "qa_content_integrity.py"),
            "--input",
            str(artifact_path),
            "--profile",
            profile,
            "--report",
            str(report_path),
        ]
        cp = run(cmd)
        report = load_json(report_path) if report_path.exists() else {"passed": False, "error": cp.stderr.strip()}
        results["checks"].append(
            {
                "name": f"qa.content_integrity.{stage_name.lower()}",
                "passed": bool(report.get("passed")),
                "report": report_path.as_posix(),
                "details": {"artifact": artifact_path.as_posix(), "profile": profile},
            }
        )
    else:
        results["checks"].append(
            {
                "name": f"qa.content_integrity.{stage_name.lower()}",
                "passed": not required,
                "report": report_path.as_posix(),
                "details": {
                    "skipped": True,
                    "required": required,
                    "reason": f"artifact not found: {artifact_path.as_posix()}",
                    "artifact_candidates": [p.as_posix() for p in candidate_paths],
                },
            }
        )


def run_speaker_content_check(run_dir: Path, stage_name: str, profile: str | None, results: dict[str, Any]) -> None:
    script_path = run_dir / "decks" / "speaker_script.md"
    report_path = run_dir / "qc" / f"{stage_name.upper()}_speaker_content_report.json"
    speaker_profile = resolve_speaker_aesthetic_profile(run_dir, profile)
    project_kw = resolve_project_keywords(run_dir)
    cmd = [
        sys.executable,
        str(REPO_ROOT / "tools" / "content" / "qa_speaker_content.py"),
        "--input",
        str(script_path),
        "--report",
        str(report_path),
        "--profile",
        speaker_profile,
        "--project-keywords",
        project_kw,
        "--run-dir",
        str(run_dir),
    ]
    cp = run(cmd)
    report = load_json(report_path) if report_path.exists() else {"passed": False, "error": cp.stderr.strip()}
    results["checks"].append(
        {
            "name": f"qa.speaker_content.{stage_name.lower()}",
            "passed": bool(report.get("passed")),
            "report": report_path.as_posix(),
            "details": {
                "artifact": script_path.as_posix(),
                "profile": speaker_profile,
                "project_keywords": project_kw or "(none)",
                "total_score": report.get("total_score"),
                "blocking_issues": report.get("blocking_issues", []),
                "warnings": report.get("warnings", []),
            },
        }
    )


def sync_article_json_binding(run_dir: Path, mapping: dict[str, Any]) -> dict[str, Any]:
    """Sync articles/article.json body_md to release-first source for C stage."""
    article_json_path = run_dir / "articles" / "article.json"
    if not article_json_path.exists():
        return {"synced": False, "skipped": True, "reason": "article.json not found"}

    candidate_paths: list[Path] = []
    candidates = mapping.get("artifact_candidates")
    if isinstance(candidates, list) and candidates:
        candidate_paths = [run_dir / str(p) for p in candidates]
    elif mapping.get("artifact"):
        candidate_paths = [run_dir / str(mapping.get("artifact"))]

    source_path = next((p for p in candidate_paths if p.exists()), None)
    if source_path is None:
        return {"synced": False, "skipped": True, "reason": "no article source found"}

    article_data = load_json(article_json_path)
    body_md = source_path.read_text(encoding="utf-8")
    article_data["body_md"] = body_md
    article_data["content_hash"] = hashlib.sha256(body_md.encode("utf-8")).hexdigest()
    article_data["body_source"] = source_path.relative_to(run_dir).as_posix()
    save_json(article_json_path, article_data)
    return {
        "synced": True,
        "article_json": article_json_path.as_posix(),
        "source": source_path.as_posix(),
    }


def gate(run_dir: Path, stage: str, profile: str | None, f_mode: str = "execute") -> dict[str, Any]:
    stage = stage.upper()
    results: dict[str, Any] = {"run_dir": str(run_dir), "stage": stage, "checks": [], "failed_profiles": []}
    run_cfg = load_run_cfg(run_dir)

    if stage in {"A", "ALL"}:
        startup_check = check_startup_card(run_dir)
        results["checks"].append(
            {
                "name": "qa.startup_card",
                "passed": bool(startup_check.get("passed")),
                "report": startup_check.get("report"),
                "details": startup_check.get("details", {}),
            }
        )
        results["checks"].append(check_llm_review_artifacts(run_dir, run_cfg, anchor_stage="A"))
        cmd = [sys.executable, str(REPO_ROOT / "tools" / "research" / "qa_research.py"), "--run-dir", str(run_dir)]
        cp = run(cmd)
        report_path = run_dir / "qc" / "A_report.json"
        report = load_json(report_path) if report_path.exists() else {"passed": False, "error": cp.stderr.strip()}
        results["checks"].append({"name": "qa.research", "passed": bool(report.get("passed")), "report": report_path.as_posix()})

    if stage in {"C", "ALL"}:
        qa_cfg = run_cfg.get("qa") if isinstance(run_cfg.get("qa"), dict) else {}
        # C 阶段硬依赖：A 阶段深度调研必须先通过
        a_report_path = run_dir / "qc" / "A_report.json"
        a_report = load_json(a_report_path) if a_report_path.exists() else {}
        c_gate_passed = bool(a_report.get("passed"))
        details = {
            "required": "A stage qa.research passed",
            "a_report_exists": a_report_path.exists(),
            "a_report": a_report_path.as_posix(),
        }
        results["checks"].append(
            {
                "name": "qa.research_dependency",
                "passed": c_gate_passed,
                "report": a_report_path.as_posix(),
                "details": details,
            }
        )

        if c_gate_passed and bool(qa_cfg.get("validate_theme_in_c")):
            theme_path = run_dir / "themes" / "theme_candidates.json"
            if not theme_path.is_file():
                results["checks"].append(
                    {
                        "name": "qa.theme_candidates_validate",
                        "passed": True,
                        "report": theme_path.as_posix(),
                        "details": {"skipped": True, "reason": "themes/theme_candidates.json not found"},
                    }
                )
            else:
                vcmd = [
                    sys.executable,
                    str(REPO_ROOT / "tools" / "run" / "validate_theme_candidates.py"),
                    "--run-dir",
                    str(run_dir),
                ]
                vcp = run(vcmd)
                results["checks"].append(
                    {
                        "name": "qa.theme_candidates_validate",
                        "passed": vcp.returncode == 0,
                        "report": theme_path.as_posix(),
                        "details": {
                            "exit_code": vcp.returncode,
                            "stderr": (vcp.stderr or "").strip()[:800],
                            "stdout": (vcp.stdout or "").strip()[:400],
                        },
                    }
                )

        if c_gate_passed:
            results["checks"].append(check_llm_review_artifacts(run_dir, run_cfg, anchor_stage="C"))

        # C 阶段：先同步 article.json 绑定，再执行完整性检查
        c_mapping = load_content_integrity_map().get("C", {})
        sync_result = sync_article_json_binding(run_dir, c_mapping)
        results["checks"].append(
            {
                "name": "qa.article_json_binding",
                "passed": bool(sync_result.get("synced") or sync_result.get("skipped")),
                "report": (run_dir / "articles" / "article.json").as_posix(),
                "details": sync_result,
            }
        )

        # C 阶段完整性检查（artifact/profile 来自配置映射）
        run_content_integrity_check(run_dir, "C", results)

    if stage in {"D", "ALL"}:
        cmd = [sys.executable, str(REPO_ROOT / "tools" / "deck" / "qa_deck.py"), "--run-dir", str(run_dir)]
        if profile:
            cmd += ["--profile", profile]
        cp = run(cmd)
        report_path = run_dir / "qc" / "D_report.json"
        report = load_json(report_path) if report_path.exists() else {"passed": False, "error": cp.stderr.strip()}
        fail_on_warnings = bool((((run_cfg.get("qa") or {}).get("deck") or {}).get("fail_on_warnings", False)))
        results["checks"].append({"name": "qa.deck", "passed": bool(report.get("passed")), "report": report_path.as_posix()})
        if fail_on_warnings and report.get("warnings"):
            results["checks"][-1]["passed"] = False
            results["checks"][-1]["details"] = {
                "reason": "qa.deck.fail_on_warnings enabled",
                "warning_count": len(report.get("warnings") or []),
            }

    if stage in {"E", "ALL"}:
        cmd = [sys.executable, str(REPO_ROOT / "tools" / "storyboard" / "qa_storyboard.py"), "--run-dir", str(run_dir)]
        if profile:
            cmd += ["--profile", profile]
        cp = run(cmd)
        report_path = run_dir / "qc" / "E_report.json"
        report = load_json(report_path) if report_path.exists() else {"passed": False, "error": cp.stderr.strip()}
        results["checks"].append({"name": "qa.storyboard", "passed": bool(report.get("passed")), "report": report_path.as_posix()})

        from tools.qa.check_content_flow import check_three_layer_logic, generate_report

        issues = check_three_layer_logic(run_dir)
        sample_run = is_sample_run(run_dir)
        qa_cfg = run_cfg.get("qa") if isinstance(run_cfg.get("qa"), dict) else {}
        cf_gate = str(qa_cfg.get("content_flow_gate", "block") or "block").strip().lower()
        content_flow_warn_only = bool(sample_run or cf_gate == "warn")
        if issues:
            results["checks"].append({
                "name": "qa.content_flow",
                "passed": content_flow_warn_only,
                "report": generate_report(issues),
                "details": {
                    "mode": "warn" if content_flow_warn_only else "block",
                    "issue_count": len(issues),
                    "sample_run": sample_run,
                    "content_flow_gate": cf_gate,
                },
            })
        else:
            results["checks"].append({
                "name": "qa.content_flow",
                "passed": True,
                "report": "三层内容逻辑关系正确",
            })
        run_speaker_content_check(run_dir, "E", profile, results)

    if stage in {"F", "ALL"}:
        from tools.qc.check_narration_foundation import check_narration_foundation

        nf = check_narration_foundation(run_dir)
        results["checks"].append(
            {
                "name": "qa.narration_foundation",
                "passed": bool(nf.get("passed")),
                "report": (run_dir / "qc" / "F_narration_foundation_report.json").as_posix(),
                "details": {k: nf.get(k) for k in ("blockers", "warnings", "details", "skipped", "reason") if k in nf},
            }
        )

        nf_ok = bool(nf.get("passed"))
        render_ok = True
        render_details: dict[str, Any] = {"mode": f_mode}
        if nf_ok and f_mode == "execute":
            render_cmd = [sys.executable, str(REPO_ROOT / "tools" / "video" / "render.py"), "--run-dir", str(run_dir)]
            render_cp = run(render_cmd)
            render_ok = render_cp.returncode == 0
            if render_cp.stdout.strip():
                try:
                    render_details = {**render_details, **json.loads(render_cp.stdout)}
                except Exception:
                    render_details["stdout"] = render_cp.stdout.strip()[:800]
            if render_cp.stderr.strip():
                render_details["stderr"] = render_cp.stderr.strip()[:800]
        else:
            if not nf_ok:
                render_ok = False
                render_details["skipped"] = True
                render_details["reason"] = "qa.narration_foundation failed; fix sync then retry F"
            else:
                render_details["skipped"] = True

        results["checks"].append(
            {
                "name": "qa.video_render_dispatch",
                "passed": render_ok,
                "report": str(REPO_ROOT / "tools" / "video" / "render.py"),
                "details": render_details,
            }
        )

        report_path = run_dir / "qc" / "F_report.json"
        if nf_ok:
            cmd = [sys.executable, str(REPO_ROOT / "tools" / "video" / "qa_video.py"), "--run-dir", str(run_dir)]
            if profile:
                cmd += ["--profile", profile]
            cp = run(cmd)
            report = load_json(report_path) if report_path.exists() else {"passed": False, "error": cp.stderr.strip()}
            f_ok = bool(report.get("passed_all", report.get("passed", False)))
            video_check: dict[str, Any] = {
                "name": "qa.video",
                "passed": f_ok,
                "report": report_path.as_posix(),
                "details": {
                    "publishable": report.get("publishable"),
                    "delivery_risk_level": report.get("delivery_risk_level"),
                    "primary_issue": report.get("primary_issue"),
                },
            }
            fail_on_unpublishable = bool((((run_cfg.get("qa") or {}).get("video") or {}).get("fail_on_unpublishable", False)))
            if fail_on_unpublishable and report.get("publishable") is False:
                video_check["passed"] = False
                video_check["details"]["reason"] = "qa.video.fail_on_unpublishable enabled"
            results["checks"].append(video_check)
            results["failed_profiles"] = list(report.get("failed_profiles") or [])
        else:
            results["checks"].append(
                {
                    "name": "qa.video",
                    "passed": False,
                    "report": report_path.as_posix(),
                    "details": {
                        "skipped": True,
                        "reason": "prerequisite qa.narration_foundation failed; qa_video not re-run",
                    },
                }
            )
            results["failed_profiles"] = []

    # G 阶段：演讲者脚本格式检查（新增）
    if stage in {"G", "ALL"}:
        script_check = check_speaker_script_format(run_dir)
        results["checks"].append(script_check)
        run_content_integrity_check(run_dir, "G", results)
        run_speaker_content_check(run_dir, "G", profile, results)
        run_slide_semantic_gate(run_dir, results)

    # H 阶段：字幕与视频清单对齐的最小门禁
    if stage in {"H", "ALL"}:
        results["checks"].append(check_subtitle_alignment_artifacts(run_dir))

    results["passed"] = all(c["passed"] for c in results["checks"]) if results["checks"] else False
    return results


def check_speaker_script_format(run_dir: Path) -> dict[str, Any]:
    """G 阶段：检查演讲者脚本格式是否可被 TTS 解析"""
    script_path = run_dir / "decks" / "speaker_script.md"
    check_result = {
        "name": "qa.speaker_script",
        "passed": False,
        "report": str(script_path)
    }
    
    # 检查 1: 文件存在
    if not script_path.exists():
        check_result["error"] = "speaker_script.md 不存在"
        check_result["suggestion"] = "见 skills/deck.render/SKILL.md 的模板"
        return check_result
    
    # 检查 2: 格式可被 TTS 解析
    try:
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from tools.tts.batch_generate import parse_speaker_script

        narration_map = parse_speaker_script(script_path, quiet=True)
    except Exception as exc:
        check_result["error"] = f"speaker_script 解析异常: {exc}"
        check_result["suggestion"] = "请使用标准模板：## S01: 标题（时长秒）+ **口播正文**"
        return check_result
    
    if len(narration_map) == 0:
        check_result["error"] = "格式错误，无法解析口播稿"
        check_result["suggestion"] = (
            "期望格式：## S01: 标题（时长秒）\\n"
            "          **口播正文**\\n"
            "          口播内容...\\n"
            "示例：runs/demo_run/decks/speaker_script.md"
        )
        return check_result
    
    # 检查 3: 口播段数合理（至少 3 段）
    if len(narration_map) < 3:
        check_result["error"] = f"口播段数过少（{len(narration_map)}段，应≥3 段）"
        check_result["suggestion"] = "检查是否遗漏了多个页面的口播内容"
        return check_result
    
    check_result["passed"] = True
    check_result["details"] = {
        "total_scenes": len(narration_map),
        "format": "standard"
    }
    return check_result


def check_subtitle_alignment_artifacts(run_dir: Path) -> dict[str, Any]:
    """H 阶段最小门禁：字幕与视频清单产物存在且可读取。"""
    report_path = run_dir / "qc" / "H_report.json"
    video_manifest = run_dir / "video" / "video_manifest.json"
    captions = run_dir / "video" / "captions.srt"
    blockers: list[str] = []
    if not video_manifest.exists():
        blockers.append("missing video/video_manifest.json")
    if not captions.exists():
        blockers.append("missing video/captions.srt")

    passed = len(blockers) == 0
    report = {
        "stage": "H",
        "passed": passed,
        "blockers": blockers,
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    save_json(report_path, report)
    return {
        "name": "qa.subtitle_alignment",
        "passed": passed,
        "report": report_path.as_posix(),
        "details": {"video_manifest": video_manifest.as_posix(), "captions": captions.as_posix()},
    }


def _prior_tick_id(st: dict[str, Any]) -> int:
    prev = st.get("last_tick_result")
    if isinstance(prev, dict):
        try:
            return int(prev.get("tick_id", 0) or 0)
        except (TypeError, ValueError):
            return 0
    return 0


def update_state_with_gate_result(run_dir: Path, result: dict[str, Any]) -> None:
    state_path = run_dir / "state.json"
    if not state_path.exists():
        return

    st = load_json(state_path)
    expected_version = int(st.get("state_version", 0) or 0)
    checks = result.get("checks", [])
    failed = [c for c in checks if not c.get("passed")]
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    st.setdefault("pending_tasks", [])
    st.setdefault("errors", [])

    stage_name = str(result.get("stage", "")).upper()
    if result.get("passed"):
        # clear old qa_gate blockers to avoid stale state
        st["errors"] = [e for e in st["errors"] if "qa_gate" not in str(e)]
        st["pending_tasks"] = [t for t in st["pending_tasks"] if "qa_gate" not in str(t)]
        if stage_name in {"G", "ALL"}:
            sem_chk = next((c for c in checks if c.get("name") == "qa.slide_semantic" and c.get("passed")), None)
            if sem_chk:
                st.setdefault("G_semantic", {})
                st["G_semantic"]["slide_semantic_last_ok_at"] = now
                rp = run_dir / "qc" / "slide_semantic_qa_report.json"
                if rp.exists():
                    st["G_semantic"]["slide_semantic_qa_report"] = "qc/slide_semantic_qa_report.json"
                man = run_dir / "qc" / "slide_llm_input_manifest.json"
                if man.exists():
                    st["G_semantic"]["slide_llm_manifest_sha256"] = sha256_file(man)
        if stage_name in STAGE_SPEC:
            completed = set(st.get("completed", []))
            completed.add(stage_name)
            st["completed"] = sorted(completed)
            current = str(st.get("current_stage", "")).upper()
            st["current_stage"] = stage_name if stage_rank(stage_name) >= stage_rank(current) else current
        status = "done"
        message = f"qa_gate passed for stage={result.get('stage')}"
    else:
        failed_names = [c.get("name", "unknown") for c in failed]
        # prevent false completion for failed stage(s)
        completed = set(st.get("completed", []))
        for n in failed_names:
            mapped_stage = CHECK_FAILURE_STAGE.get(n)
            if mapped_stage and mapped_stage in completed:
                completed.remove(mapped_stage)
        st["completed"] = sorted(completed)
        if failed_names:
            target_stages = [CHECK_FAILURE_STAGE[n] for n in failed_names if n in CHECK_FAILURE_STAGE]
            if target_stages:
                st["current_stage"] = min(target_stages, key=stage_rank)
        err_msg = f"qa_gate failed: {', '.join(failed_names)}"
        if err_msg not in st["errors"]:
            st["errors"].append(err_msg)
        if "qa_gate: resolve blocking QA issues" not in st["pending_tasks"]:
            st["pending_tasks"].append("qa_gate: resolve blocking QA issues")
        status = "blocked"
        message = err_msg

    st["last_tick_result"] = {
        "tick_id": _prior_tick_id(st) + 1,
        "action": "qa_gate",
        "status": status,
        "message": message,
        "timestamp": now,
    }
    st["last_tick_at"] = now
    if not save_state_if_version_matches(state_path, expected_version, st):
        # optimistic concurrency: if state changed externally, skip overwrite.
        return


def stage_artifact_relpaths(stage: str) -> list[str]:
    stage = stage.upper()
    return list((STAGE_SPEC.get(stage) or {}).get("artifacts", []))


def manifest_key_for(stage: str, rel: str) -> str:
    stage = stage.upper()
    rel = rel.replace("\\", "/")
    explicit = (STAGE_SPEC.get(stage) or {}).get("manifest_keys", {})
    if isinstance(explicit, dict) and rel in explicit:
        return str(explicit[rel])
    return f"{stage}.{Path(rel).name}"


def update_manifest_with_gate_result(run_dir: Path, result: dict[str, Any]) -> None:
    if not result.get("passed"):
        return
    stage = str(result.get("stage", "")).upper()
    if stage not in STAGE_SPEC:
        return

    manifest_path = run_dir / "manifest.json"
    now = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    if manifest_path.exists():
        manifest = load_json(manifest_path)
    else:
        manifest = {"run_id": run_dir.name, "generated_at": now, "files": {}, "last_successful_hashes": {}}

    files = manifest.setdefault("files", {})
    for rel in stage_artifact_relpaths(stage):
        p = run_dir / rel
        if not p.exists():
            continue
        key = manifest_key_for(stage, rel)
        manifest_path_str = f"runs/{run_dir.name}/{rel}"
        # de-duplicate legacy keys pointing to same file path
        for k in list(files.keys()):
            if k != key and isinstance(files[k], dict) and files[k].get("path") == manifest_path_str:
                files.pop(k, None)
        files[key] = {
            "path": manifest_path_str,
            "sha256": sha256_file(p),
            "updated_at": now,
        }

    lsh = manifest.setdefault("last_successful_hashes", {})
    article = run_dir / "articles" / "article_release.md"
    slides = run_dir / "decks" / "slides.json"
    if article.exists():
        lsh["article_hash"] = sha256_file(article)
    if slides.exists():
        lsh["deck_hash"] = sha256_file(slides)
    lsh.setdefault("render_signature", "")
    manifest["generated_at"] = now
    save_json(manifest_path, manifest)


def update_startup_card_stage(run_dir: Path, result: dict[str, Any]) -> None:
    if not result.get("passed"):
        return
    stage = str(result.get("stage", "")).upper()
    if stage not in STAGE_SPEC:
        return
    card_path = run_dir / "启动确认卡.md"
    if not card_path.exists():
        return
    current_stage = stage
    for line in card_path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("当前阶段:"):
            current_stage = line.split(":", 1)[1].strip().upper()
            break
    effective_stage = stage if stage_rank(stage) >= stage_rank(current_stage) else current_stage

    next_token = str((STAGE_SPEC.get(effective_stage) or {}).get("next_token", "继续"))
    lines = card_path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("当前阶段:"):
            out.append(f"当前阶段: {effective_stage}")
        elif stripped.startswith("下一阶段触发口令:"):
            out.append(f"下一阶段触发口令: {next_token}")
        elif stripped.startswith("本次推进口令:"):
            out.append(f"本次推进口令: 进入 {effective_stage} 阶段")
        else:
            out.append(line)
    card_path.write_text("\n".join(out) + "\n", encoding="utf-8")


def update_async_comms_for_a_gate(run_dir: Path, result: dict[str, Any]) -> None:
    """A 阶段通过后，将状态回写 run 级异步沟通，形成显式审计痕迹。"""
    if str(result.get("stage", "")).upper() != "A" or not result.get("passed"):
        return
    async_path = run_dir / "异步沟通.md"
    if not async_path.exists():
        return
    marker = "A_GATE_PASSED"
    ts = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    line = f"- {marker}: qa.research 已通过（{ts}），允许进入 C 阶段。"
    content = async_path.read_text(encoding="utf-8")
    if marker in content:
        return
    if "## 执行侧备注" in content:
        content = content.replace("## 执行侧备注", f"{line}\n\n## 执行侧备注", 1)
    else:
        content = content.rstrip() + "\n\n" + line + "\n"
    async_path.write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run QA gate checks by stage")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--run-dir", default=None)
    parser.add_argument("--stage", choices=["A", "C", "D", "E", "F", "G", "H", "ALL"], default="ALL")
    parser.add_argument("--profile", choices=["minimal", "standard", "strict"], default=None)
    parser.add_argument("--f-mode", choices=["execute", "validate"], default="execute")
    args = parser.parse_args()

    if args.run_dir:
        run_dir = Path(args.run_dir).resolve()
    elif args.run_id:
        run_dir = (REPO_ROOT / "runs" / args.run_id).resolve()
    else:
        raise SystemExit("Provide --run-id or --run-dir")

    result = gate(run_dir, args.stage, args.profile, f_mode=args.f_mode)
    update_state_with_gate_result(run_dir, result)
    update_manifest_with_gate_result(run_dir, result)
    update_startup_card_stage(run_dir, result)
    update_async_comms_for_a_gate(run_dir, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())

