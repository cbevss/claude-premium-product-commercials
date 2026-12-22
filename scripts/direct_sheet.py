#!/usr/bin/env python3
"""Apply a director's changes to a beat sheet and recompute everything that depends on them.

    python direct_sheet.py sheet.json --blank directions.json
    python direct_sheet.py sheet.json --directions directions.json --out directed.json --md directed.md

--blank writes the current value of every editable field for you to rewrite.
Beats left out of the directions file keep their values. If "frames" changes,
start and end frames, timecode and legal supers are recalculated; the beats
must still add up to the film.

Exit status: 0 written and valid, 1 written but the validator reports errors,
2 the directions cannot be applied.
"""
from __future__ import annotations

import argparse
import copy
import sys

from beatsheet import as_csv, as_markdown, place_legal
from ppc_core import PlanError, dump_json, frames_to_timecode, load_json, parse_fps, timecode_to_frames, write_text
from validate_sheet import shape_problems, validate

BEAT_FIELDS = ("visual", "super", "sound", "transition_in")
SHOT_FIELDS = ("size", "move", "speed", "lens", "angle", "light")
FLAGS = ("shows_product", "shows_brand")


def blank(sheet: dict) -> dict:
    """Every editable field with its present value."""
    beats = {}
    for beat in sheet["beats"]:
        entry = {"frames": beat["frames"]}
        entry.update({key: beat.get(key, "") for key in BEAT_FIELDS})
        entry.update({key: beat["shot"].get(key, "") for key in SHOT_FIELDS})
        entry.update({key: beat[key] for key in FLAGS})
        beats[beat["id"]] = entry
    return {"beats": beats}


def direct(sheet: dict, directions: dict) -> dict:
    """Return a new sheet with the directions applied."""
    problems = shape_problems(sheet)
    if problems:
        raise PlanError("not a beat sheet: " + problems[0])
    wanted = directions.get("beats")
    if not isinstance(wanted, dict):
        raise PlanError("directions: 'beats' must be an object keyed by beat id")
    out = copy.deepcopy(sheet)
    known = {beat["id"]: beat for beat in out["beats"]}
    for ident, changes in wanted.items():
        if ident not in known:
            raise PlanError(f"directions: no beat {ident!r}; the sheet has {', '.join(known)}")
        if not isinstance(changes, dict):
            raise PlanError(f"directions: {ident} must be an object")
        beat = known[ident]
        for key, value in changes.items():
            if key == "frames":
                valid = isinstance(value, int) and not isinstance(value, bool) and value > 0
            elif key in FLAGS:
                valid = isinstance(value, bool)
            elif key in BEAT_FIELDS + SHOT_FIELDS:
                valid = isinstance(value, str)
            else:
                raise PlanError(f"directions: {ident}: unknown field {key!r}; use frames, "
                                f"{', '.join(BEAT_FIELDS + SHOT_FIELDS + FLAGS)}")
            if not valid:
                raise PlanError(f"directions: {ident}: {key} has the wrong type or value: {value!r}")
            target = beat["shot"] if key in SHOT_FIELDS else beat
            if value != "" or key in target:  # an untouched blank adds nothing
                target[key] = value

    spent, total = sum(beat["frames"] for beat in out["beats"]), out["total_frames"]
    if spent != total:
        verb = "remove" if spent > total else "add"
        raise PlanError(f"directions: beats add up to {spent} frames, the film is {total}; {verb} {abs(spent - total)}")
    rate = parse_fps(out["fps"])
    offset = timecode_to_frames(out.get("start_timecode", "00:00:00:00"), rate)
    cursor = 0
    for beat in out["beats"]:
        beat["start_frame"], beat["end_frame"] = cursor, cursor + beat["frames"]
        beat["tc_in"] = frames_to_timecode(offset + cursor, rate)
        cursor = beat["end_frame"]
        beat["tc_out"] = frames_to_timecode(offset + cursor, rate)
        beat["seconds"] = round(float(beat["frames"] / rate), 3)
    timing = [(beat["frames"], beat["super"]) for beat in sheet["beats"]]
    if timing != [(beat["frames"], beat["super"]) for beat in out["beats"]]:
        out["legal_supers"] = []
        place_legal(out, sheet.get("legal_supers", []))
    return out


def undirected(before: dict, after: dict) -> list[str]:
    """Beats that still carry the generated picture line, or have no light written."""
    lines = []
    same = [b["id"] for a, b in zip(before["beats"], after["beats"]) if a.get("visual") == b.get("visual")]
    dark = [b["id"] for b in after["beats"] if not b["shot"].get("light") and b["role"] != "endcard"]
    if same:
        lines.append("picture unchanged: " + ", ".join(same))
    if dark:
        lines.append("no light written: " + ", ".join(dark))
    return lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Apply directions to a beat sheet and retime it.")
    parser.add_argument("sheet", help="beat sheet JSON written by beatsheet.py")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--blank", metavar="PATH", help="write a directions file with the current values and exit")
    action.add_argument("--directions", metavar="PATH", help="directions JSON to apply")
    parser.add_argument("--out", help="write the directed sheet as JSON")
    parser.add_argument("--md", help="write it as Markdown")
    parser.add_argument("--csv", help="write it as CSV")
    args = parser.parse_args(argv)
    try:
        sheet = load_json(args.sheet)
        if args.blank:
            problems = shape_problems(sheet)
            if problems:
                raise PlanError("not a beat sheet: " + problems[0])
            write_text(args.blank, dump_json(blank(sheet)))
            print(f"wrote {args.blank}")
            return 0
        if not (args.out or args.md or args.csv):
            raise PlanError("give at least one of --out, --md or --csv")
        result = direct(sheet, load_json(args.directions))
        for path, render in ((args.out, dump_json), (args.md, as_markdown), (args.csv, as_csv)):
            if path:
                write_text(path, render(result))
                print(f"wrote {path}")
    except PlanError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    for line in undirected(sheet, result):
        print(line)
    report = validate(result)
    for item in report["errors"] + report["warnings"]:
        print(f"{item['code']} {item['beat'] or ''}: {item['message']}")
    print(f"{len(report['errors'])} error(s), {len(report['warnings'])} warning(s)")
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
