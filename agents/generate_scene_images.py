"""
The Fairview Archives — Scene Image Generator
Usage: python generate_scene_images.py <story_folder> <image_output_folder>

Reads scene_prompts.json from <story_folder>, generates images via nano banana API,
saves originals and compressed versions (≤800KB) into <image_output_folder>.
"""

import sys
import os
import json
import time
import base64
import requests
from io import BytesIO

try:
    from PIL import Image
except ImportError:
    print("ERROR: Pillow is required. Run: pip install Pillow")
    sys.exit(1)

# ──────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────
API_KEY = "sk-9gCXod5V1a6OR2KZ80Ce60805aCc4a2bA2A9A0Cc78D5C2A1"
API_URL = "https://api.apiyi.com/v1beta/models/gemini-3.1-flash-image-preview:generateContent"
MAX_COMPRESSED_SIZE = 800 * 1024  # 800KB
REQUEST_TIMEOUT = 300
RETRY_COUNT = 2
RETRY_DELAY = 5


def generate_image(prompt: str) -> bytes | None:
    """Call nano banana API to generate a single image. Returns raw PNG bytes or None."""
    for attempt in range(1, RETRY_COUNT + 1):
        try:
            resp = requests.post(
                API_URL,
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "responseModalities": ["IMAGE"],
                        "imageConfig": {"aspectRatio": "9:16", "imageSize": "1K"},
                    },
                },
                timeout=REQUEST_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()
            img_b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
            return base64.b64decode(img_b64)
        except Exception as e:
            print(f"    [Attempt {attempt}/{RETRY_COUNT}] Error: {e}")
            if attempt < RETRY_COUNT:
                print(f"    Retrying in {RETRY_DELAY}s...")
                time.sleep(RETRY_DELAY)
    return None


def compress_image(raw_bytes: bytes, max_size: int = MAX_COMPRESSED_SIZE) -> bytes:
    """Compress PNG to JPEG, iteratively reducing quality until ≤ max_size."""
    img = Image.open(BytesIO(raw_bytes))
    if img.mode == "RGBA":
        bg = Image.new("RGB", img.size, (0, 0, 0))
        bg.paste(img, mask=img.split()[3])
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    # Try quality levels from 95 down to 20
    for quality in range(95, 15, -5):
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        if buf.tell() <= max_size:
            return buf.getvalue()

    # Last resort: resize
    while True:
        w, h = img.size
        img = img.resize((int(w * 0.85), int(h * 0.85)), Image.LANCZOS)
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=30, optimize=True)
        if buf.tell() <= max_size:
            return buf.getvalue()


def main():
    if len(sys.argv) < 3:
        print("Usage: python generate_scene_images.py <story_folder> <image_output_folder>")
        sys.exit(1)

    story_folder = sys.argv[1]
    output_folder = sys.argv[2]

    # Read prompts
    prompts_path = os.path.join(story_folder, "scene_prompts.json")
    if not os.path.exists(prompts_path):
        print(f"ERROR: {prompts_path} not found. Generate prompts first.")
        sys.exit(1)

    with open(prompts_path, "r", encoding="utf-8") as f:
        scene_prompts = json.load(f)

    # Create output folder
    os.makedirs(output_folder, exist_ok=True)

    total = len(scene_prompts)
    success = 0
    failed = []

    print(f"\n{'='*60}")
    print(f"  Fairview Archives — Scene Image Generator")
    print(f"  Story: {story_folder}")
    print(f"  Output: {output_folder}")
    print(f"  Scenes to generate: {total}")
    print(f"{'='*60}\n")

    for i, scene in enumerate(scene_prompts, 1):
        scene_id = scene["media_scene_id"]
        prompt = scene["prompt"]

        print(f"[{i}/{total}] Generating {scene_id}...")
        print(f"  Prompt: {prompt[:80]}...")

        raw = generate_image(prompt)
        if raw is None:
            print(f"  FAILED: Could not generate {scene_id}")
            failed.append(scene_id)
            continue

        # Save original
        original_path = os.path.join(output_folder, f"{scene_id}_original.png")
        with open(original_path, "wb") as f:
            f.write(raw)
        original_kb = len(raw) / 1024
        print(f"  Original saved: {original_path} ({original_kb:.0f}KB)")

        # Compress and save
        compressed = compress_image(raw)
        compressed_path = os.path.join(output_folder, f"{scene_id}.jpg")
        with open(compressed_path, "wb") as f:
            f.write(compressed)
        compressed_kb = len(compressed) / 1024
        print(f"  Compressed saved: {compressed_path} ({compressed_kb:.0f}KB)")

        success += 1

        # Rate limiting: small delay between requests
        if i < total:
            time.sleep(2)

    print(f"\n{'='*60}")
    print(f"  DONE: {success}/{total} images generated")
    if failed:
        print(f"  FAILED: {', '.join(failed)}")
    print(f"  Output folder: {output_folder}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
