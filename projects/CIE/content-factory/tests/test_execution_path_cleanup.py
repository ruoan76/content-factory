import subprocess
import sys
from pathlib import Path
import json

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import qa_gate
from tools.qc.check_narration_foundation import check_narration_foundation
from tools.run import startup_gate
from tools.video import config_resolver
from tools.video import render as video_render
from tools.video import qa_video as qa_video_mod
from tools.acceptance import week1_acceptance as week1_acc


def _ok_completed(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=args, returncode=0, stdout="", stderr="")


def test_startup_gate_skips_redundant_validate_step(monkeypatch, tmp_path):
    run_dir = tmp_path / "runs" / "demo"
    run_dir.mkdir(parents=True)
    calls: list[list[str]] = []

    def fake_run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
        calls.append(cmd)
        return _ok_completed(cmd)

    monkeypatch.setattr(startup_gate, "run_cmd", fake_run_cmd)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "startup_gate.py",
            "--run-dir",
            str(run_dir),
            "--user-token",
            "继续",
        ],
    )

    assert startup_gate.main() == 0
    assert len(calls) == 2
    assert calls[0][1].endswith("apply_startup_token.py")
    assert calls[1][1].endswith("qa_gate.py")


def test_g_gate_does_not_require_storyboard_before_e(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "speaker_script.md").write_text("placeholder", encoding="utf-8")

    monkeypatch.setattr(
        qa_gate,
        "check_speaker_script_format",
        lambda _: {"name": "qa.speaker_script", "passed": True, "report": "ok"},
    )
    monkeypatch.setattr(qa_gate, "run_content_integrity_check", lambda *_: None)
    monkeypatch.setattr(qa_gate, "run_speaker_content_check", lambda *_: None)

    def fail_if_called(_run_dir: Path):
        raise AssertionError("G gate should not evaluate cross-layer storyboard logic before E")

    monkeypatch.setattr("tools.qa.check_content_flow.check_three_layer_logic", fail_if_called)

    result = qa_gate.gate(run_dir, "G", None)

    assert result["passed"] is True
    assert [check["name"] for check in result["checks"]] == ["qa.speaker_script"]


def test_required_missing_artifact_blocks_integrity_check(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    results = {"checks": []}

    monkeypatch.setattr(
        qa_gate,
        "load_content_integrity_map",
        lambda: {
            "G": {
                "artifact": "decks/speaker_script.md",
                "profile": "script",
                "report": "qc/G_integrity_report.json",
                "required": "true",
            }
        },
    )

    qa_gate.run_content_integrity_check(run_dir, "G", results)

    assert len(results["checks"]) == 1
    check = results["checks"][0]
    assert check["name"] == "qa.content_integrity.g"
    assert check["passed"] is False
    assert "artifact not found" in check["details"]["reason"]


def test_d_and_e_no_longer_use_markdown_content_integrity(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    calls: list[str] = []

    def fake_run_content_integrity_check(_run_dir, stage_name, _results):
        calls.append(stage_name)

    monkeypatch.setattr(qa_gate, "run", lambda *_: _ok_completed([]))
    monkeypatch.setattr(qa_gate, "run_content_integrity_check", fake_run_content_integrity_check)
    monkeypatch.setattr(qa_gate, "load_json", lambda *_: {"passed": True})
    monkeypatch.setattr(
        qa_gate,
        "check_speaker_script_format",
        lambda _: {"name": "qa.speaker_script", "passed": True, "report": "ok"},
    )
    monkeypatch.setattr("tools.qa.check_content_flow.check_three_layer_logic", lambda _: [])

    qa_gate.gate(run_dir, "D", None)
    qa_gate.gate(run_dir, "E", None)

    assert calls == []


def test_content_flow_warn_mode_for_demo_runs(monkeypatch, tmp_path):
    run_dir = tmp_path / "demo"
    run_dir.mkdir(parents=True)
    (run_dir / "run.yaml").write_text('run_id: "demo_run"\n', encoding="utf-8")

    monkeypatch.setattr(qa_gate, "run", lambda *_: _ok_completed([]))
    monkeypatch.setattr(qa_gate, "load_json", lambda *_: {"passed": True})
    monkeypatch.setattr(qa_gate, "run_content_integrity_check", lambda *_: None)
    monkeypatch.setattr("tools.qa.check_content_flow.check_three_layer_logic", lambda _: ["issue-1"])

    result = qa_gate.gate(run_dir, "E", None)
    flow_checks = [c for c in result["checks"] if c["name"] == "qa.content_flow"]

    assert len(flow_checks) == 1
    assert flow_checks[0]["passed"] is True
    assert flow_checks[0]["details"]["mode"] == "warn"
    assert flow_checks[0]["details"].get("content_flow_gate") == "block"


def test_content_flow_warn_via_run_yaml_gate(tmp_path, monkeypatch):
    run_dir = tmp_path / "prod_warn"
    run_dir.mkdir(parents=True)
    (run_dir / "run.yaml").write_text(
        'run_id: "2026-05-07_tobacco-llm-exchange-pdf"\n'
        "qa:\n"
        "  content_flow_gate: warn\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(qa_gate, "run", lambda *_: _ok_completed([]))
    monkeypatch.setattr(qa_gate, "load_json", lambda *_: {"passed": True})
    monkeypatch.setattr(qa_gate, "run_content_integrity_check", lambda *_: None)
    monkeypatch.setattr("tools.qa.check_content_flow.check_three_layer_logic", lambda _: ["issue-1"])

    result = qa_gate.gate(run_dir, "E", None)
    flow_checks = [c for c in result["checks"] if c["name"] == "qa.content_flow"]

    assert len(flow_checks) == 1
    assert flow_checks[0]["passed"] is True
    assert flow_checks[0]["details"]["mode"] == "warn"
    assert flow_checks[0]["details"].get("content_flow_gate") == "warn"


def test_update_state_marks_stage_completed_on_pass(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    state_path = run_dir / "state.json"
    state_path.write_text(
        json.dumps(
            {
                "state_version": 1,
                "current_stage": "C",
                "completed": ["A", "B", "C"],
                "pending_tasks": [],
                "errors": [],
                "last_tick_result": {"tick_id": 2},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    qa_gate.update_state_with_gate_result(
        run_dir,
        {"stage": "D", "passed": True, "checks": [{"name": "qa.deck", "passed": True}]},
    )
    updated = json.loads(state_path.read_text(encoding="utf-8"))
    assert updated["current_stage"] == "D"
    assert "D" in updated["completed"]


def test_d_gate_can_fail_on_warnings_from_run_yaml(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    (run_dir / "run.yaml").write_text("qa:\n  deck:\n    fail_on_warnings: true\n", encoding="utf-8")

    monkeypatch.setattr(qa_gate, "run", lambda *_: _ok_completed([]))
    monkeypatch.setattr(
        qa_gate,
        "load_json",
        lambda path: {"passed": True, "warnings": ["w1"]} if str(path).endswith("D_report.json") else {"passed": True},
    )
    result = qa_gate.gate(run_dir, "D", None)
    checks = [c for c in result["checks"] if c["name"] == "qa.deck"]
    assert len(checks) == 1
    assert checks[0]["passed"] is False
    assert result["passed"] is False


def test_startup_card_does_not_regress_stage_on_lower_gate(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    card = run_dir / "启动确认卡.md"
    card.write_text(
        "[三万的写作项目 启动确认卡]\n当前阶段: G\n下一阶段触发口令: 进入 E 阶段\n本次推进口令: 进入 G 阶段\n",
        encoding="utf-8",
    )
    qa_gate.update_startup_card_stage(run_dir, {"stage": "D", "passed": True})
    txt = card.read_text(encoding="utf-8")
    assert "当前阶段: G" in txt
    assert "下一阶段触发口令: 进入 E 阶段" in txt


def test_manifest_update_deduplicates_legacy_keys(tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "decks").mkdir(parents=True)
    (run_dir / "decks" / "slides.json").write_text('{"deck_id":"x","deck_hash":"x","slides":[]}', encoding="utf-8")
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "D_report.json").write_text('{"passed": true}', encoding="utf-8")
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "run_id": "run",
                "files": {
                    "D.slides.json": {"path": "runs/run/decks/slides.json", "sha256": "old", "updated_at": "old"}
                },
                "last_successful_hashes": {},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    qa_gate.update_manifest_with_gate_result(run_dir, {"stage": "D", "passed": True})
    updated = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert "D.slides" in updated["files"]
    assert "D.slides.json" not in updated["files"]


def test_h_gate_passes_with_manifest_and_captions(tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "video").mkdir(parents=True)
    (run_dir / "video" / "video_manifest.json").write_text('{"ok":true}', encoding="utf-8")
    (run_dir / "video" / "captions.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nhi\n", encoding="utf-8")
    result = qa_gate.gate(run_dir, "H", None)
    checks = [c for c in result["checks"] if c["name"] == "qa.subtitle_alignment"]
    assert len(checks) == 1
    assert checks[0]["passed"] is True
    assert result["passed"] is True


def test_stage_artifact_paths_use_single_source_of_truth():
    assert "video/captions.srt" in qa_gate.stage_artifact_relpaths("H")
    assert qa_gate.manifest_key_for("D", "decks/slides.json") == "D.slides"


def test_f_gate_validate_mode_skips_render_dispatch(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    (run_dir / "storyboards").mkdir(parents=True)
    (run_dir / "storyboards" / "storyboard.json").write_text(
        '{"target_duration_sec": 1, "scenes": []}', encoding="utf-8"
    )
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "F_report.json").write_text('{"passed": true, "passed_all": true, "failed_profiles": []}', encoding="utf-8")
    calls: list[list[str]] = []

    def fake_run(cmd: list[str]) -> subprocess.CompletedProcess:
        calls.append(cmd)
        return _ok_completed(cmd)

    def fake_load_json(path: Path):
        if str(path).endswith("F_report.json"):
            return {"passed": True, "passed_all": True, "failed_profiles": []}
        return {"passed": True}

    monkeypatch.setattr(qa_gate, "run", fake_run)
    monkeypatch.setattr(qa_gate, "load_json", fake_load_json)

    result = qa_gate.gate(run_dir, "F", None, f_mode="validate")

    assert result["passed"] is True
    names = [check["name"] for check in result["checks"]]
    assert names == ["qa.narration_foundation", "qa.video_render_dispatch", "qa.video"]
    assert result["checks"][1]["details"]["mode"] == "validate"
    assert result["checks"][1]["details"]["skipped"] is True
    assert len(calls) == 1
    assert calls[0][1].endswith("qa_video.py")


def test_f_gate_execute_mode_runs_dispatch_before_video_qa(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    (run_dir / "storyboards").mkdir(parents=True)
    (run_dir / "storyboards" / "storyboard.json").write_text(
        '{"target_duration_sec": 1, "scenes": []}', encoding="utf-8"
    )
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "F_report.json").write_text('{"passed": true, "passed_all": true, "failed_profiles": []}', encoding="utf-8")
    calls: list[list[str]] = []

    def fake_run(cmd: list[str]) -> subprocess.CompletedProcess:
        calls.append(cmd)
        if cmd[1].endswith("render.py"):
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout='{"renderer":"compose","ok":true}', stderr="")
        return _ok_completed(cmd)

    def fake_load_json(path: Path):
        if str(path).endswith("F_report.json"):
            return {"passed": True, "passed_all": True, "failed_profiles": []}
        return {"passed": True}

    monkeypatch.setattr(qa_gate, "run", fake_run)
    monkeypatch.setattr(qa_gate, "load_json", fake_load_json)

    result = qa_gate.gate(run_dir, "F", None, f_mode="execute")

    assert result["passed"] is True
    names = [check["name"] for check in result["checks"]]
    assert names == ["qa.narration_foundation", "qa.video_render_dispatch", "qa.video"]
    assert result["checks"][1]["details"]["renderer"] == "compose"
    assert len(calls) == 2
    assert calls[0][1].endswith("render.py")
    assert calls[1][1].endswith("qa_video.py")


def test_asset_provider_prefers_video_namespace_and_records_conflict(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    defaults = tmp_path / "defaults.yaml"
    defaults.write_text(
        "video:\n  asset_provider: comfyui\nrender:\n  asset_provider: comfyui\n",
        encoding="utf-8",
    )
    (run_dir / "run.yaml").write_text(
        "video:\n  asset_provider: hyperframes_html_only\nrender:\n  asset_provider: comfyui\n",
        encoding="utf-8",
    )

    resolved = config_resolver.resolve_asset_provider_settings(run_dir, defaults_path=defaults)

    assert resolved["provider"] == "hyperframes_html_only"
    assert resolved["source"] == "video.asset_provider"
    assert resolved["conflict"] is True


def test_render_main_prefers_hyperframes_rescue_before_compose(monkeypatch, tmp_path, capsys):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    called = {"rescue": 0, "compose": 0}

    monkeypatch.setattr(video_render, "detect_run_dir", lambda *_: run_dir)
    monkeypatch.setattr(video_render, "resolve_renderer", lambda *_: "hyperframes")
    monkeypatch.setattr(
        video_render,
        "_hyperframes_backend",
        lambda *_a, **_k: (False, {}, "hyperframes failed"),
    )

    def fake_rescue(_run_dir):
        called["rescue"] += 1
        return True, {"status": "done", "output": "video/final_output.mp4"}, ""

    def fake_compose(_run_dir, _force, _keep_temp):
        called["compose"] += 1
        return True, {"status": "done", "output": "video/final_output.mp4"}, ""

    monkeypatch.setattr(video_render, "_hyperframes_salvage_fallback", fake_rescue)
    monkeypatch.setattr(video_render, "_compose_backend", fake_compose)
    monkeypatch.setattr(video_render, "update_runtime_state", lambda *_: {"current": "hyperframes"})
    monkeypatch.setattr(sys, "argv", ["render.py", "--run-dir", str(run_dir)])

    rc = video_render.main()
    out = json.loads(capsys.readouterr().out)

    assert rc == 0
    assert called["rescue"] == 1
    assert called["compose"] == 0
    assert out["renderer"] == "hyperframes"
    assert out["fallback_applied"] is True
    assert out["rescue_applied"] is True


def test_render_main_uses_compose_when_hyperframes_rescue_fails(monkeypatch, tmp_path, capsys):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    called = {"rescue": 0, "compose": 0}

    monkeypatch.setattr(video_render, "detect_run_dir", lambda *_: run_dir)
    monkeypatch.setattr(video_render, "resolve_renderer", lambda *_: "hyperframes")
    monkeypatch.setattr(
        video_render,
        "_hyperframes_backend",
        lambda *_a, **_k: (False, {}, "hyperframes failed"),
    )

    def fake_rescue(_run_dir):
        called["rescue"] += 1
        return False, {}, "rescue failed"

    def fake_compose(_run_dir, _force, _keep_temp):
        called["compose"] += 1
        return True, {"status": "done", "output": "video/final_output.mp4"}, ""

    monkeypatch.setattr(video_render, "_hyperframes_salvage_fallback", fake_rescue)
    monkeypatch.setattr(video_render, "_compose_backend", fake_compose)
    monkeypatch.setattr(video_render, "update_runtime_state", lambda *_: {"current": "compose"})
    monkeypatch.setattr(sys, "argv", ["render.py", "--run-dir", str(run_dir)])

    rc = video_render.main()
    out = json.loads(capsys.readouterr().out)

    assert rc == 0
    assert called["rescue"] == 1
    assert called["compose"] == 1
    assert out["renderer"] == "compose"
    assert out["fallback_applied"] is True
    assert out["rescue_applied"] is False


def test_render_main_emits_delivery_business_fields(monkeypatch, tmp_path, capsys):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)

    monkeypatch.setattr(video_render, "detect_run_dir", lambda *_: run_dir)
    monkeypatch.setattr(video_render, "resolve_renderer", lambda *_: "compose")
    monkeypatch.setattr(video_render, "_compose_backend", lambda *_: (True, {"status": "done"}, ""))
    monkeypatch.setattr(video_render, "update_runtime_state", lambda *_: {"current": "compose"})
    monkeypatch.setattr(sys, "argv", ["render.py", "--run-dir", str(run_dir)])

    rc = video_render.main()
    out = json.loads(capsys.readouterr().out)

    assert rc == 0
    assert out["delivery_status"] == "ready_to_publish"
    assert out["human_action_required"] is False
    assert out["fallback_chain"] == ["compose"]


def test_render_main_marks_needs_review_after_rescue(monkeypatch, tmp_path, capsys):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)

    monkeypatch.setattr(video_render, "detect_run_dir", lambda *_: run_dir)
    monkeypatch.setattr(video_render, "resolve_renderer", lambda *_: "hyperframes")
    monkeypatch.setattr(
        video_render,
        "_hyperframes_backend",
        lambda *_a, **_k: (False, {}, "hf failed"),
    )
    monkeypatch.setattr(video_render, "_hyperframes_salvage_fallback", lambda *_: (True, {"status": "done"}, ""))
    monkeypatch.setattr(video_render, "update_runtime_state", lambda *_: {"current": "hyperframes"})
    monkeypatch.setattr(sys, "argv", ["render.py", "--run-dir", str(run_dir)])

    rc = video_render.main()
    out = json.loads(capsys.readouterr().out)

    assert rc == 0
    assert out["delivery_status"] == "needs_review"
    assert out["human_action_required"] is True
    assert out["fallback_chain"] == ["hyperframes", "hyperframes_salvage"]


def test_publishability_blocked_when_audio_stream_missing(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "video").mkdir(parents=True)
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "storyboards").mkdir(parents=True)
    (run_dir / "storyboards" / "storyboard.json").write_text('{"target_duration_sec":10,"scenes":[]}', encoding="utf-8")
    (run_dir / "video" / "final_output.mp4").write_text("x", encoding="utf-8")
    (run_dir / "video" / "captions.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nhi\n", encoding="utf-8")

    monkeypatch.setattr(qa_video_mod, "load_merged_video_dict", lambda _: {"output_mode": "pc"})
    monkeypatch.setattr(
        qa_video_mod,
        "resolve_active_profiles",
        lambda _v: [{"id": "pc", "output_file": "video/final_output.mp4", "resolution": "1920x1080"}],
    )
    monkeypatch.setattr(qa_video_mod, "evaluate_visual_consistency", lambda *_: ({"mapping_coverage_ratio": 1.0, "missing_count": 0}, [], []))
    monkeypatch.setattr(qa_video_mod, "check_strict_both_mobile_assets", lambda *_args, **_kwargs: ([], [], []))
    monkeypatch.setattr(qa_video_mod, "_check_audio_padding_issues", lambda *_: {"has_padding": False, "padded_segments": 0, "total_segments": 0, "total_padded_sec": 0.0})
    monkeypatch.setattr(qa_video_mod, "parse_scene_slots_from_storyboard", lambda *_: [])
    monkeypatch.setattr(qa_video_mod, "ffprobe_duration", lambda *_: 1.0)
    monkeypatch.setattr(
        qa_video_mod,
        "run_cmd",
        lambda _cmd: subprocess.CompletedProcess(
            args=_cmd,
            returncode=0,
            stdout=json.dumps(
                {
                    "streams": [{"codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080}],
                    "format": {"duration": "10.0", "size": "1024"},
                }
            ),
            stderr="",
        ),
    )

    report, _audio = qa_video_mod.qa_video(run_dir, "standard")
    assert report["passed"] is False
    assert report["publishable"] is False
    assert report["delivery_risk_level"] == "high"
    assert "missing audio stream" in report["primary_issue"]


def test_publishability_flags_renderer_mismatch(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "video").mkdir(parents=True)
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "storyboards").mkdir(parents=True)
    (run_dir / "storyboards" / "storyboard.json").write_text('{"target_duration_sec":10,"scenes":[]}', encoding="utf-8")
    (run_dir / "run.yaml").write_text("video:\n  renderer: hyperframes\n", encoding="utf-8")
    (run_dir / "video" / "video_manifest.json").write_text('{"renderer":"compose"}', encoding="utf-8")
    (run_dir / "video" / "final_output.mp4").write_text("x", encoding="utf-8")
    (run_dir / "video" / "captions.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nhi\n", encoding="utf-8")

    monkeypatch.setattr(qa_video_mod, "_check_audio_source_and_freshness", lambda _rd: ({}, [], []))
    monkeypatch.setattr(qa_video_mod, "load_merged_video_dict", lambda _: {"output_mode": "pc"})
    monkeypatch.setattr(
        qa_video_mod,
        "resolve_active_profiles",
        lambda _v: [{"id": "pc", "output_file": "video/final_output.mp4", "resolution": "1920x1080"}],
    )
    monkeypatch.setattr(qa_video_mod, "evaluate_visual_consistency", lambda *_: ({"mapping_coverage_ratio": 1.0, "missing_count": 0}, [], []))
    monkeypatch.setattr(qa_video_mod, "check_strict_both_mobile_assets", lambda *_args, **_kwargs: ([], [], []))
    monkeypatch.setattr(qa_video_mod, "_check_audio_padding_issues", lambda *_: {"has_padding": False, "padded_segments": 0, "total_segments": 0, "total_padded_sec": 0.0})
    monkeypatch.setattr(qa_video_mod, "parse_scene_slots_from_storyboard", lambda *_: [])
    monkeypatch.setattr(qa_video_mod, "ffprobe_duration", lambda *_: 1.0)
    monkeypatch.setattr(qa_video_mod, "_sample_frame_luma", lambda *_: [40.0, 50.0, 45.0])
    monkeypatch.setattr(
        qa_video_mod,
        "run_cmd",
        lambda _cmd: subprocess.CompletedProcess(
            args=_cmd,
            returncode=0,
            stdout=json.dumps(
                {
                    "streams": [
                        {"codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080},
                        {"codec_type": "audio", "codec_name": "aac"},
                    ],
                    "format": {"duration": "10.0", "size": "1024"},
                }
            ),
            stderr="",
        ),
    )

    report, _audio = qa_video_mod.qa_video(run_dir, "standard")
    assert report["passed"] is True
    assert report["publishable"] is False
    assert report["delivery_risk_level"] == "medium"
    assert "renderer mismatch" in report["primary_issue"]


def test_f_gate_blocks_when_publishable_false_and_policy_enabled(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    (run_dir / "storyboards").mkdir(parents=True)
    (run_dir / "storyboards" / "storyboard.json").write_text(
        '{"target_duration_sec": 1, "scenes": []}', encoding="utf-8"
    )
    (run_dir / "run.yaml").write_text("qa:\n  video:\n    fail_on_unpublishable: true\n", encoding="utf-8")
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "F_report.json").write_text(
        json.dumps({"passed": True, "passed_all": True, "publishable": False, "primary_issue": "missing audio"}),
        encoding="utf-8",
    )

    monkeypatch.setattr(qa_gate, "run", lambda *_: _ok_completed([]))
    monkeypatch.setattr(qa_gate, "load_json", lambda path: json.loads(path.read_text(encoding="utf-8")))

    result = qa_gate.gate(run_dir, "F", None, f_mode="validate")
    checks = [c for c in result["checks"] if c["name"] == "qa.video"]
    assert len(checks) == 1
    assert checks[0]["passed"] is False
    assert checks[0]["details"]["reason"] == "qa.video.fail_on_unpublishable enabled"
    assert result["passed"] is False


def test_f_gate_warns_when_publishable_false_and_policy_disabled(monkeypatch, tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    (run_dir / "storyboards").mkdir(parents=True)
    (run_dir / "storyboards" / "storyboard.json").write_text(
        '{"target_duration_sec": 1, "scenes": []}', encoding="utf-8"
    )
    (run_dir / "qc").mkdir(parents=True)
    (run_dir / "qc" / "F_report.json").write_text(
        json.dumps({"passed": True, "passed_all": True, "publishable": False, "primary_issue": "missing audio"}),
        encoding="utf-8",
    )

    monkeypatch.setattr(qa_gate, "run", lambda *_: _ok_completed([]))
    monkeypatch.setattr(qa_gate, "load_json", lambda path: json.loads(path.read_text(encoding="utf-8")))

    result = qa_gate.gate(run_dir, "F", None, f_mode="validate")
    checks = [c for c in result["checks"] if c["name"] == "qa.video"]
    assert len(checks) == 1
    assert checks[0]["passed"] is True
    assert checks[0]["details"]["publishable"] is False
    assert result["passed"] is True


def test_week1_acceptance_report_aggregates_publishable_rate(monkeypatch, tmp_path):
    run_a = tmp_path / "run-a"
    run_b = tmp_path / "run-b"
    for rd in (run_a, run_b):
        (rd / "qc").mkdir(parents=True)
    (run_a / "qc" / "F_report.json").write_text(
        json.dumps({"passed": True, "publishable": True, "delivery_risk_level": "low", "primary_issue": "ok"}),
        encoding="utf-8",
    )
    (run_a / "qc" / "F_visual_quality_report.json").write_text(
        json.dumps({"overall_score": 0.8, "risk_level": "low", "warnings": []}),
        encoding="utf-8",
    )
    (run_b / "qc" / "F_report.json").write_text(
        json.dumps({"passed": True, "publishable": False, "delivery_risk_level": "medium", "primary_issue": "warn"}),
        encoding="utf-8",
    )
    (run_b / "qc" / "F_visual_quality_report.json").write_text(
        json.dumps({"overall_score": 0.4, "risk_level": "medium", "warnings": ["low layout diversity"]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(week1_acc, "_run_validate_all", lambda _rd: {"exit_code": 0, "qa_payload": {"passed": True}})

    report_out = tmp_path / "report.json"
    report = week1_acc.run_acceptance([run_a, run_b], report_out)

    assert report["total_runs"] == 2
    assert report["f_pass_rate"] == 1.0
    assert report["first_pass_publishable_rate"] == 0.5
    assert report["avg_visual_quality_score"] == 0.6
    assert report["worst_visual_quality_risk"] == "medium"
    assert report["missing_visual_report_count"] == 0
    assert report_out.exists()


def test_week1_acceptance_marks_missing_visual_report(monkeypatch, tmp_path):
    run_a = tmp_path / "run-a"
    run_b = tmp_path / "run-b"
    for rd in (run_a, run_b):
        (rd / "qc").mkdir(parents=True)
    (run_a / "qc" / "F_report.json").write_text(
        json.dumps({"passed": True, "publishable": True, "delivery_risk_level": "low", "primary_issue": "ok"}),
        encoding="utf-8",
    )
    (run_a / "qc" / "F_visual_quality_report.json").write_text(
        json.dumps({"overall_score": 0.9, "risk_level": "low", "warnings": []}),
        encoding="utf-8",
    )
    (run_b / "qc" / "F_report.json").write_text(
        json.dumps({"passed": True, "publishable": True, "delivery_risk_level": "low", "primary_issue": "ok"}),
        encoding="utf-8",
    )

    monkeypatch.setattr(week1_acc, "_run_validate_all", lambda _rd: {"exit_code": 0, "qa_payload": {"passed": True}})
    report = week1_acc.run_acceptance([run_a, run_b], tmp_path / "report.json", require_visual_report=True)

    assert report["missing_visual_report_count"] == 1
    run_b_summary = next(r["summary"] for r in report["runs"] if r["summary"]["run_id"] == "run-b")
    assert run_b_summary["missing_visual_report"] is True
    assert run_b_summary["visual_quality_risk_level"] == "missing"


def test_hyperframes_build_emits_visual_quality_report(tmp_path):
    run_dir = tmp_path / "run"
    (run_dir / "storyboards").mkdir(parents=True)
    (run_dir / "decks").mkdir(parents=True)
    storyboard = {
        "target_duration_sec": 20,
        "scenes": [
            {"scene_id": "scene-01", "slide_ref": "s01", "duration_sec": 10, "scene_type": "diagram", "camera": "pan"},
            {"scene_id": "scene-02", "slide_ref": "s02", "duration_sec": 10, "scene_type": "data_viz", "camera": "pan"},
        ],
    }
    slides = {"slides": [{"slide_id": "s01", "title": "A", "bullets": ["x"]}, {"slide_id": "s02", "title": "B", "bullets": ["y"]}]}
    (run_dir / "storyboards" / "storyboard.json").write_text(json.dumps(storyboard), encoding="utf-8")
    (run_dir / "decks" / "slides.json").write_text(json.dumps(slides), encoding="utf-8")
    (run_dir / "run.yaml").write_text(
        "video:\n  asset_provider: hyperframes_html_only\n",
        encoding="utf-8",
    )

    from tools.video.hyperframes import build_composition as hf_build
    res = hf_build.build(run_dir)

    assert res["scene_count"] == 2
    vq = json.loads((run_dir / "qc" / "F_visual_quality_report.json").read_text(encoding="utf-8"))
    assert "overall_score" in vq
    assert "layout_diversity_score" in vq
    assert isinstance(vq.get("warnings"), list)


def test_find_images_uses_data_report_charts_without_comfy_manifest(tmp_path):
    import base64

    from tools.video import compose

    run_dir = tmp_path / "run"
    (run_dir / "assets" / "data_report").mkdir(parents=True)
    png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    )
    chart = run_dir / "assets" / "data_report" / "c1.png"
    chart.write_bytes(png)
    manifest = {"slides": [{"slide_id": "S01", "chart": "assets/data_report/c1.png"}]}
    (run_dir / "assets" / "data_report" / "asset_manifest.json").write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )
    scenes = [
        {"slide_ref": "S01", "duration_sec": 1.0},
        {"slide_ref": "S02", "duration_sec": 1.0},
    ]
    imgs = compose.find_images(run_dir, scenes, "pc")
    assert imgs[0].resolve() == chart.resolve()
    assert imgs[1].name == "slide_02.png"
    imgs_m = compose.find_images(run_dir, scenes, "mobile")
    assert imgs_m[0].resolve() == chart.resolve()


def test_ensure_run_layout_data_report_flag_seeds_manifest(tmp_path):
    from tools.run.ensure_run_layout import ensure_layout

    run_dir = tmp_path / "new-run"
    run_dir.mkdir()
    _, _, _, dr = ensure_layout(run_dir, create_qc=False, data_report=True)
    assert dr is not None
    assert dr.name == "asset_manifest.json"
    m = json.loads(dr.read_text(encoding="utf-8"))
    assert m["slides"] == []
    assert (run_dir / "assets/data_report/charts/.gitkeep").is_file()
    _, _, _, dr2 = ensure_layout(run_dir, create_qc=False, data_report=True)
    assert dr2 is None


def test_ensure_run_layout_seeds_manifest_when_run_yaml_profile(tmp_path):
    from tools.run.ensure_run_layout import ensure_layout

    run_dir = tmp_path / "dr-profile-run"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text(
        "product_run_profile: data_report_interpretation\n",
        encoding="utf-8",
    )
    _, _, _, dr = ensure_layout(run_dir, create_qc=False, data_report=False)
    assert dr is not None
    assert json.loads((run_dir / "assets/data_report/asset_manifest.json").read_text(encoding="utf-8"))["slides"] == []


def test_qa_speaker_content_data_report_metrics_and_warnings(tmp_path):
    from tools.content import qa_speaker_content

    run_dir = tmp_path / "dr-speaker-run"
    run_dir.mkdir()
    (run_dir / "run.yaml").write_text(
        "product_run_profile: data_report_interpretation\n",
        encoding="utf-8",
    )
    (run_dir / "assets" / "data_report").mkdir(parents=True)
    (run_dir / "assets" / "data_report" / "asset_manifest.json").write_text(
        json.dumps(
            {
                "slides": [
                    {"slide_id": "S01", "chart": "a.png"},
                    {"slide_id": "S02", "chart": "b.png"},
                    {"slide_id": "S03", "chart": "c.png"},
                ]
            }
        ),
        encoding="utf-8",
    )
    parts: list[str] = []
    for i in range(1, 7):
        body = "本页同比 3%。" if i == 1 else "这一页只做叙事没有具体数。"
        parts.extend(
            [
                f"## S{i:02d}: p{i}",
                "",
                "**口播正文**",
                body,
                "",
                "**要点**",
                "- a",
                "",
            ]
        )
    md = "\n".join(parts)
    scenes = qa_speaker_content._split_scenes(md)
    res = qa_speaker_content.analyze(md, qa_speaker_content.DEFAULT_PROFILE, [])
    qa_speaker_content.augment_data_report_speaker_metrics(run_dir, res, scenes)
    assert res["metrics"]["data_report_numeric_scene_count"] == 1
    assert res["metrics"]["data_report_manifest_chart_rows"] == 3
    assert any("35%" in w for w in res["warnings"])
    assert any("chart row" in w for w in res["warnings"])


def test_narration_foundation_passes_when_script_storyboard_captions_align(tmp_path):
    run = tmp_path / "run_nf_ok"
    (run / "decks").mkdir(parents=True)
    (run / "storyboards").mkdir(parents=True)
    (run / "video").mkdir(parents=True)
    (run / "qc").mkdir(parents=True)
    body = "第一段口播测试文本用于对齐校验。"
    (run / "decks" / "speaker_script.md").write_text(
        "## S01: t\n\n**口播正文**\n" + body + "\n",
        encoding="utf-8",
    )
    sb = {
        "target_duration_sec": 5,
        "scenes": [
            {
                "scene_id": "S01",
                "slide_ref": "slide-01",
                "voiceover": body,
                "duration_sec": 5,
            }
        ],
    }
    (run / "storyboards" / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False), encoding="utf-8")
    (run / "video" / "captions.srt").write_text(
        "1\n00:00:00,000 --> 00:00:05,000\n" + body + "\n",
        encoding="utf-8",
    )
    (run / "run.yaml").write_text('run_id: "nf_ok_unit"\n', encoding="utf-8")
    rep = check_narration_foundation(run, sample_run=False)
    assert rep["passed"] is True
    assert not rep.get("blockers")


def test_narration_foundation_blocks_on_voiceover_drift(tmp_path):
    run = tmp_path / "run_nf_bad"
    (run / "decks").mkdir(parents=True)
    (run / "storyboards").mkdir(parents=True)
    (run / "video").mkdir(parents=True)
    (run / "qc").mkdir(parents=True)
    (run / "decks" / "speaker_script.md").write_text(
        "## S01: t\n\n**口播正文**\n只有脚本里的句子。\n",
        encoding="utf-8",
    )
    sb = {
        "target_duration_sec": 5,
        "scenes": [
            {
                "scene_id": "S01",
                "slide_ref": "slide-01",
                "voiceover": "分镜里还是旧句子完全不同。",
                "duration_sec": 5,
            }
        ],
    }
    (run / "storyboards" / "storyboard.json").write_text(json.dumps(sb, ensure_ascii=False), encoding="utf-8")
    (run / "video" / "captions.srt").write_text(
        "1\n00:00:00,000 --> 00:00:05,000\n分镜里还是旧句子完全不同。\n",
        encoding="utf-8",
    )
    (run / "run.yaml").write_text('run_id: "nf_bad_unit"\n', encoding="utf-8")
    rep = check_narration_foundation(run, sample_run=False)
    assert rep["passed"] is False
    assert rep["blockers"]
