#!/usr/bin/env python3
"""Generate a frame-accurate beat sheet for a product commercial.

    python beatsheet.py brief.json --structure hero-reveal --duration 30 --fps 25
    python beatsheet.py brief.json --structure problem-solution --duration 30 \
        --fps 29.97 --market us --out sheet.json --md sheet.md
    python beatsheet.py brief.json --structure problem-solution \
        --durations 60,30,15,6 --out-dir cutdowns

The brief format is in templates/brief.json. Without --out, --md, --csv or
--out-dir the sheet is printed as Markdown.
"""
from __future__ import annotations

import argparse
import csv
import io
import math
import re
import sys
from pathlib import Path

from map_features import load_brief, rank, recipe_for
from ppc_core import (DURATIONS, LENS_BY_SIZE, MARKET_SILENCE_S, PORTRAIT_LENS, PORTRAIT_ROLES, SOFTWARE, PlanError,
                      allocate, dump_json, fps_string, frames_to_timecode, legal_hold_seconds, legal_word_count, parse_fps,
                      silence_frames, template, timecode_to_frames, total_frames, write_text)

# Shortest readable length of a beat by role, in seconds (editorial floors).
ROLE_FLOOR_S = {"hook": 0.5, "tease": 0.5, "problem": 0.75, "tension": 0.5, "reveal": 1.0, "feature": 0.75,
                "proof": 1.0, "moment": 0.75, "payoff": 0.75, "hero": 1.0, "endcard": 1.5}


def fit_minimums(frames: list, minimums: list) -> list | None:
    """Raise short beats to their minimum, one frame at a time from the beat with most to spare."""
    if sum(minimums) > sum(frames):
        return None
    frames = list(frames)
    owed = sum(max(0, low - have) for have, low in zip(frames, minimums))
    frames = [max(have, low) for have, low in zip(frames, minimums)]
    for _ in range(owed):
        donor = max(range(len(frames)), key=lambda i: (frames[i] - minimums[i], -i))
        frames[donor] -= 1
    return frames


def bookend(items: list) -> list:
    """Strongest first, second strongest last: the two positions a viewer keeps."""
    if len(items) < 3:
        return list(items)
    return [items[0]] + items[2:] + [items[1]]


def build(brief: dict, structure: str, duration: int, fps="24", policy: str = "nominal",
          market: str = "online", start_tc: str | None = None) -> dict:
    structures = template("structures.json")["structures"]
    if structure not in structures:
        raise PlanError(f"unknown structure {structure!r}; use one of {', '.join(structures)}")
    if duration not in DURATIONS:
        raise PlanError(f"duration must be one of {', '.join(map(str, DURATIONS))} seconds")
    rate = parse_fps(fps)
    total = total_frames(duration, rate, policy)
    silence = silence_frames(market, rate)
    start_tc = start_tc or ("10:00:00:00" if market == "uk" else "00:00:00:00")
    offset = timecode_to_frames(start_tc, rate)
    spec = structures[structure]
    notes: list[str] = []
    if structure == "problem-solution" and not str((brief.get("problem") or {}).get("visual", "")).strip():
        raise PlanError("brief: problem-solution needs 'problem.visual'")
    if structure == "day-in-the-life" and duration == 6:
        notes.append("Day in the life is a weak fit for 6 s: it has room for one moment and one payoff.")

    software = str(brief["product"]["category"]).strip().lower() in SOFTWARE
    if software and structure == "hero-reveal":
        notes.append("Hero-reveal pictures describe a physical object. For software, rewrite them around the "
                     "device or one interface detail.")

    ranked = rank(brief["features"])
    # A claim whose qualification would have to stay up for more than half the film
    # cannot be made at that length, so the feature is left out.
    for legal in brief.get("legal_supers", []):
        hold = legal_hold_seconds(legal_word_count(legal["text"]), bool(legal.get("significant")), legal.get("lines", 1))
        if legal.get("feature") and hold > duration / 2 and any(f["id"] == legal["feature"] for f in ranked):
            ranked = [f for f in ranked if f["id"] != legal["feature"]]
            notes.append(f"'{legal['feature']}' left out: its qualification needs {hold} s, "
                         f"more than half of a {duration} s spot.")
    if not ranked:
        raise PlanError("brief: no feature can be filmed; give at least one a proof of demonstrable or visible")
    slots = sum(1 for beat in spec["durations"][str(duration)] if beat.get("feature_slot"))
    keep = min(slots, len(ranked))

    while True:
        chosen = ranked[:keep]
        ordered = bookend(chosen) if structure == "feature-montage" else chosen
        beats, taken, spare = [], 0, 0.0
        for source in spec["durations"][str(duration)]:
            beat = dict(source)
            if beat.get("feature_slot"):
                if taken >= len(ordered):
                    spare += beat["seconds"]
                    continue
                beat["_feature"] = ordered[taken]
                taken += 1
            beats.append(beat)
        if spare:
            receivers = [b for b in beats if "_feature" in b]
            for beat in receivers:
                beat["seconds"] += spare / len(receivers)
        frames = allocate([round(b["seconds"], 6) for b in beats], total)
        minimums = []
        for beat in beats:
            floor = ROLE_FLOOR_S[beat["role"]]
            if "_feature" in beat:
                floor = max(floor, recipe_for(beat["_feature"])["min_s"])
            minimums.append(math.ceil(floor * rate))
        fitted = fit_minimums(frames, minimums)
        if fitted:
            frames = fitted
            break
        if keep <= 1:
            raise PlanError(f"the beats cannot reach their minimum lengths in {duration} s")
        keep -= 1

    if len(ranked) > keep:
        notes.append("Features left out at this length: " + ", ".join(f["id"] for f in ranked[keep:]) + ".")
    if keep < slots:
        notes.append(f"{slots} feature slots, {keep} used; the spare time went to the remaining feature beats.")
    claims = [f["id"] for f in brief["features"] if f["proof"] == "claim"]
    if claims:
        notes.append("Claim only, not filmed (copy and legal): " + ", ".join(claims) + ".")

    name, brand = brief["product"]["name"], brief["brand"]
    problem = str((brief.get("problem") or {}).get("visual", "")).strip()
    outcome = str(brief["outcome"]["visual"]).strip()
    moments = [str(m) for m in brief.get("moments", [])]
    moment_beats = sum(1 for b in beats if "{moment}" in b["visual"])
    if len(moments) < moment_beats:
        notes.append("Fewer 'moments' in the brief than moment beats, so neighbouring beats share one. "
                     "Add moments to the brief.")

    out, cursor, moment_index = [], 0, 0
    for number, (beat, length) in enumerate(zip(beats, frames), 1):
        feature = beat.get("_feature")
        size, move = beat["size"], beat["move"]
        if size == "UI" and not software:  # a physical product has no full-frame interface to capture
            size, move = "CU", "slow-push"
        lens = PORTRAIT_LENS if not software and beat["role"] in PORTRAIT_ROLES else LENS_BY_SIZE[size]
        shot = {"size": size, "move": move, "speed": beat.get("speed", "normal"), "lens": lens}
        visual, proof = beat["visual"], ""
        if feature:
            recipe = recipe_for(feature)
            proof = recipe["proof"]
            if (structure == "day-in-the-life" and beat["size"] != "UI"
                    and recipe["size"] not in ("ECU", "CU", "UI")):
                # The moment sets the framing unless the action is too small to read in it.
                shot["light"] = recipe["light"]
            else:
                shot = {"size": recipe["size"], "move": recipe["move"], "speed": recipe["speed"],
                        "lens": recipe["lens"], "light": recipe["light"]}
            last = out[-1]["shot"] if out else {}
            if shot["size"] != "UI" and (last.get("size"), last.get("move")) == (shot["size"], shot["move"]):
                shot["move"] = "slow-push" if shot["move"] == "locked" else "locked"  # two alike read as a jump
        filled = recipe_for(feature)["visual"] if feature else ""
        moment = ""
        if "{moment}" in visual:
            # Never run the clock backwards: with too few moments, neighbours share one.
            position = moment_index * len(moments) // moment_beats if len(moments) < moment_beats else moment_index
            moment = moments[position] if moments else "A point in the day"
            moment_index += 1
        for key, value in (("{feature}", filled), ("{moment}", moment), ("{product}", name),
                           ("{brand}", brand["name"]), ("{problem}", problem), ("{outcome}", outcome)):
            visual = visual.replace(key, value.rstrip("."))
        visual = visual[0].upper() + visual[1:]
        text = beat.get("super", "")
        if beat["role"] == "endcard":
            text = " ".join(p for p in (brand.get("tagline", ""), brand["cta"]) if p).strip()
        elif feature and feature.get("super"):
            if duration == 6:
                notes.append(f"Super for '{feature['id']}' dropped: a 6 s spot carries the end card text only.")
            else:
                text = feature["super"]
        out.append({
            "id": f"B{number:02d}", "role": beat["role"], "start_frame": cursor, "frames": length,
            "end_frame": cursor + length, "tc_in": frames_to_timecode(offset + cursor, rate),
            "tc_out": frames_to_timecode(offset + cursor + length, rate), "seconds": round(float(length / rate), 3),
            "shot": shot, "visual": visual, "super": text, "feature": feature["id"] if feature else None,
            "proof": proof, "shows_product": bool(beat.get("shows_product")),
            "shows_brand": bool(beat.get("shows_brand")), "transition_in": beat.get("transition_in", "cut"),
        })
        cursor += length

    sheet = {
        "schema_version": 1,
        "product": {"name": name, "category": brief["product"]["category"]},
        "brand": {"name": brand["name"], "cta": brand["cta"]},
        "structure": structure, "duration_s": duration, "fps": fps_string(rate),
        "frame_count_policy": policy, "total_frames": total, "market": market, "start_timecode": start_tc,
        "beats": out,
        "legal_supers": [],
        "audio": [
            {"type": "audio window: music, voice and effects", "start_frame": silence, "end_frame": total - silence},
        ],
        "notes": notes,
    }
    place_legal(sheet, brief.get("legal_supers", []))
    return sheet


def legal_words(sheet: dict, legal: dict, start: int, end: int) -> int:
    """Words on screen with the legal super: its own plus the busiest overlapping beat's super.

    BCAP counts all text on screen at one time; brand names and logos are excluded.
    """
    brand = sheet["brand"]["name"].lower()
    busiest = 0
    for beat in sheet["beats"]:
        if beat["start_frame"] < end and beat["end_frame"] > start:
            text = re.sub(re.escape(brand), " ", beat.get("super", ""), flags=re.I) if brand else beat.get("super", "")
            busiest = max(busiest, legal_word_count(text))
    return legal_word_count(legal["text"]) + busiest


def place_legal(sheet: dict, legal_supers: list) -> None:
    rate, total = parse_fps(sheet["fps"]), sheet["total_frames"]
    for legal in legal_supers:
        target = legal.get("feature")
        if target:
            beat = next((b for b in sheet["beats"] if b["feature"] == target), None)
            if beat is None:
                sheet["notes"].append(f"Legal super for '{target}' omitted because the claim is not in this cut.")
                continue
        else:
            beat = sheet["beats"][-1]
        start, end = beat["start_frame"], beat["end_frame"]
        significant = bool(legal.get("significant"))
        # Widening the span can bring a wordier beat under the super, which lengthens
        # the hold, so repeat until the span stops changing (it can only grow).
        for _ in range(len(sheet["beats"]) + 1):
            hold = legal_hold_seconds(legal_words(sheet, legal, start, end), significant, legal.get("lines", 1))
            need = max(math.ceil(round(hold * float(rate), 6)), beat["frames"])
            if need > total:
                raise PlanError(f"legal super needs {hold} s, longer than the film; shorten it")
            first = min(beat["start_frame"], total - need)
            if (first, first + need) == (start, end):
                break
            start, end = first, first + need
        if end - start > total / 2:
            sheet["notes"].append(f"Legal super held {float((end - start) / rate):.1f} s, more than half the film: "
                                  "shorten it or move the claim to a longer version.")
        sheet["legal_supers"].append({"text": legal["text"], "feature": target, "significant": significant,
                                      "lines": legal.get("lines", 1), "start_frame": start, "end_frame": end})


def as_markdown(sheet: dict) -> str:
    rate = parse_fps(sheet["fps"])
    lines = [
        f"# {sheet['product']['name']}: {sheet['duration_s']} s {sheet['structure']}", "",
        f"{sheet['total_frames']} frames at {sheet['fps']} fps ({sheet['frame_count_policy']} count, "
        f"{float(sheet['total_frames'] / rate):.3f} s in clock time). Market: {sheet['market']}. "
        f"Start timecode {sheet['start_timecode']}. TC out is exclusive.", "",
        "| Beat | Role | TC in | TC out | Frames | Shot | Picture | Light and sound | Super |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for beat in sheet["beats"]:
        shot = beat["shot"]
        look = ", ".join(str(part) for part in (shot.get("size"), shot.get("move"), shot.get("lens"), shot.get("angle"))
                         if part)
        look += ", slow motion" if shot.get("speed") == "slow" else ""
        if beat.get("transition_in", "cut") != "cut":
            look += f"; in on {beat['transition_in']}"
        extra = ". ".join(str(part).rstrip(".") for part in
                          (shot.get("light"), beat.get("sound") and f"Sound: {beat['sound']}") if part)
        lines.append(f"| {beat['id']} | {beat['role']} | {beat['tc_in']} | {beat['tc_out']} | {beat['frames']} "
                     f"| {look} | {beat['visual']} | {extra} | {beat['super']} |")
    if sheet["legal_supers"]:
        lines += ["", "Legal supers:", ""]
        for legal in sheet["legal_supers"]:
            lines.append(f"- frames {legal['start_frame']} to {legal['end_frame']} (exclusive): {legal['text']}")
    window = sheet["audio"][0]
    lines += ["", f"All audio between frames {window['start_frame']} and {window['end_frame']} (end exclusive)."]
    if sheet["notes"]:
        lines += ["", "Notes:", ""] + [f"- {note}" for note in sheet["notes"]]
    return "\n".join(lines) + "\n"


def as_csv(sheet: dict) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["id", "role", "tc_in", "tc_out", "start_frame", "frames", "size", "move", "speed", "lens",
                     "light", "sound", "visual", "super", "feature", "transition_in"])
    for beat in sheet["beats"]:
        writer.writerow([beat["id"], beat["role"], beat["tc_in"], beat["tc_out"], beat["start_frame"],
                         beat["frames"], beat["shot"]["size"], beat["shot"]["move"], beat["shot"]["speed"],
                         beat["shot"].get("lens", ""), beat["shot"].get("light", ""), beat.get("sound", ""),
                         beat["visual"], beat["super"], beat["feature"] or "", beat["transition_in"]])
    return buffer.getvalue()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Generate a frame-accurate commercial beat sheet.")
    parser.add_argument("brief", help="brief JSON file (see templates/brief.json)")
    parser.add_argument("--structure", required=True,
                        choices=sorted(template("structures.json")["structures"]))
    length = parser.add_mutually_exclusive_group(required=True)
    length.add_argument("--duration", type=int, choices=DURATIONS, help="length in seconds")
    length.add_argument("--durations", help="comma-separated lengths, written to --out-dir")
    parser.add_argument("--fps", default="24", help="23.976, 24, 25, 29.97, 30, 50, 59.94, 60 or N/D (default 24)")
    parser.add_argument("--count", choices=("nominal", "fit"), default="nominal",
                        help="nominal: 30 s at 29.97 is 900 frames; fit: 899 (default nominal)")
    parser.add_argument("--market", choices=sorted(MARKET_SILENCE_S), default="online",
                        help="sets the head and tail silence (uk 0.24 s, au 0.5 s)")
    parser.add_argument("--start-tc", help="timecode of the first frame (default 10:00:00:00 for uk, else zero)")
    parser.add_argument("--out", help="write the sheet as JSON")
    parser.add_argument("--md", help="write the sheet as Markdown")
    parser.add_argument("--csv", help="write the sheet as CSV")
    parser.add_argument("--out-dir", help="folder for --durations output")
    args = parser.parse_args(argv)
    try:
        brief = load_brief(args.brief)
        options = dict(fps=args.fps, policy=args.count, market=args.market, start_tc=args.start_tc)
        if args.durations:
            if not args.out_dir or args.out or args.md or args.csv:
                raise PlanError("--durations writes to --out-dir; do not combine it with --out, --md or --csv")
            try:
                wanted = [int(d) for d in args.durations.split(",")]
            except ValueError:
                raise PlanError("--durations must look like 60,30,15,6") from None
            sheets = [build(brief, args.structure, d, **options) for d in wanted]
            slug = re.sub(r"[^a-z0-9]+", "-", brief["product"]["name"].lower()).strip("-") or "sheet"
            for sheet in sheets:
                stem = Path(args.out_dir) / f"{slug}-{args.structure}-{sheet['duration_s']}s"
                write_text(f"{stem}.json", dump_json(sheet))
                write_text(f"{stem}.md", as_markdown(sheet))
                print(f"wrote {stem}.json and .md: {len(sheet['beats'])} beats, {sheet['total_frames']} frames")
            return 0
        if args.out_dir:
            raise PlanError("--out-dir is only for --durations")
        sheet = build(brief, args.structure, args.duration, **options)
        for path, render in ((args.out, dump_json), (args.md, as_markdown), (args.csv, as_csv)):
            if path:
                write_text(path, render(sheet))
                print(f"wrote {path}")
        if not (args.out or args.md or args.csv):
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(as_markdown(sheet))
    except PlanError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
