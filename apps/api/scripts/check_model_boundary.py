#!/usr/bin/env python3
"""Fail CI if any non-approved generative model route appears in source."""

import re
import sys
from pathlib import Path

from techlit_common.policy import MEDIA_MODELS

ROOT = Path(__file__).resolve().parents[4]
SOURCE_DIRS = [
    ROOT / "apps/api/src",
    ROOT / "apps/web/components",
    ROOT / "apps/web/app",
    ROOT / "packages/ui/src",
    ROOT / "packages/config/src",
    ROOT / "packages/contracts/src",
]
FORBIDDEN_PATTERN = (
    r"Seedance|Kling|Nano Banana|Seedream|Eleven|ByteDance|FLUX|Wan 3|Genjutsu|"
    r"Katana|Recraft|Ideogram|Qwen Audio|Seed Audio|MiniMax Speech"
)
FORBIDDEN = re.compile(FORBIDDEN_PATTERN, re.IGNORECASE)
ALLOWED = set(MEDIA_MODELS)


def main() -> int:
    assert ALLOWED == {
        "minimax_h3_image",
        "gpt_image",
        "minimax_h3_ref2va",
        "minimax_h3_fl2va",
    }, f"Provider allowlist changed: {sorted(ALLOWED)}"
    failures: list[str] = []
    for directory in SOURCE_DIRS:
        for path in directory.rglob("*"):
            if path.suffix not in {".py", ".ts", ".tsx"} or "test" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            match = FORBIDDEN.search(text)
            if match:
                failures.append(f"{path.relative_to(ROOT)}: {match.group(0)}")
    if failures:
        print("Forbidden source-model references found:")
        print("\n".join(failures))
        return 1
    print(f"Model boundary OK: {', '.join(sorted(ALLOWED))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
