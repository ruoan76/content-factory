#!/usr/bin/env python3
"""Align storyboard (and optionally deck) copy to ``decks/speaker_script.md``.

Product rule: **口播稿为正文唯一源**。分镜 ``voiceover``、PPT ``speaker_notes``、
字幕 ``captions.srt``（verbatim）均应与 **``parse_speaker_script`` 从口播稿抽取的
正文**一致（不含 ``**要点**`` 及下列表）；时长仍以 TTS 分段 /
``sync_durations_from_segments`` 为准。

Typical order (after G, or after any edit to ``speaker_script.md`` **or**
``tools/tts/batch_generate.py`` parse rules):

  # 默认：同步 storyboard.voiceover、slides.speaker_notes、captions.srt（需 find_audio 成功）
  python tools/storyboard/sync_from_speaker_script.py --run-dir runs/<id>
  # 尚无分段 WAV 时用 ``--no-captions``，TTS 链后再跑一次以刷新字幕。

Then, if narration text changed or audio must be rebuilt: TTS → link-mlx →
concat → ``sync_durations_from_segments`` (see ``docs/workflows/content-production-safe-execution.md``).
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

from tools.tts.batch_generate import parse_speaker_script  # noqa: E402
from tools.video.compose import build_verbatim_captions, find_audio  # noqa: E402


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


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sync_storyboard_voiceovers(
    run_dir: Path, narration_map: dict[int, str], *, dry_run: bool
) -> dict[str, Any]:
    sb_path = run_dir / "storyboards" / "storyboard.json"
    data = _load_json(sb_path)
    scenes = data.get("scenes") or []
    updated = 0
    missing: list[str] = []
    for scene in scenes:
        n = _slide_ref_to_num(scene.get("slide_ref"))
        if n is None or n not in narration_map:
            missing.append(str(scene.get("scene_id", "?")))
            continue
        text = narration_map[n].strip()
        if scene.get("voiceover", "").strip() != text:
            updated += 1
        if not dry_run:
            scene["voiceover"] = text
    if not dry_run and updated:
        bak = sb_path.with_suffix(".json.bak_script")
        if sb_path.exists():
            bak.write_text(sb_path.read_text(encoding="utf-8"), encoding="utf-8")
        _save_json(sb_path, data)
    return {
        "path": str(sb_path),
        "scenes": len(scenes),
        "voiceover_rows_updated": updated,
        "missing_slide_ref": missing,
        "dry_run": dry_run,
    }


def sync_slides_speaker_notes(
    run_dir: Path, narration_map: dict[int, str], *, dry_run: bool
) -> dict[str, Any]:
    slides_path = run_dir / "decks" / "slides.json"
    if not slides_path.exists():
        return {"skipped": True, "reason": "decks/slides.json missing"}
    data = _load_json(slides_path)
    slides = data.get("slides") or []
    updated = 0
    for sl in slides:
        n = _slide_ref_to_num(sl.get("slide_id"))
        if n is None or n not in narration_map:
            continue
        text = narration_map[n].strip()
        if str(sl.get("speaker_notes", "")).strip() != text:
            updated += 1
        if not dry_run:
            sl["speaker_notes"] = text
    if not dry_run and updated:
        bak = slides_path.with_suffix(".json.bak_script")
        bak.write_text(slides_path.read_text(encoding="utf-8"), encoding="utf-8")
        _save_json(slides_path, data)
    return {"path": str(slides_path), "slides": len(slides), "speaker_notes_updated": updated, "dry_run": dry_run}


def regenerate_captions(run_dir: Path, *, dry_run: bool) -> dict[str, Any]:
    sb_path = run_dir / "storyboards" / "storyboard.json"
    cap_path = run_dir / "video" / "captions.srt"
    data = _load_json(sb_path)
    scenes = data.get("scenes") or []
    if not scenes:
        raise ValueError("storyboard.scenes empty")
    if dry_run:
        return {"path": str(cap_path), "dry_run": True, "cue_scenes": len(scenes)}
    audio = find_audio(run_dir)
    n = build_verbatim_captions(cap_path, scenes, audio)
    return {"path": str(cap_path), "cues_written": n, "timing": "segment_wav_or_scene_duration"}


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Align storyboard/deck/captions to decks/speaker_script.md (口播稿为准)"
    )
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--no-slides",
        action="store_true",
        help="Skip decks/slides.json speaker_notes (default: sync slides)",
    )
    ap.add_argument(
        "--no-captions",
        action="store_true",
        help="Skip video/captions.srt regeneration (default: regenerate)",
    )
    ap.add_argument(
        "--storyboard-only",
        action="store_true",
        help="Only storyboards/storyboard.json voiceover fields",
    )
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    script_path = run_dir / "decks" / "speaker_script.md"
    if not script_path.exists():
        alt = run_dir / "decks" / "speaker_script_v2.md"
        script_path = alt if alt.exists() else script_path
    if not script_path.exists():
        print(json.dumps({"error": "missing decks/speaker_script.md"}, ensure_ascii=False), file=sys.stderr)
        return 2

    narration_map = parse_speaker_script(script_path, quiet=True)
    if not narration_map:
        print(json.dumps({"error": "parse_speaker_script returned empty"}, ensure_ascii=False), file=sys.stderr)
        return 2

    out: dict[str, Any] = {"speaker_script": str(script_path), "segments": len(narration_map)}

    storyboard_only = bool(args.storyboard_only)
    do_slides = not storyboard_only and not bool(args.no_slides)
    do_captions = not storyboard_only and not bool(args.no_captions)

    out["storyboard"] = sync_storyboard_voiceovers(run_dir, narration_map, dry_run=args.dry_run)
    if do_slides:
        out["slides"] = sync_slides_speaker_notes(run_dir, narration_map, dry_run=args.dry_run)
    if do_captions:
        try:
            out["captions"] = regenerate_captions(run_dir, dry_run=args.dry_run)
        except Exception as exc:
            out["captions"] = {"error": str(exc)}
            if not args.dry_run:
                return 1

    out["reminder"] = (
        "若口播正文相对上次 TTS 有变化，请重跑: "
        "tools/tts/batch_generate.py → prepare_compose_audio link-mlx concat → "
        "tools/storyboard/sync_durations_from_segments.py → F"
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
