#!/usr/bin/env python3
"""Create standard run subdirectories so later stages never fail on missing paths.

Convention (see skills/deck.slides, video.script, orchestrator):
- After copying a new run skeleton, run once:
    python tools/run/ensure_run_layout.py --run-dir runs/<run_id>
- Data-report runs: same command; if ``run.yaml`` sets
  ``product_run_profile: data_report_interpretation`` (or you pass ``--data-report``),
  a minimal ``assets/data_report/asset_manifest.json`` is created when missing (empty ``slides``),
  plus ``assets/data_report/charts/.gitkeep``.
- Stage D/E automation should also mkdir parents before writing files.

Does not write storyboard.json or slides.json — only directories (+ optional qc / data_report manifest seed).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]


def _ensure_run_yaml(run_dir: Path) -> Path | None:
    """Create run-level overrides so key video behavior is explicit per run."""
    target = run_dir / "run.yaml"
    if target.exists():
        return None
    content = (
        f'run_id: "{run_dir.name}"\n'
        "video:\n"
        '  renderer: "hyperframes"\n'
        '  asset_provider: "hyperframes_html_only"\n'
        "  allow_silent_audio_fallback: false\n"
        "qa:\n"
        "  video:\n"
        "    fail_on_unpublishable: true\n"
        "    enforce_non_silent_audio: true\n"
        "    min_mean_volume_db: -45\n"
    )
    target.write_text(content, encoding="utf-8")
    return target


def _ensure_run_async_comms(run_dir: Path) -> Path | None:
    """Create run-level async communications file if missing."""
    target = run_dir / "异步沟通.md"
    if target.exists():
        return None

    run_id = run_dir.name
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    content = (
        "# 异步沟通（run 级）\n\n"
        f"> run_id: `{run_id}`  \n"
        "> 继承全局规范：`docs/异步沟通.md`  \n"
        "> 本文件用于记录本 run 的局部红灯/黄灯与人类指示。\n\n"
        "---\n\n"
        "## 当前绑定\n\n"
        "| 字段 | 值 |\n"
        "| --- | --- |\n"
        f"| 关联 run_id | {run_id} |\n"
        f"| 最后由执行侧读取时间 | {now} |\n\n"
        "---\n\n"
        "## 红灯待决（须你决策后方可继续）\n\n"
        "| ID | 类型（费用/架构/范围） | 事项摘要 | 影响阶段 | 提出时间 | 状态 | 回复后动作 |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n"
        "| — | — | 当前无 run 级红灯事项 | — | — | 已清空 | 继续执行 |\n\n"
        "---\n\n"
        "## 黄灯执行记录（执行侧择优，可追溯）\n\n"
        "| ID | 事项摘要 | 备选简述 | 选定方案 | 简要理由 | 时间 |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        "| — | — | — | — | — | — |\n\n"
        "---\n\n"
        "## 人类指示与修改记录\n\n"
        "- （空）\n\n"
        "---\n\n"
        "## 执行侧备注\n\n"
        "- （空）\n"
    )
    target.write_text(content, encoding="utf-8")
    return target


def _run_yaml_is_data_report_interpretation(run_dir: Path) -> bool:
    p = run_dir / "run.yaml"
    if not p.is_file():
        return False
    raw = p.read_text(encoding="utf-8", errors="ignore")
    if yaml is not None:
        try:
            cfg = yaml.safe_load(raw) or {}
            if isinstance(cfg, dict):
                if str(cfg.get("product_run_profile") or "").strip().lower() == "data_report_interpretation":
                    return True
        except Exception:
            pass
    low = raw.lower()
    return "product_run_profile" in low and "data_report_interpretation" in low


def _ensure_data_report_manifest(run_dir: Path, *, seed: bool) -> Path | None:
    """When ``seed`` is true and manifest is absent, write a minimal asset_manifest + charts/.gitkeep."""
    if not seed:
        return None
    dm = run_dir / "assets" / "data_report" / "asset_manifest.json"
    if dm.exists():
        return None
    dm.parent.mkdir(parents=True, exist_ok=True)
    charts = run_dir / "assets" / "data_report" / "charts"
    charts.mkdir(parents=True, exist_ok=True)
    gk = charts / ".gitkeep"
    if not gk.exists():
        gk.write_text("", encoding="utf-8")
    payload = {
        "run_id": run_dir.name,
        "source_digest": "",
        "slides": [],
    }
    dm.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dm


def ensure_layout(
    run_dir: Path, *, create_qc: bool, data_report: bool = False
) -> tuple[list[Path], Path | None, Path | None, Path | None]:
    rels = [
        "storyboards",
        "decks",
        "articles",
        "themes",
        "inputs",
        "raw/sources",
        "raw/notes",
        "logs",
        "assets/images",
        "assets/data_report/charts",
        "video",
        "video/audio",
    ]
    if create_qc:
        rels.append("qc")
    created: list[Path] = []
    for rel in rels:
        d = run_dir / rel
        if not d.is_dir():
            d.mkdir(parents=True, exist_ok=True)
            created.append(d)
    async_file = _ensure_run_async_comms(run_dir)
    run_yaml = _ensure_run_yaml(run_dir)
    seed_dr = bool(data_report or _run_yaml_is_data_report_interpretation(run_dir))
    dr_manifest = _ensure_data_report_manifest(run_dir, seed=seed_dr)
    return created, async_file, run_yaml, dr_manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Ensure standard runs/<id>/ subdirectories exist")
    ap.add_argument("--run-dir", required=True, help="Path to runs/<run_id>")
    ap.add_argument("--qc", action="store_true", help="Also create qc/")
    ap.add_argument(
        "--data-report",
        action="store_true",
        help="Seed assets/data_report/asset_manifest.json (empty slides) if missing; "
        "also implied when run.yaml has product_run_profile: data_report_interpretation",
    )
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    if not run_dir.is_dir():
        print(f"run-dir is not a directory: {run_dir}", file=sys.stderr)
        return 2
    made, async_file, run_yaml, dr_manifest = ensure_layout(
        run_dir, create_qc=args.qc, data_report=args.data_report
    )
    print(f"run_dir={run_dir}")
    if made:
        print("created:")
        for p in made:
            print(f"  {p}")
    else:
        print("all expected directories already present")
    if async_file:
        print(f"  {async_file}")
    if run_yaml:
        print(f"  {run_yaml}")
    if dr_manifest:
        print(f"  {dr_manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
