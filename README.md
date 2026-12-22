<p align="center">
  <img src="assets/banner.svg" alt="Premium Product Commercials: The structure, pacing and shot grammar of high-end product advertising" width="100%">
</p>

# Premium Product Commercials

> Claude plans a product or software commercial to the frame: structure, beats, the shot that proves each feature, and a check of whether it reads as premium.

[![Validate](https://github.com/cbevss/claude-premium-product-commercials/actions/workflows/validate.yml/badge.svg)](https://github.com/cbevss/claude-premium-product-commercials/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/cbevss/claude-premium-product-commercials?sort=semver)](https://github.com/cbevss/claude-premium-product-commercials/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-informational)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A63D2)](https://code.claude.com/docs/en/skills)

This is the genre playbook for adverts whose subject is a product: hardware, apps and software services. It covers four structures at 6, 15, 30 and 60 seconds, the grammar of a hero shot, how to turn a feature list into pictures that prove something, and what separates restraint from emptiness.

The scripts keep the arithmetic honest. Beats always add up to the delivery frame count, claims with nothing to film are kept off camera, and a legal super that cannot be read in the time available is not squeezed in.

![A 30 second problem to solution beat sheet: a proportional timeline above ten rows of timecode, shot and super](assets/previews/app-30s-sheet.png)

*Output of `scripts/render_sheet.py` (Pillow 13.0.0) from `examples/intermediate/app-30s.json`. Pantry Finch is a fictional app.*

## What it does

- Chooses a structure and a length budget, with reasons to avoid each.
- Generates beat sheets at 23.976, 24, 25, 29.97, 30, 50, 59.94 or 60 fps with timecode, including drop-frame.
- Maps ranked features to shot size, move, lens, light and the proof that makes each believable.
- Applies your pictures, light, sound and retiming to a sheet, recalculating timecode and legal supers.
- Validates a sheet: frame sums, gaps, required beats, legal super hold, head and tail silence, pacing warnings.
- Scores a cut against fourteen premium cues, each marked as resting on research, a craft source or judgement.
- Draws the sheet and renders a timing animatic with a verified frame count.

## Use cases

- A founder has a feature list and needs a 30 s launch film plan.
- An agency needs 60, 30, 15 and 6 s versions that each make sense alone.
- A 3D artist needs to know which hero shots to render and for how many frames.
- An edit looks cheap and nobody can say why.
- A producer wants to test pacing with an animatic before booking a shoot.

## Install

Requires [Claude Code](https://code.claude.com/docs/en/setup). The commands use the [`skills` CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or newer.

Every project on this machine:

```bash
npx skills add cbevss/claude-premium-product-commercials --agent claude-code --global --yes
```

One project (run in the project root):

```bash
npx skills add cbevss/claude-premium-product-commercials --agent claude-code --yes
```

Without Node.js, clone the repository into your skills folder under the skill's name:

```bash
git clone https://github.com/cbevss/claude-premium-product-commercials.git ~/.claude/skills/premium-product-commercials
```

On Windows PowerShell use `git clone https://github.com/cbevss/claude-premium-product-commercials.git "$HOME\.claude\skills\premium-product-commercials"`. For a single project, clone into `.claude/skills/premium-product-commercials` inside it.

Start a new Claude Code session, or run `/reload-skills`, then type `/premium-product-commercials`.

To update: `npx skills update premium-product-commercials --global`. To remove: `npx skills remove premium-product-commercials --global --agent claude-code`.

To install the whole collection, see [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Use

Claude loads the skill when a request matches its description, or call it by name with `/premium-product-commercials` followed by the task.

```text
Plan a 30 second launch film for our desk lamp. Here are the features and three renders.
We have 9 features and a 15 second slot. Which ones, and what does each shot show?
/premium-product-commercials turn this 60 into 30, 15 and 6 second versions that each work alone
This app advert feels like a screen tour. Restructure it as problem to solution.
Why does this edit look cheap? Here are stills from every shot.
Give me a hero-reveal sheet at 23.976 with the frame range for each render.
Check this beat sheet for UK TV at 25 fps, including the legal line.
```

## Example output

A brief with six features, one of them claim-only, mapped for a 30 s problem-to-solution film (`python scripts/map_features.py examples/advanced/saas-brief.json --structure problem-solution --duration 30`, abridged to the feature and shot columns):

| Feature | Shot | Move | What makes it believable |
|---|---|---|---|
| match (automation) | UI | locked | Show the before state, hands away, then the after state |
| flag (interface) | UI | screen-zoom | The real interface, one action and one visible consequence |
| approve (collaboration) | UI | screen-zoom | Two named cursors or two devices changing the same object |

The same run lists `sync` and `trail` as having no slot at this length and `fast` ("Closes in half the time") as a claim with nothing to film.

The 15 s version of that brief as an animatic, one slate per shot:

![Slates of a 15 second animatic with timecode and a progress bar](assets/previews/saas-15s-animatic.gif)

*Output of `scripts/animatic.py` (Pillow 13.0.0, FFmpeg 9.1), shown as an 8 fps GIF. The MP4 it comes from has 450 frames at 30000/1001 fps, confirmed with ffprobe. It is a timing tool, not a design.*

Worked sheets: [hardware](examples/basic/kettle-30s.md), [the same product directed at 6 s](examples/basic/kettle-6s-directed.md), [app](examples/intermediate/app-30s.md), [SaaS cutdowns](examples/advanced/cutdowns/ledgerwren-problem-solution-30s.md).

## Compatibility

| Item | Status |
|---|---|
| Python 3.13.14 on Windows 11 | Tested |
| Pillow 13.0.0 | Tested |
| FFmpeg and ffprobe 9.1 | Tested |
| Python 3.10 to 3.12, Linux, macOS | Documented, not tested |
| UK, Australian and US delivery figures | Documented, not tested |
| Premium score as a predictor of audience response | Conceptual |

Details are in [references/compatibility.md](references/compatibility.md).

## Requirements

To use the guidance: Claude Code. Nothing else.

To run the scripts:

- Python 3.10 or newer; planning, validation and scoring use the standard library only.
- Pillow 10.1 or newer for `render_sheet.py` and `animatic.py`.
- FFmpeg with libx264, and ffprobe, for `animatic.py`.
- pytest and PyYAML for the tests.

## Repository structure

```text
SKILL.md                     the working manual Claude reads
references/                  concepts, workflows, advanced craft, QC, troubleshooting, compatibility, sources
scripts/beatsheet.py         frame-exact beat sheets and cutdowns
scripts/direct_sheet.py      directions and retiming applied to a sheet
scripts/validate_sheet.py    structural and editorial checks
scripts/map_features.py      features to shots
scripts/premium_score.py     weighted premium-cue checklist
scripts/render_sheet.py      sheet to PNG
scripts/animatic.py          sheet to timing MP4 and GIF
scripts/ppc_core.py          frame, timecode and hold-time arithmetic
scripts/validate.py          repository structure check
templates/                   brief, beat templates, shot recipes, cue weights
examples/                    hardware, app and SaaS worked examples
tests/                       pytest suite
assets/                      banner and previews
```

## Testing and validation

```bash
python -m pip install -r tests/requirements.txt
python scripts/validate.py
python -m pytest tests -q
```

The tests cover known frame counts and drop-frame labels, exact frame sums for every structure, length, rate and count policy, directions and retiming, rejection of sheets that do not sum, have gaps, lack beats or hold legal text too briefly, brief checking, the scorer's gate, every script's `--help` and exit codes, image rendering, and the animatic's frame count.

Local result: 96 passed, 0 failed, 0 skipped on Python 3.13.14 with Pillow 13.0.0 and FFmpeg 9.1 on Windows 11. CI runs the validator and the tests on Ubuntu; the two animatic tests skip there if FFmpeg is not on the runner.

Not tested: delivery of any file to a broadcaster or platform, other operating systems, and whether the score agrees with audiences.

## Troubleshooting

- `brief: feature 'x': type must be one of ...`: use a key from `templates/shot-recipes.json`.
- A feature is missing from a short cut: the sheet's notes say why.
- W03, shots too long: the brief has too few features for the length.
- `ffmpeg was not found`: add it to PATH or set `FFMPEG` and `FFPROBE`.

More in [references/troubleshooting.md](references/troubleshooting.md).

## FAQ

**Does it write the script or the supers?** It places them and times them. Writing belongs to `commercial-copywriting`.

**Why is a 30 s spot at 29.97 fps 900 frames and not 899?** By default the count follows the timecode base, matching a US spot delivery table. Use `--count fit` if the file must not exceed 30.000 s.

**Can it make the film?** It produces the plan and a timing animatic. Footage comes from a shoot, screen capture or a 3D pipeline.

**Is the score objective?** No. Seven cues are measured from the sheet and seven are your ratings. It compares versions of one film.

**Can I change the beat timings?** Yes, edit `templates/structures.json`; keep each list summing to its duration.

## Known limitations

- Structures, shot-length bands, weights and most thresholds are editorial judgement.
- Generated picture lines are starting points and need directing.
- Only 6, 15, 30 and 60 s are templated.
- The end card super is the tagline followed by the call to action; layout is not designed.
- The number of lines in a legal super is not measured; set `"lines": 3` for blocks of three or more. Text height and contrast are not checked.
- Legal hold times use the UK rule in every market; outside the UK a short hold is a warning.
- The slow-motion research did not test software, and the white-space research concerned print advertising.

## Related skills

- [creative-video-director](https://github.com/cbevss/claude-creative-video-director): concepts, treatment and format.
- [commercial-copywriting](https://github.com/cbevss/claude-commercial-copywriting): supers, voice-over, claims, calls to action.
- [cinematic-storyboarding](https://github.com/cbevss/claude-cinematic-storyboarding): shot lists, boards, cutting to music.
- [product-visualisation](https://github.com/cbevss/claude-product-visualisation): 3D product shot execution.
- [software-demo-production](https://github.com/cbevss/claude-software-demo-production): interface capture and demo films.
- [social-media-advertising](https://github.com/cbevss/claude-social-media-advertising): placement specs and paid variants.
- [cinematic-trailer-editing](https://github.com/cbevss/claude-cinematic-trailer-editing): trailer-style cutting.

The whole collection is indexed at [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Contributing

Corrections with a source and tested improvements are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

If this skill saves you time, a star helps other people find it.

## License

[MIT](LICENSE). No third-party media is bundled; the previews are drawn by this repository's scripts using Pillow's built-in font.
