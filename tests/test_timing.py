"""Known-answer tests for frame counts, timecode and hold times."""
import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from ppc_core import (PlanError, allocate, frames_to_timecode, legal_hold_seconds, legal_word_count, parse_fps,  # noqa: E402
                      silence_frames, timecode_to_frames, total_frames)

NTSC = Fraction(30000, 1001)


@pytest.mark.parametrize("seconds,fps,nominal,fit", [
    (6, "23.976", 144, 143), (15, "23.976", 360, 359), (30, "23.976", 720, 719), (60, "23.976", 1440, 1438),
    (6, "25", 150, 150), (30, "25", 750, 750), (60, "25", 1500, 1500),
    (15, "29.97", 450, 449), (30, "29.97", 900, 899), (60, "29.97", 1800, 1798),
    (30, "59.94", 1800, 1798), (30, "24", 720, 720), (30, "60", 1800, 1800),
])
def test_total_frames(seconds, fps, nominal, fit):
    rate = parse_fps(fps)
    assert total_frames(seconds, rate, "nominal") == nominal
    assert total_frames(seconds, rate, "fit") == fit


def test_parse_fps_rejects_unknown_rates():
    assert parse_fps("30000/1001") == NTSC
    for bad in ("31", "abc", "1/0", "-25"):
        with pytest.raises(PlanError):
            parse_fps(bad)


@pytest.mark.parametrize("frame,label", [
    (0, "00:00:00;00"), (899, "00:00:29;29"), (1799, "00:00:59;29"), (1800, "00:01:00;02"),
    (17981, "00:09:59;29"), (17982, "00:10:00;00"), (107892, "01:00:00;00"),
])
def test_drop_frame_known_answers(frame, label):
    assert frames_to_timecode(frame, NTSC) == label
    assert timecode_to_frames(label, NTSC) == frame


def test_timecode_round_trip_at_every_rate():
    for name in ("23.976", "24", "25", "29.97", "30", "50", "59.94", "60"):
        rate = parse_fps(name)
        for frame in range(0, 40000, 137):
            assert timecode_to_frames(frames_to_timecode(frame, rate), rate) == frame


def test_non_drop_and_missing_drop_frame_labels():
    assert frames_to_timecode(720, parse_fps("23.976")) == "00:00:30:00"
    assert timecode_to_frames("10:00:00:00", parse_fps("25")) == 900000
    with pytest.raises(PlanError):
        timecode_to_frames("00:01:00;00", NTSC)


def test_allocate_sums_exactly_and_is_deterministic():
    for total in (143, 719, 899, 1798):
        parts = allocate([1.75, 1.25, 2.5, 2.25, 2.25, 2.0, 3.0], total)
        assert sum(parts) == total
        assert parts == allocate([1.75, 1.25, 2.5, 2.25, 2.25, 2.0, 3.0], total)
    assert allocate([1, 1, 1], 10) == [4, 3, 3]
    with pytest.raises(PlanError):
        allocate([1, 0], 10)


def test_market_silence():
    assert silence_frames("uk", Fraction(25)) == 6
    assert silence_frames("au", Fraction(25)) == 13
    assert silence_frames("us", NTSC) == 0


def test_bcap_hold():
    assert legal_hold_seconds(9) == pytest.approx(3.8)    # 9 x 0.2 + 2
    assert legal_hold_seconds(10) == pytest.approx(5.0)   # 10 x 0.2 + 3
    assert legal_hold_seconds(10, significant=True) == pytest.approx(7.0)
    assert legal_hold_seconds(20, lines=3) == pytest.approx(8.0)  # 20 x 0.25 + 3
    assert legal_hold_seconds(0) == 0.0


@pytest.mark.parametrize("text,words", [
    ("Closing date 31 August", 5), ("1,255", 4), ("100%", 1), ("93 degrees", 3), ("3.5 hours", 3),
    ("Terms at marrow.example", 3), ("20 and 0", 3), ("30kg", 2), ("- & -", 0), ("100,000", 1),
])
def test_legal_words_count_numbers_as_spoken(text, words):
    assert legal_word_count(text) == words
