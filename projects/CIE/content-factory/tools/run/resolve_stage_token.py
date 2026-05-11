#!/usr/bin/env python3
"""Resolve stage token matching into deterministic gate flags."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


DEFAULT_NON_STANDARD_TOKENS = {"同意", "继续", "ok", "yes", "好的"}


def normalize_token(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


def is_non_standard_token(user_token: str) -> bool:
    return normalize_token(user_token) in DEFAULT_NON_STANDARD_TOKENS


def resolve_token(
    *,
    expected_token: str,
    user_token: str,
    red_blocking_stage: str,
    current_stage: str,
) -> dict[str, Any]:
    expected = normalize_token(expected_token)
    actual = normalize_token(user_token)

    if red_blocking_stage not in {"", "无", "—", "-"}:
        return {
            "token_matched": False,
            "next_stage_allowed": False,
            "gate_state": "blocked",
            "reason": "red_light_blocking",
        }

    if current_stage != "A前置门":
        # Outside startup gate, token resolution is non-blocking by design.
        return {
            "token_matched": True,
            "next_stage_allowed": True,
            "gate_state": "running",
            "reason": "non_startup_stage",
        }

    if is_non_standard_token(user_token):
        return {
            "token_matched": False,
            "next_stage_allowed": False,
            "gate_state": "pending_confirmation",
            "reason": "non_standard_token",
        }

    if expected and expected == actual:
        return {
            "token_matched": True,
            "next_stage_allowed": True,
            "gate_state": "ready_to_enter_A",
            "reason": "matched",
        }

    return {
        "token_matched": False,
        "next_stage_allowed": False,
        "gate_state": "pending_confirmation",
        "reason": "token_mismatch",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve stage token for startup gating")
    parser.add_argument("--expected-token", required=True)
    parser.add_argument("--user-token", required=True)
    parser.add_argument("--current-stage", default="A前置门")
    parser.add_argument("--red-blocking-stage", default="无")
    args = parser.parse_args()

    result = resolve_token(
        expected_token=args.expected_token,
        user_token=args.user_token,
        red_blocking_stage=args.red_blocking_stage,
        current_stage=args.current_stage,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
