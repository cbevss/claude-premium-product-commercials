#!/usr/bin/env python3
"""Check the structure and timing of a commercial beat sheet (JSON).

Errors are facts that make the sheet wrong: frames that do not add up to the
duration, gaps, a missing structural beat, a legal super held too short, audio
inside the head or tail silence. Warnings are editorial heuristics.

    python validate_sheet.py sheet.json
    python validate_sheet.py sheet.json --strict --json

Exit status: 0 pass, 1 errors (or warnings with --strict), 2 unreadable input.
"""
from __future__ import annotations

import argparse
import math
import sys

from beatsheet import ROLE_FLOOR_S, legal_words
from ppc_core import (PlanError, dump_json, frames_to_timecode, legal_hold_seconds, load_json, parse_fps,
                      silence_frames, template, timecode_to_frames, total_frames, word_count)

TRANSITIONS = {"cut", "dissolve", "match-cut", "fade-from-black", "fade-to-black"}
BRAND_BY_S = 5.0
BEAT_KEYS = ("id", "role", "start_frame", "frames", "end_frame", "shot", "super", "shows_product", "shows_brand")


def is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def shape_problems(sheet: dict) -> list[str]:
    """Missing or mistyped fields that would stop the other checks from running."""
    problems = [f"missing '{key}'" for key in
                ("structure", "duration_s", "fps", "total_frames", "market", "beats", "brand") if key not in sheet]
    if problems:
        return problems
    if not isinstance(sheet["beats"], list) or not sheet["beats"]:
        return ["'beats' must be a non-empty list"]
    if not isinstance(sheet["duration_s"], (int, float)) or isinstance(sheet["duration_s"], bool):
        return ["'duration_s' must be a number"]
    if not is_int(sheet["total_frames"]):
        return ["'total_frames' must be a whole number"]
    for number, beat in enumerate(sheet["beats"], 1):
        if not isinstance(beat, dict):
            problems.append(f"beat {number} is not an object")
            continue
        missing = [key for key in BEAT_KEYS if key not in beat]
        if missing:
            problems.append(f"beat {number} is missing {', '.join(missing)}")
            continue
        if not all(is_int(beat[key]) for key in ("start_frame", "frames", "end_frame")):
            problems.append(f"beat {number}: start_frame, frames and end_frame must be whole numbers")
        if not isinstance(beat["shot"], dict) or not isinstance(beat["super"], str):
            problems.append(f"beat {number}: 'shot' must be an object and 'super' a string")
    for key in ("legal_supers", "audio"):
        items = sheet.get(key, [])
        if not isinstance(items, list) or not all(
                isinstance(i, dict) and is_int(i.get("start_frame")) and is_int(i.get("end_frame")) for i in items):
            problems.append(f"'{key}' must be a list of objects with whole-number start_frame and end_frame")
    return problems


def validate(sheet: dict) -> dict:
    errors: list[dict] = []
    warnings: list[dict] = []

    def error(code, message, beat=None):
        errors.append({"code": code, "beat": beat, "message": message})

    def warn(code, message, beat=None):
        warnings.append({"code": code, "beat": beat, "message": message})

    for problem in shape_problems(sheet):
        error("E01", problem)
    if errors:
        return {"errors": errors, "warnings": warnings}

    try:
        rate = parse_fps(sheet["fps"])
        expected = total_frames(sheet["duration_s"], rate, sheet.get("frame_count_policy", "nominal"))
        silence = silence_frames(sheet["market"], rate)
        offset = timecode_to_frames(sheet.get("start_timecode", "00:00:00:00"), rate)
    except PlanError as problem:
        error("E02", str(problem))
        return {"errors": errors, "warnings": warnings}

    beats, total = sheet["beats"], sheet["total_frames"]
    if total != expected:
        error("E03", f"total_frames is {total}; {sheet['duration_s']} s at {sheet['fps']} fps is {expected}")

    cursor = 0
    for beat in beats:
        ident = beat["id"]
        if beat["frames"] <= 0 or beat["end_frame"] - beat["start_frame"] != beat["frames"]:
            error("E04", "frames must be positive and equal end_frame minus start_frame", ident)
        if beat["start_frame"] != cursor:
            kind = "gap" if beat["start_frame"] > cursor else "overlap"
            error("E04", f"{kind}: starts at frame {beat['start_frame']}, previous beat ends at {cursor}", ident)
        cursor = beat["end_frame"]
        for key, frame in (("tc_in", beat["start_frame"]), ("tc_out", beat["end_frame"])):
            if key in beat and frame >= 0 and beat[key] != frames_to_timecode(offset + frame, rate):
                error("E09", f"{key} {beat[key]} should be {frames_to_timecode(offset + frame, rate)}", ident)
        floor = ROLE_FLOOR_S.get(beat["role"])
        if floor is None:
            error("E06", f"unknown role {beat['role']!r}; use one of {', '.join(ROLE_FLOOR_S)}", ident)
        elif beat["frames"] < math.ceil(floor * rate):
            error("E08", f"{beat['frames']} frames is under the {floor} s floor for a {beat['role']} beat", ident)
        if beat.get("transition_in", "cut") not in TRANSITIONS:
            warn("W10", f"transition {beat['transition_in']!r} draws attention to the edit", ident)

    spent = sum(beat["frames"] for beat in beats)
    if spent != total or cursor != total:
        error("E05", f"beats add up to {spent} frames and end at frame {cursor}; the film is {total} frames")

    structures = template("structures.json")["structures"]
    spec = structures.get(sheet["structure"])
    roles = [beat["role"] for beat in beats]
    if spec is None:
        error("E13", f"unknown structure {sheet['structure']!r}; use one of {', '.join(structures)}")
    else:
        # Six seconds has no room for every act, so only the end card and the opening act are required.
        required = [r for r in spec["order"] if sheet["duration_s"] > 6 or r not in ("tease", "proof")]
        missing = [r for r in required if r not in roles]
        for role in missing:
            error("E07", f"{sheet['structure']} needs a '{role}' beat")
        first = [roles.index(r) for r in required if r in roles]
        if not missing and first != sorted(first):
            error("E07", f"{sheet['structure']} expects the order {' then '.join(required)}")
    if roles[-1] != "endcard":
        error("E07", "the last beat must be the end card")

    shown = [beat for beat in beats if beat["shows_product"]]
    if not shown:
        error("E10", "the product is never on screen")

    for legal in sheet.get("legal_supers", []):
        start, end = legal["start_frame"], legal["end_frame"]
        if start < 0 or end > total or end <= start:
            error("E11", f"legal super '{legal.get('text', '')}' runs outside the film")
            continue
        words = legal_words(sheet, legal, start, end)
        hold = legal_hold_seconds(words, bool(legal.get("significant")), legal.get("lines", 1))
        need = math.ceil(round(hold * float(rate), 6))
        if end - start < need:
            message = f"legal super is held {end - start} frames; {words} words on screen need {need} under BCAP"
            if sheet["market"] == "uk":
                error("E11", message)
            else:
                warn("W09", message + " (a UK rule, used here as a guide)")

    for cue in sheet.get("audio", []):
        if (cue["start_frame"] < silence or cue["end_frame"] > total - silence):
            error("E12", f"'{cue.get('type', 'audio')}' enters the {silence}-frame head or tail silence "
                         f"required for market '{sheet['market']}'")

    seconds = float(total / rate) if total else 0.0
    if shown and spec and shown[0]["start_frame"] / float(rate) > spec["product_by_s"] + 2 / float(rate):
        warn("W01", f"product first appears after {spec['product_by_s']} s", shown[0]["id"])
    branded = [beat for beat in beats if beat["shows_brand"] and beat["role"] != "endcard"]
    if not branded or branded[0]["start_frame"] / float(rate) >= BRAND_BY_S:
        warn("W02", f"no brand cue before the end card within the first {BRAND_BY_S:g} s")
    if spec:
        low, high = spec["asl_band_s"]
        average = seconds / len(beats)
        if not low <= average <= high:
            warn("W03", f"average shot length {average:.2f} s is outside {low} to {high} s for {sheet['structure']}")
        limit = spec["max_features"].get(str(int(sheet["duration_s"])))
        features = {beat.get("feature") for beat in beats if beat.get("feature")}
        if limit is not None and len(features) > limit:
            warn("W08", f"{len(features)} features; {limit} is the most this structure carries at this length")
    for beat in beats:
        words = word_count(beat["super"])
        if words and beat["role"] != "endcard" and beat["frames"] / float(rate) < 1.0 + 0.2 * words:
            warn("W04", f"{words}-word super on a {beat['frames'] / float(rate):.2f} s beat; "
                        f"allow {1.0 + 0.2 * words:.1f} s or cut words", beat["id"])
    end = beats[-1]
    if end["role"] == "endcard":
        cta = str(sheet["brand"].get("cta", "")).strip()
        if not end["super"].strip() or (cta and cta.lower() not in end["super"].lower()):
            warn("W05", "the end card does not carry the call to action", end["id"])
        minimum = 2.0 if sheet["duration_s"] >= 15 else 1.5
        if end["frames"] < math.floor(minimum * rate):
            warn("W06", f"end card is shorter than {minimum} s", end["id"])
    for first_beat, second in zip(beats, beats[1:]):
        a, b = first_beat["shot"], second["shot"]
        if a.get("size") == b.get("size") and a.get("move") == b.get("move") and a.get("size") != "UI":
            warn("W07", f"same size and move as the shot before ({b.get('size')}, {b.get('move')})", second["id"])
    return {"errors": errors, "warnings": warnings}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Validate a commercial beat sheet.")
    parser.add_argument("sheet", help="beat sheet JSON written by beatsheet.py or by hand")
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)
    try:
        report = validate(load_json(args.sheet))
    except PlanError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    failed = bool(report["errors"]) or (args.strict and bool(report["warnings"]))
    if args.json:
        sys.stdout.write(dump_json({**report, "ok": not failed}))
    else:
        for level in ("errors", "warnings"):
            for item in report[level]:
                where = f" {item['beat']}" if item["beat"] else ""
                print(f"{level[:-1].upper():7} {item['code']}{where}: {item['message']}")
        print(f"{len(report['errors'])} error(s), {len(report['warnings'])} warning(s): "
              f"{'FAIL' if failed else 'PASS'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
