#!/usr/bin/env python3
"""Turn a beat sheet into a timing animatic: one slate per shot, exact frame counts.

Watch it with a scratch voice track to hear whether the pace works before
anything is shot or rendered.

    python animatic.py sheet.json --out animatic.mp4
    python animatic.py sheet.json --out animatic.mp4 --gif animatic.gif

Needs Pillow, and ffmpeg and ffprobe on PATH (or set FFMPEG and FFPROBE to the
executables). After encoding, the frame count and frame rate of the file are
read back with ffprobe; a mismatch is an error.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

from ppc_core import PlanError, frames_to_timecode, load_json, parse_fps, timecode_to_frames
from render_sheet import BACK, DIM, INK, ROLE_COLOURS, RULE, pillow, wrap
from validate_sheet import validate


def tool(name: str) -> str:
    found = os.environ.get(name.upper()) or shutil.which(name)
    if not found:
        raise PlanError(f"{name} was not found; install FFmpeg, put it on PATH, or set {name.upper()}")
    return found


def slate(sheet: dict, beat: dict, size: tuple[int, int]):
    """The static part of one shot's frames. Layout is designed at 640x360 and scaled."""
    Image, ImageDraw, ImageFont = pillow()
    width, height = size
    k = width / 640
    image = Image.new("RGB", size, BACK)
    draw = ImageDraw.Draw(image)
    head, body, small = (ImageFont.load_default(size=round(s * k)) for s in (30, 18, 13))
    colour = ROLE_COLOURS.get(beat["role"], DIM)
    draw.rectangle([0, 0, round(8 * k), height], fill=colour)
    shot = beat["shot"]
    draw.text((24 * k, 16 * k), f"{beat['id']}  {beat['role']}", font=head, fill=colour)
    slow = ", slow motion" if shot.get("speed") == "slow" else ""
    draw.text((24 * k, 56 * k), f"{shot.get('size', '')}, {shot.get('move', '')}{slow}, {beat['frames']} frames",
              font=small, fill=DIM)
    for number, line in enumerate(wrap(draw, beat.get("visual", ""), body, round(590 * k))[:6]):
        draw.text((24 * k, (88 + 24 * number) * k), line, font=body, fill=INK)
    for number, line in enumerate(wrap(draw, beat["super"], head, round(590 * k))[:2]):
        draw.text((width / 2, (246 + 36 * number) * k), line, font=head, fill=ROLE_COLOURS["hero"], anchor="ma")
    return image, small


def frames(sheet: dict, size: tuple[int, int]):
    """Yield one image per frame of the film."""
    _, ImageDraw, _ = pillow()
    width, height = size
    k = width / 640
    rate = parse_fps(sheet["fps"])
    offset = timecode_to_frames(sheet.get("start_timecode", "00:00:00:00"), rate)
    total = sheet["total_frames"]
    for beat in sheet["beats"]:
        base, font = slate(sheet, beat, size)
        for frame in range(beat["start_frame"], beat["end_frame"]):
            image = base.copy()
            draw = ImageDraw.Draw(image)
            x0, x1, y = 24 * k, width - 24 * k, height - 24 * k
            draw.rectangle([x0, y, x1, y + 6 * k], fill=RULE)
            draw.rectangle([x0, y, x0 + (x1 - x0) * (frame + 1) / total, y + 6 * k], fill=INK)
            draw.text((x0, y - 22 * k), frames_to_timecode(offset + frame, rate), font=font, fill=INK)
            draw.text((x1, y - 22 * k), f"frame {frame + 1}/{total}", font=font, fill=DIM, anchor="ra")
            yield image


def encode(sheet: dict, out: Path, size: tuple[int, int]) -> None:
    ffmpeg = tool("ffmpeg")
    rate = parse_fps(sheet["fps"])
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-video_size", f"{size[0]}x{size[1]}", "-framerate", f"{rate.numerator}/{rate.denominator}",
               "-i", "pipe:0", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
               "-pix_fmt", "yuv420p", "-threads", "2", "-movflags", "+faststart", str(out)]
    out.parent.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for image in frames(sheet, size):
            process.stdin.write(image.tobytes())
        process.stdin.close()
    except (BrokenPipeError, OSError):
        pass  # ffmpeg stopped early; its message is reported below
    message = process.stderr.read().decode("utf-8", "replace").strip()
    if process.wait() != 0:
        raise PlanError(f"ffmpeg failed: {message or 'no message'}")


def probe(path: Path) -> tuple[int, Fraction]:
    """Frames actually decoded, and the stream frame rate."""
    command = [tool("ffprobe"), "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
               "stream=nb_read_frames,r_frame_rate", "-of", "default=noprint_wrappers=1", str(path)]
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise PlanError(f"ffprobe failed: {done.stderr.strip()}")
    fields = dict(line.split("=", 1) for line in done.stdout.split() if "=" in line)
    return int(fields["nb_read_frames"]), Fraction(fields["r_frame_rate"])


def make_gif(video: Path, gif: Path, width: int = 480, fps: int = 8) -> None:
    graph = (f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];"
             "[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none")
    gif.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run([tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video),
                           "-vf", graph, "-loop", "0", str(gif)], capture_output=True, text=True)
    if done.returncode:
        raise PlanError(f"ffmpeg failed: {done.stderr.strip()}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Render a timing animatic from a beat sheet.")
    parser.add_argument("sheet", help="beat sheet JSON")
    parser.add_argument("--out", required=True, help="MP4 to write")
    parser.add_argument("--gif", help="also write a small looping GIF")
    parser.add_argument("--size", default="640x360", help="video size, even numbers (default 640x360)")
    args = parser.parse_args(argv)
    try:
        try:
            width, height = (int(v) for v in args.size.lower().split("x"))
        except ValueError:
            raise PlanError("--size must look like 640x360") from None
        if width % 2 or height % 2 or width < 320 or height < 180 or abs(width / height - 16 / 9) > 0.01:
            raise PlanError("--size must be 16:9 with even numbers, at least 320x180")
        sheet = load_json(args.sheet)
        problems = validate(sheet)["errors"]
        if problems:
            raise PlanError(f"the sheet has {len(problems)} structural error(s); run validate_sheet.py first")
        out = Path(args.out)
        encode(sheet, out, (width, height))
        count, rate = probe(out)
        if count != sheet["total_frames"] or rate != parse_fps(sheet["fps"]):
            print(f"error: {out} has {count} frames at {rate}; the sheet says {sheet['total_frames']} at "
                  f"{sheet['fps']}", file=sys.stderr)
            return 1
        print(f"wrote {out}: {count} frames at {sheet['fps']} fps, confirmed with ffprobe")
        if args.gif:
            make_gif(out, Path(args.gif))
            print(f"wrote {args.gif}")
    except PlanError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
