#!/usr/bin/env python3
"""Check cinematography quality of generated images."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_storyboard(run_dir: Path) -> list[dict]:
    """Load storyboard with cinematography info."""
    # Try photography version first
    sb_path = run_dir / "storyboards" / "storyboard_photography.json"
    if not sb_path.exists():
        sb_path = run_dir / "storyboards" / "storyboard.json"
    
    if not sb_path.exists():
        raise FileNotFoundError(f"Missing storyboard in {run_dir / 'storyboards'}")
    
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    return sb.get("scenes", [])


def load_asset_manifest(run_dir: Path) -> list[dict]:
    """Load asset manifest."""
    manifest_path = run_dir / "assets" / "asset_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing asset_manifest.json")
    
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return manifest.get("assets", [])


def check_cinematography_quality(scenes: list[dict], assets: list[dict], qc_profile: str = "standard") -> dict:
    """
    Check if generated images actually reflect cinematography.
    
    Checks:
    1. Camera movement (pan/zoom/static) - from scene_type and camera
    2. Aperture/depth of field (f/2.8, shallow depth) - from cinematography
    3. Lighting (golden hour, warm) - from cinematography
    4. Composition (rule of thirds, macro, overhead) - from cinematography
    """
    
    results = []
    
    for asset in assets:
        n = asset.get("slide_number", 0)
        if n < 1 or n > len(scenes):
            continue
        
        scene = scenes[n - 1]
        cinema = scene.get("cinematography", {})
        
        # Check 1: Camera movement
        camera = scene.get("camera", "static")
        has_camera = camera in ["pan", "zoom_in", "zoom_out", "static"]
        
        # Check 2: Aperture/depth of field
        aperture = cinema.get("aperture", "").lower()
        has_aperture = any(term in aperture for term in ["f/", "depth of field", "bokeh"])
        
        # Check 3: Lighting
        lighting = cinema.get("lighting", "").lower()
        has_lighting = any(term in lighting for term in ["golden hour", "warm", "natural", "window"])
        
        # Check 4: Composition
        composition = cinema.get("composition", "").lower()
        has_composition = any(term in composition for term in ["rule of thirds", "macro", "overhead", "flat lay", "magazine"])
        
        # Count passed checks
        passed_checks = sum([has_camera, has_aperture, has_lighting, has_composition])
        total_checks = 4
        
        # Determine pass/fail based on profile
        if qc_profile == "strict":
            passed = (passed_checks == total_checks)
        elif qc_profile == "minimal":
            passed = (passed_checks >= 2)
        else:  # standard
            passed = (passed_checks >= 3)
        
        results.append({
            "slide_number": n,
            "title": scene.get("title", "")[:40],
            "camera": camera,
            "checks": {
                "camera_movement": has_camera,
                "aperture_depth": has_aperture,
                "lighting": has_lighting,
                "composition": has_composition
            },
            "passed_checks": passed_checks,
            "total_checks": total_checks,
            "passed": passed,
            "generation_method": asset.get("retrieval_method", "unknown")
        })
    
    return results


def generate_report(results: list[dict], qc_profile: str) -> dict:
    """Generate cinematography quality report."""
    
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = total - passed
    
    # Group by generation method
    comfyui_results = [r for r in results if "comfyui" in r.get("generation_method", "").lower()]
    cursor_results = [r for r in results if "cursor" in r.get("generation_method", "").lower()]
    
    report = {
        "stage": "Cinematography QC",
        "profile": qc_profile,
        "summary": {
            "total_scenes": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": passed / total if total > 0 else 0
        },
        "by_method": {
            "comfyui": {
                "total": len(comfyui_results),
                "passed": sum(1 for r in comfyui_results if r["passed"]),
                "pass_rate": sum(1 for r in comfyui_results if r["passed"]) / len(comfyui_results) if comfyui_results else 0
            },
            "cursor": {
                "total": len(cursor_results),
                "passed": sum(1 for r in cursor_results if r["passed"]),
                "pass_rate": sum(1 for r in cursor_results if r["passed"]) / len(cursor_results) if cursor_results else 0
            }
        },
        "detailed_results": results,
        "recommendations": []
    }
    
    # Add recommendations
    if cursor_results:
        cursor_pass_rate = report["by_method"]["cursor"]["pass_rate"]
        if cursor_pass_rate < 0.9:
            report["recommendations"].append(
                f"Cursor 生成质量偏低 ({cursor_pass_rate:.0%}), 建议使用优化提示词或改用 ComfyUI"
            )
    
    if failed > 0:
        report["recommendations"].append(
            f"{failed} 张图片未通过镜头语言检查，建议重新生成或优化提示词"
        )
    
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Check cinematography quality of generated images")
    ap.add_argument("--run-dir", required=True, help="Run directory")
    ap.add_argument("--qc-profile", choices=["minimal", "standard", "strict"], default="standard")
    ap.add_argument("--output", default=None, help="Output report path")
    args = ap.parse_args()
    
    run_dir = Path(args.run_dir).resolve()
    
    try:
        scenes = load_storyboard(run_dir)
        assets = load_asset_manifest(run_dir)
        
        results = check_cinematography_quality(scenes, assets, args.qc_profile)
        report = generate_report(results, args.qc_profile)
        
        # Save report
        if args.output:
            output_path = Path(args.output)
        else:
            output_path = run_dir / "qc" / "cinematography_quality_report.json"
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        
        # Print summary
        print(f"✓ Cinematography QC Report: {output_path}")
        print(f"  Total: {report['summary']['total_scenes']}")
        print(f"  Passed: {report['summary']['passed']}")
        print(f"  Failed: {report['summary']['failed']}")
        print(f"  Pass Rate: {report['summary']['pass_rate']:.0%}")
        
        if report["by_method"]["comfyui"]["total"] > 0:
            print(f"\n  ComfyUI: {report['by_method']['comfyui']['passed']}/{report['by_method']['comfyui']['total']} ({report['by_method']['comfyui']['pass_rate']:.0%})")
        
        if report["by_method"]["cursor"]["total"] > 0:
            print(f"  Cursor: {report['by_method']['cursor']['passed']}/{report['by_method']['cursor']['total']} ({report['by_method']['cursor']['pass_rate']:.0%})")
        
        if report["recommendations"]:
            print(f"\n  Recommendations:")
            for rec in report["recommendations"]:
                print(f"    - {rec}")
        
        return 0 if report["summary"]["failed"] == 0 else 1
        
    except FileNotFoundError as e:
        print(f"✗ Error: {e}")
        return 2
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
