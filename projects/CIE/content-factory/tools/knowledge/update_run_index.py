#!/usr/bin/env python3
"""Update cross-run knowledge index from completed run."""

from __future__ import annotations

import argparse
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone


def load_run_data(run_dir: Path) -> dict:
    """Extract key information from a completed run."""
    
    run_data = {
        "run_id": run_dir.name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "themes": [],
        "domain": "",
        "rating": {
            "overall": 0.0,
            "article": 0,
            "deck": 0,
            "video": 0,
            "comments": []
        },
        "key_learnings": [],
        "assets": {},
        "artifacts": {},
        "tags": []
    }
    
    # Load run.yaml for domain
    run_yaml = run_dir / "run.yaml"
    if run_yaml.exists():
        import yaml
        config = yaml.safe_load(run_yaml.read_text(encoding="utf-8"))
        run_data["domain"] = config.get("domain", "")
    
    # Load state.json for completion status
    state_json = run_dir / "state.json"
    if state_json.exists():
        state = json.loads(state_json.read_text(encoding="utf-8"))
        # Check if all stages completed
        completed = state.get("completed", [])
        if set(completed) >= {"A", "B", "C", "D", "E", "F", "G", "H"}:
            run_data["rating"]["overall"] = 5.0
    
    # Load human feedback
    feedback_json = run_dir / "qc" / "human_feedback.json"
    if feedback_json.exists():
        feedback = json.loads(feedback_json.read_text(encoding="utf-8"))
        entries = feedback.get("feedback_entries", [])
        if entries:
            ratings = [e.get("rating", 0) for e in entries if e.get("rating")]
            comments = [e.get("comment", "") for e in entries if e.get("comment")]
            if ratings:
                run_data["rating"]["overall"] = sum(ratings) / len(ratings)
            run_data["rating"]["comments"] = comments[:3]  # Top 3 comments
    
    # Load asset manifest for workflow info
    manifest_json = run_dir / "assets" / "asset_manifest.json"
    if manifest_json.exists():
        manifest = json.loads(manifest_json.read_text(encoding="utf-8"))
        render_profile = manifest.get("render_source_profile", "")
        run_data["assets"]["photography_workflow"] = "comfyui_qwen_image" if "comfyui" in render_profile.lower() else "cursor_generate_image"
        run_data["assets"]["photography_style"] = render_profile
        
        # Extract tags from assets
        assets = manifest.get("assets", [])
        if any("realistic" in a.get("style", "").lower() for a in assets):
            run_data["tags"].append("写实风格")
        if any("ComfyUI" in a.get("source", "") for a in assets):
            run_data["tags"].append("ComfyUI")
    
    # Check for photography storyboard
    photo_storyboard = run_dir / "storyboards" / "storyboard_photography.json"
    if photo_storyboard.exists():
        run_data["tags"].append("美食摄影")
        run_data["artifacts"]["storyboard_photography"] = f"runs/{run_dir.name}/storyboards/storyboard_photography.json"
    
    # Extract key learnings from README
    readme = run_dir / "README.md"
    if readme.exists():
        content = readme.read_text(encoding="utf-8")
        if "ComfyUI" in content and "EmptySD3LatentImage" in content:
            run_data["key_learnings"].append("ComfyUI Qwen Image 正确工作流：CLIPLoader + VAELoader + CheckpointLoader + EmptySD3LatentImage")
        if "摄影提示词" in content:
            run_data["key_learnings"].append("摄影提示词结构：Professional + 主体 + 灯光 + 构图 + 色彩 + 8k")
        if "concat" in content.lower():
            run_data["key_learnings"].append("口播 concat 去静音：使用 prepare_compose_audio.py concat 而非 pad-tts")
    
    # Store artifact paths
    run_data["artifacts"]["asset_manifest"] = f"runs/{run_dir.name}/assets/asset_manifest.json"
    run_data["artifacts"]["human_feedback"] = f"runs/{run_dir.name}/qc/human_feedback.json"
    
    return run_data


def update_index(repo_root: Path, run_dir: Path, index_path: Path | None = None):
    """Update run index with new run data."""
    
    if index_path is None:
        index_path = repo_root / "memory" / "run_index.json"
    
    # Load existing index or create new
    if index_path.exists():
        index = json.loads(index_path.read_text(encoding="utf-8"))
    else:
        index = {
            "version": "1.0",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "runs": [],
            "statistics": {}
        }
    
    # Load new run data
    run_data = load_run_data(run_dir)
    
    # Check if run already exists (by run_id)
    existing_ids = {r["run_id"] for r in index["runs"]}
    if run_data["run_id"] in existing_ids:
        print(f"⚠️  Run {run_data['run_id']} already exists in index, skipping...")
        return
    
    # Append new run
    index["runs"].append(run_data)
    index["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # Update statistics
    index["statistics"] = {
        "total_runs": len(index["runs"]),
        "avg_rating": sum(r["rating"]["overall"] for r in index["runs"]) / len(index["runs"]) if index["runs"] else 0,
        "most_used_workflow": max(set(r["assets"].get("photography_workflow", "unknown") for r in index["runs"]), key=[r["assets"].get("photography_workflow", "unknown") for r in index["runs"]].count) if index["runs"] else "unknown",
        "most_used_style": max(set(r["assets"].get("photography_style", "unknown") for r in index["runs"]), key=[r["assets"].get("photography_style", "unknown") for r in index["runs"]].count) if index["runs"] else "unknown",
        "common_tags": list(set(tag for r in index["runs"] for tag in r.get("tags", [])))[:5]
    }
    
    # Save index
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    
    print(f"✓ Run index updated: {index_path}")
    print(f"  Total runs: {index['statistics']['total_runs']}")
    print(f"  Average rating: {index['statistics']['avg_rating']:.2f}")
    print(f"  New run: {run_data['run_id']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Update cross-run knowledge index")
    ap.add_argument("--run-dir", required=True, help="Run directory to process")
    ap.add_argument("--repo-root", default=None, help="Repository root (default: auto-detect)")
    ap.add_argument("--index-path", default=None, help="Index file path (default: memory/run_index.json)")
    args = ap.parse_args()
    
    run_dir = Path(args.run_dir).resolve()
    
    if args.repo_root:
        repo_root = Path(args.repo_root).resolve()
    else:
        # Auto-detect: go up from run_dir to content-factory
        repo_root = run_dir.parent.parent
    
    index_path = Path(args.index_path) if args.index_path else None
    
    update_index(repo_root, run_dir, index_path)
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
