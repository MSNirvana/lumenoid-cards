#!/usr/bin/env python3
"""Place exact, hand-written Chinese copy into preplanned scene-safe zones.

The input scene must already contain the environment, props, and all three IP
characters. This script never pastes or modifies character assets.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


CANVAS_SIZE = (1152, 1536)
SKILL_ROOT = Path(__file__).resolve().parent.parent
BRUSH_FONT = SKILL_ROOT / "assets/fonts/MaShanZheng-Regular.ttf"
PEN_FONT = SKILL_ROOT / "assets/fonts/LXGWWenKai-Light.ttf"
SANS_FONTS = (
    Path("/System/Library/Fonts/STHeiti Medium.ttc"),
    Path("/System/Library/Fonts/Hiragino Sans GB.ttc"),
)


def load_font(size: int, family: str = "brush") -> ImageFont.FreeTypeFont:
    if family in ("brush", "brush-heavy"):
        candidates = (BRUSH_FONT,)
    elif family == "pen":
        candidates = (PEN_FONT,)
    else:
        candidates = SANS_FONTS
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    raise RuntimeError(f"No usable {family} font found")


def text_width(text: str, font: ImageFont.FreeTypeFont) -> int:
    box = font.getbbox(text)
    return box[2] - box[0]


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, max_lines: int) -> list[str]:
    explicit = text.split("\n")
    lines: list[str] = []
    for part in explicit:
        current = ""
        for char in part:
            candidate = current + char
            if current and text_width(candidate, font) > max_width:
                lines.append(current)
                current = char
            else:
                current = candidate
        if current or not part:
            lines.append(current)
    if len(lines) > max_lines:
        raise ValueError(f"Text needs {len(lines)} lines but max_lines={max_lines}: {text}")
    return lines


def fit_text(text: str, size: int, family: str, max_width: int, max_lines: int) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    current = size
    while current >= 24:
        fnt = load_font(current, family)
        try:
            lines = wrap_text(text, fnt, max_width, max_lines)
        except ValueError:
            current -= 2
            continue
        if all(text_width(line, fnt) <= max_width for line in lines):
            return fnt, lines
        current -= 2
    raise ValueError(f"Unable to fit text in {max_width}px: {text}")


def ink_coverage(scene: Image.Image, rect: tuple[int, int, int, int]) -> float:
    crop = scene.convert("RGB").crop(rect)
    pixels = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
    total = max(crop.width * crop.height, 1)
    ink = 0
    for r, g, b in pixels:
        if min(r, g, b) < 218 or (r > 145 and r > g * 1.35 and r > b * 1.25):
            ink += 1
    return ink / total


def intersects(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def draw_arrow(draw: ImageDraw.ImageDraw, xy: list[int], color: str, width: int) -> None:
    x1, y1, x2, y2 = xy
    midx = (x1 + x2) // 2
    midy = (y1 + y2) // 2 + 3
    draw.line((x1, y1, midx, midy, x2, y2), fill=color, width=width, joint="curve")
    angle = math.atan2(y2 - midy, x2 - midx)
    head = max(14, width * 3)
    spread = math.pi / 7
    p1 = (x2 - head * math.cos(angle - spread), y2 - head * math.sin(angle - spread))
    p2 = (x2 - head * math.cos(angle + spread), y2 - head * math.sin(angle + spread))
    draw.polygon([(x2, y2), p1, p2], fill=color)


def render_label(scene: Image.Image, label: dict, avoid_rects: list[list[int]]) -> None:
    text = label["text"]
    x, y = map(int, label["xy"])
    max_width = int(label.get("max_width", 700))
    size = int(label.get("size", 64))
    max_lines = int(label.get("max_lines", 2))
    color = label.get("color", "#0A0A0A")
    rotation = float(label.get("rotation", 0))
    family = label.get("font", "brush")
    line_gap = int(label.get("line_gap", max(6, size // 8)))
    font, lines = fit_text(text, size, family, max_width, max_lines)

    widths = [text_width(line, font) for line in lines]
    ascent, descent = font.getmetrics()
    line_height = ascent + descent
    content_w = max(widths) if widths else 1
    content_h = len(lines) * line_height + max(0, len(lines) - 1) * line_gap
    pad = max(18, size // 3)
    layer = Image.new("RGBA", (content_w + pad * 2, content_h + pad * 2 + 16), (255, 255, 255, 0))
    draw = ImageDraw.Draw(layer)
    stroke_width = int(label.get("stroke_width", max(2, size // 28) if family == "brush-heavy" else 0))

    ty = pad
    for line in lines:
        draw.text((pad, ty), line, font=font, fill=color, stroke_width=stroke_width, stroke_fill=color)
        ty += line_height + line_gap

    underline = label.get("underline")
    if underline:
        uy = pad + content_h + 4
        points = [(pad + 2, uy), (pad + content_w // 3, uy + 2), (pad + (content_w * 2) // 3, uy - 1), (pad + content_w, uy + 3)]
        underline_width = int(label.get("underline_width", max(2, size // 24)))
        draw.line(points, fill=underline, width=underline_width, joint="curve")
        if label.get("underline_style") == "double-brush":
            second = [(px, py + max(7, underline_width + 3) + (index % 2) * 2) for index, (px, py) in enumerate(points)]
            draw.line(second, fill=underline, width=max(2, underline_width - 2), joint="curve")

    rotated = layer.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
    placed = (x, y, x + rotated.width, y + rotated.height)
    if placed[0] < 0 or placed[1] < 0 or placed[2] > scene.width or placed[3] > scene.height:
        raise ValueError(f"Label outside canvas: {text} -> {placed}")
    for rect in avoid_rects:
        if intersects(placed, tuple(map(int, rect))):
            raise ValueError(f"Label intersects avoid_rect {rect}: {text}")

    coverage = ink_coverage(scene, placed)
    max_coverage = float(label.get("max_ink_coverage", 0.08))
    if coverage > max_coverage:
        raise ValueError(
            f"Label zone is too busy ({coverage:.1%} > {max_coverage:.1%}): {text}; move it to a true carrier/negative space"
        )

    scene.alpha_composite(rotated, (x, y))
    leader = label.get("leader")
    if leader:
        draw_arrow(ImageDraw.Draw(scene), leader, label.get("leader_color", "#FF1010"), int(label.get("leader_width", 5)))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("spec", type=Path, help="JSON text plan")
    args = parser.parse_args()
    root = args.spec.parent
    data = json.loads(args.spec.read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else data.get("items", [])

    for item in items:
        with Image.open(root / item["input"]) as source:
            scene = source.convert("RGBA")
        if scene.size != CANVAS_SIZE:
            scene = scene.resize(CANVAS_SIZE, Image.Resampling.LANCZOS)
        avoid_rects = item.get("avoid_rects", [])
        for label in item.get("labels", []):
            render_label(scene, label, avoid_rects)
        out = root / item["output"]
        out.parent.mkdir(parents=True, exist_ok=True)
        scene.convert("RGB").save(out, format="PNG")
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
