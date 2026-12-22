# Fundamentals

## A commercial is three jobs

In the time available the film has to (1) stop the viewer, (2) make one idea true in pictures, (3) leave a name and an action. Every beat is assigned to one of these. A beat that does none is the first to cut.

## Roles

| Role | Job | Floor (s) |
|---|---|---|
| hook | Stop the viewer with one specific image or sound | 0.5 |
| tease | Show part of the object, withhold the whole | 0.5 |
| problem | Show the friction the viewer recognises | 0.75 |
| tension | Raise it, then stop it | 0.5 |
| reveal | First full view of the product | 1.0 |
| feature | One capability, proved | 0.75 |
| moment | The product inside a life | 0.75 |
| proof | The changed state | 1.0 |
| payoff | What the change is worth to the person | 0.75 |
| hero | The best frame of the object | 1.0 |
| endcard | Name, line, action | 1.5 |

The floors are what the validator enforces. They are editorial minimums, not targets.

## Four structures

| Structure | Order | Average shot length band | Product on screen by |
|---|---|---|---|
| hero-reveal | tease, reveal, hero, end card | 1.5 to 4.0 s | 2 s |
| problem-solution | problem, reveal, proof, end card | 1.5 to 4.0 s | 10 s |
| feature-montage | hook, features, end card | 1.0 to 3.0 s | 1 s |
| day-in-the-life | moments, payoff, end card | 1.5 to 4.0 s | 5 s |

The bands and deadlines are this skill's editorial choices. No study supplies an optimal shot length for commercials, so treat a warning as a question to answer, not a fault.

## Lengths

| Length | What fits | Where it is common |
|---|---|---|
| 6 s | One image, one proof, end card. No problem act, at most one super before the end card | YouTube bumpers (5 to 6 s) |
| 15 s | Compressed structure: one turn, 2 or 3 features | TV, skippable and non-skippable online |
| 30 s | The full arc with room for one breathing shot | TV, online, launch |
| 60 s | A second act: a day, a second user, a longer payoff | Launch films, cinema, site heroes |

A cutdown is a new edit of the same idea. Trimming the head and tail of a 30 does not make a 6.

## Frames and timecode

`total frames = duration x timecode base` (nominal count) or `floor(duration x exact rate)` (fit count).

| Rate | Exact value | 6 s | 15 s | 30 s | 60 s | 30 s fit count |
|---|---|---|---|---|---|---|
| 23.976 | 24000/1001 | 144 | 360 | 720 | 1440 | 719 |
| 24 | 24 | 144 | 360 | 720 | 1440 | 720 |
| 25 | 25 | 150 | 375 | 750 | 1500 | 750 |
| 29.97 | 30000/1001 | 180 | 450 | 900 | 1800 | 899 |
| 30 | 30 | 180 | 450 | 900 | 1800 | 900 |
| 50 | 50 | 300 | 750 | 1500 | 3000 | 1500 |
| 59.94 | 60000/1001 | 360 | 900 | 1800 | 3600 | 1798 |
| 60 | 60 | 360 | 900 | 1800 | 3600 | 1800 |

- A nominal 30 s at 29.97 or 23.976 runs 30.03 s in clock time. One US spot delivery service (Comcast AdDelivery Lite) lists 450, 900 and 1800 frames for 15, 30 and 60 s, which is the nominal count. UK delivery is at 25 fps, where both counts agree. Always check the receiving party's spec.
- Drop-frame timecode (29.97, 59.94) skips frame numbers, never frames: labels `;00` and `;01` (four labels at 59.94) are skipped at each minute except every tenth. So 1800 frames is 00:01:00;02.
- Speed-converting 23.976 or 24 material to 25 fps changes the running time: 720 frames play in 28.8 s. Plan the 25 fps version from 750 frames, not by converting the 24.

## Beat arithmetic

The generator converts template seconds to frames by the largest remainder method, so beats always sum exactly to the total. Any beat below its floor, or below the minimum in its shot recipe, then takes frames from the beat with the most to spare. If that is impossible, the lowest-priority feature is dropped.

Words: a headline super needs about `1.0 + 0.2 x words` seconds (editorial). A UK legal super needs `0.2 x words + 2` seconds up to nine words, `+ 3` from ten, `+ 2` or more again if the qualification is significant, counting all text on screen at that moment except brand names and logos (BCAP). Numbers count as they are spoken without "hundred", "thousand" or "and" (93 is two words, 1,255 is four in full, three in the short form BCAP also accepts); URLs count as one. A block of three or more full lines needs `0.25 x words + 3`.

## Shot vocabulary used in sheets

| Code | Meaning | Typical use |
|---|---|---|
| ECU | Extreme close-up, a part of the product | Tease, material, sound |
| CU | Close-up, most of a small product | Mechanism, hero |
| MCU | Product with some surroundings or a face and hands | Outcome, orbit |
| MS | Person and product | Moment, reveal |
| WS | Product in its place, much space | Reveal, payoff, end card |
| TOP | Straight down | Layouts, integrations, what is in the box |
| UI | Full-frame interface | Software features |

Moves: `locked`, `slow-push`, `slow-pull`, `slide`, `slow-orbit`, `tilt`, `tracking`, `rack-focus`, `screen-zoom`, `handheld`, `whip`. Keep handheld and whip for problem beats.
