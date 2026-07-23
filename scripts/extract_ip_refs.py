#!/usr/bin/env python3
"""Extract clean identity and action references from the Tuxingren reference sheet."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


BOXES = {
    "robot": (68, 18, 292, 334),
    "shadow": (68, 342, 292, 680),
    "explorer": (68, 688, 292, 1018),
}

# Action-display crops from the identity sheet, kept as reusable transparent assets.
ACTION_BOXES = {
    "robot-rope": (719, 69, 901, 326),
    "robot-run": (953, 81, 1108, 326),
    "robot-arms": (1160, 97, 1298, 315),
    "robot-laptop": (1326, 129, 1504, 317),
    "shadow-run": (727, 410, 893, 640),
    "shadow-board": (942, 413, 1097, 653),
    "shadow-arms": (1129, 425, 1307, 664),
    "shadow-crossed": (1350, 424, 1505, 654),
    "explorer-magnifier": (724, 780, 871, 976),
    "explorer-run": (904, 764, 1090, 976),
    "explorer-arms": (1129, 770, 1272, 976),
    "explorer-gears": (1316, 776, 1489, 975),
}


def remove_light_backdrop(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    cleaned = []
    pixels = rgba.get_flattened_data() if hasattr(rgba, "get_flattened_data") else rgba.getdata()
    for r, g, b, _ in pixels:
        # The sheet uses near-white/gray panels. Transparent pixels are safe because
        # final cards use a white background; black outlines and red eyes remain.
        if r >= 222 and g >= 222 and b >= 222 and max(r, g, b) - min(r, g, b) < 18:
            cleaned.append((255, 255, 255, 0))
        else:
            cleaned.append((r, g, b, 255))
    rgba.putdata(cleaned)
    return rgba


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sheet", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--include-actions", action="store_true", help="also extract action-display crops")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(args.sheet) as sheet:
        for name, box in BOXES.items():
            crop = remove_light_backdrop(sheet.crop(box))
            crop.save(args.out_dir / f"{name}.png")
            print(args.out_dir / f"{name}.png")
        if args.include_actions:
            for name, box in ACTION_BOXES.items():
                crop = remove_light_backdrop(sheet.crop(box))
                crop.save(args.out_dir / f"{name}.png")
                print(args.out_dir / f"{name}.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
