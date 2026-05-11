#!/usr/bin/env python3
"""
本地 MLX-Audio：Qwen3-TTS 声音克隆（参考音频 + 参考文本 + 目标文本）。

批量克隆默认权重为 ``mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16``（与 ``tools/tts/batch_generate.py`` 克隆轨一致）。
若使用 ``--preset-speaker``，请显式传入 ``*-1.7B-CustomVoice-bf16``（或其它 mlx-audio 支持的 CustomVoice 权重）。

依赖：项目根目录下已创建 .venv-mlx-audio 并安装 mlx-audio、soundfile。
  cd …/content-factory && python3 -m venv .venv-mlx-audio
  source .venv-mlx-audio/bin/activate && pip install -r requirements-mlx-audio.txt

示例（单段试听 · 参考音克隆）：
  source .venv-mlx-audio/bin/activate
  python scripts/mlx_qwen3_tts_clone.py one \\
    --ref-audio assets/voices/system/reference.wav \\
    --ref-text "与参考音频一致的朗读原文" \\
    --text "要合成的目标句子。" \\
    -o runs/.../video/audio/mlx_test.wav

示例（官方 CustomVoice 预设，如 uncle_fu）：
  python scripts/mlx_qwen3_tts_clone.py \\
    --model mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16 \\
    --preset-speaker uncle_fu \\
    one --text "要试听的一句中文。" -o /tmp/preset_test.wav

批量（按 SRT 分段）：
  python scripts/mlx_qwen3_tts_clone.py batch \\
    --ref-audio ref.wav --ref-text "参考段落的准确文本" \\
    --srt runs/.../video/tts_aligned.srt \\
    --out-dir runs/.../video/audio/mlx_segments

全局选项（--model、--lang、--temperature、-v 等）须写在子命令 one/batch 之前，例如：
  python scripts/mlx_qwen3_tts_clone.py -v one --ref-audio ... -o out.wav
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf


DEFAULT_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16"

# 中文旁白 + 克隆：ICL 对「整段超长混合文本」容易提前 EOS，听感像没读完
_SENT_BOUNDARY = re.compile(r"(?<=[。！？；])")


def _split_text_for_icl(text: str, max_chars: int = 90) -> list[str]:
    """按句切分后再合并过短片段，降低单次 ICL 生成过早结束的概率。"""
    text = text.strip()
    if not text:
        return []
    raw = [p.strip() for p in _SENT_BOUNDARY.split(text) if p.strip()]
    if not raw:
        return [text]
    merged: list[str] = []
    buf = ""
    for p in raw:
        if not buf:
            buf = p
            continue
        if len(buf) + len(p) <= max_chars:
            buf = buf + p
        else:
            merged.append(buf)
            buf = p
    if buf:
        merged.append(buf)
    # 单条仍过长（极少见）：按逗号硬切
    out: list[str] = []
    for m in merged:
        if len(m) <= max_chars * 2:
            out.append(m)
            continue
        start = 0
        while start < len(m):
            out.append(m[start : start + max_chars])
            start += max_chars
    return out if out else [text]


def _generate_preset_to_numpy(
    model,
    text: str,
    speaker: str,
    instruct: str | None,
    *,
    lang_code: str,
    verbose: bool,
    temperature: float,
    max_tokens: int,
    repetition_penalty: float,
    top_k: int,
    top_p: float,
) -> np.ndarray | None:
    """CustomVoice 等预设说话人：无参考音频，走 ``model.generate(..., voice=...)``。"""
    gen = model.generate(
        text=text,
        voice=speaker,
        instruct=instruct,
        ref_audio=None,
        ref_text=None,
        lang_code=lang_code,
        verbose=verbose,
        temperature=temperature,
        max_tokens=max_tokens,
        repetition_penalty=repetition_penalty,
        top_k=top_k,
        top_p=top_p,
    )
    results = list(gen)
    if not results:
        return None
    parts = [np.asarray(r.audio, dtype=np.float32).squeeze() for r in results]
    return np.concatenate(parts) if len(parts) > 1 else parts[0]


def _synthesize_preset_paragraph(
    model,
    text: str,
    speaker: str,
    instruct: str | None,
    *,
    lang_code: str,
    verbose: bool,
    temperature: float,
    max_tokens: int,
    repetition_penalty: float,
    top_k: int,
    top_p: float,
    chunk_max_chars: int,
    chunk: bool,
) -> np.ndarray | None:
    sr = int(model.sample_rate)
    gap = np.zeros(int(sr * 0.1), dtype=np.float32)

    if not chunk:
        return _generate_preset_to_numpy(
            model,
            text,
            speaker,
            instruct,
            lang_code=lang_code,
            verbose=verbose,
            temperature=temperature,
            max_tokens=max_tokens,
            repetition_penalty=repetition_penalty,
            top_k=top_k,
            top_p=top_p,
        )

    chunks = _split_text_for_icl(text, max_chars=chunk_max_chars)
    if len(chunks) == 1:
        return _generate_preset_to_numpy(
            model,
            text,
            speaker,
            instruct,
            lang_code=lang_code,
            verbose=verbose,
            temperature=temperature,
            max_tokens=max_tokens,
            repetition_penalty=repetition_penalty,
            top_k=top_k,
            top_p=top_p,
        )

    pieces: list[np.ndarray] = []
    for i, ch in enumerate(chunks):
        if verbose:
            print(f"    preset chunk {i + 1}/{len(chunks)} ({len(ch)} chars): {ch[:48]!r}…")
        arr = _generate_preset_to_numpy(
            model,
            ch,
            speaker,
            instruct,
            lang_code=lang_code,
            verbose=verbose,
            temperature=temperature,
            max_tokens=max_tokens,
            repetition_penalty=repetition_penalty,
            top_k=top_k,
            top_p=top_p,
        )
        if arr is None or arr.size == 0:
            continue
        if pieces:
            pieces.append(gap)
        pieces.append(arr)
    if not pieces:
        return None
    return np.concatenate(pieces) if len(pieces) > 1 else pieces[0]


def _generate_to_numpy(
    model,
    text: str,
    ref_audio: str,
    ref_text: str,
    *,
    lang_code: str,
    verbose: bool,
    temperature: float,
    max_tokens: int,
    repetition_penalty: float,
    top_k: int,
    top_p: float,
    voice: str | None,
    instruct: str | None,
) -> np.ndarray | None:
    gen = model.generate(
        text=text,
        ref_audio=ref_audio,
        ref_text=ref_text,
        voice=voice,
        instruct=instruct,
        lang_code=lang_code,
        verbose=verbose,
        temperature=temperature,
        max_tokens=max_tokens,
        repetition_penalty=repetition_penalty,
        top_k=top_k,
        top_p=top_p,
    )
    results = list(gen)
    if not results:
        return None
    parts = [np.asarray(r.audio, dtype=np.float32).squeeze() for r in results]
    return np.concatenate(parts) if len(parts) > 1 else parts[0]


def _synthesize_paragraph(
    model,
    text: str,
    ref_audio: str,
    ref_text: str,
    *,
    lang_code: str,
    verbose: bool,
    temperature: float,
    max_tokens: int,
    repetition_penalty: float,
    top_k: int,
    top_p: float,
    chunk_max_chars: int,
    voice: str | None,
    instruct: str | None,
    chunk: bool,
) -> np.ndarray | None:
    sr = int(model.sample_rate)
    gap = np.zeros(int(sr * 0.1), dtype=np.float32)

    if not chunk:
        return _generate_to_numpy(
            model,
            text,
            ref_audio,
            ref_text,
            lang_code=lang_code,
            verbose=verbose,
            temperature=temperature,
            max_tokens=max_tokens,
            repetition_penalty=repetition_penalty,
            top_k=top_k,
            top_p=top_p,
            voice=voice,
            instruct=instruct,
        )

    chunks = _split_text_for_icl(text, max_chars=chunk_max_chars)
    if len(chunks) == 1:
        return _generate_to_numpy(
            model,
            text,
            ref_audio,
            ref_text,
            lang_code=lang_code,
            verbose=verbose,
            temperature=temperature,
            max_tokens=max_tokens,
            repetition_penalty=repetition_penalty,
            top_k=top_k,
            top_p=top_p,
            voice=voice,
            instruct=instruct,
        )

    pieces: list[np.ndarray] = []
    for i, ch in enumerate(chunks):
        if verbose:
            print(f"    chunk {i + 1}/{len(chunks)} ({len(ch)} chars): {ch[:48]!r}…")
        arr = _generate_to_numpy(
            model,
            ch,
            ref_audio,
            ref_text,
            lang_code=lang_code,
            verbose=verbose,
            temperature=temperature,
            max_tokens=max_tokens,
            repetition_penalty=repetition_penalty,
            top_k=top_k,
            top_p=top_p,
            voice=voice,
            instruct=instruct,
        )
        if arr is None or arr.size == 0:
            continue
        if pieces:
            pieces.append(gap)
        pieces.append(arr)
    if not pieces:
        return None
    return np.concatenate(pieces) if len(pieces) > 1 else pieces[0]


def _parse_srt(path: Path) -> list[tuple[int, str]]:
    raw = path.read_text(encoding="utf-8")
    blocks = [b.strip() for b in raw.split("\n\n") if b.strip()]
    out: list[tuple[int, str]] = []
    time_re = re.compile(
        r"\d{2}:\d{2}:\d{2}[,.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,.]\d{3}"
    )
    for block in blocks:
        lines = block.split("\n")
        if len(lines) < 3:
            continue
        idx_line = lines[0].strip()
        if not idx_line.isdigit():
            continue
        idx = int(idx_line)
        if not time_re.match(lines[1].strip()):
            continue
        text = "\n".join(lines[2:]).strip()
        out.append((idx, text))
    return sorted(out, key=lambda x: x[0])


def _write_wav_mono(audio: np.ndarray, sample_rate: int, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    x = np.asarray(audio, dtype=np.float32).squeeze()
    sf.write(str(out_path), x, sample_rate)


def cmd_one(args: argparse.Namespace) -> int:
    from mlx_audio.tts.utils import load_model

    model = load_model(args.model)
    text = args.text
    if args.text_file:
        text = Path(args.text_file).read_text(encoding="utf-8").strip()

    if args.preset_speaker:
        audio = _synthesize_preset_paragraph(
            model,
            text,
            args.preset_speaker,
            args.instruct,
            lang_code=args.lang,
            verbose=args.verbose,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            repetition_penalty=args.repetition_penalty,
            top_k=args.top_k,
            top_p=args.top_p,
            chunk_max_chars=args.chunk_max_chars,
            chunk=not args.no_chunk,
        )
    else:
        ref = str(Path(args.ref_audio).expanduser().resolve())
        audio = _synthesize_paragraph(
            model,
            text,
            ref,
            args.ref_text,
            lang_code=args.lang,
            verbose=args.verbose,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            repetition_penalty=args.repetition_penalty,
            top_k=args.top_k,
            top_p=args.top_p,
            chunk_max_chars=args.chunk_max_chars,
            voice=args.voice,
            instruct=args.instruct,
            chunk=not args.no_chunk,
        )
    if audio is None:
        print("No audio generated.", file=sys.stderr)
        return 1
    out = Path(args.output).expanduser().resolve()
    sr = int(model.sample_rate)
    _write_wav_mono(audio, sr, out)
    print(f"Wrote {out} ({sr} Hz, {len(audio) / sr:.2f}s audio)")
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    from mlx_audio.tts.utils import load_model

    srt_path = Path(args.srt).expanduser().resolve()
    segments = _parse_srt(srt_path)
    if not segments:
        print("No segments parsed from SRT.", file=sys.stderr)
        return 1

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading model {args.model} (first run downloads weights)…")
    model = load_model(args.model)
    ref_audio = str(Path(args.ref_audio).expanduser().resolve())

    for i, (idx, text) in enumerate(segments):
        print(f"[{i + 1}/{len(segments)}] scene {idx:02d} ({len(text)} chars)…")
        audio = _synthesize_paragraph(
            model,
            text,
            ref_audio,
            args.ref_text,
            lang_code=args.lang,
            verbose=args.verbose,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            repetition_penalty=args.repetition_penalty,
            top_k=args.top_k,
            top_p=args.top_p,
            chunk_max_chars=args.chunk_max_chars,
            voice=args.voice,
            instruct=args.instruct,
            chunk=not args.no_chunk,
        )
        if audio is None or audio.size == 0:
            print(f"  skip empty: scene {idx}", file=sys.stderr)
            continue
        out_wav = out_dir / f"scene_{idx:02d}.wav"
        _write_wav_mono(audio, int(model.sample_rate), out_wav)
        print(f"  -> {out_wav.name} ({len(audio) / model.sample_rate:.1f}s)")

    if args.concat:
        final_path = out_dir / args.concat_name
        concat_list = out_dir / "concat_list.txt"
        with open(concat_list, "w", encoding="utf-8") as f:
            for idx, _ in segments:
                w = out_dir / f"scene_{idx:02d}.wav"
                if w.exists():
                    f.write(f"file '{w}'\n")
        cmd = [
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
        ]
        subprocess.run(cmd, check=True)
        print(f"Concatenated: {final_path}")

    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="MLX Qwen3-TTS voice cloning")
    p.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=(
            "Hugging Face repo id. Clone pipeline expects the default 1.7B checkpoint; "
            "other weights often sound wrong in ICL voice clone."
        ),
    )
    p.add_argument(
        "--lang",
        default="chinese",
        help="Language hint (default: chinese; use auto for mixed guess)",
    )
    p.add_argument(
        "--temperature",
        type=float,
        default=0.6,
        help="Lower = more stable / less babble (default: 0.6)",
    )
    p.add_argument(
        "--max-tokens",
        type=int,
        default=8192,
        help="Upper bound for codec steps per ICL call (default: 8192)",
    )
    p.add_argument(
        "--repetition-penalty",
        type=float,
        default=1.2,
        help="Passed to model; ICL path still enforces minimum 1.5 internally",
    )
    p.add_argument(
        "--top-k",
        type=int,
        default=30,
        help="Top-k sampling for stability (default: 30)",
    )
    p.add_argument(
        "--top-p",
        type=float,
        default=0.9,
        help="Top-p sampling for stability (default: 0.9)",
    )
    p.add_argument(
        "--chunk-max-chars",
        type=int,
        default=55,
        help="Max chars per synthesized chunk before split (default: 55)",
    )
    p.add_argument(
        "--voice",
        default=None,
        help="Speaker name passed through to base/ICL path (clone管线一般不用)",
    )
    p.add_argument(
        "--preset-speaker",
        default=None,
        metavar="NAME",
        help=(
            "官方 CustomVoice 预设说话人（如 uncle_fu、serena、vivian）；"
            "指定时须使用 *-CustomVoice-* 权重，且子命令 one 不需要 --ref-audio/--ref-text"
        ),
    )
    p.add_argument(
        "--instruct",
        default=None,
        help="Optional style/emotion instruction for supported models",
    )
    p.add_argument(
        "--no-chunk",
        action="store_true",
        help="Disable sentence chunking (not recommended for long cues)",
    )
    p.add_argument("-v", "--verbose", action="store_true")

    sub = p.add_subparsers(dest="cmd", required=True)

    one = sub.add_parser("one", help="Synthesize one text to a WAV")
    one.add_argument(
        "--ref-audio",
        default=None,
        help="Reference audio（与 --preset-speaker 二选一）",
    )
    one.add_argument(
        "--ref-text",
        default=None,
        help="参考音频逐字稿（与 --preset-speaker 二选一）",
    )
    one.add_argument("--text", help="Target text")
    one.add_argument("--text-file", help="Read target text from file (utf-8)")
    one.add_argument("-o", "--output", required=True, help="Output .wav path")
    one.set_defaults(func=cmd_one)

    bat = sub.add_parser("batch", help="One WAV per SRT cue")
    bat.add_argument(
        "--ref-audio",
        required=True,
        help="Reference audio (wav / m4a / mp3)",
    )
    bat.add_argument(
        "--ref-text",
        required=True,
        help="Exact transcript of ref-audio",
    )
    bat.add_argument("--srt", required=True, help="Path to .srt")
    bat.add_argument("--out-dir", required=True, help="Output directory for scene_XX.wav")
    bat.add_argument(
        "--concat",
        action="store_true",
        help="ffmpeg concat all scene_*.wav to PCM WAV in out-dir",
    )
    bat.add_argument(
        "--concat-name",
        default="final_audio_mlx.wav",
        help="Output filename when --concat (default: final_audio_mlx.wav)",
    )
    bat.set_defaults(func=cmd_batch)

    args = p.parse_args()
    if args.cmd == "one":
        if not args.text and not args.text_file:
            p.error("one: provide --text or --text-file")
        if args.preset_speaker:
            if args.ref_audio or args.ref_text:
                p.error("one: --preset-speaker 与 --ref-audio/--ref-text 勿同时使用")
        else:
            if not args.ref_audio or not args.ref_text:
                p.error("one: 克隆模式须同时提供 --ref-audio 与 --ref-text，或使用全局 --preset-speaker")
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
