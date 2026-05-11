#!/usr/bin/env python3
"""Read-only: compare state.json F-stage artifact vs video/video_manifest.json (outputs.pc).

Catches stale duration/file_size after HyperFrames or manual edits when state was not resynced.
Code path: tools/video/render.py::_sync_f_video_artifact_from_manifest should keep these aligned;
this script is for spot-checks and post-mortems.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _f_video_artifact(state: dict) -> dict | None:
    art = state.get("artifacts")
    if not isinstance(art, dict):
        return None
    fv = art.get("F_video")
    if isinstance(fv, dict) and fv.get("final_output_mp4"):
        return fv
    f_slot = art.get("F")
    if isinstance(f_slot, dict) and f_slot.get("final_output_mp4"):
        return f_slot
    return None


def verify(run_dir: Path) -> tuple[bool, list[str]]:
    issues: list[str] = []
    state = _load_json(run_dir / "state.json")
    fv = _f_video_artifact(state)
    manifest = _load_json(run_dir / "video" / "video_manifest.json")
    pc = (manifest.get("outputs") or {}).get("pc") if manifest else None
    if not isinstance(pc, dict) or not pc.get("path"):
        issues.append("missing or empty video_manifest.json outputs.pc")
        return False, issues
    if fv is None:
        issues.append("state.json has no artifacts.F_video (or artifacts.F with video fields)")
        return False, issues

    m_path = str(pc.get("path", "")).strip()
    s_path = str(fv.get("final_output_mp4", "")).strip()
    if m_path and s_path and m_path != s_path:
        issues.append(f"path mismatch: manifest={m_path!r} state={s_path!r}")

    m_dur = pc.get("duration_sec")
    if m_dur is not None:
        try:
            m_dur_f = float(m_dur)
        except (TypeError, ValueError):
            m_dur_f = None
        if m_dur_f is not None:
            s_dur = fv.get("duration_sec")
            s_out = (fv.get("outputs") or {}).get("pc") or {}
            s_dur_f = s_out.get("duration_sec", s_dur)
            try:
                s_dur_f = float(s_dur_f) if s_dur_f is not None else None
            except (TypeError, ValueError):
                s_dur_f = None
            if s_dur_f is not None and abs(m_dur_f - s_dur_f) > 0.75:
                issues.append(
                    f"duration_sec mismatch: manifest={m_dur_f:.3f} state={s_dur_f:.3f} (tolerance 0.75s)"
                )

    m_sz = pc.get("size_mb")
    if m_sz is not None:
        try:
            m_sz_f = float(m_sz)
        except (TypeError, ValueError):
            m_sz_f = None
        if m_sz_f is not None:
            try:
                s_sz_f = float(fv.get("file_size_mb", 0) or 0)
            except (TypeError, ValueError):
                s_sz_f = 0.0
            if s_sz_f > 0 and m_sz_f > 0:
                rel = abs(m_sz_f - s_sz_f) / max(m_sz_f, s_sz_f)
                if rel > 0.02:
                    issues.append(
                        f"size_mb mismatch: manifest={m_sz_f:.2f} state={s_sz_f:.2f} "
                        f"(relative diff {rel:.1%} > 2%)"
                    )

    return len(issues) == 0, issues


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir", required=True, help="Run directory (e.g. runs/<run_id>)")
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    if not run_dir.is_dir():
        print(f"error: not a directory: {run_dir}", file=sys.stderr)
        return 2
    ok, issues = verify(run_dir)
    if ok:
        print(f"ok: state F artifact aligns with video_manifest outputs.pc ({run_dir.name})")
        return 0
    print(f"failed: {run_dir.name}", file=sys.stderr)
    for line in issues:
        print(f"  - {line}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
