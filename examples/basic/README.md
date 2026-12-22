# Basic: a hardware hero reveal

Demonstrates one brief producing a 6 s and a 30 s hero-reveal sheet for Vessa K1, a fictional pour-over kettle. The point to notice is what the 6 s version refuses to carry: the temperature feature needs a qualification that would hold for 5.4 s, so the generator leaves the claim out rather than squeezing it in.

Run from the repository root:

```bash
python scripts/beatsheet.py examples/basic/kettle-brief.json --structure hero-reveal --duration 6 --fps 25 --out examples/basic/kettle-6s.json --md examples/basic/kettle-6s.md
python scripts/beatsheet.py examples/basic/kettle-brief.json --structure hero-reveal --duration 30 --fps 25 --out examples/basic/kettle-30s.json --md examples/basic/kettle-30s.md
python scripts/validate_sheet.py examples/basic/kettle-30s.json
python scripts/direct_sheet.py examples/basic/kettle-6s.json --directions examples/basic/kettle-6s-directions.json --out examples/basic/kettle-6s-directed.json --md examples/basic/kettle-6s-directed.md
```

Expected result: [kettle-6s.md](kettle-6s.md) with 4 beats and 150 frames, [kettle-30s.md](kettle-30s.md) with 10 beats and 750 frames, and `0 error(s), 0 warning(s): PASS`. The last command replaces the template lines of the 6 s sheet with specific pictures, light and sound, and moves three frames from the hero to the opening: [kettle-6s-directed.md](kettle-6s-directed.md).

Status: Tested with Python 3.13.14.

Next step on a real job: write directions for the 30 s sheet the same way (workflow B in `references/workflows.md`).
