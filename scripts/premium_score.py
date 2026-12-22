#!/usr/bin/env python3
"""Score a commercial against the premium-cue checklist (templates/premium-cues.json).

Seven cues are measured from the beat sheet. The rest are rated 0, 1 or 2 by a
person who has looked at frames or an edit, in a review file:

    python premium_score.py sheet.json --blank-review review.json
    python premium_score.py sheet.json --review review.json

The score ranks versions of one film against each other. It is not a prediction
of sales or of what an audience will think. Exit status: 0 scored, 1 a gate cue
was rated 0 or the score is below --min, 2 unreadable input.
"""
from __future__ import annotations

import argparse
import sys

from ppc_core import SOFTWARE, PlanError, dump_json, load_json, parse_fps, template, word_count, write_text
from validate_sheet import TRANSITIONS, validate


def measure(sheet: dict) -> dict:
    """Return {cue id: (rating 0-2 or None when it does not apply, what was measured)}."""
    rate = float(parse_fps(sheet["fps"]))
    spec = template("structures.json")["structures"][sheet["structure"]]
    beats, duration = sheet["beats"], sheet["duration_s"]
    out = {}

    average = sheet["total_frames"] / rate / len(beats)
    low, high = spec["asl_band_s"]
    if low <= average <= high:
        rating = 2
    else:
        rating = 1 if low * 0.75 <= average <= high * 1.25 else 0
    out["pace"] = (rating, f"average shot {average:.2f} s, band {low} to {high} s")

    product = [b for b in beats if b["shows_product"]]
    restless = [b for b in product if b["shot"].get("move") in ("whip", "handheld", "crash-zoom")]
    share = len(restless) / len(product) if product else 0
    out["moves"] = (2 if not restless else 1 if share <= 0.25 else 0,
                    f"{len(restless)} of {len(product)} product shots use whip or handheld")

    features = len({b.get("feature") for b in beats if b.get("feature")})
    limit = spec["max_features"].get(str(int(duration)))
    if limit is None:
        out["one-idea"] = (None, "no feature limit for this duration")
    else:
        out["one-idea"] = (2 if features <= limit else 1 if features == limit + 1 else 0,
                           f"{features} features, limit {limit}")

    words = sum(word_count(b["super"]) for b in beats if b["role"] != "endcard")
    words += sum(word_count(s.get("text", "")) for s in sheet.get("legal_supers", []))
    per_ten = words * 10 / duration
    out["text-load"] = (2 if per_ten <= 4 else 1 if per_ten <= 8 else 0,
                        f"{words} words before the end card, {per_ten:.1f} per 10 s")

    other = sum(1 for b in beats if b.get("transition_in", "cut") not in TRANSITIONS)
    out["transitions"] = (2 if other == 0 else 1 if other == 1 else 0, f"{other} effect transitions")

    end = beats[-1]["frames"] / rate if beats[-1]["role"] == "endcard" else 0.0
    good = 2.0 if duration <= 6 else 2.5
    # Half a frame of tolerance: integer frames cannot always hit a figure in seconds.
    slack = 0.5 / rate
    out["end-hold"] = (2 if end >= good - slack else 1 if end >= 1.5 - slack else 0, f"end card {end:.2f} s")

    if duration < 15:
        out["slow-detail"] = (None, "not applied under 15 s")
    elif str(sheet.get("product", {}).get("category", "")).strip().lower() in SOFTWARE:
        out["slow-detail"] = (None, "not applied to software: the study tested physical goods")
    else:
        slow = [b["frames"] / rate for b in product if b["shot"].get("speed") == "slow"]
        out["slow-detail"] = (0 if not slow else 2 if max(slow) >= 1.5 - slack else 1,
                              f"{len(slow)} slow-motion product shots")
    return out


def blank_review() -> dict:
    cues = template("premium-cues.json")["cues"]
    return {"reviewer": "", "what_was_reviewed": "",
            "ratings": {c["id"]: {"rating": None, "evidence": "", "question": c["question"],
                                  "anchors_0_1_2": c["anchors"]} for c in cues if c["kind"] == "review"}}


def score(sheet: dict, review: dict | None = None) -> dict:
    config = template("premium-cues.json")
    problems = validate(sheet)["errors"]
    if problems:
        raise PlanError(f"the sheet has {len(problems)} structural error(s); run validate_sheet.py first")
    ratings = (review or {}).get("ratings", {})
    if not isinstance(ratings, dict):
        raise PlanError("review: 'ratings' must be an object")
    known = {c["id"] for c in config["cues"] if c["kind"] == "review"}
    unknown = sorted(set(ratings) - known)
    if unknown:
        raise PlanError(f"review: unknown or automatic cue id(s): {', '.join(unknown)}")
    measured = measure(sheet)
    rows, earned, possible, unrated, gate_failed = [], 0, 0, [], []
    for cue in config["cues"]:
        if cue["kind"] == "auto":
            rating, evidence = measured[cue["id"]]
        else:
            entry = ratings.get(cue["id"], {})
            entry = entry if isinstance(entry, dict) else {"rating": entry}
            rating, evidence = entry.get("rating"), entry.get("evidence", "")
            if rating is None:
                unrated.append(cue["id"])
            elif not isinstance(rating, int) or isinstance(rating, bool) or rating not in (0, 1, 2):
                raise PlanError(f"review: rating for '{cue['id']}' must be 0, 1, 2 or null")
        if rating is not None:
            earned += cue["weight"] * rating
            possible += cue["weight"] * 2
            if rating == 0 and cue.get("gate"):
                gate_failed.append(cue["id"])
        rows.append({"cue": cue["id"], "kind": cue["kind"], "tier": cue["tier"], "weight": cue["weight"],
                     "rating": rating, "evidence": evidence})
    value = round(100 * earned / possible, 1) if possible else 0.0
    if gate_failed:
        band = "fails: " + ", ".join(gate_failed)
    elif unrated:
        band = "incomplete: no verdict until every review cue is rated"
    else:
        band = next(name for floor, name in config["bands"] if value >= floor)
    return {"score": value, "band": band, "unrated": unrated, "gate_failed": gate_failed, "cues": rows}


def as_text(result: dict) -> str:
    lines = [f"{'cue':18} {'kind':7} {'tier':10} w  r  evidence"]
    for row in result["cues"]:
        rating = "-" if row["rating"] is None else str(row["rating"])
        lines.append(f"{row['cue']:18} {row['kind']:7} {row['tier']:10} {row['weight']}  {rating}  {row['evidence']}")
    lines.append(f"score {result['score']} of 100 over {sum(r['rating'] is not None for r in result['cues'])} "
                 f"rated cues: {result['band']}")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Score a beat sheet against the premium-cue checklist.")
    parser.add_argument("sheet", help="beat sheet JSON")
    parser.add_argument("--review", help="review JSON with ratings for the cues a person has to judge")
    parser.add_argument("--blank-review", metavar="PATH", help="write an empty review file and exit")
    parser.add_argument("--min", type=float, help="exit 1 if the score is below this")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)
    try:
        if args.blank_review:
            write_text(args.blank_review, dump_json(blank_review()))
            print(f"wrote {args.blank_review}")
            return 0
        sheet = load_json(args.sheet)
        result = score(sheet, load_json(args.review) if args.review else None)
    except PlanError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    sys.stdout.write(dump_json(result) if args.json else as_text(result))
    below = args.min is not None and result["score"] < args.min
    return 1 if result["gate_failed"] or below else 0


if __name__ == "__main__":
    sys.exit(main())
