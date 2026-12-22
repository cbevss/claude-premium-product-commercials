"""Every script's command line, and the renderers when their tools are present."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
TOOLS = ["beatsheet.py", "direct_sheet.py", "validate_sheet.py", "map_features.py", "premium_score.py", "render_sheet.py", "animatic.py"]
SHEET = ROOT / "examples/intermediate/app-30s.json"


def run(name, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8")


@pytest.mark.parametrize("name", TOOLS)
def test_help(name):
    done = run(name, "--help")
    assert done.returncode == 0 and "usage" in done.stdout.lower()


def test_exit_codes(tmp_path):
    out = tmp_path / "s.json"
    made = run("beatsheet.py", ROOT / "templates/brief.json", "--structure", "hero-reveal", "--duration", "30",
               "--fps", "25", "--out", out)
    assert made.returncode == 0, made.stderr
    assert run("validate_sheet.py", out).returncode == 0
    sheet = json.loads(out.read_text(encoding="utf-8"))
    sheet["beats"].pop(2)
    out.write_text(json.dumps(sheet), encoding="utf-8")
    assert run("validate_sheet.py", out).returncode == 1
    assert run("validate_sheet.py", tmp_path / "none.json").returncode == 2
    assert run("beatsheet.py", tmp_path / "none.json", "--structure", "hero-reveal", "--duration", "30").returncode == 2
    assert run("premium_score.py", SHEET, "--min", "101").returncode == 1
    assert run("map_features.py", ROOT / "templates/brief.json", "--structure", "hero-reveal").returncode == 2
    assert json.loads(run("map_features.py", ROOT / "templates/brief.json", "--json").stdout)["mapped"]


def test_render_sheet(tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image
    out = tmp_path / "sheet.png"
    done = run("render_sheet.py", SHEET, "--out", out)
    assert done.returncode == 0, done.stderr
    with Image.open(out) as image:
        assert image.width == 960


@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="FFmpeg not on PATH")
@pytest.mark.parametrize("fps", ["23.976", "29.97"])
def test_animatic_has_the_exact_frame_count(tmp_path, fps):
    pytest.importorskip("PIL")
    sheet = tmp_path / "s.json"
    assert run("beatsheet.py", ROOT / "templates/brief.json", "--structure", "hero-reveal", "--duration", "6",
               "--fps", fps, "--out", sheet).returncode == 0
    done = run("animatic.py", sheet, "--out", tmp_path / "a.mp4", "--size", "320x180")
    assert done.returncode == 0, done.stderr
    assert f"{json.loads(sheet.read_text(encoding='utf-8'))['total_frames']} frames" in done.stdout
