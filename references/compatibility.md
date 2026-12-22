# Compatibility

| Item | Status | Detail |
|---|---|---|
| Planning scripts on Python 3.13.14, Windows 11 | Tested | All scripts and the test suite |
| Python 3.10 to 3.12 | Documented, not tested | No newer language features are used by design |
| Linux (the CI runner) and macOS | Documented, not tested | Paths use `pathlib`; CI has not been run from this machine |
| Image rendering with Pillow 13.0.0 | Tested | `load_default(size=...)` needs Pillow 10.1.0 or newer (Documented, not tested below 13.0.0) |
| Animatic with FFmpeg and ffprobe 9.1, libx264 | Tested | Frame counts confirmed with `-count_frames` at 23.976 and 29.97 |
| Older FFmpeg releases | Documented, not tested | Only long-standing options are used |
| FFmpeg builds without libx264 | Conceptual | The encode will fail with FFmpeg's message |
| Frame counts and drop-frame labels | Tested | Known-answer tests; labels were not compared against another timecode implementation |
| UK head and tail silence, delivery items | Documented, not tested | DPP012 v2.0 and Clearcast; no file was submitted |
| Australian silence figure | Documented, not tested | Free TV OP-29 Issue 9 (2019) |
| US 900-frame convention | Documented, not tested | Comcast AdDelivery Lite (2021); other US recipients may differ |
| BCAP legal super hold | Documented, not tested | BCAP superimposed text guidance and Clearcast help page; formula checked by known-answer tests, no super was cleared |
| Premium-cue score as a predictor of audience response | Conceptual | Never validated against viewers |
| Structure templates and shot-length bands | Conceptual | Editorial judgement |

The scripts make no network requests.
