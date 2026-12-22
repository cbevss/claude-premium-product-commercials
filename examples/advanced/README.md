# Advanced: a SaaS cutdown family and its animatic

Demonstrates one brief for Ledgerwren, a fictional month-end close tool, generating 60, 30, 15 and 6 s sheets at 29.97 fps, then an animatic of the 15 s version with its frame count checked in the encoded file.

```bash
python scripts/beatsheet.py examples/advanced/saas-brief.json --structure problem-solution --durations 60,30,15,6 --fps 29.97 --market us --out-dir examples/advanced/cutdowns
python scripts/validate_sheet.py examples/advanced/cutdowns/ledgerwren-problem-solution-15s.json
python scripts/animatic.py examples/advanced/cutdowns/ledgerwren-problem-solution-15s.json --out examples/advanced/out/ledgerwren-15s.mp4 --gif assets/previews/saas-15s-animatic.gif
```

Expected result, with the sheets in [cutdowns](cutdowns):

| Length | Beats | Frames | Features filmed | Legal super |
|---|---|---|---|---|
| 60 s | 16 | 1800 | match, flag, approve, sync, trail | yes |
| 30 s | 10 | 900 | match, flag, approve | yes |
| 15 s | 7 | 450 | match, flag | yes |
| 6 s | 3 | 180 | none | the claim is left out |

The animatic reports `450 frames at 30000/1001 fps, confirmed with ffprobe`. The MP4 goes to `examples/advanced/out/`, which git ignores. Needs Pillow, FFmpeg and ffprobe.

Status: Tested with Python 3.13.14, Pillow 13.0.0 and FFmpeg 9.1.

What to do with it: record a scratch voice-over, lay it under the animatic in an editor, and cut a beat where the read does not fit. The 60 s sheet shows the risk of a long version: check that each added beat says something the 30 s did not.
