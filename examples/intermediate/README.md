# Intermediate: an app, problem to solution, for UK television

Demonstrates a 30 s sheet at 25 fps for Pantry Finch, a fictional meal-planning app, with 6-frame head and tail silence, a BCAP-timed legal super, a filled review file and a drawn sheet.

```bash
python scripts/map_features.py examples/intermediate/app-brief.json --structure problem-solution --duration 30
python scripts/beatsheet.py examples/intermediate/app-brief.json --structure problem-solution --duration 30 --fps 25 --market uk --out examples/intermediate/app-30s.json --md examples/intermediate/app-30s.md
python scripts/validate_sheet.py examples/intermediate/app-30s.json
python scripts/premium_score.py examples/intermediate/app-30s.json --review examples/intermediate/review.json
python scripts/render_sheet.py examples/intermediate/app-30s.json --out assets/previews/app-30s-sheet.png
```

Expected result: [app-30s.md](app-30s.md) with 10 beats and 750 frames; the validator passes with no warnings; the score is 82.8 over 13 rated cues (slow motion is not applied to software); the PNG is 960 px wide. Rendering needs Pillow 10.1 or newer.

Status: Tested with Python 3.13.14 and Pillow 13.0.0.

The ratings in [review.json](review.json) are illustrative: no footage of this fictional app exists. They show the format and how a weak rating (flat inserts, plastic-looking fridge) points to a fix before the score is raised.
