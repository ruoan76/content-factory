#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.llm.openai_compatible_client import openai_chat_completions, resolve_openai_api_key_for_bearer


def load_storyboard_scene_map(run_dir: Path) -> dict[str, dict]:
    """Load storyboard scenes mapped by slide_ref (e.g. S01)."""
    sb_path = run_dir / "storyboards" / "storyboard.json"
    if not sb_path.exists():
        return {}
    try:
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        scenes = sb.get("scenes", [])
        mapping = {}
        for s in scenes:
            ref = str(s.get("slide_ref", "")).strip()
            if ref:
                mapping[ref] = s
        return mapping
    except Exception:
        return {}


def shorten_text(text: str, max_chars: int) -> str:
    s = (text or "").strip().replace("\n", " ")
    return s[:max_chars].strip()


def _join_non_empty(parts: list[str], sep: str) -> str:
    return sep.join([p for p in parts if p])


def _extract_json_object(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    s = text.strip()
    if s.startswith("{") and s.endswith("}"):
        try:
            return json.loads(s)
        except Exception:
            return None
    l = s.find("{")
    r = s.rfind("}")
    if l >= 0 and r > l:
        try:
            return json.loads(s[l : r + 1])
        except Exception:
            return None
    return None


def _normalize_camera_field(field: str, value: str) -> str:
    v = (value or "").strip().lower()
    if not v:
        return ""
    table = {
        "shot_type": {
            "中景": "medium",
            "全景": "wide",
            "近景": "close_up",
            "medium": "medium",
            "wide": "wide",
            "close_up": "close_up",
        },
        "camera_angle": {
            "平视": "eye_level",
            "俯视": "top_down",
            "微俯视": "slightly_high",
            "eye_level": "eye_level",
            "top_down": "top_down",
            "slightly_high": "slightly_high",
        },
        "composition": {
            "三分法": "rule_of_thirds",
            "对称构图": "symmetry",
            "居中构图": "centered",
            "引导线构图": "leading_lines",
            "rule_of_thirds": "rule_of_thirds",
            "symmetry": "symmetry",
            "centered": "centered",
            "leading_lines": "leading_lines",
        },
        "lighting": {
            "柔和自然光": "soft_daylight",
            "干净软光": "clean_soft_light",
            "电影感明暗对比": "cinematic_contrast",
            "暖调自然光": "warm_natural",
            "soft_daylight": "soft_daylight",
            "clean_soft_light": "clean_soft_light",
            "cinematic_contrast": "cinematic_contrast",
            "warm_natural": "warm_natural",
        },
        "depth_of_field": {
            "浅景深": "shallow",
            "中等景深": "medium",
            "深景深": "deep",
            "shallow": "shallow",
            "medium": "medium",
            "deep": "deep",
        },
    }
    if field in table:
        return table[field].get(v, "")
    if field == "lens":
        return value.strip()
    return value.strip()


def _llm_generate_camera_profile(
    slide: dict,
    scene: dict | None,
    language: str = "zh",
    timeout_sec: int = 90,
    typography_mode: str = "in_image_print",
) -> dict[str, str] | None:
    """Generate camera profile with LLM (OpenAI-compatible)."""
    base_url = os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:11434/v1").strip().rstrip("/")
    api_key = resolve_openai_api_key_for_bearer(base_url, os.environ.get("OPENAI_API_KEY"))
    if not api_key:
        raise RuntimeError(
            "image_prompt_context LLM：请设置 OPENAI_API_KEY（云端），"
            "或将 OPENAI_BASE_URL 指向本机 Ollama/LM Studio（见 docs/workflows/local-openai-llm-tooling.md）。"
        )
    model = os.environ.get("IMAGE_PROMPT_LLM_MODEL", "default-model:latest")
    timeout_sec = int(os.environ.get("IMAGE_PROMPT_LLM_TIMEOUT_SEC", str(timeout_sec)))
    vo_cap = int(os.environ.get("IMAGE_PROMPT_VOICEOVER_CHARS", "520"))

    title = str(slide.get("title", "")).strip()
    image_brief = str(slide.get("image_brief", "")).strip()
    key_points = slide.get("key_points") or []
    key_points_text = "；".join([str(x).strip() for x in key_points if str(x).strip()][:8])
    scene_title = str((scene or {}).get("title", "")).strip()
    raw_voiceover = str((scene or {}).get("voiceover", "") or "").strip()
    scene_voiceover = shorten_text(raw_voiceover, vo_cap)
    slide_ref = str(
        (scene or {}).get("slide_ref") or slide.get("slide_id") or slide.get("slide_ref") or ""
    ).strip()
    captions = (scene or {}).get("caption_lines") if scene else None
    if isinstance(captions, list):
        cap_text = " ".join([shorten_text(str(c), 120) for c in captions if str(c).strip()][:4])
    else:
        cap_text = ""

    overlay = typography_mode == "overlay_only"
    if overlay:
        system = (
            "你是多模态视觉导演系统。你必须以「故事卡片」口播与关键信息点为事实来源生成画面，"
            "先选对 render_style，再给出可执行的镜头语言；画面要服务讲解，禁止与口播无关的泛化摆拍。"
            "当前为无字底图模式：标题、要点、刻度、标签由 PPT/视频后期叠字；scene_directive 禁止要求"
            "写出可读汉字、英文、数字或字幕样式文字；用留白区、色块、无字图标、箭头表达结构。"
            "只输出 JSON，不要解释，不要 markdown，不要额外字段。"
        )
        user_infographic_rules = (
            "- 当 render_style 为 infographic / ppt_visual / illustration 时：scene_directive 描述版面分区、箭头/对比结构、"
            "示意图标与视觉隐喻，不要以写真人物为主角；可有小型剪影；禁止出现任何可读字符或假图表文字。\n"
        )
    else:
        system = (
            "你是多模态视觉导演系统。你必须以「故事卡片」口播与关键信息点为事实来源生成画面，"
            "先选对 render_style，再给出可执行的镜头语言；画面要服务讲解，禁止与口播无关的泛化摆拍。"
            "当前为图内印刷体模式：在 infographic / ppt_visual 下，scene_directive 应描述大号黑体/无衬线短标题"
            "与极少关键词（用语须来自关键信息点或场景标题），配合留白栅格、高对比、仿平面完稿；"
            "禁止草书、禁止乱码伪字、禁止满屏小字段落。photorealistic 仍以场景与道具为主，避免密集印刷段落。"
            "只输出 JSON，不要解释，不要 markdown，不要额外字段。"
        )
        user_infographic_rules = (
            "- 当 render_style 为 infographic / ppt_visual 时：scene_directive 须体现「中文印刷体大标题+极简关键词」"
            "与模块化分区（用语对齐关键信息点），黑体思源黑类、少字大字号、白底或浅底高对比；"
            "可有箭头色块；禁止变形伪汉字与草书。\n"
            "- 当 render_style 为 illustration 时：若含字则仅限少量印刷体标签，须清晰锐利。\n"
        )
    user = (
        f"语言: {language}\n"
        f"幻灯片编号: {slide_ref or '(未知)'}\n"
        f"标题: {title}\n"
        f"幻灯片核心描述(image_brief): {image_brief}\n"
        f"关键信息点（须至少两项体现在 scene_directive 的可视元素中）: {key_points_text}\n"
        f"故事卡片-场景标题: {scene_title}\n"
        f"故事卡片-口播（截断至约{vo_cap}字，据此设计画面）: {scene_voiceover}\n"
        f"故事卡片-字幕行摘录: {cap_text}\n\n"
        "请返回 JSON，字段固定为："
        '{"render_style":"","style_directive":"","shot_type":"","camera_angle":"","lens":"","composition":"","lighting":"","depth_of_field":"","scene_directive":""}\n'
        "约束:\n"
        "- render_style 只能是: photorealistic | anime | illustration | infographic | ppt_visual | cinematic_3d\n"
        "- 讲解类内容优先 infographic / ppt_visual / illustration；仅当口播明确需要真人情境时用 photorealistic。\n"
        "- style_directive: 1 句中文，质感/线条/配色（不超过35字）\n"
        "- shot_type 只能是: medium | wide | close_up\n"
        "- camera_angle 只能是: eye_level | top_down | slightly_high\n"
        "- composition 只能是: rule_of_thirds | symmetry | centered | leading_lines\n"
        "- lighting 只能是: soft_daylight | clean_soft_light | cinematic_contrast | warm_natural\n"
        "- depth_of_field 只能是: shallow | medium | deep\n"
        "- lens 使用 24mm / 35mm / 50mm / 85mm 之一\n"
        "- scene_directive: 1 句中文，不超过 52 字；必须含口播或关键信息点中的具体实体"
        "（如研发、质控、实验台、简历、时间轴、分叉路径、数据曲线等），禁止空泛词（战略/赋能/趋势/未来）。\n"
        f"{user_infographic_rules}"
        "- 当 render_style 为 photorealistic / anime / cinematic_3d 时：scene_directive 需含人物或手部动作与环境道具，"
        "且道具须与口播一致。\n"
        "- 镜头多样性：避免无脑默认「中景+平视+35mm+三分法」；至少更改景别/角度/镜头/构图中两项以匹配本段叙事功能"
        "（总览用 wide+深景深，细节用 close_up+浅景深等）。\n"
    )
    try:
        content = openai_chat_completions(
            base_url,
            api_key,
            model,
            system,
            user,
            timeout_sec=timeout_sec,
            temperature=0.38,
        )
        obj = _extract_json_object(content)
        if not isinstance(obj, dict):
            raise RuntimeError("LLM returned non-JSON camera profile")
        out = {}
        for k in (
            "render_style",
            "style_directive",
            "shot_type",
            "camera_angle",
            "lens",
            "composition",
            "lighting",
            "depth_of_field",
            "scene_directive",
        ):
            v = str(obj.get(k, "")).strip()
            if v:
                out[k] = _normalize_camera_field(k, v) if k not in ("scene_directive", "style_directive") else v
        if not out:
            raise RuntimeError("LLM camera profile is empty")
        return out
    except Exception as exc:
        raise RuntimeError(f"LLM camera profile generation failed: {exc}") from exc


def extract_camera_language(
    slide: dict,
    scene: dict | None,
    language: str = "zh",
    typography_mode: str = "in_image_print",
) -> str:
    """Build compact camera language from optional structured fields.

    Expected optional fields:
    - slide["camera"] as dict:
      shot_type / camera_angle / lens / composition / lighting / depth_of_field
    - scene["camera"] or scene["cinematography"] as dict (same keys)
    """
    cam = {}
    slide_cam = slide.get("camera")
    if isinstance(slide_cam, dict):
        cam.update(slide_cam)
    if scene:
        for k in ("camera", "cinematography"):
            scene_cam = scene.get(k)
            if isinstance(scene_cam, dict):
                # scene has priority since it is timeline-narrative specific
                cam.update(scene_cam)

    # Model-driven strict mode: require LLM output and fail fast.
    llm_cam = _llm_generate_camera_profile(
        slide, scene, language=language, typography_mode=typography_mode
    )
    if llm_cam.get("render_style"):
        slide["_render_style_llm"] = llm_cam["render_style"]
    if llm_cam.get("style_directive"):
        slide["_style_directive_llm"] = llm_cam["style_directive"]
    for k in ("shot_type", "camera_angle", "lens", "composition", "lighting", "depth_of_field"):
        if llm_cam.get(k):
            cam[k] = llm_cam[k]
    if llm_cam.get("scene_directive"):
        slide["_scene_directive_llm"] = llm_cam["scene_directive"]
    missing = [k for k in ("shot_type", "camera_angle", "lens", "composition", "lighting", "depth_of_field") if not cam.get(k)]
    if missing:
        raise RuntimeError(f"LLM camera profile missing required fields: {', '.join(missing)}")

    shot = str(cam.get("shot_type", "")).strip()
    angle = str(cam.get("camera_angle", "")).strip()
    lens = str(cam.get("lens", "")).strip()
    comp = str(cam.get("composition", "")).strip()
    light = str(cam.get("lighting", "")).strip()
    dof = str(cam.get("depth_of_field", "")).strip()

    if language == "zh":
        shot_map = {"medium": "中景", "wide": "全景", "close_up": "近景"}
        angle_map = {"eye_level": "平视", "top_down": "俯视", "slightly_high": "微俯视"}
        comp_map = {
            "rule_of_thirds": "三分法",
            "symmetry": "对称构图",
            "centered": "居中构图",
            "leading_lines": "引导线构图",
        }
        light_map = {
            "soft_daylight": "柔和自然光",
            "clean_soft_light": "干净软光",
            "cinematic_contrast": "电影感明暗对比",
            "warm_natural": "暖调自然光",
        }
        dof_map = {"shallow": "浅景深", "medium": "中等景深", "deep": "深景深"}
        return _join_non_empty(
            [
                f"景别：{shot_map.get(shot, shot)}" if shot else "",
                f"机位：{angle_map.get(angle, angle)}" if angle else "",
                f"镜头：{lens}" if lens else "",
                f"构图：{comp_map.get(comp, comp)}" if comp else "",
                f"光线：{light_map.get(light, light)}" if light else "",
                f"景深：{dof_map.get(dof, dof)}" if dof else "",
            ],
            "；",
        )

    return _join_non_empty(
        [
            f"shot {shot}" if shot else "",
            f"angle {angle}" if angle else "",
            f"lens {lens}" if lens else "",
            f"composition {comp}" if comp else "",
            f"lighting {light}" if light else "",
            f"DOF {dof}" if dof else "",
        ],
        ", ",
    )


def compose_narrative_hint(
    slide: dict,
    scene: dict | None,
    language: str = "zh",
    max_voiceover_chars: int = 220,
    typography_mode: str = "in_image_print",
) -> str:
    """Build lightweight narrative context for richer visual storytelling."""
    key_points = slide.get("key_points") or []
    key_points_text = "；".join([str(x).strip() for x in key_points if str(x).strip()][:3])
    title = str(slide.get("title", "")).strip()

    scene_title = ""
    scene_voiceover = ""
    if scene:
        scene_title = str(scene.get("title", "")).strip()
        scene_voiceover = shorten_text(str(scene.get("voiceover", "")), max_voiceover_chars)

    camera_lang = extract_camera_language(
        slide, scene, language=language, typography_mode=typography_mode
    )
    overlay = typography_mode == "overlay_only"

    if language == "zh":
        parts = []
        render_style = str(slide.get("_render_style_llm", "")).strip()
        style_directive = str(slide.get("_style_directive_llm", "")).strip()
        scene_directive = str(slide.get("_scene_directive_llm", "")).strip()
        if not scene_directive:
            raise RuntimeError("LLM scene_directive is required in strict model-driven mode")
        if not render_style:
            raise RuntimeError("LLM render_style is required in strict model-driven mode")
        parts.append(f"风格类型：{render_style}")
        if style_directive:
            parts.append(f"风格细节：{style_directive}")
        if scene_directive:
            parts.append(f"画面主体：{scene_directive}")
        if key_points_text:
            parts.append(f"关键信息：{key_points_text}")
        if scene_title:
            parts.append(f"场景定位：{scene_title}")
        if scene_voiceover:
            parts.append(f"叙事线索（故事卡片口播）：{scene_voiceover}")
        if camera_lang:
            parts.append(f"摄影参数：{camera_lang}")
        rs = render_style.lower()
        if rs in ("infographic", "ppt_visual"):
            if overlay:
                parts.append(
                    "版式型底图：层级与对比用色块与无字图标表达，禁止图内汉字英文数字；"
                    "标题与条目叠在 PPT/剪辑文字轨"
                )
            else:
                parts.append(
                    "版式型印刷完稿：大标题与关键词用黑体/无衬线简体中文，少字大字号、高对比、栅格对齐；"
                    "禁止草书与乱码伪字，禁止密集小字段落"
                )
        elif rs in ("illustration", "anime"):
            parts.append("叙事插画：具象隐喻与符号与口播一致；若含字须为清晰印刷短标签")
        else:
            parts.append("具象可拍场景：道具与环境须与口播中的岗位/任务一致，避免图书馆自习等无关套路")
        parts.append("画面须直接辅助观众理解本段讲解，禁止与关键信息点脱节的装饰图")
        if overlay:
            parts.append("底图层禁止内嵌任何可读文字、数字、假字幕与扭曲笔画")
        else:
            parts.append("图内文字须达到印刷体清稿观感：笔画完整、边缘锐利、无涂抹畸形")
        return "。".join(parts)

    parts_en = [
        f"Topic: {title}" if title else "",
        f"Key points: {key_points_text}" if key_points_text else "",
        f"Scene context: {scene_title}" if scene_title else "",
        f"Narrative intent: {scene_voiceover}" if scene_voiceover else "",
        f"Cinematography: {camera_lang}" if camera_lang else "",
    ]
    if overlay:
        parts_en.append(
            "Background-only: no readable text in-image; typeset in deck or editor"
        )
    else:
        parts_en.append(
            "Printed typography in-image: crisp sans-serif Chinese, few words, high contrast, no gibberish glyphs"
        )
    return ". ".join([p for p in parts_en if p])
