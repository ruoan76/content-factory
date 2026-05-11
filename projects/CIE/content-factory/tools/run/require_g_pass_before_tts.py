#!/usr/bin/env python3
"""Run full G-stage qa_gate before TTS，避免口播审美/格式问题被 F 技术项掩盖。

用法（建议写进 shell/Makefile，与 batch_generate 串联）::

    python tools/run/require_g_pass_before_tts.py --run-dir runs/<run_id> \\
      && python tools/tts/batch_generate.py --run-id <run_id>

    # 或只给 run_id（等价于 runs/<run_id>）::
    python tools/run/require_g_pass_before_tts.py --run-id <run_id> && ...

等价于 ``python tools/qa_gate.py --run-dir ... --stage G``；G 未通过时除 qa_gate
退出码 **1** 外，本脚本在 **前置条件不满足**（目录不存在、无口播稿）时退出 **2**。
失败时 stderr 提示修复入口（见 docs/workflows/content-production-safe-execution.md §7）。

若口播来自 **G-semantic**（``slide_llm_narrate.py``），须先将语义稿安装到 **``decks/speaker_script.md``**
（例如该脚本的 ``--install-to-decks``，或手工复制/合并）；本脚本**不**读取 ``qc/speaker_script_semantic_*.md``。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _resolve_run_dir(run_dir: str | None, run_id: str | None) -> Path:
    if run_id:
        return (REPO_ROOT / "runs" / run_id.strip()).resolve()
    assert run_dir is not None
    p = Path(run_dir).expanduser()
    if not p.is_absolute():
        p = (REPO_ROOT / p).resolve()
    else:
        p = p.resolve()
    return p


def main() -> int:
    parser = argparse.ArgumentParser(description="TTS 前强制跑 qa_gate --stage G")
    loc = parser.add_mutually_exclusive_group(required=True)
    loc.add_argument("--run-dir", help="run 目录（相对仓库根或绝对路径）")
    loc.add_argument("--run-id", help="run 目录名，等价于 runs/<run_id>")
    parser.add_argument(
        "--profile",
        choices=["minimal", "standard", "strict"],
        default=None,
        help="传给 qa_gate（口播审美仍以 run.yaml / defaults 的 speaker_aesthetic_profile 为主）",
    )
    args = parser.parse_args()
    run_dir = _resolve_run_dir(args.run_dir, args.run_id)

    if not run_dir.is_dir():
        print(f"[require_g_pass_before_tts] 不是有效目录: {run_dir}", file=sys.stderr)
        return 2
    speaker = run_dir / "decks" / "speaker_script.md"
    if not speaker.is_file():
        print(
            f"[require_g_pass_before_tts] 缺少口播真源: {speaker}（请先撰写 G 阶段产物）",
            file=sys.stderr,
        )
        return 2

    cmd = [
        sys.executable,
        str(REPO_ROOT / "tools" / "qa_gate.py"),
        "--run-dir",
        str(run_dir),
        "--stage",
        "G",
    ]
    if args.profile:
        cmd.extend(["--profile", args.profile])

    proc = subprocess.run(cmd, cwd=str(REPO_ROOT))
    if proc.returncode != 0:
        print(
            "\n[G 未通过] 禁止进入 TTS。请阅读 qc/G_speaker_content_report.json 与 "
            "docs/workflows/content-production-safe-execution.md §7（检测—修复—复检—沉淀）。\n",
            file=sys.stderr,
        )
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
