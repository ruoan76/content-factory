#!/usr/bin/env python3
"""Validate runs/<id>/启动确认卡.md with JSON schema and gate rules."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import jsonschema

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.run.resolve_stage_token import resolve_token

SCHEMA_PATH = REPO_ROOT / "skills" / "_shared" / "schemas" / "startup_card.schema.json"

# Key-value rows only; ignore headings/list items.
KEY_VALUE_RE = re.compile(r"^([^\-#\|\[\]\n][^:\n]{0,80}):\s*(.*?)\s*$")
EMPTY_VALUES = {"", "（空）", "(空)", "待定", "TBD"}


def parse_startup_card(card_path: Path) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for raw_line in card_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = KEY_VALUE_RE.match(line)
        if not match:
            continue
        key = match.group(1).strip()
        value = match.group(2).strip()
        parsed[key] = value
    return parsed


def validate_gate_logic(data: dict[str, str]) -> list[str]:
    errors: list[str] = []
    gate_state = data.get("gate_state", "")
    token_matched = data.get("token_matched", "")
    next_stage_allowed = data.get("next_stage_allowed", "")
    current_stage = data.get("当前阶段", "")
    red_block = data.get("红灯阻塞阶段", "")

    if gate_state == "ready_to_enter_A":
        if token_matched != "true" or next_stage_allowed != "true":
            errors.append("gate_state=ready_to_enter_A 时 token_matched 与 next_stage_allowed 必须均为 true")

    if current_stage == "A前置门":
        if gate_state != "ready_to_enter_A" and next_stage_allowed == "true":
            errors.append("当前阶段为 A前置门 时，next_stage_allowed=true 仅允许在 gate_state=ready_to_enter_A 下出现")

    if red_block not in {"无", "—", "-"} and next_stage_allowed == "true":
        errors.append("存在红灯阻塞阶段时，next_stage_allowed 不能为 true")

    provided_token = data.get("本次推进口令", "").strip()
    if provided_token:
        resolved = resolve_token(
            expected_token=data.get("下一阶段触发口令", ""),
            user_token=provided_token,
            red_blocking_stage=red_block or "无",
            current_stage=current_stage or "A前置门",
        )
        if str(resolved["token_matched"]).lower() != token_matched:
            errors.append("token_matched 与口令判定器结果不一致")
        if str(resolved["next_stage_allowed"]).lower() != next_stage_allowed:
            errors.append("next_stage_allowed 与口令判定器结果不一致")
        if resolved["gate_state"] != gate_state:
            errors.append("gate_state 与口令判定器结果不一致")

    duration_enum = data.get("视频目标时长秒", "")
    duration_num = data.get("目标视频时长秒", "")
    enum_to_seconds = {"<=60s": "60", "180s": "180", "300s": "300", ">=600s": "600"}
    if duration_num and duration_enum in enum_to_seconds:
        if enum_to_seconds[duration_enum] != duration_num:
            errors.append("视频目标时长秒 与 目标视频时长秒 不一致")

    return errors


def validate_startup_card(run_dir: Path) -> dict[str, Any]:
    card_path = run_dir / "启动确认卡.md"
    result: dict[str, Any] = {
        "passed": False,
        "card_path": card_path.as_posix(),
        "schema_path": SCHEMA_PATH.as_posix(),
        "errors": [],
        "missing_fields": [],
    }
    if not card_path.exists():
        result["errors"] = ["启动确认卡.md not found"]
        return result
    if not SCHEMA_PATH.exists():
        result["errors"] = [f"schema not found: {SCHEMA_PATH.as_posix()}"]
        return result

    data = parse_startup_card(card_path)
    result["parsed"] = data

    required_fields = json.loads(SCHEMA_PATH.read_text(encoding="utf-8")).get("required", [])
    missing = [f for f in required_fields if not data.get(f) or data.get(f) in EMPTY_VALUES]
    result["missing_fields"] = missing
    if missing:
        result["errors"].append(f"missing_or_empty_fields: {', '.join(missing)}")

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    try:
        jsonschema.validate(instance=data, schema=schema)
    except jsonschema.ValidationError as exc:
        result["errors"].append(f"schema_error: {exc.message}")

    logic_errors = validate_gate_logic(data)
    if logic_errors:
        result["errors"].extend(logic_errors)

    result["passed"] = len(result["errors"]) == 0
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate startup card")
    parser.add_argument("--run-dir", required=True, help="Path to runs/<run_id>")
    parser.add_argument("--report", default=None, help="Optional output json report path")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    report_path = Path(args.report).resolve() if args.report else run_dir / "qc" / "startup_card_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)

    result = validate_startup_card(run_dir)
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
