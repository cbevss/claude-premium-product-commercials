# Changelog

All notable changes to this skill are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/).

## [1.0.0] - 2026-12-22

### Added

- SKILL.md: structure choice, hero-shot grammar, premium and cheap cues, workflow with exit checks, acceptance criteria.
- Beat templates for hero reveal, problem to solution, feature montage and day in the life at 6, 15, 30 and 60 seconds.
- `beatsheet.py`: frame-exact sheets at 23.976 to 60 fps with drop-frame timecode, nominal or fit frame counts, market head and tail silence, BCAP legal super hold times and cutdown families.
- `direct_sheet.py`: applies directions (picture, light, sound, frames) and recalculates timecode and legal supers.
- `validate_sheet.py`: structural errors and editorial warnings.
- `map_features.py`: ranked feature-to-shot mapping with thirteen feature types; claim-only features are kept off camera.
- `premium_score.py`: fourteen weighted cues with stated evidence tiers and a gate for faked demonstrations.
- `render_sheet.py` and `animatic.py`: a drawn sheet and a frame-counted timing animatic.
- References, templates, three worked examples (hardware, app, SaaS) and a pytest suite.
