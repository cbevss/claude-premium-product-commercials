# Troubleshooting

## Script errors

| Symptom | Cause | Fix |
|---|---|---|
| `brief: feature 'x': type must be one of ...` | Unknown feature type | Use a key from `templates/shot-recipes.json` |
| `priority must be a whole number` | Priority written as a string | `"priority": 1` |
| `problem-solution needs 'problem.visual'` | Brief has no problem | Add it or pick another structure |
| `no feature can be filmed` | Every feature is a claim | Find something demonstrable, or plan an outcome-led film by hand |
| `legal super needs N s, longer than the film` | A legal super with no `feature` link is too long for the spot | Shorten it, or attach it to a feature so short versions can drop the claim |
| `directions: beats add up to N frames` | Frames were moved out of balance | Add or remove the stated number in another beat |
| `unsupported frame rate` | A rate outside the list | Use 23.976, 24, 25, 29.97, 30, 50, 59.94, 60 or the N/D form |
| `ffmpeg was not found` | Not on PATH | Add the folder to PATH or set `FFMPEG` and `FFPROBE` |
| `Pillow is needed` | Missing package | `python -m pip install pillow` |
| Non-ASCII product names look wrong in the console | Console code page | Write files with `--md`, `--out`; they are UTF-8 |

## Validator codes

| Code | Meaning |
|---|---|
| E01 | Missing or mistyped field |
| E02 | Frame rate, market or timecode not understood |
| E03 | `total_frames` disagrees with duration, rate and count policy |
| E04 | Gap, overlap or wrong beat length |
| E05 | Beats do not add up to the film |
| E06 | Unknown role |
| E07 | Required beat missing or out of order; end card not last |
| E08 | Beat under its role floor |
| E09 | Timecode does not match the frame numbers |
| E10 | Product never on screen |
| E11 | Legal super outside the film, or held too short for UK TV |
| E12 | Audio inside the head or tail silence |
| E13 | Unknown structure |
| W01 | Product arrives later than the structure expects |
| W02 | No brand cue in the first 5 s |
| W03 | Average shot length outside the band |
| W04 | Headline super too long for its beat |
| W05 | End card lacks the call to action |
| W06 | End card short |
| W07 | Same size and move twice running |
| W08 | Too many features for the length |
| W09 | Legal super shorter than the UK rule in another market |
| W10 | Effect transition |

## Common judgement problems

- **W03 on a long montage or day film:** the brief has too few features to fill the slots, so each shot stretches. Add real features or moments, use a shorter length, or choose a structure built on fewer, longer shots.
- **A feature vanished from a short version:** read the sheet's notes. Either there was no slot, the recipe minimum could not be met, or its qualification needed more than half the film.
- **Hand-edited sheet full of E09:** timecode fields are checked against frame numbers. Recalculate them, or delete `tc_in` and `tc_out` while editing.
- **Score is 100 but the film is dull:** automatic cues only measure mechanics. No verdict is given until the review cues are rated, and even then the score is not a measure of the idea.
