#!/usr/bin/env python3
"""Compose exact Tuxingren assets and exact Chinese copy over Image 2 plates."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


FONT_CANDIDATES = (
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
)


def font(size: int) -> ImageFont.FreeTypeFont:
    for candidate in FONT_CANDIDATES:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    raise RuntimeError("No Chinese-capable system font found")


def add_label(draw: ImageDraw.ImageDraw, item: dict) -> None:
    text = item["text"]
    x, y = item.get("xy", [72, 72])
    size = int(item.get("size", 72))
    color = item.get("color", "#0A0A0A")
    draw.text((x, y), text, font=font(size), fill=color, spacing=8)
    if item.get("underline", False):
        bbox = draw.textbbox((x, y), text, font=font(size))
        underline_y = bbox[3] + max(5, size // 12)
        draw.line((bbox[0], underline_y, bbox[2], underline_y), fill=color, width=max(3, size // 18))


def add_arrow(draw: ImageDraw.ImageDraw, item: dict) -> None:
    """Draw a restrained relationship arrow."""
    x1, y1, x2, y2 = item["xy"]
    color = item.get("color", "#FF1010")
    width = int(item.get("width", 5))
    draw.line((x1, y1, x2, y2), fill=color, width=width)
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    length = int(item.get("head", 18))
    spread = math.pi / 7
    p1 = (x2 - length * math.cos(angle - spread), y2 - length * math.sin(angle - spread))
    p2 = (x2 - length * math.cos(angle + spread), y2 - length * math.sin(angle + spread))
    draw.polygon([(x2, y2), p1, p2], fill=color)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("spec", type=Path, help="JSON composition spec")
    args = parser.parse_args()
    root = args.spec.parent
    specs = json.loads(args.spec.read_text(encoding="utf-8"))

    for item in specs:
        with Image.open(root / item["background"]) as source:
            canvas = source.convert("RGBA")
        if canvas.size != (1152, 1536):
            # Some OpenAI-compatible gateways normalize the requested 3:4 size.
            # Normalize only the clean background plate before final delivery.
            canvas = canvas.resize((1152, 1536), Image.Resampling.LANCZOS)
        # New specs use three action assets. Keep the old single-character form
        # for backwards compatibility with earlier task folders.
        characters = item.get("characters")
        if characters is None:
            characters = [{
                "path": item["character"],
                "xy": item.get("character_xy", [70, 930]),
                "height": item.get("character_height", 420),
            }]
        for character_spec in characters:
            character_path = root / character_spec.get("path", character_spec.get("character"))
            with Image.open(character_path) as character_source:
                character = character_source.convert("RGBA")
            target_height = int(character_spec.get("height", character_spec.get("character_height", 360)))
            scale = target_height / character.height
            character = character.resize((round(character.width * scale), target_height), Image.Resampling.LANCZOS)
            x, y = character_spec.get("xy", [70, 930])
            canvas.alpha_composite(character, (int(x), int(y)))

        draw = ImageDraw.Draw(canvas)
        if item.get("title"):
            add_label(draw, item["title"])
        for note in item.get("notes", []):
            add_label(draw, note)
        for line in item.get("lines", []):
            draw.line(tuple(line["xy"]), fill=line.get("color", "#FF1010"), width=int(line.get("width", 5)))
        for arrow in item.get("arrows", []):
            add_arrow(draw, arrow)

        out = root / item["output"]
        out.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(out, format="PNG")
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
