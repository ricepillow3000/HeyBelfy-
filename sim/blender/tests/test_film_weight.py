import json
import pathlib
import subprocess

import pytest
from film_check import BLENDER, ROOT, run

HOME = ROOT / "sim" / "runs" / "film" / "real_homes" / "site85_10aa8e7b.json"
TIMES = {"60": "0:02 of 1:26", "1750": "0:58 of 1:26", "2592": "1:26 of 1:26"}
MOST = {"blend_mb": 11, "triangles_drawn": 340_000, "picture_mb": 65}


@pytest.fixture(scope="module")
def weight(tmp_path_factory):
    out = tmp_path_factory.mktemp("weight")
    made = run(HOME, "--look", "home", "--frames", "60,1750,2592", "--samples", "16", "--percent", "25", "--save", out / "home.blend")
    assert made.returncode == 0, made.stdout[-2000:] + made.stderr[-2000:]
    done = subprocess.run([str(BLENDER), "-b", str(out / "home.blend"), "--python-exit-code", "1", "-P", str(pathlib.Path(__file__).with_name("film_weight.py")), "--", str(out), ",".join(TIMES)],
                          check=False, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    return json.loads(next(x for x in done.stdout.splitlines() if x.startswith("WEIGHT "))[7:])


@pytest.mark.parametrize("what", MOST)
def test_a_furnished_apartment_stays_light(weight, what):
    print(weight)
    assert weight[what] <= MOST[what], f"{what} is {weight[what]}, the most is {MOST[what]}"


def test_every_picture_from_a_saved_home_tells_its_own_time(weight):
    assert {frame: said for frame, said in weight["words"].items() if TIMES[frame] not in said} == {}
