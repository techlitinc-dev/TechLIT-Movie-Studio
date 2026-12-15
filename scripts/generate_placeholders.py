#!/usr/bin/env python3
"""Generate local UI placeholders with the approved GPT Image Flare route.

The OpenAI key is read from OPENAI_API_KEY for this process only. It is never
written to the repository or printed to output.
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
OUTPUT_DIR = ROOT / "apps/web/public/placeholders"

PLACEHOLDERS = {
    "image-placeholder.png": (
        "A cinematic photorealistic product photography placeholder for an AI film studio: "
        "a polished blue soda can on a charcoal tabletop, soft window light, shallow depth of field, "
        "dark neutral background, no readable brand text."
    ),
    "video-placeholder.png": (
        "A cinematic 16:9 film still placeholder: a young woman in a white t-shirt sitting at a "
        "sunny seaside boardwalk cafe, naturalistic light, anamorphic composition, subtle film grain, "
        "no readable text."
    ),
    "audio-placeholder.png": (
        "A dark abstract audio waveform placeholder for an AI filmmaking studio: lime-green sound waves "
        "floating over a charcoal background, soft glow, premium interface artwork, no text."
    ),
    "project-placeholder.png": (
        "An atmospheric empty film-set placeholder: director's chair, camera tripod, soft haze, warm "
        "practical lights, dark cinematic production stage, no readable text."
    ),
    "hero-placeholder.png": (
        "A premium AI movie studio hero image: a director's control room with monitors showing film "
        "frames, dark charcoal and lime-green accent lighting, cinematic depth, no readable text."
    ),
}


def generate_one(api_key: str, filename: str, prompt: str) -> Path:
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "size": "1536x1024",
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
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI image request failed with HTTP {exc.code}: {details}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"OpenAI image request failed: {exc}") from exc

    try:
        encoded = body["data"][0]["b64_json"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"OpenAI image response did not include data[0].b64_json: {body}") from exc

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    source_target = OUTPUT_DIR / filename
    temporary = source_target.with_suffix(source_target.suffix + ".tmp")
    temporary.write_bytes(base64.b64decode(encoded))
    temporary.replace(source_target)
    try:
        from PIL import Image
    except ImportError:
        return source_target
    webp_target = source_target.with_suffix(".webp")
    with Image.open(source_target) as image:
        image.convert("RGB").save(webp_target, "WEBP", quality=84, method=6)
    source_target.unlink()
    return webp_target


def main() -> int:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is required; the key is read only from the environment.")
    generated = []
    for filename, prompt in PLACEHOLDERS.items():
        target = generate_one(api_key, filename, prompt)
        generated.append(target.relative_to(ROOT))
        print(f"generated {target.relative_to(ROOT)}")
        time.sleep(1)
    print(f"Generated {len(generated)} placeholders with {MODEL}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
