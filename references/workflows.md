# Workflows

## A. New spot from a thin brief

1. Write the one sentence the viewer should be able to repeat ("it holds the temperature while you pour"). If it needs "and", choose.
2. List every feature the client named. For each ask: can a camera or a screen recorder show it happening? Yes and it happens in view: `demonstrable`. Yes, it is a property you can see: `visible`. No: `claim`.
3. Rank by what the sentence needs, not by engineering effort.
4. Choose the structure from the table in SKILL.md. Tie-break: if the audience already wants the category, hero-reveal or montage; if they do not know they have the problem, problem-solution.
5. Generate the longest version first, direct it, then derive the shorter ones.

Decision points:

| Situation | Decision |
|---|---|
| No physical product and no real UI yet | Stop and say so. Concept boards are possible; a filmed demonstration is not |
| Only claims | Sell an outcome with a person, and send claims to legal with their evidence |
| Client wants eight features in 30 s | Show the sheet with three, offer a feature family of cutdowns, or move the rest to the landing page |
| Music already chosen | Set cuts to its bars with `cinematic-storyboarding` or `audio-beat-analysis`, then re-validate |

## B. Directing the generated sheet

The generator produces structure and timing. Directing means replacing generic lines. For each beat write four things:

- **Picture:** object, position in frame, what changes during the shot.
- **Camera:** size, angle, lens, one move with start and end.
- **Light:** direction, size of source, what the highlight does.
- **Sound:** the production sound, music event or silence.

Example, from "A second detail; the outline is still not shown":

> ECU, 100 mm macro, locked. The walnut grip fills the lower two thirds; focus racks from the grain to the brushed collar. One strip source behind and right draws a single line on the steel. Sound: a fingertip on wood, no music.

Put the lines in the directions file that `direct_sheet.py --blank` writes: `visual`, `size`, `angle`, `lens`, `move`, `light`, `sound`, and `frames` if a beat needs more or less time. `examples/basic/kettle-6s-directions.json` is a finished one.

Cut between shots of different size or angle. Two adjacent shots of the same size from nearly the same angle read as a jump.

## C. Cutdown family

1. `beatsheet.py brief.json --structure ... --durations 60,30,15,6 --out-dir cutdowns`.
2. Read the notes in each: what was dropped and why.
3. Keep constant across the family: the hero frame, the sonic mark, the end card, the accent colour.
4. Change per length: the number of features, the length of the problem, the supers. A 6 s version may use a different, stronger hook than the 60.
5. Capture for the shortest version too: it often needs a tighter framing of the same action.
6. Vertical and square versions are reframes, not crops of the sheet: see `multi-aspect-ratio-production`.

## D. Rescuing an edit that feels cheap

1. Transcribe the edit into a sheet (generate a sheet of the same length with a similar number of beats, then overwrite it: small differences with `direct_sheet.py`, a different beat count by editing the JSON and keeping frames contiguous).
2. Run `validate_sheet.py`, then `premium_score.py` with an honest review.
3. Fix in this order, because each later fix is wasted if an earlier one is open: honesty, structure (one idea, reveal order), pacing (remove beats), light and material (re-light or re-render), space and type, colour, sound, motion polish.
4. Re-score. Show before and after sheets side by side.

## E. Delivery pass

1. Confirm the receiving party's current spec: frame rate, raster, frame count, head and tail silence, loudness, photosensitivity test, supers.
2. Set `--market`, `--fps` and `--count` to match and regenerate or revalidate.
3. UK TV: 25 fps, 6 frames of silence at each end, a clock or slate before the item, PSE test, supers checked for height and hold. See `quality-control.md`.
4. Hand encoding and loudness to `ffmpeg-production` and `audio-mastering`.
