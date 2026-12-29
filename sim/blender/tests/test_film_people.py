import json
import math
import pathlib
import re
import subprocess

import belfy_env as E
import people
import pytest
from film_check import BLENDER, ROOT

TRIPS = sorted((ROOT / "sim" / "runs" / "house1").glob("walk*_trips/L10/*.json"))
TRIP = ROOT / "sim" / "runs" / "house1" / "walk2_trips" / "L10" / "L10_seed2000.json"
DAY = ROOT / "sim" / "runs" / "home_day" / "film_day" / "a10018.json"
SITTER = {"pose": "sit", "at": [2.0, -3.0], "turn": math.pi / 2, "lift": people.SEAT_LIFT}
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
    day = json.loads(DAY.read_text(encoding="utf-8"))
    jobs["film"] = {"look": "b", "dt": day["dt"], "walks": [w[1] for w in day["walks"][380:430]], "chest": FLIES_AT - E.RADIUS}
    jobs["turns"] = {"look": "b", "dt": E.DT, "walks": straight(1.0, E.DT, 1.0) + [[1.0, 4.0, math.pi / 2]] * 20}
    jobs["real"] = {"look": "a", "dt": trip["dt"], "walks": [w[0] for w in trip["walks"][:600]]}
    whole = {}
    for path in TRIPS:
        saved = json.loads(path.read_text())
        for i in range(len(saved["walks"][0])):
            whole[f"{path.parts[-3]} {path.stem} walker {i}"] = {"look": "ab"[i % 2], "dt": saved["dt"], "walks": [w[i] for w in saved["walks"]]}
    there = straight(people.SPEED[1], E.DT, 3.0, 1.0)[:round(4 / E.DT) + 1]
    whole["made up: walks back the way they came"] = {"look": "a", "dt": E.DT, "walks": there + [[x, y, math.pi] for x, y, _ in there[-2::-1]]}
    whole["made up: turns round on the spot"] = {"look": "b", "dt": E.DT, "walks": [[0.0, 0.0, 0.0]] * 20 + [[0.0, 0.0, math.pi]] * 20}
    asked = tmp_path_factory.mktemp("people") / "jobs.json"
    asked.write_text(json.dumps({"close": jobs, "whole": whole, "placed": SITTER}))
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
        assert set(faces) == {"neutral", "surprised", *json.loads(godot)}, who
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


@pytest.mark.parametrize("name", [*WALKERS, "film"])
def test_the_trousers_never_poke_through_the_sweater(got, name):
    peeks = got["walks"][name]["peeks"]
    assert peeks < 0.03, f"trousers show {peeks * 100:.0f} cm above the hem"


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


def test_every_saved_walker_turns_round_without_sinking_or_tying_their_legs_in_a_knot(got):
    whole = got["whole"]
    assert len(whole) == 16 + 2
    assert max(w["off"] for w in whole.values()) < 1e-4, "someone is not where the trip says, or faces another way"
    bad = {name: {k: round(v, 2) for k, v in w.items()} for name, w in whole.items()
           if w["sinks"] > 0.08 or w["foot_off_body"] > 115 or w["feet_apart"] < -0.25 or w["waist"] > 65}
    worst = max(whole.values(), key=lambda w: w["sinks"])
    assert not bad, f"{len(bad)} of {len(whole)} walkers, deepest {worst['sinks'] * 100:.1f} cm, feet up to {max(w['foot_off_body'] for w in whole.values()):.0f} degrees off the body: {bad}"


def test_knees_only_bend_forward(got):
    for name, w in got["whole"].items():
        assert w["knees_back"] > -0.02 and w["knees_front"] > 0.02, (name, w["knees_back"], w["knees_front"])


def test_a_sitting_person_lands_on_the_spot_the_sim_saved_facing_the_same_way(got):
    lo, hi = got["placed"]
    assert [*lo[:2], *hi[:2]] == pytest.approx(people._box("sit", SITTER["at"], SITTER["turn"]), abs=0.05)
    assert lo[2] == pytest.approx(SITTER["lift"], abs=0.005)
