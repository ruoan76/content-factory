"""Load config/qa/shared_opening_bans.yaml for qa_speaker_content + expression_diversity."""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


def repo_root_from_here() -> Path:
    return Path(__file__).resolve().parents[2]


def load_internal_process_leak_substrings(repo_root: Path | None = None) -> list[str]:
    """Substrings that should not appear in audience-facing **口播正文** (process/engineering jargon)."""
    root = repo_root or repo_root_from_here()
    path = root / "config" / "qa" / "shared_opening_bans.yaml"
    if yaml is None or not path.exists():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    if not isinstance(data, dict):
        return []
    raw = data.get("internal_process_leak_substrings")
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for x in raw:
        s = str(x).strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def load_extra_repeated_phrases(repo_root: Path | None = None) -> list[str]:
    """Returns deduped non-empty strings from YAML key repeated_template_phrases."""
    root = repo_root or repo_root_from_here()
    path = root / "config" / "qa" / "shared_opening_bans.yaml"
    if yaml is None or not path.exists():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    if not isinstance(data, dict):
        return []
    raw = data.get("repeated_template_phrases")
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for x in raw:
        s = str(x).strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out
