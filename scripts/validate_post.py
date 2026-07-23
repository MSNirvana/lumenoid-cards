#!/usr/bin/env python3
"""Validate a Tuxingren Thought Cards delivery folder."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image


REQUIRED_FILES = ("source.md", "analysis.md", "outline.md", "bgm.md", "publish-copy.md")
VALID_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
EXPECTED_SIZE = (1152, 1536)


def analyze_image(path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    with Image.open(path) as image:
        width, height = image.size
        ratio = width / height
        if abs(ratio - 0.75) > 0.025:
            errors.append(f"{path.name}: ratio {width}:{height} is not close to 3:4")
        if (width, height) != EXPECTED_SIZE:
            errors.append(
                f"{path.name}: size is {width}x{height}; expected {EXPECTED_SIZE[0]}x{EXPECTED_SIZE[1]}"
            )

        sample = image.convert("RGB")
        sample.thumbnail((120, 120))
        if hasattr(sample, "get_flattened_data"):
            pixels = list(sample.get_flattened_data())
        else:
            pixels = list(sample.getdata())
        total = max(len(pixels), 1)
        white = sum(1 for r, g, b in pixels if r >= 235 and g >= 235 and b >= 235) / total
        red = sum(1 for r, g, b in pixels if r >= 150 and r >= g * 1.45 and r >= b * 1.35) / total
        foreign = sum(
            1
            for r, g, b in pixels
            if max(r, g, b) - min(r, g, b) >= 55
            and not (r >= 140 and r >= g * 1.35 and r >= b * 1.25)
        ) / total
        if white < 0.55:
            warnings.append(f"{path.name}: white/near-white coverage is only {white:.0%}")
        if red < 0.001:
            warnings.append(f"{path.name}: almost no red pixels detected; verify the laser-infinity eyes")
        if foreign > 0.10:
            warnings.append(f"{path.name}: non-red color coverage is {foreign:.0%}; verify palette discipline")
    return errors, warnings


def validate(root: Path) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    if not root.is_dir():
        print(f"ERROR: task directory does not exist: {root}")
        return 2

    for filename in REQUIRED_FILES:
        path = root / filename
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"missing or empty: {filename}")

    images_dir = root / "images"
    images = sorted(
        path for path in images_dir.iterdir() if path.is_file() and path.suffix.lower() in VALID_SUFFIXES
    ) if images_dir.is_dir() else []
    cover_images = [path for path in images if path.name == "00-cover.png"]
    body_images = [path for path in images if path.name != "00-cover.png"]
    if len(cover_images) > 1:
        errors.append("images/: only one 00-cover.png is allowed")
    if not 3 <= len(body_images) <= 5:
        errors.append(f"images/: expected 3-5 body images, found {len(body_images)}")

    prompts_dir = root / "prompts"
    prompts = sorted(prompts_dir.glob("*.md")) if prompts_dir.is_dir() else []
    if len(prompts) != len(images):
        errors.append(f"prompts/: found {len(prompts)} prompts for {len(images)} images")

    text_plan_path = root / "text-plan.json"
    legacy_plan_path = root / "composition.json"
    if text_plan_path.is_file():
        try:
            plan_data = json.loads(text_plan_path.read_text(encoding="utf-8"))
            items = plan_data if isinstance(plan_data, list) else plan_data.get("items", [])
            if len(items) != len(body_images):
                errors.append(f"text-plan.json: found {len(items)} items for {len(body_images)} body images")
            for item in items:
                if "characters" in item or "character" in item:
                    errors.append("text-plan.json: new workflow must not paste character assets")
                scene = root / item.get("input", "")
                if not scene.is_file() or "working/scenes" not in scene.as_posix():
                    errors.append(f"text-plan.json: missing full scene input: {item.get('input')}")
                output = root / item.get("output", "")
                if not output.is_file() or output.parent != images_dir:
                    errors.append(f"text-plan.json: missing final image output: {item.get('output')}")
        except (json.JSONDecodeError, AttributeError, TypeError) as exc:
            errors.append(f"text-plan.json: invalid structure: {exc}")
    elif legacy_plan_path.is_file():
        warnings.append("legacy composition.json detected; new tasks should use integrated scenes + text-plan.json")
    else:
        errors.append("missing text-plan.json (or legacy composition.json)")

    cover_plan_path = root / "text-plan-cover.json"
    if cover_images:
        if not cover_plan_path.is_file():
            errors.append("missing text-plan-cover.json for 00-cover.png")
        else:
            try:
                cover_data = json.loads(cover_plan_path.read_text(encoding="utf-8"))
                cover_items = cover_data if isinstance(cover_data, list) else cover_data.get("items", [])
                if len(cover_items) != 1:
                    errors.append(f"text-plan-cover.json: expected 1 item, found {len(cover_items)}")
                for item in cover_items:
                    scene = root / item.get("input", "")
                    if not scene.is_file() or "working/scenes" not in scene.as_posix():
                        errors.append(f"text-plan-cover.json: missing full scene input: {item.get('input')}")
                    output = root / item.get("output", "")
                    if not output.is_file() or output.name != "00-cover.png" or output.parent != images_dir:
                        errors.append(f"text-plan-cover.json: missing final cover output: {item.get('output')}")
            except (json.JSONDecodeError, AttributeError, TypeError) as exc:
                errors.append(f"text-plan-cover.json: invalid structure: {exc}")

    for image in images:
        image_errors, image_warnings = analyze_image(image)
        errors.extend(image_errors)
        warnings.extend(image_warnings)

    print(f"Task: {root}")
    print(f"Images: {len(images)} ({len(body_images)} body + {len(cover_images)} cover) | Prompts: {len(prompts)}")
    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS (visual identity still requires human inspection)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task_directory", type=Path)
    args = parser.parse_args()
    return validate(args.task_directory.expanduser().resolve())


if __name__ == "__main__":
    sys.exit(main())
