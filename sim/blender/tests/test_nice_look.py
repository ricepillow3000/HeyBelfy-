import json
import pathlib
import subprocess

import numpy as np
import pytest
from film_check import BLENDER, scene
from PIL import Image, ImageFilter
from test_film_scene import SMALL, WALKERS, load, write

WORDS = ("procedural noise", "normal mapping", "roughness map", "ambient occlusion", "soft directional shadows", "subsurface scattering",
         "planar reflection", "water caustics", "fresnel rim light", "volumetric fog", "emissive bloom", "ACES filmic tone mapping")
SEEN = 1.0


@pytest.fixture(scope="module")
def shots(tmp_path_factory):
    out = tmp_path_factory.mktemp("look")
    done = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(pathlib.Path(__file__).with_name("nice_look_probe.py")), "--", str(out), "15", "48"],
                          check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert done.returncode == 0, done.stdout[-1500:] + done.stderr[-1500:]
    return out, json.loads((out / "boxes.json").read_text())


def test_the_look_moves_and_resizes_nothing(shots):
    before, after = shots[1]["before"], shots[1]["after"]
    assert len(before) > 12
    assert {name for name in before if not np.allclose(before[name], after[name], atol=1e-4)} == set()


def test_the_tank_lamp_hangs_under_the_real_lid_and_over_the_water(shots):
    assert shots[1]["tank"] == {"above": "bulb", "below": "water"}


def test_the_haze_puts_no_sparkle_on_the_tank_glass(shots):
    tank = Image.open(shots[0] / "tank.png").convert("RGB")
    dots = np.abs(np.asarray(tank, float) - np.asarray(tank.filter(ImageFilter.MedianFilter(3)), float)).max(axis=2) > 10
    assert dots.mean() < 0.03, f"{dots.mean():.1%} of the tank picture is loose dots"


def test_black_hair_stays_black_in_the_warm_light(shots):
    head = np.asarray(Image.open(shots[0] / "hair.png").convert("RGB"), float).reshape(-1, 3)
    hair = head[head.mean(axis=1) < 95]
    red, _, blue = np.median(hair, axis=0)
    assert len(hair) > len(head) / 20, "the picture misses his hair"
    assert abs(red - blue) < 18, f"his hair has a color: {red:.0f} red and {blue:.0f} blue"


def test_the_look_moves_nothing_in_a_real_saved_flight(tmp_path):
    whole = load(WALKERS[0])
    start = write(tmp_path, {**whole, "path": whole["path"][:20], "walks": whole["walks"][:20], "radius": SMALL, "brain": "test_brain", "senses": "test senses"})
    plain, home = (scene(start, "--look", name, "--view", "inside", frames=[0, 50])["frames"] for name in ("plain", "home"))
    for frame, then in plain.items():
        now = home[frame]["objects"]
        for name, thing in then["objects"].items():
            assert np.allclose(thing["box"], now[name]["box"], atol=1e-4), name


@pytest.mark.parametrize("word", WORDS)
def test_turning_a_word_off_shows_in_the_picture(shots, word):
    on, off = (np.asarray(Image.open(shots[0] / f"{WORDS.index(word):02d}_{state}.png").convert("RGB"), float) for state in ("on", "off"))
    changed = np.abs(on - off).mean()
    print(f"{word}: {changed:.2f} of 255")
    assert changed > SEEN, f"{word} changed the picture by only {changed:.2f} of 255"
