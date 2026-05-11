# Image Pipeline Alignment (2026-04-13)

## Scope

This note aligns recent image-generation optimizations across config, code, docs, and runtime behavior, to avoid logic drift.

## Final Ground Truth

- Entry command: `python3 tools/image/batch_generate.py --run-dir runs/<id>`
- Effective config precedence: `config/defaults.yaml` -> `runs/<id>/run.yaml` -> CLI flags
- Default style profile: `visual_assets`
- Prompt context defaults:
  - `enabled: true`
  - `max_voiceover_chars: 72`
  - `dump_prompts: true`
  - `auto_prepare_camera_template: true`

## Implemented Architecture

- `tools/image/batch_generate.py`
  - Loads merged config via `tools/run_config.py`
  - Auto-applies camera templates before rendering
  - Builds prompts with slide + storyboard + camera context
  - Supports resilient retry/downgrade for ComfyUI rendering
- `tools/image/prompt_context.py`
  - Scene mapping from storyboard
  - Narrative hint composition
  - Camera language extraction with fallback inference
- `tools/image/generate_camera_template.py`
  - Reusable `apply_camera_templates(run_dir, write=True)`
  - CLI for standalone template preparation

## Runtime Artifacts

- `assets/camera_template_report.json`
- `assets/prompt_debug.json` (when enabled)
- `assets/asset_manifest.json`
- `assets/images/*.png` (or custom output-dir)

## Consistency Checks Completed

- Config defaults align with runtime behavior
- CLI help/default descriptions align with merged-config mode
- README examples updated for current flow
- Deprecated references to old food-only prompt function removed
- Dry-run and full-run validations completed after refactor

## Known Non-Goal (Intentional)

- Prompt optimizer currently uses template composition (with extension hooks), not external LLM API by default. This is intentional for local stability and deterministic behavior.
