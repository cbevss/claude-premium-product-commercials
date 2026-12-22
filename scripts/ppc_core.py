"""Shared arithmetic and data loading for the commercial planning scripts.

Pure Python, standard library only. Nothing here touches FFmpeg or Pillow, so it
can be imported and tested anywhere.
"""
from __future__ import annotations

import json
import math
import re
from fractions import Fraction
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"

# Frame rates as exact rationals. The decimal aliases are what people type.
RATES = {
    "23.976": Fraction(24000, 1001), "23.98": Fraction(24000, 1001), "24": Fraction(24),
    "25": Fraction(25), "29.97": Fraction(30000, 1001), "30": Fraction(30),
    "50": Fraction(50), "59.94": Fraction(60000, 1001), "60": Fraction(60),
}
DROP_FRAME_RATES = {Fraction(30000, 1001): 2, Fraction(60000, 1001): 4}
DURATIONS = (6, 15, 30, 60)

# product.category values that mean "there is no physical object to light".
SOFTWARE = ("app", "saas", "software")

# Starting lens per shot size, full-frame equivalent (editorial defaults).
LENS_BY_SIZE = {"ECU": "90-100 mm macro", "CU": "85-100 mm", "MCU": "50-85 mm", "MS": "35-50 mm",
                "WS": "35 mm", "TOP": "50 mm", "UI": "screen capture"}
# Frames that must keep a physical product in true proportion, whatever the shot size.
PORTRAIT_ROLES, PORTRAIT_LENS = ("reveal", "hero", "endcard"), "85-100 mm"

# Silence required at the head and at the tail of the spot, in seconds. Sources
# are listed in references/sources.md.
# uk: DPP012 asks for 6 frames of silence at 25 fps (0.24 s).
# au: Free TV OP-29 asks for 0.5 s.
# us and online: no figure was verified, so none is enforced.
MARKET_SILENCE_S = {"uk": Fraction(6, 25), "au": Fraction(1, 2), "us": Fraction(0), "online": Fraction(0)}


class PlanError(ValueError):
    """A problem the user can fix. The message says how."""


def parse_fps(value) -> Fraction:
    text = str(value).strip()
    if text in RATES:
        return RATES[text]
    match = re.fullmatch(r"(\d+)/(\d+)", text)
    if match and int(match.group(2)):
        rate = Fraction(int(match.group(1)), int(match.group(2)))
        if rate in RATES.values():
            return rate
    raise PlanError(f"unsupported frame rate {value!r}; use one of {', '.join(RATES)} or e.g. 24000/1001")


def fps_string(rate: Fraction) -> str:
    return str(rate.numerator) if rate.denominator == 1 else f"{rate.numerator}/{rate.denominator}"


def total_frames(duration_s, rate: Fraction, policy: str = "nominal") -> int:
    """Frames in a spot.

    nominal: duration x the timecode base (24, 30, 60). A 30 s spot at 29.97 fps is
             900 frames, which is what US spot delivery tables list, and it plays
             for 30.03 s.
    fit:     the most whole frames that do not exceed the duration in clock time
             (899 frames for 30 s at 29.97 fps).
    Both give the same answer at integer rates.
    """
    seconds = Fraction(str(duration_s))
    if seconds <= 0:
        raise PlanError("duration must be positive")
    if policy == "nominal":
        frames = seconds * math.ceil(rate)
        if frames.denominator != 1:
            raise PlanError(f"{duration_s} s is not a whole number of frames at this rate")
        return int(frames)
    if policy == "fit":
        return math.floor(seconds * rate)
    raise PlanError(f"unknown frame count policy {policy!r}; use nominal or fit")


def allocate(weights: list, total: int) -> list[int]:
    """Split `total` frames in proportion to `weights` (largest remainder method)."""
    if not weights or total < len(weights):
        raise PlanError("not enough frames for the number of beats")
    parts = [Fraction(str(w)) for w in weights]
    if any(p <= 0 for p in parts):
        raise PlanError("every beat needs a positive length")
    scale = Fraction(total) / sum(parts)
    exact = [p * scale for p in parts]
    frames = [math.floor(e) for e in exact]
    spare = total - sum(frames)
    order = sorted(range(len(exact)), key=lambda i: (-(exact[i] - frames[i]), i))
    for i in order[:spare]:
        frames[i] += 1
    return frames


def frames_to_timecode(frame: int, rate: Fraction) -> str:
    """SMPTE timecode label for a zero-based frame count; drop-frame at 29.97 and 59.94."""
    if frame < 0:
        raise PlanError("frame number must not be negative")
    base = math.ceil(rate)
    drop = DROP_FRAME_RATES.get(rate, 0)
    if drop:
        per_minute = base * 60 - drop
        per_ten = base * 600 - drop * 9
        tens, rest = divmod(frame, per_ten)
        frame += drop * 9 * tens
        if rest >= base * 60:
            frame += drop * ((rest - base * 60) // per_minute + 1)
    ff = frame % base
    seconds = frame // base
    separator = ";" if drop else ":"
    return f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}{separator}{ff:02d}"


def timecode_to_frames(label: str, rate: Fraction) -> int:
    match = re.fullmatch(r"(\d\d):([0-5]\d):([0-5]\d)[:;](\d\d)", label.strip())
    if not match:
        raise PlanError(f"timecode {label!r} must look like 10:00:00:00")
    hours, minutes, seconds, ff = (int(g) for g in match.groups())
    base = math.ceil(rate)
    drop = DROP_FRAME_RATES.get(rate, 0)
    if ff >= base:
        raise PlanError(f"timecode {label!r}: frame field must be below {base}")
    if drop and seconds == 0 and ff < drop and minutes % 10:
        raise PlanError(f"timecode {label!r} does not exist in drop-frame")
    total_minutes = hours * 60 + minutes
    frame = (total_minutes * 60 + seconds) * base + ff
    return frame - drop * (total_minutes - total_minutes // 10)


def silence_frames(market: str, rate: Fraction) -> int:
    if market not in MARKET_SILENCE_S:
        raise PlanError(f"unknown market {market!r}; use one of {', '.join(MARKET_SILENCE_S)}")
    return math.ceil(MARKET_SILENCE_S[market] * rate)


def word_count(text: str) -> int:
    return len([w for w in re.split(r"\s+", text or "") if any(c.isalnum() for c in w)])


def _spoken_number(value: int) -> int:
    """Words needed to say a whole number, leaving out hundred, thousand and 'and' (BCAP 8.6)."""
    if value == 0:
        return 1
    words = 0
    while value:
        value, group = divmod(value, 1000)
        hundreds, rest = divmod(group, 100)
        words += (1 if hundreds else 0) + (0 if not rest else 1 if rest <= 20 or rest % 10 == 0 else 2)
    return words


def legal_word_count(text: str) -> int:
    """Words for a duration-of-hold calculation: numbers count as they are pronounced.

    BCAP allows a recognised short form (1,255 as three words); this counts the
    full form (four), which errs towards a longer hold. URLs and e-mail
    addresses count as one word, and signs such as % are not counted.
    """
    total = 0
    for token in re.split(r"\s+", text or ""):
        core = token.strip(".,;:!?()[]\"'")
        number = re.fullmatch(r"[^\w\s]*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?([^\W\d]*)[^\w\s]*", core)
        if number:
            total += _spoken_number(int(number.group(1).replace(",", ""))) + len(number.group(2) or "")
            total += 1 if number.group(3) else 0
        elif any(c.isalnum() for c in core):
            total += 1
    return total


def legal_hold_seconds(words: int, significant: bool = False, lines: int = 1) -> float:
    """BCAP duration of hold for superimposed qualifications (UK TV).

    0.2 s per word, plus a recognition period of 2 s (9 words or fewer) or 3 s
    (10 or more), plus at least 2 s more when the qualification is significant.
    A block of three or more full lines is read at 4 words per second with a 3 s
    recognition period.
    """
    if words <= 0:
        return 0.0
    long_block = lines >= 3
    recognition = 3 if long_block or words >= 10 else 2
    return round((0.25 if long_block else 0.2) * words + recognition + (2 if significant else 0), 3)


def load_json(path) -> dict:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise PlanError(f"{path}: file not found") from None
    except json.JSONDecodeError as problem:
        raise PlanError(f"{path}: not valid JSON ({problem})") from None
    if not isinstance(data, dict):
        raise PlanError(f"{path}: the top level must be a JSON object")
    return data


def template(name: str) -> dict:
    return load_json(TEMPLATES / name)


def write_text(path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def dump_json(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
