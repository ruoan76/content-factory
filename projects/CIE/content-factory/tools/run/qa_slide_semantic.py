#!/usr/bin/env python3
"""
校验 G-semantic 逐页轻语义 JSON（``qc/slide_semantic/S*.json``）。

- 默认：任一页 ``interpret_lite.numbers_grounding_ok == false`` → 报告失败并 exit 1。
- ``--strict-manifest``：要求 ``slide_llm_input_manifest.json`` 中列出的每页均有对应 Sxx.json。
- ``--bundle``：额外写出 ``qc/slide_semantic/bundle.json``（按 slide_id 排序合并）。
- ``--fail-on-degraded``：任一页 ``flags.degraded == true`` 则判失败（与 ``--continue-on-error`` 产出的降级页对齐）。
- ``--require-main-claim``：要求 ``interpret_lite.main_claim_preview`` 为非空白字符串。

不替代 ``qa_gate --stage G``；供 CI 或人工在合入 ``decks/speaker_script.md`` 前抽检。

用法::

    python tools/run/qa_slide_semantic.py --run-dir runs/<run_id>
    python tools/run/qa_slide_semantic.py --run-dir runs/<run_id> --strict-manifest --bundle
    python tools/run/qa_slide_semantic.py --run-dir runs/<run_id> --fail-on-degraded --require-main-claim
    python tools/run/qa_slide_semantic.py --run-dir runs/<run_id> --warn-only  # 失败仍 exit 0
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
_SLIDE_JSON = re.compile(r"^S\d{2}\.json$")


def _load_slide_semantic_dir(run_dir: Path) -> dict[str, dict[str, Any]]:
    d = run_dir / "qc" / "slide_semantic"
    if not d.is_dir():
        return {}
    out: dict[str, dict[str, Any]] = {}
    for p in sorted(d.iterdir()):
        if not p.is_file() or not _SLIDE_JSON.match(p.name):
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if not isinstance(data, dict):
            continue
        sid = str(data.get("slide_id") or p.stem)
        out[sid] = data
    return out


def _manifest_slide_ids(manifest_path: Path) -> list[str]:
    with manifest_path.open(encoding="utf-8") as f:
        m = json.load(f)
    slides = m.get("slides")
    if not isinstance(slides, list):
        return []
    ids: list[str] = []
    for s in slides:
        if isinstance(s, dict) and isinstance(s.get("slide_id"), str):
            ids.append(str(s["slide_id"]))
    return ids


def _slide_sort_key(sid: str) -> tuple[int, str]:
    if re.match(r"^S\d{2}$", sid):
        return (int(sid[1:]), sid)
    return (9999, sid)


def run_qa(
    run_dir: Path,
    *,
    manifest_path: Path | None,
    strict_manifest: bool,
    write_bundle: bool,
    warn_only: bool,
    fail_on_degraded: bool = False,
    require_main_claim: bool = False,
) -> tuple[bool, dict[str, Any]]:
    run_dir = run_dir.resolve()
    by_sid = _load_slide_semantic_dir(run_dir)
    grounding_fail: list[str] = []
    missing_schema: list[str] = []
    degraded_slides: list[str] = []
    empty_main_claim: list[str] = []

    for sid, data in sorted(by_sid.items(), key=lambda x: _slide_sort_key(x[0])):
        il = data.get("interpret_lite")
        if not isinstance(il, dict):
            missing_schema.append(sid)
            continue
        if il.get("numbers_grounding_ok") is False:
            grounding_fail.append(sid)
        if require_main_claim:
            prev = il.get("main_claim_preview")
            if not (isinstance(prev, str) and prev.strip()):
                empty_main_claim.append(sid)
        flags = data.get("flags")
        if isinstance(flags, dict) and flags.get("degraded") is True:
            degraded_slides.append(sid)

    missing_json: list[str] = []
    if strict_manifest and manifest_path and manifest_path.is_file():
        for sid in _manifest_slide_ids(manifest_path):
            if sid not in by_sid:
                missing_json.append(sid)

    degraded_blocks = bool(fail_on_degraded and degraded_slides)
    passed = (
        not grounding_fail
        and not missing_schema
        and not missing_json
        and not degraded_blocks
        and not empty_main_claim
    )
    report: dict[str, Any] = {
        "passed": passed,
        "run_id": run_dir.name,
        "slides_checked": len(by_sid),
        "fail_on_degraded": fail_on_degraded,
        "require_main_claim": require_main_claim,
        "numbers_grounding_failures": grounding_fail,
        "missing_interpret_lite": missing_schema,
        "missing_json_vs_manifest": missing_json,
        "degraded_slides": degraded_slides,
        "degraded_blocks_gate": degraded_blocks,
        "empty_main_claim_slides": empty_main_claim,
    }
    if write_bundle and by_sid:
        bundle = {
            "schema_version": "1.0",
            "run_id": run_dir.name,
            "slides": [by_sid[sid] for sid in sorted(by_sid.keys(), key=_slide_sort_key)],
        }
        bpath = run_dir / "qc" / "slide_semantic" / "bundle.json"
        bpath.parent.mkdir(parents=True, exist_ok=True)
        bpath.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        report["bundle_path"] = str(bpath.relative_to(run_dir)).replace("\\", "/")

    eff_passed = passed or warn_only
    report["warn_only"] = warn_only
    report["effective_pass_for_exit"] = eff_passed

    rpath = run_dir / "qc" / "slide_semantic_qa_report.json"
    rpath.parent.mkdir(parents=True, exist_ok=True)
    rpath.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return eff_passed, report


def main() -> int:
    ap = argparse.ArgumentParser(description="校验 qc/slide_semantic/S*.json")
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="默认 {run-dir}/qc/slide_llm_input_manifest.json（与 --strict-manifest 同用）",
    )
    ap.add_argument(
        "--strict-manifest",
        action="store_true",
        help="manifest 中列出的 slide_id 均须有对应 JSON",
    )
    ap.add_argument(
        "--bundle",
        action="store_true",
        help="写出 qc/slide_semantic/bundle.json",
    )
    ap.add_argument(
        "--warn-only",
        action="store_true",
        help="仍写报告，但 exit 0（仅告警）",
    )
    ap.add_argument(
        "--fail-on-degraded",
        action="store_true",
        help="flags.degraded 为 true 的页视为失败",
    )
    ap.add_argument(
        "--require-main-claim",
        action="store_true",
        help="interpret_lite.main_claim_preview 须非空白",
    )
    args = ap.parse_args()
    run_dir = args.run_dir.resolve()
    if not run_dir.is_dir():
        print(f"ERROR: 不是目录: {run_dir}", file=sys.stderr)
        return 2

    mpath = args.manifest or (run_dir / "qc" / "slide_llm_input_manifest.json")
    if args.strict_manifest and not mpath.is_file():
        print(f"ERROR: --strict-manifest 需要 manifest 文件: {mpath}", file=sys.stderr)
        return 2

    by_sid = _load_slide_semantic_dir(run_dir)
    if not by_sid:
        print(f"ERROR: 未找到 {run_dir / 'qc' / 'slide_semantic' / 'S*.json'}", file=sys.stderr)
        return 2

    ok, rep = run_qa(
        run_dir,
        manifest_path=mpath if args.strict_manifest else None,
        strict_manifest=bool(args.strict_manifest),
        write_bundle=bool(args.bundle),
        warn_only=bool(args.warn_only),
        fail_on_degraded=bool(args.fail_on_degraded),
        require_main_claim=bool(args.require_main_claim),
    )
    rpath = run_dir / "qc" / "slide_semantic_qa_report.json"
    print(f"Wrote {rpath}")
    if not rep.get("passed"):
        print(
            "slide_semantic QA 未通过："
            f" grounding={rep.get('numbers_grounding_failures')}, "
            f" missing_interpret_lite={rep.get('missing_interpret_lite')}, "
            f" missing_json={rep.get('missing_json_vs_manifest')}, "
            f" degraded={rep.get('degraded_slides')}, "
            f" empty_main_claim={rep.get('empty_main_claim_slides')}",
            file=sys.stderr,
        )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
