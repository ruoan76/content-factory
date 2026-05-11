#!/usr/bin/env python3
"""Generate simple 1920x1080 placeholder PNGs: assets/images/slide_XX.png + asset_manifest.json."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _color_for_slide(i: int) -> str:
    """Deterministic blue-grey ramp (enterprise-ish)."""
    r = 28 + (i * 9) % 48
    g = 42 + (i * 7) % 40
    b = 58 + (i * 11) % 50
    return f"0x{r:02x}{g:02x}{b:02x}"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--run-dir", required=True)
    args = p.parse_args()
    run_dir = Path(args.run_dir).resolve()
    if not run_dir.is_dir():
        print(f"Not a directory: {run_dir}", file=sys.stderr)
        return 2

    img_dir = run_dir / "assets" / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    assets: list[dict] = []
    for i in range(1, 21):
        rel = f"assets/images/slide_{i:02d}.png"
        out = run_dir / rel
        col = _color_for_slide(i)
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c={col}:s=1920x1080",
            "-frames:v",
            "1",
            str(out),
        ]
        cp = subprocess.run(cmd, capture_output=True, text=True)
        if cp.returncode != 0:
            print(cp.stderr[:800], file=sys.stderr)
            return 1
        fh = _sha256_file(out)
        assets.append(
            {
                "asset_id": f"placeholder-{i:02d}",
                "slide_number": i,
                "slide_id": f"S{i:02d}",
                "path": rel,
                "file_hash": fh,
                "retrieval_method": "placeholder_color",
                "render_source_profile": "placeholder",
                "license": "synthetic_placeholder",
                "status": "placeholder",
            }
        )

    manifest = {
        "run_id": run_dir.name,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "note": "ffmpeg 纯色占位；可替换为生成图并保留 slide_number 对齐。",
        "assets": assets,
    }
    mp = run_dir / "assets" / "asset_manifest.json"
    mp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "images": 20, "manifest": str(mp)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
