#!/usr/bin/env python3
"""
Align per-scene WAVs to SRT time windows using per-segment atempo (ffmpeg).

Why: global atempo on the whole track can amplify artifacts. Per-segment atempo
keeps the adjustment small and localized, sounding more natural.

Input:
  - SRT with numeric cues 1..N
  - WAVs named scene_XX.wav in an input directory

Output:
  - Aligned WAVs in output directory (same names)
  - concat_list.txt and final_audio_aligned.wav (optional)

Example:
  python scripts/align_wavs_to_srt.py \
    --srt runs/.../video/captions.srt \
    --in-dir runs/.../video/audio/icl_1p7b_base_segments \
    --out-dir runs/.../video/audio/icl_1p7b_base_aligned \
    --concat
"""

from __future__ import annotations

import argparse
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Cue:
    idx: int
    slot_seconds: float


_TIME_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})"
)


def _to_seconds(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def parse_srt(path: Path) -> list[Cue]:
    raw = path.read_text(encoding="utf-8")
    blocks = [b.strip() for b in raw.split("\n\n") if b.strip()]
    out: list[Cue] = []
    for b in blocks:
        lines = b.split("\n")
        if len(lines) < 3:
            continue
        if not lines[0].strip().isdigit():
            continue
        idx = int(lines[0].strip())
        m = _TIME_RE.match(lines[1].strip())
        if not m:
            continue
        t0 = _to_seconds(*m.groups()[:4])
        t1 = _to_seconds(*m.groups()[4:])
        out.append(Cue(idx=idx, slot_seconds=max(0.0, t1 - t0)))
    return sorted(out, key=lambda c: c.idx)


def ffprobe_duration_seconds(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def atempo_chain(factor: float) -> str:
    """
    ffmpeg atempo supports [0.5, 2.0]. For factors outside, chain multiple
    atempo filters whose product equals the factor.
    """
    if factor <= 0:
        raise ValueError("factor must be > 0")

    parts: list[float] = []
    f = factor
    while f < 0.5:
        parts.append(0.5)
        f /= 0.5
    while f > 2.0:
        parts.append(2.0)
        f /= 2.0
    parts.append(f)
    # keep reasonable precision for ffmpeg filter parsing
    return ",".join(f"atempo={p:.8f}" for p in parts)


def align_one(in_wav: Path, out_wav: Path, target_seconds: float) -> None:
    src_seconds = ffprobe_duration_seconds(in_wav)
    # factor = src / target: >1 means speed up; <1 means slow down (stretch)
    factor = src_seconds / target_seconds if target_seconds > 0 else 1.0
    chain = atempo_chain(factor)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(in_wav), "-filter:a", chain, str(out_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main() -> int:
    p = argparse.ArgumentParser(description="Align scene_XX.wav to SRT windows")
    p.add_argument("--srt", required=True)
    p.add_argument("--in-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--concat", action="store_true")
    p.add_argument("--concat-name", default="final_audio_aligned.wav")
    args = p.parse_args()

    cues = parse_srt(Path(args.srt))
    in_dir = Path(args.in_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for cue in cues:
        src = in_dir / f"scene_{cue.idx:02d}.wav"
        if not src.exists():
            continue
        dst = out_dir / src.name
        align_one(src, dst, cue.slot_seconds)

    if args.concat:
        concat_list = out_dir / "concat_list.txt"
        with open(concat_list, "w", encoding="utf-8") as f:
            for cue in cues:
                w = out_dir / f"scene_{cue.idx:02d}.wav"
                if w.exists():
                    # Use absolute paths to avoid ffmpeg resolving relative paths
                    # against concat_list directory and duplicating prefixes.
                    f.write(f"file '{w.resolve()}'\n")
        final_path = out_dir / args.concat_name
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c:a",
                "pcm_s16le",
                str(final_path),
            ],
            check=True,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

