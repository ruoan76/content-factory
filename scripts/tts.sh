#!/bin/bash
# TTS Helper Script - macOS say wrapper
# Usage: tts "文本" [-v 声音] [-o 输出文件]

DEFAULT_VOICE="Ting-Ting"
VOICE="$DEFAULT_VOICE"
OUTPUT=""
TEXT=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -v|--voice)
            VOICE="$2"
            shift 2
            ;;
        -o|--output)
            OUTPUT="$2"
            shift 2
            ;;
        *)
            TEXT="$1"
            shift
            ;;
    esac
done

if [ -z "$TEXT" ]; then
    echo "用法：tts \"文本\" [-v 声音] [-o 输出文件]"
    echo "可用声音：say -v '?'"
    exit 1
fi

if [ -n "$OUTPUT" ]; then
    say -v "$VOICE" "$TEXT" -o "$OUTPUT"
    echo "✅ 已生成：$OUTPUT"
else
    say -v "$VOICE" "$TEXT"
fi
