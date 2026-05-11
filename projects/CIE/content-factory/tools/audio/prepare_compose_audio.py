#!/usr/bin/env python3
"""Bridge MLX / batch TTS output to compose expectations.

compose.py uses:
- Per-scene duration: ``video/audio/segment_{NN}_000.wav`` (sorted).
- Final mux audio track: ``video/audio/audio_full.wav`` (single file; see concat).

``tools/tts/batch_generate.py`` writes ``video/audio/mlx_auto/slide_NN.wav``.
This tool can copy/rename those to ``segment_NN_000.wav``, then concat all
segments into ``audio_full.wav`` (replace silent placeholder).

Command ``silent-storyboard`` writes per-scene silent WAVs from
``storyboards/storyboard.json`` time slots (for testing concat + compose
without MLX).

Command ``check`` compares storyboard slot sums, on-disk ``segment_*`` total
duration, and ``audio_full.wav`` (ffprobe); exits 1 if mismatched.

Command ``pad-tts`` (and ``all`` after ``link-mlx``) pads each ``segment_*`` WAV
with silence so its length matches the corresponding storyboard slot (ffmpeg
``apad``), keeping compose/QC aligned with the 480s target when TTS is shorter
than the slot.

Command ``sync-storyboard`` (or ``all --sync-storyboard``) writes measured
segment durations into ``storyboards/storyboard.json`` so HyperFrames/分镜与
真实口播时长一致（``timing_mode: audio_master``）。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path


def _run_ffmpeg_concat(wavs: list[Path], out_wav: Path) -> None:
    """Concat segment WAVs into one PCM WAV.

    ffmpeg's concat *demuxer* with multiple independently muxed WAVs can report
    incorrect duration (non-monotonic DTS). Decoding each file to raw s16le
    44.1kHz stereo and writing one RIFF WAV is reliable and matches pad-tts output.
    """
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if not wavs:
        raise ValueError("no wav files to concat")
    raw = b""
    for w in wavs:
        cp = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(w),
                "-f",
                "s16le",
                "-ac",
                "2",
                "-ar",
                "44100",
                "-",
            ],
            capture_output=True,
        )
        if cp.returncode != 0:
            err = (cp.stderr or b"").decode("utf-8", errors="replace")
            raise RuntimeError(err[:500])
        raw += cp.stdout
    with wave.open(str(out_wav), "wb") as fp:
        fp.setnchannels(2)
        fp.setsampwidth(2)
        fp.setframerate(44100)
        fp.writeframes(raw)


def link_mlx_slides(run_dir: Path, dry_run: bool) -> list[Path]:
    """Link MLX TTS output to segment files, with quality checks."""
    src_dir = run_dir / "video" / "audio" / "mlx_auto"
    out_dir = run_dir / "video" / "audio"
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Missing {src_dir} (run batch_generate first)")
    pat = re.compile(r"slide_(\d+)\.wav$")
    pairs: list[tuple[int, Path]] = []
    for p in sorted(src_dir.glob("slide_*.wav")):
        m = pat.match(p.name)
        if m:
            pairs.append((int(m.group(1)), p))
    pairs.sort(key=lambda x: x[0])
    written: list[Path] = []
    
    # Load storyboard durations for comparison
    sb_path = run_dir / "storyboards" / "storyboard.json"
    scene_durations = []
    if sb_path.exists():
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        for sc in sb.get("scenes", []):
            align = sc.get("audio_alignment") or {}
            if "start_sec" in align and "end_sec" in align:
                scene_durations.append(max(0.1, align["end_sec"] - align["start_sec"]))
            else:
                scene_durations.append(max(0.1, float(sc.get("duration_sec", 5) or 5)))
    
    # Check TTS duration vs storyboard duration
    duration_mismatches = []
    for i, (n, src) in enumerate(pairs):
        if i < len(scene_durations):
            cp = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1", str(src)],
                capture_output=True, text=True
            )
            if cp.returncode == 0:
                try:
                    tts_dur = float(cp.stdout.strip())
                    scene_dur = scene_durations[i]
                    ratio = tts_dur / scene_dur if scene_dur > 0 else 0
                    # Warn if TTS is < 50% or > 150% of scene duration
                    if ratio < 0.5 or ratio > 1.5:
                        duration_mismatches.append(
                            f"SC{n:02d}: TTS={tts_dur:.1f}s vs scene={scene_dur:.1f}s (ratio={ratio:.2f})"
                        )
                except (ValueError, IndexError):
                    pass
    
    if duration_mismatches:
        print("\n⚠️  TTS 时长与分镜场景时长不匹配（可能影响连贯性）:")
        for mismatch in duration_mismatches[:5]:  # Show first 5
            print(f"  - {mismatch}")
        if len(duration_mismatches) > 5:
            print(f"  ... 还有 {len(duration_mismatches)-5} 个")
        print("\n建议：检查口播稿长度或调整分镜时长")
        print("如需自动填充到场景时长，使用 'pad-tts' 命令\n")
    
    for n, src in pairs:
        dst = out_dir / f"segment_{n:02d}_000.wav"
        if dry_run:
            print(f"would copy {src.name} -> {dst.name}")
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        dst.write_bytes(data)
        written.append(dst)
    return written


def scene_durations_sec(run_dir: Path) -> list[float]:
    sb_path = run_dir / "storyboards" / "storyboard.json"
    if not sb_path.exists():
        raise FileNotFoundError(f"Missing {sb_path}")
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    out: list[float] = []
    for sc in sb.get("scenes", []):
        align = sc.get("audio_alignment") or {}
        if "start_sec" in align and "end_sec" in align:
            slot = max(0.0, float(align["end_sec"]) - float(align["start_sec"]))
            out.append(max(0.1, slot))
        else:
            out.append(max(0.1, float(sc.get("duration_sec", 5) or 5)))
    if not out:
        raise ValueError("storyboard.scenes is empty")
    return out


def silent_segments_from_storyboard(run_dir: Path, dry_run: bool) -> list[Path]:
    """Write segment_NN_000.wav (stereo s16le silence) per scene duration."""
    durs = scene_durations_sec(run_dir)
    out_dir = run_dir / "video" / "audio"
    written: list[Path] = []
    for i, dur in enumerate(durs, start=1):
        dst = out_dir / f"segment_{i:02d}_000.wav"
        if dry_run:
            print(f"would write {dst.name} ({dur:.2f}s silence)")
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        cp = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=44100:cl=stereo",
                "-t",
                f"{dur:.3f}",
                "-acodec",
                "pcm_s16le",
                str(dst),
            ],
            capture_output=True,
            text=True,
        )
        if cp.returncode != 0:
            raise RuntimeError(f"ffmpeg segment {i}: {(cp.stderr or '')[:400]}")
        written.append(dst)
    return written


def collect_segments(run_dir: Path) -> list[Path]:
    d = run_dir / "video" / "audio"
    segs = sorted(d.glob("segment_*_000.wav"), key=lambda p: p.name)
    if not segs:
        raise FileNotFoundError(f"No segment_*_000.wav under {d}")
    return segs


def _ffprobe_duration(path: Path) -> float:
    cp = subprocess.run(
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
        capture_output=True,
        text=True,
    )
    if cp.returncode != 0 or not (cp.stdout or "").strip():
        return 0.0
    return float(cp.stdout.strip())


def check_run_audio(run_dir: Path) -> dict[str, object]:
    """Compare storyboard slots vs segment wavs vs audio_full (ffprobe)."""
    sb_path = run_dir / "storyboards" / "storyboard.json"
    if not sb_path.exists():
        return {
            "run_id": run_dir.name,
            "ok": False,
            "issues": [f"missing {sb_path.name}"],
        }
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    target = float(sb.get("target_duration_sec", 0) or 0)
    expected_durs = scene_durations_sec(run_dir)
    storyboard_sum = sum(expected_durs)

    seg_dir = run_dir / "video" / "audio"
    segs = sorted(seg_dir.glob("segment_*_000.wav"), key=lambda p: p.name)
    seg_durs: list[float] = []
    for p in segs:
        seg_durs.append(_ffprobe_duration(p))

    full_path = seg_dir / "audio_full.wav"
    full_dur = _ffprobe_duration(full_path) if full_path.exists() else 0.0
    sum_seg = sum(seg_durs)

    issues: list[str] = []
    if len(expected_durs) != len(segs):
        issues.append(f"scene_count {len(expected_durs)} != segment_files {len(segs)}")
    if abs(storyboard_sum - sum_seg) > 0.05 and segs:
        issues.append(f"storyboard_sum_sec {storyboard_sum:.3f} vs sum(segments) {sum_seg:.3f}")
    if full_path.exists() and segs and abs(full_dur - sum_seg) > 0.1:
        issues.append(f"audio_full_sec {full_dur:.3f} vs sum(segments) {sum_seg:.3f}")

    return {
        "run_id": run_dir.name,
        "storyboard_scenes": len(expected_durs),
        "storyboard_slots_sum_sec": round(storyboard_sum, 3),
        "target_duration_sec": target,
        "segment_files": len(segs),
        "segments_duration_sum_sec": round(sum_seg, 3),
        "audio_full_sec": round(full_dur, 3) if full_path.exists() else None,
        "audio_full_path": full_path.relative_to(run_dir).as_posix() if full_path.exists() else None,
        "ok": len(issues) == 0,
        "issues": issues,
    }


def pad_segments_to_storyboard_slots(run_dir: Path, dry_run: bool, verbose: bool = True) -> None:
    """Extend each segment WAV with silence so duration matches storyboard slot (TTS often shorter).
    
    Args:
        run_dir: Run directory
        dry_run: If True, only print what would be done
        verbose: If True, print padding summary
    """
    targets = scene_durations_sec(run_dir)
    d = run_dir / "video" / "audio"
    padded_count = 0
    total_padded_sec = 0.0
    
    for i, tgt in enumerate(targets, start=1):
        seg = d / f"segment_{i:02d}_000.wav"
        if not seg.exists():
            continue
        cur = _ffprobe_duration(seg)
        if cur >= tgt - 0.05:
            continue
        pad = max(0.0, tgt - cur)
        padded_count += 1
        total_padded_sec += pad
        
        if dry_run:
            print(f"would pad segment_{i:02d} {cur:.2f}s -> {tgt:.2f}s (+{pad:.2f}s)")
            continue
        tmp = d / f"_pad_{i:02d}.wav"
        cp = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(seg),
                "-af",
                f"apad=pad_dur={pad:.4f}",
                "-c:a",
                "pcm_s16le",
                "-ar",
                "44100",
                "-ac",
                "2",
                str(tmp),
            ],
            capture_output=True,
            text=True,
        )
        if cp.returncode != 0:
            raise RuntimeError(f"pad segment {i}: {(cp.stderr or '')[:400]}")
        bak = seg.with_suffix(".wav.bak")
        if bak.exists():
            bak.unlink()
        seg.rename(bak)
        tmp.rename(seg)
    
    if verbose and padded_count > 0:
        print(f"\n⚠️  已填充 {padded_count} 段音频到分镜时长（共 +{total_padded_sec:.1f}秒静音）")
        print("注意：这会导致口播听起来不连贯（每段末尾有静音填充）")
        print("如需保持口播连贯性，使用 'concat' 命令直接拼接原始 TTS 音频\n")


def concat_to_audio_full(run_dir: Path, dry_run: bool) -> Path:
    segs = collect_segments(run_dir)
    out_wav = run_dir / "video" / "audio" / "audio_full.wav"
    if dry_run:
        print(f"would concat {len(segs)} wavs -> {out_wav}")
        return out_wav
    _run_ffmpeg_concat(segs, out_wav)
    return out_wav


def main() -> int:
    ap = argparse.ArgumentParser(description="Prepare video/audio for compose.py")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument(
        "command",
        choices=[
            "link-mlx",
            "pad-tts",
            "concat",
            "all",
            "silent-storyboard",
            "check",
            "sync-storyboard",
        ],
        help="link-mlx | pad-tts | concat | all | silent-storyboard | check | sync-storyboard",
    )
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--sync-storyboard",
        action="store_true",
        help="With 'all', after concat run storyboard sync from segment WAVs (audio_master)",
    )
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    if not run_dir.is_dir():
        print(f"Not a directory: {run_dir}", file=sys.stderr)
        return 2

    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    try:
        if args.command == "check":
            rep = check_run_audio(run_dir)
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0 if rep.get("ok") else 1
        if args.command == "sync-storyboard":
            from tools.storyboard.sync_durations_from_segments import sync_storyboard

            rep = sync_storyboard(run_dir, dry_run=args.dry_run)
            print(json.dumps(rep, ensure_ascii=False, indent=2))
            return 0
        if args.command == "silent-storyboard":
            silent_segments_from_storyboard(run_dir, args.dry_run)
            if not args.dry_run:
                p = concat_to_audio_full(run_dir, False)
                print(f"Wrote {p}")
        else:
            if args.command in {"link-mlx", "all"}:
                link_mlx_slides(run_dir, args.dry_run)
            if args.command in {"pad-tts", "all"}:
                pad_segments_to_storyboard_slots(run_dir, args.dry_run, verbose=True)
            if args.command in {"concat", "all"}:
                p = concat_to_audio_full(run_dir, args.dry_run)
                if not args.dry_run:
                    print(f"Wrote {p}")
            if args.command == "all" and args.sync_storyboard and not args.dry_run:
                from tools.storyboard.sync_durations_from_segments import sync_storyboard

                srep = sync_storyboard(run_dir, dry_run=False)
                print(json.dumps({"sync_storyboard": srep}, ensure_ascii=False, indent=2))

            # Print usage guidance for 'all' command
            if args.command == "all" and not args.dry_run:
                print("\n=== 使用说明 ===")
                print("• 已执行 'link-mlx + pad-tts + concat'")
                print("• 如果使用填充模式 (pad-tts)，口播会不连贯（每段末尾有静音）")
                print("• 如需连贯口播，重新执行:")
                print(f"  python {sys.argv[0]} --run-dir {run_dir} concat")
                print("  （直接拼接原始 TTS，不填充静音）")
                if not args.sync_storyboard:
                    print("• 口播为准时间轴：TTS 后建议执行")
                    print(f"  python {sys.argv[0]} --run-dir {run_dir} sync-storyboard")
    except Exception as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
