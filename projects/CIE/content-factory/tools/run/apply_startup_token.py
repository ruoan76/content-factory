#!/usr/bin/env python3
"""Apply startup token resolution directly to 启动确认卡.md."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run.resolve_stage_token import resolve_token


KEY_RE = re.compile(r"^([^:\n]{1,80}):\s*(.*?)\s*$")


def read_card_map(card_path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    for line in card_path.read_text(encoding="utf-8").splitlines():
        m = KEY_RE.match(line.strip())
        if not m:
            continue
        data[m.group(1).strip()] = m.group(2).strip()
    return data


def upsert_key(lines: list[str], key: str, value: str) -> list[str]:
    pattern = re.compile(rf"^{re.escape(key)}:\s*.*$")
    replaced = False
    out: list[str] = []
    for line in lines:
        if pattern.match(line.strip()):
            out.append(f"{key}: {value}")
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append(f"{key}: {value}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply startup token to card gate fields")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--user-token", required=True)
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    card_path = run_dir / "启动确认卡.md"
    if not card_path.exists():
        raise SystemExit(f"启动确认卡不存在: {card_path}")

    data = read_card_map(card_path)
    resolved = resolve_token(
        expected_token=data.get("下一阶段触发口令", ""),
        user_token=args.user_token,
        red_blocking_stage=data.get("红灯阻塞阶段", "无"),
        current_stage=data.get("当前阶段", "A前置门"),
    )

    lines = card_path.read_text(encoding="utf-8").splitlines()
    lines = upsert_key(lines, "本次推进口令", args.user_token.strip())
    lines = upsert_key(lines, "token_matched", str(resolved["token_matched"]).lower())
    lines = upsert_key(lines, "next_stage_allowed", str(resolved["next_stage_allowed"]).lower())
    lines = upsert_key(lines, "gate_state", str(resolved["gate_state"]))
    card_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
