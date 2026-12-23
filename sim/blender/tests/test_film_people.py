import json
import math
import pathlib
import re
import subprocess

import pytest

import belfy_env as E
import people
from test_film_scene import BLENDER, ROOT

TRIP = ROOT / "sim" / "runs" / "house1" / "walk2_trips" / "L10" / "L10_seed2000.json"
FLIES_AT = 1.25
CREEP = 0.003
WALKERS = {"stroll": people.SPEED[0], "brisk": people.SPEED[1]}


def straight(speed, dt, seconds=6.0, wait=1.0):
    walked = [max(0.0, min(k * dt - wait, seconds)) * speed for k in range(round((seconds + 2 * wait) / dt) + 1)]
    return [[1.0, 5.0 - far, 0.0] for far in walked]


@pytest.fixture(scope="module")
def got(tmp_path_factory):
    assert BLENDER.exists(), f"put portable Blender at {BLENDER}"
    trip = json.loads(TRIP.read_text())
    jobs = {name: {"look": look, "dt": E.DT, "walks": straight(speed, E.DT), "chest": FLIES_AT - E.RADIUS}
            for look, (name, speed) in zip("ab", WALKERS.items())}
    jobs["turns"] = {"look": "b", "dt": E.DT, "walks": straight(1.0, E.DT, 1.0) + [[1.0, 4.0, math.pi / 2]] * 20}
    jobs["real"] = {"look": "a", "dt": trip["dt"], "walks": [w[0] for w in trip["walks"][:600]]}
    asked = tmp_path_factory.mktemp("people") / "jobs.json"
    asked.write_text(json.dumps(jobs))
    done = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(pathlib.Path(__file__).with_name("film_people_probe.py")), "--", str(asked)],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
    line = next((x for x in done.stdout.splitlines() if x.startswith("PEOPLE ")), None)
    assert line, done.stdout[-1500:] + done.stderr[-1500:]
    return json.loads(line[len("PEOPLE "):])


@pytest.mark.parametrize("look", "ab")
def test_they_are_adults_about_1_7_m_tall_with_feet_on_the_floor(got, look):
    (_, _, low), (_, _, top) = got["looks"][f"{look}_stand"]["box"]
    assert 1.62 < top < 1.78
    assert abs(low) < 0.005


@pytest.mark.parametrize("look", "ab")
@pytest.mark.parametrize("pose", ["stand", "sit"])
def test_they_fill_the_same_floor_box_the_sim_uses(got, look, pose):
    x0, z0, x1, z1 = people.FOOT[pose]
    lo, hi = got["looks"][f"{look}_{pose}"]["box"]
    have, want = [lo[0], -hi[1], hi[0], -lo[1]], [x0, z0, x1, z1]
    assert have[0] >= x0 - 0.01 and have[1] >= z0 - 0.01 and have[2] <= x1 + 0.01 and have[3] <= z1 + 0.01, f"sticks out: {have} of {want}"
    assert have[2] - have[0] >= 0.88 * (x1 - x0) and have[3] - have[1] >= 0.88 * (z1 - z0), f"too small: {have} of {want}"


@pytest.mark.parametrize("look", "ab")
def test_the_sitting_ones_rest_on_a_45_cm_seat(got, look):
    assert got["looks"][f"{look}_sit"]["seat"] == pytest.approx(0.45, abs=0.015)


def test_the_faces_match_every_mood_word_the_sim_has(got):
    godot = re.search(r"const MOODS := (\[.*\])", (ROOT / "sim" / "godot" / "person.gd").read_text()).group(1)
    for who, person in got["looks"].items():
        faces = person["faces"]
        assert set(faces) == {"neutral", *json.loads(godot)}, who
        lift = {mood: f["corner_lift"] for mood, f in faces.items()}
        assert lift["happy"] > lift["neutral"] + 0.004 and lift["happy"] > 0.004, (who, lift)
        assert lift["sad"] < lift["neutral"] - 0.004 and lift["sad"] < -0.004, (who, lift)
        assert abs(lift["calm"] - lift["neutral"]) < 0.004, (who, lift)
        assert faces["calm"]["eye_open"] < 0.75 * faces["neutral"]["eye_open"], who


@pytest.mark.parametrize("name", WALKERS)
def test_a_straight_walk_never_slides_a_planted_foot_and_steps_add_up_to_the_speed(got, name):
    walk = got["walks"][name]
    assert max(walk["slides"]) < CREEP, f"a planted shoe crept {max(walk['slides']) * 1000:.1f} mm before it lifted"
    assert walk["both_up"] == 0
    assert walk["lowest"] > -0.003
    assert walk["dip"] < 0.08, "steps this long would make them crouch"
    assert walk["stride_m"] / 2 * (walk["landings"] - 1) / 6.0 == pytest.approx(WALKERS[name], rel=0.02)


@pytest.mark.parametrize("name", WALKERS)
def test_at_the_height_she_flies_a_walker_stays_inside_the_sims_box(got, name):
    x0, z0, x1, z1 = people.FOOT["stand"]
    lo, hi = got["walks"][name]["chest"]
    assert lo[0] >= x0 - 0.02 and hi[0] <= x1 + 0.02 and -hi[1] >= z0 - 0.02 and -lo[1] <= z1 + 0.02, (lo, hi)


def test_someone_who_turns_on_the_spot_steps_round_instead_of_twisting_or_sliding(got):
    walk = got["walks"]["turns"]
    assert max(walk["slides"]) < CREEP and walk["both_up"] == 0
    assert walk["landings"] == pytest.approx(2 / walk["stride_m"] + 1 + 2), "the walk, the closing step, then two steps round"
    lo, hi = walk["shoes_at_end"]
    x0, z0, x1, z1 = people.FOOT["stand"]
    assert lo[0] >= x0 and hi[0] <= x1 and lo[1] >= -z1 - 0.01 and hi[1] <= -z0 + 0.01, "feet end up facing the new way"


def test_a_real_saved_walker_is_where_the_trip_says_on_every_step_and_does_not_skate(got):
    walk = got["walks"]["real"]
    assert max(walk["off"]) < 1e-4
    assert walk["both_up"] == 0
    assert max(walk["slides"]) < CREEP, f"a planted shoe crept {max(walk['slides']) * 1000:.1f} mm before it lifted"
