#!/usr/bin/env python3
"""F 前真源检查：口播稿 parse 结果 ↔ storyboard.voiceover ↔ captions.srt 条数。

口播稿为正文唯一源（与 sync_from_speaker_script 契约一致）。失败时提示先执行
``sync_from_speaker_script.py`` 再 TTS/渲染，避免念稿与烧录字幕分叉。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _slide_ref_to_num(slide_ref: Any) -> int | None:
    if slide_ref is None:
        return None
    m = re.search(r"(\d+)$", str(slide_ref).strip(), flags=re.IGNORECASE)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def _norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def _parse_srt_cue_count(srt_path: Path) -> int:
    if not srt_path.is_file():
        return 0
    raw = srt_path.read_text(encoding="utf-8").strip()
    if not raw:
        return 0
    blocks = re.split(r"\n\s*\n", raw)
    n = 0
    for b in blocks:
        lines = [ln.strip() for ln in b.splitlines() if ln.strip()]
        if not lines:
            continue
        if any("-->" in ln for ln in lines):
            n += 1
    return n


def _load_run_cfg(run_dir: Path) -> dict[str, Any]:
    p = run_dir / "run.yaml"
    if not p.is_file():
        return {}
    try:
        import yaml

        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _is_sample_run(run_dir: Path) -> bool:
    data = _load_run_cfg(run_dir)
    run_id = str(data.get("run_id", "")).strip().lower()
    if not run_id:
        return False
    return run_id.startswith("demo") or run_id.startswith("example") or "sample" in run_id


def check_narration_foundation(run_dir: Path, *, sample_run: bool | None = None) -> dict[str, Any]:
    run_dir = run_dir.resolve()
    report_path = run_dir / "qc" / "F_narration_foundation_report.json"
    blockers: list[str] = []
    warnings: list[str] = []
    details: dict[str, Any] = {}

    run_cfg = _load_run_cfg(run_dir)
    if sample_run is None:
        sample_run = _is_sample_run(run_dir)

    qa_cfg = run_cfg.get("qa") or {}
    qa_cfg = qa_cfg if isinstance(qa_cfg, dict) else {}
    if qa_cfg.get("narration_foundation_check") is False:
        out = {
            "passed": True,
            "skipped": True,
            "reason": "qa.narration_foundation_check=false",
            "blockers": [],
            "warnings": [],
            "details": {},
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return out

    script_path = run_dir / "decks" / "speaker_script.md"
    if not script_path.is_file():
        alt = run_dir / "decks" / "speaker_script_v2.md"
        if alt.is_file():
            script_path = alt
    sb_path = run_dir / "storyboards" / "storyboard.json"
    cap_path = run_dir / "video" / "captions.srt"

    if not sb_path.is_file():
        blockers.append("missing storyboards/storyboard.json")
        out = {
            "passed": False,
            "blockers": blockers,
            "warnings": warnings,
            "details": details,
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return out

    try:
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
    except Exception as exc:
        blockers.append(f"storyboard.json invalid: {exc}")
        out = {"passed": False, "blockers": blockers, "warnings": warnings, "details": details}
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return out

    scenes = sb.get("scenes") or []
    if not isinstance(scenes, list) or not scenes:
        warnings.append("storyboard.scenes empty; narration sync N/A")
        out = {"passed": True, "blockers": blockers, "warnings": warnings, "details": {"scene_count": 0}}
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return out

    if not script_path.is_file():
        warnings.append(f"missing {script_path.relative_to(run_dir)}; skip voiceover vs script compare")
        narration_map: dict[int, str] = {}
    else:
        from tools.tts.batch_generate import parse_speaker_script

        narration_map = parse_speaker_script(script_path, quiet=True)
        if not narration_map:
            blockers.append("parse_speaker_script returned empty; fix decks/speaker_script.md format")

    mismatches: list[dict[str, Any]] = []
    missing_slide: list[str] = []
    if narration_map and scenes:
        for sc in scenes:
            if not isinstance(sc, dict):
                continue
            sid = str(sc.get("scene_id", ""))
            ref = sc.get("slide_ref")
            n = _slide_ref_to_num(ref)
            if n is None:
                missing_slide.append(sid)
                continue
            expected = _norm_text(str(narration_map.get(n, "")))
            actual = _norm_text(str(sc.get("voiceover", "")))
            if not expected:
                mismatches.append(
                    {"scene_id": sid, "slide_num": n, "kind": "script_missing_slide", "expected": "", "actual": actual[:120]}
                )
            elif expected != actual:
                mismatches.append(
                    {
                        "scene_id": sid,
                        "slide_num": n,
                        "kind": "voiceover_ne_script",
                        "expected": expected[:200],
                        "actual": actual[:200],
                    }
                )

    scene_nums = []
    for sc in scenes:
        if isinstance(sc, dict):
            n = _slide_ref_to_num(sc.get("slide_ref"))
            if n is not None:
                scene_nums.append(n)
    script_only = set(narration_map.keys()) - set(scene_nums)
    if script_only:
        warnings.append(f"narration slides not in storyboard: {sorted(script_only)}")

    if missing_slide:
        blockers.append(f"slide_ref without trailing number: {', '.join(missing_slide[:8])}")

    if mismatches:
        msg = f"{len(mismatches)} scene(s) voiceover != parse_speaker_script body; run sync_from_speaker_script.py"
        if sample_run:
            warnings.append(msg)
        else:
            blockers.append(msg)
    details["mismatch_count"] = len(mismatches)
    details["mismatches_preview"] = mismatches[:6]
    details["scene_count"] = len(scenes)
    details["speaker_segments"] = len(narration_map)
    details["sample_run"] = sample_run

    cues = _parse_srt_cue_count(cap_path)
    details["caption_cues"] = cues
    if not cap_path.is_file():
        blockers.append("missing video/captions.srt; run sync_from_speaker_script after audio+durations")
    elif cues != len(scenes):
        w = f"captions.srt cues={cues} != scenes={len(scenes)}; regenerate captions via sync_from_speaker_script"
        if sample_run:
            warnings.append(w)
        else:
            blockers.append(w)

    passed = len(blockers) == 0
    out = {
        "passed": passed,
        "blockers": blockers,
        "warnings": warnings,
        "details": details,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Check speaker_script ↔ storyboard ↔ captions.srt")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--strict", action="store_true", help="Treat sample runs as blocking on mismatch")
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    sample = not args.strict and _is_sample_run(run_dir)
    if args.strict:
        sample = False
    result = check_narration_foundation(run_dir, sample_run=sample)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
