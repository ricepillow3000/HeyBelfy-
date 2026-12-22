import json
import math
import pathlib
import subprocess

import numpy as np
import pytest

import homes
from fly_log import fly
from test_fly_log import Forward

ROOT = pathlib.Path(__file__).resolve().parents[3]
BLENDER = pathlib.Path("C:/Users/john4/Tools/blender-5.3.1-windows-x64/blender.exe")
SCRIPT = ROOT / "sim" / "blender" / "film.py"
KIT_BRANCH = "john/furniture-kit-hb123"
SEED, LEVEL, FPS = 2000, 5, 30


def real_kit(tmp_path):
    git = subprocess.run(["git", "archive", KIT_BRANCH, "sim/godot/models/furniture"], cwd=ROOT, capture_output=True)
    assert git.returncode == 0, f"branch {KIT_BRANCH} is not here: run git fetch origin {KIT_BRANCH}"
    (tmp_path / "kit").mkdir()
    subprocess.run(["tar", "-x", "-C", str(tmp_path / "kit")], input=git.stdout, check=True)
    return tmp_path / "kit" / "sim" / "godot" / "models" / "furniture"


def blender(tmp_path, kit, *extra, check=True, log=None):
    assert BLENDER.exists(), f"put portable Blender at {BLENDER}"
    if log is None:
        log = tmp_path / "fly.json"
        log.write_text(json.dumps(fly(Forward(), homes.make_home(SEED, LEVEL))))
    site = pathlib.Path(np.__file__).resolve().parents[1]
    done = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(SCRIPT), "--", "--log", str(log), "--kit",
                           str(kit), "--out", str(tmp_path / "out"), "--site", str(site), *extra, "--check"],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, check=check, timeout=300)
    return done, log


def scene(tmp_path, kit):
    done, log = blender(tmp_path, kit)
    line = next(x for x in done.stdout.splitlines() if x.startswith("SCENE "))
    return json.loads(line[len("SCENE "):]), json.loads(log.read_text())


@pytest.mark.parametrize("which", ["empty", "real"])
def test_the_scene_has_every_piece_where_the_home_says_and_belfy_flies_the_log(tmp_path, which):
    kit = real_kit(tmp_path) if which == "real" else tmp_path / "nokit"
    kit.mkdir(exist_ok=True)
    got, log = scene(tmp_path, kit)
    home = homes.make_home(SEED, LEVEL)
    pieces = {p["name"]: p for p in got["objects"] if p["name"].startswith("Piece")}
    assert len(pieces) == len(home["furniture"])
    for i, want in enumerate(home["furniture"]):
        x0, y0, x1, y1 = want["rect"]
        have = pieces[f"Piece{i}_{want['type']}"]["loc"]
        assert have[:2] == pytest.approx([(x0 + x1) / 2, (y0 + y1) / 2], abs=0.01)
        assert have[2] == pytest.approx(0, abs=0.01)
    for i, want in enumerate(home["furniture"]):
        x0, y0, x1, y1 = want["rect"]
        bx0, by0, bx1, by1 = pieces[f"Piece{i}_{want['type']}"]["bbox"]
        if which == "empty":
            assert [bx0, by0, bx1, by1] == pytest.approx(want["rect"], abs=0.01)
        else:
            assert min(bx0 - x0, by0 - y0, x1 - bx1, y1 - by1) >= -0.02, f"{want['type']} sticks out of its rect"
            assert min(bx1 - bx0, by1 - by0) >= 0.8 * min(x1 - x0, y1 - y0), f"{want['type']} does not fill its rect"
    assert got["belfy_first"] == pytest.approx([*home["start"], 1.25], abs=0.01)
    assert got["belfy_last"][:2] == pytest.approx(log["steps"][-1][:2], abs=0.01)
    assert got["frames"][1] >= round((len(log["steps"]) - 1) * log["dt"] * FPS)


def test_belfy_is_where_the_log_says_at_every_step_and_all_keys_are_linear(tmp_path):
    got, log = scene(tmp_path, tmp_path / "nokit")
    assert got["interps"] == ["LINEAR"]
    assert len(got["flown"]) == len(log["steps"])
    for (x, y, heading, _), (fx, fy, fz) in zip(log["steps"], got["flown"]):
        assert [fx, fy] == pytest.approx([x, y], abs=0.01)
        assert math.remainder(fz - heading, math.tau) == pytest.approx(0, abs=0.01)


def test_the_camera_follows_with_a_key_per_step_and_hidden_walls_cast_no_shadow(tmp_path):
    got, log = scene(tmp_path, tmp_path / "nokit")
    assert got["camera_keys"] == len(log["steps"])
    assert got["walls"] == {"WallS": [False, False], "WallW": [False, False], "WallN": [True, True], "WallE": [True, True]}


def test_a_speed_that_puts_two_steps_on_one_frame_is_refused(tmp_path):
    done, _ = blender(tmp_path, tmp_path, "--speed", "4", check=False)
    assert done.returncode != 0
    assert "--speed 4" in done.stderr + done.stdout and "max allowed is 3" in done.stderr + done.stdout
