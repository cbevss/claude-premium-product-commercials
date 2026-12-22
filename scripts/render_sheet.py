#!/usr/bin/env python3
"""Draw a beat sheet as a PNG: a proportional timeline and one row per beat.

    python render_sheet.py sheet.json --out sheet.png

Needs Pillow 10.1 or newer (pip install pillow).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ppc_core import PlanError, load_json, parse_fps
from validate_sheet import shape_problems

BACK, INK, DIM, RULE = (14, 17, 23), (236, 234, 228), (146, 150, 160), (44, 50, 62)
ROLE_COLOURS = {
    "hook": (232, 176, 74), "tease": (176, 132, 62), "reveal": (246, 214, 142), "problem": (196, 92, 84),
    "tension": (142, 66, 66), "feature": (86, 138, 186), "proof": (90, 168, 142), "moment": (128, 118, 178),
    "payoff": (160, 196, 130), "hero": (240, 196, 108), "endcard": (214, 212, 204),
}


def pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise PlanError("Pillow is needed to draw images: python -m pip install pillow") from None
    return Image, ImageDraw, ImageFont


def wrap(draw, text: str, font, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line] if line else lines


def draw_sheet(sheet: dict, width: int = 960):
    Image, ImageDraw, ImageFont = pillow()
    problems = shape_problems(sheet)
    if problems:
        raise PlanError("not a beat sheet: " + problems[0])
    rate = float(parse_fps(sheet["fps"]))
    big, mid, small = (ImageFont.load_default(size=s) for s in (26, 15, 13))
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    columns = {"id": 24, "time": 68, "shot": 196, "picture": 330, "super": 720}
    rows = []
    for beat in sheet["beats"]:
        picture = wrap(probe, beat.get("visual", ""), small, columns["super"] - columns["picture"] - 16)
        words = wrap(probe, beat["super"], small, width - columns["super"] - 20)
        rows.append((beat, picture, words, max(2, len(picture), len(words)) * 17 + 12))
    legal = []
    for item in sheet.get("legal_supers", []):
        legal += wrap(probe, f"Legal super, frames {item['start_frame']} to {item['end_frame']}: {item.get('text', '')}",
                      small, width - 48)
    height = 170 + sum(r[3] for r in rows) + 24 + (17 * len(legal) + 8 if legal else 0)
    image = Image.new("RGB", (width, height), BACK)
    draw = ImageDraw.Draw(image)
    product = sheet.get("product", {}).get("name", "")
    draw.text((24, 18), f"{product}  |  {sheet['duration_s']} s  |  {sheet['structure']}", font=big, fill=INK)
    draw.text((24, 56), f"{sheet['total_frames']} frames at {sheet['fps']} fps, {len(sheet['beats'])} shots, "
                        f"average {sheet['total_frames'] / rate / len(sheet['beats']):.2f} s, market {sheet['market']}",
              font=mid, fill=DIM)
    left, right, total = 24, width - 24, sheet["total_frames"]
    for beat in sheet["beats"]:
        x0 = left + (right - left) * beat["start_frame"] / total
        x1 = left + (right - left) * beat["end_frame"] / total
        draw.rectangle([x0, 86, max(x0 + 1, x1 - 2), 122], fill=ROLE_COLOURS.get(beat["role"], DIM))
        if x1 - x0 > 30:
            draw.text((x0 + 5, 97), beat["id"], font=small, fill=BACK)
    step = 1 if sheet["duration_s"] <= 15 else 5 if sheet["duration_s"] <= 30 else 10
    for second in range(0, int(sheet["duration_s"]) + 1, step):
        x = left + (right - left) * second / sheet["duration_s"]
        draw.line([x, 124, x, 129], fill=DIM)
        draw.text((min(x, right - 22), 131), f"{second}s", font=small, fill=DIM)
    for name, label in (("id", "beat"), ("time", "TC in / frames"), ("shot", "role / shot"),
                        ("picture", "picture"), ("super", "super")):
        draw.text((columns[name], 152), label, font=small, fill=DIM)
    y = 170
    for beat, picture, words, row_height in rows:
        draw.line([24, y, width - 24, y], fill=RULE)
        draw.rectangle([24, y + 8, 28, y + row_height - 8], fill=ROLE_COLOURS.get(beat["role"], DIM))
        draw.text((columns["id"] + 10, y + 8), beat["id"], font=small, fill=INK)
        draw.text((columns["time"], y + 8), beat.get("tc_in", str(beat["start_frame"])), font=small, fill=INK)
        draw.text((columns["time"], y + 25), f"{beat['frames']} fr", font=small, fill=DIM)
        shot = beat["shot"]
        slow = ", slow" if shot.get("speed") == "slow" else ""
        draw.text((columns["shot"], y + 8), beat["role"], font=small, fill=INK)
        draw.text((columns["shot"], y + 25), f"{shot.get('size', '')} {shot.get('move', '')}{slow}",
                  font=small, fill=DIM)
        for number, line in enumerate(picture):
            draw.text((columns["picture"], y + 8 + 17 * number), line, font=small, fill=INK)
        for number, line in enumerate(words):
            draw.text((columns["super"], y + 8 + 17 * number), line, font=small, fill=ROLE_COLOURS["hero"])
        y += row_height
    if legal:
        draw.line([24, y, width - 24, y], fill=RULE)
    for number, line in enumerate(legal):
        draw.text((24, y + 8 + 17 * number), line, font=small, fill=DIM)
    return image


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Draw a beat sheet as a PNG.")
    parser.add_argument("sheet", help="beat sheet JSON")
    parser.add_argument("--out", required=True, help="PNG to write")
    parser.add_argument("--width", type=int, default=960)
    args = parser.parse_args(argv)
    try:
        if args.width < 900:
            raise PlanError("--width must be at least 900 for the columns to fit")
        image = draw_sheet(load_json(args.sheet), args.width)
    except PlanError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    image.save(args.out, optimize=True)
    print(f"wrote {args.out} ({image.width}x{image.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
