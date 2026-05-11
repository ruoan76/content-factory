#!/usr/bin/env bash
# Hyperframes 依赖本机 Node：Apple Silicon Homebrew 上请优先使用 **node@24**（与当前 simdjson 等 dylib 对齐；
# 旧版 node@22 常仍链接 libsimdjson.31，易在 simdjson 升级后出现 dyld 找不到库）。
# 可选：export CONTENT_FACTORY_NODE=/opt/homebrew/opt/node@24/bin/node 以覆盖 PATH 里较旧的 node。
set -euo pipefail

RUN_DIR=""
FORCE=0
KEEP_TEMP=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --run-dir)
      RUN_DIR="$2"
      shift 2
      ;;
    --force)
      FORCE=1
      shift
      ;;
    --keep-temp)
      KEEP_TEMP=1
      shift
      ;;
    *)
      echo "Unknown arg: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "$RUN_DIR" ]]; then
  echo "--run-dir is required" >&2
  exit 2
fi

mkdir -p "$RUN_DIR/video/hyperframes"
LOG_FILE="$RUN_DIR/video/hyperframes/render.log"
 : > "$LOG_FILE"
{
  echo "[hyperframes bootstrap] begin $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "[hyperframes] start real render attempt"
  echo "[hyperframes] HF_RENDER_QUALITY=${HF_RENDER_QUALITY:-standard} HF_RENDER_WORKERS=${HF_RENDER_WORKERS:-auto} HF_RENDER_FPS=${HF_RENDER_FPS:-30} HF_RENDER_GPU=${HF_RENDER_GPU:-0}"
} >> "$LOG_FILE"

# 解析 Node：显式路径 > Homebrew node@24 > Homebrew node（当前）> PATH
NODE_BIN="${CONTENT_FACTORY_NODE:-${HF_NODE:-}}"
if [[ -z "$NODE_BIN" ]]; then
  if [[ -x "/opt/homebrew/opt/node@24/bin/node" ]]; then
    NODE_BIN="/opt/homebrew/opt/node@24/bin/node"
  elif [[ -x "/usr/local/opt/node@24/bin/node" ]]; then
    NODE_BIN="/usr/local/opt/node@24/bin/node"
  elif [[ -x "/opt/homebrew/opt/node/bin/node" ]]; then
    NODE_BIN="/opt/homebrew/opt/node/bin/node"
  elif [[ -x "/usr/local/opt/node/bin/node" ]]; then
    NODE_BIN="/usr/local/opt/node/bin/node"
  else
    NODE_BIN="$(command -v node 2>/dev/null || true)"
  fi
fi
if [[ -z "$NODE_BIN" || ! -x "$NODE_BIN" ]]; then
  echo "[hyperframes] node 未找到。请安装 brew install node@24 并 brew link node@24，或设置 CONTENT_FACTORY_NODE=/path/to/node" | tee -a "$LOG_FILE" >&2
  exit 1
fi
export PATH="$(dirname "$NODE_BIN"):$PATH"

NODE_MAJOR="$("$NODE_BIN" -v | sed 's/^v//' | cut -d. -f1)"
if [[ "${NODE_MAJOR:-0}" -lt 24 ]]; then
  echo "[hyperframes] 需要 Node >= 24（与 simdjson 等依赖一致），当前=$("$NODE_BIN" -v) ($NODE_BIN)。请 brew install node@24 或设置 CONTENT_FACTORY_NODE" | tee -a "$LOG_FILE" >&2
  exit 1
fi
{
  echo "[hyperframes] using node=$("$NODE_BIN" -v) path=$NODE_BIN"
} >> "$LOG_FILE"

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "[hyperframes] ffmpeg not found" | tee -a "$LOG_FILE" >&2
  exit 1
fi

WORK_DIR="$RUN_DIR/video/hyperframes"
OUT_FILE="$RUN_DIR/video/final_output.mp4"
TMP_OUT="$WORK_DIR/hyperframes_output.mp4"
rm -f "$TMP_OUT"

QUALITY="${HF_RENDER_QUALITY:-standard}"
WORKERS="${HF_RENDER_WORKERS:-auto}"
FPS="${HF_RENDER_FPS:-30}"
# Always keep at least one element so "${ARR[@]}" is safe under `set -u` (macOS bash).
HF_RENDER_ARGS=(--quality "$QUALITY" --workers "$WORKERS" --fps "$FPS")
if [[ "${HF_RENDER_GPU:-0}" == "1" ]]; then
  HF_RENDER_ARGS+=(--gpu)
fi

set +e
(
  cd "$WORK_DIR" || exit 1
  npx -y hyperframes render --output "$TMP_OUT" --quiet "${HF_RENDER_ARGS[@]}"
) >> "$LOG_FILE" 2>&1
RC=$?
set -e

if [[ $RC -ne 0 ]]; then
  echo "[hyperframes] CLI render failed rc=$RC" | tee -a "$LOG_FILE" >&2
  exit $RC
fi
if [[ ! -f "$TMP_OUT" ]]; then
  echo "[hyperframes] render finished but output missing: $TMP_OUT" | tee -a "$LOG_FILE" >&2
  exit 1
fi

TMP_WITH_AUDIO="$WORK_DIR/hyperframes_with_audio.mp4"
AUDIO_FULL="$RUN_DIR/video/audio/audio_full.wav"
if [[ -f "$AUDIO_FULL" ]]; then
  ffmpeg -y -i "$TMP_OUT" -i "$AUDIO_FULL" -c:v copy -c:a aac -shortest "$TMP_WITH_AUDIO" >> "$LOG_FILE" 2>&1
  mv "$TMP_WITH_AUDIO" "$OUT_FILE"
else
  mv "$TMP_OUT" "$OUT_FILE"
fi
echo "{\"status\":\"done\",\"output\":\"$OUT_FILE\",\"bootstrap\":false}" | tee -a "$LOG_FILE"
echo "[hyperframes] done $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$LOG_FILE"
