#!/usr/bin/env python3
"""
批量 TTS 音频生成工具（自动化版本）

设计原则:
- **默认**克隆权重：Qwen3-TTS 12Hz **1.7B Base bf16**（与 ``scripts/mlx_qwen3_tts_clone.py`` 一致；``run.yaml`` 不可改此默认以外的 Base id）
- 若在 ``run.yaml`` 设置 ``tts.voice``（如 ``Uncle_Fu`` / ``uncle_fu``），则自动换用 **CustomVoice** 权重走官方预设音色，**不读**参考 ``reference.wav``（与克隆互斥）
- 克隆声线可选用 ``tts.voice_preset``（见 ``config/voice_presets.yaml``），优先级低于 ``reference_audio`` + ``reference_transcript`` 显式路径
- 其它 TTS 超参可从 run 目录读取
- 零人工干预：支持全自动模式
- 可嵌入 Skill：提供 Skill 调用接口
- 智能重试：失败自动重试（最多 2 次）

口播抽取与 ``**要点**`` 边界：见仓库 ``.cursor/rules/speaker-script-and-tts-pipeline.mdc``；
改解析逻辑后须 ``sync_from_speaker_script.py --run-dir ...``（默认同步分镜/备注/字幕）再重跑 TTS。

**G 门禁（默认）**：执行合成前会先跑 ``tools/run/require_g_pass_before_tts.py``（等价 ``qa_gate --stage G``）。
跳过：CLI 加 ``--skip-g-check``、Skill 传 ``skip_g_check=True``、或环境变量 ``CONTENT_FACTORY_SKIP_G_BEFORE_TTS=1``（见 ``docs/workflows/content-production-safe-execution.md`` §7）。

用法:
  # 全自动模式（推荐）
  CONTENT_FACTORY_RUN_ID=2026-04-08_ai-agent-workplace \
    python tools/tts/batch_generate.py
  
  # 手动指定 run
  python tools/tts/batch_generate.py --run-id 2026-04-08_ai-agent-workplace
  
  # Skill 调用（默认先 G；仅测管道时 batch_generate_skill(run_dir, skip_g_check=True)）
  from tools.tts.batch_generate import batch_generate_skill
  result = batch_generate_skill(run_dir)
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# 工程根目录
ENGINE_ROOT = Path(__file__).parent.parent.parent
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))

_SKIP_G_ENV = "CONTENT_FACTORY_SKIP_G_BEFORE_TTS"


def _truthy_env_skip_g_before_tts() -> bool:
    v = (os.environ.get(_SKIP_G_ENV) or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _should_skip_g_before_tts(*, cli_skip_g: bool, config: dict | None) -> bool:
    if cli_skip_g:
        return True
    if bool((config or {}).get("skip_g_check")):
        return True
    return _truthy_env_skip_g_before_tts()


def _run_pre_tts_g_gate(run_dir: Path) -> int:
    """调用 require_g_pass_before_tts；返回进程退出码（0=通过）。"""
    script = ENGINE_ROOT / "tools" / "run" / "require_g_pass_before_tts.py"
    return subprocess.run(
        [sys.executable, str(script), "--run-dir", str(run_dir.resolve())],
        cwd=str(ENGINE_ROOT),
    ).returncode

# 克隆口播默认 MLX 权重（与 scripts/mlx_qwen3_tts_clone.py DEFAULT_MODEL 一致）
TTS_CLONE_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16"
# 官方预设音色（CustomVoice）；run.yaml 设 tts.voice 时选用
TTS_CUSTOM_VOICE_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16"

# TTS 默认参数（最终 ``model`` 由 ``resolve_tts_model`` 根据是否配置 ``voice`` 决定；run.yaml 的 tts.model 仍忽略）
DEFAULT_TTS_PARAMS = {
    "model": TTS_CLONE_MODEL,
    "temperature": 0.45,
    "repetition_penalty": 1.3,
    "top_k": 20,
    "top_p": 0.85,
    "chunk_max_chars": 40,
    "lang": "chinese",
    "voice": None,
    "instruct": None,
    "custom_voice_model": None,
}

_TTS_PARAM_KEYS = set(DEFAULT_TTS_PARAMS.keys())

VOICE_PRESETS_PATH = ENGINE_ROOT / "config" / "voice_presets.yaml"
_voice_presets_cache: dict[str, dict] | None = None


def _load_voice_presets_registry() -> dict[str, dict]:
    """读取 config/voice_presets.yaml 中的 presets 表（进程内缓存）。"""
    global _voice_presets_cache
    if _voice_presets_cache is not None:
        return _voice_presets_cache
    import yaml

    if not VOICE_PRESETS_PATH.exists():
        _voice_presets_cache = {}
        return _voice_presets_cache
    data = yaml.safe_load(VOICE_PRESETS_PATH.read_text(encoding="utf-8")) or {}
    raw = data.get("presets") or {}
    out: dict[str, dict] = {}
    for k, v in raw.items():
        if isinstance(k, str) and isinstance(v, dict):
            out[k.strip()] = v
    _voice_presets_cache = out
    return _voice_presets_cache


def _finalize_clone_reference(audio: Path, transcript: Path, *, log_prefix: str) -> tuple[str, str]:
    """校验参考音与逐字稿并返回 ``(audio_path_str, ref_text)``。``log_prefix`` 用于 stdout 提示，如 ``（voice_preset=x）``。"""
    import subprocess

    if not audio.exists():
        raise FileNotFoundError(f"参考音频不存在：{audio}")
    if not transcript.exists():
        raise FileNotFoundError(f"参考文本不存在：{transcript}")
    ref_text = transcript.read_text(encoding="utf-8").strip()
    if len(ref_text) < 10:
        raise ValueError(
            f"参考文本过短（{len(ref_text)}字），应 > 10 字。请检查 {transcript}"
        )
    try:
        cp = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1",
                str(audio),
            ],
            capture_output=True,
            text=True,
        )
        if cp.returncode == 0:
            output = cp.stdout.strip()
            if "=" in output:
                output = output.split("=")[1]
            duration = float(output)
            if duration < 5 or duration > 65:
                raise ValueError(
                    f"参考音频时长异常：{duration:.1f}秒（应在 5–65 秒之间）。文件：{audio}"
                )
            if log_prefix == "（自动发现）":
                print(f"✓ 参考音频：{audio.name} ({duration:.1f}s)")
            else:
                print(f"✓ 参考音频{log_prefix}：{audio} ({duration:.1f}s)")
    except Exception as e:
        print(f"⚠️  无法检测参考音频时长：{e}")
    return str(audio.resolve()), ref_text


def resolve_tts_model(params: dict) -> None:
    """``tts.voice`` 非空 → CustomVoice 权重；否则 Base 克隆权重。"""
    if params.get("voice"):
        params["model"] = params.get("custom_voice_model") or TTS_CUSTOM_VOICE_MODEL
    else:
        params["model"] = TTS_CLONE_MODEL


def auto_detect_run_id() -> str:
    """自动检测最新的 run"""
    runs_dir = ENGINE_ROOT / "runs"
    if not runs_dir.exists():
        return None
    
    runs = sorted(
        [d for d in runs_dir.iterdir() if d.is_dir() and not d.name.startswith('.')],
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )
    
    return runs[0].name if runs else None


def load_tts_params(run_dir: Path) -> dict:
    """加载 TTS 超参；``tts.model`` 仍忽略，由 ``resolve_tts_model`` 决定实际权重。"""
    params = DEFAULT_TTS_PARAMS.copy()

    # 尝试从 run.yaml 读取
    run_yaml = run_dir / "run.yaml"
    if run_yaml.exists():
        import yaml
        with open(run_yaml, "r", encoding="utf-8") as f:
            run_config = yaml.safe_load(f) or {}
            tts_config = run_config.get("tts") or {}
            for k, v in tts_config.items():
                if k == "model":
                    continue
                if k in _TTS_PARAM_KEYS:
                    params[k] = v

    try:
        from tools.run_config import mobile_compact_enabled

        if mobile_compact_enabled(run_dir):
            cur = int(params.get("chunk_max_chars", 40))
            params["chunk_max_chars"] = min(cur, 28)
    except Exception:
        pass

    resolve_tts_model(params)
    return params


def load_reference_audio(run_dir: Path) -> tuple:
    """加载参考音频和文本（支持 .m4a / .wav），并做前置校验。

    解析顺序：

    1. ``run.yaml`` → ``tts.reference_audio`` + ``reference_transcript``（或 ``ref_audio`` / ``ref_text_file``），
       路径相对仓库根或绝对路径。
    2. ``run.yaml`` → ``tts.voice_preset``，查 ``config/voice_presets.yaml``。
    3. ``<run>/assets/voices/system``，再 ``<repo>/assets/voices/system`` 自动发现 ``reference.wav|m4a``。

    与 ``tts.voice``（CustomVoice）互斥逻辑见 ``batch_generate_skill``：预设音色时不走本函数。

    校验规则：
    1. 参考文本不能与任何要生成的口播内容相同（防止模型短路）
    2. 参考音频时长应在 5–65 秒之间
    3. 参考文本长度应 > 10 字
    """
    import yaml

    def _resolve_repo_path(p: str) -> Path:
        raw = Path(p.strip())
        return raw if raw.is_absolute() else (ENGINE_ROOT / raw)

    tts_cfg: dict = {}
    run_yaml = run_dir / "run.yaml"
    if run_yaml.exists():
        run_cfg = yaml.safe_load(run_yaml.read_text(encoding="utf-8")) or {}
        tts_cfg = run_cfg.get("tts") or {}

    ref_audio_key = tts_cfg.get("reference_audio") or tts_cfg.get("ref_audio")
    ref_txt_key = tts_cfg.get("reference_transcript") or tts_cfg.get("ref_text_file")
    if ref_audio_key or ref_txt_key:
        if not ref_audio_key or not ref_txt_key:
            raise ValueError(
                "run.yaml 的 tts 下若指定 reference_audio/ref_audio，须同时指定 "
                "reference_transcript/ref_text_file（反之亦然）。"
            )
        audio = _resolve_repo_path(str(ref_audio_key))
        txt = _resolve_repo_path(str(ref_txt_key))
        return _finalize_clone_reference(audio, txt, log_prefix="（run.yaml 指定）")

    voice_preset = (tts_cfg.get("voice_preset") or "").strip()
    if voice_preset:
        reg = _load_voice_presets_registry()
        row = reg.get(voice_preset)
        if not row:
            known = ", ".join(sorted(reg.keys())) if reg else "(配置文件缺失或为空)"
            raise ValueError(
                f"未知的 tts.voice_preset={voice_preset!r}。已注册：{known}。见 {VOICE_PRESETS_PATH}"
            )
        ra = row.get("reference_audio") or row.get("ref_audio")
        rt = row.get("reference_transcript") or row.get("ref_text_file")
        if not ra or not rt:
            raise ValueError(
                f"config/voice_presets.yaml 中预设 {voice_preset!r} 缺少 reference_audio 或 reference_transcript"
            )
        audio = _resolve_repo_path(str(ra))
        txt = _resolve_repo_path(str(rt))
        return _finalize_clone_reference(
            audio, txt, log_prefix=f"（voice_preset={voice_preset}）"
        )

    sys_dir_run = run_dir / "assets" / "voices" / "system"
    sys_dir_eng = ENGINE_ROOT / "assets" / "voices" / "system"

    def _pick_audio(d: Path) -> Path | None:
        for name in ("reference.wav", "reference.m4a"):
            p = d / name
            if p.exists():
                return p
        return None

    for base in (sys_dir_run, sys_dir_eng):
        audio = _pick_audio(base)
        txt = base / "reference_transcript.txt"
        if audio and txt.exists():
            return _finalize_clone_reference(audio, txt, log_prefix="（自动发现）")

    raise FileNotFoundError("无法找到参考音频和文本")


def _should_stop_narration_body(s: str) -> bool:
    """True => stop collecting 口播正文 lines (do not append this line).

    「要点」及下列表仅供讲者/后期备忘，不应进 TTS。
    """
    if not s:
        return False
    if s.startswith("---") or s.startswith("##"):
        return True
    if s.startswith("**") and "长讲" in s:
        return True
    # **要点**、**要点**: 等同款小节标题（整行即标题）
    if re.match(r"^\*\*要点\*\*\s*:?\s*$", s):
        return True
    return False


def parse_speaker_script(script_file: Path, *, quiet: bool = False) -> dict:
    """从口播稿解析每页正文；格式契约见 skills/deck.render/SKILL.md（S01 节 + 口播正文块）。

    ``quiet=True``：不向 stdout 打印提示（供 qa_gate、sync JSON 输出等库式调用）。
    """
    content = script_file.read_text(encoding="utf-8")

    narration_map = _parse_standard_format(content)
    if narration_map and len(narration_map) > 0:
        if not quiet:
            print(f"✓ 解析成功：{len(narration_map)} 段口播（标准格式）")
        return narration_map

    # 解析失败：给出修复建议
    if not quiet:
        print("❌ 无法解析口播稿")
        print("")
        print("期望格式:")
        print("  ## S01: 标题（时长秒）")
        print("  **口播正文**")
        print("  口播内容...")
        print("")
        print("示例文件:")
        print("  runs/demo_run/decks/speaker_script.md")
        print("")
        print("标准模板:")
        print("  见 skills/deck.render/SKILL.md")
    return {}


def _parse_standard_format(content: str) -> dict:
    """解析标准格式：## S01: 标题"""
    pages = content.split("## ")[1:]
    narration_map: dict[int, str] = {}
    re_sxx = re.compile(r"^S(\d+)\b", re.IGNORECASE)
    
    for page in pages:
        lines = page.split("\n")
        title_line = lines[0].strip() if lines else ""
        page_num: int | None = None
        m = re_sxx.match(title_line)
        if m:
            page_num = int(m.group(1))
        elif "(" in title_line:
            try:
                slide_id = title_line.split("(")[1].rstrip(")")
                page_num = int(slide_id.split("-")[1])
            except (IndexError, ValueError):
                page_num = None
        if page_num is None:
            continue
        
        body_lines: list[str] = []
        mode = None
        for line in lines:
            s = line.strip()
            if s in ("**口播正文**", "口播正文"):
                mode = "body"
                continue
            if mode == "body":
                if _should_stop_narration_body(s):
                    break
                if s:
                    body_lines.append(s)
        
        narration_text = " ".join(body_lines).strip()
        if narration_text:
            narration_map[page_num] = narration_text
    
    return narration_map


def generate_audio_segment(text: str, ref_audio: str, ref_text: str, 
                          output_file: Path, tts_params: dict, retry_count: int = 0) -> bool:
    """生成单段音频"""
    tts_script = ENGINE_ROOT / "scripts" / "mlx_qwen3_tts_clone.py"
    mlx_py = ENGINE_ROOT / ".venv-mlx-audio" / "bin" / "python"
    py_exe = str(mlx_py) if mlx_py.exists() else sys.executable

    # mlx_qwen3_tts_clone：全局参数必须写在子命令 one 之前
    cmd = [
        py_exe,
        str(tts_script),
        "--model",
        str(tts_params.get("model", TTS_CLONE_MODEL)),
        "--lang",
        str(tts_params.get("lang", "chinese")),
        "--temperature",
        str(tts_params["temperature"]),
        "--repetition-penalty",
        str(tts_params["repetition_penalty"]),
        "--top-k",
        str(tts_params["top_k"]),
        "--top-p",
        str(tts_params["top_p"]),
        "--chunk-max-chars",
        str(tts_params.get("chunk_max_chars", 40)),
    ]
    if tts_params.get("instruct"):
        cmd.extend(["--instruct", str(tts_params["instruct"]).strip()])
    if tts_params.get("voice"):
        cmd.extend(["--preset-speaker", str(tts_params["voice"]).strip()])
    cmd.append("one")
    if not tts_params.get("voice"):
        cmd.extend(
            [
                "--ref-audio",
                ref_audio,
                "--ref-text",
                ref_text,
            ]
        )
    cmd.extend(
        [
            "--text",
            text,
            "-o",
            str(output_file),
        ]
    )
    
    # 激活虚拟环境
    env = os.environ.copy()
    venv_bin = ENGINE_ROOT / ".venv-mlx-audio" / "bin"
    if venv_bin.exists():
        env['PATH'] = f"{venv_bin}:{env['PATH']}"
    
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=600)
        
        if result.returncode == 0 and output_file.exists():
            return True
        else:
            if retry_count < 2:
                print(f"    ⚠️  失败，重试 {retry_count + 1}/2...")
                return generate_audio_segment(text, ref_audio, ref_text, output_file, tts_params, retry_count + 1)
            else:
                print(f"    ❌ 失败：{result.stderr[:100]}")
                return False
    
    except subprocess.TimeoutExpired:
        if retry_count < 2:
            print(f"    ⚠️  超时，重试 {retry_count + 1}/2...")
            return generate_audio_segment(text, ref_audio, ref_text, output_file, tts_params, retry_count + 1)
        else:
            print(f"    ❌ 超时")
            return False


def batch_generate_skill(
    run_dir: Path,
    config: dict | None = None,
    *,
    skip_g_check: bool = False,
) -> dict:
    """
    Skill 调用接口

    Args:
        run_dir: Run 目录路径
        config: 可选配置；若含 ``skip_g_check: true`` 则跳过 G 门禁（与参数 ``skip_g_check`` 二选一即可）
        skip_g_check: 为 True 时不执行 ``require_g_pass_before_tts``（应急/仅测 TTS 管道时用）

    Returns:
        {
            "success": bool,
            "output_dir": str,
            "total_segments": int,
            "success_count": int,
            "failed_segments": list,
            "duration_sec": float
        }
    """
    result = {
        "success": False,
        "output_dir": None,
        "total_segments": 0,
        "success_count": 0,
        "failed_segments": [],
        "duration_sec": 0.0,
    }

    try:
        if not _should_skip_g_before_tts(cli_skip_g=skip_g_check, config=config):
            print("\n▶ G 门禁（qa_gate --stage G）…", flush=True)
            g_rc = _run_pre_tts_g_gate(run_dir)
            if g_rc != 0:
                result["failed_segments"].append(
                    f"G_stage_gate_failed(exit={g_rc}); 见 qc/G_speaker_content_report.json 与 docs/workflows/content-production-safe-execution.md §7"
                )
                return result

        # 加载口播稿
        script_file = run_dir / "decks" / "speaker_script.md"
        if not script_file.exists():
            # 尝试 v2 版本
            script_file = run_dir / "decks" / "speaker_script_v2.md"
        
        if not script_file.exists():
            result["failed_segments"].append("口播稿文件不存在")
            return result
        
        narration_map = parse_speaker_script(script_file)
        result["total_segments"] = len(narration_map)
        
        # 加载 TTS 参数
        tts_params = load_tts_params(run_dir)
        if config and "tts_params" in config:
            tts_params.update(
                {
                    k: v
                    for k, v in (config["tts_params"] or {}).items()
                    if k in _TTS_PARAM_KEYS and k != "model"
                }
            )
            resolve_tts_model(tts_params)

        preset_voice = bool(tts_params.get("voice"))
        if preset_voice:
            ref_audio, ref_text = None, None
            print("\n✓ 使用 CustomVoice 官方预设（跳过参考音克隆与参考稿冲突校验）")
        else:
            # 加载参考音频（含前置校验）
            ref_audio, ref_text = load_reference_audio(run_dir)

            # 校验 3: 参考文本不能与任何口播内容相同或高度相似
            print("\n校验参考文本与口播内容的差异性...")
            ref_text_normalized = ref_text.replace(" ", "").replace("\n", "")
            conflicts = []
            for page_num, text in narration_map.items():
                text_normalized = text.replace(" ", "").replace("\n", "")
                if ref_text_normalized == text_normalized:
                    conflicts.append(f"S{page_num:02d}（完全相同）")
                elif ref_text_normalized in text_normalized and len(ref_text_normalized) > 20:
                    conflicts.append(f"S{page_num:02d}（参考文本是口播子串）")
                elif text_normalized in ref_text_normalized and len(text_normalized) > 20:
                    conflicts.append(f"S{page_num:02d}（口播是参考文本子串）")

            if conflicts:
                raise ValueError(
                    f"参考文本与 {len(conflicts)} 段口播内容冲突：{', '.join(conflicts)}。\n"
                    f"声音克隆要求参考音频说的内容 与 要生成的口播内容 必须不同！\n"
                    f"请修改 assets/voices/system/reference_transcript.txt"
                )
            print(f"✓ 参考文本与所有 {len(narration_map)} 段口播内容均不冲突")
        
        # 创建输出目录
        output_dir = run_dir / "video" / "audio" / "mlx_auto"
        output_dir.mkdir(parents=True, exist_ok=True)
        result["output_dir"] = str(output_dir)
        
        print(f"\n开始批量生成音频，共 {len(narration_map)} 段...")
        print(f"  Run: {run_dir.name}")
        print(f"  输出：{output_dir}")
        print(f"  模型：{tts_params['model']}")
        if preset_voice:
            print(f"  预设说话人：{tts_params.get('voice')!r}（CustomVoice）")
        
        success_count = 0
        
        for page_num, text in sorted(narration_map.items()):
            output_file = output_dir / f"slide_{page_num:02d}.wav"
            print(f"  生成第 {page_num} 页...", end=" ")
            
            if generate_audio_segment(text, ref_audio, ref_text, output_file, tts_params):
                print("✓")
                success_count += 1
            else:
                result["failed_segments"].append(page_num)
        
        result["success_count"] = success_count
        result["success"] = (success_count == len(narration_map))
        
        # 计算总时长并做质量检查
        import soundfile as sf
        import subprocess
        total_duration = 0.0
        duration_issues = []
        
        for page_num in range(1, len(narration_map) + 1):
            audio_file = output_dir / f"slide_{page_num:02d}.wav"
            if audio_file.exists():
                duration = sf.info(str(audio_file)).duration
                total_duration += duration
                
                # 质量检查：单段时长异常检测
                if duration < 1.0:
                    duration_issues.append(f"S{page_num:02d} 时长过短 ({duration:.2f}s)")
                elif duration > 120:
                    duration_issues.append(f"S{page_num:02d} 时长过长 ({duration:.2f}s)")
        
        result["duration_sec"] = total_duration
        
        # 质量检查：平均语速检测（中文正常语速 4-6 字/秒）
        total_chars = sum(len(text) for text in narration_map.values())
        if total_duration > 0:
            chars_per_sec = total_chars / total_duration
            if chars_per_sec < 3.0 or chars_per_sec > 8.0:
                duration_issues.append(
                    f"平均语速异常：{chars_per_sec:.1f}字/秒（正常 4-6 字/秒）"
                )
        
        # 写入状态文件
        status_file = run_dir / "qc" / "tts_batch_status.json"
        status_file.parent.mkdir(parents=True, exist_ok=True)
        status_data = result.copy()
        status_data["quality_checks"] = {
            "total_duration_sec": round(total_duration, 2),
            "total_chars": total_chars,
            "avg_chars_per_sec": round(chars_per_sec, 2) if total_duration > 0 else 0,
            "duration_issues": duration_issues
        }
        with open(status_file, 'w', encoding='utf-8') as f:
            json.dump(status_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n✅ 批量生成完成！")
        print(f"  成功：{success_count}/{len(narration_map)} 段")
        print(f"  总时长：{total_duration:.1f}秒")
        print(f"  总字数：{total_chars}字")
        print(f"  平均语速：{chars_per_sec:.1f}字/秒" if total_duration > 0 else "")
        
        if duration_issues:
            print(f"\n⚠️  质量警告：")
            for issue in duration_issues:
                print(f"  - {issue}")
            print("\n建议检查 TTS 生成是否异常")
        else:
            print(f"\n✓ 质量检查通过")
        
        return result
        
    except Exception as e:
        result["failed_segments"].append(f"异常：{str(e)}")
        return result


def main():
    parser = argparse.ArgumentParser(
        description='批量 TTS 音频生成工具（自动化版本）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 全自动模式
  CONTENT_FACTORY_RUN_ID=2026-04-08_ai-agent-workplace \\
    python tools/tts/batch_generate.py
  
  # 手动指定 run
  python tools/tts/batch_generate.py --run-id 2026-04-08_ai-agent-workplace
  
  # Skill 模式
  python tools/tts/batch_generate.py --skill-mode
        """
    )
    
    parser.add_argument(
        '--run-id',
        default=None,
        help='Run ID（默认从环境变量或自动检测）'
    )
    
    parser.add_argument(
        '--skill-mode',
        action='store_true',
        help='Skill 模式：输出 JSON 结果'
    )

    parser.add_argument(
        '--skip-g-check',
        action='store_true',
        help='跳过 TTS 前的 G 门禁（不推荐；或设环境变量 CONTENT_FACTORY_SKIP_G_BEFORE_TTS=1）',
    )

    args = parser.parse_args()

    if args.skill_mode:
        # Skill 模式
        run_id = args.run_id or os.environ.get('CONTENT_FACTORY_RUN_ID') or auto_detect_run_id()
        run_dir = ENGINE_ROOT / "runs" / run_id

        result = batch_generate_skill(run_dir, skip_g_check=args.skip_g_check)
        print(json.dumps(result, ensure_ascii=False))

        sys.exit(0 if result['success'] else 1)
    else:
        # CLI 模式
        run_id = args.run_id or os.environ.get('CONTENT_FACTORY_RUN_ID') or auto_detect_run_id()

        if not run_id:
            print("❌ 无法确定 Run ID，请使用 --run-id 或设置 CONTENT_FACTORY_RUN_ID 环境变量")
            sys.exit(1)

        run_dir = ENGINE_ROOT / "runs" / run_id

        if not run_dir.exists():
            print(f"❌ Run 目录不存在：{run_dir}")
            sys.exit(1)

        result = batch_generate_skill(run_dir, skip_g_check=args.skip_g_check)
        
        if not result['success']:
            print(f"\n⚠️  有 {len(result['failed_segments'])} 段失败")
            sys.exit(1)


if __name__ == "__main__":
    main()
