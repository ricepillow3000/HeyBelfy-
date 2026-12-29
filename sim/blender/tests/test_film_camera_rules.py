"""The film refuses a shot that doesn't show her. hidden_day.json is cut out of the saved home day, and "cut_from" in it says which steps."""
import concurrent.futures
import json
import pathlib

import pytest
from film_check import ROOT, run

DAY = pathlib.Path(__file__).with_name("hidden_day.json")
HOMES = ROOT / "sim" / "runs" / "film" / "real_homes"
SITE85, SITE210 = HOMES / "site85_10aa8e7b.json", HOMES / "site210_3c3b1d6c.json"
HIDDEN = {"above, behind a tall wall": ("wall", "above", "0-89", "0 to 89")}
SHOWN = {"inside, where the camera once lost her": (DAY, "inside", "20-288"), "above, out from behind the wall": ("wall", "above", "240-357"), "site85 above, a part": (SITE85, "above", "130-290"),
         **{f"{home.stem} {view}": (home, view, None) for home in (SITE85, SITE210) for view in ("above", "inside")}}


def behind_a_wall():
    """A made up trip, only for tests: she floats behind a wall the camera above can't see over, then comes out into the open."""
    path = [[0.7 + 0.015 * k, 1.45, 0.0] for k in range(40)] + [[1.3, 1.45 + 0.04 * k, 0.0] for k in range(40)] + [[1.3 + 0.03 * k, 3.05, 0.0] for k in range(40)]
    return {"seed": 1, "level": 0, "landed": False, "room": [4.0, 4.0], "boxes": [[0.0, 1.0, 2.5, 1.1]], "walls": [], "rooms": [[0, 0, 4.0, 4.0]], "doors": [], "radius": 0.3,
            "shell": [[-0.1, 4.0, 4.1, 4.1, 2.5], [0.0, 1.0, 2.5, 1.1, 2.5]], "furniture": [], "decor": [], "nest": [3.5, 0.5], "path": path, "brain": "test_brain", "senses": "none"}


@pytest.fixture(scope="module")
def tried(tmp_path_factory):
    wall = tmp_path_factory.mktemp("wall") / "trip.json"
    wall.write_text(json.dumps(behind_a_wall()), encoding="utf-8")

    def film(trip, view, frames, *_):
        return run(wall if trip == "wall" else trip, "--view", view, "--check", (frames or "0").split("-")[0], *(["--frames", frames] if frames else []))
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        jobs = {name: pool.submit(film, *asked) for name, asked in (HIDDEN | SHOWN).items()}
    return {name: job.result() for name, job in jobs.items()}


@pytest.mark.parametrize("name", HIDDEN)
def test_a_shot_that_hides_her_is_refused_by_name(tried, name):
    done = tried[name]
    said = [line for line in (done.stdout + done.stderr).splitlines() if "I won't film" in line]
    assert done.returncode != 0 and len(said) == 1, f"it filmed {name}"
    assert f"frames {HIDDEN[name][3]}: she shows in only" in said[0] and "%" in said[0]


@pytest.mark.parametrize("name", SHOWN)
def test_a_shot_that_shows_her_is_filmed(tried, name):
    assert tried[name].returncode == 0, (tried[name].stdout + tried[name].stderr)[-800:]
