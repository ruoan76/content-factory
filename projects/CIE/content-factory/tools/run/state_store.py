#!/usr/bin/env python3
"""State persistence with optimistic version checks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_state_if_version_matches(state_path: Path, expected_version: int, new_state: dict[str, Any]) -> bool:
    if not state_path.exists():
        return False
    latest = load_json(state_path)
    latest_version = int(latest.get("state_version", 0) or 0)
    if latest_version != expected_version:
        return False
    new_state["state_version"] = expected_version + 1
    save_json(state_path, new_state)
    return True
