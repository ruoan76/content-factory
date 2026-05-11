#!/usr/bin/env python3
"""Quick dependency checker for content-factory."""

from __future__ import annotations

import importlib
import shutil
import sys


PY_DEPS = ["yaml", "pptx", "jsonschema", "numpy"]
BIN_DEPS = ["ffmpeg", "ffprobe"]


def main() -> int:
    missing_py = []
    missing_bin = []

    for mod in PY_DEPS:
        try:
            importlib.import_module(mod)
        except Exception:
            missing_py.append(mod)

    for b in BIN_DEPS:
        if shutil.which(b) is None:
            missing_bin.append(b)

    if not missing_py and not missing_bin:
        print("OK: all dependencies are available")
        return 0

    if missing_py:
        print("Missing Python modules:", ", ".join(missing_py))
        print("Install: pip install -r requirements.txt")
    if missing_bin:
        print("Missing binaries:", ", ".join(missing_bin))
        print("Install with package manager (e.g., brew install ffmpeg)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

