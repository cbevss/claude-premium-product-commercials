"""The generator, the validator, the feature map and the scorer."""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from beatsheet import as_csv, as_markdown, build, fit_minimums  # noqa: E402
from direct_sheet import blank, direct, undirected  # noqa: E402
from map_features import check_brief, load_brief, map_features  # noqa: E402
from ppc_core import DURATIONS, RATES, PlanError, template  # noqa: E402
from premium_score import blank_review, score  # noqa: E402
from validate_sheet import validate  # noqa: E402

STRUCTURES = list(template("structures.json")["structures"])
BRIEFS = [ROOT / "templates/brief.json", ROOT / "examples/basic/kettle-brief.json",
          ROOT / "examples/intermediate/app-brief.json", ROOT / "examples/advanced/saas-brief.json"]


@pytest.fixture(scope="module")
def brief():
    return load_brief(ROOT / "templates/brief.json")


def codes(report, level="errors"):
    return {item["code"] for item in report[level]}


def test_template_seconds_sum_to_each_duration():
    for name, spec in template("structures.json")["structures"].items():
        for duration in DURATIONS:
            beats = spec["durations"][str(duration)]
            assert sum(b["seconds"] for b in beats) == pytest.approx(duration), (name, duration)
            assert beats[-1]["role"] == "endcard"
            assert sum(bool(b.get("feature_slot")) for b in beats) <= spec["max_features"][str(duration)]


@pytest.mark.parametrize("structure", STRUCTURES)
@pytest.mark.parametrize("duration", DURATIONS)
def test_every_generated_sheet_is_frame_exact(brief, structure, duration):
    for fps in RATES:
        for policy in ("nominal", "fit"):
            sheet = build(brief, structure, duration, fps, policy, "uk")
            assert sum(b["frames"] for b in sheet["beats"]) == sheet["total_frames"]
            assert validate(sheet)["errors"] == [], (fps, policy)


@pytest.mark.parametrize("path", BRIEFS, ids=lambda p: p.stem)
def test_shipped_briefs_load_and_build(path):
    brief = load_brief(path)
    for duration in DURATIONS:
        assert validate(build(brief, "problem-solution", duration, "25"))["errors"] == []


def test_committed_sheets_match_the_generator():
    cases = [("examples/basic/kettle-brief.json", "examples/basic/kettle-6s.json", "hero-reveal", 6, "25", "online"),
             ("examples/basic/kettle-brief.json", "examples/basic/kettle-30s.json", "hero-reveal", 30, "25", "online"),
             ("examples/intermediate/app-brief.json", "examples/intermediate/app-30s.json",
              "problem-solution", 30, "25", "uk")]
    cases += [("examples/advanced/saas-brief.json",
               f"examples/advanced/cutdowns/ledgerwren-problem-solution-{d}s.json", "problem-solution", d,
               "29.97", "us") for d in DURATIONS]
    for brief_path, sheet_path, structure, duration, fps, market in cases:
        expected = json.loads((ROOT / sheet_path).read_text(encoding="utf-8"))
        assert build(load_brief(ROOT / brief_path), structure, duration, fps, market=market) == expected, sheet_path


def test_beats_that_do_not_sum_are_rejected(brief):
    sheet = build(brief, "hero-reveal", 30, "25")
    short = copy.deepcopy(sheet)
    short["beats"][-1]["frames"] -= 1
    short["beats"][-1]["end_frame"] -= 1
    assert "E05" in codes(validate(short))
    long = copy.deepcopy(sheet)
    long["total_frames"] += 1
    assert {"E03", "E05"} <= codes(validate(long))


def test_gap_overlap_order_and_missing_end_card(brief):
    sheet = build(brief, "problem-solution", 30, "25")
    gap = copy.deepcopy(sheet)
    gap["beats"][2]["start_frame"] += 3
    assert "E04" in codes(validate(gap))
    order = copy.deepcopy(sheet)
    order["beats"][0]["role"], order["beats"][1]["role"] = "reveal", "reveal"
    order["beats"][3]["role"] = "problem"
    assert "E07" in codes(validate(order))
    noend = copy.deepcopy(sheet)
    noend["beats"][-1]["role"] = "hero"
    assert "E07" in codes(validate(noend))


def test_silence_legal_hold_and_shape_errors(brief):
    sheet = build(brief, "hero-reveal", 30, "25", market="uk")
    early = copy.deepcopy(sheet)
    early["audio"][0]["start_frame"] = 0
    assert "E12" in codes(validate(early))
    rushed = copy.deepcopy(sheet)
    rushed["legal_supers"][0]["end_frame"] = rushed["legal_supers"][0]["start_frame"] + 25
    assert "E11" in codes(validate(rushed))
    assert "E01" in codes(validate({"beats": []}))
    broken = copy.deepcopy(sheet)
    del broken["beats"][0]["shot"]
    assert "E01" in codes(validate(broken))


def test_heuristic_warnings(brief):
    sheet = build(brief, "hero-reveal", 30, "25")
    wordy = copy.deepcopy(sheet)
    wordy["beats"][1]["super"] = "far too many words to read in two seconds flat"
    wordy["beats"][-1]["super"] = "Pour it properly."
    assert {"W04", "W05"} <= codes(validate(wordy), "warnings")


def test_claims_are_never_filmed_and_priority_wins(brief):
    result = map_features(brief, slots=2)
    assert [m["feature"] for m in result["mapped"]] == ["spout", "hold"]
    assert "loved" in {d["feature"] for d in result["not_filmed"]}
    every = build(brief, "feature-montage", 60, "25")
    assert "loved" not in {b["feature"] for b in every["beats"]}


def test_recipe_minimums_and_long_qualification(brief):
    for structure in STRUCTURES:
        sheet = build(brief, structure, 6, "25")
        recipes = template("shot-recipes.json")["types"]
        types = {f["id"]: f["type"] for f in brief["features"]}
        for beat in sheet["beats"]:
            if beat["feature"]:
                assert beat["frames"] >= recipes[types[beat["feature"]]]["min_s"] * 25 - 1
        assert "hold" not in {b["feature"] for b in sheet["beats"]}
        assert sheet["legal_supers"] == []
    assert fit_minimums([10, 40], [20, 20]) == [20, 30]
    assert fit_minimums([10, 10], [15, 15]) is None


@pytest.mark.parametrize("mutate", [
    lambda b: b.pop("brand"),
    lambda b: b.pop("outcome"),
    lambda b: b.update(features=[]),
    lambda b: b["features"][0].update(type="magic"),
    lambda b: b["features"][0].update(proof="trust me"),
    lambda b: b["features"][0].update(priority="1"),
    lambda b: b["features"][1].update(id=b["features"][0]["id"]),
    lambda b: b.update(legal_supers=[{"text": "x", "feature": "nope"}]),
])
def test_bad_briefs_are_refused(brief, mutate):
    bad = copy.deepcopy(brief)
    mutate(bad)
    with pytest.raises(PlanError):
        check_brief(bad)


def test_text_outputs(brief):
    sheet = build(brief, "hero-reveal", 15, "29.97")
    assert "00:00:00;00" in as_markdown(sheet)
    assert len(as_csv(sheet).strip().splitlines()) == len(sheet["beats"]) + 1


def test_scorer_needs_a_review_for_a_verdict(brief):
    sheet = build(brief, "hero-reveal", 30, "25")
    assert score(sheet)["band"].startswith("incomplete")
    review = blank_review()
    for entry in review["ratings"].values():
        entry["rating"] = 2
    best = score(sheet, review)
    by_cue = {row["cue"]: row["rating"] for row in best["cues"]}
    assert by_cue["text-load"] == 1  # 20 words in 30 s, including the legal super
    assert best["score"] == 96.7 and best["band"] == "reads premium"
    review["ratings"]["honesty"]["rating"] = 0
    assert score(sheet, review)["gate_failed"] == ["honesty"]
    review["ratings"]["honesty"]["rating"] = 3
    with pytest.raises(PlanError):
        score(sheet, review)
    with pytest.raises(PlanError):
        score(sheet, {"ratings": {"made-up": {"rating": 1}}})


def test_cue_file_is_well_formed():
    cues = template("premium-cues.json")["cues"]
    assert len({c["id"] for c in cues}) == len(cues)
    for cue in cues:
        assert cue["tier"] in ("research", "craft", "heuristic") and len(cue["anchors"]) == 3 and cue["source"]


def test_directions_retime_and_replace_legal(brief):
    sheet = build(brief, "hero-reveal", 30, "29.97", market="uk")
    assert direct(sheet, blank(sheet)) == sheet
    before = {b["id"]: b["frames"] for b in sheet["beats"]}
    moved = direct(sheet, {"beats": {"B04": {"frames": before["B04"] - 12, "light": "one strip"},
                                     "B09": {"frames": before["B09"] + 12, "visual": "New picture"}}})
    assert validate(moved)["errors"] == []
    hold = next(b for b in moved["beats"] if b["feature"] == "hold")
    assert moved["legal_supers"][0]["start_frame"] == hold["start_frame"] == \
        sheet["legal_supers"][0]["start_frame"] - 12
    assert "one strip" in as_markdown(moved)
    assert "B09" not in undirected(sheet, moved)[0]


@pytest.mark.parametrize("changes", [
    {"B01": {"frames": 1}}, {"B99": {"visual": "x"}}, {"B01": {"colour": "red"}}, {"B01": {"frames": "50"}},
    {"B01": {"shows_product": "yes"}}, {"B01": "x"},
])
def test_bad_directions_are_refused(brief, changes):
    with pytest.raises(PlanError):
        direct(build(brief, "hero-reveal", 30, "25"), {"beats": changes})


def test_committed_directed_sheet_matches():
    folder = ROOT / "examples/basic"
    sheet, notes, expected = (json.loads((folder / name).read_text(encoding="utf-8")) for name in
                              ("kettle-6s.json", "kettle-6s-directions.json", "kettle-6s-directed.json"))
    result = direct(sheet, notes)
    assert result == expected
    assert undirected(sheet, result) == []


def test_physical_products_get_no_interface_framing_and_time_runs_forward(brief):
    short = copy.deepcopy(brief)
    short["moments"] = ["06:40", "15:00"]
    for structure in STRUCTURES:
        for duration in DURATIONS:
            sheet = build(short, structure, duration, "25")
            assert "UI" not in {b["shot"]["size"] for b in sheet["beats"]}, (structure, duration)
    day = [b["visual"][:5] for b in build(short, "day-in-the-life", 30, "25")["beats"] if b["feature"]]
    assert day == sorted(day) and set(day) == {"06:40", "15:00"}


def test_short_legal_hold_is_an_error_only_in_the_uk(brief):
    sheet = build(brief, "hero-reveal", 30, "25", market="us")
    sheet["legal_supers"][0]["end_frame"] -= 25
    report = validate(sheet)
    assert "E11" not in codes(report) and "W09" in codes(report, "warnings")
