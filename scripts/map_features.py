#!/usr/bin/env python3
"""Map product features to shots.

Reads a brief (see templates/brief.json), ranks the features, and prints the
shot that would prove each one. A feature whose proof is "claim" cannot be
shown on camera; it is listed separately so it can go to copy and legal.

    python map_features.py brief.json
    python map_features.py brief.json --structure problem-solution --duration 30
    python map_features.py brief.json --slots 3 --json
"""
from __future__ import annotations

import argparse
import sys

from ppc_core import DURATIONS, PlanError, dump_json, load_json, template

PROOF = {"demonstrable": 0, "visible": 1, "claim": 2}


def load_brief(path) -> dict:
    brief = load_json(path)
    check_brief(brief)
    return brief


def check_brief(brief: dict) -> None:
    types = template("shot-recipes.json")["types"]
    for section, keys in (("product", ("name", "category")), ("brand", ("name", "cta"))):
        block = brief.get(section)
        if not isinstance(block, dict) or any(not str(block.get(k, "")).strip() for k in keys):
            raise PlanError(f"brief: '{section}' needs {', '.join(keys)}")
    outcome = brief.get("outcome")
    if not isinstance(outcome, dict) or not str(outcome.get("visual", "")).strip():
        raise PlanError("brief: 'outcome.visual' must describe what the viewer sees when the product has worked")
    features = brief.get("features")
    if not isinstance(features, list) or not features:
        raise PlanError("brief: 'features' must be a non-empty list")
    seen = set()
    for number, feature in enumerate(features, 1):
        if not isinstance(feature, dict):
            raise PlanError(f"brief: feature {number} must be an object")
        ident = str(feature.get("id", "")).strip()
        if not ident or ident in seen:
            raise PlanError(f"brief: feature {number} needs a unique 'id'")
        seen.add(ident)
        if feature.get("type") not in types:
            raise PlanError(f"brief: feature '{ident}': type must be one of {', '.join(sorted(types))}")
        if feature.get("proof") not in PROOF:
            raise PlanError(f"brief: feature '{ident}': proof must be demonstrable, visible or claim")
        priority = feature.get("priority")
        if not isinstance(priority, int) or isinstance(priority, bool) or priority < 1:
            raise PlanError(f"brief: feature '{ident}': priority must be a whole number, 1 is highest")
        if not str(feature.get("detail", "")).strip():
            raise PlanError(f"brief: feature '{ident}': 'detail' must say what is on screen")
    for legal in brief.get("legal_supers", []):
        if not str(legal.get("text", "")).strip():
            raise PlanError("brief: every legal super needs 'text'")
        lines = legal.get("lines", 1)
        if not isinstance(lines, int) or isinstance(lines, bool) or lines < 1:
            raise PlanError("brief: a legal super's 'lines' must be a whole number, 1 or more")
        if legal.get("feature") and legal["feature"] not in seen:
            raise PlanError(f"brief: legal super refers to unknown feature '{legal['feature']}'")


def rank(features: list) -> list:
    """Shootable features by priority, then strength of proof, then brief order."""
    shootable = [(f["priority"], PROOF[f["proof"]], i, f) for i, f in enumerate(features) if f["proof"] != "claim"]
    return [item[3] for item in sorted(shootable, key=lambda item: item[:3])]


def recipe_for(feature: dict) -> dict:
    recipe = dict(template("shot-recipes.json")["types"][feature["type"]])
    detail = str(feature["detail"]).strip().rstrip(".")
    recipe["visual"] = recipe["visual"].format(detail=detail)
    recipe["visual"] = recipe["visual"][0].upper() + recipe["visual"][1:]
    return recipe


def slot_count(structure: str, duration: int) -> int:
    structures = template("structures.json")["structures"]
    if structure not in structures:
        raise PlanError(f"unknown structure {structure!r}; use one of {', '.join(structures)}")
    return sum(1 for beat in structures[structure]["durations"][str(duration)] if beat.get("feature_slot"))


def map_features(brief: dict, slots: int | None = None) -> dict:
    ranked = rank(brief["features"])
    keep = len(ranked) if slots is None else min(slots, len(ranked))
    mapped = []
    for feature in ranked[:keep]:
        entry = {"feature": feature["id"], "type": feature["type"], "priority": feature["priority"],
                 "proof_level": feature["proof"]}
        entry.update(recipe_for(feature))
        mapped.append(entry)
    dropped = [{"feature": f["id"], "reason": "no slot left at this length"} for f in ranked[keep:]]
    dropped += [{"feature": f["id"], "reason": "claim only: nothing to film; send to copy and legal"}
                for f in brief["features"] if f["proof"] == "claim"]
    return {"product": brief["product"]["name"], "slots": slots, "mapped": mapped, "not_filmed": dropped}


def as_markdown(result: dict) -> str:
    lines = [f"# Feature-to-shot map: {result['product']}", "",
             "| Feature | Shot | Move | Lens | Min s | On screen | What makes it believable |",
             "|---|---|---|---|---|---|---|"]
    for item in result["mapped"]:
        lines.append(f"| {item['feature']} ({item['type']}) | {item['size']} | {item['move']} | {item['lens']} "
                     f"| {item['min_s']} | {item['visual']} | {item['proof']} |")
    if result["not_filmed"]:
        lines += ["", "Not filmed:", ""]
        lines += [f"- {item['feature']}: {item['reason']}" for item in result["not_filmed"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Map product features to shots.")
    parser.add_argument("brief", help="brief JSON file (see templates/brief.json)")
    parser.add_argument("--slots", type=int, help="keep only this many features")
    parser.add_argument("--structure", help="with --duration, take the slot count from that beat template")
    parser.add_argument("--duration", type=int, choices=DURATIONS)
    parser.add_argument("--json", action="store_true", help="print JSON instead of a Markdown table")
    args = parser.parse_args(argv)
    try:
        if bool(args.structure) != bool(args.duration):
            raise PlanError("give --structure and --duration together")
        if args.structure and args.slots is not None:
            raise PlanError("use either --slots or --structure with --duration")
        if args.slots is not None and args.slots < 1:
            raise PlanError("--slots must be at least 1")
        slots = slot_count(args.structure, args.duration) if args.structure else args.slots
        result = map_features(load_brief(args.brief), slots)
    except PlanError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    sys.stdout.write(dump_json(result) if args.json else as_markdown(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
