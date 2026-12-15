#!/usr/bin/env python3
"""Generate visual option thumbnails with GPT Image Flare.

The OpenAI key is read from OPENAI_API_KEY for this process only. The manifest
lives in apps/web/lib/option-thumbnails.json so code and generated media stay in sync.
"""

import base64
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

MODEL = "gpt-image-2.5-flare"
API_URL = "https://api.openai.com/v1/images/generations"
ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "apps/web/lib/option-thumbnails.json"
OUTPUT_DIR = ROOT / "apps/web/public/options"


def request_image(api_key: str, prompt: str) -> bytes:
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "size": "1024x1024",
        "quality": "medium",
        "n": 1,
    }
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                body = json.loads(response.read().decode("utf-8"))
            return base64.b64decode(body["data"][0]["b64_json"])
        except (urllib.error.HTTPError, urllib.error.URLError, KeyError, IndexError, TypeError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Image generation failed after retries: {last_error}")


def save_webp(content: bytes, target: Path) -> None:
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_bytes(content)
    try:
        from PIL import Image
    except ImportError:
        temporary.replace(target.with_suffix(".png"))
        return
    with Image.open(temporary) as image:
        image.convert("RGB").save(target, "WEBP", quality=82, method=6)
    temporary.unlink()


def build_prompt(category: str, item: dict[str, str]) -> str:
    return (
        "Create a square cinematic UI option thumbnail for an AI film-generation preset. "
        f"Category: {item.get('label', category)}. "
        f"Visual meaning: {item.get('description', 'A clear cinematic preset.')} "
        "Make the image immediately communicate the option's meaning through subject, wardrobe, "
        "lighting, color, camera language, and period details. Premium film-studio interface style, "
        "high detail, no text, no logos, no watermarks."
    )


def main() -> int:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is required; the key is read only from the environment.")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    generated = 0
    for category, items in manifest.items():
        for item in items:
            slug = item["slug"]
            target = OUTPUT_DIR / category / f"{slug}.webp"
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                print(f"skipped {target.relative_to(ROOT)}")
                generated += 1
                continue
            content = request_image(api_key, build_prompt(category, item))
            save_webp(content, target)
            generated += 1
            print(f"generated {target.relative_to(ROOT)}")
            time.sleep(0.5)
    print(f"Generated {generated} option thumbnails with {MODEL}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
