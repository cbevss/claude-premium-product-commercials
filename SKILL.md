---
name: premium-product-commercials
description: "Plan premium product and software commercials: 6, 15, 30 and 60 second beat sheets, hero reveal, problem to solution, feature montage and day in the life structures, hero-shot grammar, feature-to-shot mapping and premium-cue scoring. Use when an ad or launch film feels cheap, rushed, listy or shapeless, or needs cutdowns. Not for copy (commercial-copywriting), paid-social specs (social-media-advertising) or 3D shots (product-visualisation)."
license: MIT
compatibility: "Scripts need Python 3.10 or newer (tested on 3.13). Image rendering needs Pillow 10.1 or newer; the animatic also needs FFmpeg and ffprobe (tested with 9.1). Planning guidance needs nothing installed."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: direction
---

# Premium Product Commercials

Plan a product or software commercial that a director, editor or 3D artist can execute: pick a structure, lay it out to the frame, give every feature a shot that proves it, and check the result against measurable criteria. The core principle is that premium is mostly subtraction: one idea, fewer features, motivated camera moves, designed light, empty space, and enough time for each image to be understood. Every shot must either make the viewer want the thing or prove something about it.

## Settle first

Look in the project for a brief, brand assets, product renders or screen recordings, music, and any delivery spec. Then ask only what changes the plan:

1. Which length or lengths, and where does it run (TV market, online, a site, a store screen)?
2. What is the one thing the viewer should remember?
3. Which features can be shown working on camera, and which are only claims?
4. What footage is possible: live action, 3D, screen capture, motion graphics?
5. Frame rate of the deliverable (default 24; use the market's rate for broadcast).

If the user has no answers, write the brief with stated assumptions (copy `templates/brief.json`) and proceed.

## Choose the structure

| Need | Use | Avoid when |
|---|---|---|
| The object is the news: new hardware, a redesign | `hero-reveal` | The category is unfamiliar or the value is invisible |
| Value is relief from friction: apps, SaaS, tools | `problem-solution` | The problem must be exaggerated to be seen |
| Known category, several concrete improvements | `feature-montage` | No feature reads in under 2 s, or one idea deserves the film |
| The product recurs through a day: wearables, home, habit apps | `day-in-the-life` | 6 s spots, or one-off use |

Length decides how much fits. Feature limits per structure are in `templates/structures.json`; roughly 1 idea in 6 s, 2 to 3 features in 15 s, 3 to 5 in 30 s (a montage carries more). A 6 s spot is one image, one proof, one end card, not a compressed 30.

## Workflow

1. **Brief.** Fill the brief with features typed, ranked (1 is highest) and marked `demonstrable`, `visible` or `claim`. Exit: every feature has a `detail` that describes something a camera or screen recorder can capture.
2. **Map features to shots.** Run `map_features.py`. Move claim-only features to copy and legal. Exit: each surviving feature has a shot and a proof you believe; rewrite any that would need a faked demonstration.
3. **Generate the sheet.** Run `beatsheet.py` with structure, length, fps and market. Exit: notes read and accepted (dropped features, dropped supers).
4. **Direct it.** Replace the template picture text with specific images for this product: what is in frame, what moves, where the light comes from, what is heard. Write these in a directions file (`direct_sheet.py --blank`), then apply it; the script recalculates timecode and legal supers and refuses changes that do not add up to the film. Exit: `direct_sheet.py` lists no unchanged picture and no beat without light.
5. **Validate.** Run `validate_sheet.py` on the directed sheet. Exit: 0 errors; every warning fixed or justified in one line.
6. **Time it.** Render the animatic, watch it with the scratch voice-over and music read aloud or laid under it. Exit: every super is read once at normal speed, the reveal lands on a musical or sonic event, nothing feels rushed. If something does, cut a beat rather than shortening all of them.
7. **Score and review.** After frames exist, create a review file with `premium_score.py --blank-review`, rate it from the frames, and score. Exit: no gate failure; every 0 has a fix.
8. **Cut down.** Generate shorter versions from the same brief (`--durations`), then re-direct each. Exit: each cutdown has one idea, the product and brand early, and its own validation pass.

## Hero-shot grammar

The order that earns a reveal: **detail** (ECU, something tactile), **trace** (light or a move along one line of the form), **reveal** (the whole object, the first wide or medium, held), **proof** (it does the thing, in one take), **hero** (three-quarter view, one long highlight, space around it), **end card**.

- Three-quarter view slightly above eye line shows two faces and the top; a straight front view flattens. Low angles make a small object monumental; use once.
- 85 to 100 mm equivalent for hero and macro frames keeps proportions true; wide lenses near a product distort it.
- One move per shot, started before the cut in and still moving at the cut out, or no move at all. A push says "look closer", a slide reveals texture, an orbit describes form. Never all three.
- Hold the hero frame: at least 1.5 s of clean picture with no new text.
- Slow motion (shoot or render 2x to 4x the timeline rate) on one material or action detail in a physical-product spot. A 2023 study found slow-motion ads made consumer goods such as chocolate and wine seem more luxurious; it did not test software, and purchase intent rose only when a luxury goal was already in mind.

## What reads premium, what reads cheap

| Premium | Cheap | Why |
|---|---|---|
| One highlight that describes the form, a real shadow side | Flat, bright, even light | Light is how the viewer reads material and shape |
| Empty space, composed | Every corner filled with badges and text | Conspicuous space is a learned prestige signal |
| A limited palette with one accent | Gradient soup, several competing colours | Restraint reads as confidence |
| A few shots held long enough to see | Cuts to hide weak footage | An image that is not understood proves nothing |
| The product doing the real thing | Invented UI, impossible physics | Viewers and regulators both notice |
| Real product sound, silence before the reveal | Wall-to-wall stock music, whooshes on everything | Sound is half the material |
| One type family, one easing language | Bouncing, spinning, three fonts | Consistency reads as care |

## Rules and reasons

- **Plan in frames, not seconds.** 30 s at 29.97 fps is 900 frames in a US spot delivery table (30.03 s clock time) and 899 if the slot must not exceed 30.000 s. State which (`--count`).
- **Product in the first second or two for feature and hero work; brand cue within 5 s.** Google's ABCD guidance asks for branding early and often; 5 s is this skill's threshold, not Google's. In problem-led spots the cue can be a sonic mark or colour.
- **Silence at the head and tail** where the market requires it, music included: 6 frames at 25 fps for UK delivery, 0.5 s for Australia. Design the first and last sound around it.
- **Legal supers have a minimum hold (UK TV):** 0.2 s per word plus 2 s (9 words or fewer) or 3 s, counting all other text on screen at the same time and numbers as they are spoken (93 is two words). Three or more full lines need 0.25 s per word plus 3 s: set `"lines": 3`. Outside the UK the validator only warns (W09). If a qualification needs more than half the spot, do not make the claim at that length.
- **The end card is a shot, not an afterthought:** 2 to 4 s, product or lockup, tagline, one action.
- **Show, then label.** A super names what the picture already proves; it never substitutes for proof.
- **Do not fabricate.** No fake ratings, awards, press quotes, user numbers or interfaces.

## Failure, cause, fix

| Failure | Cause | Fix |
|---|---|---|
| Feels like a list | Every feature kept | Rank; keep the top ones for this length; give the rest to other cutdowns |
| Feels rushed | 15 s of ideas in 15 s with supers | Cut a whole beat; target the structure's average shot length |
| Reveal falls flat | Product already shown whole in the tease | Tease with details only; make the reveal the first wide frame and add a sound event |
| Looks like a template | Generic picture text, stock problem | Name the specific object, hour, gesture and sound |
| Looks cheap despite good assets | Flat light, centred everything, constant motion | Run the review cues; fix light and space before adding effects |
| Problem section depresses the brand | Over a third of the film on pain | Product by the 10 s mark at latest in 30 and 60 s spots |
| Cutdown makes no sense | Edited from the 30 by trimming heads | Regenerate from the brief; one feature, one proof |
| End card unreadable | 1 s hold, long URL, small type | 2 s or more, short action, fewer words |

## Acceptance criteria

- `validate_sheet.py` exits 0; frames sum exactly to the delivery frame count.
- Average shot length inside the structure's band, or a stated reason.
- Features at or under the structure's limit; no claim-only feature filmed.
- Product and brand cue placed as above; end card held 2 s or more (1.5 s in 6 s spots) with the call to action.
- Every super before the end card: at least 1.0 s + 0.2 s per word; legal supers meet the market rule.
- Every beat names picture, camera, light and (where it matters) sound.
- Review file complete: honesty not 0, score 80 or more before calling it premium. The score compares versions; it does not predict results.

## Scripts

Run with any Python 3.10+. Full options via `--help`.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/map_features.py" brief.json --structure hero-reveal --duration 30
python "${CLAUDE_SKILL_DIR}/scripts/beatsheet.py" brief.json --structure hero-reveal --duration 30 --fps 25 --market uk --out sheet.json --md sheet.md
python "${CLAUDE_SKILL_DIR}/scripts/beatsheet.py" brief.json --structure problem-solution --durations 60,30,15,6 --fps 29.97 --out-dir cutdowns
python "${CLAUDE_SKILL_DIR}/scripts/direct_sheet.py" sheet.json --blank directions.json
python "${CLAUDE_SKILL_DIR}/scripts/direct_sheet.py" sheet.json --directions directions.json --out directed.json --md directed.md
python "${CLAUDE_SKILL_DIR}/scripts/validate_sheet.py" directed.json
python "${CLAUDE_SKILL_DIR}/scripts/premium_score.py" directed.json --blank-review review.json
python "${CLAUDE_SKILL_DIR}/scripts/premium_score.py" directed.json --review review.json
python "${CLAUDE_SKILL_DIR}/scripts/render_sheet.py" directed.json --out sheet.png
python "${CLAUDE_SKILL_DIR}/scripts/animatic.py" directed.json --out animatic.mp4
```

`map_features.py` ranks features and returns shot recipes; `beatsheet.py` generates frame-exact sheets; `direct_sheet.py` applies your pictures, light, sound and retiming; `validate_sheet.py` checks them; `premium_score.py` scores them; `render_sheet.py` draws a sheet (Pillow); `animatic.py` renders one slate per shot and confirms the frame count with ffprobe (Pillow and FFmpeg). `ppc_core.py` holds the shared arithmetic.

## Read when

| File | Read when |
|---|---|
| `references/fundamentals.md` | Choosing structures, lengths, frame rates, timecode or shot vocabulary |
| `references/workflows.md` | Running a job end to end: new spot, cutdown family, rescuing a weak edit |
| `references/advanced-techniques.md` | Directing the reveal, pacing curves, sound and light choices beyond the basics |
| `references/quality-control.md` | Signing off a sheet, an edit or a delivery |
| `references/troubleshooting.md` | A script fails or a warning is unclear |
| `references/compatibility.md` | Checking what was tested and where market rules come from |
| `references/sources.md` | Verifying a claim or citing it to a client |
| `templates/brief.json` | Starting a brief |
| `templates/structures.json` | Changing beat timings or adding a structure variant |
| `templates/shot-recipes.json` | Looking up or editing feature-type shot recipes |
| `templates/premium-cues.json` | Seeing each cue's weight, anchors and evidence tier |
| `examples/basic/README.md` | A hardware hero reveal at 6 s and 30 s, with the 6 s version directed |
| `examples/intermediate/README.md` | An app, problem to solution, with review and score |
| `examples/advanced/README.md` | A SaaS cutdown family with legal supers and an animatic |

## Related skills

Use these when installed. If one is not, state the boundary, give the basics from here, and continue.

- `creative-video-director`: concepts, treatment and format choice before a structure exists.
- `commercial-copywriting`: supers, voice-over, claims and calls to action.
- `cinematic-storyboarding`: shot lists, boards and cutting to a beat grid.
- `product-visualisation`: executing 3D product shots.
- `software-demo-production`: capturing real interface footage.
- `social-media-advertising`: placement specs, safe zones and paid variants.
- `cinematic-trailer-editing`: trailer-style acts, risers and stop-downs.
