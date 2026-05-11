#!/usr/bin/env python3
"""
从 run 目录组装 slide_llm_input_manifest.json（G-semantic Phase 1）。

输入：decks/slides.json、run.yaml、deck 轨时 raw/notes/pdf_extract_pages.json（或 pdf_page_extract.md）、
      article 轨时 articles/article_release.md + articles/article.json。

输出：qc/slide_llm_input_manifest.json；用 jsonschema 校验后落盘；失败非零退出。

用法：
  python3 tools/run/build_slide_manifest.py --run-dir runs/<id>
  python3 tools/run/build_slide_manifest.py --run-dir runs/<id> --track deck
  python3 tools/run/build_slide_manifest.py --run-dir runs/<id> --track article
  python3 tools/run/build_slide_manifest.py --run-dir runs/<id> --track auto
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None  # type: ignore

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "skills" / "_shared" / "schemas" / "slide_llm_input_manifest.schema.json"


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    if yaml is None:
        raise RuntimeError("需要 PyYAML：pip install pyyaml")
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data if isinstance(data, dict) else {}


def _load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_track(run_dir: Path, track_arg: str) -> str:
    t = track_arg.strip().lower()
    if t in ("article", "article_led"):
        return "article_led"
    if t in ("deck", "deck_led"):
        return "deck_led"
    if t != "auto":
        raise ValueError(f"未知 --track: {track_arg!r}，应为 article|deck|auto")

    cfg = _load_yaml(run_dir / "run.yaml")
    nt = cfg.get("narration_track")
    if isinstance(nt, str) and nt.strip().lower() in ("article_led", "deck_led"):
        return nt.strip().lower()

    art = run_dir / "articles" / "article_release.md"
    aj = run_dir / "articles" / "article.json"
    if art.is_file() and aj.is_file():
        try:
            meta = _load_json(aj)
            body_src = str(meta.get("body_source", "")).lower()
            if "article_release" in body_src or body_src.endswith("article_release.md"):
                return "article_led"
        except (json.JSONDecodeError, OSError):
            pass
    return "deck_led"


def _constraints_from_run(run_dir: Path) -> dict[str, Any]:
    cfg = _load_yaml(run_dir / "run.yaml")
    out: dict[str, Any] = {}
    for k in ("domain", "publish_tone", "evidence_level"):
        if k in cfg and cfg[k] is not None:
            out[k] = cfg[k]
    qa = cfg.get("qa")
    if isinstance(qa, dict) and "speaker_aesthetic_profile" in qa:
        out["speaker_aesthetic_profile"] = qa["speaker_aesthetic_profile"]
    return out


def _load_pdf_extract_by_slide_number(run_dir: Path) -> dict[int, str]:
    """slide_number (1-based) -> extract text."""
    notes = run_dir / "raw" / "notes"
    jpath = notes / "pdf_extract_pages.json"
    if jpath.is_file():
        try:
            data = _load_json(jpath)
            pages = data.get("pages")
            if not isinstance(pages, list):
                return {}
            out: dict[int, str] = {}
            for row in pages:
                if not isinstance(row, dict):
                    continue
                sn = row.get("slide_number")
                if isinstance(sn, int) and sn >= 1:
                    txt = row.get("text")
                    if isinstance(txt, str):
                        out[sn] = txt
            return out
        except (json.JSONDecodeError, OSError):
            pass

    md_path = notes / "pdf_page_extract.md"
    if md_path.is_file():
        return _parse_pdf_page_extract_md(md_path.read_text(encoding="utf-8"))

    return {}


def _optional_bullets(s: dict[str, Any]) -> list[str] | None:
    bullets = s.get("bullets")
    if isinstance(bullets, list) and bullets and all(isinstance(b, str) for b in bullets):
        return bullets
    return None


def _slide_sort_key(row: dict[str, Any]) -> tuple[int, str]:
    sid = row.get("slide_id", "")
    if isinstance(sid, str) and sid.startswith("S") and sid[1:].isdigit():
        return (int(sid[1:]), sid)
    return (0, str(sid))


def _strip_inline_md(s: str) -> str:
    s = re.sub(r"\*+", "", s)
    s = re.sub(r"`+([^`]*)`+", r"\1", s)
    return s.strip()


def _parse_article_anchor_candidates(md: str) -> list[str]:
    """从 article_release.md 收集锚点候选：Markdown 标题栈路径 + 每个 ## 段落下紧跟的 `-` / `*` 要点行。"""
    paths: list[str] = []
    lines = md.splitlines()
    stack: list[tuple[int, str]] = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        m = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if m:
            level = len(m.group(1))
            title = _strip_inline_md(m.group(2).strip())
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
            path = " / ".join(t[1] for t in stack)
            paths.append(path)
            i += 1
            if level == 2:
                while i < len(lines):
                    st = lines[i].strip()
                    if re.match(r"^#{1,6}\s", st):
                        break
                    bm = re.match(r"^[-*]\s+(.+)$", st)
                    if bm:
                        leaf = _strip_inline_md(bm.group(1).strip())
                        paths.append(f"{path} / {leaf}")
                        i += 1
                        continue
                    if st == "":
                        i += 1
                        continue
                    break
            continue
        i += 1
    seen: set[str] = set()
    out: list[str] = []
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def _norm_anchor_text(s: str) -> str:
    """弱化标点/空白差异，便于胶片标题与文章要点对齐。"""
    s = re.sub(r"[\s:：，,、;；.．。]+", "", s)
    return s


def _score_anchor_candidate(title: str, speaker_notes: str, path: str) -> int:
    """粗粒度重叠分：子串命中 > 叶标题命中 > 字集合交。"""
    blob = _norm_anchor_text(f"{title}\n{speaker_notes}")
    p = _norm_anchor_text(path)
    if not blob or not p:
        return 0
    if p in blob or blob in p:
        return 100 + min(len(p), len(blob))
    leaf = path.split(" / ")[-1] if path else ""
    leaf_n = _norm_anchor_text(leaf)
    if leaf_n and (leaf_n in blob or blob in leaf_n):
        return 50 + len(leaf_n)
    sb, lp = set(blob), set(leaf_n)
    return len(sb & lp)


def _article_anchor_for_slide(
    title: str,
    speaker_notes: str,
    candidates: list[str],
) -> dict[str, str]:
    """返回符合 schema 的 article_anchor（仅 heading_path ± section_id）。"""
    best_path = ""
    best_score = 0
    for path in candidates:
        sc = _score_anchor_candidate(title, speaker_notes, path)
        if sc > best_score:
            best_score = sc
            best_path = path
    if best_score >= 50:
        anchor: dict[str, str] = {"heading_path": best_path}
        anchor["section_id"] = "sec-" + hashlib.sha256(best_path.encode("utf-8")).hexdigest()[:12]
        return anchor
    if best_score >= 8:
        return {
            "heading_path": f"(weak-anchor) {best_path}",
            "section_id": "sec-" + hashlib.sha256(best_path.encode("utf-8")).hexdigest()[:12],
        }
    return {"heading_path": f"(auto-by-slide-title) {title[:200]}"}


def _parse_pdf_page_extract_md(text: str) -> dict[int, str]:
    """从 bootstrap 生成的 md 中解析「第 N 页」块内 ``` 代码块文本。"""
    out: dict[int, str] = {}
    for m in re.finditer(r"^## 第 (\d+) 页[^\n]*\n\n```\n", text, re.MULTILINE):
        page = int(m.group(1))
        start = m.end()
        end = text.find("\n```", start)
        if end == -1:
            continue
        out[page] = text[start:end].strip()
    return out


def _build_slides_deck_led(
    slides_doc: dict[str, Any],
    extract_by_page: dict[int, str],
) -> list[dict[str, Any]]:
    slides = slides_doc.get("slides")
    if not isinstance(slides, list):
        raise ValueError("slides.json 缺少 slides 数组")
    out: list[dict[str, Any]] = []
    for s in slides:
        if not isinstance(s, dict):
            continue
        sid = s.get("slide_id")
        sn = s.get("slide_number")
        if not isinstance(sid, str) or not isinstance(sn, int):
            continue
        if not re.match(r"^S\d{2}$", sid):
            raise ValueError(
                f"deck_led 要求 slide_id 匹配 ^S\\d{{2}}$，当前为 {sid!r}；"
                "PDF 解读 run 使用 S01 格式。"
            )
        title = s.get("title")
        if not isinstance(title, str):
            title = ""
        speaker_notes = s.get("speaker_notes")
        sn_str = speaker_notes if isinstance(speaker_notes, str) else ""
        extract_text = extract_by_page.get(sn)
        if extract_text is None or not str(extract_text).strip():
            extract_text = sn_str
        if not str(extract_text).strip():
            raise ValueError(f"第 {sn} 页（{sid}）无摘录且无 speaker_notes，无法填 extract_text")
        row: dict[str, Any] = {
            "slide_id": sid,
            "title": title,
            "extract_text": str(extract_text).strip(),
        }
        if sn_str.strip():
            row["speaker_notes"] = sn_str.strip()
        ob = _optional_bullets(s)
        if ob is not None:
            row["bullets"] = ob
        out.append(row)
    out.sort(key=_slide_sort_key)
    return out


def _build_slides_article_led(
    slides_doc: dict[str, Any],
    extract_by_page: dict[int, str],
    *,
    article_anchor_candidates: list[str],
) -> list[dict[str, Any]]:
    slides = slides_doc.get("slides")
    if not isinstance(slides, list):
        raise ValueError("slides.json 缺少 slides 数组")
    out: list[dict[str, Any]] = []
    for s in slides:
        if not isinstance(s, dict):
            continue
        sid = s.get("slide_id")
        sn = s.get("slide_number")
        if not isinstance(sid, str) or not isinstance(sn, int):
            continue
        if not re.match(r"^S\d{2}$", sid):
            raise ValueError(
                f"article_led 要求 slide_id 匹配 ^S\\d{{2}}$，当前为 {sid!r}。"
            )
        title = s.get("title")
        if not isinstance(title, str):
            title = ""
        speaker_notes = s.get("speaker_notes")
        sn_str = speaker_notes if isinstance(speaker_notes, str) else ""
        extract_text = extract_by_page.get(sn)
        if extract_text is None or not str(extract_text).strip():
            extract_text = sn_str
        if not str(extract_text).strip():
            raise ValueError(f"第 {sn} 页（{sid}）无胶片摘录且无 speaker_notes")
        anchor = _article_anchor_for_slide(title, sn_str, article_anchor_candidates)
        row: dict[str, Any] = {
            "slide_id": sid,
            "title": title,
            "extract_text": str(extract_text).strip(),
            "article_anchor": anchor,
        }
        if sn_str.strip():
            row["speaker_notes"] = sn_str.strip()
        ob = _optional_bullets(s)
        if ob is not None:
            row["bullets"] = ob
        out.append(row)
    out.sort(key=_slide_sort_key)
    return out


def build_manifest(run_dir: Path, track: str) -> dict[str, Any]:
    run_dir = run_dir.resolve()
    slides_path = run_dir / "decks" / "slides.json"
    if not slides_path.is_file():
        raise FileNotFoundError(f"缺少 {slides_path}")

    slides_doc = _load_json(slides_path)
    narration_track = _resolve_track(run_dir, track)
    constraints = _constraints_from_run(run_dir)
    extract_by_page = _load_pdf_extract_by_slide_number(run_dir)

    deck_hash = slides_doc.get("deck_hash")
    if not isinstance(deck_hash, str) or len(deck_hash) != 64:
        raise ValueError("slides.json 缺少有效 deck_hash（64 位十六进制）")

    run_id = run_dir.name
    base: dict[str, Any] = {
        "schema_version": "1.0.0",
        "run_id": run_id,
        "narration_track": narration_track,
        "deck_hash_ref": deck_hash,
        "constraints": constraints,
    }

    if narration_track == "deck_led":
        base["slides"] = _build_slides_deck_led(slides_doc, extract_by_page)
        return base

    art_path = run_dir / "articles" / "article_release.md"
    if not art_path.is_file():
        raise FileNotFoundError(f"article_led 需要 {art_path}")
    art_sha = _sha256_file(art_path)
    base["article_release_sha256"] = art_sha
    art_text = art_path.read_text(encoding="utf-8")
    anchor_candidates = _parse_article_anchor_candidates(art_text)
    base["slides"] = _build_slides_article_led(
        slides_doc,
        extract_by_page,
        article_anchor_candidates=anchor_candidates,
    )
    return base


def _validate_schema(instance: dict[str, Any]) -> None:
    if jsonschema is None:
        raise RuntimeError("需要 jsonschema：pip install jsonschema")
    with SCHEMA_PATH.open(encoding="utf-8") as f:
        schema = json.load(f)
    jsonschema.validate(instance=instance, schema=schema)


def main() -> int:
    ap = argparse.ArgumentParser(description="组装 slide_llm_input_manifest.json 并做 schema 校验")
    ap.add_argument("--run-dir", type=Path, required=True, help="run 根目录")
    ap.add_argument(
        "--track",
        choices=("auto", "article", "deck"),
        default="auto",
        help="article=article_led，deck=deck_led，auto 读 run.yaml 或目录启发",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="只校验 stdout 打印 JSON，不写文件",
    )
    args = ap.parse_args()
    run_dir: Path = args.run_dir

    try:
        manifest = build_manifest(run_dir, args.track)
        _validate_schema(manifest)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    out_path = run_dir / "qc" / "slide_llm_input_manifest.json"
    text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    if args.dry_run:
        print(text)
        return 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
