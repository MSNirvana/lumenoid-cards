#!/usr/bin/env python3
"""Generate an identity-preserving scene through ggoo's JSON image-edit schema."""

from __future__ import annotations

import argparse
import base64
import os
import time
from pathlib import Path

import httpx


MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


def data_url(path: Path) -> str:
    mime = MIME_TYPES.get(path.suffix.lower())
    if not mime:
        raise ValueError(f"Unsupported image type: {path}")
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", action="append", required=True, type=Path, help="identity/style reference; repeatable")
    parser.add_argument("--prompt-file", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--model", default=os.getenv("TUXINGREN_IMAGE_MODEL", "gpt-image-2"))
    parser.add_argument("--size", default=os.getenv("TUXINGREN_IMAGE_SIZE", "1152x1536"))
    parser.add_argument("--quality", default=os.getenv("TUXINGREN_IMAGE_QUALITY", "high"))
    parser.add_argument("--output-format", default="png", choices=("png", "jpeg", "webp"))
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--attempts", type=int, default=3)
    args = parser.parse_args()

    base_url = os.getenv("OPENAI_BASE_URL", "").rstrip("/")
    api_key = os.getenv("OPENAI_API_KEY", "")
    if base_url != "https://api.ggoo.ai/v1":
        raise RuntimeError("OPENAI_BASE_URL must be https://api.ggoo.ai/v1")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing")
    if args.model != "gpt-image-2":
        raise RuntimeError("This workflow requires gpt-image-2")
    if args.out.exists() and not args.force:
        raise FileExistsError(f"Output exists; use --force or a versioned path: {args.out}")

    prompt = args.prompt_file.read_text(encoding="utf-8")
    payload = {
        "model": args.model,
        "prompt": prompt,
        "images": [{"image_url": data_url(path.expanduser().resolve())} for path in args.image],
        "size": args.size,
        "quality": args.quality,
        "output_format": args.output_format,
    }
    headers = {"Authorization": f"Bearer {api_key}"}
    endpoint = f"{base_url}/images/edits"

    response: httpx.Response | None = None
    for attempt in range(1, max(args.attempts, 1) + 1):
        response = httpx.post(endpoint, headers=headers, json=payload, timeout=360)
        if response.status_code < 500 and response.status_code != 429:
            break
        if attempt < args.attempts:
            retry_after = response.headers.get("retry-after")
            delay = min(int(retry_after) if retry_after and retry_after.isdigit() else 8 * attempt, 30)
            time.sleep(delay)

    assert response is not None
    if response.status_code >= 400:
        detail = response.text[:1200]
        raise RuntimeError(f"Image edit failed ({response.status_code}): {detail}")

    item = response.json()["data"][0]
    if item.get("b64_json"):
        content = base64.b64decode(item["b64_json"])
    elif item.get("url"):
        downloaded = httpx.get(item["url"], timeout=180)
        downloaded.raise_for_status()
        content = downloaded.content
    else:
        raise RuntimeError("Image response contained neither b64_json nor url")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(content)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
