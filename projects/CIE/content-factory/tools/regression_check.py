#!/usr/bin/env python3
"""
回归测试工具（调试/回归用途，非正式执行器）

用途：
- 修改 skills/ 后验证全流程是否正常
- 校验 schema 合规性、时长、哈希稳定性
- 输出 regression_report.json

注意：
- 本工具不进入正式编排流程，仅辅助验证
- 不修改 state.json / manifest.json 等运行状态
- 回归报告写入 runs/<id>/qc/regression_report.json
"""

import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone


def load_json(path: Path) -> dict:
    """加载 JSON 文件"""
    return json.loads(path.read_text(encoding='utf-8'))


def sha256_file(path: Path) -> str:
    """计算文件 SHA256"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_schema_compliance(run_dir: Path) -> dict:
    """校验产物 schema 合规性"""
    results = {
        "passed": True,
        "checks": []
    }
    
    # 检查关键文件是否存在
    required_files = [
        "articles/article.json",
        "decks/slides.json",
        "storyboards/storyboard.json",
        "video/captions.srt",
        "video/video_manifest.json",
        "decks/speaker_script.md",
        "video/final_output.mp4",
    ]
    optional_files = [
        "video/tts_alignment.json",
        "video/captions_mobile.srt",
        "video/final_output_mobile.mp4",
    ]
    
    for rel_path in required_files:
        full_path = run_dir / rel_path
        exists = full_path.exists()
        results["checks"].append({
            "file": rel_path,
            "exists": exists,
            "passed": exists
        })
        if not exists:
            results["passed"] = False

    for rel_path in optional_files:
        full_path = run_dir / rel_path
        results["checks"].append({
            "file": rel_path,
            "exists": full_path.exists(),
            "passed": True,
            "optional": True,
        })

    return results


def validate_durations(run_dir: Path) -> dict:
    """校验时长合理性（音频/视频）"""
    results = {
        "passed": True,
        "checks": []
    }
    
    align_path = run_dir / "video" / "tts_alignment.json"
    total_duration = 0.0
    if align_path.exists():
        try:
            data = load_json(align_path)
            total_duration = float(data.get("total_duration_sec", 0) or 0)
        except Exception:
            total_duration = 0.0
    if total_duration <= 0:
        cap = run_dir / "video" / "captions.srt"
        if cap.exists():
            blocks = [b.strip() for b in cap.read_text(encoding="utf-8").split("\n\n") if b.strip()]

            def parse_ts(ts: str) -> float:
                h, m, sms = ts.split(":")
                s, ms = sms.split(",")
                return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

            for b in blocks:
                lines = b.splitlines()
                if len(lines) >= 2 and "-->" in lines[1]:
                    _a, b_time = [x.strip() for x in lines[1].split("-->")]
                    total_duration += parse_ts(b_time) - parse_ts(_a)

    if total_duration > 0:
        sb_path = run_dir / "storyboards" / "storyboard.json"
        lo, hi = 150.0, 240.0
        if sb_path.exists():
            try:
                tgt = float(load_json(sb_path).get("target_duration_sec", 0) or 0)
                if tgt > 0:
                    drift = max(30.0, tgt * 0.12)
                    lo, hi = tgt - drift, tgt + drift
            except Exception:
                pass
        ok = lo <= total_duration <= hi
        results["checks"].append({
            "metric": "timeline_total_duration_sec",
            "value": round(total_duration, 2),
            "target_range": (lo, hi),
            "passed": ok,
        })
        if not ok:
            results["passed"] = False

    return results


def validate_hashes(run_dir: Path, manifest: dict) -> dict:
    """校验哈希稳定性"""
    results = {
        "passed": True,
        "checks": []
    }
    
    # 检查 manifest 中记录的文件哈希是否匹配
    for file_key, file_info in manifest.get('files', {}).items():
        rel_path = file_info['path']
        full_path = run_dir / rel_path
        if full_path.exists():
            current_hash = sha256_file(full_path)
            recorded_hash = file_info.get("sha256") or file_info.get("hash")
            matches = current_hash == recorded_hash if recorded_hash else True
            results["checks"].append({
                "file": file_key,
                "current_hash": current_hash[:10] + "...",
                "recorded_hash": recorded_hash[:10] + "..." if recorded_hash else None,
                "matches": matches,
                "passed": matches
            })
            if not matches:
                results["passed"] = False
        else:
            results["checks"].append({
                "file": file_key,
                "exists": False,
                "passed": False
            })
            results["passed"] = False
    
    return results


def run_regression(benchmark_run: str = "examples/model-first-sample") -> dict:
    """
    执行回归测试
    
    Args:
        benchmark_run: 基准 run ID，默认使用 model-first-sample
    
    Returns:
        regression_report dict
    """
    base_dir = Path(__file__).parent.parent
    benchmark_dir = base_dir / "runs" / benchmark_run
    
    if not benchmark_dir.exists():
        return {
            "passed": False,
            "error": f"Benchmark run not found: {benchmark_run}",
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
    
    # 加载基准 manifest
    benchmark_manifest = load_json(benchmark_dir / "manifest.json")
    benchmark_state = load_json(benchmark_dir / "state.json")
    
    # 执行校验
    schema_result = validate_schema_compliance(benchmark_dir)
    duration_result = validate_durations(benchmark_dir)
    hash_result = validate_hashes(benchmark_dir, benchmark_manifest)
    
    # 生成报告
    report = {
        "run_id": benchmark_run,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "passed": all([
            schema_result["passed"],
            duration_result["passed"],
            hash_result["passed"]
        ]),
        "checks": {
            "schema_compliance": schema_result,
            "durations": duration_result,
            "hashes": hash_result
        },
        "summary": {
            "total_checks": len(schema_result["checks"]) + len(duration_result["checks"]) + len(hash_result["checks"]),
            "passed_checks": sum(1 for c in schema_result["checks"] if c["passed"]) +
                            sum(1 for c in duration_result["checks"] if c["passed"]) +
                            sum(1 for c in hash_result["checks"] if c["passed"]),
            "failed_checks": sum(1 for c in schema_result["checks"] if not c["passed"]) +
                            sum(1 for c in duration_result["checks"] if not c["passed"]) +
                            sum(1 for c in hash_result["checks"] if not c["passed"])
        },
        "note": "本工具为调试/回归用途，不进入正式编排流程"
    }
    
    # 写入报告
    qc_dir = benchmark_dir / "qc"
    qc_dir.mkdir(exist_ok=True)
    report_path = qc_dir / "regression_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    
    return report


if __name__ == "__main__":
    import sys
    benchmark = sys.argv[1] if len(sys.argv) > 1 else "examples/model-first-sample"
    report = run_regression(benchmark)
    
    print(f"Regression test for: {report.get('run_id', 'unknown')}")
    print(f"Generated at: {report['generated_at']}")
    print(f"Overall: {'✅ PASSED' if report['passed'] else '❌ FAILED'}")
    print(f"Checks: {report['summary']['passed_checks']}/{report['summary']['total_checks']} passed")
    
    if not report['passed']:
        print("\nFailed checks:")
        for category, result in report['checks'].items():
            if not result['passed']:
                print(f"  - {category}:")
                for check in result['checks']:
                    if not check['passed']:
                        print(f"    - {check.get('file', check.get('metric', 'unknown'))}")
    
    print(f"\nReport saved to: runs/{report.get('run_id', 'unknown')}/qc/regression_report.json")
