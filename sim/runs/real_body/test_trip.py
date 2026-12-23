import json
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "python"), str(HERE.parents[2] / "robot")]

import belfy_env as E
import trip
from lidar import lidar
from real_body import BODY, BODY_R, DT, GENTLE, MAX_M, TRIP_S, pool

SEED = 10_200
PER_STEP = ("path", "speed", "powers", "reads", "hits", "modes", "heard", "true_m")


@pytest.fixture(scope="module")
def flown():
    return json.loads(json.dumps(trip.fly(SEED)))


def test_every_tenth_of_a_second_has_one_entry_of_everything(flown):
    assert {len(flown[key]) for key in PER_STEP} == {round(TRIP_S / DT) + 1}


def test_the_house_and_its_people_are_the_ones_she_flew_in(flown):
    home = pool([SEED], [trip.LEVEL], trip.PEOPLE)[0]
    assert flown["boxes"] == home["boxes"] and flown["furniture"] == home["furniture"]
    assert flown["people"] == json.loads(json.dumps(home["people"])) and len(flown["people"]) > 1


def test_she_starts_clear_of_every_wall_and_never_goes_through_one(flown):
    path, boxes = np.array(flown["path"])[:, :2], np.array(flown["boxes"])
    assert min(E._gaps(boxes, path[0]).min(), *path[0], *(flown["room"] - path[0])) >= BODY_R - 1e-3
    assert min(E._gaps(boxes, p).min() for p in path) >= BODY_R - 1e-3


def test_flap_power_stays_in_range_and_ramps_like_her_firmware(flown):
    powers = np.array(flown["powers"])
    assert np.abs(powers).max() <= 1 and list(powers[0]) == [0, 0]
    assert 0 < np.abs(np.diff(powers, axis=0)).max() <= BODY["ramp_per_s"] * DT + 1e-3


def test_each_reading_is_the_distance_from_her_skin_at_that_step(flown):
    aims, reach = np.radians([0.0, BODY["sensor2_left_deg"]]), MAX_M + BODY_R
    true = np.array([[lidar(np.array([x, y]), h + aim, np.array(flown["room"]), np.array(flown["boxes"]), 1, reach)[0] * reach - BODY_R for aim in aims]
                     for x, y, h in flown["path"]])
    fitted = [BODY["front_present"], BODY["left_present"]]
    reads, true = np.array(flown["reads"])[:, fitted], true[:, fitted]
    seen = reads <= flown["sees_m"]
    assert 0.5 < seen.mean() and (np.abs(reads - true)[seen] > 6 * BODY["sensor_noise_m"]).mean() < 0.002


def test_the_trip_file_kept_for_godot_has_everything_a_fresh_trip_has(flown):
    kept = json.loads(trip.KEPT.read_text(encoding="utf-8"))
    assert set(kept) == set(flown) and {len(kept[key]) for key in PER_STEP} == {len(flown["path"])}
    assert trip.lies(kept) == []


def test_a_judging_house_is_refused_before_it_is_built(monkeypatch):
    monkeypatch.setattr(trip, "pool", lambda *_: pytest.fail("it built the house"))
    with pytest.raises(ValueError):
        trip.fly(2000)


PLAN = "site85_10aa8e7b"
ONE_MOVE = "class Only:\n    def reset(self):\n        self.seen = 0\n    def observe(self, look):\n        self.seen += 1\n        return look\n    def pick(self, looks):\n        return {move}\n"


@pytest.fixture(scope="module")
def at_home():
    return json.loads(json.dumps(trip.fly(SEED, plan=PLAN, sensors_on="both", seconds=60)))


@pytest.fixture(scope="module")
def backed(tmp_path_factory):
    """She only flies backward, where she has no sensor, so she hits something."""
    brain = tmp_path_factory.mktemp("brain") / "back.py"
    brain.write_text(ONE_MOVE.format(move=E.BACK), encoding="utf-8")
    return json.loads(json.dumps(trip.fly(10_209, plan=PLAN, brain=f"{brain}:Only", seconds=60)))


def test_she_flies_the_real_apartment_at_her_real_size(at_home):
    assert at_home["real"]["name"] == PLAN and at_home["room"] == at_home["real"]["size"]
    assert len(at_home["path"]) == round(60 / DT) + 1 and at_home["radius"] == pytest.approx(BODY_R, abs=1e-4)
    path, boxes = np.array(at_home["path"])[:, :2], np.array(at_home["boxes"])
    assert min(E._gaps(boxes, p).min() for p in path) >= BODY_R - 1e-3
    assert "site85_10aa8e7b" in trip.told(at_home)


def test_the_file_says_which_sensors_she_had_and_which_we_really_have(flown, at_home):
    today = trip.fly(SEED, seconds=3)["sensors"]
    assert [s["on"] for s in today] == [BODY["front_present"], BODY["left_present"]]
    for flight, on in ((flown, [True, False]), (at_home, [True, True])):
        front, left = flight["sensors"]
        assert [front["on"], left["on"]] == on and [front["status"], left["status"]] == ["working", "planned"]
        assert [front["left_deg"], left["left_deg"]] == [0, BODY["sensor2_left_deg"]]
        assert {s["view_deg"] for s in (front, left)} == {BODY["sensor_fov_deg"]} and {s["reach_m"] for s in (front, left)} == {BODY["sensor_max_m"]}
    assert {heard[1] for heard in flown["heard"]} == {"off"} and {true[1] for true in flown["true_m"]} == {None}


def test_what_she_heard_is_kept_beside_the_true_distance(at_home):
    pairs = [(h, t) for heard, true in zip(at_home["heard"], at_home["true_m"]) for h, t in zip(heard, true)]
    lost, empty = ([t for h, t in pairs if h == word] for word in ("lost", "empty"))
    off_by = np.array([h - t for h, t in pairs if type(h) is float])
    assert 0.02 < len(lost) / (len(lost) + len(off_by)) < 0.09 and max(lost) <= BODY["sensor_max_m"] and min(empty, default=9) > BODY["sensor_max_m"]
    assert 0.8 < off_by.std() / BODY["sensor_noise_m"] < 1.2


def test_another_brain_can_fly_her_and_the_file_names_it(flown, tmp_path):
    (tmp_path / "other.py").write_text(ONE_MOVE.format(move=E.FORWARD), encoding="utf-8")
    other = trip.fly(SEED, brain=f"{tmp_path / 'other.py'}:Only", seconds=12)
    assert other["brain"] == "other.py Only" and set(other["modes"][1:]) <= {"forward", "reflex"}
    assert flown["brain"] == "real_body_brain.json" and len(set(flown["modes"])) > 2


def test_a_true_flight_has_no_lies(flown, at_home, backed):
    assert max(backed["hits"]) > GENTLE
    assert [trip.lies(flight) for flight in (flown, at_home, backed)] == [[], [], []]


def _say(key, k, value):
    def plant(day):
        day[key][k] = value(day[key][k]) if callable(value) else value
    return plant


def _hear(word_or_number, was):
    def plant(day):
        k = next(k for k, (front, _) in enumerate(day["heard"]) if (front == was if isinstance(was, str) else type(front) is float))
        day["heard"][k][0] = word_or_number
        day["reads"][k][0] = word_or_number if type(word_or_number) is float else MAX_M
    return plant


LIES = {
    "faster than she flew": _say("speed", 300, lambda v: v + 0.03),
    "a jump": _say("path", 300, lambda p: [p[0] + 0.02, *p[1:]]),
    "a wrong true distance": _say("true_m", 300, lambda t: [t[0] + 0.05, t[1]]),
    "a turned nose": _say("path", 300, lambda p: [*p[:2], p[2] + 0.3]),
    "a made up reading": _hear(0.3123, 1.0),
    "a lost reading called empty": _hear("empty", "lost"),
    "a reading from a sensor that is off": lambda day: day["sensors"][1].update(on=False),
    "a touch in open air": lambda day: _say("hits", int(np.argmin(day["hits"])), 0.05)(day),
    "a wall she flew through": lambda day: day["boxes"].append([*np.subtract(day["path"][300][:2], 0.1), *np.add(day["path"][300][:2], 0.1)]),
    "a piece of furniture taken out": lambda day: day.update(boxes=[]),
    "a smaller body": lambda day: day.update(radius=0.3),
    "a back off with nothing near": lambda day: _say("modes", next(k for k in range(20, 600) if all(type(h) is str or h > 0.5 for heard in day["heard"][k - 15:k + 1] for h in heard)), "reflex")(day),
    "a missing step": lambda day: day["hits"].pop(),
}


@pytest.mark.parametrize("lie", LIES)
def test_a_planted_lie_is_caught(at_home, lie):
    day = json.loads(json.dumps(at_home))
    LIES[lie](day)
    assert day != at_home and trip.lies(day)


@pytest.mark.parametrize("said", [0.0, 0.5])
def test_a_hard_touch_left_out_or_called_soft_is_caught(backed, said):
    day = json.loads(json.dumps(backed))
    k = int(np.argmax(day["hits"]))
    day["hits"][k] *= said
    assert trip.lies(day) == [f"step {k}: the touch isn't what the path says"]
